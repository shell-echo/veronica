#!/usr/bin/env python3
"""Actual anchored Resource revocation -> original parent protective suspension."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT98 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

g = launcher.native('parent_resource_fencing_v1', 'validate_resource_fencing.py')
j, p, c, e, need = g.j, g.p, g.c, g.e, g.need
n, same = j.a.n, j.a.s.same
ERRORS, SimulatedCrash = g.ERRORS, g.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct98.parent-revocation-suspension.v1'
MAX_STATE, MAX_EVENTS = 32 * 1024 * 1024, 8
NO_GRANTS = dict(g.NO_GRANTS, physical_owner_fenced=False, suspension_complete=False)
FIELDS = {'_source', '_execution', '_inputs', '_history', '_claims', '_mappings', '_bytes', '_sealed'}


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_suspension.py')}
    return dict(revision='ct98-unissued-parent-revocation-suspension-v1', digest=c.digest(files),
                source=g.contract_inputs(), native_inputs=c.digest(launcher.pins.FILES))


def bound(parts):
    need(len(parts) == 78, 'protection-state-segments')
    need(sum(p.bounded(part, MAX_STATE, owned=True) for part in parts) <= MAX_STATE,
         'protection-state-limit')


def source_parts(source):
    need(type(source) is dict and set(source) == {'context', 'parent', 'workspace', 'resource', 'inputs', 'history'},
         'protection-source-bootstrap')
    return (j.bootstrap_parts(source['context'], source['parent']) +
            [source[k] for k in ('workspace', 'resource', 'inputs', 'history')])


def protection_proof(request, witness):
    p.bounded(witness)
    body = dict(role='protection', issuer='BP01', request_digest=e.digest(request), current=True, status='satisfied')
    return dict(ref=e.ref('predicate', 'ct98:' + p.journal_digest([VERSION, witness, body]), '1', body), **body)


def clone(model):
    staged = object.__new__(Model)
    staged.__dict__ = copy.deepcopy({k: v for k, v in model.__dict__.items() if k not in ('_source', '_execution')})
    staged._source = g.clone(model._source)
    staged._execution = n.clone(model._execution)
    return staged


class Model:
    def __init__(self, source, inputs, history=()):
        parts = source_parts(source)
        self._bytes = sum(p.bounded(x, j.MAX_TOTAL) for x in parts) + p.bounded(inputs)
        need(self._bytes <= j.MAX_TOTAL, 'protection-bootstrap-limit')
        need(same(inputs, contract_inputs()), 'protection-contract-inputs')
        self._source = g.Model(**copy.deepcopy(source))
        self._inputs = copy.deepcopy(inputs)
        self._history, self._claims, self._mappings = [], {}, {}
        self._source_profile()
        self._execution = n.clone(self._source._parent._authority)
        need(same(j.a.authority_state(self._execution), j.a.authority_state(self._source._parent._authority)),
             'protection-owner-handoff')
        self._seal()
        need(type(history) in (list, tuple) and len(history) <= MAX_EVENTS, 'protection-history-limit')
        for event in history:
            before = len(self._history); self.apply(event)
            need(len(self._history) == before + 1, 'duplicate-protection-history')

    def _source_profile(self):
        src = self._source
        src._integrity()
        outer = src.history()
        need(len(outer) == 2 and outer[0]['kind'] == 'source' and outer[0]['event']['kind'] == 'workspace' and
             outer[0]['event']['envelope']['request']['operation'] == 'fork' and outer[1]['kind'] == 'resource',
             'protection-source-prefix')
        need(not src._fence_mappings and not src._mappings, 'protection-no-continuation')
        cfg, state, parent = src._parent_fence()
        child = state['runs'][cfg['run']]
        need(parent['phase'] == 'waiting' and parent['wait'] is not None and
             parent['wait']['kind'] == 'handoff' and parent['wait']['child'] == cfg['run'] and
             parent['wait']['responsibility'] == 'required' and
             child['phase'] == 'closed' and child['outcome'] == 'succeeded', 'protection-parent-profile')
        owner = src._resource
        history = owner.history()
        need(len(history) == 3 and history[:2] == src._resource_bootstrap['history'] and
             history[-1] == outer[1]['envelope'] and history[-1]['request']['operation'] == 'revoke',
             'protection-revoke-prefix')
        knowledge, proof = owner.knowledge(), owner.proof()
        row = dict(ref=knowledge['current'], payload=knowledge['decision'])
        old = src._anchor['payload']['proof']; body = row['payload']
        # Native CT33 has already checked command authorization, CAS, scope and fence.
        owner._proof(proof)
        need(body['operation'] == 'revoke' and body['state'] == 'revoked' and
             body['previous'] == old['decision'] and body['generation'] == old['generation'] + 1 and
             body['holder'] == old['holder'] and proof['lease'] is None and knowledge['lease'] is None and
             body['effect_attempt'] is None and body['outcome'] is None, 'protection-revoked-lease')
        return cfg, state, parent, row, proof

    def _control(self):
        return dict(inputs=self._inputs, history=self._history, claims=self._claims,
                    mappings=self._mappings, bytes=self._bytes)

    def _parts(self):
        return self._source._parts() + self._source._sealed + [j.a.authority_state(self._execution), self._control()]

    def _seal(self):
        self._source._integrity(); parts = self._parts(); bound(parts)
        self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == FIELDS and type(self._source) is g.Model and
             type(self._execution) is n.Model, 'protection-state-shape')
        self._source._integrity(); parts = self._parts(); bound(parts); bound(self._sealed)
        need(same(parts, self._sealed), 'protection-state-integrity')
        need(same(self._inputs, contract_inputs()), 'protection-input-drift')

    def execution(self):
        self._integrity(); return self._execution.snapshot()['execution']

    def history(self):
        self._integrity(); return copy.deepcopy(self._history)

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(dict(source_parts=self._source._parts(), source_seal=self._source._sealed,
                                  execution=j.a.authority_state(self._execution), control=self._control()))

    def source_bootstrap(self):
        self._integrity(); src = self._source
        return copy.deepcopy(dict(src._bootstrap, resource=src._resource_bootstrap,
                                  inputs=src._lease_inputs, history=src.history()))

    def fencing_provenance(self, identity):
        """Protected source attribution; native Lease denial is not physical fencing."""
        self._integrity()
        need(type(identity) is str and identity in self._mappings, 'unresolved-protection')
        mapping = self._mappings[identity]
        cfg, original, old_parent, revocation, proof = self._source_profile()
        state = self._execution.snapshot()['execution']; parent = state['runs'][cfg['parent']]
        current = state['current']['run:' + cfg['parent']]
        need(current == mapping['successor'] and parent['phase'] == 'suspending' and
             mapping['witness']['parent'] == original['current']['run:' + cfg['parent']] and
             parent['ownership'] == old_parent['ownership'] == mapping['witness']['ownership'] and
             parent['fencing'] == old_parent['fencing'] == self._source._anchor['ref'],
             'protection-fencing-parent')
        resource = self._source._resource; anchored = self._source._anchor['payload']['proof']
        checks = {}
        for name, candidate, code in (('anchored', anchored, 'stale-lease-proof'),
                                      ('current', proof, 'lease-not-positive')):
            try:
                resource.check_use(candidate)
            except g.r.Rejection as error:
                need(error.code == code, 'protection-lease-denial-mismatch')
                checks[name] = dict(accepted=False, reason=error.code)
            else:
                need(False, 'protection-lease-denial-missing')
        descendants = [dict(ref=state['current']['run:' + run['id']], phase=run['phase'])
                       for run in sorted(e.Machine._descendants(state, cfg['parent']), key=lambda run: run['id'])]
        result = dict(version='ct106.old-owner-fencing-provenance.v1', inputs=self._inputs,
                      historical_provenance=True, protection_identity=identity,
                      protection_predecessor=mapping['witness']['parent'],
                      parent=dict(ref=current, phase=parent['phase'], ownership=parent['ownership'],
                                  fencing=parent['fencing']), activation=self._source._activation['ref'],
                      resource=dict(binding=resource._binding(), intent=self._source._resource_bootstrap['intent'],
                                    activation_proof=anchored, revocation=revocation, current_proof=proof,
                                    source_basis=g.source_basis(resource)),
                      lease_checks=checks, descendants=descendants,
                      descendants_quiescent=all(run['phase'] in ('suspended', 'closed') for run in descendants),
                      status='unresolved', old_owner_fenced_proof=None,
                      unresolved=['physical_execution_owner_fencing', 'protected_write_boundary_coverage',
                                  'complete_lease_collection', 'checkpoint_source_cut'], grants=NO_GRANTS)
        p.bounded(result)
        return copy.deepcopy(result)

    def _workspace_lease(self, raw, provenance, ownership, envelope):
        """Check one supplied bounded-use cut, never a physical writer assignment."""
        p.bounded(raw, MAX_STATE, owned=True)
        need(type(raw) is dict and set(raw) == {'config', 'history', 'proof'}, 'protection-workspace-lease-input')
        history = raw['history']
        need(type(history) in (list, tuple) and 2 <= len(history) <= 32 and
             all(type(row) is dict and type(row.get('request')) is dict for row in history) and
             [row['request'].get('operation') for row in history[:2]] == ['plan', 'activate'],
             'protection-workspace-lease-prefix')
        source = self._source
        use = dict(version='ct113.workspace-merge-use.v1', operation='workspace.merge',
                   owner=ownership, activation=provenance['activation'],
                   workspace=dict(head=source._fork['result']['head'],
                       seed=p.journal_digest(source._bootstrap['workspace']),
                       fork=p.journal_digest(source._fork['envelope'])),
                   command_digest=p.journal_digest(envelope['request']),
                   envelope_digest=p.journal_digest(envelope))
        expected = copy.deepcopy(source._resource_bootstrap['config'])
        expected['subject'] = e.ref('platform-technical-operation',
                                   'ct113:workspace-merge:' + p.journal_digest(use), '1', use)
        expected['payload_digest'] = e.digest(use)
        need(same(raw['config'], expected), 'protection-workspace-lease-binding')
        owner = g.r.Model(copy.deepcopy(raw['config']), copy.deepcopy(history))
        try:
            checked = owner.check_use(raw['proof'])
        except g.r.Rejection as error:
            if error.layer != 'semantic' or error.code != 'lease-not-positive':
                raise
            need(owner.proof()['lease'] is None, 'protection-workspace-lease-result')
            checked = dict(accepted=False, reason=error.code, result=None)
        else:
            need(raw['proof']['lease'] is not None and same(checked, dict(lease_use_conformant=True,
                 decision=raw['proof']['decision'], lease=raw['proof']['lease'], **g.r.NO_GRANTS)),
                 'protection-workspace-lease-result')
            checked = dict(accepted=True, reason=None, result=checked)
        proof = owner.proof()
        need(same(raw['proof'], proof), 'protection-workspace-lease-current-proof')
        need(proof['holder'] == provenance['resource']['activation_proof']['holder'],
             'protection-workspace-lease-holder')
        return dict(version='ct113.supplied-workspace-lease-cut.v1', status='scope-compatible',
                    currentness='supplied-journal-only', authoritative_workspace_assignment=False,
                    physical_writer_assignment=None, intent=use, binding=owner._binding(),
                    proof=proof, source_basis=g.source_basis(owner), native_check=checked)

    def fenced_workspace_merge(self, identity, ownership, consumer, envelope, *, workspace_lease=None):
        """Deny one protected merge while suspending; never issue Workspace permission."""
        p.bounded(ownership); p.bounded(envelope)
        workspace = g.j.w
        need(type(consumer) is g.j.z.WorkspaceModel and type(getattr(consumer, 'schemas', None)) is g.j.z.Schemas,
             'protection-workspace-owner-type')
        state = workspace.workspace_state(consumer)
        p.bounded(state, MAX_STATE, owned=True)
        provenance = self.fencing_provenance(identity)
        parent = provenance['parent']
        expected = dict(parent=parent['ref'], ownership=parent['ownership'], fencing=parent['fencing'])
        need(same(ownership, expected), 'protection-workspace-owner')
        source = self._source
        need(same(state, workspace.workspace_state(source._workspace)), 'protection-workspace-source')
        q = source._workspace_request(envelope, 'merge')
        head = source._fork['result']['head']
        need(q['target_id'] == head['id'] and source._workspace._heads.get(head['id']) == head,
             'protection-workspace-target')
        lease = (self._workspace_lease(workspace_lease, provenance, expected, envelope)
                 if workspace_lease is not None else None)
        before = copy.deepcopy(state)
        trial = copy.deepcopy(source._workspace, {id(source._workspace.schemas): source._workspace.schemas})
        native = trial.apply(copy.deepcopy(envelope))
        need(type(native) is dict and native.get('applied') is True and native.get('disposition') == 'merged' and
             native.get('head') == trial._heads[q['target_id']] and native['head'] != head and
             len(trial._records) == len(before['_records']) + 1 and
             trial._records[-1]['ref'] == native['head'] and
             trial._replays.get(q['idempotency']) == (g.j.z.digest(q), native),
             'protection-workspace-not-merged')
        need(same(workspace.workspace_state(consumer), before), 'protection-workspace-mutated')
        self._integrity()
        result = dict(version='ct112.owner-bound-workspace-denial.v1', inputs=self._inputs,
                      historical_provenance=True, protection_identity=identity, owner=expected,
                      activation=provenance['activation'], resource=provenance['resource'],
                      workspace=dict(protected_construction_only=True, head=head,
                          **{key: q[key] for key in ('source', 'contribution', 'result_cut', 'policy',
                                                    'target_lineage', 'actor', 'purpose')},
                          source_basis=dict(seed=p.journal_digest(source._bootstrap['workspace']),
                                            fork=p.journal_digest(source._fork['envelope']))),
                      command_digest=p.journal_digest(q), envelope_digest=p.journal_digest(envelope),
                      native_validation=dict(counterfactual=True, disposition='merged',
                                             result_digest=p.journal_digest(native)),
                      status='write-denied', reason='parent-suspending', workspace_applied=False,
                      old_owner_fenced_proof=None,
                      unresolved=provenance['unresolved'] + ['workspace_write_lease_binding'], grants=NO_GRANTS)
        if lease is not None:
            result['version'] = 'ct113.workspace-lease-cut-denial.v1'
            result['workspace_lease'] = lease
        result['evidence_digest'] = p.journal_digest(result)
        p.bounded(result)
        return copy.deepcopy(result)

    def _dispatch_history(self, consumer, history, resource, *, last_current=False):
        raw = self._source._resource_bootstrap
        anchored = g.r.Model(raw['config'], raw['history'])
        for index, row in enumerate(history):
            guard = row['guards'][-1]
            old = ((not last_current or index < len(history) - 1) and
                   guard['payload']['generation'] == resource['activation_proof']['generation'])
            owner = anchored if old else self._source._resource
            proof = resource['activation_proof'] if old else resource['current_proof']
            expected = owner.dispatch_guard(consumer, row['request'], guard['ref']['revision'], proof)
            need(g.r.d.same(guard, expected), 'protection-resolve-dispatch-lease')

    def fenced_dispatch(self, identity, ownership, consumer, envelope):
        """Keep scoped denial and late native knowledge separate from physical fencing."""
        p.bounded(ownership); p.bounded(envelope)
        dispatch = g.r.d
        need(type(consumer) is dispatch.Model, 'protection-dispatch-owner-type')
        consumer._integrity(); consumer.schemas.check(envelope, 'envelope')
        q = envelope['request']; history = consumer.history()
        need(q['operation'] in ('begin', 'observe', 'reconcile'), 'protection-dispatch-operation')
        knowledge = q['operation'] != 'begin'
        need(not knowledge or (q['attempt'] is not None and q['evidence'] is not None),
             'protection-dispatch-operation')
        replayed = q['idempotency'] in {row['request']['idempotency'] for row in history}
        if not knowledge:
            need(not replayed, 'protection-dispatch-fresh-request')
            need(all(row['payload']['allowed'] is True for row in envelope['guards']
                     if row['payload']['role'] != 'lease'), 'protection-dispatch-other-guards')
        provenance = self.fencing_provenance(identity)
        parent = provenance['parent']
        expected = dict(parent=parent['ref'], ownership=parent['ownership'], fencing=parent['fencing'])
        need(same(ownership, expected), 'protection-dispatch-owner')
        if knowledge:
            self._dispatch_history(consumer, history, provenance['resource'])
        before = consumer.snapshot()
        try:
            native = self._source._resource.dispatch(consumer, envelope, provenance['resource']['current_proof'])
        except g.r.Rejection as error:
            if knowledge:
                raise
            need(error.layer == 'semantic' and error.code == 'predicate-denied',
                 'protection-dispatch-denial-mismatch')
            rejection = dict(owner=dispatch.OWNER, layer=error.layer, code=error.code)
        else:
            need(knowledge, 'protection-dispatch-denial-missing')
        if knowledge:
            after = consumer.snapshot()
            need(same(after['config'], before['config']), 'protection-dispatch-binding')
            need(same(after['_attempts'], before['_attempts']), 'protection-dispatch-new-attempt')
            need(same(after['_history'], history if replayed else history + [envelope]),
                 'protection-dispatch-history')
            committed = after['_replays'].get(q['idempotency'])
            need(committed is not None and same(native, dict(consumer_result=committed['result'],
                 lease_source=provenance['resource']['current_proof'], **g.r.NO_GRANTS)),
                 'protection-dispatch-result')
            observed = dict(native_result=committed['result'], knowledge=consumer.knowledge(),
                            consumer_successor=dict(config=consumer.config_digest,
                                                    history=p.journal_digest(after['_history'])),
                            replayed=replayed, status='knowledge-replayed' if replayed else 'knowledge-recorded')
        else:
            need(same(consumer.snapshot(), before), 'protection-dispatch-mutated')
            observed = dict(native_rejection=rejection, status='scope-denied')
        self._integrity()
        result = dict(version='ct108.owner-bound-dispatch-knowledge.v1' if knowledge else
                              'ct107.owner-bound-dispatch-denial.v1', inputs=self._inputs,
                      historical_provenance=True, protection_identity=identity, owner=expected,
                      activation=provenance['activation'], resource=provenance['resource'],
                      write_scope=consumer._binding(),
                      consumer_basis=dict(config=consumer.config_digest, history=p.journal_digest(history)),
                      command_digest=dispatch.command_digest(consumer.config_digest, q),
                      envelope_digest=p.journal_digest(envelope), lease_guard=envelope['guards'][-1],
                      no_new_attempt=True, old_owner_fenced_proof=None,
                      unresolved=provenance['unresolved'], grants=NO_GRANTS, **observed)
        result['evidence_digest'] = p.journal_digest(result)
        p.bounded(result)
        return copy.deepcopy(result)

    def _witness(self, transition):
        need(type(transition) is dict and set(transition) == {'kind', 'execution', 'database', 'decision', 'command', 'now'} and
             transition['kind'] == 'transition', 'protection-transition')
        envelope = transition['execution']; self._execution._machine.schemas.check(envelope)
        q = envelope['request']
        cfg, original, parent, revocation, proof = self._source_profile()
        state = self._execution.snapshot()['execution']
        need(q['operation'] == 'run.request-suspend' and q['workorder'] == cfg['workorder'] and
             q['run'] == cfg['parent'] and q['peer'] is None and q['data'] == {'mode': 'protective'} and
             q['control'] is None, 'protection-operation-profile')
        need(q['actor'] == e.digest(cfg['actor']) and q['lineage'] == parent['lineage'], 'protection-actor-lineage')
        need(all(transition[k] is None for k in ('database', 'decision', 'command')), 'protection-no-new-authority')
        need(same(state, original), 'protection-current-waiting-parent')
        need(q['expected'] == [state['current'][k] for k in sorted(state['current'])], 'protection-expected-current')
        return dict(version=VERSION, inputs=self._inputs, request=e.digest(q),
                    source=[p.journal_digest(part) for part in source_parts(dict(self._source._bootstrap,
                        resource=self._source._resource_bootstrap, inputs=self._source._lease_inputs,
                        history=self._source._outer_history))],
                    parent=state['current']['run:' + cfg['parent']], ownership=parent['ownership'],
                    activation=self._source._activation['ref'], anchor=self._source._anchor['ref'],
                    revocation=revocation, resource_proof=proof)

    def prepare(self, transition):
        self._integrity(); p.bounded(transition)
        return copy.deepcopy(self._witness(transition))

    def _accept(self, event):
        size = p.bounded(event)
        need(type(event) is dict and set(event) == {'kind', 'transition', 'witness'} and
             event['kind'] == 'suspend', 'protection-event')
        transition = event['transition']
        need(type(transition) is dict and type(transition.get('execution')) is dict, 'protection-transition')
        envelope = transition['execution']; self._execution._machine.schemas.check(envelope)
        identity = envelope['request']['idempotency']
        if identity in self._claims:
            need(same(event, self._history[self._claims[identity]]), 'protection-idempotency-conflict')
            return dict(historical_replay=True, native=None, mapping=None, grants=copy.deepcopy(NO_GRANTS))
        need(len(self._history) < MAX_EVENTS and self._bytes + size <= j.MAX_TOTAL, 'protection-journal-limit')
        witness = self._witness(transition)
        need(same(witness, event['witness']), 'protection-current-witness')
        q = envelope['request']; proof = protection_proof(q, witness)
        need([x for x in envelope['proofs'] if x['role'] == 'protection'] == [proof], 'protection-proof-binding')
        before = self._execution.snapshot()['execution']
        native = self._execution.apply(transition)
        need(not native.get('historical_replay', False), 'protection-fresh-native-transition')
        after = self._execution.snapshot()['execution']; mapping = None
        if native['path'] == 'A':
            root = q['run']; expected = copy.deepcopy(before['runs'][root]); expected['phase'] = 'suspending'
            expected['generation'] = str(int(before['current']['run:' + root]['revision']) + 1)
            need(after['runs'][root] == expected and after['workorder'] == before['workorder'] and
                 {k: v for k, v in after['runs'].items() if k != root} ==
                 {k: v for k, v in before['runs'].items() if k != root}, 'protection-fact-preservation')
            successor = after['current']['run:' + root]
            rows = [x for x in after['history'] if x['ref'] == successor]
            need(native['successors'] == [successor] and len(after['history']) == len(before['history']) + 1 and
                 len(rows) == 1, 'protection-single-successor')
            row = rows[0]['payload']
            need(row['predecessor'] == witness['parent'] and row['decision'] == envelope['decision']['ref'] and
                 proof['ref'] in row['inputs'] and row['inputs'] == envelope['decision']['inputs'], 'protection-commit-binding')
            mapping = dict(witness=witness, proof=proof['ref'], decision=row['decision'], successor=successor)
            self._mappings[identity] = copy.deepcopy(mapping)
        else:
            need(native['path'] == 'B' and same(before, after), 'protection-native-negative')
        self._claims[identity] = len(self._history)
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._seal()
        return copy.deepcopy(dict(historical_replay=False, native=native, mapping=mapping, grants=NO_GRANTS))

    def apply(self, event, fail_at=None):
        self._integrity(); p.bounded(event)
        need(fail_at in (None, 'before_commit', 'after_commit'), 'protection-fault-point')
        staged = clone(self); result = staged._accept(copy.deepcopy(event))
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result


def resolve(bootstrap, identity, inputs, *, dispatch=None):
    need(type(bootstrap) is dict and set(bootstrap) == {'source', 'inputs', 'history'}, 'protection-resolve-bootstrap')
    need(same(inputs, contract_inputs()) and same(inputs, bootstrap['inputs']), 'protection-resolve-inputs')
    consumer = None
    if dispatch is not None:
        need(type(dispatch) is dict and set(dispatch) == {'config', 'history'},
             'protection-resolve-dispatch-source')
        consumer = g.r.d.Model(dispatch['config'], dispatch['history'])
        history = consumer.history()
        need(history and history[-1]['request']['operation'] in ('observe', 'reconcile'),
             'protection-resolve-dispatch-cut')
    model = Model(**bootstrap)
    need(type(identity) is str and identity in model._mappings, 'unresolved-protection')
    result = dict(version=VERSION, historical_provenance=True, mapping=model._mappings[identity],
        old_owner_fencing=model.fencing_provenance(identity),
        unknown_execution_attempt_assignment=True, unknown_lease_collection=True,
        source_bundle=None, projection=None, grants=NO_GRANTS)
    if consumer is not None:
        last = history[-1]; q = last['request']; supplied = last['guards'][-1]
        model._dispatch_history(consumer, history, result['old_owner_fencing']['resource'], last_current=True)
        result['dispatch_knowledge'] = dict(version='ct109.revoked-dispatch-knowledge-cut.v1',
            status='knowledge-observed', no_dispatch_command=True,
            consumer_basis=dict(config=consumer.config_digest, history=p.journal_digest(history)),
            write_scope=consumer._binding(), knowledge=consumer.knowledge(), lease_guard=supplied,
            last_command=dict(operation=q['operation'], identity=q['idempotency'],
                command_digest=g.r.d.command_digest(consumer.config_digest, q),
                envelope_digest=p.journal_digest(last)))
        result['evidence_digest'] = p.journal_digest(result)
        p.bounded(result)
    return copy.deepcopy(result)


def check_source():
    launcher.verify_sources(); g.check_source()
    return dict(protected_resource_revocation_only=True, physical_owner_fenced=False,
                suspension_complete=False, contract_issued=False, platform_gate=False)
