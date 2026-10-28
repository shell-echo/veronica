"""CT41 finite Skill lifecycle and directional mapping, over pinned CT28/CT13/CT09."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_skill_lifecycle as v

c = v.c
sys.modules['validate_skill_safety'] = v.s
sys.modules['validate_capability'] = v.cap
ct28 = v.launcher.load_checked('_ct41_skill_safety_fixtures',
    v.ROOT.parent/'skill_safety_v1/tests/test_skill_safety_contract.py',
    'e2730540362bfa977bef616dad09f87dea9f188b4c6724f3989cf606906d6501')
ct09 = v.launcher.load_checked('_ct41_capability_fixtures',
    v.ROOT.parent/'capability_v1/tests/test_capability_contract.py',
    '086274fa85a6985706d9112d91365ef769b487d03cdc2792cfead894a641cfc8')
SCHEMAS = v.Schemas()
TENANT_SCOPE = ct28.t.scope


def private_scope(suffix='one'):
    return dict(TENANT_SCOPE(suffix),kind='principal',
        principal=['ct02.fixture.principal','fixture.owner','principal-'+suffix])


def ext(kind, name='one', revision='1'):
    return dict(kind=kind, id=name, revision=revision, digest=c.digest([kind,name,revision]))


def replace(value, old, new):
    if value == old: return copy.deepcopy(new)
    if type(value) is dict: return {k:replace(x,old,new) for k,x in value.items()}
    if type(value) is list: return [replace(x,old,new) for x in value]
    return value


def required_roles(action):
    if action in ('deactivate','revoke','map_revoke'): return ['authorization']
    if action == 'uninstall': return ['authorization','cleanup','retained_data']
    if action in ('map','map_consume'): return ['authorization','mapping']
    return ['authorization','admission','access','handling','safety','interpretation',
            'provenance','source_cut','importer','execution']


class Builder:
    def __init__(self, *, domain='skill', executable=False, purpose='restricted-test', initialize=True,
                 owner_id=None, private=False, sibling=False, actor=None):
        self.domain=domain;self.seq=0;self.proof_seq=0;self.safety_history=[]
        self.private=private
        with patch.object(ct28.t,'scope',private_scope if private else TENANT_SCOPE):
            if sibling:
                self.skill_builder=ct28.t.Builder(nested=False)
                sibling_id=['ct02.fixture.principal','fixture.owner','principal-sibling']
                self.skill_builder.lineage['nodes'].append(dict(kind='principal',identity=sibling_id,
                    parent=TENANT_SCOPE()['tenant']))
                self.skill_builder.lineage['authenticated_actors'].append(dict(
                    kind='tenant_principal',identity=sibling_id))
                self.skill_model=ct28.t.v.Model(schemas=ct28.t.SCHEMAS)
                self.skill_builder.publish(self.skill_model)
                self.skill_builder.observe({'root':'script'} if executable else None)
                self.skill_builder.classify(self.skill_model)
            else:
                self.skill_builder,self.skill_model=ct28.t.ready(nested=False,
                    behaviors={'root':'script'} if executable else None)
        self.skill_history=self.skill_model.history()
        self.package=self.skill_model.resolve(self.skill_builder.subject,'skill-revision')
        self.content=dict(package=self.skill_builder.subject,manifest_digest=self.package['manifest_digest'],
            output_closure=copy.deepcopy(self.package['closure']),importer=ext('importer-provenance'),
            importer_module=None,representation=ext('content-representation'),
            source_cut=ext('context-source-cut'),mode=ct28.mode('parse'),execution_boundary=None)
        self.cap_builder=None;self.surface=None;self.target=None
        capability=None
        if domain=='mapping':
            self.cap_builder=ct09.fixture()
            self.cap_builder.lineage=copy.deepcopy(self.skill_builder.lineage)
            for name in ('namespace-scope','surface-scope','consumer-scope'):
                self.cap_builder.edit('scope',name,lambda body:body.update(lineage_digest=c.digest(self.cap_builder.lineage)))
            self.surface=copy.deepcopy(self.cap_builder.request['surface'])
            port=self.surface['port']
            rev=self.cap_builder.add('port-revision',v.cap.port_revision_id(port['id'],'2'),
                dict(port=port,semantic_revision='2',semantics=ext('port-semantics','next')))
            profile=self.cap_builder.add('profile',v.cap.profile_id(rev['id'],'next'),
                dict(port_revision=rev,local_name='next',semantics=ext('profile-semantics','next')))
            self.target=dict(port=port,port_revision=rev,profile=profile)
            capability=self.cap_builder.database()
        self.cfg=dict(lineage=copy.deepcopy(self.skill_builder.lineage),
            scope=private_scope() if private else TENANT_SCOPE(),
            actor=copy.deepcopy(actor or ct28.t.actor()),capability=capability,environment=ext('test-environment') if purpose=='restricted-test' else ext('formal-environment'),
            purpose=purpose,policy=ext('skill-lifecycle-policy'),clock=ext('clock'),epoch='ct41-epoch',
            inputs=v.contract_inputs(),test_context=dict(fixture=ext('test-fixture'),purpose=ext('test-purpose'),
                cleanup_owner=ext('cleanup-owner'),reconciliation_owner=ext('reconciliation-owner'),
                limits=dict(network='none',processes=0,filesystem='inert-only',max_bytes=8192,
                            resources=ext('resource-limits'),credentials='none')),
            domain=domain,owner_id=owner_id or ('skill-one' if domain=='skill' else 'mapping-one'),
            content_purpose='inspect package')
        self.m=v.Model(self.cfg,schemas=SCHEMAS)
        self.initial=self.install() if initialize and domain=='skill' else None

    def _new_safety_context(self, action, mode_name='parse'):
        self.proof_seq+=1
        tag='ct41-'+c.digest([action,mode_name,self.skill_builder.subject])
        with patch.object(ct28.t,'scope',private_scope if self.private else TENANT_SCOPE):
            b=ct28.Builder(action=action,requested_mode=mode_name,
                source_factory=lambda:(self.skill_builder,self.skill_model))
        changed=[];rows=[]
        for row in b.records:
            body=copy.deepcopy(row['payload'])
            for old,new in changed:body=replace(body,old,new)
            if row['ref']['kind']=='skill-safety-evidence':
                body['attestation']=ct28.t.ext('supply-chain-attestation',tag)
            if row['ref']['kind']=='skill-safety-policy':
                for field in ('capabilities','isolation','sources','signers','evidence','dependencies','upstream','mappings'):
                    body[field]=v.s.ordered(body[field])
            fresh=c.record(row['ref']['kind'],row['ref']['id']+'-'+tag,body,row['ref']['revision'])
            changed.append((row['ref'],fresh['ref']));rows.append(fresh)
        b.records=rows
        for old,new in changed:
            b.current=replace(b.current,old,new)
            for attr in ('context','evidence','policy','dependencies','upstream','mappings','coverage'):
                setattr(b,attr,replace(getattr(b,attr),old,new))
        b.upstream=v.s.ordered(b.upstream)
        b.m=v.s.Model(self.skill_history,self.safety_history)
        b.sequence=2*len(self.safety_history)+1
        return b

    def fresh_safety(self,action,*,decision_only=False,mutate=None,mode_name='parse'):
        b=self._new_safety_context(action,mode_name)
        if mutate is not None:mutate(b)
        with patch.object(ct28.t,'scope',private_scope if self.private else TENANT_SCOPE):
            b.apply('decide')
            if not decision_only and b.m.resolve(b.decision,'skill-safety-decision')['outcome']=='satisfied':
                b.apply('consume')
        self.safety_history=b.m.history()
        self.last_safety_context=b
        return dict(skill_history=copy.deepcopy(self.skill_history),
                    history=copy.deepcopy(self.safety_history),decision=copy.deepcopy(b.decision))

    def revise_source(self, raw=b'Updated immutable SKILL.md content'):
        b=self.last_safety_context
        self.skill_builder.root=self.skill_builder.content('root',raw,revision='2')
        self.skill_builder.entries=[dict(name='SKILL.md',content=self.skill_builder.root)]
        self.skill_builder.closure=[self.skill_builder.root]
        with patch.object(ct28.t,'scope',private_scope if self.private else TENANT_SCOPE):
            revised=b.apply('skill',skill_envelope=self.skill_builder.envelope('revise'))['skill_result']
            self.skill_builder.subject=revised['revision'];self.skill_builder.classification=None
            self.skill_builder.observe()
            classified=b.apply('skill',skill_envelope=self.skill_builder.envelope('classify'))['skill_result']
            self.skill_builder.classification=classified['classification']
        self.skill_model=b.m._skill
        self.safety_history=b.m.history()
        self.package=self.skill_model.resolve(self.skill_builder.subject,'skill-revision')
        self.content.update(package=self.skill_builder.subject,manifest_digest=self.package['manifest_digest'],
            output_closure=copy.deepcopy(self.package['closure']))

    def mapping_row(self, *, direction='inbound', role='adapter', revision=None, **changes):
        if revision is None:revision=str(int(self.m._mapping_revision['revision'])+1 if self.m._mapping_revision else 1)
        body=dict(issuer=v.OWNERS['mapping'],scope=copy.deepcopy(self.cfg['scope']),
            direction=direction,role=role,input=copy.deepcopy(self.surface),output=copy.deepcopy(self.target),
            specification=ext('protocol-specification'),sdk=ext('protocol-sdk'),
            implementation=ext('protocol-implementation'),representation=ext('representation-mapping'),
            loss=ext('loss-mapping'),ordering=ext('order-mapping'),completion=ext('completion-mapping'),
            error=ext('error-mapping'))
        body.update(changes)
        return c.record('interoperability-mapping',self.cfg['owner_id'],body,revision)

    def envelope(self,action,data,*,safety='auto',outcomes=None,omit=(),source_revisions=None,
                 now=None,expires=None,expected='current',idempotency=None):
        self.seq+=1
        if safety=='auto':safety=self.fresh_safety(action) if action in v.SKILL_POSITIVE else None
        if now is None:now=10
        q=dict(issuer=v.OWNERS[self.domain],actor=copy.deepcopy(self.cfg['actor']),scope=copy.deepcopy(self.cfg['scope']),
            environment=copy.deepcopy(self.cfg['environment']),purpose=self.cfg['purpose'],policy=copy.deepcopy(self.cfg['policy']),
            clock=copy.deepcopy(self.cfg['clock']),epoch=self.cfg['epoch'],action=action,data=copy.deepcopy(data),
            idempotency=idempotency or 'ct41-command-'+str(self.seq),expected=self.m._head if expected=='current' else expected,
            now=now,inputs=[],safety_cut=v.proof_cut(safety))
        selected=[]
        for role in required_roles(action):
            if role in omit:continue
            old=self.m._sources.get(role)
            revision=(source_revisions or {}).get(role,int(old['revision'])+1 if old else 1)
            kind=('minimum-test-admission' if self.cfg['purpose']=='restricted-test' else 'formal-admission') if role=='admission' else 'skill-'+role+'-input'
            source=ext(kind,c.digest(['ct41.source',self.m.config_digest,role]),str(revision))
            selected.append((role,(outcomes or {}).get(role,'permit'),source))
        q['inputs']=v.ordered([dict(role=role,source=source) for role,_,source in selected])
        guards=[]
        for role,outcome,source in selected:
            old=self.m._guard_heads.get(role);revision=str(int(old['revision'])+1 if old else 1)
            authority=v.authority(role,q['purpose'])
            body=dict(role=role,issuer=authority['id'],authority=authority,
                command_digest=v.command_digest(self.m.config_digest,q),config_digest=self.m.config_digest,
                purpose=q['purpose'],previous=old,observed_at=0,expires_at=(expires or {}).get(role,100),
                outcome=outcome,source=source)
            guards.append(c.record('skill-lifecycle-input',c.digest(['ct41.input',self.m.config_digest,role]),body,revision))
        return dict(request=q,guards=guards,safety=copy.deepcopy(safety))

    def apply(self,action,data,*,fail_at=None,**options):
        return self.m.apply(self.envelope(action,data,**options),fail_at=fail_at)
    def outcome(self,result):return self.m.resolve(result['decision'])['outcome']
    def install(self,*,content=None,action='install',**options):
        data=dict(content=copy.deepcopy(content or self.content),previous_installation=self.m._installation,
                  previous_activation=self.m._activation)
        return self.apply(action,data,**options)
    def active_data(self):
        return dict(installation=self.m._installation,previous_activation=self.m._activation,
                    mode=copy.deepcopy(self.content['mode']),source_cut=self.content['source_cut'],
                    representation=self.content['representation'])
    def activate(self,**options):return self.apply('activate',self.active_data(),**options)
    def consume(self,**options):return self.apply('consume',self.active_data(),**options)
    def share(self,*,scope=None,actor=None,**options):
        return self.apply('share',dict(installation=self.m._installation,previous_activation=self.m._activation,
            recipient_scope=scope or self.cfg['scope'],recipient_actor=actor or self.cfg['actor']),**options)
    def deactivate(self,**options):return self.apply('deactivate',dict(installation=self.m._installation,
        previous_activation=self.m._activation),**options)
    def revoke(self,**options):return self.apply('revoke',dict(installation=self.m._installation,
        previous_activation=self.m._activation),**options)
    def uninstall(self,*,effects='clear',disposition='complete',observation=None,**options):
        cleanup=dict(installation=self.m._installation,observation=observation or ext('skill-cleanup-observation',str(self.seq+1)),
            effects=effects,disposition=disposition,observed_at=0,expires_at=100)
        return self.apply('uninstall',dict(installation=self.m._installation,previous_activation=self.m._activation,
                                          cleanup=cleanup),**options)
    def map(self,row=None,**options):return self.apply('map',dict(mapping=row or self.mapping_row(),
        previous_mapping=self.m._mapping_revision),**options)
    def map_consume(self,**options):return self.apply('map_consume',dict(mapping=self.m._mapping,
        expected_mapping=self.m.resolve(self.m._mapping)),**options)
    def map_revoke(self,**options):return self.apply('map_revoke',dict(mapping=self.m._mapping),**options)


class SkillLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):v.check_source()

    def reject(self,b,e,code=None):
        before=b.m.snapshot()
        with self.assertRaises(v.Rejection) as caught:b.m.apply(e)
        if code:self.assertEqual(caught.exception.code,code)
        self.assertEqual(b.m.snapshot(),before)

    def test_declarative_install_is_separate_from_activation_and_use(self):
        b=Builder();self.assertEqual(b.outcome(b.initial),'installed')
        self.assertIsNone(b.m._activation)
        self.assertEqual(b.outcome(b.activate()),'active')
        used=b.consume();self.assertEqual(b.outcome(used),'usable')
        self.assertEqual({k:used[k] for k in v.NO_GRANTS},v.NO_GRANTS)

    def test_actual_ct28_ct13_proof_is_fresh_and_owner_is_untouched(self):
        b=Builder(initialize=False);before=b.skill_model.history()
        result=b.install()
        self.assertEqual(b.outcome(result),'installed')
        self.assertEqual(b.skill_model.history(),before)
        proof=b.m.history()[-1]['safety']
        safety=v.s.Model(proof['skill_history'],proof['history'])
        self.assertEqual(safety.resolve(proof['decision'],'skill-safety-decision')['outcome'],'satisfied')
        self.assertEqual(proof['history'][-1]['request']['operation'],'consume')

    def test_missing_safety_or_current_access_cannot_install(self):
        b=Builder(initialize=False)
        self.assertEqual(b.outcome(b.install(safety=None)),'unresolved')
        self.assertIsNone(b.m._installation)
        b=Builder(initialize=False)
        self.assertEqual(b.outcome(b.install(outcomes={'access':'refuse'})),'denied')
        self.assertIsNone(b.m._installation)

    def test_unknown_owner_input_dominates_known_refusal(self):
        b=Builder(initialize=False)
        result=b.install(outcomes={'access':'refuse'},omit={'handling'})
        self.assertEqual(b.outcome(result),'unresolved')
        self.assertIsNone(b.m._installation)

    def test_actual_safety_denial_is_distinct_from_missing_safety(self):
        b=Builder(initialize=False)
        def deny(safety):safety.policy=safety.advance(safety.policy,effect='deny')
        proof=b.fresh_safety('install',decision_only=True,mutate=deny)
        self.assertEqual(v.s.Model(proof['skill_history'],proof['history']).resolve(
            proof['decision'],'skill-safety-decision')['outcome'],'denied')
        result=b.install(safety=proof)
        self.assertEqual(b.outcome(result),'denied')
        self.assertIsNone(b.m._installation)

    def test_content_manifest_and_importer_are_exact_and_independent(self):
        for defect in ('manifest','closure','importer','importer_module'):
            with self.subTest(defect=defect):
                b=Builder(initialize=False);content=copy.deepcopy(b.content)
                if defect=='manifest':content['manifest_digest']=c.digest('other-manifest')
                elif defect=='closure':content['output_closure']=[]
                elif defect=='importer':content['importer']=ext('module-package')
                else:content['importer_module']=content['package']
                self.reject(b,b.envelope('install',dict(content=content,previous_installation=None,
                    previous_activation=None)),'safety-content-closure' if defect in ('manifest','closure') else
                    'safety-content-reference-kind' if defect=='importer' else 'safety-importer-module-kind')

    def test_executable_content_requires_distinct_admitted_execution_boundary(self):
        b=Builder(executable=True,initialize=False)
        self.assertEqual(b.outcome(b.install()),'unresolved')
        self.assertIsNone(b.m._installation)
        b=Builder(executable=True,initialize=False)
        content=copy.deepcopy(b.content)
        content['importer_module']=ext('module-package','importer')
        content['execution_boundary']=dict(module=ext('module-package','runtime'),
            provider=ext('provider-activation-decision'),admission=ext('minimum-test-admission'))
        self.assertEqual(b.outcome(b.install(content=content,omit={'execution'})),'unresolved')
        self.assertIsNone(b.m._installation)
        self.assertEqual(b.outcome(b.install(content=content,outcomes={'execution':'refuse'})),'denied')
        self.assertIsNone(b.m._installation)
        result=b.install(content=content)
        self.assertEqual(b.outcome(result),'installed')
        self.assertEqual({k:result[k] for k in v.NO_GRANTS},v.NO_GRANTS)

    def test_deactivate_disables_use_until_a_new_activation(self):
        b=Builder();self.assertEqual(b.outcome(b.activate()),'active')
        self.assertEqual(b.outcome(b.deactivate()),'inactive')
        self.assertFalse(b.m._use_enabled)
        self.reject(b,b.envelope('consume',b.active_data()),'activation-exact-consumption')
        self.assertEqual(b.outcome(b.activate()),'active')
        self.assertEqual(b.outcome(b.consume()),'usable')

    def test_fresh_use_rechecks_exact_active_mode_source_cut_and_representation(self):
        for field,value,code in (('mode',ct28.mode('alternate'),'activation-exact-consumption'),
                                 ('source_cut',ext('context-source-cut','other'),'activation-exact-consumption'),
                                 ('representation',ext('content-representation','other'),'activation-content')):
            with self.subTest(field=field):
                b=Builder();b.activate();data=b.active_data();data[field]=value
                proof=b.fresh_safety('consume',mode_name='alternate' if field=='mode' else 'parse')
                self.reject(b,b.envelope('consume',data,safety=proof),code)

    def test_share_is_bounded_handoff_and_never_recipient_installation(self):
        b=Builder();result=b.share()
        self.assertEqual(b.outcome(result),'shared')
        self.assertEqual({k:result[k] for k in v.NO_GRANTS},v.NO_GRANTS)
        self.assertIsNone(b.m._activation)
        copied=Builder(initialize=False)
        self.assertEqual(copied.content['manifest_digest'],b.content['manifest_digest'])
        self.assertEqual(copied.outcome(copied.install(outcomes={'access':'refuse'})),'denied')

    def test_revoke_survives_cleanup_and_same_content_reimport(self):
        b=Builder();b.activate();self.assertEqual(b.outcome(b.revoke()),'revoked')
        self.assertEqual(b.outcome(b.consume()),'unresolved')
        self.assertEqual(b.outcome(b.uninstall()),'uninstalled')
        self.assertIsNone(b.m._installation)
        self.assertEqual(b.outcome(b.install()),'unresolved')
        self.assertTrue(b.m._revoked)

    def test_unknown_uninstall_retains_obligation_and_blocks_positive_actions(self):
        b=Builder();self.assertEqual(b.outcome(b.uninstall(effects='unknown')),'unresolved')
        self.assertTrue(b.m._cleanup_pending)
        self.assertIsNotNone(b.m._installation)
        self.assertEqual(b.outcome(b.activate()),'unresolved')
        self.assertEqual(b.outcome(b.install(action='reimport')),'unresolved')
        self.assertEqual(b.outcome(b.uninstall()),'uninstalled')
        self.assertFalse(b.m._cleanup_pending)

    def test_cleanup_observation_reference_cannot_rebind_unknown_to_clear(self):
        b=Builder();observation=ext('skill-cleanup-observation','same-observation')
        self.assertEqual(b.outcome(b.uninstall(effects='unknown',observation=observation)),'unresolved')
        self.assertTrue(b.m._cleanup_pending)
        self.reject(b,b.envelope('uninstall',dict(installation=b.m._installation,
            previous_activation=b.m._activation,cleanup=dict(installation=b.m._installation,
            observation=observation,effects='clear',disposition='complete',observed_at=0,
            expires_at=100))),'cleanup-observation-rebind')
        self.assertEqual(b.outcome(b.uninstall(observation=ext('skill-cleanup-observation','new-observation'))),
                         'uninstalled')

    def test_actual_ct13_revise_and_ct28_skill_events_allow_update_then_reimport(self):
        b=Builder();self.assertEqual(b.outcome(b.activate()),'active')
        old_installation=b.m._installation;old_package=b.content['package']
        b.revise_source()
        self.assertNotEqual(b.content['package'],old_package)
        self.assertTrue(any(event['request']['operation']=='skill' for event in b.safety_history))
        self.assertEqual(b.outcome(b.install(action='update')),'installed')
        self.assertNotEqual(b.m._installation,old_installation)
        self.assertFalse(b.m._use_enabled)
        self.assertEqual(b.outcome(b.activate()),'active')
        self.assertEqual(b.outcome(b.consume()),'usable')
        self.assertEqual(b.outcome(b.install(action='reimport')),'installed')
        self.assertFalse(b.m._use_enabled)
        self.assertEqual(b.outcome(b.activate()),'active')

    def test_updated_content_cannot_be_satisfied_by_old_package_binding(self):
        b=Builder();old=copy.deepcopy(b.content);b.revise_source()
        proof=b.fresh_safety('update')
        self.reject(b,b.envelope('update',dict(content=old,previous_installation=b.m._installation,
            previous_activation=b.m._activation),safety=proof),'safety-safety-package')

    def test_private_scope_is_exact_and_cannot_be_promoted_to_tenant_install(self):
        private=Builder(private=True)
        self.assertEqual(private.cfg['scope']['kind'],'principal')
        self.assertEqual(private.outcome(private.activate()),'active')
        proof=private.fresh_safety('install')
        tenant=Builder(initialize=False)
        self.reject(tenant,tenant.envelope('install',dict(content=private.content,
            previous_installation=None,previous_activation=None),safety=proof),'safety-safety-scope')

    def test_same_tenant_sibling_share_is_handoff_without_a_recipient_grant(self):
        b=Builder(sibling=True)
        recipient=dict(b.cfg['actor'],principal=['ct02.fixture.principal','fixture.owner','principal-sibling'])
        shared=b.share(scope=b.cfg['scope'],actor=recipient)
        self.assertEqual(b.outcome(shared),'shared')
        self.assertEqual({k:shared[k] for k in v.NO_GRANTS},v.NO_GRANTS)
        self.assertEqual(b.m.resolve(shared['decision'])['data']['recipient_actor'],recipient)
        recipient_copy=Builder(sibling=True,initialize=False,actor=recipient)
        self.assertEqual(recipient_copy.outcome(recipient_copy.install(safety=None)),'unresolved')

    def test_safety_history_rollback_and_corruption_reject_atomically(self):
        b=Builder();old=copy.deepcopy(b.m.history()[0]['safety'])
        b.activate()
        self.reject(b,b.envelope('consume',b.active_data(),safety=old),'safety-safety-history-rollback')
        fresh=b.fresh_safety('consume')
        fresh['history'][-1]['payload_digest']=c.digest('corrupt-ct28-event')
        self.reject(b,b.envelope('consume',b.active_data(),safety=fresh),'safety-payload-digest')

    def test_formal_positive_install_remains_unresolved(self):
        b=Builder(purpose='formal',initialize=False)
        self.assertEqual(b.outcome(b.install()),'unresolved')
        self.assertIsNone(b.m._installation)

    def test_skill_exact_replay_crash_and_mutable_result_detachment(self):
        b=Builder(initialize=False)
        e=b.envelope('install',dict(content=b.content,previous_installation=None,previous_activation=None))
        before=b.m.snapshot()
        with self.assertRaises(v.SimulatedCrash) as failed:b.m.apply(e,fail_at='before_commit')
        self.assertFalse(failed.exception.committed);self.assertEqual(b.m.snapshot(),before)
        with self.assertRaises(v.SimulatedCrash) as failed:b.m.apply(e,fail_at='after_commit')
        self.assertTrue(failed.exception.committed)
        saved=b.m.snapshot();replayed=b.m.apply(e)
        self.assertEqual(b.m.snapshot(),saved)
        replayed['decision']['digest']=c.digest('mutated-return')
        self.assertEqual(b.m.snapshot(),saved)

    def test_skill_source_subject_equivocation_and_request_cut(self):
        b=Builder();data=b.active_data();proof=b.fresh_safety('activate')
        refused=b.envelope('activate',data,safety=proof,outcomes={'access':'refuse'})
        self.assertEqual(b.outcome(b.m.apply(refused)),'denied')
        conflict=b.envelope('activate',data,safety=proof,source_revisions={'access':2})
        self.reject(b,conflict,'source-equivocation')
        e=b.envelope('activate',data,safety=proof)
        e['request']['inputs']=[]
        self.reject(b,e,'request-input-cut')

    def test_source_version_cannot_be_rebound_to_another_exact_subject(self):
        b=Builder();proof=b.fresh_safety('activate');data=b.active_data()
        refused=b.envelope('activate',data,safety=proof,outcomes={'access':'refuse'})
        self.assertEqual(b.outcome(b.m.apply(refused)),'denied')
        different=copy.deepcopy(data);different['source_cut']=ext('context-source-cut','different')
        self.reject(b,b.envelope('activate',different,safety=proof,
            source_revisions={'access':2}),'source-subject-rebind')

    def test_stale_source_and_expired_guard_remain_unresolved(self):
        b=Builder();proof=b.fresh_safety('activate');data=b.active_data()
        self.assertEqual(b.outcome(b.m.apply(b.envelope('activate',data,safety=proof,
            outcomes={'access':'refuse'}))),'denied')
        self.assertEqual(b.outcome(b.m.apply(b.envelope('activate',data,safety=proof,
            outcomes={'access':'refuse'}))),'denied')
        stale=b.envelope('activate',data,safety=proof,outcomes={'access':'refuse'},
            source_revisions={'access':2})
        self.assertEqual(b.outcome(b.m.apply(stale)),'unresolved')
        self.assertEqual(b.m._sources['access']['revision'],'3')
        expired=b.envelope('activate',data,safety=proof,expires={'authorization':10})
        self.assertEqual(b.outcome(b.m.apply(expired)),'unresolved')

    def test_stale_expected_head_and_owned_state_tamper_fail_closed(self):
        b=Builder();proof=b.fresh_safety('activate')
        self.reject(b,b.envelope('activate',b.active_data(),safety=proof,
            expected=ext('skill-lifecycle-decision','stale')),'expected-current')
        before=b.m.snapshot();b.m._use_enabled=True
        with self.assertRaises(v.Rejection) as caught:b.m.snapshot()
        self.assertEqual(caught.exception.code,'owned-state-integrity')
        b.m._use_enabled=before['_use_enabled']
        self.assertEqual(b.m.snapshot(),before)

    def test_strict_encoding_and_owner_boundary(self):
        for defect in ('revision_lf','digest_lf','bool_now','wrong_owner'):
            with self.subTest(defect=defect):
                b=Builder(domain='mapping',initialize=False)
                e=b.envelope('map',dict(mapping=b.mapping_row(),previous_mapping=None))
                if defect=='revision_lf':e['request']['data']['mapping']['ref']['revision']='1\n'
                elif defect=='digest_lf':e['request']['inputs'][0]['source']['digest']+='\n'
                elif defect=='bool_now':e['request']['now']=True
                else:e['request']['issuer']=v.OWNERS['skill']
                self.reject(b,e,'owner-boundary' if defect=='wrong_owner' else 'schema')

    def test_mapping_is_a_separate_owner_and_one_direction(self):
        b=Builder(domain='mapping',initialize=False)
        registered=b.map();self.assertEqual(b.outcome(registered),'registered')
        self.assertEqual(b.outcome(b.map_consume()),'matched')
        self.assertEqual(b.m.resolve(b.m._mapping)['direction'],'inbound')
        self.assertEqual({k:registered[k] for k in v.NO_GRANTS},v.NO_GRANTS)

    def test_reverse_mapping_requires_a_distinct_directional_owner(self):
        inbound=Builder(domain='mapping',initialize=False);inbound.map()
        row=inbound.mapping_row(direction='outbound',input=inbound.target,output=inbound.surface)
        self.reject(inbound,inbound.envelope('map',dict(mapping=row,
            previous_mapping=inbound.m._mapping_revision)),'mapping-direction-key')
        outbound=Builder(domain='mapping',initialize=False,owner_id='mapping-reverse')
        reverse=outbound.mapping_row(direction='outbound',input=outbound.target,output=outbound.surface)
        self.assertEqual(outbound.outcome(outbound.map(reverse)),'registered')
        self.assertEqual(outbound.outcome(outbound.map_consume()),'matched')
        self.assertEqual(outbound.m.resolve(outbound.m._mapping)['direction'],'outbound')
        self.assertNotEqual(inbound.m._mapping['id'],outbound.m._mapping['id'])
        self.assertEqual(inbound.outcome(inbound.map_consume()),'matched')

    def test_mapping_every_semantic_field_is_exact_and_required_for_positive(self):
        fields=('specification','sdk','implementation','representation','loss','ordering','completion','error')
        for field in fields:
            with self.subTest(field=field):
                b=Builder(domain='mapping',initialize=False)
                row=b.mapping_row(**{field:None})
                result=b.map(row)
                self.assertEqual(b.outcome(result),'unresolved')
                self.assertIsNone(b.m._mapping)
                self.assertFalse(b.m._map_enabled)
                self.assertEqual(b.m._mapping_revision,row['ref'])

    def test_mapping_consumption_binds_full_payload_and_current_revision(self):
        b=Builder(domain='mapping',initialize=False);b.map()
        old=b.m._mapping;body=copy.deepcopy(b.m.resolve(old))
        wrong=dict(body,sdk=ext('protocol-sdk','different'))
        e=b.envelope('map_consume',dict(mapping=old,expected_mapping=wrong))
        self.reject(b,e,'mapping-exact-direction')
        next_row=b.mapping_row(sdk=ext('protocol-sdk','new'))
        self.assertEqual(b.outcome(b.map(next_row)),'registered')
        self.reject(b,b.envelope('map_consume',dict(mapping=old,expected_mapping=body)),'mapping-predecessor')
        self.assertEqual(b.outcome(b.map_consume()),'matched')

    def test_mapping_revocation_withdraws_fresh_match(self):
        b=Builder(domain='mapping',initialize=False);b.map()
        self.assertEqual(b.outcome(b.map_revoke()),'revoked')
        self.assertEqual(b.outcome(b.map_consume()),'unresolved')
        self.assertFalse(b.m._map_enabled)

    def test_mapping_negative_and_missing_owner_input_never_register(self):
        for options,want in ((dict(outcomes={'mapping':'refuse'}),'denied'),
                             (dict(omit={'mapping'}),'unresolved'),
                             (dict(outcomes={'mapping':'refuse'},omit={'authorization'}),'unresolved')):
            with self.subTest(options=options):
                b=Builder(domain='mapping',initialize=False)
                self.assertEqual(b.outcome(b.map(**options)),want)
                self.assertIsNone(b.m._mapping)

    def test_mapping_current_capability_surface_and_scope_are_validated(self):
        b=Builder(domain='mapping',initialize=False)
        wrong=b.mapping_row(input=dict(b.surface,profile=ext('profile','unowned')))
        self.reject(b,b.envelope('map',dict(mapping=wrong,previous_mapping=None)))
        wrong=b.mapping_row(scope=ct28.t.scope('two'))
        self.reject(b,b.envelope('map',dict(mapping=wrong,previous_mapping=None)),'mapping-scope')

    def test_mapping_identity_revision_and_predecessor_cas(self):
        b=Builder(domain='mapping',initialize=False);b.map()
        old=b.m._mapping_revision
        row=b.mapping_row(revision='1',sdk=ext('protocol-sdk','wrong'))
        self.reject(b,b.envelope('map',dict(mapping=row,previous_mapping=old)),'reference-rebind')
        fresh=b.mapping_row()
        self.reject(b,b.envelope('map',dict(mapping=fresh,previous_mapping=None)),'mapping-predecessor')
        self.reject(b,b.envelope('map',dict(mapping=c.record('interoperability-mapping','other',
            fresh['payload'],'2'),previous_mapping=old)),'mapping-identity')

    def test_mapping_missing_direction_contract_does_not_imply_compatibility(self):
        b=Builder(domain='mapping',initialize=False)
        incomplete=b.mapping_row(completion=None)
        self.assertEqual(b.outcome(b.map(incomplete)),'unresolved')
        self.assertIsNone(b.m._mapping)
        self.assertFalse(b.m._map_enabled)
        complete=b.mapping_row()
        self.assertEqual(b.outcome(b.map(complete)),'registered')
        self.assertEqual(b.outcome(b.map_consume()),'matched')

    def test_mapping_owner_boundary_and_replay_crash_atomicity(self):
        b=Builder(domain='mapping',initialize=False);e=b.envelope('map',dict(mapping=b.mapping_row(),previous_mapping=None))
        before=b.m.snapshot()
        with self.assertRaises(v.SimulatedCrash) as failure:b.m.apply(e,fail_at='before_commit')
        self.assertFalse(failure.exception.committed);self.assertEqual(b.m.snapshot(),before)
        with self.assertRaises(v.SimulatedCrash) as failure:b.m.apply(e,fail_at='after_commit')
        self.assertTrue(failure.exception.committed)
        after=b.m.snapshot();self.assertEqual(b.m.apply(e),b.m._replays[e['request']['idempotency']]['result'])
        self.assertEqual(b.m.snapshot(),after)
        wrong=copy.deepcopy(e);wrong['request']['issuer']=v.OWNERS['skill']
        self.reject(b,wrong,'owner-boundary')


def run_cases():
    rows=c.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    names=[row['test'] for row in rows]
    methods=sorted(name for name in dir(SkillLifecycleTests) if name.startswith('test_'))
    v.need(len(names)==len(set(names)) and sorted(names)==methods,'fixture-test-map')
    result=unittest.TextTestRunner(stream=sys.stderr,verbosity=0).run(
        unittest.TestSuite(SkillLifecycleTests(name) for name in names))
    v.need(result.wasSuccessful() and result.testsRun==len(rows),'fixture-failure')
    return dict(scenarios=len(rows),cases=names,fixture_conformant=True,**v.NO_GRANTS)
