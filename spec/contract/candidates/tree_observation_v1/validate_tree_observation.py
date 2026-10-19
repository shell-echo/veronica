#!/usr/bin/env python3
"""Unissued CT80: one exact root/direct-child tree, three separately governed reads."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT80 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

w = launcher.load_base()
b, c, p, need, ERRORS = w.b, w.c, w.p, w.need, w.ERRORS
ROOT = Path(__file__).resolve().parent
VERSION = 'ct80.fixed-tree-observation.v1'
MAX_READ_BYTES = 327808
NO_GRANTS = dict(b.NO_GRANTS, fixture_workorder_observation_current=False, fixture_tree_observation_current=False)


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_tree_observation.py')}
    return dict(revision='ct80-unissued-fixed-tree-observation-v1', digest=c.digest(hashes),
                parent_files=c.digest(launcher.pins.FILES))


def members(state):
    wo, runs = state['workorder'], state['runs']
    need(wo is not None and len(runs) == 2 and wo['root'] in runs, 'fixed-tree-profile')
    root = runs[wo['root']]
    need(root['parent'] is None and len(root['children']) == 1, 'fixed-tree-profile')
    child_id = next(iter(root['children'].values()))
    need(child_id in runs and child_id != root['id'], 'fixed-tree-profile')
    child = runs[child_id]
    need(child['parent'] == root['id'] and not child['children'], 'fixed-tree-profile')
    need(all(fact['workorder'] == wo['id'] and fact['lineage'] == wo['lineage']
             for fact in (root, child)), 'tree-lineage')
    return root['id'], child_id


def read_size(value):
    """Exact full outer JCS length, without flattening native 64-KiB segments."""
    need(type(value) is dict and all(type(k) is str for k in value) and
         set(value) == {'version', 'cut', 'authorization', 'workorder', 'runs'}, 'tree-envelope-shape')
    need(type(value['version']) is str and value['version'] == VERSION, 'tree-version')
    runs = value['runs']
    need(type(runs) is list and len(runs) == 2, 'tree-coverage')
    for row in runs:
        need(type(row) is dict and all(type(k) is str for k in row) and
             set(row) == {'run', 'envelope'} and type(row['run']) is str, 'tree-run-shape')
    metadata = dict(version=value['version'], cut=value['cut'], runs=[dict(run=x['run']) for x in runs])
    total = len(c.common.canonical_json(metadata))
    total += 17 + len(c.common.canonical_json(value['authorization']))
    total += 13 + len(c.common.canonical_json(value['workorder']))
    total += sum(12 + len(c.common.canonical_json(x['envelope'])) for x in runs)
    need(total <= MAX_READ_BYTES, 'tree-read-budget')
    return total


def group_request(cut):
    """Private exact request commitment; no formal cut fact or permission issuance."""
    return dict(operation='reconnect', actor=c.record('actor', 'ct61:' + c.digest(cut['actor']), cut['actor'])['ref'],
                purpose='observe fixed execution tree',
                cut=c.record('tree-observation-cut', 'ct80:' + c.digest(cut), cut)['ref'])


def group_proofs(envelope, cut):
    need(type(envelope) is dict and set(envelope) == {'request', 'database', 'proofs'}, 'tree-authorization-shape')
    request = group_request(cut)
    need(p.same_state(envelope['request'], request), 'tree-authorization-request')
    db = c.Database(envelope['database'], c.Schemas()); db.bind(request)
    refs = envelope['proofs']
    need(type(refs) is list and len(refs) == len(c.roles(request)) and
         all(type(ref) is dict and any(row['ref'] == ref for row in db.data['records']) for ref in refs),
         'tree-predicate-closure')
    need(len(db.data['records']) == len(refs) and db.data['current'] == refs and
         all(row['ref']['kind'] == 'predicate' for row in db.data['records']), 'tree-predicate-closure')
    c.proofs(db, request, refs, db.closure(request))


class Model(w.Model):
    def __init__(self, execution, database, config, inputs, tree_inputs, history=()):
        c.common.json_value(tree_inputs)
        need(p.same_state(tree_inputs, contract_inputs()), 'tree-contract-inputs')
        super().__init__(execution, database, config, inputs, history)
        self._tree_inputs = copy.deepcopy(tree_inputs)
        self._tree_members = members(self._execution._machine.snapshot())
        self._bootstrap['tree_inputs'] = copy.deepcopy(tree_inputs)

    def _integrity(self):
        need(self._execution._authority._auth.owner is self._execution._authority, 'execution-owner-link')
        state = self._state()
        if self._verification is not None and p.same_state(state, self._verification['state']) and \
                p.same_state(self._bootstrap, self._verification['bootstrap']): return
        reference = Model(**copy.deepcopy(self._bootstrap))
        for event in self._history: reference._accept(event)
        need(p.same_state(state, reference._state()), 'composition-state-integrity')
        self._verification = copy.deepcopy(dict(state=state, bootstrap=self._bootstrap))

    def _tree_cut(self):
        state = self._execution._machine.snapshot()
        need(members(state) == self._tree_members, 'fixed-tree-profile')
        wo = state['workorder']
        refs = [state['current']['workorder:' + wo['id']]] + [state['current']['run:' + x] for x in self._tree_members]
        records = {c.key(row['ref']): row for row in state['history']}
        sources = [dict(source=ref, canonical_digest=c.digest(records[c.key(ref)]),
                        byte_length=len(c.common.canonical_json(records[c.key(ref)]))) for ref in refs]
        cut = dict(inputs=self._tree_inputs, scope=self._bootstrap['execution']['scope'],
            actor=self._bootstrap['execution']['actor'],
            topology=dict(workorder=wo['id'], root=self._tree_members[0], child=self._tree_members[1]),
            sources=sources, workorder_cut=self._workorder_cut(),
            run_cuts=[dict(run=run, cut=self._cut(run)) for run in self._tree_members])
        c.common.canonical_json(cut)
        return copy.deepcopy(cut)

    def tree_view(self):
        self._integrity()
        cut = self._tree_cut()
        return dict(version=VERSION, cut=cut, authorization=dict(request=group_request(cut)), workorder=self._workorder_view(),
                    runs=[dict(run=run, view=self._view(run)) for run in self._tree_members])

    def reconnect_tree(self, envelope):
        self._integrity()
        read_size(envelope)
        cut = self._tree_cut()
        need(p.same_state(envelope['cut'], cut), 'tree-current-cut')
        need([row['run'] for row in envelope['runs']] == list(self._tree_members), 'tree-coverage')
        group_proofs(envelope['authorization'], cut)
        # Keep validating later nodes after an earlier *delivery* gap. A refusal
        # raises; no partial or unresolved tree can hide another node's denial.
        results = [self.reconnect_workorder(envelope['workorder'])]
        results += [self.reconnect(row['envelope'], row['run']) for row in envelope['runs']]
        self._integrity()
        need(p.same_state(cut, self._tree_cut()), 'tree-cut-changed')
        labels = [('workorder', cut['topology']['workorder'])] + [('run', x) for x in self._tree_members]
        gaps = [dict(kind=kind, id=identity, reason=result['reason'])
                for (kind, identity), result in zip(labels, results) if result['disposition'] == 'unresolved']
        if gaps:
            return dict(NO_GRANTS, disposition='unresolved', reason='tree-publication-gap', gaps=gaps,
                        cut=None, sources=None, workorder=None, runs=None)
        need(all(result['disposition'] == 'observed' for result in results), 'tree-node-observation')
        records = {c.key(row['ref']): row for row in self._projection['records']}
        sources = [result['sources'][0] for result in results]
        result = dict(NO_GRANTS, disposition='observed', cut=cut, cut_digest=c.digest(cut), sources=sources,
            workorder=results[0]['workorder'],
            runs=[dict(run=run, projection=copy.deepcopy(records[c.key(ref)]))
                  for run, ref in zip(self._tree_members, sources[1:])],
            gap_detected=any(r.get('gap_detected', False) for r in results))
        result['fixture_tree_observation_current'] = True
        return copy.deepcopy(result)


def check_source():
    launcher.verify_sources(); w.check_source()
    return dict(fixed_root_direct_child=True, contract_issued=False, platform_gate=False)
