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
_MODEL_ROLE_ID_RE = re.compile(r'^[a-z][a-z0-9_-]{1,63}\Z')
_CAPABILITY_TOKEN_RE = re.compile(r'^[a-z][a-z0-9_:-]{1,63}\Z')
_ENV_VAR_RE = re.compile(r'^[A-Z][A-Z0-9_]{1,63}\Z')
_MODEL_PATTERN_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,126}\*?\Z')
_OFFERING_MODEL_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}\Z')
_PROVIDER_KINDS: Tuple[str, ...] = ('openai_compat', 'stub')
_MAX_DESCRIPTION_LEN = 512

BUILTIN_MODEL_ROLES: Tuple[Mapping[str, Any], ...] = (
    {
        'role_id': 'text_chat',
        'display_name': 'Text Chat & Tool Calling',
        'description': 'General text dialogue, reasoning, and governed tool calling.',
        'default_input_modalities': ('text',),
        'default_output_modalities': ('text', 'tool_call'),
        'allowed_completion_modes': ('sync', 'sse'),
        'default_usage_dimension': 'tokens',
        'default_allow_tool_calls': True,
        'require_structured_output': False,
        'metadata': {'category': 'foundation', 'extensible': True},
    },
    {
        'role_id': 'vision_understand',
        'display_name': 'Vision & Image Understanding',
        'description': 'Multimodal image and document comprehension with structured extraction.',
        'default_input_modalities': ('text', 'image'),
        'default_output_modalities': ('text', 'json'),
        'allowed_completion_modes': ('sync', 'sse'),
        'default_usage_dimension': 'tokens',
        'default_allow_tool_calls': True,
        'require_structured_output': False,
        'metadata': {'category': 'multimodal', 'extensible': True},
    },
    {
        'role_id': 'image_generation',
        'display_name': 'Image Generation',
        'description': 'Text-to-image and image-conditioned visual asset synthesis.',
        'default_input_modalities': ('text', 'image'),
        'default_output_modalities': ('artifact:image',),
        'allowed_completion_modes': ('sync', 'async_job'),
        'default_usage_dimension': 'images',
        'default_allow_tool_calls': False,
        'require_structured_output': False,
        'metadata': {'category': 'generative_media', 'extensible': True},
    },
    {
        'role_id': 'judge_arbiter',
        'display_name': 'Judge / Arbiter (JEV)',
        'description': 'Deterministic evaluation, safety arbitration, and structured verdict scoring without tool side effects.',
        'default_input_modalities': ('text',),
        'default_output_modalities': ('structured_verdict',),
        'allowed_completion_modes': ('sync',),
        'default_usage_dimension': 'evals',
        'default_allow_tool_calls': False,
        'require_structured_output': True,
        'metadata': {'category': 'governance_eval', 'extensible': True},
    },
    {
        'role_id': 'video_generation',
        'display_name': 'Video Generation',
        'description': 'Asynchronous video synthesis from text or reference frames.',
        'default_input_modalities': ('text', 'image'),
        'default_output_modalities': ('artifact:video',),
        'allowed_completion_modes': ('async_job',),
        'default_usage_dimension': 'video_seconds',
        'default_allow_tool_calls': False,
        'require_structured_output': False,
        'metadata': {'category': 'generative_media', 'extensible': True},
    },
    {
        'role_id': 'realtime_interactive',
        'display_name': 'Realtime Interactive',
        'description': 'Low-latency bidirectional audio/video/text interactive session models (reserved for Realtime Broker).',
        'default_input_modalities': ('audio', 'text'),
        'default_output_modalities': ('audio', 'text', 'action_intent'),
        'allowed_completion_modes': ('realtime',),
        'default_usage_dimension': 'session_seconds',
        'default_allow_tool_calls': True,
        'require_structured_output': False,
        'metadata': {'category': 'realtime', 'extensible': True},
    },
)


