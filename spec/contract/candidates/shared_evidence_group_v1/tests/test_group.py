"""Cheap real native two-Module seam; no Kernel Pair is constructed here."""
import copy
import unittest
from unittest.mock import patch
import group as v
from native_group_fixture import NativePair

class GroupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native=NativePair();cls.native.build()
    @classmethod
    def tearDownClass(cls):cls.native.doCleanups()
    def consume(self,index=0,**changes):
        row=self.native.members[index]
        return self.native.adapters[index].consume(changes.get('receipt',row['receipt']),changes.get('now',2),
            changes.get('sources',self.native.sources),**changes.get('live',row['live']))
    def rejects(self,call,code=None):
        with self.assertRaises(v.g.Rejection) as error:call()
        if code is not None:self.assertEqual(error.exception.code,code)
    def test_00_both_native_members_and_aggregate_consume(self):
        n=self.native;policy=n.evidence[0].policy.model;before=copy.deepcopy(policy.history())
        self.assertIs(policy,n.evidence[1].policy.model)
        for index in range(2):
            result=self.consume(index);self.assertEqual(result['status'],'passed')
            self.assertEqual(result['result'],n.members[index]['model']._result)
            for name,value in v.g.NO_GRANTS.items():self.assertEqual(result[name],value)
        self.assertEqual(n.aggregate_adapter.consume(n.aggregate_receipt,2,n.aggregate_sources,**n.aggregate_live)['status'],'passed')
        self.assertEqual(policy.history(),before)
    def test_missing_extra_and_substituted_sources(self):
        sources=self.native.sources
        self.rejects(lambda:self.consume(sources={next(iter(sources)):next(iter(sources.values()))}),'group-exact-source-set')
        wrong=dict(sources);first=next(iter(wrong));wrong['wrong']=wrong.pop(first)
        self.rejects(lambda:self.consume(sources=wrong),'group-missing-evidence')
    def test_forked_or_shorter_owner_rejected(self):
        sources=copy.copy(self.native.sources);label=next(iter(sources));source=dict(sources[label]);original=source['policy_model']
        for history in (original.history(),original.history()[:-1]):
            fork=type(original)(original.config,history)
            source=dict(source,policy_model=fork);sources[label]=source
            self.rejects(lambda:self.consume(sources=sources),'group-single-policy-owner')
    def test_wrong_tick_and_old_receipts(self):
        self.rejects(lambda:self.consume(now=3))
        self.rejects(lambda:self.consume(receipt=None),'group-member-consumption-binding')
        sources=copy.copy(self.native.sources);label=next(iter(sources))
        sources[label]=dict(sources[label],policy_receipt=None)
        self.rejects(lambda:self.consume(sources=sources))
    def test_partial_or_inflated_inspection(self):
        for extra in ([],self.native.sources[next(iter(self.native.sources))]['inspection_extra'][:-1]):
            sources={label:dict(source,inspection_extra=extra) for label,source in self.native.sources.items()}
            self.rejects(lambda:self.consume(sources=sources))
    def test_other_member_access_loss(self):
        second=self.native.evidence[1]
        with patch.object(second,'access_state','denied'):
            self.rejects(self.consume)
    def test_other_member_revocation(self):
        second=self.native.evidence[1];policy=second.policy;original=policy.model
        revoked=type(original)(original.config,original.history())
        # A revoked clone is rejected even before its history could hide the owner.
        sources={label:dict(source,policy_model=revoked) for label,source in self.native.sources.items()}
        self.rejects(lambda:self.consume(sources=sources),'group-single-policy-owner')
        with patch.object(original,'_revoked',True):self.rejects(self.consume)
    def test_exact_member_live_and_group_binding(self):
        self.rejects(lambda:self.consume(live=self.native.members[1]['live']),'group-member-consumption-binding')
        with patch.object(self.native.group,'members',self.native.members[:1]):self.rejects(self.consume)
    def test_no_cached_positive_after_other_frame_key_loss(self):
        self.assertEqual(self.consume()['status'],'passed')
        with patch.object(self.native.evidence[1],'key_state','revoked'):self.rejects(self.consume)
        self.assertEqual(self.consume()['status'],'passed')

    def test_z_actual_single_owner_revocation_retains_complete_log(self):
        n=self.native;policy=n.evidence[0].policy;before=copy.deepcopy(policy.model.history())
        before_cuts=n.group.cuts()
        result=policy.apply('revoke',now=2)
        self.assertTrue(result['applied']);self.assertIsNone(policy.model.current_policy())
        self.assertEqual(policy.model.history()[:len(before)],before)
        self.assertEqual(len(policy.model.history()),len(before)+1)
        self.assertIs(n.evidence[1].policy.model,policy.model)
        after_cuts=n.group.cuts()
        label=next(name for name in before_cuts if name.startswith('policy:'))
        self.assertEqual(after_cuts[label]['journal'][:-1],before_cuts[label]['journal'])
        self.rejects(lambda:self.consume(0));self.rejects(lambda:self.consume(1))
        self.rejects(lambda:n.aggregate_adapter.consume(n.aggregate_receipt,2,n.aggregate_sources,**n.aggregate_live))

    def test_cross_member_shorter_fork_and_later_rollback(self):
        policy=self.native.evidence[0].policy.model
        def cut(history):return dict(config=v.digest(policy.config),journal=[v.digest(row) for row in history])
        label='policy:'+v.digest({name:policy.config[name] for name in ('gate','scope','purpose')})
        original=cut(policy.history());shorter=cut(policy.history()[:-1])
        fork=copy.deepcopy(original);fork['journal'][-1]=v.digest('forked actual slot')
        first={label:original};same={'group:'+label:copy.deepcopy(original)}
        known=v.policy_knowledge([first,same]);self.assertEqual(known,first)
        for bad in (shorter,fork):
            self.rejects(lambda:v.policy_knowledge([first,{label:bad}]),'group-shared-policy-cut')
            self.rejects(lambda:v.policy_knowledge([{label:bad}],known),'group-policy-rollback')
        self.assertEqual(v.policy_knowledge([],known),known)

    def test_native_gate_owner_slot_conflict_rejected(self):
        first,second=self.native.members
        with patch.dict(second['model'].config,owner_id=first['model'].config['owner_id']):
            self.rejects(self.consume,'group-distinct-gate-owners')


class ConclusiveFailureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native=NativePair();cls.native.negative=True;cls.native.build()
    @classmethod
    def tearDownClass(cls):cls.native.doCleanups()
    def consume(self,index):
        n=self.native;row=n.members[index]
        return n.adapters[index].consume(row['receipt'],2,n.sources,**row['live'])
    def test_00_conclusive_failure_keeps_each_native_member_result(self):
        n=self.native;before=[copy.deepcopy(row['model'].resolve(row['model']._result)) for row in n.members]
        self.assertEqual(self.consume(0)['status'],'failed')
        self.assertEqual(self.consume(1)['status'],'passed')
        for index,row in enumerate(n.members):
            self.assertEqual(self.consume(index)['result'],before[index]['ref'])
            self.assertEqual(row['model'].resolve(row['model']._result),before[index])
        self.assertEqual(n.aggregate_adapter.consume(n.aggregate_receipt,2,n.aggregate_sources,**n.aggregate_live)['status'],'failed')
    def test_z_actual_unknown_inspection_dominates_failed_member(self):
        n=self.native;before=[copy.deepcopy(row['model'].resolve(row['model']._result)) for row in n.members]
        gate=n.evidence[1].gate
        inspected=gate.apply('inspect',now=2,cut_state='unknown')
        self.assertEqual(inspected['status'],'unresolved')
        n.members[1]['receipt']=inspected['receipt']
        for index,row in enumerate(n.members):
            self.assertEqual(self.consume(index)['status'],'unresolved')
            self.assertEqual(row['model'].resolve(row['model']._result),before[index])
