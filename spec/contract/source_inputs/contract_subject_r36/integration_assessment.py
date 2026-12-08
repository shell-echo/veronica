"""Compare a bounded integration result with exact selected Witness and composition observations."""

from dataclasses import asdict, dataclass
from typing import Optional

from evidence_trust_r36.authenticated_inline import VerificationFrame, verify_inline
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.inline_closure import _valid_bundle, _valid_manifest
from evidence_trust_r36.model import Evidence, Ref, Result, _ref, _window

from .artifact_assessment import EvidenceInputs, _canonical
from .baseline_assessment import _aggregate, _distinct_refs
from .baseline_predecessors import _access_refs, _references, _reference_versions
from .baseline_result_use import _integration
from .dependency_lock_predecessor import BaselineRevision, _baseline, _consistent_versions
from .gate_policy import DefinitionInputs, TICK_LIMIT, _tick, _version
from .gate_result_binding import ResultBinding, compare_result_binding
from .gate_result_verdicts import ObligationVerdict, _candidate
from .integration_predecessors import _all_frames, _read_results, compare_integration_predecessors
from .subject import digest_bytes


# Bounded fixture coverage groups from r36 member10. Exact public-target
# qualification is separately applicable to ExtensionFreezeGate.
KERNEL_ROWS = (
    'Core admission and identity', 'Capability governance and replacement', 'Multi-agent',
    'Context and Workspace', 'Durable recovery', 'Delivery and client state',
    'Isolation and content security', 'Settlement and usage', 'Data lifecycle',
    'Operability and observation', 'Tenant-shared MCP', 'Principal-private MCP',
    'Tenant-shared Skill', 'Principal-private Skill',
)
BRANCH_KINDS = ('positive', 'negative', 'fault')
BRANCH_OUTCOMES = ('completed', 'denied', 'unresolved', 'recovered')
READ_PURPOSE = 'integration-assessment-evidence'
SOURCE_PURPOSE = 'integration-source-observation'


@dataclass(frozen=True)
class BranchRequirement:
    reference: Ref
    kind: str
    owner: Ref
    expected: str


@dataclass(frozen=True)
class WitnessRow:
    coverage: str
    scenario: Ref
    applicability_issuer: Ref
    applicability_rule: Ref
    fixture: Ref
    evaluator: Ref
    implementation: Ref
    environment: Ref
    inputs: tuple
    branches: tuple


@dataclass(frozen=True)
class WitnessPredicate:
    reference: Ref
    integration: Ref
    target_declaration: Ref
    rows: tuple


@dataclass(frozen=True)
class CoverageObservation:
    reference: Ref
    issuer: Ref
    integration: Ref
    predicate: Ref
    coverage: str
    scenario: Ref
    rule: Ref
    target_declaration: Ref
    classification: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class BranchObservation:
    reference: Ref
    issuer: Ref
    integration: Ref
    scenario: Ref
    branch: Ref
    execution: Ref
    fixture: Ref
    evaluator: Ref
    implementation: Ref
    environment: Ref
    inputs: tuple
    outcome: Optional[str]
    unauthorized_effect: Optional[bool]
    cleanup_complete: Optional[bool]
    completed_at: int


@dataclass(frozen=True)
class WitnessMeasurement:
    applicability: tuple
    branches: tuple


@dataclass(frozen=True)
class OwnerLink:
    reference: Ref
    source_component: Ref
    consumer_component: Ref
    source_owner: Ref
    consumer_owner: Ref
    interface: Ref
    configuration: Ref


@dataclass(frozen=True)
class CompositionPredicate:
    reference: Ref
    integration: Ref
    links: tuple


@dataclass(frozen=True)
class LinkObservation:
    reference: Ref
    issuer: Ref
    integration: Ref
    link: Ref
    role: str
    fact: Optional[Ref]
    source_cut: Optional[Ref]
    status: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class CompositionMeasurement:
    sources: tuple
    consumers: tuple


@dataclass(frozen=True)
class IntegrationClosure:
    reference: Ref
    binding: Ref
    contract_result: Ref
    lock_result: Ref
    baseline_result: Ref
    manifest: Ref
    bundle: Ref


def content_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-integration-assessment-fixture-v1',
                                    'kind': type(record).__name__, 'content': content}))


