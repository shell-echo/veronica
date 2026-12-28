"""Governed Agent LLM Execution Engine Façade (P2-01).

Composes `AgentTurnFencingMixin`, `AgentToolLoopMixin`, and `AgentStreamOrchestratorMixin`
into the backward-compatible `GovernedAgentLlmRunner` (aliased as `GovernedAgentRunner`).
Preserves 100% identity-compatible re-exports for all legacy import paths.
"""

from __future__ import annotations

from dataclasses import replace

import contextlib
import hashlib
import inspect
import json
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple
import uuid

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.adapters.vision_boundary import ImageNotDispatched, vision_charge
from veronica.adapters.llm_provider_boundary import (
    DEFAULT_MODEL_COMPATIBILITY,
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmProviderCircuitOpenError,
    LlmProviderError,
    LlmProviderPort,
    LlmStreamEvent,
    LlmToolCall,
    LlmToolDefinition,
    LlmUsageRecord,
    ModelCompatibility,
    StreamingLlmProviderPort,
    ToolCallChunkAggregator,
    _build_normalized_response,
    resolve_model_compatibility,
    strict_parse_json_object,
)
from veronica.adapters.openai_gateway_boundary import AgentEvent
from veronica.context_insights import Trace, TurnUsage, branch_view, measured, nested_usage
from veronica.context_compaction import (
    CompactionOutcome,
    apply_branch_checkpoint_to_rows,
    compact_history_tiered,
    compute_context_budget,
    resolve_model_context_window,
    estimate_history_tokens,
    estimate_tool_schema_tokens,
    is_context_length_error,
    is_verified_pre_inference_overflow_error,
)
from veronica.adapters.store_boundary import (
    AGENT_STORE_FILENAMES,
    AgentBudgetReservationPort,
    AgentRunIntentPort,
    AgentSessionStorePort,
    AgentSessionTreePort,
    AgentStorePort,
    AgentToolCallClaimPort,
    AgentTurnExecutionFencePort,
    SqliteAgentStoreBundle,
)
from veronica.tool_execution_guard import (
    DEFAULT_HISTORY_MAX_CHARS,
    DEFAULT_HISTORY_TARGET_CHARS,
    DEFAULT_TOOL_RESULT_MAX_CHARS,
    ToolExecutionGuard,
    project_tool_result_for_model,
)

from veronica.agent_stream_orchestrator import (
    AgentStreamOrchestratorMixin,
    _emit_observer,
)
from veronica.agent_tool_loop import (
    AgentToolLoopMixin,
    _SECRET_VALUE_RE,
    _SENSITIVE_ARG_TOKENS,
    _bound_tool_result_preview,
    _execute_tool,
    _extract_safe_display_meta,
    _model_tool_output,
    _redact_secret_patterns,
    _sanitize_tool_args_for_telemetry,
    _summarize_tool_call_args,
)
from veronica.agent_turn_fencing import (
    AGENT_AUDIT_SNAPSHOT_FORMAT,
    AgentTurnFencingMixin,
    CONTEXT_COMPACT_KEEP_RECENT,
    CONTEXT_COMPACT_MAX_MESSAGES,
    MAX_TOOL_LOOP_STEPS,
    _LeaseHeartbeat,
    _SAFE_ID_RE,
    _SHA256_RE,
    _SNAPSHOT_BODY_KEYS,
    _STORE_FILENAMES,
    _accepts_kwarg,
    _canonical_digest,
    _clarification,
    _estimate_history_chars,
    _estimate_prompt_tokens,
    _honest_maturity,
    _public_turn,
    _require,
    _require_clarification_readmission,
    _validate_id,
    _waiting_entries,
    compact_agent_history,
    pending_clarification,
    verify_agent_audit_snapshot,
)


class GovernedAgentLlmRunner(
    AgentTurnFencingMixin,
    AgentToolLoopMixin,
    AgentStreamOrchestratorMixin,
):
    """Governed Agent LLM Execution Engine Façade over `AgentStorePort`."""

    def __init__(
        self,
        data_dir: Optional[Path],
        tenant_id: str,
        provider: LlmProviderPort,
        *,
        store: Optional[AgentStorePort] = None,
        prompt_token_estimator: Optional[Callable[[LlmCompletionRequest], int]] = None,
        lease_ttl_seconds: float = 30.0,
        model_compat_map: Optional[Dict[str, ModelCompatibility]] = None,
    ) -> None:
        self._tenant_id = _validate_id(tenant_id, 'tenant_id')
        if not isinstance(provider, LlmProviderPort):
            raise ValueError('agent-invalid-llm-provider')
        if prompt_token_estimator is not None and not callable(prompt_token_estimator):
            raise ValueError('agent-invalid-prompt-token-estimator')
        if isinstance(lease_ttl_seconds, bool) or not isinstance(lease_ttl_seconds, (int, float)) or float(lease_ttl_seconds) <= 0:
            raise ValueError('agent-invalid-lease-ttl')
        self._provider = provider
        self._prompt_token_estimator = prompt_token_estimator
        self._lease_ttl_seconds = float(lease_ttl_seconds)
        self._model_compat_map: Dict[str, ModelCompatibility] = dict(model_compat_map or {})
        self._owner_id = f'runner-{uuid.uuid4().hex[:12]}'
        self._lock = threading.RLock()
        self._run_cancel_events: Dict[str, threading.Event] = {}
        self._session_active_runs: Dict[str, set] = {}

        if store is not None:
            if not isinstance(store, AgentStorePort):
                raise ValueError('agent-invalid-store-port')
            self._store: AgentStorePort = store
        else:
            if data_dir is None:
                raise ValueError('agent-data-dir-required')
            self._store = SqliteAgentStoreBundle(Path(data_dir))

    def _store_op_lock(self):
        fn = getattr(self._store, 'tenant_operation_lock', None)
        return fn() if callable(fn) else contextlib.nullcontext()

    def close(self) -> None:
        with self._lock:
            self._store.close()


GovernedAgentRunner = GovernedAgentLlmRunner
