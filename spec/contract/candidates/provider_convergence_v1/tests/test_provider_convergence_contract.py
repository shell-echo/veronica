"""Finite, offline CT34 conformance and directed-owner checks."""
import copy
import json
import sys
import unittest

import validate_provider_convergence as v

c = v.c
sys.modules['validate_dispatch'] = v.d
dtest = v.launcher.load_checked(
    '_ct34_dispatch_fixtures', v.ROOT.parent / 'dispatch_v1/tests/test_dispatch_contract.py',
    '64a8c5d20e35b4d5f2038ab749f051cac88f49f5ba5e779f8e7a7e8cf476d32a')
sys.modules['validate_artifact'] = v.a
atest = v.launcher.load_checked(
    '_ct34_artifact_fixtures', v.ROOT.parent / 'artifact_v1/tests/test_artifact_contract.py',
    '77324aa8ccb2a26c9642bc0c92da24acf13867c530b19772d1537cfa656378e6')


def ext(kind, name):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


class Builder:
    def __init__(self):
        self.ab, self.am, promoted, decision = atest.ready()
        self.artifact, self.eligibility = promoted['subject'], decision['eligibility']
        self.raw = bytes.fromhex(self.ab.records[0]['payload']['content_hex'])
        self.dc = dtest.config()
        self.dc['scope'], self.dc['actor'], self.dc['purpose'] = atest.boundary(), atest.actor(), 'deliver report'
        self.db = dtest.Builder(self.dc)
        split = max(1, len(self.raw) // 2)
        chunks = []
        for i, (start, end) in enumerate(((0, split), (split, len(self.raw)))):
            chunks.append(dict(id=ext('content-range', 'chunk-' + str(i)), start=start, end=end,
                               digest=v.byte_digest(self.raw[start:end])))
        self.cfg = dict(dispatch=self.dc, provider_identity=ext('provider-identity', 'provider-one'),
            callback_endpoint=ext('callback-endpoint', 'endpoint-one'), poll_cursor=ext('poll-cursor', 'cursor-one'),
            artifact=self.artifact, content_hex=self.raw.hex(), content_digest=v.byte_digest(self.raw),
            length=len(self.raw), chunks=chunks, recipient=ext('recipient', 'recipient-one'),
            destination=ext('delivery-destination', 'destination-one'), purpose='deliver report',
            resource=ext('worker', 'worker-one'), target_provider=ext('provider-binding', 'provider-two'),
            target_configuration=ext('configuration', 'configuration-two'), source_cut=ext('source-cut', 'cut-one'),
            recovery_input=ext('recovery-input', 'recovery-one'), policy=ext('provider-convergence-policy', 'policy-one'),
            source_fence=dict(lease=ext('resource-lease', 'lease-one'), generation=1, token='fence-one'),
            target_fence=dict(lease=ext('resource-lease', 'lease-two'), generation=2, token='fence-two'))
        self.m = v.Model(self.cfg)
        self.seq = 0
        self.revisions = {role: 0 for role in v.ROLES}

    def envelope(self, action, data, *, expected='current', idempotency=None, allowed=None,
                 capacity=None, backpressure=False, fence=None):
        self.seq += 1
        q = dict(action=action, data=copy.deepcopy(data), expected=self.m._head if expected == 'current' else expected,
                 idempotency=idempotency or 'ct34-command-' + str(self.seq))
        digest = v.command_digest(self.m.config_digest, q)
        guards = []
        for role, issuer in v.ROLES.items():
            self.revisions[role] += 1
            use_fence = fence or self.cfg['source_fence']
            body = dict(role=role, issuer=issuer, config=self.m.config_digest, command=digest,
                        allowed=True if allowed is None else allowed.get(role, True),
                        upstream=[guards[0]['ref']] if role == 'authorization' else [],
                        generation=use_fence['generation'] if role == 'lease' else None,
                        token=use_fence['token'] if role == 'lease' else None,
                        available=(len(self.raw) if capacity is None else capacity) if role == 'capacity' else None,
                        backpressure=backpressure if role == 'capacity' else None)
            guards.append(c.record('convergence-guard', v.guard_id(self.m.config_digest, role), body,
                                   str(self.revisions[role])))
        return dict(request=q, guards=guards,
                    payload_digest=v.payload_digest(self.m.config_digest, q, guards))

    def apply(self, action, data, **kw):
        return self.m.apply(self.envelope(action, data, **kw))

    def provider(self, attempt, *, signal='succeeded', channel='callback', sequence='1', raw=None, **changes):
        body = dict(issuer=v.OWNER, config=self.m.config_digest, operation=self.dc['operation'], attempt=attempt,
            provider=self.dc['provider'], configuration=self.dc['configuration'],
            provider_identity=self.cfg['provider_identity'], channel=channel,
            locator=self.cfg['callback_endpoint' if channel == 'callback' else 'poll_cursor'],
            authentication=ext('provider-authentication', 'auth-one'), sequence=sequence,
            raw_digest=raw or c.digest(['provider-raw', sequence, signal]), observed_time=10, signal=signal)
        body.update(changes)
        return c.record('provider-observation', 'provider-' + str(self.seq + 1), body)

    def begin_dispatch(self):
        self.db.apply('begin')
        attempt = self.db.m._attempts[-1]
        row = copy.deepcopy(self.db.m._records[c.key(attempt)])
        self.m.register(self.db.m, self.envelope('register_attempt', dict(attempt=row)))
        return attempt

    def start_delivery(self):
        prerequisite = self.ab.envelope('delivery.check', subject=self.artifact, eligibility=self.eligibility,
            recipient=self.cfg['recipient'], destination=self.cfg['destination'], purpose=self.cfg['purpose'])
        return self.m.start_delivery(self.am, prerequisite,
            self.envelope('start_delivery', dict(eligibility=self.eligibility)))['output']

    def delivery(self, *, state='partial', index=None, cursor=None, previous='current',
                 chunk=None, content_hex=None, source='runtime-one', sequence=None, **changes):
        index = len(self.m._receipts) if index is None else index
        target = self.cfg['chunks'][min(index, len(self.cfg['chunks']) - 1)] if chunk is None else chunk
        raw = self.raw[target['start']:target['end']]
        body = dict(issuer='protected-delivery-runtime', config=self.m.config_digest, attempt=self.m._delivery,
            artifact=self.artifact, content_digest=self.cfg['content_digest'], length=len(self.raw),
            recipient=self.cfg['recipient'], destination=self.cfg['destination'], purpose=self.cfg['purpose'],
            generation=1, token='fence-one', source=source,
            sequence=sequence or str(self.seq + 1), state=state, range=target,
            content_hex=raw.hex() if content_hex is None else content_hex,
            previous=(self.m._receipts[-1] if self.m._receipts else None) if previous == 'current' else previous,
            cursor=index if cursor is None else cursor)
        body.update(changes)
        return c.record('delivery-observation', 'delivery-' + str(self.seq + 1), body)

    def control(self, event):
        body = dict(issuer='BP03-Control' if event in ('cancel', 'revoked') else 'protected-delivery-runtime',
                    config=self.m.config_digest, attempt=self.m._delivery, event=event,
                    previous=self.m._control_head,
                    raw_digest=c.digest(['control', event, self.seq]))
        return c.record('delivery-control', 'control-' + str(self.seq + 1), body)

    def migration_observation(self, outcome='succeeded', **changes):
        body = dict(issuer='protected-migration-runtime', config=self.m.config_digest,
            attempt=self.m._migration_attempt, source_fence=self.cfg['source_fence'],
            target_provider=self.cfg['target_provider'], source='migration-runtime',
            sequence=str(self.seq + 1), outcome=outcome,
            raw_digest=c.digest(['migration-raw', outcome, self.seq]))
        body.update(changes)
        return c.record('migration-observation', 'migration-' + str(self.seq + 1), body)

    def handoff(self, **changes):
        body = dict(issuer='BP04-ResourceLifecycle', config=self.m.config_digest,
            attempt=self.m._migration_attempt, source_fence=self.cfg['source_fence'],
            target_fence=self.cfg['target_fence'], source_retired=True)
        body.update(changes)
        return c.record('resource-handoff', 'handoff-' + str(self.seq + 1), body)

    def begin_migration(self):
        return self.apply('begin_migration', {})['output']

    def migration_evidence(self, outcome='succeeded', **changes):
        return self.apply('observe_migration', dict(row=self.migration_observation(outcome, **changes)))['output']

    def reconcile(self, outcome='succeeded', *, observations=None, handoff='default', fence=None):
        refs = self.m._migration_observations[:] if observations is None else observations
        proof = (self.handoff() if outcome == 'succeeded' else None) if handoff == 'default' else handoff
        return self.apply('reconcile_migration', dict(observations=refs, outcome=outcome, handoff=proof),
                          fence=fence or self.cfg['target_fence'])['output']

    def close_delivery(self):
        return self.apply('close_delivery', dict(attempt=self.m._delivery,
            previous=self.m._receipts[-1] if self.m._receipts else None,
            cursor=len(self.m._receipts)))['output']


class ConvergenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v.check_source()

    def reject(self, b, envelope, code=None, *, method=None):
        before = copy.deepcopy(b.m._view())
        with self.assertRaises((v.Rejection, v.a.Rejection, v.d.Rejection)) as cm:
            (method or b.m.apply)(envelope)
        if code is not None:
            self.assertEqual(str(cm.exception), code)
        self.assertEqual(before, b.m._view())
        return str(cm.exception)

    def test_provider_pending_registration_and_actual_ct32_observation(self):
        b = Builder()
        b.db.apply('begin')
        attempt = b.db.m._attempts[-1]
        row = b.provider(attempt)
        ref = b.apply('observe_provider', dict(row=row))['output']
        self.assertFalse(b.m.provider_status(attempt)['registered'])
        attempt_row = copy.deepcopy(b.db.m._records[c.key(attempt)])
        b.m.register(b.db.m, b.envelope('register_attempt', dict(attempt=attempt_row)))
        evidence = b.m.dispatch_observation(b.db.m, ref)
        result = b.m.dispatch(b.db.m, b.db.envelope('observe', evidence=evidence), ref)
        self.assertEqual(result['source'], ref)
        self.assertEqual(b.db.m.knowledge()['outcome']['outcome'], 'succeeded')
        self.assertTrue(all(result[k] is False for k in v.NO_GRANTS))

    def test_provider_same_payload_duplicate_and_conflict_blocks_projection(self):
        b = Builder(); attempt = b.begin_dispatch()
        row = b.provider(attempt)
        first = b.apply('observe_provider', dict(row=row))['output']
        duplicate = c.record('provider-observation', 'different-wrapper', row['payload'])
        second = b.apply('observe_provider', dict(row=duplicate))['output']
        self.assertEqual(first, second)
        self.assertFalse(b.m.provider_status(attempt)['conflict'])
        conflicting = b.provider(attempt, signal='failed', sequence='1')
        b.apply('observe_provider', dict(row=conflicting))
        self.assertTrue(b.m.provider_status(attempt)['conflict'])
        before = copy.deepcopy(b.db.m._view())
        with self.assertRaises(v.Rejection): b.m.dispatch_observation(b.db.m, first)
        self.assertEqual(before, b.db.m._view())

    def test_provider_same_signal_distinct_raw_cannot_be_projected(self):
        b = Builder(); attempt = b.begin_dispatch()
        first = b.apply('observe_provider', dict(row=b.provider(attempt, raw=c.digest('raw-one'))))['output']
        b.apply('observe_provider', dict(row=b.provider(attempt, channel='poll', raw=c.digest('raw-two'))))
        self.assertTrue(b.m.provider_status(attempt)['conflict'])
        before = copy.deepcopy(b.db.m._view())
        with self.assertRaises(v.Rejection): b.m.dispatch_observation(b.db.m, first)
        self.assertEqual(before, b.db.m._view())

    def test_provider_source_key_conflicts_cover_metadata_changes(self):
        for changes in ({'observed_time': 11},
                        {'authentication': ext('provider-authentication', 'auth-two')}):
            with self.subTest(changes=changes):
                b = Builder(); attempt = b.begin_dispatch()
                first = b.apply('observe_provider', dict(row=b.provider(attempt)))['output']
                second = b.apply('observe_provider', dict(row=b.provider(attempt, **changes)))['output']
                self.assertEqual(b.m.provider_status(attempt)['observations'], [first, second])
                self.assertTrue(b.m.provider_status(attempt)['conflict'])
                before = b.db.m.snapshot()
                for ref in (first, second):
                    with self.assertRaisesRegex(v.Rejection, 'semantic:provider-conflict'):
                        b.m.dispatch_observation(b.db.m, ref)
                self.assertEqual(b.db.m.snapshot(), before)

    def test_provider_source_key_reuse_conflicts_both_attempts(self):
        b = Builder(); attempt = b.begin_dispatch()
        first = b.apply('observe_provider', dict(row=b.provider(attempt)))['output']
        other = ext('attempt', 'pending-other-attempt')
        second = b.apply('observe_provider', dict(row=b.provider(other)))['output']
        for affected, ref in ((attempt, first), (other, second)):
            self.assertEqual(b.m.provider_status(affected)['observations'], [ref])
            self.assertTrue(b.m.provider_status(affected)['conflict'])
        with self.assertRaisesRegex(v.Rejection, 'semantic:provider-conflict'):
            b.m.dispatch_observation(b.db.m, first)

    def test_current_predicates_guard_both_routes_and_recovery(self):
        empty = Builder()
        with self.assertRaisesRegex(v.Rejection, 'semantic:migration-route-blocked'):
            empty.m.route(empty.cfg['source_fence'])
        for migrated in (False, True):
            with self.subTest(migrated=migrated):
                b = Builder(); attempt = b.begin_dispatch(); decision = None
                if migrated:
                    b.begin_migration(); b.migration_evidence(); decision = b.reconcile()
                fence = b.cfg['target_fence' if migrated else 'source_fence']
                for denial in [dict(allowed={role: False}) for role in v.ROLES] + [dict(backpressure=True, capacity=0)]:
                    b.apply('observe_provider', dict(row=b.provider(attempt)), fence=fence, **denial)
                    for route in (b.cfg['source_fence'], b.cfg['target_fence']):
                        with self.assertRaisesRegex(v.Rejection, 'semantic:migration-route-blocked'):
                            b.m.route(route)
                    if migrated:
                        with self.assertRaisesRegex(v.Rejection, 'semantic:recovery-unavailable'):
                            b.m.recovery_input(decision)
                    b.apply('observe_provider', dict(row=b.provider(attempt)), fence=fence)
                    result = b.m.route(fence)
                    self.assertTrue(result['route_predicate_conformant'])
                    self.assertTrue(all(result[k] is False for k in v.NO_GRANTS))
                    if migrated:
                        self.assertTrue(b.m.recovery_input(decision)['recovery_input_candidate'])

    def test_stale_cleanup_success_cannot_override_current_failure(self):
        b = Builder(); b.start_delivery()
        b.apply('delivery_control', dict(row=b.control('cleanup_failed')))
        success = b.control('cleanup_succeeded')
        original = b.envelope('delivery_control', dict(row=success))
        b.m.apply(original)
        current = b.apply('delivery_control', dict(row=b.control('cleanup_failed')))['output']
        before = b.m.snapshot()
        b.m.apply(original)  # Historical response only, despite the later failure.
        self.assertEqual(b.m.snapshot(), before)
        for stale in (success, c.record('delivery-control', 'old-success-new-wrapper', success['payload'])):
            self.reject(b, b.envelope('delivery_control', dict(row=stale)), 'semantic:control-stale')
        self.assertEqual(b.m._control_head, current)
        self.assertTrue(b.m.delivery_status()['cleanup_failed'])
        self.reject(b, b.envelope('resume_delivery', dict(attempt=b.m._delivery, previous=None, cursor=0)),
                    'semantic:delivery-blocked')
        b.apply('delivery_control', dict(row=b.control('cleanup_succeeded')))
        self.assertFalse(b.m.delivery_status()['cleanup_failed'])
        self.assertTrue(b.m.delivery_status()['paused'])
        b.apply('resume_delivery', dict(attempt=b.m._delivery, previous=None, cursor=0))
        self.assertFalse(b.m.delivery_status()['paused'])
        self.assertEqual(v.Model(b.cfg, b.m.history()).snapshot(), b.m.snapshot())

    def test_early_final_range_is_retained_and_blocks_closure(self):
        b = Builder(); b.start_delivery()
        early = b.apply('observe_delivery', dict(row=b.delivery(state='final')))['output']
        self.assertIn(early, b.m._delivery_observations)
        self.assertEqual(b.m.delivery_status()['receipts'], [])
        self.assertTrue(b.m.delivery_status()['conflict'])
        for state in ('partial', 'final'):
            b.apply('observe_delivery', dict(row=b.delivery(state=state)))
        self.assertEqual(len(b.m._receipts), 2)
        self.reject(b, b.envelope('close_delivery', dict(attempt=b.m._delivery,
            previous=b.m._receipts[-1], cursor=2)), 'semantic:delivery-blocked')
        self.assertIsNone(b.m.delivery_status()['final'])
        self.assertFalse(b.m.delivery_status()['closure_current'])

    def test_negative_guards_retain_late_provider_evidence(self):
        b = Builder(); attempt = b.begin_dispatch()
        row = b.provider(attempt)
        ref = b.apply('observe_provider', dict(row=row), allowed={'authorization': False})['output']
        self.assertIn(ref, b.m.provider_status(attempt)['observations'])
        evidence = b.m.dispatch_observation(b.db.m, ref)
        b.m.dispatch(b.db.m, b.db.envelope('observe', evidence=evidence), ref)
        self.assertEqual(b.db.m.knowledge()['outcome']['outcome'], 'succeeded')

    def test_delivery_real_ct11_prerequisite_and_partial_final(self):
        b = Builder(); attempt = b.start_delivery()
        self.assertEqual(b.m.delivery_status()['attempt'], attempt)
        for state in ('partial', 'final'):
            b.apply('observe_delivery', dict(row=b.delivery(state=state)))
        self.assertEqual(len(b.m.delivery_status()['receipts']), 2)
        result = b.apply('close_delivery', dict(attempt=attempt, previous=b.m._receipts[-1], cursor=2))
        self.assertEqual(b.m.delivery_status()['final'], result['output'])
        self.assertTrue(b.m.delivery_status()['closure_current'])
        self.assertTrue(all(result[k] is False for k in v.NO_GRANTS))

    def test_provider_unregistered_projection_and_forged_ct32_evidence(self):
        b = Builder(); b.db.apply('begin'); attempt = b.db.m._attempts[-1]
        ref = b.apply('observe_provider', dict(row=b.provider(attempt)))['output']
        with self.assertRaises(v.Rejection): b.m.dispatch_observation(b.db.m, ref)
        row = copy.deepcopy(b.db.m._records[c.key(attempt)])
        b.m.register(b.db.m, b.envelope('register_attempt', dict(attempt=row)))
        forged = b.db.envelope('observe', evidence=b.m.dispatch_observation(b.db.m, ref))
        forged['request']['evidence']['payload']['raw_digest'] = c.digest('forged')
        before = copy.deepcopy(b.db.m._view())
        with self.assertRaises(v.Rejection): b.m.dispatch(b.db.m, forged, ref)
        self.assertEqual(before, b.db.m._view())

    def test_provider_wrong_binding_and_reordered_sequences(self):
        b = Builder(); attempt = b.begin_dispatch()
        bad = b.provider(attempt, provider=ext('provider-binding', 'wrong'))
        self.reject(b, b.envelope('observe_provider', dict(row=bad)), 'semantic:provider-binding')
        same_raw = c.digest(['same', attempt])
        b.apply('observe_provider', dict(row=b.provider(attempt, sequence='3', raw=same_raw)))
        status = b.m.provider_status(attempt)
        self.assertEqual(status['sequence_gaps'], [dict(channel='callback', start=1, end=2)])
        b.apply('observe_provider', dict(row=b.provider(attempt, sequence='2', raw=same_raw)))
        self.assertTrue(b.m.provider_status(attempt)['reordered'])

    def test_delivery_wrong_artifact_and_negative_eligibility(self):
        b = Builder()
        prerequisite = b.ab.envelope('delivery.check', subject=b.artifact, eligibility=b.eligibility)
        bad = copy.deepcopy(prerequisite)
        bad['request']['subject'] = ext('artifact-revision', 'other')
        self.reject(b, b.envelope('start_delivery', dict(eligibility=b.eligibility)),
                    'semantic:artifact-binding', method=lambda e: b.m.start_delivery(b.am, bad, e))
        negative = b.am.apply(b.ab.envelope('eligibility', subject=b.artifact,
                                           expected=b.eligibility, outcome='not_eligible', reason='withdrawal',
                                           overrides={'lifecycle': 'refuse'}))
        denied = b.ab.envelope('delivery.check', subject=b.artifact, eligibility=negative['eligibility'],
            recipient=b.cfg['recipient'], destination=b.cfg['destination'], purpose=b.cfg['purpose'])
        self.reject(b, b.envelope('start_delivery', dict(eligibility=negative['eligibility'])),
                    'semantic:not-eligible', method=lambda e: b.m.start_delivery(b.am, denied, e))

    def test_delivery_incomplete_wrong_cursor_and_content_dirty(self):
        b = Builder(); b.start_delivery()
        self.reject(b, b.envelope('close_delivery', dict(attempt=b.m._delivery, previous=None, cursor=0)),
                    'semantic:delivery-incomplete')
        bad = b.delivery(state='partial', cursor=1)
        b.apply('observe_delivery', dict(row=bad))
        self.assertTrue(b.m.delivery_status()['conflict'])
        self.assertEqual(b.m.delivery_status()['receipts'], [])
        self.reject(b, b.envelope('resume_delivery', dict(attempt=b.m._delivery, previous=None, cursor=0)),
                    'semantic:delivery-blocked')

    def test_delivery_wrong_content_and_identity_are_not_receipts(self):
        b = Builder(); b.start_delivery()
        wrong_identity = b.delivery(recipient=ext('recipient', 'other'))
        self.reject(b, b.envelope('observe_delivery', dict(row=wrong_identity)), 'semantic:delivery-binding')
        forged_content = b.delivery(content_hex='00')
        b.apply('observe_delivery', dict(row=forged_content))
        self.assertEqual(b.m.delivery_status()['receipts'], [])
        self.assertTrue(b.m.delivery_status()['conflict'])

    def test_delivery_old_eligibility_after_ct11_successor_denied(self):
        b = Builder()
        b.am.apply(b.ab.envelope('eligibility', subject=b.artifact, expected=b.eligibility,
                                 outcome='not_eligible', reason='withdrawal',
                                 overrides={'lifecycle': 'refuse'}))
        prerequisite = b.ab.envelope('delivery.check', subject=b.artifact, eligibility=b.eligibility,
            recipient=b.cfg['recipient'], destination=b.cfg['destination'], purpose=b.cfg['purpose'])
        self.reject(b, b.envelope('start_delivery', dict(eligibility=b.eligibility)),
                    method=lambda e: b.m.start_delivery(b.am, prerequisite, e))

    def test_delivery_duplicate_and_overlapping_source_conflict(self):
        b = Builder(); b.start_delivery()
        row = b.delivery(state='partial', sequence='1')
        ref = b.apply('observe_delivery', dict(row=row))['output']
        duplicate = c.record('delivery-observation', 'other-wrapper', row['payload'])
        self.assertEqual(b.apply('observe_delivery', dict(row=duplicate))['output'], ref)
        self.assertEqual(len(b.m._receipts), 1)
        overlap = b.delivery(state='partial', index=0, sequence='1', content_hex='00')
        b.apply('observe_delivery', dict(row=overlap))
        self.assertTrue(b.m.delivery_status()['conflict'])
        self.reject(b, b.envelope('close_delivery', dict(attempt=b.m._delivery,
            previous=b.m._receipts[-1], cursor=1)), 'semantic:delivery-blocked')

    def test_delivery_disconnect_resume_eof_and_cancel_late_final(self):
        b = Builder(); b.start_delivery()
        b.apply('observe_delivery', dict(row=b.delivery(state='partial')))
        b.apply('delivery_control', dict(row=b.control('disconnect')))
        self.assertTrue(b.m.delivery_status()['paused'])
        b.apply('resume_delivery', dict(attempt=b.m._delivery, previous=b.m._receipts[-1], cursor=1))
        b.apply('observe_delivery', dict(row=b.delivery(state='final')))
        b.apply('delivery_control', dict(row=b.control('disconnect')))
        b.apply('resume_delivery', dict(attempt=b.m._delivery, previous=b.m._receipts[-1], cursor=2), capacity=0)
        self.assertIsNotNone(b.close_delivery())
        other = Builder(); other.start_delivery()
        other.apply('delivery_control', dict(row=other.control('cancel')))
        other.apply('observe_delivery', dict(row=other.delivery(state='partial')))
        other.apply('observe_delivery', dict(row=other.delivery(state='final')))
        self.assertTrue(other.m.delivery_status()['cancelled'])
        self.reject(other, other.envelope('close_delivery', dict(attempt=other.m._delivery,
            previous=other.m._receipts[-1], cursor=2)), 'semantic:delivery-blocked')

    def test_delivery_capacity_backpressure_and_cleanup_failure(self):
        b = Builder()
        self.reject(b, b.envelope('start_delivery', dict(eligibility=b.eligibility), capacity=0),
                    'semantic:capacity-exhausted')
        self.reject(b, b.envelope('start_delivery', dict(eligibility=b.eligibility), backpressure=True),
                    'semantic:backpressure')
        b.start_delivery()
        b.apply('delivery_control', dict(row=b.control('cleanup_failed')))
        self.reject(b, b.envelope('resume_delivery', dict(attempt=b.m._delivery, previous=None, cursor=0)),
                    'semantic:delivery-blocked')
        b.apply('delivery_control', dict(row=b.control('cleanup_succeeded')))
        b.apply('resume_delivery', dict(attempt=b.m._delivery, previous=None, cursor=0))
        self.assertFalse(b.m.delivery_status()['cleanup_failed'])

    def test_delivery_negative_guard_keeps_progress_but_blocks_close(self):
        b = Builder(); b.start_delivery()
        attempt_predicates = b.m.resolve(b.m._delivery, 'delivery-attempt')['predicates']
        for state in ('partial', 'final'):
            e = b.envelope('observe_delivery', dict(row=b.delivery(state=state)), allowed={'lease': False})
            b.m.apply(e)
            receipt = b.m.resolve(b.m._receipts[-1], 'delivery-receipt')
            self.assertEqual(receipt['predicates'], [row['ref'] for row in e['guards']])
            self.assertEqual(receipt['attempt_predicates'], attempt_predicates)
        self.assertEqual(len(b.m.delivery_status()['receipts']), 2)
        self.reject(b, b.envelope('close_delivery', dict(attempt=b.m._delivery,
            previous=b.m._receipts[-1], cursor=2), allowed={'lease': False}), 'semantic:predicate-denied')

    def test_delivery_late_overlap_invalidates_closed_receipt(self):
        b = Builder(); b.start_delivery()
        first = b.delivery(state='partial', sequence='1')
        b.apply('observe_delivery', dict(row=first))
        b.apply('observe_delivery', dict(row=b.delivery(state='final', sequence='2')))
        final = b.close_delivery()
        self.assertTrue(b.m.delivery_status()['closure_current'])
        overlap = b.delivery(state='partial', index=0, sequence='1', content_hex='00')
        b.apply('observe_delivery', dict(row=overlap))
        self.assertEqual(b.m.delivery_status()['final'], final)
        self.assertFalse(b.m.delivery_status()['closure_current'])

    def test_migration_unknown_then_handoff_and_recovery_candidate(self):
        b = Builder(); unknown = b.begin_migration()
        self.assertEqual(b.m.resolve(unknown, 'provider-migration')['outcome'], 'unknown')
        with self.assertRaises(v.Rejection): b.m.route(b.cfg['source_fence'])
        with self.assertRaises(v.Rejection): b.m.recovery_input(unknown)
        b.migration_evidence()
        decision = b.reconcile()
        self.assertEqual(b.m.resolve(decision, 'provider-migration')['outcome'], 'succeeded')
        with self.assertRaises(v.Rejection): b.m.route(b.cfg['source_fence'])
        self.assertTrue(b.m.route(b.cfg['target_fence'])['route_predicate_conformant'])
        recovery = b.m.recovery_input(decision)
        self.assertTrue(recovery['recovery_input_candidate'])
        self.assertFalse(recovery['bp01_recovery'])

    def test_migration_handoff_stale_or_wrong_target_fails_atomically(self):
        b = Builder(); b.begin_migration(); b.migration_evidence()
        wrong = b.handoff(target_fence=b.cfg['source_fence'])
        self.reject(b, b.envelope('reconcile_migration', dict(observations=b.m._migration_observations[:],
            outcome='succeeded', handoff=wrong), fence=b.cfg['target_fence']), 'semantic:handoff-binding')
        self.reject(b, b.envelope('reconcile_migration', dict(observations=b.m._migration_observations[:],
            outcome='succeeded', handoff=b.handoff()), fence=b.cfg['source_fence']), 'semantic:migration-target-fence')

    def test_migration_source_fence_and_observation_mismatch(self):
        b = Builder()
        self.reject(b, b.envelope('begin_migration', {}, fence=b.cfg['target_fence']),
                    'semantic:migration-source-fence')
        b.begin_migration()
        wrong = b.migration_observation(target_provider=b.cfg['dispatch']['provider'])
        self.reject(b, b.envelope('observe_migration', dict(row=wrong)),
                    'semantic:migration-observation-binding')

    def test_migration_late_cut_requires_new_explicit_reconciliation(self):
        b = Builder(); b.begin_migration(); b.migration_evidence()
        first = b.reconcile()
        b.apply('observe_migration', dict(row=b.migration_observation('failed', sequence='9')),
                fence=b.cfg['target_fence'])
        self.assertNotEqual(first, b.m._migration_observations[-1])
        self.reject(b, b.envelope('reconcile_migration', dict(observations=b.m._migration_observations[:-1],
            outcome='unknown', handoff=None), fence=b.cfg['target_fence']), 'semantic:migration-cut')
        second = b.reconcile('unknown', fence=b.cfg['target_fence'])
        self.assertNotEqual(first, second)
        self.assertEqual(b.m.resolve(second, 'provider-migration')['outcome'], 'unknown')
        with self.assertRaises(v.Rejection): b.m.route(b.cfg['target_fence'])

    def test_migration_negative_guards_cannot_open_route(self):
        b = Builder()
        self.reject(b, b.envelope('begin_migration', {}, allowed={'authorization': False}),
                    'semantic:predicate-denied')
        b.begin_migration()
        b.apply('observe_migration', dict(row=b.migration_observation('unknown')),
                allowed={'authorization': False})
        self.assertEqual(len(b.m._migration_observations), 1)
        with self.assertRaises(v.Rejection): b.m.route(b.cfg['target_fence'])

    def test_migration_late_conflict_invalidates_route_and_recovery(self):
        b = Builder(); b.begin_migration(); b.migration_evidence()
        decision = b.reconcile()
        b.apply('observe_migration', dict(row=b.migration_observation('failed', sequence='9')),
                fence=b.cfg['target_fence'])
        with self.assertRaises(v.Rejection): b.m.route(b.cfg['target_fence'])
        with self.assertRaises(v.Rejection): b.m.recovery_input(decision)
        with self.assertRaises(v.Rejection): b.m.route(b.cfg['source_fence'])

    def test_migration_missing_cut_and_result_not_observed(self):
        b = Builder(); b.begin_migration()
        self.reject(b, b.envelope('reconcile_migration', dict(observations=[], outcome='unknown', handoff=None),
            fence=b.cfg['target_fence']))
        b.migration_evidence('failed')
        self.reject(b, b.envelope('reconcile_migration', dict(observations=b.m._migration_observations[:],
            outcome='succeeded', handoff=b.handoff()), fence=b.cfg['target_fence']), 'semantic:migration-result')

    def test_expected_cas_stale_guards_and_ref_rebind(self):
        b = Builder(); b.apply('begin_migration', {})
        self.reject(b, b.envelope('observe_migration', dict(row=b.migration_observation()), expected=None),
                    'semantic:expected-current')
        e = b.envelope('observe_migration', dict(row=b.migration_observation()))
        for row in e['guards']:
            row['ref']['revision'] = '1'
            row['ref']['digest'] = c.record('convergence-guard', row['ref']['id'], row['payload'], '1')['ref']['digest']
        e['payload_digest'] = v.payload_digest(b.m.config_digest, e['request'], e['guards'])
        self.reject(b, e)

    def test_before_after_commit_replay_and_history_recovery(self):
        b = Builder(); e = b.envelope('begin_migration', {})
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.SimulatedCrash) as cm: b.m.apply(e, fail_at='before_commit')
        self.assertFalse(cm.exception.committed)
        self.assertEqual(before, b.m._view())
        with self.assertRaises(v.SimulatedCrash) as cm: b.m.apply(e, fail_at='after_commit')
        self.assertTrue(cm.exception.committed)
        replay = b.m.apply(e)
        self.assertEqual(replay['output'], b.m._migration)
        recovered = v.Model(b.cfg, b.m.history())
        self.assertEqual(recovered.snapshot(), b.m.snapshot())
        with self.assertRaises(v.Rejection): v.Model(b.cfg, b.m.history() + [e])

    def test_live_index_corruption_and_history_omission_rejected(self):
        b = Builder(); b.begin_migration(); b.migration_evidence('unknown'); history = b.m.history()
        b.m._sources[('forged',)] = []
        with self.assertRaises(v.Rejection): b.m.history()
        with self.assertRaises(v.Rejection): b.m.apply(b.envelope('observe_migration',
            dict(row=b.migration_observation())))
        self.assertEqual(len(history), 2)
        with self.assertRaises(v.Rejection): v.Model(b.cfg, history[1:])

    def test_schema_payload_guard_and_idempotency_conflict(self):
        b = Builder(); e = b.envelope('begin_migration', {})
        bad = copy.deepcopy(e); bad['payload_digest'] = c.digest('wrong')
        self.reject(b, bad, 'semantic:payload-digest')
        bad = copy.deepcopy(e); bad['guards'][0]['payload']['allowed'] = False
        self.reject(b, bad)
        b.m.apply(e)
        conflict = b.envelope('observe_migration', dict(row=b.migration_observation()),
                              idempotency=e['request']['idempotency'])
        self.reject(b, conflict, 'semantic:idempotency-conflict')

    def test_bad_guard_role_and_config_reference_rebind(self):
        b = Builder(); e = b.envelope('begin_migration', {})
        bad = copy.deepcopy(e); bad['guards'][1]['payload']['role'] = 'handling'
        self.reject(b, bad)
        conflicting = copy.deepcopy(b.cfg)
        conflicting['target_provider'] = copy.deepcopy(conflicting['dispatch']['provider'])
        conflicting['target_provider']['digest'] = c.digest('alternate')
        with self.assertRaises(v.Rejection): v.Model(conflicting, b.m.history())


    def test_progress_is_not_a_range_receipt_and_reordering_blocks_closure(self):
        b = Builder(); b.start_delivery()
        b.apply('observe_delivery', dict(row=b.delivery(state='progress')))
        self.assertEqual(b.m.delivery_status()['receipts'], [])
        b.apply('observe_delivery', dict(row=b.delivery(state='final', index=1, cursor=1)))
        self.assertTrue(b.m.delivery_status()['conflict'])
        self.assertEqual(len(b.m._delivery_observations), 2)
        self.reject(b, b.envelope('close_delivery', dict(attempt=b.m._delivery, previous=None, cursor=0)),
                    'semantic:delivery-blocked')

    def test_failed_unknown_migration_results_never_supply_target_recovery(self):
        for outcome in ('failed', 'unknown'):
            with self.subTest(outcome=outcome):
                b = Builder(); b.begin_migration(); b.migration_evidence(outcome)
                decision = b.reconcile(outcome, fence=b.cfg['source_fence'])
                self.assertEqual(b.m.resolve(decision)['outcome'], outcome)
                for fence in (b.cfg['source_fence'], b.cfg['target_fence']):
                    with self.assertRaises(v.Rejection): b.m.route(fence)
                with self.assertRaises(v.Rejection): b.m.recovery_input(decision)

    def test_handling_precedes_authorization_and_denial_cannot_be_overridden(self):
        b = Builder()
        self.reject(b, b.envelope('start_delivery', dict(eligibility=b.eligibility),
                    allowed={'handling': False}), 'semantic:predicate-denied')
        e = b.envelope('begin_migration', {})
        old = e['guards'][1]; body = dict(old['payload'], upstream=[])
        e['guards'][1] = c.record('convergence-guard', old['ref']['id'], body, old['ref']['revision'])
        e['payload_digest'] = v.payload_digest(b.m.config_digest, e['request'], e['guards'])
        self.reject(b, e, 'semantic:handling-direction')

    def test_complete_combined_history_and_typed_fence_cache_integrity(self):
        b = Builder(); attempt = b.begin_dispatch()
        b.apply('observe_provider', dict(row=b.provider(attempt)))
        b.start_delivery()
        for state in ('partial', 'final'): b.apply('observe_delivery', dict(row=b.delivery(state=state)))
        b.close_delivery(); b.begin_migration(); b.migration_evidence(); decision = b.reconcile()
        restored = v.Model(b.cfg, b.m.history())
        self.assertEqual(restored.snapshot(), b.m.snapshot())
        self.assertTrue(restored.delivery_status()['closure_current'])
        self.assertTrue(restored.recovery_input(decision)['recovery_input_candidate'])
        fresh = Builder(); fresh.begin_migration()
        fresh.m._fence = (True, fresh.cfg['source_fence']['token'])
        with self.assertRaises(v.Rejection): fresh.m.snapshot()

    def test_actual_ct32_commit_response_loss_keeps_provider_owner_unchanged(self):
        b = Builder(); attempt = b.begin_dispatch()
        ref = b.apply('observe_provider', dict(row=b.provider(attempt)))['output']
        evidence = b.m.dispatch_observation(b.db.m, ref)
        e = b.db.envelope('observe', evidence=evidence)
        before = b.m.snapshot()
        with self.assertRaises(v.d.SimulatedCrash) as caught:
            b.m.dispatch(b.db.m, e, ref, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        committed = b.db.m.snapshot()
        b.m.dispatch(b.db.m, e, ref)
        self.assertEqual(b.db.m.snapshot(), committed)
        self.assertEqual(b.m.snapshot(), before)


def run_cases():
    path = v.ROOT / 'fixtures/cases.json'
    cases = json.loads(path.read_text())['cases']
    suite = ConvergenceTests()
    methods = sorted(name for name in dir(ConvergenceTests) if name.startswith('test_'))
    assert cases == methods
    ConvergenceTests.setUpClass()
    for method in methods: getattr(suite, method)()
    return dict(scenarios=len(cases), fixture_conformant=True, **v.NO_GRANTS)


if __name__ == '__main__':
    unittest.main()
