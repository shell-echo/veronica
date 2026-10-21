"""Genuine CT101 final consumption and separately authorized CT07 predicates."""
import copy
import sys
from unittest.mock import patch
import validate_progress_observation as v

with patch.dict(sys.modules, {'validate_intent_consumption': v.v}):
    original = v.launcher.native('protective_intent_consumption_v1', 'tests/fixtures.py')
with patch.dict(sys.modules, {'validate_context': v.c}):
    path = 'spec/contract/candidates/context_v1/tests/test_context_contract.py'
    context = v.launcher.load('_ct102_context_fixture', v.launcher.REPO / path, v.launcher.pins.FILES[path])


def fixture():
    owner = original.fixture()['model']
    attempt = owner.apply(original.event(owner))['native']['attempt']
    owner.apply(original.event(owner, 'consume', attempt=attempt))
    return dict(model=v.Model(owner.bootstrap(), v.contract_inputs()))


def envelope(model, cursor=None, outcomes=None, view=None):
    view = model.view() if view is None else copy.deepcopy(view)
    if cursor is not None: view['request']['cursor'] = copy.deepcopy(cursor)
    db = v.Database(view['database'], v.Schemas()); refs = []
    dependencies = db.closure(view['request'])
    for role, issuer in v.c.roles(view['request']):
        row = v.c.record('predicate', 'ct102.fixture:' + role, dict(role=role, issuer=issuer,
            request_digest=v.c.digest(view['request']), inputs_digest=v.c.digest(dependencies),
            upstream=copy.deepcopy(refs), outcome=(outcomes or {}).get(role, 'permit')))
        view['database']['records'].append(row); view['database']['current'].append(row['ref']); refs.append(row['ref'])
    return v.bind_reconnect(dict(view, proofs=refs), model)


def construction(model):
    return model.bootstrap()
