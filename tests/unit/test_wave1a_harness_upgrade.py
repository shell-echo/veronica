"""Comprehensive regression tests for Wave 1A Agent Harness & Capability Protocol upgrades.

Covers:
1. Budget telemetry breakdown & preflight starvation detection.
2. Zero-secret tenant capability diagnostics endpoint & RBAC isolation.
3. Vendor-agnostic ModelCapabilityProfile resolution from offering metadata,
   Sync vs Stream wire-payload parity, temperature omission policy, sync
   reasoning capture, bounded HTTP 429 retry (non-retry on 500), and strict
   BP03R2 reasoning stripping across provider/model failover boundaries.
4. KV-Cache day-granularity runtime clock stability and smart browser-tool slimming.
5. ToolExecutionGuard long-horizon compute support (>6 steps), failure-to-success
   recovery credit, defect-reduction progress, volatile-clock rejection, and
   MAX_TOOL_LOOP_STEPS = 64 enforcement.
6. Honest Completion Gate (no fabricated 'done' plan steps), 1-shot self-verification
   nudge recovery, unrepaired artifact rejection, blocked/clarification terminal outcomes.
"""

from __future__ import annotations

import base64
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shlex
import tempfile
import threading
import unittest
from typing import Any, Callable, Dict, List, Optional, Tuple

from veronica.adapters.llm_provider_boundary import (
    DEFAULT_MODEL_COMPATIBILITY,
    LlmCompletionRequest,
    LlmCompletionResponse,
    LlmMessage,
    LlmProviderError,
    LlmToolCall,
    LlmUsageRecord,
    ModelCapabilityProfile,
    ModelCompatibility,
    OpenAICompatibleHttpAdapter,
    PinnedModelRoute,
    PinnedRouteTarget,
    RoutingLlmProviderAdapter,
    _build_normalized_response,
    build_chat_completion_wire_payload,
    model_compatibility_from_offering,
)
from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter
from veronica.agent_tool_loop import evaluate_completion_gate
from veronica.agent_turn_fencing import MAX_TOOL_LOOP_STEPS
from veronica.adapters.sandbox_file_worker import operate
from veronica.tenant_http_router import DEFAULT_TENANT_HTTP_ROUTER
from veronica.tenant_runtime import MultiTenantPlatformRuntime
from veronica.tool_execution_guard import ToolExecutionGuard


class _LocalMockHttpServer:
    """Thread-backed loopback HTTP server capturing exact wire JSON bodies."""

    def __init__(self, handler_fn: Callable[[str, dict, dict], Tuple[int, dict, bytes]]) -> None:
        self._handler_fn = handler_fn
        self.received_bodies: List[dict] = []
        self.received_paths: List[str] = []
        self._server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.port = 0

    def __enter__(self) -> '_LocalMockHttpServer':
        parent = self

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get('Content-Length', '0'))
                raw = self.rfile.read(length)
                body = json.loads(raw.decode('utf-8')) if raw else {}
                parent.received_paths.append(self.path)
                parent.received_bodies.append(body)
                status, headers, resp_bytes = parent._handler_fn(self.path, dict(self.headers.items()), body)
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header('Content-Length', str(len(resp_bytes)))
                self.end_headers()
                if resp_bytes:
                    self.wfile.write(resp_bytes)

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return

        self._server = HTTPServer(('127.0.0.1', 0), _Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=2.0)


def _make_fake_sandbox(sb_root: Path, *, capabilities: Optional[List[dict]] = None) -> ShellEchoSandboxAdapter:
    (sb_root / 'workspace').mkdir(parents=True, exist_ok=True)
    (sb_root / 'outputs').mkdir(parents=True, exist_ok=True)
    sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')

    def fake_exec(ws_id: str, command: str, **kw: Any) -> dict:
        tokens = shlex.split(command)
        if len(tokens) >= 4 and tokens[0] == 'python3' and tokens[1] in ('-c', '-B'):
            try:
                req = json.loads(base64.b64decode(tokens[-1]))
                if isinstance(req, dict) and 'operation' in req:
                    return {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, sb_root)), 'stderr': ''}}
            except Exception:
                pass
        if 'write-deliverable' in command:
            (sb_root / 'outputs' / 'report.md').write_text('# Verified Report\n\nTotals reconciled: 42.\n', encoding='utf-8')
            return {'result': {'exit_code': 0, 'stdout': 'wrote report.md\n', 'stderr': ''}}
        return {'result': {'exit_code': 0, 'stdout': f'ran: {command}\n', 'stderr': ''}}

    def fake_list_files(ws_id: str, *, path: str = '/mnt/user-data/workspace') -> dict:
        rel = path.replace('/mnt/user-data/', '').strip('/')
        target = sb_root / rel
        entries = []
        if target.is_dir():
            for p in sorted(target.iterdir()):
                entries.append({
                    'name': p.name,
                    'path': f'/mnt/user-data/{rel}/{p.name}',
                    'is_dir': p.is_dir(),
                    'size': p.stat().st_size if p.is_file() else 0,
                })
        return {'path': path, 'exists': target.exists(), 'is_dir': target.is_dir(), 'entries': entries, 'truncated': False}

    sb.exec_in_workspace = fake_exec  # type: ignore[method-assign]
    sb.list_workspace_files = fake_list_files  # type: ignore[method-assign]
    eff_caps = list(capabilities) if capabilities is not None else [{'id': 'coding', 'status': 'ready'}]
    sb.list_capabilities = lambda: list(eff_caps)  # type: ignore[method-assign]
    return sb


