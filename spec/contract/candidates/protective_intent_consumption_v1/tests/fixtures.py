"""Genuine CT100 publication receipt and separately guarded native Inbox."""
import sys
from unittest.mock import patch
import validate_intent_consumption as v

with patch.dict(sys.modules, {'validate_intent_delivery': v.v}):
    original = v.launcher.native('protective_intent_delivery_v1', 'tests/fixtures.py')
publication = original.publication


def fixture():
    owner = original.fixture()['model']
    attempt = owner.apply(original.event(owner))['native']['attempt']
    owner.apply(original.event(owner, 'ack', attempt=attempt))
    return dict(model=v.Model(owner.bootstrap(), v.contract_inputs()))


def event(model, operation='receive', guard_edits=None, observation_edit=None, **fields):
    builder = publication.Builder(model._publication.config); builder.m = model._publication
    builder.sequence = len(model._publication.history())
    if operation in ('publish', 'receive'): fields.setdefault('entry', model._mapping['outbox'])
    if operation == 'consume':
        plan = model.prepare(); plan.update(fields); fields = plan
    return dict(kind='incoming', envelope=builder.envelope(operation, guard_edits=guard_edits,
        observation_edit=observation_edit, **fields))


def construction(model):
    return model.bootstrap()
