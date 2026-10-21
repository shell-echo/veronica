"""One genuine source and one live native lifecycle; independent current read proofs."""
import copy
import sys
from unittest.mock import patch
import validate_intent as v

with patch.dict(sys.modules, {'validate_suspension': v.v}):
    original = v.launcher.native('parent_revocation_suspension_v1', 'tests/fixtures.py')
with patch.dict(sys.modules, {'validate_publication': v.p}):
    path = 'spec/contract/candidates/publication_v1/tests/test_publication_contract.py'
    publication = v.launcher.load('_ct103_publication_fixture', v.launcher.REPO / path, v.launcher.pins.FILES[path])
with patch.dict(sys.modules, {'validate_context': v.c}):
    path = 'spec/contract/candidates/context_v1/tests/test_context_contract.py'
    context = v.launcher.load('_ct103_context_fixture', v.launcher.REPO / path, v.launcher.pins.FILES[path])


def fixture():
    owner = original.fixture()['model']
    result = owner.apply(original.event(owner, identity='ct103-source-protection'))
    if result['native']['path'] != 'A': raise AssertionError('genuine source A required')
    source = original.construction(owner); cfg = source['source']['parent']['source']['config']
    config = dict(lineage=copy.deepcopy(source['source']['resource']['config']['lineage']),
        scope=copy.deepcopy(cfg['scope']), actor=copy.deepcopy(cfg['actor']),
        streams=v.p.ordered([dict(id='execution', owner=v.SOURCE), dict(id='projection', owner=v.DESTINATION)]),
        routes=[dict(id=v.route(result['mapping']['successor']), source='execution', destination='projection',
                     purpose='publish protective suspension', external_idempotency=None)])
    model = v.Model(source, config, v.contract_inputs()); models = dict(initial=v.clone(model))
    model.apply(event(model)); models['mapped'] = v.clone(model)
    attempt = model.apply(event(model, 'publish'))['native']['attempt']; models['attempted'] = v.clone(model)
    model.apply(event(model, 'ack', attempt=attempt)); models['published'] = v.clone(model)
    attempt = model.apply(event(model, 'receive'))['native']['attempt']; models['received'] = v.clone(model)
    model.apply(event(model, 'consume', attempt=attempt)); models['consumed'] = v.clone(model)
    return dict(models=models)


def event(model, operation='commit', guard_edits=None, observation_edit=None, **fields):
    builder = publication.Builder(model._publication.config); builder.m = model._publication
    builder.sequence = len(model._publication.history())
    if operation == 'commit':
        values = model.prepare(); values.pop('operation'); values.update(fields); fields = values
    elif operation == 'consume':
        values = model.prepare('consume'); values.update(fields); fields = values
    elif operation in ('publish', 'receive'): fields.setdefault('entry', model._mapping['outbox'])
    return builder.envelope(operation, guard_edits=guard_edits, observation_edit=observation_edit, **fields)


def read_envelope(model, cursor=None, outcomes=None, view=None):
    view = model.view() if view is None else copy.deepcopy(view)
    if cursor is not None: view['request']['cursor'] = copy.deepcopy(cursor)
    db = v.Database(view['database'], v.Schemas()); refs = []; dependencies = db.closure(view['request'])
    for role, issuer in v.c.roles(view['request']):
        row = v.c.record('predicate', 'ct103.fixture:' + role, dict(role=role, issuer=issuer,
            request_digest=v.c.digest(view['request']), inputs_digest=v.c.digest(dependencies),
            upstream=copy.deepcopy(refs), outcome=(outcomes or {}).get(role, 'permit')))
        view['database']['records'].append(row); view['database']['current'].append(row['ref']); refs.append(row['ref'])
    return v.bind_reconnect(dict(view, proofs=refs), model)
