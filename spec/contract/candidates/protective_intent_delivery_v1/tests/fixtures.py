"""Genuine complete CT99 commit followed by separately guarded CT30 publication."""
import sys
from unittest.mock import patch
import validate_intent_delivery as v

with patch.dict(sys.modules, {'validate_intent_publication': v.v}):
    original = v.launcher.native('protective_intent_publication_v1', 'tests/fixtures.py')
publication = original.publication


def fixture():
    owner = original.fixture()['model']
    result = owner.apply(original.event(owner))
    if result['mapping'] is None: raise AssertionError('actual CT99 committed mapping required')
    return dict(model=v.Model(owner.bootstrap(), v.contract_inputs()))


def event(model, operation='publish', guard_edits=None, observation_edit=None, **fields):
    builder = publication.Builder(model._publication.config)
    builder.m = model._publication
    # Include the original commit and all new events in guard revision/id/time.
    builder.sequence = len(model._publication.history())
    if operation in ('publish', 'receive'): fields.setdefault('entry', model._mapping['outbox'])
    return dict(kind='publication', envelope=builder.envelope(operation,
        guard_edits=guard_edits, observation_edit=observation_edit, **fields))


def construction(model):
    return model.bootstrap()
