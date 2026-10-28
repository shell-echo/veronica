"""Expected CT08 outcomes with actual current privacy/lifecycle owner calls."""
import copy
import unittest
from unittest.mock import patch

import validate_governance as g
from fixtures import Builder

OPERATIONS=('conversation.read','conversation.append','conversation.branch','conversation.share',
            'conversation.revoke','memory.store','memory.retrieve','memory.merge','memory.reuse','memory.export')


class GovernanceTests(unittest.TestCase):
    fixtures={}

    def ready(self,op='conversation.read',**kwargs):
        key=(op,tuple(sorted(kwargs.items())))
        if key not in self.fixtures:
            b=Builder(op,**kwargs);b.ready();self.fixtures[key]=b
        b=self.fixtures[key];owner=b.m._owner
        schemas=[b.m._bp.schemas,owner.schemas,owner._privacy.schemas,owner._data.schemas,
                 owner._auth.schemas,owner._auth._commercial.schemas]
        return copy.deepcopy(b,{id(s):s for s in schemas})

    def positive(self,b):
        result=b.attempt()
        expected='read' if b.native.request['operation'] in g.READS else 'applied'
        self.assertEqual(result['disposition'],expected,result)
        self.assertEqual(result['fixture_source_consumable'],expected=='read')
        self.assertEqual(result['fixture_bp01_applied'],expected=='applied')
        for key in g.l.NO_GRANTS:self.assertFalse(result[key],key)
        self.assertFalse(result['historical_replay']);self.assertIsNotNone(result['source'])
        return result

    def failed(self,b,event=None):
        if event is None:b.observe();event=b.event()
        before=(b.m._bp.snapshot(),b.m._owner.snapshot(),b.m._owner.history())
        result=b.m.apply(event)
        self.assertEqual(result['disposition'],'unresolved',result)
        self.assertIsNone(result['source']);self.assertEqual(result['records'],[])
        self.assertFalse(result['fixture_source_consumable']);self.assertFalse(result['fixture_bp01_applied'])
        self.assertEqual((b.m._bp.snapshot(),b.m._owner.snapshot(),b.m._owner.history()),before)
        return result

    def reject(self,b,event):
        before=(b.m.snapshot(),b.m.history())
        with self.assertRaises((g.Rejection,g.v.Rejection)):b.m.apply(event)
        self.assertEqual((b.m.snapshot(),b.m.history()),before)

    def test_ten_actions_actual_owner_chain(self):
        original=g.l.Model.apply
        for op in OPERATIONS:
            with self.subTest(op=op):
                b=self.ready(op);calls=[]
                def record(model,envelope):
                    calls.append(copy.deepcopy(envelope['request']))
                    return original(model,envelope)
                with patch.object(g.l.Model,'apply',record):result=self.positive(b)
                consumed=[q for q in calls if q['idempotency'].startswith(g.PREFIX)]
                self.assertEqual([q['operation'] for q in consumed],['privacy','consume-lifecycle','consume-lifecycle'])
                self.assertEqual(consumed[0]['privacy_request']['operation'],'consume-privacy')
                self.assertEqual([q['outcome'] for q in consumed[1:]],['retention-not-required','released'])
                if op not in g.READS:
                    self.assertTrue(result['records'])
                    self.assertIn(result['source'],[r['ref'] for r in result['records']])

    def test_known_retention_and_hold_do_not_replace_permissions(self):
        for retention,hold in (('required','released'),('not-required','held'),('required','held')):
            for op in ('conversation.read','memory.store'):
                with self.subTest(retention=retention,hold=hold,op=op):self.positive(self.ready(op,retention=retention,hold=hold))

    def test_history_replay_is_not_fresh_access(self):
        b=self.ready();b.observe();event=b.event();first=b.m.apply(event)
        self.assertEqual(first['disposition'],'read')
        before=(b.m.snapshot(),b.m.history())
        replay=b.m.apply(event)
        self.assertTrue(replay['historical_replay']);self.assertIsNone(replay['source']);self.assertEqual(replay['records'],[])
        self.assertFalse(replay['fixture_source_consumable']);self.assertFalse(replay['fixture_bp01_applied'])
        self.assertEqual((b.m.snapshot(),b.m.history()),before)
        self.assertTrue(b.m.check_read(event)['fixture_source_consumable'])
        self.assertEqual((b.m.snapshot(),b.m.history()),before)

    def test_output_is_detached(self):
        b=self.ready('memory.store');result=self.positive(b);before=b.m.snapshot()
        result['source']['id']='tampered';result['records'].clear()
        history=b.m.history();history[0].clear()
        snapshot=b.m.snapshot();snapshot['bp01']['records'].clear()
        self.assertEqual(before,b.m.snapshot())

    def test_recovery_replays_actual_consumption(self):
        for op in ('conversation.append','memory.reuse'):
            b=self.ready(op);self.positive(b);before=(b.m.snapshot(),b.m.history())
            recovered=b.recover()
            self.assertEqual((recovered.snapshot(),recovered.history()),before)

    def test_observation_reference_must_be_current(self):
        b=self.ready();b.observe();old=b.event();b.observe();self.reject(b,old)

    def test_reference_and_event_shapes_reject_atomically(self):
        b=self.ready();b.observe();event=b.event()
        mutations=[lambda e:e.update(unexpected=True),lambda e:e.update(privacy={}),
                   lambda e:e.update(sources=[]),lambda e:e['sources'][0].update(unexpected=True),
                   lambda e:e['sources'][0]['subject'].update(kind='source'),
                   lambda e:e.update(observation=[]),lambda e:e.update(kind='unknown')]
        for mutate in mutations:
            bad=copy.deepcopy(event);mutate(bad);self.reject(b,bad)

    def test_missing_or_substituted_source_cannot_consume(self):
        for field in ('native','subject'):
            b=self.ready();b.observe();bad=b.event();bad['sources'][0][field]['id']='not-the-source'
            self.failed(b,bad)

    def test_managed_proof_ids_bind_exact_owner_decisions(self):
        b=self.ready();b.observe();event=b.event();event['envelope']=b.native.envelope()
        self.assertEqual(self.failed(b,event)['reason'],'managed-proof-binding')

    def test_no_unobserved_database_argument(self):
        b=self.ready();b.observe();event=b.event();event['database']={};self.reject(b,event)

    def test_late_owner_failure_discards_bp01_and_all_receipts(self):
        b=self.ready('conversation.append');b.observe();event=b.event();original=g.l.Model.apply
        def late(model,envelope):
            q=envelope['request']
            if q['operation']=='consume-lifecycle' and q['outcome']=='released':g.need(False,'injected-late-owner-failure')
            return original(model,envelope)
        with patch.object(g.l.Model,'apply',late):self.assertEqual(self.failed(b,event)['reason'],'injected-late-owner-failure')

    def test_all_protected_predicates_still_required(self):
        from fixtures import native_fixture
        b=self.ready();b.observe();event=b.event()
        for role,_ in g.v.roles(event['envelope']['request']):
            bad=copy.deepcopy(event)
            bad['envelope']=native_fixture.OLD.poison_proof(bad['envelope'],role,lambda p:p.update(outcome='refuse'))
            fresh=copy.deepcopy(b)
            self.failed(fresh,bad)

    def test_source_catalog(self):
        self.assertFalse(g.check_source()['full_contract'])

    def test_consumer_identity_encoding_is_bounded_and_distinct(self):
        for identity in ('short','x'*2048):
            tag=g.consumer_id(identity)
            self.assertLessEqual(len(tag+':data-retention-decision'),128)
            self.assertNotEqual(tag,g.consumer_id(identity,True))
            self.assertNotEqual(tag,g.consumer_id(identity+'y'))

    def test_withdrawal_survives_failed_consume_old_cut_and_recovery(self):
        b=self.ready();b.observe();old_observation=copy.deepcopy(b.m._observation['envelope'])
        owner=b.owner
        owner.consent=b.advance(owner.consent,status='withdrawn',previous=owner.consent,idempotency='withdrawn')
        b.observe();self.failed(b,b.event())
        self.assertGreaterEqual(b.m._owner._privacy._observed[g.c.slot(owner.consent)],2)
        # An old supplied database may be observed but must not roll back knowledge.
        b.m.apply(dict(kind='observe',envelope=old_observation))
        event=b.event();event['observation']=b.m._observation['ref']
        before=b.m.snapshot();result=b.m.check_read(event)
        self.assertEqual(result['disposition'],'unresolved',result)
        self.assertEqual(before,b.m.snapshot())
        recovered=b.recover();self.assertEqual(recovered.snapshot(),before)
        self.assertFalse(recovered.check_read(event)['fixture_source_consumable'])

    def test_withdrawal_after_success_blocks_fresh_query_but_not_historical_audit(self):
        b=self.ready('memory.reuse');b.observe();event=b.event();self.assertTrue(b.m.apply(event)['fixture_source_consumable'])
        owner=b.owner;owner.consent=b.advance(owner.consent,status='withdrawn',previous=owner.consent,idempotency='withdraw-after-read')
        b.observe();event['observation']=b.m._observation['ref']
        self.assertTrue(b.m.apply(event)['historical_replay'])
        self.assertFalse(b.m.check_read(event)['fixture_source_consumable'])
        self.assertFalse(b.recover().check_read(event)['fixture_source_consumable'])

    def test_unknown_or_stale_owner_inputs_block(self):
        for target,changes in (('hold_input',dict(state='unknown')),('profile',dict(retention='unknown')),
                               ('inventory',dict(state='partial')),('integrity',dict(result='unresolved')),
                               ('privacy_profile',dict(state='revoked'))):
            with self.subTest(target=target):
                b=self.ready();owner=b.owner
                setattr(owner,target,b.advance(getattr(owner,target),**changes))
                self.failed(b)

    def test_expired_inputs_block_without_mutation(self):
        b=self.ready();b.owner.now=b.now=100
        self.failed(b)

    def test_current_owner_head_and_lifecycle_cut_are_required(self):
        for role in ('privacy','retention','hold','lifecycle_cut'):
            b=self.ready();b.observe();event=b.event();event[role]['id']='foreign-decision'
            self.failed(b,event)

    def test_replacement_privacy_and_retention_decisions_invalidate_old_refs(self):
        for operation,kwargs in (('privacy',dict(privacy_op='policy',effect='deny')),('policy',{})):
            b=self.ready();b.owner_apply(operation,**kwargs);self.failed(b)

    def test_known_deletion_intents_do_not_claim_physical_completion(self):
        for effect in ('allow','deny'):
            b=self.ready();owner=b.owner
            owner.profile=b.advance(owner.profile,deletion_effect=effect)
            for operation in ('policy','hold','retention','request-deletion','delete'):b.owner_apply(operation)
            outcome=b.m._owner.resolve(owner.deletion,g.l.KINDS['delete'])['outcome']
            self.assertEqual(outcome,'deletion-authorized' if effect=='allow' else 'deletion-denied')
            self.positive(b)

    def test_unresolved_completion_never_restores_full_payload(self):
        b=self.ready();owner=b.owner
        owner.profile=b.advance(owner.profile,deletion_effect='allow')
        for operation in ('policy','hold','retention','request-deletion','delete','complete'):b.owner_apply(operation)
        self.failed(b)

    def test_retired_classification_cannot_be_restored_by_old_input(self):
        b=self.ready();b.observe();old=copy.deepcopy(b.m._observation['envelope']);d=b.owner.d
        registry=d.body(d.registry);registry['retired']=[registry['entries'][0]['class_ref']]
        registry['entries']=[];d.registry=d.advance(d.registry,**registry)
        b.observe();self.failed(b,b.event())
        b.m.apply(dict(kind='observe',envelope=old))
        event=b.event();event['observation']=b.m._observation['ref']
        self.assertFalse(b.m.check_read(event)['fixture_source_consumable'])
        self.assertFalse(b.recover().check_read(event)['fixture_source_consumable'])

    def test_owner_replays_do_not_regress_time_or_duplicate_history(self):
        b=self.ready();old=b.m.history()[0];b.owner.now=b.now=11;b.observe()
        before=(b.m.snapshot(),b.m.history());result=b.m.apply(old)
        self.assertTrue(result['historical_replay']);self.assertEqual((b.m.snapshot(),b.m.history()),before)

    def test_reserved_and_downstream_owner_requests_reject(self):
        for operation in ('reserved','consume'):
            b=self.ready();e=b.owner.envelope('policy' if operation=='reserved' else 'consume-lifecycle',
                **({} if operation=='reserved' else dict(decision=b.owner.retention,outcome='retention-not-required')))
            if operation=='reserved':e['request']['idempotency']=g.PREFIX+'manual';e['payload_digest']=g.c.digest(e['request'])
            self.reject(b,dict(kind='owner',envelope=e))

    def test_event_resource_and_json_boundaries(self):
        b=self.ready();b.observe()
        for value in (float('nan'),2**60,object(),'x'*(512*1024)):
            e=b.event();e['sources']=value;self.reject(b,e)

    def test_conflicting_current_protected_assertion_is_not_selectable(self):
        b=self.ready();b.observe();event=b.event();e=event['envelope']
        body=next(r['payload'] for r in e['database']['records'] if r['ref']==e['proofs'][-1])
        row=g.c.record('predicate','conflicting-current',dict(body,outcome='refuse'))
        e['database']['records'].append(row);e['database']['current'].append(row['ref'])
        self.assertEqual(self.failed(b,event)['reason'],'predicate-current-conflict')

    def test_request_substitution_cannot_reuse_owner_decisions(self):
        from fixtures import native_fixture
        for field,value in (('purpose','other-purpose'),('idempotency','other-request')):
            b=self.ready();b.native.request[field]=value;b.observe()
            self.failed(b,b.event())
        for field,value in (('actor',native_fixture.ext('actor','foreign')),
                            ('lineage',dict(b.native.request['lineage'],principal='foreign'))):
            b=self.ready();b.native.request[field]=value;b.observe();self.reject(b,b.event())

    def test_same_bytes_do_not_replace_native_identity_or_representation(self):
        # The subject is changed at its owner, while native source content stays fixed.
        for field,value in (('content_digest',g.c.digest('other')),
                            ('provenance',[g.project_ref('provenance','other')]),
                            ('representation','bytes')):
            b=self.ready();d=b.owner.d;old=d.subjects[0]
            replacement=d.advance(old,**{field:value});b.sources[0]['subject']=replacement
            # Context/decisions still refer to the exact original source revision.
            if field=='representation':
                before=(b.m.snapshot(),b.m.history())
                with self.assertRaises(g.Rejection):b.observe()
                self.assertEqual((b.m.snapshot(),b.m.history()),before)
            else:self.failed(b)

    def test_source_query_requires_read_kind_and_does_not_change_state(self):
        b=self.ready('memory.store');b.observe();before=b.m.snapshot()
        with self.assertRaises(g.Rejection):b.m.check_read(b.event())
        self.assertEqual(b.m.snapshot(),before)

    def test_journal_capacity_is_atomic_and_allows_no_write_replays(self):
        b=self.ready();b.observe();event=b.event();b.m.apply(event)
        while len(b.m.history())<64:b.observe()
        before=(b.m.snapshot(),b.m.history())
        self.assertTrue(b.m.apply(event)['historical_replay'])
        e=b.owner.envelope('consume-lifecycle',decision=b.owner.retention,outcome='retention-not-required')
        self.reject(b,dict(kind='observe',envelope=e));self.assertEqual((b.m.snapshot(),b.m.history()),before)


if __name__=='__main__':unittest.main()
