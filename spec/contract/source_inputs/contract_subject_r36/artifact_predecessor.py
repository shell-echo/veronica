"""Revalidate a local result and its evidence for one fixture dependency lock."""

from dataclasses import asdict, dataclass
import sqlite3

from evidence_trust_r36.authenticated_inline import VerificationFrame
from evidence_trust_r36.current_verification import AuthorizationObservation, HandlingObservation, _request
from evidence_trust_r36.model import Ref, Result, _ref, _window

from .artifact_assessment import EvidenceInputs, GateInputs, _canonical
from .artifact_result import _compare_result
from .artifact_result_store import ResultStore, _checkpoint, _tick
from .gate_applicability import _SUBJECT_OWNER
from .gate_inputs import AREAS, _applicability
from .subject import digest_bytes


PURPOSE = 'dependency-lock-artifact-predecessor'
LOCK_BRANCH = 'ApplicationDependencyLockRevision'
LOCK_OWNER = 'Fixture Dependency Lock Authority'


@dataclass(frozen=True)
class LockBinding:
    reference: Ref
    branch: str
    contract: Ref


@dataclass(frozen=True)
class UseObservation:
    lock: Ref
    contract: Ref
    result: Ref
    checkpoint: str
    definition: Ref
    applicability: Ref
    policy: Ref
    current_inputs: tuple
    reader: Ref
    lineage: Ref
    observation: Ref
    authorization: Ref
    access: tuple
    status: str
    observed_at: int
    expires_at: int


def lock_binding_digest(binding):
    content = asdict(binding)
    del content['reference']['digest']
    return digest_bytes(_canonical({'profile': 'r36-dependency-lock-binding-fixture-v1', 'content': content}))


def _lock(value):
    return (type(value) is LockBinding and _ref(value.reference)
            and value.reference.owner in (LOCK_OWNER, _SUBJECT_OWNER[LOCK_BRANCH])
            and type(value.branch) is str and value.branch == LOCK_BRANCH and _ref(value.contract)
            and value.reference != value.contract and value.reference.digest == lock_binding_digest(value))


def _use(value, now):
    return (type(value) is UseObservation and all(_ref(ref) for ref in (
            value.lock, value.contract, value.result, value.definition, value.applicability,
            value.policy, value.reader, value.lineage, value.observation, value.authorization))
            and _checkpoint(value.checkpoint)
            and type(value.current_inputs) is tuple and len(value.current_inputs) == 3
            and all(_ref(ref) for ref in value.current_inputs)
            and type(value.access) is tuple and len(value.access) == len(AREAS) + 2
            and all(type(row) is tuple and len(row) == 3 and all(_ref(ref) for ref in row) for row in value.access)
            and type(value.status) is str and value.status == 'authorized-current'
            and _window(value.observed_at, value.expires_at) and value.observed_at == now)


def _matches_access(evidence, use, purpose):
    if type(evidence) is not EvidenceInputs or type(evidence.frames) is not tuple:
        return False
    access = []
    for frame in evidence.frames:
        if (type(frame) is not VerificationFrame or not _request(frame.request)
                or frame.request.purpose != purpose or type(frame.handling) is not HandlingObservation
                or type(frame.authorization) is not AuthorizationObservation):
            return False
        access.append((frame.request.reference, frame.handling.reference, frame.authorization.reference))
    return tuple(access) == use.access


def _read(store, use, now):
    try:
        return store.read_current(expected_result=use.result, expected_checkpoint=use.checkpoint, now=now)
    except (OSError, ValueError, sqlite3.Error):
        return None


def compare_current_predecessor(store, *, selected_lock, selected, observed, selected_issuer, issuer, gate,
                                selected_assessment, assessment, evidence, now, root, verify):
    """Compare the fixture dependency lock's exact predecessor at its read tick."""
    return _compare_current_artifact(
        store, selected_lock=selected_lock, selected=selected, observed=observed,
        selected_issuer=selected_issuer, issuer=issuer, gate=gate,
        selected_assessment=selected_assessment, assessment=assessment, evidence=evidence,
        now=now, root=root, verify=verify, purpose=PURPOSE,
    )


def _compare_current_artifact(store, *, selected_lock, selected, observed, selected_issuer, issuer, gate,
                              selected_assessment, assessment, evidence, now, root, verify, purpose):
    if (type(store) is not ResultStore or not _tick(now) or not _use(selected, now)
            or not _use(observed, now) or selected != observed):
        return Result('unresolved', 'artifact-predecessor-use-selection')
    if not _lock(selected_lock) or (observed.lock, observed.contract) != (selected_lock.reference, selected_lock.contract):
        return Result('unresolved', 'artifact-predecessor-lock-binding')
    receipt = _read(store, observed, now)
    if receipt is None:
        return Result('unresolved', 'artifact-predecessor-local-current')
    candidate = receipt.change.candidate
    if candidate.outcome != 'passed':
        return Result('unresolved', 'artifact-predecessor-outcome')
    if (observed.contract, observed.definition, observed.applicability, observed.policy, observed.current_inputs) != (
            candidate.subject, candidate.definition, candidate.applicability, candidate.policy, candidate.current_inputs):
        return Result('unresolved', 'artifact-predecessor-current-composition')
    if (type(gate) is not GateInputs or not _applicability(gate.applicability)
            or not gate.applicability.observed_at <= now < gate.applicability.expires_at):
        return Result('unresolved', 'artifact-predecessor-applicability-window')
    if not _matches_access(evidence, observed, purpose):
        return Result('unresolved', 'artifact-predecessor-evidence-access')

    verified = _compare_result(candidate, candidate, selected_issuer, issuer, gate, selected_assessment, assessment,
                               evidence, reader=observed.reader, lineage=observed.lineage,
                               evaluation_at=receipt.change.observed_at, now=now, root=root, verify=verify)
    if verified.state != 'revalidated':
        return verified
    if _read(store, observed, now) != receipt:
        return Result('unresolved', 'artifact-predecessor-changed')
    return Result('revalidated', 'artifact-predecessor-fixture-only')
