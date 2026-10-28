"""Adversarial CT58 owner-consumption tests over real CT06/15/16 models."""
import copy
import unittest

import fixtures as f

v = f.v
c = v.c


class AdversarialConsumptionTests(unittest.TestCase):
    def unapplied(self, builder, event, code=None):
        before = builder.m.snapshot()['execution']
        result = builder.m.apply(event)
        self.assertEqual(result['path'], 'B', result)
        self.assertEqual(result['successors'], [])
        self.assertFalse(result['fixture_execution_applied'])
        self.assertFalse(result['operation_authorized'])
        if code is not None:
            self.assertIn(code, result['code'])
        self.assertEqual(builder.m.snapshot()['execution'], before)
        return result

    def rejected_atomically(self, builder, event):
        before = builder.m.snapshot()
        history = builder.m.history()
        with self.assertRaises((v.Rejection, v.e.Rejection)):
            builder.m.apply(event)
        self.assertEqual(builder.m.snapshot(), before)
        self.assertEqual(builder.m.history(), history)

    @staticmethod
    def reseal_execution(builder, event, request):
        """Construct an actual CT06 decision for a substituted request."""
        envelope = f.x.oracle(request)
        sources = {'authorization': builder.b.decision, 'grant': builder.b.root_grant,
                   'control': builder.command_ref, 'intervention': builder.intervention}
        for index, proof in enumerate(envelope['proofs']):
            if proof['role'] in v.MANAGED:
                envelope['proofs'][index] = v.mapped_proof(proof['role'], sources[proof['role']], request)
        envelope['decision']['inputs'] = [proof['ref'] for proof in envelope['proofs']]
        f.x.seal_decision(envelope)
        event['execution'] = envelope
        return event

    def test_revoked_grant_cannot_authorize_a_new_transition(self):
        b = f.Builder(); b.authorize()
        revoke = b.b.envelope('revoke', subject=b.b.root_grant, expected=b.b.root_grant)
        result = b.m.apply(dict(kind='authority', owner='authorization', event=revoke))
        self.assertEqual(result['grant']['revision'], '2')
        self.unapplied(b, b.transition(), 'authority:')

    def test_current_policy_denial_and_unknown_are_not_old_permission(self):
        for effect in ('deny', 'unknown'):
            with self.subTest(effect=effect):
                b = f.Builder(); b.authorize()
                decision = b.m._authority._auth.resolve(b.b.decision, ('authorization-decision',))
                b.b.advance(decision['policy'], effect=effect)
                self.unapplied(b, b.transition(), 'authority:')

    def test_old_or_forged_execution_projection_fails_closed(self):
        for source in ('old', 'forged'):
            with self.subTest(source=source):
                b = f.Builder('run.record-progress', 'running'); b.authorize()
                old = b.b.root
                latest = b.b.advance(old, execution_source=f.t.ext('run', 'not-in-ct06'))
                if source == 'old':
                    b.b.current.remove(latest)
                    b.b.current.append(old)
                self.unapplied(b, b.transition(), 'authority:')

    def test_corrupt_external_projection_records_unresolved_without_consumption(self):
        b = f.Builder(); b.authorize()
        row = next(row for row in b.b.records if row['ref'] == b.b.root)
        row['payload']['state'] = 'closed'  # ref Digest is deliberately unchanged.
        authority = b.m.snapshot()['authority']
        result = self.unapplied(b, b.transition(), 'authority:record-digest')
        self.assertEqual(result['disposition'], 'unresolved')
        self.assertEqual(b.m.snapshot()['authority'], authority)

    def test_actor_and_live_target_substitution_cannot_use_old_decision(self):
        for field, value in (('actor', c.digest(f.t.actor('two'))), ('run', 'another-run'),
                             ('workorder', 'another-workorder')):
            with self.subTest(field=field):
                b = f.Builder(); b.authorize()
                event = b.transition(); q = copy.deepcopy(b.request); q[field] = value
                self.reseal_execution(b, event, q)
                if field == 'actor':
                    self.rejected_atomically(b, event)
                else:
                    self.unapplied(b, event)

    def test_control_payload_and_sequence_substitution_are_denied(self):
        changes = ({'resource': f.t.ext('resource', 'unrelated')}, {'sequence': 2},
                   {'authorization': f.t.ext('authorization-decision', 'other')})
        for change in changes:
            with self.subTest(change=change):
                b = f.Builder('run.request-suspend', 'running', mode='control'); b.authorize()
                b.command_ref = b.advance(b.command_ref, **change)
                self.unapplied(b, b.transition(), 'authority:')

    def test_control_authority_drift_is_not_sequence_permission(self):
        b = f.Builder('run.request-suspend', 'running', mode='control'); b.authorize()
        authority = b.command['authority']
        b.advance(authority, actions=['cancel'])
        self.unapplied(b, b.transition(), 'authority:')
        self.assertEqual(b.m.snapshot()['authority']['sequences'], {})

    def test_intervention_must_match_execution_target_and_action(self):
        for change in ({'target': 'workorder'}, {'action': 'revoke'}):
            with self.subTest(change=change):
                b = f.Builder('run.request-suspend', 'running', mode='intervention')
                fields = {'target': b.b.wo_grant} if 'target' in change else change
                self.assertEqual(b.act('intervene', **fields)['outcome'], 'allowed')
                self.unapplied(b, b.transition(), 'authority:')

    def test_observed_adverse_rule_cannot_be_omitted_to_revive_intervention(self):
        b = f.Builder('run.request-suspend', 'running', mode='intervention'); b.authorize()
        original = b.m._authority.resolve(b.intervention, ('safety-intervention-decision',))['request']['rule']
        adverse = b.advance(original, effect='deny')
        self.unapplied(b, b.transition(), 'authority:')
        b.records = [row for row in b.records if row['ref'] != adverse]
        b.current.remove(adverse); b.current.append(original)
        b.request['idempotency'] += '-new-attempt'
        self.unapplied(b, b.transition(), 'authority:')

    def test_pure_convergence_needs_lawful_handling(self):
        b = f.Builder('run.await', 'running')
        event = b.transition(); proofs = event['execution']['proofs']
        event['execution']['proofs'] = [row for row in proofs if row['role'] != 'handling']
        event['execution']['decision']['inputs'] = [row['ref'] for row in event['execution']['proofs']]
        f.x.seal_decision(event['execution'])
        self.unapplied(b, event, 'predicate-closure')
        self.assertEqual(b.m.snapshot()['authority']['sequences'], {})

    def test_denial_audit_replay_and_later_authorization_do_not_rewrite_history(self):
        b = f.Builder(); event = b.transition()
        original = self.unapplied(b, event, 'authority:')
        audit = b.m.apply(dict(kind='audit', id='denial-audit', application=b.request['idempotency']))
        self.assertEqual(audit['audit']['application'], b.request['idempotency'])
        b.authorize()
        before = b.m.snapshot(); history = b.m.history()
        replay = b.m.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertEqual(replay['path'], original['path'])
        self.assertEqual(replay['code'], original['code'])
        self.assertEqual(b.m.snapshot(), before)
        self.assertEqual(b.m.history(), history)
        self.assertEqual(b.recover().snapshot(), before)

    def test_failed_control_application_keeps_approval_used_but_not_sequence(self):
        b = f.Builder('run.request-suspend', 'running', mode='control', approval=True)
        self.assertEqual(b.authorize()['authorization']['outcome'], 'authorized')
        event = b.transition()
        event['execution']['decision']['disposition'] = 'refuse'
        f.x.seal_decision(event['execution'])
        before = b.m.snapshot()['execution']
        result = b.m.apply(event)
        self.assertEqual(result['path'], 'B')
        self.assertEqual(b.m.snapshot()['execution'], before)
        self.assertEqual(b.m.snapshot()['authority']['sequences'], {})
        self.assertTrue(any(row['ref']['kind'] == 'approval-reservation' and
                            row['payload']['status'] == 'consumed'
                            for row in b.m.snapshot()['authority']['records']))

    def test_invalid_envelope_and_database_limit_do_not_partially_commit(self):
        b = f.Builder(); b.authorize()
        event = b.transition()
        event['execution']['decision']['ref']['digest'] = c.digest('forged-decision')
        self.rejected_atomically(b, event)
        b = f.Builder('run.request-suspend', 'running', mode='control'); b.authorize()
        event = b.transition()
        event['database']['records'] = event['database']['records'] * 65
        self.rejected_atomically(b, event)


if __name__ == '__main__':
    unittest.main()
