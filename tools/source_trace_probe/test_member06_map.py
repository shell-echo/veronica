"""Requirement-based locator checks; no privacy or domain-case execution."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('map06', Path(__file__).with_name('member06_map.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Member06Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = m.base.decode(m.MAP.read_bytes())
        cls.raw = m.inputs()

    def setUp(self):
        self.data = copy.deepcopy(self.good)

    def reject(self, data=None, raw=None):
        with self.assertRaises(ValueError):
            m.validate(self.data if data is None else data, self.raw if raw is None else raw)

    def test_actual_counts_and_open_state(self):
        r = m.validate(self.data, self.raw)
        self.assertEqual([r[k] for k in ['legacy_units', 'literal_equal', 'changed_context_units', 'existing_r31_records',
                                        'inserted_regions', 'empty_source_tables', 'retained_definition_gap_rows']], [42, 41, 1, 25, 1, 3, 654])
        self.assertEqual(self.data['new_region']['source_ids'], ['OR31-S047', 'OR31-S048', 'OR31-S049', 'OR31-S050', 'OR31-S051'])
        self.assertFalse(any(r['proof_flags'].values()))

    def test_legacy_missing_duplicate_order(self):
        for action in [lambda rows: rows.pop(), lambda rows: rows.append(rows[0]), lambda rows: rows.reverse()]:
            d = copy.deepcopy(self.good)
            action(d['legacy_rows'])
            self.reject(d)

    def test_nonobject_insertions_front_middle_tail(self):
        for field, count in [('legacy_rows', 42), ('oad_rows', 25)]:
            for position in [0, count // 2, count]:
                for value in [None, False, []]:
                    d = copy.deepcopy(self.good)
                    d[field].insert(position, value)
                    self.reject(d)

    def test_same_length_nonobject_replacement(self):
        for field, positions in [('legacy_rows', [0, 21, 41]), ('oad_rows', [0, 12, 24])]:
            for position in positions:
                d = copy.deepcopy(self.good)
                d[field][position] = None
                self.reject(d)

    def test_line_bounds_types_and_exact_target(self):
        for field in ['legacy_rows', 'oad_rows']:
            for key in ['original_lines', 'current_lines']:
                for pair in [[True, 1], [1.0, 1], [0, 1], [2, 1], [1, 316], [3, 3], [1], [9, 10]]:
                    d = copy.deepcopy(self.good)
                    d[field][0][key] = pair
                    self.reject(d)

    def test_context_rewrite_is_not_literal_or_identity(self):
        for value in ['literal_equal', 'snapshot_identity_change']:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][19]['relation'] = value
            self.reject(d)

    def test_rewrite_exact_range_and_original_context(self):
        for field, value in [('current_lines', [88, 88]), ('current_lines', [89, 89]), ('original_lines', [88, 89]),
                             ('disposition', 'mapped'), ('obligation_ids', ['new-rule']), ('reason', 'new admission')]:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][19][field] = value
            self.reject(d)

    def test_original_kind_heading_reason_links_preserved(self):
        for field, value in [('kind', 'rule'), ('section', 'all rules'), ('disposition', 'passed'),
                             ('reason', 'r34 passed'), ('obligation_ids', ['invented'])]:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][0][field] = value
            self.reject(d)

    def test_r31_source_set_complete_ordered(self):
        for action in [lambda rows: rows.pop(), lambda rows: rows.append(rows[0]), lambda rows: rows.reverse()]:
            d = copy.deepcopy(self.good)
            action(d['oad_rows'])
            self.reject(d)

    def test_r31_original_revision_state_leaf_case_note(self):
        for field, value in [('blueprint_revision', m.base.CURRENT), ('source_kind', 'new'), ('section', 'all rules'),
                             ('disposition', 'passed'), ('obligation_ids', ['new']), ('case_ids', ['current-passed']),
                             ('note', 'current admitted'), ('relation', 'semantic_migration')]:
            d = copy.deepcopy(self.good)
            d['oad_rows'][-1][field] = value
            self.reject(d)

    def test_added_region_exact_all_and_only_refs(self):
        for action in [lambda ids: ids.pop(), lambda ids: ids.append('OR31-S046'), lambda ids: ids.reverse()]:
            d = copy.deepcopy(self.good)
            action(d['new_region']['source_ids'])
            self.reject(d)
        self.data['new_region']['current_lines'] = [105, 144]
        self.reject()

    def test_added_region_not_semantic_or_current_proof(self):
        for value in ['all obligations migrated', 'current lawful read proven', 'r31 cases now passed']:
            d = copy.deepcopy(self.good)
            d['new_region']['meaning'] = value
            self.reject(d)

    def test_empty_selection_not_na_or_full_coverage(self):
        for value in ['N/A', 'no dependencies', 'all semantics covered']:
            d = copy.deepcopy(self.good)
            d['empty_profile_scope']['meaning'] = value
            self.reject(d)
        self.data['empty_profile_scope']['tables'].append('oad')
        self.reject()

    def test_original_obligation_set_and_order(self):
        for action in [lambda ids: ids.pop(), lambda ids: ids.append(ids[0]), lambda ids: ids.reverse(),
                       lambda ids: ids.__setitem__(0, 'invented')]:
            d = copy.deepcopy(self.good)
            action(d['retained_obligation_scope']['obligation_ids'])
            self.reject(d)

    def test_original_gap_status_ref_and_scope(self):
        for field, value in [('implementation_status', 'passed'), ('implementation_status', 'blueprint_blocked'),
                             ('implementation_ref', 'implemented'), ('source_table', 'new-r34.csv'),
                             ('meaning', 'all producers and first-issuance current proved')]:
            d = copy.deepcopy(self.good)
            d['retained_obligation_scope'][field] = value
            self.reject(d)

    def test_independent_current_choice(self):
        for field, value in [('blueprint_revision', m.base.OLD), ('authority', 'package'), ('record_digest', 'none')]:
            d = copy.deepcopy(self.good)
            d['current_choice'][field] = value
            self.reject(d)

    def test_input_set_and_all_pin_drift(self):
        for name in self.raw:
            raw = dict(self.raw)
            raw[name] += b'\n'
            self.reject(raw=raw)
        raw = dict(self.raw)
        raw.pop('0031')
        self.reject(raw=raw)
        raw = dict(self.raw)
        raw['unreviewed'] = b'new'
        self.reject(raw=raw)

    def test_unknown_fields_and_all_proof_flags(self):
        for field in [None, 'legacy_rows', 'oad_rows', 'new_region', 'empty_profile_scope', 'retained_obligation_scope', 'current_choice']:
            d = copy.deepcopy(self.good)
            target = d if field is None else d[field][0] if field in ['legacy_rows', 'oad_rows'] else d[field]
            target['extra'] = None
            self.reject(d)
        for flag in self.good['proof_flags']:
            d = copy.deepcopy(self.good)
            d['proof_flags'][flag] = True
            self.reject(d)
        self.data['proof_flags']['c2_or_c3_closed'] = 0
        self.reject()

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            m.base.decode(b'{"member":1,"member":2}\n')

    def test_roundtrip_no_mutation(self):
        saved = copy.deepcopy(self.data)
        decoded = m.base.decode((json.dumps(self.data, ensure_ascii=False) + '\n').encode())
        m.validate(decoded, self.raw)
        self.assertEqual(decoded, saved)
        self.assertEqual(self.data, saved)


if __name__ == '__main__':
    unittest.main()
