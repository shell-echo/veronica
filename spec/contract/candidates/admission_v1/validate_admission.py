#!/usr/bin/env python3
"""Finite commercial projections and admission; no live authority or permission."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
c = launcher.load_checked('_ct14_records', ROOT.parent / 'context_v1/validate_context.py',
    '62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0')
common, need, Rejection = c.common, c.need, c.Rejection
LINEAGE_PINS = {'context': '74feb7df72c9a0d03486a866f21a63a8dd5125a69984202358179ee98a75eea8',
    'scope': 'a50d7817609bcab0007b4a22e7340c8d5cb25c73c004d5b32f85ea596cae4ca3',
    'actor': '68874e8ee6d6b2f1dc2c9998668afa866fc655feb0551a419379b7c6e88fde7a',
    'fixture': '65723bdb221b017e683fbaca1c58edcf39bc0d3f1232abb10460ea68873715fa'}
for name, sha in LINEAGE_PINS.items():
    launcher.checked(ROOT.parent / 'lineage_v1/schemas' / (name + '.schema.json'), sha)
SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '### State and immutable inputs', '### WorkOrder transition matrix'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Scope and authority', '## Authorization lineage and contraction'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '### F1: issuer projection and admission', '### F2: authorization contraction'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03-001-R1 -->', '<!-- ADR-CANONICAL-START:ADR-BP03-002-R1 -->'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'))

class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/admission.schema.json')
        need(data.get('$id') == 'urn:veronica:ct14:unissued:admission' and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'unknown-schema-check')
                if '$ref' in x:
                    need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values():
                    inspect(child)
            elif type(x) is list:
                for child in x:
                    inspect(child)
        inspect(data)
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)
        self.lineage = c.reuse.Schemas()

    def check(self, value, definition='envelope'):
        bounded(value, definition)
        need(definition in self.validator.schema['$defs'], 'unknown-schema')
        v = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(v.iter_errors(value), None) is None, 'schema')
        c.labels(value)
        def labels(x):
            if type(x) is dict:
                for k, value in x.items():
                    if k in ('name', 'purpose', 'representation', 'media_claim') and type(value) is str:
                        common.identity_parts(['ct14.label', k, value])
                    labels(value)
            elif type(x) is list:
                for child in x:
                    labels(child)
        labels(value)


class Database(c.Database):
    def __init__(self, data, schemas):
        super().__init__(data, schemas)
        self.lineage = c.reuse.Snapshot(data['lineage'], schemas.lineage)


NO_GRANTS = {k: False for k in ('operation_authorized', 'capacity', 'capability_eligibility',
    'credential_grant', 'dispatch', 'execution_permission', 'business_use', 'production_use',
    'public_compatibility', 'platform_gate', 'maturity')}
execution = launcher.load_checked('_ct14_execution', ROOT.parent / 'execution_v1/validate_execution.py',
    'b295a895eea62cbcdeb031ab38e5a6733901d74f70a960f7ea0aba5eb2d352cd')
launcher.checked(ROOT.parent / 'execution_v1/schemas/execution.schema.json',
    '7ea437cfe9d68a617b8ee95c24711b436f216933bc618e333979145d6e1309c2')


def bounded(value, definition):
    # A deliberately small profile: the strict CT01 JSON limit also bounds depth,
    # nodes, individual strings and total canonical bytes before schema recursion.
    common.json_value(value)
    return len(common.canonical_json(value))


def ordered(values):
    return sorted(values, key=common.canonical_json)


def input_cut(db):
    return c.digest({'records': sorted(c.digest(x) for x in db['records']),
                     'current': ordered(db['current']), 'lineage': c.digest(db['lineage'])})


def target_key(planned):
    common.identity_parts(planned['identity'])
    need(planned['identity'][0] == 'ct14.fixture.workorder', 'target-namespace')
    return c.digest(planned)


def capabilities(values):
    need(values == ordered(values) and len({c.digest(x) for x in values}) == len(values), 'capability-order')
    return set(c.digest(x) for x in values)


def valid_time(p, now):
    need(p['valid_from'] <= now < p['expires_at'], 'expired-or-not-yet-valid')


def admission_predicate(admission, request):
    """Exact directed CT14 -> CT06 fixture mapping; no real BP03 attestation."""
    body = dict(role='admission', issuer='BP03', request_digest=execution.digest(request),
                current=True, status='satisfied')
    identity = c.digest(['ct14.admission-predicate', admission, body['request_digest']])
    return dict(ref=execution.ref('predicate', identity, '1', body), **body)


class BP01Consumer:
    """Only this adapter invokes execution creation. Never called by BP03 paths."""
    def __init__(self):
        self._machines, self._roots, self._claims, self._pending = {}, {}, {}, {}

    def snapshot(self):
        return copy.deepcopy(dict(workorders={k: m.snapshot() for k, m in self._machines.items()},
                                  roots=self._roots, claims=self._claims, pending={k: dict(state=m.snapshot(), dispositions=m._dispositions) for k, m in self._pending.items()}))

    def create(self, q, admission_request):
        planned = target_key(q['planned'])
        env = copy.deepcopy(q['execution'])
        execution.Schemas().check(env)
        request = env['request']
        need(request['operation'] == 'wo.create', 'creation-only')
        need(planned not in self._machines and c.key(q['admission']) not in self._claims, 'admission-consumed')
        need(request['workorder'] == planned and request['expected'] == [], 'planned-execution-target')
        need(request['run'] not in self._roots, 'root-already-claimed')
        scope = admission_request['scope']
        expected_lineage = [c.digest(scope[k]) for k in ('business_application', 'client_application', 'tenant', 'principal')]
        need(request['lineage'] == expected_lineage and request['actor'] == c.digest(q['actor']), 'execution-lineage-actor')
        need(request['data']['criteria']['purpose'] == admission_request['purpose'], 'execution-purpose')
        supplied = [p for p in env['proofs'] if p['role'] == 'admission']
        need(supplied == [admission_predicate(q['admission'], request)], 'admission-mapping')
        machine = self._pending.get(planned) or execution.Machine()
        result = machine.apply(env)
        if result['disposition'] == 'applied':
            self._machines[planned] = machine
            self._roots[request['run']] = planned
            self._claims[c.key(q['admission'])] = planned
            self._pending.pop(planned, None)
        else:
            self._pending[planned] = machine
        return result


class Model:
    def __init__(self, history=(), schemas=None):
        self.schemas = schemas or Schemas()
        self._records, self._projections, self._admissions = {}, {}, {}
        self._bindings, self._observed, self._attestations, self._replays = {}, {}, {}, {}
        self._history, self._lineage, self._now, self._bytes = [], None, 0, 0
        self._bp01 = BP01Consumer()
        self._authority_slots = {}
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        total = 0
        for e in history:
            self.schemas.check(e)
            total += bounded(e, 'envelope')
            need(total <= 2 * 1024 * 1024, 'history-size')
        for e in history:
            need(e['request']['idempotency'] not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def history(self):
        return copy.deepcopy(self._history)

    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), projections=list(self._projections.values()),
            admissions=list(self._admissions.values()), execution=self._bp01.snapshot(), now=self._now))

    def resolve(self, ref, kind):
        row = self._records.get(c.key(ref))
        need(ref['kind'] == kind and row is not None and row['ref'] == ref, 'unresolved-owned-reference')
        return copy.deepcopy(row['payload'])

    def prepare(self, envelope):
        self.schemas.check(envelope)
        e = copy.deepcopy(envelope)
        q, db = e['request'], Database(e['database'], self.schemas)
        need(q['input_cut'] == input_cut(e['database']), 'input-cut')
        need(e['payload_digest'] == c.digest(q), 'payload-digest')
        db.lineage.scope(q['scope'])
        need(q['scope']['kind'] == 'principal', 'principal-scope-required')
        db.lineage.actor(q['actor'])
        actor_scope = db.lineage.actor_scope(q['actor'])
        need(q['actor']['kind'] in ('tenant_principal', 'client_application_service_principal'), 'actor-profile')
        need(all(q['scope'].get(k) == v for k, v in actor_scope.items() if k != 'kind'), 'actor-lineage')
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        return e, q, db, bindings

    @staticmethod
    def authority_slot(ref, value):
        kind = ref['kind']
        if kind == 'issuer': value = value['business_application']
        elif kind == 'status': value = list(c.slot(value['subject']))
        elif kind == 'verification': value = [list(c.slot(value['inputs'][k])) for k in ('intent', 'grant')]
        elif kind == 'policy': value = value['planned']
        else: return None
        return c.digest([kind, value])

    def authority_slots(self, db):
        slots = copy.deepcopy(self._authority_slots)
        for row in db.data['records']:
            key = self.authority_slot(row['ref'], row['payload'])
            if key is not None:
                slots.setdefault(key, set()).add(c.slot(row['ref']))
        return slots

    def current(self, db, ref, now):
        value = db.resolve(ref, current=True)
        key = self.authority_slot(ref, value)
        if key is not None:
            need(self.authority_slots(db)[key] == {c.slot(ref)}, 'authority-slot-conflict')
        provided = [int(r['ref']['revision']) for r in db.data['records'] if c.slot(r['ref']) == c.slot(ref)]
        need(int(ref['revision']) == max(provided) and int(ref['revision']) >= self._observed.get(c.slot(ref), 0), 'observed-rollback')
        valid_time(value, now)
        return value

    def evidence_bindings(self, db):
        bindings = copy.deepcopy(self._attestations)
        for row in db.data['records']:
            if row['ref']['kind'] == 'verification':
                body = row['payload']; k = c.key(body['attestation'])
                need(k not in bindings or bindings[k] == body, 'attestation-reuse')
                bindings[k] = body
        return bindings

    def source_set(self, db, inputs, verification, scope, now):
        source = {k: self.current(db, ref, now) for k, ref in inputs.items()}
        issuer = source['issuer']
        need(issuer['business_application'] == scope['business_application'], 'issuer-lineage')
        need(issuer['state'] == 'active', 'issuer-' + issuer['state'])
        # A second current issuer/status/evidence under a different row id cannot
        # be hidden by selecting the favorable row.
        issuers = [r for r in db.current.values() if r['kind'] == 'issuer' and
                   db.resolve(r)['business_application'] == scope['business_application']]
        need(issuers == [inputs['issuer']], 'ambiguous-issuer')
        for kind in ('intent', 'grant', 'intent_status', 'grant_status'):
            p = source[kind]
            db.lineage.scope(p['scope'])
            need(p['issuer'] == issuer['business_application'] and p['scope'] == scope, 'source-lineage-issuer')
        for kind in ('intent', 'grant'):
            p = source[kind + '_status']
            need(p['subject'] == inputs[kind], 'status-subject')
            status_refs = [r for r in db.current.values() if r['kind'] == 'status' and
                           c.slot(db.resolve(r)['subject']) == c.slot(inputs[kind])]
            need(status_refs == [inputs[kind + '_status']], 'ambiguous-status')
            need(p['state'] == 'active', 'source-' + p['state'])
            capabilities(source[kind]['capabilities'])
        proof = self.current(db, verification, now)
        need(proof['inputs'] == inputs and proof['scope'] == scope and
             proof['lineage_digest'] == c.digest(db.data['lineage']), 'verification-binding')
        need(proof['result'] == 'verified' and proof['observed_at'] <= now and
             proof['valid_from'] <= proof['observed_at'], 'verification-unresolved')
        proofs = [r for r in db.current.values() if r['kind'] == 'verification' and
                  all(c.slot(db.resolve(r)['inputs'][k]) == c.slot(inputs[k]) for k in ('intent', 'grant'))]
        need(proofs == [verification], 'ambiguous-verification')
        self.evidence_bindings(db)
        return source

    @staticmethod
    def projection_slot(scope, inputs):
        return c.digest(['ct14.projection', scope, list(c.slot(inputs['intent'])), list(c.slot(inputs['grant']))])

    def check_projection(self, db, ref, scope, now):
        p = self.resolve(ref, 'projection-bundle')
        need(p['scope'] == scope and self._projections.get(ref['id']) == ref, 'projection-not-current')
        source = self.source_set(db, p['inputs'], p['verification'], scope, now)
        return p, source

    def evaluate(self, db, q):
        """Encoding/conflicts reject earlier; unavailable owner inputs unresolved."""
        try:
            p, source = self.check_projection(db, q['projection'], q['scope'], q['now'])
            policy = self.current(db, q['policy'], q['now'])
            policies = [r for r in db.current.values() if r['kind'] == 'policy' and
                        db.resolve(r)['planned'] == q['planned']]
            need(policies == [q['policy']], 'ambiguous-policy')
            need((policy['scope'], policy['actor'], policy['projection'], policy['planned'], policy['purpose']) ==
                 (q['scope'], q['actor'], q['projection'], q['planned'], q['purpose']), 'policy-binding')
            wanted = capabilities(q['capabilities'])
            bounds = [capabilities(x['capabilities']) for x in (source['intent'], source['grant'], policy)]
            if policy['effect'] == 'unknown':
                return 'unresolved', 'policy-unknown'
            if policy['effect'] == 'deny' or any(not wanted <= b for b in bounds) or any(
                    x['purpose'] != q['purpose'] for x in (source['intent'], source['grant'])):
                return 'rejected', 'authoritative-denial'
            return 'admitted', 'all-current-inputs-satisfied'
        except Rejection:
            return 'unresolved', 'required-input-unresolved'

    def apply(self, envelope):
        e, q, db, bindings = self.prepare(envelope)
        old = self._replays.get(q['idempotency'])
        if old is not None:
            need(old[0] == e['payload_digest'], 'idempotency-conflict')
            return copy.deepcopy(old[1])
        need(q['now'] >= self._now, 'time-rollback')
        need(len(self._history) < 64, 'history-limit')
        size = bounded(e, 'envelope')
        need(self._bytes + size <= 2 * 1024 * 1024, 'history-size')
        if self._lineage is not None:
            self._lineage.preserved_by(db.lineage)
        attestations = self.evidence_bindings(db)
        request = c.record('admission-request', c.digest(['ct14.request', q['idempotency']]),
                           dict(request=q, payload_digest=e['payload_digest']))
        fresh, result, bp01 = [request], dict(fixture_conformant=True, **NO_GRANTS), self._bp01
        projection_ref = decision_ref = None
        if q['operation'] == 'project':
            source = self.source_set(db, q['inputs'], q['verification'], q['scope'], q['now'])
            slot = self.projection_slot(q['scope'], q['inputs'])
            previous = self._projections.get(slot)
            need(q['expected'] == previous, 'projection-expected-current')
            version = str(int(previous['revision']) + 1) if previous else '1'
            refs = []
            for field, kind in [('intent', 'intent-snapshot'), ('grant', 'grant-snapshot'), ('grant_status', 'grant-status-snapshot')]:
                row = c.record(kind, c.digest([slot, kind]), dict(issuer='BP03', scope=q['scope'],
                    source=q['inputs'][field], verified_payload=source[field], verification=q['verification'],
                    inputs=q['inputs'], request=request['ref'], verification_reason=db.resolve(q['verification'])['reason']), version)
                refs.append(row['ref']); fresh.append(row)
            row = c.record('projection-bundle', slot, dict(issuer='BP03', scope=q['scope'], snapshots=refs,
                inputs=q['inputs'], verification=q['verification'], previous=previous, request=request['ref']), version)
            fresh.append(row); projection_ref = row['ref']
            result.update(projection=projection_ref, snapshots=refs)
        elif q['operation'] == 'admit':
            slot = target_key(q['planned'])
            need(slot not in self._admissions and slot not in self._bp01._machines, 'planned-identity-claimed')
            capabilities(q['capabilities'])
            outcome, reason = self.evaluate(db, q)
            row = c.record('admission-decision', slot, dict(issuer='BP03', authority='BP03-Authorization-Authority',
                request=request['ref'], upstream=q['projection'], policy=q['policy'], planned=q['planned'],
                scope=q['scope'], actor=q['actor'], purpose=q['purpose'], capabilities=q['capabilities'],
                outcome=outcome, reason=reason, idempotency=q['idempotency'], payload_digest=e['payload_digest'],
                input_cut=q['input_cut'], expected_absence=True))
            fresh.append(row); decision_ref=row['ref']
            result.update(admission=decision_ref, outcome=outcome)
        else:
            slot = target_key(q['planned'])
            decision = self.resolve(q['admission'], 'admission-decision')
            need(self._admissions.get(slot) == q['admission'] and decision['outcome'] == 'admitted', 'admission-not-current-positive')
            need((decision['planned'], decision['scope'], decision['actor']) ==
                 (q['planned'], q['scope'], q['actor']), 'admission-consumption-binding')
            original = self.resolve(decision['request'], 'admission-request')['request']
            reassess = dict(original, now=q['now'])
            need(self.evaluate(db, reassess)[0] == 'admitted', 'admission-input-drift')
            bp01 = copy.deepcopy(self._bp01)
            try:
                applied = bp01.create(q, original)
            except execution.Rejection:
                need(False, 'execution-input-rejected')
            result.update(creation=applied, fixture_workorder_created=applied['disposition'] == 'applied')
        publication = c.record('publication-intent', c.digest(['ct14.publication', q['idempotency']]),
                               dict(issuer=q['issuer'], request=request['ref'], facts=[x['ref'] for x in fresh[1:]]))
        fresh.append(publication)
        result['records'] = fresh
        # All validation and CT06 application happened on detached candidates.
        for row in fresh:
            need(c.key(row['ref']) not in bindings or bindings[c.key(row['ref'])] == row['ref']['digest'], 'owned-reference-rebind')
            bindings[c.key(row['ref'])] = row['ref']['digest']
        for row in fresh:
            self._records[c.key(row['ref'])] = copy.deepcopy(row)
        if projection_ref is not None:
            self._projections[projection_ref['id']] = projection_ref
        if decision_ref is not None:
            self._admissions[decision_ref['id']] = decision_ref
        for row in db.data['records']:
            ref = row['ref']
            self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref), 0), int(ref['revision']))
        self._bindings, self._attestations, self._lineage = bindings, attestations, db.lineage
        self._authority_slots = self.authority_slots(db)
        self._bp01, self._now = bp01, q['now']
        self._history.append(e); self._bytes += size
        self._replays[q['idempotency']] = e['payload_digest'], copy.deepcopy(result)
        return copy.deepcopy(result)


def check_source():
    sources = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode()
        sources.append(dict(member=name, sha256=sha, start=start, end=end,
                            content=start + text.split(start, 1)[1].split(end, 1)[0]))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': sources}, 'source-projection-drift')


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args()
    check_source()
    sys.path.insert(0, str(ROOT / 'tests'))
    from test_admission_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
