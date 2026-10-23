#!/usr/bin/env python3
"""BP04 use completion in the existing Resource owner, retaining orphan cleanup."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT128 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

v = launcher.settlement()
m, p, c, common, need = v.m, v.p, v.c, v.common, v.need
u = m.b.u
OWNER, ERRORS, SimulatedCrash = u.OWNER, v.ERRORS, u.SimulatedCrash
ROOT = Path(__file__).resolve().parent
VERSION = 'ct128.resource-completion.v1'
PREDICATES, READ_PREDICATES = v.PREDICATES, v.READ_PREDICATES
EXTRA = {'_inbox_source', '_completion_material', '_completion_inputs', '_completion_tail',
         '_completion_final', '_completion_bindings'}
REQUEST_FIELDS = {'operation', 'idempotency', 'attempt', 'completion', 'use', 'work', 'command',
                  'expected_obligation', 'current_lifecycle', 'current_lease', 'current_binding',
                  'generation', 'fencing_token', 'ownership', 'inbox_digest'}
CURRENT_FIELDS = ('lifecycle', 'lease', 'binding')


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_completion.py')}
    return dict(revision='ct128-unissued-resource-completion-v1', digest=c.digest(hashes),
                blueprint=u.w.v.p.launcher.scope_launcher.REVISION,
                native_inputs=c.digest(launcher.pins.FILES))


def check_source():
    launcher.blueprint_check()
    v.check_source()


def history_bytes(history):
    need(type(history) in (list, tuple) and len(history) <= 2, 'resource-completion-history-limit')
    counts = dict(revoke=0, settlement=0)
    raw = []
    for entry in history:
        need(type(entry) is dict and set(entry) == {'type', 'event', 'result'} and
             type(entry['type']) is str and entry['type'] in counts, 'resource-completion-history-entry')
        counts[entry['type']] += 1
        raw.append(common.canonical_json(entry))
    need(all(value <= 1 for value in counts.values()), 'resource-completion-history-count')
    return raw


def authorization_id(payload, read=False):
    return c.digest([VERSION, 'read' if read else 'settlement', payload])


class Model(u.Model):
    """One BP04 state; a real obligation successor and final Inbox facts commit together."""
    def __init__(self, source, inputs, history=()):
        v.source_bytes(source)
        history_bytes(history)
        need(p.same_state(inputs, contract_inputs()), 'resource-completion-inputs')
        inbox = m.Model(copy.deepcopy(source['source']), copy.deepcopy(source['config']),
                        copy.deepcopy(source['bridge']), copy.deepcopy(source['inputs']),
                        copy.deepcopy(source['history']))
        self._inbox_source = copy.deepcopy(source)
        self._completion_material = copy.deepcopy(inbox._material)
        self._completion_inputs = copy.deepcopy(inputs)
        self._completion_tail, self._completion_final, self._completion_bindings = [], None, {}
        boundary = source['source']['source']
        # CT123 validated this complete protected prefix and any later observed revoke.
        prefix = list(boundary['history'])
        for event in source['source']['history']:
            if event['request']['operation'] == m.b.FENCE:
                prefix = list(boundary['history']) + event['bp04_tail']
        need(4 <= len(prefix) <= 5, 'resource-completion-source-prefix')
        super().__init__(copy.deepcopy(boundary['source']), u.contract_inputs(), copy.deepcopy(prefix[:3]))
        for event in prefix[3:]:
            before = len(self._history)
            operation = event['request']['operation']
            need(operation in ('admit-workspace-lease-use', 'revoke-workspace-lease'),
                 'resource-completion-source-operation')
            (u.Model.admit if operation == 'admit-workspace-lease-use' else u.Model.revoke)(self, copy.deepcopy(event))
            need(len(self._history) == before+1, 'resource-completion-source-duplicate')
        facts = self._completion_material['facts']
        need(p.same_state(self.use_admission(), facts['use']) and
             p.same_state(u.Model.outstanding(self), facts['resource_obligation']) and
             p.same_state(self.work_admission(), facts['work']) and
             p.same_state(self.assignment(), facts['active']) and
             self._lifecycle['payload']['orphan_obligation'] is True, 'resource-completion-real-owner')
        self._seal()
        for entry in history:
            before = len(self._completion_tail)
            packet = entry['event']
            result = (self.apply(packet) if entry['type'] == 'revoke' else
                      self.settle(packet['settlement'], packet['read']))
            need(len(self._completion_tail) == before+1 and p.same_state(result, entry['result']),
                 'resource-completion-history-outcome')

    def _check_view(self, view):
        need(EXTRA <= set(view), 'resource-completion-owned-fields')
        need(type(view['_completion_tail']) is list and type(view['_completion_bindings']) is dict,
             'resource-completion-owned-types')
        result = u.Model._check_view(self, {k: value for k, value in view.items() if k not in EXTRA})
        result['_inbox_source'] = v.source_bytes(view['_inbox_source'])
        result['_completion_tail'] = history_bytes(view['_completion_tail'])
        for name in EXTRA-{'_inbox_source', '_completion_tail'}:
            result[name] = common.canonical_json(view[name])
        return result

    def history(self):
        self._integrity()
        return copy.deepcopy(self._completion_tail)

    def use_history(self):
        return u.Model.history(self)

    def resource(self):
        self._integrity()
        return copy.deepcopy(dict(lifecycle=self._lifecycle, lease=self._lease, binding=self._holder_binding))

    def use_status(self):
        self._integrity()
        return copy.deepcopy(self._use_obligation)

    def outstanding(self):
        self._integrity()
        return None if self._completion_final else u.Model.outstanding(self)

    def orphan_obligation(self):
        self._integrity()
        return copy.deepcopy(dict(allocation=self._use['payload']['allocation'],
                                 current=self._lifecycle['ref'], outstanding=self._lifecycle['payload']['orphan_obligation']))

    def resolve(self, ref):
        self._integrity()
        for entry in self._completion_tail:
            if entry['type'] == 'settlement':
                for name in ('record', 'receipt', 'watermark', 'publication'):
                    row = entry['result'][name]
                    if p.same_state(row['ref'], ref):
                        return copy.deepcopy(row['payload'])
        return u.Model.resolve(self, ref)

    def _commit_completion(self, staged, fault):
        self._check_view(staged)
        if fault == 'before-commit':
            raise SimulatedCrash(False)
        self.__dict__.update(copy.deepcopy(staged))
        self._seal()
        if fault == 'after-commit':
            raise SimulatedCrash(True)

    def apply(self, event, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'resource-completion-fault')
        common.canonical_json(event)
        need(type(event) is dict and type(event.get('request')) is dict, 'resource-completion-native-event')
        operation = event['request'].get('operation')
        need(operation in ('admit-workspace-lease-use', 'revoke-workspace-lease'), 'resource-completion-native-operation')
        need(self._completion_final is None or event['request'].get('idempotency') !=
             self._completion_final['identity'], 'resource-completion-identity-conflict')
        staged = copy.deepcopy(self)
        before = len(staged._history)
        result = (u.Model.admit if operation == 'admit-workspace-lease-use' else u.Model.revoke)(staged, copy.deepcopy(event))
        if len(staged._history) == before:
            return copy.deepcopy(result)
        need(operation == 'revoke-workspace-lease', 'resource-completion-no-new-use')
        staged._completion_tail.append(dict(type='revoke', event=copy.deepcopy(event), result=copy.deepcopy(result)))
        self._commit_completion(staged._view(), fault)
        return copy.deepcopy(result)

    def admit(self, event, fault=None):
        return self.apply(event, fault)

    def revoke(self, event, fault=None):
        return self.apply(event, fault)

    def source_digest(self):
        self._integrity()
        raw = v.source_bytes(self._inbox_source)
        return c.digest({name: ([hashlib.sha256(item).hexdigest() for item in value]
                               if type(value) is list else hashlib.sha256(value).hexdigest())
                         for name, value in raw.items()})

    def authorization_payload(self, request):
        self._integrity()
        return copy.deepcopy(dict(issuer='BP03-Authorization', key=self._key,
                    command=c.digest([VERSION, request]), source=self.source_digest(), inputs=self._completion_inputs,
                    current_resource={name: request['current_'+name] for name in CURRENT_FIELDS},
                    predicates={name: True for name in PREDICATES}, current=True, allowed=True))

    def read_payload(self, event):
        self._integrity()
        return copy.deepcopy(dict(issuer='BP03-Authorization', key=self._key,
                    command=c.digest([VERSION, 'read', event]), source=self.source_digest(), inputs=self._completion_inputs,
                    current_resource=self.resource(), obligation=self.use_status()['ref'],
                    predicates={name: True for name in READ_PREDICATES}, current=True, allowed=True))

    def _packet(self, event, read):
        common.canonical_json(event)
        common.canonical_json(read)
        need(type(event) is dict and set(event) == {'request', 'inbox', 'authorization'}, 'resource-completion-event')
        q, envelope = event['request'], event['inbox']
        need(type(q) is dict and set(q) == REQUEST_FIELDS and q['operation'] == 'settle-resource-use-completion',
             'resource-completion-request')
        common.identity_parts([VERSION, 'idempotency', q['idempotency']])
        p.Schemas().check(envelope)
        original = self._completion_material['facts']['resource_obligation']
        native, source, material = envelope['request'], self._inbox_source, self._completion_material
        need(p.same_state(q['inbox_digest'], c.digest(envelope)) and native['operation'] == 'consume' and
             native['issuer'] == OWNER and native['idempotency'] == q['idempotency'] and native['attempt'] == q['attempt'] and
             p.same_state(native['expected'], original['ref']) and native['forward'] is None and
             native['value'] == c.digest([VERSION, material['completion']['ref'], self._use['ref'], original['ref']]),
             'resource-completion-native-binding')
        inbox = p.Model(copy.deepcopy(source['config']), copy.deepcopy(source['history']))
        need(native['config'] == inbox.config_digest and p.same_state(native['scope'], inbox.config['scope']) and
             p.same_state(native['actor'], inbox.config['actor']) and
             p.same_state(envelope['payload_digest'], c.digest(native)), 'resource-completion-native-request')
        attempt = inbox.resolve(q['attempt'], 'inbox-attempt')
        out = inbox.resolve(attempt['entry'], 'outbox')
        need(out['source'] == 'context' and out['destination'] == 'resource' and out['consumer'] == OWNER and
             attempt['consumer'] == OWNER and out['route'] == m.route(material['completion']['ref'], 'resource') and
             out['content_hex'] == m.content(material, source['bridge'], 'resource').hex() and out['sequence'] == 1 and
             attempt['payload_digest'] == out['payload_digest'], 'resource-completion-exact-delivery')
        need(p.same_state(q['completion'], material['completion']['ref']) and
             p.same_state(q['use'], self._use['ref']) and p.same_state(q['work'], self._work_admission['ref']) and
             q['command'] == material['completion']['payload']['command'] == self._use['payload']['merge_command_digest'] and
             p.same_state(q['expected_obligation'], original['ref']) and q['ownership'] == self._use['payload']['ownership'],
             'resource-completion-exact-effect')
        v.record_check(event['authorization'], 'resource-completion-authorization', authorization_id(self.authorization_payload(q)))
        need(p.same_state(event['authorization']['payload'], self.authorization_payload(q)), 'resource-completion-authorization-denied')
        v.record_check(read, 'resource-completion-authorization', authorization_id(self.read_payload(event), True))
        need(p.same_state(read['payload'], self.read_payload(event)), 'resource-completion-read-denied')
        u.w.e.Machine._bind_references([event['authorization'], read], copy.deepcopy(self._completion_bindings))
        return q, inbox, attempt, out

    def settle(self, event, read_authorization, fault=None):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'resource-completion-fault')
        q, inbox, attempt, out = self._packet(event, read_authorization)
        if self._completion_final:
            prior = next(entry for entry in self._completion_tail if entry['type'] == 'settlement')
            original = prior['event']['settlement']
            need(self._completion_final['event_digest'] == c.digest(original), 'resource-completion-final-integrity')
            if q['idempotency'] == original['request']['idempotency']:
                need(p.same_state(event, original), 'resource-completion-replay-conflict')
            fixed = REQUEST_FIELDS-{'idempotency', 'attempt', 'inbox_digest'}
            need(all(p.same_state(q[name], original['request'][name]) for name in fixed), 'resource-completion-effect-conflict')
            return copy.deepcopy(dict(prior['result'], historical=True, fresh=False))
        self._joint_work()
        resource, use = self.resource(), self._use['payload']
        need(all(p.same_state(q['current_'+name], resource[name]['ref']) for name in CURRENT_FIELDS) and
             q['generation'] == self._lease['payload']['generation'] and
             q['fencing_token'] == self._lease['payload']['fencing_token'] and
             self._holder_binding['ref'] == use['holder_binding'] and
             self._holder_binding['payload']['bounds']['ownership'] == q['ownership'] and
             self._lifecycle['payload']['orphan_obligation'] is True, 'resource-completion-current-binding')
        positive = (self._lifecycle['payload']['state'] == 'allocated' and self._lease['payload']['state'] == 'positive' and
                    self._lifecycle['ref'] == use['allocation'] and self._lease['ref'] == use['lease'])
        revoked = (self._lifecycle['payload']['state'] == self._lease['payload']['state'] == 'revoked' and
                   self._lifecycle['payload']['previous'] == use['allocation'] and
                   self._lease['payload']['previous'] == use['lease'] and
                   int(q['generation']) == int(use['generation'])+1 and
                   int(q['fencing_token']) == int(use['fencing_token'])+1)
        need(positive or revoked, 'resource-completion-admitted-current-chain')
        original = self._use_obligation
        need(original['payload']['state'] == 'outstanding' and q['expected_obligation'] == original['ref'],
             'resource-completion-current-obligation')
        need(q['idempotency'] not in self._claims, 'resource-completion-identity-conflict')
        guards = inbox._guards(event['inbox'], 'resource')
        need(event['inbox']['request']['now'] >= attempt['observation']['payload']['end'], 'resource-completion-before-delivery')
        transaction = c.digest([VERSION, self._key, out['source_transaction'], out['route'], out['sequence']])
        completion = self._completion_material['completion']['ref']
        row = c.record(original['ref']['kind'], original['ref']['id'],
              dict(original['payload'], state='completed', previous=original['ref'], completion=completion,
                   message=attempt['entry'], current_settlement={name: resource[name]['ref'] for name in CURRENT_FIELDS},
                   transaction=transaction), '2')
        watermark = c.record('source-watermark', c.digest([VERSION, self._key, out['ordering_key']]),
              dict(writer=OWNER, source='context', destination='resource', ordering_key=out['ordering_key'], sequence=out['sequence'],
                   previous=None, entry=attempt['entry'], successor=row['ref'], transaction=transaction))
        receipt = c.record('inbox-receipt', c.digest([VERSION, self._key, attempt['entry']]),
              dict(writer=OWNER, entry=attempt['entry'], attempt=q['attempt'], message_identity=attempt['entry']['id'],
                   payload_digest=out['payload_digest'], byte_length=out['byte_length'], consumer=OWNER,
                   source='context', destination='resource', successor=row['ref'], watermark=watermark['ref'],
                   completion=completion, admission=self._use['ref'], command=q['command'], transaction=transaction,
                   authorization=event['authorization']['ref'], guards={name: value['ref'] for name, value in guards.items()}))
        intent = c.record('publication-intent', c.digest([VERSION, 'publication', transaction]),
                         dict(issuer=OWNER, source=row['ref'], receipt=receipt['ref'], transaction=transaction, state='not-sent'))
        result = dict(record=row, receipt=receipt, watermark=watermark, publication=intent, historical=False, fresh=True,
                      workspace_applied=False, resource_obligation_settled=True, execution_obligation_retained=True,
                      orphan_obligation_retained=True, physical_fenced=False, grants=m.NO_GRANTS)
        staged = copy.deepcopy(self._view())
        staged.update(_use_obligation=copy.deepcopy(row), _publication=copy.deepcopy(intent),
                      _completion_final=dict(record=row['ref'], receipt=receipt['ref'], watermark=watermark['ref'],
                                             identity=q['idempotency'], event_digest=c.digest(event)))
        u.w.e.Machine._bind_references([row, receipt, watermark, intent, event['authorization'], read_authorization],
                                      staged['_completion_bindings'])
        staged['_completion_tail'].append(dict(type='settlement', event=dict(settlement=copy.deepcopy(event),
              read=copy.deepcopy(read_authorization)), result=copy.deepcopy(result)))
        self._commit_completion(staged, fault)
        return copy.deepcopy(result)
