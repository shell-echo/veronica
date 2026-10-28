"""Independent intent only: no Handling/read OAD issuance, authentication or read."""
import copy
import unittest
from unittest.mock import patch
from fixtures import c, source
from projection_read_fixtures import ACCESS, QUERY, REPORT, HANDLING_EXPECTATION, shared_handling, READ_AUTHORIZATION_EXPECTATION, install_authorization_reads
from test_commercial_projection_read import bundle, read, reports, access, ROLES, SCOPE_FIELDS, PROTECTED
from test_issuer_status import select_oad, GAP


def bases(f, role=None, mutate=None):
    values = copy.deepcopy(f['projection_access_bases'])
    if mutate:mutate(values[role])
    return [c.encode(v, ACCESS) for v in values.values()]


def reframe(f, role, mutate):
    """Deliberately select a new caller read intent; do not derive permission evidence."""
    f = copy.deepcopy(f);q = f['projection_queries'][role];mutate(q['access'])
    raw = c.encode(q, QUERY);r = f['projection_reports'][role]
    r.update(access=copy.deepcopy(q['access']), request_digest=c.digest(raw))
    if r['cut'] is not None:r['cut']['scope_digest'] = c.digest(c.common.canonical_json({k:r[k] for k in SCOPE_FIELDS}))
    f['projection_query_raws'] = [c.encode(v, QUERY) for v in f['projection_queries'].values()]
    f['projection_read_raws'] = [c.encode(v, REPORT) for v in f['projection_reports'].values()]
    f['projection_access_bases'][role]['read_query_digest'] = c.digest(raw)
    f['handling_expectations'][role]['read_query_digest'] = c.digest(raw)
    f['handling_expectations'][role]['request'].update(**copy.deepcopy(q['access']))
    f['handling_expectation_raws'] = [c.encode(v, HANDLING_EXPECTATION) for v in f['handling_expectations'].values()]
    f['read_authorization_expectations'][role]['read_query_digest'] = c.digest(raw)
    for field in ('representation','destination','environment'):
        f['read_authorization_expectations'][role]['request'][field]=copy.deepcopy(q['access'][field])
    f['read_authorization_expectation_raws'] = [c.encode(v, READ_AUTHORIZATION_EXPECTATION) for v in f['read_authorization_expectations'].values()]
    f['projection_access_raws'] = [c.encode(v, ACCESS) for v in f['projection_access_bases'].values()]
    return install_authorization_reads(f)


