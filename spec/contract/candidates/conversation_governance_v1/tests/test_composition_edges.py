"""Additional adapter boundaries, independent from owner predicate tests."""
import copy
import unittest

import validate_governance as g
from fixtures import Builder


class CompositionEdges(unittest.TestCase):
    def test_share_cannot_omit_an_owned_branch(self):
        b=Builder('conversation.share');seed=copy.deepcopy(b.seed)
        branch=next(r['payload'] for r in seed['records'] if r['ref']['kind']=='branch')
        extra=g.c.record('branch','second-owned-branch',dict(branch,turns=[]))
        seed['records'].append(extra);seed['current'].append(extra['ref'])
        b.m=g.Model(seed,b.scope,b.actor,b.owner.d.source,b.owner.d.bootstrap,history=b.m.history())
        b.observe();before=b.m._bp.snapshot();result=b.m.apply(b.event())
        self.assertEqual((result['disposition'],result['reason']),('unresolved','branch-inventory'))
        self.assertEqual(before,b.m._bp.snapshot());self.assertIsNone(result['source'])

    def test_stale_branch_compare_discards_new_governance_receipts(self):
        b=Builder('conversation.append');b.observe();event=b.event();first=b.m.apply(event)
        self.assertEqual(first['disposition'],'applied')
        # Both clients started from the same branch; the loser has a new action ID.
        b.native.request['idempotency']='competing-append'
        b.native.request['turn_id']='competing-turn'
        b.native.request['messages'][0]['id']='competing-message'
        event=b.event();before=(b.m._bp.snapshot(),b.m._owner.snapshot())
        result=b.m.apply(event)
        self.assertEqual((result['disposition'],result['reason']),('unresolved','bp01-current-conflict'))
        self.assertEqual((b.m._bp.snapshot(),b.m._owner.snapshot()),before)

    def test_old_payload_identity_cannot_change_on_apply_or_query(self):
        b=Builder();b.observe();event=b.event();b.m.apply(event)
        b.native.request['purpose']='changed-purpose';changed=b.event()
        before=(b.m.snapshot(),b.m.history())
        for operation in (b.m.apply,b.m.check_read):
            with self.assertRaises(g.Rejection) as caught:operation(changed)
            self.assertEqual(caught.exception.code,'idempotency-conflict')
            self.assertEqual((b.m.snapshot(),b.m.history()),before)

    def test_recovery_rejects_duplicate_owner_events(self):
        b=Builder();history=b.m.history();history.append(copy.deepcopy(history[0]))
        with self.assertRaises(g.Rejection) as caught:
            g.Model(b.seed,b.scope,b.actor,b.owner.d.source,b.owner.d.bootstrap,history=history)
        self.assertEqual(caught.exception.code,'duplicate-history-event')

    def test_existing_seed_application_identity_is_not_new_work(self):
        b=Builder('conversation.append');e=b.native.envelope()
        first=g.v.Model(b.seed).apply(e);b.native.accept(e,first)
        seed=b.native.database()
        b.m=g.Model(seed,b.scope,b.actor,b.owner.d.source,b.owner.d.bootstrap,history=b.m.history())
        b.native.request.update(branch=first['source'],turn_id='another-turn')
        b.native.request['messages'][0]['id']='another-message'
        # Retain the original application's ID, with a different fresh payload.
        from fixtures import native_fixture
        raw=native_fixture.fresh_proofs(b.native.envelope(),'seed-retry')
        b.native.envelope=lambda:copy.deepcopy(raw)
        b.observe();event=b.event();before=(b.m.snapshot(),b.m.history())
        with self.assertRaises(g.Rejection) as caught:b.m.apply(event)
        self.assertEqual(caught.exception.code,'seed-application-reuse')
        self.assertEqual((b.m.snapshot(),b.m.history()),before)

    def test_memory_write_destination_is_the_actual_origin_session(self):
        for op in ('memory.store','memory.merge'):
            with self.subTest(op=op):
                b=Builder(op,destination=g.project_ref('session','different-write-destination'))
                b.observe();before=(b.m._bp.snapshot(),b.m._owner.snapshot())
                result=b.m.apply(b.event())
                self.assertEqual((result['disposition'],result.get('reason')),('unresolved','destination-session'))
                self.assertEqual((b.m._bp.snapshot(),b.m._owner.snapshot()),before)

    def test_repeated_message_content_has_one_exact_classified_source(self):
        from fixtures import native_fixture
        native=native_fixture.fixture('conversation.append')
        native.request['messages'].append(dict(native.request['messages'][0],id='repeated-content-message'))
        envelope=native.envelope();planned=g.v.Model(native.database()).apply(envelope)
        _,_,sources,cut=g.source_description(envelope,planned)
        self.assertEqual(len([r for r in planned['records'] if r['ref']['kind']=='message']),2)
        self.assertEqual(sources,[native.request['messages'][0]['content']])
        self.assertEqual(cut,g.source_cut(envelope['request'],sources))


if __name__=='__main__':unittest.main()
