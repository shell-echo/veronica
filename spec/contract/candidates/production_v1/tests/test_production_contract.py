"""CT55 owner invariants and actual current deployment/readiness composition."""
import copy
import tempfile
import unittest
from pathlib import Path
import validate_production as p
from production_chain import ProductionChain, subject_fixture, gate_fixture, ref


class Builder:
    def __init__(self, deployment, evaluation_subject, chain=None):
        self.config = dict(owner=p.OWNER, owner_id='ct55-production-owner',
            actor=dict(gate_fixture.up50.scope(), kind='tenant_principal'), scope=gate_fixture.up50.scope(),
            lineage=gate_fixture.up50.lineage_fixture(), purpose=ref('assessment-purpose', 'gate-purpose'), inputs=p.inputs())
        self.model = p.Model(self.config); self.sequence = 0
        body = deployment['content']; reference = p.s.subject_ref(deployment)
        limits = dict(traffic=dict(target=body['workload'], unit=ref('measurement-unit', 'requests-per-second'), maximum=10),
                      resources=p.ordered([dict(target=r, unit=ref('measurement-unit', 'resource-units'), maximum=2) for r in body['resources']]))
        policy = p.policy_projection('approval-policy', dict(deployment=reference, scope=self.config['scope'], purpose=self.config['purpose'],
            policy=ref('production-approval-policy', owner=p.OWNER), authority=ref('production-approval-authority', owner=p.OWNER),
            limits=copy.deepcopy(limits), rollback_owner=ref('rollback-owner'), incident_owner=ref('incident-owner'),
            conditions={name:dict(input=ref(name.replace('_','-')+'-assessment'), status='satisfied')
                        for name in ('commercial_authorization', 'reliability_security', 'operations', 'rollback')}, valid_from=0, expires_at=1000))
        formal = p.formal_projection('deployment-module-requirements', dict(deployment=reference,
            **{k:body[k] for k in ('kernel','application','environment','scope')}, activation_set=body['formal_activation']['ref'],
            members=body['formal_activation']['members'], state='unknown' if body['formal_activation']['members'] else 'no_modules', valid_from=0, expires_at=1000))
        self.data = dict(deployment=copy.deepcopy(deployment), evaluation_subject=copy.deepcopy(evaluation_subject),
                         gate=None, freeze=None, evaluation=None, policy=policy, formal=formal,
                         limits=limits, reason=ref('production-approval-reason'), expires_at=1000)
        self.live = {}
        if chain:
            self.live = dict(readiness=dict(adapter=chain.readiness_adapter, receipt=chain.readiness_receipt, sources=chain.readiness_sources, live=chain.readiness_live),
                freeze=dict(model=chain.freeze_builder.model, receipt=chain.freeze_receipt, live=chain.freeze_live),
                evaluation=dict(model=chain.evaluation_builder.model, receipt=chain.evaluation_receipt))
            self.data['gate'] = p.gate_projection(chain.readiness_adapter, chain.readiness_receipt, 2, chain.readiness_sources, **chain.readiness_live)
            self.data['freeze'] = p.freeze_projection(chain.freeze_builder.model, chain.freeze_receipt, 2, **chain.freeze_live)
            self.data['evaluation'] = p.evaluation_projection(chain.evaluation_builder.model, chain.evaluation_receipt, 2, evaluation_subject)

    def policy(self, **changes):
        body = copy.deepcopy(self.data['policy']['payload']); body.update(changes)
        self.data['policy'] = p.policy_projection('approval-policy', body, '2')

    def envelope(self, action='issue', *, data=None, now=2, state='current', serial=None, expected='current', idempotency=None, authorization='permit'):
        self.sequence += 1
        if data is None:
            data = self.data if action in ('issue', 'replace') else dict(decision=self.model._decision)
            if action == 'inspect': data.update({k:copy.deepcopy(self.data[k]) for k in ('gate', 'freeze', 'evaluation')})
        data = copy.deepcopy(data); effective = data
        if action == 'inspect':
            effective = copy.deepcopy(self.model._data)
            for k in ('gate','freeze','evaluation'): effective[k] = data[k]
        cut = None
        if action not in ('revoke','invalidate'):
            rows=[]
            for source in p.validate_data(effective,self.config,self.model.schemas):
                prior=self.model._cuts.get(p.slot(source))
                rows.append(dict(required=source,issuer=source['owner'],serial=str(serial if serial is not None else prior[0]+1 if prior else 1),state=state,current=None if state in ('missing','unknown') else source))
            cut=dict(rows=p.ordered(rows),observed_at=now,valid_from=0,expires_at=1000)
        q=dict(issuer=p.OWNER,**{k:self.config[k] for k in ('actor','scope','purpose')},action=action,now=now,
               expected=self.model._head if expected=='current' else expected,idempotency=idempotency or 'ct55-command-'+str(self.sequence),inputs_digest=p.digest(dict(data=data,cut=cut)))
        auth=None
        if action not in ('inspect','invalidate') and authorization is not None:
            auth=dict(issuer='BP03 Authorization Authority',source=ref('authorization-decision',self.config['owner_id'],'BP03 Authorization Authority',str(self.sequence)),command=p.digest(dict(config=self.config,request=q)),outcome=authorization,valid_from=0,expires_at=1000)
        return dict(request=q,data=data,cut=cut,authorization=auth)


