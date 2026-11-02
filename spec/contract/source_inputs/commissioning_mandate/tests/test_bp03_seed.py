"""Independent synthetic planned policy declarations; no original source or actual writer."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

import bp03_seed as s
import test_mandate as f
import test_lineage_seed as l


def bundle():
    mandate, left = l.bundle()
    b = mandate['binding']
    b['disclosures'][0]['source'] = deepcopy(b['sources'][0]['source'])
    right = dict(encoding='veronica-initial-bp03-seed-content-jcs-v1', binding=dict(
        operation='establish_initial_management_policy', mandate_identity=deepcopy(b['mandate_identity']),
        installation=b['installation'], state_allocation=b['state_allocation'], environment=b['environment'],
        blueprint=deepcopy(b['blueprint']), writer=deepcopy(b['owners']['bp03']),
        claim=dict(custody=deepcopy(b['claim']['custody']), reference=b['claim']['reference'],
                   idempotency=b['claim']['idempotency'], substep=b['claim']['substeps']['bp03']),
        initial_actor=deepcopy(b['initial_actor']), initial_policy=deepcopy(b['initial_policy']),
        source_inputs=deepcopy(b['sources']), disclosures=deepcopy(b['disclosures']),
        lineage_payload_digest=f.sha(f.canonical(left))))
    return mandate, left, right


def selected(mandate, left, right):
    # Independent fixture serialization; declared expectations intentionally select
    # the mutated envelope to expose semantic faults beyond raw hash comparison.
    chosen = deepcopy(mandate)
    lr, br = f.canonical(left), f.canonical(right)
    chosen['binding']['seed_payloads'] = dict(lineage=f.sha(lr), bp03=f.sha(br))
    return chosen, lr, br


def compare(mandate=None, left=None, right=None, *, lineage_expected=None, bp03_expected=None, observed_at=f.AT):
    if mandate is None:
        mandate, left, right = bundle()
    chosen, lr, br = selected(mandate, left, right)
    return s.compare_writers(f.canonical(chosen),
        lineage_expectation_raw=f.canonical(f.expectation(f.L, selected=chosen)) if lineage_expected is None else lineage_expected,
        bp03_expectation_raw=f.canonical(f.expectation(f.B, selected=chosen)) if bp03_expected is None else bp03_expected,
        lineage_seed=lr, bp03_seed=br, observed_at=observed_at)


class BP03SeedTests(unittest.TestCase):
    def test_complete_typed_chain_remains_unproven_and_non_authorizing(self):
        mandate, left, right = bundle()
        self.assertEqual(s.encode(right), f.canonical(right))
        self.assertEqual(s.decode(f.canonical(right)), right)
        result = compare(mandate, left, right)
        self.assertTrue(result.content_matches)
        self.assertEqual((result.lineage.consumer, result.bp03.consumer), (f.L, f.B))
        for comparison in (result, result.lineage, result.bp03):
            self.assertEqual(comparison.unresolved, f.m.UNPROVEN)
            with self.assertRaises(TypeError):
                bool(comparison)
            with self.assertRaises(FrozenInstanceError):
                comparison.unresolved = ()

    def test_each_required_field_and_exact_type(self):
        _, _, original = bundle()
        for path in f.object_members(original):
            with self.subTest(missing=path):
                value = deepcopy(original)
                parent, key = f.parent(value, path)
                del parent[key]
                with self.assertRaises(f.m.Rejection):
                    s.encode(value)
            parent, key = f.parent(original, path)
            if type(parent[key]) is str:
                with self.subTest(wrong_type=path):
                    value = deepcopy(original)
                    parent, key = f.parent(value, path)
                    parent[key] = True
                    with self.assertRaises(f.m.Rejection):
                        s.encode(value)

    def test_rehashed_envelope_cannot_hide_incorrect_policy_or_owner_bindings(self):
        paths = [('mandate_identity', 'revision'), ('installation',), ('state_allocation',), ('environment',),
                 ('writer', 'boundary', 'identity', 'local_identity'), ('claim', 'custody', 'identity', 'local_identity'),
                 ('claim', 'reference'), ('claim', 'idempotency'), ('claim', 'substep'),
                 ('initial_actor', 'identity', 'local_identity'), ('initial_actor', 'identity', 'namespace_owner'),
                 ('initial_policy', 'planned', 'identity', 'namespace_owner'),
                 ('initial_policy', 'planned', 'identity', 'revision'), ('initial_policy', 'actions', 0, 'action'),
                 ('initial_policy', 'actions', 0, 'scope'), ('source_inputs', 1, 'scope'),
                 ('source_inputs', 1, 'material', 'identity', 'local_identity'), ('source_inputs', 1, 'material_scope'),
                 ('disclosures', 0, 'recipient', 'identity', 'local_identity'), ('disclosures', 1, 'representation'),
                 ('disclosures', 2, 'representation')]
        for path in paths:
            with self.subTest(path=path):
                mandate, left, right = bundle()
                parent, key = f.parent(right['binding'], path)
                parent[key] += '-different'
                chosen, lr, br = selected(mandate, left, right)
                raw, expected = f.canonical(chosen), f.canonical(f.expectation(f.B, selected=chosen))
                self.assertTrue(f.m.compare(raw, expectation_raw=expected, consumer=f.B,
                                           lineage_seed=lr, bp03_seed=br, observed_at=f.AT).content_matches)
                result = compare(mandate, left, right)
                self.assertTrue(result.lineage.content_matches)
                self.assertFalse(result.bp03.content_matches)
                self.assertIn('bp03_seed.'+path[0], result.bp03.mismatches)
                self.assertEqual(result.unresolved, f.m.UNPROVEN)

    def test_all_declared_source_material_entries_and_order_are_bound(self):
        for mode in ('missing', 'extra', 'reorder'):
            with self.subTest(mode=mode):
                mandate, left, right = bundle()
                entries = right['binding']['source_inputs']
                if mode == 'missing':
                    del entries[1]  # Policy input outside Lineage's two selected roles.
                elif mode == 'extra':
                    entries.append(dict(source=f.ref('extra'), scope='extra-scope',
                                        material=f.ref('extra-material'), material_scope='extra-material-scope'))
                else:
                    entries.reverse()
                self.assertIn('bp03_seed.source_inputs', compare(mandate, left, right).bp03.mismatches)
        mandate, left, right = bundle()
        extra = deepcopy(mandate['binding']['sources'][1])
        extra['material'] = f.ref('second-policy-material')
        mandate['binding']['sources'].append(extra)
        right['binding']['source_inputs'] = deepcopy(mandate['binding']['sources'])
        self.assertTrue(compare(mandate, left, right).content_matches)
        right['binding']['source_inputs'].pop()
        self.assertFalse(compare(mandate, left, right).content_matches)

    def test_missing_original_actor_sources_cannot_be_filled_by_seed(self):
        for missing in ('namespace_source', 'authentication_source', 'both'):
            with self.subTest(missing=missing):
                mandate, left, right = bundle()
                actor = mandate['binding']['initial_actor']
                refs = [actor[k] for k in ('namespace_source', 'authentication_source') if missing in (k, 'both')]
                mandate['binding']['sources'] = [e for e in mandate['binding']['sources'] if e['source'] not in refs]
                # Still nonempty: an unrelated declared policy source remains.
                right['binding']['source_inputs'] = deepcopy(mandate['binding']['sources'])
                result = compare(mandate, left, right)
                self.assertIn('bp03_seed.incomplete_source_inputs', result.bp03.mismatches)
                self.assertFalse(result.content_matches)

    def test_future_policy_or_unissued_actor_is_not_independent_policy_input(self):
        for role in ('source', 'material'):
            for target in ('policy', 'actor'):
                with self.subTest(role=role, target=target):
                    mandate, left, right = bundle()
                    b = mandate['binding']
                    ref = deepcopy(b['initial_policy']['planned']) if target == 'policy' else dict(
                        identity={**b['initial_actor']['identity'], 'revision':'staged'}, digest=f.sha(b'staged-actor'))
                    b['sources'][1][role] = ref
                    right['binding']['source_inputs'] = deepcopy(b['sources'])
                    result = compare(mandate, left, right)
                    self.assertTrue(result.lineage.content_matches)
                    self.assertIn('bp03_seed.source_cycle', result.bp03.mismatches)

    def test_disclosure_closure_cannot_omit_add_or_reorder(self):
        for mode in ('missing', 'extra', 'reorder'):
            mandate, left, right = bundle()
            entries = right['binding']['disclosures']
            if mode == 'missing':
                # Keep all phase schema requirements: omit an additional input entry.
                extra = deepcopy(entries[0]);extra['representation'] += '-second'
                mandate['binding']['disclosures'].append(extra)
            elif mode == 'extra':
                extra = deepcopy(entries[0]);extra['representation'] += '-extra';entries.append(extra)
            else:
                entries.reverse()
            with self.subTest(mode=mode):
                self.assertIn('bp03_seed.disclosures', compare(mandate, left, right).bp03.mismatches)

    def test_no_cross_owner_substep_or_committed_authority_fields(self):
        mandate, left, right = bundle()
        right['binding']['claim']['substep'] = mandate['binding']['claim']['substeps']['lineage']
        self.assertIn('bp03_seed.claim', compare(mandate, left, right).bp03.mismatches)
        for field in ('authorized', 'current', 'committed_lineage_result', 'own_digest', 'mandate_digest',
                      'oad', 'commercial_grant', 'closure', 'audit_receipt'):
            with self.subTest(field=field):
                _, _, value = bundle();value['binding'][field] = True
                with self.assertRaises(f.m.Rejection):
                    s.encode(value)
        for path, value in [(('operation',), 'issue_execution_grant'), (('writer', 'authority'), f.L),
                            (('initial_actor', 'kind'), 'client_application_service_principal')]:
            _, _, right = bundle();parent, key = f.parent(right['binding'], path);parent[key] = value
            with self.assertRaises(f.m.Rejection):
                s.encode(right)

    def test_lineage_byte_dependency_cannot_borrow_other_payload(self):
        mandate, left, right = bundle()
        right['binding']['lineage_payload_digest'] = f.sha(b'other-Lineage-content')
        result = compare(mandate, left, right)
        self.assertTrue(result.lineage.content_matches)
        self.assertIn('bp03_seed.lineage_payload_digest', result.bp03.mismatches)
        mandate, left, right = bundle()
        left['binding']['installation'] = 'other-installation'
        right['binding']['lineage_payload_digest'] = f.sha(f.canonical(left))
        result = compare(mandate, left, right)
        self.assertTrue(result.bp03.content_matches)
        self.assertFalse(result.lineage.content_matches)
        self.assertFalse(result.content_matches)  # BP03 matching cannot hide the Lineage fault.

    def test_independent_expectations_cannot_borrow_consumer_or_binding(self):
        mandate, left, right = bundle();chosen, lr, br = selected(mandate, left, right)
        le = f.canonical(f.expectation(f.L, selected=chosen))
        result = compare(mandate, left, right, bp03_expected=le)
        self.assertTrue(result.lineage.content_matches)
        self.assertEqual(result.bp03.mismatches, ('consumer',))
        changed = f.expectation(f.L, selected=chosen);changed['binding']['environment'] += '-different'
        result = compare(mandate, left, right, lineage_expected=f.canonical(changed))
        self.assertIn('binding.environment', result.lineage.mismatches)
        self.assertTrue(result.bp03.content_matches)
        with self.assertRaises(TypeError):
            s.compare_writers(f.canonical(chosen), lineage_expectation_raw=le,
                              lineage_seed=lr, bp03_seed=br, observed_at=f.AT)

    def test_base_mismatches_are_retained_with_semantic_mismatches(self):
        mandate, left, right = bundle();right['binding']['initial_policy']['actions'][0]['scope'] += '-different'
        chosen, lr, br = selected(mandate, left, right)
        expected = f.expectation(f.B, selected=chosen);expected['mandate_digest'] = 'sha256:'+'0'*64
        result = compare(mandate, left, right, bp03_expected=f.canonical(expected), observed_at='2026-11-03T00:00:00Z')
        self.assertIn('observed_window', result.lineage.mismatches)
        self.assertIn('observed_window', result.bp03.mismatches)
        self.assertIn('mandate_digest', result.bp03.mismatches)
        self.assertIn('bp03_seed.initial_policy', result.bp03.mismatches)
        raw=f.canonical(chosen);expected=f.canonical(f.expectation(f.B, selected=chosen))
        mismatched = s.compare(raw, expectation_raw=expected, lineage_seed=lr+b' ', bp03_seed=br, observed_at=f.AT)
        self.assertIn('lineage_seed', mismatched.mismatches)
        self.assertIn('bp03_seed.lineage_payload_digest', mismatched.mismatches)

    def test_replay_time_and_positive_flags_never_establish_current_authority(self):
        self.assertEqual(compare(), compare())
        expired = compare(observed_at='2026-11-03T00:00:00Z')
        self.assertFalse(expired.content_matches)
        for value in (expired, expired.lineage, expired.bp03):
            self.assertEqual(value.unresolved, f.m.UNPROVEN)
        mandate, left, right=bundle();chosen, lr, br=selected(mandate,left,right)
        with self.assertRaises(TypeError):
            s.compare(f.canonical(chosen), expectation_raw=f.canonical(f.expectation(f.B,selected=chosen)),
                      lineage_seed=lr,bp03_seed=br,observed_at=f.AT,authenticated=True,current=True)

    def test_bounded_canonical_codec_and_reference_consistency(self):
        _, _, value = bundle();raw=f.canonical(value)
        for bad in (raw+b' ', b'\xef\xbb\xbf'+raw, b'\xff', b' '*65537, b'['*40+b']'*40,
                    raw.replace(b'"encoding":',b'"encoding":"duplicate","encoding":',1), raw.decode(),bytearray(raw)):
            with self.subTest(kind=type(bad).__name__):
                with self.assertRaises(f.m.Rejection):
                    s.decode(bad)
        for text in ('*','scope-*','current','noncanonical-e\u0301','trailing ','control\n'):
            _, _, value=bundle();value['binding']['initial_policy']['actions'][0]['scope']=text
            with self.assertRaises(f.m.Rejection):
                s.encode(value)
        _, _, value=bundle()
        value['binding']['source_inputs'][0]['source']['digest']='sha256:'+'0'*64
        with self.assertRaises(f.m.Rejection):
            s.encode(value)

    def test_seed_arrays_preserve_closed_nonempty_unique_budgets(self):
        for path in (('source_inputs',),('disclosures',),('initial_policy','actions')):
            for mode in ('empty','duplicate','oversize'):
                _, _, value=bundle();parent,key=f.parent(value['binding'],path);entry=parent[key][0]
                parent[key]=[] if mode=='empty' else [deepcopy(entry) for _ in range(17 if mode=='oversize' else 2)]
                with self.subTest(path=path,mode=mode):
                    with self.assertRaises(f.m.Rejection):
                        s.encode(value)

    def test_declared_policy_and_source_locations_are_never_fetched_or_executed(self):
        mandate,left,right=bundle()
        mandate['binding']['initial_policy']['actions'][0]['action']='declared-management-label'
        right['binding']['initial_policy']=deepcopy(mandate['binding']['initial_policy'])
        mandate['binding']['sources'][1]['source']['identity']['local_identity']='https://not-a-source.invalid/private'
        right['binding']['source_inputs']=deepcopy(mandate['binding']['sources'])
        with patch('socket.socket',side_effect=AssertionError('network forbidden')):
            result=compare(mandate,left,right)
        self.assertTrue(result.content_matches)
        self.assertEqual(result.unresolved,f.m.UNPROVEN)
        with self.assertRaises(TypeError):
            bool(result)


if __name__ == '__main__':
    unittest.main()
