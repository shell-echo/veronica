"""Revalidate a current baseline result for one selected integration fixture."""

from dataclasses import asdict, dataclass

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import _read_policy, _request, verify_current
from evidence_trust_r36.model import Evidence, Ref, Result, _ref, _window

from .artifact_assessment import _canonical
from .artifact_result_store import _checkpoint
from .baseline_assessment import _compare_baseline_assessment, _distinct_refs, _predecessor_receipts
from .baseline_predecessors import _access_refs, _references, _reference_versions
from .baseline_result_store import BaselineResultStore
from .dependency_lock_predecessor import BaselineRevision, _baseline, _consistent_versions, _read
from .gate_applicability import _compare_applicability, _SUBJECT_OWNER
from .gate_definition import compare_definition
from .gate_policy import DefinitionInputs, _compare_policy_use, _tick, _version, TICK_LIMIT
from .gate_result_binding import ApplicabilityInputs, PolicyInputs
from .subject import digest_bytes


PURPOSE = 'integration-baseline-predecessor'


@dataclass(frozen=True)
class IntegrationComponent:
    component: Ref
    interfaces: tuple


@dataclass(frozen=True)
class IntegrationRevision:
    reference: Ref
    baseline: Ref
    composition: tuple
    configurations: tuple
    state_compatibility: Ref
    migration_compatibility: Ref


@dataclass(frozen=True)
class UseObservation:
    reference: Ref
    issuer: Ref
    definition: Ref
    integration: Ref
    baseline: Ref
    contract: Ref
    lock: Ref
    result: Ref
    checkpoint: str
    reader: Ref
    lineage: Ref
    status: str
    observed_at: int
    expires_at: int


def content_digest(record):
    content = asdict(record)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-integration-baseline-use-fixture-v1',
                                    'kind': type(record).__name__, 'content': content}))


def _integration(value):
    return (type(value) is IntegrationRevision and all(_ref(ref) for ref in (
            value.reference, value.baseline, value.state_compatibility, value.migration_compatibility))
            and value.reference.owner == _SUBJECT_OWNER['PlatformIntegrationRevision']
            and type(value.composition) is tuple and 0 < len(value.composition) <= 6
            and all(type(row) is IntegrationComponent and _ref(row.component)
                    and _distinct_refs(row.interfaces) and 0 < len(row.interfaces) <= 32 for row in value.composition)
            and _distinct_refs(tuple(row.component for row in value.composition))
            and _distinct_refs(value.configurations) and 0 < len(value.configurations) <= 32
            and value.reference.digest == content_digest(value))


def _use(value, now):
    return (type(value) is UseObservation and all(_ref(ref) for ref in (
            value.reference, value.issuer, value.definition, value.integration, value.baseline, value.contract,
            value.lock, value.result, value.reader, value.lineage))
            and value.reference.owner == value.issuer.owner and _checkpoint(value.checkpoint)
            and type(value.status) is str and value.status == 'authorized-current'
            and _window(value.observed_at, value.expires_at) and value.expires_at < TICK_LIMIT
            and value.observed_at == now and value.reference.digest == content_digest(value))


