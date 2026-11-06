"""Requirement-based checks for exact member03 locators and preserved gaps."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('map03', Path(__file__).with_name('member03_map.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Member03Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = m.base.decode(m.MAP.read_bytes())
        cls.raw = m.inputs()

    def setUp(self):
        self.data = copy.deepcopy(self.good)

    def reject(self, data=None, raw=None):
        with self.assertRaises(ValueError):
            m.validate(self.data if data is None else data, self.raw if raw is None else raw)

    def test_actual_map_counts_and_open_state(self):
        r = m.validate(self.data, self.raw)
        self.assertEqual([r[k] for k in ['legacy_units', 'literal_equal', 'identity_changes', 'empty_source_tables', 'retained_producer_blockers']], [117, 116, 1, 4, 3])
        self.assertFalse(any(r['proof_flags'].values()))

    def test_missing_duplicate_and_reordered_units(self):
        for action in [lambda d: d['legacy_rows'].pop(), lambda d: d['legacy_rows'].append(d['legacy_rows'][0]), lambda d: d['legacy_rows'].reverse()]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_nonobject_insertions_all_positions(self):
        for position in [0, 50, 117]:
            for value in [None, False, []]:
                d = copy.deepcopy(self.good)
                d['legacy_rows'].insert(position, value)
                self.reject(d)

    def test_same_length_nonobject_replacement(self):
        for field in ['legacy_rows', 'producer_boundaries']:
            d = copy.deepcopy(self.good)
            d[field][-1] = None
            self.reject(d)

    def test_independent_current_choice_required(self):
        self.data['current_choice']['blueprint_revision'] = m.base.OLD
        self.reject()

    def test_identity_declaration_must_remain_explicit(self):
        next(r for r in self.data['legacy_rows'] if r['source_id'] == 'M03-U0003')['relation'] = 'literal_equal'
        self.reject()

    def test_line_types_bounds_and_wrong_position(self):
        for pair in [[True, 1], [1.0, 1], [0, 1], [2, 1], [1, 10000], [3, 3]]:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][0]['current_lines'] = pair
            self.reject(d)
        self.data['legacy_rows'][0]['original_lines'] = [True, 1]
        self.reject()

    def test_context_kind_disposition_and_old_links_preserved(self):
        for field, value in [('kind', 'changed'), ('section', 'all_rules'), ('disposition', 'passed'), ('obligation_ids', ['invented'])]:
            d = copy.deepcopy(self.good)
            d['legacy_rows'][0][field] = value
            self.reject(d)

    def test_empty_selection_is_never_not_applicable(self):
        for value in ['N/A', 'all dependencies absent', 'all semantics covered']:
            d = copy.deepcopy(self.good)
            d['empty_profile_scope']['meaning'] = value
            self.reject(d)

    def test_empty_selection_set_exact(self):
        self.data['empty_profile_scope']['tables'].pop()
        self.reject()

    def test_all_three_producer_gaps_required_and_not_closed(self):
        for action in [lambda d: d['producer_boundaries'].pop(), lambda d: d['producer_boundaries'][0].update(implementation_status='definition_gap'), lambda d: d['producer_boundaries'][1].update(implementation_ref='implemented')]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_cannot_invent_lifecycle_writer_or_drop_cross_adr_source(self):
        for field, value in [('authority_owner', 'Provider Lifecycle Authority'), ('source_units', 'M03-U0035'), ('case_negative', 'none')]:
            d = copy.deepcopy(self.good)
            d['producer_boundaries'][2][field] = value
            self.reject(d)

    def test_retention_is_not_new_global_issuer_decision(self):
        self.data['boundary_scope'] = 'No current issuer exists anywhere in r34'
        self.reject()

    def test_input_and_trace_drift_rejected(self):
        for name in ['0034', 'sources', 'obligations', 'grant', 'oad', 'provisioning', 'installation']:
            raw = dict(self.raw)
            raw[name] += b'\n'
            self.reject(raw=raw)

    def test_unknown_fields_and_proof_promotion(self):
        for action in [lambda d: d.update(extra=None), lambda d: d['legacy_rows'][0].update(extra=None), lambda d: d['proof_flags'].update(c2_or_c3_closed=True)]:
            d = copy.deepcopy(self.good)
            action(d)
            self.reject(d)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            m.base.decode(b'{"member":1,"member":2}\n')

    def test_json_roundtrip_without_mutation(self):
        saved = copy.deepcopy(self.data)
        decoded = m.base.decode((json.dumps(self.data, ensure_ascii=False) + '\n').encode())
        m.validate(decoded, self.raw)
        self.assertEqual(decoded, saved)
        self.assertEqual(self.data, saved)


if __name__ == '__main__':
    unittest.main()
