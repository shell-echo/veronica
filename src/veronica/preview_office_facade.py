"""Office editing, OOXML structured patching, idempotency, and binary writeback facade (P2-01)."""

from __future__ import annotations

import base64
import concurrent.futures
from contextlib import contextmanager
from dataclasses import dataclass
import errno
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import socket
import sqlite3
import tempfile
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Set, Tuple
from urllib import parse as urlparse
from uuid import uuid4

from veronica.adapters.artifact_blob_boundary import MAX_BYTES as DELIVERY_MAX_BYTES
from veronica.adapters.office_engine_boundary import (
    MAX_OFFICE_CALLBACK_BYTES,
    OfficeEngineSessionManager,
)
from veronica.adapters.preview_annotations_store import (
    AnnotationConflictError,
    AnnotationForbiddenError,
    AnnotationNotFoundError,
    AnnotationPreconditionRequiredError,
    PreviewAnnotationsStore,
)
from veronica.adapters.preview_derived_store import (
    EncryptedChunkedDerivedStore,
    SessionGenerationKeyStore,
)
from veronica.adapters.preview_postgres_store import (
    PostgresPreviewConnection,
    SharedPostgresPreviewProxy,
    acquire_preview_advisory_locks,
)
from veronica.adapters.sandbox_boundary import (
    MAX_CHUNKED_FILE_WRITE_BYTES as SANDBOX_MAX_EDIT_BYTES,
    MAX_FILE_WRITE_BYTES as SANDBOX_MAX_FILE_WRITE_BYTES,
)
from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry
from veronica.adapters.storage_backends import (
    CloudFsAdapter,
    ObjectStorageAdapter,
    StorageConflictError,
    StoragePreconditionRequiredError,
)
from veronica.adapters.storage_connection_store import PreviewGovernanceStore
from veronica.adapters.watermark_rasterizer import (
    RASTERIZABLE_IMAGE_MIMES,
    ServerWatermarkRasterizer,
    WatermarkRasterizerError,
)
from veronica.computer_replay import parse_http_byte_range
from veronica.office_ooxml_patch import (
    OfficePatchError,
    OfficePatchLimits,
    SUPPORTED_PATCH_OPERATIONS,
    apply_office_patch,
    extract_office_edit_model,
)
from veronica.preview_contract import (
    CURRENT_PREVIEW_SCHEMA_VERSION,
    AllowedActions,
    DEFAULT_EDIT_MODE_BY_FORMAT,
    DEFAULT_RENDER_WINDOW_PAGES,
    EditCapability,
    EditRequest,
    EditResult,
    HARD_MAX_INLINE_BYTES,
    OFFICE_FORMATS,
    HARD_MAX_PAGES,
    PreviewContractError,
    PreviewJob,
    PreviewSource,
    Representation,
    SourceSnapshot,
    WRITABLE_OFFICE_FORMATS,
    authorize_representation_access,
    build_dynamic_watermark,
    can_access_presentation_scene,
)
from veronica.preview_presentation_scene import extract_presentation_scene
from veronica.preview_formats import (
    FormatDetectionResult,
    MIME_BY_FORMAT,
    StreamingContentScanner,
    align_utf8_window_slice,
    check_content_safety,
    default_representation_profile,
    detect_real_format,
    detect_real_format_from_header,
    inspect_zip_office_file,
    read_delimited_window_streaming,
    search_stream_literal,
    validate_png_bytes,
)
from veronica.preview_worker_service import (
    CONVERTER_VERSION,
    IsolatedLocalConversionWorker,
    RemotePreviewWorkerClient,
)


_FENCED_CODE_RE = re.compile(r'```([A-Za-z0-9_.+-]*)\n(.*?)```', re.DOTALL)
_SNIPPET_EXT_MAP: Mapping[str, str] = {
    'python': 'py', 'py': 'py', 'typescript': 'ts', 'ts': 'ts', 'tsx': 'tsx',
    'javascript': 'js', 'js': 'js', 'jsx': 'jsx', 'json': 'json', 'yaml': 'yaml',
    'yml': 'yaml', 'html': 'html', 'svg': 'svg', 'markdown': 'md', 'md': 'md',
    'csv': 'csv', 'tsv': 'tsv', 'sql': 'sql', 'bash': 'sh', 'sh': 'sh',
    'go': 'go', 'rust': 'rs', 'css': 'css', 'xml': 'xml', 'txt': 'txt',
}
# Formats allowed to be served inline on Studio same-origin content endpoint.
# HTML/SVG/Office/Binary MUST NEVER be served inline on Studio origin!
_SAFE_INLINE_STREAM_FORMATS = frozenset(('image', 'video', 'audio', 'code', 'text', 'markdown', 'json', 'yaml', 'csv', 'tsv'))



from veronica.preview_ingest import (
    PreviewForbiddenError,
    PreviewNotFoundError,
    PreviewPreconditionFailedError,
    PreviewPreconditionRequiredError,
    PreviewMethodNotAllowedError,
    PreviewOverloadError,
    PreparedRangeStream,
    _source_key,
    _scope_id_for_source,
    _parse_etag_list,
    _if_match_satisfies,
    _if_none_match_matches,
)