class TestModelCapabilityProtocolAndWireParity(unittest.TestCase):
    def test_offering_metadata_builds_vendor_agnostic_capability_profile(self) -> None:
        offering = {
            'offering_id': 'off-custom-reasoning',
            'model_id': 'custom-vendor-model-x',
            'input_modalities': ['text', 'image'],
            'allow_tool_calls': True,
            'metadata': {
                'capabilities': {
                    'compat_id': 'secret-free-text-should-never-project',
                    'wire_protocol': 'openai_chat',
                    'capture_reasoning': True,
                    'reasoning_replay': 'required_for_tool_continuation',
                    'expose_reasoning_to_client': False,
                    'max_output_tokens': 32768,
                    'temperature_policy': 'omitted',
                    'supports_reasoning_effort': True,
                    'supports_parallel_tool_calls': True,
                    'prompt_cache_mode': 'cache_key',
                    'connect_timeout_seconds': 15.0,
                    'first_byte_timeout_seconds': 120.0,
                    'chunk_idle_timeout_seconds': 60.0,
                    'total_stream_timeout_seconds': 600.0,
                }
            },
        }
        profile = model_compatibility_from_offering(offering)
        self.assertIsInstance(profile, ModelCapabilityProfile)
        # Server-derived compat_id MUST NOT project arbitrary untrusted metadata text.
        self.assertEqual(profile.compat_id, 'offering:off-custom-reasoning')
        self.assertNotIn('secret-free-text', profile.to_public_dict()['compat_id'])
        self.assertTrue(profile.capture_reasoning)
        self.assertEqual(profile.reasoning_replay, 'required_for_tool_continuation')
        self.assertFalse(profile.expose_reasoning_to_client)
        self.assertEqual(profile.temperature_policy, 'omitted')
        self.assertTrue(profile.supports_reasoning_effort)
        self.assertTrue(profile.supports_image_input)
        self.assertTrue(profile.supports_tools)
        self.assertEqual(profile.prompt_cache_mode, 'cache_key')
        self.assertEqual(profile.first_byte_timeout_seconds, 120.0)
        pub = profile.to_public_dict()
        self.assertEqual(pub['temperature_policy'], 'omitted')
        self.assertEqual(pub['max_output_tokens'], 32768)

    def test_sync_and_stream_wire_payload_parity_and_temperature_omission(self) -> None:
        compat = ModelCompatibility(
            compat_id='reasoner-omitted-temp',
            capture_reasoning=True,
            reasoning_replay='required_for_tool_continuation',
            expose_reasoning_to_client=False,
            temperature_policy='omitted',
            supports_reasoning_effort=True,
            prompt_cache_mode='cache_key',
        )
        req = LlmCompletionRequest(
            model='custom-reasoner',
            messages=(
                LlmMessage(role='user', content='Solve 17 * 23'),
                LlmMessage(
                    role='assistant',
                    content='',
                    reasoning_content='17 * 20 = 340, 17 * 3 = 51',
                    tool_calls=(LlmToolCall(call_id='call-1', name='calc', arguments_json='{"x":17,"y":23}'),),
                ),
                LlmMessage(role='tool', tool_call_id='call-1', content='{"result":391}'),
            ),
            max_tokens=1024,
            temperature=0.0,
            reasoning_effort='high',
            prompt_cache_key='sess-cache-1',
        )
        sync_payload = build_chat_completion_wire_payload(req, provider_id='p1', compat=compat, stream=False)
        stream_payload = build_chat_completion_wire_payload(req, provider_id='p1', compat=compat, stream=True)

        # Temperature MUST be omitted for both sync and stream when temperature_policy == 'omitted'.
        self.assertNotIn('temperature', sync_payload)
        self.assertNotIn('temperature', stream_payload)
        self.assertEqual(sync_payload['reasoning_effort'], 'high')
        self.assertEqual(stream_payload['reasoning_effort'], 'high')
        self.assertEqual(sync_payload['prompt_cache_key'], 'sess-cache-1')
        self.assertEqual(stream_payload['prompt_cache_key'], 'sess-cache-1')
        # Same-turn reasoning_content MUST be replayed identically in both sync and stream.
        self.assertEqual(sync_payload['messages'][1]['reasoning_content'], '17 * 20 = 340, 17 * 3 = 51')
        self.assertEqual(stream_payload['messages'][1]['reasoning_content'], '17 * 20 = 340, 17 * 3 = 51')

        # When temperature=None with temperature_policy='optional', temperature is also omitted.
        req_none_temp = LlmCompletionRequest(
            model='std-model',
            messages=(LlmMessage(role='user', content='hi'),),
            max_tokens=256,
            temperature=None,
            reasoning_effort='high',
            prompt_cache_key='sess-cache-1',
        )
        std_payload = build_chat_completion_wire_payload(
            req_none_temp, provider_id='p1', compat=DEFAULT_MODEL_COMPATIBILITY, stream=False
        )
        self.assertNotIn('temperature', std_payload)
        self.assertNotIn('reasoning_effort', std_payload)
        self.assertNotIn('prompt_cache_key', std_payload)

    def test_sync_captures_reasoning_and_429_bounded_retry_without_retrying_500(self) -> None:
        attempts = {'count': 0}

        def _handler_429_then_ok(path: str, headers: dict, body: dict) -> Tuple[int, dict, bytes]:
            attempts['count'] += 1
            if attempts['count'] == 1:
                return 429, {'Content-Type': 'application/json', 'Retry-After': '0.05'}, b'{"error":"slow_down"}'
            resp = {
                'id': 'cmpl-1',
                'model': body['model'],
                'choices': [{
                    'index': 0,
                    'finish_reason': 'stop',
                    'message': {
                        'role': 'assistant',
                        'content': '391',
                        'reasoning_content': 'internal chain of thought',
                    },
                }],
                'usage': {'prompt_tokens': 12, 'completion_tokens': 5, 'total_tokens': 17},
            }
            return 200, {'Content-Type': 'application/json'}, json.dumps(resp).encode('utf-8')

        compat = ModelCompatibility(
            compat_id='sync-reasoning-cap',
            capture_reasoning=True,
            reasoning_replay='required_for_tool_continuation',
            expose_reasoning_to_client=False,
            temperature_policy='omitted',
        )
        with _LocalMockHttpServer(_handler_429_then_ok) as srv:
            adapter = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv.port}/v1',
                api_key='sk-test-secret-never-leak',
                provider_id='loopback-reasoner',
            )
            req = LlmCompletionRequest(
                model='reasoner-v1',
                messages=(LlmMessage(role='user', content='compute'),),
                max_tokens=256,
                temperature=0.0,
            )
            res = adapter.complete(req, compat=compat)
            self.assertEqual(attempts['count'], 2)
            self.assertEqual(res.content, '391')
            self.assertEqual(res.reasoning_content, 'internal chain of thought')
            # Public serialization MUST NOT expose reasoning by default (BP03R2).
            self.assertNotIn('reasoning_content', res.to_dict())
            self.assertNotIn('temperature', srv.received_bodies[0])

        # HTTP 500 MUST NEVER be retried (preserves BP03R1 non-retry on ambiguous server failures).
        attempts_500 = {'count': 0}

        def _handler_500(path: str, headers: dict, body: dict) -> Tuple[int, dict, bytes]:
            attempts_500['count'] += 1
            return 500, {'Content-Type': 'application/json'}, b'{"error":"internal_error"}'

        with _LocalMockHttpServer(_handler_500) as srv500:
            adapter500 = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{srv500.port}/v1',
                api_key='sk-test-secret-500',
            )
            req500 = LlmCompletionRequest(
                model='std-model',
                messages=(LlmMessage(role='user', content='hi'),),
                max_tokens=64,
            )
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-http-error:500'):
                adapter500.complete(req500)
            self.assertEqual(attempts_500['count'], 1)

    def test_stream_chunk_idle_timeout_applies_only_after_first_chunk(self) -> None:
        from unittest import mock
        import veronica.adapters.llm_provider_boundary as boundary

        adapter = OpenAICompatibleHttpAdapter(
            base_url='https://example.org/v1',
            api_key='sk-dummy',
            egress_client=mock.Mock(),
        )
        req = LlmCompletionRequest(
            model='m-stream',
            messages=(LlmMessage(role='user', content='hi'),),
            max_tokens=128,
        )
        compat = ModelCompatibility(
            first_byte_timeout_seconds=10.0,
            chunk_idle_timeout_seconds=2.0,
            total_stream_timeout_seconds=30.0,
        )

        # Case 1: First chunk arrives at t=3s (> chunk_idle=2s, < first_byte=10s), second at t=4s -> MUST succeed!
        clock = [0.0]

        def _body_ok():
            clock[0] = 3.0
            yield (
                b'data: {"id":"c1","model":"m-stream","choices":[{"index":0,"delta":{"content":"ok"},"finish_reason":"stop"}],'
                b'"usage":{"prompt_tokens":4,"completion_tokens":1,"total_tokens":5}}\n\n'
            )
            clock[0] = 4.0
            yield b'data: [DONE]\n\n'

        with (
            mock.patch.object(adapter, '_open_streaming_connection', return_value=(_body_ok(), mock.Mock())),
            mock.patch.object(boundary.time, 'monotonic', side_effect=lambda: clock[0]),
        ):
            evs = list(adapter.stream(req, compat=compat))
        self.assertTrue(any(ev.event_type == 'completed' and ev.content == 'ok' for ev in evs))

        # Case 2: First chunk at t=3s, second chunk at t=6s (gap=3s > chunk_idle=2s) -> MUST raise chunk-idle-timeout!
        clock2 = [0.0]

        def _body_idle_fail():
            clock2[0] = 3.0
            yield b'data: {"id":"c2","model":"m-stream","choices":[{"index":0,"delta":{"content":"a"},"finish_reason":null}]}\n\n'
            clock2[0] = 6.0
            yield b'data: [DONE]\n\n'

        with (
            mock.patch.object(adapter, '_open_streaming_connection', return_value=(_body_idle_fail(), mock.Mock())),
            mock.patch.object(boundary.time, 'monotonic', side_effect=lambda: clock2[0]),
        ):
            with self.assertRaisesRegex(LlmProviderError, 'llm-provider-stream-chunk-idle-timeout'):
                list(adapter.stream(req, compat=compat))

    def test_cross_provider_failover_strips_reasoning_bidirectionally_and_forbids_ambiguous_failover(self) -> None:
        import socket

        # Guaranteed-closed loopback port simulates pre-inference connect refusal (zero upstream billing).
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s_closed:
            s_closed.bind(('127.0.0.1', 0))
            closed_port = s_closed.getsockname()[1]

        def _primary_503(path: str, headers: dict, body: dict) -> Tuple[int, dict, bytes]:
            return 503, {'Content-Type': 'application/json'}, b'{"error":"unavailable"}'

        def _primary_ok(path: str, headers: dict, body: dict) -> Tuple[int, dict, bytes]:
            resp = {
                'id': 'cmpl-pri-ok',
                'model': body['model'],
                'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': 'primary-ok'}}],
                'usage': {'prompt_tokens': 10, 'completion_tokens': 4, 'total_tokens': 14},
            }
            return 200, {'Content-Type': 'application/json'}, json.dumps(resp).encode('utf-8')

        def _fallback_ok(path: str, headers: dict, body: dict) -> Tuple[int, dict, bytes]:
            if body.get('stream'):
                sse = (
                    b'data: {"id":"c-s1","model":"chat-b","choices":[{"index":0,"delta":{"reasoning_content":"FALLBACK-SECRET-COT"},"finish_reason":null}]}\n\n'
                    b'data: {"id":"c-s1","model":"chat-b","choices":[{"index":0,"delta":{"content":"fallback-stream-ok"},"finish_reason":"stop"}],'
                    b'"usage":{"prompt_tokens":10,"completion_tokens":4,"total_tokens":14}}\n\n'
                    b'data: [DONE]\n\n'
                )
                return 200, {'Content-Type': 'text/event-stream'}, sse
            resp = {
                'id': 'cmpl-fb',
                'model': body['model'],
                'choices': [{'index': 0, 'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': 'fallback-ok'}}],
                'usage': {'prompt_tokens': 10, 'completion_tokens': 4, 'total_tokens': 14},
            }
            return 200, {'Content-Type': 'application/json'}, json.dumps(resp).encode('utf-8')

        primary_compat = ModelCompatibility(
            compat_id='primary-reasoner',
            capture_reasoning=True,
            reasoning_replay='required_for_tool_continuation',
            expose_reasoning_to_client=True,
            temperature_policy='omitted',
        )
        fb_compat = ModelCompatibility(
            compat_id='fallback-standard',
            capture_reasoning=True,
            reasoning_replay='disabled',
            expose_reasoning_to_client=False,
            temperature_policy='optional',
        )

        class _UnusedFallback:
            def provider_name(self) -> str:
                return 'unused'

            def complete(self, req: LlmCompletionRequest) -> LlmCompletionResponse:
                raise AssertionError('should not hit fallback_provider')

        router = RoutingLlmProviderAdapter(
            tenant_id='acme',
            resolve_provider_fn=lambda tid, mid: None,
            fallback_provider=_UnusedFallback(),  # type: ignore[arg-type]
        )

        # 1. Pre-inference connect refusal fails over safely, strips primary reasoning, applies fallback compat,
        #    AND suppresses fallback thinking_delta on stream even when primary had expose_reasoning_to_client=True!
        with _LocalMockHttpServer(_fallback_ok) as fb_srv:
            dead_primary = PinnedRouteTarget(
                provider_record={
                    'provider_id': 'prov-primary',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{closed_port}/v1',
                    'timeout_seconds': 5.0,
                },
                model_id='reasoner-a',
                offering_id='off-primary',
                compat=primary_compat,
            )
            fb_target = PinnedRouteTarget(
                provider_record={
                    'provider_id': 'prov-fallback',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{fb_srv.port}/v1',
                    'timeout_seconds': 5.0,
                },
                model_id='chat-b',
                offering_id='off-fallback',
                compat=fb_compat,
            )
            route = PinnedModelRoute(primary=dead_primary, fallbacks=(fb_target,))
            req = LlmCompletionRequest(
                model='reasoner-a',
                messages=(
                    LlmMessage(role='user', content='question'),
                    LlmMessage(
                        role='assistant',
                        content='',
                        reasoning_content='SENSITIVE-PRIMARY-COT',
                        reasoning_provider_id='prov-primary',
                        reasoning_model_id='reasoner-a',
                        tool_calls=(LlmToolCall(call_id='c1', name='lookup', arguments_json='{}'),),
                    ),
                    LlmMessage(role='tool', tool_call_id='c1', content='{"ok":true}'),
                ),
                max_tokens=256,
                temperature=0.2,
            )
            with router.pin_route(route):
                res = router.complete(req, compat=primary_compat)
                receipt = router.last_execution_receipt()
                stream_evs = list(router.stream(req, compat=primary_compat))

            self.assertEqual(res.content, 'fallback-ok')
            self.assertIsNotNone(receipt)
            self.assertTrue(receipt['failover_used'])
            self.assertEqual(receipt['executed_provider_id'], 'prov-fallback')
            self.assertEqual(receipt['executed_model_id'], 'chat-b')
            self.assertEqual(fb_srv.received_bodies[0]['model'], 'chat-b')
            self.assertAlmostEqual(fb_srv.received_bodies[0]['temperature'], 0.2)
            self.assertNotIn('reasoning_content', fb_srv.received_bodies[0]['messages'][1])
            # Fallback expose_reasoning_to_client=False MUST suppress thinking_delta even though primary allowed exposure!
            self.assertFalse(any(ev.event_type == 'thinking_delta' for ev in stream_evs))
            completed_ev = next(ev for ev in stream_evs if ev.event_type == 'completed')
            self.assertEqual(completed_ev.reasoning_content, 'FALLBACK-SECRET-COT')

        # 2. Reverse BP03R2 isolation: reasoning produced by fallback MUST be stripped when next step hits primary!
        with _LocalMockHttpServer(_primary_ok) as pri_ok_srv:
            live_primary = PinnedRouteTarget(
                provider_record={
                    'provider_id': 'prov-primary',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{pri_ok_srv.port}/v1',
                    'timeout_seconds': 5.0,
                },
                model_id='reasoner-a',
                offering_id='off-primary',
                compat=primary_compat,
            )
            req_reverse = LlmCompletionRequest(
                model='reasoner-a',
                messages=(
                    LlmMessage(role='user', content='next step'),
                    LlmMessage(
                        role='assistant',
                        content='',
                        reasoning_content='FALLBACK-SECRET-COT',
                        reasoning_provider_id='prov-fallback',
                        reasoning_model_id='chat-b',
                        tool_calls=(LlmToolCall(call_id='c2', name='lookup', arguments_json='{}'),),
                    ),
                    LlmMessage(role='tool', tool_call_id='c2', content='{"ok":true}'),
                ),
                max_tokens=128,
            )
            with router.pin_route(PinnedModelRoute(primary=live_primary)):
                res_rev = router.complete(req_reverse, compat=primary_compat)
            self.assertEqual(res_rev.content, 'primary-ok')
            self.assertNotIn('reasoning_content', pri_ok_srv.received_bodies[0]['messages'][1])

            # 2b. Restored untagged reasoning (unknown provenance) MUST be stripped even on primary!
            req_untagged = LlmCompletionRequest(
                model='reasoner-a',
                messages=(
                    LlmMessage(role='user', content='restored step'),
                    LlmMessage(
                        role='assistant',
                        content='',
                        reasoning_content='UNTAGGED-RESTORED-COT',
                        tool_calls=(LlmToolCall(call_id='c2u', name='lookup', arguments_json='{}'),),
                    ),
                    LlmMessage(role='tool', tool_call_id='c2u', content='{"ok":true}'),
                ),
                max_tokens=128,
            )
            with router.pin_route(PinnedModelRoute(primary=live_primary)):
                router.complete(req_untagged, compat=primary_compat)
            self.assertNotIn('reasoning_content', pri_ok_srv.received_bodies[1]['messages'][1])

        # 2c. Repeated fallback continuation: reasoning tagged by fallback B MUST be RETAINED when step 2 fails over to fallback B again!
        with _LocalMockHttpServer(_fallback_ok) as fb_cont_srv:
            fb_cont_compat = ModelCompatibility(
                compat_id='fallback-cont',
                capture_reasoning=True,
                reasoning_replay='required_for_tool_continuation',
                expose_reasoning_to_client=False,
                temperature_policy='optional',
            )
            dead_pri_cont = PinnedRouteTarget(
                provider_record={
                    'provider_id': 'prov-primary',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{closed_port}/v1',
                    'timeout_seconds': 5.0,
                },
                model_id='reasoner-a',
                offering_id='off-primary',
                compat=primary_compat,
            )
            fb_cont_target = PinnedRouteTarget(
                provider_record={
                    'provider_id': 'prov-fallback',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{fb_cont_srv.port}/v1',
                    'timeout_seconds': 5.0,
                },
                model_id='chat-b',
                offering_id='off-fallback',
                compat=fb_cont_compat,
            )
            req_fb_cont = LlmCompletionRequest(
                model='reasoner-a',
                messages=(
                    LlmMessage(role='user', content='continue on fallback'),
                    LlmMessage(
                        role='assistant',
                        content='',
                        reasoning_content='FALLBACK-OWN-COT',
                        reasoning_provider_id='prov-fallback',
                        reasoning_model_id='chat-b',
                        tool_calls=(LlmToolCall(call_id='c3', name='lookup', arguments_json='{}'),),
                    ),
                    LlmMessage(role='tool', tool_call_id='c3', content='{"ok":true}'),
                ),
                max_tokens=128,
            )
            with router.pin_route(PinnedModelRoute(primary=dead_pri_cont, fallbacks=(fb_cont_target,))):
                res_cont = router.complete(req_fb_cont, compat=primary_compat)
            self.assertEqual(res_cont.content, 'fallback-ok')
            self.assertEqual(fb_cont_srv.received_bodies[0]['messages'][1]['reasoning_content'], 'FALLBACK-OWN-COT')

        # 3. BP03R1 negative test: ambiguous HTTP 503 MUST NOT fail over to fallback (zero double-billing!).
        with _LocalMockHttpServer(_primary_503) as pri_503_srv, _LocalMockHttpServer(_fallback_ok) as fb_never_srv:
            t_503 = PinnedRouteTarget(
                provider_record={
                    'provider_id': 'prov-503',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{pri_503_srv.port}/v1',
                    'timeout_seconds': 5.0,
                },
                model_id='m-a',
                offering_id='off-503',
                compat=primary_compat,
            )
            t_fb = PinnedRouteTarget(
                provider_record={
                    'provider_id': 'prov-fb-never',
                    'provider_kind': 'openai_compat',
                    'base_url': f'http://127.0.0.1:{fb_never_srv.port}/v1',
                    'timeout_seconds': 5.0,
                },
                model_id='m-b',
                offering_id='off-fb-never',
                compat=fb_compat,
            )
            with router.pin_route(PinnedModelRoute(primary=t_503, fallbacks=(t_fb,))):
                with self.assertRaisesRegex(LlmProviderError, 'llm-provider-http-error:503'):
                    router.complete(
                        LlmCompletionRequest(model='m-a', messages=(LlmMessage(role='user', content='hi'),), max_tokens=64),
                        compat=primary_compat,
                    )
            self.assertEqual(len(fb_never_srv.received_bodies), 0)


