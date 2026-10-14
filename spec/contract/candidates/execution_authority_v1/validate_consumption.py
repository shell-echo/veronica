#!/usr/bin/env python3
"""CT58 finite BP03 current consumption -> actual BP01 non-creation application."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT58 run.py with -I -S -B')
import copy
import json
from pathlib import Path
import run as launcher
from pins import UPSTREAM

ROOT = Path(__file__).resolve().parent
for name, sha in UPSTREAM.items(): launcher.checked(ROOT.parent / name, sha)
p = launcher.load_checked('_ct58_approval', ROOT.parent / 'approval_v1/validate_approval.py',
                          UPSTREAM['approval_v1/validate_approval.py'])
a, c, need, Rejection = p.a, p.c, p.need, p.Rejection
e = a.a.execution
MANAGED = {'authorization', 'grant', 'control', 'intervention'}
PREFIX = 'ct58:consumer:'
NO_GRANTS = dict(p.NO_GRANTS, fixture_execution_applied=False, historical_replay=False)


def clone(value):
    """Keep only immutable Schema mechanics shared across detached model copies."""
    schemas = [value._machine.schemas, value._authority.schemas, value._authority._auth.schemas,
               value._authority._auth._commercial.schemas]
    return copy.deepcopy(value, {id(s): s for s in schemas})


def transition_ref(request):
    return dict(kind='resource', id='ct58-transition:' + request['idempotency'], revision='1', digest=e.digest(request))


def mapped_proof(role, source, request):
    body = dict(role=role, issuer='BP03', request_digest=e.digest(request), current=True, status='satisfied')
    identity = c.digest(['ct58.current-consumption', role, source, body['request_digest']])
    return dict(ref=e.ref('predicate', identity, '1', body), **body)


class AuthorizationSchemas(a.Schemas):
    def __init__(self):
        super().__init__()
        data = copy.deepcopy(self.validator.schema)
        data['$id'] = 'urn:veronica:ct58:unissued:execution-authorization'
        reference = copy.deepcopy(e.Schemas().validator.schema['$defs']['ref'])
        for kind, phases in (('execution-workorder', ['open', 'closing', 'closed', 'unknown']),
                             ('execution-run', ['ready', 'running', 'waiting', 'suspending', 'suspended', 'stopping', 'closed', 'unknown'])):
            definition = data['$defs'][kind]
            definition['properties']['state']['enum'] = phases
            definition['properties']['execution_source'] = reference
            definition['required'].append('execution_source')
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)


class Authorization(p._Authorization):
    def _projection(self, db, anchor, now):
        old = db.resolve(anchor)
        heads = [ref for ref in db.data['current'] if c.slot(ref) == c.slot(anchor)]
        need(len(heads) == 1, 'execution-projection-current')
        latest = self.current(db, heads[0], now)
        kind = {'execution-workorder': 'workorder', 'execution-run': 'run'}.get(anchor['kind'])
        need(kind is not None, 'execution-projection-kind')
        state = self.owner.execution
        actual = state['workorder'] if kind == 'workorder' else state['runs'].get(anchor['id'])
        need(actual is not None and actual['id'] == anchor['id'], 'execution-projection-target')
        for body in (old, latest):
            source = body['execution_source']
            rows = [r for r in state['history'] if r['ref'] == source]
            need(source['kind'] == kind and source['id'] == anchor['id'] and len(rows) == 1,
                 'execution-projection-source')
            fact = rows[0]['payload']['fact']
            need(body['scope'] == self.owner.scope and body['state'] == fact['phase'], 'execution-projection-fact')
            if kind == 'run':
                need(body['workorder']['kind'] == 'execution-workorder' and body['workorder']['id'] == fact['workorder'], 'projection-workorder')
                need((body['parent']['id'] if body['parent'] else None) == fact['parent'], 'projection-parent')
                if body['parent']: need(body['parent']['kind'] == 'execution-run', 'projection-parent-kind')
        need(latest['execution_source'] == state['current'][kind + ':' + anchor['id']], 'stale-execution-projection')
        need(latest['state'] not in ('closed', 'unknown'), 'execution-target-closed-or-unknown')
        # A grant binds immutable topology. Currentness comes from the separately
        # verified latest source, never from promoting this historical anchor.
        if kind == 'run':
            need((old['workorder'], old['parent']) == (latest['workorder'], latest['parent']), 'projection-topology-drift')
        return old

    def topology(self, db, q, now):
        wo = self._projection(db, q['workorder'], now)
        need(wo['scope'] == q['scope'] == self.owner.scope, 'workorder-boundary')
        if q['run'] is None: return None
        run = self._projection(db, q['run'], now)
        need(run['scope'] == q['scope'] and run['workorder'] == q['workorder'], 'run-boundary')
        return run


class Authority(p.Model):
    def __init__(self, source, execution, scope):
        super().__init__(source, [])
        self.execution, self.scope = copy.deepcopy(execution), copy.deepcopy(scope)
        # Replace only the empty internal model at construction. Existing CT16
        # methods dispatch to this explicit adapter; no upstream global is edited.
        self._auth = Authorization(source, schemas=AuthorizationSchemas())
        self._auth.owner = self
        self._bindings = dict(self._auth._bindings)

    def remember(self, database):
        self.schemas.check(database, 'database')
        db = c.Database(database, self.schemas)
        authdb = a.Database(database['authorization'], self._auth.schemas, self._auth._commercial.schemas)
        if self._auth._commercial._lineage is not None:
            self._auth._commercial._lineage.preserved_by(authdb.lineage)
        bindings = dict(self._bindings)
        for ref in c.walk_refs(database):
            need(c.key(ref) not in bindings or bindings[c.key(ref)] == ref['digest'], 'reference-rebind')
            bindings[c.key(ref)] = ref['digest']
        self._observe(db, authdb)
        self._bindings = bindings
        self._auth._bindings = dict(bindings)


class Model:
    """Fixed protected prior journal; all new transitions enter the guarded API."""
    def __init__(self, execution_history, scope, actor, source_history, history=()):
        need(type(execution_history) in (tuple, list) and 0 < len(execution_history) <= 64, 'execution-history-limit')
        self._machine = e.Machine()
        total = 0
        for envelope in execution_history:
            e.common.json_value(envelope); total += len(e.common.canonical_json(envelope))
            need(total <= 4 * 1024 * 1024, 'execution-history-size')
            self._machine.apply(envelope)
        state = self._machine.snapshot()
        need(state['workorder'] is not None, 'execution-base-missing')
        self._scope, self._actor = copy.deepcopy(scope), copy.deepcopy(actor)
        lineage = [c.digest(scope[k]) for k in ('business_application', 'client_application', 'tenant', 'principal')]
        need(scope['kind'] == 'principal' and state['workorder']['lineage'] == lineage, 'execution-base-lineage')
        self._authority = Authority(source_history, state, scope)
        lineage_view = self._authority._auth._commercial._lineage
        need(lineage_view is not None, 'protected-lineage-required')
        lineage_view.scope(scope); lineage_view.actor(actor)
        acting = lineage_view.actor_scope(actor)
        need(actor['kind'] == 'tenant_principal' and all(scope.get(k) == value for k, value in acting.items() if k != 'kind'),
             'configured-actor-scope')
        self._base = c.digest([execution_history, scope, actor, source_history])
        self._history, self._audits = [], {}
        # Existing CT06 applications remain historical, including their B records.
        # They must never enter this consumer as a fresh execution application.
        self._dispositions = copy.deepcopy(self._machine._dispositions)
        self._now, self._bytes = self._authority._now, 0
        need(type(history) in (tuple, list) and len(history) <= 64, 'history-limit')
        for event in history:
            count = len(self._history); self.apply(event)
            need(len(self._history) == count + 1, 'duplicate-history-event')

    def history(self): return copy.deepcopy(self._history)
    def snapshot(self):
        return copy.deepcopy(dict(execution=self._machine.snapshot(), authority=self._authority.snapshot(),
                                  dispositions=self._dispositions, audits=self._audits, now=self._now, source_base=self._base))

    def _authority_event(self, event):
        need(set(event) == {'kind', 'owner', 'event'}, 'authority-event-shape')
        envelope = event['event']; q = envelope['request']
        need(not q['idempotency'].startswith(PREFIX), 'reserved-consumer-identity')
        need(event['owner'] in ('authorization', 'approval'), 'authority-owner')
        owner = self._authority._auth if event['owner'] == 'authorization' else self._authority
        historical = q['idempotency'] in owner._replays
        need(historical or q['now'] >= self._now, 'time-rollback')
        self._authority.execution = self._machine.snapshot()
        if event['owner'] == 'authorization':
            need(q['operation'] in ('workorder-grant', 'run-grant', 'revoke'), 'authorization-issuance-only')
            result = self._authority._auth.apply(envelope)
            for key, value in self._authority._auth._bindings.items():
                need(key not in self._authority._bindings or self._authority._bindings[key] == value, 'authority-binding')
            self._authority._bindings.update(self._authority._auth._bindings)
        else:
            need(event['owner'] == 'approval' and q['operation'] in
                 ('request-approval', 'decide', 'reserve', 'release', 'revoke', 'authorize', 'intervene'), 'approval-issuance-only')
            result = self._authority.apply(envelope)
        if historical: return dict(result, historical_replay=True)
        self._now = q['now']; self._authority._now = max(self._authority._now, q['now'])
        return result

    def _consume(self, event, request):
        now, database = event['now'], event['database']
        roles = set(e.required_roles(request)) & MANAGED
        if not roles:
            need(database is None and event['decision'] is None and event['command'] is None, 'convergence-has-no-new-authority')
            return {}, None
        need(database is not None, 'authority-database-required')
        authority = self._authority
        authority.execution = self._machine.snapshot()
        authority.remember(database)
        # After remembering adverse observations, checks are speculative. Only
        # an applied BP01 successor commits the BP01 command-consumer sequence.
        candidate = copy.deepcopy(authority, {id(s): s for s in
                   (authority.schemas, authority._auth.schemas, authority._auth._commercial.schemas)})
        candidate._auth.owner = candidate
        q = dict(issuer='BP01', idempotency=PREFIX + request['idempotency'], now=now,
                 scope=self._scope, actor=self._actor, source_base=candidate._base)
        sources = {}
        if 'intervention' in roles:
            need(event['command'] is None and event['decision'] is not None, 'intervention-input')
            value = candidate.resolve(event['decision'], ('safety-intervention-decision',))['request']
            grant = candidate._auth.resolve(value['target'], ('run-grant', 'workorder-grant'))
            target = grant['run'] or grant['workorder']
            need(target['id'] == (request['run'] if grant['run'] else request['workorder']), 'intervention-execution-target')
            need(grant['run'] is not None or request['operation'] == 'wo.request-cancel', 'intervention-target-granularity')
            allowed = (value['action'] == 'pause' and request['operation'] == 'run.request-suspend') or (
                value['action'] == 'revoke' and (request['operation'] == 'wo.request-cancel' or
                    request['operation'] in ('run.request-stop', 'run.record-drain') and request['data']['reason'] == 'cancel'))
            need(allowed, 'intervention-action-scope')
            q.update(operation='check-intervention', decision=event['decision'])
            sources['intervention'] = event['decision']
        else:
            need(event['decision'] is not None, 'authorization-required')
            decision = candidate._auth.resolve(event['decision'], ('authorization-decision',))
            op_ref = decision['subject']
            authdb = a.Database(database['authorization'], candidate._auth.schemas, candidate._auth._commercial.schemas)
            operation = candidate._auth.current(authdb, op_ref, now)
            acting_run = request['peer'] if request['operation'] == 'run.spawn' else request['run']
            need(operation['workorder']['id'] == request['workorder'] and operation['run']['id'] == acting_run, 'operation-execution-target')
            need(operation['scope'] == self._scope and operation['actor'] == self._actor, 'operation-actor-scope')
            fact = self._machine.snapshot()['runs'].get(acting_run)
            need(fact is not None and operation['purpose'] == fact['criteria']['purpose'], 'operation-purpose')
            need(operation['target'] == transition_ref(request), 'operation-exact-request-target')
            sources['authorization'] = event['decision']
            if 'grant' in roles: sources['grant'] = decision['parent']
            if 'control' in roles:
                need(event['command'] is not None, 'control-command-required')
                db = c.Database(database, candidate.schemas)
                command = candidate.current(db, event['command'], now)
                action = 'pause' if request['operation'] == 'run.request-suspend' else 'cancel'
                need(command['action'] == action and command['resource'] == transition_ref(request), 'control-execution-payload')
                need(command['idempotency'] == request['idempotency'] and command['authorization'] == event['decision'], 'control-execution-identity')
                need(request['control'] == dict(authority=c.digest(command['authority']), sequence=str(command['sequence'])), 'control-normalization')
                q.update(operation='check-control', command=event['command'])
                sources['control'] = event['command']
            else:
                need(event['command'] is None and operation['action'] == request['operation'] and
                     operation['payload_digest'] == e.digest(request), 'operation-exact-payload')
                authq = dict(operation='consume', issuer='BP04', idempotency=q['idempotency'], scope=self._scope,
                             actor=self._actor, now=now, subject=op_ref, decision=event['decision'],
                             input_cut=a.input_cut(database['authorization'], candidate._auth._base))
                q.update(operation='consume', issuer='BP04', authorization=authq)
        q['input_cut'] = p.input_cut(database, candidate._base)
        result = candidate.apply(dict(database=database, request=q, payload_digest=c.digest(q)))
        flag = ('fixture_intervention_consumable' if 'intervention' in roles else
                'fixture_control_consumable' if 'control' in roles else None)
        need(result[flag] if flag else result['authorization']['fixture_authorization_consumable'], 'current-consumption-required')
        return sources, candidate

    def _transition(self, event):
        need(set(event) == {'kind', 'execution', 'database', 'decision', 'command', 'now'}, 'transition-event-shape')
        envelope = event['execution']; self._machine.schemas.check(envelope)
        request = envelope['request']; identity = request['idempotency']; payload = e.digest(request)
        prior = self._dispositions.get(identity)
        if prior is not None:
            need(prior['payload'] == payload, 'idempotency-payload-conflict')
            result = dict(NO_GRANTS)
            result.update(copy.deepcopy(prior['result']))
            return dict(result, historical_replay=True, fixture_execution_applied=False)
        need(type(event['now']) is int and self._now <= event['now'] <= 2147483647, 'time-rollback-or-range')
        need(request['operation'] not in ('wo.create', 'run.create-root'), 'noncreation-only')
        need(request['lineage'] == self._machine.snapshot()['workorder']['lineage'] and
             request['actor'] == c.digest(self._actor), 'execution-actor-lineage')
        # CT06 validates immutable decision bytes before it can persist B. Do
        # the same before a BP03 failure can short-circuit the reducer here.
        decision = envelope['decision']; ref = decision['ref']
        body = {k: value for k, value in decision.items() if k != 'ref'}
        need(ref['kind'] == 'decision' and ref['digest'] == e.digest(body), 'decision-digest')
        for disposition in self._dispositions.values():
            old = disposition['decision']
            need((old['id'], old['revision']) != (ref['id'], ref['revision']) or old == ref, 'decision-rebind')
        e.Machine._bind_references(envelope, copy.deepcopy(self._machine.snapshot()['reference_bindings']))
        try:
            sources, authority = self._consume(event, request)
            for proof in envelope['proofs']:
                if proof['role'] in MANAGED:
                    need(proof['role'] in sources and proof == mapped_proof(proof['role'], sources[proof['role']], request), 'managed-proof-binding')
            applied = self._machine.apply(envelope)
            if applied['path'] == 'A' and authority is not None:
                self._authority = authority
            result = dict(NO_GRANTS, **{k: v for k, v in applied.items() if k not in NO_GRANTS})
            result['fixture_execution_applied'] = applied['path'] == 'A'
        except Rejection as error:
            result = dict(NO_GRANTS, path='B', disposition='unresolved', code='authority:' + error.code, successors=[])
        self._now = event['now']
        self._dispositions[identity] = dict(payload=payload, decision=envelope['decision']['ref'], result=copy.deepcopy(result))
        return result

    def apply(self, event):
        need(type(event) is dict and event.get('kind') in ('authority', 'transition', 'audit'), 'event-kind')
        # Charge each already-bounded segment independently: no generic JSON
        # limit is weakened to accommodate nested owner databases.
        if event['kind'] == 'authority':
            size = (a.bounded if event.get('owner') == 'authorization' else p.bounded)(event['event'], 'envelope')
        elif event['kind'] == 'transition':
            e.common.json_value(event['execution']); size = len(e.common.canonical_json(event['execution']))
            if event.get('database') is not None: size += p.bounded(event['database'], 'database')
            for key in ('decision', 'command', 'now'): e.common.json_value(event[key])
        else:
            e.common.json_value(event); size = len(e.common.canonical_json(event))
        staged = clone(self)
        if event['kind'] == 'authority': result = staged._authority_event(event)
        elif event['kind'] == 'transition': result = staged._transition(event)
        else:
            need(set(event) == {'kind', 'id', 'application'}, 'audit-event-shape')
            need(type(event['id']) is str and 0 < len(event['id']) <= 256 and
                 type(event['application']) is str and 0 < len(event['application']) <= 256, 'audit-identity')
            e.common.identity_parts(['ct58.audit', event['id'], event['application']])
            source = staged._dispositions.get(event['application'])
            need(source is not None and source['result']['path'] == 'B', 'audit-without-denial')
            row = dict(application=event['application'], decision=source['decision'], payload=source['payload'])
            need(event['id'] not in staged._audits or staged._audits[event['id']] == row, 'audit-conflict')
            historical = event['id'] in staged._audits
            staged._audits[event['id']] = row
            result = dict(NO_GRANTS, audit=copy.deepcopy(row))
            result['historical_replay'] = historical
        if result.get('historical_replay'): return copy.deepcopy(result)
        need(len(self._history) < 64 and self._bytes + size <= 16 * 1024 * 1024, 'history-limit')
        staged._history.append(copy.deepcopy(event)); staged._bytes += size
        self.__dict__ = staged.__dict__; self._authority._auth.owner = self._authority
        return copy.deepcopy(result)


def check_source():
    for name, sha in UPSTREAM.items(): launcher.checked(ROOT.parent / name, sha)
    e.check_source(); a.check_source(); p.check_source()
    return {'current_architecture': launcher.REVISION, 'noncreation_operations': len(e.RUN_EDGES) + len(e.WO_EDGES) - 2,
            'full_contract': False, 'platform_gate': False}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source()
    import unittest
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_consumption.py')
    need(suite.countTestCases() > 0, 'fixtures-missing')
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful(): raise SystemExit(1)
    print(json.dumps(check_source(), sort_keys=True))
