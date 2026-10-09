#!/usr/bin/env python3
"""Bounded approval/control oracle with atomic, synthetic authorization use."""
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
launcher.checked(ROOT.parent / 'authorization_v1/schemas/authorization.schema.json',
                 '54f25a9d090f74be8b2c59a4adb2287d8bfba0533e5ffee3192b4ea840c3c3af')
a = launcher.load_checked('_ct16_authorization', ROOT.parent / 'authorization_v1/validate_authorization.py',
                         'a5f0849da492229b92d919cd30ef2381fa2d9db2972aff281bb3b392807370d9')
c, common, need, Rejection = a.c, a.common, a.need, a.Rejection
NO_GRANTS = dict(a.NO_GRANTS, control_applied=False, safety_applied=False)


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
        data = common.read_json(ROOT / 'schemas/approval.schema.json')
        need(data.get('$id') == 'urn:veronica:ct16:unissued:approval' and data.get('$schema') == common.DIALECT, 'schema-identity')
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


def input_cut(database, source_base):
    return c.digest(dict(records=sorted(c.digest(r) for r in database['records']),
                         current=a.a.ordered(database['current']),
                         authorization=a.input_cut(database['authorization'], source_base)))


def command_payload(command):
    # Subject and decision are exact back-references to the authorizing operation;
    # including either in its own payload Digest would create a reference cycle.
    return {k: v for k, v in command.items() if k not in ('authorization', 'subject')}


class _Authorization(a.Model):
    def credential_input(self, db, q, now, op, policy):
        self.owner.credential_input(db, q, now, op, policy)

    def credential_consumption(self, db, q, now, decision):
        self.owner.credential_consumption(db, q, now, decision)

    def approval_input(self, db, q, now, op, policy):
        if not op['approval_required'] and policy['approval_mode'] == 'not-required':
            return super().approval_input(db, q, now, op, policy)
        need(policy['approval_mode'] != 'unknown', 'approval-requirement-unknown')
        self.owner._approval_input(db, q, now)


