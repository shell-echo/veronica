"""Unit and end-to-end tests for structured ask_clarification v2 and v1 backward compatibility."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from veronica.adapters.llm_provider_boundary import DeterministicStubLlmAdapter, LlmToolCall
from veronica.agent_turn_fencing import (
    _clarification,
    _require_clarification_readmission,
    _waiting_entries,
    pending_clarification,
)
from veronica.tenant_runtime import MultiTenantPlatformRuntime


def _make_turn(turn_id: str = 'wo-1-turn-0001', work_order_id: str = 'wo-1') -> dict:
    return {
        'turn_id': turn_id,
        'execution_id': 'exec-1',
        'tenant_id': 'acme',
        'grant_id': 'g1',
        'work_order_id': work_order_id,
        'status': 'completed',
        'remaining_budget_tokens': 5000,
        'response': {
            'content': '',
            'tool_calls': [],
            'finish_reason': 'tool_calls',
            'usage': {'prompt_tokens': 10, 'completion_tokens': 10, 'total_tokens': 20},
        },
    }


def _call(args: object, call_id: str = 'call_clar_1') -> list[dict]:
    raw = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
    return [{'call_id': call_id, 'name': 'ask_clarification', 'arguments_json': raw}]


class ClarificationValidationTest(unittest.TestCase):
    def test_v1_payload_strict_backward_compat(self):
        turn = _make_turn()
        v1_args = {'goal': 'What is the goal?', 'audience': 'Who is the audience?', 'format': 'Preferred format?'}
        res = _clarification(turn, _call(v1_args), {'ask_clarification'}, {'ask_clarification'})
        self.assertIsNotNone(res)
        self.assertEqual(res['status'], 'waiting_for_clarification')
        self.assertEqual(res['clarification'], v1_args)
        self.assertEqual(res['clarification_request_id'], 'clar_wo-1-turn-0001_call_clar_1')
        self.assertEqual(res['response']['tool_calls'], [])
        self.assertEqual(res['response']['finish_reason'], 'stop')
        self.assertIn('- What is the goal?', res['response']['content'])
        self.assertIn('- Preferred format?', res['response']['content'])

        entries = _waiting_entries(res, _call(v1_args), 'm')
        self.assertEqual(len(entries), 2)
        tool_doc = json.loads(entries[1]['content'])
        self.assertEqual(tool_doc['status'], 'waiting_for_clarification')
        self.assertEqual(tool_doc['work_order_id'], 'wo-1')
        self.assertEqual(tool_doc['turn_id'], 'wo-1-turn-0001')
        self.assertEqual(tool_doc['request_id'], 'clar_wo-1-turn-0001_call_clar_1')
        self.assertEqual(tool_doc['questions']['format'], 'Preferred format?')

    def test_v2_single_multiple_text_valid_and_normalized(self):
        turn = _make_turn()
        v2_args = {
            'questions': [
                {
                    'id': 'direction',
                    'prompt': '  你更想要哪个交付方向？ ',
                    'selection': 'single',
                    'options': [
                        {'id': 'html', 'label': '继续打磨 HTML 单页版', 'description': '补充更多交互细节'},
                        {'id': 'pptx', 'label': '制作 Morph 版 PPTX', 'description': '导出可演讲演示文稿'},
                        {'id': 'both', 'label': '两者都要', 'description': ''},
                    ],
                    'recommended_option_id': 'both',
                },
                {
                    'id': 'focus_areas',
                    'prompt': '重点覆盖哪些模块？',
                    'selection': 'multiple',
                    'options': [
                        {'id': '1', 'label': '营收趋势'},
                        {'id': '2', 'label': '成本结构'},
                    ],
                    'allow_custom': False,
                },
                {
                    'id': 'extra_note',
                    'prompt': '还有其他约束条件吗？',
                    'selection': 'text',
                },
            ]
        }
        res = _clarification(turn, _call(v2_args), {'ask_clarification'}, {'ask_clarification'})
        self.assertIsNotNone(res)
        self.assertEqual(res['status'], 'waiting_for_clarification')
        clar = res['clarification']
        self.assertEqual(clar['schema_version'], 2)
        self.assertEqual(len(clar['questions']), 3)
        q0, q1, q2 = clar['questions']
        self.assertEqual(q0['prompt'], '你更想要哪个交付方向？')
        self.assertTrue(q0['allow_custom'])
        self.assertEqual(q0['recommended_option_id'], 'both')
        self.assertNotIn('description', q0['options'][2])
        self.assertFalse(q1['allow_custom'])
        self.assertEqual(q2['options'], [])
        self.assertTrue(q2['allow_custom'])

        summary = res['response']['content']
        self.assertIn('1. 你更想要哪个交付方向？', summary)
        self.assertIn('两者都要 (recommended)', summary)
        self.assertIn('2. 重点覆盖哪些模块？', summary)
        self.assertIn('3. 还有其他约束条件吗？', summary)

    def test_v2_invalid_payloads_rejected(self):
        turn = _make_turn()
        valid_single = {
            'id': 'q1',
            'prompt': 'Pick one',
            'selection': 'single',
            'options': [
                {'id': 'a', 'label': 'Option A'},
                {'id': 'b', 'label': 'Option B'},
            ],
        }
        bad_payloads = [
            # Mixing v1 and v2
            {'goal': 'G?', 'audience': 'A?', 'format': 'F?', 'schema_version': 2},
            {'goal': 'G?', 'questions': [valid_single]},
            # Extra top-level keys
            {'schema_version': 2, 'questions': [valid_single], 'extra': True},
            # Bad schema_version
            {'schema_version': 1, 'questions': [valid_single]},
            {'schema_version': 3, 'questions': [valid_single]},
            {'schema_version': '2', 'questions': [valid_single]},
            {'schema_version': True, 'questions': [valid_single]},
            # Empty or >3 questions
            {'schema_version': 2, 'questions': []},
            {'schema_version': 2, 'questions': [
                {**valid_single, 'id': 'q1'},
                {**valid_single, 'id': 'q2'},
                {**valid_single, 'id': 'q3'},
                {**valid_single, 'id': 'q4'},
            ]},
            # Duplicate question id
            {'schema_version': 2, 'questions': [valid_single, valid_single]},
            # Invalid question id (uppercase, leading digit, newline, extra field)
            {'schema_version': 2, 'questions': [{**valid_single, 'id': 'Q1'}]},
            {'schema_version': 2, 'questions': [{**valid_single, 'id': '1q'}]},
            {'schema_version': 2, 'questions': [{**valid_single, 'id': 'q1\n'}]},
            {'schema_version': 2, 'questions': [{**valid_single, 'unknown': 1}]},
            # Bad prompt
            {'schema_version': 2, 'questions': [{**valid_single, 'prompt': '   '}]},
            {'schema_version': 2, 'questions': [{**valid_single, 'prompt': 'x' * 241}]},
            # Bad selection
            {'schema_version': 2, 'questions': [{**valid_single, 'selection': 'radio'}]},
            # Too few / too many options for single/multiple
            {'schema_version': 2, 'questions': [{**valid_single, 'options': [{'id': 'a', 'label': 'Only one'}]}]},
            {'schema_version': 2, 'questions': [{
                **valid_single,
                'options': [{'id': f'o{i}', 'label': f'Opt {i}'} for i in range(7)],
            }]},
            # Duplicate option id, bad option id, extra option key, bad label/desc
            {'schema_version': 2, 'questions': [{
                **valid_single,
                'options': [{'id': 'a', 'label': 'One'}, {'id': 'a', 'label': 'Two'}],
            }]},
            {'schema_version': 2, 'questions': [{
                **valid_single,
                'options': [{'id': 'A', 'label': 'One'}, {'id': 'b', 'label': 'Two'}],
            }]},
            {'schema_version': 2, 'questions': [{
                **valid_single,
                'options': [{'id': 'a', 'label': 'One', 'extra': 1}, {'id': 'b', 'label': 'Two'}],
            }]},
            {'schema_version': 2, 'questions': [{
                **valid_single,
                'options': [{'id': 'a', 'label': '   '}, {'id': 'b', 'label': 'Two'}],
            }]},
            {'schema_version': 2, 'questions': [{
                **valid_single,
                'options': [{'id': 'a', 'label': 'x' * 81}, {'id': 'b', 'label': 'Two'}],
            }]},
            {'schema_version': 2, 'questions': [{
                **valid_single,
                'options': [{'id': 'a', 'label': 'One', 'description': 'd' * 181}, {'id': 'b', 'label': 'Two'}],
            }]},
            # text with non-empty options
            {'schema_version': 2, 'questions': [{
                'id': 'notes',
                'prompt': 'Any notes?',
                'selection': 'text',
                'options': [{'id': 'a', 'label': 'No'}],
            }]},
            # recommended_option_id invalid cases
            {'schema_version': 2, 'questions': [{**valid_single, 'recommended_option_id': 'missing'}]},
            {'schema_version': 2, 'questions': [{
                **valid_single,
                'selection': 'multiple',
                'recommended_option_id': 'a',
            }]},
            {'schema_version': 2, 'questions': [{
                'id': 'notes',
                'prompt': 'Any notes?',
                'selection': 'text',
                'recommended_option_id': 'a',
            }]},
            # Non-bool allow_custom
            {'schema_version': 2, 'questions': [{**valid_single, 'allow_custom': 'yes'}]},
            # Oversized JSON (> 8192 bytes)
            json.dumps({
                'schema_version': 2,
                'questions': [valid_single],
            }) + (' ' * 8200),
        ]
        for idx, bad in enumerate(bad_payloads):
            with self.subTest(case=idx):
                with self.assertRaises(ValueError):
                    _clarification(turn, _call(bad), {'ask_clarification'}, {'ask_clarification'})

    def test_alone_and_authorization_enforcement(self):
        turn = _make_turn()
        v2_args = {
            'schema_version': 2,
            'questions': [{
                'id': 'dir',
                'prompt': 'Direction?',
                'selection': 'single',
                'options': [{'id': 'a', 'label': 'A'}, {'id': 'b', 'label': 'B'}],
            }],
        }
        two_calls = _call(v2_args) + [{'call_id': 'c2', 'name': 'update_plan', 'arguments_json': '{}'}]
        with self.assertRaises(PermissionError):
            _clarification(turn, two_calls, {'ask_clarification', 'update_plan'}, {'ask_clarification', 'update_plan'})
        with self.assertRaises(PermissionError):
            _clarification(turn, _call(v2_args), {'update_plan'}, {'ask_clarification'})
        with self.assertRaises(PermissionError):
            _clarification(turn, _call(v2_args), {'ask_clarification'}, {'update_plan'})

    def test_pending_clarification_backfill_and_readmission(self):
        # Legacy persisted row without request_id / turn_id still works and gets backfilled
        legacy_rows = [
            {'role': 'user', 'content': 'build report'},
            {
                'role': 'assistant',
                'content': '',
                'turn_id': 'wo-1-turn-0001',
                'tool_calls': [{'call_id': 'legacy_call', 'name': 'ask_clarification', 'arguments_json': '{}'}],
            },
            {
                'role': 'tool',
                'tool_call_id': 'legacy_call',
                'turn_id': 'wo-1-turn-0001',
                'content': json.dumps({
                    'status': 'waiting_for_clarification',
                    'work_order_id': 'wo-1',
                    'questions': {'goal': 'G?', 'audience': 'A?', 'format': 'F?'},
                }),
            },
            {'role': 'assistant', 'content': '- G?\n- A?\n- F?', 'tool_calls': []},
        ]
        waiting = pending_clarification(legacy_rows)
        self.assertIsNotNone(waiting)
        self.assertEqual(waiting['request_id'], 'clar_wo-1-turn-0001_legacy_call')
        self.assertEqual(waiting['turn_id'], 'wo-1-turn-0001')
        with self.assertRaises(ValueError):
            _require_clarification_readmission(legacy_rows, 'wo-1')
        _require_clarification_readmission(legacy_rows, 'wo-2')


class ClarificationRuntimeE2ETest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.rt = MultiTenantPlatformRuntime(self.root / 'runtime', llm_provider=DeterministicStubLlmAdapter())
        self.addCleanup(self.rt.close)
        self.rt.issue_agent_grant(
            'acme',
            'alice',
            'acme',
            {'grant_id': 'g1', 'principal_id': 'alice', 'allowed_models': ['m'], 'budget_token_limit': 100000},
        )
        self.rt.create_agent_session(
            'acme',
            'alice',
            'acme',
            {'session_id': 'demo', 'grant_id': 'g1'},
        )

    def test_tool_schema_v2_and_normal_chat_opt_in(self):
        # Plain chat without planner/sandbox/allowed_tools stays tool-free
        plain_tools, _, _ = self.rt._resolve_session_tools_and_executor(
            'acme', 'alice', 'acme', 'demo', {'work_order_id': 'wo-0'}
        )
        self.assertEqual(plain_tools, ())

        # Normal chat explicitly allowing ask_clarification receives rich v2 schema
        chat_tools, _, _ = self.rt._resolve_session_tools_and_executor(
            'acme',
            'alice',
            'acme',
            'demo',
            {'work_order_id': 'wo-1', 'allowed_tools': ['ask_clarification']},
        )
        self.assertEqual([t.name for t in chat_tools], ['ask_clarification'])
        schema = json.loads(chat_tools[0].parameters_json)
        self.assertEqual(schema['properties']['schema_version']['enum'], [2])
        self.assertEqual(schema['properties']['questions']['maxItems'], 3)
        q_props = schema['properties']['questions']['items']['properties']
        self.assertIn('recommended_option_id', q_props)
        self.assertIn('allow_custom', q_props)
        self.assertEqual(q_props['selection']['enum'], ['single', 'multiple', 'text'])

        # Planner enabled exposes ask_clarification v2 alongside update_plan
        planner_tools, _, _ = self.rt._resolve_session_tools_and_executor(
            'acme',
            'alice',
            'acme',
            'demo',
            {'work_order_id': 'wo-2', 'enable_planner': True},
        )
        self.assertIn('ask_clarification', {t.name for t in planner_tools})

    def test_sync_stream_get_session_and_fresh_work_order_readmission(self):
        v2_args = {
            'schema_version': 2,
            'questions': [
                {
                    'id': 'deliverable',
                    'prompt': '你更想要哪个方向？',
                    'selection': 'single',
                    'options': [
                        {'id': 'html', 'label': '继续打磨 HTML 单页版', 'description': '保留全部交互图表'},
                        {'id': 'pptx', 'label': '生成 Morph 版 PPTX', 'description': '适合高管演示'},
                        {'id': 'both', 'label': '两者都要', 'description': '同时交付交互页与演示文稿'},
                    ],
                    'recommended_option_id': 'both',
                }
            ],
        }

        class ClarifyV2Provider:
            def complete(self, request):
                resp = DeterministicStubLlmAdapter().complete(replace(request, tools=()))
                if '我选择：两者都要' in request.messages[-1].content:
                    return replace(resp, content='好的，开始同时交付 HTML 与 PPTX。')
                tc = LlmToolCall(
                    call_id='ask_v2_1',
                    name='ask_clarification',
                    arguments_json=json.dumps(v2_args, ensure_ascii=False),
                )
                return replace(resp, finish_reason='tool_calls', content='', tool_calls=(tc,))

        rt_v2 = MultiTenantPlatformRuntime(self.root / 'runtime_v2', llm_provider=ClarifyV2Provider())
        self.addCleanup(rt_v2.close)
        rt_v2.issue_agent_grant(
            'acme',
            'alice',
            'acme',
            {'grant_id': 'g1', 'principal_id': 'alice', 'allowed_models': ['m'], 'budget_token_limit': 100000},
        )
        rt_v2.create_agent_session(
            'acme',
            'alice',
            'acme',
            {'session_id': 'demo', 'grant_id': 'g1'},
        )

        # 1) Stream turn emits agent_end with pending_clarification
        first_chunk, stream = rt_v2.open_agent_session_turn_stream(
            'acme',
            'alice',
            'acme',
            'demo',
            {
                'model': 'm',
                'message': '帮我做一份季度汇报',
                'work_order_id': 'wo-v2-1',
                'enable_planner': True,
            },
        )
        raw_sse = (first_chunk + b''.join(stream)).decode('utf-8')
        events = [
            json.loads(line[6:])
            for line in raw_sse.splitlines()
            if line.startswith('data: {')
        ]
        end_events = [e for e in events if e.get('type') == 'agent_end']
        self.assertEqual(len(end_events), 1)
        end_payload = end_events[0]['payload']
        self.assertEqual(end_payload['status'], 'waiting_for_clarification')
        pc = end_payload['pending_clarification']
        self.assertEqual(pc['work_order_id'], 'wo-v2-1')
        self.assertTrue(pc['request_id'].startswith('clar_'))
        self.assertTrue(pc['turn_id'])
        self.assertEqual(pc['questions']['schema_version'], 2)
        self.assertEqual(pc['questions']['questions'][0]['recommended_option_id'], 'both')

        # 2) get_agent_session recovers BOTH waiting_for_clarification and pending_clarification
        sess = rt_v2.get_agent_session('acme', 'alice', 'acme', 'demo')
        self.assertEqual(sess['waiting_for_clarification']['schema_version'], 2)
        self.assertEqual(sess['pending_clarification']['request_id'], pc['request_id'])
        self.assertEqual(sess['pending_clarification']['work_order_id'], 'wo-v2-1')
        self.assertEqual(sess['pending_clarification']['questions']['questions'][0]['id'], 'deliverable')

        # 3) Reusing same work_order_id is rejected
        with self.assertRaisesRegex(ValueError, 'clarification-requires-new-work-order'):
            rt_v2.execute_agent_session_turn(
                'acme',
                'alice',
                'acme',
                'demo',
                {
                    'model': 'm',
                    'message': '我选择：两者都要（同时交付交互页与演示文稿）',
                    'work_order_id': 'wo-v2-1',
                    'enable_planner': True,
                },
            )

        # 4) Fresh work_order_id resumes cleanly and clears waiting state
        resumed = rt_v2.execute_agent_session_turn(
            'acme',
            'alice',
            'acme',
            'demo',
            {
                'model': 'm',
                'message': '我选择：两者都要（同时交付交互页与演示文稿）',
                'work_order_id': 'wo-v2-2',
                'enable_planner': True,
            },
        )
        self.assertEqual(resumed['status'], 'completed')
        self.assertIn('同时交付 HTML 与 PPTX', resumed['final_response']['content'])
        sess_after = rt_v2.get_agent_session('acme', 'alice', 'acme', 'demo')
        self.assertNotIn('waiting_for_clarification', sess_after)
        self.assertNotIn('pending_clarification', sess_after)

    def test_auto_harvest_skipped_when_waiting_for_clarification(self):
        from veronica.agent_tool_loop import _try_auto_harvest_outputs

        class _BoomHarvester:
            def __init__(self):
                self.called = False

            def harvest_outputs(self, **kwargs):
                self.called = True
                return {
                    'files_requested': [{'path': '/mnt/user-data/outputs/draft.md', 'title': 'draft.md'}],
                    'result': {
                        'files': [{
                            'delivery_id': 'del_1',
                            'path': '/mnt/user-data/outputs/draft.md',
                            'status': 'available',
                            'byte_length': 12,
                            'sha256': 'a' * 64,
                        }]
                    },
                }

        entries = [
            {'role': 'user', 'content': 'draft report and ask format'},
            {
                'role': 'assistant',
                'content': '',
                'turn_id': 'wo-clar-1-turn-0001',
                'tool_calls': [{'call_id': 'clar_1', 'name': 'ask_clarification', 'arguments_json': '{}'}],
            },
            {
                'role': 'tool',
                'tool_call_id': 'clar_1',
                'turn_id': 'wo-clar-1-turn-0001',
                'content': json.dumps({
                    'status': 'waiting_for_clarification',
                    'work_order_id': 'wo-clar-1',
                    'questions': {'goal': 'G?', 'audience': 'A?', 'format': 'F?'},
                }),
            },
            {'role': 'assistant', 'content': '- G?\n- A?\n- F?', 'tool_calls': []},
        ]
        harvester = _BoomHarvester()
        published = _try_auto_harvest_outputs(
            entries,
            tool_executor=harvester,
            model='m',
            turn_id='wo-clar-1-turn-0001',
            execution_id='exec-1',
            ran_sandbox_mutation=True,
            waiting_clarification=True,
        )
        self.assertEqual(published, [])
        self.assertFalse(harvester.called)
        # Reloading pending_clarification must still recognize the waiting clarification intact
        recovered = pending_clarification(entries)
        self.assertIsNotNone(recovered)
        self.assertEqual(recovered['work_order_id'], 'wo-clar-1')


if __name__ == '__main__':
    unittest.main()
