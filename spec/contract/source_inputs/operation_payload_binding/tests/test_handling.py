"""Full Handling declaration joins; no true classification, currentness or use."""
import copy
import unittest

import binding as b
from test_binding import BP03, bundle, context, decision_ref, identity, payload, ref, sha, wire

DHA = 'Data Handling Authority'
CONTENT = 'ProjectionHandlingContent'


def class_id(name):
    return dict(space='fixture-governed-class', namespace_owner='fixture-class-namespace', local_identity=name)


def handling_request():
    p = payload(); actor = context()['actor']
    coverage = []
    for kind, name in [('ExecutionGrantSnapshot', 'grant'), ('ExecutionGrantStatusSnapshot', 'status')]:
        coverage.append(dict(source=ref(kind, 'projection', BP03), representation='native_projection_jcs',
            classifications=[dict(decision=ref('DataClassificationDecision', name+'-zeta', 'Data Classification Authority'),
                                  outputs=[class_id('class-zeta'), class_id('class-alpha')]),
                             dict(decision=ref('DataClassificationDecision', name+'-alpha', 'Data Classification Authority'),
                                  outputs=[class_id('class-second')])]))
    return dict(actor=actor, action='read', purpose=p['purpose'], representation=p['representation'],
                destination=p['destination'], environment=p['environment'],
                policy=ref('HandlingPolicyRevision', 'independent-handling-policy'),
                idempotency_identity='independent-handling-request',
                expected_current_predecessor=ref('DataHandlingDecision', 'handling', DHA),
                coverage=coverage,
                predicates={name:dict(applicability='required', rule=ref('PredicateRule', name+'-rule'),
                                      sources=[ref('OriginalPredicateContent', name+'-predicate')])
                            for name in ('privacy','lifecycle','export','content_safety')})


def handling_decision(outcome='allowed'):
    return dict(encoding='veronica-projection-handling-content-jcs-v1', type='DataHandlingDecision', authority=DHA,
                identity=identity('DataHandlingDecision','handling','v2'), request=handling_request(),
                outcome=outcome, reason='synthetic independently selected Handling declaration')


def handling_ref(value):
    return dict(type='DataHandlingDecision', authority=DHA, identity=copy.deepcopy(value['identity']), digest=sha(wire(value)))


def handled_bundle(kind='ExecutionGrantSnapshot', *, oad='authorized', handling='allowed'):
    f = bundle(kind, oad)
    selected_handling = handling_ref(handling_decision(handling))
    # Independent complete request/ref choices precede mutations of supplied bodies.
    f['handling_selection'] = dict(encoding='veronica-projection-handling-operation-selection-jcs-v1',
        expected_handling=copy.deepcopy(selected_handling), expected_request=handling_request())
    f['handling'] = handling_decision(handling)
    for ctx in (f['decision']['request'], f['selection']['expected_request'], f['consumer']['authorization_context']):
        ctx['handling'] = copy.deepcopy(selected_handling)
    selected_oad = decision_ref(f['decision'])
    f['selection']['expected_oad'] = copy.deepcopy(selected_oad)
    f['consumer']['oad'] = copy.deepcopy(selected_oad)
    return f


def inspect(f):
    return b.bind_with_handling(wire(f['payload']), wire(f['decision']), wire(f['consumer']),
        selection_raw=wire(f['selection']), handling_raw=wire(f['handling']),
        handling_selection_raw=wire(f['handling_selection']))


def reselect(f, *, request=False):
    """Explicit synthetic ref reselection; full expected request stays fixed by default."""
    selected = handling_ref(f['handling'])
    f['handling_selection']['expected_handling'] = copy.deepcopy(selected)
    if request:
        f['handling_selection']['expected_request'] = copy.deepcopy(f['handling']['request'])
    for ctx in (f['decision']['request'], f['selection']['expected_request'], f['consumer']['authorization_context']):
        ctx['handling'] = copy.deepcopy(selected)
    selected_oad = decision_ref(f['decision'])
    f['selection']['expected_oad'] = copy.deepcopy(selected_oad)
    f['consumer']['oad'] = copy.deepcopy(selected_oad)


