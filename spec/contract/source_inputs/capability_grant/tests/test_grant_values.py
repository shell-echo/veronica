"""Independent synthetic expectations; no source authority, real time or used quota."""
import copy
import unittest
from unittest.mock import patch
import grant_read as c
from fixtures import bound, content_bundle, grant, recut, reply, source, target, unknown

WINDOW = {'not_before': '2026-01-01T00:00:00Z', 'not_after': '2027-01-01T00:00:00Z'}
LIMIT = {'maximum_uses': 10}
CODECS = {'time': 'veronica-time-window-jcs-v1', 'use': 'veronica-use-limit-jcs-v1'}


def bundle(kind='child', *, alter=None, size=None):
    q, _, originals, _ = content_bundle(kind)
    if size is not None:
        while len(originals) < size:
            b = copy.deepcopy(originals[-1])
            i = str(len(originals))
            b['target'] = target('AgentRun', 'extra-' + i)
            b['identity']['local_identity'] = 'grant-extra-' + i
            originals.append(b)
    bindings, bodies, raws = [], [], []
    for i, original in enumerate(originals):
        b = copy.deepcopy(original)
        b['ancestors'] = copy.deepcopy(bindings)
        if b['relationship'] == 'child_run':
            b['direct_parent'] = copy.deepcopy(bindings[-1]['target'])
        b['bounds']['time'] = bound('a-time', WINDOW)
        b['bounds']['use'] = bound('a-use', LIMIT)
        if alter is not None:
            alter(b, i)
        recut(b)
        raw = c.encode(b, 'GrantContent')
        bindings.append(dict(target=copy.deepcopy(b['target']), grant=c.content_ref(raw)))
        bodies.append(b)
        raws.append(raw)
    q['requested'], q['expected_ancestors'] = bindings[-1], bindings[:-1]
    return q, reply(q), bodies, raws


def expectation(q, dimension='time', index=-1):
    # Values/source/codec come from independent fixture constants, never the body.
    bindings = q['expected_ancestors'] + [q['requested']]
    return dict(encoding='veronica-grant-value-expectation-jcs-v1',
                request_digest=c.digest(c.encode(q, 'GrantReadQuery')),
                grant=copy.deepcopy(bindings[index]['grant']), dimension=dimension,
                source=source('fixture-original-bound', 'a-' + dimension),
                source_encoding='fixture-unselected-bound-jcs', value_codec=CODECS[dimension],
                value=copy.deepcopy(WINDOW if dimension == 'time' else LIMIT))


def read(q, r, raws, values=()):
    return c.assess(c.encode(q, 'GrantReadQuery'), c.encode(r, 'GrantReadCandidate'),
                    source_contents=raws,
                    value_expectations=[c.encode(v, 'GrantValueExpectation') for v in values])


def proposal_pending_reason(q):
    return ('missing-creation-proposal' if len(q['expected_ancestors']) <= 1
            else 'spawn-proposal-binding-unproven')


