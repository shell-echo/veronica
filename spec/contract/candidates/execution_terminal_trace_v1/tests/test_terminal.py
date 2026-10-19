"""Literal terminal expectations over the exact original finite Machine."""
import copy
import socket
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import validate_terminal as v

f = v.fixture


class TraceTests(unittest.TestCase):
    def changed(self, edit):
        graph = v.load_graph(); edit(graph)
        with self.assertRaises(v.Invalid):
            v.validate_graph(graph)

    def test_selected_predicates_are_not_whole_source_obligations(self):
        graph = v.load_graph()
        self.assertEqual(v.validate_graph(graph)['predicates'], 22)
        self.assertEqual(len(graph['source_units']), 81)
        self.assertEqual(set(graph['cases']), {p['id'] for p in graph['predicates']})
        linked = [key for u in graph['source_units'] for key in u['selected_predicates']]
        self.assertCountEqual(linked, graph['cases'])
        self.assertTrue(all(not p['whole_source_clause_proven'] for p in graph['predicates']))
        self.assertFalse(graph['full_contract']); self.assertFalse(graph['whole_terminal_semantics_complete'])
        self.assertTrue(any('persistent' in g for g in graph['gaps']))
        self.assertTrue(any('Actual result' in g for g in graph['gaps']))

    def test_missing_duplicate_and_invented_predicate_reject(self):
        for edit in (lambda g:g['predicates'].pop(),
                     lambda g:g['predicates'].append(copy.deepcopy(g['predicates'][0])),
                     lambda g:g['predicates'][0].update(id='invented')):
            with self.subTest(edit=edit): self.changed(edit)

    def test_source_fragment_unit_and_reverse_link_reject(self):
        self.changed(lambda g:g['source_units'].pop())
        self.changed(lambda g:g['predicates'][0]['source'].update(start=0))
        self.changed(lambda g:g['predicates'][0]['source'].update(sha256='0'*64))
        self.changed(lambda g:g['predicates'][0]['source'].update(unit=g['source_units'][0]['id']))
        self.changed(lambda g:next(u for u in g['source_units'] if u['selected_predicates'])['selected_predicates'].clear())

    def test_consumer_and_branch_span_rebinding_reject(self):
        self.changed(lambda g:g['predicates'][0].update(consumers=['Machine.observation']))
        self.changed(lambda g:g['consumers']['branch:run.close'].update(first=1))
        self.changed(lambda g:g['consumers'].pop('Machine._proofs'))

    def test_shape_is_not_semantic_or_owner_proof(self):
        self.changed(lambda g:g['predicates'][0].update(schema=[]))
        self.changed(lambda g:g['schema_fields'].pop(next(iter(g['schema_fields']))))
        self.changed(lambda g:g['schema_fields'][next(iter(g['schema_fields']))].update(evidence='real-owner-proof'))

    def test_case_method_source_and_reassignment_reject(self):
        self.changed(lambda g:g['cases'].pop('p01-effects'))
        self.changed(lambda g:g['predicates'][0].update(case='p02-cleanup'))
        self.changed(lambda g:g['cases']['p01-effects'].update(method=g['cases']['p02-cleanup']['method']))
        self.changed(lambda g:g['cases']['p01-effects']['source'].update(sha256='0'*64))

    def test_false_completion_and_exact_types_reject(self):
        self.changed(lambda g:g.update(full_contract=True))
        self.changed(lambda g:g.update(full_contract=0))
        self.changed(lambda g:g.update(whole_terminal_semantics_complete=True))
        self.changed(lambda g:g['predicates'][0].update(whole_source_clause_proven=True))
        self.changed(lambda g:g.update(extra=1.0))

    def test_bounded_strict_parser_rejects_before_coverage(self):
        for raw in (b'{"a":1,"a":2}', b'['*65+b'0'+b']'*65,
                    b'{"x":NaN}', b'{"x":1.2}', b'{"x":'+b'9'*10000+b'}',
                    b'{"x":', b'\xff', b' '*1048577):
            with self.subTest(raw=raw[:30]), self.assertRaises(v.Invalid):
                v.parse_graph(raw)
        cyclic = []; cyclic.append(cyclic)
        for value in (cyclic, [None]*100001, 'x'*1048577, {False:1}):
            with self.assertRaises(v.Invalid): v.helper.bounded(value)

    def test_sources_paths_and_native_aliases_are_exact(self):
        relative = next(iter(v.launcher.pins.FILES))
        with patch.dict(v.launcher.pins.FILES, {relative:'0'*64}), self.assertRaises(RuntimeError):
            v.launcher.verify_sources()
        self.assertIs(f.v, v.native)
        self.assertIs(f.v.Machine, v.native.Machine)
        self.assertIs(sys.modules['run'], v.launcher)
        self.assertIsNot(f.launcher, v.launcher)
        scratch = v.REPO/'plans/contract_foundation/.checks/ct76-path-tests'
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as folder:
            path=Path(folder)/'source'; path.write_bytes(b'{}')
            link=Path(folder)/'link'; link.symlink_to(path)
            with self.assertRaises(RuntimeError): v.launcher.read(link)

    def test_detached_graph_and_missing_execution_are_not_passes(self):
        graph=v.load_graph(); graph['predicates'].clear()
        self.assertEqual(len(v.load_graph()['predicates']),22)
        with patch.object(v,'EXECUTED',set()):
            with self.assertRaises(v.Invalid):v.execution_summary()
            with self.assertRaises(v.Invalid):v.record('invented')
            v.record('p01-effects')
            with self.assertRaises(v.Invalid):v.record('p01-effects')
            with self.assertRaises(v.Invalid):v.execution_summary()

    def test_record_call_requires_its_named_method_and_reverse_closure(self):
        original = v.launcher.read
        source = original(v.REPO/v.TESTS)
        changed = source.replace(b"v.record('p01-effects')", b"v.record('p02-cleanup')")
        self.assertNotEqual(changed,source)
        def read(path):
            return changed if Path(path)==v.REPO/v.TESTS else original(path)
        with patch.object(v.launcher,'read',side_effect=read), self.assertRaises(v.Invalid):
            v.case_index()


