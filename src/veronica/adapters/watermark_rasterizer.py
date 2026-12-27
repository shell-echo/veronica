"""Optional server-side raster watermark adapter strictly isolated in `adapters/` (P1-15).

Zero mandatory external dependencies: `PIL` (Pillow) is imported lazily only when
`WatermarkPolicyConfig.mode == 'server_rasterized'` is requested. When Pillow is not
installed and `enforced=True`, callers fail closed instead of silently serving
unwatermarked raster bytes.

Per-viewer cache isolation: cached rasterized outputs are keyed by
`(tenant_id, scope_id, generation, viewer_identity, content_sha256, watermark_digest)`
so one user's watermarked pixels are NEVER served to another user, and entries for
erased scopes are immediately purged.
"""

from __future__ import annotations

from collections import OrderedDict
import hashlib
import io
import json
import threading
from typing import Any, Callable, Dict, Mapping, Optional, Tuple


RASTERIZABLE_IMAGE_MIMES = frozenset((
    'image/png',
    'image/jpeg',
    'image/jpg',
    'image/webp',
    'image/bmp',
    'image/gif',
))


class WatermarkRasterizerError(RuntimeError):
    """Raised when server-side watermark rasterization cannot be completed."""

    def __init__(self, code: str, detail: str = '') -> None:
        self.code = code
        self.detail = detail
        super().__init__(f'{code}:{detail}' if detail else code)


def is_pillow_available() -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore[import-not-found]
        return Image is not None and ImageDraw is not None and ImageFont is not None
    except ImportError:
        return False


def _watermark_digest(watermark: Mapping[str, Any]) -> str:
    canonical = json.dumps(
        {
            'primary_text': str(watermark.get('primary_text') or ''),
            'secondary_text': str(watermark.get('secondary_text') or ''),
            'opacity': float(watermark.get('opacity') or 0.14),
            'angle_deg': int(watermark.get('angle_deg') or -28),
            'issued_at': str(watermark.get('issued_at') or ''),
        },
        sort_keys=True,
        separators=(',', ':'),
    ).encode('utf-8')
    return hashlib.sha256(canonical).hexdigest()[:24]


