"""Contract-independent tests for exact Repository source positioning."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('map01', Path(__file__).with_name('member01_map.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class Member01Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = m.base.decode(m.MAP.read_bytes())
        cls.source = m.inputs()

    def setUp(self):
        self.data = copy.deepcopy(self.good)

    def reject(self, data=None, raw=None):
        with self.assertRaises(ValueError):
            m.validate(self.data if data is None else data, self.source if raw is None else raw)

    def test_actual_map_normal_result(self):
        r = m.validate(self.data, self.source)
        self.assertEqual([r[k] for k in ['legacy_units', 'literal_equal', 'identity_changes', 'changed_authorization_rows', 'prior_profile_records', 'prior_profile_changed_rows', 'added_regions']], [162, 160, 1, 1, 19, 2, 5])
        self.assertFalse(any(r['proof_flags'].values()))

    def test_legacy_missing_duplicate_and_out_of_order(self):
        for action in [lambda d: d['legacy_rows'].pop(), lambda d: d['legacy_rows'].append(d['legacy_rows'][0]), lambda d: d['legacy_rows'].reverse()]:
            with self.subTest(action=action):
                d = copy.deepcopy(self.good)
                action(d)
                self.reject(d)

    def test_nonobject_front_middle_tail_in_both_row_types(self):
        for profile in [None, 'grant']:
            for value in [None, False, []]:
                for placement in ['front', 'middle', 'tail']:
                    with self.subTest(profile=profile, value=value, placement=placement):
                        d = copy.deepcopy(self.good)
                        rows = d['legacy_rows'] if profile is None else d['prior_profiles'][profile]
                        rows.insert({'front': 0, 'middle': len(rows) // 2, 'tail': len(rows)}[placement], value)
                        self.reject(d)

    def test_exact_length_nonobject_replacement(self):
        for key in [None, 'installation']:
            d = copy.deepcopy(self.good)
            rows = d['legacy_rows'] if key is None else d['prior_profiles'][key]
            rows[-1] = None
            self.reject(d)

    def test_current_choice_not_request_selected(self):
        self.data['current_choice']['blueprint_revision'] = m.base.OLD
        self.reject()

    def test_identity_change_cannot_be_literal(self):
        next(r for r in self.data['legacy_rows'] if r['source_id'] == 'M01-U0004')['relation'] = 'literal_equal'
        self.reject()

    def test_all_three_changed_authorization_links_remain_changed(self):
        for place, identity in [(None, 'M01-U0017'), ('grant', 'G30-S005'), ('oad', 'OR31-S002')]:
            with self.subTest(identity=identity):
                d = copy.deepcopy(self.good)
                rows = d['legacy_rows'] if place is None else d['prior_profiles'][place]
                next(r for r in rows if r['source_id'] == identity)['relation'] = 'literal_equal'
                self.reject(d)

    def test_duplicate_table_markers_need_correct_context(self):
        self.data['legacy_rows'][37]['current_lines'] = [239, 239]
        self.reject()

    def test_bool_float_zero_reversed_and_excess_line_bounds(self):
        for pair in [[True, 1], [1.0, 1], [0, 1], [2, 1], [1, 10000]]:
            with self.subTest(pair=pair):
                d = copy.deepcopy(self.good)
                d['legacy_rows'][0]['current_lines'] = pair
                self.reject(d)
        self.data['legacy_rows'][0]['original_lines'] = [True, 1]
        self.reject()

    def test_existing_profile_identity_scope_and_leaf_preserved(self):
        for field, value in [('source_id', 'made-up'), ('disposition', 'passed'), ('obligation_ids', []), ('context', 'all_member_proven')]:
            with self.subTest(field=field):
                d = copy.deepcopy(self.good)
                d['prior_profiles']['grant'][0][field] = value
                self.reject(d)

    def test_retained_installation_dependency_stays_open(self):
        self.data['prior_profiles']['installation'][1]['disposition'] = 'traced'
        self.reject()

    def test_added_region_missing_wrong_link_or_whole_semantic_claim(self):
        for action in [lambda d: d['added_regions'].pop(), lambda d: d['added_regions'][0].update(refs=['grant:G30-S005']), lambda d: d['added_regions'][1].update(scope='whole_member_passed')]:
            with self.subTest(action=action):
                d = copy.deepcopy(self.good)
                action(d)
                self.reject(d)

    def test_input_member_and_prior_table_drift(self):
        for name in ['0034', '0031', 'installation', 'oad']:
            with self.subTest(name=name):
                raw = dict(self.source)
                raw[name] += b'\n'
                self.reject(raw=raw)

    def test_unknown_field_and_proof_promotion(self):
        for action in [lambda d: d.update(extra=None), lambda d: d['legacy_rows'][0].update(extra=None), lambda d: d['proof_flags'].update(c2_or_c3_closed=True), lambda d: d.update(changed_row_scope='complete')]:
            with self.subTest(action=action):
                d = copy.deepcopy(self.good)
                action(d)
                self.reject(d)

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            m.base.decode(b'{"member":1,"member":2}\n')

    def test_json_roundtrip_and_no_input_mutation(self):
        saved = copy.deepcopy(self.data)
        decoded = m.base.decode((json.dumps(self.data, ensure_ascii=False) + '\n').encode())
        m.validate(decoded, self.source)
        self.assertEqual(decoded, saved)
        self.assertEqual(self.data, saved)


if __name__ == '__main__':
    unittest.main()
