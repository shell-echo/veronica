"""CT31 finite BP04 application over the actual CT18--CT21 owner models."""
import copy
import sys
import unittest
from unittest.mock import patch

import validate_accounting_application as v


c = v.c
sys.modules['validate_usage'] = v.u
sys.modules['validate_adjustment'] = v.j
sys.modules['validate_budget'] = v.b
sys.modules['validate_settlement'] = v.s
t = v.s.launcher.load_checked(
    '_ct31_owner_fixtures',
    v.ROOT.parent / 'settlement_v1/tests/test_settlement_contract.py',
    'd56206ceece0b0296b9a0d0dca3b6db989d618a5eacb4dcd5e0170d983bf78d9',
)


class Builder:
    def __init__(self, family='usage', decision_outcome='allowed'):
        self.family = family
        if family == 'usage':
            if decision_outcome == 'allowed':
                self.b, owner = t.t19.t.ready('allowed')
            else:
                self.b, owner = t.t19.t.ready('registered')
                result = self.b.apply('recognize', effect='deny' if decision_outcome == 'denied' else 'unknown')
                assert result['outcome'] == decision_outcome, result
            usage = adjustment = budget = []
        elif family == 'adjustment':
            self.b = t.t19.Builder(stage='applied')
            decided = self.b.apply('adjust')
            assert decided['outcome'] == 'allowed', decided
            owner = self.b.m
            usage, adjustment, budget = self.b.usage, [], []
        elif family == 'budget':
            self.b = t.t20.Builder()
            self.b.apply('authorize')
            decided = self.b.apply('transition')
            assert decided['outcome'] == 'allowed', decided
            owner = self.b.m
            usage = adjustment = budget = []
        elif family == 'settlement':
            self.b = t.Builder()
            decided = self.b.apply('close')
            assert decided['outcome'] == 'closed', decided
            owner = self.b.m
            usage, adjustment, budget = self.b.original, [], []
        else:
            raise AssertionError(family)
        self.config = dict(family=family, source_history=copy.deepcopy(self.b.source),
            authorization_history=copy.deepcopy(self.b.bootstrap),
            usage_history=copy.deepcopy(usage), adjustment_history=copy.deepcopy(adjustment),
            budget_history=copy.deepcopy(budget), owner_history=owner.history())
        self.m = v.Model(self.config)
        self.b.m = self.m._owner
        self.sequence = 0

    def envelope(self, op='begin-application', **fields):
        return self.b.envelope(op, **fields)

    def command(self, owner_envelope, idempotency=None):
        self.sequence += 1
        return self.m.command(idempotency or f'ct31-{self.family}-{self.sequence}', owner_envelope)

    def sync(self, owner_envelope, owner_result):
        q = owner_envelope['request']
        for key in ('decision', 'application', 'attempt', 'watermark'):
            if key in owner_result: setattr(self.b, key, owner_result[key])
        if 'entry' in owner_result and hasattr(self.b, 'head'):
            self.b.head = owner_result['entry']
            if hasattr(self.b, 'target') and self.b.target is None:
                self.b.target = owner_result['entry']
            if hasattr(self.b, 'reservation') and owner_result.get('reservation') is not None:
                self.b.reservation = owner_result['reservation']
                self.b.reservations[self.b.index] = owner_result['reservation']
        if 'successor' in owner_result: self.b.head = owner_result['successor']
        if q['operation'] == 'report-application': self.b.observation = q['observation']
        self.b.m = self.m._owner

    def apply(self, op='begin-application', *, idempotency=None, fail_at=None, **fields):
        inner = self.envelope(op, **fields)
        outer = self.command(inner, idempotency)
        result = self.m.apply(outer, fail_at=fail_at)
        self.sync(inner, result['owner_result'])
        return result


