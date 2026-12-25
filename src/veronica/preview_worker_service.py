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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Tuple
from urllib import request as urlrequest

from veronica.adapters.signature_boundary import InMemoryNonceStore, NonceStorePort
from veronica.multi_process_topology import InterserviceAuthVerifier
from veronica.preview_formats import (
    detect_real_format,
    extract_office_document_pages,
    inspect_image_header,
    parse_ods_workbook,
    parse_xlsx_workbook,
)

CONVERTER_VERSION = 'veronica-preview-worker-1.1'
MAX_OUTPUT_IMAGE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_OUTPUT_BYTES = 48 * 1024 * 1024
DEFAULT_TASK_TIMEOUT_SECONDS = 25.0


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


def _apply_child_rlimits(cpu_seconds: int = 20, max_mem_mb: int = 1536) -> None:
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_NOFILE, (512, 512))
        if sys.platform.startswith('linux'):
            mem_bytes = max_mem_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    except Exception:
        pass


def run_isolated_command(
    cmd: List[str],
    *,
    cwd: Path,
    task_home: Path,
    timeout_seconds: float = DEFAULT_TASK_TIMEOUT_SECONDS,
    cancel_event: Optional[threading.Event] = None,
) -> Tuple[int, bytes, bytes]:
    """Run a subprocess in its own process group with clean env & guaranteed process-tree reaping."""
    clean_env = {
        'HOME': str(task_home),
        'TMPDIR': str(task_home),
        'LANG': 'C.UTF-8',
        'LC_ALL': 'C.UTF-8',
        'PATH': '/usr/local/bin:/usr/bin:/bin',
        'NO_PROXY': '*',
    }
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=clean_env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        preexec_fn=_apply_child_rlimits if os.name == 'posix' else None,
    )
    deadline = time.monotonic() + float(timeout_seconds)
    try:
        while True:
            if cancel_event is not None and cancel_event.is_set():
                _kill_process_group(proc)
                raise InterruptedError('conversion-cancelled')
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                _kill_process_group(proc)
                raise TimeoutError('conversion-timeout')
            try:
                stdout, stderr = proc.communicate(timeout=min(0.25, remaining))
                return int(proc.returncode or 0), stdout, stderr
            except subprocess.TimeoutExpired:
                continue
    except BaseException:
        _kill_process_group(proc)
        raise


def _kill_process_group(proc: subprocess.Popen[bytes]) -> None:
    try:
        pgid = os.getpgid(proc.pid)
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
        self._active_cancels: Dict[Tuple[str, str], threading.Event] = {}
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

    def cancel_job(self, *, tenant_id: str, job_id: str) -> bool:
        """Signal an in-flight local conversion subprocess tree to terminate immediately."""
        with self._cancel_lock:
            ev = self._active_cancels.get((tenant_id, job_id))
            if ev is not None:
                ev.set()
                return True
        return False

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
        ev = cancel_event if cancel_event is not None else threading.Event()
        key = (tenant_id, job_id)
        with self._cancel_lock:
            self._active_cancels[key] = ev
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
            pdf_bytes = pdf_path.read_bytes()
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
                raw_png = pf.read_bytes()
                if len(raw_png) > MAX_OUTPUT_IMAGE_BYTES:
                    return {'ok': False, 'error': 'pdf-render-page-too-large'}
                total_out += len(raw_png)
                if total_out > MAX_TOTAL_OUTPUT_BYTES:
                    return {'ok': False, 'error': 'pdf-render-total-output-budget-exceeded'}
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
                raw_png = pf.read_bytes()
                if len(raw_png) > MAX_OUTPUT_IMAGE_BYTES:
                    return {'ok': False, 'error': 'pdf-render-page-too-large'}
                total_out += len(raw_png)
                if total_out > MAX_TOTAL_OUTPUT_BYTES:
                    return {'ok': False, 'error': 'pdf-render-total-output-budget-exceeded'}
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
                    p_raw = poster_file.read_bytes()
                    mime, _, img_err = inspect_image_header(p_raw)
                    if mime == 'image/png' and img_err is None and len(p_raw) <= MAX_OUTPUT_IMAGE_BYTES:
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


