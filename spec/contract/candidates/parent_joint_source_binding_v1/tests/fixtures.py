"""Construct three unchanged native owners and bind one joint source seam."""
import copy
import sys
from unittest.mock import patch
import validate_joint_binding as v

with patch.dict(sys.modules, {'validate_context_revision': v.x}):
    context = v.v.launcher.native('context_revision_issuance_v1', 'tests/fixtures.py')
with patch.dict(sys.modules, {'validate_parent_continuation': v.a}):
    parent = v.v.launcher.native('parent_result_continuation_v1', 'tests/test_parent_continuation.py')


with patch.dict(sys.modules, {'validate_workspace_binding': v.w}):
    workspace_profile = v.launcher.native('parent_workspace_binding_v1', 'tests/test_workspace_binding.py')
ws = workspace_profile.ws


class AuthorityProxy:
    def __init__(self, model): self.model = model
    def __getattr__(self, key): return getattr(object.__getattribute__(self, 'model')._parent._authority, key)
    def apply(self, event):
        return self.model.apply(dict(kind='parent', envelope=dict(kind='authority', envelope=event)))['native']['native']


def fixture():
    source = context.fixture(); issued = source['model'].apply(source['model'].prepare(source['consume'], 'ct96-context-issue'))
    if not issued['fixture_context_issued']: raise AssertionError('actual CT94 Context issue required')
    ctx = copy.deepcopy(dict(source=source['source'], assembly=source['assembly'], history=source['model'].history()))
    native = parent.Fixture()
    par = copy.deepcopy(dict(native.model._bootstrap, history=native.model.history()))
    cfg = native.source['config']
    lineage = dict(zip(('business', 'client', 'tenant', 'principal'), native.model.execution()['runs'][cfg['parent']]['lineage']))
    with patch.object(ws, 'LINEAGE', lineage): b = ws.workspace_fixture('fork')
    b.request['actor'] = v.w.actor_reference(cfg['actor'])
    b.request['purpose'] = native.source['source_config']['purpose']
    seed = b.database(); fork_event = dict(kind='workspace', envelope=b.envelope())
    model = v.Model(ctx, par, seed, v.contract_inputs())
    empty = v.clone(model)
    fork_result = model.apply(fork_event)
    head = fork_result['native']['head']
    row = next(row for row in model._workspace._records if row['ref'] == head)
    rb = ws.Builder(); rb.records = copy.deepcopy(fork_event['envelope']['database']['records']) + [copy.deepcopy(row)]
    rb.current = copy.deepcopy(fork_event['envelope']['database']['current']) + [head]
    rb.request = copy.deepcopy(b.request)
    rb.request.update(operation='read', idempotency='ct96-fresh-read', source=head, target_id=head['id'], expected=head)
    read = rb.envelope()
    native.model = model._parent
    native.b.m = AuthorityProxy(model)
    return dict(context=ctx, parent=par, workspace=seed, fork_event=fork_event, empty=empty,
                read_builder=rb, read=read, builder=source['builder'], native=native, model=model)


def event(case, model=None, identity='ct96-fresh-consume', transition=None, consume=None, read=None):
    model = model or case['model']
    native = case['native']; native.model = model._parent; native.b.m = AuthorityProxy(model)
    transition = copy.deepcopy(transition) if transition is not None else native.event()
    raw = context.fresh_consume(case['builder'], model._context, identity)
    consume = copy.deepcopy(consume) if consume is not None else dict(kind='consume', event=raw)
    read = copy.deepcopy(read if read is not None else case['read'])
    binding = model.prepare(transition, consume, read)
    if binding['qualified']:
        envelope = transition['transition']['execution']
        envelope['proofs'] = [v.source_proof(envelope['request'], binding) if row['role'] == 'source_cuts' else row for row in envelope['proofs']]
        envelope['decision']['inputs'] = [row['ref'] for row in envelope['proofs']]
        parent.auth.x.seal_decision(envelope)
    return dict(kind='continue', transition=transition, consume=consume, read=read, binding=binding)


def observe(case, model=None):
    model = model or case['model']; builder = case['builder']
    builder.m = model._context._source._context(); builder._sync()
    before = len(builder.m.history()); builder.observe()
    for raw in builder.m.history()[before:]:
        model.apply(dict(kind='context', envelope=dict(kind='source', event=raw)))
    builder.m = model._context._source._context(); builder._sync()


def fork(case):
    model = v.clone(case['model'])
    native = case['native'].fork(); native.model = model._parent; native.b.m = AuthorityProxy(model)
    return dict(context=copy.deepcopy(case['context']), parent=copy.deepcopy(case['parent']),
                workspace=copy.deepcopy(case['workspace']), fork_event=copy.deepcopy(case['fork_event']),
                empty=v.clone(case['empty']), read_builder=copy.deepcopy(case['read_builder']), read=copy.deepcopy(case['read']),
                builder=case['builder'].fork(), native=native, model=model)


def construction(case, model=None):
    model = model or case['model']
    return copy.deepcopy(dict(context=case['context'], parent=case['parent'], workspace=case['workspace'], inputs=v.contract_inputs(), history=model.history()))