def compare_current_baseline(store, integration_gate, selected_integration, integration, selected_baseline, baseline,
                             selected, observed, *, gate, applicability, policy, predicates, measurements, evidence,
                             predecessors, current_applicability, current_policy, issuer_frame, producer, now, root, verify):
    """Use historical assessment semantics and current, consumer-specific evidence."""
    if (type(store) is not BaselineResultStore or not _tick(now) or not _use(selected, now) or not _use(observed, now)
            or selected != observed or not _integration(selected_integration) or not _integration(integration)
            or selected_integration != integration or type(baseline) is not BaselineRevision
            or not _baseline(baseline) or selected_baseline != baseline
            or type(integration_gate) is not DefinitionInputs or type(gate) is not DefinitionInputs):
        return Result('unresolved', 'integration-baseline-selection')
    definition = integration_gate.definition
    checked = compare_definition(integration_gate.selected, definition, integration_gate.rules,
                                 integration_gate.selected_contract, integration_gate.contract,
                                 integration_gate.members, root=root)
    if checked.state != 'revalidated':
        return checked
    if (definition.gate != 'PlatformIntegrationGate' or definition.contract != baseline.contract
            or integration.baseline != baseline.reference
            or {row.component for row in integration.composition} != {row.reference for row in baseline.components}
            or (observed.definition, observed.integration, observed.baseline, observed.contract,
                observed.lock, observed.reader) != (definition.reference, integration.reference, baseline.reference,
                    baseline.contract, baseline.lock, definition.rules.result_issuer)):
        return Result('unresolved', 'integration-baseline-binding')
    receipt = _read(store, observed, now)
    if receipt is None:
        return Result('unresolved', 'integration-baseline-local-current')
    candidate = receipt.change.candidate
    if candidate.verdict.outcome != 'passed':
        return Result('unresolved', 'integration-baseline-outcome')
    if (candidate.subject, candidate.issuer) != (baseline.reference, observed.issuer):
        return Result('unresolved', 'integration-baseline-result-binding')
    if (type(applicability) is not ApplicabilityInputs or type(policy) is not PolicyInputs
            or type(current_applicability) is not ApplicabilityInputs or type(current_policy) is not PolicyInputs):
        return Result('unresolved', 'integration-baseline-current-inputs')
    reader, lineage = observed.reader, observed.lineage
    subject = candidate.binding.subject
    checked = _compare_applicability(
        gate, subject, current_applicability.selected, current_applicability.observed, current_applicability.rule_cut,
        issuer=applicability.issuer, rule_issuer=applicability.rule_issuer, frames=current_applicability.frames,
        result_issuer=candidate.issuer, reader=reader, lineage=lineage, evaluation_at=now, now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    checked = _compare_policy_use(
        gate, current_policy.selected, current_policy.observed, policy_issuer=policy.issuer, frames=current_policy.frames,
        result_issuer=candidate.issuer, reader=reader, lineage=lineage, evaluation_at=now, now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked

    proof = Evidence(observed.reference, 'baseline-result-use', candidate.issuer, definition.reference,
                     integration.reference, candidate.assessment, current_policy.observed.execution.scope)
    frame = issuer_frame
    if (type(frame) is not VerificationFrame or not _request(frame.request)
            or frame.selected_evidence != proof or frame.observed_evidence != proof
            or (frame.request.reader, frame.request.lineage, frame.request.purpose) != (reader, lineage, PURPOSE)):
        return Result('unresolved', 'integration-baseline-issuer-proof')
    checked = verify_current(
        frame.store, frame.policy, frame.selected_evidence, frame.observed_evidence, frame.cut, frame.tag,
        request=frame.request, expected_handling=frame.selected_handling, handling=frame.handling,
        expected_authorization=frame.selected_authorization, authorization=frame.authorization, now=now, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked

    checked = _compare_baseline_assessment(
        gate, selected_baseline, baseline, candidate.verdict, candidate.verdict, candidate.closure, candidate.binding,
        applicability, policy, predicates, measurements, evidence, predecessors, producer=producer,
        result_issuer=candidate.issuer, reader=reader, lineage=lineage, evaluation_at=receipt.change.observed_at,
        now=now, root=root, verify=verify,
    )
    if checked.state != 'revalidated':
        return checked
    if ((current_applicability.issuer, current_applicability.rule_issuer, current_applicability.observed.scope,
         current_applicability.observed.rules) != (applicability.issuer, applicability.rule_issuer,
            applicability.observed.scope, applicability.observed.rules)
            or (current_policy.issuer, current_policy.observed.policy, current_policy.observed.execution,
                current_policy.observed.selection) != (policy.issuer, policy.observed.policy, policy.observed.execution,
                                                       policy.observed.selection)):
        return Result('unresolved', 'integration-baseline-source-drift')
    own_frames = current_applicability.frames + current_policy.frames + (frame,)
    receipts = _predecessor_receipts(predecessors, now)
    if receipts is None:
        return Result('unresolved', 'integration-baseline-predecessor-changed')
    prior = (baseline, gate.definition, receipt.change, applicability, policy, predicates, measurements, evidence, predecessors,
             integration, definition, *(item.change for item in receipts))
    new_refs = (observed.reference, current_applicability.observed.reference, current_applicability.rule_cut.reference,
                current_policy.observed.current.reference, *_access_refs(own_frames))
    versions = {_version(ref) for ref in new_refs}
    if (len(versions) != len(new_refs) or versions.intersection(_reference_versions(prior))
            or not _consistent_versions(_references((prior, observed, current_applicability, current_policy, frame)))):
        return Result('unresolved', 'integration-baseline-version-conflict')
    if _read(store, observed, now) != receipt:
        return Result('unresolved', 'integration-baseline-local-changed')
    if any(_read_policy(item.store, item.policy, item.request, now) is None for item in own_frames):
        return Result('unresolved', 'integration-baseline-trust-changed')
    return Result('revalidated', 'integration-baseline-fixture-only')
