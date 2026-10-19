#!/usr/bin/env python3
"""Unissued CT81: actual CT78 close/outbox, final consumer and CT79 read."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT81 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

r = launcher.native('workorder_result_consumption_v1', 'validate_workorder_result.py')
w = launcher.native('workorder_observation_v1', 'validate_workorder_observation.py')
b, c, p, need = w.b, w.c, w.p, w.need
ERRORS = tuple(dict.fromkeys((*r.Rejection, *w.ERRORS)))
ROOT = Path(__file__).resolve().parent
NO_GRANTS = dict(b.NO_GRANTS, fixture_workorder_observation_current=False)


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_result_observation.py')}
    return dict(revision='ct81-unissued-result-observation-v1', digest=c.digest(hashes),
                result_inputs=r.contract_inputs(), observation_inputs=w.contract_inputs(),
                parent_files=c.digest(launcher.pins.FILES))


def clone(model):
    schemas = (model._result._execution.schemas, model._result._source.schemas, model._publication.schemas)
    return copy.deepcopy(model, {id(x): x for x in schemas})


class Model:
    def __init__(self, source, config, inputs, history=()):
        r.p.bounded(dict(source=source, config=config, inputs=inputs), r.p.MAX_TOTAL_BYTES)
        need(type(source) is dict and set(source) == {'config', 'admission', 'source_config', 'inputs', 'history'}, 'source-bootstrap')
        need(p.same_state(inputs, contract_inputs()), 'result-observation-inputs')
        self._bootstrap = copy.deepcopy(dict(source=source, config=config, inputs=inputs))
        self._result = r.Model(**copy.deepcopy(source))
        self._result.workorder_witness()  # Native full replay and actual post-root fresh consume.
        state = self._result.execution()
        self._publication = p.Model(config)
        cfg = source['config']
        need((config['scope'], config['actor']) == (cfg['scope'], cfg['actor']), 'publication-scope-actor')
        need(config['streams'] == p.ordered([dict(id='execution', owner=b.SOURCE), dict(id='projection', owner=b.CONSUMER)]), 'publication-streams')
        route = b.route(state['current']['workorder:' + cfg['workorder']])
        need(config['routes'] == [dict(id=route, source='execution', destination='projection', purpose='observe execution', external_idempotency=None)], 'publication-routes')
        self._observation_inputs = copy.deepcopy(inputs)
        self._refresh()
        self._workorder_anchor = copy.deepcopy(self._workorder_map[c.key(state['current']['workorder:' + cfg['workorder']])])
        self._published, self._workorder_events, self._receipts = {}, [], {}
        self._history, self._claims, self._bytes, self._verification = [], {}, 0, None
        need(type(history) in (tuple, list) and len(history) <= r.p.MAX_EVENTS, 'history-limit')
        for event in history:
            before = len(self._history); self._accept(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')
        self._bound_state()

    def _refresh(self):
        self._workorder_records, self._workorder_sources, self._workorder_map = w.projections(self._result.execution())

    def _state(self):
        return dict(result=self._result.snapshot(), publication=b.semantic_state(self._publication),
            inputs=self._observation_inputs, anchor=self._workorder_anchor,
            records=self._workorder_records, sources=self._workorder_sources, mapping=self._workorder_map,
            published=self._published, events=self._workorder_events, receipts=self._receipts,
            history=self._history, claims=self._claims, bytes=self._bytes)

    def _bound_state(self):
        r.p.bounded(self._state(), r.p.MAX_TOTAL_BYTES, owned=True)

    def _integrity(self):
        self._result._integrity(); self._publication._integrity()
        actual = self._state()
        self._bound_state()
        if self._verification is not None and p.same_state(actual, self._verification['state']) and p.same_state(self._bootstrap, self._verification['bootstrap']):
            return
        reference = Model(**copy.deepcopy(self._bootstrap), history=copy.deepcopy(self._history))
        need(p.same_state(actual, reference._state()), 'composition-state-integrity')
        self._verification = copy.deepcopy(dict(state=actual, bootstrap=self._bootstrap))

    def snapshot(self):
        self._integrity(); return copy.deepcopy(self._state())

    def history(self):
        self._integrity(); return copy.deepcopy(self._history)

    def execution(self):
        self._integrity(); return self._result.execution()

    def _close(self, envelope, witness):
        result = self._result.apply_workorder(envelope, witness)
        self._refresh()
        materials = []
        if result['native']['path'] == 'A' and not result['historical_replay']:
            refs = result['native']['successors']
            need(len(refs) == 1 and refs[0]['kind'] == 'workorder', 'close-successor')
            ref = refs[0]
            row = next(x for x in self._workorder_records if x['ref'] == self._workorder_map[c.key(ref)])
            materials.append(b.content(self._workorder_sources[c.key(ref)], row))
        return result, materials

    def preview_close(self, envelope, witness):
        self._integrity()
        _, materials = clone(self)._close(envelope, witness)
        return copy.deepcopy(materials)

    def _source(self, event):
        result, materials = self._close(event['envelope'], event['witness'])
        need(len(materials) == len(event['publications']), 'source-publication-members')
        outputs = []
        for material, envelope in zip(materials, event['publications']):
            native, q = material['native'], envelope['request']
            ref = native['ref']; transaction = event['envelope']['request']['idempotency']
            need((q['operation'], q['issuer'], q['stream'], q['route'], q['idempotency']) ==
                ('commit', b.SOURCE, 'execution', b.route(ref), 'ct81.source:' + c.digest([transaction, ref])), 'source-publication-binding')
            need(q['expected'] == self._publication.head('execution') and q['value'] == c.digest(material) and
                 q['content_hex'] == c.common.canonical_json(b.publication_content(material)).hex(), 'source-publication-bytes')
            need(native['payload']['idempotency'] == transaction, 'source-transaction')
            output = self._publication.apply(envelope)
            outbox = self._publication.resolve(output['outbox'], 'outbox')
            need(outbox['source_fact'] == output['state'] and outbox['source_transaction'] ==
                 self._publication.resolve(output['state'], 'owner-state')['transaction'], 'source-atomic-binding')
            self._published[c.key(output['outbox'])] = dict(entry=output['outbox'], material=material,
                sequence=outbox['sequence'], route=outbox['route'])
            outputs.append(output)
        return dict(result, publications=outputs)

    def _workorder_stream(self):
        cfg = self._bootstrap['source']['config']
        route = b.route(dict(kind='workorder', id=cfg['workorder']))
        refs = {kind: c.record(kind, 'ct81:' + c.digest([self._publication.config_digest, route, kind]),
                              dict(config=self._publication.config_digest, route=route))['ref']
                for kind in ('stream', 'projection', 'retention')}
        return route, refs

    _next_event = w.Model._next_event
    _consumer_value = b.Model._consumer_value

    def consumer_value(self, entry):
        self._integrity(); return self._consumer_value(entry)

    def _incoming(self, envelope):
        q = envelope['request']
        need(q['operation'] in ('publish', 'ack', 'receive', 'consume'), 'publication-entry-only')
        entry = self._publication.resolve(q['attempt'], 'inbox-attempt' if q['operation'] == 'consume' else 'publication-attempt')['entry'] if q['operation'] in ('ack', 'consume') else q['entry']
        need(c.key(entry) in self._published and self._published[c.key(entry)]['entry'] == entry, 'entry-source-binding')
        # Every published entry is a WorkOrder; CT79's original consumer path is used.
        if q['operation'] == 'consume': return w.Model._incoming(self, envelope)
        return self._publication.apply(envelope)

    def _accept(self, event):
        size = r.p.bounded(event)
        need(type(event) is dict and event.get('kind') in ('source', 'close', 'publication'), 'event-kind')
        kind = event['kind']
        keys = {'kind', 'envelope', 'witness', 'publications'} if kind == 'close' else {'kind', 'envelope'}
        need(set(event) == keys, 'event-shape')
        envelope = event['envelope']
        if kind == 'publication': self._publication.schemas.check(envelope)
        elif kind == 'source': self._result._source.schemas.check(envelope, 'envelope')
        else:
            self._result._execution.schemas.check(envelope)
            need(type(event['publications']) is list and len(event['publications']) <= 1, 'publication-count')
            for publication in event['publications']: self._publication.schemas.check(publication)
        identity = kind, envelope['request']['idempotency']
        payload = b.event_digest(event)
        prior = self._claims.get(identity)
        if prior is not None:
            need(prior['payload'] == payload, 'idempotency-conflict')
            return dict(NO_GRANTS, historical_replay=True, historical_result=copy.deepcopy(prior['result']))
        need(len(self._history) < r.p.MAX_EVENTS and self._bytes + size <= r.p.MAX_TOTAL_BYTES, 'history-limit')
        if kind == 'close': result = self._source(event)
        elif kind == 'source': result = self._result.observe(envelope)
        else: result = self._incoming(envelope)
        if result.get('historical_replay'): return dict(NO_GRANTS, historical_replay=True, historical_result=result)
        result = dict(result, **{key: result.get(key, value) for key, value in NO_GRANTS.items()})
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._claims[identity] = dict(payload=payload, result=copy.deepcopy(result))
        self._bound_state()
        return copy.deepcopy(result)

    def apply(self, event, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        self._integrity(); staged = clone(self)
        before = len(self._history); result = staged._accept(event)
        if len(staged._history) == before: return result
        if fail_at == 'before_commit': raise p.SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        self._verification = copy.deepcopy(dict(state=self._state(), bootstrap=self._bootstrap))
        if fail_at == 'after_commit': raise p.SimulatedCrash(True)
        return result

    def _workorder_cut(self):
        route, _ = self._workorder_stream()
        state = self._result.execution()
        source = state['current']['workorder:' + state['workorder']['id']]
        return dict(inputs=self._observation_inputs, config=self._publication.config_digest, route=route,
            source=source, projection=self._workorder_map[c.key(source)],
            source_journal=r.p.journal_digest(self._result.history()),
            sequence=self._publication._sequences[route], receipt=self._receipts.get(route),
            watermark=self._publication.watermark(route), events=[x['ref'] for x in self._workorder_events])

    def _workorder_view(self):
        _, refs = self._workorder_stream()
        anchor = next(x for x in self._workorder_records if x['ref'] == self._workorder_anchor)
        snapshot = c.record('snapshot', 'ct81:' + c.digest([self._publication.config_digest, self._workorder_anchor]),
            dict(refs, lineage=anchor['payload']['lineage'], sequence='0', last_event=None, sources=[anchor['ref']]))
        database = dict(records=copy.deepcopy(self._workorder_records + self._workorder_events + [snapshot]),
                        current=[self._workorder_cut()['projection'], snapshot['ref']])
        actor = self._bootstrap['source']['config']['actor']
        request = dict(operation='reconnect', actor=c.record('actor', 'ct61:' + c.digest(actor), actor)['ref'],
            purpose='observe execution', snapshot=snapshot['ref'], events=[x['ref'] for x in self._workorder_events],
            cursor=dict(stream=refs['stream'], sequence='0', event=None))
        w.Schemas().check(database, 'database')
        return copy.deepcopy(dict(database=database, request=request))

    def workorder_view(self):
        self._integrity(); return self._workorder_view()

    def reconnect_workorder(self, envelope):
        self._integrity(); cut = self._workorder_cut()
        result = w.Model.reconnect_workorder(self, envelope)
        self._integrity()
        need(p.same_state(cut, self._workorder_cut()), 'observation-cut-changed')
        return copy.deepcopy(result)


def check_source():
    launcher.verify_sources(); r.launcher.verify_sources(); w.check_source()
    return dict(single_root=True, actual_result_close=True, contract_issued=False, platform_gate=False)
