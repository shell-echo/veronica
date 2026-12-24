"""Enterprise Multi-Tenant Capability Entitlement & Application Profile Contract.

Pure-stdlib domain model implementing strict default-deny capability governance and
four-layer monotonic narrowing:

    Eligible(tenant) =
        (SystemActive ∩ SystemEntitled)
        ∪ (TenantActive ∩ TenantCustomCeiling)

    Effective(tenant, app, principal) =
        Eligible(tenant)
        ∩ ApplicationCapabilityProfile(tenant, app)
        ∩ PrincipalRBAC(tenant, principal)
        ∩ CurrentRuntimeConstraints

Invariants:
- Strict default-deny: an unprovisioned tenant (`version == 0` / missing entitlement) has
  `sandbox_enabled=False`, `max_sandbox_connections=0`, `allow_tenant_custom_modules=False`,
  `allow_tenant_custom_skills=False`, `allow_tenant_custom_extensions=False`,
  and empty allowlists for sandbox profiles, backend skill packages, modules, UI skills,
  and UI extensions. There are no implicit allow-all wildcards.
- Strict monotonic narrowing: an Application Profile can ONLY select subsets of its tenant's
  entitlements and custom capability ceilings. Even if a platform admin later revokes a
  capability or custom ceiling from the tenant, `resolve_effective_capability_policy`
  immediately enforces the narrower ceiling at read and execution time.
- Dynamic tenant-owned capabilities (skills and declarative extensions) are ALWAYS strict
  default-deny and never inherit any non-enforced fallback path.
- Disabled or missing Application Profiles fail closed (`PermissionError`).

Zero third-party dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple

from veronica.sandbox_contract import SANDBOX_CAPABILITY_CATALOG, resolve_capability_ref

_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
_VALID_APP_STATES = frozenset(('active', 'disabled'))
MAX_SANDBOX_CONNECTIONS_CAP = 100
MAX_TENANT_CUSTOM_CAPABILITIES_CAP = 100
MAX_LIST_ITEMS = 256
MAX_TEXT_LEN = 256


def validate_policy_identifier(value: object, field: str) -> str:
    if not isinstance(value, str) or _SAFE_ID_RE.fullmatch(value) is None or '..' in value:
        raise ValueError(f'capability-policy-invalid-identifier:{field}')
    return value


def _normalize_id_tuple(values: object, field: str) -> Tuple[str, ...]:
    if values is None:
        return ()
    if not isinstance(values, (list, tuple, set, frozenset)):
        raise ValueError(f'capability-policy-invalid-list:{field}')
    seen: list[str] = []
    for item in values:
        v = validate_policy_identifier(item, field)
        if v not in seen:
            seen.append(v)
    if len(seen) > MAX_LIST_ITEMS:
        raise ValueError(f'capability-policy-list-too-large:{field}')
    return tuple(sorted(seen))


def _normalize_sandbox_profiles(values: object, field: str = 'allowed_sandbox_profiles') -> Tuple[str, ...]:
    if values is None:
        return ()
    if not isinstance(values, (list, tuple, set, frozenset)):
        raise ValueError(f'capability-policy-invalid-list:{field}')
    seen: list[str] = []
    for item in values:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f'capability-policy-invalid-profile:{field}')
        canonical = resolve_capability_ref(item).canonical_ref
        if canonical not in seen:
            seen.append(canonical)
    if len(seen) > len(SANDBOX_CAPABILITY_CATALOG):
        raise ValueError(f'capability-policy-list-too-large:{field}')
    return tuple(sorted(seen))


def _normalize_bool(value: object, field: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f'capability-policy-invalid-bool:{field}')
    return value


def _normalize_int(value: object, field: str, *, lo: int, hi: int) -> int:
    if type(value) is not int or not (lo <= value <= hi):
        raise ValueError(f'capability-policy-invalid-int:{field}')
    return value


def _normalize_text(value: object, field: str, *, allow_empty: bool = True) -> str:
    if value is None:
        if allow_empty:
            return ''
        raise ValueError(f'capability-policy-invalid-text:{field}')
    if not isinstance(value, str):
        raise ValueError(f'capability-policy-invalid-text:{field}')
    text = value.strip()
    if not allow_empty and not text:
        raise ValueError(f'capability-policy-empty-text:{field}')
    if len(text) > MAX_TEXT_LEN:
        raise ValueError(f'capability-policy-text-too-long:{field}')
    return text


@dataclass(frozen=True)
class TenantCapabilityEntitlement:
    """Explicit platform-granted capability entitlements for a single tenant (strict default-deny)."""

    tenant_id: str
    version: int = 0
    sandbox_enabled: bool = False
    allowed_sandbox_profiles: Tuple[str, ...] = ()
    max_sandbox_connections: int = 0
    allowed_skill_packages: Tuple[str, ...] = ()
    allowed_module_ids: Tuple[str, ...] = ()
    allow_tenant_custom_modules: bool = False
    allow_tenant_custom_skills: bool = False
    max_tenant_custom_skills: int = 0
    allow_tenant_custom_extensions: bool = False
    max_tenant_custom_extensions: int = 0
    allowed_ui_skills: Tuple[str, ...] = ()
    allowed_ui_extensions: Tuple[str, ...] = ()
    updated_by: str = ''
    updated_at: int = 0
    reason: str = ''

    def to_dict(self) -> Dict[str, Any]:
        return {
            'tenant_id': self.tenant_id,
            'version': self.version,
            'provisioned': self.version > 0,
            'sandbox_enabled': self.sandbox_enabled,
            'allowed_sandbox_profiles': list(self.allowed_sandbox_profiles),
            'max_sandbox_connections': self.max_sandbox_connections,
            'allowed_skill_packages': list(self.allowed_skill_packages),
            'allowed_module_ids': list(self.allowed_module_ids),
            'allow_tenant_custom_modules': self.allow_tenant_custom_modules,
            'allow_tenant_custom_skills': self.allow_tenant_custom_skills,
            'max_tenant_custom_skills': self.max_tenant_custom_skills,
            'allow_tenant_custom_extensions': self.allow_tenant_custom_extensions,
            'max_tenant_custom_extensions': self.max_tenant_custom_extensions,
            'allowed_ui_skills': list(self.allowed_ui_skills),
            'allowed_ui_extensions': list(self.allowed_ui_extensions),
            'updated_by': self.updated_by,
            'updated_at': self.updated_at,
            'reason': self.reason,
        }

    def policy_payload(self) -> Dict[str, Any]:
        return {
            'sandbox_enabled': self.sandbox_enabled,
            'allowed_sandbox_profiles': list(self.allowed_sandbox_profiles),
            'max_sandbox_connections': self.max_sandbox_connections,
            'allowed_skill_packages': list(self.allowed_skill_packages),
            'allowed_module_ids': list(self.allowed_module_ids),
            'allow_tenant_custom_modules': self.allow_tenant_custom_modules,
            'allow_tenant_custom_skills': self.allow_tenant_custom_skills,
            'max_tenant_custom_skills': self.max_tenant_custom_skills,
            'allow_tenant_custom_extensions': self.allow_tenant_custom_extensions,
            'max_tenant_custom_extensions': self.max_tenant_custom_extensions,
            'allowed_ui_skills': list(self.allowed_ui_skills),
            'allowed_ui_extensions': list(self.allowed_ui_extensions),
        }

    @classmethod
    def default_denied(cls, tenant_id: str) -> 'TenantCapabilityEntitlement':
        return cls(tenant_id=validate_policy_identifier(tenant_id, 'tenant_id'), version=0)

    @classmethod
    def from_payload(
        cls,
        tenant_id: str,
        payload: Mapping[str, Any],
        *,
        version: int = 0,
        updated_by: str = '',
        updated_at: int = 0,
        reason: str = '',
    ) -> 'TenantCapabilityEntitlement':
        if not isinstance(payload, Mapping):
            raise ValueError('capability-policy-invalid-payload')
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        sandbox_enabled = _normalize_bool(payload.get('sandbox_enabled', False), 'sandbox_enabled')
        allowed_profiles = _normalize_sandbox_profiles(
            payload.get('allowed_sandbox_profiles', ()),
            'allowed_sandbox_profiles',
        )
        raw_max_conn = payload.get('max_sandbox_connections', 0 if not sandbox_enabled else 1)
        max_conn = _normalize_int(
            raw_max_conn,
            'max_sandbox_connections',
            lo=0,
            hi=MAX_SANDBOX_CONNECTIONS_CAP,
        )
        if not sandbox_enabled:
            allowed_profiles = ()
            max_conn = 0
        allow_custom_skills = _normalize_bool(
            payload.get('allow_tenant_custom_skills', False),
            'allow_tenant_custom_skills',
        )
        raw_max_skills = payload.get('max_tenant_custom_skills', 0 if not allow_custom_skills else 20)
        max_custom_skills = _normalize_int(
            raw_max_skills,
            'max_tenant_custom_skills',
            lo=0,
            hi=MAX_TENANT_CUSTOM_CAPABILITIES_CAP,
        )
        if not allow_custom_skills:
            max_custom_skills = 0

        allow_custom_exts = _normalize_bool(
            payload.get('allow_tenant_custom_extensions', False),
            'allow_tenant_custom_extensions',
        )
        raw_max_exts = payload.get('max_tenant_custom_extensions', 0 if not allow_custom_exts else 20)
        max_custom_exts = _normalize_int(
            raw_max_exts,
            'max_tenant_custom_extensions',
            lo=0,
            hi=MAX_TENANT_CUSTOM_CAPABILITIES_CAP,
        )
        if not allow_custom_exts:
            max_custom_exts = 0
        return cls(
            tenant_id=tid,
            version=version,
            sandbox_enabled=sandbox_enabled,
            allowed_sandbox_profiles=allowed_profiles,
            max_sandbox_connections=max_conn,
            allowed_skill_packages=_normalize_id_tuple(
                payload.get('allowed_skill_packages', ()),
                'allowed_skill_packages',
            ),
            allowed_module_ids=_normalize_id_tuple(
                payload.get('allowed_module_ids', ()),
                'allowed_module_ids',
            ),
            allow_tenant_custom_modules=_normalize_bool(
                payload.get('allow_tenant_custom_modules', False),
                'allow_tenant_custom_modules',
            ),
            allow_tenant_custom_skills=allow_custom_skills,
            max_tenant_custom_skills=max_custom_skills,
            allow_tenant_custom_extensions=allow_custom_exts,
            max_tenant_custom_extensions=max_custom_exts,
            allowed_ui_skills=_normalize_id_tuple(
                payload.get('allowed_ui_skills', ()),
                'allowed_ui_skills',
            ),
            allowed_ui_extensions=_normalize_id_tuple(
                payload.get('allowed_ui_extensions', ()),
                'allowed_ui_extensions',
            ),
            updated_by=_normalize_text(updated_by, 'updated_by'),
            updated_at=int(updated_at),
            reason=_normalize_text(reason, 'reason'),
        )


@dataclass(frozen=True)
class ApplicationCapabilityProfile:
    """Tenant-scoped upper-layer application slice bounded strictly inside tenant entitlements."""

    tenant_id: str
    app_id: str
    version: int = 0
    state: str = 'active'
    display_name: str = ''
    description: str = ''
    default_sandbox_connection_id: Optional[str] = None
    allowed_sandbox_profiles: Tuple[str, ...] = ()
    allowed_module_ids: Tuple[str, ...] = ()
    allowed_skill_packages: Tuple[str, ...] = ()
    allowed_ui_skills: Tuple[str, ...] = ()
    default_ui_skill_id: Optional[str] = None
    allowed_ui_extensions: Tuple[str, ...] = ()
    allowed_tenant_skills: Tuple[str, ...] = ()
    default_tenant_skill_id: Optional[str] = None
    allowed_tenant_extensions: Tuple[str, ...] = ()
    updated_by: str = ''
    updated_at: int = 0
    reason: str = ''

    def to_dict(self) -> Dict[str, Any]:
        return {
            'tenant_id': self.tenant_id,
            'app_id': self.app_id,
            'version': self.version,
            'state': self.state,
            'display_name': self.display_name,
            'description': self.description,
            'default_sandbox_connection_id': self.default_sandbox_connection_id,
            'allowed_sandbox_profiles': list(self.allowed_sandbox_profiles),
            'allowed_module_ids': list(self.allowed_module_ids),
            'allowed_skill_packages': list(self.allowed_skill_packages),
            'allowed_ui_skills': list(self.allowed_ui_skills),
            'default_ui_skill_id': self.default_ui_skill_id,
            'allowed_ui_extensions': list(self.allowed_ui_extensions),
            'allowed_tenant_skills': list(self.allowed_tenant_skills),
            'default_tenant_skill_id': self.default_tenant_skill_id,
            'allowed_tenant_extensions': list(self.allowed_tenant_extensions),
            'updated_by': self.updated_by,
            'updated_at': self.updated_at,
            'reason': self.reason,
        }

    def config_payload(self) -> Dict[str, Any]:
        return {
            'default_sandbox_connection_id': self.default_sandbox_connection_id,
            'allowed_sandbox_profiles': list(self.allowed_sandbox_profiles),
            'allowed_module_ids': list(self.allowed_module_ids),
            'allowed_skill_packages': list(self.allowed_skill_packages),
            'allowed_ui_skills': list(self.allowed_ui_skills),
            'default_ui_skill_id': self.default_ui_skill_id,
            'allowed_ui_extensions': list(self.allowed_ui_extensions),
            'allowed_tenant_skills': list(self.allowed_tenant_skills),
            'default_tenant_skill_id': self.default_tenant_skill_id,
            'allowed_tenant_extensions': list(self.allowed_tenant_extensions),
        }

    @classmethod
    def from_payload(
        cls,
        tenant_id: str,
        app_id: str,
        payload: Mapping[str, Any],
        *,
        version: int = 0,
        state: str = 'active',
        updated_by: str = '',
        updated_at: int = 0,
        reason: str = '',
    ) -> 'ApplicationCapabilityProfile':
        if not isinstance(payload, Mapping):
            raise ValueError('capability-policy-invalid-app-payload')
        tid = validate_policy_identifier(tenant_id, 'tenant_id')
        aid = validate_policy_identifier(app_id, 'app_id')
        if state not in _VALID_APP_STATES:
            raise ValueError(f'capability-policy-invalid-app-state:{state}')
        display_name = _normalize_text(payload.get('display_name') or aid, 'display_name', allow_empty=False)
        description = _normalize_text(payload.get('description', ''), 'description', allow_empty=True)

        raw_default_conn = payload.get('default_sandbox_connection_id')
        default_conn: Optional[str] = None
        if raw_default_conn is not None and str(raw_default_conn).strip():
            default_conn = validate_policy_identifier(str(raw_default_conn).strip(), 'default_sandbox_connection_id')

        allowed_ui_skills = _normalize_id_tuple(payload.get('allowed_ui_skills', ()), 'allowed_ui_skills')
        raw_default_skill = payload.get('default_ui_skill_id')
        default_skill: Optional[str] = None
        if raw_default_skill is not None and str(raw_default_skill).strip():
            default_skill = validate_policy_identifier(str(raw_default_skill).strip(), 'default_ui_skill_id')
            if default_skill not in allowed_ui_skills:
                raise ValueError('capability-policy-default-ui-skill-not-allowed')

        allowed_tenant_skills = _normalize_id_tuple(
            payload.get('allowed_tenant_skills', ()), 'allowed_tenant_skills',
        )
        raw_default_tenant_skill = payload.get('default_tenant_skill_id')
        default_tenant_skill: Optional[str] = None
        if raw_default_tenant_skill is not None and str(raw_default_tenant_skill).strip():
            default_tenant_skill = validate_policy_identifier(
                str(raw_default_tenant_skill).strip(), 'default_tenant_skill_id',
            )
            if default_tenant_skill not in allowed_tenant_skills:
                raise ValueError('capability-policy-default-tenant-skill-not-allowed')
        if default_skill is not None and default_tenant_skill is not None:
            raise ValueError('capability-policy-conflicting-default-skills')

        return cls(
            tenant_id=tid,
            app_id=aid,
            version=version,
            state=state,
            display_name=display_name,
            description=description,
            default_sandbox_connection_id=default_conn,
            allowed_sandbox_profiles=_normalize_sandbox_profiles(
                payload.get('allowed_sandbox_profiles', ()),
                'allowed_sandbox_profiles',
            ),
            allowed_module_ids=_normalize_id_tuple(payload.get('allowed_module_ids', ()), 'allowed_module_ids'),
            allowed_skill_packages=_normalize_id_tuple(
                payload.get('allowed_skill_packages', ()),
                'allowed_skill_packages',
            ),
            allowed_ui_skills=allowed_ui_skills,
            default_ui_skill_id=default_skill,
            allowed_ui_extensions=_normalize_id_tuple(
                payload.get('allowed_ui_extensions', ()),
                'allowed_ui_extensions',
            ),
            allowed_tenant_skills=allowed_tenant_skills,
            default_tenant_skill_id=default_tenant_skill,
            allowed_tenant_extensions=_normalize_id_tuple(
                payload.get('allowed_tenant_extensions', ()),
                'allowed_tenant_extensions',
            ),
            updated_by=_normalize_text(updated_by, 'updated_by'),
            updated_at=int(updated_at),
            reason=_normalize_text(reason, 'reason'),
        )


def validate_application_subset(
    entitlement: TenantCapabilityEntitlement,
    profile: ApplicationCapabilityProfile,
) -> None:
    """Enforce that a candidate Application Profile never exceeds its tenant's granted entitlements."""
    if entitlement.tenant_id != profile.tenant_id:
        raise ValueError('capability-policy-tenant-mismatch')
    if profile.allowed_sandbox_profiles:
        if not entitlement.sandbox_enabled:
            raise ValueError('application-exceeds-tenant-entitlement:sandbox_enabled')
        allowed_set = set(entitlement.allowed_sandbox_profiles)
        for p in profile.allowed_sandbox_profiles:
            if p not in allowed_set:
                raise ValueError(f'application-exceeds-tenant-entitlement:allowed_sandbox_profiles:{p}')
    if profile.default_sandbox_connection_id and not entitlement.sandbox_enabled:
        raise ValueError('application-exceeds-tenant-entitlement:default_sandbox_connection_id')

    mod_set = set(entitlement.allowed_module_ids)
    for m in profile.allowed_module_ids:
        if m not in mod_set:
            raise ValueError(f'application-exceeds-tenant-entitlement:allowed_module_ids:{m}')

    skill_set = set(entitlement.allowed_skill_packages)
    for s in profile.allowed_skill_packages:
        if s not in skill_set:
            raise ValueError(f'application-exceeds-tenant-entitlement:allowed_skill_packages:{s}')

    ui_skill_set = set(entitlement.allowed_ui_skills)
    for us in profile.allowed_ui_skills:
        if us not in ui_skill_set:
            raise ValueError(f'application-exceeds-tenant-entitlement:allowed_ui_skills:{us}')

    ui_ext_set = set(entitlement.allowed_ui_extensions)
    for ue in profile.allowed_ui_extensions:
        if ue not in ui_ext_set:
            raise ValueError(f'application-exceeds-tenant-entitlement:allowed_ui_extensions:{ue}')

    if (profile.allowed_tenant_skills or profile.default_tenant_skill_id) and not entitlement.allow_tenant_custom_skills:
        raise ValueError('application-exceeds-tenant-entitlement:allow_tenant_custom_skills')

    if profile.allowed_tenant_extensions and not entitlement.allow_tenant_custom_extensions:
        raise ValueError('application-exceeds-tenant-entitlement:allow_tenant_custom_extensions')


