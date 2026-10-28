#!/usr/bin/env python3
"""Finite BP01 Context revision, derived from issued History and current consumption."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT94 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

h = launcher.native('history_cut_issuance_v1', 'validate_history_cut.py')
k, p, c, need = h.k, h.p, h.c, h.need
ERRORS, SimulatedCrash = h.ERRORS, h.SimulatedCrash
ROOT = Path(__file__).resolve().parent
MAX_STATE, MAX_EVENTS, MAX_TOTAL = 8 * 1024 * 1024, 64, 16 * 1024 * 1024
NO_GRANTS = dict(h.NO_GRANTS, fixture_context_issued=False)


def contract_inputs():
    files = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
             for name in ('run.py', 'pins.py', 'validate_context_revision.py')}
    return dict(revision='ct94-unissued-context-revision-v1', digest=c.digest(files),
                native_inputs=c.digest(launcher.pins.FILES))


def prepare_context(producer, inputs, assembly):
    """A deterministic proposal, with no issuance/current/read/assignment grant."""
    p.bounded(producer); p.bounded(inputs); p.bounded(assembly)
    need(type(inputs) is dict and set(inputs) == {'scope', 'actor'}, 'inputs-shape')
    need(type(assembly) is dict and set(assembly) == {'attempt', 'precedence', 'target'}, 'assembly-shape')
    proposed = h.prepare_history(producer, inputs['scope'], inputs['actor'])
    # Native branch decisions reference the complete original append proof chain.
    # Preserve it for closure; seed plus successors alone is not the producer cut.
    records = producer['append']['database']['records'] + proposed['append_result']['records'] + [proposed['history']]
    refs = [ref for ref in producer['append']['database']['current'] if ref != producer['append']['request']['branch']]
    refs += [r['ref'] for r in proposed['append_result']['records']] + [proposed['history']['ref']]
    native = dict(records=records, current=refs)
    projected = k.f.project_sources(native, proposed['history']['ref'])
    sources = [r for r in projected['records'] if r['ref']['kind'] == 'source']
    need(len(sources) == 1, 'single-source-profile')
    source = sources[0]
    precedence, target = assembly['precedence'], assembly['target']
    need(type(precedence) is dict and type(target) is dict and
         set(precedence) == set(target) == {'ref', 'payload'}, 'assembly-record-shape')
    need(all(type(row[key]) is dict for row in (precedence, target) for key in ('ref', 'payload')),
         'assembly-record-shape')
    need(precedence['ref'].get('kind') == 'precedence' and target['ref'].get('kind') == 'target', 'assembly-kind')
    need(target['payload'].get('mode') == 'model_consume' and
         target['payload'].get('unit') == 'fixture-token', 'target-profile')
    q = producer['append']['request']
    units = [unit['id'] for unit in source['payload']['units']]
    body = dict(lineage=q['lineage'], actor=q['actor'], purpose=q['purpose'], attempt=assembly['attempt'],
                cut=projected['cut'], precedence=precedence['ref'], target=target['ref'],
                entries=[dict(source=source['ref'], selected=units, omitted=[],
                              measured=str(len(units)), allocated=str(len(units)))], unit='fixture-token')
    identity = c.digest(['ct94.context-id.v1', proposed['history']['ref'], proposed['producer_cut'], inputs, assembly])
    row = c.record('context', identity, body)
    ancestors = [r for r in producer['seed']['records'] if r['ref']['kind'] == 'source']
    rows = ancestors + projected['records'] + [precedence, target, row]
    database = dict(records=rows, current=[r['ref'] for r in rows])
    schemas = c.Schemas()
    schemas.check(assembly['attempt'], 'ref_attempt')
    checked = c.Database(database, schemas)
    c.context(checked, row['ref'])
    result = dict(NO_GRANTS, context=row, database=database, history=proposed['history']['ref'],
                  producer_cut=proposed['producer_cut'], source_cut=projected['cut'])
    c.common.canonical_json(result)
    return copy.deepcopy(result)


def bootstrap_size(source, assembly):
    need(type(source) is dict and set(source) == {'producer', 'consumer', 'inputs', 'history'}, 'source-shape')
    need(type(source['consumer']) is dict and set(source['consumer']) == {'governance', 'safety'}, 'consumer-shape')
    values = [source['producer'], source['consumer']['governance'], source['consumer']['safety'],
              source['inputs'], source['history'], assembly]
    size = sum(p.bounded(value, MAX_STATE) for value in values) + 256
    need(size <= MAX_STATE and type(source['history']) is list, 'bootstrap-limit')
    for event in source['history']:
        need(type(event) is dict and (event.get('kind') != 'context' or
             type(event.get('event')) is dict and event['event'].get('kind') != 'consume'), 'no-consume-backfill')
    return size


class Model:
    """One native History owner and one new Context issuer, no imported owner state."""
    def __init__(self, source, assembly, history=()):
        size = bootstrap_size(source, assembly)
        proposal = prepare_context(source['producer'], source['inputs'], assembly)
        self._source = h.Model(**source)
        need(self._source._issued is not None and
             self._source._issued['history']['ref'] == proposal['history'], 'committed-history-required')
        self._assembly = copy.deepcopy(assembly)
        self._initial = copy.deepcopy(source['history'])
        self._contract = contract_inputs()
        self._history, self._claims, self._issued, self._bytes = [], {}, None, size
        self._seal()
        need(type(history) in (tuple, list) and len(history) <= MAX_EVENTS, 'history-limit')
        for event in history:
            before = len(self._history)
            self.apply(event)
            need(len(self._history) == before + 1, 'duplicate-history-event')

    def _wrapper(self):
        return dict(assembly=self._assembly, initial=self._initial, contract=self._contract,
                    history=self._history, claims=self._claims, issued=self._issued, bytes=self._bytes)

    def _parts(self):
        return self._source._segments() + self._source._sealed + [self._wrapper()]

    def _bound(self, parts):
        need(sum(p.bounded(value, MAX_STATE) for value in parts) <= MAX_STATE, 'state-limit')

    def _seal(self):
        self._source._integrity()
        parts = self._parts(); self._bound(parts)
        self._sealed = copy.deepcopy(parts)

    def _integrity(self):
        need(set(self.__dict__) == {'_source', '_assembly', '_initial', '_contract', '_history',
             '_claims', '_issued', '_bytes', '_sealed'} and type(self._source) is h.Model and
             type(self._sealed) is list and len(self._sealed) == 9, 'state-shape')
        self._source._integrity()
        self._bound(self._parts()); self._bound(self._sealed)
        need(p.s.same(self._parts(), self._sealed), 'state-integrity')
        need(self._contract == contract_inputs(), 'contract-input-drift')

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(dict(source=self._source.snapshot(), **self._wrapper()))

    def history(self):
        self._integrity()
        return copy.deepcopy(self._history)

    def _proposal(self):
        return prepare_context(self._source._producer, self._source._inputs, self._assembly)

    def _check(self, event):
        k.bounded_event(event)
        need(event['kind'] == 'consume', 'context-consume-required')
        proposal = self._proposal()
        envelope = event['context']
        c.Schemas().check(envelope)
        need(envelope['request']['subject'] == proposal['context']['ref'], 'issued-context-subject')
        rows = [r for r in envelope['database']['records'] if r['ref']['kind'] != 'predicate']
        current = [r for r in envelope['database']['current'] if r['kind'] != 'predicate']
        need(p.s.same(rows, proposal['database']['records']) and
             p.s.same(current, proposal['database']['current']), 'exact-context-database')
        return proposal

    def prepare(self, event, identity='ct94-issue'):
        self._integrity(); p.bounded(event)
        need(self._issued is None, 'single-context-issue')
        proposal = self._check(event)
        q = self._source._producer['append']['request']
        request = dict(idempotency=h.identity(identity), scope=self._source._inputs['scope'],
                       actor=self._source._inputs['actor'], purpose=q['purpose'], attempt=self._assembly['attempt'],
                       history=proposal['history'], history_issuance=self._source._issued['issuance']['ref'],
                       context=proposal['context']['ref'], expected=None, consume=p.journal_digest(event))
        result = dict(kind='issue', request=request, event=event)
        p.bounded(result)
        return copy.deepcopy(result)

    def _basis(self):
        self._source._integrity()
        components = dict(producer=self._source._producer, governance=self._source._consumer['governance'],
                          safety=self._source._consumer['safety'], inputs=self._source._inputs,
                          history=self._source._history)
        cuts = {name: p.journal_digest(value) for name, value in components.items()}
        return dict(components=cuts, root=c.digest(['ct94.source-basis.v1', cuts]))

    def _key(self, event):
        need(type(event) is dict and event.get('kind') in ('issue', 'consume', 'source'), 'event-shape')
        if event['kind'] == 'issue':
            need(set(event) == {'kind', 'request', 'event'} and type(event['request']) is dict and
                 type(event['request'].get('idempotency')) is str, 'issue-shape')
            return c.digest(['ct94.issue', h.identity(event['request']['idempotency'])])
        need(set(event) == {'kind', 'event'}, 'event-shape')
        native = event['event']; k.bounded_event(native)
        if event['kind'] == 'consume':
            need(native['kind'] == 'consume', 'context-consume-required')
        else:
            need(native['kind'] != 'consume', 'owner-observations-only')
        return c.digest(['ct94.' + event['kind'], self._source._key(dict(kind='context', event=native))])

    def _execute(self, event):
        size = p.bounded(event); key = self._key(event)
        previous = self._claims.get(key)
        if previous is not None:
            need(p.s.same(self._history[previous], event), 'idempotency-conflict')
            return dict(NO_GRANTS, historical_replay=True, source_result=None, context=None)
        need(len(self._history) < MAX_EVENTS and self._bytes + size <= MAX_TOTAL, 'journal-limit')
        kind = event['kind']; proposal = None
        if kind == 'issue':
            need(event == self.prepare(event['event'], event['request']['idempotency']), 'issue-request-binding')
            proposal = self._check(event['event'])
        elif kind == 'consume':
            need(self._issued is not None, 'committed-context-required')
            proposal = self._check(event['event'])
        result = self._source.apply(dict(kind='context', event=event['event']))
        if result['historical_replay']:
            return dict(NO_GRANTS, historical_replay=True, source_result=None, context=None)
        qualified = (proposal is not None and result.get('fixture_context_consumable') is True and
                     result['history'] == proposal['history'] and
                     result['native']['context'] == proposal['context']['ref'])
        issued = kind == 'issue' and qualified
        if issued:
            body = dict(issuer='BP01', version='ct94.context-issuance.v1', request=event['request'],
                        context=proposal['context']['ref'], history=proposal['history'],
                        history_issuance=self._source._issued['issuance']['ref'],
                        producer_cut=proposal['producer_cut'], source_cut=proposal['source_cut'],
                        source_basis=self._basis(), consume=p.journal_digest(event['event']))
            issuance = c.record('context-revision-issuance', c.digest(['ct94.issuance-id.v1', body]), body)
            intent = dict(issuer='BP01', issuance=issuance['ref'], context=proposal['context']['ref'],
                          transported=False, durable=False)
            publication = c.record('context-publication-intent', c.digest(['ct94.intent-id.v1', intent]), intent)
            self._issued = dict(context=proposal['context'], issuance=issuance,
                                publication_intent=publication, current=proposal['context']['ref'])
        self._claims[key] = len(self._history)
        self._history.append(copy.deepcopy(event)); self._bytes += size
        self._seal()
        return copy.deepcopy(dict(NO_GRANTS, source_result=result,
            context=proposal['context']['ref'] if qualified else None,
            fixture_context_issued=issued, fixture_context_consumable=qualified))

    def apply(self, event, fail_at=None):
        self._integrity(); p.bounded(event)
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-point')
        staged = copy.deepcopy(self)
        result = staged._execute(event)
        if result['historical_replay']: return result
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result


def resolve(source, assembly, history):
    model = Model(source, assembly, history)
    need(model._issued is not None, 'committed-context-required')
    issued = model._issued
    report = dict(NO_GRANTS, historical_provenance=True, context=issued['context']['ref'],
                  issuance=issued['issuance']['ref'], history=issued['issuance']['payload']['history'],
                  history_issuance=issued['issuance']['payload']['history_issuance'],
                  source_basis=issued['issuance']['payload']['source_basis'], unknown_parent_assignment=True)
    c.common.canonical_json(report)
    return copy.deepcopy(report)


def check_source():
    launcher.verify_sources(); h.check_source()
    return dict(architecture='veronica-blueprint-kernel-v1-revision-0027', context_revisions=1,
                parent_assignment=False, contract_issued=False, platform_gate=False)