def default_builtin_model_roles() -> List[dict]:
    """Return canonical copies of built-in seed model roles (open for dynamic extension)."""
    out: List[dict] = []
    for spec in BUILTIN_MODEL_ROLES:
        out.append({
            'role_id': str(spec['role_id']),
            'display_name': str(spec['display_name']),
            'description': str(spec['description']),
            'default_input_modalities': list(spec['default_input_modalities']),
            'default_output_modalities': list(spec['default_output_modalities']),
            'allowed_completion_modes': list(spec['allowed_completion_modes']),
            'default_usage_dimension': str(spec['default_usage_dimension']),
            'default_allow_tool_calls': bool(spec['default_allow_tool_calls']),
            'require_structured_output': bool(spec['require_structured_output']),
            'builtin': True,
            'enabled': True,
            'version': 1,
            'metadata': dict(spec['metadata']),
            'created_at': '',
            'updated_at': '',
        })
    return out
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

    def create_model_role(
        self,
        *,
        role_id: str,
        display_name: str,
        description: str = '',
        default_input_modalities: List[str],
        default_output_modalities: List[str],
        allowed_completion_modes: List[str],
        default_usage_dimension: str,
        default_allow_tool_calls: bool = True,
        require_structured_output: bool = False,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_model_role(self, role_id: str) -> Optional[dict]:
        ...

    def list_model_roles(self, *, enabled_only: bool = False) -> List[dict]:
        ...

    def update_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        default_input_modalities: Optional[List[str]] = None,
        default_output_modalities: Optional[List[str]] = None,
        allowed_completion_modes: Optional[List[str]] = None,
        default_usage_dimension: Optional[str] = None,
        default_allow_tool_calls: Optional[bool] = None,
        require_structured_output: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        ...

    def delete_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def create_model_offering(
        self,
        *,
        offering_id: str,
        provider_id: str,
        model_id: str,
        display_name: str,
        model_role: str,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: int = 128000,
        priority: int = 100,
        allow_tool_calls: Optional[bool] = None,
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_model_offering(self, offering_id: str) -> Optional[dict]:
        ...

    def list_model_offerings(
        self,
        *,
        tenant_scope: Optional[str] = None,
        model_role: Optional[str] = None,
        provider_id: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        ...

    def update_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        provider_id: Optional[str] = None,
        model_id: Optional[str] = None,
        display_name: Optional[str] = None,
        model_role: Optional[str] = None,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: Optional[int] = None,
        priority: Optional[int] = None,
        allow_tool_calls: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        ...

    def delete_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def resolve_model_offering(
        self,
        *,
        tenant_id: str,
        model_role: str,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        required_completion_mode: Optional[str] = None,
        allowed_models: Optional[List[str]] = None,
        explicit_model: Optional[str] = None,
    ) -> dict:
        ...

    def inspect_explicit_model(self, *, tenant_id: str, model: str) -> dict:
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


def _validate_model_role_id(value: object) -> str:
    if not isinstance(value, str) or _MODEL_ROLE_ID_RE.fullmatch(value) is None:
        raise ValueError('control-plane-invalid-model-role-id')
    return value


def _validate_capability_token(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f'control-plane-invalid-{field}')
    cleaned = value.strip().lower()
    if not cleaned or _CAPABILITY_TOKEN_RE.fullmatch(cleaned) is None:
        raise ValueError(f'control-plane-invalid-{field}:{value}')
    return cleaned


def _validate_capability_token_list(
    raw: object,
    field: str,
    *,
    allow_empty: bool = False,
    max_items: int = 32,
) -> List[str]:
    if not isinstance(raw, list) or len(raw) > max_items:
        raise ValueError(f'control-plane-invalid-{field}')
    out: List[str] = []
    seen: set[str] = set()
    for item in raw:
        tok = _validate_capability_token(item, field)
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    if not allow_empty and not out:
        raise ValueError(f'control-plane-invalid-{field}')
    return out


def _validate_offering_model_id(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError('control-plane-invalid-offering-model-id')
    cleaned = value.strip()
    if not cleaned or _OFFERING_MODEL_ID_RE.fullmatch(cleaned) is None:
        raise ValueError(f'control-plane-invalid-offering-model-id:{value}')
    return cleaned


def _validate_role_description(value: object) -> str:
    if value is None:
        return ''
    if not isinstance(value, str):
        raise ValueError('control-plane-invalid-description')
    cleaned = value.strip()
    if len(cleaned) > _MAX_DESCRIPTION_LEN:
        raise ValueError('control-plane-invalid-description')
    return cleaned


def _validate_context_window(value: object) -> int:
    if type(value) is not int or value < 1 or value > 100_000_000:
        raise ValueError('control-plane-invalid-context-window')
    return value


def _validate_priority(value: object) -> int:
    if type(value) is not int or value < 0 or value > 100_000:
        raise ValueError('control-plane-invalid-priority')
    return value


def _validate_extensible_metadata(raw: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise ValueError('control-plane-invalid-metadata')
    if len(raw) > 64:
        raise ValueError('control-plane-invalid-metadata')
    try:
        serialized = _canonical_json(dict(raw))
    except (TypeError, ValueError) as exc:
        raise ValueError('control-plane-invalid-metadata') from exc
    if len(serialized.encode('utf-8')) > _MAX_METADATA_JSON_BYTES:
        raise ValueError('control-plane-metadata-too-large')
    return json.loads(serialized)


def compute_effective_offering_guardrails(role_rec: Mapping[str, Any], offering_rec: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute fail-closed effective guardrails intersecting Role policy and Offering config."""
    role_allow_tools = bool(role_rec.get('default_allow_tool_calls', False))
    offering_allow_tools = bool(offering_rec.get('allow_tool_calls', False))
    return {
        'allow_tool_calls': bool(role_allow_tools and offering_allow_tools),
        'require_structured_output': bool(role_rec.get('require_structured_output', False)),
        'completion_mode': str(offering_rec.get('completion_mode', '')),
        'usage_dimension': str(offering_rec.get('usage_dimension', '')),
        'model_role': str(offering_rec.get('model_role', '')),
    }


def _offering_rank_key(offering: Mapping[str, Any], provider: Mapping[str, Any], tenant_id: str) -> Tuple[int, int, int, str]:
    # Tenant-scoped offering wins, then lower priority wins, then tenant-scoped provider, then offering_id ASC.
    off_scope_rank = 0 if offering.get('tenant_scope') == tenant_id else 1
    prov_scope_rank = 0 if provider.get('tenant_scope') == tenant_id else 1
    return (off_scope_rank, int(offering.get('priority', 100)), prov_scope_rank, str(offering.get('offering_id', '')))


def _select_provider_for_model(
    providers: List[dict],
    offerings: List[dict],
    *,
    tenant_id: str,
    model: str,
    roles: Optional[List[dict]] = None,
) -> Optional[dict]:
    """Resolve provider via offerings first (fail-closed if registered offerings are disabled), else legacy pattern."""
    prov_by_id = {
        p['provider_id']: p
        for p in providers
        if p.get('enabled') and (p.get('tenant_scope') is None or p.get('tenant_scope') == tenant_id)
    }
    role_by_id = {r['role_id']: r for r in roles} if roles is not None else None
    matched_pairs: List[Tuple[Tuple[int, int, int, str], dict]] = []
    any_registered_in_scope = False
    for off in offerings:
        if off.get('model_id') != model:
            continue
        off_scope = off.get('tenant_scope')
        if off_scope is not None and off_scope != tenant_id:
            continue
        any_registered_in_scope = True
        if not off.get('enabled'):
            continue
        if role_by_id is not None:
            r_rec = role_by_id.get(off.get('model_role', ''))
            if r_rec is None or not r_rec.get('enabled'):
                continue
        prov = prov_by_id.get(off.get('provider_id', ''))
        if prov is None:
            continue
        matched_pairs.append((_offering_rank_key(off, prov, tenant_id), prov))
    if matched_pairs:
        matched_pairs.sort(key=lambda item: item[0])
        return matched_pairs[0][1]
    if any_registered_in_scope:
        # Registered offerings exist in scope for this model, but all are disabled/unavailable -> fail closed.
        return None
    return _select_best_provider(providers, tenant_id=tenant_id, model=model)


def inspect_explicit_model_from_records(
    *,
    roles: List[dict],
    offerings: List[dict],
    providers: List[dict],
    tenant_id: str,
    model: str,
) -> dict:
    """Inspect all registered offerings (enabled and disabled) in scope for an explicit model_id."""
    t_id = _validate_id(tenant_id, 'tenant_id')
    clean_model = _validate_offering_model_id(model)
    role_by_id = {r['role_id']: r for r in roles}
    prov_by_id = {p['provider_id']: p for p in providers}
    in_scope: List[dict] = []
    active: List[Tuple[Tuple[int, int, int, str], dict, dict, dict]] = []
    unavailable_reasons: List[str] = []

    for off in offerings:
        if off.get('model_id') != clean_model:
            continue
        off_scope = off.get('tenant_scope')
        if off_scope is not None and off_scope != t_id:
            continue
        in_scope.append(off)
        if not off.get('enabled'):
            unavailable_reasons.append(f'model-offering-disabled:{off["offering_id"]}')
            continue
        role_rec = role_by_id.get(off.get('model_role', ''))
        if role_rec is None:
            unavailable_reasons.append(f'model-role-unknown:{off.get("model_role", "")}')
            continue
        if not role_rec.get('enabled'):
            unavailable_reasons.append(f'model-role-disabled:{role_rec["role_id"]}')
            continue
        prov = prov_by_id.get(off.get('provider_id', ''))
        if prov is None or not prov.get('enabled'):
            unavailable_reasons.append(f'provider-disabled-or-missing:{off.get("provider_id", "")}')
            continue
        prov_scope = prov.get('tenant_scope')
        if prov_scope is not None and prov_scope != t_id:
            unavailable_reasons.append(f'provider-out-of-tenant-scope:{prov["provider_id"]}')
            continue
        active.append((_offering_rank_key(off, prov, t_id), off, role_rec, prov))

    active.sort(key=lambda item: item[0])
    active_entries = [
        {
            'offering': off,
            'role': role_rec,
            'provider': prov,
            'effective_guardrails': compute_effective_offering_guardrails(role_rec, off),
        }
        for _, off, role_rec, prov in active
    ]
    return {
        'tenant_id': t_id,
        'model': clean_model,
        'registered_count': len(in_scope),
        'active_entries': active_entries,
        'unavailable_reasons': unavailable_reasons,
    }


def resolve_model_offering_from_records(
    *,
    roles: List[dict],
    offerings: List[dict],
    providers: List[dict],
    tenant_id: str,
    model_role: str,
    required_input_modalities: Optional[List[str]] = None,
    required_output_modalities: Optional[List[str]] = None,
    required_completion_mode: Optional[str] = None,
    allowed_models: Optional[List[str]] = None,
    explicit_model: Optional[str] = None,
) -> dict:
    """Deterministic CT42-aligned offering selector with fail-closed role/modality/allowlist checks."""
    t_id = _validate_id(tenant_id, 'tenant_id')
    r_id = _validate_model_role_id(model_role)
    req_in = (
        _validate_capability_token_list(required_input_modalities, 'required_input_modalities', allow_empty=True)
        if required_input_modalities is not None
        else []
    )
    req_out = (
        _validate_capability_token_list(required_output_modalities, 'required_output_modalities', allow_empty=True)
        if required_output_modalities is not None
        else []
    )
    req_mode = (
        _validate_capability_token(required_completion_mode, 'required_completion_mode')
        if required_completion_mode is not None and required_completion_mode != ''
        else None
    )
    allowed_set: Optional[set[str]] = None
    if allowed_models is not None:
        if not isinstance(allowed_models, list):
            raise ValueError('control-plane-invalid-allowed-models')
        allowed_set = {str(m).strip() for m in allowed_models if isinstance(m, str) and m.strip()}
    clean_explicit: Optional[str] = None
    if explicit_model is not None and explicit_model != '':
        clean_explicit = _validate_offering_model_id(explicit_model)

    role_by_id = {r['role_id']: r for r in roles}
    role_rec = role_by_id.get(r_id)
    if role_rec is None:
        return {
            'matched': False,
            'tenant_id': t_id,
            'model_role': r_id,
            'reason': f'model-role-unknown:{r_id}',
            'role': None,
            'selected': None,
            'provider': None,
            'effective_guardrails': None,
            'fallbacks': [],
            'rejected_candidates': [],
        }
    if not role_rec.get('enabled'):
        return {
            'matched': False,
            'tenant_id': t_id,
            'model_role': r_id,
            'reason': f'model-role-disabled:{r_id}',
            'role': role_rec,
            'selected': None,
            'provider': None,
            'effective_guardrails': None,
            'fallbacks': [],
            'rejected_candidates': [],
        }

    prov_by_id = {p['provider_id']: p for p in providers}
    eligible: List[Tuple[Tuple[int, int, int, str], dict, dict]] = []
    rejected: List[dict] = []
    explicit_mismatch_roles: List[str] = []
    explicit_found_any = False

    for off in offerings:
        if not off.get('enabled'):
            continue
        off_scope = off.get('tenant_scope')
        if off_scope is not None and off_scope != t_id:
            continue
        prov = prov_by_id.get(off.get('provider_id', ''))
        if prov is None or not prov.get('enabled'):
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'provider-disabled-or-missing'})
            continue
        prov_scope = prov.get('tenant_scope')
        if prov_scope is not None and prov_scope != t_id:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'provider-out-of-tenant-scope'})
            continue

        if clean_explicit is not None:
            if off['model_id'] != clean_explicit:
                continue
            explicit_found_any = True
            if off['model_role'] != r_id:
                explicit_mismatch_roles.append(off['model_role'])
                rejected.append({
                    'offering_id': off['offering_id'],
                    'model_id': off['model_id'],
                    'reason': f'model-role-mismatch:expected={r_id}:actual={off["model_role"]}',
                })
                continue
        else:
            if off['model_role'] != r_id:
                continue

        if req_in and not set(req_in).issubset(set(off.get('input_modalities', []))):
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'input-modality-incompatible'})
            continue
        if req_out and not set(req_out).issubset(set(off.get('output_modalities', []))):
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'output-modality-incompatible'})
            continue
        if req_mode is not None and off.get('completion_mode') != req_mode:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'completion-mode-incompatible'})
            continue
        if allowed_set is not None and off['model_id'] not in allowed_set:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'model-not-in-grant-allowlist'})
            continue

        eligible.append((_offering_rank_key(off, prov, t_id), off, prov))

    eligible.sort(key=lambda item: item[0])
    if not eligible:
        if clean_explicit is not None:
            if explicit_mismatch_roles:
                reason = f'model-role-mismatch:{clean_explicit}:expected={r_id}:actual={",".join(sorted(set(explicit_mismatch_roles)))}'
            elif explicit_found_any and rejected:
                reason = f'model-offering-incompatible:{clean_explicit}:{rejected[0]["reason"]}'
            else:
                reason = f'model-offering-not-registered:{clean_explicit}:{r_id}'
        else:
            reason = f'no-eligible-model-offering:{r_id}'
        return {
            'matched': False,
            'tenant_id': t_id,
            'model_role': r_id,
            'reason': reason,
            'role': role_rec,
            'selected': None,
            'provider': None,
            'effective_guardrails': None,
            'fallbacks': [],
            'rejected_candidates': rejected[:20],
        }

    _, primary_off, primary_prov = eligible[0]
    fallbacks = [
        {
            'offering': off,
            'provider': {
                'provider_id': prov['provider_id'],
                'display_name': prov['display_name'],
                'provider_kind': prov['provider_kind'],
                'base_url': prov.get('base_url', ''),
                'api_key_env_var': prov.get('api_key_env_var', ''),
                'timeout_seconds': prov.get('timeout_seconds', 30.0),
                'tenant_scope': prov['tenant_scope'],
                'enabled': prov.get('enabled', True),
            },
            'effective_guardrails': compute_effective_offering_guardrails(role_rec, off),
        }
        for _, off, prov in eligible[1:]
    ]
    return {
        'matched': True,
        'tenant_id': t_id,
        'model_role': r_id,
        'reason': 'explicit-model-verified' if clean_explicit is not None else 'deterministic-role-selection',
        'role': role_rec,
        'selected': primary_off,
        'provider': primary_prov,
        'effective_guardrails': compute_effective_offering_guardrails(role_rec, primary_off),
        'fallbacks': fallbacks,
        'rejected_candidates': rejected[:20],
    }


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
                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS model_roles (
                        role_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        description TEXT NOT NULL DEFAULT '',
                        default_input_modalities_json TEXT NOT NULL,
                        default_output_modalities_json TEXT NOT NULL,
                        allowed_completion_modes_json TEXT NOT NULL,
                        default_usage_dimension TEXT NOT NULL,
                        default_allow_tool_calls INTEGER NOT NULL DEFAULT 1 CHECK (default_allow_tool_calls IN (0, 1)),
                        require_structured_output INTEGER NOT NULL DEFAULT 0 CHECK (require_structured_output IN (0, 1)),
                        builtin INTEGER NOT NULL DEFAULT 0 CHECK (builtin IN (0, 1)),
                        enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
                        version INTEGER NOT NULL CHECK (version >= 1),
                        metadata_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                self._conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS model_offerings (
                        offering_id TEXT PRIMARY KEY,
                        provider_id TEXT NOT NULL,
                        model_id TEXT NOT NULL,
                        display_name TEXT NOT NULL,
                        model_role TEXT NOT NULL,
                        input_modalities_json TEXT NOT NULL,
                        output_modalities_json TEXT NOT NULL,
                        completion_mode TEXT NOT NULL,
                        usage_dimension TEXT NOT NULL,
                        context_window INTEGER NOT NULL DEFAULT 128000 CHECK (context_window >= 1),
                        priority INTEGER NOT NULL DEFAULT 100 CHECK (priority >= 0),
                        allow_tool_calls INTEGER NOT NULL DEFAULT 1 CHECK (allow_tool_calls IN (0, 1)),
                        tenant_scope TEXT NOT NULL DEFAULT '',
                        enabled INTEGER NOT NULL DEFAULT 1 CHECK (enabled IN (0, 1)),
                        version INTEGER NOT NULL CHECK (version >= 1),
                        metadata_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                self._conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_cp_offerings_role_scope ON model_offerings (model_role, tenant_scope, priority)'
                )
                self._conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_cp_offerings_provider ON model_offerings (provider_id)'
                )
                seed_now = _utc_now_iso()
                for spec in BUILTIN_MODEL_ROLES:
                    self._conn.execute(
                        """
                        INSERT OR IGNORE INTO model_roles (
                            role_id, display_name, description,
                            default_input_modalities_json, default_output_modalities_json,
                            allowed_completion_modes_json, default_usage_dimension,
                            default_allow_tool_calls, require_structured_output,
                            builtin, enabled, version, metadata_json, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, 1, ?, ?, ?)
                        """,
                        (
                            str(spec['role_id']),
                            str(spec['display_name']),
                            str(spec['description']),
                            _canonical_json(list(spec['default_input_modalities'])),
                            _canonical_json(list(spec['default_output_modalities'])),
                            _canonical_json(list(spec['allowed_completion_modes'])),
                            str(spec['default_usage_dimension']),
                            1 if spec['default_allow_tool_calls'] else 0,
                            1 if spec['require_structured_output'] else 0,
                            _canonical_json(dict(spec['metadata'])),
                            seed_now,
                            seed_now,
                        ),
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
                ref_row = self._conn.execute(
                    'SELECT COUNT(*) FROM model_offerings WHERE provider_id = ?',
                    (p_id,),
                ).fetchone()
                if ref_row is not None and int(ref_row[0]) > 0:
                    raise ControlPlaneConflictError(f'provider-referenced-by-offerings:{p_id}:{int(ref_row[0])}')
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

    def _read_routing_snapshot(self) -> Tuple[List[dict], List[dict], List[dict]]:
        """Read roles, offerings (all), and providers (all) in a single SQLite read transaction."""
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN')
            try:
                role_rows = self._conn.execute(
                    """
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM model_roles
                    ORDER BY builtin DESC, role_id ASC
                    """
                ).fetchall()
                off_rows = self._conn.execute(
                    """
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at
                    FROM model_offerings
                    ORDER BY priority ASC, offering_id ASC
                    """
                ).fetchall()
                prov_rows = self._conn.execute(
                    """
                    SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                           models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                    FROM model_providers
                    ORDER BY provider_id ASC
                    """
                ).fetchall()
                self._conn.execute('COMMIT')
                return (
                    [self._model_role_row_to_dict(r) for r in role_rows],
                    [self._model_offering_row_to_dict(r) for r in off_rows],
                    [self._provider_row_to_dict(r) for r in prov_rows],
                )
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def resolve_model_provider(self, *, tenant_id: str, model: str) -> Optional[dict]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(model, str) or not model.strip():
            return None
        roles, offerings, providers = self._read_routing_snapshot()
        return _select_provider_for_model(providers, offerings, tenant_id=t_id, model=model.strip(), roles=roles)

    @staticmethod
    def _model_role_row_to_dict(row: tuple) -> dict:
        return {
            'role_id': str(row[0]),
            'display_name': str(row[1]),
            'description': str(row[2]),
            'default_input_modalities': json.loads(str(row[3])),
            'default_output_modalities': json.loads(str(row[4])),
            'allowed_completion_modes': json.loads(str(row[5])),
            'default_usage_dimension': str(row[6]),
            'default_allow_tool_calls': bool(int(row[7])),
            'require_structured_output': bool(int(row[8])),
            'builtin': bool(int(row[9])),
            'enabled': bool(int(row[10])),
            'version': int(row[11]),
            'metadata': json.loads(str(row[12])),
            'created_at': str(row[13]),
            'updated_at': str(row[14]),
        }

    @staticmethod
    def _model_offering_row_to_dict(row: tuple) -> dict:
        scope = str(row[12])
        return {
            'offering_id': str(row[0]),
            'provider_id': str(row[1]),
            'model_id': str(row[2]),
            'display_name': str(row[3]),
            'model_role': str(row[4]),
            'input_modalities': json.loads(str(row[5])),
            'output_modalities': json.loads(str(row[6])),
            'completion_mode': str(row[7]),
            'usage_dimension': str(row[8]),
            'context_window': int(row[9]),
            'priority': int(row[10]),
            'allow_tool_calls': bool(int(row[11])),
            'tenant_scope': scope if scope else None,
            'enabled': bool(int(row[13])),
            'version': int(row[14]),
            'metadata': json.loads(str(row[15])),
            'created_at': str(row[16]),
            'updated_at': str(row[17]),
        }

    def create_model_role(
        self,
        *,
        role_id: str,
        display_name: str,
        description: str = '',
        default_input_modalities: List[str],
        default_output_modalities: List[str],
        allowed_completion_modes: List[str],
        default_usage_dimension: str,
        default_allow_tool_calls: bool = True,
        require_structured_output: bool = False,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
        d_name = _validate_display_name(display_name)
        desc = _validate_role_description(description)
        in_mods = _validate_capability_token_list(default_input_modalities, 'default_input_modalities')
        out_mods = _validate_capability_token_list(default_output_modalities, 'default_output_modalities')
        comp_modes = _validate_capability_token_list(allowed_completion_modes, 'allowed_completion_modes')
        usage_dim = _validate_capability_token(default_usage_dimension, 'default_usage_dimension')
        if type(default_allow_tool_calls) is not bool:
            raise ValueError('control-plane-invalid-default-allow-tool-calls')
        if type(require_structured_output) is not bool:
            raise ValueError('control-plane-invalid-require-structured-output')
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-role-enabled')
        norm_meta = _validate_extensible_metadata(metadata)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                existing = self._conn.execute(
                    'SELECT role_id FROM model_roles WHERE role_id = ?',
                    (r_id,),
                ).fetchone()
                if existing is not None:
                    raise ControlPlaneConflictError(f'model-role-already-exists:{r_id}')
                self._conn.execute(
                    """
                    INSERT INTO model_roles (
                        role_id, display_name, description,
                        default_input_modalities_json, default_output_modalities_json,
                        allowed_completion_modes_json, default_usage_dimension,
                        default_allow_tool_calls, require_structured_output,
                        builtin, enabled, version, metadata_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, 1, ?, ?, ?)
                    """,
                    (
                        r_id, d_name, desc,
                        _canonical_json(in_mods), _canonical_json(out_mods),
                        _canonical_json(comp_modes), usage_dim,
                        1 if default_allow_tool_calls else 0,
                        1 if require_structured_output else 0,
                        1 if enabled else 0,
                        _canonical_json(norm_meta), now, now,
                    ),
                )
                self._append_audit_in_tx(
                    tenant_id=None,
                    actor_principal_id=actor_id,
                    action='model_role.create',
                    request_digest=request_digest,
                    payload={'role_id': r_id, 'display_name': d_name, 'builtin': False, 'version': 1},
                )
                row = self._conn.execute(
                    """
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM model_roles WHERE role_id = ?
                    """,
                    (r_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert row is not None
                return self._model_role_row_to_dict(row)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def get_model_role(self, role_id: str) -> Optional[dict]:
        r_id = _validate_model_role_id(role_id)
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT role_id, display_name, description,
                       default_input_modalities_json, default_output_modalities_json,
                       allowed_completion_modes_json, default_usage_dimension,
                       default_allow_tool_calls, require_structured_output,
                       builtin, enabled, version, metadata_json, created_at, updated_at
                FROM model_roles WHERE role_id = ?
                """,
                (r_id,),
            ).fetchone()
            return self._model_role_row_to_dict(row) if row is not None else None

    def list_model_roles(self, *, enabled_only: bool = False) -> List[dict]:
        with self._lock:
            self._require_open()
            where_sql = 'WHERE enabled = 1' if enabled_only else ''
            rows = self._conn.execute(
                f"""
                SELECT role_id, display_name, description,
                       default_input_modalities_json, default_output_modalities_json,
                       allowed_completion_modes_json, default_usage_dimension,
                       default_allow_tool_calls, require_structured_output,
                       builtin, enabled, version, metadata_json, created_at, updated_at
                FROM model_roles {where_sql}
                ORDER BY builtin DESC, role_id ASC
                """
            ).fetchall()
            return [self._model_role_row_to_dict(r) for r in rows]

    def update_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        default_input_modalities: Optional[List[str]] = None,
        default_output_modalities: Optional[List[str]] = None,
        allowed_completion_modes: Optional[List[str]] = None,
        default_usage_dimension: Optional[str] = None,
        default_allow_tool_calls: Optional[bool] = None,
        require_structured_output: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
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
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM model_roles WHERE role_id = ?
                    """,
                    (r_id,),
                ).fetchone()
                if row is None:
                    raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                cur = self._model_role_row_to_dict(row)
                if cur['version'] != expected_version:
                    raise ControlPlaneConflictError(
                        f'model-role-version-conflict:{r_id}:expected={expected_version}:actual={cur["version"]}'
                    )
                new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                new_desc = _validate_role_description(description) if description is not None else cur['description']
                new_in = (
                    _validate_capability_token_list(default_input_modalities, 'default_input_modalities')
                    if default_input_modalities is not None
                    else cur['default_input_modalities']
                )
                new_out = (
                    _validate_capability_token_list(default_output_modalities, 'default_output_modalities')
                    if default_output_modalities is not None
                    else cur['default_output_modalities']
                )
                new_modes = (
                    _validate_capability_token_list(allowed_completion_modes, 'allowed_completion_modes')
                    if allowed_completion_modes is not None
                    else cur['allowed_completion_modes']
                )
                if allowed_completion_modes is not None:
                    used_rows = self._conn.execute(
                        'SELECT DISTINCT completion_mode FROM model_offerings WHERE model_role = ?',
                        (r_id,),
                    ).fetchall()
                    for ur in used_rows:
                        used_mode = str(ur[0])
                        if used_mode not in new_modes:
                            raise ControlPlaneConflictError(f'model-role-completion-mode-in-use:{r_id}:{used_mode}')
                new_usage = (
                    _validate_capability_token(default_usage_dimension, 'default_usage_dimension')
                    if default_usage_dimension is not None
                    else cur['default_usage_dimension']
                )
                if default_allow_tool_calls is not None and type(default_allow_tool_calls) is not bool:
                    raise ValueError('control-plane-invalid-default-allow-tool-calls')
                new_tools = default_allow_tool_calls if default_allow_tool_calls is not None else cur['default_allow_tool_calls']
                if require_structured_output is not None and type(require_structured_output) is not bool:
                    raise ValueError('control-plane-invalid-require-structured-output')
                new_struct = require_structured_output if require_structured_output is not None else cur['require_structured_output']
                if enabled is not None and type(enabled) is not bool:
                    raise ValueError('control-plane-invalid-role-enabled')
                new_enabled = enabled if enabled is not None else cur['enabled']
                new_meta = _validate_extensible_metadata(metadata) if metadata is not None else cur['metadata']
                new_ver = cur['version'] + 1
                now = _utc_now_iso()
                self._conn.execute(
                    """
                    UPDATE model_roles
                    SET display_name = ?, description = ?,
                        default_input_modalities_json = ?, default_output_modalities_json = ?,
                        allowed_completion_modes_json = ?, default_usage_dimension = ?,
                        default_allow_tool_calls = ?, require_structured_output = ?,
                        enabled = ?, version = ?, metadata_json = ?, updated_at = ?
                    WHERE role_id = ? AND version = ?
                    """,
                    (
                        new_display, new_desc,
                        _canonical_json(new_in), _canonical_json(new_out),
                        _canonical_json(new_modes), new_usage,
                        1 if new_tools else 0, 1 if new_struct else 0,
                        1 if new_enabled else 0, new_ver, _canonical_json(new_meta), now,
                        r_id, expected_version,
                    ),
                )
                self._append_audit_in_tx(
                    tenant_id=None,
                    actor_principal_id=actor_id,
                    action='model_role.update',
                    request_digest=request_digest,
                    payload={'role_id': r_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                )
                updated = self._conn.execute(
                    """
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM model_roles WHERE role_id = ?
                    """,
                    (r_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert updated is not None
                return self._model_role_row_to_dict(updated)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def delete_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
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
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM model_roles WHERE role_id = ?
                    """,
                    (r_id,),
                ).fetchone()
                if row is None:
                    raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                cur = self._model_role_row_to_dict(row)
                if cur['builtin']:
                    raise ControlPlaneConflictError(f'model-role-builtin-cannot-delete:{r_id}')
                if cur['version'] != expected_version:
                    raise ControlPlaneConflictError(
                        f'model-role-version-conflict:{r_id}:expected={expected_version}:actual={cur["version"]}'
                    )
                ref_row = self._conn.execute(
                    'SELECT COUNT(*) FROM model_offerings WHERE model_role = ?',
                    (r_id,),
                ).fetchone()
                if ref_row is not None and int(ref_row[0]) > 0:
                    raise ControlPlaneConflictError(f'model-role-referenced-by-offerings:{r_id}:{int(ref_row[0])}')
                self._conn.execute('DELETE FROM model_roles WHERE role_id = ? AND version = ?', (r_id, expected_version))
                self._append_audit_in_tx(
                    tenant_id=None,
                    actor_principal_id=actor_id,
                    action='model_role.delete',
                    request_digest=request_digest,
                    payload={'role_id': r_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                )
                self._conn.execute('COMMIT')
                return {'deleted': True, 'role_id': r_id, 'deleted_version': cur['version']}
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def create_model_offering(
        self,
        *,
        offering_id: str,
        provider_id: str,
        model_id: str,
        display_name: str,
        model_role: str,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: int = 128000,
        priority: int = 100,
        allow_tool_calls: Optional[bool] = None,
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
        p_id = _validate_id(provider_id, 'provider_id')
        m_id = _validate_offering_model_id(model_id)
        d_name = _validate_display_name(display_name)
        r_id = _validate_model_role_id(model_role)
        ctx_win = _validate_context_window(context_window)
        prio = _validate_priority(priority)
        scope = _validate_optional_tenant_scope(tenant_scope)
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-offering-enabled')
        if allow_tool_calls is not None and type(allow_tool_calls) is not bool:
            raise ValueError('control-plane-invalid-allow-tool-calls')
        norm_meta = _validate_extensible_metadata(metadata)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()
        with self._lock:
            self._require_open()
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                existing = self._conn.execute(
                    'SELECT offering_id FROM model_offerings WHERE offering_id = ?',
                    (o_id,),
                ).fetchone()
                if existing is not None:
                    raise ControlPlaneConflictError(f'model-offering-already-exists:{o_id}')
                prov_row = self._conn.execute(
                    'SELECT provider_id, tenant_scope FROM model_providers WHERE provider_id = ?',
                    (p_id,),
                ).fetchone()
                if prov_row is None:
                    raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                prov_scope = str(prov_row[1])
                if prov_scope and scope != prov_scope:
                    raise ValueError(
                        f'control-plane-offering-provider-tenant-scope-mismatch:{p_id}:provider={prov_scope}:offering={scope or "global"}'
                    )
                role_row = self._conn.execute(
                    """
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM model_roles WHERE role_id = ?
                    """,
                    (r_id,),
                ).fetchone()
                if role_row is None:
                    raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                role_rec = self._model_role_row_to_dict(role_row)
                in_mods = (
                    _validate_capability_token_list(input_modalities, 'input_modalities')
                    if input_modalities is not None
                    else list(role_rec['default_input_modalities'])
                )
                out_mods = (
                    _validate_capability_token_list(output_modalities, 'output_modalities')
                    if output_modalities is not None
                    else list(role_rec['default_output_modalities'])
                )
                comp_mode = (
                    _validate_capability_token(completion_mode, 'completion_mode')
                    if completion_mode is not None and completion_mode != ''
                    else str(role_rec['allowed_completion_modes'][0])
                )
                if role_rec['allowed_completion_modes'] and comp_mode not in role_rec['allowed_completion_modes']:
                    raise ValueError(f'control-plane-completion-mode-not-allowed-for-role:{r_id}:{comp_mode}')
                u_dim = (
                    _validate_capability_token(usage_dimension, 'usage_dimension')
                    if usage_dimension is not None and usage_dimension != ''
                    else str(role_rec['default_usage_dimension'])
                )
                eff_tools = role_rec['default_allow_tool_calls'] if allow_tool_calls is None else allow_tool_calls
                self._conn.execute(
                    """
                    INSERT INTO model_offerings (
                        offering_id, provider_id, model_id, display_name, model_role,
                        input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                        context_window, priority, allow_tool_calls, tenant_scope, enabled,
                        version, metadata_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
                    """,
                    (
                        o_id, p_id, m_id, d_name, r_id,
                        _canonical_json(in_mods), _canonical_json(out_mods), comp_mode, u_dim,
                        ctx_win, prio, 1 if eff_tools else 0, scope, 1 if enabled else 0,
                        _canonical_json(norm_meta), now, now,
                    ),
                )
                self._append_audit_in_tx(
                    tenant_id=scope or None,
                    actor_principal_id=actor_id,
                    action='model_offering.create',
                    request_digest=request_digest,
                    payload={
                        'offering_id': o_id,
                        'provider_id': p_id,
                        'model_id': m_id,
                        'model_role': r_id,
                        'tenant_scope': scope or None,
                        'version': 1,
                    },
                )
                row = self._conn.execute(
                    """
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at
                    FROM model_offerings WHERE offering_id = ?
                    """,
                    (o_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert row is not None
                return self._model_offering_row_to_dict(row)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def get_model_offering(self, offering_id: str) -> Optional[dict]:
        o_id = _validate_id(offering_id, 'offering_id')
        with self._lock:
            self._require_open()
            row = self._conn.execute(
                """
                SELECT offering_id, provider_id, model_id, display_name, model_role,
                       input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                       context_window, priority, allow_tool_calls, tenant_scope, enabled,
                       version, metadata_json, created_at, updated_at
                FROM model_offerings WHERE offering_id = ?
                """,
                (o_id,),
            ).fetchone()
            return self._model_offering_row_to_dict(row) if row is not None else None

    def list_model_offerings(
        self,
        *,
        tenant_scope: Optional[str] = None,
        model_role: Optional[str] = None,
        provider_id: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        scope_filter = _validate_id(tenant_scope, 'tenant_scope') if tenant_scope is not None else None
        role_filter = _validate_model_role_id(model_role) if model_role is not None else None
        prov_filter = _validate_id(provider_id, 'provider_id') if provider_id is not None else None
        with self._lock:
            self._require_open()
            clauses: List[str] = []
            params: List[Any] = []
            if scope_filter is not None:
                clauses.append('tenant_scope = ?')
                params.append(scope_filter)
            if role_filter is not None:
                clauses.append('model_role = ?')
                params.append(role_filter)
            if prov_filter is not None:
                clauses.append('provider_id = ?')
                params.append(prov_filter)
            if enabled_only:
                clauses.append('enabled = 1')
            where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
            rows = self._conn.execute(
                f"""
                SELECT offering_id, provider_id, model_id, display_name, model_role,
                       input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                       context_window, priority, allow_tool_calls, tenant_scope, enabled,
                       version, metadata_json, created_at, updated_at
                FROM model_offerings {where_sql}
                ORDER BY priority ASC, offering_id ASC
                """,
                tuple(params),
            ).fetchall()
            return [self._model_offering_row_to_dict(r) for r in rows]

    def update_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        provider_id: Optional[str] = None,
        model_id: Optional[str] = None,
        display_name: Optional[str] = None,
        model_role: Optional[str] = None,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: Optional[int] = None,
        priority: Optional[int] = None,
        allow_tool_calls: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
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
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at
                    FROM model_offerings WHERE offering_id = ?
                    """,
                    (o_id,),
                ).fetchone()
                if row is None:
                    raise ControlPlaneNotFoundError(f'model-offering-not-found:{o_id}')
                cur = self._model_offering_row_to_dict(row)
                if cur['version'] != expected_version:
                    raise ControlPlaneConflictError(
                        f'model-offering-version-conflict:{o_id}:expected={expected_version}:actual={cur["version"]}'
                    )
                new_prov = _validate_id(provider_id, 'provider_id') if provider_id is not None else cur['provider_id']
                if provider_id is not None:
                    prov_row = self._conn.execute(
                        'SELECT provider_id, tenant_scope FROM model_providers WHERE provider_id = ?',
                        (new_prov,),
                    ).fetchone()
                    if prov_row is None:
                        raise ControlPlaneNotFoundError(f'provider-not-found:{new_prov}')
                    prov_scope = str(prov_row[1])
                    cur_scope = cur['tenant_scope'] or ''
                    if prov_scope and cur_scope != prov_scope:
                        raise ValueError(
                            f'control-plane-offering-provider-tenant-scope-mismatch:{new_prov}:provider={prov_scope}:offering={cur_scope or "global"}'
                        )
                new_role = _validate_model_role_id(model_role) if model_role is not None else cur['model_role']
                role_row = self._conn.execute(
                    """
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM model_roles WHERE role_id = ?
                    """,
                    (new_role,),
                ).fetchone()
                if role_row is None:
                    raise ControlPlaneNotFoundError(f'model-role-not-found:{new_role}')
                role_rec = self._model_role_row_to_dict(role_row)
                new_model = _validate_offering_model_id(model_id) if model_id is not None else cur['model_id']
                new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                new_in = (
                    _validate_capability_token_list(input_modalities, 'input_modalities')
                    if input_modalities is not None
                    else cur['input_modalities']
                )
                new_out = (
                    _validate_capability_token_list(output_modalities, 'output_modalities')
                    if output_modalities is not None
                    else cur['output_modalities']
                )
                new_mode = (
                    _validate_capability_token(completion_mode, 'completion_mode')
                    if completion_mode is not None
                    else cur['completion_mode']
                )
                if role_rec['allowed_completion_modes'] and new_mode not in role_rec['allowed_completion_modes']:
                    raise ValueError(f'control-plane-completion-mode-not-allowed-for-role:{new_role}:{new_mode}')
                new_usage = (
                    _validate_capability_token(usage_dimension, 'usage_dimension')
                    if usage_dimension is not None
                    else cur['usage_dimension']
                )
                new_ctx = _validate_context_window(context_window) if context_window is not None else cur['context_window']
                new_prio = _validate_priority(priority) if priority is not None else cur['priority']
                if allow_tool_calls is not None and type(allow_tool_calls) is not bool:
                    raise ValueError('control-plane-invalid-allow-tool-calls')
                new_tools = allow_tool_calls if allow_tool_calls is not None else cur['allow_tool_calls']
                if enabled is not None and type(enabled) is not bool:
                    raise ValueError('control-plane-invalid-offering-enabled')
                new_enabled = enabled if enabled is not None else cur['enabled']
                new_meta = _validate_extensible_metadata(metadata) if metadata is not None else cur['metadata']
                new_ver = cur['version'] + 1
                now = _utc_now_iso()
                self._conn.execute(
                    """
                    UPDATE model_offerings
                    SET provider_id = ?, model_id = ?, display_name = ?, model_role = ?,
                        input_modalities_json = ?, output_modalities_json = ?, completion_mode = ?,
                        usage_dimension = ?, context_window = ?, priority = ?, allow_tool_calls = ?,
                        enabled = ?, version = ?, metadata_json = ?, updated_at = ?
                    WHERE offering_id = ? AND version = ?
                    """,
                    (
                        new_prov, new_model, new_display, new_role,
                        _canonical_json(new_in), _canonical_json(new_out), new_mode,
                        new_usage, new_ctx, new_prio, 1 if new_tools else 0,
                        1 if new_enabled else 0, new_ver, _canonical_json(new_meta), now,
                        o_id, expected_version,
                    ),
                )
                self._append_audit_in_tx(
                    tenant_id=cur['tenant_scope'],
                    actor_principal_id=actor_id,
                    action='model_offering.update',
                    request_digest=request_digest,
                    payload={'offering_id': o_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                )
                updated = self._conn.execute(
                    """
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at
                    FROM model_offerings WHERE offering_id = ?
                    """,
                    (o_id,),
                ).fetchone()
                self._conn.execute('COMMIT')
                assert updated is not None
                return self._model_offering_row_to_dict(updated)
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def delete_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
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
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at
                    FROM model_offerings WHERE offering_id = ?
                    """,
                    (o_id,),
                ).fetchone()
                if row is None:
                    raise ControlPlaneNotFoundError(f'model-offering-not-found:{o_id}')
                cur = self._model_offering_row_to_dict(row)
                if cur['version'] != expected_version:
                    raise ControlPlaneConflictError(
                        f'model-offering-version-conflict:{o_id}:expected={expected_version}:actual={cur["version"]}'
                    )
                self._conn.execute('DELETE FROM model_offerings WHERE offering_id = ? AND version = ?', (o_id, expected_version))
                self._append_audit_in_tx(
                    tenant_id=cur['tenant_scope'],
                    actor_principal_id=actor_id,
                    action='model_offering.delete',
                    request_digest=request_digest,
                    payload={'offering_id': o_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                )
                self._conn.execute('COMMIT')
                return {'deleted': True, 'offering_id': o_id, 'deleted_version': cur['version']}
            except Exception:
                self._conn.execute('ROLLBACK')
                raise

    def resolve_model_offering(
        self,
        *,
        tenant_id: str,
        model_role: str,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        required_completion_mode: Optional[str] = None,
        allowed_models: Optional[List[str]] = None,
        explicit_model: Optional[str] = None,
    ) -> dict:
        roles, all_offerings, providers = self._read_routing_snapshot()
        return resolve_model_offering_from_records(
            roles=roles,
            offerings=[o for o in all_offerings if o.get('enabled')],
            providers=providers,
            tenant_id=tenant_id,
            model_role=model_role,
            required_input_modalities=required_input_modalities,
            required_output_modalities=required_output_modalities,
            required_completion_mode=required_completion_mode,
            allowed_models=allowed_models,
            explicit_model=explicit_model,
        )

    def inspect_explicit_model(self, *, tenant_id: str, model: str) -> dict:
        roles, all_offerings, providers = self._read_routing_snapshot()
        return inspect_explicit_model_from_records(
            roles=roles,
            offerings=all_offerings,
            providers=providers,
            tenant_id=tenant_id,
            model=model,
        )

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
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_model_roles (
                        role_id TEXT PRIMARY KEY,
                        display_name TEXT NOT NULL,
                        description TEXT NOT NULL DEFAULT '',
                        default_input_modalities_json TEXT NOT NULL,
                        default_output_modalities_json TEXT NOT NULL,
                        allowed_completion_modes_json TEXT NOT NULL,
                        default_usage_dimension TEXT NOT NULL,
                        default_allow_tool_calls BOOLEAN NOT NULL DEFAULT TRUE,
                        require_structured_output BOOLEAN NOT NULL DEFAULT FALSE,
                        builtin BOOLEAN NOT NULL DEFAULT FALSE,
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        metadata_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS veronica_cp_model_offerings (
                        offering_id TEXT PRIMARY KEY,
                        provider_id TEXT NOT NULL,
                        model_id TEXT NOT NULL,
                        display_name TEXT NOT NULL,
                        model_role TEXT NOT NULL,
                        input_modalities_json TEXT NOT NULL,
                        output_modalities_json TEXT NOT NULL,
                        completion_mode TEXT NOT NULL,
                        usage_dimension TEXT NOT NULL,
                        context_window BIGINT NOT NULL DEFAULT 128000 CHECK (context_window >= 1),
                        priority INTEGER NOT NULL DEFAULT 100 CHECK (priority >= 0),
                        allow_tool_calls BOOLEAN NOT NULL DEFAULT TRUE,
                        tenant_scope TEXT NOT NULL DEFAULT '',
                        enabled BOOLEAN NOT NULL DEFAULT TRUE,
                        version BIGINT NOT NULL CHECK (version >= 1),
                        metadata_json TEXT NOT NULL DEFAULT '{}',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_offerings_role_scope ON veronica_cp_model_offerings (model_role, tenant_scope, priority)'
                )
                await conn.execute(
                    'CREATE INDEX IF NOT EXISTS idx_veronica_cp_offerings_provider ON veronica_cp_model_offerings (provider_id)'
                )
                seed_now = _utc_now_iso()
                for spec in BUILTIN_MODEL_ROLES:
                    await conn.execute(
                        """
                        INSERT INTO veronica_cp_model_roles (
                            role_id, display_name, description,
                            default_input_modalities_json, default_output_modalities_json,
                            allowed_completion_modes_json, default_usage_dimension,
                            default_allow_tool_calls, require_structured_output,
                            builtin, enabled, version, metadata_json, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, TRUE, TRUE, 1, $10, $11, $11)
                        ON CONFLICT (role_id) DO NOTHING
                        """,
                        str(spec['role_id']),
                        str(spec['display_name']),
                        str(spec['description']),
                        _canonical_json(list(spec['default_input_modalities'])),
                        _canonical_json(list(spec['default_output_modalities'])),
                        _canonical_json(list(spec['allowed_completion_modes'])),
                        str(spec['default_usage_dimension']),
                        bool(spec['default_allow_tool_calls']),
                        bool(spec['require_structured_output']),
                        _canonical_json(dict(spec['metadata'])),
                        seed_now,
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
                    ref_row = await conn.fetchrow(
                        'SELECT COUNT(*) AS cnt FROM veronica_cp_model_offerings WHERE provider_id = $1',
                        p_id,
                    )
                    if ref_row is not None and int(ref_row['cnt']) > 0:
                        raise ControlPlaneConflictError(f'provider-referenced-by-offerings:{p_id}:{int(ref_row["cnt"])}')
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

    def _read_routing_snapshot(self) -> Tuple[List[dict], List[dict], List[dict]]:
        """Read roles, offerings (all), and providers (all) in a single REPEATABLE READ snapshot."""
        async def _op() -> Tuple[List[dict], List[dict], List[dict]]:
            async with self._pool.acquire() as conn:
                async with conn.transaction(isolation='repeatable_read', readonly=True):
                    role_rows = await conn.fetch(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles
                        ORDER BY builtin DESC, role_id ASC
                        """
                    )
                    off_rows = await conn.fetch(
                        """
                        SELECT offering_id, provider_id, model_id, display_name, model_role,
                               input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                               context_window, priority, allow_tool_calls, tenant_scope, enabled,
                               version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_offerings
                        ORDER BY priority ASC, offering_id ASC
                        """
                    )
                    prov_rows = await conn.fetch(
                        """
                        SELECT provider_id, display_name, provider_kind, base_url, api_key_env_var,
                               models_json, tenant_scope, enabled, timeout_seconds, version, created_at, updated_at
                        FROM veronica_cp_model_providers
                        ORDER BY provider_id ASC
                        """
                    )
                    return (
                        [self._model_role_row_to_dict(r) for r in role_rows],
                        [self._model_offering_row_to_dict(r) for r in off_rows],
                        [self._provider_row_to_dict(r) for r in prov_rows],
                    )

        with self._lock:
            self._require_open()
            return self._run(_op())

    def resolve_model_provider(self, *, tenant_id: str, model: str) -> Optional[dict]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(model, str) or not model.strip():
            return None
        roles, offerings, providers = self._read_routing_snapshot()
        return _select_provider_for_model(providers, offerings, tenant_id=t_id, model=model.strip(), roles=roles)

    @staticmethod
    def _model_role_row_to_dict(row: Any) -> dict:
        return {
            'role_id': str(row['role_id']),
            'display_name': str(row['display_name']),
            'description': str(row['description']),
            'default_input_modalities': json.loads(str(row['default_input_modalities_json'])),
            'default_output_modalities': json.loads(str(row['default_output_modalities_json'])),
            'allowed_completion_modes': json.loads(str(row['allowed_completion_modes_json'])),
            'default_usage_dimension': str(row['default_usage_dimension']),
            'default_allow_tool_calls': bool(row['default_allow_tool_calls']),
            'require_structured_output': bool(row['require_structured_output']),
            'builtin': bool(row['builtin']),
            'enabled': bool(row['enabled']),
            'version': int(row['version']),
            'metadata': json.loads(str(row['metadata_json'])),
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
        }

    @staticmethod
    def _model_offering_row_to_dict(row: Any) -> dict:
        scope = str(row['tenant_scope'])
        return {
            'offering_id': str(row['offering_id']),
            'provider_id': str(row['provider_id']),
            'model_id': str(row['model_id']),
            'display_name': str(row['display_name']),
            'model_role': str(row['model_role']),
            'input_modalities': json.loads(str(row['input_modalities_json'])),
            'output_modalities': json.loads(str(row['output_modalities_json'])),
            'completion_mode': str(row['completion_mode']),
            'usage_dimension': str(row['usage_dimension']),
            'context_window': int(row['context_window']),
            'priority': int(row['priority']),
            'allow_tool_calls': bool(row['allow_tool_calls']),
            'tenant_scope': scope if scope else None,
            'enabled': bool(row['enabled']),
            'version': int(row['version']),
            'metadata': json.loads(str(row['metadata_json'])),
            'created_at': str(row['created_at']),
            'updated_at': str(row['updated_at']),
        }

    def create_model_role(
        self,
        *,
        role_id: str,
        display_name: str,
        description: str = '',
        default_input_modalities: List[str],
        default_output_modalities: List[str],
        allowed_completion_modes: List[str],
        default_usage_dimension: str,
        default_allow_tool_calls: bool = True,
        require_structured_output: bool = False,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
        d_name = _validate_display_name(display_name)
        desc = _validate_role_description(description)
        in_mods = _validate_capability_token_list(default_input_modalities, 'default_input_modalities')
        out_mods = _validate_capability_token_list(default_output_modalities, 'default_output_modalities')
        comp_modes = _validate_capability_token_list(allowed_completion_modes, 'allowed_completion_modes')
        usage_dim = _validate_capability_token(default_usage_dimension, 'default_usage_dimension')
        if type(default_allow_tool_calls) is not bool:
            raise ValueError('control-plane-invalid-default-allow-tool-calls')
        if type(require_structured_output) is not bool:
            raise ValueError('control-plane-invalid-require-structured-output')
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-role-enabled')
        norm_meta = _validate_extensible_metadata(metadata)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()

        async def _op() -> dict:
            r_lock = _pg_lock_keys(f'veronica:cp:role:{r_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', r_lock[0], r_lock[1])
                    existing = await conn.fetchrow(
                        'SELECT role_id FROM veronica_cp_model_roles WHERE role_id = $1 FOR UPDATE',
                        r_id,
                    )
                    if existing is not None:
                        raise ControlPlaneConflictError(f'model-role-already-exists:{r_id}')
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_model_roles (
                            role_id, display_name, description,
                            default_input_modalities_json, default_output_modalities_json,
                            allowed_completion_modes_json, default_usage_dimension,
                            default_allow_tool_calls, require_structured_output,
                            builtin, enabled, version, metadata_json, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, FALSE, $10, 1, $11, $12, $12)
                        RETURNING role_id, display_name, description,
                                  default_input_modalities_json, default_output_modalities_json,
                                  allowed_completion_modes_json, default_usage_dimension,
                                  default_allow_tool_calls, require_structured_output,
                                  builtin, enabled, version, metadata_json, created_at, updated_at
                        """,
                        r_id, d_name, desc,
                        _canonical_json(in_mods), _canonical_json(out_mods),
                        _canonical_json(comp_modes), usage_dim,
                        default_allow_tool_calls, require_structured_output,
                        enabled, _canonical_json(norm_meta), now,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=None,
                        actor_principal_id=actor_id,
                        action='model_role.create',
                        request_digest=request_digest,
                        payload={'role_id': r_id, 'display_name': d_name, 'builtin': False, 'version': 1},
                    )
                    return self._model_role_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_model_role(self, role_id: str) -> Optional[dict]:
        r_id = _validate_model_role_id(role_id)

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM veronica_cp_model_roles WHERE role_id = $1
                    """,
                    r_id,
                )
                return self._model_role_row_to_dict(row) if row is not None else None

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_model_roles(self, *, enabled_only: bool = False) -> List[dict]:
        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                where_sql = 'WHERE enabled = TRUE' if enabled_only else ''
                rows = await conn.fetch(
                    f"""
                    SELECT role_id, display_name, description,
                           default_input_modalities_json, default_output_modalities_json,
                           allowed_completion_modes_json, default_usage_dimension,
                           default_allow_tool_calls, require_structured_output,
                           builtin, enabled, version, metadata_json, created_at, updated_at
                    FROM veronica_cp_model_roles {where_sql}
                    ORDER BY builtin DESC, role_id ASC
                    """
                )
                return [self._model_role_row_to_dict(r) for r in rows]

        with self._lock:
            self._require_open()
            return self._run(_op())

    def update_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        default_input_modalities: Optional[List[str]] = None,
        default_output_modalities: Optional[List[str]] = None,
        allowed_completion_modes: Optional[List[str]] = None,
        default_usage_dimension: Optional[str] = None,
        default_allow_tool_calls: Optional[bool] = None,
        require_structured_output: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)

        async def _op() -> dict:
            r_lock = _pg_lock_keys(f'veronica:cp:role:{r_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', r_lock[0], r_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles WHERE role_id = $1 FOR UPDATE
                        """,
                        r_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                    cur = self._model_role_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'model-role-version-conflict:{r_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                    new_desc = _validate_role_description(description) if description is not None else cur['description']
                    new_in = (
                        _validate_capability_token_list(default_input_modalities, 'default_input_modalities')
                        if default_input_modalities is not None
                        else cur['default_input_modalities']
                    )
                    new_out = (
                        _validate_capability_token_list(default_output_modalities, 'default_output_modalities')
                        if default_output_modalities is not None
                        else cur['default_output_modalities']
                    )
                    new_modes = (
                        _validate_capability_token_list(allowed_completion_modes, 'allowed_completion_modes')
                        if allowed_completion_modes is not None
                        else cur['allowed_completion_modes']
                    )
                    if allowed_completion_modes is not None:
                        used_rows = await conn.fetch(
                            'SELECT DISTINCT completion_mode FROM veronica_cp_model_offerings WHERE model_role = $1',
                            r_id,
                        )
                        for ur in used_rows:
                            used_mode = str(ur['completion_mode'])
                            if used_mode not in new_modes:
                                raise ControlPlaneConflictError(f'model-role-completion-mode-in-use:{r_id}:{used_mode}')
                    new_usage = (
                        _validate_capability_token(default_usage_dimension, 'default_usage_dimension')
                        if default_usage_dimension is not None
                        else cur['default_usage_dimension']
                    )
                    if default_allow_tool_calls is not None and type(default_allow_tool_calls) is not bool:
                        raise ValueError('control-plane-invalid-default-allow-tool-calls')
                    new_tools = default_allow_tool_calls if default_allow_tool_calls is not None else cur['default_allow_tool_calls']
                    if require_structured_output is not None and type(require_structured_output) is not bool:
                        raise ValueError('control-plane-invalid-require-structured-output')
                    new_struct = require_structured_output if require_structured_output is not None else cur['require_structured_output']
                    if enabled is not None and type(enabled) is not bool:
                        raise ValueError('control-plane-invalid-role-enabled')
                    new_enabled = enabled if enabled is not None else cur['enabled']
                    new_meta = _validate_extensible_metadata(metadata) if metadata is not None else cur['metadata']
                    new_ver = cur['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_model_roles
                        SET display_name = $1, description = $2,
                            default_input_modalities_json = $3, default_output_modalities_json = $4,
                            allowed_completion_modes_json = $5, default_usage_dimension = $6,
                            default_allow_tool_calls = $7, require_structured_output = $8,
                            enabled = $9, version = $10, metadata_json = $11, updated_at = $12
                        WHERE role_id = $13 AND version = $14
                        RETURNING role_id, display_name, description,
                                  default_input_modalities_json, default_output_modalities_json,
                                  allowed_completion_modes_json, default_usage_dimension,
                                  default_allow_tool_calls, require_structured_output,
                                  builtin, enabled, version, metadata_json, created_at, updated_at
                        """,
                        new_display, new_desc,
                        _canonical_json(new_in), _canonical_json(new_out),
                        _canonical_json(new_modes), new_usage,
                        new_tools, new_struct, new_enabled, new_ver, _canonical_json(new_meta), now,
                        r_id, expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=None,
                        actor_principal_id=actor_id,
                        action='model_role.update',
                        request_digest=request_digest,
                        payload={'role_id': r_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                    )
                    return self._model_role_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def delete_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        r_id = _validate_model_role_id(role_id)
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)

        async def _op() -> dict:
            r_lock = _pg_lock_keys(f'veronica:cp:role:{r_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', r_lock[0], r_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles WHERE role_id = $1 FOR UPDATE
                        """,
                        r_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                    cur = self._model_role_row_to_dict(row)
                    if cur['builtin']:
                        raise ControlPlaneConflictError(f'model-role-builtin-cannot-delete:{r_id}')
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'model-role-version-conflict:{r_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    ref_row = await conn.fetchrow(
                        'SELECT COUNT(*) AS cnt FROM veronica_cp_model_offerings WHERE model_role = $1',
                        r_id,
                    )
                    if ref_row is not None and int(ref_row['cnt']) > 0:
                        raise ControlPlaneConflictError(f'model-role-referenced-by-offerings:{r_id}:{int(ref_row["cnt"])}')
                    await conn.execute(
                        'DELETE FROM veronica_cp_model_roles WHERE role_id = $1 AND version = $2',
                        r_id,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=None,
                        actor_principal_id=actor_id,
                        action='model_role.delete',
                        request_digest=request_digest,
                        payload={'role_id': r_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                    )
                    return {'deleted': True, 'role_id': r_id, 'deleted_version': cur['version']}

        with self._lock:
            self._require_open()
            return self._run(_op())

    def create_model_offering(
        self,
        *,
        offering_id: str,
        provider_id: str,
        model_id: str,
        display_name: str,
        model_role: str,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: int = 128000,
        priority: int = 100,
        allow_tool_calls: Optional[bool] = None,
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
        p_id = _validate_id(provider_id, 'provider_id')
        m_id = _validate_offering_model_id(model_id)
        d_name = _validate_display_name(display_name)
        r_id = _validate_model_role_id(model_role)
        ctx_win = _validate_context_window(context_window)
        prio = _validate_priority(priority)
        scope = _validate_optional_tenant_scope(tenant_scope)
        if type(enabled) is not bool:
            raise ValueError('control-plane-invalid-offering-enabled')
        if allow_tool_calls is not None and type(allow_tool_calls) is not bool:
            raise ValueError('control-plane-invalid-allow-tool-calls')
        norm_meta = _validate_extensible_metadata(metadata)
        actor_id = _validate_id(actor, 'actor')
        now = _utc_now_iso()

        async def _op() -> dict:
            o_lock = _pg_lock_keys(f'veronica:cp:offering:{o_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', o_lock[0], o_lock[1])
                    existing = await conn.fetchrow(
                        'SELECT offering_id FROM veronica_cp_model_offerings WHERE offering_id = $1 FOR UPDATE',
                        o_id,
                    )
                    if existing is not None:
                        raise ControlPlaneConflictError(f'model-offering-already-exists:{o_id}')
                    prov_row = await conn.fetchrow(
                        'SELECT provider_id, tenant_scope FROM veronica_cp_model_providers WHERE provider_id = $1 FOR SHARE',
                        p_id,
                    )
                    if prov_row is None:
                        raise ControlPlaneNotFoundError(f'provider-not-found:{p_id}')
                    prov_scope = str(prov_row['tenant_scope'])
                    if prov_scope and scope != prov_scope:
                        raise ValueError(
                            f'control-plane-offering-provider-tenant-scope-mismatch:{p_id}:provider={prov_scope}:offering={scope or "global"}'
                        )
                    role_row = await conn.fetchrow(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles WHERE role_id = $1 FOR SHARE
                        """,
                        r_id,
                    )
                    if role_row is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{r_id}')
                    role_rec = self._model_role_row_to_dict(role_row)
                    in_mods = (
                        _validate_capability_token_list(input_modalities, 'input_modalities')
                        if input_modalities is not None
                        else list(role_rec['default_input_modalities'])
                    )
                    out_mods = (
                        _validate_capability_token_list(output_modalities, 'output_modalities')
                        if output_modalities is not None
                        else list(role_rec['default_output_modalities'])
                    )
                    comp_mode = (
                        _validate_capability_token(completion_mode, 'completion_mode')
                        if completion_mode is not None and completion_mode != ''
                        else str(role_rec['allowed_completion_modes'][0])
                    )
                    if role_rec['allowed_completion_modes'] and comp_mode not in role_rec['allowed_completion_modes']:
                        raise ValueError(f'control-plane-completion-mode-not-allowed-for-role:{r_id}:{comp_mode}')
                    u_dim = (
                        _validate_capability_token(usage_dimension, 'usage_dimension')
                        if usage_dimension is not None and usage_dimension != ''
                        else str(role_rec['default_usage_dimension'])
                    )
                    eff_tools = role_rec['default_allow_tool_calls'] if allow_tool_calls is None else allow_tool_calls
                    row = await conn.fetchrow(
                        """
                        INSERT INTO veronica_cp_model_offerings (
                            offering_id, provider_id, model_id, display_name, model_role,
                            input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                            context_window, priority, allow_tool_calls, tenant_scope, enabled,
                            version, metadata_json, created_at, updated_at
                        ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, 1, $15, $16, $16)
                        RETURNING offering_id, provider_id, model_id, display_name, model_role,
                                  input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                                  context_window, priority, allow_tool_calls, tenant_scope, enabled,
                                  version, metadata_json, created_at, updated_at
                        """,
                        o_id, p_id, m_id, d_name, r_id,
                        _canonical_json(in_mods), _canonical_json(out_mods), comp_mode, u_dim,
                        ctx_win, prio, eff_tools, scope, enabled, _canonical_json(norm_meta), now,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=scope or None,
                        actor_principal_id=actor_id,
                        action='model_offering.create',
                        request_digest=request_digest,
                        payload={
                            'offering_id': o_id,
                            'provider_id': p_id,
                            'model_id': m_id,
                            'model_role': r_id,
                            'tenant_scope': scope or None,
                            'version': 1,
                        },
                    )
                    return self._model_offering_row_to_dict(row)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def get_model_offering(self, offering_id: str) -> Optional[dict]:
        o_id = _validate_id(offering_id, 'offering_id')

        async def _op() -> Optional[dict]:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at
                    FROM veronica_cp_model_offerings WHERE offering_id = $1
                    """,
                    o_id,
                )
                return self._model_offering_row_to_dict(row) if row is not None else None

        with self._lock:
            self._require_open()
            return self._run(_op())

    def list_model_offerings(
        self,
        *,
        tenant_scope: Optional[str] = None,
        model_role: Optional[str] = None,
        provider_id: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        scope_filter = _validate_id(tenant_scope, 'tenant_scope') if tenant_scope is not None else None
        role_filter = _validate_model_role_id(model_role) if model_role is not None else None
        prov_filter = _validate_id(provider_id, 'provider_id') if provider_id is not None else None

        async def _op() -> List[dict]:
            async with self._pool.acquire() as conn:
                clauses: List[str] = []
                params: List[Any] = []
                if scope_filter is not None:
                    params.append(scope_filter)
                    clauses.append(f'tenant_scope = ${len(params)}')
                if role_filter is not None:
                    params.append(role_filter)
                    clauses.append(f'model_role = ${len(params)}')
                if prov_filter is not None:
                    params.append(prov_filter)
                    clauses.append(f'provider_id = ${len(params)}')
                if enabled_only:
                    clauses.append('enabled = TRUE')
                where_sql = f'WHERE {" AND ".join(clauses)}' if clauses else ''
                rows = await conn.fetch(
                    f"""
                    SELECT offering_id, provider_id, model_id, display_name, model_role,
                           input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                           context_window, priority, allow_tool_calls, tenant_scope, enabled,
                           version, metadata_json, created_at, updated_at
                    FROM veronica_cp_model_offerings {where_sql}
                    ORDER BY priority ASC, offering_id ASC
                    """,
                    *params,
                )
                return [self._model_offering_row_to_dict(r) for r in rows]

        with self._lock:
            self._require_open()
            return self._run(_op())

    def update_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        provider_id: Optional[str] = None,
        model_id: Optional[str] = None,
        display_name: Optional[str] = None,
        model_role: Optional[str] = None,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: Optional[int] = None,
        priority: Optional[int] = None,
        allow_tool_calls: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=False)

        async def _op() -> dict:
            o_lock = _pg_lock_keys(f'veronica:cp:offering:{o_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', o_lock[0], o_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT offering_id, provider_id, model_id, display_name, model_role,
                               input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                               context_window, priority, allow_tool_calls, tenant_scope, enabled,
                               version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_offerings WHERE offering_id = $1 FOR UPDATE
                        """,
                        o_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'model-offering-not-found:{o_id}')
                    cur = self._model_offering_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'model-offering-version-conflict:{o_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    new_prov = _validate_id(provider_id, 'provider_id') if provider_id is not None else cur['provider_id']
                    if provider_id is not None:
                        prov_row = await conn.fetchrow(
                            'SELECT provider_id, tenant_scope FROM veronica_cp_model_providers WHERE provider_id = $1 FOR SHARE',
                            new_prov,
                        )
                        if prov_row is None:
                            raise ControlPlaneNotFoundError(f'provider-not-found:{new_prov}')
                        prov_scope = str(prov_row['tenant_scope'])
                        cur_scope = cur['tenant_scope'] or ''
                        if prov_scope and cur_scope != prov_scope:
                            raise ValueError(
                                f'control-plane-offering-provider-tenant-scope-mismatch:{new_prov}:provider={prov_scope}:offering={cur_scope or "global"}'
                            )
                    new_role = _validate_model_role_id(model_role) if model_role is not None else cur['model_role']
                    role_row = await conn.fetchrow(
                        """
                        SELECT role_id, display_name, description,
                               default_input_modalities_json, default_output_modalities_json,
                               allowed_completion_modes_json, default_usage_dimension,
                               default_allow_tool_calls, require_structured_output,
                               builtin, enabled, version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_roles WHERE role_id = $1 FOR SHARE
                        """,
                        new_role,
                    )
                    if role_row is None:
                        raise ControlPlaneNotFoundError(f'model-role-not-found:{new_role}')
                    role_rec = self._model_role_row_to_dict(role_row)
                    new_model = _validate_offering_model_id(model_id) if model_id is not None else cur['model_id']
                    new_display = _validate_display_name(display_name) if display_name is not None else cur['display_name']
                    new_in = (
                        _validate_capability_token_list(input_modalities, 'input_modalities')
                        if input_modalities is not None
                        else cur['input_modalities']
                    )
                    new_out = (
                        _validate_capability_token_list(output_modalities, 'output_modalities')
                        if output_modalities is not None
                        else cur['output_modalities']
                    )
                    new_mode = (
                        _validate_capability_token(completion_mode, 'completion_mode')
                        if completion_mode is not None
                        else cur['completion_mode']
                    )
                    if role_rec['allowed_completion_modes'] and new_mode not in role_rec['allowed_completion_modes']:
                        raise ValueError(f'control-plane-completion-mode-not-allowed-for-role:{new_role}:{new_mode}')
                    new_usage = (
                        _validate_capability_token(usage_dimension, 'usage_dimension')
                        if usage_dimension is not None
                        else cur['usage_dimension']
                    )
                    new_ctx = _validate_context_window(context_window) if context_window is not None else cur['context_window']
                    new_prio = _validate_priority(priority) if priority is not None else cur['priority']
                    if allow_tool_calls is not None and type(allow_tool_calls) is not bool:
                        raise ValueError('control-plane-invalid-allow-tool-calls')
                    new_tools = allow_tool_calls if allow_tool_calls is not None else cur['allow_tool_calls']
                    if enabled is not None and type(enabled) is not bool:
                        raise ValueError('control-plane-invalid-offering-enabled')
                    new_enabled = enabled if enabled is not None else cur['enabled']
                    new_meta = _validate_extensible_metadata(metadata) if metadata is not None else cur['metadata']
                    new_ver = cur['version'] + 1
                    now = _utc_now_iso()
                    updated = await conn.fetchrow(
                        """
                        UPDATE veronica_cp_model_offerings
                        SET provider_id = $1, model_id = $2, display_name = $3, model_role = $4,
                            input_modalities_json = $5, output_modalities_json = $6, completion_mode = $7,
                            usage_dimension = $8, context_window = $9, priority = $10, allow_tool_calls = $11,
                            enabled = $12, version = $13, metadata_json = $14, updated_at = $15
                        WHERE offering_id = $16 AND version = $17
                        RETURNING offering_id, provider_id, model_id, display_name, model_role,
                                  input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                                  context_window, priority, allow_tool_calls, tenant_scope, enabled,
                                  version, metadata_json, created_at, updated_at
                        """,
                        new_prov, new_model, new_display, new_role,
                        _canonical_json(new_in), _canonical_json(new_out), new_mode,
                        new_usage, new_ctx, new_prio, new_tools,
                        new_enabled, new_ver, _canonical_json(new_meta), now,
                        o_id, expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='model_offering.update',
                        request_digest=request_digest,
                        payload={'offering_id': o_id, 'old_version': cur['version'], 'new_version': new_ver, 'reason': clean_reason},
                    )
                    return self._model_offering_row_to_dict(updated)

        with self._lock:
            self._require_open()
            return self._run(_op())

    def delete_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        o_id = _validate_id(offering_id, 'offering_id')
        actor_id = _validate_id(actor, 'actor')
        if type(expected_version) is not int or expected_version < 1:
            raise ValueError('control-plane-invalid-expected-version')
        clean_reason = _validate_reason(reason, required=True)

        async def _op() -> dict:
            o_lock = _pg_lock_keys(f'veronica:cp:offering:{o_id}')
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    await conn.execute('SELECT pg_advisory_xact_lock($1, $2)', o_lock[0], o_lock[1])
                    row = await conn.fetchrow(
                        """
                        SELECT offering_id, provider_id, model_id, display_name, model_role,
                               input_modalities_json, output_modalities_json, completion_mode, usage_dimension,
                               context_window, priority, allow_tool_calls, tenant_scope, enabled,
                               version, metadata_json, created_at, updated_at
                        FROM veronica_cp_model_offerings WHERE offering_id = $1 FOR UPDATE
                        """,
                        o_id,
                    )
                    if row is None:
                        raise ControlPlaneNotFoundError(f'model-offering-not-found:{o_id}')
                    cur = self._model_offering_row_to_dict(row)
                    if cur['version'] != expected_version:
                        raise ControlPlaneConflictError(
                            f'model-offering-version-conflict:{o_id}:expected={expected_version}:actual={cur["version"]}'
                        )
                    await conn.execute(
                        'DELETE FROM veronica_cp_model_offerings WHERE offering_id = $1 AND version = $2',
                        o_id,
                        expected_version,
                    )
                    await self._append_audit_in_tx(
                        conn,
                        tenant_id=cur['tenant_scope'],
                        actor_principal_id=actor_id,
                        action='model_offering.delete',
                        request_digest=request_digest,
                        payload={'offering_id': o_id, 'deleted_version': cur['version'], 'reason': clean_reason},
                    )
                    return {'deleted': True, 'offering_id': o_id, 'deleted_version': cur['version']}

        with self._lock:
            self._require_open()
            return self._run(_op())

    def resolve_model_offering(
        self,
        *,
        tenant_id: str,
        model_role: str,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        required_completion_mode: Optional[str] = None,
        allowed_models: Optional[List[str]] = None,
        explicit_model: Optional[str] = None,
    ) -> dict:
        roles, all_offerings, providers = self._read_routing_snapshot()
        return resolve_model_offering_from_records(
            roles=roles,
            offerings=[o for o in all_offerings if o.get('enabled')],
            providers=providers,
            tenant_id=tenant_id,
            model_role=model_role,
            required_input_modalities=required_input_modalities,
            required_output_modalities=required_output_modalities,
            required_completion_mode=required_completion_mode,
            allowed_models=allowed_models,
            explicit_model=explicit_model,
        )

    def inspect_explicit_model(self, *, tenant_id: str, model: str) -> dict:
        roles, all_offerings, providers = self._read_routing_snapshot()
        return inspect_explicit_model_from_records(
            roles=roles,
            offerings=all_offerings,
            providers=providers,
            tenant_id=tenant_id,
            model=model,
        )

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
