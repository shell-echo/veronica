"""Actual CT98 protection A and separately guarded original CT30 commit."""
import copy
import sys
from unittest.mock import patch
import validate_intent_publication as v

with patch.dict(sys.modules, {'validate_suspension': v.v}):
    original = v.launcher.native('parent_revocation_suspension_v1', 'tests/fixtures.py')
with patch.dict(sys.modules, {'validate_publication': v.p}):
    path = 'spec/contract/candidates/publication_v1/tests/test_publication_contract.py'
    publication = v.launcher.load('_ct99_publication_fixture', v.launcher.REPO / path, v.launcher.pins.FILES[path])


def fixture():
    owner = original.fixture()['model']
    result = owner.apply(original.event(owner, identity='ct99-source-protection'))
    if result['native']['path'] != 'A': raise AssertionError('actual CT98 protection A required')
    source = original.construction(owner)
    cfg = source['source']['parent']['source']['config']
    config = dict(lineage=copy.deepcopy(source['source']['resource']['config']['lineage']),
        scope=copy.deepcopy(cfg['scope']), actor=copy.deepcopy(cfg['actor']),
        streams=v.p.ordered([dict(id='execution', owner=v.SOURCE), dict(id='projection', owner=v.DESTINATION)]),
        routes=[dict(id=v.route(result['mapping']['successor']), source='execution', destination='projection',
                     purpose='publish protective suspension', external_idempotency=None)])
    model = v.Model(source, config, v.contract_inputs())
    return dict(model=model)


def event(model, guard_edits=None, **fields):
    builder = publication.Builder(model._publication.config); builder.m = model._publication
    values = model.prepare(); values.pop('operation'); values.update(fields)
    return dict(kind='commit', envelope=builder.envelope('commit', guard_edits=guard_edits, **values))


def construction(model):
    return model.bootstrap()
