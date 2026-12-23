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
        summary = {k: result[k] for k in ('ok', 'status', 'exit_code', 'path', 'size', 'is_text',
                                         'human_takeover_required', 'guidance', 'recording_stop_failed',
                                         'snapshot_id', 'frame_asset_id', 'tab_id', 'timed_out') if k in result}
        for key in ('stdout', 'stderr', 'visible_text', 'content', 'error', 'result'):
            if isinstance(result.get(key), str):
                summary[key] = result[key][:320]
        if isinstance(result.get('elements'), list):
            summary['elements'] = [{k: str(e[k])[:64] if k != 'ref' else e[k]
                                    for k in ('ref', 'role', 'name') if k in e}
                                   for e in result['elements'][:6] if isinstance(e, dict)]
        return dict(summary, truncated=True, source_truncated=source_truncated, result_ref=ref,
                    byte_length=len(raw), readable_range=[0, len(raw)], encoding='utf-8-json')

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
                data = f.read(limit)
        except FileNotFoundError:
            raise ValueError('tool-result-unavailable') from None
        end = offset + len(data)
        return dict(ok=True, content_base64=base64.b64encode(data).decode(), byte_length=size,
                    offset=offset, next_offset=end, eof=end == size)
