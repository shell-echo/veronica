"""CT40 finite Provider lifecycle fixtures over actual pinned CT10 and CT39 inputs."""
import copy
import sys
import unittest

import validate_provider_lifecycle as v

c = v.c
sys.modules['validate_provider'] = v.p
sys.modules['validate_capability'] = v.p.cap
ct10 = v.launcher.load_checked('_ct40_provider_fixtures',
    v.ROOT.parent/'provider_v1/tests/test_provider_contract.py',
    '261dca4c0ec1ebe6080f1b5a06063d8b48b7d58dfc8e604ec214f00568b2ea5d')
sys.modules['validate_module_lifecycle'] = v.m
sys.modules['validate_capability'] = v.m.cap
ct39 = v.launcher.load_checked('_ct40_module_fixtures',
    v.ROOT.parent/'module_lifecycle_v1/tests/test_module_lifecycle_contract.py',
    '9528c3f20845ce02ae833ba83dfa348ec8b9d2a74a00c3b84b9459baec3b55d6')
SCHEMAS = v.Schemas()


def ext(kind, name='one', revision='1'):
    return dict(kind=kind, id=name, revision=revision, digest=c.digest([kind,name,revision]))


def required_roles(action, deployment=None):
    if action in ('deactivate','drain'): return ['authorization']
    if action == 'stop': return ['authorization','physical','retained_data','fencing']
    roles = ['authorization','admission','trust','credential','security','isolation','data','binding',
             'module' if deployment == 'package' else 'integration']
    if action in ('activate','consume'): roles += ['capacity','lease','fencing']
    if action == 'consume': roles += ['dispatchability','final_authorization']
    return roles


