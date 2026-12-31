"""Boundary 3: Isolated Document Conversion & Media Probing Service + Private Dispatcher.

Zero external dependencies (Python 3.14+ stdlib only).

Security & isolation architecture:
  - Communicates with Veronica Control Plane via Sig v2 (`InterserviceAuthVerifier` +
    `NonceStorePort`), binding action, job_id, tenant_id, session_id, source_version,
    attempt, expires_at, policy_version, and input SHA-256 digest.
  - Service identity NEVER substitutes for user operation authorization.
  - Every task executes inside an ephemeral per-task workspace with dedicated `HOME`,
    dedicated LibreOffice `UserInstallation` profile, clean environment (zero credentials),
    new process group (`start_new_session=True`), rlimits, and guaranteed process-group
    reaping (`os.killpg`) on timeout, cancellation, or parent exit.
  - Process exit code 0 is treated strictly as an execution observation; all outputs are
    independently validated for type, magic bytes, count, byte size, and manifest ownership.
  - Supports two honest runtime modes:
      * `isolated_full`: uses `soffice` + `pdftoppm` + `ffprobe` (with `-protocol_whitelist file,pipe`).
      * `minimal_local`: zero external binaries required; safely extracts XLSX/ODS sheets,
        DOCX/PPTX/ODT/ODP outlines & pages, image dimensions, and container metadata, while
        explicitly declaring `capability_mode="minimal_local"` and `degraded_reason`.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import signal
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib import error as urlerror
from urllib import parse as urlparse
from uuid import uuid4

from veronica.adapters.signature_boundary import InMemoryNonceStore, NonceStorePort
from veronica.multi_process_topology import InterserviceAuthVerifier
from veronica.preview_formats import (
    detect_real_format,
    detect_real_format_from_header,
    extract_office_document_pages,
    inspect_image_header,
    parse_ods_workbook,
    parse_xlsx_workbook,
    validate_png_bytes,
)

CONVERTER_VERSION = 'veronica-preview-worker-1.2'
MAX_OUTPUT_IMAGE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_OUTPUT_BYTES = 48 * 1024 * 1024
MAX_WORKER_INPUT_BYTES = int(os.environ.get('VERONICA_WORKER_MAX_INPUT_BYTES', str(256 * 1024 * 1024)))
MAX_WORKER_STAGE_TOTAL_BYTES = int(os.environ.get('VERONICA_WORKER_MAX_STAGE_TOTAL_BYTES', str(512 * 1024 * 1024)))
MAX_SUBPROCESS_PIPE_BYTES = 2 * 1024 * 1024
DEFAULT_TASK_TIMEOUT_SECONDS = 25.0
CANCEL_TOMBSTONE_TTL_SECONDS = 120.0
WORKER_STAGE_TTL_SECONDS = 300.0
MIN_FREE_DISK_BYTES = 64 * 1024 * 1024

# Strict VPWG01 binary page-window framing constants
VPWG01_MAGIC = b'VPWG01'
MAX_VPWG_MANIFEST_BYTES = 1 * 1024 * 1024
MAX_VPWG_WINDOW_PAGES = 16
MAX_VPWG_PAGE_TEXT_BYTES = 128 * 1024
MAX_VPWG_WINDOW_TEXT_BYTES = 512 * 1024
ALLOWED_RENDER_DPIS = frozenset((48, 144))
_SAFE_RENDERED_PNG_ANCILLARY = frozenset(((b'pHYs', 9), (b'sRGB', 1), (b'gAMA', 4), (b'cHRM', 32)))


def _canonicalize_rendered_png(raw_png: bytes) -> Optional[bytes]:
    """Strip non-visual metadata chunks (e.g. macOS ImageIO `eXIf`/`tEXt`) after CRC verification.

    Keeps only structural & colorimetric chunks accepted by BP03R3's strict `valid_image` gate.
    """
    import zlib as _zlib
    if not raw_png.startswith(b'\x89PNG\r\n\x1a\n'):
        return None
    out = bytearray(raw_png[:8])
    offset = 8
    saw_idat = False
    for i in range(4096):
        if offset + 12 > len(raw_png):
            return None
        n = int.from_bytes(raw_png[offset:offset + 4], 'big')
        tag = raw_png[offset + 4:offset + 8]
        payload = raw_png[offset + 8:offset + 8 + n]
        end = offset + 12 + n
        if end > len(raw_png):
            return None
        crc = int.from_bytes(raw_png[end - 4:end], 'big')
        if (_zlib.crc32(tag + payload) & 0xFFFFFFFF) != crc:
            return None
        if i == 0:
            if tag != b'IHDR' or n != 13:
                return None
            out.extend(raw_png[offset:end])
        elif tag == b'IDAT':
            saw_idat = True
            out.extend(raw_png[offset:end])
        elif tag == b'IEND':
            if n != 0 or end != len(raw_png) or not saw_idat:
                return None
            out.extend(raw_png[offset:end])
            return bytes(out)
        elif not saw_idat and (tag, n) in _SAFE_RENDERED_PNG_ANCILLARY:
            out.extend(raw_png[offset:end])
        # Non-visual metadata chunks (eXIf, tEXt, iTXt, zTXt, tIME, etc.) are intentionally dropped
        offset = end
    return None


def _check_free_disk_bytes(directory: Path, required_bytes: int) -> None:
    st = os.statvfs(str(directory))
    avail = int(st.f_bavail) * int(st.f_frsize)
    if avail < required_bytes + MIN_FREE_DISK_BYTES:
        raise OSError('worker-insufficient-tmp-space')


class _WorkerDiskBudget:
    """Atomic in-process disk reservation counter preventing concurrent uploads from exhausting tmpfs."""

    def __init__(
        self,
        max_bytes: int = int(os.environ.get('VERONICA_WORKER_DISK_BUDGET_BYTES', str(1024 * 1024 * 1024))),
    ) -> None:
        self._max = max(int(max_bytes), MAX_WORKER_INPUT_BYTES * 2 + 64 * 1024 * 1024)
        self._lock = threading.Lock()
        self._reserved = 0

    def reserve(self, directory: Path, needed_bytes: int) -> bool:
        if needed_bytes <= 0:
            return True
        with self._lock:
            if self._reserved + needed_bytes > self._max:
                return False
            try:
                _check_free_disk_bytes(directory, self._reserved + needed_bytes)
            except OSError:
                return False
            self._reserved += needed_bytes
            return True

    def release(self, amount: int) -> None:
        if amount <= 0:
            return
        with self._lock:
            self._reserved = max(0, self._reserved - amount)


def _read_exact_bounded(read_fn: Callable[[int], bytes], n: int, *, code: str = 'vpwg-truncated-stream') -> bytes:
    out = bytearray()
    while len(out) < n:
        piece = read_fn(min(65536, n - len(out)))
        if not piece:
            raise PermissionError(code)
        out.extend(piece)
    return bytes(out)


def encode_vpwg_frame(manifest: Mapping[str, Any], page_pngs: Sequence[bytes]) -> bytes:
    """Encode validated page images into zero-base64 `VPWG01` framed binary stream."""
    m_raw = json.dumps(dict(manifest), sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    if len(m_raw) > MAX_VPWG_MANIFEST_BYTES:
        raise ValueError('vpwg-manifest-too-large')
    pages_meta = manifest.get('pages') or []
    if len(pages_meta) != len(page_pngs) or len(page_pngs) > MAX_VPWG_WINDOW_PAGES:
        raise ValueError('vpwg-page-count-mismatch')
    out = bytearray()
    out.extend(VPWG01_MAGIC)
    out.extend(len(m_raw).to_bytes(4, 'big'))
    out.extend(m_raw)
    total_img = 0
    for png in page_pngs:
        if len(png) > MAX_OUTPUT_IMAGE_BYTES:
            raise ValueError('vpwg-page-too-large')
        total_img += len(png)
        if total_img > MAX_TOTAL_OUTPUT_BYTES:
            raise ValueError('vpwg-window-too-large')
        out.extend(png)
    return bytes(out)


def decode_vpwg_frame_stream(
    read_fn: Callable[[int], bytes],
    *,
    expected_job_id: str,
    expected_tenant_id: str,
    expected_attempt: int,
    expected_policy_version: int,
    expected_input_sha256: str,
    expected_pages: Sequence[int],
    expected_dpi: Optional[int] = None,
) -> Tuple[Dict[str, Any], List[Tuple[int, bytes, Dict[str, Any]]]]:
    """Decode & strictly validate a `VPWG01` frame stream with zero trailing bytes."""
    magic = _read_exact_bounded(read_fn, 6, code='vpwg-invalid-magic')
    if magic != VPWG01_MAGIC:
        raise PermissionError('vpwg-invalid-magic')
    mlen = int.from_bytes(_read_exact_bounded(read_fn, 4, code='vpwg-manifest-len-missing'), 'big')
    if mlen <= 0 or mlen > MAX_VPWG_MANIFEST_BYTES:
        raise PermissionError('vpwg-manifest-len-out-of-bounds')
    m_raw = _read_exact_bounded(read_fn, mlen, code='vpwg-manifest-truncated')
    try:
        manifest = json.loads(m_raw.decode('utf-8'), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
    except Exception as exc:
        raise PermissionError('vpwg-manifest-invalid-json') from exc
    if not isinstance(manifest, dict):
        raise PermissionError('vpwg-manifest-must-be-object')
    res_attempt = manifest.get('attempt')
    res_pv = manifest.get('policy_version')
    res_dpi = manifest.get('dpi')
    if (
        manifest.get('job_id') != expected_job_id
        or manifest.get('tenant_id') != expected_tenant_id
        or type(res_attempt) is not int
        or res_attempt != expected_attempt
        or type(res_pv) is not int
        or res_pv != expected_policy_version
        or manifest.get('input_sha256') != expected_input_sha256
        or (expected_dpi is not None and (type(res_dpi) is not int or res_dpi != int(expected_dpi)))
    ):
        raise PermissionError('vpwg-manifest-ownership-mismatch')
    pages_meta = manifest.get('pages')
    if not isinstance(pages_meta, list) or len(pages_meta) > MAX_VPWG_WINDOW_PAGES:
        raise PermissionError('vpwg-invalid-pages-list')
    seen_pages: List[int] = []
    total_img = 0
    total_txt = 0
    for pm in pages_meta:
        if not isinstance(pm, dict):
            raise PermissionError('vpwg-invalid-page-entry')
        pno = pm.get('page')
        blen = pm.get('byte_len')
        w = pm.get('width', 0)
        h = pm.get('height', 0)
        sha = pm.get('sha256')
        if type(pno) is not int or pno < 1 or type(blen) is not int or blen <= 0 or blen > MAX_OUTPUT_IMAGE_BYTES:
            raise PermissionError('vpwg-invalid-page-bounds')
        if type(w) is not int or type(h) is not int or w <= 0 or h <= 0:
            raise PermissionError('vpwg-invalid-page-dims')
        if not isinstance(sha, str) or len(sha) != 64:
            raise PermissionError('vpwg-invalid-page-sha')
        txt = pm.get('text', '')
        if txt is not None and not isinstance(txt, str):
            raise PermissionError('vpwg-invalid-page-text')
        txt_b = len((txt or '').encode('utf-8'))
        if txt_b > MAX_VPWG_PAGE_TEXT_BYTES:
            raise PermissionError('vpwg-page-text-too-large')
        total_txt += txt_b
        total_img += blen
        if total_txt > MAX_VPWG_WINDOW_TEXT_BYTES or total_img > MAX_TOTAL_OUTPUT_BYTES:
            raise PermissionError('vpwg-window-budget-exceeded')
        seen_pages.append(pno)
    if len(set(seen_pages)) != len(seen_pages) or seen_pages != list(expected_pages):
        raise PermissionError('vpwg-page-sequence-mismatch')

    decoded_pages: List[Tuple[int, bytes, Dict[str, Any]]] = []
    for pm in pages_meta:
        blen = int(pm['byte_len'])
        png = _read_exact_bounded(read_fn, blen, code='vpwg-page-bytes-truncated')
        if hashlib.sha256(png).hexdigest() != str(pm['sha256']).lower():
            raise PermissionError('vpwg-page-sha-mismatch')
        mime, img_meta, img_err = inspect_image_header(png)
        if mime != 'image/png' or img_err is not None or not validate_png_bytes(png):
            raise PermissionError('vpwg-page-invalid-png')
        if img_meta.get('width') != int(pm['width']) or img_meta.get('height') != int(pm['height']):
            raise PermissionError('vpwg-page-dims-mismatch')
        decoded_pages.append((int(pm['page']), png, pm))

    trailing = read_fn(1)
    if trailing:
        raise PermissionError('vpwg-trailing-bytes-rejected')
    return manifest, decoded_pages


class WorkerStageStore:
    """Ephemeral TTL + disk-budget bounded staging store with in-use lease pinning & background TTL reaper."""

    def __init__(self, *, max_total_bytes: int = MAX_WORKER_STAGE_TOTAL_BYTES, ttl_seconds: float = WORKER_STAGE_TTL_SECONDS) -> None:
        self._dir = Path(tempfile.mkdtemp(prefix='veronica_wstage_'))
        os.chmod(self._dir, 0o700)
        self._max_total = int(max_total_bytes)
        self._ttl = float(ttl_seconds)
        self._lock = threading.RLock()
        self._entries: Dict[str, Dict[str, Any]] = {}
        self._purged_scopes: Dict[Tuple[str, str], Tuple[int, float]] = {}
        self._used_bytes = 0
        self._stop_ev = threading.Event()
        self._active_tasks: Dict[str, Dict[str, Any]] = {}
        self._reaper = threading.Thread(target=self._reap_loop, name='veronica-wstage-reaper', daemon=True)
        self._reaper.start()

    def register_active_task(
        self,
        *,
        tenant_id: str,
        scope_hash: str,
        session_generation: int,
        job_id: str,
        attempt: int,
    ) -> str:
        """Atomically check scope purge fence and register an active plaintext task (P0-02)."""
        task_key = f'wtk_{uuid4().hex}'
        with self._lock:
            if scope_hash:
                tomb = self._purged_scopes.get((tenant_id, scope_hash))
                if tomb is not None:
                    erased_gen, _ = tomb
                    if erased_gen > 0 and (session_generation <= 0 or session_generation <= erased_gen):
                        raise PermissionError('worker-scope-purged')
            self._active_tasks[task_key] = {
                'tenant_id': tenant_id,
                'scope_hash': scope_hash,
                'session_generation': int(session_generation),
                'job_id': job_id,
                'attempt': int(attempt),
                'started_at': time.monotonic(),
            }
        return task_key

    def unregister_active_task(self, task_key: Optional[str]) -> None:
        if not task_key:
            return
        with self._lock:
            self._active_tasks.pop(task_key, None)

    def _reap_loop(self) -> None:
        step = max(0.5, min(15.0, self._ttl / 4.0))
        while not self._stop_ev.wait(step):
            with self._lock:
                self._evict_expired_or_lru(0)

    def _evict_expired_or_lru(self, need_bytes: int = 0) -> None:
        now = time.monotonic()
        expired = [k for k, v in self._entries.items() if now >= v['expires_at'] and int(v.get('in_use', 0)) == 0]
        for k in expired:
            self._remove_locked(k)
        if need_bytes > 0 and self._used_bytes + need_bytes > self._max_total:
            by_age = sorted(self._entries.items(), key=lambda kv: kv[1]['last_used'])
            for k, v in by_age:
                if self._used_bytes + need_bytes <= self._max_total:
                    break
                if int(v.get('in_use', 0)) > 0:
                    continue
                self._remove_locked(k)

    def _remove_locked(self, stage_id: str, *, raise_on_io_error: bool = False) -> None:
        ent = self._entries.get(stage_id)
        if ent is None:
            return
        # Unlink file BEFORE popping index so retry after a transient I/O error still sees the entry (P0-06)
        try:
            Path(ent['path']).unlink()
        except FileNotFoundError:
            pass
        except OSError:
            if raise_on_io_error:
                raise
            # Keep entry indexed on transient unlink failure so subsequent purge/reap retries unlink (P0-06)
            return
        self._entries.pop(stage_id, None)
        self._used_bytes = max(0, self._used_bytes - int(ent['size']))

    def put_file(
        self,
        *,
        tenant_id: str,
        scope_hash: str,
        input_sha256: str,
        src_path: Path,
        size: int,
        session_generation: int = 0,
        upload_started_mono: Optional[float] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            tomb = self._purged_scopes.get((tenant_id, scope_hash))
            if tomb is not None:
                erased_gen, purged_at = tomb
                if (
                    (session_generation > 0 and erased_gen > 0 and session_generation <= erased_gen)
                    or (upload_started_mono is not None and upload_started_mono <= purged_at)
                ):
                    try:
                        Path(src_path).unlink(missing_ok=True)
                    except OSError:
                        pass
                    raise PermissionError('worker-stage-scope-purged')
            self._evict_expired_or_lru(size)
            if size > self._max_total or (self._used_bytes + size > self._max_total):
                raise ValueError('worker-stage-file-too-large')
            stage_id = 'wstg_' + os.urandom(16).hex()
            dst = self._dir / stage_id
            shutil.move(str(src_path), str(dst))
            os.chmod(dst, 0o400)
            now_m = time.monotonic()
            now_w = time.time()
            self._entries[stage_id] = {
                'tenant_id': tenant_id,
                'scope_hash': scope_hash,
                'input_sha256': input_sha256,
                'session_generation': int(session_generation),
                'path': str(dst),
                'size': int(size),
                'in_use': 0,
                'purged': False,
                'last_used': now_m,
                'expires_at': now_m + self._ttl,
            }
            self._used_bytes += int(size)
            return {
                'stage_id': stage_id,
                'input_sha256': input_sha256,
                'byte_length': int(size),
                'expires_at': int(now_w + self._ttl),
            }

    def resolve_path(self, *, stage_id: str, tenant_id: str, scope_hash: str, input_sha256: str) -> Optional[Path]:
        with self._lock:
            self._evict_expired_or_lru(0)
            ent = self._entries.get(stage_id)
            if ent is None or ent.get('purged'):
                return None
            if (
                ent['tenant_id'] != tenant_id
                or ent['scope_hash'] != scope_hash
                or ent['input_sha256'] != input_sha256
            ):
                return None
            p = Path(ent['path'])
            if not p.is_file() or p.is_symlink():
                self._remove_locked(stage_id)
                return None
            ent['last_used'] = time.monotonic()
            return p

    def acquire_path(self, *, stage_id: str, tenant_id: str, scope_hash: str, input_sha256: str) -> Optional[Path]:
        """Pin a staged file against LRU eviction until `release_path()` is called."""
        with self._lock:
            self._evict_expired_or_lru(0)
            ent = self._entries.get(stage_id)
            if ent is None or ent.get('purged'):
                return None
            if (
                ent['tenant_id'] != tenant_id
                or ent['scope_hash'] != scope_hash
                or ent['input_sha256'] != input_sha256
            ):
                return None
            p = Path(ent['path'])
            if not p.is_file() or p.is_symlink():
                self._remove_locked(stage_id)
                return None
            ent['in_use'] = int(ent.get('in_use', 0)) + 1
            ent['last_used'] = time.monotonic()
            return p

    def release_path(self, stage_id: str) -> None:
        with self._lock:
            ent = self._entries.get(stage_id)
            if ent is None:
                return
            ent['in_use'] = max(0, int(ent.get('in_use', 0)) - 1)
            if ent['in_use'] == 0 and (ent.get('purged') or time.monotonic() >= ent['expires_at']):
                self._remove_locked(stage_id)

    def purge_scope_detailed(
        self,
        *,
        tenant_id: str,
        scope_hash: str,
        erased_generation: int = 0,
    ) -> Tuple[int, int, List[Tuple[str, int]]]:
        """Record scope purge fence, unlink staged files, count in-use stages + active tasks, and return active jobs."""
        with self._lock:
            now_m = time.monotonic()
            prev = self._purged_scopes.get((tenant_id, scope_hash))
            prev_gen = prev[0] if prev is not None else 0
            self._purged_scopes[(tenant_id, scope_hash)] = (max(prev_gen, int(erased_generation)), now_m)
            # Prune very old tombstones beyond 2x TTL if table grows large
            if len(self._purged_scopes) > 8192:
                cutoff = now_m - max(600.0, self._ttl * 2.0)
                for sk in [k for k, v in self._purged_scopes.items() if v[1] < cutoff]:
                    self._purged_scopes.pop(sk, None)
            keys = [
                k for k, v in self._entries.items()
                if v['tenant_id'] == tenant_id
                and v['scope_hash'] == scope_hash
                and (erased_generation <= 0 or int(v.get('session_generation') or 0) <= erased_generation)
            ]
            in_use_pending = 0
            for k in keys:
                ent = self._entries.get(k)
                if ent is not None and int(ent.get('in_use', 0)) > 0:
                    ent['purged'] = True
                    in_use_pending += 1
                    try:
                        Path(ent['path']).unlink()
                    except FileNotFoundError:
                        pass
                else:
                    self._remove_locked(k, raise_on_io_error=True)

            active_jobs: List[Tuple[str, int]] = []
            for t in self._active_tasks.values():
                if (
                    t['tenant_id'] == tenant_id
                    and t['scope_hash'] == scope_hash
                    and (erased_generation <= 0 or int(t.get('session_generation') or 0) <= erased_generation)
                ):
                    in_use_pending += 1
                    active_jobs.append((str(t['job_id']), int(t['attempt'])))
            return len(keys), in_use_pending, active_jobs

    def purge_scope(
        self,
        *,
        tenant_id: str,
        scope_hash: str,
        erased_generation: int = 0,
    ) -> Tuple[int, int]:
        removed, in_use_pending, _ = self.purge_scope_detailed(
            tenant_id=tenant_id,
            scope_hash=scope_hash,
            erased_generation=erased_generation,
        )
        return removed, in_use_pending

    def close(self) -> None:
        self._stop_ev.set()
        self._reaper.join(timeout=2.0)
        with self._lock:
            for k in list(self._entries.keys()):
                self._remove_locked(k)
            shutil.rmtree(self._dir, ignore_errors=True)


def _remove_and_verify_dir_gone(path: Path) -> bool:
    """Physically delete a worker temp dir and verify `os.lstat` returns ENOENT BEFORE response (P0-02)."""
    p = Path(path)
    try:
        shutil.rmtree(p)
    except FileNotFoundError:
        pass
    except OSError:
        return False
    try:
        os.lstat(p)
        return False
    except FileNotFoundError:
        return True
    except OSError:
        return False


def _sweep_residual_worker_tmp_dirs(
    *,
    tmp_root: Optional[Path] = None,
    exclude_paths: Sequence[Path] = (),
) -> int:
    """Sweep residual worker plaintext directories left in `/tmp` from a prior pod incarnation (P0-02)."""
    root = Path(tmp_root) if tmp_root is not None else Path(tempfile.gettempdir())
    excluded = {Path(p).resolve() for p in exclude_paths}
    prefixes = (
        'veronica_wbin_',
        'veronica_wstage_',
        'veronica_conv_',
        'veronica_probe_',
        'veronica_probesz_',
        'veronica_pkprobe_',
        'veronica_mprobe_',
        'veronica_pwin_',
        'veronica_pkwin_',
        'veronica_lo2pdf_',
        'veronica_office_',
        'veronica_pdf_',
        'veronica_pdfkit_',
        'veronica_media_',
    )
    my_uid = os.getuid() if hasattr(os, 'getuid') else None
    swept = 0
    try:
        entries = list(root.iterdir())
    except OSError:
        return 0
    for child in entries:
        name = child.name
        if not any(name.startswith(pref) for pref in prefixes):
            continue
        try:
            resolved = child.resolve()
        except OSError:
            continue
        if resolved in excluded:
            continue
        try:
            st = os.lstat(child)
            if my_uid is not None and st.st_uid != my_uid:
                continue
        except OSError:
            continue
        if _remove_and_verify_dir_gone(child):
            swept += 1
    return swept


def _poppler_exact_crop_args(out_info: bytes, *, render_pages: int, dpi: int = 144) -> List[str]:
    """Avoid Poppler ceil() 1px unpainted white overhang caused by LibreOffice EMU->mm->pt rounding.

    For example, a 16:9 PPTX (12192000x6858000 EMU = 960x540 pt) exports from LibreOffice with
    MediaBox 960.00945x540 pt and clip path 959.981 pt. At 144 DPI, pdftoppm uses ceil(1920.0189)=1921,
    leaving column 1920 unpainted pure white. When all rendered pages share one unrotated size and
    at least one axis has a sub-quarter-pixel positive overshoot (0 < frac < 0.25), clamp to exact
    integer pixel dimensions.
    """
    if render_pages <= 0:
        return []
    sizes = re.findall(rb'^Page\s+\d+\s+size:\s*([0-9.]+)\s*x\s*([0-9.]+)\s*pts', out_info, re.M)
    rots = re.findall(rb'^Page\s+\d+\s+rot:\s*(\d+)', out_info, re.M)
    if len(sizes) < render_pages:
        return []
    unique_sizes = {(float(w), float(h)) for w, h in sizes[:render_pages]}
    if len(unique_sizes) != 1:
        return []
    if rots and any(int(r) % 180 != 0 for r in rots[:render_pages]):
        return []
    w_pt, h_pt = next(iter(unique_sizes))
    scale = dpi / 72.0
    px_w = w_pt * scale
    px_h = h_pt * scale
    frac_w = px_w - math.floor(px_w)
    frac_h = px_h - math.floor(px_h)
    overhang_w = 1e-4 < frac_w < 0.25
    overhang_h = 1e-4 < frac_h < 0.25
    if not (overhang_w or overhang_h):
        return []
    target_w = max(1, int(math.floor(px_w) if overhang_w else math.ceil(px_w)))
    target_h = max(1, int(math.floor(px_h) if overhang_h else math.ceil(px_h)))
    return ['-x', '0', '-y', '0', '-W', str(target_w), '-H', str(target_h)]


def _find_binary(names: Tuple[str, ...]) -> Optional[str]:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def probe_host_converter_capabilities() -> Dict[str, Any]:
    soffice = _find_binary(('soffice', 'libreoffice'))
    pdftoppm = _find_binary(('pdftoppm',))
    pdfinfo = _find_binary(('pdfinfo',))
    ffprobe = _find_binary(('ffprobe',))
    ffmpeg = _find_binary(('ffmpeg',))
    macos_swift = _find_binary(('swift',)) if sys.platform == 'darwin' else None
    full_office = bool(soffice and pdftoppm and pdfinfo)
    full_pdf = bool(pdftoppm and pdfinfo)
    full_media = bool(ffprobe)
    mode = 'isolated_full' if (full_office and full_pdf and full_media) else 'minimal_local'
    return {
        'capability_mode': mode,
        'tools': {
            'soffice': bool(soffice),
            'pdftoppm': bool(pdftoppm),
            'pdfinfo': bool(pdfinfo),
            'ffprobe': bool(ffprobe),
            'ffmpeg': bool(ffmpeg),
            'macos_pdfkit': bool(macos_swift),
        },
        'paths': {
            'soffice': soffice,
            'pdftoppm': pdftoppm,
            'pdfinfo': pdfinfo,
            'ffprobe': ffprobe,
            'ffmpeg': ffmpeg,
            'macos_swift': macos_swift,
        },
    }


_RLIMIT_EXEC_WRAPPER_PATH = Path(__file__).resolve().with_name('_rlimit_exec_wrapper.py')


class _PreAuthReceiveBudget:
    """Thread-safe concurrent receive byte budget enforced BEFORE signature verification (P1-11)."""

    def __init__(self, max_bytes: int = 96 * 1024 * 1024) -> None:
        self._max = max(16 * 1024, int(max_bytes))
        self._used = 0
        self._lock = threading.Lock()

    def try_reserve(self, nbytes: int) -> bool:
        need = max(0, int(nbytes))
        with self._lock:
            if self._used + need > self._max:
                return False
            self._used += need
            return True

    def release(self, nbytes: int) -> None:
        rel = max(0, int(nbytes))
        with self._lock:
            self._used = max(0, self._used - rel)


def _read_bounded_output_file(
    path: Path,
    max_bytes: int,
    *,
    error_code: str = 'worker-output-budget-exceeded',
) -> bytes:
    """Open output with O_NOFOLLOW + fstat() budget check BEFORE reading into memory (P1-11)."""
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)
    try:
        fd = os.open(str(path), flags)
    except OSError as exc:
        raise ValueError(f'{error_code}:open-failed') from exc
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError(f'{error_code}:not-regular-file')
        if st.st_size > max_bytes:
            raise ValueError(f'{error_code}:{st.st_size}>{max_bytes}')
        with os.fdopen(fd, 'rb') as fp:
            fd = -1
            data = fp.read(max_bytes + 1)
            if len(data) > max_bytes:
                raise ValueError(f'{error_code}:grown-past-limit')
            return data
    finally:
        if fd >= 0:
            os.close(fd)


def run_isolated_command(
    cmd: List[str],
    *,
    cwd: Path,
    task_home: Path,
    timeout_seconds: float = DEFAULT_TASK_TIMEOUT_SECONDS,
    cancel_event: Optional[threading.Event] = None,
    max_output_bytes: int = MAX_SUBPROCESS_PIPE_BYTES,
    max_file_bytes: int = MAX_WORKER_INPUT_BYTES,
    cpu_seconds: int = 20,
    max_mem_mb: int = 1536,
) -> Tuple[int, bytes, bytes]:
    """Run a subprocess in its own process group with bounded pipes & guaranteed process-tree reaping.

    On POSIX (`darwin/arm64` and `linux/*`), executes via a trusted-absolute-path stdlib Python
    exec-wrapper that applies rlimits in a freshly spawned single-threaded child before `os.exec*`,
    eliminating multithreaded `preexec_fn` fork-deadlock risks and silent rlimit failures (P1-11).
    """
    clean_env = {
        'HOME': str(task_home),
        'TMPDIR': str(task_home),
        'LANG': 'C.UTF-8',
        'LC_ALL': 'C.UTF-8',
        'PATH': '/usr/local/bin:/usr/bin:/bin',
        'NO_PROXY': '*',
    }
    if os.name == 'posix':
        if not _RLIMIT_EXEC_WRAPPER_PATH.is_file() or _RLIMIT_EXEC_WRAPPER_PATH.is_symlink():
            raise RuntimeError('worker-rlimit-exec-wrapper-missing')
        eff_cmd = [
            os.path.abspath(sys.executable),
            '-B',
            '-I',
            str(_RLIMIT_EXEC_WRAPPER_PATH),
            str(max(1, int(cpu_seconds))),
            str(max(64, int(max_mem_mb))),
            str(max(16 * 1024 * 1024, int(max_file_bytes))),
            '--',
            *cmd,
        ]
    else:
        eff_cmd = list(cmd)
    proc = subprocess.Popen(
        eff_cmd,
        cwd=str(cwd),
        env=clean_env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    saved_pgid = proc.pid
    out_buf = bytearray()
    err_buf = bytearray()
    overflow = threading.Event()

    def _drain(stream: Any, target: bytearray) -> None:
        try:
            while True:
                piece = stream.read(16384)
                if not piece:
                    break
                if len(target) + len(piece) > max_output_bytes:
                    overflow.set()
                    break
                target.extend(piece)
        except Exception:
            pass

    t_out = threading.Thread(target=_drain, args=(proc.stdout, out_buf), daemon=True)
    t_err = threading.Thread(target=_drain, args=(proc.stderr, err_buf), daemon=True)
    t_out.start()
    t_err.start()
    deadline = time.monotonic() + float(timeout_seconds)
    try:
        while proc.poll() is None:
            if cancel_event is not None and cancel_event.is_set():
                _kill_process_group(proc, saved_pgid=saved_pgid)
                raise InterruptedError('conversion-cancelled')
            if overflow.is_set():
                _kill_process_group(proc, saved_pgid=saved_pgid)
                raise RuntimeError('conversion-output-pipe-overflow')
            if time.monotonic() >= deadline:
                _kill_process_group(proc, saved_pgid=saved_pgid)
                raise TimeoutError('conversion-timeout')
            time.sleep(0.05)
        # Reap any lingering descendant holding stdout/stderr open past main exit (P1-14)
        t_out.join(timeout=1.0)
        t_err.join(timeout=1.0)
        if t_out.is_alive() or t_err.is_alive():
            _kill_process_group(proc, saved_pgid=saved_pgid)
            t_out.join(timeout=1.0)
            t_err.join(timeout=1.0)
        if overflow.is_set():
            raise RuntimeError('conversion-output-pipe-overflow')
        return int(proc.returncode or 0), bytes(out_buf), bytes(err_buf)
    except BaseException:
        _kill_process_group(proc, saved_pgid=saved_pgid)
        raise
    finally:
        for pipe in (proc.stdout, proc.stderr):
            if pipe is not None:
                try:
                    pipe.close()
                except Exception:
                    pass


def _kill_process_group(proc: subprocess.Popen[bytes], *, saved_pgid: Optional[int] = None) -> None:
    try:
        pgid = saved_pgid if saved_pgid is not None else os.getpgid(proc.pid)
        os.killpg(pgid, signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        proc.wait(timeout=2.0)
    except Exception:
        pass


class IsolatedLocalConversionWorker:
    """In-process dispatcher invoking ephemeral isolated subprocesses for untrusted conversion & probing."""

    def __init__(
        self,
        *,
        timeout_seconds: float = DEFAULT_TASK_TIMEOUT_SECONDS,
        force_minimal: bool = False,
    ) -> None:
        self._timeout = float(timeout_seconds)
        self._force_minimal = bool(force_minimal)
        self._cancel_lock = threading.RLock()
        self._active_cancels: Dict[Tuple[str, str, int], threading.Event] = {}
        self._cancel_tombstones: Dict[Tuple[str, str, int], float] = {}
        self._legacy_cancel_tombstones: Dict[Tuple[str, str], float] = {}
        max_conc = max(1, int(os.environ.get('VERONICA_WORKER_MAX_CONCURRENCY', '1')))
        self._heavy_sem = threading.BoundedSemaphore(max_conc)
        if self._force_minimal:
            # P0-13: Never probe host binaries when forced into minimal_local mode
            self._caps = {
                'capability_mode': 'minimal_local',
                'tools': {
                    'libreoffice': False,
                    'pdftoppm': False,
                    'ffprobe': False,
                    'ffmpeg': False,
                    'macos_pdfkit': False,
                },
                'paths': {
                    'libreoffice': None,
                    'pdftoppm': None,
                    'ffprobe': None,
                    'ffmpeg': None,
                    'macos_swift': None,
                },
            }
        else:
            self._caps = probe_host_converter_capabilities()

    @property
    def capability_mode(self) -> str:
        return str(self._caps['capability_mode'])

    def _prune_cancel_tombstones_locked(self) -> None:
        now = time.monotonic()
        for k in [k for k, exp in self._cancel_tombstones.items() if now >= exp]:
            self._cancel_tombstones.pop(k, None)
        for k in [k for k, exp in self._legacy_cancel_tombstones.items() if now >= exp]:
            self._legacy_cancel_tombstones.pop(k, None)

    def _register_cancel_event(self, tenant_id: str, job_id: str, attempt: int, cancel_event: Optional[threading.Event] = None) -> Tuple[Tuple[str, str, int], threading.Event]:
        ev = cancel_event if cancel_event is not None else threading.Event()
        key = (tenant_id, job_id, int(attempt))
        with self._cancel_lock:
            self._prune_cancel_tombstones_locked()
            if key in self._cancel_tombstones or (tenant_id, job_id) in self._legacy_cancel_tombstones:
                ev.set()
            self._active_cancels[key] = ev
        return key, ev

    def cancel_job(self, *, tenant_id: str, job_id: str, attempt: Optional[int] = None) -> bool:
        """Signal matching active subprocess tree(s) and record TTL tombstone for pre-registration cancels."""
        now = time.monotonic()
        hit = False
        with self._cancel_lock:
            self._prune_cancel_tombstones_locked()
            if attempt is not None:
                key = (tenant_id, job_id, int(attempt))
                self._cancel_tombstones[key] = now + CANCEL_TOMBSTONE_TTL_SECONDS
                ev = self._active_cancels.get(key)
                if ev is not None:
                    ev.set()
                    hit = True
            else:
                self._legacy_cancel_tombstones[(tenant_id, job_id)] = now + CANCEL_TOMBSTONE_TTL_SECONDS
                for key, ev in self._active_cancels.items():
                    if key[0] == tenant_id and key[1] == job_id:
                        ev.set()
                        hit = True
        return hit

    def probe_file(
        self,
        *,
        tenant_id: str,
        job_id: str,
        attempt: int,
        filename: str,
        file_path: Path,
        detected_format: str,
        cancel_event: Optional[threading.Event] = None,
    ) -> Dict[str, Any]:
        """Lightweight metadata probe from a file on disk (never reads entire file into RAM)."""
        key, ev = self._register_cancel_event(tenant_id, job_id, attempt, cancel_event)
        try:
            st = os.stat(file_path)
            with open(file_path, 'rb') as fp:
                head = fp.read(65536)
            det = detect_real_format_from_header(filename, head, int(st.st_size))
            if not det.safe_for_preview:
                return {'ok': False, 'error': det.safety_reason, 'converter_id': 'format-guard', 'converter_version': CONVERTER_VERSION, 'capability_mode': self.capability_mode}
            if detected_format == 'pdf':
                pdfinfo = self._caps['paths'].get('pdfinfo')
                if pdfinfo:
                    with self._heavy_sem:
                        with tempfile.TemporaryDirectory(prefix='veronica_probe_') as tmp:
                            rc, out, _ = run_isolated_command(
                                [pdfinfo, str(file_path)],
                                cwd=Path(tmp),
                                task_home=Path(tmp),
                                timeout_seconds=min(10.0, self._timeout),
                                cancel_event=ev,
                            )
                    if rc == 0:
                        m = re.search(rb'^Pages:\s+(\d+)', out, re.M)
                        total_pages = int(m.group(1)) if m else 0
                        sizes: List[Dict[str, Any]] = []
                        if total_pages > 0:
                            capped_pages = min(total_pages, 5000)
                            if capped_pages > 1:
                                with self._heavy_sem:
                                    with tempfile.TemporaryDirectory(prefix='veronica_probesz_') as sztmp:
                                        rc_sz, out_sz, _ = run_isolated_command(
                                            [pdfinfo, '-f', '1', '-l', str(capped_pages), str(file_path)],
                                            cwd=Path(sztmp),
                                            task_home=Path(sztmp),
                                            timeout_seconds=min(10.0, self._timeout),
                                            cancel_event=ev,
                                        )
                                if rc_sz == 0:
                                    for pm in re.finditer(rb'^Page\s+(\d+)\s+size:\s*([0-9.]+)\s*x\s*([0-9.]+)\s*pts', out_sz, re.M):
                                        sizes.append({'page': int(pm.group(1)), 'width_pt': float(pm.group(2)), 'height_pt': float(pm.group(3))})
                            if not sizes:
                                sz_m = re.search(rb'^Page size:\s*([0-9.]+)\s*x\s*([0-9.]+)\s*pts', out, re.M)
                                if sz_m:
                                    w_pt, h_pt = float(sz_m.group(1)), float(sz_m.group(2))
                                    for p_i in range(1, capped_pages + 1):
                                        sizes.append({'page': p_i, 'width_pt': w_pt, 'height_pt': h_pt})
                        return {
                            'ok': True,
                            'converter_id': 'isolated-poppler-probe',
                            'converter_version': CONVERTER_VERSION,
                            'capability_mode': 'isolated_full',
                            'page_count': total_pages,
                            'page_sizes': sizes,
                            'media_metadata': det.media_metadata,
                            'degraded_reason': None,
                        }
                macos_swift = self._caps['paths'].get('macos_swift')
                if macos_swift and sys.platform == 'darwin':
                    probe_swift = (
                        'import Foundation\nimport PDFKit\n'
                        'guard CommandLine.arguments.count >= 2 else { exit(2) }\n'
                        'guard let doc = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1])) else { exit(3) }\n'
                        'let total = doc.pageCount\n'
                        'print("PAGES:\\(total)")\n'
                        'let cap = min(total, 5000)\n'
                        'for i in 0..<cap {\n'
                        '  if let page = doc.page(at: i) {\n'
                        '    let b = page.bounds(for: .mediaBox)\n'
                        '    print("SIZE:\\(i + 1):\\(b.width):\\(b.height)")\n'
                        '  }\n'
                        '}\n'
                    )
                    with self._heavy_sem:
                        with tempfile.TemporaryDirectory(prefix='veronica_pkprobe_') as tmp:
                            root = Path(tmp)
                            sf = root / 'probe.swift'
                            sf.write_text(probe_swift, encoding='utf-8')
                            mc = root / 'mc'
                            mc.mkdir(mode=0o700)
                            try:
                                rc, out, _ = run_isolated_command(
                                    [macos_swift, '-module-cache-path', str(mc), str(sf), str(file_path)],
                                    cwd=root, task_home=root, timeout_seconds=min(25.0, self._timeout), cancel_event=ev,
                                )
                            except TimeoutError:
                                if ev is not None and ev.is_set():
                                    raise
                                rc, out = -1, b''
                    if rc == 0:
                        m = re.search(rb'^PAGES:(\d+)', out, re.M)
                        total_pages = int(m.group(1)) if m else 0
                        sizes = [
                            {'page': int(sm.group(1)), 'width_pt': float(sm.group(2)), 'height_pt': float(sm.group(3))}
                            for sm in re.finditer(rb'^SIZE:(\d+):([0-9.]+):([0-9.]+)', out, re.M)
                        ]
                        return {
                            'ok': True,
                            'converter_id': 'isolated-macos-pdfkit-probe',
                            'converter_version': CONVERTER_VERSION,
                            'capability_mode': 'isolated_full',
                            'page_count': total_pages,
                            'page_sizes': sizes,
                            'media_metadata': det.media_metadata,
                            'degraded_reason': None,
                        }
                return {
                    'ok': True,
                    'converter_id': 'stdlib-pdf-probe',
                    'converter_version': CONVERTER_VERSION,
                    'capability_mode': 'minimal_local',
                    'page_count': 0,
                    'page_sizes': [],
                    'media_metadata': det.media_metadata,
                    'degraded_reason': 'poppler-unavailable-pdf-raster-deferred',
                }
            if detected_format in ('video', 'audio'):
                ffprobe = self._caps['paths'].get('ffprobe')
                if ffprobe:
                    with self._heavy_sem:
                        with tempfile.TemporaryDirectory(prefix='veronica_mprobe_') as tmp:
                            rc, out, _ = run_isolated_command(
                                [ffprobe, '-v', 'error', '-protocol_whitelist', 'file,pipe', '-print_format', 'json', '-show_format', '-show_streams', str(file_path)],
                                cwd=Path(tmp), task_home=Path(tmp), timeout_seconds=min(15.0, self._timeout), cancel_event=ev,
                            )
                    if rc == 0:
                        doc = json.loads(out.decode('utf-8'))
                        fmt_info = doc.get('format') or {}
                        streams = doc.get('streams') or []
                        fmt_name = str(fmt_info.get('format_name') or '')
                        if any(bad in fmt_name.lower() for bad in ('hls', 'applehttp', 'concat', 'rtsp', 'http')):
                            return {'ok': False, 'error': 'media-playlist-or-network-format-rejected'}
                        v_codecs = [str(s.get('codec_name') or '') for s in streams if s.get('codec_type') == 'video']
                        a_codecs = [str(s.get('codec_name') or '') for s in streams if s.get('codec_type') == 'audio']
                        dur = float(fmt_info.get('duration') or 0.0)
                        return {
                            'ok': True,
                            'converter_id': 'isolated-ffprobe',
                            'converter_version': CONVERTER_VERSION,
                            'capability_mode': 'isolated_full',
                            'media_metadata': {
                                'container': fmt_name,
                                'duration_seconds': round(dur, 3),
                                'video_codecs': v_codecs,
                                'audio_codecs': a_codecs,
                                'browser_playable': bool(
                                    all(c in ('h264', 'vp8', 'vp9', 'av1') for c in v_codecs)
                                    and all(c in ('aac', 'mp3', 'opus', 'vorbis', 'flac', 'pcm_s16le', 'pcm_u8') for c in a_codecs)
                                ),
                                'seekable': True,
                            },
                            'degraded_reason': None,
                        }
                return {
                    'ok': True,
                    'converter_id': 'stdlib-media-header',
                    'converter_version': CONVERTER_VERSION,
                    'capability_mode': 'minimal_local',
                    'media_metadata': det.media_metadata,
                    'degraded_reason': 'ffprobe-unavailable-container-header-only',
                }
            return {
                'ok': True,
                'converter_id': 'stdlib-header-probe',
                'converter_version': CONVERTER_VERSION,
                'capability_mode': self.capability_mode,
                'media_metadata': det.media_metadata,
                'degraded_reason': None,
            }
        finally:
            with self._cancel_lock:
                if self._active_cancels.get(key) is ev:
                    self._active_cancels.pop(key, None)

    def render_pdf_window_from_file(
        self,
        *,
        tenant_id: str,
        job_id: str,
        attempt: int,
        pdf_path: Path,
        page_start: int,
        page_end: int,
        dpi: int = 144,
        cancel_event: Optional[threading.Event] = None,
    ) -> Tuple[bool, List[Tuple[int, bytes, Dict[str, Any]]], str]:
        """Render bounded page window `[page_start, page_end]` directly from `pdf_path` on disk."""
        if dpi not in ALLOWED_RENDER_DPIS:
            return False, [], 'render-invalid-dpi'
        if page_start < 1 or page_end < page_start or (page_end - page_start + 1) > MAX_VPWG_WINDOW_PAGES:
            return False, [], 'render-window-out-of-bounds'
        key, ev = self._register_cancel_event(tenant_id, job_id, attempt, cancel_event)
        pdftoppm = self._caps['paths'].get('pdftoppm')
        pdfinfo = self._caps['paths'].get('pdfinfo')
        try:
            with self._heavy_sem:
                if pdftoppm and pdfinfo:
                    with tempfile.TemporaryDirectory(prefix='veronica_pwin_') as tmp:
                        root = Path(tmp)
                        rc_i, out_i, _ = run_isolated_command(
                            [pdfinfo, '-f', str(page_start), '-l', str(page_end), str(pdf_path)],
                            cwd=root, task_home=root, timeout_seconds=min(10.0, self._timeout), cancel_event=ev,
                        )
                        if rc_i != 0:
                            return False, [], 'pdfinfo-failed'
                        crop_args = _poppler_exact_crop_args(out_i, render_pages=(page_end - page_start + 1), dpi=dpi)
                        rc_p, _, _ = run_isolated_command(
                            [pdftoppm, '-png', '-r', str(dpi), *crop_args, '-f', str(page_start), '-l', str(page_end), str(pdf_path), str(root / 'page')],
                            cwd=root, task_home=root, timeout_seconds=self._timeout, cancel_event=ev,
                        )
                        if rc_p != 0:
                            return False, [], 'pdftoppm-failed'
                        page_files = sorted(root.glob('page-*.png'))
                        expected_cnt = page_end - page_start + 1
                        if len(page_files) != expected_cnt:
                            return False, [], 'pdf-render-page-count-mismatch'
                        out_pages: List[Tuple[int, bytes, Dict[str, Any]]] = []
                        total_out = 0
                        for offset_idx, pf in enumerate(page_files):
                            pno = page_start + offset_idx
                            remaining_budget = min(MAX_OUTPUT_IMAGE_BYTES, MAX_TOTAL_OUTPUT_BYTES - total_out)
                            if remaining_budget <= 0:
                                return False, [], 'pdf-render-total-output-budget-exceeded'
                            try:
                                raw_file_bytes = _read_bounded_output_file(
                                    pf, remaining_budget, error_code='pdf-render-page-invalid-or-too-large'
                                )
                            except ValueError:
                                return False, [], 'pdf-render-page-invalid-or-too-large'
                            total_out += len(raw_file_bytes)
                            raw_png = _canonicalize_rendered_png(raw_file_bytes)
                            if raw_png is None or not validate_png_bytes(raw_png):
                                return False, [], 'pdf-render-invalid-png-output'
                            mime, img_meta, img_err = inspect_image_header(raw_png)
                            if mime != 'image/png' or img_err is not None:
                                return False, [], 'pdf-render-invalid-png-output'
                            out_pages.append((pno, raw_png, {
                                'page': pno,
                                'mime_type': 'image/png',
                                'width': int(img_meta.get('width') or 0),
                                'height': int(img_meta.get('height') or 0),
                                'byte_len': len(raw_png),
                                'sha256': hashlib.sha256(raw_png).hexdigest(),
                                'text': '',
                            }))
                        return True, out_pages, ''
                macos_swift = self._caps['paths'].get('macos_swift')
                if macos_swift and sys.platform == 'darwin':
                    scale = round(dpi / 72.0, 3)
                    swift_script = (
                        'import Foundation\nimport PDFKit\nimport CoreGraphics\nimport ImageIO\n'
                        'let args = CommandLine.arguments\n'
                        'guard args.count >= 6, let pStart = Int(args[3]), let pEnd = Int(args[4]), let sc = Double(args[5]), pStart >= 1, pEnd >= pStart else { exit(2) }\n'
                        'guard let doc = PDFDocument(url: URL(fileURLWithPath: args[1])) else { exit(3) }\n'
                        'let outDir = URL(fileURLWithPath: args[2], isDirectory: true)\n'
                        'let cs = CGColorSpaceCreateDeviceRGB()\n'
                        'let bi = CGImageAlphaInfo.premultipliedLast.rawValue\n'
                        'for p in pStart...min(pEnd, doc.pageCount) {\n'
                        '  guard let page = doc.page(at: p - 1) else { exit(5) }\n'
                        '  let box = page.bounds(for: .mediaBox)\n'
                        '  let w = max(1, min(3200, Int(ceil(box.width * CGFloat(sc)))))\n'
                        '  let h = max(1, min(4800, Int(ceil(box.height * CGFloat(sc)))))\n'
                        '  guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: cs, bitmapInfo: bi) else { exit(6) }\n'
                        '  ctx.setFillColor(red: 1, green: 1, blue: 1, alpha: 1)\n'
                        '  ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))\n'
                        '  ctx.scaleBy(x: CGFloat(w) / max(1, box.width), y: CGFloat(h) / max(1, box.height))\n'
                        '  ctx.translateBy(x: -box.origin.x, y: -box.origin.y)\n'
                        '  page.draw(with: .mediaBox, to: ctx)\n'
                        '  guard let img = ctx.makeImage() else { exit(7) }\n'
                        '  let dst = outDir.appendingPathComponent(String(format: "page-%05d.png", p))\n'
                        '  guard let d = CGImageDestinationCreateWithURL(dst as CFURL, "public.png" as CFString, 1, nil) else { exit(8) }\n'
                        '  CGImageDestinationAddImage(d, img, nil)\n'
                        '  if !CGImageDestinationFinalize(d) { exit(9) }\n'
                        '}\n'
                    )
                    with tempfile.TemporaryDirectory(prefix='veronica_pkwin_') as tmp:
                        root = Path(tmp)
                        sf = root / 'win.swift'
                        sf.write_text(swift_script, encoding='utf-8')
                        mc = root / 'mc'
                        mc.mkdir(mode=0o700)
                        rc, _, _ = run_isolated_command(
                            [macos_swift, '-module-cache-path', str(mc), str(sf), str(pdf_path), str(root), str(page_start), str(page_end), str(scale)],
                            cwd=root, task_home=root, timeout_seconds=self._timeout, cancel_event=ev,
                        )
                        if rc != 0:
                            return False, [], 'macos-pdfkit-failed'
                        page_files = sorted(root.glob('page-*.png'))
                        if len(page_files) != (page_end - page_start + 1):
                            return False, [], 'pdf-render-page-count-mismatch'
                        out_pages = []
                        total_out = 0
                        for offset_idx, pf in enumerate(page_files):
                            pno = page_start + offset_idx
                            remaining_budget = min(MAX_OUTPUT_IMAGE_BYTES, MAX_TOTAL_OUTPUT_BYTES - total_out)
                            if remaining_budget <= 0:
                                return False, [], 'pdf-render-total-output-budget-exceeded'
                            try:
                                raw_file_bytes = _read_bounded_output_file(
                                    pf, remaining_budget, error_code='pdf-render-page-invalid-or-too-large'
                                )
                            except ValueError:
                                return False, [], 'pdf-render-page-invalid-or-too-large'
                            total_out += len(raw_file_bytes)
                            raw_png = _canonicalize_rendered_png(raw_file_bytes)
                            if raw_png is None or not validate_png_bytes(raw_png):
                                return False, [], 'pdf-render-invalid-png-output'
                            mime, img_meta, img_err = inspect_image_header(raw_png)
                            if mime != 'image/png' or img_err is not None:
                                return False, [], 'pdf-render-invalid-png-output'
                            out_pages.append((pno, raw_png, {
                                'page': pno,
                                'mime_type': 'image/png',
                                'width': int(img_meta.get('width') or 0),
                                'height': int(img_meta.get('height') or 0),
                                'byte_len': len(raw_png),
                                'sha256': hashlib.sha256(raw_png).hexdigest(),
                                'text': '',
                            }))
                        return True, out_pages, ''
                return False, [], 'pdf-rasterizer-unavailable'
        finally:
            with self._cancel_lock:
                if self._active_cancels.get(key) is ev:
                    self._active_cancels.pop(key, None)

    def convert_office_to_pdf_file(
        self,
        *,
        tenant_id: str,
        job_id: str,
        attempt: int,
        src_path: Path,
        ext: str,
        dest_pdf: Path,
        cancel_event: Optional[threading.Event] = None,
        max_pdf_bytes: int = MAX_WORKER_INPUT_BYTES,
    ) -> Tuple[bool, str]:
        """Convert an Office file on disk to a normalized PDF file on disk via isolated LibreOffice."""
        soffice = self._caps['paths'].get('soffice')
        if not soffice:
            return False, 'libreoffice-unavailable'
        safe_ext = re.sub(r'[^a-z0-9]', '', ext.lower())
        if safe_ext not in ('docx', 'pptx', 'odt', 'odp', 'xlsx', 'ods'):
            return False, 'office-invalid-extension'
        eff_pdf_cap = min(MAX_WORKER_INPUT_BYTES, max(16 * 1024 * 1024, int(max_pdf_bytes)))
        key, ev = self._register_cancel_event(tenant_id, job_id, attempt, cancel_event)
        try:
            with self._heavy_sem:
                with tempfile.TemporaryDirectory(prefix='veronica_lo2pdf_') as tmp:
                    root = Path(tmp)
                    profile_dir = root / 'lo_profile'
                    profile_dir.mkdir(mode=0o700)
                    in_file = root / f'input.{safe_ext}'
                    try:
                        os.link(src_path, in_file)
                    except OSError:
                        shutil.copyfile(src_path, in_file)
                    rc, _, _ = run_isolated_command(
                        [
                            soffice, '--headless', '--nologo', '--nofirststartwizard', '--norestore',
                            f'-env:UserInstallation=file://{profile_dir}',
                            '--convert-to', 'pdf', '--outdir', str(root), str(in_file),
                        ],
                        cwd=root, task_home=root, timeout_seconds=self._timeout, cancel_event=ev,
                        max_file_bytes=eff_pdf_cap,
                    )
                    pdf_out = root / 'input.pdf'
                    if rc != 0 or not pdf_out.is_file() or pdf_out.is_symlink():
                        return False, 'office-pdf-conversion-failed'
                    st = os.lstat(pdf_out)
                    if st.st_size > eff_pdf_cap:
                        return False, 'office-pdf-output-too-large'
                    with open(pdf_out, 'rb') as fp:
                        if not fp.read(5).startswith(b'%PDF-'):
                            return False, 'office-invalid-pdf-output'
                    shutil.move(str(pdf_out), str(dest_pdf))
                    return True, ''
        finally:
            with self._cancel_lock:
                if self._active_cancels.get(key) is ev:
                    self._active_cancels.pop(key, None)

    def probe_and_convert(
        self,
        *,
        tenant_id: str,
        session_id: str,
        job_id: str,
        attempt: int,
        source_version: str,
        policy_version: int,
        filename: str,
        data: bytes,
        detected_format: str,
        max_pages: int,
        cancel_event: Optional[threading.Event] = None,
    ) -> Dict[str, Any]:
        key, ev = self._register_cancel_event(tenant_id, job_id, attempt, cancel_event)
        try:
            return self._probe_and_convert_inner(
                tenant_id=tenant_id,
                session_id=session_id,
                job_id=job_id,
                attempt=attempt,
                source_version=source_version,
                policy_version=policy_version,
                filename=filename,
                data=data,
                detected_format=detected_format,
                max_pages=max_pages,
                cancel_event=ev,
            )
        finally:
            with self._cancel_lock:
                if self._active_cancels.get(key) is ev:
                    self._active_cancels.pop(key, None)

    def _probe_and_convert_inner(
        self,
        *,
        tenant_id: str,
        session_id: str,
        job_id: str,
        attempt: int,
        source_version: str,
        policy_version: int,
        filename: str,
        data: bytes,
        detected_format: str,
        max_pages: int,
        cancel_event: Optional[threading.Event] = None,
    ) -> Dict[str, Any]:
        input_sha = hashlib.sha256(data).hexdigest()
        det = detect_real_format(filename, data)
        if not det.safe_for_preview:
            return {
                'ok': False,
                'error': det.safety_reason,
                'converter_id': 'format-guard',
                'converter_version': CONVERTER_VERSION,
                'capability_mode': self.capability_mode,
            }

        # Spreadsheets: XLSX / ODS (always pure-stdlib safe structured sheet extraction)
        if detected_format == 'xlsx':
            wb = parse_xlsx_workbook(data)
            return {
                'ok': True,
                'converter_id': 'stdlib-xlsx-parser',
                'converter_version': CONVERTER_VERSION,
                'capability_mode': self.capability_mode,
                'input_sha256': input_sha,
                'sheet_names': wb['sheet_names'],
                'sheets': wb['sheets'],
                'degraded_reason': None,
            }
        if detected_format == 'ods':
            wb = parse_ods_workbook(data)
            return {
                'ok': True,
                'converter_id': 'stdlib-ods-parser',
                'converter_version': CONVERTER_VERSION,
                'capability_mode': self.capability_mode,
                'input_sha256': input_sha,
                'sheet_names': wb['sheet_names'],
                'sheets': wb['sheets'],
                'degraded_reason': None,
            }

        # Documents & Presentations: DOCX / PPTX / ODT / ODP
        if detected_format in ('docx', 'pptx', 'odt', 'odp'):
            extracted = extract_office_document_pages(data, detected_format, max_pages=max_pages)
            soffice = self._caps['paths'].get('soffice')
            pdftoppm = self._caps['paths'].get('pdftoppm')
            pdfinfo = self._caps['paths'].get('pdfinfo')
            if soffice and pdftoppm and pdfinfo:
                with self._heavy_sem:
                    rendered = self._render_office_via_libreoffice(
                        data=data,
                        ext=detected_format,
                        soffice=soffice,
                        pdftoppm=pdftoppm,
                        pdfinfo=pdfinfo,
                        max_pages=max_pages,
                        cancel_event=cancel_event,
                    )
                if rendered.get('ok'):
                    rendered['outline'] = extracted['outline']
                    rendered['text_pages'] = extracted['pages']
                    rendered['input_sha256'] = input_sha
                    return rendered
            return {
                'ok': True,
                'converter_id': 'stdlib-office-outline',
                'converter_version': CONVERTER_VERSION,
                'capability_mode': 'minimal_local',
                'input_sha256': input_sha,
                'page_count': extracted['page_count'],
                'outline': extracted['outline'],
                'text_pages': extracted['pages'],
                'rendered_pages': [],
                'degraded_reason': 'libreoffice-poppler-unavailable-text-outline-only',
            }

        # PDF: Always treat as untrusted; render to bounded raster pages if Poppler or macOS PDFKit is available
        if detected_format == 'pdf':
            pdftoppm = self._caps['paths'].get('pdftoppm')
            pdfinfo = self._caps['paths'].get('pdfinfo')
            if pdftoppm and pdfinfo:
                with self._heavy_sem:
                    rendered = self._render_pdf_via_poppler(
                        data=data,
                        pdftoppm=pdftoppm,
                        pdfinfo=pdfinfo,
                        max_pages=max_pages,
                        cancel_event=cancel_event,
                    )
                rendered['input_sha256'] = input_sha
                return rendered
            macos_swift = self._caps['paths'].get('macos_swift')
            if macos_swift and sys.platform == 'darwin':
                with self._heavy_sem:
                    rendered = self._render_pdf_via_macos_pdfkit(
                        data=data,
                        swift_bin=macos_swift,
                        max_pages=max_pages,
                        cancel_event=cancel_event,
                    )
                if rendered.get('ok'):
                    rendered['input_sha256'] = input_sha
                    return rendered
            return {
                'ok': True,
                'converter_id': 'stdlib-pdf-metadata',
                'converter_version': CONVERTER_VERSION,
                'capability_mode': 'minimal_local',
                'input_sha256': input_sha,
                'page_count': int(det.media_metadata.get('estimated_pages') or 0),
                'rendered_pages': [],
                'media_metadata': det.media_metadata,
                'degraded_reason': 'poppler-unavailable-pdf-raster-deferred',
            }

        # Video / Audio: Isolated ffprobe with strict `-protocol_whitelist file,pipe`
        if detected_format in ('video', 'audio'):
            ffprobe = self._caps['paths'].get('ffprobe')
            ffmpeg = self._caps['paths'].get('ffmpeg')
            if ffprobe:
                with self._heavy_sem:
                    probed = self._probe_media_via_ffprobe(
                        data=data,
                        ext=Path(filename).suffix.lstrip('.') or ('mp4' if detected_format == 'video' else 'mp3'),
                        ffprobe=ffprobe,
                        ffmpeg=ffmpeg if detected_format == 'video' else None,
                        cancel_event=cancel_event,
                    )
                probed['input_sha256'] = input_sha
                return probed
            return {
                'ok': True,
                'converter_id': 'stdlib-media-header',
                'converter_version': CONVERTER_VERSION,
                'capability_mode': 'minimal_local',
                'input_sha256': input_sha,
                'media_metadata': det.media_metadata,
                'poster_png_base64': None,
                'degraded_reason': 'ffprobe-unavailable-container-header-only',
            }

        # Image / Text / Other
        return {
            'ok': True,
            'converter_id': 'stdlib-passthrough',
            'converter_version': CONVERTER_VERSION,
            'capability_mode': self.capability_mode,
            'input_sha256': input_sha,
            'media_metadata': det.media_metadata,
            'degraded_reason': None,
        }

    def _render_office_via_libreoffice(
        self,
        *,
        data: bytes,
        ext: str,
        soffice: str,
        pdftoppm: str,
        pdfinfo: str,
        max_pages: int,
        cancel_event: Optional[threading.Event],
    ) -> Dict[str, Any]:
        with tempfile.TemporaryDirectory(prefix='veronica_office_') as tmp:
            root = Path(tmp)
            profile_dir = root / 'lo_profile'
            profile_dir.mkdir(mode=0o700)
            src_file = root / f'input.{ext}'
            src_file.write_bytes(data)
            rc, _, _ = run_isolated_command(
                [
                    soffice,
                    '--headless',
                    '--nologo',
                    '--nofirststartwizard',
                    '--norestore',
                    f'-env:UserInstallation=file://{profile_dir}',
                    '--convert-to',
                    'pdf',
                    '--outdir',
                    str(root),
                    str(src_file),
                ],
                cwd=root,
                task_home=root,
                timeout_seconds=self._timeout,
                cancel_event=cancel_event,
            )
            pdf_path = root / 'input.pdf'
            if rc != 0 or not pdf_path.is_file() or pdf_path.is_symlink():
                return {'ok': False, 'error': 'office-pdf-conversion-failed'}
            try:
                pdf_bytes = _read_bounded_output_file(
                    pdf_path, MAX_TOTAL_OUTPUT_BYTES, error_code='office-pdf-output-too-large'
                )
            except ValueError:
                return {'ok': False, 'error': 'office-pdf-output-too-large'}
            if not pdf_bytes.startswith(b'%PDF-'):
                return {'ok': False, 'error': 'office-invalid-pdf-output'}
            return self._render_pdf_via_poppler(
                data=pdf_bytes,
                pdftoppm=pdftoppm,
                pdfinfo=pdfinfo,
                max_pages=max_pages,
                cancel_event=cancel_event,
                converter_id='isolated-libreoffice-poppler',
            )

    def _render_pdf_via_poppler(
        self,
        *,
        data: bytes,
        pdftoppm: str,
        pdfinfo: str,
        max_pages: int,
        cancel_event: Optional[threading.Event],
        converter_id: str = 'isolated-poppler',
    ) -> Dict[str, Any]:
        with tempfile.TemporaryDirectory(prefix='veronica_pdf_') as tmp:
            root = Path(tmp)
            pdf_file = root / 'doc.pdf'
            pdf_file.write_bytes(data)
            rc_info, out_info, _ = run_isolated_command(
                [pdfinfo, '-f', '1', '-l', str(max_pages), str(pdf_file)],
                cwd=root,
                task_home=root,
                timeout_seconds=min(10.0, self._timeout),
                cancel_event=cancel_event,
            )
            if rc_info != 0:
                return {'ok': False, 'error': 'pdfinfo-failed', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}
            m = re.search(rb'^Pages:\s+(\d+)', out_info, re.M)
            if not m:
                return {'ok': False, 'error': 'pdfinfo-page-count-missing', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}
            total_pages = int(m.group(1))
            if total_pages <= 0:
                return {'ok': False, 'error': 'pdf-empty-pages', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}
            render_pages = min(total_pages, max_pages)
            crop_args = _poppler_exact_crop_args(out_info, render_pages=render_pages, dpi=144)
            rc_ppm, _, _ = run_isolated_command(
                [pdftoppm, '-png', '-r', '144', *crop_args, '-f', '1', '-l', str(render_pages), str(pdf_file), str(root / 'page')],
                cwd=root,
                task_home=root,
                timeout_seconds=self._timeout,
                cancel_event=cancel_event,
            )
            if rc_ppm != 0:
                return {'ok': False, 'error': 'pdftoppm-failed', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}

            # Exit code 0 is only an observation: validate every emitted page image independently
            page_files = sorted(root.glob('page-*.png'))
            if len(page_files) != render_pages:
                return {'ok': False, 'error': 'pdf-render-page-count-mismatch', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}
            rendered_pages: List[Dict[str, Any]] = []
            total_out = 0
            for idx, pf in enumerate(page_files, 1):
                if pf.is_symlink():
                    return {'ok': False, 'error': 'pdf-render-symlink-output'}
                remaining_budget = min(MAX_OUTPUT_IMAGE_BYTES, MAX_TOTAL_OUTPUT_BYTES - total_out)
                if remaining_budget <= 0:
                    return {'ok': False, 'error': 'pdf-render-total-output-budget-exceeded'}
                try:
                    raw_png = _read_bounded_output_file(
                        pf, remaining_budget, error_code='pdf-render-page-too-large'
                    )
                except ValueError:
                    return {'ok': False, 'error': 'pdf-render-page-too-large'}
                total_out += len(raw_png)
                mime, img_meta, img_err = inspect_image_header(raw_png)
                if mime != 'image/png' or img_err is not None:
                    return {'ok': False, 'error': 'pdf-render-invalid-png-output'}
                rendered_pages.append({
                    'page': idx,
                    'mime_type': 'image/png',
                    'width': img_meta.get('width', 0),
                    'height': img_meta.get('height', 0),
                    'sha256': hashlib.sha256(raw_png).hexdigest(),
                    'data_base64': base64.b64encode(raw_png).decode('ascii'),
                })
            return {
                'ok': True,
                'converter_id': converter_id,
                'converter_version': CONVERTER_VERSION,
                'capability_mode': 'isolated_full',
                'page_count': total_pages,
                'rendered_pages': rendered_pages,
                'truncated_pages': total_pages > render_pages,
                'degraded_reason': None,
            }

    def _render_pdf_via_macos_pdfkit(
        self,
        *,
        data: bytes,
        swift_bin: str,
        max_pages: int,
        cancel_event: Optional[threading.Event],
        converter_id: str = 'isolated-macos-pdfkit',
    ) -> Dict[str, Any]:
        """Isolated macOS PDFKit rasterizer fallback when Poppler is unavailable on Darwin hosts."""
        swift_script = (
            'import Foundation\n'
            'import PDFKit\n'
            'import CoreGraphics\n'
            'import ImageIO\n'
            'let args = CommandLine.arguments\n'
            'guard args.count >= 4, let maxPages = Int(args[3]), maxPages > 0 else { exit(2) }\n'
            'let inURL = URL(fileURLWithPath: args[1])\n'
            'let outDir = URL(fileURLWithPath: args[2], isDirectory: true)\n'
            'guard let doc = PDFDocument(url: inURL) else { exit(3) }\n'
            'let total = doc.pageCount\n'
            'guard total > 0 else { exit(4) }\n'
            'print("PAGES:\\(total)")\n'
            'let renderCount = min(total, maxPages)\n'
            'let scale: CGFloat = 2.0\n'
            'let colorSpace = CGColorSpaceCreateDeviceRGB()\n'
            'let bitmapInfo = CGImageAlphaInfo.premultipliedLast.rawValue\n'
            'for i in 0..<renderCount {\n'
            '  guard let page = doc.page(at: i) else { exit(5) }\n'
            '  let box = page.bounds(for: .mediaBox)\n'
            '  let w = max(1, min(3200, Int(ceil(box.width * scale))))\n'
            '  let h = max(1, min(4800, Int(ceil(box.height * scale))))\n'
            '  guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: colorSpace, bitmapInfo: bitmapInfo) else { exit(6) }\n'
            '  ctx.setFillColor(red: 1.0, green: 1.0, blue: 1.0, alpha: 1.0)\n'
            '  ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))\n'
            '  ctx.scaleBy(x: CGFloat(w) / max(1.0, box.width), y: CGFloat(h) / max(1.0, box.height))\n'
            '  ctx.translateBy(x: -box.origin.x, y: -box.origin.y)\n'
            '  page.draw(with: .mediaBox, to: ctx)\n'
            '  guard let img = ctx.makeImage() else { exit(7) }\n'
            '  let outURL = outDir.appendingPathComponent(String(format: "page-%04d.png", i + 1))\n'
            '  guard let dest = CGImageDestinationCreateWithURL(outURL as CFURL, "public.png" as CFString, 1, nil) else { exit(8) }\n'
            '  CGImageDestinationAddImage(dest, img, nil)\n'
            '  if !CGImageDestinationFinalize(dest) { exit(9) }\n'
            '}\n'
        )
        with tempfile.TemporaryDirectory(prefix='veronica_pdfkit_') as tmp:
            root = Path(tmp)
            pdf_file = root / 'doc.pdf'
            pdf_file.write_bytes(data)
            script_file = root / 'raster.swift'
            script_file.write_text(swift_script, encoding='utf-8')
            mod_cache = root / 'modcache'
            mod_cache.mkdir(mode=0o700)
            rc, out, _ = run_isolated_command(
                [
                    swift_bin,
                    '-module-cache-path',
                    str(mod_cache),
                    str(script_file),
                    str(pdf_file),
                    str(root),
                    str(max_pages),
                ],
                cwd=root,
                task_home=root,
                timeout_seconds=self._timeout,
                cancel_event=cancel_event,
            )
            if rc != 0:
                return {'ok': False, 'error': 'macos-pdfkit-failed', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}
            m = re.search(rb'^PAGES:(\d+)', out, re.M)
            if not m:
                return {'ok': False, 'error': 'macos-pdfkit-page-count-missing', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}
            total_pages = int(m.group(1))
            if total_pages <= 0:
                return {'ok': False, 'error': 'pdf-empty-pages', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}
            render_pages = min(total_pages, max_pages)
            page_files = sorted(root.glob('page-*.png'))
            if len(page_files) != render_pages:
                return {'ok': False, 'error': 'pdf-render-page-count-mismatch', 'converter_id': converter_id, 'converter_version': CONVERTER_VERSION}
            rendered_pages: List[Dict[str, Any]] = []
            total_out = 0
            for idx, pf in enumerate(page_files, 1):
                if pf.is_symlink():
                    return {'ok': False, 'error': 'pdf-render-symlink-output'}
                remaining_budget = min(MAX_OUTPUT_IMAGE_BYTES, MAX_TOTAL_OUTPUT_BYTES - total_out)
                if remaining_budget <= 0:
                    return {'ok': False, 'error': 'pdf-render-total-output-budget-exceeded'}
                try:
                    raw_png = _read_bounded_output_file(
                        pf, remaining_budget, error_code='pdf-render-page-too-large'
                    )
                except ValueError:
                    return {'ok': False, 'error': 'pdf-render-page-too-large'}
                total_out += len(raw_png)
                mime, img_meta, img_err = inspect_image_header(raw_png)
                if mime != 'image/png' or img_err is not None:
                    return {'ok': False, 'error': 'pdf-render-invalid-png-output'}
                rendered_pages.append({
                    'page': idx,
                    'mime_type': 'image/png',
                    'width': img_meta.get('width', 0),
                    'height': img_meta.get('height', 0),
                    'sha256': hashlib.sha256(raw_png).hexdigest(),
                    'data_base64': base64.b64encode(raw_png).decode('ascii'),
                })
            return {
                'ok': True,
                'converter_id': converter_id,
                'converter_version': CONVERTER_VERSION,
                'capability_mode': 'isolated_full',
                'page_count': total_pages,
                'rendered_pages': rendered_pages,
                'truncated_pages': total_pages > render_pages,
                'degraded_reason': None,
            }

    def _probe_media_via_ffprobe(
        self,
        *,
        data: bytes,
        ext: str,
        ffprobe: str,
        ffmpeg: Optional[str],
        cancel_event: Optional[threading.Event],
    ) -> Dict[str, Any]:
        safe_ext = re.sub(r'[^a-z0-9]', '', ext.lower()) or 'bin'
        with tempfile.TemporaryDirectory(prefix='veronica_media_') as tmp:
            root = Path(tmp)
            media_file = root / f'input.{safe_ext}'
            media_file.write_bytes(data)
            rc, out, _ = run_isolated_command(
                [
                    ffprobe,
                    '-v', 'error',
                    '-protocol_whitelist', 'file,pipe',
                    '-print_format', 'json',
                    '-show_format',
                    '-show_streams',
                    str(media_file),
                ],
                cwd=root,
                task_home=root,
                timeout_seconds=min(15.0, self._timeout),
                cancel_event=cancel_event,
            )
            if rc != 0:
                return {'ok': False, 'error': 'ffprobe-failed', 'converter_id': 'isolated-ffprobe', 'converter_version': CONVERTER_VERSION}
            doc = json.loads(out.decode('utf-8'))
            fmt_info = doc.get('format') or {}
            streams = doc.get('streams') or []
            fmt_name = str(fmt_info.get('format_name') or '')
            if any(bad in fmt_name.lower() for bad in ('hls', 'applehttp', 'concat', 'rtsp', 'http')):
                return {'ok': False, 'error': 'media-playlist-or-network-format-rejected'}
            video_codecs = [str(s.get('codec_name') or '') for s in streams if s.get('codec_type') == 'video']
            audio_codecs = [str(s.get('codec_name') or '') for s in streams if s.get('codec_type') == 'audio']
            duration_s = float(fmt_info.get('duration') or 0.0)
            browser_video_ok = all(c in ('h264', 'vp8', 'vp9', 'av1') for c in video_codecs) if video_codecs else True
            browser_audio_ok = all(c in ('aac', 'mp3', 'opus', 'vorbis', 'flac', 'pcm_s16le', 'pcm_u8') for c in audio_codecs) if audio_codecs else True

            poster_b64: Optional[str] = None
            if ffmpeg and video_codecs:
                poster_file = root / 'poster.png'
                rc_p, _, _ = run_isolated_command(
                    [
                        ffmpeg,
                        '-v', 'error',
                        '-protocol_whitelist', 'file,pipe',
                        '-i', str(media_file),
                        '-frames:v', '1',
                        '-vf', 'scale=min(640\\,iw):-2',
                        str(poster_file),
                    ],
                    cwd=root,
                    task_home=root,
                    timeout_seconds=min(15.0, self._timeout),
                    cancel_event=cancel_event,
                )
                if rc_p == 0 and poster_file.is_file() and not poster_file.is_symlink():
                    try:
                        p_raw = _read_bounded_output_file(
                            poster_file, MAX_OUTPUT_IMAGE_BYTES, error_code='media-poster-too-large'
                        )
                    except ValueError:
                        p_raw = b''
                    if p_raw:
                        mime, _, img_err = inspect_image_header(p_raw)
                        if mime == 'image/png' and img_err is None:
                            poster_b64 = base64.b64encode(p_raw).decode('ascii')

            return {
                'ok': True,
                'converter_id': 'isolated-ffprobe',
                'converter_version': CONVERTER_VERSION,
                'capability_mode': 'isolated_full',
                'media_metadata': {
                    'container': fmt_name,
                    'duration_seconds': round(duration_s, 3),
                    'video_codecs': video_codecs,
                    'audio_codecs': audio_codecs,
                    'browser_playable': bool(browser_video_ok and browser_audio_ok),
                    'seekable': True,
                },
                'poster_png_base64': poster_b64,
                'degraded_reason': None,
            }


# ── Sig v2 Signed Worker Dispatch (Boundary 1 <-> Boundary 3) ────────────────

def sign_worker_dispatch_headers(
    *,
    secret: str,
    method: str,
    path: str,
    body: bytes,
    bound_headers: Mapping[str, str],
    now_seconds: Optional[int] = None,
    nonce: Optional[str] = None,
) -> Dict[str, str]:
    ts = str(int(now_seconds if now_seconds is not None else time.time()))
    nonce_val = nonce or os.urandom(16).hex()
    body_sha = hashlib.sha256(body).hexdigest()
    norm = {k.strip().lower(): str(v).strip() for k, v in bound_headers.items()}
    signed_headers = ','.join(sorted(norm.keys()))
    v2_map = {
        'x-veronica-sig-version': '2',
        'x-veronica-signed-headers': signed_headers,
        **norm,
    }
    lines = [
        'veronica-hmac-req-v2',
        method.upper(),
        path,
        ts,
        nonce_val,
        body_sha,
        *(f'{k}:{v2_map[k]}' for k in sorted(v2_map.keys())),
    ]
    sig = hmac.new(secret.encode('utf-8'), '\n'.join(lines).encode('utf-8'), hashlib.sha256).hexdigest()
    out = {
        'X-Veronica-Sig-Version': '2',
        'X-Veronica-Signed-Headers': signed_headers,
        'X-Veronica-Timestamp': ts,
        'X-Veronica-Nonce': nonce_val,
        'X-Veronica-Signature': f'sha256:{sig}',
    }
    out.update(bound_headers)
    return out


MAX_REMOTE_WORKER_RESPONSE_BYTES = 48 * 1024 * 1024


class _TlsSniHTTPSConnection(http.client.HTTPSConnection):
    """HTTPSConnection connecting to a Pod IP while preserving the Service DNS name for TLS/SNI (P0-02)."""

    def __init__(
        self,
        connect_host: str,
        *,
        port: int,
        tls_server_hostname: str,
        timeout: float,
        context: Optional[ssl.SSLContext] = None,
    ) -> None:
        self._tls_server_hostname = tls_server_hostname
        super().__init__(
            connect_host,
            port=port,
            timeout=timeout,
            context=context or ssl.create_default_context(),
        )

    def connect(self) -> None:
        sock = socket.create_connection((self.host, self.port), self.timeout, self.source_address)
        self.sock = self._context.wrap_socket(sock, server_hostname=self._tls_server_hostname)


class RemotePreviewWorkerClient:
    """Private dispatcher calling Boundary-3 conversion replicas with Sig v2, open-holder tracking & failover (P0-02/P1-19)."""

    def __init__(
        self,
        *,
        base_url: str,
        shared_secret: str,
        timeout_seconds: float = 30.0,
        peers: Optional[Sequence[str]] = None,
        headless_service_host: Optional[str] = None,
        dns_resolver: Optional[Callable[[str, int], Sequence[str]]] = None,
        holder_store: Optional[Any] = None,
        ssl_context: Optional[ssl.SSLContext] = None,
    ) -> None:
        if not base_url or not base_url.startswith(('http://', 'https://')):
            raise ValueError('preview-worker-invalid-base-url')
        if not shared_secret or len(shared_secret) < 16:
            raise ValueError('preview-worker-invalid-secret')
        self._base_url = base_url.rstrip('/')
        parsed = urlparse.urlsplit(self._base_url)
        self._scheme = parsed.scheme
        self._service_host = parsed.hostname or '127.0.0.1'
        self._service_port = parsed.port or (443 if self._scheme == 'https' else 80)
        self._secret = shared_secret
        self._timeout = float(timeout_seconds)
        self._static_peers: List[str] = [p.strip().rstrip('/') for p in (peers or ()) if p and p.strip()]
        self._headless_host: str = (
            str(headless_service_host).strip()
            if headless_service_host is not None
            else os.environ.get('VERONICA_PREVIEW_WORKER_HEADLESS_HOST', '').strip()
        )
        self._dns_resolver = dns_resolver
        self._holder_store = holder_store
        self._ssl_context = ssl_context

        self._route_lock = threading.Lock()
        self._rr_index = 0
        # endpoint -> (worker_instance_id, fetched_monotonic)
        self._instance_cache: Dict[str, Tuple[str, float]] = {}
        # stage_id -> (worker_instance_id, endpoint, tls_sni_host)
        self._stage_affinity: Dict[str, Tuple[str, str, str]] = {}

    def _resolve_tls_sni_host(self, endpoint_url: str) -> str:
        """Preserve Service DNS name for TLS/SNI whenever endpoint_url connects directly to a Pod IP."""
        p = urlparse.urlsplit(endpoint_url)
        host = (p.hostname or '').strip()
        if not host:
            return self._service_host
        try:
            ipaddress.ip_address(host)
            return self._service_host
        except ValueError:
            return host

    def set_holder_store(self, holder_store: Any) -> None:
        self._holder_store = holder_store

    @property
    def capability_mode(self) -> str:
        return 'remote_isolated'

    def _discover_endpoints(self) -> List[Tuple[str, str]]:
        """Enumerate `(endpoint_url, tls_sni_host)` via Headless Service DNS or static peers (P0-02/P1-19)."""
        out: List[Tuple[str, str]] = []
        seen: set[str] = set()

        def _add(ep: str, sni_host: str) -> None:
            clean = ep.strip().rstrip('/')
            if clean and clean not in seen:
                seen.add(clean)
                out.append((clean, sni_host))

        # 1. Explicit headless service DNS A/AAAA resolution (connecting to each Pod IP with Service DNS SNI/Host)
        if self._headless_host:
            ips: List[str] = []
            try:
                if self._dns_resolver is not None:
                    ips = [str(ip).strip() for ip in self._dns_resolver(self._headless_host, self._service_port) if str(ip).strip()]
                else:
                    infos = socket.getaddrinfo(self._headless_host, self._service_port, type=socket.SOCK_STREAM)
                    for info in infos:
                        ip = str(info[4][0])
                        if ip not in ips:
                            ips.append(ip)
            except OSError:
                ips = []
            for ip in ips:
                host_part = f'[{ip}]' if ':' in ip and not ip.startswith('[') else ip
                _add(f'{self._scheme}://{host_part}:{self._service_port}', self._service_host)

        # 2. Static peers (constructor + VERONICA_PREVIEW_WORKER_PEERS env)
        env_peers = os.environ.get('VERONICA_PREVIEW_WORKER_PEERS', '').strip()
        raw_peers: List[str] = list(self._static_peers)
        if env_peers:
            for item in env_peers.split(','):
                if item.strip():
                    raw_peers.append(item.strip())
        for ep in raw_peers:
            _add(ep, self._resolve_tls_sni_host(ep))

        # 3. Always include configured base_url if neither headless nor static peers populated anything
        if not out:
            _add(self._base_url, self._service_host)
        elif not self._headless_host and self._base_url not in seen:
            out.insert(0, (self._base_url, self._service_host))
        return out

    def _open_direct_connection(
        self,
        endpoint_url: str,
        *,
        tls_sni_host: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> Tuple[http.client.HTTPConnection, str]:
        """Open a direct HTTP/HTTPS connection (zero redirects, zero env proxies, TLS/SNI preserved)."""
        parsed = urlparse.urlsplit(endpoint_url)
        connect_host = parsed.hostname or '127.0.0.1'
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)
        eff_timeout = float(timeout if timeout is not None else self._timeout)
        sni = (tls_sni_host or connect_host).strip()
        host_header = f'{sni}:{port}' if port not in (80, 443) else sni
        if parsed.scheme == 'https':
            conn: http.client.HTTPConnection = _TlsSniHTTPSConnection(
                connect_host,
                port=port,
                tls_server_hostname=sni,
                timeout=eff_timeout,
                context=self._ssl_context,
            )
        else:
            conn = http.client.HTTPConnection(connect_host, port=port, timeout=eff_timeout)
        return conn, host_header

    def _direct_request(
        self,
        *,
        endpoint_url: str,
        tls_sni_host: str,
        method: str,
        path: str,
        headers: Mapping[str, str],
        body: bytes = b'',
        timeout: Optional[float] = None,
        max_response_bytes: int = MAX_REMOTE_WORKER_RESPONSE_BYTES,
    ) -> Tuple[int, Dict[str, str], bytes]:
        """Execute a direct non-redirecting, proxy-free HTTP request to a specific worker endpoint."""
        conn, host_header = self._open_direct_connection(
            endpoint_url, tls_sni_host=tls_sni_host, timeout=timeout
        )
        try:
            req_headers = dict(headers)
            req_headers['Host'] = host_header
            if body or method in ('POST', 'PUT', 'PATCH'):
                req_headers.setdefault('Content-Length', str(len(body)))
            conn.request(method, path, body=body if body else None, headers=req_headers)
            resp = conn.getresponse()
            if 300 <= resp.status < 400:
                raise PermissionError(f'worker-http-redirect-rejected:{resp.status}')
            raw = resp.read(max_response_bytes + 1)
            if len(raw) > max_response_bytes:
                raise PermissionError('worker-response-exceeds-budget')
            resp_hdrs = {k.lower(): v for k, v in resp.getheaders()}
            return int(resp.status), resp_hdrs, raw
        finally:
            conn.close()

    def _probe_worker_instance_id(
        self,
        endpoint_url: str,
        tls_sni_host: str,
        *,
        force_refresh: bool = False,
    ) -> str:
        """Verify and return the live `worker_instance_id` for `endpoint_url` via `/healthz`."""
        now_m = time.monotonic()
        if not force_refresh:
            with self._route_lock:
                cached = self._instance_cache.get(endpoint_url)
                if cached is not None and (now_m - cached[1]) < 15.0:
                    return cached[0]
        status, _, raw = self._direct_request(
            endpoint_url=endpoint_url,
            tls_sni_host=tls_sni_host,
            method='GET',
            path='/healthz',
            headers={},
            timeout=min(self._timeout, 5.0),
            max_response_bytes=65536,
        )
        if status != 200:
            raise RuntimeError(f'worker-healthz-http-{status}')
        doc = json.loads(raw.decode('utf-8'))
        wid = str(doc.get('worker_instance_id') or '').strip()
        if not wid:
            raise PermissionError('worker-instance-id-missing')
        with self._route_lock:
            self._instance_cache[endpoint_url] = (wid, now_m)
        return wid

    def _ordered_candidate_endpoints(self) -> List[Tuple[str, str]]:
        """Return discovered endpoints rotated in round-robin order for load balancing & failover (P1-19)."""
        eps = self._discover_endpoints()
        if len(eps) <= 1:
            return eps
        with self._route_lock:
            idx = self._rr_index % len(eps)
            self._rr_index = (self._rr_index + 1) % len(eps)
        return eps[idx:] + eps[:idx]

    def _record_holder_open(
        self,
        *,
        worker_instance_id: str,
        worker_endpoint: str,
        job_id: str,
        attempt: int,
        tenant_id: str,
        scope_id: str,
        generation: int,
        state: str = 'active',
        stage_id: str = '',
    ) -> Optional[str]:
        if self._holder_store is None:
            return None
        scope_hash = hashlib.sha256(scope_id.encode('utf-8')).hexdigest()[:24] if scope_id else ''
        return self._holder_store.record_open_holder(
            worker_instance_id=worker_instance_id,
            worker_endpoint=worker_endpoint,
            job_id=job_id,
            attempt=int(attempt),
            tenant_id=tenant_id,
            scope_hash=scope_hash,
            scope_id=scope_id,
            generation=int(generation),
            state=state,
            stage_id=stage_id,
        )

    def _update_holder_state(
        self,
        holder_id: Optional[str],
        *,
        state: str,
        stage_id: Optional[str] = None,
        last_error: str = '',
    ) -> None:
        if not holder_id or self._holder_store is None:
            return
        self._holder_store.update_holder_state(
            holder_id=holder_id,
            state=state,
            stage_id=stage_id,
            last_error=last_error,
        )

    def probe_and_convert(
        self,
        *,
        tenant_id: str,
        session_id: str,
        job_id: str,
        attempt: int,
        source_version: str,
        policy_version: int,
        filename: str,
        data: bytes,
        detected_format: str,
        max_pages: int,
        session_generation: int = 0,
    ) -> Dict[str, Any]:
        expires_at = int(time.time()) + int(self._timeout)
        input_sha = hashlib.sha256(data).hexdigest()
        scope_id = session_id if (session_id.startswith('session:') or session_id.startswith('share:') or session_id.startswith('project:') or session_id.startswith('ext:')) else f'session:{session_id}'
        scope_hash = hashlib.sha256(scope_id.encode('utf-8')).hexdigest()[:24]
        payload = {
            'action': 'preview.convert',
            'job_id': job_id,
            'tenant_id': tenant_id,
            'session_id': session_id,
            'scope_hash': scope_hash,
            'session_generation': int(session_generation),
            'source_version': source_version,
            'attempt': attempt,
            'expires_at': expires_at,
            'policy_version': policy_version,
            'input_sha256': input_sha,
            'filename': filename,
            'detected_format': detected_format,
            'max_pages': max_pages,
            'data_base64': base64.b64encode(data).decode('ascii'),
        }
        body = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
        path = '/internal/v1/convert'
        candidates = self._ordered_candidate_endpoints()
        last_exc: Optional[BaseException] = None
        for idx, (ep, sni) in enumerate(candidates):
            cur_attempt = int(attempt) + idx
            if idx > 0:
                payload['attempt'] = cur_attempt
                body = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
            try:
                wid = self._probe_worker_instance_id(ep, sni)
            except Exception as exc:
                last_exc = exc
                continue
            holder_id = self._record_holder_open(
                worker_instance_id=wid,
                worker_endpoint=ep,
                job_id=job_id,
                attempt=cur_attempt,
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=int(session_generation),
                state='active',
            )
            bound = {
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Job-Id': job_id,
                'X-Veronica-Attempt': str(cur_attempt),
                'X-Veronica-Expires-At': str(expires_at),
                'X-Veronica-Input-Sha256': input_sha,
            }
            headers = sign_worker_dispatch_headers(
                secret=self._secret,
                method='POST',
                path=path,
                body=body,
                bound_headers=bound,
            )
            headers['Content-Type'] = 'application/json; charset=utf-8'
            try:
                status, _, raw = self._direct_request(
                    endpoint_url=ep,
                    tls_sni_host=sni,
                    method='POST',
                    path=path,
                    headers=headers,
                    body=body,
                )
            except (TimeoutError, socket.timeout, OSError, http.client.HTTPException) as exc:
                # Transport failure/timeout AFTER plaintext dispatch -> mark unconfirmed and failover
                self._update_holder_state(holder_id, state='unconfirmed', last_error=str(exc)[:160])
                last_exc = exc
                continue
            try:
                result = json.loads(raw.decode('utf-8'))
            except Exception as exc:
                self._update_holder_state(holder_id, state='unconfirmed', last_error=f'invalid-json:{type(exc).__name__}')
                raise RuntimeError(f'worker-convert-invalid-response:http-{status}') from exc
            resp_wid = str(result.get('worker_instance_id') or '')
            if result.get('plaintext_cleaned') is True and resp_wid == wid:
                self._update_holder_state(holder_id, state='worker_cleaned')
            else:
                self._update_holder_state(holder_id, state='unconfirmed', last_error='plaintext-cleanup-unconfirmed')
            if status >= 400 and status != 422:
                raise urlerror.HTTPError(f'{ep}{path}', status, f'worker-convert-http-{status}', None, None)
            if status not in (200, 422):
                raise RuntimeError(f'worker-convert-http-{status}')
            # Strictly validate returned manifest ownership, attempt, tenant, policy version (including 0) & output pages
            res_attempt = result.get('attempt')
            res_policy_ver = result.get('policy_version')
            if (
                result.get('job_id') != job_id
                or result.get('input_sha256') != input_sha
                or result.get('tenant_id') != tenant_id
                or type(res_attempt) is not int
                or res_attempt != cur_attempt
                or type(res_policy_ver) is not int
                or res_policy_ver != policy_version
            ):
                raise PermissionError('worker-output-manifest-mismatch')
            rendered = result.get('rendered_pages')
            if isinstance(rendered, list):
                if len(rendered) > max_pages:
                    raise PermissionError('worker-output-page-count-exceeded')
                total_img = 0
                for pg in rendered:
                    if not isinstance(pg, dict) or not isinstance(pg.get('data_base64'), str):
                        raise PermissionError('worker-output-invalid-page')
                    png_bytes = base64.b64decode(pg['data_base64'], validate=True)
                    total_img += len(png_bytes)
                    if len(png_bytes) > MAX_OUTPUT_IMAGE_BYTES or total_img > MAX_TOTAL_OUTPUT_BYTES:
                        raise PermissionError('worker-output-image-budget-exceeded')
                    mime, _, err = inspect_image_header(png_bytes)
                    if mime != 'image/png' or err is not None:
                        raise PermissionError('worker-output-invalid-png')
            return result
        raise RuntimeError(f'worker-all-endpoints-unavailable:{last_exc}')

    def cancel_job(self, *, tenant_id: str, job_id: str, attempt: Optional[int] = None) -> bool:
        """Propagate job cancellation to all discovered Boundary-3 worker replicas."""
        path = f'/internal/v1/jobs/{job_id}/cancel'
        payload_doc: Dict[str, Any] = {'tenant_id': tenant_id, 'job_id': job_id}
        if attempt is not None:
            payload_doc['attempt'] = int(attempt)
        body = json.dumps(payload_doc, sort_keys=True, separators=(',', ':')).encode('utf-8')
        any_cancelled = False
        for ep, sni in self._discover_endpoints():
            bound = {
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Job-Id': job_id,
                'X-Veronica-Expires-At': str(int(time.time()) + 30),
            }
            if attempt is not None:
                bound['X-Veronica-Attempt'] = str(int(attempt))
            headers = sign_worker_dispatch_headers(
                secret=self._secret,
                method='POST',
                path=path,
                body=body,
                bound_headers=bound,
            )
            headers['Content-Type'] = 'application/json; charset=utf-8'
            try:
                status, _, raw = self._direct_request(
                    endpoint_url=ep,
                    tls_sni_host=sni,
                    method='POST',
                    path=path,
                    headers=headers,
                    body=body,
                    timeout=min(self._timeout, 5.0),
                    max_response_bytes=65536,
                )
                if status == 200:
                    doc = json.loads(raw.decode('utf-8'))
                    if bool(doc.get('cancelled')):
                        any_cancelled = True
            except Exception:
                continue
        return any_cancelled

    def _stream_binary_post(
        self,
        *,
        path: str,
        bound_headers: Mapping[str, str],
        file_path: Optional[Path] = None,
        content_type: str = 'application/octet-stream',
        timeout: Optional[float] = None,
        endpoint_url: Optional[str] = None,
        tls_sni_host: Optional[str] = None,
    ) -> Any:
        """Send a raw binary file stream with Sig v2 bound to `X-Veronica-Input-Sha256` (O(1) client RAM, no proxy/redirects)."""
        ep = endpoint_url or self._base_url
        sni = tls_sni_host or self._service_host
        conn, host_header = self._open_direct_connection(ep, tls_sni_host=sni, timeout=timeout)
        file_size = os.path.getsize(file_path) if file_path is not None else 0
        headers = sign_worker_dispatch_headers(
            secret=self._secret,
            method='POST',
            path=path,
            body=b'',
            bound_headers=bound_headers,
        )
        headers['Host'] = host_header
        headers['Content-Type'] = content_type
        headers['Content-Length'] = str(file_size)
        headers['X-Veronica-Stream-Body-Hash'] = 'header-sha256'
        conn.putrequest('POST', path, skip_host=True)
        for k, v in headers.items():
            conn.putheader(k, v)
        conn.endheaders()
        if file_path is not None and file_size > 0:
            with open(file_path, 'rb') as fp:
                while True:
                    piece = fp.read(256 * 1024)
                    if not piece:
                        break
                    conn.send(piece)
        resp = conn.getresponse()
        if 300 <= resp.status < 400:
            conn.close()
            raise PermissionError(f'worker-http-redirect-rejected:{resp.status}')
        return conn, resp

    def stage_pdf_stream(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        job_id: str,
        attempt: int,
        policy_version: int,
        input_sha256: str,
        file_path: Path,
        session_generation: int = 0,
    ) -> Dict[str, Any]:
        """Stream a verified PDF file to a Worker replica's stage store with persisted open holder & affinity."""
        path = '/internal/v1/stage'
        expires_at = int(time.time()) + int(self._timeout)
        scope_hash = hashlib.sha256(scope_id.encode('utf-8')).hexdigest()[:24]
        candidates = self._ordered_candidate_endpoints()
        last_exc: Optional[BaseException] = None
        for idx, (ep, sni) in enumerate(candidates):
            cur_attempt = int(attempt) + idx
            try:
                wid = self._probe_worker_instance_id(ep, sni)
            except Exception as exc:
                last_exc = exc
                continue
            holder_id = self._record_holder_open(
                worker_instance_id=wid,
                worker_endpoint=ep,
                job_id=job_id,
                attempt=cur_attempt,
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=int(session_generation),
                state='staged',
            )
            bound = {
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Scope-Hash': scope_hash,
                'X-Veronica-Job-Id': job_id,
                'X-Veronica-Attempt': str(cur_attempt),
                'X-Veronica-Expires-At': str(expires_at),
                'X-Veronica-Policy-Version': str(int(policy_version)),
                'X-Veronica-Input-Sha256': input_sha256,
            }
            if int(session_generation) > 0:
                bound['X-Veronica-Session-Generation'] = str(int(session_generation))
            try:
                conn, resp = self._stream_binary_post(
                    path=path,
                    bound_headers=bound,
                    file_path=file_path,
                    content_type='application/pdf',
                    endpoint_url=ep,
                    tls_sni_host=sni,
                )
                try:
                    if resp.status != 200:
                        if resp.status == 409:
                            self._update_holder_state(holder_id, state='worker_cleaned')
                            raise PermissionError('worker-stage-scope-purged')
                        self._update_holder_state(holder_id, state='unconfirmed', last_error=f'http-{resp.status}')
                        raise RuntimeError(f'worker-stage-http-{resp.status}')
                    doc = json.loads(resp.read(65536).decode('utf-8'))
                finally:
                    conn.close()
            except PermissionError:
                raise
            except (TimeoutError, socket.timeout, OSError, http.client.HTTPException) as exc:
                self._update_holder_state(holder_id, state='unconfirmed', last_error=str(exc)[:160])
                last_exc = exc
                continue
            stage_id = str(doc.get('stage_id') or '')
            resp_wid = str(doc.get('worker_instance_id') or '')
            if doc.get('input_sha256') != input_sha256 or not stage_id or (resp_wid and resp_wid != wid):
                self._update_holder_state(holder_id, state='unconfirmed', last_error='invalid-stage-response')
                raise PermissionError('worker-stage-response-invalid')
            self._update_holder_state(holder_id, state='staged', stage_id=stage_id)
            with self._route_lock:
                self._stage_affinity[stage_id] = (wid, ep, sni)
            doc['worker_instance_id'] = wid
            doc['worker_endpoint'] = ep
            return doc
        raise RuntimeError(f'worker-stage-all-endpoints-unavailable:{last_exc}')

    def probe_file(
        self,
        *,
        tenant_id: str,
        job_id: str,
        attempt: int,
        policy_version: int,
        filename: str,
        file_path: Path,
        detected_format: str,
        input_sha256: str,
        scope_id: str = '',
        session_generation: int = 0,
    ) -> Dict[str, Any]:
        """Probe file metadata via Worker's streaming binary `/internal/v1/probe` endpoint with holder tracking."""
        path = '/internal/v1/probe'
        expires_at = int(time.time()) + int(self._timeout)
        scope_hash = hashlib.sha256(scope_id.encode('utf-8')).hexdigest()[:24] if scope_id else ''
        candidates = self._ordered_candidate_endpoints()
        last_exc: Optional[BaseException] = None
        for idx, (ep, sni) in enumerate(candidates):
            cur_attempt = int(attempt) + idx
            try:
                wid = self._probe_worker_instance_id(ep, sni)
            except Exception as exc:
                last_exc = exc
                continue
            holder_id = self._record_holder_open(
                worker_instance_id=wid,
                worker_endpoint=ep,
                job_id=job_id,
                attempt=cur_attempt,
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=int(session_generation),
                state='active',
            )
            bound = {
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Job-Id': job_id,
                'X-Veronica-Attempt': str(cur_attempt),
                'X-Veronica-Expires-At': str(expires_at),
                'X-Veronica-Policy-Version': str(int(policy_version)),
                'X-Veronica-Input-Sha256': input_sha256,
                'X-Veronica-Format': detected_format,
                'X-Veronica-Filename': re.sub(r'[^A-Za-z0-9._-]', '_', Path(filename).name)[:120] or 'doc',
            }
            if scope_hash:
                bound['X-Veronica-Scope-Hash'] = scope_hash
            if int(session_generation) > 0:
                bound['X-Veronica-Session-Generation'] = str(int(session_generation))
            try:
                conn, resp = self._stream_binary_post(
                    path=path,
                    bound_headers=bound,
                    file_path=file_path,
                    content_type='application/octet-stream',
                    endpoint_url=ep,
                    tls_sni_host=sni,
                )
                try:
                    raw = resp.read(2 * 1024 * 1024 + 1)
                    if len(raw) > 2 * 1024 * 1024:
                        raise PermissionError('worker-probe-response-too-large')
                finally:
                    conn.close()
            except (TimeoutError, socket.timeout, OSError, http.client.HTTPException) as exc:
                self._update_holder_state(holder_id, state='unconfirmed', last_error=str(exc)[:160])
                last_exc = exc
                continue
            try:
                res = json.loads(raw.decode('utf-8'))
            except Exception as exc:
                self._update_holder_state(holder_id, state='unconfirmed', last_error=f'invalid-json:{type(exc).__name__}')
                raise RuntimeError('worker-probe-invalid-response') from exc
            if res.get('plaintext_cleaned') is True and str(res.get('worker_instance_id') or '') == wid:
                self._update_holder_state(holder_id, state='worker_cleaned')
            else:
                self._update_holder_state(holder_id, state='unconfirmed', last_error='plaintext-cleanup-unconfirmed')
            if (
                res.get('job_id') != job_id
                or res.get('tenant_id') != tenant_id
                or res.get('input_sha256') != input_sha256
                or type(res.get('attempt')) is not int
                or res.get('attempt') != cur_attempt
                or type(res.get('policy_version')) is not int
                or res.get('policy_version') != int(policy_version)
            ):
                raise PermissionError('worker-probe-manifest-mismatch')
            return res
        raise RuntimeError(f'worker-probe-all-endpoints-unavailable:{last_exc}')

    def convert_to_pdf_file(
        self,
        *,
        tenant_id: str,
        job_id: str,
        attempt: int,
        policy_version: int,
        detected_format: str,
        input_sha256: str,
        src_path: Path,
        dest_pdf: Path,
        scope_id: str = '',
        session_generation: int = 0,
    ) -> Tuple[bool, str, str]:
        """Stream Office doc to `/internal/v1/convert-to-pdf` with holder tracking & cleanup confirmation."""
        path = '/internal/v1/convert-to-pdf'
        expires_at = int(time.time()) + int(self._timeout)
        scope_hash = hashlib.sha256(scope_id.encode('utf-8')).hexdigest()[:24] if scope_id else ''
        candidates = self._ordered_candidate_endpoints()
        last_err = 'worker-all-endpoints-unavailable'
        for idx, (ep, sni) in enumerate(candidates):
            cur_attempt = int(attempt) + idx
            try:
                wid = self._probe_worker_instance_id(ep, sni)
            except Exception as exc:
                last_err = str(exc)[:120]
                continue
            holder_id = self._record_holder_open(
                worker_instance_id=wid,
                worker_endpoint=ep,
                job_id=job_id,
                attempt=cur_attempt,
                tenant_id=tenant_id,
                scope_id=scope_id,
                generation=int(session_generation),
                state='active',
            )
            bound = {
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Job-Id': job_id,
                'X-Veronica-Attempt': str(cur_attempt),
                'X-Veronica-Expires-At': str(expires_at),
                'X-Veronica-Policy-Version': str(int(policy_version)),
                'X-Veronica-Input-Sha256': input_sha256,
                'X-Veronica-Format': detected_format,
            }
            if scope_hash:
                bound['X-Veronica-Scope-Hash'] = scope_hash
            if int(session_generation) > 0:
                bound['X-Veronica-Session-Generation'] = str(int(session_generation))
            try:
                conn, resp = self._stream_binary_post(
                    path=path,
                    bound_headers=bound,
                    file_path=src_path,
                    content_type='application/octet-stream',
                    endpoint_url=ep,
                    tls_sni_host=sni,
                )
            except (TimeoutError, socket.timeout, OSError, http.client.HTTPException) as exc:
                self._update_holder_state(holder_id, state='unconfirmed', last_error=str(exc)[:160])
                last_err = str(exc)[:120]
                continue
            try:
                resp_wid = (resp.getheader('X-Veronica-Worker-Instance-Id') or '').strip()
                cleaned_hdr = (resp.getheader('X-Veronica-Plaintext-Cleaned') or '').strip().lower() == 'true'
                if cleaned_hdr and resp_wid == wid:
                    self._update_holder_state(holder_id, state='worker_cleaned')
                else:
                    self._update_holder_state(holder_id, state='unconfirmed', last_error='plaintext-cleanup-unconfirmed')
                if resp.status != 200:
                    return False, '', f'worker-convert-pdf-http-{resp.status}'
                expected_out_sha = (resp.getheader('X-Veronica-Output-Sha256') or '').strip().lower()
                raw_cl = (resp.getheader('Content-Length') or '').strip()
                expected_len = int(raw_cl) if raw_cl.isdigit() else None
                if len(expected_out_sha) != 64:
                    return False, '', 'worker-pdf-output-digest-missing'
                h = hashlib.sha256()
                written = 0
                fd = os.open(dest_pdf, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
                with os.fdopen(fd, 'wb') as fp:
                    while True:
                        piece = resp.read(256 * 1024)
                        if not piece:
                            break
                        written += len(piece)
                        if written > MAX_WORKER_INPUT_BYTES:
                            raise PermissionError('worker-pdf-output-too-large')
                        h.update(piece)
                        fp.write(piece)
                    fp.flush()
                    os.fsync(fd)
                got_sha = h.hexdigest()
                if (expected_len is not None and written != expected_len) or got_sha != expected_out_sha:
                    dest_pdf.unlink(missing_ok=True)
                    return False, '', 'worker-pdf-output-digest-mismatch'
                with open(dest_pdf, 'rb') as fp:
                    if not fp.read(5).startswith(b'%PDF-'):
                        dest_pdf.unlink(missing_ok=True)
                        return False, '', 'worker-invalid-pdf-output'
                return True, got_sha, ''
            finally:
                conn.close()
        return False, '', last_err

    def render_pdf_window(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        job_id: str,
        attempt: int,
        policy_version: int,
        input_sha256: str,
        page_start: int,
        page_end: int,
        dpi: int = 144,
        pdf_path: Optional[Path] = None,
        stage_id: Optional[str] = None,
        session_generation: int = 0,
    ) -> Tuple[Dict[str, Any], List[Tuple[int, bytes, Dict[str, Any]]]]:
        """Invoke `/internal/v1/render-window` honoring `stage_id -> worker_instance_id` affinity & failover."""
        if not stage_id and pdf_path is None:
            raise ValueError('render-window-requires-pdf-or-stage-id')
        path = '/internal/v1/render-window'
        expires_at = int(time.time()) + int(self._timeout)
        scope_hash = hashlib.sha256(scope_id.encode('utf-8')).hexdigest()[:24]

        # Route with stage_id -> worker_instance_id affinity when stage_id is provided
        if stage_id:
            with self._route_lock:
                aff = self._stage_affinity.get(stage_id)
            if aff is not None:
                _aff_wid, aff_ep, aff_sni = aff
                candidates: List[Tuple[str, str]] = [(aff_ep, aff_sni)]
            else:
                candidates = self._ordered_candidate_endpoints()
        else:
            candidates = self._ordered_candidate_endpoints()

        last_exc: Optional[BaseException] = None
        for idx, (ep, sni) in enumerate(candidates):
            cur_attempt = int(attempt) + idx
            try:
                wid = self._probe_worker_instance_id(ep, sni)
            except Exception as exc:
                last_exc = exc
                if stage_id:
                    raise FileNotFoundError('worker-stage-not-found') from exc
                continue
            if stage_id:
                with self._route_lock:
                    aff = self._stage_affinity.get(stage_id)
                if aff is not None and aff[0] != wid:
                    # Pod behind IP restarted with a new worker_instance_id -> stage is gone
                    raise FileNotFoundError('worker-stage-not-found')
            holder_id = None
            if not stage_id:
                holder_id = self._record_holder_open(
                    worker_instance_id=wid,
                    worker_endpoint=ep,
                    job_id=job_id,
                    attempt=cur_attempt,
                    tenant_id=tenant_id,
                    scope_id=scope_id,
                    generation=int(session_generation),
                    state='active',
                )
            bound = {
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Scope-Hash': scope_hash,
                'X-Veronica-Job-Id': job_id,
                'X-Veronica-Attempt': str(cur_attempt),
                'X-Veronica-Expires-At': str(expires_at),
                'X-Veronica-Policy-Version': str(int(policy_version)),
                'X-Veronica-Input-Sha256': input_sha256,
                'X-Veronica-Page-Start': str(int(page_start)),
                'X-Veronica-Page-End': str(int(page_end)),
                'X-Veronica-Render-Dpi': str(int(dpi)),
            }
            if int(session_generation) > 0:
                bound['X-Veronica-Session-Generation'] = str(int(session_generation))
            if stage_id:
                bound['X-Veronica-Stage-Id'] = stage_id
            try:
                conn, resp = self._stream_binary_post(
                    path=path,
                    bound_headers=bound,
                    file_path=None if stage_id else pdf_path,
                    content_type='application/pdf',
                    endpoint_url=ep,
                    tls_sni_host=sni,
                )
            except (TimeoutError, socket.timeout, OSError, http.client.HTTPException) as exc:
                self._update_holder_state(holder_id, state='unconfirmed', last_error=str(exc)[:160])
                last_exc = exc
                if stage_id:
                    raise FileNotFoundError('worker-stage-not-found') from exc
                continue
            try:
                resp_wid = (resp.getheader('X-Veronica-Worker-Instance-Id') or '').strip()
                cleaned_hdr = (resp.getheader('X-Veronica-Plaintext-Cleaned') or '').strip().lower() == 'true'
                if holder_id is not None:
                    if cleaned_hdr and resp_wid == wid:
                        self._update_holder_state(holder_id, state='worker_cleaned')
                    else:
                        self._update_holder_state(holder_id, state='unconfirmed', last_error='plaintext-cleanup-unconfirmed')
                if resp.status == 404 and stage_id:
                    raise FileNotFoundError('worker-stage-not-found')
                if resp.status != 200:
                    raise RuntimeError(f'worker-render-window-http-{resp.status}')
                return decode_vpwg_frame_stream(
                    resp.read,
                    expected_job_id=job_id,
                    expected_tenant_id=tenant_id,
                    expected_attempt=cur_attempt,
                    expected_policy_version=int(policy_version),
                    expected_input_sha256=input_sha256,
                    expected_pages=list(range(int(page_start), int(page_end) + 1)),
                    expected_dpi=int(dpi),
                )
            finally:
                conn.close()
        raise RuntimeError(f'worker-render-window-all-endpoints-unavailable:{last_exc}')

    def purge_scope_with_holders(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        erased_generation: int,
        open_holders: Sequence[Mapping[str, Any]] = (),
    ) -> Dict[str, Any]:
        """Purge `open_holders (active|staged|unconfirmed) ∪ discovered instances` with strict instance+generation receipts (P0-02)."""
        path = '/internal/v1/scopes/purge'
        scope_hash = hashlib.sha256(scope_id.encode('utf-8')).hexdigest()[:24]
        erased_gen_int = int(erased_generation)
        body = json.dumps(
            {'tenant_id': tenant_id, 'scope_hash': scope_hash, 'erased_generation': erased_gen_int},
            sort_keys=True, separators=(',', ':'),
        ).encode('utf-8')

        discovered = self._discover_endpoints()
        target_map: Dict[str, str] = {}
        for ep, sni in discovered:
            target_map[ep] = sni
        required_holder_ids: set[str] = set()
        for h in open_holders:
            wid = str(h.get('worker_instance_id') or '').strip()
            if wid:
                required_holder_ids.add(wid)
            hep = str(h.get('worker_endpoint') or '').strip().rstrip('/')
            if hep and hep not in target_map:
                target_map[hep] = self._resolve_tls_sni_host(hep)

        cleaned_instance_ids: set[str] = set()
        discovered_all_ok = True
        errors: List[str] = []

        for ep, sni in target_map.items():
            bound = {
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Scope-Hash': scope_hash,
                'X-Veronica-Expires-At': str(int(time.time()) + 30),
            }
            headers = sign_worker_dispatch_headers(
                secret=self._secret, method='POST', path=path, body=body, bound_headers=bound
            )
            headers['Content-Type'] = 'application/json; charset=utf-8'
            try:
                status, _, raw = self._direct_request(
                    endpoint_url=ep,
                    tls_sni_host=sni,
                    method='POST',
                    path=path,
                    headers=headers,
                    body=body,
                    timeout=min(self._timeout, 5.0),
                    max_response_bytes=65536,
                )
                doc = json.loads(raw.decode('utf-8'))
                resp_wid = str(doc.get('worker_instance_id') or '').strip()
                resp_gen = int(doc.get('erased_generation') or 0)
                in_use = int(doc.get('in_use_pending') or 0)
                if (
                    status == 200
                    and doc.get('ok') is True
                    and in_use == 0
                    and resp_gen >= erased_gen_int
                    and resp_wid
                ):
                    cleaned_instance_ids.add(resp_wid)
                else:
                    if ep in {d_ep for d_ep, _ in discovered}:
                        discovered_all_ok = False
                    errors.append(f'{ep}:status={status}:in_use={in_use}:gen={resp_gen}')
            except Exception as exc:
                if ep in {d_ep for d_ep, _ in discovered}:
                    discovered_all_ok = False
                errors.append(f'{ep}:{type(exc).__name__}')

        unresolved_holders = sorted(required_holder_ids - cleaned_instance_ids)
        # Clear local stage affinity entries for cleaned instances
        if cleaned_instance_ids:
            with self._route_lock:
                for sid in [k for k, (w, _, _) in self._stage_affinity.items() if w in cleaned_instance_ids]:
                    self._stage_affinity.pop(sid, None)

        if not discovered_all_ok or unresolved_holders:
            reason = (
                f'cleanup_unknown:unresolved_open_holders={",".join(unresolved_holders)}'
                if unresolved_holders
                else f'cleanup_pending:discovered_errors={";".join(errors)[:160]}'
            )
            return {
                'ok': False,
                'reason': reason,
                'cleaned_instance_ids': sorted(cleaned_instance_ids),
                'unresolved_holders': unresolved_holders,
                'errors': errors,
            }
        return {
            'ok': True,
            'reason': '',
            'cleaned_instance_ids': sorted(cleaned_instance_ids),
            'unresolved_holders': [],
            'errors': [],
        }

    def purge_scope(self, *, tenant_id: str, scope_id: str, erased_generation: int = 0) -> bool:
        """Broadcast Sig v2 stage purge to all open holders & discovered worker replicas (BP03R2)."""
        open_holders: Sequence[Mapping[str, Any]] = ()
        if self._holder_store is not None and hasattr(self._holder_store, 'list_open_holders'):
            open_holders = self._holder_store.list_open_holders(
                tenant_id=tenant_id,
                scope_id=scope_id,
                erased_generation=int(erased_generation),
            )
        res = self.purge_scope_with_holders(
            tenant_id=tenant_id,
            scope_id=scope_id,
            erased_generation=int(erased_generation),
            open_holders=open_holders,
        )
        return bool(res.get('ok', False))


def create_preview_worker_server(
    *,
    host: str = '127.0.0.1',
    port: int = 8091,
    shared_secret: str,
    nonce_store: Optional[NonceStorePort] = None,
    worker: Optional[IsolatedLocalConversionWorker] = None,
    max_preauth_receive_bytes: int = 96 * 1024 * 1024,
    worker_instance_id: Optional[str] = None,
    sweep_tmp_on_startup: bool = True,
) -> ThreadingHTTPServer:
    """Create the standalone Boundary-3 HTTP conversion service secured with Sig v2."""
    instance_id = str(worker_instance_id).strip() if worker_instance_id else f'wrk_{uuid4().hex}'
    verifier = InterserviceAuthVerifier(
        shared_secret,
        nonce_store=nonce_store or InMemoryNonceStore(),
    )
    local_worker = worker or IsolatedLocalConversionWorker()
    stage_store = WorkerStageStore()
    if sweep_tmp_on_startup:
        _sweep_residual_worker_tmp_dirs(exclude_paths=(stage_store._dir,))
    disk_budget = _WorkerDiskBudget()
    preauth_budget = _PreAuthReceiveBudget(max_bytes=max_preauth_receive_bytes)

    def _collect_unique_headers(raw_hdrs: Any) -> Dict[str, str]:
        """Convert raw HTTPMessage headers while strictly rejecting duplicate security headers (P0-08)."""
        pairs = list(raw_hdrs.items())
        seen: Dict[str, str] = {}
        for k, v in pairs:
            lk = str(k).strip().lower()
            if lk in seen:
                if lk in ('content-length', 'content-type', 'transfer-encoding') or lk.startswith('x-veronica-'):
                    raise PermissionError(f'worker-duplicate-header:{lk}')
            seen[lk] = str(v).strip()
        return seen

    class _Handler(BaseHTTPRequestHandler):
        timeout = 30.0
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, status: int, doc: Mapping[str, Any]) -> None:
            raw = json.dumps(doc, sort_keys=True, separators=(',', ':')).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('X-Veronica-Worker-Instance-Id', instance_id)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path == '/healthz':
                self._send_json(200, {
                    'ok': True,
                    'service': 'veronica-preview-worker',
                    'worker_instance_id': instance_id,
                    'capability_mode': local_worker.capability_mode,
                    'converter_version': CONVERTER_VERSION,
                })
                return
            self._send_json(404, {'error': 'not-found'})

        def do_POST(self) -> None:
            try:
                uh = _collect_unique_headers(self.headers)
            except PermissionError as exc:
                self._send_json(400, {'error': str(exc)})
                return

            # BP03R2 scope purge endpoint: POST /internal/v1/scopes/purge
            if self.path == '/internal/v1/scopes/purge':
                try:
                    length = int(uh.get('content-length') or '0')
                except ValueError:
                    self._send_json(400, {'error': 'invalid-content-length'})
                    return
                if length <= 0 or length > 16 * 1024:
                    self._send_json(413, {'error': 'payload-too-large'})
                    return
                if not preauth_budget.try_reserve(length):
                    self._send_json(429, {'error': 'worker-preauth-receive-budget-exceeded'})
                    return
                try:
                    body = self.rfile.read(length)
                    verifier.verify(
                        'POST', self.path, list(self.headers.items()), body,
                        extra_signed_headers=('X-Veronica-Tenant-Id', 'X-Veronica-Scope-Hash', 'X-Veronica-Expires-At'),
                        require_v2=True,
                    )
                    if int(uh.get('x-veronica-expires-at') or '0') < int(time.time()):
                        self._send_json(401, {'error': 'worker-task-expired'})
                        return
                except PermissionError as exc:
                    self._send_json(401, {'error': str(exc)})
                    return
                finally:
                    preauth_budget.release(length)
                req_doc = json.loads(body.decode('utf-8'))
                tid = str(req_doc.get('tenant_id') or '')
                sh = str(req_doc.get('scope_hash') or '')
                erased_gen = int(req_doc.get('erased_generation') or 0)
                if tid != uh.get('x-veronica-tenant-id') or sh != uh.get('x-veronica-scope-hash'):
                    self._send_json(403, {'error': 'worker-purge-header-mismatch'})
                    return
                try:
                    removed, in_use_pending, active_jobs = stage_store.purge_scope_detailed(
                        tenant_id=tid, scope_hash=sh, erased_generation=erased_gen
                    )
                    for aj_id, aj_att in active_jobs:
                        local_worker.cancel_job(tenant_id=tid, job_id=aj_id, attempt=aj_att)
                except OSError:
                    self._send_json(500, {'ok': False, 'worker_instance_id': instance_id, 'error': 'worker-stage-purge-io-error'})
                    return
                self._send_json(200, {
                    'ok': True,
                    'worker_instance_id': instance_id,
                    'erased_generation': erased_gen,
                    'removed': removed,
                    'in_use_pending': in_use_pending,
                })
                return

            # Active job cancellation endpoint: POST /internal/v1/jobs/<job_id>/cancel
            if self.path.startswith('/internal/v1/jobs/') and self.path.endswith('/cancel'):
                job_id_seg = self.path[len('/internal/v1/jobs/'):-len('/cancel')].strip('/')
                if not job_id_seg or '/' in job_id_seg:
                    self._send_json(400, {'error': 'invalid-job-id'})
                    return
                try:
                    length = int(uh.get('content-length') or '0')
                except ValueError:
                    self._send_json(400, {'error': 'invalid-content-length'})
                    return
                if length <= 0 or length > 64 * 1024:
                    self._send_json(413, {'error': 'payload-too-large'})
                    return
                if not preauth_budget.try_reserve(length):
                    self._send_json(429, {'error': 'worker-preauth-receive-budget-exceeded'})
                    return
                try:
                    body = self.rfile.read(length)
                    verifier.verify(
                        'POST',
                        self.path,
                        list(self.headers.items()),
                        body,
                        extra_signed_headers=('X-Veronica-Tenant-Id', 'X-Veronica-Job-Id', 'X-Veronica-Expires-At'),
                        require_v2=True,
                    )
                except PermissionError as exc:
                    self._send_json(401, {'error': str(exc)})
                    return
                finally:
                    preauth_budget.release(length)
                req_doc = json.loads(body.decode('utf-8'))
                tid = str(req_doc.get('tenant_id') or '')
                jid = str(req_doc.get('job_id') or '')
                if tid != uh.get('x-veronica-tenant-id') or jid != job_id_seg or jid != uh.get('x-veronica-job-id'):
                    self._send_json(403, {'error': 'worker-cancel-header-mismatch'})
                    return
                raw_attempt = req_doc.get('attempt')
                cancelled = local_worker.cancel_job(
                    tenant_id=tid,
                    job_id=jid,
                    attempt=int(raw_attempt) if type(raw_attempt) is int else None,
                )
                self._send_json(200, {'ok': True, 'worker_instance_id': instance_id, 'job_id': jid, 'cancelled': cancelled})
                return

            # Streamed binary endpoints: /stage, /probe, /convert-to-pdf, /render-window
            if self.path in ('/internal/v1/stage', '/internal/v1/probe', '/internal/v1/convert-to-pdf', '/internal/v1/render-window'):
                try:
                    length = int(uh.get('content-length') or '0')
                except ValueError:
                    self._send_json(400, {'error': 'invalid-content-length'})
                    return
                if length < 0 or length > MAX_WORKER_INPUT_BYTES:
                    self._send_json(413, {'error': 'payload-too-large'})
                    return
                if self.path == '/internal/v1/stage':
                    req_hdrs: Tuple[str, ...] = (
                        'X-Veronica-Tenant-Id', 'X-Veronica-Scope-Hash', 'X-Veronica-Job-Id',
                        'X-Veronica-Attempt', 'X-Veronica-Expires-At', 'X-Veronica-Policy-Version', 'X-Veronica-Input-Sha256',
                    )
                    if uh.get('x-veronica-session-generation'):
                        req_hdrs = req_hdrs + ('X-Veronica-Session-Generation',)
                elif self.path == '/internal/v1/probe':
                    req_hdrs = (
                        'X-Veronica-Tenant-Id', 'X-Veronica-Job-Id', 'X-Veronica-Attempt',
                        'X-Veronica-Expires-At', 'X-Veronica-Policy-Version', 'X-Veronica-Input-Sha256',
                        'X-Veronica-Format', 'X-Veronica-Filename',
                    )
                    if uh.get('x-veronica-scope-hash'):
                        req_hdrs = req_hdrs + ('X-Veronica-Scope-Hash',)
                    if uh.get('x-veronica-session-generation'):
                        req_hdrs = req_hdrs + ('X-Veronica-Session-Generation',)
                elif self.path == '/internal/v1/convert-to-pdf':
                    req_hdrs = (
                        'X-Veronica-Tenant-Id', 'X-Veronica-Job-Id', 'X-Veronica-Attempt',
                        'X-Veronica-Expires-At', 'X-Veronica-Policy-Version', 'X-Veronica-Input-Sha256', 'X-Veronica-Format',
                    )
                    if uh.get('x-veronica-scope-hash'):
                        req_hdrs = req_hdrs + ('X-Veronica-Scope-Hash',)
                    if uh.get('x-veronica-session-generation'):
                        req_hdrs = req_hdrs + ('X-Veronica-Session-Generation',)
                else:
                    req_hdrs = (
                        'X-Veronica-Tenant-Id', 'X-Veronica-Scope-Hash', 'X-Veronica-Job-Id',
                        'X-Veronica-Attempt', 'X-Veronica-Expires-At', 'X-Veronica-Policy-Version',
                        'X-Veronica-Input-Sha256', 'X-Veronica-Page-Start', 'X-Veronica-Page-End', 'X-Veronica-Render-Dpi',
                    )
                    if uh.get('x-veronica-stage-id'):
                        req_hdrs = req_hdrs + ('X-Veronica-Stage-Id',)
                    if uh.get('x-veronica-session-generation'):
                        req_hdrs = req_hdrs + ('X-Veronica-Session-Generation',)
                try:
                    verifier.verify(
                        'POST', self.path, list(self.headers.items()), b'',
                        extra_signed_headers=req_hdrs, require_v2=True,
                    )
                    if int(uh.get('x-veronica-expires-at') or '0') < int(time.time()):
                        self._send_json(401, {'error': 'worker-task-expired'})
                        return
                except PermissionError as exc:
                    self._send_json(401, {'error': str(exc)})
                    return

                tid = uh['x-veronica-tenant-id']
                jid = uh['x-veronica-job-id']
                att = int(uh['x-veronica-attempt'])
                pv = int(uh['x-veronica-policy-version'])
                exp_sha = uh['x-veronica-input-sha256'].lower()
                scope_hash = uh.get('x-veronica-scope-hash') or ''
                sess_gen = int(uh.get('x-veronica-session-generation') or '0')
                pinned_stage_id: Optional[str] = None
                reserved_bytes = 0
                upload_started_mono = time.monotonic()

                # P0-02: Atomic fence check + active-task registration BEFORE writing any plaintext
                try:
                    active_task_key = stage_store.register_active_task(
                        tenant_id=tid,
                        scope_hash=scope_hash,
                        session_generation=sess_gen,
                        job_id=jid,
                        attempt=att,
                    )
                except PermissionError as exc:
                    self._send_json(409, {'error': str(exc), 'worker_instance_id': instance_id, 'plaintext_cleaned': True})
                    return

                wtmp = Path(tempfile.mkdtemp(prefix='veronica_wbin_'))
                wtmp_cleaned = False

                def _cleanup_wtmp_and_release() -> bool:
                    nonlocal wtmp_cleaned, pinned_stage_id, reserved_bytes
                    if not wtmp_cleaned:
                        wtmp_cleaned = _remove_and_verify_dir_gone(wtmp)
                    if pinned_stage_id is not None:
                        stage_store.release_path(pinned_stage_id)
                        pinned_stage_id = None
                    if reserved_bytes > 0:
                        disk_budget.release(reserved_bytes)
                        reserved_bytes = 0
                    stage_store.unregister_active_task(active_task_key)
                    return wtmp_cleaned

                try:
                    wroot = wtmp
                    streamed_len = 0
                    if self.path == '/internal/v1/render-window' and uh.get('x-veronica-stage-id'):
                        stg_id = uh['x-veronica-stage-id']
                        staged_p = stage_store.acquire_path(stage_id=stg_id, tenant_id=tid, scope_hash=scope_hash, input_sha256=exp_sha)
                        if staged_p is None:
                            cleaned_ok = _cleanup_wtmp_and_release()
                            self._send_json(404, {'error': 'worker-stage-not-found', 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                            return
                        pinned_stage_id = stg_id
                        in_path = staged_p
                        if not disk_budget.reserve(wroot, MAX_TOTAL_OUTPUT_BYTES):
                            cleaned_ok = _cleanup_wtmp_and_release()
                            self._send_json(507, {'error': 'worker-insufficient-tmp-space', 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                            return
                        reserved_bytes = MAX_TOTAL_OUTPUT_BYTES
                    else:
                        if length <= 0:
                            cleaned_ok = _cleanup_wtmp_and_release()
                            self._send_json(400, {'error': 'empty-input-body', 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                            return
                        convert_pdf_cap = MAX_WORKER_INPUT_BYTES
                        if self.path == '/internal/v1/convert-to-pdf':
                            convert_pdf_cap = min(MAX_WORKER_INPUT_BYTES, max(64 * 1024 * 1024, length * 2))
                            need_disk = length + convert_pdf_cap + 32 * 1024 * 1024
                        elif self.path == '/internal/v1/render-window':
                            need_disk = length + MAX_TOTAL_OUTPUT_BYTES
                        else:
                            need_disk = length
                        if not disk_budget.reserve(wroot, need_disk):
                            cleaned_ok = _cleanup_wtmp_and_release()
                            self._send_json(507, {'error': 'worker-insufficient-tmp-space', 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                            return
                        reserved_bytes = need_disk
                        in_path = wroot / 'input.bin'
                        h_in = hashlib.sha256()
                        fd = os.open(in_path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
                        with os.fdopen(fd, 'wb') as fp:
                            remaining = length
                            while remaining > 0:
                                piece = self.rfile.read(min(262144, remaining))
                                if not piece:
                                    break
                                fp.write(piece)
                                h_in.update(piece)
                                streamed_len += len(piece)
                                remaining -= len(piece)
                        if streamed_len != length or h_in.hexdigest() != exp_sha:
                            cleaned_ok = _cleanup_wtmp_and_release()
                            self._send_json(400, {'error': 'worker-input-digest-mismatch', 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                            return

                    if self.path == '/internal/v1/stage':
                        try:
                            meta = stage_store.put_file(
                                tenant_id=tid,
                                scope_hash=scope_hash,
                                input_sha256=exp_sha,
                                src_path=in_path,
                                size=streamed_len,
                                session_generation=sess_gen,
                                upload_started_mono=upload_started_mono,
                            )
                            cleaned_ok = _cleanup_wtmp_and_release()
                            meta['worker_instance_id'] = instance_id
                            meta['upload_tmp_cleaned'] = cleaned_ok
                            self._send_json(200, meta)
                        except PermissionError as exc:
                            cleaned_ok = _cleanup_wtmp_and_release()
                            self._send_json(409, {'error': str(exc), 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                        except ValueError as exc:
                            cleaned_ok = _cleanup_wtmp_and_release()
                            self._send_json(413, {'error': str(exc), 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                        return

                    if self.path == '/internal/v1/probe':
                        fmt = uh['x-veronica-format']
                        fname = uh['x-veronica-filename']
                        res = local_worker.probe_file(tenant_id=tid, job_id=jid, attempt=att, filename=fname, file_path=in_path, detected_format=fmt)
                        # P0-02: Physically remove & verify wtmp gone BEFORE returning plaintext_cleaned: true
                        cleaned_ok = _cleanup_wtmp_and_release()
                        res.update({
                            'job_id': jid,
                            'tenant_id': tid,
                            'attempt': att,
                            'policy_version': pv,
                            'input_sha256': exp_sha,
                            'worker_instance_id': instance_id,
                            'plaintext_cleaned': cleaned_ok,
                        })
                        self._send_json(200 if res.get('ok') else 422, res)
                        return

                    if self.path == '/internal/v1/convert-to-pdf':
                        fmt = uh['x-veronica-format']
                        dest_pdf = wroot / 'out.pdf'
                        ok, err = local_worker.convert_office_to_pdf_file(
                            tenant_id=tid, job_id=jid, attempt=att, src_path=in_path, ext=fmt,
                            dest_pdf=dest_pdf, max_pdf_bytes=convert_pdf_cap,
                        )
                        if not ok or not dest_pdf.is_file():
                            cleaned_ok = _cleanup_wtmp_and_release()
                            self._send_json(422, {'ok': False, 'error': err, 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                            return
                        pdf_bytes = _read_bounded_output_file(dest_pdf, convert_pdf_cap, error_code='worker-pdf-output-too-large')
                        out_sha = hashlib.sha256(pdf_bytes).hexdigest()
                        # P0-02: Physically delete & verify wtmp gone BEFORE sending response + X-Veronica-Plaintext-Cleaned
                        cleaned_ok = _cleanup_wtmp_and_release()
                        self.send_response(200)
                        self.send_header('Content-Type', 'application/pdf')
                        self.send_header('Content-Length', str(len(pdf_bytes)))
                        self.send_header('X-Veronica-Output-Sha256', out_sha)
                        self.send_header('X-Veronica-Worker-Instance-Id', instance_id)
                        self.send_header('X-Veronica-Plaintext-Cleaned', 'true' if cleaned_ok else 'false')
                        self.send_header('Cache-Control', 'no-store')
                        self.send_header('X-Content-Type-Options', 'nosniff')
                        self.end_headers()
                        self.wfile.write(pdf_bytes)
                        return

                    p_start = int(uh['x-veronica-page-start'])
                    p_end = int(uh['x-veronica-page-end'])
                    dpi = int(uh['x-veronica-render-dpi'])
                    ok, pages, err = local_worker.render_pdf_window_from_file(
                        tenant_id=tid, job_id=jid, attempt=att, pdf_path=in_path,
                        page_start=p_start, page_end=p_end, dpi=dpi,
                    )
                    if not ok:
                        cleaned_ok = _cleanup_wtmp_and_release()
                        self._send_json(422, {'ok': False, 'error': err, 'worker_instance_id': instance_id, 'plaintext_cleaned': cleaned_ok})
                        return
                    manifest = {
                        'job_id': jid,
                        'tenant_id': tid,
                        'attempt': att,
                        'policy_version': pv,
                        'input_sha256': exp_sha,
                        'dpi': dpi,
                        'worker_instance_id': instance_id,
                        'pages': [meta for _, _, meta in pages],
                    }
                    frame = encode_vpwg_frame(manifest, [png for _, png, _ in pages])
                    # P0-02: Physically remove & verify wtmp gone BEFORE sending response
                    cleaned_ok = _cleanup_wtmp_and_release()
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/x-veronica-pages')
                    self.send_header('Content-Length', str(len(frame)))
                    self.send_header('X-Veronica-Worker-Instance-Id', instance_id)
                    self.send_header('X-Veronica-Plaintext-Cleaned', 'true' if cleaned_ok else 'false')
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('X-Content-Type-Options', 'nosniff')
                    self.end_headers()
                    self.wfile.write(frame)
                    return
                except TimeoutError as exc:
                    cleaned_ok = _cleanup_wtmp_and_release()
                    self._send_json(504, {
                        'ok': False,
                        'error': str(exc) or 'worker-timeout',
                        'worker_instance_id': instance_id,
                        'plaintext_cleaned': cleaned_ok,
                    })
                    return
                finally:
                    _cleanup_wtmp_and_release()

            if self.path != '/internal/v1/convert':
                self._send_json(404, {'error': 'not-found'})
                return
            try:
                length = int(uh.get('content-length') or '0')
            except ValueError:
                self._send_json(400, {'error': 'invalid-content-length'})
                return
            if length <= 0 or length > 70 * 1024 * 1024:
                self._send_json(413, {'error': 'payload-too-large'})
                return
            required_headers = (
                'X-Veronica-Tenant-Id',
                'X-Veronica-Job-Id',
                'X-Veronica-Attempt',
                'X-Veronica-Expires-At',
                'X-Veronica-Input-Sha256',
            )
            if not preauth_budget.try_reserve(length):
                self._send_json(429, {'error': 'worker-preauth-receive-budget-exceeded'})
                return
            try:
                body = self.rfile.read(length)
                verifier.verify(
                    'POST',
                    self.path,
                    list(self.headers.items()),
                    body,
                    extra_signed_headers=required_headers,
                    require_v2=True,
                )
            except PermissionError as exc:
                self._send_json(401, {'error': str(exc)})
                return
            finally:
                preauth_budget.release(length)

            active_task_key: Optional[str] = None
            try:
                req_doc = json.loads(body.decode('utf-8'))
                if int(req_doc.get('expires_at') or 0) < int(time.time()):
                    self._send_json(401, {'error': 'worker-task-expired'})
                    return
                if (
                    str(req_doc.get('tenant_id')) != self.headers.get('X-Veronica-Tenant-Id')
                    or str(req_doc.get('job_id')) != self.headers.get('X-Veronica-Job-Id')
                    or str(req_doc.get('attempt')) != self.headers.get('X-Veronica-Attempt')
                    or str(req_doc.get('input_sha256')) != self.headers.get('X-Veronica-Input-Sha256')
                ):
                    self._send_json(403, {'error': 'worker-header-payload-mismatch'})
                    return
                raw_data = base64.b64decode(req_doc['data_base64'], validate=True)
                if hashlib.sha256(raw_data).hexdigest() != req_doc['input_sha256']:
                    self._send_json(400, {'error': 'worker-input-digest-mismatch'})
                    return
                tid = str(req_doc['tenant_id'])
                sess_raw = str(req_doc.get('session_id') or '')
                scope_hash = str(req_doc.get('scope_hash') or '')
                if not scope_hash and sess_raw:
                    sc = sess_raw if sess_raw.startswith(('session:', 'share:', 'project:', 'ext:')) else f'session:{sess_raw}'
                    scope_hash = hashlib.sha256(sc.encode('utf-8')).hexdigest()[:24]
                sess_gen = int(req_doc.get('session_generation') or 0)
                try:
                    active_task_key = stage_store.register_active_task(
                        tenant_id=tid,
                        scope_hash=scope_hash,
                        session_generation=sess_gen,
                        job_id=str(req_doc['job_id']),
                        attempt=int(req_doc['attempt']),
                    )
                except PermissionError as exc:
                    self._send_json(409, {'error': str(exc), 'worker_instance_id': instance_id, 'plaintext_cleaned': True})
                    return
                res = local_worker.probe_and_convert(
                    tenant_id=tid,
                    session_id=sess_raw,
                    job_id=str(req_doc['job_id']),
                    attempt=int(req_doc['attempt']),
                    source_version=str(req_doc['source_version']),
                    policy_version=int(req_doc['policy_version']),
                    filename=str(req_doc['filename']),
                    data=raw_data,
                    detected_format=str(req_doc['detected_format']),
                    max_pages=int(req_doc.get('max_pages') or 100),
                )
                stage_store.unregister_active_task(active_task_key)
                active_task_key = None
                res['job_id'] = str(req_doc['job_id'])
                res['tenant_id'] = tid
                res['attempt'] = int(req_doc['attempt'])
                res['policy_version'] = int(req_doc['policy_version'])
                res['input_sha256'] = str(req_doc['input_sha256'])
                res['worker_instance_id'] = instance_id
                res['plaintext_cleaned'] = True
                self._send_json(200 if res.get('ok') else 422, res)
            except Exception as exc:
                self._send_json(500, {'ok': False, 'worker_instance_id': instance_id, 'error': str(exc)[:160]})
            finally:
                if active_task_key is not None:
                    stage_store.unregister_active_task(active_task_key)

    srv = ThreadingHTTPServer((host, port), _Handler)
    srv.worker_instance_id = instance_id  # type: ignore[attr-defined]
    orig_close = srv.server_close

    def _close_with_stages() -> None:
        try:
            stage_store.close()
        finally:
            orig_close()

    srv.server_close = _close_with_stages  # type: ignore[method-assign]
    return srv


if __name__ == '__main__':
    secret = os.environ.get('VERONICA_PREVIEW_WORKER_SECRET', '').strip()
    if len(secret) < 16:
        raise SystemExit('VERONICA_PREVIEW_WORKER_SECRET (>=16 chars) is required')
    srv_host = os.environ.get('PREVIEW_WORKER_HOST', '127.0.0.1')
    srv_port = int(os.environ.get('PREVIEW_WORKER_PORT', '8091'))
    server = create_preview_worker_server(host=srv_host, port=srv_port, shared_secret=secret)
    print(f'veronica-preview-worker listening on http://{srv_host}:{srv_port}', flush=True)
    server.serve_forever()
