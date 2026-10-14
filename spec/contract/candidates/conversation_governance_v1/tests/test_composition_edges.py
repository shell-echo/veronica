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


if __name__=='__main__':unittest.main()