class TestBudgetTelemetryDiagnosticsAndSlimming(unittest.TestCase):
    def test_budget_telemetry_and_capability_diagnostics_endpoint(self) -> None:
        class _EchoLlm:
            def provider_name(self) -> str:
                return 'echo-stub'

            def complete(self, req: LlmCompletionRequest) -> LlmCompletionResponse:
                return _build_normalized_response(
                    content='Done.',
                    finish_reason='stop',
                    model=req.model,
                    provider_id='echo-stub',
                    prompt_tokens=40,
                    completion_tokens=10,
                    total_tokens=50,
                )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Sandbox with NO enabled 'full' browser slot -> browser tools should be slimmed out
            sb = _make_fake_sandbox(
                root / 'sb',
                capabilities=[
                    {'id': 'base', 'enabled': True},
                ],
            )
            rt = MultiTenantPlatformRuntime(root / 'runtime', llm_provider=_EchoLlm(), sandbox_provider=sb)
            self.addCleanup(rt.close)

            # Starved grant (4000 total / 512 per call)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-starved',
                'principal_id': 'alice',
                'allowed_models': ['m-std'],
                'budget_token_limit': 4000,
                'max_tokens_per_call': 512,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-starved', 'grant_id': 'g-starved'})

            # Healthy grant (200000 total / 16384 per call)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-healthy',
                'principal_id': 'alice',
                'allowed_models': ['m-std'],
                'budget_token_limit': 200000,
                'max_tokens_per_call': 16384,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-healthy', 'grant_id': 'g-healthy'})

            # Route via TenantHttpRouter for starved session
            starved_res = DEFAULT_TENANT_HTTP_ROUTER.dispatch_tenant_get(
                rt,
                ('v1', 'tenants', 'acme', 'agent', 'capabilities', 'diagnostics'),
                '/v1/tenants/acme/agent/capabilities/diagnostics?session_id=s-starved',
                'acme',
                'alice',
            )
            self.assertIsNotNone(starved_res)
            self.assertEqual(starved_res.status_code, 200)
            diag_starved = starved_res.payload
            self.assertTrue(diag_starved['capabilities']['sandbox']['available'])
            self.assertFalse(diag_starved['capabilities']['sandbox']['full_browser_slot_available'])
            self.assertEqual(len(diag_starved['budget_preflight']['grants']), 1)
            self.assertTrue(diag_starved['budget_preflight']['grants'][0]['budget_starvation_risk'])
            self.assertTrue(diag_starved['budget_preflight']['grants'][0]['per_call_truncation_risk'])
            self.assertGreater(diag_starved['budget_preflight']['baseline_tool_schema_tokens'], 0)

            # Healthy session clears starvation warnings
            healthy_res = DEFAULT_TENANT_HTTP_ROUTER.dispatch_tenant_get(
                rt,
                ('v1', 'tenants', 'acme', 'agent', 'capabilities', 'diagnostics'),
                '/v1/tenants/acme/agent/capabilities/diagnostics?session_id=s-healthy',
                'acme',
                'alice',
            )
            self.assertIsNotNone(healthy_res)
            diag_healthy = healthy_res.payload
            self.assertFalse(diag_healthy['budget_preflight']['grants'][0]['budget_starvation_risk'])
            self.assertFalse(diag_healthy['budget_preflight']['grants'][0]['per_call_truncation_risk'])

            # Cross-tenant RBAC MUST reject unauthorized caller
            with self.assertRaises(PermissionError):
                DEFAULT_TENANT_HTTP_ROUTER.dispatch_tenant_get(
                    rt,
                    ('v1', 'tenants', 'acme', 'agent', 'capabilities', 'diagnostics'),
                    '/v1/tenants/acme/agent/capabilities/diagnostics',
                    'other-tenant',
                    'mallory',
                )

            # Invalid/missing session_id MUST fail closed (never silently degrade to all tenant grants)
            with self.assertRaises((KeyError, ValueError, PermissionError)):
                DEFAULT_TENANT_HTTP_ROUTER.dispatch_tenant_get(
                    rt,
                    ('v1', 'tenants', 'acme', 'agent', 'capabilities', 'diagnostics'),
                    '/v1/tenants/acme/agent/capabilities/diagnostics?session_id=nonexistent-session',
                    'acme',
                    'alice',
                )

            # Execute a sync turn and verify budget_telemetry + slimmed browser tools
            seen_tools: List[List[str]] = []
            orig_complete = rt._llm_provider.complete

            def _spy_complete(req: LlmCompletionRequest) -> LlmCompletionResponse:
                seen_tools.append([t.name for t in req.tools])
                return orig_complete(req)

            rt._llm_provider.complete = _spy_complete  # type: ignore[method-assign]
            turn = rt.execute_agent_session_turn('acme', 'alice', 'acme', 's-healthy', {
                'work_order_id': 'wo-tel-1',
                'model': 'm-std',
                'message': 'Check workspace',
                'enable_sandbox_tools': True,
                'enable_planner': True,
                'max_steps': 48,
            })
            self.assertEqual(turn['task_outcome'], 'completed')
            self.assertIn('budget_telemetry', turn)
            tel = turn['budget_telemetry']
            self.assertIn('estimated_prompt_tokens_by_source', tel)
            by_src = tel['estimated_prompt_tokens_by_source']
            for k in ('system', 'history', 'reasoning', 'tool_schemas', 'images', 'total'):
                self.assertIn(k, by_src)
            self.assertGreater(tel['effective_output_tokens_after_fencing'], 0)

            # Browser tools MUST be slimmed out since 'full' slot is not enabled
            self.assertTrue(seen_tools)
            self.assertNotIn('sandbox_browser_open', seen_tools[0])
            self.assertNotIn('sandbox_browser_snapshot', seen_tools[0])
            self.assertNotIn('sandbox_browser_action', seen_tools[0])
            self.assertIn('sandbox_exec', seen_tools[0])

            # Streaming turn_start MUST also emit budget_telemetry
            first_chunk, rest_iter = rt.open_agent_session_turn_stream('acme', 'alice', 'acme', 's-healthy', {
                'work_order_id': 'wo-tel-stream',
                'model': 'm-std',
                'message': 'Stream check',
                'enable_sandbox_tools': True,
                'max_steps': 64,
            })
            raw_sse = b''.join([first_chunk, *list(rest_iter)]).decode('utf-8')
            self.assertIn('budget_telemetry', raw_sse)
            self.assertIn('"task_outcome":"completed"', raw_sse.replace(' ', ''))

            # max_steps > MAX_TOOL_LOOP_STEPS (64) MUST still be rejected
            with self.assertRaises(ValueError):
                rt.execute_agent_session_turn('acme', 'alice', 'acme', 's-healthy', {
                    'work_order_id': 'wo-too-many',
                    'model': 'm-std',
                    'message': 'Too many steps',
                    'max_steps': MAX_TOOL_LOOP_STEPS + 1,
                })

    def test_runtime_date_context_is_kv_cache_day_stable(self) -> None:
        from datetime import datetime, timezone
        from unittest import mock
        import veronica.sandbox_service as sbs

        class _FakeDt1(datetime):
            @classmethod
            def now(cls, tz=None):  # type: ignore[override]
                return datetime(2026, 7, 15, 9, 12, 3, tzinfo=timezone.utc).astimezone(tz) if tz else datetime(2026, 7, 15, 9, 12, 3, tzinfo=timezone.utc)

        class _FakeDt2(datetime):
            @classmethod
            def now(cls, tz=None):  # type: ignore[override]
                return datetime(2026, 7, 15, 23, 59, 58, tzinfo=timezone.utc).astimezone(tz) if tz else datetime(2026, 7, 15, 23, 59, 58, tzinfo=timezone.utc)

        with mock.patch.object(sbs, 'datetime', _FakeDt1):
            ctx1 = MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': 'UTC'})
        with mock.patch.object(sbs, 'datetime', _FakeDt2):
            ctx2 = MultiTenantPlatformRuntime._build_runtime_date_context({'client_timezone': 'UTC'})
        self.assertEqual(ctx1, ctx2)
        self.assertIn('2026-07-15', ctx1)
        self.assertIn('Authoritative current date and time', ctx1)
        self.assertNotIn('09:12', ctx1)
        self.assertNotIn('23:59', ctx2)


