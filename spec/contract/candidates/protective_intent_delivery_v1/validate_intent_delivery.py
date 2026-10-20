#!/usr/bin/env python3
"""Finite native publication attempts/receipts for a complete CT99 intent mapping."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT100 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

v = launcher.native('protective_intent_publication_v1', 'validate_intent_publication.py')
p, b, c, need, same = v.p, v.b, v.c, v.need, v.same
ERRORS, SimulatedCrash, NO_GRANTS = v.ERRORS, v.SimulatedCrash, v.NO_GRANTS
ROOT = Path(__file__).resolve().parent
VERSION = 'ct100.protective-intent-publication-knowledge.v1'
MAX_STATE = 16 * 1024 * 1024
FIELDS = {'_source', '_material', '_mapping', '_publication', '_inputs', '_history', '_claims', '_bytes', '_sealed'}


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_intent_delivery.py')}
    return dict(revision='ct100-unissued-protective-intent-publication-knowledge-v1',
                digest=c.digest(files), source=v.contract_inputs(), native_inputs=c.digest(launcher.pins.FILES))


def source_parts(source):
    need(type(source) is dict and set(source) == {'source', 'config', 'inputs', 'history'}, 'delivery-source-bootstrap')
    return v.source_parts(source['source']) + [source['config'], source['inputs'], source['history']]


def bound(parts):
    need(type(parts) is list and len(parts) == 20, 'delivery-state-segments')
    need(sum(b.bounded(part, MAX_STATE, owned=True) for part in parts) <= MAX_STATE, 'delivery-state-limit')


def clone(model):
    staged = object.__new__(Model)
    staged.__dict__ = copy.deepcopy(model.__dict__, {id(model._publication.schemas): model._publication.schemas})
    return staged


class Model:
    def __init__(self, source, inputs, history=()):
        b.bounded(inputs); need(same(inputs, contract_inputs()), 'delivery-contract-inputs')
        parts = source_parts(source)
        charge = sum(b.bounded(part, MAX_STATE) for part in parts)
        need(charge <= MAX_STATE, 'delivery-source-limit')
        need(type(source['history']) is list and len(source['history']) == 1, 'delivery-committed-source')
        owner = v.Model(**copy.deepcopy(source))  # Full transient producer; never a selective cache input.
        need(owner._mapping is not None, 'delivery-source-mapping')
        self._source = copy.deepcopy(source)
        self._material, self._mapping = copy.deepcopy((owner._material, owner._mapping))
        self._publication = copy.deepcopy(owner._publication, {id(owner._publication.schemas): owner._publication.schemas})
        self._inputs, self._history, self._claims = copy.deepcopy(inputs), [], {}
        self._bytes = charge + b.bounded(inputs)
        need(self._bytes <= MAX_STATE, 'delivery-bootstrap-limit')
        self._seal()
        need(type(history) in (list, tuple) and len(history) <= 8, 'delivery-history-limit')
        for event in history:
            before = len(self._history); self.apply(event)
            need(len(self._history) == before + 1, 'duplicate-delivery-history')

    def _parts(self):
        native = {k: val for k, val in self._publication.__dict__.items() if k != 'schemas'}
        control = dict(inputs=self._inputs, history=self._history, claims=self._claims, bytes=self._bytes)
        return source_parts(self._source) + [self._material, self._mapping, native, control]

    def _seal(self):
        self._publication._integrity(); parts = self._parts(); bound(parts)
        self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == FIELDS and type(self._publication) is p.Model, 'delivery-state-shape')
        parts = self._parts(); bound(parts); bound(self._sealed)
        need(same(parts, self._sealed), 'delivery-state-integrity')
        need(same(self._inputs, contract_inputs()) and same(self._source['inputs'], v.contract_inputs()),
             'delivery-input-drift')
        self._publication._integrity()

    def snapshot(self):
        self._integrity(); return copy.deepcopy(self._parts())

    def bootstrap(self):
        self._integrity()
        return copy.deepcopy(dict(source=self._source, inputs=self._inputs, history=self._history))

    def history(self):
        self._integrity(); return copy.deepcopy(self._history)

    def knowledge(self):
        self._integrity()
        entry = self._mapping['outbox']
        attempts = [r['ref'] for r in self._publication.records()
                    if r['ref']['kind'] == 'publication-attempt' and r['payload']['entry'] == entry]
        receipts = [r['ref'] for r in self._publication.records()
                    if r['ref']['kind'] == 'publication-receipt' and r['payload']['entry'] == entry]
        return copy.deepcopy(dict(profile=VERSION, historical_protocol_snapshot=True, mapping=self._mapping,
            attempts=attempts, receipts=receipts, result=self._publication.knowledge(entry),
            original_run_outbox_atomicity=False, source_bundle=None, projection=None, grants=NO_GRANTS))

    def _accept(self, event):
        size = b.bounded(event)
        need(type(event) is dict and set(event) == {'kind', 'envelope'} and event['kind'] == 'publication', 'delivery-event')
        envelope = event['envelope']; self._publication.schemas.check(envelope)
        q = envelope['request']; op = q['operation']
        need(op in ('publish', 'ack'), 'delivery-publication-only')
        need(q['issuer'] == p.PUBLICATION, 'delivery-writer')
        identity = q['idempotency']
        if identity in self._claims:
            need(same(event, self._history[self._claims[identity]]), 'delivery-idempotency-conflict')
            return dict(historical_replay=True, native=None, grants=copy.deepcopy(NO_GRANTS))
        need(len(self._history) < 8 and self._bytes + size <= MAX_STATE, 'delivery-journal-limit')
        entry = q['entry'] if op == 'publish' else self._publication.resolve(q['attempt'], 'publication-attempt')['entry']
        need(entry == self._mapping['outbox'], 'delivery-entry-binding')
        before = len(self._publication.history())
        native = self._publication.apply(copy.deepcopy(envelope))
        need(len(self._publication.history()) == before + 1, 'delivery-fresh-native-event')
        ref = native['attempt'] if op == 'publish' else native['receipt']
        record = self._publication.resolve(ref, 'publication-attempt' if op == 'publish' else 'publication-receipt')
        need(record['entry'] == entry, 'delivery-native-binding')
        self._claims[identity] = len(self._history)
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._seal()
        return copy.deepcopy(dict(historical_replay=False, native=native, grants=NO_GRANTS))

    def apply(self, event, fail_at=None):
        self._integrity(); b.bounded(event)
        need(fail_at in (None, 'before_commit', 'after_commit'), 'delivery-fault-point')
        staged = clone(self); result = staged._accept(copy.deepcopy(event))
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result


def resolve(bootstrap, inputs):
    need(type(bootstrap) is dict and set(bootstrap) == {'source', 'inputs', 'history'}, 'delivery-resolve-bootstrap')
    b.bounded(inputs); need(same(inputs, contract_inputs()) and same(inputs, bootstrap['inputs']), 'delivery-resolve-inputs')
    return Model(**bootstrap).knowledge()


def check_source():
    launcher.verify_sources(); v.check_source()
    return dict(publication_knowledge_only=True, original_run_outbox_atomicity=False,
                physical_delivery=False, inbox_consumed=False, physical_owner_fenced=False,
                suspension_complete=False, contract_issued=False, platform_gate=False)
