"""Pure known-dependency scheduling; no authentication, acquisition or read admission."""
from graphlib import CycleError, TopologicalSorter
import re

from local import Rejection

MAX_NODES = 64
MAX_EDGES = 256


def _need(value, code):
    if not value:
        raise Rejection('oad-source-plan', code)


def _label(value):
    _need(type(value) is str and len(value) <= 64 and
          re.fullmatch(r'[a-z][a-z0-9-]*', value) is not None, 'private-label')
    return value


def _labels(values, *, nonempty=False):
    _need(type(values) is tuple and (1 if nonempty else 0) <= len(values) <= MAX_NODES, 'label-list')
    result = tuple(_label(value) for value in values)
    _need(len(result) == len(set(result)), 'duplicate-label')
    return result


def acquisition_order(dependencies, *, required, blocked):
    """Return an internal worklist for exactly the declared reachable graph.

    Composition supplies required sources and blocked unadmitted outputs; none
    of these plain labels is a fact Ref, trustworthy provider or proof. Hidden
    edges and missing real obligations cannot be established by this scheduler.
    """
    _need(type(dependencies) is dict and 0 < len(dependencies) <= MAX_NODES, 'graph-size')
    selected = _labels(required, nonempty=True)
    forbidden = frozenset(_labels(blocked, nonempty=True))
    graph, edges = {}, 0
    for node, prerequisites in tuple(dependencies.items()):
        node = _label(node)
        prerequisites = _labels(prerequisites)
        edges += len(prerequisites)
        _need(edges <= MAX_EDGES, 'edge-budget')
        graph[node] = prerequisites
    _need(not forbidden.intersection(graph), 'blocked-output')
    pending, reachable = list(selected), set()
    while pending:
        node = pending.pop()
        _need(node not in forbidden, 'blocked-dependency')
        _need(node in graph, 'missing-source')
        if node not in reachable:
            reachable.add(node)
            pending.extend(graph[node])
    _need(reachable == set(graph), 'unrelated-source')
    # Sort only private scheduling labels for stable tie-breaking, never opaque
    # revisions or domain facts. graphlib owns cycle detection/topological order.
    ordered_graph = {node: tuple(sorted(graph[node])) for node in sorted(graph)}
    try:
        return tuple(TopologicalSorter(ordered_graph).static_order())
    except CycleError:
        raise Rejection('oad-source-plan', 'dependency-cycle') from None
