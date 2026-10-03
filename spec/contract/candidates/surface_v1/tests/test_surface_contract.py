"""CT03 source preservation, boundary and isolated-launch regression tests."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import validate_surface as v
import run as launcher
CHECKS = ROOT.parents[3] / 'plans/contract_foundation/.checks'


class SurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas = v.Schemas()
        cls.catalog_data = v.common.read_json(ROOT / 'catalog.json')
        cls.catalog = v.Catalog(cls.catalog_data)
        data = v.common.read_json(ROOT / 'fixtures/boundaries.json')
        cls.context = data['context']
        cls.fixture_cases = data['cases']
        cls.snapshot = v.Snapshot(cls.context, cls.schemas, cls.catalog)
        cls.cases = {c['id']: c['input'] for c in data['cases']}

    def rejected(self, layer, code, fn, *args):
        with self.assertRaises(v.Rejection) as error:
            fn(*args)
        self.assertEqual((error.exception.layer, error.exception.code), (layer, code))

    def test_all_fixtures_offline_and_nongranting(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            result = v.run_fixtures()
        self.assertEqual(result['fixtures'], 55)
        self.assertEqual(result['catalog_rows'], {'audit': 55, 'admission': 34, 'tiers': 6})
        for key in ['platform_gate', 'surface_issued', 'operation_authorized']:
            self.assertIs(result[key], False)

    def test_every_audit_row_and_every_outcome_substitution(self):
        for row in self.catalog_data['audit']:
            value = {'candidate': row['Candidate input'], 'outcome': row['Outcome'], 'disposition': row['Canonical disposition and reason']}
            self.assertEqual(self.snapshot.evaluate('audit', value), 'source-audit-preserved')
            for outcome in ['retain', 'merge', 'demote', 'rename', 'remove']:
                if outcome != row['Outcome']:
                    self.rejected('semantic', 'audit-disposition', self.snapshot.evaluate, 'audit', {**value, 'outcome': outcome})

    def test_every_admission_row_cannot_change_categories_by_observation(self):
        for row in self.catalog_data['admission']:
            for category in v.CATEGORIES:
                value = {'audit_set': row['Audit set'], 'category': category, 'basis': 'implementation_success'}
                if category == row['Admission']:
                    self.assertEqual(self.snapshot.evaluate('admission', value), 'source-category-unchanged')
                else:
                    self.rejected('semantic', 'category-change', self.snapshot.evaluate, 'admission', value)

    def test_independent_literal_source_boundaries(self):
        self.assertEqual(self.catalog.row('audit', '`WorkflowRun`')['Outcome'], 'demote')
        self.assertEqual(self.catalog.row('audit', 'unqualified `Run`')['Outcome'], 'remove')
        self.assertEqual(self.catalog.row('audit', 'Root Agent and Sub-agent fact types')['Outcome'], 'merge')
        self.assertEqual(self.catalog.row('admission', 'optional AgentStep and plan request/decision/revision/binding candidates')['Admission'], 'Platform Governance')
        self.assertEqual(self.catalog.row('admission', 'WorkflowRun unless BP01 proves independent authority/consumers')['Admission'], 'Adapter-private-or-removed')
        self.assertIn('not a total maturity order', (launcher.BLUEPRINT / 'DECISIONS.md').read_text())
        self.assertEqual(self.catalog.row('tiers', 'persistent_internal')['Versioning'], 'immutable schema/state-format revision')

    def test_catalog_complete_text_order_and_no_added_authority(self):
        for table in ['audit', 'admission', 'tiers']:
            data = copy.deepcopy(self.catalog_data); data[table].pop()
            self.rejected('semantic', 'source-projection-drift', v.Catalog, data)
            data = copy.deepcopy(self.catalog_data); data[table].reverse()
            self.rejected('semantic', 'source-projection-drift', v.Catalog, data)
            data = copy.deepcopy(self.catalog_data); data[table][0]['fabricated_owner'] = 'runner'
            self.rejected('semantic', 'source-projection-drift', v.Catalog, data)
            data = copy.deepcopy(self.catalog_data); field = list(data[table][0])[-1]; data[table][0][field] = 'simplified'
            self.rejected('semantic', 'source-projection-drift', v.Catalog, data)
        data = {**self.catalog_data, 'accepted': True}
        self.rejected('semantic', 'source-projection-drift', v.Catalog, data)

    def test_source_path_hash_table_and_unknown_row_fail_closed(self):
        with patch.object(launcher, 'checked', return_value=b'# not the selected table\n'):
            self.rejected('semantic', 'source-table', v.expected_catalog)
        for table, name in [('audit', 'WorkflowRun'), ('admission', 'everything'), ('tiers', 'public'), ('missing', 'x')]:
            self.rejected('semantic', 'unknown-source-row', self.catalog.row, table, name)

    def test_snapshots_and_resolver_rows_do_not_alias_callers(self):
        data = copy.deepcopy(self.catalog_data); catalog = v.Catalog(data)
        data['tiers'].clear()
        row = catalog.row('tiers', 'adapter_private'); row['Consumer'] = 'everyone'
        self.assertEqual(catalog.row('tiers', 'adapter_private')['Consumer'], 'one Adapter/implementation ownership boundary')
        data = copy.deepcopy(self.context); snapshot = v.Snapshot(data, self.schemas, catalog)
        data['surfaces'].clear()
        data['primitive_mappings'].clear()
        surface = snapshot.surface('private'); surface['binding']['tier'] = 'public_extension_stable'
        self.assertEqual(snapshot.evaluate('use', self.cases['use-private']), 'fixture-use-binding-consistent')
        self.assertEqual(snapshot.evaluate('reuse', self.cases['separate-application-extension-mappings']), 'fixture-explicit-mappings-preserved')

    def test_surface_and_consumer_duplicates_reject(self):
        data = copy.deepcopy(self.context); data['surfaces'].append(copy.deepcopy(data['surfaces'][0]))
        self.rejected('semantic', 'duplicate-surface', v.Snapshot, data, self.schemas, self.catalog)
        data = copy.deepcopy(self.context); data['surfaces'][0]['consumers'].append(copy.deepcopy(data['surfaces'][0]['consumers'][0]))
        self.rejected('semantic', 'duplicate-consumer', v.Snapshot, data, self.schemas, self.catalog)

    def test_consumer_identity_and_boundary_are_both_bound(self):
        for field in ['id', 'boundary']:
            value = copy.deepcopy(self.cases['use-internal']); value['consumer'][field] += '.wrong'
            self.rejected('semantic', 'consumer-substitution', self.snapshot.evaluate, 'use', value)

    def test_all_tiers_preserve_all_binding_fields(self):
        for name in ['application', 'extension', 'internal', 'persistent', 'experiment', 'private']:
            original = self.cases['use-' + name]
            for field in original['binding']:
                value = copy.deepcopy(original)
                value['binding'][field] = ('experimental' if original['binding']['tier'] != 'experimental' else 'internal_governed') if field == 'tier' else 'fixture.changed'
                self.rejected('semantic', 'binding-substitution', self.snapshot.evaluate, 'use', value)
                del value['binding'][field]
                self.rejected('shape', 'schema', self.snapshot.evaluate, 'use', value)

    def test_no_tier_is_an_automatic_maturity_rank(self):
        for surface in self.context['surfaces']:
            for tier in v.TIERS:
                for observation in ['database_presence', 'component_test', 'external_test_users', 'exported_code', 'transport_choice']:
                    value = {'surface_id': surface['id'], 'requested_tier': tier, 'observation': observation}
                    if tier == surface['binding']['tier']:
                        result = self.snapshot.evaluate('promotion', value)
                        self.assertEqual(result, {'tier': tier, 'promotion': False, 'gate': False})
                    else:
                        self.rejected('semantic', 'promotion-requires-authority', self.snapshot.evaluate, 'promotion', value)

    def test_private_surface_never_adds_external_consumer_or_fact_authority(self):
        data = copy.deepcopy(self.context)
        data['surfaces'][-1]['consumers'].append({'id': 'outside', 'boundary': 'different'})
        self.rejected('semantic', 'private-boundary', v.Snapshot, data, self.schemas, self.catalog)
        value = {**self.cases['use-private'], 'use_kind': 'governed_surface'}
        self.rejected('semantic', 'private-fact-promotion', self.snapshot.evaluate, 'use', value)

    def test_reuse_requires_distinct_complete_explicit_surface_mappings(self):
        original = self.cases['separate-application-extension-mappings']
        for field in ['owner', 'version', 'validation', 'compatibility', 'migration']:
            value = copy.deepcopy(original); value['mappings'][1]['binding'][field] = 'collapsed'
            self.rejected('semantic', 'binding-substitution', self.snapshot.evaluate, 'reuse', value)
        value = copy.deepcopy(original); value['mappings'].pop()
        self.rejected('shape', 'schema', self.snapshot.evaluate, 'reuse', value)
        value = copy.deepcopy(original); value['mappings'][1] = copy.deepcopy(value['mappings'][0])
        self.rejected('semantic', 'duplicate-mapping', self.snapshot.evaluate, 'reuse', value)

    def test_equal_policies_do_not_force_collapsing_surface_identity(self):
        data = copy.deepcopy(self.context)
        a, b = data['surfaces'][:2]
        for field in ['owner', 'validation', 'compatibility', 'migration']:
            b['binding'][field] = a['binding'][field]
        by_id = {s['id']: s['binding'] for s in data['surfaces']}
        for mapping in data['primitive_mappings']:
            for member in mapping['mappings']: member['binding'] = copy.deepcopy(by_id[member['surface_id']])
        snapshot = v.Snapshot(data, self.schemas, self.catalog)
        mappings = [{'surface_id': s['id'], 'binding': s['binding']} for s in [a, b]]
        self.assertEqual(snapshot.evaluate('reuse', {'primitive': 'fixture.shared-code', 'mappings': mappings}), 'fixture-explicit-mappings-preserved')

    def test_local_private_reuse_does_not_become_cross_boundary_consumption(self):
        data = copy.deepcopy(self.context)
        private = copy.deepcopy(data['surfaces'][-1]); private['id'] = 'private.other'
        data['surfaces'].append(private)
        mappings = [{'surface_id': s['id'], 'binding': s['binding']} for s in data['surfaces'][-2:]]
        data['primitive_mappings'].append({'primitive': 'local.code', 'mappings': copy.deepcopy(mappings)})
        snapshot = v.Snapshot(data, self.schemas, self.catalog)
        self.assertEqual(snapshot.evaluate('reuse', {'primitive': 'local.code', 'mappings': mappings}), 'fixture-explicit-mappings-preserved')
        self.rejected('semantic', 'private-fact-promotion', snapshot.evaluate, 'use', {**self.cases['use-private'], 'use_kind': 'governed_surface'})

    def test_persistence_does_not_promote_tier_or_execute_migration(self):
        self.assertEqual(self.snapshot.evaluate('durable', {'surface_id': 'internal', 'storage_surface_id': 'persistent'}),
                         {'surface_tier': 'internal_governed', 'storage_tier': 'persistent_internal', 'promotion': False})
        data = copy.deepcopy(self.context); data['surfaces'][3]['binding']['concept'] = 'unrelated'
        data['primitive_mappings'][0]['mappings'][3]['binding']['concept'] = 'unrelated'
        snapshot = v.Snapshot(data, self.schemas, self.catalog)
        self.rejected('semantic', 'storage-concept-mismatch', snapshot.evaluate, 'durable', {'surface_id': 'internal', 'storage_surface_id': 'persistent'})
        self.rejected('semantic', 'private-storage-outside-probe', self.snapshot.evaluate, 'durable', {'surface_id': 'private', 'storage_surface_id': 'persistent'})

    def test_no_private_identity_mapping_or_telemetry_core_fact(self):
        for target in ['WorkOrder', 'AgentRun']:
            self.rejected('semantic', 'private-identity-not-platform-fact', self.snapshot.evaluate, 'boundary', {'kind': 'private_identity_substitution', 'private_id': 'workflow/1', 'target': target})
        for row in self.catalog_data['admission']:
            if row['Admission'] == 'Kernel Core':
                self.rejected('semantic', 'authoritative-fact-unresolved', self.snapshot.evaluate, 'boundary', {'kind': 'core_from_telemetry', 'audit_set': row['Audit set']})

    def test_cross_tier_concept_may_have_independent_or_partially_shared_implementations(self):
        data = copy.deepcopy(self.context); data['primitive_mappings'].clear()
        snapshot = v.Snapshot(data, self.schemas, self.catalog)
        for name in ['application', 'extension', 'internal', 'persistent', 'experiment', 'private']:
            self.assertEqual(snapshot.evaluate('use', self.cases['use-' + name]), 'fixture-use-binding-consistent')
        data = copy.deepcopy(self.context); data['primitive_mappings'] = [data['primitive_mappings'][1]]
        snapshot = v.Snapshot(data, self.schemas, self.catalog)
        self.assertEqual(snapshot.evaluate('reuse', self.cases['separate-application-extension-mappings']), 'fixture-explicit-mappings-preserved')
        self.assertEqual(snapshot.evaluate('use', self.cases['use-internal']), 'fixture-use-binding-consistent')
        data = copy.deepcopy(self.context); data['primitive_mappings'].append(copy.deepcopy(data['primitive_mappings'][0]))
        self.rejected('semantic', 'duplicate-primitive', v.Snapshot, data, self.schemas, self.catalog)

    def test_reuse_resolves_known_primitive_and_complete_ordered_declaration(self):
        value = copy.deepcopy(self.cases['separate-application-extension-mappings'])
        value['primitive'] = 'completely.undeclared'
        self.rejected('semantic', 'unknown-primitive', self.snapshot.evaluate, 'reuse', value)
        original = copy.deepcopy(self.context['primitive_mappings'][0])
        subset = copy.deepcopy(original); subset['mappings'].pop()
        self.rejected('semantic', 'primitive-mapping-substitution', self.snapshot.evaluate, 'reuse', subset)
        reordered = copy.deepcopy(original); reordered['mappings'].reverse()
        self.rejected('semantic', 'primitive-mapping-substitution', self.snapshot.evaluate, 'reuse', reordered)
        superset = copy.deepcopy(self.cases['separate-application-extension-mappings']); superset['mappings'].append(copy.deepcopy(original['mappings'][2]))
        self.rejected('semantic', 'primitive-mapping-substitution', self.snapshot.evaluate, 'reuse', superset)
        substituted = copy.deepcopy(self.cases['separate-application-extension-mappings']); substituted['mappings'][1] = copy.deepcopy(original['mappings'][2])
        self.rejected('semantic', 'primitive-mapping-substitution', self.snapshot.evaluate, 'reuse', substituted)

    def test_all_known_but_wrong_fixture_sources_reject(self):
        sources = ['bp00.audit', 'bp00.admission', 'bp00.tiers', 'bp01.workflow']
        for case in self.fixture_cases:
            v.validate_source(case)
            for source in sources:
                if source != case['source']:
                    self.rejected('semantic', 'fixture-source', v.validate_source, {**case, 'source': source})

    def test_empty_targets_do_not_waive_kernel_or_require_plans(self):
        self.assertEqual(self.snapshot.evaluate('boundary', {'kind': 'empty_extension_targets', 'targets': []}), 'kernel-portability-still-required')
        self.rejected('shape', 'schema', self.snapshot.evaluate, 'boundary', {'kind': 'empty_extension_targets', 'targets': ['invented.port']})
        self.rejected('semantic', 'optional-plan-not-mandatory', self.snapshot.evaluate, 'boundary', {'kind': 'mandatory_plan'})

    def test_closed_shape_unknown_checks_and_fake_authorization(self):
        self.rejected('shape', 'unknown-check', self.snapshot.evaluate, 'execute', {})
        for case in [self.cases['use-internal'], self.cases['use-private']]:
            self.rejected('shape', 'schema', self.snapshot.evaluate, 'use', {**case, 'authorized': True})
        self.rejected('semantic', 'unknown-surface', self.snapshot.surface, 'Internal')
        data = copy.deepcopy(self.context); data['surfaces'][0]['binding']['tier'] = 'stable'
        self.rejected('shape', 'schema', v.Snapshot, data, self.schemas, self.catalog)

    def test_label_nfc_no_silent_normalization_and_strict_json(self):
        data = copy.deepcopy(self.context); data['surfaces'][0]['id'] = 'e\u0301'
        self.rejected('canonical', 'nfc', v.Snapshot, data, self.schemas, self.catalog)
        self.rejected('parse', 'duplicate-key', v.common.parse_json, b'{"tier":"experimental","tier":"internal_governed"}')
        cyclic = []; cyclic.append(cyclic)
        self.rejected('resource', 'depth', self.schemas.check, 'surface', cyclic)

    def test_no_remote_unknown_format_or_dynamic_checker(self):
        for value in [{'$ref': 'https://example.org/schema'}, {'$ref': 'file:///tmp/schema'}]:
            self.rejected('shape', 'schema-reference', v.Schemas.refs, value)
        for value in [{'format': 'guess'}, {'$dynamicRef': '#meta'}]:
            self.rejected('shape', 'unknown-check', v.Schemas.refs, value)

    def test_fixture_and_schema_file_closure_and_unique_cases(self):
        CHECKS.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct03-fixtures-', dir=CHECKS) as name:
            root = Path(name)
            for directory in ['schemas', 'fixtures']: shutil.copytree(ROOT / directory, root / directory)
            shutil.copy2(ROOT / 'catalog.json', root / 'catalog.json')
            path = root / 'fixtures/boundaries.json'; data = json.loads(path.read_text())
            data['cases'][0]['source'] = 'bp01.workflow'; path.write_text(json.dumps(data))
            self.rejected('semantic', 'fixture-source', v.run_fixtures, root)
            data['cases'][0]['source'] = 'bp00.audit'
            data['cases'][1]['id'] = data['cases'][0]['id']; path.write_text(json.dumps(data))
            self.rejected('semantic', 'duplicate-fixture', v.run_fixtures, root)
            (root / 'fixtures/extra.json').write_text('{}')
            self.rejected('shape', 'fixture-closure', v.run_fixtures, root)
            (root / 'schemas/extra.json').write_text('{}')
            self.rejected('shape', 'schema-closure', v.Schemas, root / 'schemas')

    def test_checked_loader_rejects_drift_before_execution(self):
        CHECKS.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct03-loader-', dir=CHECKS) as name:
            root = Path(name); marker = root / 'executed'; path = root / 'helper.py'
            code = ('from pathlib import Path;Path(%r).touch()\n' % str(marker)).encode()
            path.write_bytes(code)
            with self.assertRaises(RuntimeError): launcher.load_checked('_ct03_poison', path, '0' * 64)
            self.assertFalse(marker.exists())
            link = root / 'link.py'; link.symlink_to(path)
            with self.assertRaises(RuntimeError): launcher.checked(link, hashlib.sha256(code).hexdigest())
            self.assertFalse(marker.exists())

    def test_launcher_isolated_env_and_failed_upstream_prevents_child(self):
        boundary = type('Boundary', (), {'verify_tools': lambda *_: (Path('/checked/python'), Path('/checked/site'))})()
        with patch.object(launcher, 'load_checked', return_value=boundary), patch.object(launcher, 'blueprint_check', side_effect=RuntimeError('upstream rejected')), patch.object(launcher.subprocess, 'run') as child, patch.object(sys, 'argv', ['run.py', 'fixtures']):
            with self.assertRaises(RuntimeError): launcher.main()
            child.assert_not_called()
        with patch.object(launcher, 'load_checked', return_value=boundary), patch.object(launcher, 'blueprint_check'), patch.object(launcher.subprocess, 'run') as child, patch.object(sys, 'argv', ['run.py', 'fixtures']), patch.dict(os.environ, {'PYTHONPATH': '/poison', 'DYLD_INSERT_LIBRARIES': '/poison'}):
            child.return_value.returncode = 0
            self.assertEqual(launcher.main(), 0)
            self.assertEqual(child.call_args.args[0][1:4], ['-I', '-S', '-B'])
            self.assertEqual(child.call_args.kwargs['env'], {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})

    def test_actual_cwd_shadow_and_pythonpath_are_ignored(self):
        CHECKS.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='ct03-shadow-', dir=CHECKS) as name:
            root = Path(name); marker = root / 'executed'
            code = 'from pathlib import Path;Path(%r).touch();raise RuntimeError("shadow")\n' % str(marker)
            for module in ['json', 'pathlib', 'sitecustomize', 'jsonschema', 'run']:
                (root / (module + '.py')).write_text(code)
            result = subprocess.run(['/usr/bin/python3', '-I', '-S', '-B', str(ROOT / 'run.py'), '--tool-root', str(Path(sys.base_prefix).parents[2]), 'fixtures'], cwd=root, env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'PYTHONPATH': str(root)}, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['fixtures'], 55)
            self.assertFalse(marker.exists())


if __name__ == '__main__':
    unittest.main()
