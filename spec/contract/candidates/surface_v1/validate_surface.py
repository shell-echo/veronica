#!/usr/bin/env python3
"""CT03 static boundary checks over explicit fixtures, never platform decisions."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT03 run.py with trusted host Python -I -S -B')
import argparse
import copy
import json
from pathlib import Path
import run as launcher

ROOT = Path(__file__).resolve().parent
reused = launcher.load_checked('_ct03_pinned_lineage', ROOT.parent / 'lineage_v1/validate_lineage.py', launcher.HELPER_SHA)
common, reject, Rejection = reused.common, reused.reject, reused.Rejection
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import NoSuchResource, Unresolvable

IDS = {name: 'urn:veronica:ct03:unissued:' + name for name in ('surface', 'fixture')}
TIERS = ('application_facing_stable', 'public_extension_stable', 'internal_governed',
         'persistent_internal', 'experimental', 'adapter_private')
CATEGORIES = ('Kernel Core', 'Platform Governance', 'Post-freeze', 'Adapter-private-or-removed')
SOURCE_TABLES = {
    'audit': ('00_ARCHITECTURE_BASELINE.md', '427332e6de52e58424020baa894c4d766fde088614e0b9d943a5d9fb9cac7cfc',
              '## Project concept audit', '## Identity spaces', 55),
    'admission': ('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md', '18caf78addca38f0acfe4d18a8024a64fa2a782c65e11007882202506277fe4e',
                  '## Kernel Admission Matrix', '### Admission negative fixtures', 34),
    'tiers': ('DECISIONS.md', '359441450dead9320e7aec1f857227b758208831b740ff09c763c9e76d5c8b91',
              '<!-- ADR-CANONICAL-START:ADR-BP00-002-R2 -->', '### Rejected alternatives', 6),
}


def source_table(data, start, end, count):
    """Project a fixed, hash-checked table; not a general Markdown parser."""
    text = data.decode('utf-8')
    if text.count(start) != 1:
        reject('semantic', 'source-table')
    section = text.split(start, 1)[1].split(end, 1)[0]
    lines = [line for line in section.splitlines() if line.startswith('|')]
    if len(lines) != count + 2:
        reject('semantic', 'source-table')
    header = [cell.strip() for cell in lines[0].strip('|').split('|')]
    rows = []
    for line in lines[2:]:
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        if len(cells) != len(header):
            reject('semantic', 'source-table')
        rows.append(dict(zip(header, cells)))
    return rows


def expected_catalog():
    value = {'encoding': 'ct03-source-tables-v1', 'blueprint_revision': launcher.REVISION}
    for name, (file, sha, start, end, count) in SOURCE_TABLES.items():
        value[name] = source_table(launcher.checked(launcher.BLUEPRINT / file, sha), start, end, count)
    return value


class Catalog:
    def __init__(self, data):
        common.json_value(data)
        if data != expected_catalog():
            reject('semantic', 'source-projection-drift')
        self._data = copy.deepcopy(data)
        self._audit = {r['Candidate input']: r for r in self._data['audit']}
        self._admission = {r['Audit set']: r for r in self._data['admission']}
        self._tiers = {r['Tier'].strip('`'): r for r in self._data['tiers']}
        if tuple(self._tiers) != TIERS or set(r['Admission'] for r in self._admission.values()) != set(CATEGORIES):
            reject('semantic', 'source-vocabulary')

    def row(self, table, label):
        rows = {'audit': self._audit, 'admission': self._admission, 'tiers': self._tiers}
        if table not in rows or label not in rows[table]:
            reject('semantic', 'unknown-source-row')
        return copy.deepcopy(rows[table][label])


def no_retrieve(uri):
    raise NoSuchResource(ref=uri)


class Schemas:
    def __init__(self, root=ROOT / 'schemas'):
        if {p.name for p in root.iterdir()} != {name + '.schema.json' for name in IDS}:
            reject('shape', 'schema-closure')
        data = {n: common.read_json(root / (n + '.schema.json')) for n in IDS}
        for name, schema in data.items():
            if schema.get('$id') != IDS[name] or schema.get('$schema') != common.DIALECT:
                reject('shape', 'schema-identity')
            self.refs(schema)
            Draft202012Validator.check_schema(schema)
        registry = Registry(retrieve=no_retrieve).with_resources((IDS[n], Resource.from_contents(s)) for n, s in data.items())
        self._validators = {n: Draft202012Validator(s, registry=registry) for n, s in data.items()}

    @staticmethod
    def refs(value):
        if type(value) is dict:
            if 'format' in value or '$dynamicRef' in value:
                reject('shape', 'unknown-check')
            if '$ref' in value and value['$ref'].split('#', 1)[0] not in ('', *IDS.values()):
                reject('shape', 'schema-reference')
            for child in value.values(): Schemas.refs(child)
        elif type(value) is list:
            for child in value: Schemas.refs(child)

    def check(self, name, value, definition=None):
        common.json_value(value)
        if name not in self._validators:
            reject('shape', 'unknown-check')
        validator = self._validators[name]
        if definition is not None:
            if definition not in validator.schema.get('$defs', {}):
                reject('shape', 'unknown-check')
            validator = validator.evolve(schema={'$ref': IDS[name] + '#/$defs/' + definition})
        try:
            if next(validator.iter_errors(value), None) is not None:
                reject('shape', 'schema')
        except Unresolvable:
            reject('shape', 'schema-reference')


def label(value):
    common.identity_parts(['ct03.fixture.label', 'fixture.owner', value])


class Snapshot:
    def __init__(self, data, schemas, catalog):
        schemas.check('surface', data)
        self._schemas, self._catalog = schemas, catalog
        self._surfaces = {}
        for surface in copy.deepcopy(data['surfaces']):
            label(surface['id'])
            if surface['id'] in self._surfaces:
                reject('semantic', 'duplicate-surface')
            for value in surface['binding'].values(): label(value)
            consumers = set()
            for consumer in surface['consumers']:
                label(consumer['id']); label(consumer['boundary'])
                if consumer['id'] in consumers:
                    reject('semantic', 'duplicate-consumer')
                consumers.add(consumer['id'])
                if surface['binding']['tier'] == 'adapter_private' and consumer['boundary'] != surface['binding']['boundary']:
                    reject('semantic', 'private-boundary')
            self._surfaces[surface['id']] = surface
        self._primitives = {}
        for mapping in data['primitive_mappings']:
            self._mapping_bindings(mapping)
            if mapping['primitive'] in self._primitives:
                reject('semantic', 'duplicate-primitive')
            self._primitives[mapping['primitive']] = copy.deepcopy(mapping)

    def surface(self, identity):
        if identity not in self._surfaces:
            reject('semantic', 'unknown-surface')
        return copy.deepcopy(self._surfaces[identity])

    def binding(self, surface_id, value):
        surface = self.surface(surface_id)
        if surface['binding'] != value:
            reject('semantic', 'binding-substitution')
        return surface

    def _mapping_bindings(self, value):
        label(value['primitive'])
        seen = set()
        for mapping in value['mappings']:
            surface = self.binding(mapping['surface_id'], mapping['binding'])
            if surface['id'] in seen:
                reject('semantic', 'duplicate-mapping')
            seen.add(surface['id'])

    def evaluate(self, check, value):
        self._schemas.check('surface', value, check)
        if check == 'audit':
            row = self._catalog.row('audit', value['candidate'])
            if (value['outcome'], value['disposition']) != (row['Outcome'], row['Canonical disposition and reason']):
                reject('semantic', 'audit-disposition')
            return 'source-audit-preserved'
        if check == 'admission':
            row = self._catalog.row('admission', value['audit_set'])
            if value['category'] != row['Admission']:
                reject('semantic', 'category-change')
            return 'source-category-unchanged'
        if check == 'use':
            surface = self.binding(value['surface_id'], value['binding'])
            if value['consumer'] not in surface['consumers']:
                reject('semantic', 'consumer-substitution')
            if surface['binding']['tier'] == 'adapter_private' and value['use_kind'] != 'private_observation':
                reject('semantic', 'private-fact-promotion')
            return 'fixture-use-binding-consistent'
        if check == 'reuse':
            declared = self._primitives.get(value['primitive'])
            if declared is None:
                reject('semantic', 'unknown-primitive')
            self._mapping_bindings(value)
            if value != declared:
                reject('semantic', 'primitive-mapping-substitution')
            return 'fixture-explicit-mappings-preserved'
        if check == 'durable':
            surface = self.surface(value['surface_id'])
            storage = self.surface(value['storage_surface_id'])
            if surface['binding']['tier'] == 'adapter_private':
                reject('semantic', 'private-storage-outside-probe')
            if storage['binding']['tier'] != 'persistent_internal':
                reject('semantic', 'persistent-governance-unresolved')
            if storage['binding']['concept'] != surface['binding']['concept']:
                reject('semantic', 'storage-concept-mismatch')
            return {'surface_tier': surface['binding']['tier'], 'storage_tier': 'persistent_internal', 'promotion': False}
        if check == 'promotion':
            tier = self.surface(value['surface_id'])['binding']['tier']
            if value['requested_tier'] != tier:
                reject('semantic', 'promotion-requires-authority')
            return {'tier': tier, 'promotion': False, 'gate': False}
        if check == 'boundary':
            kind = value['kind']
            if kind == 'private_identity_substitution':
                reject('semantic', 'private-identity-not-platform-fact')
            if kind == 'core_from_telemetry':
                if self._catalog.row('admission', value['audit_set'])['Admission'] != 'Kernel Core':
                    reject('semantic', 'not-core-row')
                reject('semantic', 'authoritative-fact-unresolved')
            if kind == 'mandatory_plan':
                reject('semantic', 'optional-plan-not-mandatory')
            return 'kernel-portability-still-required'
        reject('shape', 'unknown-check')


def validate_source(case):
    source = {'audit': 'bp00.audit', 'admission': 'bp00.admission',
              'use': 'bp00.tiers', 'reuse': 'bp00.tiers', 'durable': 'bp00.tiers',
              'promotion': 'bp00.tiers', 'boundary': 'bp00.admission'}.get(case['check'])
    if source is None:
        reject('shape', 'unknown-check')
    if case['check'] == 'boundary' and type(case['input']) is dict and case['input'].get('kind') == 'private_identity_substitution':
        source = 'bp01.workflow'
    if case['source'] != source:
        reject('semantic', 'fixture-source')


def run_fixtures(root=ROOT):
    schemas = Schemas(root / 'schemas')
    catalog = Catalog(common.read_json(root / 'catalog.json'))
    if {p.name for p in (root / 'fixtures').iterdir()} != {'boundaries.json'}:
        reject('shape', 'fixture-closure')
    data = common.read_json(root / 'fixtures/boundaries.json')
    schemas.check('fixture', data)
    snapshot = Snapshot(data['context'], schemas, catalog)
    seen = set()
    for case in data['cases']:
        if case['id'] in seen:
            reject('semantic', 'duplicate-fixture')
        seen.add(case['id'])
        validate_source(case)
        try:
            result = {'outcome': 'pass', 'value': snapshot.evaluate(case['check'], case['input'])}
        except Rejection as exc:
            result = {'outcome': 'reject', 'layer': exc.layer, 'code': exc.code}
        if result != case['expected']:
            raise AssertionError('%s: expected %r, got %r' % (case['id'], case['expected'], result))
    return {'result': 'bounded-surface-artifact-validation-pass', 'catalog_rows': {'audit': 55, 'admission': 34, 'tiers': 6},
            'fixtures': len(seen), 'platform_gate': False, 'surface_issued': False, 'operation_authorized': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', required=True, action='store_true')
    parser.parse_args()
    print(json.dumps(run_fixtures(), indent=2))
