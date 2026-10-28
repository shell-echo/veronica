"""Actual pinned sources, endpoint-local ordering and no physical effects."""
import copy
import unittest
import validate_endpoint as e

d,r,c,p=e.d,e.r,e.c,e.p


class EndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        e.check_source();cls.fixtures=e.launcher.dispatch_fixtures()
        cls.fixtures.DispatchTests.setUpClass();cls.case=cls.fixtures.DispatchTests()
        cls.dispatch,cls.resource=cls.case.pair();cls.case.claim(cls.dispatch,cls.resource)
        cls.source=dict(source=copy.deepcopy(cls.dispatch._source),inputs=d.contract_inputs(),history=cls.dispatch.history())
        cls.base=e.Model(cls.source,e.contract_inputs())

    def trio(self):return copy.deepcopy(self.base),copy.deepcopy(self.dispatch),copy.deepcopy(self.resource)

    def proofs(self,dispatch,resource):
        a,b,j=self.case.joint_proofs(dispatch,resource)
        return dict(admission=a,resource_basis=b,dispatch=j)

    def permission(self,owner,body,read=False):
        payload=owner.read_payload(body) if read else owner.command_payload(body)
        return c.record('cleanup-endpoint-authorization',c.digest([e.VERSION,payload]),payload)

    def packet(self,owner,dispatch,resource,operation=e.ACCEPT,identity='ct139-accept'):
        basis=owner.basis(dispatch,resource,self.proofs(dispatch,resource))
        q=dict(operation=operation,idempotency=identity,basis=basis)
        for role in (('effect','identity','route') if operation==e.ACCEPT else ('fence',)):
            payload=owner.authority_payload(basis,role)
            q[role+'_source']=c.record('cleanup-endpoint-'+role+'-authorization',c.digest([e.VERSION,role,payload]),payload)
        return dict(request=q,authorization=self.permission(owner,q))

    def apply(self,owner,dispatch,resource,event=None,reads=None,read=None,fault=None):
        event=self.packet(owner,dispatch,resource) if event is None else event
        return owner.apply(copy.deepcopy(event),dispatch,resource,self.proofs(dispatch,resource) if reads is None else reads,
                           self.permission(owner,event,True) if read is None else read,fault)

    def reject(self,owner,dispatch,resource,event,**kwargs):
        before,a,b=owner.snapshot(),dispatch.snapshot(),resource.snapshot()
        with self.assertRaises(e.ERRORS):self.apply(owner,dispatch,resource,event,**kwargs)
        self.assertEqual(owner.snapshot(),before);self.assertEqual(dispatch.snapshot(),a);self.assertEqual(resource.snapshot(),b)

    def current(self,owner):
        return owner.knowledge(self.permission(owner,dict(operation='read-cleanup-endpoint-current',version=e.VERSION),True))

    def advance(self,resource):
        case=self.case.case
        case.knowledge(resource,case.knowledge_event(resource,observation=case.protected_observation(resource,'failed','1')))
        case.knowledge(resource,case.knowledge_event(resource,'ct139-resource-reconciliation',outcome='failed'))

    def test_00_actual_claim_endpoint_acceptance_preserves_both_foreign_owners(self):
        owner,dispatch,resource=self.trio();a,b=dispatch.snapshot(),resource.snapshot()
        self.assertIsNone(self.current(owner)['accepted'])
        event=self.packet(owner,dispatch,resource);result=self.apply(owner,dispatch,resource,event)
        row=result['record'];self.assertEqual(row['payload']['admission'],owner._admission)
        self.assertEqual(row['payload']['attempt'],dispatch._claim['ref']);self.assertEqual(row['payload']['endpoint'],owner._endpoint)
        self.assertEqual(row['payload']['state'],'in-flight');self.assertEqual(row['payload']['effect'],'unknown')
        self.assertEqual(row['payload']['original_fence'],owner._watermark)
        self.assertEqual(result['publication']['payload']['state'],'not-sent');self.assertTrue(result['modeled_only'])
        for name in ('globally_atomic','call_proven','physical_acceptance','physical_cleanup','physical_fenced',
                     'dispatch_allowed','retry_allowed','reuse_allowed'):
            self.assertIs(result[name],False,name)
        self.assertTrue(all(value is False for value in result['grants'].values()))
        self.assertEqual(dispatch.snapshot(),a);self.assertEqual(resource.snapshot(),b)
        self.assertTrue(resource.orphan_obligation()['outstanding']);self.assertEqual(len(owner.history()),1)

    def test_01_independent_authorities_three_foreign_reads_and_own_read_denials(self):
        owner,dispatch,resource=self.trio();event=self.packet(owner,dispatch,resource)
        for role in ('effect','identity','route'):
            for name in e.ROLE_PREDICATES[role]:
                bad=copy.deepcopy(event);row=bad['request'][role+'_source'];row['payload']['predicates'][name]=False
                bad['request'][role+'_source']=c.record(row['ref']['kind'],c.digest([e.VERSION,role,row['payload']]),row['payload'])
                bad['authorization']=self.permission(owner,bad['request']);self.reject(owner,dispatch,resource,bad)
        for read in (False,True):
            bad=copy.deepcopy(event);payload=owner.read_payload(event) if read else owner.command_payload(event['request'])
            payload['allowed']=False;denied=c.record('cleanup-endpoint-authorization',c.digest([e.VERSION,payload]),payload)
            if not read:bad['authorization']=denied
            self.reject(owner,dispatch,resource,bad,**({'read':denied} if read else {}))
        for name in r.READ_PREDICATES:
            payload=owner.read_payload(event);payload['predicates'][name]=False
            denied=c.record('cleanup-endpoint-authorization',c.digest([e.VERSION,payload]),payload)
            self.reject(owner,dispatch,resource,event,read=denied)
        for name in sorted(e.READS):
            reads=self.proofs(dispatch,resource);row=reads[name];row['payload']['allowed']=False
            if name!='dispatch':
                reads[name]=self.case.case.binding_read(resource,row['payload'])
                reads['dispatch']=self.case.joint_permission(dispatch,reads['admission'],reads['resource_basis'])
            else:reads[name]=c.record(row['ref']['kind'],c.digest([d.VERSION,'read',row['payload']]),row['payload'])
            self.reject(owner,dispatch,resource,event,reads=reads)
        reads=self.proofs(dispatch,resource);reads['admission']=reads['resource_basis']
        reads['dispatch']=self.case.joint_permission(dispatch,reads['admission'],reads['resource_basis'])
        self.reject(owner,dispatch,resource,event,reads=reads)
        wrong=copy.deepcopy(event);wrong['request']['effect_source']=self.case.packet(dispatch,resource)['request']['effect_authorization']
        wrong['authorization']=self.permission(owner,wrong['request']);self.reject(owner,dispatch,resource,wrong)

    def test_02_exact_bound_basis_actual_source_and_initial_claim_required(self):
        owner,dispatch,resource=self.trio();event=self.packet(owner,dispatch,resource)
        for path in (('key',),('original','admission'),('original','binding'),('original','proposal','command'),
                     ('original','proposal','selection','actor'),('original','proposal','selection','endpoint'),
                     ('original','proposal','selection','route'),('resource','fencing_token')):
            bad=copy.deepcopy(event);target=bad['request']['basis']
            for part in path[:-1]:target=target[part]
            target[path[-1]]='wrong';bad['authorization']=self.permission(owner,bad['request'])
            self.reject(owner,dispatch,resource,bad)
        with self.assertRaises(e.ERRORS):e.Model({'receipt':event},e.contract_inputs())
        source=copy.deepcopy(self.source);source['history']=[]
        with self.assertRaises(e.ERRORS):e.Model(source,e.contract_inputs())
        unclaimed,actual=self.case.pair()
        self.reject(owner,unclaimed,actual,event)
        self.case.apply_knowledge(dispatch,resource,self.case.knowledge_event(dispatch))
        self.reject(owner,dispatch,resource,self.packet(owner,dispatch,resource))

    def test_03_native_resource_advance_and_both_accept_fence_orders(self):
        owner,dispatch,resource=self.trio();old=self.packet(owner,dispatch,resource);proofs=self.proofs(dispatch,resource)
        self.advance(resource)
        self.reject(owner,dispatch,resource,old,reads=proofs)
        event=self.packet(owner,dispatch,resource,e.FENCE,'ct139-fence')
        for name in e.ROLE_PREDICATES['fence']:
            bad=copy.deepcopy(event);row=bad['request']['fence_source'];row['payload']['predicates'][name]=False
            bad['request']['fence_source']=c.record(row['ref']['kind'],c.digest([e.VERSION,'fence',row['payload']]),row['payload'])
            bad['authorization']=self.permission(owner,bad['request']);self.reject(owner,dispatch,resource,bad)
        before=resource.snapshot();result=self.apply(owner,dispatch,resource,event)
        self.assertEqual(owner._watermark,{k:resource.resource()['lease']['payload'][k] for k in owner._watermark})
        self.assertEqual(resource.snapshot(),before);self.assertFalse(result['physical_fenced'])
        self.reject(owner,dispatch,resource,old)
        self.reject(owner,dispatch,resource,self.packet(owner,dispatch,resource))
        owner,dispatch,resource=self.trio();accepted=self.apply(owner,dispatch,resource)
        self.advance(resource);self.apply(owner,dispatch,resource,self.packet(owner,dispatch,resource,e.FENCE,'ct139-fence'))
        current=self.current(owner);self.assertEqual(current['accepted']['ref'],accepted['record']['ref'])
        self.assertGreater(int(current['watermark']['fencing_token']),int(accepted['record']['payload']['watermark']['fencing_token']))
        self.assertTrue(resource.orphan_obligation()['outstanding']);self.assertEqual(current['effect'],'unknown')

    def test_04_atomic_faults_unique_claim_conflicts_and_historical_replay(self):
        for operation in (e.ACCEPT,e.FENCE):
            owner,dispatch,resource=self.trio()
            if operation==e.FENCE:self.advance(resource)
            event=self.packet(owner,dispatch,resource,operation,'ct139-fault')
            before,a,b=owner.snapshot(),dispatch.snapshot(),resource.snapshot()
            with self.assertRaises(e.SimulatedCrash) as caught:self.apply(owner,dispatch,resource,event,fault='before-commit')
            self.assertFalse(caught.exception.committed);self.assertEqual(owner.snapshot(),before)
            stale=self.permission(owner,event,True)
            with self.assertRaises(e.SimulatedCrash) as caught:self.apply(owner,dispatch,resource,event,fault='after-commit')
            self.assertTrue(caught.exception.committed);saved=owner.snapshot()
            self.reject(owner,dispatch,resource,event,read=stale)
            replay=self.apply(owner,dispatch,resource,event);self.assertTrue(replay['historical']);self.assertFalse(replay['fresh'])
            self.assertEqual(owner.snapshot(),saved);self.assertEqual(dispatch.snapshot(),a);self.assertEqual(resource.snapshot(),b)
            self.reject(owner,dispatch,resource,self.packet(owner,dispatch,resource,operation,'ct139-other'))
        owner,dispatch,resource=self.trio();event=self.packet(owner,dispatch,resource);self.apply(owner,dispatch,resource,event)
        self.advance(resource);replay=self.apply(owner,dispatch,resource,event);self.assertTrue(replay['historical'])
        self.reject(owner,dispatch,resource,self.packet(owner,dispatch,resource,e.FENCE,'ct139-accept'))

    def test_05_complete_two_entry_recovery_tamper_bounds_seals_and_detachment(self):
        owner,dispatch,resource=self.trio();self.apply(owner,dispatch,resource);self.advance(resource)
        self.apply(owner,dispatch,resource,self.packet(owner,dispatch,resource,e.FENCE,'ct139-fence'))
        history=owner.history();self.assertEqual(len(history),2)
        restored=e.Model(self.source,e.contract_inputs(),history);self.assertEqual(restored.snapshot(),owner.snapshot())
        for bad in (history+history[:1],[dict(history[0],extra=True)]):
            with self.assertRaises(e.ERRORS):e.Model(self.source,e.contract_inputs(),bad)
        changed=copy.deepcopy(history);changed[0]['result']['record']['payload']['effect']='succeeded'
        with self.assertRaises(e.ERRORS):e.Model(self.source,e.contract_inputs(),changed)
        with self.assertRaises(e.ERRORS):e.Model(self.source,e.contract_inputs(),list(reversed(history)))
        raw=copy.deepcopy(history);raw[0]['event']['request']['idempotency']='x'*65537
        with self.assertRaises(e.ERRORS):e.history_bytes(raw)
        for field in ('_accepted','_fence','_watermark','_bindings'):
            broken=copy.deepcopy(owner);setattr(broken,field,False)
            with self.assertRaises(e.ERRORS):self.current(broken)
        before=owner.snapshot();view=self.current(owner);view['accepted'].clear();view['watermark'].clear();view['grants'].clear()
        history.clear();self.assertEqual(owner.snapshot(),before)
