from dataclasses import replace
import hashlib
import sqlite3
import unittest
from unittest.mock import Mock

from evidence_trust_r36 import test_authenticated_inline
from evidence_trust_r36.inline_closure import Bundle, Evaluation, InlineMember, Item, Manifest, content_digest

from .deployment import Deployment
from .gate_evidence_use import (
    DEFINITION_OWNER, Definition, EvidenceSource, Obligation, SourceObservation, compare_gate_evidence_use,
    definition_digest, observation_bytes, observation_digest,
)
from .lifecycle import Change, EnvironmentStore, Head, revision_scope
from .test_declaration import seal
from .test_deployment import declaration_for, seal_projection
from .test_lifecycle import authorization_for
from .test_restricted_test import ref


def seal_definition(definition):
    return replace(definition, reference=replace(definition.reference, digest=definition_digest(definition)))


def seal_envelope(envelope):
    return replace(envelope, reference=replace(envelope.reference, digest=content_digest(envelope)))


def seal_origin(origin):
    return replace(origin, source_fact=replace(origin.source_fact, digest=observation_digest(origin)))


class GateEvidenceUseTest(unittest.TestCase):
    def setUp(self):
        self.actor = ref('Fixture actor', 'actor')
        self.reader = ref('Fixture result authority', 'result-issuer')
        self.lineage = ref('Lineage Authority', 'lineage')
        self.evaluator = ref('Fixture evaluator', 'evaluator')
        self.fixture = ref('Fixture test authority', 'fixture')
        declaration, activation = declaration_for('deployment')
        self.deployment = seal_projection(Deployment(
            ref('Deployment configuration authority', 'deployment'), declaration.reference, activation,
        ))
        self.deploy_source = self.issue_source(declaration, 'deployment', issue_at=8)
        test, _ = declaration_for('restricted-test')
        # A separate authority scope and current head can support the test row.
        test = seal(replace(test, reference=replace(test.reference, identity='test-environment')))
        self.test_source = self.issue_source(test, 'restricted-test', issue_at=6)
        self.sources = self.deploy_source, self.test_source
        self.definition = seal_definition(Definition(
            ref(DEFINITION_OWNER, 'deployment-qualification'), self.reader,
            (Obligation('capacity', 'deployment', declaration.reference, self.evaluator, self.fixture),
             Obligation('restoration-test', 'restricted-test', test.reference, self.evaluator, self.fixture)),
        ))

    def apply(self, store, change):
        authorization = authorization_for(change)
        return store.apply(selected=change, observed=change, selected_authorization=authorization,
                           authorization=authorization, now=change.observed_at).head

    def issue_source(self, declaration, purpose, *, issue_at, observed_at=15):
        store_db = sqlite3.connect(':memory:', isolation_level=None)
        self.addCleanup(store_db.close)
        scope = revision_scope(declaration)
        store = EnvironmentStore(store_db, scope=scope, create=True)
        head = self.apply(store, Change('issue', 'issue', scope, None, declaration, self.actor, issue_at))
        observer = ref('Fixture original observer', 'observer')
        origin = SourceObservation(
            ref(observer.owner, purpose + '-fact'), observer,
            ref('Fixture executor', purpose + '-execution'), declaration.reference, head.checkpoint, observed_at,
            purpose, self.deployment.reference if purpose == 'deployment' else None,
            self.deployment.formal_activation if purpose == 'deployment' else None,
        )
        return EvidenceSource(seal_origin(origin), declaration, store)

    def inputs(self, *, definition=None, sources=None, alter_item=None, selected_observations=None):
        if definition is None:
            definition = self.definition
        if sources is None:
            sources = self.sources
        if selected_observations is None:
            selected_observations = tuple(source.observation for source in sources)
        trust = test_authenticated_inline.AuthenticatedInline()
        self.addCleanup(trust.doCleanups)
        trust.reader = self.reader
        trust.lineage = self.lineage
        trust.authority = ref('BP05 Evidence Trust Authority', 'policy-actor')
        trust.bp03 = ref('BP03 Authorization Authority', 'bp03-policy')
        trust.store_by_class, trust.secrets = {}, {}
        trust.evaluation = Evaluation(definition.reference, self.deployment.reference,
                                      ref('Fixture assessor', 'qualification-assessment'), 'scope')
        items, payloads = [], []
        for requirement, source in zip(definition.obligations, sources):
            origin = source.observation
            content = observation_bytes(origin)
            artifact = replace(ref(origin.producer.owner, requirement.identity + '-evidence'),
                               digest='sha256:' + hashlib.sha256(content).hexdigest())
            payloads.append(InlineMember(artifact, content))
            support = ref('Fixture support owner', requirement.identity + '-context')
            item = Item(artifact, origin.producer, origin.execution, trust.evaluation.subject,
                        requirement.identity, origin.source_fact, support, support, support,
                        requirement.evaluator, requirement.fixture, origin.environment, support, support,
                        support, support, 18, 22, (), len(content))
            items.append(item if alter_item is None else alter_item(item))

        assembler = ref('Fixture manifest assembler', 'assembler')
        packager = ref('Fixture evidence packager', 'packager')
        manifest = seal_envelope(Manifest(ref(assembler.owner, 'manifest'), trust.evaluation, tuple(items)))
        bundle = seal_envelope(Bundle(ref(packager.owner, 'bundle'), manifest.reference,
                                      tuple(item.reference for item in items)))
        frames = (
            trust.frame('manifest', manifest.reference, trust.evaluation.execution, assembler),
            trust.frame('bundle', bundle.reference, trust.evaluation.execution, packager),
            *(trust.frame('member', item.reference, item.execution, item.producer) for item in items),
        )
        trust.frames = frames
        verifier = Mock(side_effect=trust.verify)
        return dict(selected_definition=definition, definition=definition,
                    selected_deployment=self.deployment, deployment=self.deployment,
                    selected_manifest=manifest, manifest=manifest, selected_bundle=bundle, bundle=bundle,
                    payloads=tuple(payloads), frames=frames, selected_observations=selected_observations,
                    sources=sources, verify=verifier,
                    reader=self.reader, lineage=self.lineage, now=20)

    def check(self, inputs, reason='gate-evidence-environment-fixture-only'):
        result = compare_gate_evidence_use(**inputs)
        self.assertEqual(result.reason, reason)
        self.assertEqual(result.state, 'revalidated' if reason.endswith('-fixture-only') else 'unresolved')
        self.assertTrue(result.unresolved)
        self.assertFalse(result.gate_passed or result.domain_operation_granted)

    def test_explicit_test_row_and_deployment_row_keep_separate_sources(self):
        inputs = self.inputs()
        self.check(inputs)
        self.assertEqual(inputs['verify'].call_count, 4)
        self.assertNotEqual(self.deploy_source.environment.reference, self.test_source.environment.reference)

    def test_deployment_only_definition_accepts_own_evidence(self):
        one = seal_definition(replace(self.definition, obligations=self.definition.obligations[:1]))
        inputs = self.inputs(definition=one, sources=(self.deploy_source,))
        self.check(inputs)
        self.assertEqual(inputs['verify'].call_count, 3)

    def test_another_deployment_row_does_not_let_capacity_become_a_test(self):
        capacity = self.definition.obligations[0]
        backup = replace(capacity, identity='backup')
        good = seal_definition(replace(self.definition, obligations=(capacity, backup)))
        self.check(self.inputs(definition=good, sources=(self.deploy_source, self.deploy_source)))

        test_capacity = replace(capacity, purpose='restricted-test', environment=self.test_source.environment.reference)
        wrong = seal_definition(replace(self.definition, obligations=(test_capacity, backup)))
        inputs = self.inputs(definition=wrong, sources=(self.test_source, self.deploy_source))
        self.check(inputs, 'gate-evidence-definition-selection')
        inputs['verify'].assert_not_called()

    def test_test_evidence_cannot_satisfy_deployment_obligation_even_with_own_proof(self):
        inputs = self.inputs(sources=(self.test_source, self.test_source))
        self.check(inputs, 'gate-evidence-source-purpose-or-time')
        inputs['verify'].assert_not_called()

    def test_relabeled_test_observation_with_fresh_proof_cannot_change_its_origin_environment(self):
        fake = replace(self.test_source.observation, purpose='deployment', deployment=self.deployment.reference,
                       formal_activation=self.deployment.formal_activation)
        inputs = self.inputs(sources=(replace(self.test_source, observation=fake), self.test_source))
        self.check(inputs, 'gate-evidence-source-purpose-or-time')
        inputs['verify'].assert_not_called()

    def test_repackaging_original_test_fact_in_a_deployment_environment_cannot_relabel_it(self):
        original = self.test_source.observation
        another_test = seal_origin(replace(original, source_fact=ref(original.source_fact.owner, 'another-test-fact')))
        test = replace(self.test_source, observation=another_test)
        relabel = replace(
            original, purpose='deployment', environment=self.deployment.environment,
            checkpoint=self.deploy_source.observation.checkpoint, deployment=self.deployment.reference,
            formal_activation=self.deployment.formal_activation,
        )
        fake_deployment = replace(self.deploy_source, observation=relabel)
        sources = fake_deployment, test
        selected = self.deploy_source.observation, another_test
        inputs = self.inputs(sources=sources, selected_observations=selected)
        self.check(inputs, 'gate-evidence-origin-integrity')
        inputs['verify'].assert_not_called()

        replaced = replace(fake_deployment, observation=seal_origin(relabel))
        inputs = self.inputs(sources=(replaced, test), selected_observations=selected)
        self.check(inputs, 'gate-evidence-origin-selection')
        inputs['verify'].assert_not_called()

    def test_wrong_current_test_environment_cannot_fill_explicit_definition_row(self):
        other = seal(replace(self.test_source.environment, reference=replace(
            self.test_source.environment.reference, identity='other-test-environment',
        )))
        source = self.issue_source(other, 'restricted-test', issue_at=6)
        inputs = self.inputs(sources=(self.deploy_source, source))
        self.check(inputs, 'gate-evidence-source-binding')
        inputs['verify'].assert_not_called()

    def test_deployment_evidence_binds_original_deployment_and_formal_activation(self):
        for field in ('deployment', 'formal_activation'):
            with self.subTest(field=field):
                fake = replace(self.deploy_source.observation, **{field: ref('Fixture other owner', 'other')})
                inputs = self.inputs(sources=(replace(self.deploy_source, observation=fake), self.test_source))
                self.check(inputs, 'gate-evidence-deployment-binding')
                inputs['verify'].assert_not_called()

    def test_manifest_cannot_add_unlisted_test_obligation_or_omit_a_defined_row(self):
        def rename_test(item):
            return replace(item, obligation='extra-test') if item.obligation == 'restoration-test' else item

        inputs = self.inputs(alter_item=rename_test)
        self.check(inputs, 'gate-evidence-obligation-coverage')
        inputs['verify'].assert_not_called()
        omitted = self.inputs(sources=(self.deploy_source,))
        self.check(omitted, 'gate-evidence-obligation-coverage')
        omitted['verify'].assert_not_called()

    def test_same_original_fact_version_cannot_carry_both_purposes(self):
        duplicate = replace(self.test_source, observation=seal_origin(replace(
            self.test_source.observation, source_fact=self.deploy_source.observation.source_fact,
        )))
        inputs = self.inputs(sources=(self.deploy_source, duplicate))
        self.check(inputs, 'gate-evidence-origin-conflict')
        inputs['verify'].assert_not_called()

    def test_selected_origin_requires_an_exact_integer_tick_even_when_values_compare_equal(self):
        observed = self.test_source.observation
        selected = replace(observed, observed_at=float(observed.observed_at))
        inputs = self.inputs(selected_observations=(self.deploy_source.observation, selected))
        self.check(inputs, 'gate-evidence-origin-selection')
        inputs['verify'].assert_not_called()

    def test_same_execution_version_cannot_name_both_test_and_deployment_environments(self):
        execution = self.deploy_source.observation.execution
        for reference in (execution, replace(execution, digest=self.test_source.observation.execution.digest)):
            with self.subTest(reference=reference):
                duplicate = replace(self.test_source, observation=seal_origin(replace(
                    self.test_source.observation, execution=reference,
                )))
                inputs = self.inputs(sources=(self.deploy_source, duplicate))
                self.check(inputs, 'gate-evidence-execution-conflict')
                inputs['verify'].assert_not_called()

    def test_observation_origin_must_match_the_manifest(self):
        for field in ('execution', 'source_fact', 'evaluator', 'fixture'):
            with self.subTest(field=field):
                inputs = self.inputs(alter_item=lambda item: replace(
                    item, **{field: ref('Fixture other owner', 'other')},
                ))
                reason = 'obligation-binding' if field in ('evaluator', 'fixture') else 'source-binding'
                self.check(inputs, 'gate-evidence-' + reason)
                inputs['verify'].assert_not_called()

    def test_definition_selection_and_designated_consumer_are_exact(self):
        inputs = self.inputs()
        bad_definition = seal_definition(replace(
            self.definition, result_issuer=ref(self.reader.owner, 'other-issuer'),
        ))
        self.check(dict(inputs, selected_definition=bad_definition), 'gate-evidence-definition-selection')
        self.check(dict(inputs, reader=bad_definition.result_issuer), 'gate-evidence-consumer')
        inputs['verify'].assert_not_called()

    def test_matching_metadata_does_not_supply_missing_original_bytes_or_valid_proof(self):
        inputs = self.inputs()
        first, second = inputs['payloads']
        self.check(dict(inputs, payloads=(first, replace(second, content=b'unrelated'))),
                   'gate-evidence-origin-bytes')
        inputs['verify'].assert_not_called()
        frames = inputs['frames']
        self.check(dict(inputs, frames=(*frames[:-1], replace(frames[-1], tag=b'\x00' * 32))),
                   'evidence-proof-unverified')

    def test_replacement_while_verifying_evidence_invalidates_the_old_checkpoint(self):
        inputs = self.inputs()
        verify = inputs['verify']
        test = self.test_source
        declaration = test.environment
        successor = seal(replace(declaration, reference=replace(declaration.reference, revision='2')))
        head = Head(declaration.reference, 'current', test.observation.checkpoint)

        def replace_after_check(*args):
            valid = verify(*args)
            if verify.call_count == 4:
                self.apply(test.store, Change('replace', 'replace', revision_scope(declaration), head,
                                              successor, self.actor, 19))
            return valid

        self.check(dict(inputs, verify=replace_after_check), 'gate-evidence-environment-local-current')

    def test_environment_head_must_already_exist_at_original_observation(self):
        test = self.test_source
        source = replace(test, observation=seal_origin(replace(test.observation, observed_at=5)))
        self.check(self.inputs(sources=(self.deploy_source, source)), 'gate-evidence-environment-local-current')
