"""Independent synthetic design expectations, never actual source or Witness proof."""
from copy import deepcopy
from dataclasses import FrozenInstanceError
import hashlib
import json
import unittest

import branch as b

SCENARIO = 'BP05 Witness Scenario Authority'
AUTH = 'BP03 Authorization Authority'
EXEC = 'BP01 Execution Authority'


def canonical(value):
    # Fixtures use ASCII property names and JSON's exact string/object/array domain.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf8')


def sha(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def identity(name, owner='fixture.owner', *, versioned=False):
    result = dict(space='fixture.design', namespace_owner=owner, local_identity=name)
    if versioned:
        result['revision'] = 'one'
    return result


def ref(name, owner='fixture.owner', kind='FixtureRevision'):
    return dict(type=kind, issuer=owner, identity=identity(name, owner, versioned=True), digest=sha(name.encode()))


def contract():
    return ref('contract-one', 'Contract revision authority', 'ContractRevision')


def definition(name):
    return dict(contract=contract(), member='urn:fixture:definition:'+name, digest=sha(name.encode()))


def subject(name):
    return dict(mode='planned', identity=identity(name, EXEC))


def boundary(owner, name):
    return dict(owner=owner, boundary=definition(name), subject=subject('planned-workorder'))


def observation(name, owner, name_of_boundary, kind='authoritative'):
    return dict(boundary(owner, name_of_boundary), id=name, kind=kind,
                interface=definition(name+'-interface'), source_definition=definition(name+'-source'))


def design(mode='negative'):
    outcomes = [dict(boundary(AUTH, 'operation-authorization'), id='denial', observation='authorization',
                     definition=definition('denied-outcome'), value='denied')]
    effects = [dict(boundary(EXEC, 'execution-creation'), id='second-workorder', observation='creation',
                    definition=definition('no-second-workorder'))] if mode != 'positive' else []
    return dict(encoding='veronica-witness-branch-design-r36-jcs-v1', issuer=SCENARIO,
                scenario_identity=identity('planned-scenario', SCENARIO, versioned=True),
                branch_identity=identity('branch-one', SCENARIO), fixture=ref('immutable-fixture'),
                contract=contract(), blueprint=dict(revision='veronica-blueprint-kernel-v1-revision-0036',
                    digest='sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0',
                    witness_adr=dict(identity='ADR-BP05-001-R2', digest='sha256:b2e2375cc21ff2d0b0bcdf035e58b5ae62571635db440f7568b5c0eeb0a630a1')),
                obligations=[definition('cross-lineage-denial')], mode=mode,
                observations=[observation('authorization', AUTH, 'operation-authorization'),
                              observation('creation', EXEC, 'execution-creation')],
                expected_outcomes=outcomes, allowed_unresolved=[], prohibited_effects=effects)


def expectation(selected=None):
    # Freeze expected input independently before mutating the actual design.
    selected = design() if selected is None else deepcopy(selected)
    return dict(encoding='veronica-witness-branch-expectation-r36-jcs-v1',
                design_digest=sha(canonical(selected)), design=selected)


def compare(value=None, expected=None):
    return b.compare(canonical(design() if value is None else value),
                     expectation_raw=canonical(expectation() if expected is None else expected))


def members(value, prefix=()):
    if type(value) is dict:
        for key, child in value.items():
            yield prefix+(key,)
            yield from members(child, prefix+(key,))
    elif type(value) is list:
        for i, child in enumerate(value):
            yield from members(child, prefix+(i,))


def parent(value, path):
    for key in path[:-1]:
        value = value[key]
    return value, path[-1]


class BranchTests(unittest.TestCase):
    def reject(self, value, kind='BranchDesign'):
        with self.assertRaises(b.Rejection):
            b.encode(kind, value)

    def test_independent_roundtrip_all_three_modes(self):
        for mode in ('positive', 'negative', 'fault'):
            value = design(mode)
            self.assertEqual(b.encode('BranchDesign', value), canonical(value))
            self.assertEqual(b.decode('BranchDesign', canonical(value)), value)
            expected = expectation(value)
            self.assertEqual(b.encode('Expectation', expected), canonical(expected))
            self.assertTrue(compare(value, expected).content_matches)

    def test_denial_and_absence_have_different_original_owners(self):
        value = design()
        self.assertNotEqual(value['expected_outcomes'][0]['owner'], value['prohibited_effects'][0]['owner'])
        self.assertTrue(compare(value).content_matches)
        self.assertEqual(compare(value).unselected_absence, ())

    def test_positive_branch_may_also_declare_effect_absence(self):
        value = design()
        value['mode'] = 'positive'
        value['expected_outcomes'][0]['value'] = 'authorized'
        self.assertTrue(compare(value, expectation(value)).content_matches)

    def test_each_relation_binds_its_own_boundary_and_subject(self):
        for collection in ('expected_outcomes', 'prohibited_effects'):
            for field, substitute in [('owner', 'other.owner'), ('boundary', definition('other-boundary')),
                                      ('subject', subject('other-planned-workorder'))]:
                with self.subTest(collection=collection, field=field):
                    value = design()
                    value[collection][0][field] = substitute
                    self.reject(value)
        value = design()
        value['prohibited_effects'][0]['observation'] = 'authorization'
        self.reject(value)

    def test_recording_telemetry_do_not_substitute_for_authority(self):
        for i in (0, 1):
            for kind in ('recording', 'telemetry'):
                value = design()
                value['observations'][i]['kind'] = kind
                self.reject(value)
        value = design()
        value['observations'].append(observation('recording', EXEC, 'execution-creation', 'recording'))
        value['observations'].append(observation('telemetry', EXEC, 'execution-creation', 'telemetry'))
        self.assertTrue(compare(value, expectation(value)).content_matches)

    def test_absence_required_but_explicit_unselected_mapping_is_preserved(self):
        for mode in ('negative', 'fault'):
            value = design(mode)
            value['prohibited_effects'] = []
            self.reject(value)
        value = design()
        value['prohibited_effects'][0]['observation'] = None
        result = compare(value, expectation(value))
        self.assertTrue(result.content_matches)
        self.assertEqual(result.unselected_absence, ('second-workorder',))
        self.assertTrue(result.unresolved)
        self.assertFalse(result.witness_passed)

    def test_multiple_effect_boundaries_cannot_be_omitted(self):
        value = design()
        value['observations'].append(observation('endpoint', 'fixture.BP04-owner', 'endpoint-effect'))
        value['prohibited_effects'].append(dict(boundary('fixture.BP04-owner', 'endpoint-effect'),
            id='endpoint-write', observation='endpoint', definition=definition('no-endpoint-write')))
        expected = expectation(value)
        self.assertTrue(compare(value, expected).content_matches)
        value['prohibited_effects'].pop()
        self.assertFalse(compare(value, expected).content_matches)

    def test_every_property_is_required(self):
        for kind, original in [('BranchDesign', design()), ('Expectation', expectation())]:
            for path in members(original):
                value = deepcopy(original)
                obj, key = parent(value, path)
                del obj[key]
                with self.subTest(kind=kind, path=path):
                    self.reject(value, kind)

    def test_closed_objects_reject_future_results_and_authority_flags(self):
        original = design()
        paths = [()] + [p for p in members(original) if type(parent(original, p)[0][parent(original, p)[1]]) is dict]
        for path in paths:
            for name in ('execution', 'actual_source', 'verdict', 'authenticated', 'current', 'authorized'):
                value = design()
                obj = value
                for key in path:
                    obj = obj[key]
                obj[name] = True
                with self.subTest(path=path, field=name):
                    self.reject(value)

    def test_strict_string_types_and_null_only_at_explicit_gap(self):
        original = design()
        for path in members(original):
            obj, key = parent(original, path)
            if type(obj[key]) is not str:
                continue
            for other in (True, 1, 1.0, None):
                if path == ('prohibited_effects', 0, 'observation') and other is None:
                    continue
                value = deepcopy(original)
                obj, key = parent(value, path)
                obj[key] = other
                with self.subTest(path=path, other=other):
                    self.reject(value)

    def test_duplicate_dangling_and_conflicting_observation_ids(self):
        value = design()
        value['observations'].append(deepcopy(value['observations'][0]))
        self.reject(value)
        for collection in ('expected_outcomes', 'prohibited_effects'):
            value = design()
            value[collection][0]['observation'] = 'missing'
            self.reject(value)
            value = design()
            value[collection].append(deepcopy(value[collection][0]))
            self.reject(value)
        value = design()
        second = deepcopy(value['expected_outcomes'][0])
        second.update(id='contradiction', value='authorized')
        value['expected_outcomes'].append(second)
        self.reject(value)

    def test_allowed_unresolved_keeps_own_authoritative_relationship(self):
        value = design()
        row = dict(value['expected_outcomes'][0], id='unknown', value='unresolved', definition=definition('unresolved-outcome'))
        value['allowed_unresolved'] = [row]
        self.assertTrue(compare(value, expectation(value)).content_matches)
        value['allowed_unresolved'][0]['subject'] = subject('wrong-subject')
        self.reject(value)

    def test_unresolved_ids_unique_even_when_definitions_or_values_differ(self):
        first = dict(design()['expected_outcomes'][0], id='unknown', value='unresolved',
                     definition=definition('unresolved-outcome'))
        for change in ({'value':'unavailable'}, {'definition':definition('different-unresolved')}):
            value = design()
            value['allowed_unresolved'] = [first, dict(first, **change)]
            self.reject(value)
        value = design()
        value['allowed_unresolved'] = [first, dict(first, id='unavailable', value='unavailable',
            definition=definition('unavailable-outcome'))]
        self.assertTrue(compare(value, expectation(value)).content_matches)

    def test_exact_contract_definition_and_reference_binding(self):
        value = design()
        value['observations'][0]['interface']['contract']['digest'] = sha(b'other-contract')
        self.reject(value)
        value = design()
        value['observations'][1]['boundary']['digest'] = sha(b'changed-boundary')
        self.reject(value)
        value = design()
        value['fixture'] = dict(contract(), type='AnotherType')
        self.reject(value)
        value = design()
        value['obligations'].append(deepcopy(value['obligations'][0]))
        self.reject(value)

    def test_planned_existing_subject_and_identity_separation(self):
        value = design()
        # Existing typed input is structurally distinct; it is still not authenticated.
        existing = dict(mode='existing', reference=ref('existing-workorder', EXEC, 'WorkOrder'))
        value['observations'][1]['subject'] = existing
        value['prohibited_effects'][0]['subject'] = deepcopy(existing)
        self.assertTrue(compare(value, expectation(value)).content_matches)
        for field in ('scenario_identity', 'branch_identity'):
            value = design()
            value[field] = deepcopy(value['fixture']['identity'])
            if field == 'branch_identity':
                value[field].pop('revision')
            self.reject(value)
        value = design()
        value['branch_identity'] = {k:v for k,v in value['scenario_identity'].items() if k != 'revision'}
        self.reject(value)

    def test_full_independent_expectation_is_not_selected_from_actual(self):
        expected = expectation()
        variants = []
        for key in ('fixture', 'contract'):
            value = design()
            if key == 'fixture':
                value['fixture'] = ref('other-fixture')
            else:
                def change(obj):
                    if type(obj) is dict:
                        if set(obj) == {'type','issuer','identity','digest'} and obj['type'] == 'ContractRevision':
                            obj['identity']['revision'] = 'two'
                            obj['digest'] = sha(b'new-contract')
                        else:
                            for child in obj.values(): change(child)
                    elif type(obj) is list:
                        for child in obj: change(child)
                change(value)
            variants.append(value)
        value = design()
        value['scenario_identity']['revision'] = 'two'
        variants.append(value)
        value = design()
        value['mode'] = 'fault'
        variants.append(value)
        value = design()
        value['expected_outcomes'][0]['value'] = 'authorized'
        variants.append(value)
        for value in variants:
            result = compare(value, expected)
            self.assertFalse(result.content_matches)
            self.assertIn('design_digest', result.mismatches)
            self.assertTrue(result.unresolved)

    def test_exact_blueprint_and_witness_adr(self):
        for path in [('blueprint','revision'), ('blueprint','digest'), ('blueprint','witness_adr','identity'),
                     ('blueprint','witness_adr','digest')]:
            value = design()
            obj, key = parent(value, path)
            obj[key] = 'other-input'
            self.reject(value)

    def test_expectation_internal_digest_and_kind_validation(self):
        value = expectation()
        value['design_digest'] = sha(b'wrong-input')
        self.reject(value, 'Expectation')
        for kind in (None, [], {}, 'unknown'):
            with self.assertRaises(b.Rejection):
                b.encode(kind, design())

    def test_canonical_parser_domain_and_resources(self):
        raw = canonical(design())
        for item in (raw+b' ', b'\xef\xbb\xbf'+raw, b'\xff', b'{"x":NaN}', b'{"x":Infinity}',
                     raw.replace(b'"encoding":', b'"encoding":"duplicate","encoding":',1),
                     b' '*65537, b'['*40+b']'*40, raw.decode(), bytearray(raw), None):
            with self.subTest(size=len(item) if hasattr(item,'__len__') else None):
                with self.assertRaises(b.Rejection):
                    b.decode('BranchDesign', item)
        for name in ('latest','current','*','scope-*',' leading','trailing ','e\u0301','x\nline','x\x00'):
            value = design()
            value['branch_identity']['local_identity'] = name
            self.reject(value)
        value = design()
        value['branch_identity']['local_identity'] = '设计-é'
        self.assertEqual(b.decode('BranchDesign', canonical(value)), value)
        value['branch_identity']['local_identity'] = 'x'*201
        self.reject(value)
        value = design()
        value['observations'] *= 17
        self.reject(value)

    def test_replays_never_refresh_current_or_create_execution(self):
        first = compare()
        self.assertEqual(first, compare())
        self.assertTrue(first.content_matches)
        self.assertTrue(first.unresolved)
        self.assertEqual(first.unproven, ('domain_owner_and_predicate_semantics', 'observation_interface_authorization',
            'actual_source_authenticity_and_currentness', 'complete_forbidden_effect_coverage',
            'complete_scenario_and_applicability', 'execution_cleanup_and_individual_verdict'))
        for name in ('source_authenticated', 'operation_authorized', 'witness_execution', 'witness_passed'):
            self.assertFalse(getattr(first, name))
        with self.assertRaises(FrozenInstanceError):
            first.witness_passed = True


if __name__ == '__main__':
    unittest.main()
