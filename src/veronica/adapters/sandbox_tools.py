"""Built-in governed Sandbox & Autonomous Planner tools for Veronica's multi-step agent loop.

Exposes `shell-echo/sandbox` operations (`sandbox_exec`, `sandbox_python`, `sandbox_list_files`,
`sandbox_read_file`, `sandbox_write_file`, `sandbox_ensure_capability`) and structured task
planning (`update_plan`) as `LlmToolDefinition` schemas that run strictly inside Veronica's
BP03 grant/budget, RBAC, HITL, and audit-claim governance loop.
"""

from __future__ import annotations

import base64
import json
import time
import urllib.parse
from typing import Any, Callable, Dict, List, Optional, Tuple

from veronica.adapters.llm_provider_boundary import LlmToolDefinition
from veronica.adapters.sandbox_boundary import (
    MAX_FILE_READ_BYTES,
    MAX_FILE_WRITE_BYTES,
    SandboxBoundaryError,
    normalize_sandbox_workspace_path,
    validate_sandbox_access_mode,
    validate_sandbox_capability,
)

SANDBOX_TOOL_NAMES = frozenset((
    'sandbox_exec',
    'sandbox_python',
    'sandbox_list_files',
    'sandbox_read_file',
    'sandbox_write_file',
    'sandbox_ensure_capability',
    'sandbox_browser_open',
))

PLANNER_TOOL_NAMES = frozenset((
    'update_plan',
))

BUILTIN_AUTONOMOUS_TOOL_NAMES = SANDBOX_TOOL_NAMES | PLANNER_TOOL_NAMES

_VALID_PLAN_STATUSES = frozenset(('pending', 'in_progress', 'done', 'blocked', 'skipped'))
_PLAN_STATUS_ALIASES = {
    'completed': 'done',
    'complete': 'done',
    'finished': 'done',
    'success': 'done',
    'succeeded': 'done',
    'running': 'in_progress',
    'active': 'in_progress',
    'working': 'in_progress',
    'in-progress': 'in_progress',
    'todo': 'pending',
    'queued': 'pending',
    'waiting': 'pending',
    'failed': 'blocked',
    'error': 'blocked',
    'cancelled': 'skipped',
    'canceled': 'skipped',
    'obsolete': 'skipped',
    'superseded': 'skipped',
    'dropped': 'skipped',
}
_ADAPTIVE_REPLAN_HINT = (
    'This step encountered an error or environment constraint. Re-evaluate before proceeding: '
    'do not rigidly follow a broken plan—if an alternative or fallback approach is better, '
    'call update_plan with a concise revision_reason to adapt remaining steps (add recovery steps '
    'or mark obsolete steps as skipped/blocked).'
)
_MAX_PLAN_STEPS = 20
_MAX_TOOL_STDOUT_CHARS = 16384