class GrantValueTests(unittest.TestCase):
    def test_selected_values_for_wo_root_child_and_deep_still_unverified(self):
        for kind in ('workorder', 'root', 'child', 'grandchild'):
            q, r, _, raws = bundle(kind)
            out = read(q, r, raws, [expectation(q, 'time'), expectation(q, 'use')])
            self.assertEqual((out.wire_outcome, out.reason, out.assurance),
                             ('unresolved', proposal_pending_reason(q), 'unverified_source_candidate'))
            self.assertEqual(out.remaining_proofs, c.UNPROVEN)
            self.assertFalse(hasattr(out, 'authorized'))

    def test_value_and_expectation_round_trip(self):
        q, _, _, _ = bundle()
        for kind, v in [('TimeWindow', WINDOW), ('UseLimit', LIMIT),
                        ('GrantValueExpectation', expectation(q))]:
            self.assertEqual(c.decode(c.encode(v, kind), kind), v)

    def test_missing_expectations_remain_missing_even_for_typed_content(self):
        q, r, _, raws = bundle()
        self.assertEqual(read(q, r, raws).reason, 'missing-value-expectation')

    def test_gap_is_unresolved_and_does_not_infer_value_from_expectation(self):
        q, r, _, raws = bundle(alter=lambda b, i: b['bounds'].update(time={'gap': 'original unknown'}))
        self.assertEqual(read(q, r, raws, [expectation(q)]).reason, 'bound-value-gap')

    def test_gap_does_not_hide_other_selected_mismatch(self):
        q, r, _, raws = bundle(alter=lambda b, i: b['bounds'].update(time={'gap': 'original unknown'}))
        wrong = expectation(q, 'use'); wrong['value']['maximum_uses'] = 9
        with self.assertRaisesRegex(c.Rejection, 'value-expected-binding'):
            read(q, r, raws, [expectation(q), wrong])

    def test_each_expectation_field_is_required_and_closed(self):
        q, _, _, _ = bundle(); e = expectation(q)
        for name in [*e, 'extra']:
            value = copy.deepcopy(e)
            if name == 'extra': value[name] = 'not permitted'
            else: del value[name]
            with self.subTest(field=name), self.assertRaises(c.Rejection):
                c.encode(value, 'GrantValueExpectation')

    def test_wrong_context_cannot_reuse_old_expectation(self):
        q, _, _, raws = bundle(); e = expectation(q)
        for name in ('purpose', 'request_id', 'consumer_request_digest'):
            changed = copy.deepcopy(q)
            changed['context'][name] = c.digest(b'new') if name.endswith('digest') else 'changed'
            with self.subTest(field=name), self.assertRaisesRegex(c.Rejection, 'value-request-binding'):
                read(changed, reply(changed), raws, [e])

    def test_exact_expected_grant_identity_revision_and_digest(self):
        q, r, _, raws = bundle()
        for name in ('identity', 'revision', 'digest', 'kind'):
            e = expectation(q)
            if name == 'identity': e['grant']['identity']['local_identity'] = 'other'
            elif name == 'revision': e['grant']['identity']['revision'] = '2'
            elif name == 'digest': e['grant']['digest'] = c.digest(b'other')
            else: e['grant'] = grant('WorkOrderCapabilityGrant', 'wrong-kind')
            with self.subTest(field=name), self.assertRaisesRegex(c.Rejection, 'value-grant-binding'):
                read(q, r, raws, [e])

    def test_source_type_owner_namespace_identity_revision_digest_all_bound(self):
        q, r, _, raws = bundle()
        for name in ('type', 'authority', 'namespace_owner', 'local_identity', 'revision', 'digest'):
            e = expectation(q); s = e['source']
            if name == 'type': s['type'] = s['identity']['space'] = 'other-kind'
            elif name in ('authority', 'digest'): s[name] = c.digest(b'other') if name == 'digest' else 'other-owner'
            else: s['identity'][name] = 'other'
            with self.subTest(field=name), self.assertRaisesRegex(c.Rejection, 'value-source-binding'):
                read(q, r, raws, [e])

    def test_source_encoding_and_value_are_independent_exact_expectations(self):
        q, r, _, raws = bundle()
        for name in ('source_encoding', 'value'):
            e = expectation(q)
            if name == 'source_encoding': e[name] = 'other-encoding'
            else: e[name]['not_after'] = '2026-12-01T00:00:00Z'
            with self.subTest(field=name), self.assertRaisesRegex(c.Rejection, 'value-(encoding|expected)-binding'):
                read(q, r, raws, [e])

    def test_dimension_codec_and_typed_value_must_agree(self):
        q, _, _, _ = bundle()
        for fault in ('dimension', 'codec', 'value'):
            e = expectation(q)
            if fault == 'dimension': e['dimension'] = 'use'
            elif fault == 'codec': e['value_codec'] = CODECS['use']
            else: e['value'] = LIMIT
            with self.subTest(fault=fault), self.assertRaises(c.Rejection):
                c.encode(e, 'GrantValueExpectation')

    def test_unknown_or_path_codec_is_not_dispatched(self):
        q, _, _, _ = bundle()
        for codec in ('unselected', 'https://example.invalid/schema', '../grant_content.py'):
            e = expectation(q); e['value_codec'] = codec
            with self.subTest(codec=codec), self.assertRaises(c.Rejection):
                c.encode(e, 'GrantValueExpectation')

    def test_content_source_tag_never_selects_the_codec(self):
        tag = 'veronica-use-limit-jcs-v1'
        q, r, _, raws = bundle(alter=lambda b, i: b['bounds']['time'].update(source_encoding=tag))
        e = expectation(q); e['source_encoding'] = tag
        self.assertEqual(read(q, r, raws, [e]).reason, proposal_pending_reason(q))

    def test_selected_opaque_or_wrong_typed_content_rejects(self):
        for v in ({'declared': 'time'}, LIMIT, {'not_before': 'bad', 'not_after': WINDOW['not_after']}):
            q, r, _, raws = bundle(alter=lambda b, i: b['bounds'].update(time=bound('a-time', v)))
            with self.subTest(value=v), self.assertRaises(c.Rejection):
                read(q, r, raws, [expectation(q)])

    def test_ancestor_and_requested_values_independently_selected_in_any_order(self):
        q, r, _, raws = bundle('grandchild')
        selected = [expectation(q, dim, i) for i in range(4) for dim in ('time', 'use')]
        self.assertEqual(read(q, r, raws[::-1], selected[::-1]).reason, proposal_pending_reason(q))
        selected[0]['value']['not_after'] = '2026-12-01T00:00:00Z'
        with self.assertRaisesRegex(c.Rejection, 'value-expected-binding'):
            read(q, r, raws, selected)

    def test_duplicate_same_grant_dimension_rejects(self):
        q, r, _, raws = bundle(); e = expectation(q)
        with self.assertRaisesRegex(c.Rejection, 'duplicate-value-expectation'):
            read(q, r, raws, [e, e])

    def test_value_codec_does_not_waive_missing_content(self):
        q, r, _, _ = bundle()
        self.assertEqual(read(q, r, [], [expectation(q)]).reason, 'missing-grant-content')

    def test_partial_selection_leaves_other_dimension_semantics_unproved(self):
        q, r, _, raws = bundle(alter=lambda b, i: b['bounds'].update(use=bound('a-use', {'unselected': True})))
        out = read(q, r, raws, [expectation(q)])
        self.assertEqual(out.reason, proposal_pending_reason(q))
        self.assertIn('verify current Grant/ancestor restrictions, contraction, time/use bounds and source applicability', out.remaining_proofs)
        with self.assertRaises(c.Rejection):
            read(q, r, raws, [expectation(q, 'use')])

    def test_denied_noncurrent_unknown_restrictions_and_gaps_precede_values(self):
        q, r, _, raws = bundle()
        denied = unknown(q, access='denied')
        old = copy.deepcopy(r); old['observations'][-1]['status'] = 'reported_noncurrent'
        old['observations'][-1]['head']['identity']['revision'] = '2'
        restricted = copy.deepcopy(r); restricted['restrictions'] = [{'source':q['requested']['grant'], 'detail':'restricted'}]
        gap = copy.deepcopy(r); gap['gaps'] = ['missing proof']
        for response in (denied, old, unknown(q), restricted, gap):
            with self.subTest(response=response['read_access']), patch.object(c.values, 'bind', side_effect=AssertionError('must not parse')):
                out = c.assess(c.encode(q, 'GrantReadQuery'), c.encode(response, 'GrantReadCandidate'), source_contents=raws, value_expectations=[b'malformed'])
                self.assertIn(out.wire_outcome, ('blocked', 'unresolved'))

    def test_calendar_valid_leap_day_and_year_bounds(self):
        for start, end in [('2024-02-29T00:00:00Z','2024-03-01T00:00:00Z'),
                           ('0001-01-01T00:00:00Z','9999-12-31T23:59:59Z')]:
            v = dict(not_before=start, not_after=end)
            self.assertEqual(c.decode(c.encode(v, 'TimeWindow'), 'TimeWindow'), v)

    def test_invalid_calendar_dates_and_times(self):
        for start in ('0000-01-01T00:00:00Z','2026-02-29T00:00:00Z','2024-02-30T00:00:00Z',
                      '2026-13-01T00:00:00Z','2026-01-01T24:00:00Z','2026-01-01T00:60:00Z','2026-01-01T00:00:60Z'):
            with self.subTest(start=start), self.assertRaisesRegex(c.Rejection, 'time-window-calendar'):
                c.encode(dict(not_before=start, not_after=WINDOW['not_after']), 'TimeWindow')

    def test_time_endpoints_strictly_ordered(self):
        for start in (WINDOW['not_after'], '2028-01-01T00:00:00Z'):
            with self.subTest(start=start), self.assertRaisesRegex(c.Rejection, 'time-window-order'):
                c.encode(dict(not_before=start, not_after=WINDOW['not_after']), 'TimeWindow')

    def test_only_fixed_utc_whole_second_not_other_time_formats(self):
        for start in ('2026-01-01T00:00:00+00:00','2026-01-01T00:00:00.0Z','2026-01-01t00:00:00Z',
                      '2026-01-01T00:00:00z','2026-01-01T00:00:00Z\n','２０２６-01-01T00:00:00Z'):
            with self.subTest(start=start), self.assertRaises(c.Rejection):
                c.encode(dict(not_before=start, not_after=WINDOW['not_after']), 'TimeWindow')

    def test_zero_and_safe_maximum_use_are_valid_candidates(self):
        for count in (0, 9007199254740991):
            self.assertEqual(c.decode(c.encode({'maximum_uses':count}, 'UseLimit'), 'UseLimit'), {'maximum_uses':count})

    def test_use_bool_float_negative_overflow_string_null_are_not_counts(self):
        for count in (True, 1.0, 1.5, -1, 9007199254740992, '10', None):
            with self.subTest(count=count), self.assertRaises(c.Rejection):
                c.encode({'maximum_uses':count}, 'UseLimit')

    def test_typed_shapes_are_closed_and_required(self):
        for kind, original in [('TimeWindow', WINDOW), ('UseLimit', LIMIT)]:
            for name in [*original, 'extra']:
                value = copy.deepcopy(original)
                if name == 'extra': value[name] = True
                else: del value[name]
                with self.subTest(kind=kind, name=name), self.assertRaises(c.Rejection):
                    c.encode(value, kind)

    def test_wire_canonical_duplicate_unicode_and_size_reject(self):
        q, _, _, _ = bundle(); e = expectation(q)
        raw = c.encode(e, 'GrantValueExpectation')
        for bad in (raw+b'\n', b'\xef\xbb\xbf'+raw, raw.replace(b'{', b'{"extra":1,', 1), b' ' * 65537):
            with self.subTest(size=len(bad)), self.assertRaises(c.Rejection):
                c.decode(bad, 'GrantValueExpectation')
        with self.assertRaises(c.Rejection):
            c.decode(b'{"maximum_uses":1,"maximum_uses":2}', 'UseLimit')
        e['source_encoding'] = 'e\u0301'
        with self.assertRaises(c.Rejection): c.encode(e, 'GrantValueExpectation')

    def test_expectation_set_type_count_byte_budget_and_member_type(self):
        q, r, _, raws = bundle(); qr = c.encode(q, 'GrantReadQuery'); rr = c.encode(r, 'GrantReadCandidate')
        for values in (None, {}, (b'x',)*35, ('text',), (b'x'*8000,)*33):
            with self.subTest(type=type(values)), self.assertRaises(c.Rejection):
                c.assess(qr, rr, source_contents=raws, value_expectations=values)

    def test_maximum_seventeen_contents_and_thirtyfour_selected_values(self):
        q, r, _, raws = bundle('grandchild', size=17)
        values = [expectation(q, dim, i) for i in range(17) for dim in ('time','use')]
        self.assertEqual(read(q, r, raws, values).reason, proposal_pending_reason(q))

    def test_zero_use_and_historical_time_do_not_claim_current_usability(self):
        past = {'not_before':'2000-01-01T00:00:00Z','not_after':'2001-01-01T00:00:00Z'}
        q, r, _, raws = bundle(alter=lambda b, i: b['bounds'].update(time=bound('a-time', past), use=bound('a-use', {'maximum_uses':0})))
        time = expectation(q); time['value'] = past
        use = expectation(q, 'use'); use['value'] = {'maximum_uses':0}
        out = read(q, r, raws, [time,use])
        self.assertEqual((out.wire_outcome,out.reason), ('unresolved',proposal_pending_reason(q)))
        self.assertEqual(out.remaining_proofs,c.UNPROVEN)
