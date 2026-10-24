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


    def knowledge_owner(self):
        owner = self.ready_cleanup(); self.cleanup(owner)
        return owner

    def protected_observation(self, owner, outcome='failed', sequence='1', source='runtime-a'):
        attempt = owner.cleanup_status()['attempt']; body = attempt['payload']; bounds = body['bounds']
        origin = c.record('cleanup-runtime-source', source, dict(scope=bounds['scope']))['ref']
        policy = c.record('cleanup-observation-policy', 'fixture-policy', dict(purpose='cleanup-observation'))['ref']
        payload = dict(issuer='protected-resource-runtime', key=owner.key(), attempt=attempt['ref'],
            allocation=body['allocation'], resource=bounds['resource'], scope=bounds['scope'], holder=bounds['holder'],
            ownership=body['ownership'], generation=body['generation'], fencing_token=body['fencing_token'],
            command=body['request'], source=origin, policy=policy, sequence=sequence,
            raw_digest=c.digest(['fixture-protected-bytes', sequence, outcome]), outcome=outcome)
        return c.record('workspace-cleanup-observation',
                        c.digest([r.KNOWLEDGE_VERSION, attempt['ref'], origin, sequence]), payload)

    def knowledge_event(self, owner, identity='ct130-observe', observation=None, outcome=None):
        state = owner.resource()
        q = dict(operation='observe-workspace-cleanup' if outcome is None else 'reconcile-workspace-cleanup',
                 idempotency=identity, expected=state['lifecycle']['ref'], lease=state['lease']['ref'],
                 binding=state['binding']['ref'], generation=state['lease']['payload']['generation'],
                 fencing_token=state['lease']['payload']['fencing_token'], attempt=owner.cleanup_status()['attempt']['ref'])
        if outcome is None:
            q['observation'] = self.protected_observation(owner) if observation is None else copy.deepcopy(observation)
            payload = owner.cleanup_source_payload(q['observation'])
            q['source_authorization'] = c.record('workspace-cleanup-source-authorization',
                                                c.digest([r.KNOWLEDGE_VERSION, 'source', payload]), payload)
        else:
            q.update(observations=[row['ref'] for row in owner.cleanup_knowledge()['observations']], outcome=outcome)
        packet = dict(request=q); packet['authorization'] = self.cleanup_permission(owner, packet)
        return packet

    def knowledge_reauthorize(self, owner, packet):
        q = packet['request']
        if 'observation' in q:
            row = q['observation']; body = row['payload']
            row = c.record(row['ref']['kind'], c.digest([r.KNOWLEDGE_VERSION, body['attempt'], body['source'], body['sequence']]), body)
            q['observation'] = row
            payload = owner.cleanup_source_payload(row)
            q['source_authorization'] = c.record('workspace-cleanup-source-authorization',
                c.digest([r.KNOWLEDGE_VERSION, 'source', payload]), payload)
        packet['authorization'] = self.cleanup_permission(owner, packet)
        return packet

    def knowledge(self, owner, packet=None, fault=None):
        packet = self.knowledge_event(owner) if packet is None else packet
        method = owner.observe_cleanup if packet['request']['operation'] == 'observe-workspace-cleanup' else owner.reconcile_cleanup
        return method(copy.deepcopy(packet), self.cleanup_permission(owner, packet, True), fault)

    def reject_knowledge(self, owner, packet, read=None):
        before = owner.snapshot()
        method = owner.observe_cleanup if packet['request']['operation'] == 'observe-workspace-cleanup' else owner.reconcile_cleanup
        with self.assertRaises(r.ERRORS):
            method(copy.deepcopy(packet), self.cleanup_permission(owner, packet, True) if read is None else read)
        self.assertEqual(owner.snapshot(), before)

    def test_28_actual_protected_observation_and_failed_reconciliation_keep_orphan(self):
        owner = self.knowledge_owner(); before = owner.snapshot(); first = self.knowledge(owner)
        for field in ('_current', '_lifecycle', '_lease', '_holder_binding', '_use', '_use_obligation',
                      '_claims', '_history', '_execution_obligation', '_completion_final'):
            self.assertEqual(owner.snapshot()[field], before[field], field)
        self.assertEqual(owner.cleanup_knowledge()['observations'], [first['observation']])
        before = owner.snapshot(); packet = self.knowledge_event(owner, 'resolve', outcome='failed')
        result = self.knowledge(owner, packet)
        self.assertIsInstance(owner, u.Model)
        for field in ('_current', '_holder_binding', '_use', '_use_obligation', '_claims', '_history',
                      '_execution_obligation', '_completion_final', '_cleanup_final'):
            self.assertEqual(owner.snapshot()[field], before[field], field)
        self.assertEqual(result['record']['ref']['id'], before['_lifecycle']['ref']['id'])
        self.assertEqual(result['record']['payload']['previous'], before['_lifecycle']['ref'])
        self.assertEqual(result['lease']['payload']['generation'], '4')
        self.assertEqual(result['lease']['payload']['fencing_token'], '4')
        self.assertEqual(result['lease']['payload']['state'], 'cleanup')
        self.assertEqual(result['resolution']['payload']['observations'], [first['observation']['ref']])
        self.assertEqual(result['record']['payload']['outcome'], 'failed')
        self.assertEqual(result['obligation']['ref']['revision'], '2')
        self.assertEqual(owner.cleanup_knowledge()['obligation'], result['obligation'])
        self.assertEqual(result['obligation']['payload']['previous'], owner.cleanup_status()['obligation']['ref'])
        self.assertEqual(result['obligation']['payload']['state'], 'awaiting-reconciliation')
        self.assertTrue(owner.orphan_obligation()['outstanding']); self.assertIsNone(owner.outstanding())
        self.assertEqual(owner.cleanup_knowledge()['outcome'], 'failed')
        self.assertFalse(owner.cleanup_knowledge()['cut_unreconciled'])
        self.assertFalse(owner.cleanup_knowledge()['reuse_allowed'])
        self.assertTrue(all(x is False for x in result['grants'].values()))
        self.assertFalse(result['physical_cleanup']); self.assertFalse(result['physical_fenced'])
        for name in ('record', 'lease', 'resolution', 'obligation', 'publication'):
            self.assertEqual(owner.resolve(result[name]['ref']), result[name]['payload'])
        self.assertEqual(owner.resolve(first['observation']['ref']), first['observation']['payload'])
        self.assertEqual(owner.publication(), result['publication'])

    def test_29_late_success_conflicts_and_unknown_never_restore_eligibility(self):
        owner = self.knowledge_owner(); self.knowledge(owner)
        self.knowledge(owner, self.knowledge_event(owner, 'resolve', outcome='failed'))
        current = owner.resource(); known = owner.cleanup_knowledge()['resolution']
        late = self.protected_observation(owner, 'succeeded', '2')
        result = self.knowledge(owner, self.knowledge_event(owner, 'late', observation=late))
        self.assertEqual(result['observation']['payload']['generation'], '3')
        self.assertEqual(owner.resource(), current)
        knowledge = owner.cleanup_knowledge()
        self.assertEqual(knowledge['resolution'], known); self.assertEqual(knowledge['outcome'], 'unknown')
        self.assertTrue(knowledge['cut_unreconciled']); self.assertFalse(knowledge['reuse_allowed'])
        self.assertEqual(current['lifecycle']['payload']['outcome'], 'failed')
        owner = self.knowledge_owner()
        for n, outcome in enumerate(('succeeded', 'failed'), 1):
            self.knowledge(owner, self.knowledge_event(owner, 'observe-'+str(n),
                observation=self.protected_observation(owner, outcome, str(n))))
        self.reject_knowledge(owner, self.knowledge_event(owner, 'bad-failed', outcome='failed'))
        result = self.knowledge(owner, self.knowledge_event(owner, 'unknown-resolution', outcome='unknown'))
        self.assertEqual(result['record']['payload']['outcome'], 'unknown')
        self.assertTrue(owner.orphan_obligation()['outstanding'])

    def test_30_exact_observation_attempt_scope_holder_command_and_current(self):
        base = self.knowledge_owner()
        for field in ('key', 'attempt', 'allocation', 'resource', 'scope', 'holder', 'ownership', 'generation',
                      'fencing_token', 'command', 'issuer'):
            owner = copy.deepcopy(base); packet = self.knowledge_event(owner); value = packet['request']['observation']['payload'][field]
            packet['request']['observation']['payload'][field] = dict(value, digest=c.digest('foreign')) if type(value) is dict else 'foreign'
            self.reject_knowledge(owner, self.knowledge_reauthorize(owner, packet))
        for field in r.KNOWLEDGE_CURRENT:
            owner = copy.deepcopy(base); packet = self.knowledge_event(owner); value = packet['request'][field]
            packet['request'][field] = dict(value, digest=c.digest('foreign')) if type(value) is dict else '99'
            packet['authorization'] = self.cleanup_permission(owner, packet); self.reject_knowledge(owner, packet)
        for field, value in (('sequence', '0'), ('raw_digest', 'bad'), ('outcome', 'timeout')):
            owner = copy.deepcopy(base); packet = self.knowledge_event(owner)
            packet['request']['observation']['payload'][field] = value
            self.reject_knowledge(owner, self.knowledge_reauthorize(owner, packet))

    def test_31_complete_ordered_cut_stale_reads_and_no_succeeded_resolution(self):
        owner = self.knowledge_owner()
        self.reject_knowledge(owner, self.knowledge_event(owner, 'empty', outcome='unknown'))
        stale = self.knowledge_event(owner); stale_read = self.cleanup_permission(owner, stale, True)
        self.knowledge(owner, stale); self.reject_knowledge(owner, stale, stale_read)
        self.knowledge(owner, self.knowledge_event(owner, 'second', observation=self.protected_observation(owner, 'failed', '2')))
        for cut in ([], [owner.cleanup_knowledge()['observations'][0]['ref']],
                    [row['ref'] for row in reversed(owner.cleanup_knowledge()['observations'])]):
            packet = self.knowledge_event(owner, 'bad-cut', outcome='failed'); packet['request']['observations'] = cut
            packet['authorization'] = self.cleanup_permission(owner, packet); self.reject_knowledge(owner, packet)
        self.reject_knowledge(owner, self.knowledge_event(owner, 'unqualified-success', outcome='succeeded'))
        packet = self.knowledge_event(owner, 'current-stale', outcome='failed'); packet['request']['generation'] = '2'
        packet['authorization'] = self.cleanup_permission(owner, packet); self.reject_knowledge(owner, packet)
        self.knowledge(owner, self.knowledge_event(owner, 'resolve', outcome='failed'))
        self.reject_knowledge(owner, self.knowledge_event(owner, 'another-resolution', outcome='unknown'))

    def test_32_source_projection_predicates_bytes_and_identity_are_independent(self):
        base = self.knowledge_owner()
        for name in ('source', 'scope', 'handling', 'policy'):
            owner = copy.deepcopy(base); packet = self.knowledge_event(owner); row = packet['request']['source_authorization']
            row['payload']['predicates'][name] = False
            row = c.record(row['ref']['kind'], c.digest([r.KNOWLEDGE_VERSION, 'source', row['payload']]), row['payload'])
            packet['request']['source_authorization'] = row
            packet['authorization'] = self.cleanup_permission(owner, packet); self.reject_knowledge(owner, packet)
        for name, value in [('authenticated', False), ('current', False), ('allowed', False),
                            ('content', c.digest('other-bytes')), ('bounds', {}), ('issuer', 'protected-resource-runtime')]:
            owner = copy.deepcopy(base); packet = self.knowledge_event(owner); row = packet['request']['source_authorization']
            row['payload'][name] = value
            packet['request']['source_authorization'] = c.record(row['ref']['kind'],
                c.digest([r.KNOWLEDGE_VERSION, 'source', row['payload']]), row['payload'])
            packet['authorization'] = self.cleanup_permission(owner, packet); self.reject_knowledge(owner, packet)
        owner = copy.deepcopy(base); packet = self.knowledge_event(owner); self.knowledge(owner, packet)
        changed = self.protected_observation(owner, 'succeeded')
        self.reject_knowledge(owner, self.knowledge_event(owner, 'same-source-rebound', observation=changed))
        other = self.protected_observation(owner, 'failed', '1', 'runtime-b')
        self.assertTrue(self.knowledge(owner, self.knowledge_event(owner, 'other-source', observation=other))['fresh'])

    def test_33_knowledge_retries_collisions_and_both_atomic_fault_windows(self):
        owner = self.knowledge_owner(); packet = self.knowledge_event(owner); before = owner.snapshot()
        with self.assertRaises(r.SimulatedCrash) as caught:self.knowledge(owner, packet, 'before-commit')
        self.assertFalse(caught.exception.committed); self.assertEqual(owner.snapshot(), before)
        with self.assertRaises(r.SimulatedCrash) as caught:self.knowledge(owner, packet, 'after-commit')
        self.assertTrue(caught.exception.committed)
        saved = owner.snapshot(); self.assertTrue(self.knowledge(owner, packet)['historical']); self.assertEqual(owner.snapshot(), saved)
        duplicate = self.knowledge_event(owner, 'duplicate', observation=packet['request']['observation'])
        self.reject_knowledge(owner, duplicate); self.assertEqual(owner.snapshot(), saved)
        self.assertNotIn('duplicate', owner._cleanup_knowledge_claims)
        next_observation = self.protected_observation(owner, 'failed', '2')
        accepted = self.knowledge(owner, self.knowledge_event(owner, 'duplicate', observation=next_observation))
        self.assertTrue(accepted['fresh']); self.assertIn('duplicate', owner._cleanup_knowledge_claims)
        self.reject_knowledge(owner, self.knowledge_event(owner, 'duplicate',
            observation=self.protected_observation(owner, 'unknown', '3')))
        conflict = copy.deepcopy(packet); conflict['request']['observation']['payload']['raw_digest'] = c.digest('rebound')
        self.reject_knowledge(owner, self.knowledge_reauthorize(owner, conflict))
        for method, native in [(owner.revoke, self.use_fixtures.use_event(owner, 'ct130-observe', revoke=True)),
                               (lambda q: self.cleanup(owner, q), self.cleanup_event(owner, 'ct130-observe'))]:
            with self.assertRaises(r.ERRORS):method(native)
        self.reject(owner, event(owner, identity='ct130-observe'))
        for identity in (owner._cleanup_final['identity'], owner._completion_final['identity'], next(iter(owner._claims))):
            self.reject_knowledge(owner, self.knowledge_event(owner, identity))
        resolution = self.knowledge_event(owner, 'resolve', outcome='failed'); before = owner.snapshot()
        with self.assertRaises(r.SimulatedCrash):self.knowledge(owner, resolution, 'before-commit')
        self.assertEqual(owner.snapshot(), before)
        with self.assertRaises(r.SimulatedCrash):self.knowledge(owner, resolution, 'after-commit')
        self.assertEqual(owner.cleanup_knowledge()['outcome'], 'failed')
        saved = owner.snapshot(); self.assertTrue(self.knowledge(owner, resolution)['historical']); self.assertEqual(owner.snapshot(), saved)

    def test_34_maximal_raw_recovery_tamper_order_and_bounded_history(self):
        owner = self.knowledge_owner(); self.knowledge(owner)
        self.knowledge(owner, self.knowledge_event(owner, 'resolve', outcome='failed'))
        self.knowledge(owner, self.knowledge_event(owner, 'late', observation=self.protected_observation(owner, 'succeeded', '2')))
        history = owner.history(); self.assertEqual(len(history), 6); self.assertEqual(len(owner.use_history()), 5)
        restored = r.Model(copy.deepcopy(self.source), r.contract_inputs(), history)
        self.assertTrue(p.same_state(restored.snapshot(), owner.snapshot()))
        self.assertTrue(restored.cleanup_knowledge()['cut_unreconciled'])
        bad = copy.deepcopy(history); bad[-1]['result']['observation']['payload']['outcome'] = 'unknown'
        with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source), r.contract_inputs(), bad)
        bad = copy.deepcopy(history); bad[3], bad[4] = bad[4], bad[3]
        with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source), r.contract_inputs(), bad)
        for bad in (history+[history[-1]], [history[-1]]*3):
            with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source), r.contract_inputs(), bad)
        self.reject_knowledge(owner, self.knowledge_event(owner, 'third-observation',
            observation=self.protected_observation(owner, 'unknown', '3')))

    def test_35_knowledge_typed_seals_detachment_and_missing_cleanup(self):
        base = self.knowledge_owner(); first = self.knowledge(base)
        self.knowledge(base, self.knowledge_event(base, 'resolve', outcome='unknown'))
        for field, value in (('_cleanup_observations', ()), ('_cleanup_knowledge_claims', []), ('_cleanup_resolution', {}), ('_cleanup_obligation', None)):
            owner = copy.deepcopy(base); setattr(owner, field, value)
            with self.assertRaises(r.ERRORS):owner.cleanup_knowledge()
        owner = copy.deepcopy(base); owner._cleanup_observations[0]['payload']['outcome'] = 'succeeded'
        with self.assertRaises(r.ERRORS):owner.snapshot()
        owner = copy.deepcopy(base); before = owner.snapshot()
        for value in (owner.cleanup_knowledge(), owner.cleanup_source_payload(first['observation']),
                      owner.resolve(first['observation']['ref'])):
            value.clear(); self.assertEqual(owner.snapshot(), before)
        packet = owner.history()[3]['event']['knowledge']; result = self.knowledge(owner, packet)
        result['observation']['payload'].clear(); self.assertEqual(owner.snapshot(), before)
        bare = self.owner(); packet = self.knowledge_event(self.knowledge_owner())
        packet['authorization'] = self.cleanup_permission(bare, packet); self.reject_knowledge(bare, packet)

    def dispatch_permission(self, owner, payload=None):
        payload = owner.cleanup_dispatch_read_payload() if payload is None else payload
        return c.record('workspace-cleanup-authorization',
                        c.digest([r.CLEANUP_VERSION, 'read', payload]), payload)

    def test_36_actual_dispatch_basis_binds_origin_current_and_never_mutates(self):
        owner = self.knowledge_owner(); before = owner.snapshot()
        result = owner.cleanup_dispatch_basis(self.dispatch_permission(owner)); basis = result['basis']
        start = owner.cleanup_status(); attempt = start['attempt']['payload']
        self.assertEqual(basis['start'], start)
        self.assertEqual(basis['command'], owner.history()[2]['event']['cleanup'])
        self.assertEqual(c.digest([r.CLEANUP_VERSION, basis['command']['request']]), attempt['request'])
        self.assertEqual(basis['key'], owner.key())
        self.assertEqual(basis['namespace']['ref'], owner.current())
        self.assertEqual(basis['workspace'], owner.workspace())
        self.assertEqual(basis['resource'], owner.resource())
        self.assertEqual(basis['resource']['binding']['ref'], attempt['binding'])
        self.assertEqual(basis['use']['ref'], attempt['use'])
        self.assertEqual(basis['use_obligation'], owner.use_status())
        self.assertEqual(basis['knowledge']['obligation'], start['obligation'])
        self.assertEqual(basis['source'], owner.source_digest())
        self.assertEqual(basis['inputs'], r.contract_inputs())
        self.assertEqual(result['digest'], c.digest(basis))
        self.assertTrue(result['preparation_only']); self.assertTrue(result['orphan_obligation_retained'])
        for name in ('dispatch_allowed', 'physical_cleanup', 'physical_fenced', 'reuse_allowed'):
            self.assertIs(result[name], False)
        self.assertTrue(all(value is False for value in result['grants'].values()))
        self.assertEqual(owner.cleanup_dispatch_basis(self.dispatch_permission(owner)), result)
        self.assertEqual(owner.snapshot(), before)
        for bare in (self.owner(), self.ready_cleanup()):
            saved = bare.snapshot()
            with self.assertRaises(r.ERRORS):bare.cleanup_dispatch_basis(self.dispatch_permission(bare))
            self.assertEqual(bare.snapshot(), saved)

    def test_37_dispatch_basis_read_guards_purpose_and_exact_bytes(self):
        owner = self.knowledge_owner(); before = owner.snapshot()
        payload = owner.cleanup_dispatch_read_payload()
        for name in r.READ_PREDICATES:
            changed = copy.deepcopy(payload); changed['predicates'][name] = False
            with self.assertRaises(r.ERRORS):owner.cleanup_dispatch_basis(self.dispatch_permission(owner, changed))
        for name, value in (('current', False), ('allowed', False), ('inputs', {}),
                            ('source', c.digest('foreign-source')), ('issuer', r.OWNER),
                            ('resource', {}), ('use', {}), ('knowledge', {}),
                            ('command', c.digest('another-purpose'))):
            changed = copy.deepcopy(payload); changed[name] = value
            with self.assertRaises(r.ERRORS):owner.cleanup_dispatch_basis(self.dispatch_permission(owner, changed))
        other = self.cleanup_permission(owner, self.cleanup_event(owner), True)
        bad = self.dispatch_permission(owner); bad['ref']['digest'] = c.digest('tampered-ref')
        for denied in (None, {}, other, bad):
            with self.assertRaises(r.ERRORS):owner.cleanup_dispatch_basis(denied)
        self.assertEqual(owner.snapshot(), before)

    def test_38_dispatch_basis_separates_attempt_fence_from_current_and_late_cut(self):
        owner = self.knowledge_owner(); read = self.dispatch_permission(owner)
        initial = owner.cleanup_dispatch_basis(read)
        self.knowledge(owner)
        with self.assertRaises(r.ERRORS):owner.cleanup_dispatch_basis(read)
        read = self.dispatch_permission(owner); observed = owner.cleanup_dispatch_basis(read)
        self.assertNotEqual(initial['digest'], observed['digest'])
        self.knowledge(owner, self.knowledge_event(owner, 'ct131-resolve', outcome='failed'))
        with self.assertRaises(r.ERRORS):owner.cleanup_dispatch_basis(read)
        read = self.dispatch_permission(owner); resolved = owner.cleanup_dispatch_basis(read)
        for result in (observed, resolved):
            self.assertEqual(result['basis']['start'], initial['basis']['start'])
            self.assertEqual(result['basis']['command'], initial['basis']['command'])
            self.assertEqual(result['basis']['key'], initial['basis']['key'])
        self.assertEqual(resolved['basis']['start']['attempt']['payload']['generation'], '3')
        self.assertEqual(resolved['basis']['start']['attempt']['payload']['fencing_token'], '3')
        self.assertEqual(resolved['basis']['resource']['lease']['payload']['generation'], '4')
        self.assertEqual(resolved['basis']['resource']['lease']['payload']['fencing_token'], '4')
        self.assertEqual(resolved['basis']['knowledge']['obligation']['ref']['revision'], '2')
        self.assertFalse(resolved['basis']['knowledge']['cut_unreconciled'])
        self.knowledge(owner, self.knowledge_event(owner, 'ct131-late',
            observation=self.protected_observation(owner, 'succeeded', '2')))
        with self.assertRaises(r.ERRORS):owner.cleanup_dispatch_basis(read)
        late = owner.cleanup_dispatch_basis(self.dispatch_permission(owner))
        self.assertEqual(late['basis']['resource'], resolved['basis']['resource'])
        self.assertEqual(late['basis']['start'], initial['basis']['start'])
        self.assertTrue(late['basis']['knowledge']['cut_unreconciled'])
        self.assertEqual(late['basis']['knowledge']['outcome'], 'unknown')
        self.assertFalse(late['dispatch_allowed']); self.assertTrue(owner.orphan_obligation()['outstanding'])

    def test_39_dispatch_basis_detachment_typed_integrity_and_raw_restore(self):
        owner = self.knowledge_owner(); before = owner.snapshot()
        first = owner.cleanup_dispatch_basis(self.dispatch_permission(owner))
        restored = r.Model(copy.deepcopy(self.source), r.contract_inputs(), owner.history())
        self.assertEqual(restored.cleanup_dispatch_basis(self.dispatch_permission(restored)), first)
        for value in (owner.cleanup_dispatch_read_payload(),
                      owner.cleanup_dispatch_basis(self.dispatch_permission(owner))['basis'],
                      owner.cleanup_dispatch_basis(self.dispatch_permission(owner))['grants']):
            value.clear(); self.assertEqual(owner.snapshot(), before)
        for field in ('_cleanup_final', '_current', '_lease'):
            changed = copy.deepcopy(owner); getattr(changed, field).clear()
            with self.assertRaises(r.ERRORS):changed.cleanup_dispatch_basis(self.dispatch_permission(owner))
        self.assertEqual(owner.snapshot(), before)

    def binding_selection(self):
        def ref(kind, name):return c.record(kind, 'ct134-'+name, dict(protected_fixture=True))['ref']
        return dict(**{name: ref(kind, name) for name, kind in r.SELECTION_FIELDS.items()},
                    route={name: ref(kind, name) for name, kind in r.ROUTE_FIELDS.items()})

    def binding_read(self, owner, payload):
        return c.record('workspace-cleanup-authorization', c.digest([r.CLEANUP_VERSION, 'read', payload]), payload)

    def proposal(self, owner, selection=None):
        selection = self.binding_selection() if selection is None else selection
        read = self.binding_read(owner, owner.cleanup_binding_proposal_read_payload(selection))
        return owner.cleanup_binding_proposal(copy.deepcopy(selection), read)

    def binding_event(self, owner, identity='ct134-binding', proposal=None):
        proposal = self.proposal(owner)['proposal'] if proposal is None else copy.deepcopy(proposal)
        q = dict(operation='bind-workspace-cleanup-executor', idempotency=identity, proposal=proposal)
        for role in r.BINDING_SOURCE_PREDICATES:
            body = owner.cleanup_binding_source_payload(proposal, role)
            q[role+'_source'] = c.record('cleanup-binding-'+role+'-authorization',
                                        c.digest([r.BINDING_VERSION, role, body]), body)
        packet = dict(request=q); packet['authorization'] = self.cleanup_permission(owner, packet)
        return packet

    def bind(self, owner, packet=None, fault=None):
        packet = self.binding_event(owner) if packet is None else packet
        return owner.bind_cleanup_executor(copy.deepcopy(packet), self.cleanup_permission(owner, packet, True), fault)

    def bound(self, owner):
        return owner.cleanup_executor_binding(self.binding_read(owner, owner.cleanup_executor_binding_read_payload()))

    def reject_binding(self, owner, packet, read=None):
        before = owner.snapshot()
        with self.assertRaises(r.ERRORS):
            owner.bind_cleanup_executor(copy.deepcopy(packet), self.cleanup_permission(owner, packet, True) if read is None else read)
        self.assertEqual(owner.snapshot(), before)

    def test_40_actual_proposal_binding_transaction_and_protected_consumer(self):
        owner = self.knowledge_owner(); before = owner.snapshot(); selection = self.binding_selection()
        prepared = self.proposal(owner, selection); proposal = prepared['proposal']
        self.assertEqual(owner.snapshot(), before); self.assertEqual(prepared['digest'], c.digest(proposal))
        self.assertTrue(prepared['preparation_only']); self.assertFalse(prepared['admission_allowed'])
        self.assertEqual(proposal['inputs']['blueprint'], r.launcher.REVISION)
        self.assertEqual(proposal['key'], owner.key()); self.assertEqual(proposal['workspace'], owner.workspace())
        self.assertEqual(proposal['command'], owner.history()[2]['event']['cleanup'])
        self.assertEqual(proposal['attempt'], owner.cleanup_status()['attempt']['ref'])
        self.assertEqual(proposal['bounds'], owner.resource()['binding']['payload']['bounds'])
        self.assertEqual(proposal['original']['allocation'], owner.use_admission()['payload']['allocation'])
        self.assertEqual(proposal['original']['ownership'], owner.use_admission()['payload']['ownership'])
        self.assertEqual(proposal['original']['use_obligation'], owner.use_status()['ref'])
        self.assertEqual(proposal['resource']['generation'], '3')
        self.assertEqual(proposal['selection'], selection)
        self.assertEqual(proposal['basis_digest'], owner.cleanup_dispatch_basis(self.dispatch_permission(owner))['digest'])
        self.assertIsNone(self.bound(owner))
        packet = self.binding_event(owner, proposal=proposal); result = self.bind(owner, packet)
        self.assertEqual(result['record']['ref']['kind'], 'workspace-cleanup-executor-binding')
        self.assertEqual(result['record']['payload']['proposal'], proposal)
        self.assertEqual(result['record']['payload']['authorization'], packet['authorization']['ref'])
        for role in r.BINDING_SOURCE_PREDICATES:
            self.assertEqual(result['record']['payload'][role+'_source'], packet['request'][role+'_source']['ref'])
        self.assertEqual(owner.resolve(result['record']['ref']), result['record']['payload'])
        self.assertEqual(result['publication'], owner.publication())
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        self.assertEqual(result['publication']['payload']['source'], result['record']['ref'])
        self.assertEqual(owner.history()[-1]['type'], 'binding')
        for field in ('_current','_lifecycle','_lease','_holder_binding','_use','_use_obligation','_cleanup_obligation','_claims','_history'):
            self.assertEqual(owner.snapshot()[field], before[field], field)
        view = self.bound(owner); self.assertEqual(view['record'], result['record']); self.assertTrue(view['owner_cut_matches'])
        self.assertTrue(owner.orphan_obligation()['outstanding']); self.assertIsNone(owner.outstanding())
        for response in (prepared, result, view):
            self.assertFalse(response['admission_allowed']); self.assertFalse(response['dispatch_allowed'])
            self.assertTrue(all(value is False for value in response['grants'].values()))

    def test_41_owned_proposal_and_closed_required_governed_route(self):
        owner = self.knowledge_owner(); before = owner.snapshot(); original = self.proposal(owner)['proposal']
        for field, value in [('key',{}),('attempt',owner.use_admission()['ref']),('bounds',{}),('action','merge'),
                             ('command',{}),('resource',{}),('knowledge',{}),('source',c.digest('foreign')),
                             ('inputs',{}),('original',{}),('basis_digest',c.digest('invented'))]:
            bad = copy.deepcopy(original); bad[field] = value
            self.reject_binding(owner, self.binding_event(owner, proposal=bad))
        selections = []
        for group, names in [('selection',r.SELECTION_FIELDS),('route',r.ROUTE_FIELDS)]:
            for name in names:
                for value in (None, 'not-applicable', {'kind':'private-endpoint'}):
                    selection = self.binding_selection(); (selection if group=='selection' else selection['route'])[name]=value
                    selections.append(selection)
                selection = self.binding_selection(); (selection if group=='selection' else selection['route']).pop(name)
                selections.append(selection)
        selection = self.binding_selection(); selection['extra'] = True; selections.append(selection)
        for selection in selections:
            with self.assertRaises(r.ERRORS):self.proposal(owner, selection)
        for bare in (self.owner(), self.ready_cleanup()):
            with self.assertRaises(r.ERRORS):self.proposal(bare)
        self.assertEqual(owner.snapshot(), before)

    def test_42_independent_binding_identity_route_command_and_read_guards(self):
        owner = self.knowledge_owner()
        for role, predicates in r.BINDING_SOURCE_PREDICATES.items():
            for field in [*predicates, 'current', 'allowed', 'issuer', 'proposal', 'key', 'inputs', 'source']:
                packet = self.binding_event(owner); row = packet['request'][role+'_source']; body=copy.deepcopy(row['payload'])
                if field in predicates:body['predicates'][field]=False
                else:body[field]=False if field in ('current','allowed') else {} if field in ('key','inputs') else 'untrusted'
                packet['request'][role+'_source'] = c.record(row['ref']['kind'],row['ref']['id'],body)
                packet['authorization'] = self.cleanup_permission(owner, packet)
                self.reject_binding(owner, packet)
        packet = self.binding_event(owner)
        for read in (False, True):
            payload = owner.cleanup_read_payload(packet) if read else owner.cleanup_authorization_payload(packet['request'])
            for predicate in payload['predicates']:
                for denied in (False, 1):
                    changed=copy.deepcopy(payload); changed['predicates'][predicate]=denied
                    row=c.record('workspace-cleanup-authorization',c.digest([r.CLEANUP_VERSION,'read',changed] if read else [r.CLEANUP_VERSION,changed]),changed)
                    bad=copy.deepcopy(packet)
                    if not read:bad['authorization']=row
                    self.reject_binding(owner,bad,row if read else None)

    def test_43_one_binding_claim_exact_replay_and_cross_operation_collisions(self):
        owner = self.knowledge_owner()
        for identity in [owner._completion_final['identity'],owner._cleanup_final['identity'],*owner._claims]:
            self.reject_binding(owner, self.binding_event(owner, identity=identity))
        observation = self.knowledge_event(owner); self.knowledge(owner, observation)
        self.reject_binding(owner, self.binding_event(owner, identity=observation['request']['idempotency']))
        packet = self.binding_event(owner); stale_read=self.cleanup_permission(owner,packet,True)
        first=self.bind(owner,packet); saved=owner.snapshot()
        self.reject_binding(owner,packet,stale_read)
        replay=self.bind(owner,packet); self.assertTrue(replay['historical']); self.assertFalse(replay['fresh'])
        self.assertEqual(replay['record'],first['record']); self.assertEqual(owner.snapshot(),saved)
        self.reject_binding(owner,self.binding_event(owner,identity='another-id'))
        changed=copy.deepcopy(packet); changed['request']['proposal']['selection']['endpoint']=self.binding_selection()['actor']
        changed['authorization']=self.cleanup_permission(owner,changed); self.reject_binding(owner,changed)
        duplicate=self.knowledge_event(owner,identity=packet['request']['idempotency'])
        self.reject_knowledge(owner,duplicate)
        self.reject_cleanup(owner,self.cleanup_event(owner,identity=packet['request']['idempotency']))
        native=self.use_fixtures.use_event(owner,packet['request']['idempotency'],revoke=True)
        with self.assertRaises(r.ERRORS):owner.revoke(native)
        self.assertEqual(owner.snapshot(),saved)

    def test_44_current_drift_late_knowledge_and_fresh_read_do_not_reissue(self):
        owner=self.knowledge_owner(); packet=self.binding_event(owner)
        selection=self.binding_selection(); read=self.binding_read(owner,owner.cleanup_binding_proposal_read_payload(selection))
        self.knowledge(owner)
        self.reject_binding(owner,packet)
        with self.assertRaises(r.ERRORS):owner.cleanup_binding_proposal(selection,read)
        packet=self.binding_event(owner); first=self.bind(owner,packet)
        read=self.binding_read(owner,owner.cleanup_executor_binding_read_payload())
        self.knowledge(owner,self.knowledge_event(owner,'ct134-reconcile',outcome='failed'))
        with self.assertRaises(r.ERRORS):owner.cleanup_executor_binding(read)
        view=self.bound(owner); self.assertFalse(view['owner_cut_matches']); self.assertEqual(view['record'],first['record'])
        self.assertEqual(view['record']['payload']['proposal']['resource']['generation'],'3')
        self.assertEqual(owner.resource()['lease']['payload']['generation'],'4')
        oldview=copy.deepcopy(view)
        self.knowledge(owner,self.knowledge_event(owner,'ct134-late',observation=self.protected_observation(owner,'succeeded','2')))
        view=self.bound(owner); self.assertEqual(view,oldview); self.assertTrue(owner.cleanup_knowledge()['cut_unreconciled'])
        replay=self.bind(owner,packet); self.assertEqual(replay['record'],first['record']); self.assertTrue(replay['historical'])
        self.assertTrue(owner.orphan_obligation()['outstanding']); self.assertFalse(view['admission_allowed'])

    def test_45_binding_atomic_faults_and_complete_seven_event_raw_restoration(self):
        for fault in ('before-commit','after-commit'):
            owner=self.knowledge_owner(); packet=self.binding_event(owner); before=owner.snapshot()
            with self.assertRaises(r.SimulatedCrash) as caught:self.bind(owner,packet,fault)
            self.assertEqual(caught.exception.committed,fault=='after-commit')
            if fault=='before-commit':self.assertEqual(owner.snapshot(),before); self.assertIsNone(self.bound(owner))
            else:self.assertIsNotNone(self.bound(owner)); self.assertEqual(owner.history()[-1]['type'],'binding')
            result=self.bind(owner,packet); self.assertEqual(result['historical'],fault=='after-commit')
        self.knowledge(owner)
        self.knowledge(owner,self.knowledge_event(owner,'ct134-max-reconcile',outcome='unknown'))
        self.knowledge(owner,self.knowledge_event(owner,'ct134-max-late',observation=self.protected_observation(owner,'failed','2')))
        history=owner.history(); self.assertEqual(len(history),7)
        restored=r.Model(copy.deepcopy(self.source),r.contract_inputs(),copy.deepcopy(history))
        self.assertEqual(restored.snapshot(),owner.snapshot()); self.assertEqual(self.bound(restored),self.bound(owner))
        self.assertEqual(len(restored.use_history()),5)
        changed=copy.deepcopy(history); changed[3]['result']['record']['payload']['proposal']['action']='merge'
        for bad in (changed,history[:3]+list(reversed(history[3:])),history+[history[-1]]):
            with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source),r.contract_inputs(),bad)

    def test_46_binding_read_predicates_detachment_and_hidden_typed_seals(self):
        owner=self.knowledge_owner(); self.bind(owner); before=owner.snapshot()
        payload=owner.cleanup_executor_binding_read_payload()
        for predicate in payload['predicates']:
            changed=copy.deepcopy(payload); changed['predicates'][predicate]=False
            with self.assertRaises(r.ERRORS):owner.cleanup_executor_binding(self.binding_read(owner,changed))
        for field in ('command','resource','knowledge','executor_binding','inputs'):
            changed=copy.deepcopy(payload); changed[field]={}
            with self.assertRaises(r.ERRORS):owner.cleanup_executor_binding(self.binding_read(owner,changed))
        for value in (self.bound(owner)['record'],self.bound(owner)['grants'],self.proposal(owner)['proposal'],owner.history()):
            value.clear(); self.assertEqual(owner.snapshot(),before)
        for value in ({},[],False,1):
            changed=copy.deepcopy(owner); changed._cleanup_binding_final=value
            with self.assertRaises(r.ERRORS):self.bound(changed)
        read=self.binding_read(owner,owner.cleanup_executor_binding_read_payload()); read['ref']['digest']=c.digest('wrong')
        with self.assertRaises(r.ERRORS):owner.cleanup_executor_binding(read)
        self.assertEqual(owner.snapshot(),before)

    def test_47_failed_identity_reuse_and_immutable_source_replay_binding(self):
        owner=self.knowledge_owner(); packet=self.binding_event(owner)
        bad=copy.deepcopy(packet); bad['request']['route_source']['payload']['current']=False
        row=bad['request']['route_source']; bad['request']['route_source']=c.record(row['ref']['kind'],row['ref']['id'],row['payload'])
        bad['authorization']=self.cleanup_permission(owner,bad); self.reject_binding(owner,bad)
        first=self.bind(owner,packet); saved=owner.snapshot()
        changed=copy.deepcopy(packet); row=changed['request']['identity_source']; body=copy.deepcopy(row['payload']); body['current']=False
        changed['request']['identity_source']=c.record(row['ref']['kind'],row['ref']['id'],body)
        changed['authorization']=self.cleanup_permission(owner,changed); self.reject_binding(owner,changed)
        replay=self.bind(owner,packet)
        self.assertEqual(replay['record'],first['record']); self.assertTrue(replay['historical'])
        self.assertEqual(owner.snapshot(),saved)

    def admission_event(self, owner, identity='ct135-admission'):
        binding = self.bound(owner)['record']
        proposal = copy.deepcopy(binding['payload']['proposal'])
        q = dict(operation='admit-workspace-cleanup', idempotency=identity, binding=binding['ref'], proposal=proposal)
        for role in r.ADMISSION_PREDICATES:
            body = owner.cleanup_admission_authority_payload(proposal, role)
            name = 'effect_authorization' if role == 'effect' else role+'_source'
            q[name] = c.record('cleanup-admission-'+role+'-authorization',
                              c.digest([r.ADMISSION_VERSION, role, body]), body)
        packet = dict(request=q); packet['authorization'] = self.cleanup_permission(owner, packet)
        return packet

    def cleanup_admit(self, owner, packet=None, fault=None):
        packet = self.admission_event(owner) if packet is None else packet
        return owner.admit_cleanup(copy.deepcopy(packet), self.cleanup_permission(owner, packet, True), fault)

    def admitted(self, owner):
        return owner.cleanup_execution_admission(self.binding_read(owner, owner.cleanup_execution_admission_read_payload()))

    def reject_admission(self, owner, packet, read=None):
        before = owner.snapshot()
        with self.assertRaises(r.ERRORS):
            owner.admit_cleanup(copy.deepcopy(packet), self.cleanup_permission(owner, packet, True) if read is None else read)
        self.assertEqual(owner.snapshot(), before)

    def test_48_real_binding_final_authorization_separate_admission_and_read(self):
        owner=self.knowledge_owner(); binding=self.bind(owner); before=owner.snapshot()
        self.assertIsNone(self.admitted(owner)); self.assertEqual(owner.snapshot(),before)
        packet=self.admission_event(owner); read=self.binding_read(owner,owner.cleanup_executor_binding_read_payload())
        result=self.cleanup_admit(owner,packet); row=result['record']
        self.assertEqual(row['ref']['kind'],'workspace-cleanup-execution-admission')
        self.assertEqual(row['payload']['binding'],binding['record']['ref'])
        self.assertEqual(row['payload']['proposal'],binding['record']['payload']['proposal'])
        self.assertEqual(row['payload']['effect_authorization'],packet['request']['effect_authorization']['ref'])
        self.assertNotEqual(row['payload']['effect_authorization'],binding['record']['payload']['authorization'])
        self.assertEqual(owner.resolve(row['ref']),row['payload']); self.assertTrue(result['cleanup_admitted'])
        self.assertEqual(owner.publication(),result['publication']); self.assertEqual(result['publication']['payload']['source'],row['ref'])
        self.assertEqual(result['publication']['payload']['state'],'not-sent'); self.assertEqual(owner.history()[-1]['type'],'admission')
        self.assertEqual(len(owner.history()),5)
        for name in ('_current','_lifecycle','_lease','_holder_binding','_use','_use_obligation','_cleanup_obligation',
                     '_claims','_history','_cleanup_binding_final','_execution_obligation'):
            self.assertEqual(owner.snapshot()[name],before[name],name)
        self.assertTrue(owner.orphan_obligation()['outstanding']); self.assertEqual(owner.resource()['lease']['payload']['state'],'cleanup')
        with self.assertRaises(r.ERRORS):owner.cleanup_executor_binding(read)
        current=self.admitted(owner); self.assertEqual(current['record'],row); self.assertTrue(current['owner_cut_matches'])
        for response in (result,current):
            self.assertFalse(response['dispatch_allowed']); self.assertFalse(response['reuse_allowed'])
            self.assertFalse(response['physical_cleanup']); self.assertTrue(all(value is False for value in response['grants'].values()))

    def test_49_exact_issued_binding_owned_proposal_and_final_decision_purpose(self):
        owner=self.knowledge_owner(); self.bind(owner); original=self.admission_event(owner)
        changes=[('binding',owner.resource()['binding']['ref'])]
        for field in original['request']['proposal']:
            if field!='selection':changes.append(('proposal.'+field,{}))
        for key,value in changes:
            packet=copy.deepcopy(original)
            if key.startswith('proposal.'):packet['request']['proposal'][key.split('.',1)[1]]=value
            else:packet['request'][key]=value
            packet['authorization']=self.cleanup_permission(owner,packet); self.reject_admission(owner,packet)
        for source in (owner.history()[3]['event']['binding']['authorization'],original['authorization']):
            packet=copy.deepcopy(original); packet['request']['effect_authorization']=source
            packet['authorization']=self.cleanup_permission(owner,packet); self.reject_admission(owner,packet)
        packet=copy.deepcopy(original); packet['request'].pop('effect_authorization')
        packet['authorization']=self.cleanup_permission(owner,packet); self.reject_admission(owner,packet)
        unbound=self.knowledge_owner(); packet=copy.deepcopy(original)
        packet['authorization']=self.cleanup_permission(unbound,packet); self.reject_admission(unbound,packet)
        self.assertIsNone(self.admitted(owner)); self.assertEqual(len(owner.history()),4)

    def test_50_independent_final_identity_route_command_and_current_read_denials(self):
        owner=self.knowledge_owner(); self.bind(owner); original=self.admission_event(owner)
        for role,predicates in r.ADMISSION_PREDICATES.items():
            name='effect_authorization' if role=='effect' else role+'_source'
            for field in [*predicates,'current','allowed','issuer','binding','proposal','source','inputs']:
                packet=copy.deepcopy(original); row=packet['request'][name]; body=copy.deepcopy(row['payload'])
                if field in predicates:body['predicates'][field]=False
                else:body[field]=1 if field in ('current','allowed') else {}
                packet['request'][name]=c.record(row['ref']['kind'],c.digest([r.ADMISSION_VERSION,role,body]),body)
                packet['authorization']=self.cleanup_permission(owner,packet); self.reject_admission(owner,packet)
        for read in (False,True):
            payload=owner.cleanup_read_payload(original) if read else owner.cleanup_authorization_payload(original['request'])
            for predicate in payload['predicates']:
                body=copy.deepcopy(payload); body['predicates'][predicate]=False
                guard=c.record('workspace-cleanup-authorization',c.digest([r.CLEANUP_VERSION,'read',body] if read else [r.CLEANUP_VERSION,body]),body)
                packet=copy.deepcopy(original)
                if not read:packet['authorization']=guard
                self.reject_admission(owner,packet,guard if read else None)
        self.assertIsNone(self.admitted(owner))

    def test_51_one_attempt_claim_replay_conflict_and_cross_operation_identity(self):
        owner=self.knowledge_owner(); self.bind(owner); original=self.admission_event(owner)
        for identity in [owner._completion_final['identity'],owner._cleanup_final['identity'],owner._cleanup_binding_final['identity'],*owner._claims]:
            packet=copy.deepcopy(original); packet['request']['idempotency']=identity
            packet['authorization']=self.cleanup_permission(owner,packet); self.reject_admission(owner,packet)
        stale=self.cleanup_permission(owner,original,True); first=self.cleanup_admit(owner,original); saved=owner.snapshot()
        self.reject_admission(owner,original,stale)
        replay=self.cleanup_admit(owner,original); self.assertTrue(replay['historical']); self.assertFalse(replay['fresh'])
        self.assertEqual(replay['record'],first['record']); self.assertEqual(owner.snapshot(),saved)
        for field,value in [('idempotency','different-admission'),('proposal',{})]:
            packet=copy.deepcopy(original); packet['request'][field]=value
            packet['authorization']=self.cleanup_permission(owner,packet); self.reject_admission(owner,packet)
        identity=original['request']['idempotency']
        self.reject_binding(owner,self.binding_event(owner,identity=identity))
        self.reject_cleanup(owner,self.cleanup_event(owner,identity=identity))
        self.reject_knowledge(owner,self.knowledge_event(owner,identity=identity))
        with self.assertRaises(r.ERRORS):owner.revoke(self.use_fixtures.use_event(owner,identity,revoke=True))
        self.reject(owner,event(owner,identity=identity)); self.assertEqual(owner.snapshot(),saved)

    def test_52_late_cut_blocks_fresh_admission_and_never_renews_historical_permission(self):
        owner=self.knowledge_owner(); binding=self.bind(owner); packet=self.admission_event(owner)
        self.knowledge(owner); packet['authorization']=self.cleanup_permission(owner,packet)
        self.reject_admission(owner,packet); self.assertIsNone(self.admitted(owner))
        self.assertEqual(self.bound(owner)['record'],binding['record']); self.assertFalse(self.bound(owner)['owner_cut_matches'])
        owner=self.knowledge_owner(); self.bind(owner); packet=self.admission_event(owner)
        first=self.cleanup_admit(owner,packet); read=self.binding_read(owner,owner.cleanup_execution_admission_read_payload())
        self.knowledge(owner); self.knowledge(owner,self.knowledge_event(owner,'ct135-reconcile',outcome='failed'))
        with self.assertRaises(r.ERRORS):owner.cleanup_execution_admission(read)
        current=self.admitted(owner); self.assertFalse(current['owner_cut_matches']); self.assertEqual(current['record'],first['record'])
        replay=self.cleanup_admit(owner,packet); self.assertTrue(replay['historical']); self.assertFalse(replay['fresh'])
        self.assertFalse(replay['dispatch_allowed']); self.assertTrue(owner.orphan_obligation()['outstanding'])
        self.reject_admission(owner,self.admission_event(owner,'ct135-renew'))
        self.assertEqual(owner.resource()['lease']['payload']['generation'],'4')

    def test_53_atomic_faults_detachment_seals_and_full_eight_event_restoration(self):
        for fault in ('before-commit','after-commit'):
            owner=self.knowledge_owner(); self.bind(owner); packet=self.admission_event(owner); before=owner.snapshot()
            with self.assertRaises(r.SimulatedCrash) as caught:self.cleanup_admit(owner,packet,fault)
            self.assertEqual(caught.exception.committed,fault=='after-commit')
            if fault=='before-commit':self.assertEqual(owner.snapshot(),before); self.assertIsNone(self.admitted(owner))
            else:self.assertIsNotNone(self.admitted(owner))
            result=self.cleanup_admit(owner,packet); self.assertEqual(result['historical'],fault=='after-commit')
        saved=owner.snapshot()
        for value in (result['record'],result['publication'],self.admitted(owner)['record'],owner.history()):
            value.clear(); self.assertEqual(owner.snapshot(),saved)
        for value in ({},[],False,1):
            corrupt=copy.deepcopy(owner); corrupt._cleanup_admission_final=value
            with self.assertRaises(r.ERRORS):self.admitted(corrupt)
        self.knowledge(owner); self.knowledge(owner,self.knowledge_event(owner,'ct135-max-reconcile',outcome='unknown'))
        self.knowledge(owner,self.knowledge_event(owner,'ct135-max-late',observation=self.protected_observation(owner,'failed','2')))
        history=owner.history(); self.assertEqual(len(history),8)
        restored=r.Model(copy.deepcopy(self.source),r.contract_inputs(),copy.deepcopy(history))
        self.assertEqual(restored.snapshot(),owner.snapshot()); self.assertEqual(self.admitted(restored),self.admitted(owner))
        self.assertEqual(len(restored.use_history()),5)
        changed=copy.deepcopy(history); changed[4]['result']['record']['payload']['proposal']['action']='merge'
        for bad in (changed,history[:3]+[history[4],history[3]]+history[5:],history+[history[-1]]):
            with self.assertRaises(r.ERRORS):r.Model(copy.deepcopy(self.source),r.contract_inputs(),bad)
