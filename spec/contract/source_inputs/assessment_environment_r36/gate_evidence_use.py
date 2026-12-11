"""Verify evidence use for the selected environment-bound obligations of one fixture."""

from dataclasses import asdict, dataclass
from typing import Optional

from evidence_trust_r36.authenticated_inline import verify_inline
from evidence_trust_r36.inline_closure import MAX_MEMBERS, InlineMember, _valid_manifest
from evidence_trust_r36.model import Ref, Result, _ref, _token

from .current_use import _read_local
from .declaration import ENVIRONMENT_OWNER, SOURCE_OWNERS, EnvironmentRevision, compare_declarations
from .deployment import DEPLOYMENT_PURPOSE, Deployment, _deployment_environment_problem, _matches
from .lifecycle import EnvironmentStore, _checkpoint, revision_scope
from .restricted_test import _canonical, _digest, _observation_identity, _valid_tick


DEFINITION_OWNER = 'BP05 Gate Definition Authority'
RESTRICTED_TEST = 'restricted-test'
# This bounded projection includes the capacity requirement and two selectable rows.
OBLIGATION_PURPOSES = {
    'capacity': DEPLOYMENT_PURPOSE,
    'backup': DEPLOYMENT_PURPOSE,
    'restoration-test': RESTRICTED_TEST,
}


@dataclass(frozen=True)
class Obligation:
    identity: str
    purpose: str
    environment: Ref
    evaluator: Ref
    fixture: Ref


@dataclass(frozen=True)
class Definition:
    reference: Ref
    result_issuer: Ref
    obligations: tuple[Obligation, ...]


@dataclass(frozen=True)
class SourceObservation:
    source_fact: Ref
    producer: Ref
    execution: Ref
    environment: Ref
    checkpoint: str
    observed_at: int
    purpose: str
    deployment: Optional[Ref] = None
    formal_activation: Optional[Ref] = None


@dataclass(frozen=True)
class EvidenceSource:
    observation: SourceObservation
    environment: EnvironmentRevision
    store: EnvironmentStore


def definition_digest(value):
    content = asdict(value)
    del content['reference']['digest']
    return _digest({'encoding': 'r36-deployment-qualification-evidence-definition-fixture-v1', 'content': content})


def observation_bytes(value):
    return _canonical({'encoding': 'r36-environment-evidence-observation-fixture-v1', 'content': asdict(value)})


def observation_digest(value):
    content = asdict(value)
    del content['source_fact']['digest']
    return _digest({'encoding': 'r36-original-environment-observation-fixture-v1', 'content': content})


def _definition(value):
    if (type(value) is not Definition or not _ref(value.reference) or value.reference.owner != DEFINITION_OWNER
            or not _ref(value.result_issuer) or type(value.obligations) is not tuple
            or not 0 < len(value.obligations) <= MAX_MEMBERS):
        return False
    obligations = value.obligations
    if not all(type(row) is Obligation and _token(row.identity) and type(row.purpose) is str
               and row.purpose == OBLIGATION_PURPOSES.get(row.identity)
               and all(_ref(reference) for reference in (row.environment, row.evaluator, row.fixture))
               and row.environment.owner == ENVIRONMENT_OWNER for row in obligations):
        return False
    identities = {row.identity for row in obligations}
    return (len(identities) == len(obligations) and 'capacity' in identities
            and value.reference.digest == definition_digest(value))


def _valid_origin_fields(observation, now):
    return (type(observation) is SourceObservation
            and all(_ref(reference) for reference in (
                observation.source_fact, observation.producer, observation.execution, observation.environment))
            and _checkpoint(observation.checkpoint) and _valid_tick(observation.observed_at)
            and observation.observed_at <= now and type(observation.purpose) is str
            and (observation.deployment is None or _ref(observation.deployment))
            and (observation.formal_activation is None or _ref(observation.formal_activation)))


