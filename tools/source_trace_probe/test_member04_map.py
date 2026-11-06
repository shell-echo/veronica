"""Requirement-based checks for member04 multi-version locator boundaries."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('m04', Path(__file__).with_name('member04_map.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Member04Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = m.base.decode(m.MAP.read_bytes())
        cls.raw = m.inputs()

    def setUp(self):
        self.data = copy.deepcopy(self.good)

    def reject(self, data=None, raw=None):
        with self.assertRaises(ValueError):
            m.validate(self.data if data is None else data, self.raw if raw is None else raw)

    def test_actual_union_and_unproven_state(self):
        r = m.validate(self.data, self.raw)
        self.assertEqual([r[k] for k in ['legacy_units', 'literal_equal', 'identity_changes', 'existing_profile_records', 'changed_profile_records', 'inserted_regions', 'retained_approval_use_blockers']], [121, 120, 1, 135, 1, 2, 4])
        self.assertFalse(any(r['proof_flags'].values()))

    def test_legacy_missing_duplicate_or_order_change(self):
        for action in [lambda d: d['legacy_rows'].pop(), lambda d: d['legacy_rows'].append(d['legacy_rows'][0]), lambda d: d['legacy_rows'].reverse()]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_every_profile_set_required(self):
        for profile in ['grant', 'oad', 'provisioning', 'installation']:
            d = copy.deepcopy(self.good)
            d['profile_rows'][profile].pop()
            self.reject(d)

    def test_nonobject_front_middle_tail_records(self):
        for field in ['legacy', 'grant']:
            for location in ['front', 'middle', 'tail']:
                for value in [None, False, []]:
                    d = copy.deepcopy(self.good)
                    r = d['legacy_rows'] if field == 'legacy' else d['profile_rows']['grant']
                    i = {'front': 0, 'middle': len(r) // 2, 'tail': len(r)}[location]
                    r.insert(i, value)
                    self.reject(d)

    def test_same_length_nonobject_replacement(self):
        for name in ['legacy', 'oad', 'blockers']:
            d = copy.deepcopy(self.good)
            r = d['legacy_rows'] if name == 'legacy' else d['retained_approval_use'] if name == 'blockers' else d['profile_rows']['oad']
            r[-1] = None
            self.reject(d)

    def test_strict_original_and_current_bounds(self):
        for field in ['original_lines', 'current_lines']:
            for value in [[True, 1], [1.0, 1], [0, 1], [2, 1], [1, 10000]]:
                d = copy.deepcopy(self.good)
                d['legacy_rows'][0][field] = value
                self.reject(d)

    def test_identity_change_cannot_be_literal(self):
        next(r for r in self.data['legacy_rows'] if r['source_id'] == 'M04-U0003')['relation'] = 'literal_equal'
        self.reject()

    def test_changed_grant_cannot_be_literal(self):
        next(r for r in self.data['profile_rows']['grant'] if r['source_id'] == 'G30-S038')['relation'] = 'literal_equal'
        self.reject()

    def test_changed_grant_must_include_full_read_qualifier(self):
        for bounds in [[559, 568], [559, 569], [560, 570]]:
            d = copy.deepcopy(self.good)
            next(r for r in d['profile_rows']['grant'] if r['source_id'] == 'G30-S038')['current_lines'] = bounds
            self.reject(d)

    def test_original_profile_revision_state_notes_leaves_and_cases(self):
        for field, value in [('original_revision', m.base.CURRENT), ('disposition', 'passed'), ('original_note', ''), ('obligation_ids', []), ('case_ids', [])]:
            d = copy.deepcopy(self.good)
            d['profile_rows']['grant'][1][field] = value
            self.reject(d)

    def test_original_heading_prevents_matching_elsewhere(self):
        self.data['legacy_rows'][0]['heading'] = 'all_source_owners'
        self.reject()

    def test_insertions_cannot_lose_records_or_widen_scope(self):
        for action in [lambda d: d['inserted_regions'].pop(), lambda d: d['inserted_regions'][0]['trace_refs'].pop(), lambda d: d['inserted_regions'][1].update(scope='all_semantics_proven')]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_exact_inserted_interval(self):
        self.data['inserted_regions'][0]['current_lines'] = [142, 662]
        self.reject()

    def test_union_is_not_semantic_transfer_or_admission(self):
        self.data['coverage_scope'] = 'All current semantics proved and reading permitted'
        self.reject()

    def test_all_approval_use_blockers_remain(self):
        for action in [lambda d: d['retained_approval_use'].pop(), lambda d: d['retained_approval_use'][0].update(implementation_status='passed'), lambda d: d['retained_approval_use'][1].update(implementation_ref='implemented')]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_no_grant_key_writer_or_cross_adr_replacement(self):
        for field, value in [('authority_owner', 'BP03 grant-key writer'), ('source_units', 'M04-U0047'), ('predicate', 'asynchronous consumption allowed')]:
            d = copy.deepcopy(self.good)
            d['retained_approval_use'][3][field] = value
            self.reject(d)

    def test_fixed_member_or_table_input_drift(self):
        for name in ['0034', '0030', 'core', 'grant', 'provisioning', 'installation', 'obligations']:
            raw = dict(self.raw)
            raw[name] += b'\n'
            self.reject(raw=raw)

    def test_current_choice_unknown_fields_and_proof_promotion(self):
        for action in [lambda d: d['current_choice'].update(blueprint_revision=m.base.OLD), lambda d: d.update(extra=None), lambda d: d['profile_rows']['oad'][0].update(extra=None), lambda d: d['proof_flags'].update(current_authorization_proven=True)]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ValueError):
            m.base.decode(b'{"purpose":1,"purpose":2}\n')

    def test_json_roundtrip_and_no_mutation(self):
        saved = copy.deepcopy(self.data)
        decoded = m.base.decode((json.dumps(self.data, ensure_ascii=False) + '\n').encode())
        m.validate(decoded, self.raw)
        self.assertEqual(decoded, saved)
        self.assertEqual(self.data, saved)


if __name__ == '__main__':
    unittest.main()
