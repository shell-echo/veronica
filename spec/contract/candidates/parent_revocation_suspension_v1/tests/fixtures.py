"""Genuine immutable CT97 revoked prefix and original native CT06 fixture oracle."""
import copy
import sys
from unittest.mock import patch
import validate_suspension as v

with patch.dict(sys.modules, {'validate_resource_fencing': v.g}):
    original = v.launcher.native('parent_resource_fencing_v1', 'tests/fixtures.py')
ef = original.joint.parent.child.base.ef


def fixture():
    case = original.fixture()
    revoked = original.resource_event(case, 'revoke')
    case['model'].apply(revoked)
    source = original.construction(case)
    model = v.Model(source, v.contract_inputs())
    return dict(model=model)


def event(model, identity='ct98-protect', handling='satisfied', source_cuts='satisfied', disposition='permit'):
    cfg = model._source._bootstrap['parent']['source']['config']
    q = ef.request(model._execution._machine, 'run.request-suspend', run=cfg['parent'],
                   identity=identity, data={'mode': 'protective'})
    q.update(actor=v.e.digest(cfg['actor']), lineage=model._execution._machine.snapshot()['runs'][cfg['parent']]['lineage'])
    env = ef.oracle(q)
    for proof in env['proofs']:
        if proof['role'] in ('handling', 'source_cuts'):
            proof['status'] = handling if proof['role'] == 'handling' else source_cuts
            body = {k: val for k, val in proof.items() if k != 'ref'}
            proof['ref'] = v.e.ref('predicate', 'ct98-fixture:' + proof['role'] + ':' + identity, '1', body)
    transition = dict(kind='transition', execution=env, database=None, decision=None, command=None,
                      now=model._execution._now)
    witness = model.prepare(transition)
    env['proofs'] = [v.protection_proof(q, witness) if x['role'] == 'protection' else x for x in env['proofs']]
    env['decision']['inputs'] = [x['ref'] for x in env['proofs']]
    env['decision']['disposition'] = disposition
    ef.seal_decision(env)
    return dict(kind='suspend', transition=transition, witness=witness)


def construction(model):
    return dict(source=model.source_bootstrap(), inputs=v.contract_inputs(), history=model.history())