class Model:
    def credential_input(self, db, q, now, op, policy):
        # Standalone CT16 retains CT15's default-denying Credential boundary.
        return a.Model.credential_input(self._auth, db, q, now, op, policy)

    def credential_consumption(self, db, q, now, decision):
        return a.Model.credential_consumption(self._auth, db, q, now, decision)

    def __init__(self, source_history, authorization_history, history=(), schemas=None):
        self.schemas = schemas or Schemas()
        need(type(source_history) in (list, tuple) and len(source_history) <= 64 and
             type(authorization_history) in (list, tuple) and len(authorization_history) <= 64, 'bootstrap-history-limit')
        auth_schemas = a.Schemas()
        for event in authorization_history: auth_schemas.check(event)
        need(all(e['request']['operation'] in ('workorder-grant', 'run-grant', 'revoke')
                 for e in authorization_history), 'bootstrap-grants-only')
        self._auth = _Authorization(source_history, authorization_history, schemas=auth_schemas)
        self._auth.owner = self
        self._source = copy.deepcopy(source_history); self._bootstrap = copy.deepcopy(authorization_history)
        self._base = c.digest([a.base_digest(source_history), a.base_digest(authorization_history)])
        self._records, self._grants, self._uses, self._decisions, self._interventions = {}, {}, {}, {}, {}
        self._observed, self._slots, self._sequences = {}, {}, {}
        self._bindings = dict(self._auth._bindings)
        self._history, self._replays, self._now, self._bytes = [], {}, self._auth._now, 0
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        total = 0
        for event in history:
            self.schemas.check(event); total += bounded(event, 'envelope')
            need(total <= 8 * 1024 * 1024, 'history-size')
        for event in history:
            need(event['request']['idempotency'] not in self._replays, 'duplicate-history-event')
            self.apply(event)

    def history(self): return copy.deepcopy(self._history)
    def snapshot(self):
        return copy.deepcopy(dict(records=list(self._records.values()), grants=list(self._grants.values()),
            uses=list(self._uses.values()), decisions=list(self._decisions.values()),
            interventions=list(self._interventions.values()), sequences=self._sequences,
            authorization=self._auth.snapshot(), now=self._now, source_base=self._base))

    def resolve(self, ref, kinds):
        row = self._records.get(c.key(ref))
        need(ref['kind'] in kinds and row is not None and row['ref'] == ref, 'owned-reference')
        return copy.deepcopy(row['payload'])

    @staticmethod
    def slot(ref, p):
        if ref['kind'] in ('approval-policy', 'control-rule'): return (ref['kind'], p['request_digest'])
        if ref['kind'] == 'approval-response': return (ref['kind'], c.digest(p['request']))
        if ref['kind'] == 'control-command': return (ref['kind'], c.digest([p['workorder'], p['sequence']]))
        if ref['kind'] == 'control-authority': return (ref['kind'], c.digest([p['workorder'], p['actor']]))
        return c.slot(ref)

    def knowledge(self, db):
        slots = copy.deepcopy(self._slots)
        for row in db.data['records']:
            slots.setdefault(self.slot(row['ref'], row['payload']), set()).add(c.slot(row['ref']))
        return slots

    def current(self, db, ref, now):
        p = db.resolve(ref, current=True)
        high = max(int(r['ref']['revision']) for r in db.data['records'] if c.slot(r['ref']) == c.slot(ref))
        need(int(ref['revision']) == high and high >= self._observed.get(c.slot(ref), 0), 'observed-rollback')
        need(self.knowledge(db)[self.slot(ref, p)] == {c.slot(ref)}, 'current-identity-conflict')
        a.a.valid_time(p, now)
        return p

    def _prepare(self, envelope):
        self.schemas.check(envelope); e = copy.deepcopy(envelope); q = e['request']
        need(q['source_base'] == self._base and q['input_cut'] == input_cut(e['database'], self._base), 'input-binding')
        need(e['payload_digest'] == c.digest(q), 'payload-digest')
        db = c.Database(e['database'], self.schemas)
        authdb = a.Database(e['database']['authorization'], self._auth.schemas, self._auth._commercial.schemas)
        authdb.lineage.scope(q['scope']); authdb.lineage.actor(q['actor'])
        need(q['actor']['kind'] == 'tenant_principal' and q['scope']['kind'] == 'principal', 'actor-profile')
        acting = authdb.lineage.actor_scope(q['actor'])
        need(all(acting[k] == q['scope'][k] for k in ('business_application', 'client_application', 'tenant')), 'actor-lineage')
        if self._auth._commercial._lineage is not None:
            self._auth._commercial._lineage.preserved_by(authdb.lineage)
        self._auth.knowledge(authdb); self._auth._commercial.evidence_bindings(authdb.commercial)
        bindings = dict(self._bindings)
        for ref in c.walk_refs(e):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        return e, q, db, authdb, bindings

    def _operation(self, authdb, ref, parent, scope, actor, now):
        grant, _ = self._auth.chain(authdb, parent, now)
        op = self._auth.current(authdb, ref, now)
        need(op['state'] == 'proposed' and op['actor'] == actor and op['scope'] == scope, 'operation-actor-scope')
        need((op['workorder'], op['run'], scope, actor) ==
             (grant['workorder'], grant['run'], grant['scope'], grant['actor']), 'operation-parent')
        need(a.operation_fits(op, grant['boundary']), 'approval-expansion')
        return op

    def _request_inputs(self, db, authdb, q, now):
        policy = self.current(db, q['policy'], now)
        need(policy['request_digest'] == c.digest(semantic(q)) and policy['effect'] == 'allow', 'approval-eligibility')
        parent, _ = self._auth.chain(authdb, q['parent'], now)
        need(q['max_uses'] <= parent['boundary']['max_uses'], 'approval-use-expansion')
        authdb.lineage.actor(policy['approver'])
        approver_scope = authdb.lineage.actor_scope(policy['approver'])
        need(policy['approver']['kind'] == 'tenant_principal' and
             all(approver_scope[k] == q['scope'][k] for k in ('business_application', 'client_application', 'tenant')), 'approver-lineage')
        a.exact_set(q['operations']); need(q['valid_from'] < q['expires_at'], 'approval-validity')
        a.a.valid_time(q, now)
        for ref in q['operations']:
            op = self._operation(authdb, ref, q['parent'], q['scope'], q['actor'], now)
            need(op['valid_from'] <= q['valid_from'] < q['expires_at'] <= op['expires_at'], 'approval-time-expansion')
        return policy

    def _grant_inputs(self, db, authdb, ref, now):
        p = self.resolve(ref, ('approval-grant',))
        need(self._grants.get(c.slot(ref)) == ref and p['status'] == 'active', 'approval-not-current-active')
        request = self.resolve(p['request'], ('approval-request',))['request']
        policy = self._request_inputs(db, authdb, request, now)
        response = self.current(db, p['response'], now)
        need(response['request'] == p['request'] and response['actor'] == policy['approver'] and
             response['response'] == 'approve', 'approval-response-binding')
        decision = self.resolve(p['decision'], ('approval-decision',))
        need(self._decisions.get(c.key(p['request'])) == p['decision'] and decision['outcome'] == 'granted', 'approval-decision-current')
        return p, request

    def _watermark(self, grant, expected=None):
        ref = self._uses.get(c.slot(grant))
        need(ref is not None and (expected is None or expected == ref), 'use-expected-current')
        return ref, self.resolve(ref, ('approval-watermark',))

    def _reservation(self, original):
        p = self.resolve(original, ('approval-reservation',))
        _, mark = self._watermark(p['grant'])
        current = next((r for r in mark['reservations'] if c.slot(r) == c.slot(original)), None)
        need(current is not None, 'reservation-not-owned')
        return current, self.resolve(current, ('approval-reservation',))

    def _new_watermark(self, grant, reservation, fresh):
        old, p = self._watermark(grant)
        refs = [r for r in p['reservations'] if c.slot(r) != c.slot(reservation)] + [reservation]
        row = c.record('approval-watermark', old['id'], dict(grant=grant, previous=old,
            reservations=a.a.ordered(refs)), str(int(old['revision']) + 1))
        fresh.append(row); self._uses[c.slot(grant)] = row['ref']
        return row['ref']

    def _approval_input(self, authdb, q, now):
        need('approval' in q and self._context['mode'] in ('authorize', 'consume'), 'approval-owner-context')
        original = q['approval']; current, reservation = self._reservation(original)
        grant, request = self._grant_inputs(self._context['db'], authdb, reservation['grant'], now)
        need((reservation['subject'], reservation['actor'], reservation['scope']) ==
             (q['subject'], q['actor'], q['scope']) and q['parent'] == request['parent'], 'approval-use-binding')
        need(q['subject'] in request['operations'], 'operation-not-approved')
        if self._context['mode'] == 'authorize':
            need(current == original and reservation['status'] == 'reserved', 'reservation-not-available')
            self._watermark(reservation['grant'], self._context['expected_use'])
            need(self._context['expected_use'] is not None, 'use-cas-required')
        else:
            need(reservation['status'] == 'consumed' and reservation['previous'] == original and
                 reservation['authorization'] == self._context['decision'], 'authorization-consumption-binding')

    def _rule(self, db, q, now):
        p = self.current(db, q['rule'], now)
        need((p['request_digest'], p['scope'], p['actor']) ==
             (c.digest(semantic(q)), q['scope'], q['actor']), 'control-rule-binding')
        return p

    def _intervention_inputs(self, db, authdb, q, now):
        policy = self._rule(db, q, now)
        target = self._auth.resolve(q['target'], ('workorder-grant', 'run-grant'))
        need(self._auth._heads.get(c.slot(q['target'])) == q['target'] and target['status'] == 'active', 'intervention-current-target')
        need((target['scope'], target['actor']) == (q['scope'], q['actor']), 'intervention-boundary')
        if q['action'] == 'reduce':
            need(q['boundary'] is not None and a.contracts(q['boundary'], target['boundary']), 'intervention-expansion')
        else: need(q['boundary'] is None, 'unexpected-intervention-boundary')
        return policy

    def _auth_event(self, q, authdb):
        request = q['authorization']
        need(request['operation'] == q['operation'] and
             all(request[k] == q[k] for k in ('actor', 'scope', 'now', 'idempotency')), 'authorization-envelope-binding')
        return dict(database=authdb.data, request=request, payload_digest=c.digest(request))

    def _observe(self, db, authdb):
        self._slots = self.knowledge(db)
        for row in db.data['records']:
            ref = row['ref']; self._observed[c.slot(ref)] = max(self._observed.get(c.slot(ref), 0), int(ref['revision']))
        self._auth._slots, self._auth._topologies = self._auth.knowledge(authdb)
        for rows, observed in ((authdb.data['records'], self._auth._observed),
                               (authdb.commercial.data['records'], self._auth._commercial._observed)):
            for row in rows:
                ref = row['ref']; observed[c.slot(ref)] = max(observed.get(c.slot(ref), 0), int(ref['revision']))
        self._auth._commercial._authority_slots = self._auth._commercial.authority_slots(authdb.commercial)
        self._auth._commercial._attestations = self._auth._commercial.evidence_bindings(authdb.commercial)
        self._auth._commercial._lineage = authdb.lineage

    def _apply(self, e, q, db, authdb, bindings):
        request = c.record('approval-event', c.digest(['ct16.event', q['idempotency']]),
                           dict(request=q, payload_digest=e['payload_digest'], source_base=self._base))
        fresh = [request]; result = dict(fixture_conformant=True, **NO_GRANTS)
        op = q['operation']; self._context = dict(mode=op, db=db, expected_use=q.get('expected_use'))
        if op == 'request-approval':
            self._request_inputs(db, authdb, q, q['now'])
            row = c.record('approval-request', c.digest(['ct16.request', q['idempotency']]), dict(request=q, event=request['ref']))
            fresh.append(row); result['request'] = row['ref']
        elif op == 'decide':
            source = self.resolve(q['request'], ('approval-request',))['request']
            need(q['scope'] == source['scope'] and c.key(q['request']) not in self._decisions, 'decision-expected-absence')
            outcome = 'unresolved'
            try:
                policy = self._request_inputs(db, authdb, source, q['now'])
                response = self.current(db, q['response'], q['now'])
                need(response['request'] == q['request'] and response['actor'] == q['actor'] == policy['approver'], 'approver-response')
                outcome = {'approve': 'granted', 'deny': 'denied', 'unknown': 'unresolved'}[response['response']]
            except Rejection: pass
            row = c.record('approval-decision', c.digest(['ct16.decision', q['request']]),
                dict(request=q['request'], response=q['response'], approver=q['actor'], policy=source['policy'], outcome=outcome, event=request['ref']))
            fresh.append(row); self._decisions[c.key(q['request'])] = row['ref']; result.update(decision=row['ref'], outcome=outcome)
            if outcome == 'granted':
                grant = c.record('approval-grant', c.digest(['ct16.grant', q['request']]),
                    dict(request=q['request'], decision=row['ref'], response=q['response'], status='active', previous=None))
                mark = c.record('approval-watermark', c.digest(['ct16.watermark', grant['ref']]),
                                dict(grant=grant['ref'], reservations=[], previous=None))
                fresh.extend([grant, mark]); self._grants[c.slot(grant['ref'])] = grant['ref']; self._uses[c.slot(grant['ref'])] = mark['ref']
                result.update(grant=grant['ref'], watermark=mark['ref'])
        elif op == 'reserve':
            grant, source = self._grant_inputs(db, authdb, q['grant'], q['now'])
            need((q['scope'], q['actor']) == (source['scope'], source['actor']) and q['subject'] in source['operations'], 'reservation-scope')
            old, mark = self._watermark(q['grant'], q['expected_use'])
            states = [self.resolve(r, ('approval-reservation',)) for r in mark['reservations']]
            unavailable = [p for p in states if p['status'] in ('reserved', 'consumed')]
            need(len(unavailable) < source['max_uses'] and not any(p['subject'] == q['subject'] for p in unavailable), 'approval-exhausted-or-reserved')
            row = c.record('approval-reservation', c.digest(['ct16.reservation', q['idempotency']]),
                dict(grant=q['grant'], subject=q['subject'], scope=q['scope'], actor=q['actor'], status='reserved',
                     previous=None, watermark=old, event=request['ref'], authorization=None))
            fresh.append(row); result.update(reservation=row['ref'], watermark=self._new_watermark(q['grant'], row['ref'], fresh))
        elif op == 'release':
            current, p = self._reservation(q['reservation'])
            need(current == q['reservation'] and p['status'] == 'reserved' and p['authorization'] is None, 'release-after-authorization-or-stale')
            need((q['scope'], q['actor']) == (p['scope'], p['actor']), 'release-actor')
            self._watermark(p['grant'], q['expected_use'])
            row = c.record('approval-reservation', current['id'], dict(p, status='released', previous=current, event=request['ref']), str(int(current['revision']) + 1))
            fresh.append(row); result.update(reservation=row['ref'], watermark=self._new_watermark(p['grant'], row['ref'], fresh))
        elif op == 'revoke':
            p = self.resolve(q['grant'], ('approval-grant',)); source = self.resolve(p['request'], ('approval-request',))['request']
            need(self._grants.get(c.slot(q['grant'])) == q['grant'] == q['expected'] and p['status'] == 'active', 'revoke-expected-current')
            need(q['scope'] == source['scope'] and self._rule(db, q, q['now'])['effect'] == 'allow', 'revocation-rule')
            row = c.record('approval-grant', q['grant']['id'], dict(p, status='revoked', previous=q['grant'], revocation=request['ref']), str(int(q['grant']['revision']) + 1))
            fresh.append(row); self._grants[c.slot(row['ref'])] = row['ref']; result['grant'] = row['ref']
        elif op in ('authorize', 'consume'):
            if op == 'consume': self._context['decision'] = q['authorization']['decision']
            auth_result = self._auth.apply(self._auth_event(q, authdb)); result['authorization'] = auth_result
            if op == 'authorize' and auth_result['outcome'] == 'authorized' and 'approval' in q['authorization']:
                original = q['authorization']['approval']; current, p = self._reservation(original)
                need(current == original and p['status'] == 'reserved', 'approval-atomic-use')
                row = c.record('approval-reservation', original['id'], dict(p, status='consumed', previous=original,
                    authorization=auth_result['decision'], event=request['ref']), str(int(original['revision']) + 1))
                fresh.append(row); result.update(reservation=row['ref'], watermark=self._new_watermark(p['grant'], row['ref'], fresh))
        elif op == 'intervene':
            identity = c.digest(['ct16.intervention', list(c.slot(q['target'])), q['action']])
            old = self._interventions.get(identity); need(q['expected'] == old, 'intervention-expected-current')
            outcome = 'unresolved'
            try:
                rule = self._intervention_inputs(db, authdb, q, q['now'])
                outcome = {'allow': 'allowed', 'deny': 'denied', 'unknown': 'unresolved'}[rule['effect']]
            except Rejection: pass
            row = c.record('safety-intervention-decision', identity, dict(request=q, outcome=outcome, previous=old, event=request['ref']),
                           str(int(old['revision']) + 1) if old else '1')
            fresh.append(row); self._interventions[identity] = row['ref']; result.update(decision=row['ref'], outcome=outcome)
        elif op == 'check-intervention':
            p = self.resolve(q['decision'], ('safety-intervention-decision',))
            need(self._interventions.get(q['decision']['id']) == q['decision'] and p['outcome'] == 'allowed', 'intervention-not-current')
            need((p['request']['scope'], p['request']['actor']) == (q['scope'], q['actor']), 'intervention-consumer-binding')
            need(self._intervention_inputs(db, authdb, p['request'], q['now'])['effect'] == 'allow', 'intervention-rule-drift')
            result['fixture_intervention_consumable'] = True
        else:
            command = self.current(db, q['command'], q['now']); authority = self.current(db, command['authority'], q['now'])
            need((command['scope'], command['actor']) == (q['scope'], q['actor']), 'control-actor')
            need((authority['scope'], authority['actor'], authority['workorder']) ==
                 (q['scope'], q['actor'], command['workorder']) and command['action'] in authority['actions'], 'control-authority')
            operation = self._auth.current(authdb, command['subject'], q['now'])
            need((operation['workorder'], operation['run'], operation['action'], operation['target'], operation['payload_digest']) ==
                 (command['workorder'], command['run'], command['action'], command['resource'], c.digest(command_payload(command))), 'control-operation-binding')
            key = c.digest(list(c.slot(command['workorder'])))
            need(command['sequence'] == self._sequences.get(key, 0) + 1, 'control-sequence')
            consume = dict(operation='consume', issuer='BP04', idempotency=q['idempotency'], scope=q['scope'], actor=q['actor'], now=q['now'],
                input_cut=a.input_cut(authdb.data, self._auth._base), subject=command['subject'], decision=command['authorization'])
            self._context.update(mode='consume', decision=command['authorization'])
            result['authorization'] = self._auth.apply(dict(database=authdb.data, request=consume, payload_digest=c.digest(consume)))
            self._sequences[key] = command['sequence']; result['fixture_control_consumable'] = True
        publication = c.record('approval-publication-intent', c.digest(['ct16.publication', q['idempotency']]),
            dict(issuer=q['issuer'], request=request['ref'], facts=[r['ref'] for r in fresh[1:]],
                 authorization_facts=[r['ref'] for r in result.get('authorization', {}).get('records', [])]))
        fresh.append(publication)
        for row in fresh:
            bounded(row, 'record')
            for ref in c.walk_refs(row):
                need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'owned-reference-rebind')
                bindings[c.key(ref)] = ref['digest']
            self._records[c.key(row['ref'])] = row
        for key, digest in self._auth._bindings.items():
            need(key not in bindings or bindings[key] == digest, 'authorization-reference-rebind')
            bindings[key] = digest
        self._bindings = bindings; self._auth._bindings = dict(bindings)
        self._observe(db, authdb); self._now = q['now']; self._auth._now = max(self._auth._now, q['now'])
        self._history.append(e); self._bytes += bounded(e, 'envelope')
        result['records'] = fresh; self._replays[q['idempotency']] = e['payload_digest'], copy.deepcopy(result)
        del self._context
        return copy.deepcopy(result)

    def apply(self, envelope):
        e, q, db, authdb, bindings = self._prepare(envelope)
        previous = self._replays.get(q['idempotency'])
        if previous is not None:
            need(previous[0] == e['payload_digest'], 'idempotency-conflict')
            return copy.deepcopy(previous[1])
        need(q['now'] >= self._now, 'time-rollback')
        need(len(self._history) < 64 and self._bytes + bounded(e, 'envelope') <= 8 * 1024 * 1024, 'history-limit')
        # Schemas are immutable mechanics. All domain state, including CT15, is
        # cloned before any mutation, and exposed only after every check succeeds.
        schemas = (self.schemas, self._auth.schemas, self._auth._commercial.schemas)
        staged = copy.deepcopy(self, {id(s): s for s in schemas})
        result = staged._apply(e, q, db, authdb, bindings)
        self.__dict__ = staged.__dict__; self._auth.owner = self
        return result


SOURCE_SPEC = (('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '## Identity spaces', '## Eligibility and applicability'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Failure convergence matrix'), ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '## Multi-agent and control boundary', '## Context and Conversation'), ('02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md', '1893343d58601fdc66a100dc3d8beb964d259060938837bf49e5b9bbd9f20d26', '### State and immutable inputs', '### WorkOrder transition matrix'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Authorization lineage and contraction', '## Credential identity reference and grant'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '### F3: finite-use approval and control', '### F4: Credential separation'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '### F5: cross-slice non-authority', None), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP03-002-R1 -->', '<!-- ADR-CANONICAL-START:ADR-BP03-003-R1 -->'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'))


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
    from test_approval_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
