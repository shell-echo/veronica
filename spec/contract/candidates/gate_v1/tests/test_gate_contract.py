"""CT51 finite Gate result and protected composition assertions."""
import copy
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

import validate_gate as g


SUBJECT_HELPER_SHA = '2749df380911e1e641f542ddea327d0fc6c21dc53a60c339bf6bff9871c2062e'
ENVIRONMENT_HELPER_SHA = '544d4db846473385634ebaf105ce02308170c5660b9093214b8789fb5e115e73'
sys.modules['validate_subject'] = g.s
sys.modules['validate_environment'] = g.e
up49 = g.launcher.load_checked('_ct51_subject_test_helper',
    g.ROOT.parent / 'subject_v1/tests/test_subject_contract.py', SUBJECT_HELPER_SHA)
up50 = g.launcher.load_checked('_ct51_environment_test_helper',
    g.ROOT.parent / 'environment_v1/tests/test_environment_contract.py', ENVIRONMENT_HELPER_SHA)


def ref(kind, name='one', owner='fixture.owner', revision='1'):
    return dict(kind=kind, owner=owner, id=name, revision=revision,
                digest=g.digest([kind, owner, name, revision]))


def no_grants(test, result):
    for key, value in g.NO_GRANTS.items():
        test.assertIn(key, result)
        test.assertEqual(result[key], value)


def evidence_with(data, *, checks=None, verdicts=None, expires_at=None):
    """Issue a distinct, internally consistent BP05 evidence record for a test premise."""
    row=copy.deepcopy(data['evidence'])
    if checks is not None:row['payload']['checks'].update(checks)
    if verdicts is not None:
        data['verdicts']=copy.deepcopy(verdicts)
        for proof,verdict in zip(row['payload']['obligations'],verdicts):
            proof['verdict']=verdict['verdict'];proof['reason']=verdict['reason']
    if expires_at is not None:row['payload']['expires_at']=expires_at
    data['evidence']=g.record('gate-evidence-check',g.TRUST_OWNER,
                              row['ref']['id'],row['payload'],row['ref']['revision'])
    return data


def resign_envelope(config,envelope):
    q=envelope['request']
    q['inputs_digest']=g.digest(dict(data=envelope['data'],cut=envelope['cut']))
    if envelope['authorization'] is not None:
        envelope['authorization']['command']=g.digest(dict(config=config,request=q))
    return envelope


def protected_mapping(gate):
    mapping=dict(extension=None, modules=None, evaluation=None, compatibility=None)
    if gate=='ExtensionFreezeGate':
        mapping['extension']=g.mapping_projection('gate-extension-dependencies',
            'BP02 qualification authority','independent-extension',
            dict(state='independent',baseline=None,integration=None))
    elif gate=='CompatibilityEvolutionGate':
        mapping['compatibility']=g.mapping_projection('gate-compatibility-map',
            g.APPLICABILITY_OWNER,'first-baseline',dict(state='first',
                rule=ref('first-baseline-rule','first-baseline'),predecessor=None))
    return mapping


def proof_chain(package,gate,subject,context,cache,overrides=None):
    """Construct complete, independently typed predecessor rows for a CT49 closure."""
    mapping=(overrides or {}).get(gate,protected_mapping(gate))
    cache_key=(gate,g.canonical(subject),g.digest(mapping))
    if cache_key in cache:return copy.deepcopy(cache[cache_key])
    b=Builder(package,gate,subject=subject,context=context,create_model=False)
    data=b.data(mapping=mapping)
    expected=data['applicability']['payload']['predecessors']
    data['predecessors']=[proof_chain(package,x['gate'],x['subject'],context,cache,overrides)
                          for x in expected]
    app,payload=g.assess(data,1,True,b.schemas)
    result=g.record('gate-result',b.config['owner'],g.digest([gate,subject]),payload)
    row=dict(assessment=data,applicability=app,result=result)
    cache[cache_key]=copy.deepcopy(row)
    return row


def deployment_environment(package):
    """Bind the actual CT50 owner receipt to the CT49 typed deployment subjects."""
    env=up50.Builder(name='ct51-deployment-environment',usage='deployment')
    env.config['purpose']=ref('assessment-purpose','gate-purpose')
    env.model=g.e.Model(env.config)
    env.document=env.environment()
    environment=g.e.environment_ref(env.document)
    deployment=copy.deepcopy(package.documents['DeploymentRevision']['content'])
    deployment['environment']=environment
    dep_ref=package.add('DeploymentRevision',deployment)
    evaluation=copy.deepcopy(package.documents['EvaluationSubjectRevision']['content'])
    evaluation['deployment']=dep_ref;evaluation['environment']=environment
    package.add('EvaluationSubjectRevision',evaluation)
    created=env.create();inspected=env.inspect()
    assert created['environment']==environment and inspected['assessment'] is not None
    return env,inspected['assessment']


