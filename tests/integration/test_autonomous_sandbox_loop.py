"""Integration tests for M1 (Sandbox-as-Governed-Tools), M2 (Planner Todo SSE & Context Compaction),
and M3 (Sandbox File Workspace APIs).
"""

from __future__ import annotations

import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from typing import Any, Dict, Iterator, List

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmStreamEvent,
    LlmToolCall,
    LlmToolDefinition,
    _build_normalized_response,
    LlmUsageRecord,
)
from veronica.adapters.sandbox_boundary import SandboxBoundaryError, ShellEchoSandboxAdapter
from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
from veronica.governed_agent_runner import GovernedAgentLlmRunner, compact_agent_history
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime


class _ScriptedAutonomousLlm:
    """Deterministic streaming LLM stub that invokes update_plan -> sandbox_write_file -> sandbox_python -> final reply."""

    def __init__(self) -> None:
        self.calls: List[LlmCompletionRequest] = []

    def provider_name(self) -> str:
        return 'scripted-autonomous-llm'

    def complete(self, request: LlmCompletionRequest) -> LlmCompletionResponse:
        self.calls.append(request)
        step = len(self.calls)
        if step == 1:
            return LlmCompletionResponse(
                model=request.model,
                content='',
                finish_reason='tool_calls',
                usage=LlmUsageRecord(provider_id='scripted-autonomous-llm', model=request.model, prompt_tokens=20, completion_tokens=15, total_tokens=35),
                provider_id='scripted-autonomous-llm',
                response_digest=f'sha256:{step:064x}',
                tool_calls=(
                    LlmToolCall(
                        call_id='tc-plan-1',
                        name='update_plan',
                        arguments_json=json.dumps({
                            'goal': 'Create greeting script and verify in sandbox',
                            'steps': [
                                {'id': 's1', 'title': 'Write script to workspace', 'status': 'in_progress'},
                                {'id': 's2', 'title': 'Run Python verification', 'status': 'pending'},
                            ],
                        }),
                    ),
                ),
            )
        if step == 2:
            return LlmCompletionResponse(
                model=request.model,
                content='',
                finish_reason='tool_calls',
                usage=LlmUsageRecord(provider_id='scripted-autonomous-llm', model=request.model, prompt_tokens=30, completion_tokens=20, total_tokens=50),
                provider_id='scripted-autonomous-llm',
                response_digest=f'sha256:{step:064x}',
                tool_calls=(
                    LlmToolCall(
                        call_id='tc-write-1',
                        name='sandbox_write_file',
                        arguments_json=json.dumps({
                            'path': '/mnt/user-data/workspace/hello.py',
                            'content': 'print("hello from veronica sandbox")\n',
                        }),
                    ),
                ),
            )
        if step == 3:
            return LlmCompletionResponse(
                model=request.model,
                content='',
                finish_reason='tool_calls',
                usage=LlmUsageRecord(provider_id='scripted-autonomous-llm', model=request.model, prompt_tokens=35, completion_tokens=20, total_tokens=55),
                provider_id='scripted-autonomous-llm',
                response_digest=f'sha256:{step:064x}',
                tool_calls=(
                    LlmToolCall(
                        call_id='tc-py-1',
                        name='sandbox_python',
                        arguments_json=json.dumps({'code': 'print(21 * 2)'}),
                    ),
                    LlmToolCall(
                        call_id='tc-plan-2',
                        name='update_plan',
                        arguments_json=json.dumps({
                            'goal': 'Create greeting script and verify in sandbox',
                            'steps': [
                                {'id': 's1', 'title': 'Write script to workspace', 'status': 'done'},
                                {'id': 's2', 'title': 'Run Python verification', 'status': 'done'},
                            ],
                        }),
                    ),
                ),
            )
        return LlmCompletionResponse(
            model=request.model,
            content='All steps completed! Created `/mnt/user-data/workspace/hello.py` and verified `42`.',
            finish_reason='stop',
            usage=LlmUsageRecord(provider_id='scripted-autonomous-llm', model=request.model, prompt_tokens=40, completion_tokens=25, total_tokens=65),
            provider_id='scripted-autonomous-llm',
            response_digest=f'sha256:{step:064x}',
        )

    def stream_complete(self, request: LlmCompletionRequest) -> Iterator[LlmStreamEvent]:
        resp = self.complete(request)
        if resp.tool_calls:
            for idx, tc in enumerate(resp.tool_calls):
                yield LlmStreamEvent(
                    event_type='tool_call_delta',
                    tool_call_index=idx,
                    tool_call_id=tc.call_id,
                    tool_call_name=tc.name,
                    tool_call_arguments_delta=tc.arguments_json,
                )
            yield LlmStreamEvent(event_type='done', finish_reason='tool_calls', usage=resp.usage)
        else:
            yield LlmStreamEvent(event_type='text_delta', text_delta=resp.content)
            yield LlmStreamEvent(event_type='done', finish_reason='stop', usage=resp.usage)


