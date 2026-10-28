"""CT44 finite admission and explicit zero-target qualification assertions."""
import copy
import sys
import unittest

import validate_test_qualification as v

sys.modules['validate_provider_lifecycle'] = v.up
ct40 = v.launcher.load_checked('_ct44_provider_lifecycle_fixtures',
    v.ROOT.parent / 'provider_lifecycle_v1/tests/test_provider_lifecycle_contract.py',
    'd835b40e33dc0538eb930ea1010efb476082c006e26d5a8819c7442b974b9fb2')
c = v.c


def ext(kind, name='one', revision='1'):
    return dict(kind=kind, id=name, revision=revision,
                digest=c.digest([kind, name, revision]))


class Builder:
    def __init__(self, deployment='service', authority='admission', owner_id=None):
        self.provider = ct40.Builder(deployment='service', initialize=False)
        self.deployment = deployment
        identity = owner_id or authority+'-one'
        # Distinct deployments own distinct immutable configuration identities.
        self.provider.cfg['provider_id'] = 'provider-'+identity
        if deployment == 'package':
            self.provider.mod.define()
            self.provider.mod.package()
            definition = self.provider.mod.m.resolve(self.provider.mod.m._definition)
            deployment_row = dict(kind='package',
                package=self.provider.mod.packages['1'],
                contract=definition['contract_interfaces'][0],
                module_configuration=ext('module-configuration'))
            self.configuration = self.provider.configuration_row(deployment=deployment_row)
        else:
            self.configuration = self.provider.configuration_row()
        cfg = self.provider.cfg
        self.config = dict(authority=authority, owner_id=identity,
            resource=ext('test-resource',identity), actor=copy.deepcopy(cfg['actor']),
            scope=copy.deepcopy(cfg['scope']), lineage=copy.deepcopy(cfg['lineage']),
            capability=copy.deepcopy(cfg['capability']), provider=copy.deepcopy(cfg['provider']),
            policy=ext('test-qualification-policy'), clock=ext('clock'), epoch='epoch-one',
            inputs=v.contract_inputs())
        self.model = v.Model(self.config)
        self.seq = 0
        self.subject = self.subject_row() if authority == 'admission' else None

    def module_proof(self):
        if self.deployment != 'package': return None
        return dict(config=copy.deepcopy(self.provider.mod.cfg),
                    history=self.provider.mod.m.history())

    def subject_row(self, revision='1', **changes):
        if self.deployment == 'package':
            package = self.provider.mod.m.resolve(self.provider.mod.packages['1'])
            source, digest = package['source'], package['content_digest']
            license_review, supply_review = package['license'], package['supply_chain']
        else:
            source = ext('integration-source')
            digest = c.digest(['service-content', source])
            license_review, supply_review = ext('license-review'), ext('supply-chain-review')
        body = dict(issuer=v.OWNERS['admission'], scope=copy.deepcopy(self.config['scope']),
            configuration=copy.deepcopy(self.configuration),
            surface=copy.deepcopy(self.provider.surface), source=source, source_digest=digest,
            reviews=dict(license=license_review, supply_chain=supply_review,
                         security=ext('security-review')),
            environment=ext('environment-revision'), fixture=ext('test-fixture'),
            test_purpose=ext('test-purpose'), test_data=ext('synthetic-test-data'),
            limits=dict(network='none', filesystem='inert-only', processes=0,
                max_bytes=8192, max_seconds=60, resources=ext('resource-limits'),
                credentials='none', isolation=ext('isolation-policy'),
                data_policy=ext('data-policy')),
            expires_at=1000, cleanup_owner=ext('cleanup-owner'),
            reconciliation_owner=ext('reconciliation-owner'))
        body.update(changes)
        return c.record('restricted-test-subject', self.config['owner_id'], body, revision)

    def envelope(self, action='admit', data=None, *, module='auto', admissions=None,
                 outcomes=None, omit=(), now=None, purpose='restricted-test',
                 expires=None, source_revisions=None, expected='current', idempotency=None):
        self.seq += 1
        if data is None:
            if action == 'admit': data = dict(subject=self.subject, previous=self.model._admission)
            elif action == 'consume': data = dict(subject=self.subject, admission=self.model._admission)
            elif action == 'begin_test': data = dict(subject=self.subject,
                admission=self.model._admission, execution=ext('witness-execution', 'run-'+str(self.seq)))
            elif action == 'qualify': data = dict(previous=self.model._qualification,
                surface=copy.deepcopy(self.provider.surface), reports=[])
            else: raise AssertionError('reconcile requires exact observation')
        if module == 'auto': module = self.module_proof() if action in ('admit','consume','begin_test') else None
        e = dict(request=None, guards=[], module=copy.deepcopy(module),
                 admissions=copy.deepcopy(admissions or []))
        q = dict(issuer=v.OWNERS[self.config['authority']], actor=copy.deepcopy(self.config['actor']),
            scope=copy.deepcopy(self.config['scope']), purpose=purpose,
            policy=copy.deepcopy(self.config['policy']), clock=copy.deepcopy(self.config['clock']),
            epoch=self.config['epoch'], action=action, data=copy.deepcopy(data),
            idempotency=idempotency or 'ct44-command-'+str(self.seq),
            expected=self.model._head if expected == 'current' else expected,
            now=max(self.model._now+1,1) if now is None else now, inputs=[], proof_cut='')
        e['request'] = q
        q['proof_cut'] = v.proof_cut(e)
        selected = []
        for role in v.roles(action):
            if role in omit: continue
            old = self.model._sources.get(role)
            number = (source_revisions or {}).get(role,
                int(old['revision'])+1 if old else 1)
            source = ext('test-'+role+'-input',
                         c.digest(['ct44.source',self.model.config_digest,role]),str(number))
            selected.append((role,source,(outcomes or {}).get(role,'permit')))
        q['inputs'] = v.ordered([dict(role=role,source=source) for role,source,_ in selected])
        for role,source,outcome in selected:
            old = self.model._guard_heads.get(role)
            number = str(int(old['revision'])+1 if old else 1)
            authority = v.authority(role)
            payload = dict(role=role, issuer=authority['id'], authority=authority,
                config_digest=self.model.config_digest,
                command_digest=v.command_digest(self.model.config_digest,q),
                purpose=purpose, source=source, previous=old, outcome=outcome,
                observed_at=0, expires_at=(expires or {}).get(role,1000))
            e['guards'].append(c.record('test-qualification-input',
                c.digest(['ct44.input',self.model.config_digest,role]),payload,number))
        return e

    def apply(self, action='admit', *, fail_at=None, **options):
        return self.model.apply(self.envelope(action,**options),fail_at=fail_at)

    def outcome(self, result): return self.model.resolve(result['decision'])['outcome']

    def cleanup_observation(self, cleanup='complete', effects='converged',
                            reconciliation='auto'):
        intent = self.model._pending
        body = self.model.resolve(intent)
        prior = self.model._cleanup
        number = str(int(prior['revision'])+1 if prior else 1)
        if reconciliation == 'auto': reconciliation = ext('cleanup-reconciliation','cleanup-'+number)
        payload = dict(issuer='BP04-TestCleanup', resource=body['resource'], intent=intent,
            execution=body['execution'], environment=body['environment'], scope=body['scope'],
            cleanup_owner=body['cleanup_owner'], reconciliation_owner=body['reconciliation_owner'],
            previous=prior, cleanup=cleanup, effects=effects, reconciliation=reconciliation,
            observed_at=0, expires_at=1000)
        return c.record('test-cleanup-observation',
            c.digest(['ct44.cleanup',self.config['resource']]),payload,number)

    def reconcile(self, observation=None, **options):
        data = dict(intent=self.model._pending,
                    observation=observation or self.cleanup_observation())
        return self.apply('reconcile',data=data,**options)

    def admission_receipt(self,index):
        execution=ext('witness-execution','report-'+str(index))
        reserved=self.apply('begin_test',data=dict(subject=self.subject,
            admission=self.model._admission,execution=execution))
        assert self.outcome(reserved)=='reserved'
        reconciled=self.reconcile()
        assert self.outcome(reconciled)=='reconciled'
        result=self.apply('consume')
        return dict(config=copy.deepcopy(self.config),history=self.model.history(),
                    receipt=result)

    def exploratory_report(self, admission, index, *, implementation_type='real-thin',
                           engine=None, comparison=None, cleanup='complete',
                           verdict='passed', results='default'):
        subject=admission.subject['payload']
        if results=='default':
            results=[dict(obligation=ext('witness-obligation','obligation-one'),
                applicability='required',rule=None,reason='exact exploratory branch',
                verdict=verdict,evidence=ext('evidence-item','evidence-'+str(index)))]
        payload=dict(issuer='BP05-Witness',purpose='exploratory-restricted-test',
            implementation=ext('implementation-revision','impl-'+str(index)),
            implementation_type=implementation_type,source=ext('implementation-source','impl-'+str(index)),
            subject_source=subject['source'],
            build=ext('implementation-build','impl-'+str(index)),
            dependencies=ext('implementation-dependencies','impl-'+str(index)),
            engine=engine or ext('runtime-engine','engine-'+str(index)),
            state_model=ext('state-model','state-'+str(index)),
            lifetime_model=ext('lifetime-model','lifetime-'+str(index)),
            adapter=ext('adapter-mapping','adapter-'+str(index)),
            consumer=ext('normalized-consumer','consumer-one'),
            surface=copy.deepcopy(subject['surface']),contract=ext('contract-semantics'),
            admission=admission.model._admission,environment=subject['environment'],
            fixture=subject['fixture'],execution=ext('witness-execution','report-'+str(index)),
            comparison=comparison if comparison is not None else ext('environment-comparison'),
            results=results,cleanup=cleanup,evidence=ext('evidence-bundle','bundle-'+str(index)),
            observed_at=0,expires_at=1000,configuration=subject['configuration']['ref'],
            source_digest=subject['source_digest'])
        return c.record('exploratory-witness-report','exploratory-'+str(index),payload)


