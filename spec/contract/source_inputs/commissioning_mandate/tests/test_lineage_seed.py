"""Synthetic planned Lineage content; no legal source, one-use claim or actual write."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import unittest

import lineage_seed as s
import test_mandate as f


def bundle():
    mandate = f.declaration()
    b = mandate['binding']
    namespace = dict(source=deepcopy(b['initial_actor']['namespace_source']), scope='namespace-input-scope',
                     material=f.ref('namespace-material', 'fixture.material'), material_scope='namespace-material-scope')
    authentication = dict(source=deepcopy(b['initial_actor']['authentication_source']), scope='authentication-input-scope',
                          material=f.ref('authentication-material', 'fixture.material'), material_scope='authentication-material-scope')
    unrelated = dict(source=f.ref('unrelated-source'), scope='unrelated-scope',
                     material=f.ref('unrelated-material'), material_scope='unrelated-material-scope')
    b['sources'] = [namespace, unrelated, authentication]
    seed = dict(encoding='veronica-initial-lineage-seed-content-jcs-v1', binding=dict(
        operation='establish_initial_service_actor', mandate_identity=deepcopy(b['mandate_identity']),
        installation=b['installation'], state_allocation=b['state_allocation'], environment=b['environment'],
        blueprint=deepcopy(b['blueprint']), writer=deepcopy(b['owners']['lineage']),
        claim=dict(custody=deepcopy(b['claim']['custody']), reference=b['claim']['reference'],
                   idempotency=b['claim']['idempotency'], substep=b['claim']['substeps']['lineage']),
        initial_actor=deepcopy(b['initial_actor']), source_inputs=[deepcopy(namespace), deepcopy(authentication)]))
    return mandate, seed


def selected(mandate, seed):
    # The parent selects actual seed bytes. Tests can therefore isolate semantic
    # faults even when the outer byte-Digest comparison is internally consistent.
    mandate = deepcopy(mandate)
    raw = f.canonical(seed)
    mandate['binding']['seed_payloads']['lineage'] = f.sha(raw)
    return mandate, raw, f.canonical(f.expectation(selected=mandate))


def compare(mandate=None, seed=None, *, expected=None, observed_at=f.AT):
    if mandate is None:
        mandate, seed = bundle()
    chosen, raw, normal_expected = selected(mandate, seed)
    return s.compare(f.canonical(chosen), expectation_raw=normal_expected if expected is None else expected,
                     lineage_seed=raw, bp03_seed=f.BP03_SEED, observed_at=observed_at)


class LineageSeedTests(unittest.TestCase):
    def test_full_typed_chain_still_does_not_authorize(self):
        mandate, seed = bundle()
        self.assertEqual(s.encode(seed), f.canonical(seed))
        self.assertEqual(s.decode(f.canonical(seed)), seed)
        result = compare(mandate, seed)
        self.assertTrue(result.content_matches)
        self.assertEqual(result.consumer, f.L)
        self.assertEqual(result.unresolved, f.m.UNPROVEN)
        with self.assertRaises(TypeError):
            bool(result)
        with self.assertRaises(FrozenInstanceError):
            result.unresolved = ()

    def test_each_seed_field_is_required_and_strict(self):
        _, original = bundle()
        for path in f.object_members(original):
            with self.subTest(missing=path):
                value = deepcopy(original)
                parent, key = f.parent(value, path)
                del parent[key]
                with self.assertRaises(f.m.Rejection):
                    s.encode(value)
        for path in f.object_members(original):
            parent, key = f.parent(original, path)
            if type(parent[key]) is not str:
                continue
            with self.subTest(wrong_type=path):
                value = deepcopy(original)
                parent, key = f.parent(value, path)
                parent[key] = True
                with self.assertRaises(f.m.Rejection):
                    s.encode(value)

    def test_rehashed_seed_cannot_change_bound_fields(self):
        paths = [('mandate_identity', 'revision'), ('installation',), ('state_allocation',), ('environment',),
                 ('writer', 'boundary', 'identity', 'local_identity'),
                 ('claim', 'custody', 'identity', 'local_identity'), ('claim', 'reference'),
                 ('claim', 'idempotency'), ('claim', 'substep'),
                 ('initial_actor', 'identity', 'local_identity'), ('initial_actor', 'identity', 'namespace_owner'),
                 ('initial_actor', 'namespace_source', 'identity', 'local_identity'),
                 ('initial_actor', 'authentication_source', 'identity', 'local_identity'),
                 ('source_inputs', 0, 'scope'), ('source_inputs', 0, 'material_scope'),
                 ('source_inputs', 0, 'material', 'identity', 'namespace_owner')]
        for path in paths:
            with self.subTest(path=path):
                mandate, seed = bundle()
                parent, key = f.parent(seed['binding'], path)
                parent[key] += '-different'
                chosen, raw, expected = selected(mandate, seed)
                base = f.m.compare(f.canonical(chosen), expectation_raw=expected, consumer=f.L,
                                   lineage_seed=raw, bp03_seed=f.BP03_SEED, observed_at=f.AT)
                self.assertTrue(base.content_matches)  # Exact byte hash alone is insufficient.
                result = compare(mandate, seed)
                self.assertFalse(result.content_matches)
                self.assertIn('lineage_seed.'+path[0], result.mismatches)
                self.assertTrue(result.unresolved)

    def test_digest_mismatch_is_not_lost(self):
        mandate, seed = bundle()
        _, raw, expected = selected(mandate, seed)
        result = s.compare(f.canonical(mandate), expectation_raw=expected, lineage_seed=raw,
                           bp03_seed=f.BP03_SEED, observed_at=f.AT)
        self.assertFalse(result.content_matches)
        self.assertIn('lineage_seed', result.mismatches)
        self.assertIn('mandate_digest', result.mismatches)

    def test_source_inputs_are_complete_minimal_and_in_declared_order(self):
        for mode in ['missing', 'unrelated', 'reordered', 'missing-material-binding']:
            with self.subTest(mode=mode):
                mandate, seed = bundle()
                if mode == 'missing':
                    seed['binding']['source_inputs'].pop(0)
                elif mode == 'unrelated':
                    seed['binding']['source_inputs'].append(deepcopy(mandate['binding']['sources'][1]))
                elif mode == 'reordered':
                    seed['binding']['source_inputs'].reverse()
                else:
                    extra = deepcopy(mandate['binding']['sources'][0])
                    extra['material'] = f.ref('additional-namespace-material', 'fixture.material')
                    mandate['binding']['sources'].append(extra)
                result = compare(mandate, seed)
                self.assertFalse(result.content_matches)
                self.assertIn('lineage_seed.source_inputs', result.mismatches)
        mandate, seed = bundle()
        extra = deepcopy(mandate['binding']['sources'][0])
        extra['material'] = f.ref('additional-namespace-material', 'fixture.material')
        mandate['binding']['sources'].append(extra)
        seed['binding']['source_inputs'].append(deepcopy(extra))
        self.assertTrue(compare(mandate, seed).content_matches)

    def test_missing_mandate_source_cannot_be_filled_by_seed(self):
        mandate, seed = bundle()
        mandate['binding']['sources'].pop(2)
        result = compare(mandate, seed)
        self.assertFalse(result.content_matches)
        self.assertIn('lineage_seed.incomplete_source_inputs', result.mismatches)
        self.assertIn('lineage_seed.source_inputs', result.mismatches)

    def test_known_future_policy_or_self_cannot_supply_original_input(self):
        for mode in ['future-source', 'future-material', 'self-source']:
            with self.subTest(mode=mode):
                mandate, seed = bundle()
                b = mandate['binding']
                if mode == 'future-material':
                    b['sources'][0]['material'] = deepcopy(b['initial_policy']['planned'])
                    seed['binding']['source_inputs'][0]['material'] = deepcopy(b['sources'][0]['material'])
                else:
                    source = deepcopy(b['initial_policy']['planned']) if mode == 'future-source' else dict(
                        identity=dict(b['initial_actor']['identity'], revision='declared'), digest=f.sha(b'self-source'))
                    b['initial_actor']['authentication_source'] = deepcopy(source)
                    b['sources'][2]['source'] = deepcopy(source)
                    seed['binding']['initial_actor'] = deepcopy(b['initial_actor'])
                    seed['binding']['source_inputs'][1]['source'] = deepcopy(source)
                chosen, raw, expected = selected(mandate, seed)
                self.assertTrue(f.m.compare(f.canonical(chosen), expectation_raw=expected, consumer=f.L,
                                           lineage_seed=raw, bp03_seed=f.BP03_SEED, observed_at=f.AT).content_matches)
                result = compare(mandate, seed)
                self.assertFalse(result.content_matches)
                self.assertIn('lineage_seed.source_cycle', result.mismatches)

    def test_no_other_owner_fact_or_authorization_field(self):
        for field in ['bp03_policy', 'oad', 'workorder', 'grant', 'authorized', 'current',
                      'committed', 'eligible', 'mandate_digest', 'digest']:
            with self.subTest(field=field):
                _, seed = bundle()
                seed['binding'][field] = 'not-permitted'
                with self.assertRaises(f.m.Rejection):
                    s.encode(seed)
        _, seed = bundle()
        seed['binding']['writer']['authority'] = f.B
        with self.assertRaises(f.m.Rejection):
            s.encode(seed)
        _, seed = bundle()
        seed['binding']['operation'] = 'perform_business_operation'
        with self.assertRaises(f.m.Rejection):
            s.encode(seed)
        _, seed = bundle()
        seed['binding']['initial_actor']['kind'] = 'client_application_service_principal'
        with self.assertRaises(f.m.Rejection):
            s.encode(seed)

    def test_lineage_cannot_borrow_bp03_substep_or_expectation(self):
        mandate, seed = bundle()
        seed['binding']['claim']['substep'] = mandate['binding']['claim']['substeps']['bp03']
        self.assertIn('lineage_seed.claim', compare(mandate, seed).mismatches)
        mandate, seed = bundle()
        chosen, _, _ = selected(mandate, seed)
        result = compare(mandate, seed, expected=f.canonical(f.expectation(f.B, selected=chosen)))
        self.assertFalse(result.content_matches)
        self.assertIn('consumer', result.mismatches)

    def test_parent_currentness_gaps_and_expiry_cannot_be_cleared(self):
        result = compare()
        self.assertTrue(result.unresolved)
        expired = compare(observed_at='2026-11-03T00:00:00Z')
        self.assertFalse(expired.content_matches)
        self.assertIn('observed_window', expired.mismatches)
        self.assertTrue(expired.unresolved)
        self.assertEqual(result, compare())
        with self.assertRaises(TypeError):
            s.compare(b'anything', expectation_raw=b'anything', lineage_seed=b'anything',
                      bp03_seed=f.BP03_SEED, observed_at=f.AT, source_authenticated=True, current=True)

    def test_canonical_parser_resource_unicode_and_reference_guards(self):
        _, seed = bundle()
        raw = f.canonical(seed)
        for bad in [raw+b' ', b'\xef\xbb\xbf'+raw,
                    raw.replace(b'"encoding":', b'"encoding":"duplicate","encoding":', 1),
                    b'\xff', b' '*65537, b'['*40+b']'*40, raw.decode(), bytearray(raw)]:
            with self.subTest(kind=type(bad).__name__):
                with self.assertRaises(f.m.Rejection):
                    s.decode(bad)
        for value in ['*', 'current', 'noncanonical-e\u0301', 'trailing ', 'control\n']:
            _, seed = bundle()
            seed['binding']['installation'] = value
            with self.assertRaises(f.m.Rejection):
                s.encode(seed)
        _, seed = bundle()
        seed['binding']['source_inputs'][0]['source']['digest'] = 'sha256:'+'0'*64
        with self.assertRaises(f.m.Rejection):
            s.encode(seed)

    def test_same_source_can_fill_two_declared_roles_without_claim_authority(self):
        mandate, seed = bundle()
        mandate['binding']['initial_actor']['authentication_source'] = deepcopy(mandate['binding']['initial_actor']['namespace_source'])
        mandate['binding']['sources'] = [deepcopy(mandate['binding']['sources'][0])]
        seed['binding']['initial_actor'] = deepcopy(mandate['binding']['initial_actor'])
        seed['binding']['source_inputs'] = deepcopy(mandate['binding']['sources'])
        # This is declared content only; actual role applicability is still unknown.
        result = compare(mandate, seed)
        self.assertTrue(result.content_matches)
        self.assertTrue(result.unresolved)


if __name__ == '__main__':
    unittest.main()
