"""Finite CT93 History issuance over the pinned CT08/59/60 owners.

The native append and each positive read are decided by their original models.
The History row is supplied only by the CT93 issuer under test.
"""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_history_cut as v

with patch.dict(sys.modules, {'validate_context_guard': v.k}):
    ct60 = v.launcher.native('context_guard_v1', 'tests/fixtures.py')


def owner_state(model):
    return {name: copy.deepcopy(value) for name, value in model.__dict__.items()
            if name != 'schemas'}


def refuse_selected(envelope, module, role):
    """Re-sign only this request's selected proof chain, never an old same-role row."""
    result = copy.deepcopy(envelope)
    selected = result['proofs']
    names = [name for name, _ in module.roles(result['request'])]
    if names.count(role) != 1:
        raise AssertionError('one exact selected proof role required')
    rows = {v.c.key(row['ref']): row for row in result['database']['records']}
    old = {v.c.key(ref) for ref in selected}
    refs, fresh = [], []
    for selected_ref, name in zip(selected, names):
        body = copy.deepcopy(rows[v.c.key(selected_ref)]['payload'])
        if name != body['role']:
            raise AssertionError('selected proof role mismatch')
        body['upstream'] = copy.deepcopy(refs)
        if name == role:
            body['outcome'] = 'refuse'
        row = v.c.record('predicate', selected_ref['id'], body,
                         selected_ref['revision'])
        refs.append(row['ref'])
        fresh.append(row)
    result['database']['records'] = [row for row in result['database']['records']
                                     if v.c.key(row['ref']) not in old] + fresh
    result['database']['current'] = [ref for ref in result['database']['current']
                                     if v.c.key(ref) not in old] + refs
    result['proofs'] = refs
    return result


def native_case():
    original = ct60.ct59._native
    produced = {}

    def empty_then_append(op, scope, actor):
        if op != 'conversation.read':
            raise AssertionError('CT93 fixture requires native conversation read')
        b = original(op, scope, actor)
        read = copy.deepcopy(b.request)
        b.records = [row for row in b.records
                     if row['ref']['kind'] in ('source', 'conversation', 'branch')]
        branch = next(row for row in b.records if row['ref']['kind'] == 'branch')
        empty = v.c.record('branch', branch['ref']['id'], dict(branch['payload'], turns=[]))
        b.records = [empty if row['ref'] == branch['ref'] else row for row in b.records]
        b.current = [row['ref'] for row in b.records]
        source = next(row for row in b.records if row['ref']['kind'] == 'source')
        seed = b.database()
        native_owner = v.k.g.v.Model(seed)
        b.request = dict(operation='conversation.append', idempotency='ct93-native-append',
                         actor=read['actor'], purpose=read['purpose'], lineage=read['lineage'],
                         identity_cut=[], conversation=read['conversation'], branch=empty['ref'],
                         turn_id='ct93-turn', messages=[dict(id='ct93-message',
                             author=source['payload']['author'], content=source['ref'])])
        append = b.envelope()
        applied = native_owner.apply(append)
        if applied['disposition'] != 'applied' or len(applied['records']) != 3:
            raise AssertionError('original CT08 append failed')
        b.accept(append, applied)
        producer = dict(seed=seed, append=append)
        proposal = v.prepare_history(producer, scope, actor)
        if proposal['append_result'] != applied:
            raise AssertionError('CT93 proposal did not replay original append')
        history = proposal['history']
        b.records.append(copy.deepcopy(history))
        b.current.append(copy.deepcopy(history['ref']))
        b.request = dict(read, idempotency='ct93-current-read', branch=applied['source'],
                         history=history['ref'])
        produced.update(producer=producer, proposal=proposal, native_owner=native_owner,
                        scope=copy.deepcopy(scope), actor=copy.deepcopy(actor),
                        read=copy.deepcopy(b.request), append_result=applied)
        return b

    with patch.object(ct60.ct59, '_native', side_effect=empty_then_append):
        builder = ct60.Builder()
    builder.governance_input['seed'] = copy.deepcopy(produced['producer']['seed'])
    builder.m = v.k.Model(builder.governance_input, builder.safety_input)
    builder._sync()
    return builder, produced


