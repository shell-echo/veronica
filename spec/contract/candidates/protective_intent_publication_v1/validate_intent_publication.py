#!/usr/bin/env python3
"""Governed CT30 publication mapping of one actually committed CT98 intent."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT99 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

v = launcher.native('parent_revocation_suspension_v1', 'validate_suspension.py')
p = launcher.publication()
b, c, need, same = v.p, v.c, v.need, v.same
ERRORS = tuple(dict.fromkeys((*v.ERRORS, p.Rejection)))
SimulatedCrash = v.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct99.protective-intent-publication.v1'
SOURCE, DESTINATION = 'BP01-Execution', 'BP01-ClientProjection'
MAX_STATE = 16 * 1024 * 1024
NO_GRANTS = dict(v.NO_GRANTS, **{k: val for k, val in p.NO_GRANTS.items() if k not in v.NO_GRANTS})
FIELDS = {'_source', '_material', '_publication', '_inputs', '_history', '_claims', '_mapping', '_bytes', '_sealed'}


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_intent_publication.py')}
    return dict(revision='ct99-unissued-protective-intent-publication-v1', digest=c.digest(files),
                source=v.contract_inputs(), native_inputs=c.digest(launcher.pins.FILES))


def source_parts(source):
    need(type(source) is dict and set(source) == {'source', 'inputs', 'history'}, 'intent-source-bootstrap')
    return v.source_parts(source['source']) + [source['inputs'], source['history']]


def bound(parts):
    need(type(parts) is list and len(parts) == 16, 'intent-state-segments')
    need(sum(b.bounded(part, MAX_STATE, owned=True) for part in parts) <= MAX_STATE, 'intent-state-limit')


def route(reference):
    return 'ct99.route:' + c.digest([reference['kind'], reference['id']])


def material(source):
    parts = source_parts(source)
    need(sum(b.bounded(x, MAX_STATE) for x in parts) <= MAX_STATE, 'intent-source-limit')
    need(type(source['history']) is list and len(source['history']) == 1, 'intent-single-protection-event')
    owner = v.Model(**copy.deepcopy(source))  # Transient full source replay, never an input state/cache.
    state = owner.execution()
    need(len(owner._mappings) == 1, 'protection-source-A-required')
    mapping = next(iter(owner._mappings.values()))
    cfg = owner._source._bootstrap['parent']['source']['config']
    ref = mapping['successor']
    need(ref == state['current']['run:' + cfg['parent']] and state['runs'][cfg['parent']]['phase'] == 'suspending',
         'intent-current-parent')
    rows = [row for row in state['history'] if row['ref'] == ref]
    intents = [row for row in state['publications'] if row['source'] == ref]
    need(len(rows) == len(intents) == 1, 'intent-native-source')
    row, intent = rows[0], intents[0]
    need(row['payload']['publication'] == intent['intent'] and
         row['payload']['idempotency'] == intent['transaction'] == source['history'][0]['transition']['execution']['request']['idempotency'] and
         row['payload']['decision'] == mapping['decision'] and row['payload']['inputs'].count(mapping['proof']) == 1,
         'intent-source-commit')
    result = dict(profile=VERSION, inputs=contract_inputs(), native=row, intent=intent,
                  protection=mapping, source_basis=[b.journal_digest(x) for x in parts])
    b.bounded(result)
    return copy.deepcopy(result)


def payload(materialization):
    b.bounded(materialization)
    row = materialization['native']; raw = c.common.rfc8785.dumps(row)
    body = dict(profile=VERSION, source=dict(ref=row['ref'], canonical_digest=b.journal_digest(row), byte_length=len(raw)),
                intent=materialization['intent'], protection=materialization['protection']['proof'],
                mapping_digest=b.journal_digest(materialization['protection']),
                source_basis_digest=b.journal_digest(materialization['source_basis']),
                inputs_digest=b.journal_digest(materialization['inputs']))
    encoded = p.common.canonical_json(body)
    need(len(encoded) <= 4096, 'intent-publication-payload-limit')
    return body


def clone(model):
    staged = object.__new__(Model)
    staged.__dict__ = copy.deepcopy(model.__dict__, {id(model._publication.schemas): model._publication.schemas})
    return staged


class Model:
    def __init__(self, source, config, inputs, history=()):
        b.bounded(inputs); b.bounded(config)
        need(same(inputs, contract_inputs()), 'intent-contract-inputs')
        self._material = material(source)
        self._source = copy.deepcopy(source)
        self._inputs = copy.deepcopy(inputs)
        self._publication = p.Model(copy.deepcopy(config))
        cfg = source['source']['parent']['source']['config']
        need((config['scope'], config['actor']) == (cfg['scope'], cfg['actor']), 'intent-publication-scope-actor')
        need(config['streams'] == p.ordered([dict(id='execution', owner=SOURCE), dict(id='projection', owner=DESTINATION)]),
             'intent-publication-streams')
        need(config['routes'] == [dict(id=route(self._material['native']['ref']), source='execution', destination='projection',
             purpose='publish protective suspension', external_idempotency=None)], 'intent-publication-route')
        self._history, self._claims, self._mapping = [], {}, None
        self._bytes = sum(b.bounded(x, MAX_STATE) for x in source_parts(source)) + b.bounded(config) + b.bounded(inputs)
        need(self._bytes <= MAX_STATE, 'intent-bootstrap-limit')
        self._seal()
        need(type(history) in (list, tuple) and len(history) <= 1, 'intent-history-limit')
        for event in history:
            before = len(self._history); self.apply(event)
            need(len(self._history) == before + 1, 'duplicate-intent-history')

    def _control(self):
        return dict(inputs=self._inputs, history=self._history, claims=self._claims, mapping=self._mapping, bytes=self._bytes)

    def _parts(self):
        native = {k: val for k, val in self._publication.__dict__.items() if k != 'schemas'}
        return source_parts(self._source) + [self._material, native, self._control()]

    def _seal(self):
        self._publication._integrity(); parts = self._parts(); bound(parts)
        self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == FIELDS and type(self._publication) is p.Model, 'intent-state-shape')
        parts = self._parts(); bound(parts); bound(self._sealed)
        need(same(parts, self._sealed), 'intent-state-integrity')
        need(same(self._inputs, contract_inputs()) and same(self._source['inputs'], v.contract_inputs()), 'intent-input-drift')
        self._publication._integrity()

    def snapshot(self):
        self._integrity(); return copy.deepcopy(self._parts())

    def history(self):
        self._integrity(); return copy.deepcopy(self._history)

    def bootstrap(self):
        self._integrity()
        return copy.deepcopy(dict(source=self._source, config=self._publication.config, inputs=self._inputs, history=self._history))

    def _request(self):
        materialization = self._material
        return dict(operation='commit', issuer=SOURCE, stream='execution', route=route(materialization['native']['ref']),
                    expected=self._publication.head('execution'), value=b.journal_digest(materialization),
                    content_hex=p.common.canonical_json(payload(materialization)).hex(),
                    idempotency='ct99.intent:' + b.journal_digest([VERSION, materialization]))

    def prepare(self):
        self._integrity(); return copy.deepcopy(self._request())

    def _accept(self, event):
        size = b.bounded(event)
        need(type(event) is dict and set(event) == {'kind', 'envelope'} and event['kind'] == 'commit', 'intent-event')
        envelope = event['envelope']; self._publication.schemas.check(envelope)
        need(envelope['request']['operation'] == 'commit', 'intent-commit-only')
        identity = envelope['request']['idempotency']
        if identity in self._claims:
            need(same(event, self._history[self._claims[identity]]), 'intent-idempotency-conflict')
            return dict(historical_replay=True, native=None, mapping=None, grants=copy.deepcopy(NO_GRANTS))
        need(not self._history and self._bytes + size <= MAX_STATE, 'intent-journal-limit')
        expected = self._request(); q = envelope['request']
        need(all(q[k] == val for k, val in expected.items()), 'intent-source-binding')
        before = len(self._publication.history())
        native = self._publication.apply(copy.deepcopy(envelope))
        need(len(self._publication.history()) == before + 1, 'intent-fresh-native-commit')
        state, entry = native['state'], native['outbox']
        state_body = self._publication.resolve(state, 'owner-state')
        out = self._publication.resolve(entry, 'outbox')
        need(self._publication.head('execution') == state and state_body['value'] == expected['value'] and
             state_body['previous'] is None and out['source_fact'] == state and
             out['source_transaction'] == state_body['transaction'] and out['sequence'] == 1 and
             out['content_hex'] == expected['content_hex'] and out['idempotency'] == expected['idempotency'] and
             (out['source'], out['destination'], out['route'], out['purpose']) ==
             ('execution', 'projection', expected['route'], 'publish protective suspension'), 'intent-atomic-outbox')
        self._mapping = copy.deepcopy(dict(profile=VERSION, source=self._material['native']['ref'], intent=self._material['intent'],
            protection=self._material['protection']['proof'], state=state, outbox=entry, transaction=state_body['transaction'],
            value=expected['value'], payload_digest=out['payload_digest'], byte_length=out['byte_length']))
        self._claims[identity] = len(self._history)
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._seal()
        return copy.deepcopy(dict(historical_replay=False, native=native, mapping=self._mapping, grants=NO_GRANTS))

    def apply(self, event, fail_at=None):
        self._integrity(); b.bounded(event)
        need(fail_at in (None, 'before_commit', 'after_commit'), 'intent-fault-point')
        staged = clone(self); result = staged._accept(copy.deepcopy(event))
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result


def resolve(bootstrap, inputs):
    need(type(bootstrap) is dict and set(bootstrap) == {'source', 'config', 'inputs', 'history'}, 'intent-resolve-bootstrap')
    b.bounded(inputs); need(same(inputs, contract_inputs()) and same(inputs, bootstrap['inputs']), 'intent-resolve-inputs')
    model = Model(**bootstrap)
    need(model._mapping is not None, 'unresolved-intent-publication')
    return copy.deepcopy(dict(profile=VERSION, historical_provenance=True, mapping=model._mapping,
        original_run_outbox_atomicity=False, source_bundle=None, projection=None,
        unknown_execution_attempt_assignment=True, unknown_lease_collection=True, grants=NO_GRANTS))


def check_source():
    launcher.verify_sources(); v.check_source(); p.check_source()
    return dict(protected_intent_publication_mapping_only=True, original_run_outbox_atomicity=False,
                physical_owner_fenced=False, suspension_complete=False, contract_issued=False, platform_gate=False)
