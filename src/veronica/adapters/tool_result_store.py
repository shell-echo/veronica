"""Private, runtime-lifetime spill files. References never resolve outside their session."""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import re
import secrets
import tempfile
import weakref
import shutil
import threading


def _cleanup(root):
    try:
        shutil.rmtree(root)
    except FileNotFoundError:
        pass  # The runtime's parent data directory may already have been removed.


class ToolResultStore:
    def __init__(self, root=None):
        self._root = Path(tempfile.mkdtemp(prefix='tool-results-', dir=root))
        self.close = weakref.finalize(self, _cleanup, self._root)
        self._lock = threading.Lock()
        self._erased = set()

    def erase(self, tenant: str, session: str):
        directory = self._root / self._key(tenant, session)
        with self._lock:
            self._erased.add(directory)
            if directory.exists():
                shutil.rmtree(directory)

    @staticmethod
    def _key(*parts):
        return hashlib.sha256(json.dumps(parts).encode()).hexdigest()

    def session(self, tenant: str, principal: str, session: str):
        return ToolResultRef(self, self._root / self._key(tenant, session) / self._key(principal))


class ToolResultRef:
    def __init__(self, owner: ToolResultStore, directory: Path):
        self.owner = owner
        self.directory = directory

    def capture(self, result: dict, *, source_truncated: bool = False, limit: int = 3800) -> dict:
        raw = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()
        if len(raw) <= limit and not source_truncated:
            return result
        ref = 'tr_' + secrets.token_hex(16)
        with self.owner._lock:
            if self.directory.parent in self.owner._erased or not self.owner.close.alive:
                raise ValueError('tool-result-unavailable')
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            if sum(p.stat().st_size for p in self.directory.iterdir()) + len(raw) > 64 * 1024 * 1024:
                raise ValueError('tool-result-session-quota')
            with (self.directory / ref).open('xb') as f:
                f.write(raw)
        summary = {
            k: result[k]
            for k in (
                'ok', 'status', 'effect', 'exit_code', 'capability', 'slot', 'surface',
                'path', 'size', 'is_text', 'url', 'title', 'scroll',
                'human_takeover_required', 'guidance', 'recording_stop_failed',
                'snapshot_id', 'frame_asset_id', 'tab_id', 'timed_out', 'error_detail',
            )
            if k in result
        }
        if isinstance(summary.get('url'), str):
            summary['url'] = summary['url'][:512]
        if isinstance(summary.get('title'), str):
            summary['title'] = summary['title'][:200]
        if isinstance(summary.get('guidance'), str):
            summary['guidance'] = summary['guidance'][:320]
        if 'error_detail' in summary and len(json.dumps(summary['error_detail'], default=str)) > 400:
            summary.pop('error_detail', None)
        if isinstance(result.get('elements'), list):
            max_elems = 18 if limit >= 6000 else 8
            summary['elements'] = [
                {k: str(e[k])[:64] if k != 'ref' else e[k] for k in ('ref', 'role', 'name') if k in e}
                for e in result['elements'][:max_elems]
                if isinstance(e, dict)
            ]

        meta_tail = dict(
            truncated=True,
            source_truncated=source_truncated,
            result_ref=ref,
            byte_length=len(raw),
            readable_range=[0, len(raw)],
            encoding='utf-8-json',
        )

        # Respect caller limit strictly (bounded within 512..7600 ASCII JSON chars).
        max_json_len = max(512, min(int(limit), 7600))
        base_len = len(json.dumps(dict(summary, **meta_tail)))
        avail_ascii_budget = max(128, max_json_len - base_len - 128)
        text_fields = [
            key for key in ('extracted_text', 'visible_text', 'stdout', 'content', 'result', 'stderr', 'error')
            if isinstance(result.get(key), str) and result[key]
        ]

        def _clip_to_ascii_budget(text: str, budget: int) -> str:
            if budget <= 0 or not text:
                return ''
            # Worst-case non-ASCII char takes 6 bytes in json.dumps (\\uXXXX); fast check first.
            if len(json.dumps(text)) <= budget:
                return text
            head_b = int(budget * 0.72)
            tail_b = max(0, budget - head_b - 32)
            # Binary search prefix and suffix lengths so ASCII JSON length fits tightly.
            lo, hi = 0, len(text)
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if len(json.dumps(text[:mid])) <= head_b:
                    lo = mid
                else:
                    hi = mid - 1
            head = text[:lo]
            tail = ''
            if tail_b >= 48 and lo < len(text):
                t_lo, t_hi = 0, len(text) - lo
                while t_lo < t_hi:
                    mid = (t_lo + t_hi + 1) // 2
                    if len(json.dumps(text[-mid:])) <= tail_b:
                        t_lo = mid
                    else:
                        t_hi = mid - 1
                if t_lo > 0:
                    tail = text[-t_lo:]
            return f'{head}\n...[truncated]...\n{tail}' if tail else head

        if text_fields:
            # Give primary content/stdout/visible_text larger share; keep stderr/error concise.
            weights = {
                'extracted_text': 4, 'visible_text': 4, 'stdout': 4, 'content': 4,
                'result': 2, 'stderr': 1, 'error': 1,
            }
            total_w = sum(weights.get(k, 1) for k in text_fields)
            for key in text_fields:
                share = max(120, int(avail_ascii_budget * weights.get(key, 1) / max(1, total_w)))
                summary[key] = _clip_to_ascii_budget(result[key], share)

        out = dict(summary, **meta_tail)
        # Final safety trim if elements + fields still slightly exceed max_json_len.
        while len(json.dumps(out)) > max_json_len and isinstance(out.get('elements'), list) and len(out['elements']) > 4:
            out['elements'] = out['elements'][:-2]
        return out

    @staticmethod
    def _trim_incomplete_utf8_tail(buf: bytes) -> bytes:
        """Trim up to 3 trailing bytes if they form an incomplete multi-byte UTF-8 sequence."""
        n = len(buf)
        if n <= 1:
            return buf
        # Scan at most 3 bytes back for a UTF-8 lead byte (>= 0xC0).
        for back in range(1, min(4, n) + 1):
            b = buf[n - back]
            if b < 0x80:
                return buf  # ASCII ends cleanly
            if b >= 0xC0:
                # Determine expected UTF-8 sequence length from lead byte.
                if (b & 0xE0) == 0xC0:
                    expected = 2
                elif (b & 0xF0) == 0xE0:
                    expected = 3
                elif (b & 0xF8) == 0xF0:
                    expected = 4
                else:
                    return buf
                if back < expected and n - back >= 1:
                    return buf[:n - back]
                return buf
        return buf

    def read(self, result_ref: str, offset: int = 0, limit: int = 2048) -> dict:
        if not isinstance(result_ref, str) or not re.fullmatch('tr_[0-9a-f]{32}', result_ref):
            raise ValueError('tool-result-invalid-reference')
        if type(offset) is not int or offset < 0 or type(limit) is not int or not 1 <= limit <= 4096:
            raise ValueError('tool-result-invalid-range')
        try:
            with self.owner._lock, (self.directory / result_ref).open('rb') as f:
                size = f.seek(0, 2)
                if offset > size:
                    raise ValueError('tool-result-invalid-range')
                f.seek(offset)
                raw = f.read(limit)
        except FileNotFoundError:
            raise ValueError('tool-result-unavailable') from None

        def _build_page(chunk: bytes) -> dict:
            end_pos = offset + len(chunk)
            return dict(
                ok=True,
                content_base64=base64.b64encode(chunk).decode(),
                content=chunk.decode('utf-8', 'replace'),
                byte_length=size,
                offset=offset,
                next_offset=end_pos,
                eof=end_pos == size,
            )

        data = raw
        if offset + len(data) < size:
            data = self._trim_incomplete_utf8_tail(data)
        out = _build_page(data)
        # Keep the complete serialized response (both `content` and `content_base64`) under
        # 7800 chars (< DEFAULT_TOOL_RESULT_MAX_CHARS = 8192) so `content` and `next_offset`
        # always describe the exact same byte slice without silently dropping characters.
        if len(json.dumps(out)) > 7800 and len(data) > 1:
            lo, hi = 1, len(data)
            while lo < hi:
                mid = (lo + hi + 1) // 2
                cand = data[:mid]
                if offset + len(cand) < size:
                    cand = self._trim_incomplete_utf8_tail(cand)
                if len(json.dumps(_build_page(cand))) <= 7800:
                    lo = mid
                else:
                    hi = mid - 1
            final_chunk = data[:lo]
            if offset + len(final_chunk) < size:
                final_chunk = self._trim_incomplete_utf8_tail(final_chunk)
            out = _build_page(final_chunk)
        return out


