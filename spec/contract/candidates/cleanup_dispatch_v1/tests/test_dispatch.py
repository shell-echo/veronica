"""Actual unchanged Resource source -> distinct Dispatch Reliability owner; no calls."""
import copy
import unittest
import validate_dispatch as d
r,c,p = d.r,d.c,d.p


class DispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d.check_source()
        cls.fixtures=d.launcher.resource_fixtures()
        cls.fixtures.CompletionTests.setUpClass()
        cls.case=cls.fixtures.CompletionTests()
        cls.resource=cls.case.knowledge_owner(); cls.case.bind(cls.resource); cls.case.cleanup_admit(cls.resource)
        cls.source=dict(inbox=copy.deepcopy(cls.resource._inbox_source),inputs=r.contract_inputs(),history=cls.resource.history())
        cls.base=d.Model(cls.source,d.contract_inputs())

    def pair(self):return copy.deepcopy(self.base),copy.deepcopy(self.resource)

    def resource_read(self, resource):
        return self.case.binding_read(resource,resource.cleanup_execution_admission_read_payload())

    def permission(self,owner,body,read=False):
        payload=owner.read_payload(body) if read else owner.command_payload(body)
        return c.record('cleanup-dispatch-authorization',c.digest([d.VERSION,'read' if read else 'command',payload]),payload)

    def packet(self,owner,resource,identity='ct136-attempt'):
        basis=owner.basis(resource,self.resource_read(resource))
        q=dict(operation='claim-cleanup-dispatch',idempotency=identity,basis=basis)
        for role in d.ROLE_PREDICATES:
            body=owner.authority_payload(basis,role); name='effect_authorization' if role=='effect' else role+'_source'
            q[name]=c.record('cleanup-dispatch-'+role+'-authorization',c.digest([d.VERSION,role,body]),body)
        return dict(request=q,authorization=self.permission(owner,q))

    def claim(self,owner,resource,event=None,fault=None):
        event=self.packet(owner,resource) if event is None else event
        return owner.claim(copy.deepcopy(event),resource,self.resource_read(resource),self.permission(owner,event,True),fault)

    def knowledge(self,owner):
        query=dict(operation='read-cleanup-dispatch-knowledge',version=d.VERSION)
        return owner.knowledge(self.permission(owner,query,True))

    def reject(self,owner,resource,event,read=None,resource_read=None):
        before,other=owner.snapshot(),resource.snapshot()
        with self.assertRaises(d.ERRORS):
            owner.claim(copy.deepcopy(event),resource,self.resource_read(resource) if resource_read is None else resource_read,
                        self.permission(owner,event,True) if read is None else read)
        self.assertEqual(owner.snapshot(),before);self.assertEqual(resource.snapshot(),other)

    def test_00_actual_admission_distinct_owner_atomic_unknown_without_resource_write(self):
        owner,resource=self.pair(); before=resource.snapshot(); saved=owner.snapshot()
        self.assertIsNone(self.knowledge(owner)); self.assertEqual(owner.snapshot(),saved)
        packet=self.packet(owner,resource); result=self.claim(owner,resource,packet)
        self.assertEqual(resource.snapshot(),before);self.assertEqual(result['record']['payload']['issuer'],'BP04-DispatchReliability')
        basis=result['record']['payload']['basis']; self.assertEqual(basis['admission'],self.case.admitted(resource)['record']['ref'])
        self.assertEqual(basis['binding'],self.case.admitted(resource)['record']['payload']['binding'])
        self.assertEqual(basis['proposal']['command'],resource.history()[2]['event']['cleanup'])
        self.assertEqual(basis['key'],resource.key());self.assertEqual(basis['resource'],{name:row['ref'] for name,row in resource.resource().items()})
        self.assertEqual(result['record']['payload']['disposition'],'possibly-dispatched')
        self.assertEqual(result['record']['payload']['outcome'],'unknown');self.assertEqual(result['publication']['payload']['state'],'not-sent')
        self.assertEqual(result['publication']['payload']['source'],result['record']['ref']);self.assertEqual(len(owner.history()),1)
        self.assertEqual(self.knowledge(owner)['record'],result['record'])
        for name in ('call_proven','non_dispatch_proven','dispatch_allowed','retry_allowed','physical_cleanup','physical_fenced','reuse_allowed'):
            self.assertIs(result[name],False,name)
        self.assertTrue(all(value is False for value in result['grants'].values()));self.assertTrue(resource.orphan_obligation()['outstanding'])

    def test_01_real_source_no_receipt_seed_foreign_or_shortened_resource(self):
        owner,resource=self.pair(); packet=self.packet(owner,resource)
        bare=copy.deepcopy(self.source);bare['history']=bare['history'][:4]
        with self.assertRaises(d.ERRORS):d.Model(bare,d.contract_inputs())
        for field,value in [('inputs',{}),('inbox',{}),('history',[self.case.admitted(resource)['record']])]:
            bad=copy.deepcopy(self.source);bad[field]=value
            with self.assertRaises(d.ERRORS):d.Model(bad,d.contract_inputs())
        older=self.case.knowledge_owner();packet['authorization']=self.permission(owner,packet['request'])
        self.reject(owner,older,packet)
        foreign=copy.deepcopy(resource);foreign._key={}
        with self.assertRaises(d.ERRORS):owner.basis(foreign,self.resource_read(resource))
        with self.assertRaises(d.ERRORS):owner.basis({},self.resource_read(resource))
        with self.assertRaises(d.ERRORS):d.Model(self.source,{})

    def test_02_exact_owned_bounds_and_missing_wrong_stage_final_effect(self):
        owner,resource=self.pair(); original=self.packet(owner,resource)
        for field in original['request']['basis']:
            bad=copy.deepcopy(original);bad['request']['basis'][field]={};bad['authorization']=self.permission(owner,bad['request'])
            self.reject(owner,resource,bad)
        for field in ('actor','endpoint','authentication','authority','policy','route'):
            bad=copy.deepcopy(original);bad['request']['basis']['proposal']['selection'][field]=None
            bad['authorization']=self.permission(owner,bad['request']);self.reject(owner,resource,bad)
        sources=[resource.history()[3]['event']['binding']['authorization'],resource.history()[4]['event']['admission']['request']['effect_authorization']]
        for source in sources:
            bad=copy.deepcopy(original);bad['request']['effect_authorization']=source
            bad['authorization']=self.permission(owner,bad['request']);self.reject(owner,resource,bad)
        bad=copy.deepcopy(original);bad['request'].pop('effect_authorization');bad['authorization']=self.permission(owner,bad['request'])
        self.reject(owner,resource,bad);self.assertIsNone(self.knowledge(owner))

    def test_03_independent_sources_command_and_both_current_reads(self):
        owner,resource=self.pair();original=self.packet(owner,resource)
        for role,predicates in d.ROLE_PREDICATES.items():
            name='effect_authorization' if role=='effect' else role+'_source'
            for field in [*predicates,'current','allowed','purpose','admission','basis','source','inputs','issuer']:
                bad=copy.deepcopy(original);row=bad['request'][name];body=copy.deepcopy(row['payload'])
                if field in predicates:body['predicates'][field]=False
                else:body[field]=1 if field in ('current','allowed') else {}
                bad['request'][name]=c.record(row['ref']['kind'],c.digest([d.VERSION,role,body]),body)
                bad['authorization']=self.permission(owner,bad['request']);self.reject(owner,resource,bad)
        for read in (False,True):
            body=owner.read_payload(original) if read else owner.command_payload(original['request'])
            for predicate in body['predicates']:
                changed=copy.deepcopy(body);changed['predicates'][predicate]=False
                guard=c.record('cleanup-dispatch-authorization',c.digest([d.VERSION,'read' if read else 'command',changed]),changed)
                bad=copy.deepcopy(original)
                if not read:bad['authorization']=guard
                self.reject(owner,resource,bad,read=guard if read else None)
        body=resource.cleanup_execution_admission_read_payload()
        for predicate in body['predicates']:
            changed=copy.deepcopy(body);changed['predicates'][predicate]=False
            self.reject(owner,resource,original,resource_read=self.case.binding_read(resource,changed))
        result=self.claim(owner,resource,original);self.assertTrue(result['fresh'])

    def test_04_unique_admission_attempt_exact_replay_conflicts_and_stale_read(self):
        owner,resource=self.pair();original=self.packet(owner,resource);stale=self.permission(owner,original,True)
        result=self.claim(owner,resource,original);saved=owner.snapshot()
        self.reject(owner,resource,original,read=stale)
        replay=self.claim(owner,resource,original);self.assertTrue(replay['historical']);self.assertFalse(replay['fresh'])
        self.assertEqual(replay['record'],result['record']);self.assertEqual(owner.snapshot(),saved)
        for name,value in [('idempotency','different-id'),('basis',{})]:
            bad=copy.deepcopy(original);bad['request'][name]=value;bad['authorization']=self.permission(owner,bad['request'])
            self.reject(owner,resource,bad)
        body=copy.deepcopy(original);body['request']['extra_config']='alternate';body['authorization']=self.permission(owner,body['request'])
        self.reject(owner,resource,body);self.assertFalse(self.knowledge(owner)['retry_allowed'])
        changed=copy.deepcopy(original);row=changed['request']['identity_source'];row['payload']['allowed']=False
        changed['request']['identity_source']=c.record(row['ref']['kind'],row['ref']['id'],row['payload'])
        changed['authorization']=self.permission(owner,changed['request']);self.reject(owner,resource,changed)

    def test_05_late_resource_knowledge_blocks_fresh_claim_not_historical_facts(self):
        owner,resource=self.pair();packet=self.packet(owner,resource);stale_resource=self.resource_read(resource)
        self.case.knowledge(resource);self.reject(owner,resource,packet,resource_read=stale_resource)
        self.reject(owner,resource,packet);self.assertIsNone(self.knowledge(owner))
        owner,resource=self.pair();packet=self.packet(owner,resource);first=self.claim(owner,resource,packet)
        self.case.knowledge(resource);self.case.knowledge(resource,self.case.knowledge_event(resource,'ct136-reconcile',outcome='failed'))
        saved=owner.snapshot();replay=self.claim(owner,resource,packet)
        self.assertTrue(replay['historical']);self.assertEqual(replay['record'],first['record']);self.assertEqual(owner.snapshot(),saved)
        self.assertEqual(self.knowledge(owner)['record'],first['record']);self.assertFalse(replay['dispatch_allowed'])
        changed=copy.deepcopy(packet);changed['request']['idempotency']='reopen';changed['authorization']=self.permission(owner,changed['request'])
        self.reject(owner,resource,changed);self.assertTrue(resource.orphan_obligation()['outstanding'])

    def test_06_fault_windows_response_loss_detachment_and_hidden_typed_seals(self):
        for fault in ('before-commit','after-commit'):
            owner,resource=self.pair();packet=self.packet(owner,resource);before,other=owner.snapshot(),resource.snapshot()
            with self.assertRaises(d.SimulatedCrash) as caught:self.claim(owner,resource,packet,fault)
            self.assertEqual(caught.exception.committed,fault=='after-commit');self.assertEqual(resource.snapshot(),other)
            if fault=='before-commit':self.assertEqual(owner.snapshot(),before);self.assertIsNone(self.knowledge(owner))
            else:self.assertEqual(self.knowledge(owner)['record']['payload']['outcome'],'unknown')
            result=self.claim(owner,resource,packet);self.assertEqual(result['historical'],fault=='after-commit')
        saved=owner.snapshot()
        for value in (result['record'],result['publication'],self.knowledge(owner)['grants'],owner.history(),owner.snapshot()):
            value.clear();self.assertEqual(owner.snapshot(),saved)
        for field in ('_claim','_source_digest','_inputs','_bindings','_publication','_history'):
            for value in (False,1,{}):
                corrupt=copy.deepcopy(owner);setattr(corrupt,field,value)
                with self.assertRaises(d.ERRORS):self.knowledge(corrupt)

    def test_07_full_eight_event_resource_and_single_dispatch_raw_recovery(self):
        resource=self.case.knowledge_owner();self.case.knowledge(resource)
        self.case.knowledge(resource,self.case.knowledge_event(resource,'ct136-max-reconcile',outcome='unknown'))
        self.case.knowledge(resource,self.case.knowledge_event(resource,'ct136-max-late',observation=self.case.protected_observation(resource,'failed','2')))
        self.case.bind(resource);self.case.cleanup_admit(resource)
        self.assertEqual(len(resource.history()),8);other=resource.snapshot()
        source=dict(inbox=copy.deepcopy(resource._inbox_source),inputs=r.contract_inputs(),history=resource.history())
        owner=d.Model(source,d.contract_inputs());first=self.claim(owner,resource);history=owner.history()
        restored=d.Model(copy.deepcopy(source),d.contract_inputs(),copy.deepcopy(history))
        self.assertEqual(restored.snapshot(),owner.snapshot());self.assertEqual(self.knowledge(restored)['record'],first['record'])
        self.assertEqual(resource.snapshot(),other);self.assertEqual(len(resource.use_history()),5)
        bad=copy.deepcopy(history);bad[0]['result']['record']['payload']['outcome']='succeeded'
        with self.assertRaises(d.ERRORS):d.Model(source,d.contract_inputs(),bad)
        for bad in (history+history,[{}],[dict(history[0],extra=True)]):
            with self.assertRaises(d.ERRORS):d.Model(source,d.contract_inputs(),bad)
        bad=copy.deepcopy(history);bad[0]['event']['padding']='x'*(d.ENTRY_LIMIT+1)
        with self.assertRaises(d.ERRORS):d.history_bytes(bad)


    def observation(self, owner, value='succeeded', sequence='1', kind='technical-outcome'):
        owned=owner.observation_basis()
        body=dict(issuer='protected-cleanup-observer',attempt=owned['attempt'],basis=owned['basis'],
                  source=c.record('cleanup-dispatch-producer','fixture-producer',{})['ref'],
                  policy=c.record('cleanup-dispatch-observation-policy','fixture-policy',{})['ref'],
                  sequence=sequence,raw_digest=c.digest(['raw',kind,value,sequence]),kind=kind,value=value)
        return c.record('cleanup-dispatch-observation',c.digest([d.VERSION,owned['attempt'],body['source'],sequence]),body)

    def knowledge_event(self, owner, identity='ct137-observe', observation=None, outcome=None):
        attempt=owner.observation_basis()['attempt']
        if outcome is None:
            observation=self.observation(owner) if observation is None else observation
            payload=owner.source_payload(observation)
            proof=c.record('cleanup-dispatch-source-authorization',c.digest([d.VERSION,'source',payload]),payload)
            q=dict(operation='observe-cleanup-dispatch',idempotency=identity,attempt=attempt,
                   observation=observation,source_authorization=proof)
        else:q=dict(operation='reconcile-cleanup-dispatch',idempotency=identity,attempt=attempt,
                    observations=owner._cut()['observations'],outcome=outcome)
        return dict(request=q,authorization=self.permission(owner,q))

    def apply_knowledge(self,owner,resource,event,fault=None,read=None,resource_read=None):
        method=owner.observe if event['request']['operation']=='observe-cleanup-dispatch' else owner.reconcile
        return method(copy.deepcopy(event),resource,self.resource_read(resource) if resource_read is None else resource_read,
                      self.permission(owner,event,True) if read is None else read,fault)

    def current(self,owner):
        return owner.current_knowledge(self.permission(owner,dict(operation='read-cleanup-dispatch-current',version=d.VERSION),True))

    def reject_knowledge(self,owner,resource,event,**kwargs):
        before,other=owner.snapshot(),resource.snapshot()
        with self.assertRaises(d.ERRORS):self.apply_knowledge(owner,resource,event,**kwargs)
        self.assertEqual(owner.snapshot(),before);self.assertEqual(resource.snapshot(),other)

    def test_08_actual_claim_observation_normalized_success_separate_resource_owner(self):
        owner,resource=self.pair();self.assertIsNone(self.current(owner));first=self.claim(owner,resource)
        before=resource.snapshot();event=self.knowledge_event(owner);stale=self.permission(owner,event,True)
        result=self.apply_knowledge(owner,resource,event);self.assertEqual(result['record'],event['request']['observation'])
        self.assertEqual(result['publication']['payload']['state'],'not-sent');self.assertTrue(self.current(owner)['cut_unreconciled'])
        self.reject_knowledge(owner,resource,event,read=stale)
        normalized=self.apply_knowledge(owner,resource,self.knowledge_event(owner,'ct137-normalized',outcome='succeeded'))
        current=self.current(owner);self.assertEqual(current['resolution'],normalized['record'])
        self.assertEqual(current['outcome'],'succeeded');self.assertEqual(current['disposition'],'dispatched');self.assertFalse(current['cut_unreconciled'])
        self.assertEqual(current['attempt'],first['record']);self.assertEqual(self.knowledge(owner)['record'],first['record'])
        self.assertEqual(resource.snapshot(),before);self.assertTrue(resource.orphan_obligation()['outstanding'])
        for name in ('dispatch_allowed','retry_allowed','call_proven','non_dispatch_proven','physical_cleanup','physical_fenced','reuse_allowed'):
            self.assertIs(current[name],False,name)
        self.assertTrue(all(v is False for v in current['grants'].values()))
        result['record'].clear();current['observations'].clear();self.assertEqual(len(self.current(owner)['observations']),1)

    def test_09_transport_acceptance_conflict_and_late_cut_do_not_invent_success(self):
        for kind,value in (('transport','acknowledged'),('endpoint-report','accepted')):
            owner,resource=self.pair();self.claim(owner,resource)
            event=self.knowledge_event(owner,observation=self.observation(owner,value,kind=kind));self.apply_knowledge(owner,resource,event)
            bad=self.knowledge_event(owner,'false-success',outcome='succeeded');self.reject_knowledge(owner,resource,bad)
            self.apply_knowledge(owner,resource,self.knowledge_event(owner,'normalized',outcome='unknown'))
            resolution=self.current(owner)['resolution']
            self.apply_knowledge(owner,resource,self.knowledge_event(owner,'late-success',self.observation(owner,'succeeded','2')))
            current=self.current(owner);self.assertTrue(current['cut_unreconciled']);self.assertEqual(current['outcome'],'unknown')
            self.assertEqual(current['resolution'],resolution);self.assertEqual(len(current['observations']),2)
            self.assertEqual(current['disposition'],'possibly-dispatched')
            self.reject_knowledge(owner,resource,self.knowledge_event(owner,'second-resolution',outcome='succeeded'))
        owner,resource=self.pair();self.claim(owner,resource)
        for value,seq in (('succeeded','1'),('failed','2')):
            self.apply_knowledge(owner,resource,self.knowledge_event(owner,'conflict-'+seq,self.observation(owner,value,seq)))
        self.reject_knowledge(owner,resource,self.knowledge_event(owner,'conflict-resolution',outcome='succeeded'))
        self.apply_knowledge(owner,resource,self.knowledge_event(owner,'conflict-resolution',outcome='unknown'))
        self.assertEqual(self.current(owner)['outcome'],'unknown')
        self.assertEqual(self.current(owner)['disposition'],'possibly-dispatched')

        for value in ('failed','cancelled','unknown'):
            owner,resource=self.pair();self.claim(owner,resource)
            self.apply_knowledge(owner,resource,self.knowledge_event(owner,observation=self.observation(owner,value)))
            self.apply_knowledge(owner,resource,self.knowledge_event(owner,'terminal-'+value,outcome=value))
            self.assertEqual(self.current(owner)['outcome'],value);self.assertFalse(self.current(owner)['retry_allowed'])
            self.assertEqual(self.current(owner)['disposition'],'possibly-dispatched' if value=='unknown' else 'dispatched')
            self.assertEqual(self.knowledge(owner)['record']['payload']['disposition'],'possibly-dispatched')

    def test_10_exact_original_bounds_source_and_independent_collection_denials(self):
        owner,resource=self.pair();self.claim(owner,resource);original=self.observation(owner)
        for path in (('attempt',),('basis','admission'),('basis','proposal','command'),('basis','proposal','selection','actor'),
                     ('basis','proposal','selection','endpoint'),('basis','proposal','selection','route'),
                     ('basis','proposal','resource','fencing_token'),('sequence',),('raw_digest',)):
            bad=copy.deepcopy(original);target=bad['payload']
            for part in path[:-1]:target=target[part]
            target[path[-1]]='wrong'
            bad=c.record(bad['ref']['kind'],bad['ref']['id'],bad['payload'])
            self.reject_knowledge(owner,resource,self.knowledge_event(owner,observation=bad))
        event=self.knowledge_event(owner)
        for predicate in event['request']['source_authorization']['payload']['predicates']:
            bad=copy.deepcopy(event);row=bad['request']['source_authorization'];row['payload']['predicates'][predicate]=False
            bad['request']['source_authorization']=c.record(row['ref']['kind'],row['ref']['id'],row['payload'])
            bad['authorization']=self.permission(owner,bad['request']);self.reject_knowledge(owner,resource,bad)
        self.apply_knowledge(owner,resource,event)
        changed=copy.deepcopy(original);changed['payload']['value']='failed'
        changed=c.record(changed['ref']['kind'],changed['ref']['id'],changed['payload'])
        self.reject_knowledge(owner,resource,self.knowledge_event(owner,'same-source-sequence-new-bytes',changed))

    def test_11_fresh_collection_both_reads_and_late_resource_restrictions(self):
        owner,resource=self.pair();claim=self.packet(owner,resource);self.claim(owner,resource,claim)
        event=self.knowledge_event(owner);old_resource_read=self.resource_read(resource)
        for field,kind in (('command','command'),('read','read')):
            payload=owner.command_payload(event['request']) if field=='command' else owner.read_payload(event)
            payload['allowed']=False
            denied=c.record('cleanup-dispatch-authorization',c.digest([d.VERSION,kind,payload]),payload)
            bad=copy.deepcopy(event)
            if field=='command':bad['authorization']=denied
            self.reject_knowledge(owner,resource,bad,**({'read':denied} if field=='read' else {}))
        self.case.knowledge(resource)
        self.reject_knowledge(owner,resource,event,resource_read=old_resource_read)
        before=resource.snapshot();self.apply_knowledge(owner,resource,event)
        self.assertEqual(resource.snapshot(),before);self.assertFalse(self.case.admitted(resource)['owner_cut_matches'])
        replay=self.claim(owner,resource,claim);self.assertTrue(replay['historical']);self.assertFalse(replay['dispatch_allowed'])
        self.assertEqual(len(self.current(owner)['observations']),1)

    def test_12_knowledge_atomic_faults_replay_identity_and_complete_cut(self):
        for operation in ('observe','reconcile'):
            owner,resource=self.pair();self.claim(owner,resource)
            if operation=='reconcile':self.apply_knowledge(owner,resource,self.knowledge_event(owner))
            event=self.knowledge_event(owner,operation+'-fault',outcome='succeeded' if operation=='reconcile' else None)
            before=owner.snapshot()
            with self.assertRaises(d.SimulatedCrash) as caught:self.apply_knowledge(owner,resource,event,'before-commit')
            self.assertFalse(caught.exception.committed);self.assertEqual(owner.snapshot(),before)
            with self.assertRaises(d.SimulatedCrash) as caught:self.apply_knowledge(owner,resource,event,'after-commit')
            self.assertTrue(caught.exception.committed);saved=owner.snapshot()
            replay=self.apply_knowledge(owner,resource,event);self.assertTrue(replay['historical']);self.assertEqual(owner.snapshot(),saved)
            bad=copy.deepcopy(event);bad['request']['attempt']={};bad['authorization']=self.permission(owner,bad['request'])
            self.reject_knowledge(owner,resource,bad)
        owner,resource=self.pair();self.claim(owner,resource)
        event=self.knowledge_event(owner);event['request']['idempotency']='ct136-attempt';event['authorization']=self.permission(owner,event['request'])
        self.reject_knowledge(owner,resource,event)
        self.apply_knowledge(owner,resource,self.knowledge_event(owner))
        duplicate=self.knowledge_event(owner,'duplicate-observation');self.reject_knowledge(owner,resource,duplicate)
        self.apply_knowledge(owner,resource,self.knowledge_event(owner,'second-observation',self.observation(owner,'failed','2')))
        event=self.knowledge_event(owner,'full-cut',outcome='unknown');event['request']['observations'].reverse();event['authorization']=self.permission(owner,event['request'])
        self.reject_knowledge(owner,resource,event)
        self.apply_knowledge(owner,resource,self.knowledge_event(owner,'full-cut',outcome='unknown'))
        self.reject_knowledge(owner,resource,self.knowledge_event(owner,'third-observation',self.observation(owner,'unknown','3')))

    def test_13_full_four_entry_recovery_tamper_and_typed_knowledge_seals(self):
        owner,resource=self.pair();self.claim(owner,resource)
        self.apply_knowledge(owner,resource,self.knowledge_event(owner))
        self.apply_knowledge(owner,resource,self.knowledge_event(owner,'resolution',outcome='succeeded'))
        self.apply_knowledge(owner,resource,self.knowledge_event(owner,'late',self.observation(owner,'failed','2')))
        history=owner.history();self.assertEqual(len(history),4)
        restored=d.Model(self.source,d.contract_inputs(),history);self.assertEqual(restored.snapshot(),owner.snapshot())
        self.assertEqual(self.current(restored)['outcome'],'unknown');self.assertTrue(self.current(restored)['cut_unreconciled'])
        for field in ('_observations','_resolution','_knowledge_claims'):
            broken=copy.deepcopy(owner);setattr(broken,field,False)
            with self.assertRaises(d.ERRORS):self.current(broken)
        for bad in (history+history[:1],list(reversed(history)),[dict(history[0],extra=True)]):
            with self.assertRaises(d.ERRORS):d.Model(self.source,d.contract_inputs(),bad)
        bad=copy.deepcopy(history);bad[-1]['result']['record']['payload']['value']='succeeded'
        with self.assertRaises(d.ERRORS):d.Model(self.source,d.contract_inputs(),bad)


    def joint_owner(self, outcome='failed'):
        owner,resource=self.pair();self.claim(owner,resource)
        self.apply_knowledge(owner,resource,self.knowledge_event(owner,observation=self.observation(owner,outcome)))
        self.apply_knowledge(owner,resource,self.knowledge_event(owner,'ct138-normalized',outcome=outcome))
        return owner,resource

    def joint_permission(self,owner,admission_read,basis_read):
        payload=owner.reconciliation_read_payload(admission_read,basis_read)
        return c.record('cleanup-dispatch-authorization',c.digest([d.VERSION,'read',payload]),payload)

    def joint_proofs(self,owner,resource):
        admission_read=self.resource_read(resource)
        basis_read=self.case.binding_read(resource,resource.cleanup_dispatch_read_payload())
        return admission_read,basis_read,self.joint_permission(owner,admission_read,basis_read)

    def joint(self,owner,resource):
        return owner.reconciliation_basis(resource,*self.joint_proofs(owner,resource))

    def reject_joint(self,owner,resource,proofs,target=None):
        before,other=owner.snapshot(),resource.snapshot()
        with self.assertRaises(d.ERRORS):owner.reconciliation_basis(resource if target is None else target,*proofs)
        self.assertEqual(owner.snapshot(),before);self.assertEqual(resource.snapshot(),other)

    def test_14_actual_joint_basis_preserves_independent_facts_and_both_owner_snapshots(self):
        owner,resource=self.joint_owner();before,other=owner.snapshot(),resource.snapshot()
        view=self.joint(owner,resource);attempt=self.knowledge(owner)['record']
        self.assertEqual(view['attempt'],attempt['ref']);self.assertEqual(view['original'],attempt['payload']['basis'])
        self.assertTrue(view['original_owner_cut_matches']);self.assertEqual(view['dispatch']['outcome'],'failed')
        self.assertEqual(view['dispatch']['disposition'],'dispatched');self.assertEqual(view['resource']['outcome'],'unknown')
        self.assertEqual(view['resource']['current'],{name:row['ref'] for name,row in resource.resource().items()})
        self.assertEqual(view['resource']['fencing_token'],resource.resource()['lease']['payload']['fencing_token'])
        self.assertEqual(view['resource']['cleanup_obligation'],resource.cleanup_knowledge()['obligation']['ref'])
        self.assertEqual(len(view['dispatch']['observations']),1);self.assertEqual(view['resource']['observations'],[])
        self.assertTrue(view['preparation_only']);self.assertTrue(view['orphan_obligation_retained'])
        for name in ('globally_atomic','reconciliation_allowed','dispatch_allowed','retry_allowed','call_proven',
                     'non_dispatch_proven','physical_cleanup','physical_fenced','reuse_allowed'):
            self.assertIs(view[name],False,name)
        self.assertTrue(all(value is False for value in view['grants'].values()))
        self.assertEqual(owner.snapshot(),before);self.assertEqual(resource.snapshot(),other)
        self.assertEqual(len(owner.history()),3);self.assertTrue(resource.orphan_obligation()['outstanding'])
        d.common.canonical_json(view)

    def test_15_joint_three_read_permissions_purposes_and_resource_staleness(self):
        owner,resource=self.joint_owner();proofs=self.joint_proofs(owner,resource)
        for index in range(3):
            bad=list(copy.deepcopy(proofs));row=bad[index];row['payload']['allowed']=False
            if index<2:
                bad[index]=self.case.binding_read(resource,row['payload'])
                bad[2]=self.joint_permission(owner,bad[0],bad[1])
            else:bad[2]=c.record(row['ref']['kind'],c.digest([d.VERSION,'read',row['payload']]),row['payload'])
            self.reject_joint(owner,resource,bad)
        bad=list(proofs);bad[2]=self.permission(owner,dict(operation='read-cleanup-dispatch-current',version=d.VERSION),True)
        self.reject_joint(owner,resource,bad)
        for index in (0,1):
            bad=list(proofs);bad[index]=proofs[1-index];bad[2]=self.joint_permission(owner,bad[0],bad[1])
            self.reject_joint(owner,resource,bad)
        self.case.knowledge(resource)
        self.reject_joint(owner,resource,proofs)
        view=self.joint(owner,resource);self.assertFalse(view['original_owner_cut_matches'])
        self.assertEqual(view['dispatch']['outcome'],'failed');self.assertFalse(view['reconciliation_allowed'])

    def test_16_joint_original_fence_current_resource_and_late_dispatch_cuts_stay_distinct(self):
        owner,resource=self.joint_owner('succeeded');original=self.knowledge(owner)['record']['payload']['basis']
        self.case.knowledge(resource,self.case.knowledge_event(resource,observation=self.case.protected_observation(resource,'failed','1')))
        self.case.knowledge(resource,self.case.knowledge_event(resource,'ct138-resource-reconcile',outcome='failed'))
        view=self.joint(owner,resource);self.assertFalse(view['original_owner_cut_matches'])
        self.assertEqual(view['dispatch']['outcome'],'succeeded');self.assertEqual(view['resource']['outcome'],'failed')
        self.assertEqual(view['original'],original)
        self.assertGreater(int(view['resource']['fencing_token']),int(original['proposal']['resource']['fencing_token']))
        proofs=self.joint_proofs(owner,resource)
        self.apply_knowledge(owner,resource,self.knowledge_event(owner,'ct138-late',self.observation(owner,'failed','2')))
        self.reject_joint(owner,resource,proofs)
        view=self.joint(owner,resource)
        self.assertEqual(view['dispatch']['outcome'],'unknown');self.assertEqual(view['dispatch']['disposition'],'possibly-dispatched')
        self.assertTrue(view['dispatch']['cut_unreconciled']);self.assertEqual(view['resource']['outcome'],'failed')
        self.assertFalse(view['resource']['cut_unreconciled']);self.assertEqual(view['original'],original)
        self.assertTrue(resource.orphan_obligation()['outstanding']);self.assertFalse(view['reuse_allowed'])

    def test_17_joint_real_source_unclaimed_and_detached_native_bounded_projection(self):
        owner,resource=self.joint_owner();proofs=self.joint_proofs(owner,resource)
        self.reject_joint(owner,resource,proofs,target={})
        unclaimed,actual=self.pair();self.reject_joint(unclaimed,actual,self.joint_proofs(unclaimed,actual))
        older=self.case.knowledge_owner();self.reject_joint(owner,older,self.joint_proofs(owner,older))
        before,other=owner.snapshot(),resource.snapshot();view=self.joint(owner,resource)
        self.assertLessEqual(len(d.common.canonical_json(view)),65536)
        for value in (view['original'],view['dispatch'],view['resource'],view['read_authorizations'],view['grants']):
            value.clear();self.assertEqual(owner.snapshot(),before);self.assertEqual(resource.snapshot(),other)
