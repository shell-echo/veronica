"""CT69 refusal, currentness and owner-journal boundaries on real inputs."""
import copy
import unittest

import validate_formal_set as v
from fixtures import Harness, clone_ready, shared_ready, ct45


class FormalSetBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lifecycle = shared_ready()
        cls.member = v.member_projection(cls.lifecycle.mod, cls.lifecycle.provider)

    def assert_no_event(self, h, envelope, *, member='auto'):
        before = h.model.history()
        with self.assertRaises(v.ERRORS):
            h.observe(envelope, member=member)
        self.assertEqual(h.model.history(), before)

    def test_member_and_dependency_closure_rejects_extra_or_missing_facts(self):
        for label, changes in (
            ('nonempty-dependency', dict(dependencies=[ct45.ext('dependency', 'unowned')])),
            ('missing-instance', dict(required=[])),
            ('extra-member', dict(extra=True)),
        ):
            with self.subTest(label=label):
                h = Harness(self.lifecycle)
                member = copy.deepcopy(self.member)
                options = {}
                if 'dependencies' in changes:
                    member['dependencies'] = changes['dependencies']
                if 'required' in changes:
                    options['required'] = changes['required']
                if changes.get('extra'):
                    extra = ct45.Builder.__new__(ct45.Builder).member(
                        'not-produced', admission=member['admission'],
                        package=member['package'],
                        environment=member['activation']['environment'],
                        scope=h.config['scope'])
                    proposal = h.proposal(member=member)
                    body = copy.deepcopy(proposal['payload'])
                    body['members'] = sorted(
                        [member, extra],
                        key=lambda x: v.f.common.canonical_json(x['instance']))
                    body['required_instances'] = v.m.ordered(
                        [member['instance'], extra['instance']])
                    proposal = v.c.record('formal-activation-set-proposal',
                                          h.config['owner_id'], body)
                else:
                    proposal = h.proposal(member=member, **options)
                self.assert_no_event(h, h.envelope(proposal=proposal), member=None)

    def test_actual_member_identity_and_predecessors_are_not_rebindable(self):
        cases = (
            ('admission', ('admission',), ct45.ext('formal-admission', 'other')),
            ('package', ('package',), ct45.ext('module-package', 'other')),
            ('installation', ('installation', 'ref'), ct45.ext('module-decision', 'other')),
            ('configuration-predecessor', ('activation', 'configuration_decision'),
             ct45.ext('provider-configuration-decision', 'other')),
            ('binding', ('activation', 'binding'), ct45.ext('provider-binding', 'other')),
            ('instance', ('instance',), ct45.ext('provider-instance', 'other')),
            ('scope', ('activation', 'scope'), ct45.ext('scope', 'other')),
        )
        for label, path, replacement in cases:
            with self.subTest(label=label):
                h = Harness(self.lifecycle)
                member = copy.deepcopy(self.member)
                cursor = member
                for key in path[:-1]:
                    cursor = cursor[key]
                cursor[path[-1]] = replacement
                proposal = h.proposal(member=member)
                self.assert_no_event(h, h.envelope(proposal=proposal),
                                     member='auto' if label == 'installation' else None)

    def test_internally_consistent_claim_cannot_replace_actual_owner_records(self):
        for field, replacement in (
            ('admission', ct45.ext('formal-admission', 'synthetic')),
            ('package', ct45.ext('module-package', 'synthetic')),
        ):
            with self.subTest(field=field):
                h = Harness(self.lifecycle)
                member = copy.deepcopy(self.member)
                member[field] = replacement
                for name in ('installation', 'enabling', 'configuration', 'activation'):
                    member[name][field] = replacement
                # Native CT45 sees a well-linked shape; CT69 must check the
                # actual immutable CT68 producer records and reject the claim.
                envelope = h.envelope(proposal=h.proposal(member=member))
                h.model.native()._proposal_body(envelope['request']['data']['proposal'])
                self.assert_no_event(h, envelope)

    def test_formal_and_lifecycle_environment_cannot_be_substituted(self):
        h = Harness(self.lifecycle)
        wrong = h.proposal(member=copy.deepcopy(self.member),
                           environment=ct45.ext('environment-revision', 'assessment'))
        self.assert_no_event(h, h.envelope(proposal=wrong), member=None)
        h = Harness(self.lifecycle)
        member = copy.deepcopy(self.member)
        member['activation']['environment'] = ct45.ext('environment-revision', 'other')
        self.assert_no_event(h, h.envelope(proposal=h.proposal(member=member)),
                             member=None)
        h = Harness(self.lifecycle)
        member = copy.deepcopy(self.member)
        replacement = v.environment(ct45.ext('formal-environment', 'unrelated'))
        for name in ('installation', 'enabling', 'configuration', 'activation'):
            member[name]['environment'] = replacement
        internally_linked = h.proposal(member=member, environment=replacement)
        h.model.native()._proposal_body(internally_linked)
        self.assert_no_event(h, h.envelope(proposal=internally_linked))

    def test_missing_or_unbound_current_inspections_cannot_issue(self):
        for case in ('missing', 'foreign-context', 'over-bound'):
            with self.subTest(case=case):
                h = Harness(self.lifecycle)
                envelope = h.envelope(proposal=h.proposal(member=self.member))
                bundle = h.bundle(envelope)
                if case == 'missing':
                    bundle['inspections'].pop()
                elif case == 'over-bound':
                    bundle['inspections'] = [bundle['inspections'][0]] * 33
                    self.assert_no_event(h, envelope, member=bundle)
                    continue
                else:
                    original = bundle['inspections'][0]
                    source = original['payload']['source']
                    role = original['payload']['role']
                    owner = (bundle['module'] if original['payload']['owner_role'] == 'module'
                             else bundle['provider'])
                    bundle['inspections'][0] = v.inspection(
                        owner, role, source, original['payload']['outcome'],
                        h.config, envelope, envelope['request']['now'])
                    payload = copy.deepcopy(bundle['inspections'][0]['payload'])
                    payload['context'] = v.digest('foreign-command')
                    bundle['inspections'][0] = v.c.record('ct69-lifecycle-inspection',
                        v.digest([v.PROFILE, payload]), payload)
                    self.assert_no_event(h, envelope, member=bundle)
                    continue
                observed = h.observe(envelope, member=bundle)
                self.assertEqual(observed['payload']['status'], 'unknown')
                result = h.apply(envelope, observed['ref'], member=bundle)
                self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
                self.assertIsNone(h.model.status()['issued_set'])

    def test_all_nine_set_guard_refusals_deny_with_real_current_member(self):
        for role in v.f.SET_ROLES:
            with self.subTest(role=role):
                h = Harness(self.lifecycle)
                proposal = h.proposal(member=self.member)
                envelope = h.envelope(proposal=proposal,
                                      outcomes={role: 'refuse'})
                bundle = h.bundle(envelope)
                seen = h.observe(envelope, member=bundle)
                self.assertEqual(seen['payload']['status'], 'refuse')
                result = h.apply(envelope, seen['ref'], member=bundle)
                self.assertEqual(h.model.resolve(result['decision'])['outcome'],
                                 'denied')
                self.assertIsNone(h.model.status()['issued_set'])

    def test_missing_or_expired_set_guard_and_missing_lifecycle_are_unknown(self):
        # All nine roles are checked independently, with the known missing
        # lifecycle proof correctly outranking a malformed positive claim.
        for role in v.f.SET_ROLES:
            for case in ('omitted', 'expired'):
                with self.subTest(role=role, case=case):
                    h = Harness(self.lifecycle)
                    options = ({'omit': (role,)} if case == 'omitted' else
                               {'expires': {role: self.lifecycle.formal.now}})
                    envelope = h.envelope(proposal=h.proposal(member=self.member),
                                          **options)
                    seen = h.observe(envelope, member=None)
                    self.assertEqual(seen['payload']['status'], 'unknown')
                    result = h.apply(envelope, seen['ref'], member=None)
                    self.assertEqual(h.model.resolve(result['decision'])['outcome'],
                                     'unresolved')
                    self.assertIsNone(h.model.status()['issued_set'])
        for case in ('omitted', 'expired'):
            with self.subTest(current_member=case):
                h = Harness(self.lifecycle)
                role = 'environment' if case == 'omitted' else 'effects'
                options = ({'omit': (role,)} if case == 'omitted' else
                           {'expires': {role: self.lifecycle.formal.now}})
                envelope = h.envelope(proposal=h.proposal(member=self.member),
                                      **options)
                bundle = h.bundle(envelope)
                seen = h.observe(envelope, member=bundle)
                self.assertEqual(seen['payload']['status'], 'unknown')
                result = h.apply(envelope, seen['ref'], member=bundle)
                self.assertEqual(h.model.resolve(result['decision'])['outcome'],
                                 'unresolved')

    def test_new_positive_source_cannot_rebind_old_lifecycle_decision(self):
        h = Harness(self.lifecycle)
        envelope = h.envelope(proposal=h.proposal(member=self.member))
        original = h.bundle(envelope)
        changed = dict(original, inspections=copy.deepcopy(original['inspections']))
        old = changed['inspections'][0]
        payload = old['payload']
        source = copy.deepcopy(payload['source'])
        source['revision'] = str(int(source['revision']) + 1)
        source['digest'] = v.digest(['ct69-new-source', source])
        owner = original['module'] if payload['owner_role'] == 'module' else original['provider']
        changed['inspections'][0] = v.inspection(
            owner, payload['role'], source, 'permit', h.config,
            envelope, envelope['request']['now'])
        observed = h.observe(envelope, member=original)
        self.assertEqual(observed['payload']['status'], 'permit')
        with self.assertRaises(v.ERRORS) as caught:
            h.apply(envelope, observed['ref'], member=changed)
        self.assertEqual(caught.exception.code, 'new-observation-required')
        retained = h.model.snapshot()
        self.assertNotEqual(retained['latest'], observed['ref'])
        self.assertEqual(len(retained['events']), 2)
        self.assertTrue(all(x['kind'] == 'observation' for x in retained['events']))
        self.assertEqual(h.model.native().history(), [])
        result = h.apply(envelope, retained['latest'], member=changed)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertIsNone(h.model.status()['issued_set'])
        key = payload['owner_role'] + '.' + payload['role']
        self.assertEqual(h.model.snapshot()['heads'][key], source)
        # The unresolved apply advanced the native set guard chain. Use its
        # current predecessor and a fresh command-bound inspection while the
        # actual lifecycle owner still presents the old protected source.
        rollback_envelope = h.envelope('consume')
        rollback_bundle = h.bundle(rollback_envelope)
        rollback_inspection = next(row for row in rollback_bundle['inspections']
                                   if row['payload']['owner_role'] + '.' +
                                   row['payload']['role'] == key)
        self.assertEqual(rollback_inspection['payload']['source'], old['payload']['source'])
        self.assertNotEqual(rollback_inspection['payload']['source'], source)
        before = h.model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            h.observe(rollback_envelope, member=rollback_bundle)
        self.assertEqual(caught.exception.code, 'source-rollback')
        self.assertEqual(h.model.snapshot(), before)
        self.assertEqual(h.model.snapshot()['heads'][key], source)

    def test_unapplied_set_observation_preserves_source_subject(self):
        h = Harness(self.lifecycle)
        first = h.envelope(proposal=h.proposal(member=self.member))
        seen = h.observe(first, member=None)
        self.assertEqual(seen['payload']['status'], 'unknown')
        before = h.model.snapshot()
        # Keep the proposal bytes identical: a fresh command with the old
        # authorization source must be rejected for its command subject.
        reused = h.envelope(proposal=first['request']['data']['proposal'],
                            source_revisions={role: 1 for role in v.f.SET_ROLES})
        with self.assertRaises(v.ERRORS) as caught:
            h.observe(reused, member=None)
        self.assertEqual(caught.exception.code, 'source-subject-rebind')
        self.assertEqual(h.model.snapshot()['heads'], before['heads'])
        self.assertEqual(h.model.history(), before['events'])

    def test_unapplied_proposal_ref_cannot_bind_new_payload_or_bad_digest(self):
        h = Harness(self.lifecycle)
        first = h.envelope(proposal=h.proposal(member=self.member))
        seen = h.observe(first, member=None)
        self.assertEqual(seen['payload']['status'], 'unknown')
        before = h.model.snapshot()
        original = first['request']['data']['proposal']
        changed_payload = copy.deepcopy(original['payload'])
        changed_payload['application_closure'] = ct45.ext(
            'application-kernel-closure', 'different')
        rebound = v.c.record('formal-activation-set-proposal',
                             original['ref']['id'], changed_payload,
                             original['ref']['revision'])
        self.assertNotEqual(rebound['ref']['digest'], original['ref']['digest'])
        changed = h.envelope(proposal=rebound)
        self.assertTrue(all(int(row['payload']['source']['revision']) == 2
                            for row in changed['guards']))
        with self.assertRaises(v.ERRORS) as caught:
            h.observe(changed, member=None)
        self.assertEqual(caught.exception.code, 'proposal-reference-rebind')
        self.assertEqual(h.model.snapshot()['heads'], before['heads'])
        self.assertEqual(h.model.snapshot()['proposal_bindings'],
                         before['proposal_bindings'])
        self.assertEqual(h.model.history(), before['events'])
        corrupt = copy.deepcopy(original)
        corrupt['payload'] = changed_payload
        with self.assertRaises(v.ERRORS) as caught:
            h.observe(h.envelope(proposal=corrupt), member=None)
        self.assertEqual(caught.exception.code, 'proposal-record-digest')
        self.assertEqual(h.model.snapshot()['heads'], before['heads'])
        self.assertEqual(h.model.snapshot()['proposal_bindings'],
                         before['proposal_bindings'])
        self.assertEqual(h.model.history(), before['events'])

    def test_expired_actual_formal_input_does_not_make_set_current(self):
        h = Harness(self.lifecycle)
        envelope = h.envelope(proposal=h.proposal(member=self.member))
        bundle = h.bundle(envelope)
        formal = dict(bundle['formal'], inputs=copy.deepcopy(bundle['formal']['inputs']))
        role = v.f.ADMISSION_ROLES[0]
        original = h.live.source_rows[role]
        probe = v.formal_probe(h.live.mod, envelope['request']['now'])
        consumer = v.l.context('module', h.live.mod.config['native'],
                               probe, h.live.admission)
        formal['inputs'][0] = v.l.current_input(
            role, original['source'], original['outcome'],
            formal['model'], h.live.admission, consumer,
            envelope['request']['now'] - 1,
            expires_at=envelope['request']['now'])
        bundle['formal'] = formal
        seen = h.observe(envelope, member=bundle)
        self.assertEqual(seen['payload']['formal_status'], 'unknown')
        result = h.apply(envelope, seen['ref'], member=bundle)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertIsNone(h.model.status()['issued_set'])

    def test_actual_formal_owner_unknown_observation_revokes_old_admission_use(self):
        h = Harness(self.lifecycle)
        original = h.live.formal.model
        formal_owner = v.l.a.Model(original.config['native'],
                                   original.config['purpose'], original.history())
        native_builder = copy.copy(h.live.formal.formal)
        native_builder.model = formal_owner._owner
        adverse_command = native_builder.envelope(now=h.live.formal.now)
        adverse = formal_owner.observe(adverse_command, freeze=None, module=None)
        self.assertEqual(adverse['payload']['proof']['freeze_status'], 'unknown')
        self.assertEqual(adverse['payload']['proof']['module_status'], 'unknown')
        envelope = h.envelope(proposal=h.proposal(member=self.member))
        bundle = h.bundle(envelope)
        bundle['formal'] = dict(bundle['formal'], model=formal_owner)
        seen = h.observe(envelope, member=bundle)
        self.assertEqual(seen['payload']['formal_status'], 'unknown')
        result = h.apply(envelope, seen['ref'], member=bundle)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertIsNone(h.model.status()['issued_set'])

    def test_real_module_disable_invalidates_old_positive_set_member(self):
        lifecycle = clone_ready()
        h = Harness(lifecycle)
        old = h.proposal()
        native = lifecycle.mod.native()
        installed = native._installed
        admission = native.resolve(installed)['admission']
        _, _, disabled = lifecycle.event('module', 'disable', dict(
            installation=installed, admission=admission), formal=None)
        self.assertEqual(lifecycle.module_outcome(disabled), 'disabled')
        envelope = h.envelope(proposal=old)
        bundle = h.bundle(envelope)
        observation = h.observe(envelope, member=bundle)
        self.assertEqual(observation['payload']['status'], 'unknown')
        result = h.apply(envelope, observation['ref'], member=bundle)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertIsNone(h.model.status()['issued_set'])

    def test_real_provider_deactivation_or_drain_invalidates_old_chain(self):
        for action in ('deactivate', 'drain'):
            with self.subTest(action=action):
                lifecycle = clone_ready()
                h = Harness(lifecycle)
                old = h.proposal()
                native = lifecycle.provider.native()
                data = (dict(configuration=native._configuration,
                             previous_decision=native._configuration_head)
                        if action == 'deactivate' else
                        dict(activation=native._activation))
                _, _, changed = lifecycle.event('provider', action, data)
                self.assertEqual(lifecycle.provider_outcome(changed),
                                 'inactive' if action == 'deactivate' else 'draining')
                envelope = h.envelope(proposal=old)
                bundle = h.bundle(envelope)
                seen = h.observe(envelope, member=bundle)
                self.assertEqual(seen['payload']['status'], 'unknown')
                result = h.apply(envelope, seen['ref'], member=bundle)
                self.assertEqual(h.model.resolve(result['decision'])['outcome'],
                                 'unresolved')
                self.assertIsNone(h.model.status()['issued_set'])

    def test_unapplied_adverse_module_observation_blocks_old_chain(self):
        lifecycle = clone_ready()
        h = Harness(lifecycle)
        old = h.proposal()
        native = lifecycle.mod.native()
        installed = native._installed
        adverse_envelope = lifecycle._envelope('module', 'consume', dict(
            installation=installed,
            admission=native.resolve(installed)['admission']))
        adverse = lifecycle.mod.observe(adverse_envelope, formal=None)
        self.assertEqual(adverse['payload']['status'], 'unknown')
        self.assertEqual(lifecycle.mod.history()[-1]['kind'], 'observation')
        envelope = h.envelope(proposal=old)
        bundle = h.bundle(envelope)
        seen = h.observe(envelope, member=bundle)
        self.assertEqual(seen['payload']['status'], 'unknown')
        result = h.apply(envelope, seen['ref'], member=bundle)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertIsNone(h.model.status()['issued_set'])

    def test_unknown_physical_stop_keeps_reservation_but_removes_set_currentness(self):
        lifecycle = clone_ready()
        h = Harness(lifecycle)
        old = h.proposal()
        native = lifecycle.provider.native()
        activation = native.resolve(native._reservation)
        physical = v.c.record('provider-physical-result', 'ct69-stop-unknown', dict(
            issuer='BP04-ResourceLifecycle', activation=native._reservation,
            instance=activation['instance'], resource=activation['resource'],
            fencing=activation['fencing'], observed_at=0, expires_at=100,
            stopped='unknown', cleanup='complete', effects='clear'))
        stop = lifecycle._envelope('provider', 'stop', dict(
            activation=native._activation, receipt=physical))
        observed = lifecycle.provider.observe(stop)
        stopped = lifecycle.provider.apply(stop, observed['ref'])
        self.assertEqual(lifecycle.provider_outcome(stopped), 'unresolved')
        self.assertTrue(lifecycle.provider.status()['resource_reserved'])
        envelope = h.envelope(proposal=old)
        bundle = h.bundle(envelope)
        seen = h.observe(envelope, member=bundle)
        self.assertEqual(seen['payload']['status'], 'unknown')
        result = h.apply(envelope, seen['ref'], member=bundle)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        self.assertIsNone(h.model.status()['issued_set'])

    def test_00_native_source_change_requires_new_set_but_prefix_growth_does_not(self):
        lifecycle = clone_ready()
        h = Harness(lifecycle)
        _, first_seen, first = h.enact('assemble')
        first_set = h.model.resolve(first['decision'])['formal_set']
        self.assertIsNotNone(first_set)
        first_cut = h.model.resolve(first_set)['lifecycle_inputs']
        native = lifecycle.mod.native()
        installed = native._installed
        original_sources = copy.deepcopy(native._sources)
        original_guard = native._guard_heads['security']
        # CT39 reuses the protected source version for the same outcome and
        # subject. A new command/guard/journal entry alone is not a new input.
        _, _, unchanged = lifecycle.event('module', 'consume', dict(
            installation=installed,
            admission=native.resolve(installed)['admission']))
        self.assertEqual(lifecycle.module_outcome(unchanged), 'usable')
        native = lifecycle.mod.native()
        self.assertEqual(native._sources, original_sources)
        self.assertNotEqual(native._guard_heads['security'], original_guard)
        same_envelope = h.envelope('consume')
        same_bundle = h.bundle(same_envelope)
        same_seen = h.observe(same_envelope, member=same_bundle)
        self.assertEqual(same_seen['payload']['source_cut'], first_cut)
        self.assertGreater(
            len(same_seen['payload']['cuts']['module-lifecycle']['journal']),
            len(first_seen['payload']['cuts']['module-lifecycle']['journal']))
        self.assertEqual(same_seen['payload']['status'], 'permit')
        same = h.apply(same_envelope, same_seen['ref'], member=same_bundle)
        self.assertEqual(h.model.resolve(same['decision'])['outcome'], 'current')
        self.assertEqual(h.model.resolve(same['decision'])['formal_set'], first_set)

        # Explicitly advance a required protected source through the actual
        # native owner before expecting the old immutable set to become stale.
        prior_security = copy.deepcopy(native._sources['security'])
        _, _, used = lifecycle.event('module', 'consume', dict(
            installation=installed,
            admission=native.resolve(installed)['admission']),
            source_revisions={'security': int(prior_security['revision']) + 1})
        self.assertEqual(lifecycle.module_outcome(used), 'usable')
        advanced_security = lifecycle.mod.native()._sources['security']
        self.assertNotEqual(advanced_security, prior_security)
        self.assertEqual({row['role']: row['source'] for row in first_cut}
                         ['module.security'], prior_security)
        consume = h.envelope('consume')
        current_bundle = h.bundle(consume)
        seen = h.observe(consume, member=current_bundle)
        self.assertNotEqual(seen['payload']['source_cut'], first_cut)
        self.assertEqual({row['role']: row['source']
                          for row in seen['payload']['source_cut']}
                         ['module.security'], advanced_security)
        self.assertEqual(seen['payload']['status'], 'unknown')
        stale = h.apply(consume, seen['ref'], member=current_bundle)
        self.assertEqual(h.model.resolve(stale['decision'])['outcome'], 'unresolved')
        self.assertEqual(h.model.status()['issued_set'], first_set)
        next_proposal = h.proposal(revision='2')
        next_envelope = h.envelope(proposal=next_proposal)
        fresh_bundle = h.bundle(next_envelope)
        fresh_seen = h.observe(next_envelope, member=fresh_bundle)
        self.assertEqual(fresh_seen['payload']['status'], 'permit')
        fresh = h.apply(next_envelope, fresh_seen['ref'], member=fresh_bundle)
        self.assertEqual(h.model.resolve(fresh['decision'])['outcome'], 'current')
        fresh_set = h.model.resolve(fresh['decision'])['formal_set']
        self.assertNotEqual(fresh_set, first_set)
        self.assertEqual({row['role']: row['source']
                          for row in h.model.resolve(fresh_set)['lifecycle_inputs']}
                         ['module.security'], advanced_security)

    def test_old_issued_set_cannot_substitute_for_denied_new_proposal(self):
        h = Harness(self.lifecycle)
        _, _, first = h.enact('assemble')
        old_set = h.model.resolve(first['decision'])['formal_set']
        self.assertIsNotNone(old_set)
        next_proposal = h.proposal(revision='2')
        _, _, denied = h.enact('assemble', proposal=next_proposal,
                                outcomes={'authorization': 'refuse'})
        self.assertEqual(h.model.resolve(denied['decision'])['outcome'], 'denied')
        self.assertEqual(h.model.status()['issued_set'], old_set)
        consume = h.envelope('consume')
        bundle = h.bundle(consume)
        seen = h.observe(consume, member=bundle)
        self.assertEqual(seen['payload']['status'], 'unknown')
        result = h.apply(consume, seen['ref'], member=bundle)
        decision = h.model.resolve(result['decision'])
        self.assertEqual(decision['outcome'], 'unresolved')
        self.assertIsNone(decision['formal_set'])
        self.assertEqual(h.model.status()['issued_set'], old_set)

    def test_staged_fault_replay_and_journal_corruption(self):
        h = Harness(self.lifecycle)
        envelope = h.envelope(proposal=h.proposal(member=self.member))
        bundle = h.bundle(envelope)
        observation = h.observe(envelope, member=bundle)
        before = h.model.history()
        with self.assertRaises(v.f.SimulatedCrash) as caught:
            h.apply(envelope, observation['ref'], member=bundle, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(h.model.history(), before)
        with self.assertRaises(v.f.SimulatedCrash) as caught:
            h.apply(envelope, observation['ref'], member=bundle, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        committed = h.model.history()
        replay = h.apply(envelope, observation['ref'], member=bundle)
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_current'])
        self.assertEqual(h.model.history(), committed)
        adverse_envelope = h.envelope('consume')
        adverse = h.observe(adverse_envelope, member=None)
        self.assertEqual(adverse['payload']['status'], 'unknown')
        after_adverse = h.model.history()
        stale = h.apply(envelope, observation['ref'], member=bundle)
        self.assertTrue(stale['historical_replay'])
        self.assertFalse(stale['fixture_current'])
        self.assertEqual(h.model.history(), after_adverse)
        restored = v.Model(h.config, committed)
        self.assertEqual(restored.history(), committed)
        self.assertEqual(restored.status()['issued_set'], h.model.status()['issued_set'])
        corrupted = copy.deepcopy(committed)
        corrupted[0]['reading']['payload']['status'] = 'unknown'
        with self.assertRaises(v.ERRORS):
            v.Model(h.config, corrupted)

    def test_changed_payload_and_cas_do_not_append(self):
        h = Harness(self.lifecycle)
        envelope = h.envelope(proposal=h.proposal(member=self.member))
        observed = h.observe(envelope, member=None)
        result = h.apply(envelope, observed['ref'], member=None)
        self.assertEqual(h.model.resolve(result['decision'])['outcome'], 'unresolved')
        old_history = h.model.history()
        changed = copy.deepcopy(envelope)
        changed['request']['data']['proposal']['payload']['requirements'] = \
            ct45.ext('activation-requirements', 'other')
        with self.assertRaises(v.ERRORS) as caught:
            h.apply(changed, observed['ref'], member=None)
        self.assertEqual(caught.exception.code, 'idempotency-conflict')
        self.assertEqual(h.model.history(), old_history)
        stale = h.envelope('consume', expected=ct45.ext(
            'formal-admission-command', 'old-head'))
        stale_seen = h.observe(stale, member=None)
        before_apply = h.model.history()
        retained_heads = h.model.snapshot()['heads']
        current = h.model.native()._head
        with self.assertRaises(v.ERRORS) as caught:
            h.apply(stale, stale_seen['ref'], member=None)
        self.assertEqual(caught.exception.code, 'expected-current')
        self.assertEqual(h.model.history(), before_apply)
        self.assertEqual(h.model.history()[:len(old_history)], old_history)
        self.assertEqual(h.model.snapshot()['heads'], retained_heads)
        self.assertEqual(h.model.native()._head, current)
        self.assertEqual(len(before_apply), len(old_history) + 1)

    def test_bounded_observation_journal_rejects_atomically(self):
        h = Harness(self.lifecycle)
        proposal = h.proposal(member=self.member)
        for _ in range(16):
            seen = h.observe(h.envelope(proposal=proposal), member=None)
            self.assertEqual(seen['payload']['status'], 'unknown')
            self.assertEqual(len(h.model.history()), _ + 1)
        prior = h.model.history()
        self.assert_no_event(h, h.envelope(proposal=proposal), member=None)
        self.assertEqual(h.model.history(), prior)
        self.assertEqual(len(v.Model(h.config, prior).history()), 16)


if __name__ == '__main__':
    unittest.main()
