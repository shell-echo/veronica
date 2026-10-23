#!/usr/bin/env python3
"""Exact post-commit Context completion mapping through the admitted CT30 oracle."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT126 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

b, p = launcher.boundary(), launcher.publication()
c, common, need = b.c, b.common, b.need
ERRORS = tuple(dict.fromkeys((*b.ERRORS, p.Rejection)))
SimulatedCrash = p.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct126.context-completion-publication.v1'
SOURCE = 'BP01-Context'
DESTINATIONS = {'execution': 'BP01-Execution', 'resource': 'BP04-ResourceLifecycle'}
BRIDGE_PREDICATES = ('read', 'handling', 'purpose', 'sharing', 'policy')
NO_GRANTS = dict(p.NO_GRANTS, physical_fenced=False, obligations_completed=False,
                 original_source_outbox_atomic=False, final_inbox=False)
FIELDS = {'_source', '_inputs', '_bridge', '_material', '_publication', '_mappings', '_sealed'}


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_completion.py', 'native_profile.py')}
    return dict(revision='ct126-unissued-context-completion-publication-v1', digest=c.digest(hashes),
                blueprint=b.u.w.v.p.launcher.scope_launcher.REVISION,
                native_inputs=c.digest(launcher.pins.FILES))


def check_source():
    launcher.blueprint_check()
    b.check_source()
    p.check_source()


def source_bytes(source):
    need(type(source) is dict and set(source) == {'source', 'inputs', 'history'}, 'completion-source-shape')
    raw = b.source_bytes(source['source'])
    common.canonical_json(source['inputs'])
    history = source['history']
    need(type(history) in (list, tuple) and 2 <= len(history) <= 5, 'completion-source-history')
    raw['context'] = [common.canonical_json(event) for event in history]
    raw['inputs'] = common.canonical_json(source['inputs'])
    return raw


def basis(source):
    return {name: ([hashlib.sha256(item).hexdigest() for item in value] if type(value) is list
                   else hashlib.sha256(value).hexdigest()) for name, value in source_bytes(source).items()}


def route(completion, destination):
    return 'ct126.route:' + c.digest([VERSION, completion, destination])


def bridge_payload(material, config):
    return dict(issuer='BP03-Authorization', key=material['key'],
                completion=material['completion']['ref'], lineage=material['lineage'],
                actor=material['actor'], source=material['source'], inputs=contract_inputs(),
                transport_config=c.digest(config), current=True, allowed=True,
                predicates={name: True for name in BRIDGE_PREDICATES})


def bridge_id(key):
    return c.digest([VERSION, 'identity-bridge', key])



def check_bridge(material, config, bridge):
    need(type(bridge) is dict and type(bridge.get('ref')) is dict, 'completion-bridge-shape')
    ref = bridge.get('ref', {})
    p.Schemas().check(ref, 'ref')
    need(set(bridge) == {'ref', 'payload'} and ref.get('kind') == 'completion-publication-binding' and
         ref.get('id') == bridge_id(material['key']) and type(ref.get('revision')) is str and
         ref['revision'].isdigit() and int(ref['revision']) >= 1 and
         p.same_state(bridge['payload'], bridge_payload(material, config)) and
         p.same_state(bridge, c.record(ref['kind'], ref['id'], bridge['payload'], ref['revision'])),
         'completion-identity-bridge')

def materialize(source):
    source_bytes(source)  # Original raw budgets before copies/reconstruction.
    owner = b.Model(copy.deepcopy(source['source']), copy.deepcopy(source['inputs']),
                    copy.deepcopy(source['history']))
    owner._integrity()
    consumed = owner.current()
    results = [claim['result'] for claim in owner._claims.values()
               if claim['result']['record']['ref'] == consumed and claim['result'].get('workspace_applied')]
    need(len(results) == 1, 'completion-consumed-required')
    result = results[0]
    row, completion, intent = (result[name] for name in ('record', 'completion', 'publication'))
    facts = owner.facts()
    for record in (row, completion, intent, facts['active'], facts['work'], facts['use'],
                   facts['execution_obligation'], facts['resource_obligation']):
        ref = record['ref']
        need(c.record(ref['kind'], ref['id'], record['payload'], ref['revision']) == record,
             'completion-owned-record')
    cp, assignment = completion['payload'], row['payload']
    native = owner.workspace()
    need(assignment['state'] == 'consumed' and assignment['previous'] == facts['active']['ref'] and
         cp == dict(issuer=b.OWNER, assignment=row['ref'], work=facts['work']['ref'], use=facts['use']['ref'],
                    workspace=assignment['merged_workspace'], command=c.digest(assignment['merge']), state='merged') and
         assignment['merged_workspace'] == native['heads'][owner.key()['workspace']] and
         intent['payload'] == dict(issuer=b.OWNER, source=row['ref'], completion=completion['ref'],
                                  command=assignment['command'], state='not-sent') and
         facts['execution_obligation']['payload']['state'] == facts['resource_obligation']['payload']['state'] == 'outstanding'
         and facts['orphan_obligation'] is True, 'completion-causal-binding')
    bounds = facts['active']['payload']['bounds']
    material = dict(profile=VERSION, key=owner.key(), lineage=bounds['lineage'], actor=bounds['actor'],
                    purpose=bounds['purpose'], consumed=row, completion=completion, intent=intent,
                    facts=facts, source=c.digest(basis(source)), inputs=contract_inputs())
    common.canonical_json(material)
    return material


def content(material, bridge, destination):
    facts = material['facts']
    value = dict(profile=VERSION, completion=material['completion']['ref'],
                 consumed=material['consumed']['ref'], intent=material['intent']['ref'],
                 active=facts['active']['ref'], work=facts['work']['ref'], use=facts['use']['ref'],
                 workspace=material['completion']['payload']['workspace'],
                 command=material['completion']['payload']['command'],
                 native_merge_digest=facts['use']['payload']['merge_digest'],
                 allocation=facts['active']['payload']['allocation'],
                 execution_obligation=facts['execution_obligation']['ref'],
                 resource_obligation=facts['resource_obligation']['ref'], orphan_obligation=True,
                 source=material['source'], inputs=c.digest(material['inputs']), bridge=bridge['ref'],
                 destination=destination, consumer=DESTINATIONS[destination])
    raw = common.canonical_json(value)
    need(len(raw) <= 4096, 'completion-payload-bound')
    return raw


def clone(owner):
    return copy.deepcopy(owner, {id(owner._publication.schemas): owner._publication.schemas})


class Model:
    """Post-commit mapping knowledge; never an Execution/Context/Lease domain writer."""
    def __init__(self, source, config, bridge, inputs, history=()):
        source_bytes(source)
        for value in (config, bridge, inputs):
            common.canonical_json(value)
        need(p.same_state(inputs, contract_inputs()), 'completion-contract-inputs')
        need(type(history) in (list, tuple) and len(history) <= 18, 'completion-history-limit')
        schemas = p.Schemas()
        schemas.check(config, 'config')
        for event in history:
            schemas.check(event)
            need(event['request']['operation'] in ('commit', 'publish', 'ack', 'receive'), 'completion-operation')
        publication = p.Model(config, schemas=schemas)  # Native profile preflight, before deep source replay.
        self._material = materialize(source)
        need(config['streams'] == p.ordered([dict(id='context', owner=SOURCE)] +
             [dict(id=name, owner=owner) for name, owner in DESTINATIONS.items()]), 'completion-streams')
        need(config['routes'] == p.ordered([dict(id=route(self._material['completion']['ref'], name),
             source='context', destination=name, purpose='publish Context completion to '+name,
             external_idempotency=None) for name in DESTINATIONS]), 'completion-routes')
        check_bridge(self._material, config, bridge)
        self._publication = publication
        self._source, self._inputs, self._bridge = copy.deepcopy(source), copy.deepcopy(inputs), copy.deepcopy(bridge)
        self._mappings = {}
        self._seal()
        for event in history:
            before = len(self._publication.history())
            self.apply(event)
            need(len(self._publication.history()) == before+1, 'completion-duplicate-history')

    def _parts(self):
        return dict(source=source_bytes(self._source), inputs=self._inputs, bridge=self._bridge,
                    material=self._material, mappings=self._mappings,
                    native={key: value for key, value in self._publication.__dict__.items() if key != 'schemas'})

    def _seal(self):
        self._publication._integrity()
        self._sealed = copy.deepcopy(self._parts())

    def _integrity(self):
        need(set(self.__dict__) == FIELDS and type(self._publication) is p.Model, 'completion-owned-shape')
        need(p.same_state(self._inputs, contract_inputs()) and p.same_state(self._parts(), self._sealed),
             'completion-owned-integrity')
        self._publication._integrity()

    def history(self):
        self._integrity()
        return self._publication.history()

    def snapshot(self):
        self._integrity()
        return copy.deepcopy(self._parts())

    def prepare(self, destination):
        self._integrity()
        need(type(destination) is str and destination in DESTINATIONS, 'completion-destination')
        return dict(operation='commit', issuer=SOURCE, stream='context',
                    route=route(self._material['completion']['ref'], destination),
                    expected=self._publication.head('context'), value=c.digest([self._material, destination]),
                    content_hex=content(self._material, self._bridge, destination).hex(),
                    idempotency='ct126.mapping:'+c.digest([self._material['completion']['ref'], destination]))

    def knowledge(self):
        self._integrity()
        routes = {}
        rows = self._publication.records()
        for destination in DESTINATIONS:
            mapping = self._mappings.get(destination)
            entry = mapping['outbox'] if mapping else None
            routes[destination] = dict(mapping=copy.deepcopy(mapping),
                publication=self._publication.knowledge(entry) if entry else 'unknown',
                attempts=[row['ref'] for row in rows if row['ref']['kind'] == 'publication-attempt' and row['payload']['entry'] == entry],
                receipts=[row['ref'] for row in rows if row['ref']['kind'] == 'publication-receipt' and row['payload']['entry'] == entry],
                inbox_attempts=[row['ref'] for row in rows if row['ref']['kind'] == 'inbox-attempt' and row['payload']['entry'] == entry])
        return copy.deepcopy(dict(profile=VERSION, source_intent=self._material['intent'],
                    completion=self._material['completion'], obligations=self._material['facts'],
                    routes=routes, grants=NO_GRANTS))

    def _accept(self, event):
        self._publication.schemas.check(event)
        q = event['request']
        need(q['operation'] in ('commit', 'publish', 'ack', 'receive'), 'completion-operation')
        history = self._publication.history()
        previous = [item for item in history if (item['request']['issuer'], item['request']['idempotency']) ==
                    (q['issuer'], q['idempotency'])]
        if previous:
            need(len(previous) == 1 and p.same_state(previous[0], event), 'completion-replay-conflict')
            return dict(historical=True, native=None, grants=copy.deepcopy(NO_GRANTS))
        need(len(history) < 18, 'completion-history-limit')
        if q['operation'] == 'commit':
            destinations = [name for name in DESTINATIONS if q['route'] == route(self._material['completion']['ref'], name)]
            need(len(destinations) == 1, 'completion-route')
            destination = destinations[0]
            need(destination not in self._mappings and all(p.same_state(q.get(key), value)
                 for key, value in self.prepare(destination).items()), 'completion-exact-mapping')
        else:
            entry = q['entry'] if q['operation'] in ('publish', 'receive') else self._publication.resolve(q['attempt'], 'publication-attempt')['entry']
            destinations = [name for name, mapping in self._mappings.items() if mapping['outbox'] == entry]
            need(len(destinations) == 1, 'completion-entry')
            destination = destinations[0]
            kind, limit = {'publish': ('publication-attempt', 2),
                           'ack': ('publication-receipt', 4),
                           'receive': ('inbox-attempt', 2)}[q['operation']]
            count = sum(row['ref']['kind'] == kind and row['payload']['entry'] == entry for row in self._publication.records())
            need(count < limit, 'completion-attempt-limit')
            if q['operation'] == 'receive':
                need(any(row['ref']['kind'] == 'publication-attempt' and row['payload']['entry'] == entry
                         and row['payload']['observation']['payload']['disposition'] != 'not_dispatched'
                         for row in self._publication.records()), 'completion-publication-required')
        result = self._publication.apply(copy.deepcopy(event))
        need(len(self._publication.history()) == len(history)+1, 'completion-fresh-event')
        if q['operation'] == 'commit':
            out = self._publication.resolve(result['outbox'], 'outbox')
            state = self._publication.resolve(result['state'], 'owner-state')
            need(out['source_fact'] == result['state'] and out['source_transaction'] == state['transaction'] and
                 out['content_hex'] == q['content_hex'] and out['sequence'] == 1 and
                 out['consumer'] == DESTINATIONS[destination] and state['value'] == q['value'], 'completion-atomic-mapping')
            self._mappings[destination] = dict(outbox=result['outbox'], state=result['state'], transaction=state['transaction'])
        self._seal()
        return copy.deepcopy(dict(historical=False, native=result, grants=NO_GRANTS))

    def apply(self, event, fail_at=None):
        self._integrity()
        need(fail_at in (None, 'before_commit', 'after_commit'), 'completion-fault')
        staged = clone(self)
        result = staged._accept(event)
        if result['historical']:
            return result
        if fail_at == 'before_commit':
            raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit':
            raise SimulatedCrash(True)
        return result
