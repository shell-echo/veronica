"""Encrypted BP03R2 Document Annotations Store (SQLite WAL + PostgreSQL 18).

Zero mandatory external dependencies (Python 3.14+ stdlib only).

Security & concurrency invariants:
  - All annotation bodies & anchors are sealed per `(tenant_id, scope_id, generation)`
    via `SessionGenerationKeyStore.seal` using strict AAD binding:
    `annotation|{tenant_id}|{scope_id}|{generation}|{source_key}|{version_token}|{annotation_id}`.
    Destroying the generation key immediately renders all ciphertext unreadable (BP03R2).
  - Lock ordering strictly obeys `PreviewService._lock` -> DB transaction (`BEGIN IMMEDIATE`)
    -> optional PG `pg_advisory_xact_lock('veronica:scope:<tenant>:<scope>')`.
  - Every write transaction atomically verifies generation liveness (`not is_erased`),
    descriptor liveness (`invalidated = 0`), per-version 200-annotation cap, and CAS
    `WHERE version = ?` on PATCH/DELETE.
  - Strictly bound to `(tenant_id, scope_id, generation, source_key, version_token)` so
    file edits create a fresh `version_token` and cleanly isolate annotations.
"""

from __future__ import annotations

import hashlib
import json
import math
import struct
import threading
import time
from typing import Any, Dict, List, Mapping, Optional, Tuple
from uuid import uuid4

from veronica.adapters.preview_derived_store import SessionGenerationKeyStore
from veronica.preview_contract import (
    CURRENT_PREVIEW_SCHEMA_VERSION,
    PreviewContractError,
)

VALID_ANCHOR_KINDS: Tuple[str, ...] = ('document', 'page', 'line', 'cell')
VALID_ANNOTATION_STATES: Tuple[str, ...] = ('open', 'resolved')
MAX_ANNOTATIONS_PER_VERSION = 200
MAX_ANNOTATION_BODY_CHARS = 4000
MAX_ANCHOR_KEYS = 16
MAX_ANCHOR_JSON_BYTES = 2048


class AnnotationNotFoundError(FileNotFoundError):
    """Raised when an annotation does not exist in the authorized document version."""


class AnnotationForbiddenError(PermissionError):
    """Raised on authorization or erasure barrier denial."""


class AnnotationConflictError(ValueError):
    """Raised on CAS version conflict or per-version quota overflow (HTTP 409)."""

    def __init__(self, code: str, *, status_code: int = 409) -> None:
        self.code = code
        self.status_code = status_code
        super().__init__(code)


class AnnotationPreconditionRequiredError(ValueError):
    """Raised when CAS `expected_version` is required but omitted (HTTP 428)."""

    def __init__(self, code: str = 'annotation-expected-version-required') -> None:
        self.code = code
        self.status_code = 428
        super().__init__(code)


def _scope_advisory_lock_keys(tenant_id: str, scope_id: str) -> Tuple[int, int]:
    digest = hashlib.sha256(f'veronica:scope:{tenant_id}:{scope_id}'.encode('utf-8')).digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


def _sanitize_plain_text(raw: Any, *, allow_newlines: bool = True, max_len: int = MAX_ANNOTATION_BODY_CHARS) -> str:
    if not isinstance(raw, str):
        raise PreviewContractError('annotation-invalid-text')
    out_chars: List[str] = []
    for ch in raw:
        code = ord(ch)
        if code == 127:
            continue
        if code < 32:
            if allow_newlines and ch in ('\n', '\t'):
                out_chars.append(ch)
            elif ch == '\r':
                continue
            else:
                continue
        else:
            out_chars.append(ch)
    cleaned = ''.join(out_chars).strip()
    if len(cleaned) > max_len:
        raise PreviewContractError('annotation-body-too-long', str(max_len))
    return cleaned


def validate_annotation_body(raw: Any) -> str:
    cleaned = _sanitize_plain_text(raw, allow_newlines=True, max_len=MAX_ANNOTATION_BODY_CHARS)
    if not cleaned:
        raise PreviewContractError('annotation-body-empty')
    return cleaned


def validate_anchor_kind(raw: Any) -> str:
    if not isinstance(raw, str):
        raise PreviewContractError('annotation-invalid-anchor-kind')
    cleaned = raw.strip().lower()
    if cleaned not in VALID_ANCHOR_KINDS:
        raise PreviewContractError('annotation-unknown-anchor-kind', cleaned)
    return cleaned


