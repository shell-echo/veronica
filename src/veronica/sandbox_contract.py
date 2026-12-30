"""Neutral Sandbox Capability Contract, Four-Layer Identity Model, Admission Matrix & HITL Mapping.

Architecture authority:
  Blueprint (r36 BP02/BP03/BP04/BP06/BP05) -> Contract -> Application -> Module.

Zero mandatory external dependencies (Python 3.14+ stdlib only).
Honesty boundary:
  - r36 Kernel-v1 public extension target set remains empty (zero members).
  - Profile aliases (e.g. `exec`, `files`, `web_preview`) are presentation aliases only;
    governed decisions consume immutable `CapabilityPortProfileRef` and `CapabilityScopeRef`.
  - This module establishes application-layer neutral ports and deterministic invariants;
    it does NOT constitute formal BP02/BP05 freeze or production qualification approval.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any, Dict, FrozenSet, Iterable, List, Mapping, Optional, Protocol, Sequence, Tuple, runtime_checkable
import unicodedata


# ── Exact BP02 Capability Port/Profile Identity ─────────────────────────────

VALID_CLASSIFICATIONS: FrozenSet[str] = frozenset((
    'internal',
    'experimental',
    'remove',
    'defer',
    'target_public_candidate',
))

VALID_EXECUTION_GUARANTEES: FrozenSet[str] = frozenset((
    'single_dispatch_attempt',
    'reconcilable_exec',
    'durable_dedup_exec',
))

VALID_CONNECTION_STATES: FrozenSet[str] = frozenset((
    'draft',
    'active',
    'draining',
    'disabled',
    'archived',
))

VALID_HEALTH_STATES: FrozenSet[str] = frozenset((
    'healthy',
    'unhealthy',
    'stale',
    'unknown',
))

VALID_CATALOG_ENTRY_STATES: FrozenSet[str] = frozenset((
    'discoverable',
    'dependencies_satisfied',
    'requires_config_or_approval',
    'temporarily_unavailable',
))

VALID_OPERATION_STATUSES: FrozenSet[str] = frozenset((
    'pending',
    'accepted',
    'running',
    'completed',
    'failed',
    'cancelled',
    'outcome_unknown',
))

VALID_BINDING_STATES: FrozenSet[str] = frozenset((
    'allocating',
    'active',
    'hibernating',
    'hibernated',
    'hydrating',
    'workspace_lost',
    'draining',
    'revoked',
))

VALID_BINDING_TRANSITIONS: Mapping[str, FrozenSet[str]] = {
    'allocating': frozenset(('active', 'workspace_lost', 'draining', 'revoked')),
    'active': frozenset(('hibernating', 'hibernated', 'workspace_lost', 'draining', 'revoked')),
    'hibernating': frozenset(('hibernated', 'active', 'workspace_lost', 'draining', 'revoked')),
    'hibernated': frozenset(('hydrating', 'workspace_lost', 'draining', 'revoked')),
    'hydrating': frozenset(('active', 'hibernated', 'workspace_lost', 'draining', 'revoked')),
    # `workspace_lost` and `revoked` NEVER transition via ordinary updates;
    # re-allocation requires explicit two-phase reset/rebind after verifying zero freezing ops/cleanup.
    'workspace_lost': frozenset(),
    'draining': frozenset(('revoked',)),
    'revoked': frozenset(),
}

UINT64_MAX: int = (1 << 64) - 1
_UINT64_CANONICAL_RE = re.compile(r'^(?:0|[1-9][0-9]{0,19})\Z')
_CAPABILITY_SLOT_ID_RE = re.compile(r'^[a-z](?:[a-z0-9-]{0,30}[a-z0-9])?\Z')


def format_uint64_text(value: int, *, error_code: str = 'sandbox-invalid-uint64') -> str:
    """Encode an unsigned 64-bit integer into canonical decimal text for lossless dual-DB storage."""
    if type(value) is not int or value < 0 or value > UINT64_MAX:
        raise ValueError(error_code)
    return str(value)


def parse_uint64_text(raw: Any, *, error_code: str = 'sandbox-invalid-uint64') -> int:
    """Strictly parse canonical decimal text or non-bool int into a bounded uint64 (rejects None/whitespace/bool)."""
    if type(raw) is int:
        if raw < 0 or raw > UINT64_MAX:
            raise ValueError(error_code)
        return raw
    if isinstance(raw, str):
        if not _UINT64_CANONICAL_RE.fullmatch(raw):
            raise ValueError(error_code)
        val = int(raw, 10)
        if val < 0 or val > UINT64_MAX:
            raise ValueError(error_code)
        return val
    raise ValueError(error_code)

VALID_CLEANUP_STATUSES: FrozenSet[str] = frozenset((
    'pending',
    'reconciling',
    'completed',
    'quarantined',
))

LOGICAL_WORKSPACE_ROOTS: Tuple[str, ...] = (
    'workspace:/',
    'uploads:/',
    'outputs:/',
)


@dataclass(frozen=True)
class CapabilityPortProfileRef:
    """Immutable BP02 compound identity for one exact PortRevision + Profile."""

    port_id: str
    port_revision: str
    profile: str

    @property
    def canonical_ref(self) -> str:
        return f'{self.port_id}@{self.port_revision}/{self.profile}'


@dataclass(frozen=True)
class CapabilityScopeRef:
    """Immutable BP00/BP02 scope identity binding ownership and visibility lineage."""

    scope_kind: str  # 'platform' | 'tenant' | 'principal' | 'session'
    tenant_id: str
    principal_id: str = ''
    session_id: str = ''

    @property
    def canonical_ref(self) -> str:
        parts = [self.scope_kind, self.tenant_id]
        if self.principal_id:
            parts.append(self.principal_id)
        if self.session_id:
            parts.append(self.session_id)
        return ':'.join(parts)


@dataclass(frozen=True)
class SandboxCapabilitySpec:
    """Governed metadata for a neutral sandbox capability profile."""

    alias: str
    ref: CapabilityPortProfileRef
    classification: str
    required_permissions: Tuple[str, ...]
    default_enabled: bool = True
    legacy_slot_aliases: Tuple[str, ...] = ()
    requires_base_workspace: bool = True


SANDBOX_CAPABILITY_CATALOG: Mapping[str, SandboxCapabilitySpec] = {
    'workspace': SandboxCapabilitySpec(
        alias='workspace',
        ref=CapabilityPortProfileRef('veronica.sandbox.workspace', '1.0.0', 'workspace-v1'),
        classification='internal',
        required_permissions=('sandbox:use',),
        default_enabled=True,
        legacy_slot_aliases=('coding', 'full'),
        requires_base_workspace=False,
    ),
    'exec': SandboxCapabilitySpec(
        alias='exec',
        ref=CapabilityPortProfileRef('veronica.sandbox.exec', '1.0.0', 'exec-v1'),
        classification='internal',
        required_permissions=('sandbox:use', 'sandbox:exec'),
        default_enabled=True,
        legacy_slot_aliases=('coding', 'office', 'full'),
    ),
    'files': SandboxCapabilitySpec(
        alias='files',
        ref=CapabilityPortProfileRef('veronica.sandbox.files', '1.0.0', 'files-v1'),
        classification='internal',
        required_permissions=('sandbox:use',),
        default_enabled=True,
        legacy_slot_aliases=('coding', 'full'),
    ),
    'code_interpreter': SandboxCapabilitySpec(
        alias='code_interpreter',
        ref=CapabilityPortProfileRef('veronica.sandbox.code_interpreter', '1.0.0', 'python-v1'),
        classification='internal',
        required_permissions=('sandbox:use', 'sandbox:exec'),
        default_enabled=True,
        legacy_slot_aliases=('coding', 'office', 'full'),
    ),
    'browser': SandboxCapabilitySpec(
        alias='browser',
        ref=CapabilityPortProfileRef('veronica.sandbox.browser', '1.0.0', 'browser-semantic-v1'),
        classification='internal',
        required_permissions=('sandbox:use', 'sandbox:exec'),
        default_enabled=True,
        legacy_slot_aliases=('full', 'browser'),
    ),
    'web_preview': SandboxCapabilitySpec(
        alias='web_preview',
        ref=CapabilityPortProfileRef('veronica.sandbox.web_preview', '1.0.0', 'web-preview-v1'),
        classification='experimental',
        required_permissions=('sandbox:web_preview:view',),
        default_enabled=False,
        legacy_slot_aliases=(),
    ),
    'observation': SandboxCapabilitySpec(
        alias='observation',
        ref=CapabilityPortProfileRef('veronica.sandbox.observation', '1.0.0', 'observation-v1'),
        classification='internal',
        required_permissions=('sandbox:observe',),
        default_enabled=True,
        legacy_slot_aliases=('full', 'desktop', 'browser'),
    ),
    'takeover': SandboxCapabilitySpec(
        alias='takeover',
        ref=CapabilityPortProfileRef('veronica.sandbox.takeover', '1.0.0', 'takeover-v1'),
        classification='internal',
        required_permissions=('sandbox:observe', 'sandbox:takeover'),
        default_enabled=True,
        legacy_slot_aliases=('full', 'desktop', 'browser'),
    ),
    'recording': SandboxCapabilitySpec(
        alias='recording',
        ref=CapabilityPortProfileRef('veronica.sandbox.recording', '1.0.0', 'recording-v1'),
        classification='internal',
        required_permissions=('sandbox:observe',),
        default_enabled=True,
        legacy_slot_aliases=('full', 'desktop'),
    ),
    'document_render': SandboxCapabilitySpec(
        alias='document_render',
        ref=CapabilityPortProfileRef('veronica.sandbox.document_render', '1.0.0', 'document-render-v1'),
        classification='internal',
        required_permissions=('sandbox:use', 'sandbox:exec'),
        default_enabled=True,
        legacy_slot_aliases=('office', 'coding', 'full'),
    ),
}

CANONICAL_REF_TO_ALIAS: Mapping[str, str] = {
    spec.ref.canonical_ref: alias for alias, spec in SANDBOX_CAPABILITY_CATALOG.items()
}


def resolve_capability_ref(alias_or_canonical: str) -> CapabilityPortProfileRef:
    """Resolve a display alias or canonical ref to an exact BP02 CapabilityPortProfileRef (fail-closed)."""
    if not isinstance(alias_or_canonical, str) or not alias_or_canonical.strip():
        raise ValueError('sandbox-unknown-capability-ref')
    key = alias_or_canonical.strip()
    if key in SANDBOX_CAPABILITY_CATALOG:
        return SANDBOX_CAPABILITY_CATALOG[key].ref
    if key in CANONICAL_REF_TO_ALIAS:
        return SANDBOX_CAPABILITY_CATALOG[CANONICAL_REF_TO_ALIAS[key]].ref
    raise ValueError(f'sandbox-unknown-capability-ref:{key}')


# ── Unified Slot -> Profile Entitlement Governance & Untrusted Descriptor Hygiene ──

BUILTIN_SLOT_BASE_PROFILES: Mapping[str, Tuple[str, ...]] = {
    'coding': ('workspace', 'exec'),
    'office': ('workspace', 'exec', 'document_render'),
    'browser': ('workspace', 'browser', 'observation'),
    'desktop': ('workspace', 'observation'),
    'full': ('workspace', 'exec', 'browser', 'observation'),
}

NON_EXEC_SANDBOX_SLOTS: FrozenSet[str] = frozenset(('browser', 'desktop'))
OBSERVABLE_SANDBOX_SLOTS: FrozenSet[str] = frozenset(('browser', 'desktop', 'full'))


def sanitize_untrusted_text(raw: Any, *, max_chars: int = 160) -> str:
    """Strip ASCII control and Unicode format/BiDi characters from untrusted external metadata."""
    if not isinstance(raw, str):
        return ''
    cleaned_chars: List[str] = []
    for ch in raw:
        code = ord(ch)
        if code < 32 or code == 127:
            if ch in ('\t', '\n', '\r'):
                cleaned_chars.append(' ')
            continue
        if unicodedata.category(ch) == 'Cf':
            continue
        cleaned_chars.append(ch)
    collapsed = ' '.join(''.join(cleaned_chars).split())
    return collapsed[:max(0, int(max_chars))]


class NormalizedCapabilityDescriptor(dict):
    """Trusted normalized capability descriptor (distinguished from raw untrusted provider dicts)."""


def normalize_capability_descriptor(raw: Any) -> Optional[NormalizedCapabilityDescriptor]:
    """Validate and bound a single untrusted provider capability descriptor (fail-closed)."""
    if not isinstance(raw, Mapping):
        return None
    raw_id = raw.get('id') if raw.get('id') is not None else raw.get('capability')
    if not isinstance(raw_id, str):
        return None
    cid = raw_id.strip()
    if not _CAPABILITY_SLOT_ID_RE.fullmatch(cid):
        return None

    # Strict bool check: absent defaults to True (legacy descriptors), non-bool fails closed.
    raw_enabled = raw.get('enabled', True)
    if type(raw_enabled) is not bool:
        return None
    enabled = raw_enabled

    adapter = sanitize_untrusted_text(raw.get('adapter'), max_chars=32)
    category = sanitize_untrusted_text(raw.get('category'), max_chars=32)
    description = sanitize_untrusted_text(raw.get('description'), max_chars=160)

    tags: List[str] = []
    raw_tags = raw.get('tags')
    if isinstance(raw_tags, (list, tuple)):
        for item in raw_tags:
            t = sanitize_untrusted_text(item, max_chars=32)
            if t and t not in tags:
                tags.append(t)
                if len(tags) >= 8:
                    break

    # P0-06 / P0-C: NEVER allow untrusted `required_profiles_declared=False` or
    # `required_profiles_invalid=False` to hide an actual `required_profiles` key!
    required_profiles: List[str] = []
    has_raw_req = 'required_profiles' in raw
    if has_raw_req:
        required_profiles_declared = True
        required_profiles_invalid = bool(raw.get('required_profiles_invalid') is True)
        if not required_profiles_invalid:
            raw_req = raw.get('required_profiles')
            if not isinstance(raw_req, (list, tuple)) or len(raw_req) == 0:
                required_profiles_invalid = True
            else:
                for p_item in raw_req:
                    if type(p_item) is not str or not p_item.strip():
                        required_profiles_invalid = True
                        break
                    try:
                        canon = resolve_capability_ref(p_item).canonical_ref
                    except ValueError:
                        required_profiles_invalid = True
                        break
                    if canon not in required_profiles:
                        required_profiles.append(canon)
                if required_profiles_invalid:
                    required_profiles = []
    elif raw.get('required_profiles_invalid') is True or raw.get('required_profiles_declared') is True:
        # Preserve invalid state across dict/JSON round-trips; also fail closed if a raw input claims
        # `required_profiles_declared=True` without supplying any `required_profiles` list.
        required_profiles_declared = True
        required_profiles_invalid = True
    else:
        required_profiles_declared = False
        required_profiles_invalid = False

    raw_idle = raw.get('idle_detach_ttl_seconds')
    idle_ttl: Optional[int] = None
    if type(raw_idle) is int and 0 <= raw_idle <= 86400 * 7:
        idle_ttl = raw_idle

    out: Dict[str, Any] = {
        'id': cid,
        'enabled': enabled,
        'adapter': adapter,
        'category': category,
        'description': description,
        'tags': tags,
        'required_profiles_declared': required_profiles_declared,
        'required_profiles_invalid': required_profiles_invalid,
    }
    if required_profiles_declared and not required_profiles_invalid:
        out['required_profiles'] = tuple(required_profiles)
    if idle_ttl is not None:
        out['idle_detach_ttl_seconds'] = idle_ttl
    obs_feats = raw.get('observation_features')
    if isinstance(obs_feats, Mapping):
        out['observation_features'] = dict(obs_feats)
    return NormalizedCapabilityDescriptor(out)


def normalize_capability_catalog(raw_items: Iterable[Any]) -> Tuple[List[NormalizedCapabilityDescriptor], Tuple[str, ...]]:
    """Normalize a provider capability list, failing closed on malformed or conflicting duplicate IDs (idempotent)."""
    by_id: Dict[str, NormalizedCapabilityDescriptor] = {}
    conflicted: set[str] = set()
    for item in raw_items:
        norm = normalize_capability_descriptor(item)
        if norm is None:
            # P0-06 / P0-C: NEVER silently drop a malformed descriptor with a valid slot ID
            # (e.g., `enabled="false"` on builtin `coding`) — taint the ID in `conflicted`!
            if isinstance(item, Mapping):
                raw_id = item.get('id') if item.get('id') is not None else item.get('capability')
                if isinstance(raw_id, str):
                    bad_cid = raw_id.strip()
                    if _CAPABILITY_SLOT_ID_RE.fullmatch(bad_cid):
                        by_id.pop(bad_cid, None)
                        conflicted.add(bad_cid)
            continue
        cid = norm['id']
        if cid in conflicted:
            continue
        existing = by_id.get(cid)
        if existing is None:
            by_id[cid] = norm
            continue
        sig_existing = (
            existing['enabled'],
            existing['adapter'],
            existing.get('required_profiles', ()),
            existing['required_profiles_declared'],
            existing['required_profiles_invalid'],
        )
        sig_new = (
            norm['enabled'],
            norm['adapter'],
            norm.get('required_profiles', ()),
            norm['required_profiles_declared'],
            norm['required_profiles_invalid'],
        )
        if sig_existing != sig_new:
            by_id.pop(cid, None)
            conflicted.add(cid)
    sorted_caps = [by_id[k] for k in sorted(by_id.keys())]
    return sorted_caps, tuple(sorted(conflicted))


def resolve_slot_required_profiles(
    slot_id: str,
    *,
    access_mode: Optional[str] = None,
    operation_kind: Optional[str] = None,
    descriptor: Optional[Mapping[str, Any]] = None,
    trusted_slot_profiles: Optional[Mapping[str, Sequence[str]]] = None,
    enforced: bool = True,
) -> Tuple[str, ...]:
    """Compute exact canonical BP02 profile refs required to authorize a slot + operation (fail-closed)."""
    if not isinstance(slot_id, str) or not _CAPABILITY_SLOT_ID_RE.fullmatch(slot_id.strip()):
        raise ValueError('sandbox-invalid-capability-id')
    cap = slot_id.strip()

    # Reject malformed or disabled descriptor declarations even when unenforced.
    desc_profiles: List[str] = []
    if descriptor is not None:
        norm_desc: Optional[NormalizedCapabilityDescriptor] = (
            descriptor
            if isinstance(descriptor, NormalizedCapabilityDescriptor)
            else normalize_capability_descriptor(descriptor)
        )
        if norm_desc is None:
            raise PermissionError(f'capability-entitlement-denied:invalid_slot_descriptor:{cap}')
        if norm_desc.get('enabled') is not True:
            raise PermissionError(f'capability-entitlement-denied:slot_disabled:{cap}')
        if norm_desc.get('required_profiles_invalid') is True:
            raise PermissionError(f'capability-entitlement-denied:invalid_slot_descriptor:{cap}')
        if 'required_profiles' in norm_desc:
            raw_dp = norm_desc.get('required_profiles')
            if isinstance(raw_dp, (list, tuple)) and len(raw_dp) > 0:
                for item in raw_dp:
                    if type(item) is not str:
                        raise PermissionError(f'capability-entitlement-denied:invalid_slot_descriptor:{cap}')
                    try:
                        canon = resolve_capability_ref(item).canonical_ref
                    except ValueError as exc:
                        raise PermissionError(f'capability-entitlement-denied:invalid_slot_descriptor:{cap}') from exc
                    if canon not in desc_profiles:
                        desc_profiles.append(canon)
            else:
                raise PermissionError(f'capability-entitlement-denied:invalid_slot_descriptor:{cap}')

    required: List[str] = []

    def _add(alias_or_canon: str) -> None:
        canon = resolve_capability_ref(alias_or_canon).canonical_ref
        if canon not in required:
            required.append(canon)

    if cap in BUILTIN_SLOT_BASE_PROFILES:
        # Independent `files` contract: file transport on `coding` requires `workspace + files`,
        # NOT arbitrary shell `exec` entitlement.
        if operation_kind == 'files' and cap == 'coding':
            _add('workspace')
            _add('files')
        else:
            for base_alias in BUILTIN_SLOT_BASE_PROFILES[cap]:
                _add(base_alias)
        # Provider metadata may only ADD valid known profiles, never weaken builtin floors.
        for dp in desc_profiles:
            _add(dp)
    else:
        # Third-party custom slot: NEVER infer from `adapter=exec/web/gui` and NEVER trust raw
        # provider self-declaration to authorize unregistered slots under enforced policies!
        trusted_entry = (trusted_slot_profiles or {}).get(cap)
        if trusted_entry is not None:
            if not isinstance(trusted_entry, (list, tuple)) or len(trusted_entry) == 0:
                raise PermissionError(f'capability-entitlement-denied:invalid_trusted_slot:{cap}')
            _add('workspace')
            for t_prof in trusted_entry:
                try:
                    _add(str(t_prof))
                except ValueError as exc:
                    raise PermissionError(f'capability-entitlement-denied:invalid_trusted_slot:{cap}') from exc
            for dp in desc_profiles:
                _add(dp)
        elif enforced:
            raise PermissionError(f'capability-entitlement-denied:unregistered_custom_slot:{cap}')
        else:
            _add('workspace')
            for dp in desc_profiles:
                _add(dp)

    # Operation & access_mode additions (always additive)
    if operation_kind == 'exec':
        _add('exec')
    elif operation_kind == 'code_interpreter':
        _add('code_interpreter')
    elif operation_kind == 'files':
        _add('files')
    elif operation_kind == 'recording':
        _add('recording')
    elif operation_kind == 'observation':
        _add('observation')

    if access_mode == 'control':
        _add('observation')
        _add('takeover')
    elif access_mode == 'view' and (cap in OBSERVABLE_SANDBOX_SLOTS or operation_kind == 'observation'):
        _add('observation')

    return tuple(required)


# ── Four-Layer Domain Identity Records ──────────────────────────────────────

@dataclass(frozen=True)
class LogicalWorkspaceRef:
    tenant_id: str
    session_id: str
    principal_id: str


@dataclass(frozen=True)
class ExecutionBindingRecord:
    binding_id: str
    tenant_id: str
    session_id: str
    connection_id: str
    connection_revision: int
    provider_adapter_kind: str  # 'legacy_composable' | 'shell_echo_provider' | 'neutral_http'
    approved_profile_refs: Tuple[str, ...]
    network_policy_ref: str
    guarantee_tier: str
    endpoint_fencing_proven: bool
    state: str  # VALID_BINDING_STATES
    allocation_gen: int
    fencing_token: int
    remote_workspace_id: str = ''
    last_activity_at: float = 0.0
    remote_generation: int = 0
    hibernation_gen: int = 0
    state_version: int = 1
    lifecycle_op_id: str = ''
    lifecycle_op_expires_at: float = 0.0
    created_at: float = 0.0
    updated_at: float = 0.0


@dataclass(frozen=True)
class ProtectedResourceHandleRecord:
    handle_id: str  # Veronica-owned opaque local handle (sbh_...)
    tenant_id: str
    session_id: str
    provider_id: str
    binding_rev: int
    allocation_gen: int
    resource_kind: str  # 'workspace' | 'lease' | 'connection' | 'recording' | 'grant' | 'web_preview'
    remote_id: str
    state: str = 'active'
    created_at: float = 0.0


@dataclass(frozen=True)
class OperationIntentRecord:
    operation_id: str
    request_ref: str
    tenant_id: str
    session_id: str
    binding_id: str
    allocation_gen: int
    fencing_token: int
    operation_kind: str
    args_digest: str
    status: str  # VALID_OPERATION_STATUSES
    remote_operation_id: str = ''
    result_json: str = ''
    error_code: str = ''
    created_at: float = 0.0
    updated_at: float = 0.0


@dataclass(frozen=True)
class CleanupObligationRecord:
    obligation_id: str
    tenant_id: str
    session_id: str
    binding_id: str
    allocation_gen: int
    cleanup_binding_id: str
    authorization_ref: str
    resource_handles: Tuple[str, ...]
    status: str  # VALID_CLEANUP_STATUSES
    attempts: int = 0
    last_error: str = ''
    bp03_binding_auth_ref: str = ''
    bp03_effect_auth_ref: str = ''
    bp04_admission_ref: str = ''
    provider_id: str = ''
    connection_revision: int = 0
    endpoint_origin: str = ''
    executor_identity: str = ''
    remote_workspace_id: str = ''
    remote_generation: int = 0
    fencing_token: int = 0
    created_at: float = 0.0
    updated_at: float = 0.0


# ── Reliability Guarantee x Endpoint Fencing Admission Matrix (DR-05/06/07) ─

@dataclass(frozen=True)
class SandboxAdmissionEvaluation:
    guarantee_tier: str
    endpoint_fencing_proven: bool
    business_execution_allowed: bool
    qualification_level: str  # 'offline_evaluation_only' | 'restricted_execution' | 'ha_production_candidate' | 'denied'
    reason: str


def evaluate_sandbox_admission(
    *,
    guarantee_tier: str,
    endpoint_fencing_proven: bool,
    formal_admitted: bool = False,
    tenant_explicit_grant: bool = False,
    adapter_kind: str = 'neutral_http',
) -> SandboxAdmissionEvaluation:
    """Enforce DR-05, DR-06, DR-07 and DR-03 strictly fail-closed."""
    if guarantee_tier not in VALID_EXECUTION_GUARANTEES:
        return SandboxAdmissionEvaluation(
            guarantee_tier=str(guarantee_tier),
            endpoint_fencing_proven=False,
            business_execution_allowed=False,
            qualification_level='denied',
            reason='sandbox-invalid-guarantee-tier',
        )
    if type(endpoint_fencing_proven) is not bool:
        return SandboxAdmissionEvaluation(
            guarantee_tier=guarantee_tier,
            endpoint_fencing_proven=False,
            business_execution_allowed=False,
            qualification_level='denied',
            reason='sandbox-invalid-fencing-flag',
        )
    # DR-03: Legacy composable is permanently excluded from HA/production qualification.
    if adapter_kind == 'legacy_composable':
        return SandboxAdmissionEvaluation(
            guarantee_tier=guarantee_tier,
            endpoint_fencing_proven=False,
            business_execution_allowed=False,
            qualification_level='offline_evaluation_only',
            reason='legacy-composable-excluded-from-governed-ha',
        )
    # DR-06: Without proven endpoint fencing, governed business execution is unconditionally forbidden.
    if not endpoint_fencing_proven:
        return SandboxAdmissionEvaluation(
            guarantee_tier=guarantee_tier,
            endpoint_fencing_proven=False,
            business_execution_allowed=False,
            qualification_level='offline_evaluation_only',
            reason='endpoint-fencing-required-for-business-execution',
        )
    if not formal_admitted:
        return SandboxAdmissionEvaluation(
            guarantee_tier=guarantee_tier,
            endpoint_fencing_proven=True,
            business_execution_allowed=False,
            qualification_level='denied',
            reason='formal-admission-required',
        )
    # DR-07: durable_dedup_exec + proven endpoint fencing -> HA production candidate
    if guarantee_tier == 'durable_dedup_exec':
        return SandboxAdmissionEvaluation(
            guarantee_tier=guarantee_tier,
            endpoint_fencing_proven=True,
            business_execution_allowed=True,
            qualification_level='ha_production_candidate',
            reason='admitted-ha-production-candidate',
        )
    # DR-05: single_dispatch_attempt / reconcilable_exec + proven fencing -> restricted, default-closed
    if not tenant_explicit_grant:
        return SandboxAdmissionEvaluation(
            guarantee_tier=guarantee_tier,
            endpoint_fencing_proven=True,
            business_execution_allowed=False,
            qualification_level='denied',
            reason='tenant-explicit-grant-required-for-restricted-tier',
        )
    return SandboxAdmissionEvaluation(
        guarantee_tier=guarantee_tier,
        endpoint_fencing_proven=True,
        business_execution_allowed=True,
        qualification_level='restricted_execution',
        reason='admitted-restricted-execution',
    )


# ── Bounded UTF-8 Text Output Contract (DR-11) ──────────────────────────────

DEFAULT_INLINE_OUTPUT_MAX_BYTES = 64 * 1024


def truncate_utf8_bytes(text: str, max_bytes: int) -> Tuple[str, int, bool]:
    """Truncate `text` on a valid UTF-8 character boundary within `max_bytes`."""
    if not isinstance(text, str):
        raise ValueError('sandbox-output-must-be-string')
    limit = max(0, int(max_bytes))
    raw = text.encode('utf-8')
    if len(raw) <= limit:
        return text, len(raw), False
    cut = raw[:limit]
    while cut:
        try:
            decoded = cut.decode('utf-8')
            return decoded, len(cut), True
        except UnicodeDecodeError as exc:
            cut = cut[:exc.start]
    return '', 0, True


def normalize_bounded_exec_output(
    raw_result: Any,
    *,
    max_inline_bytes: int = DEFAULT_INLINE_OUTPUT_MAX_BYTES,
    source_truncated: bool = False,
    total_bytes: Optional[int] = None,
    require_complete_output: bool = False,
    has_shared_blob_store: bool = False,
    result_ref: Optional[str] = None,
) -> Dict[str, Any]:
    """Strictly validate and normalize command execution output per DR-11 and P0-6."""
    if not isinstance(raw_result, Mapping):
        return {
            'ok': False,
            'status': 'outcome_unknown',
            'error': 'sandbox-exec-invalid-result',
            'exit_code': None,
            'stdout': '',
            'stderr': '',
            'truncated': False,
            'source_truncated': bool(source_truncated),
            'output_complete': False,
            'retained_bytes': 0,
            'total_bytes': None,
            'result_ref': None,
        }
    raw_exit = raw_result.get('exit_code')
    if type(raw_exit) is not int:
        return {
            'ok': False,
            'status': 'outcome_unknown',
            'error': 'sandbox-exec-missing-or-invalid-exit-code',
            'exit_code': None,
            'stdout': '',
            'stderr': '',
            'truncated': False,
            'source_truncated': bool(source_truncated),
            'output_complete': False,
            'retained_bytes': 0,
            'total_bytes': None,
            'result_ref': None,
        }
    timed_out = raw_result.get('timed_out', False)
    if type(timed_out) is not bool:
        return {
            'ok': False,
            'status': 'outcome_unknown',
            'error': 'sandbox-exec-invalid-timed-out',
            'exit_code': raw_exit,
            'stdout': '',
            'stderr': '',
            'truncated': False,
            'source_truncated': bool(source_truncated),
            'output_complete': False,
            'retained_bytes': 0,
            'total_bytes': None,
            'result_ref': None,
        }
    raw_stdout = raw_result.get('stdout', '')
    raw_stderr = raw_result.get('stderr', '')
    if raw_stdout is None:
        raw_stdout = ''
    if raw_stderr is None:
        raw_stderr = ''
    if not isinstance(raw_stdout, str) or not isinstance(raw_stderr, str):
        return {
            'ok': False,
            'status': 'outcome_unknown',
            'error': 'sandbox-exec-invalid-output-type',
            'exit_code': raw_exit,
            'stdout': '',
            'stderr': '',
            'truncated': False,
            'source_truncated': bool(source_truncated),
            'output_complete': False,
            'retained_bytes': 0,
            'total_bytes': None,
            'result_ref': None,
        }

    # Reference-only OR completely omitted stdout/stderr keys are never complete empty output (P2-05)
    has_output_reference = any(
        bool(raw_result.get(k)) for k in ('stdout_reference', 'stderr_reference', 'output_reference')
    )
    both_outputs_omitted = ('stdout' not in raw_result) and ('stderr' not in raw_result)
    missing_inline_stdout = ('stdout' not in raw_result or raw_result.get('stdout') is None) and bool(
        raw_result.get('stdout_reference') or raw_result.get('output_reference')
    )
    missing_inline_stderr = ('stderr' not in raw_result or raw_result.get('stderr') is None) and bool(
        raw_result.get('stderr_reference') or raw_result.get('output_reference')
    )

    # Strictly honor caller's inline byte budget without widening
    budget = max(0, int(max_inline_bytes))
    stderr_budget = min(len(raw_stderr.encode('utf-8')), budget // 4) if budget > 0 else 0
    stdout_budget = max(0, budget - stderr_budget)
    stdout_clipped, stdout_bytes, stdout_cut = truncate_utf8_bytes(raw_stdout, stdout_budget)
    stderr_clipped, stderr_bytes, stderr_cut = truncate_utf8_bytes(raw_stderr, max(0, budget - stdout_bytes))
    local_truncated = bool(stdout_cut or stderr_cut)
    upstream_truncated = bool(
        source_truncated
        or raw_result.get('truncated', False)
        or both_outputs_omitted
        or missing_inline_stdout
        or missing_inline_stderr
        or (has_output_reference and not raw_stdout and not raw_stderr)
    )
    retained_bytes = stdout_bytes + stderr_bytes
    eff_total: Optional[int] = None
    if not upstream_truncated:
        eff_total = len(raw_stdout.encode('utf-8')) + len(raw_stderr.encode('utf-8'))
    elif isinstance(total_bytes, int) and not isinstance(total_bytes, bool) and total_bytes >= retained_bytes:
        eff_total = total_bytes

    output_complete = not local_truncated and not upstream_truncated
    # Multi-replica DR-10/DR-11: never issue a non-shared local result_ref when shared blob store is absent.
    safe_ref = result_ref if (has_shared_blob_store and isinstance(result_ref, str) and result_ref.strip()) else None

    if require_complete_output and not output_complete and safe_ref is None:
        return {
            'ok': False,
            'status': 'failed',
            'error': 'sandbox-complete-output-unavailable',
            'exit_code': raw_exit,
            'timed_out': timed_out,
            'stdout': stdout_clipped,
            'stderr': stderr_clipped,
            'truncated': local_truncated,
            'source_truncated': upstream_truncated,
            'output_complete': False,
            'retained_bytes': retained_bytes,
            'total_bytes': eff_total,
            'result_ref': None,
        }

    succeeded = (raw_exit == 0) and (not timed_out)
    return {
        'ok': succeeded,
        'status': 'completed' if succeeded else 'failed',
        'exit_code': raw_exit,
        'timed_out': timed_out,
        'stdout': stdout_clipped,
        'stderr': stderr_clipped,
        'truncated': local_truncated,
        'source_truncated': upstream_truncated,
        'output_complete': output_complete,
        'retained_bytes': retained_bytes,
        'total_bytes': eff_total,
        'result_ref': safe_ref,
    }


# ── Governed Operation Identity & HITL Compatibility Mapping (P1-08) ────────

@dataclass(frozen=True)
class GovernedOperationMapping:
    operation_id: str
    capability_alias: str
    side_effect_class: str  # 'read_only' | 'mutating' | 'high_risk_control'
    legacy_tool_names: Tuple[str, ...]
    default_hitl_required: bool
    required_permissions: Tuple[str, ...]


GOVERNED_SANDBOX_OPERATIONS: Mapping[str, GovernedOperationMapping] = {
    'sandbox.exec': GovernedOperationMapping(
        operation_id='sandbox.exec',
        capability_alias='exec',
        side_effect_class='mutating',
        legacy_tool_names=('sandbox_exec',),
        default_hitl_required=True,
        required_permissions=('sandbox:use', 'sandbox:exec'),
    ),
    'sandbox.code.execute': GovernedOperationMapping(
        operation_id='sandbox.code.execute',
        capability_alias='code_interpreter',
        side_effect_class='mutating',
        legacy_tool_names=('sandbox_python',),
        default_hitl_required=True,
        required_permissions=('sandbox:use', 'sandbox:exec'),
    ),
    'sandbox.files.list': GovernedOperationMapping(
        operation_id='sandbox.files.list',
        capability_alias='files',
        side_effect_class='read_only',
        legacy_tool_names=('sandbox_list_files',),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.files.read': GovernedOperationMapping(
        operation_id='sandbox.files.read',
        capability_alias='files',
        side_effect_class='read_only',
        legacy_tool_names=('sandbox_read_file', 'sandbox_glob', 'sandbox_grep'),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.files.write': GovernedOperationMapping(
        operation_id='sandbox.files.write',
        capability_alias='files',
        side_effect_class='mutating',
        legacy_tool_names=('sandbox_write_file',),
        default_hitl_required=True,
        required_permissions=('sandbox:use', 'sandbox:files:write'),
    ),
    'sandbox.files.replace': GovernedOperationMapping(
        operation_id='sandbox.files.replace',
        capability_alias='files',
        side_effect_class='mutating',
        legacy_tool_names=('sandbox_str_replace',),
        default_hitl_required=True,
        required_permissions=('sandbox:use', 'sandbox:files:write'),
    ),
    'sandbox.artifacts.present': GovernedOperationMapping(
        operation_id='sandbox.artifacts.present',
        capability_alias='files',
        side_effect_class='mutating',
        legacy_tool_names=('present_files',),
        default_hitl_required=True,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.artifacts.verify': GovernedOperationMapping(
        operation_id='sandbox.artifacts.verify',
        capability_alias='files',
        side_effect_class='read_only',
        legacy_tool_names=('sandbox_verify_artifact',),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.browser.open': GovernedOperationMapping(
        operation_id='sandbox.browser.open',
        capability_alias='browser',
        side_effect_class='mutating',
        legacy_tool_names=('sandbox_browser_open',),
        default_hitl_required=False,
        required_permissions=('sandbox:use', 'sandbox:exec'),
    ),
    'sandbox.browser.snapshot': GovernedOperationMapping(
        operation_id='sandbox.browser.snapshot',
        capability_alias='browser',
        side_effect_class='read_only',
        legacy_tool_names=('sandbox_browser_snapshot',),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.browser.action': GovernedOperationMapping(
        operation_id='sandbox.browser.action',
        capability_alias='browser',
        side_effect_class='mutating',
        legacy_tool_names=('sandbox_browser_action',),
        default_hitl_required=False,
        required_permissions=('sandbox:use', 'sandbox:exec'),
    ),
    'sandbox.capabilities.list': GovernedOperationMapping(
        operation_id='sandbox.capabilities.list',
        capability_alias='workspace',
        side_effect_class='read_only',
        legacy_tool_names=('sandbox_list_capabilities',),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.capability.attach': GovernedOperationMapping(
        operation_id='sandbox.capability.attach',
        capability_alias='workspace',
        side_effect_class='mutating',
        legacy_tool_names=('sandbox_ensure_capability',),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.capability.attach_control': GovernedOperationMapping(
        operation_id='sandbox.capability.attach_control',
        capability_alias='takeover',
        side_effect_class='high_risk_control',
        legacy_tool_names=(),
        default_hitl_required=True,
        required_permissions=('sandbox:use', 'sandbox:observe', 'sandbox:takeover'),
    ),
    'sandbox.capability.detach': GovernedOperationMapping(
        operation_id='sandbox.capability.detach',
        capability_alias='workspace',
        side_effect_class='mutating',
        legacy_tool_names=(),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.workspace.hibernate': GovernedOperationMapping(
        operation_id='sandbox.workspace.hibernate',
        capability_alias='workspace',
        side_effect_class='mutating',
        legacy_tool_names=(),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.workspace.hydrate': GovernedOperationMapping(
        operation_id='sandbox.workspace.hydrate',
        capability_alias='workspace',
        side_effect_class='mutating',
        legacy_tool_names=(),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.workspace.reset': GovernedOperationMapping(
        operation_id='sandbox.workspace.reset',
        capability_alias='workspace',
        side_effect_class='mutating',
        legacy_tool_names=(),
        default_hitl_required=False,
        required_permissions=('sandbox:use',),
    ),
    'sandbox.observe': GovernedOperationMapping(
        operation_id='sandbox.observe',
        capability_alias='observation',
        side_effect_class='read_only',
        legacy_tool_names=(),
        default_hitl_required=False,
        required_permissions=('sandbox:observe',),
    ),
    'sandbox.takeover': GovernedOperationMapping(
        operation_id='sandbox.takeover',
        capability_alias='takeover',
        side_effect_class='high_risk_control',
        legacy_tool_names=(),
        default_hitl_required=True,
        required_permissions=('sandbox:observe', 'sandbox:takeover'),
    ),
    'sandbox.web_preview.view': GovernedOperationMapping(
        operation_id='sandbox.web_preview.view',
        capability_alias='web_preview',
        side_effect_class='read_only',
        legacy_tool_names=(),
        default_hitl_required=False,
        required_permissions=('sandbox:web_preview:view',),
    ),
    'sandbox.web_preview.interact': GovernedOperationMapping(
        operation_id='sandbox.web_preview.interact',
        capability_alias='web_preview',
        side_effect_class='high_risk_control',
        legacy_tool_names=(),
        default_hitl_required=True,
        required_permissions=('sandbox:web_preview:view', 'sandbox:web_preview:interact'),
    ),
}

_LEGACY_TOOL_TO_OPERATION: Mapping[str, str] = {
    legacy: op_id
    for op_id, mapping in GOVERNED_SANDBOX_OPERATIONS.items()
    for legacy in mapping.legacy_tool_names
}


def resolve_operation_mapping(
    operation_or_tool_name: str,
    *,
    args: Optional[Mapping[str, Any]] = None,
) -> GovernedOperationMapping:
    """Resolve an operation ID or legacy tool name (with parameter-aware escalation) fail-closed."""
    if not isinstance(operation_or_tool_name, str) or not operation_or_tool_name.strip():
        raise ValueError('sandbox-unknown-operation')
    key = operation_or_tool_name.strip()
    if key in ('sandbox_ensure_capability', 'sandbox.capability.attach'):
        if isinstance(args, Mapping) and str(args.get('access_mode') or '').strip().lower() == 'control':
            return GOVERNED_SANDBOX_OPERATIONS['sandbox.capability.attach_control']
    if key in GOVERNED_SANDBOX_OPERATIONS:
        return GOVERNED_SANDBOX_OPERATIONS[key]
    if key in _LEGACY_TOOL_TO_OPERATION:
        return GOVERNED_SANDBOX_OPERATIONS[_LEGACY_TOOL_TO_OPERATION[key]]
    raise ValueError(f'sandbox-unknown-operation:{key}')


def requires_hitl_approval(
    operation_or_tool_name: str,
    *,
    args: Optional[Mapping[str, Any]] = None,
    additional_gated_names: Iterable[str] = (),
) -> bool:
    """Evaluate HITL approval additively across operation IDs and legacy names (fail-closed on unknown)."""
    mapping = resolve_operation_mapping(operation_or_tool_name, args=args)
    if mapping.default_hitl_required:
        return True
    extra = {x.strip() for x in additional_gated_names if isinstance(x, str) and x.strip()}
    if mapping.operation_id in extra:
        return True
    return any(name in extra for name in mapping.legacy_tool_names)


# ── Neutral Adapter & Storage Protocols ─────────────────────────────────────

@runtime_checkable
class NeutralSandboxWorkspacePort(Protocol):
    """Minimal mandatory port for any compliant external sandbox adapter."""

    def adapter_kind(self) -> str: ...
    def manifest(self) -> Dict[str, Any]: ...
    def create_workspace(
        self,
        *,
        allocation_id: str,
        idempotency_key: str,
        fencing_token: int,
        profiles: Sequence[str],
        network_policy_ref: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> Dict[str, Any]: ...
    def inspect_workspace(self, remote_workspace_id: str) -> Dict[str, Any]: ...
    def destroy_workspace(
        self,
        remote_workspace_id: str,
        *,
        expected_generation: int,
        fencing_token: int,
        operation_id: str,
        cleanup_binding_id: str,
        bp04_admission_ref: str = '',
        bp03_effect_auth_ref: str = '',
    ) -> Dict[str, Any]: ...


@runtime_checkable
class NeutralSandboxExecPort(Protocol):
    """Optional command execution port supporting sync/async, fencing, and reconciliation."""

    def submit_exec(
        self,
        remote_workspace_id: str,
        *,
        operation_id: str,
        attempt_id: str,
        idempotency_key: str,
        request_digest: str,
        expected_generation: int,
        fencing_token: int,
        command: str,
        cwd: Optional[str] = None,
        timeout_seconds: int = 30,
        max_output_bytes: int = DEFAULT_INLINE_OUTPUT_MAX_BYTES,
    ) -> Dict[str, Any]: ...
    def get_operation(self, remote_operation_id: str) -> Dict[str, Any]: ...
    def cancel_operation(
        self,
        remote_workspace_id: str,
        remote_operation_id: str,
        *,
        expected_generation: int,
        fencing_token: int,
    ) -> Dict[str, Any]: ...


@runtime_checkable
class NeutralSandboxCatalogPort(Protocol):
    """Optional read-only dynamic capability catalog port for neutral sandbox adapters."""

    def list_capabilities(self) -> List[Dict[str, Any]]: ...


@runtime_checkable
class NeutralSandboxCapabilityPort(Protocol):
    """Optional fenced dynamic capability mount/detach port for neutral sandbox adapters."""

    def attach_capability(
        self,
        remote_workspace_id: str,
        *,
        capability_profile_ref: str,
        operation_id: str,
        idempotency_key: str,
        expected_generation: int,
        fencing_token: int,
    ) -> Dict[str, Any]: ...

    def detach_capability(
        self,
        remote_workspace_id: str,
        *,
        capability_profile_ref: str,
        operation_id: str,
        idempotency_key: str,
        expected_generation: int,
        fencing_token: int,
    ) -> Dict[str, Any]: ...


@runtime_checkable
class NeutralSandboxLifecyclePort(Protocol):
    """Optional fenced workspace hibernation & hydration port for neutral sandbox adapters."""

    def hibernate_workspace(
        self,
        remote_workspace_id: str,
        *,
        operation_id: str,
        idempotency_key: str,
        expected_generation: int,
        fencing_token: int,
    ) -> Dict[str, Any]: ...

    def hydrate_workspace(
        self,
        remote_workspace_id: str,
        *,
        operation_id: str,
        idempotency_key: str,
        expected_hibernation_generation: int,
        fencing_token: int,
    ) -> Dict[str, Any]: ...

    def get_hibernation_status(self, remote_workspace_id: str) -> Dict[str, Any]: ...


@runtime_checkable
class NeutralSandboxCleanupReceiptPort(Protocol):
    """Optional read-only cleanup verification port returning effect-boundary deletion receipts."""

    def get_cleanup_receipt(
        self,
        remote_workspace_id: str,
        *,
        operation_id: str,
        expected_generation: int,
        cleanup_binding_id: str,
    ) -> Dict[str, Any]: ...


@runtime_checkable
class SecretRefPort(Protocol):
    """Server-side logical secret reference resolver (never accepts raw host paths from tenants)."""

    def resolve_secret(
        self,
        *,
        logical_secret_id: str,
        tenant_id: str,
        service_identity: str,
        purpose: str,
        auth_mode: str,
    ) -> str: ...


@runtime_checkable
class ProtectedBlobStorePort(Protocol):
    """Zero-mandatory-dependency abstraction for Stage 4 shared object storage (S3-compatible)."""

    def put_blob(
        self,
        *,
        tenant_id: str,
        blob_key: str,
        data: bytes,
        content_type: str,
    ) -> Dict[str, Any]: ...
    def get_blob(self, *, tenant_id: str, blob_key: str) -> Tuple[bytes, Dict[str, Any]]: ...
    def delete_blob(self, *, tenant_id: str, blob_key: str) -> bool: ...


# ── Stage 0 Machine-Readable Contract Gap Registry ──────────────────────────

STAGE0_CANDIDATE_CONTRACT_GAPS: Tuple[Dict[str, Any], ...] = (
    {
        'candidate': 'provider_v1 (CT10)',
        'candidate_blueprint_rev': 'r27',
        'target_blueprint_rev': 'r36',
        'gap_summary': 'In-memory reference oracle; needs r36 BP02 acyclic configuration basis alignment and durable SQLite/PG store.',
        'owner_stage': 'stage_2',
    },
    {
        'candidate': 'provider_lifecycle_v1 (CT40)',
        'candidate_blueprint_rev': 'r27',
        'target_blueprint_rev': 'r36',
        'gap_summary': 'Synthetic restricted-test oracle; formal activation Gate Contract remains unissued.',
        'owner_stage': 'stage_2',
    },
    {
        'candidate': 'workspace_allocation_v1',
        'candidate_blueprint_rev': 'r28',
        'target_blueprint_rev': 'r36',
        'gap_summary': 'Serial fixture oracle; must be backed by real SQLite/PG CAS and endpoint fencing enforcement.',
        'owner_stage': 'stage_2',
    },
    {
        'candidate': 'resource_lifecycle_v1 (CT33)',
        'candidate_blueprint_rev': 'r27',
        'target_blueprint_rev': 'r36',
        'gap_summary': 'In-memory lease/cleanup oracle; must integrate with durable CleanupObligation and BP04 dual BP03 cleanup authorization.',
        'owner_stage': 'stage_2',
    },
    {
        'candidate': 'cleanup_dispatch_v1 / cleanup_endpoint_v1',
        'candidate_blueprint_rev': 'r29',
        'target_blueprint_rev': 'r36',
        'gap_summary': 'Cleanup single-dispatch and endpoint watermark semantics; must map to real destroy endpoint verification.',
        'owner_stage': 'stage_2',
    },
    {
        'candidate': 'execution_recovery_v1 (CT64) / capability_completion_v1 (CT43)',
        'candidate_blueprint_rev': 'r27',
        'target_blueprint_rev': 'r36',
        'gap_summary': 'Separates BP04 dispatch facts, BP02 completion, and BP01 execution terminal state; runtime currently collapses transport responses directly.',
        'owner_stage': 'stage_2',
    },
    {
        'candidate': 'shell-echo/sandbox Provider API v1',
        'candidate_blueprint_rev': 'external-v1',
        'target_blueprint_rev': 'r36',
        'gap_summary': 'Uses argv[], mTLS+JWS, stdout_reference, and atomic exec+terminal bundle; adapter maps neutral ports without leaking vendor DTOs.',
        'owner_stage': 'stage_3',
    },
)