class NativeTests(unittest.TestCase):
    def setUp(self):
        self.network = patch.object(socket,'socket',side_effect=AssertionError('network forbidden'))
        self.network.start(); self.addCleanup(self.network.stop)

    def apply_env(self, model, envelope):
        before=model.snapshot(); result=model.apply(envelope); after=model.snapshot()
        self.assertEqual(result['path'],'A'); self.assertEqual(result['disposition'],'applied')
        self.assertFalse(result['operation_authorized']); self.assertFalse(result['platform_gate'])
        count=len(envelope['request']['result_phases'])
        self.assertEqual(len(result['successors']),count)
        self.assertEqual(len(after['history']),len(before['history'])+count)
        self.assertEqual(len(after['publications']),len(before['publications'])+count)
        self.assertEqual([p['source'] for p in after['publications'][-count:]],result['successors'])
        self.assertEqual({p['transaction'] for p in after['publications'][-count:]},{envelope['request']['idempotency']})
        for ref, phase in zip(result['successors'],envelope['request']['result_phases']):
            self.assertEqual(ref,after['current'][ref['kind']+':'+ref['id']])
            fact=after['workorder'] if phase['kind']=='workorder' else after['runs'][phase['id']]
            self.assertEqual(fact['phase'],phase['phase'])
        return result

    def step(self, model, operation, **kwargs):
        statuses=kwargs.pop('proof_status',None)
        return self.apply_env(model,f.oracle(f.request(model,operation,**kwargs),statuses))

    def denied(self, model, envelope, code):
        before=model.snapshot(); result=model.apply(envelope)
        self.assertEqual(result['path'],'B'); self.assertEqual(result['code'],code)
        self.assertEqual(result['successors'],[]); self.assertEqual(model.snapshot(),before)
        self.assertFalse(result['operation_authorized']); self.assertFalse(result['platform_gate'])
        return result

    def rejected(self, model, envelope, code):
        before=model.snapshot()
        with self.assertRaises(v.native.Rejection) as raised:model.apply(envelope)
        self.assertEqual(raised.exception.code,code); self.assertEqual(model.snapshot(),before)

    def tree(self, roles=None, allow=True, phase='running'):
        model=v.native.Machine()
        self.step(model,'wo.create',data={'criteria':f.criteria(roles=roles or [],allow_no_result=allow)})
        if phase!='ready':self.step(model,'run.activate')
        if phase=='stopping':self.step(model,'run.request-stop')
        return model

    def spawn(self, model, role='required', child='child', parent='root', roles=None):
        self.step(model,'run.spawn',run=child,peer=parent,
                  data={'role':role,'criteria':f.criteria('criteria-'+child,roles=roles or [])})

    def close_child(self, model, reason='complete', child='child', data=None):
        values={'reason':reason}
        if reason=='cancel':values['mode']='control'
        if data:values.update(data)
        self.step(model,'run.request-stop',run=child,data=values)
        self.step(model,'run.close',run=child)

    def proof_guard(self, role):
        for operation in ('run.close','wo.close'):
            for status, expected in (('satisfied','A'),('not-satisfied','predicate-'+role),
                                     ('unresolved','predicate-'+role),({'current':False},'stale-predicate')):
                with self.subTest(operation=operation,role=role,status=status):
                    model=self.tree(phase='stopping')
                    if operation=='wo.close':self.step(model,'run.close')
                    envelope=f.oracle(f.request(model,operation),{role:status})
                    if expected=='A':self.apply_env(model,envelope)
                    else:self.denied(model,envelope,expected)
            for mutation,code in (('missing','predicate-closure'),('issuer','predicate-binding'),
                                  ('digest','predicate-digest'),('request','predicate-binding')):
                with self.subTest(operation=operation,role=role,mutation=mutation):
                    model=self.tree(phase='stopping')
                    if operation=='wo.close':self.step(model,'run.close')
                    env=f.oracle(f.request(model,operation)); proof=next(p for p in env['proofs'] if p['role']==role)
                    if mutation=='missing':env['proofs'].remove(proof)
                    else:
                        if mutation=='issuer':proof['issuer']='BP02' if role!='results' else 'BP04'
                        if mutation=='request':proof['request_digest']='sha256:'+'0'*64
                        if mutation=='digest':proof['ref']['digest']='sha256:'+'0'*64
                        else:proof['ref']['digest']=v.native.digest({k:value for k,value in proof.items() if k!='ref'})
                    env['decision']['inputs']=[p['ref'] for p in env['proofs']];f.seal_decision(env)
                    self.denied(model,env,code)

    def test_p01_effects(self):
        self.proof_guard('effects')
        v.record('p01-effects')

    def test_p02_cleanup(self):
        self.proof_guard('cleanup')
        model=self.tree(phase='stopping')
        self.denied(model,f.oracle(f.request(model,'run.close'),{'cleanup':'not-satisfied'}),'predicate-cleanup')
        self.assertEqual(model.snapshot()['runs']['root']['phase'],'stopping')
        self.step(model,'run.close')
        self.assertEqual(model.snapshot()['runs']['root']['outcome'],'succeeded')
        v.record('p02-cleanup')

    def test_p03_results(self):
        self.proof_guard('results')
        # Only normalized current results knowledge is consumed; no content/cut producer exists here.
        v.record('p03-results')

    def test_p04_handling(self):
        self.proof_guard('handling')
        model=self.tree(phase='stopping');env=f.oracle(f.request(model,'run.close'))
        self.assertNotIn('authorization',[p['role'] for p in env['proofs']])
        self.apply_env(model,env)
        v.record('p04-handling')

    def test_p05_descendants(self):
        for required in (False,True):
            with self.subTest(required=required):
                role='required' if required else 'optional'
                model=self.tree([{'role':role,'required':required}])
                self.spawn(model,role=role,roles=[{'role':'required','required':True}])
                self.step(model,'run.activate',run='child');self.spawn(model,child='grandchild',parent='child')
                self.step(model,'run.request-stop');self.step(model,'run.request-stop',run='child')
                self.denied(model,f.oracle(f.request(model,'run.close')),'descendants-not-closed')
                self.denied(model,f.oracle(f.request(model,'run.close',run='child')),'descendants-not-closed')
                self.close_child(model,child='grandchild');self.step(model,'run.close',run='child')
                self.step(model,'run.close')
                self.assertTrue(all(r['phase']=='closed' for r in model.snapshot()['runs'].values()))
                self.assertEqual(model.snapshot()['runs']['root']['outcome'],'succeeded')
        v.record('p05-descendants')

    def test_p06_required_success(self):
        model=self.tree([{'role':'required','required':True}]);self.step(model,'run.request-stop')
        self.denied(model,f.oracle(f.request(model,'run.close')),'required-child-result')
        model=self.tree([{'role':'optional','required':False}]);self.step(model,'run.request-stop');self.step(model,'run.close')
        self.assertEqual(model.snapshot()['runs']['root']['outcome'],'succeeded')
        model=self.tree([{'role':'required','required':True}]);self.spawn(model);self.close_child(model)
        self.step(model,'run.request-stop');self.step(model,'run.close')
        self.assertEqual(model.snapshot()['runs']['root']['outcome'],'succeeded')
        v.record('p06-required-success')

    def test_p07_required_failure(self):
        for required in (False,True):
            for cancel in (False,True):
                with self.subTest(required=required,cancel=cancel):
                    role='required' if required else 'optional'
                    model=self.tree([{'role':role,'required':required}]);self.spawn(model,role=role)
                    self.step(model,'run.request-stop',run='child',data={'reason':'failure'})
                    self.step(model,'wo.request-cancel' if cancel else 'run.request-stop')
                    self.step(model,'run.close',run='child');self.step(model,'run.close')
                    state=model.snapshot()
                    self.assertEqual(state['runs']['child']['outcome'],'failed')
                    self.assertEqual(state['runs']['root']['outcome'],'failed' if required else 'cancelled' if cancel else 'succeeded')
        v.record('p07-required-failure')

    def test_p08_inherited_cancel(self):
        model=self.tree([{'role':'required','required':True}]);self.spawn(model);self.step(model,'wo.request-cancel')
        state=model.snapshot();origin=state['runs']['root']['cancel_sources'][0];source=state['decisions'][origin]['ref']
        self.close_child(model,reason='cancel',data={'mode':'protective','cancellation_source':source})
        self.step(model,'run.close');state=model.snapshot()
        self.assertEqual(state['runs']['root']['outcome'],'cancelled')
        self.assertEqual(state['runs']['child']['outcome'],'cancelled')
        self.assertEqual(state['runs']['child']['cancel_sources'],state['runs']['root']['cancel_sources'])
        self.assertFalse(state['runs']['root']['failure'])
        v.record('p08-inherited-cancel')

    def test_p09_independent_cancel(self):
        for parent_cancel in (False,True):
            with self.subTest(parent_cancel=parent_cancel):
                model=self.tree([{'role':'required','required':True}]);self.spawn(model)
                self.close_child(model,reason='cancel')
                self.step(model,'wo.request-cancel' if parent_cancel else 'run.request-stop')
                root_sources=set(model.snapshot()['runs']['root']['cancel_sources'])
                child_sources=set(model.snapshot()['runs']['child']['cancel_sources'])
                self.assertFalse(child_sources.issubset(root_sources))
                self.step(model,'run.close')
                self.assertEqual(model.snapshot()['runs']['root']['outcome'],'failed')
        v.record('p09-independent-cancel')

    def test_p10_local_failure(self):
        model=self.tree();self.step(model,'run.request-stop',data={'reason':'failure'})
        self.step(model,'run.record-drain',data={'reason':'cancel','mode':'control'})
        self.step(model,'run.close',proof_status={'failure':'unresolved','criteria':'unresolved'})
        self.assertEqual(model.snapshot()['runs']['root']['outcome'],'failed')
        model=self.tree();self.step(model,'wo.request-cancel')
        self.step(model,'run.close',proof_status={'failure':'satisfied','criteria':'unresolved'})
        self.assertEqual(model.snapshot()['runs']['root']['outcome'],'failed')
        v.record('p10-local-failure')

    def test_p11_cancel_priority(self):
        for criteria in ('satisfied','not-satisfied','unresolved'):
            with self.subTest(criteria=criteria):
                model=self.tree(phase='stopping')
                self.step(model,'run.record-drain',data={'reason':'cancel','mode':'control'})
                self.step(model,'run.close',proof_status={'criteria':criteria})
                state=model.snapshot();self.assertEqual(state['runs']['root']['outcome'],'cancelled')
                self.assertFalse(state['runs']['root']['failure']);self.assertTrue(state['workorder']['cancel'])
        v.record('p11-cancel-priority')

    def test_p12_unknown(self):
        for statuses,code in (({'failure':'unresolved'},'failure-unknown'),
                              ({'criteria':'unresolved'},'criteria-unresolved'),
                              ({'criteria':'not-satisfied'},'criteria-unresolved')):
            with self.subTest(statuses=statuses):
                model=self.tree(phase='stopping')
                result=self.denied(model,f.oracle(f.request(model,'run.close'),statuses),code)
                self.assertEqual(result['disposition'],'unresolved')
                self.assertIsNone(model.snapshot()['runs']['root']['outcome'])
                self.step(model,'run.close');self.assertEqual(model.snapshot()['runs']['root']['outcome'],'succeeded')
        v.record('p12-unknown')

    def test_p13_no_result(self):
        model=self.tree(allow=False,phase='stopping')
        self.denied(model,f.oracle(f.request(model,'run.close')),'result-required')
        self.denied(model,f.oracle(f.request(model,'run.close',data={'result':f.entity('cut','wrong-result')})),'reference-kind')
        result=f.entity('result','opaque-result');self.step(model,'run.close',data={'result':result})
        self.assertEqual(model.snapshot()['runs']['root']['result'],result)
        for allow,reason,outcome in ((True,'complete','succeeded'),(False,'failure','failed'),(False,'cancel','cancelled')):
            with self.subTest(allow=allow,reason=reason):
                model=self.tree(allow=allow)
                self.step(model,'run.request-stop',data={'reason':reason,'mode':'control' if reason=='cancel' else 'protective'})
                self.step(model,'run.close');state=model.snapshot()['runs']['root']
                self.assertEqual(state['outcome'],outcome);self.assertIsNone(state['result'])
        v.record('p13-no-result')

    def test_p14_monotone_cancel(self):
        model=self.tree(phase='stopping')
        self.step(model,'run.record-drain',data={'reason':'cancel','mode':'control'})
        sources=copy.deepcopy(model.snapshot()['runs']['root']['cancel_sources'])
        self.step(model,'run.record-drain');self.step(model,'run.record-drain',data={'reason':'failure','mode':'protective'})
        self.step(model,'run.record-drain');state=model.snapshot()['runs']['root']
        self.assertTrue(state['cancel']);self.assertTrue(state['failure']);self.assertEqual(state['cancel_sources'],sources)
        self.step(model,'run.close');self.assertEqual(model.snapshot()['runs']['root']['outcome'],'failed')
        v.record('p14-monotone-cancel')

    def test_p15_race(self):
        for cancel_first in (True,False):
            with self.subTest(cancel_first=cancel_first):
                model=self.tree(phase='stopping');cancel=f.oracle(f.request(model,'wo.request-cancel'));close=f.oracle(f.request(model,'run.close'))
                winner,loser=(cancel,close) if cancel_first else (close,cancel)
                self.apply_env(model,winner);denied=self.denied(model,loser,'expected-current')
                before=model.snapshot();self.assertEqual(model.apply(copy.deepcopy(loser)),denied);self.assertEqual(model.snapshot(),before)
                if cancel_first:self.step(model,'run.close')
                else:self.denied(model,f.oracle(f.request(model,'wo.request-cancel')),'closed-root')
                self.assertEqual(model.snapshot()['runs']['root']['outcome'],'cancelled' if cancel_first else 'succeeded')
                self.step(model,'wo.close')
        v.record('p15-race')

    def test_p16_closed(self):
        model=self.tree(phase='stopping');self.step(model,'run.close')
        terminal=copy.deepcopy(model.snapshot()['current']['run:root'])
        self.denied(model,f.oracle(f.request(model,'wo.request-cancel')),'closed-root')
        for operation in ('run.activate','run.record-progress','run.request-stop'):
            with self.subTest(operation=operation):self.denied(model,f.oracle(f.request(model,operation)),'phase-edge')
        self.step(model,'wo.close');self.denied(model,f.oracle(f.request(model,'wo.request-cancel')),'phase-edge')
        self.assertEqual(model.snapshot()['current']['run:root'],terminal)
        self.assertEqual(model.snapshot()['runs']['root']['outcome'],'succeeded')
        v.record('p16-closed')

    def test_p17_root_outcome(self):
        for reason,outcome in (('complete','succeeded'),('failure','failed'),('cancel','cancelled')):
            with self.subTest(reason=reason):
                model=self.tree();self.step(model,'run.request-stop',data={'reason':reason,'mode':'control' if reason=='cancel' else 'protective'})
                self.denied(model,f.oracle(f.request(model,'wo.close')),'tree-not-closed')
                self.step(model,'run.close');root=copy.deepcopy(model.snapshot()['current']['run:root'])
                self.step(model,'wo.close');state=model.snapshot()
                self.assertEqual(state['workorder']['outcome'],outcome);self.assertEqual(state['current']['run:root'],root)
                self.assertEqual(state['workorder']['outcome'],state['runs']['root']['outcome'])
        model=self.tree(phase='stopping');self.step(model,'run.close')
        self.denied(model,f.oracle(f.request(model,'wo.close'),{'failure':'satisfied'}),'late-conflicting-evidence')
        self.assertEqual(model.snapshot()['workorder']['phase'],'closing')
        # This fresh conflict rejection is not persistent dispute tracking for later requests.
        v.record('p17-root-outcome')

    def test_p18_root_atomic(self):
        for operation,reason in (('run.request-stop','complete'),('run.request-stop','failure'),
                                 ('wo.begin-termination','complete'),('wo.begin-termination','failure'),('wo.request-cancel',None)):
            with self.subTest(operation=operation,reason=reason):
                model=self.tree([{'role':'optional','required':False}]);self.spawn(model,role='optional')
                data={'reason':reason} if reason else None
                req=f.request(model,operation,data=data);req['result_phases'].pop()
                self.denied(model,f.oracle(req),'result-phase-binding')
                result=self.step(model,operation,data=data)
                self.assertEqual([r['kind'] for r in result['successors']],['workorder','run'])
                state=model.snapshot();self.assertEqual(state['workorder']['phase'],'closing')
                self.assertEqual(state['runs']['root']['phase'],'stopping')
                self.denied(model,f.oracle(f.request(model,'run.activate',run='child')),'workorder-restricted')
        v.record('p18-root-atomic')

    def test_p19_criteria(self):
        model=self.tree([{'role':'required','required':True}]);self.spawn(model)
        self.step(model,'run.request-stop',run='child');self.step(model,'run.close',run='child',data={'result':f.entity('result','child-result')})
        criteria=copy.deepcopy(model.snapshot()['runs']['root']['criteria'])
        for operation in ('run.record-progress','run.record-drain','run.close'):
            if operation=='run.record-drain':self.step(model,'run.request-stop')
            for name,value in (('criteria',f.criteria('relaxed',roles=[])),('child_roles',[])):
                with self.subTest(operation=operation,name=name):
                    req=f.request(model,operation);req['data'][name]=value
                    self.rejected(model,f.oracle(req),'schema')
                    self.assertEqual(model.snapshot()['runs']['root']['criteria'],criteria)
        self.step(model,'run.close');self.assertEqual(model.snapshot()['runs']['root']['outcome'],'succeeded')
        v.record('p19-criteria')

    def test_p20_current_publication(self):
        model=self.tree([{'role':'optional','required':False}]);self.spawn(model,role='optional')
        self.step(model,'run.request-stop');self.step(model,'run.request-stop',run='child')
        old=f.oracle(f.request(model,'run.close'));root_current=copy.deepcopy(model.snapshot()['current']['run:root'])
        self.step(model,'run.close',run='child')
        self.assertEqual(model.snapshot()['current']['run:root'],root_current)
        self.denied(model,old,'expected-current')
        for mode in ('missing','reordered','extra'):
            with self.subTest(mode=mode):
                req=f.request(model,'run.close')
                if mode=='missing':req['expected'].pop()
                elif mode=='reordered':req['expected'].reverse()
                else:req['expected'].append(f.entity('cut','unrelated'))
                self.denied(model,f.oracle(req),'expected-current')
        envelope=f.oracle(f.request(model,'run.close'));result=self.apply_env(model,envelope)
        self.assertEqual(len(result['successors']),1)
        terminal=copy.deepcopy(model.snapshot()['current']['run:root']);self.step(model,'wo.close')
        before=model.snapshot();self.assertEqual(model.apply(copy.deepcopy(envelope)),result);self.assertEqual(model.snapshot(),before)
        changed=copy.deepcopy(envelope);changed['request']['actor']='changed-actor'
        self.rejected(model,changed,'idempotency-payload-conflict')
        self.assertEqual(model.snapshot()['current']['run:root'],terminal)
        self.assertEqual(sum(p['source']==terminal for p in model.snapshot()['publications']),1)
        v.record('p20-current-publication')

    def test_p21_denial(self):
        model=self.tree(phase='stopping');env=f.oracle(f.request(model,'run.close'))
        env['decision']['disposition']='refuse';f.seal_decision(env)
        self.denied(model,env,'decision-refuse');before=model.snapshot()
        audit=model.audit('denied-audit',env['request']['idempotency'])
        self.assertEqual(model.audit('denied-audit',env['request']['idempotency']),audit)
        self.assertEqual(model.snapshot(),before);self.assertFalse(before['runs']['root']['failure'])
        self.assertEqual(audit['order'],'1');self.step(model,'run.close')
        self.assertEqual(model.snapshot()['runs']['root']['outcome'],'succeeded')
        v.record('p21-denial')

    def test_p22_nonauthority(self):
        model=self.tree(phase='stopping');self.denied(model,f.oracle(f.request(model,'run.close'),{'effects':'unresolved'}),'predicate-effects')
        before=model.snapshot();grant=copy.deepcopy(before['runs']['root']['grant']);accounting=copy.deepcopy(before['runs']['root']['accounting'])
        for observation in ('timeout','physical-loss','callback-success','client-disconnect','late-usage','model-completed','conflicting-evidence'):
            result=model.observation(observation)
            self.assertFalse(result['state_changed']);self.assertFalse(result['operation_authorized']);self.assertFalse(result['platform_gate'])
            self.assertEqual(result['requires_governed_result_recheck'],observation=='conflicting-evidence')
            self.assertEqual(model.snapshot(),before)
        self.step(model,'run.close');self.step(model,'wo.close');closed=model.snapshot()
        self.assertEqual(closed['runs']['root']['grant'],grant);self.assertEqual(closed['runs']['root']['accounting'],accounting)
        for observation in ('late-usage','callback-success','timeout','conflicting-evidence'):
            model.observation(observation);self.assertEqual(model.snapshot(),closed)
        v.record('p22-nonauthority')
