"""CT36 finite event stream and operational convergence contract tests."""
import copy
import json
import sys
import unittest

import validate_operability as v

c = v.c
sys.modules['validate_capacity'] = v.cap
ct35 = v.launcher.load_checked(
    '_ct36_capacity_fixtures',
    v.ROOT.parent / 'capacity_v1/tests/test_capacity_contract.py',
    'aa67c86f936bc85648764139e5d85f0cf86be1de7cd2356c744a46c47a7ddf81')
sys.modules['validate_resource_lifecycle'] = v.resource
ct33 = v.launcher.load_checked(
    '_ct36_resource_fixtures',
    v.ROOT.parent / 'resource_lifecycle_v1/tests/test_resource_lifecycle_contract.py',
    '60c95289e71b0d19b16bc687d002c01d401cc84d48b9066364881ed1beec8bec')


def ext(kind, name):
    return dict(kind=kind, id=name, revision='1', digest=c.digest([kind, name]))


class Builder:
    def __init__(self, *, streams=1, kind='restore', replay=True, capacity=None, affected=1):
        self.capacity = capacity or ct35.Builder(slots=streams, cross_tenant=streams > 1)
        self.seq = 0
        self.auth_revision = dict(events=0, operation=0)
        self.fence_revision = 0
        dc = self.capacity.requests[0]['dispatch']
        operation = dict(identity=ext('platform-technical-operation', 'one'), kind=kind,
            source=ext('artifact-revision', 'old'), target=ext('artifact-revision', 'new'),
            region=ext('region', 'one'), failure_domain=ext('failure-domain', 'one'),
            affected=[dict(authority='BP02-Artifact', subject=ext('artifact', 'one'),
                           source=ext('artifact-revision', 'old'), target=ext('artifact-revision', 'new'))],
            preconditions=[ext('operation-precondition', 'source-current')], purpose='restore exact revision')
        if affected == 2:
            operation['affected'].append(dict(authority='BP04-Capacity',
                subject=ext('capacity-reservation', 'one'),
                source=ext('capacity-reservation', 'old'),
                target=ext('capacity-reservation', 'new')))
        resource = ct33.config(dc)
        resource['subject'] = copy.deepcopy(operation['identity'])
        resource['payload_digest'] = c.digest(operation)
        resource['purpose'] = operation['purpose']
        sc = []
        for i in range(streams):
            sc.append(dict(ref=ext('platform-event-stream', str(i)), slot=i,
                scope=copy.deepcopy(self.capacity.requests[i]['dispatch']['scope']),
                projection=ext('event-projection', str(i)),
                retention=c.record('event-retention-policy', 'retention-' + str(i),
                    dict(issuer=v.OWNER, replay=replay, mode='explicit-logical-retention')),
                consumer=ext('event-consumer', str(i))))
        self.cfg = dict(capacity=copy.deepcopy(self.capacity.cfg), streams=sc,
                        operation=operation, resource=resource)
        self.m = v.Model(self.cfg)
        self.resource = ct33.Builder(resource).activated()

    def envelope(self, action, data, *, expected='current', idempotency=None,
                 outcome='authorized', fence_allowed=True, proof=None):
        self.seq += 1
        q = dict(action=action, expected=self.m._head if expected == 'current' else expected,
                 idempotency=idempotency or 'ct36-command-' + str(self.seq), data=copy.deepcopy(data))
        area = v.domain(q)
        self.auth_revision[area] += 1
        auth = c.record('operability-authorization', v.authorization_id(self.m.config_digest, q),
            dict(issuer='BP03-Authorization', config=self.m.config_digest, domain=area,
                 command=v.command_digest(self.m.config_digest, q), outcome=outcome),
            str(self.auth_revision[area]))
        fence = None
        if area == 'operation':
            self.fence_revision += 1
            pr = self.resource.m.proof() if proof is None else proof
            fence = v.Model.fence_guard(self.m, self.resource.m, q, str(self.fence_revision), pr)
            if not fence_allowed:
                body = copy.deepcopy(fence['payload']); body['allowed'] = False
                fence = c.record('operability-fence', fence['ref']['id'], body, fence['ref']['revision'])
        return dict(request=q, authorization=auth, fence=fence,
                    payload_digest=v.payload_digest(self.m.config_digest, q, auth, fence))

    def apply(self, action, data, *, directed=False, **kw):
        e = self.envelope(action, data, **kw)
        if directed and v.domain(e['request']) == 'operation':
            return self.m.apply_operational(self.resource.m, e, e['fence']['payload']['proof'])
        return self.m.apply(e)

    def append(self, slot=0, fact=None, *, directed=True):
        if fact is None:
            self.capacity.apply(slot, 'submit')
            ref = self.capacity.m._requests[slot]
            fact = copy.deepcopy(self.capacity.m._records[c.key(ref)])
        data = dict(stream=slot, source_cut=self.capacity.m._head, fact=fact)
        e = self.envelope('append', data)
        return self.m.append_capacity(self.capacity.m, e) if directed else self.m.apply(e)

    def read(self, slot=0, seq=1, *, action='read', **kw):
        s = self.cfg['streams'][slot]
        events = self.m._events[slot]
        ref = events[seq-1] if seq <= len(events) else None
        data = dict(stream=slot, sequence=seq, event=ref,
            source_cut=self.m.resolve(ref)['source_cut'] if ref else None,
            projection=s['projection'], policy=s['retention']['ref'],
            retention=self.m._retentions[slot], consumer=s['consumer'],
            expected_cursor=self.m._cursors[slot])
        return self.apply(action, data, **kw)

    def begin(self, *, result='satisfied', directed=True, **kw):
        row = c.record('operability-preconditions', 'preconditions-' + str(self.seq + 1),
            dict(issuer=v.OWNER, config=self.m.config_digest,
                 preconditions=self.cfg['operation']['preconditions'], outcome=result,
                 expected=self.m._head))
        return self.apply('begin', dict(preconditions=row), directed=directed, **kw)

    def observe(self, kind='tool_exit', outcome='succeeded', *, exit_code=0, authorization='authorized', **kw):
        row = c.record('operability-observation', 'observation-' + str(self.seq + 1),
            dict(issuer='protected-operability-runtime', config=self.m.config_digest,
                 operation=self.m._operation, source='fixture-runtime', sequence=self.seq + 1,
                 kind=kind, outcome=outcome, exit_code=exit_code if kind == 'tool_exit' else None,
                 raw_digest=c.digest(['raw-observation', self.seq + 1, kind, outcome])))
        return self.apply('observe_operation', dict(row=row), outcome=authorization, **kw)

    def checkpoint(self):
        data = dict(expected=self.m._operation_head,
            previous=self.m._checkpoints[-1] if self.m._checkpoints else None,
            marker=ext('checkpoint-artifact', str(self.seq + 1)))
        return self.apply('checkpoint', data, directed=True)

    def reconcile(self, outcomes=('succeeded',), *, directed=True, **kw):
        rows = []
        for i, (boundary, outcome) in enumerate(zip(self.cfg['operation']['affected'], outcomes)):
            rows.append(c.record('operability-authority-result', 'result-' + str(self.seq + 1) + '-' + str(i),
                dict(issuer=boundary['authority'], config=self.m.config_digest,
                     operation=self.m._operation, expected=self.m._operation_head,
                     boundary=boundary, observations=self.m._observations[:],
                     checkpoints=self.m._checkpoints[:], fence=self.resource.m.proof(), outcome=outcome)))
        return self.apply('reconcile_operation', dict(expected=self.m._operation_head,
            observations=self.m._observations[:], checkpoints=self.m._checkpoints[:], results=rows),
            directed=directed, **kw)


class OperabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): v.check_source()

    def reject(self, b, e, code=None, *, directed=False):
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.Rejection) as caught:
            if directed:
                b.m.apply_operational(b.resource.m, e, e['fence']['payload']['proof'])
            else:
                b.m.apply(e)
        if code: self.assertEqual(caught.exception.code, code)
        self.assertEqual(b.m._view(), before)

    def test_actual_capacity_source_and_consumer(self):
        b = Builder()
        b.capacity.apply(0, 'submit')
        source_before = b.capacity.m.snapshot()
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        event = b.append(fact=fact)['output']
        self.assertEqual(source_before, b.capacity.m.snapshot())
        payload = b.m.resolve(event)
        self.assertEqual(payload['source'], b.capacity.m._requests[0])
        self.assertEqual(payload['source_cut'], b.capacity.m._head)
        self.assertEqual(payload['payload_digest'], c.digest(payload['payload']))
        first_command = b.m.history()[0]['request']
        self.assertEqual(payload['idempotency'], first_command['idempotency'])
        self.assertEqual(payload['command'], v.command_digest(b.m.config_digest, first_command))
        result = b.read()
        self.assertEqual(b.m.resolve(result['output'])['outcome'], 'consumed')
        consumed = b.m.resolve(result['output'])
        second_command = b.m.history()[1]['request']
        self.assertEqual(consumed['idempotency'], second_command['idempotency'])
        self.assertEqual(consumed['command'], v.command_digest(b.m.config_digest, second_command))
        self.assertEqual(b.m.stream_status(0)['cursor'], 1)
        self.assertEqual({k: result[k] for k in v.NO_GRANTS}, v.NO_GRANTS)

    def test_actual_resource_complete_operation(self):
        b = Builder()
        b.begin()
        b.observe()
        b.checkpoint()
        b.reconcile()
        self.assertFalse(b.m.operation_status()['blocked'])
        result = b.m.consume_operation(b.resource.m, b.resource.m.proof())
        self.assertTrue(result['operability_predicate_conformant'])
        self.assertEqual({k: result[k] for k in v.NO_GRANTS}, v.NO_GRANTS)

    def test_stream_local_sequences_across_two_tenants(self):
        b = Builder(streams=2)
        second = b.append(1)['output']
        first = b.append(0)['output']
        self.assertEqual(b.m.resolve(second)['sequence'], 1)
        self.assertEqual(b.m.resolve(first)['sequence'], 1)
        self.assertNotEqual(b.m.resolve(first)['scope'], b.m.resolve(second)['scope'])
        b.read(1)
        self.assertEqual(b.m.stream_status(0)['cursor'], 0)
        self.assertEqual(b.m.stream_status(1)['cursor'], 1)

    def test_source_drift_blocks_directed_append_without_mutation(self):
        b = Builder(); b.capacity.apply(0, 'submit')
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        old = b.envelope('append', dict(stream=0, source_cut=b.capacity.m._head, fact=fact))
        b.capacity.apply(0, 'admit')
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.Rejection) as caught: b.m.append_capacity(b.capacity.m, old)
        self.assertEqual(caught.exception.code, 'source-current')
        self.assertEqual(b.m._view(), before)
        fresh = b.envelope('append', dict(stream=0, source_cut=b.capacity.m._head, fact=fact))
        b.m.append_capacity(b.capacity.m, fresh)

    def test_cross_stream_source_slot_is_rejected(self):
        b = Builder(streams=2); b.capacity.apply(0, 'submit')
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        e = b.envelope('append', dict(stream=1, source_cut=b.capacity.m._head, fact=fact))
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.Rejection) as caught: b.m.append_capacity(b.capacity.m, e)
        self.assertEqual(caught.exception.code, 'source-binding')
        self.assertEqual(b.m._view(), before)

    def test_same_fact_deduplicates_without_second_stream_event(self):
        b = Builder(); b.capacity.apply(0, 'submit')
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        first = b.append(fact=fact)['output']
        second = b.append(fact=fact)['output']
        self.assertEqual(first, second)
        self.assertEqual(len(b.m.stream_status(0)['events']), 1)
        self.assertEqual(b.m.resolve(second)['idempotency'], b.m.history()[0]['request']['idempotency'])

    def test_new_cut_cannot_reproject_same_fact(self):
        b = Builder(); b.append()
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        b.capacity.apply(0, 'admit')
        e = b.envelope('append', dict(stream=0, source_cut=b.capacity.m._head, fact=fact))
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.Rejection) as caught: b.m.append_capacity(b.capacity.m, e)
        self.assertEqual(caught.exception.code, 'source-event-conflict')
        self.assertEqual(b.m._view(), before)

    def test_gap_and_missing_do_not_advance_cursor(self):
        b = Builder(); b.append()
        admitted = b.capacity.apply(0, 'admit')['output']
        fact = copy.deepcopy(b.capacity.m._records[c.key(admitted)])
        b.append(fact=fact)
        gap = b.read(seq=2)['output']
        self.assertEqual(b.m.resolve(gap)['outcome'], 'gap')
        self.assertEqual(b.m.resolve(gap)['gaps'], [dict(sequence=1, reason='retained')])
        self.assertEqual(b.m.stream_status(0)['cursor'], 0)
        consumed = b.read()['output']; self.assertEqual(b.m.resolve(consumed)['outcome'], 'consumed')
        second = b.read(seq=2)['output']; self.assertEqual(b.m.resolve(second)['outcome'], 'consumed')
        missing = b.read(seq=3)['output']
        self.assertEqual(b.m.resolve(missing)['outcome'], 'missing')
        self.assertEqual(b.m.stream_status(0)['cursor'], 2)

    def test_duplicate_and_explicit_replay_outcomes(self):
        b = Builder(); b.append(); b.read()
        duplicate = b.read()['output']
        replay = b.read(action='replay')['output']
        self.assertEqual(b.m.resolve(duplicate)['outcome'], 'duplicate')
        self.assertEqual(b.m.resolve(replay)['outcome'], 'duplicate')
        self.assertEqual(b.m.stream_status(0)['cursor'], 1)

    def test_replay_policy_denial_keeps_cursor(self):
        b = Builder(replay=False); b.append()
        row = b.read(action='replay')['output']
        self.assertEqual(b.m.resolve(row)['outcome'], 'replay_denied')
        self.assertEqual(b.m.stream_status(0)['cursor'], 0)

    def test_compaction_and_retention_loss_are_explicit(self):
        for mode in ('compacted', 'retention_lost'):
            with self.subTest(mode=mode):
                b = Builder(); b.append()
                policy = b.cfg['streams'][0]['retention']['ref']
                b.apply('retire', dict(stream=0, through=1, mode=mode, policy=policy, expected=None))
                row = b.read()['output']
                self.assertEqual(b.m.resolve(row)['outcome'], mode)
                self.assertEqual(b.m.stream_status(0)['cursor'], 0)
                self.assertEqual(len(b.m.stream_status(0)['events']), 1)

    def test_retiring_consumed_event_records_loss_without_deleting_fact(self):
        b = Builder(); b.append(); b.read()
        policy = b.cfg['streams'][0]['retention']['ref']
        b.apply('retire', dict(stream=0, through=1, mode='retention_lost', policy=policy, expected=None))
        row = b.read()['output']
        self.assertEqual(b.m.resolve(row)['outcome'], 'retention_lost')
        self.assertEqual(b.m.stream_status(0)['cursor'], 1)
        self.assertEqual(len(b.m.stream_status(0)['events']), 1)

    def test_stale_cursor_projection_or_policy_cannot_advance(self):
        b = Builder(); b.append(); e = b.envelope('read', dict(stream=0, sequence=1,
            event=b.m._events[0][0], source_cut=b.m.resolve(b.m._events[0][0])['source_cut'],
            projection=b.cfg['streams'][0]['projection'], policy=b.cfg['streams'][0]['retention']['ref'],
            retention=None, consumer=b.cfg['streams'][0]['consumer'], expected_cursor=0))
        b.read()
        self.reject(b, e, 'expected-current')
        for key, value in [('projection', ext('event-projection', 'other')),
                           ('policy', ext('event-retention-policy', 'other')),
                           ('consumer', ext('event-consumer', 'other'))]:
            data = copy.deepcopy(e['request']['data']); data['expected_cursor'] = 1; data[key] = value
            self.reject(b, b.envelope('read', data), 'consumer-binding')
        data = copy.deepcopy(e['request']['data']); data['expected_cursor'] = 0
        self.reject(b, b.envelope('read', data), 'cursor-or-retention-stale')
        data['expected_cursor'] = 1; data['retention'] = ext('event-retention', 'other')
        self.reject(b, b.envelope('read', data), 'cursor-or-retention-stale')
        data['retention'] = None; data['event'] = ext('platform-event', 'forged')
        self.reject(b, b.envelope('read', data), 'event-cursor-binding')

    def test_operation_requires_satisfied_preconditions(self):
        for outcome in ('failed', 'unknown'):
            with self.subTest(outcome=outcome):
                b = Builder(); e = b.envelope('begin', dict(preconditions=c.record(
                    'operability-preconditions', 'negative', dict(issuer=v.OWNER,
                    config=b.m.config_digest, preconditions=b.cfg['operation']['preconditions'],
                    outcome=outcome, expected=None))))
                self.reject(b, e, 'preconditions-unmet', directed=True)
                b.begin()

    def test_tool_exit_success_is_not_authority_convergence(self):
        b = Builder(); b.begin(); b.observe()
        self.assertTrue(b.m.operation_status()['blocked'])
        with self.assertRaises(v.Rejection) as caught:
            b.m.consume_operation(b.resource.m, b.resource.m.proof())
        self.assertEqual(caught.exception.code, 'operation-unconverged')

    def test_partial_restore_and_failed_migration_remain_blocked(self):
        for kind, outcome in [('restore', 'unknown'), ('data_migration', 'failed')]:
            with self.subTest(kind=kind, outcome=outcome):
                b = Builder(kind=kind, affected=2)
                b.begin(); b.observe(); b.checkpoint(); b.reconcile(('succeeded', outcome))
                self.assertEqual(b.m.operation_status()['state'], outcome)
                self.assertEqual(len(b.m.resolve(b.m._operation_head)['results']), 2)
                self.assertTrue(b.m.operation_status()['blocked'])
                with self.assertRaises(v.Rejection):
                    b.m.consume_operation(b.resource.m, b.resource.m.proof())

    def test_late_observation_invalidates_success_until_full_reconciliation(self):
        b = Builder(); b.begin(); b.observe(); b.checkpoint(); b.reconcile()
        b.observe(kind='health', outcome='unknown')
        self.assertTrue(b.m.operation_status()['blocked'])
        with self.assertRaises(v.Rejection): b.m.consume_operation(b.resource.m, b.resource.m.proof())
        b.reconcile()
        self.assertFalse(b.m.operation_status()['blocked'])

    def test_all_declared_operation_kinds_are_bounded_predicates(self):
        for kind in ('backup','restore','upgrade','configuration_rotation','secret_rotation',
                     'schema_migration','data_migration','drain','rollback','failure_domain_recovery'):
            with self.subTest(kind=kind):
                b = Builder(kind=kind); b.begin(); b.observe(); b.checkpoint(); b.reconcile()
                self.assertFalse(b.m.operation_status()['blocked'])
                self.assertTrue(b.m.consume_operation(b.resource.m,b.resource.m.proof())['operability_predicate_conformant'])

    def test_negative_authorization_cannot_start_or_checkpoint(self):
        b = Builder()
        row = c.record('operability-preconditions', 'preconditions-negative-auth',
            dict(issuer=v.OWNER, config=b.m.config_digest,
                 preconditions=b.cfg['operation']['preconditions'], outcome='satisfied', expected=None))
        e = b.envelope('begin', dict(preconditions=row), outcome='denied')
        self.reject(b, e, 'predicate-denied', directed=True)
        b.begin(); b.observe()
        e = b.envelope('checkpoint', dict(expected=b.m._operation_head, previous=None,
            marker=ext('checkpoint-artifact', 'one')), outcome='denied')
        self.reject(b, e, 'predicate-denied', directed=True)

    def test_negative_fence_cannot_start(self):
        b = Builder()
        row = c.record('operability-preconditions', 'preconditions-negative-fence',
            dict(issuer=v.OWNER, config=b.m.config_digest,
                 preconditions=b.cfg['operation']['preconditions'], outcome='satisfied', expected=None))
        e = b.envelope('begin', dict(preconditions=row), fence_allowed=False)
        self.reject(b, e, 'predicate-denied')
        b.begin()

    def test_late_negative_authorization_observation_does_not_grant_reuse(self):
        b = Builder(); b.begin(); b.observe(); b.checkpoint(); b.reconcile()
        b.observe(kind='health', outcome='unknown', authorization='denied')
        self.assertTrue(b.m.operation_status()['blocked'])
        with self.assertRaises(v.Rejection): b.m.consume_operation(b.resource.m, b.resource.m.proof())

    def test_actual_ct33_renew_and_revoke_invalidate_old_proof(self):
        for action in ('renew', 'revoke'):
            with self.subTest(action=action):
                b = Builder(); b.begin(); b.observe(); b.checkpoint(); b.reconcile()
                old = b.resource.m.proof()
                b.resource.apply(action)
                with self.assertRaises(v.resource.Rejection) as caught:
                    b.m.consume_operation(b.resource.m, old)
                self.assertEqual(caught.exception.code, 'stale-lease-proof')
                self.assertFalse(b.m.operation_status()['blocked'])
                with self.assertRaises((v.Rejection, v.resource.Rejection)) as caught:
                    b.m.consume_operation(b.resource.m, b.resource.m.proof())
                self.assertEqual(caught.exception.code,
                    'operation-fence-stale' if action == 'renew' else 'lease-not-positive')
                if action == 'renew':
                    b.reconcile()
                    self.assertTrue(b.m.consume_operation(b.resource.m,b.resource.m.proof())['operability_predicate_conformant'])

    def test_actual_ct33_stale_proof_cannot_enter_operation_adapter(self):
        b = Builder(); e = b.envelope('begin', dict(preconditions=c.record(
            'operability-preconditions', 'old-lease-preconditions',
            dict(issuer=v.OWNER, config=b.m.config_digest,
                 preconditions=b.cfg['operation']['preconditions'], outcome='satisfied', expected=None))))
        old = b.resource.m.proof(); b.resource.apply('renew')
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.resource.Rejection) as caught:
            b.m.apply_operational(b.resource.m, e, old)
        self.assertEqual(caught.exception.code, 'stale-lease-proof')
        self.assertEqual(b.m._view(), before)
        b.begin()

    def test_missing_authority_result_or_stale_cut_cannot_close(self):
        b = Builder(affected=2); b.begin(); b.observe(); b.checkpoint()
        boundary = b.cfg['operation']['affected'][0]
        one = c.record('operability-authority-result', 'only-one', dict(
            issuer=boundary['authority'], config=b.m.config_digest, operation=b.m._operation,
            expected=b.m._operation_head, boundary=boundary,
            observations=b.m._observations[:], checkpoints=b.m._checkpoints[:],
            fence=b.resource.m.proof(), outcome='succeeded'))
        e = b.envelope('reconcile_operation', dict(expected=b.m._operation_head,
            observations=b.m._observations[:], checkpoints=b.m._checkpoints[:], results=[one]))
        self.reject(b, e, 'result-closure', directed=True)
        b.reconcile(('succeeded','succeeded')); b.observe(kind='health', outcome='unknown')
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.Rejection): b.m.apply_operational(b.resource.m, e, e['fence']['payload']['proof'])
        self.assertEqual(b.m._view(), before)

    def test_fresh_head_with_stale_authority_cut_or_wrong_issuer_rejected(self):
        b = Builder(); b.begin(); b.observe(); b.checkpoint(); b.reconcile()
        old_observations = b.m._observations[:]
        b.observe(kind='health', outcome='unknown')
        boundary = b.cfg['operation']['affected'][0]
        for change in ('old-cut', 'wrong-issuer'):
            with self.subTest(change=change):
                body = dict(issuer=boundary['authority'], config=b.m.config_digest,
                    operation=b.m._operation, expected=b.m._operation_head, boundary=boundary,
                    observations=b.m._observations[:], checkpoints=b.m._checkpoints[:],
                    fence=b.resource.m.proof(), outcome='succeeded')
                if change == 'old-cut': body['observations'] = old_observations
                else: body['issuer'] = 'protected-tool-runtime'
                row = c.record('operability-authority-result', 'fresh-' + change, body)
                e = b.envelope('reconcile_operation', dict(expected=b.m._operation_head,
                    observations=b.m._observations[:], checkpoints=b.m._checkpoints[:], results=[row]))
                self.reject(b,e,'authority-result-binding',directed=True)
        b.reconcile()

    def test_multiple_authorities_require_every_current_result(self):
        b = Builder(affected=2)
        b.begin(); b.observe(); b.checkpoint()
        b.reconcile(('succeeded', 'unknown'))
        self.assertEqual(b.m.operation_status()['state'], 'unknown')
        self.assertEqual(len(b.m.resolve(b.m._operation_head)['results']), 2)
        self.assertTrue(b.m.operation_status()['blocked'])

    def test_expected_head_cas_and_exact_idempotent_replay(self):
        b = Builder(); b.capacity.apply(0,'submit')
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        e = b.envelope('append', dict(stream=0,source_cut=b.capacity.m._head,fact=fact))
        first = b.m.append_capacity(b.capacity.m,e)
        self.assertEqual(b.m.append_capacity(b.capacity.m,e), first)
        self.assertEqual(len(b.m.history()),1)
        stale = b.envelope('append', copy.deepcopy(e['request']['data']), expected=None)
        self.reject(b, stale, 'expected-current')

    def test_same_idempotency_different_payload_rejected(self):
        b = Builder(); b.capacity.apply(0,'submit')
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        data = dict(stream=0,source_cut=b.capacity.m._head,fact=fact)
        e = b.envelope('append',data); b.m.append_capacity(b.capacity.m,e)
        altered = b.envelope('append',data,idempotency=e['request']['idempotency'])
        self.reject(b, altered, 'idempotency-conflict')

    def test_precommit_and_response_loss_preserve_one_event(self):
        b = Builder(); b.capacity.apply(0,'submit')
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        e = b.envelope('append',dict(stream=0,source_cut=b.capacity.m._head,fact=fact))
        before = copy.deepcopy(b.m._view())
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.append_capacity(b.capacity.m,e,fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(b.m._view(),before)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.append_capacity(b.capacity.m,e,fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertEqual(len(b.m.history()),1)
        result = b.m.append_capacity(b.capacity.m,e)
        self.assertEqual(result['output'],b.m.stream_status(0)['events'][0])
        self.assertEqual(len(b.m.stream_status(0)['events']),1)

    def test_recovery_and_duplicate_journal_rejection(self):
        b = Builder(); b.append(); b.read()
        history = b.m.history(); restored = v.Model(b.cfg,history)
        self.assertEqual(restored.snapshot(),b.m.snapshot())
        with self.assertRaises(v.Rejection) as caught: v.Model(b.cfg,history+[history[-1]])
        self.assertEqual(caught.exception.code,'duplicate-history-command')

    def test_typed_cache_corruption_detected_before_use(self):
        b = Builder(); b.append(); b.read()
        b.m._cursors[0] = True
        with self.assertRaises(v.Rejection) as caught: b.m.stream_status(0)
        self.assertEqual(caught.exception.code,'owned-state-integrity')

    def test_payload_digest_and_reference_rebinding_rejected_atomically(self):
        b = Builder(); b.capacity.apply(0,'submit')
        fact = copy.deepcopy(b.capacity.m._records[c.key(b.capacity.m._requests[0])])
        e = b.envelope('append',dict(stream=0,source_cut=b.capacity.m._head,fact=fact))
        bad = copy.deepcopy(e); bad['payload_digest'] = c.digest('other')
        self.reject(b,bad,'payload-digest')
        bad = copy.deepcopy(e); bad['request']['data']['fact']['ref']['digest'] = c.digest('other')
        bad['payload_digest'] = v.payload_digest(b.m.config_digest,bad['request'],bad['authorization'],bad['fence'])
        self.reject(b,bad)

    def test_schema_rejects_unknown_action_and_trailing_newline(self):
        b = Builder(); e = b.envelope('read',{})
        e['request']['action'] = 'complete'
        self.reject(b,e)
        e = b.envelope('read',{}); e['request']['idempotency'] += '\n'
        self.reject(b,e)


def run_cases():
    cases = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    names = [x['test'] for x in cases]
    methods = sorted(x for x in dir(OperabilityTests) if x.startswith('test_'))
    v.need(len(names) == len(set(names)) and sorted(names) == methods, 'fixture-test-map')
    suite = unittest.TestSuite(OperabilityTests(name) for name in names)
    output = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    v.need(output.wasSuccessful() and output.testsRun == len(cases), 'fixture-failure')
    return dict(scenarios=len(cases), cases=names, fixture_conformant=True, **v.NO_GRANTS)