class TestToolExecutionGuardUpgrades(unittest.TestCase):
    def test_guard_supports_long_compute_workflows_recovery_and_defect_reduction(self) -> None:
        self.assertEqual(MAX_TOOL_LOOP_STEPS, 64)
        guard = ToolExecutionGuard()

        # 15 distinct build/test executions MUST NOT trip the old <6 compute evidence cap!
        for i in range(15):
            st = guard.after_result(
                'sandbox_exec',
                {'command': f'pytest tests/module_{i}.py'},
                {'ok': True, 'exit_code': 0, 'stdout': f'module_{i}: 5 passed in 0.12s'},
            )
            self.assertEqual(st.action, 'allow', f'unexpected block at step {i}: {st}')
        self.assertGreaterEqual(len(guard._progress), 15)

        # Failure -> silent recovery (exit_code=0, empty stdout) earns recovery progress
        guard_rec = ToolExecutionGuard()
        guard_rec.after_result('sandbox_exec', {'command': 'make build'}, {'ok': False, 'exit_code': 2, 'stderr': 'err'})
        before_n = len(guard_rec._progress)
        st_rec = guard_rec.after_result('sandbox_exec', {'command': 'make build --fix'}, {'ok': True, 'exit_code': 0, 'stdout': ''})
        self.assertEqual(st_rec.action, 'allow')
        self.assertGreater(len(guard_rec._progress), before_n)

        # Defect reduction progress (e.g. visual/quality review iterations)
        guard_def = ToolExecutionGuard()
        guard_def.after_result('sandbox_python', {'code': 'check(1)'}, {'ok': True, 'defects': ['overlap', 'contrast']})
        n1 = len(guard_def._progress)
        guard_def.after_result('sandbox_python', {'code': 'check(2)'}, {'ok': True, 'defects': ['contrast']})
        n2 = len(guard_def._progress)
        guard_def.after_result('sandbox_python', {'code': 'check(3)'}, {'ok': True, 'validation_passed': True, 'defects': []})
        n3 = len(guard_def._progress)
        self.assertGreater(n2, n1)
        self.assertGreater(n3, n2)

        # Negative test: repeating volatile clock ticks with validation_passed=True MUST STILL trigger stagnation!
        spoof_guard = ToolExecutionGuard(no_progress_window=4, no_progress_threshold=3)
        spoof_actions = [
            spoof_guard.after_result(
                'sandbox_exec',
                {'command': f'date #{tick}'},
                {'ok': True, 'exit_code': 0, 'validation_passed': True, 'stdout': f'2026-08-01T12:00:0{tick}Z'},
            ).action
            for tick in range(7)
        ]
        self.assertIn('blocked', spoof_actions)

        # Negative test: timestamp-varying fail -> silent-ok loops MUST NOT earn unbounded recovery credits!
        rec_spoof = ToolExecutionGuard(no_progress_window=4, no_progress_threshold=3)
        rec_actions = []
        for tick in range(6):
            rec_actions.append(
                rec_spoof.after_result(
                    'sandbox_exec',
                    {'command': f'run-fail-{tick}'},
                    {'ok': False, 'exit_code': 1, 'stderr': f'Error at 2026-08-01T12:00:0{tick}Z'},
                ).action
            )
            rec_actions.append(
                rec_spoof.after_result(
                    'sandbox_exec',
                    {'command': f'run-ok-{tick}'},
                    {'ok': True, 'exit_code': 0, 'stdout': ''},
                ).action
            )
        self.assertIn('blocked', rec_actions)