def _source_problem(selected, source, requirement, item, payload, deployment, now):
    if (type(selected) is not SourceObservation or type(source) is not EvidenceSource
            or type(source.observation) is not SourceObservation):
        return 'gate-evidence-source-input'
    declaration, observation = source.environment, source.observation
    declared = compare_declarations(declaration, declaration, now=now)
    if declared.state != 'revalidated':
        return declared.reason
    if (not _valid_origin_fields(observation, now)
            or observation.purpose != requirement.purpose or declaration.purpose != requirement.purpose):
        return 'gate-evidence-source-purpose-or-time'
    if (requirement.environment != item.environment or item.environment != observation.environment
            or observation.environment != declaration.reference
            or (item.producer, item.execution, item.source_fact) != (
                observation.producer, observation.execution, observation.source_fact)):
        return 'gate-evidence-source-binding'
    if requirement.purpose == DEPLOYMENT_PURPOSE:
        if (not _ref(observation.deployment) or not _ref(observation.formal_activation)
                or (observation.deployment, observation.formal_activation) != (
                    deployment.reference, deployment.formal_activation)):
            return 'gate-evidence-deployment-binding'
        problem = _deployment_environment_problem(deployment, declaration)
        if problem is not None:
            return problem
    elif observation.deployment is not None or observation.formal_activation is not None:
        return 'gate-evidence-restricted-test-binding'
    if observation.source_fact.digest != observation_digest(observation):
        return 'gate-evidence-origin-integrity'
    if (not _valid_origin_fields(selected, now)
            or selected.source_fact.digest != observation_digest(selected) or selected != observation):
        return 'gate-evidence-origin-selection'
    if (type(payload) is not InlineMember or type(payload.content) is not bytes
            or payload.content != observation_bytes(observation)):
        return 'gate-evidence-origin-bytes'
    return None


def compare_gate_evidence_use(selected_definition, definition, selected_deployment, deployment, *,
                              selected_manifest, manifest, selected_bundle, bundle, payloads, frames,
                              selected_observations, sources, reader, lineage, now, verify):
    """Check exact selected rows and authenticated fixture bytes before local environment use."""
    if not _definition(selected_definition) or not _definition(definition) or selected_definition != definition:
        return Result('unresolved', 'gate-evidence-definition-selection')
    if not _matches(selected_deployment, deployment, Deployment, owner=SOURCE_OWNERS['DeploymentRevision']):
        return Result('unresolved', 'gate-evidence-deployment-selection')
    if not _ref(reader) or reader != definition.result_issuer:
        return Result('unresolved', 'gate-evidence-consumer')
    if (not _valid_manifest(manifest) or (manifest.evaluation.definition, manifest.evaluation.subject) != (
            definition.reference, deployment.reference)):
        return Result('unresolved', 'gate-evidence-assessment-binding')
    requirements = definition.obligations
    if (tuple(item.obligation for item in manifest.items) != tuple(row.identity for row in requirements)
            or type(sources) is not tuple or len(sources) != len(requirements)
            or type(selected_observations) is not tuple or len(selected_observations) != len(requirements)
            or type(payloads) is not tuple or len(payloads) != len(requirements)):
        return Result('unresolved', 'gate-evidence-obligation-coverage')

    local_heads = {}
    origins = {}
    executions = {}
    for requirement, item, expected, source, payload in zip(
            requirements, manifest.items, selected_observations, sources, payloads):
        if (requirement.evaluator, requirement.fixture) != (item.evaluator, item.fixture):
            return Result('unresolved', 'gate-evidence-obligation-binding')
        problem = _source_problem(expected, source, requirement, item, payload, deployment, now)
        if problem is not None:
            return Result('unresolved', problem)
        scope = revision_scope(source.environment)
        head = source.environment.reference, source.observation.checkpoint
        if local_heads.setdefault(scope, head) != head:
            return Result('unresolved', 'gate-evidence-environment-conflict')
        origin = source.observation
        if origins.setdefault(_observation_identity(origin.source_fact), origin) != origin:
            return Result('unresolved', 'gate-evidence-origin-conflict')
        execution_binding = origin.execution, origin.purpose, origin.environment
        if executions.setdefault(_observation_identity(origin.execution), execution_binding) != execution_binding:
            return Result('unresolved', 'gate-evidence-execution-conflict')

    checked = verify_inline(selected_manifest, manifest, selected_bundle, bundle, payloads, frames,
                            reader=reader, lineage=lineage, now=now, verify=verify)
    if checked.state != 'revalidated':
        return checked
    for source in sources:
        if not _read_local(source.store, source.environment, source.observation.checkpoint, now=now,
                           required_since=source.observation.observed_at):
            return Result('unresolved', 'gate-evidence-environment-local-current')
    return Result('revalidated', 'gate-evidence-environment-fixture-only')
