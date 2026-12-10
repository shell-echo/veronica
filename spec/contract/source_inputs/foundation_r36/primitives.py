"""Zero-writer normative r36 B00 primitives: identity, lineage, surface, applicability, and composition."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from typing import Optional

from evidence_trust_r36.model import Ref, _ref, _token, _window
from shared_store_r36.sqlite_tx import canonical_json, sha256_digest


FOUNDATION_FORMAT = 'r36-b00-foundation-primitives-v1'
LINEAGE_OWNER = 'Lineage Authority'
CONTRACT_OWNER = 'BP05 Contract Authority'
BLUEPRINT_OWNER = 'Blueprint Authority'

SURFACE_CLASSIFICATIONS = frozenset((
    'internal_governed',
    'persistent_internal',
    'application_facing_stable',
    'public_extension_stable',
    'experimental',
    'adapter_private',
))

APPLICATION_FACING_SURFACES = (
    'A01', 'A02', 'A03', 'A04', 'A05', 'A06', 'A07', 'A08',
)
APPLICATION_FACING_SURFACE_SET = frozenset(APPLICATION_FACING_SURFACES)

MIN_DEPRECATION_WINDOW_DAYS = 90
APPLICABILITY_STATES = frozenset(('applicable', 'not_applicable', 'unresolved'))
WILDCARD_MARKERS = ('*', '?')


def _require(condition: bool, reason: str):
    if not condition:
        raise ValueError(reason)


def _strict_int(value) -> bool:
    return type(value) is int


def _strict_tick(value) -> bool:
    return type(value) is int and value >= 0


def _no_wildcard_token(value) -> bool:
    return (
        _token(value)
        and not any(mark in value for mark in WILDCARD_MARKERS)
        and value.lower() not in ('*', 'any', 'all', 'wildcard')
    )


def _owner_label(value) -> bool:
    return (
        type(value) is str
        and 0 < len(value) <= 128
        and value == value.strip()
        and all(32 <= ord(ch) < 127 for ch in value)
        and not any(mark in value for mark in WILDCARD_MARKERS)
        and value.lower() not in ('*', 'any', 'all', 'wildcard')
    )


def validate_typed_ref(value, *, expected_owner: Optional[str] = None, reason: str = 'foundation-invalid-ref') -> Ref:
    """Validate a typed Ref without transferring owner authority."""
    _require(_ref(value), reason)
    _require(_owner_label(value.owner), reason)
    _require(_no_wildcard_token(value.identity), reason)
    if expected_owner is not None:
        _require(type(expected_owner) is str and value.owner == expected_owner, reason)
    return value


def record_content_digest(record) -> str:
    payload = asdict(record)
    if 'reference' in payload and type(payload['reference']) is dict and 'digest' in payload['reference']:
        del payload['reference']['digest']
    if 'content_digest' in payload:
        del payload['content_digest']
    return sha256_digest(canonical_json({
        'format': FOUNDATION_FORMAT,
        'kind': type(record).__name__,
        'content': payload,
    }))


def seal_foundation_record(record):
    """Seal a B00 immutable record with its self-contained content digest."""
    if hasattr(record, 'content_digest'):
        return replace(record, content_digest=record_content_digest(record))
    if hasattr(record, 'reference'):
        return replace(record, reference=replace(record.reference, digest=record_content_digest(record)))
    raise ValueError('foundation-unsealable-record')


# ---------------------------------------------------------------------------
# 1. identity_v1
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IdentityScope:
    authority_owner: str
    scope_ref: Ref
    entity_kind: str
    entity_ref: Ref
    content_digest: str = ''
    fact_writer_created: bool = field(default=False, init=False)
    owner_authority_transferred: bool = field(default=False, init=False)


def build_identity_scope(*, authority_owner: str, scope_ref: Ref, entity_kind: str, entity_ref: Ref) -> IdentityScope:
    _require(
        _owner_label(authority_owner) and 'adapter_private' not in authority_owner.lower(),
        'foundation-identity-owner',
    )
    validate_typed_ref(scope_ref, reason='foundation-identity-scope-ref')
    _require(_no_wildcard_token(entity_kind), 'foundation-identity-kind')
    validate_typed_ref(entity_ref, expected_owner=authority_owner, reason='foundation-identity-entity-ref')
    return seal_foundation_record(IdentityScope(
        authority_owner=authority_owner,
        scope_ref=scope_ref,
        entity_kind=entity_kind,
        entity_ref=entity_ref,
    ))


def verify_identity_scope(scope: IdentityScope) -> bool:
    _require(type(scope) is IdentityScope, 'foundation-identity-type')
    _require(
        _owner_label(scope.authority_owner) and 'adapter_private' not in scope.authority_owner.lower(),
        'foundation-identity-owner',
    )
    validate_typed_ref(scope.scope_ref, reason='foundation-identity-scope-ref')
    _require(_no_wildcard_token(scope.entity_kind), 'foundation-identity-kind')
    validate_typed_ref(scope.entity_ref, expected_owner=scope.authority_owner, reason='foundation-identity-entity-ref')
    _require(
        scope.fact_writer_created is False and scope.owner_authority_transferred is False,
        'foundation-identity-negative-flags',
    )
    _require(
        type(scope.content_digest) is str and scope.content_digest == record_content_digest(scope),
        'foundation-identity-digest',
    )
    return True


# ---------------------------------------------------------------------------
# 2. lineage_v1
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CanonicalLineage:
    business_application: Ref
    client_application: Ref
    tenant: Ref
    principal: Ref


def validate_canonical_lineage(lineage: CanonicalLineage) -> CanonicalLineage:
    _require(type(lineage) is CanonicalLineage, 'foundation-lineage-type')
    for part in (
        lineage.business_application,
        lineage.client_application,
        lineage.tenant,
        lineage.principal,
    ):
        validate_typed_ref(part, expected_owner=LINEAGE_OWNER, reason='foundation-lineage-ref')
    ids = (
        lineage.business_application.identity,
        lineage.client_application.identity,
        lineage.tenant.identity,
        lineage.principal.identity,
    )
    _require(len(set(ids)) == 4, 'foundation-lineage-distinct-identities')
    return lineage


@dataclass(frozen=True)
class ClientConsumerBinding:
    reference: Ref
    lineage: CanonicalLineage
    surface_id: str
    surface_version: str
    contract_revision_ref: Ref
    authorized_scope_ref: Ref
    valid_from: int
    expires_at: int
    fact_writer_created: bool = field(default=False, init=False)
    owner_authority_transferred: bool = field(default=False, init=False)
    contract_issued: bool = field(default=False, init=False)


def build_consumer_binding(
    *,
    binding_identity: str,
    lineage: CanonicalLineage,
    surface_id: str,
    surface_version: str,
    contract_revision_ref: Ref,
    authorized_scope_ref: Ref,
    valid_from: int,
    expires_at: int,
) -> ClientConsumerBinding:
    _require(_no_wildcard_token(binding_identity), 'foundation-binding-identity')
    validate_canonical_lineage(lineage)
    _require(type(surface_id) is str and surface_id in APPLICATION_FACING_SURFACE_SET, 'foundation-binding-surface')
    _require(_no_wildcard_token(surface_version), 'foundation-binding-surface-version')
    validate_typed_ref(contract_revision_ref, expected_owner=CONTRACT_OWNER, reason='foundation-binding-contract-ref')
    validate_typed_ref(authorized_scope_ref, reason='foundation-binding-scope-ref')
    _require(_window(valid_from, expires_at), 'foundation-binding-window')
    return seal_foundation_record(ClientConsumerBinding(
        reference=Ref(LINEAGE_OWNER, binding_identity, '1', 'sha256:' + ('0' * 64)),
        lineage=lineage,
        surface_id=surface_id,
        surface_version=surface_version,
        contract_revision_ref=contract_revision_ref,
        authorized_scope_ref=authorized_scope_ref,
        valid_from=valid_from,
        expires_at=expires_at,
    ))


def verify_consumer_binding(binding: ClientConsumerBinding) -> bool:
    _require(type(binding) is ClientConsumerBinding, 'foundation-binding-type')
    validate_typed_ref(binding.reference, expected_owner=LINEAGE_OWNER, reason='foundation-binding-ref')
    validate_canonical_lineage(binding.lineage)
    _require(
        type(binding.surface_id) is str and binding.surface_id in APPLICATION_FACING_SURFACE_SET,
        'foundation-binding-surface',
    )
    _require(_no_wildcard_token(binding.surface_version), 'foundation-binding-surface-version')
    validate_typed_ref(
        binding.contract_revision_ref, expected_owner=CONTRACT_OWNER, reason='foundation-binding-contract-ref',
    )
    validate_typed_ref(binding.authorized_scope_ref, reason='foundation-binding-scope-ref')
    _require(_window(binding.valid_from, binding.expires_at), 'foundation-binding-window')
    _require(
        binding.fact_writer_created is False
        and binding.owner_authority_transferred is False
        and binding.contract_issued is False,
        'foundation-binding-negative-flags',
    )
    _require(binding.reference.digest == record_content_digest(binding), 'foundation-binding-digest')
    return True


def verify_lineage_isolation(binding_a: ClientConsumerBinding, binding_b: ClientConsumerBinding) -> bool:
    """Verify two consumer bindings form strictly disjoint Client/Tenant/Principal isolation boundaries."""
    verify_consumer_binding(binding_a)
    verify_consumer_binding(binding_b)
    _require(binding_a.reference.identity != binding_b.reference.identity, 'foundation-isolation-same-binding')
    _require(
        binding_a.lineage.client_application.identity != binding_b.lineage.client_application.identity,
        'foundation-isolation-shared-client',
    )
    _require(
        binding_a.lineage.tenant.identity != binding_b.lineage.tenant.identity,
        'foundation-isolation-shared-tenant',
    )
    _require(
        binding_a.lineage.principal.identity != binding_b.lineage.principal.identity,
        'foundation-isolation-shared-principal',
    )
    return True


# ---------------------------------------------------------------------------
# 3. surface_v1
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SurfaceDeclaration:
    surface_id: str
    classification: str
    surface_version: str
    deprecation_window_days: int
    require_all_consumers_migrated: bool
    public_extension_targets: tuple
    content_digest: str = ''
    fact_writer_created: bool = field(default=False, init=False)
    contract_issued: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)
    production_ready: bool = field(default=False, init=False)


def build_surface_declaration(
    *,
    surface_id: str,
    classification: str,
    surface_version: str,
    deprecation_window_days: int = MIN_DEPRECATION_WINDOW_DAYS,
    require_all_consumers_migrated: bool = True,
    public_extension_targets: tuple = (),
) -> SurfaceDeclaration:
    decl = seal_foundation_record(SurfaceDeclaration(
        surface_id=surface_id,
        classification=classification,
        surface_version=surface_version,
        deprecation_window_days=deprecation_window_days,
        require_all_consumers_migrated=require_all_consumers_migrated,
        public_extension_targets=public_extension_targets,
    ))
    validate_surface_declaration(decl)
    return decl


def validate_surface_declaration(decl: SurfaceDeclaration) -> bool:
    _require(type(decl) is SurfaceDeclaration, 'foundation-surface-type')
    _require(type(decl.classification) is str and decl.classification in SURFACE_CLASSIFICATIONS,
             'foundation-surface-classification')
    _require(_no_wildcard_token(decl.surface_id), 'foundation-surface-id')
    _require(_no_wildcard_token(decl.surface_version), 'foundation-surface-version')
    _require(type(decl.public_extension_targets) is tuple, 'foundation-surface-targets-type')
    _require(
        decl.fact_writer_created is False
        and decl.contract_issued is False
        and decl.gate_passed is False
        and decl.production_ready is False,
        'foundation-surface-negative-flags',
    )
    # r36 C1 policy rules
    if decl.classification == 'public_extension_stable':
        _require(decl.surface_id not in APPLICATION_FACING_SURFACE_SET, 'foundation-surface-reserved-a-surface')
        _require(len(decl.public_extension_targets) == 0, 'foundation-surface-nonzero-public-extension')
        _require(
            _strict_int(decl.deprecation_window_days) and decl.deprecation_window_days >= 0
            and type(decl.require_all_consumers_migrated) is bool,
            'foundation-surface-public-extension-policy',
        )
    elif decl.classification == 'experimental':
        raise ValueError('foundation-surface-experimental-not-selected')
    elif decl.classification == 'adapter_private':
        raise ValueError('foundation-surface-adapter-private-not-normative')
    elif decl.classification == 'application_facing_stable':
        _require(decl.surface_id in APPLICATION_FACING_SURFACE_SET, 'foundation-surface-unknown-a-surface')
        _require(
            _strict_int(decl.deprecation_window_days)
            and decl.deprecation_window_days >= MIN_DEPRECATION_WINDOW_DAYS,
            'foundation-surface-deprecation-window',
        )
        _require(decl.require_all_consumers_migrated is True, 'foundation-surface-consumer-migration-required')
        _require(len(decl.public_extension_targets) == 0, 'foundation-surface-unexpected-public-targets')
    else:
        _require(decl.surface_id not in APPLICATION_FACING_SURFACE_SET, 'foundation-surface-reserved-a-surface')
        _require(
            _strict_int(decl.deprecation_window_days) and decl.deprecation_window_days >= 0
            and type(decl.require_all_consumers_migrated) is bool
            and len(decl.public_extension_targets) == 0,
            'foundation-surface-internal-policy',
        )
    _require(
        type(decl.content_digest) is str and decl.content_digest == record_content_digest(decl),
        'foundation-surface-digest',
    )
    return True


# ---------------------------------------------------------------------------
# 4. applicability_v1
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ApplicabilityEnvelope:
    blueprint_revision_ref: Ref
    contract_revision_ref: Ref
    surface: SurfaceDeclaration
    required_owner: str
    valid_from: int
    expires_at: int
    content_digest: str = ''
    fact_writer_created: bool = field(default=False, init=False)


@dataclass(frozen=True)
class ApplicabilityResult:
    state: str
    reason: str
    surface_id: str
    evaluated_at: int
    envelope_digest: str
    binding_ref: Optional[Ref]
    fact_writer_created: bool = field(default=False, init=False)
    contract_issued: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)


def build_applicability_envelope(
    *,
    blueprint_revision_ref: Ref,
    contract_revision_ref: Ref,
    surface: SurfaceDeclaration,
    required_owner: str,
    valid_from: int,
    expires_at: int,
) -> ApplicabilityEnvelope:
    validate_typed_ref(blueprint_revision_ref, expected_owner=BLUEPRINT_OWNER, reason='foundation-app-blueprint-ref')
    validate_typed_ref(contract_revision_ref, expected_owner=CONTRACT_OWNER, reason='foundation-app-contract-ref')
    validate_surface_declaration(surface)
    _require(_owner_label(required_owner), 'foundation-app-owner')
    _require(_window(valid_from, expires_at), 'foundation-app-window')
    return seal_foundation_record(ApplicabilityEnvelope(
        blueprint_revision_ref=blueprint_revision_ref,
        contract_revision_ref=contract_revision_ref,
        surface=surface,
        required_owner=required_owner,
        valid_from=valid_from,
        expires_at=expires_at,
    ))


def verify_applicability_envelope(envelope: ApplicabilityEnvelope) -> bool:
    _require(type(envelope) is ApplicabilityEnvelope, 'foundation-app-type')
    validate_typed_ref(
        envelope.blueprint_revision_ref, expected_owner=BLUEPRINT_OWNER, reason='foundation-app-blueprint-ref',
    )
    validate_typed_ref(
        envelope.contract_revision_ref, expected_owner=CONTRACT_OWNER, reason='foundation-app-contract-ref',
    )
    validate_surface_declaration(envelope.surface)
    _require(_owner_label(envelope.required_owner), 'foundation-app-owner')
    _require(_window(envelope.valid_from, envelope.expires_at), 'foundation-app-window')
    _require(envelope.fact_writer_created is False, 'foundation-app-negative-flags')
    _require(
        type(envelope.content_digest) is str and envelope.content_digest == record_content_digest(envelope),
        'foundation-app-digest',
    )
    return True


def evaluate_applicability(
    envelope: ApplicabilityEnvelope,
    *,
    binding: Optional[ClientConsumerBinding],
    now: int,
) -> ApplicabilityResult:
    """Evaluate applicability with closed three-state outcome (applicable / not_applicable / unresolved)."""
    verify_applicability_envelope(envelope)
    _require(_strict_tick(now), 'foundation-app-now')
    if binding is None:
        return ApplicabilityResult(
            state='unresolved',
            reason='binding-missing',
            surface_id=envelope.surface.surface_id,
            evaluated_at=now,
            envelope_digest=envelope.content_digest,
            binding_ref=None,
        )
    verify_consumer_binding(binding)
    if envelope.surface.classification != 'application_facing_stable':
        return ApplicabilityResult(
            state='not_applicable',
            reason='surface-not-application-facing-stable',
            surface_id=envelope.surface.surface_id,
            evaluated_at=now,
            envelope_digest=envelope.content_digest,
            binding_ref=binding.reference,
        )
    if binding.contract_revision_ref != envelope.contract_revision_ref:
        return ApplicabilityResult(
            state='not_applicable',
            reason='contract-revision-mismatch',
            surface_id=envelope.surface.surface_id,
            evaluated_at=now,
            envelope_digest=envelope.content_digest,
            binding_ref=binding.reference,
        )
    if (
        binding.surface_id != envelope.surface.surface_id
        or binding.surface_version != envelope.surface.surface_version
    ):
        return ApplicabilityResult(
            state='not_applicable',
            reason='surface-mismatch',
            surface_id=envelope.surface.surface_id,
            evaluated_at=now,
            envelope_digest=envelope.content_digest,
            binding_ref=binding.reference,
        )
    if not (envelope.valid_from <= now < envelope.expires_at):
        return ApplicabilityResult(
            state='not_applicable',
            reason='envelope-window-inactive',
            surface_id=envelope.surface.surface_id,
            evaluated_at=now,
            envelope_digest=envelope.content_digest,
            binding_ref=binding.reference,
        )
    if not (binding.valid_from <= now < binding.expires_at):
        return ApplicabilityResult(
            state='not_applicable',
            reason='binding-window-inactive',
            surface_id=envelope.surface.surface_id,
            evaluated_at=now,
            envelope_digest=envelope.content_digest,
            binding_ref=binding.reference,
        )
    return ApplicabilityResult(
        state='applicable',
        reason='verified-applicable',
        surface_id=envelope.surface.surface_id,
        evaluated_at=now,
        envelope_digest=envelope.content_digest,
        binding_ref=binding.reference,
    )


# ---------------------------------------------------------------------------
# 5. composition_v1
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ComposedBoundaryPacket:
    packet_identity: str
    source_owner: str
    target_owner: str
    surface_id: str
    lineage: CanonicalLineage
    payload_ref: Ref
    proof_refs: tuple
    content_digest: str = ''
    fact_writer_created: bool = field(default=False, init=False)
    owner_authority_transferred: bool = field(default=False, init=False)
    adapter_private_promoted: bool = field(default=False, init=False)
    contract_issued: bool = field(default=False, init=False)
    gate_passed: bool = field(default=False, init=False)


def compose_boundary_packet(
    *,
    packet_identity: str,
    source_owner: str,
    target_owner: str,
    surface_id: str,
    lineage: CanonicalLineage,
    payload_ref: Ref,
    proof_refs: tuple,
) -> ComposedBoundaryPacket:
    """Create an explicit, self-sealed cross-owner boundary packet without merging authority."""
    _require(_no_wildcard_token(packet_identity), 'foundation-compose-identity')
    _require(_owner_label(source_owner) and _owner_label(target_owner), 'foundation-compose-owner')
    _require(source_owner != target_owner, 'foundation-compose-same-owner')
    _require('adapter_private' not in source_owner.lower() and 'adapter_private' not in target_owner.lower(),
             'foundation-compose-adapter-private')
    _require(type(surface_id) is str and surface_id in APPLICATION_FACING_SURFACE_SET, 'foundation-compose-surface')
    validate_canonical_lineage(lineage)
    validate_typed_ref(payload_ref, expected_owner=source_owner, reason='foundation-compose-payload-ref')
    _require(type(proof_refs) is tuple and len(proof_refs) >= 1, 'foundation-compose-proof-refs')
    for pr in proof_refs:
        validate_typed_ref(pr, reason='foundation-compose-proof-ref')
        _require('adapter_private' not in pr.owner.lower(), 'foundation-compose-adapter-private')
    _require(len(set(proof_refs)) == len(proof_refs), 'foundation-compose-duplicate-proof')
    return seal_foundation_record(ComposedBoundaryPacket(
        packet_identity=packet_identity,
        source_owner=source_owner,
        target_owner=target_owner,
        surface_id=surface_id,
        lineage=lineage,
        payload_ref=payload_ref,
        proof_refs=proof_refs,
    ))


def verify_boundary_packet(packet: ComposedBoundaryPacket, *, expected_target_owner: Optional[str] = None) -> bool:
    _require(type(packet) is ComposedBoundaryPacket, 'foundation-compose-type')
    _require(_no_wildcard_token(packet.packet_identity), 'foundation-compose-identity')
    _require(_owner_label(packet.source_owner) and _owner_label(packet.target_owner),
             'foundation-compose-owner')
    _require(packet.source_owner != packet.target_owner, 'foundation-compose-same-owner')
    if expected_target_owner is not None:
        _require(
            type(expected_target_owner) is str and packet.target_owner == expected_target_owner,
            'foundation-compose-target-mismatch',
        )
    _require(
        'adapter_private' not in packet.source_owner.lower()
        and 'adapter_private' not in packet.target_owner.lower(),
        'foundation-compose-adapter-private',
    )
    _require(
        type(packet.surface_id) is str and packet.surface_id in APPLICATION_FACING_SURFACE_SET,
        'foundation-compose-surface',
    )
    validate_canonical_lineage(packet.lineage)
    validate_typed_ref(packet.payload_ref, expected_owner=packet.source_owner, reason='foundation-compose-payload-ref')
    _require(type(packet.proof_refs) is tuple and len(packet.proof_refs) >= 1, 'foundation-compose-proof-refs')
    for pr in packet.proof_refs:
        validate_typed_ref(pr, reason='foundation-compose-proof-ref')
        _require('adapter_private' not in pr.owner.lower(), 'foundation-compose-adapter-private')
    _require(len(set(packet.proof_refs)) == len(packet.proof_refs), 'foundation-compose-duplicate-proof')
    _require(
        packet.fact_writer_created is False
        and packet.owner_authority_transferred is False
        and packet.adapter_private_promoted is False
        and packet.contract_issued is False
        and packet.gate_passed is False,
        'foundation-compose-negative-flags',
    )
    _require(
        type(packet.content_digest) is str and packet.content_digest == record_content_digest(packet),
        'foundation-compose-digest',
    )
    return True