def _rasterize_with_pillow(
    image_bytes: bytes,
    *,
    mime_type: str,
    watermark: Mapping[str, Any],
) -> Tuple[str, bytes]:
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore[import-not-found]
    except ImportError as exc:
        raise WatermarkRasterizerError('watermark-rasterizer-dependency-missing', 'pillow-not-installed') from exc

    primary = str(watermark.get('primary_text') or 'CONFIDENTIAL')
    secondary = str(watermark.get('secondary_text') or '')
    opacity = max(0.04, min(0.35, float(watermark.get('opacity') or 0.14)))
    angle = int(max(-60, min(60, int(watermark.get('angle_deg') or -28))))
    alpha = max(12, min(140, int(round(opacity * 255.0))))

    try:
        with Image.open(io.BytesIO(image_bytes)) as src:
            w, h = src.size
            if w <= 0 or h <= 0 or (w * h) > 40_000_000:
                raise WatermarkRasterizerError('watermark-rasterize-invalid-dimensions', f'{w}x{h}')
            base = src.convert('RGBA')

            overlay = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            font = ImageFont.load_default()
            label = f'{primary}\n{secondary}'.strip() if secondary else primary
            tile_w = max(180, min(420, len(primary) * 9 + 48))
            tile_h = max(90, 64)
            tile = Image.new('RGBA', (tile_w, tile_h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(tile)
            draw.multiline_text((12, 12), label, fill=(90, 96, 110, alpha), font=font, spacing=4)
            rotated = tile.rotate(angle, expand=True)
            rw, rh = rotated.size
            step_x = max(120, rw + 40)
            step_y = max(90, rh + 36)
            for y in range(-rh // 2, h + rh, step_y):
                dst_y = max(0, y)
                src_y = max(0, -y)
                if dst_y >= h or src_y >= rh:
                    continue
                for x in range(-rw // 2, w + rw, step_x):
                    dst_x = max(0, x)
                    src_x = max(0, -x)
                    if dst_x >= w or src_x >= rw:
                        continue
                    overlay.alpha_composite(rotated, dest=(dst_x, dst_y), source=(src_x, src_y))

            composited = Image.alpha_composite(base, overlay)
            out_buf = io.BytesIO()
            norm_mime = mime_type.strip().lower().split(';', 1)[0]
            if norm_mime in ('image/jpeg', 'image/jpg'):
                composited.convert('RGB').save(out_buf, format='JPEG', quality=88)
                return 'image/jpeg', out_buf.getvalue()
            if norm_mime == 'image/webp':
                composited.save(out_buf, format='WEBP', quality=86)
                return 'image/webp', out_buf.getvalue()
            composited.save(out_buf, format='PNG')
            return 'image/png', out_buf.getvalue()
    except WatermarkRasterizerError:
        raise
    except Exception as exc:
        raise WatermarkRasterizerError('watermark-rasterize-failed', type(exc).__name__) from exc


class ServerWatermarkRasterizer:
    """Per-user isolated, bounded LRU cache + fail-closed rasterizer for server-side watermarks (P1-15)."""

    def __init__(
        self,
        *,
        max_cache_entries: int = 128,
        max_cache_bytes: int = 32 * 1024 * 1024,
        rasterizer_fn: Optional[Callable[[bytes, str, Mapping[str, Any]], Tuple[str, bytes]]] = None,
    ) -> None:
        self._max_entries = max(8, int(max_cache_entries))
        self._max_bytes = max(1024 * 1024, int(max_cache_bytes))
        self._rasterizer_fn = rasterizer_fn
        self._lock = threading.Lock()
        self._cache: 'OrderedDict[Tuple[str, str, int, str, str, str], Tuple[str, bytes]]' = OrderedDict()
        self._cached_bytes = 0

    @property
    def available(self) -> bool:
        return self._rasterizer_fn is not None or is_pillow_available()

    def purge_scope(self, tenant_id: str, scope_id: str, erased_generation: int) -> int:
        removed = 0
        with self._lock:
            stale = [
                k for k in self._cache
                if k[0] == tenant_id and k[1] == scope_id and int(k[2]) <= int(erased_generation)
            ]
            for k in stale:
                _, raw = self._cache.pop(k)
                self._cached_bytes = max(0, self._cached_bytes - len(raw))
                removed += 1
        return removed

    def rasterize(
        self,
        *,
        tenant_id: str,
        scope_id: str,
        generation: int,
        viewer_identity: str,
        image_bytes: bytes,
        mime_type: str,
        watermark: Mapping[str, Any],
    ) -> Tuple[str, bytes, str]:
        """Return `(out_mime, watermarked_bytes, viewer_watermark_digest)` with strict per-user cache isolation."""
        norm_mime = mime_type.strip().lower().split(';', 1)[0]
        if norm_mime not in RASTERIZABLE_IMAGE_MIMES:
            raise WatermarkRasterizerError('watermark-unsupported-mime', norm_mime)
        content_sha = hashlib.sha256(image_bytes).hexdigest()
        wm_dig = _watermark_digest(watermark)
        viewer_key = hashlib.sha256(str(viewer_identity or 'anonymous').encode('utf-8')).hexdigest()[:24]
        cache_key = (tenant_id, scope_id, int(generation), viewer_key, content_sha, wm_dig)

        with self._lock:
            hit = self._cache.get(cache_key)
            if hit is not None:
                self._cache.move_to_end(cache_key)
                return hit[0], hit[1], f'{viewer_key[:12]}-{wm_dig[:12]}'

        if self._rasterizer_fn is not None:
            out_mime, out_bytes = self._rasterizer_fn(image_bytes, norm_mime, watermark)
        else:
            out_mime, out_bytes = _rasterize_with_pillow(
                image_bytes,
                mime_type=norm_mime,
                watermark=watermark,
            )

        if len(out_bytes) <= self._max_bytes // 2:
            with self._lock:
                while self._cache and (
                    len(self._cache) >= self._max_entries or self._cached_bytes + len(out_bytes) > self._max_bytes
                ):
                    _, evicted = self._cache.popitem(last=False)
                    self._cached_bytes = max(0, self._cached_bytes - len(evicted))
                self._cache[cache_key] = (out_mime, out_bytes)
                self._cached_bytes += len(out_bytes)

        return out_mime, out_bytes, f'{viewer_key[:12]}-{wm_dig[:12]}'
