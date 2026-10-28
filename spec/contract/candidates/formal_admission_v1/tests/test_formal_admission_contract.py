"""CT45 finite formal-admission observations and activation-set proposals."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_formal_admission as v

sys.modules['validate_module_lifecycle'] = v.m
ct39 = v.launcher.load_checked('_ct45_module_fixtures',
    v.ROOT.parent / 'module_lifecycle_v1/tests/test_module_lifecycle_contract.py',
    '9528c3f20845ce02ae833ba83dfa348ec8b9d2a74a00c3b84b9459baec3b55d6')
c = v.c


def ext(kind, name='one', revision='1'):
    return dict(kind=kind, id=name, revision=revision,
                digest=c.digest([kind, name, revision]))


class Builder:
    def __init__(self, owner_id='formal-one'):
        self.mod = ct39.Builder(purpose='formal', initialize=False)
        self.mod.define(); self.mod.package()
        cfg = self.mod.cfg
        self.config = dict(owner_id=owner_id, actor=copy.deepcopy(cfg['actor']),
            scope=copy.deepcopy(cfg['scope']), lineage=copy.deepcopy(cfg['lineage']),
            capability=copy.deepcopy(cfg['capability']), policy=ext('formal-admission-policy'),
            clock=copy.deepcopy(cfg['clock']), epoch=cfg['epoch'], inputs=v.contract_inputs())
        self.model = v.Model(self.config)
        self.seq = 0
        self.subject = self.subject_row()

    def module_proof(self):
        return dict(config=copy.deepcopy(self.mod.cfg), history=self.mod.m.history())

    def subject_row(self, revision='1', **changes):
        package = self.mod.m.resolve(self.mod.packages['1'])
        definition = self.mod.m.resolve(package['definition'])
        body = dict(scope=copy.deepcopy(self.config['scope']), package=self.mod.packages['1'],
            source=package['source'], content_digest=package['content_digest'], profiles=[],
            kernel=ext('kernel-baseline'), contract=definition['contract_interfaces'][0],
            freeze=ext('kernel-freeze-decision'), module_gate=ext('module-admission-gate-result'),
            environment=ext('environment-revision'),
            reviews=dict(license=package['license'], supply_chain=package['supply_chain'],
                security=ext('security-review'), compatibility=ext('compatibility-review'),
                evidence=ext('evidence-bundle')),
            support_policy=ext('module-support-policy'),
            upgrade_policy=definition['upgrade_policy'], exit_policy=definition['exit_policy'],
            expires_at=1000)
        body.update(changes)
        return c.record('formal-admission-subject', self.config['owner_id'], body, revision)

    def member(self, name='one', admission=None, package=None, environment=None, scope=None):
        admission = admission or self.model._admission or ext('formal-admission')
        package = package or self.subject['payload']['package']
        environment = environment or self.subject['payload']['environment']
        scope = copy.deepcopy(scope or self.config['scope'])
        instance = ext('provider-instance', name)
        installation = ext('module-installation', name)
        installed = dict(ref=ext('module-decision', name+'-installed'), issuer=v.m.OWNER,
            purpose='formal', admission=admission, package=package, environment=environment,
            scope=scope, installation=installation, action='finish')
        enabled = dict(ref=ext('module-decision', name+'-enabled'), issuer=v.m.OWNER,
            purpose='formal', admission=admission, package=package, environment=environment,
            scope=scope, installation=installation, action='enable')
        configured = dict(ref=ext('provider-configuration-decision', name),
            issuer='BP02-ProviderLifecycle', purpose='formal', admission=admission,
            package=package, environment=environment, scope=scope,
            installation=installation, enabling=enabled['ref'],
            configuration=ext('provider-configuration', name),
            binding=ext('provider-binding', name), action='configure')
        activated = dict(ref=ext('provider-activation-decision', name),
            issuer='BP02-ProviderLifecycle', purpose='formal', admission=admission,
            package=package, environment=environment, scope=scope,
            installation=installation, enabling=enabled['ref'],
            configuration_decision=configured['ref'], configuration=configured['configuration'],
            binding=configured['binding'], instance=instance, action='activate')
        return dict(instance=instance, package=package, admission=admission,
            installation=installed, enabling=enabled, configuration=configured,
            activation=activated, dependencies=[])

    def proposal_row(self, revision='1', members=None, required='auto', **changes):
        if members is None: members=[]
        if required == 'auto': required=v.ordered([x['instance'] for x in members])
        body=dict(scope=copy.deepcopy(self.config['scope']), kernel=ext('kernel-baseline'),
            contract=self.subject['payload']['contract'], freeze=ext('kernel-freeze-decision'),
            environment=copy.deepcopy(self.subject['payload']['environment']),
            application_closure=ext('application-kernel-closure'),
            requirements=ext('activation-requirements'), required_instances=required,
            members=sorted(members,key=lambda x:v.common.canonical_json(x['instance'])),
            expires_at=1000)
        body.update(changes)
        return c.record('formal-activation-set-proposal',self.config['owner_id'],body,revision)

    def envelope(self, action='admit', data=None, *, module='auto', outcomes=None, omit=(),
                 now=None, expires=None, source_revisions=None, expected='current',
                 idempotency=None, targets=None):
        self.seq += 1
        if data is None:
            if action=='admit': data=dict(subject=self.subject,previous=self.model._admission)
            elif action=='assemble': data=dict(proposal=self.proposal_row(),previous=self.model._proposal)
            else: data=dict(proposal=self.model._proposal)
        if module=='auto': module=self.module_proof() if action=='admit' else None
        e=dict(request=None, guards=[], module=copy.deepcopy(module))
        q=dict(issuer=v.OWNER, actor=copy.deepcopy(self.config['actor']),
            scope=copy.deepcopy(self.config['scope']), purpose='formal',
            policy=copy.deepcopy(self.config['policy']), clock=copy.deepcopy(self.config['clock']),
            epoch=self.config['epoch'], action=action, data=copy.deepcopy(data),
            idempotency=idempotency or 'ct45-command-'+str(self.seq),
            expected=self.model._head if expected=='current' else expected,
            now=max(self.model._now+1,1) if now is None else now, inputs=[],
            proof_cut=v.proof_cut(module), targets=copy.deepcopy(v.target_baseline() if targets is None else targets))
        e['request']=q
        selected=[]
        for role in v.roles(action):
            if role in omit: continue
            prior=self.model._sources.get(role)
            revision=(source_revisions or {}).get(role,int(prior['revision'])+1 if prior else 1)
            source=ext('formal-'+role+'-input',c.digest(['ct45.source',self.model.config_digest,role]),str(revision))
            selected.append((role,source,(outcomes or {}).get(role,'permit')))
        q['inputs']=v.ordered([dict(role=role,source=source) for role,source,_ in selected])
        for role,source,outcome in selected:
            old=self.model._guard_heads.get(role)
            auth=v.authority(role)
            payload=dict(role=role,issuer=auth['id'],authority=auth,
                config_digest=self.model.config_digest,
                command_digest=v.command_digest(self.model.config_digest,q),purpose='formal',
                source=source,previous=old,outcome=outcome,observed_at=0,
                expires_at=(expires or {}).get(role,1000))
            e['guards'].append(c.record('formal-admission-input',
                c.digest(['ct45.input',self.model.config_digest,role]),payload,
                str(int(old['revision'])+1 if old else 1)))
        return e

    def apply(self, action='admit', *, fail_at=None, **options):
        return self.model.apply(self.envelope(action,**options),fail_at=fail_at)

    def decision(self,result): return self.model.resolve(result['decision'])


class FormalAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()

    def reject(self,b,e,code=None):
        before=b.model.snapshot(); history=copy.deepcopy(b.model._history); original=copy.deepcopy(e)
        with self.assertRaises(v.Rejection) as caught: b.model.apply(e)
        if code is not None: self.assertEqual(caught.exception.code,code)
        self.assertEqual(b.model.snapshot(),before)
        self.assertEqual(b.model._history,history)
        self.assertEqual(e,original)

    def test_registered_package_all_permit_is_still_unresolved(self):
        b=Builder(); result=b.apply()
        decision=b.decision(result)
        self.assertEqual(decision['outcome'],'unresolved')
        self.assertEqual(decision['subject'],b.subject['ref'])
        self.assertEqual(decision['verdicts']['freeze_contract'],'unknown')
        self.assertEqual(decision['verdicts']['module_gate_contract'],'unknown')
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_empty_complete_set_is_only_a_proposal(self):
        b=Builder(); result=b.apply('assemble')
        self.assertEqual(b.decision(result)['outcome'],'unresolved')
        self.assertEqual(b.decision(result)['formal_set'],None)
        self.assertEqual(b.model.status()['proposal'],b.proposal_row()['ref'])
        self.assertIsNone(b.model.status()['formal_set'])
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_missing_package_proof_records_unknown_without_admission(self):
        b=Builder(); result=b.apply(module=None)
        decision=b.decision(result)
        self.assertEqual(decision['verdicts']['package'],'unknown')
        self.assertEqual(decision['outcome'],'unresolved')
        self.assertFalse(result['formal_admission'])

    def test_unknown_bp05_verification_dominates_negative_protected_input(self):
        b=Builder(); result=b.apply(outcomes={'license':'refuse','security':'refuse'})
        verdicts=b.decision(result)['verdicts']
        self.assertEqual(verdicts['license'],'refuse')
        self.assertEqual(verdicts['security'],'refuse')
        self.assertEqual(verdicts['freeze_contract'],'unknown')
        self.assertEqual(b.decision(result)['outcome'],'unresolved')

    def test_claimed_freeze_gate_evidence_cannot_issue_formal_admission(self):
        b=Builder(); result=b.apply()
        decision=b.decision(result)
        self.assertEqual(decision['verdicts']['freeze'],'permit')
        self.assertEqual(decision['verdicts']['module_gate'],'permit')
        self.assertEqual(decision['verdicts']['evidence'],'permit')
        self.assertEqual(decision['outcome'],'unresolved')
        self.assertFalse(result['platform_gate'])

    def test_package_content_source_contract_reviews_and_policies_bind(self):
        for field,change,code in (
            ('content',{'content_digest':c.digest('other-content')},'package-content'),
            ('source',{'source':ext('package-source','other')},'package-content'),
            ('contract',{'contract':ext('contract-interface','other')},'package-contract'),
            ('review',{'reviews':dict(license=ext('license-review','other'),
                supply_chain=ext('supply-chain-review'), security=ext('security-review'),
                compatibility=ext('compatibility-review'),evidence=ext('evidence-bundle'))},'package-reviews'),
            ('upgrade',{'upgrade_policy':ext('module-upgrade-policy','other')},'package-policy'),
            ('exit',{'exit_policy':ext('module-exit-policy','other')},'package-policy')):
            with self.subTest(field=field):
                b=Builder(); subject=b.subject_row(**change)
                self.reject(b,b.envelope(data=dict(subject=subject,previous=None)),code)

    def test_package_dependency_registration_cannot_be_claimed_from_failed_registration(self):
        b=Builder()
        row,deps=b.mod.package_rows('2',dependency_revision='2')
        with self.assertRaises(v.Rejection) as caught:
            b.mod.apply('package',dict(package=row,dependencies=deps))
        self.assertEqual(caught.exception.code,'unsupported-dependency')
        subject=b.subject_row(package=row['ref'], source=row['payload']['source'],
            content_digest=row['payload']['content_digest'])
        self.reject(b,b.envelope(data=dict(subject=subject,previous=None)),'owned-reference')
        refused,deps=b.mod.package_rows('2')
        denied=b.mod.apply('package',dict(package=refused,dependencies=deps),
                           outcomes={'authorization':'refuse'})
        self.assertNotEqual(b.mod.decision(denied),'registered')
        self.assertEqual(b.mod.m.history()[-1]['request']['data']['package'],refused)
        self.assertNotIn(c.key(refused['ref']),b.mod.m._records)
        subject=b.subject_row(package=refused['ref'], source=refused['payload']['source'],
            content_digest=refused['payload']['content_digest'])
        self.reject(b,b.envelope(data=dict(subject=subject,previous=None)),'owned-reference')

    def test_real_profile_is_not_public_target_admission(self):
        b=Builder(); profile=copy.deepcopy(b.mod.cap.request['surface'])
        subject=b.subject_row(profiles=[profile])
        result=b.apply(data=dict(subject=subject,previous=None))
        self.assertEqual(b.decision(result)['verdicts']['public_profiles'],'refuse')
        self.assertEqual(b.decision(result)['outcome'],'unresolved')

    def test_subject_scope_and_expiry_do_not_become_positive(self):
        b=Builder(); other=copy.deepcopy(b.config['scope']); other['principal']=ext('principal','other')
        subject=b.subject_row(scope=other)
        self.reject(b,b.envelope(data=dict(subject=subject,previous=None)),'subject-scope')
        late=b.subject_row(expires_at=1)
        result=b.apply(data=dict(subject=late,previous=None),now=1)
        self.assertEqual(b.decision(result)['verdicts']['expiry'],'unknown')

    def test_subject_previous_and_history_prefix_are_exact(self):
        b=Builder(); b.apply()
        self.reject(b,b.envelope(data=dict(subject=b.subject,previous=None)),'admission-predecessor')
        proof=b.module_proof(); proof['history']=proof['history'][:1]
        self.reject(b,b.envelope(module=proof),'module-history-rollback')

    def test_subject_revision_rollback_is_unknown_not_new_fact(self):
        b=Builder(); old=b.subject
        b.apply()
        newer=b.subject_row('2',expires_at=900)
        b.apply(data=dict(subject=newer,previous=b.model._admission))
        result=b.apply(data=dict(subject=old,previous=b.model._admission))
        self.assertEqual(b.decision(result)['verdicts']['subject'],'unknown')

    def test_protected_missing_expired_and_refused_inputs_remain_unresolved(self):
        for state in ('missing','expired','refused'):
            with self.subTest(state=state):
                b=Builder()
                options=({'omit':('environment',)} if state=='missing' else
                    {'expires':{'environment':1},'now':1} if state=='expired' else
                    {'outcomes':{'environment':'refuse'}})
                result=b.apply(**options)
                expected='unknown' if state!='refused' else 'refuse'
                self.assertEqual(b.decision(result)['verdicts']['environment'],expected)
                self.assertEqual(b.decision(result)['outcome'],'unresolved')

    def test_target_declaration_is_exact_and_cannot_be_reinterpreted(self):
        b=Builder()
        for change in ({'members':[ext('profile','invented')]}, {'section':'different'},
                       {'blueprint_digest':'sha256:'+'0'*64}):
            with self.subTest(change=change):
                target=v.target_baseline(); target.update(change)
                self.reject(b,b.envelope(targets=target),'accepted-target-declaration')
        self.assertEqual(v.target_baseline()['members'],[])

    def test_catalog_and_contract_input_projection_are_locked(self):
        v.check_source()
        b=Builder(); bad=copy.deepcopy(b.config)
        bad['inputs']['contract_digest']='sha256:'+'0'*64
        with self.assertRaises(v.Rejection) as caught: v.Model(bad)
        self.assertEqual(caught.exception.code,'architecture-contract-inputs')
        original=v.common.read_json
        def altered(path):
            value=original(path)
            if str(path).endswith('/formal_admission_v1/catalog.json'):
                value=copy.deepcopy(value); value['sources']=[]
            return value
        with patch.object(v.common,'read_json',side_effect=altered):
            with self.assertRaises(v.Rejection) as caught: v.check_source()
        self.assertEqual(caught.exception.code,'source-projection-drift')

    def test_claimed_complete_single_member_chain_is_only_a_proposal(self):
        b=Builder(); b.apply(); member=b.member()
        result=b.apply('assemble',data=dict(proposal=b.proposal_row(members=[member]),previous=None))
        decision=b.decision(result)
        self.assertEqual(decision['outcome'],'unresolved')
        self.assertEqual(decision['verdicts']['freeze_contract'],'unknown')
        self.assertEqual(decision['verdicts']['formal_chain_verification'],'unknown')
        self.assertIsNone(decision['formal_set'])
        self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_consume_cannot_promote_claimed_set_or_empty_set(self):
        for member_count in (0,1):
            with self.subTest(member_count=member_count):
                b=Builder(); b.apply(); members=[b.member()] if member_count else []
                b.apply('assemble',data=dict(proposal=b.proposal_row(members=members),previous=None))
                result=b.apply('consume')
                self.assertEqual(b.decision(result)['outcome'],'unresolved')
                self.assertIsNone(b.decision(result)['formal_set'])
                self.assertIsNone(b.model.status()['formal_set'])
                self.assertFalse(any(result[k] for k in v.NO_GRANTS))

    def test_missing_requirements_closure_or_required_vector_is_unknown(self):
        for field in ('freeze','application_closure','requirements','required_instances'):
            with self.subTest(field=field):
                b=Builder(); row=b.proposal_row(**{field:None})
                result=b.apply('assemble',data=dict(proposal=row,previous=None))
                self.assertEqual(b.decision(result)['verdicts']['closure'],'unknown')
                self.assertEqual(b.decision(result)['outcome'],'unresolved')

    def test_incomplete_required_instance_vector_rejects_atomically(self):
        b=Builder(); b.apply(); member=b.member()
        row=b.proposal_row(members=[member],required=[])
        self.reject(b,b.envelope('assemble',data=dict(proposal=row,previous=None)),
                    'incomplete-activation-set')

    def test_duplicate_or_unsorted_members_reject(self):
        b=Builder(); b.apply(); a,beta=b.member('a'),b.member('b')
        canonical=sorted([a,beta],key=lambda x:v.common.canonical_json(x['instance']))
        for members in ([a,a],list(reversed(canonical))):
            with self.subTest(members=[x['instance']['id'] for x in members]):
                row=b.proposal_row(members=members,required=v.ordered([x['instance'] for x in members]))
                # Preserve the adversarial order rather than helper canonicalization.
                payload=copy.deepcopy(row['payload']); payload['members']=members
                row=c.record('formal-activation-set-proposal',b.config['owner_id'],payload)
                self.reject(b,b.envelope('assemble',data=dict(proposal=row,previous=None)),
                            'member-set')

    def test_mixed_test_step_or_omitted_step_is_not_a_formal_chain(self):
        b=Builder(); b.apply(); member=b.member()
        wrong=copy.deepcopy(member); wrong['installation']['purpose']='restricted-test'
        omitted=copy.deepcopy(member); del omitted['activation']
        for value in (wrong,omitted):
            with self.subTest(value=list(value)):
                row=b.proposal_row(members=[value])
                self.reject(b,b.envelope('assemble',data=dict(proposal=row,previous=None)),'schema')

    def test_step_owner_and_kind_are_exact(self):
        for step,change in (('installation',{'issuer':'BP02-FormalAdmission'}),
                            ('activation',{'ref':ext('module-decision','wrong')})):
            with self.subTest(step=step):
                b=Builder(); b.apply(); member=b.member()
                member[step].update(change)
                row=b.proposal_row(members=[member])
                self.reject(b,b.envelope('assemble',data=dict(proposal=row,previous=None)),
                            'chain-owner-kind')

    def test_each_step_must_bind_same_admission_package_scope_environment(self):
        for step,field,value,code in (
            ('enabling','admission',ext('formal-admission','other'),'chain-admission-package'),
            ('configuration','package',ext('module-package','other'),'chain-admission-package'),
            ('activation','environment',ext('environment-revision','other'),'chain-scope-environment')):
            with self.subTest(step=step,field=field):
                b=Builder(); b.apply(); member=b.member()
                member[step][field]=value
                row=b.proposal_row(members=[member])
                self.reject(b,b.envelope('assemble',data=dict(proposal=row,previous=None)),code)

    def test_step_predecessors_and_configuration_binding_are_exact(self):
        for step,field,value,code in (
            ('configuration','enabling',ext('module-decision','unrelated'),'chain-predecessor'),
            ('activation','configuration_decision',ext('provider-configuration-decision','unrelated'),'chain-predecessor'),
            ('activation','binding',ext('provider-binding','unrelated'),'activation-configuration-instance')):
            with self.subTest(step=step,field=field):
                b=Builder(); b.apply(); member=b.member()
                member[step][field]=value
                row=b.proposal_row(members=[member])
                self.reject(b,b.envelope('assemble',data=dict(proposal=row,previous=None)),code)

    def test_conflicting_shared_decision_across_instances_rejects(self):
        b=Builder(); b.apply(); a,beta=b.member('a'),b.member('b')
        beta['enabling']['ref']=a['enabling']['ref']
        beta['configuration']['enabling']=a['enabling']['ref']
        beta['activation']['enabling']=a['enabling']['ref']
        row=b.proposal_row(members=[a,beta])
        self.reject(b,b.envelope('assemble',data=dict(proposal=row,previous=None)),
                    'chain-decision-rebind')

    def test_two_instances_may_share_identical_module_decisions_without_formal_set(self):
        b=Builder(); b.apply(); a,beta=b.member('a'),b.member('b')
        beta['installation']=copy.deepcopy(a['installation'])
        beta['enabling']=copy.deepcopy(a['enabling'])
        for step in ('configuration','activation'):
            beta[step]['installation']=a['installation']['installation']
            beta[step]['enabling']=a['enabling']['ref']
        row=b.proposal_row(members=[a,beta])
        result=b.apply('assemble',data=dict(proposal=row,previous=None))
        self.assertEqual(b.decision(result)['outcome'],'unresolved')
        self.assertIsNone(b.decision(result)['formal_set'])

    def test_duplicate_or_unsorted_dependencies_reject(self):
        for dependencies in ([ext('dependency','same')]*2,
                             [ext('dependency','z'),ext('dependency','a')]):
            with self.subTest(dependencies=dependencies):
                b=Builder(); b.apply(); member=b.member(); member['dependencies']=dependencies
                row=b.proposal_row(members=[member])
                self.reject(b,b.envelope('assemble',data=dict(proposal=row,previous=None)),
                            'dependency-set')

    def test_proposal_previous_revision_and_consume_head_are_exact(self):
        b=Builder(); self.reject(b,b.envelope('consume',data=dict(
            proposal=ext('formal-activation-set-proposal','absent'))),'proposal-current')
        b.apply('assemble')
        self.reject(b,b.envelope('assemble',data=dict(proposal=b.proposal_row('2'),previous=None)),
                    'proposal-predecessor')
        self.reject(b,b.envelope('consume',data=dict(proposal=ext('formal-activation-set-proposal','other'))),
                    'proposal-current')

    def test_expired_proposal_is_unknown_and_cannot_be_consumed_positive(self):
        b=Builder(); row=b.proposal_row(expires_at=1)
        result=b.apply('assemble',data=dict(proposal=row,previous=None),now=1)
        self.assertEqual(b.decision(result)['verdicts']['proposal'],'unknown')
        consumed=b.apply('consume')
        self.assertEqual(b.decision(consumed)['verdicts']['proposal'],'unknown')

    def test_guard_owner_and_time_are_protected(self):
        b=Builder(); e=b.envelope()
        row=copy.deepcopy(e['guards'][0]); row['payload']['issuer']='BP02-FormalAdmission'
        e['guards'][0]=c.record('formal-admission-input',row['ref']['id'],
            row['payload'],row['ref']['revision'])
        self.reject(b,e,'guard-owner')
        other=Builder(); result=other.apply(expires={'environment':1},now=1)
        self.assertEqual(other.decision(result)['verdicts']['environment'],'unknown')

    def test_guard_source_identity_and_command_binding_reject(self):
        b=Builder(); e=b.envelope()
        row=copy.deepcopy(e['guards'][0]); row['payload']['command_digest']=c.digest('other-command')
        e['guards'][0]=c.record('formal-admission-input',row['ref']['id'],
            row['payload'],row['ref']['revision'])
        self.reject(b,e,'guard-binding')
        e=b.envelope(); row=copy.deepcopy(e['guards'][0])
        row['payload']['source']['id']='other-source'
        e['request']['inputs']=v.ordered([dict(role=x['payload']['role'],source=x['payload']['source'])
            if x is not e['guards'][0] else dict(role=row['payload']['role'],source=row['payload']['source'])
            for x in e['guards']])
        for item in e['guards']:
            body=copy.deepcopy(item['payload'])
            if item is e['guards'][0]: body=row['payload']
            body['command_digest']=v.command_digest(b.model.config_digest,e['request'])
            e['guards'][e['guards'].index(item)]=c.record('formal-admission-input',item['ref']['id'],body,item['ref']['revision'])
        self.reject(b,e,'source-identity')

    def test_source_subject_rebind_and_equivocation_reject(self):
        b=Builder(); b.apply('assemble')
        b.apply('consume')
        e=b.envelope('consume',source_revisions={'effects':2},
                     outcomes={'effects':'refuse'})
        self.reject(b,e,'source-equivocation')
        different=b.proposal_row('2',expires_at=900)
        e=b.envelope('assemble',data=dict(proposal=different,previous=b.model._proposal),
                     source_revisions={'effects':1})
        self.reject(b,e,'source-subject-rebind')

    def test_known_source_highwater_does_not_restore_old_permit(self):
        b=Builder(); b.apply('assemble')
        b.apply('consume'); b.apply('consume')
        result=b.apply('consume',source_revisions={'effects':2})
        self.assertEqual(b.decision(result)['verdicts']['effects'],'unknown')

    def test_guard_head_revision_and_request_input_cut_are_exact(self):
        b=Builder(); e=b.envelope()
        e['request']['inputs']=[]
        self.reject(b,e,'request-input-cut')
        e=b.envelope(); row=copy.deepcopy(e['guards'][0]); row['payload']['previous']=ext('formal-admission-input','old')
        e['guards'][0]=c.record('formal-admission-input',row['ref']['id'],row['payload'])
        self.reject(b,e,'guard-current-chain')

    def test_global_cas_exact_replay_and_payload_conflict(self):
        b=Builder(); e=b.envelope(); first=b.model.apply(e)
        before=b.model.snapshot()
        self.assertEqual(b.model.apply(copy.deepcopy(e)),first)
        self.assertEqual(b.model.snapshot(),before)
        self.reject(b,b.envelope('admit',expected=None),'expected-current')
        different=b.envelope('admit',idempotency=e['request']['idempotency'])
        self.reject(b,different,'idempotency-payload-conflict')

    def test_pre_and_post_commit_crash_are_atomic_and_replayable(self):
        b=Builder(); e=b.envelope()
        before=b.model.snapshot()
        with self.assertRaises(v.SimulatedCrash) as pre:
            b.model.apply(e,fail_at='before_commit')
        self.assertFalse(pre.exception.committed)
        self.assertEqual(b.model.snapshot(),before)
        with self.assertRaises(v.SimulatedCrash) as post:
            b.model.apply(e,fail_at='after_commit')
        self.assertTrue(post.exception.committed)
        after=b.model.snapshot()
        self.assertNotEqual(after,before)
        self.assertEqual(b.model.apply(copy.deepcopy(e))['current'],b.model._head)
        self.assertEqual(b.model.snapshot(),after)

    def test_detached_reads_and_owned_state_tamper_fail_closed(self):
        b=Builder(); b.apply()
        before=b.model.snapshot()
        status=b.model.status(); history=b.model.history()
        decision=b.model.resolve(status['admission_observation'])
        status['admission_observation']=None
        history[0]['request']['targets']['members']=[ext('profile','forged')]
        decision['outcome']='admitted'
        self.assertEqual(b.model.snapshot(),before)
        b.model._sources['authorization']=ext('formal-authorization-input','tampered')
        with self.assertRaises(v.Rejection) as caught: b.model.status()
        self.assertEqual(caught.exception.code,'owned-state-integrity')

    def test_strict_numeric_reference_and_closed_request_reject(self):
        b=Builder()
        for now,code in ((1.0,'integer-only'),(True,'schema')):
            with self.subTest(now=now): self.reject(b,b.envelope(now=now),code)
        e=b.envelope(); e['request']['policy']['digest']+='\n'
        self.reject(b,e,'schema')
        e=b.envelope(); e['request']['unreviewed']='yes'
        self.reject(b,e,'schema')

    def test_bounded_proof_and_history_reject_without_unbounded_replay(self):
        b=Builder(); e=b.envelope()
        e['module']['history']=[{} for _ in range(33)]
        e['request']['proof_cut']=v.proof_cut(e['module'])
        self.reject(b,e,'module-proof-limit')
        with self.assertRaises(v.Rejection) as caught:
            v.Model(b.config,history=[{} for _ in range(17)])
        self.assertEqual(caught.exception.code,'history-limit')


CASES = {
    'registered-package-claims-unresolved':'test_registered_package_all_permit_is_still_unresolved',
    'empty-set-only-proposal':'test_empty_complete_set_is_only_a_proposal',
    'missing-package-proof':'test_missing_package_proof_records_unknown_without_admission',
    'unknown-over-negative':'test_unknown_bp05_verification_dominates_negative_protected_input',
    'claimed-gate-not-authority':'test_claimed_freeze_gate_evidence_cannot_issue_formal_admission',
    'package-content-review-policy-binding':'test_package_content_source_contract_reviews_and_policies_bind',
    'failed-dependency-registration':'test_package_dependency_registration_cannot_be_claimed_from_failed_registration',
    'profile-not-public-target':'test_real_profile_is_not_public_target_admission',
    'subject-scope-expiry':'test_subject_scope_and_expiry_do_not_become_positive',
    'subject-predecessor-module-prefix':'test_subject_previous_and_history_prefix_are_exact',
    'subject-version-rollback':'test_subject_revision_rollback_is_unknown_not_new_fact',
    'missing-expired-refused-input':'test_protected_missing_expired_and_refused_inputs_remain_unresolved',
    'exact-zero-target-declaration':'test_target_declaration_is_exact_and_cannot_be_reinterpreted',
    'catalog-and-inputs-locked':'test_catalog_and_contract_input_projection_are_locked',
    'claimed-member-only-proposal':'test_claimed_complete_single_member_chain_is_only_a_proposal',
    'consume-no-formal-promotion':'test_consume_cannot_promote_claimed_set_or_empty_set',
    'missing-closure-requirements':'test_missing_requirements_closure_or_required_vector_is_unknown',
    'incomplete-required-vector':'test_incomplete_required_instance_vector_rejects_atomically',
    'duplicate-unsorted-members':'test_duplicate_or_unsorted_members_reject',
    'test-formal-chain-mixing':'test_mixed_test_step_or_omitted_step_is_not_a_formal_chain',
    'step-owner-kind':'test_step_owner_and_kind_are_exact',
    'step-admission-package-scope-env':'test_each_step_must_bind_same_admission_package_scope_environment',
    'step-causality-config-binding':'test_step_predecessors_and_configuration_binding_are_exact',
    'conflicting-shared-step-decision':'test_conflicting_shared_decision_across_instances_rejects',
    'identical-shared-module-decisions':'test_two_instances_may_share_identical_module_decisions_without_formal_set',
    'dependency-order-closure':'test_duplicate_or_unsorted_dependencies_reject',
    'proposal-predecessor-head':'test_proposal_previous_revision_and_consume_head_are_exact',
    'proposal-expiry':'test_expired_proposal_is_unknown_and_cannot_be_consumed_positive',
    'guard-owner-expiry':'test_guard_owner_and_time_are_protected',
    'guard-source-command-binding':'test_guard_source_identity_and_command_binding_reject',
    'source-rebind-equivocation':'test_source_subject_rebind_and_equivocation_reject',
    'source-highwater':'test_known_source_highwater_does_not_restore_old_permit',
    'guard-head-input-cut':'test_guard_head_revision_and_request_input_cut_are_exact',
    'global-cas-replay':'test_global_cas_exact_replay_and_payload_conflict',
    'transaction-crash':'test_pre_and_post_commit_crash_are_atomic_and_replayable',
    'detached-owned-state':'test_detached_reads_and_owned_state_tamper_fail_closed',
    'strict-numeric-encoding-schema':'test_strict_numeric_reference_and_closed_request_reject',
    'bounded-proof-history':'test_bounded_proof_and_history_reject_without_unbounded_replay',
}


def run_cases():
    expected=v.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    assert expected==list(CASES)
    tests=FormalAdmissionTests()
    for method in CASES.values(): getattr(tests,method)()
    return dict(cases=len(CASES),**v.NO_GRANTS)
