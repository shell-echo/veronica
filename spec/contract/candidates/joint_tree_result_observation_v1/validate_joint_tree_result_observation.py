#!/usr/bin/env python3
"""Unissued CT89: actual CT88 result close and a minimized joint closed snapshot."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT89 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

o = launcher.native('tree_result_observation_v1', 'validate_tree_result_observation.py')
g = launcher.native('tree_observation_v1', 'validate_tree_observation.py')
b, c, p, need = o.b, o.c, o.p, o.need
ERRORS = tuple(dict.fromkeys((*o.ERRORS, *g.ERRORS)))
ROOT = Path(__file__).resolve().parent
VERSION = 'ct89.fixed-tree-observation.v1'
NO_GRANTS = dict(o.NO_GRANTS, fixture_tree_observation_current=False)


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_joint_tree_result_observation.py')}
    return dict(revision='ct89-unissued-joint-closed-snapshot-v1', digest=c.digest(hashes),
                source_inputs=o.contract_inputs(), tree_inputs=g.contract_inputs(),
                parent_files=c.digest(launcher.pins.FILES))


def read_size(value):
    need(type(value) is dict and all(type(key) is str for key in value), 'tree-envelope-shape')
    need(type(value.get('version')) is str and value['version'] == VERSION, 'tree-version')
    # The original complete five-document accounting remains exact: equal-length versions.
    need(len(VERSION) == len(g.VERSION), 'tree-version-length')
    return g.read_size(dict(value, version=g.VERSION))


def snapshot_request(cut):
    return dict(operation='reconnect', actor=c.record('actor', 'ct61:' + c.digest(cut['actor']), cut['actor'])['ref'],
                purpose='observe fixed closed run snapshot',
                cut=c.record('closed-run-observation-cut', 'ct89:' + c.digest(cut), cut)['ref'])


def snapshot_proofs(envelope, cut):
    need(type(envelope) is dict and set(envelope) == {'request', 'database', 'proofs'}, 'snapshot-authorization-shape')
    request = snapshot_request(cut)
    need(p.same_state(envelope['request'], request), 'snapshot-authorization-request')
    db = c.Database(envelope['database'], c.Schemas()); db.bind(request)
    refs = envelope['proofs']
    need(type(refs) is list and len(refs) == len(c.roles(request)) and
         all(type(ref) is dict and any(row['ref'] == ref for row in db.data['records']) for ref in refs),
         'snapshot-predicate-closure')
    need(len(db.data['records']) == len(refs) and db.data['current'] == refs and
         all(row['ref']['kind'] == 'predicate' for row in db.data['records']), 'snapshot-predicate-closure')
    c.proofs(db, request, refs, db.closure(request))


class Model(o.Model):
    def __init__(self, source, config, inputs, tree_inputs, history=()):
        o.r.p.bounded(tree_inputs)
        need(p.same_state(tree_inputs, contract_inputs()), 'joint-contract-inputs')
        super().__init__(source, config, inputs, history)
        state = self._result.execution(); runs = g.members(state)
        self._reader = dict(inputs=copy.deepcopy(tree_inputs), members=list(runs),
            sources=[copy.deepcopy(state['current']['run:' + run]) for run in runs])
        o.r.p.bounded(self._reader); self._reader_seal = copy.deepcopy(self._reader)

    def _integrity(self):
        actual = super()._integrity()
        o.r.p.bounded(self._reader); o.r.p.bounded(self._reader_seal)
        need(p.same_state(self._reader, self._reader_seal), 'reader-state-integrity')
        state = self._result._authority._machine.snapshot()  # Already checked by the complete native integrity above.
        need(list(g.members(state)) == self._reader['members'] and
             [state['current']['run:' + run] for run in self._reader['members']] == self._reader['sources'],
             'closed-run-baseline-drift')
        return actual

    def snapshot(self):
        return copy.deepcopy(dict(native=self._integrity(), reader=self._reader))

    def _summaries(self, state):
        # The causal WorkOrder is the revision current when this immutable Run was emitted.
        causal, selected = None, {}
        for row in state['history']:
            if row['ref']['kind'] == 'workorder': causal = row['ref']
            elif row['ref'] in self._reader['sources']:
                need(causal is not None, 'snapshot-causal-workorder')
                fact = row['payload']['fact']
                need(fact['phase'] == 'closed' and fact['outcome'] in ('succeeded', 'failed'), 'closed-run-profile')
                body = dict(lineage=dict(zip(('business', 'client', 'tenant', 'principal'), fact['lineage'])),
                            workorder=copy.deepcopy(causal), phase=fact['phase'],
                            outcome=fact['outcome'], ownership=fact['ownership'])
                selected[row['ref']['id']] = c.record('closed-run-snapshot',
                    'ct89:' + c.digest([self._reader['inputs'], row['ref']]), body, row['ref']['revision'])
        need(set(selected) == set(self._reader['members']), 'snapshot-coverage')
        return selected

    def _tree_cut(self):
        state = self._result.execution(); wo = state['workorder']
        need(wo['phase'] == 'closed', 'closed-workorder-required')
        summaries = self._summaries(state)
        refs = [state['current']['workorder:' + wo['id']], *self._reader['sources']]
        records = {c.key(row['ref']): row for row in state['history']}
        return dict(inputs=self._reader['inputs'], actor=self._bootstrap['profile']['actor'],
            scope=self._bootstrap['config']['scope'],
            topology=dict(workorder=wo['id'], root=self._reader['members'][0], child=self._reader['members'][1]),
            sources=[dict(source=ref, canonical_digest=c.digest(records[c.key(ref)]),
                          byte_length=len(c.common.canonical_json(records[c.key(ref)]))) for ref in refs],
            workorder_cut=self._workorder_cut(),
            run_cuts=[dict(run=run, source=ref, snapshot=summaries[run]['ref'],
                           baseline=True, sequence='0', events=[], receipt=None, watermark=None)
                      for run, ref in zip(self._reader['members'], self._reader['sources'])])

    def _run_cut(self, run, cut=None):
        need(type(run) is str, 'snapshot-run-profile')
        cut = self._tree_cut() if cut is None else cut
        need(run in self._reader['members'], 'snapshot-run-profile')
        return dict(actor=cut['actor'], purpose='observe fixed closed run snapshot',
                    tree_cut=cut, run=run, snapshot=next(x for x in cut['run_cuts'] if x['run'] == run))

    def tree_view(self):
        self._integrity(); cut = self._tree_cut()
        return copy.deepcopy(dict(version=VERSION, cut=cut, authorization=dict(request=g.group_request(cut)),
            workorder=self._workorder_view(),
            runs=[dict(run=run, request=snapshot_request(self._run_cut(run, cut))) for run in self._reader['members']]))

    def _read_snapshot(self, envelope, run, tree_cut):
        c.common.canonical_json(envelope)
        snapshot_proofs(envelope, self._run_cut(run, tree_cut))
        row = self._summaries(self._result._authority._machine.snapshot())[run]
        return copy.deepcopy(dict(NO_GRANTS, disposition='observed', sources=[row['ref']], snapshot=row))

    def reconnect_snapshot(self, envelope, run):
        self._integrity(); cut = self._tree_cut()
        result = self._read_snapshot(envelope, run, cut)
        self._integrity(); need(p.same_state(cut, self._tree_cut()), 'snapshot-cut-changed')
        return result

    def reconnect_tree(self, envelope):
        self._integrity(); read_size(envelope); cut = self._tree_cut()
        need(p.same_state(envelope['cut'], cut), 'tree-current-cut')
        need([row['run'] for row in envelope['runs']] == self._reader['members'], 'tree-coverage')
        g.group_proofs(envelope['authorization'], cut)
        results = [self.reconnect_workorder(envelope['workorder'])]
        results += [self._read_snapshot(row['envelope'], row['run'], cut) for row in envelope['runs']]
        self._integrity(); need(p.same_state(cut, self._tree_cut()), 'tree-cut-changed')
        if results[0]['disposition'] == 'unresolved':
            gaps = [dict(kind='workorder', id=cut['topology']['workorder'], reason=results[0]['reason'])]
            return copy.deepcopy(dict(NO_GRANTS, disposition='unresolved', reason='tree-publication-gap',
                                      gaps=gaps, cut=None, sources=None, workorder=None, runs=None))
        need(all(result['disposition'] == 'observed' for result in results), 'tree-node-observation')
        return copy.deepcopy(dict(NO_GRANTS, disposition='observed', fixture_tree_observation_current=True,
            cut=cut, cut_digest=c.digest(cut), sources=[result['sources'][0] for result in results],
            workorder=results[0]['workorder'],
            runs=[dict(run=run, projection=result['snapshot']) for run, result in zip(self._reader['members'], results[1:])],
            gap_detected=results[0].get('gap_detected', False)))


def check_source():
    launcher.verify_sources(); o.check_source(); g.check_source()
    return dict(actual_result_close=True, minimized_closed_snapshots=True, contract_issued=False, platform_gate=False)
