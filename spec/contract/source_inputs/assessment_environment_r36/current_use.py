"""Compare restricted-test fixtures against the BP05 local environment head."""

import sqlite3

from evidence_trust_r36.model import Result

from .declaration import EnvironmentRevision
from .lifecycle import EnvironmentStore, Head
from .restricted_test import compare_admission_environment, compare_restricted_test


def _read_local(store, declaration, checkpoint, *, now, required_since=None):
    if type(store) is not EnvironmentStore or type(declaration) is not EnvironmentRevision or checkpoint is None:
        return False
    head = Head(declaration.reference, 'current', checkpoint)
    try:
        observed = store.read_current(expected=head, now=now, required_since=required_since)
    except (OSError, ValueError, sqlite3.Error):
        return False
    return observed == declaration


def compare_local_admission(store, selected, admission, *, declaration, inputs, now):
    """Require the selected BP05 admission observation to bind the local head."""
    result = compare_admission_environment(selected, admission, declaration=declaration, inputs=inputs, now=now)
    if result.state != 'revalidated':
        return result
    if not _read_local(store, declaration, inputs.environment.checkpoint, now=now):
        return Result('unresolved', 'admission-environment-local-current')
    return Result('revalidated', 'admission-environment-local-fixture-only')


def compare_local_execution(store, selected, execution, selected_admission, admission,
                            selected_admission_observation, admission_observation,
                            selected_environment, environment, selected_authorization, authorization, *,
                            now, declaration, selected_source, source, admission_environment):
    """Use the exact current head and verify that its issuance covers admission."""
    result = compare_restricted_test(
        selected, execution, selected_admission, admission, selected_admission_observation,
        admission_observation, selected_environment, environment, selected_authorization, authorization,
        now=now, declaration=declaration, selected_source=selected_source, source=source,
        admission_environment=admission_environment,
    )
    if result.state != 'revalidated':
        return result
    checkpoint = environment.checkpoint
    if checkpoint != admission_environment.environment.checkpoint:
        return Result('unresolved', 'restricted-test-environment-local-history')
    if not _read_local(store, declaration, checkpoint, now=now, required_since=admission.observed_at):
        return Result('unresolved', 'restricted-test-environment-local-current')
    return Result('revalidated', 'restricted-test-environment-local-fixture-only')