class HistoryCutTests(unittest.TestCase):
    cached = None

    @classmethod
    def setUpClass(cls):
        cls.cached = native_case()

    def case(self):
        base, produced = self.cached
        detached = copy.deepcopy({key: value for key, value in produced.items()
                                  if key != 'native_owner'})
        return base.fork(), detached, produced['native_owner']

    def model(self, b, data, producer=None, consumer=None, inputs=None, history=()):
        producer = copy.deepcopy(data['producer'] if producer is None else producer)
        consumer = copy.deepcopy(consumer if consumer is not None else dict(
            governance=b.governance_input, safety=b.safety_input))
        inputs = copy.deepcopy(inputs if inputs is not None else dict(scope=b.scope, actor=b.actor))
        return v.Model(producer, consumer, inputs, history)

    def no_grants(self, result):
        for key in v.NO_GRANTS:
            if key not in ('historical_replay', 'fixture_context_consumable',
                           'fixture_source_consumable', 'fixture_history_issued'):
                self.assertIs(result[key], False, key)

    def issued(self, b, data, **kwargs):
        model = self.model(b, data, **kwargs)
        event = model.prepare(identity='ct93-issue')
        result = model.apply(event)
        self.assertTrue(result['fixture_history_issued'], result)
        self.assertFalse(result['fixture_context_consumable'])
        self.assertFalse(result['historical_replay'])
        self.no_grants(result)
        return model, event, result

    def context_event(self, b, model, identity='ct93-consume'):
        """Issue actual CT59/27 observations, then commit them to CT93."""
        b.m = model._context()
        b._sync()
        before = len(b.m.history())
        b.observe()
        fresh = b.m.history()[before:]
        self.assertEqual([event['kind'] for event in fresh],
                         ['governance', 'observe-safety'])
        for native_event in fresh:
            result = model.apply(dict(kind='context', event=native_event))
            self.no_grants(result)
        b.m = model._context()
        b._sync()
        return dict(kind='context', event=b.event(identity=identity))

    def positive(self, b, model, identity='ct93-consume'):
        event = self.context_event(b, model, identity)
        result = model.apply(event)
        self.assertTrue(result['fixture_context_consumable'], result)
        self.assertFalse(result['fixture_history_issued'])
        self.assertFalse(result['historical_replay'])
        self.assertEqual(result['native']['disposition'], 'consumable')
        self.assertTrue(result['native']['fixture_source_consumable'])
        self.no_grants(result)
        return event, result

    def rejected(self, model, event):
        before = model.snapshot(), model.history()
        with self.assertRaises(v.ERRORS):
            model.apply(event)
        self.assertEqual((model.snapshot(), model.history()), before)

    def resolved(self, b, data, model):
        inputs = dict(scope=b.scope, actor=b.actor)
        bootstrap = dict(producer=data['producer'], consumer=dict(
            governance=b.governance_input, safety=b.safety_input),
            inputs=inputs, history=model.history())
        return v.resolve(bootstrap, inputs)

    def test_real_append_issue_and_current_native_consume(self):
        b, data, original = self.case()
        self.assertEqual([row['ref']['kind'] for row in data['append_result']['records']],
                         ['message', 'turn', 'branch'])
        model, _, issued = self.issued(b, data)
        self.assertEqual(owner_state(model._context()._governance._bp), owner_state(original))
        event, consumed = self.positive(b, model)
        self.assertEqual(event['event']['source']['envelope']['request']['history'],
                         data['proposal']['history']['ref'])
        self.assertEqual(consumed['native']['source'], data['proposal']['history']['ref'])
        self.assertEqual(issued['history'], data['proposal']['history']['ref'])

    def test_issue_records_exact_request_and_untransported_publication(self):
        b, data, _ = self.case()
        model, event, result = self.issued(b, data)
        q = event['request']
        self.assertEqual((q['scope'], q['actor'], q['purpose'], q['conversation'], q['branch']),
                         (b.scope, b.actor, data['read']['purpose'],
                          data['read']['conversation'], data['append_result']['source']))
        self.assertIsNone(q['expected'])
        self.assertEqual(result['history'], data['proposal']['history']['ref'])
        issued = model.snapshot()['issued']
        self.assertEqual(issued['history'], data['proposal']['history'])
        self.assertIn('issuance', issued)
        self.assertIn('publication_intent', issued)
        issuance, publication = issued['issuance'], issued['publication_intent']
        producer_cut = v.p.journal_digest(data['producer'])
        self.assertEqual(data['proposal']['producer_cut'], producer_cut)
        expected = dict(issuer='BP01', version='ct93.history-issuance.v1', request=q,
                        history=result['history'], producer_cut=producer_cut,
                        append=v.c.digest(data['producer']['append']['request']))
        self.assertEqual(issuance['payload'], expected)
        self.assertEqual(issuance, v.c.record('history-cut-issuance',
                         v.c.digest(['ct93.issuance-id.v1', expected]), expected))
        self.assertEqual(issued['current'], issuance['ref'])
        intent = dict(issuer='BP01', issuance=issuance['ref'], history=result['history'],
                      transported=False, durable=False)
        self.assertEqual(publication['payload'], intent)
        self.assertIs(publication['payload']['transported'], False)
        self.assertIs(publication['payload']['durable'], False)
        self.assertEqual(publication, v.c.record('history-publication-intent',
                         v.c.digest(['ct93.publication-id.v1', intent]), intent))
        self.no_grants(result)

    def test_proposal_is_detached_and_uses_original_append(self):
        b, data, _ = self.case()
        first = v.prepare_history(data['producer'], b.scope, b.actor)
        self.assertEqual(first, data['proposal'])
        first['history']['ref']['id'] = 'mutated'
        first['append_result']['records'].clear()
        self.assertEqual(v.prepare_history(data['producer'], b.scope, b.actor), data['proposal'])
        self.assertEqual(data['producer']['seed']['records'][0]['ref']['kind'], 'source')

    def test_unissued_and_prepared_history_cannot_consume(self):
        b, data, _ = self.case()
        model = self.model(b, data)
        b.observe()
        event = dict(kind='context', event=b.event())
        self.rejected(model, event)
        prepared = model.prepare(identity='prepared-only')
        self.rejected(model, event)
        self.assertEqual(model.history(), [])
        self.assertEqual(prepared['kind'], 'issue')

    def test_supplied_history_and_substituted_producer_reject(self):
        b, data, _ = self.case()
        proposal = data['proposal']
        extra = dict(data['producer'], history=proposal['history'])
        with self.assertRaises(v.ERRORS): self.model(b, data, producer=extra)
        changed = copy.deepcopy(data['producer'])
        changed['append']['database']['records'].append(copy.deepcopy(proposal['history']))
        with self.assertRaises(v.ERRORS): self.model(b, data, producer=changed)
        replaced = copy.deepcopy(data['producer'])
        rows = replaced['append']['database']['records']
        index = next(i for i, row in enumerate(rows) if row['ref']['kind'] == 'source')
        source = rows[index]
        foreign = dict(source['payload']['author'], id='another-author')
        rows[index] = v.c.record('source', source['ref']['id'],
                                 dict(source['payload'], author=foreign))
        with self.assertRaises(v.ERRORS): self.model(b, data, producer=replaced)

    def test_missing_duplicate_or_reordered_append_rejects(self):
        b, data, _ = self.case()
        for mutation in ('missing', 'duplicate', 'reorder'):
            producer = copy.deepcopy(data['producer'])
            if mutation == 'missing': del producer['append']
            elif mutation == 'duplicate': producer['append'] = [producer['append'], producer['append']]
            else: producer['append']['proofs'].reverse()
            with self.subTest(mutation=mutation), self.assertRaises(v.ERRORS):
                self.model(b, data, producer=producer)

    def test_wrong_scope_actor_purpose_branch_and_identity_reject(self):
        b, data, _ = self.case()
        model = self.model(b, data)
        for field in ('scope', 'actor', 'purpose', 'conversation', 'branch'):
            bad = copy.deepcopy(model.prepare(identity='bad-' + field))
            if field in ('scope', 'actor'):
                bad['request'][field]['principal'][-1] = 'another-principal'
            elif isinstance(bad['request'][field], dict):
                bad['request'][field]['id'] = 'different'
            else: bad['request'][field] = 'different'
            with self.subTest(field=field): self.rejected(model, bad)

    def test_issue_replay_is_history_only_and_conflict_rejects(self):
        b, data, _ = self.case()
        model, event, _ = self.issued(b, data)
        before = model.snapshot(), model.history()
        replay = model.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_history_issued'])
        self.assertFalse(replay['fixture_context_consumable'])
        self.assertIsNone(replay['native'])
        self.assertIsNone(replay['history'])
        self.assertEqual((model.snapshot(), model.history()), before)
        changed = copy.deepcopy(event); changed['request']['purpose'] = 'different'
        self.rejected(model, changed)

    def test_context_replay_does_not_refresh_current_permission(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        event, _ = self.positive(b, model)
        before = model.snapshot(), model.history()
        replay = model.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_history_issued'])
        self.assertFalse(replay['fixture_context_consumable'])
        self.assertIsNone(replay['native'])
        self.assertIsNone(replay['history'])
        self.assertEqual((model.snapshot(), model.history()), before)
        changed = copy.deepcopy(event)
        changed['event']['safety']['id'] = 'another-decision'
        self.rejected(model, changed)
        fresh = self.context_event(b, model, identity='wrong-source')
        for field in ('history', 'branch', 'actor', 'purpose'):
            bad = copy.deepcopy(fresh)
            request = bad['event']['source']['envelope']['request']
            if field == 'purpose': request[field] = 'another-purpose'
            else: request[field]['id'] = 'another-' + field
            with self.subTest(source_field=field): self.rejected(model, bad)

    def test_old_observation_cannot_requalify_current_context(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        old = self.context_event(b, model, identity='old-observation')
        self.context_event(b, model, identity='new-observation')
        result = model.apply(old)
        self.assertFalse(result['fixture_context_consumable'])
        self.assertEqual(result['native']['disposition'], 'unresolved')
        self.no_grants(result)

    def test_current_retention_unknown_blocks_read_and_survives_rebuild(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        b.governance.owner.profile = b.governance.advance(
            b.governance.owner.profile, retention='unknown')
        event = self.context_event(b, model, identity='retention-unknown')
        result = model.apply(event)
        self.assertFalse(result['fixture_context_consumable'])
        self.assertEqual(result['native']['disposition'], 'unresolved')
        self.assertEqual(result['native']['reason'], 'guarded-source-current')
        self.no_grants(result)
        rebuilt = self.resolved(b, data, model)
        self.assertTrue(rebuilt['historical_provenance'])
        self.assertTrue(rebuilt['unknown_context_assignment'])
        self.no_grants(rebuilt)

    def test_current_safety_denial_blocks_read_after_positive(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        old, _ = self.positive(b, model)
        b.safety.policy = b.safety.advance(b.safety.policy, effect='deny')
        event = self.context_event(b, model, identity='safety-denied')
        result = model.apply(event)
        self.assertFalse(result['fixture_context_consumable'])
        self.assertEqual(result['native']['disposition'], 'unresolved')
        self.no_grants(result)
        replay = model.apply(old)
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_context_consumable'])

    def test_original_native_decision_calls_occur_on_current_consume(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        event = self.context_event(b, model)
        calls = []
        safety, interpretation, context = (v.k.s.Model.apply, v.k.i.Model.apply,
                                           v.k.g.v.c.validate)

        def safety_call(owner, envelope):
            calls.append(('safety', envelope['request']['operation']))
            return safety(owner, envelope)

        def interpretation_call(owner, envelope):
            calls.append(('interpretation', envelope['request']['operation']))
            return interpretation(owner, envelope)

        def context_call(envelope, schemas=None):
            calls.append(('context', envelope['request']['operation']))
            return context(envelope, schemas)

        with patch.object(v.k.s.Model, 'apply', safety_call), \
             patch.object(v.k.i.Model, 'apply', interpretation_call), \
             patch.object(v.k.g.v.c, 'validate', context_call):
            result = model.apply(event)
        self.assertTrue(result['fixture_context_consumable'])
        self.assertIn(('safety', 'consume-safety'), calls)
        self.assertIn(('interpretation', 'consume-interpretation'), calls)
        self.assertIn(('context', 'consume'), calls)

    def test_alias_isolation_across_inputs_results_snapshot_and_history(self):
        b, data, _ = self.case()
        original = copy.deepcopy(data['producer'])
        model, event, result = self.issued(b, data)
        before = model.snapshot(), model.history()
        result['history']['id'] = 'edited-result'
        event['request']['actor']['principal'][-1] = 'edited-event'
        model.snapshot().clear()
        model.history().clear()
        self.assertEqual((model.snapshot(), model.history()), before)
        self.assertEqual(data['producer'], original)

    def test_before_commit_crash_keeps_issuer_unpublished(self):
        b, data, _ = self.case()
        model = self.model(b, data)
        event = model.prepare(identity='crash-before')
        with self.assertRaises(v.SimulatedCrash) as caught:
            model.apply(event, fail_at='before_commit')
        self.assertFalse(caught.exception.committed)
        self.assertEqual(model.history(), [])
        self.assertEqual(model.snapshot(), self.model(b, data).snapshot())

    def test_after_commit_crash_recovers_exactly_one_issuer(self):
        b, data, _ = self.case()
        model = self.model(b, data)
        event = model.prepare(identity='crash-after')
        with self.assertRaises(v.SimulatedCrash) as caught:
            model.apply(event, fail_at='after_commit')
        self.assertTrue(caught.exception.committed)
        self.assertEqual(len(model.history()), 1)
        self.assertTrue(model.apply(event)['historical_replay'])
        self.assertTrue(self.resolved(b, data, model)['historical_provenance'])

    def test_full_reconstruction_preserves_issuance_and_current_consumption(self):
        b, data, _ = self.case()
        model, _, issue = self.issued(b, data)
        self.positive(b, model)
        rebuilt = self.resolved(b, data, model)
        self.assertTrue(rebuilt['historical_provenance'])
        self.assertTrue(rebuilt['unknown_context_assignment'])
        self.assertEqual(rebuilt['history'], issue['history'])
        self.assertEqual(rebuilt['producer_cut'], data['proposal']['producer_cut'])
        self.no_grants(rebuilt)

    def test_reconstruction_rejects_omitted_or_changed_history_journal(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        inputs = dict(scope=b.scope, actor=b.actor)
        bootstrap = dict(producer=data['producer'], consumer=dict(
            governance=b.governance_input, safety=b.safety_input),
            inputs=inputs, history=model.history())
        self.assertTrue(v.resolve(bootstrap, inputs)['historical_provenance'])
        bad = copy.deepcopy(bootstrap)
        bad['history'][0]['request']['purpose'] = 'substituted'
        with self.assertRaises(v.ERRORS): v.resolve(bad, inputs)
        with self.assertRaises(v.ERRORS): v.resolve(bootstrap, dict(inputs, actor={}))

    def test_unissued_reconstruction_rejects_missing_provenance(self):
        b, data, _ = self.case()
        model = self.model(b, data)
        with self.assertRaises(v.ERRORS): self.resolved(b, data, model)

    def test_plain_json_shape_and_outer_resource_limits(self):
        b, data, _ = self.case()
        model = self.model(b, data)
        event = model.prepare(identity='bounded')
        for mutation in (lambda e: e.update(unexpected=True),
                         lambda e: e['request'].update(idempotency='x' * (1024 * 1024)),
                         lambda e: e['request'].update(actor=object())):
            bad = copy.deepcopy(event)
            mutation(bad)
            with self.subTest(mutation=mutation): self.rejected(model, bad)

    def test_exact_selected_ct08_and_ct07_refusals_block_current_read(self):
        for target in ('ct08', 'ct07'):
            b, data, _ = self.case()
            model, _, _ = self.issued(b, data)
            event = self.context_event(b, model, identity='refused-' + target)
            native = event['event']
            if target == 'ct08':
                native['source']['envelope'] = refuse_selected(
                    native['source']['envelope'], v.k.g.v, 'authorization')
            else:
                native['context'] = refuse_selected(
                    native['context'], v.k.g.v.c, 'authorization')
            with self.subTest(target=target):
                result = model.apply(event)
                self.assertFalse(result['fixture_context_consumable'])
                self.assertEqual(result['native']['disposition'], 'unresolved')
                self.no_grants(result)

    def test_other_history_and_branch_revision_cannot_qualify(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        event = self.context_event(b, model)
        other = copy.deepcopy(event)
        source = other['event']['source']['envelope']
        alternate = v.c.record('history', 'ct93-foreign-history',
                               data['proposal']['history']['payload'])
        source['database']['records'].append(alternate)
        source['database']['current'].append(alternate['ref'])
        source['request']['history'] = alternate['ref']
        self.rejected(model, other)
        branch = copy.deepcopy(event)
        branch['event']['source']['envelope']['request']['branch']['revision'] = '99'
        self.rejected(model, branch)

    def test_source_revision_replacement_cannot_qualify(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        event = self.context_event(b, model)
        source = event['event']['source']['envelope']
        rows = source['database']['records']
        index = next(i for i, row in enumerate(rows) if row['ref']['kind'] == 'source')
        old = rows[index]
        revised = v.c.record('source', old['ref']['id'], old['payload'], '2')
        rows[index] = revised
        source['database']['current'] = [revised['ref'] if ref == old['ref'] else ref
                                         for ref in source['database']['current']]
        before = model.snapshot(), model.history()
        try:
            result = model.apply(event)
        except v.ERRORS:
            self.assertEqual((model.snapshot(), model.history()), before)
        else:
            self.assertFalse(result['fixture_context_consumable'])
            self.no_grants(result)

    def test_tampered_own_state_or_seal_is_detected_before_use(self):
        b, data, _ = self.case()
        changed = self.model(b, data)
        changed._producer['seed']['records'][0]['ref']['id'] = 'tampered'
        with self.assertRaises(v.ERRORS): changed.snapshot()
        sealed = self.model(b, data)
        sealed._sealed[0]['seed']['records'][0]['ref']['id'] = 'tampered-seal'
        with self.assertRaises(v.ERRORS): sealed.prepare()

    def test_cycles_depth_and_shared_expansion_fail_before_copy(self):
        b, data, _ = self.case()
        model = self.model(b, data)
        event = model.prepare(identity='resource')
        cycle = copy.deepcopy(event); cycle['extra'] = cycle
        self.rejected(model, cycle)
        nested = []
        top = nested
        for _ in range(v.p.MAX_DEPTH + 2):
            child = []; nested.append(child); nested = child
        deep = copy.deepcopy(event); deep['extra'] = top
        self.rejected(model, deep)
        shared = 'x' * 1024
        repeated = copy.deepcopy(event); repeated['extra'] = [shared] * 3000
        self.rejected(model, repeated)

    def test_expired_original_owner_inputs_block_current_read(self):
        b, data, _ = self.case()
        model, _, _ = self.issued(b, data)
        b.governance.owner.now = b.governance.now = b.safety.now = 100
        event = self.context_event(b, model, identity='expired-owner-inputs')
        result = model.apply(event)
        self.assertFalse(result['fixture_context_consumable'])
        self.assertEqual(result['native']['disposition'], 'unresolved')
        self.no_grants(result)
