"""Compare one selected r36 Evidence Trust fixture and invoke its test verifier."""

from dataclasses import asdict, dataclass, field
import json
import re


OWNER = 'BP05 Evidence Trust Authority'
METHOD = 'fixture-hmac-sha256'
TOKEN = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
DIGEST = re.compile(r'sha256:[a-f0-9]{64}')


@dataclass(frozen=True)
class Ref:
    owner: str
    identity: str
    revision: str
    digest: str


@dataclass(frozen=True)
class TrustPolicy:
    reference: Ref
    artifact_class: str
    scope: str
    issuer: Ref
    method: str
    key: Ref
    verification: Ref
    bp03_policy: Ref
    revocation: Ref
    valid_from: int
    expires_at: int


@dataclass(frozen=True)
class Evidence:
    artifact: Ref
    artifact_class: str
    issuer: Ref
    definition: Ref
    subject: Ref
    execution: Ref
    scope: str


@dataclass(frozen=True)
class TrustCut:
    policy: Ref
    issuer: Ref
    key: Ref
    verification: Ref
    bp03_policy: Ref
    revocation: Ref
    observed_at: int
    expires_at: int
    policy_state: str
    key_state: str
    verification_state: str


@dataclass(frozen=True)
class Result:
    state: str
    reason: str
    unresolved: bool = field(default=True, init=False)
    gate_passed: bool = field(default=False, init=False)
    domain_operation_granted: bool = field(default=False, init=False)


def _token(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None


def _ref(value):
    return (type(value) is Ref and type(value.owner) is str and 0 < len(value.owner) <= 128
            and value.owner.isascii() and value.owner == value.owner.strip()
            and all(_token(part) and part not in {'current', 'latest'}
                    for part in (value.identity, value.revision))
            and type(value.digest) is str and DIGEST.fullmatch(value.digest) is not None)


def _window(start, end):
    return type(start) is int and type(end) is int and 0 <= start < end


def _policy(policy):
    return (type(policy) is TrustPolicy and all(_ref(ref) for ref in (
            policy.reference, policy.issuer, policy.key, policy.verification, policy.bp03_policy, policy.revocation))
            and policy.reference.owner == OWNER and _token(policy.artifact_class) and _token(policy.scope)
            and type(policy.method) is str and policy.method == METHOD and _window(policy.valid_from, policy.expires_at))


def _evidence(evidence):
    return (type(evidence) is Evidence and all(_ref(ref) for ref in (
            evidence.artifact, evidence.issuer, evidence.definition, evidence.subject, evidence.execution))
            and _token(evidence.artifact_class) and _token(evidence.scope))


def _cut(cut):
    return (type(cut) is TrustCut and all(_ref(ref) for ref in (
            cut.policy, cut.issuer, cut.key, cut.verification, cut.bp03_policy, cut.revocation))
            and _window(cut.observed_at, cut.expires_at)
            and all(type(state) is str for state in (cut.policy_state, cut.key_state, cut.verification_state)))


def proof_message(policy, evidence):
    """Encode the fixture proof message, including the selected evidence context."""
    data = {'profile': 'r36-evidence-trust-binding-fixture-v1',
            'policy': asdict(policy), 'evidence': asdict(evidence)}
    return json.dumps(data, sort_keys=True, separators=(',', ':')).encode('ascii')


def compare(expected_policy, observed_policy, expected_evidence, observed_evidence, cut, tag, *, now, verify):
    """Bind fixture premises before calling an independently supplied verifier.

    The verifier returns True on success. A missing lookup, I/O failure, or
    invalid verification input can raise LookupError, OSError, or ValueError.
    """
    if not _policy(expected_policy) or not _policy(observed_policy):
        return Result('unresolved', 'evidence-policy-unavailable')
    if expected_policy != observed_policy:
        return Result('unresolved', 'evidence-policy-selection')
    if not _evidence(expected_evidence) or not _evidence(observed_evidence):
        return Result('unresolved', 'evidence-issuer-or-context-missing')

    policy = expected_policy
    evidence = expected_evidence
    if (expected_evidence != observed_evidence or evidence.artifact_class != policy.artifact_class
            or evidence.scope != policy.scope or evidence.issuer != policy.issuer):
        return Result('unresolved', 'evidence-issuer-or-context-mismatch')
    if type(now) is not int or not policy.valid_from <= now < policy.expires_at:
        return Result('unresolved', 'evidence-policy-validity')
    if not _cut(cut) or cut.observed_at != now:
        return Result('unresolved', 'evidence-trust-cut-unavailable')
    if (cut.policy, cut.issuer, cut.key, cut.verification, cut.bp03_policy, cut.revocation) != (
            policy.reference, policy.issuer, policy.key, policy.verification, policy.bp03_policy, policy.revocation):
        return Result('unresolved', 'evidence-trust-cut-mismatch')
    if cut.policy_state != 'current' or cut.key_state != 'current' or cut.verification_state != 'allowed':
        return Result('unresolved', 'evidence-trust-cut-restricted')
    if type(tag) is not bytes or len(tag) != 32 or not callable(verify):
        return Result('unresolved', 'evidence-proof-unavailable')
    try:
        authenticated = verify(policy.method, policy.key, policy.verification, proof_message(policy, evidence), tag)
    except (LookupError, OSError, ValueError):
        return Result('unresolved', 'evidence-proof-unavailable')
    if authenticated is not True:
        return Result('unresolved', 'evidence-proof-unverified')
    return Result('revalidated', 'evidence-trust-fixture-only')
