"""Requirement-based locator tests; no lifecycle or domain-case execution."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('map09', Path(__file__).with_name('member09_map.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Member09Tests(unittest.TestCase):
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
        self.assertEqual([r[k] for k in ['legacy_units', 'literal_equal', 'identity_changes',
                                        'empty_source_tables', 'retained_definition_gap_rows']], [61, 61, 0, 4, 367])
        self.assertFalse(any(r['proof_flags'].values()))

    def test_missing_duplicate_reordered_units(self):
        for action in [lambda d: d['legacy_rows'].pop(), lambda d: d['legacy_rows'].append(d['legacy_rows'][0]),
                       lambda d: d['legacy_rows'].reverse()]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_nonobject_insertions_front_middle_tail(self):
        for position in [0, 30, 61]:
            for value in [None, False, []]:
                d = copy.deepcopy(self.good)
                d['legacy_rows'].insert(position, value)
                self.reject(d)

    def test_same_length_nonobject_replacement(self):
        for position in [0, 30, 60]:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][position] = None
            self.reject(d)

    def test_all_relations_must_remain_literal(self):
        for value in ['snapshot_identity_change', 'ordinary_authorization_scope_rewrite', 'semantic_migration']:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][2]['relation'] = value
            self.reject(d)

    def test_exact_line_bounds_and_types(self):
        for field in ['original_lines', 'current_lines']:
            for pair in [[True, 1], [1.0, 1], [0, 1], [2, 1], [1, 324], [3, 3], [1, 2], [1]]:
                d = copy.deepcopy(self.good)
                d['legacy_rows'][0][field] = pair
                self.reject(d)

    def test_original_context_disposition_links_and_reason(self):
        for field, value in [('kind', 'rule'), ('section', 'Explicit initial public-target baseline'),
                             ('disposition', 'passed'), ('obligation_ids', ['invented']), ('reason', 'current passed')]:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][0][field] = value
            self.reject(d)

    def test_current_choice_is_independent(self):
        for field, value in [('blueprint_revision', m.base.OLD), ('authority', 'from-package'), ('record_digest', 'none')]:
            d = copy.deepcopy(self.good)
            d['current_choice'][field] = value
            self.reject(d)

    def test_empty_selection_not_na_or_full_coverage(self):
        for value in ['N/A', 'no dependencies', 'all lifecycle obligations covered', 'current source proven', 'zero public targets inferred from empty source tables']:
            d = copy.deepcopy(self.good)
            d['empty_profile_scope']['meaning'] = value
            self.reject(d)

    def test_empty_table_set_exact(self):
        self.data['empty_profile_scope']['tables'].pop()
        self.reject()

    def test_original_obligation_ids_complete_ordered(self):
        for action in [lambda ids: ids.pop(), lambda ids: ids.append(ids[0]), lambda ids: ids.reverse(),
                       lambda ids: ids.__setitem__(0, 'O-invented')]:
            d = copy.deepcopy(self.good)
            action(d['retained_obligation_scope']['obligation_ids'])
            self.reject(d)

    def test_definition_gap_and_none_preserved(self):
        for field, value in [('implementation_status', 'passed'), ('implementation_status', 'blueprint_blocked'),
                             ('implementation_ref', 'implemented'), ('source_table', 'r34-generated.csv')]:
            d = copy.deepcopy(self.good)
            d['retained_obligation_scope'][field] = value
            self.reject(d)

    def test_cannot_merge_admission_or_zero_target_scope(self):
        for value in ['Explicit zero targets exempt all Kernel obligations',
                      'BP05 Gate alone is formal admission', 'No current issuer exists anywhere in r34',
                      'Restricted tests are ordinary business and formal use']:
            d = copy.deepcopy(self.good)
            d['retained_obligation_scope']['meaning'] = value
            self.reject(d)

    def test_all_fixed_inputs_and_set_drift(self):
        for name in self.raw:
            raw = dict(self.raw)
            raw[name] += b'\n'
            self.reject(raw=raw)
        raw = dict(self.raw)
        raw.pop('obligations')
        self.reject(raw=raw)
        raw = dict(self.raw)
        raw['unreviewed'] = b'new'
        self.reject(raw=raw)

    def test_unknown_fields_and_proof_promotion(self):
        for field in [None, 'legacy_rows', 'empty_profile_scope', 'retained_obligation_scope', 'current_choice']:
            d = copy.deepcopy(self.good)
            target = d if field is None else d[field][0] if field == 'legacy_rows' else d[field]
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

    def test_json_roundtrip_no_mutation(self):
        saved = copy.deepcopy(self.data)
        decoded = m.base.decode((json.dumps(self.data, ensure_ascii=False) + '\n').encode())
        m.validate(decoded, self.raw)
        self.assertEqual(decoded, saved)
        self.assertEqual(self.data, saved)


if __name__ == '__main__':
    unittest.main()