def _sealed(record):
    return record.reference.digest == content_digest(record)


def _identity(reference):
    return reference.owner, reference.identity


def _branch_requirement(value):
    return (type(value) is BranchRequirement and _ref(value.reference) and _ref(value.owner)
            and type(value.kind) is str and value.kind in BRANCH_KINDS
            and type(value.expected) is str and value.expected in BRANCH_OUTCOMES
            and (value.kind != 'positive' or value.expected == 'completed')
            and (value.kind != 'negative' or value.expected in ('denied', 'unresolved')))


def _witness_predicate(value, integration, baseline):
    return (type(value) is WitnessPredicate and all(_ref(ref) for ref in (
            value.reference, value.integration, value.target_declaration))
            and value.integration == integration.reference
            and type(value.rows) is tuple and len(value.rows) == len(KERNEL_ROWS)
            and all(type(row) is WitnessRow and type(row.coverage) is str and all(_ref(ref) for ref in (
                row.scenario, row.applicability_issuer, row.applicability_rule, row.fixture, row.evaluator,
                row.implementation, row.environment))
                and row.scenario.owner == 'BP05 Witness Scenario Authority'
                and row.applicability_issuer.owner == 'BP05 Witness Applicability Authority'
                and row.implementation == baseline.implementation
                and _distinct_refs(row.inputs) and 0 < len(row.inputs) <= 32
                and type(row.branches) is tuple and len(row.branches) == len(BRANCH_KINDS)
                and all(_branch_requirement(branch) for branch in row.branches)
                and tuple(branch.kind for branch in row.branches) == BRANCH_KINDS
                for row in value.rows)
            and tuple(row.coverage for row in value.rows) == KERNEL_ROWS
            and _distinct_refs(tuple(branch.reference for row in value.rows for branch in row.branches))
            and {_identity(row.scenario) for row in value.rows}.isdisjoint(
                _identity(row.fixture) for row in value.rows)
            and _sealed(value))


def _fresh(value, now):
    return (_ref(value.reference) and _ref(value.issuer) and value.reference.owner == value.issuer.owner
            and _window(value.observed_at, value.expires_at) and value.observed_at == now
            and value.expires_at < TICK_LIMIT)


def _coverage(value, row, predicate, now):
    return (type(value) is CoverageObservation and _fresh(value, now)
            and all(_ref(ref) for ref in (value.integration, value.predicate, value.scenario, value.rule,
                                         value.target_declaration))
            and type(value.coverage) is str and type(value.classification) is str
            and value.classification in ('required', 'not-applicable', 'unresolved')
            and (value.issuer, value.integration, value.predicate, value.coverage, value.scenario,
                 value.rule, value.target_declaration) == (
                row.applicability_issuer, predicate.integration, predicate.reference, row.coverage, row.scenario,
                row.applicability_rule, predicate.target_declaration)
            and _sealed(value))


def _branch(value, row, expected, integration, execution, completed_at):
    return (type(value) is BranchObservation and all(_ref(ref) for ref in (
            value.reference, value.issuer, value.integration, value.scenario, value.branch, value.execution,
            value.fixture, value.evaluator, value.implementation, value.environment))
            and value.reference.owner == value.issuer.owner
            and _identity(value.execution) not in {_identity(reference) for reference in (
                row.scenario, row.fixture, expected.reference, value.reference)}
            and _distinct_refs(value.inputs) and _tick(value.completed_at)
            and execution.starts_at <= value.completed_at <= completed_at
            and (value.outcome is None or type(value.outcome) is str and value.outcome in BRANCH_OUTCOMES)
            and all(item is None or type(item) is bool for item in (value.unauthorized_effect, value.cleanup_complete))
            and (value.issuer, value.integration, value.scenario, value.branch, value.fixture, value.evaluator,
                 value.implementation, value.environment, value.inputs) == (
                expected.owner, integration.reference, row.scenario, expected.reference, row.fixture, row.evaluator,
                row.implementation, row.environment, row.inputs)
            and _sealed(value))


def _branch_outcome(value, expected):
    if value.outcome is not None and value.outcome != expected.expected or value.unauthorized_effect is True:
        return 'failed'
    if value.outcome is None or value.unauthorized_effect is None or value.cleanup_complete is not True:
        return 'unresolved'
    return 'passed'


