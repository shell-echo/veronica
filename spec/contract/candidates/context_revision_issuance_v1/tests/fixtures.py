"""Original CT93/60 fixture integration; only the proposed Context row is replaced."""
import copy
import sys
from unittest.mock import patch
import validate_context_revision as v

with patch.dict(sys.modules, {'validate_history_cut': v.h}):
    base = v.launcher.native('history_cut_issuance_v1', 'tests/test_history_cut.py')


def fixture():
    prepared, assembly = {}, {}
    record, history = v.c.record, v.h.prepare_history

    def capture_history(producer, scope, actor):
        prepared['producer'] = copy.deepcopy(producer)
        prepared['inputs'] = dict(scope=copy.deepcopy(scope), actor=copy.deepcopy(actor))
        return history(producer, scope, actor)

    def context_row(kind, identity, payload, revision='1'):
        if (kind, identity) in (('precedence', 'ct60-precedence'), ('target', 'ct60-target')):
            row = record(kind, identity, payload, revision)
            assembly[kind] = copy.deepcopy(row)
            return row
        if (kind, identity) == ('context', 'ct60-context'):
            assembly['attempt'] = copy.deepcopy(payload['attempt'])
            proposed = v.prepare_context(prepared['producer'], prepared['inputs'], assembly)
            if proposed['context']['payload'] != payload:
                raise AssertionError('derived Context must preserve the complete original fixture payload')
            prepared['context_proposal'] = proposed
            return copy.deepcopy(proposed['context'])
        return record(kind, identity, payload, revision)

    with patch.object(v.h, 'prepare_history', side_effect=capture_history), \
         patch.object(v.c, 'record', side_effect=context_row):
        builder, data = base.native_case()
    source = dict(producer=data['producer'], consumer=dict(governance=builder.governance_input,
                  safety=builder.safety_input), inputs=prepared['inputs'], history=[])
    owner = v.h.Model(**source)
    issued = owner.apply(owner.prepare('ct94-history-issue'))
    if not issued['fixture_history_issued']:
        raise AssertionError('original CT93 History issue required')
    source['history'] = owner.history()
    model = v.Model(source, assembly)
    builder.m = model._source._context()
    builder._sync()
    before = len(builder.m.history()); builder.observe()
    for event in builder.m.history()[before:]:
        model.apply(dict(kind='source', event=event))
    builder.m = model._source._context(); builder._sync()
    consume = builder.event(identity='ct94-original-consume')
    return dict(builder=builder, source=source, assembly=assembly, model=model,
                consume=consume, proposal=prepared['context_proposal'])


def fresh_consume(builder, model, identity):
    builder.m = model._source._context(); builder._sync()
    return builder.event(identity=identity)


def observe(builder, model):
    builder.m = model._source._context(); builder._sync()
    before = len(builder.m.history()); builder.observe()
    for event in builder.m.history()[before:]:
        model.apply(dict(kind='source', event=event))
    builder.m = model._source._context(); builder._sync()
