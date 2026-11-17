"""r36 normative expectations independent of the production extraction/selection.

Synthetic complete packages only; S1-S20 require additional source/domain work.
"""
from copy import deepcopy
from dataclasses import FrozenInstanceError, replace
import json
import unittest
from unittest.mock import patch

import native as a
import test_branch as f
import test_scenario as fixtures

s, w = a.relations()


def wire(root, branches):
    raw, rows = fixtures.wire(root)
    return raw, tuple(branches), rows


def independent_ref(raw):
    # Fixture-side known identity and independent SHA, not the production Ref API.
    return s.Ref('WitnessScenarioRevision', f.SCENARIO,
                 s.Identity('fixture.design', f.SCENARIO, 'planned-scenario'), 'one', f.sha(raw))


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root, cls.branches = fixtures.manifest_and_frames()
        cls.expected_raw, cls.expected_branches, cls.expected_rows = wire(cls.root, cls.branches)
        cls.ref = independent_ref(cls.expected_raw)
        cls.key = s.AuthorityKey(f.SCENARIO, cls.ref.identity)
        # Independently selected UTC seconds: 2026-11-07 00:00:00Z and next day.
        cls.lower, cls.upper = 1794009600, 1794096000
        cls.profile = dict(name='finite-kernel-r36-v1', window_requirement='required',
                           time_domain='proleptic-gregorian-utc-seconds-v1')

    def arguments(self, root=None, branches=None):
        raw, frames, rows = wire(self.root if root is None else root, self.branches if branches is None else branches)
        return dict(raw=raw, branch_contents=frames, row_contents=rows,
                    expected_raw=self.expected_raw, expected_branches=self.expected_branches,
                    expected_rows=self.expected_rows, expected_ref=self.ref,
                    expected_key=self.key, actual_key=self.key, known_claims=())

    def reselection(self, root):
        args = self.arguments(root)
        args.update(expected_raw=args['raw'], expected_rows=args['row_contents'],
                    expected_ref=independent_ref(args['raw']))
        return args

    def use_arguments(self, args=None, *, phase='execution', tick=1794052800):
        args = self.arguments() if args is None else args
        scope = w.Scope(args['expected_ref'], self.profile['name'], f.sha(f.canonical(json.loads(args['expected_raw'])['profile'])),
                        'proleptic-gregorian-utc-seconds-v1')
        use = w.Use(scope, 'consumer-one', 'occurrence-one', phase, 'time-sample-one')
        return dict(args, expected_use=use, actual_use=use,
                    time_claim=None if tick is None else w.TimeClaim(use, tick))

    def test_full_native_pair_reaches_existing_exact_relation(self):
        args = self.arguments()
        with patch.object(s, 'compare', wraps=s.compare) as call:
            result = a.compare(**args)
        self.assertEqual(call.call_count, 1)
        self.assertEqual(result.ref, self.ref)
        self.assertTrue(result.content_matches)
        self.assertFalse(result.selected_claim_present)
        self.assertEqual(a.n._fixed_adrs().__len__(), 60)
        self.assertIn(('ADR-BP05-001-R2','sha256:b2e2375cc21ff2d0b0bcdf035e58b5ae62571635db440f7568b5c0eeb0a630a1'),a.n._fixed_adrs())

    def test_expected_members_are_required_and_validated_independently(self):
        for field in ('expected_branches', 'expected_rows'):
            for mutation in ('missing','extra','reorder','noncanonical','list'):
                args=self.arguments();frames=args[field]
                args[field]={'missing':frames[:-1], 'extra':frames+(frames[0],),
                             'reorder':(frames[1],frames[0])+frames[2:],
                             'noncanonical':(frames[0]+b' ',)+frames[1:], 'list':list(frames)}[mutation]
                with self.subTest(field=field, mutation=mutation),self.assertRaises(a.n.b.Rejection):a.compare(**args)

    def test_actual_native_members_cannot_be_replaced_by_opaque_matching_bytes(self):
        for field in ('branch_contents','row_contents'):
            args=self.arguments();args[field]=()
            with self.subTest(field=field),self.assertRaises(a.n.b.Rejection):a.compare(**args)
        args=self.arguments();args['raw']=b'opaque';args['expected_raw']=b'opaque'
        with self.assertRaises(a.n.b.Rejection):a.compare(**args)

    def test_different_valid_complete_actual_content_rejects_independent_whole_selection(self):
        root=deepcopy(self.root);root['sampling']['seeds'][0]=19
        with self.assertRaises(s.Rejection):a.compare(**self.arguments(root))
        args=self.arguments();args['expected_ref']=replace(self.ref,revision='two')
        with self.assertRaises(s.Rejection):a.compare(**args)

    def test_independent_key_and_permanent_conflict_reach_ct317(self):
        args=self.arguments();args['actual_key']=replace(self.key,identity=replace(self.key.identity,local_identity='other'))
        with self.assertRaises(s.Rejection):a.compare(**args)
        for claims in [(s.Claim(self.key,replace(self.ref,digest=f.sha(b'conflict'))),),
                       (s.Claim(self.key,self.ref),s.Claim(self.key,self.ref))]:
            args=self.arguments();args['known_claims']=claims
            with self.assertRaises(s.Rejection):a.compare(**args)
        args=self.arguments();args['known_claims']=(s.Claim(self.key,self.ref),)
        self.assertTrue(a.compare(**args).selected_claim_present)

    def test_exact_other_version_does_not_supersede_selected_version(self):
        args=self.arguments();args['known_claims']=(s.Claim(self.key,replace(self.ref,revision='999',digest=f.sha(b'another'))),)
        self.assertFalse(a.compare(**args).selected_claim_present)
        for token in ('999','latest','family'):
            args=self.arguments();args['expected_ref']=replace(self.ref,revision=token)
            with self.subTest(token=token),self.assertRaises(s.Rejection):a.compare(**args)

    def test_r34_package_and_each_of_five_old_r1_adrs_reject(self):
        root=deepcopy(self.root);root['blueprint']['revision']='veronica-blueprint-kernel-v1-revision-0034'
        with self.assertRaises(a.n.b.Rejection):a.compare(**self.arguments(root))
        for identity in ('ADR-BP01-004-R2','ADR-BP02-004-R2','ADR-BP03-002-R2','ADR-BP02R3-001-R2','ADR-BP05-001-R2'):
            root=deepcopy(self.root);entry=next(row for row in root['adrs'] if row['identity']==identity);entry['identity']=identity[:-1]+'1'
            with self.subTest(identity=identity),self.assertRaises(a.n.b.Rejection):a.compare(**self.arguments(root))

    def test_native_profile_and_utc_window_are_extracted_with_independent_expected_coordinates(self):
        args=self.arguments();design=a.design(args['raw'],branch_contents=args['branch_contents'],row_contents=args['row_contents'])
        self.assertEqual(design,w.Design(w.Scope(self.ref,'finite-kernel-r36-v1',f.sha(f.canonical(self.profile)),
                         'proleptic-gregorian-utc-seconds-v1'),True,w.Window(design.scope,self.lower,self.upper)))
        with self.assertRaises(FrozenInstanceError):design.window_required=False

    def test_utc_conversion_year_leap_epoch_and_no_timezone_or_float_coercion(self):
        for timestamp, expected in [('1970-01-01T00:00:00Z',0),('1969-12-31T23:59:59Z',-1),
                                    ('2000-03-01T00:00:00Z',951868800),('0001-01-01T00:00:00Z',-62135596800)]:
            with self.subTest(timestamp=timestamp):self.assertEqual(a._tick(timestamp),expected)
        for bad in ('2026-02-29T00:00:00Z','2026-11-07T00:00:00+00:00','2026-11-07T00:00:00.0Z',
                    '2026-11-07T00:00:60Z','2026-11-07T24:00:00Z'):
            with self.subTest(bad=bad),self.assertRaises(a.n.b.Rejection):a._tick(bad)

    def test_all_four_new_uses_inside_outside_endpoint_and_missing_time(self):
        cases=[(self.lower-1,'before-declared-window',True),(self.lower,'endpoint-unresolved',True),
               (self.lower+1,'inside-declared-window',False),(self.upper,'endpoint-unresolved',True),
               (self.upper+1,'after-declared-window',True),(None,'missing-time',True)]
        for phase in ('assessment','execution','repetition','proof-consumption'):
            for tick,relation,block in cases:
                with self.subTest(phase=phase,tick=tick):
                    result=a.assess(**self.use_arguments(phase=phase,tick=tick))
                    self.assertEqual((result.window_relation,result.new_use_window_block),(relation,block))
                    self.assertTrue(result.unresolved);self.assertFalse(result.use_authorized)

    def test_required_missing_window_is_content_not_permission(self):
        root=deepcopy(self.root);root['validity']=None
        args=self.reselection(root)
        self.assertTrue(a.compare(**args).content_matches)
        result=a.assess(**self.use_arguments(args))
        self.assertEqual(result.window_relation,'missing-required-window');self.assertTrue(result.new_use_window_block)

    def test_optional_without_window_needs_no_extra_time_prerequisite(self):
        root=deepcopy(self.root);root['profile']['window_requirement']='optional';root['validity']=None
        result=a.assess(**self.use_arguments(self.reselection(root),tick=None))
        self.assertEqual(result.window_relation,'no-declared-window');self.assertFalse(result.new_use_window_block)
        self.assertFalse(result.use_authorized)

    def test_optional_declared_window_still_constrains_new_use(self):
        root=deepcopy(self.root);root['profile']['window_requirement']='optional'
        result=a.assess(**self.use_arguments(self.reselection(root),tick=self.upper+1))
        self.assertEqual(result.window_relation,'after-declared-window');self.assertTrue(result.new_use_window_block)

    def test_profile_fields_unknown_schema_and_window_order_reject(self):
        for change in ('missing-profile','unknown-profile','wrong-domain','boolean-requirement','equal-window','inverted-window'):
            root=deepcopy(self.root)
            if change=='missing-profile':root.pop('profile')
            elif change=='unknown-profile':root['profile']['name']='unselected'
            elif change=='wrong-domain':root['profile']['time_domain']='host-wallclock'
            elif change=='boolean-requirement':root['profile']['window_requirement']=True
            elif change=='equal-window':root['validity']['not_after']=root['validity']['not_before']
            else:root['validity']['not_after']='2026-11-06T00:00:00Z'
            with self.subTest(change=change),self.assertRaises(a.n.b.Rejection):a.compare(**self.arguments(root))

    def test_known_use_or_time_conflict_not_hidden_by_missing_window_or_time(self):
        root=deepcopy(self.root);root['validity']=None
        for field in ('scope','consumer','occurrence','phase','time_sample'):
            args=self.use_arguments(self.reselection(root),tick=None);use=args['actual_use']
            value=replace(use.scope,time_domain='another-domain') if field=='scope' else 'another'
            if field=='phase':value='cleanup'
            args['actual_use']=replace(use,**{field:value})
            with self.subTest(field=field),self.assertRaises(s.Rejection):a.assess(**args)
        args=self.use_arguments();args['time_claim']=replace(args['time_claim'],use=replace(args['actual_use'],occurrence='two'))
        with self.assertRaises(s.Rejection):a.assess(**args)

    def test_historical_and_inflight_phases_preserve_controls_without_rewriting(self):
        for phase in ('historical-comparison','in-flight-observation','stop','cleanup','recovery'):
            result=a.assess(**self.use_arguments(phase=phase,tick=self.upper+1))
            self.assertIsNone(result.new_use_window_block);self.assertTrue(result.original_domain_controls_required)
            for field in ('kernel_obligations_waived','automatic_cancellation','automatic_restoration',
                          'historical_outcomes_rewritten','other_owner_limits_overridden'):
                self.assertFalse(getattr(result,field))

    def test_replay_and_all_seven_flags_stay_unproven(self):
        args=self.use_arguments();first=a.assess(**args);second=a.assess(**args)
        self.assertEqual(first,second)
        for result in (first,first.selection,a.compare(**self.arguments())):
            self.assertTrue(result.unresolved)
            for field in ('source_authenticated','source_current','read_authorized','use_authorized',
                          'witness_execution','witness_passed','gate_passed'):
                self.assertFalse(getattr(result,field))
        with self.assertRaises(FrozenInstanceError):first.use_authorized=True

    def test_native_window_changed_in_place_is_independent_content_conflict(self):
        root=deepcopy(self.root);root['validity']['not_after']='2026-11-09T00:00:00Z'
        with self.assertRaises(s.Rejection):a.assess(**self.use_arguments(self.arguments(root)))


if __name__=='__main__':unittest.main()