def _source_proof(record, kind, frame, execution, reader, lineage, *, now, verify):
    expected = Evidence(record.reference, kind, record.issuer, execution.definition,
                        execution.subject, execution.reference, execution.scope)
    if (type(frame) is not VerificationFrame or not _request(frame.request)
            or frame.selected_evidence != expected or frame.observed_evidence != expected
            or (frame.request.reader, frame.request.lineage, frame.request.purpose) != (
                reader, lineage, SOURCE_PURPOSE)):
        return Result('unresolved', 'integration-source-proof')
    return verify_current(
        frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence,
        frame.cut, frame.tag, request=frame.request, expected_handling=frame.selected_handling,
        handling=frame.handling, expected_authorization=frame.selected_authorization,
        authorization=frame.authorization, now=now, verify=verify,
    )


def _witness_records(predicate, measurement, integration, execution, completed_at, now):
    if (type(measurement) is not WitnessMeasurement
            or type(measurement.applicability) is not tuple or len(measurement.applicability) != len(predicate.rows)
            or type(measurement.branches) is not tuple
            or len(measurement.branches) != len(predicate.rows) * len(BRANCH_KINDS)):
        return None
    branches = iter(measurement.branches)
    records, outcomes = [], []
    for row, applicability in zip(predicate.rows, measurement.applicability):
        if not _coverage(applicability, row, predicate, now):
            return None
        records.append((applicability, 'integration-witness-applicability'))
        if applicability.classification != 'required':
            outcomes.append('unresolved')
        for expected in row.branches:
            actual = next(branches)
            if not _branch(actual, row, expected, integration, execution, completed_at):
                return None
            records.append((actual, 'integration-witness-branch'))
            outcomes.append(_branch_outcome(actual, expected))
    executions = tuple(branch.execution for branch in measurement.branches)
    fixture_identities = {_identity(reference) for row in predicate.rows for reference in (row.scenario, row.fixture)}
    if not _distinct_refs(executions) or not fixture_identities.isdisjoint(_identity(ref) for ref in executions):
        return None
    return tuple(records), _aggregate(outcomes)


def _composition_predicate(value, integration):
    if (type(value) is not CompositionPredicate or not _ref(value.reference) or not _ref(value.integration)
            or value.integration != integration.reference or type(value.links) is not tuple
            or not 0 < len(value.links) <= 32):
        return False
    components = {row.component: row.interfaces for row in integration.composition}
    for link in value.links:
        if (type(link) is not OwnerLink or not all(_ref(ref) for ref in (
                link.reference, link.source_component, link.consumer_component, link.source_owner,
                link.consumer_owner, link.interface, link.configuration))
                or link.source_component == link.consumer_component
                or _identity(link.source_owner) == _identity(link.consumer_owner)
                or link.source_component not in components or link.consumer_component not in components
                or link.interface not in components[link.source_component] or link.interface not in components[link.consumer_component]
                or link.configuration not in integration.configurations or not _sealed(link)):
            return False
    return (_distinct_refs(tuple(link.reference for link in value.links))
            and {component for link in value.links for component in (link.source_component, link.consumer_component)}
            == set(components) and _sealed(value))


def _link_observation(value, link, integration, role, now):
    issuer = link.source_owner if role == 'source' else link.consumer_owner
    return (type(value) is LinkObservation and _fresh(value, now)
            and (value.issuer, value.integration, value.link, value.role) ==
            (issuer, integration.reference, link.reference, role)
            and all(_ref(ref) for ref in (value.integration, value.link))
            and type(value.status) is str and value.status in ('current', 'unknown')
            and (value.fact is None or _ref(value.fact)) and (value.source_cut is None or _ref(value.source_cut))
            and (value.status != 'current' or value.fact is not None and value.source_cut is not None)
            and _sealed(value))


