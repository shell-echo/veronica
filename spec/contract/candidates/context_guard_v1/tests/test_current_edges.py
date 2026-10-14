"""Adverse owner knowledge survives failures, stale cuts and recovery."""
import copy
import unittest
import validate_context_guard as v
import test_context_guard as core


class CurrentEdges(unittest.TestCase):
    fixtures = core.ContextGuardTests.fixtures
    ready, positive, failed, rejected = core.ContextGuardTests.ready, core.ContextGuardTests.positive, core.ContextGuardTests.failed, core.ContextGuardTests.rejected

    def test_safety_and_interpretation_policy_drift_block_old_positive(self):
        for owner in ('content','interpretation'):
            b = self.ready(); holder = b.safety.seed if owner == 'content' else b.safety
            holder.policy = holder.advance(holder.policy, state='revoked')
            b.observe(); self.failed(b)

    def test_unknown_evidence_does_not_renew_access(self):
        for owner in ('content','interpretation'):
            b = self.ready(); holder = b.safety.seed if owner == 'content' else b.safety
            holder.evidence = holder.advance(holder.evidence, state='incomplete' if owner == 'content' else 'partial')
            b.observe(); self.failed(b)

    def test_denied_interpretation_successor_is_actually_consumed(self):
        b = self.ready(); old = b.interpretation_ref
        b.safety.policy = b.safety.advance(b.safety.policy, effect='deny')
        e = b.safety.envelope('decide')
        result = b.m.apply(dict(kind='safety-owner',envelope=e))
        self.assertEqual(result['outcome'],'denied')
        b.interpretation_ref = result['decision']; b.safety.decision = result['decision']
        b.observe(); self.failed(b)
        b.interpretation_ref = old
        self.failed(b,b.event(identity='old-positive-after-denial'))

    def test_denied_content_successor_blocks_interpretation_old_head(self):
        b = self.ready(); seed = b.safety.seed; seed.policy = seed.advance(seed.policy,effect='deny')
        e = b.safety.envelope('content',content_op='decide')
        result = b.m.apply(dict(kind='safety-owner',envelope=e))
        self.assertEqual(result['content_result']['outcome'],'denied')
        b.safety_ref = result['content_result']['decision']; seed.decision = b.safety_ref
        b.observe(); self.failed(b)

    def test_negative_safety_observation_survives_failed_consume_rollback_recovery(self):
        for owner in ('content','interpretation'):
            b = self.ready(); old = copy.deepcopy(b.m._observation['envelope'])
            holder = b.safety.seed if owner == 'content' else b.safety
            holder.policy = holder.advance(holder.policy,effect='deny')
            b.observe(); self.failed(b)
            latest = b.m._safety._safety if owner == 'content' else b.m._safety
            self.assertGreaterEqual(latest._observed[v.c.slot(holder.policy)],2)
            restored = b.m.apply(dict(kind='observe-safety',envelope=old))
            b.observation = restored['observation']
            event = b.event(identity='after-stale-observation')
            before = b.m.snapshot(),b.m.history()
            self.assertFalse(b.m.check_read(event)['fixture_context_consumable'])
            self.assertEqual((b.m.snapshot(),b.m.history()),before)
            recovered = b.recover()
            self.assertEqual((recovered.snapshot(),recovered.history()),before)
            self.assertFalse(recovered.check_read(event)['fixture_context_consumable'])

    def test_privacy_withdrawal_cannot_be_restored_by_positive_safety(self):
        b = self.ready('memory.reuse'); old = b.event(); self.positive(b,old)
        owner = b.governance.owner
        owner.consent = b.governance.advance(owner.consent,status='withdrawn',previous=owner.consent,idempotency='withdraw')
        b.observe(); event = b.event(identity='after-withdrawal')
        self.assertEqual(self.failed(b,event)['reason'],'guarded-source-current')
        replay = b.m.apply(old)
        self.assertTrue(replay['historical_replay']); self.assertIsNone(replay['source'])
        self.assertFalse(b.recover().check_read(event)['fixture_context_consumable'])

    def test_unknown_retention_cannot_be_restored_by_positive_safety(self):
        b = self.ready(); owner = b.governance.owner
        owner.profile = b.governance.advance(owner.profile,retention='unknown')
        b.observe(); self.assertEqual(self.failed(b)['reason'],'guarded-source-current')

    def test_expired_owner_inputs_block(self):
        b = self.ready(); b.governance.owner.now = b.governance.now = b.safety.now = 100
        b.observe(); self.failed(b)

    def test_observation_times_are_one_current_cut(self):
        b = self.ready(); b.safety.now = 11
        e = b.safety.envelope('consume-interpretation')
        observed = b.m.apply(dict(kind='observe-safety',envelope=e)); b.observation = observed['observation']
        self.assertEqual(self.failed(b)['reason'],'observation-time-cut')
        old = copy.deepcopy(e); old['request']['now'] = 10
        old['payload_digest'] = v.c.digest(old['request'])
        self.rejected(b,dict(kind='observe-safety',envelope=old))

    def test_context_mode_actor_purpose_and_representation_are_exact(self):
        mutations = [('target','ct60-target',lambda p:p.update(mode='opaque_store')),
                     ('context','ct60-context',lambda p:p.update(purpose='other-purpose')),
                     ('context','ct60-context',lambda p:p['actor'].update(id='other-principal')),
                     ('target','ct60-target',lambda p:p['representation'].update(id='another-representation')),
                     ('precedence','ct60-precedence',lambda p:p.update(roles=['data','instruction']))]
        for kind,identity,mutate in mutations:
            b = self.ready(); b.context_builder.edit(kind,identity,mutate)
            self.failed(b)

    def test_native_source_session_and_owner_decisions_are_exact(self):
        for field in ('session','scope'):
            b = self.ready('memory.reuse'); event = b.event()
            event['source']['envelope']['request'][field]['id'] = 'foreign-' + field
            self.failed(b,event)

    def test_source_proof_safety_reference_must_match_context(self):
        b = self.ready(); event = b.event(); other = dict(event['safety'],id='elsewhere')
        event['source']['envelope'] = v.bind_source(event['source']['envelope'],other,event['interpretation'])
        self.assertEqual(self.failed(b,event)['reason'],'source-safety-proof-binding')

    def test_safety_owner_replay_is_history_only(self):
        b = self.ready(); e = b.safety.envelope('decide')
        result = b.m.apply(dict(kind='safety-owner',envelope=e)); before = b.m.snapshot(),b.m.history()
        replay = b.m.apply(dict(kind='safety-owner',envelope=e))
        self.assertTrue(replay['historical_replay'])
        self.assertEqual(replay['decision'],result['decision'])
        self.assertEqual((b.m.snapshot(),b.m.history()),before)
