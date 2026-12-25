"""Framework-free HTTP route dispatcher for multi-tenant Veronica Projects.

Routes (under `/projects` inside a tenant runtime scope):
  - GET    /projects
  - POST   /projects
  - GET    /projects/{project_id}
  - PATCH  /projects/{project_id}
  - DELETE /projects/{project_id}
  - POST   /projects/{project_id}/sessions
  - DELETE /projects/{project_id}/sessions/{session_id}
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, Optional, Sequence, Tuple
import urllib.parse

from veronica.adapters.project_store import (
    ProjectConflictError,
    ProjectNotFoundError,
    ProjectStorePort,
)

MAX_PROJECT_BODY_BYTES = 256 * 1024


def is_project_route(parts: Sequence[str]) -> bool:
    """Return True for `/v1/tenants/{tenant_id}/projects` and its subroutes."""
    return len(parts) >= 4 and parts[0] == 'v1' and parts[1] == 'tenants' and parts[3] == 'projects'


def project_max_body_bytes(method: str, path: str, default_max: int) -> int:
    """Return the effective request body limit for project mutation routes."""
    path_only = path.split('?', 1)[0]
    parts = [p for p in path_only.split('/') if p]
    if is_project_route(parts) and method.upper() in ('POST', 'PATCH', 'DELETE'):
        return max(default_max, MAX_PROJECT_BODY_BYTES)
    return default_max


def dispatch_project_http_request(
    runtime: Any,
    *,
    method: str,
    path: str,
    raw_body: bytes,
    caller_tenant: str,
    caller_principal: str,
) -> Tuple[int, Dict[str, Any]]:
    """Parse HTTP path/query/body and delegate to `runtime.dispatch_project_request`."""
    path_only, _, query_str = path.partition('?')
    # Preserve raw segments after `/v1/tenants/{tenant_id}` so `//` is caught fail-closed
    raw_parts = path_only.lstrip('/').split('/')
    if len(raw_parts) < 4 or raw_parts[0] != 'v1' or raw_parts[1] != 'tenants':
        return 404, {'error': 'project-route-not-found'}
    target_tenant = urllib.parse.unquote(raw_parts[2])
    subpath = '/' + '/'.join(raw_parts[3:])

    query_params: Dict[str, str] = {}
    if query_str:
        for k, vals in urllib.parse.parse_qs(query_str, keep_blank_values=True).items():
            if vals:
                query_params[k] = vals[-1]

    body: Optional[Dict[str, Any]] = None
    if raw_body:
        if len(raw_body) > MAX_PROJECT_BODY_BYTES:
            return 413, {'error': 'project-body-too-large'}
        try:
            parsed = json.loads(raw_body.decode('utf-8'))
        except Exception:
            return 400, {'error': 'project-invalid-json'}
        if not isinstance(parsed, dict):
            return 400, {'error': 'project-invalid-body'}
        body = parsed

    return runtime.dispatch_project_request(
        caller_tenant,
        caller_principal,
        target_tenant,
        method=method,
        subpath=subpath,
        query_params=query_params,
        body=body,
    )


_MAX_SQLITE_INT64 = (1 << 63) - 1
_MAX_PROJECT_LIST_OFFSET = 1_000_000


def _parse_optional_int_query(
    raw: Optional[str],
    default: int,
    error_code: str,
    *,
    max_value: int = _MAX_SQLITE_INT64,
) -> int:
    if raw is None or raw == '':
        return default
    clean = str(raw).strip()
    if not clean.isascii() or not clean.isdigit():
        raise ValueError(error_code)
    val = int(clean)
    if val > max_value:
        raise ValueError(error_code)
    return val


def handle_project_route(
    *,
    store: ProjectStorePort,
    tenant_id: str,
    principal_id: str,
    method: str,
    subpath: str,
    query_params: Optional[Dict[str, str]] = None,
    body: Optional[Dict[str, Any]] = None,
    session_verifier: Optional[Callable[[str, str, str], bool]] = None,
) -> Optional[Tuple[int, Dict[str, Any]]]:
    """Dispatch `/projects...` requests. Returns `(status, payload)` or `None` if unmatched."""
    if not isinstance(subpath, str):
        return 400, {'error': 'project-invalid-path'}
    # Allow at most one trailing slash; reject any empty internal segment (`//`) before unquoting.
    trimmed = subpath[:-1] if len(subpath) > 1 and subpath.endswith('/') else subpath
    if trimmed != '/projects' and not trimmed.startswith('/projects/'):
        return None
    if '//' in trimmed:
        return 400, {'error': 'project-invalid-path'}
    raw_segments = trimmed.lstrip('/').split('/')
    if any(seg == '' for seg in raw_segments):
        return 400, {'error': 'project-invalid-path'}
    parts = [urllib.parse.unquote(seg) for seg in raw_segments]
    if any('/' in seg or '\x00' in seg or seg in ('', '.', '..') for seg in parts):
        return 400, {'error': 'project-invalid-path'}

    verb = method.upper().strip()
    q = query_params or {}
    if body is not None and not isinstance(body, dict):
        return 400, {'error': 'project-invalid-body'}
    payload = body if isinstance(body, dict) else {}

    try:
        # /projects
        if len(parts) == 1:
            if verb == 'GET':
                include_archived = str(q.get('include_archived') or '').lower() in ('1', 'true', 'yes')
                limit = _parse_optional_int_query(q.get('limit'), 100, 'project-invalid-limit', max_value=500)
                offset = _parse_optional_int_query(
                    q.get('offset'), 0, 'project-invalid-offset', max_value=_MAX_PROJECT_LIST_OFFSET,
                )
                items = store.list_projects(
                    tenant_id=tenant_id,
                    owner_principal_id=principal_id,
                    include_archived=include_archived,
                    limit=limit,
                    offset=offset,
                )
                return 200, {'items': [p.to_dict() for p in items], 'limit': limit, 'offset': offset}
            if verb == 'POST':
                rec = store.create_project(
                    tenant_id=tenant_id,
                    owner_principal_id=principal_id,
                    name=payload.get('name', ''),
                    description=payload.get('description', ''),
                    accent=payload.get('accent', 'slate'),
                    instructions=payload.get('instructions', ''),
                    capability_ids=payload.get('capability_ids', ()),
                    knowledge_notes=payload.get('knowledge_notes', ()),
                    project_id=payload.get('project_id'),
                )
                return 201, rec.to_dict()
            return 405, {'error': 'method-not-allowed'}

        project_id = parts[1]
        # /projects/{project_id}
        if len(parts) == 2:
            if verb == 'GET':
                rec = store.get_project(
                    tenant_id=tenant_id,
                    owner_principal_id=principal_id,
                    project_id=project_id,
                )
                if rec is None:
                    return 404, {'error': 'project-not-found'}
                return 200, rec.to_dict()
            if verb == 'PATCH':
                if 'expected_version' not in payload:
                    return 400, {'error': 'project-expected-version-required'}
                rec = store.update_project(
                    tenant_id=tenant_id,
                    owner_principal_id=principal_id,
                    project_id=project_id,
                    expected_version=payload['expected_version'],
                    name=payload.get('name') if 'name' in payload else None,
                    description=payload.get('description') if 'description' in payload else None,
                    accent=payload.get('accent') if 'accent' in payload else None,
                    state=payload.get('state') if 'state' in payload else None,
                    instructions=payload.get('instructions') if 'instructions' in payload else None,
                    capability_ids=payload.get('capability_ids') if 'capability_ids' in payload else None,
                    knowledge_notes=payload.get('knowledge_notes') if 'knowledge_notes' in payload else None,
                )
                return 200, rec.to_dict()
            if verb == 'DELETE':
                raw_ev: Any = payload.get('expected_version') if 'expected_version' in payload else None
                if raw_ev is None and 'expected_version' in q:
                    raw_ev = _parse_optional_int_query(q.get('expected_version'), 0, 'project-invalid-expected-version')
                deleted = store.delete_project(
                    tenant_id=tenant_id,
                    owner_principal_id=principal_id,
                    project_id=project_id,
                    expected_version=raw_ev,
                )
                if not deleted:
                    return 404, {'error': 'project-not-found'}
                return 200, {'ok': True, 'project_id': project_id}
            return 405, {'error': 'method-not-allowed'}

        # /projects/{project_id}/sessions
        if len(parts) == 3 and parts[2] == 'sessions':
            if verb == 'POST':
                raw_sid = payload.get('session_id')
                if not isinstance(raw_sid, str) or not raw_sid.strip():
                    return 400, {'error': 'project-session-id-required'}
                sid = raw_sid.strip()
                if session_verifier is not None and not session_verifier(tenant_id, principal_id, sid):
                    return 404, {'error': 'project-session-not-found'}
                rec = store.bind_session(
                    tenant_id=tenant_id,
                    owner_principal_id=principal_id,
                    project_id=project_id,
                    session_id=sid,
                    expected_version=payload.get('expected_version') if 'expected_version' in payload else None,
                )
                return 200, rec.to_dict()
            return 405, {'error': 'method-not-allowed'}

        # /projects/{project_id}/sessions/{session_id}
        if len(parts) == 4 and parts[2] == 'sessions':
            if verb == 'DELETE':
                raw_ev_u: Any = payload.get('expected_version') if 'expected_version' in payload else None
                if raw_ev_u is None and 'expected_version' in q:
                    raw_ev_u = _parse_optional_int_query(q.get('expected_version'), 0, 'project-invalid-expected-version')
                rec = store.unbind_session(
                    tenant_id=tenant_id,
                    owner_principal_id=principal_id,
                    project_id=project_id,
                    session_id=parts[3],
                    expected_version=raw_ev_u,
                )
                return 200, rec.to_dict()
            return 405, {'error': 'method-not-allowed'}

        return 404, {'error': 'project-route-not-found'}
    except ProjectNotFoundError as exc:
        return 404, {'error': str(exc).strip("'")}
    except ProjectConflictError as exc:
        return 409, {'error': str(exc)}
    except ValueError as exc:
        return 400, {'error': str(exc)}
