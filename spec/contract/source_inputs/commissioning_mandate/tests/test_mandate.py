"""Synthetic original declarations only; no real delegation, authentication or use."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import mandate as m

L, B = 'Lineage Authority', 'BP03 Authorization Authority'
AT = '2026-11-02T08:00:00Z'
LINEAGE_SEED, BP03_SEED = b'synthetic Lineage seed', b'synthetic BP03 seed'


def sha(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def canonical(value):
    # Independent fixture bytes: ASCII property names, strings/objects/arrays only.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf8')


def identity(name, owner='fixture.external', *, versioned=True):
    value = dict(space='fixture.control', namespace_owner=owner, local_identity=name)
    if versioned:
        value['revision'] = 'one'
    return value


def ref(name, owner='fixture.external'):
    return dict(identity=identity(name, owner), digest=sha(('synthetic '+name).encode()))


def declaration():
    return dict(encoding='veronica-commissioning-mandate-content-jcs-v1', binding=dict(
        mandate_identity=identity('mandate'),
        issuer=dict(authority='fixture.external', designation=ref('designation', 'fixture.organization'),
                    principal=ref('commissioner'), verifier=ref('verifier', 'fixture.material')),
        installation='installation-one', state_allocation='allocation-one', environment='nonproduction',
        owners=dict(lineage=dict(authority=L, boundary=ref('lineage-boundary')),
                    bp03=dict(authority=B, boundary=ref('bp03-boundary'))),
        blueprint=dict(revision='veronica-blueprint-kernel-v1-revision-0034',
                       digest='sha256:8f5fdb3099f2f55b912b142bf433e78eacdd1dad438e22350c1bea040c11308b'),
        initial_actor=dict(kind='veronica_service_actor', identity=identity('initial-service', L, versioned=False),
                           namespace_source=ref('namespace-delegation'), authentication_source=ref('identity-source', L)),
        sources=[dict(source=ref('input-source', L), scope='source-scope-one',
                      material=ref('source-material', 'fixture.material'), material_scope='material-scope-one')],
        initial_policy=dict(planned=ref('planned-policy', B), actions=[dict(action='exact-management-action', scope='management-scope-one')]),
        disclosures=[dict(source=ref('input-source', L), recipient=ref('seed-reader'), representation='exact-input', phase='input', action='read'),
                     dict(source=ref('staged-result', L), recipient=ref('handoff-reader'), representation='exact-final-result', phase='handoff', action='read'),
                     dict(source=ref('audit-metadata'), recipient=ref('audit-recipient'), representation='exact-audit-metadata', phase='audit_metadata', action='append')],
        validity=dict(not_before='2026-11-02T00:00:00Z', not_after='2026-11-03T00:00:00Z'),
        revocation_inputs=[ref('revocation-current')],
        claim=dict(custody=ref('custody-current'), reference='claim-one', idempotency='request-one',
                   substeps=dict(lineage='lineage-step', bp03='bp03-step')),
        seed_payloads=dict(lineage=sha(LINEAGE_SEED), bp03=sha(BP03_SEED))))


def expectation(consumer=L, *, selected=None):
    # Defaults are independently selected fixed fixture declarations, never the mutated actual input.
    selected = declaration() if selected is None else deepcopy(selected)
    return dict(encoding='veronica-commissioning-mandate-expectation-jcs-v1', consumer=consumer,
                mandate_digest=sha(canonical(selected)), binding=deepcopy(selected['binding']))


def compare(raw=None, expected=None, consumer=L, **options):
    return m.compare(canonical(declaration()) if raw is None else raw,
                     expectation_raw=canonical(expectation(consumer)) if expected is None else expected,
                     consumer=consumer, lineage_seed=options.get('lineage_seed', LINEAGE_SEED),
                     bp03_seed=options.get('bp03_seed', BP03_SEED), observed_at=options.get('observed_at', AT))


def parent(value, path):
    for key in path[:-1]:
        value = value[key]
    return value, path[-1]


def object_members(value, prefix=()):
    if type(value) is dict:
        for key, child in value.items():
            yield prefix+(key,)
            yield from object_members(child, prefix+(key,))
    elif type(value) is list:
        for i, child in enumerate(value):
            yield from object_members(child, prefix+(i,))


class MandateTests(unittest.TestCase):
    def reject(self, value, kind='Mandate'):
        with self.assertRaises(m.Rejection):
            m.encode(kind, value)

    def test_independent_canonical_roundtrip(self):
        for kind, value in [('Mandate', declaration()), ('Expectation', expectation())]:
            self.assertEqual(m.encode(kind, value), canonical(value))
            self.assertEqual(m.decode(kind, canonical(value)), value)

    def test_each_required_property_is_required(self):
        for kind, original in [('Mandate', declaration()), ('Expectation', expectation())]:
            for path in object_members(original):
                with self.subTest(kind=kind, path=path):
                    value = deepcopy(original)
                    p, k = parent(value, path)
                    del p[k]
                    self.reject(value, kind)

    def test_each_string_requires_exact_string_type(self):
        original = declaration()
        for path in object_members(original):
            p, k = parent(original, path)
            if type(p[k]) is not str:
                continue
            with self.subTest(path=path):
                value = deepcopy(original)
                p, k = parent(value, path)
                p[k] = 1
                self.reject(value)

    def test_unknown_fields_and_positive_flags_never_authenticate(self):
        for path in [(), ('binding',), ('binding', 'issuer'), ('binding', 'claim'), ('binding', 'initial_actor'),
                     ('binding', 'revocation_inputs', 0), ('binding', 'sources', 0)]:
            for flag in ['authenticated', 'current', 'authorized', 'trusted', '$ref']:
                with self.subTest(path=path, flag=flag):
                    value = declaration()
                    obj = value
                    for key in path:
                        obj = obj[key]
                    obj[flag] = True
                    self.reject(value)
        e = expectation()
        e['authorized'] = True
        self.reject(e, 'Expectation')

    def test_canonical_bytes_and_parser_limits(self):
        raw = canonical(declaration())
        bad = [raw+b' ', b'\xef\xbb\xbf'+raw, raw.replace(b'"encoding":', b'"encoding":"duplicate","encoding":', 1),
               b'{"x":NaN}', b'{"x":Infinity}', b'\xff', b'['*40+b']'*40, b' '*65537,
               raw.replace(b'"installation-one"', b'"installation-one\\u000a"'),
               raw.replace(b'"installation-one"', b'"installation-one\\u0000"')]
        for item in bad:
            with self.subTest(raw_size=len(item)):
                with self.assertRaises(m.Rejection):
                    m.decode('Mandate', item)
        for item in [raw.decode(), bytearray(raw), Path('input.json'), None]:
            with self.assertRaises(m.Rejection):
                m.decode('Mandate', item)
        for kind in [None, [], 'unknown']:
            with self.assertRaises(m.Rejection):
                m.encode(kind, declaration())

    def test_unicode_aliases_and_wildcards(self):
        for text in ['e\u0301', ' leading', 'trailing ', '*', 'scope-*', 'latest', 'current', 'zero\nline']:
            with self.subTest(text=text):
                value = declaration()
                value['binding']['installation'] = text
                self.reject(value)
        value = declaration()
        value['binding']['installation'] = '安装-é'
        self.assertEqual(m.decode('Mandate', canonical(value)), value)

    def test_validity_calendar_and_order(self):
        for start, end in [('2026-02-30T00:00:00Z', '2026-11-03T00:00:00Z'),
                           ('2026-11-03T00:00:00Z', '2026-11-02T00:00:00Z'),
                           ('2026-11-02T00:00:00Z', '2026-11-02T00:00:00Z'),
                           ('2026-11-02T00:00:60Z', '2026-11-03T00:00:00Z')]:
            value = declaration()
            value['binding']['validity'] = dict(not_before=start, not_after=end)
            self.reject(value)
        for observed, matches in [('2026-11-01T23:59:59Z', False), ('2026-11-02T00:00:00Z', True),
                                  ('2026-11-02T23:59:59Z', True), ('2026-11-03T00:00:00Z', False)]:
            result = compare(observed_at=observed)
            self.assertEqual(result.content_matches, matches)
            self.assertTrue(result.unresolved)
        for observed in ['now', '2026-11-02T08:00:00+00:00', '2026-02-30T08:00:00Z', None]:
            with self.assertRaises(m.Rejection):
                compare(observed_at=observed)

    def test_fixed_owner_actor_and_blueprint_branches(self):
        for path, replacement in [(('owners', 'lineage', 'authority'), B), (('owners', 'bp03', 'authority'), L),
                                  (('initial_actor', 'kind'), 'client_application_service_principal'),
                                  (('mandate_identity', 'namespace_owner'), 'self-selected'),
                                  (('blueprint', 'revision'), 'veronica-blueprint-kernel-v1-revision-0033')]:
            with self.subTest(path=path):
                value = declaration()
                p, k = parent(value['binding'], path)
                p[k] = replacement
                self.reject(value)

    def test_each_original_binding_dimension_against_independent_expectation(self):
        paths = [
            ('installation',), ('state_allocation',), ('environment',),
            ('owners', 'lineage', 'boundary', 'identity', 'local_identity'),
            ('owners', 'bp03', 'boundary', 'identity', 'local_identity'),
            ('issuer', 'designation', 'identity', 'local_identity'),
            ('issuer', 'principal', 'identity', 'local_identity'), ('issuer', 'verifier', 'identity', 'local_identity'),
            ('initial_actor', 'identity', 'local_identity'), ('initial_actor', 'identity', 'namespace_owner'),
            ('initial_actor', 'namespace_source', 'identity', 'local_identity'),
            ('initial_actor', 'authentication_source', 'identity', 'local_identity'),
            ('sources', 0, 'source', 'identity', 'namespace_owner'), ('sources', 0, 'scope'),
            ('sources', 0, 'material', 'identity', 'namespace_owner'), ('sources', 0, 'material_scope'),
            ('initial_policy', 'planned', 'identity', 'local_identity'), ('initial_policy', 'planned', 'identity', 'namespace_owner'),
            ('initial_policy', 'actions', 0, 'action'),
            ('initial_policy', 'actions', 0, 'scope'), ('disclosures', 0, 'recipient', 'identity', 'local_identity'),
            ('disclosures', 0, 'representation'), ('disclosures', 1, 'recipient', 'identity', 'local_identity'),
            ('disclosures', 1, 'representation'), ('revocation_inputs', 0, 'identity', 'local_identity'),
            ('claim', 'custody', 'identity', 'local_identity'), ('claim', 'reference'), ('claim', 'idempotency'),
            ('claim', 'substeps', 'lineage'), ('claim', 'substeps', 'bp03'),
            ('mandate_identity', 'revision'), ('validity', 'not_after')]
        for consumer in (L, B):
            for path in paths:
                with self.subTest(consumer=consumer, path=path):
                    value = declaration()
                    p, k = parent(value['binding'], path)
                    p[k] = '2026-11-04T00:00:00Z' if path[0] == 'validity' else p[k]+'-different'
                    result = compare(canonical(value), consumer=consumer)
                    self.assertFalse(result.content_matches)
                    self.assertIn('binding.'+path[0], result.mismatches)
                    self.assertTrue(result.unresolved)

    def test_issuer_authority_cannot_borrow_other_mandate(self):
        value = declaration()
        value['binding']['issuer']['authority'] = 'other-external-authority'
        value['binding']['mandate_identity']['namespace_owner'] = 'other-external-authority'
        self.assertFalse(compare(canonical(value)).content_matches)

    def test_reference_identity_cannot_rebind_digest(self):
        value = declaration()
        value['binding']['disclosures'][0]['source']['digest'] = 'sha256:'+'0'*64
        self.reject(value)

    def test_namespace_declaration_is_not_registration(self):
        value = declaration()
        value['binding']['initial_actor']['identity']['namespace_owner'] = 'declared-lineage-namespace'
        value['binding']['initial_policy']['planned']['identity']['namespace_owner'] = 'declared-bp03-namespace'
        result = compare(canonical(value), canonical(expectation(selected=value)))
        self.assertTrue(result.content_matches)
        self.assertTrue(result.unresolved)
        with self.assertRaises(TypeError):
            bool(result)

    def test_exact_disclosure_phases_and_actions(self):
        for phase in ['input', 'handoff', 'audit_metadata']:
            value = declaration()
            value['binding']['disclosures'] = [d for d in value['binding']['disclosures'] if d['phase'] != phase]
            self.reject(value)
        value = declaration()
        value['binding']['disclosures'][1]['action'] = 'append'
        self.reject(value)
        value = declaration()
        value['binding']['disclosures'][2]['action'] = 'read'
        self.reject(value)

    def test_arrays_are_bounded_nonempty_and_not_duplicate(self):
        for path in [('sources',), ('revocation_inputs',), ('disclosures',), ('initial_policy', 'actions')]:
            for mode in ['empty', 'duplicate', 'oversize']:
                with self.subTest(path=path, mode=mode):
                    value = declaration()
                    p, k = parent(value['binding'], path)
                    p[k] = [] if mode == 'empty' else [deepcopy(p[k][0]) for _ in range(17 if mode == 'oversize' else 2)]
                    self.reject(value)

    def test_actual_seed_bytes_are_bound(self):
        self.assertIn('lineage_seed', compare(lineage_seed=LINEAGE_SEED+b'x').mismatches)
        self.assertIn('bp03_seed', compare(bp03_seed=BP03_SEED+b'x').mismatches)
        for raw in [b'', b'x'*65537, bytearray(LINEAGE_SEED), 'path-to-seed']:
            with self.assertRaises(m.Rejection):
                compare(lineage_seed=raw)
        value = declaration()
        value['binding']['seed_payloads']['lineage'] = sha(b'other seed')
        self.assertFalse(compare(canonical(value)).content_matches)

    def test_expectation_digest_and_consumer_are_required(self):
        e = expectation()
        e['mandate_digest'] = 'sha256:'+'0'*64
        self.assertIn('mandate_digest', compare(expected=canonical(e)).mismatches)
        self.assertIn('consumer', compare(expected=canonical(expectation(B))).mismatches)
        with self.assertRaises(m.Rejection):
            compare(consumer='installer')
        with self.assertRaises(TypeError):
            m.compare(canonical(declaration()), consumer=L, lineage_seed=LINEAGE_SEED, bp03_seed=BP03_SEED, observed_at=AT)

    def test_matching_content_and_self_supplied_expectation_do_not_authorize(self):
        result = compare()
        self.assertTrue(result.content_matches)
        self.assertEqual(result.unresolved, ('original_designation_and_delegation', 'source_and_verifier_authenticity',
            'independent_currentness_and_boundary_ordering', 'original_disclosure_and_applicability',
            'exclusive_claim_and_state_continuity', 'seed_semantics_and_owner_admission'))
        with self.assertRaises(TypeError):
            bool(result)
        with self.assertRaises(FrozenInstanceError):
            result.unresolved = ()
        with self.assertRaises(TypeError):
            m.compare(canonical(declaration()), expectation_raw=canonical(expectation()), consumer=L,
                      lineage_seed=LINEAGE_SEED, bp03_seed=BP03_SEED, observed_at=AT, authenticated=True, current=True)

    def test_both_writers_require_the_same_exact_mandate(self):
        raw = canonical(declaration())
        pair = m.compare_writers(raw, raw, lineage_expectation_raw=canonical(expectation(L)),
                                 bp03_expectation_raw=canonical(expectation(B)), lineage_seed=LINEAGE_SEED, bp03_seed=BP03_SEED, observed_at=AT)
        self.assertTrue(pair.content_matches)
        self.assertTrue(pair.unresolved)
        with self.assertRaises(TypeError):
            bool(pair)
        changed = declaration()
        changed['binding']['environment'] = 'other-environment'
        with self.assertRaises(m.Rejection):
            m.compare_writers(raw, canonical(changed), lineage_expectation_raw=canonical(expectation(L)),
                              bp03_expectation_raw=canonical(expectation(B, selected=changed)), lineage_seed=LINEAGE_SEED, bp03_seed=BP03_SEED, observed_at=AT)
        borrowed = m.compare_writers(raw, raw, lineage_expectation_raw=canonical(expectation(L)),
                                     bp03_expectation_raw=canonical(expectation(L)), lineage_seed=LINEAGE_SEED, bp03_seed=BP03_SEED, observed_at=AT)
        self.assertFalse(borrowed.content_matches)
        self.assertEqual(borrowed.bp03.mismatches, ('consumer',))

    def test_result_is_immutable_does_not_retain_caller_dict_or_leak_values(self):
        value = declaration()
        raw = canonical(value)
        result = compare(raw)
        value['binding']['installation'] = 'modified'
        self.assertTrue(result.content_matches)
        self.assertEqual(result.mandate_digest, sha(raw))
        value['binding']['installation'] = 'fixture-secret-value'
        bad = compare(canonical(value))
        self.assertNotIn('fixture-secret-value', repr(bad))
        self.assertIsInstance(result.mismatches, tuple)
        with self.assertRaises(FrozenInstanceError):
            result.consumer = B

    def test_replay_cannot_turn_expired_content_into_authority(self):
        self.assertEqual(compare(), compare())
        expired = compare(observed_at='2026-11-03T00:00:00Z')
        self.assertFalse(expired.content_matches)
        self.assertTrue(expired.unresolved)

    def test_declared_locator_is_not_fetched(self):
        value = declaration()
        value['binding']['issuer']['designation']['identity']['local_identity'] = 'https://not-a-source.invalid/private'
        with patch('socket.socket', side_effect=AssertionError('network forbidden')):
            self.assertEqual(m.decode('Mandate', canonical(value)), value)

    def test_no_arbitrary_python_value_or_coercion(self):
        value = declaration()
        value['binding']['installation'] = object()
        self.reject(value)
        cyc = declaration()
        cyc['binding']['cycle'] = cyc
        self.reject(cyc)
        class Dangerous(str):
            def __eq__(self, other):
                raise AssertionError('user callback')
        value = declaration()
        value['binding']['installation'] = Dangerous('installation-one')
        self.reject(value)

    def test_launcher_pins_r34_schema_and_exact_lock_bytes(self):
        self.assertEqual(m.launcher.binding()['blueprint_revision'], 'veronica-blueprint-kernel-v1-revision-0034')
        checks = m.launcher.REPO / 'plans/contract_foundation/.checks/ct218-20261102'
        checks.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='metadata-', dir=checks) as tmp:
            root = Path(tmp)
            schemas = {n: (m.launcher.ROOT / n).read_bytes() for n in ('mandate.schema.json', 'lineage_seed.schema.json', 'bp03_seed.schema.json')}
            lock = (m.launcher.ROOT / 'source_binding.json').read_bytes()
            for n, raw in schemas.items():
                (root / n).write_bytes(raw)
            (root / 'source_binding.json').write_bytes(lock)
            with patch.object(m.launcher, 'ROOT', root):
                self.assertEqual(m.launcher.binding()['blueprint_revision'], 'veronica-blueprint-kernel-v1-revision-0034')
                (root / 'source_binding.json').write_bytes(lock+b' ')
                with self.assertRaises(ValueError):
                    m.launcher.binding()
                (root / 'source_binding.json').write_bytes(lock)
                for n, raw in schemas.items():
                    (root / n).write_bytes(raw+b' ')
                    with self.assertRaises(ValueError):
                        m.launcher.binding()
                    (root / n).write_bytes(raw)


if __name__ == '__main__':
    unittest.main()
