import base64
import json
from pathlib import Path
import tempfile
import unittest

from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest, LlmMessage, LlmStreamEvent, LlmToolDefinition, LlmUsageRecord,
)
from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher
from veronica.adapters.tool_result_store import ToolResultStore
from veronica.governed_agent_runner import GovernedAgentLlmRunner


class DeliveryLimitsTest(unittest.TestCase):
    def test_cleanup_after_runtime_directory_removed(self):
        with tempfile.TemporaryDirectory() as root:
            store = ToolResultStore(root)
        store.close()
        self.assertFalse(store.close.alive)

    def test_spill_before_clipping_and_read_all_bytes(self):
        store = ToolResultStore()
        self.addCleanup(store.close)
        original = '好' * 20000 + 'END'
        dispatch = build_autonomous_tool_dispatcher(
            sandbox_ops={'exec': lambda **kw: {'exec': {'result': {
                'exit_code': 0, 'stdout': original, 'stderr': 'e' * 17000, 'truncated': True}}}},
            enable_sandbox=True, result_store=store.session('t', 'p', 's'),
            on_plan_update=dict, fallback_executor=self.fail)
        result = dispatch('sandbox_exec', {'command': 'run'})
        self.assertTrue(result['source_truncated'])
        self.assertLess(len(json.dumps(result)), 4096)
        ref = result['result_ref']
        data = bytearray()
        while True:
            page = dispatch('sandbox_read_tool_result', dict(result_ref=ref, offset=len(data), limit=1021))
            data.extend(base64.b64decode(page['content_base64']))
            self.assertEqual(page['next_offset'], len(data))
            if page['eof']:
                break
        self.assertEqual(len(data), result['byte_length'])
        self.assertEqual(json.loads(data)['stdout'], original)
        self.assertEqual(json.loads(data)['stderr'], 'e' * 17000)
        with self.assertRaises(ValueError):
            store.session('t', 'p', 'other').read(ref)
        with self.assertRaises(ValueError):
            store.session('t', 'other', 's').read(ref)
        store.erase('t', 's')
        self.assertFalse(dispatch('sandbox_read_tool_result', dict(result_ref=ref))['ok'])
        self.assertFalse(dispatch('sandbox_exec', {'command': 'run'})['ok'])
        for bad in ({'offset': -1}, {'limit': True}, {'limit': 4097}):
            self.assertFalse(dispatch('sandbox_read_tool_result', dict(result_ref=ref, **bad))['ok'])

    def test_short_input_cannot_mask_takeover(self):
        stopped = []
        payload = dict(ok=False, error={'code': 'AUTH_REQUIRED'},
                       snapshot={'visible_text': 'A' * 5000, 'snapshot_id': 'A1'})
        dispatch = build_autonomous_tool_dispatcher(
            sandbox_ops={'exec': lambda **kw: {'exec': {'result': {'stdout': json.dumps(payload)}}},
                         'ensure_capability': lambda **kw: None,
                         'stop_recording': lambda reason: stopped.append(reason)},
            enable_sandbox=True, on_plan_update=dict, fallback_executor=self.fail)
        result = dispatch('sandbox_browser_action', dict(kind='type', ref=1, text='A'))
        self.assertTrue(result['human_takeover_required'])
        self.assertEqual(stopped, ['auth_required'])
        self.assertEqual(result['error'], 'AUTH_REQUIRED')
        # Sensitive auth-gate snapshots after typed input are suppressed rather than echoed or spilled.
        self.assertNotIn('snapshot', result)

        # Non-typing browser actions hitting an auth gate with oversized visible_text still spill cleanly
        # while preserving takeover signaling.
        click_result = dispatch('sandbox_browser_action', dict(kind='click', ref=1))
        self.assertTrue(click_result['human_takeover_required'])
        self.assertEqual(click_result['error'], 'AUTH_REQUIRED')
        self.assertTrue(click_result['result_ref'].startswith('tr_'))

    def test_length_batch_never_executes_and_usage_settles(self):
        caps = []
        calls = []

        class Provider:
            def complete(self, request):
                raise AssertionError("unexpected dispatch")

            def stream(self, request, **kwargs):
                caps.append(request.max_tokens)
                yield LlmStreamEvent('text_delta', text_delta='partial text')
                if request.tools:
                    for i, part in enumerate(('{}', '{"secret":' + 'x' * 32768)):
                        yield LlmStreamEvent('tool_call_delta', tool_call_index=i, tool_call_id=f'c{i}',
                                             tool_name='write', arguments_delta=part)
                yield LlmStreamEvent('completed', finish_reason='length',
                                     usage=LlmUsageRecord(10, 12, 22, 'test', 'm'))

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        runner = GovernedAgentLlmRunner(Path(temp.name), 't', Provider())
        self.addCleanup(runner.close)
        caller = dict(caller_tenant_id='t', caller_principal_id='p')
        runner.issue_grant(grant_id='g', principal_id='p', allowed_models=['m'],
                           budget_token_limit=30000, max_tokens_per_call=16384)
        runner.create_session(**caller, session_id='s', grant_id='g')
        for tools in [(LlmToolDefinition(name='write', description='write', parameters_json='{"type":"object"}'),), ()]:
            events = list(runner.stream_session_turn(**caller, session_id='s', model='m', work_order_id='w',
                          user_message='continue', max_tokens=16384, tools=tools,
                          tool_executor=lambda *args: calls.append(args)))
            self.assertEqual(events[-1].event_type, 'agent_end', events[-1])
            self.assertNotIn('secret', str(events))
            turn = events[-1].payload['turn_result']
            self.assertEqual(turn['status'], 'partial')
            self.assertEqual(turn['response']['content'], 'partial text')
            self.assertEqual(turn['remaining_budget_tokens'], 30000 - 22 * len(caps))
        self.assertEqual(calls, [])
        self.assertEqual(caps, [16384, 16384])
        with self.assertRaisesRegex(PermissionError, 'budget-exceeded'):
            runner.execute_turn(**caller, grant_id='g', work_order_id='w',
                                request=LlmCompletionRequest(model='m', max_tokens=16384,
                                messages=(LlmMessage(role='user', content='x' * 60000),)))


class BrowserTransportTest(unittest.TestCase):
    def test_driver_byte_budget(self):
        from veronica.adapters.sandbox_browser_cdp import _CONTAINER_CDP_DRIVER, parse_driver_stdout
        driver = {'__name__': 'test_driver'}
        exec(_CONTAINER_CDP_DRIVER, driver)
        for text, truncated in [('中' * 50000 + '\u2028尾', False), ('🎉' * 65536, True)]:
            raw = driver['_encode_result'](dict(ok=True, extracted_text=text, snapshot=dict(visible_text=text)))
            self.assertLess(len(raw.encode()), 256 * 1024)
            result = parse_driver_stdout(raw)
            self.assertEqual(result['extracted_text'], result['snapshot']['visible_text'])
            self.assertEqual(bool(result['snapshot'].get('truncated')), truncated)
            if not truncated:
                self.assertEqual(result['extracted_text'], text)
