#!/usr/bin/env python3
"""CT61 finite actual execution, publication, incoming projection and reconnect."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT61 run.py with -I -S -B')
import copy
import json
from pathlib import Path
import run as launcher
from pins import UPSTREAM

ROOT = Path(__file__).resolve().parent
for name, sha in UPSTREAM.items(): launcher.checked(ROOT.parent / name, sha)
own_pins = sys.modules['pins']
sys.modules['pins'] = launcher.load_checked('_ct61_execution_pins', ROOT.parent / 'execution_authority_v1/pins.py',
    UPSTREAM['execution_authority_v1/pins.py'])
try:
    h = launcher.load_checked('_ct61_execution', ROOT.parent / 'execution_authority_v1/validate_consumption.py',
        UPSTREAM['execution_authority_v1/validate_consumption.py'])
finally:
    sys.modules['pins'] = own_pins
p = launcher.load_checked('_ct61_publication', ROOT.parent / 'publication_v1/validate_publication.py',
    UPSTREAM['publication_v1/validate_publication.py'])
v = launcher.load_checked('_ct61_conversation', ROOT.parent / 'conversation_v1/validate_conversation.py',
    UPSTREAM['conversation_v1/validate_conversation.py'])
sys.modules['validate_conversation'] = v
f = launcher.load_checked('_ct61_projection', ROOT.parent / 'conversation_v1/compose_f01.py',
    UPSTREAM['conversation_v1/compose_f01.py'])
c, need, Rejection = p.c, p.need, p.Rejection
ERRORS = (p.Rejection, h.Rejection, h.e.Rejection, v.Rejection)
SOURCE, CONSUMER = 'BP01-Execution', 'BP01-ClientProjection'
NO_GRANTS = dict(p.NO_GRANTS, fixture_execution_applied=False, fixture_projection_applied=False,
                 fixture_observation_current=False, historical_replay=False)


def route(ref): return 'ct61.route:' + c.digest([ref['kind'], ref['id']])


def content(native, projection):
    body = dict(profile='ct61.execution', native=native, projection=projection)
    c.common.canonical_json(body)
    return body


def publication_content(material):
    def committed(row):
        if row is None: return None
        raw = c.common.canonical_json(row)
        return dict(ref=row['ref'], canonical_digest=c.digest(row), byte_length=len(raw))
    body = dict(profile=material['profile'], native=committed(material['native']),
                projection=committed(material['projection']), transaction=material['native']['payload']['idempotency'])
    raw = c.common.canonical_json(body)
    need(len(raw) <= 4096, 'publication-payload-limit')
    return body


def semantic_state(value):
    """Typed logical state, excluding immutable schema mechanics and owner back-link."""
    if type(value) is dict: return {k: semantic_state(v) for k, v in value.items()}
    if type(value) in (list, tuple): return type(value)(semantic_state(v) for v in value)
    if hasattr(value, '__dict__'):
        return dict(model=type(value).__name__, fields={k: semantic_state(v) for k, v in value.__dict__.items()
                    if k not in ('schemas', '_schemas', '_bp_schemas', 'owner')})
    return copy.deepcopy(value)


def clone(model):
    execution = h.clone(model._execution)
    result = copy.deepcopy(model, {id(model._execution): execution, id(model._publication.schemas): model._publication.schemas})
    result._execution._authority._auth.owner = result._execution._authority
    return result


def bounded_event(event):
    need(type(event) is dict and event.get('kind') in ('authority', 'transition', 'publication'), 'event-kind')
    if event['kind'] == 'publication':
        need(set(event) == {'kind', 'envelope'}, 'event-shape')
        size = p.bounded(event['envelope'], 'envelope')
    elif event['kind'] == 'authority':
        need(set(event) == {'kind', 'event'}, 'event-shape')
        inner = event['event']; need(type(inner) is dict and inner.get('kind') in ('authority', 'audit'), 'authority-event')
        if inner['kind'] == 'audit': size = len(c.common.canonical_json(inner))
        else:
            need(set(inner) == {'kind', 'owner', 'event'} and inner['owner'] in ('authorization', 'approval'), 'authority-shape')
            size = (h.a.bounded if inner['owner'] == 'authorization' else h.p.bounded)(inner['event'], 'envelope')
    else:
        need(set(event) == {'kind', 'event', 'publications'}, 'event-shape')
        inner = event['event']
        need(type(inner) is dict and set(inner) == {'kind', 'execution', 'database', 'decision', 'command', 'now'}
             and inner['kind'] == 'transition', 'transition-shape')
        size = len(c.common.canonical_json(inner['execution']))
        if inner['database'] is not None: size += h.p.bounded(inner['database'], 'database')
        size += len(c.common.canonical_json({k: inner[k] for k in ('kind', 'decision', 'command', 'now')}))
        need(type(event['publications']) is list and len(event['publications']) <= 8, 'publication-count')
        size += sum(p.bounded(e, 'envelope') for e in event['publications'])
    need(size + 64 <= 4 * 1024 * 1024, 'event-limit')
    return size + 64


def event_identity(event):
    kind = event['kind']
    if kind == 'transition': q = event['event']['execution']['request']; return (kind, SOURCE, q['idempotency'])
    if kind == 'publication': q = event['envelope']['request']; return (kind, q['issuer'], q['idempotency'])
    inner = event['event']
    if inner['kind'] == 'audit': return (kind, 'audit', inner['id'])
    q = inner['event']['request']; return (kind, inner['owner'], q['issuer'], q['idempotency'])


def event_digest(value):
    # Tagged commitments retain every field, type and list position of an already
    # bounded event without flattening native envelopes into one 64 KiB value.
    if type(value) is dict:
        return c.digest(['object', [[k, event_digest(value[k])] for k in sorted(value)]])
    if type(value) is list: return c.digest(['array', [event_digest(v) for v in value]])
    return c.digest(['scalar', value])


class Model:
    def __init__(self, execution, database, config, history=()):
        need(type(execution) is dict and set(execution) <= {'execution_history', 'scope', 'actor', 'source_history', 'history'}
             and {'execution_history', 'scope', 'actor', 'source_history'} <= set(execution), 'execution-bootstrap')
        self._bootstrap = copy.deepcopy(dict(execution=execution, database=database, config=config))
        self._execution = h.Model(**{k: value for k, value in execution.items() if k != 'history'})
        self._trace = copy.deepcopy(list(execution['execution_history']))
        need(type(execution.get('history', ())) in (tuple, list) and len(execution.get('history', ())) <= 64, 'execution-owner-history-limit')
        for event in execution.get('history', ()):
            result = self._execution.apply(event)
            if event['kind'] == 'transition' and result.get('fixture_execution_applied'):
                self._trace.append(copy.deepcopy(event['execution']))
        self._database = copy.deepcopy(database)
        v.Database(database, v.Schemas())
        self._projection = f.replay(self._trace, self._database)
        need(self._projection['state'] == self._execution._machine.snapshot(), 'projection-execution-state')
        self._baseline_sources = {c.key(r['ref']): copy.deepcopy(r['ref']) for r in self._execution._machine.snapshot()['history']}
        self._publication = p.Model(config)
        need((config['scope'], config['actor']) == (execution['scope'], execution['actor']), 'publication-scope-actor')
        need(config['streams'] == p.ordered([dict(id='execution', owner=SOURCE), dict(id='projection', owner=CONSUMER)]), 'publication-streams')
        self._slots = {c.slot(ref): route(ref) for ref in self._execution._machine.current()}
        need(0 < len(self._slots) <= 8, 'slot-profile')
        need({r['id'] for r in config['routes']} == set(self._slots.values()) and all(
            (r['source'], r['destination'], r['purpose']) == ('execution', 'projection', 'observe execution')
            for r in config['routes']), 'publication-routes')
        self._anchors = {r['ref']['id'][5:]: copy.deepcopy(r) for r in self._projection['records']
                         if r['ref']['kind'] == 'execution' and r['ref'] in self._projection['current']}
        self._published, self._events, self._receipts = {}, {k: [] for k in self._anchors}, {}
        self._replays, self._history, self._bytes = {}, [], 0
        self._verification = None
        need(type(history) in (tuple, list) and len(history) <= 64, 'history-limit')
        for event in history:
            before = len(self._history); self._accept(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')

    def _state(self):
        return semantic_state({k: value for k, value in self.__dict__.items() if k not in ('_bootstrap', '_verification')})

    def _integrity(self):
        need(self._execution._authority._auth.owner is self._execution._authority, 'execution-owner-link')
        actual = self._state()
        if self._verification is not None and p.same_state(actual, self._verification['state']) and \
                p.same_state(self._bootstrap, self._verification['bootstrap']): return
        reference = Model(**self._bootstrap)
        for event in self._history: reference._accept(event)
        need(p.same_state(actual, reference._state()), 'composition-state-integrity')
        self._verification = copy.deepcopy(dict(state=actual, bootstrap=self._bootstrap))

    def snapshot(self):
        self._integrity(); return copy.deepcopy(self._state())

    def history(self):
        self._integrity(); return copy.deepcopy(self._history)

    def _materials(self, event):
        result = self._execution.apply(event)
        if not result.get('fixture_execution_applied'): return result, []
        rows = {c.key(row['ref']): row for row in self._execution._machine.snapshot()['history']}
        for ref in result['successors']: need(c.slot(ref) in self._slots, 'new-slot-profile')
        self._trace.append(copy.deepcopy(event['execution']))
        self._projection = f.replay(self._trace, self._database)
        need(self._projection['state'] == self._execution._machine.snapshot(), 'projection-execution-state')
        projected = {c.key(row['ref']): row for row in self._projection['records']}
        materials = []
        for ref in result['successors']:
            projected_ref = self._projection['execution_map'].get(c.key(ref))
            materials.append(content(rows[c.key(ref)], projected.get(c.key(projected_ref)) if projected_ref else None))
        return result, materials

    def preview(self, event):
        self._integrity(); result, materials = clone(self)._materials(event)
        return copy.deepcopy(materials)

    def _source(self, event):
        result, materials = self._materials(event['event'])
        need(len(materials) == len(event['publications']), 'source-publication-members')
        outputs = []
        for material, envelope in zip(materials, event['publications']):
            native = material['native']; ref = native['ref']; q = envelope['request']
            identity = 'ct61.source:' + c.digest([event['event']['execution']['request']['idempotency'], ref])
            need((q['operation'], q['issuer'], q['stream'], q['route'], q['idempotency'], q['now']) ==
                 ('commit', SOURCE, 'execution', self._slots[c.slot(ref)], identity, event['event']['now']), 'source-publication-binding')
            need(q['expected'] == self._publication.head('execution') and q['value'] == c.digest(material) and
                 q['content_hex'] == c.common.canonical_json(publication_content(material)).hex(), 'source-publication-bytes')
            need(native['payload']['idempotency'] == event['event']['execution']['request']['idempotency'], 'source-transaction')
            output = self._publication.apply(envelope)
            body = self._publication.resolve(output['outbox'], 'outbox')
            need(body['source_fact'] == output['state'] and body['source_transaction'] ==
                 self._publication.resolve(output['state'], 'owner-state')['transaction'], 'source-atomic-binding')
            self._published[c.key(output['outbox'])] = dict(entry=output['outbox'], material=material,
                sequence=body['sequence'], route=body['route'])
            outputs.append(output)
        return dict(result, publications=outputs)

    def _stream_refs(self, runid):
        ref = dict(kind='run', id=runid); stream = route(ref); config = self._publication.config_digest
        return {kind: c.record(kind, 'ct61:' + c.digest([config, stream, kind]), dict(config=config, route=stream))['ref']
                for kind in ('stream', 'projection', 'retention')}

    def _next_event(self, entry):
        observed = self._published.get(c.key(entry)); need(observed is not None and observed['entry'] == entry, 'entry-source-binding')
        material = observed['material']; native = material['native']['ref']
        if native['kind'] != 'run': return None
        runid = native['id']; refs = self._stream_refs(runid); previous = self._events[runid]
        return c.record('event', 'ct61:' + c.digest([entry, observed['sequence']]), dict(refs,
            sequence=str(observed['sequence']), previous=previous[-1]['ref'] if previous else None,
            source=material['projection']['ref']))

    def consumer_value(self, entry):
        self._integrity(); return self._consumer_value(entry)

    def _consumer_value(self, entry):
        observed = self._published.get(c.key(entry)); need(observed is not None and observed['entry'] == entry, 'entry-source-binding')
        return c.digest(dict(entry=entry, source=observed['material']['native']['ref'],
                             projection=observed['material']['projection'], event=self._next_event(entry)))

    def _incoming(self, envelope):
        q = envelope['request']; need(q['operation'] in ('publish', 'ack', 'receive', 'consume'), 'publication-entry-only')
        entry = self._publication.resolve(q['attempt'], 'inbox-attempt' if q['operation'] == 'consume' else 'publication-attempt')['entry'] \
                if q['operation'] in ('ack', 'consume') else q['entry']
        need(c.key(entry) in self._published and self._published[c.key(entry)]['entry'] == entry, 'entry-source-binding')
        if q['operation'] != 'consume': return self._publication.apply(envelope)
        final = self._publication._finals.get(c.key(entry))
        # Native duplicate resolution retains the original semantic plan; it
        # cannot manufacture another event from the current later projection.
        if final:
            result = self._publication.apply(envelope)
            need(result.get('historical'), 'consumer-already-applied')
            return dict(result, historical_replay=True)
        need(q['value'] == self._consumer_value(entry) and q['forward'] is None and
             q['expected'] == self._publication.head('projection'), 'consumer-projection-binding')
        event = self._next_event(entry)
        result = self._publication.apply(envelope)
        receipt = self._publication.resolve(result['receipt'], 'inbox-receipt')
        need((receipt['entry'], receipt['successor'], receipt['watermark']) ==
             (entry, result['state'], result['watermark']), 'consumer-atomic-binding')
        observed = self._published[c.key(entry)]
        self._receipts[observed['route']] = result['receipt']
        if event is not None: self._events[observed['material']['native']['ref']['id']].append(event)
        return dict(result, fixture_projection_applied=True, event=event)

    def _accept(self, event):
        size = bounded_event(event)
        if event['kind'] == 'transition': self._execution._machine.schemas.check(event['event']['execution'])
        elif event['kind'] == 'publication': self._publication.schemas.check(event['envelope'])
        elif event['event']['kind'] == 'authority':
            owner = self._execution._authority._auth if event['event']['owner'] == 'authorization' else self._execution._authority
            owner.schemas.check(event['event']['event'])
        else:
            need(set(event['event']) == {'kind', 'id', 'application'} and
                 type(event['event']['id']) is str and type(event['event']['application']) is str, 'audit-shape')
        key, payload = event_identity(event), event_digest(event)
        prior = self._replays.get(key)
        if prior is not None:
            need(prior['payload'] == payload, 'idempotency-conflict')
            return dict(NO_GRANTS, historical_replay=True, historical_result=prior['result'])
        if event['kind'] == 'transition': result = self._source(event)
        elif event['kind'] == 'publication': result = self._incoming(event['envelope'])
        else: result = self._execution.apply(event['event'])
        result = dict(result, **{k: result.get(k, default) for k, default in NO_GRANTS.items()})
        if result.get('historical_replay'): return copy.deepcopy(result)
        need(len(self._history) < 64 and self._bytes + size <= 16 * 1024 * 1024, 'history-limit')
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._replays[key] = dict(payload=payload, result=copy.deepcopy(result))
        return copy.deepcopy(result)

    def apply(self, event, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook')
        self._integrity(); staged = clone(self); before = len(self._history)
        result = staged._accept(event)
        if len(staged._history) == before: return copy.deepcopy(result)
        if fail_at == 'before_commit': raise p.SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        self._execution._authority._auth.owner = self._execution._authority
        # A verified prior state plus this fully validated atomic owner step
        # establishes the next exact typed state. Restoration and any divergence
        # still require complete independent history reconstruction.
        self._verification = copy.deepcopy(dict(state=self._state(), bootstrap=self._bootstrap))
        if fail_at == 'after_commit': raise p.SimulatedCrash(True)
        return copy.deepcopy(result)

    def _view(self, runid):
        need(runid in self._anchors, 'observation-run-profile')
        refs = self._stream_refs(runid); anchor = self._anchors[runid]
        snapshot = c.record('snapshot', 'ct61:' + c.digest([self._publication.config_digest, runid]),
            dict(refs, lineage=anchor['payload']['lineage'], sequence='0', last_event=None, sources=[anchor['ref']]))
        rows = [copy.deepcopy(r) for r in self._database['records'] if r['ref']['kind'] in c.NATIVE]
        rows += copy.deepcopy(self._projection['records']) + copy.deepcopy(self._events[runid]) + [snapshot]
        current = [r for r in self._database['current'] if r['kind'] in c.NATIVE] + self._projection['current'] + [snapshot['ref']]
        request = dict(operation='reconnect', actor=c.record('actor', 'ct61:' + c.digest(self._bootstrap['execution']['actor']),
            self._bootstrap['execution']['actor'])['ref'], purpose='observe execution', snapshot=snapshot['ref'],
            events=[r['ref'] for r in self._events[runid]], cursor=dict(stream=refs['stream'], sequence='0', event=None))
        return copy.deepcopy(dict(database=dict(records=rows, current=current), request=request))

    def view(self, runid='root'):
        self._integrity(); return self._view(runid)

    def _cut(self, runid):
        routeid = route(dict(kind='run', id=runid)); watermark = self._publication.watermark(routeid)
        source = self._execution._machine.snapshot()['current']['run:' + runid]
        ref = self._projection['execution_map'][c.key(source)]
        projection = next(row for row in self._projection['records'] if row['ref'] == ref)
        dependency = projection['payload']['workorder']
        baseline = self._baseline_sources.get(c.key(dependency))
        if baseline is not None:
            need(baseline == dependency, 'causal-source-baseline')
            causal = dict(source=dependency, baseline=True)
        else:
            matches = [row for row in self._published.values() if row['material']['native']['ref'] == dependency]
            need(len(matches) == 1, 'causal-source-publication')
            row = matches[0]
            causal = dict(source=dependency, baseline=False, entry=row['entry'], sequence=row['sequence'],
                receipt=self._publication._finals.get(c.key(row['entry'])), watermark=self._publication.watermark(row['route']))
        return dict(config=self._publication.config_digest, route=routeid, watermark=watermark,
            receipt=self._receipts.get(routeid), source=source, dependency=causal,
            sequence=self._publication._sequences[routeid], events=[r['ref'] for r in self._events[runid]])

    def reconnect(self, envelope, runid='root'):
        self._integrity(); expected = self._view(runid); cut = self._cut(runid)
        schemas = c.Schemas(); schemas.check(envelope)
        native = c.Database(envelope['database'], schemas)
        q = envelope['request']; wanted = expected['request']
        need({k: q[k] for k in q if k != 'cursor'} == {k: wanted[k] for k in wanted if k != 'cursor'}, 'observation-request-binding')
        for row in expected['database']['records']:
            need(native.resolve(row['ref']) == row['payload'], 'observation-source-bytes')
        need(native.current == c.Database(expected['database'], c.Schemas()).current or
             all(native.current.get(c.slot(ref)) == ref for ref in expected['database']['current']), 'observation-source-current')
        need(bind_reconnect(envelope, self, runid) == envelope, 'observation-cut-proof')
        for ref, (role, issuer) in zip(envelope['proofs'], c.roles(q)):
            matches = [r for r in native.data['current'] if r['kind'] == 'predicate' and
                       (lambda body: (body['role'], body['issuer'], body['request_digest']) ==
                        (role, issuer, c.digest(q)))(native.resolve(r))]
            need(matches == [ref], 'observation-predicate-conflict')
        result = c.validate(envelope)
        # Authorization and all native predicates precede even a gap response.
        if cut['sequence'] != len(self._events[runid]):
            return dict(NO_GRANTS, disposition='unresolved', reason='publication-gap', sources=None)
        if cut['sequence']:
            need(cut['receipt'] is not None and cut['watermark'] is not None, 'observation-receipt-required')
            receipt = self._publication.resolve(cut['receipt'], 'inbox-receipt')
            mark = self._publication.resolve(cut['watermark'], 'source-watermark')
            need(receipt['watermark'] == cut['watermark'] and mark['sequence'] == cut['sequence'], 'observation-current-cut')
        dependency = cut['dependency']
        if not dependency['baseline']:
            if dependency['receipt'] is None or dependency['watermark'] is None:
                return dict(NO_GRANTS, disposition='unresolved', reason='causal-source-delivery-gap', sources=None)
            receipt = self._publication.resolve(dependency['receipt'], 'inbox-receipt')
            mark = self._publication.resolve(dependency['watermark'], 'source-watermark')
            need(receipt['entry'] == dependency['entry'] and mark['sequence'] >= dependency['sequence'], 'causal-source-delivery-cut')
        current = self._projection['execution_map'][c.key(cut['source'])]
        need(result['observation'] == 'converged-from-snapshot' and result['sources'] == [current], 'observation-current-source')
        result = dict(result, **NO_GRANTS)
        result.update(disposition='observed', fixture_observation_current=True)
        return result


def bind_reconnect(envelope, model, runid='root'):
    result = copy.deepcopy(envelope); db = c.Database(result['database'], c.Schemas()); refs, rows = [], []
    cut = model._cut(runid)
    for ref, (role, _) in zip(result['proofs'], c.roles(result['request'])):
        body = db.resolve(ref, 'predicate'); body['upstream'] = copy.deepcopy(refs)
        identity = 'ct61:' + c.digest([role, cut, body['request_digest']]) if role in ('projection', 'stream-reconciliation') else ref['id']
        row = c.record('predicate', identity, body, ref['revision']); rows.append(row); refs.append(row['ref'])
    old = set(map(c.key, result['proofs']))
    result['database']['records'] = [r for r in result['database']['records'] if c.key(r['ref']) not in old] + rows
    result['database']['current'] = [r for r in result['database']['current'] if c.key(r) not in old] + refs
    result['proofs'] = refs
    return result


def check_source():
    for name, sha in UPSTREAM.items(): launcher.checked(ROOT.parent / name, sha)
    h.check_source(); p.check_source(); c.check_source()
    return dict(architecture=launcher.REVISION, max_slots=8, existing_slots_only=True, full_contract=False, platform_gate=False)


if __name__ == '__main__':
    import argparse, unittest
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source()
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_publication_consumption.py')
    need(suite.countTestCases() > 0, 'fixtures-missing')
    result = unittest.TextTestRunner().run(suite)
    if not result.wasSuccessful(): raise SystemExit(1)
    print(json.dumps(check_source(), sort_keys=True))
