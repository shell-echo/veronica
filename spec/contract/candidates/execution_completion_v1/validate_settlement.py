#!/usr/bin/env python3
"""Execution-owned completion consumption; immutable upstream Inbox attempts."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT127 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

m = launcher.completion()
w, p, c = m.b.u.w, m.p, m.c
e, common, need = w.e, w.common, w.need
ERRORS, SimulatedCrash = m.ERRORS, w.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct127.execution-completion.v1'
OWNER = w.OWNER
PREDICATES = ('operation', 'handling', 'policy', 'purpose', 'sharing')
READ_PREDICATES = ('read', 'handling', 'policy', 'purpose', 'sharing')
EXTRA = {'_inbox_source', '_completion_material', '_settlement_inputs', '_settlement_history'}
REQUEST_FIELDS = {'operation', 'idempotency', 'attempt', 'completion', 'work', 'command',
                  'expected_obligation', 'current_workorder', 'current_run', 'ownership', 'inbox_digest'}


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_settlement.py')}
    return dict(revision='ct127-unissued-execution-completion-v1', digest=c.digest(hashes),
                blueprint=m.b.u.w.v.p.launcher.scope_launcher.REVISION,
                native_inputs=c.digest(launcher.pins.FILES))


def check_source():
    launcher.blueprint_check()
    m.check_source()


def source_bytes(source):
    need(type(source) is dict and set(source) == {'source', 'config', 'bridge', 'inputs', 'history'},
         'settlement-source-shape')
    history = source['history']
    need(type(history) in (list, tuple) and len(history) <= 18, 'settlement-source-history')
    raw = m.source_bytes(source['source'])
    for name in ('config', 'bridge', 'inputs'):
        raw['inbox-'+name] = common.canonical_json(source[name])
    for event in history:
        p.bounded(event, 'envelope')
        need(type(event['request']) is dict and event['request'].get('operation') in
             ('commit', 'publish', 'ack', 'receive'), 'settlement-source-operation')
    raw['inbox-history'] = [common.canonical_json(event) for event in history]
    return raw


def history_bytes(history):
    need(type(history) in (list, tuple) and len(history) <= 5, 'settlement-history-limit')
    counts = dict(native=0, settlement=0)
    raw = []
    for entry in history:
        need(type(entry) is dict and set(entry) == {'type', 'event', 'result'} and
             type(entry['type']) is str and entry['type'] in counts, 'settlement-history-entry')
        counts[entry['type']] += 1
        raw.append(common.canonical_json(entry))
    need(counts['native'] <= 4 and counts['settlement'] <= 1, 'settlement-history-count')
    return raw


def command_digest(request):
    return c.digest([VERSION, request])


def authorization_id(payload, read=False):
    return c.digest([VERSION, 'read' if read else 'settlement', payload])


def record_check(row, kind, identity):
    need(type(row) is dict and set(row) == {'ref', 'payload'}, 'settlement-authorization-shape')
    p.Schemas().check(row['ref'], 'ref')
    ref = row['ref']
    need(ref['kind'] == kind and ref['id'] == identity and int(ref['revision']) >= 1 and
         p.same_state(row, c.record(kind, identity, row['payload'], ref['revision'])),
         'settlement-authorization-record')


class Model(w.Model):
    """One inherited Execution state; final Inbox facts share its staged commit."""
    def __init__(self, source, inputs, history=()):
        source_bytes(source)
        history_bytes(history)
        need(p.same_state(inputs, contract_inputs()), 'settlement-contract-inputs')
        inbox = m.Model(copy.deepcopy(source['source']), copy.deepcopy(source['config']),
                        copy.deepcopy(source['bridge']), copy.deepcopy(source['inputs']),
                        copy.deepcopy(source['history']))
        self._inbox_source = copy.deepcopy(source)
        self._completion_material = copy.deepcopy(inbox._material)
        self._settlement_inputs = copy.deepcopy(inputs)
        self._settlement_history = []
        work_source = source['source']['source']['source']
        super().__init__(copy.deepcopy(work_source['source']), w.contract_inputs(),
                         copy.deepcopy(work_source['history']))
        facts = self._completion_material['facts']
        need(p.same_state(self.admission(), facts['work']) and
             p.same_state(w.Model.outstanding(self), facts['execution_obligation']) and
             p.same_state(self.assignment(), facts['active']), 'settlement-real-owner-binding')
        ref = w.Model.outstanding(self)['ref']
        self._state['workspace_completion'] = None
        self._state['workspace_work']['obligation_current'] = copy.deepcopy(ref)
        # Native prefix replays during the parent constructor are source, not tail.
        self._settlement_history = []
        self._seal()
        for entry in history:
            before = len(self._settlement_history)
            packet = entry['event']
            result = (self.apply(packet) if entry['type'] == 'native' else
                      self.settle(packet['settlement'], packet['read']))
            need(len(self._settlement_history) == before+1 and p.same_state(result, entry['result']),
                 'settlement-history-outcome')

    def _bytes(self, view):
        need(EXTRA <= set(view), 'settlement-owned-fields')
        result = w.Model._bytes(self, {k: v for k, v in view.items() if k not in EXTRA})
        result['_inbox_source'] = source_bytes(view['_inbox_source'])
        result['_settlement_history'] = history_bytes(view['_settlement_history'])
        for name in ('_completion_material', '_settlement_inputs'):
            result[name] = common.canonical_json(view[name])
        return result

    def history(self):
        self._integrity()
        return copy.deepcopy(self._settlement_history)

    def work_history(self):
        return w.Model.history(self)

    def execution(self):
        self._integrity()
        bounds = self._active['payload']['bounds']
        run = self._state['runs'][bounds['run']['id']]
        return copy.deepcopy(dict(workorder=self._state['current']['workorder:'+self._key['workorder']],
                    run=self._state['current']['run:'+run['id']], ownership=run['ownership']))

    def work_status(self):
        self._integrity()
        settled = self._state.get('workspace_completion')
        row = (next(row for row in self._state['history'] if p.same_state(row['ref'], settled['record']))
               if settled else self._state['workspace_work']['result']['obligation'])
        need(p.same_state(row['ref'], self._state['workspace_work']['obligation_current']),
             'settlement-obligation-current-integrity')
        return copy.deepcopy(row)

    def outstanding(self):
        self._integrity()
        return None if self._state.get('workspace_completion') else w.Model.outstanding(self)

    def resolve(self, ref):
        self._integrity()
        for row in self._state['history']:
            if p.same_state(row['ref'], ref):
                return copy.deepcopy(row['payload'])
        need(False, 'settlement-unowned-reference')

    def _transition(self, state, request, statuses):
        work, settled = state['workspace_work'], state.get('workspace_completion')
        completed = settled is not None and p.same_state(
            work.get('obligation_current'), settled['record'])
        if work is not None and not completed and request['operation'] in (
                'run.confirm-suspend', 'run.close', 'wo.close'):
            e.need(False, 'workspace-work-outstanding', True)
        return e.Machine._transition(self, state, request, statuses)

    def apply(self, event, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'settlement-fault')
        need(type(event) is dict and type(event.get('request')) is dict, 'settlement-native-shape')
        settled = self._state.get('workspace_completion')
        need(settled is None or event.get('request', {}).get('idempotency') !=
             settled['identity'], 'settlement-native-identity-conflict')
        staged = self._stage()
        before = len(staged._journal)
        result = w.Model.apply(staged, copy.deepcopy(event))
        if len(staged._journal) == before:
            return result
        staged._settlement_history.append(dict(type='native', event=copy.deepcopy(event), result=copy.deepcopy(result)))
        self._commit(staged, fault)
        return copy.deepcopy(result)

    def source_digest(self):
        self._integrity()
        raw = source_bytes(self._inbox_source)
        return c.digest({name: ([hashlib.sha256(part).hexdigest() for part in value]
                               if type(value) is list else hashlib.sha256(value).hexdigest())
                         for name, value in raw.items()})

    def authorization_payload(self, request):
        return copy.deepcopy(dict(issuer='BP03-Authorization', key=self._key, command=command_digest(request),
                    source=self.source_digest(), inputs=self._settlement_inputs,
                    current_execution={name: request['current_'+name] for name in ('workorder', 'run')},
                    ownership=request['ownership'], predicates={name: True for name in PREDICATES},
                    current=True, allowed=True))

    def read_payload(self, event):
        return copy.deepcopy(dict(issuer='BP03-Authorization', key=self._key, command=c.digest([VERSION, 'read', event]),
                    source=self.source_digest(), inputs=self._settlement_inputs,
                    current_execution=self.execution(), obligation=self.work_status()['ref'],
                    predicates={name: True for name in READ_PREDICATES}, current=True, allowed=True))

    def _packet(self, event, read):
        common.canonical_json(event)
        common.canonical_json(read)
        need(type(event) is dict and set(event) == {'request', 'inbox', 'authorization'}, 'settlement-event-shape')
        q, envelope = event['request'], event['inbox']
        need(type(q) is dict and set(q) == REQUEST_FIELDS and q['operation'] == 'settle-workspace-completion',
             'settlement-request-shape')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        p.Schemas().check(envelope)
        native = envelope['request']
        original = self._state['workspace_work']['result']['obligation']
        material = self._completion_material
        value = c.digest([VERSION, material['completion']['ref'], self.admission()['ref'], original['ref']])
        need(p.same_state(q['inbox_digest'], c.digest(envelope)) and
             native['operation'] == 'consume' and native['issuer'] == OWNER and
             native['idempotency'] == q['idempotency'] and native['attempt'] == q['attempt'] and
             p.same_state(native['expected'], original['ref']) and native['value'] == value and native['forward'] is None,
             'settlement-native-binding')
        source = self._inbox_source
        inbox = p.Model(copy.deepcopy(source['config']), copy.deepcopy(source['history']))
        need(native['config'] == inbox.config_digest and p.same_state(native['scope'], inbox.config['scope']) and
             p.same_state(native['actor'], inbox.config['actor']) and
             p.same_state(envelope['payload_digest'], c.digest(native)), 'settlement-native-request')
        attempt = inbox.resolve(q['attempt'], 'inbox-attempt')
        out = inbox.resolve(attempt['entry'], 'outbox')
        need(out['source'] == 'context' and out['destination'] == 'execution' and out['consumer'] == OWNER and
             attempt['consumer'] == OWNER and out['route'] == m.route(material['completion']['ref'], 'execution') and
             out['content_hex'] == m.content(material, source['bridge'], 'execution').hex() and
             out['sequence'] == 1 and attempt['payload_digest'] == out['payload_digest'], 'settlement-exact-delivery')
        need(p.same_state(q['completion'], material['completion']['ref']) and
             p.same_state(q['work'], self.admission()['ref']) and q['command'] == material['completion']['payload']['command'] and
             p.same_state(q['expected_obligation'], original['ref']), 'settlement-exact-effect')
        record_check(event['authorization'], 'execution-completion-authorization',
                     authorization_id(self.authorization_payload(q)))
        need(p.same_state(event['authorization']['payload'], self.authorization_payload(q)), 'settlement-authorization-denied')
        record_check(read, 'execution-completion-authorization', authorization_id(self.read_payload(event), True))
        need(p.same_state(read['payload'], self.read_payload(event)), 'settlement-read-denied')
        bindings = copy.deepcopy(self._state['reference_bindings'])
        e.Machine._bind_references([event['authorization'], read], bindings)
        return q, inbox, attempt, out

    def settle(self, event, read_authorization, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'settlement-fault')
        q, inbox, attempt, out = self._packet(event, read_authorization)
        settled = self._state['workspace_completion']
        if settled:
            entry = next(entry for entry in self._settlement_history if entry['type'] == 'settlement')
            prior_event, prior_result = entry['event']['settlement'], entry['result']
            need(settled['event_digest'] == c.digest(prior_event), 'settlement-final-event-integrity')
            original = prior_event['request']
            if q['idempotency'] == original['idempotency']:
                need(p.same_state(event, prior_event), 'settlement-replay-conflict')
            fixed = REQUEST_FIELDS-{'idempotency', 'attempt', 'inbox_digest'}
            need(all(p.same_state(q[name], original[name]) for name in fixed), 'settlement-effect-conflict')
            return copy.deepcopy(dict(prior_result, historical=True, fresh=False))
        execution = self.execution()
        need(p.same_state(q['current_workorder'], execution['workorder']) and
             p.same_state(q['current_run'], execution['run']) and q['ownership'] == execution['ownership'] ==
             self.admission()['payload']['current_execution']['ownership'], 'settlement-current-ownership')
        original = self.work_status()
        need(original['payload']['state'] == 'outstanding' and
             p.same_state(self._state['workspace_work']['obligation_current'], original['ref']), 'settlement-current-obligation')
        need(q['idempotency'] not in self._dispositions and
             q['idempotency'] != self._state['workspace_work']['identity'], 'settlement-native-identity-conflict')
        guards = inbox._guards(event['inbox'], 'execution')
        need(event['inbox']['request']['now'] >= attempt['observation']['payload']['end'], 'settlement-before-delivery')
        transaction = c.digest([VERSION, self._key, out['source_transaction'], out['route'], out['sequence']])
        completion = self._completion_material['completion']['ref']
        row = c.record(original['ref']['kind'], original['ref']['id'],
              dict(original['payload'], state='completed', previous=original['ref'], completion=completion,
                   message=attempt['entry'], current_settlement=execution, transaction=transaction), '2')
        watermark = c.record('source-watermark', c.digest([VERSION, self._key, out['ordering_key']]),
              dict(writer=OWNER, source=out['source'], destination='execution', ordering_key=out['ordering_key'],
                   sequence=out['sequence'], previous=None, entry=attempt['entry'], successor=row['ref'], transaction=transaction))
        receipt = c.record('inbox-receipt', c.digest([VERSION, self._key, attempt['entry']]),
              dict(writer=OWNER, entry=attempt['entry'], attempt=q['attempt'], message_identity=attempt['entry']['id'],
                   payload_digest=out['payload_digest'], byte_length=out['byte_length'], consumer=OWNER,
                   source=out['source'], destination='execution', successor=row['ref'], watermark=watermark['ref'],
                   completion=completion, admission=self.admission()['ref'], command=q['command'],
                   transaction=transaction, authorization=event['authorization']['ref'],
                   guards={name: value['ref'] for name, value in guards.items()}))
        intent = c.record('publication-intent', c.digest([VERSION, 'publication', transaction]),
                          dict(issuer=OWNER, source=row['ref'], receipt=receipt['ref'], transaction=transaction, state='not-sent'))
        result = dict(record=row, receipt=receipt, watermark=watermark, publication=intent,
                      historical=False, fresh=True, workspace_applied=False, work_obligation_settled=True,
                      resource_obligation_retained=True, orphan_obligation_retained=True, grants=m.NO_GRANTS)
        staged = self._stage()
        staged._state['workspace_completion'] = dict(
            record=row['ref'], receipt=receipt['ref'], watermark=watermark['ref'], publication=intent['ref'],
            identity=q['idempotency'], event_digest=c.digest(event))
        staged._state['workspace_work']['obligation_current'] = row['ref']
        staged._state['history'].extend(copy.deepcopy([row, receipt, watermark]))
        staged._state['publications'].append(dict(source=row['ref'], intent=intent['ref'], transaction=transaction))
        e.Machine._bind_references([row, receipt, watermark, intent, event['authorization'], read_authorization], staged._state['reference_bindings'])
        staged._settlement_history.append(dict(type='settlement', event=dict(settlement=copy.deepcopy(event),
              read=copy.deepcopy(read_authorization)), result=copy.deepcopy(result)))
        self._commit(staged, fault)
        return copy.deepcopy(result)
