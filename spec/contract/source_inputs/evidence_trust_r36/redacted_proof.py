"""Check the required retained proof of one selected redacted evidence fixture."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json

from .current_verification import _access_problem, _request
from .inline_closure import InlineMember, MAX_MEMBER_BYTES, MAX_MEMBERS, _digest
from .model import Ref, Result, _ref, _token, _window
from .policy_store import BP03_POLICY_OWNER
from .protected_resolution import ResolutionFrame


REDACTED = 'redacted-proof'
DISCLOSURE_ACTION = 'consume-redacted-evidence-proof'
RETENTION_OWNER = 'Data Lifecycle Authority'
EXPORT_OWNER = 'Export Governance Authority'


@dataclass(frozen=True)
class OriginalEvidence:
    reference: Ref
    subject: Ref
    source_cut: Ref
    obligation: str
    verdict: str
    reason: str


@dataclass(frozen=True)
class ProjectionRule:
    reference: Ref
    original: OriginalEvidence
    representation: str
    proof: tuple
    verdict_proof: Ref
    minimum_after_erasure: bool


@dataclass(frozen=True)
class Projection:
    reference: Ref
    original: OriginalEvidence
    rule: Ref
    transformation: Ref
    representation: str
    proof: tuple


@dataclass(frozen=True)
class RetentionObservation:
    reference: Ref
    source: Ref
    source_cut: Ref
    projection: Ref
    source_state: str
    proof_retention: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class ExportObservation:
    reference: Ref
    projection: Ref
    retention: Ref
    representation: str
    reader: Ref
    destination: str
    purpose: str
    bp03_policy: Ref
    outcome: str
    observed_at: int
    expires_at: int


@dataclass(frozen=True)
class ProjectionResult(Result):
    original_verdict: str | None = None
    original_reason: str | None = None


def _original(value):
    return (type(value) is OriginalEvidence and all(_ref(ref) for ref in (value.reference, value.subject, value.source_cut))
            and _token(value.obligation) and _token(value.reason) and type(value.verdict) is str
            and value.verdict in ('passed', 'failed', 'unresolved', 'prohibited-effect'))


def _proof_refs(refs):
    if type(refs) is not tuple or not 0 < len(refs) <= MAX_MEMBERS or not all(_ref(ref) for ref in refs):
        return False
    return len({(ref.owner, ref.identity) for ref in refs}) == len(refs)


def _rule(value):
    return (type(value) is ProjectionRule and _ref(value.reference) and _original(value.original)
            and type(value.representation) is str and value.representation == REDACTED
            and type(value.minimum_after_erasure) is bool and _proof_refs(value.proof)
            and _ref(value.verdict_proof) and value.verdict_proof in value.proof)


def _projection(value):
    return (type(value) is Projection and _ref(value.reference) and _original(value.original)
            and _ref(value.rule) and _ref(value.transformation) and type(value.representation) is str
            and value.representation == REDACTED and _proof_refs(value.proof))


def _retention(value, projection, now):
    return (type(value) is RetentionObservation and _ref(value.reference) and value.reference.owner == RETENTION_OWNER
            and all(_ref(ref) for ref in (value.source, value.source_cut, value.projection))
            and (value.source, value.source_cut, value.projection) == (
                projection.original.reference, projection.original.source_cut, projection.reference)
            and _window(value.observed_at, value.expires_at) and value.observed_at == now
            and type(value.source_state) is str and value.source_state in ('retained', 'erased')
            and type(value.proof_retention) is str and value.proof_retention == 'permitted')


def _export(value, projection, retention, reader, destination, purpose, now):
    return (type(value) is ExportObservation and _ref(value.reference) and value.reference.owner == EXPORT_OWNER
            and all(_ref(ref) for ref in (value.projection, value.retention, value.reader, value.bp03_policy))
            and value.bp03_policy.owner == BP03_POLICY_OWNER
            and (value.projection, value.retention, value.reader) == (projection.reference, retention.reference, reader)
            and type(value.destination) is str and value.destination == destination
            and type(value.purpose) is str and value.purpose == purpose
            and type(value.representation) is str and value.representation == projection.representation
            and _window(value.observed_at, value.expires_at) and value.observed_at == now
            and type(value.outcome) is str and value.outcome == 'eligible')


def verdict_proof_bytes(original):
    document = {'profile': 'r36-redacted-original-verdict-fixture-v1', 'original': asdict(original)}
    return json.dumps(document, sort_keys=True, separators=(',', ':')).encode('ascii')


def projection_digest(record):
    profile = 'r36-redacted-rule-fixture-v1' if type(record) is ProjectionRule else 'r36-redacted-proof-fixture-v1'
    content = asdict(record)
    del content['reference']['digest']
    document = {'profile': profile, 'content': content}
    return _digest(json.dumps(document, sort_keys=True, separators=(',', ':')).encode('ascii'))


def compare_redacted(selected_rule, rule, selected_projection, projection, payloads, *,
                     selected_retention, retention, selected_export, export, access, reader, destination, purpose, now):
    """Verify a selected representation without treating it as a fresh verdict."""
    if not _rule(selected_rule) or not _rule(rule) or selected_rule != rule:
        return ProjectionResult('unresolved', 'evidence-redaction-rule')
    if not _projection(selected_projection) or not _projection(projection) or selected_projection != projection:
        return ProjectionResult('unresolved', 'evidence-redaction-selection')
    if rule.reference.digest != projection_digest(rule) or projection.reference.digest != projection_digest(projection):
        return ProjectionResult('unresolved', 'evidence-redaction-integrity')
    if (projection.original, projection.rule, projection.representation, projection.proof) != (
            rule.original, rule.reference, rule.representation, rule.proof):
        return ProjectionResult('unresolved', 'evidence-redaction-binding')
    if type(now) is not int or not _retention(selected_retention, projection, now) or not _retention(retention, projection, now):
        return ProjectionResult('unresolved', 'evidence-redaction-retention')
    if retention != selected_retention or retention.source_state == 'erased' and not rule.minimum_after_erasure:
        return ProjectionResult('unresolved', 'evidence-redaction-retention')
    if (not _ref(reader) or not _token(destination) or not _token(purpose)
            or not _export(selected_export, projection, retention, reader, destination, purpose, now)
            or not _export(export, projection, retention, reader, destination, purpose, now) or selected_export != export):
        return ProjectionResult('unresolved', 'evidence-redaction-export')
    if type(access) is not ResolutionFrame or not _request(access.request, action=DISCLOSURE_ACTION):
        return ProjectionResult('unresolved', 'evidence-redaction-access')
    request = access.request
    if (request.reader, request.destination, request.purpose, request.representation, request.verification, request.checkpoint,
        request.evidence.artifact, request.evidence.subject, request.evidence.artifact_class) != (
            reader, destination, purpose, projection.representation, export.reference, retention.reference.digest,
            projection.reference, projection.original.subject, REDACTED):
        return ProjectionResult('unresolved', 'evidence-redaction-access')
    problem = _access_problem(request, access.selected_handling, access.handling, access.selected_authorization,
                              access.authorization, policy=export.bp03_policy, now=now, action=DISCLOSURE_ACTION)
    if problem is not None:
        return ProjectionResult('unresolved', problem)
    if type(payloads) is not tuple or len(payloads) != len(rule.proof):
        return ProjectionResult('unresolved', 'evidence-redaction-proof-closure')
    for expected, payload in zip(rule.proof, payloads):
        if (type(payload) is not InlineMember or not _ref(payload.reference) or payload.reference != expected
                or type(payload.content) is not bytes or len(payload.content) > MAX_MEMBER_BYTES
                or _digest(payload.content) != expected.digest):
            return ProjectionResult('unresolved', 'evidence-redaction-proof-content')
        if expected == rule.verdict_proof and payload.content != verdict_proof_bytes(rule.original):
            return ProjectionResult('unresolved', 'evidence-redaction-verdict-proof')
    return ProjectionResult('revalidated', 'evidence-redaction-fixture-only',
                            rule.original.verdict, rule.original.reason)
