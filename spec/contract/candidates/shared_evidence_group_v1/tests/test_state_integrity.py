"""Cheap complete-owner integrity checks; never constructs the actual Kernel Pair."""
import copy
import unittest
from unittest.mock import patch

import admission as a
import upstream


class StateIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builder=upstream.formal_fixture.Builder(owner_id=a.owner_id('integrity-vector'))

    def owner(self):return a.Model(self.builder.config,'fixture')

    def test_exact_types_fields_keys_order_and_nested_mutation(self):
        vectors=[None,False,0,True,1,'1',[],(),{},['tuple',[]],
                 {1:'a'},{'1':'a'},{('head','1'):{'journal':[None,True,7]}}]
        for left in vectors:
            for right in vectors:
                self.assertEqual(a.f.same(left,right),a.state(left)==a.state(right))
        view={'a':{('result','1'):{'journal':['first','second']}},'b':False}
        before=copy.deepcopy(view)
        self.assertTrue(a.f.same(before,dict(reversed(list(view.items())))))
        view['a'][('result','1')]['journal'][1]='changed'
        self.assertFalse(a.f.same(before,view))
        self.assertEqual(before['a'][('result','1')]['journal'],['first','second'])

    def test_unknown_state_rejected_before_custom_equality_or_repr(self):
        class Unknown:
            def __eq__(self,other):raise AssertionError('unknown equality must not execute')
            def __repr__(self):raise AssertionError('unknown repr must not execute')
        cycle=[];cycle.append(cycle)
        for value in (1.5,Unknown(),{frozenset({1}):'bad'},cycle):
            for detached in (False,True):
                owner=self.owner();target=owner._owner if detached else owner
                if detached:target._proofs['invalid']=value
                else:target._observations['invalid']=value
                with self.subTest(detached=detached,value_type=type(value).__name__),self.assertRaises(a.ERRORS):
                    target._integrity()
        owner=self.owner();owner._owner._now=True
        with self.assertRaises(a.ERRORS) as caught:owner._owner._integrity()
        self.assertEqual(caught.exception.code,'native-owner-integrity')

    def test_constructor_checks_budget_result_and_closed_replay_mode(self):
        with patch.object(a.bounds,'within_state',return_value=False):
            with self.assertRaises(a.ERRORS) as caught:self.owner()
        self.assertEqual(caught.exception.code,'state-limit')
        event=dict(kind='closed',now=1,reason='capacity');actual=a.bounds.within_state;modes=[]
        def checked(value,closing=False):
            modes.append(closing);return actual(value,closing)
        with patch.object(a.bounds,'within_state',side_effect=checked):
            owner=self.owner();self.assertFalse(modes[-1])
            restored=a.Model(owner.config['native'],owner.config['purpose'],[event])
            self.assertTrue(modes[-1])
        self.assertTrue(restored._closed)
        self.assertEqual(restored.history(),[event])
        self.assertEqual(a.Model(owner.config['native'],owner.config['purpose'],restored.history()).snapshot(),restored.snapshot())

    def test_apply_rejects_nested_original_owner_mutation_after_staging(self):
        owner=self.owner();builder=copy.deepcopy(self.builder);builder.model=owner._owner
        envelope=builder.envelope();observed=owner.observe(envelope)
        original=a.Model._push;mutations=[]
        def staging(model,event):
            result=original(model,event)
            if model is not owner and event['kind']=='admission' and not mutations:
                owner._events[0]['proof']['payload']['proof']['issues'].append('nested-race')
                mutations.append('nested-race')
            return result
        with patch.object(a.Model,'_push',staging):
            with self.assertRaises(a.ERRORS) as caught:owner.apply(envelope,observed['ref'])
        self.assertEqual(caught.exception.code,'admission-owner-race')
        self.assertEqual(mutations,['nested-race'])
        self.assertEqual(len(owner._events),1)
        self.assertFalse(owner._applications)


if __name__=='__main__':unittest.main()
