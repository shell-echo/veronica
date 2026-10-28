#!/usr/bin/env python3
"""CT02 unissued static lineage candidate; no authentication or operation authority."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use the CT02 verified run.py bootstrap; direct startup is unadmitted')
import argparse
import copy
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import types

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
COMMON_ROOT = ROOT.parent / 'identity_v1'
PINS = {
    'helper': (COMMON_ROOT / 'validate.py', '622326375f878d6c364b3a2b1b12bed69f28ca08fb9ff6f3041a22da1259397d'),
    'identity': (COMMON_ROOT / 'schemas/identity.schema.json', 'de9ffb4d231774c3edd6581386e3d20d60a41c82bbbe81d9acc11ed52a70bdc4'),
    'toolchain': (REPO / 'tools/contract/requirements.lock', '2e1b18cbfcfaa0aadfb2850db4d1879db7af9ab500a8d7af7e4c5c6dab41e166'),
}


def verified_bytes(path, digest):
    if path.is_symlink():
        raise RuntimeError('CT02 dependency is a symlink')
    with path.open('rb') as stream:
        data = stream.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024 or hashlib.sha256(data).hexdigest() != digest:
        raise RuntimeError('CT02 dependency drift: ' + path.name)
    return data


def check_environment(lock):
    actual = {d.metadata['Name'].lower().replace('_', '-'): d.version for d in importlib.metadata.distributions()}
    expected = {w['name']: w['version'] for w in lock['wheels']}
    if sys.version.split()[0] != lock['runtime']['version'] or actual != expected:
        raise RuntimeError('CT02 unadmitted interpreter/package closure')
    if platform.system() != 'Darwin' or platform.machine() != 'arm64':
        raise RuntimeError('CT02 platform not admitted')


DEPENDENCIES = {name: verified_bytes(*binding) for name, binding in PINS.items()}
check_environment(json.loads(DEPENDENCIES['toolchain']))
common = types.ModuleType('_ct02_pinned_identity')
common.__file__ = str(PINS['helper'][0])
# Execute only the already verified bytes, not a second filesystem read or fixture path.
exec(compile(DEPENDENCIES['helper'], common.__file__, 'exec'), common.__dict__)
Rejection, reject = common.Rejection, common.reject
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource, Unresolvable

DIALECT = 'https://json-schema.org/draft/2020-12/schema'
IDS = {n: 'urn:veronica:ct02:unissued:' + n for n in ('context', 'scope', 'actor', 'fixture')}
IDENTITY_ID = 'urn:veronica:ct01:unissued:identity'
KINDS = ('business_application', 'client_application', 'tenant', 'principal',
         'client_application_service_principal', 'veronica_service_actor')
PARENTS = {'client_application': 'business_application', 'tenant': 'client_application',
           'principal': 'tenant', 'client_application_service_principal': 'client_application'}
SCOPE_FIELDS = {
    'platform': (),
    'client_application': ('business_application', 'client_application'),
    'tenant': ('business_application', 'client_application', 'tenant'),
    'principal': ('business_application', 'client_application', 'tenant', 'principal'),
}
ACTOR_ID = {'tenant_principal': ('principal', 'principal'),
            'client_application_service_principal': ('service_principal', 'client_application_service_principal'),
            'veronica_service_actor': ('service_actor', 'veronica_service_actor')}
CHECKS = ('context', 'scope', 'scope.encode', 'contraction', 'actor', 'actor.encode',
          'without-authorization', 'preservation')


def no_retrieve(uri):
    raise NoSuchResource(ref=uri)


class Schemas:
    def __init__(self, root=ROOT / 'schemas'):
        if {p.name for p in root.iterdir()} != {n + '.schema.json' for n in IDS}:
            reject('shape', 'schema-closure')
        schemas = {n: common.read_json(root / (n + '.schema.json')) for n in IDS}
        schemas['identity'] = common.parse_json(DEPENDENCIES['identity'])
        identifiers = {**IDS, 'identity': IDENTITY_ID}
        for name, schema in schemas.items():
            if schema.get('$id') != identifiers[name] or schema.get('$schema') != DIALECT:
                reject('shape', 'schema-identity')
            self.check_refs(schema)
            Draft202012Validator.check_schema(schema)
        registry = Registry(retrieve=no_retrieve).with_resources(
            (identifiers[n], Resource.from_contents(s)) for n, s in schemas.items())
        self.validators = {n: Draft202012Validator(s, registry=registry) for n, s in schemas.items()}

    @staticmethod
    def check_refs(value):
        if type(value) is dict:
            if 'format' in value or '$dynamicRef' in value:
                reject('shape', 'unknown-check')
            ref = value.get('$ref')
            if ref is not None and ref.split('#', 1)[0] not in ('', IDENTITY_ID, *IDS.values()):
                reject('shape', 'schema-reference')
            for child in value.values():
                Schemas.check_refs(child)
        elif type(value) is list:
            for child in value:
                Schemas.check_refs(child)

    def check(self, name, value, definition=None):
        common.json_value(value)
        if name not in self.validators:
            reject('shape', 'unknown-check')
        validator = self.validators[name]
        if definition is not None:
            if definition not in validator.schema.get('$defs', {}):
                reject('shape', 'unknown-check')
            validator = validator.evolve(schema={'$ref': IDS[name] + '#/$defs/' + definition})
        try:
            if next(validator.iter_errors(value), None) is not None:
                reject('shape', 'schema')
        except Unresolvable:
            reject('shape', 'schema-reference')


class Snapshot:
    """Detached finite fixture assertions, never a live authority/registry."""
    def __init__(self, data, schemas):
        schemas.check('context', data)
        data = copy.deepcopy(data)
        self._schemas = schemas
        self._owners = {k: tuple(v) for k, v in data['namespace_owners'].items()}
        for kind, owners in self._owners.items():
            for owner in owners:
                common.identity_parts(['ct02.fixture.' + kind, owner, ''])
        self._records, self._nodes, self._governed, self._retired = {}, {}, {}, set()
        for entry in data['retired']:
            key = self.identity(entry['identity'], entry['kind'])
            if key in self._retired:
                reject('semantic', 'duplicate-identity')
            self._retired.add(key)
        for node in data['nodes']:
            kind = node['kind']
            key = self.identity(node['identity'], kind)
            self._insert(key, node)
            self._nodes[key] = node
        for node in data['nodes']:
            if node['kind'] in PARENTS:
                self.resolve(node['parent'], PARENTS[node['kind']])
        for entry in data['governed_services']:
            key = self.identity(entry['identity'], 'veronica_service_actor')
            self._insert(key, entry)
            self.scope(entry['boundary'])
            self._governed[key] = entry['boundary']
        self._authenticated = set()
        for assertion in data['authenticated_actors']:
            role = assertion['kind']
            key = self.identity(assertion['identity'], ACTOR_ID[role][1])
            if key not in self._records:
                reject('semantic', 'unresolved-identity')
            pair = (role, key)
            if pair in self._authenticated:
                reject('semantic', 'duplicate-authentication')
            self._authenticated.add(pair)

    def _insert(self, key, value):
        if key in self._records:
            reject('semantic', 'duplicate-identity')
        if key in self._retired:
            reject('semantic', 'identity-reuse')
        self._records[key] = value

    def identity(self, value, kind):
        common.identity_parts(value)
        if len(value) != 3 or value[0] != 'ct02.fixture.' + kind:
            reject('semantic', 'identity-kind')
        if value[1] not in self._owners[kind]:
            reject('semantic', 'unknown-owner')
        return tuple(value)

    def resolve(self, value, kind):
        key = self.identity(value, kind)
        record = self._nodes.get(key)
        if record is None:
            reject('semantic', 'unresolved-identity')
        if record['kind'] != kind:
            reject('semantic', 'identity-kind')
        return copy.deepcopy(record)

    def scope(self, value):
        self._schemas.check('scope', value)
        fields = SCOPE_FIELDS[value['kind']]
        previous = None
        for kind in fields:
            record = self.resolve(value[kind], kind)
            if previous is not None and tuple(record['parent']) != previous:
                reject('semantic', 'cross-lineage')
            previous = tuple(record['identity'])
        return 'snapshot-scope-valid'

    def contraction(self, parent, child):
        self.scope(parent)
        self.scope(child)
        parent_fields, child_fields = SCOPE_FIELDS[parent['kind']], SCOPE_FIELDS[child['kind']]
        if len(child_fields) < len(parent_fields):
            reject('semantic', 'scope-widening')
        if any(parent[f] != child[f] for f in parent_fields):
            reject('semantic', 'cross-lineage')
        return 'snapshot-scope-compatible'

    def actor_scope(self, actor):
        if actor['kind'] == 'veronica_service_actor':
            return actor['scope']
        kind = 'principal' if actor['kind'] == 'tenant_principal' else 'client_application'
        return {'kind': kind, **{f: actor[f] for f in SCOPE_FIELDS[kind]}}

    def actor(self, value):
        self._schemas.check('actor', value)
        role = value['kind']
        field, identity_kind = ACTOR_ID[role]
        key = self.identity(value[field], identity_kind)
        if role == 'veronica_service_actor':
            if key not in self._governed:
                reject('semantic', 'ungoverned-actor')
            self.contraction(self._governed[key], value['scope'])
        else:
            scope = self.actor_scope(value)
            self.scope(scope)
            record = self.resolve(value[field], identity_kind)
            if role == 'client_application_service_principal' and record['parent'] != value['client_application']:
                reject('semantic', 'cross-lineage')
        if (role, key) not in self._authenticated:
            reject('semantic', 'authentication-unresolved')
        return 'snapshot-actor-valid'

    def without_authorization(self, value):
        """Negative fixture probe only: there is intentionally no positive grant branch."""
        self._schemas.check('fixture', value, 'operation_probe')
        actor, scope = value['actor'], value['target_scope']
        self.actor(actor)
        self.scope(scope)
        acting_scope = self.actor_scope(actor)
        for field in ('business_application', 'client_application', 'tenant'):
            if field in acting_scope and field in scope and acting_scope[field] != scope[field]:
                reject('semantic', 'cross-lineage')
        reject('semantic', 'authorization-required')

    def preserved_by(self, successor):
        for key in self._retired:
            if key in successor._records:
                reject('semantic', 'identity-reuse')
            if key not in successor._retired:
                reject('semantic', 'continuity-unresolved')
        for key, previous in self._records.items():
            current = successor._records.get(key)
            if current is None:
                reject('semantic', 'continuity-unresolved')
            if current != previous:
                reject('semantic', 'binding-changed')
        return 'snapshot-existing-bindings-preserved'


def evaluate(case, snapshot, schemas):
    check, value = case['check'], case['input']
    if check == 'context':
        Snapshot(value, schemas)
        return 'snapshot-context-valid'
    if check in ('scope', 'scope.encode'):
        result = snapshot.scope(value)
        return common.canonical_json(value).hex() if check.endswith('.encode') else result
    if check in ('actor', 'actor.encode'):
        result = snapshot.actor(value)
        return common.canonical_json(value).hex() if check.endswith('.encode') else result
    if check == 'contraction':
        schemas.check('fixture', value, 'contraction')
        return snapshot.contraction(value['parent'], value['child'])
    if check == 'without-authorization':
        return snapshot.without_authorization(value)
    if check == 'preservation':
        return snapshot.preserved_by(Snapshot(value, schemas))
    reject('shape', 'unknown-check')


def run_fixtures(root=ROOT):
    schemas = Schemas(root / 'schemas')
    files = ('lineage.json', 'scopes.json', 'actors.json')
    if {p.name for p in (root / 'fixtures').iterdir()} != set(files):
        reject('shape', 'fixture-closure')
    seen, counts = set(), {}
    for name in files:
        data = common.read_json(root / 'fixtures' / name)
        schemas.check('fixture', data)
        snapshot = Snapshot(data['context'], schemas)
        for case in data['cases']:
            if case['id'] in seen:
                reject('semantic', 'duplicate-fixture')
            seen.add(case['id'])
            try:
                result = {'outcome': 'pass', 'value': evaluate(case, snapshot, schemas)}
            except Rejection as exc:
                result = {'outcome': 'reject', 'layer': exc.layer, 'code': exc.code}
            if result != case['expected']:
                raise AssertionError('%s: expected %r, got %r' % (case['id'], case['expected'], result))
        counts[name] = len(data['cases'])
    return {'result': 'bounded-lineage-artifact-validation-pass', 'fixtures': counts,
            'total': len(seen), 'platform_gate': False, 'operation_authorized': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', required=True, action='store_true')
    parser.parse_args()
    print(json.dumps(run_fixtures(), indent=2))
