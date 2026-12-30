"""Domain contracts and strict validation for session structured documents & Action/HITL protocol.

Zero external dependencies (Python 3.14+ stdlib only). Domain-neutral by design:
contains zero vertical plugin terminology.

Security & concurrency invariants:
- `doc_id` matches BFF `sanitizeUpstreamSegments` (`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`, no `..`).
- Strict JSON parsing rejects duplicate keys, NaN/Infinity, boolean integers, and depth > 24.
- Server policy strictly enforces `requires_approval` on sensitive action prefixes;
  callers may only request stricter approval/SoD, never downgrade server policy.
- Plaintext `approval_token` is NEVER stored; only SHA-256 hex digest is persisted and cleared
  atomically upon consumption or cancellation.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
import re
import secrets
from typing import Any, Dict, Mapping, Optional, Tuple


DOC_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')
DOC_TYPE_RE = re.compile(r'^[a-z0-9][a-z0-9._-]{0,47}$')
ACTION_ID_RE = re.compile(r'^act_[0-9a-f]{32}$')
ACTION_TYPE_RE = re.compile(r'^[a-z0-9][a-z0-9._:-]{0,63}$')
TARGET_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$')
IDEMPOTENCY_KEY_RE = re.compile(r'^[A-Za-z0-9._:-]{8,128}$')
STRONG_IF_MATCH_RE = re.compile(r'^"(?:0|[1-9][0-9]{0,18}|sha256:[0-9a-f]{64})"$')
APPROVAL_TOKEN_RE = re.compile(r'^vact_[A-Za-z0-9_-]{32,96}$')

MAX_DOCUMENT_PAYLOAD_BYTES = 512 * 1024  # 512 KiB
MAX_ACTION_PAYLOAD_BYTES = 64 * 1024  # 64 KiB
MAX_JSON_DEPTH = 24
MAX_DOCUMENTS_PER_SESSION = 64
MAX_ACTIONS_PER_SESSION = 256
MAX_IDEMPOTENCY_RECORDS_PER_SESSION = 512
MIN_ACTION_TTL_SECONDS = 30
MAX_ACTION_TTL_SECONDS = 3600
DEFAULT_ACTION_TTL_SECONDS = 900

# Server-enforced sensitive action prefixes that ALWAYS require explicit server approval
# regardless of caller `requires_approval` preference.
SENSITIVE_ACTION_PREFIXES: Tuple[str, ...] = (
    'sensitive.',
    'publish.',
    'delete.',
    'handoff.',
    'external.',
    'tool.',
    'export.',
    'turn.',
)

ACTION_TERMINAL_STATES = frozenset(('consumed', 'execution_failed', 'rejected', 'cancelled', 'expired'))
ACTION_ALL_STATES = frozenset(
    ('awaiting_approval', 'approved', 'consumed', 'execution_failed', 'rejected', 'cancelled', 'expired')
)


class SessionActionError(Exception):
    """Base error for CAP-03 structured documents and actions."""

    def __init__(self, code: str, *, detail: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(code)
        self.code = code
        self.detail: Dict[str, Any] = dict(detail or {})


class SessionActionValidationError(SessionActionError, ValueError):
    """Malformed input, strict JSON violation, or out-of-range parameter (HTTP 400)."""


class SessionActionNotFoundError(SessionActionError, KeyError):
    """Document, action, or session not found in caller scope (HTTP 404)."""


class SessionActionForbiddenError(SessionActionError, PermissionError):
    """RBAC, ownership, SoD, or invalid approval token denial (HTTP 403)."""


class SessionActionConflictError(SessionActionError, RuntimeError):
    """Optimistic CAS mismatch, idempotency payload mismatch, or invalid state transition (HTTP 409)."""


class SessionActionPreconditionFailedError(SessionActionError, RuntimeError):
    """Explicit `If-Match` precondition mismatch (HTTP 412)."""


class SessionActionErasedError(SessionActionError, RuntimeError):
    """Session has been erased under BP03R2 tombstone barrier (HTTP 410)."""


def hash_approval_token(token: str) -> str:
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def generate_action_id() -> str:
    return f'act_{secrets.token_hex(16)}'


def generate_approval_token() -> str:
    return f'vact_{secrets.token_urlsafe(32)}'


def validate_doc_id(raw: Any) -> str:
    if not isinstance(raw, str):
        raise SessionActionValidationError('document-invalid-doc-id')
    val = raw.strip()
    if not val or '..' in val or not DOC_ID_RE.match(val):
        raise SessionActionValidationError('document-invalid-doc-id')
    return val


def validate_document_type(raw: Any) -> str:
    if not isinstance(raw, str):
        raise SessionActionValidationError('document-invalid-type')
    val = raw.strip()
    if not val or '..' in val or not DOC_TYPE_RE.match(val):
        raise SessionActionValidationError('document-invalid-type')
    return val


def validate_action_id(raw: Any) -> str:
    if not isinstance(raw, str):
        raise SessionActionValidationError('action-invalid-id')
    val = raw.strip()
    if not ACTION_ID_RE.match(val):
        raise SessionActionValidationError('action-invalid-id')
    return val


def validate_action_type(raw: Any) -> str:
    if not isinstance(raw, str):
        raise SessionActionValidationError('action-invalid-type')
    val = raw.strip()
    if not val or '..' in val or not ACTION_TYPE_RE.match(val):
        raise SessionActionValidationError('action-invalid-type')
    return val


def validate_optional_target_id(raw: Any) -> Optional[str]:
    if raw is None or raw == '':
        return None
    if not isinstance(raw, str):
        raise SessionActionValidationError('action-invalid-target-id')
    val = raw.strip()
    if not val or '..' in val or not TARGET_ID_RE.match(val):
        raise SessionActionValidationError('action-invalid-target-id')
    return val


def validate_idempotency_key(raw: Any, *, field: str = 'idempotency_key') -> str:
    if not isinstance(raw, str):
        raise SessionActionValidationError(f'invalid-{field}')
    val = raw.strip()
    if not val or '..' in val or not IDEMPOTENCY_KEY_RE.match(val):
        raise SessionActionValidationError(f'invalid-{field}')
    return val


def resolve_idempotency_key(body_value: Any, header_value: Optional[str]) -> str:
    """Resolve and validate idempotency key; reject mismatch when both body and header are supplied."""
    has_body = body_value is not None and body_value != ''
    has_header = header_value is not None and header_value.strip() != ''
    if not has_body and not has_header:
        raise SessionActionValidationError('idempotency-key-required')
    b_clean = validate_idempotency_key(body_value, field='idempotency_key') if has_body else None
    h_clean = validate_idempotency_key(header_value, field='idempotency_key') if has_header else None
    if b_clean is not None and h_clean is not None and b_clean != h_clean:
        raise SessionActionValidationError('idempotency-key-header-body-mismatch')
    assert (b_clean or h_clean) is not None
    return b_clean if b_clean is not None else h_clean  # type: ignore[return-value]


def validate_non_negative_int(raw: Any, error_code: str, *, max_value: int = (1 << 53) - 1) -> int:
    if type(raw) is not int or raw < 0 or raw > max_value:
        raise SessionActionValidationError(error_code)
    return raw


def validate_ttl_seconds(raw: Any) -> int:
    if raw is None:
        return DEFAULT_ACTION_TTL_SECONDS
    if type(raw) is not int or not (MIN_ACTION_TTL_SECONDS <= raw <= MAX_ACTION_TTL_SECONDS):
        raise SessionActionValidationError('action-invalid-ttl')
    return raw


def validate_strong_if_match(raw: Optional[str]) -> Optional[str]:
    if raw is None:
        return None
    clean = raw.strip()
    if not clean:
        return None
    if not STRONG_IF_MATCH_RE.match(clean):
        raise SessionActionValidationError('invalid-if-match-header')
    return clean


def validate_approval_token_format(raw: Any) -> str:
    if not isinstance(raw, str):
        raise SessionActionForbiddenError('action-invalid-approval-token')
    val = raw.strip()
    if not APPROVAL_TOKEN_RE.match(val):
        raise SessionActionForbiddenError('action-invalid-approval-token')
    return val


def parse_strict_json_object(raw_bytes: bytes, *, max_bytes: int) -> Dict[str, Any]:
    """Parse raw UTF-8 JSON object rejecting duplicate keys, NaN/Infinity, and excessive depth."""
    if len(raw_bytes) > max_bytes:
        raise SessionActionValidationError('request-body-too-large')
    if not raw_bytes.strip():
        return {}

    def _no_dup_pairs(pairs: list[tuple[str, Any]]) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for k, v in pairs:
            if k in out:
                raise SessionActionValidationError('json-duplicate-key-rejected')
            out[k] = v
        return out

    def _reject_constant(val: str) -> Any:
        raise SessionActionValidationError(f'json-non-finite-number:{val}')

    try:
        parsed = json.loads(
            raw_bytes.decode('utf-8'),
            object_pairs_hook=_no_dup_pairs,
            parse_constant=_reject_constant,
        )
    except SessionActionValidationError:
        raise
    except Exception as exc:
        raise SessionActionValidationError('invalid-json-body') from exc
    if not isinstance(parsed, dict):
        raise SessionActionValidationError('json-body-must-be-object')
    _check_json_depth_and_numbers(parsed, depth=1)
    return parsed


def _check_json_depth_and_numbers(value: Any, *, depth: int) -> None:
    if depth > MAX_JSON_DEPTH:
        raise SessionActionValidationError('json-max-depth-exceeded')
    if isinstance(value, float):
        if not math.isfinite(value):
            raise SessionActionValidationError('json-non-finite-number')
        return
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str):
                raise SessionActionValidationError('json-object-key-must-be-string')
            _check_json_depth_and_numbers(v, depth=depth + 1)
        return
    if isinstance(value, list):
        for item in value:
            _check_json_depth_and_numbers(item, depth=depth + 1)
        return
    if value is not None and not isinstance(value, (str, int, bool)):
        raise SessionActionValidationError('json-unsupported-value-type')


def canonicalize_json_payload(payload: Any, *, max_bytes: int, error_code: str) -> Tuple[str, str]:
    """Validate JSON object payload, enforce depth/finite/size limits, return `(canonical_json, sha256_digest)`."""
    if not isinstance(payload, dict):
        raise SessionActionValidationError(error_code)
    _check_json_depth_and_numbers(payload, depth=1)
    try:
        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(',', ':'),
            ensure_ascii=False,
            allow_nan=False,
        )
    except Exception as exc:
        raise SessionActionValidationError(error_code) from exc
    raw = canonical.encode('utf-8')
    if len(raw) > max_bytes:
        raise SessionActionValidationError(f'{error_code}-too-large')
    digest = 'sha256:' + hashlib.sha256(raw).hexdigest()
    return canonical, digest


def compute_canonical_digest(obj: Mapping[str, Any]) -> str:
    raw = json.dumps(
        obj,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False,
        allow_nan=False,
    ).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def is_server_sensitive_action(action_type: str) -> bool:
    """Return True when server policy mandates approval regardless of client flags."""
    return any(action_type.startswith(prefix) for prefix in SENSITIVE_ACTION_PREFIXES)


def resolve_effective_action_policy(
    action_type: str,
    *,
    requested_requires_approval: Any = False,
    requested_enforce_sod: Any = False,
) -> Tuple[bool, bool, str]:
    """Server-owned policy resolver: clients may only tighten, never weaken approval or SoD."""
    if type(requested_requires_approval) is not bool:
        raise SessionActionValidationError('action-invalid-requires-approval')
    if type(requested_enforce_sod) is not bool:
        raise SessionActionValidationError('action-invalid-enforce-sod')
    server_sensitive = is_server_sensitive_action(action_type)
    effective_sod = bool(requested_enforce_sod)
    # SoD implies explicit approval is mandatory
    effective_approval = bool(server_sensitive or requested_requires_approval or effective_sod)
    policy_version = 'action-policy-v1:sensitive' if server_sensitive else 'action-policy-v1:standard'
    return effective_approval, effective_sod, policy_version


@dataclass(frozen=True)
class StructuredDocumentRecord:
    tenant_id: str
    owner_principal_id: str
    session_id: str
    doc_id: str
    document_type: str
    revision: int
    app_id: Optional[str]
    last_branch_leaf_id: Optional[str]
    session_version: int
    payload: Dict[str, Any]
    payload_digest: str
    updated_by_principal_id: str
    created_at: int
    updated_at: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            'doc_id': self.doc_id,
            'document_type': self.document_type,
            'revision': self.revision,
            'etag': f'"{self.revision}"',
            'app_id': self.app_id,
            'last_branch_leaf_id': self.last_branch_leaf_id,
            'session_version': self.session_version,
            'payload': self.payload,
            'payload_digest': self.payload_digest,
            'updated_by_principal_id': self.updated_by_principal_id,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
        }


@dataclass(frozen=True)
class SessionActionRecord:
    action_id: str
    tenant_id: str
    owner_principal_id: str
    session_id: str
    action_type: str
    target_id: Optional[str]
    doc_id: Optional[str]
    expected_revision: Optional[int]
    app_id: Optional[str]
    branch_leaf_id: Optional[str]
    expected_branch_leaf_id: Optional[str]
    policy_version: str
    idempotency_key: str
    status: str
    requires_approval: bool
    enforce_sod: bool
    payload: Dict[str, Any]
    payload_digest: str
    requester_principal_id: str
    approved_by_principal_id: Optional[str]
    approved_at: Optional[int]
    consumed_by_principal_id: Optional[str]
    consumed_at: Optional[int]
    terminal_reason: str
    ttl_seconds: int
    created_at: int
    updated_at: int
    expires_at: int

    def to_dict(self) -> Dict[str, Any]:
        """Serialize full requester/host record (NEVER includes approval_token or its hash)."""
        return {
            'action_id': self.action_id,
            'session_id': self.session_id,
            'action_type': self.action_type,
            'target_id': self.target_id,
            'doc_id': self.doc_id,
            'expected_revision': self.expected_revision,
            'app_id': self.app_id,
            'branch_leaf_id': self.branch_leaf_id,
            'expected_branch_leaf_id': self.expected_branch_leaf_id,
            'policy_version': self.policy_version,
            'idempotency_key': self.idempotency_key,
            'status': self.status,
            'requires_approval': self.requires_approval,
            'enforce_sod': self.enforce_sod,
            'payload': self.payload,
            'payload_digest': self.payload_digest,
            'requester_principal_id': self.requester_principal_id,
            'approved_by_principal_id': self.approved_by_principal_id,
            'approved_at': self.approved_at,
            'consumed_by_principal_id': self.consumed_by_principal_id,
            'consumed_at': self.consumed_at,
            'terminal_reason': self.terminal_reason,
            'ttl_seconds': self.ttl_seconds,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'expires_at': self.expires_at,
        }

    def to_approval_view(self) -> Dict[str, Any]:
        """Minimal redacted SoD approver view (NEVER exposes full session or raw payload)."""
        return {
            'action_id': self.action_id,
            'session_id': self.session_id,
            'action_type': self.action_type,
            'target_id': self.target_id,
            'doc_id': self.doc_id,
            'expected_revision': self.expected_revision,
            'app_id': self.app_id,
            'policy_version': self.policy_version,
            'status': self.status,
            'requires_approval': self.requires_approval,
            'enforce_sod': self.enforce_sod,
            'payload_digest': self.payload_digest,
            'requester_principal_id': self.requester_principal_id,
            'approved_by_principal_id': self.approved_by_principal_id,
            'approved_at': self.approved_at,
            'ttl_seconds': self.ttl_seconds,
            'created_at': self.created_at,
            'expires_at': self.expires_at,
        }


@dataclass(frozen=True)
class SessionErasureReport:
    ok: bool
    barrier_written: bool
    purged_documents: int
    purged_idempotency: int
    purged_actions: int
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'ok': self.ok,
            'barrier_written': self.barrier_written,
            'purged_documents': self.purged_documents,
            'purged_idempotency': self.purged_idempotency,
            'purged_actions': self.purged_actions,
            'error': self.error,
        }
