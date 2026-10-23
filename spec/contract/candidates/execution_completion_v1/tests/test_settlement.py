"""Real Context/Inbox to one inherited Execution owner, no positive mocks."""
import copy
import unittest
import validate_settlement as v
c, p, w = v.c, v.p, v.w


def authorization(owner, request):
    return c.record('execution-completion-authorization', v.authorization_id(owner.authorization_payload(request)),
                    owner.authorization_payload(request))


def read(owner, event):
    return c.record('execution-completion-authorization', v.authorization_id(owner.read_payload(event), True),
                    owner.read_payload(event))


def event(owner, attempt=None, identity='ct127-settle', guard_edits=None):
    source = owner._inbox_source
    native = p.Model(copy.deepcopy(source['config']), copy.deepcopy(source['history']))
    if attempt is None:
        attempt = next(row['ref'] for row in native.records() if row['ref']['kind'] == 'inbox-attempt'
                       and row['payload']['destination'] == 'execution')
    original = owner._state['workspace_work']['result']['obligation']['ref']
    fixture = v.m.launcher.publication_fixtures().Builder(source['config'])
    fixture.m = native
    fixture.sequence = 100
    inbox = fixture.envelope('consume', attempt=attempt, idempotency=identity, expected=original,
                  value=c.digest([v.VERSION, owner._completion_material['completion']['ref'], owner.admission()['ref'], original]),
                  guard_edits=guard_edits)
    execution = owner.execution()
    q = dict(operation='settle-workspace-completion', idempotency=identity, attempt=attempt,
             completion=owner._completion_material['completion']['ref'], work=owner.admission()['ref'],
             command=owner._completion_material['completion']['payload']['command'], expected_obligation=original,
             current_workorder=execution['workorder'], current_run=execution['run'], ownership=execution['ownership'],
             inbox_digest=c.digest(inbox))
    return copy.deepcopy(dict(request=q, inbox=inbox, authorization=authorization(owner, q)))


def reauthorize(owner, packet):
    packet['request']['inbox_digest'] = c.digest(packet['inbox'])
    packet['authorization'] = authorization(owner, packet['request'])
    return packet


class SettlementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()
        cls.fixtures = v.launcher.completion_fixtures()
        cls.fixtures.CompletionTests.setUpClass()
        cls.completion_case = cls.fixtures.CompletionTests()
        inbox = cls.completion_case.owner()
        for destination in ('execution', 'resource'):
            entry = cls.completion_case.mapping(inbox, destination)
            cls.completion_case.publish(inbox, entry)
            cls.completion_case.receive(inbox, entry)
            cls.completion_case.receive(inbox, entry)
        cls.inbox = inbox
        cls.source = dict(source=copy.deepcopy(inbox._source), config=copy.deepcopy(inbox._publication.config),
                          bridge=copy.deepcopy(inbox._bridge), inputs=v.m.contract_inputs(), history=inbox.history())
        cls.base = v.Model(cls.source, v.contract_inputs())
        cls.work_fixtures = v.m.b.u.launcher.work_fixtures()
        cls.native_case = cls.fixtures.CompletionTests.fixtures.BoundaryTests.fixtures.UseTests.work_case.active_case

    def owner(self):
        return copy.deepcopy(self.base)

    def settle(self, owner, packet=None, fault=None):
        packet = event(owner) if packet is None else packet
        return owner.settle(copy.deepcopy(packet), read(owner, packet), fault)

    def reject(self, owner, packet, permission=None):
        before, history = owner.snapshot(), owner.history()
        with self.assertRaises(v.ERRORS):
            owner.settle(copy.deepcopy(packet), read(owner, packet) if permission is None else permission)
        self.assertTrue(p.same_state(before, owner.snapshot()))
        self.assertTrue(p.same_state(history, owner.history()))

    def native(self, owner, operation, identity=None, data=None):
        packet = self.work_fixtures.native_event(owner, self.native_case, operation, identity=identity, data=data)
        return packet, owner.apply(packet)

    def test_00_actual_chain_settles_only_real_execution_work_atomically(self):
        owner = self.owner()
        self.assertIsInstance(owner, w.Model)
        self.assertIsInstance(owner, w.e.Machine)
        prior, status = owner.snapshot(), owner.work_status()
        result = self.settle(owner)
        self.assertEqual(status, self.inbox._material['facts']['execution_obligation'])
        self.assertEqual(result['record']['ref']['id'], status['ref']['id'])
        self.assertEqual(result['record']['ref']['revision'], '2')
        self.assertEqual(result['record']['payload']['previous'], status['ref'])
        self.assertEqual(owner.resolve(status['ref'])['state'], 'outstanding')
        self.assertEqual(owner.work_status(), result['record'])
        self.assertIsNone(owner.outstanding())
        self.assertEqual(owner.snapshot()['workspace_work']['obligation_current'], result['record']['ref'])
        self.assertEqual(owner.resolve(result['receipt']['ref']), result['receipt']['payload'])
        self.assertEqual(owner.resolve(result['watermark']['ref']), result['watermark']['payload'])
        self.assertEqual(result['receipt']['payload']['successor'], result['record']['ref'])
        self.assertEqual(result['watermark']['payload']['successor'], result['record']['ref'])
        self.assertEqual(result['receipt']['payload']['watermark'], result['watermark']['ref'])
        self.assertEqual(result['watermark']['payload']['sequence'], 1)
        self.assertEqual(result['publication']['payload']['state'], 'not-sent')
        after = owner.snapshot()
        self.assertEqual(after['runs'], prior['runs'])
        self.assertEqual(after['workorder'], prior['workorder'])
        self.assertEqual(owner.admission(), self.inbox._material['facts']['work'])
        self.assertEqual(self.inbox._material['facts']['resource_obligation']['payload']['state'], 'outstanding')
        self.assertIs(self.inbox._material['facts']['orphan_obligation'], True)
        self.assertTrue(all(not item for item in result['grants'].values()))
        self.assertIsNone(self.inbox._publication.head('execution'))
        self.assertTrue(all(x is None for x in self.inbox._publication._watermarks.values()))
        self.assertEqual(self.inbox.knowledge()['routes']['execution']['publication'], 'unknown')
        self.assertEqual(len(owner.history()), 1)

    def test_fault_windows_and_response_loss(self):
        owner = self.owner(); packet = event(owner); before = owner.snapshot()
        with self.assertRaises(v.SimulatedCrash) as caught:
            self.settle(owner, packet, 'before-commit')
        self.assertFalse(caught.exception.committed)
        self.assertTrue(p.same_state(owner.snapshot(), before))
        self.assertEqual(owner.history(), [])
        with self.assertRaises(v.SimulatedCrash) as caught:
            self.settle(owner, packet, 'after-commit')
        self.assertTrue(caught.exception.committed)
        saved = owner.snapshot()
        result = self.settle(owner, packet)
        self.assertTrue(result['historical']); self.assertFalse(result['fresh'])
        self.assertTrue(p.same_state(owner.snapshot(), saved))

    def test_exact_retry_and_duplicate_attempt_have_one_final(self):
        owner = self.owner(); packet = event(owner); first = self.settle(owner, packet)
        self.assertEqual(self.settle(owner, packet)['receipt'], first['receipt'])
        attempts = [row['ref'] for row in self.inbox._publication.records() if row['ref']['kind'] == 'inbox-attempt'
                    and row['payload']['destination'] == 'execution']
        other = event(owner, attempts[1], 'duplicate-delivery')
        for name in ('current_workorder', 'current_run', 'ownership'):
            other['request'][name] = packet['request'][name]
        reauthorize(owner, other)
        result = self.settle(owner, other)
        self.assertTrue(result['historical'])
        self.assertEqual(result['receipt'], first['receipt'])
        self.assertEqual(len(owner.history()), 1)
        self.assertEqual(sum(row['ref']['kind'] == 'inbox-receipt' for row in owner.snapshot()['history']), 1)

    def test_same_identity_changed_envelope_and_effect_conflict(self):
        owner = self.owner(); packet = event(owner); self.settle(owner, packet)
        bad = copy.deepcopy(packet)
        bad['authorization']['ref']['revision'] = '2'
        row = bad['authorization']; bad['authorization'] = c.record(row['ref']['kind'],row['ref']['id'],row['payload'],'2')
        self.reject(owner, bad)
        bad = event(owner, identity='different-plan')
        bad['request']['current_run']['digest'] = c.digest('different')
        reauthorize(owner, bad)
        self.reject(owner, bad)

    def test_exact_completion_work_command_and_obligation_required(self):
        for name in ('completion', 'work', 'command', 'expected_obligation'):
            with self.subTest(name=name):
                owner = self.owner(); packet = event(owner)
                if type(packet['request'][name]) is dict:
                    packet['request'][name]['digest'] = c.digest('different')
                else: packet['request'][name] = c.digest('different')
                reauthorize(owner, packet); self.reject(owner, packet)

    def test_native_expected_value_forward_issuer_and_request_digest(self):
        for field, value in [('expected', None), ('value', 'synthetic'), ('forward', {'route':'bad','content_hex':'7b7d'}),
                             ('issuer',p.INBOX), ('config',c.digest('other'))]:
            with self.subTest(field=field):
                owner = self.owner(); packet = event(owner)
                packet['inbox']['request'][field] = value
                packet['inbox']['payload_digest'] = c.digest(packet['inbox']['request'])
                reauthorize(owner, packet); self.reject(owner, packet)
        owner = self.owner(); packet = event(owner)
        packet['inbox']['payload_digest'] = c.digest('wrong')
        reauthorize(owner, packet); self.reject(owner, packet)

    def test_resource_or_unowned_attempt_cannot_settle_execution(self):
        owner = self.owner()
        attempt = next(row['ref'] for row in self.inbox._publication.records() if row['ref']['kind']=='inbox-attempt'
                       and row['payload']['destination']=='resource')
        self.reject(owner, event(owner, attempt))
        packet = event(owner); packet['request']['attempt']['digest'] = c.digest('unowned')
        reauthorize(owner,packet); self.reject(owner,packet)

    def test_all_settlement_predicates_and_authorization_bindings(self):
        for name in v.PREDICATES:
            owner = self.owner(); packet = event(owner); packet['authorization']['payload']['predicates'][name] = False
            row=packet['authorization'];packet['authorization']=c.record(row['ref']['kind'],row['ref']['id'],row['payload'])
            self.reject(owner,packet)
        for field,value in [('current',False),('allowed',False),('source',c.digest('wrong')),('command',c.digest('wrong')),
                            ('issuer','BP04-InboxReliability'),('inputs',{})]:
            owner=self.owner();packet=event(owner);packet['authorization']['payload'][field]=value
            row=packet['authorization'];packet['authorization']=c.record(row['ref']['kind'],row['ref']['id'],row['payload'])
            self.reject(owner,packet)

    def test_native_destination_guards_and_fencing_are_independent(self):
        for role in p.ROLE_MAP:
            owner=self.owner();packet=event(owner,guard_edits={role:dict(state='revoked')})
            self.reject(owner,packet)
        owner=self.owner();packet=event(owner,guard_edits={'lease':dict(generation=1,token='different-token')})
        self.reject(owner,packet)
        owner=self.owner();packet=event(owner)
        packet['inbox']['database']['current']=[]
        reauthorize(owner,packet);self.reject(owner,packet)
        owner=self.owner();packet=event(owner)
        lease=next(row for row in packet['inbox']['database']['records'] if row['payload']['role']=='lease')
        payload=dict(lease['payload'],generation=2,token='lease-execution-2')
        packet['inbox']['database']['records'].append(c.record('guard',lease['ref']['id'],payload,'100'))
        reauthorize(owner,packet);self.reject(owner,packet)

    def test_02_current_execution_refs_and_ownership_are_rechecked(self):
        for name in ('current_workorder','current_run','ownership'):
            owner=self.owner();packet=event(owner)
            if name=='ownership':packet['request'][name]='2'
            else:packet['request'][name]['revision']='99'
            reauthorize(owner,packet);self.reject(owner,packet)
        owner=self.owner();packet=event(owner)
        self.native(owner,'run.record-progress',identity='progress-before')
        self.reject(owner,packet)
        result=self.settle(owner)
        self.assertEqual(result['record']['payload']['current_settlement'],owner.execution())

    def test_restriction_first_still_allows_convergence_without_new_work(self):
        owner=self.owner()
        _,restriction=self.native(owner,'run.request-suspend',identity='restrict-before')
        self.assertEqual(restriction['path'],'A')
        phase=owner.snapshot()['runs']['root']['phase']
        self.assertEqual(phase,'suspending')
        result=self.settle(owner)
        self.assertTrue(result['work_obligation_settled'])
        self.assertEqual(owner.snapshot()['runs']['root']['phase'],phase)
        self.assertIsNotNone(owner.admission())

    def test_settlement_only_removes_work_barrier_and_preserves_native_predicates(self):
        before=self.owner()
        self.native(before,'run.request-suspend',identity='suspend-unsettled')
        _,blocked=self.native(before,'run.confirm-suspend',identity='blocked-unsettled')
        self.assertNotEqual(blocked['path'],'A')
        self.assertIn('workspace-work-outstanding',str(blocked))
        owner=self.owner();self.settle(owner)
        self.native(owner,'run.request-suspend',identity='suspend-settled')
        packet=self.work_fixtures.native_event(owner,self.native_case,'run.confirm-suspend',identity='native-still-decides')
        # Exact original oracle with its fencing predicate denied; work completion
        # is insufficient to claim quiescence. Reissue native protected fixtures.
        request=copy.deepcopy(packet['request'])
        packet=self.native_case['execution_fixtures'].oracle(request,overrides={'old_owner_fenced':'not-satisfied'})
        result=owner.apply(packet)
        self.assertNotEqual(result['path'],'A')
        self.assertNotIn('workspace-work-outstanding',str(result))
        stopped=self.owner();self.settle(stopped)
        self.native(stopped,'wo.begin-termination',identity='terminate-settled')
        request=self.work_fixtures.native_event(stopped,self.native_case,'run.close',identity='effects-still-required')['request']
        denied=self.native_case['execution_fixtures'].oracle(request,overrides={'effects':'not-satisfied'})
        result=stopped.apply(denied)
        self.assertNotEqual(result['path'],'A')
        self.assertNotIn('workspace-work-outstanding',str(result))

    def test_fresh_read_required_for_historical_results_after_progress(self):
        owner=self.owner();packet=event(owner);stale=read(owner,packet)
        first=self.settle(owner,packet)
        self.reject(owner,packet,stale)
        self.native(owner,'run.record-progress',identity='progress-after')
        result=self.settle(owner,packet)
        self.assertTrue(result['historical'])
        self.assertEqual(result['record'],first['record'])

    def test_each_read_predicate_and_typed_flags_required(self):
        for field in v.READ_PREDICATES:
            owner=self.owner();packet=event(owner);permission=read(owner,packet)
            permission['payload']['predicates'][field]=False
            row=permission;permission=c.record(row['ref']['kind'],row['ref']['id'],row['payload'])
            self.reject(owner,packet,permission)
        for value in (False,1):
            owner=self.owner();packet=event(owner);permission=read(owner,packet)
            permission['payload']['allowed']=value
            row=permission;permission=c.record(row['ref']['kind'],row['ref']['id'],row['payload'])
            self.reject(owner,packet,permission)

    def test_complete_mixed_history_restore_and_tampered_outcomes(self):
        owner=self.owner()
        self.native(owner,'run.record-progress',identity='mixed-before')
        self.settle(owner)
        self.native(owner,'run.request-suspend',identity='mixed-after')
        history=owner.history()
        restored=v.Model(copy.deepcopy(self.source),v.contract_inputs(),copy.deepcopy(history))
        self.assertTrue(p.same_state(restored.snapshot(),owner.snapshot()))
        self.assertEqual(restored.history(),history)
        for mode in ('duplicate','reorder','outcome'):
            bad=copy.deepcopy(history)
            if mode=='duplicate':bad.append(copy.deepcopy(bad[1]))
            elif mode=='reorder':bad[0],bad[1]=bad[1],bad[0]
            else:bad[1]['result']['work_obligation_settled']=False
            with self.assertRaises(v.ERRORS):v.Model(copy.deepcopy(self.source),v.contract_inputs(),bad)

    def test_admission_cannot_be_reopened_and_native_identity_conflict(self):
        owner=self.owner();packet=event(owner);self.settle(owner,packet)
        old=next(entry['event'] for entry in owner.work_history() if entry['type']=='admission')
        original=owner.admission()
        result=owner.admit(copy.deepcopy(old))
        self.assertTrue(result['historical']);self.assertFalse(result['fresh'])
        self.assertEqual(owner.admission(),original);self.assertIsNone(owner.outstanding())
        bad=event(self.owner(),identity=old['request']['idempotency'])
        self.reject(self.owner(),bad)
        with self.assertRaises(v.ERRORS):
            owner.apply(self.work_fixtures.native_event(owner,self.native_case,'run.record-progress',identity=packet['request']['idempotency']))
        with self.assertRaises(v.ERRORS):
            owner.admit(self.work_fixtures.work_event(owner,identity='second-work-after-settlement'))

    def test_01_detached_results_and_hidden_typed_state_seal(self):
        owner=self.owner();packet=event(owner);before=owner.snapshot()
        execution=owner.execution();execution['run']['revision']='999';execution['workorder']['digest']=c.digest('mutated')
        payload=owner.authorization_payload(packet['request']);payload['key']['workorder']='mutated';payload['inputs']['digest']=c.digest('mutated')
        payload=owner.read_payload(packet);payload['key']['workorder']='mutated';payload['inputs']['digest']=c.digest('mutated')
        self.assertTrue(p.same_state(before,owner.snapshot()))
        result=self.settle(owner);before=owner.snapshot()
        result['record']['payload']['state']='outstanding'
        history=owner.history();history[0]['result']['fresh']=False
        status=owner.work_status();status['payload']['state']='outstanding'
        self.assertTrue(p.same_state(before,owner.snapshot()))
        for field in ('_settlement_inputs','_completion_material','_settlement_history'):
            invalid=self.owner()
            setattr(invalid,field,{} if field=='_settlement_history' else [])
            with self.assertRaises(v.ERRORS):invalid.snapshot()
        invalid=self.owner();invalid._state['workspace_work']['result']['fresh']=1
        with self.assertRaises(v.ERRORS):invalid.snapshot()

    def test_source_preflight_bounds_operations_and_pins(self):
        for mode in ('history-limit','consume','source-shape','inputs'):
            source=copy.deepcopy(self.source);inputs=v.contract_inputs()
            if mode=='history-limit':source['history']*=3
            elif mode=='consume':
                packet=event(self.owner());source['history'].append(packet['inbox'])
            elif mode=='source-shape':source['snapshot']={}
            else:inputs['digest']=c.digest('bad')
            if mode=='consume':
                with self.assertRaisesRegex(v.ERRORS,'settlement-source-operation'):v.Model(source,inputs)
            else:
                with self.assertRaises(v.ERRORS):v.Model(source,inputs)
        with self.assertRaises(v.ERRORS):v.history_bytes([dict(type='native',event={},result={})]*6)
        v.check_source()

    def test_source_missing_real_completion_or_delivery_rejects(self):
        source=copy.deepcopy(self.source)
        source['source']['history']=source['source']['history'][:-1]
        with self.assertRaises(v.ERRORS):v.Model(source,v.contract_inputs())
        source=copy.deepcopy(self.source)
        source['history']=[packet for packet in source['history'] if packet['request']['operation']!='receive']
        owner=v.Model(source,v.contract_inputs())
        packet=event(self.owner())
        self.reject(owner,packet)

    def test_source_state_and_foreign_obligations_remain_byte_identical(self):
        owner=self.owner();source=copy.deepcopy(owner._inbox_source);material=copy.deepcopy(owner._completion_material)
        self.settle(owner)
        self.assertTrue(p.same_state(source,owner._inbox_source))
        self.assertTrue(p.same_state(material,owner._completion_material))
        self.assertEqual(owner._state['workspace_work']['result']['obligation'],material['facts']['execution_obligation'])
        self.assertTrue(material['facts']['orphan_obligation'])
        self.assertEqual(material['facts']['resource_obligation']['payload']['state'],'outstanding')

    def test_authorization_identity_and_known_reference_rebinding(self):
        owner=self.owner();packet=event(owner);first_read=read(owner,packet)
        result=self.settle(owner,packet)
        current_read=read(owner,packet)
        self.assertNotEqual(first_read['ref']['id'],current_read['ref']['id'])
        self.assertNotEqual(first_read['ref']['digest'],current_read['ref']['digest'])
        self.assertEqual(result['receipt'],self.settle(owner,packet)['receipt'])
        bad=c.record(current_read['ref']['kind'],first_read['ref']['id'],current_read['payload'])
        self.reject(owner,packet,bad)
        before=owner.snapshot()
        forged=dict(first_read['ref'],digest=c.digest('rebound'))
        with self.assertRaises(v.ERRORS):
            w.e.Machine._bind_references(forged,copy.deepcopy(before['reference_bindings']))
        self.assertTrue(p.same_state(before,owner.snapshot()))
        duplicate=event(owner,identity='distinct-delivery')
        self.assertNotEqual(duplicate['authorization']['ref']['id'],packet['authorization']['ref']['id'])
        wrong=copy.deepcopy(duplicate)
        wrong['authorization']=c.record('execution-completion-authorization',packet['authorization']['ref']['id'],
                                       duplicate['authorization']['payload'])
        self.reject(owner,wrong)
        self.assertTrue(self.settle(owner,duplicate)['historical'])

    def test_03_four_native_events_plus_settlement_keep_original_state_bound(self):
        owner=self.owner();self.settle(owner)
        for index in range(4):
            _,result=self.native(owner,'run.record-progress',identity='maximum-'+str(index))
            self.assertEqual(result['path'],'A')
        self.assertEqual(len(owner.history()),5)
        self.assertLessEqual(len(v.common.canonical_json(owner.snapshot())),65536)
        restored=v.Model(copy.deepcopy(self.source),v.contract_inputs(),owner.history())
        self.assertTrue(p.same_state(owner.snapshot(),restored.snapshot()))
        before=owner.snapshot()
        packet=self.work_fixtures.native_event(owner,self.native_case,'run.record-progress',identity='over-maximum')
        with self.assertRaises(v.ERRORS):owner.apply(packet)
        self.assertTrue(p.same_state(owner.snapshot(),before))
