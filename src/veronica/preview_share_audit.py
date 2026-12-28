"""External share audit logging, passcode lockout, grant resolution, and revocation (P2-01)."""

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


class PreviewShareAuditMixin:
    """Mixin encapsulating share access auditing, anomaly detection, passcode verification, and revocation."""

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