class TestQualificationTests(unittest.TestCase):
    _examples = None
    def reject(self,b,e,code=None):
        before,history,original=b.model.snapshot(),copy.deepcopy(b.model._history),copy.deepcopy(e)
        with self.assertRaises(v.Rejection) as caught: b.model.apply(e)
        if code is not None: self.assertEqual(caught.exception.code,code)
        self.assertEqual(b.model.snapshot(),before)
        self.assertEqual(b.model._history,history)
        self.assertEqual(e,original)

    def admitted(self,deployment='service'):
        b=Builder(deployment=deployment)
        result=b.apply()
        self.assertEqual(b.outcome(result),'admitted')
        return b

    def exploratory_pair(self):
        qualifier=Builder(authority='qualification')
        if type(self)._examples is None:
            admissions=[];reports=[]
            for index in (1,2):
                owner=Builder(deployment='package' if index==2 else 'service',
                    owner_id='admission-'+str(index))
                self.assertEqual(owner.outcome(owner.apply()),'admitted')
                proof=owner.admission_receipt(index)
                self.assertEqual(owner.outcome(proof['receipt']),'usable')
                admissions.append(proof)
                reports.append(qualifier.exploratory_report(owner,index))
            type(self)._examples=copy.deepcopy((reports,admissions))
        reports,admissions=copy.deepcopy(type(self)._examples)
        return qualifier,[],reports,admissions

    def test_service_admission_then_current_consume_is_test_only(self):
        b = Builder()
        admitted = b.apply()
        self.assertEqual(b.outcome(admitted),'admitted')
        self.assertEqual(b.model.status()['admission'],admitted['decision'])
        consumed = b.apply('consume')
        self.assertEqual(b.outcome(consumed),'usable')
        self.assertFalse(any(consumed[k] for k in v.NO_GRANTS))

    def test_registered_package_admission_has_no_formal_bootstrap(self):
        b = Builder(deployment='package')
        self.assertEqual([x['request']['action'] for x in b.module_proof()['history']],
                         ['define','package'])
        admitted = b.apply()
        self.assertEqual(b.outcome(admitted),'admitted')
        self.assertEqual(b.outcome(b.apply('consume')),'usable')
        self.assertIsNone(b.provider.mod.m.status()['installation'])

    def test_missing_required_input_dominates_conclusive_refusal(self):
        b=Builder()
        result=b.apply(outcomes={'license':'refuse'},omit=('environment',))
        self.assertEqual(b.outcome(result),'unresolved')
        complete=Builder()
        self.assertEqual(complete.outcome(complete.apply(outcomes={'license':'refuse'})),'denied')

    def test_prohibited_business_or_formal_purpose_cannot_admit(self):
        for purpose in ('business','formal'):
            with self.subTest(purpose=purpose):
                b=Builder()
                self.assertEqual(b.outcome(b.apply(purpose=purpose)),'denied')
                self.assertFalse(any(b.model.status()[k] for k in v.NO_GRANTS))

    def test_license_security_and_unsupported_limits_deny(self):
        for role in ('license','supply_chain','security','isolation','credential'):
            with self.subTest(role=role):
                b=Builder()
                self.assertEqual(b.outcome(b.apply(outcomes={role:'refuse'})),'denied')
        for change in (dict(network='unrestricted'),dict(filesystem='unrestricted'),
                       dict(credentials='unrestricted'),dict(max_bytes=0),dict(max_seconds=0)):
            with self.subTest(change=change):
                b=Builder()
                payload=copy.deepcopy(b.subject['payload'])
                payload['limits'].update(change)
                b.subject=c.record('restricted-test-subject',b.config['owner_id'],payload)
                self.assertEqual(b.outcome(b.apply()),'denied')

    def test_expired_subject_and_expired_guard_are_unresolved(self):
        b=Builder()
        payload=copy.deepcopy(b.subject['payload'])
        payload['expires_at']=1
        b.subject=c.record('restricted-test-subject',b.config['owner_id'],payload)
        self.assertEqual(b.outcome(b.apply(now=1)),'unresolved')
        other=Builder()
        self.assertEqual(other.outcome(other.apply(expires={'environment':1},now=1)),'unresolved')

    def test_environment_revision_cannot_roll_back(self):
        b=Builder()
        payload=copy.deepcopy(b.subject['payload'])
        payload['environment']=ext('environment-revision','one','2')
        b.subject=c.record('restricted-test-subject',b.config['owner_id'],payload)
        self.assertEqual(b.outcome(b.apply()),'admitted')
        payload['environment']=ext('environment-revision','one','1')
        b.subject=c.record('restricted-test-subject',b.config['owner_id'],payload,'2')
        self.assertEqual(b.outcome(b.apply()),'unresolved')

    def test_revoked_admission_blocks_old_positive_use(self):
        b=self.admitted()
        old=b.model._admission
        self.assertEqual(b.outcome(b.apply(outcomes={'security':'refuse'})),'denied')
        self.reject(b,b.envelope('consume',data=dict(subject=b.subject,admission=old)),
                    'admission-current')
        self.assertEqual(b.outcome(b.apply('consume')),'denied')

    def test_begin_test_requires_separate_operation_authorization(self):
        b=self.admitted()
        missing=b.apply('begin_test',omit=('operation_authorization',))
        self.assertEqual(b.outcome(missing),'unresolved')
        self.assertIsNone(b.model.status()['pending'])
        permitted=b.apply('begin_test')
        self.assertEqual(b.outcome(permitted),'reserved')
        self.assertIsNotNone(b.model.status()['pending'])
        self.assertFalse(any(permitted[k] for k in v.NO_GRANTS))

    def test_pending_cleanup_blocks_new_test_and_new_subject(self):
        b=self.admitted()
        self.assertEqual(b.outcome(b.apply('begin_test')),'reserved')
        pending=b.model.status()['pending']
        self.assertEqual(b.outcome(b.apply('consume')),'unresolved')
        b.subject=b.subject_row('2',fixture=ext('test-fixture','other'))
        self.assertEqual(b.outcome(b.apply()),'unresolved')
        self.assertEqual(b.model.status()['pending'],pending)

    def test_unknown_cleanup_then_exact_reconciliation_releases_only_reservation(self):
        b=self.admitted()
        b.apply('begin_test')
        intent=b.model._pending
        unknown=b.cleanup_observation('unknown','unknown',None)
        self.assertEqual(b.outcome(b.reconcile(unknown)),'unresolved')
        self.assertEqual(b.model.status()['pending'],intent)
        complete=b.cleanup_observation()
        self.assertEqual(b.outcome(b.reconcile(complete)),'reconciled')
        self.assertIsNone(b.model.status()['pending'])
        self.assertFalse(any(b.model.status()[k] for k in v.NO_GRANTS))

    def test_reconcile_independent_of_revoked_admission(self):
        b=self.admitted()
        b.apply('begin_test')
        old=b.model._admission
        self.assertEqual(b.outcome(b.apply(outcomes={'security':'refuse'})),'unresolved')
        self.assertNotEqual(b.model._admission,old)
        self.assertEqual(b.outcome(b.reconcile()),'reconciled')
        self.assertEqual(b.outcome(b.apply('consume')),'unresolved')

    def test_reconciliation_reference_cannot_rebind_effects(self):
        b=self.admitted()
        b.apply('begin_test')
        ref=ext('cleanup-reconciliation','same')
        first=b.cleanup_observation('unknown','unknown',ref)
        self.assertEqual(b.outcome(b.reconcile(first)),'unresolved')
        second=b.cleanup_observation('complete','converged',ref)
        self.reject(b,b.envelope('reconcile',data=dict(intent=b.model._pending,
                      observation=second)),'reconciliation-rebind')

    def test_package_requires_actual_registration_proof_and_digest(self):
        b=Builder(deployment='package')
        self.assertEqual(b.outcome(b.apply(module=None)),'unresolved')
        changed=b.subject_row('2',source_digest=c.digest('wrong-content'))
        self.reject(b,b.envelope(data=dict(subject=changed,previous=b.model._admission)),
                    'package-source')

    def test_package_history_cannot_roll_back_after_admission(self):
        b=self.admitted('package')
        proof=b.module_proof()
        proof['history']=proof['history'][:1]
        self.reject(b,b.envelope('consume',module=proof),'module-history-rollback')

    def test_package_contract_must_be_in_registered_definition(self):
        b=Builder(deployment='package')
        row=copy.deepcopy(b.configuration)
        body=copy.deepcopy(row['payload'])
        body['deployment']['contract']=ext('contract-interface','unregistered')
        other=c.record('provider-configuration',row['ref']['id'],body,row['ref']['revision'])
        subject=b.subject_row(configuration=other)
        self.reject(b,b.envelope(data=dict(subject=subject,previous=None)),'module-contract')

    def test_service_integration_is_exact_ct10_binding(self):
        b=Builder()
        row=copy.deepcopy(b.configuration)
        body=copy.deepcopy(row['payload'])
        body['deployment']['integration']=ext('integration','wrong')
        bad_config=c.record('provider-configuration',row['ref']['id'],body,row['ref']['revision'])
        bad_subject=b.subject_row(configuration=bad_config)
        self.reject(b,b.envelope(data=dict(subject=bad_subject,previous=None)),
                    'service-integration')

    def test_zero_public_targets_reject_complete_qualification_without_waiver(self):
        b=Builder(authority='qualification')
        result=b.apply('qualify')
        decision=b.model.resolve(result['decision'])
        self.assertEqual(decision['outcome'],'rejected')
        self.assertEqual(decision['target_baseline'],v.target_baseline())
        self.assertEqual(decision['target_baseline']['members'],[])
        self.assertEqual(decision['extension_witness_rows'],[])
        self.assertIsNone(decision['candidate'])
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_zero_target_unknown_input_stays_unresolved_before_refusal(self):
        b=Builder(authority='qualification')
        result=b.apply('qualify',omit=('applicability',),outcomes={'target_current':'refuse'})
        self.assertEqual(b.outcome(result),'unresolved')
        self.assertEqual(b.model.resolve(result['decision'])['extension_witness_rows'],[])

    def test_complete_exploratory_pair_never_becomes_public_candidate(self):
        b,_,reports,proofs=self.exploratory_pair()
        self.assertEqual(proofs[1]['history'][0]['module']['history'][-1]['request']['action'],'package')
        self.assertEqual(reports[1]['payload']['subject_source']['kind'],'package-source')
        result=b.apply('qualify',data=dict(previous=None,surface=b.provider.surface,reports=reports),
                       admissions=proofs,now=4)
        decision=b.model.resolve(result['decision'])
        self.assertEqual(decision['outcome'],'rejected')
        self.assertEqual(decision['exploratory_reports'],[x['ref'] for x in reports])
        self.assertEqual(decision['extension_witness_rows'],[])
        self.assertIsNone(decision['candidate'])

    def test_one_implementation_is_incomplete_even_with_passed_report(self):
        b,_,reports,proofs=self.exploratory_pair()
        result=b.apply('qualify',data=dict(previous=None,surface=b.provider.surface,reports=reports[:1]),
                       admissions=proofs[:1],now=4)
        self.assertEqual(b.outcome(result),'unresolved')

    def test_mock_or_shared_engine_never_qualifies(self):
        for change in ('mock','shared-engine'):
            with self.subTest(change=change):
                b,owners,reports,proofs=self.exploratory_pair()
                payload=copy.deepcopy(reports[1]['payload'])
                if change=='mock':payload['implementation_type']='mock'
                else:payload['engine']=reports[0]['payload']['engine']
                reports[1]=c.record('exploratory-witness-report',reports[1]['ref']['id'],payload)
                result=b.apply('qualify',data=dict(previous=None,surface=b.provider.surface,reports=reports),
                               admissions=proofs,now=4)
                self.assertEqual(b.outcome(result),'rejected')
                self.assertIsNone(b.model.resolve(result['decision'])['candidate'])

    def test_failed_report_rejects_and_unknown_cleanup_remains_unresolved(self):
        for state in ('failed','unknown-cleanup'):
            with self.subTest(state=state):
                b,_,reports,proofs=self.exploratory_pair()
                payload=copy.deepcopy(reports[1]['payload'])
                if state=='failed':payload['results'][0]['verdict']='failed'
                else:payload['cleanup']='unknown'
                reports[1]=c.record('exploratory-witness-report',reports[1]['ref']['id'],payload)
                result=b.apply('qualify',data=dict(previous=None,surface=b.provider.surface,reports=reports),
                               admissions=proofs,now=4)
                self.assertEqual(b.outcome(result),'rejected' if state=='failed' else 'unresolved')

    def test_exploratory_report_proof_must_match_its_admission(self):
        b,_,reports,proofs=self.exploratory_pair()
        e=b.envelope('qualify',data=dict(previous=None,surface=b.provider.surface,reports=reports),
                     admissions=list(reversed(proofs)),now=4)
        self.reject(b,e,'owned-reference')

    def test_same_digest_cannot_replace_exact_admitted_source(self):
        b,_,reports,proofs=self.exploratory_pair()
        payload=copy.deepcopy(reports[1]['payload'])
        payload['subject_source']=ext('package-source','different')
        reports[1]=c.record('exploratory-witness-report',reports[1]['ref']['id'],payload)
        e=b.envelope('qualify',data=dict(previous=None,surface=b.provider.surface,reports=reports),
                     admissions=proofs,now=4)
        self.reject(b,e,'report-source-configuration')

    def test_report_requires_real_reserved_execution_and_independent_authorization(self):
        for missing in ('begin','operation-authorization'):
            with self.subTest(missing=missing):
                b=Builder(authority='qualification')
                owner=self.admitted()
                if missing=='operation-authorization':
                    result=owner.apply('begin_test',data=dict(subject=owner.subject,
                        admission=owner.model._admission,execution=ext('witness-execution','report-1')),
                        omit=('operation_authorization',))
                    self.assertEqual(owner.outcome(result),'unresolved')
                proof=dict(config=copy.deepcopy(owner.config),
                    history=owner.model.history(),receipt=owner.apply('consume'))
                proof['history']=owner.model.history()
                report=b.exploratory_report(owner,1)
                e=b.envelope('qualify',data=dict(previous=None,surface=b.provider.surface,
                    reports=[report]),admissions=[proof],now=owner.model._now)
                self.reject(b,e,'report-execution-intent')

    def test_report_execution_and_cleanup_must_match_reconciled_intent(self):
        b,_,reports,proofs=self.exploratory_pair()
        wrong=copy.deepcopy(reports[0]['payload'])
        wrong['execution']=ext('witness-execution','another-run')
        rows=[c.record('exploratory-witness-report',reports[0]['ref']['id'],wrong),reports[1]]
        self.reject(b,b.envelope('qualify',data=dict(previous=None,surface=b.provider.surface,
            reports=rows),admissions=proofs,now=4),'report-execution-intent')
        owner=self.admitted()
        execution=ext('witness-execution','report-1')
        self.assertEqual(owner.outcome(owner.apply('begin_test',data=dict(subject=owner.subject,
            admission=owner.model._admission,execution=execution))),'reserved')
        self.assertEqual(owner.outcome(owner.apply('consume')),'unresolved')
        proof=dict(config=copy.deepcopy(owner.config),history=owner.model.history(),
            receipt=copy.deepcopy(owner.model._replays[owner.model._history[-1]['request']['idempotency']]['result']))
        report=b.exploratory_report(owner,1)
        self.reject(b,b.envelope('qualify',data=dict(previous=None,surface=b.provider.surface,
            reports=[report]),admissions=[proof],now=owner.model._now),'report-execution-cleanup')

    def test_exploratory_report_prefix_is_immutable(self):
        b,_,reports,proofs=self.exploratory_pair()
        first=b.apply('qualify',data=dict(previous=None,surface=b.provider.surface,reports=reports[:1]),
                      admissions=proofs[:1],now=4)
        self.assertEqual(b.outcome(first),'unresolved')
        e=b.envelope('qualify',data=dict(previous=b.model._qualification,
            surface=b.provider.surface,reports=[]),now=5)
        self.reject(b,e,'report-history-rollback')

    def test_authority_journals_reject_cross_owner_actions(self):
        admission=Builder()
        qual=Builder(authority='qualification')
        wrong=qual.envelope('admit',data=dict(subject=admission.subject,previous=None))
        self.reject(qual,wrong,'owner-action')
        reverse=admission.envelope('qualify',data=dict(previous=None,
            surface=admission.provider.surface,reports=[]))
        self.reject(admission,reverse,'owner-action')

    def test_stale_global_head_and_exact_replay_are_distinct(self):
        b=Builder()
        e=b.envelope()
        first=b.model.apply(e)
        before=b.model.snapshot()
        self.assertEqual(b.model.apply(copy.deepcopy(e)),first)
        self.assertEqual(b.model.snapshot(),before)
        self.reject(b,b.envelope('consume',expected=None),'expected-current')
        different=b.envelope('consume',idempotency=e['request']['idempotency'])
        self.reject(b,different,'idempotency-payload-conflict')

    def test_pre_and_post_commit_crash_preserve_exact_transaction(self):
        b=Builder()
        e=b.envelope()
        before=b.model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as pre:
            b.model.apply(e,fail_at='before_commit')
        self.assertFalse(pre.exception.committed)
        self.assertEqual(b.model.snapshot(),before)
        with self.assertRaises(v.SimulatedCrash) as post:
            b.model.apply(e,fail_at='after_commit')
        self.assertTrue(post.exception.committed)
        after=b.model.snapshot()
        self.assertNotEqual(before,after)
        replay=b.model.apply(copy.deepcopy(e))
        self.assertEqual(replay['current'],b.model._head)
        self.assertEqual(b.model.snapshot(),after)

    def test_reused_source_for_different_subject_rejects_without_mutation(self):
        b=self.admitted()
        stale=b.envelope('consume',source_revisions={'security':1})
        self.reject(b,stale,'source-subject-rebind')
        self.assertEqual(b.outcome(b.apply('consume')),'usable')

    def test_strict_numeric_and_reference_encoding_rejects_atomically(self):
        b=Builder()
        for value,code in ((1.0,'integer-only'),(True,'schema')):
            with self.subTest(value=value):
                e=b.envelope(now=value)
                self.reject(b,e,code)
        e=b.envelope()
        e['request']['policy']['digest']+='\n'
        self.reject(b,e,'schema')

    def test_detached_status_history_and_decision_cannot_mutate_owner(self):
        b=self.admitted()
        before=b.model.snapshot()
        status=b.model.status(); history=b.model.history()
        decision=b.model.resolve(status['admission'])
        status['admission']=None
        history[0]['request']['data']['subject']=None
        decision['outcome']='qualified'
        self.assertEqual(b.model.snapshot(),before)
        self.assertEqual(b.model.resolve(b.model._admission)['outcome'],'admitted')


