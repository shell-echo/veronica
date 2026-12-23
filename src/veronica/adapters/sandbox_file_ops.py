"""Bounded sandbox file commands and server-side append replay protection."""
import base64
import hashlib
import json
from pathlib import Path
import re
import shlex
import uuid

from .sandbox_boundary import MAX_EXEC_COMMAND_BYTES, normalize_sandbox_workspace_path


def prepare_request(name, args):
    if name == 'sandbox_read_file':
        op = 'read'
        allowed = {'path', 'limit', 'offset'}
        if (type(args.get('offset', 0)) is not int or args.get('offset', 0) < 0 or
                type(args.get('limit', 2048)) is not int or not 1 <= args.get('limit', 2048) <= 4096):
            raise ValueError('sandbox-file-invalid-range')
    elif name == 'sandbox_str_replace':
        allowed = {'path', 'old_str', 'new_str', 'expected_sha256'}
        op = 'replace'
        if not isinstance(args.get('old_str'), str) or not args['old_str'] or not isinstance(args.get('new_str'), str):
            raise ValueError('sandbox-file-invalid-replacement')
    else:
        allowed = {'path', 'content', 'append', 'expected_sha256', 'expected_size'}
        if type(args.get('append', False)) is not bool or not isinstance(args.get('content'), str):
            raise ValueError('sandbox-file-invalid-write')
        op = 'append' if args.get('append') else 'write'
    if set(args) - allowed:
        raise ValueError('sandbox-file-invalid-fields')
    if 'expected_size' in args and (type(args['expected_size']) is not int or args['expected_size'] < 0):
        raise ValueError('sandbox-file-invalid-size')
    if 'expected_sha256' in args or op == 'replace' or (op == 'append' and 'expected_size' not in args):
        digest = args.get('expected_sha256')
        if not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest):
            raise ValueError('sandbox-file-invalid-version')
    path = normalize_sandbox_workspace_path(args.get('path'))
    if path != args['path'] or (op != 'read' and not path.startswith(('/mnt/user-data/outputs/', '/mnt/user-data/workspace/'))):
        raise ValueError('sandbox-workspace-path-outside-roots')
    raw = json.dumps(args, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()
    if len(raw) > 16 * 1024:
        raise ValueError('sandbox-file-slice-too-large')
    return dict(args, operation=op)


def file_command(req):
    script = Path(__file__).with_name('sandbox_file_worker.py').read_text()
    data = base64.b64encode(json.dumps(req, ensure_ascii=False, separators=(',', ':')).encode()).decode()
    cmd = shlex.join(['python3', '-B', '-I', '-c', script, data])
    if len(cmd.encode()) > MAX_EXEC_COMMAND_BYTES:
        raise ValueError('sandbox-file-slice-too-large')
    return cmd


def execute_file_op(req, execute, *, ledger, session, call_id):
    command = file_command(req)

    def dispatch():
        result = execute(command=command, capability='coding', timeout_seconds=20)['exec']['result']
        if result.get('exit_code') != 0 or result.get('truncated'):
            raise ValueError('sandbox-file-outcome-unknown')
        doc = json.loads(result['stdout'])
        if not isinstance(doc, dict) or type(doc.get('ok')) is not bool:
            raise ValueError('sandbox-file-invalid-result')
        return doc

    if req['operation'] != 'append':
        return dispatch()
    if not call_id:
        raise ValueError('sandbox-file-missing-call-id')
    tenant_id, session_id = session
    key = dict(tenant_id=tenant_id, turn_id='append-' + hashlib.sha256(session_id.encode()).hexdigest()[:48],
               tool_call_id=call_id, execution_id=uuid.uuid4().hex)
    digest = hashlib.sha256(json.dumps(req, sort_keys=True).encode()).hexdigest()
    # The same session-scoped claim is shared by all replicas and erased with the session.
    claim = ledger.claim_tool_call_execution(**key, tool_name='sandbox_write_file', args_digest=digest,
                                             session_id=session_id)
    if not claim['claimed']:
        if claim['status'] == 'conflict':
            raise ValueError('sandbox-file-call-id-conflict')
        if claim['status'] != 'completed' or not claim['result_json']:
            raise ValueError('sandbox-file-outcome-unknown')
        return json.loads(claim['result_json'])
    outcome = dispatch()
    ledger.complete_tool_call_execution(**key, status='completed', result_json=json.dumps(outcome))
    return outcome
