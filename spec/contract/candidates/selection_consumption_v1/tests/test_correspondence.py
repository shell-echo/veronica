"""CT65 exact cross-owner correspondence and managed-input refusals."""
import copy
import unittest

import validate_selection_consumption as v
from fixtures import Harness, native


class SelectionConsumptionCorrespondenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = Harness()

    def setUp(self):
        self.h = copy.deepcopy(self.baseline)

    def test_replaced_requirement_owner_facts_do_not_enter_selection(self):
        h = self.h
        original = h.selection_envelope()
        replacements = dict(
            operation=native.ext('provider-operation', 'ct65-other-operation'),
            payload_digest=v.c.digest(dict(source='different-semantic-payload')),
            source_cut=native.ext('context-source-cut', 'ct65-other-cut'),
            capacity_unit=native.ext('capacity-unit', 'ct65-other-unit'),
            capacity_required=6)
        for field, value in replacements.items():
            with self.subTest(field=field):
                envelope = copy.deepcopy(original)
                request = envelope['request']
                request['data']['requirement'][field] = value
                request['proof_cut'] = v.s.proof_cut(envelope)
                command = v.s.command_digest(h.model._selection.config_digest, request)
                resealed = []
                for row in envelope['guards']:
                    body = copy.deepcopy(row['payload'])
                    body['command_digest'] = command
                    resealed.append(v.s.c.record('offering-selection-input',
                        row['ref']['id'], body, row['ref']['revision']))
                envelope['guards'] = resealed
                with self.assertRaises(v.ERRORS) as rejected:
                    h.model.apply(dict(kind='selection', envelope=envelope))
                self.assertIn('requirement-', str(rejected.exception))
                self.assertEqual(h.model.history(), [])

    def test_prepared_context_target_substitutions_return_b_without_application(self):
        h = self.h
        h.select(first=h.second['ref'])
        original_prepared = h.model._prepare_context(h.model._now)
        original = next(row for row in original_prepared['database']['records']
                        if row['ref']['kind']=='target')
        replacements = dict(
            offering=native.ext('offering', 'ct65-other-offering'),
            binding=native.ext('binding', 'ct65-other-binding'),
            representation=h.alternative_input,
            unit='ct65.capacity:other-unit',
            limit='6')
        for field, value in replacements.items():
            with self.subTest(field=field):
                branch = copy.deepcopy(h)
                prepared = copy.deepcopy(original_prepared)
                database = prepared['database']
                body = copy.deepcopy(original['payload'])
                body[field] = value
                target = v.c.record('target', original['ref']['id'], body,
                                    original['ref']['revision'])
                prior_context = next(row for row in database['records']
                                     if row['ref']['kind']=='context')
                context_body = copy.deepcopy(prior_context['payload'])
                context_body['target'] = target['ref']
                context = v.c.record('context', prior_context['ref']['id'],
                                     context_body, prior_context['ref']['revision'])
                database['records'] = [target if row==original else
                    context if row==prior_context else row for row in database['records']]
                database['current'] = [target['ref'] if ref==original['ref'] else
                    context['ref'] if ref==prior_context['ref'] else ref
                    for ref in database['current']]
                prepared['request']['subject'] = context['ref']
                prepared['rows'] = [target, context]
                branch.sequence += 1
                envelope = branch.context_envelope(prepared,
                    oracle_nonce='substitution-'+field)
                if field in ('offering', 'binding', 'limit'):
                    self.assertIn('context', v.c.validate(envelope, v.CS))
                changed = dict(kind='context',
                    idempotency='ct65-context-substitution-'+field,
                    expected=branch.model._context_head, now=branch.model._now,
                    envelope=envelope,
                    qualification=prepared['qualification'])
                receipt = branch.model.apply(changed)
                self.assertEqual(receipt['path'], 'B')
                self.assertIn('context-request-substitution', receipt['code'])
                self.assertIsNone(branch.model._context_head)
                self.assertFalse(branch.model._contexts)

    def test_new_input_representation_does_not_convert_fixed_source(self):
        h = self.h
        requirement = h.builder.requirement(
            source_cut=h.model.source_cut(), payload_digest=v.c.digest(h.payload),
            capacity_required=5, capacity_unit=h.model._source['capacity_unit'],
            input_representation=h.alternative_input)
        selected = h.select(first=h.second['ref'], requirement=requirement)
        self.assertEqual(h.model._selection.resolve(selected['decision'])['selected'],
                         h.second['ref'])
        probe = dict(kind='context', idempotency='ct65-alternative-input-probe',
            expected=None, now=h.model._now,
            envelope=dict(database=copy.deepcopy(h.model._source['database']),
                request=dict(operation='consume',
                             subject=native.ext('context', 'ct65-probe-context')),
                proofs=[]), qualification={})
        receipt = h.model.apply(probe)
        self.assertEqual(receipt['path'], 'B')
        self.assertIn('representation-mismatch', receipt['code'])
        self.assertIsNone(h.model._context_head)
        self.assertFalse(h.model._contexts)

    def test_native_dispatch_config_corruption_is_rejected_at_composite_entry(self):
        h = self.h
        h.select(first=h.second['ref'])
        self.assertEqual(h.context()['path'], 'A')
        slot = h.slot(h.second['ref'])
        envelope = h.dispatch_envelope(slot)
        event = dict(kind='dispatch', slot=slot, envelope=envelope,
                     cut=h.model._dispatch_cut(slot, h.model._now))
        for field in ('capability', 'profile', 'provider', 'configuration',
                      'actor', 'scope', 'payload'):
            with self.subTest(field=field):
                branch = copy.deepcopy(h)
                config = branch.model._dispatch[slot].config
                value = copy.deepcopy(config[field])
                if field in ('scope', 'actor'):
                    value['principal'][-1] = 'tampered-principal'
                elif field=='payload':
                    value['source'] = 'tampered semantic payload'
                else:
                    value['digest'] = v.c.digest(['tampered', field])
                config[field] = value
                with self.assertRaises(v.ERRORS) as rejected:
                    branch.model.apply(copy.deepcopy(event))
                self.assertIn('owned-composition-integrity', str(rejected.exception))
                self.assertFalse(branch.model._dispatch[slot]._attempts)

    def test_missing_or_duplicate_managed_guards_never_commit_selection(self):
        h = self.h
        original = h.selection_envelope()
        for alteration in ('missing-context', 'missing-reconciliation',
                           'duplicate-context'):
            with self.subTest(alteration=alteration):
                envelope = copy.deepcopy(original)
                if alteration.startswith('missing-'):
                    role = alteration.removeprefix('missing-')
                    envelope['guards'] = [row for row in envelope['guards']
                        if row['payload']['role']!=role]
                else:
                    row = next(row for row in envelope['guards']
                               if row['payload']['role']=='context')
                    envelope['guards'].append(copy.deepcopy(row))
                request = envelope['request']
                request['inputs'] = v.s.ordered([dict(role=row['payload']['role'],
                    source=row['payload']['source']) for row in envelope['guards']])
                request['proof_cut'] = v.s.proof_cut(envelope)
                command = v.s.command_digest(h.model._selection.config_digest, request)
                envelope['guards'] = [v.s.c.record('offering-selection-input',
                    row['ref']['id'], dict(row['payload'],command_digest=command),
                    row['ref']['revision']) for row in envelope['guards']]
                with self.assertRaises(v.ERRORS):
                    h.model.apply(dict(kind='selection', envelope=envelope))
                self.assertEqual(h.model.history(), [])
