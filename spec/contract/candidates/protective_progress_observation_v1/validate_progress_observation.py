#!/usr/bin/env python3
"""Reauthorized minimal progress snapshot over a complete consumed CT101 cut."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT102 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

v = launcher.native('protective_intent_consumption_v1', 'validate_intent_consumption.py')
p, b = v.p, v.b
c, need, same = p.c, v.need, v.same
ERRORS = tuple(dict.fromkeys((*v.ERRORS, c.Rejection)))
ROOT = Path(__file__).resolve().parent
VERSION = 'ct102.protective-progress-observation.v1'
URN = 'urn:veronica:ct102:unissued:protective-progress-observation'
PROGRESS = 'protective-suspension-progress'
MAX_STATE = 16 * 1024 * 1024
NO_GRANTS = v.NO_GRANTS
FIELDS = {'_source', '_material', '_mapping', '_final', '_publication', '_presentation', '_inputs', '_sealed'}


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_progress_observation.py')}
    return dict(revision='ct102-unissued-protective-progress-observation-v1', digest=c.digest(files),
                source=v.contract_inputs(), native_inputs=c.digest(launcher.pins.FILES))


class Schemas:
    """Private reduced progress; original CT07 execution schema stays unchanged."""
    def __init__(self):
        data = copy.deepcopy(c.Schemas().validator.schema); data['$id'] = URN; defs = data['$defs']
        defs['ref_progress'] = copy.deepcopy(defs['ref']); defs['ref_progress']['properties']['kind'] = {'const': PROGRESS}
        defs['ref_run'] = copy.deepcopy(defs['ref']); defs['ref_run']['properties']['kind'] = {'const': 'run'}
        defs['progress'] = dict(type='object', properties=dict(
            lineage={'$ref': '#/$defs/lineage'}, source={'$ref': '#/$defs/ref_run'},
            phase={'const': 'suspending'}, outcome={'type': 'null'}, ownership={'$ref': '#/$defs/counter'},
            payload_digest={'$ref': '#/$defs/digest'},
            payload_bytes={'type': 'integer', 'minimum': 0, 'maximum': 65536},
            transaction={'type': 'string', 'minLength': 1, 'maxLength': 2048}),
            required=['lineage', 'source', 'phase', 'outcome', 'ownership', 'payload_digest', 'payload_bytes', 'transaction'],
            additionalProperties=False)
        defs['event']['properties']['source'] = {'$ref': '#/$defs/ref_progress'}
        defs['snapshot']['properties']['sources']['items'] = {'$ref': '#/$defs/ref_progress'}
        defs['snapshot']['properties']['sources'].update(minItems=1, maxItems=1)
        defs['request'] = {'$ref': '#/$defs/reconnect'}
        defs['record'] = {'oneOf': [dict(type='object', properties=dict(
            ref={'$ref': '#/$defs/' + ref}, payload={'$ref': '#/$defs/' + body}),
            required=['ref', 'payload'], additionalProperties=False)
            for ref, body in [('ref_progress', 'progress'), ('ref_event', 'event'),
                              ('ref_snapshot', 'snapshot'), ('ref_predicate', 'predicate')]]}
        c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(URN, c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)

    def check(self, value, definition='envelope'):
        c.common.json_value(value)
        need(definition in ('envelope', 'database'), 'progress-schema-shape')
        validator = self.validator.evolve(schema={'$ref': URN + '#/$defs/' + definition})
        need(next(validator.iter_errors(value), None) is None, 'progress-schema'); c.labels(value)


class Database(c.Database):
    def closure(self, value):
        ordered, visited, active = [], set(), set()
        def visit(ref):
            key = c.key(ref); need(key not in active, 'reference-cycle')
            if key in visited: return
            visited.add(key); ordered.append(copy.deepcopy(ref))
            if ref['kind'] in (PROGRESS, 'event', 'snapshot', 'predicate'):
                active.add(key)
                for child in c.walk_refs(self.resolve(ref)): visit(child)
                active.remove(key)
        for ref in c.walk_refs(value): visit(ref)
        return ordered


def source_parts(source):
    need(type(source) is dict and set(source) == {'source', 'inputs', 'history'}, 'progress-source-bootstrap')
    return v.source_parts(source['source']) + [source['inputs'], source['history']]


def bound(parts):
    need(type(parts) is list and len(parts) == 26, 'progress-state-segments')
    need(sum(b.bounded(part, MAX_STATE, owned=True) for part in parts) <= MAX_STATE, 'progress-state-limit')


def clone(model):
    staged = object.__new__(Model)
    staged.__dict__ = copy.deepcopy(model.__dict__, {id(model._publication.schemas): model._publication.schemas})
    return staged


class Model:
    def __init__(self, source, inputs):
        b.bounded(inputs); need(same(inputs, contract_inputs()), 'progress-contract-inputs')
        parts = source_parts(source)
        need(sum(b.bounded(part, MAX_STATE) for part in parts) <= MAX_STATE, 'progress-source-limit')
        owner = v.Model(**copy.deepcopy(source))
        need(owner._final is not None, 'progress-final-required')
        self._source, self._inputs = copy.deepcopy(source), copy.deepcopy(inputs)
        self._material, self._mapping, self._final = copy.deepcopy((owner._material, owner._mapping, owner._final))
        self._publication = copy.deepcopy(owner._publication, {id(owner._publication.schemas): owner._publication.schemas})
        self._presentation = self._present(); self._seal()

    def _present(self):
        row = self._material['native']; fact = row['payload']['fact']
        need(row['ref'] == self._mapping['source'] and row['ref']['kind'] == 'run' and
             fact['phase'] == 'suspending' and fact['outcome'] is None and fact['ownership'] is not None and
             type(fact['lineage']) is list and len(fact['lineage']) == 4, 'progress-native-parent')
        payload = dict(lineage=dict(zip(('business', 'client', 'tenant', 'principal'), fact['lineage'])),
            source=row['ref'], phase=fact['phase'], outcome=fact['outcome'], ownership=fact['ownership'],
            payload_digest=b.journal_digest(row), payload_bytes=len(c.common.canonical_json(row)),
            transaction=row['payload']['idempotency'])
        progress = c.record(PROGRESS, 'ct102/run/' + row['ref']['id'], payload, row['ref']['revision'])
        identity = [VERSION, self._publication.config_digest, self._mapping['outbox'], self._final]
        refs = {kind: c.record(kind, 'ct102:' + c.digest([identity, kind]), dict(profile=VERSION))['ref']
                for kind in ('stream', 'projection', 'retention')}
        out = self._publication.resolve(self._mapping['outbox'], 'outbox')
        mark = self._publication.resolve(self._final['watermark'], 'source-watermark')
        need(out['sequence'] == mark['sequence'] == 1 and self._publication.watermark(out['route']) == self._final['watermark']
             and self._publication.head('projection') == self._final['state'], 'progress-consumed-cut')
        event = c.record('event', 'ct102:' + c.digest(identity),
            dict(refs, sequence='1', previous=None, source=progress['ref']))
        snapshot = c.record('snapshot', 'ct102:' + c.digest([identity, 'snapshot']),
            dict(refs, lineage=payload['lineage'], sequence='1', last_event=event['ref'], sources=[progress['ref']]))
        actor = self._publication.config['actor']
        request = dict(operation='reconnect', actor=c.record('actor', 'ct102:' + c.digest(actor), actor)['ref'],
            purpose='observe consumed protective suspension request', snapshot=snapshot['ref'], events=[],
            cursor=dict(stream=refs['stream'], sequence='0', event=None))
        view = dict(database=dict(records=[progress, event, snapshot], current=[progress['ref'], snapshot['ref']]), request=request)
        Schemas().check(view['database'], 'database'); c.common.canonical_json(view)
        return copy.deepcopy(view)

    def _parts(self):
        native = {k: value for k, value in self._publication.__dict__.items() if k != 'schemas'}
        return source_parts(self._source) + [self._material, self._mapping, self._final, native,
                                           self._presentation, dict(inputs=self._inputs)]

    def _seal(self):
        self._publication._integrity(); parts = self._parts(); bound(parts); self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == FIELDS and type(self._publication) is p.Model, 'progress-state-shape')
        parts = self._parts(); bound(parts); bound(self._sealed)
        need(same(parts, self._sealed), 'progress-state-integrity')
        need(same(self._inputs, contract_inputs()) and same(self._source['inputs'], v.contract_inputs()), 'progress-input-drift')
        self._publication._integrity()

    def snapshot(self):
        self._integrity(); return copy.deepcopy(self._parts())

    def bootstrap(self):
        self._integrity(); return copy.deepcopy(dict(source=self._source, inputs=self._inputs))

    def view(self):
        self._integrity(); return copy.deepcopy(self._presentation)

    def _cut(self):
        rows = self._presentation['database']['records']
        return dict(profile=VERSION, inputs_digest=b.journal_digest(self._inputs), mapping=self._mapping, final=self._final,
            source_basis=[b.journal_digest(x) for x in source_parts(self._source)], material_digest=b.journal_digest(self._material),
            native_history_digest=b.journal_digest(self._publication.history()), presentation=[r['ref'] for r in rows])

    def reconnect(self, envelope):
        before = self.snapshot(); schemas = Schemas(); schemas.check(envelope)
        db = Database(envelope['database'], schemas); db.bind(envelope); q = envelope['request']
        wanted = self._presentation['request']
        need({k: value for k, value in q.items() if k != 'cursor'} ==
             {k: value for k, value in wanted.items() if k != 'cursor'}, 'progress-request-binding')
        need([r for r in db.data['records'] if r['ref']['kind'] != 'predicate'] ==
             self._presentation['database']['records'], 'progress-source-bytes')
        need([r for r in db.data['current'] if r['kind'] != 'predicate'] ==
             self._presentation['database']['current'], 'progress-source-current')
        for ref in self._presentation['database']['current']:
            need(db.current.get(c.slot(ref)) == ref, 'progress-source-current')
        need(bind_reconnect(envelope, self) == envelope, 'progress-cut-proof')
        for ref, (role, issuer) in zip(envelope['proofs'], c.roles(q)):
            matches = [r for r in db.data['current'] if r['kind'] == 'predicate' and
                       (lambda body: (body['role'], body['issuer'], body['request_digest']) ==
                        (role, issuer, c.digest(q)))(db.resolve(r))]
            need(matches == [ref], 'progress-predicate-conflict')
        c.proofs(db, q, envelope['proofs'], db.closure(q))
        result = reconcile(db, q)
        need(same(before, self.snapshot()), 'progress-observation-changed')
        rows = self._presentation['database']['records']
        response = dict(profile=VERSION, disposition='observed', observation=result['observation'],
            gap_detected=result['gap_detected'], sources=result['sources'], progress=rows[0], events=[rows[1]], snapshot=rows[2],
            source_bundle=None, full_run=False, grants=NO_GRANTS)
        c.common.canonical_json(response); return copy.deepcopy(response)


def reconcile(db, request):
    snapshot = db.resolve(request['snapshot'], 'snapshot', current=True)
    need(request['events'] == [] and snapshot['sequence'] == '1' and snapshot['last_event'] is not None, 'progress-snapshot-profile')
    source = snapshot['sources'][0]; progress = db.resolve(source, PROGRESS, current=True)
    event = db.resolve(snapshot['last_event'], 'event')
    need((event['stream'], event['sequence'], event['projection'], event['retention'], event['source'], event['previous']) ==
         (snapshot['stream'], snapshot['sequence'], snapshot['projection'], snapshot['retention'], source, None) and
         progress['lineage'] == snapshot['lineage'], 'progress-snapshot-anchor')
    cursor = request['cursor']; need(cursor['stream'] == snapshot['stream'], 'cursor-stream')
    return dict(observation='converged-from-snapshot', sources=[source],
                gap_detected=(cursor['sequence'], cursor['event']) != (snapshot['sequence'], snapshot['last_event']))


def bind_reconnect(envelope, model):
    model._integrity(); Schemas().check(envelope)
    result = copy.deepcopy(envelope); db = Database(result['database'], Schemas())
    refs, rows, cut = [], [], model._cut()
    for ref, (role, _) in zip(result['proofs'], c.roles(result['request'])):
        body = db.resolve(ref, 'predicate'); body['upstream'] = copy.deepcopy(refs)
        identity = 'ct102:' + c.digest([role, cut, body['request_digest']]) if role in ('projection', 'stream-reconciliation') else ref['id']
        row = c.record('predicate', identity, body, ref['revision']); rows.append(row); refs.append(row['ref'])
    old = set(map(c.key, result['proofs']))
    result['database']['records'] = [r for r in result['database']['records'] if c.key(r['ref']) not in old] + rows
    result['database']['current'] = [r for r in result['database']['current'] if c.key(r) not in old] + refs
    result['proofs'] = refs; return result


def resolve(bootstrap, inputs):
    need(type(bootstrap) is dict and set(bootstrap) == {'source', 'inputs'}, 'progress-resolve-bootstrap')
    b.bounded(inputs); need(same(inputs, contract_inputs()) and same(inputs, bootstrap['inputs']), 'progress-resolve-inputs')
    model = Model(**bootstrap)
    return dict(profile=VERSION, historical_source_provenance=True, final=copy.deepcopy(model._final),
                source_bundle=None, client_observation=None, grants=copy.deepcopy(NO_GRANTS))


def check_source():
    launcher.verify_sources(); v.check_source(); c.check_source()
    return dict(minimal_closed_cut_progress_only=True, full_run=False, original_run_outbox_atomicity=False,
                physical_delivery=False, physical_owner_fenced=False, suspension_complete=False,
                contract_issued=False, platform_gate=False)
