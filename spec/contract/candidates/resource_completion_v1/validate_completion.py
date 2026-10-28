#!/usr/bin/env python3
"""BP04 completion, cleanup knowledge and separate technical Binding and cleanup admission."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT128 verified launcher')
import copy
import hashlib
import re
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
         '_completion_final', '_completion_bindings', '_cleanup_final',
         '_cleanup_observations', '_cleanup_resolution', '_cleanup_knowledge_claims', '_cleanup_obligation',
         '_cleanup_binding_final', '_cleanup_admission_final'}
REQUEST_FIELDS = {'operation', 'idempotency', 'attempt', 'completion', 'use', 'work', 'command',
                  'expected_obligation', 'current_lifecycle', 'current_lease', 'current_binding',
                  'generation', 'fencing_token', 'ownership', 'inbox_digest'}
CURRENT_FIELDS = ('lifecycle', 'lease', 'binding')
CLEANUP_VERSION = 'ct129.workspace-cleanup.v1'
CLEANUP_FIELDS = {'operation', 'idempotency', 'expected', 'lease', 'binding', 'generation',
                  'fencing_token', 'allocation', 'use', 'use_obligation', 'command', 'ownership',
                  'resource', 'holder', 'scope'}
KNOWLEDGE_VERSION = 'ct130.cleanup-knowledge.v1'
DISPATCH_BASIS_VERSION = 'ct131.cleanup-dispatch-basis.v1'
BINDING_VERSION = 'ct134.cleanup-executor-binding.v1'
ADMISSION_VERSION = 'ct135.cleanup-execution-admission.v1'
ROUTE_FIELDS = dict(capability_port_profile='capability-port-profile', applicability='capability-applicability',
                    eligibility='capability-eligibility', provider_binding='provider-binding',
                    provider_configuration='provider-configuration')
SELECTION_FIELDS = dict(actor='actor', endpoint='protected-endpoint', authentication='cleanup-authentication-source',
                        authority='cleanup-authority-source', policy='cleanup-binding-policy')
BINDING_FIELDS = {'operation', 'idempotency', 'proposal', 'identity_source', 'route_source'}
BINDING_SOURCE_PREDICATES = {'identity': ('authenticated', 'governed_actor', 'lineage', 'scope', 'authority', 'policy'),
                             'route': ('registered', 'profile', 'applicability', 'eligibility', 'configuration', 'scope')}
CLEANUP_PREDICATES = ('authorization', 'scope', 'resource', 'holder', 'ownership', 'cleanup_policy')
ADMISSION_PREDICATES = dict(BINDING_SOURCE_PREDICATES,
                            effect=(*CLEANUP_PREDICATES, 'binding', 'action', 'identity', 'route', 'source_current'))
ADMISSION_FIELDS = {'operation', 'idempotency', 'binding', 'proposal',
                    'effect_authorization', 'identity_source', 'route_source'}

KNOWLEDGE_CURRENT = {'expected', 'lease', 'binding', 'generation', 'fencing_token', 'attempt'}
OBSERVE_FIELDS = KNOWLEDGE_CURRENT | {'operation', 'idempotency', 'observation', 'source_authorization'}
RECONCILE_FIELDS = KNOWLEDGE_CURRENT | {'operation', 'idempotency', 'observations', 'outcome'}


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.subject_bytes(ROOT/name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_completion.py')}
    return dict(revision='ct135-unissued-cleanup-execution-admission-v1', digest=c.digest(hashes),
                blueprint=launcher.REVISION,
                native_inputs=c.digest(launcher.pins.FILES))


def check_source():
    launcher.blueprint_check()
    v.check_source()


def history_bytes(history):
    need(type(history) in (list, tuple) and len(history) <= 8, 'resource-completion-history-limit')
    counts = dict(revoke=0, settlement=0, cleanup=0, observation=0, reconciliation=0, binding=0, admission=0)
    raw = []
    for entry in history:
        need(type(entry) is dict and set(entry) == {'type', 'event', 'result'} and
             type(entry['type']) is str and entry['type'] in counts, 'resource-completion-history-entry')
        counts[entry['type']] += 1
        raw.append(common.canonical_json(entry))
    need(all(value <= (2 if name == 'observation' else 1) for name, value in counts.items()), 'resource-completion-history-count')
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
        self._cleanup_final = None
        self._cleanup_binding_final = None
        self._cleanup_admission_final = None
        self._cleanup_obligation = None
        self._cleanup_observations, self._cleanup_resolution, self._cleanup_knowledge_claims = [], None, {}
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
            if entry['type'] == 'revoke':
                result = self.apply(packet)
            elif entry['type'] == 'settlement':
                result = self.settle(packet['settlement'], packet['read'])
            elif entry['type'] == 'cleanup':
                result = self.cleanup(packet['cleanup'], packet['read'])
            elif entry['type'] == 'binding':
                result = self.bind_cleanup_executor(packet['binding'], packet['read'])
            elif entry['type'] == 'admission':
                result = self.admit_cleanup(packet['admission'], packet['read'])
            else:
                method = self.observe_cleanup if entry['type'] == 'observation' else self.reconcile_cleanup
                result = method(packet['knowledge'], packet['read'])
            need(len(self._completion_tail) == before+1 and p.same_state(result, entry['result']),
                 'resource-completion-history-outcome')

    def _check_view(self, view):
        need(EXTRA <= set(view), 'resource-completion-owned-fields')
        need(type(view['_completion_tail']) is list and type(view['_completion_bindings']) is dict,
             'resource-completion-owned-types')
        need(type(view['_cleanup_observations']) is list and len(view['_cleanup_observations']) <= 2 and
             type(view['_cleanup_knowledge_claims']) is dict and len(view['_cleanup_knowledge_claims']) <= 3,
             'cleanup-knowledge-owned-types')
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
            names = dict(settlement=('record', 'receipt', 'watermark', 'publication'),
                         cleanup=('record', 'lease', 'attempt', 'obligation', 'publication'),
                         observation=('observation', 'publication'),
                         binding=('record', 'publication'),
                         admission=('record', 'publication'),
                         reconciliation=('record', 'lease', 'resolution', 'obligation', 'publication')).get(entry['type'])
            if names is not None:
                for name in names:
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
        self._cleanup_identity(event['request'])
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
        self._cleanup_identity(q)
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


    def _cleanup_identity(self, request):
        need(self._cleanup_admission_final is None or request.get('idempotency') !=
             self._cleanup_admission_final['identity'], 'cleanup-admission-identity-conflict')
        need(self._cleanup_binding_final is None or request.get('idempotency') !=
             self._cleanup_binding_final['identity'], 'cleanup-binding-identity-conflict')
        need(self._cleanup_final is None or request.get('idempotency') !=
             self._cleanup_final['identity'], 'cleanup-identity-conflict')
        need(not any(request.get('idempotency') == identity for identity in self._cleanup_knowledge_claims),
             'cleanup-knowledge-identity-conflict')

    def cleanup_status(self):
        self._integrity()
        if self._cleanup_final is None:
            return None
        return copy.deepcopy(next(entry['result'] for entry in self._completion_tail if entry['type'] == 'cleanup'))

    def cleanup_dispatch_read_payload(self):
        """Existing independent read projection, scoped to this fixed query."""
        return self.cleanup_read_payload(dict(operation='read-workspace-cleanup-dispatch-basis',
                                             version=DISPATCH_BASIS_VERSION))

    def cleanup_dispatch_basis(self, read_authorization):
        """Derive preparation bytes only; this never admits or dispatches cleanup."""
        expected = self.cleanup_dispatch_read_payload()
        self._authorize_cleanup_read(read_authorization, expected)
        basis = self._cleanup_basis()
        return copy.deepcopy(dict(basis=basis, digest=c.digest(basis), preparation_only=True,
                    dispatch_allowed=False, physical_cleanup=False, physical_fenced=False,
                    orphan_obligation_retained=True, reuse_allowed=False, grants=m.NO_GRANTS))

    def _cleanup_basis(self):
        self._integrity()
        need(self._cleanup_final is not None and self._completion_final is not None and
             self._use_obligation['payload']['state'] == 'completed' and
             self._lifecycle['payload']['state'] == self._lease['payload']['state'] == 'cleanup' and
             self._lifecycle['payload']['orphan_obligation'] is True, 'cleanup-dispatch-basis-unavailable')
        entry = next(row for row in self._completion_tail if row['type'] == 'cleanup')
        return dict(version=DISPATCH_BASIS_VERSION, issuer=OWNER, key=self._key,
                     namespace=self._current, workspace=self._workspace,
                     source=self.source_digest(), inputs=self._completion_inputs,
                     command=entry['event']['cleanup'], start=entry['result'],
                     resource=self.resource(), use=self._use, use_obligation=self._use_obligation,
                     knowledge=self.cleanup_knowledge())

    def _authorize_cleanup_read(self, read_authorization, expected):
        self._integrity()
        common.canonical_json(read_authorization)
        v.record_check(read_authorization, 'workspace-cleanup-authorization',
                       c.digest([CLEANUP_VERSION, 'read', expected]))
        need(p.same_state(read_authorization['payload'], expected), 'cleanup-dispatch-read-denied')
        u.w.e.Machine._bind_references([read_authorization], copy.deepcopy(self._completion_bindings))

    def cleanup_authorization_payload(self, request):
        self._integrity()
        return copy.deepcopy(dict(issuer='BP03-Authorization', key=self._key,
                    command=c.digest([CLEANUP_VERSION, request]), source=self.source_digest(),
                    inputs=self._completion_inputs, bounds=self._holder_binding['payload']['bounds'],
                    predicates={name: True for name in CLEANUP_PREDICATES}, current=True, allowed=True))

    def cleanup_read_payload(self, event):
        self._integrity()
        return copy.deepcopy(dict(issuer='BP03-Authorization', key=self._key,
                    command=c.digest([CLEANUP_VERSION, 'read', event]), source=self.source_digest(),
                    inputs=self._completion_inputs, resource=self.resource(), use=self.use_status(),
                    cleanup=self._cleanup_final, knowledge=dict(
                        observations=[row['ref'] for row in self._cleanup_observations],
                        resolution=None if self._cleanup_resolution is None else self._cleanup_resolution['ref']),
                    executor_binding=self._cleanup_binding_final, execution_admission=self._cleanup_admission_final,
                    predicates={name: True for name in READ_PREDICATES},
                    current=True, allowed=True))

    def _cleanup_packet(self, event, read_authorization, fault, fields, operation):
        self._integrity()
        need(fault in (None, 'before-commit', 'after-commit'), 'cleanup-fault')
        common.canonical_json(event)
        common.canonical_json(read_authorization)
        need(type(event) is dict and set(event) == {'request', 'authorization'}, 'cleanup-event')
        q = event['request']
        need(type(q) is dict and set(q) == fields and q['operation'] == operation,
             'cleanup-request')
        need(operation == 'admit-workspace-cleanup' or self._cleanup_admission_final is None or
             q['idempotency'] != self._cleanup_admission_final['identity'], 'cleanup-admission-identity-conflict')
        need(operation == 'bind-workspace-cleanup-executor' or self._cleanup_binding_final is None or
             q['idempotency'] != self._cleanup_binding_final['identity'], 'cleanup-binding-identity-conflict')
        common.identity_parts([CLEANUP_VERSION, 'idempotency', q['idempotency']])
        expected = self.cleanup_authorization_payload(q)
        v.record_check(event['authorization'], 'workspace-cleanup-authorization',
                       c.digest([CLEANUP_VERSION, expected]))
        need(p.same_state(event['authorization']['payload'], expected), 'cleanup-authorization-denied')
        expected_read = self.cleanup_read_payload(event)
        v.record_check(read_authorization, 'workspace-cleanup-authorization',
                       c.digest([CLEANUP_VERSION, 'read', expected_read]))
        need(p.same_state(read_authorization['payload'], expected_read), 'cleanup-read-denied')
        u.w.e.Machine._bind_references([event['authorization'], read_authorization],
                                      copy.deepcopy(self._completion_bindings))
        return q

    def _binding_proposal(self, selection):
        common.canonical_json(selection)
        need(type(selection) is dict and set(selection) == set(SELECTION_FIELDS)|{'route'},
             'cleanup-binding-selection')
        route = selection['route']
        need(type(route) is dict and set(route) == set(ROUTE_FIELDS), 'cleanup-binding-route')
        schemas = p.Schemas()
        for values, fields in ((selection, SELECTION_FIELDS), (route, ROUTE_FIELDS)):
            for name, kind in fields.items():
                schemas.check(values[name], 'ref')
                need(values[name]['kind'] == kind, 'cleanup-binding-reference-kind')
        basis = self._cleanup_basis()
        attempt, resource = basis['start']['attempt'], basis['resource']
        knowledge, use = basis['knowledge'], basis['use']['payload']
        return copy.deepcopy(dict(version=BINDING_VERSION, key=self._key, inputs=self._completion_inputs,
                    source=self.source_digest(), basis_digest=c.digest(basis), action='retire-allocation-access',
                    attempt=attempt['ref'], command=basis['command'], workspace=self._workspace,
                    bounds=self._holder_binding['payload']['bounds'],
                    original=dict(allocation=use['allocation'], holder_binding=self._holder_binding['ref'],
                                  ownership=use['ownership'], use=self._use['ref'],
                                  use_obligation=self._use_obligation['ref']),
                    resource=dict(**{name: resource[name]['ref'] for name in CURRENT_FIELDS},
                                  generation=self._lease['payload']['generation'],
                                  fencing_token=self._lease['payload']['fencing_token']),
                    knowledge=dict(observations=[row['ref'] for row in knowledge['observations']],
                                   resolution=None if knowledge['resolution'] is None else knowledge['resolution']['ref'],
                                   obligation=knowledge['obligation']['ref']), selection=selection))

    def cleanup_binding_proposal_read_payload(self, selection):
        return self.cleanup_read_payload(dict(operation='read-cleanup-binding-proposal',
                                             version=BINDING_VERSION, selection=selection))

    def cleanup_binding_proposal(self, selection, read_authorization):
        """Preparation only; the selection references establish no producer authority."""
        self._authorize_cleanup_read(read_authorization, self.cleanup_binding_proposal_read_payload(selection))
        proposal = self._binding_proposal(selection)
        return dict(proposal=proposal, digest=c.digest(proposal), preparation_only=True,
                    admission_allowed=False, dispatch_allowed=False, grants=copy.deepcopy(m.NO_GRANTS))

    def cleanup_binding_source_payload(self, proposal, role):
        """Expected protected fixture assertion, not a BP03/BP02 issuer."""
        need(type(role) is str and role in BINDING_SOURCE_PREDICATES, 'cleanup-binding-source-role')
        return copy.deepcopy(dict(issuer='BP03-Authorization' if role == 'identity' else 'BP02-CapabilityProvider',
                    proposal=c.digest(proposal), key=self._key, source=self.source_digest(),
                    inputs=self._completion_inputs, current=True, allowed=True,
                    predicates={name: True for name in BINDING_SOURCE_PREDICATES[role]}))

    def bind_cleanup_executor(self, event, read_authorization, fault=None):
        q = self._cleanup_packet(event, read_authorization, fault, BINDING_FIELDS,
                                 'bind-workspace-cleanup-executor')
        old = self._cleanup_binding_final
        if old is not None:
            need(q['idempotency'] == old['identity'] and c.digest(event) == old['digest'],
                 'cleanup-binding-second-or-conflict')
            return copy.deepcopy(dict(self._completion_tail[old['index']]['result'], historical=True, fresh=False))
        self._cleanup_identity(q)
        need(q['idempotency'] not in self._claims and (self._completion_final is None or
             q['idempotency'] != self._completion_final['identity']), 'cleanup-binding-identity-conflict')
        proposal = q['proposal']
        need(type(proposal) is dict and 'selection' in proposal and
             p.same_state(proposal, self._binding_proposal(proposal['selection'])), 'cleanup-binding-owned-proposal')
        for role in BINDING_SOURCE_PREDICATES:
            expected = self.cleanup_binding_source_payload(proposal, role)
            v.record_check(q[role+'_source'], 'cleanup-binding-'+role+'-authorization',
                           c.digest([BINDING_VERSION, role, expected]))
            need(p.same_state(q[role+'_source']['payload'], expected), 'cleanup-binding-source-denied')
        row = c.record('workspace-cleanup-executor-binding',
                       c.digest([BINDING_VERSION, self._key, proposal['attempt']]),
                       dict(version=BINDING_VERSION, issuer=OWNER, proposal=proposal,
                            authorization=event['authorization']['ref'],
                            identity_source=q['identity_source']['ref'], route_source=q['route_source']['ref']))
        intent = c.record('publication-intent', c.digest([BINDING_VERSION, 'publication', row['ref']]),
                          dict(issuer=OWNER, source=row['ref'], attempt=proposal['attempt'], state='not-sent'))
        result = dict(record=row, publication=intent, historical=False, fresh=True, technical_only=True,
                      admission_allowed=False, dispatch_allowed=False, physical_cleanup=False,
                      physical_fenced=False, reuse_allowed=False, orphan_obligation_retained=True,
                      grants=copy.deepcopy(m.NO_GRANTS))
        staged = copy.deepcopy(self._view())
        staged.update(_publication=copy.deepcopy(intent), _cleanup_binding_final=dict(identity=q['idempotency'],
                      digest=c.digest(event), index=len(staged['_completion_tail']), ref=row['ref']))
        u.w.e.Machine._bind_references([event, read_authorization, result], staged['_completion_bindings'])
        staged['_completion_tail'].append(dict(type='binding', event=dict(binding=copy.deepcopy(event),
                                               read=copy.deepcopy(read_authorization)), result=copy.deepcopy(result)))
        self._commit_completion(staged, fault)
        return copy.deepcopy(result)

    def cleanup_executor_binding_read_payload(self):
        return self.cleanup_read_payload(dict(operation='read-cleanup-executor-binding', version=BINDING_VERSION))

    def cleanup_executor_binding(self, read_authorization):
        self._authorize_cleanup_read(read_authorization, self.cleanup_executor_binding_read_payload())
        if self._cleanup_binding_final is None:
            return None
        row = self._completion_tail[self._cleanup_binding_final['index']]['result']['record']
        proposal = row['payload']['proposal']
        return copy.deepcopy(dict(record=row, owner_cut_matches=p.same_state(proposal,
                    self._binding_proposal(proposal['selection'])), technical_only=True,
                    admission_allowed=False, dispatch_allowed=False, reuse_allowed=False, grants=m.NO_GRANTS))

    def _cleanup_binding_record(self):
        self._integrity()
        need(self._cleanup_binding_final is not None, 'cleanup-admission-binding-unavailable')
        return self._completion_tail[self._cleanup_binding_final['index']]['result']['record']

    def cleanup_admission_authority_payload(self, proposal, role):
        """Expected protected final-stage fixture input, never an authority issuer."""
        need(type(role) is str and role in ADMISSION_PREDICATES, 'cleanup-admission-source-role')
        binding = self._cleanup_binding_record()
        return copy.deepcopy(dict(version=ADMISSION_VERSION,
                    issuer='BP02-CapabilityProvider' if role == 'route' else 'BP03-Authorization',
                    operation='authorize-cleanup-effect' if role == 'effect' else 'verify-cleanup-'+role,
                    binding=binding['ref'], proposal=c.digest(proposal), key=self._key,
                    source=self.source_digest(), inputs=self._completion_inputs,
                    predicates={name: True for name in ADMISSION_PREDICATES[role]}, current=True, allowed=True))

    def admit_cleanup(self, event, read_authorization, fault=None):
        q = self._cleanup_packet(event, read_authorization, fault, ADMISSION_FIELDS, 'admit-workspace-cleanup')
        old = self._cleanup_admission_final
        if old is not None:
            need(q['idempotency'] == old['identity'] and c.digest(event) == old['digest'],
                 'cleanup-admission-second-or-conflict')
            return copy.deepcopy(dict(self._completion_tail[old['index']]['result'], historical=True, fresh=False))
        self._cleanup_identity(q)
        need(q['idempotency'] not in self._claims and (self._completion_final is None or
             q['idempotency'] != self._completion_final['identity']), 'cleanup-admission-identity-conflict')
        binding = self._cleanup_binding_record()
        proposal = binding['payload']['proposal']
        need(p.same_state(q['binding'], binding['ref']) and p.same_state(q['proposal'], proposal) and
             p.same_state(proposal, self._binding_proposal(proposal['selection'])), 'cleanup-admission-current-binding')
        sources = {}
        for role in ADMISSION_PREDICATES:
            name = 'effect_authorization' if role == 'effect' else role+'_source'
            expected = self.cleanup_admission_authority_payload(proposal, role)
            v.record_check(q[name], 'cleanup-admission-'+role+'-authorization',
                           c.digest([ADMISSION_VERSION, role, expected]))
            need(p.same_state(q[name]['payload'], expected), 'cleanup-admission-source-denied')
            sources[name] = q[name]['ref']
        row = c.record('workspace-cleanup-execution-admission',
                       c.digest([ADMISSION_VERSION, self._key, proposal['attempt']]),
                       dict(version=ADMISSION_VERSION, issuer=OWNER, binding=binding['ref'], proposal=proposal,
                            command_authorization=event['authorization']['ref'], **sources))
        intent = c.record('publication-intent', c.digest([ADMISSION_VERSION, 'publication', row['ref']]),
                          dict(issuer=OWNER, source=row['ref'], attempt=proposal['attempt'], state='not-sent'))
        result = dict(record=row, publication=intent, historical=False, fresh=True, cleanup_admitted=True,
                      dispatch_allowed=False, physical_cleanup=False, physical_fenced=False, reuse_allowed=False,
                      orphan_obligation_retained=True, grants=copy.deepcopy(m.NO_GRANTS))
        staged = copy.deepcopy(self._view())
        staged.update(_publication=copy.deepcopy(intent), _cleanup_admission_final=dict(identity=q['idempotency'],
                      digest=c.digest(event), index=len(staged['_completion_tail']), ref=row['ref']))
        u.w.e.Machine._bind_references([event, read_authorization, result], staged['_completion_bindings'])
        staged['_completion_tail'].append(dict(type='admission', event=dict(admission=copy.deepcopy(event),
                                               read=copy.deepcopy(read_authorization)), result=copy.deepcopy(result)))
        self._commit_completion(staged, fault)
        return copy.deepcopy(result)

    def cleanup_execution_admission_read_payload(self):
        return self.cleanup_read_payload(dict(operation='read-cleanup-execution-admission', version=ADMISSION_VERSION))

    def cleanup_execution_admission(self, read_authorization):
        self._authorize_cleanup_read(read_authorization, self.cleanup_execution_admission_read_payload())
        if self._cleanup_admission_final is None:
            return None
        row = self._completion_tail[self._cleanup_admission_final['index']]['result']['record']
        proposal = row['payload']['proposal']
        return copy.deepcopy(dict(record=row, owner_cut_matches=p.same_state(proposal,
                    self._binding_proposal(proposal['selection'])), dispatch_allowed=False,
                    physical_cleanup=False, reuse_allowed=False, grants=m.NO_GRANTS))

    def cleanup(self, event, read_authorization, fault=None):
        """Commit unknown intent before any possible external effect; never infer absence."""
        q = self._cleanup_packet(event, read_authorization, fault, CLEANUP_FIELDS, 'start-workspace-cleanup')
        need(q['idempotency'] not in self._cleanup_knowledge_claims, 'cleanup-knowledge-identity-conflict')
        if self._cleanup_final is not None:
            prior = next(entry for entry in self._completion_tail if entry['type'] == 'cleanup')
            need(p.same_state(event, prior['event']['cleanup']), 'cleanup-second-attempt-or-conflict')
            return copy.deepcopy(dict(prior['result'], historical=True, fresh=False))
        need(q['idempotency'] not in self._claims and
             (self._completion_final is None or q['idempotency'] != self._completion_final['identity']),
             'cleanup-identity-conflict')
        need(self._completion_final is not None and self._use_obligation['payload']['state'] == 'completed',
             'cleanup-use-unsettled')
        use, lease, lifecycle = self._use['payload'], self._lease['payload'], self._lifecycle['payload']
        bounds = self._holder_binding['payload']['bounds']
        fixed = dict(expected=self._lifecycle['ref'], lease=self._lease['ref'], binding=self._holder_binding['ref'],
                     generation=lease['generation'], fencing_token=lease['fencing_token'],
                     allocation=use['allocation'], use=self._use['ref'], use_obligation=self._use_obligation['ref'],
                     command=use['merge_command_digest'], ownership=use['ownership'],
                     resource=bounds['resource'], holder=bounds['holder'], scope=bounds['scope'])
        need(all(p.same_state(q[name], value) for name, value in fixed.items()), 'cleanup-current-binding')
        need(lifecycle['state'] == lease['state'] == 'revoked' and lifecycle['orphan_obligation'] is True and
             p.same_state(lifecycle['previous'], use['allocation']) and
             p.same_state(lease['previous'], use['lease']) and
             p.same_state(self._holder_binding['ref'], use['holder_binding']) and
             p.same_state(bounds['ownership'], use['ownership']) and
             int(q['generation']) == int(use['generation'])+1 and
             int(q['fencing_token']) == int(use['fencing_token'])+1, 'cleanup-revoked-admitted-chain')
        digest = c.digest([CLEANUP_VERSION, q])
        authorization = event['authorization']['ref']
        generation, token = str(int(q['generation'])+1), str(int(q['fencing_token'])+1)
        attempt = c.record('workspace-cleanup-attempt', c.digest([CLEANUP_VERSION, self._key, q['idempotency']]),
                  dict(version=CLEANUP_VERSION, issuer=OWNER, key=self._key, inputs=self._completion_inputs,
                       previous=q['expected'], lease=q['lease'], binding=q['binding'], allocation=q['allocation'],
                       use=q['use'], use_obligation=q['use_obligation'], command=q['command'], ownership=q['ownership'],
                       bounds=bounds, generation=generation, fencing_token=token,
                       authorization=authorization, request=digest, outcome='unknown', dispatched=False))
        successor_lease = c.record('workspace-write-lease', self._lease['ref']['id'],
                  dict(lease, version=CLEANUP_VERSION, inputs=self._completion_inputs, previous=self._lease['ref'],
                       state='cleanup', generation=generation, fencing_token=token, command=digest,
                       authorization=authorization), str(int(self._lease['ref']['revision'])+1))
        row = c.record('workspace-resource-lifecycle', self._lifecycle['ref']['id'],
                  dict(lifecycle, version=CLEANUP_VERSION, inputs=self._completion_inputs,
                       previous=self._lifecycle['ref'], state='cleanup', outcome='unknown',
                       effect_attempt=attempt['ref'], generation=lifecycle['generation']+1,
                       lease=successor_lease['ref'], command=digest, authorization=authorization,
                       publication=q['idempotency']), str(int(self._lifecycle['ref']['revision'])+1))
        obligation = c.record('workspace-cleanup-obligation', c.digest([CLEANUP_VERSION, 'obligation', attempt['ref']]),
                  dict(issuer=OWNER, key=self._key, allocation=use['allocation'], current=row['ref'],
                       attempt=attempt['ref'], state='awaiting-reconciliation', outcome='unknown',
                       orphan_obligation=True))
        intent = c.record('publication-intent', c.digest([CLEANUP_VERSION, 'publication', row['ref']]),
                  dict(issuer=OWNER, source=row['ref'], attempt=attempt['ref'], obligation=obligation['ref'], state='not-sent'))
        result = dict(record=row, lease=successor_lease, attempt=attempt, obligation=obligation, publication=intent,
                      historical=False, fresh=True, physical_cleanup=False, physical_fenced=False,
                      orphan_obligation_retained=True, reuse_allowed=False, grants=m.NO_GRANTS)
        staged = copy.deepcopy(self._view())
        staged.update(_lifecycle=copy.deepcopy(row), _lease=copy.deepcopy(successor_lease),
                      _publication=copy.deepcopy(intent), _cleanup_obligation=copy.deepcopy(obligation),
                      _cleanup_final=dict(identity=q['idempotency'],
                          event_digest=c.digest(event), current=row['ref'], attempt=attempt['ref'], obligation=obligation['ref']))
        u.w.e.Machine._bind_references([row, successor_lease, attempt, obligation, intent,
                                      event['authorization'], read_authorization], staged['_completion_bindings'])
        staged['_completion_tail'].append(dict(type='cleanup', event=dict(cleanup=copy.deepcopy(event),
              read=copy.deepcopy(read_authorization)), result=copy.deepcopy(result)))
        self._commit_completion(staged, fault)
        return copy.deepcopy(result)


    def cleanup_source_payload(self, observation):
        """Protected BP03 projection premise; not a runtime authenticator."""
        self._integrity()
        return copy.deepcopy(dict(issuer='BP03-Authorization', key=self._key,
                    source=observation['payload']['source'], policy=observation['payload']['policy'],
                    observation=observation['ref'], content=c.digest(observation),
                    bounds=self._holder_binding['payload']['bounds'], current=True, authenticated=True, allowed=True,
                    predicates={name: True for name in ('source', 'scope', 'handling', 'policy')}))

    def cleanup_knowledge(self):
        self._integrity()
        cut = [row['ref'] for row in self._cleanup_observations]
        resolved = self._cleanup_resolution is not None and p.same_state(cut, self._cleanup_resolution['payload']['observations'])
        return copy.deepcopy(dict(attempt=None if self._cleanup_final is None else self._cleanup_final['attempt'],
                    current=self._lifecycle['ref'], observations=self._cleanup_observations,
                    resolution=self._cleanup_resolution, obligation=self._cleanup_obligation, cut_unreconciled=not resolved,
                    outcome=self._cleanup_resolution['payload']['outcome'] if resolved else 'unknown',
                    orphan_obligation=True, reuse_allowed=False))

    def _knowledge_prepare(self, event, read, fault, reconcile):
        q = self._cleanup_packet(event, read, fault, RECONCILE_FIELDS if reconcile else OBSERVE_FIELDS,
                'reconcile-workspace-cleanup' if reconcile else 'observe-workspace-cleanup')
        old = self._cleanup_knowledge_claims.get(q['idempotency'])
        if old is not None:
            need(old['digest'] == c.digest(event), 'cleanup-knowledge-replay-conflict')
            return q, copy.deepcopy(dict(self._completion_tail[old['index']]['result'], historical=True, fresh=False))
        need(q['idempotency'] not in self._claims and
             (self._completion_final is None or q['idempotency'] != self._completion_final['identity']) and
             self._cleanup_final is not None and q['idempotency'] != self._cleanup_final['identity'],
             'cleanup-knowledge-identity-conflict')
        fixed = dict(expected=self._lifecycle['ref'], lease=self._lease['ref'], binding=self._holder_binding['ref'],
                     generation=self._lease['payload']['generation'], fencing_token=self._lease['payload']['fencing_token'],
                     attempt=self._cleanup_final['attempt'])
        need(all(p.same_state(q[name], value) for name, value in fixed.items()) and
             self._lifecycle['payload']['state'] == self._lease['payload']['state'] == 'cleanup' and
             self._lifecycle['payload']['orphan_obligation'] is True and self._completion_final is not None and
             self._use_obligation['payload']['state'] == 'completed', 'cleanup-knowledge-current')
        return q, None

    def _commit_knowledge(self, event, read, result, fault, kind, **updates):
        staged = copy.deepcopy(self._view())
        staged.update(copy.deepcopy(updates), _publication=copy.deepcopy(result['publication']))
        staged['_cleanup_knowledge_claims'][event['request']['idempotency']] = dict(
            digest=c.digest(event), index=len(staged['_completion_tail']))
        u.w.e.Machine._bind_references([event, read, result], staged['_completion_bindings'])
        staged['_completion_tail'].append(dict(type=kind, event=dict(knowledge=copy.deepcopy(event),
              read=copy.deepcopy(read)), result=copy.deepcopy(result)))
        self._commit_completion(staged, fault)
        return copy.deepcopy(result)

    def observe_cleanup(self, event, read_authorization, fault=None):
        q, old = self._knowledge_prepare(event, read_authorization, fault, False)
        if old is not None:
            return old
        observation = q['observation']
        need(type(observation) is dict and set(observation) == {'ref', 'payload'} and
             type(observation['payload']) is dict, 'cleanup-observation-shape')
        payload = observation['payload']
        attempt = self.cleanup_status()['attempt']
        bounds = attempt['payload']['bounds']
        fields = {'issuer', 'key', 'attempt', 'allocation', 'resource', 'scope', 'holder', 'ownership',
                  'generation', 'fencing_token', 'command', 'source', 'policy', 'sequence', 'raw_digest', 'outcome'}
        need(set(payload) == fields, 'cleanup-observation-fields')
        for name, kind in (('source', 'cleanup-runtime-source'), ('policy', 'cleanup-observation-policy')):
            p.Schemas().check(payload[name], 'ref')
            need(payload[name]['kind'] == kind, 'cleanup-observation-source-kind')
        need(type(payload['sequence']) is str and re.fullmatch('[1-9][0-9]{0,5}', payload['sequence']) is not None and
             type(payload['raw_digest']) is str and re.fullmatch('sha256:[0-9a-f]{64}', payload['raw_digest']) is not None and
             type(payload['outcome']) is str and payload['outcome'] in ('succeeded', 'failed', 'unknown'),
             'cleanup-observation-result')
        fixed = dict(issuer='protected-resource-runtime', key=self._key, attempt=attempt['ref'],
                     allocation=attempt['payload']['allocation'], resource=bounds['resource'], scope=bounds['scope'],
                     holder=bounds['holder'], ownership=attempt['payload']['ownership'],
                     generation=attempt['payload']['generation'], fencing_token=attempt['payload']['fencing_token'],
                     command=attempt['payload']['request'])
        need(all(p.same_state(payload[name], value) for name, value in fixed.items()), 'cleanup-observation-attempt-binding')
        identity = c.digest([KNOWLEDGE_VERSION, attempt['ref'], payload['source'], payload['sequence']])
        v.record_check(observation, 'workspace-cleanup-observation', identity)
        need(observation['ref']['revision'] == '1', 'cleanup-observation-immutable')
        expected = self.cleanup_source_payload(observation)
        v.record_check(q['source_authorization'], 'workspace-cleanup-source-authorization',
                       c.digest([KNOWLEDGE_VERSION, 'source', expected]))
        need(p.same_state(q['source_authorization']['payload'], expected), 'cleanup-observation-source-denied')
        u.w.e.Machine._bind_references([observation, q['source_authorization']], copy.deepcopy(self._completion_bindings))
        for entry in self._completion_tail:
            if entry['type'] == 'observation' and p.same_state(entry['result']['observation'], observation):
                need(False, 'cleanup-observation-duplicate-identity')
        need(len(self._cleanup_observations) < 2, 'cleanup-observation-limit')
        intent = c.record('publication-intent', c.digest([KNOWLEDGE_VERSION, 'publication', observation['ref']]),
                         dict(issuer=OWNER, source=observation['ref'], attempt=attempt['ref'], state='not-sent'))
        result = dict(observation=observation, publication=intent, historical=False, fresh=True,
                      physical_cleanup=False, physical_fenced=False, orphan_obligation_retained=True,
                      reuse_allowed=False, grants=m.NO_GRANTS)
        return self._commit_knowledge(event, read_authorization, result, fault, 'observation',
                                      _cleanup_observations=self._cleanup_observations+[observation])

    def reconcile_cleanup(self, event, read_authorization, fault=None):
        q, old = self._knowledge_prepare(event, read_authorization, fault, True)
        if old is not None:
            return old
        cut = [row['ref'] for row in self._cleanup_observations]
        need(self._cleanup_resolution is None and cut and p.same_state(q['observations'], cut), 'cleanup-reconciliation-cut')
        outcomes = {row['payload']['outcome'] for row in self._cleanup_observations}
        need(q['outcome'] == 'unknown' or (q['outcome'] == 'failed' and outcomes == {'failed'}),
             'cleanup-reconciliation-outcome')
        generation, token = str(int(q['generation'])+1), str(int(q['fencing_token'])+1)
        command, authorization = c.digest([KNOWLEDGE_VERSION, q]), event['authorization']['ref']
        resolution = c.record('workspace-cleanup-reconciliation', c.digest([KNOWLEDGE_VERSION, 'resolution', q['attempt']]),
                    dict(version=KNOWLEDGE_VERSION, issuer=OWNER, key=self._key, attempt=q['attempt'],
                         previous=q['expected'], previous_lease=q['lease'], binding=q['binding'], observations=cut,
                         outcome=q['outcome'], generation=generation, fencing_token=token,
                         command=command, authorization=authorization))
        lease = c.record('workspace-write-lease', self._lease['ref']['id'],
                    dict(self._lease['payload'], version=KNOWLEDGE_VERSION, previous=self._lease['ref'],
                         generation=generation, fencing_token=token, command=command, authorization=authorization),
                    str(int(self._lease['ref']['revision'])+1))
        row = c.record('workspace-resource-lifecycle', self._lifecycle['ref']['id'],
                    dict(self._lifecycle['payload'], version=KNOWLEDGE_VERSION, previous=self._lifecycle['ref'],
                         lease=lease['ref'], generation=self._lifecycle['payload']['generation']+1,
                         outcome=q['outcome'], observations=cut, reconciliation=resolution['ref'],
                         command=command, authorization=authorization, publication=q['idempotency']),
                    str(int(self._lifecycle['ref']['revision'])+1))
        original = self.cleanup_status()['obligation']
        obligation = c.record(original['ref']['kind'], original['ref']['id'],
                    dict(original['payload'], previous=original['ref'], current=row['ref'],
                         reconciliation=resolution['ref'], observations=cut, outcome=q['outcome']), '2')
        intent = c.record('publication-intent', c.digest([KNOWLEDGE_VERSION, 'publication', resolution['ref']]),
                    dict(issuer=OWNER, source=row['ref'], resolution=resolution['ref'], obligation=obligation['ref'], state='not-sent'))
        result = dict(record=row, lease=lease, resolution=resolution, obligation=obligation, publication=intent,
                      historical=False, fresh=True, physical_cleanup=False, physical_fenced=False,
                      orphan_obligation_retained=True, reuse_allowed=False, grants=m.NO_GRANTS)
        return self._commit_knowledge(event, read_authorization, result, fault, 'reconciliation',
                    _lifecycle=row, _lease=lease, _cleanup_resolution=resolution, _cleanup_obligation=obligation)
