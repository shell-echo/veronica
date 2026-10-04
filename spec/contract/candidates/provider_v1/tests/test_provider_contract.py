"""Synthetic owner inputs for CT10; all operational grants remain false."""
import copy
import sys
import unittest
import validate_provider as v

sys.modules['validate_capability'] = v.cap
base = v.launcher.load_checked('_ct10_capability_fixtures', v.CAP_ROOT / 'tests/test_capability_contract.py',
    '086274fa85a6985706d9112d91365ef769b487d03cdc2792cfead894a641cfc8')
c, ext = v.c, base.ext
SCHEMAS = v.Schemas()
ROLES = [('identity', 'BP02'), ('reference-inputs', 'BP02'), ('applicability', 'BP02')]
USE_ROLES = [('lifecycle', 'BP02'), ('configuration-inputs', 'BP02'), ('security', 'BP03'),
             ('trust', 'BP03'), ('credential', 'BP03'), ('isolation', 'BP03'),
             ('data', 'BP03'), ('authorization', 'BP03')]


class Builder:
    def __init__(self):
        self.cap = base.fixture()
        self.records, self.current = [], []
        self.cap_data, self.cap_proofs = None, []
        self.sequence = 0
        self.request = {}
    def add(self, kind, identity, payload, revision='1', current=True):
        row = c.record(kind, identity, payload, revision)
        self.records.append(row)
        if current:
            self.current = [r for r in self.current if c.slot(r) != c.slot(row['ref'])] + [row['ref']]
        return row['ref']
    def entity(self, kind, name, payload):
        identity = {'namespace': 'ct10.' + kind, 'owner': ext('actor', 'provider-owner'), 'local_name': name}
        return self.add(kind, v.native_id(kind, identity), dict(issuer='BP02', identity=identity, **payload))
    def ref(self, kind):
        return next(r['ref'] for r in reversed(self.records) if r['ref']['kind'] == kind)
    def database(self):
        return copy.deepcopy(dict(records=self.records, current=self.current))
    def capability(self):
        return copy.deepcopy(self.cap_data if self.cap_data is not None else self.cap.database())
    def edit(self, kind, change):
        target = self.ref(kind)
        edits = []
        for index, row in enumerate(self.records):
            payload = copy.deepcopy(row['payload'])
            for old, new in edits:
                payload = base.replace(payload, old, new)
            if row['ref'] == target:
                change(payload)
            new = c.record(row['ref']['kind'], row['ref']['id'], payload, row['ref']['revision'])
            self.records[index] = new
            edits.append((row['ref'], new['ref']))
        for old, new in edits:
            self.current = base.replace(self.current, old, new)
            self.request = base.replace(self.request, old, new)
        return self
    def sign(self, e, overrides=None):
        self.sequence += 1
        q = e['request']
        db = v.Database(e['database'], e['capability'], SCHEMAS)
        roles = ROLES + (USE_ROLES if q['operation'] != 'binding.inspect' else [])
        if q['operation'] == 'checkpoint.consume':
            roles += [('checkpoint-composition', 'BP02')]
        deps, refs = db.closure(q), []
        for role, issuer in roles:
            p = dict(role=role, issuer=issuer, request_digest=c.digest(q), inputs_digest=c.digest(deps), upstream=refs.copy(), outcome='permit')
            if overrides and role in overrides:
                p.update(overrides[role] if type(overrides[role]) is dict else {'outcome': overrides[role]})
            row = c.record('predicate', 'ct10-proof-' + str(self.sequence) + '-' + role, p)
            e['database']['records'].append(row)
            e['database']['current'].append(row['ref'])
            refs.append(row['ref'])
        e['proofs'] = refs
        return e
    def envelope(self, overrides=None):
        q, data, cap = copy.deepcopy(self.request), self.database(), self.capability()
        q['actor'] = q.get('actor', ext('actor', 'requester'))
        q['current_cut'] = v.ordered([r for r in data['current'] if r['kind'] != 'predicate'])
        q['history_cut'] = v.ordered([r['ref'] for r in data['records'] if r['ref']['kind'] == 'lifecycle'])
        q['capability_cut'] = v.capability_cut(cap)
        return self.sign(dict(database=data, capability=cap, request=q, proofs=[], capability_proofs=self.cap_proofs), overrides)


