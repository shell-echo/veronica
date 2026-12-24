"""Pure-stdlib tenant/principal RBAC separation-of-duties policy boundary (CT699).

Isolates role-to-permission enforcement behind a framework-free `RbacPolicyPort` Protocol.
When no RBAC policy is configured on `MultiTenantPlatformRuntime`, existing tenant/principal
isolation behavior is preserved 100% unchanged. When a policy is configured (via constructor
or `VERONICA_RBAC_POLICY_FILE` / `--rbac-policy-file`), authorization is strictly default-deny:
unlisted principals or principals lacking the required permission fail closed with
`PermissionError('rbac-permission-denied:<permission>')` (HTTP 403).

Zero third-party dependencies, zero test-module/unittest imports.
Honesty boundary: Option A2/A3 operational RBAC prototype; does NOT alter formal Gate status.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Protocol, Tuple, runtime_checkable


RBAC_POLICY_FORMAT = 'veronica-rbac-policy-v1'
RBAC_POLICY_ENV_VAR = 'VERONICA_RBAC_POLICY_FILE'
PLATFORM_ADMIN_POLICY_FORMAT = 'veronica-platform-admin-policy-v1'
PLATFORM_ADMIN_POLICY_ENV_VAR = 'VERONICA_PLATFORM_ADMIN_POLICY_FILE'
_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')

ALL_PLATFORM_PERMISSIONS: FrozenSet[str] = frozenset((
    'platform:tenant:read',
    'platform:tenant:write',
    'platform:tenant:suspend',
    'platform:tenant:archive',
    'platform:rbac:read',
    'platform:rbac:write',
    'platform:budget:read',
    'platform:budget:recover',
    'platform:audit:read',
    'platform:session:erase',
    'platform:health:read',
    'platform:provider:read',
    'platform:provider:write',
    'platform:capability:read',
    'platform:capability:write',
))

PLATFORM_ROLES: Mapping[str, FrozenSet[str]] = {
    'platform_admin': ALL_PLATFORM_PERMISSIONS,
    'platform_auditor': frozenset((
        'platform:tenant:read',
        'platform:rbac:read',
        'platform:budget:read',
        'platform:audit:read',
        'platform:health:read',
        'platform:provider:read',
        'platform:capability:read',
    )),
    'budget_recovery_operator': frozenset((
        'platform:tenant:read',
        'platform:budget:read',
        'platform:budget:recover',
        'platform:audit:read',
        'platform:health:read',
    )),
    'tenant_lifecycle_operator': frozenset((
        'platform:tenant:read',
        'platform:tenant:write',
        'platform:tenant:suspend',
        'platform:tenant:archive',
        'platform:audit:read',
        'platform:health:read',
    )),
}

ALL_RBAC_PERMISSIONS: FrozenSet[str] = frozenset((
    'workorder:read',
    'workorder:write',
    'workorder:audit',
    'module:read',
    'module:manage',
    'module:invoke',
    'module:audit',
    'agent:grant:read',
    'agent:grant:write',
    'agent:turn:execute',
    'agent:audit',
    'sandbox:provider:manage',
    'sandbox:catalog:discover',
    'sandbox:use',
    'sandbox:exec',
    'sandbox:files:write',
    'sandbox:cleanup',
    'sandbox:observe',
    'sandbox:takeover',
    'sandbox:web_preview:view',
    'sandbox:web_preview:interact',
    'application:read',
    'application:manage',
    'capability:read',
    'capability:manage',
))

RBAC_ROLES: Mapping[str, FrozenSet[str]] = {
    'auditor': frozenset((
        'workorder:read',
        'workorder:audit',
        'module:read',
        'module:audit',
        'agent:grant:read',
        'agent:audit',
        'sandbox:catalog:discover',
        'application:read',
        'capability:read',
    )),
    'workorder_operator': frozenset((
        'workorder:read',
        'workorder:write',
        'workorder:audit',
    )),
    'module_operator': frozenset((
        'module:read',
        'module:manage',
        'module:invoke',
        'module:audit',
    )),
    'agent_operator': frozenset((
        'agent:grant:read',
        'agent:turn:execute',
        'module:invoke',
        'agent:audit',
        'sandbox:catalog:discover',
        'sandbox:use',
        'sandbox:exec',
        'sandbox:files:write',
        'sandbox:observe',
        'sandbox:takeover',
        'application:read',
        'capability:read',
    )),
    'tenant_admin': ALL_RBAC_PERMISSIONS,
}


def _validate_id(value: object, field: str) -> str:
    if not isinstance(value, str) or _SAFE_ID_RE.fullmatch(value) is None or '..' in value:
        raise ValueError(f'rbac-invalid-identifier:{field}')
    return value


@runtime_checkable
class RbacPolicyPort(Protocol):
    """Framework-free tenant/principal authorization port."""

    def authorize(self, *, tenant_id: str, principal_id: str, permission: str) -> None:
        ...

    def permissions_for(self, *, tenant_id: str, principal_id: str) -> FrozenSet[str]:
        ...


class StaticTenantRbacPolicy:
    """Immutable default-deny per-tenant RBAC policy mapping `(tenant_id, principal_id) -> roles`."""

    def __init__(self, bindings: Mapping[str, Mapping[str, Iterable[str]]]) -> None:
        if not isinstance(bindings, Mapping):
            raise ValueError('rbac-invalid-bindings')
        normalized: Dict[str, Dict[str, FrozenSet[str]]] = {}
        normalized_roles: Dict[str, Dict[str, Tuple[str, ...]]] = {}
        for raw_tenant, principals in bindings.items():
            t_id = _validate_id(raw_tenant, 'tenant_id')
            if not isinstance(principals, Mapping):
                raise ValueError(f'rbac-invalid-tenant-principals:{t_id}')
            p_map: Dict[str, FrozenSet[str]] = {}
            r_map: Dict[str, Tuple[str, ...]] = {}
            for raw_principal, roles in principals.items():
                p_id = _validate_id(raw_principal, 'principal_id')
                if isinstance(roles, (str, bytes)) or not isinstance(roles, Iterable):
                    raise ValueError(f'rbac-invalid-roles:{t_id}/{p_id}')
                perms = set()
                role_set = set()
                for role in roles:
                    if not isinstance(role, str) or role not in RBAC_ROLES:
                        raise ValueError(f'rbac-invalid-role:{role}')
                    perms.update(RBAC_ROLES[role])
                    role_set.add(role)
                p_map[p_id] = frozenset(perms)
                r_map[p_id] = tuple(sorted(role_set))
            normalized[t_id] = p_map
            normalized_roles[t_id] = r_map
        self._permissions = normalized
        self._roles = normalized_roles

    def authorize(self, *, tenant_id: str, principal_id: str, permission: str) -> None:
        if permission not in ALL_RBAC_PERMISSIONS:
            raise ValueError(f'rbac-unknown-permission:{permission}')
        t_id = _validate_id(tenant_id, 'tenant_id')
        p_id = _validate_id(principal_id, 'principal_id')
        granted = self._permissions.get(t_id, {}).get(p_id)
        if granted is None or permission not in granted:
            raise PermissionError(f'rbac-permission-denied:{permission}')

    def permissions_for(self, *, tenant_id: str, principal_id: str) -> FrozenSet[str]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        p_id = _validate_id(principal_id, 'principal_id')
        return self._permissions.get(t_id, {}).get(p_id, frozenset())

    def roles_for(self, *, tenant_id: str, principal_id: str) -> Tuple[str, ...]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        p_id = _validate_id(principal_id, 'principal_id')
        return self._roles.get(t_id, {}).get(p_id, ())

    def bindings_for_tenant(self, tenant_id: str) -> Dict[str, List[str]]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        return {p: list(r) for p, r in sorted(self._roles.get(t_id, {}).items())}


def validate_tenant_rbac_bindings(bindings: Mapping[str, Iterable[str]]) -> Dict[str, List[str]]:
    if not isinstance(bindings, Mapping):
        raise ValueError('rbac-invalid-bindings')
    out: Dict[str, List[str]] = {}
    for raw_principal, roles in bindings.items():
        p_id = _validate_id(raw_principal, 'principal_id')
        if isinstance(roles, (str, bytes)) or not isinstance(roles, Iterable):
            raise ValueError(f'rbac-invalid-roles:{p_id}')
        role_set = set()
        for role in roles:
            if not isinstance(role, str) or role not in RBAC_ROLES:
                raise ValueError(f'rbac-invalid-role:{role}')
            role_set.add(role)
        out[p_id] = sorted(role_set)
    return out


def validate_platform_rbac_bindings(bindings: Mapping[str, Iterable[str]]) -> Dict[str, List[str]]:
    if not isinstance(bindings, Mapping):
        raise ValueError('platform-rbac-invalid-bindings')
    out: Dict[str, List[str]] = {}
    for raw_principal, roles in bindings.items():
        p_id = _validate_id(raw_principal, 'principal_id')
        if isinstance(roles, (str, bytes)) or not isinstance(roles, Iterable):
            raise ValueError(f'platform-rbac-invalid-roles:{p_id}')
        role_set = set()
        for role in roles:
            if not isinstance(role, str) or role not in PLATFORM_ROLES:
                raise ValueError(f'platform-rbac-invalid-role:{role}')
            role_set.add(role)
        out[p_id] = sorted(role_set)
    return out


def _permissions_from_roles(roles: Iterable[str], role_table: Mapping[str, FrozenSet[str]]) -> FrozenSet[str]:
    perms = set()
    for role in roles:
        if role in role_table:
            perms.update(role_table[role])
    return frozenset(perms)


@runtime_checkable
class PlatformAdminPolicyPort(Protocol):
    """Framework-free platform-level authorization port (strictly fail-closed)."""

    def is_configured(self) -> bool:
        ...

    def authorize(self, *, principal_id: str, permission: str) -> None:
        ...

    def permissions_for(self, *, principal_id: str) -> FrozenSet[str]:
        ...

    def roles_for(self, *, principal_id: str) -> Tuple[str, ...]:
        ...


class StaticPlatformAdminPolicy:
    """Immutable default-deny platform RBAC policy mapping `principal_id -> platform roles`."""

    def __init__(self, principals: Mapping[str, Iterable[str]]) -> None:
        validated = validate_platform_rbac_bindings(principals)
        self._roles: Dict[str, Tuple[str, ...]] = {p: tuple(r) for p, r in validated.items()}
        self._permissions: Dict[str, FrozenSet[str]] = {
            p: _permissions_from_roles(r, PLATFORM_ROLES) for p, r in validated.items()
        }

    def is_configured(self) -> bool:
        return True

    def authorize(self, *, principal_id: str, permission: str) -> None:
        if permission not in ALL_PLATFORM_PERMISSIONS:
            raise ValueError(f'platform-rbac-unknown-permission:{permission}')
        p_id = _validate_id(principal_id, 'principal_id')
        granted = self._permissions.get(p_id)
        if granted is None or permission not in granted:
            raise PermissionError(f'platform-rbac-permission-denied:{permission}')

    def permissions_for(self, *, principal_id: str) -> FrozenSet[str]:
        p_id = _validate_id(principal_id, 'principal_id')
        return self._permissions.get(p_id, frozenset())

    def roles_for(self, *, principal_id: str) -> Tuple[str, ...]:
        p_id = _validate_id(principal_id, 'principal_id')
        return self._roles.get(p_id, ())

    def bindings_dict(self) -> Dict[str, List[str]]:
        return {p: list(r) for p, r in sorted(self._roles.items())}


def load_platform_admin_policy_file(path: Path) -> StaticPlatformAdminPolicy:
    """Fail-closed loader for a JSON Platform Admin RBAC policy file (rejects symlinks and invalid schemas)."""
    policy_path = Path(path)
    if policy_path.is_symlink():
        raise ValueError('platform-policy-symlink-rejected')
    if not policy_path.is_file():
        raise ValueError('platform-policy-file-missing')
    try:
        doc = json.loads(policy_path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        raise ValueError('platform-policy-invalid-json') from exc
    if type(doc) is not dict or doc.get('format') != PLATFORM_ADMIN_POLICY_FORMAT:
        raise ValueError('platform-policy-invalid-format')
    principals = doc.get('principals')
    if type(principals) is not dict:
        raise ValueError('platform-policy-invalid-principals')
    return StaticPlatformAdminPolicy(principals)


class LayeredTenantRbacPolicy:
    """Combines optional static `RbacPolicyPort` with dynamic `ControlPlaneStorePort` tenant policies.

    Precedence:
      1. If a dynamic policy row exists in `ControlPlaneStorePort` for `tenant_id`, that dynamic
         policy is authoritative for `tenant_id` (so removing a principal immediately revokes access).
      2. Otherwise, if a static `RbacPolicyPort` is configured, it governs `tenant_id`.
      3. If neither static nor dynamic policy exists for a tenant, `has_policy_for_tenant()` is False
         so callers can preserve backwards-compatible non-RBAC dev mode; once either exists,
         enforcement is strictly default-deny.
    """

    def __init__(
        self,
        *,
        static_policy: Optional[RbacPolicyPort] = None,
        control_plane_store: Optional[object] = None,
    ) -> None:
        self._static = static_policy
        self._cp = control_plane_store

    def _dynamic_doc(self, tenant_id: str) -> Optional[dict]:
        if self._cp is None:
            return None
        getter = getattr(self._cp, 'get_rbac_policy', None)
        if not callable(getter):
            return None
        return getter(scope='tenant', tenant_id=tenant_id)

    def has_policy_for_tenant(self, tenant_id: str) -> bool:
        t_id = _validate_id(tenant_id, 'tenant_id')
        if self._static is not None:
            return True
        return self._dynamic_doc(t_id) is not None

    def effective_policy_for_tenant(self, tenant_id: str) -> Tuple[int, Dict[str, List[str]], str, Optional[str], Optional[str]]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        dyn = self._dynamic_doc(t_id)
        if dyn is not None:
            return (
                int(dyn['version']),
                {p: sorted(set(str(r) for r in roles)) for p, roles in dyn.get('bindings', {}).items()},
                'dynamic',
                dyn.get('updated_by'),
                dyn.get('updated_at'),
            )
        if self._static is not None and hasattr(self._static, 'bindings_for_tenant'):
            return (0, self._static.bindings_for_tenant(t_id), 'static', None, None)  # type: ignore[attr-defined]
        return (0, {}, 'none', None, None)

    def roles_for(self, *, tenant_id: str, principal_id: str) -> Tuple[str, ...]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        p_id = _validate_id(principal_id, 'principal_id')
        dyn = self._dynamic_doc(t_id)
        if dyn is not None:
            roles = dyn.get('bindings', {}).get(p_id, ())
            return tuple(sorted(set(str(r) for r in roles)))
        if self._static is not None and hasattr(self._static, 'roles_for'):
            return self._static.roles_for(tenant_id=t_id, principal_id=p_id)  # type: ignore[attr-defined]
        return ()

    def permissions_for(self, *, tenant_id: str, principal_id: str) -> FrozenSet[str]:
        t_id = _validate_id(tenant_id, 'tenant_id')
        p_id = _validate_id(principal_id, 'principal_id')
        dyn = self._dynamic_doc(t_id)
        if dyn is not None:
            roles = dyn.get('bindings', {}).get(p_id, ())
            return _permissions_from_roles(roles, RBAC_ROLES)
        if self._static is not None:
            return self._static.permissions_for(tenant_id=t_id, principal_id=p_id)
        return frozenset()

    def authorize(self, *, tenant_id: str, principal_id: str, permission: str) -> None:
        if permission not in ALL_RBAC_PERMISSIONS:
            raise ValueError(f'rbac-unknown-permission:{permission}')
        granted = self.permissions_for(tenant_id=tenant_id, principal_id=principal_id)
        if permission not in granted:
            raise PermissionError(f'rbac-permission-denied:{permission}')


class LayeredPlatformAdminPolicy:
    """Strictly fail-closed platform RBAC policy layering static bootstrap + dynamic ControlPlaneStorePort.

    When neither static nor dynamic platform policy is configured, every `authorize()` fails closed
    with `PermissionError('platform-admin-policy-unconfigured')`.
    Once a dynamic `scope='platform'` policy is persisted via `PUT /v1/platform/rbac/policy`,
    the dynamic bindings become authoritative so admin removals/rotations take effect immediately.
    """

    def __init__(
        self,
        *,
        static_policy: Optional[PlatformAdminPolicyPort] = None,
        control_plane_store: Optional[object] = None,
    ) -> None:
        self._static = static_policy
        self._cp = control_plane_store

    def _dynamic_doc(self) -> Optional[dict]:
        if self._cp is None:
            return None
        getter = getattr(self._cp, 'get_rbac_policy', None)
        if not callable(getter):
            return None
        return getter(scope='platform', tenant_id=None)

    def is_configured(self) -> bool:
        if self._dynamic_doc() is not None:
            return True
        if self._static is not None and self._static.is_configured():
            return True
        return False

    def effective_bindings(self) -> Tuple[int, Dict[str, List[str]], Optional[str], Optional[str]]:
        dyn = self._dynamic_doc()
        if dyn is not None:
            return (
                int(dyn['version']),
                {p: sorted(set(str(r) for r in roles)) for p, roles in dyn.get('bindings', {}).items()},
                dyn.get('updated_by'),
                dyn.get('updated_at'),
            )
        if self._static is not None and hasattr(self._static, 'bindings_dict'):
            return (0, self._static.bindings_dict(), None, None)  # type: ignore[attr-defined]
        return (0, {}, None, None)

    def roles_for(self, *, principal_id: str) -> Tuple[str, ...]:
        p_id = _validate_id(principal_id, 'principal_id')
        dyn = self._dynamic_doc()
        if dyn is not None:
            roles = dyn.get('bindings', {}).get(p_id, ())
            return tuple(sorted(set(str(r) for r in roles)))
        if self._static is not None:
            return self._static.roles_for(principal_id=p_id)
        return ()

    def permissions_for(self, *, principal_id: str) -> FrozenSet[str]:
        p_id = _validate_id(principal_id, 'principal_id')
        dyn = self._dynamic_doc()
        if dyn is not None:
            roles = dyn.get('bindings', {}).get(p_id, ())
            return _permissions_from_roles(roles, PLATFORM_ROLES)
        if self._static is not None:
            return self._static.permissions_for(principal_id=p_id)
        return frozenset()

    def authorize(self, *, principal_id: str, permission: str) -> None:
        if permission not in ALL_PLATFORM_PERMISSIONS:
            raise ValueError(f'platform-rbac-unknown-permission:{permission}')
        if not self.is_configured():
            raise PermissionError('platform-admin-policy-unconfigured')
        granted = self.permissions_for(principal_id=principal_id)
        if permission not in granted:
            raise PermissionError(f'platform-rbac-permission-denied:{permission}')


def load_rbac_policy_file(path: Path) -> StaticTenantRbacPolicy:
    """Fail-closed loader for a JSON RBAC policy file (rejects symlinks and invalid schemas)."""
    policy_path = Path(path)
    if policy_path.is_symlink():
        raise ValueError('rbac-policy-symlink-rejected')
    if not policy_path.is_file():
        raise ValueError('rbac-policy-file-missing')
    try:
        doc = json.loads(policy_path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        raise ValueError('rbac-policy-invalid-json') from exc
    if type(doc) is not dict or doc.get('format') != RBAC_POLICY_FORMAT:
        raise ValueError('rbac-policy-invalid-format')
    tenants = doc.get('tenants')
    if type(tenants) is not dict:
        raise ValueError('rbac-policy-invalid-tenants')
    return StaticTenantRbacPolicy(tenants)
