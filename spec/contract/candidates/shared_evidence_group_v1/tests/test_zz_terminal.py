"""Terminal real-owner failure transition; executes after all shared Pair readers."""
import copy
import sys
import unittest
import graph as v
import group
import fixture
from evidence_fixture import EvidenceBuilder
from test_budget import nodes


class SuccessorEvidence(EvidenceBuilder):
    """New evidence bytes/path/revision, same real policy and Gate owners."""
    def __init__(self,original,path):
        self.__dict__=copy.copy(original.__dict__)
        for name in ('data','artifacts','rule_bindings','keys','roles','protected'):
            setattr(self,name,copy.deepcopy(getattr(original,name)))
        self.path=path;self.path.mkdir();(self.path/'artifacts').mkdir()
        self.access_calls=[];self.resolver_calls=[]
        self.verifier=v.a.trust.HMACVerifier(self.key_provider)
        self.access=v.a.trust.ProtectedAccess(self.authorize,self.rule)
        row=self.artifacts[0];payload=copy.deepcopy(row['payload'])
        payload['obligation']['verdict']='failed'
        self.artifacts[0]=v.a.trust.record(row['ref']['kind'],row['ref']['owner'],row['ref']['id'],payload,'2')
        self.assemble()

    def assemble(self):
        t=v.a.trust;items=[]
        for row in self.artifacts:
            data=t.canonical(row);body=row['payload']
            items.append(dict(evidence=row['ref'],obligation=body['obligation']['id'],role=body['role'],
                digest=t.s.digest_bytes(data),length=len(data),representation=body['representation']))
        old=self.manifest
        payload=copy.deepcopy(old['payload']);payload['items']=t.ordered(items)
        self.manifest=t.record('evidence-manifest',old['ref']['owner'],old['ref']['id'],payload,'2')
        entries=[];by_ref={t.digest(row['ref']):row for row in self.artifacts}
        for i,item in enumerate(payload['items']):
            row=by_ref[t.digest(item['evidence'])]
            entries.append(dict(evidence=row['ref'],mode='local',path='artifacts/%03d.json'%i,protected=None,
                authentication=self.sign(row,'evaluator' if row['payload']['role']=='evaluator' else 'collector')))
        old=self.bundle
        self.bundle=t.record('evidence-bundle',old['ref']['owner'],old['ref']['id'],dict(manifest=self.manifest['ref'],entries=entries),'2')
        self.write()


def measure(label,value):
    data=v.a.raw(value);pending=[(value,0)];nodes=0;depth=0
    while pending:
        item,level=pending.pop();nodes+=1;depth=max(depth,level)
        if type(item) is dict:
            pending.extend((key,level+1) for key in item)
            pending.extend((child,level+1) for child in item.values())
        elif type(item) is list:pending.extend((child,level+1) for child in item)
    print('ct73 actual budget %s bytes=%d nodes=%d depth=%d'%(label,len(data),nodes,depth),file=sys.stderr,flush=True)


def measure_owner(test,label,owner):
    view=owner._view();logical=nodes(view)
    print('ct73 actual budget %s logical-nodes=%d'%(label,logical),file=sys.stderr,flush=True)
    for name,encoded in (('integrity',v.a.state(view)),('capacity',v.a.bounds.budget_state(view))):
        # Measurement only: do not feed an over-budget integrity representation
        # through a bounded codec or replace any owner admission predicate.
        data=v.c.common.rfc8785.dumps(encoded)
        print('ct73 actual budget %s %s bytes=%d nodes=%d'%(label,name,len(data),nodes(encoded)),file=sys.stderr,flush=True)
    test.assertGreaterEqual(nodes(v.a.bounds.budget_state(view)),logical)
    test.assertLessEqual(logical,180000)
    test.assertTrue(v.a.bounds.within_state(view))


