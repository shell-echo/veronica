"""Construct both unchanged native fixture owners; bind only their new source seam."""
import copy
import sys
from unittest.mock import patch
import validate_context_binding as v

with patch.dict(sys.modules, {'validate_context_revision': v.x}):
    context = v.launcher.native('context_revision_issuance_v1', 'tests/fixtures.py')
with patch.dict(sys.modules, {'validate_parent_continuation': v.a}):
    parent = v.launcher.native('parent_result_continuation_v1', 'tests/test_parent_continuation.py')


class AuthorityProxy:
    def __init__(self, model): self.model = model
    def __getattr__(self, key): return getattr(object.__getattribute__(self, 'model')._parent._authority, key)
    def apply(self, event):
        return self.model.apply(dict(kind='parent', envelope=dict(kind='authority', envelope=event)))['native']['native']


def fixture():
    source = context.fixture(); issued = source['model'].apply(source['model'].prepare(source['consume'], 'ct95-context-issue'))
    if not issued['fixture_context_issued']: raise AssertionError('actual CT94 Context issue required')
    ctx = copy.deepcopy(dict(source=source['source'], assembly=source['assembly'], history=source['model'].history()))
    native = parent.Fixture()
    par = copy.deepcopy(dict(native.model._bootstrap, history=native.model.history()))
    model = v.Model(ctx, par, v.contract_inputs())
    native.model = model._parent
    native.b.m = AuthorityProxy(model)
    return dict(context=ctx, parent=par, builder=source['builder'], native=native, model=model)


def event(case, model=None, identity='ct95-fresh-consume', transition=None, consume=None):
    model = model or case['model']
    native = case['native']; native.model = model._parent; native.b.m = AuthorityProxy(model)
    transition = copy.deepcopy(transition) if transition is not None else native.event()
    raw = context.fresh_consume(case['builder'], model._context, identity)
    consume = copy.deepcopy(consume) if consume is not None else dict(kind='consume', event=raw)
    binding = model.prepare(transition, consume)
    if binding['context_consumable']:
        envelope = transition['transition']['execution']
        envelope['proofs'] = [v.source_proof(envelope['request'], binding) if row['role'] == 'source_cuts' else row for row in envelope['proofs']]
        envelope['decision']['inputs'] = [row['ref'] for row in envelope['proofs']]
        parent.auth.x.seal_decision(envelope)
    return dict(kind='continue', transition=transition, consume=consume, binding=binding)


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
                builder=case['builder'].fork(), native=native, model=model)


def construction(case, model=None):
    model = model or case['model']
    return copy.deepcopy(dict(context=case['context'], parent=case['parent'], inputs=v.contract_inputs(), history=model.history()))
