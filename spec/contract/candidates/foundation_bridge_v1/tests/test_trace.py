"""CT57 finite, non-grant, bidirectional trace checks."""
import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))
import validate_trace as trace


class TraceTests(unittest.TestCase):
    def setUp(self):
        self.graph = trace.load_trace()

    def rejects(self, graph, code='trace-closure-or-binding'):
        with self.assertRaisesRegex(ValueError, code):
            trace.validate_trace(graph)

    def test_exact_inventory_and_non_grants(self):
        result = trace.validate_trace()
        self.assertEqual((result['source_files'], result['artifacts'], result['checks'],
                          result['fixtures'], result['schema_fields']), (8, 39, 36, 304, 426))
        self.assertFalse(result['complete_contract'])
        self.assertFalse(result['platform_gate'])
        self.assertEqual(len(self.graph['test_methods']), 159)

    def test_real_obligation_edges_and_reverse_links(self):
        units = {row['id']: row for row in self.graph['source_units']}
        checks = {row['id']: row for row in self.graph['checks']}
        fields = {row['id']: row for row in self.graph['schema_fields']}
        cases = {row['id']: row for row in self.graph['fixtures']}
        self.assertIn('ct01.reference', units['m00:74-74']['checks'])
        self.assertIn('ct02.actor', units['m00:158-158']['checks'])
        self.assertIn('ct03.audit', units['m00:65-65']['checks'])
        self.assertIn('ct03.admission', units['m01:105-105']['checks'])
        self.assertIn('ct04.publication', units['m01:50-50']['checks'])
        self.assertIn('ct05.probe', units['m01:146-146']['checks'])
        for check in checks.values():
            self.assertTrue(check['source_units'])
            for sid in check['source_units']:
                self.assertIn(check['id'], units[sid]['checks'])
            for cid in check['positive_cases'] + check['negative_cases']:
                self.assertEqual(cases[cid]['check'], check['id'])
        for field in fields.values():
            for sid in field['source_units']:
                self.assertIn(field['id'], units[sid]['fields'])
            for check in field['checks']:
                self.assertIn(field['id'], checks[check]['schema_fields'])
        for case in cases.values():
            self.assertTrue(set(case['source_units']) <= set(checks[case['check']]['source_units']))
            self.assertTrue(set(case['source_units']) <= set(case['applicability_source_units']))
            for sid in case['source_units']:
                self.assertIn(case['id'], units[sid]['cases'])

    def test_case_evidence_is_narrower_than_check_applicability(self):
        units = {row['id']: row for row in self.graph['source_units']}
        cases = {row['id']: row for row in self.graph['fixtures']}
        demote = cases['ct03:audit-demote']
        self.assertEqual(demote['source_units'], ['m00:72-72'])
        self.assertNotIn('ct03:audit-demote', units['m00:66-66']['cases'])
        self.assertEqual(cases['ct03:audit-retain']['source_units'], ['m00:66-66'])
        self.assertEqual(cases['ct04:source-patterns']['source_units'], ['m01:50-50'])
        self.assertEqual(cases['ct05:source-eligibility']['source_units'],
                         sorted(row['id'] for row in self.graph['source_units']
                                if row['parent'] == 'ct05-region:eligibility'))
        self.assertNotIn('ct05:source-eligibility', units['ct05-region:feasibility:201-201']['cases'])
        self.assertEqual(cases['ct05:narrow_report_satisfies_hypothesis']['source_units'],
                         ['ct05-region:feasibility_adr:380-380'])
        self.assertNotIn('ct05:narrow_report_satisfies_hypothesis',
                         units['ct05-region:checkpoints:143-147']['cases'])
        self.assertEqual(cases['ct04:absence_proves_deletion']['source_units'], [])
        self.assertEqual(cases['ct04:absence_proves_deletion']['evidence_claim'],
                         'source-outside-selected-scope')
        self.assertEqual(cases['ct03:reuse-drops-migration-binding']['source_units'], [])
        self.assertEqual(cases['ct03:reuse-drops-migration-binding']['evidence_claim'],
                         'shape-only-no-domain-evidence')
        self.assertIn('m00:129-129', cases['ct01:unknown-space']['source_units'])
        self.assertNotIn('m00:135-135', cases['ct01:unknown-space']['source_units'])
        self.assertEqual(cases['ct05:unknown-empty-declaration']['source_units'],
                         ['ct05-region:targets:282-291'])
        self.assertEqual(cases['ct05:unresolved-is-not-non-applicable']['source_units'],
                         ['m00:182-182'])
        self.assertEqual(cases['ct05:empty-targets-no-portability-waiver']['source_units'],
                         ['ct05-region:targets:293-299', 'm01:146-146'])

    def test_r27_admission_and_execution_are_not_old_ct04_checks(self):
        units = {row['id']: row for row in self.graph['source_units']}
        for source_id in ('m01:23-23', 'm01:24-24'):
            self.assertNotIn('ct04.rule', units[source_id]['checks'])
            self.assertIn('CT57 bridge overlay', units[source_id]['consumer'])
            self.assertEqual(units[source_id]['disposition'], 'downstream-owned')

    def test_schema_ref_reachability_is_actual_dispatch(self):
        synthetic = {'$defs': {
            'used': {'properties': {'linked': {'type': 'string'}}},
            'unused': {'properties': {'unlinked': {'type': 'string'}}}},
            'properties': {'entry': {'$ref': '#/$defs/used'}}}
        self.assertIn('/$defs/used/properties/linked', trace._reachable(synthetic, ''))
        self.assertNotIn('/$defs/unused/properties/unlinked', trace._reachable(synthetic, ''))
        self.assertIn('/$defs/unused/properties/unlinked', trace._reachable(synthetic, '/$defs/unused'))
        fields = {row['id']: row for row in self.graph['schema_fields']}
        prefix = 'spec/contract/candidates/composition_v1/schemas/composition.schema.json#'
        self.assertEqual(fields[prefix + '/$defs/message/properties/consumer_context']['checks'], ['ct04.inbox'])
        shared = fields[prefix + '/$defs/ref/properties/digest']['checks']
        self.assertIn('ct04.inbox', shared)
        self.assertNotIn('ct04.rule', shared)
        self.assertEqual(fields[prefix + '/$defs/ref/properties/digest']['disposition'], 'predicate-linked-shape')
        fixture = next(row for row in self.graph['schema_fields'] if '/schemas/fixture.schema.json#' in row['id'])
        self.assertEqual(fixture['checks'], [])
        self.assertEqual(fixture['disposition'], 'fixture-loader-shape-only')
        self.assertTrue(fixture['consumer'].endswith(':run_fixtures'))
        ct02_fixture = ('spec/contract/candidates/lineage_v1/schemas/fixture.schema.json#')
        for pointer in ('/$defs/contraction', '/$defs/contraction/properties/parent',
                        '/$defs/contraction/properties/child'):
            self.assertEqual(fields[ct02_fixture + pointer]['checks'], ['ct02.contraction'])
            self.assertEqual(fields[ct02_fixture + pointer]['disposition'], 'predicate-linked-shape')
            self.assertTrue(fields[ct02_fixture + pointer]['consumer'].endswith(':Schemas.check'))
        self.assertEqual(fields[ct02_fixture + '/$defs/operation_probe']['checks'], [])
        self.assertTrue(all('ct05.Catalog.expected_catalog' not in row['consumer']
                            for row in self.graph['source_units']))
        self.assertTrue(all(row['consumer'].endswith(':Snapshot.evaluate')
                            for row in self.graph['checks'] if row['id'].startswith(('ct03.', 'ct04.', 'ct05.'))))
        with self.assertRaisesRegex(ValueError, 'trace-consumer-runner'):
            trace._check_consumer_symbols('ct03', b'class Snapshot:\n def __init__(self): pass\n def evaluate(self): pass\n')

    def test_selected_source_units_are_not_blanket_evidence(self):
        adr = [row for row in self.graph['source_units'] if (row['parent'] or '').startswith('adr:')]
        self.assertTrue(adr)
        self.assertTrue(all(not row['checks'] for row in adr))
        self.assertTrue(all('No CT01–05 predicate' in row['gap'] for row in adr))
        self.assertEqual(len(self.graph['selections']), 29)

    def test_deletion_and_rebinding_each_direction_rejected(self):
        for collection in ('sources', 'artifacts', 'selections', 'source_units', 'schema_fields',
                           'checks', 'fixtures', 'test_methods'):
            with self.subTest(collection=collection):
                changed = copy.deepcopy(self.graph)
                changed[collection].pop()
                self.rejects(changed)
        for collection, field in (('source_units', 'owner'), ('schema_fields', 'consumer'),
                                  ('checks', 'source_units'), ('fixtures', 'source_units')):
            with self.subTest(collection=collection, field=field):
                changed = copy.deepcopy(self.graph)
                changed[collection][0][field] = [] if field == 'source_units' else 'forged-owner-or-consumer'
                self.rejects(changed)
        changed = copy.deepcopy(self.graph)
        changed['complete_contract'] = True
        self.rejects(changed)
        changed['complete_contract'] = 0
        self.rejects(changed)
        changed = copy.deepcopy(self.graph)
        changed['source_units'][0]['start'] = True
        self.rejects(changed)

    def test_fixed_source_pin_is_independent_of_caller_graph(self):
        original = trace._read_bytes
        target = trace.SOURCE_FILES['m00']

        def altered(path):
            raw = original(path)
            return raw + b'changed' if path == target else raw

        with mock.patch.object(trace, '_read_bytes', side_effect=altered):
            self.rejects(self.graph, 'trace-fixed-source-pin')

    def test_graph_is_plain_bounded_json_before_equality(self):
        class Hostile:
            def __eq__(self, other):
                raise AssertionError('caller equality must never execute')

        self.rejects({'x': Hostile()}, 'trace-graph-type')
        cyclic = {}
        cyclic['self'] = cyclic
        self.rejects(cyclic, 'trace-graph-cycle')
        self.rejects({'x': 'x' * (trace.MAX_BYTES + 1)}, 'trace-graph-string')
        self.rejects({'x': 1 << 128}, 'trace-graph-number')
        self.rejects({'x': {'y': {'z': set()}}}, 'trace-graph-type')

    def test_load_is_detached(self):
        a = trace.load_trace()
        a['checks'][0]['source_units'].clear()
        self.assertNotEqual(a, trace.load_trace())
        trace.validate_trace()

    def test_fifo_rejected_before_blocking_open(self):
        scratch = trace.REPO / 'plans/contract_foundation/.checks'
        with tempfile.TemporaryDirectory(prefix='ct57-trace-fifo-', dir=scratch) as temp:
            fifo = Path(temp) / 'source.fifo'
            os.mkfifo(fifo)
            relative = str(fifo.relative_to(trace.REPO))
            code = ('import sys;sys.path.insert(0,"spec/contract/candidates/foundation_bridge_v1");'
                    'import validate_trace as v;'
                    'try_code=None\n'
                    'try:\n v._read_bytes(sys.argv[1])\nexcept ValueError as e:\n'
                    ' print(str(e))\nelse:\n raise SystemExit(3)')
            result = subprocess.run(['/usr/bin/python3', '-I', '-S', '-B', '-c', code, relative],
                                    cwd=trace.REPO, capture_output=True, text=True, timeout=5, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('trace-file', result.stdout)


if __name__ == '__main__':
    unittest.main()
