"""Fixed-source reconciliation cases; no domain, source service or Gate execution."""
import copy
import csv
import importlib.util
import io
import json
from pathlib import Path
import unittest

_spec = importlib.util.spec_from_file_location('remaining_map', Path(__file__).with_name('remaining_map.py'))
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)


class RemainingMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = m.inputs()
        cls.data = m.base.decode(m.MAP.read_bytes())

    def reject(self, change):
        candidate = copy.deepcopy(self.data)
        change(candidate)
        with self.assertRaises(ValueError):
            m.validate(candidate, self.raw)

    def test_normal_scope_and_old_graph(self):
        r = m.validate(self.data, self.raw)
        self.assertEqual((r['remaining_original_units'], r['current_located_original_units'], r['historical_superseded_units']), (1720, 1667, 53))
        self.assertEqual(r['literal_adr_frames'], 58)
        self.assertEqual(r['profile_relations'], {'literal_equal': 268, 'identity_revision_change': 9, 'text_changed': 2})
        self.assertEqual(r['legacy_graph'], {'revision': 'veronica-blueprint-kernel-v1-revision-0029', 'sources': 2813,
                         'obligations': 7549, 'forward_and_reverse_edges': 13479,
                         'implementation_status_counts': {'definition_gap': 6484, 'reference_only': 134, 'migration_required': 918, 'blueprint_blocked': 13}})
        self.assertIsNone(r['current_unique_atomic_obligation_total'])
        self.assertTrue(r['direct_impact_is_not_transitive_closure'])
        self.assertTrue(all(type(v) is bool and v is False for v in r['proof_flags'].values()))

    def test_direct_impact_from_original_reverse_links(self):
        # Expected changed source groups come from r34's explicit replacements
        # and six README changes, not from the validator's computed affected set.
        expected = set()
        replaced = {'ADR-BP03-001-R1', 'ADR-BP03R2-001-R1'}
        changed_readme = {'MR-U0001', 'MR-U0002', 'MR-U0003', 'MR-U0023', 'MR-U0041', 'MR-U0043'}
        for name, value in self.raw.items():
            if not name.endswith(':sources'):
                continue
            for row in csv.DictReader(io.StringIO(value.decode())):
                if row['adr_id'] in replaced or row['unit_id'] in changed_readme:
                    expected.update(v for v in row['obligation_ids'].split('|') if v)
        self.assertEqual(m.validate(self.data, self.raw)['direct_legacy_obligations_requiring_semantic_review'], sorted(expected))

    def test_complete_current_member_text_from_primary_metadata(self):
        r = m.validate(self.data, self.raw)
        readme = self.raw['current:README.md'].decode()
        names = [line.rsplit('/', 1)[1] for line in readme.splitlines() if line.startswith('  - spec/blueprint/revisions/')]
        self.assertEqual(len(names), 15)
        expected = {name: sum(bool(line.strip()) for line in self.raw['current:' + name].decode().splitlines()) for name in names}
        self.assertEqual(r['current_nonempty_text_located_by_member'], expected)

    def test_absent_heading_is_not_a_context_change(self):
        r = m.validate(self.data, self.raw)
        self.assertEqual(r['context_changed_original_units'], ['MR-U0001', 'MR-U0002', 'MR-U0003'])
        self.assertEqual(r['declaration_value_changed_units'], ['MD-U0027', 'MD-U0033', 'MD-U0089', 'MD-U0095'])

    def test_original_profile_links_and_scope_are_preserved(self):
        report = m.validate(self.data, self.raw)
        selected = {r['source_id']: r for r in report['profile_changed_source_scope']}
        self.assertEqual(set(selected), {'OR31-S053', 'OP33-S088'})
        for name, sid in [('oad', 'OR31-S053'), ('provisioning', 'OP33-S088')]:
            original = next(r for r in csv.DictReader(io.StringIO(self.raw['profile:' + name].decode())) if r['source_id'] == sid)
            self.assertEqual(selected[sid]['original_disposition'], original['disposition'])
            self.assertEqual(selected[sid]['original_obligation_ids'], original['obligation_ids'].split('|'))
            self.assertEqual(selected[sid]['original_case_ids'], original['case_ids'].split('|'))

    def test_missing_duplicate_extra_and_reordered_sets(self):
        for field in ('readme_rows', 'literal_adrs', 'superseded_adrs', 'declaration_rows', 'declaration_additions', 'profile_rows'):
            changes = [lambda d, f=field: d[f].pop(),
                       lambda d, f=field: d[f].__setitem__(-1, copy.deepcopy(d[f][0])),
                       lambda d, f=field: d[f].append(copy.deepcopy(d[f][-1])),
                       lambda d, f=field: d[f].reverse()]
            for change in changes:
                with self.subTest(field=field, change=change):
                    self.reject(change)

    def test_non_object_rows_at_front_middle_and_tail(self):
        for field in ('readme_rows', 'literal_adrs', 'declaration_rows', 'profile_rows'):
            for index in (0, len(self.data[field]) // 2, -1):
                with self.subTest(field=field, index=index):
                    self.reject(lambda d, f=field, i=index: d[f].__setitem__(i, None))

    def test_exact_line_bound_types(self):
        for value in ([True, True], [1.0, 1.0], ['1', '1'], [0, 1], [1, 999999], [2, 1], [1]):
            for key in ('original_lines', 'current_lines'):
                with self.subTest(value=value, key=key):
                    self.reject(lambda d, v=value, k=key: d['readme_rows'][0].__setitem__(k, v))
        self.reject(lambda d: d['member_segments'][0]['segments'][0].__setitem__('old_lines', [True, 155]))
        self.reject(lambda d: d['member_segments'][0]['segments'][0].__setitem__('current_lines', [True, 155]))

    def test_readme_change_is_not_literal_or_arbitrary_range(self):
        self.reject(lambda d: d['readme_rows'][2].__setitem__('relation', 'literal_equal'))
        self.reject(lambda d: d['readme_rows'][2].__setitem__('current_lines', [8, 11]))
        self.reject(lambda d: d['readme_rows'][2].__setitem__('disposition', 'current_semantics_proven'))

    def test_literal_frame_identity_and_range(self):
        self.reject(lambda d: d['literal_adrs'][0].__setitem__('adr_id', 'ADR-BP03-001-R6'))
        self.reject(lambda d: d['literal_adrs'][0]['current_lines'].__setitem__(0, d['literal_adrs'][0]['current_lines'][0] + 1))

    def test_superseded_leaves_are_not_rebound(self):
        self.reject(lambda d: d['superseded_adrs'][0].__setitem__('legacy_leaf_mapping', 'literal_equal'))
        self.reject(lambda d: d['superseded_adrs'][0].__setitem__('current_lines', d['superseded_adrs'][0]['current_context_lines']))
        self.reject(lambda d: d['superseded_adrs'][0].__setitem__('current_adr', 'ADR-BP03-001-R1'))

    def test_declaration_inherited_effective_roles_do_not_mix(self):
        inherited = next(i for i, r in enumerate(self.data['declaration_rows']) if r['source_id'] == 'MD-U0027')
        effective = next(r for r in self.data['declaration_rows'] if r['source_id'] == 'MD-U0089')
        self.reject(lambda d: d['declaration_rows'][inherited].__setitem__('current_lines', effective['current_lines']))
        self.reject(lambda d: d['declaration_rows'][inherited].__setitem__('relation', 'literal_equal'))
        self.reject(lambda d: d['declaration_additions'][0].__setitem__('meaning', 'new effective ADR; C2 complete'))

    def test_profile_changes_cannot_claim_literal_or_identity_equivalence(self):
        for sid, relation in [('OR31-S053', 'literal_equal'), ('OP33-S088', 'identity_revision_change'), ('G30-S068', 'literal_equal')]:
            index = next(i for i, r in enumerate(self.data['profile_rows']) if r['source_id'] == sid)
            with self.subTest(source=sid):
                self.reject(lambda d, i=index, r=relation: d['profile_rows'][i].__setitem__('relation', r))

    def test_repeated_profile_table_lines_are_bound_to_the_right_section(self):
        for sid, wrong in [('OR31-S054', [79, 79]), ('OR31-S055', [80, 80])]:
            index = next(i for i, r in enumerate(self.data['profile_rows']) if r['source_id'] == sid)
            self.reject(lambda d, i=index, v=wrong: d['profile_rows'][i].__setitem__('current_lines', v))

    def test_fixed_input_set_and_content_drift(self):
        for key in ('current:DECISIONS.md', 'bp00:obligations', 'prior:0'):
            altered = dict(self.raw)
            altered[key] += b'\n'
            with self.subTest(key=key), self.assertRaises(ValueError):
                m.validate(self.data, altered)
        for key in ('missing', 'extra'):
            altered = dict(self.raw)
            if key == 'missing':
                altered.pop('current:README.md')
            else:
                altered['discovered_latest'] = b'anything\n'
            with self.assertRaises(ValueError):
                m.validate(self.data, altered)

    def test_selected_tuple_false_flags_and_unknown_fields(self):
        self.reject(lambda d: d['current_choice'].__setitem__('blueprint_revision', 'veronica-blueprint-kernel-v1-revision-0035'))
        self.reject(lambda d: d.__setitem__('legacy_revision', 'veronica-blueprint-kernel-v1-revision-0034'))
        self.reject(lambda d: d.__setitem__('legacy_graph', {'implementation_status': 'passed'}))
        for flag in self.data['proof_flags']:
            self.reject(lambda d, f=flag: d['proof_flags'].__setitem__(f, True))
            self.reject(lambda d, f=flag: d['proof_flags'].__setitem__(f, 0))

    def test_duplicate_json_keys_and_round_trip(self):
        encoded = json.dumps(self.data) + '\n'
        duplicate = encoded.replace('"purpose":', '"purpose": null, "purpose":', 1)
        with self.assertRaises(ValueError):
            m.base.decode(duplicate.encode())
        decoded = m.base.decode((json.dumps(self.data, sort_keys=True) + '\n').encode())
        self.assertEqual(m.validate(decoded, self.raw), m.validate(self.data, self.raw))


if __name__ == '__main__':
    unittest.main()
