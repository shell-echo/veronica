from dataclasses import replace
import sqlite3
import unittest

from evidence_trust_r36.model import Ref

from .current_use import compare_local_admission, compare_local_execution
from .declaration import ENVIRONMENT_OWNER
from .lifecycle import Change, EnvironmentStore, revision_scope
from .restricted_test import (
    ADMISSION_OWNER, AUTHORIZATION_OWNER, Admission, AdmissionEnvironmentInputs,
    AdmissionEnvironmentObservation, AdmissionObservation, AuthorizationObservation,
    DeclaredSourceObservation, EnvironmentObservation, EnvironmentScope, Execution,
    admission_subject_ref,
)
from .test_declaration import complete_declaration, seal
from .test_declared_sources import seal_source
from .test_lifecycle import authorization_for
from .test_restricted_test import ref, seal_admission, seal_admission_environment, seal_execution


def execution_fixture(declaration, actor, checkpoint, *, execution_checkpoint=None, label='fixture',
                      admitted_at=10, executed_at=20):
    environment = declaration.reference
    scope = EnvironmentScope(declaration.tenant, declaration.principal, declaration.lineage)
    contract = next(entry.source for entry in declaration.source_cuts if entry.source.kind == 'ContractRevision')
    package = Ref(contract.owner, contract.identity, contract.revision, contract.digest)
    admission = Admission(
        ref(ADMISSION_OWNER, label + '-admission'), package, environment,
        ref('Fixture profile', 'profile'), ref('Fixture test', 'test'),
        declaration.purpose, 'scope', 'admitted', admitted_at,
        max(admitted_at + 20, executed_at + 1), environment_scope=scope,
    )
    subject = admission_subject_ref(admission)
    admission_environment = seal_admission_environment(AdmissionEnvironmentObservation(
        ref(ENVIRONMENT_OWNER, label + '-environment-at-admission'), subject, environment,
        'authorized-current', admitted_at, admitted_at + 2, checkpoint,
    ))
    admission_sources = sources_for(declaration, label, 'admission', subject, admitted_at)
    inputs = AdmissionEnvironmentInputs(admission_environment, admission_environment, admission_sources,
                                        admission_sources)
    admission = seal_admission(replace(admission, environment_observations=(
        admission_environment.reference, *(item.reference for item in admission_sources))))
    execution = seal_execution(Execution(
        ref('Fixture executor', label + '-execution'), admission.reference, package, environment,
        admission.profile, admission.fixture, admission.purpose, admission.scope, actor,
        ref(AUTHORIZATION_OWNER, label + '-execute'), 'prepared', executed_at, executed_at + 4, environment_scope=scope,
    ))
    admission_observation = AdmissionObservation(ref(ADMISSION_OWNER, label + '-admission-current'),
                                                 admission.reference, environment, 'admitted', executed_at, executed_at + 2)
    current_environment = EnvironmentObservation(
        environment, 'authorized-current', executed_at, executed_at + 2,
        checkpoint if execution_checkpoint is None else execution_checkpoint,
    )
    authorization = AuthorizationObservation(execution.authorization, execution.reference,
                                             environment, actor, 'authorized-current', executed_at, executed_at + 2)
    sources = sources_for(declaration, label, 'execution', execution.reference, executed_at)
    admission_args = dict(selected=admission, admission=admission, declaration=declaration,
                          inputs=inputs, now=admitted_at)
    execution_args = dict(selected=execution, execution=execution, selected_admission=admission,
                               admission=admission, selected_admission_observation=admission_observation,
                               admission_observation=admission_observation,
                               selected_environment=current_environment, environment=current_environment,
                               selected_authorization=authorization, authorization=authorization,
                               now=executed_at, declaration=declaration, selected_source=sources, source=sources,
                               admission_environment=inputs)
    return admission_args, execution_args


def sources_for(declaration, label, phase, consumer, now):
    return tuple(seal_source(DeclaredSourceObservation(
        ref(entry.source.owner, f'{label}-{phase}-source-{index}'), declaration.reference, consumer,
        phase, entry, 'authorized-current', now, now + 2,
    )) for index, entry in enumerate(declaration.source_cuts))


class CurrentUseTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(self.db.close)
        self.declaration = complete_declaration(purpose='restricted-test', validity=(2, 30))
        self.scope = revision_scope(self.declaration)
        self.actor = ref('Fixture actor', 'actor')
        self.store = EnvironmentStore(self.db, scope=self.scope, create=True)

    def commit(self, request, action, *, now, previous=None, revision=None):
        change = Change(request, action, self.scope, previous, revision, self.actor, now)
        authorization = authorization_for(change)
        return self.store.apply(selected=change, observed=change, selected_authorization=authorization,
                                authorization=authorization, now=now).head

    def prepare(self, checkpoint, *, execution_checkpoint=None):
        self.admission_args, self.execution_args = execution_fixture(
            self.declaration, self.actor, checkpoint, execution_checkpoint=execution_checkpoint)

    def assert_comparison(self, result, reason):
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason.endswith('-fixture-only') else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def first(self, *, now=5):
        return self.commit('first', 'issue', now=now, revision=self.declaration)

    def test_exact_scoped_head_is_read_for_admission_and_execution(self):
        head = self.first()
        self.prepare(head.checkpoint)
        self.assert_comparison(compare_local_admission(self.store, **self.admission_args),
                               'admission-environment-local-fixture-only')
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-local-fixture-only')

    def test_empty_journal_and_unbound_checkpoint_block_both_phases(self):
        for checkpoint in ('sha256:' + 'a' * 64, None):
            with self.subTest(checkpoint=checkpoint):
                self.prepare(checkpoint)
                self.assert_comparison(compare_local_admission(self.store, **self.admission_args),
                                       'admission-environment-local-current')
                self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                                       'restricted-test-environment-local-current')

    def test_replaced_environment_is_rejected_without_silently_selecting_successor(self):
        head = self.first()
        self.prepare(head.checkpoint)
        successor = seal(replace(self.declaration, reference=replace(self.declaration.reference, revision='2')))
        self.commit('replace', 'replace', now=15, previous=head, revision=successor)
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-local-current')

    def test_revoked_head_blocks_execution_even_with_original_reference(self):
        head = self.first()
        self.prepare(head.checkpoint)
        revoked = self.commit('revoke', 'revoke', now=15, previous=head)
        self.assertEqual(revoked.reference, head.reference)
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-local-current')
        self.prepare(revoked.checkpoint)
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-local-current')

    def test_first_local_commit_after_admission_cannot_supply_historical_current(self):
        head = self.first(now=11)
        self.prepare(head.checkpoint)
        self.assertEqual(self.store.read_current(expected=head, now=20), self.declaration)
        self.assert_comparison(compare_local_admission(self.store, **self.admission_args),
                               'admission-environment-local-current')
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-local-current')

    def test_execution_requires_checkpoint_to_match_admission_and_store(self):
        head = self.first()
        wrong = 'sha256:' + 'f' * 64
        self.prepare(head.checkpoint, execution_checkpoint=wrong)
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-local-history')
        self.prepare(wrong)
        self.assert_comparison(compare_local_admission(self.store, **self.admission_args),
                               'admission-environment-local-current')
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-local-current')

    def test_admission_observation_cannot_relabel_checkpoint_under_original_digest(self):
        head = self.first()
        self.prepare(head.checkpoint)
        inputs = self.admission_args['inputs']
        edited = replace(inputs.environment, checkpoint='sha256:' + 'a' * 64)
        self.admission_args['inputs'] = replace(inputs, selected_environment=edited, environment=edited)
        self.assert_comparison(compare_local_admission(self.store, **self.admission_args),
                               'admission-environment-selection')

    def test_journal_corruption_and_sqlite_query_error_fail_closed(self):
        head = self.first()
        self.prepare(head.checkpoint)
        self.db.execute('DELETE FROM environment_pending')
        self.assert_comparison(compare_local_admission(self.store, **self.admission_args),
                               'admission-environment-local-current')
        self.db.execute('DROP TABLE environment_events')
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-local-current')

    def test_declaration_expired_by_execution_is_rejected(self):
        self.declaration = complete_declaration(purpose='restricted-test', validity=(2, 20))
        head = self.first()
        self.prepare(head.checkpoint)
        self.assert_comparison(compare_local_admission(self.store, **self.admission_args),
                               'admission-environment-local-fixture-only')
        self.assert_comparison(compare_local_execution(self.store, **self.execution_args),
                               'restricted-test-environment-declaration')
