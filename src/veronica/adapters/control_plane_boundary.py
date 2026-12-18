"""Framework-free Enterprise Control Plane storage port, SQLite WAL adapter, and lazy PostgreSQL adapter.

Provides multi-tenant Control Plane persistence for:
  1. Tenant Registry & Lifecycle (`active` -> `suspended` -> `archived`, quotas, metadata, version CAS).
  2. Dynamic RBAC Policies (`scope='platform'` and `scope='tenant'`, version CAS, atomic anti-lockout validation).
  3. Append-only SHA-256 hash-chained Control Plane Audit Ledger (`control_plane_audit`).

Invariants:
  - Pure Python 3.14+ standard library; `asyncpg` is imported lazily only when PostgreSQL is configured.
  - SQLite store lives at `<data_dir>/control_plane/control_plane.db` (`.db`, never `.sqlite`) so
    per-work-order `rglob('*.sqlite')` 17-store accounting invariants remain completely undisturbed.
  - Rejects symlinks on control plane directory and database file, enables WAL + FULL + foreign_keys + secure_delete.
  - Honesty boundary: operational control plane prototype; does NOT alter formal Gate or production approval status.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import struct
import threading
from typing import Any, Callable, Dict, List, Mapping, Optional, Protocol, Tuple, runtime_checkable
from urllib import parse as urlparse


CONTROL_PLANE_DB_DIRNAME = 'control_plane'
CONTROL_PLANE_DB_FILENAME = 'control_plane.db'
CONTROL_PLANE_SCHEMA_VERSION = 1

TENANT_STATES: Tuple[str, ...] = ('active', 'suspended', 'archived')
_ALLOWED_TRANSITIONS: Mapping[str, Tuple[str, ...]] = {
    'active': ('suspended', 'archived'),
    'suspended': ('active', 'archived'),
    'archived': (),
}

DEFAULT_TENANT_QUOTA: Mapping[str, int] = {
    'max_active_streams': 16,
    'max_concurrent_runs': 16,
    'max_grants': 1000,
    'max_budget_tokens_per_day': 1000000,
    'max_session_entries': 2048,
}

DEFAULT_TENANT_METADATA: Mapping[str, Any] = {
    'region': 'local',
    'plan': 'prototype',
    'labels': {},
}

_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
_ENV_VAR_RE = re.compile(r'^[A-Z][A-Z0-9_]{1,63}\Z')
_MODEL_PATTERN_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,126}\*?\Z')
_PROVIDER_KINDS: Tuple[str, ...] = ('openai_compat', 'stub')
_LOOPBACK_HOSTS = frozenset(('127.0.0.1', 'localhost', '::1'))
ALLOWED_PROVIDER_KEY_ENV_VARS_ENV = 'VERONICA_ALLOWED_PROVIDER_KEY_ENV_VARS'
_FORBIDDEN_ENV_PREFIXES: Tuple[str, ...] = (
    'VERONICA_INTERSERVICE_',
    'VERONICA_CONTROL_PLANE_',
    'VERONICA_AGENT_',
    'VERONICA_ED25519_',
    'VERONICA_HMAC_',
    'VERONICA_POSTGRES_',
    'STUDIO_',
    'AWS_',
    'GCP_',
    'AZURE_',
    'PG',
    'POSTGRES_',
    'DATABASE_',
    'DB_',
    'SSH_',
    'GITHUB_',
    'GITLAB_',
)
_FORBIDDEN_ENV_TOKENS: Tuple[str, ...] = (
    'SECRET',
    'PASSWORD',
    'PASSWD',
    'PRIVATE_KEY',
    'DSN',
    'COOKIE',
    'SESSION',
    'CREDENTIAL',
)
_ALLOWED_ENV_SUFFIXES: Tuple[str, ...] = ('_API_KEY', '_LLM_KEY')
_ALLOWED_ENV_PREFIX = 'VERONICA_LLM_KEY_'
_MAX_DISPLAY_NAME_LEN = 128
_MAX_REASON_LEN = 256
_MAX_METADATA_JSON_BYTES = 16384


class ControlPlaneConflictError(ValueError):
    """Raised on version CAS conflict, duplicate tenant, or invalid state transition (HTTP 409)."""


class ControlPlaneNotFoundError(LookupError):
    """Raised when a requested control plane resource does not exist (HTTP 404)."""


class TenantSuspendedError(PermissionError):
    """Raised when a tenant is suspended and cannot execute mutations or new streams (HTTP 423)."""


class TenantArchivedError(PermissionError):
    """Raised when a tenant is archived and permanently retired from active use (HTTP 410)."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def canonical_digest(obj: Any) -> str:
    return 'sha256:' + hashlib.sha256(_canonical_json(obj).encode('utf-8')).hexdigest()


def _validate_id(value: object, field: str) -> str:
    if not isinstance(value, str) or _SAFE_ID_RE.fullmatch(value) is None or '..' in value:
        raise ValueError(f'control-plane-invalid-{field}')
    return value


