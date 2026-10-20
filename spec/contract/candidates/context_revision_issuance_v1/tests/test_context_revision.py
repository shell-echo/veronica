"""Finite Context revision issuance from an actually issued CT93 History."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_context_revision as v
import fixtures as f


class ContextRevisionTests(unittest.TestCase):
    cached = None

    @classmethod
    def setUpClass(cls):
        cls.cached = f.fixture()

    def case(self):
        base = self.cached
        return dict(builder=base['builder'].fork(), source=copy.deepcopy(base['source']),
                    assembly=copy.deepcopy(base['assembly']), model=copy.deepcopy(base['model']),
                    consume=copy.deepcopy(base['consume']), proposal=copy.deepcopy(base['proposal']))

    def no_grants(self, result):
        for name in v.NO_GRANTS:
            if name not in ('historical_replay', 'fixture_context_consumable',
                            'fixture_context_issued', 'fixture_history_issued',
                            'fixture_source_consumable'):
                self.assertIs(result[name], False, name)

    def issue(self, case, identity='ct94-issued'):
        model = case['model']
        event = model.prepare(case['consume'], identity)
        result = model.apply(event)
        self.assertTrue(result['fixture_context_issued'], result)
        self.assertTrue(result['fixture_context_consumable'])
        self.assertFalse(result['historical_replay'])
        self.assertTrue(result['source_result']['fixture_context_consumable'])
        self.assertEqual(result['source_result']['native']['disposition'], 'consumable')
        self.no_grants(result)
        return event, result

    def rejected(self, model, event):
        before = model.snapshot(), model.history()
        with self.assertRaises(v.ERRORS): model.apply(event)
        self.assertEqual((model.snapshot(), model.history()), before)

    def expected_basis(self, case, before, consume):
        """Assemble the complete CT93 journal from original bootstrap and outer events."""
        source = case['source']
        journal = copy.deepcopy(source['history'])
        journal += [dict(kind='context', event=copy.deepcopy(e['event'])) for e in before]
        journal.append(dict(kind='context', event=copy.deepcopy(consume)))
        components = dict(producer=source['producer'], governance=source['consumer']['governance'],
                          safety=source['consumer']['safety'], inputs=source['inputs'], history=journal)
        roots = {name: v.p.journal_digest(value) for name, value in components.items()}
        return dict(components=roots, root=v.c.digest(['ct94.source-basis.v1', roots]))

    def test_real_history_context_issue_and_consume(self):
        case = self.case(); model = case['model']
        self.assertEqual(len(case['source']['history']), 1)
        self.assertEqual(case['source']['history'][0]['kind'], 'issue')
        event, issued = self.issue(case)
        self.assertEqual(issued['context'], case['proposal']['context']['ref'])
        self.assertEqual(issued['source_result']['history'], case['proposal']['history'])
        f.observe(case['builder'], model)
        fresh = f.fresh_consume(case['builder'], model, 'ct94-later-consume')
        consumed = model.apply(dict(kind='consume', event=fresh))
        self.assertTrue(consumed['fixture_context_consumable'], consumed)
        self.assertFalse(consumed['fixture_context_issued'])
        self.assertEqual(consumed['context'], issued['context'])
        self.assertEqual(consumed['source_result']['native']['disposition'], 'consumable')
        self.no_grants(consumed)

    def test_proposal_cannot_be_consumed(self):
        case = self.case(); model = case['model']
        proposal = v.prepare_context(case['source']['producer'],
                                     case['source']['inputs'], case['assembly'])
        self.assertEqual(proposal, case['proposal'])
        self.assertFalse(proposal['fixture_context_issued'])
        self.assertFalse(proposal['fixture_context_consumable'])
        self.rejected(model, dict(kind='consume', event=case['consume']))
        prepared = model.prepare(case['consume'], 'prepared-only')
        self.rejected(model, dict(kind='consume', event=case['consume']))
        self.assertEqual(prepared['kind'], 'issue')
        self.assertIsNone(model.snapshot()['issued'])

    def test_issued_transaction_commitments(self):
        case = self.case(); model = case['model']
        before = model.history()
        event, result = self.issue(case)
        issued = model.snapshot()['issued']
        proposal = case['proposal']
        self.assertEqual(issued['context'], proposal['context'])
        self.assertEqual(issued['current'], proposal['context']['ref'])
        self.assertEqual(event['request']['consume'], v.p.journal_digest(event['event']))
        body = issued['issuance']['payload']
        self.assertEqual(body['request'], event['request'])
        producer_cut = v.p.journal_digest(case['source']['producer'])
        self.assertEqual(proposal['producer_cut'], producer_cut)
        self.assertEqual((body['issuer'], body['version']), ('BP01', 'ct94.context-issuance.v1'))
        self.assertEqual((body['context'], body['history'], body['history_issuance'],
                          body['producer_cut'], body['source_cut'], body['consume']),
                         (proposal['context']['ref'], proposal['history'],
                          model._source._issued['issuance']['ref'], producer_cut,
                          proposal['source_cut'], v.p.journal_digest(event['event'])))
        self.assertEqual(body['source_basis'], self.expected_basis(case, before, event['event']))
        self.assertEqual(issued['issuance'], v.c.record('context-revision-issuance',
            v.c.digest(['ct94.issuance-id.v1', body]), body))
        intent = issued['publication_intent']['payload']
        self.assertEqual(intent['issuer'], 'BP01')
        self.assertEqual((intent['issuance'], intent['context']),
                         (issued['issuance']['ref'], proposal['context']['ref']))
        self.assertEqual(issued['publication_intent'], v.c.record('context-publication-intent',
            v.c.digest(['ct94.intent-id.v1', intent]), intent))
        self.assertIs(intent['transported'], False)
        self.assertIs(intent['durable'], False)
        self.assertEqual(result['context'], issued['current'])

    def test_proposal_has_exact_nonpredicate_database_and_is_detached(self):
        case = self.case(); proposal = case['proposal']
        raw = case['consume']['context']
        records = [row for row in raw['database']['records']
                   if row['ref']['kind'] != 'predicate']
        current = [ref for ref in raw['database']['current'] if ref['kind'] != 'predicate']
        self.assertEqual((records, current),
                         (proposal['database']['records'], proposal['database']['current']))
        self.assertEqual(proposal['context']['payload']['attempt'], case['assembly']['attempt'])
        self.assertEqual(proposal['context']['payload']['cut'], proposal['source_cut'])
        copy_out = v.prepare_context(case['source']['producer'], case['source']['inputs'],
                                     case['assembly'])
        copy_out['database']['records'].clear()
        copy_out['context']['ref']['id'] = 'altered'
        self.assertEqual(v.prepare_context(case['source']['producer'], case['source']['inputs'],
                                           case['assembly']), proposal)

    def test_missing_forged_history_and_native_consume_backfill_reject(self):
        case = self.case()
        for mutation in ('missing', 'forged', 'backfilled'):
            source = copy.deepcopy(case['source'])
            if mutation == 'missing': source['history'] = []
            elif mutation == 'forged':
                source['history'][0]['request']['purpose'] = 'forged-purpose'
            else:
                source['history'].append(dict(kind='context', event=case['consume']))
            with self.subTest(mutation=mutation), self.assertRaises(v.ERRORS):
                v.Model(source, case['assembly'])

    def test_changed_attempt_precedence_or_target_cannot_use_original_context(self):
        case = self.case()
        for field in ('attempt', 'precedence', 'target'):
            assembly = copy.deepcopy(case['assembly'])
            if field == 'attempt':
                assembly['attempt']['id'] = 'another-attempt'
            else:
                row = assembly[field]
                payload = copy.deepcopy(row['payload'])
                if field == 'precedence': payload['max_depth'] = '3'
                else: payload['limit'] = '999'
                assembly[field] = v.c.record(field, row['ref']['id'], payload)
            with self.subTest(field=field):
                try:
                    changed = v.Model(case['source'], assembly)
                except v.ERRORS:
                    continue
                with self.assertRaises(v.ERRORS): changed.prepare(case['consume'])

    def test_wrong_target_mode_unit_or_capacity_rejects(self):
        case = self.case()
        for changed in (dict(mode='opaque_store'), dict(unit='another-unit'),
                        dict(limit='0')):
            assembly = copy.deepcopy(case['assembly'])
            target = assembly['target']
            assembly['target'] = v.c.record('target', target['ref']['id'],
                                            dict(target['payload'], **changed))
            with self.subTest(changed=changed), self.assertRaises(v.ERRORS):
                v.prepare_context(case['source']['producer'], case['source']['inputs'], assembly)

    def test_wrong_units_and_context_record_bytes_reject_before_issue(self):
        case = self.case(); model = case['model']
        for mutation in ('selected', 'allocated', 'context-row'):
            raw = copy.deepcopy(case['consume'])
            rows = raw['context']['database']['records']
            index = next(i for i, row in enumerate(rows) if row['ref']['kind'] == 'context')
            current = rows[index]
            payload = copy.deepcopy(current['payload'])
            if mutation == 'selected': payload['entries'][0]['selected'] = []
            elif mutation == 'allocated': payload['entries'][0]['allocated'] = '0'
            else: payload['purpose'] = 'another-purpose'
            alternate = v.c.record('context', current['ref']['id'], payload)
            rows[index] = alternate
            raw['context']['database']['current'] = [
                alternate['ref'] if ref == current['ref'] else ref
                for ref in raw['context']['database']['current']]
            raw['context']['request']['subject'] = alternate['ref']
            with self.subTest(mutation=mutation), self.assertRaises(v.ERRORS):
                model.prepare(raw)

    def test_wrong_source_history_branch_actor_lineage_purpose_reject(self):
        case = self.case(); model = case['model']
        for field in ('history', 'branch', 'actor', 'lineage', 'purpose'):
            raw = copy.deepcopy(case['consume'])
            q = raw['source']['envelope']['request']
            if field == 'purpose': q[field] = 'other-purpose'
            elif field == 'lineage': q[field]['tenant'] = ['foreign', 'owner', 'tenant']
            else: q[field]['id'] = 'foreign-' + field
            with self.subTest(field=field):
                event = model.prepare(raw, 'wrong-' + field)
                self.rejected(model, event)

    def test_replaced_native_source_revision_cannot_issue(self):
        case = self.case(); model = case['model']
        raw = copy.deepcopy(case['consume'])
        envelope = raw['source']['envelope']
        rows = envelope['database']['records']
        index = next(i for i, row in enumerate(rows) if row['ref']['kind'] == 'source')
        old = rows[index]
        new = v.c.record('source', old['ref']['id'], old['payload'], '2')
        rows[index] = new
        envelope['database']['current'] = [new['ref'] if ref == old['ref'] else ref
                                           for ref in envelope['database']['current']]
        event = model.prepare(raw, 'foreign-source')
        before = model.snapshot(), model.history()
        try:
            result = model.apply(event)
        except v.ERRORS:
            self.assertEqual((model.snapshot(), model.history()), before)
        else:
            self.assertFalse(result['fixture_context_issued'])
            self.assertFalse(result['fixture_context_consumable'])
            self.assertIsNone(model.snapshot()['issued'])
            self.no_grants(result)

    def test_exact_selected_ct08_and_ct07_proof_refusals_block_issue(self):
        for target in ('ct08', 'ct07'):
            case = self.case(); model = case['model']
            raw = copy.deepcopy(case['consume'])
            if target == 'ct08':
                raw['source']['envelope'] = f.base.refuse_selected(
                    raw['source']['envelope'], v.k.g.v, 'authorization')
            else:
                raw['context'] = f.base.refuse_selected(
                    raw['context'], v.k.g.v.c, 'authorization')
            event = model.prepare(raw, 'refused-' + target)
            before = len(model.history())
            with self.subTest(target=target):
                result = model.apply(event)
                self.assertFalse(result['fixture_context_issued'])
                self.assertFalse(result['fixture_context_consumable'])
                self.assertEqual(result['source_result']['native']['disposition'], 'unresolved')
                self.assertIsNone(model.snapshot()['issued'])
                self.assertEqual(len(model.history()), before + 1)
                self.no_grants(result)

    def test_unknown_retention_denied_safety_and_expiry_block_issue(self):
        for profile in ('unknown-retention', 'denied-safety', 'expired'):
            case = self.case(); b, model = case['builder'], case['model']
            if profile == 'unknown-retention':
                b.governance.owner.profile = b.governance.advance(
                    b.governance.owner.profile, retention='unknown')
            elif profile == 'denied-safety':
                b.safety.policy = b.safety.advance(b.safety.policy, effect='deny')
            else:
                b.governance.owner.now = b.governance.now = b.safety.now = 100
            f.observe(b, model)
            raw = f.fresh_consume(b, model, profile)
            event = model.prepare(raw, 'issue-' + profile)
            with self.subTest(profile=profile):
                result = model.apply(event)
                self.assertFalse(result['fixture_context_issued'])
                self.assertFalse(result['fixture_context_consumable'])
                self.assertIsNone(result['context'])
                self.assertIsNone(model.snapshot()['issued'])
                self.assertEqual(result['source_result']['native']['disposition'], 'unresolved')
                self.no_grants(result)

    def test_stale_observation_is_not_an_issuance_receipt(self):
        case = self.case(); b, model = case['builder'], case['model']
        old = copy.deepcopy(case['consume'])
        f.observe(b, model)
        event = model.prepare(old, 'stale-observation')
        result = model.apply(event)
        self.assertFalse(result['fixture_context_issued'])
        self.assertFalse(result['fixture_context_consumable'])
        self.assertIsNone(model.snapshot()['issued'])
        self.assertEqual(result['source_result']['native']['disposition'], 'unresolved')
        self.no_grants(result)

    def test_failed_issue_keeps_negative_native_journal_without_current_slot(self):
        case = self.case(); model = case['model']
        raw = copy.deepcopy(case['consume'])
        raw['context'] = f.base.refuse_selected(raw['context'], v.k.g.v.c,
                                                'authorization')
        prior = model.snapshot()
        event = model.prepare(raw, 'failed-issue')
        result = model.apply(event)
        later = model.snapshot()
        self.assertFalse(result['fixture_context_issued'])
        self.assertIsNone(later['issued'])
        self.assertEqual(len(later['source']['history']),
                         len(prior['source']['history']) + 1)
        self.assertEqual(len(model.history()), len(prior['history']) + 1)
        self.assertEqual(later['history'][-1], event)
        self.assertEqual(later['source']['history'][-1],
                         dict(kind='context', event=raw))

    def test_historical_issue_and_consume_replay_grant_nothing(self):
        case = self.case(); model = case['model']
        event, positive = self.issue(case)
        before = model.snapshot(), model.history()
        replay = model.apply(event)
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_context_issued'])
        self.assertFalse(replay['fixture_context_consumable'])
        self.assertIsNone(replay['source_result'])
        self.assertIsNone(replay['context'])
        self.assertEqual((model.snapshot(), model.history()), before)
        f.observe(case['builder'], model)
        raw = f.fresh_consume(case['builder'], model, 'ct94-consume-once')
        consumed_event = dict(kind='consume', event=raw)
        consumed = model.apply(consumed_event)
        self.assertTrue(consumed['fixture_context_consumable'])
        before = model.snapshot(), model.history()
        replay = model.apply(consumed_event)
        self.assertTrue(replay['historical_replay'])
        self.assertFalse(replay['fixture_context_consumable'])
        self.assertIsNone(replay['source_result'])
        self.assertEqual((model.snapshot(), model.history()), before)
        self.assertEqual(positive['context'], consumed['context'])
        b = case['builder']
        b.safety.policy = b.safety.advance(b.safety.policy, effect='deny')
        f.observe(b, model)
        denied = f.fresh_consume(b, model, 'ct94-denied-after-positive')
        negative = model.apply(dict(kind='consume', event=denied))
        self.assertFalse(negative['fixture_context_consumable'])
        self.assertEqual(negative['source_result']['native']['disposition'], 'unresolved')
        self.assertTrue(model.apply(consumed_event)['historical_replay'])
        self.assertFalse(model.apply(event)['fixture_context_consumable'])

    def test_issue_idempotency_conflict_and_request_forgery_reject(self):
        case = self.case(); model = case['model']
        event, _ = self.issue(case)
        conflict = copy.deepcopy(event)
        conflict['request']['purpose'] = 'foreign-purpose'
        self.rejected(model, conflict)
        for field in ('attempt', 'history', 'context', 'consume', 'expected'):
            fresh = self.case(); other = fresh['model']
            request = other.prepare(fresh['consume'], 'bad-' + field)
            if field == 'expected': request['request'][field] = request['request']['context']
            elif field == 'consume': request['request'][field] = 'sha256:' + '0' * 64
            else: request['request'][field]['id'] = 'foreign-' + field
            with self.subTest(field=field): self.rejected(other, request)

    def test_rebuild_and_resolve_preserve_exact_source_and_context_provenance(self):
        case = self.case(); model = case['model']
        _, issued = self.issue(case)
        f.observe(case['builder'], model)
        raw = f.fresh_consume(case['builder'], model, 'ct94-rebuilt-consume')
        model.apply(dict(kind='consume', event=raw))
        restored = v.Model(case['source'], case['assembly'], model.history())
        self.assertEqual((restored.snapshot(), restored.history()),
                         (model.snapshot(), model.history()))
        resolved = v.resolve(case['source'], case['assembly'], model.history())
        self.assertTrue(resolved['historical_provenance'])
        self.assertTrue(resolved['unknown_parent_assignment'])
        self.assertEqual(resolved['context'], issued['context'])
        self.assertEqual(resolved['history'], case['proposal']['history'])
        self.assertEqual(resolved['source_basis'],
                         model.snapshot()['issued']['issuance']['payload']['source_basis'])
        self.no_grants(resolved)

    def test_rebuild_rejects_missing_issue_or_changed_journal(self):
        case = self.case(); model = case['model']
        with self.assertRaises(v.ERRORS):
            v.resolve(case['source'], case['assembly'], model.history())
        self.issue(case)
        changed = model.history()
        changed[-1]['request']['purpose'] = 'foreign-purpose'
        with self.assertRaises(v.ERRORS):
            v.resolve(case['source'], case['assembly'], changed)

    def test_before_and_after_commit_crashes_are_atomic(self):
        for point, committed in (('before_commit', False), ('after_commit', True)):
            case = self.case(); model = case['model']
            event = model.prepare(case['consume'], 'crash-' + point)
            before = model.snapshot(), model.history()
            with self.subTest(point=point), self.assertRaises(v.SimulatedCrash) as caught:
                model.apply(event, fail_at=point)
            self.assertIs(caught.exception.committed, committed)
            if committed:
                self.assertIsNotNone(model.snapshot()['issued'])
                self.assertEqual(len(model.history()), len(before[1]) + 1)
                self.assertTrue(model.apply(event)['historical_replay'])
                self.assertTrue(v.resolve(case['source'], case['assembly'],
                                          model.history())['historical_provenance'])
            else:
                self.assertEqual((model.snapshot(), model.history()), before)

    def test_results_inputs_snapshot_and_history_are_detached(self):
        case = self.case(); model = case['model']
        source, assembly = copy.deepcopy((case['source'], case['assembly']))
        event, result = self.issue(case)
        before = model.snapshot(), model.history()
        result['context']['id'] = 'edited-result'
        event['request']['actor']['principal'][-1] = 'edited-event'
        model.snapshot().clear(); model.history().clear()
        case['source']['history'].clear(); case['assembly']['attempt']['id'] = 'edited-input'
        self.assertEqual((model.snapshot(), model.history()), before)
        self.assertEqual(before[0]['source']['producer'], source['producer'])
        self.assertEqual(before[0]['assembly'], assembly)

    def test_original_ct59_ct26_ct27_ct07_calls_decide_same_issue(self):
        case = self.case(); model = case['model']
        event = model.prepare(case['consume'], 'native-calls')
        calls = []
        governance, safety, interpretation, context = (
            v.k.g.Model.check_read, v.k.s.Model.apply, v.k.i.Model.apply,
            v.k.g.v.c.validate)

        def governance_call(owner, native):
            calls.append(('ct59', native['kind']))
            return governance(owner, native)

        def safety_call(owner, envelope):
            calls.append(('ct26', envelope['request']['operation']))
            return safety(owner, envelope)

        def interpretation_call(owner, envelope):
            calls.append(('ct27', envelope['request']['operation']))
            return interpretation(owner, envelope)

        def context_call(envelope, schemas=None):
            calls.append(('ct07', envelope['request']['operation']))
            return context(envelope, schemas)

        with patch.object(v.k.g.Model, 'check_read', governance_call), \
             patch.object(v.k.s.Model, 'apply', safety_call), \
             patch.object(v.k.i.Model, 'apply', interpretation_call), \
             patch.object(v.k.g.v.c, 'validate', context_call):
            result = model.apply(event)
        self.assertTrue(result['fixture_context_issued'])
        for call in (('ct59', 'consume'), ('ct26', 'consume-safety'),
                     ('ct27', 'consume-interpretation'), ('ct07', 'consume')):
            self.assertIn(call, calls)

    def test_tampered_own_state_and_seal_reject_before_use(self):
        case = self.case(); model = case['model']
        model._assembly['attempt']['id'] = 'tampered'
        with self.assertRaises(v.ERRORS): model.snapshot()
        model = self.case()['model']
        model._sealed[0]['seed']['records'][0]['ref']['id'] = 'tampered-seal'
        with self.assertRaises(v.ERRORS): model.prepare(case['consume'])

    def test_plain_json_cycles_depth_and_expanded_bounds_reject(self):
        case = self.case(); model = case['model']
        event = model.prepare(case['consume'], 'resource')
        invalid = copy.deepcopy(event); invalid['extra'] = object()
        self.rejected(model, invalid)
        cycle = copy.deepcopy(event); cycle['extra'] = cycle
        self.rejected(model, cycle)
        top = []; nested = top
        for _ in range(v.p.MAX_DEPTH + 2):
            child = []; nested.append(child); nested = child
        deep = copy.deepcopy(event); deep['extra'] = top
        self.rejected(model, deep)
        shared = 'x' * 1024
        expanded = copy.deepcopy(event); expanded['extra'] = [shared] * 3000
        self.rejected(model, expanded)
