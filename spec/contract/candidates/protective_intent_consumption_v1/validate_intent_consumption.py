#!/usr/bin/env python3
"""Native Inbox and fixed final protocol consumption of a complete CT100 source."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT101 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

v = launcher.native('protective_intent_delivery_v1', 'validate_intent_delivery.py')
p, b, c, need, same = v.p, v.b, v.c, v.need, v.same
ERRORS, SimulatedCrash, NO_GRANTS = v.ERRORS, v.SimulatedCrash, v.NO_GRANTS
ROOT = Path(__file__).resolve().parent
VERSION = 'ct101.protective-intent-inbox-consumption.v1'
MAX_STATE = 16 * 1024 * 1024
FIELDS = {'_source', '_material', '_mapping', '_publication', '_inputs', '_history', '_claims', '_final', '_bytes', '_sealed'}


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_intent_consumption.py')}
    return dict(revision='ct101-unissued-protective-intent-inbox-consumption-v1',
                digest=c.digest(files), source=v.contract_inputs(), native_inputs=c.digest(launcher.pins.FILES))


def source_parts(source):
    need(type(source) is dict and set(source) == {'source', 'inputs', 'history'}, 'inbox-source-bootstrap')
    return v.source_parts(source['source']) + [source['inputs'], source['history']]


def bound(parts):
    need(type(parts) is list and len(parts) == 22, 'inbox-state-segments')
    need(sum(b.bounded(part, MAX_STATE, owned=True) for part in parts) <= MAX_STATE, 'inbox-state-limit')


def clone(model):
    staged = object.__new__(Model)
    staged.__dict__ = copy.deepcopy(model.__dict__, {id(model._publication.schemas): model._publication.schemas})
    return staged


class Model:
    def __init__(self, source, inputs, history=()):
        b.bounded(inputs); need(same(inputs, contract_inputs()), 'inbox-contract-inputs')
        parts = source_parts(source); charge = sum(b.bounded(part, MAX_STATE) for part in parts)
        need(charge <= MAX_STATE, 'inbox-source-limit')
        owner = v.Model(**copy.deepcopy(source))
        records = owner._publication.records()
        need(any(r['ref']['kind'] == 'publication-attempt' for r in records) and
             any(r['ref']['kind'] == 'publication-receipt' for r in records), 'inbox-publication-receipt-required')
        self._source = copy.deepcopy(source)
        self._material, self._mapping = copy.deepcopy((owner._material, owner._mapping))
        self._publication = copy.deepcopy(owner._publication, {id(owner._publication.schemas): owner._publication.schemas})
        out = self._publication.resolve(self._mapping['outbox'], 'outbox')
        need(self._publication.head('projection') is None and self._publication.watermark(out['route']) is None and
             not self._publication._finals, 'inbox-unconsumed-source')
        self._inputs, self._history, self._claims, self._final = copy.deepcopy(inputs), [], {}, None
        self._bytes = charge + b.bounded(inputs); need(self._bytes <= MAX_STATE, 'inbox-bootstrap-limit')
        self._seal()
        need(type(history) in (list, tuple) and len(history) <= 8, 'inbox-history-limit')
        for event in history:
            before = len(self._history); self.apply(event)
            need(len(self._history) == before + 1, 'duplicate-inbox-history')

    def _parts(self):
        native = {k: val for k, val in self._publication.__dict__.items() if k != 'schemas'}
        control = dict(inputs=self._inputs, history=self._history, claims=self._claims, final=self._final, bytes=self._bytes)
        return source_parts(self._source) + [self._material, self._mapping, native, control]

    def _seal(self):
        self._publication._integrity(); parts = self._parts(); bound(parts); self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == FIELDS and type(self._publication) is p.Model, 'inbox-state-shape')
        parts = self._parts(); bound(parts); bound(self._sealed)
        need(same(parts, self._sealed), 'inbox-state-integrity')
        need(same(self._inputs, contract_inputs()) and same(self._source['inputs'], v.contract_inputs()), 'inbox-input-drift')
        self._publication._integrity()

    def snapshot(self):
        self._integrity(); return copy.deepcopy(self._parts())

    def bootstrap(self):
        self._integrity(); return copy.deepcopy(dict(source=self._source, inputs=self._inputs, history=self._history))

    def history(self):
        self._integrity(); return copy.deepcopy(self._history)

    def _plan(self):
        out = self._publication.resolve(self._mapping['outbox'], 'outbox')
        material = dict(profile=VERSION, inputs=self._inputs, material=self._material, mapping=self._mapping,
                        outbox=out, source_basis=[b.journal_digest(x) for x in source_parts(self._source)])
        b.bounded(material)
        return dict(expected=None, value=b.journal_digest(material), forward=None)

    def prepare(self):
        self._integrity(); return copy.deepcopy(self._plan())

    def knowledge(self):
        self._integrity(); entry = self._mapping['outbox']
        attempts = [r['ref'] for r in self._publication.records() if r['ref']['kind'] == 'inbox-attempt']
        return copy.deepcopy(dict(profile=VERSION, historical_protocol_snapshot=True, mapping=self._mapping,
            attempts=attempts, final=self._final, publication_result=self._publication.knowledge(entry),
            original_run_outbox_atomicity=False, source_bundle=None, projection=None, grants=NO_GRANTS))

    def _accept(self, event):
        size = b.bounded(event)
        need(type(event) is dict and set(event) == {'kind', 'envelope'} and event['kind'] == 'incoming', 'inbox-event')
        envelope = event['envelope']; self._publication.schemas.check(envelope); q = envelope['request']; op = q['operation']
        need(op in ('receive', 'consume'), 'inbox-incoming-only')
        need(q['issuer'] == (p.INBOX if op == 'receive' else v.v.DESTINATION), 'inbox-writer')
        identity = c.digest([q['issuer'], q['idempotency']])
        if identity in self._claims:
            need(same(event, self._history[self._claims[identity]]), 'inbox-idempotency-conflict')
            return dict(historical_replay=True, native=None, grants=copy.deepcopy(NO_GRANTS))
        entry = q['entry'] if op == 'receive' else self._publication.resolve(q['attempt'], 'inbox-attempt')['entry']
        need(entry == self._mapping['outbox'], 'inbox-entry-binding')
        if op == 'consume': need(all(q[k] == val for k, val in self._plan().items()), 'inbox-consumer-plan')
        historical = op == 'consume' and self._final is not None
        if not historical:
            need(len(self._history) < 8 and self._bytes + size <= MAX_STATE, 'inbox-journal-limit')
        before = len(self._publication.history()); native = self._publication.apply(copy.deepcopy(envelope))
        if historical:
            # Native records this query in its disposable journal. The outer
            # historical return discards the entire staged owner, including it.
            need(native.get('historical') is True and len(self._publication.history()) == before + 1 and
                 (native['receipt'], native['state'], native['outbox']) ==
                 (self._final['receipt'], self._final['state'], None), 'inbox-historical-final')
            return copy.deepcopy(dict(historical_replay=True, native=native, grants=NO_GRANTS))
        need(len(self._publication.history()) == before + 1, 'inbox-fresh-native-event')
        if op == 'consume':
            receipt = self._publication.resolve(native['receipt'], 'inbox-receipt')
            state = self._publication.resolve(native['state'], 'owner-state')
            mark = self._publication.resolve(native['watermark'], 'source-watermark')
            out = self._publication.resolve(entry, 'outbox')
            need((receipt['entry'], receipt['attempt'], receipt['successor'], receipt['watermark'], receipt['outbox']) ==
                 (entry, q['attempt'], native['state'], native['watermark'], None) and native['outbox'] is None and
                 self._publication.head('projection') == native['state'] and
                 self._publication.watermark(out['route']) == native['watermark'] and
                 self._publication._finals[c.key(entry)] == native['receipt'] and
                 state['previous'] is None and state['cause'] == entry and state['value'] == self._plan()['value'] and
                 receipt['transaction'] == state['transaction'] == mark['transaction'] and
                 (mark['entry'], mark['successor'], mark['sequence'], mark['ordering_key'], mark['route'], mark['previous']) ==
                 (entry, native['state'], out['sequence'], out['ordering_key'], out['route'], None), 'inbox-atomic-final')
            self._final = copy.deepcopy(dict(entry=entry, receipt=native['receipt'], state=native['state'],
                watermark=native['watermark'], transaction=receipt['transaction'], value=state['value']))
        self._claims[identity] = len(self._history); self._history.append(copy.deepcopy(event)); self._bytes += size
        self._seal(); return copy.deepcopy(dict(historical_replay=False, native=native, grants=NO_GRANTS))

    def apply(self, event, fail_at=None):
        self._integrity(); b.bounded(event); need(fail_at in (None, 'before_commit', 'after_commit'), 'inbox-fault-point')
        staged = clone(self); result = staged._accept(copy.deepcopy(event))
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result


def resolve(bootstrap, inputs):
    need(type(bootstrap) is dict and set(bootstrap) == {'source', 'inputs', 'history'}, 'inbox-resolve-bootstrap')
    b.bounded(inputs); need(same(inputs, contract_inputs()) and same(inputs, bootstrap['inputs']), 'inbox-resolve-inputs')
    return Model(**bootstrap).knowledge()


def check_source():
    launcher.verify_sources(); v.check_source()
    return dict(inbox_protocol_consumption_only=True, original_run_outbox_atomicity=False,
                physical_delivery=False, physical_owner_fenced=False, suspension_complete=False,
                full_client_observation=False, contract_issued=False, platform_gate=False)
