#!/usr/bin/env python3
"""Finite Credential oracle. It never loads, resolves, emits or stores secret bytes."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'approval_v1/schemas/approval.schema.json', 'af043e51c68ae6a7715d96dc59800007cb2f69c72f0c7e44ec7ea648af71aa63')
p = launcher.load_checked('_ct17_approval', ROOT.parent / 'approval_v1/validate_approval.py', 'c326bcd53812faa592374a8eb2e84a6b472c782796531a1f8345d9ed52f972fb')
a, c, common, need, Rejection = p.a, p.c, p.common, p.need, p.Rejection
NO_GRANTS = dict(p.NO_GRANTS, material_released=False, secret_exported=False)


def bounded(value, definition):
    if definition not in ('database', 'envelope'):
        common.json_value(value)
        return len(common.canonical_json(value))
    total = 0
    def charge(x):
        nonlocal total
        common.json_value(x); total += len(common.canonical_json(x))
        need(total <= 1024 * 1024, 'envelope-limit')
    if definition == 'envelope':
        need(type(value) is dict and set(value) == {'database', 'request', 'payload_digest'}, 'envelope-shape')
        charge(value['request']); charge(value['payload_digest']); value = value['database']
    need(type(value) is dict and set(value) == {'records', 'current', 'approval'}, 'database-shape')
    need(type(value['records']) is list and len(value['records']) <= 64, 'row-limit')
    for row in value['records']: charge(row)
    charge(value['current']); total += p.bounded(value['approval'], 'database')
    need(total <= 1024 * 1024, 'envelope-limit')
    return total


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/credential.schema.json')
        need(data.get('$id') == 'urn:veronica:ct17:unissued:credential' and data.get('$schema') == common.DIALECT, 'schema-identity')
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


def semantic(q):
    return {k: v for k, v in q.items() if k not in ('policy', 'rule', 'expected', 'idempotency', 'now', 'input_cut', 'source_base')}


def input_cut(db, base):
    return c.digest(dict(records=sorted(c.digest(r) for r in db['records']), current=a.a.ordered(db['current']),
                         approval=p.input_cut(db['approval'], base)))


class View:
    """Validated protected inputs and persistent knowledge, never material or a callback."""
    def __init__(self, db, observed, slots):
        self.db, self.observed, self.slots = db, observed, copy.deepcopy(slots)
        groups = {}
        for row in db.data['records']:
            ref, body = row['ref'], row['payload']
            self.slots.setdefault(self.slot(ref, body), set()).add(c.slot(ref))
            if ref['kind'] in ('credential', 'credential-state'):
                groups.setdefault(c.slot(ref), []).append(ref)
        for refs in groups.values():
            previous = None; identity = None
            for index, ref in enumerate(sorted(refs, key=lambda r: int(r['revision'])), 1):
                body = db.resolve(ref)
                need(ref['revision'] == str(index) and body['previous'] == previous, 'credential-history')
                current_identity = ([body['scope'], list(c.slot(body['source'])), body['name']]
                    if ref['kind'] == 'credential' else list(c.slot(body['credential'])))
                need(identity is None or identity == current_identity, 'credential-identity-recycle')
                identity, previous = current_identity, ref
            need(c.slot(previous) not in db.current or db.current[c.slot(previous)] == previous, 'credential-current-rollback')

    @staticmethod
    def slot(ref, body):
        kind = ref['kind']
        if kind in ('credential-policy', 'credential-rule'): return kind, body['request_digest']
        if kind == 'credential-state': return kind, c.digest(list(c.slot(body['credential'])))
        if kind == 'credential-ref': return kind, c.digest(body['credential'])
        if kind in ('credential-context', 'credential-intent'): return kind, c.digest(body['subject'])
        if kind in ('resolver-result', 'credential-reconciliation'): return kind, c.digest(body['attempt'])
        return c.slot(ref)

    def current(self, ref, now):
        body = self.db.resolve(ref, current=True)
        high = max(int(r['ref']['revision']) for r in self.db.data['records'] if c.slot(r['ref']) == c.slot(ref))
        need(int(ref['revision']) == high and high >= self.observed.get(c.slot(ref), 0), 'observed-rollback')
        need(self.slots[self.slot(ref, body)] == {c.slot(ref)}, 'current-identity-conflict')
        a.a.valid_time(body, now)
        return body

    def intent(self, ref, opref, op, scope, actor, now, lineage):
        intent = self.current(ref, now)
        need((intent['subject'], intent['scope'], intent['actor'], intent['resolution_purpose']) ==
             (opref, scope, actor, op['purpose']), 'credential-intent-binding')
        credential = self.current(intent['credential'], now)
        protected = self.current(intent['protected_ref'], now)
        state = self.current(intent['revocation'], now)
        context = self.current(intent['context'], now)
        lineage.scope(credential['scope']); lineage.scope(protected['scope'])
        need(credential['scope'] == protected['scope'] == scope, 'credential-lineage')
        need(protected['credential'] == state['credential'] == intent['credential'] and state['state'] == 'active', 'credential-revoked-rotated-or-unknown')
        need((context['subject'], context['scope'], context['actor'], context['capability'], context['purpose'], context['resource'], context['action']) ==
             (opref, scope, actor, op['capability'], op['purpose'], op['target'], op['action']) and context['state'] == 'active', 'credential-context-binding')
        for key in ('resources', 'actions', 'capabilities', 'bindings', 'protocols', 'directions'): a.exact_set(credential[key])
        need(credential['purpose'] == op['purpose'] and op['target'] in credential['resources'] and op['action'] in credential['actions'] and
             op['capability'] in credential['capabilities'] and context['provider']['binding'] in credential['bindings'] and
             context['protocol'] in credential['protocols'] and context['direction'] in credential['directions'], 'credential-boundary-expansion')
        binding = dict(subject=opref, scope=scope, actor=actor, workorder=op['workorder'], run=op['run'], capability=op['capability'],
            provider=context['provider'], credential=intent['credential'], protected_ref=intent['protected_ref'], revocation=intent['revocation'],
            context=intent['context'], intent=ref, purpose=op['purpose'], resource=op['target'], action=op['action'],
            protocol=context['protocol'], direction=context['direction'], resolution_purpose=intent['resolution_purpose'], resolver=protected['resolver'])
        return binding, [intent, credential, protected, state, context, op]

    def preflight(self, authdb, q, now, op, policy):
        need(policy['credential_mode'] != 'unknown', 'credential-requirement-unknown')
        required = op['credential_required'] or policy['credential_mode'] == 'required'
        need(required and 'credential' in q, 'credential-required-intent')
        return self.intent(q['credential'], q['subject'], op, q['scope'], q['actor'], now, authdb.lineage)


class _Approval(p.Model):
    def credential_input(self, db, q, now, op, policy):
        if not op['credential_required'] and policy['credential_mode'] == 'not-required':
            return super().credential_input(db, q, now, op, policy)
        need(hasattr(self, '_credential_view'), 'credential-owner-context')
        self._credential_view.preflight(db, q, now, op, policy)

    def credential_consumption(self, db, q, now, decision):
        op, _, _, policy = self._auth.operation_inputs(db, q, now)
        if not op['credential_required'] and policy['credential_mode'] == 'not-required':
            return super().credential_consumption(db, q, now, decision)
        proof = getattr(self, '_credential_use', None)
        need(proof is not None, 'credential-grant-and-reservation-required')
        need((proof['authorization'], proof['subject'], proof['intent'], proof['scope'], proof['actor']) ==
             (decision, q['subject'], q['credential'], q['scope'], q['actor']), 'credential-consumption-binding')
        need(proof['reservation']['grant'] == proof['grant'] and proof['reservation']['status'] in ('reserved', 'pending'), 'credential-use-not-available')


class Model:
    def __init__(self, source_history, authorization_history, history=(), schemas=None):
        self.schemas = schemas or Schemas()
        self._approval = _Approval(source_history, authorization_history)
        self._source, self._bootstrap = copy.deepcopy(source_history), copy.deepcopy(authorization_history)
        self._base = c.digest(['ct17', self._approval._base])
        self._records, self._grants, self._uses, self._decisions, self._issued = {}, {}, {}, {}, set()
        self._observed, self._slots = {}, {}
        self._bindings = dict(self._approval._bindings)
        self._history, self._replays, self._now, self._bytes = [], {}, self._approval._now, 0
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        total = 0
        for event in history:
            self.schemas.check(event); total += bounded(event, 'envelope')
            need(total <= 16 * 1024 * 1024, 'history-size')
        for event in history:
            need(event['request']['idempotency'] not in self._replays, 'duplicate-history-event')
            self.apply(event)

    def history(self): return copy.deepcopy(self._history)
    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), grants=list(self._grants.values()), uses=list(self._uses.values()),
            decisions=list(self._decisions.values()), issued=sorted(self._issued), approval=self._approval.snapshot(), now=self._now, source_base=self._base))

    def resolve(self, ref, kinds):
        row = self._records.get(c.key(ref))
        need(ref['kind'] in kinds and row is not None and row['ref'] == ref, 'owned-reference')
        return copy.deepcopy(row['payload'])

    def _prepare(self, envelope):
        self.schemas.check(envelope); e = copy.deepcopy(envelope); q = e['request']
        need(q['source_base'] == self._base and q['input_cut'] == input_cut(e['database'], self._base), 'input-binding')
        need(e['payload_digest'] == c.digest(q), 'payload-digest')
        db = c.Database(e['database'], self.schemas)
        pdb = c.Database(e['database']['approval'], self._approval.schemas)
        auth = self._approval._auth
        adb = a.Database(pdb.data['authorization'], auth.schemas, auth._commercial.schemas)
        adb.lineage.scope(q['scope']); adb.lineage.actor(q['actor'])
        need(q['actor']['kind'] == 'tenant_principal' and q['scope']['kind'] == 'principal', 'actor-profile')
        acting = adb.lineage.actor_scope(q['actor'])
        need(all(q['scope'][k] == acting[k] for k in ('business_application', 'client_application', 'tenant', 'principal')), 'actor-lineage')
        if auth._commercial._lineage is not None: auth._commercial._lineage.preserved_by(adb.lineage)
        auth.knowledge(adb); auth._commercial.evidence_bindings(adb.commercial)
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        return e, q, View(db, self._observed, self._slots), pdb, adb, bindings

    def _authorization(self, view, pdb, adb, q, now):
        auth = self._approval._auth
        decision = auth.resolve(q['authorization'], ('authorization-decision',))
        need(auth._decisions.get(c.slot(q['subject'])) == q['authorization'] and decision['outcome'] == 'authorized', 'authorization-not-current')
        need((decision['subject'], decision['scope'], decision['actor']) == (q['subject'], q['scope'], q['actor']), 'authorization-subject-binding')
        original = auth.resolve(decision['request'], ('authorization-request',))['request']
        need(original.get('credential') == q['intent'], 'authorization-credential-intent')
        self._approval._credential_view = view
        self._approval._context = dict(mode='consume', db=pdb, decision=q['authorization'])
        try:
            need(auth.evaluate(adb, original, now)[0] == 'authorized', 'authorization-input-drift')
        finally:
            del self._approval._credential_view; del self._approval._context
        op = auth.current(adb, q['subject'], now)
        return original, op

    def _decision_inputs(self, view, pdb, adb, q, now):
        policy = view.current(q['policy'], now)
        need(policy['request_digest'] == c.digest(semantic(q)), 'credential-policy-binding')
        original, op = self._authorization(view, pdb, adb, q, now)
        binding, inputs = view.intent(q['intent'], q['subject'], op, q['scope'], q['actor'], now, adb.lineage)
        need(q['max_uses'] <= op['units'], 'credential-use-expansion')
        a.a.valid_time(q, now)
        need(q['valid_from'] < q['expires_at'] and all(x['valid_from'] <= q['valid_from'] < q['expires_at'] <= x['expires_at'] for x in inputs + [policy]), 'credential-validity-expansion')
        binding.update(authorization=q['authorization'], approval=original.get('approval'), parent=original['parent'],
                       valid_from=q['valid_from'], expires_at=q['expires_at'], max_uses=q['max_uses'], policy=q['policy'])
        return policy, binding

    def _grant_inputs(self, view, pdb, adb, ref, now):
        grant = self.resolve(ref, ('credential-grant',))
        need(self._grants.get(c.slot(ref)) == ref and grant['status'] == 'active', 'credential-grant-not-current')
        q = self.resolve(grant['event'], ('credential-event',))['request']
        need(self._decisions.get(c.slot(q['subject'])) == grant['decision'], 'credential-decision-not-current')
        policy, binding = self._decision_inputs(view, pdb, adb, q, now)
        need(policy['effect'] == 'allow' and binding == grant['binding'], 'credential-grant-input-drift')
        return grant, q

    def _watermark(self, grant, expected=None):
        ref = self._uses.get(c.slot(grant))
        need(ref is not None and (expected is None or ref == expected), 'use-expected-current')
        return ref, self.resolve(ref, ('credential-watermark',))

    def _reservation(self, ref):
        source = self.resolve(ref, ('credential-reservation',))
        _, mark = self._watermark(source['grant'])
        current = next((r for r in mark['reservations'] if c.slot(r) == c.slot(ref)), None)
        need(current is not None, 'reservation-not-owned')
        return current, self.resolve(current, ('credential-reservation',))

    def _watermark_successor(self, grant, reservation, fresh):
        old, mark = self._watermark(grant)
        refs = [r for r in mark['reservations'] if c.slot(r) != c.slot(reservation)] + [reservation]
        row = c.record('credential-watermark', old['id'], dict(grant=grant, previous=old, reservations=a.a.ordered(refs)), str(int(old['revision']) + 1))
        fresh.append(row); self._uses[c.slot(grant)] = row['ref']
        return row['ref']

    def _consume(self, view, pdb, q, grant, source, reservation):
        auth = self._approval._auth
        ident = c.digest(['ct17.material', q['idempotency']])
        inner = dict(operation='consume', issuer='BP04', idempotency=ident, scope=q['scope'], actor=q['actor'], now=q['now'],
            input_cut=a.input_cut(pdb.data['authorization'], auth._base), subject=source['subject'], decision=source['authorization'])
        request = dict(operation='consume', issuer='BP04', idempotency=ident, scope=q['scope'], actor=q['actor'], now=q['now'],
            source_base=self._approval._base, input_cut=p.input_cut(pdb.data, self._approval._base), authorization=inner)
        self._approval._credential_view = view
        self._approval._credential_use = dict(grant=grant, reservation=reservation, **{k: source[k] for k in ('subject', 'intent', 'authorization', 'scope', 'actor')})
        try:
            return self._approval.apply(dict(database=pdb.data, request=request, payload_digest=c.digest(request)))
        finally:
            del self._approval._credential_view; del self._approval._credential_use

    def _apply(self, e, q, view, pdb, adb, bindings):
        event = c.record('credential-event', c.digest(['ct17.event', q['idempotency']]), dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [event]; result = dict(fixture_conformant=True, **NO_GRANTS); op = q['operation']
        if op == 'approval':
            nested = q['approval']
            need(nested.get('operation') in ('request-approval', 'decide', 'reserve', 'release', 'revoke', 'authorize'), 'upstream-operation-profile')
            need(all(nested.get(k) == q[k] for k in ('scope', 'actor', 'now', 'idempotency')), 'upstream-envelope-binding')
            self._approval._credential_view = view
            try:
                result['approval'] = self._approval.apply(dict(database=pdb.data, request=nested, payload_digest=c.digest(nested)))
            finally: del self._approval._credential_view
        elif op == 'decide':
            slot = c.slot(q['subject']); old = self._decisions.get(slot)
            need(q['expected'] == old, 'credential-decision-cas')
            outcome, reason, binding = 'unresolved', 'required-current-input-unresolved', None
            try:
                policy, binding = self._decision_inputs(view, pdb, adb, q, q['now'])
                outcome = {'allow': 'granted', 'deny': 'denied', 'unknown': 'unresolved'}[policy['effect']]
                reason = policy['reason']
            except Rejection: pass
            if outcome == 'granted': need(slot not in self._issued, 'credential-renewal-outside-profile')
            decision = c.record('credential-decision', c.digest(['ct17.decision', list(slot)]), dict(issuer='BP03-Credential', subject=q['subject'],
                outcome=outcome, reason=reason, event=event['ref'], previous=old), str(int(old['revision']) + 1) if old else '1')
            fresh.append(decision); self._decisions[slot] = decision['ref']; result.update(decision=decision['ref'], outcome=outcome)
            if outcome == 'granted':
                grant = c.record('credential-grant', c.digest(['ct17.grant', list(slot)]), dict(issuer='BP03-Credential', status='active',
                    binding=binding, decision=decision['ref'], event=event['ref'], previous=None))
                mark = c.record('credential-watermark', c.digest(['ct17.watermark', grant['ref']]), dict(grant=grant['ref'], reservations=[], previous=None))
                fresh.extend([grant, mark]); self._grants[c.slot(grant['ref'])] = grant['ref']; self._uses[c.slot(grant['ref'])] = mark['ref']
                self._issued.add(slot); result.update(grant=grant['ref'], watermark=mark['ref'])
        elif op == 'reserve':
            grant, source = self._grant_inputs(view, pdb, adb, q['grant'], q['now'])
            need((q['scope'], q['actor'], q['subject'], q['resolution_purpose']) ==
                 (source['scope'], source['actor'], source['subject'], grant['binding']['resolution_purpose']), 'reservation-binding')
            old, mark = self._watermark(q['grant'], q['expected_use'])
            states = [self.resolve(r, ('credential-reservation',)) for r in mark['reservations']]
            need(sum(s['status'] != 'released' for s in states) < source['max_uses'], 'credential-exhausted')
            row = c.record('credential-reservation', c.digest(['ct17.reservation', q['idempotency']]), dict(grant=q['grant'], subject=q['subject'],
                scope=q['scope'], actor=q['actor'], resolution_purpose=q['resolution_purpose'], status='reserved', previous=None,
                watermark=old, event=event['ref'], attempt=None, observation=None))
            fresh.append(row); result.update(reservation=row['ref'], watermark=self._watermark_successor(q['grant'], row['ref'], fresh))
        elif op == 'revoke':
            grant = self.resolve(q['grant'], ('credential-grant',))
            need(self._grants.get(c.slot(q['grant'])) == q['grant'] == q['expected'] and grant['status'] == 'active', 'revoke-cas')
            rule = view.current(q['rule'], q['now'])
            need((q['scope'], q['actor']) == (grant['binding']['scope'], grant['binding']['actor']), 'revocation-actor')
            need((rule['request_digest'], rule['scope'], rule['actor'], rule['effect']) ==
                 (c.digest(semantic(q)), q['scope'], q['actor'], 'allow'), 'revocation-rule')
            row = c.record('credential-grant', q['grant']['id'], dict(grant, status='revoked', previous=q['grant'], revocation=event['ref']), str(int(q['grant']['revision']) + 1))
            fresh.append(row); self._grants[c.slot(row['ref'])] = row['ref']; result['grant'] = row['ref']
        else:
            current, use = self._reservation(q['reservation'])
            need(current == q['reservation'], 'reservation-stale')
            need((q['scope'], q['actor']) == (use['scope'], use['actor']), 'reservation-actor')
            self._watermark(use['grant'], q['expected_use'])
            updates = {}
            if op == 'begin-release':
                need(use['status'] == 'reserved' and use['attempt'] is None, 'release-attempt-already-started')
                grant, source = self._grant_inputs(view, pdb, adb, use['grant'], q['now'])
                result['approval'] = self._consume(view, pdb, q, use['grant'], source, use)
                attempt = c.record('credential-attempt', c.digest(['ct17.attempt', q['idempotency']]), dict(grant=use['grant'], reservation=current,
                    authorization=source['authorization'], resolver=grant['binding']['resolver'], event=event['ref']))
                fresh.append(attempt); updates.update(status='pending', attempt=attempt['ref']); result['attempt'] = attempt['ref']
            elif op == 'resolve':
                need(use['status'] == 'pending', 'resolver-outcome-after-terminal-or-unknown')
                attempt = self.resolve(use['attempt'], ('credential-attempt',)); observation = view.current(q['result'], q['now'])
                need((observation['attempt'], observation['reservation'], observation['resolver']) ==
                     (use['attempt'], current, attempt['resolver']), 'resolver-outcome-binding')
                if observation['outcome'] == 'released':
                    grant, source = self._grant_inputs(view, pdb, adb, use['grant'], q['now'])
                    result['approval'] = self._consume(view, pdb, q, use['grant'], source, use)
                updates.update(status={'released': 'consumed', 'failed-before-release': 'failed', 'unknown': 'unknown'}[observation['outcome']], observation=q['result'])
            elif op == 'reconcile':
                need(use['status'] == 'unknown', 'reconciliation-not-unknown')
                reconciliation = view.current(q['reconciliation'], q['now'])
                need((reconciliation['attempt'], reconciliation['reservation'], reconciliation['observation']) ==
                     (use['attempt'], current, use['observation']), 'reconciliation-binding')
                # BP04 resolves an earlier effect; it never authorizes another release.
                updates.update(status={'released': 'consumed', 'not-released': 'failed', 'unknown': 'unknown'}[reconciliation['outcome']], reconciliation=q['reconciliation'])
            else:
                need(op == 'release' and use['status'] == 'failed' and use['observation'] is not None, 'pre-release-failure-required')
                updates['status'] = 'released'
            row = c.record('credential-reservation', current['id'], dict(use, previous=current, event=event['ref'], **updates), str(int(current['revision']) + 1))
            fresh.append(row); result.update(reservation=row['ref'], watermark=self._watermark_successor(use['grant'], row['ref'], fresh), use_outcome=updates['status'])
        publication = c.record('credential-publication-intent', c.digest(['ct17.publication', q['idempotency']]), dict(issuer=q['issuer'], event=event['ref'],
            facts=[r['ref'] for r in fresh[1:]], approval_facts=[r['ref'] for r in result.get('approval', {}).get('records', [])]))
        fresh.append(publication)
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        for key, digest in self._approval._bindings.items():
            need(key not in bindings or bindings[key] == digest, 'upstream-reference-rebind')
            bindings[key] = digest
        self._bindings = bindings; self._approval._bindings = dict(bindings); self._approval._auth._bindings = dict(bindings)
        self._slots = view.slots
        for row in view.db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref), 0), int(ref['revision']))
        self._approval._observe(pdb, adb)
        self._history.append(e); self._bytes += bounded(e, 'envelope'); self._now = q['now']
        self._approval._now = max(self._approval._now, q['now']); self._approval._auth._now = max(self._approval._auth._now, q['now'])
        result['records'] = fresh; self._replays[q['idempotency']] = e['payload_digest'], copy.deepcopy(result)
        return copy.deepcopy(result)

    def apply(self, envelope):
        e, q, view, pdb, adb, bindings = self._prepare(envelope)
        prior = self._replays.get(q['idempotency'])
        if prior is not None:
            need(prior[0] == e['payload_digest'], 'idempotency-conflict')
            return copy.deepcopy(prior[1])
        need(q['now'] >= self._now, 'time-rollback')
        need(len(self._history) < 64 and self._bytes + bounded(e, 'envelope') <= 16 * 1024 * 1024, 'history-limit')
        schemas = (self.schemas, self._approval.schemas, self._approval._auth.schemas, self._approval._auth._commercial.schemas)
        staged = copy.deepcopy(self, {id(s): s for s in schemas})
        result = staged._apply(e, q, view, pdb, adb, bindings)
        self.__dict__ = staged.__dict__
        return result


SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Provider definition external service and binding references', '## Artifact identity lineage lifecycle and eligibility'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Approval and control boundary'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Credential identity reference and grant', '## Required fixtures'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '### F4: Credential separation', None), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03-003-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP03-003-R1 -->'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'))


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
    from test_credential_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