def _validate_display_name(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError('control-plane-invalid-display-name')
    cleaned = value.strip()
    if not cleaned or len(cleaned) > _MAX_DISPLAY_NAME_LEN:
        raise ValueError('control-plane-invalid-display-name')
    return cleaned


def _validate_reason(value: object, *, required: bool = False) -> str:
    if value is None:
        if required:
            raise ValueError('control-plane-reason-required')
        return ''
    if not isinstance(value, str):
        raise ValueError('control-plane-invalid-reason')
    cleaned = value.strip()
    if required and not cleaned:
        raise ValueError('control-plane-reason-required')
    if len(cleaned) > _MAX_REASON_LEN:
        raise ValueError('control-plane-invalid-reason')
    return cleaned


def normalize_tenant_quota(raw: Optional[Mapping[str, Any]], *, base: Optional[Mapping[str, int]] = None) -> Dict[str, int]:
    merged: Dict[str, int] = dict(base if base is not None else DEFAULT_TENANT_QUOTA)
    if raw is None:
        return merged
    if not isinstance(raw, Mapping):
        raise ValueError('control-plane-invalid-quota')
    for k, v in raw.items():
        if k not in DEFAULT_TENANT_QUOTA:
            raise ValueError(f'control-plane-unknown-quota-field:{k}')
        if type(v) is not int or v < 1 or v > 1_000_000_000:
            raise ValueError(f'control-plane-invalid-quota-value:{k}')
        merged[k] = v
    return merged


def normalize_tenant_metadata(
    raw: Optional[Mapping[str, Any]],
    *,
    base: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    merged: Dict[str, Any] = {
        'region': str((base or DEFAULT_TENANT_METADATA).get('region', 'local')),
        'plan': str((base or DEFAULT_TENANT_METADATA).get('plan', 'prototype')),
        'labels': dict((base or DEFAULT_TENANT_METADATA).get('labels', {})),
    }
    if raw is None:
        return merged
    if not isinstance(raw, Mapping):
        raise ValueError('control-plane-invalid-metadata')
    for k, v in raw.items():
        if k == 'region':
            if not isinstance(v, str) or not v.strip() or len(v.strip()) > 64:
                raise ValueError('control-plane-invalid-metadata-region')
            merged['region'] = v.strip()
        elif k == 'plan':
            if not isinstance(v, str) or not v.strip() or len(v.strip()) > 64:
                raise ValueError('control-plane-invalid-metadata-plan')
            merged['plan'] = v.strip()
        elif k == 'labels':
            if not isinstance(v, Mapping) or len(v) > 32:
                raise ValueError('control-plane-invalid-metadata-labels')
            labels: Dict[str, str] = {}
            for lk, lv in v.items():
                if not isinstance(lk, str) or not lk.strip() or len(lk.strip()) > 64:
                    raise ValueError('control-plane-invalid-metadata-label-key')
                if not isinstance(lv, str) or len(lv) > 128:
                    raise ValueError('control-plane-invalid-metadata-label-value')
                labels[lk.strip()] = lv
            merged['labels'] = labels
        else:
            raise ValueError(f'control-plane-unknown-metadata-field:{k}')
    if len(_canonical_json(merged).encode('utf-8')) > _MAX_METADATA_JSON_BYTES:
        raise ValueError('control-plane-metadata-too-large')
    return merged


def _validate_scope_and_tenant(scope: str, tenant_id: Optional[str]) -> Tuple[str, str]:
    if scope == 'platform':
        if tenant_id is not None and tenant_id != '':
            raise ValueError('control-plane-platform-scope-forbids-tenant')
        return 'platform', ''
    if scope == 'tenant':
        return 'tenant', _validate_id(tenant_id, 'tenant_id')
    raise ValueError(f'control-plane-invalid-scope:{scope}')


def _compute_audit_event_digest(
    *,
    event_id: str,
    tenant_id: Optional[str],
    actor_principal_id: str,
    action: str,
    request_digest: str,
    payload: Mapping[str, Any],
    previous_digest: Optional[str],
    created_at: str,
) -> str:
    body = {
        'format': 'veronica-control-plane-audit-v1',
        'event_id': event_id,
        'tenant_id': tenant_id,
        'actor_principal_id': actor_principal_id,
        'action': action,
        'request_digest': request_digest,
        'payload': payload,
        'previous_digest': previous_digest,
        'created_at': created_at,
    }
    return canonical_digest(body)


def verify_control_plane_audit_chain(events: List[Mapping[str, Any]]) -> Tuple[bool, Optional[str]]:
    """Verify hash-chain integrity across an ascending list of control-plane audit events."""
    prev: Optional[str] = None
    for idx, ev in enumerate(events):
        if not isinstance(ev, Mapping):
            return False, f'invalid-event-at-{idx}'
        if idx == 0:
            prev = ev.get('previous_digest')
        else:
            if ev.get('previous_digest') != prev:
                return False, f'chain-break-at-{idx}'
        expected = _compute_audit_event_digest(
            event_id=str(ev.get('event_id', '')),
            tenant_id=ev.get('tenant_id'),
            actor_principal_id=str(ev.get('actor_principal_id', '')),
            action=str(ev.get('action', '')),
            request_digest=str(ev.get('request_digest', '')),
            payload=ev.get('payload') if isinstance(ev.get('payload'), Mapping) else {},
            previous_digest=ev.get('previous_digest'),
            created_at=str(ev.get('created_at', '')),
        )
        if ev.get('event_digest') != expected:
            return False, f'digest-mismatch-at-{idx}'
        prev = expected
    return True, None


@runtime_checkable
class ControlPlaneStorePort(Protocol):
    """Framework-free storage port for Veronica Enterprise Control Plane state."""

    def create_tenant(
        self,
        *,
        tenant_id: str,
        display_name: str,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_tenant(self, tenant_id: str) -> Optional[dict]:
        ...

    def list_tenants(self, *, state: Optional[str] = None) -> List[dict]:
        ...

    def update_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        ...

    def transition_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        target_state: str,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_rbac_policy(self, *, scope: str, tenant_id: Optional[str] = None) -> Optional[dict]:
        ...

    def put_rbac_policy(
        self,
        *,
        scope: str,
        tenant_id: Optional[str] = None,
        expected_version: int,
        bindings: Mapping[str, List[str]],
        actor: str,
        reason: str,
        request_digest: str,
        anti_lockout_validator: Optional[Callable[[Optional[dict], Mapping[str, List[str]], Optional[dict]], None]] = None,
    ) -> dict:
        ...

    def append_audit_event(
        self,
        *,
        tenant_id: Optional[str],
        actor_principal_id: str,
        action: str,
        request_digest: str,
        payload: Mapping[str, Any],
    ) -> dict:
        ...

    def list_audit_events(
        self,
        *,
        tenant_id: Optional[str] = None,
        limit: int = 100,
        cursor: Optional[str] = None,
    ) -> dict:
        ...

    def create_model_provider(
        self,
        *,
        provider_id: str,
        display_name: str,
        provider_kind: str,
        base_url: str = '',
        api_key_env_var: str = '',
        models: List[str],
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        timeout_seconds: float = 30.0,
        actor: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_model_provider(self, provider_id: str) -> Optional[dict]:
        ...

    def list_model_providers(
        self,
        *,
        tenant_scope: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        ...

    def update_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key_env_var: Optional[str] = None,
        models: Optional[List[str]] = None,
        enabled: Optional[bool] = None,
        timeout_seconds: Optional[float] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        ...

    def delete_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def resolve_model_provider(self, *, tenant_id: str, model: str) -> Optional[dict]:
        ...

    def close(self) -> None:
        ...


def _validate_provider_kind(kind: object) -> str:
    if not isinstance(kind, str) or kind not in _PROVIDER_KINDS:
        raise ValueError(f'control-plane-invalid-provider-kind:{kind}')
    return kind


def _validate_provider_base_url(kind: str, raw_url: object) -> str:
    if kind == 'stub':
        if raw_url is None or raw_url == '':
            return ''
        if not isinstance(raw_url, str):
            raise ValueError('control-plane-invalid-provider-base-url')
        return ''
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise ValueError('control-plane-provider-base-url-required')
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in raw_url.strip()):
        raise ValueError('control-plane-unsafe-provider-base-url')
    cleaned = raw_url.strip().rstrip('/')
    parsed = urlparse.urlsplit(cleaned)
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValueError('control-plane-unsafe-provider-base-url') from exc
    if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('control-plane-unsafe-provider-base-url')
    host = parsed.hostname.lower()
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None and (ip_obj.is_link_local or ip_obj.is_unspecified or ip_obj.is_multicast):
        raise ValueError('control-plane-provider-forbidden-ip')
    if parsed.scheme == 'https':
        return cleaned
    if parsed.scheme == 'http' and host in _LOOPBACK_HOSTS:
        return cleaned
    raise ValueError('control-plane-provider-cleartext-http-rejected')


def validate_provider_api_key_env_var(raw: object) -> str:
    """Validate that `api_key_env_var` is a safe LLM key env var name (blocks internal/infra secrets)."""
    if raw is None or raw == '':
        return ''
    if not isinstance(raw, str):
        raise ValueError('control-plane-invalid-api-key-env-var')
    cleaned = raw.strip()
    if not cleaned:
        return ''
    if _ENV_VAR_RE.fullmatch(cleaned) is None:
        raise ValueError('control-plane-invalid-api-key-env-var')
    if any(cleaned.startswith(pref) for pref in _FORBIDDEN_ENV_PREFIXES):
        raise ValueError('control-plane-forbidden-api-key-env-var')
    if any(tok in cleaned for tok in _FORBIDDEN_ENV_TOKENS):
        raise ValueError('control-plane-forbidden-api-key-env-var')
    explicit_allow = os.environ.get(ALLOWED_PROVIDER_KEY_ENV_VARS_ENV, '').strip()
    if explicit_allow:
        allowed_set = {x.strip() for x in explicit_allow.split(',') if x.strip()}
        if cleaned not in allowed_set:
            raise ValueError('control-plane-api-key-env-var-not-allowlisted')
        return cleaned
    if not (cleaned.startswith(_ALLOWED_ENV_PREFIX) or cleaned.endswith(_ALLOWED_ENV_SUFFIXES)):
        raise ValueError('control-plane-forbidden-api-key-env-var')
    return cleaned


_validate_api_key_env_var = validate_provider_api_key_env_var


def _validate_provider_models(raw: object) -> List[str]:
    if not isinstance(raw, list) or not raw or len(raw) > 64:
        raise ValueError('control-plane-invalid-provider-models')
    out: List[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            raise ValueError('control-plane-invalid-provider-models')
        cleaned = item.strip()
        if not cleaned or _MODEL_PATTERN_RE.fullmatch(cleaned) is None:
            raise ValueError(f'control-plane-invalid-model-pattern:{item}')
        if cleaned not in seen:
            seen.add(cleaned)
            out.append(cleaned)
    return out


def _validate_timeout_seconds(raw: object) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError('control-plane-invalid-provider-timeout')
    val = float(raw)
    if not math.isfinite(val) or val < 1.0 or val > 300.0:
        raise ValueError('control-plane-invalid-provider-timeout')
    return val


def _validate_optional_tenant_scope(raw: object) -> str:
    if raw is None or raw == '':
        return ''
    return _validate_id(raw, 'tenant_scope')


def _match_model_score(patterns: List[str], model: str) -> int:
    best = 0
    for pat in patterns:
        if pat == model:
            return 3
        if pat.endswith('*'):
            prefix = pat[:-1]
            if model.startswith(prefix):
                best = max(best, 2 if prefix else 1)
    return best


def _select_best_provider(providers: List[dict], *, tenant_id: str, model: str) -> Optional[dict]:
    best_key: Optional[Tuple[int, int, str]] = None
    best_rec: Optional[dict] = None
    for rec in providers:
        if not rec.get('enabled'):
            continue
        scope = rec.get('tenant_scope')
        if scope is not None and scope != tenant_id:
            continue
        score = _match_model_score(rec.get('models', []), model)
        if score <= 0:
            continue
        scope_rank = 1 if scope == tenant_id else 0
        # Higher scope_rank wins, higher match score wins, deterministic lowest provider_id tiebreak.
        cand_key = (scope_rank, score, '')
        if best_key is None or (scope_rank, score) > (best_key[0], best_key[1]) or (
            (scope_rank, score) == (best_key[0], best_key[1]) and rec['provider_id'] < best_rec['provider_id']  # type: ignore[index]
        ):
            best_key = cand_key
            best_rec = rec
    return best_rec


def _ensure_no_symlink_path(path: Path, label: str) -> None:
    if path.is_symlink():
        raise ValueError(f'control-plane-symlink-rejected:{label}')


def _pg_lock_keys(scope: str) -> Tuple[int, int]:
    digest = hashlib.sha256(scope.encode('utf-8')).digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


_PG_AUDIT_CHAIN_LOCK = _pg_lock_keys('veronica:cp:audit_chain:v1')


class SqliteControlPlaneStore:
    """Thread-safe SQLite WAL+FULL+secure_delete adapter implementing `ControlPlaneStorePort`."""

    def __init__(self, data_dir: Path) -> None:
        raw_data_dir = Path(data_dir)
        _ensure_no_symlink_path(raw_data_dir, 'data_dir')
        self._data_dir = raw_data_dir.resolve()
        self._dir = self._data_dir / CONTROL_PLANE_DB_DIRNAME
        _ensure_no_symlink_path(self._dir, CONTROL_PLANE_DB_DIRNAME)
        self._dir.mkdir(parents=True, exist_ok=True)
        _ensure_no_symlink_path(self._dir, CONTROL_PLANE_DB_DIRNAME)
        self._db_path = self._dir / CONTROL_PLANE_DB_FILENAME
        _ensure_no_symlink_path(self._db_path, CONTROL_PLANE_DB_FILENAME)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self._db_path), isolation_level=None, check_same_thread=False)
        self._closed = False
        try:
            self._conn.execute('PRAGMA busy_timeout = 30000')
            self._conn.execute('PRAGMA journal_mode = WAL')
            self._conn.execute('PRAGMA synchronous = FULL')
            self._conn.execute('PRAGMA foreign_keys = ON')
            self._conn.execute('PRAGMA secure_delete = ON')
            self._init_schema()
        except Exception:
            self._conn.close()
            self._closed = True
            raise

    @property
    def db_path(self) -> Path:
        return self._db_path

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS control_plane_meta (
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    )
                    """
                )
                row = self._conn.execute(
                    "SELECT value FROM control_plane_meta WHERE key = 'schema_version'"
                ).fetchone()
                if row is None:
                    self._conn.execute(
                        "INSERT INTO control_plane_meta (key, value) VALUES ('schema_version', ?)",
                        (str(CONTROL_PLANE_SCHEMA_VERSION),),
                    )
                else:
                    try:
                        found = int(row[0])
                    except (TypeError, ValueError) as exc:
                        raise RuntimeError('control-plane-corrupt-schema-version') from exc
                    if found != CONTROL_PLANE_SCHEMA_VERSION:
                        raise RuntimeError(f'control-plane-unsupported-schema-version:{found}')

                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS tenants (
                        tenant_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        state TEXT NOT NULL CHECK (state IN ('active', 'suspended', 'archived')),
                        metadata_json TEXT NOT NULL,
                        quota_json TEXT NOT NULL,
                        version INTEGER NOT NULL CHECK (version >= 1),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        archived_at TEXT NULL
                    )
                    """
                )
                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS rbac_policies (
                        scope TEXT NOT NULL CHECK (scope IN ('platform', 'tenant')),
                        tenant_id TEXT NOT NULL DEFAULT '',
                        policy_json TEXT NOT NULL,
                        version INTEGER NOT NULL CHECK (version >= 1),
                        updated_by TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        PRIMARY KEY (scope, tenant_id)
                    )
                    """
                )
                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS control_plane_audit (
                        seq INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_id TEXT NOT NULL UNIQUE,
                        tenant_id TEXT NULL,
                        actor_principal_id TEXT NOT NULL,
                        action TEXT NOT NULL,
                        request_digest TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        previous_digest TEXT NULL,
                        event_digest TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                self._conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_cp_audit_tenant_seq ON control_plane_audit (tenant_id, seq)'
                )
                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS model_providers (
                        provider_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        provider_kind TEXT NOT NULL CHECK (provider_kind IN ('openai_compat', 'stub')),
                        base_url TEXT NOT NULL DEFAULT '',
                        api_key_env_var TEXT NOT NULL DEFAULT '',
                        models_json TEXT NOT NULL,
                        tenant_scope TEXT NOT NULL DEFAULT '',
                        enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
                        timeout_seconds REAL NOT NULL DEFAULT 30.0,
                        version INTEGER NOT NULL CHECK (version >= 1),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                self._conn.execute('COMMIT')
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError('control-plane-store-closed')

    @staticmethod
    def _tenant_row_to_dict(row: tuple) -> dict:
        return {
            'tenant_id': str(row[0]),
            'display_name': str(row[1]),
            'state': str(row[2]),
            'metadata': json.loads(str(row[3])),
            'quota': json.loads(str(row[4])),
            'version': int(row[5]),
            'created_at': str(row[6]),
            'updated_at': str(row[7]),
            'archived_at': str(row[8]) if row[8] is not None else None,
        }

    @staticmethod
    def _rbac_row_to_dict(row: tuple) -> dict:
        scope = str(row[0])
        tid = str(row[1])
        return {
            'scope': scope,
            'tenant_id': tid if scope == 'tenant' else None,
            'bindings': json.loads(str(row[2])),
            'version': int(row[3]),
            'updated_by': str(row[4]),
            'updated_at': str(row[5]),
        }

    @staticmethod
    def _audit_row_to_dict(row: tuple) -> dict:
        return {
            'seq': int(row[0]),
            'event_id': str(row[1]),
            'tenant_id': str(row[2]) if row[2] is not None else None,
            'actor_principal_id': str(row[3]),
            'action': str(row[4]),
            'request_digest': str(row[5]),
            'payload': json.loads(str(row[6])),
            'previous_digest': str(row[7]) if row[7] is not None else None,
            'event_digest': str(row[8]),
            'created_at': str(row[9]),
        }

    def _append_audit_in_tx(
        self,
        *,
        tenant_id: Optional[str],
        actor_principal_id: str,
        action: str,
        request_digest: str,
        payload: Mapping[str, Any],
    ) -> dict:
        prev_row = self._conn.execute(
            'SELECT event_digest FROM control_plane_audit ORDER BY seq DESC LIMIT 1'
        ).fetchone()
        previous_digest = str(prev_row[0]) if prev_row is not None else None
        event_id = f'cpe_{secrets.token_hex(12)}'
        created_at = _utc_now_iso()
        payload_dict = dict(payload)
        event_digest = _compute_audit_event_digest(
            event_id=event_id,
            tenant_id=tenant_id,
            actor_principal_id=actor_principal_id,
            action=action,
            request_digest=request_digest,
            payload=payload_dict,
            previous_digest=previous_digest,
            created_at=created_at,
        )
        cur = self._conn.execute(
            """
            INSERT INTO control_plane_audit (
                event_id, tenant_id, actor_principal_id, action,
                request_digest, payload_json, previous_digest, event_digest, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                tenant_id,
                actor_principal_id,
                action,
                request_digest,
                _canonical_json(payload_dict),
                previous_digest,
                event_digest,
                created_at,
            ),
        )
        return {
            'seq': int(cur.lastrowid or 0),
            'event_id': event_id,
            'tenant_id': tenant_id,
            'actor_principal_id': actor_principal_id,
            'action': action,
            'request_digest': request_digest,
            'payload': payload_dict,
            'previous_digest': previous_digest,
            'event_digest': event_digest,
            'created_at': created_at,
        }

    def create_tenant(
        self,
        *,
        tenant_id: str,
        display_name: str,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        d_name = _validate_display_name(display_name)
        actor_id = _validate_id(actor, 'actor')
        norm_meta = normalize_tenant_metadata(metadata)
        norm_quota = normalize_tenant_quota(quota)
        now = _utc_now_iso()
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                existing = self._conn.execute(
                    'SELECT state FROM tenants WHERE tenant_id = ?',
                    (t_id,),
                ).fetchone()
                if existing is not None:
                    raise ControlPlaneConflictError(f'tenant-already-exists:{t_id}:{existing[0]}')
                self._conn.execute(
                    """
                    INSERT INTO tenants (
                        tenant_id, display_name, state, metadata_json, quota_json,
                        version, created_at, updated_at, archived_at
                    ) VALUES (?, ?, 'active', ?, ?, 1, ?, ?, NULL)
                    """,
                    (t_id, d_name, _canonical_json(norm_meta), _canonical_json(norm_quota), now, now),
                )
                self._append_audit_in_tx(
                    tenant_id=t_id,
                    actor_principal_id=actor_id,
                    action='tenant.create',
                    request_digest=request_digest,
                    payload={'tenant_id': t_id, 'display_name': d_name, 'state': 'active', 'version': 1},
                )
                row = self._conn.execute(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM tenants WHERE tenant_id = ?
                    """,
                    (t_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert row is not None
                return self._tenant_row_to_dict(row)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def get_tenant(self, tenant_id: str) -> Optional[dict]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT tenant_id, display_name, state, metadata_json, quota_json,
                       version, created_at, updated_at, archived_at
                FROM tenants WHERE tenant_id = ?
                """,
                (t_id,),
            ).fetchone()
            return self._tenant_row_to_dict(row) if row is not None else None

    def list_tenants(self, *, state: Optional[str] = None) -> List[dict]:
        if state is not None and state not in TENANT_STATES:
            raise ValueError(f'control-plane-invalid-tenant-state:{state}')
        with self._lock:
            self._require_open()
            if state is None:
                rows = self._conn.execute(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM tenants ORDER BY tenant_id ASC
                    """
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM tenants WHERE state = ? ORDER BY tenant_id ASC
                    """,
                    (state,),
                ).fetchall()
            return [self._tenant_row_to_dict(r) for r in rows]

    def update_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                row = self._conn.execute(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM tenants WHERE tenant_id = ?
                    """,
                    (t_id,),
                ).fetchone()
                if row is None:
                    raise ControlPlaneNotFoundError(f'tenant-not-found:{t_id}')
                current = self._tenant_row_to_dict(row)
                if current['state'] == 'archived':
                    raise TenantArchivedError(f'tenant-archived:{t_id}')
                if current['version'] != expected_version:
                    raise ControlPlaneConflictError(
                        f'tenant-version-conflict:{t_id}:expected={expected_version}:actual={current["version"]}'
                    )
                new_display = _validate_display_name(display_name) if display_name is not None else current['display_name']
                new_meta = normalize_tenant_metadata(metadata, base=current['metadata']) if metadata is not None else current['metadata']
                new_quota = normalize_tenant_quota(quota, base=current['quota']) if quota is not None else current['quota']
                new_version = current['version'] + 1
                now = _utc_now_iso()
                self._conn.execute(
                    """
                    UPDATE tenants
                    SET display_name = ?, metadata_json = ?, quota_json = ?, version = ?, updated_at = ?
                    WHERE tenant_id = ? AND version = ?
                    """,
                    (new_display, _canonical_json(new_meta), _canonical_json(new_quota), new_version, now, t_id, expected_version),
                )
                self._append_audit_in_tx(
                    tenant_id=t_id,
                    actor_principal_id=actor_id,
                    action='tenant.update',
                    request_digest=request_digest,
                    payload={
                        'tenant_id': t_id,
                        'old_version': current['version'],
                        'new_version': new_version,
                        'reason': clean_reason,
                    },
                )
                updated = self._conn.execute(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM tenants WHERE tenant_id = ?
                    """,
                    (t_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert updated is not None
                return self._tenant_row_to_dict(updated)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def transition_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        target_state: str,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        if target_state not in TENANT_STATES:
            raise ValueError(f'control-plane-invalid-tenant-state:{target_state}')
        clean_reason = _validate_reason(reason, required=True)
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                row = self._conn.execute(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM tenants WHERE tenant_id = ?
                    """,
                    (t_id,),
                ).fetchone()
                if row is None:
                    raise ControlPlaneNotFoundError(f'tenant-not-found:{t_id}')
                current = self._tenant_row_to_dict(row)
                if current['version'] != expected_version:
                    raise ControlPlaneConflictError(
                        f'tenant-version-conflict:{t_id}:expected={expected_version}:actual={current["version"]}'
                    )
                if target_state not in _ALLOWED_TRANSITIONS.get(current['state'], ()):
                    raise ControlPlaneConflictError(
                        f'tenant-invalid-transition:{t_id}:{current["state"]}->{target_state}'
                    )
                new_version = current['version'] + 1
                now = _utc_now_iso()
                archived_at = now if target_state == 'archived' else current['archived_at']
                self._conn.execute(
                    """
                    UPDATE tenants
                    SET state = ?, version = ?, updated_at = ?, archived_at = ?
                    WHERE tenant_id = ? AND version = ?
                    """,
                    (target_state, new_version, now, archived_at, t_id, expected_version),
                )
                self._append_audit_in_tx(
                    tenant_id=t_id,
                    actor_principal_id=actor_id,
                    action=f'tenant.transition.{target_state}',
                    request_digest=request_digest,
                    payload={
                        'tenant_id': t_id,
                        'from_state': current['state'],
                        'to_state': target_state,
                        'old_version': current['version'],
                        'new_version': new_version,
                        'reason': clean_reason,
                    },
                )
                updated = self._conn.execute(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM tenants WHERE tenant_id = ?
                    """,
                    (t_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert updated is not None
                return self._tenant_row_to_dict(updated)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def get_rbac_policy(self, *, scope: str, tenant_id: Optional[str] = None) -> Optional[dict]:
        norm_scope, norm_tid = _validate_scope_and_tenant(scope, tenant_id)
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
                FROM rbac_policies WHERE scope = ? AND tenant_id = ?
                """,
                (norm_scope, norm_tid),
            ).fetchone()
            return self._rbac_row_to_dict(row) if row is not None else None

    def put_rbac_policy(
        self,
        *,
        scope: str,
        tenant_id: Optional[str] = None,
        expected_version: int,
        bindings: Mapping[str, List[str]],
        actor: str,
        reason: str,
        request_digest: str,
        anti_lockout_validator: Optional[Callable[[Optional[dict], Mapping[str, List[str]], Optional[dict]], None]] = None,
    ) -> dict:
        norm_scope, norm_tid = _validate_scope_and_tenant(scope, tenant_id)
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)
        norm_bindings: Dict[str, List[str]] = {}
        for raw_p, roles in sorted(bindings.items()):
            p_id = _validate_id(raw_p, 'principal_id')
            norm_bindings[p_id] = sorted(set(str(r) for r in roles))
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                tenant_rec: Optional[dict] = None
                if norm_scope == 'tenant':
                    t_row = self._conn.execute(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM tenants WHERE tenant_id = ?
                        """,
                        (norm_tid,),
                    ).fetchone()
                    if t_row is not None:
                        tenant_rec = self._tenant_row_to_dict(t_row)
                existing_row = self._conn.execute(
                    """
                    SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
                    FROM rbac_policies WHERE scope = ? AND tenant_id = ?
                    """,
                    (norm_scope, norm_tid),
                ).fetchone()
                existing_doc = self._rbac_row_to_dict(existing_row) if existing_row is not None else None
                current_version = existing_doc['version'] if existing_doc is not None else 0
                if current_version != expected_version:
                    raise ControlPlaneConflictError(
                        f'rbac-version-conflict:{norm_scope}:{norm_tid}:expected={expected_version}:actual={current_version}'
                    )
                if anti_lockout_validator is not None:
                    anti_lockout_validator(existing_doc, norm_bindings, tenant_rec)
                new_version = current_version + 1
                now = _utc_now_iso()
                if existing_doc is None:
                    self._conn.execute(
                        """
                        INSERT INTO rbac_policies (scope, tenant_id, policy_json, version, updated_by, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (norm_scope, norm_tid, _canonical_json(norm_bindings), new_version, actor_id, now),
                    )
                else:
                    self._conn.execute(
                        """
                        UPDATE rbac_policies
                        SET policy_json = ?, version = ?, updated_by = ?, updated_at = ?
                        WHERE scope = ? AND tenant_id = ? AND version = ?
                        """,
                        (_canonical_json(norm_bindings), new_version, actor_id, now, norm_scope, norm_tid, expected_version),
                    )
                self._append_audit_in_tx(
                    tenant_id=norm_tid if norm_scope == 'tenant' else None,
                    actor_principal_id=actor_id,
                    action=f'rbac.{norm_scope}.update',
                    request_digest=request_digest,
                    payload={
                        'scope': norm_scope,
                        'tenant_id': norm_tid if norm_scope == 'tenant' else None,
                        'old_version': current_version,
                        'new_version': new_version,
                        'principal_count': len(norm_bindings),
                        'reason': clean_reason,
                    },
                )
                row = self._conn.execute(
                    """
                    SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
                    FROM rbac_policies WHERE scope = ? AND tenant_id = ?
                    """,
                    (norm_scope, norm_tid),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert row is not None
                return self._rbac_row_to_dict(row)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def append_audit_event(
        self,
        *,
        tenant_id: Optional[str],
        actor_principal_id: str,
        action: str,
        request_digest: str,
        payload: Mapping[str, Any],
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id') if tenant_id is not None else None
        actor_id = _validate_id(actor_principal_id, 'actor')
        if not isinstance(action, str) or not action.strip() or len(action.strip()) > 128:
            raise ValueError('control-plane-invalid-audit-action')
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                ev = self._append_audit_in_tx(
                    tenant_id=t_id,
                    actor_principal_id=actor_id,
                    action=action.strip(),
                    request_digest=str(request_digest),
                    payload=payload,
                )
                self._conn.execute('COMMIT')
                return ev
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def list_audit_events(
        self,
        *,
        tenant_id: Optional[str] = None,
        limit: int = 100,
        cursor: Optional[str] = None,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id') if tenant_id is not None else None
        if type(limit) is not int or limit < 1 or limit > 500:
            raise ValueError('control-plane-invalid-limit')
        after_seq = 0
        if cursor is not None and cursor != '':
            try:
                after_seq = int(cursor)
            except (TypeError, ValueError) as exc:
                raise ValueError('control-plane-invalid-cursor') from exc
            if after_seq < 0:
                raise ValueError('control-plane-invalid-cursor')
        with self._lock:
            self._require_open()
            if t_id is None:
                rows = self._conn.execute(
                    """
                    SELECT seq, event_id, tenant_id, actor_principal_id, action,
                           request_digest, payload_json, previous_digest, event_digest, created_at
                    FROM control_plane_audit
                    WHERE seq > ?
                    ORDER BY seq ASC
                    LIMIT ?
                    """,
                    (after_seq, limit + 1),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT seq, event_id, tenant_id, actor_principal_id, action,
                           request_digest, payload_json, previous_digest, event_digest, created_at
                    FROM control_plane_audit
                    WHERE tenant_id = ? AND seq > ?
                    ORDER BY seq ASC
                    LIMIT ?
                    """,
                    (t_id, after_seq, limit + 1),
                ).fetchall()
            has_more = len(rows) > limit
            items = [self._audit_row_to_dict(r) for r in rows[:limit]]
            next_cursor = str(items[-1]['seq']) if has_more and items else None
            return {
                'items': items,
                'next_cursor': next_cursor,
            }

    @staticmethod
    def _provider_row_to_dict(row: tuple) -> dict:
        scope = str(row[6])
        return {
            'provider_id': str(row[0]),
            'display_name': str(row[1]),
            'provider_kind': str(row[2]),
            'base_url': str(row[3]),
            'api_key_env_var': str(row[4]),
            'models': json.loads(str(row[5])),
            'tenant_scope': scope if scope else None,
            'enabled': bool(int(row[7])),
            'timeout_seconds': float(row[8]),
            'version': int(row[9]),
            'created_at': str(row[10]),
            'updated_at': str(row[11]),
        }

    def create_model_provider(
        self,
        *,
        provider_id: str,
        display_name: str,
        provider_kind: str,
        base_url: str = '',
        api_key_env_var: str = '',
        models: List[str],
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        timeout_seconds: float = 30.0,
        actor: str,
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        d_name = _validate_display_name(display_name)
        kind = _validate_provider_kind(provider_kind)
        clean_url = _validate_provider_base_url(kind, base_url)
        clean_env = _validate_api_key_env_var(api_key_env_var)
        clean_models = _validate_provider_models(models)
        scope = _validate_optional_tenant_scope(tenant_scope)
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-provider-enabled')
        timeout = _validate_timeout_seconds(timeout_seconds)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                existing = self._conn.execute(
                    'SELECT provider_id FROM model_providers WHERE provider_id = ?',
                    (p_id,),
                ).fetchone()
                if existing is not None:
                    raise ControlPlaneConflictError(f'provider-already-exists:{p_id}')
                self._conn.execute(
                    """
                    INSERT INTO model_providers (
                        provider_id, display_name, provider_kind, base_url, api_key_env_var,
                        models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                    """,
                    (
                        p_id, d_name, kind, clean_url, clean_env,
                        _canonical_json(clean_models), scope, 1 if enabled else 0, timeout, now, now,
                    ),
                )
                self._append_audit_in_tx(
                    tenant_id=scope or None,
                    actor_principal_id=actor_id,
                    action='provider.create',
                    request_digest=request_digest,
                    payload={'provider_id': p_id, 'provider_kind': kind, 'tenant_scope': scope or None, 'version': 1},
                )
                row = self._conn.execute(
                    """
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                    FROM model_providers WHERE provider_id = ?
                    """,
                    (p_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert row is not None
                return self._provider_row_to_dict(row)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def get_model_provider(self, provider_id: str) -> Optional[dict]:
        p_id = _validate_id(provider_id, 'provider_id')
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                       models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                FROM model_providers WHERE provider_id = ?
                """,
                (p_id,),
            ).fetchone()
            return self._provider_row_to_dict(row) if row is not None else None

    def list_model_providers(
        self,
        *,
        tenant_scope: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        scope_filter = _validate_id(tenant_scope, 'tenant_scope') if tenant_scope is not None else None
        with self._lock:
            self._require_open()
            clauses: List[str] = []
            params: List[Any] = []
            if scope_filter is not None:
                clauses.append('tenant_scope = ?')
                params.append(scope_filter)
            if enabled_only:
                clauses.append('enabled = 1')
            where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
            rows = self._conn.execute(
                f"""
                SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                       models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                FROM model_providers {where_sql}
                ORDER BY provider_id ASC
                """,
                tuple(params),
            ).fetchall()
            return [self._provider_row_to_dict(r) for r in rows]

    def update_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key_env_var: Optional[str] = None,
        models: Optional[List[str]] = None,
        enabled: Optional[bool] = None,
        timeout_seconds: Optional[float] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                row = self._conn.execute(
                    """
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                    FROM model_providers WHERE provider_id = ?
                    """,
                    (p_id,),
                ).fetchone()
                if row is None:
                    raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                cur = self._provider_row_to_dict(row)
                if cur['version'] != expected_version:
                    raise ControlPlaneConflictError(
                        f'provider-version-conflict:{p_id}:expected={expected_version}:actual={cur["version"]}'
                    )
                new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                new_url = _validate_provider_base_url(cur['provider_kind'], base_url) if base_url is not None else cur['base_url']
                new_env = _validate_api_key_env_var(api_key_env_var) if api_key_env_var is not None else cur['api_key_env_var']
                new_models = _validate_provider_models(models) if models is not None else cur['models']
                if enabled is not None and type(enabled) is not bool:
                    raise ValueError('control-plane-invalid-provider-enabled')
                new_enabled = enabled if enabled is not None else cur['enabled']
                new_timeout = _validate_timeout_seconds(timeout_seconds) if timeout_seconds is not None else cur['timeout_seconds']
                new_ver = cur['version'] + 1
                now = _utc_now_iso()
                self._conn.execute(
                    """
                    UPDATE model_providers
                    SET display_name = ?, base_url = ?, api_key_env_var = ?, models_json = ?,
                        enabled = ?, timeout_seconds = ?, version = ?, updated_at = ?
                    WHERE provider_id = ? AND version = ?
                    """,
                    (
                        new_display, new_url, new_env, _canonical_json(new_models),
                        1 if new_enabled else 0, new_timeout, new_ver, now, p_id, expected_version,
                    ),
                )
                self._append_audit_in_tx(
                    tenant_id=cur['tenant_scope'],
                    actor_principal_id=actor_id,
                    action='provider.update',
                    request_digest=request_digest,
                    payload={'provider_id': p_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                )
                updated = self._conn.execute(
                    """
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                    FROM model_providers WHERE provider_id = ?
                    """,
                    (p_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert updated is not None
                return self._provider_row_to_dict(updated)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def delete_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                row = self._conn.execute(
                    """
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                    FROM model_providers WHERE provider_id = ?
                    """,
                    (p_id,),
                ).fetchone()
                if row is None:
                    raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                cur = self._provider_row_to_dict(row)
                if cur['version'] != expected_version:
                    raise ControlPlaneConflictError(
                        f'provider-version-conflict:{p_id}:expected={expected_version}:actual={cur["version"]}'
                    )
                self._conn.execute('DELETE FROM model_providers WHERE provider_id = ? AND version = ?', (p_id, expected_version))
                self._append_audit_in_tx(
                    tenant_id=cur['tenant_scope'],
                    actor_principal_id=actor_id,
                    action='provider.delete',
                    request_digest=request_digest,
                    payload={'provider_id': p_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                )
                self._conn.execute('COMMIT')
                return {'deleted': True, 'provider_id': p_id, 'deleted_version': cur['version']}
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def resolve_model_provider(self, *, tenant_id: str, model: str) -> Optional[dict]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(model, str) or not model.strip():
            return None
        providers = self.list_model_providers(enabled_only=True)
        return _select_best_provider(providers, tenant_id=t_id, model=model.strip())

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()


def _validate_postgres_dsn(dsn: str) -> str:
    if not isinstance(dsn, str) or not dsn.strip():
        raise ValueError('postgres-invalid-dsn')
    cleaned = dsn.strip()
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme not in ('postgres', 'postgresql') or not parsed.hostname:
        raise ValueError('postgres-invalid-dsn')
    return cleaned


class PostgresControlPlaneStore:
    """Lazy-import PostgreSQL `ControlPlaneStorePort` adapter over optional Apache-2.0 `asyncpg`."""

    def __init__(self, dsn: str, *, connect_timeout: float = 10.0) -> None:
        self._dsn = _validate_postgres_dsn(dsn)
        self._connect_timeout = max(1.0, float(connect_timeout))
        self._lock = threading.RLock()
        self._closed = False
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run_loop, name='veronica-pg-cp', daemon=True)
        self._thread.start()
        self._pool: Any = None
        try:
            self._run(self._async_init())
        except Exception:
            self.close()
            raise

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def _run(self, coro: Any) -> Any:
        fut: concurrent.futures.Future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return fut.result(timeout=max(30.0, self._connect_timeout * 3.0))

    async def _async_init(self) -> None:
        try:
            import asyncpg  # type: ignore[import-not-found]
        except Exception as exc:
            raise RuntimeError('postgres-asyncpg-dependency-missing') from exc
        self._pool = await asyncpg.create_pool(
            dsn=self._dsn,
            min_size=1,
            max_size=4,
            timeout=self._connect_timeout,
        )
        async with self._pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_tenants (
                        tenant_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        state TEXT NOT NULL CHECK (state IN ('active', 'suspended', 'archived')),
                        metadata_json TEXT NOT NULL,
                        quota_json TEXT NOT NULL,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        archived_at TEXT NULL
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_rbac_policies (
                        scope TEXT NOT NULL CHECK (scope IN ('platform', 'tenant')),
                        tenant_id TEXT NOT NULL DEFAULT '',
                        policy_json TEXT NOT NULL,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        updated_by TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        PRIMARY KEY (scope, tenant_id)
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_audit (
                        seq BIGSERIAL PRIMARY KEY,
                        event_id TEXT NOT NULL UNIQUE,
                        tenant_id TEXT NULL,
                        actor_principal_id TEXT NOT NULL,
                        action TEXT NOT NULL,
                        request_digest TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        previous_digest TEXT NULL,
                        event_digest TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_audit_tenant_seq ON veronica_cp_audit (tenant_id, seq)'
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_model_providers (
                        provider_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        provider_kind TEXT NOT NULL CHECK (provider_kind IN ('openai_compat', 'stub')),
                        base_url TEXT NOT NULL DEFAULT '',
                        api_key_env_var TEXT NOT NULL DEFAULT '',
                        models_json TEXT NOT NULL,
                        tenant_scope TEXT NOT NULL DEFAULT '',
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        timeout_seconds DOUBLE PRECISION NOT NULL DEFAULT 30.0,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError('control-plane-store-closed')

    @staticmethod
    def _tenant_row_to_dict(row: Any) -> dict:
        return {
            'tenant_id': str(row['tenant_id']),
            'display_name': str(row['display_name']),
            'state': str(row['state']),
            'metadata': json.loads(str(row['metadata_json'])),
            'quota': json.loads(str(row['quota_json'])),
            'version': int(row['version']),
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
            'archived_at': str(row['archived_at']) if row['archived_at'] is not None else None,
        }

    @staticmethod
    def _rbac_row_to_dict(row: Any) -> dict:
        scope = str(row['scope'])
        tid = str(row['tenant_id'])
        return {
            'scope': scope,
            'tenant_id': tid if scope == 'tenant' else None,
            'bindings': json.loads(str(row['policy_json'])),
            'version': int(row['version']),
            'updated_by': str(row['updated_by']),
            'updated_at': str(row['updated_at']),
        }

    @staticmethod
    def _audit_row_to_dict(row: Any) -> dict:
        return {
            'seq': int(row['seq']),
            'event_id': str(row['event_id']),
            'tenant_id': str(row['tenant_id']) if row['tenant_id'] is not None else None,
            'actor_principal_id': str(row['actor_principal_id']),
            'action': str(row['action']),
            'request_digest': str(row['request_digest']),
            'payload': json.loads(str(row['payload_json'])),
            'previous_digest': str(row['previous_digest']) if row['previous_digest'] is not None else None,
            'event_digest': str(row['event_digest']),
            'created_at': str(row['created_at']),
        }

    async def _append_audit_in_tx(
        self,
        conn: Any,
        *,
        tenant_id: Optional[str],
        actor_principal_id: str,
        action: str,
        request_digest: str,
        payload: Mapping[str, Any],
    ) -> dict:
        await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', _PG_AUDIT_CHAIN_LOCK[0], _PG_AUDIT_CHAIN_LOCK[1])
        prev_row = await conn.fetchrow('SELECT event_digest FROM veronica_cp_audit ORDER BY seq DESC LIMIT 1')
        previous_digest = str(prev_row['event_digest']) if prev_row is not None else None
        event_id = f'cpe_{secrets.token_hex(12)}'
        created_at = _utc_now_iso()
        payload_dict = dict(payload)
        event_digest = _compute_audit_event_digest(
            event_id=event_id,
            tenant_id=tenant_id,
            actor_principal_id=actor_principal_id,
            action=action,
            request_digest=request_digest,
            payload=payload_dict,
            previous_digest=previous_digest,
            created_at=created_at,
        )
        row = await conn.fetchrow(
            """
            INSERT INTO veronica_cp_audit (
                event_id, tenant_id, actor_principal_id, action,
                request_digest, payload_json, previous_digest, event_digest, created_at
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
            RETURNING seq, event_id, tenant_id, actor_principal_id, action,
                      request_digest, payload_json, previous_digest, event_digest, created_at
            """,
            event_id,
            tenant_id,
            actor_principal_id,
            action,
            request_digest,
            _canonical_json(payload_dict),
            previous_digest,
            event_digest,
            created_at,
        )
        return self._audit_row_to_dict(row)

    def create_tenant(
        self,
        *,
        tenant_id: str,
        display_name: str,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        d_name = _validate_display_name(display_name)
        actor_id = _validate_id(actor, 'actor')
        norm_meta = normalize_tenant_metadata(metadata)
        norm_quota = normalize_tenant_quota(quota)
        now = _utc_now_iso()

        async def _op() -> dict:
            t_lock = _pg_lock_keys(f'veronica:cp:tenant:{t_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', t_lock[0], t_lock[1])
                    existing = await conn.fetchrow(
                        'SELECT state FROM veronica_cp_tenants WHERE tenant_id = $1 FOR UPDATE',
                        t_id,
                    )
                    if existing is not None:
                        raise ControlPlaneConflictError(f'tenant-already-exists:{t_id}:{existing["state"]}')
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_tenants (
                            tenant_id, display_name, state, metadata_json, quota_json,
                            version, created_at, updated_at, archived_at
                        ) VALUES ($1, $2, 'active', $3, $4, 1, $5, $5, NULL)
                        RETURNING tenant_id, display_name, state, metadata_json, quota_json,
                                  version, created_at, updated_at, archived_at
                        """,
                        t_id,
                        d_name,
                        _canonical_json(norm_meta),
                        _canonical_json(norm_quota),
                        now,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_id,
                        actor_principal_id=actor_id,
                        action='tenant.create',
                        request_digest=request_digest,
                        payload={'tenant_id': t_id, 'display_name': d_name, 'state': 'active', 'version': 1},
                    )
                    return self._tenant_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_tenant(self, tenant_id: str) -> Optional[dict]:
        t_id = _validate_id(tenant_id, 'tenant_id')

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT tenant_id, display_name, state, metadata_json, quota_json,
                           version, created_at, updated_at, archived_at
                    FROM veronica_cp_tenants WHERE tenant_id = $1
                    """,
                    t_id,
                )
                return self._tenant_row_to_dict(row) if row is not None else None

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_tenants(self, *, state: Optional[str] = None) -> List[dict]:
        if state is not None and state not in TENANT_STATES:
            raise ValueError(f'control-plane-invalid-tenant-state:{state}')

        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                if state is None:
                    rows = await conn.fetch(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM veronica_cp_tenants ORDER BY tenant_id ASC
                        """
                    )
                else:
                    rows = await conn.fetch(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM veronica_cp_tenants WHERE state = $1 ORDER BY tenant_id ASC
                        """,
                        state,
                    )
                return [self._tenant_row_to_dict(r) for r in rows]

        with self._lock:
            self._require_open()
            return self._run(_op())

    def update_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM veronica_cp_tenants WHERE tenant_id = $1 FOR UPDATE
                        """,
                        t_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'tenant-not-found:{t_id}')
                    current = self._tenant_row_to_dict(row)
                    if current['state'] == 'archived':
                        raise TenantArchivedError(f'tenant-archived:{t_id}')
                    if current['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'tenant-version-conflict:{t_id}:expected={expected_version}:actual={current["version"]}'
                        )
                    new_display = _validate_display_name(display_name) if display_name is not None else current['display_name']
                    new_meta = normalize_tenant_metadata(metadata, base=current['metadata']) if metadata is not None else current['metadata']
                    new_quota = normalize_tenant_quota(quota, base=current['quota']) if quota is not None else current['quota']
                    new_version = current['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_tenants
                        SET display_name = $1, metadata_json = $2, quota_json = $3, version = $4, updated_at = $5
                        WHERE tenant_id = $6 AND version = $7
                        RETURNING tenant_id, display_name, state, metadata_json, quota_json,
                                  version, created_at, updated_at, archived_at
                        """,
                        new_display,
                        _canonical_json(new_meta),
                        _canonical_json(new_quota),
                        new_version,
                        now,
                        t_id,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_id,
                        actor_principal_id=actor_id,
                        action='tenant.update',
                        request_digest=request_digest,
                        payload={
                            'tenant_id': t_id,
                            'old_version': current['version'],
                            'new_version': new_version,
                            'reason': clean_reason,
                        },
                    )
                    return self._tenant_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def transition_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        target_state: str,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        if target_state not in TENANT_STATES:
            raise ValueError(f'control-plane-invalid-tenant-state:{target_state}')
        clean_reason = _validate_reason(reason, required=True)

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    row = await conn.fetchrow(
                        """
                        SELECT tenant_id, display_name, state, metadata_json, quota_json,
                               version, created_at, updated_at, archived_at
                        FROM veronica_cp_tenants WHERE tenant_id = $1 FOR UPDATE
                        """,
                        t_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'tenant-not-found:{t_id}')
                    current = self._tenant_row_to_dict(row)
                    if current['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'tenant-version-conflict:{t_id}:expected={expected_version}:actual={current["version"]}'
                        )
                    if target_state not in _ALLOWED_TRANSITIONS.get(current['state'], ()):
                        raise ControlPlaneConflictError(
                            f'tenant-invalid-transition:{t_id}:{current["state"]}->{target_state}'
                        )
                    new_version = current['version'] + 1
                    now = _utc_now_iso()
                    archived_at = now if target_state == 'archived' else current['archived_at']
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_tenants
                        SET state = $1, version = $2, updated_at = $3, archived_at = $4
                        WHERE tenant_id = $5 AND version = $6
                        RETURNING tenant_id, display_name, state, metadata_json, quota_json,
                                  version, created_at, updated_at, archived_at
                        """,
                        target_state,
                        new_version,
                        now,
                        archived_at,
                        t_id,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_id,
                        actor_principal_id=actor_id,
                        action=f'tenant.transition.{target_state}',
                        request_digest=request_digest,
                        payload={
                            'tenant_id': t_id,
                            'from_state': current['state'],
                            'to_state': target_state,
                            'old_version': current['version'],
                            'new_version': new_version,
                            'reason': clean_reason,
                        },
                    )
                    return self._tenant_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_rbac_policy(self, *, scope: str, tenant_id: Optional[str] = None) -> Optional[dict]:
        norm_scope, norm_tid = _validate_scope_and_tenant(scope, tenant_id)

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
                    FROM veronica_cp_rbac_policies WHERE scope = $1 AND tenant_id = $2
                    """,
                    norm_scope,
                    norm_tid,
                )
                return self._rbac_row_to_dict(row) if row is not None else None

        with self._lock:
            self._require_open()
            return self._run(_op())

    def put_rbac_policy(
        self,
        *,
        scope: str,
        tenant_id: Optional[str] = None,
        expected_version: int,
        bindings: Mapping[str, List[str]],
        actor: str,
        reason: str,
        request_digest: str,
        anti_lockout_validator: Optional[Callable[[Optional[dict], Mapping[str, List[str]], Optional[dict]], None]] = None,
    ) -> dict:
        norm_scope, norm_tid = _validate_scope_and_tenant(scope, tenant_id)
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 0:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)
        norm_bindings: Dict[str, List[str]] = {}
        for raw_p, roles in sorted(bindings.items()):
            p_id = _validate_id(raw_p, 'principal_id')
            norm_bindings[p_id] = sorted(set(str(r) for r in roles))

        async def _op() -> dict:
            r_lock = _pg_lock_keys(f'veronica:cp:rbac:{norm_scope}:{norm_tid}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', r_lock[0], r_lock[1])
                    tenant_rec: Optional[dict] = None
                    if norm_scope == 'tenant':
                        t_row = await conn.fetchrow(
                            """
                            SELECT tenant_id, display_name, state, metadata_json, quota_json,
                                   version, created_at, updated_at, archived_at
                            FROM veronica_cp_tenants WHERE tenant_id = $1 FOR UPDATE
                            """,
                            norm_tid,
                        )
                        if t_row is not None:
                            tenant_rec = self._tenant_row_to_dict(t_row)
                    existing_row = await conn.fetchrow(
                        """
                        SELECT scope, tenant_id, policy_json, version, updated_by, updated_at
                        FROM veronica_cp_rbac_policies WHERE scope = $1 AND tenant_id = $2 FOR UPDATE
                        """,
                        norm_scope,
                        norm_tid,
                    )
                    existing_doc = self._rbac_row_to_dict(existing_row) if existing_row is not None else None
                    current_version = existing_doc['version'] if existing_doc is not None else 0
                    if current_version != expected_version:
                        raise ControlPlaneConflictError(
                            f'rbac-version-conflict:{norm_scope}:{norm_tid}:expected={expected_version}:actual={current_version}'
                        )
                    if anti_lockout_validator is not None:
                        anti_lockout_validator(existing_doc, norm_bindings, tenant_rec)
                    new_version = current_version + 1
                    now = _utc_now_iso()
                    if existing_doc is None:
                        row = await conn.fetchrow(
                            """
                            INSERT INTO veronica_cp_rbac_policies (
                                scope, tenant_id, policy_json, version, updated_by, updated_at
                            ) VALUES ($1, $2, $3, $4, $5, $6)
                            RETURNING scope, tenant_id, policy_json, version, updated_by, updated_at
                            """,
                            norm_scope,
                            norm_tid,
                            _canonical_json(norm_bindings),
                            new_version,
                            actor_id,
                            now,
                        )
                    else:
                        row = await conn.fetchrow(
                            """
                            UPDATE veronica_cp_rbac_policies
                            SET policy_json = $1, version = $2, updated_by = $3, updated_at = $4
                            WHERE scope = $5 AND tenant_id = $6 AND version = $7
                            RETURNING scope, tenant_id, policy_json, version, updated_by, updated_at
                            """,
                            _canonical_json(norm_bindings),
                            new_version,
                            actor_id,
                            now,
                            norm_scope,
                            norm_tid,
                            expected_version,
                        )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=norm_tid if norm_scope == 'tenant' else None,
                        actor_principal_id=actor_id,
                        action=f'rbac.{norm_scope}.update',
                        request_digest=request_digest,
                        payload={
                            'scope': norm_scope,
                            'tenant_id': norm_tid if norm_scope == 'tenant' else None,
                            'old_version': current_version,
                            'new_version': new_version,
                            'principal_count': len(norm_bindings),
                            'reason': clean_reason,
                        },
                    )
                    return self._rbac_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def append_audit_event(
        self,
        *,
        tenant_id: Optional[str],
        actor_principal_id: str,
        action: str,
        request_digest: str,
        payload: Mapping[str, Any],
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id') if tenant_id is not None else None
        actor_id = _validate_id(actor_principal_id, 'actor')
        if not isinstance(action, str) or not action.strip() or len(action.strip()) > 128:
            raise ValueError('control-plane-invalid-audit-action')

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    return await self._append_audit_in_tx(
                        conn,
                        tenant_id=t_id,
                        actor_principal_id=actor_id,
                        action=action.strip(),
                        request_digest=str(request_digest),
                        payload=payload,
                    )

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_audit_events(
        self,
        *,
        tenant_id: Optional[str] = None,
        limit: int = 100,
        cursor: Optional[str] = None,
    ) -> dict:
        t_id = _validate_id(tenant_id, 'tenant_id') if tenant_id is not None else None
        if type(limit) is not int or limit < 1 or limit > 500:
            raise ValueError('control-plane-invalid-limit')
        after_seq = 0
        if cursor is not None and cursor != '':
            try:
                after_seq = int(cursor)
            except (TypeError, ValueError) as exc:
                raise ValueError('control-plane-invalid-cursor') from exc
            if after_seq < 0:
                raise ValueError('control-plane-invalid-cursor')

        async def _op() -> dict:
            async with self._pool.acquire() as conn:
                if t_id is None:
                    rows = await conn.fetch(
                        """
                        SELECT seq, event_id, tenant_id, actor_principal_id, action,
                               request_digest, payload_json, previous_digest, event_digest, created_at
                        FROM veronica_cp_audit
                        WHERE seq > $1
                        ORDER BY seq ASC
                        LIMIT $2
                        """,
                        after_seq,
                        limit + 1,
                    )
                else:
                    rows = await conn.fetch(
                        """
                        SELECT seq, event_id, tenant_id, actor_principal_id, action,
                               request_digest, payload_json, previous_digest, event_digest, created_at
                        FROM veronica_cp_audit
                        WHERE tenant_id = $1 AND seq > $2
                        ORDER BY seq ASC
                        LIMIT $3
                        """,
                        t_id,
                        after_seq,
                        limit + 1,
                    )
                has_more = len(rows) > limit
                items = [self._audit_row_to_dict(r) for r in rows[:limit]]
                next_cursor = str(items[-1]['seq']) if has_more and items else None
                return {
                    'items': items,
                    'next_cursor': next_cursor,
                }

        with self._lock:
            self._require_open()
            return self._run(_op())

    @staticmethod
    def _provider_row_to_dict(row: Any) -> dict:
        scope = str(row['tenant_scope'])
        return {
            'provider_id': str(row['provider_id']),
            'display_name': str(row['display_name']),
            'provider_kind': str(row['provider_kind']),
            'base_url': str(row['base_url']),
            'api_key_env_var': str(row['api_key_env_var']),
            'models': json.loads(str(row['models_json'])),
            'tenant_scope': scope if scope else None,
            'enabled': bool(row['enabled']),
            'timeout_seconds': float(row['timeout_seconds']),
            'version': int(row['version']),
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
        }

    def create_model_provider(
        self,
        *,
        provider_id: str,
        display_name: str,
        provider_kind: str,
        base_url: str = '',
        api_key_env_var: str = '',
        models: List[str],
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        timeout_seconds: float = 30.0,
        actor: str,
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        d_name = _validate_display_name(display_name)
        kind = _validate_provider_kind(provider_kind)
        clean_url = _validate_provider_base_url(kind, base_url)
        clean_env = _validate_api_key_env_var(api_key_env_var)
        clean_models = _validate_provider_models(models)
        scope = _validate_optional_tenant_scope(tenant_scope)
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-provider-enabled')
        timeout = _validate_timeout_seconds(timeout_seconds)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    existing = await conn.fetchrow(
                        'SELECT provider_id FROM veronica_cp_model_providers WHERE provider_id = $1 FOR UPDATE',
                        p_id,
                    )
                    if existing is not None:
                        raise ControlPlaneConflictError(f'provider-already-exists:{p_id}')
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_model_providers (
                            provider_id, display_name, provider_kind, base_url, api_key_env_var,
                            models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 1, $10, $10)
                        RETURNING provider_id, display_name, provider_kind, base_url, api_key_env_var,
                                  models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                        """,
                        p_id, d_name, kind, clean_url, clean_env,
                        _canonical_json(clean_models), scope, enabled, timeout, now,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=scope or None,
                        actor_principal_id=actor_id,
                        action='provider.create',
                        request_digest=request_digest,
                        payload={'provider_id': p_id, 'provider_kind': kind, 'tenant_scope': scope or None, 'version': 1},
                    )
                    return self._provider_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_model_provider(self, provider_id: str) -> Optional[dict]:
        p_id = _validate_id(provider_id, 'provider_id')

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                    FROM veronica_cp_model_providers WHERE provider_id = $1
                    """,
                    p_id,
                )
                return self._provider_row_to_dict(row) if row is not None else None

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_model_providers(
        self,
        *,
        tenant_scope: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        scope_filter = _validate_id(tenant_scope, 'tenant_scope') if tenant_scope is not None else None

        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                clauses: List[str] = []
                params: List[Any] = []
                if scope_filter is not None:
                    params.append(scope_filter)
                    clauses.append(f'tenant_scope = ${len(params)}')
                if enabled_only:
                    clauses.append('enabled = TRUE')
                where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
                rows = await conn.fetch(
                    f"""
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                    FROM veronica_cp_model_providers {where_sql}
                    ORDER BY provider_id ASC
                    """,
                    *params,
                )
                return [self._provider_row_to_dict(r) for r in rows]

        with self._lock:
            self._require_open()
            return self._run(_op())

    def update_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key_env_var: Optional[str] = None,
        models: Optional[List[str]] = None,
        enabled: Optional[bool] = None,
        timeout_seconds: Optional[float] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                               models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                        FROM veronica_cp_model_providers WHERE provider_id = $1 FOR UPDATE
                        """,
                        p_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                    cur = self._provider_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'provider-version-conflict:{p_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                    new_url = _validate_provider_base_url(cur['provider_kind'], base_url) if base_url is not None else cur['base_url']
                    new_env = _validate_api_key_env_var(api_key_env_var) if api_key_env_var is not None else cur['api_key_env_var']
                    new_models = _validate_provider_models(models) if models is not None else cur['models']
                    if enabled is not None and type(enabled) is not bool:
                        raise ValueError('control-plane-invalid-provider-enabled')
                    new_enabled = enabled if enabled is not None else cur['enabled']
                    new_timeout = _validate_timeout_seconds(timeout_seconds) if timeout_seconds is not None else cur['timeout_seconds']
                    new_ver = cur['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_model_providers
                        SET display_name = $1, base_url = $2, api_key_env_var = $3, models_json = $4,
                            enabled = $5, timeout_seconds = $6, version = $7, updated_at = $8
                        WHERE provider_id = $9 AND version = $10
                        RETURNING provider_id, display_name, provider_kind, base_url, api_key_env_var,
                                  models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                        """,
                        new_display, new_url, new_env, _canonical_json(new_models),
                        new_enabled, new_timeout, new_ver, now, p_id, expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='provider.update',
                        request_digest=request_digest,
                        payload={'provider_id': p_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                    )
                    return self._provider_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def delete_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        p_id = _validate_id(provider_id, 'provider_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)

        async def _op() -> dict:
            p_lock = _pg_lock_keys(f'veronica:cp:provider:{p_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', p_lock[0], p_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                               models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                        FROM veronica_cp_model_providers WHERE provider_id = $1 FOR UPDATE
                        """,
                        p_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                    cur = self._provider_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'provider-version-conflict:{p_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    await conn.execute(
                        'DELETE FROM veronica_cp_model_providers WHERE provider_id = $1 AND version = $2',
                        p_id,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='provider.delete',
                        request_digest=request_digest,
                        payload={'provider_id': p_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                    )
                    return {'deleted': True, 'provider_id': p_id, 'deleted_version': cur['version']}

        with self._lock:
            self._require_open()
            return self._run(_op())

    def resolve_model_provider(self, *, tenant_id: str, model: str) -> Optional[dict]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(model, str) or not model.strip():
            return None
        providers = self.list_model_providers(enabled_only=True)
        return _select_best_provider(providers, tenant_id=t_id, model=model.strip())

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            pool = self._pool
            self._pool = None
            if pool is not None and self._loop.is_running():
                try:
                    self._run(pool.close())
                except Exception:
                    pass
            if self._loop.is_running():
                self._loop.call_soon_threadsafe(self._loop.stop)
            if self._thread.is_alive():
                self._thread.join(timeout=5.0)
            if not self._loop.is_closed():
                self._loop.close()
