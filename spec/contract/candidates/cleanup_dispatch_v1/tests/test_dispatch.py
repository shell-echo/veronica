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