class HandlingOperationTests(unittest.TestCase):
    def test_complete_dual_coverage_serves_each_single_projection(self):
        for kind in ('ExecutionGrantSnapshot','ExecutionGrantStatusSnapshot'):
            f = handled_bundle(kind)
            before = wire(f['handling'])
            result = inspect(f)
            self.assertTrue(result.content_matches)
            self.assertEqual((result.native_outcome,result.handling_outcome),('authorized','allowed'))
            self.assertEqual(result.handling_digest,sha(before))
            self.assertEqual(result.payload_digest,sha(wire(payload(kind))))
            self.assertEqual(wire(f['handling']),before)
            self.assertEqual(len(f['handling']['request']['coverage']),2)

    def test_all_noncontradictory_native_outcomes_are_only_content(self):
        for oad in ('authorized','denied','unresolved'):
            for handling in ('allowed','denied','unresolved'):
                f = handled_bundle(oad=oad,handling=handling)
                if oad=='authorized' and handling!='allowed':
                    continue
                result = inspect(f)
                self.assertTrue(result.content_matches)
                self.assertEqual((result.native_outcome,result.handling_outcome),(oad,handling))
                self.assertEqual(result.remaining_proofs,b.HANDLING_UNPROVEN)
                for name in ('permission','current','eligible','admitted','consume','authorized'):
                    self.assertNotIn(name,vars(result))

    def test_authorized_oad_with_denied_or_unresolved_exact_handling_rejects(self):
        for outcome in ('denied','unresolved'):
            f = handled_bundle(handling=outcome)
            # Both native bytes remain independently parseable; their join contradicts direction.
            b.c.decode(wire(f['handling']),CONTENT)
            b.c.decode(wire(f['decision']),b.NATIVE)
            with self.subTest(outcome=outcome), self.assertRaisesRegex(b.Rejection,'authorized-oad-with-nonallowed-handling'):
                inspect(f)

    def test_changed_whole_handling_bytes_cannot_borrow_its_ref(self):
        f = handled_bundle(); f['handling']['reason'] = 'different full candidate bytes'
        with self.assertRaises(b.Rejection): inspect(f)

    def test_reference_from_request_hash_cannot_replace_full_handling_hash(self):
        f = handled_bundle(); wrong = handling_ref(f['handling']); wrong['digest'] = sha(wire(f['handling']['request']))
        f['handling_selection']['expected_handling'] = wrong
        with self.assertRaises(b.Rejection): inspect(f)

    def test_wrong_owner_kind_or_unversioned_handling_rejects(self):
        for field in ('authority','type','revision'):
            f = handled_bundle()
            if field=='revision': del f['handling']['identity']['revision']
            else: f['handling'][field] = 'other-owner-or-kind'
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_same_version_source_or_handling_reference_forks_reject(self):
        for variant in ('handling','policy'):
            f = handled_bundle()
            if variant=='handling': f['handling_selection']['expected_handling']['digest'] = sha(b'other same-version handling')
            else: f['handling_selection']['expected_request']['policy']['digest'] = sha(b'other same-version policy')
            with self.subTest(variant=variant), self.assertRaises(b.Rejection): inspect(f)

    def test_each_scope_dimension_binds_actual_request_even_if_dhd_selection_agrees(self):
        for field in ('actor','action','purpose','representation','destination','environment'):
            f = handled_bundle(); req = f['handling']['request']
            if field=='actor': req[field]['lineage']['principal']['local_identity'] = 'other-principal'
            elif field=='action': req[field] = 'write'
            elif field=='purpose': req[field] = 'other Handling purpose'
            elif field=='representation': req[field] = 'other representation'
            else: req[field] = ref('ReadDestination' if field=='destination' else 'ReadEnvironment','other-'+field)
            reselect(f,request=True)
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_coverage_without_actual_target_rejects_even_with_full_matching_expectation(self):
        f = handled_bundle(); f['handling']['request']['coverage'] = f['handling']['request']['coverage'][1:]
        reselect(f,request=True)
        with self.assertRaisesRegex(b.Rejection,'handling-source-coverage-binding'): inspect(f)

    def test_target_revision_or_digest_cannot_be_changed_in_coverage(self):
        for field in ('revision','digest'):
            f = handled_bundle(); source = f['handling']['request']['coverage'][0]['source']
            if field=='revision': source['identity']['revision'] = 'v2'
            else: source['digest'] = sha(b'other projection bytes')
            reselect(f,request=True)
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_second_coverage_is_not_filtered_out_for_a_single_target(self):
        f = handled_bundle(); f['handling']['request']['coverage'].pop()
        reselect(f)
        with self.assertRaises(b.Rejection): inspect(f)

    def test_dcd_order_missing_entry_and_output_order_preserve_full_independent_expectation(self):
        for variant in ('dcd-order','dcd-missing','output-order'):
            f = handled_bundle(); items = f['handling']['request']['coverage'][0]['classifications']
            if variant=='dcd-order': items.reverse()
            elif variant=='dcd-missing': items.pop()
            else: items[0]['outputs'].reverse()
            reselect(f)
            with self.subTest(variant=variant), self.assertRaises(b.Rejection): inspect(f)

    def test_same_exact_dcd_with_conflicting_outputs_across_coverage_rejects(self):
        f = handled_bundle(); coverage = f['handling']['request']['coverage']
        coverage[1]['classifications'][0]['decision'] = copy.deepcopy(coverage[0]['classifications'][0]['decision'])
        coverage[1]['classifications'][0]['outputs'] = [class_id('conflicting-output')]
        reselect(f,request=True)
        with self.assertRaisesRegex(b.Rejection,'handling-classification-output-conflict'): inspect(f)

    def test_known_dcd_output_conflict_is_not_hidden_by_expected_output_gap(self):
        f = handled_bundle(); f['handling_selection']['expected_request']['coverage'][0]['classifications'][0]['outputs'] = {'gap':'unselected outputs'}
        f['handling']['request']['coverage'][1]['classifications'][0]['decision'] = copy.deepcopy(f['handling']['request']['coverage'][0]['classifications'][0]['decision'])
        f['handling']['request']['coverage'][1]['classifications'][0]['outputs'] = [class_id('conflicting-output')]
        reselect(f)
        with self.assertRaises(b.Rejection): inspect(f)

    def test_independent_handling_policy_idempotency_predecessor_need_not_equal_oad(self):
        f = handled_bundle(); hreq = f['handling']['request']; oreq = f['decision']['request']
        self.assertNotEqual(hreq['policy'],oreq['sources']['policy_inputs'][0])
        self.assertNotEqual(hreq['idempotency_identity'],oreq['idempotency_identity'])
        self.assertNotEqual(hreq['expected_current_predecessor'],oreq['expected_current_predecessor'])
        self.assertTrue(inspect(f).content_matches)

    def test_full_expected_request_includes_non_scope_policy_and_predicates(self):
        for field in ('policy','idempotency_identity','predicates'):
            f = handled_bundle(); req = f['handling']['request']
            if field=='policy': req[field] = ref('HandlingPolicyRevision','different-handling-policy')
            elif field=='idempotency_identity': req[field] = 'different-handling-request'
            else: req[field]['privacy']['sources'] = [ref('OriginalPredicateContent','different-privacy')]
            reselect(f)
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_handling_and_selection_gaps_are_never_filled_by_other_inputs(self):
        for location in ('body','selection'):
            f = handled_bundle()
            req = f['handling']['request'] if location=='body' else f['handling_selection']['expected_request']
            req['policy'] = {'gap':'unestablished original Handling policy'}
            if location=='body': reselect(f)
            result = inspect(f)
            self.assertFalse(result.content_matches)
            self.assertTrue(any(x.endswith('.policy') for x in result.declared_gaps))
            self.assertEqual(req['policy'],{'gap':'unestablished original Handling policy'})

    def test_complete_handling_body_does_not_fill_oad_or_consumer_handling_ref_gap(self):
        for location in ('native','consumer','selection'):
            f = handled_bundle()
            req = f['decision']['request'] if location=='native' else f['consumer']['authorization_context'] if location=='consumer' else f['selection']['expected_request']
            req['handling'] = {'gap':'unselected exact Handling reference'}
            if location=='native':
                changed = decision_ref(f['decision']); f['selection']['expected_oad']=copy.deepcopy(changed);f['consumer']['oad']=copy.deepcopy(changed)
            result = inspect(f)
            self.assertFalse(result.content_matches)
            self.assertTrue(any(x.endswith('.handling') for x in result.declared_gaps))

    def test_known_conflict_survives_unrelated_policy_or_predicate_gap(self):
        for gap in ('policy','predicate'):
            f = handled_bundle()
            if gap=='policy': f['handling']['request']['policy']={'gap':'unknown policy'}
            else: f['handling']['request']['predicates']['privacy']={'gap':'unknown predicate'}
            f['handling']['request']['coverage'][0]['classifications'].reverse(); reselect(f)
            with self.subTest(gap=gap), self.assertRaises(b.Rejection): inspect(f)

    def test_unknown_coverage_remains_unknown_not_assumed_to_cover_target(self):
        f = handled_bundle(); f['handling']['request']['coverage'] = {'gap':'no complete original coverage'}
        reselect(f)
        result = inspect(f)
        self.assertFalse(result.content_matches)
        self.assertTrue(any(x.endswith('.coverage') for x in result.declared_gaps))

    def test_inapplicable_claim_and_replay_do_not_prove_exemption_or_currentness(self):
        f = handled_bundle()
        for req in (f['handling']['request'],f['handling_selection']['expected_request']):
            req['predicates']['privacy'].update(applicability='inapplicable',sources=[])
        reselect(f)
        first = inspect(f); second = inspect(f)
        self.assertEqual(first,second)
        self.assertTrue(first.content_matches)
        for proof in ('complete_classification_evidence_order_and_predicate_proofs','current_policy_handling_grant_and_oad_proofs','approval_credential_and_other_predicate_requirements','lawful_handling_content_access'):
            self.assertIn(proof,first.remaining_proofs)

    def test_projection_handling_cannot_be_used_as_oad_self_handling(self):
        f = handled_bundle(); f['payload']['target']=copy.deepcopy(f['consumer']['oad'])
        with self.assertRaises(b.Rejection): inspect(f)

    def test_selection_does_not_accept_old_query_digest_or_authority_flags(self):
        for field in ('read_query_digest','role','current','permission'):
            f = handled_bundle(); f['handling_selection'][field] = sha(b'later query') if field=='read_query_digest' else 'caller claim'
            with self.subTest(field=field), self.assertRaises(b.Rejection): inspect(f)

    def test_canonical_versioned_selection_and_six_frame_resource_limit(self):
        f = handled_bundle(); raw=wire(f['handling_selection'])
        self.assertEqual(b.decode(b.HANDLING_SELECTION,raw),f['handling_selection'])
        for bad in (b' '+raw,raw+b'\n',raw[:-1]+b',"encoding":"duplicate"}',b'\xff'):
            with self.assertRaises(b.Rejection): b.decode(b.HANDLING_SELECTION,bad)
        for kind in (None,[],{},True):
            with self.assertRaises(b.Rejection): b.encode(kind,f['handling_selection'])
        frames=[wire(f['payload']),wire(f['decision']),wire(f['consumer']),wire(f['selection']),wire(f['handling']),raw]
        for index in range(6):
            changed=list(frames);changed[index]=b'x'*65537
            with self.subTest(index=index), self.assertRaises(b.Rejection):
                b.bind_with_handling(*changed[:3],selection_raw=changed[3],handling_raw=changed[4],handling_selection_raw=changed[5])

    def test_original_four_frame_relation_remains_separate_from_handling_body_join(self):
        f = handled_bundle(handling='denied')
        original = b.bind(wire(f['payload']),wire(f['decision']),wire(f['consumer']),selection_raw=wire(f['selection']))
        self.assertTrue(original.content_matches)
        self.assertEqual(original.remaining_proofs,b.UNPROVEN)
        with self.assertRaises(b.Rejection): inspect(f)
