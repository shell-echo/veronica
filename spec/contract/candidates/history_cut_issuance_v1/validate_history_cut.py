#!/usr/bin/env python3
"""Finite BP01 History issuer and current original CT59/60 source consumer."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT93 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

k = launcher.native('context_guard_v1', 'validate_context_guard.py')
p = launcher.native('execution_result_consumption_v1', 'validate_result_consumption.py')
c, v, need = k.c, k.g.v, p.need
ERRORS = tuple(dict.fromkeys((*k.ERRORS, *p.Rejection)))
SimulatedCrash = p.s.SimulatedCrash
ROOT = Path(__file__).resolve().parent
MAX_STATE = 8 * 1024 * 1024
MAX_EVENTS, MAX_TOTAL = 64, 16 * 1024 * 1024
NO_GRANTS = dict(k.NO_GRANTS, contract_issued=False, fixture_history_issued=False)


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_history_cut.py')}
    return dict(revision='ct93-unissued-history-cut-issuance-v1', digest=c.digest(hashes),
                native_inputs=c.digest(launcher.pins.FILES))


def identity(value):
    need(type(value) is str and 0 < len(value) <= 128, 'idempotency-shape')
    c.common.identity_parts(['ct93.identity', 'value', value])
    return value


def _producer(producer, scope, actor):
    p.bounded(producer)
    p.bounded(scope); p.bounded(actor)
    need(type(producer) is dict and set(producer) == {'seed', 'append'}, 'producer-shape')
    need(type(scope) is dict and scope.get('kind') == 'principal' and
         type(actor) is dict and actor.get('kind') == 'tenant_principal', 'principal-profile')
    seed, event = producer['seed'], producer['append']
    schemas = v.Schemas()
    db = v.Database(seed, schemas)
    rows = db.data['records']
    need(sorted(r['ref']['kind'] for r in rows) == ['branch', 'conversation', 'source'], 'empty-seed-profile')
    need(len(db.data['current']) == 3 and {c.key(r) for r in db.data['current']} ==
         {c.key(r['ref']) for r in rows}, 'seed-current')
    source, conversation, branch = [next(r for r in rows if r['ref']['kind'] == kind)
                                     for kind in ('source', 'conversation', 'branch')]
    body = branch['payload']
    lineage = k.g.lineage(scope)
    need(body['turns'] == [] and body['parent'] is None and body['predecessor'] is None
         and body['decision'] is None, 'empty-native-branch')
    need(body['lineage'] == conversation['payload']['lineage'] == lineage, 'producer-lineage')
    schemas.check(event)
    q = event['request']
    need(q['operation'] == 'conversation.append', 'native-append-required')
    need((q['actor'], q['lineage'], q['conversation'], q['branch']) ==
         (k.g.project_ref('actor', actor), lineage, conversation['ref'], branch['ref']), 'producer-binding')
    need(len(q['messages']) == 1 and q['messages'][0]['content'] == source['ref'], 'single-source-message')
    # A supplied History or seeded successor cannot participate in the issuer.
    material = event['database']['records']
    need([r for r in material if r['ref']['kind'] in v.OWNED] ==
         [r for r in rows if r['ref']['kind'] in v.OWNED], 'producer-owned-inputs')
    need([r for r in material if r['ref']['kind'] == 'source'] == [source], 'producer-source-inputs')
    owner = v.Model(seed, schemas)
    result = owner.apply(event)
    need(result['disposition'] == 'applied' and
         [r['ref']['kind'] for r in result['records']] == ['message', 'turn', 'branch'], 'native-append-applied')
    # Use the actual native output and original source, never a caller projection.
    current = result['source']
    native = v.Database(dict(records=rows + result['records'],
                            current=[source['ref'], conversation['ref'], current] +
                            [r['ref'] for r in result['records'] if r['ref']['kind'] != 'branch']), schemas)
    turns, messages = v.branch_history(native, current)
    need(len(turns) == len(messages) == 1, 'whole-single-turn')
    cut = p.journal_digest(producer)
    name = c.digest(['ct93.history-id.v1', scope, actor, current, cut])
    row = c.record('history', name, dict(lineage=lineage, conversation=conversation['ref']['id'],
                                       branch=current, turns=turns, messages=messages))
    proposal = dict(history=row, producer_cut=cut, append_result=result)
    p.bounded(proposal)
    return owner, proposal


def prepare_history(producer, scope, actor):
    """Detached proposal only: preparation does not commit an issuance or grant."""
    return copy.deepcopy(_producer(producer, scope, actor)[1])


class Model:
    """Complete bounded plain inputs/journal; original owners are reconstructed."""
    def __init__(self, producer, consumer, inputs, history=()):
        producer_size = p.bounded(producer)
        need(type(producer) is dict and set(producer) == {'seed', 'append'}, 'producer-shape')
        need(type(consumer) is dict and set(consumer) == {'governance', 'safety'}, 'consumer-shape')
        governance_size = p.bounded(consumer['governance'], MAX_STATE)
        safety_size = p.bounded(consumer['safety'], MAX_STATE)
        p.bounded(inputs)
        need(type(inputs) is dict and set(inputs) == {'scope', 'actor'}, 'inputs-shape')
        gov = consumer['governance']
        need(type(gov) is dict and gov.get('seed') == producer.get('seed'), 'consumer-original-seed')
        need((gov.get('scope'), gov.get('actor')) == (inputs['scope'], inputs['actor']), 'consumer-profile')
        need(type(gov.get('history', [])) in (list, tuple) and
             all(type(e) is dict and e.get('kind') in ('owner', 'observe') for e in gov.get('history', [])),
             'bootstrap-owner-observations-only')
        contract = contract_inputs()
        initial_wrapper = dict(inputs=inputs, contract=contract, history=[], claims={}, issued=None, bytes=0)
        need(producer_size + governance_size + safety_size + p.bounded(initial_wrapper) <= MAX_STATE,
             'state-limit')
        self._producer, self._consumer, self._inputs = copy.deepcopy((producer, consumer, inputs))
        self._contract = contract
        self._history, self._claims, self._issued = [], {}, None
        self._bytes = sum(p.bounded(x, MAX_STATE) for x in
                          (producer, consumer['governance'], consumer['safety'], inputs))
        self._seal()
        self._context()  # Prove original owner construction and complete handoff now.
        need(type(history) in (list, tuple) and len(history) <= MAX_EVENTS, 'history-limit')
        for event in history:
            before = len(self._history)
            self.apply(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')

    def _wrapper(self):
        return dict(inputs=self._inputs, contract=self._contract, history=self._history,
                    claims=self._claims, issued=self._issued, bytes=self._bytes)

    def _segments(self):
        return [self._producer, self._consumer['governance'], self._consumer['safety'], self._wrapper()]

    def _bound(self, segments):
        need(sum(p.bounded(x, MAX_STATE) for x in segments) <= MAX_STATE, 'state-limit')

    def _seal(self):
        segments = self._segments()
        self._bound(segments)
        self._sealed = copy.deepcopy(segments)

    def _integrity(self):
        need(set(self.__dict__) == {'_producer', '_consumer', '_inputs', '_contract', '_history',
             '_claims', '_issued', '_bytes', '_sealed'}, 'state-shape')
        need(type(self._consumer) is dict and set(self._consumer) == {'governance', 'safety'} and
             type(self._sealed) is list and len(self._sealed) == 4, 'state-shape')
        self._bound(self._segments()); self._bound(self._sealed)
        need(p.s.same(self._segments(), self._sealed), 'state-integrity')
        need(self._contract == contract_inputs(), 'contract-input-drift')

    def _context(self):
        self._integrity()
        owner, _ = _producer(self._producer, self._inputs['scope'], self._inputs['actor'])
        native = k.Model(**self._consumer)
        actual = native._governance._bp
        actual.apply(self._producer['append'])
        state = lambda m: {key: value for key, value in m.__dict__.items() if key != 'schemas'}
        p.bounded(state(owner), MAX_STATE, owned=True)
        p.bounded(state(actual), MAX_STATE, owned=True)
        need(p.s.same(state(actual), state(owner)), 'complete-native-handoff')
        for event in self._history:
            if event['kind'] == 'context':
                before = len(native.history())
                native.apply(event['event'])
                need(len(native.history()) == before + 1, 'native-history-replay')
        return native

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(dict(producer=self._producer, consumer=self._consumer, **self._wrapper()))

    def history(self):
        self._integrity()
        return copy.deepcopy(self._history)

    def prepare(self, identity='ct93-issue'):
        self._integrity()
        need(self._issued is None, 'single-issuance')
        proposal = _producer(self._producer, self._inputs['scope'], self._inputs['actor'])[1]
        q = self._producer['append']['request']
        return copy.deepcopy(dict(kind='issue', request=dict(idempotency=globals()['identity'](identity),
            **self._inputs, purpose=q['purpose'], conversation=q['conversation'],
            branch=proposal['append_result']['source'], expected=None)))

    def _key(self, event):
        need(type(event) is dict, 'event-shape')
        if event.get('kind') == 'issue':
            need(set(event) == {'kind', 'request'} and type(event['request']) is dict and
                 set(event['request']) == {'idempotency', 'scope', 'actor', 'purpose', 'conversation', 'branch', 'expected'},
                 'issue-shape')
            return c.digest(['ct93.issue', identity(event['request']['idempotency'])])
        need(event.get('kind') == 'context' and set(event) == {'kind', 'event'}, 'event-shape')
        native = event['event']; k.bounded_event(native)
        if native['kind'] == 'consume':
            return c.digest(['ct93.context.consume', identity(native['idempotency'])])
        nested = native['event'] if native['kind'] == 'governance' else native
        need(type(nested) is dict and (native['kind'] != 'governance' or
             nested.get('kind') in ('owner', 'observe')), 'governance-owner-only')
        need(type(nested.get('envelope')) is dict and
             type(nested['envelope'].get('request')) is dict, 'owner-request-shape')
        q = nested['envelope']['request']
        need(type(q.get('issuer')) is str and 'idempotency' in q, 'owner-request-identity')
        return c.digest(['ct93.context', native['kind'], nested['kind'] if native['kind'] == 'governance' else None,
                         q['issuer'], identity(q['idempotency'])])

    def _source(self, event, proposal):
        need(self._issued is not None, 'committed-issuance-required')
        source = event['source']
        need(type(source) is dict and source.get('kind') == 'consume', 'guarded-source-required')
        envelope = source['envelope']
        v.Schemas().check(envelope)
        q = envelope['request']; original = self._producer['append']['request']
        need(q['operation'] == 'conversation.read' and
             (q['history'], q['branch'], q['conversation'], q['lineage'], q['actor'], q['purpose']) ==
             (proposal['history']['ref'], proposal['append_result']['source'], original['conversation'],
              original['lineage'], original['actor'], original['purpose']), 'issued-source-binding')
        rows = [r for r in envelope['database']['records'] if r['ref'] == proposal['history']['ref']]
        need(rows == [proposal['history']], 'issued-history-bytes')

    def _execute(self, event):
        size = p.bounded(event)
        key = self._key(event)
        old = self._claims.get(key)
        if old is not None:
            need(p.s.same(self._history[old], event), 'idempotency-conflict')
            return dict(NO_GRANTS, historical_replay=True, native=None, history=None)
        need(len(self._history) < MAX_EVENTS and self._bytes + size <= MAX_TOTAL, 'journal-limit')
        proposal = _producer(self._producer, self._inputs['scope'], self._inputs['actor'])[1]
        native_result = None
        if event['kind'] == 'issue':
            need(event == self.prepare(event['request']['idempotency']), 'issuance-request-binding')
            body = dict(issuer='BP01', version='ct93.history-issuance.v1', request=event['request'],
                        history=proposal['history']['ref'], producer_cut=proposal['producer_cut'],
                        append=c.digest(self._producer['append']['request']))
            issuance = c.record('history-cut-issuance', c.digest(['ct93.issuance-id.v1', body]), body)
            intent = dict(issuer='BP01', issuance=issuance['ref'], history=proposal['history']['ref'],
                          transported=False, durable=False)
            publication = c.record('history-publication-intent', c.digest(['ct93.publication-id.v1', intent]), intent)
            self._issued = dict(history=proposal['history'], issuance=issuance,
                                publication_intent=publication, current=issuance['ref'])
            qualified = False
        else:
            native = self._context()
            if event['event']['kind'] == 'consume':
                self._source(event['event'], proposal)
            before = len(native.history())
            native_result = native.apply(event['event'])
            need(not native_result.get('historical_replay') and len(native.history()) == before + 1,
                 'fresh-native-event-required')
            qualified = (event['event']['kind'] == 'consume' and
                         native_result.get('fixture_context_consumable') is True and
                         native_result.get('fixture_source_consumable') is True and
                         native_result.get('source') == proposal['history']['ref'])
        self._claims[key] = len(self._history)
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._seal()
        return copy.deepcopy(dict(NO_GRANTS, native=native_result,
            history=proposal['history']['ref'] if event['kind'] == 'issue' or qualified else None,
            fixture_history_issued=event['kind'] == 'issue', fixture_context_consumable=qualified))

    def apply(self, event, fail_at=None):
        self._integrity(); p.bounded(event)
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-point')
        staged = copy.deepcopy(self)
        result = staged._execute(event)
        if result['historical_replay']:
            return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result


def resolve(bootstrap, inputs):
    need(type(bootstrap) is dict and set(bootstrap) == {'producer', 'consumer', 'inputs', 'history'}, 'bootstrap-shape')
    p.bounded(inputs)
    need(p.s.same(bootstrap['inputs'], inputs), 'resolver-inputs')
    model = Model(**bootstrap)
    need(model._issued is not None, 'committed-issuance-required')
    proposal = _producer(model._producer, inputs['scope'], inputs['actor'])[1]
    report = dict(NO_GRANTS, historical_provenance=True, history=model._issued['history']['ref'],
                  issuance=model._issued['issuance']['ref'], producer_cut=proposal['producer_cut'],
                  unknown_context_assignment=True)
    c.common.canonical_json(report)
    return copy.deepcopy(report)


def check_source():
    launcher.verify_sources(); k.check_source()
    return dict(architecture='veronica-blueprint-kernel-v1-revision-0027', max_messages=1,
                contract_issued=False, parent_context_assignment=False, platform_gate=False)
