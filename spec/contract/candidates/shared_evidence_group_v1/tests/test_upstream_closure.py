"""CT73 owner capacity closure after a fresh adverse protected reading.

Only the aggregate capacity predicate is faulted. Original native owners,
their replay, the current readers and the domain guards remain executable.
"""
import copy
import unittest
from unittest.mock import patch

import graph as v
import fixture


def _contains(value, needle):
    pending = [value]
    while pending:
        item = pending.pop()
        if type(item) is str and item == needle:
            return True
        if type(item) is dict:
            pending.extend(item.keys())
            pending.extend(item.values())
        elif type(item) in (list, tuple):
            pending.extend(item)
    return False


class UpstreamClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair = fixture.shared().pair

    def _admission(self, owner, envelope, *, freeze, module):
        model = v.a.Model(owner.config['native'], owner.config['purpose'], owner.history())
        before = model.history()
        marker = envelope['request']['idempotency']
        self.assertFalse(_contains(before, marker))
        actual = v.a.bounds.within
        faults = []

        def capacity(value, closing=False):
            # Historical events reconstruct at their real limits. Only the
            # pending new observation, with an actual missing-current proof,
            # exceeds the ordinary bound; the reserved close record still fits.
            if not closing and _contains(value, marker) and _contains(value, 'module-missing'):
                faults.append('new-adverse-observation')
                return False
            return actual(value, closing)

        with patch.object(v.a.bounds, 'within', side_effect=capacity):
            with self.assertRaises(v.a.ERRORS) as error:
                model.observe(envelope, freeze=freeze, module=module)
        self.assertEqual(error.exception.code, 'state-limit')
        self.assertEqual(faults, ['new-adverse-observation'])
        history = model.history()
        self.assertEqual(history[:-1], before)
        self.assertEqual(history[-1], dict(kind='closed', now=envelope['request']['now'], reason='capacity'))
        self.assertTrue(model._closed)
        self.assertIsNone(model._receipt)
        restored = v.a.Model(owner.config['native'], owner.config['purpose'], history)
        self.assertTrue(restored._closed)
        self.assertEqual(restored.snapshot(), model.snapshot())
        with self.assertRaises(v.a.ERRORS) as refused:
            restored.observe(envelope, freeze=freeze, module=module)
        self.assertEqual(refused.exception.code, 'owner-closed')
        return restored, before

    def _module_command(self, member):
        native = member._native('module')
        installed = native._installed
        admission = native.resolve(installed)['admission']
        return member._envelope('module', 'consume', dict(
            installation=installed, admission=admission))

    def _lifecycle(self, owner, envelope, *, formal):
        model = v.l.Model('module', owner.config['native'], owner.config['seed'], owner.history())
        before = model.history()
        marker = envelope['request']['idempotency']
        self.assertFalse(_contains(before, marker))
        actual = v.l.bounds.within
        faults = []

        def capacity(value, closing=False):
            if not closing and type(value) is list and len(value) == 3:
                event = value[2]
                if (type(event) is dict and event.get('kind') == 'observation'
                        and event['envelope']['request']['idempotency'] == marker
                        and event['reading']['payload']['status'] == 'unknown'):
                    faults.append('new-adverse-observation')
                    return False
            return actual(value, closing)

        with patch.object(v.l.bounds, 'within', side_effect=capacity):
            with self.assertRaises(v.l.ERRORS) as error:
                model.observe(envelope, formal=formal)
        self.assertEqual(error.exception.code, 'event-limit')
        self.assertEqual(faults, ['new-adverse-observation'])
        history = model.history()
        self.assertEqual(history[:-1], before)
        self.assertEqual(history[-1], dict(kind='closed', now=envelope['request']['now'], reason='capacity'))
        self.assertTrue(model.status()['closed'])
        restored = v.l.Model('module', owner.config['native'], owner.config['seed'], history)
        self.assertTrue(restored.status()['closed'])
        self.assertEqual(restored.snapshot(), model.snapshot())
        with self.assertRaises(v.l.ERRORS) as refused:
            restored.observe(envelope, formal=formal)
        self.assertEqual(refused.exception.code, 'owner-closed')
        with self.assertRaises(v.l.ERRORS) as refused:
            restored.proof()
        self.assertEqual(refused.exception.code, 'owner-closed')
        return restored, before

    def test_existing_formal_admission_closes_on_new_missing_current_gate(self):
        original = self.pair.leaf.formal
        envelope = original.envelope()
        restored, before = self._admission(original.model, envelope,
                                           freeze=original.freeze, module=None)
        old = next(event for event in before if event['kind'] == 'admission')
        with self.assertRaises(v.a.ERRORS) as refused:
            restored.observe(old['envelope'], freeze=original.freeze,
                             module=original.module)
        self.assertEqual(refused.exception.code, 'owner-closed')
        result = restored.apply(old['envelope'], old['receipt'])
        self.assertTrue(result['historical_replay'])
        self.assertFalse(result['fixture_admitted'])
        self.assertFalse(result['fixture_denied'])
        self.assertEqual(restored.resolve(result['decision'])['outcome'], 'admitted')
        self.assertEqual(restored.history()[-1]['kind'], 'closed')

    def test_existing_module_closes_on_new_expired_independent_inspection(self):
        original = self.pair.leaf
        envelope = self._module_command(original)
        formal = original._formal_bundle('module', original.mod.config['native'], envelope)
        changed = copy.deepcopy(formal['inputs'])
        index = next(i for i, row in enumerate(changed)
                     if row['payload']['role'] == 'authorization')
        prior = changed[index]['payload']
        now = envelope['request']['now']
        self.assertGreater(now, 0)
        # The source and its outcome still match the original formal owner.
        # This separate current inspection expires at the new command time.
        changed[index] = v.l.current_input(
            'authorization', prior['source'], prior['outcome'],
            original.formal.model, original.admission, prior['context'],
            now - 1, expires_at=now)
        formal = dict(formal, inputs=changed)
        restored, before = self._lifecycle(original.mod, envelope, formal=formal)
        old = next(event for event in reversed(before) if event['kind'] == 'application')
        original_formal = original._formal_bundle(
            'module', original.mod.config['native'], old['envelope'])
        with self.assertRaises(v.l.ERRORS) as refused:
            restored.observe(old['envelope'], formal=original_formal)
        self.assertEqual(refused.exception.code, 'owner-closed')
        result = restored.apply(old['envelope'], old['receipt'])
        self.assertTrue(result['historical_replay'])
        for name in v.l.NO_GRANTS:
            if name != 'historical_replay':
                self.assertFalse(result[name], name)
        self.assertEqual(restored.resolve(result['decision'])['outcome'], 'usable')
        self.assertEqual(restored.history()[-1]['kind'], 'closed')

    def test_formal_admission_closes_before_first_decision(self):
        original = self.pair.leaf.formal
        empty = v.a.Model(original.model.config['native'], original.model.config['purpose'])
        envelope = self.pair.leaf.formal_envelope
        restored, before = self._admission(empty, envelope, freeze=None, module=None)
        self.assertEqual(before, [])
        self.assertIsNone(restored._owner._admission)

    def test_module_closes_before_first_lifecycle_action(self):
        original = self.pair.leaf
        empty = v.l.Model('module', original.mod.config['native'], original.mod.config['seed'])
        envelope = self._module_command(original)
        restored, before = self._lifecycle(empty, envelope, formal=None)
        self.assertEqual(before, [])
        self.assertIsNone(restored._owner._installed)


if __name__ == '__main__':
    unittest.main()
