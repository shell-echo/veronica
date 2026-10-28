#!/usr/bin/env python3
"""CT40 finite Provider lifecycle oracle. No live Provider, secret, or formal grant."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
PROVIDER_PINS = {
 'run.py':'ca9c860c5841a55b21daff939133082103862a8612c92d3df0c85277ca282dca',
 'validate_provider.py':'b570fd261248d1e188f7519bcce2aae81378f55f288d7b00ffbb852b372c12c6',
 'schemas/provider.schema.json':'531381abb20ca54df87ecb8fbfda703bf4454901e892a2dc15de9e5be378d5d2'}
MODULE_PINS = {
 'run.py':'60b73c37f6c2b09e4a4ededeb199949e03971286950e2d8c73102dc5e6bed378',
 'validate_module_lifecycle.py':'5ceb3043c320a9ed94392bba7e6aada225d4b0876cbe69e344685006df14d1dd',
 'schemas/module_lifecycle.schema.json':'ce8d621e0a67944d1306a2a9578dff04b02f7bf4d38719175d65b196328a789a',
 'catalog.json':'a8c8d85f33890d806c6b6877ee60ef4ffed1a5bd3fd03a0924cd566a40fa7d09'}
for folder, pins in [('provider_v1', PROVIDER_PINS), ('module_lifecycle_v1', MODULE_PINS)]:
    for name, sha in pins.items(): launcher.checked(ROOT.parent / folder / name, sha)
p = launcher.load_checked('_ct40_provider', ROOT.parent / 'provider_v1/validate_provider.py', PROVIDER_PINS['validate_provider.py'])
m = launcher.load_checked('_ct40_module', ROOT.parent / 'module_lifecycle_v1/validate_module_lifecycle.py', MODULE_PINS['validate_module_lifecycle.py'])
c, common, need, Rejection, cap = p.c, p.common, p.need, p.Rejection, p.cap
OWNER = 'BP02-ProviderLifecycle'
ROLE_OWNER = dict(authorization='BP03-Authorization', admission='BP02-TestAdmission',
 trust='BP03-Provenance', credential='BP03-Credential', security='BP03-Security',
 isolation='BP03-Isolation', data='BP03R2-Data', binding=OWNER, integration='BP02-ServiceIntegration',
 module='BP02-ModuleLifecycle', capacity='BP04-Capacity', lease='BP04-ResourceLifecycle',
 fencing='BP04-ResourceLifecycle', dispatchability='BP02-Dispatchability',
 final_authorization='BP03-Authorization', physical='BP04-ResourceLifecycle', retained_data='BP03R2-Data')
NO_GRANTS = {k: False for k in ('operation_authorized','work_dispatched','lease_created','capacity_allocated',
 'credential_released','formal_admission','qualification','platform_gate','contract_issued',
 'production_durability','deployment_approval','production_readiness','production_approval')}

def same(a, b):
    if type(a) is not type(b): return False
    if type(a) is dict:
        return len(a) == len(b) and all(same(x, y) and same(a[x], b[y])
            for x, y in zip(sorted(a, key=repr), sorted(b, key=repr)))
    if type(a) in (list, tuple): return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def ordered(values): return sorted(values, key=common.canonical_json)
def command_digest(config, request): return c.digest([config, request])
def contract_inputs():
    digests = {}
    for name in ('run.py', 'validate_provider_lifecycle.py', 'schemas/provider_lifecycle.schema.json', 'catalog.json'):
        path = ROOT / name
        need(not any(p.is_symlink() for p in (path, *path.parents)) and path.is_file(), 'contract-path')
        raw = path.read_bytes(); need(len(raw) <= 1024 * 1024, 'contract-size')
        digests[name] = hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        contract_revision='ct40-unissued-provider-lifecycle-v1', contract_digest=c.digest(digests))

def authority(role, purpose):
    owner = 'BP02-FormalAdmission' if role == 'admission' and purpose == 'formal' else ROLE_OWNER[role]
    return dict(kind='input-authority', id=owner, revision='1', digest=c.digest(['ct40.protected-owner', owner]))


def roles(action, deployment=None):
    if action in ('deactivate', 'drain'): return ['authorization']
    if action == 'stop': return ['authorization', 'physical', 'retained_data', 'fencing']
    result = ['authorization', 'admission', 'trust', 'credential', 'security', 'isolation', 'data', 'binding',
              'module' if deployment == 'package' else 'integration']
    if action in ('activate', 'consume'): result += ['capacity', 'lease', 'fencing']
    if action == 'consume': result += ['dispatchability', 'final_authorization']
    return result


def module_cut(proof):
    if proof is None: return None
    return c.digest([c.digest(proof['config']), [c.digest(x) for x in proof['history']], c.digest(proof['receipt'])])


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/provider_lifecycle.schema.json')
        need(data.get('$id') == 'urn:veronica:ct40:unissued:provider-lifecycle'
             and data.get('$schema') == common.DIALECT, 'schema-identity')
        def inspect(x):
            if type(x) is dict:
                need(not any(k in x for k in ('format', '$dynamicRef', '$dynamicAnchor')), 'schema-feature')
                if '$ref' in x: need(x['$ref'].startswith('#/$defs/') and x['$ref'][8:] in data['$defs'], 'schema-reference')
                for child in x.values(): inspect(child)
            elif type(x) is list:
                for child in x: inspect(child)
        inspect(data); c.Draft202012Validator.check_schema(data)
        registry = c.Registry(retrieve=c.no_retrieve).with_resource(data['$id'], c.Resource.from_contents(data))
        self.validator = c.Draft202012Validator(data, registry=registry)
    def check(self, value, definition):
        if definition == 'envelope' and type(value) is dict and value.get('module') is not None:
            cut = value['module']
            need(type(cut) is dict and set(cut) == {'config', 'history', 'receipt'} and type(cut['history']) is list and len(cut['history']) <= 64, 'module-shape')
            common.json_value(cut['config']); common.json_value(cut['receipt'])
            for item in cut['history']: common.json_value(item)
            common.json_value({k: v for k, v in value.items() if k != 'module'})
        else: common.json_value(value)
        c.labels(value)
        def strict(x):
            need(type(x) is not float, 'integer-only')
            if type(x) is dict:
                for child in x.values(): strict(child)
            elif type(x) is list:
                for child in x: strict(child)
        strict(value)
        need(definition in self.validator.schema['$defs'], 'schema-definition')
        v = self.validator.evolve(schema={'$ref': self.validator.schema['$id'] + '#/$defs/' + definition})
        need(next(v.iter_errors(value), None) is None, 'schema')


class SimulatedCrash(RuntimeError):
    def __init__(self, committed):
        self.committed = committed
        super().__init__('response lost' if committed else 'pre-commit failure')


class Model:
    def __init__(self, config, history=(), schemas=None):
        self.schemas = schemas or Schemas(); self.schemas.check(config, 'config')
        need(config['inputs'] == contract_inputs(), 'architecture-contract-inputs')
        lineage = c.reuse.Snapshot(config['lineage'], c.reuse.Schemas())
        lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']['kind'] == 'principal' and lineage.actor_scope(config['actor']) == config['scope'], 'actor-scope')
        need(config['capability']['lineage'] == config['lineage'], 'capability-lineage')
        p.Database(config['provider'], config['capability'], p.Schemas())
        for field, kind in dict(fixture='test-fixture', purpose='test-purpose', cleanup_owner='cleanup-owner', reconciliation_owner='reconciliation-owner').items():
            need(config['test_context'][field]['kind'] == kind, 'test-context-kind')
        need(config['test_context']['limits']['resources']['kind'] == 'resource-limits', 'test-limits-kind')
        need(config['environment']['kind'] == ('test-environment' if config['purpose'] == 'restricted-test' else 'formal-environment'), 'environment-purpose')
        need(config['policy']['kind'] == 'provider-policy' and config['clock']['kind'] == 'clock', 'config-kind')
        for name in (config['provider_id'], config['epoch']): common.identity_parts(['ct40.fixture', 'protected', name])
        self.config = copy.deepcopy(config); self.config_digest = c.digest(config)
        self._records = {}; self._bindings = {}; self._history = []; self._replays = {}; self._input_cut = []
        self._head = None; self._now = 0; self._configuration = None; self._configuration_head = None; self._revision = None
        self._activation = None; self._reservation = None; self._use_enabled = False; self._configured = False
        self._guard_heads = {}; self._sources = {}; self._source_outcomes = {}; self._source_subjects = {}
        self._module_history = []; self._module_identity = None; self._instances = set(); self._last_fence = None
        for ref in c.walk_refs(config): self._bind(ref)
        need(type(history) in (list, tuple) and len(history) <= 64, 'history-limit')
        for e in history:
            size = len(self._history); self._execute(e)
            need(len(self._history) == size + 1, 'duplicate-history-command')

    def _view(self): return {k: v for k, v in self.__dict__.items() if k != 'schemas'}
    def _integrity(self): need(same(self._view(), Model(self.config, self._history, self.schemas)._view()), 'owned-state-integrity')
    def snapshot(self): self._integrity(); return copy.deepcopy(self._view())
    def history(self): self._integrity(); return copy.deepcopy(self._history)
    def resolve(self, ref, kind=None): self._integrity(); return copy.deepcopy(self._resolve(ref, kind))
    def _resolve(self, ref, kind=None):
        self.schemas.check(ref, 'ref'); row = self._records.get(c.key(ref))
        need(row is not None and same(row['ref'], ref) and (kind is None or ref['kind'] == kind), 'owned-reference')
        return row['payload']
    def _bind(self, ref):
        self.schemas.check(ref, 'ref'); old = self._bindings.get(c.key(ref))
        need(old is None or old == ref['digest'], 'reference-rebind')
        self._bindings[c.key(ref)] = ref['digest']
    def _store(self, row):
        self.schemas.check(row, 'record'); ref = row['ref']
        need(same(row, c.record(ref['kind'], ref['id'], row['payload'], ref['revision'])), 'record-digest')
        for r in c.walk_refs(row): self._bind(r)
        old = self._records.get(c.key(ref)); need(old is None or same(old, row), 'record-conflict')
        self._records[c.key(ref)] = copy.deepcopy(row); need(len(self._records) <= 1536, 'fact-limit')
        return copy.deepcopy(ref)
    def _append(self, kind, body, q):
        return self._store(c.record(kind, c.digest(['ct40', self.config_digest, kind, q['idempotency']]), body))
    def _decision(self, q, outcome, **extra):
        kind = 'provider-configuration-decision' if q['action'] in ('configure', 'deactivate') else 'provider-activation-decision' if q['action'] != 'consume' else 'provider-use-evaluation'
        return self._append(kind, dict(issuer=OWNER, action=q['action'], scope=q['scope'], environment=q['environment'],
            purpose=q['purpose'], request_digest=command_digest(self.config_digest, q), inputs=copy.deepcopy(self._input_cut), outcome=outcome, **extra), q)

    def _configuration_body(self, row):
        body = row['payload']; self.schemas.check(body, 'configuration')
        need(row['ref']['kind'] == 'provider-configuration' and row['ref']['id'] == self.config['provider_id'], 'configuration-identity')
        need(body['scope'] == self.config['scope'], 'configuration-scope')
        db = p.Database(self.config['provider'], self.config['capability'], p.Schemas())
        binding = p.binding(db, body['binding'])
        need(body['definition'] == binding['definition'] and body['configuration_inputs'] == binding['configurations'], 'configuration-binding')
        bound = cap.scope(db.cap, binding['scope'])
        db.cap.lineage.contraction(bound['value'], body['scope'])
        need(body['profiles'] == ordered([x['surface'] for x in binding['surfaces']]), 'exact-supported-profiles')
        for field, kind in dict(endpoint='protected-endpoint', transport='protected-transport').items():
            need(body[field]['kind'] == kind, 'protected-implementation-reference')
        need(body['credentials'] == ordered(body['credentials']) and len({c.key(x['credential']) for x in body['credentials']}) == len(body['credentials']), 'credential-set')
        for item in body['credentials']:
            need(item['credential']['kind'] == 'credential-ref' and item['purpose']['kind'] == 'credential-purpose', 'credential-reference-purpose')
        d = body['deployment']
        if d['kind'] == 'service':
            service = p.native(db, binding['service'], 'external-provider-service')
            need(d['integration'] == service['integration'], 'service-integration')
        else:
            for field, kind in dict(package='module-package', contract='contract-interface', module_configuration='module-configuration').items():
                need(d[field]['kind'] == kind, 'package-deployment')
        return body

    def _target(self, q):
        return q['data']['configuration']['payload'] if q['action'] == 'configure' else self._resolve(q['data']['configuration'] if q['action'] == 'activate' else self._configuration)
    def _target_ref(self, q):
        return q['data']['configuration']['ref'] if q['action'] == 'configure' else q['data']['configuration'] if q['action'] == 'activate' else self._configuration
    def _activation_body(self): return self._resolve(self._reservation, 'provider-activation-decision') if self._reservation else None
    def source_subject(self, role, q):
        # Also used by fixture builders; callers cannot select or omit this binding.
        if role == 'authorization': return dict(command=command_digest(self.config_digest, q))
        if role in ('physical', 'retained_data'): return dict(activation=self._reservation, receipt=q['data']['receipt']['ref'])
        if role in ('capacity', 'lease', 'fencing'):
            d = q['data'] if q['action'] == 'activate' else self._activation_body()
            return dict(configuration=d['configuration'], instance=d['instance']['ref'] if q['action'] == 'activate' else d['instance'], resource=d['resource'])
        if role in ('dispatchability', 'final_authorization'):
            return dict(activation=q['data']['activation'], operation=q['data']['operation'], payload_digest=q['data']['payload_digest'])
        if role == 'module': return dict(cut=q['module_cut'], configuration=self._target_ref(q))
        return dict(configuration=self._target_ref(q), test_context=self.config['test_context'])

    def _guards(self, e, required):
        q = e['request']; by_role = {}; verdicts = {}
        for row in e['guards']:
            self.schemas.check(row['payload'], 'guard'); g = row['payload']; role = g['role']
            need(role in required and role not in by_role, 'guard-role-closure')
            a = authority(role, q['purpose'])
            need(g['authority'] == a and g['issuer'] == a['id'], 'guard-owner')
            need(g['config_digest'] == self.config_digest and g['command_digest'] == command_digest(self.config_digest, q) and g['purpose'] == q['purpose'], 'guard-binding')
            head = self._guard_heads.get(role)
            need(g['previous'] == head and row['ref']['kind'] == 'provider-input'
                 and row['ref']['id'] == c.digest(['ct40.input', self.config_digest, role])
                 and int(row['ref']['revision']) == (int(head['revision']) + 1 if head else 1), 'guard-current-chain')
            source = g['source']; kind = ('minimum-test-admission' if q['purpose'] == 'restricted-test' else 'formal-admission') if role == 'admission' else {'lease':'lease-decision','fencing':'fencing-token','capacity':'capacity-decision'}.get(role, 'provider-' + role + '-input')
            need(source['kind'] == kind and source['id'] == c.digest(['ct40.source', self.config_digest, role]), 'source-identity')
            need(g['observed_at'] < g['expires_at'], 'guard-validity')
            subject = self.source_subject(role, q); key = (role, c.key(source)); known = self._source_subjects.get(key)
            need(known is None or same(known, subject), 'source-subject-rebind')
            self._source_subjects[key] = copy.deepcopy(subject)
            known = self._source_outcomes.get(c.key(source)); previous = self._sources.get(role)
            need(known is None or known == g['outcome'], 'source-equivocation')
            stale = previous is not None and int(source['revision']) < int(previous['revision'])
            verdicts[role] = 'unknown' if stale or not g['observed_at'] <= self._now < g['expires_at'] else g['outcome']
            self._store(row); self._guard_heads[role] = row['ref']; self._source_outcomes[c.key(source)] = g['outcome']
            if not stale: self._sources[role] = source
            by_role[role] = row
        for role in required:
            if role not in verdicts: verdicts[role] = 'unknown'
        if q['purpose'] == 'formal' and 'admission' in required: verdicts['admission'] = 'unknown'
        result = 'unresolved' if 'unknown' in verdicts.values() else 'denied' if 'refuse' in verdicts.values() else 'allowed'
        return result, by_role
    def _source(self, guards, role): return guards[role]['payload']['source'] if role in guards else None

    def _module(self, e, body):
        try: return self._module_checked(e, body)
        except m.Rejection as error: common.reject(error.layer, 'module-' + error.code)

    def _module_checked(self, e, body):
        proof = e['module']; q = e['request']
        if body['deployment']['kind'] != 'package':
            need(proof is None, 'unexpected-module-cut'); return True
        if proof is None: return False
        cfg = proof['config']; history = proof['history']
        identity = c.digest(cfg)
        need(self._module_identity in (None, identity), 'module-identity-drift')
        need(len(history) >= len(self._module_history) and same(history[:len(self._module_history)], self._module_history), 'module-history-rollback')
        # Reconstruct the complete pinned owner history once. This new local model
        # is never exposed or mutated; private reads avoid repeated reconstruction.
        model = m.Model(cfg, history); view = model._view(); receipt = proof['receipt']
        need(history and history[-1]['request']['action'] == 'consume', 'module-fresh-consume')
        expected = view['_replays'][history[-1]['request']['idempotency']]['result']
        need(same(receipt, expected) and receipt['current'] == view['_head'], 'module-current-receipt')
        decision = model._resolve(receipt['decision'])
        for field in ('actor', 'scope', 'environment', 'purpose', 'clock', 'epoch', 'test_context'):
            need(same(cfg[field], self.config[field]), 'module-context')
        need(view['_now'] == q['now'], 'module-current-time')
        self._module_identity = identity; self._module_history = copy.deepcopy(history)
        if decision['outcome'] != 'usable' or view['_enabled'] is None or view['_pending'] is not None: return False
        installation = model._resolve(view['_installed'], 'module-installation')
        d = body['deployment']
        need(installation['binding'] == dict(package=d['package'], contract=d['contract'], configuration=d['module_configuration']), 'module-deployment')
        package = model._resolve(d['package']); definition = model._resolve(package['definition'])
        need(all(s in definition['surfaces'] for s in body['profiles']), 'module-supplied-profiles')
        return True

    def _positive_inputs(self, e):
        q = e['request']; body = self._target(q)
        result, guards = self._guards(e, roles(q['action'], body['deployment']['kind']))
        if not self._module(e, body): result = 'unresolved'
        return result, guards

    def _configure(self, e):
        q = e['request']; d = q['data']; row = d['configuration']
        need(d['previous_configuration'] == self._revision and d['previous_decision'] == self._configuration_head, 'configuration-predecessor')
        self._configuration_body(row)
        need(int(row['ref']['revision']) == (int(self._revision['revision']) + 1 if self._revision else 1), 'configuration-revision')
        result, guards = self._positive_inputs(e)
        # Preserve an immutable configuration subject even if its current activation was refused.
        self._store(row); self._revision = row['ref']
        decision = self._decision(q, 'active' if result == 'allowed' else result, configuration=row['ref'],
                                  previous=self._configuration_head, admission=self._source(guards, 'admission'))
        if result == 'allowed':
            self._configuration = row['ref']; self._configuration_head = decision; self._configured = True
            self._use_enabled = False  # New config never retargets the existing instance.
        return decision

    def _activate(self, e):
        q = e['request']; d = q['data']; row = d['instance']; body = self._target(q)
        need(d['configuration'] == self._configuration and d['configuration_decision'] == self._configuration_head
             and d['previous_activation'] == self._activation, 'activation-predecessor')
        self.schemas.check(row['payload'], 'instance'); i = row['payload']
        need(row['ref']['kind'] == 'provider-instance' and row['ref']['revision'] == '1', 'instance-identity')
        need(i == dict(issuer=OWNER, configuration=d['configuration'], binding=body['binding'], resource=d['resource'],
             scope=q['scope'], environment=q['environment'], purpose=q['purpose']), 'instance-binding')
        need(d['resource']['kind'] == 'provider-resource', 'resource-kind')
        result, guards = self._positive_inputs(e)
        if not self._configured or self._reservation is not None or c.slot(row['ref']) in self._instances: result = 'unresolved'
        admission = self._resolve(self._configuration_head).get('admission')
        if d['admission'] != admission or self._source(guards, 'admission') != admission: result = 'unresolved'
        for role in ('capacity', 'lease', 'fencing'):
            if d[role] != self._source(guards, role): result = 'unresolved'
        if self._last_fence is not None and int(d['fencing']['revision']) <= int(self._last_fence['revision']): result = 'unresolved'
        extra = {k: v for k, v in d.items() if k not in ('instance', 'previous_activation')}
        decision = self._decision(q, 'active' if result == 'allowed' else result, **extra,
                                  binding=body['binding'], instance=row['ref'], previous=self._activation)
        if result == 'allowed':
            self._store(row); self._instances.add(c.slot(row['ref'])); self._activation = decision
            self._reservation = decision; self._use_enabled = True; self._last_fence = d['fencing']
        return decision

    def _reduce(self, e):
        q = e['request']; d = q['data']; action = q['action']
        if action == 'deactivate':
            need(d['configuration'] == self._configuration and d['previous_decision'] == self._configuration_head, 'configuration-predecessor')
        else: need(self._reservation is not None and d['activation'] == self._activation, 'activation-predecessor')
        result, guards = self._guards(e, roles(action))
        if action == 'stop':
            row = d['receipt']; self.schemas.check(row['payload'], 'physical'); r = row['payload']; a = self._activation_body()
            need(row['ref']['kind'] == 'provider-physical-result' and r['activation'] == self._reservation
                 and all(r[k] == a[k] for k in ('instance', 'resource', 'fencing')), 'physical-binding')
            need(r['observed_at'] < r['expires_at'], 'physical-validity'); self._store(row)
            if not r['observed_at'] <= self._now < r['expires_at'] or self._source(guards, 'fencing') != a['fencing']: result = 'unresolved'
            if r['effects'] != 'clear' or r['cleanup'] != 'complete' or r['stopped'] != 'proven': result = 'unresolved'
        outcome = ('draining' if action == 'drain' else 'inactive') if result == 'allowed' else result
        decision = self._decision(q, outcome, previous=self._configuration_head if action == 'deactivate' else self._activation,
                                  configuration=self._configuration if action == 'deactivate' else self._activation_body()['configuration'],
                                  activation=self._reservation, cleanup_proven=action == 'stop' and result == 'allowed')
        if result == 'allowed':
            self._use_enabled = False
            if action == 'deactivate': self._configuration_head = decision; self._configured = False
            else:
                self._activation = decision
                if action == 'stop': self._reservation = None
        elif action == 'stop': self._use_enabled = False
        return decision

    def _consume(self, e):
        q = e['request']; d = q['data']
        need(self._reservation is not None and d['activation'] == self._activation, 'activation-predecessor')
        need(d['operation']['kind'] == 'provider-operation', 'operation-kind')
        result, guards = self._positive_inputs(e); a = self._activation_body()
        if not self._use_enabled or not self._configured or self._activation != self._reservation: result = 'unresolved'
        if self._configuration != a['configuration'] or self._configuration_head != a['configuration_decision']: result = 'unresolved'
        for role in ('admission', 'capacity', 'lease', 'fencing'):
            if self._source(guards, role) != a[role]: result = 'unresolved'
        if result != 'allowed': self._use_enabled = False
        return self._decision(q, 'eligible' if result == 'allowed' else result, activation=self._activation,
                              operation=d['operation'], payload_digest=d['payload_digest'])

    def _execute(self, envelope):
        self.schemas.check(envelope, 'envelope'); q = envelope['request']; action = q['action']
        self.schemas.check(q['data'], action)
        for row in envelope['guards']: self.schemas.check(row['payload'], 'guard')
        need(same(q['inputs'], ordered([dict(role=row['payload']['role'], source=row['payload']['source'])
             for row in envelope['guards']])), 'request-input-cut')
        need(q['module_cut'] == module_cut(envelope['module']), 'module-cut-binding')
        if action in ('deactivate', 'drain', 'stop'): need(envelope['module'] is None, 'unexpected-module-cut')
        replay = self._replays.get(q['idempotency'])
        if replay is not None:
            need(same(envelope, replay['envelope']), 'idempotency-payload-conflict'); return copy.deepcopy(replay['result'])
        need(len(self._history) < 64, 'history-limit')
        self._input_cut = ordered([row['ref'] for row in envelope['guards']])
        for key in ('actor', 'scope', 'environment', 'purpose', 'policy', 'clock', 'epoch'):
            need(same(q[key], self.config[key]), 'request-binding')
        need(q['expected'] == self._head, 'expected-current'); need(q['now'] >= self._now, 'clock-rollback'); self._now = q['now']
        for ref in c.walk_refs(q): self._bind(ref)
        if action == 'configure': output = self._configure(envelope)
        elif action == 'activate': output = self._activate(envelope)
        elif action == 'consume': output = self._consume(envelope)
        else: output = self._reduce(envelope)
        publication = self._append('provider-publication-intent', dict(issuer=OWNER, decision=output,
            request_digest=command_digest(self.config_digest, q), delivery='untransported'), q)
        self._head = self._append('provider-command', dict(config=self.config_digest, previous=self._head,
            request=q, inputs=copy.deepcopy(self._input_cut), decision=output, publication=publication), q)
        result = dict(current=self._head, decision=output, publication=publication, **NO_GRANTS)
        self._history.append(copy.deepcopy(envelope)); self._replays[q['idempotency']] = dict(envelope=copy.deepcopy(envelope), result=copy.deepcopy(result))
        return copy.deepcopy(result)

    def apply(self, envelope, fail_at=None):
        need(fail_at in (None, 'before_commit', 'after_commit'), 'fault-hook'); self._integrity()
        staged = copy.deepcopy(self); result = staged._execute(envelope)
        if fail_at == 'before_commit': raise SimulatedCrash(False)
        self.__dict__ = staged.__dict__
        if fail_at == 'after_commit': raise SimulatedCrash(True)
        return result

    def status(self):
        self._integrity()
        return copy.deepcopy(dict(configuration_revision=self._revision, configuration=self._configuration, configuration_decision=self._configuration_head,
            activation=self._activation, reserved_activation=self._reservation, resource_reserved=self._reservation is not None,
            now=self._now, **NO_GRANTS))  # Historical refs, never fresh eligibility.


SOURCE_SPEC = (
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Scope and authority','## Module content and installation'),
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Restricted test admission, qualification and formal governance',None),
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Provider configuration and activation','## Skill lifecycle and interoperability'),
 ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md','e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d','## Provider definition external service and binding references','## Artifact identity lineage lifecycle and eligibility'),
 ('00_ARCHITECTURE_BASELINE.md','55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399','### Common canonical rules','## Contract stability boundary'),
 ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md','138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25','## Logical context and fact authority matrix','## Kernel Admission Matrix'),
 ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md','d64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45','## Scope and authority','## Commercial source facts and verified projections'),
 ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md','ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7','## Immutable append and versioned-current discipline','## Publication and incoming application'),
 ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md','ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7','## Resource lifecycle, Lease, fencing, and time','## Platform events and operability'),
 ('DECISIONS.md','e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7','<!-- ADR-CANONICAL-START:ADR-BP02R3-001-R1 -->','<!-- ADR-CANONICAL-END:ADR-BP02R3-001-R1 -->'))


def check_source():
    catalog = common.read_json(ROOT / 'catalog.json')
    need(catalog['revision'] == launcher.REVISION and len(catalog['sources']) == len(SOURCE_SPEC), 'catalog-revision')
    for row, (name, sha, start, end) in zip(catalog['sources'], SOURCE_SPEC):
        content = start + launcher.checked(launcher.BLUEPRINT / name, sha).decode().split(start, 1)[1]
        if end: content = content.split(end, 1)[0]
        need(row == dict(member=name, sha256=sha, start=start, end=end, content=content), 'source-projection-drift')


if __name__ == '__main__':
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True); parser.parse_args()
    check_source(); sys.path.insert(0, str(ROOT / 'tests')); from test_provider_lifecycle_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