CASES = {'service-test-only-admission':'test_service_admission_then_current_consume_is_test_only',
         'registered-package-no-formal-bootstrap':'test_registered_package_admission_has_no_formal_bootstrap',
         'unknown-dominates-refusal':'test_missing_required_input_dominates_conclusive_refusal',
         'business-formal-purpose-denied':'test_prohibited_business_or_formal_purpose_cannot_admit',
         'negative-reviews-and-limits':'test_license_security_and_unsupported_limits_deny',
         'expiry-unresolved':'test_expired_subject_and_expired_guard_are_unresolved',
         'environment-rollback':'test_environment_revision_cannot_roll_back',
         'admission-revocation':'test_revoked_admission_blocks_old_positive_use',
         'separate-operation-authorization':'test_begin_test_requires_separate_operation_authorization',
         'pending-blocks-reuse':'test_pending_cleanup_blocks_new_test_and_new_subject',
         'cleanup-reconciliation':'test_unknown_cleanup_then_exact_reconciliation_releases_only_reservation',
         'independent-cleanup-after-revocation':'test_reconcile_independent_of_revoked_admission',
         'reconciliation-ref-rebind':'test_reconciliation_reference_cannot_rebind_effects',
         'actual-package-registration-digest':'test_package_requires_actual_registration_proof_and_digest',
         'module-proof-prefix':'test_package_history_cannot_roll_back_after_admission',
         'package-contract-closure':'test_package_contract_must_be_in_registered_definition',
         'service-integration-exact':'test_service_integration_is_exact_ct10_binding',
         'zero-public-targets':'test_zero_public_targets_reject_complete_qualification_without_waiver',
         'zero-target-unknown-priority':'test_zero_target_unknown_input_stays_unresolved_before_refusal',
         'real-service-package-exploration':'test_complete_exploratory_pair_never_becomes_public_candidate',
         'one-implementation-incomplete':'test_one_implementation_is_incomplete_even_with_passed_report',
         'mock-or-shared-engine':'test_mock_or_shared_engine_never_qualifies',
         'failed-or-unknown-report':'test_failed_report_rejects_and_unknown_cleanup_remains_unresolved',
         'report-admission-binding':'test_exploratory_report_proof_must_match_its_admission',
         'report-source-binding':'test_same_digest_cannot_replace_exact_admitted_source',
         'report-requires-test-intent':'test_report_requires_real_reserved_execution_and_independent_authorization',
         'report-reconciled-execution':'test_report_execution_and_cleanup_must_match_reconciled_intent',
         'report-history-prefix':'test_exploratory_report_prefix_is_immutable',
         'owner-action-separation':'test_authority_journals_reject_cross_owner_actions',
         'global-cas-and-replay':'test_stale_global_head_and_exact_replay_are_distinct',
         'pre-post-commit-crash':'test_pre_and_post_commit_crash_preserve_exact_transaction',
         'source-subject-rebinding':'test_reused_source_for_different_subject_rejects_without_mutation',
         'strict-numeric-and-encoding':'test_strict_numeric_and_reference_encoding_rejects_atomically',
         'detached-read-state':'test_detached_status_history_and_decision_cannot_mutate_owner'}


def run_cases():
    expected = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    assert expected == list(CASES)
    tests = TestQualificationTests()
    for method in CASES.values(): getattr(tests,method)()
    return dict(cases=len(CASES),**v.NO_GRANTS)