@dataclass(frozen=True)
class EffectiveCapabilityPolicy:
    """Resolved runtime capability ceiling after intersecting tenant entitlement and optional app profile."""

    tenant_id: str
    entitlement_version: int
    enforced: bool
    sandbox_enabled: bool
    allowed_sandbox_profiles: Tuple[str, ...]
    max_sandbox_connections: int
    allowed_skill_packages: Tuple[str, ...]
    allowed_module_ids: Tuple[str, ...]
    allow_tenant_custom_modules: bool
    allowed_ui_skills: Tuple[str, ...]
    allowed_ui_extensions: Tuple[str, ...]
    allow_tenant_custom_skills: bool = False
    max_tenant_custom_skills: int = 0
    allow_tenant_custom_extensions: bool = False
    max_tenant_custom_extensions: int = 0
    allowed_tenant_skills: Tuple[str, ...] = ()
    default_tenant_skill_id: Optional[str] = None
    allowed_tenant_extensions: Tuple[str, ...] = ()
    app_id: Optional[str] = None
    app_display_name: Optional[str] = None
    app_version: Optional[int] = None
    default_sandbox_connection_id: Optional[str] = None
    default_ui_skill_id: Optional[str] = None

    def allows_sandbox_profile(self, profile_ref: str) -> bool:
        if not self.enforced:
            return True
        if not self.sandbox_enabled:
            return False
        canonical = resolve_capability_ref(profile_ref).canonical_ref
        return canonical in self.allowed_sandbox_profiles

    def allows_module(self, module_id: str) -> bool:
        if not self.enforced:
            return True
        return module_id in self.allowed_module_ids

    def allows_skill_package(self, skill_name: str) -> bool:
        if not self.enforced:
            return True
        return skill_name in self.allowed_skill_packages

    def allows_tenant_skill(self, resource_id: str) -> bool:
        """Strict default-deny check for tenant-owned declarative skills (never bypasses on enforced=False)."""
        if not self.allow_tenant_custom_skills:
            return False
        if self.app_id is not None:
            return resource_id in self.allowed_tenant_skills
        return True

    def allows_tenant_extension(self, resource_id: str) -> bool:
        """Strict default-deny check for tenant-owned declarative extensions (never bypasses on enforced=False)."""
        if not self.allow_tenant_custom_extensions:
            return False
        if self.app_id is not None:
            return resource_id in self.allowed_tenant_extensions
        return True

    def to_ui_policy_dict(self) -> Dict[str, Any]:
        return {
            'enforced': self.enforced,
            'entitlement_version': self.entitlement_version,
            'sandbox_enabled': self.sandbox_enabled,
            'allowed_sandbox_profiles': list(self.allowed_sandbox_profiles),
            'max_sandbox_connections': self.max_sandbox_connections,
            'allow_tenant_custom_modules': self.allow_tenant_custom_modules,
            'allow_tenant_custom_skills': self.allow_tenant_custom_skills,
            'max_tenant_custom_skills': self.max_tenant_custom_skills,
            'allow_tenant_custom_extensions': self.allow_tenant_custom_extensions,
            'max_tenant_custom_extensions': self.max_tenant_custom_extensions,
            'allowed_ui_skills': list(self.allowed_ui_skills),
            'default_ui_skill_id': self.default_ui_skill_id,
            'allowed_ui_extensions': list(self.allowed_ui_extensions),
            'allowed_tenant_skills': list(self.allowed_tenant_skills),
            'default_tenant_skill_id': self.default_tenant_skill_id,
            'allowed_tenant_extensions': list(self.allowed_tenant_extensions),
            'default_sandbox_connection_id': self.default_sandbox_connection_id,
            'application': (
                {
                    'app_id': self.app_id,
                    'display_name': self.app_display_name,
                    'version': self.app_version,
                }
                if self.app_id is not None
                else None
            ),
        }


