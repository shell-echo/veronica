"""Requirement-based rejection checks for the fixed member02 locator map."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('map02', Path(__file__).with_name('member02_map.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Member02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = m.base.decode(m.MAP.read_bytes())
        cls.raw = m.inputs()

    def setUp(self):
        self.data = copy.deepcopy(self.good)

    def reject(self, data=None, raw=None):
        with self.assertRaises(ValueError):
            m.validate(self.data if data is None else data, self.raw if raw is None else raw)

    def test_actual_fixed_member_and_prior_scope(self):
        d = m.validate(self.data, self.raw)
        self.assertEqual([d[k] for k in ['legacy_units', 'literal_equal', 'identity_changes', 'existing_grant_records', 'added_regions', 'empty_source_tables']], [118, 117, 1, 11, 4, 3])
        self.assertFalse(any(d['proof_flags'].values()))

    def test_missing_duplicate_or_reordered_legacy_units(self):
        for action in [lambda d: d['legacy_rows'].pop(), lambda d: d['legacy_rows'].append(d['legacy_rows'][0]), lambda d: d['legacy_rows'].reverse()]:
            with self.subTest(action=action):
                d = copy.deepcopy(self.good)
                action(d)
                self.reject(d)

    def test_extra_nonobjects_at_all_positions(self):
        for field in ['legacy_rows', 'grant_rows']:
            for position in [0, 4, -1]:
                for value in [None, False, []]:
                    with self.subTest(field=field, position=position, value=value):
                        d = copy.deepcopy(self.good)
                        rows = d[field]
                        rows.insert(len(rows) if position == -1 else position, value)
                        self.reject(d)

    def test_nonobject_replacement_at_correct_length(self):
        for field in ['legacy_rows', 'grant_rows']:
            d = copy.deepcopy(self.good)
            d[field][-1] = None
            self.reject(d)

    def test_old_or_unknown_current_choice_rejected(self):
        self.data['current_choice']['blueprint_revision'] = m.base.OLD
        self.reject()

    def test_identity_declaration_not_silently_literal(self):
        next(r for r in self.data['legacy_rows'] if r['source_id'] == 'M02-U0003')['relation'] = 'literal_equal'
        self.reject()

    def test_old_line_offset_is_not_current_location(self):
        r = next(r for r in self.data['legacy_rows'] if r['original_lines'][0] > 414)
        r['current_lines'] = r['original_lines'][:]
        self.reject()

    def test_line_types_and_bounds(self):
        for pair in [[True, 1], [1.0, 1], [0, 1], [2, 1], [1, 10000]]:
            with self.subTest(pair=pair):
                d = copy.deepcopy(self.good)
                d['legacy_rows'][0]['current_lines'] = pair
                self.reject(d)
        self.data['legacy_rows'][0]['original_lines'] = [True, 1]
        self.reject()

    def test_old_context_and_obligations_remain_original(self):
        for key, value in [('context', 'all_rules'), ('obligation_ids', ['invented'])]:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][0][key] = value
            self.reject(d)

    def test_prior_grant_records_not_deleted_or_relabelled(self):
        for action in [lambda d: d['grant_rows'].pop(), lambda d: d['grant_rows'][0].update(disposition='passed'), lambda d: d['grant_rows'][0].update(case_ids=[])]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_empty_selection_never_means_not_applicable(self):
        for value in ['N/A', 'all other obligations covered', 'no dependency']:
            d = copy.deepcopy(self.good)
            d['empty_profile_scope']['meaning'] = value
            self.reject(d)

    def test_empty_table_selection_list_exact(self):
        self.data['empty_profile_scope']['tables'].pop()
        self.reject()

    def test_added_regions_and_existing_profile_links_exact(self):
        for action in [lambda d: d['added_regions'].pop(), lambda d: d['added_regions'][0].update(ref='G30-S009'), lambda d: d['added_regions'][1].update(scope='all_semantics_passed')]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_fixed_member_or_empty_table_input_drift(self):
        for name in ['0034', '0029', 'grant', 'oad', 'provisioning', 'installation']:
            raw = dict(self.raw)
            raw[name] += b'\n'
            self.reject(raw=raw)

    def test_unknown_fields_and_proof_promotion(self):
        for action in [lambda d: d.update(extra=None), lambda d: d['grant_rows'][0].update(extra=True), lambda d: d['proof_flags'].update(domain_cases_executed=True)]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ValueError):
            m.base.decode(b'{"member":1,"member":2}\n')

    def test_json_roundtrip_and_no_mutation(self):
        saved = copy.deepcopy(self.data)
        decoded = m.base.decode((json.dumps(self.data, ensure_ascii=False) + '\n').encode())
        m.validate(decoded, self.raw)
        self.assertEqual(decoded, saved)
        self.assertEqual(self.data, saved)


if __name__ == '__main__':
    unittest.main()
