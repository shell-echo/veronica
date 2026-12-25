"""Replay manifest builder and RFC 9110 single-range file streaming helpers for Veronica Computer.

Zero external dependencies (Python stdlib only).
"""

from __future__ import annotations

import json
import re
import urllib.parse
from typing import Any, Dict, Iterator, List, Optional, Sequence, Tuple

_ASCII_DIGITS_RE = re.compile(r'^[0-9]+$')


def _classify_chapter_surface(kind: str, tool_name: str) -> str:
    tn = (tool_name or '').strip().lower()
    if tn in ('sandbox_browser_open', 'sandbox_browser_snapshot', 'sandbox_browser_action') or kind == 'frame.captured':
        return 'browser'
    if tn == 'sandbox_exec':
        return 'shell'
    if tn == 'sandbox_python':
        return 'code'
    if tn in ('sandbox_write_file', 'sandbox_read_file', 'sandbox_list_files') or kind == 'file.changed':
        return 'file'
    return 'system'


def _truncate_text(val: Any, max_len: int) -> str:
    if val is None:
        return ''
    text = str(val).strip()
    if len(text) <= max_len:
        return text
    return text[: max(0, max_len - 1)].rstrip() + '…'


def _parse_output_preview(raw_output: Any) -> Dict[str, Any]:
    """Best-effort extract stdout/stderr/exit_code/path from bounded tool output previews."""
    if isinstance(raw_output, dict):
        return raw_output
    if isinstance(raw_output, str):
        s = raw_output.strip()
        if s.startswith('{') and s.endswith('}'):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
        if s:
            return {'stdout': s}
    return {}


def _extract_event_details(ev: Dict[str, Any]) -> Dict[str, Any]:
    payload = ev.get('payload') if isinstance(ev.get('payload'), dict) else {}
    tool_name = str(payload.get('tool_name') or ev.get('tool_name') or '')
    call_id = str(payload.get('call_id') or ev.get('call_id') or '')
    args = payload.get('args') if isinstance(payload.get('args'), dict) else {}
    out_obj = _parse_output_preview(payload.get('output'))

    command = _truncate_text(args.get('command'), 420) if tool_name == 'sandbox_exec' else ''
    code = _truncate_text(args.get('code'), 1200) if tool_name == 'sandbox_python' else ''
    path = _truncate_text(args.get('path') or payload.get('path') or out_obj.get('path'), 260)
    url = _truncate_text(args.get('url') or out_obj.get('url'), 260) if tool_name == 'sandbox_browser_open' else ''

    stdout = _truncate_text(out_obj.get('stdout') or out_obj.get('output'), 1200)
    stderr = _truncate_text(out_obj.get('stderr') or payload.get('error'), 600)
    exit_code: Optional[int] = None
    raw_ec = out_obj.get('exit_code')
    if raw_ec is None:
        raw_ec = out_obj.get('returncode')
    if isinstance(raw_ec, int) and not isinstance(raw_ec, bool):
        exit_code = raw_ec

    return {
        'tool_name': tool_name,
        'call_id': call_id,
        'command': command,
        'code': code,
        'path': path,
        'url': url,
        'stdout': stdout,
        'stderr': stderr,
        'exit_code': exit_code,
    }


def parse_http_byte_range(
    range_header: Optional[str],
    total_size: int,
    *,
    if_range: Optional[str] = None,
    etag: Optional[str] = None,
) -> Tuple[str, int, int]:
    """Parse an HTTP `Range` header for a fixed-size file.

    Returns `(kind, start, end)` where `kind` is:
    - `'full'`: send HTTP 200 with bytes `0..total_size-1`
    - `'partial'`: send HTTP 206 with bytes `start..end` (inclusive)
    - `'unsatisfiable'`: send HTTP 416 with `Content-Range: bytes */<total_size>`
    """
    if total_size <= 0:
        return ('unsatisfiable', 0, 0) if range_header else ('full', 0, -1)
    if not range_header or not str(range_header).strip():
        return ('full', 0, total_size - 1)

    if if_range and etag:
        ir = str(if_range).strip()
        et = str(etag).strip()
        # RFC 9110 §13.1.5: If-Range requires strong validator comparison; weak ETags (W/...) never match
        if ir.startswith('W/') or ir.startswith('w/') or et.startswith('W/') or et.startswith('w/') or ir != et:
            return ('full', 0, total_size - 1)

    raw = str(range_header).strip()
    if not raw.lower().startswith('bytes='):
        return ('full', 0, total_size - 1)
    spec = raw[6:].strip()
    if not spec or ',' in spec:
        # Multi-range requests: return full 200 per RFC 9110 / Plan A contract
        return ('full', 0, total_size - 1)

    if '-' not in spec:
        return ('unsatisfiable', 0, 0)
    start_s, end_s = spec.split('-', 1)
    start_s = start_s.strip()
    end_s = end_s.strip()

    if not start_s:
        # Suffix range: bytes=-N (strict ASCII decimal digits only)
        if not _ASCII_DIGITS_RE.match(end_s):
            return ('unsatisfiable', 0, 0)
        suffix_len = int(end_s)
        if suffix_len <= 0:
            return ('unsatisfiable', 0, 0)
        start = max(0, total_size - suffix_len)
        end = total_size - 1
        return ('partial', start, end)
    if not _ASCII_DIGITS_RE.match(start_s):
        return ('unsatisfiable', 0, 0)
    start = int(start_s)
    if start < 0 or start >= total_size:
        return ('unsatisfiable', 0, 0)
    if not end_s:
        end = total_size - 1
    else:
        if not _ASCII_DIGITS_RE.match(end_s):
            return ('unsatisfiable', 0, 0)
        end = int(end_s)
        if end < start:
            return ('unsatisfiable', 0, 0)
        end = min(end, total_size - 1)
    return ('partial', start, end)


