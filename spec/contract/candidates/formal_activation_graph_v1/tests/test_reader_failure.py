"""Fast failure-boundary vectors; synthetic proposal is never a live proof.

These use genuine empty owners and their actual missing-proof readers. Only
observation encoding is faulted after a fresh unknown read. The actual disabled
Module plus malformed target proof is covered by test_consumption separately.
"""
import copy
import unittest
from unittest.mock import patch

import graph as v
import upstream


class ReaderFailureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.builder=upstream.formal_fixture.Builder(owner_id=v.a.owner_id('exception-vector'))

    def owner(self,kind):
        builder=copy.deepcopy(self.builder)
        if kind=='admission':
            owner=v.a.Model(builder.config,'fixture')
            return owner,builder.envelope(),dict(freeze=None,module=None),v.a
        if kind=='lifecycle':
            owner=v.l.Model('module',builder.mod.cfg,seed=builder.mod.m.history())
            q=builder.mod.envelope('begin',dict(operation='install',target=builder.mod.binding(),old=None,rollback_target=None,old_installation=None))
            return owner,q,dict(formal=None,module=None),v.l
        config=copy.deepcopy(builder.config);config['owner_id']=v.owner_id('exception-vector')
        owner=v.Model(config);builder.config=config;builder.model=owner.native()
        leaf=builder.member('leaf',package=upstream.formal_fixture.ext('module-package','leaf'))
        root=builder.member('root',package=upstream.formal_fixture.ext('module-package','root'))
        root['dependencies']=[leaf['package']]
        proposal=builder.proposal_row(members=[leaf,root])
        q=builder.envelope('assemble',data=dict(proposal=proposal,previous=None),module=None)
        return owner,q,dict(members=[]),v

    def check_boundary(self,kind):
        for entry in ('observe','apply'):
            for error in (KeyError('reader-vector'),TypeError('reader-vector'),OSError('reader-vector')):
                with self.subTest(owner=kind,entry=entry,error=type(error).__name__):
                    owner,q,kwargs,api=self.owner(kind);actual=api.Model._read;statuses=[]
                    def reading(model,*args,**options):
                        result=actual(model,*args,**options)
                        statuses.append(result.get('status',result.get('module_status')))
                        return result
                    target=api.Model if kind=='graph' else api
                    with patch.object(api.Model,'_read',reading),patch.object(target,'_observation',side_effect=error):
                        with self.assertRaises(type(error)) as caught:
                            if entry=='observe':owner.observe(q,**kwargs)
                            else:owner.apply(q,v.c.record('vector','missing',{})['ref'],**kwargs)
                    self.assertIs(caught.exception,error)
                    self.assertIn('unknown',statuses)
                    self.assertTrue(owner._closed)
                    history=owner.history();self.assertEqual(history[-1],dict(kind='closed',now=q['request']['now'],reason='current-proof'))
                    if kind=='admission':restored=api.Model(owner.config['native'],owner.config['purpose'],history)
                    elif kind=='lifecycle':restored=api.Model('module',owner.config['native'],owner.config['seed'],history)
                    else:restored=api.Model(owner.config['native'],history)
                    self.assertTrue(restored._closed)
                    self.assertEqual(restored.snapshot(),owner.snapshot())
                    with self.assertRaises(api.ERRORS) as retry:restored.observe(q,**kwargs)
                    self.assertEqual(retry.exception.code,'owner-closed')

    def test_admission_ordinary_encoding_failure_closes_and_rethrows(self):self.check_boundary('admission')
    def test_lifecycle_ordinary_encoding_failure_closes_and_rethrows(self):self.check_boundary('lifecycle')
    def test_graph_ordinary_encoding_failure_closes_and_rethrows(self):self.check_boundary('graph')

    def test_base_exception_does_not_enter_ordinary_closure(self):
        for kind in ('admission','lifecycle','graph'):
            with self.subTest(owner=kind):
                owner,q,kwargs,api=self.owner(kind)
                with patch.object(api.Model,'_read',side_effect=KeyboardInterrupt('interrupt-vector')):
                    with self.assertRaises(KeyboardInterrupt):owner.observe(q,**kwargs)
                self.assertFalse(owner._closed)
                self.assertEqual(owner.history(),[])


if __name__=='__main__':unittest.main()
