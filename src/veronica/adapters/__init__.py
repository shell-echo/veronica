"""Veronica Option A2 strict Adapter boundary package (CT667).

All HTTP/ASGI transport objects and cryptographic signature implementations are
strictly confined behind normalized, framework-free DTOs and port interfaces here.
No third-party framework private objects may cross this boundary into domain logic.

Uses PEP 562 lazy attribute loading (CT680) so importing leaf submodules such as
`veronica.adapters.llm_provider_boundary` from `veronica.tenant_runtime` never
triggers a circular import through `veronica.adapters.http_boundary`.
"""

from __future__ import annotations

import importlib
from typing import Any


_EXPORT_MAP = {
    'ED25519_ROTATION_REPORT_FORMAT': 'veronica.adapters.ed25519_boundary',
    'Ed25519SignatureAdapter': 'veronica.adapters.ed25519_boundary',
    'load_ed25519_public_keys_file': 'veronica.adapters.ed25519_boundary',
    'sign_ed25519_request': 'veronica.adapters.ed25519_boundary',
    'verify_ed25519_key_rotation': 'veronica.adapters.ed25519_boundary',
    'DEFAULT_MAX_BODY_BYTES': 'veronica.adapters.http_boundary',
    'HttpAdapterRequest': 'veronica.adapters.http_boundary',
    'HttpAdapterResponse': 'veronica.adapters.http_boundary',
    'MaxRequestBodyExceededError': 'veronica.adapters.http_boundary',
    'MultiTenantAsgiAdapter': 'veronica.adapters.http_boundary',
    'serve_multitenant_asgi': 'veronica.adapters.http_boundary',
    'DEFAULT_MODEL_COMPATIBILITY': 'veronica.adapters.llm_provider_boundary',
    'DeterministicStubLlmAdapter': 'veronica.adapters.llm_provider_boundary',
    'LlmCompletionRequest': 'veronica.adapters.llm_provider_boundary',
    'LlmCompletionResponse': 'veronica.adapters.llm_provider_boundary',
    'LlmMessage': 'veronica.adapters.llm_provider_boundary',
    'LlmProviderError': 'veronica.adapters.llm_provider_boundary',
    'LlmProviderPort': 'veronica.adapters.llm_provider_boundary',
    'LlmStreamEvent': 'veronica.adapters.llm_provider_boundary',
    'LlmToolCall': 'veronica.adapters.llm_provider_boundary',
    'LlmToolDefinition': 'veronica.adapters.llm_provider_boundary',
    'LlmUsageRecord': 'veronica.adapters.llm_provider_boundary',
    'ModelCapabilityProfile': 'veronica.adapters.llm_provider_boundary',
    'ModelCompatibility': 'veronica.adapters.llm_provider_boundary',
    'OpenAICompatibleHttpAdapter': 'veronica.adapters.llm_provider_boundary',
    'StreamingLlmProviderPort': 'veronica.adapters.llm_provider_boundary',
    'ToolCallChunkAggregator': 'veronica.adapters.llm_provider_boundary',
    'build_chat_completion_wire_payload': 'veronica.adapters.llm_provider_boundary',
    'iter_sse_events': 'veronica.adapters.llm_provider_boundary',
    'model_compatibility_from_offering': 'veronica.adapters.llm_provider_boundary',
    'resolve_model_compatibility': 'veronica.adapters.llm_provider_boundary',
    'HmacSignatureAdapter': 'veronica.adapters.signature_boundary',
    'InMemoryNonceStore': 'veronica.adapters.signature_boundary',
    'NonceStoreCapacityError': 'veronica.adapters.signature_boundary',
    'NonceStorePort': 'veronica.adapters.signature_boundary',
    'SignatureVerificationError': 'veronica.adapters.signature_boundary',
    'SignatureVerifierPort': 'veronica.adapters.signature_boundary',
    'SqliteNonceStore': 'veronica.adapters.signature_boundary',
    'PlatformStateStorePort': 'veronica.adapters.platform_state_boundary',
    'SqliteSharedPlatformStateStore': 'veronica.adapters.platform_state_boundary',
    'AgentBudgetReservationPort': 'veronica.adapters.store_boundary',
    'AgentRunIntentPort': 'veronica.adapters.store_boundary',
    'AgentSessionStorePort': 'veronica.adapters.store_boundary',
    'AgentSessionTreePort': 'veronica.adapters.store_boundary',
    'AgentStorePort': 'veronica.adapters.store_boundary',
    'AgentToolCallClaimPort': 'veronica.adapters.store_boundary',
    'AgentTurnExecutionFencePort': 'veronica.adapters.store_boundary',
    'AgentTurnRecoveryPort': 'veronica.adapters.store_boundary',
    'compute_session_tombstone_digest': 'veronica.adapters.store_boundary',
    'compute_session_tombstone_v2_digest': 'veronica.adapters.store_boundary',
    'PostgresAgentStoreBundle': 'veronica.adapters.postgres_store_boundary',
    'PostgresNonceStore': 'veronica.adapters.postgres_store_boundary',
    'PostgresPlatformStateStore': 'veronica.adapters.postgres_store_boundary',
    'check_postgres_durable_nonce_table': 'veronica.adapters.postgres_store_boundary',
    'ping_postgres_dsn': 'veronica.adapters.postgres_store_boundary',
    'RBAC_POLICY_ENV_VAR': 'veronica.adapters.rbac_boundary',
    'RBAC_POLICY_FORMAT': 'veronica.adapters.rbac_boundary',
    'RBAC_ROLES': 'veronica.adapters.rbac_boundary',
    'RbacPolicyPort': 'veronica.adapters.rbac_boundary',
    'SqliteAgentStoreBundle': 'veronica.adapters.store_boundary',
    'StaticTenantRbacPolicy': 'veronica.adapters.rbac_boundary',
    'load_rbac_policy_file': 'veronica.adapters.rbac_boundary',
    'SANDBOX_BASE_URL_ENV_VAR': 'veronica.adapters.sandbox_boundary',
    'SANDBOX_TIMEOUT_ENV_VAR': 'veronica.adapters.sandbox_boundary',
    'SANDBOX_TOKEN_ENV_VAR': 'veronica.adapters.sandbox_boundary',
    'SandboxBoundaryError': 'veronica.adapters.sandbox_boundary',
    'SandboxProviderPort': 'veronica.adapters.sandbox_boundary',
    'ShellEchoSandboxAdapter': 'veronica.adapters.sandbox_boundary',
    'UnconfiguredSandboxAdapter': 'veronica.adapters.sandbox_boundary',
    'build_default_sandbox_provider_from_env': 'veronica.adapters.sandbox_boundary',
    'derive_sandbox_workspace_id': 'veronica.adapters.sandbox_boundary',
}

__all__ = tuple(sorted(_EXPORT_MAP))


def __getattr__(name: str) -> Any:
    mod_name = _EXPORT_MAP.get(name)
    if mod_name is None:
        raise AttributeError(f"module 'veronica.adapters' has no attribute {name!r}")
    mod = importlib.import_module(mod_name)
    return getattr(mod, name)


def __dir__() -> list:
    return sorted(set(globals()) | set(__all__))
