"""Domain contracts and outbound governance rules for Isolated External Media Handoff (CAP-14).

Zero external dependencies (Python 3.14+ stdlib only). Domain-neutral by design.

Security & governance invariants:
- Strictly separate from human `PreviewShareService` (`auth_tier = 'public_handoff'`).
- Inherits Veronica's default-closed `TenantPreviewPolicy`: external handoff is DENIED unless
  `allow_external_share`, `allow_public_link_share`, `allow_share_download`, and
  `formats['image'].allow_download` are ALL explicitly enabled AND share watermarking is NOT
  blocking raw unwatermarked export.
- Initial media allowlist is strictly PNG and JPEG that already passed full `ArtifactDelivery`
  acceptance + r36 authority validation (magic bytes + trailer re-verified).
- Fetch counts and total egress byte budgets are bound to the parent handoff & slot so repeated
  `prepare` calls can NEVER reset or amplify budgets.
- `user_confirmed` explicitly carries `confirmation_basis: 'self_reported_by_caller'` and
  `third_party_delivery_verified: false`.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import secrets
from typing import Any, Dict, Optional, Tuple


HANDOFF_ID_RE = re.compile(r'^hnd_[0-9a-f]{32}$')
HANDOFF_TOKEN_RE = re.compile(r'^vhnd_[A-Za-z0-9_-]{32,96}$')
MEDIA_CAP_RE = re.compile(r'^vmcp_[A-Za-z0-9_-]{32,96}$')
HANDOFF_MEDIA_FILENAME_RE = re.compile(r'^[0-9]{2}\.(?:png|jpg)$')
REVISION_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$')

MAX_HANDOFF_SLOTS = 18
MAX_SINGLE_SLOT_BYTES = 16 * 1024 * 1024
MAX_TOTAL_SOURCE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_EGRESS_CAP_BYTES = 128 * 1024 * 1024
MAX_SLOT_FETCHES = 12
MAX_PREPARES_PER_HANDOFF = 5
MAX_ACTIVE_HANDOFFS_PER_TENANT = 32
MIN_HANDOFF_TTL_SECONDS = 60
MAX_HANDOFF_TTL_SECONDS = 1800
DEFAULT_HANDOFF_TTL_SECONDS = 900
MEDIA_CAP_MAX_TTL_SECONDS = 300
MAX_TITLE_CHARS = 160
MAX_PLAIN_TEXT_CHARS = 16384

ALLOWED_HANDOFF_REPRESENTATIONS = frozenset(('png', 'jpeg'))
HANDOFF_ACTIVE_STATUSES = frozenset(('handoff_issued', 'launch_requested', 'user_confirmed'))


class MediaHandoffError(Exception):
    def __init__(self, status_code: int, code: str, *, detail: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.detail = dict(detail or {})


def hash_handoff_secret(raw: str) -> str:
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def generate_handoff_id() -> str:
    return f'hnd_{secrets.token_hex(16)}'


def generate_handoff_token() -> str:
    return f'vhnd_{secrets.token_urlsafe(32)}'


def generate_media_cap() -> str:
    return f'vmcp_{secrets.token_urlsafe(32)}'


def validate_handoff_id(raw: Any) -> str:
    if not isinstance(raw, str) or not HANDOFF_ID_RE.match(raw.strip()):
        raise MediaHandoffError(400, 'handoff-invalid-id')
    return raw.strip()


def validate_handoff_token(raw: Any) -> str:
    if not isinstance(raw, str) or not HANDOFF_TOKEN_RE.match(raw.strip()):
        raise MediaHandoffError(404, 'handoff-not-found')
    return raw.strip()


def validate_media_cap(raw: Any) -> str:
    if not isinstance(raw, str) or not MEDIA_CAP_RE.match(raw.strip()):
        raise MediaHandoffError(404, 'handoff-media-not-found')
    return raw.strip()


def validate_media_filename(raw: Any) -> str:
    if not isinstance(raw, str) or not HANDOFF_MEDIA_FILENAME_RE.match(raw.strip()):
        raise MediaHandoffError(404, 'handoff-media-not-found')
    return raw.strip()


def verify_handoff_image_bytes(data: bytes, expected_representation: str) -> Tuple[str, str]:
    """Verify exact PNG/JPEG magic bytes + trailer matching already-admitted delivery representation."""
    if not data or len(data) > MAX_SINGLE_SLOT_BYTES:
        raise MediaHandoffError(413, 'handoff-media-size-invalid')
    if expected_representation == 'png':
        if data.startswith(b'\x89PNG\r\n\x1a\n') and data.endswith(b'IEND\xaeB`\x82'):
            return 'image/png', 'png'
        raise MediaHandoffError(422, 'handoff-media-magic-mismatch')
    if expected_representation == 'jpeg':
        if data.startswith(b'\xff\xd8\xff') and data.endswith(b'\xff\xd9'):
            return 'image/jpeg', 'jpg'
        raise MediaHandoffError(422, 'handoff-media-magic-mismatch')
    raise MediaHandoffError(415, 'handoff-unsupported-media-type')


def enforce_handoff_outbound_policy(
    policy: Any,
    *,
    ttl_seconds: Optional[int] = None,
) -> Tuple[int, int, int]:
    """Enforce default-closed `TenantPreviewPolicy` outbound governance for raw media handoff.

    Returns `(effective_max_file_bytes, effective_max_total_bytes, effective_max_active)`.
    """
    if policy is None:
        raise MediaHandoffError(403, 'handoff-policy-unavailable')
    if not bool(getattr(policy, 'allow_external_share', False)):
        raise MediaHandoffError(403, 'handoff-policy-external-share-disabled')
    if not bool(getattr(policy, 'allow_public_link_share', False)):
        raise MediaHandoffError(403, 'handoff-policy-public-link-disabled')
    if not bool(getattr(policy, 'allow_share_download', False)):
        raise MediaHandoffError(403, 'handoff-policy-download-disabled')
    rule_fn = getattr(policy, 'rule_for', None)
    if callable(rule_fn):
        img_rule = rule_fn('image')
        if not bool(getattr(img_rule, 'allow_preview', False)):
            raise MediaHandoffError(403, 'handoff-policy-image-preview-disabled')
        if not bool(getattr(img_rule, 'allow_download', False)):
            raise MediaHandoffError(403, 'handoff-policy-image-download-disabled')
    wm = getattr(policy, 'watermark', None)
    if wm is not None:
        if bool(getattr(wm, 'enabled', False)) and (
            bool(getattr(wm, 'apply_to_share', True)) or bool(getattr(wm, 'enforced', False))
        ):
            raise MediaHandoffError(403, 'handoff-policy-watermark-blocks-raw-export')
    if ttl_seconds is not None:
        max_policy_ttl = int(getattr(policy, 'max_share_ttl_seconds', MAX_HANDOFF_TTL_SECONDS))
        if ttl_seconds > max_policy_ttl:
            raise MediaHandoffError(
                400,
                'handoff-ttl-exceeds-policy-limit',
                detail={'max_ttl_seconds': min(MAX_HANDOFF_TTL_SECONDS, max_policy_ttl)},
            )
    policy_max_file = int(getattr(policy, 'max_file_bytes', MAX_SINGLE_SLOT_BYTES))
    policy_max_total = int(getattr(policy, 'max_share_total_bytes', MAX_TOTAL_SOURCE_BYTES))
    policy_max_active = int(getattr(policy, 'max_active_shares_per_tenant', MAX_ACTIVE_HANDOFFS_PER_TENANT))
    return (
        max(1, min(MAX_SINGLE_SLOT_BYTES, policy_max_file)),
        max(1, min(MAX_TOTAL_SOURCE_BYTES, policy_max_total)),
        max(1, min(MAX_ACTIVE_HANDOFFS_PER_TENANT, policy_max_active)),
    )


def parse_single_byte_range(raw_range: Optional[str], total_size: int) -> Tuple[str, int, int]:
    """Parse strict RFC 9110 single byte range (`full`, `partial`, or `unsatisfiable`).

    Rejects multi-range headers (`bytes=0-1,2-3`) as `unsatisfiable` (416) so egress budgets
    remain deterministic and bounded.
    """
    if total_size <= 0:
        return ('unsatisfiable', 0, 0)
    if raw_range is None or not raw_range.strip():
        return ('full', 0, total_size - 1)
    header = raw_range.strip()
    if not header.lower().startswith('bytes='):
        return ('unsatisfiable', 0, 0)
    spec = header[6:].strip()
    if not spec or ',' in spec or '-' not in spec:
        return ('unsatisfiable', 0, 0)
    start_s, end_s = spec.split('-', 1)
    start_s = start_s.strip()
    end_s = end_s.strip()
    if not start_s and not end_s:
        return ('unsatisfiable', 0, 0)
    if not start_s:
        # Suffix range: bytes=-N
        if not end_s.isascii() or not end_s.isdigit():
            return ('unsatisfiable', 0, 0)
        suffix_len = int(end_s)
        if suffix_len <= 0:
            return ('unsatisfiable', 0, 0)
        start = max(0, total_size - suffix_len)
        return ('partial', start, total_size - 1)
    if not start_s.isascii() or not start_s.isdigit():
        return ('unsatisfiable', 0, 0)
    start = int(start_s)
    if start >= total_size:
        return ('unsatisfiable', 0, 0)
    if not end_s:
        return ('partial', start, total_size - 1)
    if not end_s.isascii() or not end_s.isdigit():
        return ('unsatisfiable', 0, 0)
    end = min(int(end_s), total_size - 1)
    if end < start:
        return ('unsatisfiable', 0, 0)
    return ('partial', start, end)


@dataclass(frozen=True)
class MediaHandoffSlotRecord:
    handoff_id: str
    slot_index: int
    filename: str
    revision_id: str
    entry_id: str
    sha256: str
    media_type: str
    representation: str
    byte_length: int
    fetch_count: int
    max_fetches: int

    def to_tenant_dict(self) -> Dict[str, Any]:
        return {
            'slot_index': self.slot_index,
            'filename': self.filename,
            'revision_id': self.revision_id,
            'sha256': self.sha256,
            'media_type': self.media_type,
            'byte_length': self.byte_length,
            'fetch_count': self.fetch_count,
            'max_fetches': self.max_fetches,
        }

    def to_public_dict(self) -> Dict[str, Any]:
        """Redacted public slot view (NEVER leaks `revision_id` or `entry_id`)."""
        return {
            'slot_index': self.slot_index,
            'filename': self.filename,
            'media_type': self.media_type,
            'byte_length': self.byte_length,
            'remaining_fetches': max(0, self.max_fetches - self.fetch_count),
        }


@dataclass(frozen=True)
class MediaHandoffRecord:
    handoff_id: str
    tenant_id: str
    owner_principal_id: str
    session_id: str
    app_id: Optional[str]
    title: str
    plain_text: str
    status: str
    prepare_count: int
    max_prepares: int
    total_egress_bytes: int
    max_total_egress_bytes: int
    total_source_bytes: int
    ttl_seconds: int
    created_at: int
    updated_at: int
    expires_at: int
    revoked_at: Optional[int]
    revoked_reason: str
    confirmed_at: Optional[int]
    slots: Tuple[MediaHandoffSlotRecord, ...]

    def to_tenant_dict(self) -> Dict[str, Any]:
        return {
            'handoff_id': self.handoff_id,
            'session_id': self.session_id,
            'app_id': self.app_id,
            'title': self.title,
            'plain_text': self.plain_text,
            'status': self.status,
            'confirmation_basis': 'self_reported_by_caller' if self.status == 'user_confirmed' else None,
            'third_party_delivery_verified': False,
            'prepare_count': self.prepare_count,
            'max_prepares': self.max_prepares,
            'total_egress_bytes': self.total_egress_bytes,
            'max_total_egress_bytes': self.max_total_egress_bytes,
            'total_source_bytes': self.total_source_bytes,
            'ttl_seconds': self.ttl_seconds,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'expires_at': self.expires_at,
            'revoked_at': self.revoked_at,
            'revoked_reason': self.revoked_reason,
            'confirmed_at': self.confirmed_at,
            'slots': [s.to_tenant_dict() for s in self.slots],
        }

    def to_public_dict(self) -> Dict[str, Any]:
        """Sanitized public view (NEVER leaks tenant_id, principal_id, session_id, revision_id)."""
        return {
            'title': self.title,
            'plain_text': self.plain_text,
            'status': self.status,
            'expires_at': self.expires_at,
            'remaining_prepares': max(0, self.max_prepares - self.prepare_count),
            'slots': [s.to_public_dict() for s in self.slots],
        }


@dataclass(frozen=True)
class HandoffErasureReport:
    ok: bool
    barrier_written: bool
    purged_handoffs: int
    purged_slots: int
    purged_caps: int
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'ok': self.ok,
            'barrier_written': self.barrier_written,
            'purged_handoffs': self.purged_handoffs,
            'purged_slots': self.purged_slots,
            'purged_caps': self.purged_caps,
            'error': self.error,
        }