class ProjectionReadAccessTests(unittest.TestCase):
    def test_full_independent_bases_remain_unverified_not_permission(self):
        for kind in ('child', 'grandchild'):
            f = bundle(kind);out = read(f)
            self.assertEqual((out.wire_outcome, out.reason, out.assurance),
                             ('unresolved', c.commercial.STATUS_FINAL, 'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs, c.UNPROVEN)
            for k in ('authorized', 'authenticated', 'usable'):self.assertNotIn(k, out.__dict__)

    def test_basis_is_closed_required_and_not_a_decision_or_boolean_certificate(self):
        f = bundle();value = f['projection_access_bases'][ROLES[0]]
        for field in (*value, 'outcome', 'status', 'authenticated', 'authorized', 'data_scope', 'key', 'head'):
            v = copy.deepcopy(value)
            if field in v:del v[field]
            else:v[field] = True
            with self.subTest(field=field), self.assertRaises(c.Rejection):c.encode(v, ACCESS)

    def test_access_scope_requires_action_representation_destination_and_environment(self):
        f = bundle()
        for field in ('action', 'representation', 'destination', 'environment'):
            for kind, value in ((QUERY, f['projection_queries'][ROLES[0]]), (REPORT, f['projection_reports'][ROLES[0]])):
                v = copy.deepcopy(value);del v['access'][field]
                with self.subTest(field=field, kind=kind), self.assertRaises(c.Rejection):c.encode(v, kind)

    def test_basis_roles_sets_bytes_and_limits(self):
        f = bundle();raws = f['projection_access_raws']
        for bad in (None, b'not-a-set', [raws[0]] * 3, ['read-basis.json'], [b' ' * 65537] * 2):
            with self.subTest(type=type(bad)), self.assertRaises(c.Rejection):read(f, projection_read_access_bases=bad)
        with self.assertRaisesRegex(c.Rejection, 'duplicate-projection-read-role'):
            read(f, projection_read_access_bases=[raws[0], raws[0]])

    def test_order_does_not_choose_a_permission_or_current_winner(self):
        f = bundle('grandchild')
        self.assertEqual(read(f, projection_read_access_bases=list(reversed(f['projection_access_raws']))).reason, c.commercial.STATUS_FINAL)

    def test_missing_each_basis_stops_only_that_source_payload(self):
        f = bundle()
        for role, content, cut, prefix in ((ROLES[0], 'commercial_grant_content', 'commercial_grant_cut', 'commercial-grant'),
                                        (ROLES[1], 'issuer_status_content', 'issuer_status_cut', 'issuer-status')):
            raw = [c.encode(v, ACCESS) for r, v in f['projection_access_bases'].items() if r != role]
            out = read(f, projection_read_access_bases=raw, **{content:b'not-json', cut:b'not-json'})
            self.assertEqual(out.reason, 'missing-' + prefix + '-projection-read-access-basis')

    def test_read_allowed_current_does_not_fill_missing_basis(self):
        f = bundle()
        with patch.object(c, 'decode', wraps=c.decode) as decode:
            out = read(f, projection_read_access_bases=(), commercial_grant_content=b'not-json', issuer_status_content=b'not-json')
        self.assertEqual(out.reason, 'missing-commercial-grant-projection-read-access-basis')
        self.assertFalse(any(x.args[1] in PROTECTED for x in decode.call_args_list))

    def test_each_handling_read_authorization_destination_environment_gap_stays_unresolved(self):
        f = bundle()
        for field in ('handling', 'read_authorization', 'destination', 'environment'):
            raw = bases(f, ROLES[0], lambda v:v.update({field:copy.deepcopy(GAP)}))
            out = read(f, projection_read_access_bases=raw, commercial_grant_content=b'not-json')
            self.assertEqual(out.reason, 'commercial-grant-projection-read-access-input-gap')

    def test_each_independent_authentication_source_gap_is_not_filled_by_labels(self):
        f = bundle()
        for field in f['projection_access_bases'][ROLES[0]]['authentication_sources']:
            raw = bases(f, ROLES[0], lambda v:v['authentication_sources'].update({field:copy.deepcopy(GAP)}))
            self.assertEqual(read(f, projection_read_access_bases=raw, commercial_grant_content=b'not-json').reason,
                             'commercial-grant-projection-read-access-input-gap')

    def test_authentication_source_roles_are_required_and_closed(self):
        f = bundle()
        for field in (*f['projection_access_bases'][ROLES[0]]['authentication_sources'], 'login_session'):
            v = copy.deepcopy(f['projection_access_bases'][ROLES[0]])
            if field in v['authentication_sources']:del v['authentication_sources'][field]
            else:v['authentication_sources'][field] = True
            with self.subTest(field=field), self.assertRaises(c.Rejection):c.encode(v, ACCESS)

    def test_parent_spawn_oad_cannot_be_final_read_authorization(self):
        f = bundle();raw = bases(f, ROLES[0], lambda v:v.update(read_authorization=copy.deepcopy(f['e']['requested'])))
        for changes in ({}, {'projection_read_queries':()}, {'spawn_authorization_content':None}, {'spawn_authorization_read':None}):
            with self.subTest(changes=changes), self.assertRaisesRegex(c.Rejection, 'spawn-authorization-substitution'):
                read(f, projection_read_access_bases=raw, **changes)

    def test_parent_oad_same_version_other_digest_is_a_fork_not_an_independent_read_oad(self):
        f = bundle();ref = copy.deepcopy(f['e']['requested']);ref['digest'] = c.digest(b'forked parent OAD')
        raw = bases(f, ROLES[0], lambda v:v.update(read_authorization=ref))
        with self.assertRaisesRegex(c.Rejection, 'content-source-conflict'):read(f, projection_read_access_bases=raw)

    def test_handling_keeps_its_own_type_owner_and_version(self):
        f = bundle()
        for field in ('type', 'authority', 'version'):
            v = copy.deepcopy(f['projection_access_bases'][ROLES[0]])
            if field == 'type':v['handling']['type'] = v['handling']['identity']['space'] = 'OperationAuthorizationDecision'
            elif field == 'authority':v['handling']['authority'] = 'BP03 Authorization Authority'
            else:del v['handling']['identity']['revision']
            with self.subTest(field=field), self.assertRaises(c.Rejection):c.encode(v, ACCESS)

    def test_read_authorization_keeps_bp03_oad_kind_owner_version(self):
        f = bundle()
        for field in ('type', 'authority', 'version'):
            v = copy.deepcopy(f['projection_access_bases'][ROLES[0]])
            if field == 'type':v['read_authorization']['type'] = v['read_authorization']['identity']['space'] = 'AgentRun'
            elif field == 'authority':v['read_authorization']['authority'] = 'Data Handling Authority'
            else:del v['read_authorization']['identity']['revision']
            with self.subTest(field=field), self.assertRaises(c.Rejection):c.encode(v, ACCESS)

    def test_distinct_reference_does_not_prove_read_oad_operation_or_authenticity(self):
        f = bundle();ref = copy.deepcopy(f['e']['requested']);ref['identity']['revision'] = 'independent-unproven-revision'
        out = read(f, projection_read_access_bases=bases(f, ROLES[0], lambda v:v.update(read_authorization=ref)),
                   projection_read_authorization_contents=None,projection_read_authorization_expectations=(),
                   projection_authorization_read_queries=(),projection_authorization_reads=())
        self.assertEqual((out.wire_outcome, out.assurance), ('unresolved', 'unverified_source_candidate'))
        self.assertEqual(out.remaining_proofs, c.UNPROVEN)

    def test_shared_exact_handling_or_read_oad_does_not_imply_unselected_uniqueness_rule(self):
        f = shared_handling(bundle());v = copy.deepcopy(f['projection_access_bases'])
        self.assertEqual(read(f).reason,c.commercial.STATUS_FINAL)
        v[ROLES[1]]['read_authorization']=copy.deepcopy(v[ROLES[0]]['read_authorization'])
        out=read(f,projection_read_access_bases=[c.encode(x,ACCESS) for x in v.values()],
                 projection_read_authorization_contents=None,projection_read_authorization_expectations=(),
                   projection_authorization_read_queries=(),projection_authorization_reads=())
        self.assertEqual((out.wire_outcome,out.reason,out.assurance),
                         ('unresolved','missing-commercial-grant-read-authorization-read-query','unverified_source_candidate'))

    def test_basis_reader_full_lineage_is_bound_before_missing_read_partners(self):
        f = bundle()
        for field in ('business_application', 'client_application', 'tenant', 'principal'):
            raw = bases(f, ROLES[0], lambda v:v['actor']['lineage'][field].update(local_identity='other'))
            with self.subTest(field=field), self.assertRaisesRegex(c.Rejection, 'reader-binding'):
                read(f, projection_read_queries=(), projection_reads=(), projection_read_access_bases=raw)

    def test_phase_action_and_representation_are_explicit_supported_profile(self):
        f = bundle()
        for field, value in (('phase', 'dispatch'), ('action', 'spawn'), ('representation', 'metadata_only')):
            v = copy.deepcopy(f['projection_access_bases'][ROLES[0]]);v[field] = value
            with self.subTest(field=field), self.assertRaises(c.Rejection):c.encode(v, ACCESS)

    def test_basis_purpose_conflict_is_not_hidden_by_missing_original_native(self):
        f = bundle();raw = bases(f, ROLES[0], lambda v:v.update(purpose='different purpose'))
        with self.assertRaisesRegex(c.Rejection, 'purpose-binding'):
            read(f, spawn_authorization_content=None, projection_read_access_bases=raw)

    def test_basis_exact_source_and_projection_role_are_required(self):
        f = bundle()
        for field in ('role', 'source'):
            v = copy.deepcopy(f['projection_access_bases'][ROLES[0]])
            if field == 'role':v['role'] = ROLES[1]
            else:v['source']['digest'] = c.digest(b'other source')
            raw = c.common.canonical_json(v)
            with self.subTest(field=field), self.assertRaises(c.Rejection):read(f, projection_read_access_bases=[raw])

    def test_basis_native_source_conflict_survives_missing_read_and_payload_expectations(self):
        f = bundle();raw = bases(f, ROLES[0], lambda v:v['source'].update(digest=c.digest(b'wrong known source')))
        with self.assertRaisesRegex(c.Rejection, 'access-native-source-binding'):
            read(f, projection_read_queries=(), projection_reads=(), commercial_grant_expectation=None,
                 issuer_status_expectation=None, projection_read_access_bases=raw, projection_handling_expectations=(),
                 projection_read_authorization_expectations=(),projection_authorization_read_queries=(),projection_authorization_reads=())

    def test_exact_read_query_digest_not_a_report_or_parent_query_hash(self):
        f = bundle()
        for wrong in (c.digest(f['projection_read_raws'][0]), c.digest(f['aqr']), c.digest(b'other read request')):
            raw = bases(f, ROLES[0], lambda v:v.update(read_query_digest=wrong))
            with self.assertRaisesRegex(c.Rejection, 'access-read-query-binding'):read(f, projection_read_access_bases=raw)

    def test_basis_query_hash_checks_report_even_without_query(self):
        f = bundle();raw = bases(f, ROLES[0], lambda v:v.update(read_query_digest=c.digest(b'wrong expected query')))
        with self.assertRaisesRegex(c.Rejection, 'access-read-query-binding'):
            read(f, projection_read_queries=(), projection_read_access_bases=raw)

    def test_basis_destination_and_environment_are_independently_expected(self):
        f = bundle()
        for field in ('destination', 'environment'):
            raw = bases(f, ROLES[0], lambda v:v[field].update(digest=c.digest(b'wrong known target')))
            with self.subTest(field=field), self.assertRaisesRegex(c.Rejection, 'access-intent-binding'):
                read(f, projection_read_access_bases=raw)

    def test_gap_in_destination_does_not_hide_known_environment_conflict(self):
        f = bundle()
        def mutate(v):v.update(destination=copy.deepcopy(GAP));v['environment']['digest'] = c.digest(b'wrong known env')
        with self.assertRaisesRegex(c.Rejection, 'access-intent-binding'):
            read(f, projection_read_access_bases=bases(f, ROLES[0], mutate))

    def test_query_gap_is_not_filled_by_known_basis_and_cannot_apply_negative(self):
        f = bundle()
        for field in ('destination', 'environment'):
            changed = reframe(f, ROLES[0], lambda v:v.update({field:copy.deepcopy(GAP)}))
            for raw in (changed['projection_read_raws'], access(changed, ROLES[0], 'denied')):
                out = read(changed, projection_reads=raw, commercial_grant_content=b'not-json')
                self.assertEqual(out.reason, 'commercial-grant-projection-read-context-incomplete')

    def test_report_cannot_be_borrowed_after_changing_query_destination_or_environment(self):
        f = bundle()
        for field in ('destination', 'environment'):
            q = copy.deepcopy(f['projection_queries']);q[ROLES[0]]['access'][field]['digest'] = c.digest(b'new intent')
            with self.subTest(field=field), self.assertRaises(c.Rejection):
                read(f, projection_read_queries=[c.encode(x, QUERY) for x in q.values()])

    def test_unversioned_authentication_destination_or_environment_stays_unknown(self):
        f = bundle()
        for field in ('destination', 'environment'):
            changed = reframe(f, ROLES[0], lambda v:v[field]['identity'].pop('revision'))
            changed['projection_access_bases'][ROLES[0]][field] = copy.deepcopy(changed['projection_queries'][ROLES[0]]['access'][field])
            out = read(changed, projection_read_access_bases=bases(changed))
            self.assertEqual(out.reason, 'commercial-grant-projection-read-context-incomplete')
        raw = bases(f, ROLES[0], lambda v:v['authentication_sources']['reader']['identity'].pop('revision'))
        self.assertEqual(read(f, projection_read_access_bases=raw).reason, 'commercial-grant-projection-read-access-input-gap')

    def test_authentication_sources_cannot_be_their_downstream_decisions_or_read_source(self):
        f = bundle();b = f['projection_access_bases'][ROLES[0]]
        forbidden = [b['source'], b['handling'], b['read_authorization'], f['q']['requested']['grant'],
                     source('AgentRun', 'future', 'BP01 Execution Authority'), source(ACCESS, 'transport')]
        for ref in forbidden:
            raw = copy.deepcopy(b);raw['authentication_sources']['handling_issuer'] = copy.deepcopy(ref)
            with self.subTest(kind=ref['type']), self.assertRaisesRegex(c.Rejection, 'authentication-upstream-role'):c.encode(raw, ACCESS)

    def test_known_authentication_fork_rejects_even_if_another_source_is_gap(self):
        f = bundle();v = copy.deepcopy(f['projection_access_bases'][ROLES[0]])
        v['authentication_sources']['source_issuer'] = copy.deepcopy(GAP)
        ref = copy.deepcopy(v['authentication_sources']['reader']);ref['digest'] = c.digest(b'fork')
        v['authentication_sources']['handling_issuer'] = ref
        with self.assertRaisesRegex(c.Rejection, 'content-source-conflict'):c.encode(v, ACCESS)

    def test_cross_role_authentication_or_decision_version_forks_reject(self):
        f = bundle()
        for field in ('handling', 'read_authorization', 'authentication_sources'):
            v = copy.deepcopy(f['projection_access_bases'])
            if field == 'authentication_sources':
                ref = copy.deepcopy(v[ROLES[0]][field]['reader']);ref['digest'] = c.digest(b'fork');v[ROLES[1]][field]['reader'] = ref
            else:
                v[ROLES[1]][field] = copy.deepcopy(v[ROLES[0]][field]);v[ROLES[1]][field]['digest'] = c.digest(b'fork')
            with self.subTest(field=field), self.assertRaisesRegex(c.Rejection, 'content-source-conflict'):
                read(f, projection_read_access_bases=[c.encode(x, ACCESS) for x in v.values()])

    def test_known_basis_error_not_hidden_by_other_role_missing_or_denied(self):
        f = bundle();raw = bases(f, ROLES[1], lambda v:v.update(purpose='wrong known purpose'))
        with self.assertRaisesRegex(c.Rejection, 'purpose-binding'):
            read(f, projection_read_access_bases=raw, projection_reads=access(f, ROLES[0], 'denied'))

    def test_missing_or_gapped_basis_does_not_hide_other_complete_bad_payload(self):
        f = bundle()
        for mode in ('missing', 'gap'):
            raw = [c.encode(v, ACCESS) for r, v in f['projection_access_bases'].items() if r != ROLES[0]] if mode == 'missing' else bases(f, ROLES[0], lambda v:v.update(handling=copy.deepcopy(GAP)))
            with self.subTest(mode=mode), self.assertRaises(c.Rejection):
                read(f, projection_read_access_bases=raw, issuer_status_content=b'not-json')

    def test_complete_scope_negative_remains_conservative_without_positive_basis(self):
        f = bundle();raw = [c.encode(f['projection_access_bases'][ROLES[1]], ACCESS)]
        out = read(f, projection_read_access_bases=raw, projection_reads=access(f, ROLES[0], 'denied'), commercial_grant_content=b'not-json')
        self.assertEqual((out.wire_outcome, out.assurance), ('blocked', 'unverified_source_candidate'))

    def test_original_oad_read_and_native_guards_precede_all_projection_payloads(self):
        f = bundle()
        for mode in ('missing', 'native-gap'):
            changed = f if mode == 'missing' else select_oad(f, lambda v:v['request']['sources'].update(policy_inputs=copy.deepcopy(GAP)))
            args = dict(spawn_authorization_read=None) if mode == 'missing' else {}
            with patch.object(c, 'decode', wraps=c.decode) as decode:
                read(changed, commercial_grant_content=b'not-json', issuer_status_content=b'not-json', **args)
            self.assertFalse(any(x.args[1] in PROTECTED for x in decode.call_args_list))

    def test_twelve_carriers_each_decode_once(self):
        f = bundle('grandchild')
        with patch.object(c, 'decode', wraps=c.decode) as decode:self.assertEqual(read(f).reason, c.commercial.STATUS_FINAL)
        for kind in (QUERY, REPORT, ACCESS):self.assertEqual(sum(x.args[1] == kind for x in decode.call_args_list), 2, kind)
        for kind in c.commercial.KINDS:self.assertEqual(sum(x.args[1] == kind for x in decode.call_args_list), 1, kind)

    def test_missing_access_input_is_rechecked_after_a_complete_call(self):
        f = bundle();self.assertEqual(read(f).reason, c.commercial.STATUS_FINAL)
        self.assertEqual(read(f, projection_read_access_bases=()).reason, 'missing-commercial-grant-projection-read-access-basis')

    def test_basis_canonical_nfc_size_and_no_wire_schema_selection(self):
        f = bundle();raw = f['projection_access_raws'][0]
        for bad in (b' '+raw, b' '*65537):
            with self.assertRaises(c.Rejection):read(f, projection_read_access_bases=[bad])
        v = copy.deepcopy(f['projection_access_bases'][ROLES[0]]);v['purpose'] = 'e\u0301'
        with self.assertRaises(c.Rejection):c.encode(v, ACCESS)
        v = copy.deepcopy(f['projection_access_bases'][ROLES[0]]);v['$schema'] = 'https://invalid.example/schema'
        with self.assertRaises(c.Rejection):c.encode(v, ACCESS)

    def test_post_grant_basis_cannot_be_original_oad_or_projection_upstream(self):
        f = bundle();ref = source(ACCESS, 'post-Grant-basis')
        value = copy.deepcopy(f['ac']);value['request']['sources']['policy_inputs'] = [ref]
        with self.assertRaisesRegex(c.Rejection, 'native-transport-source'):c.encode(value, 'SpawnAuthorizationContent')
        value = copy.deepcopy(f['sc']);value['applicability_inputs']['expiry'] = ref
        with self.assertRaisesRegex(c.Rejection, 'dependency-role'):c.encode(value, c.commercial.STATUS_CONTENT)
