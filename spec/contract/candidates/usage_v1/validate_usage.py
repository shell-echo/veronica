#!/usr/bin/env python3
"""Bounded technical accounting oracle; no live accounting or external effects."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'authorization_v1/schemas/authorization.schema.json', '54f25a9d090f74be8b2c59a4adb2287d8bfba0533e5ffee3192b4ea840c3c3af')
a = launcher.load_checked('_ct18_authorization', ROOT.parent / 'authorization_v1/validate_authorization.py', 'a5f0849da492229b92d919cd30ef2381fa2d9db2972aff281bb3b392807370d9')
c, common, need, Rejection = a.c, a.common, a.need, a.Rejection
NO_GRANTS = dict(a.NO_GRANTS, budget=False, settlement=False, no_usage_attested=False,
                 commercial_balance=False, durable_application=False)


def bounded(value, definition):
    if definition not in ('envelope', 'database'):
        common.json_value(value)
        return len(common.canonical_json(value))
    total = 0
    def charge(x):
        nonlocal total
        common.json_value(x); total += len(common.canonical_json(x))
        need(total <= 512 * 1024, 'envelope-limit')
    if definition == 'envelope':
        need(type(value) is dict and set(value) == {'database', 'request', 'payload_digest'}, 'envelope-shape')
        charge(value['request']); charge(value['payload_digest']); value = value['database']
    need(type(value) is dict and set(value) == {'records', 'current', 'authorization'}, 'database-shape')
    need(type(value['records']) is list and len(value['records']) <= 64, 'row-limit')
    for row in value['records']: charge(row)
    charge(value['current']); total += a.bounded(value['authorization'], 'database')
    need(total <= 512 * 1024, 'envelope-limit')
    return total


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/usage.schema.json')
        need(data.get('$id') == 'urn:veronica:ct18:unissued:usage' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x:
                    need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)

    def check(self, value, definition='envelope'):
        bounded(value, definition)
        need(definition in self.validator.schema['$defs'], 'schema-definition')
        validator = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(validator.iter_errors(value), None) is None, 'schema')
        c.labels(value)
        def labels(x):
            if type(x) is dict:
                for k, child in x.items():
                    if k in ('name', 'purpose', 'reason', 'occurrence', 'duplicate_key', 'conflict_key'):
                        common.identity_parts(['ct18.label', k, child])
                    labels(child)
            elif type(x) is list:
                for child in x: labels(child)
        labels(value)


def semantic(q):
    return {k: v for k, v in q.items() if k not in ('policy', 'expected', 'idempotency', 'now', 'source_base', 'input_cut')}


def input_cut(db, base):
    return c.digest(dict(records=sorted(c.digest(r) for r in db['records']), current=a.a.ordered(db['current']),
                         authorization=a.input_cut(db['authorization'], base)))


def occurrence(projection, name):
    # This finite profile has one dimension/unit for each operation occurrence.
    return c.digest([projection, name])


class View:
    def __init__(self, db, observed, slots):
        self.db, self.observed, self.slots = db, observed, copy.deepcopy(slots)
        for row in db.data['records']:
            self.slots.setdefault(self.slot(row['ref'], row['payload']), set()).add(c.slot(row['ref']))

    @staticmethod
    def slot(ref, p):
        kind = ref['kind']
        if kind == 'accounting-authority': return kind, c.digest(p['scope'])
        if kind == 'accounting-policy': return kind, p['request_digest']
        if kind == 'accounting-context': return kind, c.digest(p['subject'])
        if kind in ('operation-commitment', 'settlement-status'): return kind, c.digest(p['projection'])
        if kind in ('application-observation', 'application-reconciliation'): return kind, c.digest(p['attempt'])
        return c.slot(ref)

    def current(self, ref, now):
        p = self.db.resolve(ref, current=True)
        high = max(int(r['ref']['revision']) for r in self.db.data['records'] if c.slot(r['ref']) == c.slot(ref))
        need(int(ref['revision']) == high and high >= self.observed.get(c.slot(ref), 0), 'observed-rollback')
        need(self.slots[self.slot(ref, p)] == {c.slot(ref)}, 'current-identity-conflict')
        a.a.valid_time(p, now)
        return p


class Model:
    def __init__(self, source_history, authorization_history, history=(), schemas=None):
        self.schemas = schemas or Schemas()
        self._auth = a.Model(source_history, authorization_history)
        self._source, self._bootstrap = copy.deepcopy(source_history), copy.deepcopy(authorization_history)
        self._base = c.digest(['ct18', a.base_digest(source_history), a.base_digest(authorization_history)])
        self._records, self._projections, self._observations, self._sources = {}, {}, {}, {}
        self._source_versions, self._decisions, self._allowed = {}, {}, {}
        self._applications, self._entries, self._claims, self._watermarks = {}, {}, {}, {}
        self._observed, self._slots, self._history, self._replays = {}, {}, [], {}
        self._bindings = dict(self._auth._bindings)
        self._now, self._bytes = self._auth._now, 0
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        total = 0
        for e in history:
            self.schemas.check(e); total += bounded(e, 'envelope')
            need(total <= 8 * 1024 * 1024, 'history-size')
        for e in history:
            need((e['request']['issuer'], e['request']['idempotency']) not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def history(self): return copy.deepcopy(self._history)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), projections=list(self._projections.values()),
            observations=list(self._observations.values()), decisions=list(self._decisions.values()),
            applications=list(self._applications.values()), entries=list(self._entries.values()),
            claims=list(self._claims.values()), watermarks=list(self._watermarks.values()), now=self._now, source_base=self._base))

    def resolve(self, ref, kind):
        row = self._records.get(c.key(ref))
        need(ref['kind'] == kind and row is not None and row['ref'] == ref, 'owned-reference')
        return copy.deepcopy(row['payload'])

    def _decode(self, envelope):
        """Validate self-contained bytes without consulting newer model knowledge."""
        self.schemas.check(envelope); e = copy.deepcopy(envelope); q = e['request']
        db = c.Database(e['database'], self.schemas)
        adb = a.Database(e['database']['authorization'], self._auth.schemas, self._auth._commercial.schemas)
        need(q['source_base'] == self._base and q['input_cut'] == input_cut(e['database'], self._base), 'input-binding')
        need(e['payload_digest'] == c.digest(q), 'payload-digest')
        adb.lineage.scope(q['scope']); adb.lineage.actor(q['actor'])
        for row in db.data['records']:
            if 'scope' in row['payload']: adb.lineage.scope(row['payload']['scope'])
            if 'actor' in row['payload']: adb.lineage.actor(row['payload']['actor'])
        need(q['scope']['kind'] == 'principal' and q['actor']['kind'] == 'tenant_principal', 'actor-profile')
        acting = adb.lineage.actor_scope(q['actor'])
        need(all(q['scope'][k] == acting[k] for k in ('business_application', 'client_application', 'tenant', 'principal')), 'actor-lineage')
        return e, q, db, adb

    def _prepare(self, envelope, decoded=None):
        e, q, db, adb = decoded if decoded is not None else self._decode(envelope)
        if self._auth._commercial._lineage is not None: self._auth._commercial._lineage.preserved_by(adb.lineage)
        self._auth.knowledge(adb); self._auth._commercial.evidence_bindings(adb.commercial)
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        view = View(db, self._observed, self._slots)
        view.sources, view.source_versions = copy.deepcopy(self._sources), copy.deepcopy(self._source_versions)
        for row in db.data['records']:
            if row['ref']['kind'] != 'source-evidence': continue
            source = row['payload']; identity, version = c.slot(source['source']), c.key(source['source'])
            immutable = [source['scope'], source['source_class'], source['collector']]
            need(identity not in view.sources or view.sources[identity] == immutable, 'source-identity-recycle')
            need(version not in view.source_versions or view.source_versions[version] == source, 'source-version-rebind')
            view.sources[identity], view.source_versions[version] = immutable, source
        return e, q, view, adb, bindings

    def _policy(self, view, q):
        authority = view.current(q['authority'], q['now']); policy = view.current(q['policy'], q['now'])
        need(authority['state'] == 'active' and (authority['scope'], authority['actor']) == (q['scope'], q['actor']), 'accounting-authority')
        need((policy['authority'], policy['scope'], policy['actor'], policy['request_digest']) ==
             (q['authority'], q['scope'], q['actor'], c.digest(semantic(q))), 'accounting-policy-binding')
        return policy

    def _projection(self, ref, q):
        p = self.resolve(ref, 'technical-operation')
        need((p['scope'], p['actor']) == (q['scope'], q['actor']), 'projection-lineage')
        return p

    def _project(self, view, adb, q, event, fresh):
        need(self._policy(view, q)['effect'] == 'allow', 'projection-policy')
        decision = self._auth.resolve(q['authorization'], ('authorization-decision',))
        need(self._auth._decisions.get(c.slot(q['subject'])) == q['authorization'] and decision['outcome'] == 'authorized', 'operation-not-authorized')
        need((decision['subject'], decision['scope'], decision['actor']) == (q['subject'], q['scope'], q['actor']), 'authorization-binding')
        original = self._auth.resolve(decision['request'], ('authorization-request',))['request']
        need(self._auth.evaluate(adb, original, q['now'])[0] == 'authorized', 'authorization-input-drift')
        op = self._auth.current(adb, q['subject'], q['now']); context = view.current(q['context'], q['now'])
        need((context['subject'], context['scope'], context['actor'], context['capability'], context['purpose'], context['source_cut'], context['state']) ==
             (q['subject'], q['scope'], q['actor'], op['capability'], op['purpose'], op['source_cut'], 'active'), 'operation-context-binding')
        need(c.slot(q['subject']) not in self._projections, 'projection-already-exists')
        payload = dict(issuer='BP03R1-Usage', scope=q['scope'], actor=q['actor'], subject=q['subject'], workorder=op['workorder'], run=op['run'],
            authorization=q['authorization'], capability=op['capability'], provider=context['provider'], purpose=op['purpose'],
            attempt=context['attempt'], source_cut=context['source_cut'], context=q['context'], authority=q['authority'], policy=q['policy'], event=event)
        row = c.record('technical-operation', c.digest(['ct18.operation', list(c.slot(q['subject']))]), payload)
        fresh.append(row); self._projections[c.slot(q['subject'])] = row['ref']
        return dict(projection=row['ref'])

    def _register(self, view, q, event, fresh):
        self._projection(q['projection'], q)
        need(self._policy(view, q)['effect'] == 'allow', 'registration-policy')
        source = view.db.resolve(q['evidence'])
        need((source['projection'], source['scope']) == (q['projection'], q['scope']), 'source-boundary')
        need(source['conflict_key'] == occurrence(q['projection'], source['occurrence']), 'source-conflict-key')
        a.exact_set(source['provenance']); need(source['provenance'], 'source-provenance')
        identity = c.slot(source['source'])
        immutable = [source['scope'], source['source_class'], source['collector']]
        need(identity not in self._sources or self._sources[identity] == immutable, 'source-identity-recycle')
        version = c.key(source['source'])
        need(version not in self._source_versions or self._source_versions[version] == source, 'source-version-rebind')
        duplicate = c.digest([list(identity), source['duplicate_key']])
        old = self._observations.get(duplicate)
        if old is not None:
            need(self.resolve(old, 'usage-observation')['source'] == source, 'source-duplicate-conflict')
            return dict(observation=old)
        row = c.record('usage-observation', c.digest(['ct18.observation', duplicate]), dict(issuer='BP03R1-Usage', source=source, evidence=q['evidence'], event=event))
        fresh.append(row); self._observations[duplicate] = row['ref']
        self._sources[identity], self._source_versions[version] = immutable, source
        return dict(observation=row['ref'])

    def _recognition_inputs(self, view, q):
        self._projection(q['projection'], q); policy = self._policy(view, q)
        dimension, unit = view.current(q['dimension'], q['now']), view.current(q['unit'], q['now'])
        need(dimension['state'] == unit['state'] == 'active' and dimension['scope'] == unit['scope'] == q['scope'], 'dimension-unit-scope')
        need(unit['dimension'] == q['dimension'] and q['quantity']['scale'] == unit['scale'], 'unit-normalization-required')
        commitment = view.current(q['commitment'], q['now']); settlement = view.current(q['settlement'], q['now'])
        need((commitment['projection'], commitment['scope'], commitment['source_cut']) ==
             (q['projection'], q['scope'], q['source_cut']), 'commitment-binding')
        need((settlement['projection'], settlement['scope']) == (q['projection'], q['scope']), 'settlement-binding')
        need(commitment['state'] == 'committed' and settlement['state'] == 'open', 'commitment-or-settlement-unresolved')
        sources = [self.resolve(ref, 'usage-observation')['source'] for ref in q['sources']]
        a.exact_set(q['sources']); need(sources, 'missing-sources')
        complete = [ref for ref in self._observations.values() if
            (self.resolve(ref, 'usage-observation')['source']['projection'], self.resolve(ref, 'usage-observation')['source']['occurrence']) ==
            (q['projection'], q['occurrence'])]
        need(q['sources'] == a.a.ordered(complete), 'incomplete-source-set')
        for source in sources:
            need((source['projection'], source['scope'], source['occurrence'], source['dimension'], source['unit'], source['source_cut'], source['quantity']) ==
                 (q['projection'], q['scope'], q['occurrence'], q['dimension'], q['unit'], q['source_cut'], q['quantity']), 'source-conflict-or-boundary')
        return policy

    def _recognize(self, view, q, event, fresh):
        key = occurrence(q['projection'], q['occurrence'])
        binding = dict(semantic(q), policy=q['policy'])
        old = self._decisions.get(key)
        if key in self._allowed:
            previous = self.resolve(self._allowed[key], 'usage-recognition')
            need(previous['binding'] == binding, 'original-already-authorized')
            return dict(decision=self._allowed[key], outcome='allowed', historical=True)
        need(q['expected'] == old and key not in self._entries, 'recognition-expected-current')
        outcome, reason = 'unresolved', 'required-current-input-unresolved'
        try:
            policy = self._recognition_inputs(view, q)
            outcome = {'allow': 'allowed', 'deny': 'denied', 'unknown': 'unresolved'}[policy['effect']]
            reason = policy['reason']
        except Rejection: pass
        row = c.record('usage-recognition', c.digest(['ct18.recognition', key]), dict(issuer='BP03R1-Usage', binding=binding,
            outcome=outcome, reason=reason, previous=old, event=event), str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); self._decisions[key] = row['ref']
        if outcome == 'allowed': self._allowed[key] = row['ref']
        return dict(decision=row['ref'], outcome=outcome)

    def _allowed_decision(self, ref, q):
        decision = self.resolve(ref, 'usage-recognition'); b = decision['binding']
        key = occurrence(b['projection'], b['occurrence'])
        need(self._decisions.get(key) == self._allowed.get(key) == ref and decision['outcome'] == 'allowed', 'decision-not-current-allowed')
        need((q['scope'], q['actor']) == (b['scope'], b['actor']), 'application-lineage')
        return key, decision

    def _entry(self, ref, decision, key, application_id, event, fresh):
        need(key not in self._entries and key not in self._watermarks and c.key(ref) not in self._claims, 'entry-already-applied')
        b = decision['binding']
        projection = self.resolve(b['projection'], 'technical-operation')
        payload = dict(issuer='BP04', decision=ref, projection=b['projection'], operation=projection['subject'],
            scope=b['scope'], actor=b['actor'], workorder=projection['workorder'], run=projection['run'], capability=projection['capability'],
            provider=projection['provider'], sources=b['sources'], dimension=b['dimension'], unit=b['unit'], quantity=b['quantity'],
            occurrence=b['occurrence'], source_cut=b['source_cut'], normalization=b['normalization'], commitment=b['commitment'],
            kind='original', previous=None, application_identity=application_id, event=event)
        entry = c.record('usage-entry', c.digest(['ct18.entry', key]), payload)
        claim = c.record('usage-application-claim', c.digest(['ct18.claim', ref]), dict(issuer='BP04', decision=ref, entry=entry['ref'], application_identity=application_id, event=event))
        mark = c.record('usage-watermark', c.digest(['ct18.watermark', key]), dict(issuer='BP04', occurrence=key, entry=entry['ref'], claim=claim['ref'], previous=None, event=event))
        fresh.extend([entry, claim, mark])
        self._entries[key], self._claims[c.key(ref)], self._watermarks[key] = entry['ref'], claim['ref'], mark['ref']
        return dict(entry=entry['ref'], claim=claim['ref'], watermark=mark['ref'])

    def _application(self, view, q, event, fresh):
        if q['operation'] == 'begin-application':
            ref = q['decision']; key, decision = self._allowed_decision(ref, q)
            old = self._applications.get(key)
            need(q['expected'] == old and q['expected_watermark'] == self._watermarks.get(key), 'application-cas')
            prior = self.resolve(old, 'usage-application') if old else None
            if prior and prior['status'] == 'applied':
                return dict(application=old, entry=self._entries[key], claim=self._claims[c.key(ref)], watermark=self._watermarks[key], application_outcome='applied', historical=True)
            need(prior is None or prior['status'] == 'not-applied', 'application-uncertain-or-already-applied')
            attempt = c.record('usage-application-attempt', c.digest(['ct18.attempt', q['issuer'], q['idempotency']]),
                               dict(issuer='BP04', decision=ref, previous=old, event=event))
            fresh.append(attempt)
            payload = dict(issuer='BP04', decision=ref, binding_digest=c.digest(decision['binding']), status='pending',
                           attempt=attempt['ref'], observation=None, reconciliation=None, entry=None, claim=None,
                           watermark=None, previous=old, event=event)
            extra = dict(attempt=attempt['ref'])
        else:
            old = q['application']; prior = self.resolve(old, 'usage-application'); ref = prior['decision']
            key, decision = self._allowed_decision(ref, q)
            need(self._applications.get(key) == old and q['expected_watermark'] == self._watermarks.get(key), 'application-cas')
            reconciling = q['operation'] == 'reconcile-application'
            need(prior['status'] == ('unknown' if reconciling else 'pending'), 'application-outcome-state')
            supplied = q['reconciliation'] if reconciling else q['observation']
            outcome = view.current(supplied, q['now'])
            need((outcome['decision'], outcome['attempt'], outcome['application']) == (ref, prior['attempt'], old), 'application-outcome-binding')
            if reconciling: need(outcome['observation'] == prior['observation'], 'reconciliation-observation')
            payload = dict(prior, status=outcome['outcome'], previous=old, event=event)
            payload['reconciliation' if reconciling else 'observation'] = supplied
            extra = self._entry(ref, decision, key, old['id'], event, fresh) if outcome['outcome'] == 'applied' else {}
            payload.update(extra)
        row = c.record('usage-application', c.digest(['ct18.application', key]), payload, str(int(old['revision']) + 1) if old else '1')
        fresh.append(row); self._applications[key] = row['ref']
        return dict(extra, application=row['ref'], application_outcome=payload['status'])

    def _apply(self, e, q, view, adb, bindings):
        event = c.record('usage-event', c.digest(['ct18.event', q['issuer'], q['idempotency']]), dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]
        op = q['operation']
        if op == 'project': result = self._project(view, adb, q, event['ref'], fresh)
        elif op == 'register': result = self._register(view, q, event['ref'], fresh)
        elif op == 'recognize': result = self._recognize(view, q, event['ref'], fresh)
        else: result = self._application(view, q, event['ref'], fresh)
        fresh.append(c.record('usage-publication-intent', c.digest(['ct18.publication', q['issuer'], q['idempotency']]),
                             dict(issuer=q['issuer'], event=event['ref'], facts=[r['ref'] for r in fresh[1:]])))
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        self._bindings, self._slots = bindings, view.slots
        self._sources, self._source_versions = view.sources, view.source_versions
        for row in view.db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref), 0), int(ref['revision']))
        # Preserve knowledge of upstream facts without minting execution authority.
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

    def apply(self, envelope):
        decoded = self._decode(envelope)
        e, q, _, _ = decoded
        prior = self._replays.get((q['issuer'], q['idempotency']))
        if prior is not None:
            need(prior[0] == e['payload_digest'], 'idempotency-conflict')
            return copy.deepcopy(prior[1])
        e, q, view, adb, bindings = self._prepare(envelope, decoded)
        need(q['now'] >= self._now, 'time-rollback')
        need(len(self._history) < 64 and self._bytes + bounded(e, 'envelope') <= 8 * 1024 * 1024, 'history-limit')
        schemas = (self.schemas, self._auth.schemas, self._auth._commercial.schemas)
        staged = copy.deepcopy(self, {id(s): s for s in schemas})
        result = staged._apply(e, q, view, adb, bindings)
        self.__dict__ = staged.__dict__
        return result


SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## Accounting authority map', '## Usage correction and reversal'), ('05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md', 'e9e80869705eb46de367d0b7b1d516ce632123ffddf9ef55c04a6fa38fc2d0e7', '## BP04 directed application and reconciliation boundary', '## Deferred concerns and non-goals'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03R1-001-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP03R1-001-R1 -->'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Provider convergence, delivery, and migration'))


def check_source():
    expected = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode(); tail = text.split(start, 1)[1]
        expected.append(dict(member=name, sha256=sha, start=start, end=end, content=start + (tail.split(end, 1)[0] if end else tail)))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': expected}, 'source-projection-drift')
    a.check_source()


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_usage_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
