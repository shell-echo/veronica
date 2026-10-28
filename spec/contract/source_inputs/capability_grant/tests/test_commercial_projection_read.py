"""Independent read intent/observations; no real service, permission or currentness."""
import copy
import unittest
from unittest.mock import patch
from fixtures import c
from projection_read_fixtures import QUERY, REPORT
from test_issuer_status import bundle, read, select_oad, GAP
from test_grant_values import bundle as initial_value_bundle, expectation as initial_value_expectation

ROLES = ('commercial_grant', 'issuer_status')
SCOPE_FIELDS = ('authorization', 'authorization_scope_digest', 'grant_request_digest', 'context',
                'selections', 'issuer_source', 'role', 'requested', 'access')
PROTECTED = (c.commercial.CONTENT, c.commercial.CUT, c.commercial.STATUS_CONTENT, c.commercial.STATUS_CUT)


def requests(f, role=None, mutate=None):
    values = copy.deepcopy(f['projection_queries'])
    if mutate:mutate(values[role])
    return [c.encode(v, QUERY) for v in values.values()]


def reports(f, role=None, mutate=None):
    values = copy.deepcopy(f['projection_reports'])
    if mutate:mutate(values[role])
    # Build a valid report cut from the independently chosen report scope, not source bytes.
    for value in values.values():
        if value['cut'] is not None:
            scope = {k: value[k] for k in SCOPE_FIELDS}
            value['cut']['scope_digest'] = c.digest(c.common.canonical_json(scope))
    return [c.encode(v, REPORT) for v in values.values()]


def access(f, role, value):
    return reports(f, role, lambda v: v.update(read_access=value, currentness='unknown', cut=None))


