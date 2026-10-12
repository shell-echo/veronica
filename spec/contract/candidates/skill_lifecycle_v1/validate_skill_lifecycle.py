#!/usr/bin/env python3
"""CT41 finite Skill lifecycle and independent directional mapping owners."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
SAFETY_PINS = {
 'run.py':'f1b845dabdff72f2712bb892e3d5a1f795d97b60beae700fde7aa0943c626482',
 'validate_skill_safety.py':'13eb05036c771beebdbfcadbbdfd4aa486a23e50a2cb4846ecd0ce2abc8defb3',
 'schemas/skill_safety.schema.json':'062e1a1f5aeac368b368823bfb6b14ab02b7e80289b64faad6cd983632afeb1d',
 'catalog.json':'b74bc2794b0481c1dc1cb6fa5ba6f4428bf22ca0c566d09d0b948d2066b8b285'}
CAP_PINS = {
 'run.py':'e9084a732dae51b602f838cb62a41b783a40dcde4c27bd98b7f7ab8a9f2f8fad',
 'validate_capability.py':'a941b0ba5f674ec0e28a50bd66110336833efa3e46707b4c4bf9530c36602e67',
 'schemas/capability.schema.json':'8fd693983eb704fee6137165ad93471ccb8ca6c3258c75d46efc3f98c6332803'}
for folder, pins in [('skill_safety_v1', SAFETY_PINS), ('capability_v1', CAP_PINS)]:
    for name, sha in pins.items(): launcher.checked(ROOT.parent / folder / name, sha)
s = launcher.load_checked('_ct41_safety', ROOT.parent / 'skill_safety_v1/validate_skill_safety.py', SAFETY_PINS['validate_skill_safety.py'])
cap = launcher.load_checked('_ct41_capability', ROOT.parent / 'capability_v1/validate_capability.py', CAP_PINS['validate_capability.py'])
c, common, need, Rejection = s.c, s.common, s.need, s.Rejection
OWNERS = dict(skill='BP02-SkillLifecycle', mapping='BP02-InteroperabilityMapping')
ROLE_OWNER = dict(authorization='BP03-Authorization', admission='BP02-TestAdmission',
 access='BP03-Authorization', handling='BP03R2-Data', safety='BP03R3-SkillSafety',
 interpretation='BP03R3-InterpretationSafety', provenance='BP03-Provenance',
 source_cut='BP01-Context', importer='BP02-ModuleLifecycle', execution='BP02-ProviderLifecycle',
 cleanup='BP04-ResourceLifecycle', retained_data='BP03R2-Data', mapping='BP02-InteroperabilityMapping')
NO_GRANTS = {k: False for k in ('tool_authorized','context_trust_expanded','code_executed',
 'capability_registered','recipient_authorized','credential_released','formal_admission',
 'public_compatibility','qualification','platform_gate','contract_issued','production_durability',
 'deployment_approval','production_readiness','production_approval')}
SKILL_POSITIVE = ('install', 'update', 'reimport', 'activate', 'consume', 'share')
INSTALL_ACTIONS = ('install', 'update', 'reimport')


def same(a, b):
    if type(a) is not type(b): return False
    if type(a) is dict:
        return len(a) == len(b) and all(same(x, y) and same(a[x], b[y])
            for x, y in zip(sorted(a, key=repr), sorted(b, key=repr)))
    if type(a) in (list, tuple): return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def ordered(values): return sorted(values, key=common.canonical_json)
def command_digest(config, request): return c.digest([config, request])
def database_cut(database, safety=False):
    # Preserve order as well as each exact bounded record; no large unbounded JCS call.
    parts = dict(records=[c.digest(row) for row in database['records']], current=c.digest(database['current']))
    if safety: parts['skill'] = database_cut(database['skill'])
    else: parts['lineage'] = c.digest(database['lineage'])
    return c.digest(parts)


def event_cut(event, safety=False):
    return c.digest(dict(request=c.digest(event['request']), payload_digest=event['payload_digest'],
                         database=database_cut(event['database'], safety)))


def proof_cut(proof):
    if proof is None: return None
    return c.digest(dict(skill_history=[event_cut(e) for e in proof['skill_history']],
        history=[event_cut(e, True) for e in proof['history']], decision=proof['decision']))


def proof_size(proof):
    if proof is None: return 0
    return (sum(s.s.bounded(x, 'envelope') for x in proof['skill_history'])
            + sum(s.bounded(x, 'envelope') for x in proof['history'])
            + len(common.canonical_json(proof['decision'])))

def contract_inputs():
    digests = {}
    for name in ('run.py', 'validate_skill_lifecycle.py', 'schemas/skill_lifecycle.schema.json', 'catalog.json'):
        path = ROOT / name
        need(not any(p.is_symlink() for p in (path, *path.parents)) and path.is_file(), 'contract-path')
        raw = path.read_bytes(); need(len(raw) <= 1024 * 1024, 'contract-size')
        digests[name] = hashlib.sha256(raw).hexdigest()
    return dict(blueprint_revision=launcher.REVISION,
        blueprint_digest='sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd',
        contract_revision='ct41-unissued-skill-lifecycle-v1', contract_digest=c.digest(digests))


def authority(role, purpose):
    owner = 'BP02-FormalAdmission' if role == 'admission' and purpose == 'formal' else ROLE_OWNER[role]
    return dict(kind='input-authority', id=owner, revision='1', digest=c.digest(['ct41.protected-owner', owner]))


def roles(action):
    if action in ('deactivate', 'revoke', 'map_revoke'): return ['authorization']
    if action == 'uninstall': return ['authorization', 'cleanup', 'retained_data']
    if action in ('map', 'map_consume'): return ['authorization', 'mapping']
    return ['authorization', 'admission', 'access', 'handling', 'safety', 'interpretation',
            'provenance', 'source_cut', 'importer', 'execution']


class Schemas:
    def __init__(self):
        data = common.read_json(ROOT / 'schemas/skill_lifecycle.schema.json')
        need(data.get('$id') == 'urn:veronica:ct41:unissued:skill-lifecycle' and data.get('$schema') == common.DIALECT, 'schema-identity')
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
        if definition == 'envelope' and type(value) is dict and value.get('safety') is not None:
            proof = value['safety']
            need(type(proof) is dict and set(proof) == {'skill_history', 'history', 'decision'}
                 and type(proof['skill_history']) is list and len(proof['skill_history']) <= 32
                 and type(proof['history']) is list and 0 < len(proof['history']) <= 32, 'safety-shape')
            total = proof_size(proof)
            need(total <= 8 * 1024 * 1024, 'safety-size')
            common.json_value({k: v for k, v in value.items() if k != 'safety'})
        else: common.json_value(value)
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
        # CT13 content_hex can exceed label length; its pinned validator owns it.
        if definition == 'envelope': c.labels({k:v for k,v in value.items() if k != 'safety'})
        else: c.labels(value)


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
        need(config['scope']['kind'] in ('tenant', 'principal'), 'scope-kind')
        lineage.contraction(config['scope'], lineage.actor_scope(config['actor']))
        if config['domain'] == 'mapping':
            need(config['capability'] is not None and config['capability']['lineage'] == config['lineage'], 'capability-lineage')
            try: cap.Database(config['capability'], cap.Schemas())
            except cap.Rejection as error: common.reject(error.layer, 'capability-' + error.code)
        else: need(config['capability'] is None, 'unexpected-capability')
        for field, kind in dict(fixture='test-fixture', purpose='test-purpose', cleanup_owner='cleanup-owner', reconciliation_owner='reconciliation-owner').items():
            need(config['test_context'][field]['kind'] == kind, 'test-context-kind')
        need(config['test_context']['limits']['resources']['kind'] == 'resource-limits', 'test-limits-kind')
        need(config['environment']['kind'] == ('test-environment' if config['purpose'] == 'restricted-test' else 'formal-environment'), 'environment-purpose')
        need(config['policy']['kind'] == 'skill-lifecycle-policy' and config['clock']['kind'] == 'clock', 'config-kind')
        self.config = copy.deepcopy(config); self.config_digest = c.digest(config)
        self._records = {}; self._bindings = {}; self._history = []; self._replays = {}; self._input_cut = []
        self._head = None; self._now = 0; self._bytes = 0; self._installation = None; self._activation = None
        self._use_enabled = False; self._revoked = False; self._content_identity = None; self._cleanup_pending = False
        self._mapping = None; self._mapping_revision = None; self._mapping_key = None; self._map_enabled = False
        self._guard_heads = {}; self._sources = {}; self._source_outcomes = {}; self._source_subjects = {}
        self._safety_base = None; self._safety_history = []; self._cleanup_observations = {}
        for ref in c.walk_refs(config): self._bind(ref)
        need(type(history) in (list, tuple) and len(history) <= 48, 'history-limit')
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
        need(old is None or old == ref['digest'], 'reference-rebind'); self._bindings[c.key(ref)] = ref['digest']
    def _store(self, row):
        self.schemas.check(row, 'record'); ref = row['ref']
        need(same(row, c.record(ref['kind'], ref['id'], row['payload'], ref['revision'])), 'record-digest')
        for r in c.walk_refs(row): self._bind(r)
        old = self._records.get(c.key(ref)); need(old is None or same(old, row), 'record-conflict')
        self._records[c.key(ref)] = copy.deepcopy(row); need(len(self._records) <= 1024, 'fact-limit')
        return copy.deepcopy(ref)
    def _append(self, kind, body, q):
        return self._store(c.record(kind, c.digest(['ct41', self.config_digest, kind, q['idempotency']]), body))
    def _decision(self, q, outcome, **extra):
        action = q['action']
        kind = ('skill-installation-decision' if action in INSTALL_ACTIONS else
                'skill-activation-decision' if action in ('activate', 'deactivate') else
                'mapping-evaluation' if self.config['domain'] == 'mapping' else 'skill-lifecycle-evaluation')
        return self._append(kind, dict(issuer=OWNERS[self.config['domain']], action=action,
            scope=q['scope'], environment=q['environment'], purpose=q['purpose'],
            request_digest=command_digest(self.config_digest, q), inputs=copy.deepcopy(self._input_cut),
            outcome=outcome, **extra), q)

    def _target(self, q):
        if q['action'] in INSTALL_ACTIONS: return q['data']['content']
        need(self._installation is not None, 'installation-required')
        return self._resolve(self._installation)['content']

    def source_subject(self, role, q):
        if role == 'authorization': return dict(command=command_digest(self.config_digest, q))
        # Every non-auth source is bound to the complete exact action subject,
        # predecessor, content/proof, recipient and test boundary. No reusable allow flag.
        return dict(action=q['action'], data=q['data'], safety_cut=q['safety_cut'],
                    actor=q['actor'], scope=q['scope'], environment=q['environment'], purpose=q['purpose'],
                    content_purpose=self.config['content_purpose'], test_context=self.config['test_context'])

    def _guards(self, e):
        q = e['request']; required = roles(q['action']); by_role = {}; verdicts = {}
        for row in e['guards']:
            self.schemas.check(row['payload'], 'guard'); g = row['payload']; role = g['role']
            need(role in required and role not in by_role, 'guard-role-closure')
            a = authority(role, q['purpose'])
            need(g['authority'] == a and g['issuer'] == a['id'], 'guard-owner')
            need(g['config_digest'] == self.config_digest and g['command_digest'] == command_digest(self.config_digest, q) and g['purpose'] == q['purpose'], 'guard-binding')
            head = self._guard_heads.get(role)
            need(g['previous'] == head and row['ref']['kind'] == 'skill-lifecycle-input'
                 and row['ref']['id'] == c.digest(['ct41.input', self.config_digest, role])
                 and int(row['ref']['revision']) == (int(head['revision']) + 1 if head else 1), 'guard-current-chain')
            source = g['source']; kind = ('minimum-test-admission' if q['purpose'] == 'restricted-test' else 'formal-admission') if role == 'admission' else 'skill-' + role + '-input'
            need(source['kind'] == kind and source['id'] == c.digest(['ct41.source', self.config_digest, role]), 'source-identity')
            need(g['observed_at'] < g['expires_at'], 'guard-validity')
            subject = self.source_subject(role, q); key = (role, c.key(source)); known = self._source_subjects.get(key)
            need(known is None or same(known, subject), 'source-subject-rebind'); self._source_subjects[key] = copy.deepcopy(subject)
            known = self._source_outcomes.get(c.key(source)); previous = self._sources.get(role)
            need(known is None or known == g['outcome'], 'source-equivocation')
            stale = previous is not None and int(source['revision']) < int(previous['revision'])
            verdicts[role] = 'unknown' if stale or not g['observed_at'] <= self._now < g['expires_at'] else g['outcome']
            self._store(row); self._guard_heads[role] = row['ref']; self._source_outcomes[c.key(source)] = g['outcome']
            if not stale: self._sources[role] = source
            by_role[role] = row
        for role in required:
            if role not in verdicts: verdicts[role] = 'unknown'
        if q['purpose'] == 'formal' and q['action'] not in ('revoke','deactivate','uninstall','map_revoke'):
            verdicts['formal'] = 'unknown'
        return 'unresolved' if 'unknown' in verdicts.values() else 'denied' if 'refuse' in verdicts.values() else 'allowed'

    def _safety(self, e, content):
        proof = e['safety']; q = e['request']
        if proof is None: return 'unresolved', None
        try:
            base = c.digest([event_cut(x) for x in proof['skill_history']]); history = proof['history']
            need(self._safety_base in (None, base), 'safety-base-drift')
            need(len(history) >= len(self._safety_history) and same(history[:len(self._safety_history)], self._safety_history), 'safety-history-rollback')
            model = s.Model(proof['skill_history'], history)
            last = history[-1]['request']; decision = model.resolve(proof['decision'], 'skill-safety-decision')
            need(last['operation'] in ('consume', 'decide') and last['now'] == q['now'], 'safety-fresh-consumption')
            result = model._replays[(last['issuer'], last['idempotency'])][1]
            need(result['decision'] == proof['decision'] and model._head(c.slot(last['context'])) == proof['decision'], 'safety-current-decision')
            intent = decision['intent']; package = model._skill.resolve(content['package'], 'skill-revision')
            need(decision['package'] == content['package'] and model._skill._heads.get(package['skill']['id']) == content['package'], 'safety-package')
            identity = package['skill']; need(self._content_identity in (None, identity), 'skill-identity-drift')
            need(package['manifest_digest'] == content['manifest_digest'] and package['closure'] == content['output_closure'], 'content-closure')
            need(same(package['scope'], q['scope']) and same(last['scope'], q['scope']) and same(last['actor'], q['actor']), 'safety-scope')
            need(model._skill._lineage is not None and same(history[-1]['database']['skill']['lineage'], self.config['lineage']), 'safety-lineage')
            requested = q['data'] if q['action'] in ('activate', 'consume') else content
            need(intent['action'] == q['action'] and intent['purpose'] == self.config['content_purpose']
                 and same(intent['mode'], requested['mode']) and same(intent['destination']['scope'], q['scope'])
                 and same(intent['destination']['actor'], q['actor']), 'safety-intent')
            need(content['importer']['kind'] == 'importer-provenance' and content['representation']['kind'] == 'content-representation'
                 and content['source_cut']['kind'] == 'context-source-cut', 'content-reference-kind')
            need(content['importer_module'] is None or content['importer_module']['kind'] == 'module-package', 'importer-module-kind')
            if content['importer_module'] is not None: need(content['importer_module'] != content['package'], 'skill-is-not-importer')
            classification = decision['classification']['outcome']
            boundary = content['execution_boundary']
            if boundary is not None:
                for field, kind in dict(module='module-package', provider='provider-activation-decision', admission='minimum-test-admission' if q['purpose'] == 'restricted-test' else 'formal-admission').items():
                    need(boundary[field]['kind'] == kind, 'execution-boundary-kind')
            self._safety_base = base; self._safety_history = copy.deepcopy(history); self._content_identity = copy.deepcopy(identity)
            # Bind every upstream immutable ref too, including negative proof knowledge.
            for ref in c.walk_refs(proof): self._bind(ref)
            if classification == 'unresolved' or (classification == 'executable_bearing' and boundary is None): return 'unresolved', classification
            if decision['outcome'] != 'satisfied': return decision['outcome'], classification
            need(last['operation'] == 'consume' and result.get('fixture_skill_safety_satisfied') is True, 'safety-fresh-consumption')
            return 'allowed', classification
        except s.Rejection as error:
            common.reject(error.layer, 'safety-' + error.code)

    def _positive(self, e, content):
        result = self._guards(e); safety, classification = self._safety(e, content)
        if 'unresolved' in (result, safety): result = 'unresolved'
        elif 'denied' in (result, safety): result = 'denied'
        if self._revoked or self._cleanup_pending: result = 'unresolved'
        return result, classification

    def _skill(self, e):
        q = e['request']; action = q['action']; d = q['data']
        if action in INSTALL_ACTIONS:
            need(d['previous_installation'] == self._installation and d['previous_activation'] == self._activation, 'installation-predecessor')
            need((action == 'install') == (self._installation is None), 'installation-operation')
            content = d['content']; result, classification = self._positive(e, content)
            if action == 'update': need(content['package'] != self._target(dict(q, action='consume'))['package'], 'new-content-required')
            decision = self._decision(q, 'installed' if result == 'allowed' else result,
                content=content, classification=classification, safety=None if e['safety'] is None else e['safety']['decision'],
                previous=self._installation, previous_activation=self._activation)
            self._use_enabled = False
            if result == 'allowed': self._installation = decision
            return decision
        need(d['installation'] == self._installation and self._installation is not None, 'installation-predecessor')
        need(d['previous_activation'] == self._activation, 'activation-predecessor')
        content = self._target(q)
        if action in ('activate', 'consume', 'share'):
            if action in ('activate','consume'):
                need(d['representation'] == content['representation'] and d['source_cut']['kind'] == 'context-source-cut', 'activation-content')
            if action == 'share':
                line = c.reuse.Snapshot(self.config['lineage'], c.reuse.Schemas())
                line.scope(d['recipient_scope']); line.actor(d['recipient_actor'])
                line.contraction(d['recipient_scope'], line.actor_scope(d['recipient_actor']))
                need(all(d['recipient_scope'][k] == q['scope'][k] for k in ('business_application','client_application','tenant')), 'share-lineage')
            result, classification = self._positive(e, content)
            if action == 'consume':
                if not self._use_enabled: result = 'unresolved'
                if self._activation is not None:
                    active = self._resolve(self._activation)
                    need(active['outcome'] == 'active' and all(same(d[k], active['data'][k])
                         for k in ('installation','mode','source_cut','representation')), 'activation-exact-consumption')
                else: result = 'unresolved'
            outcome = dict(activate='active', consume='usable', share='shared')[action] if result == 'allowed' else result
            decision = self._decision(q, outcome, installation=self._installation, previous=self._activation,
                                      data=d, safety=None if e['safety'] is None else e['safety']['decision'], classification=classification)
            if action == 'activate' and result == 'allowed': self._activation = decision; self._use_enabled = True
            elif result != 'allowed': self._use_enabled = False
            return decision
        result = self._guards(e)
        if action == 'uninstall':
            r = d['cleanup']; need(r['installation'] == self._installation, 'cleanup-installation')
            need(r['observation']['kind'] == 'skill-cleanup-observation' and r['observed_at'] < r['expires_at'], 'cleanup-observation')
            known = self._cleanup_observations.get(c.key(r['observation']))
            need(known is None or same(known, r), 'cleanup-observation-rebind')
            self._cleanup_observations[c.key(r['observation'])] = copy.deepcopy(r)
            self._cleanup_pending = True
            if not r['observed_at'] <= q['now'] < r['expires_at'] or r['effects'] != 'clear' or r['disposition'] != 'complete': result = 'unresolved'
        outcome = dict(deactivate='inactive', revoke='revoked', uninstall='uninstalled')[action] if result == 'allowed' else result
        decision = self._decision(q, outcome, installation=self._installation, previous=self._activation, data=d)
        if result == 'allowed' or action == 'uninstall': self._use_enabled = False
        if result == 'allowed':
            if action == 'deactivate': self._activation = decision
            elif action == 'revoke': self._revoked = True
            elif action == 'uninstall': self._installation = None; self._cleanup_pending = False
        return decision

    def _map_body(self, row):
        body = row['payload']; self.schemas.check(body, 'mapping')
        need(row['ref']['kind'] == 'interoperability-mapping' and row['ref']['id'] == self.config['owner_id'], 'mapping-identity')
        need(body['scope'] == self.config['scope'], 'mapping-scope')
        try:
            db = cap.Database(self.config['capability'], cap.Schemas())
            for surface in (body['input'], body['output']):
                namespace = cap.compound(db, surface)
                scope = cap.scope(db, namespace['scope'])
                db.lineage.contraction(scope['value'], body['scope'])
        except cap.Rejection as error: common.reject(error.layer, 'capability-' + error.code)
        for field, kind in dict(specification='protocol-specification', sdk='protocol-sdk', implementation='protocol-implementation',
             representation='representation-mapping', loss='loss-mapping', ordering='order-mapping', completion='completion-mapping', error='error-mapping').items():
            need(body[field] is None or body[field]['kind'] == kind, 'mapping-reference-kind')
        key = {k:body[k] for k in ('direction','role','input','output','scope')}
        need(self._mapping_key is None or same(self._mapping_key, key), 'mapping-direction-key')
        self._mapping_key = copy.deepcopy(key)
        return all(body[k] is not None for k in ('specification','sdk','implementation','representation','loss','ordering','completion','error'))

    def _map(self, e):
        q = e['request']; d = q['data']; result = self._guards(e)
        if q['action'] == 'map':
            need(d['previous_mapping'] == self._mapping_revision, 'mapping-predecessor')
            row = d['mapping']; complete = self._map_body(row)
            need(int(row['ref']['revision']) == (int(self._mapping_revision['revision']) + 1 if self._mapping_revision else 1), 'mapping-revision')
            if not complete: result = 'unresolved'
            self._store(row); self._mapping_revision = row['ref']; self._map_enabled = False
            if result == 'allowed': self._mapping = row['ref']; self._map_enabled = True
            return self._decision(q, 'registered' if result == 'allowed' else result, mapping=row['ref'], previous=d['previous_mapping'])
        need(d['mapping'] == self._mapping and self._mapping is not None, 'mapping-predecessor')
        if q['action'] == 'map_consume':
            need(same(d['expected_mapping'], self._resolve(self._mapping)), 'mapping-exact-direction')
            if not self._map_enabled: result = 'unresolved'
            if result != 'allowed': self._map_enabled = False
            outcome = 'matched' if result == 'allowed' else result
        else:
            outcome = 'revoked' if result == 'allowed' else result
            if result == 'allowed': self._map_enabled = False
        return self._decision(q, outcome, mapping=self._mapping)

    def _execute(self, envelope):
        self.schemas.check(envelope, 'envelope'); q = envelope['request']; action = q['action']
        self.schemas.check(q['data'], action)
        need(q['issuer'] == OWNERS[self.config['domain']] and action.startswith('map') == (self.config['domain'] == 'mapping'), 'owner-boundary')
        for row in envelope['guards']: self.schemas.check(row['payload'], 'guard')
        need(same(q['inputs'], ordered([dict(role=row['payload']['role'], source=row['payload']['source']) for row in envelope['guards']])), 'request-input-cut')
        need(q['safety_cut'] == proof_cut(envelope['safety']), 'safety-cut-binding')
        if action not in SKILL_POSITIVE: need(envelope['safety'] is None, 'unexpected-safety-cut')
        replay = self._replays.get(q['idempotency'])
        if replay is not None:
            need(same(envelope, replay['envelope']), 'idempotency-payload-conflict'); return copy.deepcopy(replay['result'])
        size = len(common.canonical_json({k:v for k,v in envelope.items() if k != 'safety'})) + proof_size(envelope['safety'])
        need(len(self._history) < 48 and self._bytes + size <= 16 * 1024 * 1024, 'history-limit')
        self._input_cut = ordered([row['ref'] for row in envelope['guards']])
        for key in ('actor', 'scope', 'environment', 'purpose', 'policy', 'clock', 'epoch'):
            need(same(q[key], self.config[key]), 'request-binding')
        need(q['expected'] == self._head, 'expected-current'); need(q['now'] >= self._now, 'clock-rollback'); self._now = q['now']
        for ref in c.walk_refs(q): self._bind(ref)
        output = self._map(envelope) if self.config['domain'] == 'mapping' else self._skill(envelope)
        publication = self._append('skill-lifecycle-publication-intent', dict(issuer=OWNERS[self.config['domain']], decision=output,
            request_digest=command_digest(self.config_digest, q), delivery='untransported'), q)
        self._head = self._append('skill-lifecycle-command', dict(config=self.config_digest, previous=self._head,
            request=q, inputs=copy.deepcopy(self._input_cut), decision=output, publication=publication), q)
        result = dict(current=self._head, decision=output, publication=publication, **NO_GRANTS)
        self._bytes += size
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
        return copy.deepcopy(dict(installation=self._installation, activation=self._activation,
            revoked=self._revoked, cleanup_pending=self._cleanup_pending, mapping=self._mapping, mapping_revision=self._mapping_revision,
            now=self._now, **NO_GRANTS))  # Historical references, never fresh eligibility.


SOURCE_SPEC = (('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Scope and authority', '## Module content and installation'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Skill lifecycle and interoperability', '## Offerings and deterministic selection'), ('09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md', '2f2149caca69572138bb4b3ea7828c7051827469ae1d0e3b4f2717518f50ea83', '## Restricted test admission, qualification and formal governance', None), ('03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md', 'e4b87f0e6059119d399d399c0709419d66da1e9d920767c1baf015ce4635a20d', '## Skill package content identity and classification', '## Ownership and deferred surface'), ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Scope and authority', '## Content safety and confused-deputy boundary'), ('07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md', 'd787f045944825bdd8ff44d516e34ac3823a923f2ece8c08302b0711ee949575', '## Interpretation modes, multimedia, and opaque handling', '## Artifact scan predicate'), ('00_ARCHITECTURE_BASELINE.md', '55f2e5678609360a32e84f3e1f1f7f1f9c37517e0f7ee0a1f9b22a8f8eff1399', '### Common canonical rules', '## Contract stability boundary'), ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '138fd4883bf4c5e7e62a74d2987cfb472ebab1bf4ef966772dba0d914b043e25', '## Logical context and fact authority matrix', '## Kernel Admission Matrix'), ('04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md', 'd64fc104505e8e3a79e6fccaf119e318b80fc4650980bf00e7906d53c7674d45', '## Scope and authority', '## Commercial source facts and verified projections'), ('08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md', 'ea525d2383730fcf17640ecfcb1ad6107a89450ea539b1eb590bb70b3f048dc7', '## Immutable append and versioned-current discipline', '## Publication and incoming application'), ('DECISIONS.md', 'e6889918fa549137d616b8b983220c228d52c1c51424efb6dccd8859010272b7', '<!-- ADR-CANONICAL-START:ADR-BP02R3-001-R1 -->', '<!-- ADR-CANONICAL-END:ADR-BP02R3-001-R1 -->'))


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
    check_source(); sys.path.insert(0, str(ROOT / 'tests')); from test_skill_lifecycle_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
