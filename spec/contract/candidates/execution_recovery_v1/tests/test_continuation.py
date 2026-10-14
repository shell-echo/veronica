"""Actual source -> recovery -> authorization -> one BP01 claim transaction."""
import copy
import unittest
import validate_continuation as v
from fixtures import Builder,ef

class Continuation(unittest.TestCase):
    def test_actual_resume_claim_ownership_fence_and_publication(self):
        f=Builder().ready();before=f.m.snapshot()['execution']['execution'];event=f.event();result=f.m.apply(event)
        self.assertEqual(result['path'],'A',result);self.assertTrue(result['fixture_execution_applied']);self.assertTrue(result['continuation_claimed'])
        after=f.m.snapshot()['execution']['execution'];cp=before['runs']['root']['checkpoint']
        self.assertEqual(after['checkpoint_uses'],{cp['id']:event['transition']['execution']['request']['idempotency']})
        self.assertEqual(after['runs']['root']['ownership'],str(int(before['runs']['root']['ownership'])+1))
        self.assertEqual(after['runs']['root']['fencing'],event['recovery']['request']['fencing']);self.assertEqual(after['runs']['root']['phase'],'ready')
        self.assertEqual(len(after['publications']),len(before['publications'])+1);self.assertEqual(len(result['pending_effects']),1)
        for flag in ('operation_authorized','platform_gate','resend_authorized','usage_inferred','terminal_inferred'):self.assertFalse(result[flag])
    def test_handoff_wait_is_preserved_and_resumes_waiting(self):
        f=Builder(waiting='handoff').ready();before=f.m.snapshot()['execution']['execution']['runs']['root']['wait']
        result=f.m.apply(f.event());self.assertEqual(result['path'],'A',result)
        run=f.m.snapshot()['execution']['execution']['runs']['root'];self.assertEqual(run['phase'],'waiting');self.assertEqual(run['wait'],before)
    def test_event_wait_is_not_resolved_by_resume(self):
        f=Builder(waiting=True).ready();before=f.m.snapshot()['execution']['execution']['runs']['root']['wait']
        self.assertEqual(f.m.apply(f.event())['path'],'A');self.assertEqual(f.m.snapshot()['execution']['execution']['runs']['root']['wait'],before)
    def test_before_after_commit_and_historical_retry_after_revocation(self):
        f=Builder().ready();event=f.event();before=f.m.snapshot()
        with self.assertRaises(v.g.r.SimulatedCrash) as error:f.m.apply(event,'before_commit')
        self.assertFalse(error.exception.committed);self.assertEqual(before,f.m.snapshot())
        with self.assertRaises(v.g.r.SimulatedCrash) as error:f.m.apply(event,'after_commit')
        self.assertTrue(error.exception.committed);f.resource_change();after=f.m.snapshot()
        result=f.m.apply(event);self.assertEqual(result['path'],'A');self.assertTrue(result['historical_replay'])
        self.assertFalse(result['fixture_execution_applied']);self.assertFalse(result['continuation_claimed']);self.assertEqual(after,f.m.snapshot())
    def test_current_resource_revocation_denies_unconsumed_claim(self):
        f=Builder().ready();event=f.event();f.resource_change();before=f.m.snapshot()['execution']['execution']
        result=f.m.apply(event);self.assertEqual(result['path'],'B',result);self.assertEqual(before,f.m.snapshot()['execution']['execution'])
        self.assertEqual(len(result['pending_effects']),1)
    def test_changed_source_cut_cannot_return_to_old_qualification(self):
        f=Builder().ready();event=f.event();f.source_change();result=f.m.apply(event);self.assertEqual(result['path'],'B')
        f.m.apply(dict(kind='source',database=f.source['database']));self.assertTrue(f.m.snapshot()['source_failed'])
        retry=f.m.apply(event);self.assertTrue(retry['historical_replay']);self.assertEqual(retry['path'],'B')
    def test_current_authorization_revocation_preserves_checkpoint(self):
        f=Builder().ready();event=f.event()
        revoke=f.a.b.envelope('revoke',subject=f.a.b.root_grant,expected=f.a.b.root_grant)
        f.a.m.apply(dict(kind='authority',owner='authorization',event=revoke))
        result=f.m.apply(event);self.assertEqual(result['path'],'B',result);self.assertEqual(f.m.snapshot()['execution']['execution']['checkpoint_uses'],{})
    def test_approval_use_survives_bp01_denial(self):
        f=Builder(approval=True).ready();event=f.event();event['transition']['execution']['decision']['disposition']='refuse';ef.x.seal_decision(event['transition']['execution'])
        result=f.m.apply(event);self.assertEqual(result['path'],'B',result);self.assertEqual(f.m.snapshot()['execution']['execution']['checkpoint_uses'],{})
        self.assertTrue(any(r['ref']['kind']=='approval-reservation' and r['payload']['status']=='consumed' for r in f.m.snapshot()['execution']['authority']['records']))
    def test_audit_is_separate_and_cannot_turn_b_into_a(self):
        f=Builder().ready();event=f.event();event['cut']['resource_digest']=v.c.digest('stale')
        self.assertEqual(f.m.apply(event)['path'],'B');before=f.m.snapshot()['execution']['execution']
        audit=dict(kind='audit',id='denial-audit',application=event['transition']['execution']['request']['idempotency'])
        f.m.apply(audit);f.m.apply(audit);self.assertEqual(before,f.m.snapshot()['execution']['execution'])
    def test_restore_complete_owner_journals_and_detached_results(self):
        f=Builder().ready();result=f.m.apply(f.event());before=f.m.snapshot();self.assertEqual(f.restore().snapshot(),before)
        result['successors'].clear();result['pending_effects'].clear();exposed=f.m.snapshot();exposed['execution']['execution']['checkpoint_uses'].clear()
        self.assertEqual(before,f.m.snapshot())
    def test_new_identity_cannot_claim_old_checkpoint_again(self):
        f=Builder().ready();event=f.event();self.assertEqual(f.m.apply(event)['path'],'A');before=f.m.snapshot()['execution']['execution']
        other=copy.deepcopy(event);q=other['transition']['execution']['request'];q['idempotency']='second-continuation'
        envelope=ef.x.oracle(q);other['transition']['execution']=envelope
        self.assertEqual(f.m.apply(other)['path'],'B');self.assertEqual(before,f.m.snapshot()['execution']['execution'])
    def test_resume_cannot_bypass_current_seam_via_ct58_event(self):
        f=Builder().ready()
        with self.assertRaises(v.ERRORS):f.m.apply(dict(kind='execution',event=f.a.transition()))