class AccountingApplicationTests(unittest.TestCase):
    def state(self, m):
        owner = m._owner
        return copy.deepcopy((m.snapshot(), m.history(), m._records, m._replays, m._applied,
            owner.snapshot(), owner.history(), owner._observed, owner._bindings,
            owner._replays, owner._slots, owner._auth._observed,
            owner._auth._commercial._observed))

    def reject(self, b, envelope, code=None):
        before = self.state(b.m)
        with self.assertRaises(v.Rejection) as caught: b.m.apply(envelope)
        if code is not None: self.assertEqual(caught.exception.code, code)
        self.assertEqual(self.state(b.m), before)

    def test_usage_actual_application(self):
        b = Builder('usage')
        first = b.apply()
        self.assertEqual(first['owner_result']['application_outcome'], 'pending')
        self.assertIsNone(first['application_entry'])
        result = b.apply('report-application')
        owner = b.m._owner
        self.assertEqual(owner.resolve(result['owner_result']['entry'], 'usage-entry')['decision'], b.b.decision)
        self.assertEqual(owner.resolve(result['owner_result']['claim'], 'usage-application-claim')['entry'], result['owner_result']['entry'])
        self.assertIsNotNone(result['application_entry'])
        self.assertIsNotNone(result['outbox'])
        self.assertTrue(result['fixture_conformant'])
        self.assertEqual({k: result[k] for k in v.NO_GRANTS}, v.NO_GRANTS)

    def test_adjustment_actual_application(self):
        b = Builder('adjustment')
        b.apply()
        result = b.apply('report-application')
        entry = b.m._owner.resolve(result['owner_result']['entry'], 'usage-entry')
        self.assertEqual(entry['decision'], b.b.decision)
        self.assertEqual(entry['kind'], 'correction')
        self.assertEqual(entry['previous'], b.b.target)
        self.assertIsNotNone(result['outbox'])

    def test_budget_actual_application(self):
        b = Builder('budget')
        b.apply()
        result = b.apply('report-application')
        entry = b.m._owner.resolve(result['owner_result']['entry'], 'budget-entry')
        self.assertEqual(entry['decision'], b.b.decision)
        self.assertEqual(entry['kind'], 'reserve')
        self.assertIsNotNone(result['outbox'])

    def test_settlement_actual_application(self):
        b = Builder('settlement')
        b.apply()
        result = b.apply('report-application')
        successor = b.m._owner.resolve(result['owner_result']['successor'], 'settlement-successor')
        self.assertEqual(successor['decision'], b.b.decision)
        self.assertEqual(successor['state'], 'closed')
        self.assertIsNotNone(result['outbox'])

    def test_exact_command_replay(self):
        b = Builder()
        command = b.command(b.envelope())
        first = b.m.apply(command)
        before = self.state(b.m)
        self.assertEqual(b.m.apply(copy.deepcopy(command)), first)
        self.assertEqual(self.state(b.m), before)

    def test_idempotency_different_payload_rejected(self):
        b = Builder()
        command = b.command(b.envelope(), 'same-identity')
        b.m.apply(command)
        changed = b.command(b.envelope(), 'same-identity')
        self.reject(b, changed)

    def test_same_decision_new_begin_has_no_duplicate_publication(self):
        b = Builder()
        b.apply()
        applied = b.apply('report-application')
        count = len(b.m._applied)
        second = b.apply('begin-application')
        self.assertTrue(second['owner_result']['historical'])
        self.assertEqual(len(b.m._applied), count)
        self.assertEqual(second['application_entry'], applied['application_entry'])
        self.assertEqual(second['outbox'], applied['outbox'])

    def test_denied_or_unresolved_decision_has_no_application(self):
        for outcome in ('denied', 'unresolved'):
            with self.subTest(outcome=outcome):
                b = Builder(decision_outcome=outcome)
                row = b.m._owner.resolve(b.b.decision, 'usage-recognition')
                self.assertEqual(row['outcome'], outcome)
                self.reject(b, b.command(b.envelope()))

    def test_unknown_decision_reference_has_no_application(self):
        b = Builder()
        inner = b.envelope(decision=t.ext('usage-recognition', 'not-issued'))
        self.reject(b, b.command(inner))

    def test_wrong_scope_is_atomic(self):
        b = Builder()
        inner = b.envelope()
        inner['request']['scope'] = copy.deepcopy(b.b.b.actor)
        inner['payload_digest'] = c.digest(inner['request'])
        self.reject(b, b.command(inner))

    def test_precommit_fault_rolls_back_owner_and_outbox(self):
        b = Builder()
        command = b.command(b.envelope())
        before = self.state(b.m)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(command, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.state(b.m), before)
        self.assertEqual(b.m.apply(command)['owner_result']['application_outcome'], 'pending')

    def test_postcommit_response_loss_is_unknown_and_recoverable(self):
        b = Builder()
        command = b.command(b.envelope())
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(command, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertEqual(b.m.knowledge(command['idempotency'])['outcome'], 'unknown')
        self.assertEqual(b.m.apply(command)['outcome'], 'unknown')
        self.assertEqual(len(b.m._owner.history()), len(b.config['owner_history']) + 1)

    def test_unknown_without_owner_successor_cannot_be_declared_applied(self):
        b = Builder()
        command = b.command(b.envelope())
        with self.assertRaises(v.SimulatedCrash): b.m.apply(command, fail_at='after_commit')
        before = self.state(b.m)
        result = b.m.reconcile(command['idempotency'])
        self.assertEqual(result['outcome'], 'unknown')
        self.assertEqual(self.state(b.m), before)

    def test_lost_applied_report_recovers_only_from_owner_successor(self):
        b = Builder()
        b.apply()
        command = b.command(b.envelope('report-application'))
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(command, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertEqual(b.m.knowledge(command['idempotency'])['outcome'], 'unknown')
        original_owner_history = b.m._owner.history()
        result = b.m.reconcile(command['idempotency'])
        self.assertEqual(result['outcome'], 'applied')
        self.assertEqual(b.m._owner.history(), original_owner_history)
        self.assertEqual(b.m.knowledge(command['idempotency']), result)
        self.assertEqual(b.m.reconcile(command['idempotency']), result)

    def test_lost_begin_recovers_after_same_attempt_owner_successor(self):
        b = Builder()
        command = b.command(b.envelope())
        with self.assertRaises(v.SimulatedCrash): b.m.apply(command, fail_at='after_commit')
        b.sync(command['owner_envelope'], b.m._replays[command['idempotency']]['result']['owner_result'])
        applied = b.apply('report-application')
        owner_history = b.m._owner.history()
        recovered = b.m.reconcile(command['idempotency'])
        self.assertEqual(recovered['outcome'], 'applied')
        self.assertEqual(recovered['application_entry'], applied['application_entry'])
        self.assertEqual(b.m._owner.history(), owner_history)

    def test_protected_tool_claim_without_owner_application_is_not_recovery(self):
        b = Builder()
        command = b.command(b.envelope())
        with self.assertRaises(v.SimulatedCrash): b.m.apply(command, fail_at='after_commit')
        b.sync(command['owner_envelope'], b.m._replays[command['idempotency']]['result']['owner_result'])
        b.envelope('report-application', outcome='applied')
        before = self.state(b.m)
        self.assertEqual(b.m.reconcile(command['idempotency'])['outcome'], 'unknown')
        self.assertEqual(self.state(b.m), before)

    def test_actual_owner_unknown_requires_its_reconciliation_operation(self):
        b = Builder()
        b.apply()
        unresolved = b.apply('report-application', outcome='unknown')
        self.assertEqual(unresolved['owner_result']['application_outcome'], 'unknown')
        self.assertIsNone(unresolved['application_entry'])
        result = b.apply('reconcile-application', outcome='applied')
        self.assertEqual(result['owner_result']['application_outcome'], 'applied')
        self.assertIsNotNone(result['application_entry'])
        self.assertIsNotNone(result['outbox'])

    def test_wrong_family_envelope_rejected_without_mutation(self):
        usage = Builder('usage')
        budget = Builder('budget')
        self.reject(budget, budget.command(usage.envelope()))

    def test_expired_budget_inputs_do_not_create_application(self):
        b = Builder('budget')
        b.b.now = 90
        result = b.apply()
        self.assertEqual(result['owner_result']['application_outcome'], 'unresolved')
        self.assertIsNone(result['application_entry'])
        self.assertIsNone(result['outbox'])
        self.assertEqual(len(b.m._applied), 0)

    def test_non_application_command_cannot_issue_semantic_decision(self):
        b = Builder()
        self.reject(b, b.command(b.b.envelope('recognize')))

    def test_outer_payload_digest_binds_full_owner_request(self):
        b = Builder()
        command = b.command(b.envelope())
        command['owner_envelope']['request']['idempotency'] = 'changed-inner-idempotency'
        self.reject(b, command)

    def test_outbox_binds_exact_real_owner_facts(self):
        b = Builder()
        b.apply()
        result = b.apply('report-application')
        entry = b.m.resolve(result['application_entry'], 'accounting-application-entry')
        outbox = b.m.resolve(result['outbox'], 'accounting-outbox')
        owner_result = result['owner_result']
        self.assertEqual(entry['application'], owner_result['application'])
        self.assertEqual(entry['successor'], owner_result['entry'])
        self.assertEqual(entry['claim'], owner_result['claim'])
        self.assertEqual(entry['watermark'], owner_result['watermark'])
        self.assertEqual(outbox['application_entry'], result['application_entry'])
        self.assertEqual(outbox['payload_digest'], c.digest(outbox['payload']))
        owner_publication = b.m._owner.resolve(entry['publication'], 'usage-publication-intent')
        self.assertIn(owner_result['entry'], owner_publication['facts'])

    def test_history_recovery_preserves_owner_and_application(self):
        b = Builder()
        b.apply()
        applied = b.apply('report-application')
        restored = v.Model(copy.deepcopy(b.config), b.m.history())
        self.assertEqual(restored.snapshot(), b.m.snapshot())
        self.assertEqual(restored.knowledge(next(iter(restored._replays)))['outcome'], 'pending')
        self.assertEqual(restored.resolve(applied['outbox'], 'accounting-outbox'),
                         b.m.resolve(applied['outbox'], 'accounting-outbox'))

    def test_corrupt_journal_recovery_rejected(self):
        b = Builder()
        b.apply()
        history = b.m.history()
        history[0]['envelope']['payload_digest'] = c.digest(['altered-command'])
        with self.assertRaises(v.Rejection): v.Model(b.config, history)

    def test_late_outer_failure_rolls_back_nested_owner_state(self):
        b = Builder()
        b.apply()
        command = b.command(b.envelope('report-application'))
        original = c.record
        def fail(kind, *args, **kwargs):
            if kind == 'accounting-outbox': raise v.Rejection('fixture', 'late-publication-failure')
            return original(kind, *args, **kwargs)
        before = self.state(b.m)
        with patch.object(c, 'record', side_effect=fail):
            with self.assertRaises(v.Rejection) as caught: b.m.apply(command)
        self.assertEqual(caught.exception.code, 'late-publication-failure')
        self.assertEqual(self.state(b.m), before)
        self.assertIsNotNone(b.m.apply(command)['application_entry'])

    def test_corrupt_application_or_cache_blocks_read_and_replay(self):
        for damage in ('fact', 'cache', 'index', 'owner'):
            with self.subTest(damage=damage):
                b = Builder()
                b.apply()
                command = b.command(b.envelope('report-application'))
                result = b.m.apply(command)
                if damage == 'fact':
                    b.m._records[c.key(result['outbox'])]['payload']['byte_length'] += 1
                elif damage == 'cache':
                    b.m._replays[command['idempotency']]['result']['fixture_conformant'] = False
                elif damage == 'index':
                    b.m._applied.clear()
                else:
                    b.m._owner._records.clear()
                before = self.state(b.m)
                with self.assertRaises(v.Rejection) as caught: b.m.knowledge(command['idempotency'])
                self.assertEqual(caught.exception.code, 'owned-state-integrity')
                self.assertEqual(self.state(b.m), before)
                self.reject(b, command, 'owned-state-integrity')

    def test_applied_report_precommit_crash_rolls_back_owner(self):
        b = Builder()
        b.apply()
        command = b.command(b.envelope('report-application'))
        before = self.state(b.m)
        with self.assertRaises(v.SimulatedCrash) as caught:
            b.m.apply(command, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(self.state(b.m), before)
        result = b.m.apply(command)
        self.assertEqual(result['owner_result']['application_outcome'], 'applied')
        self.assertIsNotNone(result['application_entry'])

    def test_bootstrap_rejects_application_and_unused_history(self):
        b = Builder()
        b.apply()
        with_application = copy.deepcopy(b.config)
        with_application['owner_history'] = b.m._owner.history()
        with self.assertRaises(v.Rejection) as caught:
            v.Model(with_application)
        self.assertEqual(caught.exception.code, 'bootstrap-application')
        unused = copy.deepcopy(b.config)
        unused['budget_history'] = b.config['owner_history'][:1]
        with self.assertRaises(v.Rejection) as caught:
            v.Model(unused)
        self.assertEqual(caught.exception.code, 'unused-history')

    def test_duplicate_outer_journal_rejected_on_recovery(self):
        b = Builder()
        b.apply()
        first = b.m.history()[0]
        with self.assertRaises(v.Rejection) as caught:
            v.Model(b.config, [first, copy.deepcopy(first)])
        self.assertEqual(caught.exception.code, 'duplicate-history-event')

    def test_wrong_expected_watermark_rejected_atomically(self):
        b = Builder()
        b.apply()
        wrong = t.ext('usage-watermark', 'wrong-watermark')
        self.reject(b, b.command(b.envelope('report-application', expected_watermark=wrong)))

    def test_outer_identity_and_digest_reject_trailing_newline(self):
        b = Builder()
        inner = b.envelope()
        self.reject(b, b.command(inner, 'bad-id\n'))
        altered = b.command(inner)
        altered['payload_digest'] += '\n'
        self.reject(b, altered)

    def test_real_owner_set_type_corruption_blocks_all_actions(self):
        b = Builder()
        command = b.command(b.envelope())
        b.m.apply(command)
        key = next(k for k, value in b.m._owner._slots.items() if type(value) is set)
        original = b.m._owner._slots[key]
        b.m._owner._slots[key] = ('set', sorted(original, key=repr))
        before = self.state(b.m)
        for action in (lambda: b.m.knowledge(command['idempotency']),
                       lambda: b.m.reconcile(command['idempotency']),
                       lambda: b.m.apply(command)):
            with self.assertRaises(v.Rejection) as caught: action()
            self.assertEqual(caught.exception.code, 'owned-state-integrity')
            self.assertEqual(self.state(b.m), before)

    def test_other_container_and_scalar_corruption_cannot_alias(self):
        base = Builder()
        command = base.command(base.envelope())
        base.m.apply(command)
        for damage in ('list-tuple', 'object-tuple', 'boolean-integer'):
            with self.subTest(damage=damage):
                m = copy.deepcopy(base.m)
                if damage == 'list-tuple':
                    m._owner._history = tuple(m._owner._history)
                elif damage == 'object-tuple':
                    owner = m._owner
                    m._owner = (type(owner).__module__, type(owner).__name__,
                                {k: val for k, val in owner.__dict__.items() if k != 'schemas'})
                else:
                    m._replays[command['idempotency']]['result']['fixture_conformant'] = 1
                with self.assertRaises(v.Rejection) as caught: m.knowledge(command['idempotency'])
                self.assertEqual(caught.exception.code, 'owned-state-integrity')


def run_cases():
    names = v.common.read_json(v.ROOT / 'fixtures/cases.json')['cases']
    expected = sorted(n for n in dir(AccountingApplicationTests) if n.startswith('test_'))
    assert len(names) == len(set(names)) and sorted(names) == expected
    tests = AccountingApplicationTests()
    for name in names: getattr(tests, name)()
    return dict(scenarios=len(names), fixture_conformant=True, **v.NO_GRANTS)
