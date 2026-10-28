"""One genuine protective intent owner from CT98 A to guarded client observation."""
import copy
import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import validate_intent as v
import fixtures as f


class ConfigurationPreflightTests(unittest.TestCase):
    """Small unauthenticated raw inputs exercise only early rejection paths."""

    @staticmethod
    def minimal_inputs():
        lineage = f.publication.lineage()
        kinds = ('business_application', 'client_application', 'tenant', 'principal')
        second = {}; previous = None
        for kind in kinds:
            identity = f.publication.identity(kind, kind + '-two')
            node = dict(kind=kind, identity=identity)
            if previous is not None: node['parent'] = previous
            lineage['nodes'].append(node); second[kind] = identity; previous = identity
        lineage['authenticated_actors'].append(dict(kind='tenant_principal', identity=second['principal']))
        first_scope, first_actor = f.publication.scope(), f.publication.actor()
        second_scope = dict(kind='principal', **second)
        second_actor = dict(second_scope, kind='tenant_principal')
        config = dict(lineage=copy.deepcopy(lineage), scope=copy.deepcopy(first_scope),
            actor=copy.deepcopy(first_actor),
            streams=v.p.ordered([dict(id='execution', owner=v.SOURCE),
                                 dict(id='projection', owner=v.DESTINATION)]),
            routes=[dict(id='ct104.unverified-route', source='execution', destination='projection',
                         purpose='publish protective suspension', external_idempotency=None)])
        source = dict(source=dict(context=dict(source=dict(producer={},
            consumer=dict(governance={}, safety={}), inputs={}, history=[]), assembly={}, history=[]),
            parent=dict(source=dict(config=dict(scope=first_scope, actor=first_actor)),
                        authority_source={}, inputs={}, history=[]),
            workspace={}, resource=dict(config=dict(lineage=lineage)), inputs={}, history=[]),
            inputs={}, history=[{}])
        return source, config, second_scope, second_actor

    def test_native_valid_config_and_malformed_raw_reject_before_source(self):
        source, config, second_scope, second_actor = self.minimal_inputs()
        parts = v.source_parts(source)
        self.assertEqual(len(parts), 13)
        self.assertLessEqual(sum(v.b.bounded(part, v.MAX_STATE) for part in parts), v.MAX_STATE)
        self.assertIsNone(v.p.Model(copy.deepcopy(config)).head('execution'))
        for mode in ('different-principal', 'different-lineage', 'different-streams',
                     'route-direction', 'route-purpose', 'route-external'):
            with self.subTest(config=mode):
                candidate = copy.deepcopy(config)
                if mode == 'different-principal':
                    candidate['scope'], candidate['actor'] = second_scope, second_actor
                elif mode == 'different-lineage':
                    candidate['lineage']['namespace_owners']['business_application'].append('fixture.other')
                elif mode == 'different-streams':
                    next(row for row in candidate['streams'] if row['id'] == 'projection')['owner'] = 'BP01-OtherProjection'
                elif mode == 'route-direction':
                    candidate['routes'][0].update(source='projection', destination='execution')
                elif mode == 'route-purpose':
                    candidate['routes'][0]['purpose'] = 'foreign purpose'
                else:
                    candidate['routes'][0]['external_idempotency'] = f.publication.ext(
                        'external-idempotency-contract', 'foreign')
                self.assertIsNone(v.p.Model(copy.deepcopy(candidate)).head('execution'))
                expected = ('intent-scope-actor' if mode in ('different-principal', 'different-lineage')
                            else 'intent-streams' if mode == 'different-streams' else 'intent-route')
                with patch.object(v.v, 'Model', side_effect=AssertionError('CT98 replay before rejection')) as replay:
                    with self.assertRaises(v.ERRORS) as caught:
                        v.Model(source, candidate, v.contract_inputs())
                self.assertEqual(caught.exception.code, expected)
                replay.assert_not_called()
        for mode in ('parent-config-missing', 'parent-config-list', 'parent-scope-missing',
                     'parent-actor-missing', 'resource-config-missing', 'resource-config-list',
                     'resource-lineage-missing'):
            with self.subTest(raw=mode):
                candidate = copy.deepcopy(source)
                parent = candidate['source']['parent']['source']
                resource = candidate['source']['resource']
                if mode == 'parent-config-missing': parent.pop('config')
                elif mode == 'parent-config-list': parent['config'] = []
                elif mode == 'parent-scope-missing': parent['config'].pop('scope')
                elif mode == 'parent-actor-missing': parent['config'].pop('actor')
                elif mode == 'resource-config-missing': resource.pop('config')
                elif mode == 'resource-config-list': resource['config'] = []
                else: resource['config'].pop('lineage')
                self.assertEqual(len(v.source_parts(candidate)), 13)
                with patch.object(v.v, 'Model', side_effect=AssertionError('CT98 replay before rejection')) as replay:
                    with self.assertRaises(v.ERRORS) as caught:
                        v.Model(candidate, config, v.contract_inputs())
                self.assertEqual(caught.exception.code, 'intent-source-profile')
                replay.assert_not_called()
        class NeverCopy:
            def __deepcopy__(self, memo):
                raise AssertionError('unbounded raw copied before rejection')
        for mode in ('primitive-before-copy', 'cycle', 'depth', 'expanded'):
            with self.subTest(bound=mode):
                candidate = copy.deepcopy(source)
                if mode == 'primitive-before-copy': candidate['source']['workspace'] = NeverCopy()
                elif mode == 'cycle':
                    cycle = []; cycle.append(cycle); candidate['source']['workspace'] = cycle
                elif mode == 'depth':
                    deep = None
                    for _ in range(55): deep = [deep]
                    candidate['source']['workspace'] = deep
                else:
                    candidate['source']['workspace'] = ['x' * 262144] * 70
                with patch.object(v.v, 'Model', side_effect=AssertionError('CT98 replay before bounds')) as replay:
                    with self.assertRaises(v.ERRORS):
                        v.Model(candidate, config, v.contract_inputs())
                replay.assert_not_called()

    def test_restore_journal_preflight_rejects_before_source_for_model_and_resolve(self):
        source, config, _, _ = self.minimal_inputs()
        self.assertIsNone(v.p.Model(copy.deepcopy(config)).head('execution'))
        builder = f.publication.Builder(config)
        valid = builder.envelope('commit', stream='execution',
                                 route=config['routes'][0]['id'], expected=None)
        builder.m.schemas.check(valid)  # A native-valid prefix, not an authenticated CT98 source.

        class NeverCopy:
            def __deepcopy__(self, memo):
                raise AssertionError('journal copied before primitive rejection')

        cycle = []; cycle.append(cycle)
        deep = None
        for _ in range(55): deep = [deep]
        too_large = copy.deepcopy(valid); too_large['request']['value'] = 'x' * 66000
        self.assertLess(v.b.bounded(too_large), v.b.MAX_EVENT_BYTES)
        with self.assertRaises(v.ERRORS):
            builder.m.schemas.check(too_large)  # CT01's original 64 KiB primitive limit.
        malformed = copy.deepcopy(valid); malformed['request']['operation'] = 'foreign'
        with self.assertRaises(v.ERRORS):
            builder.m.schemas.check(malformed)
        incomplete = {'request': copy.deepcopy(valid['request'])}
        with self.assertRaises(v.ERRORS):
            builder.m.schemas.check(incomplete)

        cases = dict(outer_type={}, outer_count=[valid] * 18, primitive=[{1, 2}],
                     copy_bomb=[NeverCopy()], cycle=[cycle], depth=[deep],
                     string_limit=['x' * (v.b.MAX_STRING + 1)],
                     nodes=[[None] * (v.b.MAX_NODES + 1)],
                     expanded=[['x' * v.b.MAX_STRING] * 9],
                     native_64k=[too_large], envelope_shape=[incomplete],
                     envelope_schema=[malformed], later_schema=[valid, malformed],
                     later_primitive=[valid, NeverCopy()])
        wrapper_codes = dict(primitive=('composite-json-type', 0),
                             copy_bomb=('composite-json-type', 0),
                             cycle=('composite-cycle', 0),
                             depth=('composite-structure-limit', 0),
                             string_limit=('composite-string-limit', 0),
                             nodes=('composite-structure-limit', 0),
                             expanded=('composite-byte-limit', 0),
                             later_primitive=('composite-json-type', 1))
        for name, history in cases.items():
            if name in wrapper_codes:
                code, position = wrapper_codes[name]
                with self.assertRaises(v.ERRORS) as bounded:
                    v.b.bounded(history[position])
                self.assertEqual(bounded.exception.code, code)
            for entry in ('Model', 'resolve'):
                with self.subTest(case=name, entry=entry):
                    raw = dict(source=source, config=config, inputs=v.contract_inputs(), history=history)
                    with patch.object(v.v, 'Model',
                                      side_effect=AssertionError('CT98 replay before journal preflight')) as replay:
                        def construct():
                            if entry == 'Model': v.Model(**raw)
                            else: v.resolve(raw, v.contract_inputs())
                        if name in wrapper_codes:
                            with patch.object(v.p, 'Model',
                                              side_effect=AssertionError('native config before wrapper bound')) as native:
                                with self.assertRaises(v.ERRORS) as caught:
                                    construct()
                            native.assert_not_called()
                            self.assertEqual(caught.exception.code, wrapper_codes[name][0])
                        else:
                            with self.assertRaises(v.ERRORS) as caught:
                                construct()
                    if name.startswith('outer_'):
                        self.assertEqual(caught.exception.code, 'intent-history-limit')
                    replay.assert_not_called()


class ProtectiveIntentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cached = f.fixture()  # One full CT98 A and one native lifecycle.

    def case(self, stage='consumed'):
        return v.clone(self.cached['models'][stage])

    def rejected(self, model, envelope, code=None, read=False):
        before = model.snapshot()
        with self.assertRaises(v.ERRORS) as caught:
            if read:
                model.reconnect(envelope)
            else:
                model.apply(envelope)
        if code is not None:
            self.assertEqual(caught.exception.code, code)
        self.assertEqual(model.snapshot(), before)

    @staticmethod
    def raw_parts(source):
        # Thirteen complete primitive CT98 inputs, independently enumerated.
        raw = source['source']; context = raw['context']; origin = context['source']
        parent = raw['parent']
        return [origin['producer'], origin['consumer']['governance'],
                origin['consumer']['safety'],
                dict(inputs=origin['inputs'], initial=origin['history'],
                     assembly=context['assembly'], history=context['history']),
                parent['source'], parent['authority_source'],
                dict(inputs=parent['inputs'], history=parent['history']),
                raw['workspace'], raw['resource'], raw['inputs'], raw['history'],
                source['inputs'], source['history']]

    @staticmethod
    def proof_edit(envelope, position, fields=None, identity=None):
        result = copy.deepcopy(envelope); records = result['database']['records']; refs = []
        for index, old in enumerate(records[3:]):
            body = copy.deepcopy(old['payload']); body['upstream'] = copy.deepcopy(refs)
            if index == position:
                body.update(copy.deepcopy(fields or {}))
            name = identity if index == position and identity is not None else old['ref']['id']
            row = v.c.record('predicate', name, body, old['ref']['revision'])
            records[3 + index] = row; refs.append(row['ref'])
        result['database']['current'] = result['database']['current'][:2] + copy.deepcopy(refs)
        result['proofs'] = refs
        return result

    def test_genuine_lifecycle_reconstructs_source_once(self):
        raw = self.case('initial').bootstrap(); source = copy.deepcopy(raw['source'])
        reconstructions, operations = [], []
        original_init, native_apply = v.v.Model.__init__, v.p.Model.apply
        def observe_source(owner, *args, **kwargs):
            reconstructions.append(1)
            return original_init(owner, *args, **kwargs)
        def observe_native(owner, envelope, fail_at=None):
            operations.append(envelope['request']['operation'])
            return native_apply(owner, envelope, fail_at=fail_at)
        with patch.object(v.v.Model, '__init__', observe_source), patch.object(v.p.Model, 'apply', observe_native):
            model = v.Model(**raw)
            commit = f.event(model); committed = model.apply(commit)
            publish = f.event(model, 'publish'); sent = model.apply(publish)
            ack = f.event(model, 'ack', attempt=sent['native']['attempt']); known = model.apply(ack)
            receive = f.event(model, 'receive'); received = model.apply(receive)
            consume = f.event(model, 'consume', attempt=received['native']['attempt'])
            final = model.apply(consume)
            view = model.view(); observed = model.reconnect(f.read_envelope(model))
        self.assertEqual(reconstructions, [1])
        self.assertEqual(operations, ['commit', 'publish', 'ack', 'receive', 'consume'])
        self.assertEqual(model.history(), [commit, publish, ack, receive, consume])
        self.assertEqual(model._source, source)
        self.assertEqual(len(model.snapshot()), 19)
        self.assertLessEqual(sum(v.b.bounded(part, v.MAX_STATE, owned=True)
                                 for part in model._parts()), v.MAX_STATE)
        for result in (committed, sent, known, received, final):
            self.assertFalse(result['historical_replay'])
            self.assertFalse(any(result['grants'].values()))
            self.assertFalse(any(result['native'][key] for key in v.p.NO_GRANTS))
        self.assertEqual(observed['progress'], view['database']['records'][0])
        self.assertEqual(observed['events'], [view['database']['records'][1]])
        self.assertEqual(observed['snapshot'], view['database']['records'][2])
        self.assertTrue(observed['gap_detected'])
        self.assertFalse(any(observed['grants'].values()))

    def test_independent_raw_material_payload_and_commitment(self):
        model = self.case('initial'); source = model.bootstrap()['source']
        parts = self.raw_parts(source)
        self.assertEqual(len(parts), 13)
        self.assertEqual(model._parts()[:13], parts)
        native = v.v.Model(**copy.deepcopy(source))
        state = native.execution(); protection = next(iter(native._mappings.values()))
        cfg = source['source']['parent']['source']['config']
        ref = state['current']['run:' + cfg['parent']]
        row = next(item for item in state['history'] if item['ref'] == ref)
        intent = next(item for item in state['publications'] if item['source'] == ref)
        material = dict(profile=v.VERSION, inputs=v.contract_inputs(), native=row,
                        intent=intent, protection=protection,
                        source_basis=[v.b.journal_digest(part) for part in parts])
        self.assertEqual(model._material, material)
        self.assertEqual(row['payload']['publication'], intent['intent'])
        self.assertEqual(row['payload']['decision'], protection['decision'])
        self.assertEqual(row['payload']['inputs'].count(protection['proof']), 1)
        self.assertEqual(intent['transaction'], source['history'][0]['transition']
                         ['execution']['request']['idempotency'])
        body = dict(profile=v.VERSION,
                    source=dict(ref=ref, canonical_digest=v.b.journal_digest(row),
                                byte_length=len(v.c.common.rfc8785.dumps(row))),
                    intent=intent, protection=protection['proof'],
                    mapping_digest=v.b.journal_digest(protection),
                    source_basis_digest=v.b.journal_digest(material['source_basis']),
                    inputs_digest=v.b.journal_digest(material['inputs']))
        encoded = v.p.common.canonical_json(body)
        self.assertEqual(v.payload(material), body)
        self.assertLessEqual(len(encoded), 4096)
        request = model.prepare()
        self.assertEqual(request, dict(operation='commit', issuer=v.SOURCE,
            stream='execution', route='ct103.route:' + v.c.digest([ref['kind'], ref['id']]),
            expected=None, value=v.b.journal_digest(material), content_hex=encoded.hex(),
            idempotency='ct103.intent:' + v.b.journal_digest([v.VERSION, material])))
        request['value'] = 'caller-changed'
        self.assertEqual(model.prepare()['value'], v.b.journal_digest(material))
        committed = model.apply(f.event(model)); out = model._publication.resolve(committed['native']['outbox'], 'outbox')
        self.assertEqual((out['content_hex'], out['byte_length'], out['payload_digest']),
                         (encoded.hex(), len(encoded), 'sha256:' + hashlib.sha256(encoded).hexdigest()))
        self.assertEqual(model._mapping['payload_digest'], out['payload_digest'])

    def test_three_transactions_and_atomic_native_commit_final(self):
        model = self.case(); mapping = model._mapping; final = model._final
        out = model._publication.resolve(mapping['outbox'], 'outbox')
        source_state = model._publication.resolve(mapping['state'], 'owner-state')
        receipt = model._publication.resolve(final['receipt'], 'inbox-receipt')
        destination = model._publication.resolve(final['state'], 'owner-state')
        mark = model._publication.resolve(final['watermark'], 'source-watermark')
        self.assertEqual(model._publication.head('execution'), mapping['state'])
        self.assertEqual(model._publication.head('projection'), final['state'])
        self.assertEqual(model._publication.watermark(out['route']), final['watermark'])
        self.assertEqual((out['source_fact'], out['source_transaction'], out['sequence']),
                         (mapping['state'], source_state['transaction'], 1))
        self.assertEqual((out['source'], out['destination'], out['purpose']),
                         ('execution', 'projection', 'publish protective suspension'))
        self.assertEqual((receipt['entry'], receipt['successor'], receipt['watermark'], receipt['outbox']),
                         (mapping['outbox'], final['state'], final['watermark'], None))
        self.assertEqual((destination['cause'], destination['previous'], destination['value']),
                         (mapping['outbox'], None, model.prepare('consume')['value']))
        self.assertEqual((mark['entry'], mark['successor'], mark['sequence'], mark['previous']),
                         (mapping['outbox'], final['state'], 1, None))
        self.assertEqual(receipt['transaction'], destination['transaction'])
        self.assertEqual(destination['transaction'], mark['transaction'])
        self.assertEqual(receipt['transaction'], final['transaction'])
        self.assertEqual(len({model._material['native']['payload']['idempotency'],
                              mapping['transaction'], final['transaction']}), 3)
        self.assertEqual(len([row for row in model._publication.records()
                              if row['ref']['kind'] == 'inbox-receipt']), 1)
        self.assertEqual(model.history(), model._publication.history())
        self.assertEqual([row['request']['operation'] for row in model.history()],
                         ['commit', 'publish', 'ack', 'receive', 'consume'])

    def test_all_native_guards_remain_independent(self):
        stages = [('initial', 'commit'), ('mapped', 'publish'), ('attempted', 'ack'),
                  ('published', 'receive'), ('received', 'consume'),
                  ('received', 'ack'), ('consumed', 'ack')]
        for stage, operation in stages:
            with self.subTest(stage=stage):
                model = self.case(stage)
                fields = ({'attempt': model.knowledge()['publication_attempts'][0]} if operation == 'ack'
                          else {'attempt': model.knowledge()['inbox_attempts'][0]} if operation == 'consume'
                          else {})
                for role, edit, code in [
                    ('authorization', {'outcome': 'denied'}, 'guard-negative-or-unbound'),
                    ('handling', {'state': 'revoked'}, 'guard-negative-or-unbound'),
                    ('lease', {'outcome': 'unknown'}, 'guard-negative-or-unbound')]:
                    bad = f.event(model, operation, guard_edits={role: edit}, **fields)
                    if operation == 'ack' and stage in ('received', 'consumed'):
                        model._publication.schemas.check(bad)
                    self.rejected(model, bad, code)
                expired = f.event(model, operation,
                    guard_edits={'authorization': {'expires_at': 101}}, **fields)
                if operation == 'ack' and stage in ('received', 'consumed'):
                    model._publication.schemas.check(expired)
                self.rejected(model, expired, 'guard-expired')
                if operation in ('publish', 'ack', 'consume'):
                    stale_fence = f.event(model, operation,
                        guard_edits={'lease': {'token': 'foreign-token'}}, **fields)
                    if operation == 'ack' and stage in ('received', 'consumed'):
                        model._publication.schemas.check(stale_fence)
                    self.rejected(model, stale_fence, 'fence-rebind')
        model = self.case('initial'); event = f.event(model)
        lease = next(row for row in event['database']['records'] if row['payload']['role'] == 'lease')
        event['database']['records'].append(v.c.record(
            'guard', lease['ref']['id'], dict(lease['payload'], token='different-token'), '2'))
        self.rejected(model, event, 'fence-rebind')
        stale = f.event(model); stale['database']['current'] = [ref for ref in stale['database']['current']
            if ref['id'] != v.p.guard_id(model._publication.config_digest, 'execution', 'handling')]
        self.rejected(model, stale, 'guard-stale')

    def test_transport_ack_and_delivery_observations_remain_independent(self):
        for field, wrong in [('source', 'foreign'), ('destination', 'foreign'),
                             ('purpose', 'foreign'), ('payload_digest', 'sha256:' + '0' * 64),
                             ('byte_length', 999), ('generation', 2), ('token', 'foreign')]:
            with self.subTest(stage='publish', field=field):
                model = self.case('mapped')
                bad = f.event(model, 'publish',
                    observation_edit=f.publication.observation_fields(**{field: wrong}))
                self.rejected(model, bad, 'observation-binding')
        model = self.case('mapped')
        self.rejected(model, f.event(model, 'publish',
            observation_edit=f.publication.observation_fields(start=104, end=103)),
            'observation-interval')
        attempted = self.case('attempted'); attempt = attempted.knowledge()['publication_attempts'][0]
        self.rejected(attempted, f.event(attempted, 'ack', attempt=attempt,
            observation_edit=f.publication.observation_fields(
                attempt=f.publication.ext('publication-attempt', 'foreign'))), 'observation-binding')
        self.rejected(attempted, f.event(attempted, 'ack', attempt=attempt,
            observation_edit=f.publication.observation_fields(start=0, end=0)), 'ack-before-attempt')
        late = self.case('consumed'); late_attempt = late.knowledge()['publication_attempts'][0]
        for edit, code in [({'attempt': f.publication.ext('publication-attempt', 'foreign')}, 'observation-binding'),
                           ({'start': 0, 'end': 0}, 'ack-before-attempt')]:
            with self.subTest(stage='late-ack', edit=edit):
                bad = f.event(late, 'ack', attempt=late_attempt,
                    observation_edit=f.publication.observation_fields(**edit))
                late._publication.schemas.check(bad)
                self.rejected(late, bad, code)
        for edit, code in [({'consumer': 'foreign'}, 'observation-binding'),
                           ({'source': 'foreign'}, 'observation-binding'),
                           ({'payload_digest': 'sha256:' + '0' * 64}, 'observation-binding'),
                           ({'byte_length': 999}, 'observation-binding'),
                           ({'start': 104, 'end': 103}, 'observation-interval')]:
            with self.subTest(stage='receive', edit=edit):
                published = self.case('published')
                bad = f.event(published, 'receive',
                    observation_edit=f.publication.observation_fields(**edit))
                self.rejected(published, bad, code)

    def test_unknown_conflicting_ack_and_no_blind_retry(self):
        model = self.case('mapped')
        first = model.apply(f.event(model, 'publish'))['native']['attempt']
        self.assertEqual(model.knowledge()['publication'], 'unknown')
        self.rejected(model, f.event(model, 'publish'), 'unsafe-publication-retry')
        unknown = model.apply(f.event(model, 'ack', attempt=first,
            observation_edit=f.publication.observation_fields(result='unknown')))
        self.assertEqual(unknown['native']['knowledge'], 'unknown')
        succeeded = model.apply(f.event(model, 'ack', attempt=first))
        self.assertEqual(succeeded['native']['knowledge'], 'succeeded')
        conflicting = model.apply(f.event(model, 'ack', attempt=first,
            observation_edit=f.publication.observation_fields(result='failed')))
        self.assertEqual(conflicting['native']['knowledge'], 'unknown')
        self.assertEqual(model.knowledge()['publication'], 'unknown')
        self.assertEqual(len(model.knowledge()['publication_receipts']), 3)
        other = self.case('mapped')
        not_sent = other.apply(f.event(other, 'publish',
            observation_edit=f.publication.observation_fields(disposition='not_dispatched')))['native']['attempt']
        second = other.apply(f.event(other, 'publish'))['native']['attempt']
        self.assertNotEqual(not_sent, second)
        self.rejected(other, f.event(other, 'publish'), 'unsafe-publication-retry')
        self.rejected(other, f.event(other, 'ack', attempt=not_sent), 'contradictory-ack')
        other.apply(f.event(other, 'ack', attempt=not_sent,
            observation_edit=f.publication.observation_fields(result='failed')))
        self.assertEqual(other.apply(f.event(other, 'ack', attempt=second))['native']['knowledge'], 'unknown')

    def test_actual_source_and_config_profiles_reject_backfill(self):
        original = self.case('initial').bootstrap()
        for mode in ('missing-A', 'native-B', 'foreign-request', 'reordered-source', 'input-drift'):
            with self.subTest(mode=mode):
                raw = copy.deepcopy(original)
                if mode == 'missing-A':
                    raw['source']['history'] = []
                elif mode == 'native-B':
                    decision = raw['source']['history'][0]['transition']['execution']['decision']
                    decision['disposition'] = 'refuse'
                    decision['ref']['digest'] = v.v.e.digest({k: x for k, x in decision.items() if k != 'ref'})
                elif mode == 'foreign-request':
                    raw['source']['history'][0]['transition']['execution']['request']['run'] = 'other'
                elif mode == 'reordered-source':
                    raw['source']['source']['history'].reverse()
                else:
                    raw['source']['inputs']['digest'] = 'sha256:' + '0' * 64
                if mode in ('missing-A', 'native-B'):
                    native = v.v.Model(**copy.deepcopy(raw['source']))
                    cfg = raw['source']['source']['parent']['source']['config']
                    self.assertEqual(native.execution()['runs'][cfg['parent']]['phase'], 'waiting')
                    self.assertEqual(native._mappings, {})
                if mode == 'native-B':
                    calls = []; actual_init = v.v.Model.__init__
                    def observed_source(owner, *args, **kwargs):
                        calls.append(1)
                        return actual_init(owner, *args, **kwargs)
                    with patch.object(v.v.Model, '__init__', observed_source):
                        with self.assertRaises(v.ERRORS) as caught:
                            v.Model(**raw)
                    self.assertEqual(calls, [1])
                else:
                    with self.assertRaises(v.ERRORS) as caught:
                        v.Model(**raw)
                if mode in ('missing-A', 'native-B'):
                    self.assertEqual(caught.exception.code,
                        'intent-single-protection-event' if mode == 'missing-A'
                        else 'protection-source-A-required')
        for field in ('scope', 'actor', 'lineage', 'streams', 'routes'):
            with self.subTest(config=field):
                raw = copy.deepcopy(original); cfg = raw['config']
                if field in ('scope', 'actor'):
                    cfg[field] = copy.deepcopy(cfg[field]); cfg[field]['kind'] = 'foreign'
                elif field == 'lineage':
                    # A valid, unused owner changes the complete lineage without changing this actor's path.
                    cfg['lineage'] = copy.deepcopy(cfg['lineage'])
                    cfg['lineage']['namespace_owners']['business_application'].append('fixture.other')
                elif field == 'streams':
                    next(stream for stream in cfg['streams'] if stream['id'] == 'projection')['owner'] = 'BP01-OtherProjection'
                else:
                    cfg['routes'][0]['purpose'] = 'foreign'
                if field in ('lineage', 'streams', 'routes'):
                    self.assertIsNone(v.p.Model(copy.deepcopy(cfg)).head('execution'))
                with patch.object(v.v, 'Model', side_effect=AssertionError('CT98 replay before rejection')) as replay:
                    with self.assertRaises(v.ERRORS) as caught:
                        v.Model(**raw)
                replay.assert_not_called()
                if field in ('streams', 'routes'):
                    self.assertEqual(caught.exception.code, {'streams': 'intent-streams', 'routes': 'intent-route'}[field])

    def test_native_valid_wrong_route_id_requires_real_ct98_replay(self):
        raw = self.case('initial').bootstrap(); config = copy.deepcopy(raw['config'])
        config['routes'][0]['id'] = 'ct104.foreign-route'
        self.assertIsNone(v.p.Model(copy.deepcopy(config)).head('execution'))
        calls = []; actual_init = v.v.Model.__init__
        def observed_source(owner, *args, **kwargs):
            calls.append(1)
            return actual_init(owner, *args, **kwargs)
        with patch.object(v.v.Model, '__init__', observed_source):
            with self.assertRaises(v.ERRORS) as caught:
                v.Model(raw['source'], config, raw['inputs'])
        self.assertEqual(caught.exception.code, 'intent-route')
        self.assertEqual(calls, [1])

    def test_schema_valid_wrong_journal_replays_real_source_once(self):
        initial = self.case('initial'); raw = initial.bootstrap()
        wrong = f.event(initial)
        wrong['request']['idempotency'] = 'ct105.invalid-commit-idempotency'
        wrong['payload_digest'] = v.c.digest(wrong['request'])
        initial._publication.schemas.check(wrong)  # Shape is valid; source binding is not.
        raw['history'] = [wrong]
        calls = []; actual_init = v.v.Model.__init__
        def observed_source(owner, *args, **kwargs):
            calls.append(1)
            return actual_init(owner, *args, **kwargs)
        with patch.object(v.v.Model, '__init__', observed_source):
            with self.assertRaises(v.ERRORS) as caught:
                v.Model(**raw)
        self.assertEqual(caught.exception.code, 'intent-source-binding')
        self.assertEqual(calls, [1])

    def test_phase_writer_identity_route_cas_and_prefix_freeze(self):
        initial = self.case('initial'); mapped = self.case('mapped')
        with self.assertRaises(v.ERRORS) as caught:
            initial.view()
        self.assertEqual(caught.exception.code, 'progress-final-required')
        with self.assertRaises(v.ERRORS) as caught:
            initial._cut()
        self.assertEqual(caught.exception.code, 'progress-final-required')
        with self.assertRaises(v.ERRORS) as caught:
            initial.reconnect(f.read_envelope(self.case('consumed')))
        self.assertEqual(caught.exception.code, 'progress-final-required')
        for field, replacement in [('idempotency', 'other-identity'), ('issuer', v.DESTINATION),
                                   ('stream', 'projection'), ('route', 'foreign-route'),
                                   ('value', 'foreign-value'), ('content_hex', '7b7d'),
                                   ('expected', f.publication.ext('owner-state', 'foreign'))]:
            with self.subTest(commit_field=field):
                owner = self.case('initial')
                code = 'intent-writer' if field == 'issuer' else 'intent-source-binding'
                bad = f.event(owner); bad['request'][field] = replacement
                self.rejected(owner, bad, code)
        self.rejected(mapped, f.event(mapped, idempotency='second-identity'), 'intent-already-mapped')
        for stage, operation in [('mapped', 'publish'), ('attempted', 'ack'),
                                 ('published', 'receive'), ('received', 'consume')]:
            with self.subTest(stage=stage, operation=operation):
                owner = self.case(stage)
                fields = ({'attempt': owner.knowledge()['publication_attempts'][0]} if operation == 'ack'
                          else {'attempt': owner.knowledge()['inbox_attempts'][0]} if operation == 'consume'
                          else {})
                self.rejected(owner, f.event(owner, operation, issuer='foreign', **fields), 'intent-writer')
        no_receipt = self.case('attempted')
        self.rejected(no_receipt, f.event(no_receipt, 'receive'), 'intent-publication-receipt-required')
        received = self.case('received')
        self.rejected(received, f.event(received, 'publish'), 'intent-publication-prefix-frozen')
        consumed = self.case('consumed')
        self.rejected(consumed, f.event(consumed, 'publish'), 'intent-publication-prefix-frozen')
        frozen_prefix, plan = received._prefix(), received.prepare('consume')
        source, mapping = received._source, received._mapping
        head = received._publication.head('execution')
        late_ack = f.event(received, 'ack', attempt=received.knowledge()['publication_attempts'][0])
        received._publication.schemas.check(late_ack)
        late_result = received.apply(late_ack)
        self.assertFalse(late_result['historical_replay'])
        self.assertEqual(late_result['native']['receipt']['kind'], 'publication-receipt')
        self.assertEqual(late_result['native']['knowledge'], 'succeeded')
        self.assertEqual((received._prefix(), received.prepare('consume')), (frozen_prefix, plan))
        self.assertEqual((received._source, received._mapping, received._publication.head('execution')),
                         (source, mapping, head))
        self.assertIsNone(received.knowledge()['final'])
        self.assertEqual(received.history()[-1], late_ack)
        for stage, operation in [('mapped', 'publish'), ('published', 'receive')]:
            owner = self.case(stage); bad = f.event(owner, operation)
            bad['request']['entry'] = f.publication.ext('outbox', 'foreign')
            self.rejected(owner, bad, 'intent-entry-binding')

    def test_fixed_consumer_plan_raw_basis_and_unknown_publication(self):
        model = self.case('published'); parts = self.raw_parts(model._source)
        out = model._publication.resolve(model._mapping['outbox'], 'outbox')
        prefix = model.history()
        value = dict(profile=v.VERSION, inputs=v.contract_inputs(), material=model._material,
                     mapping=model._mapping, outbox=out,
                     source_basis=[v.b.journal_digest(part) for part in parts],
                     publication_prefix_digest=v.b.journal_digest(prefix))
        expected = dict(expected=None, value=v.b.journal_digest(value), forward=None)
        self.assertEqual(model.prepare('consume'), expected)
        received = self.case('received'); attempt = received.knowledge()['inbox_attempts'][0]
        self.assertEqual(received.prepare('consume'), expected)
        for change in ({'value': 'caller-value'},
                       {'expected': f.publication.ext('owner-state', 'foreign')},
                       {'forward': dict(route='route-two', content_hex='7b7d')}):
            with self.subTest(change=change):
                self.rejected(received, f.event(received, 'consume', attempt=attempt, **change),
                              'intent-consumer-plan')
        self.assertIsNone(received.knowledge()['final'])
        unresolved = self.case('mapped')
        publication_attempt = unresolved.apply(f.event(unresolved, 'publish'))['native']['attempt']
        unresolved.apply(f.event(unresolved, 'ack', attempt=publication_attempt,
            observation_edit=f.publication.observation_fields(result='unknown')))
        self.assertEqual(unresolved.knowledge()['publication'], 'unknown')
        received_attempt = unresolved.apply(f.event(unresolved, 'receive'))['native']['attempt']
        final = unresolved.apply(f.event(unresolved, 'consume', attempt=received_attempt))
        self.assertFalse(final['historical_replay'])
        self.assertIsNotNone(unresolved.knowledge()['final'])
        self.assertFalse(any(unresolved.knowledge()['grants'].values()))
        old_proof = f.read_envelope(unresolved); old_cut = unresolved._cut()
        frozen_prefix, plan = unresolved._prefix(), unresolved.prepare('consume')
        source, committed_final = copy.deepcopy(unresolved._source), copy.deepcopy(unresolved._final)
        out = unresolved._publication.resolve(unresolved._mapping['outbox'], 'outbox')
        heads = (unresolved._publication.head('execution'), unresolved._publication.head('projection'),
                 unresolved._publication.watermark(out['route']))
        late_ack = f.event(unresolved, 'ack', attempt=publication_attempt)
        unresolved._publication.schemas.check(late_ack)
        settled = unresolved.apply(late_ack)
        self.assertFalse(settled['historical_replay'])
        self.assertEqual((settled['native']['knowledge'], unresolved.knowledge()['publication']),
                         ('succeeded', 'succeeded'))
        self.assertEqual((unresolved._prefix(), unresolved.prepare('consume')), (frozen_prefix, plan))
        self.assertEqual((unresolved._source, unresolved._final), (source, committed_final))
        self.assertEqual((unresolved._publication.head('execution'),
                          unresolved._publication.head('projection'),
                          unresolved._publication.watermark(out['route'])), heads)
        self.assertNotEqual(unresolved._cut()['native_history_digest'], old_cut['native_history_digest'])
        self.rejected(unresolved, old_proof, 'progress-cut-proof', read=True)
        rebound = f.read_envelope(unresolved)
        fresh = unresolved.reconnect(rebound)
        self.assertEqual(fresh['progress'], unresolved.view()['database']['records'][0])
        self.assertFalse(any(fresh['grants'].values()))
        conflicting = f.event(unresolved, 'ack', attempt=publication_attempt,
            observation_edit=f.publication.observation_fields(result='failed'))
        unresolved._publication.schemas.check(conflicting)
        conflict_result = unresolved.apply(conflicting)
        self.assertEqual((conflict_result['native']['knowledge'], unresolved.knowledge()['publication']),
                         ('unknown', 'unknown'))
        self.assertEqual((unresolved._prefix(), unresolved.prepare('consume')), (frozen_prefix, plan))
        self.assertEqual((unresolved._source, unresolved._final), (source, committed_final))
        self.assertEqual((unresolved._publication.head('execution'),
                          unresolved._publication.head('projection'),
                          unresolved._publication.watermark(out['route'])), heads)
        self.rejected(unresolved, rebound, 'progress-cut-proof', read=True)

    def test_exact_replay_late_receive_and_historical_final_query(self):
        model = self.case(); exact = model.history()[-1]; before = model.snapshot()
        replay = model.apply(copy.deepcopy(exact))
        self.assertTrue(replay['historical_replay']); self.assertIsNone(replay['native'])
        self.assertFalse(any(replay['grants'].values()))
        self.assertEqual(model.snapshot(), before)
        late = f.event(model, 'receive'); second = model.apply(late)['native']['attempt']
        self.assertNotEqual(second, model.knowledge()['inbox_attempts'][0])
        self.assertEqual(model.history()[-1], late)
        self.assertEqual(model.knowledge()['final'], self.case().knowledge()['final'])
        query = f.event(model, 'consume', attempt=second)
        committed = model.snapshot(); history = model.history(); records = model._publication.records()
        calls = []; native_apply = v.p.Model.apply
        def observed(owner, envelope, fail_at=None):
            calls.append(envelope['request']['operation'])
            return native_apply(owner, envelope, fail_at=fail_at)
        with patch.object(v.p.Model, 'apply', observed):
            result = model.apply(query)
        self.assertEqual(calls, ['consume'])
        self.assertTrue(result['historical_replay'])
        self.assertTrue(result['native']['historical'])
        self.assertEqual((result['native']['receipt'], result['native']['state'], result['native']['outbox']),
                         (model._final['receipt'], model._final['state'], None))
        self.assertFalse(any(result['grants'].values()))
        self.assertEqual((model.snapshot(), model.history(), model._publication.records()),
                         (committed, history, records))
        self.rejected(model, f.event(model, 'consume', attempt=second, value='foreign-plan'),
                      'intent-consumer-plan')
        conflict = copy.deepcopy(late); conflict['request']['now'] += 1
        self.rejected(model, conflict, 'intent-idempotency-conflict')

    def test_full_restore_valid_prefix_and_corrupt_raw_journals(self):
        model = self.case()
        late_ack = f.event(model, 'ack', attempt=model.knowledge()['publication_attempts'][0])
        model._publication.schemas.check(late_ack)
        model.apply(late_ack)
        raw = model.bootstrap(); expected = model.snapshot()
        self.assertEqual(v.Model(**copy.deepcopy(raw)).snapshot(), expected)
        historical = v.resolve(raw, v.contract_inputs())
        self.assertEqual(historical, model.knowledge())
        self.assertTrue(historical['historical_protocol_snapshot'])
        self.assertIsNone(historical['source_bundle']); self.assertIsNone(historical['client_observation'])
        self.assertFalse(any(historical['grants'].values()))
        prefix = copy.deepcopy(raw); del prefix['history'][-2:]
        prefix['history'] = tuple(prefix['history'])
        pending = v.Model(**prefix)
        self.assertEqual(len(pending.knowledge()['inbox_attempts']), 1)
        self.assertIsNone(pending.knowledge()['final'])
        self.assertIsNone(pending._publication.head('projection'))
        self.assertIsNone(pending._publication.watermark(
            pending._publication.resolve(pending._mapping['outbox'], 'outbox')['route']))
        with self.assertRaises(v.ERRORS) as caught:
            pending.view()
        self.assertEqual(caught.exception.code, 'progress-final-required')
        for mode in ('duplicate', 'reordered', 'changed', 'missing-source', 'changed-source'):
            with self.subTest(mode=mode):
                damaged = copy.deepcopy(raw)
                if mode == 'duplicate':
                    damaged['history'].append(copy.deepcopy(damaged['history'][-1]))
                elif mode == 'reordered':
                    damaged['history'][1], damaged['history'][2] = damaged['history'][2], damaged['history'][1]
                elif mode == 'changed':
                    damaged['history'][0]['request']['value'] = 'foreign'
                elif mode == 'missing-source':
                    damaged['source']['history'] = []
                else:
                    damaged['source']['source']['history'].reverse()
                with self.assertRaises(v.ERRORS):
                    v.Model(**damaged)
        wrong_inputs = copy.deepcopy(raw); wrong_inputs['inputs']['digest'] = 'sha256:' + '0' * 64
        with self.assertRaises(v.ERRORS):
            v.resolve(wrong_inputs, v.contract_inputs())

    def test_before_and_after_commit_faults_for_every_phase(self):
        for stage, operation in [('initial', 'commit'), ('mapped', 'publish'),
                                 ('attempted', 'ack'), ('published', 'receive'),
                                 ('received', 'consume'), ('consumed', 'ack')]:
            with self.subTest(operation=operation):
                model = self.case(stage)
                fields = ({'attempt': model.knowledge()['publication_attempts'][0]} if operation == 'ack'
                          else {'attempt': model.knowledge()['inbox_attempts'][0]} if operation == 'consume'
                          else {})
                envelope = f.event(model, operation, **fields); before = model.snapshot()
                with self.assertRaises(v.SimulatedCrash) as caught:
                    model.apply(envelope, fail_at='before_commit')
                self.assertFalse(caught.exception.committed)
                self.assertEqual(model.snapshot(), before)
                with self.assertRaises(v.SimulatedCrash) as caught:
                    model.apply(envelope, fail_at='after_commit')
                self.assertTrue(caught.exception.committed)
                committed = model.snapshot(); self.assertEqual(len(model.history()), len(self.case(stage).history()) + 1)
                result = model.apply(copy.deepcopy(envelope))
                self.assertTrue(result['historical_replay'])
                self.assertIsNone(result['native'])
                self.assertEqual(model.snapshot(), committed)

    def test_complete_mutable_seals_and_nested_detachment(self):
        for field in ('_source', '_material', '_mapping', '_final',
                      '_presentation', '_inputs', '_sealed'):
            with self.subTest(field=field):
                model = self.case()
                if field == '_source': model._source['history'].clear()
                elif field == '_material': model._material['profile'] = 'foreign'
                elif field == '_mapping': model._mapping['outbox']['id'] = 'foreign'
                elif field == '_final': model._final['receipt']['id'] = 'foreign'
                elif field == '_presentation': model._presentation['database']['records'].clear()
                elif field == '_inputs': model._inputs['digest'] = 'sha256:' + '0' * 64
                else: model._sealed[14]['outbox']['id'] = 'foreign'
                with self.assertRaises(v.ERRORS):
                    model.knowledge()
        native_model = self.case()
        native_fields = set(native_model._publication.__dict__) - {'schemas'}
        self.assertEqual(native_fields, {'config', 'config_digest', '_streams', '_routes',
            '_records', '_heads', '_replays', '_finals', '_sequences', '_watermarks',
            '_bindings', '_observed', '_fences', '_history', '_bytes'})
        for field in sorted(native_fields):
            with self.subTest(native_field=field):
                original = getattr(native_model._publication, field)
                value = copy.deepcopy(original)
                if type(value) is dict:
                    if value: value.pop(next(iter(value)))
                    else: value['ct103.tamper'] = 'foreign'
                elif type(value) is list:
                    value.append(copy.deepcopy(value[0]) if value else {})
                elif type(value) is str: value += ':foreign'
                elif type(value) is int: value += 1
                else: self.fail('uncovered native mutable type: ' + field)
                setattr(native_model._publication, field, value)
                with self.assertRaises(v.ERRORS):
                    native_model.knowledge()
                setattr(native_model._publication, field, original)
        model = self.case(); other = v.clone(model); before = model.snapshot()
        raw = model.bootstrap(); raw['source']['history'][0]['transition']['execution']['request']['idempotency'] = 'caller'
        history = model.history(); history[0]['request']['operation'] = 'caller'
        knowledge = model.knowledge(); knowledge['mapping']['outbox']['id'] = 'caller'
        snapshot = model.snapshot(); snapshot[14]['outbox']['id'] = 'caller'
        view = model.view(); view['database']['records'][0]['payload']['phase'] = 'running'
        response = model.reconnect(f.read_envelope(model)); response['progress']['payload']['ownership'] = '999'
        self.assertFalse(response['full_run'])
        resolved = v.resolve(model.bootstrap(), v.contract_inputs()); resolved['final']['receipt']['id'] = 'caller'
        self.assertEqual(model.snapshot(), before)
        self.assertEqual(other.snapshot(), before)
        self.assertEqual(model.view()['database']['records'][0]['payload']['phase'], 'suspending')
        self.assertFalse(any(model.knowledge()['grants'].values()))
        initial = self.case('initial')
        applied = initial.apply(f.event(initial))
        peer = v.clone(initial); committed = initial.snapshot()
        applied['native']['state']['id'] = 'caller-state'
        applied['native']['outbox']['id'] = 'caller-outbox'
        self.assertEqual(initial.snapshot(), committed)
        self.assertEqual(peer.snapshot(), committed)
        source_claims = v.check_source()
        for key in ('full_run', 'physical_owner_fenced', 'suspension_complete',
                    'contract_issued', 'platform_gate'):
            self.assertIs(source_claims[key], False)

    def test_primitive_aggregate_native_document_and_fresh_event_limits(self):
        model = self.case('initial'); ordinary = f.event(model)
        for mode in ('primitive', 'cycle', 'depth', 'nodes', 'expanded'):
            with self.subTest(mode=mode):
                bad = copy.deepcopy(ordinary)
                if mode == 'primitive': bad['extra'] = {1, 2}
                elif mode == 'cycle':
                    cycle = []; cycle.append(cycle); bad['extra'] = cycle
                elif mode == 'depth':
                    deep = None
                    for _ in range(55): deep = [deep]
                    bad['extra'] = deep
                elif mode == 'nodes': bad['extra'] = [None] * 100001
                else: bad['extra'] = ['x' * 200000] * 12
                self.rejected(model, bad)
        parts = model.snapshot()
        base = sum(v.b.bounded(part, v.MAX_STATE, owned=True) for part in parts)
        chunk = 'x' * 200000
        parts[18]['padding'] = [chunk] * ((v.MAX_STATE - base) // len(chunk) + 2)
        self.assertLess(v.b.bounded(parts[18], v.MAX_STATE, owned=True), v.MAX_STATE)
        with self.assertRaises(v.ERRORS) as caught:
            v.bound(parts)
        self.assertEqual(caught.exception.code, 'intent-state-limit')
        self.assertEqual(len(model._parts()), 19)
        self.assertLessEqual(len(v.p.common.canonical_json(ordinary)), 65536)
        capped = self.case('mapped')
        attempt = capped.apply(f.event(capped, 'publish'))['native']['attempt']
        for _ in range(6):
            self.assertEqual(capped.apply(f.event(capped, 'ack', attempt=attempt))
                             ['native']['knowledge'], 'succeeded')
        early_cap = v.clone(capped)
        early_cap.apply(f.event(early_cap, 'ack', attempt=attempt))
        self.assertEqual(len(early_cap.history()), 9)  # Commit plus eight publication envelopes.
        self.rejected(early_cap, f.event(early_cap, 'ack', attempt=attempt), 'intent-publication-limit')
        for _ in range(8):
            self.assertEqual(capped.apply(f.event(capped, 'receive'))['native']['attempt']['kind'],
                             'inbox-attempt')
        self.assertEqual(len(capped.history()), 16)
        self.assertEqual(len(capped.knowledge()['inbox_attempts']), 8)
        self.rejected(capped, f.event(capped, 'receive'), 'intent-inbox-limit')
        late_ack = f.event(capped, 'ack', attempt=attempt)
        capped._publication.schemas.check(late_ack)
        self.assertEqual(capped.apply(late_ack)['native']['knowledge'], 'succeeded')
        self.assertEqual(len(capped.history()), 17)
        self.rejected(capped, f.event(capped, 'ack', attempt=attempt), 'intent-publication-limit')
        self.rejected(capped, f.event(capped, 'publish'), 'intent-publication-prefix-frozen')
        self.assertLessEqual(len(capped._publication.history()), 64)
        self.assertLessEqual(sum(v.b.bounded(part, v.MAX_STATE, owned=True)
                                 for part in capped._parts()), v.MAX_STATE)

    def test_all_read_predicates_precede_gap(self):
        model = self.case(); before = model.snapshot(); roles = v.c.roles(model.view()['request'])
        self.assertEqual(len(roles), 11)
        for role, issuer in roles:
            with self.subTest(role=role, issuer=issuer):
                for outcome in ('refuse', 'unknown'):
                    envelope = f.read_envelope(model, outcomes={role: outcome})
                    v.Schemas().check(envelope)
                    self.assertEqual(envelope['request']['cursor']['sequence'], '0')
                    with patch.object(v, 'reconcile', side_effect=AssertionError('gap before proof')):
                        self.rejected(model, envelope, 'predicate-' + outcome, read=True)
        calls = []; native_proofs = v.c.proofs
        def observed(database, request, refs, dependencies):
            calls.append([ref['kind'] for ref in refs])
            return native_proofs(database, request, refs, dependencies)
        good = f.read_envelope(model)
        db = v.Database(good['database'], v.Schemas())
        self.assertTrue({v.PROGRESS, 'event', 'snapshot'} <=
                        {ref['kind'] for ref in db.closure(good['request'])})
        self.assertEqual(len(good['proofs']), 11)
        self.assertLessEqual(len(v.c.common.canonical_json(good)), 65536)
        with patch.object(v.c, 'proofs', observed):
            result = model.reconnect(good)
        self.assertEqual(calls, [['predicate'] * 11])
        self.assertTrue(result['gap_detected'])
        self.assertEqual(model.snapshot(), before)
        self.assertFalse(any(result['grants'].values()))
        view = model.view(); event = view['database']['records'][1]['ref']
        stream = view['request']['cursor']['stream']
        for sequence, anchor, gap in [('0', None, True), ('1', event, False),
                                      ('0', event, True), ('1', None, True), ('2', event, True)]:
            with self.subTest(sequence=sequence, anchor=anchor):
                cursor = dict(stream=stream, sequence=sequence, event=anchor)
                self.assertEqual(model.reconnect(f.read_envelope(model, cursor=cursor))['gap_detected'], gap)
        foreign_stream = dict(stream=f.context.ext('stream', 'foreign'), sequence='0', event=None)
        self.rejected(model, f.read_envelope(model, cursor=foreign_stream), 'cursor-stream', read=True)
        with self.assertRaises(v.ERRORS):
            f.read_envelope(model, cursor=dict(stream=stream, sequence='1',
                                                event=f.context.ext('event', 'unknown')))
        for field, wrong in [('source', f.context.ext(v.PROGRESS, 'foreign')),
                             ('stream', f.context.ext('stream', 'foreign')),
                             ('sequence', '2'), ('previous', f.context.ext('event', 'foreign')),
                             ('projection', f.context.ext('projection', 'foreign')),
                             ('retention', f.context.ext('retention', 'foreign'))]:
            with self.subTest(anchor_field=field):
                damaged = copy.deepcopy(view); rows = damaged['database']['records']
                edited = copy.deepcopy(rows[1]['payload']); edited[field] = wrong
                rows[1] = v.c.record('event', rows[1]['ref']['id'], edited, rows[1]['ref']['revision'])
                body = copy.deepcopy(rows[2]['payload']); body['last_event'] = rows[1]['ref']
                rows[2] = v.c.record('snapshot', rows[2]['ref']['id'], body, rows[2]['ref']['revision'])
                damaged['database']['current'][1] = rows[2]['ref']
                damaged['request']['snapshot'] = rows[2]['ref']
                with self.assertRaises(v.ERRORS) as caught:
                    v.reconcile(v.Database(damaged['database'], v.Schemas()), damaged['request'])
                self.assertEqual(caught.exception.code, 'progress-snapshot-anchor')
        self.assertEqual(model.snapshot(), before)

    def test_exact_read_source_current_cut_and_knowledge_refresh(self):
        model = self.case(); before = model.snapshot(); good = f.read_envelope(model)
        for field, wrong in [('actor', f.context.ext('actor', 'foreign')),
                             ('purpose', 'observe another purpose'),
                             ('events', [model.view()['database']['records'][1]['ref']]),
                             ('snapshot', f.context.ext('snapshot', 'foreign'))]:
            with self.subTest(request=field):
                bad = copy.deepcopy(good); bad['request'][field] = wrong
                self.rejected(model, bad, 'progress-request-binding', read=True)
        missing = copy.deepcopy(good); missing['database']['current'].pop(0)
        self.rejected(model, missing, 'progress-source-current', read=True)
        rows = copy.deepcopy(model.view()); original = rows['database']['records'][0]
        changed = copy.deepcopy(original['payload']); changed['ownership'] = str(int(changed['ownership']) + 1)
        rows['database']['records'][0] = v.c.record(v.PROGRESS, original['ref']['id'], changed,
                                                      original['ref']['revision'])
        rows = f.context.replace(rows, original['ref'], rows['database']['records'][0]['ref'])
        event = rows['database']['records'][1]
        rows['database']['records'][1] = v.c.record('event', event['ref']['id'], event['payload'], event['ref']['revision'])
        rows = f.context.replace(rows, event['ref'], rows['database']['records'][1]['ref'])
        snap = rows['database']['records'][2]
        rows['database']['records'][2] = v.c.record('snapshot', snap['ref']['id'], snap['payload'], snap['ref']['revision'])
        rows = f.context.replace(rows, snap['ref'], rows['database']['records'][2]['ref'])
        self.rejected(model, f.read_envelope(model, view=rows), 'progress-request-binding', read=True)
        extra = copy.deepcopy(good); progress = extra['database']['records'][0]
        extra['database']['records'].append(v.c.record(
            v.PROGRESS, progress['ref']['id'] + '/extra', copy.deepcopy(progress['payload']),
            progress['ref']['revision']))
        v.Schemas().check(extra)
        self.assertEqual((extra['request'], extra['database']['current'], extra['proofs']),
                         (good['request'], good['database']['current'], good['proofs']))
        self.rejected(model, extra, 'progress-source-bytes', read=True)
        projection = next(i for i, (role, _) in enumerate(v.c.roles(good['request'])) if role == 'projection')
        self.rejected(model, self.proof_edit(good, projection, identity='foreign-projection-cut'),
                      'progress-cut-proof', read=True)
        for role, edit, code in [('classification', {'issuer': 'BP04'}, 'progress-predicate-conflict'),
                                 ('privacy', {'request_digest': v.c.digest('foreign-request')},
                                  'progress-predicate-conflict'),
                                 ('handling', {'inputs_digest': v.c.digest('foreign-cut')},
                                  'predicate-inputs')]:
            with self.subTest(role=role):
                index = next(i for i, (name, _) in enumerate(v.c.roles(good['request'])) if name == role)
                bad = self.proof_edit(good, index, edit)
                v.Schemas().check(bad)
                self.rejected(model, bad, code, read=True)
        conflict = copy.deepcopy(good)
        authorization = next(row for row in conflict['database']['records']
                             if row['ref']['kind'] == 'predicate' and row['payload']['role'] == 'authorization')
        second = v.c.record('predicate', 'second-current-authorization', authorization['payload'])
        conflict['database']['records'].insert(3, second)
        conflict['database']['current'].insert(2, second['ref'])
        self.rejected(model, conflict, 'progress-predicate-conflict', read=True)
        self.assertEqual(model.snapshot(), before)
        old_cut = model._cut(); old_envelope = f.read_envelope(model)
        attempt = model.apply(f.event(model, 'receive'))['native']['attempt']
        self.assertEqual(attempt['kind'], 'inbox-attempt')
        self.assertNotEqual(model._cut()['native_history_digest'], old_cut['native_history_digest'])
        self.rejected(model, old_envelope, 'progress-cut-proof', read=True)
        refreshed = model.reconnect(f.read_envelope(model))
        self.assertEqual(refreshed['progress'], model.view()['database']['records'][0])
        self.assertFalse(any(refreshed['grants'].values()))


if __name__ == '__main__':
    unittest.main()
