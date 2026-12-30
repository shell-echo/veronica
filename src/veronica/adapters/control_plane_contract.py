"""Framework-free Enterprise Control Plane storage port, SQLite WAL adapter, and lazy PostgreSQL adapter.

Provides multi-tenant Control Plane persistence for:
  1. Tenant Registry & Lifecycle (`active` -> `suspended` -> `archived`, quotas, metadata, version CAS).
  2. Dynamic RBAC Policies (`scope='platform'` and `scope='tenant'`, version CAS, atomic anti-lockout validation).
  3. Append-only SHA-256 hash-chained Control Plane Audit Ledger (`control_plane_audit`).

Invariants:
  - Pure Python 3.14+ standard library; `asyncpg` is imported lazily only when PostgreSQL is configured.
  - SQLite store lives at `<data_dir>/control_plane/control_plane.db` (`.db`, never `.sqlite`) so
    per-work-order `rglob('*.sqlite')` 17-store accounting invariants remain completely undisturbed.
  - Rejects symlinks on control plane directory and database file, enables WAL + FULL + foreign_keys + secure_delete.
  - Honesty boundary: operational control plane prototype; does NOT alter formal Gate or production approval status.
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import struct
import threading
import time
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Protocol, Tuple, runtime_checkable
from urllib import parse as urlparse



CONTROL_PLANE_DB_DIRNAME = 'control_plane'
CONTROL_PLANE_DB_FILENAME = 'control_plane.db'
CONTROL_PLANE_SCHEMA_VERSION = 1

TENANT_STATES: Tuple[str, ...] = ('active', 'suspended', 'archived')
_ALLOWED_TRANSITIONS: Mapping[str, Tuple[str, ...]] = {
    'active': ('suspended', 'archived'),
    'suspended': ('active', 'archived'),
    'archived': (),
}

DEFAULT_TENANT_QUOTA: Mapping[str, int] = {
    'max_active_streams': 16,
    'max_concurrent_runs': 16,
    'max_grants': 1000,
    'max_budget_tokens_per_day': 1000000,
    'max_session_entries': 2048,
}

DEFAULT_TENANT_METADATA: Mapping[str, Any] = {
    'region': 'local',
    'plan': 'prototype',
    'labels': {},
}

_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
_MODEL_ROLE_ID_RE = re.compile(r'^[a-z][a-z0-9_-]{1,63}\Z')
_CAPABILITY_TOKEN_RE = re.compile(r'^[a-z][a-z0-9_:-]{1,63}\Z')
_ENV_VAR_RE = re.compile(r'^[A-Z][A-Z0-9_]{1,63}\Z')
_MODEL_PATTERN_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,126}\*?\Z')
_OFFERING_MODEL_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}\Z')
_PROVIDER_KINDS: Tuple[str, ...] = ('openai_compat', 'stub')
SELECTION_STRATEGIES: Tuple[str, ...] = ('priority', 'lowest_cost', 'lowest_latency', 'highest_capacity')
_ROUTING_SURFACES: Tuple[str, ...] = ('sync', 'sse', 'ws')
_MAX_DESCRIPTION_LEN = 512
_MAX_ICON_LEN = 512
_ALLOWED_ICON_RASTER_EXTENSIONS: Tuple[str, ...] = (
    '.png',
    '.jpg',
    '.jpeg',
    '.webp',
    '.gif',
    '.avif',
    '.ico',
)
BUILTIN_MODEL_ICON_KEYS: Tuple[str, ...] = (
    'deepseek',
    'deepseek-reasoner',
    'openai',
    'anthropic',
    'claude',
    'gemini',
    'qwen',
    'glm',
    'moonshot',
    'kimi',
    'llama',
    'mistral',
    'cohere',
    'xai',
    'grok',
    'minimax',
    'doubao',
    'ollama',
    'vllm',
    'vision',
    'image',
    'arbiter',
    'reasoning',
    'audio',
    'video',
    'code',
    'auto',
    'sparkle',
    'cpu',
    'globe',
    'bot',
    'zap',
    'openrouter',
    'azure',
    'bedrock',
    'vertex',
    'siliconflow',
    'volcengine',
    'aliyun',
    'huggingface',
    'perplexity',
    'nvidia',
    'hunyuan',
    'stepfun',
    'yi',
    'baichuan',
)
_BUILTIN_MODEL_ICON_KEY_SET = frozenset(BUILTIN_MODEL_ICON_KEYS)
CONTROL_PLANE_UNSET: Any = object()

BUILTIN_MODEL_ROLES: Tuple[Mapping[str, Any], ...] = (
    {
        'role_id': 'text_chat',
        'display_name': 'Text Chat & Tool Calling',
        'description': 'General text dialogue, reasoning, and governed tool calling.',
        'default_input_modalities': ('text',),
        'default_output_modalities': ('text', 'tool_call'),
        'allowed_completion_modes': ('sync', 'sse'),
        'default_usage_dimension': 'tokens',
        'default_allow_tool_calls': True,
        'require_structured_output': False,
        'metadata': {'category': 'foundation', 'extensible': True},
    },
    {
        'role_id': 'vision_understand',
        'display_name': 'Vision & Image Understanding',
        'description': 'Multimodal image and document comprehension with structured extraction.',
        'default_input_modalities': ('text', 'image'),
        'default_output_modalities': ('text', 'json'),
        'allowed_completion_modes': ('sync', 'sse'),
        'default_usage_dimension': 'tokens',
        'default_allow_tool_calls': True,
        'require_structured_output': False,
        'metadata': {'category': 'multimodal', 'extensible': True},
    },
    {
        'role_id': 'image_generation',
        'display_name': 'Image Generation',
        'description': 'Text-to-image and image-conditioned visual asset synthesis.',
        'default_input_modalities': ('text', 'image'),
        'default_output_modalities': ('artifact:image',),
        'allowed_completion_modes': ('sync', 'async_job'),
        'default_usage_dimension': 'images',
        'default_allow_tool_calls': False,
        'require_structured_output': False,
        'metadata': {'category': 'generative_media', 'extensible': True},
    },
    {
        'role_id': 'judge_arbiter',
        'display_name': 'Judge / Arbiter (JEV)',
        'description': 'Deterministic evaluation, safety arbitration, and structured verdict scoring without tool side effects.',
        'default_input_modalities': ('text',),
        'default_output_modalities': ('structured_verdict',),
        'allowed_completion_modes': ('sync',),
        'default_usage_dimension': 'evals',
        'default_allow_tool_calls': False,
        'require_structured_output': True,
        'metadata': {'category': 'governance_eval', 'extensible': True},
    },
    {
        'role_id': 'video_generation',
        'display_name': 'Video Generation',
        'description': 'Asynchronous video synthesis from text or reference frames.',
        'default_input_modalities': ('text', 'image'),
        'default_output_modalities': ('artifact:video',),
        'allowed_completion_modes': ('async_job',),
        'default_usage_dimension': 'video_seconds',
        'default_allow_tool_calls': False,
        'require_structured_output': False,
        'metadata': {'category': 'generative_media', 'extensible': True},
    },
    {
        'role_id': 'realtime_interactive',
        'display_name': 'Realtime Interactive',
        'description': 'Low-latency bidirectional audio/video/text interactive session models (reserved for Realtime Broker).',
        'default_input_modalities': ('audio', 'text'),
        'default_output_modalities': ('audio', 'text', 'action_intent'),
        'allowed_completion_modes': ('realtime',),
        'default_usage_dimension': 'session_seconds',
        'default_allow_tool_calls': True,
        'require_structured_output': False,
        'metadata': {'category': 'realtime', 'extensible': True},
    },
)


def default_builtin_model_roles() -> List[dict]:
    """Return canonical copies of built-in seed model roles (open for dynamic extension)."""
    out: List[dict] = []
    for spec in BUILTIN_MODEL_ROLES:
        out.append({
            'role_id': str(spec['role_id']),
            'display_name': str(spec['display_name']),
            'description': str(spec['description']),
            'default_input_modalities': list(spec['default_input_modalities']),
            'default_output_modalities': list(spec['default_output_modalities']),
            'allowed_completion_modes': list(spec['allowed_completion_modes']),
            'default_usage_dimension': str(spec['default_usage_dimension']),
            'default_allow_tool_calls': bool(spec['default_allow_tool_calls']),
            'require_structured_output': bool(spec['require_structured_output']),
            'builtin': True,
            'enabled': True,
            'version': 1,
            'metadata': dict(spec['metadata']),
            'created_at': '',
            'updated_at': '',
        })
    return out
_LOOPBACK_HOSTS = frozenset(('127.0.0.1', 'localhost', '::1'))
ALLOWED_PROVIDER_KEY_ENV_VARS_ENV = 'VERONICA_ALLOWED_PROVIDER_KEY_ENV_VARS'
_FORBIDDEN_ENV_PREFIXES: Tuple[str, ...] = (
    'VERONICA_INTERSERVICE_',
    'VERONICA_CONTROL_PLANE_',
    'VERONICA_AGENT_',
    'VERONICA_ED25519_',
    'VERONICA_HMAC_',
    'VERONICA_POSTGRES_',
    'STUDIO_',
    'AWS_',
    'GCP_',
    'AZURE_',
    'PG',
    'POSTGRES_',
    'DATABASE_',
    'DB_',
    'SSH_',
    'GITHUB_',
    'GITLAB_',
)
_FORBIDDEN_ENV_TOKENS: Tuple[str, ...] = (
    'SECRET',
    'PASSWORD',
    'PASSWD',
    'PRIVATE_KEY',
    'DSN',
    'COOKIE',
    'SESSION',
    'CREDENTIAL',
)
_ALLOWED_ENV_SUFFIXES: Tuple[str, ...] = ('_API_KEY', '_LLM_KEY')
_ALLOWED_ENV_PREFIX = 'VERONICA_LLM_KEY_'
_MAX_DISPLAY_NAME_LEN = 128
_MAX_REASON_LEN = 256
_MAX_METADATA_JSON_BYTES = 16384


class ControlPlaneConflictError(ValueError):
    """Raised on version CAS conflict, duplicate tenant, or invalid state transition (HTTP 409)."""


class ControlPlaneNotFoundError(LookupError):
    """Raised when a requested control plane resource does not exist (HTTP 404)."""


class TenantSuspendedError(PermissionError):
    """Raised when a tenant is suspended and cannot execute mutations or new streams (HTTP 423)."""


class TenantArchivedError(PermissionError):
    """Raised when a tenant is archived and permanently retired from active use (HTTP 410)."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def canonical_digest(obj: Any) -> str:
    return 'sha256:' + hashlib.sha256(_canonical_json(obj).encode('utf-8')).hexdigest()


