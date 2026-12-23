"""Signed session publication using real stores and a disposable sandbox filesystem."""
from dataclasses import replace
import json
from pathlib import Path
import shlex
import subprocess
import hashlib
import time
import tempfile
import unittest
from unittest.mock import patch

from veronica.adapters import StaticTenantRbacPolicy
from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.llm_provider_boundary import DeterministicStubLlmAdapter, LlmToolCall
from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter
from veronica.adapters.sandbox_file_worker import operate
from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
from veronica.adapters.store_boundary import SqliteAgentStoreBundle
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime
import base64


class PublishProvider:
    def complete(self, request):
        response = DeterministicStubLlmAdapter().complete(replace(request, tools=()))
        if request.messages[-1].role != 'user':
            return replace(response, content='Delivered')
        files = [{'path': '/mnt/user-data/outputs/报告.md'}, {'path': '/mnt/user-data/workspace/no.txt'}]
        tc = LlmToolCall(call_id='publish', name='present_files', arguments_json=json.dumps({'files': files}))
        return replace(response, finish_reason='tool_calls', content='', tool_calls=(tc,))


class PublicationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.sandbox = root / 'sandbox'
        (self.sandbox / 'outputs').mkdir(parents=True)
        self.data = ('# 交付\n' + '中文测试\n' * 90000).encode()
        (self.sandbox / 'outputs/报告.md').write_bytes(self.data)
        sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')
        def execute(ws, command, **kwargs):
            tokens = shlex.split(command)
            if 'def install(root, name, tmp' in tokens[4]:
                tokens[4] = tokens[4].replace("install('/mnt/user-data',", f"install({str(self.sandbox)!r},")
                proc = subprocess.run(tokens, timeout=10, capture_output=True)
                return {'result': {'exit_code': proc.returncode}}
            req = json.loads(base64.b64decode(tokens[-1]))
            return {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, self.sandbox))}}
        sb.exec_in_workspace = execute
        self.rt = MultiTenantPlatformRuntime(root / 'runtime', llm_provider=PublishProvider(), sandbox_provider=sb)
        self.addCleanup(self.rt.close)
        self.secret = 'test-session-local-artifact-signing-only'
        verifier = HmacSignatureAdapter(InterserviceAuthVerifier(self.secret, nonce_store=InMemoryNonceStore()))
        self.app = MultiTenantAsgiAdapter(self.rt, signature_verifier=verifier)
        self.base = '/v1/tenants/acme/agent'
        self.sid = '/sessions/demo'
        self.url = self.sid + '/artifacts'
        self.turn = dict(model='m', message='deliver', work_order_id='wo', enable_sandbox_tools=True)
        self.assertEqual(self.call('/grants', dict(grant_id='g', principal_id='alice',
                         allowed_models=['m'], budget_token_limit=100000)).status_code, 200)
        self.assertEqual(self.call('/sessions', dict(session_id='demo', grant_id='g')).status_code, 200)

    def call(self, suffix, body=None, version=2, *, delete=False, principal='alice'):
        path = self.base + suffix
        method = 'DELETE' if delete else 'GET' if body is None else 'POST'
        raw = json.dumps(body).encode() if body is not None else b''
        headers = {'X-Veronica-Tenant-Id': 'acme', 'X-Veronica-Principal-Id': principal}
        sig = sign_interservice_headers(self.secret, method, path, raw, extra_headers=headers, sig_version=version)
        req = HttpAdapterRequest(method=method, path=path, headers=tuple({**headers, **sig}.items()), body=raw)
        return self.app.handle_request(req)

    def test_stream_branch_reload_and_full_content(self):
        result = self.call(self.sid + '/turns/stream', self.turn)
        self.assertIn(b'event: artifact_published', result.body, result.body[-450:])
        self.assertIn(b'event: artifact_status_changed', result.body, result.body[-450:])
        events = [json.loads(x[6:]) for x in result.body.splitlines() if x.startswith(b'data: {')]
        self.assertEqual([e['seq'] for e in events], list(range(1, len(events) + 1)))
        self.assertNotIn(self.data[:2000], result.body)
        self.assertEqual(self.call(self.url, version=1).status_code, 401)
        catalog = json.loads(self.call(self.url).body)
        self.assertEqual(len(catalog['artifacts']), 1)
        item = catalog['artifacts'][0]
        receipt = item['receipt']
        self.assertEqual(receipt['revision_id'], item['revision_id'])
        self.assertEqual(receipt['output_digest'], item['sha256'])
        self.assertEqual(receipt['tool_call_id'], 'publish')
        self.assertTrue(receipt['execution_id'])
        url = self.url + '/' + item['revision_id']
        self.assertEqual(json.loads(self.call(url).body)['entry_id'], item['entry_id'])
        preview = json.loads(self.call(url + '/preview').body)
        self.assertTrue(preview['truncated'])
        res = self.call(url + '/content')
        self.assertEqual(res.body, self.data)
        headers = dict(res.headers)
        self.assertEqual(int(headers['content-length']), len(self.data))
        self.assertEqual(headers['etag'], '"' + item['sha256'] + '"')
        self.assertEqual(headers['cache-control'], 'private, no-store')
        self.assertEqual(headers['x-content-type-options'], 'nosniff')
        self.assertTrue(headers['content-disposition'].startswith('attachment;'))
        auditor = StaticTenantRbacPolicy({'acme': {'alice': ['auditor']}})
        with patch.object(self.rt, '_effective_tenant_rbac', return_value=auditor):
            self.assertEqual(self.call(url + '/content').status_code, 403)
            self.assertEqual(self.call(self.url).status_code, 403)
        branch = self.call(self.sid + '/branch', dict(target_entry_id=None, expected_version=catalog['version']))
        self.assertEqual(branch.status_code, 200, branch.body)
        self.assertEqual(json.loads(self.call(self.url).body)['artifacts'], [])
        self.assertEqual(self.call(url + '/content').status_code, 404)
        self.assertEqual(self.call(self.sid + '/branch', dict(target_entry_id=catalog['active_leaf_id'],
                         expected_version=json.loads(branch.body)['version'])).status_code, 200)
        self.assertEqual(json.loads(self.call(self.url).body)['artifacts'], [item])

    def test_conflict_and_disconnect_never_bind_pending(self):
        with patch.object(SqliteAgentStoreBundle, 'append_session_entries_cas',
                          side_effect=ValueError('agent-session-cas-conflict')):
            result = self.call(self.sid + '/turns/stream', self.turn)
            self.assertIn(b'artifact_published', result.body)
            self.assertIn(b'agent-session-cas-conflict', result.body)
        self.assertEqual(json.loads(self.call(self.url).body)['artifacts'], [])
        first, rest = self.rt.open_agent_session_turn_stream('acme', 'alice', 'acme', 'demo', self.turn)
        for frame in rest:
            if b'artifact_published' in frame:
                break
        else:
            self.fail('missing pending event')
        rest.close()
        self.assertEqual(json.loads(self.call(self.url).body)['artifacts'], [])
        sync = self.call(self.sid + '/turns', self.turn)
        self.assertEqual(sync.status_code, 200, sync.body[:200])
        visible = json.loads(self.call(self.url).body)['artifacts']
        self.assertEqual(len(visible), 1)
        self.assertIsNone(visible[0]['previous'])

    def test_signed_chunk_transaction(self):
        url = self.sid + '/uploads'
        spec = dict(filename='报告.md', idempotency_key='one', size=len(self.data),
                    sha256=hashlib.sha256(self.data).hexdigest())
        self.assertEqual(self.call(url, spec, version=1).status_code, 401)
        init = self.call(url, spec)
        self.assertEqual(init.status_code, 200, init.body)
        self.assertEqual(init.body, self.call(url, spec).body)
        self.assertEqual(self.call(url, dict(spec, filename='other')).status_code, 409)
        path = url + '/' + json.loads(init.body)['upload_id']
        self.assertEqual(self.call(path + '/complete', {}).status_code, 400)
        self.assertFalse((self.sandbox / 'uploads').exists())
        for i, start in enumerate(range(0, len(self.data), 32768)):
            raw = self.data[start:start + 32768]
            chunk = dict(index=i, content_base64=base64.b64encode(raw).decode())
            if i == 0:
                self.assertEqual(self.call(path + '/chunks', chunk, version=1).status_code, 401)
                self.assertIn(self.call(path + '/chunks', chunk, principal='other').status_code, (403, 404))
                self.assertEqual(self.call(path + '/chunks', chunk).status_code, 200)
                conflict = dict(chunk, content_base64=base64.b64encode(bytes(32768)).decode())
                self.assertEqual(self.call(path + '/chunks', conflict).status_code, 409)
            self.assertEqual(self.call(path + '/chunks', chunk).status_code, 200)
        res = self.call(path + '/complete', {})
        self.assertEqual(res.status_code, 200, res.body)
        self.assertEqual(res.body, self.call(path + '/complete', {}).body)
        target = self.sandbox / 'uploads' / Path(json.loads(res.body)['path']).name
        self.assertEqual(target.read_bytes(), self.data)
        self.assertEqual(self.call(path, {}, delete=True).status_code, 400)

    def test_upload_cancel_expiry_and_conversion_failure(self):
        url = self.sid + '/uploads'
        data = b'bad zip'
        def begin(key, digest=None):
            spec = dict(filename='file.docx', idempotency_key=key, size=len(data),
                        sha256=digest or hashlib.sha256(data).hexdigest())
            path = url + '/' + json.loads(self.call(url, spec).body)['upload_id']
            chunk = dict(index=0, content_base64=base64.b64encode(data).decode())
            self.assertEqual(self.call(path + '/chunks', chunk).status_code, 200)
            return path
        cancelled = begin('cancel')
        self.assertEqual(self.call(cancelled, {}, version=1, delete=True).status_code, 401)
        self.assertEqual(self.call(cancelled, {}, delete=True).status_code, 200)
        self.assertEqual(self.call(cancelled + '/complete', {}).status_code, 404)
        wrong = begin('wrong', '0' * 64)
        self.assertEqual(self.call(wrong + '/complete', {}).status_code, 400)
        self.rt._uploads.clock = lambda: time.time() + 4000
        self.assertEqual(self.call(wrong + '/complete', {}).status_code, 404)
        path = begin('corrupt')
        for _ in range(60):
            result = json.loads(self.call(path + '/complete', {}).body)
            if result.get('conversion') != 'pending':
                break
            time.sleep(.05)
        self.assertEqual(result.get('conversion'), 'failed', result)
        self.assertEqual((self.sandbox / 'uploads' / Path(result['path']).name).read_bytes(), data)

    def _ready_upload(self, file='report.docx'):
        url = self.sid + '/uploads'
        payload = dict(filename=file, size=3, sha256=hashlib.sha256(b'abc').hexdigest(), idempotency_key='key')
        url += '/' + json.loads(self.call(url, payload).body)['upload_id']
        self.assertEqual(self.call(url + '/chunks', dict(index=0, content_base64='YWJj')).status_code, 200)
        return url

    def test_recover_install_after_lost_reply(self):
        url = self._ready_upload('hello.txt') + '/complete'
        from veronica.uploads import put_file
        def lost(*args):
            put_file(*args)
            raise TimeoutError
        with patch('veronica.uploads.put_file', side_effect=lost):
            self.assertGreaterEqual(self.call(url, {}).status_code, 500)
        self.assertEqual(self.call(url, {}).status_code, 200)
        self.assertEqual([f.read_bytes() for f in (self.sandbox / 'uploads').iterdir()], [b'abc'])

    def test_destroy_during_conversion_drops_companion(self):
        import threading
        url = self._ready_upload()
        ready, release = threading.Event(), threading.Event()
        def convert(*args):
            ready.set()
            release.wait(5)
            return 'success', b'companion'
        with patch('veronica.uploads.convert', side_effect=convert), patch.object(
                self.rt._sandbox_provider, 'destroy_workspace', return_value={}):
            try:
                self.assertEqual(self.call(url + '/complete', {}).status_code, 200)
                self.assertTrue(ready.wait(3))
                self.rt.destroy_session_sandbox('acme', 'alice', 'acme', 'demo')
            finally:
                release.set()
            self.rt._uploads.pool.shutdown(wait=True)
        self.assertFalse(list((self.sandbox / 'uploads').glob('*.md')))
        self.assertEqual(self.call(url + '/complete', {}).status_code, 404)

    def test_revoke_discards_temporary_bytes(self):
        self._ready_upload()
        self.rt.revoke_agent_grant('acme', 'alice', 'acme', 'g')
        with self.rt._uploads.db() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM chunks').fetchone()[0], 0)

    def test_server_owned_skill_and_receipt(self):
        definitions, _, dispatch = self.rt._resolve_session_tools_and_executor('acme', 'alice', 'acme', 'demo', self.turn)
        self.assertIn('activate_skill', {tool.name for tool in definitions})
        dispatch.resolved_model = 'm'
        self.assertTrue(dispatch('activate_skill', dict(name='frontend-design', version='1.0.0'))['ok'])
        (self.sandbox / 'outputs/index.html').write_text('<title>Page</title><main><h1>Title</h1></main>')
        result = dispatch('present_files', dict(files=[dict(path='/mnt/user-data/outputs/index.html')]),
                          turn_id='turn', tool_call_id='call', execution_id='execution')
        self.assertTrue(result['ok'], result)
        self.assertEqual(result['files'][0]['receipt_alias'], '[r1]')
        self.assertEqual(json.loads(self.call(self.url).body)['artifacts'], [])
        self.rt._skill_policy = {'acme': {'frontend-design': ['another-model']}}
        _, _, blocked = self.rt._resolve_session_tools_and_executor('acme', 'alice', 'acme', 'demo', self.turn)
        blocked.resolved_model = 'm'
        with self.assertRaises(PermissionError):
            blocked('activate_skill', dict(name='frontend-design', version='1.0.0'))
        self.rt._skill_policy = {'acme': {'frontend-design': ['m']}}
        _, _, routed = self.rt._resolve_session_tools_and_executor('acme', 'alice', 'acme', 'demo', self.turn)
        routed.resolved_model = 'm'
        routed.candidate_models = ('m', 'disallowed')
        with self.assertRaises(PermissionError):
            routed('activate_skill', dict(name='frontend-design', version='1.0.0'))

    def test_clarification_waits_for_fresh_turn(self):
        class Clarify:
            def complete(self, request):
                response = DeterministicStubLlmAdapter().complete(replace(request, tools=()))
                if request.messages[-1].content == 'resume':
                    return replace(response, content='Resumed')
                tc = LlmToolCall(call_id='ask', name='ask_clarification',
                                 arguments_json=json.dumps(dict(goal='Goal?', audience='Who?', format='Format?')))
                return replace(response, finish_reason='tool_calls', content='', tool_calls=(tc,))
        with patch.object(PublishProvider, 'complete', Clarify().complete):
            res = self.call(self.sid + '/turns', self.turn)
            self.assertEqual(json.loads(res.body)['status'], 'waiting_for_clarification')
            self.assertEqual(json.loads(self.call(self.sid).body)['waiting_for_clarification']['format'], 'Format?')
            rejected = self.call(self.sid + '/turns', dict(self.turn, message='different goal'))
            self.assertEqual(rejected.status_code, 400)
            before = json.loads(self.call(self.sid).body)
            branch = self.call(self.sid + '/branch', dict(target_entry_id=before['messages'][-2]['entry_id'],
                                                           expected_version=before['version']))
            self.assertEqual(branch.status_code, 200)
            self.assertIn('waiting_for_clarification', json.loads(self.call(self.sid).body))
            self.assertEqual(self.call(self.sid + '/turns', self.turn).status_code, 400)
            stream = self.call(self.sid + '/turns/stream', dict(self.turn, work_order_id='new'))
            self.assertIn(b'waiting_for_clarification', stream.body)
            self.assertIn(b'Resumed', self.call(self.sid + '/turns', dict(self.turn, message='resume', work_order_id='newest')).body)
            self.assertNotIn('waiting_for_clarification', json.loads(self.call(self.sid).body))

    def test_research_checks_current_workspace_before_each_request(self):
        from veronica.adapters.web_search_boundary import PublicResearch
        from unittest.mock import Mock
        provider = PublicResearch(Mock())
        self.rt._research['acme'] = ('public-research', provider)
        with patch.object(self.rt._sandbox_provider, 'inspect_workspace', return_value={}) as inspect:
            def resolve():
                return self.rt._resolve_session_tools_and_executor('acme', 'alice', 'acme', 'demo', self.turn)
            self.assertNotIn('web_fetch', [tool.name for tool in resolve()[0]])
            inspect.return_value = {'network_policy_ref': 'public-research'}
            tools, _, dispatch = resolve()
            self.assertIn('web_fetch', [tool.name for tool in tools])
            inspect.return_value = {'network_policy_ref': 'airgap'}
            with self.assertRaises(PermissionError):
                dispatch('web_fetch', {'url': 'https://example.org/'})
            provider.transport.get.assert_not_called()

    def test_nested_asset_is_bound_to_current_revision(self):
        from unittest.mock import patch
        web = self.sandbox / 'outputs'
        (web / 'css').mkdir()
        (web / 'index.html').write_text('<link rel="stylesheet" href="css/site.css"><img srcset="pic.png 1x"><h1>Report</h1>')
        (web / 'css/site.css').write_text('@import "base.css";body{background:url(chart.png)}')
        (web / 'css/base.css').write_text('body{color:red}')
        png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        (web / 'css/chart.png').write_bytes(png)
        (web / 'pic.png').write_bytes(png)
        original = PublishProvider.complete
        def provider(self, request):
            result = original(self, request)
            if result.tool_calls:
                tool = replace(result.tool_calls[0], arguments_json=json.dumps(
                    dict(files=[dict(path='/mnt/user-data/outputs/index.html')])))
                return replace(result, tool_calls=(tool,))
            return result
        with patch.object(PublishProvider, 'complete', provider):
            self.assertEqual(self.call(self.sid + '/turns', self.turn).status_code, 200)
        catalog = json.loads(self.call(self.url).body)
        row = catalog['artifacts'][0]
        assets = {a['relative']: a for a in row['assets']}
        self.assertEqual(set(assets), {'css/site.css', 'css/base.css', 'css/chart.png', 'pic.png'})
        url = self.url + '/' + row['revision_id']
        self.assertFalse(json.loads(self.call(url + '/preview').body)['interactive_permitted'])
        asset = url + '/assets/' + assets['css/chart.png']['asset_id']
        (web / 'css/chart.png').unlink()
        self.assertEqual(self.call(asset).body, png)
        self.assertEqual(self.call(asset, version=1).status_code, 401)
        self.assertEqual(self.call(asset + 'x').status_code, 404)
        self.call(self.sid + '/branch', dict(target_entry_id=None, expected_version=catalog['version']))
        self.assertEqual(self.call(asset).status_code, 404)

    def test_visual_review_alias_compaction_and_withdrawal(self):
        from tests.integration.test_llm_provider_adapter import _MockOpenAIServer
        png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        (self.sandbox / 'outputs/chart.png').write_bytes(png)
        original = PublishProvider.complete
        def publish(self, request):
            result = original(self, request)
            if result.tool_calls:
                tool = replace(result.tool_calls[0], arguments_json=json.dumps(
                    dict(files=[dict(path='/mnt/user-data/outputs/chart.png')])))
                return replace(result, tool_calls=(tool,))
            return result
        with patch.object(PublishProvider, 'complete', publish):
            self.assertEqual(self.call(self.sid + '/turns', self.turn).status_code, 200)
        first = json.loads(self.call(self.url).body)['artifacts'][0]
        self.assertEqual(self.call(self.sid + '/turns', dict(self.turn, work_order_id='second')).status_code, 200)
        self.assertEqual(self.call(self.sid + '/context/compact', {'use_llm': False}).status_code, 200)
        self.rt._vision_policy = lambda *a: a == ('acme','alice',first['revision_id'],first['sha256'],'vision','m')
        _, _, dispatch = self.rt._resolve_session_tools_and_executor('acme','alice','acme','demo',self.turn)
        args = dict(handle=first['alias'])
        self.assertEqual(dispatch('artifact_lookup', args)['files'][0]['revision_id'], first['revision_id'])
        answer = dict(model='m', choices=[dict(finish_reason='stop',
            message=dict(content=json.dumps(dict(passed=False, defects=['top: increase contrast']))))])
        def respond(path, raw):
            return 200, {}, json.dumps(dict(**answer,
                usage=dict(prompt_tokens=123, completion_tokens=12, total_tokens=135))).encode()
        def usage():
            return json.loads(self.call('/grants').body)['grants'][0]['used_tokens']
        before = usage()
        with _MockOpenAIServer(respond) as server:
            cp = self.rt._get_control_plane_store()
            auth = dict(actor='local-admin',request_digest='sha256:'+'1'*64)
            cp.create_model_provider(provider_id='vision', display_name='Vision',provider_kind='openai_compat',
                base_url=f'http://127.0.0.1:{server.port}/v1',models=['m'],**auth)
            cp.create_model_offering(offering_id='vision-review',provider_id='vision',model_id='m',
                display_name='Review', model_role='vision_understand',cost_per_1k_tokens=2.0,**auth)
            self.turn['max_cost_per_1k_tokens'] = 1.0
            self.assertFalse(dispatch('sandbox_view_image', args)['ok'])
            self.turn['max_cost_per_1k_tokens'] = 2.0
            with patch.object(self.rt, '_vision_policy', side_effect=[True, False]), self.assertRaises(PermissionError):
                dispatch('sandbox_view_image', args)
            self.assertFalse(server.received_requests)
            result = dispatch('sandbox_view_image', args)
            self.assertEqual(result.get('estimated_cost'), '0.27', result)
            self.assertFalse(result['visual_passed'], result)
            self.assertEqual(usage()-before, 135)
            wire = server.received_requests[0]['body']['messages'][0]['content'][1]
            self.assertEqual(base64.b64decode(wire['image_url']['url'].split(',')[1]), png)
            answer['choices'][0]['message']['content'] = '{"passed":false,"passed":true,"defects":[]}'
            self.assertFalse(dispatch('sandbox_view_image', args)['ok'])
            answer['choices'][0]['message']['content'] = '{"passed":true,"defects":[]}'
            del answer['model']
            self.assertFalse(dispatch('sandbox_view_image', args)['ok'])
            self.assertEqual(usage()-before, 405)
            with self.rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                store = runner._store
                ids = store._usage_db.execute('SELECT turn_id FROM llm_usage_ledger WHERE vision_charge IS NOT NULL').fetchall()
                self.assertEqual(len(ids), 3)
                for tid, in ids:
                    charge = store.get_usage_entry(tid)['vision_charge']
                    self.assertEqual(charge['estimated_cost'], '0.27')
                    self.assertEqual(charge['revision_id'], first['revision_id'])
            self.rt._delivery('acme','alice','acme','demo').resolve(first['revision_id'],withdraw='revoked')
            with self.assertRaises(PermissionError):
                dispatch('sandbox_view_image', args)
            self.assertEqual(len(server.received_requests),3)

    def test_delegation_uses_session_slot_and_single_usage(self):
        from tests.integration.delegation_fixture import admitted_parent
        proposals = []
        def allow(p):
            proposals.append(p)
            return p.session == 'demo' and p.grant == 'g'
        authority = admitted_parent(self.sandbox, allow)
        self.rt._delegation_parent = lambda *args: authority
        cp = self.rt._get_control_plane_store()
        auth = dict(actor='local-admin',request_digest='sha256:'+'1'*64)
        cp.create_model_provider(provider_id='local', display_name='Local',provider_kind='stub',models=['m'],**auth)
        cp.create_model_offering(offering_id='review',provider_id='local',model_id='m',completion_mode='sse',
            display_name='Review', model_role='text_chat',**auth)
        original = DeterministicStubLlmAdapter.complete
        children = []
        def provider(self, request):
            if not request.tools:
                children.append(request)
            result = original(self,request)
            if result.tool_calls:
                tool = replace(result.tool_calls[0], name='spawn_subagent', arguments_json=json.dumps(
                    dict(task='Review',acceptance_criteria='Return issues',mode='isolated')))
                return replace(result,tool_calls=(tool,))
            return result
        with patch.object(DeterministicStubLlmAdapter, 'complete', provider):
            response = self.call(self.sid + '/turns',dict(self.turn,enable_planner=True))
        self.assertEqual(response.status_code,200,response.body[:350])
        self.assertEqual(len(children),1)
        self.assertNotIn('deliver', children[0].messages[0].content)
        self.assertFalse(children[0].tools)
        self.assertEqual(proposals[0].bounds.operations, ('read',))
        self.assertEqual(proposals[0].bounds.max_uses,1)
        with self.rt._lease_agent_runner('acme','alice','acme') as runner:
            records = runner._store._usage_db.execute('SELECT total_tokens FROM llm_usage_ledger').fetchall()
            self.assertEqual(len(records),3)
            self.assertEqual(runner._store.used_tokens_for_grant('g'),sum(t for t, in records))

    def test_plan_is_durable_and_branch_local(self):
        original = PublishProvider.complete
        def plan(self,request):
            result = original(self,request)
            if not result.tool_calls:
                return result
            tool = replace(result.tool_calls[0], name='update_plan', arguments_json=json.dumps(dict(
                steps=[dict(title='Deliver',status='pending',expected_deliverable='report.md')])))
            return replace(result,tool_calls=(tool,))
        with patch.object(PublishProvider,'complete',plan):
            response = self.call(self.sid+'/turns',dict(self.turn, enable_planner=True))
        self.assertEqual(response.status_code,200,response.body[:200])
        with_temp = MultiTenantPlatformRuntime(self.rt.data_dir)
        try:
            state = with_temp.get_agent_session_plan('acme','alice','acme','demo')
            self.assertEqual(state['plan']['steps'][0]['expected_deliverable'],'report.md')
        finally:
            with_temp.close()
        auditor = StaticTenantRbacPolicy({'acme': {'alice': ['auditor']}})
        with patch.object(self.rt, '_effective_tenant_rbac', return_value=auditor):
            self.assertIsNone(json.loads(self.call(self.sid+'/plan').body)['plan'])
        result = self.call(self.sid+'/branch',dict(target_entry_id=None,expected_version=state['version']))
        self.assertEqual(result.status_code,200)
        self.assertIsNone(json.loads(self.call(self.sid+'/plan').body)['plan'])

    def test_child_authority_loss_before_dispatch_and_parent_slot(self):
        from tests.integration.delegation_fixture import admitted_parent
        from veronica.delegation import ChildRun, parent_slot
        from threading import Event
        observed = []
        def authorize(proposal):
            observed.append(proposal)
            return len(observed) != deny_at
        authority = admitted_parent(self.sandbox, authorize)
        self.rt._delegation_parent = lambda *args: authority
        _,_,dispatch = self.rt._resolve_session_tools_and_executor('acme','alice','acme','demo',dict(
            self.turn, enable_planner=True))
        dispatch.resolved_model = 'm'
        from veronica.adapters.llm_provider_boundary import PinnedModelRoute, PinnedRouteTarget
        dispatch.child_route = PinnedModelRoute(PinnedRouteTarget(
            dict(provider_kind='stub',provider_id='local'),'m',completion_mode='sse'))
        args = dict(mode='snapshot', task='review', acceptance_criteria='clarity')
        def spawn(name):
            return dispatch('spawn_subagent',args,turn_id=name,tool_call_id='review',
                            cancel=cancel,verify=lambda:True)
        cancel = Event()
        self.rt._delegation_parent = lambda *_:replace(authority,current_child=None)
        with self.assertRaisesRegex(PermissionError,'parent-unavailable'):
            spawn('missing-head')
        self.rt._delegation_parent = lambda *_:authority
        with parent_slot(self.rt.data_dir,ChildRun(authority,lambda:None)):
            with self.assertRaisesRegex(PermissionError,'parent-busy'):
                spawn('busy')
        cancel.set()
        with self.assertRaisesRegex(PermissionError,'parent-inactive'):
            spawn('cancel')
        cancel.clear()
        for deny_at in (3,4,5,6):
            observed.clear()
            with self.assertRaises(PermissionError), patch.object(PublishProvider, 'complete',side_effect=AssertionError):
                spawn('deny'+str(deny_at))
            self.assertEqual(len(observed), deny_at)
            grant = json.loads(self.call('/grants').body)['grants'][0]
            self.assertEqual((grant['used_tokens'],grant['reserved_tokens']),(0,0))
        deny_at = -1
        with patch.object(self.rt._provider_circuit_breaker,'try_admit',return_value=False), self.assertRaises(PermissionError):
            spawn('circuit')
        self.assertTrue(spawn('next')['ok'])

    def test_delegation_rejects_nonstreaming_offering_and_missing_criteria(self):
        from tests.integration.delegation_fixture import admitted_parent
        from veronica.adapters.llm_provider_boundary import PinnedModelRoute, PinnedRouteTarget
        authority = admitted_parent(self.sandbox,lambda _:True)
        self.rt._delegation_parent = lambda *_:authority
        _,_,dispatch = self.rt._resolve_session_tools_and_executor('acme','alice','acme','demo',
            dict(self.turn,enable_planner=True))
        dispatch.resolved_model = 'm'
        dispatch.child_route = PinnedModelRoute(PinnedRouteTarget({},'m',completion_mode='sync'))
        def spawn(**args):
            dispatch('spawn_subagent',dict(task='test',mode='isolated',**args),turn_id='t',
                     tool_call_id='c',verify=lambda:True)
        with self.assertRaises(ValueError):
            spawn()
        with self.assertRaisesRegex(PermissionError,'streaming-route'):
            spawn(acceptance_criteria='test')

    def test_bp01_parent_cancel_after_reservation_uses_current_child_head(self):
        from tests.integration.delegation_fixture import admitted_parent
        from veronica.adapters.llm_provider_boundary import PinnedModelRoute, PinnedRouteTarget
        from veronica.delegation import ChildRun
        from execution_lifecycle_r36 import execution_store as es
        heads = {}
        proposals = []
        def authorize(proposal):
            proposals.append(proposal)
            if len(proposals) == 5:
                ctl = ChildRun(authority,lambda:None)
                def stop(**kwargs):
                    receipt = authority.execution.apply_control(**kwargs)
                    heads.update((r.identity, r.reference) for r in receipt.affected_runs)
                    return receipt
                with ctl.trust.frame_scope():
                    ctl.execute(stop, es.ControlCommand(*ctl.prefix('cancel')[:3],authority.control_authority,
                        ctl.execution_lineage,'agent_run','wo','root','cancel','user','cancel',authority.parent,
                        int(time.time())), es.CONTROL_PURPOSE)
            return True
        authority = admitted_parent(self.sandbox,authorize)
        self.rt._delegation_parent = lambda *_:authority
        _,_,dispatch = self.rt._resolve_session_tools_and_executor('acme','alice','acme','demo',
            dict(self.turn,enable_planner=True))
        dispatch.resolved_model = 'm'
        dispatch.child_route = PinnedModelRoute(PinnedRouteTarget(
            dict(provider_kind='stub',provider_id='local'),'m',completion_mode='sse'))
        with patch.object(authority.execution,'settle_run',wraps=authority.execution.settle_run) as settle:
            with self.assertRaises(PermissionError), patch.object(DeterministicStubLlmAdapter,'stream',side_effect=AssertionError):
                dispatch('spawn_subagent', dict(task='test',mode='isolated',acceptance_criteria='test'),
                         turn_id='t', tool_call_id='c',verify=lambda:True)
            self.assertEqual(settle.call_args.kwargs['selected'].outcome,'cancelled')
        grant = json.loads(self.call('/grants').body)['grants'][0]
        self.assertEqual((grant['used_tokens'],grant['reserved_tokens']),(0,0))
