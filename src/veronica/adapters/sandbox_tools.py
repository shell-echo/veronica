"""Built-in governed Sandbox & Autonomous Planner tools for Veronica's multi-step agent loop.

Exposes `shell-echo/sandbox` operations (`sandbox_exec`, `sandbox_python`, `sandbox_list_files`,
`sandbox_read_file`, `sandbox_write_file`, `sandbox_ensure_capability`) and structured task
planning (`update_plan`) as `LlmToolDefinition` schemas that run strictly inside Veronica's
BP03 grant/budget, RBAC, HITL, and audit-claim governance loop.
"""

from __future__ import annotations

import json
import time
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
))

PLANNER_TOOL_NAMES = frozenset((
    'update_plan',
))

BUILTIN_AUTONOMOUS_TOOL_NAMES = SANDBOX_TOOL_NAMES | PLANNER_TOOL_NAMES

_VALID_PLAN_STATUSES = frozenset(('pending', 'in_progress', 'done', 'blocked'))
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
                'outputs: /mnt/user-data/outputs).'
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
                'Hot-attach a composable capability slot to the session sandbox (e.g. browser, desktop, vscode, jupyter).'
            ),
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'capability': {'type': 'string', 'description': 'Capability slot ID (e.g. browser, desktop).'},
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
    )


def builtin_planner_tool_definitions() -> Tuple[LlmToolDefinition, ...]:
    """Return canonical tool schema for structured autonomous task planning (Manus-style Todo)."""
    return (
        LlmToolDefinition(
            name='update_plan',
            description=(
                'Create or update the live execution plan checklist shown to the user. '
                'Call this before starting multi-step work and after completing each milestone.'
            ),
            parameters_json=_schema_json({
                'type': 'object',
                'properties': {
                    'goal': {'type': 'string', 'description': 'Concise overall task goal.'},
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
                                    'enum': ['pending', 'in_progress', 'done', 'blocked'],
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
    steps: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_steps):
        if not isinstance(item, dict):
            raise ValueError('plan-step-must-be-object')
        title = str(item.get('title') or '').strip()[:160]
        if not title:
            raise ValueError('plan-step-empty-title')
        status = str(item.get('status') or 'pending').strip().lower()
        if status not in _VALID_PLAN_STATUSES:
            raise ValueError(f'plan-step-invalid-status:{status}')
        step_id = str(item.get('id') or f's{idx + 1}').strip()[:32]
        note = str(item.get('note') or '').strip()[:240]
        entry: Dict[str, Any] = {'id': step_id, 'title': title, 'status': status}
        if note:
            entry['note'] = note
        steps.append(entry)

    return {
        'goal': goal,
        'steps': steps,
        'updated_at': int(time.time()),
    }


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

    def _dispatch(tool_name: str, args: dict) -> dict:
        if enable_planner and tool_name == 'update_plan':
            try:
                plan = normalize_plan_payload(args)
                stored = on_plan_update(plan)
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
                        return {'ok': False, 'error': 'sandbox-exec-empty-command'}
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
                    return {
                        'ok': int(r.get('exit_code', 0)) == 0,
                        'exit_code': int(r.get('exit_code', 0)),
                        'capability': inner.get('capability', cap) if isinstance(inner, dict) else cap,
                        'stdout': stdout,
                        'stderr': stderr,
                        'truncated': out_trunc or err_trunc,
                    }

                if tool_name == 'sandbox_python':
                    code = args.get('code')
                    if not isinstance(code, str) or not code.strip():
                        return {'ok': False, 'error': 'sandbox-python-empty-code'}
                    timeout_sec = args.get('timeout_seconds', 30)
                    res = sandbox_ops['python'](code=code, timeout_seconds=timeout_sec)
                    inner = res.get('python', {}) if isinstance(res, dict) else {}
                    stdout, out_trunc = _truncate_text(str(inner.get('stdout') or ''))
                    stderr, err_trunc = _truncate_text(str(inner.get('stderr') or ''))
                    return {
                        'ok': inner.get('error') is None and not bool(inner.get('timed_out', False)),
                        'stdout': stdout,
                        'stderr': stderr,
                        'result': str(inner.get('result') or '')[:4096],
                        'error': inner.get('error'),
                        'timed_out': bool(inner.get('timed_out', False)),
                        'truncated': out_trunc or err_trunc or bool(inner.get('truncated', False)),
                    }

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
            except (SandboxBoundaryError, ValueError) as exc:
                err_code = exc.error_code if isinstance(exc, SandboxBoundaryError) else str(exc)
                return {'ok': False, 'error': err_code}

        return fallback_executor(tool_name, args)

    return _dispatch
