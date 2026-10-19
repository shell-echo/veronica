#!/usr/bin/env python3
"""Unissued CT79: distinct WorkOrder progress; no execution or result authority."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT79 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

b = launcher.load_base()
c, p, need, ERRORS = b.c, b.p, b.need, b.ERRORS
ROOT = Path(__file__).resolve().parent
URN = 'urn:veronica:ct79:unissued:workorder-observation'
PROGRESS = 'workorder-progress'


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_workorder_observation.py')}
    return dict(revision='ct79-unissued-workorder-observation-v1', digest=c.digest(hashes),
                parent_files=c.digest(launcher.pins.FILES))


class Schemas:
    """Private reconnect-only profile; original CT07 execution schema is unchanged."""
    def __init__(self):
        data = copy.deepcopy(c.Schemas().validator.schema)
        data['$id'] = URN
        defs = data['$defs']
        defs['ref_progress'] = copy.deepcopy(defs['ref'])
        defs['ref_progress']['properties']['kind'] = {'const': PROGRESS}
        defs['progress'] = dict(type='object', properties=dict(
            lineage={'$ref': '#/$defs/lineage'}, source={'$ref': '#/$defs/ref_workorder'},
            predecessor={'anyOf': [{'$ref': '#/$defs/ref_progress'}, {'type': 'null'}]},
            phase={'enum': ['open', 'closing', 'closed']},
            outcome={'enum': [None, 'succeeded', 'failed', 'cancelled']},
            root={'type': 'string', 'minLength': 1, 'maxLength': 2048},
            payload_digest={'$ref': '#/$defs/digest'},
            payload_bytes={'type': 'integer', 'minimum': 0, 'maximum': 65536},
            transaction={'type': 'string', 'minLength': 1, 'maxLength': 2048}),
            required=['lineage', 'source', 'predecessor', 'phase', 'outcome', 'root',
                      'payload_digest', 'payload_bytes', 'transaction'], additionalProperties=False)
        defs['event']['properties']['source'] = {'$ref': '#/$defs/ref_progress'}
        defs['snapshot']['properties']['sources']['items'] = {'$ref': '#/$defs/ref_progress'}
        defs['snapshot']['properties']['sources'].update(minItems=1, maxItems=1)
        defs['request'] = {'$ref': '#/$defs/reconnect'}
        defs['record'] = {'oneOf': [dict(type='object', properties=dict(
            ref={'$ref': '#/$defs/' + ref}, payload={'$ref': '#/$defs/' + payload}),
            required=['ref', 'payload'], additionalProperties=False)
            for ref, payload in [('ref_progress', 'progress'), ('ref_event', 'event'),
                                 ('ref_snapshot', 'snapshot'), ('ref_predicate', 'predicate')]]}
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(URN, c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)

    def check(self, value, definition='envelope'):
        c.common.json_value(value)
        need(definition in ('envelope', 'database'), 'workorder-schema-shape')
        validator = self.validator.evolve(schema={'$ref': URN + '#/$defs/' + definition})
        need(next(validator.iter_errors(value), None) is None, 'workorder-schema')
        c.labels(value)


class Database(c.Database):
    def closure(self, value):
        ordered, visited, active = [], set(), set()
        def visit(ref):
            key = c.key(ref)
            need(key not in active, 'reference-cycle')
            if key in visited: return
            visited.add(key); ordered.append(copy.deepcopy(ref))
            if ref['kind'] in (PROGRESS, 'event', 'snapshot', 'predicate'):
                active.add(key)
                for child in c.walk_refs(self.resolve(ref)): visit(child)
                active.remove(key)
        for ref in c.walk_refs(value): visit(ref)
        return ordered


def projections(state):
    rows, sources, mapping = [], {}, {}
    for native in state['history']:
        source, payload = native['ref'], native['payload']
        if source['kind'] != 'workorder': continue
        fact = payload['fact']
        previous = payload['predecessor']
        body = dict(lineage=dict(zip(('business', 'client', 'tenant', 'principal'), fact['lineage'])),
            source=source, predecessor=None if previous is None else mapping[c.key(previous)],
            phase=fact['phase'], outcome=fact['outcome'], root=fact['root'],
            payload_digest=c.digest(payload), payload_bytes=len(c.common.canonical_json(payload)),
            transaction=payload['idempotency'])
        row = c.record(PROGRESS, 'ct79/workorder/' + source['id'], body, source['revision'])
        rows.append(row); sources[c.key(source)] = copy.deepcopy(native); mapping[c.key(source)] = row['ref']
    return rows, sources, mapping


class Model(b.Model):
    def __init__(self, execution, database, config, inputs, history=()):
        need(p.same_state(inputs, contract_inputs()), 'workorder-observation-inputs')
        super().__init__(execution, database, config)
        self._observation_inputs = copy.deepcopy(inputs)
        self._bootstrap['inputs'] = copy.deepcopy(inputs)
        self._workorder_records, self._workorder_sources, self._workorder_map = projections(self._execution._machine.snapshot())
        current = self._execution._machine.snapshot()['current']
        source = next(ref for ref in current.values() if ref['kind'] == 'workorder')
        self._workorder_anchor = copy.deepcopy(self._workorder_map[c.key(source)])
        self._workorder_events = []
        need(type(history) in (tuple, list) and len(history) <= 64, 'history-limit')
        for event in history:
            before = len(self._history); self._accept(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')

    def _integrity(self):
        need(self._execution._authority._auth.owner is self._execution._authority, 'execution-owner-link')
        state = self._state()
        if self._verification is not None and p.same_state(state, self._verification['state']) and \
                p.same_state(self._bootstrap, self._verification['bootstrap']): return
        reference = Model(**copy.deepcopy(self._bootstrap))
        for event in self._history: reference._accept(event)
        need(p.same_state(state, reference._state()), 'composition-state-integrity')
        self._verification = copy.deepcopy(dict(state=state, bootstrap=self._bootstrap))

    def _materials(self, event):
        result, materials = super()._materials(event)
        self._workorder_records, self._workorder_sources, self._workorder_map = projections(self._execution._machine.snapshot())
        records = {c.key(row['ref']): row for row in self._workorder_records}
        for material in materials:
            native = material['native']['ref']
            if native['kind'] == 'workorder':
                material['projection'] = copy.deepcopy(records[c.key(self._workorder_map[c.key(native)])])
        return result, materials

    def _workorder_stream(self):
        identity = self._execution._machine.snapshot()['workorder']['id']
        route = b.route(dict(kind='workorder', id=identity))
        refs = {kind: c.record(kind, 'ct79:' + c.digest([self._publication.config_digest, route, kind]),
                              dict(config=self._publication.config_digest, route=route))['ref']
                for kind in ('stream', 'projection', 'retention')}
        return route, refs

    def _next_event(self, entry):
        observed = self._published.get(c.key(entry))
        need(observed is not None and observed['entry'] == entry, 'entry-source-binding')
        if observed['material']['native']['ref']['kind'] != 'workorder': return super()._next_event(entry)
        _, refs = self._workorder_stream()
        return c.record('event', 'ct79:' + c.digest([entry, observed['sequence']]), dict(refs,
            sequence=str(observed['sequence']),
            previous=self._workorder_events[-1]['ref'] if self._workorder_events else None,
            source=observed['material']['projection']['ref']))

    def _incoming(self, envelope):
        q = envelope['request']
        if q['operation'] != 'consume': return super()._incoming(envelope)
        entry = self._publication.resolve(q['attempt'], 'inbox-attempt')['entry']
        observed = self._published.get(c.key(entry))
        need(observed is not None and observed['entry'] == entry, 'entry-source-binding')
        if observed['material']['native']['ref']['kind'] != 'workorder': return super()._incoming(envelope)
        if self._publication._finals.get(c.key(entry)):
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
        self._receipts[observed['route']] = result['receipt']
        self._workorder_events.append(event)
        return dict(result, fixture_projection_applied=True, event=event)

    def _workorder_cut(self):
        route, _ = self._workorder_stream()
        state = self._execution._machine.snapshot()
        source = state['current']['workorder:' + state['workorder']['id']]
        return dict(inputs=self._observation_inputs, config=self._publication.config_digest, route=route,
            source=source, projection=self._workorder_map[c.key(source)],
            sequence=self._publication._sequences[route], receipt=self._receipts.get(route),
            watermark=self._publication.watermark(route), events=[r['ref'] for r in self._workorder_events])

    def _workorder_view(self):
        _, refs = self._workorder_stream()
        anchor = next(r for r in self._workorder_records if r['ref'] == self._workorder_anchor)
        snapshot = c.record('snapshot', 'ct79:' + c.digest([self._publication.config_digest, self._workorder_anchor]),
            dict(refs, lineage=anchor['payload']['lineage'], sequence='0', last_event=None, sources=[anchor['ref']]))
        current = self._workorder_cut()['projection']
        database = dict(records=copy.deepcopy(self._workorder_records + self._workorder_events + [snapshot]),
                        current=[copy.deepcopy(current), snapshot['ref']])
        request = dict(operation='reconnect', actor=c.record('actor', 'ct61:' + c.digest(self._bootstrap['execution']['actor']),
            self._bootstrap['execution']['actor'])['ref'], purpose='observe execution', snapshot=snapshot['ref'],
            events=[r['ref'] for r in self._workorder_events],
            cursor=dict(stream=refs['stream'], sequence='0', event=None))
        Schemas().check(database, 'database')
        return copy.deepcopy(dict(database=database, request=request))

    def workorder_view(self):
        self._integrity(); return self._workorder_view()

    def reconnect_workorder(self, envelope):
        self._integrity(); expected = self._workorder_view(); cut = self._workorder_cut()
        schemas = Schemas(); schemas.check(envelope)
        db = Database(envelope['database'], schemas); db.bind(envelope)
        q, wanted = envelope['request'], expected['request']
        need({k: v for k, v in q.items() if k != 'cursor'} ==
             {k: v for k, v in wanted.items() if k != 'cursor'}, 'workorder-request-binding')
        need([r for r in db.data['records'] if r['ref']['kind'] != 'predicate'] ==
             expected['database']['records'], 'workorder-source-bytes')
        for ref in expected['database']['current']:
            need(db.current.get(c.slot(ref)) == ref, 'workorder-source-current')
        need(bind_reconnect(envelope, self) == envelope, 'workorder-cut-proof')
        for ref, (role, issuer) in zip(envelope['proofs'], c.roles(q)):
            matches = [r for r in db.data['current'] if r['kind'] == 'predicate' and
                       (lambda body: (body['role'], body['issuer'], body['request_digest']) ==
                        (role, issuer, c.digest(q)))(db.resolve(r))]
            need(matches == [ref], 'workorder-predicate-conflict')
        c.proofs(db, q, envelope['proofs'], db.closure(q))
        result = reconcile(db, q)
        if cut['sequence'] != len(self._workorder_events):
            return dict(b.NO_GRANTS, disposition='unresolved', reason='publication-gap', sources=None)
        if cut['sequence']:
            need(cut['receipt'] is not None and cut['watermark'] is not None, 'workorder-receipt-required')
            receipt = self._publication.resolve(cut['receipt'], 'inbox-receipt')
            mark = self._publication.resolve(cut['watermark'], 'source-watermark')
            need(receipt['watermark'] == cut['watermark'] and mark['sequence'] == cut['sequence'], 'workorder-current-cut')
        need(result['sources'] == [cut['projection']], 'workorder-current-source')
        return dict(result, **b.NO_GRANTS, disposition='observed',
                    workorder=copy.deepcopy(self._workorder_sources[c.key(cut['source'])]),
                    fixture_workorder_observation_current=True)


def reconcile(db, request):
    snapshot = db.resolve(request['snapshot'], 'snapshot', current=True)
    source = snapshot['sources'][0]
    cursor = request['cursor']
    need(cursor['stream'] == snapshot['stream'], 'cursor-stream')
    gap = cursor['sequence'] != snapshot['sequence'] or cursor['event'] != snapshot['last_event']
    previous, sequence = snapshot['last_event'], int(snapshot['sequence'])
    for ref in request['events']:
        event = db.resolve(ref, 'event'); progress = db.resolve(event['source'], PROGRESS)
        need((event['stream'], event['projection'], event['retention']) ==
             (snapshot['stream'], snapshot['projection'], snapshot['retention']), 'workorder-event-stream')
        need(event['previous'] == previous and int(event['sequence']) == sequence + 1 and
             progress['predecessor'] == source, 'workorder-event-gap')
        source, previous, sequence = event['source'], ref, sequence + 1
    progress = db.resolve(source, PROGRESS)
    need(progress['lineage'] == snapshot['lineage'] and
         ((progress['phase'] == 'closed') == (progress['outcome'] is not None)), 'workorder-state-binding')
    return dict(sources=[source], observation='converged-from-snapshot', gap_detected=gap)


def bind_reconnect(envelope, model):
    model._integrity()
    result = copy.deepcopy(envelope); db = Database(result['database'], Schemas())
    refs, rows, cut = [], [], model._workorder_cut()
    for ref, (role, _) in zip(result['proofs'], c.roles(result['request'])):
        body = db.resolve(ref, 'predicate'); body['upstream'] = copy.deepcopy(refs)
        identity = 'ct79:' + c.digest([role, cut, body['request_digest']]) if role in ('projection', 'stream-reconciliation') else ref['id']
        row = c.record('predicate', identity, body, ref['revision']); rows.append(row); refs.append(row['ref'])
    old = set(map(c.key, result['proofs']))
    result['database']['records'] = [r for r in result['database']['records'] if c.key(r['ref']) not in old] + rows
    result['database']['current'] = [r for r in result['database']['current'] if c.key(r) not in old] + refs
    result['proofs'] = refs
    return result


def check_source():
    launcher.verify_sources(); b.check_source()
    return dict(workorder_only=True, contract_issued=False, platform_gate=False)
