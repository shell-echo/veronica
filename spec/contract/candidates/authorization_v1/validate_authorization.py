#!/usr/bin/env python3
"""Finite reduction-only authorization oracle. No live permission or dispatch."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher
ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'admission_v1/schemas/admission.schema.json', '7112a036a254bb08e48843fa042a72f53e762b02cbd592e0983557817b15a5ef')
a = launcher.load_checked('_ct15_admission', ROOT.parent / 'admission_v1/validate_admission.py', '7e32e0562733aa054d2c4b72045ecd1988c511504e29ba58ed736a03befeee18')
c, common, need, Rejection = a.c, a.common, a.need, a.Rejection
SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '## Execution boundary', '## Context and Conversation'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Ownership and deferred surface'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '### F2: authorization contraction', '### F3: finite-use approval and control'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '### F5: cross-slice non-authority', None), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03-001-R1 -->', '<!-- ADR-CANONICAL-START:ADR-BP03-002-R1 -->'), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Capability scope binding', '## Provider definition external service and binding references'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'))

class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/authorization.schema.json')
        need(data.get('$id') == 'urn:veronica:ct15:unissued:authorization' and data.get('$schema') == common.DIALECT, 'schema-identity')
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
                        common.identity_parts(['ct15.label', k, value])
                    labels(value)
            elif type(x) is list:
                for child in x:
                    labels(child)
        labels(value)

NO_GRANTS = {k: False for k in ('operation_authorized', 'dispatch', 'execution_transition',
    'completion', 'capacity', 'credential_release', 'approval_use', 'business_use',
    'production_use', 'public_compatibility', 'platform_gate', 'maturity')}
ROLES = [('capability', 'BP02'), ('handling', 'BP03'), ('safety', 'BP03'), ('budget', 'BP03'), ('use', 'BP03')]


def bounded(value, definition):
    if definition not in ('envelope', 'database'):
        common.json_value(value)
        return len(common.canonical_json(value))
    def shape(x, names):
        need(type(x) is dict and set(x) == set(names), 'container-shape')
    total = 0
    def charge(x):
        nonlocal total
        common.json_value(x)
        total += len(common.canonical_json(x))
        need(total <= 256 * 1024, 'envelope-size')
    if definition == 'envelope':
        shape(value, ['database', 'request', 'payload_digest'])
        charge(value['request']); charge(value['payload_digest']); value = value['database']
    shape(value, ['records', 'current', 'commercial'])
    need(type(value['records']) is list and len(value['records']) <= 64, 'record-count')
    for row in value['records']: charge(row)
    charge(value['current']); charge(value['commercial'])
    return total


def base_digest(history):
    return c.digest([c.digest(e) for e in history])


def input_cut(db, upstream):
    return c.digest(dict(records=sorted(c.digest(r) for r in db['records']), current=a.ordered(db['current']),
                         commercial=a.input_cut(db['commercial']), upstream=upstream))


def subject(q):
    return {k: v for k, v in q.items() if k not in ('policy', 'predicates', 'expected', 'idempotency', 'now', 'input_cut')}


def exact_set(values):
    need(values == a.ordered(values) and len({c.digest(v) for v in values}) == len(values), 'set-order')
    return set(c.digest(v) for v in values)


def boundary(b):
    for field in ('actions', 'targets', 'source_cuts', 'payload_digests', 'capabilities'):
        exact_set(b[field])
    need(b['valid_from'] < b['expires_at'], 'empty-validity')


def contracts(child, parent):
    boundary(child); boundary(parent)
    return (all(exact_set(child[k]) <= exact_set(parent[k]) for k in
            ('actions', 'targets', 'source_cuts', 'payload_digests', 'capabilities')) and
            child['purpose'] == parent['purpose'] and
            parent['valid_from'] <= child['valid_from'] < child['expires_at'] <= parent['expires_at'] and
            child['max_uses'] <= parent['max_uses'])


def operation_fits(op, b):
    return (op['action'] in b['actions'] and op['target'] in b['targets'] and
        op['source_cut'] in b['source_cuts'] and op['payload_digest'] in b['payload_digests'] and
        op['capability'] in b['capabilities'] and op['purpose'] == b['purpose'] and op['units'] <= b['max_uses'] and
        b['valid_from'] <= op['valid_from'] and op['expires_at'] <= b['expires_at'])


class Database(c.Database):
    def __init__(self, data, schemas, commercial_schemas):
        super().__init__(data, schemas)
        self.commercial = a.Database(data['commercial'], commercial_schemas)
        self.lineage = self.commercial.lineage


class Model:
    def __init__(self, admission_history, history=(), schemas=None):
        self.schemas = schemas or Schemas()
        self._commercial = a.Model(admission_history)
        self._source_history = copy.deepcopy(admission_history)
        self._base = base_digest(admission_history)
        self._records, self._heads, self._decisions, self._replays = {}, {}, {}, {}
        self._observed, self._slots, self._topologies, self._bindings = {}, {}, {}, {}
        self._history, self._now, self._bytes = [], 0, 0
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        total = 0
        for e in history:
            self.schemas.check(e); total += bounded(e, 'envelope')
            need(total <= 4 * 1024 * 1024, 'history-size')
        for e in history:
            need(e['request']['idempotency'] not in self._replays, 'duplicate-history-event')
            self.apply(e)

    def source_history(self): return copy.deepcopy(self._source_history)
    def history(self): return copy.deepcopy(self._history)
    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), grants=list(self._heads.values()),
            decisions=list(self._decisions.values()), now=self._now, upstream=self._base))

    def resolve(self, ref, kinds):
        row = self._records.get(c.key(ref))
        need(ref['kind'] in kinds and row is not None and row['ref'] == ref, 'unresolved-owned-ref')
        return copy.deepcopy(row['payload'])

    @staticmethod
    def semantic_slot(ref, body):
        if ref['kind'] == 'auth-policy': return ('policy', body['request_digest'])
        if ref['kind'] == 'auth-predicate': return ('predicate', body['role'], body['request_digest'])
        return c.slot(ref)

    def knowledge(self, db):
        slots, topologies = copy.deepcopy(self._slots), copy.deepcopy(self._topologies)
        for row in db.data['records']:
            ref, p = row['ref'], row['payload']
            slots.setdefault(self.semantic_slot(ref, p), set()).add(c.slot(ref))
            if ref['kind'] in ('execution-workorder', 'execution-run'):
                topology = [p['scope']]
                if ref['kind'] == 'execution-run':
                    topology += [list(c.slot(p['workorder'])), list(c.slot(p['parent'])) if p['parent'] else None]
                need(c.slot(ref) not in topologies or topologies[c.slot(ref)] == topology, 'execution-topology-rebind')
                topologies[c.slot(ref)] = topology
        return slots, topologies

    def current(self, db, ref, now):
        p = db.resolve(ref, current=True)
        highs = [int(row['ref']['revision']) for row in db.data['records'] if c.slot(row['ref']) == c.slot(ref)]
        need(int(ref['revision']) == max(highs) and int(ref['revision']) >= self._observed.get(c.slot(ref), 0), 'observed-rollback')
        need(self.knowledge(db)[0][self.semantic_slot(ref, p)] == {c.slot(ref)}, 'current-identity-conflict')
        a.valid_time(p, now)
        return p

    def prepare(self, envelope):
        self.schemas.check(envelope)
        e = copy.deepcopy(envelope); q = e['request']
        db = Database(e['database'], self.schemas, self._commercial.schemas)
        need(q['input_cut'] == input_cut(e['database'], self._base), 'input-cut')
        need(e['payload_digest'] == c.digest(q), 'payload-digest')
        db.lineage.scope(q['scope']); db.lineage.actor(q['actor'])
        acting = db.lineage.actor_scope(q['actor'])
        need(q['actor']['kind'] in ('tenant_principal', 'client_application_service_principal'), 'actor-profile')
        need(all(q['scope'].get(k) == v for k, v in acting.items() if k != 'kind'), 'actor-lineage')
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        return e, q, db, bindings

    def policy(self, db, q, now):
        p = self.current(db, q['policy'], now)
        need(p['request_digest'] == c.digest(subject(q)), 'policy-request-binding')
        return p

    def positive_policy(self, db, q, now):
        p = self.policy(db, q, now)
        need(p['effect'] == 'allow', 'policy-not-positive')
        need(p['approval_mode'] == p['credential_mode'] == 'not-required',
             'approval-or-credential-owner-required')

    def topology(self, db, q, now):
        wo = self.current(db, q['workorder'], now)
        db.lineage.scope(wo['scope'])
        need(wo['scope'] == q['scope'] and wo['state'] == 'open', 'workorder-boundary')
        if q['run'] is None: return None
        run = self.current(db, q['run'], now)
        need(run['scope'] == q['scope'] and run['workorder'] == q['workorder'] and
             run['state'] in ('ready', 'running'), 'run-boundary')
        return run

    def commercial(self, db, grant, now):
        p, source = self._commercial.check_projection(db.commercial, grant['projection'], grant['scope'], now)
        need(grant['parent'] == p['snapshots'][1], 'grant-snapshot-binding')
        snapshot = self._commercial.resolve(grant['parent'], 'grant-snapshot')
        need(snapshot['source'] == p['inputs']['grant'] and snapshot['verified_payload'] == source['grant'], 'source-grant-binding')
        for name in ('intent', 'grant'):
            raw = source[name]
            need('authorization_boundary' in raw, 'source-authorization-dimensions-missing')
            ceiling = dict(raw['authorization_boundary'], capabilities=raw['capabilities'], purpose=raw['purpose'],
                           valid_from=raw['valid_from'], expires_at=raw['expires_at'])
            need(contracts(grant['boundary'], ceiling), 'commercial-expansion')
        return [grant['projection'], grant['parent']]

    def chain(self, db, ref, now, active=None):
        active = set() if active is None else active
        need(c.key(ref) not in active and len(active) < 16, 'grant-cycle-or-depth')
        active.add(c.key(ref))
        p = self.resolve(ref, ('workorder-grant', 'run-grant'))
        need(self._heads.get(c.slot(ref)) == ref and p['status'] == 'active', 'grant-not-current-active')
        q = self.resolve(p['request'], ('authorization-request',))['request']
        a.valid_time(p['boundary'], now)
        db.lineage.scope(p['scope']); db.lineage.actor(p['actor'])
        self.positive_policy(db, q, now)
        run = self.topology(db, p, now)
        if ref['kind'] == 'workorder-grant':
            refs = self.commercial(db, p, now)
        else:
            parent, refs = self.chain(db, p['parent'], now, active)
            self.parent_binding(db, p, parent, run)
        return p, [ref] + refs

    def parent_binding(self, db, child, parent, run):
        need(parent['projection'] == child['projection'] and parent['workorder'] == child['workorder'], 'parent-workorder-source')
        need(parent['actor'] == child['actor'], 'actor-delegation-outside-profile')
        db.lineage.contraction(parent['scope'], child['scope'])
        need(contracts(child['boundary'], parent['boundary']), 'grant-expansion')
        need(run is not None and run['parent'] == parent['run'], 'parent-run-topology')

    def grant(self, db, q, request):
        self.positive_policy(db, q, q['now'])
        boundary(q['boundary']); a.valid_time(q['boundary'], q['now'])
        run = self.topology(db, q, q['now'])
        if q['operation'] == 'workorder-grant':
            self.commercial(db, q, q['now']); kind = 'workorder-grant'; target = q['workorder']
        else:
            parent, _ = self.chain(db, q['parent'], q['now'])
            self.parent_binding(db, q, parent, run); kind = 'run-grant'; target = q['run']
        identity = c.digest(['ct15.grant', kind, list(c.slot(target))])
        old = self._heads.get((kind, identity))
        need(q['expected'] == old, 'grant-expected-current')
        if old is not None:
            previous = self.resolve(old, (kind,))
            need(previous['status'] == 'active' and contracts(q['boundary'], previous['boundary']), 'grant-successor-expansion-or-restore')
            need((previous['scope'], previous['actor'], previous['projection']) == (q['scope'], q['actor'], q['projection']), 'grant-successor-binding')
        value = dict(issuer='BP03', status='active', scope=q['scope'], actor=q['actor'], workorder=q['workorder'], run=q['run'],
            projection=q['projection'], parent=q['parent'], boundary=q['boundary'], policy=q['policy'], request=request['ref'], previous=old)
        return c.record(kind, identity, value, str(int(old['revision']) + 1) if old else '1')

    def operation_inputs(self, db, q, now):
        op = self.current(db, q['subject'], now)
        need(op['state'] == 'proposed' and op['scope'] == q['scope'] and op['actor'] == q['actor'], 'operation-boundary')
        parent, refs = self.chain(db, q['parent'], now)
        need((parent['workorder'], parent['run'], parent['scope'], parent['actor']) ==
             (op['workorder'], op['run'], op['scope'], op['actor']), 'operation-execution-binding')
        pol = self.policy(db, q, now)
        return op, parent, refs, pol

    def approval_input(self, db, q, now, op, policy):
        # Standalone CT15 has no approval owner. An exact ref is not a grant.
        need('approval' not in q and not op['approval_required'] and
             policy['approval_mode'] == 'not-required', 'approval-owner-required')

    def credential_input(self, db, q, now, op, policy):
        # A protected intent/ref is not a CredentialGrant or material-release right.
        need('credential' not in q and not op['credential_required'] and
             policy['credential_mode'] == 'not-required', 'credential-owner-required')

    def credential_consumption(self, db, q, now, decision):
        # Separate from issuing an upstream authorization decision.
        op, _, _, policy = self.operation_inputs(db, q, now)
        self.credential_input(db, q, now, op, policy)

    def evaluate(self, db, q, now):
        try:
            op, parent, refs, pol = self.operation_inputs(db, q, now)
            b = parent['boundary']
            # Every dimension is explicit; no absent dimension is a wildcard.
            subset = operation_fits(op, b)
            if not subset or pol['effect'] == 'deny': return 'denied', 'explicit-boundary-denial', refs
            if pol['effect'] != 'allow': return 'unresolved', 'policy-unknown', refs
            try:
                self.credential_input(db, q, now, op, pol)
            except Rejection:
                return 'unresolved', 'approval-or-credential-owner-required', refs
            self.approval_input(db, q, now, op, pol)
            expected = c.digest(dict(chain=refs, operation=q['subject'], policy=q['policy'], source_base=self._base))
            need(len(q['predicates']) == len(ROLES), 'predicate-closure')
            prior = []
            outcomes = []
            for ref, (role, issuer) in zip(q['predicates'], ROLES):
                proof = self.current(db, ref, now)
                need((proof['role'], proof['issuer'], proof['subject'], proof['request_digest'], proof['inputs_digest'], proof['upstream']) ==
                    (role, issuer, q['subject'], c.digest(subject(q)), expected, prior), 'predicate-binding')
                if role == 'use':
                    need(proof['available_uses'] is not None and proof['available_uses'] <= b['max_uses'], 'use-boundary')
                    if proof['available_uses'] < op['units']: outcomes.append('denied')
                else: need(proof['available_uses'] is None, 'unexpected-use-field')
                outcomes.append(proof['outcome']); prior.append(ref)
            if 'unresolved' in outcomes: return 'unresolved', 'predicate-unresolved', refs
            if 'denied' in outcomes: return 'denied', 'predicate-denied', refs
            return 'authorized', 'current-reduction-only-chain', refs
        except Rejection:
            return 'unresolved', 'required-authority-unresolved', []

    def apply(self, envelope):
        e, q, db, bindings = self.prepare(envelope)
        old = self._replays.get(q['idempotency'])
        if old is not None:
            need(old[0] == e['payload_digest'], 'idempotency-conflict')
            return copy.deepcopy(old[1])
        need(q['now'] >= self._now, 'time-rollback')
        size = bounded(e, 'envelope')
        need(len(self._history) < 64 and self._bytes + size <= 4 * 1024 * 1024, 'history-limit')
        if self._commercial._lineage is not None: self._commercial._lineage.preserved_by(db.lineage)
        slots, topologies = self.knowledge(db)
        attestations = self._commercial.evidence_bindings(db.commercial)
        request = c.record('authorization-request', c.digest(['ct15.request', q['idempotency']]),
                           dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh, result, grant, decision = [request], dict(fixture_conformant=True, **NO_GRANTS), None, None
        if q['operation'] in ('workorder-grant', 'run-grant'):
            grant = self.grant(db, q, request); fresh.append(grant); result['grant'] = grant['ref']
        elif q['operation'] == 'revoke':
            old_grant = self.resolve(q['subject'], ('workorder-grant', 'run-grant'))
            need(self._heads.get(c.slot(q['subject'])) == q['subject'] == q['expected'], 'revocation-expected-current')
            need((old_grant['scope'], old_grant['actor']) == (q['scope'], q['actor']), 'revocation-boundary')
            self.positive_policy(db, q, q['now'])
            value = dict(old_grant, status='revoked', previous=q['subject'], request=request['ref'], policy=q['policy'])
            grant = c.record(q['subject']['kind'], q['subject']['id'], value, str(int(q['subject']['revision']) + 1))
            fresh.append(grant); result['grant'] = grant['ref']
        elif q['operation'] == 'authorize':
            old_decision = self._decisions.get(c.slot(q['subject']))
            need(q['expected'] == old_decision, 'authorization-expected-current')
            outcome, reason, refs = self.evaluate(db, q, q['now'])
            decision = c.record('authorization-decision', c.digest(['ct15.authorization', list(c.slot(q['subject']))]),
                dict(issuer='BP03', authority='BP03-Authorization-Authority', subject=q['subject'], scope=q['scope'], actor=q['actor'],
                    request=request['ref'], parent=q['parent'], policy=q['policy'], predicates=q['predicates'], chain=refs,
                    previous=old_decision, outcome=outcome, reason=reason, input_cut=q['input_cut'], source_base=self._base),
                str(int(old_decision['revision']) + 1) if old_decision else '1')
            fresh.append(decision); result.update(decision=decision['ref'], outcome=outcome)
        else:
            p = self.resolve(q['decision'], ('authorization-decision',))
            need(self._decisions.get(c.slot(q['subject'])) == q['decision'] and p['outcome'] == 'authorized', 'authorization-not-current-positive')
            need((p['subject'], p['scope'], p['actor']) == (q['subject'], q['scope'], q['actor']), 'consumption-binding')
            original = self.resolve(p['request'], ('authorization-request',))['request']
            need(self.evaluate(db, original, q['now'])[0] == 'authorized', 'authorization-input-drift')
            self.credential_consumption(db, original, q['now'], q['decision'])
            result.update(fixture_authorization_consumable=True, decision=q['decision'])
        fresh.append(c.record('authorization-publication-intent', c.digest(['ct15.publication', q['idempotency']]),
                             dict(issuer=q['issuer'], request=request['ref'], facts=[r['ref'] for r in fresh[1:]])))
        result['records'] = fresh
        for row in fresh:
            need(c.key(row['ref']) not in bindings or bindings[c.key(row['ref'])] == row['ref']['digest'], 'owned-reference-rebind')
            bindings[c.key(row['ref'])] = row['ref']['digest']
        # Everything above validates detached candidates. No effect is dispatched.
        for row in fresh: self._records[c.key(row['ref'])] = copy.deepcopy(row)
        if grant is not None: self._heads[c.slot(grant['ref'])] = grant['ref']
        if decision is not None: self._decisions[c.slot(q['subject'])] = decision['ref']
        for row in db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref), 0), int(ref['revision']))
        for row in db.commercial.data['records']:
            ref = row['ref']; self._commercial._observed[c.slot(ref)] = max(self._commercial._observed.get(c.slot(ref), 0), int(ref['revision']))
        self._commercial._authority_slots = self._commercial.authority_slots(db.commercial)
        self._commercial._attestations, self._commercial._lineage = attestations, db.lineage
        self._slots, self._topologies, self._bindings = slots, topologies, bindings
        self._history.append(e); self._now = q['now']; self._bytes += size
        self._replays[q['idempotency']] = e['payload_digest'], copy.deepcopy(result)
        return copy.deepcopy(result)


def check_source():
    sources = []
    for name, sha, start, end in SOURCE_SPEC:
        text = launcher.checked(launcher.BLUEPRINT / name, sha).decode(); tail = text.split(start, 1)[1]
        sources.append(dict(member=name, sha256=sha, start=start, end=end, content=start + (tail.split(end, 1)[0] if end else tail)))
    need(common.read_json(ROOT / 'catalog.json') == {'revision': launcher.REVISION, 'sources': sources}, 'source-projection-drift')


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_authorization_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