def _schema_json(obj: Dict[str, Any]) -> str:
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def builtin_sandbox_tool_definitions() -> Tuple[LlmToolDefinition, ...]:
    """Return canonical OpenAI/Veronica tool schemas for isolated shell-echo/sandbox execution."""
    return (
        LlmToolDefinition(
            name='sandbox_exec',
            description=(
                'Execute a bounded shell command inside the session isolated container sandbox '
                '(workspace root: /mnt/user-data/workspace, uploads: /mnt/user-data/uploads, '
                'outputs: /mnt/user-data/outputs). Networking: containers remain NetworkMode=none; '
                'when an operator-governed egress policy is attached, HTTP_PROXY/HTTPS_PROXY is '
                'automatically injected so standard tools (curl, python3 urllib/requests, pip, node) '
                'work transparently without manual socket flags. If neither HTTP_PROXY nor '
                'SANDBOX_EGRESS_SOCKET is set (or a single connectivity check fails with DNS/no-route), '
                'do not run repeated network/gateway probes—report the offline sandbox boundary concisely.'
            ),
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'command': {'type': 'string', 'description': 'Shell command to run (<= 32 KiB).'},
                    'capability': {
                        'type': 'string',
                        'description': 'Optional capability slot to target (default: coding).',
                    },
                    'cwd': {'type': 'string', 'description': 'Optional working directory inside container.'},
                    'timeout_seconds': {
                        'type': 'integer',
                        'description': 'Timeout in seconds (1..300, default 30).',
                    },
                },
                'required': ['command'],
                'additionalProperties': False,
            }),
        ),
        LlmToolDefinition(
            name='sandbox_python',
            description=(
                'Run Python code in the session persistent stateful code interpreter inside the sandbox. '
                'Variables and imports persist across calls in the same session.'
            ),
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'code': {'type': 'string', 'description': 'Python source code to execute.'},
                    'timeout_seconds': {
                        'type': 'integer',
                        'description': 'Timeout in seconds (1..300, default 30).',
                    },
                },
                'required': ['code'],
                'additionalProperties': False,
            }),
        ),
        LlmToolDefinition(
            name='sandbox_list_files',
            description='List files and directories under /mnt/user-data/workspace, /uploads, or /outputs.',
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'path': {
                        'type': 'string',
                        'description': 'Directory path (default: /mnt/user-data/workspace).',
                    },
                },
                'additionalProperties': False,
            }),
        ),
        LlmToolDefinition(
            name='sandbox_read_file',
            description='Read a text or binary file inside /mnt/user-data/{workspace,uploads,outputs}.',
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'path': {'type': 'string', 'description': 'Absolute path under /mnt/user-data/*.'},
                },
                'required': ['path'],
                'additionalProperties': False,
            }),
        ),
        LlmToolDefinition(
            name='sandbox_write_file',
            description=(
                'Create or overwrite a UTF-8 file under /mnt/user-data/workspace or /mnt/user-data/outputs '
                '(<= 44 KiB). For large generated files (> 4 KiB such as full HTML/SVG reports), prefer writing '
                'them via a concise sandbox_python script to avoid JSON truncation.'
            ),
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'path': {
                        'type': 'string',
                        'description': 'Target path under /mnt/user-data/workspace or /mnt/user-data/outputs.',
                    },
                    'content': {'type': 'string', 'description': 'UTF-8 file content to write.'},
                },
                'required': ['path', 'content'],
                'additionalProperties': False,
            }),
        ),
        LlmToolDefinition(
            name='sandbox_ensure_capability',
            description=(
                'Hot-attach a composable capability slot to the session sandbox (prefer "full" for '
                'interactive browser/desktop + command work; standalone "browser"/"desktop" slots do not '
                'accept shell exec).'
            ),
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'capability': {'type': 'string', 'description': 'Capability slot ID (e.g. full, browser, desktop).'},
                    'access_mode': {
                        'type': 'string',
                        'enum': ['view', 'control'],
                        'description': 'Optional interactive access mode.',
                    },
                },
                'required': ['capability'],
                'additionalProperties': False,
            }),
        ),
        LlmToolDefinition(
            name='sandbox_browser_open',
            description=(
                'Open a webpage URL in the live sandbox Chromium browser so the user can visually see and '
                'interact with the rendered webpage in their Sandbox Browser panel. Automatically attaches the '
                '"full" slot if needed, navigates Chromium over the governed egress proxy, captures a live '
                'screenshot for the user viewer, and returns the page title, final URL, and visible text '
                'excerpt. ALWAYS use this tool when the user asks to open or visit a website (e.g. "打开百度", '
                '"open example.com").'
            ),
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'url': {
                        'type': 'string',
                        'description': 'Target http:// or https:// webpage URL to open in Chromium.',
                    },
                    'wait_seconds': {
                        'type': 'number',
                        'description': 'Seconds to wait for page rendering after navigation (default 2.5, max 8).',
                    },
                },
                'required': ['url'],
                'additionalProperties': False,
            }),
        ),
    )


