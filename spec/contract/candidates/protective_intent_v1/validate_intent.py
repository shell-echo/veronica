#!/usr/bin/env python3
"""One protective intent owner: native publication journal and reauthorized progress."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT103 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

v = launcher.native('parent_revocation_suspension_v1', 'validate_suspension.py')
p = launcher.publication()
b, c, need, same = v.p, p.c, v.need, v.same
ERRORS = tuple(dict.fromkeys((*v.ERRORS, p.Rejection, c.Rejection)))
SimulatedCrash = v.SimulatedCrash
NO_GRANTS = dict(v.NO_GRANTS, **{k: val for k, val in p.NO_GRANTS.items() if k not in v.NO_GRANTS})
ROOT = Path(__file__).resolve().parent
VERSION = 'ct103.protective-intent.v1'
URN = 'urn:veronica:ct103:unissued:protective-progress'
PROGRESS = 'protective-suspension-progress'
SOURCE, DESTINATION = 'BP01-Execution', 'BP01-ClientProjection'
MAX_STATE = 16 * 1024 * 1024
FIELDS = {'_source', '_material', '_mapping', '_final', '_publication', '_presentation', '_inputs', '_sealed'}


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_intent.py')}
    return dict(revision='ct103-unissued-protective-intent-v1', digest=c.digest(files),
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
    need(type(source) is dict and set(source) == {'source', 'inputs', 'history'}, 'intent-source-bootstrap')
    return v.source_parts(source['source']) + [source['inputs'], source['history']]

def bound(parts):
    need(type(parts) is list and len(parts) == 19, 'intent-state-segments')
    need(sum(b.bounded(part, MAX_STATE, owned=True) for part in parts) <= MAX_STATE, 'intent-state-limit')

def route(reference):
    return 'ct103.route:' + c.digest([reference['kind'], reference['id']])

def material(source, config, history):
    parts = source_parts(source)
    need(sum(b.bounded(x, MAX_STATE) for x in parts) <= MAX_STATE, 'intent-source-limit')
    need(type(source['history']) is list and len(source['history']) == 1, 'intent-single-protection-event')
    publication = p.Model(copy.deepcopy(config))
    parent = source['source']['parent']['source']; resource = source['source']['resource']
    need(type(parent) is dict and type(parent.get('config')) is dict and
         {'scope', 'actor'} <= set(parent['config']) and
         type(resource) is dict and type(resource.get('config')) is dict and
         'lineage' in resource['config'], 'intent-source-profile')
    cfg = parent['config']
    # Raw equality can reject a mismatch; only the complete replay below authenticates source.
    need(same([config['scope'], config['actor'], config['lineage']],
              [cfg['scope'], cfg['actor'], resource['config']['lineage']]), 'intent-scope-actor')
    need(config['streams'] == p.ordered([dict(id='execution', owner=SOURCE), dict(id='projection', owner=DESTINATION)]),
         'intent-streams')
    need(len(config['routes']) == 1 and
         {key: value for key, value in config['routes'][0].items() if key != 'id'} ==
         dict(source='execution', destination='projection', purpose='publish protective suspension', external_idempotency=None),
         'intent-route')
    for envelope in history:
        publication.schemas.check(envelope)  # Shape rejection only; apply still validates every restored command.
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
    need(config['routes'][0]['id'] == route(ref), 'intent-route')
    result = dict(profile=VERSION, inputs=contract_inputs(), native=row, intent=intent,
                  protection=mapping, source_basis=[b.journal_digest(x) for x in parts])
    b.bounded(result)
    return copy.deepcopy(result), publication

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
        need(type(history) in (list, tuple) and len(history) <= 17, 'intent-history-limit')
        for envelope in history:
            b.bounded(envelope)
        self._material, self._publication = material(source, config, history)
        self._source, self._inputs = copy.deepcopy(source), copy.deepcopy(inputs)
        self._mapping, self._final, self._presentation = None, None, None
        self._seal()
        for envelope in history:
            before = len(self._publication.history()); self.apply(envelope)
            need(len(self._publication.history()) == before + 1, 'duplicate-intent-history')

    def _parts(self):
        native = {key: value for key, value in self._publication.__dict__.items() if key != 'schemas'}
        return source_parts(self._source) + [self._material, self._mapping, self._final, native,
                                           self._presentation, dict(inputs=self._inputs)]

    def _seal(self):
        self._publication._integrity(); parts = self._parts(); bound(parts); self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == FIELDS and type(self._publication) is p.Model, 'intent-state-shape')
        parts = self._parts(); bound(parts); bound(self._sealed)
        need(same(parts, self._sealed), 'intent-state-integrity')
        need(same(self._inputs, contract_inputs()) and same(self._source['inputs'], v.contract_inputs()), 'intent-input-drift')
        self._publication._integrity()

    def snapshot(self):
        self._integrity(); return copy.deepcopy(self._parts())

    def bootstrap(self):
        self._integrity()
        return copy.deepcopy(dict(source=self._source, config=self._publication.config,
                                 inputs=self._inputs, history=self._publication.history()))

    def history(self):
        self._integrity(); return self._publication.history()

    def knowledge(self):
        self._integrity(); entry = self._mapping['outbox'] if self._mapping is not None else None
        kinds = ('publication-attempt', 'publication-receipt', 'inbox-attempt')
        refs = {kind: [row['ref'] for row in self._publication.records()
                      if row['ref']['kind'] == kind and row['payload']['entry'] == entry] for kind in kinds}
        return copy.deepcopy(dict(profile=VERSION, historical_protocol_snapshot=True, mapping=self._mapping,
            publication=self._publication.knowledge(entry) if entry else None,
            publication_attempts=refs[kinds[0]], publication_receipts=refs[kinds[1]], inbox_attempts=refs[kinds[2]],
            final=self._final, source_bundle=None, client_observation=None, grants=NO_GRANTS))

    def _prefix(self):
        prefix = []
        for envelope in self._publication.history():
            if envelope['request']['operation'] in ('receive', 'consume'): break
            prefix.append(envelope)
        return prefix

    def _plan(self):
        need(self._mapping is not None, 'intent-mapping-required')
        out = self._publication.resolve(self._mapping['outbox'], 'outbox')
        value = dict(profile=VERSION, inputs=self._inputs, material=self._material, mapping=self._mapping,
                     outbox=out, source_basis=[b.journal_digest(x) for x in source_parts(self._source)],
                     publication_prefix_digest=b.journal_digest(self._prefix()))
        b.bounded(value)
        return dict(expected=None, value=b.journal_digest(value), forward=None)

    def prepare(self, operation='commit'):
        self._integrity(); need(operation in ('commit', 'consume'), 'intent-preparation')
        if operation == 'consume': return copy.deepcopy(self._plan())
        return self._request()

    def _request(self):
        return dict(operation='commit', issuer=SOURCE, stream='execution', route=route(self._material['native']['ref']),
                    expected=None, value=b.journal_digest(self._material),
                    content_hex=p.common.canonical_json(payload(self._material)).hex(),
                    idempotency='ct103.intent:' + b.journal_digest([VERSION, self._material]))

    def _accept(self, envelope):
        self._publication.schemas.check(envelope); q = envelope['request']; op = q['operation']
        need(op in ('commit', 'publish', 'ack', 'receive', 'consume'), 'intent-operation')
        journal = self._publication.history()
        previous = [item for item in journal if (item['request']['issuer'], item['request']['idempotency']) ==
                    (q['issuer'], q['idempotency'])]
        if previous:
            need(len(previous) == 1 and same(previous[0], envelope), 'intent-idempotency-conflict')
            return dict(historical_replay=True, native=None, grants=copy.deepcopy(NO_GRANTS))
        writer = SOURCE if op == 'commit' else p.PUBLICATION if op in ('publish', 'ack') else p.INBOX if op == 'receive' else DESTINATION
        need(q['issuer'] == writer, 'intent-writer')
        incoming = [item for item in journal if item['request']['operation'] in ('receive', 'consume')]
        if op == 'commit':
            need(self._mapping is None and not journal, 'intent-already-mapped')
            need(all(q[key] == value for key, value in self._request().items()), 'intent-source-binding')
            entry = None
        else:
            need(self._mapping is not None, 'intent-mapping-required')
            if op in ('publish', 'ack'):
                if op == 'publish': need(not incoming, 'intent-publication-prefix-frozen')
                need(sum(item['request']['operation'] in ('publish', 'ack') for item in journal) < 8,
                     'intent-publication-limit')
            else:
                records = self._publication.records()
                need(all(any(row['ref']['kind'] == kind and row['payload']['entry'] == self._mapping['outbox']
                             for row in records) for kind in ('publication-attempt', 'publication-receipt')),
                     'intent-publication-receipt-required')
                if op != 'consume' or self._final is None:
                    need(len(incoming) < 8, 'intent-inbox-limit')
            entry = q['entry'] if op in ('publish', 'receive') else self._publication.resolve(
                q['attempt'], 'publication-attempt' if op == 'ack' else 'inbox-attempt')['entry']
            need(entry == self._mapping['outbox'], 'intent-entry-binding')
            if op == 'consume': need(all(q[key] == value for key, value in self._plan().items()), 'intent-consumer-plan')
        historical = op == 'consume' and self._final is not None
        native = self._publication.apply(copy.deepcopy(envelope))
        need(len(self._publication.history()) == len(journal) + 1, 'intent-fresh-native-event')
        if historical:
            need(native.get('historical') is True and
                 (native['receipt'], native['state'], native['outbox']) ==
                 (self._final['receipt'], self._final['state'], None), 'intent-historical-final')
            return copy.deepcopy(dict(historical_replay=True, native=native, grants=NO_GRANTS))
        if op == 'commit':
            state, entry = native['state'], native['outbox']
            body = self._publication.resolve(state, 'owner-state'); out = self._publication.resolve(entry, 'outbox')
            expected = self._request()
            need(self._publication.head('execution') == state and body['value'] == expected['value'] and
                 body['previous'] is None and out['source_fact'] == state and out['source_transaction'] == body['transaction'] and
                 out['sequence'] == 1 and out['content_hex'] == expected['content_hex'] and
                 out['idempotency'] == expected['idempotency'] and (out['source'], out['destination'], out['route'], out['purpose']) ==
                 ('execution', 'projection', expected['route'], 'publish protective suspension'), 'intent-atomic-outbox')
            self._mapping = copy.deepcopy(dict(profile=VERSION, source=self._material['native']['ref'], intent=self._material['intent'],
                protection=self._material['protection']['proof'], state=state, outbox=entry, transaction=body['transaction'],
                value=expected['value'], payload_digest=out['payload_digest'], byte_length=out['byte_length']))
        elif op in ('publish', 'ack'):
            ref = native['attempt'] if op == 'publish' else native['receipt']
            row = self._publication.resolve(ref, 'publication-attempt' if op == 'publish' else 'publication-receipt')
            need(row['entry'] == entry, 'intent-publication-binding')
        elif op == 'consume':
            receipt = self._publication.resolve(native['receipt'], 'inbox-receipt')
            state = self._publication.resolve(native['state'], 'owner-state')
            mark = self._publication.resolve(native['watermark'], 'source-watermark')
            out = self._publication.resolve(entry, 'outbox')
            need((receipt['entry'], receipt['attempt'], receipt['successor'], receipt['watermark'], receipt['outbox']) ==
                 (entry, q['attempt'], native['state'], native['watermark'], None) and native['outbox'] is None and
                 self._publication.head('projection') == native['state'] and
                 self._publication.watermark(out['route']) == native['watermark'] and
                 self._publication._finals[c.key(entry)] == native['receipt'] and state['previous'] is None and
                 state['cause'] == entry and state['value'] == self._plan()['value'] and
                 receipt['transaction'] == state['transaction'] == mark['transaction'] and
                 (mark['entry'], mark['successor'], mark['sequence'], mark['ordering_key'], mark['route'], mark['previous']) ==
                 (entry, native['state'], out['sequence'], out['ordering_key'], out['route'], None), 'intent-atomic-final')
            self._final = copy.deepcopy(dict(entry=entry, receipt=native['receipt'], state=native['state'],
                watermark=native['watermark'], transaction=receipt['transaction'], value=state['value']))
        if self._final is not None: self._presentation = self._present()
        self._seal()
        return copy.deepcopy(dict(historical_replay=False, native=native, grants=NO_GRANTS))

    def apply(self, envelope, fail_at=None):
        self._integrity(); b.bounded(envelope)
        need(fail_at in (None, 'before_commit', 'after_commit'), 'intent-fault-point')
        staged = clone(self); result = staged._accept(copy.deepcopy(envelope))
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result

    def view(self):
        self._integrity(); need(self._final is not None, 'progress-final-required')
        return copy.deepcopy(self._presentation)


    def _present(self):
        row = self._material['native']; fact = row['payload']['fact']
        need(row['ref'] == self._mapping['source'] and row['ref']['kind'] == 'run' and
             fact['phase'] == 'suspending' and fact['outcome'] is None and fact['ownership'] is not None and
             type(fact['lineage']) is list and len(fact['lineage']) == 4, 'progress-native-parent')
        payload = dict(lineage=dict(zip(('business', 'client', 'tenant', 'principal'), fact['lineage'])),
            source=row['ref'], phase=fact['phase'], outcome=fact['outcome'], ownership=fact['ownership'],
            payload_digest=b.journal_digest(row), payload_bytes=len(c.common.canonical_json(row)),
            transaction=row['payload']['idempotency'])
        progress = c.record(PROGRESS, 'ct103/run/' + row['ref']['id'], payload, row['ref']['revision'])
        identity = [VERSION, self._publication.config_digest, self._mapping['outbox'], self._final]
        refs = {kind: c.record(kind, 'ct103:' + c.digest([identity, kind]), dict(profile=VERSION))['ref']
                for kind in ('stream', 'projection', 'retention')}
        out = self._publication.resolve(self._mapping['outbox'], 'outbox')
        mark = self._publication.resolve(self._final['watermark'], 'source-watermark')
        need(out['sequence'] == mark['sequence'] == 1 and self._publication.watermark(out['route']) == self._final['watermark']
             and self._publication.head('projection') == self._final['state'], 'progress-consumed-cut')
        event = c.record('event', 'ct103:' + c.digest(identity),
            dict(refs, sequence='1', previous=None, source=progress['ref']))
        snapshot = c.record('snapshot', 'ct103:' + c.digest([identity, 'snapshot']),
            dict(refs, lineage=payload['lineage'], sequence='1', last_event=event['ref'], sources=[progress['ref']]))
        actor = self._publication.config['actor']
        request = dict(operation='reconnect', actor=c.record('actor', 'ct103:' + c.digest(actor), actor)['ref'],
            purpose='observe consumed protective suspension request', snapshot=snapshot['ref'], events=[],
            cursor=dict(stream=refs['stream'], sequence='0', event=None))
        view = dict(database=dict(records=[progress, event, snapshot], current=[progress['ref'], snapshot['ref']]), request=request)
        Schemas().check(view['database'], 'database'); c.common.canonical_json(view)
        return copy.deepcopy(view)

    def _cut(self):
        need(self._final is not None, 'progress-final-required')
        rows = self._presentation['database']['records']
        return dict(profile=VERSION, inputs_digest=b.journal_digest(self._inputs), mapping=self._mapping, final=self._final,
            source_basis=[b.journal_digest(x) for x in source_parts(self._source)], material_digest=b.journal_digest(self._material),
            native_history_digest=b.journal_digest(self._publication.history()), presentation=[r['ref'] for r in rows])

    def reconnect(self, envelope):
        need(self._final is not None, 'progress-final-required')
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
        identity = 'ct103:' + c.digest([role, cut, body['request_digest']]) if role in ('projection', 'stream-reconciliation') else ref['id']
        row = c.record('predicate', identity, body, ref['revision']); rows.append(row); refs.append(row['ref'])
    old = set(map(c.key, result['proofs']))
    result['database']['records'] = [r for r in result['database']['records'] if c.key(r['ref']) not in old] + rows
    result['database']['current'] = [r for r in result['database']['current'] if c.key(r) not in old] + refs
    result['proofs'] = refs; return result

def resolve(bootstrap, inputs):
    need(type(bootstrap) is dict and set(bootstrap) == {'source', 'config', 'inputs', 'history'}, 'intent-resolve-bootstrap')
    b.bounded(inputs); need(same(inputs, contract_inputs()) and same(inputs, bootstrap['inputs']), 'intent-resolve-inputs')
    return Model(**bootstrap).knowledge()


def check_source():
    launcher.verify_sources(); v.check_source(); p.check_source(); c.check_source()
    return dict(unified_lifecycle=True, minimal_closed_cut_progress_only=True, full_run=False,
                original_run_outbox_atomicity=False, physical_delivery=False, physical_owner_fenced=False,
                suspension_complete=False, contract_issued=False, platform_gate=False)