class Builder:
    def __init__(self, package, gate='ContractArtifactGate', *, subject=None, context=None,
                 create_model=True):
        self.package = package
        self.gate = gate
        branch, _, groups = g.CATALOG[gate]
        self.subject = copy.deepcopy(subject or package.references[branch])
        self.context = copy.deepcopy(context or package.materialize(branch)[0])
        self.documents = copy.deepcopy(list(package.closure(self.subject).values()))
        self.config = dict(owner='BP05 Gate Result Authority', owner_id='ct51-result-owner',
            gate=gate, subject=self.subject,
            actor=dict(up50.scope(), kind='tenant_principal'), scope=up50.scope(),
            lineage=up50.lineage_fixture(), purpose=ref('assessment-purpose', 'gate-purpose'),
            inputs=g.inputs())
        self.schemas=g.Schemas()
        self.model = g.Model(self.config,schemas=self.schemas) if create_model else None
        self.sequence = 0
        self.definition = self.definition_row(groups)
        self.environment_model = None
        self.environment_assessment = None
        self.test_environments = ()
        self.predecessor_packages = {}

    def definition_row(self, groups, *, definition_id=None):
        branch=g.CATALOG[self.gate][0]
        subject_environment=self.package.documents[branch]['content'].get('environment')
        obligations = g.ordered([dict(id='obligation-' + group, group=group,
            predicate=ref('gate-predicate', group), evaluator=ref('evaluator-definition', group),
            fixture=ref('fixture-definition', group), evidence_rule=ref('gate-evidence-rule', group),
            exclusion=('first-baseline' if self.gate == 'CompatibilityEvolutionGate' and
                       group == 'predecessor-migration' else 'none'),
            usage=('deployment' if self.gate in ('DeploymentQualificationGate',
                   'EvaluationGate','ProductionReadinessGate') else
                   'restricted-test' if self.gate=='ModuleAdmissionGate' and group=='admitted-tests'
                   else 'none'),
            environment=(subject_environment if self.gate in ('DeploymentQualificationGate',
                         'EvaluationGate','ProductionReadinessGate') else
                         ref('environment-revision','module-test-environment') if
                         self.gate=='ModuleAdmissionGate' and group=='admitted-tests' else None))
            for group in groups])
        contract = self.package.references['ContractRevision']
        payload = dict(gate=self.gate, subject_branch=g.CATALOG[self.gate][0],
            blueprint=g.s.blueprint(), contract=contract,
            predecessor_gates=copy.deepcopy(g.CATALOG[self.gate][1]),
            obligations=obligations, policy_profiles=[ref('gate-policy-profile')],
            applicability_rule=ref('gate-applicability-rule'),
            validity_rule=ref('gate-validity-rule'),
            revocation_rule=ref('gate-revocation-rule'), timeout_rule=ref('gate-timeout-rule'),
            unknown_behavior='unresolved', result_authority=self.config['owner'],
            valid_from=0, expires_at=1000)
        identity=definition_id or self.gate.lower()+'-'+self.subject['digest'][7:23]
        return g.make_definition(identity, payload,schemas=self.schemas)

    def data(self, *, definition=None, mapping=None, predecessors=None, verdicts=None,
             evidence=None, environment=None):
        definition = copy.deepcopy(definition or self.definition)
        subject_environment=self.package.documents[g.CATALOG[self.gate][0]]['content'].get('environment')
        effective_environment=subject_environment if environment is None else environment
        obligations = definition['payload']['obligations']
        mapping=copy.deepcopy(mapping or dict(extension=None, modules=None, evaluation=None,
                                               compatibility=None))
        documents=copy.deepcopy(self.documents)
        applicability=g.applicability(definition,self.subject,
            g.documents(documents,self.subject,self.schemas),mapping,1,True,self.schemas)
        required={row['id'] for row in applicability['payload']['obligations'] if row['status']=='required'}
        covered=[row for row in obligations if row['id'] in required]
        execution = ref('gate-execution', 'execution-one')
        manifest = ref('evidence-manifest', 'manifest-one')
        bundle = ref('evidence-bundle', 'bundle-one')
        verdicts = copy.deepcopy(verdicts if verdicts is not None else
            [dict(id=x['id'], verdict='passed', reason=ref('gate-reason', x['id']))
             for x in covered])
        if evidence is None:
            evidence_payload = dict(definition=definition['ref'], subject=self.subject,
                execution=execution, manifest=manifest, bundle=bundle, environment=effective_environment,
                usage='deployment' if effective_environment is not None else 'none',
                checks={name:'valid' for name in ('integrity','authenticity','current_trust',
                                                  'completeness','applicability','validity','handling')},
                obligations=[dict(id=x['id'], predicate=x['predicate'], evaluator=x['evaluator'],
                                  fixture=x['fixture'], rule=x['evidence_rule'],
                                  usage=x['usage'], environment=x['environment'],
                                  verdict=verdicts[i]['verdict'],reason=verdicts[i]['reason'])
                             for i,x in enumerate(covered)],
                valid_from=0, expires_at=1000)
            evidence = g.record('gate-evidence-check', g.TRUST_OWNER,
                'evidence-'+self.gate.lower()+'-'+self.subject['digest'][7:23],evidence_payload)
        return dict(definition=definition, subject=self.subject,
            documents=documents, subject_context=copy.deepcopy(self.context),
            mapping=mapping, applicability=applicability,
            predecessors=copy.deepcopy(predecessors or []), execution=execution,
            evidence=copy.deepcopy(evidence), manifest=manifest, bundle=bundle,
            environment=copy.deepcopy(effective_environment),
            verdicts=verdicts,
            reason=ref('gate-reason', 'assessment'), valid_from=0, expires_at=1000)

    def envelope(self, action='issue', data=None, *, now=None, outcome='permit',
                 cut_state='current', cut_serial=None, cut_observed=None, cut_expires=1000,
                 expected='current', idempotency=None, authorized=True):
        self.sequence += 1
        if data is None:
            data = self.data() if action in ('issue','replace') else dict(result=self.model._result)
        now = max(self.model._now + 1, 1) if now is None else now
        cut = None
        if action != 'revoke':
            source_data = data if action in ('issue','replace') else self.model._data
            rows = []
            for source in g.source_refs(source_data):
                prior = self.model._cuts.get(g.slot(source))
                rows.append(dict(required=source, issuer=source['owner'],
                    current=None if cut_state in ('missing','unknown') else copy.deepcopy(source),
                    state=cut_state,
                    serial=str(cut_serial if cut_serial is not None else (prior[0]+1 if prior else 1))))
            cut = dict(rows=g.ordered(rows), observed_at=now if cut_observed is None else cut_observed,
                       valid_from=0, expires_at=cut_expires)
        q = dict(issuer=self.config['owner'], actor=copy.deepcopy(self.config['actor']),
            scope=copy.deepcopy(self.config['scope']), purpose=copy.deepcopy(self.config['purpose']),
            idempotency=idempotency or 'ct51-command-' + str(self.sequence),
            expected=self.model._head if expected=='current' else expected,
            now=now, action=action, inputs_digest=g.digest(dict(data=data,cut=cut)))
        auth = None
        if action!='inspect' and authorized:
            auth = dict(issuer='BP03 Authorization Authority',
                source=ref('authorization-decision', self.config['owner_id'], 'BP03 Authorization Authority',
                           str(self.sequence)), command=g.digest(dict(config=self.config,request=q)),
                outcome=outcome, valid_from=0, expires_at=1000)
        return dict(request=q, data=copy.deepcopy(data), cut=cut, authorization=auth)

    def apply(self, action='issue', *, envelope=None, fail_at=None, **kwargs):
        return self.model.apply(envelope or self.envelope(action, **kwargs),
            package=str(self.package.path), environment=self.environment_model,
            environment_assessment=self.environment_assessment,
            test_environments=self.test_environments,
            predecessor_packages=self.predecessor_packages, fail_at=fail_at)

    def consume(self, receipt):
        return self.model.consume(receipt, self.model._now, package=str(self.package.path),
            environment=self.environment_model, environment_assessment=self.environment_assessment,
            test_environments=self.test_environments,
            predecessor_packages=self.predecessor_packages)


class GateContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        g.check_source()

    def setUp(self):
        base = g.launcher.REPO/'plans/contract_foundation/.checks'
        base.mkdir(parents=True,exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix='ct51-gate-',dir=base)
        self.addCleanup(self.temporary.cleanup)
        up49.TEMP_ROOT = Path(self.temporary.name)
        self.package = up49.Builder()
        self.addCleanup(self.package.__exit__, None, None, None)

    def rejected(self, call, code=None, model=None):
        before=model.snapshot() if model is not None else None
        with self.assertRaises(g.Rejection) as error:call()
        if code is not None:self.assertEqual(error.exception.code,code)
        if model is not None:self.assertEqual(model.snapshot(),before)
        return error.exception

    def test_contract_gate_actual_package_issue_inspect_consume(self):
        b=Builder(self.package)
        issued=b.apply()
        self.assertTrue(issued['applied'])
        self.assertEqual(issued['status'],'passed')
        self.assertIsNotNone(issued['publication'])
        self.assertEqual(b.model.resolve(issued['result'])['payload']['outcome'],'passed')
        inspected=b.apply('inspect')
        self.assertEqual(inspected['status'],'passed')
        self.assertEqual(b.consume(inspected['receipt'])['status'],'passed')
        no_grants(self,issued);no_grants(self,inspected)

    def test_closed_catalog_definition_and_group_ownership(self):
        self.assertEqual(len(g.CATALOG),13)
        for gate,(branch,preds,groups) in g.CATALOG.items():
            with self.subTest(gate=gate):
                b=Builder(self.package,gate,create_model=False)
                p=b.definition['payload']
                self.assertEqual((p['gate'],p['subject_branch'],p['predecessor_gates']),
                                 (gate,branch,preds))
                self.assertEqual({x['group'] for x in p['obligations']},set(groups))
                self.assertEqual(b.definition['ref']['owner'],g.DEFINITION_OWNER)
                omitted=copy.deepcopy(p);omitted['obligations']=omitted['obligations'][:-1]
                self.rejected(lambda:g.make_definition('bad',omitted),'catalog-obligation-closure')
                if preds:
                    wrong=copy.deepcopy(p);wrong['predecessor_gates']=list(reversed(preds)) if len(preds)>1 else []
                    self.rejected(lambda:g.make_definition('bad',wrong),'catalog-branch-predecessors')

    def test_definition_rejects_wrong_blueprint_and_usage_relabel(self):
        b=Builder(self.package,create_model=False)
        p=copy.deepcopy(b.definition['payload']);p['blueprint']['revision']='forged'
        self.rejected(lambda:g.make_definition('bad',p),'accepted-blueprint-adrs')
        b=Builder(self.package,'DeploymentQualificationGate',create_model=False)
        p=copy.deepcopy(b.definition['payload'])
        self.assertTrue(all(x['usage']=='deployment' for x in p['obligations']))
        p['obligations'][0]['usage']='none';p['obligations'][0]['environment']=None
        self.rejected(lambda:g.make_definition('bad',p),'required-deployment-evidence')
        b=Builder(self.package,'ModuleAdmissionGate',create_model=False);p=copy.deepcopy(b.definition['payload'])
        row=next(x for x in p['obligations'] if x['group']=='admitted-tests')
        self.assertEqual(row['usage'],'restricted-test')
        row['usage']='none';row['environment']=None
        self.rejected(lambda:g.make_definition('bad',p),'required-test-evidence')

    def test_deployment_group_retains_owner_coverage_with_explicit_test_obligation(self):
        b=Builder(self.package,'DeploymentQualificationGate',create_model=False)
        p=copy.deepcopy(b.definition['payload'])
        test=copy.deepcopy(p['obligations'][0]);test['id']='extra-restricted-test'
        test['usage']='restricted-test';test['environment']=ref('environment-revision','test-environment')
        p['obligations']=g.ordered(p['obligations']+[test])
        made=g.make_definition('mixed-deployment',p)
        self.assertEqual(len(made['payload']['obligations']),len(b.definition['payload']['obligations'])+1)
        removed=copy.deepcopy(p)
        group=test['group']
        for row in removed['obligations']:
            if row['group']==group:row['usage']='restricted-test';row['environment']=test['environment']
        removed['obligations']=g.ordered(removed['obligations'])
        self.rejected(lambda:g.make_definition('missing-deployment',removed),'required-deployment-evidence')

    def test_evidence_failed_unknown_and_checks_are_separate(self):
        b=Builder(self.package)
        base=b.data();failed=copy.deepcopy(base['verdicts']);failed[0]['verdict']='failed'
        data=evidence_with(base,verdicts=failed)
        self.assertEqual(g.assess(data,1,True,b.model.schemas)[1]['outcome'],'failed')
        unknown=copy.deepcopy(failed);unknown[1]['verdict']='unresolved'
        evidence_with(data,verdicts=unknown)
        self.assertEqual(g.assess(data,1,True,b.model.schemas)[1]['outcome'],'unresolved')
        data=evidence_with(b.data(),checks={'authenticity':'invalid'})
        self.assertEqual(g.assess(data,1,True,b.model.schemas)[1]['outcome'],'unresolved')

    def test_evidence_verdict_and_obligation_closure_cannot_be_relabelled(self):
        b=Builder(self.package)
        data=b.data();data['verdicts'][0]['verdict']='failed'
        self.rejected(lambda:g.assess(data,1,True,b.model.schemas),'evidence-verdict-binding')
        data=b.data();payload=copy.deepcopy(data['evidence']['payload'])
        payload['obligations'][0]['evaluator']=ref('evaluator-definition','other')
        data['evidence']=g.record('gate-evidence-check',g.TRUST_OWNER,'evidence-one',payload)
        self.rejected(lambda:g.assess(data,1,True,b.model.schemas),'evidence-obligation-closure')
        data=b.data();data['verdicts']=data['verdicts'][:-1]
        self.rejected(lambda:g.assess(data,1,True,b.model.schemas),'verdict-closure')

    def test_external_applicability_exact_recompute_and_unknown_input(self):
        b=Builder(self.package);data=b.data()
        self.assertEqual(data['applicability']['ref']['owner'],g.APPLICABILITY_OWNER)
        forged=copy.deepcopy(data);forged['applicability']['payload']['mapping_digest']=g.digest('forged')
        self.rejected(lambda:g.assess(forged,1,True,b.model.schemas),'record-digest')
        forged=copy.deepcopy(data)
        forged['applicability']=g.record('gate-applicability',g.APPLICABILITY_OWNER,
            forged['applicability']['ref']['id'],dict(forged['applicability']['payload'],
                mapping_digest=g.digest('forged')))
        self.rejected(lambda:g.assess(forged,1,True,b.model.schemas),'applicability-owner-content')
        data['applicability']=g.applicability(data['definition'],data['subject'],
            g.documents(data['documents'],data['subject'],b.model.schemas),data['mapping'],1,False,b.model.schemas)
        self.assertEqual(g.assess(data,1,True,b.model.schemas)[1]['outcome'],'unresolved')

    def test_definition_evidence_and_result_have_distinct_owners(self):
        b=Builder(self.package);data=b.data();r=b.apply(envelope=b.envelope(data=data))
        self.assertEqual(data['definition']['ref']['owner'],g.DEFINITION_OWNER)
        self.assertEqual(data['applicability']['ref']['owner'],g.APPLICABILITY_OWNER)
        self.assertEqual(data['evidence']['ref']['owner'],g.TRUST_OWNER)
        self.assertEqual(b.model.resolve(r['result'])['ref']['owner'],b.config['owner'])
        self.assertEqual(b.model.resolve(r['result'])['payload']['evidence'],data['evidence']['ref'])
        self.assertEqual(b.model.resolve(r['result'])['payload']['applicability'],data['applicability']['ref'])
        self.assertEqual(b.model.resolve(r['publication'])['payload']['delivery'],'untransported')
        no_grants(self,r)

    def test_missing_or_corrupted_actual_package_is_atomic(self):
        b=Builder(self.package);data=b.data();envelope=b.envelope(data=data)
        index=self.package.path/'index.json';original=index.read_bytes()
        index.write_bytes(original+b' ')
        self.rejected(lambda:b.apply(envelope=envelope),model=b.model)
        index.write_bytes(original)
        bad=copy.deepcopy(data);bad['documents'][0]['id']='tampered'
        self.rejected(lambda:b.apply(envelope=b.envelope(data=bad)),model=b.model)

    def test_source_missing_unknown_revoked_and_owner_mismatch(self):
        for state in ('missing','unknown','revoked'):
            with self.subTest(state=state):
                b=Builder(self.package);out=b.apply(envelope=b.envelope(cut_state=state))
                self.assertTrue(out['applied']);self.assertEqual(out['status'],'unresolved')
                no_grants(self,out)
        b=Builder(self.package);q=b.envelope();q['cut']['rows'][0]['issuer']='wrong owner'
        q['cut']['rows']=g.ordered(q['cut']['rows'])
        resign_envelope(b.config,q)
        self.rejected(lambda:b.apply(envelope=q),'source-issuer',b.model)

    def test_denied_issue_does_not_claim_result_or_source(self):
        b=Builder(self.package)
        first=b.apply(envelope=b.envelope(outcome='deny'))
        self.assertFalse(first['applied']);self.assertIsNone(first['result'])
        self.assertEqual(b.model._cuts,{})
        recovered=b.apply()
        self.assertTrue(recovered['applied']);self.assertEqual(recovered['status'],'passed')

    def test_request_cas_idempotency_and_crash_boundaries(self):
        b=Builder(self.package);q=b.envelope();before=b.model.snapshot()
        with self.assertRaises(g.SimulatedCrash) as error:b.apply(envelope=q,fail_at='before_commit')
        self.assertFalse(error.exception.committed);self.assertEqual(b.model.snapshot(),before)
        with self.assertRaises(g.SimulatedCrash) as error:b.apply(envelope=q,fail_at='after_commit')
        self.assertTrue(error.exception.committed)
        after=b.model.snapshot();self.assertEqual(b.apply(envelope=q),b.model._replays[q['request']['idempotency']]['result'])
        self.assertEqual(b.model.snapshot(),after)
        stale=b.envelope(expected=None)
        self.rejected(lambda:b.apply(envelope=stale),'expected-current',b.model)

    def test_replace_revoke_and_old_receipt_not_current(self):
        b=Builder(self.package);first=b.apply();receipt=b.apply('inspect')['receipt']
        self.assertEqual(b.consume(receipt)['status'],'passed')
        replaced=b.apply('replace')
        self.assertNotEqual(first['result'],replaced['result'])
        self.rejected(lambda:b.consume(receipt),'fresh-consumption',b.model)
        revoked=b.apply('revoke');self.assertTrue(revoked['applied'])
        self.assertEqual(revoked['status'],'unresolved')
        no_grants(self,revoked)

    def test_detached_history_snapshot_and_record_do_not_mutate_owner(self):
        b=Builder(self.package);r=b.apply();before=b.model.snapshot()
        b.model.history()[0]['request']['issuer']='forged'
        b.model.snapshot()['_result']=None
        b.model.resolve(r['result'])['payload']['outcome']='failed'
        self.assertEqual(b.model.snapshot(),before)
        corrupt=copy.deepcopy(b.model.history());corrupt[0]['request']['issuer']='forged'
        self.rejected(lambda:g.Model(b.config,corrupt))

    def test_closed_schema_numeric_unicode_and_extra_fields(self):
        b=Builder(self.package)
        for value in (True,1.0,-1):
            with self.subTest(value=value):
                q=b.envelope();q['request']['now']=value
                self.rejected(lambda:b.apply(envelope=q),model=b.model)
        q=b.envelope();q['request']['idempotency']='noncanonical\ud800'
        self.rejected(lambda:b.apply(envelope=q),model=b.model)
        q=b.envelope();q['request']['unexpected']='secret'
        self.rejected(lambda:b.apply(envelope=q),model=b.model)
        oversized=b.envelope();oversized['data']['untrusted-large-rows']=['x'*1024 for _ in range(8192)]
        self.rejected(lambda:b.apply(envelope=oversized),'frame-limit',b.model)

    def test_extension_zero_targets_is_explicit_without_activation_grant(self):
        b=Builder(self.package,'ExtensionFreezeGate')
        self.assertEqual(self.package.documents['ExtensionQualificationSubjectRevision']['content']['target_declaration'],
                         g.s.target_declaration())
        self.assertEqual(g.s.target_declaration()['members'],[])
        data=b.data(mapping=protected_mapping('ExtensionFreezeGate'))
        out=b.apply(envelope=b.envelope(data=data))
        self.assertEqual(out['status'],'passed')
        no_grants(self,out)
        self.assertEqual(b.model.resolve(out['result'])['payload']['predecessors'],[])

    def test_extension_missing_dependency_projection_is_unresolved(self):
        b=Builder(self.package,'ExtensionFreezeGate')
        data=b.data()
        self.assertEqual(data['applicability']['payload']['status'],'unresolved')
        out=b.apply(envelope=b.envelope(data=data))
        self.assertEqual(out['status'],'unresolved')
        no_grants(self,out)

    def test_module_formal_scope_missing_cannot_issue_formal_admission(self):
        b=Builder(self.package,'ModuleAdmissionGate')
        self.assertIsNone(self.package.documents['ModulePackageRevision']['content']['formal_scope'])
        data=b.data()
        app,payload=g.assess(data,1,True,b.model.schemas)
        self.assertEqual((app['payload']['status'],payload['outcome']),('unresolved','unresolved'))
        self.assertEqual(next(x['usage'] for x in data['definition']['payload']['obligations']
                              if x['group']=='admitted-tests'),'restricted-test')

    def test_missing_module_and_evaluation_mappings_do_not_invent_predecessors(self):
        for gate in ('DeploymentQualificationGate','ProductionReadinessGate'):
            with self.subTest(gate=gate):
                b=Builder(self.package,gate)
                data=b.data()
                self.assertEqual(data['applicability']['payload']['status'],'unresolved')
                self.assertEqual(data['applicability']['payload']['inputs_current'],True)
                self.assertGreaterEqual(len(data['applicability']['payload']['predecessors']),0)

    def test_kernel_freeze_recomputes_all_eight_exact_predecessors(self):
        root=self.package.references['KernelBaselineRevision']
        context,_=self.package.materialize('KernelBaselineRevision')
        row=proof_chain(self.package,'KernelFreezeGate',root,context,{})
        expected=['ContractArtifactGate','ApplicationDependencyLockGate',
            'ApplicationBaselineGate','PlatformIntegrationGate','ExtensionFreezeGate',
            'ReliabilityGate','SecurityGate','CompatibilityEvolutionGate']
        self.assertEqual([x['assessment']['definition']['payload']['gate']
                          for x in row['assessment']['predecessors']],expected)
        self.assertEqual(len(row['result']['payload']['predecessors']),8)
        self.assertTrue(all(x['status']=='passed' for x in row['result']['payload']['predecessors']))
        self.assertEqual(row['result']['payload']['outcome'],'passed')
        b=Builder(self.package,'KernelFreezeGate',subject=root,context=context)
        result=b.apply(envelope=b.envelope(data=row['assessment']))
        self.assertEqual(result['status'],'passed')
        no_grants(self,result)

    def test_kernel_predecessor_omission_order_and_recomputed_content(self):
        root=self.package.references['KernelBaselineRevision']
        context,_=self.package.materialize('KernelBaselineRevision')
        row=proof_chain(self.package,'KernelFreezeGate',root,context,{})
        b=Builder(self.package,'KernelFreezeGate',subject=root,context=context)
        missing=copy.deepcopy(row['assessment']);missing['predecessors'].pop()
        self.rejected(lambda:g.assess(missing,1,True,b.model.schemas),'predecessor-closure')
        swapped=copy.deepcopy(row['assessment'])
        swapped['predecessors'][:2]=swapped['predecessors'][1::-1]
        self.rejected(lambda:g.assess(swapped,1,True,b.model.schemas),'predecessor-composition')
        forged=copy.deepcopy(row['assessment'])
        prior=forged['predecessors'][0]
        altered=dict(prior['result']['payload'],outcome='failed')
        prior['result']=g.record('gate-result',prior['result']['ref']['owner'],
            prior['result']['ref']['id'],altered,prior['result']['ref']['revision'])
        self.rejected(lambda:g.assess(forged,1,True,b.model.schemas),'predecessor-recomputed-content')

    def test_kernel_wrong_freeze_branch_and_content_are_not_promoted(self):
        b=Builder(self.package,'KernelFreezeGate')
        data=b.data();data['subject']=self.package.references['DeploymentRevision']
        self.rejected(lambda:g.assess(data,1,True,b.model.schemas))
        root=self.package.references['KernelBaselineRevision']
        context,_=self.package.materialize('KernelBaselineRevision')
        row=proof_chain(self.package,'KernelFreezeGate',root,context,{})
        altered=copy.deepcopy(row['assessment'])
        prior=altered['predecessors'][0]
        prior['assessment']['definition']['payload']['gate']='EvaluationGate'
        self.rejected(lambda:g.assess(altered,1,True,b.model.schemas))

    def test_kernel_conditional_extension_exact_baseline_integration(self):
        root=self.package.references['KernelBaselineRevision']
        context,_=self.package.materialize('KernelBaselineRevision')
        base=self.package.references['ApplicationBaselineRevision']
        integration=self.package.references['PlatformIntegrationRevision']
        dependent=g.mapping_projection('gate-extension-dependencies',
            'BP02 qualification authority','extension-dependencies',
            dict(state='depends',baseline=base,integration=integration))
        rows=proof_chain(self.package,'KernelFreezeGate',root,context,{},
                         {'ExtensionFreezeGate':dict(extension=dependent,modules=None,
                                                       evaluation=None,compatibility=None)})
        self.assertEqual(rows['result']['payload']['outcome'],'passed')
        b=Builder(self.package,'KernelFreezeGate',subject=root,context=context)
        command=b.envelope(data=rows['assessment'])
        frame_size=len(g.common.rfc8785.dumps(command))
        self.assertTrue(2097152<frame_size<=4194304)
        applied=b.apply(envelope=command)
        self.assertEqual(applied['status'],'passed')
        no_grants(self,applied)
        alt_base=self.package.add_extra('ApplicationBaselineRevision','other-baseline',
            copy.deepcopy(self.package.documents['ApplicationBaselineRevision']['content']))
        alt_body=copy.deepcopy(self.package.documents['PlatformIntegrationRevision']['content'])
        alt_body['baseline']=alt_base
        alt_integration=self.package.add_extra('PlatformIntegrationRevision','other-integration',alt_body)
        wrong=g.mapping_projection('gate-extension-dependencies',
            'BP02 qualification authority','alternate-dependencies',
            dict(state='depends',baseline=alt_base,integration=alt_integration))
        ext=proof_chain(self.package,'ExtensionFreezeGate',
            self.package.references['ExtensionQualificationSubjectRevision'],context,{},
            {'ExtensionFreezeGate':dict(extension=wrong,modules=None,
                                        evaluation=None,compatibility=None)})
        bad=copy.deepcopy(rows['assessment'])
        bad['predecessors'][4]=ext
        self.rejected(lambda:g.assess(bad,1,True,g.Schemas()),'kernel-extension-composition')

    def test_conclusive_failed_predecessor_is_preserved_but_unknown_takes_priority(self):
        root=self.package.references['ApplicationDependencyLockRevision']
        context,_=self.package.materialize('ApplicationDependencyLockRevision')
        row=proof_chain(self.package,'ApplicationDependencyLockGate',root,context,{})
        prior=row['assessment']['predecessors'][0]
        failed=copy.deepcopy(prior['assessment'])
        verdicts=copy.deepcopy(failed['verdicts']);verdicts[0]['verdict']='failed'
        evidence_with(failed,verdicts=verdicts)
        app,payload=g.assess(failed,1,True,g.Schemas())
        failed_row=dict(assessment=failed,applicability=app,
            result=g.record('gate-result','BP05 Gate Result Authority','failed-contract',payload))
        dependent=copy.deepcopy(row['assessment']);dependent['predecessors'][0]=failed_row
        self.assertEqual(g.assess(dependent,1,True,g.Schemas())[1]['outcome'],'failed')
        expired=copy.deepcopy(failed);expired['expires_at']=2
        app,payload=g.assess(expired,1,True,g.Schemas())
        dependent['predecessors'][0]=dict(assessment=expired,applicability=app,
            result=g.record('gate-result','BP05 Gate Result Authority','expired-failed-contract',payload))
        self.assertEqual(g.assess(dependent,2,True,g.Schemas())[1]['outcome'],'unresolved')
        unknown=copy.deepcopy(prior['assessment'])
        evidence_with(unknown,checks={'integrity':'unknown'})
        app,payload=g.assess(unknown,1,True,g.Schemas())
        dependent['predecessors'][0]=dict(assessment=unknown,applicability=app,
            result=g.record('gate-result','BP05 Gate Result Authority','unknown-contract',payload))
        self.assertEqual(g.assess(dependent,1,True,g.Schemas())[1]['outcome'],'unresolved')

    def test_mapping_record_integrity_precedes_applicability(self):
        b=Builder(self.package,'ExtensionFreezeGate')
        mapping=protected_mapping('ExtensionFreezeGate')
        mapping['extension']['state']='depends'
        self.rejected(lambda:b.data(mapping=mapping),'mapping-integrity')
        mapping=protected_mapping('ExtensionFreezeGate')
        mapping['extension']['ref']['digest']=g.digest('wrong')
        self.rejected(lambda:b.data(mapping=mapping),'mapping-integrity')

    def test_result_status_unresolved_when_definition_or_evidence_expires(self):
        b=Builder(self.package)
        expired=evidence_with(b.data(),expires_at=1)
        self.assertEqual(g.assess(expired,1,True,b.model.schemas)[1]['outcome'],'unresolved')
        p=copy.deepcopy(b.definition['payload']);p['expires_at']=1
        new=g.make_definition('expires-now',p)
        data=b.data(definition=new)
        self.assertEqual(g.assess(data,1,True,b.model.schemas)[1]['outcome'],'unresolved')

    def test_inspect_requires_fresh_cut_and_consumption_does_not_grant(self):
        b=Builder(self.package);b.apply()
        late=b.apply('inspect',cut_observed=0)
        self.assertEqual(late['status'],'unresolved')
        no_grants(self,b.consume(late['receipt']))
        current=b.apply('inspect')
        self.assertEqual(current['status'],'passed')
        self.assertEqual(b.consume(current['receipt'])['status'],'passed')
        self.rejected(lambda:b.model.consume(current['receipt'],b.model._now+1,
                      package=str(self.package.path)),'fresh-consumption',b.model)

    def test_source_serial_stale_and_authorization_equivocation(self):
        b=Builder(self.package);b.apply()
        b.apply('replace')
        head=b.model._head
        stale=b.apply('replace',cut_serial=1)
        self.assertEqual(stale['status'],'unresolved')
        self.assertNotEqual(stale['head'],head)
        q=b.envelope('replace');q['authorization']['source']['revision']='1'
        q['authorization']['source']['digest']=g.digest(['authorization-decision',
             'BP03 Authorization Authority',b.config['owner_id'],'1'])
        self.rejected(lambda:b.apply(envelope=q),'authorization-equivocation',b.model)

    def test_wrong_actor_scope_and_authority_are_closed(self):
        b=Builder(self.package)
        q=b.envelope();q['request']['actor']['principal'][-1]='p3';resign_envelope(b.config,q)
        self.rejected(lambda:b.apply(envelope=q),'request-owner-context',b.model)
        q=b.envelope();q['authorization']['issuer']='another authority'
        self.rejected(lambda:b.apply(envelope=q),model=b.model)

    def test_real_ct50_environment_binds_deployment_unresolved_result(self):
        env,receipt=deployment_environment(self.package)
        b=Builder(self.package,'DeploymentQualificationGate')
        b.environment_model=env.model;b.environment_assessment=receipt
        data=b.data()
        self.assertEqual(data['environment'],env.model._environment)
        self.assertEqual(data['applicability']['payload']['status'],'unresolved')
        result=b.apply(envelope=b.envelope(data=data,now=2))
        self.assertTrue(result['applied']);self.assertEqual(result['status'],'unresolved')
        no_grants(self,result)
        inspected=env.inspect();b.environment_assessment=inspected['assessment']
        current=b.apply('inspect',now=3)
        self.assertEqual(current['status'],'unresolved')
        no_grants(self,b.consume(current['receipt']))

    def test_environment_receipt_must_be_fresh_for_issue_inspect_and_consume(self):
        env,receipt=deployment_environment(self.package)
        b=Builder(self.package,'DeploymentQualificationGate')
        b.environment_model=env.model;b.environment_assessment=receipt
        b.apply(envelope=b.envelope(now=2))
        env.inspect()
        self.rejected(lambda:b.apply('inspect',now=3),'assessment-current',b.model)
        b.environment_assessment=env.inspect(now=3)['assessment']
        inspected=b.apply('inspect',now=3)
        self.assertEqual(inspected['status'],'unresolved')
        env.inspect(now=3)
        self.rejected(lambda:b.consume(inspected['receipt']),'assessment-current',b.model)
        env.inspect(now=4)
        self.rejected(lambda:b.consume(inspected['receipt']),'clock-rollback',b.model)

    def test_wrong_environment_owner_or_purpose_cannot_satisfy_deployment(self):
        env,receipt=deployment_environment(self.package)
        b=Builder(self.package,'DeploymentQualificationGate')
        b.environment_model=env.model;b.environment_assessment=receipt
        wrong=up50.Builder(name='another-environment',usage='deployment')
        wrong.config['purpose']=b.config['purpose'];wrong.model=g.e.Model(wrong.config)
        wrong.document=wrong.environment();wrong.create();other=wrong.inspect()
        b.environment_model=wrong.model;b.environment_assessment=other['assessment']
        self.rejected(lambda:b.apply(envelope=b.envelope(now=2)),'environment-model',b.model)

    def test_evaluation_requires_exact_deployment_predecessor_with_live_environment(self):
        env,receipt=deployment_environment(self.package)
        b=Builder(self.package,'EvaluationGate')
        b.environment_model=env.model;b.environment_assessment=receipt
        deployment=self.package.references['DeploymentRevision']
        prior=proof_chain(self.package,'DeploymentQualificationGate',deployment,b.context,{})
        self.assertEqual(prior['result']['payload']['outcome'],'unresolved')
        data=b.data(predecessors=[prior]);result=b.apply(envelope=b.envelope(data=data,now=2))
        self.assertEqual(result['status'],'unresolved')
        self.assertEqual(b.model.resolve(result['result'])['payload']['predecessors'][0]['status'],'unresolved')
        no_grants(self,result)

    def test_readiness_unsatisfied_evaluation_requires_failed_evidence(self):
        env,receipt=deployment_environment(self.package)
        b=Builder(self.package,'ProductionReadinessGate')
        b.environment_model=env.model;b.environment_assessment=receipt
        evaldoc=self.package.documents['EvaluationSubjectRevision']
        mapping=dict(extension=None,modules=None,compatibility=None,
            evaluation=g.mapping_projection('gate-evaluation-map','BP05 Evaluation Authority',
                'evaluation-outcome',dict(deployment=b.subject,subject=evaldoc,
                    decision=ref('evaluation-decision','evaluation-one','BP05 Evaluation Authority'),
                    status='unsatisfied')))
        data=b.data(mapping=mapping)
        self.assertEqual(data['applicability']['payload']['status'],'required')
        self.rejected(lambda:g.assess(data,2,True,b.model.schemas),'predecessor-closure')
        dep=proof_chain(self.package,'DeploymentQualificationGate',b.subject,b.context,{})
        ev=proof_chain(self.package,'EvaluationGate',self.package.references['EvaluationSubjectRevision'],b.context,{})
        data['predecessors']=[dep,ev]
        self.rejected(lambda:g.assess(data,2,True,b.model.schemas),'evaluation-verdict-conflict')
        rows=copy.deepcopy(data['verdicts'])
        target=next(x for x in data['definition']['payload']['obligations'] if x['group']=='evaluation-satisfied')
        next(x for x in rows if x['id']==target['id'])['verdict']='failed'
        evidence_with(data,verdicts=rows)
        self.assertEqual(g.assess(data,2,True,b.model.schemas)[1]['outcome'],'unresolved')

    def test_readiness_external_evaluation_package_must_physically_resolve(self):
        env,receipt=deployment_environment(self.package)
        b=Builder(self.package,'ProductionReadinessGate')
        b.environment_model=env.model;b.environment_assessment=receipt
        evaldoc=self.package.documents['EvaluationSubjectRevision']
        mapping=dict(extension=None,modules=None,compatibility=None,
            evaluation=g.mapping_projection('gate-evaluation-map','BP05 Evaluation Authority',
                'evaluation-outcome',dict(deployment=b.subject,subject=evaldoc,
                    decision=ref('evaluation-decision','evaluation-one','BP05 Evaluation Authority'),
                    status='unsatisfied')))
        dep=proof_chain(self.package,'DeploymentQualificationGate',b.subject,b.context,{})
        evref=self.package.references['EvaluationSubjectRevision']
        external=up49.Builder();self.addCleanup(external.__exit__,None,None,None)
        deployment=copy.deepcopy(self.package.documents['DeploymentRevision']['content'])
        external.add('DeploymentRevision',deployment)
        evaluation_body=copy.deepcopy(evaldoc['content'])
        external.add('EvaluationSubjectRevision',evaluation_body)
        self.assertEqual(external.references['EvaluationSubjectRevision'],evref)
        external_context,_=external.materialize('EvaluationSubjectRevision')
        evaluation=proof_chain(external,'EvaluationGate',evref,external_context,{})
        data=b.data(mapping=mapping,predecessors=[dep,evaluation])
        rows=copy.deepcopy(data['verdicts'])
        target=next(x for x in data['definition']['payload']['obligations'] if x['group']=='evaluation-satisfied')
        next(x for x in rows if x['id']==target['id'])['verdict']='failed'
        evidence_with(data,verdicts=rows)
        command=b.envelope(data=data,now=2)
        self.rejected(lambda:b.apply(envelope=command),'missing-predecessor-package',b.model)
        b.predecessor_packages={evref['digest']:str(external.path)}
        result=b.apply(envelope=command)
        self.assertEqual(result['status'],'unresolved')
        no_grants(self,result)


CASES=sorted(name for name in vars(GateContractTests) if name.startswith('test_'))


def run_cases():
    manifest=g.common.read_json(g.ROOT/'fixtures/cases.json')
    names=[row['id'] for row in manifest['cases']]
    if names!=CASES or set(names)!={x for x in dir(GateContractTests) if x.startswith('test_')}:
        raise AssertionError('fixture-test-closure')
    passed=[]
    for name in names:
        case=GateContractTests(name);result=unittest.TestResult();case.run(result)
        if not result.wasSuccessful():raise AssertionError(name+': '+repr(result.errors+result.failures))
        passed.append(name)
    return dict(scenarios=len(passed),passed=passed)