def _validate_id(value: object, field: str) -> str:
    if not isinstance(value, str) or _SAFE_ID_RE.fullmatch(value) is None or '..' in value:
        raise ValueError(f'control-plane-invalid-{field}')
    return value


def _validate_display_name(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError('control-plane-invalid-display-name')
    cleaned = value.strip()
    if not cleaned or len(cleaned) > _MAX_DISPLAY_NAME_LEN:
        raise ValueError('control-plane-invalid-display-name')
    return cleaned


def _validate_reason(value: object, *, required: bool = False) -> str:
    if value is None:
        if required:
            raise ValueError('control-plane-reason-required')
        return ''
    if not isinstance(value, str):
        raise ValueError('control-plane-invalid-reason')
    cleaned = value.strip()
    if required and not cleaned:
        raise ValueError('control-plane-reason-required')
    if len(cleaned) > _MAX_REASON_LEN:
        raise ValueError('control-plane-invalid-reason')
    return cleaned


def normalize_tenant_quota(raw: Optional[Mapping[str, Any]], *, base: Optional[Mapping[str, int]] = None) -> Dict[str, int]:
    merged: Dict[str, int] = dict(base if base is not None else DEFAULT_TENANT_QUOTA)
    if raw is None:
        return merged
    if not isinstance(raw, Mapping):
        raise ValueError('control-plane-invalid-quota')
    for k, v in raw.items():
        if k not in DEFAULT_TENANT_QUOTA:
            raise ValueError(f'control-plane-unknown-quota-field:{k}')
        if type(v) is not int or v < 1 or v > 1_000_000_000:
            raise ValueError(f'control-plane-invalid-quota-value:{k}')
        merged[k] = v
    return merged


def normalize_tenant_metadata(
    raw: Optional[Mapping[str, Any]],
    *,
    base: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    merged: Dict[str, Any] = {
        'region': str((base or DEFAULT_TENANT_METADATA).get('region', 'local')),
        'plan': str((base or DEFAULT_TENANT_METADATA).get('plan', 'prototype')),
        'labels': dict((base or DEFAULT_TENANT_METADATA).get('labels', {})),
    }
    if raw is None:
        return merged
    if not isinstance(raw, Mapping):
        raise ValueError('control-plane-invalid-metadata')
    for k, v in raw.items():
        if k == 'region':
            if not isinstance(v, str) or not v.strip() or len(v.strip()) > 64:
                raise ValueError('control-plane-invalid-metadata-region')
            merged['region'] = v.strip()
        elif k == 'plan':
            if not isinstance(v, str) or not v.strip() or len(v.strip()) > 64:
                raise ValueError('control-plane-invalid-metadata-plan')
            merged['plan'] = v.strip()
        elif k == 'labels':
            if not isinstance(v, Mapping) or len(v) > 32:
                raise ValueError('control-plane-invalid-metadata-labels')
            labels: Dict[str, str] = {}
            for lk, lv in v.items():
                if not isinstance(lk, str) or not lk.strip() or len(lk.strip()) > 64:
                    raise ValueError('control-plane-invalid-metadata-label-key')
                if not isinstance(lv, str) or len(lv) > 128:
                    raise ValueError('control-plane-invalid-metadata-label-value')
                labels[lk.strip()] = lv
            merged['labels'] = labels
        else:
            raise ValueError(f'control-plane-unknown-metadata-field:{k}')
    if len(_canonical_json(merged).encode('utf-8')) > _MAX_METADATA_JSON_BYTES:
        raise ValueError('control-plane-metadata-too-large')
    return merged


def _validate_scope_and_tenant(scope: str, tenant_id: Optional[str]) -> Tuple[str, str]:
    if scope == 'platform':
        if tenant_id is not None and tenant_id != '':
            raise ValueError('control-plane-platform-scope-forbids-tenant')
        return 'platform', ''
    if scope == 'tenant':
        return 'tenant', _validate_id(tenant_id, 'tenant_id')
    raise ValueError(f'control-plane-invalid-scope:{scope}')


def _compute_audit_event_digest(
    *,
    event_id: str,
    tenant_id: Optional[str],
    actor_principal_id: str,
    action: str,
    request_digest: str,
    payload: Mapping[str, Any],
    previous_digest: Optional[str],
    created_at: str,
) -> str:
    body = {
        'format': 'veronica-control-plane-audit-v1',
        'event_id': event_id,
        'tenant_id': tenant_id,
        'actor_principal_id': actor_principal_id,
        'action': action,
        'request_digest': request_digest,
        'payload': payload,
        'previous_digest': previous_digest,
        'created_at': created_at,
    }
    return canonical_digest(body)


def verify_control_plane_audit_chain(events: List[Mapping[str, Any]]) -> Tuple[bool, Optional[str]]:
    """Verify hash-chain integrity across an ascending list of control-plane audit events."""
    prev: Optional[str] = None
    for idx, ev in enumerate(events):
        if not isinstance(ev, Mapping):
            return False, f'invalid-event-at-{idx}'
        if idx == 0:
            prev = ev.get('previous_digest')
        else:
            if ev.get('previous_digest') != prev:
                return False, f'chain-break-at-{idx}'
        expected = _compute_audit_event_digest(
            event_id=str(ev.get('event_id', '')),
            tenant_id=ev.get('tenant_id'),
            actor_principal_id=str(ev.get('actor_principal_id', '')),
            action=str(ev.get('action', '')),
            request_digest=str(ev.get('request_digest', '')),
            payload=ev.get('payload') if isinstance(ev.get('payload'), Mapping) else {},
            previous_digest=ev.get('previous_digest'),
            created_at=str(ev.get('created_at', '')),
        )
        if ev.get('event_digest') != expected:
            return False, f'digest-mismatch-at-{idx}'
        prev = expected
    return True, None


@runtime_checkable
class ControlPlaneStorePort(Protocol):
    """Framework-free storage port for Veronica Enterprise Control Plane state."""

    def create_tenant(
        self,
        *,
        tenant_id: str,
        display_name: str,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
        actor_authorizer: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> dict:
        ...

    def get_tenant(self, tenant_id: str) -> Optional[dict]:
        ...

    def list_tenants(self, *, state: Optional[str] = None) -> List[dict]:
        ...

    def update_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        quota: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
        actor_authorizer: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> dict:
        ...

    def transition_tenant(
        self,
        *,
        tenant_id: str,
        expected_version: int,
        target_state: str,
        actor: str,
        reason: str,
        request_digest: str,
        actor_authorizer: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> dict:
        ...

    def get_rbac_policy(self, *, scope: str, tenant_id: Optional[str] = None) -> Optional[dict]:
        ...

    def put_rbac_policy(
        self,
        *,
        scope: str,
        tenant_id: Optional[str] = None,
        expected_version: int,
        bindings: Mapping[str, List[str]],
        actor: str,
        reason: str,
        request_digest: str,
        anti_lockout_validator: Optional[Callable[[Optional[dict], Mapping[str, List[str]], Optional[dict]], None]] = None,
        actor_authorizer: Optional[Callable[[Optional[dict]], None]] = None,
    ) -> dict:
        ...

    def append_audit_event(
        self,
        *,
        tenant_id: Optional[str],
        actor_principal_id: str,
        action: str,
        request_digest: str,
        payload: Mapping[str, Any],
    ) -> dict:
        ...

    def list_audit_events(
        self,
        *,
        tenant_id: Optional[str] = None,
        limit: int = 100,
        cursor: Optional[str] = None,
    ) -> dict:
        ...

    def create_model_provider(
        self,
        *,
        provider_id: str,
        display_name: str,
        provider_kind: str,
        base_url: str = '',
        api_key_env_var: str = '',
        models: List[str],
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        timeout_seconds: float = 30.0,
        icon: Optional[str] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_model_provider(self, provider_id: str) -> Optional[dict]:
        ...

    def list_model_providers(
        self,
        *,
        tenant_scope: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        ...

    def update_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        base_url: Optional[str] = None,
        api_key_env_var: Optional[str] = None,
        models: Optional[List[str]] = None,
        enabled: Optional[bool] = None,
        timeout_seconds: Optional[float] = None,
        icon: Any = CONTROL_PLANE_UNSET,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        ...

    def delete_model_provider(
        self,
        *,
        provider_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def resolve_model_provider(self, *, tenant_id: str, model: str) -> Optional[dict]:
        ...

    def create_model_role(
        self,
        *,
        role_id: str,
        display_name: str,
        description: str = '',
        default_input_modalities: List[str],
        default_output_modalities: List[str],
        allowed_completion_modes: List[str],
        default_usage_dimension: str,
        default_allow_tool_calls: bool = True,
        require_structured_output: bool = False,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_model_role(self, role_id: str) -> Optional[dict]:
        ...

    def list_model_roles(self, *, enabled_only: bool = False) -> List[dict]:
        ...

    def update_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        default_input_modalities: Optional[List[str]] = None,
        default_output_modalities: Optional[List[str]] = None,
        allowed_completion_modes: Optional[List[str]] = None,
        default_usage_dimension: Optional[str] = None,
        default_allow_tool_calls: Optional[bool] = None,
        require_structured_output: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        ...

    def delete_model_role(
        self,
        *,
        role_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def create_model_offering(
        self,
        *,
        offering_id: str,
        provider_id: str,
        model_id: str,
        display_name: str,
        model_role: str,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: int = 128000,
        priority: int = 100,
        allow_tool_calls: Optional[bool] = None,
        tenant_scope: Optional[str] = None,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        icon: Optional[str] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_model_offering(self, offering_id: str) -> Optional[dict]:
        ...

    def list_model_offerings(
        self,
        *,
        tenant_scope: Optional[str] = None,
        model_role: Optional[str] = None,
        provider_id: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        ...

    def update_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        provider_id: Optional[str] = None,
        model_id: Optional[str] = None,
        display_name: Optional[str] = None,
        model_role: Optional[str] = None,
        input_modalities: Optional[List[str]] = None,
        output_modalities: Optional[List[str]] = None,
        completion_mode: Optional[str] = None,
        usage_dimension: Optional[str] = None,
        context_window: Optional[int] = None,
        priority: Optional[int] = None,
        allow_tool_calls: Optional[bool] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        icon: Any = CONTROL_PLANE_UNSET,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        ...

    def delete_model_offering(
        self,
        *,
        offering_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def resolve_model_offering(
        self,
        *,
        tenant_id: str,
        model_role: str,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        required_completion_mode: Optional[str] = None,
        allowed_models: Optional[List[str]] = None,
        explicit_model: Optional[str] = None,
        selection_strategy: str = 'priority',
        required_tier: Optional[str] = None,
        min_context_window: Optional[int] = None,
        max_cost_per_1k_tokens: Optional[float] = None,
        max_latency_ms: Optional[int] = None,
        exclude_provider_ids: Optional[List[str]] = None,
    ) -> dict:
        ...

    def inspect_explicit_model(self, *, tenant_id: str, model: str) -> dict:
        ...

    def create_routing_rule(
        self,
        *,
        rule_id: str,
        display_name: str,
        priority: int = 100,
        tenant_scope: Optional[str] = None,
        match: Optional[Mapping[str, Any]] = None,
        target_model_role: str,
        selection_strategy: str = 'priority',
        required_tier: Optional[str] = None,
        min_context_window: Optional[int] = None,
        max_cost_per_1k_tokens: Optional[float] = None,
        max_latency_ms: Optional[int] = None,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        enabled: bool = True,
        metadata: Optional[Mapping[str, Any]] = None,
        actor: str,
        request_digest: str,
    ) -> dict:
        ...

    def get_routing_rule(self, rule_id: str) -> Optional[dict]:
        ...

    def list_routing_rules(
        self,
        *,
        tenant_scope: Optional[str] = None,
        enabled_only: bool = False,
    ) -> List[dict]:
        ...

    def update_routing_rule(
        self,
        *,
        rule_id: str,
        expected_version: int,
        display_name: Optional[str] = None,
        priority: Optional[int] = None,
        match: Optional[Mapping[str, Any]] = None,
        target_model_role: Optional[str] = None,
        selection_strategy: Optional[str] = None,
        required_tier: Any = CONTROL_PLANE_UNSET,
        min_context_window: Any = CONTROL_PLANE_UNSET,
        max_cost_per_1k_tokens: Any = CONTROL_PLANE_UNSET,
        max_latency_ms: Any = CONTROL_PLANE_UNSET,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        enabled: Optional[bool] = None,
        metadata: Optional[Mapping[str, Any]] = None,
        description: Any = CONTROL_PLANE_UNSET,
        actor: str,
        reason: str = '',
        request_digest: str,
    ) -> dict:
        ...

    def delete_routing_rule(
        self,
        *,
        rule_id: str,
        expected_version: int,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def evaluate_routing_rules(
        self,
        *,
        tenant_id: str,
        task_tag: Optional[str] = None,
        has_tools: bool = False,
        input_modalities: Optional[List[str]] = None,
        required_input_modalities: Optional[List[str]] = None,
        required_output_modalities: Optional[List[str]] = None,
        required_completion_mode: Optional[str] = None,
        execution_surface: Optional[str] = None,
        prompt_chars: int = 0,
        allowed_models: Optional[List[str]] = None,
        exclude_provider_ids: Optional[List[str]] = None,
        observed_latency_by_offering: Optional[Mapping[str, int]] = None,
    ) -> dict:
        ...

    def record_provider_circuit_failure(
        self,
        provider_id: str,
        *,
        failure_threshold: int = 3,
        cooldown_seconds: float = 30.0,
        error: str = '',
        now_unix: Optional[float] = None,
    ) -> dict:
        ...

    def record_provider_circuit_success(
        self,
        provider_id: str,
        *,
        failure_threshold: int = 3,
        now_unix: Optional[float] = None,
    ) -> dict:
        ...

    def reset_provider_circuit(
        self,
        provider_id: str,
        *,
        actor: str,
        reason: str,
        request_digest: str,
    ) -> dict:
        ...

    def list_provider_circuit_states(
        self,
        *,
        failure_threshold: int = 3,
        now_unix: Optional[float] = None,
    ) -> Dict[str, dict]:
        ...

    def record_routing_decision(
        self,
        *,
        tenant_id: str,
        principal_id: str,
        execution_surface: str,
        requested_mode: str,
        task_tag: str = '',
        matched_rule_id: str = '',
        model_role: str = '',
        selection_strategy: str = 'priority',
        selected_offering_id: str = '',
        executed_offering_id: str = '',
        executed_provider_id: str = '',
        executed_model_id: str = '',
        failover_used: bool = False,
        executed_latency_ms: int = 0,
        outcome: str = 'succeeded',
        error_code: str = '',
        max_rows: int = 5000,
    ) -> dict:
        ...

    def list_routing_decisions(
        self,
        *,
        tenant_id: Optional[str] = None,
        outcome: Optional[str] = None,
        limit: int = 50,
    ) -> List[dict]:
        ...

    def summarize_routing_decisions(
        self,
        *,
        tenant_id: Optional[str] = None,
        window_hours: Optional[int] = None,
        max_rows: int = 5000,
    ) -> dict:
        ...

    def record_offering_telemetry_sample(
        self,
        offering_id: str,
        *,
        provider_id: str,
        model_id: str,
        latency_ms: int,
        success: bool,
        failover_used: bool = False,
        window_size: int = 64,
    ) -> Optional[dict]:
        ...

    def list_offering_telemetry_snapshots(self) -> Dict[str, dict]:
        ...

    def close(self) -> None:
        ...


def _validate_provider_kind(kind: object) -> str:
    if not isinstance(kind, str) or kind not in _PROVIDER_KINDS:
        raise ValueError(f'control-plane-invalid-provider-kind:{kind}')
    return kind


def _validate_provider_base_url(kind: str, raw_url: object) -> str:
    if kind == 'stub':
        if raw_url is None or raw_url == '':
            return ''
        if not isinstance(raw_url, str):
            raise ValueError('control-plane-invalid-provider-base-url')
        return ''
    if not isinstance(raw_url, str) or not raw_url.strip():
        raise ValueError('control-plane-provider-base-url-required')
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in raw_url.strip()):
        raise ValueError('control-plane-unsafe-provider-base-url')
    cleaned = raw_url.strip().rstrip('/')
    parsed = urlparse.urlsplit(cleaned)
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValueError('control-plane-unsafe-provider-base-url') from exc
    if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('control-plane-unsafe-provider-base-url')
    host = parsed.hostname.lower()
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        ip_obj = None
    if ip_obj is not None and (ip_obj.is_link_local or ip_obj.is_unspecified or ip_obj.is_multicast):
        raise ValueError('control-plane-provider-forbidden-ip')
    if parsed.scheme == 'https':
        return cleaned
    if parsed.scheme == 'http' and host in _LOOPBACK_HOSTS:
        return cleaned
    raise ValueError('control-plane-provider-cleartext-http-rejected')


def validate_provider_api_key_env_var(raw: object) -> str:
    """Validate that `api_key_env_var` is a safe LLM key env var name (blocks internal/infra secrets)."""
    if raw is None or raw == '':
        return ''
    if not isinstance(raw, str):
        raise ValueError('control-plane-invalid-api-key-env-var')
    cleaned = raw.strip()
    if not cleaned:
        return ''
    if _ENV_VAR_RE.fullmatch(cleaned) is None:
        raise ValueError('control-plane-invalid-api-key-env-var')
    if any(cleaned.startswith(pref) for pref in _FORBIDDEN_ENV_PREFIXES):
        raise ValueError('control-plane-forbidden-api-key-env-var')
    if any(tok in cleaned for tok in _FORBIDDEN_ENV_TOKENS):
        raise ValueError('control-plane-forbidden-api-key-env-var')
    explicit_allow = os.environ.get(ALLOWED_PROVIDER_KEY_ENV_VARS_ENV, '').strip()
    if explicit_allow:
        allowed_set = {x.strip() for x in explicit_allow.split(',') if x.strip()}
        if cleaned not in allowed_set:
            raise ValueError('control-plane-api-key-env-var-not-allowlisted')
        return cleaned
    if not (cleaned.startswith(_ALLOWED_ENV_PREFIX) or cleaned.endswith(_ALLOWED_ENV_SUFFIXES)):
        raise ValueError('control-plane-forbidden-api-key-env-var')
    return cleaned


_validate_api_key_env_var = validate_provider_api_key_env_var


def _validate_provider_models(raw: object) -> List[str]:
    if not isinstance(raw, list) or not raw or len(raw) > 64:
        raise ValueError('control-plane-invalid-provider-models')
    out: List[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            raise ValueError('control-plane-invalid-provider-models')
        cleaned = item.strip()
        if not cleaned or _MODEL_PATTERN_RE.fullmatch(cleaned) is None:
            raise ValueError(f'control-plane-invalid-model-pattern:{item}')
        if cleaned not in seen:
            seen.add(cleaned)
            out.append(cleaned)
    return out


def _validate_timeout_seconds(raw: object) -> float:
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError('control-plane-invalid-provider-timeout')
    val = float(raw)
    if not math.isfinite(val) or val < 1.0 or val > 300.0:
        raise ValueError('control-plane-invalid-provider-timeout')
    return val


_INVALID_PERCENT_ESCAPE_RE = re.compile(r'%(?![0-9A-Fa-f]{2})')


def _is_forbidden_icon_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if ip_obj.is_link_local or ip_obj.is_unspecified or ip_obj.is_multicast:
        return True
    if isinstance(ip_obj, ipaddress.IPv4Address) and ip_obj.packed[0] == 0:
        return True
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        mapped = ip_obj.ipv4_mapped
        if mapped.is_link_local or mapped.is_unspecified or mapped.is_multicast or mapped.packed[0] == 0:
            return True
    return False


def _has_unsafe_icon_path(path: str) -> bool:
    if not path or _INVALID_PERCENT_ESCAPE_RE.search(path):
        return True
    for seg in path.split('/'):
        if seg in ('.', '..'):
            return True
        decoded = urlparse.unquote(seg)
        if decoded in ('.', '..') or '/' in decoded or '\\' in decoded:
            return True
        if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in decoded):
            return True
    return False


def validate_model_icon(raw: object) -> str:
    """Validate optional model/provider icon key or safe HTTPS/same-origin raster image URL (fail-closed)."""
    if raw is None or raw == '':
        return ''
    if not isinstance(raw, str):
        raise ValueError('control-plane-invalid-icon')
    cleaned = raw.strip()
    if not cleaned:
        return ''
    if len(cleaned) > _MAX_ICON_LEN:
        raise ValueError('control-plane-icon-too-long')
    if any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in cleaned):
        raise ValueError('control-plane-unsafe-icon')
    if '\\' in cleaned or '#' in cleaned:
        raise ValueError('control-plane-unsafe-icon')
    lower = cleaned.lower()
    if lower in _BUILTIN_MODEL_ICON_KEY_SET:
        return lower
    if cleaned.startswith('/'):
        if cleaned.startswith('//'):
            raise ValueError('control-plane-unsafe-icon')
        parsed = urlparse.urlsplit(cleaned)
        if parsed.scheme or parsed.netloc or parsed.fragment:
            raise ValueError('control-plane-unsafe-icon')
        if _has_unsafe_icon_path(parsed.path):
            raise ValueError('control-plane-unsafe-icon')
        if not parsed.path.lower().endswith(_ALLOWED_ICON_RASTER_EXTENSIONS):
            raise ValueError('control-plane-icon-must-be-raster-image')
        return cleaned
    if ':' not in cleaned:
        raise ValueError(f'control-plane-unknown-icon-key:{cleaned[:64]}')
    parsed = urlparse.urlsplit(cleaned)
    if parsed.scheme.lower() != 'https':
        raise ValueError('control-plane-unsafe-icon-scheme')
    if not lower.startswith('https://'):
        raise ValueError('control-plane-unsafe-icon')
    try:
        _ = parsed.port
    except ValueError as exc:
        raise ValueError('control-plane-unsafe-icon') from exc
    if not parsed.hostname or '@' in parsed.netloc or parsed.username or parsed.password or parsed.fragment:
        raise ValueError('control-plane-unsafe-icon')
    host = parsed.hostname.lower().rstrip('.')
    if not host:
        raise ValueError('control-plane-unsafe-icon')
    ip_obj: Optional[ipaddress.IPv4Address | ipaddress.IPv6Address] = None
    try:
        ip_obj = ipaddress.ip_address(host)
    except ValueError:
        try:
            ip_obj = ipaddress.IPv4Address(socket.inet_aton(host))
        except OSError:
            ip_obj = None
    if ip_obj is not None and _is_forbidden_icon_ip(ip_obj):
        raise ValueError('control-plane-icon-forbidden-ip')
    if _has_unsafe_icon_path(parsed.path):
        raise ValueError('control-plane-unsafe-icon')
    if not parsed.path.lower().endswith(_ALLOWED_ICON_RASTER_EXTENSIONS):
        raise ValueError('control-plane-icon-must-be-raster-image')
    return cleaned


_validate_model_icon = validate_model_icon


def _validate_optional_tenant_scope(raw: object) -> str:
    if raw is None or raw == '':
        return ''
    return _validate_id(raw, 'tenant_scope')


def _match_model_score(patterns: List[str], model: str) -> int:
    best = 0
    for pat in patterns:
        if pat == model:
            return 3
        if pat.endswith('*'):
            prefix = pat[:-1]
            if model.startswith(prefix):
                best = max(best, 2 if prefix else 1)
    return best


def _select_best_provider(providers: List[dict], *, tenant_id: str, model: str) -> Optional[dict]:
    best_key: Optional[Tuple[int, int, str]] = None
    best_rec: Optional[dict] = None
    for rec in providers:
        if not rec.get('enabled'):
            continue
        scope = rec.get('tenant_scope')
        if scope is not None and scope != tenant_id:
            continue
        score = _match_model_score(rec.get('models', []), model)
        if score <= 0:
            continue
        scope_rank = 1 if scope == tenant_id else 0
        # Higher scope_rank wins, higher match score wins, deterministic lowest provider_id tiebreak.
        cand_key = (scope_rank, score, '')
        if best_key is None or (scope_rank, score) > (best_key[0], best_key[1]) or (
            (scope_rank, score) == (best_key[0], best_key[1]) and rec['provider_id'] < best_rec['provider_id']  # type: ignore[index]
        ):
            best_key = cand_key
            best_rec = rec
    return best_rec


def _validate_model_role_id(value: object) -> str:
    if not isinstance(value, str) or _MODEL_ROLE_ID_RE.fullmatch(value) is None:
        raise ValueError('control-plane-invalid-model-role-id')
    return value


def _validate_capability_token(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f'control-plane-invalid-{field}')
    cleaned = value.strip().lower()
    if not cleaned or _CAPABILITY_TOKEN_RE.fullmatch(cleaned) is None:
        raise ValueError(f'control-plane-invalid-{field}:{value}')
    return cleaned


def _validate_capability_token_list(
    raw: object,
    field: str,
    *,
    allow_empty: bool = False,
    max_items: int = 32,
) -> List[str]:
    if not isinstance(raw, list) or len(raw) > max_items:
        raise ValueError(f'control-plane-invalid-{field}')
    out: List[str] = []
    seen: set[str] = set()
    for item in raw:
        tok = _validate_capability_token(item, field)
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    if not allow_empty and not out:
        raise ValueError(f'control-plane-invalid-{field}')
    return out


def _validate_offering_model_id(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError('control-plane-invalid-offering-model-id')
    cleaned = value.strip()
    if not cleaned or _OFFERING_MODEL_ID_RE.fullmatch(cleaned) is None:
        raise ValueError(f'control-plane-invalid-offering-model-id:{value}')
    return cleaned


def _validate_role_description(value: object) -> str:
    if value is None:
        return ''
    if not isinstance(value, str):
        raise ValueError('control-plane-invalid-description')
    cleaned = value.strip()
    if len(cleaned) > _MAX_DESCRIPTION_LEN:
        raise ValueError('control-plane-invalid-description')
    return cleaned


def _validate_context_window(value: object) -> int:
    if type(value) is not int or value < 1 or value > 100_000_000:
        raise ValueError('control-plane-invalid-context-window')
    return value


def _validate_priority(value: object) -> int:
    if type(value) is not int or value < 0 or value > 100_000:
        raise ValueError('control-plane-invalid-priority')
    return value


def _validate_selection_strategy(value: object) -> str:
    if not isinstance(value, str) or value.strip().lower() not in SELECTION_STRATEGIES:
        raise ValueError(f'control-plane-invalid-selection-strategy:{value}')
    return value.strip().lower()


def _validate_tier(value: object) -> str:
    if value is None or value == '':
        return 'balanced'
    return _validate_capability_token(value, 'tier')


def _validate_optional_tier(value: object) -> Optional[str]:
    if value is None or value == '':
        return None
    return _validate_capability_token(value, 'required_tier')


def _validate_cost_per_1k_tokens(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError('control-plane-invalid-cost-per-1k-tokens')
    try:
        val = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('control-plane-invalid-cost-per-1k-tokens') from exc
    if not math.isfinite(val) or val < 0.0 or val > 10_000.0:
        raise ValueError('control-plane-invalid-cost-per-1k-tokens')
    return round(val, 6)


def _validate_optional_max_cost(value: object) -> Optional[float]:
    if value is None or value == '':
        return None
    return _validate_cost_per_1k_tokens(value)


def _validate_latency_ms(value: object) -> int:
    if type(value) is not int or value < 0 or value > 600_000:
        raise ValueError('control-plane-invalid-latency-ms')
    return value


def _validate_optional_min_context_window(value: object) -> Optional[int]:
    if type(value) is bool:
        raise ValueError('control-plane-invalid-context-window')
    if value is None or value == '' or (type(value) is int and value == 0):
        return None
    return _validate_context_window(value)


def _validate_optional_max_latency_ms(value: object) -> Optional[int]:
    if type(value) is bool:
        raise ValueError('control-plane-invalid-max-latency-ms')
    if value is None or value == '' or (type(value) is int and value == 0):
        return None
    val = _validate_latency_ms(value)
    if val < 1:
        raise ValueError('control-plane-invalid-max-latency-ms')
    return val


def _validate_routing_match(raw: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise ValueError('control-plane-invalid-routing-match')
    allowed_keys = {
        'task_tag', 'has_tools', 'input_modalities_contains',
        'execution_surface', 'min_prompt_chars', 'max_prompt_chars',
    }
    unknown = sorted(set(raw.keys()) - allowed_keys)
    if unknown:
        raise ValueError(f'control-plane-invalid-routing-match-field:{unknown[0]}')
    out: Dict[str, Any] = {}
    if 'task_tag' in raw and raw['task_tag'] is not None and raw['task_tag'] != '':
        out['task_tag'] = _validate_capability_token(raw['task_tag'], 'task_tag')
    if 'has_tools' in raw and raw['has_tools'] is not None:
        if type(raw['has_tools']) is not bool:
            raise ValueError('control-plane-invalid-routing-match-has-tools')
        out['has_tools'] = raw['has_tools']
    if 'input_modalities_contains' in raw and raw['input_modalities_contains'] is not None:
        mods = _validate_capability_token_list(raw['input_modalities_contains'], 'input_modalities_contains', allow_empty=True)
        if mods:
            out['input_modalities_contains'] = mods
    if 'execution_surface' in raw and raw['execution_surface'] is not None and raw['execution_surface'] != '':
        surf = str(raw['execution_surface']).strip().lower()
        if surf not in _ROUTING_SURFACES:
            raise ValueError(f'control-plane-invalid-routing-match-surface:{surf}')
        out['execution_surface'] = surf
    min_c: Optional[int] = None
    max_c: Optional[int] = None
    if 'min_prompt_chars' in raw and raw['min_prompt_chars'] is not None:
        if type(raw['min_prompt_chars']) is not int or raw['min_prompt_chars'] < 0 or raw['min_prompt_chars'] > 10_000_000:
            raise ValueError('control-plane-invalid-routing-match-min-prompt-chars')
        min_c = raw['min_prompt_chars']
        out['min_prompt_chars'] = min_c
    if 'max_prompt_chars' in raw and raw['max_prompt_chars'] is not None:
        if type(raw['max_prompt_chars']) is not int or raw['max_prompt_chars'] < 0 or raw['max_prompt_chars'] > 10_000_000:
            raise ValueError('control-plane-invalid-routing-match-max-prompt-chars')
        max_c = raw['max_prompt_chars']
        out['max_prompt_chars'] = max_c
    if min_c is not None and max_c is not None and min_c > max_c:
        raise ValueError('control-plane-invalid-routing-match-prompt-char-range')
    return out


_ROUTING_DECISION_SURFACES = frozenset(('sync', 'sse', 'ws'))
_ROUTING_DECISION_MODES = frozenset(('auto_route', 'model_role', 'explicit_model'))
_ROUTING_DECISION_OUTCOMES = frozenset(('succeeded', 'failed', 'rejected'))
_SAFE_ERROR_CODE_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,95}(?::[A-Za-z0-9_.-]{1,63}){0,2}\Z')
_SAFE_ERROR_CATEGORY_PREFIX_RE = re.compile(r'^([a-z][a-z0-9-]{2,63}):')


def _sanitize_decision_field(val: Optional[object], *, max_len: int = 128) -> str:
    if val is None:
        return ''
    cleaned = ''.join(ch if ord(ch) >= 0x20 and ord(ch) != 0x7F else ' ' for ch in str(val)).strip()
    return cleaned[:max_len]


def _sanitize_error_code(val: Optional[object]) -> str:
    """Restrict persisted routing decision error_code strictly to machine-safe tokens (zero PII/secrets)."""
    if val is None:
        return ''
    raw = str(val).strip()
    if not raw:
        return ''
    low = raw.lower()
    if (
        _SAFE_ERROR_CODE_RE.fullmatch(raw) is not None
        and '://' not in raw
        and not low.startswith(('http', 'https', 'postgres', 'bearer', 'sk-'))
    ):
        return raw
    m = _SAFE_ERROR_CATEGORY_PREFIX_RE.match(raw)
    if m is not None:
        cat = m.group(1)
        if cat not in ('http', 'https', 'postgres', 'bearer') and not cat.startswith('sk-'):
            return cat
    return 'execution-error'


def _normalize_routing_decision_input(
    *,
    tenant_id: str,
    principal_id: str,
    execution_surface: str,
    requested_mode: str,
    task_tag: str = '',
    matched_rule_id: str = '',
    model_role: str = '',
    selection_strategy: str = 'priority',
    selected_offering_id: str = '',
    executed_offering_id: str = '',
    executed_provider_id: str = '',
    executed_model_id: str = '',
    failover_used: bool = False,
    executed_latency_ms: int = 0,
    outcome: str = 'succeeded',
    error_code: str = '',
    max_rows: int = 5000,
) -> dict:
    t_id = _validate_id(tenant_id, 'tenant_id')
    p_id = _validate_id(principal_id, 'principal_id')
    surf = _sanitize_decision_field(execution_surface, max_len=16).lower()
    if surf not in _ROUTING_DECISION_SURFACES:
        raise ValueError(f'control-plane-routing-decision-invalid-surface:{surf}')
    mode = _sanitize_decision_field(requested_mode, max_len=32).lower()
    if mode not in _ROUTING_DECISION_MODES:
        raise ValueError(f'control-plane-routing-decision-invalid-mode:{mode}')
    out_val = _sanitize_decision_field(outcome, max_len=32).lower()
    if out_val not in _ROUTING_DECISION_OUTCOMES:
        raise ValueError(f'control-plane-routing-decision-invalid-outcome:{out_val}')
    if type(failover_used) is not bool:
        raise ValueError('control-plane-routing-decision-invalid-failover-used')
    if type(executed_latency_ms) is not int or executed_latency_ms < 0 or executed_latency_ms > 3_600_000:
        raise ValueError('control-plane-routing-decision-invalid-latency')
    if type(max_rows) is not int or not (1 <= max_rows <= 100_000):
        raise ValueError('control-plane-routing-decision-invalid-max-rows')
    return {
        'decision_id': f'rd-{secrets.token_hex(8)}',
        'tenant_id': t_id,
        'principal_id': p_id,
        'execution_surface': surf,
        'requested_mode': mode,
        'task_tag': _sanitize_decision_field(task_tag, max_len=64),
        'matched_rule_id': _sanitize_decision_field(matched_rule_id, max_len=64),
        'model_role': _sanitize_decision_field(model_role, max_len=64),
        'selection_strategy': _sanitize_decision_field(selection_strategy or 'priority', max_len=32),
        'selected_offering_id': _sanitize_decision_field(selected_offering_id, max_len=64),
        'executed_offering_id': _sanitize_decision_field(executed_offering_id, max_len=64),
        'executed_provider_id': _sanitize_decision_field(executed_provider_id, max_len=64),
        'executed_model_id': _sanitize_decision_field(executed_model_id, max_len=128),
        'failover_used': failover_used,
        'executed_latency_ms': executed_latency_ms,
        'outcome': out_val,
        'error_code': _sanitize_error_code(error_code),
        'created_at': _utc_now_iso(),
        'max_rows': max_rows,
    }


def _telemetry_percentile(sorted_vals: List[int], pct: float) -> int:
    if not sorted_vals:
        return 0
    idx = int(math.ceil((pct / 100.0) * len(sorted_vals))) - 1
    idx = max(0, min(len(sorted_vals) - 1, idx))
    return int(sorted_vals[idx])


def _format_offering_telemetry_snapshot(
    *,
    offering_id: str,
    provider_id: str,
    model_id: str,
    samples: List[int],
    success_count: int,
    failure_count: int,
    failover_in_count: int,
    updated_at: str = '',
) -> dict:
    clean_samples = [max(1, int(x)) for x in samples]
    sorted_vals = sorted(clean_samples)
    succ = max(0, int(success_count))
    fail = max(0, int(failure_count))
    total = succ + fail
    return {
        'offering_id': str(offering_id),
        'provider_id': str(provider_id),
        'model_id': str(model_id),
        'samples': clean_samples,
        'sample_count': len(sorted_vals),
        'observed_latency_ms_p50': _telemetry_percentile(sorted_vals, 50.0) if sorted_vals else None,
        'observed_latency_ms_p95': _telemetry_percentile(sorted_vals, 95.0) if sorted_vals else None,
        'success_count': succ,
        'failure_count': fail,
        'failover_in_count': max(0, int(failover_in_count)),
        'error_rate': round(fail / total, 4) if total > 0 else 0.0,
        'updated_at': str(updated_at),
    }


def _validate_telemetry_sample_input(
    offering_id: str,
    *,
    provider_id: str,
    model_id: str,
    latency_ms: int,
    success: bool,
    failover_used: bool,
    window_size: int,
) -> Tuple[str, str, str, int, bool, bool, int]:
    o_id = _validate_id(offering_id, 'offering_id')
    p_id = _validate_id(provider_id, 'provider_id')
    if not isinstance(model_id, str) or not model_id.strip():
        raise ValueError('control-plane-telemetry-invalid-model-id')
    clean_model = model_id.strip()[:128]
    if (
        isinstance(latency_ms, bool)
        or not isinstance(latency_ms, (int, float))
        or not math.isfinite(float(latency_ms))
    ):
        raise ValueError('control-plane-telemetry-invalid-latency')
    lat = max(1, min(3_600_000, int(round(float(latency_ms)))))
    if type(success) is not bool:
        raise ValueError('control-plane-telemetry-invalid-success')
    if type(failover_used) is not bool:
        raise ValueError('control-plane-telemetry-invalid-failover-used')
    if type(window_size) is not int or not (4 <= window_size <= 512):
        raise ValueError('control-plane-telemetry-invalid-window-size')
    return o_id, p_id, clean_model, lat, success, failover_used, window_size


def _validate_analytics_params(
    *,
    tenant_id: Optional[str] = None,
    window_hours: Optional[int] = None,
    max_rows: int = 5000,
) -> Tuple[Optional[str], Optional[int], Optional[str], int]:
    clean_tenant: Optional[str] = None
    if tenant_id is not None and tenant_id != '':
        clean_tenant = _validate_id(tenant_id, 'tenant_id')
    clean_hours: Optional[int] = None
    cutoff_iso: Optional[str] = None
    if window_hours is not None:
        if type(window_hours) is not int or not (1 <= window_hours <= 720):
            raise ValueError('control-plane-analytics-invalid-window-hours')
        clean_hours = window_hours
        cutoff_iso = (datetime.now(timezone.utc) - timedelta(hours=window_hours)).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    if type(max_rows) is not int or not (1 <= max_rows <= 50_000):
        raise ValueError('control-plane-analytics-invalid-max-rows')
    return clean_tenant, clean_hours, cutoff_iso, max_rows


def _aggregate_routing_decision_rows(
    rows: List[Tuple[str, str, str, str, str, bool, int, str]],
    *,
    tenant_id: Optional[str],
    window_hours: Optional[int],
) -> dict:
    """Pure deterministic zero-PII aggregation over routing decision tuples.

    Each tuple is `(execution_surface, requested_mode, matched_rule_id, model_role,
    executed_model_id, failover_used, executed_latency_ms, outcome)`.
    """
    total = len(rows)
    succ = 0
    fail = 0
    rej = 0
    fo_cnt = 0
    latencies: List[int] = []
    by_surface: Dict[str, int] = {'sync': 0, 'sse': 0, 'ws': 0}
    by_mode: Dict[str, int] = {'auto_route': 0, 'model_role': 0, 'explicit_model': 0}
    rule_acc: Dict[str, Dict[str, Any]] = {}
    model_acc: Dict[str, Dict[str, Any]] = {}

    for surf, mode, rule_id, _role, model_id, fo, lat_ms, out_val in rows:
        if out_val == 'succeeded':
            succ += 1
        elif out_val == 'failed':
            fail += 1
        elif out_val == 'rejected':
            rej += 1
        if fo:
            fo_cnt += 1
        if lat_ms > 0:
            latencies.append(lat_ms)
        if surf in by_surface:
            by_surface[surf] += 1
        if mode in by_mode:
            by_mode[mode] += 1
        if rule_id:
            ra = rule_acc.get(rule_id)
            if ra is None:
                ra = {'rule_id': rule_id, 'count': 0, 'failover_count': 0, 'lat_sum': 0, 'lat_cnt': 0}
                rule_acc[rule_id] = ra
            ra['count'] += 1
            if fo:
                ra['failover_count'] += 1
            if lat_ms > 0:
                ra['lat_sum'] += lat_ms
                ra['lat_cnt'] += 1
        if model_id:
            ma = model_acc.get(model_id)
            if ma is None:
                ma = {'model_id': model_id, 'count': 0, 'succeeded_count': 0, 'failed_count': 0, 'lat_sum': 0, 'lat_cnt': 0}
                model_acc[model_id] = ma
            ma['count'] += 1
            if out_val == 'succeeded':
                ma['succeeded_count'] += 1
            elif out_val == 'failed':
                ma['failed_count'] += 1
            if lat_ms > 0:
                ma['lat_sum'] += lat_ms
                ma['lat_cnt'] += 1

    sorted_lats = sorted(latencies)
    by_rule = sorted(
        (
            {
                'rule_id': v['rule_id'],
                'count': v['count'],
                'failover_count': v['failover_count'],
                'avg_latency_ms': int(round(v['lat_sum'] / v['lat_cnt'])) if v['lat_cnt'] > 0 else None,
            }
            for v in rule_acc.values()
        ),
        key=lambda x: (-int(x['count']), str(x['rule_id'])),
    )[:20]
    by_model = sorted(
        (
            {
                'model_id': v['model_id'],
                'count': v['count'],
                'succeeded_count': v['succeeded_count'],
                'failed_count': v['failed_count'],
                'avg_latency_ms': int(round(v['lat_sum'] / v['lat_cnt'])) if v['lat_cnt'] > 0 else None,
            }
            for v in model_acc.values()
        ),
        key=lambda x: (-int(x['count']), str(x['model_id'])),
    )[:20]

    executed = succ + fail
    failover_rate = (
        round(min(1.0, fo_cnt / executed), 4)
        if executed > 0
        else (round(min(1.0, fo_cnt / total), 4) if total > 0 else 0.0)
    )
    return {
        'tenant_id': tenant_id,
        'window_hours': window_hours,
        'total_decisions': total,
        'succeeded_count': succ,
        'failed_count': fail,
        'rejected_count': rej,
        'failover_count': fo_cnt,
        'success_rate': round(succ / total, 4) if total > 0 else 0.0,
        'failover_rate': failover_rate,
        'avg_latency_ms': int(round(sum(sorted_lats) / len(sorted_lats))) if sorted_lats else None,
        'p50_latency_ms': _telemetry_percentile(sorted_lats, 50.0) if sorted_lats else None,
        'p95_latency_ms': _telemetry_percentile(sorted_lats, 95.0) if sorted_lats else None,
        'by_rule': by_rule,
        'by_model': by_model,
        'by_surface': by_surface,
        'by_mode': by_mode,
    }


def _validate_circuit_params(
    *,
    failure_threshold: int,
    cooldown_seconds: Optional[float] = None,
    now_unix: Optional[float] = None,
) -> float:
    if type(failure_threshold) is not int or not (1 <= failure_threshold <= 100):
        raise ValueError('control-plane-circuit-invalid-threshold')
    if cooldown_seconds is not None:
        if (
            isinstance(cooldown_seconds, bool)
            or not isinstance(cooldown_seconds, (int, float))
            or not math.isfinite(float(cooldown_seconds))
            or not (0.1 <= float(cooldown_seconds) <= 3600.0)
        ):
            raise ValueError('control-plane-circuit-invalid-cooldown')
    if now_unix is not None:
        if (
            isinstance(now_unix, bool)
            or not isinstance(now_unix, (int, float))
            or not math.isfinite(float(now_unix))
        ):
            raise ValueError('control-plane-circuit-invalid-timestamp')
        return float(now_unix)
    return time.time()


def _format_circuit_state_snapshot(
    *,
    consecutive_failures: int,
    total_failures: int,
    total_successes: int,
    opened_until_epoch: float,
    last_error: str,
    failure_threshold: int,
    now_unix: float,
) -> dict:
    if opened_until_epoch > now_unix:
        state = 'open'
        rem = round(opened_until_epoch - now_unix, 2)
    elif consecutive_failures >= failure_threshold:
        state = 'half_open'
        rem = 0.0
    else:
        state = 'closed'
        rem = 0.0
    return {
        'circuit_state': state,
        'consecutive_failures': int(consecutive_failures),
        'total_failures': int(total_failures),
        'total_successes': int(total_successes),
        'cooldown_remaining_seconds': rem,
        'opened_until_epoch': float(opened_until_epoch),
        'last_error': str(last_error),
    }


def _offering_strategy_rank_key(
    offering: Mapping[str, Any],
    provider: Mapping[str, Any],
    tenant_id: str,
    strategy: str,
    *,
    effective_latency_ms: Optional[int] = None,
) -> Tuple[Any, ...]:
    off_scope_rank = 0 if offering.get('tenant_scope') == tenant_id else 1
    prov_scope_rank = 0 if provider.get('tenant_scope') == tenant_id else 1
    prio = int(offering.get('priority', 100))
    off_id = str(offering.get('offering_id', ''))
    if strategy == 'lowest_cost':
        cost = float(offering.get('cost_per_1k_tokens', 0.0))
        return (off_scope_rank, cost, prio, prov_scope_rank, off_id)
    if strategy == 'lowest_latency':
        lat = int(effective_latency_ms) if effective_latency_ms is not None else int(offering.get('latency_ms_p50', 0))
        lat_key = (0, lat) if lat > 0 else (1, 0)
        return (off_scope_rank, lat_key, prio, prov_scope_rank, off_id)
    if strategy == 'highest_capacity':
        ctx = int(offering.get('context_window', 0))
        return (off_scope_rank, -ctx, prio, prov_scope_rank, off_id)
    return (off_scope_rank, prio, prov_scope_rank, off_id)


def _validate_extensible_metadata(raw: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise ValueError('control-plane-invalid-metadata')
    if len(raw) > 64:
        raise ValueError('control-plane-invalid-metadata')
    try:
        serialized = _canonical_json(dict(raw))
    except (TypeError, ValueError) as exc:
        raise ValueError('control-plane-invalid-metadata') from exc
    if len(serialized.encode('utf-8')) > _MAX_METADATA_JSON_BYTES:
        raise ValueError('control-plane-metadata-too-large')
    return json.loads(serialized)


def compute_effective_offering_guardrails(role_rec: Mapping[str, Any], offering_rec: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute fail-closed effective guardrails intersecting Role policy and Offering config."""
    role_allow_tools = bool(role_rec.get('default_allow_tool_calls', False))
    offering_allow_tools = bool(offering_rec.get('allow_tool_calls', False))
    return {
        'allow_tool_calls': bool(role_allow_tools and offering_allow_tools),
        'require_structured_output': bool(role_rec.get('require_structured_output', False)),
        'completion_mode': str(offering_rec.get('completion_mode', '')),
        'usage_dimension': str(offering_rec.get('usage_dimension', '')),
        'model_role': str(offering_rec.get('model_role', '')),
    }


def _offering_rank_key(offering: Mapping[str, Any], provider: Mapping[str, Any], tenant_id: str) -> Tuple[int, int, int, str]:
    # Tenant-scoped offering wins, then lower priority wins, then tenant-scoped provider, then offering_id ASC.
    off_scope_rank = 0 if offering.get('tenant_scope') == tenant_id else 1
    prov_scope_rank = 0 if provider.get('tenant_scope') == tenant_id else 1
    return (off_scope_rank, int(offering.get('priority', 100)), prov_scope_rank, str(offering.get('offering_id', '')))


def _select_provider_for_model(
    providers: List[dict],
    offerings: List[dict],
    *,
    tenant_id: str,
    model: str,
    roles: Optional[List[dict]] = None,
) -> Optional[dict]:
    """Resolve provider via offerings first (fail-closed if registered offerings are disabled), else legacy pattern."""
    prov_by_id = {
        p['provider_id']: p
        for p in providers
        if p.get('enabled') and (p.get('tenant_scope') is None or p.get('tenant_scope') == tenant_id)
    }
    role_by_id = {r['role_id']: r for r in roles} if roles is not None else None
    matched_pairs: List[Tuple[Tuple[int, int, int, str], dict]] = []
    any_registered_in_scope = False
    for off in offerings:
        if off.get('model_id') != model:
            continue
        off_scope = off.get('tenant_scope')
        if off_scope is not None and off_scope != tenant_id:
            continue
        any_registered_in_scope = True
        if not off.get('enabled'):
            continue
        if role_by_id is not None:
            r_rec = role_by_id.get(off.get('model_role', ''))
            if r_rec is None or not r_rec.get('enabled'):
                continue
        prov = prov_by_id.get(off.get('provider_id', ''))
        if prov is None:
            continue
        matched_pairs.append((_offering_rank_key(off, prov, tenant_id), prov))
    if matched_pairs:
        matched_pairs.sort(key=lambda item: item[0])
        return matched_pairs[0][1]
    if any_registered_in_scope:
        # Registered offerings exist in scope for this model, but all are disabled/unavailable -> fail closed.
        return None
    return _select_best_provider(providers, tenant_id=tenant_id, model=model)


def inspect_explicit_model_from_records(
    *,
    roles: List[dict],
    offerings: List[dict],
    providers: List[dict],
    tenant_id: str,
    model: str,
) -> dict:
    """Inspect all registered offerings (enabled and disabled) in scope for an explicit model_id."""
    t_id = _validate_id(tenant_id, 'tenant_id')
    clean_model = _validate_offering_model_id(model)
    role_by_id = {r['role_id']: r for r in roles}
    prov_by_id = {p['provider_id']: p for p in providers}
    in_scope: List[dict] = []
    active: List[Tuple[Tuple[int, int, int, str], dict, dict, dict]] = []
    unavailable_reasons: List[str] = []

    for off in offerings:
        if off.get('model_id') != clean_model:
            continue
        off_scope = off.get('tenant_scope')
        if off_scope is not None and off_scope != t_id:
            continue
        in_scope.append(off)
        if not off.get('enabled'):
            unavailable_reasons.append(f'model-offering-disabled:{off["offering_id"]}')
            continue
        role_rec = role_by_id.get(off.get('model_role', ''))
        if role_rec is None:
            unavailable_reasons.append(f'model-role-unknown:{off.get("model_role", "")}')
            continue
        if not role_rec.get('enabled'):
            unavailable_reasons.append(f'model-role-disabled:{role_rec["role_id"]}')
            continue
        prov = prov_by_id.get(off.get('provider_id', ''))
        if prov is None or not prov.get('enabled'):
            unavailable_reasons.append(f'provider-disabled-or-missing:{off.get("provider_id", "")}')
            continue
        prov_scope = prov.get('tenant_scope')
        if prov_scope is not None and prov_scope != t_id:
            unavailable_reasons.append(f'provider-out-of-tenant-scope:{prov["provider_id"]}')
            continue
        active.append((_offering_rank_key(off, prov, t_id), off, role_rec, prov))

    active.sort(key=lambda item: item[0])
    active_entries = [
        {
            'offering': off,
            'role': role_rec,
            'provider': prov,
            'effective_guardrails': compute_effective_offering_guardrails(role_rec, off),
        }
        for _, off, role_rec, prov in active
    ]
    return {
        'tenant_id': t_id,
        'model': clean_model,
        'registered_count': len(in_scope),
        'active_entries': active_entries,
        'unavailable_reasons': unavailable_reasons,
    }


def resolve_model_offering_from_records(
    *,
    roles: List[dict],
    offerings: List[dict],
    providers: List[dict],
    tenant_id: str,
    model_role: str,
    required_input_modalities: Optional[List[str]] = None,
    required_output_modalities: Optional[List[str]] = None,
    required_completion_mode: Optional[str] = None,
    allowed_models: Optional[List[str]] = None,
    explicit_model: Optional[str] = None,
    selection_strategy: str = 'priority',
    required_tier: Optional[str] = None,
    min_context_window: Optional[int] = None,
    max_cost_per_1k_tokens: Optional[float] = None,
    max_latency_ms: Optional[int] = None,
    exclude_provider_ids: Optional[List[str]] = None,
    observed_latency_by_offering: Optional[Mapping[str, int]] = None,
) -> dict:
    """Deterministic CT42-aligned offering selector with multi-dimensional constraints & fail-closed checks."""
    t_id = _validate_id(tenant_id, 'tenant_id')
    r_id = _validate_model_role_id(model_role)
    strategy = _validate_selection_strategy(selection_strategy)
    req_tier = _validate_optional_tier(required_tier)
    min_ctx = _validate_optional_min_context_window(min_context_window)
    max_cost = _validate_optional_max_cost(max_cost_per_1k_tokens)
    max_lat = _validate_optional_max_latency_ms(max_latency_ms)
    excluded_providers: set[str] = set()
    if exclude_provider_ids is not None:
        if not isinstance(exclude_provider_ids, list):
            raise ValueError('control-plane-invalid-exclude-provider-ids')
        excluded_providers = {str(pid).strip() for pid in exclude_provider_ids if isinstance(pid, str) and pid.strip()}
    req_in = (
        _validate_capability_token_list(required_input_modalities, 'required_input_modalities', allow_empty=True)
        if required_input_modalities is not None
        else []
    )
    req_out = (
        _validate_capability_token_list(required_output_modalities, 'required_output_modalities', allow_empty=True)
        if required_output_modalities is not None
        else []
    )
    req_mode = (
        _validate_capability_token(required_completion_mode, 'required_completion_mode')
        if required_completion_mode is not None and required_completion_mode != ''
        else None
    )
    allowed_set: Optional[set[str]] = None
    if allowed_models is not None:
        if not isinstance(allowed_models, list):
            raise ValueError('control-plane-invalid-allowed-models')
        allowed_set = {str(m).strip() for m in allowed_models if isinstance(m, str) and m.strip()}
    clean_explicit: Optional[str] = None
    if explicit_model is not None and explicit_model != '':
        clean_explicit = _validate_offering_model_id(explicit_model)

    role_by_id = {r['role_id']: r for r in roles}
    role_rec = role_by_id.get(r_id)
    if role_rec is None:
        return {
            'matched': False,
            'tenant_id': t_id,
            'model_role': r_id,
            'selection_strategy': strategy,
            'reason': f'model-role-unknown:{r_id}',
            'role': None,
            'selected': None,
            'provider': None,
            'effective_guardrails': None,
            'fallbacks': [],
            'rejected_candidates': [],
        }
    if not role_rec.get('enabled'):
        return {
            'matched': False,
            'tenant_id': t_id,
            'model_role': r_id,
            'selection_strategy': strategy,
            'reason': f'model-role-disabled:{r_id}',
            'role': role_rec,
            'selected': None,
            'provider': None,
            'effective_guardrails': None,
            'fallbacks': [],
            'rejected_candidates': [],
        }

    prov_by_id = {p['provider_id']: p for p in providers}
    eligible: List[Tuple[Tuple[Any, ...], dict, dict]] = []
    rejected: List[dict] = []
    explicit_mismatch_roles: List[str] = []
    explicit_found_any = False

    for off in offerings:
        if not off.get('enabled'):
            continue
        off_scope = off.get('tenant_scope')
        if off_scope is not None and off_scope != t_id:
            continue

        # Scope to target model/role FIRST so unrelated offerings never pollute rejected_candidates.
        if clean_explicit is not None:
            if off['model_id'] != clean_explicit:
                continue
            explicit_found_any = True
            if off['model_role'] != r_id:
                explicit_mismatch_roles.append(off['model_role'])
                rejected.append({
                    'offering_id': off['offering_id'],
                    'model_id': off['model_id'],
                    'reason': f'model-role-mismatch:expected={r_id}:actual={off["model_role"]}',
                })
                continue
        else:
            if off['model_role'] != r_id:
                continue

        # Check grant allowlist BEFORE CT42/provider details to avoid leaking unauthorized offering attributes.
        if allowed_set is not None and off['model_id'] not in allowed_set:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'model-not-in-grant-allowlist'})
            continue

        prov = prov_by_id.get(off.get('provider_id', ''))
        if prov is None or not prov.get('enabled'):
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'provider-disabled-or-missing'})
            continue
        prov_scope = prov.get('tenant_scope')
        if prov_scope is not None and prov_scope != t_id:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'provider-out-of-tenant-scope'})
            continue
        if prov['provider_id'] in excluded_providers:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'provider-circuit-open'})
            continue

        if req_in and not set(req_in).issubset(set(off.get('input_modalities', []))):
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'input-modality-incompatible'})
            continue
        if req_out and not set(req_out).issubset(set(off.get('output_modalities', []))):
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'output-modality-incompatible'})
            continue
        if req_mode is not None and off.get('completion_mode') != req_mode:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'completion-mode-incompatible'})
            continue
        if req_tier is not None and str(off.get('tier', 'balanced')) != req_tier:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': f'tier-mismatch:expected={req_tier}:actual={off.get("tier", "balanced")}'})
            continue
        if min_ctx is not None and int(off.get('context_window', 0)) < min_ctx:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': f'context-window-below-min:{off.get("context_window", 0)}<{min_ctx}'})
            continue
        if max_cost is not None and float(off.get('cost_per_1k_tokens', 0.0)) > max_cost:
            rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': f'cost-above-max:{off.get("cost_per_1k_tokens", 0.0)}>{max_cost}'})
            continue
        obs_lat = (
            observed_latency_by_offering.get(off['offering_id'])
            if isinstance(observed_latency_by_offering, Mapping)
            else None
        )
        eff_lat_val = int(obs_lat) if (isinstance(obs_lat, int) and not isinstance(obs_lat, bool) and obs_lat > 0) else int(off.get('latency_ms_p50', 0))
        if max_lat is not None:
            if eff_lat_val <= 0:
                rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': 'latency-unmeasured'})
                continue
            if eff_lat_val > max_lat:
                rejected.append({'offering_id': off['offering_id'], 'model_id': off['model_id'], 'reason': f'latency-above-max:{eff_lat_val}>{max_lat}'})
                continue

        eligible.append((_offering_strategy_rank_key(off, prov, t_id, strategy, effective_latency_ms=eff_lat_val), off, prov))

    eligible.sort(key=lambda item: item[0])
    if not eligible:
        if clean_explicit is not None:
            if explicit_mismatch_roles:
                reason = f'model-role-mismatch:{clean_explicit}:expected={r_id}:actual={",".join(sorted(set(explicit_mismatch_roles)))}'
            elif explicit_found_any and rejected:
                reason = f'model-offering-incompatible:{clean_explicit}:{rejected[0]["reason"]}'
            else:
                reason = f'model-offering-not-registered:{clean_explicit}:{r_id}'
        else:
            reason = f'no-eligible-model-offering:{r_id}'
        return {
            'matched': False,
            'tenant_id': t_id,
            'model_role': r_id,
            'selection_strategy': strategy,
            'reason': reason,
            'role': role_rec,
            'selected': None,
            'provider': None,
            'effective_guardrails': None,
            'fallbacks': [],
            'rejected_candidates': rejected[:20],
        }

    _, primary_off, primary_prov = eligible[0]
    fallbacks = [
        {
            'offering': off,
            'provider': {
                'provider_id': prov['provider_id'],
                'display_name': prov['display_name'],
                'provider_kind': prov['provider_kind'],
                'base_url': prov.get('base_url', ''),
                'api_key_env_var': prov.get('api_key_env_var', ''),
                'timeout_seconds': prov.get('timeout_seconds', 30.0),
                'tenant_scope': prov['tenant_scope'],
                'enabled': prov.get('enabled', True),
            },
            'effective_guardrails': compute_effective_offering_guardrails(role_rec, off),
        }
        for _, off, prov in eligible[1:]
    ]
    return {
        'matched': True,
        'tenant_id': t_id,
        'model_role': r_id,
        'selection_strategy': strategy,
        'reason': 'explicit-model-verified' if clean_explicit is not None else f'deterministic-role-selection:{strategy}',
        'role': role_rec,
        'selected': primary_off,
        'provider': primary_prov,
        'effective_guardrails': compute_effective_offering_guardrails(role_rec, primary_off),
        'fallbacks': fallbacks,
        'rejected_candidates': rejected[:20],
    }


def _routing_rule_matches(
    rule: Mapping[str, Any],
    *,
    task_tag: Optional[str],
    has_tools: bool,
    input_modalities: set[str],
    execution_surface: Optional[str],
    prompt_chars: int,
) -> bool:
    cond = rule.get('match') or {}
    if not isinstance(cond, Mapping):
        return False
    if 'task_tag' in cond and cond['task_tag'] != task_tag:
        return False
    if 'has_tools' in cond and bool(cond['has_tools']) != bool(has_tools):
        return False
    if 'input_modalities_contains' in cond:
        req_mods = {str(m).lower() for m in cond['input_modalities_contains']}
        if not req_mods.issubset(input_modalities):
            return False
    if 'execution_surface' in cond and cond['execution_surface'] != execution_surface:
        return False
    if 'min_prompt_chars' in cond and prompt_chars < int(cond['min_prompt_chars']):
        return False
    if 'max_prompt_chars' in cond and prompt_chars > int(cond['max_prompt_chars']):
        return False
    return True


def evaluate_routing_rules_from_records(
    *,
    rules: List[dict],
    roles: List[dict],
    offerings: List[dict],
    providers: List[dict],
    tenant_id: str,
    task_tag: Optional[str] = None,
    has_tools: bool = False,
    input_modalities: Optional[List[str]] = None,
    required_input_modalities: Optional[List[str]] = None,
    required_output_modalities: Optional[List[str]] = None,
    required_completion_mode: Optional[str] = None,
    execution_surface: Optional[str] = None,
    prompt_chars: int = 0,
    allowed_models: Optional[List[str]] = None,
    exclude_provider_ids: Optional[List[str]] = None,
    observed_latency_by_offering: Optional[Mapping[str, int]] = None,
) -> dict:
    """Deterministically evaluate Control Plane routing rules to pick model_role + CT42 selection policy."""
    t_id = _validate_id(tenant_id, 'tenant_id')
    clean_tag = _validate_capability_token(task_tag, 'task_tag') if (task_tag is not None and task_tag != '') else None
    if type(has_tools) is not bool:
        raise ValueError('control-plane-invalid-has-tools')
    caller_in_list = (
        _validate_capability_token_list(input_modalities, 'input_modalities', allow_empty=True)
        if input_modalities is not None
        else None
    )
    caller_req_in = (
        _validate_capability_token_list(required_input_modalities, 'required_input_modalities', allow_empty=True)
        if required_input_modalities is not None
        else []
    )
    caller_req_out = (
        _validate_capability_token_list(required_output_modalities, 'required_output_modalities', allow_empty=True)
        if required_output_modalities is not None
        else []
    )
    caller_req_mode = (
        _validate_capability_token(required_completion_mode, 'required_completion_mode')
        if (required_completion_mode is not None and required_completion_mode != '')
        else None
    )
    norm_in_mods = set(caller_in_list) if caller_in_list is not None else (set(caller_req_in) if caller_req_in else {'text'})
    clean_surface: Optional[str] = None
    if execution_surface is not None and execution_surface != '':
        surf = str(execution_surface).strip().lower()
        if surf not in _ROUTING_SURFACES:
            raise ValueError(f'control-plane-invalid-execution-surface:{surf}')
        clean_surface = surf
    if type(prompt_chars) is not int or prompt_chars < 0:
        raise ValueError('control-plane-invalid-prompt-chars')

    in_scope = [
        r for r in rules
        if r.get('enabled') and (r.get('tenant_scope') is None or r.get('tenant_scope') == t_id)
    ]
    in_scope.sort(key=lambda r: (0 if r.get('tenant_scope') == t_id else 1, int(r.get('priority', 100)), str(r.get('rule_id', ''))))

    evaluated_rules: List[dict] = []
    matched_rule: Optional[dict] = None
    for rule in in_scope:
        if _routing_rule_matches(
            rule,
            task_tag=clean_tag,
            has_tools=has_tools,
            input_modalities=norm_in_mods,
            execution_surface=clean_surface,
            prompt_chars=prompt_chars,
        ):
            matched_rule = rule
            evaluated_rules.append({'rule_id': rule['rule_id'], 'matched': True})
            break
        evaluated_rules.append({'rule_id': rule['rule_id'], 'matched': False})

    if matched_rule is None:
        return {
            'matched': False,
            'tenant_id': t_id,
            'reason': 'no-matching-routing-rule',
            'matched_rule': None,
            'resolution': None,
            'evaluated_rules': evaluated_rules[:30],
        }

    eff_req_in_set: set[str] = set(matched_rule.get('required_input_modalities') or [])
    eff_req_in_set.update(caller_req_in)
    if caller_in_list is not None:
        eff_req_in_set.update(caller_in_list)
    eff_req_out_set: set[str] = set(matched_rule.get('required_output_modalities') or [])
    eff_req_out_set.update(caller_req_out)
    resolution = resolve_model_offering_from_records(
        roles=roles,
        offerings=[o for o in offerings if o.get('enabled')],
        providers=providers,
        tenant_id=t_id,
        model_role=str(matched_rule['target_model_role']),
        required_input_modalities=sorted(eff_req_in_set) or None,
        required_output_modalities=sorted(eff_req_out_set) or None,
        required_completion_mode=caller_req_mode,
        allowed_models=allowed_models,
        selection_strategy=str(matched_rule.get('selection_strategy', 'priority')),
        required_tier=matched_rule.get('required_tier'),
        min_context_window=matched_rule.get('min_context_window'),
        max_cost_per_1k_tokens=matched_rule.get('max_cost_per_1k_tokens'),
        max_latency_ms=matched_rule.get('max_latency_ms'),
        exclude_provider_ids=exclude_provider_ids,
        observed_latency_by_offering=observed_latency_by_offering,
    )
    if not resolution.get('matched'):
        return {
            'matched': False,
            'tenant_id': t_id,
            'reason': f'routing-rule-offering-unmatched:{matched_rule["rule_id"]}:{resolution.get("reason")}',
            'matched_rule': matched_rule,
            'resolution': resolution,
            'evaluated_rules': evaluated_rules[:30],
        }

    # Align dry-run evaluation with live runtime guardrails (tools & streaming surface compatibility).
    eff_guards = resolution.get('effective_guardrails') or {}
    role_rec = resolution.get('role') or {}
    target_role = str(matched_rule['target_model_role'])
    if has_tools and not eff_guards.get('allow_tool_calls', False):
        return {
            'matched': False,
            'tenant_id': t_id,
            'reason': f'model-role-forbids-tool-calls:{target_role}',
            'matched_rule': matched_rule,
            'resolution': resolution,
            'evaluated_rules': evaluated_rules[:30],
        }
    if clean_surface in ('sse', 'ws'):
        allowed_modes = {str(m).lower() for m in role_rec.get('allowed_completion_modes', [])}
        if 'sse' not in allowed_modes and clean_surface not in allowed_modes:
            return {
                'matched': False,
                'tenant_id': t_id,
                'reason': f'model-role-forbids-streaming:{target_role}',
                'matched_rule': matched_rule,
                'resolution': resolution,
                'evaluated_rules': evaluated_rules[:30],
            }
    return {
        'matched': True,
        'tenant_id': t_id,
        'reason': f'routing-rule-matched:{matched_rule["rule_id"]}',
        'matched_rule': matched_rule,
        'resolution': resolution,
        'evaluated_rules': evaluated_rules[:30],
    }


def _ensure_no_symlink_path(path: Path, label: str) -> None:
    if path.is_symlink():
        raise ValueError(f'control-plane-symlink-rejected:{label}')


def _pg_lock_keys(scope: str) -> Tuple[int, int]:
    digest = hashlib.sha256(scope.encode('utf-8')).digest()
    k1, k2 = struct.unpack('>ii', digest[:8])
    return int(k1), int(k2)


_PG_AUDIT_CHAIN_LOCK = _pg_lock_keys('veronica:cp:audit_chain:v1')

__all__ = (
    'ALLOWED_PROVIDER_KEY_ENV_VARS_ENV',
    'BUILTIN_MODEL_ROLES',
    'CONTROL_PLANE_DB_DIRNAME',
    'CONTROL_PLANE_DB_FILENAME',
    'CONTROL_PLANE_SCHEMA_VERSION',
    'CONTROL_PLANE_UNSET',
    'ControlPlaneConflictError',
    'ControlPlaneNotFoundError',
    'ControlPlaneStorePort',
    'DEFAULT_TENANT_METADATA',
    'DEFAULT_TENANT_QUOTA',
    'SELECTION_STRATEGIES',
    'TENANT_STATES',
    'TenantArchivedError',
    'TenantSuspendedError',
    '_ALLOWED_ENV_PREFIX',
    '_ALLOWED_ENV_SUFFIXES',
    '_ALLOWED_TRANSITIONS',
    '_CAPABILITY_TOKEN_RE',
    '_ENV_VAR_RE',
    '_FORBIDDEN_ENV_PREFIXES',
    '_FORBIDDEN_ENV_TOKENS',
    '_LOOPBACK_HOSTS',
    '_MAX_DESCRIPTION_LEN',
    '_MAX_DISPLAY_NAME_LEN',
    '_MAX_METADATA_JSON_BYTES',
    '_MAX_REASON_LEN',
    '_MODEL_PATTERN_RE',
    '_MODEL_ROLE_ID_RE',
    '_OFFERING_MODEL_ID_RE',
    '_PG_AUDIT_CHAIN_LOCK',
    '_PROVIDER_KINDS',
    '_ROUTING_DECISION_MODES',
    '_ROUTING_DECISION_OUTCOMES',
    '_ROUTING_DECISION_SURFACES',
    '_ROUTING_SURFACES',
    '_SAFE_ERROR_CATEGORY_PREFIX_RE',
    '_SAFE_ERROR_CODE_RE',
    '_SAFE_ID_RE',
    '_aggregate_routing_decision_rows',
    '_canonical_json',
    '_compute_audit_event_digest',
    '_ensure_no_symlink_path',
    '_format_circuit_state_snapshot',
    '_format_offering_telemetry_snapshot',
    '_match_model_score',
    '_normalize_routing_decision_input',
    '_offering_rank_key',
    '_offering_strategy_rank_key',
    '_pg_lock_keys',
    '_routing_rule_matches',
    '_sanitize_decision_field',
    '_sanitize_error_code',
    '_select_best_provider',
    '_select_provider_for_model',
    '_telemetry_percentile',
    '_utc_now_iso',
    '_validate_analytics_params',
    '_validate_api_key_env_var',
    '_validate_capability_token',
    '_validate_capability_token_list',
    '_validate_circuit_params',
    '_validate_context_window',
    '_validate_cost_per_1k_tokens',
    '_validate_display_name',
    '_validate_extensible_metadata',
    '_validate_id',
    '_validate_latency_ms',
    '_validate_model_role_id',
    '_validate_offering_model_id',
    '_validate_optional_max_cost',
    '_validate_optional_max_latency_ms',
    '_validate_optional_min_context_window',
    '_validate_optional_tenant_scope',
    '_validate_optional_tier',
    '_validate_priority',
    '_validate_provider_base_url',
    '_validate_provider_kind',
    '_validate_provider_models',
    '_validate_reason',
    '_validate_role_description',
    '_validate_routing_match',
    '_validate_scope_and_tenant',
    '_validate_selection_strategy',
    '_validate_telemetry_sample_input',
    '_validate_tier',
    '_validate_timeout_seconds',
    'canonical_digest',
    'compute_effective_offering_guardrails',
    'default_builtin_model_roles',
    'evaluate_routing_rules_from_records',
    'inspect_explicit_model_from_records',
    'normalize_tenant_metadata',
    'normalize_tenant_quota',
    'resolve_model_offering_from_records',
    'validate_provider_api_key_env_var',
    'verify_control_plane_audit_chain',
)
