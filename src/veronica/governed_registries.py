"""Contract-whitelist-governed registries for Veronica extensibility (P2-03).

Zero external dependencies (Python 3.14+ stdlib only).

Architecture authority:
  Blueprint -> Contract -> Application -> Adapters / Modules

Governance invariants:
  - Every registry enforces a strict immutable contract whitelist (`allowed_keys`).
    Attempting to register or resolve a key outside the upstream contract whitelist
    fails closed with `GovernanceWhitelistError`.
  - No optional third-party runtime dependencies are imported here; adapter factories
    live exclusively inside `src/veronica/adapters/` and register themselves into
    these governed registries.
  - Honest maturity metadata (`honest_maturity`, `production_approved`) is preserved
    verbatim and cannot be escalated by registry registration.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import threading
from typing import Any, Callable, Dict, FrozenSet, Generic, Iterable, Mapping, Optional, Sequence, Tuple, TypeVar

from veronica.office_ooxml_patch import SUPPORTED_PATCH_OPERATIONS
from veronica.preview_contract import (
    CLOUD_FS_PROVIDERS,
    DEFAULT_EDIT_MODE_BY_FORMAT,
    DEFAULT_ISOLATION_TIER_BY_FORMAT,
    DEFAULT_TRANSPORT_BY_FORMAT,
    OBJECT_STORAGE_PROVIDERS,
    OFFICE_ENGINE_PROVIDERS,
    OFFICE_FORMATS,
    PREVIEW_FORMATS,
    STORAGE_BACKEND_KINDS,
    WRITABLE_OFFICE_FORMATS,
)


ALLOWED_LLM_PROVIDER_KINDS: Tuple[str, ...] = (
    'openai_compat',
    'stub',
)

ALLOWED_STORAGE_PROTOCOLS: Tuple[str, ...] = OBJECT_STORAGE_PROVIDERS + CLOUD_FS_PROVIDERS


class GovernanceWhitelistError(ValueError):
    """Raised fail-closed when registering or resolving a non-whitelisted extension key."""


_T = TypeVar('_T')


class _WhitelistedRegistry(Generic[_T]):
    """Thread-safe, contract-whitelist-governed immutable-entry registry base."""

    def __init__(self, *, domain: str, allowed_keys: Iterable[str]) -> None:
        self._domain = str(domain)
        self._allowed: FrozenSet[str] = frozenset(str(k) for k in allowed_keys)
        self._entries: Dict[str, _T] = {}
        self._lock = threading.RLock()

    @property
    def domain(self) -> str:
        return self._domain

    @property
    def allowed_keys(self) -> FrozenSet[str]:
        return self._allowed

    def _validate_key(self, key: str) -> str:
        norm = str(key or '').strip()
        if not norm or norm not in self._allowed:
            raise GovernanceWhitelistError(f'{self._domain}-not-whitelisted:{norm}')
        return norm

    def register(self, key: str, entry: _T, *, replace: bool = False) -> _T:
        norm = self._validate_key(key)
        with self._lock:
            if norm in self._entries and not replace:
                raise GovernanceWhitelistError(f'{self._domain}-already-registered:{norm}')
            self._entries[norm] = entry
            return entry

    def get(self, key: str) -> Optional[_T]:
        norm = str(key or '').strip()
        if norm not in self._allowed:
            return None
        with self._lock:
            return self._entries.get(norm)

    def require(self, key: str) -> _T:
        norm = self._validate_key(key)
        with self._lock:
            entry = self._entries.get(norm)
        if entry is None:
            raise GovernanceWhitelistError(f'{self._domain}-unregistered:{norm}')
        return entry

    def list_keys(self) -> Tuple[str, ...]:
        with self._lock:
            return tuple(sorted(self._entries.keys()))

    def list_descriptors(self) -> Tuple[_T, ...]:
        with self._lock:
            return tuple(self._entries[k] for k in sorted(self._entries.keys()))

    def snapshot(self) -> Dict[str, _T]:
        with self._lock:
            return dict(self._entries)

    def __contains__(self, key: object) -> bool:
        if not isinstance(key, str):
            return False
        with self._lock:
            return key in self._entries

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)


# ── 1. OfficeEngineRegistry ──────────────────────────────────────────────────

@dataclass(frozen=True)
class OfficeEngineDescriptor:
    provider: str
    adapter_factory: Optional[Callable[[], Any]] = None
    supports_wopi: bool = False
    supports_jwt_callback: bool = False
    supports_edit: bool = False
    supports_present: bool = False
    honest_maturity: str = 'candidate_runtime'
    production_approved: bool = False
    supported_formats: Tuple[str, ...] = OFFICE_FORMATS

    def to_public_dict(self) -> Dict[str, Any]:
        return {
            'provider': self.provider,
            'supports_wopi': self.supports_wopi,
            'supports_jwt_callback': self.supports_jwt_callback,
            'supports_edit': self.supports_edit,
            'supports_present': self.supports_present,
            'honest_maturity': self.honest_maturity,
            'production_approved': self.production_approved,
            'supported_formats': list(self.supported_formats),
            'has_adapter': self.adapter_factory is not None,
        }


class OfficeEngineRegistry(_WhitelistedRegistry[OfficeEngineDescriptor]):
    """Whitelist-governed registry of Boundary-4 Office engine providers."""

    def __init__(self, allowed_providers: Iterable[str] = OFFICE_ENGINE_PROVIDERS) -> None:
        super().__init__(domain='office-engine', allowed_keys=allowed_providers)
        self._instances: Dict[str, Any] = {}

    def register_descriptor(
        self,
        descriptor: OfficeEngineDescriptor,
        *,
        replace: bool = False,
    ) -> OfficeEngineDescriptor:
        if descriptor.production_approved:
            raise GovernanceWhitelistError(
                f'office-engine-production-approval-requires-formal-gate:{descriptor.provider}'
            )
        registered = self.register(descriptor.provider, descriptor, replace=replace)
        with self._lock:
            self._instances.pop(descriptor.provider, None)
        return registered

    def resolve_adapter(self, provider: str) -> Optional[Any]:
        desc = self.get(provider)
        if desc is None or desc.adapter_factory is None:
            return None
        with self._lock:
            inst = self._instances.get(desc.provider)
            if inst is None:
                inst = desc.adapter_factory()
                self._instances[desc.provider] = inst
            return inst


# ── 2. StorageProtocolRegistry ───────────────────────────────────────────────

@dataclass(frozen=True)
class StorageProtocolDescriptor:
    provider: str
    backend_kind: str
    auth_scheme: str
    supports_conditional_write_default: bool = False
    supports_create_only_default: bool = False
    supports_native_versioning: bool = False
    adapter_factory: Optional[Callable[..., Any]] = None
    notes: str = ''

    def to_public_dict(self) -> Dict[str, Any]:
        return {
            'provider': self.provider,
            'backend_kind': self.backend_kind,
            'auth_scheme': self.auth_scheme,
            'supports_conditional_write_default': self.supports_conditional_write_default,
            'supports_create_only_default': self.supports_create_only_default,
            'supports_native_versioning': self.supports_native_versioning,
            'notes': self.notes,
        }


class StorageProtocolRegistry(_WhitelistedRegistry[StorageProtocolDescriptor]):
    """Whitelist-governed registry of Object Storage and Cloud FS protocols."""

    def __init__(self, allowed_protocols: Iterable[str] = ALLOWED_STORAGE_PROTOCOLS) -> None:
        super().__init__(domain='storage-protocol', allowed_keys=allowed_protocols)

    def register_descriptor(
        self,
        descriptor: StorageProtocolDescriptor,
        *,
        replace: bool = False,
    ) -> StorageProtocolDescriptor:
        if descriptor.backend_kind not in STORAGE_BACKEND_KINDS:
            raise GovernanceWhitelistError(f'storage-backend-kind-not-whitelisted:{descriptor.backend_kind}')
        if descriptor.backend_kind == 'object_storage' and descriptor.provider not in OBJECT_STORAGE_PROVIDERS:
            raise GovernanceWhitelistError(f'storage-object-provider-mismatch:{descriptor.provider}')
        if descriptor.backend_kind == 'cloud_fs' and descriptor.provider not in CLOUD_FS_PROVIDERS:
            raise GovernanceWhitelistError(f'storage-cloudfs-provider-mismatch:{descriptor.provider}')
        return self.register(descriptor.provider, descriptor, replace=replace)


# ── 3. LlmProviderRegistry ───────────────────────────────────────────────────

@dataclass(frozen=True)
class LlmProviderDescriptor:
    provider_kind: str
    adapter_factory: Callable[[Mapping[str, Any]], Any]
    probe_fn: Optional[Callable[..., Dict[str, Any]]] = None
    requires_safe_egress: bool = True
    supports_streaming: bool = True
    supports_tools: bool = True
    honest_maturity: str = 'candidate_runtime'

    def to_public_dict(self) -> Dict[str, Any]:
        return {
            'provider_kind': self.provider_kind,
            'requires_safe_egress': self.requires_safe_egress,
            'supports_streaming': self.supports_streaming,
            'supports_tools': self.supports_tools,
            'has_probe': self.probe_fn is not None,
            'honest_maturity': self.honest_maturity,
        }


class LlmProviderRegistry(_WhitelistedRegistry[LlmProviderDescriptor]):
    """Whitelist-governed registry of LLM provider kinds (`openai_compat`, `stub`)."""

    def __init__(self, allowed_kinds: Iterable[str] = ALLOWED_LLM_PROVIDER_KINDS) -> None:
        super().__init__(domain='llm-provider', allowed_keys=allowed_kinds)

    def register_descriptor(
        self,
        descriptor: LlmProviderDescriptor,
        *,
        replace: bool = False,
    ) -> LlmProviderDescriptor:
        return self.register(descriptor.provider_kind, descriptor, replace=replace)

    def build_adapter(self, provider_kind: str, record: Mapping[str, Any]) -> Any:
        desc = self.require(provider_kind)
        return desc.adapter_factory(record)


# ── 4. FormatRuleRegistry ────────────────────────────────────────────────────

@dataclass(frozen=True)
class FormatRuleDescriptor:
    format: str
    default_mime: str
    extensions: Tuple[str, ...]
    default_transport: str
    default_isolation_tier: str
    default_edit_mode: str
    is_office: bool = False
    writable_office: bool = False
    structured_patch_operations: Tuple[str, ...] = field(default_factory=tuple)

    def to_public_dict(self) -> Dict[str, Any]:
        return {
            'format': self.format,
            'default_mime': self.default_mime,
            'extensions': list(self.extensions),
            'default_transport': self.default_transport,
            'default_isolation_tier': self.default_isolation_tier,
            'default_edit_mode': self.default_edit_mode,
            'is_office': self.is_office,
            'writable_office': self.writable_office,
            'structured_patch_operations': list(self.structured_patch_operations),
        }


class FormatRuleRegistry(_WhitelistedRegistry[FormatRuleDescriptor]):
    """Whitelist-governed registry of the 20 Preview formats and their canonical rules."""

    def __init__(self, allowed_formats: Iterable[str] = PREVIEW_FORMATS) -> None:
        super().__init__(domain='preview-format', allowed_keys=allowed_formats)
        self._ext_index: Dict[str, str] = {}

    def register_descriptor(
        self,
        descriptor: FormatRuleDescriptor,
        *,
        replace: bool = False,
    ) -> FormatRuleDescriptor:
        with self._lock:
            registered = self.register(descriptor.format, descriptor, replace=replace)
            if replace:
                stale = [k for k, v in self._ext_index.items() if v == descriptor.format]
                for k in stale:
                    del self._ext_index[k]
            for ext in descriptor.extensions:
                norm_ext = str(ext).lower().lstrip('.')
                if norm_ext:
                    self._ext_index[norm_ext] = descriptor.format
            return registered

    def resolve_by_extension(self, extension: str) -> Optional[FormatRuleDescriptor]:
        norm = str(extension or '').lower().lstrip('.')
        with self._lock:
            fmt = self._ext_index.get(norm)
        return self.get(fmt) if fmt else None

    def representation_profile(self, fmt: str) -> Tuple[str, str, str]:
        desc = self.get(fmt)
        if desc is not None:
            return (desc.default_transport, desc.default_isolation_tier, desc.default_edit_mode)
        return (
            DEFAULT_TRANSPORT_BY_FORMAT.get(fmt, 'derived_artifact'),
            DEFAULT_ISOLATION_TIER_BY_FORMAT.get(fmt, 'trusted_ui'),
            DEFAULT_EDIT_MODE_BY_FORMAT.get(fmt, 'none'),
        )


def build_default_format_rule_registry(
    *,
    mime_by_format: Mapping[str, str],
    extensions_by_format: Mapping[str, Sequence[str]],
) -> FormatRuleRegistry:
    """Populate a `FormatRuleRegistry` covering all 20 governed `PREVIEW_FORMATS`."""
    reg = FormatRuleRegistry()
    for fmt in PREVIEW_FORMATS:
        reg.register_descriptor(
            FormatRuleDescriptor(
                format=fmt,
                default_mime=str(mime_by_format.get(fmt, 'application/octet-stream')),
                extensions=tuple(sorted(str(e).lower().lstrip('.') for e in extensions_by_format.get(fmt, ()))),
                default_transport=DEFAULT_TRANSPORT_BY_FORMAT.get(fmt, 'derived_artifact'),
                default_isolation_tier=DEFAULT_ISOLATION_TIER_BY_FORMAT.get(fmt, 'trusted_ui'),
                default_edit_mode=DEFAULT_EDIT_MODE_BY_FORMAT.get(fmt, 'none'),
                is_office=(fmt in OFFICE_FORMATS),
                writable_office=(fmt in WRITABLE_OFFICE_FORMATS),
                structured_patch_operations=tuple(SUPPORTED_PATCH_OPERATIONS.get(fmt, ())),
            )
        )
    return reg


__all__ = (
    'ALLOWED_LLM_PROVIDER_KINDS',
    'ALLOWED_STORAGE_PROTOCOLS',
    'FormatRuleDescriptor',
    'FormatRuleRegistry',
    'GovernanceWhitelistError',
    'LlmProviderDescriptor',
    'LlmProviderRegistry',
    'OfficeEngineDescriptor',
    'OfficeEngineRegistry',
    'StorageProtocolDescriptor',
    'StorageProtocolRegistry',
    'build_default_format_rule_registry',
)
