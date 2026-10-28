#!/usr/bin/env python3
"""Unissued CT82: actual required direct-child result, with parent wait preserved."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT82 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

p = launcher.load_base()
c, e, s, need, Rejection = p.c, p.e, p.s, p.need, p.Rejection
ROOT = Path(__file__).resolve().parent


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_child_result.py')}
    return dict(revision='ct82-unissued-direct-child-result-v1', digest=c.digest(hashes),
                result_inputs=p.contract_inputs(), parent_files=c.digest(launcher.pins.FILES))


class Model(p.Model):
    def __init__(self, config, execution_history, source_config, history=()):
        total = sum(p.bounded(x) for x in (config, source_config))
        need(type(config) is dict and set(config) == {'scope', 'actor', 'workorder', 'parent', 'run', 'criteria', 'inputs'}, 'config-shape')
        need(s.same(config['inputs'], contract_inputs()), 'child-contract-inputs')
        need(type(execution_history) in (tuple, list) and len(execution_history) == 4, 'child-bootstrap-profile')
        execution_history = list(execution_history)
        self._source = s.Model(source_config)
        lineage = c.reuse.Snapshot(source_config['lineage'], c.reuse.Schemas())
        lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['actor']['kind'] == 'tenant_principal' and config['scope']['kind'] == 'principal', 'principal-profile')
        need(config['actor'] == source_config['actor'] and lineage.actor_scope(config['actor']) == config['scope'], 'actor-scope')
        lineage.contraction(source_config['scope'], config['scope'])
        self._execution = e.Machine()
        self._config = copy.deepcopy(config)
        self._reserved = set()
        expected_lineage = [c.digest(config['scope'][k]) for k in ('business_application', 'client_application', 'tenant', 'principal')]
        for index, (envelope, operation) in enumerate(zip(execution_history, ('wo.create', 'run.activate', 'run.spawn', 'run.handoff'))):
            total += p.bounded(envelope)
            need(total <= p.MAX_TOTAL_BYTES, 'composite-journal-limit')
            self._execution.schemas.check(envelope)
            q = envelope['request']
            need(q['operation'] == operation and q['workorder'] == config['workorder'], 'child-bootstrap-operation')
            target = config['run'] if index == 2 else config['parent']
            peer = config['parent'] if index == 2 else config['run'] if index == 3 else None
            need((q['run'], q['peer']) == (target, peer), 'child-bootstrap-target')
            need(q['actor'] == c.digest(config['actor']) and q['lineage'] == expected_lineage, 'execution-actor-lineage')
            need(q['idempotency'] not in self._reserved, 'duplicate-bootstrap-event')
            need(self._execution.apply(envelope)['path'] == 'A', 'child-bootstrap-not-applied')
            self._reserved.add(q['idempotency'])
        state = self._execution.snapshot()
        wo, runs = state['workorder'], state['runs']
        need(wo['root'] == config['parent'] and wo['phase'] == 'open' and set(runs) == {config['parent'], config['run']}, 'direct-child-tree')
        parent, child = runs[config['parent']], runs[config['run']]
        need(parent['parent'] is None and parent['phase'] == 'waiting' and parent['children'] == {'required': config['run']}, 'parent-handoff-profile')
        need(parent['criteria']['child_roles'] == [dict(role='required', required=True)], 'required-child-role')
        need(parent['wait']['kind'] == 'handoff' and parent['wait']['child'] == config['run'] and not state['wait_uses'], 'parent-handoff-profile')
        need(child['parent'] == config['parent'] and child['role'] == 'required' and child['phase'] == 'running' and not child['children'], 'direct-child-tree')
        criteria = child['criteria']
        need(criteria['ref'] == config['criteria'] and criteria['child_roles'] == [] and not criteria['allow_no_result'], 'immutable-required-result')
        need(criteria['purpose'] == parent['criteria']['purpose'] == source_config['purpose'], 'criteria-purpose')
        self._execution_history = copy.deepcopy(list(execution_history))
        self._parent_fact, self._workorder_fact = copy.deepcopy(parent), copy.deepcopy(wo)
        self._admission = copy.deepcopy(execution_history[2])  # Actual child creation, not root impersonation.
        self._source_config = copy.deepcopy(source_config)
        self._initial = self._execution.current()
        self._invocation = p.invocation_reference(config, self._admission, self._initial, source_config)
        self._base = p.journal_digest(['ct82.direct-child-base.v1', config, execution_history, source_config])
        self._history, self._claims, self._bytes = [], {}, total
        need(type(history) in (tuple, list) and len(history) <= p.MAX_EVENTS, 'composite-history-limit')
        for event in history:
            before = len(self._history); self._execute(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')
        self._seal()

    def _view(self):
        return dict(super()._view(), execution_history=self._execution_history, reserved=self._reserved,
                    parent_fact=self._parent_fact, workorder_fact=self._workorder_fact)

    def _preserved(self):
        state = self._execution.snapshot()
        need(s.same(state['workorder'], self._workorder_fact) and
             s.same(state['runs'][self._config['parent']], self._parent_fact) and
             not state['wait_uses'], 'parent-workorder-preserved')

    def _execute(self, event):
        p.bounded(event)
        need(type(event) is dict and type(event.get('envelope')) is dict and
             type(event['envelope'].get('request')) is dict, 'event-request')
        q = event['envelope']['request']
        need(type(q.get('idempotency')) is str and q['idempotency'] not in self._reserved, 'reserved-bootstrap-application')
        if event.get('entry') == 'execution':
            need(q.get('operation') in ('run.request-stop', 'run.record-drain', 'run.close'), 'child-execution-profile')
        self._preserved()
        result = super()._execute(event)
        self._preserved()
        return result


def check_source():
    launcher.verify_sources(); p.launcher.verify_sources(); e.check_source(); s.check_source()
    return dict(required_direct_child=True, parent_wait_preserved=True, contract_issued=False, platform_gate=False)