def _intersect_sorted(left: Sequence[str], right: Iterable[str]) -> Tuple[str, ...]:
    right_set = set(right)
    return tuple(sorted(item for item in left if item in right_set))


def resolve_effective_capability_policy(
    tenant_id: str,
    entitlement: Optional[TenantCapabilityEntitlement],
    app_profile: Optional[ApplicationCapabilityProfile] = None,
    *,
    enforced: bool = True,
) -> EffectiveCapabilityPolicy:
    """Compute the strict monotonic intersection of tenant entitlement and optional app profile."""
    tid = validate_policy_identifier(tenant_id, 'tenant_id')
    if not enforced and entitlement is None and app_profile is None:
        return EffectiveCapabilityPolicy(
            tenant_id=tid,
            entitlement_version=0,
            enforced=False,
            sandbox_enabled=True,
            allowed_sandbox_profiles=tuple(sorted(spec.ref.canonical_ref for spec in SANDBOX_CAPABILITY_CATALOG.values())),
            max_sandbox_connections=MAX_SANDBOX_CONNECTIONS_CAP,
            allowed_skill_packages=(),
            allowed_module_ids=(),
            allow_tenant_custom_modules=True,
            allowed_ui_skills=(),
            allowed_ui_extensions=(),
        )

    eff_ent = entitlement if entitlement is not None else TenantCapabilityEntitlement.default_denied(tid)
    if eff_ent.tenant_id != tid:
        raise ValueError('capability-policy-tenant-mismatch')

    if app_profile is None:
        return EffectiveCapabilityPolicy(
            tenant_id=tid,
            entitlement_version=eff_ent.version,
            enforced=True,
            sandbox_enabled=eff_ent.sandbox_enabled,
            allowed_sandbox_profiles=eff_ent.allowed_sandbox_profiles,
            max_sandbox_connections=eff_ent.max_sandbox_connections,
            allowed_skill_packages=eff_ent.allowed_skill_packages,
            allowed_module_ids=eff_ent.allowed_module_ids,
            allow_tenant_custom_modules=eff_ent.allow_tenant_custom_modules,
            allowed_ui_skills=eff_ent.allowed_ui_skills,
            allowed_ui_extensions=eff_ent.allowed_ui_extensions,
            allow_tenant_custom_skills=eff_ent.allow_tenant_custom_skills,
            max_tenant_custom_skills=eff_ent.max_tenant_custom_skills,
            allow_tenant_custom_extensions=eff_ent.allow_tenant_custom_extensions,
            max_tenant_custom_extensions=eff_ent.max_tenant_custom_extensions,
        )

    if app_profile.tenant_id != tid:
        raise PermissionError('application-profile-tenant-mismatch')
    if app_profile.state != 'active':
        raise PermissionError(f'application-profile-disabled:{app_profile.app_id}')

    profiles = (
        _intersect_sorted(eff_ent.allowed_sandbox_profiles, app_profile.allowed_sandbox_profiles)
        if eff_ent.sandbox_enabled
        else ()
    )
    sandbox_enabled = eff_ent.sandbox_enabled and bool(profiles)
    ui_skills = _intersect_sorted(eff_ent.allowed_ui_skills, app_profile.allowed_ui_skills)
    default_ui_skill = (
        app_profile.default_ui_skill_id
        if app_profile.default_ui_skill_id in ui_skills
        else None
    )
    tenant_skills = (
        app_profile.allowed_tenant_skills
        if eff_ent.allow_tenant_custom_skills
        else ()
    )
    default_tenant_skill = (
        app_profile.default_tenant_skill_id
        if (eff_ent.allow_tenant_custom_skills and app_profile.default_tenant_skill_id in tenant_skills)
        else None
    )
    tenant_exts = (
        app_profile.allowed_tenant_extensions
        if eff_ent.allow_tenant_custom_extensions
        else ()
    )
    default_conn = app_profile.default_sandbox_connection_id if sandbox_enabled else None

    return EffectiveCapabilityPolicy(
        tenant_id=tid,
        entitlement_version=eff_ent.version,
        enforced=True,
        sandbox_enabled=sandbox_enabled,
        allowed_sandbox_profiles=profiles,
        max_sandbox_connections=eff_ent.max_sandbox_connections if sandbox_enabled else 0,
        allowed_skill_packages=_intersect_sorted(eff_ent.allowed_skill_packages, app_profile.allowed_skill_packages),
        allowed_module_ids=_intersect_sorted(eff_ent.allowed_module_ids, app_profile.allowed_module_ids),
        allow_tenant_custom_modules=eff_ent.allow_tenant_custom_modules,
        allowed_ui_skills=ui_skills,
        allowed_ui_extensions=_intersect_sorted(eff_ent.allowed_ui_extensions, app_profile.allowed_ui_extensions),
        allow_tenant_custom_skills=eff_ent.allow_tenant_custom_skills,
        max_tenant_custom_skills=eff_ent.max_tenant_custom_skills,
        allow_tenant_custom_extensions=eff_ent.allow_tenant_custom_extensions,
        max_tenant_custom_extensions=eff_ent.max_tenant_custom_extensions,
        allowed_tenant_skills=tenant_skills,
        default_tenant_skill_id=default_tenant_skill,
        allowed_tenant_extensions=tenant_exts,
        app_id=app_profile.app_id,
        app_display_name=app_profile.display_name,
        app_version=app_profile.version,
        default_sandbox_connection_id=default_conn,
        default_ui_skill_id=default_ui_skill,
    )
