"""Known acquisition-graph structure only; no source authentication/admission tests."""
import copy
import unittest

import local as m
import source_plan as p

BLOCKED = ('a-output', 'b-output')


class SourcePlanTests(unittest.TestCase):
    def order(self, graph, required, blocked=BLOCKED):
        return p.acquisition_order(graph, required=required, blocked=blocked)

    def rejected(self, graph, required, blocked=BLOCKED):
        with self.assertRaises(m.Rejection):
            self.order(graph, required, blocked)

    def test_declared_dependencies_precede_each_required_source(self):
        graph = {'policy': ('governance-input',), 'reader': ('identity-input',),
                 'local': (), 'identity-input': (), 'governance-input': ()}
        order = self.order(graph, ('policy', 'reader', 'local'))
        self.assertEqual(set(order), set(graph))
        self.assertEqual(len(order), len(graph))
        for node, dependencies in graph.items():
            for dependency in dependencies:
                self.assertLess(order.index(dependency), order.index(node))

    def test_shared_dependency_is_scheduled_once(self):
        graph = {'policy': ('root',), 'mapping': ('root',), 'reader': ('root',), 'root': ()}
        result = self.order(graph, ('policy', 'mapping', 'reader'))
        self.assertEqual(result.count('root'), 1)
        self.assertEqual(result[0], 'root')

    def test_order_is_stable_across_input_and_dependency_permutations(self):
        a = {'end': ('left', 'right'), 'left': (), 'right': ()}
        b = {'right': (), 'left': (), 'end': ('right', 'left')}
        self.assertEqual(self.order(a, ('end', 'left')), self.order(b, ('left', 'end')))

    def test_direct_cycle_is_rejected(self):
        self.rejected({'policy': ('policy',)}, ('policy',))

    def test_indirect_cycle_is_rejected_without_exporting_cycle_nodes(self):
        graph = {'policy': ('sensitive-private-path',), 'sensitive-private-path': ('root',), 'root': ('policy',)}
        with self.assertRaises(m.Rejection) as error:
            self.order(graph, ('policy',))
        self.assertNotIn('sensitive-private-path', str(error.exception))

    def test_unadmitted_output_cannot_supply_direct_or_indirect_input(self):
        self.rejected({'policy': ('a-output',)}, ('policy',))
        self.rejected({'policy': ('helper',), 'helper': ('b-output',)}, ('policy',))
        # Declaring the blocked output to be a terminal does not bless it.
        self.rejected({'policy': ('a-output',), 'a-output': ()}, ('policy',))
        self.rejected({'root': ()}, ('a-output',))

    def test_missing_required_or_transitive_source_is_not_an_implicit_root(self):
        self.rejected({'root': ()}, ('missing',))
        self.rejected({'policy': ('helper',), 'helper': ('missing',)}, ('policy',))

    def test_unrelated_nodes_are_not_added_to_worklist(self):
        self.rejected({'policy': (), 'directory': ()}, ('policy',))
        self.rejected({'policy': (), 'irrelevant-cycle': ('irrelevant-cycle',)}, ('policy',))

    def test_duplicate_dependencies_and_selection_labels_reject(self):
        self.rejected({'policy': ('root', 'root'), 'root': ()}, ('policy',))
        self.rejected({'policy': ()}, ('policy', 'policy'))
        self.rejected({'policy': ()}, ('policy',), ('a-output', 'a-output'))

    def test_input_is_unchanged_and_result_is_only_a_worklist(self):
        graph = {'policy': ('root',), 'root': ()}
        before = copy.deepcopy(graph)
        result = self.order(graph, ('policy',))
        self.assertEqual(graph, before)
        self.assertIs(type(result), tuple)
        graph['root'] = ('b-output',)
        self.assertEqual(result, ('root', 'policy'))
        self.rejected(graph, ('policy',))
        for flag in ('authenticated', 'current', 'allowed', 'independent', 'read_admitted'):
            self.assertFalse(hasattr(result, flag))

    def test_only_bounded_plain_metadata_is_accepted(self):
        class ActiveMapping(dict):
            def items(self):
                raise AssertionError('callback must not run')
        self.rejected(ActiveMapping(policy=()), ('policy',))
        for graph, required, blocked in [
            ([], ('policy',), BLOCKED), ({}, ('policy',), BLOCKED),
            ({'policy': []}, ('policy',), BLOCKED), ({'policy': ()}, ['policy'], BLOCKED),
            ({'policy': ()}, (), BLOCKED), ({'policy': ()}, ('policy',), []),
            ({'policy': ()}, ('policy',), ())]:
            self.rejected(graph, required, blocked)

    def test_labels_are_private_exact_ascii_not_wildcards_or_fact_refs(self):
        for value in ['', '*', 'root/*', ' root', 'root ', 'Root', 'r\u043eot', 'x' * 65, True, ('Ref',)]:
            self.rejected({value: ()}, (value,))
        self.rejected({'policy': (True,)}, ('policy',))

    def test_node_and_edge_limits_fail_closed_without_truncation(self):
        graph = {'n0': ()}
        for i in range(1, 64):
            graph['n' + str(i)] = ('n' + str(i - 1),)
        self.assertEqual(len(self.order(graph, ('n63',))), 64)
        graph['n64'] = ('n63',)
        self.rejected(graph, ('n64',))
        dense = {'n' + str(i): tuple('n' + str(j) for j in range(min(i, 5))) for i in range(64)}
        self.assertGreater(sum(map(len, dense.values())), 256)
        self.rejected(dense, tuple(dense))

    def test_no_implicit_a_handling_or_b_second_oad_prerequisite(self):
        # Labels are scheduling metadata, not A owners or proof admission.
        direct = {'policy': (), 'reader': (), 'local': ()}
        self.assertEqual(set(self.order(direct, tuple(direct))), set(direct))
        external = dict(direct, privacy=('independent-path',), **{'independent-path': ()})
        order = self.order(external, ('policy', 'reader', 'local', 'privacy'))
        self.assertLess(order.index('independent-path'), order.index('privacy'))
        self.assertNotIn('a-output', order)
        self.assertNotIn('b-output', order)
        # An omitted real edge cannot be detected by a structural scheduler.
        # Both worklists remain unverified; neither authorizes a read.
        partial = {'policy': ()}
        self.assertEqual(self.order(partial, ('policy',)), ('policy',))


if __name__ == '__main__':
    unittest.main()