def builtin_planner_tool_definitions() -> Tuple[LlmToolDefinition, ...]:
    """Return canonical tool schema for adaptive autonomous task planning (living Todo roadmap)."""
    return (
        LlmToolDefinition(
            name='update_plan',
            description=(
                'Create or dynamically revise the live execution plan shown to the user. '
                'Treat this plan as a living roadmap, NOT a rigid fixed script: call it before '
                'starting multi-step work, after completing milestones, AND whenever a tool fails, '
                'a dependency/resource is missing, or new observations change the optimal path. '
                'Freely add recovery/fallback steps, reorder or split remaining work, mark obsolete '
                'steps as skipped, and provide a concise revision_reason whenever you adapt the plan.'
            ),
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'goal': {'type': 'string', 'description': 'Concise overall task goal (may be refined if scope adapts).'},
                    'revision_reason': {
                        'type': 'string',
                        'description': (
                            'Short human-readable reason when dynamically adapting/revising the plan due to '
                            'an anomaly, failure, or new finding (omit for routine progress ticks).'
                        ),
                    },
                    'steps': {
                        'type': 'array',
                        'description': 'Ordered checklist of concrete steps (max 20).',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'id': {'type': 'string'},
                                'title': {'type': 'string'},
                                'status': {
                                    'type': 'string',
                                    'enum': ['pending', 'in_progress', 'done', 'blocked', 'skipped'],
                                },
                                'note': {'type': 'string'},
                            },
                            'required': ['title', 'status'],
                        },
                    },
                },
                'required': ['steps'],
                'additionalProperties': False,
            }),
        ),
    )


