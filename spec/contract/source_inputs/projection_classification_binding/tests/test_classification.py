"""Independent DCD data-side fixtures; no native source authentication or use."""
import copy
import json
import sys
import unittest
from unittest.mock import patch

import classification as q
with patch.dict(sys.modules, {'binding': q.b}):
    from test_binding import BP03, context, identity, ref, sha, wire
    from test_handling import handled_bundle, reselect as reselect_handling

DCA = 'Data Classification Authority'


def classes(index):
    return [dict(space='data.class', namespace_owner='fixture-class-owner', local_identity=name)
            for name in (('class-zeta', 'class-alpha') if index == 0 else ('class-second',))]


def content(kind, index, outcome='classified'):
    source = ref(kind, 'projection', BP03)
    lineage = copy.deepcopy(context()['lineage'])
    lineage['principal']['local_identity'] = 'independent-data-principal'
    subject = identity('LogicalData', kind + '-data-subject')
    name = kind + '-classification-' + str(index)
    evidence = [dict(reference=ref('ClassificationEvidence', name + '-' + suffix),
                     issuer=identity('ClassifierIssuer', 'independent-evidence-issuer'),
                     subject=copy.deepcopy(subject), source=copy.deepcopy(source), representation='native_projection_jcs')
                for suffix in ('zeta', 'alpha')]
    request = dict(subject=subject, source=source, lineage=lineage,
        owner=identity('Principal', 'independent-data-owner'),
        provenance=[ref('OriginalProvenanceRecord', name + '-provenance')], representation='native_projection_jcs',
        classifier_policy=ref('ClassifierPolicyRevision', 'independent-classifier-policy'),
        registry=ref('ClassRegistryRevision', 'independent-class-registry'), evidence=evidence,
        coverage=['native-body', 'native-metadata'], idempotency_identity=name + '-request',
        comparison='expected_current', expected_current_predecessor=ref('DataClassificationDecision', name, DCA))
    return dict(encoding='veronica-projection-classification-content-jcs-v1', type='DataClassificationDecision',
                authority=DCA, identity=identity('DataClassificationDecision', name, 'v2'), request=request,
                outcome=outcome, outputs=classes(index) if outcome == 'classified' else [],
                reason='independent synthetic native classification declaration')


def selected_ref(value):
    return dict(type='DataClassificationDecision', authority=DCA, identity=copy.deepcopy(value['identity']), digest=sha(wire(value)))


def selected(kind, index, outcome):
    # All expected fields come from the independently specified fixture, never a parser.
    expected = content(kind, index, outcome)
    return dict(encoding='veronica-projection-classification-selection-jcs-v1', expected_ref=selected_ref(expected),
        expected_request=expected['request'], expected_outcome=expected['outcome'],
        expected_outputs=expected['outputs'], expected_reason=expected['reason'])


def bundle(kind='ExecutionGrantSnapshot', *, handling='allowed', oad='authorized', classification='classified'):
    f = handled_bundle(kind, handling=handling, oad=oad)
    f['handling']['encoding'] = 'veronica-projection-handling-content-jcs-v2'
    f['handling_selection']['encoding'] = 'veronica-projection-handling-operation-selection-jcs-v2'
    f['classifications'], f['classification_selections'] = [], []
    for cover, source_kind in zip(f['handling']['request']['coverage'], ('ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot')):
        for index, entry in enumerate(cover['classifications']):
            choice = selected(source_kind, index, classification)
            f['classification_selections'].append(choice)
            f['classifications'].append(content(source_kind, index, classification))
            entry.update(decision=copy.deepcopy(choice['expected_ref']), outputs=copy.deepcopy(choice['expected_outputs']))
    reselect_handling(f, request=True)
    return f


def inspect(f):
    return q.bind(wire(f['payload']), wire(f['decision']), wire(f['consumer']), selection_raw=wire(f['selection']),
        handling_raw=wire(f['handling']), handling_selection_raw=wire(f['handling_selection']),
        classification_raws=tuple(map(wire, f['classifications'])),
        classification_selection_raws=tuple(map(wire, f['classification_selections'])))