class CommercialProjectionReadTests(unittest.TestCase):
    def test_root_and_deep_independent_reads_never_authenticate_or_authorize(self):
        for kind in ('child', 'grandchild'):
            f = bundle(kind); out = read(f)
            self.assertEqual((out.wire_outcome, out.reason, out.assurance),
                ('unresolved', c.commercial.STATUS_FINAL, 'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs, c.UNPROVEN)
            self.assertNotEqual(f['projection_query_raws'][0], f['projection_query_raws'][1])
            self.assertNotEqual(f['projection_reports'][ROLES[0]]['cut']['token'], f['projection_reports'][ROLES[1]]['cut']['token'])
            for key in ('authorized', 'authenticated', 'usable'):self.assertNotIn(key, out.__dict__)

    def test_query_report_are_closed_and_required_without_head_key_or_status(self):
        f = bundle()
        for kind, value in ((QUERY, f['projection_queries'][ROLES[0]]), (REPORT, f['projection_reports'][ROLES[0]])):
            for field in (*value, 'head', 'key', 'status', 'authorized', 'authenticated'):
                v = copy.deepcopy(value)
                if field in v:del v[field]
                else:v[field] = 'invented'
                with self.subTest(kind=kind, field=field), self.assertRaises(c.Rejection):c.encode(v, kind)

    def test_cut_is_closed_required_and_has_no_cross_owner_head(self):
        f = bundle(); original = f['projection_reports'][ROLES[0]]
        for field in (*original['cut'], 'head', 'key', 'clock', 'fence'):
            v = copy.deepcopy(original)
            if field in v['cut']:del v['cut'][field]
            else:v['cut'][field] = 'invented'
            with self.subTest(field=field), self.assertRaises(c.Rejection):c.encode(v, REPORT)

    def test_role_requested_and_projection_kinds_owners_versions(self):
        f = bundle()
        for field in ('role', 'requested', 'kind', 'authority', 'version'):
            v = copy.deepcopy(f['projection_queries'][ROLES[0]])
            if field == 'role':v['role'] = ROLES[1]
            elif field == 'requested':v['requested'] = copy.deepcopy(v['selections'][ROLES[1]])
            elif field == 'kind':v['selections'][ROLES[0]]['type'] = 'AgentRun'
            elif field == 'authority':v['selections'][ROLES[0]]['authority'] = 'BusinessApplication'
            else:del v['selections'][ROLES[0]]['identity']['revision']
            with self.subTest(field=field), self.assertRaises(c.Rejection):c.encode(v, QUERY)

    def test_duplicate_role_never_selects_a_winner(self):
        f = bundle()
        for field, raws in (('projection_read_queries', f['projection_query_raws']), ('projection_reads', f['projection_read_raws'])):
            with self.subTest(field=field), self.assertRaisesRegex(c.Rejection, 'duplicate-projection-read-role'):
                read(f, **{field: [raws[0], raws[0]]})

    def test_role_collections_are_bounded_bytes_not_paths(self):
        f = bundle()
        for field, raws in (('projection_read_queries', f['projection_query_raws']), ('projection_reads', f['projection_read_raws'])):
            for bad in (None, b'wire-is-not-a-set', [raws[0]] * 3, ['source.json'], [b' ' * 65537] * 2):
                with self.subTest(field=field, type=type(bad)), self.assertRaises(c.Rejection):read(f, **{field: bad})

    def test_initial_workorder_accepts_empty_sets_but_rejects_spawn_projection_carriers(self):
        q, r, _, raws = initial_value_bundle('workorder')
        args = dict(source_contents=raws, value_expectations=[c.encode(initial_value_expectation(q), 'GrantValueExpectation')])
        for empty in ((), []):
            out = c.assess(c.encode(q, 'GrantReadQuery'), c.encode(r, 'GrantReadCandidate'),
                           projection_read_queries=empty, projection_reads=empty, **args)
            self.assertEqual(out.reason, 'missing-creation-proposal')
        f = bundle()
        with self.assertRaisesRegex(c.Rejection, 'unexpected-authorization-native-input'):
            c.assess(c.encode(q, 'GrantReadQuery'), c.encode(r, 'GrantReadCandidate'), projection_read_queries=f['projection_query_raws'], **args)

    def test_each_known_scope_dimension_binds_before_missing_report(self):
        f = bundle()
        for field in ('authorization', 'authorization_scope_digest', 'grant_request_digest', 'context', 'selections', 'issuer_source'):
            def mutate(v):
                if field in ('authorization_scope_digest', 'grant_request_digest'):v[field] = c.digest(b'wrong scope')
                elif field == 'context':v[field]['purpose'] = 'another protected source purpose'
                elif field == 'issuer_source':v[field]['payload_digest'] = c.digest(b'another original BA Grant')
                elif field == 'selections':v[field][ROLES[1]]['digest'] = c.digest(b'other selected status')
                else:v[field]['digest'] = c.digest(b'another OAD')
            with self.subTest(field=field), self.assertRaises(c.Rejection):
                read(f, projection_read_queries=requests(f, ROLES[0], mutate), projection_reads=())

    def test_known_bad_report_scope_is_not_hidden_by_missing_query(self):
        f = bundle()
        for field in ('context', 'selections', 'issuer_source', 'authorization_scope_digest'):
            def mutate(v):
                if field == 'context':v[field]['request_id'] = 'wrong consumer request'
                elif field == 'selections':v[field][ROLES[0]]['digest'] = c.digest(b'wrong source')
                elif field == 'issuer_source':v[field]['identity']['revision'] = 'wrong original Grant revision'
                else:v[field] = c.digest(b'wrong original OAD scope')
            with self.subTest(field=field), self.assertRaises(c.Rejection):
                read(f, projection_read_queries=(), projection_reads=reports(f, ROLES[0], mutate))

    def test_cross_role_scope_conflict_survives_missing_queries_and_payload_expectations(self):
        f = bundle()
        raw = reports(f, ROLES[1], lambda v:v['issuer_source']['identity'].update(revision='other-known-original-Grant'))
        with self.assertRaisesRegex(c.Rejection, 'projection-read-joint-scope-binding'):
            read(f, projection_read_queries=(), projection_reads=raw,
                 commercial_grant_expectation=None, issuer_status_expectation=None)

    def test_read_source_scope_checks_allowed_payload_without_either_content_expectation(self):
        f = bundle(status_change=lambda v:v['issuer_source']['identity'].update(revision='wrong-original-Grant'))
        with self.assertRaisesRegex(c.Rejection, 'projection-read-source-content-binding'):
            read(f, projection_reads=access(f, ROLES[0], 'denied'), commercial_grant_content=b'not-json',
                 commercial_grant_expectation=None, issuer_status_expectation=None)

    def test_original_read_scope_digest_covers_full_actor_tree_and_consumer_scope(self):
        f = bundle('grandchild')
        for field in ('actor', 'workorder', 'root', 'parent', 'parent_current', 'parent_grants', 'child', 'proposal', 'context', 'spawn_basis_digest'):
            original = {k: copy.deepcopy(f['aq'][k]) for k in (
                'operation', 'requested', 'actor', 'workorder', 'root', 'parent', 'parent_current', 'parent_grants',
                'child', 'child_request_digest', 'proposal', 'context', 'grant_request_digest', 'spawn_basis_digest')}
            original[field] = {'deliberately_different': field}
            wrong = c.digest(c.common.canonical_json(original))
            raw = requests(f, ROLES[0], lambda v:v.update(authorization_scope_digest=wrong))
            with self.subTest(field=field), self.assertRaisesRegex(c.Rejection, 'authorization-scope-binding'):
                read(f, projection_read_queries=raw)

    def test_cross_ba_context_cannot_be_a_source_read(self):
        f = bundle(); v = copy.deepcopy(f['projection_queries'][ROLES[0]])
        v['issuer_source']['issuer']['local_identity'] = 'other-BA'
        with self.assertRaisesRegex(c.Rejection, 'issuer-lineage'):c.encode(v, QUERY)

    def test_cross_client_tenant_principal_context_rejects(self):
        f = bundle()
        for field in ('client_application', 'tenant', 'principal'):
            raw = requests(f, ROLES[0], lambda v:v['context']['reader']['lineage'][field].update(local_identity='another'))
            with self.subTest(field=field), self.assertRaisesRegex(c.Rejection, 'context-binding'):read(f, projection_read_queries=raw)

    def test_request_digest_is_exact_query_bytes(self):
        f = bundle()
        raw = reports(f, ROLES[0], lambda v:v.update(request_digest=c.digest(b'other query')))
        with self.assertRaisesRegex(c.Rejection, 'projection-read-request-binding'):read(f, projection_reads=raw)

    def test_missing_query_never_uses_report_only_negative(self):
        f = bundle(); raw = access(f, ROLES[0], 'denied')
        remaining = [c.encode(f['projection_queries'][ROLES[1]], QUERY)]
        out = read(f, projection_read_queries=remaining, projection_reads=raw, commercial_grant_content=b'not-json')
        self.assertEqual((out.wire_outcome, out.reason), ('unresolved', 'missing-commercial-grant-projection-read-query'))

    def test_missing_each_query_or_report_stops_its_payload_parser(self):
        f = bundle()
        for role, content, cut, prefix in ((ROLES[0], 'commercial_grant_content', 'commercial_grant_cut', 'commercial-grant'),
                                         (ROLES[1], 'issuer_status_content', 'issuer_status_cut', 'issuer-status')):
            for kind in ('query', 'report'):
                args = {content: b'not-json', cut: b'not-json'}
                if kind == 'query':args['projection_read_queries'] = [c.encode(v, QUERY) for r, v in f['projection_queries'].items() if r != role]
                else:args['projection_reads'] = [c.encode(v, REPORT) for r, v in f['projection_reports'].items() if r != role]
                out = read(f, **args)
                self.assertEqual(out.reason, 'missing-' + prefix + ('-projection-read-query' if kind == 'query' else '-projection-current-read'))

    def test_denied_each_role_blocks_without_parsing_its_content_or_original_cut(self):
        f = bundle()
        for role, content, cut in ((ROLES[0], 'commercial_grant_content', 'commercial_grant_cut'),
                                   (ROLES[1], 'issuer_status_content', 'issuer_status_cut')):
            with patch.object(c, 'decode', wraps=c.decode) as decode:
                out = read(f, projection_reads=access(f, role, 'denied'), **{content:b'not-json', cut:b'not-json'})
            self.assertEqual(out.wire_outcome, 'blocked')
            expected = (c.commercial.CONTENT, c.commercial.CUT) if role == ROLES[0] else (c.commercial.STATUS_CONTENT, c.commercial.STATUS_CUT)
            self.assertFalse(any(x.args[1] in expected for x in decode.call_args_list))

    def test_noncurrent_each_projection_is_local_block_not_ba_revocation(self):
        f = bundle()
        for role in ROLES:
            raw = reports(f, role, lambda v:v.update(currentness='reported_noncurrent'))
            out = read(f, projection_reads=raw)
            self.assertEqual((out.wire_outcome, out.assurance), ('blocked', 'unverified_source_candidate'))
            self.assertTrue(out.reason.endswith('projection-noncurrent'))
            self.assertEqual(out.remaining_proofs, c.UNPROVEN)

    def test_unknown_access_each_role_preserves_unknown_and_skips_its_payload(self):
        f = bundle()
        for role, field, reason in ((ROLES[0], 'commercial_grant_content', 'commercial-grant-projection-read-access-unknown'),
                                     (ROLES[1], 'issuer_status_content', 'issuer-status-projection-read-access-unknown')):
            self.assertEqual(read(f, projection_reads=access(f, role, 'unknown'), **{field:b'not-json'}).reason, reason)

    def test_unknown_unavailable_damaged_conflicting_currentness_never_parses_body(self):
        f = bundle()
        for role, field in ((ROLES[0], 'commercial_grant_content'), (ROLES[1], 'issuer_status_content')):
            for status in ('unknown', 'unavailable', 'damaged', 'conflicting'):
                raw = reports(f, role, lambda v:v.update(currentness=status, cut=None))
                self.assertTrue(read(f, projection_reads=raw, **{field:b'not-json'}).reason.endswith('current-knowledge-incomplete'))

    def test_reported_source_gap_stops_only_its_payload(self):
        f = bundle()
        for role, field in ((ROLES[0], 'commercial_grant_content'), (ROLES[1], 'issuer_status_content')):
            raw = reports(f, role, lambda v:v.update(gaps=['original source knowledge incomplete']))
            self.assertTrue(read(f, projection_reads=raw, **{field:b'not-json'}).reason.endswith('projection-read-source-gap'))

    def test_one_denied_missing_or_unknown_role_does_not_hide_other_allowed_bad_payload(self):
        f = bundle()
        for role, other_field in ((ROLES[0], 'issuer_status_content'), (ROLES[1], 'commercial_grant_content')):
            for mode in ('denied', 'unknown', 'missing'):
                raw = access(f, role, mode) if mode != 'missing' else [c.encode(v, REPORT) for r, v in f['projection_reports'].items() if r != role]
                with self.subTest(role=role, mode=mode), self.assertRaises(c.Rejection):
                    read(f, projection_reads=raw, **{other_field:b'not-json'})

    def test_two_negative_roles_parse_neither_protected_source(self):
        f = bundle(); raw = copy.deepcopy(f['projection_reports'])
        for value in raw.values():value.update(read_access='denied', currentness='unknown', cut=None)
        with patch.object(c, 'decode', wraps=c.decode) as decode:
            out = read(f, projection_reads=[c.encode(v, REPORT) for v in raw.values()],
                commercial_grant_content=b'not-json', commercial_grant_cut=b'not-json', issuer_status_content=b'not-json', issuer_status_cut=b'not-json')
        self.assertEqual(out.wire_outcome, 'blocked')
        self.assertFalse(any(x.args[1] in PROTECTED for x in decode.call_args_list))

    def test_known_current_requires_allowed_read_and_cut(self):
        f = bundle()
        for access_value, cut in (('denied', None), ('unknown', None), ('reported_allowed', None)):
            v = copy.deepcopy(f['projection_reports'][ROLES[0]]);v.update(read_access=access_value, cut=cut)
            with self.subTest(access=access_value), self.assertRaises(c.Rejection):c.encode(v, REPORT)

    def test_denied_or_unknown_access_cannot_carry_a_cut(self):
        f = bundle()
        for value in ('denied', 'unknown'):
            v = copy.deepcopy(f['projection_reports'][ROLES[0]]);v.update(read_access=value, currentness='unknown')
            with self.assertRaisesRegex(c.Rejection, 'cut-without-access'):c.encode(v, REPORT)

    def test_cut_role_ref_scope_and_owner_are_bound(self):
        f = bundle()
        for field in ('role', 'requested', 'scope_digest', 'authority', 'encoding'):
            v = copy.deepcopy(f['projection_reports'][ROLES[0]])
            if field == 'role':v['cut'][field] = ROLES[1]
            elif field == 'requested':v['cut'][field] = copy.deepcopy(v['selections'][ROLES[1]])
            elif field == 'scope_digest':v['cut'][field] = c.digest(b'wrong scope')
            else:v['cut'][field] = 'another owner or protocol'
            with self.subTest(field=field), self.assertRaises(c.Rejection):c.encode(v, REPORT)

    def test_original_declared_or_other_owner_cuts_never_replace_read_cut(self):
        f = bundle()
        for cut in (f['cc'], f['st'], f['ar']['cut'], f['r']['cut']):
            v = copy.deepcopy(f['projection_reports'][ROLES[0]]);v['cut'] = copy.deepcopy(cut)
            with self.assertRaises(c.Rejection):c.encode(v, REPORT)

    def test_role_cut_cannot_be_borrowed_by_other_projection(self):
        f = bundle();v = copy.deepcopy(f['projection_reports'][ROLES[0]])
        v['cut'] = copy.deepcopy(f['projection_reports'][ROLES[1]]['cut'])
        with self.assertRaisesRegex(c.Rejection, 'cut-binding'):c.encode(v, REPORT)

    def test_opaque_tokens_can_differ_and_are_never_a_clock_or_permission(self):
        f = bundle();raw = reports(f, ROLES[0], lambda v:v['cut'].update(token='another-unverified-position'))
        self.assertEqual(read(f, projection_reads=raw).reason, c.commercial.STATUS_FINAL)

    def test_order_of_collections_has_no_authority_or_topology_meaning(self):
        f = bundle('grandchild')
        self.assertEqual(read(f, projection_read_queries=list(reversed(f['projection_query_raws'])),
            projection_reads=list(reversed(f['projection_read_raws']))).reason, c.commercial.STATUS_FINAL)

    def test_gap_strings_must_be_canonical_sorted_unique(self):
        f = bundle()
        for gaps in (['same', 'same'], ['z', 'a']):
            v = copy.deepcopy(f['projection_reports'][ROLES[0]]);v['gaps'] = gaps
            with self.assertRaisesRegex(c.Rejection, 'gap-order'):c.encode(v, REPORT)

    def test_original_oad_read_negative_prevents_all_projection_content(self):
        f = bundle();ar = copy.deepcopy(f['ar']);ar.update(read_access='denied', currentness='unknown', cut=None)
        with patch.object(c, 'decode', wraps=c.decode) as decode:
            out = read(f, spawn_authorization_read=c.encode(ar, 'SpawnAuthorizationReadCandidate'),
                commercial_grant_content=b'not-json', issuer_status_content=b'not-json')
        self.assertEqual(out.reason, 'reported-spawn-authorization-read-denied')
        self.assertFalse(any(x.args[1] in PROTECTED for x in decode.call_args_list))

    def test_known_bad_new_scope_is_not_hidden_by_original_oad_read_missing(self):
        f = bundle();raw = requests(f, ROLES[0], lambda v:v.update(grant_request_digest=c.digest(b'wrong known query')))
        with self.assertRaisesRegex(c.Rejection, 'grant-request-binding'):
            read(f, spawn_authorization_read=None, projection_read_queries=raw)

    def test_original_native_gap_prevents_all_projection_payloads(self):
        f = bundle();f = select_oad(f, lambda v:v['request']['sources'].update(policy_inputs=copy.deepcopy(GAP)))
        with patch.object(c, 'decode', wraps=c.decode) as decode:
            out = read(f, commercial_grant_content=b'not-json', issuer_status_content=b'not-json')
        self.assertEqual(out.reason, 'spawn-authorization-native-required-input-gap')
        self.assertFalse(any(x.args[1] in PROTECTED for x in decode.call_args_list))

    def test_new_read_wrappers_cannot_be_original_upstream(self):
        f = bundle()
        for kind in (QUERY, REPORT):
            v = copy.deepcopy(f['sc']);ref = copy.deepcopy(f['sc']['applicability_inputs']['expiry'])
            ref['type'] = ref['identity']['space'] = kind;v['applicability_inputs']['expiry'] = ref
            with self.assertRaisesRegex(c.Rejection, 'dependency-role'):c.encode(v, c.commercial.STATUS_CONTENT)

    def test_every_query_and_report_and_original_source_decodes_once(self):
        f = bundle('grandchild')
        with patch.object(c, 'decode', wraps=c.decode) as decode:self.assertEqual(read(f).reason, c.commercial.STATUS_FINAL)
        for kind in (QUERY, REPORT):self.assertEqual(sum(x.args[1] == kind for x in decode.call_args_list), 2, kind)
        for kind in c.commercial.KINDS:self.assertEqual(sum(x.args[1] == kind for x in decode.call_args_list), 1, kind)

    def test_current_read_knowledge_is_never_cached(self):
        f = bundle();self.assertEqual(read(f).reason, c.commercial.STATUS_FINAL)
        self.assertEqual(read(f, projection_reads=access(f, ROLES[1], 'denied')).wire_outcome, 'blocked')
        with self.assertRaises(c.Rejection):read(f, issuer_status_content=b'not-json')

    def test_wire_canonical_unicode_and_original_64k_limit_remain(self):
        f = bundle()
        for field, raws in (('projection_read_queries', f['projection_query_raws']), ('projection_reads', f['projection_read_raws'])):
            with self.assertRaises(c.Rejection):read(f, **{field:[b' ' + raws[0]]})
            with self.assertRaises(c.Rejection):read(f, **{field:[b' ' * 65537]})
        v = copy.deepcopy(f['projection_queries'][ROLES[0]]);v['context']['purpose'] = 'e\u0301'
        with self.assertRaises(c.Rejection):c.encode(v, QUERY)

    def test_owned_schema_split_has_fixed_offline_refs_and_fits_original_budget(self):
        root = (c.ROOT / 'protocol.schema.json').read_bytes()
        separate = (c.ROOT / 'commercial_projection_read.schema.json').read_bytes()
        self.assertLess(len(root), 65537);self.assertLess(len(separate), 65537)
        schema = c.common.parse_json(separate)
        self.assertNotIn('$ref', schema)
        f = bundle();self.assertEqual(c.decode(f['projection_query_raws'][0], QUERY)['role'], ROLES[0])