def validate_annotation_anchor(anchor_kind: str, raw: Any) -> Dict[str, Any]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise PreviewContractError('annotation-anchor-must-be-object')
    if len(raw) > MAX_ANCHOR_KEYS:
        raise PreviewContractError('annotation-anchor-too-many-keys')
    clean: Dict[str, Any] = {}
    for k, v in raw.items():
        if not isinstance(k, str) or not k.strip() or len(k.strip()) > 48:
            raise PreviewContractError('annotation-anchor-invalid-key')
        ck = k.strip()
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in ck):
            raise PreviewContractError('annotation-anchor-invalid-key')
        if v is None or type(v) is bool:
            clean[ck] = v
        elif type(v) is int:
            clean[ck] = v
        elif isinstance(v, float):
            if not math.isfinite(v):
                raise PreviewContractError('annotation-anchor-invalid-number')
            clean[ck] = v
        elif isinstance(v, str):
            clean[ck] = _sanitize_plain_text(v, allow_newlines=False, max_len=256)
        else:
            raise PreviewContractError('annotation-anchor-unsupported-value-type', ck)
    encoded = json.dumps(clean, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    if len(encoded) > MAX_ANCHOR_JSON_BYTES:
        raise PreviewContractError('annotation-anchor-too-large')
    # Light semantic validation for structured anchor kinds when fields are supplied
    if anchor_kind == 'page' and 'page' in clean:
        if type(clean['page']) is not int or clean['page'] < 1 or clean['page'] > 50_000:
            raise PreviewContractError('annotation-anchor-invalid-page')
    if anchor_kind == 'line' and 'line' in clean:
        if type(clean['line']) is not int or clean['line'] < 1 or clean['line'] > 10_000_000:
            raise PreviewContractError('annotation-anchor-invalid-line')
    return clean


def _annotation_aad(
    tenant_id: str,
    scope_id: str,
    generation: int,
    source_key: str,
    version_token: str,
    annotation_id: str,
) -> bytes:
    return f'annotation|{tenant_id}|{scope_id}|{generation}|{source_key}|{version_token}|{annotation_id}'.encode('utf-8')


class PreviewAnnotationsStore:
    """Dual SQLite WAL / PostgreSQL 18 BP03R2-encrypted annotation store."""

    def __init__(
        self,
        db: Any,
        keys: SessionGenerationKeyStore,
        *,
        lock: threading.RLock,
        is_pg: bool = False,
    ) -> None:
        self._db = db
        self._keys = keys
        self._lock = lock
        self._is_pg = bool(is_pg)
        if not self._is_pg:
            self._init_sqlite_schema()

    def _init_sqlite_schema(self) -> None:
        with self._lock:
            with self._db:
                self._db.execute(
                    """
                    CREATE TABLE IF NOT EXISTS preview_annotations (
                        annotation_id TEXT PRIMARY KEY,
                        tenant_id TEXT NOT NULL,
                        scope_id TEXT NOT NULL,
                        generation INTEGER NOT NULL,
                        source_key TEXT NOT NULL,
                        version_token TEXT NOT NULL,
                        author_principal_id TEXT NOT NULL,
                        anchor_kind TEXT NOT NULL,
                        ciphertext_blob BLOB NOT NULL,
                        state TEXT NOT NULL DEFAULT 'open',
                        version INTEGER NOT NULL DEFAULT 1,
                        created_at REAL NOT NULL,
                        updated_at REAL NOT NULL,
                        resolved_by TEXT,
                        resolved_at REAL
                    )
                    """
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_preview_annotations_doc '
                    'ON preview_annotations (tenant_id, scope_id, generation, source_key, version_token, created_at ASC)'
                )
                self._db.execute(
                    'CREATE INDEX IF NOT EXISTS idx_preview_annotations_scope '
                    'ON preview_annotations (tenant_id, scope_id, generation)'
                )

    def _acquire_pg_scope_lock(self, tenant_id: str, scope_id: str) -> None:
        if self._is_pg:
            k1, k2 = _scope_advisory_lock_keys(tenant_id, scope_id)
            self._db.execute('SELECT pg_advisory_xact_lock(?, ?)', (k1, k2))

    def _assert_active_descriptor_in_tx(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        descriptor_id: str,
    ) -> None:
        if self._keys.is_erased(tenant_id, scope_id, generation):
            raise AnnotationForbiddenError('preview-scope-erased')
        drow = self._db.execute(
            'SELECT invalidated FROM preview_descriptors WHERE descriptor_id = ? AND tenant_id = ? AND scope_id = ? AND session_generation = ?',
            (descriptor_id, tenant_id, scope_id, int(generation)),
        ).fetchone()
        if drow is None or int(drow['invalidated']) != 0:
            raise AnnotationForbiddenError('preview-descriptor-unavailable')

    def _unseal_row(self, row: Any) -> Dict[str, Any]:
        tenant_id = str(row['tenant_id'])
        scope_id = str(row['scope_id'])
        generation = int(row['generation'])
        source_key = str(row['source_key'])
        version_token = str(row['version_token'])
        annotation_id = str(row['annotation_id'])
        aad = _annotation_aad(tenant_id, scope_id, generation, source_key, version_token, annotation_id)
        plain = self._keys.unseal(
            tenant_id,
            scope_id,
            generation,
            aad=aad,
            ciphertext=bytes(row['ciphertext_blob']),
        )
        payload = json.loads(plain.decode('utf-8'))
        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'annotation_id': annotation_id,
            'author_principal_id': str(row['author_principal_id']),
            'anchor_kind': str(row['anchor_kind']),
            'anchor': payload.get('anchor') if isinstance(payload.get('anchor'), dict) else {},
            'body': str(payload.get('body') or ''),
            'state': str(row['state']),
            'version': int(row['version']),
            'version_token': version_token,
            'created_at': float(row['created_at']),
            'updated_at': float(row['updated_at']),
            'resolved_by': str(row['resolved_by']) if row['resolved_by'] is not None else None,
            'resolved_at': float(row['resolved_at']) if row['resolved_at'] is not None else None,
        }

    def list_annotations(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        source_key: str,
        version_token: str,
    ) -> List[Dict[str, Any]]:
        if self._keys.is_erased(tenant_id, scope_id, generation):
            raise AnnotationForbiddenError('preview-scope-erased')
        with self._lock:
            rows = self._db.execute(
                """
                SELECT * FROM preview_annotations
                WHERE tenant_id = ? AND scope_id = ? AND generation = ?
                  AND source_key = ? AND version_token = ?
                ORDER BY created_at ASC, annotation_id ASC
                """,
                (tenant_id, scope_id, int(generation), source_key, version_token),
            ).fetchall()
        out: List[Dict[str, Any]] = []
        for row in rows:
            try:
                out.append(self._unseal_row(row))
            except PermissionError:
                # Generation key destroyed concurrently -> fail closed
                raise AnnotationForbiddenError('preview-scope-erased')
        return out

    def create_annotation(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        descriptor_id: str,
        source_key: str,
        version_token: str,
        author_principal_id: str,
        anchor_kind: str,
        anchor: Optional[Mapping[str, Any]],
        body: str,
    ) -> Dict[str, Any]:
        clean_kind = validate_anchor_kind(anchor_kind)
        clean_anchor = validate_annotation_anchor(clean_kind, anchor)
        clean_body = validate_annotation_body(body)
        annotation_id = 'pann_' + uuid4().hex
        now = time.time()
        aad = _annotation_aad(tenant_id, scope_id, int(generation), source_key, version_token, annotation_id)
        plaintext = json.dumps(
            {'anchor': clean_anchor, 'body': clean_body},
            sort_keys=True,
            separators=(',', ':'),
            ensure_ascii=False,
        ).encode('utf-8')

        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                self._acquire_pg_scope_lock(tenant_id, scope_id)
                self._assert_active_descriptor_in_tx(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=int(generation),
                    descriptor_id=descriptor_id,
                )
                cnt = int(
                    self._db.execute(
                        """
                        SELECT COUNT(*) FROM preview_annotations
                        WHERE tenant_id = ? AND scope_id = ? AND generation = ?
                          AND source_key = ? AND version_token = ?
                        """,
                        (tenant_id, scope_id, int(generation), source_key, version_token),
                    ).fetchone()[0]
                )
                if cnt >= MAX_ANNOTATIONS_PER_VERSION:
                    self._db.rollback()
                    raise AnnotationConflictError('annotation-limit-exceeded', status_code=409)

                ciphertext = self._keys.seal(
                    tenant_id,
                    scope_id,
                    int(generation),
                    aad=aad,
                    plaintext=plaintext,
                )
                self._db.execute(
                    """
                    INSERT INTO preview_annotations (
                        annotation_id, tenant_id, scope_id, generation, source_key, version_token,
                        author_principal_id, anchor_kind, ciphertext_blob, state, version,
                        created_at, updated_at, resolved_by, resolved_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', 1, ?, ?, NULL, NULL)
                    """,
                    (
                        annotation_id,
                        tenant_id,
                        scope_id,
                        int(generation),
                        source_key,
                        version_token,
                        author_principal_id,
                        clean_kind,
                        ciphertext,
                        now,
                        now,
                    ),
                )
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'annotation_id': annotation_id,
            'author_principal_id': author_principal_id,
            'anchor_kind': clean_kind,
            'anchor': clean_anchor,
            'body': clean_body,
            'state': 'open',
            'version': 1,
            'version_token': version_token,
            'created_at': now,
            'updated_at': now,
            'resolved_by': None,
            'resolved_at': None,
        }

    def patch_annotation(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        descriptor_id: str,
        source_key: str,
        version_token: str,
        annotation_id: str,
        caller_principal_id: str,
        expected_version: Any,
        new_body: Optional[Any] = None,
        new_state: Optional[Any] = None,
        has_body: bool = False,
        has_state: bool = False,
    ) -> Dict[str, Any]:
        if expected_version is None:
            raise AnnotationPreconditionRequiredError('annotation-expected-version-required')
        if type(expected_version) is not int or expected_version < 1:
            raise PreviewContractError('annotation-invalid-expected-version')
        if not has_body and not has_state:
            raise PreviewContractError('annotation-empty-patch')

        clean_body: Optional[str] = None
        if has_body:
            clean_body = validate_annotation_body(new_body)

        clean_state: Optional[str] = None
        if has_state:
            if not isinstance(new_state, str) or new_state.strip().lower() not in VALID_ANNOTATION_STATES:
                raise PreviewContractError('annotation-invalid-state')
            clean_state = new_state.strip().lower()

        now = time.time()
        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                self._acquire_pg_scope_lock(tenant_id, scope_id)
                self._assert_active_descriptor_in_tx(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=int(generation),
                    descriptor_id=descriptor_id,
                )
                row = self._db.execute(
                    """
                    SELECT * FROM preview_annotations
                    WHERE annotation_id = ? AND tenant_id = ? AND scope_id = ?
                      AND generation = ? AND source_key = ? AND version_token = ?
                    """,
                    (annotation_id, tenant_id, scope_id, int(generation), source_key, version_token),
                ).fetchone()
                if row is None:
                    self._db.rollback()
                    raise AnnotationNotFoundError('annotation-not-found')

                author_id = str(row['author_principal_id'])
                if has_body and author_id != caller_principal_id:
                    self._db.rollback()
                    raise AnnotationForbiddenError('annotation-body-edit-author-only')

                if int(row['version']) != expected_version:
                    self._db.rollback()
                    raise AnnotationConflictError('annotation-version-conflict', status_code=409)

                current_doc = self._unseal_row(row)
                final_anchor = current_doc['anchor']
                final_body = clean_body if has_body and clean_body is not None else current_doc['body']
                final_state = clean_state if has_state and clean_state is not None else str(row['state'])

                if has_state:
                    if final_state == 'resolved':
                        resolved_by: Optional[str] = caller_principal_id
                        resolved_at: Optional[float] = now
                    else:
                        resolved_by = None
                        resolved_at = None
                else:
                    resolved_by = str(row['resolved_by']) if row['resolved_by'] is not None else None
                    resolved_at = float(row['resolved_at']) if row['resolved_at'] is not None else None

                if has_body:
                    aad = _annotation_aad(tenant_id, scope_id, int(generation), source_key, version_token, annotation_id)
                    plaintext = json.dumps(
                        {'anchor': final_anchor, 'body': final_body},
                        sort_keys=True,
                        separators=(',', ':'),
                        ensure_ascii=False,
                    ).encode('utf-8')
                    next_ciphertext = self._keys.seal(
                        tenant_id,
                        scope_id,
                        int(generation),
                        aad=aad,
                        plaintext=plaintext,
                    )
                else:
                    next_ciphertext = bytes(row['ciphertext_blob'])

                cur = self._db.execute(
                    """
                    UPDATE preview_annotations
                    SET ciphertext_blob = ?, state = ?, version = version + 1,
                        updated_at = ?, resolved_by = ?, resolved_at = ?
                    WHERE annotation_id = ? AND tenant_id = ? AND scope_id = ?
                      AND generation = ? AND source_key = ? AND version_token = ?
                      AND version = ?
                    """,
                    (
                        next_ciphertext,
                        final_state,
                        now,
                        resolved_by,
                        resolved_at,
                        annotation_id,
                        tenant_id,
                        scope_id,
                        int(generation),
                        source_key,
                        version_token,
                        expected_version,
                    ),
                )
                if cur.rowcount != 1:
                    self._db.rollback()
                    raise AnnotationConflictError('annotation-version-conflict', status_code=409)
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

        return {
            'schema_version': CURRENT_PREVIEW_SCHEMA_VERSION,
            'annotation_id': annotation_id,
            'author_principal_id': author_id,
            'anchor_kind': str(row['anchor_kind']),
            'anchor': final_anchor,
            'body': final_body,
            'state': final_state,
            'version': expected_version + 1,
            'version_token': version_token,
            'created_at': float(row['created_at']),
            'updated_at': now,
            'resolved_by': resolved_by,
            'resolved_at': resolved_at,
        }

    def delete_annotation(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        descriptor_id: str,
        source_key: str,
        version_token: str,
        annotation_id: str,
        caller_principal_id: str,
        is_admin: bool = False,
        expected_version: Optional[Any] = None,
    ) -> Dict[str, Any]:
        if expected_version is not None:
            if type(expected_version) is not int or expected_version < 1:
                raise PreviewContractError('annotation-invalid-expected-version')

        with self._lock:
            self._db.execute('BEGIN IMMEDIATE')
            try:
                self._acquire_pg_scope_lock(tenant_id, scope_id)
                self._assert_active_descriptor_in_tx(
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=int(generation),
                    descriptor_id=descriptor_id,
                )
                row = self._db.execute(
                    """
                    SELECT author_principal_id, version FROM preview_annotations
                    WHERE annotation_id = ? AND tenant_id = ? AND scope_id = ?
                      AND generation = ? AND source_key = ? AND version_token = ?
                    """,
                    (annotation_id, tenant_id, scope_id, int(generation), source_key, version_token),
                ).fetchone()
                if row is None:
                    self._db.rollback()
                    raise AnnotationNotFoundError('annotation-not-found')
                if not is_admin and str(row['author_principal_id']) != caller_principal_id:
                    self._db.rollback()
                    raise AnnotationForbiddenError('annotation-delete-forbidden')
                if expected_version is not None:
                    cur = self._db.execute(
                        """
                        DELETE FROM preview_annotations
                        WHERE annotation_id = ? AND tenant_id = ? AND scope_id = ?
                          AND generation = ? AND source_key = ? AND version_token = ?
                          AND version = ?
                        """,
                        (
                            annotation_id,
                            tenant_id,
                            scope_id,
                            int(generation),
                            source_key,
                            version_token,
                            expected_version,
                        ),
                    )
                    if cur.rowcount != 1:
                        self._db.rollback()
                        raise AnnotationConflictError('annotation-version-conflict', status_code=409)
                else:
                    self._db.execute(
                        """
                        DELETE FROM preview_annotations
                        WHERE annotation_id = ? AND tenant_id = ? AND scope_id = ?
                          AND generation = ? AND source_key = ? AND version_token = ?
                        """,
                        (annotation_id, tenant_id, scope_id, int(generation), source_key, version_token),
                    )
                self._db.commit()
            except BaseException:
                if self._db.in_transaction:
                    self._db.rollback()
                raise

        return {'ok': True, 'deleted': True, 'annotation_id': annotation_id}

    def purge_scope(self, tenant_id: str, scope_id: str, erased_generation: int) -> int:
        """Delete all annotation rows for an erased scope/generation (called inside BP03R2 cleanup)."""
        with self._lock:
            with self._db:
                cur = self._db.execute(
                    'DELETE FROM preview_annotations WHERE tenant_id = ? AND scope_id = ? AND generation <= ?',
                    (tenant_id, scope_id, int(erased_generation)),
                )
                return int(cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else 0)
