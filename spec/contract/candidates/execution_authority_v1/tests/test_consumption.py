import copy
import unittest
import fixtures as f
v=f.v


class ConsumptionTests(unittest.TestCase):
    def test_continuation_classes(self):
        for op,phase,kw in [('run.activate','ready',{}),('run.continue-wait','waiting',{}),
            ('run.record-progress','running',{}),('run.record-progress','waiting',{}),('run.resume','suspended',{}),
            ('run.spawn','running',{'run':'child','peer':'root','children':False}),
            ('run.handoff','running',{'children':True,'peer':'child'})]:
            with self.subTest(op=op,phase=phase):
                b=f.Builder(op,phase,**kw)
                self.assertEqual(b.authorize()['authorization']['outcome'],'authorized')
                result=b.m.apply(b.transition())
                self.assertEqual(result['path'],'A',result)
                self.assertTrue(result['fixture_execution_applied']);self.assertFalse(result['operation_authorized'])

    def test_control_pause_and_cancel(self):
        for op,phase,data in [('run.request-suspend','running',None),('wo.request-cancel','running',None),
                              ('run.request-stop','suspended',{'reason':'cancel'}),('run.record-drain','stopping',{'reason':'cancel'})]:
            with self.subTest(op=op):
                b=f.Builder(op,phase,mode='control',data=data);b.authorize()
                result=b.m.apply(b.transition());self.assertEqual(result['path'],'A',result)
                self.assertTrue(b.m.snapshot()['authority']['sequences'])

    def test_intervention_pause_and_cancel(self):
        for op in ('run.request-suspend','wo.request-cancel'):
            b=f.Builder(op,'running',mode='intervention');b.authorize()
            result=b.m.apply(b.transition());self.assertEqual(result['path'],'A',result)

    def test_pure_convergence(self):
        for op,phase in [('run.await','running'),('run.confirm-suspend','suspending'),('run.record-drain','stopping'),
                         ('run.request-stop','running'),('wo.begin-termination','running'),
                         ('wo.record-convergence','stopping'),('run.close','stopping'),('wo.close','closed')]:
            with self.subTest(op=op):
                b=f.Builder(op,phase)
                result=b.m.apply(b.transition());self.assertEqual(result['path'],'A',result)

    def test_protective_suspend_needs_no_new_business_authority(self):
        b=f.Builder('run.request-suspend','running',mode='protective')
        event=b.transition();self.assertIsNone(event['decision']);self.assertIsNone(event['database'])
        result=b.m.apply(event);self.assertEqual(result['path'],'A',result)
        self.assertFalse(result['operation_authorized'])

    def test_replay_and_recovery(self):
        b=f.Builder();b.authorize();event=b.transition();b.m.apply(event)
        before=b.m.snapshot();history=b.m.history()
        self.assertTrue(b.m.apply(event)['historical_replay']);self.assertEqual(before,b.m.snapshot())
        self.assertEqual(history,b.m.history());self.assertEqual(b.recover().snapshot(),before)

    def test_stable_grant_anchor_consumes_actual_new_projection(self):
        b=f.Builder('run.continue-wait','running',preceding='run.await')
        old=b.b.body(b.b.root)
        self.assertEqual(old['state'],'running')
        self.assertEqual(b.m.snapshot()['execution']['runs']['root']['phase'],'waiting')
        current=next(r for r in b.b.current if f.c.slot(r)==f.c.slot(b.b.root))
        self.assertNotEqual(current,b.b.root)
        self.assertEqual(b.authorize()['authorization']['outcome'],'authorized')
        result=b.m.apply(b.transition());self.assertEqual(result['path'],'A',result)
        self.assertEqual(b.recover().snapshot(),b.m.snapshot())

    def test_current_projection_expiry_and_unknown_fail_closed(self):
        for change in ({'expires_at':9},{'state':'unknown'}):
            b=f.Builder();b.authorize();b.b.advance(b.b.root,**change)
            before=b.m.snapshot()['execution'];result=b.m.apply(b.transition())
            self.assertEqual(result['path'],'B');self.assertEqual(before,b.m.snapshot()['execution'])

    def test_expected_current_failure_does_not_claim_control_sequence(self):
        b=f.Builder('run.request-suspend','running',mode='control');b.authorize()
        pure=f.x.oracle(f.normalize(f.x.request(b.m._machine,'run.await')))
        result=b.m.apply(dict(kind='transition',execution=pure,database=None,decision=None,command=None,now=b.b.now))
        self.assertEqual(result['path'],'A',result);b.refresh_projections()
        before=b.m.snapshot()['execution'];result=b.m.apply(b.transition())
        self.assertEqual(result['path'],'B',result)
        self.assertEqual(before,b.m.snapshot()['execution'])
        self.assertEqual(b.m.snapshot()['authority']['sequences'],{})

    def test_detached_outputs_and_journal(self):
        b=f.Builder();b.authorize();event=b.transition();result=b.m.apply(event)
        before=b.m.snapshot();history=b.m.history()
        result['successors'].clear();event['execution']['request']['data'].clear()
        exposed=b.m.snapshot();exposed['authority']['records'].clear()
        exposed_history=b.m.history();exposed_history.clear()
        self.assertEqual(before,b.m.snapshot());self.assertEqual(history,b.m.history())

    def test_missing_authority_and_forged_boolean(self):
        b=f.Builder();event=b.transition();before=b.m.snapshot()['execution']
        result=b.m.apply(event);self.assertEqual(result['path'],'B')
        self.assertEqual(before,b.m.snapshot()['execution'])
        b=f.Builder();b.authorize();event=b.transition()
        event['execution']=f.x.oracle(b.request)
        result=b.m.apply(event);self.assertEqual(result['path'],'B');self.assertIn('managed-proof',result['code'])

    def test_approval_remains_consumed_after_bp01_denial(self):
        b=f.Builder('run.request-suspend','running',approval=True)
        b.authorize();event=b.transition()
        # The exact authorization remains correct; BP01 decision itself denies.
        event['execution']['decision']['disposition']='refuse';f.x.seal_decision(event['execution'])
        before=b.m.snapshot()['execution']; result=b.m.apply(event)
        self.assertEqual(result['path'],'B');self.assertEqual(b.m.snapshot()['execution'],before)
        records=b.m.snapshot()['authority']['records']
        self.assertTrue(any(r['ref']['kind']=='approval-reservation' and r['payload']['status']=='consumed' for r in records))
        self.assertEqual(b.m.snapshot()['authority']['sequences'],{})
        with self.assertRaises(v.Rejection):b.act('release')

    def test_invalid_decision_before_missing_authority_is_atomic(self):
        b=f.Builder();event=b.transition()
        event['execution']['decision']['ref']['digest']=f.c.digest('invalid-decision')
        before=b.m.snapshot();history=b.m.history()
        with self.assertRaises((v.Rejection,v.e.Rejection)):b.m.apply(event)
        self.assertEqual(before,b.m.snapshot());self.assertEqual(history,b.m.history())

    def test_prior_execution_is_historical_not_a_new_application(self):
        b=f.Builder('run.continue-wait','waiting');old=copy.deepcopy(b.execution_history[-1])
        event=dict(kind='transition',execution=old,database=None,decision=None,command=None,now=b.b.now)
        before=b.m.snapshot();history=b.m.history();result=b.m.apply(event)
        self.assertTrue(result['historical_replay']);self.assertFalse(result['fixture_execution_applied'])
        self.assertEqual(before,b.m.snapshot());self.assertEqual(history,b.m.history())

    def test_audit_and_authority_replay_do_not_append_or_roll_back_time(self):
        b=f.Builder();event=b.transition();event['now']=11;b.m.apply(event)
        audit=dict(kind='audit',id='audit',application=b.request['idempotency']);b.m.apply(audit)
        before=b.m.snapshot();history=b.m.history()
        for retry in (audit,history[0]):
            result=b.m.apply(retry);self.assertTrue(result['historical_replay'])
            self.assertEqual(before,b.m.snapshot());self.assertEqual(history,b.m.history())
        for bad in (None,[],{},7,''):
            with self.subTest(identity=bad):
                with self.assertRaises(v.Rejection):b.m.apply(dict(audit,id=bad))
                self.assertEqual(before,b.m.snapshot())

    def test_full_history_allows_replay_but_not_new_events(self):
        b=f.Builder();event=b.transition();b.m.apply(event)
        while len(b.m.history())<64:
            audit=dict(kind='audit',id='audit-'+str(len(b.m.history())),application=b.request['idempotency'])
            b.m.apply(audit)
        before=b.m.snapshot();history=b.m.history()
        for retry in (event,audit,history[0]):
            self.assertTrue(b.m.apply(retry)['historical_replay'])
            self.assertEqual(before,b.m.snapshot());self.assertEqual(history,b.m.history())
        with self.assertRaises(v.Rejection):b.m.apply(dict(audit,id='new-audit'))
        self.assertEqual(before,b.m.snapshot())

    def test_denied_decision_identity_cannot_be_rebound(self):
        b=f.Builder();event=b.transition();b.m.apply(event)
        other=copy.deepcopy(event);other['execution']['request']['idempotency']+='-other'
        decision=other['execution']['decision'];decision['request_digest']=v.e.digest(other['execution']['request'])
        f.x.seal_decision(other['execution'])
        before=b.m.snapshot()
        with self.assertRaises((v.Rejection,v.e.Rejection)):b.m.apply(other)
        self.assertEqual(before,b.m.snapshot())


if __name__=='__main__':unittest.main()