def _composition_records(predicate, measurement, integration, now):
    if (type(measurement) is not CompositionMeasurement
            or type(measurement.sources) is not tuple or type(measurement.consumers) is not tuple
            or len(measurement.sources) != len(predicate.links) or len(measurement.consumers) != len(predicate.links)):
        return None
    records, outcomes = [], []
    for link, source, consumer in zip(predicate.links, measurement.sources, measurement.consumers):
        if (not _link_observation(source, link, integration, 'source', now)
                or not _link_observation(consumer, link, integration, 'consumer', now)):
            return None
        records.extend(((source, 'integration-composition-source'), (consumer, 'integration-composition-consumer')))
        known = source.status == consumer.status == 'current'
        outcomes.append(('passed' if (source.fact, source.source_cut) == (consumer.fact, consumer.source_cut)
                         else 'failed') if known else 'unresolved')
    return tuple(records), _aggregate(outcomes)


def _closure(value):
    return (type(value) is IntegrationClosure and all(_ref(ref) for ref in (
        value.reference, value.binding, value.contract_result, value.lock_result, value.baseline_result,
        value.manifest, value.bundle)) and value.reference.owner == value.binding.owner and _sealed(value))


def measurement_bytes(execution, obligation, predicate, measurement, producer, completed_at):
    return _canonical({
        'profile': 'r36-integration-measurement-fixture-v1',
        'execution': asdict(execution.reference), 'obligation': obligation.identity,
        'predicate': asdict(predicate.reference), 'evidence_rule': asdict(obligation.evidence_rule),
        'producer': asdict(producer), 'completed_at': completed_at,
        'measurement_digest': digest_bytes(_canonical(asdict(measurement))),
    })


