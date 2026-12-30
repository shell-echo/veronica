"""End-to-end integration tests for Veronica internal tracing over real OTLP HTTP/JSON.

Covers ALL hardened runtime acceptance scenarios without false positives:
1. Full sync & SSE Agent Session runs through MultiTenantPlatformRuntime -> loopback OTLP collector
   verifying linked traceId/parentSpanId tree across agent.run, ingress, budget.fence, llm.generation.
2. P0-1 & P1-1 real runtime checks:
   - Real MultiTenantPlatformRuntime with VERONICA_OTLP_PROTOTYPE_LOCAL_OPT_IN=true exports ZERO wire bytes
     for ordinary `runtime:` tenant traffic.
   - Misconfigured telemetry env NEVER prevents runtime startup (fail-open).
3. Same-tenant, same-cached-runner, different-routes non-LIFO interleaved SSE streams
   (`next(A) -> next(B) -> next(A) -> close(A) -> next(B)`) across ALL 3 SSE entrypoints
   (OpenAI Chat SSE, OpenAI Responses SSE, Agent Session SSE) with REAL `tenant_id` decision_context
   verifying exact receipt & model isolation (`model-a` vs `model-b`), single route-outcome settlement,
   AND zero residual lifecycle lease depth (`active_lease_count() == 0`, draining rejects new ops, P0-7).
4. Pre-first-frame parse errors (settling route outcome cleanly, P1-3), mid-stream SSE error events
   marking root span ERROR (not ok, P1-2), and pre-cancelled session SSE marking root WARNING/cancelled.
5. Parallel tools out-of-order durations, failed exception & `{"ok": false}` error spans, destructive
   tool projection, fallback summary, PLUS REAL `veronica.vision.review_image` and REAL
   `veronica.delegation.delegate` calls verifying genuine nested span parenting & validation failure status!
6. Pre-output failover vs post-output failure (zero failover, breaker not falsely tripped), buffered
   fallback (single attempt span), TTFE filtering hidden thinking_delta, structured-output failure.
7. Fault injection (OTLP 500 / refused / stalled) -> Veronica sync & SSE turns remain 100% fail-open;
   Prometheus /metrics exposes zero-cardinality veronica_telemetry_* metrics with zero PII.
"""

from __future__ import annotations

import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest import mock

from veronica.adapters.llm_provider_boundary import (
    DEFAULT_MODEL_COMPATIBILITY,
    ImageRef,
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmProviderError,
    LlmStreamEvent,
    LlmToolCall,
    LlmUsageRecord,
    ModelCompatibility,
    PinnedModelRoute,
    PinnedRouteTarget,
    ProviderCircuitBreaker,
    RoutingLlmProviderAdapter,
)
from veronica.adapters.otlp_http_sink import (
    OtlpEgressPolicy,
    OtlpHttpJsonSink,
    OtlpHttpSinkConfig,
)
from veronica.agent_tool_loop import _build_concrete_fallback_summary, _execute_tool, _model_tool_output
from veronica.telemetry.context import bind_telemetry_context
from veronica.telemetry.model import TelemetryConfig
from veronica.telemetry.pipeline import TelemetryPipeline
from veronica.telemetry.policy import PrototypeDeploymentExportAuthorizer
from veronica.telemetry.ports import InMemoryTelemetrySink
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    _MultiTenantMetrics,
    render_prometheus_metrics,
)
from veronica.vision import review_image