class InlineBoundedResultRef:
    """Multi-replica DR-10/DR-11 inline-only result handler (forbids local-disk spill).

    Never creates local files and never emits a non-shared `result_ref`. Enforces a strict
    overall serialized JSON UTF-8 byte budget across all payload fields (strings, lists, dicts).
    """

    @staticmethod
    def _json_len(obj: dict) -> int:
        return len(json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))

    def capture(self, result: dict, *, source_truncated: bool = False, limit: int = 3800) -> dict:
        from veronica.sandbox_contract import truncate_utf8_bytes

        budget = max(256, int(limit))
        orig_total_bytes = self._json_len(result)
        out = dict(result)
        out['source_truncated'] = bool(source_truncated or out.get('source_truncated', False))
        out['result_ref'] = None
        out['truncated'] = bool(out.get('truncated', False))
        out['output_complete'] = not (out['truncated'] or out['source_truncated'])
        out['total_bytes'] = orig_total_bytes
        out['retained_bytes'] = budget

        if self._json_len(out) <= budget and not out['source_truncated']:
            out['retained_bytes'] = self._json_len(out)
            return out

        local_cut = False
        reserved_meta_keys = frozenset((
            'ok', 'error', 'exit_code', 'timed_out', 'status',
            'truncated', 'source_truncated', 'output_complete',
            'retained_bytes', 'total_bytes', 'result_ref',
        ))

        # Iteratively shrink largest non-meta fields (strings, lists, dicts) until serialized JSON <= budget
        for _ in range(32):
            out['truncated'] = bool(local_cut or out.get('truncated', False))
            out['output_complete'] = not (out['truncated'] or out['source_truncated'])
            out['retained_bytes'] = budget
            out['total_bytes'] = orig_total_bytes
            cur_len = self._json_len(out)
            if cur_len <= budget:
                break
            excess = cur_len - budget
            candidates = []
            for k, v in out.items():
                if k in reserved_meta_keys:
                    continue
                v_len = len(json.dumps(v, ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
                if v_len > 16:
                    candidates.append((v_len, k, v))
            if not candidates:
                break
            candidates.sort(reverse=True)
            _, key, val = candidates[0]
            local_cut = True
            if isinstance(val, str):
                raw_len = len(val.encode('utf-8'))
                target_bytes = max(0, raw_len - max(excess, raw_len // 2))
                clipped, _, _ = truncate_utf8_bytes(val, target_bytes)
                out[key] = clipped
            elif isinstance(val, list):
                out[key] = val[: max(0, len(val) // 2)]
            elif isinstance(val, dict):
                out[key] = {}
            else:
                out[key] = ''

        # Final fail-closed fallback (including oversized `error` strings) so total JSON is ALWAYS <= budget
        if self._json_len(out) > budget:
            local_cut = True
            out = {
                k: out[k]
                for k in ('ok', 'error', 'exit_code', 'timed_out', 'status', 'source_truncated')
                if k in out
            }
            out['result_ref'] = None
            out['truncated'] = True
            out['output_complete'] = False
            out['total_bytes'] = orig_total_bytes
            out['retained_bytes'] = budget
            if isinstance(out.get('error'), str) and self._json_len(out) > budget:
                excess = self._json_len(out) - budget
                err_bytes = len(out['error'].encode('utf-8'))
                clipped_err, _, _ = truncate_utf8_bytes(out['error'], max(0, err_bytes - excess - 16))
                out['error'] = clipped_err

        out['truncated'] = bool(local_cut or out.get('truncated', False))
        out['source_truncated'] = bool(source_truncated or out.get('source_truncated', False))
        out['output_complete'] = not (out['truncated'] or out['source_truncated'])
        out['total_bytes'] = orig_total_bytes
        out['retained_bytes'] = self._json_len(out)
        return out

    def read(self, result_ref: str, offset: int = 0, limit: int = 2048) -> dict:
        raise ValueError('tool-result-shared-store-unavailable')
