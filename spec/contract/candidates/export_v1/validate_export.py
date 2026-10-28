#!/usr/bin/env python3
"""Bounded export owner; exact projection validation and directed consumer adapter."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'privacy_v1/schemas/privacy.schema.json', '31ddd7e7f5f46af6f53ea88294553dc8ce9898d62f46440d3c5e6440ef51b9b6')
p = launcher.load_checked('_ct25_privacy', ROOT.parent / 'privacy_v1/validate_privacy.py', 'a5bfe6f9c314ce87e1b1c1ca2a9a1f06cd9b7b700c5a9fe83206ea7091ef85bc')
d, u, a, c, common, need, Rejection = p.d, p.u, p.a, p.c, p.common, p.need, p.Rejection
input_cut, bounded, ordered, sequence, tenant = p.input_cut, p.bounded, p.ordered, p.sequence, p.tenant
NO_GRANTS = dict(p.NO_GRANTS, physical_delivery=False, external_consumption=False, anonymity=False)
KINDS = dict(policy='export-policy-revision', plan='export-projection-plan', eligibility='export-eligibility-decision')
PRIVACY_KINDS = p.DATA_KINDS | {'privacy-context', 'privacy-profile', 'consent-source', 'consent-cut', 'consent-verification', 'basis-projection'}


def privacy_db(db):
    return dict(records=[r for r in db['records'] if r['ref']['kind'] in PRIVACY_KINDS],
                current=[r for r in db['current'] if r['kind'] in PRIVACY_KINDS], authorization=db['authorization'])


def export_payload(ctx, output):
    return {**{k: copy.deepcopy(ctx[k]) for k in ('source_cut', 'sources', 'purpose', 'representation',
        'destination', 'recipient', 'backend_schema')},
        **{k: copy.deepcopy(output[k]) for k in ('fields', 'content_digest', 'byte_length')}}


class Schemas(p.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/export.schema.json')
        need(data.get('$id') == 'urn:veronica:ct25:unissued:export' and data.get('$schema') == common.DIALECT, 'schema-identity')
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
        if kind == 'export-context': return kind, c.digest([list(c.slot(body['asset'])), body['purpose']])
        if kind.startswith('export-'): return kind, c.slot(body['context'])
        return p.View.slot(ref, body)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, data_history=(), privacy_history=(), history=(), schemas=None):
        super().__init__(source_history, authorization_history)
        need(type(privacy_history) in (list, tuple) and len(privacy_history) <= 64, 'privacy-history-limit')
        need(sum(bounded(e, 'envelope') for e in privacy_history) <= 8 * 1024 * 1024, 'privacy-history-size')
        ps = p.Schemas()
        for e in privacy_history:
            ps.check(e); q = e['request']
            need(q['operation'] != 'data' or q['data_request']['operation'] == 'classify', 'bootstrap-export-bypass')
        self._privacy = p.Model(source_history, authorization_history, data_history, privacy_history, schemas=ps)
        self._data, self._auth = self._privacy._data, self._privacy._auth
        self.schemas = schemas or Schemas()
        self._base = c.digest(['ct25', self._base, a.base_digest(data_history), a.base_digest(privacy_history)])
        self._initial_data, self._initial_privacy = copy.deepcopy(data_history), copy.deepcopy(privacy_history)
        self._bindings.update(self._privacy._bindings)
        self._observed, self._slots = copy.deepcopy(self._privacy._observed), copy.deepcopy(self._privacy._slots)
        self._heads = {op: {} for op in KINDS}
        self._adapters, self._identities, self._deliveries = {}, {}, {}
        self._now = max(self._now, self._privacy._now)
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        need(sum(bounded(e, 'envelope') for e in history) <= 8 * 1024 * 1024, 'history-size')
        for e in history:
            self.schemas.check(e)
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), heads=self._heads, adapters=self._adapters,
            deliveries=self._deliveries, now=self._now, source_base=self._base, privacy=self._privacy.snapshot()))

    def _decode(self, envelope):
        result = super()._decode(envelope); e, q, db, adb = result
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
        pdb = c.Database(privacy_db(e['database']), self._privacy.schemas)
        _, _, pv, _, _ = self._privacy._prepare(envelope, (e, q, pdb, adb))
        view = View(prior.db, self._observed, self._slots)
        view.privacy, view.retired = pv, pv.retired
        view.identities = copy.deepcopy(self._identities)
        for row in view.db.data['records']:
            ref, body = row['ref'], row['payload']
            if not ref['kind'].startswith('export-'): continue
            fields = ('scope', 'actor', 'asset', 'purpose') if ref['kind'] == 'export-context' else ('scope', 'actor', 'context')
            permanent = [list(c.slot(body[k])) if k in ('asset', 'context') else body[k] for k in fields]
            key = c.slot(ref)
            need(key not in view.identities or view.identities[key] == permanent, 'export-identity-recycle')
            view.identities[key] = permanent
        return e, q, view, adb, bindings

    def _context(self, view, q):
        ctx = view.current(q['context'], q['now'])
        need(ctx['state'] == 'active', 'export-context-revoked')
        need((ctx['scope'], ctx['actor']) == (q['scope'], q['actor']), 'export-owner-binding')
        sequence(ctx['sources']); need(ctx['sources'], 'export-source-coverage')
        return ctx

    @staticmethod
    def _bound(body, q):
        need((body['scope'], body['actor'], body['context']) == (q['scope'], q['actor'], q['context']), 'export-input-binding')

    def _profile(self, view, q):
        ctx = self._context(view, q); profile = view.current(q['profile'], q['now'])
        need((profile['scope'], profile['actor'], profile['context']) == (tenant(ctx['scope']), q['actor'], q['context']), 'export-profile-binding')
        need(profile['state'] == 'accepted', 'export-profile-unaccepted')
        for name in ('classes', 'permitted', 'forbidden', 'methods'): sequence(profile[name])
        need(profile['classes'] and profile['methods'], 'export-profile-empty')
        need(all(profile[k] == ctx[k] for k in ('destination', 'recipient', 'backend_schema')), 'export-destination-drift')
        permitted_keys = [{k: m[k] for k in ('source', 'name')} for m in profile['permitted']]
        need(len({c.digest(x) for x in permitted_keys}) == len(permitted_keys), 'export-mapping-conflict')
        need(len({m['output'] for m in profile['permitted']}) == len(profile['permitted']), 'export-output-name-conflict')
        need(not any(k in profile['forbidden'] for k in permitted_keys), 'export-forbidden-mapping')
        self._inventory(view, dict(q, inventory=profile['inventory']), profile)
        return profile

    def _policy(self, view, q, ref):
        body = self.resolve(ref, KINDS['policy']); original = body['request']
        need(self._heads['policy'].get(c.slot(q['context'])) == ref and body['outcome'] == 'active', 'export-policy-current')
        need(all(original[k] == q[k] for k in ('context', 'scope', 'actor')), 'export-policy-context')
        need(q['now'] < original['expires_at'], 'export-policy-expired')
        profile = self._profile(view, dict(original, now=q['now']))
        return body, profile

    def _inventory(self, view, q, profile):
        ctx = self._context(view, q); inv = view.current(q['inventory'], q['now']); self._bound(inv, q)
        need(q['inventory'] == profile['inventory'] and inv['state'] == 'complete', 'export-inventory-incomplete')
        sequence(inv['fields'])
        keys = [{k: f[k] for k in ('source', 'name')} for f in inv['fields']]
        need(len({c.digest(k) for k in keys}) == len(keys), 'export-field-conflict')
        need(ordered(list({c.digest(f['source']): f['source'] for f in inv['fields']}.values())) == ctx['sources'], 'export-field-source-coverage')
        mapped = profile['forbidden'] + [{k: m[k] for k in ('source', 'name')} for m in profile['permitted']]
        need(ordered(mapped) == ordered(keys), 'export-profile-field-coverage')
        for key in mapped:
            need(key in keys, 'export-profile-field-unmapped')
        return inv, keys

    def _plan_inputs(self, view, q):
        policy, profile = self._policy(view, q, q['policy']); inv, keys = self._inventory(view, q, profile)
        sequence(q['retained_fields']); sequence(q['omitted_fields'])
        retained_keys = [{k: m[k] for k in ('source', 'name')} for m in q['retained_fields']]
        covered = retained_keys + q['omitted_fields']
        need(len({c.digest(x) for x in covered}) == len(covered) and ordered(covered) == ordered(keys), 'export-plan-coverage')
        need(len({m['output'] for m in q['retained_fields']}) == len(q['retained_fields']), 'export-output-name-conflict')
        need(q['method'] in profile['methods'] and q['method'] in ('identity', 'projection'), 'export-method-unresolved')
        if q['method'] == 'identity':
            need(not q['omitted_fields'] and all(m['name'] == m['output'] for m in q['retained_fields']), 'export-identity-not-exact')
        if any(m not in profile['permitted'] for m in q['retained_fields']): return 'denied'
        return {'allow': 'ready', 'no-export': 'denied', 'unknown': 'unresolved'}[policy['request']['effect']]

    def _plan(self, view, q, ref):
        body = self.resolve(ref, KINDS['plan']); original = body['request']
        need(self._heads['plan'].get(c.slot(q['context'])) == ref, 'export-plan-current')
        need(all(original[k] == q[k] for k in ('context', 'scope', 'actor', 'policy')), 'export-plan-binding')
        state = self._plan_inputs(view, dict(original, now=q['now']))
        need(state == body['outcome'], 'export-plan-drift')
        return body

    def _output(self, view, q, ctx, plan):
        output = view.current(q['output'], q['now']); completion = view.current(q['completion'], q['now'])
        self._bound(output, q); self._bound(completion, q)
        need(output['plan'] == completion['plan'] == q['plan'] and completion['output'] == q['output'], 'export-completion-binding')
        need(output['source_cut'] == completion['source_cut'] == ctx['source_cut'] and output['representation'] == ctx['representation'], 'export-output-source')
        need(output['state'] == 'complete' and completion['outcome'] == 'completed', 'export-output-incomplete')
        inv = view.current(plan['request']['inventory'], q['now'])
        lookup = {c.digest({k: f[k] for k in ('source','name')}): f['value'] for f in inv['fields']}
        expected = ordered([dict(name=m['output'], value=lookup[c.digest({k: m[k] for k in ('source','name')})]) for m in plan['request']['retained_fields']])
        sequence(output['fields']); need(output['fields'] == expected, 'export-redaction-leak-or-drift')
        raw = common.canonical_json({f['name']: f['value'] for f in expected})
        import hashlib
        need(output['content_digest'] == 'sha256:' + hashlib.sha256(raw).hexdigest() and output['byte_length'] == len(raw), 'export-output-bytes')
        return output

    def _eligibility_inputs(self, view, q):
        ctx = self._context(view, q); policy, profile = self._policy(view, q, q['policy'])
        need(q['now'] < q['expires_at'] <= policy['request']['expires_at'], 'export-eligibility-expired')
        plan = self._plan(view, q, q['plan'])
        self._privacy._classes(view.privacy, q, ctx, profile)
        pq = dict(q, context=q['privacy_context'])
        privacy, pc = self._privacy._access_allowed(view.privacy, pq, q['privacy'])
        need(pc['family'] == 'memory' and pc['action'] == 'export' and pc['operation_action'] == 'read', 'export-privacy-action')
        for field in ('scope','actor','asset','purpose','source_cut','sources','representation','destination','environment','operation'):
            need(pc[field] == ctx[field], 'export-privacy-context')
        need(pc['destination_scope'] == ctx['scope'], 'export-principal-profile')
        need(privacy['request']['classifications'] == q['classifications'], 'export-privacy-classification')
        outcomes = []
        for role in ('retention','content'):
            pred = view.current(q[role], q['now']); self._bound(pred, q)
            need(pred['classifications'] == q['classifications'], 'export-predicate-classification')
            outcomes.append(pred['outcome'])
        self._output(view, q, ctx, plan)
        if policy['request']['effect'] == 'no-export' or plan['outcome'] == 'denied' or 'denied' in outcomes: return 'denied'
        if policy['request']['effect'] == 'unknown' or plan['outcome'] != 'ready' or 'unresolved' in outcomes: return 'unresolved'
        return 'eligible'

    def _eligible(self, view, q):
        body = self.resolve(q['eligibility'], KINDS['eligibility']); original = body['request']
        need(self._heads['eligibility'].get(c.slot(q['context'])) == q['eligibility'] and body['outcome'] == 'eligible', 'export-eligibility-current')
        need(all(original[k] == q[k] for k in ('context','scope','actor')), 'export-consumer-binding')
        need(self._eligibility_inputs(view, dict(original, now=q['now'])) == 'eligible', 'export-eligibility-drift')
        return body

    def _issue(self, view, q, event, fresh):
        self._context(view, q)
        op = q['operation']; key = c.slot(q['context']); old = self._heads[op].get(key)
        need(q['expected'] == old, 'export-expected-current')
        outcome, reason = 'unresolved', 'required-current-input-unresolved'
        try:
            if op == 'policy':
                profile = self._profile(view, q)
                need(q['now'] < q['expires_at'] <= profile['expires_at'], 'export-policy-expired'); outcome = 'active'
            elif op == 'plan': outcome = self._plan_inputs(view, q)
            else: outcome = self._eligibility_inputs(view, q)
            reason = 'exact-current-inputs-' + outcome
        except Rejection as error: reason = error.code
        row = c.record(KINDS[op], c.digest(['ct25', KINDS[op], list(key)]),
            dict(issuer=q['issuer'], request=q, outcome=outcome, reason=reason, previous=old, event=event),
            str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); self._heads[op][key] = row['ref']
        return dict(decision=row['ref'], outcome=outcome)

    def _delegate(self, view, q, event, fresh):
        pq = q['privacy_request']; dq = pq.get('data_request'); guarded = dq is not None and dq['operation'] != 'classify'
        if not guarded:
            need(all(q[k] is None for k in ('context','eligibility','payload','delivery_key')), 'privacy-export-cycle')
        else:
            need(q['context'] is not None and q['eligibility'] is not None and q['payload'] is not None, 'export-decision-required')
            decision = self._eligible(view, q); eq = decision['request']; ctx = self._context(view, q)
            need(pq['context'] == eq['privacy_context'] and pq['privacy'] == eq['privacy'], 'export-privacy-binding')
            output = view.current(eq['output'], q['now']); exact = export_payload(ctx, output)
            need(q['payload'] == exact, 'export-payload-drift')
            # The actual CT15 operation is checked by CT22 too. Bind its payload
            # here to the independently checked complete export representation.
            adb = a.Database(view.db.data['authorization'], self._auth.schemas, self._auth._commercial.schemas)
            op = self._auth.current(adb, ctx['operation'], q['now'])
            need(op['payload_digest'] == c.digest(exact), 'export-operation-payload')
            if dq['operation'] == 'handle':
                need(dq['classifications'] == eq['classifications'], 'export-handling-classification')
                need(len(dq['predicates']) == len(d.ROLES), 'export-predicate-coverage')
            else:
                link = self._adapters.get(c.key(dq['handling'])); need(link is not None, 'export-handling-binding-missing')
                binding = self.resolve(link, 'export-handling-binding')
                need(binding['eligibility'] == q['eligibility'] and binding['payload'] == exact and binding['privacy'] == pq['privacy'], 'export-handling-drift')
            if dq['operation'] == 'consume':
                need(q['delivery_key'] is not None, 'export-delivery-key-required')
                need((pq['issuer'], pq['idempotency']) not in self._privacy._replays and
                     (dq['issuer'], dq['idempotency']) not in self._data._replays and
                     dq['authorization_request']['idempotency'] not in self._auth._replays, 'historical-consumption-not-fresh')
                delivery_key = c.digest([q['scope'], q['actor'], q['delivery_key']])
                need(delivery_key not in self._deliveries or self._deliveries[delivery_key] == exact, 'export-retry-payload-drift')
            else: need(q['delivery_key'] is None, 'export-unexpected-delivery-key')
        result = self._privacy.apply(dict(database=privacy_db(view.db.data), request=pq, payload_digest=c.digest(pq)))
        self._data, self._auth = self._privacy._data, self._privacy._auth
        outer = dict(privacy_result=result)
        if guarded and dq['operation'] == 'handle':
            handling = result['data_result']['decision']; old = self._adapters.get(c.key(handling))
            body = dict(issuer='BP03R2-Export', context=q['context'], eligibility=q['eligibility'],
                handling=handling, privacy=pq['privacy'], payload=exact, predicate=dq['predicates'][2])
            if old is not None:
                prior = self.resolve(old, 'export-handling-binding')
                need(all(prior[k] == value for k, value in body.items()), 'export-handling-rebind')
            else:
                row = c.record('export-handling-binding', c.digest(['ct25.binding', handling]), dict(body, event=event))
                fresh.append(row); self._adapters[c.key(handling)] = row['ref']
        if guarded and dq['operation'] == 'consume':
            need(result['data_result'].get('fixture_action_consumable') is True, 'export-action-not-consumable')
            self._deliveries[delivery_key] = copy.deepcopy(exact)
            row = c.record('export-execution-reference', c.digest(['ct25.execution', event]), dict(
                issuer='CT25-Adapter', context=q['context'], eligibility=q['eligibility'], payload=exact,
                delivery_key=q['delivery_key'], consumption=result['data_result'], event=event))
            fresh.append(row); outer['execution'] = row['ref']
        return outer

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('export-event', c.digest(['ct25.event', q['issuer'], q['idempotency']]),
                         dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]
        if q['operation'] in KINDS: result = self._issue(view, q, event['ref'], fresh)
        elif q['operation'] == 'consume-export':
            self._eligible(view, q); result = dict(fixture_export_consumable=True, eligibility=q['eligibility'])
        else: result = self._delegate(view, q, event['ref'], fresh)
        fresh.append(c.record('export-publication-intent', c.digest(['ct25.publication', q['issuer'], q['idempotency']]),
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
    ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Redaction and export', None),
    ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Transformation operation lifecycle and semantic completion', '## Skill package content identity and classification'),
    ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Observability policy and telemetry non-authority', '## ReliabilityProfile and technology hypotheses'),
    ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03R2-004-R2 -->', '<!-- ADR-CANONICAL-END:ADR-BP03R2-004-R2 -->'))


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
    from test_export_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
