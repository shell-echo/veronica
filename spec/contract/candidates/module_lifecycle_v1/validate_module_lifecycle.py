#!/usr/bin/env python3
"""CT39 finite Module lifecycle oracle. No installer, owner gateway, or formal grant."""
import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import run as launcher

ROOT = Path(__file__).resolve().parent
CAP_PINS = {
    'run.py': 'e9084a732dae51b602f838cb62a41b783a40dcde4c27bd98b7f7ab8a9f2f8fad',
    'schemas/capability.schema.json': '8fd693983eb704fee6137165ad93471ccb8ca6c3258c75d46efc3f98c6332803',
    'validate_capability.py': 'a941b0ba5f674ec0e28a50bd66110336833efa3e46707b4c4bf9530c36602e67'}
for name, sha in CAP_PINS.items(): launcher.checked(ROOT.parent / 'capability_v1' / name, sha)
cap = launcher.load_checked('_ct39_capability', ROOT.parent / 'capability_v1/validate_capability.py', CAP_PINS['validate_capability.py'])
c, common, need, Rejection = cap.c, cap.common, cap.need, cap.Rejection
OWNER = 'BP02-ModuleLifecycle'
ROLE_OWNER = dict(authorization='BP03-Authorization', admission='BP02-TestAdmission',
    trust='BP03-Provenance', credential='BP03-Credential', security='BP03-Security', isolation='BP03-Isolation', data='BP03R2-Data',
    physical='BP04-ModulePhysical', retained_data='BP03R2-Data',
    migration=OWNER, compatibility=OWNER, cutover='BP04-ModulePhysical', fencing='BP04-ModulePhysical')
NO_GRANTS = {k: False for k in ('operation_authorized', 'provider_activation', 'code_executed',
    'formal_admission', 'qualification', 'platform_gate', 'contract_issued', 'production_durability',
    'deployment_approval', 'production_readiness', 'production_approval')}
DATA = dict(define='publish_definition', package='publish_package', begin='begin', finish='finish', reconcile='finish',
            enable='lifecycle', disable='lifecycle', consume='lifecycle')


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
    for name in ('run.py', 'validate_module_lifecycle.py', 'schemas/module_lifecycle.schema.json', 'catalog.json'):
        path = ROOT / name
        need(not any(p.is_symlink() for p in (path, *path.parents)) and path.is_file(), 'contract-path')
        raw = path.read_bytes(); need(len(raw) <= 1024 * 1024, 'contract-size')
        digests[name] = hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        contract_revision='ct39-unissued-module-lifecycle-v1', contract_digest=c.digest(digests))

def authority(role, purpose):
    owner = 'BP02-FormalAdmission' if role == 'admission' and purpose == 'formal' else ROLE_OWNER[role]
    return dict(kind='input-authority', id=owner, revision='1', digest=c.digest(['ct39.protected-owner', owner]))


