#!/usr/bin/env python3
"""Unissued CT91: protected committed-cut provenance, never a client read."""
import sys
if not (sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise RuntimeError('Use CT91 verified launcher')
import copy
import hashlib
from pathlib import Path
import run as launcher

a = launcher.native('parent_result_continuation_v1', 'validate_parent_continuation.py')
o = launcher.native('full_run_observation_v1', 'validate_full_run_observation.py')
p, c, need = a.p, o.c, a.need
ERRORS = tuple(dict.fromkeys((*a.Rejection, *o.ERRORS)))
ROOT = Path(__file__).resolve().parent
VERSION = 'ct91.protected-committed-result-cut.v1'
NO_GRANTS = dict(a.NO_GRANTS, fixture_observation_current=False,
                 fixture_full_run_observation_current=False)
DIMENSIONS = ('context', 'history', 'workspace', 'effects', 'leases', 'provider',
              'provider_checkpoint', 'plan', 'step')


def contract_inputs():
    hashes = {name: hashlib.sha256(launcher.read(ROOT / name)).hexdigest()
              for name in ('run.py', 'pins.py', 'validate_result_cut.py')}
    return dict(revision='ct91-unissued-result-cut-resolution-v1', digest=c.digest(hashes),
                parent=a.contract_inputs(), observation=o.contract_inputs(),
                parent_files=c.digest(launcher.pins.FILES))


def response_size(value):
    return len(c.common.canonical_json(value))


def resolve(parent, cut, inputs):
    """Replay complete protected inputs; resolve historical A, granting nothing.

    No model/checker is supplied or returned. This is construction inspection, not
    a remotely callable permission, current read or Context source declaration.
    """
    c.common.canonical_json(inputs)
    need(a.s.same(inputs, contract_inputs()), 'result-cut-contract-inputs')
    c.common.canonical_json(cut)
    need(type(cut) is dict and set(cut) == {'kind', 'id', 'revision', 'digest'} and
         all(type(value) is str for value in cut.values()) and cut['kind'] == 'cut', 'result-cut-reference')
    need(type(parent) is dict and all(type(key) is str for key in parent) and
         set(parent) == {'source', 'authority_source', 'inputs', 'history'}, 'result-cut-bootstrap')
    # Original CT83 validates its bootstrap and each full event, retaining its
    # three fixed complete state segments; never flatten that state into64KiB.
    owner = a.Model(**parent)
    state = owner.execution(); matches = []
    for event in owner.history():
        if event['kind'] != 'continue': continue
        q = event['transition']['execution']['request']
        native = owner._claims[q['idempotency']]['result']['native']
        if native.get('path') != 'A' or not native.get('fixture_execution_applied'): continue
        expected = a.result_cut(event['witness'])
        if a.s.same(cut, expected): matches.append((event, native, expected))
    need(len(matches) == 1, 'result-cut-unresolved')
    event, native, expected = matches[0]; witness = event['witness']
    need(len(native['successors']) == 1, 'result-cut-successor')
    successor = native['successors'][0]
    rows = [row for row in state['history'] if row['ref'] == successor]
    need(len(rows) == 1 and rows[0]['payload']['fact']['cuts'] == [expected] and
         rows[0]['payload']['predecessor'] == witness['current']['run:' + witness['parent']],
         'result-cut-committed-binding')
    owner._integrity()
    result = dict(version=VERSION, historical_provenance=True, replayed_events=len(owner.history()),
        provenance=dict(cut=expected, parent=successor, predecessor=rows[0]['payload']['predecessor'],
                        child=witness['child'], result=witness['result'], witness=p.journal_digest(witness)),
        mapping=dict(status='unavailable', original_cut_namespace_compatible=False,
                     unknown_source_dimensions=list(DIMENSIONS)),
        projection=None, snapshot=None, events=None, source_bundle=None, grants=copy.deepcopy(NO_GRANTS))
    response_size(result)
    return copy.deepcopy(result)


def check_source():
    launcher.verify_sources(); a.launcher.verify_sources(); a.r.check_source(); a.n.check_source(); o.check_source()
    return dict(committed_provenance_only=True, protected_construction_only=True,
                original_full_run_observation=False, contract_issued=False, platform_gate=False)
