"""CT68 cross-owner refusal, rollback, cleanup, and replay boundaries."""
import copy
import unittest

import validate_formal_lifecycle as v
from fixtures import Harness, clone_configured, clone_ready, shared_base, ct40


ERRORS = v.ERRORS


class FormalLifecycleBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = shared_base()

    @staticmethod
    def begin(h, **options):
        return h._envelope('module', 'begin', dict(
            operation='install', target=h.mod_builder.binding(), old=None,
            rollback_target=None, old_installation=None), **options)

    def test_native_owner_corruption_is_checked_before_staged_execution(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        original_head = copy.deepcopy(h.mod.native()._head)
        detached = h.mod.native()
        detached._head = ct40.ext('module-command', 'corrupt-detached')
        self.assertEqual(h.mod.native()._head, original_head)
        before = copy.deepcopy(h.mod._events)
        h.mod._owner._head = ct40.ext('module-command', 'corrupt-owned')
        with self.assertRaises(ERRORS) as observed:
            h.mod.observe(envelope)
        self.assertEqual(observed.exception.code, 'owned-state-integrity')
        self.assertEqual(h.mod._events, before)
        with self.assertRaises(ERRORS) as applied:
            h.mod.apply(envelope, ct40.ext('ct68-lifecycle-observation', 'missing'))
        self.assertEqual(applied.exception.code, 'owned-state-integrity')
        self.assertEqual(h.mod._events, before)

    def test_complete_current_source_vector_is_required(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        bundle = h._formal_bundle('module', h.mod.config['native'], envelope)
        bundle['inputs'] = [row for row in bundle['inputs']
                            if row['payload']['role'] != 'security']
        observation = h.mod.observe(envelope, formal=bundle)
        result = h.mod.apply(envelope, observation['ref'], formal=bundle)
        self.assertEqual(h.module_outcome(result), 'unresolved')
        self.assertIsNone(h.mod.native()._installed)
        self.assertIsNone(h.mod.native()._pending)

    def test_current_source_must_bind_the_exact_consumer_command(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        bundle = h._formal_bundle('module', h.mod.config['native'], envelope)
        body = bundle['inputs'][0]['payload']
        bundle['inputs'][0] = v.current_input(
            body['role'], body['source'], body['outcome'], h.formal.model,
            h.admission, v.c.digest(['ct68-foreign-consumer-command', envelope]),
            envelope['request']['now'])
        before = h.mod.history()
        with self.assertRaises(ERRORS) as caught:
            h.mod.observe(envelope, formal=bundle)
        self.assertEqual(caught.exception.code, 'current-input-binding')
        self.assertEqual(h.mod.history(), before)

    def test_expired_current_input_cannot_reuse_live_formal_admission(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        now = envelope['request']['now']
        self.assertGreater(now, 0)
        bundle = h._formal_bundle('module', h.mod.config['native'], envelope)
        source = bundle['inputs'][0]['payload']
        bundle['inputs'][0] = v.current_input(
            source['role'], source['source'], source['outcome'], h.formal.model,
            h.admission, v.context('module', h.mod.config['native'], envelope, h.admission),
            now - 1, expires_at=now)
        observation = h.mod.observe(envelope, formal=bundle)
        self.assertEqual(observation['payload']['status'], 'unknown')
        self.assertEqual(observation['payload']['bp05']['freeze_status'], 'permit')
        self.assertEqual(observation['payload']['bp05']['module_status'], 'permit')
        result = h.mod.apply(envelope, observation['ref'], formal=bundle)
        self.assertEqual(h.module_outcome(result), 'unresolved')
        self.assertIsNone(h.mod.native()._pending)
        self.assertIsNone(h.mod.native()._installed)

    def test_once_unavailable_fixed_formal_decision_does_not_revive(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        incomplete = h._formal_bundle('module', h.mod.config['native'], envelope)
        incomplete['inputs'] = incomplete['inputs'][:-1]
        first = h.mod.observe(envelope, formal=incomplete)
        self.assertEqual(first['payload']['status'], 'unknown')
        complete = h._formal_bundle('module', h.mod.config['native'], envelope)
        later = h.mod.observe(envelope, formal=complete)
        self.assertEqual(later['payload']['status'], 'unknown')
        result = h.mod.apply(envelope, later['ref'], formal=complete)
        self.assertEqual(h.module_outcome(result), 'unresolved')
        self.assertIsNone(h.mod.native()._pending)

    def test_same_revision_source_cannot_change_original_formal_outcome(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        forged = h._formal_bundle('module', h.mod.config['native'], envelope)
        for index, row in enumerate(forged['inputs']):
            if row['payload']['role'] == 'security':
                source = copy.deepcopy(row['payload']['source'])
                forged['inputs'][index] = v.current_input(
                    'security', source, 'refuse', h.formal.model, h.admission,
                    v.context('module', h.mod.config['native'], envelope, h.admission),
                    envelope['request']['now'])
                break
        before = h.mod.history()
        with self.assertRaises(ERRORS) as caught:
            h.mod.observe(envelope, formal=forged)
        self.assertEqual(caught.exception.code, 'original-source-equivocation')
        self.assertEqual(h.mod.history(), before)

    def test_new_positive_source_revision_cannot_rebind_old_formal_decision(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        changed = h._formal_bundle('module', h.mod.config['native'], envelope)
        new_source = None
        for index, row in enumerate(changed['inputs']):
            body = row['payload']
            if body['role'] == 'security':
                old_source = body['source']
                new_source = copy.deepcopy(old_source)
                new_source['revision'] = str(int(old_source['revision']) + 1)
                new_source['digest'] = v.c.digest(
                    ['ct68-security-fresh-positive', old_source, new_source['revision']])
                changed['inputs'][index] = v.current_input(
                    'security', new_source, 'permit', h.formal.model, h.admission,
                    v.context('module', h.mod.config['native'], envelope, h.admission),
                    envelope['request']['now'])
                break
        self.assertIsNotNone(new_source)
        observed = h.mod.observe(envelope, formal=changed)
        self.assertEqual(observed['payload']['status'], 'unknown')
        result = h.mod.apply(envelope, observed['ref'], formal=changed)
        self.assertEqual(h.module_outcome(result), 'unresolved')
        self.assertIsNone(h.mod.native()._pending)
        self.assertIsNone(h.mod.native()._installed)
        snapshot = h.mod.snapshot()
        self.assertEqual(snapshot['source_heads']['security'], new_source)
        self.assertEqual(snapshot['source_outcomes'][v.digest([
            'security', new_source['kind'], new_source['id'],
            new_source['revision']])], [new_source['digest'], 'permit'])
        newer_history = h.mod.history()
        original = h._formal_bundle('module', h.mod.config['native'], envelope)
        with self.assertRaises(ERRORS) as caught:
            h.mod.observe(envelope, formal=original)
        self.assertEqual(caught.exception.code, 'formal-source-rollback')
        self.assertEqual(h.mod.history(), newer_history)

    def test_later_negative_source_cannot_be_replaced_by_old_positive(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        negative = h._formal_bundle('module', h.mod.config['native'], envelope)
        for index, row in enumerate(negative['inputs']):
            body = row['payload']
            if body['role'] == 'security':
                body = copy.deepcopy(body)
                body['source']['revision'] = str(int(body['source']['revision']) + 1)
                body['source']['digest'] = v.c.digest(['ct68-security-negative', body['source']])
                body['outcome'] = 'refuse'
                negative['inputs'][index] = v.current_input(
                    'security', body['source'], 'refuse', h.formal.model, h.admission,
                    v.context('module', h.mod.config['native'], envelope, h.admission),
                    envelope['request']['now'])
                break
        else:
            self.fail('protected security source missing')
        observed = h.mod.observe(envelope, formal=negative)
        self.assertEqual(observed['payload']['status'], 'unknown')
        snapshot = h.mod.snapshot()
        source = body['source']
        self.assertEqual(snapshot['source_heads']['security'], source)
        self.assertEqual(snapshot['source_outcomes'][v.digest([
            'security', source['kind'], source['id'], source['revision']])],
            [source['digest'], 'refuse'])
        adverse = h.mod.history()
        old_positive = h._formal_bundle('module', h.mod.config['native'], envelope)
        with self.assertRaises(ERRORS) as caught:
            h.mod.observe(envelope, formal=old_positive)
        self.assertEqual(caught.exception.code, 'formal-source-rollback')
        self.assertEqual(h.mod.history(), adverse)

    def test_actual_formal_owner_new_unknown_and_later_decision_revoke_old_use(self):
        base = self.base.formal
        owner = v.a.Model(base.model.config['native'], base.model.config['purpose'],
                          history=base.model.history())
        builder = copy.copy(base.formal)
        builder.model = owner._owner
        newer = builder.envelope(now=owner._now + 1)
        unknown = owner.observe(newer, freeze=None, module=None)
        self.assertEqual(unknown['payload']['proof']['freeze_status'], 'unknown')
        self.assertEqual(unknown['payload']['proof']['module_status'], 'unknown')

        def old_admission_attempt():
            h = Harness(self.base)
            h.formal = copy.copy(base)
            h.formal.model = owner
            h.formal.now = newer['request']['now']
            envelope = self.begin(h)
            bundle = h._formal_bundle('module', h.mod.config['native'], envelope)
            observation = h.mod.observe(envelope, formal=bundle)
            self.assertEqual(observation['payload']['status'], 'unknown')
            result = h.mod.apply(envelope, observation['ref'], formal=bundle)
            self.assertEqual(h.module_outcome(result), 'unresolved')
            self.assertIsNone(h.mod.native()._pending)

        old_admission_attempt()  # Actual CT67 latest unknown observation invalidates its pair.
        later = owner.apply(newer, unknown['ref'], freeze=None, module=None)
        self.assertEqual(owner.resolve(later['decision'])['outcome'], 'unresolved')
        self.assertNotEqual(later['decision'], self.base.admission)
        old_admission_attempt()  # The newer CT67 decision also makes the old ref historical.

    def test_native_fixture_admission_alias_cannot_impersonate_ct67_decision(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        for index, row in enumerate(envelope['guards']):
            if row['payload']['role'] == 'admission':
                body = copy.deepcopy(row['payload'])
                body['source'] = dict(
                    kind='formal-admission', id='legacy-native-fixture', revision='1',
                    digest=v.c.digest('legacy-native-fixture'))
                self.assertNotEqual(body['source'], h.admission)
                envelope['guards'][index] = v.c.record(row['ref']['kind'], row['ref']['id'],
                                                        body, row['ref']['revision'])
                break
        bundle = h._formal_bundle('module', h.mod.config['native'], envelope)
        observation = h.mod.observe(envelope, formal=bundle)
        before = h.mod.history()
        with self.assertRaises(ERRORS) as caught:
            h.mod.apply(envelope, observation['ref'], formal=bundle)
        self.assertEqual(caught.exception.code, 'actual-admission-identity')
        self.assertEqual(h.mod.history(), before)
        self.assertIsNone(h.mod.native()._pending)

    def test_provider_capacity_refusal_cannot_activate(self):
        h = clone_configured()
        data = h.provider_builder.activate_data()
        envelope = h._envelope('provider', 'activate', data,
                               outcomes={'capacity': 'refuse'})
        bundle = h._formal_bundle('provider', h.provider.config['native'], envelope)
        observed = h.provider.observe(envelope, formal=bundle, module=h.mod)
        result = h.provider.apply(envelope, observed['ref'], formal=bundle, module=h.mod)
        self.assertEqual(h.provider_outcome(result), 'denied')
        status = h.provider.status()
        self.assertIsNone(status['activation'])
        self.assertFalse(status['resource_reserved'])

    def test_independent_fencing_and_lease_results_never_create_pending_or_activation(self):
        for outcome, expected in (('refuse', 'denied'), ('unknown', 'unresolved')):
            with self.subTest(owner='module', role='fencing', outcome=outcome):
                h = Harness(self.base)
                envelope = self.begin(h, outcomes={'fencing': outcome})
                bundle = h._formal_bundle('module', h.mod.config['native'], envelope)
                observed = h.mod.observe(envelope, formal=bundle)
                result = h.mod.apply(envelope, observed['ref'], formal=bundle)
                self.assertEqual(h.module_outcome(result), expected)
                self.assertIsNone(h.mod.native()._pending)
                self.assertIsNone(h.mod.native()._installed)
            for role in ('lease', 'fencing'):
                with self.subTest(owner='provider', role=role, outcome=outcome):
                    h = clone_configured()
                    envelope = h._envelope('provider', 'activate',
                                           h.provider_builder.activate_data(),
                                           outcomes={role: outcome})
                    bundle = h._formal_bundle('provider', h.provider.config['native'],
                                              envelope)
                    observed = h.provider.observe(envelope, formal=bundle, module=h.mod)
                    result = h.provider.apply(envelope, observed['ref'], formal=bundle,
                                              module=h.mod)
                    self.assertEqual(h.provider_outcome(result), expected)
                    status = h.provider.status()
                    self.assertIsNone(status['activation'])
                    self.assertFalse(status['resource_reserved'])

    def test_provider_package_contract_and_internal_profile_are_exact(self):
        for field in ('package', 'configuration', 'profiles', 'service'):
            with self.subTest(field=field):
                h = clone_ready()
                row = h.provider_builder.configuration_row()
                body = copy.deepcopy(row['payload'])
                if field == 'package':
                    bad = copy.deepcopy(body['deployment']['package'])
                    bad['revision'] = str(int(bad['revision']) + 1)
                    bad['digest'] = v.c.digest(['ct68-wrong-package', bad])
                    body['deployment']['package'] = bad
                    code = 'formal-package-contract'
                elif field == 'configuration':
                    body['deployment']['module_configuration'] = ct40.ext(
                        'module-configuration', 'wrong')
                    code = 'same-module-admission'
                elif field == 'profiles':
                    body['profiles'] = []  # CT67 public Profiles are empty; CT40 internal is not.
                    code = 'exact-supported-profiles'
                else:
                    db = v.p.p.Database(h.provider_builder.cfg['provider'],
                                        h.provider_builder.cfg['capability'], v.p.p.Schemas())
                    service = v.p.p.native(db, h.provider_builder.service,
                                           'external-provider-service')
                    body['deployment'] = dict(kind='service',
                                              integration=service['integration'])
                    code = 'package-only-profile'
                changed = v.c.record('provider-configuration', row['ref']['id'], body,
                                     row['ref']['revision'])
                native = h.provider.native()
                envelope = h._envelope('provider', 'configure', dict(
                    configuration=changed, previous_configuration=native._revision,
                    previous_decision=native._configuration_head))
                bundle = h._formal_bundle('provider', h.provider.config['native'], envelope)
                before = h.provider.history()
                with self.assertRaises(ERRORS) as caught:
                    h.provider.observe(envelope, formal=bundle, module=h.mod)
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(h.provider.history(), before)

    def test_assessment_environment_cannot_replace_formal_lifecycle_environment(self):
        h = Harness(self.base)
        h.prepare_provider()
        wrong = copy.deepcopy(h.provider.config['native'])
        wrong['environment'] = v.a.alias('formal-environment',
                                         h.formal.environment_ref)
        self.assertNotEqual(wrong['environment'], h.mod.config['native']['environment'])
        h.provider = v.Model('provider', wrong)
        h.provider_builder.cfg = wrong
        h.provider_builder.m = h.provider.native()
        row = h.provider_builder.configuration_row()
        envelope = h._envelope('provider', 'configure', dict(
            configuration=row, previous_configuration=None, previous_decision=None))
        bundle = h._formal_bundle('provider', wrong, envelope)
        before = h.provider.history()
        with self.assertRaises(ERRORS) as caught:
            h.provider.observe(envelope, formal=bundle, module=h.mod)
        self.assertEqual(caught.exception.code, 'formal-registration-context')
        self.assertEqual(h.provider.history(), before)

    def test_foreign_consumer_actor_scope_and_purpose_are_rejected_without_history(self):
        foreign = ct40.ct39.ct09.boundary('two', level='principal')
        for field, value, code in (
                ('actor', dict(foreign, kind='tenant_principal'), 'consumer-context'),
                ('scope', foreign, 'consumer-context'),
                ('purpose', 'restricted-test', 'formal-time')):
            with self.subTest(field=field):
                h = Harness(self.base)
                envelope = self.begin(h)
                envelope['request'][field] = copy.deepcopy(value)
                native = h.mod.native()
                for index, row in enumerate(envelope['guards']):
                    body = copy.deepcopy(row['payload'])
                    body['command_digest'] = v.m.command_digest(
                        native.config_digest, envelope['request'])
                    envelope['guards'][index] = v.c.record(
                        row['ref']['kind'], row['ref']['id'], body,
                        row['ref']['revision'])
                before = h.mod.history()
                with self.assertRaises(ERRORS) as caught:
                    h.mod.observe(envelope, formal=None)
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(h.mod.history(), before)

    def test_malformed_actual_admission_ref_is_controlled_before_read(self):
        h = Harness(self.base)
        envelope = self.begin(h)
        bundle = h._formal_bundle('module', h.mod.config['native'], envelope)
        bundle['decision'] = {key: value for key, value in h.admission.items()
                              if key != 'digest'}
        before = h.mod.history()
        with self.assertRaises(ERRORS):
            h.mod.observe(envelope, formal=bundle)
        self.assertEqual(h.mod.history(), before)


    def test_disabled_module_cannot_be_reused_for_provider_consumption(self):
        h = clone_ready()
        native = h.mod.native()
        installed = native._installed
        admission = native.resolve(installed)['admission']
        _, _, disabled = h.event('module', 'disable', dict(
            installation=installed, admission=admission), formal=None)
        self.assertEqual(h.module_outcome(disabled), 'disabled')
        operation = dict(kind='provider-operation', id='ct68-late-use',
                         revision='1', digest=v.c.digest('ct68-late-use'))
        data = dict(activation=h.provider.native()._activation, operation=operation,
                    payload_digest=v.c.digest('ct68-payload'))
        envelope = h._envelope('provider', 'consume', data)
        bundle = h._formal_bundle('provider', h.provider.config['native'], envelope)
        before = h.provider.history()
        with self.assertRaises(ERRORS) as caught:
            h.provider.observe(envelope, formal=bundle, module=h.mod)
        self.assertEqual(caught.exception.code, 'fresh-module-consume')
        self.assertEqual(h.provider.history(), before)

    def test_new_unapplied_module_observation_blocks_old_usable_proof(self):
        h = clone_ready()
        native = h.mod.native()
        installed = native._installed
        admission = native.resolve(installed)['admission']
        module_envelope = h._envelope('module', 'consume', dict(
            installation=installed, admission=admission))
        adverse = h.mod.observe(module_envelope, formal=None)
        self.assertEqual(adverse['payload']['status'], 'unknown')
        self.assertEqual(h.mod.native()._history[-1]['request']['action'], 'consume')

        provider_envelope = h._envelope('provider', 'consume', dict(
            activation=h.provider.native()._activation,
            operation=ct40.ext('provider-operation', 'after-new-observation'),
            payload_digest=v.c.digest('after-new-observation')))
        bundle = h._formal_bundle('provider', h.provider.config['native'],
                                  provider_envelope)
        before = h.provider.history()
        with self.assertRaises(ERRORS) as caught:
            h.provider.observe(provider_envelope, formal=bundle, module=h.mod)
        self.assertEqual(caught.exception.code, 'fresh-module-consume')
        self.assertEqual(h.provider.history(), before)

    def test_unknown_provider_stop_retains_resource_reservation(self):
        h = clone_ready()
        native = h.provider.native()
        activation = native.resolve(native._reservation)
        receipt = v.c.record('provider-physical-result', 'ct68-stop-unknown', dict(
            issuer='BP04-ResourceLifecycle', activation=native._reservation,
            instance=activation['instance'], resource=activation['resource'],
            fencing=activation['fencing'], observed_at=0, expires_at=100,
            stopped='unknown', cleanup='complete', effects='clear'))
        envelope = h._envelope('provider', 'stop', dict(
            activation=native._activation, receipt=receipt))
        observed = h.provider.observe(envelope)
        result = h.provider.apply(envelope, observed['ref'])
        self.assertEqual(h.provider_outcome(result), 'unresolved')
        self.assertTrue(h.provider.status()['resource_reserved'])
        self.assertEqual(h.provider.native()._reservation, native._reservation)

    def test_staged_fault_and_exact_historical_replay_do_not_duplicate_activation(self):
        h = clone_configured()
        data = h.provider_builder.activate_data()
        envelope = h._envelope('provider', 'activate', data)
        bundle = h._formal_bundle('provider', h.provider.config['native'], envelope)
        observed = h.provider.observe(envelope, formal=bundle, module=h.mod)
        before = h.provider.history()
        with self.assertRaises(v.m.SimulatedCrash) as before_fault:
            h.provider.apply(envelope, observed['ref'], formal=bundle,
                             module=h.mod, fail_at='before_commit')
        self.assertFalse(before_fault.exception.committed)
        self.assertEqual(h.provider.history(), before)
        with self.assertRaises(v.m.SimulatedCrash) as after_fault:
            h.provider.apply(envelope, observed['ref'], formal=bundle,
                             module=h.mod, fail_at='after_commit')
        self.assertTrue(after_fault.exception.committed)
        committed = h.provider.history()
        self.assertEqual(h.provider_outcome(
            h.provider.native()._replays[envelope['request']['idempotency']]['result']), 'active')
        historical = h.provider.apply(envelope, observed['ref'], formal=bundle,
                                      module=h.mod)
        self.assertTrue(historical['historical_replay'])
        self.assertEqual(h.provider.history(), committed)

    def test_bounded_observations_leave_a_readable_owner_after_rejection(self):
        h = Harness(self.base)
        target = h.mod_builder.binding()
        before = h.mod.history()
        rejection = None
        for _ in range(34):
            envelope = h._envelope('module', 'begin', dict(
                operation='install', target=target, old=None,
                rollback_target=None, old_installation=None))
            try:
                h.mod.observe(envelope, formal=None)
            except ERRORS as error:
                rejection = error.code
                self.assertEqual(h.mod.history(), before)
                break
            readable = h.mod.history()
            self.assertEqual(len(readable), len(before) + 1)
            before = readable
        self.assertIn(rejection, ('event-limit', 'aggregate-nodes', 'aggregate-size'))
        self.assertEqual(h.mod.snapshot()['events'], before)