def reselect(f, index, *, expectation=False, outputs=False):
    choice = f['classification_selections'][index]
    old = copy.deepcopy(choice['expected_ref'])
    value = f['classifications'][index]
    new = selected_ref(value)
    choice['expected_ref'] = copy.deepcopy(new)
    if expectation:
        for name in ('request', 'outcome', 'outputs', 'reason'):
            choice['expected_' + name] = copy.deepcopy(value[name])
    for coverage in f['handling']['request']['coverage']:
        for entry in coverage['classifications']:
            if entry['decision'] == old:
                entry['decision'] = copy.deepcopy(new)
                if outputs:
                    entry['outputs'] = copy.deepcopy(value['outputs'])
    reselect_handling(f, request=True)


def share_evidence(f, source=0, target=1):
    first = f['classifications'][source]['request']['evidence'][0]
    second = f['classifications'][target]['request']['evidence'][0]
    second['reference'] = copy.deepcopy(first['reference'])
    reselect(f, target, expectation=True)


class ClassificationContentTests(unittest.TestCase):
    def test_complete_both_projection_targets_and_all_second_coverage_decisions(self):
        for kind in ('ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot'):
            f = bundle(kind); before = wire(f)
            result = inspect(f)
            self.assertTrue(result.content_matches)
            self.assertEqual(len(result.classifications), 4)
            self.assertEqual([json.loads(r)['digest'] for r, _ in result.classifications],
                             [sha(wire(v)) for v in f['classifications']])
            self.assertEqual(result.handling.payload_digest, sha(wire(f['payload'])))
            self.assertEqual(wire(f), before)

    def test_data_subject_lineage_and_owner_are_not_inferred_from_reader(self):
        f = bundle(); reader = f['consumer']['authorization_context']['actor']['lineage']['principal']
        request = f['classifications'][0]['request']
        self.assertNotEqual(request['owner'], reader)
        self.assertNotEqual(request['lineage']['principal'], reader)
        self.assertNotEqual(request['subject'], f['payload']['target']['identity'])
        result = inspect(f)
        self.assertTrue(result.content_matches)
        self.assertIn('data_side_subject_lineage_owner_and_source_mapping', result.remaining_proofs)

    def test_negative_handling_and_native_classification_outcomes_only_compare_content(self):
        for handling in ('denied', 'unresolved'):
            for outcome in ('classified', 'unresolved'):
                f = bundle(handling=handling, oad='denied', classification=outcome)
                result = inspect(f)
                self.assertTrue(result.content_matches)
                self.assertTrue(all(o == outcome for _, o in result.classifications))
                self.assertEqual(result.handling.handling_outcome, handling)

    def test_allowed_handling_cannot_bind_known_unresolved_dcd(self):
        f = bundle(); value = f['classifications'][0]
        value.update(outcome='unresolved', outputs=[])
        reselect(f, 0, expectation=True, outputs=True)
        q.decode(q.CONTENT, wire(value))
        with self.assertRaisesRegex(q.Rejection, 'allowed-handling-with-unresolved-classification'):
            inspect(f)

    def test_v2_is_explicit_and_does_not_relabel_v1_bytes(self):
        f = bundle()
        self.assertEqual(q.decode(q.HANDLING, wire(f['handling']))['encoding'], 'veronica-projection-handling-content-jcs-v2')
        for field, old in (('handling', 'veronica-projection-handling-content-jcs-v1'),
                           ('handling_selection', 'veronica-projection-handling-operation-selection-jcs-v1')):
            f = bundle(); f[field]['encoding'] = old
            with self.subTest(field=field), self.assertRaises(q.Rejection): inspect(f)

    def test_v2_retains_operation_scope_and_full_handling_expectation(self):
        for field in ('actor', 'action', 'purpose', 'representation', 'destination', 'environment'):
            f = bundle(); request = f['handling']['request']
            if field == 'actor': request[field]['lineage']['principal']['local_identity'] = 'wrong-reader'
            elif field in ('action', 'purpose', 'representation'): request[field] = 'wrong-' + field
            else: request[field] = ref('ReadDestination' if field == 'destination' else 'ReadEnvironment', 'wrong-' + field)
            reselect_handling(f, request=True)
            with self.subTest(field=field), self.assertRaises(q.Rejection): inspect(f)

    def test_v2_oad_cannot_claim_authorized_over_exact_denied_handling(self):
        f = bundle(handling='denied')
        with self.assertRaisesRegex(q.Rejection, 'authorized-oad-with-nonallowed-handling'): inspect(f)

    def test_full_body_hash_is_not_request_hash_or_original_read_payload_hash(self):
        for raw in (wire(bundle()['classifications'][0]['request']), wire(bundle()['payload'])):
            f = bundle(); f['classification_selections'][0]['expected_ref']['digest'] = sha(raw)
            with self.assertRaises(q.Rejection): inspect(f)

    def test_changed_native_reason_cannot_borrow_old_whole_ref(self):
        f = bundle(); f['classifications'][0]['reason'] = 'different full body'
        with self.assertRaises(q.Rejection): inspect(f)

    def test_complete_independent_expectation_covers_reason_and_outputs(self):
        for name in ('reason', 'outputs'):
            f = bundle(); value = f['classifications'][0]
            if name == 'reason': value[name] = 'another declared reason'
            else: value[name].reverse()
            reselect(f, 0, outputs=True)
            with self.subTest(name=name), self.assertRaises(q.Rejection): inspect(f)

    def test_every_data_side_request_field_retains_its_independent_selection(self):
        for name in ('subject', 'lineage', 'owner', 'provenance', 'classifier_policy', 'registry', 'coverage', 'idempotency_identity'):
            f = bundle(); request = f['classifications'][0]['request']
            if name in ('subject', 'owner'): request[name]['local_identity'] = 'different-data-' + name
            elif name == 'lineage': request[name]['tenant']['local_identity'] = 'different-data-tenant'
            elif name == 'provenance': request[name] = [ref('OriginalProvenanceRecord', 'different-provenance')]
            elif name in ('classifier_policy', 'registry'): request[name] = ref('IndependentRevision', 'different-' + name)
            elif name == 'coverage': request[name].reverse()
            else: request[name] = 'different-classification-request'
            if name == 'subject':
                for item in request['evidence']: item['subject'] = copy.deepcopy(request[name])
            reselect(f, 0)
            with self.subTest(name=name), self.assertRaises(q.Rejection): inspect(f)

    def test_evidence_issuer_is_independently_selected_not_authenticated_by_name(self):
        f = bundle(); f['classifications'][0]['request']['evidence'][0]['issuer']['local_identity'] = 'different-issuer'
        reselect(f, 0)
        with self.assertRaises(q.Rejection): inspect(f)
        reselect(f, 0, expectation=True)
        result = inspect(f)
        self.assertTrue(result.content_matches)
        self.assertIn('actor_and_original_source_authentication', result.remaining_proofs)

    def test_evidence_subject_source_representation_must_bind_data_context(self):
        for name in ('subject', 'source', 'representation'):
            f = bundle(); evidence = f['classifications'][0]['request']['evidence'][0]
            if name == 'subject': evidence[name]['local_identity'] = 'different-data-subject'
            elif name == 'source': evidence[name] = ref('ExecutionGrantSnapshot', 'different-source', BP03)
            else: evidence[name] = 'different-representation'
            reselect(f, 0, expectation=True)
            with self.subTest(name=name), self.assertRaises(q.Rejection): inspect(f)

    def test_full_dcd_source_and_representation_bind_handling_even_if_selection_agrees(self):
        for name in ('source', 'representation'):
            f = bundle(); request = f['classifications'][0]['request']
            request[name] = ref('ExecutionGrantSnapshot', 'different-source', BP03) if name == 'source' else 'different-representation'
            for item in request['evidence']: item[name] = copy.deepcopy(request[name])
            reselect(f, 0, expectation=True)
            with self.subTest(name=name), self.assertRaises(q.Rejection): inspect(f)

    def test_evidence_reorder_or_missing_item_rejects_without_sorting(self):
        for mode in ('reorder', 'missing'):
            f = bundle(); evidence = f['classifications'][0]['request']['evidence']
            if mode == 'reorder': evidence.reverse()
            else: evidence.pop()
            reselect(f, 0)
            with self.subTest(mode=mode), self.assertRaises(q.Rejection): inspect(f)

    def test_duplicate_evidence_logical_identity_cannot_manufacture_independence_by_revision(self):
        for mode in ('duplicate', 'new-revision'):
            f = bundle(); evidence = f['classifications'][0]['request']['evidence']
            evidence[1] = copy.deepcopy(evidence[0])
            if mode == 'new-revision':
                evidence[1]['reference']['identity']['revision'] = 'v2'
                evidence[1]['reference']['digest'] = sha(b'another evidence revision')
            reselect(f, 0, expectation=True)
            with self.subTest(mode=mode), self.assertRaisesRegex(q.Rejection, 'classification-duplicate-evidence-identity'):
                inspect(f)

    def test_duplicate_outputs_provenance_and_coverage_reject(self):
        for name in ('outputs', 'provenance', 'coverage'):
            f = bundle(); values = f['classifications'][0]['outputs' if name == 'outputs' else 'request']
            if name != 'outputs': values = values[name]
            values.append(copy.deepcopy(values[0])); reselect(f, 0, expectation=True, outputs=True)
            with self.subTest(name=name), self.assertRaises(q.Rejection): inspect(f)

    def test_class_refs_are_unversioned_governed_open_identities_not_dispositions(self):
        for invalid in ('revision', 'wrong-space', 'bare-label'):
            f = bundle(); value = f['classifications'][0]['outputs'][0]
            if invalid == 'revision': value['revision'] = 'v1'
            elif invalid == 'wrong-space': value['space'] = 'output-disposition'
            else: f['classifications'][0]['outputs'][0] = 'full'
            reselect(f, 0, expectation=True, outputs=True)
            with self.subTest(invalid=invalid), self.assertRaises(q.Rejection): inspect(f)

    def test_classified_nonempty_unresolved_empty_outputs_and_evidence(self):
        for mode in ('classified-empty', 'unresolved-positive', 'empty-evidence', 'empty-coverage', 'empty-provenance'):
            f = bundle(); value = f['classifications'][0]
            if mode == 'classified-empty': value['outputs'] = []
            elif mode == 'unresolved-positive': value['outcome'] = 'unresolved'
            else: value['request'][mode.removeprefix('empty-')] = []
            reselect(f, 0, expectation=True, outputs=True)
            with self.subTest(mode=mode), self.assertRaises(q.Rejection): inspect(f)

    def test_first_absence_is_explicit_known_and_does_not_change_handling_predecessor(self):
        f = bundle(); value = f['classifications'][0]
        value['request'].update(comparison='expected_absence', expected_current_predecessor=None)
        reselect(f, 0, expectation=True)
        result = inspect(f)
        self.assertTrue(result.content_matches)
        self.assertIsNotNone(f['handling']['request']['expected_current_predecessor'])

    def test_predecessor_mode_identity_revision_and_owner_are_exact(self):
        for mode in ('current-null', 'absence-ref', 'wrong-identity', 'same-revision', 'wrong-owner'):
            f = bundle(); request = f['classifications'][0]['request']
            if mode == 'current-null': request['expected_current_predecessor'] = None
            elif mode == 'absence-ref': request['comparison'] = 'expected_absence'
            elif mode == 'wrong-identity': request['expected_current_predecessor']['identity']['local_identity'] = 'other'
            elif mode == 'same-revision': request['expected_current_predecessor']['identity']['revision'] = 'v2'
            else: request['expected_current_predecessor']['authority'] = 'other-owner'
            reselect(f, 0, expectation=True)
            with self.subTest(mode=mode), self.assertRaises(q.Rejection): inspect(f)

    def test_wrong_dca_type_version_and_unversioned_policy_or_evidence_reject(self):
        for mode in ('owner', 'type', 'version', 'policy-version', 'evidence-version'):
            f = bundle(); value = f['classifications'][0]
            if mode == 'owner': value['authority'] = 'Data Handling Authority'
            elif mode == 'type': value['type'] = 'DataHandlingDecision'
            elif mode == 'version': del value['identity']['revision']
            elif mode == 'policy-version': del value['request']['classifier_policy']['identity']['revision']
            else: del value['request']['evidence'][0]['reference']['identity']['revision']
            with self.subTest(mode=mode), self.assertRaises(q.Rejection): inspect(f)

    def test_all_known_second_coverage_bodies_required_and_no_extra_or_duplicate_body(self):
        for mode in ('missing-second', 'extra', 'duplicate'):
            f = bundle()
            if mode == 'missing-second':
                f['classifications'].pop(); f['classification_selections'].pop()
            elif mode == 'extra':
                v = content('ExecutionGrantSnapshot', 0);v['identity']['local_identity'] = 'unselected-extra'
                v['request'].update(comparison='expected_absence', expected_current_predecessor=None)
                choice = dict(encoding='veronica-projection-classification-selection-jcs-v1', expected_ref=selected_ref(v),
                    **{'expected_' + n:copy.deepcopy(v[n]) for n in ('request', 'outcome', 'outputs', 'reason')})
                f['classifications'].append(v);f['classification_selections'].append(choice)
            else:
                f['classifications'].append(copy.deepcopy(f['classifications'][0]));f['classification_selections'].append(copy.deepcopy(f['classification_selections'][0]))
            with self.subTest(mode=mode), self.assertRaises(q.Rejection): inspect(f)

    def test_body_transport_order_does_not_reorder_handling_or_policy_sequences(self):
        f = bundle(); before = inspect(f)
        f['classifications'].reverse();f['classification_selections'].reverse()
        self.assertEqual(inspect(f), before)
        self.assertEqual(f['handling']['request']['coverage'][0]['classifications'][0]['outputs'], classes(0))

    def test_complete_maximum_32_decisions_for_both_full_coverages(self):
        f = bundle(); f['classifications'] = [];f['classification_selections'] = []
        for coverage, kind in zip(f['handling']['request']['coverage'], ('ExecutionGrantSnapshot', 'ExecutionGrantStatusSnapshot')):
            coverage['classifications'] = []
            for index in range(16):
                choice = selected(kind, index, 'classified')
                f['classification_selections'].append(choice);f['classifications'].append(content(kind, index))
                coverage['classifications'].append(dict(decision=copy.deepcopy(choice['expected_ref']), outputs=copy.deepcopy(choice['expected_outputs'])))
        reselect_handling(f, request=True)
        result = inspect(f)
        self.assertTrue(result.content_matches)
        self.assertEqual(len(result.classifications), 32)

    def test_full_sixteen_item_native_sequences_and_reject_seventeenth(self):
        f = bundle(); value = f['classifications'][0];request = value['request'];template = request['evidence'][0]
        request['evidence'] = [dict(copy.deepcopy(template), reference=ref('ClassificationEvidence', 'complete-evidence-' + str(i))) for i in range(16)]
        request['coverage'] = ['dimension-' + str(i) for i in range(16)]
        request['provenance'] = [ref('OriginalProvenanceRecord', 'provenance-' + str(i)) for i in range(16)]
        value['outputs'] = [dict(space='data.class', namespace_owner='fixture-class-owner', local_identity='class-' + str(i)) for i in range(16)]
        reselect(f, 0, expectation=True, outputs=True)
        self.assertTrue(inspect(f).content_matches)
        for name in ('outputs', 'evidence', 'coverage', 'provenance'):
            extra = copy.deepcopy(value)
            values = extra['outputs'] if name == 'outputs' else extra['request'][name]
            values.append(copy.deepcopy(values[0]))
            with self.subTest(name=name), self.assertRaises(q.Rejection): q.encode(q.CONTENT, extra)

    def test_missing_actual_target_in_complete_v2_coverage_rejects(self):
        f = bundle();f['handling']['request']['coverage'].pop(0);reselect_handling(f, request=True)
        with self.assertRaisesRegex(q.Rejection, 'handling-source-coverage-binding'): inspect(f)

    def test_fully_selected_handling_output_claim_cannot_replace_native_dcd_output(self):
        f = bundle();f['handling']['request']['coverage'][0]['classifications'][0]['outputs'] = classes(1)
        reselect_handling(f, request=True)
        with self.assertRaisesRegex(q.Rejection, 'classification-handling-outputs'): inspect(f)

    def test_native_source_revision_or_digest_mismatch_rejects_with_complete_selection(self):
        for name in ('revision', 'digest'):
            f = bundle();request = f['classifications'][0]['request']
            if name == 'revision': request['source']['identity']['revision'] = 'v2'
            else: request['source']['digest'] = sha(b'different native source bytes')
            for item in request['evidence']: item['source'] = copy.deepcopy(request['source'])
            reselect(f, 0, expectation=True)
            with self.subTest(name=name), self.assertRaises(q.Rejection): inspect(f)

    def test_wrong_handling_output_or_dcd_order_still_rejects(self):
        for mode in ('outputs', 'order'):
            f = bundle(); entries = f['handling']['request']['coverage'][1]['classifications']
            if mode == 'outputs': entries[0]['outputs'].reverse()
            else: entries.reverse()
            reselect_handling(f)
            with self.subTest(mode=mode), self.assertRaises(q.Rejection): inspect(f)

    def test_known_conflict_not_hidden_by_other_data_owner_or_policy_gap(self):
        f = bundle(); request = f['classifications'][0]['request']
        request['owner'] = {'gap':'original data owner unavailable'}
        request['classifier_policy'] = {'gap':'classifier policy unavailable'}
        request['coverage'].reverse();reselect(f, 0)
        with self.assertRaises(q.Rejection): inspect(f)

    def test_native_and_expected_data_gaps_are_not_filled_by_partner(self):
        for place in ('native', 'selection'):
            f = bundle()
            request = f['classifications'][0]['request'] if place == 'native' else f['classification_selections'][0]['expected_request']
            request['owner'] = {'gap':'unknown data owner'}
            request['registry'] = {'gap':'unknown registry'}
            if place == 'native': reselect(f, 0)
            result = inspect(f)
            self.assertFalse(result.content_matches)
            self.assertTrue(any(p.endswith('.owner') for p in result.declared_gaps))
            self.assertEqual(request['registry'], {'gap':'unknown registry'})

    def test_unknown_current_predecessor_remains_unknown(self):
        f = bundle(); f['classifications'][0]['request']['expected_current_predecessor'] = {'gap':'unknown predecessor'}
        reselect(f, 0)
        self.assertFalse(inspect(f).content_matches)

    def test_native_handling_gap_keeps_independent_known_dcd_requirements(self):
        f = bundle(); f['handling']['request']['coverage'][0]['classifications'][0]['decision'] = {'gap':'unselected DCD'}
        reselect_handling(f)
        result = inspect(f)
        self.assertFalse(result.content_matches)
        self.assertEqual(len(result.classifications), 4)
        self.assertTrue(any(p.endswith('.decision') for p in result.declared_gaps))

    def test_double_handling_gap_cannot_be_selected_by_extra_native_body(self):
        f = bundle(); f['handling']['request']['coverage'][0]['classifications'][0]['decision'] = {'gap':'unselected DCD'}
        reselect_handling(f, request=True)
        with self.assertRaisesRegex(q.Rejection, 'classification-extra-body'): inspect(f)
        f['classifications'].pop(0);f['classification_selections'].pop(0)
        self.assertFalse(inspect(f).content_matches)

    def test_cross_body_same_version_policy_fork_rejects_even_if_each_selection_agrees(self):
        f = bundle(); f['classifications'][1]['request']['classifier_policy']['digest'] = sha(b'conflicting selected policy')
        reselect(f, 1, expectation=True)
        with self.assertRaises(q.Rejection): inspect(f)

    def test_same_exact_evidence_ref_reuse_with_consistent_fields_is_valid(self):
        f = bundle();share_evidence(f)
        self.assertTrue(inspect(f).content_matches)

    def test_same_exact_evidence_ref_cannot_claim_two_native_issuers(self):
        f = bundle();share_evidence(f)
        f['classifications'][1]['request']['evidence'][0]['issuer']['local_identity'] = 'conflicting-exact-evidence-issuer'
        reselect(f, 1, expectation=True)
        with self.assertRaisesRegex(q.Rejection, 'classification-evidence-ref-conflict'): inspect(f)

    def test_same_exact_evidence_ref_data_bindings_are_globally_consistent(self):
        for name in ('subject', 'source', 'representation'):
            f = bundle();target = 2 if name == 'source' else 1;share_evidence(f, target=target)
            request = f['classifications'][target]['request']
            if name == 'subject':
                request['subject']['local_identity'] = 'different-subject-for-same-evidence'
            elif name == 'source':
                request['subject'] = copy.deepcopy(f['classifications'][0]['request']['subject'])
            else: request['representation'] = 'different-evidence-representation'
            for evidence in request['evidence']:
                evidence['subject'] = copy.deepcopy(request['subject'])
                evidence['representation'] = request['representation']
            reselect(f, target, expectation=True)
            with self.subTest(name=name), self.assertRaisesRegex(q.Rejection, 'classification-evidence-ref-conflict'):
                inspect(f)

    def test_selection_side_evidence_conflict_cannot_hide_behind_native_gap(self):
        f = bundle();share_evidence(f)
        f['classifications'][1]['request']['evidence'][0]['issuer'] = {'gap':'native issuer unavailable'}
        reselect(f, 1)
        f['classification_selections'][1]['expected_request']['evidence'][0]['issuer']['local_identity'] = 'conflicting-selected-issuer'
        with self.assertRaisesRegex(q.Rejection, 'classification-evidence-ref-conflict'): inspect(f)

    def test_gap_first_does_not_hide_two_later_known_evidence_conflicts(self):
        for reverse in (False, True):
            f = bundle();share_evidence(f)
            evidence = f['classifications'][0]['request']['evidence'][0]
            evidence['issuer'] = {'gap':'first native evidence issuer unknown'}
            reselect(f, 0)
            f['classification_selections'][0]['expected_request']['evidence'][0]['issuer']['local_identity'] = 'first-known-issuer'
            f['classifications'][1]['request']['evidence'][0]['issuer']['local_identity'] = 'second-known-issuer'
            reselect(f, 1, expectation=True)
            if reverse:
                f['classifications'].reverse();f['classification_selections'].reverse()
            with self.subTest(reverse=reverse), self.assertRaisesRegex(q.Rejection, 'classification-evidence-ref-conflict'):
                inspect(f)

    def test_different_evidence_revision_has_independent_declared_fields(self):
        f = bundle();share_evidence(f)
        evidence = f['classifications'][1]['request']['evidence'][0]
        evidence['reference']['identity']['revision'] = 'v2'
        evidence['reference']['digest'] = sha(b'new immutable evidence revision')
        evidence['issuer']['local_identity'] = 'independent-issuer-for-new-revision'
        reselect(f, 1, expectation=True)
        self.assertTrue(inspect(f).content_matches)

    def test_original_downstream_authorization_is_not_classification_source(self):
        for kind, owner in (('DataHandlingDecision', 'Data Handling Authority'), ('OperationAuthorizationDecision', BP03)):
            f = bundle(); f['classifications'][0]['request']['classifier_policy'] = ref(kind, 'downstream', owner)
            reselect(f, 0, expectation=True)
            with self.subTest(kind=kind), self.assertRaises(q.Rejection): inspect(f)

    def test_replay_and_all_matching_claims_prove_no_source_currentness_or_registry(self):
        f = bundle(); first = inspect(f)
        self.assertEqual(inspect(f), first)
        self.assertEqual(first.remaining_proofs, q.UNPROVEN)
        self.assertEqual(len(first.remaining_proofs), 10)
        for name in ('permission', 'current', 'eligible', 'admitted', 'consume', 'authorized'):
            self.assertNotIn(name, vars(first))

    def test_closed_shapes_canonical_bytes_and_invalid_kind(self):
        f = bundle(); raw = wire(f['classifications'][0])
        self.assertEqual(q.encode(q.CONTENT, q.decode(q.CONTENT, raw)), raw)
        for malformed in (b' ' + raw, raw + b'\n', b'{"type":"x","type":"y"}'):
            with self.assertRaises(q.Rejection): q.decode(q.CONTENT, malformed)
        for kind in ([], {}, None, 'unknown'):
            with self.assertRaises(q.Rejection): q.encode(kind, f['classifications'][0])
        for field in ('current', 'permission', 'not_required', 'read_query_digest'):
            selection = copy.deepcopy(f['classification_selections'][0]);selection[field] = True
            with self.assertRaises(q.Rejection): q.encode(q.SELECTION, selection)

    def test_resource_and_collection_limits_before_content_decode(self):
        f = bundle()
        args = (wire(f['payload']), wire(f['decision']), wire(f['consumer']))
        options = dict(selection_raw=wire(f['selection']), handling_raw=wire(f['handling']),
                       handling_selection_raw=wire(f['handling_selection']))
        for raws, selections in ((None, ()), ((b'{}',) * 33, (b'{}',) * 33), ((b'x' * 65537,), (b'{}',)),
                                  ((b'{}',), ()), (('not-bytes',), (b'{}',))):
            with self.assertRaises(q.Rejection): q.bind(*args, **options, classification_raws=raws, classification_selection_raws=selections)
        with self.assertRaises(q.Rejection): q.decode(q.CONTENT, b'x' * 65537)


if __name__ == '__main__':
    unittest.main()