def compare_integration_assessment(gate, selected_integration, integration, selected_baseline, baseline,
                                   selected, observed, closure, binding, applicability, policy,
                                   witness, witness_measurement, composition, composition_measurement,
                                   source_frames, evidence, baseline_input, lock_input, contract_input, *,
                                   producer, reader, lineage, now, root, verify):
    """Compare one unissued integration candidate with selected, authenticated fixture observations."""
    if (type(gate) is not DefinitionInputs or not _integration(integration) or selected_integration != integration
            or not _candidate(selected) or not _candidate(observed) or selected != observed
            or not _closure(closure) or type(binding) is not ResultBinding or type(evidence) is not EvidenceInputs
            or not _ref(producer) or not _ref(reader) or not _ref(lineage) or not _tick(now)
            or type(baseline) is not BaselineRevision or not _baseline(baseline) or selected_baseline != baseline
            or observed.producer != producer or not _witness_predicate(witness, integration, baseline)
            or not _composition_predicate(composition, integration)):
        return Result('unresolved', 'integration-assessment-input')
    checked = compare_result_binding(gate, binding.subject, binding, binding, applicability, policy,
                                     reader=reader, lineage=lineage, now=now, root=root, verify=verify)
    if checked.state != 'revalidated':
        return checked
    definition = gate.definition
    if (definition.gate != 'PlatformIntegrationGate' or binding.subject.reference != integration.reference
            or observed.closure != closure.reference or closure.binding != binding.reference
            or observed.reference.owner != reader.owner):
        return Result('unresolved', 'integration-assessment-binding')
    execution = policy.observed.execution
    if not execution.starts_at <= observed.completed_at <= observed.valid_from <= now < observed.expires_at:
        return Result('unresolved', 'integration-assessment-validity')
    obligations = definition.rules.obligations
    if tuple((row.area, row.predicate) for row in obligations) != (
            ('kernel-witness', witness.reference), ('cross-owner-composition', composition.reference)):
        return Result('unresolved', 'integration-assessment-predicates')
    witness_checked = _witness_records(witness, witness_measurement, integration, execution, observed.completed_at, now)
    composition_checked = _composition_records(composition, composition_measurement, integration, now)
    if witness_checked is None or composition_checked is None:
        return Result('unresolved', 'integration-assessment-observation')
    records = witness_checked[0] + composition_checked[0]
    if type(source_frames) is not tuple or len(source_frames) != len(records):
        return Result('unresolved', 'integration-source-coverage')
    for (record, kind), frame in zip(records, source_frames):
        checked = _source_proof(record, kind, frame, execution, reader, lineage, now=now, verify=verify)
        if checked.state != 'revalidated':
            return checked

    manifest, bundle = evidence.manifest, evidence.bundle
    if not _valid_manifest(manifest) or not _valid_bundle(bundle):
        return Result('unresolved', 'integration-assessment-evidence-input')
    evaluation = manifest.evaluation
    if ((closure.manifest, closure.bundle) != (manifest.reference, bundle.reference)
            or (evaluation.definition, evaluation.subject, evaluation.execution, evaluation.scope) != (
                binding.definition, integration.reference, execution.reference, execution.scope)
            or tuple(item.obligation for item in manifest.items) != tuple(row.identity for row in obligations)):
        return Result('unresolved', 'integration-assessment-evidence-binding')
    if (type(evidence.frames) is not tuple or any(
            type(frame) is not VerificationFrame or not _request(frame.request)
            or frame.request.purpose != READ_PURPOSE for frame in evidence.frames)):
        return Result('unresolved', 'integration-assessment-evidence-purpose')
    checked = verify_inline(evidence.selected_manifest, manifest, evidence.selected_bundle, bundle,
                            evidence.payloads, evidence.frames, reader=reader, lineage=lineage, now=now, verify=verify)
    if checked.state != 'revalidated':
        return checked
    verdicts = []
    for obligation, predicate, measurement, outcome, item, payload in zip(
            obligations, (witness, composition), (witness_measurement, composition_measurement),
            (witness_checked[1], composition_checked[1]), manifest.items, evidence.payloads):
        if (item.producer, item.execution, item.evaluator, item.fixture) != (
                producer, execution.reference, execution.evaluator, execution.fixture):
            return Result('unresolved', 'integration-assessment-measurement-binding')
        if payload.content != measurement_bytes(execution, obligation, predicate, measurement, producer,
                                                observed.completed_at):
            return Result('unresolved', 'integration-assessment-measurement-content')
        verdicts.append(ObligationVerdict(obligation.identity, outcome, f'integration-{obligation.area}-{outcome}'))
    outcome = _aggregate(tuple(row.outcome for row in verdicts))
    if (observed.verdicts, observed.outcome, observed.reason) != (tuple(verdicts), outcome, f'integration-{outcome}'):
        return Result('unresolved', 'integration-assessment-verdict')

    checked = compare_integration_predecessors(
        gate, selected_integration, integration, selected_baseline, baseline, baseline_input, lock_input,
        contract_input, now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    if ((closure.contract_result, closure.lock_result, closure.baseline_result, reader, lineage) != (
            contract_input.observed.result, lock_input.observed.result, baseline_input.observed.result,
            baseline_input.observed.reader, baseline_input.observed.lineage)
            or any(item.dependency != baseline.lock for item in manifest.items)):
        return Result('unresolved', 'integration-assessment-predecessor-binding')
    receipts = _read_results(baseline_input, lock_input, contract_input, now)
    if receipts is None:
        return Result('unresolved', 'integration-assessment-predecessor-changed')
    own_frames = applicability.frames + policy.frames + source_frames + evidence.frames
    prior = (integration, baseline, baseline_input, lock_input, contract_input, *(receipt.change for receipt in receipts))
    own = (definition, binding, observed, closure, applicability.observed, applicability.rule_cut, policy.observed,
           witness, witness_measurement, composition, composition_measurement, manifest, bundle, own_frames)
    new_refs = (binding.reference, closure.reference, observed.reference, applicability.observed.reference,
                applicability.rule_cut.reference, policy.observed.policy.reference, policy.observed.selection.reference,
                policy.observed.current.reference, execution.reference, manifest.reference, bundle.reference,
                witness.reference, composition.reference, *(item.reference for item in manifest.items),
                *(link.reference for link in composition.links),
                *(record.reference for record, _ in records), *(row.execution for row in witness_measurement.branches),
                *_access_refs(own_frames))
    versions = {_version(ref) for ref in new_refs}
    if (len(versions) != len(new_refs) or versions.intersection(_reference_versions(prior))
            or not _consistent_versions(_references((prior, own)))):
        return Result('unresolved', 'integration-assessment-version-conflict')
    if any(_read_policy(frame.store, frame.policy, frame.request, now) is None
           for frame in own_frames + _all_frames(baseline_input, lock_input, contract_input)):
        return Result('unresolved', 'integration-assessment-trust-changed')
    return Result('revalidated', 'integration-assessment-fixture-only')