def normalize_plan_payload(args: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalize an `update_plan` tool argument payload."""
    if not isinstance(args, dict):
        raise ValueError('plan-invalid-payload')
    raw_steps = args.get('steps')
    if not isinstance(raw_steps, list) or len(raw_steps) == 0:
        raise ValueError('plan-steps-required')
    if len(raw_steps) > _MAX_PLAN_STEPS:
        raise ValueError('plan-too-many-steps')

    goal = str(args.get('goal') or '').strip()[:240]
    revision_reason = str(args.get('revision_reason') or '').strip()[:240]
    steps: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_steps):
        if not isinstance(item, dict):
            raise ValueError('plan-step-must-be-object')
        title = str(item.get('title') or '').strip()[:160]
        if not title:
            raise ValueError('plan-step-empty-title')
        raw_status = str(item.get('status') or 'pending').strip().lower()
        status = _PLAN_STATUS_ALIASES.get(raw_status, raw_status)
        if status not in _VALID_PLAN_STATUSES:
            raise ValueError(f'plan-step-invalid-status:{raw_status}')
        step_id = str(item.get('id') or f's{idx + 1}').strip()[:32]
        note = str(item.get('note') or '').strip()[:240]
        entry: Dict[str, Any] = {'id': step_id, 'title': title, 'status': status}
        if note:
            entry['note'] = note
        steps.append(entry)

    out: Dict[str, Any] = {
        'goal': goal,
        'steps': steps,
        'updated_at': int(time.time()),
    }
    if revision_reason:
        out['revision_reason'] = revision_reason
    return out


def _truncate_text(text: str, limit: int = _MAX_TOOL_STDOUT_CHARS) -> Tuple[str, bool]:
    if len(text) <= limit:
        return text, False
    return text[:limit] + '\n...[truncated]', True


def build_autonomous_tool_dispatcher(
    *,
    sandbox_ops: Dict[str, Callable[..., Dict[str, Any]]],
    on_plan_update: Callable[[Dict[str, Any]], Dict[str, Any]],
    fallback_executor: Callable[[str, dict], dict],
    enable_sandbox: bool = False,
    enable_planner: bool = False,
) -> Callable[[str, dict], dict]:
    """Compose built-in sandbox + planner tools (only when explicitly enabled) with governed B08 module fallback."""
    plan_state_ref: Dict[str, Any] = {'plan': None}

    def _attach_replan_hint(res: dict) -> dict:
        if enable_planner and res.get('ok') is False and 'replan_hint' not in res:
            res = dict(res)
            res['replan_hint'] = _ADAPTIVE_REPLAN_HINT
        return res

    def _dispatch(tool_name: str, args: dict) -> dict:
        if enable_planner and tool_name == 'update_plan':
            try:
                plan = normalize_plan_payload(args)
                prev = plan_state_ref['plan']
                prev_rev = int(prev.get('revision', 1)) if isinstance(prev, dict) else 0
                prev_revisions = list(prev.get('revisions') or []) if isinstance(prev, dict) else []
                prev_sig = (
                    (prev.get('goal', ''), [s.get('title', '') for s in (prev.get('steps') or [])])
                    if isinstance(prev, dict)
                    else None
                )
                cur_sig = (plan.get('goal', ''), [s.get('title', '') for s in plan.get('steps', [])])
                reason = str(plan.get('revision_reason') or '').strip()
                if prev is None:
                    revision = 1
                elif reason or cur_sig != prev_sig:
                    revision = prev_rev + 1
                    prev_revisions.append({
                        'revision': revision,
                        'reason': reason or 'Plan steps updated based on execution feedback',
                        'updated_at': plan['updated_at'],
                    })
                    prev_revisions = prev_revisions[-8:]
                else:
                    revision = prev_rev
                plan['revision'] = revision
                if prev_revisions:
                    plan['revisions'] = prev_revisions
                if not reason and prev_revisions:
                    plan['revision_reason'] = prev_revisions[-1]['reason']
                stored = on_plan_update(plan)
                plan_state_ref['plan'] = stored
                return {
                    'ok': True,
                    'plan': stored,
                    '_veronica_plan': stored,
                }
            except ValueError as exc:
                return {'ok': False, 'error': str(exc)}

        if enable_sandbox and tool_name in SANDBOX_TOOL_NAMES:
            try:
                if tool_name == 'sandbox_exec':
                    cmd = args.get('command')
                    if not isinstance(cmd, str) or not cmd.strip():
                        return _attach_replan_hint({'ok': False, 'error': 'sandbox-exec-empty-command'})
                    cap = validate_sandbox_capability(args['capability']) if args.get('capability') else 'coding'
                    cwd = args.get('cwd')
                    timeout_sec = args.get('timeout_seconds', 30)
                    res = sandbox_ops['exec'](
                        command=cmd,
                        capability=cap,
                        cwd=cwd,
                        timeout_seconds=timeout_sec,
                    )
                    inner = res.get('exec', {})
                    r = inner.get('result', {}) if isinstance(inner, dict) else {}
                    stdout, out_trunc = _truncate_text(str(r.get('stdout') or ''))
                    stderr, err_trunc = _truncate_text(str(r.get('stderr') or ''))
                    return _attach_replan_hint({
                        'ok': int(r.get('exit_code', 0)) == 0,
                        'exit_code': int(r.get('exit_code', 0)),
                        'capability': inner.get('capability', cap) if isinstance(inner, dict) else cap,
                        'stdout': stdout,
                        'stderr': stderr,
                        'truncated': out_trunc or err_trunc,
                    })

                if tool_name == 'sandbox_python':
                    code = args.get('code')
                    if not isinstance(code, str) or not code.strip():
                        return _attach_replan_hint({'ok': False, 'error': 'sandbox-python-empty-code'})
                    timeout_sec = args.get('timeout_seconds', 30)
                    res = sandbox_ops['python'](code=code, timeout_seconds=timeout_sec)
                    inner = res.get('python', {}) if isinstance(res, dict) else {}
                    stdout, out_trunc = _truncate_text(str(inner.get('stdout') or ''))
                    stderr, err_trunc = _truncate_text(str(inner.get('stderr') or ''))
                    return _attach_replan_hint({
                        'ok': inner.get('error') is None and not bool(inner.get('timed_out', False)),
                        'stdout': stdout,
                        'stderr': stderr,
                        'result': str(inner.get('result') or '')[:4096],
                        'error': inner.get('error'),
                        'timed_out': bool(inner.get('timed_out', False)),
                        'truncated': out_trunc or err_trunc or bool(inner.get('truncated', False)),
                    })

                if tool_name == 'sandbox_list_files':
                    path = str(args.get('path') or '/mnt/user-data/workspace')
                    norm = normalize_sandbox_workspace_path(path)
                    res = sandbox_ops['list_files'](path=norm)
                    return {'ok': True, **res.get('listing', res)}

                if tool_name == 'sandbox_read_file':
                    path = str(args.get('path') or '')
                    norm = normalize_sandbox_workspace_path(path)
                    res = sandbox_ops['read_file'](path=norm, max_bytes=MAX_FILE_READ_BYTES)
                    file_data = res.get('file', res)
                    content_txt = file_data.get('content')
                    if isinstance(content_txt, str):
                        clipped, trunc = _truncate_text(content_txt)
                        return {
                            'ok': True,
                            'path': norm,
                            'size': file_data.get('size', len(content_txt)),
                            'is_text': True,
                            'content': clipped,
                            'truncated': trunc or bool(file_data.get('truncated', False)),
                        }
                    return {
                        'ok': True,
                        'path': norm,
                        'size': file_data.get('size', 0),
                        'is_text': False,
                        'note': 'Binary file; download via Workspace Sandbox Files tab.',
                    }

                if tool_name == 'sandbox_write_file':
                    path = str(args.get('path') or '')
                    norm = normalize_sandbox_workspace_path(
                        path,
                        allowed_roots=('/mnt/user-data/workspace', '/mnt/user-data/outputs'),
                    )
                    content = args.get('content')
                    if not isinstance(content, str):
                        return {'ok': False, 'error': 'sandbox-write-file-content-must-be-string'}
                    raw = content.encode('utf-8')
                    if len(raw) > MAX_FILE_WRITE_BYTES:
                        return {'ok': False, 'error': 'sandbox-write-file-too-large'}
                    res = sandbox_ops['write_file'](path=norm, content_bytes=raw)
                    return {'ok': True, **res.get('file', res)}

                if tool_name == 'sandbox_ensure_capability':
                    cap = validate_sandbox_capability(str(args.get('capability') or ''))
                    mode = validate_sandbox_access_mode(args.get('access_mode')) if args.get('access_mode') else None
                    res = sandbox_ops['ensure_capability'](capability=cap, access_mode=mode)
                    return {'ok': True, 'capability': cap, 'ensured': res.get('ensured', res)}

                if tool_name == 'sandbox_browser_open':
                    raw_url = str(args.get('url') or '').strip()
                    if not raw_url:
                        return _attach_replan_hint({'ok': False, 'error': 'sandbox-browser-empty-url'})
                    if not raw_url.lower().startswith(('http://', 'https://')):
                        raw_url = 'https://' + raw_url
                    parsed_url = urllib.parse.urlparse(raw_url)
                    if parsed_url.scheme not in ('http', 'https') or not parsed_url.netloc:
                        return _attach_replan_hint({'ok': False, 'error': 'sandbox-browser-invalid-url'})
                    if any(ch in raw_url for ch in ('\x00', '\r', '\n')):
                        return _attach_replan_hint({'ok': False, 'error': 'sandbox-browser-invalid-url'})
                    wait_raw = args.get('wait_seconds', 2.5)
                    try:
                        wait_sec = max(1.0, min(float(wait_raw), 8.0))
                    except (TypeError, ValueError):
                        wait_sec = 2.5

                    sandbox_ops['ensure_capability'](capability='full')
                    url_b64 = base64.b64encode(raw_url.encode('utf-8')).decode('ascii')
                    py_script = '\n'.join([
                        'import base64,json,os,socket,time,urllib.request',
                        f'url=base64.b64decode({url_b64!r}).decode("utf-8")',
                        'opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))',
                        'targets=json.loads(opener.open("http://127.0.0.1:9222/json/list",timeout=5).read())',
                        'page=next(t for t in targets if t.get("type")=="page")',
                        'path=page["webSocketDebuggerUrl"].split("127.0.0.1:9222",1)[1]',
                        's=socket.create_connection(("127.0.0.1",9222),timeout=10)',
                        'key=base64.b64encode(os.urandom(16)).decode()',
                        's.sendall((f"GET {path} HTTP/1.1\\r\\nHost: 127.0.0.1:9222\\r\\nUpgrade: websocket\\r\\nConnection: Upgrade\\r\\nSec-WebSocket-Key: {key}\\r\\nSec-WebSocket-Version: 13\\r\\n\\r\\n").encode())',
                        's.recv(4096)',
                        'def send_ws(obj):',
                        '    data=json.dumps(obj).encode()',
                        '    mask=os.urandom(4)',
                        '    n=len(data)',
                        '    hdr=bytearray([0x81,0x80|n]) if n<126 else bytearray([0x81,0x80|126,(n>>8)&255,n&255])',
                        '    hdr.extend(mask);hdr.extend(bytes(b^mask[i%4] for i,b in enumerate(data)))',
                        '    s.sendall(hdr)',
                        'def recv_ws(target_id, timeout=5.0):',
                        '    s.settimeout(timeout)',
                        '    buf=bytearray()',
                        '    deadline=time.time()+timeout',
                        '    while time.time()<deadline:',
                        '        try:',
                        '            chunk=s.recv(8192)',
                        '            if not chunk: break',
                        '            buf.extend(chunk)',
                        '        except Exception:',
                        '            break',
                        '        while len(buf)>=2:',
                        '            ln=buf[1]&0x7f; off=2',
                        '            if ln==126:',
                        '                if len(buf)<4: break',
                        '                ln=(buf[2]<<8)|buf[3]; off=4',
                        '            elif ln==127:',
                        '                if len(buf)<10: break',
                        '                ln=int.from_bytes(buf[2:10],"big"); off=10',
                        '            if len(buf)<off+ln: break',
                        '            payload=bytes(buf[off:off+ln]); del buf[:off+ln]',
                        '            try:',
                        '                msg=json.loads(payload.decode("utf-8","ignore"))',
                        '                if msg.get("id")==target_id: return msg',
                        '            except Exception: pass',
                        '    return {}',
                        'send_ws({"id":1,"method":"Page.navigate","params":{"url":url}})',
                        'nav=recv_ws(1, timeout=6.0)',
                        f'time.sleep({wait_sec:.2f})',
                        'send_ws({"id":2,"method":"Runtime.evaluate","params":{"expression":"JSON.stringify({title:document.title||\\"\\",url:location.href||\\"\\",text:(document.body&&document.body.innerText?document.body.innerText:\\"\\").slice(0,2400)})","returnByValue":True}})',
                        'ev=recv_ws(2, timeout=5.0)',
                        's.close()',
                        'val=((ev.get("result") or {}).get("result") or {}).get("value")',
                        'info=json.loads(val) if isinstance(val,str) else {}',
                        'err_text=((nav.get("result") or {}).get("errorText")) or ""',
                        'print(json.dumps({"ok":not bool(err_text),"error":err_text,"title":info.get("title",""),"url":info.get("url",url),"text":info.get("text","")},ensure_ascii=False))',
                    ])
                    script_b64 = base64.b64encode(py_script.encode('utf-8')).decode('ascii')
                    cmd = f"python3 -c \"import base64;exec(base64.b64decode('{script_b64}').decode())\""
                    exec_res = sandbox_ops['exec'](command=cmd, capability='full', timeout_seconds=25)
                    inner = exec_res.get('exec', {}) if isinstance(exec_res, dict) else {}
                    r = inner.get('result', {}) if isinstance(inner, dict) else {}
                    stdout_raw = str(r.get('stdout') or '').strip()
                    page_info: Dict[str, Any] = {}
                    if stdout_raw:
                        for line in reversed(stdout_raw.splitlines()):
                            try:
                                parsed_line = json.loads(line)
                                if isinstance(parsed_line, dict):
                                    page_info = parsed_line
                                    break
                            except Exception:
                                continue
                    frame_asset_id = ''
                    capture_fn = sandbox_ops.get('capture_frame')
                    if callable(capture_fn):
                        try:
                            cap_res = capture_fn(slot='full', surface='browser_page')
                            asset = cap_res.get('asset') if isinstance(cap_res, dict) else None
                            if isinstance(asset, dict) and asset.get('asset_id'):
                                frame_asset_id = str(asset['asset_id'])
                        except Exception:
                            frame_asset_id = ''
                    if int(r.get('exit_code', 1)) != 0 or (page_info and not page_info.get('ok', True)):
                        err_msg = str(page_info.get('error') or r.get('stderr') or 'browser-navigation-failed')[:300]
                        return _attach_replan_hint({
                            'ok': False,
                            'error': err_msg,
                            'url': page_info.get('url', raw_url),
                            'slot': 'full',
                            'frame_asset_id': frame_asset_id,
                        })
                    excerpt, trunc = _truncate_text(str(page_info.get('text') or ''), limit=2400)
                    return {
                        'ok': True,
                        'slot': 'full',
                        'surface': 'browser_page',
                        'url': str(page_info.get('url') or raw_url),
                        'title': str(page_info.get('title') or ''),
                        'text_excerpt': excerpt,
                        'truncated': trunc,
                        'frame_asset_id': frame_asset_id,
                    }
            except (SandboxBoundaryError, ValueError) as exc:
                err_code = exc.error_code if isinstance(exc, SandboxBoundaryError) else str(exc)
                return _attach_replan_hint({'ok': False, 'error': err_code})

        return fallback_executor(tool_name, args)

    return _dispatch
