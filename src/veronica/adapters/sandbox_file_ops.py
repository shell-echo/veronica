"""Bounded sandbox file commands and server-side append replay protection."""
import base64
import hashlib
import json
from pathlib import Path
import re
import shlex
import uuid

from .sandbox_boundary import MAX_EXEC_COMMAND_BYTES, normalize_sandbox_workspace_path

_FILE_VERSION_RE = re.compile(r'^fv_[a-f0-9]{12,32}\Z')


def make_file_version(sha256_hex: str) -> str:
    """Derive a compact optimistic-concurrency handle bound server-side to the full SHA256."""
    if isinstance(sha256_hex, str) and re.fullmatch('[a-f0-9]{64}', sha256_hex):
        return 'fv_' + sha256_hex[:12]
    return ''


def prepare_request(name, args):
    if name == 'sandbox_glob':
        allowed = {'pattern', 'path', 'max_results'}
        if set(args) - allowed:
            raise ValueError('sandbox-file-invalid-fields')
        pat = args.get('pattern')
        if not isinstance(pat, str) or not pat.strip() or len(pat) > 256:
            raise ValueError('sandbox-file-invalid-pattern')
        raw_path = args.get('path') or '/mnt/user-data/workspace'
        path = normalize_sandbox_workspace_path(raw_path)
        if path != raw_path.rstrip('/'):
            raise ValueError('sandbox-workspace-path-outside-roots')
        max_res = args.get('max_results', 100)
        if type(max_res) is not int or not 1 <= max_res <= 200:
            raise ValueError('sandbox-file-invalid-range')
        return dict(operation='glob', pattern=pat.strip(), path=path, max_results=max_res)

    if name == 'sandbox_grep':
        allowed = {'query', 'path', 'glob', 'regex', 'case_sensitive', 'max_matches'}
        if set(args) - allowed:
            raise ValueError('sandbox-file-invalid-fields')
        query = args.get('query')
        if not isinstance(query, str) or not query or len(query) > 256:
            raise ValueError('sandbox-file-invalid-pattern')
        raw_path = args.get('path') or '/mnt/user-data/workspace'
        path = normalize_sandbox_workspace_path(raw_path)
        if path != raw_path.rstrip('/'):
            raise ValueError('sandbox-workspace-path-outside-roots')
        file_glob = args.get('glob', '')
        if file_glob is None:
            file_glob = ''
        if not isinstance(file_glob, str) or len(file_glob) > 256:
            raise ValueError('sandbox-file-invalid-pattern')
        use_regex = args.get('regex', False)
        case_sensitive = args.get('case_sensitive', True)
        max_matches = args.get('max_matches', 50)
        if type(use_regex) is not bool or type(case_sensitive) is not bool:
            raise ValueError('sandbox-file-invalid-fields')
        if type(max_matches) is not int or not 1 <= max_matches <= 100:
            raise ValueError('sandbox-file-invalid-range')
        return dict(
            operation='grep',
            query=query,
            path=path,
            glob=file_glob.strip(),
            regex=use_regex,
            case_sensitive=case_sensitive,
            max_matches=max_matches,
        )

    if name == 'sandbox_read_file':
        op = 'read'
        allowed = {'path', 'limit', 'offset', 'start_line', 'end_line'}
        has_lines = 'start_line' in args or 'end_line' in args
        has_bytes = 'offset' in args or 'limit' in args
        if has_lines and has_bytes:
            raise ValueError('sandbox-file-invalid-range')
        if has_lines:
            start_ln = args.get('start_line', 1)
            end_ln = args.get('end_line', start_ln + 499 if type(start_ln) is int else 500)
            if (
                type(start_ln) is not int
                or type(end_ln) is not int
                or start_ln < 1
                or end_ln < start_ln
                or (end_ln - start_ln + 1) > 800
            ):
                raise ValueError('sandbox-file-invalid-range')
        else:
            if (
                type(args.get('offset', 0)) is not int
                or args.get('offset', 0) < 0
                or type(args.get('limit', 2048)) is not int
                or not 1 <= args.get('limit', 2048) <= 4096
            ):
                raise ValueError('sandbox-file-invalid-range')
    elif name == 'sandbox_str_replace':
        allowed = {'path', 'old_str', 'new_str', 'edits', 'expected_sha256'}
        op = 'replace'
        has_single = 'old_str' in args or 'new_str' in args
        has_batch = 'edits' in args
        if has_single == has_batch:
            raise ValueError('sandbox-file-invalid-replacement')
        if has_batch:
            edits = args.get('edits')
            if not isinstance(edits, list) or not (1 <= len(edits) <= 20):
                raise ValueError('sandbox-file-invalid-replacement')
            for item in edits:
                if (
                    not isinstance(item, dict)
                    or set(item) != {'old_str', 'new_str'}
                    or not isinstance(item.get('old_str'), str)
                    or not item['old_str']
                    or not isinstance(item.get('new_str'), str)
                ):
                    raise ValueError('sandbox-file-invalid-replacement')
        else:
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
    worker_name = 'sandbox_search_worker.py' if req.get('operation') in ('glob', 'grep') else 'sandbox_file_worker.py'
    script = Path(__file__).with_name(worker_name).read_text()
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