class _MockAutonomousSandboxServer:
    """In-memory mock supporting /composable/workspaces, /exec (file ops), and /code/contexts."""

    def __init__(self) -> None:
        self.workspaces: Dict[str, Dict[str, Any]] = {}
        self.files: Dict[str, Dict[str, bytes]] = {}
        self.contexts: Dict[str, List[Dict[str, Any]]] = {}
        self._tx_uploads: Dict[tuple[str, str, str], Dict[str, Any]] = {}
        self._lock = threading.Lock()
        parent = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                return

            def _send(self, code: int, payload: Any) -> None:
                raw = json.dumps(payload).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _read_json(self) -> Dict[str, Any]:
                length = int(self.headers.get('Content-Length', '0') or '0')
                return json.loads(self.rfile.read(length).decode('utf-8')) if length > 0 else {}

            def do_GET(self) -> None:
                parts = [p for p in self.path.split('?', 1)[0].split('/') if p]
                if parts == ['composable', 'capabilities']:
                    self._send(200, {'success': True, 'data': [{'id': 'coding', 'web_accessible': False}]})
                    return
                if len(parts) == 5 and parts[:2] == ['composable', 'workspaces'] and parts[3:] == ['code', 'contexts']:
                    ws_id = parts[2]
                    with parent._lock:
                        if ws_id not in parent.workspaces:
                            self._send(404, {'success': False, 'message': 'workspace not found'})
                            return
                        ctxs = list(parent.contexts.get(ws_id, []))
                    self._send(200, {'success': True, 'data': ctxs})
                    return
                self._send(404, {'success': False, 'message': 'not found'})

            def do_POST(self) -> None:
                parts = [p for p in self.path.split('?', 1)[0].split('/') if p]
                body = self._read_json()
                if parts == ['composable', 'workspaces']:
                    ws_id = str(body.get('id', ''))
                    with parent._lock:
                        ws = {'id': ws_id, 'generation': 1, 'state': 'ready', 'slots': []}
                        parent.workspaces[ws_id] = ws
                        parent.files.setdefault(ws_id, {})
                    self._send(201, {'success': True, 'data': ws})
                    return
                if len(parts) == 5 and parts[:2] == ['composable', 'workspaces'] and parts[3:] == ['code', 'contexts']:
                    ws_id = parts[2]
                    with parent._lock:
                        if ws_id not in parent.workspaces:
                            self._send(404, {'success': False, 'message': 'workspace not found'})
                            return
                        ctx = {'context_id': 'ctx-py-1', 'language': 'python', 'workspace_id': ws_id}
                        parent.contexts.setdefault(ws_id, []).append(ctx)
                    self._send(200, {'success': True, 'data': ctx})
                    return
                if len(parts) == 7 and parts[:2] == ['composable', 'workspaces'] and parts[3:5] == ['code', 'contexts'] and parts[6] == 'execute':
                    ws_id = parts[2]
                    code = str(body.get('code', ''))
                    self._send(
                        200,
                        {
                            'success': True,
                            'data': {
                                'context_id': parts[5],
                                'workspace_id': ws_id,
                                'stdout': '42\n' if '21 * 2' in code else f'py:{code}\n',
                                'stderr': '',
                                'result': '42',
                                'error': None,
                                'timed_out': False,
                                'truncated': False,
                            },
                        },
                    )
                    return
                if len(parts) == 4 and parts[:2] == ['composable', 'workspaces'] and parts[3] == 'exec':
                    ws_id = parts[2]
                    cmd = str(body.get('command', ''))
                    with parent._lock:
                        if ws_id not in parent.workspaces:
                            self._send(404, {'success': False, 'message': 'workspace not found'})
                            return
                        ws_files = parent.files.setdefault(ws_id, {})
                        # Handle our sandbox_boundary python3 file-op commands cleanly in memory
                        import shlex

                        tokens = shlex.split(cmd)
                        exit_code = 0
                        if tokens[:4] == ['python3', '-B', '-I', '-c'] and 'def operate(' in tokens[4]:
                            request = json.loads(base64.b64decode(tokens[5]))
                            assert request['operation'] == 'write'
                            ws_files[request['path']] = request['content'].encode()
                            stdout = json.dumps(dict(ok=True, path=request['path'], bytes_written=len(ws_files[request['path']])))
                        elif (
                            len(tokens) >= 7
                            and tokens[:2] == ['python3', '-c']
                            and 'if op == "BEGIN":' in tokens[2]
                            and 'os.replace(tmp_n, base_n' in tokens[2]
                        ):
                            tx_op, target_p, tmp_n, uid = tokens[3], tokens[4], tokens[5], tokens[6]
                            parent_dir = target_p.rsplit('/', 1)[0]
                            tx_key = (ws_id, parent_dir, tmp_n)
                            stdout = ''
                            if tx_op == 'BEGIN':
                                if tx_key in parent._tx_uploads:
                                    exit_code = 1
                                else:
                                    parent._tx_uploads[tx_key] = {'uid': uid, 'path': target_p, 'buf': bytearray()}
                                    stdout = json.dumps({'ok': True, 'offset': 0, 'ino': 1})
                            elif tx_op == 'WRITE' and len(tokens) >= 10:
                                exp_off, c_sha, b64_data = int(tokens[7]), tokens[8], tokens[9]
                                tx = parent._tx_uploads.get(tx_key)
                                try:
                                    raw_chunk = base64.b64decode(b64_data.encode('ascii'), validate=True)
                                except (ValueError, UnicodeEncodeError):
                                    raw_chunk = None
                                if tx is None or tx['uid'] != uid:
                                    exit_code = 21
                                elif raw_chunk is None or hashlib.sha256(raw_chunk).hexdigest() != c_sha:
                                    exit_code = 22
                                elif len(tx['buf']) == exp_off + len(raw_chunk):
                                    if hashlib.sha256(bytes(tx['buf'][exp_off : exp_off + len(raw_chunk)])).hexdigest() != c_sha:
                                        exit_code = 23
                                    else:
                                        stdout = json.dumps({'ok': True, 'offset': exp_off + len(raw_chunk)})
                                elif len(tx['buf']) == exp_off:
                                    tx['buf'].extend(raw_chunk)
                                    stdout = json.dumps({'ok': True, 'offset': exp_off + len(raw_chunk)})
                                else:
                                    exit_code = 23
                            elif tx_op == 'COMMIT' and len(tokens) >= 11:
                                exp_len, exp_sha, exp_vt, c_only = int(tokens[7]), tokens[8], tokens[9], tokens[10]
                                tx = parent._tx_uploads.get(tx_key)
                                if tx is None or tx['uid'] != uid:
                                    exit_code = 21
                                else:
                                    raw_buf = bytes(tx['buf'])
                                    got_len = len(raw_buf)
                                    got_sha = hashlib.sha256(raw_buf).hexdigest()
                                    parent._tx_uploads.pop(tx_key, None)
                                    if got_len != exp_len or got_sha != exp_sha:
                                        exit_code = 19
                                    elif c_only == '1':
                                        if target_p in ws_files:
                                            exit_code = 17
                                    elif exp_vt:
                                        cur_raw = ws_files.get(target_p)
                                        if cur_raw is None:
                                            exit_code = 18
                                        else:
                                            cur_vt = f'sbx:{hashlib.sha256(cur_raw).hexdigest()[:32]}:{len(cur_raw)}'
                                            if cur_vt != exp_vt:
                                                exit_code = 18
                                    if exit_code == 0:
                                        ws_files[target_p] = raw_buf
                                        stdout = json.dumps({'ok': True, 'size': got_len, 'sha256': got_sha})
                            elif tx_op == 'ABORT':
                                tx = parent._tx_uploads.get(tx_key)
                                if tx is not None and tx['uid'] == uid:
                                    parent._tx_uploads.pop(tx_key, None)
                                stdout = json.dumps({'ok': True})
                            else:
                                exit_code = 2
                        elif len(tokens) >= 8 and 'os.replace(tmp_name, base_name' in tokens[2]:
                            target_p, _tmp_p, mode, b64_data, _commit = tokens[3], tokens[4], tokens[5], tokens[6], tokens[7]
                            raw_chunk = base64.b64decode(b64_data.encode('ascii'))
                            ws_files[target_p] = raw_chunk if mode == 'wb' else ws_files.get(target_p, b'') + raw_chunk
                            stdout = ''
                        elif len(tokens) >= 6 and 'content_base64' in tokens[2]:
                            target_p = tokens[3]
                            off = int(tokens[4])
                            lim = int(tokens[5])
                            exists = target_p in ws_files
                            raw_b = ws_files.get(target_p, b'')
                            chunk = raw_b[off : off + lim]
                            stdout = json.dumps({
                                'path': target_p,
                                'exists': exists,
                                'size': len(raw_b),
                                'more': (off + lim) < len(raw_b),
                                'content_base64': base64.b64encode(chunk).decode('ascii'),
                            })
                        elif len(tokens) >= 4 and 'os.listdir' in tokens[2]:
                            dir_p = tokens[3].rstrip('/')
                            entries = []
                            for fp, raw_b in sorted(ws_files.items()):
                                if fp.startswith(dir_p + '/'):
                                    rel = fp[len(dir_p) + 1 :]
                                    if '/' not in rel:
                                        entries.append({'name': rel, 'path': fp, 'is_dir': False, 'size': len(raw_b)})
                            stdout = json.dumps({'path': dir_p, 'exists': True, 'is_dir': True, 'entries': entries})
                        else:
                            stdout = f'exec:{cmd}\n'
                    self._send(
                        200,
                        {
                            'success': True,
                            'data': {
                                'workspace_id': ws_id,
                                'workspace_generation': 1,
                                'capability': 'coding',
                                'result': {'stdout': stdout, 'stderr': '', 'exit_code': exit_code},
                            },
                        },
                    )
                    return
                self._send(404, {'success': False, 'message': 'not found'})

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.port = self.server.server_address[1]
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f'http://127.0.0.1:{self.port}'

    def start(self) -> None:
        self._thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class AutonomousSandboxLoopTest(unittest.TestCase):
    def test_verification_skips_queued_calls_and_persists_final_reply(self) -> None:
        class Provider:
            provider_name = 'verification-test'

            def __init__(self):
                self.calls = []

            def complete(self, request):
                self.calls.append(request)
                calls = tuple(LlmToolCall(call_id=key, name='sandbox_exec', arguments_json='{}')
                              for key in ('first', 'queued')) if len(self.calls) == 1 else ()
                return _build_normalized_response(
                    content='' if calls else 'Source requires verification.',
                    finish_reason='tool_calls' if calls else 'stop', tool_calls=calls,
                    model=request.model, provider_id=self.provider_name,
                    prompt_tokens=40, completion_tokens=10, total_tokens=50)

            def stream_complete(self, request):
                yield LlmStreamEvent(event_type='done', response=self.complete(request))

        for streaming in (False, True):
            with self.subTest(streaming=streaming), tempfile.TemporaryDirectory() as tmp:
                provider = Provider()
                runner = GovernedAgentLlmRunner(Path(tmp), tenant_id='acme', provider=provider)
                self.addCleanup(runner.close)
                runner.issue_grant(grant_id='grant', principal_id='alice', allowed_models=['model'],
                                   budget_token_limit=5000, max_tokens_per_call=256)
                session = dict(caller_tenant_id='acme', caller_principal_id='alice', session_id='session')
                runner.create_session(**session, grant_id='grant')
                dispatched = []

                def execute(name, args):
                    dispatched.append(name)
                    return {'ok': False, 'error': 'SOURCE_VERIFICATION_REQUIRED'}

                kwargs = dict(**session, work_order_id='order', model='model', user_message='Check source',
                              tools=(LlmToolDefinition(name='sandbox_exec', description='Run command'),),
                              tool_executor=execute)
                if streaming:
                    events = list(runner.stream_session_turn(**kwargs))
                    self.assertEqual(events[-1].event_type, 'agent_end', events[-1].payload)
                else:
                    runner.execute_session_turn(**kwargs)
                self.assertEqual(dispatched, ['sandbox_exec'])
                self.assertEqual(len(provider.calls), 2)
                self.assertFalse(provider.calls[-1].tools)
                messages = runner.get_session(**session)['messages']
                self.assertEqual([m['tool_call_id'] for m in messages if m['role'] == 'tool'], ['first', 'queued'])
                self.assertEqual(messages[-1]['content'], 'Source requires verification.')

    def test_context_compaction_preserves_system_anchor_and_tool_pairs(self) -> None:
        msgs: List[LlmMessage] = [
            LlmMessage(role='system', content='You are Veronica.'),
            LlmMessage(role='user', content='Build a report.'),
        ]
        for i in range(18):
            msgs.append(
                LlmMessage(
                    role='assistant',
                    content='',
                    tool_calls=(LlmToolCall(call_id=f'c{i}', name='sandbox_exec', arguments_json='{}'),),
                )
            )
            msgs.append(LlmMessage(role='tool', content=f'ok-{i}', tool_call_id=f'c{i}'))

        compacted, removed = compact_agent_history(msgs, max_messages=20, keep_recent=8)
        self.assertGreater(removed, 0)
        self.assertEqual(compacted[0].role, 'system')
        self.assertEqual(compacted[1].role, 'user')
        self.assertEqual(compacted[2].role, 'user')
        self.assertIn('Compacted Context Summary', compacted[2].content)
        # First message after summary must never be an orphaned tool message
        self.assertNotEqual(compacted[3].role, 'tool')

    def test_end_to_end_autonomous_sandbox_planner_and_files_over_sig_v2(self) -> None:
        mock_sb = _MockAutonomousSandboxServer()
        mock_sb.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                secret = 'veronica-autonomous-test-secret-0123456789'
                llm = _ScriptedAutonomousLlm()
                sb = ShellEchoSandboxAdapter(mock_sb.base_url)
                runtime = MultiTenantPlatformRuntime(Path(tmp), llm_provider=llm, sandbox_provider=sb)
                try:
                    verifier = HmacSignatureAdapter(
                        InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore())
                    )
                    asgi = MultiTenantAsgiAdapter(runtime, signature_verifier=verifier)

                    def call_v2(method: str, path: str, body: dict | None = None):
                        raw = json.dumps(body, separators=(',', ':')).encode('utf-8') if body is not None else b''
                        caller = {'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': 'alice'}
                        if raw:
                            caller['Content-Type'] = 'application/json; charset=utf-8'
                        sig = sign_interservice_headers(secret, method, path, raw, extra_headers=caller, sig_version=2)
                        req = HttpAdapterRequest(
                            method=method,
                            path=path,
                            headers=tuple((k.lower(), v) for k, v in {**caller, **sig}.items()),
                            body=raw,
                        )
                        return asgi.handle_request(req)

                    # Setup grant & session
                    r = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/grants',
                        {'grant_id': 'g-auto', 'principal_id': 'alice', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 20000},
                    )
                    self.assertEqual(r.status_code, 200)
                    r = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions',
                        {'session_id': 'sess-auto', 'grant_id': 'g-auto'},
                    )
                    self.assertEqual(r.status_code, 200)

                    # Run streaming autonomous turn with sandbox tools + planner + max_steps=12!
                    stream_resp = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-auto/turns/stream',
                        {
                            'model': 'gpt-4o-mini',
                            'message': 'Write hello.py and verify 21*2 in sandbox',
                            'work_order_id': 'wo-auto',
                            'enable_sandbox_tools': True,
                            'enable_planner': True,
                            'max_steps': 12,
                            'max_tokens': 256,
                        },
                    )
                    self.assertEqual(stream_resp.status_code, 200)
                    sse_text = stream_resp.body.decode('utf-8')
                    self.assertIn('event: plan_update', sse_text)
                    self.assertIn('event: tool_result', sse_text)
                    self.assertIn('hello.py', sse_text)
                    self.assertIn('event: agent_end', sse_text)
                    self.assertEqual(len(llm.calls), 4)
                    events = [json.loads(line[6:]) for line in sse_text.splitlines() if line.startswith('data: {')]
                    self.assertIsNone(next(e['payload'] for e in events if e['type'] == 'agent_start')['origin_leaf'])
                    receipts = [e['payload']['turn_usage'] for e in events if e['type'] == 'turn_end']
                    self.assertEqual([r['total'] for r in receipts], [35, 85, 140, 205])
                    final = next(e['payload'] for e in events if e['type'] == 'agent_end')
                    self.assertEqual(final['turn_usage'], dict(calls=4, input=125, output=80, total=205))
                    context = call_v2('GET', '/v1/tenants/acme/agent/sessions/sess-auto/context')
                    self.assertGreaterEqual(json.loads(context.body)['records'][-1]['elapsed_ms'], 0)
                    self.assertEqual(json.loads(context.body)['records'][-1]['usage'], final['turn_usage'])

                    # Inspect persisted plan via GET /plan
                    plan_resp = call_v2('GET', '/v1/tenants/acme/agent/sessions/sess-auto/plan')
                    self.assertEqual(plan_resp.status_code, 200)
                    plan_doc = json.loads(plan_resp.body.decode('utf-8'))['plan']
                    self.assertEqual(plan_doc['goal'], 'Create greeting script and verify in sandbox')
                    self.assertEqual([s['status'] for s in plan_doc['steps']], ['done', 'done'])

                    # Inspect written file via GET /sandbox/files and /sandbox/files/content
                    list_resp = call_v2(
                        'GET',
                        '/v1/tenants/acme/agent/sessions/sess-auto/sandbox/files?path=/mnt/user-data/workspace',
                    )
                    self.assertEqual(list_resp.status_code, 200)
                    entries = json.loads(list_resp.body.decode('utf-8'))['listing']['entries']
                    self.assertTrue(any(e['name'] == 'hello.py' for e in entries))

                    read_resp = call_v2(
                        'GET',
                        '/v1/tenants/acme/agent/sessions/sess-auto/sandbox/files/content?path=/mnt/user-data/workspace/hello.py',
                    )
                    self.assertEqual(read_resp.status_code, 200)
                    file_doc = json.loads(read_resp.body.decode('utf-8'))['file']
                    self.assertIn('hello from veronica sandbox', file_doc['content'])

                    # Upload user file into /mnt/user-data/uploads via POST /sandbox/files
                    up_resp = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-auto/sandbox/files',
                        {'path': '/mnt/user-data/uploads/brief.txt', 'content': 'Q4 Launch Brief'},
                    )
                    self.assertEqual(up_resp.status_code, 200)
                    up_read_resp = call_v2(
                        'GET',
                        '/v1/tenants/acme/agent/sessions/sess-auto/sandbox/files/content?path=/mnt/user-data/uploads/brief.txt',
                    )
                    self.assertEqual(up_read_resp.status_code, 200)
                    self.assertEqual(
                        json.loads(up_read_resp.body.decode('utf-8'))['file']['content'],
                        'Q4 Launch Brief',
                    )

                    # Path traversal outside /mnt/user-data/* must fail closed (HTTP 400)!
                    bad_resp = call_v2(
                        'GET',
                        '/v1/tenants/acme/agent/sessions/sess-auto/sandbox/files/content?path=/etc/passwd',
                    )
                    self.assertEqual(bad_resp.status_code, 400)

                    # Sandbox exec cwd outside /mnt/user-data/* must fail closed (HTTP 400)!
                    bad_cwd = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-auto/sandbox/exec',
                        {'command': 'pwd', 'cwd': '/etc'},
                    )
                    self.assertEqual(bad_cwd.status_code, 400)

                    # Invalid max_steps type must return 400 (never 500)!
                    bad_steps = call_v2(
                        'POST',
                        '/v1/tenants/acme/agent/sessions/sess-auto/turns',
                        {'model': 'gpt-4o-mini', 'message': 'hi', 'work_order_id': 'wo-bad', 'max_steps': '12'},
                    )
                    self.assertEqual(bad_steps.status_code, 400)

                    # Sync /turns with enable_sandbox_tools=True must require Sig v2 (reject Sig v1 with 401)!
                    raw_v1 = json.dumps({
                        'model': 'gpt-4o-mini',
                        'message': 'hi',
                        'work_order_id': 'wo-v1',
                        'enable_sandbox_tools': True,
                    }, separators=(',', ':')).encode('utf-8')
                    caller_v1 = {
                        'X-Veronica-Tenant-Id': 'acme',
                        'X-Veronica-Principal-Id': 'alice',
                        'Content-Type': 'application/json; charset=utf-8',
                    }
                    sig_v1 = sign_interservice_headers(
                        secret, 'POST', '/v1/tenants/acme/agent/sessions/sess-auto/turns', raw_v1, sig_version=1
                    )
                    resp_v1 = asgi.handle_request(
                        HttpAdapterRequest(
                            method='POST',
                            path='/v1/tenants/acme/agent/sessions/sess-auto/turns',
                            headers=tuple((k.lower(), v) for k, v in {**caller_v1, **sig_v1}.items()),
                            body=raw_v1,
                        )
                    )
                    self.assertEqual(resp_v1.status_code, 401)
                finally:
                    runtime.close()
        finally:
            mock_sb.close()

    def test_adaptive_replanning_revision_tracking_skipped_status_and_failure_hint(self) -> None:
        from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher

        stored_plans: List[Dict[str, Any]] = []

        def _store(p: Dict[str, Any]) -> Dict[str, Any]:
            stored_plans.append(dict(p))
            return dict(p)

        dispatcher = build_autonomous_tool_dispatcher(
            sandbox_ops={
                'exec': lambda **kw: {'exec': {'capability': 'coding', 'result': {'exit_code': 1, 'stdout': '', 'stderr': 'ModuleNotFoundError: pandas'}}},
                'python': lambda **kw: {'python': {'stdout': '', 'stderr': 'ImportError', 'error': 'ImportError'}},
                'list_files': lambda **kw: {'entries': []},
                'read_file': lambda **kw: {'file': {'content': '', 'size': 0}},
                'write_file': lambda **kw: {'file': {'path': kw['path'], 'size': len(kw['content_bytes'])}},
                'ensure_capability': lambda **kw: {'ensured': {'reused': False}},
            },
            on_plan_update=_store,
            fallback_executor=lambda name, args: {'ok': False, 'error': 'unknown'},
            enable_sandbox=True,
            enable_planner=True,
        )

        # 1. Initial plan starts at revision 1
        r1 = dispatcher('update_plan', {
            'goal': 'Analyze CSV data',
            'steps': [
                {'id': 's1', 'title': 'Run pandas script', 'status': 'in_progress'},
                {'id': 's2', 'title': 'Export summary', 'status': 'pending'},
            ],
        })
        self.assertTrue(r1['ok'])
        self.assertEqual(r1['plan']['revision'], 1)

        # 2. Failed sandbox tool attaches adaptive replan_hint automatically
        fail_res = dispatcher('sandbox_exec', {'command': 'python3 -c "import pandas"'})
        self.assertFalse(fail_res['ok'])
        self.assertIn('replan_hint', fail_res)
        self.assertIn('update_plan', fail_res['replan_hint'])

        # 3. Agent pivots: marks obsolete step skipped, adds fallback step, records revision_reason
        r2 = dispatcher('update_plan', {
            'goal': 'Analyze CSV data',
            'revision_reason': 'pandas missing in sandbox; switched to stdlib csv/statistics',
            'steps': [
                {'id': 's1', 'title': 'Run pandas script', 'status': 'cancelled'},
                {'id': 's1b', 'title': 'Run stdlib csv/statistics fallback', 'status': 'done'},
                {'id': 's2', 'title': 'Export summary', 'status': 'done'},
            ],
        })
        self.assertTrue(r2['ok'])
        self.assertEqual(r2['plan']['revision'], 2)
        self.assertEqual(r2['plan']['steps'][0]['status'], 'skipped')
        self.assertIn('stdlib', r2['plan']['revision_reason'])
        self.assertEqual(len(r2['plan']['revisions']), 1)

    def test_runtime_date_context_and_minimal_coding_with_dynamic_office(self) -> None:
        from veronica.adapters.sandbox_boundary import UnconfiguredSandboxAdapter

        class _CapSandbox(UnconfiguredSandboxAdapter):
            def __init__(self, caps):
                self._caps = caps
                self.created_caps = []
                self.python_caps = []
            def provider_name(self): return 'stub'
            def is_configured(self): return True
            def list_capabilities(self): return list(self._caps)
            def create_workspace(self, ws_id, caps, **kw):
                self.created_caps.append(list(caps))
                return {'id': ws_id, 'slots': []}
            def inspect_workspace(self, ws_id): return {'id': ws_id, 'slots': []}
            def exec_in_workspace(self, ws_id, cmd, **kw):
                return {'workspace_id': ws_id, 'capability': kw.get('capability') or 'coding', 'result': {'exit_code': 0, 'stdout': 'ok', 'stderr': ''}}
            def execute_workspace_python(self, ws_id, code, **kw):
                self.python_caps.append(kw.get('capability'))
                return {'stdout': 'ok', 'stderr': '', 'result': 'ok', 'error': None, 'timed_out': False}

        class _CaptureLlm:
            def __init__(self):
                self.last_req = None
            def provider_name(self): return 'capture-llm'
            def complete(self, req):
                self.last_req = req
                return _build_normalized_response(
                    content='ok', finish_reason='stop', model=req.model,
                    provider_id='capture-llm', prompt_tokens=10, completion_tokens=5, total_tokens=15,
                )

        with tempfile.TemporaryDirectory() as tmp:
            sb = _CapSandbox([
                {'id': 'coding', 'enabled': True},
                {'id': 'office', 'enabled': True},
                {'id': 'full', 'enabled': True},
            ])
            llm = _CaptureLlm()
            rt = MultiTenantPlatformRuntime(Path(tmp), llm_provider=llm, sandbox_provider=sb)
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-tz', 'principal_id': 'alice',
                'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 10000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {
                'session_id': 'sess-tz', 'grant_id': 'g-tz', 'system_prompt': 'Base prompt.',
            })
            # Minimal startup: workspace always starts with lightweight `coding` only.
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 'sess-tz', {})
            self.assertEqual(sb.created_caps, [['coding']])
            self.assertEqual(rt._preferred_exec_capability('acme', 'sess-tz'), 'coding')
            self.assertEqual(rt._preferred_office_capability('acme', 'sess-tz'), 'office')

            # Dynamic capability targeting via sandbox_python(capability='office').
            rt.exec_session_sandbox_python('acme', 'alice', 'acme', 'sess-tz', code='print(1)', capability='office')
            self.assertEqual(sb.python_caps, ['office'])

            rt.execute_agent_session_turn('acme', 'alice', 'acme', 'sess-tz', {
                'work_order_id': 'wo-tz', 'model': 'gpt-4o-mini',
                'message': 'What date is today?', 'client_timezone': 'Asia/Shanghai',
                'enable_sandbox_tools': True,
            })
            self.assertIsNotNone(llm.last_req)
            sys_msg = llm.last_req.messages[0]
            self.assertEqual(sys_msg.role, 'system')
            self.assertIn('Base prompt.', sys_msg.content)
            self.assertIn('Runtime Clock Context', sys_msg.content)
            self.assertIn('Asia/Shanghai', sys_msg.content)
            self.assertIn('office', sys_msg.content)
            self.assertIn('pdftoppm', sys_msg.content)

    def test_mock_sandbox_transactional_chunked_write_semantics(self) -> None:
        """Verify transactional BEGIN/WRITE/COMMIT create_only and CAS semantics against mock server."""
        sandbox_srv = _MockAutonomousSandboxServer()
        sandbox_srv.start()
        self.addCleanup(sandbox_srv.close)
        adapter = ShellEchoSandboxAdapter(sandbox_srv.base_url)
        adapter.create_workspace('ws-tx', capabilities=['coding'])

        # create_only=True takes precedence over expected_version_token on new targets (matches sandbox_boundary.py).
        res = adapter.write_workspace_file_chunked(
            'ws-tx',
            '/mnt/user-data/uploads/tx.txt',
            b'v1-content',
            expected_version_token='sbx:ignored:0',
            create_only=True,
        )
        self.assertEqual(res['bytes_written'], len(b'v1-content'))

        # create_only=True against an existing file fails closed with 409.
        with self.assertRaises(SandboxBoundaryError) as ctx_409:
            adapter.write_workspace_file_chunked(
                'ws-tx',
                '/mnt/user-data/uploads/tx.txt',
                b'v2-conflict',
                create_only=True,
            )
        self.assertEqual(ctx_409.exception.status_code, 409)
        self.assertEqual(ctx_409.exception.error_code, 'sandbox-target-already-exists')

        # Overwrite with stale CAS token fails closed with 412.
        with self.assertRaises(SandboxBoundaryError) as ctx_412:
            adapter.write_workspace_file_chunked(
                'ws-tx',
                '/mnt/user-data/uploads/tx.txt',
                b'v2-stale',
                expected_version_token='sbx:00000000000000000000000000000000:0',
            )
        self.assertEqual(ctx_412.exception.status_code, 412)
        self.assertEqual(ctx_412.exception.error_code, 'sandbox-cas-version-mismatch')

        # Overwrite with matching CAS token succeeds and updates file bytes.
        res2 = adapter.write_workspace_file_chunked(
            'ws-tx',
            '/mnt/user-data/uploads/tx.txt',
            b'v2-updated',
            expected_version_token=res['version_token'],
        )
        self.assertEqual(res2['bytes_written'], len(b'v2-updated'))
        self.assertEqual(sandbox_srv.files['ws-tx']['/mnt/user-data/uploads/tx.txt'], b'v2-updated')

    def test_office_capability_default_cap_isolation_entitlement_and_python_context_404_recovery(self) -> None:
        """Verify P0-1 default-cap non-poisoning, P0-2 Python context 404 recovery, P0-3 document_render gate, P1-1 .venv isolation."""
        from veronica.adapters.sandbox_boundary import UnconfiguredSandboxAdapter

        # 1. ShellEchoSandboxAdapter: office/browser never poison default cap, destroy cleans cache,
        #    and stale Python context 404 recreates context cleanly without surfacing workspace 404.
        adapter = ShellEchoSandboxAdapter('http://127.0.0.1:18081')
        adapter.set_workspace_default_capability('ws-1', 'coding')
        adapter.set_workspace_default_capability('ws-1', 'office')
        adapter.set_workspace_default_capability('ws-1', 'browser')
        self.assertEqual(adapter._default_exec_cap('ws-1'), 'coding')

        req_log = []
        def _fake_request(method: str, path: str, **kw):
            req_log.append((method, path, kw.get('body')))
            if method == 'GET' and path.endswith('/code/contexts'):
                return ([{'context_id': 'ctx-stale', 'language': 'python', 'capability': 'office'}], {})
            if method == 'POST' and '/code/contexts/ctx-stale/execute' in path:
                raise SandboxBoundaryError(404, 'sandbox-not-found', 'context expired')
            if method == 'POST' and path.endswith('/code/contexts'):
                return ({'context_id': 'ctx-fresh'}, {})
            if method == 'POST' and '/code/contexts/ctx-fresh/execute' in path:
                return ({'stdout': 'ok-fresh', 'stderr': '', 'result': 'ok', 'error': None, 'timed_out': False}, {})
            if method == 'DELETE' and '/composable/workspaces/' in path:
                return ({'deleted': True}, {})
            raise AssertionError(f'unexpected request: {method} {path}')

        adapter._request = _fake_request  # type: ignore[method-assign]
        py_res = adapter.execute_workspace_python('ws-1', 'print(1)', capability='office')
        self.assertEqual(py_res['stdout'], 'ok-fresh')
        self.assertEqual(adapter._default_exec_cap('ws-1'), 'coding')
        adapter.destroy_workspace('ws-1')
        self.assertNotIn('ws-1', adapter._workspace_default_caps)

        # 2. Runtime entitlement enforcement (`document_render`) + P1-1 cross-distro .venv isolation + neutral slots view
        class _InspectCapSandbox(UnconfiguredSandboxAdapter):
            def __init__(self):
                self.py_calls = []
                self.exec_calls = []
                self.default_cap_writes = []
            def provider_name(self): return 'stub'
            def is_configured(self): return True
            def list_capabilities(self):
                return [{'id': 'coding', 'enabled': True}, {'id': 'office', 'enabled': True}]
            def set_workspace_default_capability(self, ws_id, cap):
                self.default_cap_writes.append((ws_id, cap))
            def create_workspace(self, ws_id, caps, **kw):
                return {'id': ws_id, 'slots': [{'capability': c} for c in caps]}
            def inspect_workspace(self, ws_id):
                return {'id': ws_id, 'slots': [{'capability': 'coding'}, {'capability': 'office'}]}
            def ensure_capability(self, ws_id, cap, **kw):
                return {'capability': cap, 'reused': False}
            def exec_in_workspace(self, ws_id, cmd, **kw):
                self.exec_calls.append((kw.get('capability'), cmd))
                return {'workspace_id': ws_id, 'capability': kw.get('capability') or 'coding', 'result': {'exit_code': 0, 'stdout': 'ok', 'stderr': ''}}
            def execute_workspace_python(self, ws_id, code, **kw):
                self.py_calls.append((kw.get('capability'), code))
                return {'stdout': 'ok', 'stderr': '', 'result': 'ok', 'error': None, 'timed_out': False}

        from veronica.adapters.rbac_boundary import StaticPlatformAdminPolicy

        with tempfile.TemporaryDirectory() as tmp:
            sb = _InspectCapSandbox()
            rt = MultiTenantPlatformRuntime(
                Path(tmp),
                sandbox_provider=sb,
                platform_admin_policy=StaticPlatformAdminPolicy({'plat-admin': ['platform_admin']}),
                enforce_capability_entitlements=True,
            )
            self.addCleanup(rt.close)
            rt.platform_put_tenant_capability_entitlement('plat-admin', 'acme', {
                'expected_version': 0,
                'sandbox_enabled': True,
                'allowed_sandbox_profiles': ['workspace', 'exec', 'files', 'code_interpreter'],
                'allowed_module_ids': [],
                'allowed_skill_packages': [],
                'reason': 'no document_render test',
            })
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-ent', 'principal_id': 'alice',
                'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 10000, 'max_tokens_per_call': 256,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {
                'session_id': 'sess-ent', 'grant_id': 'g-ent',
            })
            # Without `document_render`, every office entry point MUST fail closed
            with self.assertRaises(PermissionError):
                rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 'sess-ent', 'office')
            with self.assertRaises(PermissionError):
                rt.exec_session_sandbox('acme', 'alice', 'acme', 'sess-ent', {'command': 'echo hi', 'capability': 'office'})
            with self.assertRaises(PermissionError):
                rt.exec_session_sandbox_python('acme', 'alice', 'acme', 'sess-ent', code='print(1)', capability='office')
            with self.assertRaises(PermissionError):
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 'sess-ent', {'capabilities': ['coding', 'office']})
            ctx_no_office = rt._build_turn_runtime_context(
                'acme', 'alice', 'acme', 'sess-ent', {}, sandbox_enabled=True, planner_enabled=False
            )
            self.assertNotIn('capability="office"', ctx_no_office)

            # Grant `document_render` -> office now succeeds, never poisons default cap, and skips Alpine `.venv` preamble
            rt.platform_put_tenant_capability_entitlement('plat-admin', 'acme', {
                'expected_version': 1,
                'sandbox_enabled': True,
                'allowed_sandbox_profiles': ['workspace', 'exec', 'files', 'code_interpreter', 'document_render'],
                'allowed_module_ids': [],
                'allowed_skill_packages': [],
                'reason': 'enable document_render',
            })
            rt.exec_session_sandbox_python('acme', 'alice', 'acme', 'sess-ent', code='print("office")', capability='office')
            rt.exec_session_sandbox_python('acme', 'alice', 'acme', 'sess-ent', code='print("coding")')
            self.assertEqual(sb.py_calls[0][0], 'office')
            self.assertNotIn('/mnt/user-data/.venv', sb.py_calls[0][1])
            self.assertIn('/mnt/user-data/.venv', sb.py_calls[1][1])
            self.assertTrue(all(cap == 'coding' for _, cap in sb.default_cap_writes))

            # Neutral view parses `slots` DTO and maps `office` -> `document_render`
            nv = rt._build_neutral_sandbox_view(
                'acme',
                'sess-ent',
                attached=True,
                workspace={
                    'slots': [
                        {'capability': 'coding', 'state': 'ready'},
                        {'capability': 'office', 'state': 'ready'},
                    ]
                },
            )
            self.assertIn('veronica.sandbox.document_render@1.0.0/document-render-v1', nv['enabled_profiles'])

            # End-to-end turn execution of sandbox_exec(capability='office') must succeed via _agent_fenced_exec
            # without NameError and without injecting Alpine `/mnt/user-data/.venv` onto PATH.
            class _OfficeExecTurnLlm:
                def __init__(self):
                    self.calls = 0
                def provider_name(self): return 'office-exec-llm'
                def complete(self, req):
                    self.calls += 1
                    if self.calls == 1:
                        return _build_normalized_response(
                            content='', finish_reason='tool_calls', model=req.model,
                            provider_id='office-exec-llm', prompt_tokens=10, completion_tokens=10, total_tokens=20,
                            tool_calls=(LlmToolCall(
                                call_id='call_off_1',
                                name='sandbox_exec',
                                arguments_json=json.dumps({'command': 'soffice --version', 'capability': 'office'}),
                            ),),
                        )
                    return _build_normalized_response(
                        content='done', finish_reason='stop', model=req.model,
                        provider_id='office-exec-llm', prompt_tokens=10, completion_tokens=5, total_tokens=15,
                    )

            rt._llm_provider = _OfficeExecTurnLlm()
            for _old_runner in list(rt._agent_runners.values()):
                _old_runner.close()
            rt._agent_runners.clear()
            sb.exec_calls.clear()
            turn_res = rt.execute_agent_session_turn('acme', 'alice', 'acme', 'sess-ent', {
                'work_order_id': 'wo-office-exec',
                'model': 'gpt-4o-mini',
                'message': 'check soffice in office slot',
                'enable_sandbox_tools': True,
            })
            self.assertIn('done', json.dumps(turn_res, ensure_ascii=False))
            office_cmds = [cmd for cap, cmd in sb.exec_calls if cap == 'office']
            self.assertEqual(len(office_cmds), 1)
            self.assertIn('soffice --version', office_cmds[0])
            self.assertNotIn('/mnt/user-data/.venv', office_cmds[0])


if __name__ == '__main__':
    unittest.main()