class TestHonestCompletionGateAndOutcomes(unittest.TestCase):
    def test_evaluate_completion_gate_cases(self) -> None:
        # Unfinished plan step -> partial, passed=False
        gate_unfinished = evaluate_completion_gate(
            [],
            {
                'goal': 'Financial Audit',
                'steps': [
                    {'id': 's1', 'title': 'Load ledger', 'status': 'done'},
                    {'id': 's2', 'title': 'Verify totals', 'status': 'pending'},
                ],
            },
            turn_status='completed',
            asked_clarification=False,
        )
        self.assertFalse(gate_unfinished['passed'])
        self.assertEqual(gate_unfinished['task_outcome'], 'partial')
        self.assertEqual(gate_unfinished['plan']['unfinished_titles'], ['Verify totals'])

        # Blocked plan step -> blocked
        gate_blocked = evaluate_completion_gate(
            [],
            {
                'goal': 'Fetch private data',
                'steps': [{'id': 's1', 'title': 'Authenticate', 'status': 'blocked'}],
            },
            turn_status='completed',
            asked_clarification=False,
        )
        self.assertFalse(gate_blocked['passed'])
        self.assertEqual(gate_blocked['task_outcome'], 'blocked')

        # Unrepaired artifact rejection MUST still be caught even if a later step reuses the same call_id!
        colliding_entries = [
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c1', 'name': 'present_files', 'arguments_json': '{}'}]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({'ok': True, 'files': [{'filename': 'bad.pptx', 'status': 'rejected'}]})},
            {'role': 'assistant', 'content': '', 'tool_calls': [{'call_id': 'c1', 'name': 'sandbox_exec', 'arguments_json': '{}'}]},
            {'role': 'tool', 'tool_call_id': 'c1', 'content': json.dumps({'ok': True, 'exit_code': 0, 'stdout': 'unrelated'})},
        ]
        gate_rejected = evaluate_completion_gate(
            colliding_entries,
            None,
            turn_status='completed',
            asked_clarification=False,
        )
        self.assertFalse(gate_rejected['passed'])
        self.assertEqual(gate_rejected['task_outcome'], 'partial')
        self.assertEqual(gate_rejected['artifacts']['rejected_count'], 1)
        self.assertIn('unrepaired_artifact_rejection', gate_rejected['unmet_reasons'])

        # Clarification pause -> needs_clarification
        gate_clarify = evaluate_completion_gate(
            [],
            {'goal': 'Scope', 'steps': [{'id': 's1', 'title': 'Confirm', 'status': 'in_progress'}]},
            turn_status='waiting_for_clarification',
            asked_clarification=True,
        )
        self.assertEqual(gate_clarify['task_outcome'], 'needs_clarification')

    def test_completion_gate_nudge_enables_honest_recovery_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb = _make_fake_sandbox(root / 'sb')

            class _RecoveringLlm:
                def __init__(self) -> None:
                    self.calls = 0
                    self.saw_gate_nudge = False

                def provider_name(self) -> str:
                    return 'recovering-stub'

                def complete(self, req: LlmCompletionRequest) -> LlmCompletionResponse:
                    self.calls += 1
                    last_content = req.messages[-1].content
                    if 'Completion Gate Check:' in last_content:
                        self.saw_gate_nudge = True
                    if self.calls == 1:
                        return _build_normalized_response(
                            content='',
                            finish_reason='tool_calls',
                            model=req.model,
                            provider_id='recovering-stub',
                            prompt_tokens=20,
                            completion_tokens=10,
                            total_tokens=30,
                            tool_calls=(LlmToolCall(
                                call_id='c-p1',
                                name='update_plan',
                                arguments_json=json.dumps({
                                    'goal': 'Reconcile totals',
                                    'steps': [
                                        {'id': 's1', 'title': 'Draft report', 'status': 'done'},
                                        {'id': 's2', 'title': 'Verify totals', 'status': 'pending'},
                                    ],
                                }),
                            ),),
                        )
                    if self.calls == 2:
                        # Premature stop before completing step 2 -> Completion Gate MUST nudge!
                        return _build_normalized_response(
                            content='Here is the preliminary result.',
                            finish_reason='stop',
                            model=req.model,
                            provider_id='recovering-stub',
                            prompt_tokens=25,
                            completion_tokens=10,
                            total_tokens=35,
                        )
                    if self.calls == 3:
                        # Responds to Completion Gate nudge by executing check & updating plan honestly
                        return _build_normalized_response(
                            content='',
                            finish_reason='tool_calls',
                            model=req.model,
                            provider_id='recovering-stub',
                            prompt_tokens=30,
                            completion_tokens=15,
                            total_tokens=45,
                            tool_calls=(
                                LlmToolCall(
                                    call_id='c-run',
                                    name='sandbox_exec',
                                    arguments_json=json.dumps({'command': 'echo write-deliverable'}),
                                ),
                                LlmToolCall(
                                    call_id='c-p2',
                                    name='update_plan',
                                    arguments_json=json.dumps({
                                        'goal': 'Reconcile totals',
                                        'steps': [
                                            {'id': 's1', 'title': 'Draft report', 'status': 'done'},
                                            {'id': 's2', 'title': 'Verify totals', 'status': 'done'},
                                        ],
                                    }),
                                ),
                            ),
                        )
                    return _build_normalized_response(
                        content='Verified totals (42) and finalized the report.',
                        finish_reason='stop',
                        model=req.model,
                        provider_id='recovering-stub',
                        prompt_tokens=35,
                        completion_tokens=15,
                        total_tokens=50,
                    )

            llm = _RecoveringLlm()
            rt = MultiTenantPlatformRuntime(root / 'runtime', llm_provider=llm, sandbox_provider=sb)
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-rec',
                'principal_id': 'alice',
                'allowed_models': ['m'],
                'budget_token_limit': 100000,
                'max_tokens_per_call': 4096,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-rec', 'grant_id': 'g-rec'})
            res = rt.execute_agent_session_turn('acme', 'alice', 'acme', 's-rec', {
                'work_order_id': 'wo-rec',
                'model': 'm',
                'message': 'Reconcile totals and deliver report',
                'enable_sandbox_tools': True,
                'enable_planner': True,
                'max_steps': 12,
            })
            self.assertTrue(llm.saw_gate_nudge)
            self.assertEqual(res['task_outcome'], 'completed')
            self.assertTrue(res['completion_gate']['passed'])
            plan_state = rt.get_agent_session_plan('acme', 'alice', 'acme', 's-rec')
            self.assertEqual([s['status'] for s in plan_state['plan']['steps']], ['done', 'done'])

    def test_sync_tool_loop_replays_internal_reasoning_without_persisting_or_leaking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sb = _make_fake_sandbox(root / 'sb')
            seen_requests: List[LlmCompletionRequest] = []

            class _ReasoningSyncLlm:
                def __init__(self) -> None:
                    self.calls = 0

                def provider_name(self) -> str:
                    return 'sync-reasoner'

                def complete(self, req: LlmCompletionRequest, compat: ModelCompatibility = DEFAULT_MODEL_COMPATIBILITY) -> LlmCompletionResponse:
                    seen_requests.append(req)
                    self.calls += 1
                    if self.calls == 1:
                        return _build_normalized_response(
                            content='',
                            finish_reason='tool_calls',
                            model=req.model,
                            provider_id='sync-reasoner',
                            prompt_tokens=20,
                            completion_tokens=10,
                            total_tokens=30,
                            tool_calls=(LlmToolCall(call_id='c-r1', name='sandbox_exec', arguments_json='{"command":"echo ok"}'),),
                            reasoning_content='INTERNAL-SYNC-THOUGHT',
                        )
                    return _build_normalized_response(
                        content='Final verified answer.',
                        finish_reason='stop',
                        model=req.model,
                        provider_id='sync-reasoner',
                        prompt_tokens=30,
                        completion_tokens=10,
                        total_tokens=40,
                    )

            compat_map = {
                'r-sync': ModelCompatibility(
                    compat_id='r-sync-profile',
                    capture_reasoning=True,
                    reasoning_replay='required_for_tool_continuation',
                    expose_reasoning_to_client=False,
                    temperature_policy='omitted',
                )
            }
            rt = MultiTenantPlatformRuntime(
                root / 'runtime',
                llm_provider=_ReasoningSyncLlm(),
                sandbox_provider=sb,
                model_compat_map=compat_map,
            )
            self.addCleanup(rt.close)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-rs',
                'principal_id': 'alice',
                'allowed_models': ['r-sync'],
                'budget_token_limit': 100000,
                'max_tokens_per_call': 4096,
            })
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-rs', 'grant_id': 'g-rs'})
            turn = rt.execute_agent_session_turn('acme', 'alice', 'acme', 's-rs', {
                'work_order_id': 'wo-rs',
                'model': 'r-sync',
                'message': 'Run step and finish',
                'enable_sandbox_tools': True,
            })
            self.assertEqual(len(seen_requests), 2)
            # Step 2 MUST receive step 1's captured reasoning_content with matching provenance
            replayed_msgs = [m for m in seen_requests[1].messages if m.reasoning_content == 'INTERNAL-SYNC-THOUGHT']
            self.assertEqual(len(replayed_msgs), 1)
            self.assertEqual(replayed_msgs[0].reasoning_provider_id, 'sync-reasoner')
            self.assertEqual(replayed_msgs[0].reasoning_model_id, 'r-sync')
            # Public turn response & persisted session transcript MUST NOT leak internal reasoning!
            self.assertNotIn('INTERNAL-SYNC-THOUGHT', json.dumps(turn))
            sess = rt.get_agent_session('acme', 'alice', 'acme', 's-rs')
            self.assertNotIn('INTERNAL-SYNC-THOUGHT', json.dumps(sess))


if __name__ == '__main__':
    unittest.main()
