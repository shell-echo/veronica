"""Actual owner transactions and current reconnect, with no external effects."""
import copy
import unittest
from unittest.mock import patch
import validate_execution_publication as v
from fixtures import Builder, ct07


class PublicationConsumption(unittest.TestCase):
    fixtures = {}

    def ready(self, operation='run.activate', phase='ready', **kwargs):
        key = operation, phase, repr(kwargs)
        if key not in self.fixtures:
            b = Builder(operation, phase, **kwargs); b.authorize(); self.fixtures[key] = b
        return self.fixtures[key].fork()

    def rejected(self, b, event, code=None):
        before = b.m._state()
        with self.assertRaises(v.ERRORS) as error: b.m.apply(event)
        if code is not None: self.assertEqual(error.exception.code, code)
        self.assertTrue(v.p.same_state(before, b.m._state()))

    def started(self, b):
        event = b.source_event(); result = b.m.apply(event)
        self.assertEqual(result['path'], 'A', result); self.assertTrue(result['fixture_execution_applied'])
        self.assertFalse(result['operation_authorized']); self.assertTrue(result['publications'])
        return event, result, result['publications'][0]['outbox']

    def observed(self, b):
        before = b.m._state(); result = b.m.reconnect(b.reconnect_event())
        self.assertEqual(result['disposition'], 'observed', result)
        self.assertTrue(result['fixture_observation_current']); self.assertEqual(len(result['sources']), 1)
        self.assertTrue(v.p.same_state(before, b.m._state()))
        for key in v.p.NO_GRANTS: self.assertFalse(result[key], key)
        return result

    def test_actual_owner_chain_and_source_bytes(self):
        b = self.ready(); calls = []; apply, validate = v.p.Model.apply, v.c.validate
        def owner(model, e, **kwargs):
            calls.append(e['request']['operation']); return apply(model, e, **kwargs)
        def context(e, *args, **kwargs):
            calls.append('reconnect'); return validate(e, *args, **kwargs)
        with patch.object(v.p.Model, 'apply', owner), patch.object(v.c, 'validate', context):
            event, result, entry = self.started(b)
            self.assertEqual(b.m._publication.knowledge(entry), 'unknown')
            consumed = b.consume(entry); self.assertTrue(consumed['fixture_projection_applied'])
            self.observed(b)
        for operation in ('commit', 'receive', 'consume', 'reconnect'): self.assertIn(operation, calls)
        self.assertEqual(calls[-1], 'reconnect')
        material = b.m._published[v.c.key(entry)]['material']
        body = b.m._publication.resolve(entry, 'outbox')
        self.assertEqual(body['content_hex'], v.c.common.canonical_json(v.publication_content(material)).hex())
        self.assertEqual(body['byte_length'], len(bytes.fromhex(body['content_hex'])))
        self.assertEqual(material['native']['ref'], result['successors'][0])
        self.assertEqual(material['projection']['ref'], b.m._projection['execution_map'][v.c.key(result['successors'][0])])
        self.assertEqual(event['publications'][0]['request']['value'], v.c.digest(material))

    def test_multi_fact_source_members_commit_together(self):
        b = self.ready('wo.begin-termination', 'running')
        event, result, _ = self.started(b)
        self.assertEqual(len(result['successors']), 2); self.assertEqual(len(result['publications']), 2)
        self.assertEqual({r['kind'] for r in result['successors']}, {'workorder', 'run'})
        self.assertEqual(len({b.m._publication.resolve(o['outbox'], 'outbox')['route'] for o in result['publications']}), 2)
        for output in result['publications']: b.consume(output['outbox'])
        self.observed(b)
        fresh = self.ready('wo.begin-termination', 'running'); bad = fresh.source_event()
        bad['publications'][1]['request']['value'] = 'wrong-native-successor'
        bad['publications'][1]['payload_digest'] = v.c.digest(bad['publications'][1]['request'])
        self.rejected(fresh, bad, 'source-publication-bytes')

    def test_source_failure_windows_and_historical_non_grants(self):
        b = self.ready(); event = b.source_event(); before = b.m._state()
        with self.assertRaises(v.p.SimulatedCrash) as error: b.m.apply(event, fail_at='before_commit')
        self.assertFalse(error.exception.committed); self.assertTrue(v.p.same_state(before, b.m._state()))
        with self.assertRaises(v.p.SimulatedCrash) as error: b.m.apply(event, fail_at='after_commit')
        self.assertTrue(error.exception.committed); after = b.m._state()
        replay = b.m.apply(event); self.assertTrue(replay['historical_replay']); self.assertFalse(replay['fixture_execution_applied'])
        self.assertTrue(v.p.same_state(after, b.m._state()))
        recovered = b.recover(); self.assertTrue(v.p.same_state(recovered.m._state(), after))

    def test_pure_convergence_does_not_get_new_business_rights(self):
        b = self.ready('run.await', 'running'); _, result, entry = self.started(b)
        self.assertFalse(result['operation_authorized']); self.assertEqual(b.m._execution._machine.snapshot()['runs']['root']['phase'], 'waiting')
        b.consume(entry); self.observed(b)

    def test_native_denial_has_no_source_publication(self):
        b = self.ready(); event = b.execution.transition()
        envelope = event['execution']; proof = next(p for p in envelope['proofs'] if p['role'] == 'handling')
        proof['status'] = 'not-satisfied'; proof['ref']['digest'] = v.h.e.digest({k: x for k, x in proof.items() if k != 'ref'})
        envelope['decision']['inputs'] = [p['ref'] for p in envelope['proofs']]
        envelope['decision']['ref']['digest'] = v.h.e.digest({k: x for k, x in envelope['decision'].items() if k != 'ref'})
        before = b.m._execution._machine.snapshot(), b.m._publication.records()
        self.assertEqual(b.m.preview(event), [])
        result = b.m.apply(dict(kind='transition', event=event, publications=[]))
        self.assertEqual(result['path'], 'B'); self.assertFalse(result['fixture_execution_applied'])
        self.assertEqual(before, (b.m._execution._machine.snapshot(), b.m._publication.records()))

    def test_source_cannot_change_route_owner_payload_or_members(self):
        b = self.ready(); event = b.source_event()
        for field, value in [('value', 'invented'), ('content_hex', '7b7d'), ('route', 'foreign-route'),
                             ('issuer', v.p.PUBLICATION), ('idempotency', 'another-source'), ('now', 77)]:
            bad = copy.deepcopy(event); bad['publications'][0]['request'][field] = value
            bad['publications'][0]['payload_digest'] = v.c.digest(bad['publications'][0]['request'])
            self.rejected(b, bad)
        for publications in ([], event['publications'] * 2):
            self.rejected(b, dict(event, publications=publications), 'source-publication-members')

    def test_incoming_value_forward_and_writer_are_exact(self):
        b = self.ready(); _, _, entry = self.started(b); attempt = b.receive(entry)
        b.publication.m = b.m._publication
        envelope = b.publication.envelope('consume', attempt=attempt, value=b.m.consumer_value(entry), now=10)
        for field, value in [('value', 'invented-effect'), ('forward', dict(route=v.route(dict(kind='run', id='root')), content_hex='7b7d')),
                             ('issuer', v.p.INBOX)]:
            bad = copy.deepcopy(envelope); bad['request'][field] = value; bad['payload_digest'] = v.c.digest(bad['request'])
            self.rejected(b, dict(kind='publication', envelope=bad))

    def test_consumer_failure_preserves_attempt_and_commits_all_after_loss(self):
        b = self.ready(); _, _, entry = self.started(b); attempt = b.receive(entry)
        b.publication.m = b.m._publication
        envelope = b.publication.envelope('consume', attempt=attempt, value=b.m.consumer_value(entry), now=10)
        event = dict(kind='publication', envelope=envelope); before = b.m._state()
        with self.assertRaises(v.p.SimulatedCrash) as error: b.m.apply(event, fail_at='before_commit')
        self.assertFalse(error.exception.committed); self.assertTrue(v.p.same_state(before, b.m._state()))
        self.assertEqual(b.m._events['root'], []); self.assertIsNone(b.m._publication.watermark(v.route(dict(kind='run', id='root'))))
        with self.assertRaises(v.p.SimulatedCrash) as error: b.m.apply(event, fail_at='after_commit')
        self.assertTrue(error.exception.committed); after = b.m._state()
        self.assertTrue(b.m.apply(event)['historical_replay']); self.assertTrue(v.p.same_state(after, b.m._state()))
        self.assertEqual(len(b.m._events['root']), 1); self.observed(b)
        self.assertTrue(v.p.same_state(b.recover().m._state(), after))

    def test_pending_delivery_blocks_current_observation(self):
        b = self.ready(); old = b.reconnect_event(); self.observed(b)
        _, _, entry = self.started(b)
        with self.assertRaises(v.ERRORS): b.m.reconnect(old)
        result = b.m.reconnect(b.reconnect_event()); self.assertEqual(result['reason'], 'publication-gap'); self.assertIsNone(result['sources'])
        b.apply_publication('publish', entry=entry)
        self.assertEqual(b.m.reconnect(b.reconnect_event())['reason'], 'publication-gap')
        b.consume(entry); self.observed(b)

    def test_cursor_gap_uses_complete_governed_sources(self):
        b = self.ready(); _, _, entry = self.started(b); b.consume(entry)
        view = b.m.view(); cursor = dict(view['request']['cursor'], sequence='77')
        result = b.m.reconnect(b.reconnect_event(cursor=cursor))
        self.assertTrue(result['gap_detected']); self.assertTrue(result['fixture_observation_current'])
        self.assertEqual(result['sources'], self.observed(b)['sources'])

    def test_reconnect_cannot_omit_or_substitute_events(self):
        b = self.ready(); _, _, entry = self.started(b); b.consume(entry); envelope = b.reconnect_event()
        for name in ('events', 'actor', 'purpose', 'snapshot'):
            bad = copy.deepcopy(envelope)
            if name == 'events': bad['request'][name] = []
            elif name == 'purpose': bad['request'][name] = 'another-purpose'
            else: bad['request'][name]['id'] = 'another-' + name
            before = b.m._state()
            with self.assertRaises(v.ERRORS): b.m.reconnect(bad)
            self.assertTrue(v.p.same_state(before, b.m._state()))

    def test_every_reconnect_requires_current_protected_predicates(self):
        b = self.ready(); _, _, entry = self.started(b); b.consume(entry)
        for role in ('authorization', 'handling', 'privacy', 'lifecycle'):
            envelope = poison(b.reconnect_event(), role)
            with self.assertRaises(v.ERRORS): b.m.reconnect(envelope)
        self.observed(b)

    def test_read_results_journal_and_recovery_are_detached(self):
        b = self.ready(); _, result, entry = self.started(b); b.consume(entry); observed = self.observed(b)
        before = b.m._state(); observed['sources'].clear(); result['successors'].clear()
        history = b.m.history(); history.clear(); exposed = b.m.snapshot(); exposed.clear()
        self.assertTrue(v.p.same_state(before, b.m._state()))
        self.assertTrue(v.p.same_state(before, b.recover().m._state()))

    def test_same_identity_changed_payload_rejects(self):
        b = self.ready(); event, _, _ = self.started(b); bad = copy.deepcopy(event)
        bad['publications'][0]['database']['records'][0]['payload']['expires_at'] = 77
        self.rejected(b, bad, 'idempotency-conflict')

    def test_original_candidates_are_pinned_and_profile_is_explicit(self):
        result = v.check_source(); self.assertEqual(result['max_slots'], 8)
        self.assertTrue(result['existing_slots_only']); self.assertFalse(result['full_contract'])


def poison(envelope, role):
    result = copy.deepcopy(envelope); db = v.c.Database(result['database'], v.c.Schemas()); refs, rows = [], []
    for ref in result['proofs']:
        body = db.resolve(ref); body['upstream'] = copy.deepcopy(refs)
        if body['role'] == role: body['outcome'] = 'refuse'
        row = v.c.record('predicate', ref['id'], body, ref['revision']); rows.append(row); refs.append(row['ref'])
    keys = set(map(v.c.key, result['proofs']))
    result['database']['records'] = [r for r in result['database']['records'] if v.c.key(r['ref']) not in keys] + rows
    result['database']['current'] = [r for r in result['database']['current'] if v.c.key(r) not in keys] + refs
    result['proofs'] = refs
    return result
