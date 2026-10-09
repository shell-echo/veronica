#!/usr/bin/env python3
"""Finite consent projection/privacy owners and a directed CT22 consumer adapter."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'data_handling_v1/schemas/data_handling.schema.json', '1cfdeff833984e737d05716aa17a5d856338d7b70ad1a2607e0a61d1b84c7b65')
d = launcher.load_checked('_ct23_data', ROOT.parent / 'data_handling_v1/validate_data_handling.py', 'fbfb0206214410cbc188d1e92f35896567d234fc2e152b4166810bc4083fe921')
u, a, c, common, need, Rejection = d.u, d.a, d.c, d.common, d.need, d.Rejection
input_cut, bounded, ordered, sequence = d.input_cut, d.bounded, d.ordered, d.sequence
NO_GRANTS = dict(d.NO_GRANTS, consent=False, visibility=False, lifecycle=False)
DATA_KINDS = {'data-subject', 'data-registry', 'classification-evidence', 'classifier-policy',
              'handling-context', 'handling-policy', 'data-predicate'}
ACTIONS = {'conversation': ('read', 'append', 'branch', 'share', 'revoke'),
           'memory': ('store', 'retrieve', 'merge', 'reuse', 'export')}


def tenant(scope):
    return {k: v for k, v in dict(scope, kind='tenant').items() if k != 'principal'}


def data_db(db):
    return dict(records=[r for r in db['records'] if r['ref']['kind'] in DATA_KINDS],
                current=[r for r in db['current'] if r['kind'] in DATA_KINDS], authorization=db['authorization'])


class Schemas(d.Schemas):
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/privacy.schema.json')
        need(data.get('$id') == 'urn:veronica:ct23:unissued:privacy' and data.get('$schema') == common.DIALECT, 'schema-identity')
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


class View(d.View):
    @staticmethod
    def slot(ref, p):
        if ref['kind'] == 'privacy-context': return ref['kind'], c.digest([list(c.slot(p['asset'])), p['purpose'], p['action']])
        if ref['kind'] == 'consent-source':
            return ref['kind'], c.digest([p['issuer'], list(c.slot(p['subject'])), p['purpose'], p['action']])
        if ref['kind'] in ('privacy-profile', 'consent-cut', 'consent-verification'):
            return ref['kind'], c.slot(p['context'])
        if ref['kind'] == 'basis-projection': return ref['kind'], c.digest([list(c.slot(p['context'])), p['kind']])
        return d.View.slot(ref, p)


class Model(u.Model):
    def __init__(self, source_history, authorization_history, data_history=(), history=(), schemas=None):
        super().__init__(source_history, authorization_history)
        need(type(data_history) in (list, tuple) and len(data_history) <= 64, 'data-history-limit')
        need(sum(bounded(e, 'envelope') for e in data_history) <= 8 * 1024 * 1024, 'data-history-size')
        data_schemas = d.Schemas()
        for e in data_history: data_schemas.check(e)
        need(all(e['request']['operation'] == 'classify' for e in data_history), 'bootstrap-privacy-bypass')
        self._data = d.Model(source_history, authorization_history, data_history, schemas=data_schemas)
        self._auth = self._data._auth
        self.schemas = schemas or Schemas()
        self._base = c.digest(['ct23', self._base, a.base_digest(data_history)])
        self._initial_data = copy.deepcopy(data_history)
        self._bindings.update(self._data._bindings)
        self._consents, self._policies, self._bases, self._accesses, self._adapters = {}, {}, {}, {}, {}
        self._identities, self._source_claims = {}, {}
        self._now = max(self._now, self._data._now)
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        need(sum(bounded(e, 'envelope') for e in history) <= 8 * 1024 * 1024, 'history-size')
        for e in history: self.schemas.check(e)
        for e in history:
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), consents=list(self._consents.values()),
            policies=list(self._policies.values()), bases=list(self._bases.values()), access=list(self._accesses.values()),
            adapters=list(self._adapters.values()), now=self._now, source_base=self._base, data=self._data.snapshot()))

    def _decode(self, envelope):
        result = super()._decode(envelope)
        e, q, db, adb = result
        for row in db.data['records']:
            p = row['payload']
            if row['ref']['kind'] == 'privacy-context':
                adb.lineage.scope(p['destination_scope'])
                need(p['scope']['kind'] == p['destination_scope']['kind'] == 'principal' and
                     adb.lineage.actor_scope(p['actor']) == p['scope'], 'privacy-owner-lineage')
            if row['ref']['kind'] == 'privacy-profile':
                for actor in p['actors']: adb.lineage.actor(actor)
        if q['operation'] == 'data':
            dq = q['data_request']
            self._data.schemas.check(dict(database=data_db(e['database']), request=dq, payload_digest=c.digest(dq)))
            need((dq['scope'], dq['actor'], dq['now']) == (q['scope'], q['actor'], q['now']), 'data-request-binding')
        return result

    def _prepare(self, envelope, decoded=None):
        e, q, prior, adb, bindings = super()._prepare(envelope, decoded)
        view = View(prior.db, self._observed, self._slots)
        view.identities = copy.deepcopy(self._identities)
        view.source_claims = copy.deepcopy(self._source_claims)
        view.data_identities, view.retired = copy.deepcopy(self._data._identities), set(self._data._retired)
        for row in view.db.data['records']:
            ref, p = row['ref'], row['payload']
            if ref['kind'] == 'data-subject':
                identity, permanent = c.slot(ref), [p['scope'], p['actor'], p['representation']]
                need(identity not in view.data_identities or view.data_identities[identity] == permanent, 'data-identity-recycle')
                view.data_identities[identity] = permanent
            if ref['kind'] == 'data-registry': view.retired.update(tuple(x) for x in p['retired'])
            if ref['kind'] not in ('privacy-context', 'consent-source'): continue
            fields = ('scope', 'actor', 'asset', 'family', 'purpose', 'action') if ref['kind'] == 'privacy-context' else (
                'issuer', 'scope', 'actor', 'authority', 'subject', 'purpose', 'action')
            value = [list(c.slot(p[k])) if k in ('asset', 'subject') else p[k] for k in fields]; key = c.slot(ref)
            need(key not in view.identities or view.identities[key] == value, 'privacy-identity-recycle')
            view.identities[key] = value
            if ref['kind'] == 'consent-source':
                claim = c.digest([p['issuer'], p['idempotency']])
                view.source_claims.setdefault(claim, set()).add(ref['digest'])
        return e, q, view, adb, bindings

    def _context(self, view, q):
        need(q['context'] is not None and q['context']['kind'] == 'privacy-context', 'privacy-context-required')
        p = view.current(q['context'], q['now'])
        need(p['asset']['kind'] == p['family'] and p['action'] in ACTIONS[p['family']], 'privacy-action-family')
        read = p['action'] in ('read', 'retrieve', 'reuse', 'export')
        need(p['operation_action'] == ('read' if read else 'write'), 'privacy-operation-action')
        sequence(p['sources']); need(p['sources'], 'privacy-source-coverage')
        need(p['state'] == 'active', 'privacy-context-revoked')
        return p

    @staticmethod
    def _owner(ctx, q):
        need((ctx['scope'], ctx['actor']) == (q['scope'], q['actor']), 'privacy-owner-request')

    @staticmethod
    def _bound(p, ctx):
        need((p['scope'], p['actor']) == (ctx['scope'], ctx['actor']), 'privacy-source-lineage')

    def _consent_inputs(self, view, q):
        ctx = self._context(view, q); self._owner(ctx, q)
        cut = view.current(q['cut'], q['now']); check = view.current(q['verification'], q['now'])
        self._bound(cut, ctx); self._bound(check, ctx)
        issuer = ctx['scope']['business_application']
        need(cut['context'] == check['context'] == q['context'] and cut['issuer'] == issuer, 'consent-cut-binding')
        need(len(cut['heads']) == 1, 'consent-current-conflict')
        need(check['cut'] == q['cut'] and check['sources'] == cut['heads'] and
             check['verified_issuer'] == issuer and check['result'] == 'verified', 'consent-unverified')
        ref = cut['heads'][0]; source = view.current(ref, q['now'])
        self._bound(source, ctx)
        need((source['issuer'], source['subject'], source['source_cut'], source['sources'], source['purpose'], source['action']) ==
             (issuer, ctx['asset'], ctx['source_cut'], ctx['sources'], ctx['purpose'], ctx['action']), 'consent-source-binding')
        prior = ref; seen = set()
        while prior is not None:
            need(c.key(prior) not in seen and len(seen) < 64, 'consent-predecessor-cycle'); seen.add(c.key(prior))
            body = view.db.resolve(prior, 'consent-source'); previous = body['previous']
            need(len(view.source_claims[c.digest([body['issuer'], body['idempotency']])]) == 1, 'consent-source-idempotency-conflict')
            if int(prior['revision']) == 1: need(previous is None, 'consent-initial-predecessor')
            else:
                need(previous is not None and c.slot(previous) == c.slot(prior) and int(previous['revision']) + 1 == int(prior['revision']), 'consent-predecessor')
            prior = previous
        return dict(source=ref, status=source['status'], authority=source['authority'], watermark=q['cut'])

    def _profile(self, view, q):
        ctx = self._context(view, q); self._owner(ctx, q)
        p = view.current(q['profile'], q['now'])
        need(p['scope'] == tenant(ctx['scope']) and p['actor'] == ctx['actor'] and p['context'] == q['context'], 'privacy-profile-binding')
        need(p['state'] == 'accepted', 'privacy-profile-unaccepted')
        for values in (p['actors'], p['classes'], p['mappings']): sequence(values)
        need(p['actors'] and p['classes'] and p['mappings'], 'privacy-profile-empty')
        need(len({x['kind'] for x in p['mappings']}) == len(p['mappings']), 'privacy-mapping-conflict')
        return p

    def _policy(self, view, q):
        p = self.resolve(q['policy'], 'privacy-policy-revision'); original = p['request']
        need(self._policies.get(c.slot(q['context'])) == q['policy'] and p['outcome'] == 'active', 'privacy-policy-current')
        need(original['context'] == q['context'], 'privacy-policy-context')
        profile = self._profile(view, dict(original, now=q['now']))
        need(q['actor'] in profile['actors'], 'privacy-actor-not-mapped')
        return p, profile

    def _basis_inputs(self, view, q):
        ctx = self._context(view, q); policy, profile = self._policy(view, q)
        mappings = [m for m in profile['mappings'] if m['kind'] == q['kind']]
        need(len(mappings) == 1, 'privacy-basis-kind-unmapped'); mapping = mappings[0]
        if mapping['projection'] == 'consent':
            snapshot = self.resolve(q['projection'], 'consent-status-snapshot')
            need(self._consents.get(c.slot(q['context'])) == q['projection'] and snapshot['outcome'] == 'verified', 'consent-snapshot-current')
            original = snapshot['request']
            need(original['context'] == q['context'], 'consent-snapshot-context')
            current = self._consent_inputs(view, dict(original, now=q['now']))
            need(current == snapshot['source'] and current['authority'] == mapping['authority'], 'consent-snapshot-drift')
            state = {'granted': 'applicable', 'withdrawn': 'denied', 'unknown': 'unresolved'}[current['status']]
        else:
            need(q['projection']['kind'] == 'basis-projection', 'basis-projection-kind')
            projection = view.current(q['projection'], q['now']); self._bound(projection, ctx)
            need((projection['context'], projection['kind'], projection['authority'], projection['verification']) ==
                 (q['context'], q['kind'], mapping['authority'], 'verified'), 'basis-projection-binding')
            state = projection['outcome']
        effect = policy['request']['effect']
        return 'unresolved' if effect == 'unknown' else 'denied' if effect == 'deny' else state

    def _basis_key(self, q): return c.digest([list(c.slot(q['context'])), q['actor'], q['kind']])

    def _basis(self, view, q):
        p = self.resolve(q['basis'], 'privacy-basis-decision'); original = p['request']
        need(self._bases.get(self._basis_key(original)) == q['basis'], 'privacy-basis-current')
        need((original['context'], original['scope'], original['actor'], original['policy']) ==
             (q['context'], q['scope'], q['actor'], q['policy']), 'privacy-basis-binding')
        state = self._basis_inputs(view, dict(original, now=q['now']))
        need(state == p['outcome'], 'privacy-basis-drift')
        return p

    def _classes(self, view, q, ctx, profile):
        sequence(q['classifications']); refs, classes = [], []
        database = c.Database(data_db(view.db.data), self._data.schemas)
        current = d.View(database, self._data._observed, self._data._slots)
        current.retired = view.retired
        owner = dict(q, scope=ctx['scope'], actor=ctx['actor'])
        for entry in q['classifications']:
            ref, outputs = self._data._classified(current, entry['decision'], owner)
            need(outputs == entry['outputs'], 'privacy-classification-output')
            subject = current.current(ref, q['now'])
            need((subject['scope'], subject['actor'], subject['source_cut'], subject['representation']) ==
                 (ctx['scope'], ctx['actor'], ctx['source_cut'], ctx['representation']), 'privacy-classification-source')
            refs.append(ref); classes.extend(outputs)
        need(len({c.slot(x) for x in refs}) == len(refs) and ordered(refs) == ctx['sources'], 'privacy-classification-coverage')
        need(all(x in profile['classes'] for x in classes), 'privacy-class-unmapped')

    def _access_key(self, ctx): return c.digest([ctx['family'], list(c.slot(ctx['asset'])), ctx['purpose']])

    def _access_inputs(self, view, q):
        ctx = self._context(view, q)
        # This finite profile permits explicit same-Tenant cross-Principal predicates.
        if not tenant(ctx['scope']) == tenant(q['scope']) == tenant(ctx['destination_scope']): return 'denied'
        policy, profile = self._policy(view, q)
        if policy['request']['effect'] != 'allow':
            return 'denied' if policy['request']['effect'] == 'deny' else 'unresolved'
        basis = self._basis(view, q)
        if basis['outcome'] != 'applicable': return basis['outcome']
        self._classes(view, q, ctx, profile)
        return {'allow': 'allowed', 'deny': 'denied', 'unknown': 'unresolved'}[policy['request']['effect']]

    def _access_allowed(self, view, q, ref):
        ctx = self._context(view, q)
        kind = 'conversation-privacy-access' if ctx['family'] == 'conversation' else 'memory-privacy-use'
        p = self.resolve(ref, kind); original = p['request']
        need(self._accesses.get(self._access_key(ctx)) == ref and p['outcome'] == 'allowed', 'privacy-access-current')
        need((original['context'], original['scope'], original['actor']) == (q['context'], q['scope'], q['actor']), 'privacy-consumer-binding')
        need(self._access_inputs(view, dict(original, now=q['now'])) == 'allowed', 'privacy-access-drift')
        return p, ctx

    def _issue(self, view, q, event, fresh):
        op = q['operation']; context = view.db.resolve(q['context'], 'privacy-context')
        if op == 'project-consent': heads, key, kind = self._consents, c.slot(q['context']), 'consent-status-snapshot'
        elif op == 'policy': heads, key, kind = self._policies, c.slot(q['context']), 'privacy-policy-revision'
        elif op == 'basis': heads, key, kind = self._bases, self._basis_key(q), 'privacy-basis-decision'
        else:
            heads, key = self._accesses, self._access_key(context)
            kind = 'conversation-privacy-access' if context['family'] == 'conversation' else 'memory-privacy-use'
        old = heads.get(key); need(q['expected'] == old, 'privacy-expected-current')
        outcome, reason, source = 'unresolved', 'required-current-input-unresolved', None
        try:
            if op == 'project-consent': source = self._consent_inputs(view, q); outcome = 'verified'
            elif op == 'policy': self._profile(view, q); outcome = 'active'
            elif op == 'basis': outcome = self._basis_inputs(view, q)
            else: outcome = self._access_inputs(view, q)
            reason = 'exact-current-inputs-' + outcome
        except Rejection as error: reason = error.code
        body = dict(issuer=q['issuer'], request=q, outcome=outcome, reason=reason, previous=old, event=event)
        if op == 'project-consent': body['source'] = source
        row = c.record(kind, c.digest(['ct23', kind, list(key) if type(key) is tuple else key]), body, str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); heads[key] = row['ref']
        if (source is not None and source['status'] == 'withdrawn') or (op == 'access' and outcome == 'allowed' and context['action'] == 'revoke'):
            fresh.append(c.record('privacy-lifecycle-obligation', c.digest(['ct23.lifecycle', row['ref']]),
                dict(issuer=q['issuer'], subject=context['asset'], source_cut=context['source_cut'], decision=row['ref'],
                     scope=context['scope'], reason='withdrawal-or-revocation-evaluation-required', event=event)))
        return dict(decision=row['ref'], outcome=outcome)

    def _delegate(self, view, q, event, fresh):
        dq = q['data_request']; database = data_db(view.db.data)
        if dq['operation'] == 'consume':
            # An exact outer replay is historical (handled by apply). A fresh
            # consumer cannot turn a nested historical receipt into a new check.
            need((dq['issuer'], dq['idempotency']) not in self._data._replays and
                 dq['authorization_request']['idempotency'] not in self._auth._replays,
                 'historical-consumption-not-fresh')
        if dq['operation'] == 'classify':
            need(q['privacy'] is None and q['context'] is None, 'classification-privacy-cycle')
        else:
            p, ctx = self._access_allowed(view, q, q['privacy'])
            self._owner(ctx, q)  # CT22's unchanged same-Principal profile.
            data_context = view.current(dq['context'], q['now'])
            need(data_context['subject'] == ctx['operation'] and data_context['action'] == ctx['operation_action'], 'privacy-operation-binding')
            for name in ('scope', 'actor', 'purpose', 'source_cut', 'sources', 'representation', 'destination', 'environment'):
                need(data_context[name] == ctx[name], 'privacy-handling-context')
            if dq['operation'] == 'handle':
                need(len(dq['predicates']) == len(d.ROLES), 'privacy-data-predicate-coverage')
                need(dq['classifications'] == p['request']['classifications'], 'privacy-handling-classification')
            else:
                link = self._adapters.get(c.key(dq['handling']))
                need(link is not None, 'privacy-handling-binding-missing')
                binding = self.resolve(link, 'privacy-handling-binding')
                need((binding['privacy'], binding['context']) == (q['privacy'], q['context']), 'privacy-handling-drift')
        result = self._data.apply(dict(database=database, request=dq, payload_digest=c.digest(dq)))
        self._auth = self._data._auth
        if dq['operation'] == 'handle':
            old = self._adapters.get(c.key(result['decision']))
            if old is not None:
                p = self.resolve(old, 'privacy-handling-binding')
                need((p['privacy'], p['context']) == (q['privacy'], q['context']), 'privacy-handling-rebind')
            else:
                row = c.record('privacy-handling-binding', c.digest(['ct23.binding', result['decision']]),
                    dict(issuer='BP03R2-Privacy', handling=result['decision'], privacy=q['privacy'], context=q['context'],
                         predicate=dq['predicates'][0], event=event))
                fresh.append(row); self._adapters[c.key(result['decision'])] = row['ref']
        return dict(data_result=result)

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('privacy-event', c.digest(['ct23.event', q['issuer'], q['idempotency']]),
                         dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]
        if q['operation'] == 'data': result = self._delegate(view, q, event['ref'], fresh)
        elif q['operation'] == 'consume-privacy':
            self._access_allowed(view, q, q['privacy']); result = dict(fixture_privacy_consumable=True, privacy=q['privacy'])
        else: result = self._issue(view, q, event['ref'], fresh)
        fresh.append(c.record('privacy-publication-intent', c.digest(['ct23.publication', q['issuer'], q['idempotency']]),
                             dict(issuer=q['issuer'], event=event['ref'], facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        for key, digest in self._data._bindings.items():
            need(key not in bindings or bindings[key] == digest, 'data-reference-rebind'); bindings[key] = digest
        self._bindings, self._slots, self._identities = bindings, view.slots, view.identities
        self._source_claims = view.source_claims
        self._data._identities, self._data._retired = view.data_identities, view.retired
        for row in view.db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref), 0), int(ref['revision']))
            if ref['kind'] in DATA_KINDS:
                self._data._observed[c.slot(ref)] = max(self._data._observed.get(c.slot(ref), 0), int(ref['revision']))
        self._data._slots = d.View(c.Database(data_db(view.db.data), self._data.schemas), self._data._observed, self._data._slots).slots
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


SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md', '5e8efabbf02e6c52d7de6e9027db8ae3763e36df23ceaa2bb647d72904ea1d3f', '## Authority allocation', '## Retention, hold, and deletion'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03R2-002-R2 -->', '<!-- ADR-CANONICAL-END:ADR-BP03R2-002-R2 -->'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'))


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode(); tail = text.split(start, 1)[1]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=start + tail.split(end, 1)[0]))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')
    d.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_privacy_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
