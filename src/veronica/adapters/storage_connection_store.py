"""Persistent tenant/app preview policy, external storage connection registry & non-sensitive audit store.

Zero external dependencies (Python 3.14+ stdlib sqlite3 WAL; optional PostgreSQL adapter hook).
Enforces monotonic CAS versioning, inheritance tombstones for app-level policy overrides,
and strict lifecycle state transitions for governed Object Storage / Cloud FS connections.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sqlite3
import threading
import time
from typing import Any, Dict, List, Mapping, Optional, Tuple
from uuid import uuid4

from veronica.adapters.preview_postgres_store import acquire_preview_advisory_locks
from veronica.preview_contract import (
    MAX_REASON_LEN,
    PreviewContractError,
    STORAGE_LIFECYCLE_TRANSITIONS,
    StorageConnectionSpec,
    TENANT_DEFAULT_SCOPE_KEY,
    TenantPreviewPolicy,
    scope_key_for_app,
)


class PreviewGovernanceConflictError(ValueError):
    """Raised on monotonic CAS version mismatch or duplicate resource creation (HTTP 409)."""


class PreviewGovernanceNotFoundError(KeyError):
    """Raised when a preview policy or storage connection is not found (HTTP 404)."""


class PreviewGovernanceStore:
    """Thread-safe SQLite WAL store for preview policies, storage connections, and preview audit logs."""

    def __init__(
        self,
        db_path: Path,
        *,
        postgres_dsn: Optional[str] = None,
        pg_conn: Optional[Any] = None,
    ) -> None:
        raw_p = Path(db_path)
        if raw_p.is_symlink():
            raise ValueError('preview-governance-store-symlink-rejected')
        self._db_path = raw_p.resolve()
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._postgres_dsn = postgres_dsn
        self._is_pg = pg_conn is not None
        self._lock = threading.RLock()
        self._closed = False
        if pg_conn is not None:
            self._conn: Any = pg_conn
        else:
            self._conn = sqlite3.connect(str(self._db_path), timeout=30.0, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            try:
                self._conn.execute('PRAGMA journal_mode=WAL')
                self._conn.execute('PRAGMA synchronous=FULL')
                self._conn.execute('PRAGMA busy_timeout=30000')
                self._init_schema()
            except BaseException:
                self._conn.close()
                raise

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS preview_policies (
                    tenant_id TEXT NOT NULL,
                    scope_key TEXT NOT NULL,
                    app_id TEXT,
                    version INTEGER NOT NULL,
                    inherited INTEGER NOT NULL DEFAULT 0,
                    policy_json TEXT NOT NULL,
                    updated_by TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (tenant_id, scope_key)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS storage_connections (
                    tenant_id TEXT NOT NULL,
                    connection_id TEXT NOT NULL,
                    backend_kind TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    state TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    spec_json TEXT NOT NULL,
                    last_probe_json TEXT,
                    created_by TEXT NOT NULL,
                    updated_by TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT '',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (tenant_id, connection_id)
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS preview_audit_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT UNIQUE NOT NULL,
                    tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    source_kind TEXT NOT NULL DEFAULT '',
                    source_ref TEXT NOT NULL DEFAULT '',
                    target_ref TEXT NOT NULL DEFAULT '',
                    before_version TEXT NOT NULL DEFAULT '',
                    after_version TEXT NOT NULL DEFAULT '',
                    auth_decision TEXT NOT NULL DEFAULT '',
                    scan_decision TEXT NOT NULL DEFAULT '',
                    outcome TEXT NOT NULL DEFAULT '',
                    detail_json TEXT NOT NULL DEFAULT '{}',
                    created_at REAL NOT NULL
                )
                """
            )
            self._conn.execute(
                'CREATE INDEX IF NOT EXISTS idx_preview_audit_tenant ON preview_audit_events (tenant_id, seq DESC)'
            )

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                self._conn.close()

    # ── Preview Policy Governance (Tenant Default + App Override + CAS) ──────

    def get_policy_record(self, tenant_id: str, scope_key: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM preview_policies WHERE tenant_id = ? AND scope_key = ?',
                (tenant_id, scope_key),
            ).fetchone()
            if row is None:
                return None
            return {
                'tenant_id': row['tenant_id'],
                'scope_key': row['scope_key'],
                'app_id': row['app_id'],
                'version': int(row['version']),
                'inherited': bool(row['inherited']),
                'policy': json.loads(row['policy_json']),
                'updated_by': row['updated_by'],
                'reason': row['reason'],
                'updated_at': float(row['updated_at']),
            }

    def resolve_effective_policy(
        self,
        tenant_id: str,
        *,
        app_id: Optional[str] = None,
    ) -> Tuple[TenantPreviewPolicy, str, int, Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:
        """Resolve effective policy `(policy, source, scope_version, tenant_rec, app_rec)`."""
        scope_key, norm_app = scope_key_for_app(app_id)
        tenant_rec = self.get_policy_record(tenant_id, TENANT_DEFAULT_SCOPE_KEY)
        app_rec = self.get_policy_record(tenant_id, scope_key) if norm_app is not None else None

        tenant_policy = (
            TenantPreviewPolicy.from_payload(tenant_rec['policy'])
            if tenant_rec is not None
            else TenantPreviewPolicy.default()
        )
        if norm_app is not None:
            if app_rec is not None and not app_rec['inherited']:
                eff = TenantPreviewPolicy.from_payload(app_rec['policy'], base=tenant_policy)
                return eff, 'app_override', int(app_rec['version']), tenant_rec, app_rec
            scope_ver = int(app_rec['version']) if app_rec is not None else 0
            source = 'tenant_default' if tenant_rec is not None else 'system_default'
            return tenant_policy, source, scope_ver, tenant_rec, app_rec

        if tenant_rec is not None:
            return tenant_policy, 'tenant_default', int(tenant_rec['version']), tenant_rec, None
        return TenantPreviewPolicy.default(), 'system_default', 0, None, None

    def upsert_policy(
        self,
        *,
        tenant_id: str,
        app_id: Optional[str],
        expected_version: int,
        policy_payload: Optional[Mapping[str, Any]],
        inherit: bool = False,
        actor_principal_id: str,
        reason: str = '',
    ) -> Dict[str, Any]:
        if type(expected_version) is not int or expected_version < 0:
            raise PreviewContractError('preview-policy-invalid-expected-version')
        scope_key, norm_app = scope_key_for_app(app_id)
        if inherit and norm_app is None:
            raise PreviewContractError('preview-policy-tenant-cannot-inherit')
        clean_reason = str(reason or '').strip()[:MAX_REASON_LEN]
        now = time.time()

        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                lock_specs = [('policy', (tenant_id, scope_key))]
                if norm_app is not None:
                    lock_specs.append(('policy', (tenant_id, TENANT_DEFAULT_SCOPE_KEY)))
                acquire_preview_advisory_locks(self._conn, lock_specs, is_pg=self._is_pg)
                existing = self._conn.execute(
                    'SELECT version, policy_json, inherited FROM preview_policies WHERE tenant_id = ? AND scope_key = ?',
                    (tenant_id, scope_key),
                ).fetchone()
                cur_ver = int(existing['version']) if existing is not None else 0
                if cur_ver != expected_version:
                    raise PreviewGovernanceConflictError(
                        f'preview-policy-cas-conflict:expected={expected_version}:actual={cur_ver}'
                    )
                next_ver = cur_ver + 1

                if inherit:
                    stored_dict: Dict[str, Any] = {}
                    inherited_flag = 1
                else:
                    if policy_payload is None:
                        raise PreviewContractError('preview-policy-payload-required')
                    base_pol: Optional[TenantPreviewPolicy] = None
                    if norm_app is not None:
                        t_row = self._conn.execute(
                            'SELECT policy_json FROM preview_policies WHERE tenant_id = ? AND scope_key = ?',
                            (tenant_id, TENANT_DEFAULT_SCOPE_KEY),
                        ).fetchone()
                        if t_row is not None:
                            base_pol = TenantPreviewPolicy.from_payload(json.loads(t_row['policy_json']))
                    validated = TenantPreviewPolicy.from_payload(policy_payload, base=base_pol)
                    stored_dict = validated.to_dict()
                    inherited_flag = 0

                self._conn.execute(
                    """
                    INSERT INTO preview_policies
                        (tenant_id, scope_key, app_id, version, inherited, policy_json, updated_by, reason, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(tenant_id, scope_key) DO UPDATE SET
                        version = excluded.version,
                        inherited = excluded.inherited,
                        policy_json = excluded.policy_json,
                        updated_by = excluded.updated_by,
                        reason = excluded.reason,
                        updated_at = excluded.updated_at
                    """,
                    (
                        tenant_id,
                        scope_key,
                        norm_app,
                        next_ver,
                        inherited_flag,
                        json.dumps(stored_dict, sort_keys=True, separators=(',', ':')),
                        actor_principal_id,
                        clean_reason,
                        now,
                    ),
                )
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise

        self.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='preview.policy.updated',
            source_kind='policy',
            source_ref=scope_key,
            before_version=str(expected_version),
            after_version=str(next_ver),
            auth_decision='allowed',
            outcome='ok',
            detail={'inherited': bool(inherit), 'reason': clean_reason},
        )
        return self.get_policy_record(tenant_id, scope_key) or {}

    # ── Storage Connection Governance (CRUD + Probe + Lifecycle CAS) ─────────

    def _row_to_connection(self, row: sqlite3.Row) -> Tuple[StorageConnectionSpec, Dict[str, Any]]:
        raw_spec = json.loads(row['spec_json'])
        spec = StorageConnectionSpec.from_payload(
            row['tenant_id'],
            raw_spec,
            version=int(row['version']),
            state=str(row['state']),
        )
        meta = {
            'last_probe': json.loads(row['last_probe_json']) if row['last_probe_json'] else None,
            'created_by': row['created_by'],
            'updated_by': row['updated_by'],
            'reason': row['reason'],
            'created_at': float(row['created_at']),
            'updated_at': float(row['updated_at']),
        }
        return spec, meta

    def create_connection(
        self,
        *,
        tenant_id: str,
        payload: Mapping[str, Any],
        actor_principal_id: str,
        reason: str = '',
    ) -> Dict[str, Any]:
        spec = StorageConnectionSpec.from_payload(tenant_id, payload, version=1, state='draft')
        now = time.time()
        clean_reason = str(reason or '').strip()[:MAX_REASON_LEN]
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('policy', (spec.tenant_id, f'conn:{spec.connection_id}'))],
                    is_pg=self._is_pg,
                )
                dup = self._conn.execute(
                    'SELECT 1 FROM storage_connections WHERE tenant_id = ? AND connection_id = ?',
                    (spec.tenant_id, spec.connection_id),
                ).fetchone()
                if dup is not None:
                    raise PreviewGovernanceConflictError(f'storage-connection-exists:{spec.connection_id}')
                self._conn.execute(
                    """
                    INSERT INTO storage_connections (
                        tenant_id, connection_id, backend_kind, provider, state, version,
                        spec_json, last_probe_json, created_by, updated_by, reason, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?)
                    """,
                    (
                        spec.tenant_id,
                        spec.connection_id,
                        spec.backend_kind,
                        spec.provider,
                        spec.state,
                        spec.version,
                        json.dumps(spec.to_public_dict(), sort_keys=True, separators=(',', ':')),
                        actor_principal_id,
                        actor_principal_id,
                        clean_reason,
                        now,
                        now,
                    ),
                )
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise
        self.append_audit(
            tenant_id=spec.tenant_id,
            principal_id=actor_principal_id,
            action='storage.connection.created',
            source_kind=spec.backend_kind,
            source_ref=spec.connection_id,
            after_version='1',
            auth_decision='allowed',
            outcome='ok',
            detail={'provider': spec.provider, 'allowed_operations': list(spec.allowed_operations)},
        )
        return self.get_connection_public(spec.tenant_id, spec.connection_id)

    def get_connection(self, tenant_id: str, connection_id: str) -> StorageConnectionSpec:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM storage_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            if row is None:
                raise PreviewGovernanceNotFoundError(f'storage-connection-not-found:{connection_id}')
            spec, _ = self._row_to_connection(row)
            return spec

    def get_connection_public(self, tenant_id: str, connection_id: str) -> Dict[str, Any]:
        with self._lock:
            row = self._conn.execute(
                'SELECT * FROM storage_connections WHERE tenant_id = ? AND connection_id = ?',
                (tenant_id, connection_id),
            ).fetchone()
            if row is None:
                raise PreviewGovernanceNotFoundError(f'storage-connection-not-found:{connection_id}')
            spec, meta = self._row_to_connection(row)
            out = spec.to_public_dict()
            out.update(meta)
            return out

    def list_connections(self, tenant_id: str, *, include_archived: bool = False) -> List[Dict[str, Any]]:
        with self._lock:
            if include_archived:
                rows = self._conn.execute(
                    'SELECT * FROM storage_connections WHERE tenant_id = ? ORDER BY created_at DESC',
                    (tenant_id,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM storage_connections WHERE tenant_id = ? AND state != 'archived' ORDER BY created_at DESC",
                    (tenant_id,),
                ).fetchall()
            result: List[Dict[str, Any]] = []
            for row in rows:
                spec, meta = self._row_to_connection(row)
                item = spec.to_public_dict()
                item.update(meta)
                result.append(item)
            return result

    def update_connection(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        expected_version: int,
        patch: Mapping[str, Any],
        actor_principal_id: str,
        reason: str = '',
    ) -> Dict[str, Any]:
        if type(expected_version) is not int or expected_version < 1:
            raise PreviewContractError('storage-connection-invalid-expected-version')
        now = time.time()
        clean_reason = str(reason or '').strip()[:MAX_REASON_LEN]
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('policy', (tenant_id, f'conn:{connection_id}'))],
                    is_pg=self._is_pg,
                )
                row = self._conn.execute(
                    'SELECT * FROM storage_connections WHERE tenant_id = ? AND connection_id = ?',
                    (tenant_id, connection_id),
                ).fetchone()
                if row is None:
                    raise PreviewGovernanceNotFoundError(f'storage-connection-not-found:{connection_id}')
                cur_spec, _ = self._row_to_connection(row)
                if cur_spec.state == 'archived':
                    raise PreviewGovernanceConflictError('storage-connection-archived')
                if cur_spec.version != expected_version:
                    raise PreviewGovernanceConflictError(
                        f'storage-connection-cas-conflict:expected={expected_version}:actual={cur_spec.version}'
                    )
                merged = cur_spec.to_public_dict()
                for key in (
                    'display_name',
                    'logical_secret_id',
                    'allowed_operations',
                    'endpoint_url',
                    'region',
                    'allowed_buckets',
                    'allowed_prefixes',
                    'path_style',
                    'supports_conditional_write',
                    'allow_private_endpoint',
                    'mount_root_id',
                    'allowed_subpaths',
                    'supports_atomic_replace',
                    'supports_exclusive_lock',
                ):
                    if key in patch:
                        merged[key] = patch[key]
                merged['connection_id'] = connection_id
                merged['backend_kind'] = cur_spec.backend_kind
                merged['provider'] = cur_spec.provider
                next_ver = cur_spec.version + 1
                # NEW-P1-11: Any change to security-sensitive config digest reverts active/verified back to draft for re-probe
                candidate_spec = StorageConnectionSpec.from_payload(
                    tenant_id, merged, version=next_ver, state=cur_spec.state
                )
                needs_reprobe = self.connection_config_digest(cur_spec) != self.connection_config_digest(candidate_spec)
                next_state = 'draft' if (needs_reprobe and cur_spec.state in ('verified', 'active')) else cur_spec.state
                next_spec = StorageConnectionSpec.from_payload(
                    tenant_id, merged, version=next_ver, state=next_state
                )
                self._conn.execute(
                    """
                    UPDATE storage_connections
                    SET state = ?, version = ?, spec_json = ?, updated_by = ?, reason = ?, updated_at = ?
                    WHERE tenant_id = ? AND connection_id = ?
                    """,
                    (
                        next_spec.state,
                        next_spec.version,
                        json.dumps(next_spec.to_public_dict(), sort_keys=True, separators=(',', ':')),
                        actor_principal_id,
                        clean_reason,
                        now,
                        tenant_id,
                        connection_id,
                    ),
                )
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise
        self.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='storage.connection.updated',
            source_kind=cur_spec.backend_kind,
            source_ref=connection_id,
            before_version=str(expected_version),
            after_version=str(next_ver),
            auth_decision='allowed',
            outcome='ok',
            detail={'state': next_spec.state, 'reason': clean_reason},
        )
        return self.get_connection_public(tenant_id, connection_id)

    @staticmethod
    def connection_config_digest(spec: StorageConnectionSpec) -> str:
        relevant = {
            'backend_kind': spec.backend_kind,
            'provider': spec.provider,
            'logical_secret_id': spec.logical_secret_id,
            'allowed_operations': sorted(spec.allowed_operations),
            'endpoint_url': spec.endpoint_url,
            'region': spec.region,
            'allowed_buckets': list(spec.allowed_buckets),
            'allowed_prefixes': list(spec.allowed_prefixes),
            'path_style': spec.path_style,
            'allow_private_endpoint': spec.allow_private_endpoint,
            'mount_root_id': spec.mount_root_id,
            'allowed_subpaths': list(spec.allowed_subpaths),
            'supports_conditional_write': spec.supports_conditional_write,
            'supports_atomic_replace': spec.supports_atomic_replace,
            'supports_exclusive_lock': spec.supports_exclusive_lock,
        }
        return hashlib.sha256(json.dumps(relevant, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()

    def record_probe_result(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        probe_result: Mapping[str, Any],
        actor_principal_id: str,
        expected_version: Optional[int] = None,
        expected_config_digest: Optional[str] = None,
        auto_verify: bool = True,
    ) -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('policy', (tenant_id, f'conn:{connection_id}'))],
                    is_pg=self._is_pg,
                )
                row = self._conn.execute(
                    'SELECT * FROM storage_connections WHERE tenant_id = ? AND connection_id = ?',
                    (tenant_id, connection_id),
                ).fetchone()
                if row is None:
                    raise PreviewGovernanceNotFoundError(f'storage-connection-not-found:{connection_id}')
                cur_spec, _ = self._row_to_connection(row)
                cur_digest = self.connection_config_digest(cur_spec)
                if expected_version is not None and cur_spec.version != expected_version:
                    raise PreviewGovernanceConflictError('storage-connection-probe-version-drift')
                if expected_config_digest is not None and cur_digest != expected_config_digest:
                    raise PreviewGovernanceConflictError('storage-connection-probe-config-drift')
                bound_probe = dict(probe_result)
                bound_probe['config_digest'] = cur_digest
                bound_probe['probed_version'] = cur_spec.version
                next_state = cur_spec.state
                next_ver = cur_spec.version
                if auto_verify and bound_probe.get('ok') is True and cur_spec.state in ('draft', 'disabled'):
                    next_state = 'verified'
                    next_ver = cur_spec.version + 1
                self._conn.execute(
                    """
                    UPDATE storage_connections
                    SET state = ?, version = ?, last_probe_json = ?, updated_by = ?, updated_at = ?
                    WHERE tenant_id = ? AND connection_id = ?
                    """,
                    (
                        next_state,
                        next_ver,
                        json.dumps(bound_probe, sort_keys=True, separators=(',', ':')),
                        actor_principal_id,
                        now,
                        tenant_id,
                        connection_id,
                    ),
                )
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise
        self.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='storage.connection.probed',
            source_kind=cur_spec.backend_kind,
            source_ref=connection_id,
            before_version=str(cur_spec.version),
            after_version=str(next_ver),
            auth_decision='allowed',
            outcome='ok' if probe_result.get('ok') else 'failed',
            detail={'reachable': bool(probe_result.get('ok')), 'state': next_state},
        )
        return self.get_connection_public(tenant_id, connection_id)

    def transition_connection(
        self,
        *,
        tenant_id: str,
        connection_id: str,
        target_state: str,
        expected_version: int,
        actor_principal_id: str,
        reason: str = '',
    ) -> Dict[str, Any]:
        if type(expected_version) is not int or expected_version < 1:
            raise PreviewContractError('storage-connection-invalid-expected-version')
        clean_target = str(target_state or '').strip().lower()
        clean_reason = str(reason or '').strip()[:MAX_REASON_LEN]
        now = time.time()
        with self._lock:
            self._conn.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._conn,
                    [('policy', (tenant_id, f'conn:{connection_id}'))],
                    is_pg=self._is_pg,
                )
                row = self._conn.execute(
                    'SELECT * FROM storage_connections WHERE tenant_id = ? AND connection_id = ?',
                    (tenant_id, connection_id),
                ).fetchone()
                if row is None:
                    raise PreviewGovernanceNotFoundError(f'storage-connection-not-found:{connection_id}')
                cur_spec, meta = self._row_to_connection(row)
                if cur_spec.version != expected_version:
                    raise PreviewGovernanceConflictError(
                        f'storage-connection-cas-conflict:expected={expected_version}:actual={cur_spec.version}'
                    )
                # Manual transition cannot forge 'verified'; 'verified' is ONLY produced by a live probe
                if clean_target == 'verified':
                    raise PreviewGovernanceConflictError('storage-connection-verified-requires-live-probe')
                allowed_targets = STORAGE_LIFECYCLE_TRANSITIONS.get(cur_spec.state, frozenset())
                if clean_target not in allowed_targets:
                    raise PreviewGovernanceConflictError(
                        f'storage-connection-invalid-transition:{cur_spec.state}->{clean_target}'
                    )
                if clean_target == 'active':
                    if cur_spec.state not in ('verified', 'draining'):
                        raise PreviewGovernanceConflictError('storage-connection-must-verify-before-activate')
                    lp = meta.get('last_probe') or {}
                    if lp.get('ok') is not True or lp.get('config_digest') != self.connection_config_digest(cur_spec):
                        raise PreviewGovernanceConflictError('storage-connection-probe-missing-or-stale')
                next_ver = cur_spec.version + 1
                self._conn.execute(
                    """
                    UPDATE storage_connections
                    SET state = ?, version = ?, updated_by = ?, reason = ?, updated_at = ?
                    WHERE tenant_id = ? AND connection_id = ?
                    """,
                    (clean_target, next_ver, actor_principal_id, clean_reason, now, tenant_id, connection_id),
                )
                self._conn.commit()
            except BaseException:
                self._conn.rollback()
                raise
        self.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='storage.connection.transitioned',
            source_kind=cur_spec.backend_kind,
            source_ref=connection_id,
            before_version=str(expected_version),
            after_version=str(next_ver),
            auth_decision='allowed',
            outcome='ok',
            detail={'from': cur_spec.state, 'to': clean_target, 'reason': clean_reason},
        )
        return self.get_connection_public(tenant_id, connection_id)

    # ── Non-Sensitive Structured Audit Log ───────────────────────────────────

    def append_audit(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        action: str,
        source_kind: str = '',
        source_ref: str = '',
        target_ref: str = '',
        before_version: str = '',
        after_version: str = '',
        auth_decision: str = '',
        scan_decision: str = '',
        outcome: str = '',
        detail: Optional[Mapping[str, Any]] = None,
    ) -> str:
        """Append a non-sensitive preview/edit/storage audit event (never records body, secrets, or signed URLs)."""
        event_id = 'pevt_' + uuid4().hex
        safe_detail: Dict[str, Any] = {}
        forbidden_keys = {'content', 'content_utf8', 'body', 'secret', 'password', 'token', 'signed_url', 'authorization'}
        for k, v in (detail or {}).items():
            kl = str(k).lower()
            if kl in forbidden_keys:
                continue
            if isinstance(v, (str, int, float, bool)) or v is None:
                safe_detail[str(k)] = v if not isinstance(v, str) else v[:240]
            elif isinstance(v, list):
                safe_detail[str(k)] = [str(x)[:120] for x in v[:20]]
        with self._lock:
            with self._conn:
                self._conn.execute(
                    """
                    INSERT INTO preview_audit_events (
                        event_id, tenant_id, principal_id, action, source_kind,
                        source_ref, target_ref, before_version, after_version,
                        auth_decision, scan_decision, outcome, detail_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event_id,
                        tenant_id,
                        principal_id,
                        action,
                        source_kind,
                        source_ref[:256],
                        target_ref[:256],
                        before_version[:128],
                        after_version[:128],
                        auth_decision[:64],
                        scan_decision[:64],
                        outcome[:64],
                        json.dumps(safe_detail, sort_keys=True, separators=(',', ':')),
                        time.time(),
                    ),
                )
        return event_id

    def list_audit_events(self, tenant_id: str, *, limit: int = 100) -> List[Dict[str, Any]]:
        capped = max(1, min(int(limit), 500))
        with self._lock:
            rows = self._conn.execute(
                'SELECT * FROM preview_audit_events WHERE tenant_id = ? ORDER BY seq DESC LIMIT ?',
                (tenant_id, capped),
            ).fetchall()
            return [
                {
                    'seq': int(r['seq']),
                    'event_id': r['event_id'],
                    'tenant_id': r['tenant_id'],
                    'principal_id': r['principal_id'],
                    'action': r['action'],
                    'source_kind': r['source_kind'],
                    'source_ref': r['source_ref'],
                    'target_ref': r['target_ref'],
                    'before_version': r['before_version'],
                    'after_version': r['after_version'],
                    'auth_decision': r['auth_decision'],
                    'scan_decision': r['scan_decision'],
                    'outcome': r['outcome'],
                    'detail': json.loads(r['detail_json'] or '{}'),
                    'created_at': float(r['created_at']),
                }
                for r in rows
            ]