def fixture(operation='binding.inspect', disposition='permit'):
    b = Builder()
    scope = b.cap.ref('scope', 'surface-scope')
    definition = b.entity('provider-definition', 'definition', dict(scope=b.cap.ref('scope', 'namespace-scope'), specification=ext('definition-content')))
    service = b.entity('external-provider-service', 'service', dict(scope=b.cap.ref('scope', 'namespace-scope'), integration=ext('integration'), observations=[ext('protected-provider-observation', 'service-private')]))
    surface = copy.deepcopy(b.cap.request['surface'])
    binding = b.entity('provider-binding', 'binding', dict(definition=definition, service=service,
        surfaces=[dict(surface=surface, classification=b.cap.ref('classification'), binding=b.cap.ref('scope-binding'))],
        scope=scope, configurations=[ext('configuration')], observations=[ext('protected-provider-observation', 'binding-private')]))
    b.request = dict(operation=operation, subject=binding)
    if operation != 'binding.inspect':
        p = dict(issuer='BP02', source_decision=ext('provider-lifecycle-decision'), binding=binding, scope=scope,
                 purpose='use exact capability', previous=None, current_inputs=v.Database(b.database(), b.capability(), SCHEMAS).closure(binding), disposition=disposition, reason='owner fixture input')
        lifecycle = b.add('lifecycle', v.lifecycle_id(p), p)
        b.request.update(surface=surface, scope=scope, consumer=ext('actor', 'consumer'), consumer_scope=b.cap.ref('scope', 'consumer-scope'),
                         purpose=p['purpose'], channel='direct', lifecycle=lifecycle)
    return b


def advance_lifecycle(b, disposition):
    old = b.ref('lifecycle')
    p = copy.deepcopy(next(r['payload'] for r in b.records if r['ref'] == old))
    p.update(previous=old, disposition=disposition, source_decision=ext('provider-lifecycle-decision', 'successor-' + old['revision']))
    new = b.add('lifecycle', old['id'], p, str(int(old['revision']) + 1))
    b.request['lifecycle'] = new
    return old, new


def composed(stage='resolvability'):
    b = fixture('binding.use')
    model = v.cap.Model(b.cap.database(), SCHEMAS.capability)
    stages = ['resolvability', 'dispatchability'] if stage == 'dispatchability' else ['resolvability']
    for current in stages:
        base.issue(b.cap, current, 'provider-' + current)
        b.cap.request['context']['provider'] = b.ref('provider-binding')
        if current == 'resolvability':
            b.cap.request['context']['lifecycle'] = b.ref('lifecycle')
        envelope = b.cap.envelope()
        result = model.apply(envelope)
        assert result['disposition'] == 'applied'
        b.cap.accept(envelope, result)
    context = copy.deepcopy(b.cap.request['context'])
    b.cap.request = dict(operation='checkpoint.consume', subject=result['head'], context=context)
    e = b.cap.envelope()
    b.cap_data, b.cap_proofs = e['database'], e['proofs']
    b.request.update(operation='checkpoint.consume', checkpoint_request=e['request'])
    return b, model