class TerminalTransitionTests(unittest.TestCase):
    def test_real_failed_gate_denies_own_formal_and_stops_old_current_set(self):
        pair=fixture.shared().pair;root=pair.root.formal;leaf=pair.leaf.formal
        h=fixture.Harness(pair);_,_,current=h.enact();self.assertTrue(current['fixture_current'])
        measure('current-set-history',h.model.history())
        measure('root-formal-history',root.model.history())
        measure('leaf-formal-history',leaf.model.history())
        measure_owner(self,'root-before-successor',root.model)
        old_admission=copy.deepcopy(root.model.resolve(pair.root.admission))
        native=root.module_adapter.model;old_result=copy.deepcopy(native.resolve(native._result))
        before=native.history();old_policy=copy.deepcopy(root.module_evidence.policy.model.history())
        old_files={str(path.relative_to(root.module_evidence.path)):path.read_bytes()
                   for path in root.module_evidence.path.rglob('*') if path.is_file()}
        evidence=SuccessorEvidence(root.module_evidence,root.root/'terminal-evidence-successor')
        self.assertIs(evidence.policy.model,root.module_evidence.policy.model)
        evidence.ready(now=pair.now)
        adapter=v.a.trust.GateAdapter(native)
        sources={evidence.manifest['ref']['digest']:evidence.source()}
        replaced=adapter.apply(evidence.gate.envelope('replace',data=evidence.data,now=pair.now),sources,**root.module_live)
        self.assertTrue(replaced['applied']);self.assertEqual(replaced['status'],'failed')
        checked=adapter.apply(evidence.gate.envelope('inspect',now=pair.now),sources,**root.module_live)
        self.assertEqual(checked['status'],'failed')
        self.assertEqual(native.history()[:len(before)],before)
        self.assertEqual(native.resolve(old_result['ref']),old_result)
        self.assertEqual(old_files,{str(path.relative_to(root.module_evidence.path)):path.read_bytes()
                                   for path in root.module_evidence.path.rglob('*') if path.is_file()})
        root.module_evidence=evidence;root.module_receipt=checked['receipt']
        rows=(leaf,root);extra=v.a.trust.source_refs(dict(frames=[v.a.trust.evidence_sources(
            row.module_evidence.manifest,row.module_evidence.bundle,row.module_evidence.artifacts) for row in rows]))
        receipt=evidence.policy.inspect(extra=extra,now=pair.now)['assessment'];sources={}
        for row in rows:
            row.module_evidence.receipt=receipt
            source=dict(row.module_evidence.source(),inspection_extra=extra)
            self.assertEqual(v.a.trust.verify_evidence(data=row.module_adapter.model._data,now=pair.now,**source),row.module_adapter.model._data['evidence'])
            sources[row.module_evidence.manifest['ref']['digest']]=source
        context=group.Group([dict(model=row.module_adapter.model,receipt=row.module_receipt,live=row.module_live) for row in rows],sources)
        for row in rows:
            row.module_adapter=group.GroupAdapter(context,row.module_adapter.model)
            row.module_sources=sources
            row.module=dict(row.module,adapter=row.module_adapter,receipt=row.module_receipt,sources=sources)
        self.assertEqual(leaf.module_adapter.consume(leaf.module_receipt,pair.now,sources,**leaf.module_live)['status'],'passed')
        self.assertEqual(root.module_adapter.consume(root.module_receipt,pair.now,sources,**root.module_live)['status'],'failed')
        self.assertEqual(evidence.policy.model.history()[:len(old_policy)],old_policy)
        # The old Leaf fact committed the earlier complete frame context.
        # Its own Gate still passes, but consuming that old decision under a
        # different peer result requires governed re-admission, never silent reuse.
        probe=v.formal_probe(pair.leaf.mod,pair.now)
        bundle=pair.leaf._formal_bundle('module',pair.leaf.mod.config['native'],probe)
        fresh=pair.leaf.mod._formal_read(probe,bundle)
        self.assertEqual(fresh['status'],'unknown')
        self.assertIn('evidence-group-changed',fresh['issues'])
        restored=v.l.Model('module',pair.leaf.mod.config['native'],pair.leaf.mod.config['seed'],pair.leaf.mod.history())
        self.assertEqual(restored._formal_read(probe,bundle)['status'],'unknown')
        subject=copy.deepcopy(root.formal.subject);body=subject['payload']
        body['module_gate']=v.a.alias('module-admission-gate-result',native.resolve(replaced['result']))
        body['reviews']['evidence']=v.a.alias('evidence-bundle',evidence.bundle['ref'])
        root.formal.subject=v.c.record('formal-admission-subject',subject['ref']['id'],body,str(int(subject['ref']['revision'])+1))
        _,denied=root.admission()
        self.assertTrue(denied['fixture_denied']);self.assertFalse(denied['fixture_admitted'])
        self.assertEqual(root.model.resolve(denied['decision'])['outcome'],'denied')
        self.assertEqual(root.model.resolve(pair.root.admission),old_admission)
        measure_owner(self,'root-after-denied',root.model)
        replayed=v.a.Model(root.model.config['native'],root.model.config['purpose'],root.model.history())
        self.assertEqual(v.a.state(replayed._view()),v.a.state(root.model._view()))
        try:
            _,_,result=h.enact('consume')
        except v.ERRORS as error:
            self.assertEqual(error.code,'module-result-freeze')
            self.assertTrue(h.model._closed)
        else:
            self.assertFalse(result['fixture_current'])
            self.assertEqual(h.model.resolve(result['decision'])['outcome'],'unresolved')
        restored=v.Model(h.config,h.model.history())
        self.assertTrue(v.m.same(restored.snapshot(),h.model.snapshot()))
        self.assertEqual(native.resolve(old_result['ref']),old_result)