def stream_file_range(
    abs_path: str,
    start: int,
    end: int,
    *,
    chunk_size: int = 65536,
) -> Iterator[bytes]:
    """Yield bounded chunks from `abs_path` covering inclusive byte range `[start, end]`."""
    remaining = max(0, (end - start) + 1)
    if remaining <= 0:
        return
    with open(abs_path, 'rb') as fp:
        fp.seek(start)
        while remaining > 0:
            to_read = min(chunk_size, remaining)
            chunk = fp.read(to_read)
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def build_replay_manifest(
    session_id: str,
    recordings: Sequence[Dict[str, Any]],
    events: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build unified multi-segment video + chapter replay manifest for a session."""
    ready_recs = [
        r for r in recordings
        if str(r.get('state') or '') == 'ready' and int(r.get('size_bytes') or 0) > 0
    ]
    pending_recs = [
        r for r in recordings
        if str(r.get('state') or '') in ('starting', 'recording', 'finalizing')
    ]

    if not ready_recs:
        has_ts = sum(1 for e in events if float(e.get('created_at') or 0) > 0) >= max(2, int(len(events) * 0.7))
        return {
            'version': 1,
            'session_id': session_id,
            'mode': 'event_timeline' if (len(events) >= 2 and has_ts) else 'step_only',
            'duration_ms': 0,
            'has_pending_recording': bool(pending_recs),
            'pending_recording_states': [str(r.get('state') or '') for r in pending_recs],
            'segments': [],
            'chapters': [],
        }

    # Build ordered segments, inserting explicit human_control privacy gaps between segments when applicable
    segments: List[Dict[str, Any]] = []
    seg_windows: List[Dict[str, Any]] = []
    cursor_ms = 0
    prev_end_ts = 0.0

    human_control_events = [
        e for e in events
        if str(e.get('kind') or '') == 'control.acquired'
    ]

    for idx, rec in enumerate(ready_recs):
        rid = str(rec.get('recording_id') or '')
        rec_start_ts = float(rec.get('media_started_at') or rec.get('started_at') or 0.0)
        dur_ms = int(rec.get('duration_ms') or 0)
        if dur_ms <= 0:
            rec_end_ts = float(rec.get('ended_at') or 0.0)
            dur_ms = max(1000, int((rec_end_ts - rec_start_ts) * 1000)) if rec_end_ts > rec_start_ts else 1000
        rec_end_ts = rec_start_ts + (dur_ms / 1000.0)

        if idx > 0 and prev_end_ts > 0 and rec_start_ts > prev_end_ts:
            had_human_takeover = any(
                prev_end_ts - 2.0 <= float(e.get('created_at') or 0.0) <= rec_start_ts + 2.0
                for e in human_control_events
            )
            if had_human_takeover:
                gap_ms = max(1000, min(int((rec_start_ts - prev_end_ts) * 1000), 120000))
                segments.append({
                    'kind': 'gap',
                    'start_ms': cursor_ms,
                    'duration_ms': gap_ms,
                    'reason': 'human_control',
                })
                cursor_ms += gap_ms

        media_url = (
            f'/api/tenant/agent/sessions/{urllib.parse.quote(session_id, safe="")}'
            f'/computer/recordings/{urllib.parse.quote(rid, safe="")}/video'
        )
        seg = {
            'kind': 'video',
            'recording_id': rid,
            'slot': str(rec.get('slot') or 'full'),
            'surface': str(rec.get('surface') or 'desktop_display'),
            'start_ms': cursor_ms,
            'duration_ms': dur_ms,
            'media_url': media_url,
            'mime_type': str(rec.get('mime_type') or 'video/webm'),
            'codec': str(rec.get('codec') or 'vp8'),
            'width': int(rec.get('width') or 0),
            'height': int(rec.get('height') or 0),
            'size_bytes': int(rec.get('size_bytes') or 0),
            'complete': bool(int(rec.get('complete') or 0)),
            'stop_reason': str(rec.get('stop_reason') or ''),
        }
        segments.append(seg)
        seg_windows.append({
            'recording_id': rid,
            'start_ms': cursor_ms,
            'duration_ms': dur_ms,
            'start_ts': rec_start_ts,
            'end_ts': rec_end_ts,
        })
        cursor_ms += dur_ms
        prev_end_ts = rec_end_ts

    # Map meaningful timeline events onto the closest video segment as cohesive seekable chapters.
    # Pair tool.started with tool.completed/tool.failed so composite browser <-> shell/code/file
    # transitions carry accurate active spans [offset_ms, end_offset_ms] and bounded output previews.
    chapters: List[Dict[str, Any]] = []
    open_by_call_id: Dict[str, Dict[str, Any]] = {}
    open_by_tool: Dict[str, List[Dict[str, Any]]] = {}

    for ev in events:
        kind = str(ev.get('kind') or '')
        if kind not in ('tool.started', 'tool.completed', 'tool.failed', 'file.changed', 'plan.updated', 'control.acquired'):
            continue
        ev_ts = float(ev.get('created_at') or 0.0)
        if ev_ts <= 0:
            continue
        matched: Optional[Dict[str, Any]] = None
        for w in seg_windows:
            if w['start_ts'] - 3.0 <= ev_ts <= w['end_ts'] + 3.0:
                matched = w
                break
        if matched is None:
            continue

        local_ms = int(round((ev_ts - matched['start_ts']) * 1000.0))
        local_ms = max(0, min(local_ms, matched['duration_ms']))
        global_ms = matched['start_ms'] + local_ms
        details = _extract_event_details(ev)
        tool_name = details['tool_name']
        call_id = details['call_id']
        surface = _classify_chapter_surface(kind, tool_name)

        # Pair completion/failure onto the matching open tool.started chapter
        if kind in ('tool.completed', 'tool.failed'):
            open_ch: Optional[Dict[str, Any]] = None
            if call_id and call_id in open_by_call_id:
                open_ch = open_by_call_id.pop(call_id)
            elif tool_name and open_by_tool.get(tool_name):
                open_ch = open_by_tool[tool_name].pop()
            if open_ch is not None and open_ch.get('recording_id') == matched['recording_id']:
                open_ch['end_offset_ms'] = max(int(open_ch['offset_ms']) + 350, global_ms)
                open_ch['status'] = 'failed' if kind == 'tool.failed' else 'completed'
                if details['stdout']:
                    open_ch['stdout'] = details['stdout']
                if details['stderr']:
                    open_ch['stderr'] = details['stderr']
                if details['exit_code'] is not None:
                    open_ch['exit_code'] = details['exit_code']
                if details['path'] and not open_ch.get('path'):
                    open_ch['path'] = details['path']
                if ev.get('asset_id') and not open_ch.get('asset_id'):
                    open_ch['asset_id'] = str(ev.get('asset_id') or '')
                continue

        # Avoid duplicate file.changed chapter right after a paired sandbox_write_file for the same path
        if kind == 'file.changed' and chapters:
            prev = chapters[-1]
            if (
                prev.get('tool_name') == 'sandbox_write_file'
                and details['path']
                and prev.get('path') == details['path']
                and abs(global_ms - int(prev.get('end_offset_ms') or prev.get('offset_ms') or 0)) <= 1500
            ):
                continue

        chapter: Dict[str, Any] = {
            'event_id': str(ev.get('event_id') or ''),
            'seq': int(ev.get('seq') or 0),
            'recording_id': matched['recording_id'],
            'offset_ms': global_ms,
            'end_offset_ms': min(matched['start_ms'] + matched['duration_ms'], global_ms + 1200),
            'local_offset_ms': local_ms,
            'kind': kind,
            'surface': surface,
            'tool_name': tool_name,
            'status': 'failed' if kind == 'tool.failed' else ('running' if kind == 'tool.started' else 'completed'),
            'label': str(ev.get('summary') or kind),
            'asset_id': str(ev.get('asset_id') or ''),
        }
        if call_id:
            chapter['call_id'] = call_id
        if details['command']:
            chapter['command'] = details['command']
        if details['code']:
            chapter['code'] = details['code']
        if details['path']:
            chapter['path'] = details['path']
        if details['url']:
            chapter['url'] = details['url']
        if details['stdout']:
            chapter['stdout'] = details['stdout']
        if details['stderr']:
            chapter['stderr'] = details['stderr']
        if details['exit_code'] is not None:
            chapter['exit_code'] = details['exit_code']

        chapters.append(chapter)
        if kind == 'tool.started':
            if call_id:
                open_by_call_id[call_id] = chapter
            if tool_name:
                open_by_tool.setdefault(tool_name, []).append(chapter)

    # Clamp chapter end_offset_ms so spans never overlap into the next chapter of a different surface
    for idx, ch in enumerate(chapters):
        if idx + 1 < len(chapters):
            nxt = chapters[idx + 1]
            nxt_start = int(nxt['offset_ms'])
            if nxt.get('surface') != ch.get('surface') and int(ch['end_offset_ms']) > nxt_start:
                ch['end_offset_ms'] = max(int(ch['offset_ms']), nxt_start)

    return {
        'version': 1,
        'session_id': session_id,
        'mode': 'video',
        'duration_ms': cursor_ms,
        'has_pending_recording': bool(pending_recs),
        'pending_recording_states': [str(r.get('state') or '') for r in pending_recs],
        'segments': segments,
        'chapters': chapters,
    }
