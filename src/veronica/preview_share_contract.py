"""Pure contracts and fail-closed sanitizers for Veronica Task & Artifact External Sharing.

Zero external dependencies (Python 3.14+ stdlib only).

Security invariants:
  1. Every share creates an independent read-only snapshot scope (`share:<share_id>`) with its
     own BP03R2 generation key and opaque identifiers — external visitors NEVER receive origin
     `tenant_id`, `session_id`, `principal_id`, sandbox paths, or raw storage URLs.
  2. Three explicit visibility tiers:
       - `tenant_internal`: authenticated members of the same tenant
       - `invited_principals`: explicit allowlist of `(tenant_id, principal_id)` or `principal_id`
       - `public_link`: bearer of high-entropy opaque share token (disabled by default by policy)
  3. Unknown enums, higher schema_version, missing required bindings, or conflicting visibility
     configurations are rejected fail-closed.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from veronica.preview_contract import (
    CURRENT_PREVIEW_SCHEMA_VERSION,
    HARD_MAX_SHARE_TTL_SECONDS,
    MAX_REASON_LEN,
    PreviewContractError,
    PreviewSource,
    _require_bool,
    _require_enum,
    _require_id,
    _require_int_range,
    _require_schema_version,
)


SHARE_VISIBILITIES: Tuple[str, ...] = (
    'tenant_internal',
    'invited_principals',
    'public_link',
)

SHARE_STATES: Tuple[str, ...] = (
    'active',
    'revoked',
    'expired',
    'cascaded_revoked',
)

SHAREABLE_SOURCE_KINDS: Tuple[str, ...] = (
    'delivery_revision',
    'snippet',
    'sandbox_file',
)

MAX_SHARE_ITEMS = 50
MAX_INVITED_PRINCIPALS = 100
MAX_SHARE_TITLE_LEN = 200
MAX_SHARE_DESCRIPTION_LEN = 1000
MAX_SHARE_TRANSCRIPT_MESSAGES = 200
MAX_SHARE_TRANSCRIPT_CHARS_PER_MSG = 16_000
MAX_SHARE_TRANSCRIPT_TOTAL_CHARS = 256 * 1024
MIN_PASSCODE_LEN = 4
MAX_PASSCODE_LEN = 128

_SHARE_TOKEN_RE = re.compile(r'^vshr_[A-Za-z0-9_-]{32,96}\Z')
_INVITED_ENTRY_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:@-]{0,191}\Z')

# Redaction patterns for optional sanitized task transcript export
_SANDBOX_ABS_PATH_RE = re.compile(r'(?:/mnt/user-data/|/Users/|/home/)[^\r\n"\'<>|;,\)\]\}]*')
_PRIVATE_KEY_BLOCK_RE = re.compile(
    r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----'
)
_BEARER_TOKEN_RE = re.compile(r'(?i)\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{12,}')
_JSON_SECRET_RE = re.compile(
    r'(?i)"(?:api[_-]?key|secret|password|passwd|access[_-]?token|private[_-]?key|client[_-]?secret|token)"\s*:\s*(?:"(?:\\.|[^"\\\r\n])*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|true|false)'
)
_SECRET_ASSIGN_RE = re.compile(
    r'(?i)(?:["\']?(?:api[_-]?key|secret|password|passwd|access[_-]?token|private[_-]?key|client[_-]?secret|token)["\']?\s*[:=]\s*)(?:["\'](?:\\.|[^"\'\r\n])*["\']|[^\s"\'<>]+)'
)
_PRESIGNED_URL_QUERY_RE = re.compile(
    r'(?i)(https?://[^\s"\'<>?]+)\?[^\s"\'<>]*\b(?:x-amz-signature|x-amz-credential|x-amz-security-token|ossaccesskeyid|googleaccessid|signature|sig|token|access_token|api_key)=[^\s"\'<>]*'
)
_PREFIXED_TOKEN_RE = re.compile(r'\b(?:sk-[A-Za-z0-9_-]{16,}|vshr_[A-Za-z0-9_-]{16,})')


def validate_share_token(token: Any) -> str:
    if not isinstance(token, str) or _SHARE_TOKEN_RE.fullmatch(token.strip()) is None:
        raise PreviewContractError('share-invalid-token')
    return token.strip()


def normalize_invited_principals(raw: Any, *, tenant_id: str) -> Tuple[str, ...]:
    """Normalize invited principal entries into canonical `tenant_id:principal_id` strings."""
    if not isinstance(raw, (list, tuple)) or not raw:
        raise PreviewContractError('share-invited-principals-required')
    if len(raw) > MAX_INVITED_PRINCIPALS:
        raise PreviewContractError('share-too-many-invited-principals')
    out: List[str] = []
    for item in raw:
        if not isinstance(item, str) or not item.strip():
            raise PreviewContractError('share-invalid-invited-principal')
        val = item.strip()
        if _INVITED_ENTRY_RE.fullmatch(val) is None:
            raise PreviewContractError('share-invalid-invited-principal')
        if ':' in val:
            t_part, p_part = val.split(':', 1)
            _require_id(t_part, 'invited_tenant_id')
            _require_id(p_part, 'invited_principal_id')
            canonical = f'{t_part}:{p_part}'
        else:
            _require_id(val, 'invited_principal_id')
            canonical = f'{tenant_id}:{val}'
        if canonical not in out:
            out.append(canonical)
    return tuple(out)


def sanitize_transcript_text(text: str, *, redact_tokens: Sequence[str] = ()) -> str:
    """Redact host/sandbox paths, secret patterns, and explicit internal identifiers."""
    cleaned = _PRIVATE_KEY_BLOCK_RE.sub('[REDACTED_PRIVATE_KEY]', text)
    cleaned = _PRESIGNED_URL_QUERY_RE.sub(r'\1?[REDACTED_QUERY]', cleaned)
    cleaned = _JSON_SECRET_RE.sub('"[REDACTED_SECRET_FIELD]":"[REDACTED]"', cleaned)
    cleaned = _BEARER_TOKEN_RE.sub(r'\1 [REDACTED_CREDENTIAL]', cleaned)
    cleaned = _SECRET_ASSIGN_RE.sub('[REDACTED_SECRET]', cleaned)
    cleaned = _PREFIXED_TOKEN_RE.sub('[REDACTED_TOKEN]', cleaned)
    cleaned = _SANDBOX_ABS_PATH_RE.sub('[workspace-file]', cleaned)
    for tok in redact_tokens:
        if not isinstance(tok, str):
            continue
        t = tok.strip()
        if len(t) >= 4:
            cleaned = cleaned.replace(t, '[redacted]')
        elif len(t) >= 2:
            cleaned = re.sub(rf'(?<![A-Za-z0-9_]){re.escape(t)}(?![A-Za-z0-9_])', '[redacted]', cleaned)
        elif len(t) == 1:
            cleaned = re.sub(
                rf'(?i)(["\']?\b(?:tenant|session|principal)[_-]?id["\']?\s*[:=]\s*["\']?){re.escape(t)}(?=["\']?(?:\s|$|[,;}}\]]))',
                r'\1[redacted]',
                cleaned,
            )
    return cleaned


def sanitize_task_transcript(
    messages: Sequence[Mapping[str, Any]],
    *,
    redact_tokens: Sequence[str] = (),
) -> List[Dict[str, Any]]:
    """Produce a bounded, server-sanitized read-only transcript containing ONLY user/assistant prose."""
    out: List[Dict[str, Any]] = []
    total_chars = 0
    for idx, msg in enumerate(messages):
        if len(out) >= MAX_SHARE_TRANSCRIPT_MESSAGES or total_chars >= MAX_SHARE_TRANSCRIPT_TOTAL_CHARS:
            break
        if not isinstance(msg, Mapping):
            continue
        role = str(msg.get('role') or '').strip().lower()
        # Never export raw tool execution payloads, system prompts, or internal receipts
        if role not in ('user', 'assistant'):
            continue
        raw_content = msg.get('content')
        if not isinstance(raw_content, str):
            continue
        sanitized = sanitize_transcript_text(raw_content, redact_tokens=redact_tokens).strip()
        if not sanitized:
            continue
        remaining = MAX_SHARE_TRANSCRIPT_TOTAL_CHARS - total_chars
        budget = min(MAX_SHARE_TRANSCRIPT_CHARS_PER_MSG, remaining)
        truncated = len(sanitized) > budget
        snippet = sanitized[:budget]
        total_chars += len(snippet)
        out.append({
            'index': len(out),
            'role': role,
            'content': snippet,
            'truncated': truncated,
        })
    return out


@dataclass(frozen=True)
class ShareGrantCreateRequest:
    """Validated request to create a read-only task/artifact share grant."""

    session_id: str
    title: str
    description: str
    visibility: str
    expires_in_seconds: int
    items: Tuple[PreviewSource, ...]
    allowed_principals: Tuple[str, ...] = ()
    passcode: Optional[str] = None
    allow_download: bool = False
    allow_interactive_html: bool = False
    include_sanitized_transcript: bool = False
    max_views: Optional[int] = None
    reason: str = ''
    schema_version: int = CURRENT_PREVIEW_SCHEMA_VERSION

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any], *, tenant_id: str) -> 'ShareGrantCreateRequest':
        if not isinstance(payload, Mapping):
            raise PreviewContractError('share-create-payload-must-be-object')
        sv = _require_schema_version(payload, 'share')
        session_id = _require_id(payload.get('session_id'), 'session_id')
        title = str(payload.get('title') or '').strip()[:MAX_SHARE_TITLE_LEN]
        if not title:
            raise PreviewContractError('share-title-required')
        description = str(payload.get('description') or '').strip()[:MAX_SHARE_DESCRIPTION_LEN]
        visibility = _require_enum(payload.get('visibility', 'tenant_internal'), SHARE_VISIBILITIES, 'visibility')
        expires_in_seconds = _require_int_range(
            payload.get('expires_in_seconds', 24 * 3600),
            60,
            HARD_MAX_SHARE_TTL_SECONDS,
            'expires_in_seconds',
        )

        allowed_principals: Tuple[str, ...] = ()
        if visibility == 'invited_principals':
            allowed_principals = normalize_invited_principals(payload.get('allowed_principals'), tenant_id=tenant_id)
        elif payload.get('allowed_principals'):
            raise PreviewContractError('share-allowed-principals-only-for-invited-visibility')

        raw_passcode = payload.get('passcode')
        passcode: Optional[str] = None
        if raw_passcode is not None and str(raw_passcode) != '':
            if not isinstance(raw_passcode, str):
                raise PreviewContractError('share-invalid-passcode')
            pc = raw_passcode.strip()
            if len(pc) < MIN_PASSCODE_LEN or len(pc) > MAX_PASSCODE_LEN:
                raise PreviewContractError('share-passcode-length-out-of-range')
            passcode = pc

        allow_download = _require_bool(payload.get('allow_download', False), 'allow_download')
        allow_interactive_html = _require_bool(payload.get('allow_interactive_html', False), 'allow_interactive_html')
        include_transcript = _require_bool(
            payload.get('include_sanitized_transcript', False),
            'include_sanitized_transcript',
        )

        raw_max_views = payload.get('max_views')
        max_views: Optional[int] = None
        if raw_max_views is not None:
            max_views = _require_int_range(raw_max_views, 1, 1_000_000, 'max_views')

        raw_items = payload.get('items')
        if not isinstance(raw_items, (list, tuple)):
            raise PreviewContractError('share-items-must-be-list')
        if not raw_items and not include_transcript:
            raise PreviewContractError('share-must-include-items-or-transcript')
        if len(raw_items) > MAX_SHARE_ITEMS:
            raise PreviewContractError('share-too-many-items')

        items: List[PreviewSource] = []
        for raw_item in raw_items:
            if not isinstance(raw_item, Mapping):
                raise PreviewContractError('share-item-must-be-object')
            item_map = dict(raw_item)
            if 'session_id' not in item_map:
                item_map['session_id'] = session_id
            src = PreviewSource.from_payload(item_map)
            if src.kind not in SHAREABLE_SOURCE_KINDS:
                raise PreviewContractError('share-unsupported-item-kind', src.kind)
            if src.session_id != session_id:
                raise PreviewContractError('share-item-session-mismatch')
            items.append(src)

        reason = str(payload.get('reason') or '').strip()[:MAX_REASON_LEN]
        return cls(
            session_id=session_id,
            title=title,
            description=description,
            visibility=visibility,
            expires_in_seconds=expires_in_seconds,
            items=tuple(items),
            allowed_principals=allowed_principals,
            passcode=passcode,
            allow_download=allow_download,
            allow_interactive_html=allow_interactive_html,
            include_sanitized_transcript=include_transcript,
            max_views=max_views,
            reason=reason,
            schema_version=sv,
        )
