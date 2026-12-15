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
from typing import Dict, FrozenSet, Iterable, Mapping, Protocol, runtime_checkable


RBAC_POLICY_FORMAT = 'veronica-rbac-policy-v1'
RBAC_POLICY_ENV_VAR = 'VERONICA_RBAC_POLICY_FILE'
_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')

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
))

RBAC_ROLES: Mapping[str, FrozenSet[str]] = {
    'auditor': frozenset((
        'workorder:read',
        'workorder:audit',
        'module:read',
        'module:audit',
        'agent:grant:read',
        'agent:audit',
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
        for raw_tenant, principals in bindings.items():
            t_id = _validate_id(raw_tenant, 'tenant_id')
            if not isinstance(principals, Mapping):
                raise ValueError(f'rbac-invalid-tenant-principals:{t_id}')
            p_map: Dict[str, FrozenSet[str]] = {}
            for raw_principal, roles in principals.items():
                p_id = _validate_id(raw_principal, 'principal_id')
                if isinstance(roles, (str, bytes)) or not isinstance(roles, Iterable):
                    raise ValueError(f'rbac-invalid-roles:{t_id}/{p_id}')
                perms = set()
                for role in roles:
                    if not isinstance(role, str) or role not in RBAC_ROLES:
                        raise ValueError(f'rbac-invalid-role:{role}')
                    perms.update(RBAC_ROLES[role])
                p_map[p_id] = frozenset(perms)
            normalized[t_id] = p_map
        self._permissions = normalized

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