def roles(action, operation=None):
    if action in ('define', 'package'): return ['authorization']
    if action == 'disable': return ['authorization']
    if action == 'reconcile': return ['authorization', 'physical', 'retained_data', 'fencing']
    if operation == 'uninstall' and action in ('begin', 'finish'):
        return ['authorization', 'fencing', 'retained_data'] + (['physical'] if action == 'finish' else [])
    result = ['authorization', 'admission', 'trust', 'credential', 'security', 'isolation', 'data']
    if action in ('begin', 'finish'): result += ['fencing']
    if action == 'finish': result += ['physical']
    if operation in ('upgrade', 'rollback'): result += ['migration', 'compatibility', 'cutover']
    return result


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/module_lifecycle.schema.json')
        need(data.get('$id') == 'urn:veronica:ct39:unissued:module-lifecycle'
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
        common.json_value(value); c.labels(value)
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
        for field, kind in dict(fixture='test-fixture', purpose='test-purpose', cleanup_owner='cleanup-owner', reconciliation_owner='reconciliation-owner').items():
            need(config['test_context'][field]['kind'] == kind, 'test-context-kind')
        need(config['test_context']['limits']['resources']['kind'] == 'resource-limits', 'test-limits-kind')
        lineage = c.reuse.Snapshot(config['lineage'], c.reuse.Schemas())
        lineage.scope(config['scope']); lineage.actor(config['actor'])
        need(config['scope']['kind'] == 'principal' and lineage.actor_scope(config['actor']) == config['scope'], 'actor-scope')
        db = cap.Database(config['capability'], cap.Schemas())
        need(config['capability']['lineage'] == config['lineage'], 'capability-lineage')
        need(config['environment']['kind'] == 'test-environment' if config['purpose'] == 'restricted-test'
             else config['environment']['kind'] == 'formal-environment', 'environment-purpose')
        need(config['policy']['kind'] == 'module-policy' and config['clock']['kind'] == 'clock', 'config-kind')
        for name in (config['module_id'], config['location'], config['epoch']): common.identity_parts(['ct39.fixture', 'protected', name])
        self.config = copy.deepcopy(config); self.config_digest = c.digest(config)
        self._records = {}; self._bindings = {}; self._history = []; self._replays = {}
        self._head = None; self._now = 0; self._definition = None
        self._guard_heads = {}; self._sources = {}; self._source_outcomes = {}; self._source_subjects = {}; self._fence = None
        self._installed = None; self._enabled = None; self._pending = None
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
        self._records[c.key(ref)] = copy.deepcopy(row); need(len(self._records) <= 1024, 'fact-limit')
        return copy.deepcopy(ref)
    def _append(self, kind, body, q):
        return self._store(c.record(kind, c.digest(['ct39', self.config_digest, kind, q['idempotency']]), body))
    def _decision(self, q, outcome, **extra):
        return self._append('module-decision', dict(issuer=OWNER, action=q['action'], scope=q['scope'],
            environment=q['environment'], location=q['location'], purpose=q['purpose'],
            request_digest=command_digest(self.config_digest, q), outcome=outcome, **extra), q)

    def _admission_binding(self, q):
        if q['action'] == 'begin': return q['data']['target']
        if q['action'] == 'finish': return self._resolve(q['data']['intent'], 'module-intent')['binding']['target']
        if q['action'] in ('enable', 'consume'): return self._installed_body()['binding']
        common.reject('semantic', 'subject-action')

    def _guards(self, e, required):
        q = e['request']; by_role = {}; verdicts = {}
        for row in e['guards']:
            self.schemas.check(row['payload'], 'guard'); g = row['payload']; role = g['role']
            need(role in required and role not in by_role, 'guard-role-closure')
            expected_authority = authority(role, q['purpose'])
            need(g['authority'] == expected_authority and g['issuer'] == expected_authority['id'], 'guard-owner')
            need(g['config_digest'] == self.config_digest and g['command_digest'] == command_digest(self.config_digest, q)
                 and g['purpose'] == q['purpose'], 'guard-binding')
            head = self._guard_heads.get(role)
            need(g['previous'] == head and row['ref']['kind'] == 'module-input'
                 and row['ref']['id'] == c.digest(['ct39.input', self.config_digest, role])
                 and int(row['ref']['revision']) == (int(head['revision']) + 1 if head else 1), 'guard-current-chain')
            source = g['source']; kind = ('minimum-test-admission' if q['purpose'] == 'restricted-test' else 'formal-admission') if role == 'admission' else 'module-' + role + '-input'
            need(source['kind'] == kind and source['id'] == c.digest(['ct39.source', self.config_digest, role]), 'source-identity')
            need(g['observed_at'] < g['expires_at'], 'guard-validity')
            if role in ('admission', 'trust'):
                target = self._admission_binding(q)
                subject = target if role == 'admission' else dict(package=target['package'])
                key = (role, c.key(source)); known_subject = self._source_subjects.get(key)
                need(known_subject is None or same(known_subject, subject),
                     'admission-subject-rebind' if role == 'admission' else 'provenance-subject-rebind')
                self._source_subjects[key] = copy.deepcopy(subject)
            previous = self._sources.get(role); known = self._source_outcomes.get(c.key(source))
            need(known is None or known == g['outcome'], 'source-equivocation')
            stale = previous is not None and int(source['revision']) < int(previous['revision'])
            verdicts[role] = ('unknown' if stale or not g['observed_at'] <= self._now < g['expires_at'] else g['outcome'])
            self._store(row); self._guard_heads[role] = row['ref']; self._source_outcomes[c.key(source)] = g['outcome']
            if not stale: self._sources[role] = source
            by_role[role] = row
        for role in required:
            if role not in verdicts: verdicts[role] = 'unknown'
        # No accepted formal Gate Contract exists: external assertions cannot fill that gap.
        if q['purpose'] == 'formal' and 'admission' in required: verdicts['admission'] = 'unknown'
        result = 'unresolved' if 'unknown' in verdicts.values() else 'denied' if 'refuse' in verdicts.values() else 'allowed'
        return result, by_role

    def _definition_body(self, row):
        p = row['payload']; self.schemas.check(p, 'definition')
        need(row['ref']['kind'] == 'module-definition' and row['ref']['id'] == self.config['module_id'], 'definition-identity')
        need(p['module_id'] == self.config['module_id'] and p['scope'] == self.config['scope'], 'definition-scope')
        db = cap.Database(self.config['capability'], cap.Schemas())
        for surface in p['surfaces']:
            ns = cap.compound(db, surface)
            outer = cap.scope(db, ns['scope'])
            db.lineage.contraction(outer['value'], p['scope'])
        for key in ('surfaces', 'consumers', 'host_interfaces', 'contract_interfaces', 'dependencies'):
            need(p[key] == ordered(p[key]) and len({common.canonical_json(x) for x in p[key]}) == len(p[key]), 'definition-set')
        need(len({x['id'] for x in p['dependencies']}) == len(p['dependencies']), 'dependency-id')
        for d in p['dependencies']:
            need(d['supported'] == ordered(d['supported']) and len({c.key(r) for r in d['supported']}) == len(d['supported']), 'supported-set')
            need(all(r['kind'] == 'module-dependency' and r['id'] == d['id'] for r in d['supported']), 'supported-kind')
        for field, kind in dict(upgrade_policy='module-upgrade-policy', migration_policy='module-migration-policy',
                               exit_policy='module-exit-policy', security_classification='security-classification').items():
            need(p[field]['kind'] == kind, 'definition-policy-kind')
        need(all(r['kind'] == 'consumer' for r in p['consumers']) and all(r['kind'] == 'host-interface' for r in p['host_interfaces'])
             and all(r['kind'] == 'contract-interface' for r in p['contract_interfaces']), 'definition-interface-kind')
        return p

    def _package_body(self, row, dependencies):
        p = row['payload']; self.schemas.check(p, 'package')
        need(row['ref']['kind'] == 'module-package' and row['ref']['id'] == self.config['module_id'], 'package-identity')
        definition = self._resolve(p['definition'], 'module-definition')
        need(p['files'] == sorted(p['files'], key=lambda x: x['path']), 'file-order')
        paths = []; files = []
        for file in p['files']:
            path = file['path']; parts = path.split('/')
            need(not PurePosixPath(path).is_absolute() and all(part not in ('', '.', '..') for part in parts)
                 and all(ch.isascii() and (ch.isalnum() or ch in '/._-') for ch in path), 'inert-file-path')
            raw = bytes.fromhex(file['hex'])
            need(file['length'] == len(raw) and file['digest'] == 'sha256:' + hashlib.sha256(raw).hexdigest(), 'file-integrity')
            paths.append(path.lower()); files.append({k: v for k, v in file.items() if k != 'hex'})
        need(len(set(paths)) == len(paths) and not any(a.startswith(b + '/') for a in paths for b in paths if a != b), 'file-path-collision')
        need(p['length'] == sum(x['length'] for x in files) and p['content_digest'] == c.digest(files), 'package-content')
        need(p['length'] <= self.config['test_context']['limits']['max_bytes'], 'package-test-limit')
        for field, kind in dict(source='package-source', license='license-review', integrity='integrity-review', supply_chain='supply-chain-review', signature='package-signature').items():
            need((field == 'signature' and p[field] is None) or p[field]['kind'] == kind, 'package-review-kind')
        need(p['dependencies'] == ordered(p['dependencies']) and len({c.key(r) for r in p['dependencies']}) == len(p['dependencies']), 'dependency-roots')
        supported = {x['id']: x['supported'] for x in definition['dependencies']}
        need(len(p['dependencies']) == len(supported) and {r['id'] for r in p['dependencies']} == set(supported)
             and all(r in supported[r['id']] for r in p['dependencies']), 'unsupported-dependency')
        closure = {}
        for dep in dependencies:
            self.schemas.check(dep['payload'], 'dependency')
            need(dep['ref']['kind'] == 'module-dependency' and c.key(dep['ref']) not in closure, 'dependency-duplicate')
            self._store(dep); closure[c.key(dep['ref'])] = dep
            need(dep['payload']['requires'] == ordered(dep['payload']['requires']) and len({c.key(r) for r in dep['payload']['requires']}) == len(dep['payload']['requires']), 'dependency-edge-set')
        seen = set(); active = set()
        def visit(ref):
            key = c.key(ref); need(key not in active, 'dependency-cycle')
            need(key in closure and closure[key]['ref'] == ref, 'dependency-missing')
            if key in seen: return
            seen.add(key); active.add(key)
            for child in closure[key]['payload']['requires']: visit(child)
            active.remove(key)
        for dep in p['dependencies']: visit(dep)
        need(seen == set(closure), 'dependency-extra')
        return p

    def _publish(self, e):
        q = e['request']; field = 'definition' if q['action'] == 'define' else 'package'; row = q['data'][field]
        if field == 'definition':
            need(q['data']['previous_definition'] == self._definition, 'exact-definition-predecessor')
            self._definition_body(row)
            need(int(row['ref']['revision']) == (int(self._definition['revision']) + 1 if self._definition else 1), 'definition-revision')
        else: self._package_body(row, q['data']['dependencies'])
        result, _ = self._guards(e, roles(q['action']))
        if result == 'allowed':
            output = self._store(row)
            if field == 'definition': self._definition = output
            return self._decision(q, 'registered', subject=output)
        return self._decision(q, result, subject=row['ref'])

    def _binding(self, binding):
        p = self._resolve(binding['package'], 'module-package')
        self._resolve(p['definition'], 'module-definition')
        need(binding['contract']['kind'] == 'contract-interface' and binding['configuration']['kind'] == 'module-configuration', 'binding-kind')
        need(binding['contract'] in self._resolve(p['definition'])['contract_interfaces'], 'unsupported-contract')
        return p
    def _installed_body(self): return self._resolve(self._installed) if self._installed is not None else None
    def _admission(self, guards): return guards['admission']['payload']['source'] if 'admission' in guards else None
    def _fencing(self, guards): return guards['fencing']['payload']['source'] if 'fencing' in guards else None

    def _begin(self, e):
        q = e['request']; d = q['data']; op = d['operation']; self._binding(d['target'])
        current = self._installed_body()
        need(d['old_installation'] == self._installed, 'exact-installation-predecessor')
        need(d['old'] == (current['binding'] if current else None), 'operation-old-binding')
        if op == 'install': need(current is None and d['rollback_target'] is None, 'install-state')
        else:
            need(current is not None, 'installation-missing')
            if op == 'uninstall': need(d['target'] == d['old'] and d['rollback_target'] is None, 'uninstall-binding')
            else:
                need(d['target']['package'] != d['old']['package'] and d['rollback_target'] is not None, 'upgrade-binding')
                self._resolve(d['rollback_target'], 'module-package')
                need(d['rollback_target'] == (d['target']['package'] if op == 'rollback' else d['old']['package']), 'rollback-target')
                if op == 'rollback':
                    need(any(r['ref']['kind'] == 'module-installation' and r['payload']['binding']['package'] == d['target']['package']
                             for r in self._records.values()), 'rollback-history')
        result, guards = self._guards(e, roles('begin', op))
        if self._pending is not None: result = 'unresolved'
        fence = self._fencing(guards)
        if self._fence is not None and (fence is None or int(fence['revision']) <= int(self._fence['revision'])): result = 'unresolved'
        intent = None
        if result == 'allowed':
            intent = self._append('module-intent', dict(issuer=OWNER, binding=d, admission=current['admission'] if op == 'uninstall' else self._admission(guards),
                fencing=fence, scope=q['scope'], environment=q['environment'], location=q['location'], purpose=q['purpose'],
                request_digest=command_digest(self.config_digest, q)), q)
            self._pending = intent; self._fence = fence
            # Governed intent narrows new use before any executor/drain acknowledgement.
            self._enabled = None
        # Intent acceptance is local encoding, never an installed decision.
        return self._decision(q, 'pending' if intent else result, intent=intent, binding=d)

    def _finish(self, e):
        q = e['request']; d = q['data']; need(self._pending is not None and d['intent'] == self._pending, 'pending-intent')
        intent = self._resolve(self._pending, 'module-intent'); binding = intent['binding']; op = binding['operation']
        row = d['receipt']; r = row['payload']; self.schemas.check(r, 'receipt')
        need(row['ref']['kind'] == 'module-physical-result' and r['intent'] == self._pending
             and r['binding_digest'] == c.digest(intent) and r['fencing'] == intent['fencing'], 'physical-binding')
        need(r['observed_at'] < r['expires_at'], 'physical-validity')
        self._store(row)
        if q['action'] == 'reconcile': return self._reconcile(e, row, intent)
        result, guards = self._guards(e, roles('finish', op))
        if (op != 'uninstall' and self._admission(guards) != intent['admission']) or self._fencing(guards) != intent['fencing']: result = 'unresolved'
        if not r['observed_at'] <= self._now < r['expires_at']: result = 'unresolved'
        clear = r['effects'] == 'clear' and r['cleanup'] == 'complete' and r['no_dual_writer'] == 'proven'
        if not clear or r['physical'] == 'unknown': result = 'unresolved'
        success = r['physical'] == ('removed' if op == 'uninstall' else 'target-installed')
        installed = None
        if result == 'allowed' and clear and success:
            if op == 'uninstall': self._installed = None
            else:
                installed = self._append('module-installation', dict(issuer=OWNER, outcome='installed', binding=binding['target'],
                    admission=intent['admission'], intent=self._pending, physical_result=row['ref'],
                    previous=self._installed, scope=q['scope'], purpose=q['purpose'], environment=q['environment'], location=q['location']), q)
                self._installed = installed
            self._pending = None; self._enabled = None
            result = 'uninstalled' if op == 'uninstall' else 'installed'
        else:
            # A refused/stale request cannot erase a possibly installed or retained path.
            # Reconciliation requires another exact current result for this same intent.
            if result == 'allowed': result = 'unresolved'
        return self._decision(q, result, intent=d['intent'], physical_result=row['ref'], installation=installed)

    def _reconcile(self, e, row, intent):
        q = e['request']; r = row['payload']; old = intent['binding']['old']
        result, guards = self._guards(e, roles('reconcile'))
        if self._fencing(guards) != intent['fencing'] or not r['observed_at'] <= self._now < r['expires_at']: result = 'unresolved'
        clear = r['effects'] == 'clear' and r['cleanup'] == 'complete' and r['no_dual_writer'] == 'proven'
        if not clear or r['physical'] == 'unknown': result = 'unresolved'
        exact_absence = r['physical'] == 'removed'
        unchanged = r['physical'] == 'old-unchanged' and old is not None and self._installed_body()['binding'] == old
        if result == 'allowed' and clear and (exact_absence or unchanged):
            if exact_absence: self._installed = None
            self._pending = None; self._enabled = None
            result = 'reconciled'
        elif result == 'allowed': result = 'unresolved'
        return self._decision(q, result, intent=q['data']['intent'], physical_result=row['ref'], retained_installation=self._installed)

    def _lifecycle(self, e):
        q = e['request']; d = q['data']; current = self._installed_body()
        need(current is not None and d['installation'] == self._installed and d['admission'] == current['admission'], 'lifecycle-current')
        result, guards = self._guards(e, roles(q['action']))
        if q['action'] != 'disable' and (self._admission(guards) != current['admission'] or self._pending is not None): result = 'unresolved'
        if q['action'] == 'consume' and self._enabled is None: result = 'unresolved'
        outcome = {'enable': 'enabled', 'disable': 'disabled', 'consume': 'usable'}[q['action']] if result == 'allowed' else result
        decision = self._decision(q, outcome, installation=self._installed, admission=current['admission'])
        if q['action'] == 'disable' and result == 'allowed': self._enabled = None
        elif q['action'] in ('enable', 'consume'):
            # Current negative or incomplete owner input withdraws positive new-use status.
            if result != 'allowed': self._enabled = None
            elif q['action'] == 'enable': self._enabled = decision
        return decision

    def _execute(self, envelope):
        self.schemas.check(envelope, 'envelope'); q = envelope['request']; action = q['action']
        self.schemas.check(q['data'], DATA[action])
        replay = self._replays.get(q['idempotency'])
        if replay is not None:
            need(same(envelope, replay['envelope']), 'idempotency-payload-conflict')
            return copy.deepcopy(replay['result'])  # Historical receipt only; never a current-use grant.
        need(len(self._history) < 64, 'history-limit')
        cfg = self.config
        for key in ('actor', 'scope', 'environment', 'location', 'purpose', 'policy', 'clock', 'epoch'):
            need(same(q[key], cfg[key]), 'request-binding')
        need(q['expected'] == self._head, 'expected-current'); need(q['now'] >= self._now, 'clock-rollback'); self._now = q['now']
        for ref in c.walk_refs(q): self._bind(ref)
        if action in ('define', 'package'): output = self._publish(envelope)
        elif action == 'begin': output = self._begin(envelope)
        elif action in ('finish', 'reconcile'): output = self._finish(envelope)
        else: output = self._lifecycle(envelope)
        publication = self._append('module-publication-intent', dict(issuer=OWNER, decision=output,
            request_digest=command_digest(self.config_digest, q), delivery='untransported'), q)
        self._head = self._append('module-command', dict(config=self.config_digest, previous=self._head,
            request=q, decision=output, publication=publication), q)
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
        # Historical facts are not a current authorization/use predicate. Use consume with fresh inputs.
        return copy.deepcopy(dict(installation=self._installed, enable_decision=self._enabled,
            pending=self._pending, location_reserved=self._pending is not None or self._installed is not None,
            now=self._now, **NO_GRANTS))


SOURCE_SPEC = (
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Scope and authority','## Provider configuration and activation'),
 ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md','2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83','## Restricted test admission, qualification and formal governance',None),
 ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md','e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d','## Capability Port/Profile identity','## Provider definition external service and binding references'),
 ('00_ARCHITECTURE_BASELINE.md','55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399','### Common canonical rules','## Contract stability boundary'),
 ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md','138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25','## Logical context and fact authority matrix','## Kernel Admission Matrix'),
 ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md','d64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45','## Scope and authority','## Commercial source facts and verified projections'),
 ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md','ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7','## Immutable append and versioned-current discipline','## Publication and incoming application'),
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
    check_source(); sys.path.insert(0, str(ROOT / 'tests')); from test_module_lifecycle_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
