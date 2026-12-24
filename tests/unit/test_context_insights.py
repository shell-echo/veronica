import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from veronica.adapters.context_store import ContextStore
from veronica.adapters.llm_provider_boundary import LlmMessage, LlmToolCall, LlmUsageRecord
from veronica.context_compaction import compact_history_tiered, compute_context_budget
from veronica.context_insights import Trace, TurnUsage, branch_view, measured, merge_state, nested_usage


class ContextInsightsTests(TestCase):
    def test_non_text_projection_and_calibration(self):
        first = LlmMessage(role='user', content='private')
        summary = LlmMessage(role='user', content='private')
        msgs = [LlmMessage(role='system', content='secret'), first, summary,
                LlmMessage(role='assistant', content='x', reasoning_content='opaque')]
        doc = compute_context_budget(msgs, summary_message=summary, calibration_ratio=1.37).to_dict()
        self.assertEqual(sum(doc['categories'].values()), doc['estimated_tokens'])
        self.assertGreater(doc['categories']['summary'], 0)
        self.assertGreater(doc['categories']['user'], 0)
        self.assertNotIn('opaque', json.dumps(doc))
        self.assertEqual(sum(compute_context_budget([]).categories.values()), 0)

    def test_repeated_fold_with_coalesced_users(self):
        msgs = [LlmMessage(role=['user', 'assistant'][n % 2], content=f'private {n}') for n in range(12)]
        trace = Trace.for_rows([{'entry_id': str(i)} for i in range(12)], '', None)
        out = compact_history_tiered(msgs, force=True)
        first = trace.record(msgs, out, 'manual')
        self.assertEqual(trace.anchor, '7')
        self.assertEqual(first['counts']['summarized'], 7)
        self.assertEqual(first['counts']['retained'], 5)
        self.assertNotIn('private', json.dumps(first))
        again = out.history + msgs[:2]
        next_out = compact_history_tiered(again, force=True)
        info = trace.record(again, next_out, 'automatic')
        self.assertEqual(trace.anchor, '9')
        self.assertEqual(info['items'][-1]['entry_id'], '9')

    def test_emergency_single_message(self):
        msgs = [LlmMessage(role='user', content='secret' * 3000)]
        out = compact_history_tiered(msgs, emergency=True, context_window=2048)
        event = Trace.for_rows([], '', None).record(msgs, out, 'overflow')
        self.assertEqual(event['counts']['truncated'], 1)
        self.assertLess(event['items'][0]['after'], event['items'][0]['before'])
        self.assertNotIn('secret', json.dumps(event))

    def test_restart_siblings_clear_and_erasure_fence(self):
        with TemporaryDirectory() as tmp:
            store = ContextStore(Path(tmp))
            for leaf in ('a', 'b'):
                ckpt = dict(anchor_entry_id='common', summary_text=leaf)
                store.update('s', lambda old: merge_state(old, ckpt, leaf, [dict(tier='test')]))
            state = ContextStore(Path(tmp)).read('s')
            common = [{'entry_id': 'common'}]
            self.assertEqual(branch_view(state, common), (None, []))
            ck, records = branch_view(state, common + [{'entry_id': 'a'}])
            self.assertEqual(ck['summary_text'], 'a')
            self.assertEqual([r['leaf'] for r in records], ['a'])
            self.assertTrue(store.clear('s', erase=False))
            self.assertFalse(store.read('s')['checkpoints'])
            store.clear('s', erase=True)
            self.assertFalse(store.update('s', lambda _: state))
            self.assertEqual(store.read('s'), {})

    def test_nested_settlement_dedup_and_exception_cleanup(self):
        u = TurnUsage()
        def nested():
            for turn in ('first', 'second', 'second'):
                nested_usage.get().add(turn, LlmUsageRecord(3, 4, 7, 'provider', 'model'))
            raise RuntimeError()
        with self.assertRaises(RuntimeError):
            measured(u, nested)
        self.assertIsNone(nested_usage.get())
        self.assertEqual(u.snapshot(), dict(input=6, output=8, total=14, calls=2))

    def test_pending_ids_and_summary_share_survive_coalescing(self):
        messages = [LlmMessage(role=['user', 'assistant'][i % 2], content=f'text {i}') for i in range(8)]
        trace = Trace.for_rows([], '', None)
        for i in range(len(messages)):
            trace.pending(messages[:i + 1], i)
        outcome = compact_history_tiered(messages, force=True)
        live = trace.record(messages, outcome, 'automatic')
        self.assertTrue(all(item['entry_id'] is None for item in live['items']))
        saved = []
        trace.commit(saved.append, {}, dict(appended_entry_ids=list('abcdefgh'), active_leaf_id='h'), {})
        self.assertEqual(saved[0]['anchor_entry_id'], 'd')
        self.assertEqual([i['entry_id'] for i in saved[0]['events'][0]['items']], list('bcd'))
        budget = compute_context_budget(outcome.history, **trace.summary_budget(outcome.history))
        self.assertEqual(budget.categories, outcome.budget_after.categories)
        self.assertGreater(budget.categories['summary'], 0)
        self.assertGreater(budget.categories['user'], 0)
        self.assertEqual([src.entry for src in trace.sources[0]], [0, 3, 4])

    def test_legacy_unknown_scope_and_erasure_even_when_legacy_unreadable(self):
        self.assertEqual(branch_view({'anchor_entry_id': 'a', 'summary_text': 'sensitive'},
                                     [{'entry_id': 'a'}]), (None, []))
        with TemporaryDirectory() as tmp:
            store = ContextStore(Path(tmp))
            store.legacy.write_text('{')
            self.assertEqual(store.read('s'), {})
            store.update('s', lambda _: dict(records=[], checkpoints=[]))
            with self.assertRaises(OSError):
                store.clear('s', erase=True)
            self.assertFalse(store.update('s', lambda _: {'records': []}))
            self.assertEqual(store.read('s'), {})

    def test_branch_reset_does_not_erase_sibling(self):
        branch = lambda leaf: [{'entry_id': 'root'}, {'entry_id': leaf}]
        state = merge_state({}, dict(anchor_entry_id='root', summary_text='shared'), 'root', [])
        state = merge_state(state, dict(anchor_entry_id='a', cleared=True), 'a', [])
        self.assertIsNone(branch_view(state, branch('a'))[0])
        self.assertEqual(branch_view(state, branch('b'))[0]['summary_text'], 'shared')

    def test_tool_call_names_are_scoped_to_adjacent_assistant(self):
        messages = []
        for name in ('activate_skill', 'sandbox_read_file', 'noop'):
            messages.extend([LlmMessage(role='assistant', content='', tool_calls=(LlmToolCall('same', name, '{}'),)),
                             LlmMessage(role='tool', content='abc', tool_call_id='same')])
        categories = compute_context_budget(messages).categories
        self.assertEqual([categories[k] for k in ('skills', 'files', 'tool')], [13, 13, 13])