class ProviderTests(unittest.TestCase):
    def reject(self, b, code=None, model=None):
        with self.assertRaises(v.Rejection) as result:
            v.validate(b.envelope(), SCHEMAS, model)
        if code:
            self.assertEqual(result.exception.code, code)
    def test_exact_source_and_schema(self):
        v.check_source()
        SCHEMAS.check(fixture().envelope())
    def test_inspection_creates_no_use_or_grant(self):
        r = v.validate(fixture().envelope(), SCHEMAS)
        self.assertTrue(r['fixture_conformant'])
        self.assertFalse(r['binding_use_conformant'])
        for key in v.NO_GRANTS:
            self.assertFalse(r[key])
    def test_explicit_lifecycle_use_is_only_fixture_conformance(self):
        r = v.validate(fixture('binding.use').envelope(), SCHEMAS)
        self.assertTrue(r['binding_use_conformant'])
        self.assertFalse(any(r[key] for key in v.NO_GRANTS))
    def test_resolution_and_dispatch_use_actual_model(self):
        for stage in ['resolvability', 'dispatchability']:
            b, m = composed(stage)
            before = m.snapshot()
            r = v.validate(b.envelope(), SCHEMAS, m)
            self.assertTrue(r['binding_use_conformant'])
            self.assertEqual(m.snapshot(), before)
            self.assertFalse(any(r[key] for key in v.NO_GRANTS))
    def test_private_kinds_cannot_replace_binding_or_definition(self):
        for kind in ['sdk-object', 'session', 'endpoint', 'credential', 'model-name', 'provider-instance', 'process', 'callback']:
            b = fixture()
            b.request['subject'] = ext(kind)
            self.reject(b)
            self.reject(fixture().edit('provider-binding', lambda p: p.update(definition=ext(kind))))
    def test_closed_payload_cannot_embed_private_object_or_secret(self):
        for key in ['sdk_object', 'endpoint', 'credential_secret', 'provider_process']:
            self.reject(fixture().edit('provider-binding', lambda p: p.update({key: 'private'})))
    def test_native_canonical_id_not_arbitrary(self):
        b = fixture()
        original = b.ref('provider-binding')
        payload = copy.deepcopy(b.records[-1]['payload'])
        b.request['subject'] = b.add('provider-binding', 'external-account', payload)
        self.reject(b, 'native-identity')
        self.assertNotEqual(original, b.request['subject'])
    def test_native_names_are_exact_not_implicit(self):
        for name in ['latest', 'current', '*', 'all_current_profiles', 'e\u0301']:
            self.reject(fixture().edit('provider-definition', lambda p: p['identity'].update(local_name=name)))
    def test_native_sources_must_resolve_and_be_current(self):
        for kind in ['provider-definition', 'external-provider-service', 'provider-binding']:
            b = fixture()
            b.current.remove(b.ref(kind))
            self.reject(b, 'stale-reference')
        b = fixture().edit('provider-binding', lambda p: p.update(service=ext('external-provider-service', 'missing')))
        self.reject(b, 'unresolved-reference')
    def test_same_identity_revision_cannot_rebind_bytes(self):
        b = fixture()
        row = copy.deepcopy(b.records[0])
        row['payload']['specification'] = ext('definition-content', 'changed')
        b.records.append(c.record(row['ref']['kind'], row['ref']['id'], row['payload']))
        self.reject(b, 'duplicate-record')
    def test_record_digest_is_checked(self):
        e = fixture().envelope()
        e['database']['records'][0]['payload']['specification']['id'] = 'changed'
        with self.assertRaises(v.Rejection):
            v.validate(e, SCHEMAS)
    def test_implicit_empty_duplicate_or_unknown_surfaces(self):
        for change in [lambda p: p.update(surfaces=[]), lambda p: p['surfaces'].append(copy.deepcopy(p['surfaces'][0])),
                       lambda p: p['surfaces'][0]['surface'].pop('profile'), lambda p: p['surfaces'][0].update(surface=ext('profile'))]:
            self.reject(fixture().edit('provider-binding', change))
    def test_configuration_set_is_explicit_and_exact(self):
        for values in [[], [ext('configuration'), ext('configuration')], [ext('endpoint')]]:
            self.reject(fixture().edit('provider-binding', lambda p: p.update(configurations=values)))
        b = fixture().edit('provider-binding', lambda p: p.update(configurations=sorted([ext('configuration', 'one'), ext('configuration', 'two')], key=v.common.canonical_json)))
        self.assertTrue(v.validate(b.envelope(), SCHEMAS)['fixture_conformant'])
        b.edit('provider-binding', lambda p: p['configurations'].reverse())
        self.reject(b, 'configuration-set')
    def test_scope_cannot_widen_or_cross_lineage(self):
        for scope in ['consumer-scope']:
            b = fixture().edit('provider-definition', lambda p: p.update(scope=fixture().cap.ref('scope', scope)))
            self.reject(b, 'scope-widening')
        b = fixture('binding.use')
        b.cap.edit('scope', 'consumer-scope', lambda p: p.update(value=base.boundary('two', 'principal')))
        b.request['consumer_scope'] = b.cap.ref('scope', 'consumer-scope')
        self.reject(b, 'cross-lineage')
    def test_surface_classification_and_scope_binding_are_not_inferred(self):
        for field, kind in [('classification', 'classification'), ('binding', 'scope-binding')]:
            b = fixture().edit('provider-binding', lambda p: p['surfaces'][0].update({field: ext(kind, 'absent')}))
            self.reject(b, 'unresolved-reference')
    def test_refuse_and_unknown_lifecycle_are_not_use(self):
        for disposition in ['refuse', 'unknown']:
            self.reject(fixture('binding.use', disposition), 'lifecycle-not-permit')
    def test_revocation_does_not_rewrite_history(self):
        b = fixture('binding.use')
        old_record = copy.deepcopy(b.records[-1])
        advance_lifecycle(b, 'refuse')
        self.reject(b, 'lifecycle-not-permit')
        self.assertEqual(b.records[-2], old_record)
    def test_lifecycle_is_explicit_current_exact_subject(self):
        for defect in ['missing', 'stale', 'purpose', 'scope', 'binding']:
            b = fixture('binding.use')
            if defect == 'missing':
                b.request['lifecycle'] = ext('lifecycle', 'absent')
            elif defect == 'stale':
                b.current.remove(b.ref('lifecycle'))
            elif defect == 'purpose':
                b.request['purpose'] = 'other purpose'
            elif defect == 'scope':
                b.request['scope'] = b.cap.ref('scope', 'consumer-scope')
            else:
                b.edit('lifecycle', lambda p: p.update(binding=ext('provider-binding', 'missing')))
            self.reject(b)
    def test_lifecycle_current_input_closure_is_exact(self):
        self.reject(fixture('binding.use').edit('lifecycle', lambda p: p.update(current_inputs=[ext('policy', 'wrong')])), 'lifecycle-inputs')
    def test_lifecycle_history_cannot_roll_back_or_skip(self):
        for defect in ['rollback', 'skip', 'fork']:
            b = fixture('binding.use')
            old, new = advance_lifecycle(b, 'refuse')
            if defect == 'rollback':
                b.current = [old if r == new else r for r in b.current]
                b.request['lifecycle'] = old
            elif defect == 'skip':
                b.records = [r for r in b.records if r['ref'] != old]
            else:
                b.records[-1]['payload']['previous'] = None
                row = b.records[-1]
                b.records[-1] = c.record('lifecycle', new['id'], row['payload'], '2')
                b.current = base.replace(b.current, new, b.records[-1]['ref'])
                b.request['lifecycle'] = b.records[-1]['ref']
            self.reject(b)
    def test_signed_current_history_and_capability_cuts_cannot_be_changed(self):
        for field in ['current_cut', 'history_cut', 'capability_cut']:
            e = fixture('binding.use').envelope()
            e['request'][field] = c.digest('other') if field == 'capability_cut' else []
            with self.assertRaises(v.Rejection):
                v.validate(e, SCHEMAS)
    def test_every_owner_predicate_is_independent(self):
        for role, owner in ROLES + USE_ROLES:
            for outcome in ['refuse', 'unknown']:
                with self.subTest(role=role, outcome=outcome):
                    with self.assertRaises(v.Rejection):
                        v.validate(fixture('binding.use').envelope({role: outcome}), SCHEMAS)
            with self.assertRaises(v.Rejection):
                v.validate(fixture('binding.use').envelope({role: {'issuer': 'BP04'}}), SCHEMAS)
    def test_missing_stale_conflicting_proofs_reject(self):
        for defect in ['missing', 'stale', 'request', 'inputs', 'duplicate']:
            b = fixture('binding.use')
            overrides = {'lifecycle': {'request_digest' if defect == 'request' else 'inputs_digest': c.digest('wrong')}} if defect in ['request', 'inputs'] else None
            e = b.envelope(overrides)
            if defect == 'missing': e['proofs'].pop()
            elif defect == 'stale': e['database']['current'].remove(e['proofs'][0])
            elif defect == 'duplicate': e['proofs'].append(e['proofs'][0])
            with self.assertRaises(v.Rejection): v.validate(e, SCHEMAS)
    def test_presence_observations_never_restore_lifecycle(self):
        for name in ['reachable', 'credential-present', 'callback-success', 'prior-invocation', 'cache-hit', 'process-running']:
            b = fixture('binding.use', 'refuse')
            b.edit('provider-binding', lambda p: p['observations'].append(ext('protected-provider-observation', name)))
            # Recompute the signed owner input closure without changing the refusal.
            db = v.Database(b.database(), b.capability(), SCHEMAS)
            b.edit('lifecycle', lambda p: p.update(current_inputs=db.closure(b.ref('provider-binding'))))
            self.reject(b, 'lifecycle-not-permit')
    def test_direct_headless_cached_channels_still_require_lifecycle(self):
        for channel in ['ui', 'direct', 'headless', 'cached', 'internal']:
            b = fixture('binding.use', 'unknown')
            b.request['channel'] = channel
            self.reject(b, 'lifecycle-not-permit')
    def test_composition_requires_real_model_and_actual_consume(self):
        b, model = composed()
        self.reject(b, 'checkpoint-model-required')
        e = b.envelope()
        e['capability_proofs'].pop()
        with self.assertRaises(v.Rejection): v.validate(e, SCHEMAS, model)
    def test_checkpoint_cannot_be_for_other_subject_or_consumer(self):
        for field, value in [('consumer', ext('actor', 'other')), ('purpose', 'other'), ('channel', 'cached')]:
            b, model = composed()
            b.request[field] = value
            self.reject(b, model=model)
    def test_checkpoint_cannot_reuse_old_lifecycle(self):
        b, model = composed('dispatchability')
        advance_lifecycle(b, 'permit')
        self.reject(b, 'checkpoint-lifecycle', model=model)
    def test_provider_and_capability_references_cannot_disagree(self):
        b, model = composed()
        b.edit('provider-definition', lambda p: p.update(specification=ext('definition-content', 'changed')))
        self.reject(b, 'reference-rebind', model=model)
    def test_failure_and_success_leave_inputs_and_model_unchanged(self):
        b, model = composed()
        e = b.envelope()
        before, state = copy.deepcopy(e), model.snapshot()
        result = v.validate(e, SCHEMAS, model)
        result['fixture_conformant'] = False
        self.assertEqual(e, before)
        self.assertEqual(model.snapshot(), state)
        e['request']['scope'] = b.cap.ref('scope', 'consumer-scope')
        with self.assertRaises(v.Rejection): v.validate(e, SCHEMAS, model)
        self.assertEqual(model.snapshot(), state)
    def test_resource_bounds(self):
        e = fixture().envelope()
        e['database']['records'] *= 65
        with self.assertRaises(v.Rejection) as error: v.validate(e, SCHEMAS)
        self.assertEqual(error.exception.code, 'record-count')
        e = fixture('binding.use').envelope()
        e['request']['purpose'] = 'x' * 65537
        with self.assertRaises(v.Rejection): v.validate(e, SCHEMAS)
    def test_finite_multiple_surfaces_preserve_each_governance_binding(self):
        b = fixture()
        surface = copy.deepcopy(b.cap.request['surface'])
        surface['profile'] = b.cap.add('profile', v.cap.profile_id(surface['port_revision']['id'], 'second'),
            dict(port_revision=surface['port_revision'], local_name='second', semantics=ext('profile-semantics', 'second')))
        cl = b.cap.add('classification', 'second-classification', dict(issuer='BP02', surface=surface, category='experimental',
            reason='second fixture', consumers=[ext('actor', 'consumer')], risk='synthetic', review_trigger='drift'))
        scope_binding = b.cap.add('scope-binding', 'second-binding', dict(issuer='BP02', surface=surface, scope=b.cap.ref('scope', 'surface-scope')))
        def include(p):
            p['surfaces'].append(dict(surface=surface, classification=cl, binding=scope_binding))
            p['surfaces'].sort(key=v.common.canonical_json)
        b.edit('provider-binding', include)
        self.assertTrue(v.validate(b.envelope(), SCHEMAS)['fixture_conformant'])
        b.cap.current.remove(cl)
        self.reject(b, 'stale-reference')
    def test_external_alias_or_equal_integration_does_not_merge_service_identity(self):
        b = fixture()
        first = b.ref('external-provider-service')
        other = b.entity('external-provider-service', 'different-service', dict(scope=b.cap.ref('scope', 'namespace-scope'),
            integration=ext('integration'), observations=[ext('protected-provider-observation', 'service-private')]))
        self.assertNotEqual(first, other)
        self.assertTrue(v.validate(b.envelope(), SCHEMAS)['fixture_conformant'])
        b.current.remove(first)
        self.reject(b, 'stale-reference')
    def test_native_and_lifecycle_issuers_are_typed(self):
        for kind in ['provider-definition', 'external-provider-service', 'provider-binding', 'lifecycle']:
            self.reject(fixture('binding.use').edit(kind, lambda p: p.update(issuer='BP04')))
        self.reject(fixture('binding.use').edit('lifecycle', lambda p: p.update(disposition='active')))
    def test_provider_current_cut_cannot_import_capability_current_rows(self):
        b = fixture()
        b.current.append(b.cap.ref('scope', 'surface-scope'))
        self.reject(b, 'provider-current-domain')
    def test_aggregate_size_is_bounded_before_proof_or_model_use(self):
        e = fixture().envelope()
        payload = copy.deepcopy(e['database']['records'][1]['payload'])
        payload['observations'] = [ext('protected-provider-observation', 'observation-' + str(i)) for i in range(64)]
        e['database']['records'] += [c.record('external-provider-service', 'extra-' + str(i), payload) for i in range(50)]
        with self.assertRaises(v.Rejection) as error:
            v.validate(e, SCHEMAS)
        self.assertEqual(error.exception.code, 'envelope-size')
    def test_old_provider_envelope_cannot_bypass_newer_checkpoint_model_head(self):
        b, model = composed()
        old = b.request['checkpoint_request']['subject']
        base.issue(b.cap, 'resolvability', 'revoke-resolution', old, 'denied')
        b.cap.request['context'].update(provider=b.ref('provider-binding'), lifecycle=b.ref('lifecycle'))
        revoked = model.apply(b.cap.envelope({'checkpoint-policy': 'refuse'}))
        self.assertEqual(revoked['head']['revision'], '2')
        self.reject(b, 'checkpoint-current', model=model)
    def test_changed_binding_requires_a_new_exact_source_decision(self):
        for reuse in [True, False]:
            b = fixture('binding.use')
            old_binding, old_lifecycle = b.ref('provider-binding'), b.ref('lifecycle')
            payload = copy.deepcopy(next(r['payload'] for r in b.records if r['ref'] == old_binding))
            payload['configurations'] = [ext('configuration', 'new')]
            new_binding = b.add('provider-binding', old_binding['id'], payload, '2')
            projection = copy.deepcopy(next(r['payload'] for r in b.records if r['ref'] == old_lifecycle))
            projection.update(previous=old_lifecycle, binding=new_binding,
                current_inputs=v.Database(b.database(), b.capability(), SCHEMAS).closure(new_binding))
            if not reuse:
                projection['source_decision'] = ext('provider-lifecycle-decision', 'new-binding-decision')
            b.request.update(subject=new_binding, lifecycle=b.add('lifecycle', old_lifecycle['id'], projection, '2'))
            if reuse:
                self.reject(b, 'lifecycle-source-reuse')
            else:
                self.assertTrue(v.validate(b.envelope(), SCHEMAS)['binding_use_conformant'])
    def test_source_decision_cannot_change_disposition_or_purpose(self):
        for change in ['disposition', 'purpose']:
            b = fixture('binding.use')
            original = copy.deepcopy(b.records[-1]['payload'])
            if change == 'disposition':
                advance_lifecycle(b, 'refuse')
                b.edit('lifecycle', lambda p: p.update(source_decision=original['source_decision']))
            else:
                original['purpose'] = 'different-purpose'
                b.request.update(purpose=original['purpose'], lifecycle=b.add('lifecycle', v.lifecycle_id(original), original))
            self.reject(b, 'lifecycle-source-reuse')
    def test_unselected_current_provider_assertion_cannot_hide_conflict(self):
        for change in ['refuse', 'unknown', 'permit', 'different-inputs']:
            b = fixture('binding.use')
            e = b.envelope()
            original = next(r for r in e['database']['records'] if r['ref'] in e['proofs'] and r['payload']['role'] == 'lifecycle')
            p = copy.deepcopy(original['payload'])
            if change == 'different-inputs': p['inputs_digest'] = c.digest('other-inputs')
            else: p['outcome'] = change
            extra = c.record('predicate', 'conflicting-current-provider', p)
            e['database']['records'].append(extra)
            e['database']['current'].append(extra['ref'])
            with self.assertRaises(v.Rejection) as error: v.validate(e, SCHEMAS)
            self.assertEqual(error.exception.code, 'ambiguous-predicate')
    def test_nested_capability_current_assertion_cannot_hide_conflict(self):
        for stage in ['resolvability', 'dispatchability']:
            b, model = composed(stage)
            original = next(r for r in b.cap_data['records'] if r['ref'] == b.cap_proofs[0])
            p = copy.deepcopy(original['payload'])
            p['outcome'] = 'refuse'
            extra = c.record('predicate', 'conflicting-current-capability', p)
            b.cap_data['records'].append(extra)
            b.cap_data['current'].append(extra['ref'])
            before = model.snapshot()
            self.reject(b, 'ambiguous-predicate', model=model)
            self.assertEqual(model.snapshot(), before)
    def test_noncurrent_or_unrelated_assertions_do_not_replace_selected_current(self):
        for unrelated in [True, False]:
            b = fixture('binding.use')
            e = b.envelope()
            original = next(r for r in e['database']['records'] if r['ref'] == e['proofs'][0])
            p = copy.deepcopy(original['payload'])
            p['outcome'] = 'refuse'
            if unrelated: p['request_digest'] = c.digest('separate-request')
            extra = c.record('predicate', 'unselected-provider', p)
            e['database']['records'].append(extra)
            if unrelated: e['database']['current'].append(extra['ref'])
            self.assertTrue(v.validate(e, SCHEMAS)['binding_use_conformant'])
    def test_manifest(self):
        self.assertEqual(run_cases()['cases'], 6)


def run_cases():
    data = v.common.read_json(v.ROOT / 'fixtures/cases.json')
    count = 0
    for case in data['cases']:
        if case['operation'] == 'checkpoint.consume':
            b, model = composed(case['stage'])
        else:
            b, model = fixture(case['operation'], case.get('disposition', 'permit')), None
        if case.get('disposition') in ('refuse', 'unknown'):
            try: v.validate(b.envelope(), SCHEMAS, model)
            except v.Rejection as error: assert error.code == 'lifecycle-not-permit'
            else: raise AssertionError('lifecycle refusal was accepted')
        else:
            result = v.validate(b.envelope(), SCHEMAS, model)
            assert result['fixture_conformant'] and not any(result[key] for key in v.NO_GRANTS)
        count += 1
    return dict(cases=count, **v.NO_GRANTS)


if __name__ == '__main__':
    unittest.main()
