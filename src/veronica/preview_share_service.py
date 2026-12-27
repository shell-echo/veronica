"""Governed Task & Artifact External Sharing orchestrator over Veronica PreviewService.

Security & Sovereignty Architecture:
  - Every share grant creates an independent read-only snapshot scope (`share:<share_id>`)
    with its own BP03R2 per-generation encryption key (`SessionGenerationKeyStore`) and
    opaque representation IDs / ETags.
  - External visitors NEVER receive origin `tenant_id`, `session_id`, `principal_id`,
    sandbox paths, or raw object storage URLs; descriptors expose only `/api/share/<token>/...`.
  - Share tokens are 256-bit high-entropy values (`vshr_...`) hashed with SHA-256 at rest
    and returned in plaintext ONLY ONCE on creation.
  - Optional passcodes are hashed with per-share PBKDF2-HMAC-SHA256 (200k iterations) with
    anti-brute-force lockout.
  - Cascading revocation: revoking a share, erasing the origin session, suspending/archiving
    the tenant, disabling sharing policy, or withdrawing a pinned delivery revision
    immediately blocks external access, terminates in-flight Range leases, and destroys
    the share's generation key.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib import parse as urlparse
from uuid import uuid4

from veronica.adapters.preview_postgres_store import acquire_preview_advisory_locks
from veronica.adapters.watermark_rasterizer import RASTERIZABLE_IMAGE_MIMES
from veronica.preview_contract import (
    CURRENT_PREVIEW_SCHEMA_VERSION,
    HARD_MAX_INLINE_BYTES,
    HARD_MAX_PAGES,
    OFFICE_FORMATS,
    AllowedActions,
    EditCapability,
    PreviewContractError,
    PreviewSource,
    Representation,
    build_dynamic_watermark,
    can_access_presentation_scene,
)
from veronica.preview_presentation_scene import (
    extract_presentation_scene,
    extract_visible_slide_projection_map,
)
from veronica.preview_formats import (
    FormatDetectionResult,
    MIME_BY_FORMAT,
    StreamingContentScanner,
    align_utf8_window_slice,
    check_content_safety,
    default_representation_profile,
    detect_real_format,
    detect_real_format_from_header,
    extract_office_document_pages,
    inspect_zip_office_file,
    read_delimited_window_streaming,
    search_stream_literal,
)
from veronica.preview_worker_service import CONVERTER_VERSION
from veronica.preview_service import (
    PreparedRangeStream,
    PreviewForbiddenError,
    PreviewMethodNotAllowedError,
    PreviewNotFoundError,
    PreviewPreconditionFailedError,
    PreviewService,
    _SAFE_INLINE_STREAM_FORMATS,
    _if_match_satisfies,
    _if_none_match_matches,
)
from veronica.preview_share_contract import (
    ShareGrantCreateRequest,
    sanitize_task_transcript,
    validate_share_token,
)
from veronica.computer_replay import parse_http_byte_range


_PBKDF2_ITERS = 200_000
_MAX_PASSCODE_FAILURES = 5
_GLOBAL_PASSCODE_FAILURES = 20
_PASSCODE_LOCKOUT_SECONDS = 300.0
_MAX_VISITOR_PASSCODE_BUCKETS = 4096
_MAX_VIEWS_ITEM_GRACE_SECONDS = 300.0

# Deterministic anomaly detection thresholds (evaluated inside shared DB transaction)
_ANOMALY_BURST_WINDOW_SEC = 60.0
_ANOMALY_BURST_THRESHOLD = 30
_ANOMALY_MULTI_CLIENT_WINDOW_SEC = 600.0
_ANOMALY_MULTI_CLIENT_THRESHOLD = 5
_ANOMALY_DENIED_WINDOW_SEC = 300.0
_ANOMALY_DENIED_THRESHOLD = 5
_ANOMALY_BULK_DOWNLOAD_WINDOW_SEC = 300.0
_ANOMALY_BULK_DOWNLOAD_THRESHOLD = 5


def _sanitize_user_agent(raw: Optional[str]) -> str:
    if not raw or not isinstance(raw, str):
        return 'unknown'
    cleaned = ''.join(ch if 32 <= ord(ch) < 127 else ' ' for ch in raw).strip()
    return (cleaned[:96] if cleaned else 'unknown')


class ShareAuthRequiredError(PermissionError):
    """Raised when an internal or invited share requires an authenticated Studio session."""


class SharePasscodeRequiredError(PermissionError):
    """Raised when a passcode-protected share has not been unlocked."""


class ShareRateLimitedError(RuntimeError):
    """Raised when a passcode brute-force lockout or rate limit is triggered."""


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def _hash_passcode(passcode: str) -> Tuple[str, str]:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac('sha256', passcode.encode('utf-8'), salt.encode('ascii'), _PBKDF2_ITERS)
    return dk.hex(), salt


def _verify_passcode(passcode: str, expected_hash: str, salt: str) -> bool:
    dk = hashlib.pbkdf2_hmac('sha256', passcode.encode('utf-8'), salt.encode('ascii'), _PBKDF2_ITERS).hex()
    return hmac.compare_digest(dk, expected_hash)


def _share_allows_fallback_to_pages(policy: Any, fmt: str) -> bool:
    """Mirror PreviewService fail-closed policy for remote Office engines on shared projections."""
    office_cfg = policy.office_engine
    has_remote_office_engine = (
        fmt in OFFICE_FORMATS
        and office_cfg.provider in ('collabora_wopi', 'onlyoffice', 'wps_weboffice')
        and bool(office_cfg.endpoint_url)
    )
    return not (has_remote_office_engine and office_cfg.fallback_policy == 'fail_closed')


def _sanitize_shared_pptx_conversion_payload(
    conv_res: Mapping[str, Any],
    raw_pptx: bytes,
    *,
    max_pages: int,
    proj: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Project PPTX conversion output strictly onto visible slides (mapped by 1-based source slide number) and strip all speaker notes."""
    p = proj if proj is not None else extract_visible_slide_projection_map(raw_pptx, max_pages=max_pages)
    vis_indices: List[int] = list(p['visible_orig_indices'])
    hidden_set = set(int(i) for i in (p.get('hidden_orig_indices') or ()))
    vis_count = int(p['visible_count'])
    total_slides = int(p['total_slides'])

    sanitized = dict(conv_res)
    sanitized['outline'] = list(p['outline'])

    is_minimal_source_indexed = str(conv_res.get('capability_mode') or '') == 'minimal_local'

    raw_text_pages = conv_res.get('text_pages')
    if isinstance(raw_text_pages, list):
        # Always map source-indexed text pages (`minimal_local` or full slide list) strictly by 1-based
        # `p:sldIdLst` source slide number so hidden slides can NEVER slip into visible slots even under truncation.
        if is_minimal_source_indexed or len(raw_text_pages) == total_slides:
            by_src_num: Dict[int, Mapping[str, Any]] = {}
            for idx, tp in enumerate(raw_text_pages, start=1):
                if isinstance(tp, Mapping):
                    src_num = int(tp.get('page') or idx)
                    if src_num not in hidden_set:
                        by_src_num[src_num] = tp
            selected_tp = [by_src_num[orig_idx] for orig_idx in vis_indices if orig_idx in by_src_num]
        else:
            # LibreOffice/Poppler PDF text output already omits hidden slides; clamp strictly to vis_count
            selected_tp = [tp for tp in raw_text_pages[:vis_count] if isinstance(tp, Mapping)]

        cleaned_tp: List[Dict[str, Any]] = []
        for new_page, tp in enumerate(selected_tp, start=1):
            tp_copy = {k: v for k, v in tp.items() if k != 'notes'}
            tp_copy['page'] = new_page
            cleaned_tp.append(tp_copy)
        sanitized['text_pages'] = cleaned_tp

    raw_rendered = conv_res.get('rendered_pages')
    if isinstance(raw_rendered, list):
        if len(raw_rendered) == total_slides and hidden_set:
            by_src_rp: Dict[int, Mapping[str, Any]] = {}
            for idx, rp in enumerate(raw_rendered, start=1):
                if isinstance(rp, Mapping):
                    src_num = int(rp.get('page') or idx)
                    if src_num not in hidden_set:
                        by_src_rp[src_num] = rp
            selected_rp = [by_src_rp[orig_idx] for orig_idx in vis_indices if orig_idx in by_src_rp]
        else:
            selected_rp = [rp for rp in raw_rendered[:vis_count] if isinstance(rp, Mapping)]
        cleaned_rp: List[Dict[str, Any]] = []
        for new_page, rp in enumerate(selected_rp, start=1):
            rp_copy = dict(rp)
            rp_copy['page'] = new_page
            cleaned_rp.append(rp_copy)
        sanitized['rendered_pages'] = cleaned_rp

    sanitized['page_count'] = vis_count
    sanitized['_pptx_visible_projection_v1'] = True
    return sanitized


