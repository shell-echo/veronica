"""CT39 finite Module identity, installation and use boundary fixtures."""
import copy
import hashlib
import sys
import unittest

import validate_module_lifecycle as v

c=v.c
sys.modules['validate_capability']=v.cap
ct09=v.launcher.load_checked('_ct39_capability_fixtures',
    v.ROOT.parent/'capability_v1/tests/test_capability_contract.py',
    '086274fa85a6985706d9112d91365ef769b487d03cdc2792cfead894a641cfc8')
SCHEMAS=v.Schemas()


def ext(kind,name,revision='1'):
    return dict(kind=kind,id=name,revision=revision,digest=c.digest([kind,name,revision]))


def required_roles(action,operation=None):
    if action in ('define','package','disable'):return ['authorization']
    if action=='reconcile':return ['authorization','physical','retained_data','fencing']
    if action in ('begin','finish') and operation=='uninstall':
        return ['authorization','fencing','retained_data']+(['physical'] if action=='finish' else [])
    result=['authorization','admission','trust','credential','security','isolation','data']
    if action in ('begin','finish'):result.append('fencing')
    if action=='finish':result.append('physical')
    if operation in ('upgrade','rollback'):result+=['migration','compatibility','cutover']
    return result


class Builder:
    def __init__(self, *, purpose='restricted-test', initialize=True):
        self.cap=ct09.fixture()
        scope=ct09.boundary(level='principal')
        actor=dict(scope,kind='tenant_principal')
        self.cap.lineage['authenticated_actors'].append(dict(kind='tenant_principal',identity=copy.deepcopy(scope['principal'])))
        lineage_digest=c.digest(self.cap.lineage)
        for name in ('namespace-scope','surface-scope','consumer-scope'):
            self.cap.edit('scope',name,lambda p:p.update(lineage_digest=lineage_digest))
        self.cfg=dict(lineage=copy.deepcopy(self.cap.lineage),scope=scope,actor=actor,
            capability=self.cap.database(),module_id='module-one',
            environment=ext('test-environment' if purpose=='restricted-test' else 'formal-environment','one'),
            location='managed/module-one',purpose=purpose,policy=ext('module-policy','one'),
            clock=ext('clock','one'),epoch='epoch-one',inputs=v.contract_inputs(),
            test_context=dict(fixture=ext('test-fixture','one'),purpose=ext('test-purpose','one'),
                limits=dict(network='none',processes=0,filesystem='inert-only',max_bytes=8192,
                    resources=ext('resource-limits','one'),credentials='none'),
                cleanup_owner=ext('cleanup-owner','one'),reconciliation_owner=ext('reconciliation-owner','one')))
        self.m=v.Model(self.cfg,schemas=SCHEMAS)
        self.seq=0;self.packages={};self.definition=None
        if initialize:
            self.define();self.package()

    def definition_row(self, revision='1', *, dep_revisions=('1',), **changes):
        surface=copy.deepcopy(self.cap.request['surface'])
        leaf=c.record('module-dependency','dep-b',dict(requires=[]))
        supported=[c.record('module-dependency','dep-a',dict(requires=[leaf['ref']]),r)['ref'] for r in dep_revisions]
        body=dict(module_id=self.cfg['module_id'],scope=copy.deepcopy(self.cfg['scope']),
            consumers=[ext('consumer','one')],surfaces=[surface],
            host_interfaces=[ext('host-interface','one')],
            contract_interfaces=[ext('contract-interface','one')],
            dependencies=[dict(id='dep-a',supported=v.ordered(supported))],
            upgrade_policy=ext('module-upgrade-policy','one'),
            migration_policy=ext('module-migration-policy','one'),
            exit_policy=ext('module-exit-policy','one'),
            security_classification=ext('security-classification','one'))
        body.update(changes)
        return c.record('module-definition',self.cfg['module_id'],body,revision)

    def package_rows(self, revision='1', raw=b'inert module bytes', *, definition=None,
                     dependency_revision='1', filename='assets/content.dat', signature=None, **changes):
        file=dict(path=filename,hex=raw.hex(),digest='sha256:'+hashlib.sha256(raw).hexdigest(),length=len(raw))
        metadata=[{k:x for k,x in file.items() if k!='hex'}]
        leaf=c.record('module-dependency','dep-b',dict(requires=[]))
        root=c.record('module-dependency','dep-a',dict(requires=[leaf['ref']]),dependency_revision)
        deps=[root,leaf]
        body=dict(definition=definition or self.m._definition,files=[file],content_digest=c.digest(metadata),
            length=len(raw),dependencies=[root['ref']],source=ext('package-source','one'),
            license=ext('license-review','one'),integrity=ext('integrity-review','one'),
            supply_chain=ext('supply-chain-review','one'),signature=signature)
        body.update(changes)
        return c.record('module-package',self.cfg['module_id'],body,revision),v.ordered(deps)

    def _source(self, role, outcome, action, revision=None, subject=None):
        kind=('minimum-test-admission' if self.cfg['purpose']=='restricted-test' else 'formal-admission') if role=='admission' else 'module-'+role+'-input'
        ident=c.digest(['ct39.source',self.m.config_digest,role])
        previous=self.m._sources.get(role)
        known=self.m._source_outcomes.get(c.key(previous)) if previous else None
        if revision is None:
            if role=='fencing' and action in ('finish','reconcile'): revision=int(self.m._fence['revision'])
            elif role=='fencing' and action=='begin':revision=int(self.m._fence['revision'])+1 if self.m._fence else 1
            elif previous is None:revision=1
            else:
                changed_subject = subject is not None and self.m._source_subjects.get((role,c.key(previous))) != subject
                revision=int(previous['revision'])+(known!=outcome or changed_subject)
        return ext(kind,ident,str(revision))

    def envelope(self, action, data, *, now=None, outcomes=None, omit=(), source_revisions=None,
                 expires=None, expected='current', idempotency=None):
        self.seq+=1
        data=copy.deepcopy(data)
        if action=='define':data.setdefault('previous_definition',self.m._definition)
        if action=='begin':data.setdefault('old_installation',self.m._installed)
        if now is None:now=max(self.m._now,1)
        q=dict(issuer=v.OWNER,actor=copy.deepcopy(self.cfg['actor']),scope=copy.deepcopy(self.cfg['scope']),
            environment=copy.deepcopy(self.cfg['environment']),location=self.cfg['location'],
            purpose=self.cfg['purpose'],policy=copy.deepcopy(self.cfg['policy']),
            clock=copy.deepcopy(self.cfg['clock']),epoch=self.cfg['epoch'],action=action,
            data=copy.deepcopy(data),idempotency=idempotency or 'ct39-command-'+str(self.seq),
            expected=self.m._head if expected=='current' else expected,now=now)
        operation=(data['operation'] if action=='begin' else
            self.m.resolve(self.m._pending)['binding']['operation'] if action in ('finish','reconcile') and self.m._pending else None)
        guards=[]
        for role in required_roles(action,operation):
            if role in omit:continue
            outcome=(outcomes or {}).get(role,'permit')
            authority=v.authority(role,q['purpose'])
            old=self.m._guard_heads.get(role)
            revision=str(int(old['revision'])+1 if old else 1)
            subject=None
            if role in ('admission','trust'):
                if action=='begin':target=data['target']
                elif action=='finish':target=self.m.resolve(data['intent'])['binding']['target']
                else:target=self.m.resolve(data['installation'])['binding']
                subject=copy.deepcopy(target if role=='admission' else dict(package=target['package']))
            source=self._source(role,outcome,action,(source_revisions or {}).get(role),subject)
            body=dict(role=role,issuer=authority['id'],authority=authority,
                command_digest=v.command_digest(self.m.config_digest,q),
                config_digest=self.m.config_digest,purpose=q['purpose'],previous=old,
                observed_at=0,expires_at=(expires or {}).get(role,100),outcome=outcome,source=source)
            guards.append(c.record('module-input',c.digest(['ct39.input',self.m.config_digest,role]),body,revision))
        return dict(request=q,guards=guards)

    def apply(self, action, data, *, fail_at=None, **options):
        return self.m.apply(self.envelope(action,data,**options),fail_at=fail_at)

    def decision(self,result):return self.m.resolve(result['decision'])['outcome']

    def define(self,row=None,**options):
        row=row or self.definition_row(str(int(self.m._definition['revision'])+1) if self.m._definition else '1')
        result=self.apply('define',dict(definition=row),**options)
        if self.decision(result)=='registered':self.definition=row['ref']
        return result

    def package(self,revision='1',raw=b'inert module bytes',rows=None,**options):
        package,deps=rows if rows is not None else self.package_rows(revision,raw)
        result=self.apply('package',dict(package=package,dependencies=deps),**options)
        if self.decision(result)=='registered':self.packages[revision]=package['ref']
        return result

    def binding(self,revision='1',configuration='one'):
        return dict(package=self.packages[revision],contract=ext('contract-interface','one'),
                    configuration=ext('module-configuration',configuration))

    def begin(self,operation='install',*,target=None,old=None,rollback_target=None,**options):
        if target is None:target=self.binding()
        if old is None and self.m._installed:old=copy.deepcopy(self.m.resolve(self.m._installed)['binding'])
        return self.apply('begin',dict(operation=operation,target=target,old=old,
                                      rollback_target=rollback_target),**options)

    def finish(self,*,physical=None,effects='clear',cleanup='complete',no_dual_writer='proven',
               receipt=None,action='finish',**options):
        intent=self.m._pending
        if receipt is None:
            payload=self.m.resolve(intent)
            if physical is None:physical='removed' if payload['binding']['operation']=='uninstall' else 'target-installed'
            body=dict(issuer='BP04-ModulePhysical',intent=intent,binding_digest=c.digest(payload),
                fencing=payload['fencing'],observed_at=0,expires_at=100,
                physical=physical,effects=effects,cleanup=cleanup,no_dual_writer=no_dual_writer)
            receipt=c.record('module-physical-result','result-'+str(self.seq+1),body)
        return self.apply(action,dict(intent=intent,receipt=receipt),**options)

    def installed(self):
        self.begin();self.finish()
        return self

    def lifecycle(self,action,**options):
        installed=self.m._installed
        admission=self.m.resolve(installed)['admission'] if installed else None
        return self.apply(action,dict(installation=installed,admission=admission),**options)


class ModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):v.check_source()

    def reject(self,b,e,code=None):
        before=b.m.snapshot()
        with self.assertRaises(v.Rejection) as error:b.m.apply(e)
        if code:self.assertEqual(error.exception.code,code)
        self.assertEqual(b.m.snapshot(),before)

    def changed_record(self,row,field,value):
        p=copy.deepcopy(row['payload']);p[field]=value
        return c.record(row['ref']['kind'],row['ref']['id'],p,row['ref']['revision'])

    def test_actual_ct09_surface_and_lineage_are_consumed(self):
        b=Builder()
        self.assertEqual(b.m.resolve(b.m._definition)['surfaces'][0],b.cap.request['surface'])
        self.assertEqual(b.m.resolve(b.packages['1'])['definition'],b.m._definition)
        self.assertEqual({k:b.m.status()[k] for k in v.NO_GRANTS},v.NO_GRANTS)

    def test_complete_inert_package_and_dependency_closure(self):
        b=Builder();p=b.m.resolve(b.packages['1'])
        self.assertEqual(bytes.fromhex(p['files'][0]['hex']),b'inert module bytes')
        self.assertEqual(p['length'],len(b'inert module bytes'))
        self.assertIsNone(p['signature'])
        self.assertEqual(len(p['dependencies']),1)

    def test_package_bytes_lengths_digests_and_paths_are_atomic(self):
        for field,value,code in (
            ('length',1,'package-content'),('content_digest',c.digest('wrong'),'package-content'),
            ('files',[dict(path='../escape',hex='00',digest='sha256:'+hashlib.sha256(b'\0').hexdigest(),length=1)],'inert-file-path')):
            with self.subTest(field=field):
                b=Builder(initialize=False);b.define();row,deps=b.package_rows()
                altered=self.changed_record(row,field,value)
                self.reject(b,b.envelope('package',dict(package=altered,dependencies=deps)),code)
        b=Builder(initialize=False);b.define();row,deps=b.package_rows()
        p=copy.deepcopy(row['payload']);p['files'][0]['digest']=c.digest('wrong')
        self.reject(b,b.envelope('package',dict(package=c.record('module-package','module-one',p),dependencies=deps)),'file-integrity')

    def test_package_dependency_closure_and_supported_set_reject(self):
        b=Builder(initialize=False);b.define();row,deps=b.package_rows()
        self.reject(b,b.envelope('package',dict(package=row,dependencies=deps[:1])),'dependency-missing')
        p=copy.deepcopy(row['payload']);p['dependencies']=[ext('module-dependency','dep-a','2')]
        self.reject(b,b.envelope('package',dict(package=c.record('module-package','module-one',p),dependencies=deps)),'unsupported-dependency')
        extra=c.record('module-dependency','orphan',dict(requires=[]))
        self.reject(b,b.envelope('package',dict(package=row,dependencies=v.ordered(deps+[extra]))),'dependency-extra')

    def test_definition_requires_actual_ct09_surface_and_scope(self):
        for field,value in (('scope',ct09.boundary('two',level='principal')),
                            ('surfaces',[dict(port=ext('port','forged'),port_revision=ext('port-revision','forged'),profile=ext('profile','forged'))])):
            with self.subTest(field=field):
                b=Builder(initialize=False);row=b.definition_row();row=self.changed_record(row,field,value)
                self.reject(b,b.envelope('define',dict(definition=row)))

    def test_install_enable_consume_are_separate_and_nongrants(self):
        b=Builder();begin=b.begin();self.assertEqual(b.decision(begin),'pending')
        self.assertIsNone(b.m.status()['installation'])
        done=b.finish();self.assertEqual(b.decision(done),'installed')
        self.assertIsNone(b.m.status()['enable_decision'])
        enabled=b.lifecycle('enable');self.assertEqual(b.decision(enabled),'enabled')
        consumed=b.lifecycle('consume');self.assertEqual(b.decision(consumed),'usable')
        self.assertEqual(b.m.status()['enable_decision'],enabled['decision'])
        self.assertEqual({k:consumed[k] for k in v.NO_GRANTS},v.NO_GRANTS)

    def test_formal_admission_remains_unresolved_without_gate(self):
        b=Builder(purpose='formal');begin=b.begin()
        self.assertEqual(b.decision(begin),'unresolved')
        self.assertIsNone(b.m.status()['installation'])
        self.assertIsNone(b.m.status()['pending'])

    def test_presence_signature_and_integrity_do_not_install(self):
        b=Builder(initialize=False);b.define()
        b.package(rows=b.package_rows(signature=ext('package-signature','one')))
        self.assertIsNone(b.m.status()['installation'])
        self.assertFalse(b.m.status()['code_executed'])

    def test_disable_withdraws_use_before_uninstall_cleanup(self):
        b=Builder().installed();b.lifecycle('enable')
        disabled=b.lifecycle('disable');self.assertEqual(b.decision(disabled),'disabled')
        self.assertIsNone(b.m.status()['enable_decision'])
        self.assertIsNotNone(b.m.status()['installation'])
        self.assertTrue(b.m.status()['location_reserved'])
        self.assertEqual(b.decision(b.lifecycle('consume')),'unresolved')

    def test_uninstall_requires_retained_data_and_bp04_cleanup(self):
        b=Builder().installed();begin=b.begin('uninstall',target=b.binding())
        self.assertEqual(b.decision(begin),'pending')
        done=b.finish();self.assertEqual(b.decision(done),'uninstalled')
        self.assertFalse(b.m.status()['location_reserved'])

    def test_uninstall_cleanup_survives_revoked_admission_and_trust(self):
        b=Builder().installed();old=b.binding()
        # Cleanup owns a separate authority path; renewed positive admission/trust
        # cannot be a precondition to removing an already installed package.
        b.lifecycle('enable')
        self.assertEqual(b.decision(b.lifecycle('consume',outcomes={'admission':'refuse','trust':'refuse'})),'unresolved')
        self.assertIsNone(b.m.status()['enable_decision'])
        for role in ('admission','trust'):
            source=b.m._sources[role]
            self.assertEqual(b.m._source_outcomes[c.key(source)],'refuse')
        begin=b.begin('uninstall',target=old,outcomes={'admission':'refuse','trust':'refuse'})
        self.assertEqual(b.decision(begin),'pending')
        done=b.finish(outcomes={'admission':'refuse','trust':'refuse'})
        self.assertEqual(b.decision(done),'uninstalled')
        self.assertFalse(b.m.status()['location_reserved'])

    def test_unknown_physical_effects_reserve_location_and_reconcile_same_intent(self):
        b=Builder();b.begin();intent=b.m._pending
        result=b.finish(effects='unknown')
        self.assertEqual(b.decision(result),'unresolved')
        self.assertEqual(b.m.status()['pending'],intent)
        self.assertTrue(b.m.status()['location_reserved'])
        self.assertEqual(b.decision(b.finish(physical='removed',action='reconcile')),'reconciled')
        self.assertFalse(b.m.status()['location_reserved'])
        self.assertEqual(b.decision(b.begin()),'pending')

    def test_pending_intent_new_fence_blocks_reconcile_and_keeps_reservation(self):
        b=Builder();b.begin();intent=b.m._pending
        self.assertEqual(b.decision(b.finish(effects='unknown')),'unresolved')
        b.package('2',b'other inert bytes')
        result=b.begin(target=b.binding('2'))
        self.assertEqual(b.decision(result),'unresolved')
        self.assertEqual(b.m.status()['pending'],intent)
        self.assertTrue(b.m.status()['location_reserved'])
        self.assertEqual(b.decision(b.finish(physical='removed',action='reconcile')),'unresolved')
        self.assertEqual(b.m.status()['pending'],intent)
        self.assertTrue(b.m.status()['location_reserved'])

    def test_pending_intent_same_fence_rejects_new_operation_then_reconciles(self):
        b=Builder();b.begin();intent=b.m._pending
        self.assertEqual(b.decision(b.finish(effects='unknown')),'unresolved')
        b.package('2',b'other inert bytes')
        result=b.begin(target=b.binding('2'),source_revisions={'fencing':1})
        self.assertEqual(b.decision(result),'unresolved')
        self.assertEqual(b.m.status()['pending'],intent)
        self.assertEqual(b.decision(b.finish(physical='removed',action='reconcile')),'reconciled')
        self.assertFalse(b.m.status()['location_reserved'])

    def test_unknown_physical_effects_precede_guard_refusal(self):
        for condition in ('effects','cleanup','no_dual_writer'):
            with self.subTest(condition=condition):
                b=Builder();b.begin()
                result=b.finish(outcomes={'security':'refuse'},**{condition:'unknown'})
                self.assertEqual(b.decision(result),'unresolved')
                self.assertTrue(b.m.status()['location_reserved'])

    def test_reconcile_old_unchanged_preserves_disabled_installed_binding(self):
        b=Builder().installed();old=b.binding();b.lifecycle('enable')
        b.package('2',b'new inert bytes')
        self.assertEqual(b.decision(b.begin('upgrade',target=b.binding('2'),rollback_target=old['package'])),'pending')
        self.assertIsNone(b.m.status()['enable_decision'])
        self.assertEqual(b.decision(b.finish(physical='unknown',effects='unknown')),'unresolved')
        self.assertEqual(b.decision(b.finish(physical='old-unchanged',action='reconcile')),'reconciled')
        self.assertEqual(b.m.resolve(b.m._installed)['binding'],old)
        self.assertIsNone(b.m.status()['enable_decision'])

    def test_stale_admission_cannot_finish_but_reconcile_can_clear(self):
        b=Builder();b.begin();old=b.m._sources['admission']
        result=b.finish(source_revisions={'admission':int(old['revision'])+1})
        self.assertEqual(b.decision(result),'unresolved')
        self.assertIsNone(b.m.status()['installation'])
        self.assertEqual(b.decision(b.finish(physical='removed',action='reconcile')),'reconciled')

    def test_upgrade_and_rollback_bind_exact_old_new_and_fresh_fence(self):
        b=Builder().installed();old=b.binding();b.package('2',b'new inert bytes')
        new=b.binding('2',configuration='two')
        begin=b.begin('upgrade',target=new,rollback_target=old['package'])
        self.assertEqual(b.decision(begin),'pending')
        self.assertEqual(b.decision(b.finish()),'installed')
        self.assertEqual(b.m.resolve(b.m._installed)['binding'],new)
        rollback=b.begin('rollback',target=old,rollback_target=old['package'])
        self.assertEqual(b.decision(rollback),'pending')
        self.assertEqual(b.decision(b.finish()),'installed')
        self.assertEqual(b.m.resolve(b.m._installed)['binding'],old)

    def test_upgrade_old_new_contract_configuration_and_target_drift_reject(self):
        b=Builder().installed();b.package('2',b'new inert bytes');new=b.binding('2')
        bad_old=b.binding(configuration='other')
        e=b.envelope('begin',dict(operation='upgrade',target=new,old=bad_old,
            rollback_target=b.binding()['package']))
        self.reject(b,e,'operation-old-binding')
        bad_contract=b.binding('2');bad_contract['contract']=ext('contract-interface','unlisted')
        e=b.envelope('begin',dict(operation='upgrade',target=bad_contract,old=b.binding(),
            rollback_target=b.binding()['package']))
        self.reject(b,e,'unsupported-contract')
        same_package=b.binding(configuration='different')
        e=b.envelope('begin',dict(operation='upgrade',target=same_package,old=b.binding(),
            rollback_target=b.binding()['package']))
        self.reject(b,e,'upgrade-binding')

    def test_rollback_revoked_trust_and_stale_fence_cannot_reinstall(self):
        b=Builder().installed();old=b.binding();b.package('2',b'new inert bytes')
        new=b.binding('2',configuration='two')
        b.begin('upgrade',target=new,rollback_target=old['package']);b.finish()
        b.lifecycle('enable')
        self.assertEqual(b.decision(b.lifecycle('consume',outcomes={'trust':'refuse'})),'denied')
        result=b.begin('rollback',target=old,rollback_target=old['package'],outcomes={'trust':'refuse'})
        self.assertEqual(b.decision(result),'denied')
        self.assertEqual(b.m.resolve(b.m._installed)['binding'],new)
        result=b.begin('rollback',target=old,rollback_target=old['package'],source_revisions={'fencing':1})
        self.assertEqual(b.decision(result),'unresolved')
        self.assertEqual(b.m.resolve(b.m._installed)['binding'],new)

    def test_admission_cannot_rebind_package_contract_or_configuration(self):
        for drift in ('package','contract','configuration'):
            with self.subTest(drift=drift):
                b=Builder(initialize=False)
                row=b.definition_row(contract_interfaces=v.ordered([ext('contract-interface','one'),ext('contract-interface','two')]))
                b.define(row);b.package();b.begin();b.finish()
                old=b.binding();b.package('2',b'new inert bytes')
                target=b.binding('2') if drift=='package' else b.binding()
                if drift=='contract':target['contract']=ext('contract-interface','two')
                if drift=='configuration':target['configuration']=ext('module-configuration','two')
                # Remove old installation with independent cleanup, preserving known admission binding.
                b.begin('uninstall',target=old);b.finish()
                e=b.envelope('begin',dict(operation='install',target=target,old=None,rollback_target=None),
                    source_revisions={'admission':1})
                self.reject(b,e,'admission-subject-rebind')
                result=b.begin(target=target)
                self.assertEqual(b.decision(result),'pending')
                self.assertNotEqual(b.m.resolve(b.m._pending)['admission']['revision'],'1')

    def test_provenance_source_cannot_rebind_another_package(self):
        b=Builder().installed();old=b.binding();b.package('2',b'changed package')
        e=b.envelope('begin',dict(operation='upgrade',target=b.binding('2'),old=old,rollback_target=old['package']),
            source_revisions={'trust':1})
        self.reject(b,e,'provenance-subject-rebind')
        result=b.begin('upgrade',target=b.binding('2'),rollback_target=old['package'])
        self.assertEqual(b.decision(result),'pending')
        self.assertEqual(b.m._sources['trust']['revision'],'2')

    def test_rollback_needs_fresh_subject_admission_not_historic_grant(self):
        b=Builder().installed();old=b.binding();original=b.m.resolve(b.m._installed)['admission']
        b.package('2',b'new package');b.begin('upgrade',target=b.binding('2'),rollback_target=old['package']);b.finish()
        upgraded=b.m.resolve(b.m._installed)['admission'];self.assertNotEqual(upgraded,original)
        result=b.begin('rollback',target=old,rollback_target=old['package'],source_revisions={'admission':1})
        self.assertEqual(b.decision(result),'unresolved');self.assertIsNone(b.m._pending)
        result=b.begin('rollback',target=old,rollback_target=old['package'])
        self.assertEqual(b.decision(result),'pending');b.finish()
        restored=b.m.resolve(b.m._installed)['admission']
        self.assertNotIn(restored,(original,upgraded))

    def test_definition_successor_binds_exact_predecessor_not_only_sequence(self):
        b=Builder();old=b.m._definition;b.define()
        row=b.definition_row('3')
        self.reject(b,b.envelope('define',dict(definition=row,previous_definition=old)),
                    'exact-definition-predecessor')
        self.assertEqual(b.decision(b.define(row)),'registered')

    def test_same_binding_reinstallation_rejects_old_installation_aba(self):
        b=Builder().installed();old=b.binding();first=b.m._installed
        b.begin('uninstall',target=old);b.finish();b.begin();b.finish()
        second=b.m._installed;self.assertNotEqual(first,second)
        self.assertEqual(b.m.resolve(second)['binding'],old)
        data=dict(operation='uninstall',target=old,old=old,old_installation=first,rollback_target=None)
        self.reject(b,b.envelope('begin',data),'exact-installation-predecessor')
        self.assertEqual(b.decision(b.begin('uninstall',target=old)),'pending')

    def test_guard_missing_unknown_precedes_known_negative(self):
        b=Builder();e=b.envelope('begin',dict(operation='install',target=b.binding(),old=None,rollback_target=None),
                                 outcomes={'security':'refuse'},omit={'trust'})
        result=b.m.apply(e)
        self.assertEqual(b.decision(result),'unresolved')
        self.assertIsNone(b.m._pending)

    def test_guard_source_stale_and_equivocation_fail_closed(self):
        b=Builder();self.assertEqual(b.decision(b.begin(outcomes={'security':'refuse'})),'denied')
        result=b.begin(outcomes={'security':'refuse'},source_revisions={'security':1})
        self.assertEqual(b.decision(result),'denied')
        self.reject(b,b.envelope('begin',dict(operation='install',target=b.binding(),old=None,rollback_target=None),
            outcomes={'security':'permit'},source_revisions={'security':1}),'source-equivocation')

    def test_known_source_highwater_cannot_restore_old_permit(self):
        b=Builder()
        self.assertEqual(b.decision(b.begin(outcomes={'trust':'refuse'})),'denied')
        self.assertEqual(b.decision(b.begin(outcomes={'trust':'refuse'},source_revisions={'security':2})),'denied')
        result=b.begin(source_revisions={'security':1})
        self.assertEqual(b.decision(result),'unresolved')
        self.assertIsNone(b.m.status()['pending'])

    def test_guard_wrong_owner_command_and_source_reject(self):
        for field in ('issuer','command_digest','source'):
            with self.subTest(field=field):
                b=Builder();e=b.envelope('begin',dict(operation='install',target=b.binding(),old=None,rollback_target=None))
                g=e['guards'][0];p=copy.deepcopy(g['payload'])
                if field=='issuer':p[field]='BP02-ModuleLifecycle'
                elif field=='command_digest':p[field]=c.digest('another command')
                else:p[field]=ext('module-authorization-input','wrong')
                e['guards'][0]=c.record('module-input',g['ref']['id'],p,g['ref']['revision'])
                self.reject(b,e,{'issuer':'guard-owner','command_digest':'guard-binding','source':'source-identity'}[field])

    def test_required_role_table_and_duplicate_guard_reject(self):
        for action,operation in (('define',None),('package',None),('begin','install'),
            ('begin','uninstall'),('begin','upgrade'),('begin','rollback'),('finish','uninstall'),
            ('finish','rollback'),('enable',None),('disable',None),('consume',None),('reconcile',None)):
            self.assertEqual(v.roles(action,operation),required_roles(action,operation))
        b=Builder();e=b.envelope('begin',dict(operation='install',target=b.binding(),old=None,rollback_target=None))
        e['guards'].append(copy.deepcopy(e['guards'][0]))
        self.reject(b,e,'guard-role-closure')

    def test_immutable_package_revision_cannot_rebind(self):
        b=Builder();different,deps=b.package_rows(raw=b'different bytes')
        self.reject(b,b.envelope('package',dict(package=different,dependencies=deps)),'reference-rebind')

    def test_new_admission_cut_cannot_enable_old_installation(self):
        b=Builder().installed()
        self.assertEqual(b.decision(b.lifecycle('enable',source_revisions={'admission':2})),'unresolved')
        self.assertIsNone(b.m.status()['enable_decision'])

    def test_bad_receipt_binding_digest_and_fence_leave_intent_atomic(self):
        for field in ('binding_digest','fencing'):
            with self.subTest(field=field):
                b=Builder();b.begin();intent=b.m._pending
                payload=b.m.resolve(intent)
                body=dict(issuer='BP04-ModulePhysical',intent=intent,binding_digest=c.digest(payload),
                    fencing=payload['fencing'],observed_at=0,expires_at=100,physical='target-installed',
                    effects='clear',cleanup='complete',no_dual_writer='proven')
                body[field]=c.digest('wrong') if field=='binding_digest' else ext('module-fencing-input','wrong')
                row=c.record('module-physical-result','wrong-'+field,body)
                e=b.envelope('finish',dict(intent=intent,receipt=row))
                self.reject(b,e,'physical-binding')
                self.assertEqual(b.m.status()['pending'],intent)

    def test_strict_lexical_and_numeric_encoding_rejects(self):
        for field in ('digest-lf','revision-lf','bool-clock','float-clock'):
            with self.subTest(field=field):
                b=Builder();e=b.envelope('begin',dict(operation='install',target=b.binding(),old=None,rollback_target=None))
                if field=='digest-lf':e['guards'][0]['payload']['command_digest']+='\n'
                elif field=='revision-lf':e['guards'][0]['ref']['revision']+='\n'
                elif field=='bool-clock':e['request']['now']=True
                else:e['request']['now']=1.0
                self.reject(b,e,'integer-only' if field=='float-clock' else 'schema')

    def test_rejected_current_head_and_clock_rollback_do_not_mutate(self):
        b=Builder();data=dict(operation='install',target=b.binding(),old=None,rollback_target=None)
        self.reject(b,b.envelope('begin',data,expected=None),'expected-current')
        b.begin(now=9)
        self.reject(b,b.envelope('begin',data,now=8),'clock-rollback')

    def test_conclusive_negative_admission_or_security_denies(self):
        for role in ('admission','security','data','isolation','authorization','trust'):
            with self.subTest(role=role):
                b=Builder();result=b.begin(outcomes={role:'refuse'})
                self.assertEqual(b.decision(result),'denied')
                self.assertIsNone(b.m._pending)

    def test_expired_guard_yields_unresolved(self):
        b=Builder();result=b.begin(expires={'admission':1})
        self.assertEqual(b.decision(result),'unresolved')

    def test_missing_credential_is_unknown_and_refusal_is_denied(self):
        b=Builder();result=b.begin(omit={'credential'})
        self.assertEqual(b.decision(result),'unresolved')
        self.assertIsNone(b.m._pending)
        b=Builder();result=b.begin(outcomes={'credential':'refuse'})
        self.assertEqual(b.decision(result),'denied')

    def test_retained_data_and_cleanup_unknowns_keep_uninstall_reserved(self):
        b=Builder().installed();self.assertEqual(b.decision(b.begin('uninstall',target=b.binding(),
            outcomes={'retained_data':'refuse'})),'denied')
        self.assertTrue(b.m.status()['location_reserved'])
        self.assertEqual(b.decision(b.begin('uninstall',target=b.binding())),'pending')
        self.assertEqual(b.decision(b.finish(cleanup='unknown')),'unresolved')
        self.assertIsNotNone(b.m.status()['installation'])
        self.assertTrue(b.m.status()['location_reserved'])

    def test_wrong_actor_scope_and_environment_reject(self):
        for field in ('actor','scope','environment'):
            with self.subTest(field=field):
                b=Builder();e=b.envelope('begin',dict(operation='install',target=b.binding(),old=None,rollback_target=None))
                if field=='actor':e['request'][field]['principal'][-1]='principal-two'
                if field=='scope':e['request'][field]['principal'][-1]='principal-two'
                if field=='environment':e['request'][field]=ext('test-environment','other')
                self.reject(b,e,'request-binding')

    def test_same_idempotency_replay_and_changed_payload_conflict(self):
        b=Builder();e=b.envelope('begin',dict(operation='install',target=b.binding(),old=None,rollback_target=None))
        first=b.m.apply(e);before=b.m.snapshot()
        self.assertEqual(b.m.apply(e),first);self.assertEqual(b.m.snapshot(),before)
        changed=copy.deepcopy(e);changed['request']['now']=2
        self.reject(b,changed,'idempotency-payload-conflict')

    def test_precommit_and_after_commit_response_loss(self):
        b=Builder();e=b.envelope('begin',dict(operation='install',target=b.binding(),old=None,rollback_target=None))
        before=b.m.snapshot()
        with self.assertRaises(v.SimulatedCrash) as failed:b.m.apply(e,fail_at='before_commit')
        self.assertFalse(failed.exception.committed);self.assertEqual(b.m.snapshot(),before)
        with self.assertRaises(v.SimulatedCrash) as committed:b.m.apply(e,fail_at='after_commit')
        self.assertTrue(committed.exception.committed)
        state=b.m.snapshot();b.m.apply(e);self.assertEqual(b.m.snapshot(),state)

    def test_history_and_detached_views(self):
        b=Builder().installed();copy_model=v.Model(b.cfg,b.m.history(),SCHEMAS)
        self.assertEqual(copy_model.snapshot(),b.m.snapshot())
        status=b.m.status();status['installation']['digest']=c.digest('wrong')
        row=b.m.resolve(b.m._installed);row['binding']['package']['id']='other'
        self.assertIsNotNone(b.m.status()['installation'])

    def test_owned_state_corruption_fails_closed(self):
        b=Builder().installed();b.m._installed['digest']=c.digest('forged')
        with self.assertRaises(v.Rejection) as error:b.m.status()
        self.assertEqual(error.exception.code,'owned-state-integrity')


def run_cases():
    cases=c.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    names=[row['test'] for row in cases]
    methods=sorted(name for name in dir(ModuleTests) if name.startswith('test_'))
    v.need(len(names)==len(set(names)) and sorted(names)==methods,'fixture-test-map')
    suite=unittest.TestSuite(ModuleTests(name) for name in names)
    result=unittest.TextTestRunner(stream=sys.stderr,verbosity=0).run(suite)
    v.need(result.wasSuccessful() and result.testsRun==len(cases),'fixture-failure')
    return dict(scenarios=len(cases),cases=names,fixture_conformant=True,**v.NO_GRANTS)