def rebind(envelope, config):
    q=envelope['request'];q['inputs_digest']=p.digest(dict(data=envelope['data'],cut=envelope['cut']))
    if envelope['authorization']: envelope['authorization']['command']=p.digest(dict(config=config,request=q))
    return envelope


class ProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=p.launcher.REPO/'plans/contract_foundation/.checks';base.mkdir(exist_ok=True,parents=True)
        cls.temp=tempfile.TemporaryDirectory(prefix='ct55-unit-',dir=base);cls.addClassCleanup(cls.temp.cleanup)
        old=subject_fixture.TEMP_ROOT;subject_fixture.TEMP_ROOT=Path(cls.temp.name)
        try: package=subject_fixture.Builder()
        finally: subject_fixture.TEMP_ROOT=old
        dep=copy.deepcopy(package.documents['DeploymentRevision']['content'])
        dep['formal_activation']['ref']['owner']='BP02 Formal Admission Authority'
        for member in dep['formal_activation']['members']:member['owner']='BP02 Formal Admission Authority'
        depref=package.add('DeploymentRevision',dep)
        evaluation=copy.deepcopy(package.documents['EvaluationSubjectRevision']['content'])
        evaluation.update(deployment=depref,formal_activation=copy.deepcopy(dep['formal_activation']))
        package.add('EvaluationSubjectRevision',evaluation)
        cls.deployment=copy.deepcopy(package.documents['DeploymentRevision']);cls.evaluation=copy.deepcopy(package.documents['EvaluationSubjectRevision'])
        package.__exit__(None,None,None)
    def setUp(self): self.b=Builder(self.deployment,self.evaluation)
    def reject(self,call,code=None,model=None):
        before=model.snapshot() if model else None
        with self.assertRaises(p.Rejection) as caught:call()
        if code:self.assertEqual(caught.exception.code,code)
        if model:self.assertEqual(model.snapshot(),before)
    def flags(self,result):
        for k,v in p.NO_GRANTS.items():self.assertEqual(result[k],v)

    def test_missing_proofs_never_approve(self):
        b=self.b;issued=b.model.apply(b.envelope());self.assertEqual(issued['status'],'unresolved');self.flags(issued)
        checked=b.model.apply(b.envelope('inspect'));self.assertEqual(b.model.consume(checked['receipt'],2,cut=b.envelope('inspect')['cut'])['status'],'unresolved')
        self.assertEqual(b.model.resolve(issued['decision'])['payload']['formal_activation'],self.deployment['content']['formal_activation'])

    def test_outcome_unknown_precedes_negative_and_limits(self):
        # Pure truth table, not usable live authority or proof.
        data=copy.deepcopy(self.b.data);data['deployment']['content']['formal_activation']['members']=[]
        data['formal']['payload']['state']='no_modules'
        data['gate']=dict(status='passed',observed_at=2,result=dict(payload=dict(valid_from=0,expires_at=10)))
        data['freeze']=dict(status='frozen',observed_at=2,decision=dict(payload=dict(expires_at=10)))
        data['evaluation']=dict(status='satisfied',observed_at=2)
        self.assertEqual(p.outcome(data,2,True),'approved')
        data['policy']['payload']['conditions']['operations']['status']='violated'
        self.assertEqual(p.outcome(data,2,True),'denied')
        data['formal']['payload']['state']='unknown';self.assertEqual(p.outcome(data,2,True),'unresolved')
        data['formal']['payload']['state']='no_modules';data['policy']['payload']['conditions']['operations']['status']='satisfied'
        data['limits']['traffic']['maximum']+=1;self.assertEqual(p.outcome(data,2,True),'denied')
        self.assertEqual(p.outcome(data,10,True),'unresolved');self.assertEqual(p.outcome(data,2,False),'unresolved')

    def test_formal_declaration_not_inferred_from_zero_public_targets(self):
        b=self.b;self.assertEqual(b.data['formal']['payload']['state'],'unknown')
        body=copy.deepcopy(b.data['formal']['payload']);body['state']='no_modules'
        self.reject(lambda:p.formal_projection('bad',body),'empty-module-declaration')
        body['members']=[];b.data['formal']=p.formal_projection('bad',body)
        self.reject(lambda:b.envelope(),'formal-complete-binding')

    def test_exact_deployment_evaluation_and_policy_binding(self):
        for field in ('deployment','environment','formal_activation'):
            data=copy.deepcopy(self.b.data);data['evaluation_subject']['content'][field]=ref('wrong')
            self.reject(lambda:p.validate_data(data,self.b.config,self.b.model.schemas))
        self.b.policy(purpose=ref('assessment-purpose','other'))
        self.reject(lambda:self.b.envelope(),'policy-context')

    def test_limits_full_resource_set_units_and_no_wildcards(self):
        b=self.b;b.data['limits']['resources']=[];self.reject(lambda:b.envelope())
        b=self.b=Builder(self.deployment,self.evaluation);b.data['limits']['traffic']['target']=ref('target-workload','other')
        self.reject(lambda:b.envelope(),'traffic-workload')
        b=Builder(self.deployment,self.evaluation);b.data['limits']['traffic']['unit']=ref('unknown')
        self.reject(lambda:b.envelope(),'reference-role')
        b=Builder(self.deployment,self.evaluation);q=b.envelope();q['request']['idempotency']='*'
        self.reject(lambda:b.model.apply(q),'implicit-identity')

    def test_closed_shapes_and_owner_roles(self):
        q=self.b.envelope();q['data']['production_approval']=True;self.reject(lambda:self.b.model.apply(q),'schema-envelope')
        body=copy.deepcopy(self.b.data['policy']['payload']);body['authority']=ref('production-approval-authority',owner='other')
        self.reject(lambda:p.policy_projection('bad',body),'reference-role')
        self.reject(lambda:p.gate_projection(object(),None,2,{}),'live-gate-adapter')
        self.reject(lambda:p.freeze_projection(object(),None,2),'live-freeze-owner')
        self.reject(lambda:p.evaluation_projection(object(),None,2,self.evaluation),'live-evaluation-owner')

    def test_authorization_denial_does_not_poison_source_currentness(self):
        b=self.b
        for auth in ('deny','unresolved',None):
            result=b.model.apply(b.envelope(authorization=auth,state='revoked'));self.assertFalse(result['applied']);self.assertIsNone(result['decision'])
            self.assertEqual(b.model._cuts,{});self.assertEqual(b.model._source_heads,{})

    def test_command_authorization_and_context_binding(self):
        b=self.b;q=b.envelope();q['authorization']['command']=p.digest('wrong');self.reject(lambda:b.model.apply(q),'authorization-binding',b.model)
        q=b.envelope();q['authorization']['expires_at']=2;self.assertFalse(b.model.apply(q)['applied'])
        q=b.envelope();q['request']['purpose']=ref('assessment-purpose','wrong');self.reject(lambda:b.model.apply(q),'request-owner-context',b.model)

    def test_expected_absence_current_and_payload_conflict(self):
        b=self.b;q=b.envelope();b.model.apply(q)
        self.reject(lambda:b.model.apply(b.envelope(expected=None)),'expected-current',b.model)
        self.reject(lambda:b.model.apply(b.envelope()),'expected-absence',b.model)
        changed=copy.deepcopy(q);changed['data']['reason']=ref('production-approval-reason','changed')
        self.reject(lambda:b.model.apply(rebind(changed,b.config)),'idempotency-payload-conflict',b.model)
        self.assertTrue(b.model.apply(b.envelope('replace'))['applied'])

    def test_atomic_crash_and_historical_replay_no_live_token(self):
        b=self.b;q=b.envelope();before=b.model.snapshot()
        with self.assertRaises(p.SimulatedCrash) as first:b.model.apply(q,fail_at='before_commit')
        self.assertFalse(first.exception.committed);self.assertEqual(before,b.model.snapshot())
        with self.assertRaises(p.SimulatedCrash) as second:b.model.apply(q,fail_at='after_commit')
        self.assertTrue(second.exception.committed);out=b.model.apply(q)
        b.model.apply(b.envelope('revoke'));self.assertEqual(b.model.apply(q),out)
        self.assertEqual(b.model.resolve(out['publication'])['payload']['delivery'],'untransported')
        self.reject(lambda:b.model.consume(out['receipt'],2),'fresh-consumption')

    def test_source_closure_issuer_equivocation_and_clock(self):
        b=self.b;q=b.envelope();q['cut']['rows'].pop();self.reject(lambda:b.model.apply(rebind(q,b.config)),'source-closure',b.model)
        q=b.envelope();q['cut']['rows'][0]['issuer']='other';self.reject(lambda:b.model.apply(rebind(q,b.config)),'source-issuer',b.model)
        b.model.apply(b.envelope(serial=3));self.reject(lambda:b.model.apply(b.envelope('inspect',serial=3,state='revoked')),'source-equivocation',b.model)
        self.reject(lambda:b.model.apply(b.envelope('inspect',now=1)),'clock-rollback',b.model)
        self.assertEqual(b.model.apply(b.envelope('inspect',serial=2))['status'],'unresolved')

    def test_reconstruction_detached_records_and_tamper(self):
        b=self.b;out=b.model.apply(b.envelope());rebuilt=p.Model(b.config,b.model.history());self.assertEqual(rebuilt.snapshot(),b.model.snapshot())
        row=rebuilt.resolve(out['decision']);row['payload']['outcome']='approved';self.assertEqual(rebuilt.resolve(out['decision'])['payload']['outcome'],'unresolved')
        rebuilt._invalidated=True;self.reject(rebuilt.snapshot,'owned-state-integrity')
        self.reject(lambda:p.Model(b.config,b.model.history()*2),'duplicate-history')

    def test_history_reserves_bytes_and_row_for_stop(self):
        # Budget predicate only; padding is not represented as valid owner history.
        envelope=self.b.envelope()
        history=[{'padding':['x'*60000]*16}]*3
        self.assertTrue(p.history_room(history,{'padding':['x'*50000]*4},'inspect'))
        self.assertFalse(p.history_room(history,{'padding':['x'*60000]*5},'inspect'))
        largest={'padding':['x'*60000]*17}
        self.assertLess(len(p.canonical(largest)),1048576)
        self.assertTrue(p.history_room(history,largest,'invalidate'))
        self.assertFalse(p.history_room([{}]*31,envelope,'inspect'))
        self.assertTrue(p.history_room([{}]*31,envelope,'invalidate'))

    def test_missing_current_cut_stops_even_unresolved_receipt(self):
        b=self.b;b.model.apply(b.envelope());checked=b.model.apply(b.envelope('inspect'))
        with self.assertRaises(p.Rejection):b.model.consume(checked['receipt'],2)
        self.assertTrue(b.model.snapshot()['_invalidated'])
        self.assertEqual(p.Model(b.config,b.model.history()).snapshot(),b.model.snapshot())

    def test_wrong_formal_set_owner_cannot_be_original_declaration(self):
        body=copy.deepcopy(self.b.data['formal']['payload']);body['activation_set']['owner']='invented-owner'
        self.reject(lambda:p.formal_projection('bad-owner',body),'reference-role')


class ProductionIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=p.launcher.REPO/'plans/contract_foundation/.checks';base.mkdir(exist_ok=True,parents=True)
        cls.temp=tempfile.TemporaryDirectory(prefix='ct55-integration-',dir=base);cls.addClassCleanup(cls.temp.cleanup)
        cls.chain=ProductionChain(Path(cls.temp.name));cls.addClassCleanup(cls.chain.close)

    def test_actual_readiness_independent_approval_and_sticky_stop(self):
        chain=self.chain
        b=Builder(chain.package.documents['DeploymentRevision'],chain.evaluation_subject,chain)
        self.assertEqual(len(chain.kernel.sources),9);self.assertEqual(len(chain.readiness_sources),3)
        self.assertIsNone(b.model._decision)
        issued=b.model.apply(b.envelope(),**b.live);self.assertEqual(issued['status'],'approved')
        for k,v in p.NO_GRANTS.items():self.assertEqual(issued[k],v)
        checked=b.model.apply(b.envelope('inspect'),**b.live)
        checked=b.model.consume(checked['receipt'],2,cut=b.envelope('inspect')['cut'],**b.live)
        self.assertEqual(checked['status'],'approved')
        # An actual evidence failure latches this decision, even after byte restoration.
        evidence=chain.evidence['DeploymentQualificationGate'];path=evidence.path/evidence.bundle['payload']['entries'][0]['path'];raw=path.read_bytes()
        try:
            path.unlink()
            with self.assertRaises(p.Rejection):b.model.consume(checked['receipt'],2,cut=b.envelope('inspect')['cut'],**b.live)
        finally:path.write_bytes(raw)
        self.assertTrue(b.model.snapshot()['_invalidated'])
        with self.assertRaises(p.Rejection):b.model.consume(checked['receipt'],2,cut=b.envelope('inspect')['cut'],**b.live)
        self.assertEqual(b.model.resolve(issued['decision'])['payload']['outcome'],'approved')
        # Only an authorized explicit successor can restore conditional eligibility.
        successor=b.model.apply(b.envelope('replace'),**b.live);self.assertEqual(successor['status'],'approved');self.assertNotEqual(successor['decision'],issued['decision'])
        checked=b.model.apply(b.envelope('inspect'),**b.live)
        # A same-tick original policy/formal cut revocation is not cached away.
        current_cut=b.envelope('inspect')['cut']
        row=next(x for x in current_cut['rows'] if x['required']==b.data['policy']['ref'])
        row['state']='revoked'
        stopped=b.model.consume(checked['receipt'],2,cut=current_cut,**b.live)
        self.assertEqual(stopped['status'],'unresolved');self.assertTrue(b.model.snapshot()['_invalidated'])
        self.assertEqual(b.model.apply(b.envelope('replace'),**b.live)['status'],'approved')
        checked=b.model.apply(b.envelope('inspect'),**b.live)
        # Root disappearance surfaces an OSError rather than member-path rejection.
        root=evidence.path;away=root.with_name(root.name+'-unavailable');root.rename(away)
        try:
            with self.assertRaises(OSError):b.model.consume(checked['receipt'],2,cut=b.envelope('inspect')['cut'],**b.live)
        finally:away.rename(root)
        self.assertTrue(b.model.snapshot()['_invalidated'])
        with self.assertRaises(p.Rejection):b.model.consume(checked['receipt'],2,cut=b.envelope('inspect')['cut'],**b.live)
        self.assertEqual(b.model.apply(b.envelope('replace'),**b.live)['status'],'approved')
        checked=b.model.apply(b.envelope('inspect'),**b.live)
        b.model.apply(b.envelope('revoke'))
        with self.assertRaises(p.Rejection):b.model.consume(checked['receipt'],2,cut=b.envelope('inspect')['cut'],**b.live)
        self.assertEqual(p.Model(b.config,b.model.history()).snapshot(),b.model.snapshot())


def run_cases():
    rows=p.common.read_json(p.ROOT/'fixtures/cases.json')['cases']
    names=unittest.defaultTestLoader.getTestCaseNames(ProductionTests)
    p.need([x['id'] for x in rows]==names,'fixture-case-closure')
    result=unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(ProductionTests))
    p.need(result.wasSuccessful(),'fixture-failure')
    return dict(scenarios=len(names),passed=result.testsRun,**p.NO_GRANTS)