class PreviewShareService:
    """Authoritative control plane & isolated visitor plane for read-only task/artifact shares."""

    def __init__(
        self,
        preview_service: PreviewService,
        *,
        transcript_resolver: Optional[Callable[..., Sequence[Mapping[str, Any]]]] = None,
        tenant_active_checker: Optional[Callable[[str], bool]] = None,
        audit_salt: Optional[bytes] = None,
    ) -> None:
        self._preview = preview_service
        self._transcript_resolver = transcript_resolver
        self._tenant_active_checker = tenant_active_checker
        # P2-01: Share PreviewService's RLock because both services share the same SQLite/PG handle
        self._lock = preview_service._lock
        self._db = preview_service._db
        self._is_pg = preview_service._pg_conn is not None
        self._visitor_passcode_lock = threading.Lock()
        self._visitor_passcode_state: Dict[Tuple[str, str], Tuple[int, float]] = {}
        self._audit_salt = self._resolve_audit_salt(audit_salt)
        if preview_service._pg_conn is None:
            self._init_sqlite_schema()
        # BP03R2: Register scope erasure cleanup hook so share access logs are always purged on scope erasure
        self._preview.keys.add_cleanup_hook(self._purge_share_access_logs_for_scope)

    def _resolve_audit_salt(self, explicit_salt: Optional[bytes]) -> bytes:
        if explicit_salt is not None and len(explicit_salt) >= 16:
            return bytes(explicit_salt)
        env_salt = os.environ.get('VERONICA_SHARE_AUDIT_SALT', '').strip()
        if len(env_salt) >= 16:
            return hashlib.sha256(b'veronica-share-audit-salt-v1|' + env_salt.encode('utf-8')).digest()
        env_inter = os.environ.get('VERONICA_INTERSERVICE_SECRET', '').strip()
        if len(env_inter) >= 16:
            return hashlib.sha256(b'veronica-share-audit-salt-v1|' + env_inter.encode('utf-8')).digest()
        # P1-09 #2: In multi-replica PostgreSQL mode, NEVER fall back to replica-local file or random salt!
        # Atomically converge all replicas on a single shared salt stored in PostgreSQL.
        if self._preview._pg_conn is not None:
            candidate = secrets.token_bytes(32)
            now = time.time()
            try:
                with self._lock:
                    with self._db:
                        self._db.execute(
                            """
                            INSERT INTO preview_share_runtime_config (config_key, config_value, created_at)
                            VALUES ('share_audit_salt_v1', ?, ?)
                            ON CONFLICT (config_key) DO NOTHING
                            """,
                            (candidate, now),
                        )
                        row = self._db.execute(
                            "SELECT config_value FROM preview_share_runtime_config WHERE config_key = 'share_audit_salt_v1'"
                        ).fetchone()
                if row is None or len(bytes(row['config_value'])) < 32:
                    raise RuntimeError('preview-share-pg-audit-salt-unavailable')
                return bytes(row['config_value'])[:32]
            except Exception as exc:
                raise RuntimeError('preview-share-pg-audit-salt-unavailable') from exc
        salt_file = self._preview._root / '.share_audit_salt'
        try:
            if salt_file.exists() and not salt_file.is_symlink():
                raw = salt_file.read_bytes()
                if len(raw) >= 32:
                    return raw[:32]
            fresh = secrets.token_bytes(32)
            fd = os.open(str(salt_file), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.write(fd, fresh)
            finally:
                os.close(fd)
            return fresh
        except OSError:
            return secrets.token_bytes(32)

    def _hash_client_ip(self, tenant_id: str, share_id: str, client_ip: Optional[str]) -> str:
        clean_ip = (client_ip or '').strip()[:128] or 'unknown'
        msg = f'{tenant_id}|{share_id}|{clean_ip}'.encode('utf-8')
        return hmac.new(self._audit_salt, msg, hashlib.sha256).hexdigest()[:24]

    def _purge_share_access_logs_for_scope(self, tenant_id: str, scope_id: str, erased_generation: int) -> None:
        if not scope_id.startswith('share:'):
            return
        share_id = scope_id[len('share:'):]
        with self._lock:
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id)), ('share', (tenant_id, share_id))],
                    is_pg=self._is_pg,
                )
                self._db.execute(
                    'DELETE FROM preview_share_access_logs WHERE tenant_id = ? AND (share_id = ? OR (share_scope_id = ? AND generation <= ?))',
                    (tenant_id, share_id, scope_id, int(erased_generation)),
                )

    def _init_sqlite_schema(self) -> None:
        with self._lock:
            with self._db:
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_share_grants (
                        share_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        session_id TEXT NOT NULL,
                        app_id TEXT,
                        token_sha256 TEXT UNIQUE NOT NULL,
                        title TEXT NOT NULL,
                        description TEXT NOT NULL DEFAULT '',
                        visibility TEXT NOT NULL,
                        allowed_principals_json TEXT NOT NULL DEFAULT '[]',
                        passcode_hash TEXT,
                        passcode_salt TEXT,
                        passcode_failures INTEGER NOT NULL DEFAULT 0,
                        passcode_locked_until REAL NOT NULL DEFAULT 0,
                        state TEXT NOT NULL,
                        allow_download INTEGER NOT NULL DEFAULT 0,
                        allow_interactive_html INTEGER NOT NULL DEFAULT 0,
                        include_sanitized_transcript INTEGER NOT NULL DEFAULT 0,
                        max_views INTEGER,
                        view_count INTEGER NOT NULL DEFAULT 0,
                        last_view_at REAL NOT NULL DEFAULT 0,
                        policy_version INTEGER NOT NULL DEFAULT 0,
                        created_by TEXT NOT NULL,
                        created_at REAL NOT NULL,
                        expires_at REAL NOT NULL,
                        revoked_by TEXT,
                        revoked_at REAL,
                        revoked_reason TEXT NOT NULL DEFAULT '',
                        transcript_sealed BLOB
                    )
                    """
                )
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_share_items (
                        share_id TEXT NOT NULL,
                        item_id TEXT NOT NULL,
                        sort_order INTEGER NOT NULL,
                        source_kind TEXT NOT NULL,
                        source_revision_id TEXT,
                        descriptor_id TEXT NOT NULL,
                        filename TEXT NOT NULL,
                        format TEXT NOT NULL,
                        byte_length INTEGER NOT NULL,
                        allow_download INTEGER NOT NULL DEFAULT 0,
                        PRIMARY KEY (share_id, item_id)
                    )
                    """
                )
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_share_view_leases (
                        share_id TEXT NOT NULL,
                        visitor_key TEXT NOT NULL,
                        expires_at REAL NOT NULL,
                        PRIMARY KEY (share_id, visitor_key)
                    )
                    """
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_share_tenant_session ON preview_share_grants (tenant_id, session_id)'
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_share_tenant_state ON preview_share_grants (tenant_id, state)'
                )
                cols = {r[1] for r in self._db.execute('PRAGMA table_info(preview_share_grants)').fetchall()}
                if 'last_view_at' not in cols:
                    self._db.execute('ALTER TABLE preview_share_grants ADD COLUMN last_view_at REAL NOT NULL DEFAULT 0')
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_share_items_rev ON preview_share_items (source_revision_id)'
                )
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_share_access_logs (
                        log_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        share_id TEXT NOT NULL,
                        share_scope_id TEXT NOT NULL,
                        generation INTEGER NOT NULL,
                        event_kind TEXT NOT NULL,
                        outcome TEXT NOT NULL,
                        reason_code TEXT NOT NULL,
                        viewer_principal_id TEXT,
                        client_ip_hash TEXT NOT NULL,
                        user_agent_short TEXT NOT NULL,
                        item_id TEXT,
                        bytes_sent INTEGER NOT NULL DEFAULT 0,
                        anomaly_flags_json TEXT NOT NULL DEFAULT '[]',
                        created_at REAL NOT NULL
                    )
                    """
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_share_access_logs_share '
                    'ON preview_share_access_logs (tenant_id, share_id, created_at DESC)'
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_share_access_logs_tenant '
                    'ON preview_share_access_logs (tenant_id, created_at DESC)'
                )
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_share_erased_counters (
                        tenant_id TEXT NOT NULL,
                        share_id TEXT NOT NULL,
                        revoked_hit_count INTEGER NOT NULL DEFAULT 0,
                        expired_hit_count INTEGER NOT NULL DEFAULT 0,
                        last_hit_at REAL NOT NULL,
                        PRIMARY KEY (tenant_id, share_id)
                    )
                    """
                )

    # ── Control Plane: Create, List, Inspect & Revoke Share Grants ───────────

    def create_share(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        payload: Mapping[str, Any],
    ) -> Dict[str, Any]:
        """Snapshot approved task deliverables & optional sanitized transcript into an isolated share scope."""
        req = ShareGrantCreateRequest.from_payload(payload, tenant_id=tenant_id)
        session_probe_src = PreviewSource(kind='sandbox_file', session_id=req.session_id, path='/__share__')
        effective_app_id = self._preview._resolve_authoritative_app_id(
            tenant_id=tenant_id,
            principal_id=principal_id,
            source=session_probe_src,
            requested_app_id=None,
        )
        # Verify caller owns / has live read & export authorization on the origin session
        self._preview._require_auth(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action='export',
            source=session_probe_src,
            app_id=effective_app_id,
        )
        origin_scope = f'session:{req.session_id}'
        if self._preview.keys.is_erased(tenant_id, origin_scope):
            raise PreviewForbiddenError('share-origin-session-erased')

        # Enforce tenant/app sharing policy (fail-closed by default!)
        policy, policy_src, policy_ver, tenant_rec, app_rec = self._preview.governance.resolve_effective_policy(
            tenant_id, app_id=effective_app_id
        )
        policy_fp = self._preview._build_policy_fingerprint(policy_src, tenant_rec, app_rec)
        if not policy.allow_external_share:
            raise PreviewForbiddenError('preview-policy-external-share-disabled')
        if req.visibility == 'public_link' and not policy.allow_public_link_share:
            raise PreviewForbiddenError('preview-policy-public-link-share-disabled')
        if req.expires_in_seconds > policy.max_share_ttl_seconds:
            raise PreviewContractError('share-ttl-exceeds-policy-limit', str(policy.max_share_ttl_seconds))

        now = time.time()
        share_id = 'shr_' + uuid4().hex
        share_scope = f'share:{share_id}'
        share_token = 'vshr_' + secrets.token_urlsafe(32)
        token_digest = _hash_token(share_token)
        expires_at = now + float(req.expires_in_seconds)

        passcode_hash: Optional[str] = None
        passcode_salt: Optional[str] = None
        if req.passcode is not None:
            passcode_hash, passcode_salt = _hash_passcode(req.passcode)

        effective_download_grant = bool(req.allow_download and policy.allow_share_download)

        # Crash-safe reservation: persist `state='creating'` row and enforce tenant quota atomically
        # BEFORE minting any `share:<share_id>` key or encrypted snapshot chunks so even a mid-create
        # process crash remains discoverable by `cascade_revoke_for_session`.
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('share', (tenant_id, share_id)), ('share_quota', (tenant_id,))],
                    is_pg=self._is_pg,
                )
                active_cnt = int(
                    self._db.execute(
                        "SELECT COUNT(*) FROM preview_share_grants WHERE tenant_id = ? AND state IN ('active', 'creating') AND expires_at > ?",
                        (tenant_id, now),
                    ).fetchone()[0]
                )
                if active_cnt >= policy.max_active_shares_per_tenant:
                    self._db.rollback()
                    raise PreviewForbiddenError('share-active-quota-exceeded')
                self._db.execute(
                    """
                    INSERT INTO preview_share_grants (
                        share_id, tenant_id, session_id, app_id, token_sha256,
                        title, description, visibility, allowed_principals_json,
                        passcode_hash, passcode_salt, passcode_failures, passcode_locked_until,
                        state, allow_download, allow_interactive_html, include_sanitized_transcript,
                        max_views, view_count, last_view_at, policy_version, created_by, created_at, expires_at,
                        revoked_by, revoked_at, revoked_reason, transcript_sealed
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 'creating', ?, ?, 0, ?, 0, 0, ?, ?, ?, ?, NULL, NULL, '', NULL)
                    """,
                    (
                        share_id,
                        tenant_id,
                        req.session_id,
                        effective_app_id,
                        token_digest,
                        req.title,
                        req.description,
                        req.visibility,
                        json.dumps(list(req.allowed_principals), separators=(',', ':')),
                        passcode_hash,
                        passcode_salt,
                        int(effective_download_grant),
                        int(req.allow_interactive_html),
                        req.max_views,
                        policy_ver,
                        principal_id,
                        now,
                        expires_at,
                    ),
                )
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

        # Resolve, BP03R3-scan, and immutably snapshot each shared item under `share:<share_id>` (stream_copy only)
        created_items: List[Dict[str, Any]] = []
        created_descriptors: List[Tuple[str, Dict[str, Any], bytes, str, str, str, Optional[str]]] = []
        total_shared_bytes = 0
        try:
            share_gen = self._preview.keys.current_generation(tenant_id, share_scope)
            for sort_idx, src in enumerate(req.items):
                self._preview._require_auth(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    action='read',
                    source=src,
                    app_id=effective_app_id,
                )
                snapshot = self._preview._resolve_snapshot(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    source=src,
                    max_bytes=policy.max_file_bytes,
                )
                # P1-11: External/public shares MUST cover complete, non-truncated content!
                if req.visibility in ('invited_principals', 'public_link') and snapshot.truncated:
                    raise PreviewForbiddenError('share-item-truncated-forbidden')

                item_id = 'sitem_' + uuid4().hex[:16]
                src_key = f'share_snapshot:{share_id}:{item_id}'
                raw = b''
                if snapshot.stream_handle is not None:
                    sh = snapshot.stream_handle
                    try:
                        est_len = int(sh.total_bytes if sh.total_bytes is not None else snapshot.byte_length)
                        if total_shared_bytes + est_len > policy.max_share_total_bytes:
                            raise PreviewForbiddenError('share-total-bytes-quota-exceeded')
                        det = detect_real_format_from_header(
                            snapshot.filename, sh.header_bytes, est_len, declared_mime=snapshot.declared_mime
                        )
                        fmt = det.format
                        fmt_rule = policy.rule_for(fmt)
                        if not fmt_rule.allow_preview:
                            raise PreviewForbiddenError(f'share-format-preview-disabled:{fmt}')
                        subject_tag = f'share|{tenant_id}|{share_id}|{share_gen}|{sort_idx}|{snapshot.version_token}'
                        scanner = StreamingContentScanner(fmt, subject=subject_tag)

                        def _fin_share(actual_len: int, _sha: str) -> Dict[str, Any]:
                            if sh.verify_after_eof is not None:
                                sh.verify_after_eof()
                            so, sr, cl, _ = scanner.finalize(expected_bytes=sh.total_bytes if sh.total_bytes is not None else actual_len)
                            return {'scan_outcome': so, 'scan_reason': sr, 'closure_digest': cl}

                        remaining_quota = max(0, policy.max_share_total_bytes - total_shared_bytes)
                        chunk_info = self._preview.derived.put_chunked_stream(
                            tenant_id=tenant_id,
                            scope_id=share_scope,
                            generation=share_gen,
                            object_key=src_key,
                            chunks=sh.open_stream(),
                            max_bytes=min(policy.max_file_bytes, remaining_quota),
                            expected_total_bytes=sh.total_bytes,
                            metadata={
                                'filename': snapshot.filename,
                                'format': fmt,
                                'mime_type': det.mime_type,
                                'source_version': snapshot.version_token,
                            },
                            on_chunk_plaintext=scanner.feed,
                            finalize_check=_fin_share,
                        )
                        item_byte_len = int(chunk_info['total_bytes'])
                        item_sha256 = str(chunk_info['total_sha256'])
                        scan_outcome = str(chunk_info['metadata'].get('scan_outcome') or 'unresolved')
                        scan_reason = str(chunk_info['metadata'].get('scan_reason') or 'unresolved')
                        closure_digest = str(chunk_info['metadata'].get('closure_digest') or '')
                        chunk_object_id = chunk_info['object_id']
                        total_shared_bytes += item_byte_len
                    finally:
                        sh.close()

                    # Parity with inline path: streamed sandbox/storage files (> 64 KiB) whose
                    # format-specific BP03R3 inspection requires full container/DOM validation
                    # (OOXML, ODF, PDF, PNG, HTML/SVG/JSON within safe bounded limits) must run
                    # full `detect_real_format` + `check_content_safety` before gating shares.
                    full_inspect_cap = (
                        HARD_MAX_INLINE_BYTES
                        if fmt in ('html', 'svg', 'json')
                        else min(policy.max_file_bytes, 16 * 1024 * 1024)
                    )
                    if (
                        scan_outcome != 'failed'
                        and item_byte_len > 0
                        and item_byte_len <= full_inspect_cap
                        and fmt in ('docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods', 'pdf', 'image', 'html', 'svg', 'json')
                    ):
                        full_bytes = b''.join(
                            self._preview.derived.read_verified_range(
                                tenant_id=tenant_id,
                                scope_id=share_scope,
                                generation=share_gen,
                                object_id=chunk_object_id,
                                start=0,
                                end=item_byte_len - 1,
                            )
                        )
                        det = detect_real_format(
                            snapshot.filename, full_bytes, declared_mime=snapshot.declared_mime
                        )
                        fmt = det.format
                        fmt_rule = policy.rule_for(fmt)
                        if not fmt_rule.allow_preview:
                            raise PreviewForbiddenError(f'share-format-preview-disabled:{fmt}')
                        scan_outcome, scan_reason, closure_digest = check_content_safety(
                            full_bytes, fmt, subject=subject_tag
                        )
                        raw = full_bytes
                    elif scan_outcome != 'failed' and fmt in OFFICE_FORMATS and item_byte_len > full_inspect_cap:
                        import tempfile as _stf
                        from pathlib import Path as _Path
                        with self._preview._track_plaintext_work(
                            tenant_id=tenant_id,
                            scope_id=share_scope,
                            generation=share_gen,
                            kind='share_zipchk',
                        ) as _share_work:
                            with _stf.TemporaryDirectory(prefix='veronica_share_zipchk_') as ztmp:
                                _share_work['register_temp_dir'](_Path(ztmp))
                                tmp_zip = _Path(ztmp) / f'pkg.{fmt}'
                                self._preview.derived.stream_verified_to_file(
                                    tenant_id=tenant_id,
                                    scope_id=share_scope,
                                    generation=share_gen,
                                    object_id=chunk_object_id,
                                    dest_path=tmp_zip,
                                    max_bytes=policy.max_file_bytes,
                                )
                                real_fmt, real_mime, zip_err = inspect_zip_office_file(tmp_zip)
                        if zip_err is not None:
                            scan_outcome = 'failed'
                            scan_reason = zip_err
                            closure_digest = ''
                        elif real_fmt is None or real_fmt not in OFFICE_FORMATS:
                            scan_outcome = 'failed'
                            scan_reason = 'archive-unrecognized-office-package'
                            closure_digest = ''
                        elif real_fmt != fmt or (real_mime and real_mime != det.mime_type):
                            # P0-08: Re-evaluate format policy and closure digest on authentic container format.
                            # Never promote BP03R3 `unresolved` to `passed` solely because the ZIP is valid.
                            fmt = real_fmt
                            det = FormatDetectionResult(
                                **{
                                    **det.__dict__,
                                    'format': real_fmt,
                                    'mime_type': real_mime or MIME_BY_FORMAT.get(real_fmt, det.mime_type),
                                    'conflict_detected': True,
                                }
                            )
                            fmt_rule = policy.rule_for(fmt)
                            closure_digest = hashlib.sha256(
                                fmt.encode('utf-8') + b'\0' + bytes.fromhex(item_sha256)
                            ).hexdigest()
                            if not fmt_rule.allow_preview:
                                raise PreviewForbiddenError(f'share-format-preview-disabled:{fmt}')

                    if req.visibility in ('invited_principals', 'public_link'):
                        if scan_outcome != 'passed' or not closure_digest or not det.safe_for_preview:
                            raise PreviewForbiddenError(f'share-item-bp03r3-blocked:{scan_reason}')
                    else:
                        if scan_outcome == 'failed' or not det.safe_for_preview:
                            raise PreviewForbiddenError(f'share-item-bp03r3-blocked:{scan_reason}')
                else:
                    raw = snapshot.raw_bytes if snapshot.raw_bytes is not None else b''
                    if total_shared_bytes + len(raw) > policy.max_share_total_bytes:
                        raise PreviewForbiddenError('share-total-bytes-quota-exceeded')
                    det = detect_real_format(snapshot.filename, raw, declared_mime=snapshot.declared_mime)
                    fmt = det.format
                    fmt_rule = policy.rule_for(fmt)
                    if not fmt_rule.allow_preview:
                        raise PreviewForbiddenError(f'share-format-preview-disabled:{fmt}')

                    subject_tag = f'share|{tenant_id}|{share_id}|{share_gen}|{sort_idx}|{snapshot.version_token}'
                    scan_outcome, scan_reason, closure_digest = check_content_safety(raw, fmt, subject=subject_tag)

                    # Strict BP03R3 gate: external/public shares MUST pass content safety inspection cleanly!
                    if req.visibility in ('invited_principals', 'public_link'):
                        if scan_outcome != 'passed' or not closure_digest or not det.safe_for_preview:
                            raise PreviewForbiddenError(f'share-item-bp03r3-blocked:{scan_reason}')
                    else:
                        if scan_outcome == 'failed' or not det.safe_for_preview:
                            raise PreviewForbiddenError(f'share-item-bp03r3-blocked:{scan_reason}')

                    chunk_info = self._preview.derived.put_chunked_object(
                        tenant_id=tenant_id,
                        scope_id=share_scope,
                        generation=share_gen,
                        object_key=src_key,
                        data=raw,
                        metadata={
                            'filename': snapshot.filename,
                            'format': fmt,
                            'mime_type': det.mime_type,
                            'source_version': snapshot.version_token,
                        },
                    )
                    chunk_object_id = chunk_info['object_id']
                    item_byte_len = len(raw)
                    item_sha256 = snapshot.sha256
                    total_shared_bytes += item_byte_len

                # Scoped opaque validators (completely isolated from origin session ETags/IDs!)
                opaque_tag = self._preview.keys.derive_scope_hmac(
                    tenant_id,
                    share_scope,
                    share_gen,
                    f'share-rep|{item_id}|{fmt}|{snapshot.version_token}|{item_sha256}|{policy_ver}',
                )
                scoped_digest = self._preview.keys.derive_scope_hmac(
                    tenant_id, share_scope, share_gen, f'digest|{item_sha256}'
                )
                descriptor_id = 'psdesc_' + uuid4().hex
                rep_id = 'psrep_' + opaque_tag[:24]
                opaque_etag = f'"{opaque_tag[:32]}"'

                transport_kind, isolation_tier, _ = default_representation_profile(fmt)
                item_interactive = False
                if (
                    fmt == 'html'
                    and not snapshot.truncated
                    and req.allow_interactive_html
                    and policy.allow_interactive_html
                    and scan_outcome == 'passed'
                    and req.visibility != 'public_link'
                    and self._preview._interactive_html_approver is not None
                ):
                    item_interactive = bool(
                        self._preview._interactive_html_approver(
                            tenant_id=tenant_id,
                            principal_id=principal_id,
                            source=src,
                            closure_digest=closure_digest or item_sha256,
                        )
                    )

                if fmt in ('html', 'svg'):
                    if snapshot.truncated:
                        isolation_tier = 'trusted_ui'
                        item_interactive = False
                    elif fmt == 'html' and item_interactive:
                        isolation_tier = 'isolated_origin_iframe'
                    else:
                        isolation_tier = 'static_sandbox_iframe'

                # Optional derived conversion (PDF/Office/Video/Audio) isolated under `share:<share_id>`
                derived_cache_key: Optional[str] = None
                derived_payload: Optional[Dict[str, Any]] = None
                converter_id: Optional[str] = None
                converter_ver: Optional[str] = None
                degraded_reason: Optional[str] = None
                page_count: Optional[int] = None
                page_sizes: List[Dict[str, Any]] = []
                render_pdf_object_id: Optional[str] = None
                render_pdf_sha256: Optional[str] = None
                supports_page_thumbs = False
                sheet_names: Tuple[str, ...] = ()
                outline: List[Dict[str, Any]] = []
                media_meta: Dict[str, Any] = dict(det.media_metadata)
                capability_mode = getattr(self._preview.worker, 'capability_mode', 'minimal_local')

                needs_conversion = fmt in ('docx', 'pptx', 'xlsx', 'odt', 'odp', 'ods', 'pdf', 'video', 'audio')
                use_inline_conversion = (
                    snapshot.stream_handle is None
                    or (bool(raw) and (fmt in OFFICE_FORMATS or item_byte_len <= HARD_MAX_INLINE_BYTES))
                )
                if needs_conversion and use_inline_conversion:
                    pptx_proj: Optional[Dict[str, Any]] = None
                    worker_max_pages = int(policy.max_pages)
                    if fmt == 'pptx':
                        try:
                            pptx_proj = extract_visible_slide_projection_map(raw, max_pages=policy.max_pages)
                        except Exception as exc:
                            raise PreviewForbiddenError(f'share-pptx-projection-failed:{exc}') from exc
                        # Expand extraction bound across hidden slides so visible slides after hidden slides
                        # are included before clamping the final visible projection to `policy.max_pages`.
                        worker_max_pages = min(
                            max(int(policy.max_pages), int(pptx_proj['total_slides'])),
                            HARD_MAX_PAGES,
                        )
                    derived_cache_key = self._preview.derived.build_cache_key(
                        tenant_id=tenant_id,
                        scope_id=share_scope,
                        session_generation=share_gen,
                        source_kind='share_snapshot',
                        immutable_source_version=snapshot.version_token,
                        content_and_closure_digest=closure_digest or item_sha256,
                        converter_id=f'worker-{fmt}',
                        converter_version=CONVERTER_VERSION,
                        font_locale_profile='C.UTF-8',
                        output_spec=f'pages:{policy.max_pages}',
                        policy_version=policy_ver,
                        auth_projection=f'share:{req.visibility}:dl:{int(effective_download_grant)}',
                    )
                    try:
                        from veronica.preview_worker_service import RemotePreviewWorkerClient as _RemoteClientInline
                        if isinstance(self._preview.worker, _RemoteClientInline):
                            conv_res = self._preview.worker.probe_and_convert(
                                tenant_id=tenant_id,
                                session_id=share_scope,
                                job_id='psjob_' + uuid4().hex,
                                attempt=1,
                                source_version=snapshot.version_token,
                                policy_version=policy_ver,
                                filename=snapshot.filename,
                                data=raw,
                                detected_format=fmt,
                                max_pages=worker_max_pages,
                                session_generation=share_gen,
                            )
                        else:
                            conv_res = self._preview.worker.probe_and_convert(
                                tenant_id=tenant_id,
                                session_id=share_scope,
                                job_id='psjob_' + uuid4().hex,
                                attempt=1,
                                source_version=snapshot.version_token,
                                policy_version=policy_ver,
                                filename=snapshot.filename,
                                data=raw,
                                detected_format=fmt,
                                max_pages=worker_max_pages,
                            )
                    except Exception as exc:
                        conv_res = {'ok': False, 'error': str(exc)[:120]}
                    if conv_res.get('ok'):
                        if fmt == 'pptx':
                            try:
                                conv_res = _sanitize_shared_pptx_conversion_payload(
                                    conv_res, raw, max_pages=policy.max_pages, proj=pptx_proj
                                )
                            except Exception as exc:
                                raise PreviewForbiddenError(f'share-pptx-projection-failed:{exc}') from exc
                        self._preview.derived.put_derived_payload(
                            cache_key=derived_cache_key,
                            tenant_id=tenant_id,
                            scope_id=share_scope,
                            generation=share_gen,
                            source_key=src_key,
                            source_version_token=snapshot.version_token,
                            payload=conv_res,
                        )
                        derived_payload = conv_res
                        converter_id = conv_res.get('converter_id')
                        converter_ver = conv_res.get('converter_version')
                        capability_mode = str(conv_res.get('capability_mode') or capability_mode)
                        degraded_reason = conv_res.get('degraded_reason')
                        if isinstance(conv_res.get('page_count'), int):
                            page_count = int(conv_res['page_count'])
                        if isinstance(conv_res.get('sheet_names'), list):
                            sheet_names = tuple(str(s) for s in conv_res['sheet_names'])
                        if isinstance(conv_res.get('outline'), list):
                            outline = list(conv_res['outline'])
                        if isinstance(conv_res.get('media_metadata'), dict):
                            media_meta.update(conv_res['media_metadata'])
                    else:
                        degraded_reason = str(conv_res.get('error') or 'conversion-failed')
                elif needs_conversion and snapshot.stream_handle is not None and fmt in ('pdf', 'video', 'audio') and hasattr(self._preview.worker, 'probe_file'):
                    import tempfile as _tf
                    from pathlib import Path as _Path
                    from veronica.preview_worker_service import RemotePreviewWorkerClient as _RemoteClient
                    derived_cache_key = self._preview.derived.build_cache_key(
                        tenant_id=tenant_id,
                        scope_id=share_scope,
                        session_generation=share_gen,
                        source_kind='share_snapshot',
                        immutable_source_version=snapshot.version_token,
                        content_and_closure_digest=closure_digest or item_sha256,
                        converter_id=f'worker-{fmt}',
                        converter_version=CONVERTER_VERSION,
                        font_locale_profile='C.UTF-8',
                        output_spec=f'pages:{policy.max_pages}',
                        policy_version=policy_ver,
                        auth_projection=f'share:{req.visibility}:dl:{int(effective_download_grant)}',
                    )
                    with self._preview._track_plaintext_work(
                        tenant_id=tenant_id,
                        scope_id=share_scope,
                        generation=share_gen,
                        kind='share_probe',
                    ) as _share_probe_work:
                        with _tf.TemporaryDirectory(prefix='veronica_sh_probe_') as ptmp:
                            _share_probe_work['register_temp_dir'](_Path(ptmp))
                            tmp_src = _Path(ptmp) / f'input.{fmt}'
                            self._preview.derived.stream_verified_to_file(
                                tenant_id=tenant_id, scope_id=share_scope, generation=share_gen,
                                object_id=chunk_object_id, dest_path=tmp_src, max_bytes=policy.max_file_bytes,
                            )
                            try:
                                if isinstance(self._preview.worker, _RemoteClient):
                                    probe_res = self._preview.worker.probe_file(
                                        tenant_id=tenant_id, job_id='psjob_' + uuid4().hex, attempt=1, policy_version=policy_ver,
                                        filename=snapshot.filename, file_path=tmp_src, detected_format=fmt, input_sha256=item_sha256,
                                        scope_id=share_scope, session_generation=share_gen,
                                    )
                                else:
                                    probe_res = self._preview.worker.probe_file(
                                        tenant_id=tenant_id, job_id='psjob_' + uuid4().hex, attempt=1,
                                        filename=snapshot.filename, file_path=tmp_src, detected_format=fmt,
                                    )
                            except Exception as exc:
                                probe_res = {'ok': False, 'error': str(exc)[:120]}
                    if probe_res.get('ok'):
                        if fmt == 'pdf' and int(probe_res.get('page_count') or 0) > 0:
                            page_count = min(int(probe_res['page_count']), int(policy.max_pages), HARD_MAX_PAGES)
                            page_sizes = list(probe_res.get('page_sizes') or [])[:page_count]
                            render_pdf_object_id = chunk_object_id
                            render_pdf_sha256 = item_sha256
                            supports_page_thumbs = True
                            probe_res['render_pdf_object_id'] = chunk_object_id
                            probe_res['render_pdf_sha256'] = item_sha256
                        self._preview.derived.put_derived_payload(
                            cache_key=derived_cache_key, tenant_id=tenant_id, scope_id=share_scope,
                            generation=share_gen, source_key=src_key, source_version_token=snapshot.version_token,
                            payload=probe_res,
                        )
                        derived_payload = probe_res
                        converter_id = probe_res.get('converter_id')
                        converter_ver = probe_res.get('converter_version')
                        capability_mode = str(probe_res.get('capability_mode') or capability_mode)
                        degraded_reason = probe_res.get('degraded_reason')
                        if isinstance(probe_res.get('media_metadata'), dict):
                            media_meta.update(probe_res['media_metadata'])
                    else:
                        degraded_reason = str(probe_res.get('error') or 'probe-failed')

                inline_text: Optional[str] = None
                truncated_rep = snapshot.truncated
                if det.is_text:
                    if item_byte_len <= HARD_MAX_INLINE_BYTES and not snapshot.truncated:
                        if raw or snapshot.stream_handle is None:
                            inline_text = raw.decode('utf-8-sig', errors='replace')
                        elif item_byte_len > 0:
                            full_inline = b''.join(
                                self._preview.derived.read_verified_range(
                                    tenant_id=tenant_id,
                                    scope_id=share_scope,
                                    generation=share_gen,
                                    object_id=chunk_object_id,
                                    start=0,
                                    end=item_byte_len - 1,
                                )
                            )
                            inline_text = full_inline.decode('utf-8-sig', errors='replace')
                        else:
                            inline_text = ''
                    else:
                        if item_byte_len > 0:
                            def _sh_head(s: int, e: int) -> bytes:
                                return b''.join(
                                    self._preview.derived.read_verified_range(
                                        tenant_id=tenant_id, scope_id=share_scope, generation=share_gen,
                                        object_id=chunk_object_id, start=s, end=e,
                                    )
                                )
                            try:
                                inline_text = align_utf8_window_slice(
                                    _sh_head, item_byte_len, offset=0, limit=min(HARD_MAX_INLINE_BYTES, 256 * 1024), mode='head'
                                )['text']
                            except ValueError:
                                inline_text = ''
                        else:
                            inline_text = ''
                        truncated_rep = True
                        if fmt in ('html', 'svg'):
                            isolation_tier = 'trusted_ui'
                            item_interactive = False

                if fmt in ('csv', 'tsv') and not sheet_names:
                    sheet_names = ('Sheet1',)

                allow_fallback_to_pages = _share_allows_fallback_to_pages(policy, fmt)
                # P1-13: Oversized streamed Office files that could not be converted/rendered MUST honestly report render=False
                item_can_render = True
                if fmt in OFFICE_FORMATS and derived_payload is None and inline_text is None:
                    item_can_render = False
                    if not degraded_reason:
                        degraded_reason = 'oversized-office-render-unavailable'
                item_can_present = bool(
                    item_can_render
                    and fmt in ('pptx', 'odp')
                    and policy.office_engine.allow_office_present
                    and allow_fallback_to_pages
                    and not truncated_rep
                    and scan_outcome != 'failed'
                )
                item_can_download = bool(
                    effective_download_grant and fmt_rule.allow_download and not snapshot.truncated and scan_outcome != 'failed'
                )
                allowed_actions = AllowedActions(
                    read=True,
                    probe=True,
                    convert=False,
                    render=item_can_render,
                    edit_in_place=False,
                    save_as_new_revision=False,
                    save_as_copy=False,
                    download=item_can_download,
                    interactive_html=item_interactive,
                    present=item_can_present,
                )
                # P1-06: Scope-bind version_token so descriptors never leak origin revision IDs or raw digests
                share_version_token = (
                    'sv1:'
                    + self._preview.keys.derive_scope_hmac(
                        tenant_id, share_scope, share_gen, f'ver|{item_id}|{snapshot.version_token}'
                    )[:32]
                )
                edit_cap = EditCapability(
                    edit_mode='none',
                    save_modes=(),
                    max_edit_bytes=0,
                    requires_cas=True,
                    version_token=share_version_token,
                    readonly_reason='shared-snapshot-readonly',
                )
                rep = Representation(
                    representation_id=rep_id,
                    role='derived' if derived_payload is not None else 'source',
                    format=fmt,
                    mime_type=det.mime_type,
                    transport_kind=transport_kind,
                    isolation_tier=isolation_tier,
                    byte_length=item_byte_len,
                    version_token=share_version_token,
                    etag=opaque_etag,
                    content_digest=scoped_digest,
                    truncated=truncated_rep,
                    size_limit_bytes=policy.max_file_bytes,
                    page_count=page_count,
                    sheet_names=sheet_names,
                    media_metadata=media_meta,
                    closure_digest=closure_digest or None,
                    converter_id=converter_id,
                    converter_version=converter_ver,
                    degraded_reason=degraded_reason,
                )

                # URLs are templated with `{share_token}` and dynamically materialized with caller's token at read time
                share_source = PreviewSource(kind='share_snapshot', share_id=share_id, item_id=item_id)
                desc_doc: Dict[str, Any] = {
                    'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
                    'descriptor_id': descriptor_id,
                    'filename': snapshot.filename,
                    'source': share_source.to_dict(),
                    'representation': rep.to_dict(),
                    'allowed_actions': allowed_actions.to_dict(),
                    'edit_capability': edit_cap.to_dict(),
                    'inline_text': inline_text,
                    'outline': outline,
                    'supports_page_text_layer': bool(
                        isinstance(derived_payload, Mapping) and bool(derived_payload.get('text_pages'))
                    ),
                    'content_url': f'/api/share/{{token}}/items/{item_id}/content',
                    'download_url': f'/api/share/{{token}}/items/{item_id}/content?download=1',
                    'pages_url_template': (
                        f'/api/share/{{token}}/items/{item_id}/pages/{{page}}'
                        if (allow_fallback_to_pages and (page_count or fmt in ('pdf', 'docx', 'pptx', 'odt', 'odp')))
                        else None
                    ),
                    'sheets_url_template': (
                        f'/api/share/{{token}}/items/{item_id}/sheets/{{sheet}}'
                        if (allow_fallback_to_pages and (sheet_names or fmt in ('xlsx', 'ods', 'csv', 'tsv')))
                        else None
                    ),
                    'poster_url': (
                        f'/api/share/{{token}}/items/{item_id}/poster'
                        if (derived_payload and derived_payload.get('poster_png_base64'))
                        else None
                    ),
                    'presentation_scene_url': (
                        f'/api/share/{{token}}/items/{item_id}/presentation-scene'
                        if (
                            fmt == 'pptx'
                            and allowed_actions.render
                            and allowed_actions.present
                            and allow_fallback_to_pages
                            and not truncated_rep
                        )
                        else None
                    ),
                    'allow_fallback_to_pages': allow_fallback_to_pages,
                    'text_window_url': (
                        f'/api/share/{{token}}/items/{item_id}/text-window'
                        if (det.is_text and (scan_outcome == 'passed' or fmt in ('html', 'svg')))
                        else None
                    ),
                    'search_url': (
                        f'/api/share/{{token}}/items/{item_id}/search'
                        if (det.is_text and (scan_outcome == 'passed' or fmt in ('html', 'svg')))
                        else None
                    ),
                    'storage_backing': 'chunked_store',
                    'render_mode': 'windowed' if ((det.is_text and truncated_rep) or supports_page_thumbs) else ('stream_only' if fmt in ('video', 'audio') else ('inline' if det.is_text else 'minimal')),
                    'digest_kind': 'scoped_content_digest',
                    'supports_page_thumbnails': supports_page_thumbs,
                    'page_sizes': page_sizes if page_sizes else None,
                    'job': None,
                    'policy_version': policy_ver,
                    'session_generation': share_gen,
                    'capability_mode': capability_mode,
                    'degraded_reason': rep.degraded_reason,
                    '_scan_outcome': scan_outcome,
                    '_raw_sha256': item_sha256,
                    '_pptx_visible_projection_v1': (fmt == 'pptx'),
                    '_render_pdf_object_id': render_pdf_object_id,
                    '_render_pdf_sha256': render_pdf_sha256,
                    '_pdf_window_size': policy.pdf_render_window_size,
                }
                desc_aad = f'descriptor|{tenant_id}|{share_scope}|{share_scope}|{share_gen}|{descriptor_id}'.encode('utf-8')
                desc_sealed = self._preview.keys.seal(
                    tenant_id,
                    share_scope,
                    share_gen,
                    aad=desc_aad,
                    plaintext=json.dumps(desc_doc, sort_keys=True, separators=(',', ':')).encode('utf-8'),
                )
                created_descriptors.append(
                    (descriptor_id, desc_doc, desc_sealed, src_key, chunk_object_id, opaque_etag, derived_cache_key)
                )
                created_items.append({
                    'item_id': item_id,
                    'sort_order': sort_idx,
                    'source_kind': src.kind,
                    'source_revision_id': src.revision_id if src.kind == 'delivery_revision' else None,
                    'descriptor_id': descriptor_id,
                    'filename': snapshot.filename,
                    'format': fmt,
                    'byte_length': item_byte_len,
                    'allow_download': item_can_download,
                })

            # Optional sanitized read-only transcript sealed under `share:<share_id>` key
            transcript_sealed: Optional[bytes] = None
            if req.include_sanitized_transcript and self._transcript_resolver is not None:
                raw_msgs = self._transcript_resolver(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    session_id=req.session_id,
                )
                sanitized = sanitize_task_transcript(
                    raw_msgs,
                    redact_tokens=(tenant_id, principal_id, req.session_id),
                )
                t_aad = f'share-transcript|{tenant_id}|{share_id}|{share_gen}'.encode('utf-8')
                transcript_sealed = self._preview.keys.seal(
                    tenant_id,
                    share_scope,
                    share_gen,
                    aad=t_aad,
                    plaintext=json.dumps(sanitized, sort_keys=True, separators=(',', ':')).encode('utf-8'),
                )

            with self._lock:
                self._db.execute('BEGIN IMMEDIATE')
                try:
                    acquire_preview_advisory_locks(
                        self._db,
                        [('scope', (tenant_id, share_scope)), ('share', (tenant_id, share_id))],
                        is_pg=self._is_pg,
                    )
                    # Atomically activate the reserved `creating` row; if concurrent session erasure
                    # already transitioned it to `cascaded_revoked`, abort activation cleanly.
                    cur_act = self._db.execute(
                        """
                        UPDATE preview_share_grants
                        SET state = 'active',
                            include_sanitized_transcript = ?,
                            transcript_sealed = ?
                        WHERE tenant_id = ? AND share_id = ? AND state = 'creating'
                        """,
                        (int(transcript_sealed is not None), transcript_sealed, tenant_id, share_id),
                    )
                    if cur_act.rowcount != 1:
                        self._db.rollback()
                        raise PreviewForbiddenError('share-origin-session-erased')

                    for d_id, d_doc, d_sealed, s_key, c_obj_id, o_etag, d_ck in created_descriptors:
                        self._db.execute(
                            """
                            INSERT INTO preview_descriptors (
                                descriptor_id, tenant_id, principal_id, scope_id, session_generation,
                                source_key, source_version_token, chunk_object_id, opaque_etag,
                                descriptor_sealed, derived_cache_key, app_id, policy_version,
                                policy_fingerprint, connection_version, invalidated, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?)
                            """,
                            (
                                d_id,
                                tenant_id,
                                share_scope,
                                share_scope,
                                share_gen,
                                s_key,
                                str(d_doc['representation']['version_token']),
                                c_obj_id,
                                o_etag,
                                d_sealed,
                                d_ck,
                                effective_app_id,
                                policy_ver,
                                policy_fp,
                                now,
                            ),
                        )
                    for item in created_items:
                        self._db.execute(
                            """
                            INSERT INTO preview_share_items (
                                share_id, item_id, sort_order, source_kind, source_revision_id,
                                descriptor_id, filename, format, byte_length, allow_download
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                share_id,
                                item['item_id'],
                                item['sort_order'],
                                item['source_kind'],
                                item['source_revision_id'],
                                item['descriptor_id'],
                                item['filename'],
                                item['format'],
                                item['byte_length'],
                                int(item['allow_download']),
                            ),
                        )
                    self._db.commit()
                except BaseException:
                    if self._db.in_transaction:
                        self._db.rollback()
                    raise
        except BaseException:
            # Mark reserved row revoked and destroy any partial share key & blobs on creation failure
            try:
                with self._lock:
                    with self._db:
                        acquire_preview_advisory_locks(
                            self._db,
                            [('share', (tenant_id, share_id))],
                            is_pg=self._is_pg,
                        )
                        self._db.execute(
                            """
                            UPDATE preview_share_grants
                            SET state = 'cascaded_revoked', revoked_by = 'system:create-rollback',
                                revoked_at = ?, revoked_reason = 'share-create-rollback', transcript_sealed = NULL
                            WHERE tenant_id = ? AND share_id = ? AND state = 'creating'
                            """,
                            (time.time(), tenant_id, share_id),
                        )
            except Exception:
                pass
            try:
                self._preview.keys.erase_scope(tenant_id, share_scope, reason='share-create-rollback')
            except Exception:
                pass
            raise

        # P1-04: Two-phase erasure fence (outside DB tx to preserve lock ordering).
        # If origin session was erased concurrently while create_share was snapshotting,
        # immediately revoke the newly committed grant and destroy its share key.
        if self._preview.keys.is_erased(tenant_id, origin_scope):
            self.revoke_share(
                tenant_id=tenant_id,
                share_id=share_id,
                actor_principal_id='system:cascade-erasure',
                is_admin=True,
                reason='concurrent-origin-session-erasure',
                cascaded=True,
            )
            raise PreviewForbiddenError('share-origin-session-erased')

        self._preview.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action='preview.share.created',
            source_kind='session',
            source_ref=req.session_id,
            target_ref=share_id,
            auth_decision='allowed',
            outcome='ok',
            detail={
                'visibility': req.visibility,
                'item_count': len(created_items),
                'has_passcode': passcode_hash is not None,
                'allow_download': effective_download_grant,
                'expires_at': expires_at,
            },
        )
        summary = self.get_share_summary(tenant_id=tenant_id, share_id=share_id, principal_id=principal_id, is_admin=True)
        # Return plaintext share token ONLY ONCE upon creation
        summary['share_token'] = share_token
        summary['share_url'] = f'/share/{share_token}'
        return summary

    def _row_to_summary(self, row: Mapping[str, Any], item_count: int) -> Dict[str, Any]:
        state = str(row['state'])
        if state == 'active' and time.time() >= float(row['expires_at']):
            state = 'expired'
        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'share_id': str(row['share_id']),
            'session_id': str(row['session_id']),
            'title': str(row['title']),
            'description': str(row['description']),
            'visibility': str(row['visibility']),
            'state': state,
            'has_passcode': bool(row['passcode_hash']),
            'allow_download': bool(row['allow_download']),
            'allow_interactive_html': bool(row['allow_interactive_html']),
            'include_sanitized_transcript': bool(row['include_sanitized_transcript']),
            'max_views': int(row['max_views']) if row['max_views'] is not None else None,
            'view_count': int(row['view_count']),
            'item_count': int(item_count),
            'created_by': str(row['created_by']),
            'created_at': float(row['created_at']),
            'expires_at': float(row['expires_at']),
            'revoked_at': float(row['revoked_at']) if row['revoked_at'] is not None else None,
            'revoked_reason': str(row['revoked_reason'] or ''),
        }

    def list_shares(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        session_id: Optional[str] = None,
        is_admin: bool = False,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 200))
        with self._lock:
            if session_id and is_admin:
                rows = self._db.execute(
                    "SELECT * FROM preview_share_grants WHERE tenant_id = ? AND session_id = ? AND state != 'creating' ORDER BY created_at DESC LIMIT ?",
                    (tenant_id, session_id, safe_limit),
                ).fetchall()
            elif session_id:
                rows = self._db.execute(
                    "SELECT * FROM preview_share_grants WHERE tenant_id = ? AND session_id = ? AND created_by = ? AND state != 'creating' ORDER BY created_at DESC LIMIT ?",
                    (tenant_id, session_id, principal_id, safe_limit),
                ).fetchall()
            elif is_admin:
                rows = self._db.execute(
                    "SELECT * FROM preview_share_grants WHERE tenant_id = ? AND state != 'creating' ORDER BY created_at DESC LIMIT ?",
                    (tenant_id, safe_limit),
                ).fetchall()
            else:
                rows = self._db.execute(
                    "SELECT * FROM preview_share_grants WHERE tenant_id = ? AND created_by = ? AND state != 'creating' ORDER BY created_at DESC LIMIT ?",
                    (tenant_id, principal_id, safe_limit),
                ).fetchall()
            out: List[Dict[str, Any]] = []
            for r in rows:
                cnt = int(
                    self._db.execute(
                        'SELECT COUNT(*) FROM preview_share_items WHERE share_id = ?',
                        (r['share_id'],),
                    ).fetchone()[0]
                )
                out.append(self._row_to_summary(r, cnt))
            return out

    def get_share_summary(
        self,
        *,
        tenant_id: str,
        share_id: str,
        principal_id: str,
        is_admin: bool = False,
    ) -> Dict[str, Any]:
        with self._lock:
            row = self._db.execute(
                'SELECT * FROM preview_share_grants WHERE tenant_id = ? AND share_id = ?',
                (tenant_id, share_id),
            ).fetchone()
            if row is None:
                raise PreviewNotFoundError('share-not-found')
            if not is_admin and str(row['created_by']) != principal_id:
                raise PreviewForbiddenError('share-owner-or-admin-required')
            cnt = int(
                self._db.execute(
                    'SELECT COUNT(*) FROM preview_share_items WHERE share_id = ?',
                    (share_id,),
                ).fetchone()[0]
            )
            return self._row_to_summary(row, cnt)

    def revoke_share(
        self,
        *,
        tenant_id: str,
        share_id: str,
        actor_principal_id: str,
        is_admin: bool = False,
        reason: str = 'revoked-by-owner',
        cascaded: bool = False,
    ) -> Dict[str, Any]:
        """Immediately revoke a share grant, terminate active Range leases, and destroy share generation keys."""
        now = time.time()
        clean_reason = str(reason or 'revoked').strip()[:200]
        target_state = 'cascaded_revoked' if cascaded else 'revoked'
        with self._lock:
            row = self._db.execute(
                'SELECT * FROM preview_share_grants WHERE tenant_id = ? AND share_id = ?',
                (tenant_id, share_id),
            ).fetchone()
            if row is None:
                raise PreviewNotFoundError('share-not-found')
            if not cascaded and not is_admin and str(row['created_by']) != actor_principal_id:
                raise PreviewForbiddenError('share-owner-or-admin-required')
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, f'share:{share_id}')), ('share', (tenant_id, share_id))],
                    is_pg=self._is_pg,
                )
                # P1-12: Scrub plaintext metadata (title, description, invitees, passcode hashes, filenames)
                # and purge all identifiable access logs & leases immediately on revocation.
                self._db.execute(
                    """
                    UPDATE preview_share_grants
                    SET state = ?,
                        title = '',
                        description = '',
                        allowed_principals_json = '[]',
                        passcode_hash = NULL,
                        passcode_salt = NULL,
                        passcode_failures = 0,
                        passcode_locked_until = 0,
                        revoked_by = ?,
                        revoked_at = ?,
                        revoked_reason = ?,
                        transcript_sealed = NULL
                    WHERE tenant_id = ? AND share_id = ?
                    """,
                    (target_state, actor_principal_id, now, clean_reason, tenant_id, share_id),
                )
                self._db.execute(
                    "UPDATE preview_share_items SET filename = '' WHERE share_id = ?",
                    (share_id,),
                )
                self._db.execute('DELETE FROM preview_share_view_leases WHERE share_id = ?', (share_id,))
                # BP03R2 (P0-04): Purge all identifiable access log rows immediately upon revocation
                self._db.execute(
                    'DELETE FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ?',
                    (tenant_id, share_id),
                )
        with self._visitor_passcode_lock:
            for k in [k for k in self._visitor_passcode_state if k[0] == share_id]:
                self._visitor_passcode_state.pop(k, None)
        share_scope = f'share:{share_id}'
        with self._preview._lock:
            for lease in self._preview._active_leases.values():
                if lease['tenant_id'] == tenant_id and lease['scope_id'] == share_scope:
                    lease['revoked'] = True
            with self._preview._db:
                self._preview._db.execute(
                    'UPDATE preview_range_leases SET revoked = 1 WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, share_scope),
                )
                self._preview._db.execute(
                    'UPDATE preview_descriptors SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ?',
                    (tenant_id, share_scope),
                )
        erasure_status = self._preview.keys.erase_scope(tenant_id, share_scope, reason=clean_reason)
        self._preview.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='preview.share.revoked',
            source_kind='share',
            source_ref=share_id,
            auth_decision='allowed',
            outcome=erasure_status.get('state', 'access_blocked'),
            detail={'cascaded': cascaded, 'reason': clean_reason},
        )
        res = self.get_share_summary(tenant_id=tenant_id, share_id=share_id, principal_id=actor_principal_id, is_admin=True)
        res['erasure_state'] = erasure_status.get('state')
        res['verified_erased'] = bool(erasure_status.get('verified_erased', False))
        return res

    def cascade_revoke_for_session(
        self,
        *,
        tenant_id: str,
        session_id: str,
        reason: str = 'origin-session-erased',
    ) -> int:
        """Cascade-revoke and key-destroy EVERY share (including expired/revoked) bound to an erased session."""
        with self._lock:
            # P1-03: Include ALL states (active, expired, revoked) so no independent share key ever survives erasure
            rows = self._db.execute(
                'SELECT share_id FROM preview_share_grants WHERE tenant_id = ? AND session_id = ?',
                (tenant_id, session_id),
            ).fetchall()
        count = 0
        errors: List[str] = []
        for r in rows:
            sid = str(r['share_id'])
            try:
                revoked = self.revoke_share(
                    tenant_id=tenant_id,
                    share_id=sid,
                    actor_principal_id='system:cascade-erasure',
                    is_admin=True,
                    reason=reason,
                    cascaded=True,
                )
                # P1-03: Propagate child share cleanup_pending up to parent session erasure obligation
                if not revoked.get('verified_erased', False):
                    errors.append(f'{sid}:child_{revoked.get("erasure_state") or "cleanup_pending"}')
                else:
                    count += 1
            except Exception as exc:
                errors.append(f'{sid}:{type(exc).__name__}')
        if errors:
            raise RuntimeError(f'share-cascade-erasure-incomplete:{",".join(errors[:5])}')
        return count

    # ── Share Access Audit Logging, Erased Counters & Anomaly Detection ──────

    def _increment_erased_counter(
        self,
        *,
        tenant_id: str,
        share_id: str,
        revoked: bool = False,
        expired: bool = False,
    ) -> None:
        """Record ONLY non-identifiable aggregate hit counts for revoked/erased/expired shares (P0-04)."""
        rev_inc = 1 if revoked else 0
        exp_inc = 1 if expired else 0
        if rev_inc == 0 and exp_inc == 0:
            return
        now = time.time()
        with self._lock:
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('share', (tenant_id, share_id))],
                    is_pg=self._is_pg,
                )
                self._db.execute(
                    """
                    INSERT INTO preview_share_erased_counters (
                        tenant_id, share_id, revoked_hit_count, expired_hit_count, last_hit_at
                    ) VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT (tenant_id, share_id) DO UPDATE SET
                        revoked_hit_count = preview_share_erased_counters.revoked_hit_count + excluded.revoked_hit_count,
                        expired_hit_count = preview_share_erased_counters.expired_hit_count + excluded.expired_hit_count,
                        last_hit_at = excluded.last_hit_at
                    """,
                    (tenant_id, share_id, rev_inc, exp_inc, now),
                )

    def _record_share_access_event(
        self,
        *,
        tenant_id: str,
        share_id: str,
        event_kind: str,
        outcome: str,
        reason_code: str,
        viewer_principal_id: Optional[str] = None,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
        item_id: Optional[str] = None,
        bytes_sent: int = 0,
        skip_if_revoked: bool = False,
    ) -> List[str]:
        """Insert a privacy-preserving access log row and evaluate deterministic window anomalies atomically.

        BP03R2 invariant (P0-04): If the share is revoked/erased, NEVER insert identifiable visitor
        fields into `preview_share_access_logs` — ONLY increment `preview_share_erased_counters`
        (or skip cleanly for late post-stream accounting callbacks).
        """
        share_scope = f'share:{share_id}'
        if self._preview.keys.is_erased(tenant_id, share_scope):
            if not skip_if_revoked:
                self._increment_erased_counter(tenant_id=tenant_id, share_id=share_id, revoked=True)
            return []

        now = time.time()
        ip_hash = self._hash_client_ip(tenant_id, share_id, client_ip)
        ua_short = _sanitize_user_agent(user_agent)
        clean_viewer = str(viewer_principal_id).strip()[:128] if viewer_principal_id else None
        clean_item = str(item_id).strip()[:64] if item_id else None
        clean_reason = str(reason_code or 'ok').strip()[:120]
        safe_bytes = max(0, int(bytes_sent))
        gen = self._preview.keys.current_generation(tenant_id, share_scope)
        log_id = 'salog_' + uuid4().hex

        flags: List[str] = []
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, share_scope)), ('share', (tenant_id, share_id))],
                    is_pg=self._is_pg,
                )
                grow = self._db.execute(
                    'SELECT state, session_id FROM preview_share_grants WHERE tenant_id = ? AND share_id = ?',
                    (tenant_id, share_id),
                ).fetchone()
                origin_session_erased = bool(
                    grow is not None
                    and grow['session_id']
                    and self._preview.keys.is_erased(tenant_id, f"session:{grow['session_id']}")
                )
                if (
                    grow is None
                    or str(grow['state']) in ('revoked', 'cascaded_revoked')
                    or self._preview.keys.is_erased(tenant_id, share_scope, gen)
                    or origin_session_erased
                ):
                    # P0-04 #2 / P1-12: Check BOTH share-scope and origin-session erasure; revoked/erased shares
                    # MUST NEVER collect identifiable visitor details (including late post-stream callbacks)!
                    if not skip_if_revoked:
                        self._db.execute(
                            """
                            INSERT INTO preview_share_erased_counters (
                                tenant_id, share_id, revoked_hit_count, expired_hit_count, last_hit_at
                            ) VALUES (?, ?, 1, 0, ?)
                            ON CONFLICT (tenant_id, share_id) DO UPDATE SET
                                revoked_hit_count = preview_share_erased_counters.revoked_hit_count + 1,
                                last_hit_at = excluded.last_hit_at
                            """,
                            (tenant_id, share_id, now),
                        )
                    self._db.commit()
                    return []

                # Deterministic cross-replica window anomaly evaluation inside the same transaction
                burst_cnt = int(
                    self._db.execute(
                        'SELECT COUNT(*) FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ? AND created_at >= ?',
                        (tenant_id, share_id, now - _ANOMALY_BURST_WINDOW_SEC),
                    ).fetchone()[0]
                )
                if burst_cnt + 1 > _ANOMALY_BURST_THRESHOLD:
                    flags.append('burst_access')

                ip_rows = self._db.execute(
                    'SELECT DISTINCT client_ip_hash FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ? AND created_at >= ?',
                    (tenant_id, share_id, now - _ANOMALY_MULTI_CLIENT_WINDOW_SEC),
                ).fetchall()
                distinct_ips = {str(r[0]) for r in ip_rows}
                distinct_ips.add(ip_hash)
                if len(distinct_ips) > _ANOMALY_MULTI_CLIENT_THRESHOLD:
                    flags.append('multi_client_spread')

                denied_cnt = int(
                    self._db.execute(
                        "SELECT COUNT(*) FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ? AND event_kind IN ('denied', 'rate_limited') AND created_at >= ?",
                        (tenant_id, share_id, now - _ANOMALY_DENIED_WINDOW_SEC),
                    ).fetchone()[0]
                )
                if denied_cnt + (1 if event_kind in ('denied', 'rate_limited') else 0) > _ANOMALY_DENIED_THRESHOLD:
                    flags.append('denied_spike')

                dl_cnt = int(
                    self._db.execute(
                        "SELECT COUNT(*) FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ? AND event_kind = 'download_item' AND created_at >= ?",
                        (tenant_id, share_id, now - _ANOMALY_BULK_DOWNLOAD_WINDOW_SEC),
                    ).fetchone()[0]
                )
                if dl_cnt + (1 if event_kind == 'download_item' else 0) > _ANOMALY_BULK_DOWNLOAD_THRESHOLD:
                    flags.append('bulk_download')

                flags.sort()
                self._db.execute(
                    """
                    INSERT INTO preview_share_access_logs (
                        log_id, tenant_id, share_id, share_scope_id, generation,
                        event_kind, outcome, reason_code, viewer_principal_id,
                        client_ip_hash, user_agent_short, item_id, bytes_sent,
                        anomaly_flags_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        log_id,
                        tenant_id,
                        share_id,
                        share_scope,
                        int(gen),
                        event_kind,
                        outcome,
                        clean_reason,
                        clean_viewer,
                        ip_hash,
                        ua_short,
                        clean_item,
                        safe_bytes,
                        json.dumps(flags, separators=(',', ':')),
                        now,
                    ),
                )
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise
        return flags

    def get_share_access_logs(
        self,
        *,
        tenant_id: str,
        share_id: str,
        principal_id: str,
        is_admin: bool = False,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """Return per-share access audit log entries, anomaly flags & erased hit counters (owner or admin)."""
        safe_limit = max(1, min(int(limit), 200))
        safe_offset = max(0, int(offset))
        with self._lock:
            grow = self._db.execute(
                'SELECT * FROM preview_share_grants WHERE tenant_id = ? AND share_id = ?',
                (tenant_id, share_id),
            ).fetchone()
            if grow is None:
                raise PreviewNotFoundError('share-not-found')
            if not is_admin and str(grow['created_by']) != principal_id:
                raise PreviewForbiddenError('share-owner-or-admin-required')

            total_logs = int(
                self._db.execute(
                    'SELECT COUNT(*) FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ?',
                    (tenant_id, share_id),
                ).fetchone()[0]
            )
            rows = self._db.execute(
                """
                SELECT * FROM preview_share_access_logs
                WHERE tenant_id = ? AND share_id = ?
                ORDER BY created_at DESC, log_id DESC
                LIMIT ? OFFSET ?
                """,
                (tenant_id, share_id, safe_limit, safe_offset),
            ).fetchall()

            agg_rows = self._db.execute(
                """
                SELECT event_kind, COUNT(*) AS cnt, COALESCE(SUM(bytes_sent), 0) AS total_bytes
                FROM preview_share_access_logs
                WHERE tenant_id = ? AND share_id = ?
                GROUP BY event_kind
                """,
                (tenant_id, share_id),
            ).fetchall()
            distinct_clients = int(
                self._db.execute(
                    'SELECT COUNT(DISTINCT client_ip_hash) FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ?',
                    (tenant_id, share_id),
                ).fetchone()[0]
            )
            anom_rows = self._db.execute(
                """
                SELECT anomaly_flags_json FROM preview_share_access_logs
                WHERE tenant_id = ? AND share_id = ? AND anomaly_flags_json != '[]'
                ORDER BY created_at DESC LIMIT 200
                """,
                (tenant_id, share_id),
            ).fetchall()
            erased_row = self._db.execute(
                'SELECT revoked_hit_count, expired_hit_count, last_hit_at FROM preview_share_erased_counters WHERE tenant_id = ? AND share_id = ?',
                (tenant_id, share_id),
            ).fetchone()

        counts_by_kind: Dict[str, int] = {}
        bytes_total = 0
        for ar in agg_rows:
            counts_by_kind[str(ar['event_kind'])] = int(ar['cnt'])
            bytes_total += int(ar['total_bytes'] or 0)

        active_anomalies: List[str] = sorted({
            str(f)
            for ar in anom_rows
            for f in (json.loads(str(ar['anomaly_flags_json'] or '[]')) if ar['anomaly_flags_json'] else [])
        })

        items: List[Dict[str, Any]] = []
        for r in rows:
            try:
                aflags = json.loads(str(r['anomaly_flags_json'] or '[]'))
                if not isinstance(aflags, list):
                    aflags = []
            except Exception:
                aflags = []
            items.append({
                'log_id': str(r['log_id']),
                'share_id': str(r['share_id']),
                'event_kind': str(r['event_kind']),
                'outcome': str(r['outcome']),
                'reason_code': str(r['reason_code']),
                'viewer_principal_id': str(r['viewer_principal_id']) if r['viewer_principal_id'] is not None else None,
                'client_ip_hash': str(r['client_ip_hash']),
                'user_agent_short': str(r['user_agent_short']),
                'item_id': str(r['item_id']) if r['item_id'] is not None else None,
                'bytes_sent': int(r['bytes_sent'] or 0),
                'anomaly_flags': [str(f) for f in aflags],
                'created_at': float(r['created_at']),
            })

        state = str(grow['state'])
        if state == 'active' and time.time() >= float(grow['expires_at']):
            state = 'expired'

        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'share_id': share_id,
            'title': str(grow['title']),
            'state': state,
            'total_logs': total_logs,
            'limit': safe_limit,
            'offset': safe_offset,
            'summary': {
                'view_manifest_count': counts_by_kind.get('view_manifest', 0),
                'view_item_count': counts_by_kind.get('view_item', 0),
                'download_item_count': counts_by_kind.get('download_item', 0),
                'denied_count': counts_by_kind.get('denied', 0),
                'rate_limited_count': counts_by_kind.get('rate_limited', 0),
                'expired_hit_count': int(erased_row['expired_hit_count']) if erased_row is not None else 0,
                'revoked_hit_count': int(erased_row['revoked_hit_count']) if erased_row is not None else 0,
                'last_erased_hit_at': float(erased_row['last_hit_at']) if erased_row is not None else None,
                'distinct_clients': distinct_clients,
                'bytes_sent_total': bytes_total,
                'active_anomalies': active_anomalies,
            },
            'items': items,
        }

    def get_tenant_share_audit_summary(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        is_admin: bool = False,
        window_seconds: int = 86400,
    ) -> Dict[str, Any]:
        """Tenant-wide share access & anomaly audit summary (strictly admin-only; fail closed)."""
        if not is_admin:
            raise PreviewForbiddenError('share-audit-admin-required')
        safe_window = max(60, min(int(window_seconds), 30 * 86400))
        now = time.time()
        since = now - float(safe_window)

        with self._lock:
            grant_rows = self._db.execute(
                "SELECT share_id, title, state, expires_at FROM preview_share_grants WHERE tenant_id = ? AND state != 'creating'",
                (tenant_id,),
            ).fetchall()
            event_rows = self._db.execute(
                """
                SELECT event_kind, COUNT(*) AS cnt, COALESCE(SUM(bytes_sent), 0) AS total_bytes
                FROM preview_share_access_logs
                WHERE tenant_id = ? AND created_at >= ?
                GROUP BY event_kind
                """,
                (tenant_id, since),
            ).fetchall()
            anom_rows = self._db.execute(
                """
                SELECT share_id, anomaly_flags_json, created_at
                FROM preview_share_access_logs
                WHERE tenant_id = ? AND created_at >= ? AND anomaly_flags_json != '[]'
                ORDER BY created_at DESC LIMIT 500
                """,
                (tenant_id, since),
            ).fetchall()
            erased_agg = self._db.execute(
                """
                SELECT COALESCE(SUM(revoked_hit_count), 0) AS rev_hits,
                       COALESCE(SUM(expired_hit_count), 0) AS exp_hits
                FROM preview_share_erased_counters
                WHERE tenant_id = ?
                """,
                (tenant_id,),
            ).fetchone()

        active_shares = 0
        revoked_shares = 0
        expired_shares = 0
        title_by_id: Dict[str, str] = {}
        for gr in grant_rows:
            sid = str(gr['share_id'])
            title_by_id[sid] = str(gr['title'])
            st = str(gr['state'])
            if st == 'active' and now >= float(gr['expires_at']):
                expired_shares += 1
            elif st == 'active':
                active_shares += 1
            elif st == 'expired':
                expired_shares += 1
            else:
                revoked_shares += 1

        events_by_kind: Dict[str, int] = {}
        total_events = 0
        bytes_sent_total = 0
        for er in event_rows:
            k = str(er['event_kind'])
            c = int(er['cnt'])
            events_by_kind[k] = c
            total_events += c
            bytes_sent_total += int(er['total_bytes'] or 0)

        anomaly_counts: Dict[str, int] = {}
        share_anomalies: Dict[str, Dict[str, Any]] = {}
        for ar in anom_rows:
            sid = str(ar['share_id'])
            ts = float(ar['created_at'])
            try:
                fl = json.loads(str(ar['anomaly_flags_json'] or '[]'))
            except Exception:
                fl = []
            if not isinstance(fl, list) or not fl:
                continue
            entry = share_anomalies.setdefault(
                sid, {'share_id': sid, 'title': title_by_id.get(sid, ''), 'flags': set(), 'last_at': ts, 'events': 0}
            )
            entry['events'] += 1
            if ts > entry['last_at']:
                entry['last_at'] = ts
            for f in fl:
                fs = str(f)
                anomaly_counts[fs] = anomaly_counts.get(fs, 0) + 1
                entry['flags'].add(fs)

        anomalous_shares = [
            {
                'share_id': v['share_id'],
                'title': v['title'],
                'anomaly_flags': sorted(v['flags']),
                'anomalous_events': v['events'],
                'last_anomaly_at': v['last_at'],
            }
            for v in sorted(share_anomalies.values(), key=lambda x: x['last_at'], reverse=True)[:50]
        ]

        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'tenant_id': tenant_id,
            'window_seconds': safe_window,
            'shares': {
                'total': len(grant_rows),
                'active': active_shares,
                'expired': expired_shares,
                'revoked': revoked_shares,
            },
            'events': {
                'total': total_events,
                'by_kind': events_by_kind,
                'bytes_sent_total': bytes_sent_total,
            },
            'erased_counters': {
                'revoked_hit_count': int(erased_agg['rev_hits'] or 0) if erased_agg is not None else 0,
                'expired_hit_count': int(erased_agg['exp_hits'] or 0) if erased_agg is not None else 0,
            },
            'anomalies': {
                'counts_by_flag': anomaly_counts,
                'anomalous_share_count': len(share_anomalies),
                'anomalous_shares': anomalous_shares,
            },
        }

    # ── Visitor Plane: Isolated Read-Only Access, Unlock & Range Streaming ───

    @staticmethod
    def _visitor_key(
        visitor_tenant_id: Optional[str],
        visitor_principal_id: Optional[str],
        visitor_session_id: Optional[str],
    ) -> str:
        if visitor_tenant_id and visitor_principal_id:
            return f'auth:{visitor_tenant_id}:{visitor_principal_id}:{visitor_session_id or ""}'
        return f'anon:{visitor_session_id or "default"}'

    def _resolve_active_grant(
        self,
        *,
        token: str,
        visitor_tenant_id: Optional[str],
        visitor_principal_id: Optional[str],
        visitor_session_id: Optional[str] = None,
        require_counted_view: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
        record_denial: bool = True,
    ) -> Tuple[Any, Any]:
        """Validate token, live expiry, tenant lifecycle, policy, visibility, max_views, and delivery liveness."""
        try:
            clean_token = validate_share_token(token)
        except PreviewContractError as exc:
            raise PreviewNotFoundError('share-not-found') from exc
        token_digest = _hash_token(clean_token)
        with self._lock:
            row = self._db.execute(
                'SELECT * FROM preview_share_grants WHERE token_sha256 = ?',
                (token_digest,),
            ).fetchone()
        if row is None:
            raise PreviewNotFoundError('share-not-found')

        tenant_id = str(row['tenant_id'])
        share_id = str(row['share_id'])
        share_scope = f'share:{share_id}'
        origin_scope = f"session:{row['session_id']}" if row['session_id'] else ''
        either_erased = self._preview.keys.is_erased(tenant_id, share_scope) or (
            bool(origin_scope) and self._preview.keys.is_erased(tenant_id, origin_scope)
        )
        state = str(row['state'])
        if state != 'active':
            if state in ('revoked', 'cascaded_revoked') or either_erased:
                self._increment_erased_counter(tenant_id=tenant_id, share_id=share_id, revoked=True)
            elif state == 'expired':
                self._increment_erased_counter(tenant_id=tenant_id, share_id=share_id, expired=True)
                if record_denial:
                    self._record_share_access_event(
                        tenant_id=tenant_id,
                        share_id=share_id,
                        event_kind='expired_hit',
                        outcome='expired',
                        reason_code='share-expired',
                        viewer_principal_id=visitor_principal_id,
                        client_ip=client_ip,
                        user_agent=user_agent,
                    )
            raise PreviewNotFoundError('share-not-found')

        now = time.time()

        # 1. Expiry check
        if now >= float(row['expires_at']):
            with self._lock:
                with self._db:
                    acquire_preview_advisory_locks(
                        self._db,
                        [('share', (tenant_id, share_id))],
                        is_pg=self._is_pg,
                    )
                    self._db.execute(
                        "UPDATE preview_share_grants SET state = 'expired' WHERE share_id = ? AND state = 'active'",
                        (share_id,),
                    )
                    self._db.execute('DELETE FROM preview_share_view_leases WHERE share_id = ?', (share_id,))
            if either_erased:
                self._increment_erased_counter(tenant_id=tenant_id, share_id=share_id, revoked=True)
            else:
                self._increment_erased_counter(tenant_id=tenant_id, share_id=share_id, expired=True)
                if record_denial:
                    self._record_share_access_event(
                        tenant_id=tenant_id,
                        share_id=share_id,
                        event_kind='expired_hit',
                        outcome='expired',
                        reason_code='share-expired',
                        viewer_principal_id=visitor_principal_id,
                        client_ip=client_ip,
                        user_agent=user_agent,
                    )
            raise PreviewNotFoundError('share-not-found')

        # 1b. P1-02: Enforce visitor-bound counted-view lease & grace window for ALL max_views-capped shares
        if require_counted_view and row['max_views'] is not None:
            max_v = int(row['max_views'])
            cur_v = int(row['view_count'] or 0)
            if cur_v <= 0 or cur_v > max_v:
                if record_denial:
                    self._record_share_access_event(
                        tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                        reason_code='share-max-views-exceeded', viewer_principal_id=visitor_principal_id,
                        client_ip=client_ip, user_agent=user_agent,
                    )
                raise PreviewNotFoundError('share-not-found')
            vkey = self._visitor_key(visitor_tenant_id, visitor_principal_id, visitor_session_id)
            with self._lock:
                vrow = self._db.execute(
                    'SELECT expires_at FROM preview_share_view_leases WHERE share_id = ? AND visitor_key = ?',
                    (share_id, vkey),
                ).fetchone()
            if vrow is None or now >= float(vrow['expires_at']):
                if record_denial:
                    self._record_share_access_event(
                        tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                        reason_code='share-view-lease-expired', viewer_principal_id=visitor_principal_id,
                        client_ip=client_ip, user_agent=user_agent,
                    )
                raise PreviewNotFoundError('share-not-found')

        def _terminate_active_range_leases() -> None:
            with self._preview._lock:
                for lease in self._preview._active_leases.values():
                    if lease['tenant_id'] == tenant_id and lease['scope_id'] == share_scope:
                        lease['revoked'] = True
                with self._preview._db:
                    self._preview._db.execute(
                        'UPDATE preview_range_leases SET revoked = 1 WHERE tenant_id = ? AND scope_id = ?',
                        (tenant_id, share_scope),
                    )

        # 2. Live tenant lifecycle check (suspended/archived -> immediately abort streams + uniform 404 anti-oracle)
        if self._tenant_active_checker is not None:
            try:
                if not self._tenant_active_checker(tenant_id):
                    _terminate_active_range_leases()
                    if record_denial:
                        self._record_share_access_event(
                            tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                            reason_code='tenant-inactive', viewer_principal_id=visitor_principal_id,
                            client_ip=client_ip, user_agent=user_agent,
                        )
                    raise PreviewNotFoundError('share-not-found')
            except PreviewNotFoundError:
                raise
            except Exception as exc:
                _terminate_active_range_leases()
                raise PreviewNotFoundError('share-not-found') from exc

        # 3. Live erasure barrier check (origin session OR share scope)
        if self._preview.keys.is_erased(tenant_id, share_scope) or self._preview.keys.is_erased(
            tenant_id, f"session:{row['session_id']}"
        ):
            self.revoke_share(
                tenant_id=tenant_id,
                share_id=share_id,
                actor_principal_id='system:cascade-erasure',
                is_admin=True,
                reason='origin-scope-erased',
                cascaded=True,
            )
            self._increment_erased_counter(tenant_id=tenant_id, share_id=share_id, revoked=True)
            raise PreviewNotFoundError('share-not-found')

        # 4. Live tenant/app policy check (admin disabling sharing blocks immediately & aborts active streams!)
        live_policy, _, _, _, _ = self._preview.governance.resolve_effective_policy(tenant_id, app_id=row['app_id'])
        if not live_policy.allow_external_share:
            _terminate_active_range_leases()
            if record_denial:
                self._record_share_access_event(
                    tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                    reason_code='policy-external-share-disabled', viewer_principal_id=visitor_principal_id,
                    client_ip=client_ip, user_agent=user_agent,
                )
            raise PreviewNotFoundError('share-not-found')
        visibility = str(row['visibility'])
        if visibility == 'public_link' and not live_policy.allow_public_link_share:
            _terminate_active_range_leases()
            if record_denial:
                self._record_share_access_event(
                    tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                    reason_code='policy-public-share-disabled', viewer_principal_id=visitor_principal_id,
                    client_ip=client_ip, user_agent=user_agent,
                )
            raise PreviewNotFoundError('share-not-found')

        # 5. Visibility access control
        if visibility == 'tenant_internal':
            if not visitor_tenant_id or not visitor_principal_id:
                if record_denial:
                    self._record_share_access_event(
                        tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                        reason_code='share-auth-required', viewer_principal_id=None,
                        client_ip=client_ip, user_agent=user_agent,
                    )
                raise ShareAuthRequiredError('share-auth-required')
            if visitor_tenant_id != tenant_id:
                if record_denial:
                    self._record_share_access_event(
                        tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                        reason_code='share-cross-tenant-denied', viewer_principal_id=visitor_principal_id,
                        client_ip=client_ip, user_agent=user_agent,
                    )
                raise PreviewNotFoundError('share-not-found')
        elif visibility == 'invited_principals':
            if not visitor_tenant_id or not visitor_principal_id:
                if record_denial:
                    self._record_share_access_event(
                        tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                        reason_code='share-auth-required', viewer_principal_id=None,
                        client_ip=client_ip, user_agent=user_agent,
                    )
                raise ShareAuthRequiredError('share-auth-required')
            allowed = set(json.loads(str(row['allowed_principals_json'] or '[]')))
            if f'{visitor_tenant_id}:{visitor_principal_id}' not in allowed:
                if record_denial:
                    self._record_share_access_event(
                        tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                        reason_code='share-not-invited', viewer_principal_id=visitor_principal_id,
                        client_ip=client_ip, user_agent=user_agent,
                    )
                raise PreviewNotFoundError('share-not-found')

        # 6. Live delivery revision withdrawal check:
        # Only confirmed withdrawal (`ok is False`) permanently revokes & destroys share keys;
        # transient runtime/storage exceptions fail closed for this request without destructive key erasure.
        if self._preview._delivery_validator is not None:
            with self._lock:
                rev_rows = self._db.execute(
                    "SELECT source_revision_id FROM preview_share_items WHERE share_id = ? AND source_kind = 'delivery_revision' AND source_revision_id IS NOT NULL",
                    (share_id,),
                ).fetchall()
            for rr in rev_rows:
                rev_id = str(rr['source_revision_id'])
                try:
                    ok = self._preview._delivery_validator(
                        tenant_id=tenant_id,
                        principal_id=str(row['created_by']),
                        session_id=str(row['session_id']),
                        revision_id=rev_id,
                    )
                except Exception as exc:
                    raise PreviewNotFoundError('share-not-found') from exc
                if not ok:
                    self.revoke_share(
                        tenant_id=tenant_id,
                        share_id=share_id,
                        actor_principal_id='system:delivery-withdrawn',
                        is_admin=True,
                        reason=f'delivery-withdrawn:{rev_id}',
                        cascaded=True,
                    )
                    self._increment_erased_counter(tenant_id=tenant_id, share_id=share_id, revoked=True)
                    raise PreviewNotFoundError('share-not-found')

        return row, live_policy

    def _check_passcode(
        self,
        row: Any,
        *,
        passcode: Optional[str],
        passcode_verified: bool,
        visitor_principal_id: Optional[str] = None,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> bool:
        if not row['passcode_hash']:
            return True
        if passcode_verified:
            return True
        if not passcode:
            return False
        share_id = str(row['share_id'])
        tenant_id = str(row['tenant_id'])
        visitor_key = (
            f'p:{visitor_principal_id.strip()}'
            if visitor_principal_id and visitor_principal_id.strip()
            else f'ip:{self._hash_client_ip(tenant_id, share_id, client_ip)}'
        )
        v_bucket_key = (share_id, visitor_key)
        # P1-05 / P1-12: Check both per-visitor and global share lockout BEFORE running PBKDF2
        now = time.time()
        with self._visitor_passcode_lock:
            v_entry = self._visitor_passcode_state.get(v_bucket_key)
            if v_entry is not None and v_entry[1] > now:
                visitor_locked = True
            else:
                if v_entry is not None and v_entry[1] > 0.0 and v_entry[1] <= now:
                    # Cooldown expired -> reset per-visitor failure counter cleanly
                    self._visitor_passcode_state.pop(v_bucket_key, None)
                visitor_locked = False
        if visitor_locked:
            self._record_share_access_event(
                tenant_id=tenant_id, share_id=share_id, event_kind='rate_limited', outcome='rate_limited',
                reason_code='share-passcode-locked', viewer_principal_id=visitor_principal_id,
                client_ip=client_ip, user_agent=user_agent,
            )
            raise ShareRateLimitedError('share-passcode-locked')

        with self._lock:
            fresh = self._db.execute(
                'SELECT passcode_hash, passcode_salt, passcode_locked_until FROM preview_share_grants WHERE share_id = ?',
                (share_id,),
            ).fetchone()
        if fresh is None or not fresh['passcode_hash']:
            raise PreviewNotFoundError('share-not-found')
        if float(fresh['passcode_locked_until'] or 0.0) > now:
            self._record_share_access_event(
                tenant_id=tenant_id, share_id=share_id, event_kind='rate_limited', outcome='rate_limited',
                reason_code='share-passcode-locked', viewer_principal_id=visitor_principal_id,
                client_ip=client_ip, user_agent=user_agent,
            )
            raise ShareRateLimitedError('share-passcode-locked')

        matched = _verify_passcode(
            passcode.strip(), str(fresh['passcode_hash']), str(fresh['passcode_salt'] or '')
        )

        # Re-check lockout atomically inside BEGIN IMMEDIATE so a racing success can NEVER clear a concurrent lockout
        now_post = time.time()
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('share', (tenant_id, share_id))],
                    is_pg=self._is_pg,
                )
                cur_row = self._db.execute(
                    'SELECT passcode_failures, passcode_locked_until FROM preview_share_grants WHERE share_id = ?',
                    (share_id,),
                ).fetchone()
                if cur_row is None:
                    self._db.rollback()
                    raise PreviewNotFoundError('share-not-found')
                locked_until = float(cur_row['passcode_locked_until'] or 0.0)
                if locked_until > now_post:
                    self._db.rollback()
                    self._record_share_access_event(
                        tenant_id=tenant_id, share_id=share_id, event_kind='rate_limited', outcome='rate_limited',
                        reason_code='share-passcode-locked', viewer_principal_id=visitor_principal_id,
                        client_ip=client_ip, user_agent=user_agent,
                    )
                    raise ShareRateLimitedError('share-passcode-locked')
                if matched:
                    with self._visitor_passcode_lock:
                        v_cur = self._visitor_passcode_state.get(v_bucket_key)
                        if v_cur is not None and v_cur[1] > now_post:
                            self._db.rollback()
                            raise ShareRateLimitedError('share-passcode-locked')
                        self._visitor_passcode_state.pop(v_bucket_key, None)
                    self._db.execute(
                        'UPDATE preview_share_grants SET passcode_failures = 0, passcode_locked_until = 0 WHERE share_id = ? AND passcode_locked_until <= ?',
                        (share_id, now_post),
                    )
                    self._db.commit()
                    return True
                # P1-12: Reset global failure counter after cooldown expires instead of immediately re-locking on 1 miss!
                base_global_failures = 0 if (locked_until > 0.0 and locked_until <= now_post) else int(cur_row['passcode_failures'] or 0)
                next_global_fail = base_global_failures + 1
                next_global_lock = (now_post + _PASSCODE_LOCKOUT_SECONDS) if next_global_fail >= _GLOBAL_PASSCODE_FAILURES else 0.0
                self._db.execute(
                    'UPDATE preview_share_grants SET passcode_failures = ?, passcode_locked_until = ? WHERE share_id = ?',
                    (next_global_fail, next_global_lock, share_id),
                )
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

        # Update per-visitor failure throttle with cooldown reset & bounded capacity
        visitor_triggered_lock = False
        with self._visitor_passcode_lock:
            v_cur = self._visitor_passcode_state.get(v_bucket_key)
            if v_cur is not None and v_cur[1] > 0.0 and v_cur[1] <= now_post:
                v_base = 0
            elif v_cur is not None:
                v_base = int(v_cur[0])
            else:
                v_base = 0
            v_next = v_base + 1
            if v_next >= _MAX_PASSCODE_FAILURES:
                v_lock_until = now_post + _PASSCODE_LOCKOUT_SECONDS
                visitor_triggered_lock = True
            else:
                v_lock_until = 0.0
            if len(self._visitor_passcode_state) >= _MAX_VISITOR_PASSCODE_BUCKETS and v_bucket_key not in self._visitor_passcode_state:
                # Evict expired entries first, then oldest entry
                expired_keys = [k for k, (_, lu) in self._visitor_passcode_state.items() if lu > 0.0 and lu <= now_post]
                for ek in expired_keys:
                    self._visitor_passcode_state.pop(ek, None)
                if len(self._visitor_passcode_state) >= _MAX_VISITOR_PASSCODE_BUCKETS:
                    self._visitor_passcode_state.pop(next(iter(self._visitor_passcode_state)), None)
            self._visitor_passcode_state[v_bucket_key] = (v_next, v_lock_until)

        if visitor_triggered_lock or next_global_fail >= _GLOBAL_PASSCODE_FAILURES:
            self._record_share_access_event(
                tenant_id=tenant_id, share_id=share_id, event_kind='rate_limited', outcome='rate_limited',
                reason_code='share-passcode-locked', viewer_principal_id=visitor_principal_id,
                client_ip=client_ip, user_agent=user_agent,
            )
            raise ShareRateLimitedError('share-passcode-locked')
        self._record_share_access_event(
            tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
            reason_code='share-invalid-passcode', viewer_principal_id=visitor_principal_id,
            client_ip=client_ip, user_agent=user_agent,
        )
        return False

    def verify_share_passcode(
        self,
        *,
        token: str,
        passcode: str,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        row, _ = self._resolve_active_grant(
            token=token,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        if not row['passcode_hash']:
            return {'ok': True, 'share_id': str(row['share_id']), 'unlocked': True}
        ok = self._check_passcode(
            row,
            passcode=passcode,
            passcode_verified=False,
            visitor_principal_id=visitor_principal_id,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        if not ok:
            raise SharePasscodeRequiredError('share-invalid-passcode')
        return {'ok': True, 'share_id': str(row['share_id']), 'unlocked': True}

    def get_public_share_view(
        self,
        *,
        token: str,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        row, live_policy = self._resolve_active_grant(
            token=token,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            visitor_session_id=visitor_session_id,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        share_id = str(row['share_id'])
        tenant_id = str(row['tenant_id'])
        requires_passcode = bool(row['passcode_hash'])
        unlocked = self._check_passcode(
            row,
            passcode=passcode,
            passcode_verified=passcode_verified,
            visitor_principal_id=visitor_principal_id,
            client_ip=client_ip,
            user_agent=user_agent,
        )

        if not unlocked:
            return {
                'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
                'share_id': share_id,
                'title': str(row['title']),
                'description': str(row['description']),
                'visibility': str(row['visibility']),
                'requires_passcode': True,
                'unlocked': False,
                'expires_at': float(row['expires_at']),
                'allow_download': False,
                'items': [],
                'transcript': None,
                'watermark': None,
            }

        # P1-02: Always atomically check & increment view_count against max_views cap
        # and issue a bounded visitor-scoped view lease for item sub-resource fetches.
        view_ts = time.time()
        vkey = self._visitor_key(visitor_tenant_id, visitor_principal_id, visitor_session_id)
        lease_exp = min(float(row['expires_at']), view_ts + _MAX_VIEWS_ITEM_GRACE_SECONDS)
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('share', (tenant_id, share_id))],
                    is_pg=self._is_pg,
                )
                cur = self._db.execute(
                    """
                    UPDATE preview_share_grants
                    SET view_count = view_count + 1, last_view_at = ?
                    WHERE share_id = ? AND state = 'active' AND (max_views IS NULL OR view_count < max_views)
                    """,
                    (view_ts, share_id),
                )
                if cur.rowcount != 1:
                    self._db.rollback()
                    self._record_share_access_event(
                        tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                        reason_code='share-max-views-exceeded', viewer_principal_id=visitor_principal_id,
                        client_ip=client_ip, user_agent=user_agent,
                    )
                    raise PreviewNotFoundError('share-not-found')
                if row['max_views'] is not None:
                    self._db.execute(
                        'DELETE FROM preview_share_view_leases WHERE share_id = ? AND expires_at <= ?',
                        (share_id, view_ts),
                    )
                    self._db.execute(
                        """
                        INSERT INTO preview_share_view_leases (share_id, visitor_key, expires_at)
                        VALUES (?, ?, ?)
                        ON CONFLICT(share_id, visitor_key) DO UPDATE SET expires_at = excluded.expires_at
                        """,
                        (share_id, vkey, lease_exp),
                    )
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

        clean_tok = validate_share_token(token)
        with self._lock:
            item_rows = self._db.execute(
                'SELECT * FROM preview_share_items WHERE share_id = ? ORDER BY sort_order ASC',
                (share_id,),
            ).fetchall()

        # P1-07: Enforce live per-format allow_preview and allow_download dynamically
        items: List[Dict[str, Any]] = []
        for ir in item_rows:
            fmt = str(ir['format'])
            fmt_rule = live_policy.rule_for(fmt)
            if not fmt_rule.allow_preview:
                continue
            iid = str(ir['item_id'])
            items.append({
                'item_id': iid,
                'filename': str(ir['filename']),
                'format': fmt,
                'byte_length': int(ir['byte_length']),
                'allow_download': (
                    bool(ir['allow_download']) and bool(live_policy.allow_share_download) and bool(fmt_rule.allow_download)
                ),
                'descriptor_url': f'/api/share/{urlparse.quote(clean_tok, safe="")}/items/{iid}/descriptor',
            })

        transcript: Optional[List[Dict[str, Any]]] = None
        if row['transcript_sealed'] is not None:
            share_scope = f'share:{share_id}'
            share_gen = self._preview.keys.current_generation(tenant_id, share_scope)
            t_aad = f'share-transcript|{tenant_id}|{share_id}|{share_gen}'.encode('utf-8')
            try:
                plain_t = self._preview.keys.unseal(
                    tenant_id, share_scope, share_gen, aad=t_aad, ciphertext=bytes(row['transcript_sealed'])
                )
                transcript = json.loads(plain_t.decode('utf-8'))
            except Exception:
                transcript = None

        self._record_share_access_event(
            tenant_id=tenant_id,
            share_id=share_id,
            event_kind='view_manifest',
            outcome='allowed',
            reason_code='ok',
            viewer_principal_id=visitor_principal_id,
            client_ip=client_ip,
            user_agent=user_agent,
        )

        # P1-10: Compute dynamic watermark AFTER authorization on EVERY manifest request (never cached)
        ip_hash = self._hash_client_ip(tenant_id, share_id, client_ip)
        watermark = build_dynamic_watermark(
            live_policy.watermark,
            surface='share',
            tenant_id=tenant_id,
            viewer_principal_id=visitor_principal_id,
            share_id=share_id,
            client_ip_hash=ip_hash,
        )

        out_view: Dict[str, Any] = {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'share_id': share_id,
            'title': str(row['title']),
            'description': str(row['description']),
            'visibility': str(row['visibility']),
            'requires_passcode': requires_passcode,
            'unlocked': True,
            'expires_at': float(row['expires_at']),
            'allow_download': bool(row['allow_download']) and bool(live_policy.allow_share_download),
            'items': items,
            'transcript': transcript,
        }
        if watermark is not None:
            out_view['watermark'] = watermark
        return out_view

    def _load_share_item_descriptor(
        self,
        *,
        token: str,
        item_id: str,
        visitor_tenant_id: Optional[str],
        visitor_principal_id: Optional[str],
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str],
        passcode_verified: bool,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Tuple[Any, Any, Dict[str, Any], str]:
        row, live_policy = self._resolve_active_grant(
            token=token,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            visitor_session_id=visitor_session_id,
            require_counted_view=True,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        if not self._check_passcode(
            row,
            passcode=passcode,
            passcode_verified=passcode_verified,
            visitor_principal_id=visitor_principal_id,
            client_ip=client_ip,
            user_agent=user_agent,
        ):
            raise SharePasscodeRequiredError('share-passcode-required')
        share_id = str(row['share_id'])
        tenant_id = str(row['tenant_id'])
        share_scope = f'share:{share_id}'
        with self._lock:
            item_row = self._db.execute(
                'SELECT * FROM preview_share_items WHERE share_id = ? AND item_id = ?',
                (share_id, item_id),
            ).fetchone()
            if item_row is None:
                raise PreviewNotFoundError('share-not-found')
            desc_row = self._db.execute(
                'SELECT * FROM preview_descriptors WHERE descriptor_id = ? AND tenant_id = ? AND scope_id = ?',
                (item_row['descriptor_id'], tenant_id, share_scope),
            ).fetchone()
        if desc_row is None or int(desc_row['invalidated']) != 0:
            raise PreviewNotFoundError('share-not-found')
        gen = int(desc_row['session_generation'])
        if self._preview.keys.is_erased(tenant_id, share_scope, gen):
            self._increment_erased_counter(tenant_id=tenant_id, share_id=share_id, revoked=True)
            raise PreviewNotFoundError('share-not-found')
        desc_aad = f'descriptor|{tenant_id}|{share_scope}|{share_scope}|{gen}|{desc_row["descriptor_id"]}'.encode('utf-8')
        try:
            plain = self._preview.keys.unseal(
                tenant_id, share_scope, gen, aad=desc_aad, ciphertext=bytes(desc_row['descriptor_sealed'])
            )
            doc = json.loads(plain.decode('utf-8'))
        except Exception as exc:
            raise PreviewNotFoundError('share-not-found') from exc

        # P1-07: Enforce live per-format preview, download, Office fail_closed & present policy dynamically
        fmt = str(doc['representation']['format'])
        fmt_rule = live_policy.rule_for(fmt)
        if not fmt_rule.allow_preview:
            raise PreviewNotFoundError('share-not-found')
        if not live_policy.allow_share_download or not fmt_rule.allow_download:
            doc['allowed_actions']['download'] = False
        if not live_policy.allow_interactive_html:
            doc['allowed_actions']['interactive_html'] = False
            if doc['representation'].get('isolation_tier') == 'isolated_origin_iframe':
                doc['representation']['isolation_tier'] = 'static_sandbox_iframe'
        live_allow_fallback = bool(doc.get('allow_fallback_to_pages', True)) and _share_allows_fallback_to_pages(
            live_policy, fmt
        )
        doc['allow_fallback_to_pages'] = live_allow_fallback
        if not live_allow_fallback:
            doc['pages_url_template'] = None
            doc['sheets_url_template'] = None
            doc['presentation_scene_url'] = None
            doc['allowed_actions']['present'] = False
        elif not live_policy.office_engine.allow_office_present:
            doc['allowed_actions']['present'] = False
            doc['presentation_scene_url'] = None

        # P0 legacy defense-in-depth: dynamically sanitize pre-existing PPTX share descriptors lacking
        # `_pptx_visible_projection_v1` so hidden slides & speaker notes can never leak via outline/page_count.
        if fmt == 'pptx' and not doc.get('_pptx_visible_projection_v1'):
            doc['_legacy_pptx_unsanitized'] = True
            raw_pptx = self._preview._read_descriptor_raw_bytes(
                tenant_id=tenant_id,
                scope_id=share_scope,
                generation=gen,
                object_id=str(desc_row['chunk_object_id']),
                max_bytes=int(live_policy.max_file_bytes),
            )
            proj = extract_visible_slide_projection_map(
                raw_pptx,
                max_pages=min(int(live_policy.max_pages), HARD_MAX_PAGES),
            )
            doc['outline'] = list(proj['outline'])
            doc['representation']['page_count'] = int(proj['visible_count'])

        # P1-10: Compute dynamic per-request watermark AFTER authorization (never persisted in sealed doc!)
        ip_hash = self._hash_client_ip(tenant_id, share_id, client_ip)
        wm = build_dynamic_watermark(
            live_policy.watermark,
            surface='share',
            tenant_id=tenant_id,
            viewer_principal_id=visitor_principal_id,
            share_id=share_id,
            client_ip_hash=ip_hash,
        )
        if wm is not None:
            doc['watermark'] = wm
        else:
            doc.pop('watermark', None)

        return row, desc_row, doc, validate_share_token(token)

    @staticmethod
    def _materialize_share_urls(doc: Mapping[str, Any], token: str) -> Dict[str, Any]:
        quoted = urlparse.quote(token, safe='')
        out = {k: v for k, v in doc.items() if not str(k).startswith('_')}
        # P0-01: Public/shared projections must NEVER expose workspace Office engine sessions
        out.pop('office_session_url', None)
        out.pop('office_session', None)
        for k in (
            'content_url',
            'download_url',
            'pages_url_template',
            'sheets_url_template',
            'poster_url',
            'presentation_scene_url',
            'text_window_url',
            'search_url',
        ):
            val = out.get(k)
            if isinstance(val, str):
                out[k] = val.replace('{token}', quoted)
        return out

    def get_shared_item_descriptor(
        self,
        *,
        token: str,
        item_id: str,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        row, _, doc, clean_tok = self._load_share_item_descriptor(
            token=token,
            item_id=item_id,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            visitor_session_id=visitor_session_id,
            passcode=passcode,
            passcode_verified=passcode_verified,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        self._record_share_access_event(
            tenant_id=str(row['tenant_id']),
            share_id=str(row['share_id']),
            event_kind='view_item',
            outcome='allowed',
            reason_code='ok',
            viewer_principal_id=visitor_principal_id,
            client_ip=client_ip,
            user_agent=user_agent,
            item_id=item_id,
        )
        return self._materialize_share_urls(doc, clean_tok)

    def open_shared_item_stream(
        self,
        *,
        token: str,
        item_id: str,
        method: str,
        range_header: Optional[str] = None,
        if_range: Optional[str] = None,
        if_match: Optional[str] = None,
        if_none_match: Optional[str] = None,
        download: bool = False,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> PreparedRangeStream:
        m = method.upper()
        if m not in ('GET', 'HEAD'):
            raise PreviewMethodNotAllowedError('preview-method-not-allowed')

        grant_row, desc_row, doc, _ = self._load_share_item_descriptor(
            token=token,
            item_id=item_id,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            visitor_session_id=visitor_session_id,
            passcode=passcode,
            passcode_verified=passcode_verified,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        actions = doc.get('allowed_actions') or {}
        rep = doc['representation']
        fmt = str(rep['format'])
        scan_outcome = str(doc.get('_scan_outcome') or 'unresolved')

        tenant_id = str(grant_row['tenant_id'])
        share_id = str(grant_row['share_id'])
        if download:
            if not actions.get('download') or scan_outcome == 'failed':
                self._record_share_access_event(
                    tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                    reason_code='share-download-forbidden', viewer_principal_id=visitor_principal_id,
                    client_ip=client_ip, user_agent=user_agent, item_id=item_id,
                )
                raise PreviewForbiddenError('share-download-forbidden')
        else:
            if not actions.get('render') or scan_outcome == 'failed':
                self._record_share_access_event(
                    tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                    reason_code='share-render-forbidden', viewer_principal_id=visitor_principal_id,
                    client_ip=client_ip, user_agent=user_agent, item_id=item_id,
                )
                raise PreviewForbiddenError('share-render-forbidden')
            # Never stream HTML/SVG/Office/PDF inline on Studio origin from public share endpoint!
            if fmt not in _SAFE_INLINE_STREAM_FORMATS:
                self._record_share_access_event(
                    tenant_id=tenant_id, share_id=share_id, event_kind='denied', outcome='denied',
                    reason_code='share-inline-content-forbidden-for-format', viewer_principal_id=visitor_principal_id,
                    client_ip=client_ip, user_agent=user_agent, item_id=item_id,
                )
                raise PreviewForbiddenError('share-inline-content-forbidden-for-format')

        share_scope = str(desc_row['scope_id'])
        gen = int(desc_row['session_generation'])
        obj_id = str(desc_row['chunk_object_id'])
        src_key = str(desc_row['source_key'])
        etag = str(desc_row['opaque_etag'])
        total_size = int(rep['byte_length'])
        mime_type = str(rep['mime_type'])
        filename = str(doc['filename'])

        # P1-15: Server-side raster watermark for shared raster image stream/download exits (per-visitor cache isolated)
        live_pol_wm, _, _, _, _ = self._preview.governance.resolve_effective_policy(
            tenant_id, app_id=grant_row['app_id']
        )
        if (
            live_pol_wm.watermark.enabled
            and live_pol_wm.watermark.apply_to_share
            and live_pol_wm.watermark.mode == 'server_rasterized'
            and mime_type.strip().lower().split(';', 1)[0] in RASTERIZABLE_IMAGE_MIMES
            and total_size > 0
            and total_size <= 32 * 1024 * 1024
        ):
            ip_hash_wm = self._hash_client_ip(tenant_id, share_id, client_ip)
            raw_img = b''.join(
                self._preview.derived.read_verified_range(
                    tenant_id=tenant_id,
                    scope_id=share_scope,
                    generation=gen,
                    object_id=obj_id,
                    start=0,
                    end=total_size - 1,
                )
            )
            wm_mime, wm_bytes, wm_etag, wm_mode = self._preview._apply_server_watermark_if_needed(
                policy=live_pol_wm,
                surface='share',
                tenant_id=tenant_id,
                scope_id=share_scope,
                generation=gen,
                viewer_principal_id=visitor_principal_id,
                viewer_identity=f'share:{share_id}:{visitor_principal_id or ip_hash_wm}',
                mime_type=mime_type,
                data=raw_img,
                etag=etag,
                share_id=share_id,
                client_ip_hash=ip_hash_wm,
            )
            if if_match is not None and str(if_match).strip() and not _if_match_satisfies(if_match, wm_etag):
                raise PreviewPreconditionFailedError('preview-if-match-failed', status_code=412)
            if if_none_match is not None and str(if_none_match).strip() and _if_none_match_matches(if_none_match, wm_etag):
                return PreparedRangeStream(
                    status_code=304,
                    headers=(
                        ('etag', wm_etag),
                        ('cache-control', 'private, no-store'),
                        ('vary', 'Authorization, Cookie'),
                        ('x-veronica-watermark-mode', wm_mode),
                        ('x-content-type-options', 'nosniff'),
                    ),
                    chunks=None,
                    head_only=True,
                )
            wm_headers: List[Tuple[str, str]] = [
                ('content-type', 'application/octet-stream' if download else wm_mime),
                ('accept-ranges', 'bytes'),
                ('etag', wm_etag),
                ('cache-control', 'private, no-store'),
                ('vary', 'Authorization, Cookie'),
                ('x-veronica-watermark-mode', wm_mode),
                ('x-content-type-options', 'nosniff'),
                ('cross-origin-resource-policy', 'same-origin'),
                ('referrer-policy', 'no-referrer'),
                ('x-robots-tag', 'noindex, nofollow'),
            ]
            if download:
                quoted_name = urlparse.quote(filename, safe='')
                wm_headers.append(('content-disposition', f"attachment; filename*=UTF-8''{quoted_name}"))
            else:
                wm_headers.append(('content-disposition', 'inline'))
            if m == 'HEAD':
                wm_headers.append(('content-length', str(len(wm_bytes))))
                return PreparedRangeStream(status_code=200, headers=tuple(wm_headers), chunks=None, head_only=True)
            kind_w, r_s, r_e = parse_http_byte_range(range_header, len(wm_bytes), if_range=if_range, etag=wm_etag)
            if kind_w == 'unsatisfiable':
                return PreparedRangeStream(
                    status_code=416,
                    headers=(('content-range', f'bytes */{len(wm_bytes)}'), ('content-length', '0'), ('etag', wm_etag)),
                    chunks=iter(()),
                    head_only=False,
                )
            sliced_w = wm_bytes[r_s:r_e + 1] if kind_w == 'partial' else wm_bytes
            wm_headers.append(('content-length', str(len(sliced_w))))
            if kind_w == 'partial':
                wm_headers.append(('content-range', f'bytes {r_s}-{r_e}/{len(wm_bytes)}'))
            self._record_share_access_event(
                tenant_id=tenant_id,
                share_id=share_id,
                event_kind='download_item' if download else 'view_item',
                outcome='allowed',
                reason_code='ok',
                viewer_principal_id=visitor_principal_id,
                client_ip=client_ip,
                user_agent=user_agent,
                item_id=item_id,
                bytes_sent=len(sliced_w),
                skip_if_revoked=True,
            )
            return PreparedRangeStream(
                status_code=206 if kind_w == 'partial' else 200,
                headers=tuple(wm_headers),
                chunks=iter((sliced_w,)),
                head_only=False,
            )

        if if_match is not None and str(if_match).strip():
            if not _if_match_satisfies(if_match, etag):
                raise PreviewPreconditionFailedError('preview-if-match-failed', status_code=412)
        if if_none_match is not None and str(if_none_match).strip():
            if _if_none_match_matches(if_none_match, etag):
                return PreparedRangeStream(
                    status_code=304,
                    headers=(
                        ('etag', etag),
                        ('cache-control', 'private, no-store'),
                        ('x-content-type-options', 'nosniff'),
                        ('cross-origin-resource-policy', 'same-origin'),
                        ('referrer-policy', 'no-referrer'),
                        ('x-robots-tag', 'noindex, nofollow'),
                    ),
                    chunks=None,
                    head_only=True,
                )

        base_headers: List[Tuple[str, str]] = [
            ('content-type', 'application/octet-stream' if download else mime_type),
            ('accept-ranges', 'bytes'),
            ('etag', etag),
            ('cache-control', 'private, no-store'),
            ('x-content-type-options', 'nosniff'),
            ('cross-origin-resource-policy', 'same-origin'),
            ('referrer-policy', 'no-referrer'),
            ('x-robots-tag', 'noindex, nofollow'),
        ]
        if download:
            quoted_name = urlparse.quote(filename, safe='')
            base_headers.append(('content-disposition', f"attachment; filename*=UTF-8''{quoted_name}"))
        else:
            base_headers.append(('content-disposition', 'inline'))

        if m == 'HEAD':
            base_headers.append(('content-length', str(total_size)))
            return PreparedRangeStream(status_code=200, headers=tuple(base_headers), chunks=None, head_only=True)

        kind, r_start, r_end = parse_http_byte_range(range_header, total_size, if_range=if_range, etag=etag)
        if kind == 'unsatisfiable':
            return PreparedRangeStream(
                status_code=416,
                headers=(
                    ('content-range', f'bytes */{total_size}'),
                    ('content-length', '0'),
                    ('etag', etag),
                    ('cache-control', 'private, no-store'),
                    ('x-content-type-options', 'nosniff'),
                    ('referrer-policy', 'no-referrer'),
                ),
                chunks=iter(()),
                head_only=False,
            )

        length = 0 if total_size == 0 else max(0, (r_end - r_start) + 1)
        base_headers.append(('content-length', str(length)))
        if kind == 'partial':
            base_headers.append(('content-range', f'bytes {r_start}-{r_end}/{total_size}'))
        if total_size == 0:
            self._record_share_access_event(
                tenant_id=tenant_id,
                share_id=share_id,
                event_kind='download_item' if download else 'view_item',
                outcome='allowed',
                reason_code='ok',
                viewer_principal_id=visitor_principal_id,
                client_ip=client_ip,
                user_agent=user_agent,
                item_id=item_id,
                bytes_sent=0,
            )
            return PreparedRangeStream(status_code=200, headers=tuple(base_headers), chunks=iter(()), head_only=False)

        lease_id = 'slease_' + uuid4().hex
        now_l = time.time()
        with self._preview._lock:
            self._preview._active_leases[lease_id] = {
                'lease_id': lease_id,
                'tenant_id': tenant_id,
                'scope_id': share_scope,
                'source_key': src_key,
                'revoked': False,
            }
            with self._preview._db:
                self._preview._db.execute(
                    """
                    INSERT INTO preview_range_leases
                        (lease_id, tenant_id, scope_id, source_key, session_generation, revoked, expires_at, created_at)
                    VALUES (?, ?, ?, ?, ?, 0, ?, ?)
                    """,
                    (lease_id, tenant_id, share_scope, src_key, gen, min(now_l + 3600.0, float(grant_row['expires_at'])), now_l),
                )

        # P1-12: Real yielded-byte accounting — record actual bytes emitted when stream completes/closes,
        # and NEVER write late visitor plaintext rows if the share was revoked/erased mid-stream.
        stream_stats = {'yielded_bytes': 0, 'recorded': False}
        stream_stats_lock = threading.Lock()

        def _record_final_bytes() -> None:
            with stream_stats_lock:
                if stream_stats['recorded']:
                    return
                stream_stats['recorded'] = True
                actual_bytes = int(stream_stats['yielded_bytes'])
            try:
                self._record_share_access_event(
                    tenant_id=tenant_id,
                    share_id=share_id,
                    event_kind='download_item' if download else 'view_item',
                    outcome='allowed',
                    reason_code='ok',
                    viewer_principal_id=visitor_principal_id,
                    client_ip=client_ip,
                    user_agent=user_agent,
                    item_id=item_id,
                    bytes_sent=actual_bytes,
                    skip_if_revoked=True,
                )
            except Exception:
                pass

        def _release_lease() -> None:
            with self._preview._lock:
                self._preview._active_leases.pop(lease_id, None)
                try:
                    with self._preview._db:
                        self._preview._db.execute('DELETE FROM preview_range_leases WHERE lease_id = ?', (lease_id,))
                except Exception:
                    pass
            _record_final_bytes()

        def _guarded_gen():
            last_ts = time.monotonic()
            last_b = 0

            def _lease_check(emitted_bytes: int) -> None:
                nonlocal last_ts, last_b
                with self._preview._lock:
                    cur = self._preview._active_leases.get(lease_id)
                    if cur is None or cur.get('revoked'):
                        raise PreviewForbiddenError('share-stream-lease-revoked')
                    # Primary-key DB lease check on every chunk so cross-replica revocations abort immediately
                    lrow = self._preview._db.execute(
                        'SELECT revoked, expires_at FROM preview_range_leases WHERE lease_id = ?',
                        (lease_id,),
                    ).fetchone()
                if lrow is None or int(lrow['revoked']) != 0 or time.time() >= float(lrow['expires_at']):
                    raise PreviewForbiddenError('share-stream-lease-revoked')
                now_m = time.monotonic()
                if (now_m - last_ts) >= self._preview._stream_recheck_interval or (
                    emitted_bytes - last_b
                ) >= self._preview._stream_recheck_bytes:
                    last_ts = now_m
                    last_b = emitted_bytes
                    _, live_pol = self._resolve_active_grant(
                        token=token,
                        visitor_tenant_id=visitor_tenant_id,
                        visitor_principal_id=visitor_principal_id,
                        visitor_session_id=visitor_session_id,
                        require_counted_view=True,
                    )
                    # P1-07: Re-check per-format preview & download permissions mid-stream
                    live_fmt_rule = live_pol.rule_for(fmt)
                    if not live_fmt_rule.allow_preview:
                        raise PreviewForbiddenError('share-stream-policy-preview-disabled')
                    if download and (not live_pol.allow_share_download or not live_fmt_rule.allow_download):
                        raise PreviewForbiddenError('share-stream-policy-download-disabled')

            try:
                for chunk in self._preview.derived.read_verified_range(
                    tenant_id=tenant_id,
                    scope_id=share_scope,
                    generation=gen,
                    object_id=obj_id,
                    start=r_start,
                    end=r_end,
                    lease_check=_lease_check,
                ):
                    with stream_stats_lock:
                        stream_stats['yielded_bytes'] += len(chunk)
                    yield chunk
            finally:
                _release_lease()

        return PreparedRangeStream(
            status_code=206 if kind == 'partial' else 200,
            headers=tuple(base_headers),
            chunks=_guarded_gen(),
            head_only=False,
            lease_id=lease_id,
            _on_close=_release_lease,
        )

    def get_shared_item_page(
        self,
        *,
        token: str,
        item_id: str,
        page_index: int,
        thumb: bool = False,
        text: bool = False,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Tuple[str, bytes, Dict[str, Any]]:
        if thumb and text:
            raise ValueError('preview-page-variant-ambiguous')
        grant_row, desc_row, doc, _ = self._load_share_item_descriptor(
            token=token,
            item_id=item_id,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            visitor_session_id=visitor_session_id,
            passcode=passcode,
            passcode_verified=passcode_verified,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        if doc.get('allow_fallback_to_pages') is False:
            raise PreviewForbiddenError('preview-office-fallback-forbidden-fail-closed')
        tenant_id = str(grant_row['tenant_id'])
        share_scope = str(desc_row['scope_id'])
        gen = int(desc_row['session_generation'])
        fmt = str((doc.get('representation') or {}).get('format') or '')
        total_pages = int((doc.get('representation') or {}).get('page_count') or 0)
        if page_index < 1 or (total_pages > 0 and page_index > total_pages):
            raise PreviewNotFoundError('preview-page-out-of-range')
        cache_key = desc_row['derived_cache_key']
        if not cache_key:
            raise PreviewNotFoundError('preview-pages-unavailable')
        variant = 'thumb' if thumb else 'full'
        derived = self._preview.derived.get_derived_payload(
            cache_key=cache_key,
            tenant_id=tenant_id,
            scope_id=share_scope,
            generation=gen,
        )

        # P0 legacy defense-in-depth: dynamically sanitize pre-existing PPTX shares whose derived cache
        # predates `_pptx_visible_projection_v1`, ensuring hidden slides and speaker notes are never served.
        if fmt == 'pptx' and (
            doc.get('_legacy_pptx_unsanitized')
            or (derived is not None and not derived.get('_pptx_visible_projection_v1'))
        ):
            live_policy, _, _, _, _ = self._preview.governance.resolve_effective_policy(
                tenant_id, app_id=grant_row['app_id']
            )
            eff_max = min(int(live_policy.max_pages), HARD_MAX_PAGES)
            raw_pptx = self._preview._read_descriptor_raw_bytes(
                tenant_id=tenant_id,
                scope_id=share_scope,
                generation=gen,
                object_id=str(desc_row['chunk_object_id']),
                max_bytes=int(live_policy.max_file_bytes),
            )
            proj = extract_visible_slide_projection_map(raw_pptx, max_pages=eff_max)
            if page_index < 1 or page_index > int(proj['visible_count']):
                raise PreviewNotFoundError('preview-page-out-of-range')
            if derived is not None:
                if derived.get('rendered_pages'):
                    derived = _sanitize_shared_pptx_conversion_payload(
                        derived, raw_pptx, max_pages=eff_max, proj=proj
                    )
                else:
                    fresh = extract_office_document_pages(
                        raw_pptx,
                        'pptx',
                        max_pages=min(max(eff_max, int(proj['total_slides'])), HARD_MAX_PAGES),
                    )
                    derived = _sanitize_shared_pptx_conversion_payload(
                        {'text_pages': fresh.get('pages') or [], 'capability_mode': 'minimal_local'},
                        raw_pptx,
                        max_pages=eff_max,
                        proj=proj,
                    )

        # P1-13: Controlled `text` variant returns ONLY sanitized text layer (hidden slides & speaker notes filtered)
        if text:
            if derived is None:
                raise PreviewNotFoundError('preview-page-text-unavailable')
            text_pages = derived.get('text_pages') or []
            if not text_pages or page_index < 1 or page_index > len(text_pages):
                raise PreviewNotFoundError('preview-page-text-unavailable')
            raw_tp = text_pages[page_index - 1]
            safe_tp = (
                {k: v for k, v in raw_tp.items() if k != 'notes'}
                if isinstance(raw_tp, Mapping)
                else raw_tp
            )
            body_obj: Dict[str, Any] = {'page': page_index, 'total_pages': len(text_pages), 'content': safe_tp}
            if isinstance(safe_tp, Mapping):
                for safe_k in ('title', 'text', 'truncated'):
                    if safe_k in safe_tp:
                        body_obj[safe_k] = safe_tp[safe_k]
            payload = json.dumps(body_obj, ensure_ascii=False).encode('utf-8')
            return 'application/json; charset=utf-8', payload, {'page': page_index, 'etag': desc_row['opaque_etag'], 'variant': 'text'}

        share_id_pg = str(grant_row['share_id'])
        live_pol_pg, _, _, _, _ = self._preview.governance.resolve_effective_policy(
            tenant_id, app_id=grant_row['app_id']
        )
        ip_hash_pg = self._hash_client_ip(tenant_id, share_id_pg, client_ip)

        def _maybe_wm_share_page(out_mime: str, out_bytes: bytes, meta: Dict[str, Any]) -> Tuple[str, bytes, Dict[str, Any]]:
            wm_mime, wm_bytes, wm_etag, wm_mode = self._preview._apply_server_watermark_if_needed(
                policy=live_pol_pg,
                surface='share',
                tenant_id=tenant_id,
                scope_id=share_scope,
                generation=gen,
                viewer_principal_id=visitor_principal_id,
                viewer_identity=f'share:{share_id_pg}:{visitor_principal_id or ip_hash_pg}',
                mime_type=out_mime,
                data=out_bytes,
                etag=str(meta.get('etag') or desc_row['opaque_etag']),
                share_id=share_id_pg,
                client_ip_hash=ip_hash_pg,
            )
            out_meta = dict(meta)
            out_meta['etag'] = wm_etag
            out_meta['watermark_mode'] = wm_mode
            return wm_mime, wm_bytes, out_meta

        dp = self._preview.derived.get_derived_page(
            cache_key=cache_key, page_num=page_index, variant=variant,
            tenant_id=tenant_id, scope_id=share_scope, generation=gen,
        )
        if dp is not None:
            return _maybe_wm_share_page(
                str(dp['mime_type']), bytes(dp['data']), {'page': page_index, 'etag': desc_row['opaque_etag'], 'variant': variant}
            )
        if derived is not None:
            rendered_pages = derived.get('rendered_pages') or []
            if rendered_pages:
                if page_index < 1 or page_index > len(rendered_pages):
                    raise PreviewNotFoundError('preview-page-out-of-range')
                pg = rendered_pages[page_index - 1]
                return _maybe_wm_share_page(
                    'image/png', base64.b64decode(pg['data_base64'], validate=True), {'page': page_index, 'etag': desc_row['opaque_etag']}
                )
        pdf_obj_id = doc.get('_render_pdf_object_id') or (derived or {}).get('render_pdf_object_id')
        pdf_sha = doc.get('_render_pdf_sha256') or (derived or {}).get('render_pdf_sha256')
        if isinstance(pdf_obj_id, str) and isinstance(pdf_sha, str) and total_pages > 0 and 1 <= page_index <= total_pages:
            rendered = self._preview._render_pdf_window_singleflight(
                tenant_id=str(grant_row['tenant_id']),
                scope_id=str(desc_row['scope_id']),
                generation=int(desc_row['session_generation']),
                cache_key=cache_key,
                source_key=str(desc_row['source_key']),
                source_version_token=str(desc_row['source_version_token']),
                source_seq=0,
                policy_version=int(desc_row['policy_version']),
                pdf_object_id=pdf_obj_id,
                pdf_sha256=pdf_sha,
                page_num=page_index,
                total_pages=total_pages,
                window_size=int(doc.get('_pdf_window_size') or 4),
                variant=variant,
            )
            if rendered is not None:
                return _maybe_wm_share_page(
                    str(rendered['mime_type']), bytes(rendered['data']), {'page': page_index, 'etag': desc_row['opaque_etag'], 'variant': variant}
                )
        if derived is None:
            raise PreviewNotFoundError('preview-pages-unavailable')
        text_pages = derived.get('text_pages') or []
        if text_pages:
            if page_index < 1 or page_index > len(text_pages):
                raise PreviewNotFoundError('preview-page-out-of-range')
            raw_tp = text_pages[page_index - 1]
            safe_tp = (
                {k: v for k, v in raw_tp.items() if k != 'notes'}
                if isinstance(raw_tp, Mapping)
                else raw_tp
            )
            fallback_obj: Dict[str, Any] = {'page': page_index, 'total_pages': len(text_pages), 'content': safe_tp}
            if isinstance(safe_tp, Mapping):
                for safe_k in ('title', 'text', 'truncated'):
                    if safe_k in safe_tp:
                        fallback_obj[safe_k] = safe_tp[safe_k]
            payload = json.dumps(fallback_obj, ensure_ascii=False).encode('utf-8')
            return 'application/json; charset=utf-8', payload, {'page': page_index, 'etag': desc_row['opaque_etag']}
        raise PreviewNotFoundError('preview-pages-unavailable')

    def get_shared_item_text_window(
        self,
        *,
        token: str,
        item_id: str,
        mode: str = 'window',
        offset: int = 0,
        limit: int = 65536,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        safe_mode = str(mode or 'window').strip().lower()
        if safe_mode not in ('head', 'tail', 'window'):
            raise PreviewContractError('preview-invalid-window-mode', safe_mode)
        grant_row, desc_row, doc, _ = self._load_share_item_descriptor(
            token=token, item_id=item_id, visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id, visitor_session_id=visitor_session_id,
            passcode=passcode, passcode_verified=passcode_verified,
            client_ip=client_ip, user_agent=user_agent,
        )
        rep = doc['representation']
        fmt = str(rep['format'])
        scan_outcome = str(doc.get('_scan_outcome') or 'unresolved')
        if fmt not in ('code', 'text', 'markdown', 'html', 'svg', 'json', 'yaml', 'csv', 'tsv'):
            raise PreviewForbiddenError('preview-window-unsupported-format')
        if fmt not in ('html', 'svg') and scan_outcome != 'passed':
            raise PreviewForbiddenError('preview-window-scan-unresolved')
        tenant_id = str(grant_row['tenant_id'])
        scope_id = str(desc_row['scope_id'])
        gen = int(desc_row['session_generation'])
        obj_id = str(desc_row['chunk_object_id'])

        def _read_s(s: int, e: int) -> bytes:
            return b''.join(
                self._preview.derived.read_verified_range(
                    tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                    object_id=obj_id, start=s, end=e,
                )
            )

        res = align_utf8_window_slice(_read_s, int(rep['byte_length']), offset=offset, limit=limit, mode=safe_mode)
        res.update({'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION, 'etag': str(desc_row['opaque_etag'])})
        return res

    def search_shared_item_text(
        self,
        *,
        token: str,
        item_id: str,
        query: str,
        offset: int = 0,
        case_sensitive: bool = True,
        max_matches: int = 50,
        scan_budget_bytes: int = 16 * 1024 * 1024,
        time_budget_ms: int = 1500,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        grant_row, desc_row, doc, _ = self._load_share_item_descriptor(
            token=token, item_id=item_id, visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id, visitor_session_id=visitor_session_id,
            passcode=passcode, passcode_verified=passcode_verified,
            client_ip=client_ip, user_agent=user_agent,
        )
        rep = doc['representation']
        fmt = str(rep['format'])
        scan_outcome = str(doc.get('_scan_outcome') or 'unresolved')
        if fmt not in ('code', 'text', 'markdown', 'html', 'svg', 'json', 'yaml', 'csv', 'tsv'):
            raise PreviewForbiddenError('preview-search-unsupported-format')
        if fmt not in ('html', 'svg') and scan_outcome != 'passed':
            raise PreviewForbiddenError('preview-search-scan-unresolved')
        tenant_id = str(grant_row['tenant_id'])
        scope_id = str(desc_row['scope_id'])
        gen = int(desc_row['session_generation'])
        obj_id = str(desc_row['chunk_object_id'])

        def _iter_r(s: int, e: int):
            return self._preview.derived.read_verified_range(
                tenant_id=tenant_id, scope_id=scope_id, generation=gen,
                object_id=obj_id, start=s, end=e,
            )

        def _chk() -> None:
            if self._preview.keys.is_erased(tenant_id, scope_id, gen):
                raise PreviewNotFoundError('share-not-found')

        res = search_stream_literal(
            _iter_r, int(rep['byte_length']), query=query, start_offset=offset,
            case_sensitive=case_sensitive, max_matches=max_matches,
            scan_budget_bytes=scan_budget_bytes, time_budget_ms=time_budget_ms, cancel_check=_chk,
        )
        res.update({'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION, 'etag': str(desc_row['opaque_etag'])})
        return res

    def get_shared_item_sheet(
        self,
        *,
        token: str,
        item_id: str,
        sheet_index: int,
        offset: int = 0,
        limit: int = 200,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        grant_row, desc_row, doc, _ = self._load_share_item_descriptor(
            token=token,
            item_id=item_id,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            visitor_session_id=visitor_session_id,
            passcode=passcode,
            passcode_verified=passcode_verified,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        if doc.get('allow_fallback_to_pages') is False:
            raise PreviewForbiddenError('preview-office-fallback-forbidden-fail-closed')
        fmt = doc['representation']['format']
        safe_offset = max(0, int(offset))
        safe_limit = max(1, min(int(limit), 500))
        tenant_id = str(grant_row['tenant_id'])
        if fmt in ('csv', 'tsv'):
            if sheet_index != 0:
                raise PreviewNotFoundError('preview-sheet-not-found')
            return self._preview._read_csv_with_checkpoints(
                tenant_id=tenant_id,
                scope_id=str(desc_row['scope_id']),
                generation=int(desc_row['session_generation']),
                source_key=str(desc_row['source_key']),
                source_version_token=str(desc_row['source_version_token']),
                source_seq=0,
                object_id=str(desc_row['chunk_object_id']),
                fmt=fmt,
                total_bytes=int(doc['representation']['byte_length']),
                offset=safe_offset,
                limit=safe_limit,
            )
        cache_key = desc_row['derived_cache_key']
        if not cache_key:
            raise PreviewNotFoundError('preview-sheets-unavailable')
        derived = self._preview.derived.get_derived_payload(
            cache_key=cache_key,
            tenant_id=tenant_id,
            scope_id=str(desc_row['scope_id']),
            generation=int(desc_row['session_generation']),
        )
        sheets = (derived or {}).get('sheets') or []
        if sheet_index < 0 or sheet_index >= len(sheets):
            raise PreviewNotFoundError('preview-sheet-not-found')
        sheet = dict(sheets[sheet_index])
        rows = sheet.get('rows') or []
        sheet['rows'] = rows[safe_offset:safe_offset + safe_limit]
        sheet['offset'] = safe_offset
        sheet['limit'] = safe_limit
        return sheet

    def get_shared_item_poster(
        self,
        *,
        token: str,
        item_id: str,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Tuple[str, bytes, str]:
        grant_row, desc_row, _, _ = self._load_share_item_descriptor(
            token=token,
            item_id=item_id,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            visitor_session_id=visitor_session_id,
            passcode=passcode,
            passcode_verified=passcode_verified,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        cache_key = desc_row['derived_cache_key']
        if not cache_key:
            raise PreviewNotFoundError('preview-poster-unavailable')
        derived = self._preview.derived.get_derived_payload(
            cache_key=cache_key,
            tenant_id=str(grant_row['tenant_id']),
            scope_id=str(desc_row['scope_id']),
            generation=int(desc_row['session_generation']),
        )
        b64 = (derived or {}).get('poster_png_base64')
        if not b64:
            raise PreviewNotFoundError('preview-poster-unavailable')
        return 'image/png', base64.b64decode(b64, validate=True), str(desc_row['opaque_etag'])

    def get_shared_presentation_scene(
        self,
        *,
        token: str,
        item_id: str,
        visitor_tenant_id: Optional[str] = None,
        visitor_principal_id: Optional[str] = None,
        visitor_session_id: Optional[str] = None,
        passcode: Optional[str] = None,
        passcode_verified: bool = False,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Extract & cache a public-projected PPTX presentation scene (strips notes & hidden slides)."""
        grant_row, desc_row, doc, _ = self._load_share_item_descriptor(
            token=token,
            item_id=item_id,
            visitor_tenant_id=visitor_tenant_id,
            visitor_principal_id=visitor_principal_id,
            visitor_session_id=visitor_session_id,
            passcode=passcode,
            passcode_verified=passcode_verified,
            client_ip=client_ip,
            user_agent=user_agent,
        )
        rep = doc.get('representation') or {}
        fmt = str(rep.get('format') or '')
        scan_outcome = str(doc.get('_scan_outcome') or 'unresolved')
        ok_scene, deny_reason = can_access_presentation_scene(
            fmt=fmt,
            scan_outcome=scan_outcome,
            truncated=bool(rep.get('truncated')),
            allowed_actions=doc.get('allowed_actions') or {},
            allow_fallback_to_pages=bool(doc.get('allow_fallback_to_pages', True)),
        )
        if not ok_scene:
            raise PreviewForbiddenError(deny_reason or 'preview-presentation-scene-forbidden')

        tenant_id = str(grant_row['tenant_id'])
        share_scope = str(desc_row['scope_id'])
        gen = int(desc_row['session_generation'])
        src_key = str(desc_row['source_key'])
        ver_token = str(desc_row['source_version_token'])
        policy_ver = int(desc_row['policy_version'])

        live_policy, _, _, _, _ = self._preview.governance.resolve_effective_policy(
            tenant_id, app_id=grant_row['app_id']
        )
        eff_max_pages = min(int(rep.get('page_count') or live_policy.max_pages), int(live_policy.max_pages), HARD_MAX_PAGES)
        closure_or_sha = str(rep.get('closure_digest') or doc.get('_raw_sha256') or '')
        sk_tag = hashlib.sha256(src_key.encode('utf-8')).hexdigest()[:16]

        scene_cache_key = self._preview.derived.build_cache_key(
            tenant_id=tenant_id,
            scope_id=share_scope,
            session_generation=gen,
            source_kind='share_snapshot',
            immutable_source_version=ver_token,
            content_and_closure_digest=closure_or_sha,
            converter_id='presentation-scene-v1',
            converter_version='1',
            font_locale_profile='C.UTF-8',
            output_spec=f'pages:{eff_max_pages}:proj:public:sk:{sk_tag}',
            policy_version=policy_ver,
            auth_projection='share:render:1',
        )
        cached = self._preview.derived.get_derived_payload(
            cache_key=scene_cache_key,
            tenant_id=tenant_id,
            scope_id=share_scope,
            generation=gen,
        )
        if cached is not None:
            return cached

        raw = self._preview._read_descriptor_raw_bytes(
            tenant_id=tenant_id,
            scope_id=share_scope,
            generation=gen,
            object_id=str(desc_row['chunk_object_id']),
            max_bytes=int(live_policy.max_file_bytes),
        )
        scene = extract_presentation_scene(raw, max_pages=eff_max_pages, public_projection=True)
        self._preview.derived.put_derived_payload(
            cache_key=scene_cache_key,
            tenant_id=tenant_id,
            scope_id=share_scope,
            generation=gen,
            source_key=src_key,
            source_version_token=ver_token,
            payload=scene,
            current_version_check=lambda: not self._preview.keys.is_erased(tenant_id, share_scope, gen),
        )
        return scene
