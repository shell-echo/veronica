"""Actual Resource Inbox to inherited BP04 use completion; no positive mocks."""
import copy
import unittest
import validate_completion as r
c, p, u, v, m, common = r.c, r.p, r.u, r.v, r.m, r.common


def permission(owner, packet, read=False):
    payload = owner.read_payload(packet) if read else owner.authorization_payload(packet['request'])
    return c.record('resource-completion-authorization', r.authorization_id(payload, read), payload)


def event(owner, attempt=None, identity='ct128-settle', guard_edits=None):
    source = owner._inbox_source
    native = p.Model(copy.deepcopy(source['config']), copy.deepcopy(source['history']))
    if attempt is None:
        attempt = next(row['ref'] for row in native.records() if row['ref']['kind'] == 'inbox-attempt'
                       and row['payload']['destination'] == 'resource')
    original = owner._completion_material['facts']['resource_obligation']['ref']
    fixture = m.launcher.publication_fixtures().Builder(source['config'])
    fixture.m, fixture.sequence = native, 100
    inbox = fixture.envelope('consume', attempt=attempt, idempotency=identity, expected=original,
              value=c.digest([r.VERSION, owner._completion_material['completion']['ref'], owner.use_admission()['ref'], original]),
              guard_edits=guard_edits)
    state = owner.resource()
    q = dict(operation='settle-resource-use-completion', idempotency=identity, attempt=attempt,
             completion=owner._completion_material['completion']['ref'], use=owner.use_admission()['ref'],
             work=owner.work_admission()['ref'], command=owner._completion_material['completion']['payload']['command'],
             expected_obligation=original, generation=state['lease']['payload']['generation'],
             fencing_token=state['lease']['payload']['fencing_token'], ownership=owner.use_admission()['payload']['ownership'],
             inbox_digest=c.digest(inbox), **{'current_'+name: state[name]['ref'] for name in r.CURRENT_FIELDS})
    packet = copy.deepcopy(dict(request=q, inbox=inbox))
    packet['authorization'] = permission(owner, packet)
    return packet


def reauthorize(owner, packet):
    packet['request']['inbox_digest'] = c.digest(packet['inbox'])
    packet['authorization'] = permission(owner, packet)
    return packet


def reseal(row, *, new_identity=False):
    return c.record(row['ref']['kind'], r.authorization_id(row['payload']) if new_identity else row['ref']['id'],
                    row['payload'], row['ref']['revision'])


class CompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r.check_source()
        cls.fixtures = v.launcher.completion_fixtures()
        cls.fixtures.CompletionTests.setUpClass()
        cls.case = cls.fixtures.CompletionTests()
        inbox = cls.case.owner()
        for destination in ('execution', 'resource'):
            entry = cls.case.mapping(inbox, destination)
            cls.case.publish(inbox, entry)
            cls.case.receive(inbox, entry)
            cls.case.receive(inbox, entry)
        cls.inbox = inbox
        cls.source = dict(source=copy.deepcopy(inbox._source), config=copy.deepcopy(inbox._publication.config),
                          bridge=copy.deepcopy(inbox._bridge), inputs=m.contract_inputs(), history=inbox.history())
        cls.base = r.Model(cls.source, r.contract_inputs())
        cls.use_fixtures = m.b.launcher.use_fixtures()

    def owner(self):
        return copy.deepcopy(self.base)

    def settle(self, owner, packet=None, fault=None):
        packet = event(owner) if packet is None else packet
        return owner.settle(copy.deepcopy(packet), permission(owner, packet, True), fault)

    def revoke(self, owner, identity='ct128-revoke'):
        packet = self.use_fixtures.use_event(owner, identity, revoke=True)
        return packet, owner.revoke(copy.deepcopy(packet))

    def reject(self, owner, packet, read=None):
        before = owner.snapshot()
        with self.assertRaises(r.ERRORS):
            owner.settle(copy.deepcopy(packet), permission(owner, packet, True) if read is None else read)
        self.assertTrue(p.same_state(owner.snapshot(), before))

    def test_00_actual_chain_one_owner_atomic_settlement_retains_orphan(self):
        owner = self.owner(); before = owner.snapshot(); original = owner.outstanding()
        self.assertIsInstance(owner, u.Model)
        result = self.settle(owner)
        self.assertEqual(original, self.inbox._material['facts']['resource_obligation'])
        self.assertEqual(result['record']['ref']['id'], original['ref']['id'])
        self.assertEqual(result['record']['ref']['revision'], '2')
        self.assertEqual(result['record']['payload']['previous'], original['ref'])
        self.assertEqual(owner.use_status(), result['record'])
        self.assertIsNone(owner.outstanding())
        self.assertEqual(owner.resolve(original['ref']), original['payload'])
        self.assertEqual(owner.resolve(result['receipt']['ref']), result['receipt']['payload'])
        self.assertEqual(result['receipt']['payload']['successor'], result['record']['ref'])
        self.assertEqual(result['receipt']['payload']['watermark'], result['watermark']['ref'])
        self.assertEqual(result['watermark']['payload']['successor'], result['record']['ref'])
        self.assertEqual(result['watermark']['payload']['sequence'], 1)
        self.assertEqual(owner.publication(), result['publication'])
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        after = owner.snapshot()
        for field in ('_current','_lifecycle','_lease','_holder_binding','_use','_claims','_history','_execution_obligation'):
            self.assertEqual(before[field], after[field], field)
        self.assertIs(owner.orphan_obligation()['outstanding'], True)
        self.assertEqual(owner.execution_obligation()['payload']['state'], 'outstanding')
        self.assertTrue(all(value is False for value in result['grants'].values()))
        self.assertEqual(len(owner.history()), 1)
        self.assertIsNone(self.inbox._publication.head('resource'))
        self.assertEqual(self.inbox.knowledge()['routes']['resource']['publication'], 'unknown')

    def test_01_revoke_first_settles_admitted_use_without_renewal(self):
        owner = self.owner(); stale = event(owner)
        _, revoked = self.revoke(owner)
        self.assertEqual(revoked['lease']['payload']['state'], 'revoked')
        self.reject(owner, stale)
        current = owner.resource(); result = self.settle(owner)
        self.assertEqual(owner.resource(), current)
        self.assertEqual(result['record']['payload']['current_settlement']['lease'], revoked['lease']['ref'])
        self.assertIsNone(owner.outstanding())
        self.assertIs(owner.orphan_obligation()['outstanding'], True)

    def test_02_settle_first_revoke_preserves_completed_use_and_requires_fresh_read(self):
        owner = self.owner(); packet = event(owner); stale_read = permission(owner, packet, True)
        first = self.settle(owner, packet); self.revoke(owner)
        self.assertEqual(owner.use_status(), first['record'])
        self.assertIsNone(owner.outstanding()); self.assertIs(owner.orphan_obligation()['outstanding'], True)
        self.reject(owner, packet, stale_read)
        before = owner.snapshot(); result = self.settle(owner, packet)
        self.assertFalse(result['fresh']); self.assertTrue(result['historical'])
        self.assertEqual(result['receipt'], first['receipt']); self.assertEqual(owner.snapshot(), before)

    def test_03_complete_both_order_recovery_and_outcome_order_tamper(self):
        for reverse in (False, True):
            owner = self.owner()
            if reverse:self.revoke(owner)
            self.settle(owner)
            if not reverse:self.revoke(owner)
            history = owner.history()
            restored = r.Model(copy.deepcopy(self.source), r.contract_inputs(), history)
            self.assertTrue(p.same_state(restored.snapshot(), owner.snapshot()))
            self.assertEqual(len(restored.use_history()), 5)
            bad = copy.deepcopy(history); bad[0]['result']['fresh'] = None
            with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source),r.contract_inputs(),bad)
            with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source),r.contract_inputs(),list(reversed(history)))

    def test_04_context_observed_revoke_tail_is_part_of_actual_source(self):
        context = copy.deepcopy(self.fixtures.CompletionTests.context)
        resource = copy.deepcopy(self.fixtures.CompletionTests.fixtures.BoundaryTests.resource_owner)
        revoke = self.use_fixtures.use_event(resource, 'observed-revoke', revoke=True)
        resource.revoke(copy.deepcopy(revoke))
        fence = self.fixtures.CompletionTests.fixtures.boundary_event(context, m.b.FENCE, identity='observe-revoked',
                                                                    tail=[revoke], resource=resource)
        context.install_fence(fence)
        source = copy.deepcopy(self.source)
        source['source']['history'] = context.history()
        material = m.materialize(source['source'])
        source['bridge'] = c.record('completion-publication-binding', m.bridge_id(material['key']),
                                    m.bridge_payload(material, source['config']))
        inbox = m.Model(source['source'],source['config'],source['bridge'],m.contract_inputs())
        entry = self.case.mapping(inbox, 'resource'); self.case.publish(inbox,entry); self.case.receive(inbox,entry)
        source['history'] = inbox.history()
        owner = r.Model(source,r.contract_inputs())
        self.assertEqual(owner.lease(),resource.lease())
        self.assertEqual(owner.lifecycle_current(),resource.lifecycle_current())
        self.assertEqual(len(owner.use_history()),5)
        self.assertTrue(self.settle(owner)['resource_obligation_settled'])
        self.assertIs(owner.orphan_obligation()['outstanding'],True)

    def test_05_exact_and_duplicate_attempt_return_one_final(self):
        owner=self.owner();packet=event(owner);first=self.settle(owner,packet)
        attempts=[row['ref'] for row in self.inbox._publication.records() if row['ref']['kind']=='inbox-attempt'
                  and row['payload']['destination']=='resource']
        for packet in (packet,event(owner,attempts[1],'duplicate')):
            result=self.settle(owner,packet)
            self.assertTrue(result['historical']);self.assertEqual(result['receipt'],first['receipt'])
        self.assertEqual(len(owner.history()),1)

    def test_06_fault_windows_commit_all_or_none_and_response_loss_retry(self):
        owner=self.owner();packet=event(owner);before=owner.snapshot()
        with self.assertRaises(r.SimulatedCrash) as caught:self.settle(owner,packet,'before-commit')
        self.assertFalse(caught.exception.committed);self.assertEqual(owner.snapshot(),before)
        with self.assertRaises(r.SimulatedCrash) as caught:self.settle(owner,packet,'after-commit')
        self.assertTrue(caught.exception.committed);self.assertIsNone(owner.outstanding())
        saved=owner.snapshot();self.assertTrue(self.settle(owner,packet)['historical']);self.assertEqual(owner.snapshot(),saved)
        owner=self.owner();packet=self.use_fixtures.use_event(owner,'native-fault',revoke=True);before=owner.snapshot()
        with self.assertRaises(r.SimulatedCrash):owner.revoke(packet,'before-commit')
        self.assertEqual(owner.snapshot(),before)

    def test_07_all_effect_and_current_holder_fence_bindings(self):
        for field in ('completion','use','work','command','expected_obligation','current_lifecycle','current_lease',
                      'current_binding','generation','fencing_token','ownership'):
            owner=self.owner();packet=event(owner)
            if type(packet['request'][field]) is dict:packet['request'][field]['digest']=c.digest('foreign')
            else:packet['request'][field]='2' if field in ('generation','fencing_token','ownership') else c.digest('foreign')
            self.reject(owner,reauthorize(owner,packet))

    def test_08_execution_route_and_unowned_attempt_cannot_settle_resource(self):
        owner=self.owner();attempt=next(row['ref'] for row in self.inbox._publication.records()
            if row['ref']['kind']=='inbox-attempt' and row['payload']['destination']=='execution')
        self.reject(owner,event(owner,attempt))
        packet=event(owner);packet['request']['attempt']['digest']=c.digest('unowned')
        self.reject(owner,reauthorize(owner,packet))

    def test_09_native_consume_shape_bindings_are_checked_without_generic_consume(self):
        for field,value in [('expected',None),('value','synthetic'),('forward',{'route':'wrong','content_hex':'7b7d'}),
                             ('issuer',p.INBOX),('config',c.digest('other'))]:
            owner=self.owner();packet=event(owner);packet['inbox']['request'][field]=value
            packet['inbox']['payload_digest']=c.digest(packet['inbox']['request'])
            self.reject(owner,reauthorize(owner,packet))

    def test_10_independent_settlement_and_read_predicates_required(self):
        for read,names in ((False,r.PREDICATES),(True,r.READ_PREDICATES)):
            for name in names:
                owner=self.owner();packet=event(owner)
                row=permission(owner,packet,True) if read else packet['authorization']
                row['payload']['predicates'][name]=False;row=reseal(row)
                if not read:packet['authorization']=row
                self.reject(owner,packet,row if read else None)
        for name,value in [('current',False),('allowed',False),('inputs',{}),('issuer','BP04-InboxReliability'),('source',c.digest('wrong'))]:
            owner=self.owner();packet=event(owner);packet['authorization']['payload'][name]=value
            packet['authorization']=reseal(packet['authorization']);self.reject(owner,packet)

    def test_11_authorization_identity_and_known_reference_rebinding(self):
        owner=self.owner();packet=event(owner);payload=packet['authorization']['payload']
        changed=dict(payload,allowed=False)
        self.assertNotEqual(r.authorization_id(payload),r.authorization_id(changed))
        first=self.settle(owner,packet)
        bad=copy.deepcopy(packet);bad['authorization']['ref']['revision']='2';bad['authorization']=reseal(bad['authorization'])
        self.reject(owner,bad)
        read=permission(owner,packet,True);ref=read['ref']
        owner._completion_bindings[c.common.canonical_json([ref['kind'],ref['id'],ref['revision']]).decode()]=c.digest('conflict')
        owner._seal()  # Simulate already-known protected reference, rather than hidden tampering.
        self.reject(owner,packet,read)
        self.assertEqual(owner.use_status(),first['record'])

    def test_12_native_destination_guards_and_technical_fencing_stay_independent(self):
        for role in p.ROLE_MAP:
            owner=self.owner();self.reject(owner,event(owner,guard_edits={role:dict(state='revoked')}))
        owner=self.owner();self.reject(owner,event(owner,guard_edits={'lease':dict(generation=1,token='wrong')}))
        owner=self.owner();packet=event(owner,guard_edits={'lease':dict(generation=2,token='lease-resource-2')})
        self.assertTrue(self.settle(owner,packet)['resource_obligation_settled'])
        owner=self.owner();packet=event(owner)
        lease=next(row for row in packet['inbox']['database']['records'] if row['payload']['role']=='lease')
        payload=dict(lease['payload'],generation=2,token='lease-resource-2')
        packet['inbox']['database']['records'].append(c.record('guard',lease['ref']['id'],payload,'100'))
        self.reject(owner,reauthorize(owner,packet))
        owner=self.owner();packet=event(owner);packet['inbox']['database']['current']=[]
        self.reject(owner,reauthorize(owner,packet))

    def test_13_hidden_typed_state_and_tail_mutation_stop(self):
        for field,value in [('_completion_tail',()),('_completion_bindings',[]),('_completion_final',{}),('_use_obligation',None)]:
            owner=self.owner();setattr(owner,field,value)
            with self.assertRaises(r.ERRORS):owner.snapshot()
        owner=self.owner();self.settle(owner);owner._completion_tail[0]['result']['fresh']=1
        with self.assertRaises(r.ERRORS):owner.history()

    def test_14_public_views_requests_and_results_are_detached(self):
        owner=self.owner();packet=event(owner);before=owner.snapshot()
        packet['request']['expected_obligation']['digest']=c.digest('detached')
        packet['request']['completion']['digest']=c.digest('detached')
        self.assertEqual(owner.snapshot(),before)
        for getter in (owner.resource,owner.use_status,owner.orphan_obligation,owner.use_admission,owner.execution_obligation):
            value=getter();value.clear();self.assertEqual(owner.snapshot(),before)
        packet=event(owner)
        for value in (owner.authorization_payload(packet['request']),owner.read_payload(packet)):
            value['key'].clear();value['inputs'].clear();self.assertEqual(owner.snapshot(),before)
        result=self.settle(owner,packet);saved=owner.snapshot();result['record']['payload'].clear();owner.history().clear()
        self.assertEqual(owner.snapshot(),saved)

    def test_15_admission_slot_native_claims_and_original_records_stay(self):
        owner=self.owner();original=owner.use_admission();claims=owner.snapshot()['_claims'];self.settle(owner)
        self.assertEqual(owner.snapshot()['_claims'],claims)
        old=owner.admit(copy.deepcopy(owner.use_history()[3]));self.assertTrue(old['historical']);self.assertFalse(old['fresh'])
        self.assertEqual(owner.use_admission(),original);self.assertIsNone(owner.outstanding())
        packet=self.use_fixtures.use_event(owner,'new-use');before=owner.snapshot()
        with self.assertRaises(r.ERRORS):owner.admit(packet)
        self.assertEqual(owner.snapshot(),before)

    def test_16_source_and_tail_preflight_limits_reject_receipt_seed_or_overflow(self):
        for history in ([{}]*3,[dict(type='settlement',event={},result={})]*2):
            with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source),r.contract_inputs(),history)
        source=copy.deepcopy(self.source);source['history']=[{}]*19
        with self.assertRaises(r.ERRORS):r.Model(source,r.contract_inputs())
        source=copy.deepcopy(self.source);source['source']={'receipt':'caller-result'}
        with self.assertRaises(r.ERRORS):r.Model(source,r.contract_inputs())
        source=copy.deepcopy(self.source)
        consume=copy.deepcopy(source['history'][0]);consume['request']['operation']='consume';source['history']=[consume]
        with self.assertRaises(r.ERRORS) as caught:r.Model(source,r.contract_inputs())
        self.assertEqual(caught.exception.code,'settlement-source-operation')
        source=copy.deepcopy(self.source);source['config']={'oversized':'x'*65536}
        with self.assertRaises(r.ERRORS):r.Model(source,r.contract_inputs())

    def test_17_execution_settlement_is_independent_and_cannot_discharge_orphan(self):
        owner=self.owner();before=owner.snapshot()
        execution=v.Model(copy.deepcopy(self.source),v.contract_inputs())
        fixture=r.launcher.settlement_fixtures();packet=fixture.event(execution)
        execution.settle(packet,fixture.read(execution,packet))
        self.assertIsNone(execution.outstanding());self.assertEqual(owner.snapshot(),before)
        self.settle(owner)
        self.assertIsNone(owner.outstanding());self.assertIs(owner.orphan_obligation()['outstanding'],True)
        self.assertEqual(owner.execution_obligation()['payload']['state'],'outstanding')
        self.assertIs(self.inbox._material['facts']['orphan_obligation'],True)

    def test_18_missing_actual_completion_or_delivery_cannot_settle(self):
        source=copy.deepcopy(self.source)
        source['history']=[entry for entry in source['history'] if entry['request']['operation']!='receive']
        owner=r.Model(source,r.contract_inputs())
        packet=event(self.owner())
        self.reject(owner,reauthorize(owner,packet))
        source=copy.deepcopy(self.source);source['source']['history']=source['source']['history'][:2]
        with self.assertRaises(r.ERRORS):r.Model(source,r.contract_inputs())

    def test_19_same_identity_full_event_conflict_and_native_collision(self):
        owner=self.owner();packet=event(owner);self.settle(owner,packet)
        bad=copy.deepcopy(packet);bad['inbox']['request']['now']+=1
        bad['inbox']['payload_digest']=c.digest(bad['inbox']['request']);self.reject(owner,reauthorize(owner,bad))
        changed=event(owner,identity='other-effect');changed['request']['current_lease']['digest']=c.digest('changed')
        self.reject(owner,reauthorize(owner,changed))
        native=self.use_fixtures.use_event(owner,packet['request']['idempotency'],revoke=True);before=owner.snapshot()
        with self.assertRaises(r.ERRORS):owner.revoke(native)
        self.assertEqual(owner.snapshot(),before)


    def ready_cleanup(self, reverse=False):
        owner = self.owner()
        if reverse:
            self.revoke(owner)
        self.settle(owner)
        if not reverse:
            self.revoke(owner)
        return owner

    def cleanup_permission(self, owner, packet, read=False):
        payload = owner.cleanup_read_payload(packet) if read else owner.cleanup_authorization_payload(packet['request'])
        return c.record('workspace-cleanup-authorization',
                        c.digest([r.CLEANUP_VERSION, 'read', payload] if read else [r.CLEANUP_VERSION, payload]), payload)

    def cleanup_event(self, owner, identity='ct129-cleanup'):
        state, use = owner.resource(), owner.use_admission()
        bounds = state['binding']['payload']['bounds']
        packet = dict(request=dict(operation='start-workspace-cleanup', idempotency=identity,
            expected=state['lifecycle']['ref'], lease=state['lease']['ref'], binding=state['binding']['ref'],
            generation=state['lease']['payload']['generation'], fencing_token=state['lease']['payload']['fencing_token'],
            allocation=use['payload']['allocation'], use=use['ref'], use_obligation=owner.use_status()['ref'],
            command=use['payload']['merge_command_digest'], ownership=use['payload']['ownership'],
            resource=bounds['resource'], holder=bounds['holder'], scope=bounds['scope']))
        packet['authorization'] = self.cleanup_permission(owner, packet)
        return copy.deepcopy(packet)

    def cleanup(self, owner, packet=None, fault=None):
        packet = self.cleanup_event(owner) if packet is None else packet
        return owner.cleanup(copy.deepcopy(packet), self.cleanup_permission(owner, packet, True), fault)

    def reject_cleanup(self, owner, packet, read=None):
        before = owner.snapshot()
        with self.assertRaises(r.ERRORS):
            owner.cleanup(copy.deepcopy(packet), self.cleanup_permission(owner, packet, True) if read is None else read)
        self.assertTrue(p.same_state(owner.snapshot(), before))

    def test_20_actual_cleanup_unknown_atomic_same_owner_retains_orphan(self):
        owner = self.ready_cleanup(); before = owner.snapshot(); result = self.cleanup(owner)
        self.assertIsInstance(owner, u.Model)
        after = owner.snapshot()
        self.assertEqual(owner.resource()['lifecycle'], result['record'])
        self.assertEqual(owner.resource()['lease'], result['lease'])
        for field in ('_current', '_holder_binding', '_use', '_use_obligation', '_claims', '_history',
                      '_execution_obligation', '_completion_final', '_completion_material'):
            self.assertEqual(before[field], after[field], field)
        self.assertEqual(result['record']['ref']['id'], before['_lifecycle']['ref']['id'])
        self.assertEqual(result['record']['payload']['previous'], before['_lifecycle']['ref'])
        self.assertEqual(result['lease']['ref']['id'], before['_lease']['ref']['id'])
        self.assertEqual(result['lease']['payload']['previous'], before['_lease']['ref'])
        self.assertEqual(result['lease']['payload']['generation'], '3')
        self.assertEqual(result['lease']['payload']['fencing_token'], '3')
        self.assertEqual(result['record']['payload']['generation'], before['_lifecycle']['payload']['generation']+1)
        self.assertEqual(result['record']['payload']['outcome'], 'unknown')
        self.assertEqual(result['attempt']['payload']['outcome'], 'unknown')
        self.assertIs(result['attempt']['payload']['dispatched'], False)
        self.assertEqual(result['record']['payload']['effect_attempt'], result['attempt']['ref'])
        self.assertEqual(result['obligation']['payload']['state'], 'awaiting-reconciliation')
        self.assertEqual(result['obligation']['payload']['current'], result['record']['ref'])
        self.assertEqual(result['obligation']['payload']['attempt'], result['attempt']['ref'])
        self.assertIs(owner.orphan_obligation()['outstanding'], True)
        self.assertIsNone(owner.outstanding())
        self.assertFalse(result['reuse_allowed']); self.assertFalse(result['physical_cleanup'])
        self.assertFalse(result['physical_fenced']); self.assertTrue(all(value is False for value in result['grants'].values()))
        self.assertEqual(owner.publication(), result['publication'])
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        for name in ('record', 'lease', 'attempt', 'obligation', 'publication'):
            self.assertEqual(owner.resolve(result[name]['ref']), result[name]['payload'])
        self.assertEqual(owner.cleanup_status(), result)

    def test_21_cleanup_exact_current_source_holder_command_and_scope(self):
        base = self.ready_cleanup()
        for field in r.CLEANUP_FIELDS-{'operation', 'idempotency'}:
            owner = copy.deepcopy(base); packet = self.cleanup_event(owner)
            value = packet['request'][field]
            packet['request'][field] = dict(value, digest=c.digest('foreign')) if type(value) is dict else 'foreign'
            packet['authorization'] = self.cleanup_permission(owner, packet)
            self.reject_cleanup(owner, packet)

    def test_22_cleanup_authorization_read_predicates_identity_and_rebinding(self):
        base = self.ready_cleanup()
        for read, names in ((False, r.CLEANUP_PREDICATES), (True, r.READ_PREDICATES)):
            for name in names:
                owner = copy.deepcopy(base); packet = self.cleanup_event(owner)
                row = self.cleanup_permission(owner, packet, read)
                row['payload']['predicates'][name] = False
                row = c.record(row['ref']['kind'], row['ref']['id'], row['payload'])
                if not read:packet['authorization'] = row
                self.reject_cleanup(owner, packet, row if read else None)
        for name, value in [('allowed', False), ('current', False), ('source', c.digest('wrong')), ('bounds', {})]:
            owner = copy.deepcopy(base); packet = self.cleanup_event(owner)
            row = packet['authorization']; row['payload'][name] = value
            payload = row['payload']
            packet['authorization'] = c.record(row['ref']['kind'], c.digest([r.CLEANUP_VERSION, payload]), payload)
            self.reject_cleanup(owner, packet)
        owner = copy.deepcopy(base); packet = self.cleanup_event(owner); stale = self.cleanup_permission(owner, packet, True)
        self.cleanup(owner, packet); self.reject_cleanup(owner, packet, stale)
        read = self.cleanup_permission(owner, packet, True); ref = read['ref']
        key = common.canonical_json([ref['kind'], ref['id'], ref['revision']]).decode()
        owner._completion_bindings[key] = c.digest('rebound'); owner._seal()
        self.reject_cleanup(owner, packet, read)

    def test_23_cleanup_retry_conflict_second_attempt_and_cross_operation_identity(self):
        owner = self.ready_cleanup(); packet = self.cleanup_event(owner); first = self.cleanup(owner, packet)
        saved = owner.snapshot(); retry = self.cleanup(owner, packet)
        self.assertTrue(retry['historical']); self.assertFalse(retry['fresh'])
        self.assertEqual(retry['attempt'], first['attempt']); self.assertEqual(owner.snapshot(), saved)
        second = self.cleanup_event(owner, 'another-cleanup'); self.reject_cleanup(owner, second)
        bad = copy.deepcopy(packet); row = bad['authorization']
        bad['authorization'] = c.record(row['ref']['kind'], row['ref']['id'], row['payload'], '2')
        self.reject_cleanup(owner, bad)
        native = self.use_fixtures.use_event(owner, packet['request']['idempotency'], revoke=True)
        with self.assertRaises(r.ERRORS):owner.revoke(native)
        self.assertEqual(owner.snapshot(), saved)
        self.reject(owner, event(owner, identity=packet['request']['idempotency']))
        for identity in (next(iter(owner._claims)), owner._completion_final['identity']):
            other = self.ready_cleanup(); self.reject_cleanup(other, self.cleanup_event(other, identity))
        with self.assertRaises(r.ERRORS):owner.admit(self.use_fixtures.use_event(owner, 'new-after-cleanup'))
        self.assertEqual(owner.snapshot(), saved)

    def test_24_cleanup_fault_windows_and_both_revoke_settlement_orders(self):
        for reverse in (False, True):
            owner = self.ready_cleanup(reverse); packet = self.cleanup_event(owner); before = owner.snapshot()
            with self.assertRaises(r.SimulatedCrash) as caught:self.cleanup(owner, packet, 'before-commit')
            self.assertFalse(caught.exception.committed); self.assertEqual(owner.snapshot(), before)
            self.assertIsNone(owner.cleanup_status())
            with self.assertRaises(r.SimulatedCrash) as caught:self.cleanup(owner, packet, 'after-commit')
            self.assertTrue(caught.exception.committed)
            result = owner.cleanup_status(); self.assertEqual(owner.resource()['lifecycle'], result['record'])
            self.assertEqual(owner.publication(), result['publication'])
            self.assertTrue(self.cleanup(owner, packet)['historical'])
            self.assertEqual(len(owner.history()), 3); self.assertEqual(len(owner.use_history()), 5)

    def test_25_cleanup_full_raw_recovery_order_tamper_and_bounds(self):
        owner = self.ready_cleanup(); self.cleanup(owner); history = owner.history()
        restored = r.Model(copy.deepcopy(self.source), r.contract_inputs(), history)
        self.assertTrue(p.same_state(restored.snapshot(), owner.snapshot()))
        self.assertEqual(restored.cleanup_status(), owner.cleanup_status())
        bad = copy.deepcopy(history); bad[-1]['result']['attempt']['payload']['outcome'] = 'succeeded'
        with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source), r.contract_inputs(), bad)
        bad = [history[-1], *history[:-1]]
        with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source), r.contract_inputs(), bad)
        for bad in (history+[history[-1]], [history[-1]]*2, [dict(type='unknown', event={}, result={})]):
            with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source), r.contract_inputs(), bad)
        bad = copy.deepcopy(history); bad[-1]['event']['cleanup']['request']['idempotency'] = 'x'*65536
        with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source), r.contract_inputs(), bad)

    def test_26_cleanup_typed_integrity_and_detached_public_values(self):
        base = self.ready_cleanup(); self.cleanup(base)
        for field in ('_cleanup_final', '_lifecycle', '_lease', '_use_obligation'):
            owner = copy.deepcopy(base); setattr(owner, field, {})
            with self.assertRaises(r.ERRORS):owner.snapshot()
        owner = copy.deepcopy(base); owner._completion_tail[-1]['result']['reuse_allowed'] = 0
        with self.assertRaises(r.ERRORS):owner.cleanup_status()
        owner = copy.deepcopy(base); before = owner.snapshot()
        packet = self.cleanup_event(owner)
        for value in (owner.cleanup_status(), owner.resource(), owner.orphan_obligation(),
                      owner.cleanup_authorization_payload(packet['request']), owner.cleanup_read_payload(packet)):
            value.clear(); self.assertEqual(owner.snapshot(), before)
        result = self.cleanup(owner, owner.history()[-1]['event']['cleanup'])
        result['record']['payload'].clear(); result['attempt']['payload'].clear()
        self.assertEqual(owner.snapshot(), before)

    def test_27_cleanup_unsettled_positive_and_unqualified_outcome_cannot_close_orphan(self):
        owner = self.owner(); self.revoke(owner)
        self.reject_cleanup(owner, self.cleanup_event(owner))
        owner = self.owner(); self.settle(owner)
        self.reject_cleanup(owner, self.cleanup_event(owner))
        owner = self.ready_cleanup(); packet = self.cleanup_event(owner)
        packet['request']['outcome'] = 'succeeded'; packet['authorization'] = self.cleanup_permission(owner, packet)
        self.reject_cleanup(owner, packet)
        self.assertIsNone(owner.cleanup_status()); self.assertTrue(owner.orphan_obligation()['outstanding'])