class Builder:
    def __init__(self, *, deployment='service', purpose='restricted-test', initialize=True):
        self.deployment = deployment
        self.mod = ct39.Builder(purpose=purpose, initialize=(deployment=='package'))
        # Build CT10 native rows against the already updated, authenticated CT02
        # lineage. No old CT10 scope/binding reference survives a lineage rehash.
        self.provider = ct10.Builder(); self.provider.cap = self.mod.cap
        cap = self.provider.cap
        namespace = cap.ref('scope','namespace-scope'); scope = cap.ref('scope','surface-scope')
        definition = self.provider.entity('provider-definition','definition',
            dict(scope=namespace,specification=ct10.ext('definition-content')))
        service = self.provider.entity('external-provider-service','service',
            dict(scope=namespace,integration=ct10.ext('integration'),
                 observations=[ct10.ext('protected-provider-observation','service-private')]))
        surface = copy.deepcopy(cap.request['surface'])
        binding = self.provider.entity('provider-binding','binding',
            dict(definition=definition,service=service,
                surfaces=[dict(surface=surface,classification=cap.ref('classification'),
                               binding=cap.ref('scope-binding'))],
                scope=scope,configurations=[ct10.ext('configuration')],
                observations=[ct10.ext('protected-provider-observation','binding-private')]))
        self.binding = binding; self.definition = definition; self.service = service; self.surface = surface
        self.cfg = dict(lineage=copy.deepcopy(cap.lineage),scope=copy.deepcopy(self.mod.cfg['scope']),
            actor=copy.deepcopy(self.mod.cfg['actor']),capability=cap.database(),provider=self.provider.database(),
            provider_id='provider-one',environment=copy.deepcopy(self.mod.cfg['environment']),purpose=purpose,
            policy=ext('provider-policy'),clock=copy.deepcopy(self.mod.cfg['clock']),epoch=self.mod.cfg['epoch'],
            inputs=v.contract_inputs(),test_context=copy.deepcopy(self.mod.cfg['test_context']))
        self.m = v.Model(self.cfg, schemas=SCHEMAS)
        self.seq = 0; self.instance_seq = 0; self.configuration = None
        if deployment == 'package':
            self.mod.installed(); self.mod.lifecycle('enable')
        if initialize: self.configure()

    def configuration_row(self, revision=None, **changes):
        if revision is None: revision = str(int(self.m._revision['revision'])+1) if self.m._revision else '1'
        binding = v.p.binding(v.p.Database(self.cfg['provider'],self.cfg['capability'],v.p.Schemas()),self.binding)
        deployment = (dict(kind='service',integration=v.p.native(
            v.p.Database(self.cfg['provider'],self.cfg['capability'],v.p.Schemas()),self.service,
            'external-provider-service')['integration']) if self.deployment=='service' else
            dict(kind='package',package=self.mod.packages['1'],contract=self.mod.binding()['contract'],
                 module_configuration=self.mod.binding()['configuration']))
        body = dict(issuer=v.OWNER,definition=self.definition,binding=self.binding,
            profiles=v.ordered([self.surface]),configuration_inputs=copy.deepcopy(binding['configurations']),
            endpoint=ext('protected-endpoint'),transport=ext('protected-transport'),
            settings=dict(timeout_ms=1000,retry_limit=0,streaming=False),
            credentials=[dict(credential=ext('credential-ref'),purpose=ext('credential-purpose'))],
            scope=copy.deepcopy(self.cfg['scope']),deployment=deployment)
        body.update(changes)
        return c.record('provider-configuration',self.cfg['provider_id'],body,revision)

    def module_proof(self):
        if self.deployment != 'package': return None
        receipt = self.mod.lifecycle('consume')
        return dict(config=copy.deepcopy(self.mod.cfg),history=self.mod.m.history(),receipt=receipt)

    def source(self, role, q, outcome='permit', revision=None):
        kind = ('minimum-test-admission' if q['purpose']=='restricted-test' else 'formal-admission') if role=='admission' else {
            'lease':'lease-decision','fencing':'fencing-token','capacity':'capacity-decision'
        }.get(role,'provider-'+role+'-input')
        ident = c.digest(['ct40.source',self.m.config_digest,role])
        previous = self.m._sources.get(role)
        if revision is None:
            if previous is None: revision=1
            elif role == 'authorization': revision=int(previous['revision'])+1
            else:
                known = self.m._source_outcomes.get(c.key(previous))
                subject = self.m.source_subject(role,q)
                bound = self.m._source_subjects.get((role,c.key(previous)))
                revision=int(previous['revision'])+(known!=outcome or not v.same(bound,subject))
        return ext(kind,ident,str(revision))

    def envelope(self, action, data, *, module='auto', now=None, outcomes=None, omit=(),
                 source_revisions=None, expires=None, expected='current', idempotency=None):
        self.seq += 1
        if module == 'auto': module = self.module_proof() if action in ('configure','activate','consume') else None
        if now is None: now = self.mod.m._now if module is not None else max(self.m._now,1)
        q = dict(issuer=v.OWNER,actor=copy.deepcopy(self.cfg['actor']),scope=copy.deepcopy(self.cfg['scope']),
            environment=copy.deepcopy(self.cfg['environment']),purpose=self.cfg['purpose'],
            policy=copy.deepcopy(self.cfg['policy']),clock=copy.deepcopy(self.cfg['clock']),epoch=self.cfg['epoch'],
            action=action,data=copy.deepcopy(data),module_cut=v.module_cut(module),inputs=[],
            idempotency=idempotency or 'ct40-command-'+str(self.seq),
            expected=self.m._head if expected=='current' else expected,now=now)
        deployment = self.deployment if action in ('configure','activate','consume') else None
        selected=[]
        for role in required_roles(action,deployment):
            if role not in omit:
                outcome=(outcomes or {}).get(role,'permit')
                selected.append((role,outcome,self.source(role,q,outcome,(source_revisions or {}).get(role))))
        q['inputs']=v.ordered([dict(role=role,source=source) for role,_,source in selected])
        guards=[]
        for role,outcome,source in selected:
            authority=v.authority(role,q['purpose'])
            old=self.m._guard_heads.get(role)
            revision=str(int(old['revision'])+1 if old else 1)
            body=dict(role=role,issuer=authority['id'],authority=authority,
                command_digest=v.command_digest(self.m.config_digest,q),config_digest=self.m.config_digest,
                purpose=q['purpose'],previous=old,observed_at=0,expires_at=(expires or {}).get(role,100),
                outcome=outcome,source=source)
            guards.append(c.record('provider-input',c.digest(['ct40.input',self.m.config_digest,role]),body,revision))
        return dict(request=q,guards=guards,module=copy.deepcopy(module))

    def apply(self,action,data,*,fail_at=None,**options):
        return self.m.apply(self.envelope(action,data,**options),fail_at=fail_at)
    def outcome(self,result): return self.m.resolve(result['decision'])['outcome']
    def configure(self,row=None,**options):
        if row is None: row=self.configuration_row()
        result=self.apply('configure',dict(configuration=row,previous_configuration=self.m._revision,
            previous_decision=self.m._configuration_head),**options)
        if self.outcome(result)=='active': self.configuration=row['ref']
        return result
    def deactivate(self,**options):
        return self.apply('deactivate',dict(configuration=self.m._configuration,
            previous_decision=self.m._configuration_head),**options)
    def activate_data(self,*,instance=None,resource=None,admission=None):
        self.instance_seq+=1
        if resource is None: resource=ext('provider-resource','resource-'+str(self.instance_seq))
        if instance is None:
            body=dict(issuer=v.OWNER,configuration=self.m._configuration,binding=self.binding,resource=resource,
                scope=copy.deepcopy(self.cfg['scope']),environment=copy.deepcopy(self.cfg['environment']),
                purpose=self.cfg['purpose'])
            instance=c.record('provider-instance','instance-'+str(self.instance_seq),body)
        subject=dict(configuration=self.m._configuration,instance=instance['ref'],resource=resource)
        sources={role:self.source(role,dict(data={}),revision=None) for role in ()}
        for role in ('capacity','lease','fencing'):
            old=self.m._sources.get(role)
            old_subject=self.m._source_subjects.get((role,c.key(old))) if old else None
            revision=1 if old is None else int(old['revision'])+(not v.same(old_subject,subject))
            kind={'capacity':'capacity-decision','lease':'lease-decision','fencing':'fencing-token'}[role]
            sources[role]=ext(kind,c.digest(['ct40.source',self.m.config_digest,role]),str(revision))
        if admission is None: admission=self.m.resolve(self.m._configuration_head)['admission']
        return dict(configuration=self.m._configuration,configuration_decision=self.m._configuration_head,
            previous_activation=self.m._activation,instance=instance,resource=resource,
            lease=sources['lease'],fencing=sources['fencing'],capacity=sources['capacity'],admission=admission)
    def activate(self,data=None,**options):
        return self.apply('activate',data or self.activate_data(),**options)
    def drain(self,**options):
        return self.apply('drain',dict(activation=self.m._activation),**options)
    def stop(self,*,stopped='proven',cleanup='complete',effects='clear',receipt=None,**options):
        a=self.m.resolve(self.m._reservation)
        if receipt is None:
            body=dict(issuer='BP04-ResourceLifecycle',activation=self.m._reservation,instance=a['instance'],
                resource=a['resource'],fencing=a['fencing'],observed_at=0,expires_at=100,
                stopped=stopped,cleanup=cleanup,effects=effects)
            receipt=c.record('provider-physical-result','stop-'+str(self.seq+1),body)
        return self.apply('stop',dict(activation=self.m._activation,receipt=receipt),**options)
    def consume(self,*,operation=None,payload_digest=None,**options):
        return self.apply('consume',dict(activation=self.m._activation,
            operation=operation or ext('provider-operation'),payload_digest=payload_digest or c.digest('payload')),
            **options)


class ProviderLifecycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self,b,e,code=None):
        before=b.m.snapshot()
        with self.assertRaises(v.Rejection) as failure:b.m.apply(e)
        if code:self.assertEqual(failure.exception.code,code)
        self.assertEqual(b.m.snapshot(),before)

    def changed_record(self,row,field,value):
        payload=copy.deepcopy(row['payload']);payload[field]=value
        return c.record(row['ref']['kind'],row['ref']['id'],payload,row['ref']['revision'])

    def test_service_configuration_activation_and_fresh_use_are_distinct(self):
        b=Builder();self.assertIsNone(b.m.status()['activation'])
        self.assertEqual(b.m.resolve(b.m._configuration_head)['outcome'],'active')
        result=b.activate();self.assertEqual(b.outcome(result),'active')
        self.assertTrue(b.m.status()['resource_reserved'])
        use=b.consume();self.assertEqual(b.outcome(use),'eligible')
        self.assertEqual({k:use[k] for k in v.NO_GRANTS},v.NO_GRANTS)

    def test_configuration_preserves_actual_ct10_binding_and_profile_identity(self):
        b=Builder();body=b.m.resolve(b.m._configuration)
        db=v.p.Database(b.cfg['provider'],b.cfg['capability'],v.p.Schemas())
        native=v.p.binding(db,b.binding)
        self.assertEqual(body['definition'],native['definition'])
        self.assertEqual(body['profiles'],v.ordered([x['surface'] for x in native['surfaces']]))
        self.assertEqual(body['configuration_inputs'],native['configurations'])
        self.assertEqual(body['scope'],b.cfg['scope'])

    def test_wrong_profile_binding_integration_and_credential_purpose_reject(self):
        for field,value,code in (
            ('profiles',[],'exact-supported-profiles'),
            ('definition',ext('provider-definition','wrong'),'configuration-binding'),
            ('configuration_inputs',[],'configuration-binding'),
            ('deployment',dict(kind='service',integration=ext('integration','wrong')),'service-integration'),
            ('credentials',[dict(credential=ext('endpoint'),purpose=ext('credential-purpose'))],'credential-reference-purpose')):
            with self.subTest(field=field):
                b=Builder(initialize=False);row=b.configuration_row()
                self.reject(b,b.envelope('configure',dict(configuration=self.changed_record(row,field,value),
                    previous_configuration=None,previous_decision=None)),code)

    def test_secret_or_private_configuration_field_rejects_closed_schema(self):
        for field in ('credential_secret','sdk_session','endpoint_url'):
            with self.subTest(field=field):
                b=Builder(initialize=False);row=b.configuration_row()
                altered=self.changed_record(row,field,'private')
                self.reject(b,b.envelope('configure',dict(configuration=altered,
                    previous_configuration=None,previous_decision=None)),'schema')

    def test_immutable_configuration_revision_and_predecessor_cas(self):
        b=Builder();old=b.m._configuration
        altered=b.configuration_row(revision='1',settings=dict(timeout_ms=2000,retry_limit=0,streaming=False))
        self.reject(b,b.envelope('configure',dict(configuration=altered,
            previous_configuration=old,previous_decision=b.m._configuration_head)),'reference-rebind')
        next_row=b.configuration_row()
        self.reject(b,b.envelope('configure',dict(configuration=next_row,
            previous_configuration=None,previous_decision=b.m._configuration_head)),'configuration-predecessor')

    def test_package_path_consumes_real_current_module_without_writing_owner(self):
        b=Builder(deployment='package');self.assertEqual(b.m.resolve(b.m._configuration_head)['outcome'],'active')
        e=b.envelope('activate',b.activate_data())
        before=b.mod.m.history();result=b.m.apply(e)
        self.assertEqual(b.mod.m.history(),before)
        self.assertEqual(b.outcome(result),'active')
        self.assertEqual(b.outcome(b.consume()),'eligible')

    def test_package_module_cut_and_receipt_must_match_latest_transcript(self):
        b=Builder(deployment='package');data=b.activate_data();e=b.envelope('activate',data)
        e['request']['module_cut']=c.digest('wrong')
        self.reject(b,e,'module-cut-binding')
        bad=copy.deepcopy(b.m.history()[0]['module']);bad['receipt']['decision']['digest']=c.digest('forged')
        self.reject(b,b.envelope('activate',data,module=bad),'module-current-receipt')

    def test_package_history_cannot_roll_back_or_rebind(self):
        b=Builder(deployment='package');old=copy.deepcopy(b.m.history()[0]['module'])
        b.activate()
        data=dict(activation=b.m._activation,operation=ext('provider-operation'),payload_digest=c.digest('payload'))
        self.reject(b,b.envelope('consume',data,module=old),'module-history-rollback')
        bad=copy.deepcopy(b.m.history()[-1]['module'])
        bad['config']['module_id']='other'
        self.reject(b,b.envelope('consume',data,module=bad))

    def test_corrupt_fresh_module_transcript_normalizes_rejection_atomically(self):
        b=Builder(deployment='package');data=b.activate_data()
        fresh=b.module_proof()
        # The pinned prefix consumed at configuration remains exact. Corrupt
        # only the newly appended CT39 consume command's owned guard record.
        fresh['history'][-1]['guards'][0]['ref']['digest']=c.digest('corrupt-ct39-guard')
        e=b.envelope('activate',data,module=fresh)
        self.reject(b,e,'module-record-digest')

    def test_disabled_module_cannot_support_new_provider_activation(self):
        b=Builder(deployment='package');b.mod.lifecycle('disable')
        result=b.activate()
        self.assertEqual(b.outcome(result),'unresolved')
        self.assertIsNone(b.m.status()['activation'])

    def test_package_configuration_needs_module_proof(self):
        b=Builder(deployment='package',initialize=False)
        self.assertEqual(b.outcome(b.configure(module=None)),'unresolved')
        self.assertIsNone(b.m.status()['configuration'])

    def test_formal_path_remains_unresolved_even_with_all_permit(self):
        b=Builder(purpose='formal',initialize=False)
        self.assertEqual(b.outcome(b.configure()),'unresolved')
        self.assertIsNone(b.m.status()['configuration'])

    def test_missing_role_dominates_negative_and_duplicate_role_rejects(self):
        b=Builder(initialize=False);row=b.configuration_row()
        result=b.configure(row,outcomes={'security':'refuse'},omit={'credential'})
        self.assertEqual(b.outcome(result),'unresolved')
        b=Builder(initialize=False);e=b.envelope('configure',dict(configuration=b.configuration_row(),
            previous_configuration=None,previous_decision=None))
        e['guards'].append(copy.deepcopy(e['guards'][0]))
        e['request']['inputs']=v.ordered([dict(role=x['payload']['role'],source=x['payload']['source'])
                                          for x in e['guards']])
        for index,old in enumerate(e['guards']):
            body=copy.deepcopy(old['payload']);body['command_digest']=v.command_digest(b.m.config_digest,e['request'])
            e['guards'][index]=c.record('provider-input',old['ref']['id'],body,old['ref']['revision'])
        self.reject(b,e,'guard-role-closure')

    def test_required_role_table_has_independent_activation_and_use_owners(self):
        for action,deployment in (('configure','service'),('configure','package'),('activate','service'),
            ('activate','package'),('consume','service'),('consume','package'),('deactivate',None),
            ('drain',None),('stop',None)):
            self.assertEqual(v.roles(action,deployment),required_roles(action,deployment))

    def test_current_bp03_or_bp04_negative_blocks_activation(self):
        for role in ('authorization','admission','trust','credential','security','isolation','data',
                     'binding','integration','capacity','lease','fencing'):
            with self.subTest(role=role):
                b=Builder();result=b.activate(outcomes={role:'refuse'})
                # A new admission source also invalidates the exact admission
                # bound to the active configuration, so it is unresolved.
                self.assertEqual(b.outcome(result),'unresolved' if role=='admission' else 'denied')
                self.assertIsNone(b.m.status()['activation'])

    def test_work_needs_dispatchability_and_final_authorization_separately(self):
        for role in ('dispatchability','final_authorization'):
            with self.subTest(role=role):
                b=Builder();b.activate()
                result=b.consume(outcomes={role:'refuse'})
                self.assertEqual(b.outcome(result),'denied')
                self.assertTrue(b.m.status()['resource_reserved'])
                self.assertEqual(b.outcome(b.consume()),'unresolved')

    def test_drain_prevents_new_use_and_cleanup_releases_resource(self):
        b=Builder();b.activate();self.assertEqual(b.outcome(b.drain()),'draining')
        self.assertEqual(b.outcome(b.consume()),'unresolved')
        self.assertTrue(b.m.status()['resource_reserved'])
        self.assertEqual(b.outcome(b.stop()),'inactive')
        self.assertFalse(b.m.status()['resource_reserved'])

    def test_unknown_stop_keeps_reservation_and_new_activation_blocked(self):
        b=Builder();b.activate()
        self.assertEqual(b.outcome(b.stop(effects='unknown')),'unresolved')
        self.assertTrue(b.m.status()['resource_reserved'])
        self.assertEqual(b.outcome(b.activate()),'unresolved')

    def test_deactivate_withdraws_use_but_does_not_prove_cleanup(self):
        b=Builder();b.activate();self.assertEqual(b.outcome(b.deactivate()),'inactive')
        self.assertTrue(b.m.status()['resource_reserved'])
        self.assertEqual(b.outcome(b.consume()),'unresolved')
        self.assertEqual(b.outcome(b.stop()),'inactive')

    def test_deactivated_configuration_cannot_reactivate_with_old_admission(self):
        b=Builder();admission=b.m.resolve(b.m._configuration_head)['admission']
        self.assertEqual(b.outcome(b.deactivate()),'inactive')
        # Pass the historical admission explicitly: an inactive decision has
        # no admission field, and cannot be promoted to a fresh one.
        data=b.activate_data(admission=admission)
        result=b.activate(data)
        self.assertEqual(b.outcome(result),'unresolved')
        self.assertIsNone(b.m.status()['activation'])

    def test_configuration_change_withdraws_old_instance_and_new_fence_required(self):
        b=Builder();b.activate();old_activation=b.m._reservation
        old_ref=b.m.resolve(old_activation)['instance']
        old_instance=c.record(old_ref['kind'],old_ref['id'],b.m.resolve(old_ref),old_ref['revision'])
        old_resource=old_instance['payload']['resource']
        self.assertEqual(b.outcome(b.consume()),'eligible')
        self.assertEqual(b.outcome(b.configure()),'active')
        self.assertEqual(b.outcome(b.consume()),'unresolved')
        self.assertEqual(b.m._reservation,old_activation)
        old_configuration=b.m.resolve(old_activation)['configuration']
        drained=b.drain();self.assertEqual(b.outcome(drained),'draining')
        self.assertEqual(b.m.resolve(drained['decision'])['configuration'],old_configuration)
        stopped=b.stop();self.assertEqual(b.outcome(stopped),'inactive')
        self.assertEqual(b.m.resolve(stopped['decision'])['configuration'],old_configuration)
        fresh=b.activate()
        self.assertEqual(b.outcome(fresh),'active')
        current=b.m.resolve(fresh['decision'])
        self.assertNotEqual(current['instance'],old_ref)
        self.assertGreater(int(current['fencing']['revision']),int(b.m.resolve(old_activation)['fencing']['revision']))
        self.assertEqual(b.outcome(b.stop()),'inactive')
        reused=b.envelope('activate',b.activate_data(instance=old_instance,resource=old_resource))
        self.reject(b,reused,'instance-binding')
        self.assertFalse(b.m.status()['resource_reserved'])

    def test_stopped_instance_slot_cannot_reactivate_even_with_fresh_fence(self):
        b=Builder();first=b.activate();used=b.m.resolve(first['decision'])
        ref=used['instance'];row=c.record(ref['kind'],ref['id'],b.m.resolve(ref),ref['revision'])
        self.assertEqual(b.outcome(b.stop()),'inactive')
        data=b.activate_data(instance=row,resource=used['resource'])
        data['fencing']=ext('fencing-token',c.digest(['ct40.source',b.m.config_digest,'fencing']),'2')
        result=b.activate(data,source_revisions={'fencing':2})
        self.assertEqual(b.outcome(result),'unresolved')
        self.assertFalse(b.m.status()['resource_reserved'])
        self.assertIn(c.slot(ref),b.m._instances)

    def test_missing_owner_input_unknown_precedes_refusal(self):
        b=Builder(initialize=False);row=b.configuration_row()
        result=b.configure(row,outcomes={'security':'refuse'},omit={'trust'})
        self.assertEqual(b.outcome(result),'unresolved')
        self.assertIsNone(b.m.status()['configuration'])

    def test_denied_configuration_keeps_immutable_revision_and_allows_successor(self):
        b=Builder(initialize=False)
        self.assertEqual(b.outcome(b.configure(outcomes={'security':'refuse'})),'denied')
        self.assertIsNone(b.m.status()['configuration'])
        self.assertEqual(b.m.status()['configuration_revision']['revision'],'1')
        self.assertEqual(b.outcome(b.configure()),'active')
        self.assertEqual(b.m.status()['configuration_revision']['revision'],'2')

    def test_exact_replay_and_both_commit_windows(self):
        b=Builder();data=b.activate_data();e=b.envelope('activate',data)
        before=b.m.snapshot()
        with self.assertRaises(v.SimulatedCrash) as failure:b.m.apply(e,fail_at='before_commit')
        self.assertFalse(failure.exception.committed);self.assertEqual(b.m.snapshot(),before)
        with self.assertRaises(v.SimulatedCrash) as failure:b.m.apply(e,fail_at='after_commit')
        self.assertTrue(failure.exception.committed)
        state=b.m.snapshot();self.assertEqual(b.m.apply(e),b.m._replays[e['request']['idempotency']]['result'])
        self.assertEqual(b.m.snapshot(),state)

    def test_same_request_different_guard_source_has_distinct_decision_and_exact_inputs(self):
        b=Builder(initialize=False)
        row=b.configuration_row()
        first=b.envelope('configure',dict(configuration=row,previous_configuration=None,previous_decision=None))
        second=copy.deepcopy(first)
        guard=next(x for x in second['guards'] if x['payload']['role']=='security')
        altered=copy.deepcopy(guard['payload'])
        altered['source']['revision']='2'
        second['guards'][second['guards'].index(guard)]=c.record('provider-input',guard['ref']['id'],altered)
        self.reject(b,second,'request-input-cut')
        second['request']['inputs']=v.ordered([dict(role=x['payload']['role'],source=x['payload']['source'])
                                              for x in second['guards']])
        self.assertNotEqual(v.command_digest(b.m.config_digest,first['request']),
                            v.command_digest(b.m.config_digest,second['request']))
        for index,old in enumerate(second['guards']):
            body=copy.deepcopy(old['payload'])
            body['command_digest']=v.command_digest(b.m.config_digest,second['request'])
            second['guards'][index]=c.record('provider-input',old['ref']['id'],body,old['ref']['revision'])
        left=v.Model(b.cfg,schemas=SCHEMAS);right=v.Model(b.cfg,schemas=SCHEMAS)
        a=left.apply(first);z=right.apply(second)
        self.assertEqual(left.resolve(a['decision'])['outcome'],'active')
        self.assertEqual(right.resolve(z['decision'])['outcome'],'active')
        same_business=copy.deepcopy(second['request']);same_business['inputs']=first['request']['inputs']
        self.assertEqual(first['request'],same_business)
        self.assertNotEqual(a['decision'],z['decision'])
        self.assertNotEqual(a['current'],z['current'])
        for model,result,envelope in ((left,a,first),(right,z,second)):
            inputs=v.ordered([x['ref'] for x in envelope['guards']])
            self.assertEqual(model.resolve(result['decision'])['inputs'],inputs)
            self.assertEqual(model.resolve(result['current'])['inputs'],inputs)

    def test_idempotency_conflict_is_not_a_second_command(self):
        b=Builder();e=b.envelope('activate',b.activate_data());b.m.apply(e)
        conflict=copy.deepcopy(e)
        guard=conflict['guards'][0];body=copy.deepcopy(guard['payload']);body['expires_at']=101
        conflict['guards'][0]=c.record('provider-input',guard['ref']['id'],body,guard['ref']['revision'])
        self.reject(b,conflict,'idempotency-payload-conflict')

    def test_source_equivocation_rejects_without_partial_owner_state(self):
        b=Builder();self.assertEqual(b.outcome(b.activate(outcomes={'security':'refuse'})),'denied')
        data=b.activate_data();e=b.envelope('activate',data,source_revisions={'security':2})
        self.reject(b,e,'source-equivocation')

    def test_stop_receipt_must_bind_reserved_instance_resource_and_fence(self):
        b=Builder();b.activate();a=b.m.resolve(b.m._reservation)
        for field,value in (('instance',ext('provider-instance','other')),
                            ('resource',ext('provider-resource','other')),
                            ('fencing',ext('fencing-token','other'))):
            with self.subTest(field=field):
                body=dict(issuer='BP04-ResourceLifecycle',activation=b.m._reservation,
                    instance=a['instance'],resource=a['resource'],fencing=a['fencing'],
                    observed_at=0,expires_at=100,stopped='proven',cleanup='complete',effects='clear')
                body[field]=value
                receipt=c.record('provider-physical-result','bad-'+field,body)
                e=b.envelope('stop',dict(activation=b.m._activation,receipt=receipt))
                self.reject(b,e,'physical-binding')

    def test_strict_line_endings_and_boolean_numbers_reject(self):
        b=Builder(initialize=False)
        for location in ('revision','digest','module_cut','now','guard_time'):
            with self.subTest(location=location):
                e=b.envelope('configure',dict(configuration=b.configuration_row(),
                    previous_configuration=None,previous_decision=None))
                if location=='revision':e['request']['data']['configuration']['ref']['revision']='1\n'
                elif location=='digest':e['guards'][0]['payload']['source']['digest']+='\n'
                elif location=='module_cut':e['request']['module_cut']=c.digest('not-a-module')+'\n'
                elif location=='now':e['request']['now']=True
                else:e['guards'][0]['payload']['expires_at']=True
                self.reject(b,e,'schema')

    def test_guard_owner_and_current_head_are_independent(self):
        b=Builder(initialize=False);data=dict(configuration=b.configuration_row(),
            previous_configuration=None,previous_decision=None)
        e=b.envelope('configure',data)
        old=e['guards'][0];altered=copy.deepcopy(old['payload']);altered['issuer']='other-owner'
        e['guards'][0]=c.record('provider-input',old['ref']['id'],altered,old['ref']['revision'])
        self.reject(b,e,'guard-owner')
        e=b.envelope('configure',data,expected=None)
        self.assertEqual(b.outcome(b.m.apply(e)),'active')
        stale=b.envelope('deactivate',dict(configuration=b.m._configuration,
            previous_decision=b.m._configuration_head),expected=None)
        self.reject(b,stale,'expected-current')

    def test_expired_guard_dominates_refusal_and_never_activates(self):
        b=Builder(initialize=False)
        result=b.configure(outcomes={'security':'refuse'},expires={'trust':1})
        self.assertEqual(b.outcome(result),'unresolved')
        self.assertIsNone(b.m.status()['configuration'])

    def test_old_source_cannot_restore_current_after_refusal(self):
        b=Builder();b.activate()
        self.assertEqual(b.outcome(b.consume()),'eligible')
        self.assertEqual(b.outcome(b.consume(outcomes={'dispatchability':'refuse'})),'denied')
        head=copy.deepcopy(b.m._sources['dispatchability'])
        self.assertEqual(head['revision'],'2')
        again=b.consume(source_revisions={'dispatchability':1})
        self.assertEqual(b.outcome(again),'unresolved')
        self.assertEqual(b.m._sources['dispatchability'],head)

    def test_tampered_history_cannot_be_reloaded_as_proven_current(self):
        b=Builder();b.activate();history=b.m.history()
        history[-1]['guards'][0]['payload']['outcome']='refuse'
        with self.assertRaises(v.Rejection):v.Model(b.cfg,history,SCHEMAS)

    def test_owned_history_replay_and_mutable_returns_detach(self):
        b=Builder();b.activate();copy_model=v.Model(b.cfg,b.m.history(),SCHEMAS)
        self.assertEqual(copy_model.snapshot(),b.m.snapshot())
        status=b.m.status();status['activation']['digest']=c.digest('wrong')
        self.assertEqual(b.m.resolve(b.m._activation)['outcome'],'active')


def run_cases():
    cases=c.common.read_json(v.ROOT/'fixtures/cases.json')['cases']
    names=[row['test'] for row in cases]
    methods=sorted(name for name in dir(ProviderLifecycleTests) if name.startswith('test_'))
    v.need(len(names)==len(set(names)) and sorted(names)==methods,'fixture-test-map')
    result=unittest.TextTestRunner(stream=sys.stderr,verbosity=0).run(
        unittest.TestSuite(ProviderLifecycleTests(name) for name in names))
    v.need(result.wasSuccessful() and result.testsRun==len(cases),'fixture-failure')
    return dict(scenarios=len(cases),cases=names,fixture_conformant=True,**v.NO_GRANTS)