class _LoopbackOtlpServer:
    """Real loopback HTTP server collecting decoded OTLP spans."""

    def __init__(self, *, mode: str = 'ok') -> None:
        self.mode = mode  # 'ok' | '500' | 'stall'
        self.lock = threading.Lock()
        self.batches: list[dict] = []
        self.headers: list[dict] = []
        self.spans: list[dict] = []
        self.release_stall = threading.Event()
        parent = self

        class _H(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                n = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(n) if n > 0 else b''
                if parent.mode == 'stall':
                    parent.release_stall.wait(timeout=5.0)
                if parent.mode == '500':
                    try:
                        self.send_response(500)
                        self.send_header('Content-Length', '5')
                        self.end_headers()
                        self.wfile.write(b'error')
                    except OSError:
                        pass
                    return
                doc = json.loads(body.decode('utf-8'))
                hdr_map = {k.lower(): v for k, v in self.headers.items()}
                with parent.lock:
                    parent.batches.append(doc)
                    parent.headers.append(hdr_map)
                    for rs in doc.get('resourceSpans', []):
                        for ss in rs.get('scopeSpans', []):
                            parent.spans.extend(ss.get('spans', []))
                try:
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Content-Length', '2')
                    self.end_headers()
                    self.wfile.write(b'{}')
                except OSError:
                    pass

            def log_message(self, format: str, *args) -> None:  # noqa: A002
                return None

        self._srv = ThreadingHTTPServer(('127.0.0.1', 0), _H)
        self.port = self._srv.server_address[1]
        self._t = threading.Thread(target=self._srv.serve_forever, daemon=True)
        self._t.start()

    @property
    def url(self) -> str:
        return f'http://127.0.0.1:{self.port}/api/public/otel/v1/traces'

    def close(self) -> None:
        self.release_stall.set()
        self._srv.shutdown()
        self._srv.server_close()
        self._t.join(timeout=2.0)


def _attr_map(otlp_span: dict) -> dict:
    out = {}
    for kv in otlp_span.get('attributes', []):
        v = kv.get('value', {})
        if 'stringValue' in v:
            out[kv['key']] = v['stringValue']
        elif 'boolValue' in v:
            out[kv['key']] = v['boolValue']
        elif 'intValue' in v:
            out[kv['key']] = int(v['intValue'])
        elif 'doubleValue' in v:
            out[kv['key']] = float(v['doubleValue'])
        elif 'arrayValue' in v:
            out[kv['key']] = [
                next(iter(item.values())) for item in v['arrayValue'].get('values', []) if item
            ]
    return out


def _make_otlp_pipeline(
    url: str,
    port: int,
    *,
    projection: str = 'langfuse_v4',
    profile: str = 'prod_zero_pii',
    known_safe_models: frozenset[str] = frozenset(('veronica-stub-v1', 'model-a', 'model-b')),
    read_timeout_seconds: float = 1.5,
) -> TelemetryPipeline:
    egress = OtlpEgressPolicy(
        allowed_host='127.0.0.1',
        allowed_port=port,
        allowed_path='/api/public/otel/v1/traces',
        allow_insecure_local_http=True,
        allowed_private_cidrs=('127.0.0.1/32', '::1/128'),
        allow_public_https=False,
        connect_timeout_seconds=0.5,
        read_timeout_seconds=read_timeout_seconds,
    )
    cfg = OtlpHttpSinkConfig(
        endpoint=url,
        destination_id='loopback_e2e',
        egress_policy=egress,
        profile=profile,
        projection=projection,
        flush_interval_seconds=0.04,
    )
    auth = PrototypeDeploymentExportAuthorizer(
        allowed_destination_ids=('loopback_e2e',),
        local_dev_prototype_opt_in=True,
        allow_dev_whitebox=(profile == 'dev_whitebox'),
    )
    sink = OtlpHttpJsonSink(cfg, authorizer=auth)
    return TelemetryPipeline(
        config=TelemetryConfig(
            enabled=True,
            profile=profile,
            known_safe_models=known_safe_models,
            known_safe_providers=frozenset(('stub', 'prov-a', 'prov-b', 'prov-primary', 'prov-fallback', 'prov-vision')),
            known_safe_offerings=frozenset(('off-a', 'off-b', 'off-primary', 'off-fallback', 'off-vision')),
        ),
        sink=sink,
        authorizer=auth,
        default_export_eligibility_ref='proto:elig:e2e',
        default_handling_decision_ref='proto:hand:e2e',
        default_operation_auth_ref='proto:oad:e2e',
        source_prefix='test:',
    )


def _make_inmemory_pipeline(
    *,
    profile: str = 'prod_zero_pii',
    known_safe_models: frozenset[str] = frozenset(('veronica-stub-v1', 'model-a', 'model-b', 'vision-m1')),
) -> tuple[TelemetryPipeline, InMemoryTelemetrySink]:
    mem = InMemoryTelemetrySink(destination_id='mem_e2e')
    auth = PrototypeDeploymentExportAuthorizer(
        allowed_destination_ids=('mem_e2e',),
        local_dev_prototype_opt_in=True,
        allow_dev_whitebox=(profile == 'dev_whitebox'),
    )
    pipe = TelemetryPipeline(
        config=TelemetryConfig(
            enabled=True,
            profile=profile,
            known_safe_models=known_safe_models,
            known_safe_providers=frozenset(('stub', 'prov-a', 'prov-b', 'prov-primary', 'prov-fallback', 'prov-vision')),
            known_safe_offerings=frozenset(('off-a', 'off-b', 'off-primary', 'off-fallback', 'off-vision')),
        ),
        sink=mem,
        authorizer=auth,
        default_export_eligibility_ref='proto:elig:e2e',
        default_handling_decision_ref='proto:hand:e2e',
        default_operation_auth_ref='proto:oad:e2e',
        source_prefix='test:',
    )
    return pipe, mem


class TestTelemetryTraceEndToEnd(unittest.TestCase):
    def test_real_runtime_with_prototype_opt_in_and_misconfigured_env_fails_closed_and_open(self) -> None:
        collector = _LoopbackOtlpServer(mode='ok')
        try:
            # 1. P0-1: Real runtime with prototype opt-in sends ZERO wire bytes for ordinary runtime business turns
            env_proto = {
                'VERONICA_OTLP_EXPORT_ENABLED': 'true',
                'VERONICA_OTLP_ENDPOINT': collector.url,
                'VERONICA_OTLP_PROJECTION': 'langfuse_v4',
                'VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP': 'true',
                'VERONICA_OTLP_ALLOW_LOOPBACK': 'true',
                'VERONICA_OTLP_PROTOTYPE_LOCAL_OPT_IN': 'true',
            }
            with mock.patch.dict(os.environ, env_proto, clear=True), TemporaryDirectory() as td:
                rt = MultiTenantPlatformRuntime(Path(td))
                try:
                    rt.issue_agent_grant('t1', 'p1', 't1', {'grant_id': 'g1', 'allowed_models': ['veronica-stub-v1'], 'budget_token_limit': 500})
                    sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 's1', 'grant_id': 'g1'})
                    res = rt.execute_agent_session_turn('t1', 'p1', 't1', sess['session_id'], {'work_order_id': 'wo1', 'model': 'veronica-stub-v1', 'message': 'biz'})
                    self.assertEqual(res['status'], 'completed')
                    rt._telemetry_pipeline.flush(timeout_seconds=0.5)
                    self.assertEqual(len(collector.spans), 0)
                finally:
                    rt.close()

            # 2. P1-1: Misconfigured telemetry env (HTTP without CIDRs) NEVER crashes runtime construction!
            env_bad = {
                'VERONICA_OTLP_EXPORT_ENABLED': 'true',
                'VERONICA_OTLP_ENDPOINT': collector.url,
                'VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP': 'true',
                'VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS': '0.0.0.0/0',
            }
            with mock.patch.dict(os.environ, env_bad, clear=True), TemporaryDirectory() as td:
                rt_bad = MultiTenantPlatformRuntime(Path(td))
                try:
                    self.assertFalse(rt_bad._telemetry_pipeline.enabled)
                    rt_bad.issue_agent_grant('t1', 'p1', 't1', {'grant_id': 'g1', 'allowed_models': ['veronica-stub-v1'], 'budget_token_limit': 500})
                    sess = rt_bad.create_agent_session('t1', 'p1', 't1', {'session_id': 's2', 'grant_id': 'g1'})
                    res = rt_bad.execute_agent_session_turn('t1', 'p1', 't1', sess['session_id'], {'work_order_id': 'wo2', 'model': 'veronica-stub-v1', 'message': 'ok'})
                    self.assertEqual(res['status'], 'completed')
                finally:
                    rt_bad.close()
        finally:
            collector.close()

    def test_sync_and_sse_agent_session_turns_export_full_linked_trace_tree(self) -> None:
        collector = _LoopbackOtlpServer(mode='ok')
        try:
            pipe = _make_otlp_pipeline(collector.url, collector.port, projection='langfuse_v4')
            with TemporaryDirectory() as td:
                rt = MultiTenantPlatformRuntime(Path(td), telemetry_pipeline=pipe)
                try:
                    rt.issue_agent_grant(
                        't1', 'p1', 't1',
                        {'grant_id': 'g1', 'allowed_models': ['veronica-stub-v1'], 'budget_token_limit': 2000},
                    )
                    sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 'sess-e2e-1', 'grant_id': 'g1'})

                    sync_res = rt.execute_agent_session_turn(
                        't1', 'p1', 't1', sess['session_id'],
                        {'work_order_id': 'wo-sync-1', 'model': 'veronica-stub-v1', 'message': 'Hello sync'},
                    )
                    self.assertEqual(sync_res['status'], 'completed')

                    c0, it0 = rt.open_agent_session_turn_stream(
                        't1', 'p1', 't1', sess['session_id'],
                        {'work_order_id': 'wo-sse-1', 'model': 'veronica-stub-v1', 'message': 'Hello sse', 'stream': True},
                    )
                    raw_sse = (c0 + b''.join(it0)).decode('utf-8')
                    self.assertIn('turn_end', raw_sse)

                    self.assertTrue(pipe.flush(timeout_seconds=2.0))

                    snap = _MultiTenantMetrics().snapshot(rt, hmac_required=False)
                    self.assertGreater(snap['telemetry_spans_exported_total'], 0)
                    prom = render_prometheus_metrics(snap)
                    self.assertIn('veronica_telemetry_spans_exported_total', prom)
                    self.assertIn('veronica_telemetry_queue_bytes', prom)
                    self.assertIn('veronica_telemetry_circuit_open', prom)
                    self.assertNotIn('sess-e2e-1', prom)
                    self.assertNotIn('Hello sync', prom)
                finally:
                    rt.close()
            pipe.close()

            roots = [s for s in collector.spans if 'parentSpanId' not in s]
            self.assertEqual(len(roots), 2)
            self.assertGreaterEqual(len(collector.headers), 1)
            for hdrs in collector.headers:
                self.assertEqual(hdrs.get('x-langfuse-ingestion-version'), '4')
            for root in roots:
                tid = root['traceId']
                tree = [s for s in collector.spans if s['traceId'] == tid]
                names = {s['name'] for s in tree}
                self.assertIn('veronica.agent.run', names)
                self.assertIn('veronica.ingress.route_and_policy', names)
                self.assertIn('veronica.budget.fence', names)
                self.assertIn('veronica.llm.generation', names)
                ids = {s['spanId'] for s in tree}
                for sp in tree:
                    if sp['spanId'] != root['spanId']:
                        self.assertIn(sp['parentSpanId'], ids)
                gen_sp = next(s for s in tree if s['name'] == 'veronica.llm.generation')
                gm = _attr_map(gen_sp)
                self.assertEqual(gm['langfuse.observation.type'], 'generation')
                self.assertEqual(gm['langfuse.observation.model.name'], 'veronica-stub-v1')
                self.assertIn('langfuse.observation.usage_details', gm)
        finally:
            collector.close()

    def test_same_tenant_same_runner_different_routes_non_lifo_interleaved_all_3_sse_surfaces(self) -> None:
        """Strengthened Scenario #1 + P0-7: verifies REAL receipts, EXACT models, and ZERO leaked leases."""
        pipe, mem = _make_inmemory_pipeline()
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), telemetry_pipeline=pipe)
            try:
                rt.issue_agent_grant(
                    't1', 'p1', 't1',
                    {'grant_id': 'g1', 'allowed_models': ['model-a', 'model-b'], 'budget_token_limit': 10000},
                )
                sess_a = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 'sess-a', 'grant_id': 'g1'})
                sess_b = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 'sess-b', 'grant_id': 'g1'})

                target_a = PinnedRouteTarget(
                    offering_id='off-a', model_id='model-a',
                    provider_record={'provider_id': 'prov-a', 'provider_kind': 'stub'}, model_role='chat',
                )
                target_b = PinnedRouteTarget(
                    offering_id='off-b', model_id='model-b',
                    provider_record={'provider_id': 'prov-b', 'provider_kind': 'stub'}, model_role='chat',
                )
                # Real decision_context WITH tenant_id so real _record_pinned_route_outcome reads real receipt!
                route_a = PinnedModelRoute(
                    primary=target_a,
                    decision_context={
                        'tenant_id': 't1', 'caller_principal_id': 'p1',
                        'selected_offering_id': 'off-a', 'selected_model_id': 'model-a',
                        'selected_provider_id': 'prov-a', 'route_tag': 'A',
                    },
                )
                route_b = PinnedModelRoute(
                    primary=target_b,
                    decision_context={
                        'tenant_id': 't1', 'caller_principal_id': 'p1',
                        'selected_offering_id': 'off-b', 'selected_model_id': 'model-b',
                        'selected_provider_id': 'prov-b', 'route_tag': 'B',
                    },
                )

                settled_records: list[dict] = []
                orig_record_outcome = rt._record_pinned_route_outcome

                def _spy_outcome(runner, pinned_route, *, outcome, error_code=''):
                    receipt = runner._provider.last_execution_receipt()
                    settled_records.append({
                        'tag': (pinned_route.decision_context or {}).get('route_tag', ''),
                        'outcome': outcome,
                        'receipt': receipt,
                    })
                    return orig_record_outcome(runner, pinned_route, outcome=outcome, error_code=error_code)

                class _ChunkedAdapter:
                    def __init__(self, pid: str, mid: str) -> None:
                        self.pid = pid
                        self.mid = mid

                    def stream(self, req, *, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                        u = LlmUsageRecord(5, 5, 10, self.pid, self.mid)
                        yield LlmStreamEvent('text_delta', text_delta=f'[{self.mid}:1]', model=self.mid, provider_id=self.pid)
                        yield LlmStreamEvent('text_delta', text_delta=f'[{self.mid}:2]', model=self.mid, provider_id=self.pid)
                        yield LlmStreamEvent('text_delta', text_delta=f'[{self.mid}:3]', model=self.mid, provider_id=self.pid)
                        yield LlmStreamEvent('usage', usage=u, model=self.mid, provider_id=self.pid)
                        yield LlmStreamEvent(
                            'completed', finish_reason='stop', usage=u,
                            response_digest='sha256:' + ('1' * 64),
                            content=f'[{self.mid}:1][{self.mid}:2][{self.mid}:3]',
                            model=self.mid, provider_id=self.pid,
                        )

                with rt._lease_agent_runner('t1', 'p1', 't1') as runner:
                    routing_adapter: RoutingLlmProviderAdapter = runner._provider
                    orig_build = routing_adapter._build_adapter_from_record

                    def _custom_build(rec):
                        if isinstance(rec, dict) and rec.get('provider_id') == 'prov-a':
                            return _ChunkedAdapter('prov-a', 'model-a')
                        if isinstance(rec, dict) and rec.get('provider_id') == 'prov-b':
                            return _ChunkedAdapter('prov-b', 'model-b')
                        return orig_build(rec)

                    routing_adapter._build_adapter_from_record = _custom_build

                def _fake_resolve(runner, *, explicit_model=None, **kwargs):
                    if explicit_model == 'model-b':
                        return 'model-b', {'offering_id': 'off-b', 'cost_per_1k_tokens': '0'}, route_b
                    return 'model-a', {'offering_id': 'off-a', 'cost_per_1k_tokens': '0'}, route_a

                with mock.patch.object(rt, '_resolve_and_guard_model_invocation', side_effect=_fake_resolve), \
                     mock.patch.object(rt, '_record_pinned_route_outcome', side_effect=_spy_outcome):

                    def _verify_interleaved(label: str, open_a, open_b) -> None:
                        mem.clear()
                        settled_records.clear()

                        c_a0, it_a = open_a()
                        c_b0, it_b = open_b()
                        # Non-LIFO interleaving on same thread: next(A) -> next(B) -> next(A) -> close(A) -> drain(B)
                        chunks_a = [c_a0, next(it_a)]
                        chunks_b = [c_b0, next(it_b)]
                        chunks_a.append(next(it_a))
                        it_a.close()
                        chunks_b.extend(list(it_b))

                        raw_a = b''.join(chunks_a).decode('utf-8')
                        raw_b = b''.join(chunks_b).decode('utf-8')
                        self.assertIn('model-a', raw_a, msg=f'{label}: Stream A missing model-a output')
                        self.assertNotIn('model-b', raw_a, msg=f'{label}: Stream A contaminated by model-b')
                        self.assertIn('model-b', raw_b, msg=f'{label}: Stream B missing model-b output')
                        self.assertNotIn('model-a', raw_b, msg=f'{label}: Stream B contaminated by model-a')

                        # Single route-outcome settlement + REAL receipt verification for Stream B!
                        rec_a = [r for r in settled_records if r['tag'] == 'A']
                        rec_b = [r for r in settled_records if r['tag'] == 'B']
                        self.assertEqual(len(rec_a), 1, msg=f'{label}: Stream A settled {len(rec_a)} times')
                        self.assertEqual(len(rec_b), 1, msg=f'{label}: Stream B settled {len(rec_b)} times')
                        self.assertEqual(rec_b[0]['outcome'], 'succeeded')
                        self.assertIsNotNone(rec_b[0]['receipt'], msg=f'{label}: Stream B missing real execution receipt')
                        self.assertEqual(rec_b[0]['receipt']['executed_model_id'], 'model-b')
                        self.assertEqual(rec_b[0]['receipt']['executed_provider_id'], 'prov-b')

                        # Exact trace & model correspondence (early-closed A = error -> ONLY model-a; completed B = ok -> ONLY model-b!)
                        snaps = mem.snapshot()
                        roots = [s for s in snaps if s.is_root]
                        self.assertEqual(len(roots), 2)
                        self.assertNotEqual(roots[0].trace_id, roots[1].trace_id)
                        root_a = next((r for r in roots if r.status_code == 'error'), None)
                        root_b = next((r for r in roots if r.status_code == 'ok'), None)
                        self.assertIsNotNone(root_a, msg=f'{label}: Missing error root for early-closed Stream A')
                        self.assertIsNotNone(root_b, msg=f'{label}: Missing ok root for completed Stream B')
                        gens_a = [s for s in snaps if s.trace_id == root_a.trace_id and s.name == 'veronica.llm.generation']
                        gens_b = [s for s in snaps if s.trace_id == root_b.trace_id and s.name == 'veronica.llm.generation']
                        self.assertGreaterEqual(len(gens_a), 1, msg=f'{label}: Missing generation span for Stream A')
                        self.assertGreaterEqual(len(gens_b), 1, msg=f'{label}: Missing generation span for Stream B')
                        self.assertEqual(
                            {dict(g.attributes).get('gen_ai.request.model') for g in gens_a},
                            {'model-a'},
                            msg=f'{label}: Stream A trace did not bind strictly to model-a',
                        )
                        self.assertEqual(
                            {dict(g.attributes).get('gen_ai.request.model') for g in gens_b},
                            {'model-b'},
                            msg=f'{label}: Stream B trace did not bind strictly to model-b',
                        )

                        # P0-7: Lifecycle lease depth MUST return to 0 on caller thread after non-LIFO closes!
                        self.assertEqual(rt._lifecycle.active_lease_count(), 0, msg=f'{label}: Leaked active lease!')
                        self.assertFalse(rt._lifecycle.has_current_thread_lease(), msg=f'{label}: Leaked thread lease depth!')

                    _verify_interleaved(
                        'openai_chat_sse',
                        lambda: rt.open_openai_chat_completions_stream(
                            't1', 'p1', 't1',
                            {'model': 'model-a', 'stream': True, 'messages': [{'role': 'user', 'content': 'hi A'}]},
                            headers={'X-Veronica-Grant-Id': 'g1', 'X-Veronica-Work-Order-Id': 'wo-chat-a'},
                        ),
                        lambda: rt.open_openai_chat_completions_stream(
                            't1', 'p1', 't1',
                            {'model': 'model-b', 'stream': True, 'messages': [{'role': 'user', 'content': 'hi B'}]},
                            headers={'X-Veronica-Grant-Id': 'g1', 'X-Veronica-Work-Order-Id': 'wo-chat-b'},
                        ),
                    )
                    _verify_interleaved(
                        'openai_responses_sse',
                        lambda: rt.open_openai_responses_stream(
                            't1', 'p1', 't1',
                            {'model': 'model-a', 'stream': True, 'input': 'hi A'},
                            headers={'X-Veronica-Grant-Id': 'g1', 'X-Veronica-Work-Order-Id': 'wo-resp-a'},
                        ),
                        lambda: rt.open_openai_responses_stream(
                            't1', 'p1', 't1',
                            {'model': 'model-b', 'stream': True, 'input': 'hi B'},
                            headers={'X-Veronica-Grant-Id': 'g1', 'X-Veronica-Work-Order-Id': 'wo-resp-b'},
                        ),
                    )
                    _verify_interleaved(
                        'session_sse',
                        lambda: rt.open_agent_session_turn_stream(
                            't1', 'p1', 't1', sess_a['session_id'],
                            {'work_order_id': 'wo-sess-a', 'model': 'model-a', 'message': 'hi A', 'stream': True},
                        ),
                        lambda: rt.open_agent_session_turn_stream(
                            't1', 'p1', 't1', sess_b['session_id'],
                            {'work_order_id': 'wo-sess-b', 'model': 'model-b', 'message': 'hi B', 'stream': True},
                        ),
                    )

                # Verify draining rejects new operations after non-LIFO SSE runs (P0-7)!
                rt._lifecycle.begin_drain()
                with self.assertRaisesRegex(RuntimeError, 'multitenant-runtime-closed'):
                    with rt._lifecycle.lease_operation():
                        pass
            finally:
                rt.close()

    def test_sse_pre_first_frame_parse_error_midstream_error_and_early_cancel_status(self) -> None:
        """Verifies P1-2 & P1-3 across real OpenAI Chat, OpenAI Responses, and Agent Session SSE entrypoints."""
        pipe, mem = _make_inmemory_pipeline()
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), telemetry_pipeline=pipe)
            try:
                rt.issue_agent_grant('t1', 'p1', 't1', {'grant_id': 'g1', 'allowed_models': ['veronica-stub-v1'], 'budget_token_limit': 5000})
                sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 'sess-err', 'grant_id': 'g1'})

                # 1. P1-3: Chat SSE parse error AFTER route resolution settles route outcome once as 'rejected' + root ERROR
                route_a = PinnedModelRoute(
                    primary=PinnedRouteTarget(
                        offering_id='off-a', model_id='veronica-stub-v1',
                        provider_record={'provider_id': 'stub', 'provider_kind': 'stub'},
                    ),
                    decision_context={'tenant_id': 't1', 'selected_offering_id': 'off-a'},
                )
                settled = []
                with mock.patch.object(rt, '_resolve_and_guard_model_invocation', return_value=('veronica-stub-v1', {'offering_id': 'off-a'}, route_a)), \
                     mock.patch.object(rt, '_record_pinned_route_outcome', side_effect=lambda r, pr, *, outcome, error_code='': settled.append((outcome, error_code))):
                    with self.assertRaises(ValueError):
                        rt.open_openai_chat_completions_stream(
                            't1', 'p1', 't1',
                            {'model': 'veronica-stub-v1', 'stream': True, 'messages': []},  # invalid empty messages!
                            headers={'X-Veronica-Grant-Id': 'g1', 'X-Veronica-Work-Order-Id': 'wo-bad'},
                        )
                self.assertEqual(len(settled), 1)
                self.assertEqual(settled[0][0], 'rejected')
                roots = [s for s in mem.snapshot() if s.is_root]
                self.assertEqual(len(roots), 1)
                self.assertEqual(roots[0].status_code, 'error')

                # 2. P1-2: Mid-stream error SSE event (stream drains cleanly after yielding error frame) -> root MUST be ERROR!
                mem.clear()

                class _MidStreamFailAdapter:
                    def stream(self, req, *, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                        yield LlmStreamEvent('text_delta', text_delta='partial', model='veronica-stub-v1', provider_id='stub')
                        raise LlmProviderError('llm-provider-http-error:500')

                with rt._lease_agent_runner('t1', 'p1', 't1') as runner:
                    orig_b = runner._provider._build_adapter_from_record
                    runner._provider._build_adapter_from_record = lambda rec: _MidStreamFailAdapter()
                    try:
                        c0, it0 = rt.open_openai_chat_completions_stream(
                            't1', 'p1', 't1',
                            {'model': 'veronica-stub-v1', 'stream': True, 'messages': [{'role': 'user', 'content': 'boom'}]},
                            headers={'X-Veronica-Grant-Id': 'g1', 'X-Veronica-Work-Order-Id': 'wo-mid-err'},
                        )
                        raw = (c0 + b''.join(it0)).decode('utf-8')
                        self.assertIn('event: error', raw)
                    finally:
                        runner._provider._build_adapter_from_record = orig_b
                roots_mid = [s for s in mem.snapshot() if s.is_root]
                self.assertEqual(len(roots_mid), 1)
                self.assertEqual(roots_mid[0].status_code, 'error')
                self.assertEqual(roots_mid[0].level, 'ERROR')

                # 3. P1-2: Pre-cancelled Agent Session SSE -> root MUST be WARNING / cancelled (NOT aborted)!
                mem.clear()
                ev_cancel = threading.Event()
                ev_cancel.set()
                c_can, it_can = rt.open_agent_session_turn_stream(
                    't1', 'p1', 't1', sess['session_id'],
                    {'work_order_id': 'wo-can', 'model': 'veronica-stub-v1', 'message': 'stop', 'stream': True},
                    cancel_event=ev_cancel,
                )
                raw_can = (c_can + b''.join(it_can)).decode('utf-8')
                self.assertIn('cancelled', raw_can)
                roots_can = [s for s in mem.snapshot() if s.is_root]
                self.assertEqual(len(roots_can), 1)
                self.assertEqual(roots_can[0].status_code, 'error')
                self.assertEqual(roots_can[0].level, 'WARNING')
                self.assertEqual(roots_can[0].status_message, 'cancelled')
            finally:
                rt.close()

    def test_parallel_tools_real_vision_and_delegation_nesting_and_ok_false_status(self) -> None:
        """Tests parallel tool durations, ok=False ERROR status, and REAL review_image + delegation nesting."""
        pipe, mem = _make_inmemory_pipeline()
        completion_order: list[str] = []

        # 1. Parallel tools: distinct durations, out-of-order completion, exception + ok=False error spans
        h = pipe.start_run(run_id='tools-real', tenant_id='t1', surface='session_sync')

        def _exec(name: str, args: dict):
            if name == 'sandbox_search_files':
                time.sleep(0.06)
                completion_order.append(name)
                return {'ok': True}
            if name == 'sandbox_read_file':
                time.sleep(0.01)
                completion_order.append(name)
                return {'ok': False, 'error': 'file_not_found'}
            if name == 'sandbox_shell':
                raise RuntimeError('tool-crashed')
            return {'ok': True}

        with bind_telemetry_context(pipe, h):
            import concurrent.futures, contextvars

            calls = [
                LlmToolCall('c1', 'sandbox_search_files', '{}'),
                LlmToolCall('c2', 'sandbox_read_file', '{}'),
                LlmToolCall('c3', 'sandbox_shell', '{}'),
            ]
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
                futs = []
                for idx_c, tc in enumerate(calls):
                    ctx = contextvars.copy_context()
                    futs.append(pool.submit(ctx.run, _execute_tool, _exec, tc, {}, f't-{idx_c}', f'e-{idx_c}'))
                self.assertTrue(futs[0].result()['ok'])
                self.assertFalse(futs[1].result()['ok'])
                with self.assertRaisesRegex(RuntimeError, 'tool-crashed'):
                    futs[2].result()

            _model_tool_output('sandbox_read_file', json.dumps({'ok': True, 'content': 'X' * 50_000}))
            self.assertTrue(_build_concrete_fallback_summary(
                [{'tool': 'sandbox_shell', 'ok': False, 'error': 'tool-crashed'}],
                {'outputs': (), 'workspace': ()},
                user_message='run task', stop_reason='max_steps_reached',
            ))
        pipe.finish_run(h)

        # Verify out-of-order completion and independent durations
        self.assertEqual(completion_order, ['sandbox_read_file', 'sandbox_search_files'])
        snaps = mem.snapshot()
        by_tool = {dict(s.attributes).get('veronica.tool_name'): s for s in snaps if s.name == 'veronica.tool.exec'}
        slow_ns = by_tool['sandbox_search_files'].end_time_unix_nano - by_tool['sandbox_search_files'].start_time_unix_nano
        fast_ns = by_tool['sandbox_read_file'].end_time_unix_nano - by_tool['sandbox_read_file'].start_time_unix_nano
        self.assertGreater(slow_ns, fast_ns)
        # P1-12: Tool returning {"ok": False} MUST produce ERROR span!
        self.assertEqual(by_tool['sandbox_read_file'].status_code, 'error')
        self.assertEqual(by_tool['sandbox_read_file'].level, 'ERROR')
        self.assertEqual(by_tool['sandbox_read_file'].anomaly_code, 'TOOL_EXEC_FAILED')
        self.assertEqual(by_tool['sandbox_shell'].status_code, 'error')

        # 2. REAL production `veronica.vision.review_image` called inside `_execute_tool`!
        mem.clear()
        png_bytes = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        rev_id = 'rev_' + ('a' * 32)
        img_row = {
            'revision_id': rev_id, 'status': 'available', 'representation': 'png',
            'media_type': 'image/png', 'byte_length': len(png_bytes),
            'sha256': hashlib.sha256(png_bytes).hexdigest(),
        }

        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td),
                telemetry_pipeline=pipe,
                vision_policy=lambda *args: True,
            )
            try:
                rt.issue_agent_grant('t1', 'p1', 't1', {'grant_id': 'g1', 'allowed_models': ['vision-m1'], 'budget_token_limit': 10000})
                sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 's-vis', 'grant_id': 'g1'})
                vis_route = PinnedModelRoute(
                    primary=PinnedRouteTarget(
                        offering_id='off-vision', model_id='vision-m1',
                        provider_record={'provider_id': 'prov-vision', 'provider_kind': 'openai_compat', 'base_url': 'https://example.invalid/v1'},
                        model_role='vision_understand',
                    )
                )
                verdict_body = {'content': '{"passed":true,"defects":[]}'}

                class _FakeDelivery:
                    owner = ('t1', 'p1', sess['session_id'])
                    active_entries = ()
                    pending_revisions = {rev_id}

                    def lookup(self, handle, messages):
                        return rev_id

                    def resolve(self, revision, content=True, entries=None):
                        return img_row, png_bytes

                class _VisionStubAdapter:
                    def complete(self, req):
                        from veronica.adapters.vision_boundary import wire_message
                        for m in req.messages:
                            if m.image_refs:
                                wire_message(m, 'vision-m1', 'prov-vision')
                        return LlmCompletionResponse(
                            content=verdict_body['content'],
                            finish_reason='stop',
                            model='vision-m1',
                            provider_id='prov-vision',
                            usage=LlmUsageRecord(10, 5, 15, 'prov-vision', 'vision-m1'),
                            response_digest='sha256:' + ('5' * 64),
                        )

                with rt._lease_agent_runner('t1', 'p1', 't1') as runner:
                    runner._provider._build_adapter_from_record = lambda rec: _VisionStubAdapter()

                h_vis = pipe.start_run(run_id='vis-real', tenant_id='t1', surface='session_sync')
                delivery = _FakeDelivery()
                with mock.patch.object(rt, '_resolve_and_guard_model_invocation', return_value=('vision-m1', {'offering_id': 'off-vision', 'cost_per_1k_tokens': '0'}, vis_route)), \
                     mock.patch.object(rt, '_require_session_for_sandbox', return_value=None), \
                     bind_telemetry_context(pipe, h_vis):
                    vis_tc = LlmToolCall('vc1', 'vision_review', '{}')
                    vis_res = _execute_tool(
                        lambda _n, _a: review_image(rt, delivery, 'shot-1', 'wo-vis-1', None),
                        vis_tc, {}, 't-v1', 'e-v1',
                    )
                    self.assertTrue(vis_res['visual_passed'])

                    # Also verify invalid JSON verdict inside review_image marks vision span ERROR!
                    verdict_body['content'] = '{"passed":true,"defects":["contradiction"]}'
                    with self.assertRaisesRegex(ValueError, 'vision-invalid-verdict'):
                        review_image(rt, delivery, 'shot-1', 'wo-vis-2', None)
                pipe.finish_run(h_vis)

                vis_snaps = mem.snapshot()
                by_id = {s.span_id: s for s in vis_snaps}
                tool_sp = next(s for s in vis_snaps if s.name == 'veronica.tool.exec')
                vis_ok = next(s for s in vis_snaps if s.name == 'veronica.vision.review' and s.status_code == 'ok')
                vis_err = next(s for s in vis_snaps if s.name == 'veronica.vision.review' and s.status_code == 'error')
                gen_under_vis = next(s for s in vis_snaps if s.name == 'veronica.llm.generation' and s.parent_span_id == vis_ok.span_id)
                self.assertEqual(vis_ok.parent_span_id, tool_sp.span_id)
                self.assertEqual(by_id[gen_under_vis.parent_span_id].name, 'veronica.vision.review')
                self.assertEqual(vis_err.level, 'ERROR')
            finally:
                rt.close()

        # 3. REAL production `veronica.delegation.delegate` called inside `_execute_tool`!
        mem.clear()
        import sys
        source_inputs = str(Path(__file__).resolve().parents[2] / 'spec' / 'contract' / 'source_inputs')
        if source_inputs not in sys.path:
            sys.path.insert(0, source_inputs)
        from tests.integration.delegation_fixture import admitted_parent
        from veronica.delegation import delegate as real_delegate

        with TemporaryDirectory() as td:
            td_path = Path(td)
            authority = admitted_parent(td_path, lambda _prop: True)
            rt = MultiTenantPlatformRuntime(
                td_path / 'rt',
                telemetry_pipeline=pipe,
                delegation_parent=lambda *args: authority,
            )
            try:
                rt.issue_agent_grant('acme', 'alice', 'acme', {'grant_id': 'g-del', 'allowed_models': ['m'], 'budget_token_limit': 6000})
                sess = rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-del', 'grant_id': 'g-del'})
                child_route = PinnedModelRoute(
                    primary=PinnedRouteTarget(
                        offering_id='off-a', model_id='m',
                        provider_record={'provider_id': 'prov-a', 'provider_kind': 'stub'},
                        completion_mode='sse',
                    )
                )
                del_finish = {'reason': 'stop'}

                class _DelStreamAdapter:
                    def stream(self, req, *, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                        u = LlmUsageRecord(12, 8, 20, 'prov-a', 'm')
                        yield LlmStreamEvent('text_delta', text_delta='review passed', model='m', provider_id='prov-a')
                        yield LlmStreamEvent('usage', usage=u, model='m', provider_id='prov-a')
                        yield LlmStreamEvent(
                            'completed', finish_reason=del_finish['reason'], usage=u,
                            response_digest='sha256:' + ('7' * 64), content='review passed',
                            model='m', provider_id='prov-a',
                        )

                class _Dispatcher:
                    resolved_model = 'm'
                    child_route = None

                disp = _Dispatcher()
                disp.child_route = child_route

                with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                    runner._provider._build_adapter_from_record = lambda rec: _DelStreamAdapter()
                    sess_obj = runner.get_session(caller_tenant_id='acme', caller_principal_id='alice', session_id=sess['session_id'])
                    h_del = pipe.start_run(run_id='del-real', tenant_id='acme', surface='session_sync')
                    with mock.patch.object(rt, '_require_session_for_sandbox', return_value=None), \
                         bind_telemetry_context(pipe, h_del):
                        del_tc = LlmToolCall('dc1', 'spawn_subagent', '{}')
                        del_args = {'task': 'check layout', 'acceptance_criteria': 'no overlap', 'mode': 'isolated'}
                        del_res = _execute_tool(
                            lambda _n, _a: real_delegate(
                                rt, runner, sess_obj, 'wo', disp, del_args, 'turn-d1', 'dc1', None, None, lambda: True,
                            ),
                            del_tc, del_args, 'turn-d1', 'exec-d1',
                        )
                        self.assertTrue(del_res['ok'])

                        # Also verify post-stream validation error (`length` finish_reason -> delegation-invalid-result)
                        # marks `veronica.delegation.run` as ERROR (P1-12)!
                        del_finish['reason'] = 'length'
                        with self.assertRaisesRegex(ValueError, 'delegation-invalid-result'):
                            real_delegate(
                                rt, runner, sess_obj, 'wo', disp, del_args, 'turn-d2', 'dc2', None, None, lambda: True,
                            )
                    pipe.finish_run(h_del)

                del_snaps = mem.snapshot()
                by_id_d = {s.span_id: s for s in del_snaps}
                tool_del = next(s for s in del_snaps if s.name == 'veronica.tool.exec')
                del_ok = next(s for s in del_snaps if s.name == 'veronica.delegation.run' and s.status_code == 'ok')
                del_err = next(s for s in del_snaps if s.name == 'veronica.delegation.run' and s.status_code == 'error')
                gen_under_del = next(s for s in del_snaps if s.name == 'veronica.llm.generation' and s.parent_span_id == del_ok.span_id)
                self.assertEqual(del_ok.parent_span_id, tool_del.span_id)
                self.assertEqual(by_id_d[gen_under_del.parent_span_id].name, 'veronica.delegation.run')
                self.assertEqual(del_err.level, 'ERROR')
            finally:
                rt.close()

    def test_failover_post_output_error_buffered_fallback_ttfe_and_structured_output(self) -> None:
        pipe, mem = _make_inmemory_pipeline(known_safe_models=frozenset(('model-a', 'model-b')))
        h = pipe.start_run(run_id='llm-edge-1', tenant_id='t1')
        cb = ProviderCircuitBreaker(failure_threshold=1, cooldown_seconds=30.0)

        class _PreOutputFailAdapter:
            def stream(self, req, *, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                raise LlmProviderError('llm-provider-http-error:429')
                yield  # pragma: no cover

        class _PostOutputFailAdapter:
            def stream(self, req, *, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                yield LlmStreamEvent('text_delta', text_delta='already-emitted', model='model-a', provider_id='prov-post')
                raise LlmProviderError('llm-provider-http-error:429')

        class _SyncOnlyBufferedAdapter:
            def complete(self, req):
                return LlmCompletionResponse(
                    content='buffered ok', finish_reason='stop', model='model-b', provider_id='prov-fallback',
                    usage=LlmUsageRecord(8, 4, 12, 'prov-fallback', 'model-b'),
                    response_digest='sha256:' + ('2' * 64),
                )

        class _HiddenThinkingAdapter:
            def stream(self, req, *, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                yield LlmStreamEvent('thinking_delta', thinking_delta='secret thought', model='model-a', provider_id='prov-a')
                time.sleep(0.06)
                u = LlmUsageRecord(3, 3, 6, 'prov-a', 'model-a')
                yield LlmStreamEvent('text_delta', text_delta='visible', model='model-a', provider_id='prov-a')
                yield LlmStreamEvent('completed', finish_reason='stop', usage=u, response_digest='sha256:' + ('3' * 64), content='visible', model='model-a', provider_id='prov-a')

        class _BadJsonAdapter:
            def complete(self, req):
                return LlmCompletionResponse(
                    content='NOT VALID JSON {{{', finish_reason='stop', model='model-a', provider_id='prov-a',
                    usage=LlmUsageRecord(4, 4, 8, 'prov-a', 'model-a'),
                    response_digest='sha256:' + ('4' * 64),
                )

        adapters = {
            'prov-primary': _PreOutputFailAdapter(),
            'prov-post': _PostOutputFailAdapter(),
            'prov-fallback': _SyncOnlyBufferedAdapter(),
            'prov-think': _HiddenThinkingAdapter(),
            'prov-badjson': _BadJsonAdapter(),
        }
        router = RoutingLlmProviderAdapter(
            tenant_id='t1',
            resolve_provider_fn=lambda t, m: {'provider_id': 'prov-primary', 'provider_kind': 'stub'},
            fallback_provider=_SyncOnlyBufferedAdapter(),
            circuit_breaker=cb,
        )
        router._build_adapter_from_record = lambda rec: adapters[rec['provider_id']]
        req = LlmCompletionRequest(model='model-a', messages=(LlmMessage('user', 'hi'),))

        # 1. Pre-output 429 failover -> opens prov-primary breaker & succeeds on buffered fallback (strictly 2 spans)
        route_fo = PinnedModelRoute(
            primary=PinnedRouteTarget(provider_record={'provider_id': 'prov-primary', 'provider_kind': 'stub'}, model_id='model-a', offering_id='off-primary'),
            fallbacks=(PinnedRouteTarget(provider_record={'provider_id': 'prov-fallback', 'provider_kind': 'stub'}, model_id='model-b', offering_id='off-fallback'),),
        )
        with bind_telemetry_context(pipe, h), router.pin_route(route_fo):
            evs = list(router.stream(req))
        comp_fo = next((e for e in evs if e.event_type == 'completed'), None)
        self.assertIsNotNone(comp_fo)
        self.assertEqual(comp_fo.content, 'buffered ok')
        self.assertEqual(comp_fo.provider_id, 'prov-fallback')
        self.assertEqual((comp_fo.usage.prompt_tokens, comp_fo.usage.completion_tokens, comp_fo.usage.total_tokens), (8, 4, 12))
        self.assertFalse(cb.try_admit('prov-primary'))  # breaker opened on pre-output failure
        gens = [s for s in mem.snapshot() if s.name == 'veronica.llm.generation']
        self.assertEqual(len(gens), 2)
        self.assertEqual(gens[0].status_code, 'error')
        self.assertEqual(gens[1].status_code, 'ok')
        self.assertTrue(dict(gens[1].attributes)['veronica.failover_used'])

        # 2. Post-output failure MUST NOT failover to fallback, MUST NOT trip breaker, and emits NO completed usage billing!
        mem.clear()
        post_evs = []
        route_post = PinnedModelRoute(
            primary=PinnedRouteTarget(provider_record={'provider_id': 'prov-post', 'provider_kind': 'stub'}, model_id='model-a', offering_id='off-a'),
            fallbacks=(PinnedRouteTarget(provider_record={'provider_id': 'prov-fallback', 'provider_kind': 'stub'}, model_id='model-b', offering_id='off-fallback'),),
        )
        with bind_telemetry_context(pipe, h), router.pin_route(route_post):
            with self.assertRaises(LlmProviderError):
                for ev in router.stream(req):
                    post_evs.append(ev)
        self.assertFalse(any(e.event_type in ('completed', 'usage') for e in post_evs))
        self.assertTrue(cb.try_admit('prov-post'))  # post-output failure never trips breaker
        gens_post = [s for s in mem.snapshot() if s.name == 'veronica.llm.generation']
        self.assertEqual(len(gens_post), 1)
        self.assertEqual(gens_post[0].status_code, 'error')

        # 3. TTFE ignores hidden thinking_delta when expose_reasoning_to_client=False
        mem.clear()
        compat_hide = ModelCompatibility(capture_reasoning=True, expose_reasoning_to_client=False)
        route_th = PinnedModelRoute(
            primary=PinnedRouteTarget(provider_record={'provider_id': 'prov-think', 'provider_kind': 'stub'}, model_id='model-a', offering_id='off-a'),
        )
        with bind_telemetry_context(pipe, h), router.pin_route(route_th):
            evs = list(router.stream(req, compat=compat_hide))
        self.assertGreaterEqual(dict(mem.snapshot()[0].attributes)['veronica.ttfe_ms'], 45)

        # 4. Structured output validation failure attributed distinctly
        mem.clear()
        route_sj = PinnedModelRoute(
            primary=PinnedRouteTarget(provider_record={'provider_id': 'prov-badjson', 'provider_kind': 'stub'}, model_id='model-a', offering_id='off-a', require_structured_output=True),
        )
        with bind_telemetry_context(pipe, h), router.pin_route(route_sj):
            with self.assertRaises(LlmProviderError):
                router.complete(req)
        sj_span = mem.snapshot()[0]
        self.assertEqual(sj_span.status_code, 'error')
        self.assertEqual(sj_span.status_message, 'structured_output_invalid')
        self.assertEqual(sj_span.anomaly_code, 'STRUCTURED_OUTPUT_VALIDATION_FAILED')

    def test_fault_injection_collector_500_refused_and_stalled_never_affect_execution(self) -> None:
        srv_500 = _LoopbackOtlpServer(mode='500')
        srv_stall = _LoopbackOtlpServer(mode='stall')
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', 0))
            dead_port = s.getsockname()[1]

        try:
            for label, url, port in (
                ('http_500', srv_500.url, srv_500.port),
                ('stalled', srv_stall.url, srv_stall.port),
                ('refused', f'http://127.0.0.1:{dead_port}/api/public/otel/v1/traces', dead_port),
            ):
                pipe = _make_otlp_pipeline(url, port, read_timeout_seconds=0.15)
                with TemporaryDirectory() as td:
                    rt = MultiTenantPlatformRuntime(Path(td), telemetry_pipeline=pipe)
                    try:
                        rt.issue_agent_grant('t1', 'p1', 't1', {'grant_id': 'g1', 'allowed_models': ['veronica-stub-v1'], 'budget_token_limit': 1000})
                        sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': f's-{label}', 'grant_id': 'g1'})
                        res = rt.execute_agent_session_turn('t1', 'p1', 't1', sess['session_id'], {'work_order_id': f'wo-{label}', 'model': 'veronica-stub-v1', 'message': 'stay resilient'})
                        self.assertEqual(res['status'], 'completed')
                        c0, it0 = rt.open_agent_session_turn_stream('t1', 'p1', 't1', sess['session_id'], {'work_order_id': f'wo-sse-{label}', 'model': 'veronica-stub-v1', 'message': 'sse ok', 'stream': True})
                        self.assertIn('turn_end', (c0 + b''.join(it0)).decode('utf-8'))
                    finally:
                        rt.close()
                pipe.close(timeout_seconds=0.3)
        finally:
            srv_500.close()
            srv_stall.close()

    def test_custom_raising_pipeline_preview_share_cleanup_sse_run_id_and_usage_event_ttfe(self) -> None:
        """Regressions for P1-4 (raising custom pipeline), P2-2 (preview_share cleanup), P2-4 (SSE run_id), P2-5 (usage+TTFE)."""
        # 1. P1-4 + P2-2: Custom TelemetryPipeline raising from record_span/now_unix_nano/enabled NEVER breaks sync or SSE,
        #    and runtime.close() unconditionally clears _preview_share_service even when external pipeline is injected!
        class _RaisingHandle:
            sampled = True
            def now_unix_nano(self):
                raise RuntimeError('clock-boom')

        class _ExplodingRecordPipeline:
            enabled = True
            def start_run(self, **kwargs):
                return _RaisingHandle()
            def record_span(self, *args, **kwargs):
                raise RuntimeError('record-span-boom')
            def finish_run(self, *args, **kwargs):
                raise RuntimeError('finish-run-boom')
            def stats(self):
                return {}

        class _ExplodingEnabledPipeline:
            @property
            def enabled(self):
                raise RuntimeError('enabled-boom')

        for bad_pipe in (_ExplodingRecordPipeline(), _ExplodingEnabledPipeline()):
            with TemporaryDirectory() as td:
                rt = MultiTenantPlatformRuntime(Path(td), telemetry_pipeline=bad_pipe)
                try:
                    rt._preview_share_service = object()
                    rt.issue_agent_grant('t1', 'p1', 't1', {'grant_id': 'g1', 'allowed_models': ['veronica-stub-v1'], 'budget_token_limit': 2000})
                    sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 's-boom', 'grant_id': 'g1'})
                    call_count = {'n': 0}
                    with rt._lease_agent_runner('t1', 'p1', 't1') as runner:
                        orig_complete = runner._provider.complete
                        orig_stream = runner._provider.stream
                        def _count_complete(*a, **kw):
                            call_count['n'] += 1
                            return orig_complete(*a, **kw)
                        def _count_stream(*a, **kw):
                            call_count['n'] += 1
                            return orig_stream(*a, **kw)
                        runner._provider.complete = _count_complete
                        runner._provider.stream = _count_stream
                    res = rt.execute_agent_session_turn('t1', 'p1', 't1', sess['session_id'], {'work_order_id': 'wo-1', 'model': 'veronica-stub-v1', 'message': 'ok'})
                    self.assertEqual(res['status'], 'completed')
                    self.assertEqual(call_count['n'], 1)

                    c0, it0 = rt.open_agent_session_turn_stream('t1', 'p1', 't1', sess['session_id'], {'work_order_id': 'wo-2', 'model': 'veronica-stub-v1', 'message': 'ok sse', 'stream': True})
                    raw_sse = (c0 + b''.join(it0)).decode('utf-8')
                    self.assertIn('turn_end', raw_sse)
                    self.assertEqual(call_count['n'], 2)
                finally:
                    rt.close()
                # P2-2: _preview_share_service MUST be cleared unconditionally on close()
                self.assertIsNone(rt._preview_share_service)

        # 2. P2-4: Default SSE run_id MUST match between telemetry handle and emitted SSE events
        pipe, mem = _make_inmemory_pipeline()
        started_run_ids = []
        orig_start = pipe.start_run
        def _cap_start(*a, **kw):
            h = orig_start(*a, **kw)
            started_run_ids.append(h.run_id)
            return h
        pipe.start_run = _cap_start
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), telemetry_pipeline=pipe)
            try:
                rt.issue_agent_grant('t1', 'p1', 't1', {'grant_id': 'g1', 'allowed_models': ['veronica-stub-v1'], 'budget_token_limit': 2000})
                sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 's-runid', 'grant_id': 'g1'})
                c0, it0 = rt.open_agent_session_turn_stream('t1', 'p1', 't1', sess['session_id'], {'work_order_id': 'wo-rid', 'model': 'veronica-stub-v1', 'message': 'check run_id', 'stream': True})
                raw_rid = (c0 + b''.join(it0)).decode('utf-8')
                self.assertEqual(len(started_run_ids), 1)
                self.assertIn(started_run_ids[0], raw_rid)
            finally:
                rt.close()

        # 3. P2-5: Separate usage event before completed(usage=None) populates span usage AND TTFE ignores internal usage event!
        mem.clear()
        h2 = pipe.start_run(run_id='usage-ttfe-1', tenant_id='t1')

        class _SeparateUsageAdapter:
            def stream(self, req, *, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                yield LlmStreamEvent('usage', usage=LlmUsageRecord(11, 7, 18, 'prov-a', 'model-a'), model='model-a', provider_id='prov-a')
                time.sleep(0.06)
                yield LlmStreamEvent('text_delta', text_delta='hello', model='model-a', provider_id='prov-a')
                yield LlmStreamEvent('completed', finish_reason='stop', usage=None, response_digest='sha256:' + ('9' * 64), content='hello', model='model-a', provider_id='prov-a')

        router = RoutingLlmProviderAdapter(
            tenant_id='t1',
            resolve_provider_fn=lambda t, m: {'provider_id': 'prov-a', 'provider_kind': 'stub'},
            fallback_provider=_SeparateUsageAdapter(),
        )
        router._build_adapter_from_record = lambda rec: _SeparateUsageAdapter()
        req = LlmCompletionRequest(model='model-a', messages=(LlmMessage('user', 'hi'),))
        route_u = PinnedModelRoute(
            primary=PinnedRouteTarget(provider_record={'provider_id': 'prov-a', 'provider_kind': 'stub'}, model_id='model-a', offering_id='off-a'),
        )
        with bind_telemetry_context(pipe, h2), router.pin_route(route_u):
            list(router.stream(req))
        gen_u = next(s for s in mem.snapshot() if s.name == 'veronica.llm.generation')
        au = dict(gen_u.attributes)
        self.assertEqual(au['gen_ai.usage.input_tokens'], 11)
        self.assertEqual(au['gen_ai.usage.output_tokens'], 7)
        self.assertEqual(au['gen_ai.usage.total_tokens'], 18)
        self.assertGreaterEqual(au['veronica.ttfe_ms'], 45)

    def test_exploding_pipeline_enabled_never_blocks_serial_or_parallel_tool_execution(self) -> None:
        """Regression for P1-06: exploding pipeline.enabled must never prevent business tool execution."""
        from veronica.agent_tool_loop import _execute_tool
        from veronica.adapters.llm_provider_boundary import LlmToolCall
        from veronica.telemetry.context import bind_telemetry_context

        class _ExplodingEnabledPipeline:
            @property
            def enabled(self) -> bool:
                raise RuntimeError('custom-pipeline-enabled-boom')

        called: List[str] = []
        ok_pipe, _ = _make_inmemory_pipeline()
        fake_h = ok_pipe.start_run(run_id='r-explode', tenant_id='t1', surface='session_sync')
        tc = LlmToolCall(call_id='c-1', name='echo_tool', arguments_json='{"x": 1}')

        def _exec(name: str, args: dict) -> dict:
            called.append(name)
            return {'ok': True, 'echo': args}

        with bind_telemetry_context(_ExplodingEnabledPipeline(), fake_h):
            out = _execute_tool(_exec, tc, {'x': 1}, 'turn-1', 'exec-1')
        self.assertEqual(out['ok'], True)
        self.assertEqual(called, ['echo_tool'])

        # P1-A regression: when telemetry is disabled/absent and business executor raises, it MUST execute strictly ONCE.
        fail_calls: List[str] = []

        def _raising_exec(name: str, args: dict) -> dict:
            fail_calls.append(name)
            raise RuntimeError('business-tool-error-once')

        with self.assertRaisesRegex(RuntimeError, 'business-tool-error-once'):
            _execute_tool(_raising_exec, tc, {'x': 1}, 'turn-2', 'exec-2')
        self.assertEqual(fail_calls, ['echo_tool'], msg='Business tool exception must never trigger duplicate execution')

        fail_calls.clear()
        with bind_telemetry_context(_ExplodingEnabledPipeline(), fake_h):
            with self.assertRaisesRegex(RuntimeError, 'business-tool-error-once'):
                _execute_tool(_raising_exec, tc, {'x': 1}, 'turn-3', 'exec-3')
        self.assertEqual(fail_calls, ['echo_tool'])

    def test_sync_entrypoints_root_traces_tokens_outcomes_and_config_error_metrics(self) -> None:
        """Regressions for P2-02, P2-09, P2-10, and P2-11."""
        pipe, mem = _make_inmemory_pipeline(known_safe_models=frozenset(('veronica-stub-v1',)))
        with TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), telemetry_pipeline=pipe)
            try:
                rt.issue_agent_grant('t1', 'p1', 't1', {
                    'grant_id': 'g-sync',
                    'allowed_models': ['veronica-stub-v1'],
                    'budget_token_limit': 8000,
                })

                # 1. Direct agent turn sync -> root trace + tokens > 0
                mem.clear()
                res_turn = rt.execute_agent_turn('t1', 'p1', 't1', {
                    'grant_id': 'g-sync',
                    'work_order_id': 'wo-direct',
                    'model': 'veronica-stub-v1',
                    'messages': [{'role': 'user', 'content': 'direct sync hello'}],
                })
                self.assertIn('turn_id', res_turn)
                roots_direct = [s for s in mem.snapshot() if s.name == 'veronica.agent.run']
                self.assertEqual(len(roots_direct), 1)
                attrs_direct = dict(roots_direct[0].attributes)
                self.assertEqual(attrs_direct.get('veronica.surface'), 'agent_turn_sync')
                self.assertGreater(attrs_direct.get('veronica.harvest.total_tokens', 0), 0)

                # 2. OpenAI Chat Completions sync -> root trace
                mem.clear()
                res_chat = rt.execute_openai_chat_completions('t1', 'p1', 't1', {
                    'model': 'veronica-stub-v1',
                    'messages': [{'role': 'user', 'content': 'openai chat sync'}],
                    'stream': False,
                }, headers={'X-Veronica-Grant-Id': 'g-sync', 'X-Veronica-Work-Order-Id': 'wo-chat'})
                self.assertIn('choices', res_chat)
                roots_chat = [s for s in mem.snapshot() if s.name == 'veronica.agent.run']
                self.assertEqual(len(roots_chat), 1)
                self.assertEqual(dict(roots_chat[0].attributes).get('veronica.surface'), 'openai_chat_sync')

                # 3. OpenAI Responses sync -> root trace
                mem.clear()
                res_resp = rt.execute_openai_responses('t1', 'p1', 't1', {
                    'model': 'veronica-stub-v1',
                    'input': 'openai responses sync',
                    'stream': False,
                }, headers={'X-Veronica-Grant-Id': 'g-sync', 'X-Veronica-Work-Order-Id': 'wo-resp'})
                self.assertIn('output', res_resp)
                roots_resp = [s for s in mem.snapshot() if s.name == 'veronica.agent.run']
                self.assertEqual(len(roots_resp), 1)
                self.assertEqual(dict(roots_resp[0].attributes).get('veronica.surface'), 'openai_responses_sync')

                # 4. Sync session turn without tool loop -> fallback token extraction > 0
                mem.clear()
                sess = rt.create_agent_session('t1', 'p1', 't1', {'session_id': 's-notool', 'grant_id': 'g-sync'})
                res_s = rt.execute_agent_session_turn('t1', 'p1', 't1', sess['session_id'], {
                    'work_order_id': 'wo-s-notool',
                    'model': 'veronica-stub-v1',
                    'message': 'no-tool session turn',
                })
                self.assertEqual(res_s['status'], 'completed')
                roots_sess = [s for s in mem.snapshot() if s.name == 'veronica.agent.run']
                self.assertEqual(len(roots_sess), 1)
                self.assertGreater(dict(roots_sess[0].attributes).get('veronica.harvest.total_tokens', 0), 0)

                # 5. Outcome normalization consistency (P2-10)
                self.assertEqual(rt._normalize_telemetry_outcome('waiting_for_clarification'), 'needs_clarification')
                self.assertEqual(rt._classify_telemetry_outcome('needs_clarification'), ('ok', 'DEFAULT'))
                self.assertEqual(rt._classify_telemetry_outcome('partial'), ('error', 'ERROR'))
                self.assertEqual(rt._classify_telemetry_outcome('cancelled'), ('error', 'WARNING'))
            finally:
                rt.close()

        # 6. P2-02: Misconfigured telemetry env starts fail-open AND surfaces config_valid=0 + config_errors_total=1 on /metrics.
        from veronica.tenant_runtime import _MultiTenantMetrics, render_prometheus_metrics
        bad_env = {
            'VERONICA_OTLP_EXPORT_ENABLED': 'true',
            'VERONICA_OTLP_ENDPOINT': '',
        }
        with mock.patch.dict(os.environ, bad_env, clear=True):
            with TemporaryDirectory() as td_bad:
                rt_bad = MultiTenantPlatformRuntime(Path(td_bad))
                try:
                    snap = _MultiTenantMetrics().snapshot(rt_bad, hmac_required=False)
                    prom = render_prometheus_metrics(snap)
                    self.assertIn('veronica_telemetry_enabled 0', prom)
                    self.assertIn('veronica_telemetry_config_valid 0', prom)
                    self.assertIn('veronica_telemetry_config_errors_total 1', prom)
                    self.assertIn('veronica_telemetry_authorizer_configured 0', prom)
                    self.assertIn('veronica_telemetry_export_auth_errors_total 0', prom)
                    self.assertIn('veronica_telemetry_dropped_auth_revoked_total 0', prom)
                finally:
                    rt_bad.close()

    def test_wave1_3_fail_open_fault_injection_dedup_verifier_and_streaming_cache(self) -> None:
        """E2E tests for P1-3 fault injection, P2-12 dedup, verifier attrs, streaming cache, and ingress/harvest."""
        from veronica.agent_tool_loop import (
            _record_tool_pre_exec_failure_telemetry,
            _record_tool_serialization_failure_telemetry,
            _record_undeclared_tool_guard_telemetry,
        )

        # 1. P1-3: Telemetry attr extraction / scope enter / scope exit / simultaneous business+telemetry failures
        pipe, mem = _make_inmemory_pipeline(profile='dev_whitebox')
        h = pipe.start_run(run_id='fault-1', tenant_id='t1', surface='session_sync')
        exec_calls: list[str] = []

        class _ExplodingStr:
            def __str__(self) -> str:
                raise RuntimeError('str-exploded')

        def _bad_str_exec(name: str, args: dict) -> dict:
            exec_calls.append(name)
            return {'ok': False, 'error': _ExplodingStr()}

        _bad_str_exec.classify_tool_source = lambda _n: (_ for _ in ()).throw(RuntimeError('classify-exploded'))  # type: ignore[attr-defined]
        tc = LlmToolCall('c-fault', 'sandbox_verify_artifact', '{}')
        with bind_telemetry_context(pipe, h):
            res_f = _execute_tool(_bad_str_exec, tc, {}, 'turn-1', 'exec-1', parallel_batch_size=3)
        self.assertFalse(res_f['ok'])
        self.assertEqual(exec_calls, ['sandbox_verify_artifact'])

        # Simultaneous business exception + exploding span_scope enter/exit -> business exception preserved, single call
        exec_calls.clear()

        class _BrokenScopePipe:
            enabled = True

            def span_scope(self, *args, **kwargs):
                raise RuntimeError('scope-enter-boom')

        def _biz_raise_exec(name: str, args: dict) -> dict:
            exec_calls.append(name)
            raise ValueError('real-business-error')

        with bind_telemetry_context(_BrokenScopePipe(), h):
            with self.assertRaisesRegex(ValueError, 'real-business-error'):
                _execute_tool(_biz_raise_exec, tc, {}, 'turn-2', 'exec-2')
        self.assertEqual(exec_calls, ['sandbox_verify_artifact'])

        # Post-execution str(tool_name) explosion MUST NOT overwrite a successful tool or subagent tool result!
        from veronica.delegation import _invoke_subagent_readonly_tool

        post_exec_calls: list[int] = []

        class _PostExecExplodingName(str):
            def __str__(self) -> str:
                if post_exec_calls:
                    raise RuntimeError('post-exec-str-exploded')
                return super().__str__()

        tc_boom_name = LlmToolCall('c-name-boom', _PostExecExplodingName('sandbox_grep'), '{}')

        def _ok_once(name: str, args: dict) -> dict:
            post_exec_calls.append(1)
            return {'ok': True}

        with bind_telemetry_context(pipe, h):
            post_exec_calls.clear()
            self.assertEqual(_execute_tool(_ok_once, tc_boom_name, {}, 'turn-3', 'exec-3'), {'ok': True})
            self.assertEqual(len(post_exec_calls), 1)
            post_exec_calls.clear()
            self.assertEqual(_invoke_subagent_readonly_tool(_ok_once, tc_boom_name.name, {}), {'ok': True})
            self.assertEqual(len(post_exec_calls), 1)

        # 2. P2-12 mutual exclusion: {"ok": False, "v": NaN} -> 1 failure; {"ok": True, "v": NaN} -> 1 proj failure
        mem.clear()
        with bind_telemetry_context(pipe, h):
            _execute_tool(lambda n, a: {'ok': False, 'v': float('nan')}, LlmToolCall('c1', 'sandbox_exec', '{}'), {}, 't', 'e')
            _record_tool_serialization_failure_telemetry('sandbox_exec', {'ok': False, 'v': float('nan')})
        err_spans_false = [s for s in mem.snapshot() if s.anomaly_code == 'TOOL_EXEC_FAILED']
        self.assertEqual(len(err_spans_false), 1)
        self.assertEqual(err_spans_false[0].name, 'veronica.tool.exec')

        mem.clear()
        with bind_telemetry_context(pipe, h):
            _execute_tool(lambda n, a: {'ok': True, 'v': float('nan')}, LlmToolCall('c2', 'sandbox_exec', '{}'), {}, 't', 'e')
            _record_tool_serialization_failure_telemetry('sandbox_exec', {'ok': True, 'v': float('nan')})
        err_spans_true = [s for s in mem.snapshot() if s.anomaly_code == 'TOOL_EXEC_FAILED']
        self.assertEqual(len(err_spans_true), 1)
        self.assertEqual(err_spans_true[0].name, 'veronica.tool.projection')

        # Non-dict return covered inside veronica.tool.exec; pre-exec & undeclared events
        mem.clear()
        with bind_telemetry_context(pipe, h):
            _execute_tool(lambda n, a: 'not-a-dict', LlmToolCall('c3', 'sandbox_exec', '{}'), {}, 't', 'e')
            _record_tool_pre_exec_failure_telemetry('sandbox_grep', PermissionError('agent-turn-cancelled'), parallel_batch_size=2)
            _record_undeclared_tool_guard_telemetry('rogue_tool')
        snaps_m = mem.snapshot()
        self.assertEqual(len([s for s in snaps_m if s.name == 'veronica.tool.exec' and s.status_code == 'error']), 2)
        guard_sp = next(s for s in snaps_m if s.name == 'veronica.loop.guard')
        self.assertEqual(dict(guard_sp.attributes).get('veronica.guard.reason'), 'tool_not_declared')

        # 3. Verifier statuses (`failed`, `skipped`, `unsupported`) + parallel_batch_size + MCP binding source
        mem.clear()
        ver_calls: list[dict] = []

        def _ver_exec(name: str, args: dict) -> dict:
            ver_calls.append(dict(args))
            if args.get('case') == 'failed':
                return {'ok': True, 'verification_status': 'failed', 'blocking_defect_count': 2, 'warning_defect_count': 1}
            return {'ok': True, 'verification_status': 'skipped', 'blocking_defect_count': 0, 'warning_defect_count': 0}

        _ver_exec.classify_tool_source = lambda n: ('external_mcp', 'srv-docs', 'lookup') if n == 'mcp__srv-docs__lookup' else ('builtin', '', '')  # type: ignore[attr-defined]
        with bind_telemetry_context(pipe, h):
            _execute_tool(_ver_exec, LlmToolCall('v1', 'sandbox_verify_artifact', '{}'), {'case': 'failed'}, 't', 'e', parallel_batch_size=4)
            _execute_tool(_ver_exec, LlmToolCall('v2', 'sandbox_verify_artifact', '{}'), {'case': 'skipped'}, 't', 'e')
            _execute_tool(_ver_exec, LlmToolCall('m1', 'mcp__srv-docs__lookup', '{}'), {}, 't', 'e')
        ver_spans = [s for s in mem.snapshot() if s.name == 'veronica.tool.exec']
        self.assertEqual(len(ver_spans), 3)
        self.assertEqual(ver_spans[0].level, 'WARNING')
        self.assertEqual(ver_spans[0].anomaly_code, 'VERIFICATION_BLOCKING_DEFECTS')
        v0 = dict(ver_spans[0].attributes)
        self.assertEqual(v0['veronica.verifier.status'], 'failed')
        self.assertEqual(v0['veronica.verifier.blocking_defect_count'], 2)
        self.assertEqual(v0['veronica.parallel_batch_size'], 4)
        self.assertEqual(dict(ver_spans[1].attributes)['veronica.verifier.status'], 'skipped')
        vm = dict(ver_spans[2].attributes)
        self.assertEqual(vm['veronica.tool.source'], 'external_mcp')
        self.assertEqual(vm['veronica.mcp.server_id'], 'srv-docs')
        self.assertEqual(vm['veronica.mcp.remote_tool_name'], 'lookup')

        # 4. Streaming unpinned & pinned mid-stream error/early-close preserve cached usage & comp_ev.usage (P2-9)
        mem.clear()
        usage_mid = LlmUsageRecord(
            prompt_tokens=200, completion_tokens=30, total_tokens=230,
            provider_id='p-stream', model='gemini-2.5-flash', cached_prompt_tokens=120,
        )

        class _MidErrStreamAdapter:
            def stream(self, req, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                yield LlmStreamEvent('usage', usage=usage_mid, model='gemini-2.5-flash')
                yield LlmStreamEvent('text_delta', text_delta='partial')
                raise LlmProviderError('mid-stream-dropped')

        router = RoutingLlmProviderAdapter(
            tenant_id='t1',
            resolve_provider_fn=lambda _t, _m: {'provider_id': 'p-stream', 'provider_kind': 'gemini', 'base_url': 'https://example.invalid'},
            fallback_provider=_MidErrStreamAdapter(),  # type: ignore[arg-type]
        )
        router._build_adapter_from_record = lambda _rec, **_kw: _MidErrStreamAdapter()  # type: ignore[method-assign]
        compat_gem = ModelCompatibility(compat_id='gem', wire_protocol='gemini_generate')
        req_gem = LlmCompletionRequest(model='gemini-2.5-flash', messages=(LlmMessage('user', 'hi'),), max_tokens=64)
        with bind_telemetry_context(pipe, h):
            with self.assertRaises(LlmProviderError):
                list(router.stream(req_gem, compat=compat_gem))
            # Pinned early close (GeneratorExit) preserves usage too
            pin_route = PinnedModelRoute(primary=PinnedRouteTarget(
                offering_id='off-gem', model_id='gemini-2.5-flash',
                provider_record={'provider_id': 'p-stream', 'provider_kind': 'gemini', 'base_url': 'https://example.invalid'},
                compat=compat_gem,
            ))
            with router.pin_route(pin_route):
                g_pin = router.stream(req_gem, compat=compat_gem)
                next(g_pin)
                next(g_pin)
                g_pin.close()
        gen_spans = [s for s in mem.snapshot() if s.name == 'veronica.llm.generation']
        self.assertEqual(len(gen_spans), 2)
        for gs in gen_spans:
            ga = dict(gs.attributes)
            self.assertEqual(ga['veronica.wire_protocol'], 'gemini_generate')
            self.assertEqual(ga['gen_ai.usage.input_tokens'], 200)
            self.assertEqual(ga['gen_ai.usage.cache_read.input_tokens'], 120)
            self.assertEqual(ga['gen_ai.usage.output_tokens'], 30)

        # 5. Subagent multi-step explorer mode: nested child veronica.tool.exec + attempted/completed counts
        import sys
        source_inputs = str(Path(__file__).resolve().parents[2] / 'spec' / 'contract' / 'source_inputs')
        if source_inputs not in sys.path:
            sys.path.insert(0, source_inputs)
        from tests.integration.delegation_fixture import admitted_parent
        from veronica.delegation import delegate

        mem.clear()
        with TemporaryDirectory() as td:
            td_path = Path(td)
            authority = admitted_parent(td_path, lambda _prop: True)
            rt = MultiTenantPlatformRuntime(
                td_path / 'rt',
                telemetry_pipeline=pipe,
                delegation_parent=lambda *_a: authority,
            )
            try:
                rt.issue_agent_grant('acme', 'alice', 'acme', {'grant_id': 'g-del', 'allowed_models': ['m'], 'budget_token_limit': 20000})
                sess = rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-del', 'grant_id': 'g-del'})
                step_n = [0]

                class _ExplorerAdapter:
                    def stream(self, req, cancel_event=None, compat=DEFAULT_MODEL_COMPATIBILITY):
                        step_n[0] += 1
                        if step_n[0] == 1:
                            tc_sub = LlmToolCall('sub-c1', 'sandbox_grep', '{"pattern":"TODO"}')
                            u1 = LlmUsageRecord(prompt_tokens=40, completion_tokens=10, total_tokens=50, provider_id='prov-a', model='m')
                            yield LlmStreamEvent('usage', usage=u1, model='m', provider_id='prov-a')
                            yield LlmStreamEvent(
                                'completed', finish_reason='tool_calls', model='m', provider_id='prov-a',
                                tool_calls=(tc_sub,), usage=u1, response_digest='sha256:' + ('1' * 64),
                            )
                        else:
                            u2 = LlmUsageRecord(prompt_tokens=50, completion_tokens=12, total_tokens=62, provider_id='prov-a', model='m')
                            yield LlmStreamEvent('usage', usage=u2, model='m', provider_id='prov-a')
                            yield LlmStreamEvent(
                                'completed', finish_reason='stop', content='Subagent summary', model='m', provider_id='prov-a',
                                usage=u2, response_digest='sha256:' + ('2' * 64),
                            )

                del_route = PinnedModelRoute(primary=PinnedRouteTarget(
                    offering_id='off-del', model_id='m',
                    provider_record={'provider_id': 'prov-a', 'provider_kind': 'stub'},
                    completion_mode='sse',
                ))

                class _Disp:
                    resolved_model = 'm'
                    child_route = del_route

                def _ro_exec(name: str, args: dict) -> dict:
                    return {'ok': True, 'matches': ['a.py:1']}

                _ro_exec.classify_tool_source = lambda _n: ('builtin', '', '')  # type: ignore[attr-defined]
                from veronica.adapters.llm_wire_core import LlmToolDefinition

                ro_defs = (LlmToolDefinition(name='sandbox_grep', description='grep', parameters_json='{"type":"object"}'),)
                with rt._lease_agent_runner('acme', 'alice', 'acme') as runner:
                    orig_build = runner._provider._build_adapter_from_record
                    runner._provider._build_adapter_from_record = lambda _rec, **_kw: _ExplorerAdapter()
                    try:
                        sess_obj = runner.get_session(caller_tenant_id='acme', caller_principal_id='alice', session_id=sess['session_id'])
                        with mock.patch.object(rt, '_require_session_for_sandbox', return_value=None), \
                             bind_telemetry_context(pipe, h):
                            del_res = delegate(
                                rt, runner, sess_obj, 'wo', _Disp(),
                                {'mode': 'explorer', 'task': 'find TODOs', 'acceptance_criteria': 'list matching lines', 'max_steps': 3},
                                'turn-del-1', 'call-del-1', None, None, lambda: True,
                                readonly_tools=ro_defs, readonly_executor=_ro_exec,
                            )
                        self.assertTrue(del_res['ok'])
                    finally:
                        runner._provider._build_adapter_from_record = orig_build

                snaps_del = mem.snapshot()
                del_span = next(s for s in snaps_del if s.name == 'veronica.delegation.run')
                sub_tool = next(s for s in snaps_del if s.name == 'veronica.tool.exec')
                self.assertEqual(sub_tool.parent_span_id, del_span.span_id)
                da = dict(del_span.attributes)
                self.assertEqual(da['veronica.delegation.mode'], 'explorer')
                self.assertEqual(da['veronica.delegation.steps_used'], 2)
                self.assertEqual(da['veronica.delegation.tools_attempted_count'], 1)
                self.assertEqual(da['veronica.delegation.tools_completed_count'], 1)
                self.assertEqual(da['veronica.delegation.total_tokens'], 112)
                sta = dict(sub_tool.attributes)
                self.assertEqual(sta['veronica.tool_name'], 'sandbox_grep')
                self.assertTrue(sta['veronica.delegation.is_subagent_tool'])
                self.assertTrue(sta['veronica.tool_ok'])

                # 6. Runtime ingress (including MCP error count when tool_executor is None!) + SSE cache trio omitted on cancel
                mem.clear()
                rt.issue_agent_grant('acme', 'alice', 'acme', {'grant_id': 'g-stub', 'allowed_models': ['veronica-stub-v1'], 'budget_token_limit': 20000})
                sess_stub = rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-stub', 'grant_id': 'g-stub'})
                orig_discover = rt._mcp_client_registry.discover_tools
                rt._mcp_client_registry.discover_tools = lambda *_a, **_kw: ((), [{'server_id': 'bad-mcp', 'error': 'down'}])
                try:
                    rt.execute_agent_session_turn('acme', 'alice', 'acme', sess_stub['session_id'], {
                        'work_order_id': 'wo-mcp-err',
                        'model': 'veronica-stub-v1',
                        'message': 'hello without tools',
                        'enable_external_mcp': True,
                    })
                finally:
                    rt._mcp_client_registry.discover_tools = orig_discover
                ing_sp = next(s for s in mem.snapshot() if s.name == 'veronica.ingress.route_and_policy')
                ia = dict(ing_sp.attributes)
                self.assertTrue(ia['veronica.capability.external_mcp_enabled'])
                self.assertEqual(ia['veronica.capability.external_mcp_errors_count'], 1)
                self.assertEqual(ia['veronica.capability.external_mcp_tools_count'], 0)
                self.assertEqual(ia['veronica.memory.injected_count'], 0)
                self.assertFalse(ia['veronica.recovery.receipt_injected'])

                # SSE cancelled before agent_end MUST omit main-loop cache trio
                mem.clear()
                ev_c = threading.Event()
                ev_c.set()
                c_b, it_b = rt.open_agent_session_turn_stream(
                    'acme', 'alice', 'acme', sess_stub['session_id'],
                    {'work_order_id': 'wo-can-cache', 'model': 'veronica-stub-v1', 'message': 'cancel', 'stream': True},
                    cancel_event=ev_c,
                )
                _ = c_b + b''.join(it_b)
                root_c = next(s for s in mem.snapshot() if s.name == 'veronica.agent.run')
                rc_attrs = dict(root_c.attributes)
                self.assertNotIn('veronica.harvest.cached_prompt_tokens', rc_attrs)
                self.assertNotIn('veronica.harvest.cache_hit_ratio', rc_attrs)
                self.assertNotIn('veronica.harvest.main_loop_prompt_tokens', rc_attrs)
            finally:
                rt.close()


if __name__ == '__main__':
    unittest.main()
