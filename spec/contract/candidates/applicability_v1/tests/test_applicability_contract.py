"""Source, closure, non-grant and adversarial CT05 fixture consistency checks."""
import copy
import hashlib
import json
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
import validate_applicability as v
import run as launcher
CHECKS = ROOT.parents[3] / 'plans/contract_foundation/.checks'


class ApplicabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        CHECKS.mkdir(parents=True, exist_ok=True)
        cls.schemas = v.Schemas()
        cls.catalog_data = v.common.read_json(ROOT / 'catalog.json')
        cls.catalog = v.Catalog(cls.catalog_data)
        cls.data = v.common.read_json(ROOT / 'fixtures/boundaries.json')
        cls.context = cls.data['context']
        cls.snapshot = v.Snapshot(cls.context, cls.schemas, cls.catalog)
        cls.cases = {c['id']: c for c in cls.data['cases']}

    def value(self, name): return copy.deepcopy(self.cases[name]['input'])

    def rejected(self, layer, code, fn, *args):
        with self.assertRaises(v.Rejection) as caught: fn(*args)
        self.assertEqual((caught.exception.layer, caught.exception.code), (layer, code))

    def test_fixture_suite_offline_and_never_authorizes_or_qualifies(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            result = v.run_fixtures()
        self.assertEqual(result['fixtures'], 58)
        self.assertEqual(result['source_sections'], 13)
        self.assertEqual((result['witness_inputs'], result['witness_outputs'], result['witness_phases']), (8, 9, 7))
        for name in ('operation_authorized', 'platform_gate', 'qualification_issued'): self.assertIs(result[name], False)

    def test_all_source_sections_and_all_declared_bytes_are_bound(self):
        for section in self.catalog_data['sections']:
            self.assertEqual(self.snapshot.evaluate('source', section), 'source-section-preserved')
            for field in ('member', 'content'):
                bad = copy.deepcopy(section); bad[field] += ' changed'
                self.rejected('semantic', 'source-section-binding', self.snapshot.evaluate, 'source', bad)
        for name, (filename, sha) in v.MEMBERS.items():
            self.assertEqual(hashlib.sha256((launcher.BLUEPRINT / filename).read_bytes()).hexdigest(), sha)

    def test_catalog_order_closure_and_every_witness_dimension(self):
        for group in ('sections', 'witness_inputs', 'witness_outputs', 'witness_phases'):
            for mode in ('drop', 'reverse', 'extra'):
                data = copy.deepcopy(self.catalog_data)
                if mode == 'drop': data[group].pop()
                elif mode == 'reverse': data[group].reverse()
                else: data[group].append(copy.deepcopy(data[group][0]))
                self.rejected('semantic', 'source-projection-drift', v.Catalog, data)
        for group in ('inputs', 'outputs', 'phases'):
            value = self.value('witness-full-boundary'); value[group].pop()
            self.rejected('semantic', 'witness-boundary', self.snapshot.evaluate, 'witness', value)

    def test_independent_literal_checkpoint_and_portability_sources(self):
        eligibility = self.catalog.section('eligibility')['content']
        self.assertIn('independent checkpoints, not a linear status field', eligibility)
        self.assertIn('discoverable or directly addressed candidate', eligibility)
        targets = self.catalog.section('targets')['content']
        self.assertIn('zero members', targets)
        self.assertIn('Kernel/Core, multi-agent, recovery, isolation/security,', targets)
        independence = self.catalog.section('independence')['content']
        self.assertIn('shared standard libraries or infrastructure do not disqualify', independence)
        self.assertIn('two adapters over one', independence)
        self.assertEqual(v.REQUIREMENTS['Discoverability'], ('lineage', 'visibility_policy', 'classification', 'consumer_type'))
        self.assertEqual(len(v.REQUIREMENTS['Resolvability']), 6)
        self.assertEqual(len(v.REQUIREMENTS['Dispatchability']), 8)

    def test_catalog_and_all_registry_values_are_detached(self):
        data = copy.deepcopy(self.catalog_data); catalog = v.Catalog(data)
        data['sections'][0]['content'] = 'changed'
        row = catalog.section('eligibility'); row.clear()
        self.assertIn('Discoverability', catalog.section('eligibility')['content'])
        data = copy.deepcopy(self.context); snapshot = v.Snapshot(data, self.schemas, catalog)
        data['predicates'].clear(); data['implementations'].clear()
        ref = self.context['subjects'][0]['ref']; snapshot.resolve('subjects', ref).clear()
        self.assertEqual(snapshot.evaluate('checkpoint', self.value('Discoverability-independent-inputs')), 'checkpoint-inputs-consistent')

    def test_each_checkpoint_requires_own_complete_ordered_role_sequence(self):
        for checkpoint in ('Discoverability', 'Resolvability', 'Dispatchability'):
            original = self.value(checkpoint + '-independent-inputs')
            for mode in ('missing', 'duplicate', 'reorder', 'borrowed'):
                value = copy.deepcopy(original)
                if mode == 'missing': value['inputs'].pop()
                elif mode == 'duplicate': value['inputs'].append(copy.deepcopy(value['inputs'][0]))
                elif mode == 'reorder': value['inputs'].reverse()
                else: value['inputs'][0]['role'] = 'operation_authorization' if checkpoint != 'Dispatchability' else 'visibility_policy'
                self.rejected('semantic', 'checkpoint-input-closure', self.snapshot.evaluate, 'checkpoint', value)

    def test_no_checkpoint_follows_from_previous_checkpoint(self):
        for source in ('Discoverability', 'Resolvability', 'Dispatchability'):
            value = self.value(source + '-independent-inputs')
            for target in ('Discoverability', 'Resolvability', 'Dispatchability'):
                if target != source:
                    self.rejected('semantic', 'checkpoint-input-closure', self.snapshot.evaluate, 'checkpoint', {**value, 'checkpoint': target})
        # Resolution is legitimate without a discovery decision when directly addressed;
        # all of its own aggregate predicate inputs still have to be present.
        self.assertEqual(self.snapshot.evaluate('checkpoint', self.value('Resolvability-independent-inputs')), 'checkpoint-inputs-consistent')

    def test_all_access_routes_preserve_all_checkpoint_requirements(self):
        for checkpoint in ('Discoverability', 'Resolvability', 'Dispatchability'):
            original = self.value(checkpoint + '-independent-inputs')
            for access in ('ui', 'headless', 'internal', 'cache', 'direct'):
                value = {**original, 'access': access}
                self.assertEqual(self.snapshot.evaluate('checkpoint', value), 'checkpoint-inputs-consistent')
                self.rejected('semantic', 'checkpoint-input-closure', self.snapshot.evaluate, 'checkpoint', {**value, 'inputs': []})

    def test_every_required_predicate_must_be_current_and_positive(self):
        for checkpoint in ('Discoverability', 'Resolvability', 'Dispatchability'):
            request = self.value(checkpoint + '-independent-inputs')
            for supplied in request['inputs']:
                for field, code in [('current', 'stale-input'), ('positive', 'negative-input')]:
                    data = copy.deepcopy(self.context)
                    next(p for p in data['predicates'] if p['ref'] == supplied['ref'])[field] = False
                    snapshot = v.Snapshot(data, self.schemas, self.catalog)
                    self.rejected('semantic', code, snapshot.evaluate, 'checkpoint', request)

    def test_wrong_subject_role_or_reference_cannot_supply_a_predicate(self):
        original = self.value('Discoverability-independent-inputs')
        value = copy.deepcopy(original); value['inputs'][0]['ref'] = value['inputs'][1]['ref']
        self.rejected('semantic', 'predicate-binding', self.snapshot.evaluate, 'checkpoint', value)
        for field in ('id', 'revision', 'digest'):
            value = copy.deepcopy(original)
            value['inputs'][0]['ref'][field] = 'sha256:' + 'f' * 64 if field == 'digest' else 'wrong'
            self.rejected('semantic', 'reference-binding' if field == 'digest' else 'unknown-predicates', self.snapshot.evaluate, 'checkpoint', value)
        data = copy.deepcopy(self.context)
        other = copy.deepcopy(data['subjects'][0]); other['ref']['id'] += '.other'; data['subjects'].append(other)
        data['predicates'][0]['subject'] = other['ref']
        snapshot = v.Snapshot(data, self.schemas, self.catalog)
        self.rejected('semantic', 'predicate-binding', snapshot.evaluate, 'checkpoint', original)

    def test_subject_profile_scope_consumer_bindings_are_exact(self):
        original = self.value('Discoverability-independent-inputs')
        for field in ('profile', 'scope', 'consumer'):
            value = copy.deepcopy(original)
            value['subject'][field] = self.context['profiles'][1] if field == 'profile' else self.context['scopes'][1] if field == 'scope' else 'another.consumer'
            self.rejected('semantic', 'subject-binding', self.snapshot.evaluate, 'checkpoint', value)
        for field, group in [('profile', 'profiles'), ('scope', 'scopes')]:
            data = copy.deepcopy(self.context); data['subjects'][0][field]['id'] = 'unknown'
            self.rejected('semantic', 'unknown-' + group, v.Snapshot, data, self.schemas, self.catalog)

    def test_duplicates_and_competing_current_predicates_reject(self):
        for group in ('profiles', 'scopes', 'subjects', 'predicates', 'implementations'):
            data = copy.deepcopy(self.context); data[group].append(copy.deepcopy(data[group][0]))
            self.rejected('semantic', 'duplicate-declaration', v.Snapshot, data, self.schemas, self.catalog)
        data = copy.deepcopy(self.context); duplicate = copy.deepcopy(data['predicates'][0]); duplicate['ref']['id'] += '.fork'; data['predicates'].append(duplicate)
        self.rejected('semantic', 'multiply-current-input', v.Snapshot, data, self.schemas, self.catalog)

    def test_same_predicate_identity_cannot_change_digest(self):
        data = copy.deepcopy(self.context); duplicate = copy.deepcopy(data['predicates'][0]); duplicate['ref']['digest'] = 'sha256:' + 'f' * 64; data['predicates'].append(duplicate)
        self.rejected('semantic', 'duplicate-declaration', v.Snapshot, data, self.schemas, self.catalog)
        value = self.value('dispatch-historical-authorization')
        self.rejected('semantic', 'stale-input', self.snapshot.evaluate, 'checkpoint', value)

    def test_explicit_target_declaration_cannot_be_rebound(self):
        original = self.value('accepted-zero-targets')
        for field in original['target_declaration']:
            value = copy.deepcopy(original); value['target_declaration'][field] = 'sha256:' + 'f' * 64 if field == 'source_digest' else 'other'
            self.rejected('semantic', 'target-declaration-binding', self.snapshot.evaluate, 'baseline', value)
        self.rejected('semantic', 'unselected-public-target', self.snapshot.evaluate, 'baseline', {**original, 'target_members': [self.context['profiles'][0]]})

    def test_every_kernel_obligation_stays_required_with_zero_targets(self):
        original = self.value('accepted-zero-targets')
        for index in range(len(original['kernel_obligations'])):
            for classification, code in [('not-applicable', 'kernel-obligation-waiver'), ('unresolved', 'applicability-unresolved')]:
                value = copy.deepcopy(original); value['kernel_obligations'][index]['classification'] = classification
                self.rejected('semantic', code, self.snapshot.evaluate, 'baseline', value)
        for mode in ('missing', 'duplicate', 'reorder', 'unknown'):
            value = copy.deepcopy(original)
            if mode == 'missing': value['kernel_obligations'].pop()
            elif mode == 'duplicate': value['kernel_obligations'].append(copy.deepcopy(value['kernel_obligations'][0]))
            elif mode == 'reorder': value['kernel_obligations'].reverse()
            else: value['kernel_obligations'][0]['obligation'] = 'Provider says optional'
            self.rejected('semantic', 'kernel-obligation-closure', self.snapshot.evaluate, 'baseline', value)

    def test_provider_claim_is_ignored_without_waiving_owned_requirements(self):
        value = self.value('provider-claim-does-not-change-rules')
        self.assertEqual(self.snapshot.evaluate('baseline', value), 'zero-extension-members-kernel-obligations-retained')
        value['kernel_obligations'].clear()
        self.rejected('semantic', 'kernel-obligation-closure', self.snapshot.evaluate, 'baseline', value)

    def test_pair_requires_two_distinct_real_roles_with_owned_work(self):
        value = self.value('two-real-declarations')
        for role in ('DeterministicReferenceImplementation', 'StructuralIndependenceProbe', 'Mock', 'Replay', 'Wrapper'):
            data = copy.deepcopy(self.context); data['implementations'][1]['role'] = role
            snapshot = v.Snapshot(data, self.schemas, self.catalog)
            self.rejected('semantic', 'role-not-real', snapshot.evaluate, 'pair', value)
        for field in ('owns_state_lifetime', 'executed_required_work'):
            data = copy.deepcopy(self.context); data['implementations'][1][field] = False
            snapshot = v.Snapshot(data, self.schemas, self.catalog)
            self.rejected('semantic', 'real-work-unresolved', snapshot.evaluate, 'pair', value)
        self.rejected('semantic', 'duplicate-implementation', self.snapshot.evaluate, 'pair', self.value('duplicate-real'))

    def test_same_engine_identity_version_or_content_is_not_independence(self):
        value = self.value('two-real-declarations')
        for mode in ('same-ref', 'same-id-new-revision', 'renamed-same-content'):
            data = copy.deepcopy(self.context); left, right = data['implementations'][:2]
            if mode == 'same-ref': right['state_engine'] = copy.deepcopy(left['state_engine'])
            elif mode == 'same-id-new-revision': right['state_engine']['id'] = left['state_engine']['id']; right['state_engine']['revision'] = 'r2'
            else: right['state_engine']['digest'] = left['state_engine']['digest']
            snapshot = v.Snapshot(data, self.schemas, self.catalog)
            self.rejected('semantic', 'same-authoritative-engine', snapshot.evaluate, 'pair', value)

    def test_shared_standard_library_does_not_disqualify_real_pair(self):
        self.assertEqual(self.context['implementations'][0]['dependencies'], self.context['implementations'][1]['dependencies'])
        self.assertEqual(self.snapshot.evaluate('pair', self.value('two-real-declarations')), 'pair-declarations-consistent-runtime-proof-still-required')

    def test_pair_consumer_contract_and_declared_ref_are_exact(self):
        value = self.value('two-real-declarations')
        for field in ('consumer', 'contract'):
            for dimension in ('id', 'revision', 'digest'):
                data = copy.deepcopy(self.context)
                data['implementations'][1][field][dimension] = 'sha256:' + 'f' * 64 if dimension == 'digest' else 'changed'
                snapshot = v.Snapshot(data, self.schemas, self.catalog)
                self.rejected('semantic', 'consumer-contract-drift', snapshot.evaluate, 'pair', value)
        value['implementations'][0]['digest'] = 'sha256:' + 'f' * 64
        self.rejected('semantic', 'reference-binding', self.snapshot.evaluate, 'pair', value)

    def test_pair_requires_all_source_build_state_lifetime_mapping_metadata(self):
        for field in ('source', 'build', 'dependencies', 'state_engine', 'transport_model', 'lifetime_model', 'adapter_mapping', 'failure_behavior'):
            data = copy.deepcopy(self.context); del data['implementations'][0][field]
            self.rejected('shape', 'schema', v.Snapshot, data, self.schemas, self.catalog)

    def test_all_symbolic_source_negatives_preserve_snapshot(self):
        before = copy.deepcopy(self.snapshot._data)
        cases = [c for c in self.data['cases'] if c['check'] == 'probe']; self.assertEqual(len(cases), 30)
        for case in cases:
            self.rejected('semantic', case['expected']['code'], self.snapshot.evaluate, 'probe', case['input'])
        self.assertEqual(before, self.snapshot._data)

    def test_all_known_wrong_source_keys_reject_before_outcome(self):
        sources = {c['source'] for c in self.data['cases']}
        for case in self.data['cases']:
            v.validate_source(case)
            for wrong in sources - {case['source']}:
                self.rejected('semantic', 'fixture-source', v.validate_source, {**case, 'source': wrong})

    def test_all_checker_inputs_have_closed_fields(self):
        for name in ('source-eligibility', 'witness-full-boundary', 'Discoverability-independent-inputs', 'accepted-zero-targets', 'two-real-declarations', 'self_declared_not_applicable'):
            case = self.cases[name]
            for field in case['input']:
                value = copy.deepcopy(case['input']); del value[field]
                self.rejected('shape', 'schema', self.snapshot.evaluate, case['check'], value)
            self.rejected('shape', 'schema', self.snapshot.evaluate, case['check'], {**case['input'], 'authorized': True})
        self.rejected('shape', 'unknown-check', self.snapshot.evaluate, 'unknown', {})

    def test_digest_syntax_never_admits_suffixes_or_wrong_hex(self):
        good = 'sha256:' + 'a' * 64
        for token in [good + suffix for suffix in ('\n', '\r', '\r\n', ' ', '\u2028', '0')] + [good[:-1], 'sha256:' + 'A' * 64, 'sha256:' + 'g' * 64]:
            self.rejected('shape', 'schema', self.schemas.check, 'applicability', token, 'digest')
        data = copy.deepcopy(self.context); data['profiles'][0]['digest'] += '\n'
        self.rejected('shape', 'schema', v.Snapshot, data, self.schemas, self.catalog)

    def test_strict_json_nfc_and_resource_limits(self):
        self.rejected('parse', 'duplicate-key', v.common.parse_json, b'{"x":1,"x":2}')
        self.rejected('parse', 'bom', v.common.parse_json, b'\xef\xbb\xbf{}')
        self.rejected('resource', 'size', v.common.parse_json, b' ' * 65537)
        data = copy.deepcopy(self.context); data['subjects'][0]['consumer'] = 'e\u0301'
        self.rejected('canonical', 'nfc', v.Snapshot, data, self.schemas, self.catalog)

    def test_schema_identity_closure_and_offline_references(self):
        with tempfile.TemporaryDirectory(prefix='ct05-schema-', dir=CHECKS) as tmp:
            root = Path(tmp) / 'schemas'; shutil.copytree(ROOT / 'schemas', root)
            path = root / 'applicability.schema.json'; original = path.read_text()
            data = json.loads(original); data['$id'] += '.wrong'; path.write_text(json.dumps(data))
            self.rejected('shape', 'schema-identity', v.Schemas, root)
            data = json.loads(original); data['$defs']['remote'] = {'$ref': 'https://example.invalid/test'}; path.write_text(json.dumps(data))
            self.rejected('shape', 'schema-reference', v.Schemas, root)
            path.write_text(original); (root / 'extra.json').write_text('{}')
            self.rejected('shape', 'schema-closure', v.Schemas, root)

    def test_fixture_file_closure_duplicates_and_source_tamper(self):
        with tempfile.TemporaryDirectory(prefix='ct05-fixtures-', dir=CHECKS) as tmp:
            root = Path(tmp) / 'candidate'; shutil.copytree(ROOT, root)
            path = root / 'fixtures/boundaries.json'; original = path.read_text()
            data = json.loads(original); data['cases'][0]['source'] = 'bp05.independence'
            data['cases'][0]['expected'] = {'outcome': 'reject', 'layer': 'semantic', 'code': 'fixture-source'}
            path.write_text(json.dumps(data, separators=(',', ':')))
            self.rejected('semantic', 'fixture-source', v.run_fixtures, root)
            data = json.loads(original); data['cases'][1]['id'] = data['cases'][0]['id']; path.write_text(json.dumps(data, separators=(',', ':')))
            self.rejected('semantic', 'duplicate-fixture', v.run_fixtures, root)
            path.write_text(original); (root / 'fixtures/hidden.json').write_text('{}')
            self.rejected('shape', 'fixture-closure', v.run_fixtures, root)

    def test_bootstrap_refuses_changed_or_linked_code_before_import(self):
        with tempfile.TemporaryDirectory(prefix='ct05-bootstrap-', dir=CHECKS) as tmp:
            root = Path(tmp); candidate = root / 'applicability_v1'; candidate.mkdir()
            source = root / 'surface_v1'; source.mkdir(); path = source / 'run.py'
            path.write_text("raise AssertionError('must not execute')\n")
            with patch.object(launcher, 'ROOT', candidate), self.assertRaisesRegex(RuntimeError, 'byte drift'): launcher.load_bootstrap()
            path.unlink(); path.symlink_to(ROOT.parent / 'surface_v1/run.py')
            with patch.object(launcher, 'ROOT', candidate), self.assertRaisesRegex(RuntimeError, 'path drift'): launcher.load_bootstrap()

    def test_source_projection_refuses_missing_or_ambiguous_section(self):
        with patch.object(launcher, 'checked', return_value=b'wrong source'):
            self.rejected('semantic', 'source-section', v.expected_catalog)
        self.rejected('semantic', 'source-section', v.extract, 'start start end', 'start', 'end')
        self.rejected('semantic', 'unknown-source-section', self.catalog.section, 'unknown')

    def test_isolated_launch_minimal_environment_and_prepost_verification(self):
        class Boundary:
            calls = 0
            def verify_tools(self, path):
                self.calls += 1
                return Path('/fixture/python'), Path('/fixture/site')
        boundary = Boundary()
        with patch.object(launcher, 'load_checked', return_value=boundary), patch.object(launcher.bootstrap, 'blueprint_check'), patch.object(launcher.subprocess, 'run') as run, patch.object(sys, 'argv', ['run.py', 'fixtures']):
            run.return_value.returncode = 0
            self.assertEqual(launcher.main(), 0)
        args, kwargs = run.call_args
        self.assertEqual(args[0][1:4], ['-I', '-S', '-B'])
        self.assertEqual(kwargs['env'], {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
        self.assertEqual(boundary.calls, 2)

    def test_unisolated_start_fails_before_dependency_import(self):
        result = subprocess.run(['/usr/bin/python3', '-B', str(ROOT / 'run.py'), 'fixtures'], capture_output=True, text=True, env={'PATH': '/usr/bin:/bin'})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Use trusted host Python -I -S -B', result.stderr)


if __name__ == '__main__': unittest.main()