class PreviewOfficeFacadeMixin:
    """Mixin encapsulating direct edits, Office structured patches, WOPI/ONLYOFFICE writeback, and reconciliation."""

    def revoke_active_office_sessions(self, tenant_id: str) -> None:
        """Immediately revoke all Boundary-4 Office engine session tokens & WOPI locks for `tenant_id`."""
        self.office_sessions.revoke_for_tenant(tenant_id)

    def revoke_active_share_leases(self, tenant_id: str) -> None:
        """Immediately revoke all in-flight external share Range leases for `tenant_id` across replicas."""
        with self._lock:
            for lease in self._active_leases.values():
                if lease['tenant_id'] == tenant_id and str(lease.get('scope_id', '')).startswith('share:'):
                    lease['revoked'] = True
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('share_quota', (tenant_id,))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    "UPDATE preview_range_leases SET revoked = 1 WHERE tenant_id = ? AND scope_id LIKE 'share:%'",
                    (tenant_id,),
                )

    def _revoke_source_leases(self, tenant_id: str, scope_id: str, source_key: str) -> int:
        count = 0
        with self._lock:
            for lease in self._active_leases.values():
                if lease['tenant_id'] == tenant_id and lease['scope_id'] == scope_id and lease['source_key'] == source_key:
                    lease['revoked'] = True
                    count += 1
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id)), ('source', (tenant_id, scope_id, source_key))],
                    is_pg=(self._pg_conn is not None),
                )
                cur = self._db.execute(
                    'UPDATE preview_range_leases SET revoked = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                )
                if cur.rowcount and cur.rowcount > count:
                    count = int(cur.rowcount)
        return count

    def _invalidate_source_state(self, tenant_id: str, scope_id: str, source_key: str, *, new_version_token: str) -> None:
        # Atomically bump monotonic source_epoch + seq FIRST so concurrent readers/writers fail their fence (P0-A4/P0-A5)
        self._record_source_version_fenced(
            tenant_id, scope_id, source_key, new_version_token, bump_epoch=True
        )
        self._revoke_source_leases(tenant_id, scope_id, source_key)
        cancelled_jobs = self.derived.cancel_for_source(tenant_id, scope_id, source_key)
        if cancelled_jobs:
            self._propagate_worker_cancel(tenant_id, cancelled_jobs)
        self.derived.invalidate_scope_source(tenant_id=tenant_id, scope_id=scope_id, source_key=source_key)
        # Also invalidate any normalized PDF derived object for large Office sources (P1-08)
        self.derived.invalidate_scope_source(tenant_id=tenant_id, scope_id=scope_id, source_key=f'{source_key}:normalized_pdf')
        with self._lock:
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('scope', (tenant_id, scope_id)), ('source', (tenant_id, scope_id, source_key))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    'UPDATE preview_descriptors SET invalidated = 1 WHERE tenant_id = ? AND scope_id = ? AND source_key = ?',
                    (tenant_id, scope_id, source_key),
                )

    def _reserve_idempotency(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        scope_id: str,
        idempotency_key: str,
        request_digest: str,
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        """Atomically reserve an idempotency slot with a per-attempt token (zero cross-store lock inversion)."""
        # Check erasure barrier BEFORE starting BEGIN IMMEDIATE / PG advisory write tx to guarantee lock order
        if self.keys.is_erased(tenant_id, scope_id):
            raise PreviewForbiddenError('preview-scope-erased')
        now = time.time()
        attempt_token = uuid4().hex
        existing_scope: Optional[str] = None
        replay_receipt: Optional[Dict[str, Any]] = None
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('idempotency', (tenant_id, principal_id, idempotency_key))],
                    is_pg=(self._pg_conn is not None),
                )
                row = self._db.execute(
                    'SELECT scope_id, request_digest, state, receipt_json FROM edit_idempotency WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ?',
                    (tenant_id, principal_id, idempotency_key),
                ).fetchone()
                if row is not None:
                    existing_scope = str(row['scope_id'])
                    if row['request_digest'] != request_digest:
                        self._db.rollback()
                        raise PreviewPreconditionFailedError('preview-edit-idempotency-conflict', status_code=409)
                    state = str(row['state'])
                    if state == 'in_progress':
                        self._db.rollback()
                        raise PreviewPreconditionFailedError('preview-edit-in-progress', status_code=409)
                    if state == 'needs_reconciliation':
                        self._db.rollback()
                        raise PreviewPreconditionFailedError('preview-edit-needs-reconciliation', status_code=409)
                    if state == 'committed':
                        self._db.rollback()
                        replay_receipt = json.loads(row['receipt_json'])
                        replay_receipt['idempotent_replay'] = True
                    elif state == 'failed':
                        # Conditionally claim failed -> in_progress with a fresh per-attempt fencing token
                        cur = self._db.execute(
                            "UPDATE edit_idempotency SET state = 'in_progress', attempt_token = ?, updated_at = ? WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ? AND state = 'failed'",
                            (attempt_token, now, tenant_id, principal_id, idempotency_key),
                        )
                        if cur.rowcount != 1:
                            self._db.rollback()
                            raise PreviewPreconditionFailedError('preview-edit-in-progress', status_code=409)
                        self._db.commit()
                    else:
                        self._db.rollback()
                        raise PreviewPreconditionFailedError(f'preview-edit-idempotency-state:{state}', status_code=409)
                else:
                    self._db.execute(
                        """
                        INSERT INTO edit_idempotency
                            (tenant_id, principal_id, idempotency_key, scope_id, request_digest, state, attempt_token, receipt_json, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, 'in_progress', ?, '{}', ?, ?)
                        """,
                        (tenant_id, principal_id, idempotency_key, scope_id, request_digest, attempt_token, now, now),
                    )
                    self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

        if existing_scope and existing_scope != scope_id and self.keys.is_erased(tenant_id, existing_scope):
            raise PreviewForbiddenError('preview-scope-erased')
        return replay_receipt, attempt_token

    def _finalize_idempotency(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        idempotency_key: str,
        attempt_token: str,
        state: str,
        receipt: Optional[Mapping[str, Any]] = None,
    ) -> None:
        # P0-03: Conditional on state='in_progress' AND matching attempt_token so stale requests never clobber retries/reconciliations
        minimal = {k: v for k, v in (receipt or {}).items() if k not in ('descriptor', 'inline_text', 'content_utf8')}
        with self._lock:
            with self._db:
                acquire_preview_advisory_locks(
                    self._db,
                    [('idempotency', (tenant_id, principal_id, idempotency_key))],
                    is_pg=(self._pg_conn is not None),
                )
                self._db.execute(
                    "UPDATE edit_idempotency SET state = ?, receipt_json = ?, updated_at = ? WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ? AND state = 'in_progress' AND attempt_token = ?",
                    (
                        state,
                        json.dumps(minimal, sort_keys=True, separators=(',', ':')),
                        time.time(),
                        tenant_id,
                        principal_id,
                        idempotency_key,
                        attempt_token,
                    ),
                )

    def apply_edit(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        payload: Mapping[str, Any],
        header_if_match: Optional[str] = None,
        header_idempotency: Optional[str] = None,
        force_save_as: bool = False,
    ) -> Dict[str, Any]:
        """Execute CAS-guarded in-place overwrite, save-as new revision, or cross-source save-as copy."""
        # P1-12: Reject conflicting body expected_version_token vs If-Match header
        if (
            isinstance(payload, Mapping)
            and payload.get('expected_version_token') is not None
            and header_if_match is not None
            and str(header_if_match).strip()
        ):
            hdr_clean = str(header_if_match).strip().strip('"')
            if str(payload['expected_version_token']).strip() != hdr_clean:
                raise PreviewContractError('preview-conflicting-expected-version-header-and-body')

        req = EditRequest.from_payload(
            payload,
            header_if_match=header_if_match,
            header_idempotency=header_idempotency,
        )
        if force_save_as and req.save_mode == 'in_place_overwrite':
            raise PreviewContractError('preview-save-as-cannot-overwrite-in-place')

        req_digest = hashlib.sha256(
            json.dumps(
                {
                    'descriptor_id': descriptor_id,
                    'save_mode': req.save_mode,
                    'content_sha256': hashlib.sha256(req.content_utf8.encode('utf-8')).hexdigest(),
                    'expected_version_token': req.expected_version_token,
                    'target_source': req.target_source.to_dict() if req.target_source else None,
                    'title': req.title,
                    'description': req.description,
                },
                sort_keys=True,
                separators=(',', ':'),
            ).encode('utf-8')
        ).hexdigest()

        # Check for committed replay first (verified against erasure barrier & current tenant/principal)
        with self._lock:
            existing_idem = self._db.execute(
                'SELECT scope_id, request_digest, state, receipt_json FROM edit_idempotency WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ?',
                (tenant_id, principal_id, req.idempotency_key),
            ).fetchone()
        if existing_idem is not None:
            if existing_idem['request_digest'] != req_digest:
                raise PreviewPreconditionFailedError('preview-edit-idempotency-conflict', status_code=409)
            if self.keys.is_erased(tenant_id, str(existing_idem['scope_id'])):
                raise PreviewForbiddenError('preview-scope-erased')
            if str(existing_idem['state']) == 'in_progress':
                raise PreviewPreconditionFailedError('preview-edit-in-progress', status_code=409)
            if str(existing_idem['state']) == 'needs_reconciliation':
                raise PreviewPreconditionFailedError('preview-edit-needs-reconciliation', status_code=409)
            if str(existing_idem['state']) == 'committed':
                receipt = json.loads(existing_idem['receipt_json'])
                # P0-03: Re-authorize replay against the actual target/source context (never bare read)
                t_src_dict = receipt.get('target_source')
                replay_src = PreviewSource.from_payload(t_src_dict) if isinstance(t_src_dict, Mapping) else None
                replay_app = self._resolve_authoritative_app_id(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    source=replay_src,
                    requested_app_id=None,
                ) if replay_src is not None else None
                self._require_auth(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    action='read',
                    source=replay_src,
                    app_id=replay_app,
                )
                receipt['idempotent_replay'] = True
                return receipt

        action_name = {
            'in_place_overwrite': 'edit_in_place',
            'save_as_new_revision': 'save_as_new_revision',
            'save_as_copy': 'save_as_copy',
        }[req.save_mode]

        row, doc, source = self._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action=action_name,
        )
        app_id = row['app_id']
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        src_key = str(row['source_key'])
        before_version = str(row['source_version_token'])
        rep = doc['representation']
        fmt = str(rep['format'])
        edit_cap = doc.get('edit_capability') or {}

        # P1-06: Strictly enforce descriptor-issued edit_mode and save_modes intersection
        if source.kind == 'delivery_revision' and req.save_mode == 'in_place_overwrite':
            raise PreviewMethodNotAllowedError('preview-immutable-delivery-cannot-overwrite-in-place')
        if req.save_mode == 'save_as_new_revision' and source.kind != 'delivery_revision':
            raise PreviewMethodNotAllowedError('preview-save-as-new-revision-requires-delivery-source')
        if doc.get('_source_truncated', rep.get('truncated')):
            raise PreviewPreconditionFailedError('preview-cannot-write-truncated-content', status_code=409)
        if DEFAULT_EDIT_MODE_BY_FORMAT.get(fmt, 'none') == 'none' or edit_cap.get('edit_mode') == 'none':
            raise PreviewMethodNotAllowedError('preview-format-readonly')
        if req.save_mode not in (edit_cap.get('save_modes') or ()):
            raise PreviewForbiddenError('preview-save-mode-not-granted')

        policy, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=app_id)
        if not policy.rule_for(fmt).allow_edit:
            raise PreviewForbiddenError('preview-policy-edit-disabled')

        data = req.content_utf8.encode('utf-8')
        effective_edit_cap = min(policy.max_edit_bytes, int(edit_cap.get('max_edit_bytes') or policy.max_edit_bytes))
        if req.save_mode == 'in_place_overwrite' and source.kind == 'sandbox_file':
            effective_edit_cap = min(effective_edit_cap, SANDBOX_MAX_EDIT_BYTES)
        if req.save_mode == 'save_as_new_revision':
            effective_edit_cap = min(effective_edit_cap, DELIVERY_MAX_BYTES)
        if req.save_mode == 'save_as_copy' and req.target_source and req.target_source.kind == 'sandbox_file':
            effective_edit_cap = min(effective_edit_cap, SANDBOX_MAX_EDIT_BYTES)
        if len(data) > effective_edit_cap:
            raise PreviewContractError('preview-edit-exceeds-policy-limit')

        # Validate target filename & format (P1-06: for save_as_copy use target filename & target format policy)
        target_filename = doc['filename']
        if req.save_mode == 'save_as_copy' and req.target_source is not None:
            t_path = req.target_source.path or req.target_source.object_key or req.target_source.relative_path or target_filename
            target_filename = PurePosixPath(t_path).name or target_filename

        new_det = detect_real_format(target_filename, data)
        if not new_det.is_text or not new_det.safe_for_preview:
            raise PreviewContractError('preview-edit-unsafe-or-invalid-format', new_det.safety_reason)
        if not policy.rule_for(new_det.format).allow_edit:
            raise PreviewForbiddenError('preview-target-format-edit-disabled')

        # BP03R3 content check BEFORE writing (failed or unresolved on strict text blocks write)
        scan_outcome, scan_reason, _ = check_content_safety(
            data, new_det.format, subject=f'edit|{tenant_id}|{principal_id}|{src_key}'
        )
        strict_write_ok = scan_outcome == 'passed' or (
            new_det.format in ('html', 'svg') and scan_outcome == 'unresolved' and scan_reason == 'unverified-resource'
        )
        if not strict_write_ok:
            self.governance.append_audit(
                tenant_id=tenant_id,
                principal_id=principal_id,
                action='preview.edit.rejected',
                source_kind=source.kind,
                source_ref=src_key,
                before_version=before_version,
                auth_decision='allowed',
                scan_decision=f'{scan_outcome}:{scan_reason}',
                outcome='blocked',
                detail={'save_mode': req.save_mode},
            )
            raise PreviewForbiddenError(f'preview-edit-bp03r3-blocked:{scan_reason}')

        # Pre-validate mandatory baseline before reserving idempotency
        if req.save_mode == 'in_place_overwrite' and not req.expected_version_token:
            raise PreviewPreconditionRequiredError('preview-overwrite-requires-expected-version')

        # Atomically reserve idempotency slot with per-attempt fencing token before any external write side effect (P0-11)
        replayed, attempt_token = self._reserve_idempotency(
            tenant_id=tenant_id,
            principal_id=principal_id,
            scope_id=scope_id,
            idempotency_key=req.idempotency_key,
            request_digest=req_digest,
        )
        if replayed is not None:
            return replayed

        new_version_token = ''
        new_revision_id: Optional[str] = None
        target_source_obj = source
        source_revision_id = source.revision_id if source.kind == 'delivery_revision' else None
        raw_src_sha = str(doc.get('_raw_sha256') or rep['content_digest'])

        try:
            # ── Mode A: In-Place Overwrite with Mandatory CAS ────────────────
            if req.save_mode == 'in_place_overwrite':
                if req.expected_version_token != before_version:
                    raise PreviewPreconditionFailedError(
                        'preview-cas-version-mismatch', status_code=409, current_version_token=before_version
                    )
                if source.kind == 'object_storage':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    try:
                        w_res = self.object_storage.write_conditional(
                            conn,
                            source,
                            data,
                            expected_version_token=req.expected_version_token,
                            create_only=False,
                            content_type=new_det.mime_type,
                        )
                    except StoragePreconditionRequiredError as exc:
                        raise PreviewPreconditionRequiredError(str(exc)) from exc
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                    # P1-09: Always refresh latest writable object (clear stale historical version_id)
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=source.tenant_id,
                        connection_id=source.connection_id,
                        bucket=w_res.get('bucket') or source.bucket,
                        object_key=w_res.get('object_key') or source.object_key,
                        version_id=None,
                    )
                elif source.kind == 'cloud_fs':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    try:
                        w_res = self.cloud_fs.write_conditional(
                            conn,
                            source,
                            data,
                            expected_version_token=req.expected_version_token,
                            create_only=False,
                            content_type=new_det.mime_type,
                        )
                    except StoragePreconditionRequiredError as exc:
                        raise PreviewPreconditionRequiredError(str(exc)) from exc
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                elif source.kind == 'sandbox_file':
                    if self._sandbox_writer is None:
                        raise PreviewForbiddenError('sandbox-writer-unavailable')
                    w_res = self._sandbox_writer(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=source.session_id,
                        path=source.path,
                        data=data,
                        expected_version_token=req.expected_version_token,
                        create_only=False,
                    )
                    new_version_token = str(
                        w_res.get('version_token') or f'sbx:{hashlib.sha256(data).hexdigest()[:32]}:{len(data)}'
                    )
                else:
                    raise PreviewMethodNotAllowedError('preview-source-not-writable-in-place')

                self._invalidate_source_state(tenant_id, scope_id, src_key, new_version_token=new_version_token)

            # ── Mode B: Save As New Delivery Revision ────────────────────────
            elif req.save_mode == 'save_as_new_revision':
                if self._delivery_publisher is None:
                    raise PreviewForbiddenError('delivery-publisher-unavailable')
                pub_res = self._delivery_publisher(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    session_id=source.session_id,
                    filename=doc['filename'],
                    data=data,
                    idempotency_key=req.idempotency_key,
                    source_revision_id=source_revision_id,
                    source_sha256=raw_src_sha,
                    title=req.title or doc['filename'],
                    description=req.description or f'Edited from {source_revision_id or doc["filename"]}',
                )
                new_revision_id = str(pub_res['revision_id'])
                new_version_token = f'rev:{new_revision_id}:{hashlib.sha256(data).hexdigest()[:24]}'
                target_source_obj = PreviewSource(
                    kind='delivery_revision',
                    session_id=source.session_id,
                    revision_id=new_revision_id,
                )

            # ── Mode C: Save As Copy (Create-Only Cross-Source Export) ───────
            else:
                assert req.target_source is not None
                target_source_obj = req.target_source
                if target_source_obj.kind in ('object_storage', 'cloud_fs') and not policy.allow_external_save_as:
                    raise PreviewForbiddenError('preview-policy-external-save-as-disabled')
                self._require_auth(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    action='export',
                    source=target_source_obj,
                    app_id=app_id,
                )
                if target_source_obj.kind == 'object_storage':
                    if target_source_obj.tenant_id != tenant_id:
                        raise PreviewForbiddenError('storage-cross-tenant-forbidden')
                    conn = self.governance.get_connection(tenant_id, target_source_obj.connection_id or '')
                    try:
                        w_res = self.object_storage.write_conditional(
                            conn, target_source_obj, data, expected_version_token=None, create_only=True, content_type=new_det.mime_type
                        )
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=target_source_obj.tenant_id,
                        connection_id=target_source_obj.connection_id,
                        bucket=w_res.get('bucket') or target_source_obj.bucket,
                        object_key=w_res.get('object_key') or target_source_obj.object_key,
                        version_id=None,
                    )
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                elif target_source_obj.kind == 'cloud_fs':
                    if target_source_obj.tenant_id != tenant_id:
                        raise PreviewForbiddenError('storage-cross-tenant-forbidden')
                    conn = self.governance.get_connection(tenant_id, target_source_obj.connection_id or '')
                    try:
                        w_res = self.cloud_fs.write_conditional(
                            conn, target_source_obj, data, expected_version_token=None, create_only=True, content_type=new_det.mime_type
                        )
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                elif target_source_obj.kind == 'sandbox_file':
                    if self._sandbox_writer is None:
                        raise PreviewForbiddenError('sandbox-writer-unavailable')
                    # P1-06: Re-resolve target session's authoritative app & verify target format edit policy
                    target_app_id = self._resolve_authoritative_app_id(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        source=target_source_obj,
                        requested_app_id=app_id,
                    )
                    target_policy, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=target_app_id)
                    if not target_policy.rule_for(new_det.format).allow_edit:
                        raise PreviewForbiddenError('preview-target-app-policy-edit-disabled')
                    w_res = self._sandbox_writer(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=target_source_obj.session_id,
                        path=target_source_obj.path,
                        data=data,
                        expected_version_token=None,
                        create_only=True,
                    )
                    new_version_token = str(
                        w_res.get('version_token') or f'sbx:{hashlib.sha256(data).hexdigest()[:32]}:{len(data)}'
                    )
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                else:
                    raise PreviewContractError('preview-save-as-copy-invalid-target-kind')
        except (PreviewPreconditionFailedError, PreviewForbiddenError, PreviewContractError, PreviewMethodNotAllowedError, PreviewNotFoundError, StorageConflictError):
            # Clean deterministic pre-commit failure -> safe to mark failed & allow retry
            self._finalize_idempotency(
                tenant_id=tenant_id,
                principal_id=principal_id,
                idempotency_key=req.idempotency_key,
                attempt_token=attempt_token,
                state='failed',
            )
            raise
        except BaseException:
            # NEW-P1-04: Ambiguous/unknown storage or transport failure -> do NOT blindly allow duplicate commit
            self._finalize_idempotency(
                tenant_id=tenant_id,
                principal_id=principal_id,
                idempotency_key=req.idempotency_key,
                attempt_token=attempt_token,
                state='needs_reconciliation',
            )
            raise

        # P1-23: Always scope-bind fallback ETag & digest (never leak raw SHA-256 prefix on refresh failure)
        raw_new_sha = hashlib.sha256(data).hexdigest()
        scoped_new_digest = self.keys.derive_scope_hmac(tenant_id, scope_id, gen, f'digest|{raw_new_sha}')
        fallback_etag = f'"{self.keys.derive_scope_hmac(tenant_id, scope_id, gen, f"etag|{new_version_token}|{raw_new_sha}")[:32]}"'

        new_descriptor_id = descriptor_id
        new_etag = fallback_etag
        refresh_status = 'refreshed'
        preview_error: Optional[str] = None
        new_descriptor_doc: Optional[Dict[str, Any]] = None
        try:
            new_descriptor_doc = self.resolve_preview(
                tenant_id=tenant_id,
                principal_id=principal_id,
                source_payload=target_source_obj.to_dict(),
                app_id=app_id,
            )
            new_descriptor_id = str(new_descriptor_doc['descriptor_id'])
            new_etag = str(new_descriptor_doc['representation']['etag'])
            new_version_token = str(new_descriptor_doc['representation']['version_token'])
        except Exception as exc:
            refresh_status = 'unavailable'
            preview_error = str(exc)[:160]

        result = EditResult(
            ok=True,
            save_mode=req.save_mode,
            descriptor_id=new_descriptor_id,
            new_version_token=new_version_token,
            new_etag=new_etag,
            content_digest=scoped_new_digest,
            byte_length=len(data),
            preview_refresh_status=refresh_status,
            preview_error=preview_error,
            new_revision_id=new_revision_id,
            source_revision_id=source_revision_id,
            target_source=target_source_obj.to_dict(),
            idempotent_replay=False,
        ).to_dict()

        # Persist minimal non-content receipt (P0-03)
        self._finalize_idempotency(
            tenant_id=tenant_id,
            principal_id=principal_id,
            idempotency_key=req.idempotency_key,
            attempt_token=attempt_token,
            state='committed',
            receipt=result,
        )
        if new_descriptor_doc is not None:
            result['descriptor'] = new_descriptor_doc

        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action=f'preview.edit.{req.save_mode}',
            source_kind=source.kind,
            source_ref=src_key,
            target_ref=_source_key(target_source_obj),
            before_version=before_version,
            after_version=new_version_token,
            auth_decision='allowed',
            scan_decision=f'{scan_outcome}:{scan_reason}',
            outcome='ok',
            detail={
                'preview_refresh_status': refresh_status,
                'source_revision_id': source_revision_id,
                'new_revision_id': new_revision_id,
            },
        )
        return result

    def _read_descriptor_raw_bytes(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        object_id: str,
        max_bytes: int,
    ) -> bytes:
        info = self.derived.get_chunked_object_info(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=generation,
            object_id=object_id,
        )
        total = int(info['total_bytes'])
        if total <= 0:
            return b''
        if total > max_bytes:
            raise PreviewContractError('office-patch-source-size-exceeded')
        chunks = list(
            self.derived.read_verified_range(
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=generation,
                object_id=object_id,
                start=0,
                end=total - 1,
            )
        )
        return b''.join(chunks)

    def get_office_edit_model(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
    ) -> Dict[str, Any]:
        """Extract version-bound, stable-locator OOXML edit model directly from encrypted stored source bytes."""
        row, doc, _ = self._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action='read',
        )
        if doc.get('_office_fail_closed_pending') or doc.get('_office_fail_closed_blocked'):
            raise PreviewForbiddenError('office-fail-closed-edit-blocked')
        patch_cap = doc.get('office_patch')
        if not isinstance(patch_cap, Mapping):
            raise PreviewForbiddenError('office-native-patch-not-enabled')
        fmt = str(doc['representation']['format'])
        scope_id = str(row['scope_id'])
        gen = int(row['session_generation'])
        chunk_obj_id = str(row['chunk_object_id'])
        max_src = int(patch_cap.get('max_source_bytes') or MAX_OFFICE_CALLBACK_BYTES)
        raw = self._read_descriptor_raw_bytes(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
            object_id=chunk_obj_id,
            max_bytes=max_src,
        )
        limits = OfficePatchLimits(max_source_bytes=max_src)
        model = extract_office_edit_model(raw, fmt, limits=limits)
        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'descriptor_id': descriptor_id,
            'filename': doc['filename'],
            'version_token': str(row['source_version_token']),
            'etag': str(row['opaque_etag']),
            'save_modes': list(patch_cap.get('save_modes') or ()),
            'model': model,
        }

    def apply_office_structured_patch(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        operations: Sequence[Mapping[str, Any]],
        save_mode: str = 'in_place_overwrite',
        expected_version_token: Optional[str] = None,
        if_match: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        target_filename: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Apply atomic structural OOXML edits with CAS, WOPI write-lock mutual exclusion, BP03R3 & idempotency."""
        if save_mode not in ('in_place_overwrite', 'save_as_new_revision', 'save_as_copy'):
            raise PreviewContractError('office-invalid-save-mode', save_mode)
        action_name = {
            'in_place_overwrite': 'edit_in_place',
            'save_as_new_revision': 'save_as_new_revision',
            'save_as_copy': 'save_as_copy',
        }[save_mode]
        if target_filename is not None:
            cleaned_fn = target_filename.strip()
            if not cleaned_fn or '/' in cleaned_fn or '\\' in cleaned_fn or cleaned_fn in ('.', '..') or any(ord(c) < 32 for c in cleaned_fn):
                raise PreviewContractError('office-invalid-target-filename', cleaned_fn)
            target_filename = cleaned_fn

        # Allow authorized idempotent replay even after the original descriptor was invalidated by a successful commit
        idem_clean = (idempotency_key or '').strip()[:128] or None
        patch_req_digest = hashlib.sha256(
            json.dumps(
                {
                    'descriptor_id': descriptor_id,
                    'save_mode': save_mode,
                    'expected_version_token': expected_version_token,
                    'target_filename': target_filename,
                    'operations': list(operations),
                },
                sort_keys=True,
                separators=(',', ':'),
            ).encode('utf-8')
        ).hexdigest()

        try:
            row, doc, source = self._load_authorized_descriptor(
                tenant_id=tenant_id,
                principal_id=principal_id,
                descriptor_id=descriptor_id,
                action=action_name,
            )
        except PreviewForbiddenError:
            if idem_clean:
                with self._lock:
                    d_row = self._db.execute(
                        'SELECT tenant_id, principal_id, scope_id, session_generation FROM preview_descriptors WHERE descriptor_id = ?',
                        (descriptor_id,),
                    ).fetchone()
                    i_row = self._db.execute(
                        'SELECT scope_id, request_digest, state, receipt_json FROM edit_idempotency WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ?',
                        (tenant_id, principal_id, idem_clean),
                    ).fetchone()
                if (
                    d_row is not None
                    and i_row is not None
                    and d_row['tenant_id'] == tenant_id
                    and d_row['principal_id'] == principal_id
                    and i_row['scope_id'] == d_row['scope_id']
                    and not self.keys.is_erased(tenant_id, str(d_row['scope_id']), int(d_row['session_generation']))
                    and i_row['state'] == 'committed'
                    and i_row['request_digest'] == patch_req_digest
                    and i_row['receipt_json']
                ):
                    return {**json.loads(i_row['receipt_json']), 'idempotent_replay': True}
            raise

        if doc.get('_office_fail_closed_pending') or doc.get('_office_fail_closed_blocked'):
            raise PreviewForbiddenError('office-fail-closed-edit-blocked')
        patch_cap = doc.get('office_patch')
        if not isinstance(patch_cap, Mapping):
            raise PreviewForbiddenError('office-native-patch-not-enabled')
        if save_mode not in (patch_cap.get('save_modes') or ()):
            raise PreviewForbiddenError('preview-save-mode-not-granted')

        # Enforce If-Match ETag check when provided
        stored_etag = str(row['opaque_etag'] or '')
        if if_match is not None and if_match.strip() and if_match.strip() != stored_etag:
            raise PreviewPreconditionFailedError(
                'preview-etag-mismatch',
                status_code=412,
                current_version_token=str(row['source_version_token']),
            )

        fmt = str(doc['representation']['format'])
        scope_id = str(row['scope_id'])
        src_key = str(row['source_key'])
        gen = int(row['session_generation'])
        chunk_obj_id = str(row['chunk_object_id'])
        max_src = int(patch_cap.get('max_source_bytes') or MAX_OFFICE_CALLBACK_BYTES)

        raw_before = self._read_descriptor_raw_bytes(
            tenant_id=tenant_id,
            scope_id=scope_id,
            generation=gen,
            object_id=chunk_obj_id,
            max_bytes=max_src,
        )
        # Dual BP03R3 safety gate: verify input passes before patching (output verified again inside commit)
        in_outcome, in_reason, _ = check_content_safety(
            raw_before, fmt, subject=f'office_patch_in|{tenant_id}|{principal_id}|{src_key}'
        )
        if in_outcome != 'passed':
            raise PreviewForbiddenError(f'office-patch-input-bp03r3-blocked:{in_reason}')

        limits = OfficePatchLimits(max_source_bytes=max_src, max_output_bytes=max_src)
        patched = apply_office_patch(raw_before, fmt, operations, limits=limits)

        coord_id: Optional[str] = None

        def _lock_and_erasure_fence() -> None:
            if self.keys.is_erased(tenant_id, scope_id, gen):
                raise PreviewForbiddenError('preview-scope-erased')
            if save_mode == 'in_place_overwrite' and self.office_sessions.has_active_write_lock(
                tenant_id, src_key, exclude_coord_id=coord_id
            ):
                raise PreviewPreconditionFailedError(
                    'office-active-wopi-lock-conflict',
                    status_code=409,
                    current_version_token=str(row['source_version_token']),
                )

        # Hold shared per-source write mutex + persistent P0-07 coordination (`reserved -> dispatching -> committed/definitively_failed/outcome_unknown`)
        with self.office_sessions.source_write_lock(tenant_id, src_key):
            dispatched = False
            if save_mode == 'in_place_overwrite':
                try:
                    coord_id, _ = self.office_sessions.reserve_source_write(
                        tenant_id=tenant_id,
                        source_key=src_key,
                        scope_id=scope_id,
                        writer_kind='ooxml_patch',
                        owner_id=principal_id,
                        expected_version_token=str(expected_version_token or row['source_version_token']),
                    )
                except Exception as exc:
                    if type(exc).__name__ == 'OfficeEngineError' and getattr(exc, 'status_code', None) == 409:
                        raise PreviewPreconditionFailedError(
                            getattr(exc, 'code', 'office-active-wopi-lock-conflict'),
                            status_code=409,
                            current_version_token=str(row['source_version_token']),
                        ) from exc
                    raise

            def _patch_on_dispatch() -> None:
                nonlocal dispatched
                if coord_id is not None:
                    self.office_sessions.mark_source_write_dispatching(
                        tenant_id=tenant_id,
                        source_key=src_key,
                        coord_id=coord_id,
                    )
                    dispatched = True

            def _patch_on_outcome(final_state: str, target_ver: str, err_msg: str) -> None:
                if coord_id is not None:
                    self.office_sessions.finalize_source_write(
                        tenant_id=tenant_id,
                        source_key=src_key,
                        coord_id=coord_id,
                        state=final_state,
                        target_version_token=target_ver,
                        last_error=err_msg,
                    )

            try:
                receipt = self.commit_office_binary_write(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    descriptor_id=descriptor_id,
                    raw_bytes=patched.raw_bytes,
                    save_mode=save_mode,
                    expected_version_token=expected_version_token,
                    target_filename=target_filename,
                    idempotency_key=idem_clean,
                    pre_commit_fence=_lock_and_erasure_fence,
                    on_storage_dispatch=_patch_on_dispatch if coord_id is not None else None,
                    on_storage_outcome=_patch_on_outcome if coord_id is not None else None,
                    allow_native_patch=True,
                    override_request_digest=patch_req_digest,
                    extra_receipt_fields={
                        'applied_count': patched.applied_count,
                        'modified_parts': list(patched.modified_parts),
                        'summary': patched.summary,
                    },
                )
            except BaseException as exc:
                if coord_id is not None and not dispatched:
                    self.office_sessions.finalize_source_write(
                        tenant_id=tenant_id,
                        source_key=src_key,
                        coord_id=coord_id,
                        state='definitively_failed',
                        last_error=str(exc)[:160],
                    )
                raise
        return receipt

    def commit_office_binary_write(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        descriptor_id: str,
        raw_bytes: bytes,
        save_mode: str,
        expected_version_token: Optional[str] = None,
        target_filename: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        pre_commit_fence: Optional[Callable[[], None]] = None,
        on_storage_dispatch: Optional[Callable[[], None]] = None,
        on_storage_outcome: Optional[Callable[[str, str, str], None]] = None,
        allow_native_patch: bool = False,
        override_request_digest: Optional[str] = None,
        extra_receipt_fields: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Commit an Office binary writeback (WOPI/ONLYOFFICE or Native OOXML Patch) with CAS + BP03R3 + Idempotency."""
        if save_mode not in ('in_place_overwrite', 'save_as_new_revision', 'save_as_copy'):
            raise PreviewContractError('office-invalid-save-mode', save_mode)
        action_name = {
            'in_place_overwrite': 'edit_in_place',
            'save_as_new_revision': 'save_as_new_revision',
            'save_as_copy': 'save_as_copy',
        }[save_mode]
        row, doc, source = self._load_authorized_descriptor(
            tenant_id=tenant_id,
            principal_id=principal_id,
            descriptor_id=descriptor_id,
            action=action_name,
        )
        app_id = row['app_id']
        scope_id = str(row['scope_id'])
        src_key = str(row['source_key'])
        before_version = str(row['source_version_token'])
        rep = doc['representation']
        edit_cap = doc.get('edit_capability') or {}
        patch_cap = doc.get('office_patch') if isinstance(doc.get('office_patch'), Mapping) else None

        # P1-02 & P1-11: Enforce fail-closed state, truncation, immutability, edit_mode & save_modes!
        if doc.get('_office_fail_closed_pending') or doc.get('_office_fail_closed_blocked'):
            raise PreviewForbiddenError('office-fail-closed-edit-blocked')
        if source.kind == 'delivery_revision' and save_mode == 'in_place_overwrite':
            raise PreviewMethodNotAllowedError('preview-immutable-delivery-cannot-overwrite-in-place')
        if save_mode == 'save_as_new_revision' and source.kind != 'delivery_revision':
            raise PreviewMethodNotAllowedError('preview-save-as-new-revision-requires-delivery-source')
        if doc.get('_source_truncated', rep.get('truncated')):
            raise PreviewPreconditionFailedError('preview-cannot-write-truncated-content', status_code=409)
        if allow_native_patch:
            if patch_cap is None:
                raise PreviewMethodNotAllowedError('office-native-patch-not-enabled')
            if save_mode not in (patch_cap.get('save_modes') or ()):
                raise PreviewForbiddenError('preview-save-mode-not-granted')
        else:
            if save_mode == 'in_place_overwrite' and edit_cap.get('edit_mode') != 'office_session':
                raise PreviewMethodNotAllowedError('office-descriptor-not-editable')
            if save_mode not in (edit_cap.get('save_modes') or ()):
                raise PreviewForbiddenError('preview-save-mode-not-granted')

        policy, _, _, _, _ = self.governance.resolve_effective_policy(tenant_id, app_id=app_id)
        max_bytes = min(policy.max_file_bytes, MAX_OFFICE_CALLBACK_BYTES)
        if allow_native_patch:
            max_bytes = min(max_bytes, OfficePatchLimits().max_output_bytes)
        if save_mode == 'in_place_overwrite' and source.kind == 'sandbox_file':
            max_bytes = min(max_bytes, SANDBOX_MAX_EDIT_BYTES)
        elif save_mode == 'save_as_new_revision':
            max_bytes = min(max_bytes, DELIVERY_MAX_BYTES)
        elif save_mode == 'save_as_copy' and source.kind == 'sandbox_file':
            max_bytes = min(max_bytes, SANDBOX_MAX_EDIT_BYTES)
        if len(raw_bytes) > max_bytes:
            raise PreviewContractError('office-write-exceeds-policy-limit')

        eff_filename = (target_filename or doc['filename']).strip() or doc['filename']
        if '/' in eff_filename or '\\' in eff_filename or eff_filename in ('.', '..') or any(ord(c) < 32 for c in eff_filename):
            raise PreviewContractError('office-invalid-target-filename', eff_filename)
        if save_mode == 'save_as_copy' and source.kind in ('cloud_fs', 'object_storage'):
            if not policy.allow_external_save_as:
                raise PreviewForbiddenError('preview-external-save-as-disabled')
            self._require_auth(
                tenant_id=tenant_id, principal_id=principal_id, action='export', source=source, app_id=app_id
            )
        new_det = detect_real_format(eff_filename, raw_bytes)
        if new_det.format not in WRITABLE_OFFICE_FORMATS or not new_det.safe_for_preview:
            raise PreviewForbiddenError(f'office-write-unsafe-or-invalid-format:{new_det.safety_reason or new_det.format}')
        if not policy.rule_for(new_det.format).allow_edit:
            raise PreviewForbiddenError('office-write-policy-disabled')
        if not allow_native_patch and not policy.office_engine.allow_office_edit:
            raise PreviewForbiddenError('office-write-policy-disabled')

        scan_outcome, scan_reason, _ = check_content_safety(
            raw_bytes, new_det.format, subject=f'office_write|{tenant_id}|{principal_id}|{src_key}'
        )
        if scan_outcome != 'passed':
            self.governance.append_audit(
                tenant_id=tenant_id,
                principal_id=principal_id,
                action='preview.office.write.rejected',
                source_kind=source.kind,
                source_ref=src_key,
                before_version=before_version,
                auth_decision='allowed',
                scan_decision=f'{scan_outcome}:{scan_reason}',
                outcome='blocked',
                detail={'save_mode': save_mode, 'format': new_det.format},
            )
            raise PreviewForbiddenError(f'office-write-bp03r3-blocked:{scan_reason}')

        if save_mode == 'in_place_overwrite' and not expected_version_token:
            raise PreviewPreconditionRequiredError('preview-overwrite-requires-expected-version')

        # P1-03: Governed atomic idempotency reservation (prevents duplicate writes on retries!)
        idem = (idempotency_key or f'office_{uuid4().hex}')[:128]
        req_digest = override_request_digest or hashlib.sha256(
            json.dumps(
                {
                    'descriptor_id': descriptor_id,
                    'save_mode': save_mode,
                    'target_filename': eff_filename,
                    'expected_version_token': expected_version_token,
                    'bytes_sha256': hashlib.sha256(raw_bytes).hexdigest(),
                },
                sort_keys=True,
                separators=(',', ':'),
            ).encode('utf-8')
        ).hexdigest()
        replayed, attempt_token = self._reserve_idempotency(
            tenant_id=tenant_id,
            principal_id=principal_id,
            scope_id=scope_id,
            idempotency_key=idem,
            request_digest=req_digest,
        )
        if replayed is not None:
            if on_storage_outcome is not None:
                on_storage_outcome(
                    'committed',
                    str(replayed.get('new_version_token') or replayed.get('version_token') or ''),
                    'idempotent-replay',
                )
            return replayed

        new_version_token = ''
        new_revision_id: Optional[str] = None
        target_source_obj = source
        raw_src_sha = str(doc.get('_raw_sha256') or rep['content_digest'])

        storage_dispatched = False
        try:
            # P0-06 & P1-01: Execute caller-provided lock/erasure fence right before storage side effect!
            if pre_commit_fence is not None:
                pre_commit_fence()

            if save_mode == 'in_place_overwrite':
                if expected_version_token != before_version:
                    raise PreviewPreconditionFailedError(
                        'preview-cas-version-mismatch', status_code=409, current_version_token=before_version
                    )
                # P0-07: Persist `dispatching` state BEFORE initiating external storage write!
                if on_storage_dispatch is not None:
                    on_storage_dispatch()
                    storage_dispatched = True
                if source.kind == 'object_storage':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    try:
                        w_res = self.object_storage.write_conditional(
                            conn,
                            source,
                            raw_bytes,
                            expected_version_token=expected_version_token,
                            create_only=False,
                            content_type=new_det.mime_type,
                        )
                    except StoragePreconditionRequiredError as exc:
                        raise PreviewPreconditionRequiredError(str(exc)) from exc
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=source.tenant_id,
                        connection_id=source.connection_id,
                        bucket=w_res.get('bucket') or source.bucket,
                        object_key=w_res.get('object_key') or source.object_key,
                        version_id=None,
                    )
                elif source.kind == 'cloud_fs':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    try:
                        w_res = self.cloud_fs.write_conditional(
                            conn,
                            source,
                            raw_bytes,
                            expected_version_token=expected_version_token,
                            create_only=False,
                            content_type=new_det.mime_type,
                        )
                    except StoragePreconditionRequiredError as exc:
                        raise PreviewPreconditionRequiredError(str(exc)) from exc
                    except StorageConflictError as exc:
                        raise PreviewPreconditionFailedError(exc.code, status_code=exc.status_code) from exc
                    new_version_token = str(w_res['version_token'])
                elif source.kind == 'sandbox_file':
                    if self._sandbox_writer is None:
                        raise PreviewForbiddenError('sandbox-writer-unavailable')
                    w_res = self._sandbox_writer(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=source.session_id,
                        path=source.path,
                        data=raw_bytes,
                        expected_version_token=expected_version_token,
                        create_only=False,
                    )
                    new_version_token = str(
                        w_res.get('version_token') or f'sbx:{hashlib.sha256(raw_bytes).hexdigest()[:32]}:{len(raw_bytes)}'
                    )
                else:
                    raise PreviewMethodNotAllowedError('preview-source-not-writable-in-place')

                self._invalidate_source_state(tenant_id, scope_id, src_key, new_version_token=new_version_token)

            elif save_mode == 'save_as_new_revision':
                if self._delivery_publisher is None:
                    raise PreviewForbiddenError('delivery-publisher-unavailable')
                pub_res = self._delivery_publisher(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    session_id=source.session_id,
                    filename=eff_filename,
                    data=raw_bytes,
                    idempotency_key=idem,
                    source_revision_id=source.revision_id,
                    source_sha256=raw_src_sha,
                    title=eff_filename,
                    description=f'Edited via Office engine from {source.revision_id or doc["filename"]}',
                )
                new_revision_id = str(pub_res['revision_id'])
                new_version_token = f'rev:{new_revision_id}:{hashlib.sha256(raw_bytes).hexdigest()[:24]}'
                target_source_obj = PreviewSource(
                    kind='delivery_revision',
                    session_id=source.session_id,
                    revision_id=new_revision_id,
                )

            else:
                if source.kind == 'sandbox_file':
                    if self._sandbox_writer is None:
                        raise PreviewForbiddenError('sandbox-writer-unavailable')
                    parent = str(PurePosixPath(source.path or '/').parent)
                    new_path = str(PurePosixPath(parent) / eff_filename)
                    target_source_obj = PreviewSource(kind='sandbox_file', session_id=source.session_id, path=new_path)
                    w_res = self._sandbox_writer(
                        tenant_id=tenant_id,
                        principal_id=principal_id,
                        session_id=source.session_id,
                        path=new_path,
                        data=raw_bytes,
                        expected_version_token=None,
                        create_only=True,
                    )
                    new_version_token = str(
                        w_res.get('version_token') or f'sbx:{hashlib.sha256(raw_bytes).hexdigest()[:32]}:{len(raw_bytes)}'
                    )
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                elif source.kind == 'cloud_fs':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    parent = str(PurePosixPath(source.relative_path or '').parent)
                    rel = eff_filename if parent in ('', '.') else f'{parent}/{eff_filename}'
                    target_source_obj = PreviewSource(
                        kind='cloud_fs', tenant_id=source.tenant_id, connection_id=source.connection_id, relative_path=rel
                    )
                    w_res = self.cloud_fs.write_conditional(
                        conn, target_source_obj, raw_bytes, expected_version_token=None, create_only=True, content_type=new_det.mime_type
                    )
                    new_version_token = str(w_res['version_token'])
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                elif source.kind == 'object_storage':
                    conn = self.governance.get_connection(tenant_id, source.connection_id or '')
                    parent = str(PurePosixPath(source.object_key or '').parent)
                    key = eff_filename if parent in ('', '.') else f'{parent}/{eff_filename}'
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=source.tenant_id,
                        connection_id=source.connection_id,
                        bucket=source.bucket,
                        object_key=key,
                    )
                    w_res = self.object_storage.write_conditional(
                        conn, target_source_obj, raw_bytes, expected_version_token=None, create_only=True, content_type=new_det.mime_type
                    )
                    new_version_token = str(w_res['version_token'])
                    target_source_obj = PreviewSource(
                        kind='object_storage',
                        tenant_id=source.tenant_id,
                        connection_id=source.connection_id,
                        bucket=w_res.get('bucket') or source.bucket,
                        object_key=w_res.get('object_key') or key,
                        version_id=None,
                    )
                    self._invalidate_source_state(
                        tenant_id,
                        _scope_id_for_source(target_source_obj, principal_id),
                        _source_key(target_source_obj),
                        new_version_token=new_version_token,
                    )
                else:
                    raise PreviewContractError('office-save-as-copy-unsupported-source')
        except (
            PreviewPreconditionFailedError,
            PreviewPreconditionRequiredError,
            PreviewForbiddenError,
            PreviewContractError,
            PreviewMethodNotAllowedError,
            PreviewNotFoundError,
            StorageConflictError,
            RuntimeError,
        ) as exc:
            # Deterministic pre-commit rejection (including OfficeEngineError lock/erasure fence) -> mark failed
            if isinstance(exc, RuntimeError) and type(exc).__name__ != 'OfficeEngineError':
                if on_storage_outcome is not None:
                    on_storage_outcome('outcome_unknown' if storage_dispatched else 'definitively_failed', '', str(exc)[:160])
                self._finalize_idempotency(
                    tenant_id=tenant_id,
                    principal_id=principal_id,
                    idempotency_key=idem,
                    attempt_token=attempt_token,
                    state='needs_reconciliation',
                )
                raise
            if on_storage_outcome is not None:
                on_storage_outcome('definitively_failed', '', str(exc)[:160])
            self._finalize_idempotency(
                tenant_id=tenant_id,
                principal_id=principal_id,
                idempotency_key=idem,
                attempt_token=attempt_token,
                state='failed',
            )
            raise
        except BaseException as exc:
            if on_storage_outcome is not None:
                on_storage_outcome('outcome_unknown' if storage_dispatched else 'definitively_failed', '', str(exc)[:160])
            self._finalize_idempotency(
                tenant_id=tenant_id,
                principal_id=principal_id,
                idempotency_key=idem,
                attempt_token=attempt_token,
                state='needs_reconciliation',
            )
            raise

        if on_storage_outcome is not None:
            on_storage_outcome('committed', new_version_token, '')

        # P1-C: Storage write already committed; refresh preview safely without ever leaving idempotency in_progress!
        # Never return the old/stale source descriptor_id if preview refresh fails.
        gen = int(row['session_generation'])
        raw_new_sha = hashlib.sha256(raw_bytes).hexdigest()
        fallback_etag = f'"{self.keys.derive_scope_hmac(tenant_id, scope_id, gen, f"etag|{new_version_token}|{raw_new_sha}")[:32]}"'
        new_descriptor_id: Optional[str] = None
        new_etag = fallback_etag
        final_version = new_version_token
        refresh_status = 'refreshed'
        preview_error: Optional[str] = None
        try:
            new_desc = self.resolve_preview(
                tenant_id=tenant_id,
                principal_id=principal_id,
                source_payload=target_source_obj.to_dict(),
                app_id=app_id,
            )
            new_descriptor_id = str(new_desc['descriptor_id'])
            final_version = str(new_desc['representation']['version_token'])
            new_etag = str(new_desc['representation']['etag'])
        except Exception as exc:
            refresh_status = 'unavailable'
            preview_error = str(exc)[:160]

        receipt = {
            'ok': True,
            'save_mode': save_mode,
            'descriptor_id': new_descriptor_id,
            'new_version_token': final_version,
            'new_etag': new_etag,
            'new_revision_id': new_revision_id,
            'preview_refresh_status': refresh_status,
            'preview_error': preview_error,
            **(dict(extra_receipt_fields) if extra_receipt_fields else {}),
        }
        self._finalize_idempotency(
            tenant_id=tenant_id,
            principal_id=principal_id,
            idempotency_key=idem,
            attempt_token=attempt_token,
            state='committed',
            receipt=receipt,
        )
        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=principal_id,
            action=f'preview.office.write.{save_mode}',
            source_kind=source.kind,
            source_ref=src_key,
            target_ref=_source_key(target_source_obj),
            before_version=before_version,
            after_version=final_version,
            auth_decision='allowed',
            scan_decision=f'{scan_outcome}:{scan_reason}',
            outcome='ok',
            detail={
                'format': new_det.format,
                'new_revision_id': new_revision_id,
                'preview_refresh_status': refresh_status,
            },
        )
        return receipt

    def list_pending_reconciliations(self, *, tenant_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 500))
        with self._lock:
            rows = self._db.execute(
                """
                SELECT tenant_id, principal_id, idempotency_key, scope_id, request_digest, state, created_at, updated_at
                FROM edit_idempotency
                WHERE tenant_id = ? AND state IN ('needs_reconciliation', 'in_progress')
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (tenant_id, safe_limit),
            ).fetchall()
        return [
            {
                'tenant_id': r['tenant_id'],
                'principal_id': r['principal_id'],
                'idempotency_key': r['idempotency_key'],
                'scope_id': r['scope_id'],
                'request_digest': r['request_digest'],
                'state': r['state'],
                'created_at': float(r['created_at']),
                'updated_at': float(r['updated_at']),
            }
            for r in rows
        ]

    def reconcile_edit_idempotency(
        self,
        *,
        tenant_id: str,
        target_principal_id: str,
        idempotency_key: str,
        resolution: str,
        actor_principal_id: str,
        reason: str = '',
        stale_in_progress_seconds: float = 300.0,
    ) -> Dict[str, Any]:
        """Explicit admin reconciliation for uncertain (`needs_reconciliation` / timed-out `in_progress`) edits."""
        if resolution not in ('mark_failed_retryable', 'mark_aborted'):
            raise PreviewContractError(f'preview-invalid-reconciliation-resolution:{resolution}')
        next_state = 'failed' if resolution == 'mark_failed_retryable' else 'aborted'
        now = time.time()
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                acquire_preview_advisory_locks(
                    self._db,
                    [('idempotency', (tenant_id, target_principal_id, idempotency_key))],
                    is_pg=(self._pg_conn is not None),
                )
                row = self._db.execute(
                    'SELECT scope_id, state, updated_at FROM edit_idempotency WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ?',
                    (tenant_id, target_principal_id, idempotency_key),
                ).fetchone()
                if row is None:
                    self._db.rollback()
                    raise PreviewNotFoundError('preview-idempotency-not-found')
                cur_state = str(row['state'])
                if cur_state == 'in_progress' and (now - float(row['updated_at'])) < float(stale_in_progress_seconds):
                    self._db.rollback()
                    raise PreviewPreconditionFailedError('preview-idempotency-still-active-in-progress', status_code=409)
                if cur_state not in ('needs_reconciliation', 'in_progress'):
                    self._db.rollback()
                    raise PreviewPreconditionFailedError(f'preview-idempotency-not-reconcilable:{cur_state}', status_code=409)
                cur = self._db.execute(
                    'UPDATE edit_idempotency SET state = ?, updated_at = ? WHERE tenant_id = ? AND principal_id = ? AND idempotency_key = ? AND state = ?',
                    (next_state, now, tenant_id, target_principal_id, idempotency_key, cur_state),
                )
                if cur.rowcount != 1:
                    self._db.rollback()
                    raise PreviewPreconditionFailedError('preview-idempotency-concurrent-state-change', status_code=409)
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise
        self.governance.append_audit(
            tenant_id=tenant_id,
            principal_id=actor_principal_id,
            action='preview.edit.reconciled',
            source_kind='idempotency',
            source_ref=idempotency_key,
            before_version=cur_state,
            after_version=next_state,
            auth_decision='allowed',
            outcome='ok',
            detail={'target_principal_id': target_principal_id, 'resolution': resolution, 'reason': str(reason or '')[:160]},
        )
        return {
            'ok': True,
            'tenant_id': tenant_id,
            'principal_id': target_principal_id,
            'idempotency_key': idempotency_key,
            'previous_state': cur_state,
            'state': next_state,
        }
