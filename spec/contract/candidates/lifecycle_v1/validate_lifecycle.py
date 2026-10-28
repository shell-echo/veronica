#!/usr/bin/env python3
"""Bounded lifecycle owners; directed, pinned privacy/handling/action adapter."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'privacy_v1/schemas/privacy.schema.json', '31ddd7e7f5f46af6f53ea88294553dc8ce9898d62f46440d3c5e6440ef51b9b6')
p = launcher.load_checked('_ct24_privacy', ROOT.parent / 'privacy_v1/validate_privacy.py', 'a5bfe6f9c314ce87e1b1c1ca2a9a1f06cd9b7b700c5a9fe83206ea7091ef85bc')
d, u, a, c, common, need, Rejection = p.d, p.u, p.a, p.c, p.common, p.need, p.Rejection
input_cut, bounded, ordered, sequence, tenant = p.input_cut, p.bounded, p.ordered, p.sequence, p.tenant
NO_GRANTS = dict(p.NO_GRANTS, physical_deletion=False, restore_visibility=False)
PRIVACY_KINDS = p.DATA_KINDS | {'privacy-context', 'privacy-profile', 'consent-source', 'consent-cut', 'consent-verification', 'basis-projection'}
KINDS = dict(policy='retention-policy-revision', hold='data-hold-decision', retention='data-retention-decision',
             delete='semantic-deletion-decision', complete='deletion-completion-decision')
INPUTS = ('context', 'inventory', 'integrity', 'minimum_fields', 'classifications', 'scope', 'actor')


def privacy_db(db):
    return dict(records=[r for r in db['records'] if r['ref']['kind'] in PRIVACY_KINDS],
                current=[r for r in db['current'] if r['kind'] in PRIVACY_KINDS], authorization=db['authorization'])


class Schemas(p.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/lifecycle.schema.json')
        need(data.get('$id') == 'urn:veronica:ct24:unissued:lifecycle' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)


class View(p.View):
    @staticmethod
    def slot(ref, body):
        kind = ref['kind']
        if kind == 'lifecycle-context': return kind, c.digest([list(c.slot(body['asset'])), body['purpose']])
        if kind in ('lifecycle-inventory', 'lifecycle-profile', 'lifecycle-integrity', 'lifecycle-hold-source', 'lifecycle-restore-observation'):
            return kind, c.slot(body['context'])
        if kind == 'lifecycle-physical-observation': return kind, c.slot(body['copy'])
        return p.View.slot(ref, body)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, data_history=(), privacy_history=(), history=(), schemas=None):
        super().__init__(source_history, authorization_history)
        need(type(privacy_history) in (list, tuple) and len(privacy_history) <= 64, 'privacy-history-limit')
        need(sum(bounded(e, 'envelope') for e in privacy_history) <= 8 * 1024 * 1024, 'privacy-history-size')
        ps = p.Schemas()
        for e in privacy_history:
            ps.check(e)
            q = e['request']
            need(q['operation'] != 'data' or q['data_request']['operation'] == 'classify', 'bootstrap-lifecycle-bypass')
        self._privacy = p.Model(source_history, authorization_history, data_history, privacy_history, schemas=ps)
        self._data, self._auth = self._privacy._data, self._privacy._auth
        self.schemas = schemas or Schemas()
        self._base = c.digest(['ct24', self._base, a.base_digest(data_history), a.base_digest(privacy_history)])
        self._initial_data, self._initial_privacy = copy.deepcopy(data_history), copy.deepcopy(privacy_history)
        self._bindings.update(self._privacy._bindings)
        self._observed, self._slots = copy.deepcopy(self._privacy._observed), copy.deepcopy(self._privacy._slots)
        self._heads = {op: {} for op in KINDS}
        self._fences, self._requests, self._adapters, self._identities = {}, {}, {}, {}
        self._now = max(self._now, self._privacy._now)
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        need(sum(bounded(e, 'envelope') for e in history) <= 8 * 1024 * 1024, 'history-size')
        for e in history:
            self.schemas.check(e)
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), heads=self._heads, fences=self._fences,
            requests=list(self._requests.values()), adapters=list(self._adapters.values()), now=self._now,
            source_base=self._base, privacy=self._privacy.snapshot()))

    def _decode(self, envelope):
        result = super()._decode(envelope)
        e, q, db, adb = result
        for row in db.data['records']:
            body = row['payload']
            if row['ref']['kind'] == 'privacy-context':
                adb.lineage.scope(body['destination_scope'])
                need(body['scope']['kind'] == body['destination_scope']['kind'] == 'principal' and
                     adb.lineage.actor_scope(body['actor']) == body['scope'], 'privacy-owner-lineage')
            if row['ref']['kind'] == 'privacy-profile':
                for actor in body['actors']: adb.lineage.actor(actor)
        if q['operation'] == 'privacy':
            pq = q['privacy_request']
            self._privacy._decode(dict(database=privacy_db(e['database']), request=pq, payload_digest=c.digest(pq)))
            need((pq['scope'], pq['actor'], pq['now']) == (q['scope'], q['actor'], q['now']), 'privacy-request-binding')
        return result

    def _prepare(self, envelope, decoded=None):
        e, q, prior, adb, bindings = super()._prepare(envelope, decoded)
        # Reuse only the pinned pure knowledge validator here. Actual delegated
        # operations still traverse CT23's own decode, apply and atomic staging.
        pdb = c.Database(privacy_db(e['database']), self._privacy.schemas)
        _, _, pv, _, _ = self._privacy._prepare(envelope, (e, q, pdb, adb))
        view = View(prior.db, self._observed, self._slots)
        view.privacy, view.retired = pv, pv.retired
        view.identities = copy.deepcopy(self._identities)
        for row in view.db.data['records']:
            ref, body = row['ref'], row['payload']
            if ref['kind'] == 'lifecycle-context': fields = ('scope', 'actor', 'asset', 'purpose')
            elif ref['kind'] == 'lifecycle-copy': fields = ('scope', 'actor', 'context', 'source', 'layer', 'representation')
            else: continue
            permanent = [list(c.slot(body[k])) if k in ('asset', 'context', 'source') else body[k] for k in fields]
            key = c.slot(ref)
            need(key not in view.identities or view.identities[key] == permanent, 'lifecycle-identity-recycle')
            view.identities[key] = permanent
        return e, q, view, adb, bindings

    @staticmethod
    def _context_key(ctx): return c.digest([list(c.slot(ctx['asset'])), ctx['purpose']])

    def _context(self, view, q):
        ctx = view.current(q['context'], q['now'])
        need(ctx['state'] == 'active', 'lifecycle-context-revoked')
        need((ctx['scope'], ctx['actor']) == (q['scope'], q['actor']), 'lifecycle-owner-binding')
        sequence(ctx['sources']); need(ctx['sources'], 'lifecycle-source-coverage')
        return ctx

    @staticmethod
    def _bound(body, q):
        need((body['scope'], body['actor'], body['context']) == (q['scope'], q['actor'], q['context']), 'lifecycle-input-binding')

    def _inventory(self, view, q, ctx):
        inv = view.current(q['inventory'], q['now']); self._bound(inv, q)
        need(inv['state'] == 'complete', 'lifecycle-inventory-incomplete')
        sequence(inv['copies']); need(inv['copies'], 'lifecycle-copy-coverage')
        sources, copies = [], []
        for ref in inv['copies']:
            body = view.current(ref, q['now']); self._bound(body, q)
            need(body['source'] in ctx['sources'] and body['representation'] == ctx['representation'], 'lifecycle-copy-source')
            sources.append(body['source']); copies.append(body)
        need(ordered(list({c.digest(x): x for x in sources}.values())) == ctx['sources'], 'lifecycle-copy-source-coverage')
        return inv, copies

    @staticmethod
    def _fields(entries, copies):
        sequence(entries)
        need(ordered([x['copy'] for x in entries]) == copies and len({c.key(x['copy']) for x in entries}) == len(entries), 'lifecycle-fields-coverage')
        for entry in entries: sequence(entry['fields'])

    def _inputs(self, view, q, profile_ref):
        ctx = self._context(view, q); inv, copies = self._inventory(view, q, ctx)
        profile = view.current(profile_ref, q['now'])
        need((profile['scope'], profile['actor'], profile['context'], profile['inventory'], profile['state']) ==
             (tenant(q['scope']), q['actor'], q['context'], q['inventory'], 'accepted'), 'lifecycle-profile-binding')
        sequence(profile['classes']); sequence(profile['required_layers'])
        need(ordered(list({x['layer'] for x in copies})) == profile['required_layers'], 'lifecycle-layer-coverage')
        self._fields(profile['permitted_fields'], inv['copies']); self._fields(q['minimum_fields'], inv['copies'])
        integrity = view.current(q['integrity'], q['now']); self._bound(integrity, q)
        need(integrity['inventory'] == q['inventory'] and integrity['result'] == 'verified' and
             integrity['minimum_fields'] == q['minimum_fields'], 'lifecycle-integrity-unverified')
        allowed = {c.key(x['copy']): x['fields'] for x in profile['permitted_fields']}
        need(all(all(f in allowed[c.key(x['copy'])] for f in x['fields']) for x in q['minimum_fields']), 'lifecycle-excess-retention')
        sequence(q['classifications']); refs, classes = [], []
        dv = d.View(c.Database(p.data_db(view.db.data), self._data.schemas), self._data._observed, self._data._slots)
        dv.retired = view.retired
        for entry in q['classifications']:
            ref, outputs = self._data._classified(dv, entry['decision'], q)
            need(outputs == entry['outputs'], 'lifecycle-classification-output')
            subject = dv.current(ref, q['now'])
            need((subject['scope'], subject['actor'], subject['source_cut'], subject['representation']) ==
                 (ctx['scope'], ctx['actor'], ctx['source_cut'], ctx['representation']), 'lifecycle-classification-source')
            refs.append(ref); classes.extend(outputs)
        need(ordered(refs) == ctx['sources'] and len({c.slot(x) for x in refs}) == len(refs), 'lifecycle-classification-coverage')
        need(all(x in profile['classes'] for x in classes), 'lifecycle-class-unmapped')
        return ctx, inv, profile

    def _same(self, original, q):
        need(all(original[k] == q[k] for k in INPUTS), 'lifecycle-decision-binding')

    def _policy(self, view, q):
        body = self.resolve(q['policy'], KINDS['policy']); original = body['request']
        need(self._heads['policy'].get(c.slot(q['context'])) == q['policy'] and body['outcome'] == 'active', 'lifecycle-policy-current')
        self._same(original, q)
        return self._inputs(view, dict(original, now=q['now']), original['profile'])

    def _decision(self, view, q, ref, kind=None, outcome=None):
        kind = kind or ref['kind']; body = self.resolve(ref, kind); original = body['request']
        op = original['operation']
        need(op in KINDS and KINDS[op] == kind and self._heads[op].get(c.slot(q['context'])) == ref, 'lifecycle-decision-current')
        need(all(original[k] == q[k] for k in ('context', 'inventory', 'scope', 'actor')), 'lifecycle-consumer-binding')
        evaluated = self._evaluate(view, dict(original, now=q['now']))
        need(evaluated == body['outcome'] and (outcome is None or outcome == evaluated), 'lifecycle-decision-drift')
        return body

    def _evaluate(self, view, q):
        op = q['operation']
        if op == 'policy': self._inputs(view, q, q['profile']); return 'active'
        ctx, inv, profile = self._policy(view, q)
        if op == 'hold':
            hold = view.current(q['hold_input'], q['now']); self._bound(hold, q)
            need((hold['inventory'], hold['authority']) == (q['inventory'], profile['hold_authority']), 'lifecycle-hold-authority')
            return {'held': 'held', 'released': 'released', 'unknown': 'unresolved'}[hold['state']]
        hold = self._decision(view, q, q['hold'], KINDS['hold'])
        self._same(hold['request'], q); need(hold['request']['policy'] == q['policy'], 'lifecycle-hold-policy')
        if op == 'retention':
            return 'unresolved' if hold['outcome'] == 'unresolved' else {
                'required': 'retention-required', 'not-required': 'retention-not-required', 'unknown': 'unresolved'}[profile['retention']]
        retention = self._decision(view, q, q['retention'], KINDS['retention'])
        self._same(retention['request'], q)
        need((retention['request']['policy'], retention['request']['hold']) == (q['policy'], q['hold']), 'lifecycle-retention-inputs')
        if op == 'delete':
            request = self.resolve(q['request'], 'deletion-request')['request']
            need(all(request[k] == q[k] for k in ('context', 'inventory', 'scope', 'actor')), 'lifecycle-request-binding')
            if 'unresolved' in (hold['outcome'], retention['outcome']) or profile['deletion_effect'] == 'unknown': return 'unresolved'
            if hold['outcome'] == 'held' or retention['outcome'] == 'retention-required' or profile['deletion_effect'] == 'deny': return 'deletion-denied'
            return 'deletion-authorized'
        deletion = self._decision(view, q, q['deletion'], KINDS['delete'], 'deletion-authorized')
        self._same(deletion['request'], q)
        need(all(deletion['request'][k] == q[k] for k in ('policy', 'hold', 'retention')), 'lifecycle-completion-inputs')
        need(q['execution'] is not None, 'lifecycle-execution-required')
        execution = self.resolve(q['execution'], 'lifecycle-execution-reference')
        need((execution['deletion'], execution['context'], execution['inventory']) ==
             (q['deletion'], q['context'], q['inventory']), 'lifecycle-execution-binding')
        sequence(q['observations']); seen, outcomes = [], []
        for ref in q['observations']:
            obs = view.current(ref, q['now']); self._bound(obs, q)
            need((obs['inventory'], obs['deletion'], obs['execution'], obs['verification']) ==
                 (q['inventory'], q['deletion'], q['execution'], 'verified'), 'lifecycle-physical-binding')
            need(obs['copy'] in inv['copies'] and execution['now'] <= obs['observed_at'] <= q['now'], 'lifecycle-observation-range')
            sequence(obs['remaining_fields'])
            minimum = next(x['fields'] for x in q['minimum_fields'] if x['copy'] == obs['copy'])
            need(obs['remaining_fields'] == minimum, 'lifecycle-remaining-integrity')
            seen.append(obs['copy'])
            backup_present = view.db.resolve(obs['copy'], 'lifecycle-copy')['layer'] == 'backup' and obs['state'] == 'present'
            if backup_present or obs['state'] == 'unknown' or obs['recoverable'] or (obs['method'] == 'crypto' and obs['key_scope'] != 'exclusive') or obs['restore_watermark'] != inv['restore_watermark'] or not obs['disposition_replayed']:
                outcomes.append('unresolved')
            elif obs['state'] != 'erased': outcomes.append('incomplete')
            else: outcomes.append('completed')
        need(len({c.key(x) for x in seen}) == len(seen), 'lifecycle-duplicate-observation')
        if ordered(seen) != inv['copies'] or 'unresolved' in outcomes: return 'unresolved'
        return 'incomplete' if 'incomplete' in outcomes else 'completed'

    def _issue(self, view, q, event, fresh):
        op, key = q['operation'], c.slot(q['context'])
        ctx = view.db.resolve(q['context'], 'lifecycle-context'); state_key = self._context_key(ctx)
        need((ctx['scope'], ctx['actor']) == (q['scope'], q['actor']), 'lifecycle-owner-binding')
        old, previous_state = self._heads[op].get(key), self._fences.get(state_key)
        need(q['expected'] == old, 'lifecycle-expected-current')
        need(q['expected_state'] == previous_state, 'lifecycle-expected-state')
        try: outcome = self._evaluate(view, q); reason = 'exact-current-inputs-' + outcome
        except Rejection as error: outcome, reason = 'unresolved', error.code
        row = c.record(KINDS[op], c.digest(['ct24', op, list(key)]),
            dict(issuer=q['issuer'], request=q, outcome=outcome, reason=reason, previous=old, event=event),
            str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); self._heads[op][key] = row['ref']
        state = c.record('lifecycle-current-cut', c.digest(['ct24.current', state_key]),
            dict(issuer='BP03R2-Lifecycle', cause=row['ref'], previous=previous_state,
                 heads={name: heads.get(key) for name, heads in self._heads.items()}, event=event),
            str(int(previous_state['revision']) + 1) if previous_state else '1')
        fresh.append(state); self._fences[state_key] = state['ref']
        return dict(decision=row['ref'], outcome=outcome, state=state['ref'])

    def _delegate(self, view, q, event, fresh):
        pq = q['privacy_request']; dq = pq.get('data_request'); guarded = dq is not None and dq['operation'] != 'classify'
        if not guarded: need(q['context'] is q['inventory'] is q['deletion'] is None, 'privacy-lifecycle-cycle')
        else:
            need(all(q[k] is not None for k in ('context', 'inventory', 'deletion')), 'lifecycle-deletion-required')
            deletion = self._decision(view, q, q['deletion'], KINDS['delete'], 'deletion-authorized')
            ctx = self._context(view, q); privacy = view.current(pq['context'], q['now'])
            need(privacy['operation_action'] == 'write', 'lifecycle-write-required')
            for field in ('scope', 'actor', 'asset', 'purpose', 'source_cut', 'sources', 'representation', 'destination', 'environment', 'operation'):
                need(ctx[field] == privacy[field], 'lifecycle-privacy-context')
            if dq['operation'] == 'handle':
                need(dq['classifications'] == deletion['request']['classifications'], 'lifecycle-handling-classification')
                need(len(dq['predicates']) == len(d.ROLES), 'lifecycle-predicate-coverage')
                predicate = view.current(dq['predicates'][1], q['now'])
                need(predicate['role'] == 'lifecycle' and predicate['issuer'] == 'BP03R2-Lifecycle', 'lifecycle-predicate-owner')
            else:
                link = self._adapters.get(c.key(dq['handling']))
                need(link is not None, 'lifecycle-handling-binding-missing')
                binding = self.resolve(link, 'lifecycle-handling-binding')
                need(all(binding[k] == q[k] for k in ('context', 'inventory', 'deletion')) and binding['privacy'] == pq['privacy'], 'lifecycle-handling-drift')
            if dq['operation'] == 'consume':
                need((pq['issuer'], pq['idempotency']) not in self._privacy._replays and
                     (dq['issuer'], dq['idempotency']) not in self._data._replays and
                     dq['authorization_request']['idempotency'] not in self._auth._replays, 'historical-consumption-not-fresh')
        result = self._privacy.apply(dict(database=privacy_db(view.db.data), request=pq, payload_digest=c.digest(pq)))
        self._data, self._auth = self._privacy._data, self._privacy._auth
        outer = dict(privacy_result=result)
        if guarded and dq['operation'] == 'handle':
            handling = result['data_result']['decision']; old = self._adapters.get(c.key(handling))
            body = dict(issuer='BP03R2-Lifecycle', context=q['context'], inventory=q['inventory'], deletion=q['deletion'],
                        handling=handling, privacy=pq['privacy'], predicate=dq['predicates'][1])
            if old is not None:
                prior = self.resolve(old, 'lifecycle-handling-binding')
                need(all(prior[k] == value for k, value in body.items()), 'lifecycle-handling-rebind')
            else:
                row = c.record('lifecycle-handling-binding', c.digest(['ct24.binding', handling]), dict(body, event=event))
                fresh.append(row); self._adapters[c.key(handling)] = row['ref']
        if guarded and dq['operation'] == 'consume':
            need(result['data_result'].get('fixture_action_consumable') is True, 'lifecycle-action-not-consumable')
            row = c.record('lifecycle-execution-reference', c.digest(['ct24.execution', event]),
                dict(issuer='CT24-Adapter', context=q['context'], inventory=q['inventory'], deletion=q['deletion'],
                     privacy=pq['privacy'], handling=dq['handling'], now=q['now'], event=event,
                     consumption=result['data_result']))
            fresh.append(row); outer['execution'] = row['ref']
        return outer

    def _restore(self, view, q):
        completion = self._decision(view, q, q['completion'], KINDS['complete'], 'completed')
        inv = view.current(q['inventory'], q['now'])
        obs = view.current(q['observation'], q['now']); self._bound(obs, q)
        sequence(obs['copies'])
        need((obs['inventory'], obs['completion'], obs['deletion'], obs['copies'], obs['restore_watermark'], obs['verification'], obs['replayed'], obs['payload_visible']) ==
             (q['inventory'], q['completion'], completion['request']['deletion'], inv['copies'], inv['restore_watermark'], 'verified', True, False), 'lifecycle-restore-not-fenced')
        return dict(fixture_restore_fenced=True, completion=q['completion'])

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('lifecycle-event', c.digest(['ct24.event', q['issuer'], q['idempotency']]),
                         dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]; op = q['operation']
        if op in KINDS: result = self._issue(view, q, event['ref'], fresh)
        elif op == 'request-deletion':
            ctx = self._context(view, q); self._inventory(view, q, ctx)
            row = c.record('deletion-request', c.digest(['ct24.request', q['issuer'], q['idempotency']]), dict(request=q, event=event['ref']))
            fresh.append(row); self._requests[c.key(row['ref'])] = row['ref']; result = dict(request=row['ref'])
        elif op == 'consume-lifecycle':
            self._decision(view, q, q['decision'], outcome=q['outcome'])
            result = dict(fixture_lifecycle_consumable=True, decision=q['decision'])
        elif op == 'check-restore': result = self._restore(view, q)
        else: result = self._delegate(view, q, event['ref'], fresh)
        fresh.append(c.record('lifecycle-publication-intent', c.digest(['ct24.publication', q['issuer'], q['idempotency']]),
            dict(issuer=q['issuer'], event=event['ref'], facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        for key, digest in self._privacy._bindings.items():
            need(key not in bindings or bindings[key] == digest, 'privacy-reference-rebind'); bindings[key] = digest
        self._bindings, self._slots, self._identities = bindings, view.slots, view.identities
        self._privacy._identities, self._privacy._source_claims = view.privacy.identities, view.privacy.source_claims
        self._data._identities, self._data._retired = view.privacy.data_identities, view.retired
        # Only successful staged transactions commit currentness knowledge.
        for row in view.db.data['records']:
            ref = row['ref']; slot, revision = c.slot(ref), int(ref['revision'])
            self._observed[slot] = max(self._observed.get(slot, 0), revision)
            for kinds, model in ((PRIVACY_KINDS, self._privacy), (p.DATA_KINDS, self._data)):
                if ref['kind'] in kinds: model._observed[slot] = max(model._observed.get(slot, 0), revision)
        self._privacy._slots = p.View(c.Database(privacy_db(view.db.data), self._privacy.schemas), self._privacy._observed, self._privacy._slots).slots
        self._data._slots = d.View(c.Database(p.data_db(view.db.data), self._data.schemas), self._data._observed, self._data._slots).slots
        self._auth._slots, self._auth._topologies = self._auth.knowledge(adb)
        for rows, observed in ((adb.data['records'], self._auth._observed), (adb.commercial.data['records'], self._auth._commercial._observed)):
            for row in rows:
                ref = row['ref']; observed[c.slot(ref)] = max(observed.get(c.slot(ref), 0), int(ref['revision']))
        self._auth._commercial._authority_slots = self._auth._commercial.authority_slots(adb.commercial)
        self._auth._commercial._attestations = self._auth._commercial.evidence_bindings(adb.commercial)
        self._auth._commercial._lineage = adb.lineage
        self._history.append(e); self._bytes += bounded(e, 'envelope'); self._now = q['now']
        result.update(fixture_conformant=True, records=fresh, **NO_GRANTS)
        self._replays[(q['issuer'], q['idempotency'])] = e['payload_digest'], copy.deepcopy(result)
        return copy.deepcopy(result)


SOURCE_SPEC = tuple((name, sha, start, end) for name, sha, start, end in p.SOURCE_SPEC if name not in (
    '06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', 'DECISIONS.md')) + (
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Authority allocation', '## Consent, privacy, Conversation, and Memory'),
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Retention, hold, and deletion', '## Redaction and export'),
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Boundary and fixtures', None),
    ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03R2-003-R2 -->', '<!-- ADR-CANONICAL-END:ADR-BP03R2-003-R2 -->'))


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode(); tail = text.split(start, 1)[1]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=start + (tail.split(end, 1)[0] if end else tail)))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')
    p.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_lifecycle_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