class RemotePreviewWorkerClient:
    """Private dispatcher calling the dedicated Boundary-3 conversion service with Sig v2."""

    def __init__(
        self,
        *,
        base_url: str,
        shared_secret: str,
        timeout_seconds: float = 30.0,
    ) -> None:
        if not base_url or not base_url.startswith(('http://', 'https://')):
            raise ValueError('preview-worker-invalid-base-url')
        if not shared_secret or len(shared_secret) < 16:
            raise ValueError('preview-worker-invalid-secret')
        self._base_url = base_url.rstrip('/')
        self._secret = shared_secret
        self._timeout = float(timeout_seconds)

    @property
    def capability_mode(self) -> str:
        return 'remote_isolated'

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
    ) -> Dict[str, Any]:
        expires_at = int(time.time()) + int(self._timeout)
        input_sha = hashlib.sha256(data).hexdigest()
        payload = {
            'action': 'preview.convert',
            'job_id': job_id,
            'tenant_id': tenant_id,
            'session_id': session_id,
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
        bound = {
            'X-Veronica-Tenant-Id': tenant_id,
            'X-Veronica-Job-Id': job_id,
            'X-Veronica-Attempt': str(attempt),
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
        req = urlrequest.Request(f'{self._base_url}{path}', data=body, headers=headers, method='POST')
        with urlrequest.urlopen(req, timeout=self._timeout) as resp:
            raw = resp.read(MAX_REMOTE_WORKER_RESPONSE_BYTES + 1)
            if len(raw) > MAX_REMOTE_WORKER_RESPONSE_BYTES:
                raise PermissionError('worker-response-exceeds-budget')
        result = json.loads(raw.decode('utf-8'))
        # Strictly validate returned manifest ownership, attempt, tenant, policy version (including 0) & output pages
        res_attempt = result.get('attempt')
        res_policy_ver = result.get('policy_version')
        if (
            result.get('job_id') != job_id
            or result.get('input_sha256') != input_sha
            or result.get('tenant_id') != tenant_id
            or type(res_attempt) is not int
            or res_attempt != attempt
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

    def cancel_job(self, *, tenant_id: str, job_id: str) -> bool:
        """Propagate job cancellation to Boundary-3 remote worker (broadcasting to configured peer replicas)."""
        path = f'/internal/v1/jobs/{job_id}/cancel'
        body = json.dumps({'tenant_id': tenant_id, 'job_id': job_id}, sort_keys=True, separators=(',', ':')).encode('utf-8')
        raw_peers = os.environ.get('VERONICA_PREVIEW_WORKER_PEERS', '').strip()
        targets: List[str] = [self._base_url]
        if raw_peers:
            for item in raw_peers.split(','):
                ep = item.strip().rstrip('/')
                if ep and ep not in targets:
                    targets.append(ep)
        any_cancelled = False
        for base_url in targets:
            bound = {
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Job-Id': job_id,
                'X-Veronica-Expires-At': str(int(time.time()) + 30),
            }
            headers = sign_worker_dispatch_headers(
                secret=self._secret,
                method='POST',
                path=path,
                body=body,
                bound_headers=bound,
            )
            headers['Content-Type'] = 'application/json; charset=utf-8'
            req = urlrequest.Request(f'{base_url}{path}', data=body, headers=headers, method='POST')
            try:
                with urlrequest.urlopen(req, timeout=min(self._timeout, 5.0)) as resp:
                    doc = json.loads(resp.read(65536).decode('utf-8'))
                    if bool(doc.get('cancelled')):
                        any_cancelled = True
            except Exception:
                continue
        return any_cancelled


def create_preview_worker_server(
    *,
    host: str = '127.0.0.1',
    port: int = 8091,
    shared_secret: str,
    nonce_store: Optional[NonceStorePort] = None,
    worker: Optional[IsolatedLocalConversionWorker] = None,
) -> ThreadingHTTPServer:
    """Create the standalone Boundary-3 HTTP conversion service secured with Sig v2."""
    verifier = InterserviceAuthVerifier(
        shared_secret,
        nonce_store=nonce_store or InMemoryNonceStore(),
    )
    local_worker = worker or IsolatedLocalConversionWorker()

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, status: int, doc: Mapping[str, Any]) -> None:
            raw = json.dumps(doc, sort_keys=True, separators=(',', ':')).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path == '/healthz':
                self._send_json(200, {
                    'ok': True,
                    'service': 'veronica-preview-worker',
                    'capability_mode': local_worker.capability_mode,
                    'converter_version': CONVERTER_VERSION,
                })
                return
            self._send_json(404, {'error': 'not-found'})

        def do_POST(self) -> None:
            # Active job cancellation endpoint: POST /internal/v1/jobs/<job_id>/cancel
            if self.path.startswith('/internal/v1/jobs/') and self.path.endswith('/cancel'):
                job_id_seg = self.path[len('/internal/v1/jobs/'):-len('/cancel')].strip('/')
                if not job_id_seg or '/' in job_id_seg:
                    self._send_json(400, {'error': 'invalid-job-id'})
                    return
                length = int(self.headers.get('Content-Length') or '0')
                if length <= 0 or length > 64 * 1024:
                    self._send_json(413, {'error': 'payload-too-large'})
                    return
                body = self.rfile.read(length)
                try:
                    verifier.verify(
                        'POST',
                        self.path,
                        {k: v for k, v in self.headers.items()},
                        body,
                        extra_signed_headers=('X-Veronica-Tenant-Id', 'X-Veronica-Job-Id', 'X-Veronica-Expires-At'),
                        require_v2=True,
                    )
                except PermissionError as exc:
                    self._send_json(401, {'error': str(exc)})
                    return
                req_doc = json.loads(body.decode('utf-8'))
                tid = str(req_doc.get('tenant_id') or '')
                jid = str(req_doc.get('job_id') or '')
                if tid != self.headers.get('X-Veronica-Tenant-Id') or jid != job_id_seg or jid != self.headers.get('X-Veronica-Job-Id'):
                    self._send_json(403, {'error': 'worker-cancel-header-mismatch'})
                    return
                cancelled = local_worker.cancel_job(tenant_id=tid, job_id=jid)
                self._send_json(200, {'ok': True, 'job_id': jid, 'cancelled': cancelled})
                return

            if self.path != '/internal/v1/convert':
                self._send_json(404, {'error': 'not-found'})
                return
            length = int(self.headers.get('Content-Length') or '0')
            if length <= 0 or length > 70 * 1024 * 1024:
                self._send_json(413, {'error': 'payload-too-large'})
                return
            body = self.rfile.read(length)
            required_headers = (
                'X-Veronica-Tenant-Id',
                'X-Veronica-Job-Id',
                'X-Veronica-Attempt',
                'X-Veronica-Expires-At',
                'X-Veronica-Input-Sha256',
            )
            try:
                verifier.verify(
                    'POST',
                    self.path,
                    {k: v for k, v in self.headers.items()},
                    body,
                    extra_signed_headers=required_headers,
                    require_v2=True,
                )
            except PermissionError as exc:
                self._send_json(401, {'error': str(exc)})
                return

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
                res = local_worker.probe_and_convert(
                    tenant_id=str(req_doc['tenant_id']),
                    session_id=str(req_doc['session_id']),
                    job_id=str(req_doc['job_id']),
                    attempt=int(req_doc['attempt']),
                    source_version=str(req_doc['source_version']),
                    policy_version=int(req_doc['policy_version']),
                    filename=str(req_doc['filename']),
                    data=raw_data,
                    detected_format=str(req_doc['detected_format']),
                    max_pages=int(req_doc.get('max_pages') or 100),
                )
                res['job_id'] = str(req_doc['job_id'])
                res['tenant_id'] = str(req_doc['tenant_id'])
                res['attempt'] = int(req_doc['attempt'])
                res['policy_version'] = int(req_doc['policy_version'])
                res['input_sha256'] = str(req_doc['input_sha256'])
                self._send_json(200 if res.get('ok') else 422, res)
            except Exception as exc:
                self._send_json(500, {'ok': False, 'error': str(exc)[:160]})

    return ThreadingHTTPServer((host, port), _Handler)


if __name__ == '__main__':
    secret = os.environ.get('VERONICA_PREVIEW_WORKER_SECRET', '').strip()
    if len(secret) < 16:
        raise SystemExit('VERONICA_PREVIEW_WORKER_SECRET (>=16 chars) is required')
    srv_host = os.environ.get('PREVIEW_WORKER_HOST', '127.0.0.1')
    srv_port = int(os.environ.get('PREVIEW_WORKER_PORT', '8091'))
    server = create_preview_worker_server(host=srv_host, port=srv_port, shared_secret=secret)
    print(f'veronica-preview-worker listening on http://{srv_host}:{srv_port}', flush=True)
    server.serve_forever()
