"""Private r36 exact Scenario content relations; no source trust or use admission.

These frozen values are adapter-private in-memory selections, not a source wire
protocol or authoritative facts. In particular Claim is only a claimed record.
"""
from dataclasses import dataclass, field
import hashlib
import re
import unicodedata

AUTHORITY = 'BP05 Witness Scenario Authority'
MAX_CONTENT = 2 * 1024 * 1024
MAX_CLAIMS = 128
UNPROVEN = (
    'independent_selection_and_lawful_acquisition',
    'issuer_namespace_authentication_and_trusted_role',
    'complete_native_scenario_branch_coverage_closure',
    'permanent_claim_store_completeness_and_recovery',
    'atomic_registration_idempotency_publication_and_audit',
    'ordinary_handling_final_authorization_and_disclosure',
    'applicable_window_governed_time_and_original_current_inputs',
    'applicability_execution_cleanup_verdict_and_gate',
)


class Rejection(ValueError):
    """A local content relation failed, not a platform Witness verdict."""


def need(value, code):
    if not value:
        raise Rejection(code)


@dataclass(frozen=True)
class Identity:
    space: str
    namespace_owner: str
    local_identity: str


@dataclass(frozen=True)
class AuthorityKey:
    authority: str
    identity: Identity


@dataclass(frozen=True)
class Ref:
    type: str
    issuer: str
    identity: Identity
    revision: str
    digest: str


@dataclass(frozen=True)
class Content:
    ref: Ref
    raw: bytes


@dataclass(frozen=True)
class Claim:
    key: AuthorityKey
    ref: Ref


@dataclass(frozen=True)
class Comparison:
    ref: Ref
    selected_claim_present: bool
    content_matches: bool = field(default=True, init=False)
    unresolved: bool = field(default=True, init=False)
    source_authenticated: bool = field(default=False, init=False)
    source_current: bool = field(default=False, init=False)
    read_authorized: bool = field(default=False, init=False)
    use_authorized: bool = field(default=False, init=False)
    witness_execution: bool = field(default=False, init=False)
    witness_passed: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)
    unproven: tuple = field(default=UNPROVEN, init=False)


def _text(value):
    # Private finite adapter domain. No normalization, case folding or aliases.
    need(type(value) is str and 0 < len(value) <= 200, 'text-domain')
    need(unicodedata.normalize('NFC', value) == value and
         not any(unicodedata.category(c) in ('Cc', 'Cs') for c in value), 'exact-text')


def _identity(value):
    need(type(value) is Identity, 'identity-type')
    for text in (value.space, value.namespace_owner, value.local_identity):
        _text(text)
    need(value.namespace_owner == AUTHORITY, 'declared-namespace-role')


def _key(value):
    need(type(value) is AuthorityKey, 'logical-key-type')
    need(type(value.authority) is str and value.authority == AUTHORITY, 'declared-key-role')
    _identity(value.identity)


def _ref(value):
    need(type(value) is Ref, 'ref-type')
    need(type(value.type) is str and value.type == 'WitnessScenarioRevision', 'scenario-type')
    need(type(value.issuer) is str and value.issuer == AUTHORITY, 'declared-issuer-role')
    _identity(value.identity)
    _text(value.revision)
    need(type(value.digest) is str and re.fullmatch('sha256:[0-9a-f]{64}', value.digest) is not None,
         'digest-format')


def _binding(key, ref):
    need(key.authority == ref.issuer and key.identity == ref.identity, 'logical-key-binding')


def compare(actual, *, expected, expected_key, actual_key, known_claims):
    """Compare independent exact selections with bounded *claimed* content.

    The caller must select expected/expected_key independently of actual. No
    caller-supplied value is trusted by this function. A missing selected claim
    preserves unknown; a supplied claim is not authenticated or store-complete.
    All successful comparisons remain unresolved and grant no permission.
    """
    _key(expected_key)
    _key(actual_key)
    need(actual_key == expected_key, 'independent-logical-key')
    for content in (expected, actual):
        need(type(content) is Content, 'content-type')
        _ref(content.ref)
        _binding(expected_key, content.ref)
        need(type(content.raw) is bytes and 0 < len(content.raw) <= MAX_CONTENT, 'content-budget-or-type')
        need(content.ref.digest == 'sha256:' + hashlib.sha256(content.raw).hexdigest(), 'whole-content-digest')
    need(actual.ref == expected.ref, 'independent-exact-ref')
    need(actual.raw == expected.raw, 'independent-whole-content')
    need(type(known_claims) is tuple and len(known_claims) <= MAX_CLAIMS, 'claim-budget-or-type')
    versions = {}
    selected_version = (expected.ref.identity, expected.ref.revision)
    for claim in known_claims:
        need(type(claim) is Claim, 'claim-type')
        _key(claim.key)
        _ref(claim.ref)
        _binding(claim.key, claim.ref)
        version = (claim.ref.identity, claim.ref.revision)
        if version in versions:
            need(versions[version] == claim.ref.digest, 'conflicting-known-version-claim')
            need(False, 'duplicate-known-version-claim')
        versions[version] = claim.ref.digest
        if version == selected_version:
            need(claim.ref.digest == expected.ref.digest, 'conflicting-selected-version-claim')
    return Comparison(expected.ref, selected_version in versions)
