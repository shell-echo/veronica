"""Domain-neutral deterministic artifact verifier for Verify-Critique-Refine loops.

Validates draft or final deliverables under `/mnt/user-data/(workspace|outputs|uploads)`
inside the isolated sandbox container using `artifact_verifier_worker.py`, returning a
normalized defect report consumable by text-only or multimodal models alike.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
import re
import shlex
from typing import Any, Callable, Dict
import zlib

from veronica.adapters.sandbox_boundary import MAX_EXEC_COMMAND_BYTES, normalize_sandbox_workspace_path

_STRICT_SHA256_RE = re.compile(r'^[0-9a-f]{64}\Z')
_VALID_VERIFICATION_STATUSES = frozenset(('passed', 'failed', 'skipped', 'unsupported'))


def prepare_verify_request(args: Dict[str, Any]) -> Dict[str, Any]:
    allowed = {'path', 'render_check', 'capability'}
    if set(args) - allowed:
        raise ValueError('sandbox-verify-invalid-fields')
    raw_path = args.get('path')
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ValueError('sandbox-verify-invalid-path')
    norm_path = normalize_sandbox_workspace_path(raw_path)
    if norm_path != raw_path:
        raise ValueError('sandbox-workspace-path-outside-roots')
    render_check = args.get('render_check', False)
    if type(render_check) is not bool:
        raise ValueError('sandbox-verify-invalid-fields')
    cap = args.get('capability')
    if cap is not None and (not isinstance(cap, str) or cap not in ('coding', 'office', 'full')):
        raise ValueError('sandbox-verify-invalid-capability')
    out: Dict[str, Any] = {'path': norm_path, 'render_check': render_check}
    if cap is not None:
        out['capability'] = cap
    return out


def verify_command(req: Dict[str, Any]) -> str:
    script = Path(__file__).with_name('adapters').joinpath('artifact_verifier_worker.py').read_text(encoding='utf-8')
    compressed = base64.b64encode(zlib.compress(script.encode('utf-8'), level=9)).decode('ascii')
    loader = f"import base64,zlib;exec(zlib.decompress(base64.b64decode({compressed!r})),{{'__name__':'__main__'}})"
    payload = {'operation': 'verify_artifact', 'path': req['path'], 'render_check': bool(req.get('render_check', False))}
    data = base64.b64encode(json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).decode('ascii')
    cmd = shlex.join(['python3', '-B', '-I', '-c', loader, data])
    if len(cmd.encode('utf-8')) > MAX_EXEC_COMMAND_BYTES:
        raise ValueError('sandbox-verify-command-too-large')
    return cmd


def execute_verify_artifact(
    args: Dict[str, Any],
    execute: Callable[..., Dict[str, Any]],
    *,
    default_capability: str = 'coding',
) -> Dict[str, Any]:
    req = prepare_verify_request(args)
    cmd = verify_command(req)
    cap = req.get('capability') or ('office' if req.get('render_check') else default_capability)
    timeout_s = 90 if req.get('render_check') else 25
    res = execute(command=cmd, capability=cap, timeout_seconds=timeout_s)
    inner = res.get('exec', {}) if isinstance(res, dict) else {}
    r = inner.get('result', {}) if isinstance(inner, dict) else {}
    if r.get('exit_code') != 0 or r.get('truncated'):
        raise ValueError('sandbox-verify-outcome-unknown')
    doc = json.loads(r.get('stdout') or '')
    if not isinstance(doc, dict) or type(doc.get('ok')) is not bool:
        raise ValueError('sandbox-verify-invalid-result')
    if doc['ok'] is True:
        v_path = doc.get('path')
        v_sha = doc.get('sha256')
        v_status = doc.get('verification_status')
        v_passed = doc.get('validation_passed')
        blk = doc.get('blocking_defect_count')
        dc = doc.get('defect_count')
        wc = doc.get('warning_defect_count')
        if (
            not isinstance(v_path, str)
            or normalize_sandbox_workspace_path(v_path) != req['path']
            or not isinstance(v_sha, str)
            or _STRICT_SHA256_RE.fullmatch(v_sha) is None
            or v_status not in _VALID_VERIFICATION_STATUSES
            or type(v_passed) is not bool
            or type(blk) is not int
            or blk < 0
            or type(dc) is not int
            or dc < blk
            or type(wc) is not int
            or wc < 0
            or dc < blk + wc
            or v_passed != (v_status == 'passed' and blk == 0)
        ):
            raise ValueError('sandbox-verify-invalid-result')
        if blk > 0:
            doc = dict(doc)
            if blk >= 2:
                doc['repair_guidance'] = (
                    f'Fix ALL {blk} blocking defects together in ONE sandbox_str_replace(edits=[...]) '
                    'or script update, re-run the generator, then re-verify ONCE instead of fixing one defect per turn.'
                )
            else:
                doc['repair_guidance'] = (
                    'Fix this blocking defect, re-run the generator, and re-verify before present_files.'
                )
    return doc
