#!/usr/bin/env python3
"""Unissued CT88: actual CT87 fixed-tree close/outbox, final consumer and CT79 read."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT88 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

r = launcher.native('tree_workorder_result_v1', 'validate_tree_workorder_result.py')
w = launcher.native('workorder_observation_v1', 'validate_workorder_observation.py')
b, c, p, need = w.b, w.c, w.p, w.need
ERRORS = tuple(dict.fromkeys((*r.Rejection, *w.ERRORS)))
ROOT = Path(__file__).resolve().parent
NO_GRANTS = dict(b.NO_GRANTS, fixture_workorder_observation_current=False)


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_tree_result_observation.py')}
    return dict(revision='ct88-unissued-result-observation-v1', digest=c.digest(hashes),
                result_inputs=r.contract_inputs(), observation_inputs=w.contract_inputs(),
                parent_files=c.digest(launcher.pins.FILES))


def journal_cut(history):
    # Complete ordered event commitments; each original event is bounded first.
    return r.p.journal_digest(['ct88.source-journal.v1', [r.p.journal_digest(x) for x in history]])


def clone(model):
    native = r.b.clone(model._result)
    return copy.deepcopy(model, {id(model._result): native, id(model._publication.schemas): model._publication.schemas})


class Model:
    def __init__(self, source, config, inputs, history=()):
        need(type(source) is dict and set(source) == {'source', 'authority_source', 'continuation_history',
             'source_config', 'inputs', 'history'}, 'source-bootstrap')
        r.p.bounded(inputs); need(p.same_state(inputs, contract_inputs()), 'tree-result-observation-inputs')
        self._result = r.Model(**source)  # Original bounded replay; no copy/import before native validation.
        self._result.workorder_witness()
        state = self._result.execution(); cfg = self._result._bootstrap['source']['config']
        self._publication = p.Model(config)
        need((config['scope'], config['actor']) == (cfg['scope'], cfg['actor']), 'publication-scope-actor')
        need(config['streams'] == p.ordered([dict(id='execution', owner=b.SOURCE), dict(id='projection', owner=b.CONSUMER)]), 'publication-streams')
        route = b.route(state['current']['workorder:' + cfg['workorder']])
        need(config['routes'] == [dict(id=route, source='execution', destination='projection', purpose='observe execution', external_idempotency=None)], 'publication-routes')
        self._bootstrap = copy.deepcopy(dict(config=config, inputs=inputs,
            profile=dict(workorder=cfg['workorder'], root=cfg['parent'], child=cfg['run'], actor=cfg['actor']),
            source_base=r.p.journal_digest(['ct88.source-base.v1', self._result._base, self._result._invocation, journal_cut(self._result.history())])))
        self._observation_inputs = copy.deepcopy(inputs)
        self._refresh()
        self._workorder_anchor = copy.deepcopy(self._workorder_map[c.key(state['current']['workorder:' + cfg['workorder']])])
        self._published, self._workorder_events, self._receipts = {}, [], {}
        self._history, self._claims, self._bytes = [], {}, r.p.bounded(self._bootstrap)
        need(type(history) in (tuple, list) and len(history) <= r.p.MAX_EVENTS, 'history-limit')
        for event in history:
            before = len(self._history); self._accept(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')
        self._seal()

    def _refresh(self):
        self._workorder_records, self._workorder_sources, self._workorder_map = w.projections(self._result.execution())

    def _state(self):
        return dict(result=self._result.snapshot(), publication=b.semantic_state(self._publication),
            bootstrap=self._bootstrap, inputs=self._observation_inputs, anchor=self._workorder_anchor,
            records=self._workorder_records, sources=self._workorder_sources, mapping=self._workorder_map,
            published=self._published, events=self._workorder_events, receipts=self._receipts,
            history=self._history, claims=self._claims, bytes=self._bytes)

    def _bound_state(self, state=None):
        state = self._state() if state is None else state
        native = state['result']; remaining = r.p.MAX_TOTAL_BYTES // 2
        inner = {k: v for k, v in native.items() if k not in ('source', 'authority', 'parent_source')}
        outer = {k: v for k, v in state.items() if k != 'result'}
        for segment in (native['source'], native['authority'], native['parent_source'], inner, outer):
            remaining -= r.p.bounded(segment, remaining, owned=True)

    def _seal(self):
        state = self._state(); self._bound_state(state); self._sealed = copy.deepcopy(state)

    def _integrity(self):
        self._publication._integrity()
        actual = self._state(); self._bound_state(actual); self._bound_state(self._sealed)
        need(p.same_state(actual, self._sealed), 'composition-state-integrity')
        return actual

    def snapshot(self):
        return copy.deepcopy(self._integrity())

    def history(self):
        self._integrity(); return copy.deepcopy(self._history)

    def execution(self):
        self._integrity(); return self._result.execution()

    def _close(self, transition, witness):
        result = self._result.apply(dict(kind='workorder', transition=transition, witness=witness))
        self._refresh()
        materials = []
        if result['native']['path'] == 'A' and not result['historical_replay']:
            refs = result['native']['successors']
            need(len(refs) == 1 and refs[0]['kind'] == 'workorder', 'close-successor')
            ref = refs[0]
            row = next(x for x in self._workorder_records if x['ref'] == self._workorder_map[c.key(ref)])
            materials.append(b.content(self._workorder_sources[c.key(ref)], row))
        return result, materials

    def preview_close(self, transition, witness):
        self._integrity()
        _, materials = clone(self)._close(transition, witness)
        return copy.deepcopy(materials)

    def _source(self, event):
        result, materials = self._close(event['transition'], event['witness'])
        need(len(materials) == len(event['publications']), 'source-publication-members')
        outputs = []
        for material, envelope in zip(materials, event['publications']):
            native, q = material['native'], envelope['request']
            ref = native['ref']; transaction = event['transition']['execution']['request']['idempotency']
            need((q['operation'], q['issuer'], q['stream'], q['route'], q['idempotency']) ==
                ('commit', b.SOURCE, 'execution', b.route(ref), 'ct88.source:' + c.digest([transaction, ref])), 'source-publication-binding')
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
        cfg = self._bootstrap['profile']
        route = b.route(dict(kind='workorder', id=cfg['workorder']))
        refs = {kind: c.record(kind, 'ct88:' + c.digest([self._publication.config_digest, route, kind]),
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
        need(type(event) is dict and event.get('kind') in ('source', 'authority', 'close', 'publication'), 'event-kind')
        kind = event['kind']
        keys = {'kind', 'transition', 'witness', 'publications'} if kind == 'close' else {'kind', 'envelope'}
        need(set(event) == keys, 'event-shape')
        if kind == 'close':
            transition = event['transition']
            need(type(transition) is dict and set(transition) == {'kind', 'execution', 'database', 'decision', 'command', 'now'} and
                 transition['kind'] == 'transition', 'transition-shape')
            envelope = transition['execution']; self._result._authority._machine.schemas.check(envelope)
            need(type(event['publications']) is list and len(event['publications']) <= 1, 'publication-count')
            for publication in event['publications']: self._publication.schemas.check(publication)
        else:
            envelope = event['envelope']
            if kind == 'publication': self._publication.schemas.check(envelope)
            elif kind == 'source': self._result._parent_source.schemas.check(envelope, 'envelope')
            else:
                need(type(envelope) is dict and set(envelope) == {'kind', 'owner', 'event'} and
                     envelope['kind'] == 'authority' and envelope['owner'] == 'authorization', 'authority-reduction-only')
                self._result._authority._authority._auth.schemas.check(envelope['event'])
                need(envelope['event']['request']['operation'] == 'revoke', 'authority-reduction-only')
                envelope = envelope['event']
        identity = kind, envelope['request']['idempotency']
        payload = r.p.journal_digest(event)
        prior = self._claims.get(identity)
        if prior is not None:
            need(prior['payload'] == payload, 'idempotency-conflict')
            return copy.deepcopy(dict(NO_GRANTS, historical_replay=True, historical_result=prior['result']))
        need(len(self._history) < r.p.MAX_EVENTS and self._bytes + size <= r.p.MAX_TOTAL_BYTES, 'history-limit')
        if kind == 'close': result = self._source(event)
        elif kind == 'source': result = self._result.apply(dict(kind='parent-source', envelope=event['envelope']))
        elif kind == 'authority': result = self._result.apply(dict(kind='authority', envelope=event['envelope']))
        else: result = self._incoming(envelope)
        if result.get('historical_replay'):
            return copy.deepcopy(dict(NO_GRANTS, historical_replay=True, historical_result=result))
        result = dict(result, **{key: result.get(key, value) for key, value in NO_GRANTS.items()})
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._claims[identity] = dict(payload=payload, result=copy.deepcopy(result))
        self._bound_state()
        return copy.deepcopy(result)

    def apply(self, event, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        self._integrity(); staged = clone(self)
        before = len(self._history); result = staged._accept(event); staged._seal()
        if len(staged._history) == before: return result
        if fail_at == 'before_commit': raise p.SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise p.SimulatedCrash(True)
        return result

    def _workorder_cut(self):
        route, _ = self._workorder_stream()
        state = self._result.execution()
        source = state['current']['workorder:' + state['workorder']['id']]
        return dict(inputs=self._observation_inputs, config=self._publication.config_digest, route=route,
            source=source, projection=self._workorder_map[c.key(source)],
            source_base=self._bootstrap['source_base'], tree_current=state['current'], source_journal=journal_cut(self._result.history()),
            sequence=self._publication._sequences[route], receipt=self._receipts.get(route),
            watermark=self._publication.watermark(route), events=[x['ref'] for x in self._workorder_events])

    def _workorder_view(self):
        _, refs = self._workorder_stream()
        anchor = next(x for x in self._workorder_records if x['ref'] == self._workorder_anchor)
        snapshot = c.record('snapshot', 'ct88:' + c.digest([self._publication.config_digest, self._workorder_anchor]),
            dict(refs, lineage=anchor['payload']['lineage'], sequence='0', last_event=None, sources=[anchor['ref']]))
        database = dict(records=copy.deepcopy(self._workorder_records + self._workorder_events + [snapshot]),
                        current=[self._workorder_cut()['projection'], snapshot['ref']])
        actor = self._bootstrap['profile']['actor']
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
    launcher.verify_sources(); r.launcher.verify_sources(); r.b.b.r.check_source(); r.b.b.n.check_source(); w.check_source()
    return dict(fixed_tree=True, workorder_only=True, actual_result_close=True, contract_issued=False, platform_gate=False)
