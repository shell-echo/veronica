#!/usr/bin/env python3
"""Explicit r27 foundation adapter; finite conformance, never an issued Contract."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT57 run.py with trusted host Python -I -S -B')
import argparse
import copy
import json
import os
from pathlib import Path
import unittest
import run as launcher
from pins import UPSTREAM, SOURCES

ROOT = Path(__file__).resolve().parent
CANDIDATES = ROOT.parent
REVISIONS = launcher.REPO / 'spec/blueprint/revisions'
R27 = launcher.REVISION
R26 = 'veronica-blueprint-kernel-v1-revision-0026'
OWNERS = {'Lineage and Identity': 'Lineage Authority',
          'Execution': 'BP01 Execution Authority',
          'Admission': 'BP03 Authorization Authority (admission role)',
          'Context and Workspace': 'Context Authority selected by BP01'}


def closed_tree(root, files):
    """Enumerate only declared directories; count every entry before descending."""
    root = Path(os.path.abspath(root))
    if any(p.is_symlink() for p in (root, *root.parents)) or not root.is_dir():
        raise ValueError('upstream-link')
    directories = {str(parent) for name in files for parent in Path(name).parents if str(parent) != '.'}
    maximum = len(files) + len(directories)
    depth_limit = max(len(Path(name).parts) for name in files)
    actual_files, actual_dirs, pending, count = set(), set(), [(root, '', 0)], 0
    while pending:
        path, prefix, depth = pending.pop()
        if depth > depth_limit: raise ValueError('upstream-depth')
        with os.scandir(path) as entries:
            for entry in entries:
                count += 1
                if count > maximum: raise ValueError('upstream-closure')
                relative = prefix + entry.name
                if entry.is_symlink(): raise ValueError('upstream-link')
                if entry.is_dir(follow_symlinks=False):
                    if relative not in directories: raise ValueError('upstream-closure')
                    actual_dirs.add(relative)
                    pending.append((Path(entry.path), relative + '/', depth + 1))
                elif entry.is_file(follow_symlinks=False):
                    if relative not in files: raise ValueError('upstream-closure')
                    actual_files.add(relative)
                else: raise ValueError('upstream-file-type')
    if actual_files != files or actual_dirs != directories: raise ValueError('upstream-closure')


def check_inputs():
    # These reviewed paths are closed code constants, not a caller-supplied manifest.
    for name, sha in UPSTREAM.items():
        launcher.checked(CANDIDATES / name, sha)
    for directory in {p.split('/')[0] for p in UPSTREAM}:
        names = {p.split('/', 1)[1] for p in UPSTREAM if p.startswith(directory + '/')}
        closed_tree(CANDIDATES / directory, names)
    for name, sha in SOURCES.items():
        launcher.checked(REVISIONS / name, sha)


def source(member, revision=R27):
    path = revision + '/' + member
    return launcher.checked(REVISIONS / path, SOURCES[path]).decode('utf8')


def load_candidate(directory, filename):
    """Bind imports to their original launcher, never mutate a reused module."""
    path = directory + '/' + filename
    old_run = sys.modules.get('run')
    try:
        if directory not in ('identity_v1', 'lineage_v1'):
            run_path = directory + '/run.py'
            sys.modules['run'] = launcher.load_checked('_ct57_run_' + directory,
                CANDIDATES / run_path, UPSTREAM[run_path])
        return launcher.load_checked('_ct57_' + directory, CANDIDATES / path, UPSTREAM[path])
    finally:
        if old_run is None: sys.modules.pop('run', None)
        else: sys.modules['run'] = old_run


check_inputs()
identity = load_candidate('identity_v1', 'validate.py')
lineage = load_candidate('lineage_v1', 'validate_lineage.py')
surface = load_candidate('surface_v1', 'validate_surface.py')
composition = load_candidate('composition_v1', 'validate_composition.py')
applicability = load_candidate('applicability_v1', 'validate_applicability.py')


def surface_catalog():
    result = {'encoding': 'ct57-r27-surface-tables-v1', 'blueprint_revision': R27}
    for name, (member, _, start, end, count) in surface.SOURCE_TABLES.items():
        result[name] = surface.source_table(source(member).encode('utf8'), start, end, count)
    return result


class SurfaceCatalog(surface.Catalog):
    def __init__(self, data=None):
        expected = surface_catalog()
        if data is not None and data != expected: surface.reject('semantic', 'source-projection-drift')
        self._data = expected
        self._audit = {r['Candidate input']: r for r in expected['audit']}
        self._admission = {r['Audit set']: r for r in expected['admission']}
        self._tiers = {r['Tier'].strip('`'): r for r in expected['tiers']}


def composition_catalog():
    raw = source(composition.MEMBER)
    result = {'encoding': 'ct57-r27-composition-tables-v1', 'blueprint_revision': R27}
    for name, (start, end, count) in composition.TABLES.items():
        result[name] = surface.source_table(raw.encode('utf8'), start, end, count)
    section = applicability.extract(raw, '### Writer exclusion rules', '## Cross-context consistency patterns')
    result['writer_exclusions'] = [s[2:] for s in section.splitlines() if s.startswith('- ')]
    if len(result['writer_exclusions']) != 6: raise ValueError('source-exclusion-closure')
    return result


class CompositionCatalog(composition.Catalog):
    def __init__(self, data=None):
        expected = composition_catalog()
        if data is not None and data != expected: composition.reject('semantic', 'source-projection-drift')
        self._data = expected
        self._rows = {table: {r[composition.TABLE_KEYS[table]]: r for r in expected[table]}
                      for table in composition.TABLES}
        for context, writer in OWNERS.items():
            if self.row('owners', context)['Sole authoritative writer'] != writer:
                raise ValueError('r27-owner-drift')


class CompositionSchemas:
    """CT04 closed schema plus exactly two Admission context enum additions.

    New identifier; no new fields, broadening of references or remote resolution.
    The transformations themselves are the finite CT57 schema definition.
    """
    ID = 'urn:veronica:ct57:unissued:composition'

    def __init__(self):
        data = composition.common.read_json(composition.ROOT / 'schemas/composition.schema.json')
        data['$id'] = self.ID
        for definition, field in (('source', 'context'), ('message', 'consumer_context')):
            enum = data['$defs'][definition]['properties'][field]['enum']
            if enum != list(composition.OWNERS): raise ValueError('schema-context-drift')
            enum.append('Admission')
        composition.Schemas.refs(data)
        composition.Draft202012Validator.check_schema(data)
        registry = composition.Registry(retrieve=composition.no_retrieve).with_resource(
            self.ID, composition.Resource.from_contents(data))
        self._validator = composition.Draft202012Validator(data, registry=registry)

    def check(self, name, value, definition=None):
        composition.common.json_value(value)
        if name != 'composition': composition.reject('shape', 'unknown-check')
        validator = self._validator
        if definition is not None:
            if definition not in validator.schema['$defs']: composition.reject('shape', 'unknown-check')
            validator = validator.evolve(schema={'$ref': self.ID + '#/$defs/' + definition})
        if next(validator.iter_errors(value), None) is not None: composition.reject('shape', 'schema')


class CompositionSnapshot(composition.Snapshot):
    @staticmethod
    def writer(context, claimed):
        if context not in OWNERS or claimed != OWNERS[context]: composition.reject('semantic', 'wrong-writer')


def applicability_catalog():
    sections = [{'id': key, 'member': applicability.MEMBERS[member][0],
                 'content': applicability.extract(source(applicability.MEMBERS[member][0]), start, end)}
                for key, member, start, end in applicability.SECTIONS]
    witness = next(s['content'] for s in sections if s['id'] == 'witness')
    extract = applicability.extract
    inputs = [s[2:] for s in extract(witness, '### Required high-level inputs', '### Required high-level outputs').splitlines() if s.startswith('- ')]
    outputs = [s[2:] for s in extract(witness, '### Required high-level outputs', '### Phase boundaries').splitlines() if s.startswith('- ')]
    phases = surface.source_table(source('01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md').encode('utf8'),
        '### Phase boundaries', '## Technology Feasibility Track interface', 7)
    if (len(inputs), len(outputs)) != (8, 9): raise ValueError('witness-source-drift')
    return {'encoding': 'ct57-r27-source-sections-v1', 'blueprint_revision': R27,
            'sections': sections, 'witness_inputs': inputs, 'witness_outputs': outputs, 'witness_phases': phases}


class ApplicabilityCatalog(applicability.Catalog):
    def __init__(self, data=None):
        expected = applicability_catalog()
        if data is not None and data != expected: applicability.reject('semantic', 'source-projection-drift')
        self._data = expected
        self._sections = {s['id']: s for s in expected['sections']}


def target_declaration():
    member = '09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md'
    return {'blueprint_revision': R27, 'member': member, 'source_digest': 'sha256:' + SOURCES[R27 + '/' + member]}


class ApplicabilitySnapshot(applicability.Snapshot):
    def evaluate(self, check, value):
        if check != 'baseline': return super().evaluate(check, value)
        self._schemas.check('applicability', value, check)
        applicability.labels(value)
        if value['target_declaration'] != target_declaration(): applicability.reject('semantic', 'target-declaration-binding')
        if value['target_members']: applicability.reject('semantic', 'unselected-public-target')
        rows = value['kernel_obligations']
        if [r['obligation'] for r in rows] != list(applicability.KERNEL_OBLIGATIONS): applicability.reject('semantic', 'kernel-obligation-closure')
        for row in rows:
            if row['classification'] == 'unresolved': applicability.reject('semantic', 'applicability-unresolved')
            if row['classification'] != 'required': applicability.reject('semantic', 'kernel-obligation-waiver')
        return 'zero-extension-members-kernel-obligations-retained'


def fixture_input(module):
    """Migrate only exact pinned offline vectors. Not a caller-input migration API."""
    if module not in (surface, composition, applicability): raise ValueError('fixture-module')
    name = module.ROOT.name + '/fixtures/boundaries.json'
    launcher.checked(CANDIDATES / name, UPSTREAM[name])
    data = module.common.read_json(module.ROOT / 'fixtures/boundaries.json')
    module.Schemas().check('fixture', data)
    for case in data['cases']:
        value = case['input']
        if module is composition:
            if case['check'] in ('publication', 'inbox'):
                for key in ('source_writer', 'outbox_writer', 'receipt_writer', 'successor_writer', 'watermark_writer'):
                    if value.get(key) == 'Execution Authority': value[key] = OWNERS['Execution']
            if case['check'] == 'rule' and value['table'] == 'owners' and value['key'] in ('Admission', 'Execution'):
                if value['row'] == composition.Catalog(composition.expected_catalog()).row('owners', value['key']):
                    value['row'] = CompositionCatalog().row('owners', value['key'])
        if module is applicability and case['check'] == 'baseline':
            if value['target_declaration'] == applicability.TARGET_DECLARATION:
                value['target_declaration'] = target_declaration()
    return data


def foundation_vectors():
    check_inputs()
    results = {'CT01': identity.run_fixtures()['total'], 'CT02': lineage.run_fixtures()['total']}
    for name, module, snapshot, schemas, catalog in (
        ('CT03', surface, surface.Snapshot, surface.Schemas(), SurfaceCatalog()),
        ('CT04', composition, CompositionSnapshot, CompositionSchemas(), CompositionCatalog()),
        ('CT05', applicability, ApplicabilitySnapshot, applicability.Schemas(), ApplicabilityCatalog())):
        data = fixture_input(module)
        model = snapshot(data['context'], schemas, catalog)
        seen = set()
        for case in data['cases']:
            if case['id'] in seen: raise ValueError('duplicate-fixture')
            seen.add(case['id']); module.validate_source(case)
            try: result = {'outcome': 'pass', 'value': model.evaluate(case['check'], case['input'])}
            except module.Rejection as exc: result = {'outcome': 'reject', 'layer': exc.layer, 'code': exc.code}
            if result != case['expected']: raise AssertionError((name, case['id'], result, case['expected']))
        results[name] = len(seen)
    return results


def compatibility():
    """Comparison evidence only; the r27 catalogs above never use old source text."""
    check_inputs()
    for member in ('00_ARCHITECTURE_BASELINE.md', '03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md',
                   '04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md'):
        if source(member, R26).replace(R26, R27) != source(member): raise ValueError('unexpected-foundation-difference')
    for old, new in ((surface.expected_catalog(), surface_catalog()),
                     (applicability.expected_catalog(), applicability_catalog())):
        for key in old.keys() - {'encoding', 'blueprint_revision'}:
            if old[key] != new[key]: raise ValueError('selected-source-difference')
    old, new = composition.expected_catalog(), composition_catalog()
    changed = []
    for key in old.keys() - {'encoding', 'blueprint_revision'}:
        if key == 'owners':
            for a, b in zip(old[key], new[key]):
                if a != b: changed.append(b['Logical context'])
        elif old[key] != new[key]: raise ValueError('unexpected-composition-difference')
    if changed != ['Admission', 'Execution']: raise ValueError('owner-difference-closure')
    return {'source_comparison': 'verified', 'owner_rows_requiring_adapter': changed,
            'target_declaration_requires_r27': True, 'declared_foundation_vectors': 304,
            'full_contract_conformance': 'unresolved', 'public_compatibility': False, 'platform_gate': False}


ADMISSION_TESTS = (
    'test_positive_separate_owners', 'test_revoked_status_blocks_consumption',
    'test_policy_drift', 'test_unknown_policy_unresolved', 'test_negative_decision_not_overwritten',
    'test_once_only_creation', 'test_capacity_not_admission', 'test_failed_creation_no_claim',
    'test_execution_exact_admission_mapping', 'test_execution_wrong_workorder_or_actor',
    'test_root_reuse_across_workorders', 'test_recovery_creation_and_replay',
    'test_malformed_execution_atomic_rejection', 'test_projection_successor_invalidates_admission')
# This original test ends at BP03's unresolved decision; it never attempts create.
ADMISSION_ONLY_TESTS = frozenset({'test_unknown_policy_unresolved'})


def admission_consumer():
    """Run original nontrivial assertions across the actual CT14 Model→CT06 Machine."""
    check_inputs()
    module = load_candidate('admission_v1', 'validate_admission.py')
    module.check_source()
    prior = sys.modules.get('validate_admission')
    try:
        sys.modules['validate_admission'] = module
        path = 'admission_v1/tests/test_admission_contract.py'
        tests = launcher.load_checked('_ct57_admission_tests', CANDIDATES / path, UPSTREAM[path])
        suite = unittest.TestSuite(tests.AdmissionTests(name) for name in ADMISSION_TESTS)
        result = unittest.TestResult(); suite.run(result)
        if not result.wasSuccessful(): raise AssertionError(result.errors + result.failures)
        return {'owner_consumption': 'CT14-to-CT06 creation boundary', 'tests': result.testsRun,
                'creation_boundary_tests': len(ADMISSION_TESTS) - len(ADMISSION_ONLY_TESTS),
                'admission_only_tests': len(ADMISSION_ONLY_TESTS),
                'live_authentication': False, 'durable_atomicity': False}
    finally:
        if prior is None: sys.modules.pop('validate_admission', None)
        else: sys.modules['validate_admission'] = prior


def run_fixtures():
    from validate_trace import validate_trace
    result = compatibility()
    result['foundation_vectors'] = foundation_vectors()
    result['admission_consumer'] = admission_consumer()
    result['trace'] = validate_trace()
    check_inputs()
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--self-test', required=True, action='store_true'); parser.parse_args()
    print(json.dumps(run_fixtures(), indent=2))
