import copy
import socket
import sys
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import validate_trace as v


class TraceTests(unittest.TestCase):
    def changed(self, edit):
        graph = v.load_trace(); edit(graph)
        with self.assertRaises(v.Invalid): v.validate_trace(graph)

    def test_trace_has_exact_closed_rows_and_explicit_narrative_gaps(self):
        graph = v.load_trace(); summary = v.validate_trace(graph)
        self.assertEqual(summary['matrix_rows'], 18)
        self.assertEqual(len({r['operation'] for r in graph['rows']}), 18)
        self.assertEqual(sum(u['coverage'] == v.COVERAGE for u in graph['source_units']), 18)
        self.assertTrue(all(u['gap'] for u in graph['source_units']))
        self.assertFalse(summary['full_contract']); self.assertFalse(summary['operation_authorized'])

    def test_missing_duplicate_extra_rows_reject(self):
        for edit in (lambda g:g['rows'].pop(), lambda g:g['rows'].append(copy.deepcopy(g['rows'][0])),
                     lambda g:g['rows'][0].update(operation='wo.invented')):
            with self.subTest(edit=edit): self.changed(edit)

    def test_source_unit_omission_and_span_rebinding_reject(self):
        self.changed(lambda g:g['source_units'].pop())
        self.changed(lambda g:g['source_units'][0]['source'].update(sha256='0'*64))
        self.changed(lambda g:g['rows'][0].update(source_unit=g['rows'][1]['source_unit']))

    def test_schema_field_and_operation_reassignment_reject(self):
        self.changed(lambda g:g['rows'][0].update(schema=g['rows'][1]['schema']))
        self.changed(lambda g:g['schema_fields'].pop(next(iter(g['schema_fields']))))

    def test_code_declaration_or_consumer_rebinding_reject(self):
        self.changed(lambda g:g['rows'][0].update(declaration=g['rows'][1]['declaration']))
        self.changed(lambda g:g['rows'][0].update(consumers=['Machine.observation']))
        self.changed(lambda g:g['code_symbols']['Machine.apply'].update(first=1))

    def test_fixture_rebinding_or_test_link_removal_reject(self):
        self.changed(lambda g:g['rows'][0].update(fixtures=g['rows'][1]['fixtures']))
        self.changed(lambda g:g['rows'][0]['tests'].pop())
        self.changed(lambda g:g['upstream_tests'].pop())

    def test_shape_or_whole_row_or_global_success_cannot_be_claimed(self):
        self.changed(lambda g:g.update(full_contract=True))
        self.changed(lambda g:g.update(whole_row_predicates_complete=True))
        self.changed(lambda g:g['rows'][0].update(coverage='all-predicates-proven'))
        self.changed(lambda g:g['schema_fields'][next(iter(g['schema_fields']))].update(evidence='semantic-proof'))

    def test_exact_types_and_bounded_graph_reject(self):
        self.changed(lambda g:g.update(full_contract=0))
        self.changed(lambda g:g.update(extra=1.0))
        value=[]; value.append(value)
        with self.assertRaises(v.Invalid):v.bounded(value)
        with self.assertRaises(v.Invalid):v.bounded('x'*1048577)

    def test_duplicate_json_keys_deep_json_and_numbers_reject(self):
        for raw in (b'{"a":1,"a":2}', b'['*65+b'0'+b']'*65, b'{"x":NaN}', b'{"x":1.5}',
                    b'{"x":'+b'9'*10000+b'}',b'{"x":',b'\xff'):
            with self.subTest(raw=raw[:30]),patch.object(v.launcher,'read',return_value=raw),self.assertRaises(v.Invalid):
                v.load_trace()

    def test_detached_results_and_native_namespaces(self):
        first=v.load_trace(); first['rows'].clear()
        self.assertEqual(len(v.load_trace()['rows']),18)
        self.assertIs(v.fixture.v,v.native)
        self.assertIsNot(v.fixture.launcher,v.launcher)
        self.assertIs(sys.modules['run'],v.launcher)

    def test_source_pin_and_symlink_drift_fail_before_execution(self):
        relative=next(iter(v.launcher.pins.FILES))
        with patch.dict(v.launcher.pins.FILES,{relative:'0'*64}),self.assertRaises(RuntimeError):
            v.launcher.verify_sources()
        scratch=v.REPO/'plans/contract_foundation/.checks/ct75-path-tests'
        scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as directory:
            target=Path(directory)/'source'; target.write_bytes(b'{}')
            link=Path(directory)/'link';link.symlink_to(target)
            with self.assertRaises(RuntimeError):v.launcher.read(link)

    def test_native_edge_mismatch_is_not_a_trace_pass(self):
        graph=v.load_trace()
        with patch.dict(v.native.RUN_EDGES,{'activate':(('closed',),'running')}),self.assertRaises(v.Invalid):
            v.check_edges(graph)
        v.check_edges(graph)


class NativeTests(unittest.TestCase):
    def test_all_rows_actual_native_application_and_common_counterexamples(self):
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            result=v.exercise_matrix()
        self.assertEqual(len(result['rows']),18)
        self.assertEqual(result['rows']['run.create-root'],['inside-wo.create-only','absent-workorder-refused','standalone-refused'])
        for operation,cases in result['rows'].items():
            if operation=='run.create-root':continue
            self.assertEqual(cases,['positive','phase-members','missing','binding','stale','refuse','unknown',
                                    'expected-current','digest','exact-replay','payload-conflict'])
        self.assertFalse(result['full_contract']);self.assertFalse(result['operation_authorized'])

    def test_exact_native_fixture_source_and_no_extra_row(self):
        self.assertIs(v.fixture.v.Machine,v.native.Machine)
        self.assertEqual(set(v.fixture.ORACLE_BASE),{r['operation'] for r in v.load_trace()['rows']})
        v.native.check_source()
