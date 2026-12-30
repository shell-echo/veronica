"""Governed multi-artifact ZIP bundle builder (pure Python stdlib, zero external deps).

Security & governance invariants:
- Reuses `runtime.session_artifacts()` active-branch catalog + full `ArtifactDelivery.resolve()`
  r36 authority verification for every requested `revision_id`.
- Enforces bounded concurrency, item count (1..32), per-file (16 MiB), uncompressed input
  (32 MiB), and output archive size (36 MiB) limits.
- Neutralizes zip-slip paths, control characters, Windows reserved names, and archive collisions.
- `manifest.json` omits `tenant_id`, `principal_id`, `session_id`, `revision_id`, and internal paths.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import PurePosixPath
import re
import threading
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
import zipfile

MAX_BUNDLE_ITEMS = 32
MAX_SINGLE_FILE_BYTES = 16 * 1024 * 1024
MAX_TOTAL_UNCOMPRESSED_BYTES = 32 * 1024 * 1024
MAX_OUTPUT_ZIP_BYTES = 36 * 1024 * 1024
MAX_COMPANION_TEXT_BYTES = 64 * 1024

REVISION_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$')
BUNDLE_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')
COMPANION_ALLOWED_SUFFIXES = frozenset(('.txt', '.md', '.json'))
WINDOWS_RESERVED_STEMS = frozenset(
    {
        'CON', 'PRN', 'AUX', 'NUL',
        *(f'COM{i}' for i in range(1, 10)),
        *(f'LPT{i}' for i in range(1, 10)),
    }
)
FIXED_ZIP_DATE_TIME = (2025, 1, 1, 0, 0, 0)

_BUNDLE_CONCURRENCY_SEM = threading.Semaphore(4)


class ArtifactBundleError(Exception):
    def __init__(self, status_code: int, code: str) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code


@dataclass(frozen=True)
class BuiltArtifactBundle:
    filename: str
    zip_bytes: bytes
    item_count: int
    sha256: str


def sanitize_archive_filename(raw_name: str, *, fallback_stem: str = 'artifact') -> str:
    """Flatten to a safe single-segment archive filename immune to zip-slip and reserved names."""
    base = raw_name.replace('\\', '/').rsplit('/', 1)[-1]
    cleaned = re.sub(r'[^A-Za-z0-9._-]+', '_', base).strip('._')
    if not cleaned:
        cleaned = fallback_stem
    # Collapse consecutive dots to prevent `..`
    while '..' in cleaned:
        cleaned = cleaned.replace('..', '.')
    p = PurePosixPath(cleaned)
    first_seg = cleaned.split('.', 1)[0]
    if first_seg.upper() in WINDOWS_RESERVED_STEMS:
        cleaned = f'file_{cleaned}'
        p = PurePosixPath(cleaned)
    stem = p.stem or fallback_stem
    suffix = p.suffix[:16] if p.suffix else ''
    if stem.upper() in WINDOWS_RESERVED_STEMS:
        stem = f'file_{stem}'
    stem = stem[:80].rstrip('.') or fallback_stem
    return f'{stem}{suffix}'


def _dedupe_archive_name(candidate: str, used_lower: set[str]) -> str:
    if candidate.lower() not in used_lower:
        used_lower.add(candidate.lower())
        return candidate
    p = PurePosixPath(candidate)
    stem = p.stem or 'artifact'
    suffix = p.suffix
    idx = 2
    while True:
        alt = f'{stem}-{idx}{suffix}'
        if alt.lower() not in used_lower:
            used_lower.add(alt.lower())
            return alt
        idx += 1


def build_governed_artifact_bundle(
    runtime: Any,
    *,
    caller_tenant: str,
    caller_principal: str,
    target_tenant: str,
    session_id: str,
    payload: Mapping[str, Any],
) -> BuiltArtifactBundle:
    """Validate request, resolve verified active-branch artifacts, and pack a safe ZIP archive."""
    raw_revs = payload.get('revision_ids')
    if not isinstance(raw_revs, list) or not (1 <= len(raw_revs) <= MAX_BUNDLE_ITEMS):
        raise ArtifactBundleError(400, 'artifact-bundle-invalid-revision-ids')
    revision_ids: List[str] = []
    seen_revs: set[str] = set()
    for item in raw_revs:
        if not isinstance(item, str) or '..' in item or not REVISION_ID_RE.match(item.strip()):
            raise ArtifactBundleError(400, 'artifact-bundle-invalid-revision-id')
        clean = item.strip()
        if clean in seen_revs:
            raise ArtifactBundleError(400, 'artifact-bundle-duplicate-revision-id')
        seen_revs.add(clean)
        revision_ids.append(clean)

    raw_name = payload.get('bundle_name')
    if raw_name is None or raw_name == '':
        bundle_name = 'artifacts-bundle'
    elif isinstance(raw_name, str) and '..' not in raw_name and BUNDLE_NAME_RE.match(raw_name.strip()):
        bundle_name = raw_name.strip()
        if bundle_name.lower().endswith('.zip'):
            bundle_name = bundle_name[:-4] or 'artifacts-bundle'
    else:
        raise ArtifactBundleError(400, 'artifact-bundle-invalid-bundle-name')

    include_manifest = payload.get('include_manifest', True)
    if type(include_manifest) is not bool:
        raise ArtifactBundleError(400, 'artifact-bundle-invalid-include-manifest')

    companion_text = payload.get('companion_text')
    companion_bytes: Optional[bytes] = None
    companion_filename = 'caption.txt'
    if companion_text is not None:
        if not isinstance(companion_text, str):
            raise ArtifactBundleError(400, 'artifact-bundle-invalid-companion-text')
        companion_bytes = companion_text.encode('utf-8')
        if len(companion_bytes) > MAX_COMPANION_TEXT_BYTES:
            raise ArtifactBundleError(413, 'artifact-bundle-companion-text-too-large')
        raw_cf = payload.get('companion_filename')
        if raw_cf is not None and raw_cf != '':
            if not isinstance(raw_cf, str):
                raise ArtifactBundleError(400, 'artifact-bundle-invalid-companion-filename')
            sanitized_cf = sanitize_archive_filename(raw_cf, fallback_stem='caption')
            if PurePosixPath(sanitized_cf).suffix.lower() not in COMPANION_ALLOWED_SUFFIXES:
                raise ArtifactBundleError(400, 'artifact-bundle-unsupported-companion-suffix')
            if sanitized_cf.lower() == 'manifest.json':
                raise ArtifactBundleError(400, 'artifact-bundle-reserved-companion-filename')
            companion_filename = sanitized_cf

    acquired = _BUNDLE_CONCURRENCY_SEM.acquire(timeout=10.0)
    if not acquired:
        raise ArtifactBundleError(429, 'artifact-bundle-busy')
    try:
        # Step 1: Verify caller auth + active-branch catalog via authoritative `session_artifacts`
        catalog_res = runtime.session_artifacts(caller_tenant, caller_principal, target_tenant, session_id)
        catalog_rows = catalog_res.get('artifacts') if isinstance(catalog_res, dict) else []
        by_rev: Dict[str, Dict[str, Any]] = {}
        for row in catalog_rows or ():
            if isinstance(row, dict) and isinstance(row.get('revision_id'), str):
                by_rev[row['revision_id']] = row

        resolved_entries: List[Tuple[Dict[str, Any], bytes]] = []
        total_uncompressed = len(companion_bytes) if companion_bytes is not None else 0

        for rev in revision_ids:
            cat_row = by_rev.get(rev)
            if cat_row is None or cat_row.get('status') != 'available':
                raise ArtifactBundleError(404, f'artifact-bundle-revision-unavailable:{rev}')
            # Step 2: Re-verify and read bytes through authoritative `session_artifacts(..., action='content')`
            meta, raw_bytes = runtime.session_artifacts(
                caller_tenant, caller_principal, target_tenant, session_id, revision=rev, action='content'
            )
            if not isinstance(raw_bytes, (bytes, bytearray)):
                raise ArtifactBundleError(500, 'artifact-bundle-invalid-bytes')
            data = bytes(raw_bytes)
            if len(data) > MAX_SINGLE_FILE_BYTES:
                raise ArtifactBundleError(413, 'artifact-bundle-file-too-large')
            total_uncompressed += len(data)
            if total_uncompressed > MAX_TOTAL_UNCOMPRESSED_BYTES:
                raise ArtifactBundleError(413, 'artifact-bundle-total-size-exceeded')
            resolved_entries.append((meta, data))

        used_names: set[str] = set()
        if include_manifest:
            used_names.add('manifest.json')
        if companion_bytes is not None:
            companion_filename = _dedupe_archive_name(companion_filename, used_names)

        buf = io.BytesIO()
        manifest_items: List[Dict[str, Any]] = []
        with zipfile.ZipFile(buf, mode='w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for idx, (meta, data) in enumerate(resolved_entries, 1):
                orig_name = str(meta.get('filename') or f'artifact-{idx}')
                safe_name = _dedupe_archive_name(
                    sanitize_archive_filename(orig_name, fallback_stem=f'artifact-{idx}'),
                    used_names,
                )
                zi = zipfile.ZipInfo(filename=safe_name, date_time=FIXED_ZIP_DATE_TIME)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o100644 << 16
                zf.writestr(zi, data)
                manifest_items.append(
                    {
                        'archive_name': safe_name,
                        'media_type': str(meta.get('media_type') or 'application/octet-stream'),
                        'byte_length': len(data),
                        'sha256': str(meta.get('sha256') or hashlib.sha256(data).hexdigest()),
                    }
                )

            if companion_bytes is not None:
                zi_c = zipfile.ZipInfo(filename=companion_filename, date_time=FIXED_ZIP_DATE_TIME)
                zi_c.compress_type = zipfile.ZIP_DEFLATED
                zi_c.external_attr = 0o100644 << 16
                zf.writestr(zi_c, companion_bytes)

            if include_manifest:
                manifest_doc = {
                    'format': 'veronica-artifact-bundle-v1',
                    'bundle_name': bundle_name,
                    'item_count': len(manifest_items),
                    'companion_filename': companion_filename if companion_bytes is not None else None,
                    'items': manifest_items,
                }
                manifest_bytes = json.dumps(
                    manifest_doc, sort_keys=True, indent=2, ensure_ascii=False
                ).encode('utf-8')
                zi_m = zipfile.ZipInfo(filename='manifest.json', date_time=FIXED_ZIP_DATE_TIME)
                zi_m.compress_type = zipfile.ZIP_DEFLATED
                zi_m.external_attr = 0o100644 << 16
                zf.writestr(zi_m, manifest_bytes)

        out_bytes = buf.getvalue()
        if len(out_bytes) > MAX_OUTPUT_ZIP_BYTES:
            raise ArtifactBundleError(413, 'artifact-bundle-output-too-large')
        return BuiltArtifactBundle(
            filename=f'{bundle_name}.zip',
            zip_bytes=out_bytes,
            item_count=len(manifest_items),
            sha256=hashlib.sha256(out_bytes).hexdigest(),
        )
    finally:
        _BUNDLE_CONCURRENCY_SEM.release()
