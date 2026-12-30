"""Comprehensive unit and adversarial tests for Veronica zero-dependency OTLP telemetry.

Covers ALL P0/P1/P2 invariants and acceptance scenarios:
1. Disabled-by-default zero-overhead and zero background thread startup.
2. Static ANCHOR_REGISTRY live symbol importability.
3. Exact OTLP/HTTP JSON v1 wire schema (AnyValue bool-before-int, homogeneous arrays, int64/uint64 bounds,
   NaN/Inf rejection, root omitting parentSpanId, events, links, strict partialSuccess & malformed 200 JSON).
4. Explicit StandardOtlpProjection vs LangfuseV3Projection (zero URL guessing).
5. Strict prod_zero_pii closed-domain PII injection immunity (including anomaly_code & service.name) &
   dev_whitebox redaction (unclosed PEM past 8192 cap, 1-11 char mid-token truncation, serialized reasoning
   scrub, strict dev key allowlist, <=1024B attr & Langfuse diag JSON caps) + AST reasoning guard.
6. Full BP03R2 ExportAuthRequest & PrototypeDeploymentExportAuthorizer (unbypassable synthetic source +
   private destination + registered governance refs + no env auto-minting/dev-prefix rewriting,
   sink-side span/request binding check, mixed-batch partial & post-413 revocation -> zero wire bytes).
7. OtlpEgressPolicy & OtlpHttpSinkConfig (exact path, query/userinfo/fragment, IMDS, 302 redirect,
   strict private-only CIDR validation rejecting 0.0.0.0/0 & public/IMDS ranges, mixed public/private
   IP rejection for BOTH HTTP & HTTPS, Basic vs Bearer, extra_headers validation & redaction, no cross-backend
   Langfuse credential inheritance).
8. Conservative UTF-8 + auth-metadata byte accounting, drop-newest queue, global root reservation,
   per-tenant count + byte fair quotas, atomic per-run span cap & late-span rejection & nested parent_handle.
9. Circuit breaker & HTTP status classification (200 partialSuccess & malformed JSON, 400, 401/403,
   multi-level 413 split, 429 delta-seconds & HTTP-date Retry-After, 503 backoff -> OPEN -> HALF_OPEN).
10. Lifecycle & DNS/HTTP drain safety (concurrent emit+Thread.start() failure with in-flight close -> zero
    deadlock, blocked DNS & stalled/slow-drip HTTP interrupted cleanly within drain budget, zero self-join).
11. CompositeTelemetrySink independent per-sink fault and authorization isolation.
12. compose_telemetry_observer non-swallowing inner_observer boundary + IsolatedStreamIterator concurrent
    close & throw(GeneratorExit) state machine.
"""

from __future__ import annotations

import ast
import base64
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib
import json
import os
from pathlib import Path
import socket
import threading
import time
import unittest
from unittest import mock

from veronica.adapters.langfuse_projection import (
    LangfuseV3Projection,
    LangfuseV4Projection,
    StandardOtlpProjection,
    build_otlp_projector,
)
from veronica.adapters.otlp_codec import (
    OTLP_SCOPE_NAME,
    OTLP_SCOPE_VERSION,
    UINT64_MAX,
    encode_any_value,
    encode_otlp_trace_request,
    encode_otlp_trace_request_with_counts,
    parse_otlp_partial_success,
    parse_otlp_partial_success_strict,
    serialize_otlp_payload,
)
from veronica.adapters.otlp_http_sink import (
    OtlpEgressError,
    OtlpEgressPolicy,
    OtlpHttpJsonSink,
    OtlpHttpSinkConfig,
    _RedactedSecret,
    build_telemetry_pipeline_from_env,
)
from veronica.runtime_lifecycle import RuntimeLifecycleManager
from veronica.telemetry.context import IsolatedStreamIterator, current_trace_handle
from veronica.telemetry.model import (
    ANCHOR_REGISTRY,
    INT64_MAX,
    INT64_MIN,
    SpanLink,
    TelemetryConfig,
    TelemetrySpan,
    generate_span_id,
    generate_trace_id,
)
from veronica.telemetry.observers import compose_telemetry_observer
from veronica.telemetry.pipeline import TelemetryPipeline, safe_span_scope
from veronica.telemetry.policy import (
    DenyAllExportAuthorizer,
    ExportAuthDecision,
    ExportAuthRequest,
    PrototypeDeploymentExportAuthorizer,
    build_export_auth_request_for_span,
    project_span,
    redact_and_bound_text,
)
from veronica.telemetry.ports import CompositeTelemetrySink, InMemoryTelemetrySink, NoopTelemetrySink


class _MockOtlpCollector:
    """Thread-safe loopback HTTP server recording raw OTLP requests and returning scripted responses."""

    def __init__(self, handler_fn=None) -> None:
        self.requests: list[dict] = []
        self.lock = threading.Lock()
        self.handler_fn = handler_fn
        parent = self

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(length) if length > 0 else b''
                rec = {
                    'path': self.path,
                    'headers': {k.lower(): v for k, v in self.headers.items()},
                    'body': body,
                }
                with parent.lock:
                    parent.requests.append(rec)
                if parent.handler_fn is not None:
                    res = parent.handler_fn(rec, self)
                    if res is None:
                        return
                    status, resp_hdrs, resp_body = res
                else:
                    status, resp_hdrs, resp_body = 200, {'Content-Type': 'application/json'}, b'{}'
                try:
                    self.send_response(status)
                    for hk, hv in resp_hdrs.items():
                        self.send_header(hk, hv)
                    self.send_header('Content-Length', str(len(resp_body)))
                    self.end_headers()
                    if resp_body:
                        self.wfile.write(resp_body)
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass

            def log_message(self, format: str, *args) -> None:  # noqa: A002
                return None

        self._server = ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def url(self) -> str:
        return f'http://127.0.0.1:{self.port}/api/public/otel/v1/traces'

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=2.0)


def _make_sample_span(
    *,
    is_root: bool = False,
    tenant_bucket: str = 'tb_a',
    source_id: str = 'test:run-1',
    profile: str = 'prod_zero_pii',
    name: str = 'veronica.llm.generation',
    observation_type: str = 'generation',
    raw_attrs: dict | None = None,
    status_code: str = 'ok',
    level: str = 'DEFAULT',
    status_message: str = '',
    anomaly_code: str = '',
) -> TelemetrySpan:
    tid = generate_trace_id()
    sid = generate_span_id()
    pid = '' if is_root else generate_span_id()
    return project_span(
        trace_id=tid,
        span_id=sid,
        parent_span_id=pid,
        name=name,
        stage='llm.generation',
        kind='server' if is_root else 'client',
        observation_type=observation_type,
        start_time_unix_nano=1_700_000_000_000_000_000,
        end_time_unix_nano=1_700_000_000_120_000_000,
        status_code=status_code,
        level=level,
        status_message=status_message,
        anomaly_code=anomaly_code,
        code_anchor='veronica.adapters.llm_provider_boundary:RoutingLlmProviderAdapter',
        profile=profile,
        is_root=is_root,
        tenant_bucket=tenant_bucket,
        source_id=source_id,
        source_cut='cut:1',
        raw_attrs=raw_attrs if raw_attrs is not None else {
            'gen_ai.request.model': 'gpt-4o-mini',
            'gen_ai.response.model': 'gpt-4o-mini',
            'gen_ai.usage.input_tokens': 10,
            'gen_ai.usage.output_tokens': 20,
            'gen_ai.usage.total_tokens': 30,
        },
        known_safe_models=frozenset(('gpt-4o-mini',)),
    )


def _make_auth_req(
    span: TelemetrySpan,
    *,
    destination_id: str = 'local_test',
    parent_allowed: bool = True,
    destination_is_local_or_private: bool = True,
    elig_ref: str = 'proto:elig:e2e',
    hand_ref: str = 'proto:hand:e2e',
    op_ref: str = 'proto:oad:e2e',
) -> ExportAuthRequest:
    return build_export_auth_request_for_span(
        span,
        destination_id=destination_id,
        policy_version='v1',
        export_eligibility_ref=elig_ref,
        handling_decision_ref=hand_ref,
        operation_auth_ref=op_ref,
        parent_allowed=parent_allowed,
        destination_is_local_or_private=destination_is_local_or_private,
    )


def _make_local_sink_cfg(
    url: str,
    *,
    host: str = '127.0.0.1',
    port: int,
    path: str = '/api/public/otel/v1/traces',
    destination_id: str = 'local_test',
    projection: str = 'standard',
    profile: str = 'prod_zero_pii',
    allowed_private_cidrs: tuple[str, ...] = ('127.0.0.1/32', '::1/128'),
    read_timeout_seconds: float = 1.5,
    **overrides,
) -> OtlpHttpSinkConfig:
    egress = OtlpEgressPolicy(
        allowed_host=host,
        allowed_port=port,
        allowed_path=path,
        allow_insecure_local_http=True,
        allowed_private_cidrs=allowed_private_cidrs,
        allow_public_https=False,
        connect_timeout_seconds=1.0,
        read_timeout_seconds=read_timeout_seconds,
    )
    kwargs = dict(
        endpoint=url,
        destination_id=destination_id,
        egress_policy=egress,
        profile=profile,
        projection=projection,
        flush_interval_seconds=0.05,
    )
    kwargs.update(overrides)
    return OtlpHttpSinkConfig(**kwargs)


class TestTelemetryCoreAndCodec(unittest.TestCase):
    def test_disabled_by_default_zero_overhead_and_no_threads(self) -> None:
        before_threads = {t.name for t in threading.enumerate()}
        with mock.patch.dict(os.environ, {}, clear=True):
            pipe = build_telemetry_pipeline_from_env()
        self.assertFalse(pipe.enabled)
        self.assertIsInstance(pipe.sink, NoopTelemetrySink)
        h = pipe.start_run(run_id='r1', tenant_id='t1', surface='session_sync')
        self.assertFalse(h.sampled)
        self.assertIsNone(pipe.record_span(h, name='veronica.llm.generation', stage='llm.generation'))
        after_threads = {t.name for t in threading.enumerate()}
        self.assertEqual(before_threads, after_threads)

    def test_anchor_registry_all_symbols_resolve(self) -> None:
        for stage, target in ANCHOR_REGISTRY.items():
            self.assertIn(':', target, msg=f'Invalid anchor format for {stage}')
            mod_name, sym_path = target.split(':', 1)
            obj = importlib.import_module(mod_name)
            for attr in sym_path.split('.'):
                self.assertTrue(hasattr(obj, attr), msg=f'Anchor {stage} -> {target} missing {attr}')
                obj = getattr(obj, attr)

    def test_otlp_json_v1_golden_schema_homogeneous_arrays_and_strict_parsing(self) -> None:
        # bool MUST be checked before int
        self.assertEqual(encode_any_value(True), {'boolValue': True})
        self.assertEqual(encode_any_value(False), {'boolValue': False})
        self.assertEqual(encode_any_value(42), {'intValue': '42'})
        self.assertEqual(encode_any_value(INT64_MIN), {'intValue': str(INT64_MIN)})
        self.assertEqual(encode_any_value(INT64_MAX), {'intValue': str(INT64_MAX)})
        # Overflow & non-finite floats strictly rejected
        self.assertIsNone(encode_any_value(INT64_MAX + 1))
        self.assertIsNone(encode_any_value(INT64_MIN - 1))
        self.assertIsNone(encode_any_value(float('nan')))
        self.assertIsNone(encode_any_value(float('inf')))
        self.assertEqual(encode_any_value(1.5), {'doubleValue': 1.5})
        # Homogeneous arrays allowed; mixed-type or invalid-element arrays rejected (P1-11)
        self.assertEqual(encode_any_value(('a', 'b')), {
            'arrayValue': {'values': [{'stringValue': 'a'}, {'stringValue': 'b'}]}
        })
        self.assertIsNone(encode_any_value(('a', True, 7)))
        self.assertIsNone(encode_any_value((1, INT64_MAX + 5)))

        tid = generate_trace_id()
        root_id = generate_span_id()
        child_id = generate_span_id()
        linked_tid = generate_trace_id()
        linked_sid = generate_span_id()

        root = project_span(
            trace_id=tid, span_id=root_id, parent_span_id='',
            name='veronica.agent.run', stage='agent.run', kind='server', observation_type='span',
            start_time_unix_nano=2000, end_time_unix_nano=1000,
            status_code='ok', level='DEFAULT', status_message='', anomaly_code='',
            code_anchor=ANCHOR_REGISTRY['agent.run'], profile='prod_zero_pii',
            is_root=True, tenant_bucket='tb1', source_id='test:1', source_cut='cut:1',
            raw_attrs={'veronica.step': 1, 'veronica.tool_ok': True},
            raw_events=[('veronica.plan.updated', 1500, {'veronica.step': 1})],
            raw_links=[SpanLink(trace_id=linked_tid, span_id=linked_sid, attributes=(('veronica.step', 2),))],
        )
        child = project_span(
            trace_id=tid, span_id=child_id, parent_span_id=root_id,
            name='veronica.llm.generation', stage='llm.generation', kind='client', observation_type='generation',
            start_time_unix_nano=2100, end_time_unix_nano=2500,
            status_code='error', level='ERROR', status_message='timeout', anomaly_code='PROVIDER_ERROR',
            code_anchor=ANCHOR_REGISTRY['llm.generation'], profile='prod_zero_pii',
            is_root=False, tenant_bucket='tb1', source_id='test:1', source_cut='cut:1',
            raw_attrs={'gen_ai.usage.input_tokens': 11, 'gen_ai.usage.output_tokens': 22},
        )
        bad_ts_span = TelemetrySpan(
            trace_id=tid, span_id=generate_span_id(), parent_span_id=root_id,
            name='veronica.tool.exec', stage='tool.exec', kind='internal', observation_type='span',
            start_time_unix_nano=UINT64_MAX + 1, end_time_unix_nano=UINT64_MAX + 10,
            status_code='ok', level='DEFAULT', status_message='', anomaly_code='', code_anchor='',
            profile='prod_zero_pii', is_root=False, tenant_bucket='tb1', source_id='test:1', source_cut='cut:1',
        )

        proj = StandardOtlpProjection()
        res_attrs = proj.project_resource(service_name='veronica-runtime', environment='test', profile='prod_zero_pii')
        req, enc_n, skip_n = encode_otlp_trace_request_with_counts(
            [(root, ()), (child, ()), (bad_ts_span, ())], resource_attributes=res_attrs
        )
        self.assertEqual((enc_n, skip_n), (2, 1))
        parsed = json.loads(serialize_otlp_payload(req).decode('utf-8'))
        ss = parsed['resourceSpans'][0]['scopeSpans'][0]
        self.assertEqual(ss['scope'], {'name': OTLP_SCOPE_NAME, 'version': OTLP_SCOPE_VERSION})
        r_json, c_json = ss['spans']
        self.assertNotIn('parentSpanId', r_json)
        self.assertEqual(r_json['kind'], 2)
        self.assertEqual(r_json['startTimeUnixNano'], '2000')
        self.assertEqual(r_json['endTimeUnixNano'], '2000')
        self.assertEqual(r_json['status'], {'code': 1})
        self.assertEqual(c_json['parentSpanId'], root_id)
        self.assertEqual(c_json['kind'], 3)
        self.assertEqual(c_json['status'], {'code': 2, 'message': 'timeout'})

        # Strict partialSuccess parsing distinguishes valid empty JSON from malformed 200 body
        self.assertEqual(parse_otlp_partial_success_strict(b'{}'), (0, '', True))
        self.assertEqual(parse_otlp_partial_success_strict(b'not-json'), (0, 'invalid_json', False))
        self.assertEqual(
            parse_otlp_partial_success_strict(b'{"partialSuccess":{"rejectedSpans":"3","errorMessage":"bad"}}'),
            (3, 'bad', True),
        )
        self.assertEqual(
            parse_otlp_partial_success_strict(b'{"partialSuccess":{"rejectedSpans":true}}')[2],
            False,
        )
        self.assertEqual(parse_otlp_partial_success(b'{}'), (0, ''))

    def test_explicit_standard_vs_langfuse_projection(self) -> None:
        with self.assertRaises(ValueError):
            build_otlp_projector('auto_guess')

        span = _make_sample_span(
            is_root=False,
            observation_type='generation',
            status_code='ok',
            level='WARNING',
            status_message='rate_limited',
        )
        std = build_otlp_projector('standard')
        lf3 = build_otlp_projector('langfuse_v3')
        lf4 = build_otlp_projector('langfuse_v4')
        self.assertIsInstance(lf3, LangfuseV3Projection)
        self.assertIsInstance(lf4, LangfuseV4Projection)
        self.assertEqual(std.project_span_extras(span), ())
        for proj in (lf3, lf4):
            lf_extras = dict(proj.project_span_extras(span))
            self.assertEqual(lf_extras['langfuse.observation.type'], 'generation')
            self.assertEqual(lf_extras['langfuse.observation.level'], 'WARNING')
            self.assertEqual(lf_extras['langfuse.observation.status_message'], 'rate_limited')
            self.assertEqual(lf_extras['langfuse.observation.model.name'], 'gpt-4o-mini')
            self.assertEqual(
                json.loads(str(lf_extras['langfuse.observation.usage_details'])),
                {'input': 10, 'output': 20, 'total': 30},
            )
            self.assertNotIn('langfuse.session.id', lf_extras)

        # Langfuse v4 propagates redacted session.id onto every dev_whitebox observation without leaking raw tenant_id.
        dev_span = _make_sample_span(
            is_root=False,
            profile='dev_whitebox',
            observation_type='generation',
            raw_attrs={
                'session.id': 'sess-v4-123',
                'gen_ai.request.model': 'gpt-4o-mini',
                'gen_ai.usage.input_tokens': 4,
                'gen_ai.usage.output_tokens': 6,
            },
        )
        self.assertNotIn('langfuse.session.id', dict(lf3.project_span_extras(dev_span)))
        self.assertEqual(dict(lf4.project_span_extras(dev_span)).get('langfuse.session.id'), 'sess-v4-123')

        # prod_zero_pii resource service.name strictly closed catalog (P0-4)
        res_bad = dict(lf4.project_resource(service_name='tenant-acme-secret', environment='secret_env', profile='prod_zero_pii'))
        self.assertEqual(res_bad['service.name'], 'veronica-runtime')
        self.assertEqual(res_bad['deployment.environment'], 'production')

    def test_langfuse_v4_ingestion_version_header_and_validation(self) -> None:
        collector = _MockOtlpCollector()
        try:
            # 1. langfuse_v4 normalizes dialect case and auto-defaults x-langfuse-ingestion-version: 4 on wire.
            cfg_v4 = _make_local_sink_cfg(collector.url, port=collector.port, projection='Langfuse_V4')
            self.assertEqual(cfg_v4.projection, 'langfuse_v4')
            self.assertEqual(cfg_v4.langfuse_ingestion_version, '4')
            auth = PrototypeDeploymentExportAuthorizer(
                allowed_destination_ids=('local_test',),
                local_dev_prototype_opt_in=True,
            )
            sink = OtlpHttpJsonSink(cfg_v4, authorizer=auth)
            try:
                sp = _make_sample_span(is_root=True, source_id='test:v4-hdr')
                self.assertTrue(sink.emit(sp, auth_request=_make_auth_req(sp)))
                self.assertTrue(sink.flush(timeout_seconds=1.5))
            finally:
                sink.close()
            self.assertEqual(len(collector.requests), 1)
            self.assertEqual(collector.requests[0]['headers'].get('x-langfuse-ingestion-version'), '4')

            # 1b. langfuse_v3 preserves legacy fallback (NO x-langfuse-ingestion-version header by default).
            cfg_v3 = _make_local_sink_cfg(collector.url, port=collector.port, projection='langfuse_v3')
            self.assertEqual(cfg_v3.langfuse_ingestion_version, '')
            sink_v3 = OtlpHttpJsonSink(cfg_v3, authorizer=auth)
            try:
                sp3 = _make_sample_span(is_root=True, source_id='test:v3-hdr')
                self.assertTrue(sink_v3.emit(sp3, auth_request=_make_auth_req(sp3)))
                self.assertTrue(sink_v3.flush(timeout_seconds=1.5))
            finally:
                sink_v3.close()
            self.assertEqual(len(collector.requests), 2)
            self.assertNotIn('x-langfuse-ingestion-version', collector.requests[1]['headers'])

            # 1c. Explicit VERONICA_LANGFUSE_INGESTION_VERSION override works for langfuse_v3 / langfuse_v4.
            env_v3_override = {
                'VERONICA_OTLP_EXPORT_ENABLED': 'true',
                'VERONICA_OTLP_ENDPOINT': collector.url,
                'VERONICA_OTLP_PROJECTION': 'langfuse_v3',
                'VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP': 'true',
                'VERONICA_OTLP_ALLOW_LOOPBACK': 'true',
                'VERONICA_LANGFUSE_INGESTION_VERSION': '3',
            }
            with mock.patch.dict(os.environ, env_v3_override, clear=True):
                pipe_v3_ov = build_telemetry_pipeline_from_env()
            try:
                self.assertEqual(pipe_v3_ov.sink._cfg.langfuse_ingestion_version, '3')  # type: ignore[attr-defined]
            finally:
                pipe_v3_ov.close()

            # 2. standard projection rejects langfuse_ingestion_version; invalid/non-ASCII/zero/extra_header also rejected.
            with self.assertRaisesRegex(ValueError, 'otlp-langfuse-ingestion-version-requires-langfuse-projection'):
                _make_local_sink_cfg(collector.url, port=collector.port, projection='standard', langfuse_ingestion_version='4')
            for bad_ver in ('0', 'v4', '٤', ' 4 '):
                with self.assertRaisesRegex(ValueError, 'otlp-invalid-langfuse-ingestion-version'):
                    _make_local_sink_cfg(collector.url, port=collector.port, projection='langfuse_v4', langfuse_ingestion_version=bad_ver)
            with self.assertRaisesRegex(ValueError, 'otlp-reserved-header-forbidden'):
                _make_local_sink_cfg(
                    collector.url,
                    port=collector.port,
                    projection='standard',
                    extra_headers=(('X-Langfuse-Ingestion-Version', '4'),),
                )
        finally:
            collector.close()

    def test_langfuse_v4_dev_whitebox_blocks_control_char_and_zwsp_session_and_secret_smuggling(self) -> None:
        """Regression for P1-1/P1-2: embedded CR/NUL/TAB/ZWSP, list elements, multi-round escapes, and word-boundary coalescing cannot leak secrets or tenant_id."""
        from tests.integration.test_langfuse_live_smoke import (
            _find_forbidden_token_leak,
            _poll_v2_observations,
        )

        collector = _MockOtlpCollector()
        try:
            cfg = _make_local_sink_cfg(
                collector.url,
                port=collector.port,
                projection='langfuse_v4',
                profile='dev_whitebox',
            )
            auth = PrototypeDeploymentExportAuthorizer(
                allowed_destination_ids=('local_test',),
                local_dev_prototype_opt_in=True,
                allow_dev_whitebox=True,
            )
            sink = OtlpHttpJsonSink(cfg, authorizer=auth)
            pipe = TelemetryPipeline(
                config=TelemetryConfig(enabled=True, profile='dev_whitebox'),
                sink=sink,
                authorizer=auth,
                default_export_eligibility_ref='proto:elig:e2e',
                default_handling_decision_ref='proto:hand:e2e',
                default_operation_auth_ref='proto:oad:e2e',
                source_prefix='test:',
            )
            try:
                smuggled_sessions = (
                    'smoke-\x00tenant',
                    'smoke-\u200btenant',
                    r'smoke-\x5cu0074enant',
                    'sk-l\x00f-synthetic123456',
                    'sk-l\u200bf-synthetic123456',
                    r'sk-l\x09f-synthetic123456',
                    'sk-l\tf-synthetic123456',
                    r'gh\x70_abcdefghijklmnop',
                    'sk-lf-synthetic123456',
                )
                for idx, bad_sid in enumerate(smuggled_sessions):
                    h = pipe.start_run(
                        run_id=f'run-smuggle-{idx}',
                        tenant_id='smoke-tenant',
                        session_id=bad_sid,
                        surface='session_sync',
                    )
                    pipe.record_span(
                        h,
                        name='veronica.llm.generation',
                        stage='llm.generation',
                        kind='client',
                        observation_type='generation',
                        attrs={
                            'session.id': bad_sid,
                            'veronica.diag.input.note': ['smoke-\rtenant'],
                            'veronica.diag.input.a': 'prefix\x00sk-abcdefghijklmnop',
                            'veronica.diag.input.b': r'gh\x70_abcdefghijklmnop',
                            'veronica.diag.input.c': 'prefix\ngh\tp_abcdefghijklmnop',
                            'veronica.diag.input.x': 'ghp_abcdefgh\tijklmnop',
                            'veronica.diag.output.note': '{"reasoning_\x00content":"HIDDEN_COT_SECRET"}',
                            'veronica.diag.input.summary': 'escaped sk-l\\u0000f-esc123456789',
                        },
                        events=[('veronica.plan.updated', 1500, {'veronica.diag.input.note': ['smoke-\rtenant']})],
                    )
                    pipe.finish_run(h)

                # Also verify interleaved escape+ZWSP reasoning, NUL+TAB Bearer, & >4-round nested escape across ALL 3 projections (P1)!
                deep_nested_escape = 'rea\\x5c' + ('x5c' * 40) + 'u0073oning_content: NESTCANARY'
                five_round_escape = 'rea\\x5c' + ('x5c' * 6) + 'u0073oning_content: NESTCANARY'
                for proj_name in ('standard', 'langfuse_v3', 'langfuse_v4'):
                    proj_inst = build_otlp_projector(proj_name)
                    h_inter = pipe.start_run(run_id=f'run-inter-{proj_name}', tenant_id='smoke-tenant', surface='session_sync')
                    pipe.record_span(
                        h_inter,
                        name='veronica.llm.generation',
                        stage='llm.generation',
                        kind='client',
                        observation_type='generation',
                        attrs={
                            'veronica.diag.input.a': 'rea\\u00\u200b73oning_content: COT_CANARY',
                            'veronica.diag.input.b': 'prefix\x00Bea\x00rer AUTHCANARY123456',
                            'veronica.diag.input.c': 'prefix\x00Bea\trer\tMIXC\tANARY123456',
                            'veronica.diag.input.x': five_round_escape,
                            ' veronica.surface': 'vision',
                            'veronica.surface ': 'vision',
                            ' veronica.stage': 'FORGED',
                            ' veronica.code_anchor': 'FORGED',
                        },
                    )
                    pipe.finish_run(h_inter)
                    # Direct projector + OTLP JSON wire check for every dialect!
                    sp_inter = _make_sample_span(
                        profile='dev_whitebox',
                        raw_attrs={
                            'veronica.diag.input.a': 'rea\\u00\u200b73oning_content: COT_CANARY',
                            'veronica.diag.input.b': 'prefix\x00Bea\x00rer AUTHCANARY123456',
                            'veronica.diag.input.c': 'prefix\x00Bea\trer\tMIXC\tANARY123456',
                            'veronica.diag.input.x': deep_nested_escape,
                            ' veronica.surface': 'vision',
                            'veronica.surface ': 'vision',
                            ' veronica.stage': 'FORGED',
                            ' veronica.code_anchor': 'FORGED',
                        },
                    )
                    wire_p = serialize_otlp_payload(
                        encode_otlp_trace_request(
                            [(sp_inter, proj_inst.project_span_extras(sp_inter))],
                            resource_attributes=proj_inst.project_resource(
                                service_name='veronica-runtime', environment='development', profile='dev_whitebox',
                            ),
                        )
                    ).decode('utf-8')
                    for tok_leak in ('COT_CANARY', 'AUTHCANARY123456', 'MIXC', 'ANARY123456', 'NESTCANARY', 'FORGED'):
                        self.assertNotIn(tok_leak, wire_p, msg=f'{tok_leak} leaked under {proj_name}')

                # Short tenant_id collision + whitespace-alias check (P2): tenant_id='dev'/'prototype' preserve platform metadata & reject FORGED!
                mem_short = InMemoryTelemetrySink(destination_id='local_test', authorizer=auth)
                pipe_short = TelemetryPipeline(
                    config=TelemetryConfig(enabled=True, profile='dev_whitebox'),
                    sink=mem_short,
                    authorizer=auth,
                    default_export_eligibility_ref='proto:elig:e2e',
                    default_handling_decision_ref='proto:hand:e2e',
                    default_operation_auth_ref='proto:oad:e2e',
                    source_prefix='test:',
                )
                for short_tid in ('dev', 'prototype'):
                    h_sh = pipe_short.start_run(run_id=f'run-short-{short_tid}', tenant_id=short_tid, surface='session_sync')
                    pipe_short.record_span(
                        h_sh,
                        name='veronica.llm.generation',
                        stage='llm.generation',
                        attrs={
                            'veronica.diag.input.note': f'contains {short_tid} leak',
                            ' veronica.surface': 'vision',
                            'veronica.surface ': 'vision',
                            ' veronica.stage': 'FORGED',
                            ' veronica.code_anchor': 'FORGED',
                        },
                        events=[(
                            'veronica.plan.updated',
                            1500,
                            {'veronica.surface': 'session_sync', 'veronica.surface ': 'vision', ' veronica.surface': 'vision'},
                        )],
                        links=[SpanLink(
                            generate_trace_id(),
                            generate_span_id(),
                            (('veronica.surface', 'session_sync'), ('veronica.surface ', 'vision')),
                        )],
                    )
                    pipe_short.finish_run(h_sh)
                for sp_sh in mem_short.snapshot():
                    am = dict(sp_sh.attributes)
                    self.assertEqual(am.get('veronica.telemetry.profile'), 'dev_whitebox')
                    self.assertEqual(am.get('veronica.telemetry.maturity'), 'application_internal_prototype')
                    self.assertEqual(am.get('veronica.telemetry.non_authoritative'), True)
                    self.assertEqual(am.get('veronica.surface'), 'session_sync')
                    self.assertNotEqual(am.get('veronica.stage'), 'FORGED')
                    self.assertNotEqual(am.get('veronica.code_anchor'), 'FORGED')
                    self.assertNotIn('veronica.diag.input.note', am)
                    for ev in sp_sh.events:
                        self.assertEqual(dict(ev.attributes).get('veronica.surface'), 'session_sync')
                    for lk in sp_sh.links:
                        self.assertEqual(dict(lk.attributes).get('veronica.surface'), 'session_sync')

                # Oversized input, secret_token, & container budget check (P2): sub-millisecond fail-closed!
                from veronica.telemetry.policy import contains_normalized_token

                big_str = 'x' * 1_000_000
                wide_list = ['a'] * 100_000
                medium_list = ['a' * 999 + '\t'] * 30
                big_tok = 't' * 1_000_000
                t0_big = time.monotonic()
                self.assertTrue(contains_normalized_token(big_str, 'smoke-tenant'))
                self.assertTrue(contains_normalized_token(wide_list, 'smoke-tenant'))
                self.assertTrue(contains_normalized_token(medium_list, 'smoke-tenant'))
                self.assertTrue(contains_normalized_token('ok', big_tok))
                self.assertLess(time.monotonic() - t0_big, 0.005)

                # Also verify numeric tenant_id scrubbing across int / list / event / link attributes (P1-1)!
                h_num = pipe.start_run(run_id='run-num-tid', tenant_id='123456789', surface='session_sync')
                pipe.record_span(
                    h_num,
                    name='veronica.llm.generation',
                    stage='llm.generation',
                    kind='client',
                    observation_type='generation',
                    attrs={
                        'veronica.diag.input.a': 123456789,
                        'veronica.diag.input.note': [123456789],
                    },
                    events=[('veronica.plan.updated', 1500, {'veronica.diag.input.a': 123456789})],
                )
                pipe.finish_run(h_num)
                self.assertTrue(pipe.flush(timeout_seconds=2.0))
            finally:
                pipe.close()

            self.assertGreaterEqual(len(collector.requests), 1)
            forbidden_tokens = (
                'smoke-tenant',
                '123456789',
                'sk-lf-synthetic123456',
                'sk-abcdefghijklmnop',
                'ghp_abcdefghijklmnop',
                'ijklmnop',
                'sk-lf-esc123456789',
                'HIDDEN_COT_SECRET',
                'COT_CANARY',
                'AUTHCANARY123456',
            )
            for req in collector.requests:
                doc = json.loads(req['body'].decode('utf-8'))
                self.assertIsNone(
                    _find_forbidden_token_leak(doc, forbidden_tokens),
                    msg='Obfuscated secret or tenant_id leaked into OTLP wire JSON',
                )
                for rs in doc.get('resourceSpans', []):
                    for ss in rs.get('scopeSpans', []):
                        for sp in ss.get('spans', []):
                            keys = {kv['key'] for kv in sp.get('attributes', [])}
                            self.assertNotIn('session.id', keys)
                            self.assertNotIn('langfuse.session.id', keys)
        finally:
            collector.close()

        # Negative readback check (P2-1 & Minor-2): raw NUL-obfuscated secrets & numeric leaves MUST be caught AND key names never echoed in path!
        poisoned_readback = [{
            'id': 'obs-1',
            'traceId': 'tr-1',
            'input': 'summarize deployment status [REDACTED] sk-l\x00f-nulsmuggled987654',
            'metadata': {'SECRET_KEY_NAME_CANARY': 'smoke-tenant-\x00dev-secret', 'doubleValue': 123456789.0},
        }]
        hit_s = _find_forbidden_token_leak(poisoned_readback, ('sk-lf-nulsmuggled987654',))
        hit_t = _find_forbidden_token_leak(poisoned_readback, ('smoke-tenant-dev-secret',))
        hit_n = _find_forbidden_token_leak(poisoned_readback, ('123456789',))
        self.assertIsNotNone(hit_s)
        self.assertIsNotNone(hit_t)
        self.assertIsNotNone(hit_n)
        self.assertNotIn('SECRET_KEY_NAME_CANARY', hit_t[1])

        # Live smoke poll helper checks (Minor-1 & Minor-2): permanent 4xx fast-fail, zero-budget no-HTTP, AssertionError non-echo!
        for perm_code in (401, 410, 415):
            calls = {'n': 0}

            def _perm_req(*_a, **_kw):
                calls['n'] += 1
                return perm_code, {}, b'SECRET_BODY_MUST_NOT_ECHO'

            with mock.patch('tests.integration.test_langfuse_live_smoke._resolve_host_bounded', return_value=['127.0.0.1']), \
                 mock.patch('tests.integration.test_langfuse_live_smoke.PinnedEgressHttpClient.request_resolved_bytes', side_effect=_perm_req):
                with self.assertRaises(AssertionError) as cm:
                    _poll_v2_observations(
                        base_url='http://127.0.0.1:3000',
                        host='127.0.0.1',
                        port=3000,
                        scheme='http',
                        pk='pk',
                        sk='sk',
                        trace_id='t1',
                        expected_ids={'id1'},
                        timeout_seconds=1.0,
                    )
            self.assertEqual(calls['n'], 1, msg=f'HTTP {perm_code} must fail fast without retrying')
            self.assertIn(f'HTTP {perm_code}', str(cm.exception))
            self.assertNotIn('SECRET_BODY_MUST_NOT_ECHO', str(cm.exception))

        # Zero budget must NEVER call HTTP; inner AssertionError must NEVER echo canary text!
        zero_calls = {'n': 0}
        with mock.patch('tests.integration.test_langfuse_live_smoke.PinnedEgressHttpClient.request_resolved_bytes', side_effect=lambda *a, **kw: zero_calls.__setitem__('n', zero_calls['n'] + 1)):
            with self.assertRaises(AssertionError):
                _poll_v2_observations(
                    base_url='http://127.0.0.1:3000',
                    host='127.0.0.1',
                    port=3000,
                    scheme='http',
                    pk='pk',
                    sk='sk',
                    trace_id='t1',
                    expected_ids={'id1'},
                    timeout_seconds=0.0,
                )
        self.assertEqual(zero_calls['n'], 0)

        with mock.patch('tests.integration.test_langfuse_live_smoke._resolve_host_bounded', return_value=['127.0.0.1']), \
             mock.patch('tests.integration.test_langfuse_live_smoke.PinnedEgressHttpClient.request_resolved_bytes', side_effect=AssertionError('INNER_CANARY_TEXT')):
            with self.assertRaises(AssertionError) as cm_inner:
                _poll_v2_observations(
                    base_url='http://127.0.0.1:3000',
                    host='127.0.0.1',
                    port=3000,
                    scheme='http',
                    pk='pk',
                    sk='sk',
                    trace_id='t1',
                    expected_ids={'id1'},
                    timeout_seconds=0.005,
                )
        self.assertNotIn('INNER_CANARY_TEXT', str(cm_inner.exception))

        # Leak-safe integer conversion helper must suppress implicit __context__ in full unittest traceback!
        import io
        from tests.integration.test_langfuse_live_smoke import TestLangfuseLiveSmoke

        smoke_case = TestLangfuseLiveSmoke()
        canary_val = 'USAGE_TRACEBACK' + '_CANARY'
        tb_buf = io.StringIO()
        res_int = unittest.TextTestRunner(stream=tb_buf).run(
            unittest.FunctionTestCase(lambda: smoke_case._assert_field_int_eq(canary_val, 12, 'gen.usage.input'))
        )
        self.assertFalse(res_int.wasSuccessful())
        self.assertNotIn(canary_val, tb_buf.getvalue())

        seen_kwargs: dict[str, object] = {}

        def _slow_ok(*_a, **kw):
            seen_kwargs.update(kw)
            time.sleep(0.03)
            return 200, {}, b'{"data":[{"id":"id1"}]}'

        with mock.patch('tests.integration.test_langfuse_live_smoke._resolve_host_bounded', return_value=['127.0.0.1']), \
             mock.patch('tests.integration.test_langfuse_live_smoke.PinnedEgressHttpClient.request_resolved_bytes', side_effect=_slow_ok):
            with self.assertRaises(AssertionError) as cm_budget:
                _poll_v2_observations(
                    base_url='http://127.0.0.1:3000',
                    host='127.0.0.1',
                    port=3000,
                    scheme='http',
                    pk='pk',
                    sk='sk',
                    trace_id='t1',
                    expected_ids={'id1'},
                    timeout_seconds=0.01,
                )
        self.assertIn('deadline_monotonic', seen_kwargs)
        self.assertLessEqual(float(seen_kwargs['timeout']), 0.01)
        self.assertIn('deadline_exceeded_after_http', str(cm_budget.exception))


class TestPrivacyGovernanceAndRedaction(unittest.TestCase):
    def test_prod_zero_pii_blocks_all_freeform_injection_including_anomaly_and_resource(self) -> None:
        pii_tokens = [
            'alice@corp.example',
            'ALICE_CORP.EXAMPLE',
            'sk-supersecret1234567890',
            'custom-tenant-model-secret',
            'custom-provider-acme',
            'custom-offering-vip',
            'tenant_private_tool_xyz',
            'secret_user_prompt_body',
            'INTERNAL_THOUGHT_LEAK',
            'tenant-acme-svc',
        ]
        span = project_span(
            trace_id=generate_trace_id(),
            span_id=generate_span_id(),
            parent_span_id=generate_span_id(),
            name=f'injected {pii_tokens[0]}',
            stage='llm.generation',
            kind='client',
            observation_type='generation',
            start_time_unix_nano=1000,
            end_time_unix_nano=2000,
            status_code='error',
            level='ERROR',
            status_message=f'Failed for {pii_tokens[0]} key={pii_tokens[2]}',
            anomaly_code=pii_tokens[0],
            code_anchor='fake/abs/path/alice@corp.example',
            profile='prod_zero_pii',
            is_root=False,
            tenant_bucket='hash_bucket_only',
            source_id='test:s1',
            source_cut='cut:1',
            raw_attrs={
                'veronica.anomaly_code': pii_tokens[0],
                'gen_ai.request.model': pii_tokens[3],
                'gen_ai.response.model': pii_tokens[3],
                'veronica.provider_id': pii_tokens[4],
                'veronica.offering_id': pii_tokens[5],
                'veronica.tool_name': pii_tokens[6],
                'user.prompt': pii_tokens[7],
                'reasoning_content': pii_tokens[8],
                'thinking_delta': pii_tokens[8],
                'tenant_id': pii_tokens[0],
                'session.id': pii_tokens[0],
            },
            raw_events=[(f'ev:{pii_tokens[0]}', 1500, {'veronica.anomaly_code': pii_tokens[0], 'veronica.tool_name': pii_tokens[6]})],
            raw_links=[SpanLink(generate_trace_id(), generate_span_id(), (('veronica.anomaly_code', pii_tokens[0]),))],
            known_safe_models=frozenset(('gpt-4o-mini',)),
            known_safe_offerings=frozenset(('offering-std',)),
            known_safe_providers=frozenset(('openai-main',)),
        )
        lf = LangfuseV3Projection()
        wire = serialize_otlp_payload(
            encode_otlp_trace_request(
                [(span, lf.project_span_extras(span))],
                resource_attributes=lf.project_resource(service_name='tenant-acme-svc', environment='production', profile='prod_zero_pii'),
            )
        ).decode('utf-8')

        for tok in pii_tokens:
            self.assertNotIn(tok, wire, msg=f'PII token leaked into prod_zero_pii wire JSON: {tok}')
        self.assertEqual(span.anomaly_code, 'UNKNOWN_ANOMALY')
        self.assertEqual(dict(span.attributes)['veronica.anomaly_code'], 'UNKNOWN_ANOMALY')

    def test_dev_whitebox_hardening_unclosed_pem_short_midtoken_keys_and_caps(self) -> None:
        # 1. TelemetryConfig strictly enforces max_attr_bytes <= 1024 (P0-6)
        with self.assertRaises(ValueError):
            TelemetryConfig(enabled=True, profile='dev_whitebox', max_attr_bytes=2048)

        # 2. Unclosed PEM pushed past 8192 pre-clip cap -> fail-closed drop!
        unclosed_pem = 'prefix ' + '-----BEGIN PRIVATE KEY-----\n' + ('M' * 9000) + '\n-----END PRIVATE KEY-----'
        safe_pem, dropped_pem = redact_and_bound_text(unclosed_pem, max_bytes=512)
        self.assertTrue(dropped_pem)
        self.assertEqual(safe_pem, '')

        # 3. Short 1-11 char partial token prefix right at truncation boundary -> stripped cleanly!
        # budget = 64 - 16 = 48 bytes. Put 43 chars of safe words + space + 'SECRETPREFIX_FULL_TOKEN'
        # so the cut slices 4 chars ('SECR') into the token -> MUST drop 'SECR' completely!
        boundary_txt = ('a' * 10 + ' ') * 3 + ('b' * 10) + ' SECRETPREFIX_FULL_TOKEN_99999'
        safe_b, dropped_b = redact_and_bound_text(boundary_txt, max_bytes=64)
        self.assertFalse(dropped_b)
        self.assertNotIn('SECR', safe_b)

        # 4. Serialized reasoning in ANY shape — including straddling 8192 boundary & past 8192 boundary -> fail-closed drop (P0-6)!
        for bad_reason in (
            '{"status":"ok","reasoning_content":"TOP_SECRET_COT_12345","note":"done"}',
            '{"reasoning_content":["PRIVATE_REASONING"]}',
            '{"reasoning_content":"' + ('R' * 9000),
            '{"reasoning_opaque":"OPAQUE_SIG_XYZ"}',
            ('x' * 8185) + 'reasoning_content":"STRADDLE_BOUNDARY"',
            ('x' * 8200) + '{"reasoning_content":"PAST_8192_BOUNDARY"}',
        ):
            safe_r, dropped_r = redact_and_bound_text(bad_reason, max_bytes=512)
            self.assertTrue(dropped_r, msg=f'Must fail-closed drop reasoning payload: {bad_reason[:40]}')
            self.assertEqual(safe_r, '')

        # 5. Free-form attribute keys & open diag suffixes rejected in dev_whitebox (P0-6);
        #    AND Langfuse aggregated diag JSON stays strictly <= 1024 bytes!
        dev_span = _make_sample_span(
            profile='dev_whitebox',
            raw_attrs={
                'sk_leaked_in_key_name': 'val',
                'arbitrary_unregistered_key': 'val',
                'veronica.diag.input.sk-abcdefgh12345678': 'val',
                'veronica.diag.input.reasoning_opaque': 'val',
                'reasoning_content': 'DO_NOT_EXPORT_THOUGHT',
                'veronica.diag.input.a': 'hello ' * 100,
                'veronica.diag.input.b': 'world ' * 100,
                'veronica.diag.input.c': 'extra ' * 100,
            },
        )
        dev_attrs = dict(dev_span.attributes)
        self.assertNotIn('sk_leaked_in_key_name', dev_attrs)
        self.assertNotIn('arbitrary_unregistered_key', dev_attrs)
        self.assertNotIn('veronica.diag.input.sk-abcdefgh12345678', dev_attrs)
        self.assertNotIn('veronica.diag.input.reasoning_opaque', dev_attrs)
        self.assertNotIn('reasoning_content', dev_attrs)
        lf = LangfuseV3Projection()
        extras = dict(lf.project_span_extras(dev_span))
        self.assertLessEqual(len(str(extras['langfuse.observation.input']).encode('utf-8')), 1024)
        # Dev resource name also redacted
        dev_res = dict(lf.project_resource(service_name='svc-sk-proj-1234567890abcdef', environment='dev', profile='dev_whitebox'))
        self.assertNotIn('sk-proj-1234567890abcdef', str(dev_res['service.name']))

    def test_ast_check_telemetry_never_reads_reasoning_content_or_thinking_delta(self) -> None:
        repo_root = Path(__file__).resolve().parents[2]
        telemetry_files = [
            repo_root / 'src' / 'veronica' / 'telemetry' / 'pipeline.py',
            repo_root / 'src' / 'veronica' / 'telemetry' / 'observers.py',
            repo_root / 'src' / 'veronica' / 'adapters' / 'otlp_codec.py',
            repo_root / 'src' / 'veronica' / 'adapters' / 'langfuse_projection.py',
            repo_root / 'src' / 'veronica' / 'adapters' / 'otlp_http_sink.py',
        ]
        for path in telemetry_files:
            tree = ast.parse(path.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and node.attr in ('reasoning_content', 'thinking_delta', 'reasoning_opaque'):
                    self.fail(f'Forbidden reasoning attribute access in {path.name}: .{node.attr}')

    def test_export_authorizer_bp03r2_and_sink_binding_checks(self) -> None:
        span_prod_src = _make_sample_span(source_id='runtime:real-prod-run-1')
        req_prod_src = _make_auth_req(span_prod_src, destination_id='local_test')

        self.assertFalse(DenyAllExportAuthorizer().authorize_export(req_prod_src).allowed)

        proto_auth = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('local_test',),
            policy_version='v1',
            local_dev_prototype_opt_in=True,
        )
        # Non-synthetic runtime source DENIED even with prototype opt-in
        self.assertEqual(proto_auth.authorize_export(req_prod_src).reason, 'denied_non_synthetic_prototype_source')

        # Synthetic source targeting PUBLIC destination DENIED (P0-1)
        span_syn = _make_sample_span(source_id='test:run-2')
        req_pub = _make_auth_req(span_syn, destination_id='local_test', destination_is_local_or_private=False)
        self.assertEqual(proto_auth.authorize_export(req_pub).reason, 'denied_prototype_public_destination_forbidden')

        # Arbitrary unregistered governance refs DENIED (P0-2)
        req_fake_ref = _make_auth_req(span_syn, elig_ref='arbitrary-non-empty')
        self.assertFalse(proto_auth.authorize_export(req_fake_ref).allowed)

        # Restrictive parent_allowed=False cannot be widened
        req_parent_denied = _make_auth_req(span_syn, parent_allowed=False)
        self.assertFalse(proto_auth.authorize_export(req_parent_denied).allowed)

        # Sink-side binding check: pairing Span B with Span A's approved auth_request MUST FAIL CLOSED (P0-2)!
        mem = InMemoryTelemetrySink(destination_id='local_test', authorizer=proto_auth)
        span_a = _make_sample_span(source_id='test:run-a')
        span_b = _make_sample_span(source_id='runtime:secret-prod')
        req_a = _make_auth_req(span_a, destination_id='local_test')
        self.assertTrue(mem.emit(span_a, auth_request=req_a))
        self.assertFalse(mem.emit(span_b, auth_request=req_a))
        self.assertEqual(len(mem.snapshot()), 1)

        # P0-2 exact structural digest: same source/profile with added empty-attr link OR swapped event attr ownership
        # OR parentSpanId presence MUST produce a DIFFERENT field_set_digest and fail-closed reject!
        base_sp = project_span(
            trace_id=span_a.trace_id, span_id=span_a.span_id, parent_span_id=span_a.parent_span_id,
            name='veronica.tool.exec', stage='tool.exec', kind='internal', observation_type='span',
            start_time_unix_nano=1000, end_time_unix_nano=2000, status_code='ok', level='DEFAULT',
            status_message='', anomaly_code='', code_anchor='', profile='prod_zero_pii',
            is_root=False, tenant_bucket='tb', source_id='test:struct', source_cut='cut:1',
            raw_events=[('veronica.plan.updated', 1100, {'veronica.step': 1}), ('veronica.completion.gate', 1200, {})],
        )
        linked_sp = project_span(
            trace_id=span_a.trace_id, span_id=span_a.span_id, parent_span_id=span_a.parent_span_id,
            name='veronica.tool.exec', stage='tool.exec', kind='internal', observation_type='span',
            start_time_unix_nano=1000, end_time_unix_nano=2000, status_code='ok', level='DEFAULT',
            status_message='', anomaly_code='', code_anchor='', profile='prod_zero_pii',
            is_root=False, tenant_bucket='tb', source_id='test:struct', source_cut='cut:1',
            raw_events=[('veronica.plan.updated', 1100, {'veronica.step': 1}), ('veronica.completion.gate', 1200, {})],
            raw_links=[SpanLink(generate_trace_id(), generate_span_id(), ())],
        )
        swapped_ev_sp = project_span(
            trace_id=span_a.trace_id, span_id=span_a.span_id, parent_span_id=span_a.parent_span_id,
            name='veronica.tool.exec', stage='tool.exec', kind='internal', observation_type='span',
            start_time_unix_nano=1000, end_time_unix_nano=2000, status_code='ok', level='DEFAULT',
            status_message='', anomaly_code='', code_anchor='', profile='prod_zero_pii',
            is_root=False, tenant_bucket='tb', source_id='test:struct', source_cut='cut:1',
            raw_events=[('veronica.plan.updated', 1100, {}), ('veronica.completion.gate', 1200, {'veronica.step': 1})],
        )
        req_base = _make_auth_req(base_sp, destination_id='local_test')
        self.assertFalse(mem.emit(linked_sp, auth_request=req_base))
        self.assertFalse(mem.emit(swapped_ev_sp, auth_request=req_base))

    def test_env_builder_never_mints_synthetic_source_or_bleeds_langfuse_creds(self) -> None:
        collector = _MockOtlpCollector()
        try:
            # 1. Prototype opt-in MUST NOT rewrite ordinary runtime source_prefix or auto-mint refs (P0-1)!
            env_proto = {
                'VERONICA_OTLP_EXPORT_ENABLED': 'true',
                'VERONICA_OTLP_ENDPOINT': collector.url,
                'VERONICA_OTLP_PROJECTION': 'langfuse_v4',
                'VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP': 'true',
                'VERONICA_OTLP_ALLOW_LOOPBACK': 'true',
                'VERONICA_OTLP_PROTOTYPE_LOCAL_OPT_IN': 'true',
                'VERONICA_LANGFUSE_PUBLIC_KEY': 'pk-lf-secret',
                'VERONICA_LANGFUSE_SECRET_KEY': 'sk-lf-secret',
            }
            with mock.patch.dict(os.environ, env_proto, clear=True):
                pipe = build_telemetry_pipeline_from_env()
            try:
                sink_cfg_v4 = pipe.sink._cfg  # type: ignore[attr-defined]
                self.assertEqual(sink_cfg_v4.projection, 'langfuse_v4')
                self.assertEqual(sink_cfg_v4.langfuse_ingestion_version, '4')
                self.assertIsNotNone(sink_cfg_v4.basic_user)
                self.assertIsNotNone(sink_cfg_v4.basic_password)
                h = pipe.start_run(run_id='real-business-1', tenant_id='t1')
                self.assertTrue(h.source_id.startswith('runtime:'))
                pipe.record_span(h, name='veronica.llm.generation', stage='llm.generation')
                pipe.finish_run(h)
                pipe.flush(timeout_seconds=1.0)
                self.assertEqual(len(collector.requests), 0, msg='Ordinary runtime run must send ZERO bytes under prototype opt-in')
            finally:
                pipe.close()

            # 2. Switching projection=standard MUST NOT inherit VERONICA_LANGFUSE_* credentials or ingestion version (P1-10)!
            env_std = {
                'VERONICA_OTLP_EXPORT_ENABLED': 'true',
                'VERONICA_OTLP_ENDPOINT': collector.url,
                'VERONICA_OTLP_PROJECTION': 'standard',
                'VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP': 'true',
                'VERONICA_OTLP_ALLOW_LOOPBACK': 'true',
                'VERONICA_LANGFUSE_PUBLIC_KEY': 'pk-lf-secret',
                'VERONICA_LANGFUSE_SECRET_KEY': 'sk-lf-secret',
                'VERONICA_LANGFUSE_INGESTION_VERSION': '4',
            }
            with mock.patch.dict(os.environ, env_std, clear=True):
                pipe_std = build_telemetry_pipeline_from_env()
            try:
                sink_cfg = pipe_std.sink._cfg  # type: ignore[attr-defined]
                self.assertIsNone(sink_cfg.basic_user)
                self.assertIsNone(sink_cfg.basic_password)
                self.assertEqual(sink_cfg.langfuse_ingestion_version, '')
            finally:
                pipe_std.close()
        finally:
            collector.close()


class TestOtlpEgressPolicyAndSink(unittest.TestCase):
    def test_egress_policy_strict_cidrs_mixed_http_ips_and_config_header_validation(self) -> None:
        sec = _RedactedSecret('super-secret-token-xyz')
        self.assertEqual(repr(sec), '<redacted>')
        self.assertEqual(str(sec), '<redacted>')

        # Reject empty, wildcard, public, and IMDS CIDRs at construction (P0-5)
        for bad_cidrs in (
            (),
            ('0.0.0.0/0',),
            ('93.184.0.0/16',),
            ('169.254.0.0/16',),
            ('169.254.169.254/32',),
        ):
            with self.assertRaises(ValueError, msg=f'Should reject bad private CIDRs: {bad_cidrs}'):
                OtlpEgressPolicy(
                    allowed_host='langfuse',
                    allowed_port=3000,
                    allowed_path='/api/public/otel/v1/traces',
                    allow_insecure_local_http=True,
                    allowed_private_cidrs=bad_cidrs,
                    allow_public_https=False,
                )

        # Reject mixed public + private IPs for BOTH HTTP and HTTPS (P0-5)
        pol_http = OtlpEgressPolicy(
            allowed_host='langfuse',
            allowed_port=3000,
            allowed_path='/v1/traces',
            allow_insecure_local_http=True,
            allowed_private_cidrs=('172.30.240.0/24',),
            allow_public_https=False,
        )
        with self.assertRaises(OtlpEgressError) as cm_http:
            pol_http.resolve_with_ips('http://langfuse:3000/v1/traces', ['172.30.240.10', '93.184.216.34'])
        self.assertEqual(cm_http.exception.code, 'otlp-dns-mixed-public-private-blocked')

        pol_https = OtlpEgressPolicy(
            allowed_host='otlp.example.com',
            allowed_port=443,
            allowed_path='/v1/traces',
            allow_insecure_local_http=False,
            allowed_private_cidrs=('172.30.240.0/24',),
            allow_public_https=True,
        )
        with self.assertRaises(OtlpEgressError) as cm_https:
            pol_https.resolve_with_ips('https://otlp.example.com/v1/traces', ['172.30.240.10', '93.184.216.34'])
        self.assertEqual(cm_https.exception.code, 'otlp-dns-mixed-public-private-blocked')

        # Direct OtlpHttpSinkConfig constructor validates extra_headers AND redacts values in repr (P1-10)
        with self.assertRaises(ValueError):
            OtlpHttpSinkConfig(
                endpoint='http://langfuse:3000/v1/traces',
                destination_id='d1',
                egress_policy=pol_http,
                extra_headers=(('Authorization', 'Bearer hijack'),),
            )
        with self.assertRaises(ValueError):
            OtlpHttpSinkConfig(
                endpoint='http://langfuse:3000/v1/traces',
                destination_id='d1',
                egress_policy=pol_http,
                extra_headers=(('X-Custom', 'val\r\nInjected: 1'),),
            )
        valid_cfg = OtlpHttpSinkConfig(
            endpoint='http://langfuse:3000/v1/traces',
            destination_id='d1',
            egress_policy=pol_http,
            extra_headers=(('X-Custom-Token', 'secret-header-value-999'),),
        )
        self.assertNotIn('secret-header-value-999', repr(valid_cfg))

    def test_mixed_batch_partial_revocation_and_post_413_split_revocation(self) -> None:
        # Authorizer revocable per source_id
        revoked_sources: set[str] = set()

        class _PerSourceAuth:
            def authorize_export(self, req: ExportAuthRequest) -> ExportAuthDecision:
                if req.source_id in revoked_sources:
                    return ExportAuthDecision(False, 'denied', 'denied_revoked', req.policy_version)
                return ExportAuthDecision(True, 'eligible_and_allowed', 'ok', req.policy_version)

        auth = _PerSourceAuth()
        stage = {'count': 0}

        def _handler(rec, _h):
            stage['count'] += 1
            if stage['count'] == 1:
                # First attempt hits 413; revoke source_b RIGHT BEFORE second half retries!
                revoked_sources.add('test:split-b')
                return 413, {}, b'too large'
            return 200, {'Content-Type': 'application/json'}, b'{}'

        collector = _MockOtlpCollector(handler_fn=_handler)
        try:
            # 1. Mixed-batch partial revocation during DNS: revoke source A, source B still transmits cleanly!
            def _dns_revoke_a(host, port, type=socket.SOCK_STREAM):  # noqa: A002
                revoked_sources.add('test:mixed-a')
                return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', port))]

            collector_mix = _MockOtlpCollector()
            try:
                cfg_m = _make_local_sink_cfg(
                    f'http://localhost:{collector_mix.port}/api/public/otel/v1/traces',
                    host='localhost',
                    port=collector_mix.port,
                    flush_interval_seconds=0.08,
                )
                sink_m = OtlpHttpJsonSink(cfg_m, authorizer=auth, resolver=_dns_revoke_a)
                try:
                    sp_a = _make_sample_span(source_id='test:mixed-a')
                    sp_b = _make_sample_span(source_id='test:mixed-b')
                    self.assertTrue(sink_m.emit(sp_a, auth_request=_make_auth_req(sp_a)))
                    self.assertTrue(sink_m.emit(sp_b, auth_request=_make_auth_req(sp_b)))
                    self.assertTrue(sink_m.flush(timeout_seconds=1.5))
                    # Only span B appeared on the wire; span A sent ZERO bytes!
                    wire_spans = [
                        sp
                        for r in collector_mix.requests
                        for rs in json.loads(r['body'])['resourceSpans']
                        for ss in rs['scopeSpans']
                        for sp in ss['spans']
                    ]
                    self.assertEqual([s['spanId'] for s in wire_spans], [sp_b.span_id])
                    self.assertGreaterEqual(sink_m.stats()['dropped_auth_revoked_total'], 1)
                finally:
                    sink_m.close()
            finally:
                collector_mix.close()

            # 2. Post-413-split revocation: split-a exported, split-b revoked after 413 -> NEVER sent in split retry!
            cfg_s = _make_local_sink_cfg(collector.url, port=collector.port, flush_interval_seconds=0.08)
            sink_s = OtlpHttpJsonSink(cfg_s, authorizer=auth)
            try:
                sa = _make_sample_span(source_id='test:split-a')
                sb = _make_sample_span(source_id='test:split-b')
                sink_s.emit(sa, auth_request=_make_auth_req(sa))
                sink_s.emit(sb, auth_request=_make_auth_req(sb))
                self.assertTrue(sink_s.flush(timeout_seconds=1.5))
                # Request 1 was the 413 batch; Request 2 was split-a ONLY; NO Request 3 for split-b!
                self.assertEqual(len(collector.requests), 2)
                ok_spans = json.loads(collector.requests[1]['body'])['resourceSpans'][0]['scopeSpans'][0]['spans']
                self.assertEqual([s['spanId'] for s in ok_spans], [sa.span_id])
                self.assertGreaterEqual(sink_s.stats()['dropped_auth_revoked_total'], 1)
            finally:
                sink_s.close()
        finally:
            collector.close()

    def test_conservative_byte_accounting_and_tenant_byte_quota(self) -> None:
        class _DummyThread:
            def __init__(self, *args, **kwargs):
                pass

            def start(self) -> None:
                return None

            def join(self, timeout=None) -> None:
                return None

        # Span with large string array MUST be caught by conservative UTF-8 byte cap (P1-7)
        big_arr_span = _make_sample_span(
            profile='dev_whitebox',
            raw_attrs={
                'veronica.diag.input.arr': tuple('你' * 80 for _ in range(16)),  # ~3.8 KiB UTF-8
            },
        )
        self.assertGreater(big_arr_span.estimated_bytes(), 3000)

        cfg = _make_local_sink_cfg(
            'http://127.0.0.1:19999/api/public/otel/v1/traces',
            port=19999,
            profile='dev_whitebox',
            max_span_bytes=2200,
            max_queue_spans=10,
            max_queue_bytes=16000,
            max_queued_bytes_per_tenant=3800,
        )
        auth = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('local_test',),
            local_dev_prototype_opt_in=True,
            allow_dev_whitebox=True,
        )
        sink = OtlpHttpJsonSink(cfg, authorizer=auth, thread_factory=_DummyThread)
        try:
            self.assertFalse(sink.emit(big_arr_span, auth_request=_make_auth_req(big_arr_span)))
            self.assertEqual(sink.stats()['dropped_oversized_total'], 1)

            # Two ~1000-byte spans from tenant A fit in 2200B per-tenant byte cap; third drops by tenant quota,
            # while tenant B still gets admitted!
            small_a1 = _make_sample_span(profile='dev_whitebox', tenant_bucket='ta', source_id='test:ta1', raw_attrs={'veronica.diag.input.x': 'x' * 500})
            small_a2 = _make_sample_span(profile='dev_whitebox', tenant_bucket='ta', source_id='test:ta2', raw_attrs={'veronica.diag.input.x': 'x' * 500})
            small_a3 = _make_sample_span(profile='dev_whitebox', tenant_bucket='ta', source_id='test:ta3', raw_attrs={'veronica.diag.input.x': 'x' * 500})
            small_b1 = _make_sample_span(profile='dev_whitebox', tenant_bucket='tb', source_id='test:tb1', raw_attrs={'veronica.diag.input.x': 'x' * 500})
            self.assertTrue(sink.emit(small_a1, auth_request=_make_auth_req(small_a1)))
            self.assertTrue(sink.emit(small_a2, auth_request=_make_auth_req(small_a2)))
            self.assertFalse(sink.emit(small_a3, auth_request=_make_auth_req(small_a3)))
            self.assertEqual(sink.stats()['dropped_tenant_quota_total'], 1)
            self.assertTrue(sink.emit(small_b1, auth_request=_make_auth_req(small_b1)))
        finally:
            sink.close(timeout_seconds=0.1)

    def test_http_classification_malformed_200_403_httpdate_429_and_multilevel_413(self) -> None:
        scripted: list[tuple[int, dict[str, str], bytes]] = []

        def _handler(rec, _h):
            if scripted:
                return scripted.pop(0)
            return 200, {'Content-Type': 'application/json'}, b'{}'

        collector = _MockOtlpCollector(handler_fn=_handler)
        try:
            auth = PrototypeDeploymentExportAuthorizer(
                allowed_destination_ids=('local_test',), local_dev_prototype_opt_in=True
            )
            cfg = _make_local_sink_cfg(
                collector.url,
                port=collector.port,
                breaker_failure_threshold=2,
                breaker_base_backoff_seconds=0.06,
                breaker_max_backoff_seconds=0.2,
                breaker_auth_cooldown_seconds=0.12,
                max_retry_after_seconds=0.12,
                flush_interval_seconds=0.03,
            )
            sink = OtlpHttpJsonSink(cfg, authorizer=auth)
            try:
                # 1. Malformed HTTP 200 JSON body -> counted as failure, NOT silent success (P1-11)
                scripted.append((200, {}, b'<html>not json</html>'))
                s1 = _make_sample_span(source_id='test:bad200')
                sink.emit(s1, auth_request=_make_auth_req(s1))
                sink.flush(timeout_seconds=1.5)
                self.assertEqual(sink.stats()['spans_exported_total'], 0)
                self.assertEqual(sink.stats()['export_failures_total'], 1)

                # 2. Multi-level 413 split: 4 spans -> 413 -> 2+2 (first 2 -> 413 -> 1+1 ok, second 2 -> ok)
                scripted.extend([
                    (413, {}, b'too large'),
                    (413, {}, b'still large'),
                    (200, {}, b'{}'),
                    (200, {}, b'{}'),
                    (200, {}, b'{}'),
                ])
                for i in range(4):
                    sp = _make_sample_span(source_id=f'test:413m-{i}')
                    sink.emit(sp, auth_request=_make_auth_req(sp))
                sink.flush(timeout_seconds=1.5)
                self.assertEqual(sink.stats()['spans_exported_total'], 4)

                # 3. 403 opens auth cooldown breaker
                scripted.append((403, {}, b'forbidden'))
                sp403 = _make_sample_span(source_id='test:403')
                sink.emit(sp403, auth_request=_make_auth_req(sp403))
                sink.flush(timeout_seconds=1.5)
                self.assertEqual(sink.stats()['circuit_open'], 1)
                self.assertEqual(sink.stats()['export_auth_errors_total'], 1)
                time.sleep(0.15)
                scripted.append((200, {}, b'{}'))
                sp_rec = _make_sample_span(source_id='test:rec403')
                sink.emit(sp_rec, auth_request=_make_auth_req(sp_rec))
                sink.flush(timeout_seconds=1.5)
                self.assertEqual(sink.stats()['circuit_open'], 0)

                # 4. 429 with RFC 7231 HTTP-date Retry-After
                future_dt = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=5), usegmt=True)
                scripted.append((429, {'Retry-After': future_dt}, b'rate limited'))
                sp429 = _make_sample_span(source_id='test:429-date')
                sink.emit(sp429, auth_request=_make_auth_req(sp429))
                sink.flush(timeout_seconds=1.5)
                self.assertEqual(sink.stats()['circuit_open'], 1)
                time.sleep(0.15)
                scripted.append((200, {}, b'{}'))
                sp_ok = _make_sample_span(source_id='test:429-ok')
                sink.emit(sp_ok, auth_request=_make_auth_req(sp_ok))
                sink.flush(timeout_seconds=1.5)
                self.assertEqual(sink.stats()['circuit_open'], 0)
            finally:
                sink.close()
        finally:
            collector.close()

    def test_true_concurrent_race_thread_start_failure_triggers_finalizer_without_deadlock(self) -> None:
        """True Scenario #9 race: lc.close() runs WHILE emit() holds lease and Thread.start() fails!"""
        finalizer_ran = threading.Event()
        start_entered = threading.Event()
        proceed_fail = threading.Event()
        sink_ref: list[OtlpHttpJsonSink] = []

        def _finalizer() -> None:
            # Finalizer runs synchronously on the thread calling lease.release()!
            if sink_ref:
                sink_ref[0].close(timeout_seconds=0.2)
            finalizer_ran.set()

        lc = RuntimeLifecycleManager(finalizer=_finalizer)

        class _RacingFailThread:
            def __init__(self, *args, **kwargs):
                pass

            def start(self) -> None:
                start_entered.set()
                proceed_fail.wait(timeout=2.0)
                raise RuntimeError('simulated-os-thread-start-failure')

        cfg = _make_local_sink_cfg('http://127.0.0.1:19998/api/public/otel/v1/traces', port=19998)
        auth = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('local_test',), local_dev_prototype_opt_in=True
        )
        sink = OtlpHttpJsonSink(cfg, authorizer=auth, lifecycle=lc, thread_factory=_RacingFailThread)
        sink_ref.append(sink)

        emit_res = []
        t_emit = threading.Thread(
            target=lambda: emit_res.append(sink.emit(_make_sample_span(source_id='test:race'), auth_request=_make_auth_req(_make_sample_span(source_id='test:race'))))
        )
        # Use single span + matching auth_request
        sp = _make_sample_span(source_id='test:race')
        req = _make_auth_req(sp)
        t_emit = threading.Thread(target=lambda: emit_res.append(sink.emit(sp, auth_request=req)))
        t_emit.start()
        self.assertTrue(start_entered.wait(timeout=2.0))

        # Trigger lc.close() on another thread WHILE emit() is mid-Thread.start() holding the ONLY lease!
        t_close = threading.Thread(target=lambda: lc.close(drain_timeout_seconds=1.5))
        t_close.start()
        # Deterministic wait until lc enters DRAINING (no fixed sleep!).
        dl = time.monotonic() + 2.0
        while not lc.is_draining and time.monotonic() < dl:
            time.sleep(0.002)
        self.assertTrue(lc.is_draining)
        proceed_fail.set()

        t_emit.join(timeout=2.0)
        t_close.join(timeout=2.0)
        self.assertFalse(t_emit.is_alive(), msg='emit() deadlocked releasing lease into finalizer!')
        self.assertFalse(t_close.is_alive(), msg='lc.close() deadlocked!')
        self.assertEqual(emit_res, [False])
        self.assertTrue(finalizer_ran.is_set())
        self.assertEqual(lc.state(), 'CLOSED')

    def test_in_flight_slow_drip_body_stalled_tls_and_truncated_200_response(self) -> None:
        """Verifies P1-8 (slow-drip body + mid-TLS handshake abort within drain budget) and P1-11 (truncated HTTP 200)."""
        # 1. Real slow-drip HTTP body (headers sent immediately, then 1 byte every 25ms) aborted within drain budget!
        body_started = threading.Event()
        stop_drip = threading.Event()

        def _slow_drip_handler(rec, handler):
            try:
                handler.send_response(200)
                handler.send_header('Content-Type', 'application/json')
                handler.send_header('Content-Length', '100')
                handler.end_headers()
                handler.wfile.write(b'{')
                handler.wfile.flush()
                body_started.set()
                for _ in range(99):
                    if stop_drip.wait(timeout=0.025):
                        break
                    handler.wfile.write(b' ')
                    handler.wfile.flush()
            except OSError:
                pass
            return None

        collector_drip = _MockOtlpCollector(handler_fn=_slow_drip_handler)
        sink_ref: list[OtlpHttpJsonSink] = []
        try:
            lc = RuntimeLifecycleManager(finalizer=lambda: sink_ref[0].close(timeout_seconds=0.2) if sink_ref else None)
            cfg = _make_local_sink_cfg(
                collector_drip.url, port=collector_drip.port,
                read_timeout_seconds=5.0, shutdown_drain_budget_seconds=0.15,
            )
            auth = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('local_test',), local_dev_prototype_opt_in=True)
            sink = OtlpHttpJsonSink(cfg, authorizer=auth, lifecycle=lc)
            sink_ref.append(sink)
            sp = _make_sample_span(source_id='test:slow-drip')
            self.assertTrue(sink.emit(sp, auth_request=_make_auth_req(sp)))
            self.assertTrue(body_started.wait(timeout=2.0))
            t0 = time.monotonic()
            lc.close(drain_timeout_seconds=2.0)
            elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 1.0, msg=f'Slow-drip body held DRAINING for {elapsed:.2f}s')
            self.assertEqual(lc.state(), 'CLOSED')
        finally:
            stop_drip.set()
            collector_drip.close()

        # 2. Real mid-TLS-handshake stall (raw TCP server accepts and never responds with ServerHello) -> aborted!
        tls_accepted = threading.Event()
        stop_tls = threading.Event()
        srv_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv_sock.bind(('127.0.0.1', 0))
        tls_port = srv_sock.getsockname()[1]
        srv_sock.listen(5)

        def _stall_tls_server():
            try:
                srv_sock.settimeout(3.0)
                conn, _ = srv_sock.accept()
                tls_accepted.set()
                stop_tls.wait(timeout=5.0)
                conn.close()
            except OSError:
                pass

        t_tls = threading.Thread(target=_stall_tls_server, daemon=True)
        t_tls.start()
        sink_tls_ref: list[OtlpHttpJsonSink] = []
        try:
            lc_tls = RuntimeLifecycleManager(finalizer=lambda: sink_tls_ref[0].close(timeout_seconds=0.2) if sink_tls_ref else None)
            egress_tls = OtlpEgressPolicy(
                allowed_host='127.0.0.1', allowed_port=tls_port,
                allowed_path='/api/public/otel/v1/traces',
                allow_insecure_local_http=False,
                allowed_private_cidrs=('127.0.0.1/32',),
                allow_public_https=False,
                connect_timeout_seconds=5.0, read_timeout_seconds=5.0,
            )
            cfg_tls = OtlpHttpSinkConfig(
                endpoint=f'https://127.0.0.1:{tls_port}/api/public/otel/v1/traces',
                destination_id='local_tls', egress_policy=egress_tls,
                shutdown_drain_budget_seconds=0.15, flush_interval_seconds=0.03,
            )
            auth_tls = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('local_tls',), local_dev_prototype_opt_in=True)
            sink_tls = OtlpHttpJsonSink(cfg_tls, authorizer=auth_tls, lifecycle=lc_tls)
            sink_tls_ref.append(sink_tls)
            sp_tls = _make_sample_span(source_id='test:tls-stall')
            self.assertTrue(sink_tls.emit(sp_tls, auth_request=_make_auth_req(sp_tls, destination_id='local_tls')))
            self.assertTrue(tls_accepted.wait(timeout=2.0))
            t0 = time.monotonic()
            lc_tls.close(drain_timeout_seconds=2.0)
            elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 1.0, msg=f'Stalled TLS handshake held DRAINING for {elapsed:.2f}s')
            self.assertEqual(lc_tls.state(), 'CLOSED')
        finally:
            stop_tls.set()
            srv_sock.close()
            t_tls.join(timeout=2.0)

        # 3. P1-11: Truncated HTTP 200 response (Content-Length: 50, 0 bytes sent then closed) -> failure, NOT success!
        def _truncated_200_handler(rec, handler):
            try:
                handler.send_response(200)
                handler.send_header('Content-Type', 'application/json')
                handler.send_header('Content-Length', '50')
                handler.end_headers()
                handler.wfile.flush()
            except OSError:
                pass
            return None

        collector_trunc = _MockOtlpCollector(handler_fn=_truncated_200_handler)
        try:
            cfg_tr = _make_local_sink_cfg(collector_trunc.url, port=collector_trunc.port, flush_interval_seconds=0.03)
            auth_tr = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('local_test',), local_dev_prototype_opt_in=True)
            sink_tr = OtlpHttpJsonSink(cfg_tr, authorizer=auth_tr)
            try:
                sp_tr = _make_sample_span(source_id='test:trunc-200')
                self.assertTrue(sink_tr.emit(sp_tr, auth_request=_make_auth_req(sp_tr)))
                sink_tr.flush(timeout_seconds=1.5)
                self.assertEqual(sink_tr.stats()['spans_exported_total'], 0)
                self.assertGreaterEqual(sink_tr.stats()['export_failures_total'], 1)
            finally:
                sink_tr.close()
        finally:
            collector_trunc.close()

        # 4. P1-8 regression: drain with LONGER budget (2.0s) MUST NEVER extend a SHORTER in-flight HTTP deadline (0.12s)!
        hdr_entered = threading.Event()
        stop_hdr = threading.Event()

        def _stall_for_short_req(rec, handler):
            hdr_entered.set()
            stop_hdr.wait(timeout=3.0)
            return 200, {}, b'{}'

        collector_short = _MockOtlpCollector(handler_fn=_stall_for_short_req)
        sink_short_ref: list[OtlpHttpJsonSink] = []
        try:
            lc_short = RuntimeLifecycleManager(finalizer=lambda: sink_short_ref[0].close(timeout_seconds=0.2) if sink_short_ref else None)
            cfg_short = _make_local_sink_cfg(
                collector_short.url, port=collector_short.port,
                read_timeout_seconds=0.12,
                shutdown_drain_budget_seconds=2.0,  # MUCH longer than request deadline!
                flush_interval_seconds=0.03,
            )
            auth_short = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('local_test',), local_dev_prototype_opt_in=True)
            sink_short = OtlpHttpJsonSink(cfg_short, authorizer=auth_short, lifecycle=lc_short)
            sink_short_ref.append(sink_short)
            sp_short = _make_sample_span(source_id='test:short-dl')
            self.assertTrue(sink_short.emit(sp_short, auth_request=_make_auth_req(sp_short)))
            self.assertTrue(hdr_entered.wait(timeout=2.0))
            t0 = time.monotonic()
            lc_short.close(drain_timeout_seconds=3.0)
            elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 0.7, msg=f'Drain extended shorter HTTP deadline ({elapsed:.2f}s vs 0.12s)!')
            self.assertEqual(lc_short.state(), 'CLOSED')
        finally:
            stop_hdr.set()
            collector_short.close()

    def test_mixed_batch_mid_loop_expiry_and_safe_span_scope_and_5000_active_runs(self) -> None:
        """Covers P0-3 (true post-DNS final-pass mid-loop TTL expiry), P1-1 (safe_span_scope), and P1-6 (4200 active runs)."""
        # 1. P0-3: Item A is VALID at the start of the FINAL post-DNS/pre-dial pass, then expires DURING Item B's check
        #    in THAT SAME final pass -> earliest_exp loop check catches expiry and sends ONLY Item B!
        collector = _MockOtlpCollector()
        try:
            dns_completed = {'done': False}
            final_a_expiry = {'ts': 0.0}
            trace_log = {'post_dns_a_allowed': 0, 'post_dns_a_expired': 0, 'post_dns_b_slept': 0}

            def _marker_dns(host, port, type=socket.SOCK_STREAM):  # noqa: A002
                dns_completed['done'] = True
                # Arm A's expiry right after DNS completes so A is VALID at start of final pre-dial pass!
                final_a_expiry['ts'] = time.monotonic() + 0.025
                return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', port))]

            class _ExpiringBatchAuth:
                def authorize_export(self, req: ExportAuthRequest) -> ExportAuthDecision:
                    now = time.monotonic()
                    if req.source_id == 'test:exp-a':
                        if not dns_completed['done']:
                            return ExportAuthDecision(True, 'eligible_and_allowed', 'ok', req.policy_version, now + 10.0)
                        exp = final_a_expiry['ts']
                        if now < exp:
                            trace_log['post_dns_a_allowed'] += 1
                            return ExportAuthDecision(True, 'eligible_and_allowed', 'ok', req.policy_version, exp)
                        trace_log['post_dns_a_expired'] += 1
                        return ExportAuthDecision(False, 'denied', 'denied_expired', req.policy_version, exp)
                    if req.source_id == 'test:exp-b':
                        if dns_completed['done'] and trace_log['post_dns_b_slept'] == 0:
                            trace_log['post_dns_b_slept'] += 1
                            # Sleep past A's expiry DURING B's check in the FINAL post-DNS pass!
                            time.sleep(0.045)
                        return ExportAuthDecision(True, 'eligible_and_allowed', 'ok', req.policy_version, now + 10.0)
                    return ExportAuthDecision(False, 'denied', 'unknown', req.policy_version)

            cfg = _make_local_sink_cfg(
                f'http://localhost:{collector.port}/api/public/otel/v1/traces',
                host='localhost',
                port=collector.port,
                flush_interval_seconds=0.06,
            )
            sink = OtlpHttpJsonSink(cfg, authorizer=_ExpiringBatchAuth(), resolver=_marker_dns)
            try:
                sa = _make_sample_span(source_id='test:exp-a')
                sb = _make_sample_span(source_id='test:exp-b')
                self.assertTrue(sink.emit(sa, auth_request=_make_auth_req(sa)))
                self.assertTrue(sink.emit(sb, auth_request=_make_auth_req(sb)))
                self.assertTrue(sink.flush(timeout_seconds=2.0))
                # Prove A WAS allowed at start of final pre-dial pass AND caught by earliest_exp re-filter!
                self.assertEqual(trace_log['post_dns_a_allowed'], 1)
                self.assertGreaterEqual(trace_log['post_dns_a_expired'], 1)
                self.assertEqual(trace_log['post_dns_b_slept'], 1)
                wire_ids = [
                    sp['spanId']
                    for r in collector.requests
                    for rs in json.loads(r['body'])['resourceSpans']
                    for ss in rs['scopeSpans']
                    for sp in ss['spans']
                ]
                self.assertNotIn(sa.span_id, wire_ids, msg='Expired Item A must NOT be sent on wire!')
                self.assertIn(sb.span_id, wire_ids)
            finally:
                sink.close()
        finally:
            collector.close()

        # 2. P1-1: safe_span_scope guarantees business runs strictly once & pathological __str__ exception propagates!
        class _BrokenScopePipe:
            enabled = True

            def span_scope(self, *args, **kwargs):
                raise RuntimeError('telemetry-scope-init-exploded')

        class _PathologicalError(RuntimeError):
            def __str__(self) -> str:
                raise ValueError('broken-str')

        h = TelemetryPipeline(config=TelemetryConfig(enabled=True)).start_run(run_id='p11', tenant_id='t1')
        runs = 0
        with safe_span_scope(_BrokenScopePipe(), h, name='veronica.tool.exec', stage='tool.exec'):
            runs += 1
        self.assertEqual(runs, 1)

        # Pathological exception __str__ inside real span_scope must still propagate original _PathologicalError!
        mem = InMemoryTelemetrySink(destination_id='mem')
        auth_ok = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('mem',), local_dev_prototype_opt_in=True)
        real_pipe = TelemetryPipeline(
            config=TelemetryConfig(enabled=True), sink=mem, authorizer=auth_ok,
            default_export_eligibility_ref='proto:elig:e2e', default_handling_decision_ref='proto:hand:e2e',
            default_operation_auth_ref='proto:oad:e2e', source_prefix='test:',
        )
        h_real = real_pipe.start_run(run_id='p11-err', tenant_id='t1')
        with self.assertRaises(_PathologicalError):
            with safe_span_scope(real_pipe, h_real, name='veronica.tool.exec', stage='tool.exec'):
                raise _PathologicalError()

        # 3. P1-6: >4096 concurrent active runs NEVER evict active runs or allow duplicate finish_run!
        handles = [real_pipe.start_run(run_id=f'mass-{i}', tenant_id='t1') for i in range(4200)]
        first_h = handles[0]
        self.assertIsNotNone(real_pipe.record_span(first_h, name='veronica.tool.exec', stage='tool.exec'))
        self.assertIsNotNone(real_pipe.finish_run(first_h))
        self.assertIsNone(real_pipe.finish_run(first_h))  # duplicate finish always blocked!
        self.assertIsNone(real_pipe.record_span(first_h, name='veronica.tool.exec', stage='tool.exec'))  # late span blocked!

    def test_pipeline_nested_parent_handle_and_late_span_rejection(self) -> None:
        mem = InMemoryTelemetrySink(destination_id='mem')
        auth = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('mem',), local_dev_prototype_opt_in=True
        )
        pipe = TelemetryPipeline(
            config=TelemetryConfig(enabled=True, max_spans_per_run=4),
            sink=mem,
            authorizer=auth,
            default_export_eligibility_ref='proto:elig:e2e',
            default_handling_decision_ref='proto:hand:e2e',
            default_operation_auth_ref='proto:oad:e2e',
            source_prefix='test:',
        )
        parent_h = pipe.start_run(run_id='parent-1', tenant_id='t1')
        child_h = pipe.start_run(run_id='child-1', tenant_id='t1', parent_handle=parent_h)
        pipe.finish_run(child_h)
        # Late span after child finalized MUST be rejected (P1-6)
        self.assertIsNone(pipe.record_span(child_h, name='veronica.tool.exec', stage='tool.exec'))
        pipe.finish_run(parent_h)

        snaps = mem.snapshot()
        self.assertEqual(len(snaps), 2)
        child_sp = next(s for s in snaps if s.span_id == child_h.root_span_id)
        self.assertEqual(child_sp.parent_span_id, parent_h.root_span_id)
        self.assertFalse(child_sp.is_root)

    def test_isolated_stream_iterator_concurrent_close_and_throw_generator_exit(self) -> None:
        h = TelemetryPipeline(config=TelemetryConfig(enabled=True)).start_run(run_id='iso-race', tenant_id='t1')
        inside_next = threading.Event()
        allow_yield = threading.Event()
        finalized: list[tuple[str, object]] = []

        def _slow_gen():
            inside_next.set()
            allow_yield.wait(timeout=2.0)
            yield 1
            yield 2

        it = IsolatedStreamIterator(
            _slow_gen,
            trace_handle=h,
            on_finalize=lambda st, e: finalized.append((st, e)),
        )
        t_next = threading.Thread(target=lambda: next(it))
        t_next.start()
        self.assertTrue(inside_next.wait(timeout=2.0))
        # Call close() concurrently while t_next owns _ctx (P1-4)
        it.close()
        self.assertEqual(finalized, [])  # Deferred until owning thread exits _ctx!
        allow_yield.set()
        t_next.join(timeout=2.0)
        # Owning thread completed deferred close and invoked on_finalize strictly ONCE!
        self.assertEqual(len(finalized), 1)
        self.assertEqual(finalized[0][0], 'closed')

        # Second concurrent close() while deferred _inner.close() is ALREADY running MUST NOT lose finalize (P1-4)!
        in_close = threading.Event()
        allow_close_exit = threading.Event()
        finalized_twice: list[tuple[str, object]] = []

        def _blocking_close_gen():
            try:
                inside_next.set()
                allow_yield.wait(timeout=2.0)
                yield 1
                yield 2
            finally:
                in_close.set()
                allow_close_exit.wait(timeout=2.0)

        inside_next.clear()
        allow_yield.clear()
        it3 = IsolatedStreamIterator(
            _blocking_close_gen, trace_handle=h, on_finalize=lambda st, e: finalized_twice.append((st, e))
        )
        t_n3 = threading.Thread(target=lambda: next(it3))
        t_n3.start()
        self.assertTrue(inside_next.wait(timeout=2.0))
        it3.close()  # 1st concurrent close -> defers to t_n3
        allow_yield.set()
        self.assertTrue(in_close.wait(timeout=2.0))  # t_n3 is now INSIDE _inner.close()!
        it3.close()  # 2nd concurrent close DURING _inner.close() -> must NOT steal _finalized!
        allow_close_exit.set()
        t_n3.join(timeout=2.0)
        self.assertEqual(len(finalized_twice), 1)
        self.assertEqual(finalized_twice[0][0], 'closed')

        # throw(GeneratorExit()) classifies as 'cancelled' (not 'error')
        finalized.clear()
        it2 = IsolatedStreamIterator(lambda: (x for x in (1, 2)), trace_handle=h, on_finalize=lambda st, e: finalized.append((st, e)))
        self.assertEqual(next(it2), 1)
        with self.assertRaises(GeneratorExit):
            it2.throw(GeneratorExit())
        self.assertEqual(len(finalized), 1)
        self.assertEqual(finalized[0][0], 'cancelled')

    def test_composite_sink_independent_fault_and_auth_isolation(self) -> None:
        auth_a = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('sink_a',), local_dev_prototype_opt_in=True)
        auth_b = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('sink_b',), local_dev_prototype_opt_in=True)
        sink_a = InMemoryTelemetrySink(destination_id='sink_a', authorizer=auth_a)
        sink_b = InMemoryTelemetrySink(destination_id='sink_b', authorizer=auth_b)

        class _ExplodingSink:
            destination_id = 'sink_boom'
            is_local_or_private_only = True

            def emit(self, span, *, auth_request):
                raise RuntimeError('boom')

            def flush(self, timeout_seconds=1.0):
                raise RuntimeError('boom')

            def close(self, timeout_seconds=0.5):
                raise RuntimeError('boom')

            def stats(self):
                raise RuntimeError('boom')

        comp = CompositeTelemetrySink([sink_a, _ExplodingSink(), sink_b])
        pipe = TelemetryPipeline(
            config=TelemetryConfig(enabled=True),
            sink=comp,
            default_export_eligibility_ref='proto:elig:e2e',
            default_handling_decision_ref='proto:hand:e2e',
            default_operation_auth_ref='proto:oad:e2e',
            source_prefix='test:',
        )
        h = pipe.start_run(run_id='comp-1', tenant_id='t1')
        pipe.record_span(h, name='veronica.tool.exec', stage='tool.exec')
        self.assertEqual(len(sink_a.snapshot()), 1)
        self.assertEqual(len(sink_b.snapshot()), 1)

        auth_a.revoke()
        pipe.record_span(h, name='veronica.tool.exec', stage='tool.exec')
        self.assertEqual(len(sink_a.snapshot()), 1)
        self.assertEqual(len(sink_b.snapshot()), 2)
        pipe.close()

    def test_observer_bridge_never_swallows_inner_observer_errors(self) -> None:
        mem = InMemoryTelemetrySink(destination_id='mem')
        auth = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('mem',), local_dev_prototype_opt_in=True)
        pipe = TelemetryPipeline(
            config=TelemetryConfig(enabled=True),
            sink=mem,
            authorizer=auth,
            default_export_eligibility_ref='proto:elig:e2e',
            default_handling_decision_ref='proto:hand:e2e',
            default_operation_auth_ref='proto:oad:e2e',
            source_prefix='test:',
        )
        h = pipe.start_run(run_id='obs-1', tenant_id='t1')

        def _failing_business_observer(ev):
            raise RuntimeError('business-observer-failure')

        wrapped = compose_telemetry_observer(pipe, h, _failing_business_observer)
        assert wrapped is not None
        with self.assertRaisesRegex(RuntimeError, 'business-observer-failure'):
            wrapped({'kind': 'context.compacted', 'tier': 'L1_micro'})

        seen = []
        broken_pipe = mock.Mock(spec=TelemetryPipeline)
        broken_pipe.enabled = True
        broken_pipe.record_span.side_effect = RuntimeError('telemetry-boom')
        wrapped_ok = compose_telemetry_observer(broken_pipe, h, lambda ev: seen.append(ev['kind']))
        assert wrapped_ok is not None
        wrapped_ok({'kind': 'loop.fallback_summary'})
        self.assertEqual(seen, ['loop.fallback_summary'])

    def test_dev_whitebox_blocks_json_dict_unicode_credentials_end_to_end_wire(self) -> None:
        """Regression for P1-1: JSON/dict/unicode-escaped secrets must NEVER reach final OTLP wire JSON."""
        mem = InMemoryTelemetrySink(destination_id='mem_dev')
        auth = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('mem_dev',),
            local_dev_prototype_opt_in=True,
            allow_dev_whitebox=True,
        )
        pipe = TelemetryPipeline(
            config=TelemetryConfig(enabled=True, profile='dev_whitebox'),
            sink=mem,
            authorizer=auth,
            default_export_eligibility_ref='proto:elig:e2e',
            default_handling_decision_ref='proto:hand:e2e',
            default_operation_auth_ref='proto:oad:e2e',
            source_prefix='test:',
        )
        h = pipe.start_run(run_id='dev-sec-1', tenant_id='tenant-sec')
        secret_payloads = (
            '{"password":"SYNTHETIC_VALUE_1"}',
            '{"api_key":"SYNTHETIC_VALUE_2"}',
            '{"secret":"SYNTHETIC_VALUE_3"}',
            "{'api_key': 'SYNTHETIC_VALUE_4'}",
            '{"nested":{"\\u0070assword":"SYNTHETIC_VALUE_5"}}',
            '{"token":"SYNTHETIC_VALUE_6"}',
            'error: {"\\u0070assword":"SYNTHETIC_VALUE_7"}',
            "prefix {'\\x73ecret': 'SYNTHETIC_VALUE_8'} suffix",
            'prefix {"\\u0072easoning_content":"SYNTHETIC_VALUE_9"}',
        )
        for idx, payload_txt in enumerate(secret_payloads):
            pipe.record_span(
                h,
                name='veronica.tool.exec',
                stage='tool.exec',
                status_code='error',
                level='ERROR',
                status_message=payload_txt,
                attrs={
                    'veronica.diag.error.summary': payload_txt,
                    'veronica.diag.output.summary': payload_txt,
                    'veronica.diag.input.summary': f'benign max_tokens=256 total_tokens=42 item={idx}',
                },
            )
        pipe.finish_run(h)
        lf = LangfuseV3Projection()
        pairs = [(sp, lf.project_span_extras(sp)) for sp in mem.snapshot()]
        wire = json.dumps(encode_otlp_trace_request(pairs, resource_attributes=lf.project_resource(service_name='veronica-runtime', environment='development', profile='dev_whitebox')))
        for n in range(1, 10):
            self.assertNotIn(f'SYNTHETIC_VALUE_{n}', wire)
        self.assertIn('max_tokens=256', wire)

    def test_tenant_scoped_export_auth_request_and_nonfinite_ttl_fail_closed(self) -> None:
        """Regressions for P1-2 (tenant-scoped ExportAuthRequest) and P2-3 (NaN/inf/non-positive TTL)."""
        seen_reqs = []

        class _CapturingAuthorizer:
            def authorize_export(self, request):
                seen_reqs.append(request)
                return ExportAuthDecision(
                    allowed=True,
                    outcome='eligible_and_allowed',
                    reason='ok',
                    policy_version=request.policy_version,
                    bound_source_id=request.source_id,
                    bound_tenant_id=request.tenant_id,
                )

        mem = InMemoryTelemetrySink(destination_id='cap_sink')
        pipe = TelemetryPipeline(
            config=TelemetryConfig(enabled=True, profile='prod_zero_pii'),
            sink=mem,
            authorizer=_CapturingAuthorizer(),
            default_export_eligibility_ref='proto:elig:e2e',
            default_handling_decision_ref='proto:hand:e2e',
            default_operation_auth_ref='proto:oad:e2e',
            source_prefix='runtime:',
        )
        ha = pipe.start_run(run_id='same-run-id', tenant_id='tenant-alpha-secret')
        hb = pipe.start_run(run_id='same-run-id', tenant_id='tenant-beta-secret')
        # Child runs sharing parent trace_id + same tenant + same run_id MUST STILL get distinct execution instances!
        hc1 = pipe.start_run(run_id='same-run-id', tenant_id='tenant-alpha-secret', parent_handle=ha)
        hc2 = pipe.start_run(run_id='same-run-id', tenant_id='tenant-alpha-secret', parent_handle=ha)
        pipe.record_span(ha, name='veronica.tool.exec', stage='tool.exec')
        pipe.record_span(hb, name='veronica.tool.exec', stage='tool.exec')
        pipe.record_span(hc1, name='veronica.tool.exec', stage='tool.exec')
        pipe.record_span(hc2, name='veronica.tool.exec', stage='tool.exec')
        self.assertEqual(len(seen_reqs), 4)
        self.assertNotEqual(seen_reqs[0], seen_reqs[1])
        self.assertNotEqual(seen_reqs[2], seen_reqs[3])
        self.assertNotEqual(seen_reqs[2].source_id, seen_reqs[3].source_id)
        self.assertNotEqual(seen_reqs[2].source_cut, seen_reqs[3].source_cut)
        self.assertEqual(seen_reqs[0].tenant_id, 'tenant-alpha-secret')
        self.assertEqual(seen_reqs[1].tenant_id, 'tenant-beta-secret')
        self.assertNotEqual(seen_reqs[0].source_id, seen_reqs[1].source_id)
        self.assertNotEqual(seen_reqs[0].source_cut, seen_reqs[1].source_cut)
        self.assertNotEqual(seen_reqs[0].tenant_bucket, seen_reqs[1].tenant_bucket)
        # Raw tenant ID must STILL never appear in OTLP wire JSON (neither prod_zero_pii nor dev_whitebox even when session_id==tenant_id!)
        wire = json.dumps(encode_otlp_trace_request([(sp, ()) for sp in mem.snapshot()], resource_attributes=()))
        self.assertNotIn('tenant-alpha-secret', wire)
        self.assertNotIn('tenant-beta-secret', wire)

        mem_dev = InMemoryTelemetrySink(destination_id='cap_dev')
        pipe_dev = TelemetryPipeline(
            config=TelemetryConfig(enabled=True, profile='dev_whitebox'),
            sink=mem_dev,
            authorizer=_CapturingAuthorizer(),
            default_export_eligibility_ref='proto:elig:e2e',
            default_handling_decision_ref='proto:hand:e2e',
            default_operation_auth_ref='proto:oad:e2e',
            source_prefix='test:',
        )
        for tid_val in ('tenant-gamma-secret', 'ZQ7', 'default'):
            for wrapped in (tid_val, f'A{tid_val}B', f'_{tid_val}_'):
                mem_dev.clear()
                hd = pipe_dev.start_run(run_id=f'run{wrapped}', tenant_id=tid_val, session_id=f'session{wrapped}')
                pipe_dev.record_span(
                    hd,
                    name='veronica.tool.exec',
                    stage='tool.exec',
                    status_code='error',
                    level='ERROR',
                    status_message=f'failed {wrapped}',
                    attrs={'veronica.diag.error.summary': f'err {wrapped}', 'veronica.surface': wrapped},
                    links=(SpanLink(hd.trace_id, generate_span_id(), (('session.id', wrapped),)),),
                )
                pipe_dev.finish_run(hd)
                lf_dev = LangfuseV3Projection()
                wire_dev = json.dumps(
                    encode_otlp_trace_request(
                        [(sp, lf_dev.project_span_extras(sp)) for sp in mem_dev.snapshot()],
                        resource_attributes=(),
                    )
                )
                self.assertNotIn(tid_val, wire_dev, msg=f'Raw tenant_id {tid_val!r} ({wrapped!r}) leaked into dev_whitebox wire JSON')

        # HTTP sink enqueue MUST also reject decisions bound to the wrong source_id / tenant_id!
        class _WrongBindingAuth:
            def authorize_export(self, request):
                return ExportAuthDecision(
                    allowed=True, outcome='eligible_and_allowed', reason='ok',
                    policy_version=request.policy_version,
                    bound_source_id='test:wrong-source',
                    bound_tenant_id='wrong-tenant',
                )
        eg_wb = OtlpEgressPolicy(
            allowed_host='127.0.0.1', allowed_port=19999, allowed_path='/v1/traces',
            allow_insecure_local_http=True, allowed_private_cidrs=('127.0.0.1/32',), allow_public_https=False,
        )
        sink_wb = OtlpHttpJsonSink(
            OtlpHttpSinkConfig(endpoint='http://127.0.0.1:19999/v1/traces', destination_id='wb_dest', egress_policy=eg_wb),
            authorizer=_WrongBindingAuth(),
        )
        try:
            sp_wb = _make_sample_span(source_id='test:real-source')
            req_wb = _make_auth_req(sp_wb, destination_id='wb_dest')
            self.assertFalse(sink_wb.emit(sp_wb, auth_request=req_wb))
            self.assertEqual(sink_wb.stats()['queue_bytes'], 0)
            self.assertEqual(sink_wb.stats()['auth_denied_total'], 1)
        finally:
            sink_wb.close()

        # Decision bound to tenant-a must fail validation against tenant-b
        dec_a = ExportAuthDecision(
            allowed=True, outcome='eligible_and_allowed', reason='ok',
            policy_version='v1', bound_source_id=seen_reqs[0].source_id, bound_tenant_id='tenant-alpha-secret',
        )
        self.assertFalse(dec_a.is_currently_valid(expected_policy_version='v1', expected_tenant_id='tenant-beta-secret'))
        self.assertFalse(dec_a.is_currently_valid(expected_policy_version='v1', expected_source_id=seen_reqs[1].source_id))

        # P2-3: NaN / inf / non-positive expires_at_monotonic and ttl_seconds MUST fail closed
        for bad_exp in (float('nan'), float('inf'), float('-inf')):
            d_bad = ExportAuthDecision(
                allowed=True, outcome='eligible_and_allowed', reason='ok',
                policy_version='v1', expires_at_monotonic=bad_exp,
            )
            self.assertFalse(d_bad.is_currently_valid(expected_policy_version='v1'))
        for bad_ttl in (0, 0.0, -5.0, float('nan'), float('inf'), True):
            with self.assertRaises(ValueError):
                PrototypeDeploymentExportAuthorizer(
                    allowed_destination_ids=('d',),
                    local_dev_prototype_opt_in=True,
                    ttl_seconds=bad_ttl,
                )

    def test_copied_lifecycle_context_cannot_bypass_closed_and_isolated_iterator_resets_outer_trace(self) -> None:
        """Regressions for P1-3 (copied ContextVar lease after CLOSED), P2-1 (outer trace leak), and Minor #1 (type hints)."""
        import contextvars
        import typing
        from veronica.adapters.langfuse_projection import _bounded_diag_json

        # Minor #1: typing.get_type_hints works cleanly
        hints = typing.get_type_hints(_bounded_diag_json)
        self.assertIn('return', hints)

        # P1-3: copied ContextVar captured inside live lease MUST NOT bypass CLOSED/DRAINING!
        lc = RuntimeLifecycleManager(finalizer=lambda: None)
        copied_ctx = None
        with lc.lease_operation():
            self.assertTrue(lc.has_current_thread_lease())
            copied_ctx = contextvars.copy_context()
            # Cross-thread execution inside copied_ctx MUST acquire its own independent foreground lease!
            other_counts = []
            def _worker():
                with lc.lease_operation():
                    other_counts.append(lc.active_lease_count())
            t = threading.Thread(target=lambda: copied_ctx.run(_worker))
            t.start()
            t.join(timeout=2.0)
            self.assertEqual(other_counts, [2])
        self.assertEqual(lc.active_lease_count(), 0)
        lc.close()
        self.assertEqual(lc.state(), 'CLOSED')
        self.assertFalse(copied_ctx.run(lc.has_current_thread_lease))
        def _try_reenter():
            with lc.lease_operation():
                return 'BYPASSED'
        with self.assertRaisesRegex(RuntimeError, 'multitenant-runtime-closed'):
            copied_ctx.run(_try_reenter)

        # P2-1: IsolatedStreamIterator with trace_handle=None inside an active outer trace MUST NOT inherit outer trace!
        from veronica.telemetry.context import bind_telemetry_context, current_telemetry_pipeline, current_trace_handle

        mem = InMemoryTelemetrySink(destination_id='m_outer')
        pipe = TelemetryPipeline(config=TelemetryConfig(enabled=True), sink=mem)
        outer_h = pipe.start_run(run_id='outer-1', tenant_id='t1')
        with bind_telemetry_context(pipe, outer_h):
            seen_inside = []
            def _stream_gen():
                seen_inside.append((current_telemetry_pipeline(), current_trace_handle()))
                yield 'frame-1'
            it = IsolatedStreamIterator(_stream_gen, trace_handle=None, telemetry_pipeline=None)
            self.assertEqual(list(it), ['frame-1'])
            self.assertEqual(seen_inside, [(None, None)])
            # Caller context still intact
            self.assertIs(current_trace_handle(), outer_h)

    def test_pinned_egress_head_response_with_content_length_succeeds(self) -> None:
        """Regression for P2-6: request_bytes('HEAD', ...) with non-zero Content-Length and empty body succeeds."""
        from veronica.adapters.sandbox_egress_boundary import PinnedEgressHttpClient, SafeEgressPolicy

        class _HeadAnd304Handler(BaseHTTPRequestHandler):
            def do_HEAD(self) -> None:  # noqa: N802
                self.send_response(200)
                self.send_header('Content-Length', '4096')
                self.end_headers()

            def do_GET(self) -> None:  # noqa: N802
                if self.path == '/not-modified':
                    self.send_response(304)
                    self.end_headers()
                    return
                if self.path == '/redir':
                    self.send_response(302)
                    self.send_header('Location', 'http://127.0.0.1/other')
                    self.end_headers()
                    return
                self.send_response(204)
                self.end_headers()

            def log_message(self, format: str, *args) -> None:  # noqa: A002
                return None

        srv = ThreadingHTTPServer(('127.0.0.1', 0), _HeadAnd304Handler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            pol = SafeEgressPolicy(
                allowed_schemes=('http',),
                allowed_hosts=(),
                allowed_ports=(),
                allow_loopback_hosts=('127.0.0.1',),
                allow_loopback_ports=(port,),
                allow_http_for_loopback_only=True,
            )
            client = PinnedEgressHttpClient(pol)
            st, hdrs, body = client.request_bytes('HEAD', f'http://127.0.0.1:{port}/check')
            self.assertEqual(st, 200)
            self.assertEqual(hdrs.get('content-length'), '4096')
            self.assertEqual(body, b'')
            st304, _, b304 = client.request_bytes('GET', f'http://127.0.0.1:{port}/not-modified')
            self.assertEqual(st304, 304)
            self.assertEqual(b304, b'')
            st204, _, b204 = client.request_bytes('GET', f'http://127.0.0.1:{port}/no-content')
            self.assertEqual(st204, 204)
            self.assertEqual(b204, b'')
            from veronica.adapters.sandbox_egress_boundary import SandboxEgressError
            with self.assertRaises(SandboxEgressError) as ctx_red:
                client.request_bytes('GET', f'http://127.0.0.1:{port}/redir')
            self.assertEqual(ctx_red.exception.code, 'egress-redirect-forbidden')
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(timeout=2.0)

    def test_post_tls_before_send_auth_expiry_blocks_write_with_zero_bytes(self) -> None:
        """Regression for P1-02: authorization expiring during connect/TLS handshake writes ZERO HTTP bytes."""
        written_bytes: List[bytes] = []

        class _SlowConnectClient:
            def request_resolved_bytes(
                self,
                method: str,
                target: Any,
                *,
                body: Optional[bytes] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: Optional[float] = None,
                deadline_monotonic: Optional[float] = None,
                on_conn_open: Any = None,
                on_conn_close: Any = None,
                before_send: Any = None,
            ) -> Tuple[int, Dict[str, str], bytes]:
                # Simulate slow TCP + TLS handshake outliving the 50ms auth TTL.
                time.sleep(0.08)
                if before_send is not None:
                    before_send()
                written_bytes.append(body or b'')
                return 200, {}, b'{}'

        class _ShortTtlAuthorizer:
            def __init__(self) -> None:
                self._exp = time.monotonic() + 0.055

            def authorize_export(self, req: ExportAuthRequest) -> ExportAuthDecision:
                now = time.monotonic()
                if now >= self._exp:
                    return ExportAuthDecision(False, 'denied', 'expired', req.policy_version)
                return ExportAuthDecision(
                    allowed=True,
                    outcome='eligible_and_allowed',
                    reason='ok',
                    policy_version=req.policy_version,
                    expires_at_monotonic=self._exp,
                    bound_source_id=req.source_id,
                    bound_tenant_id=req.tenant_id,
                )

        auth = _ShortTtlAuthorizer()
        cfg = _make_local_sink_cfg(
            'http://127.0.0.1:4318/api/public/otel/v1/traces',
            port=4318,
            projection='langfuse_v4',
            flush_interval_seconds=0.01,
        )
        sink = OtlpHttpJsonSink(cfg, authorizer=auth, http_client=_SlowConnectClient())  # type: ignore[arg-type]
        pipe = TelemetryPipeline(
            config=TelemetryConfig(enabled=True, profile='prod_zero_pii'),
            sink=sink,
            authorizer=auth,
            default_export_eligibility_ref='proto:elig:1',
            default_handling_decision_ref='proto:hand:1',
            default_operation_auth_ref='proto:oad:1',
            source_prefix='test:',
        )
        try:
            h = pipe.start_run(run_id='p1-02-run', tenant_id='tenant-p102')
            pipe.finish_run(h)
            pipe.flush(timeout_seconds=1.5)
            self.assertEqual(written_bytes, [], msg='No HTTP bytes may be written once auth expires during TLS handshake')
            st = sink.stats()
            self.assertEqual(st['spans_exported_total'], 0)
            self.assertGreaterEqual(st['dropped_auth_revoked_total'], 1)
            self.assertEqual(st['circuit_open'], 0, msg='Auth revocation must not trip network circuit breaker')
        finally:
            pipe.close(timeout_seconds=1.0)

    def test_composite_sink_preserves_tenant_identity_and_rebind_rejects_missing_bucket(self) -> None:
        """Regression for P1-03: CompositeTelemetrySink must preserve tenant_id and tenant_bucket."""
        seen: List[Tuple[str, str, str]] = []

        class _CaptureAuthSink:
            def __init__(self, dest: str) -> None:
                self._dest = dest
                self.is_local_or_private_only = True

            @property
            def destination_id(self) -> str:
                return self._dest

            def emit(self, span: TelemetrySpan, *, auth_request: ExportAuthRequest) -> bool:
                seen.append((self._dest, auth_request.tenant_id, auth_request.tenant_bucket))
                return True

            def flush(self, timeout_seconds: float = 1.0) -> bool:
                return True

            def close(self, timeout_seconds: float = 0.5) -> None:
                return None

            def stats(self) -> Dict[str, int]:
                return NoopTelemetrySink().stats()

        s1, s2 = _CaptureAuthSink('dest_a'), _CaptureAuthSink('dest_b')
        comp = CompositeTelemetrySink((s1, s2))
        pipe = TelemetryPipeline(
            config=TelemetryConfig(enabled=True, profile='prod_zero_pii'),
            sink=comp,
            default_export_eligibility_ref='proto:elig:1',
            default_handling_decision_ref='proto:hand:1',
            default_operation_auth_ref='proto:oad:1',
            source_prefix='test:',
        )
        h = pipe.start_run(run_id='comp-tid-1', tenant_id='tenant-composite-real')
        pipe.finish_run(h)
        self.assertEqual(len(seen), 2)
        for dest, tid, tb in seen:
            self.assertIn(dest, ('dest_a', 'dest_b'))
            self.assertEqual(tid, 'tenant-composite-real')
            self.assertTrue(tb)

        # Defense-in-depth: verify_and_rebind_auth_request rejects stripped empty tenant_bucket.
        span = _make_sample_span(tenant_bucket='tb_nonempty')
        req = build_export_auth_request_for_span(
            span,
            destination_id='dest_a',
            policy_version='v1',
            export_eligibility_ref='proto:elig:e2e',
            handling_decision_ref='proto:hand:e2e',
            operation_auth_ref='proto:oad:e2e',
            parent_allowed=True,
            destination_is_local_or_private=True,
            tenant_id='tenant-composite-real',
        )
        from dataclasses import replace as dc_replace
        from veronica.telemetry.policy import verify_and_rebind_auth_request
        stripped = dc_replace(req, tenant_bucket='')
        self.assertIsNone(
            verify_and_rebind_auth_request(
                span,
                stripped,
                expected_destination_id='dest_a',
                expected_policy_version='v1',
                destination_is_local_or_private=True,
            )
        )

    def test_dev_whitebox_strips_url_credentials_and_all_query_params_on_wire(self) -> None:
        """Regression for P1-04: URL userinfo and arbitrary query params (e.g. client_secret) never reach wire JSON."""
        leaked_canaries = (
            'CS_CANARY_987654321',
            'XAPI_CANARY_112233',
            'USERINFO_CANARY_4455',
            'CUSTOM_PARAM_CANARY_7788',
        )
        raw_err = (
            'upstream failed calling https://svc:USERINFO_CANARY_4455@oauth.example.test/token'
            '?client_secret=CS_CANARY_987654321&x-api-key=XAPI_CANARY_112233&custom=CUSTOM_PARAM_CANARY_7788#frag'
        )
        collector = _MockOtlpCollector()
        try:
            cfg = _make_local_sink_cfg(
                collector.url,
                port=collector.port,
                profile='dev_whitebox',
                projection='langfuse_v4',
                flush_interval_seconds=0.02,
            )
            auth = PrototypeDeploymentExportAuthorizer(
                allowed_destination_ids=('local_test',),
                local_dev_prototype_opt_in=True,
                allow_dev_whitebox=True,
                allowed_eligibility_refs=('proto:elig:1',),
                allowed_handling_refs=('proto:hand:1',),
                allowed_operation_auth_refs=('proto:oad:1',),
            )
            sink = OtlpHttpJsonSink(cfg, authorizer=auth)
            pipe = TelemetryPipeline(
                config=TelemetryConfig(enabled=True, profile='dev_whitebox'),
                sink=sink,
                authorizer=auth,
                default_export_eligibility_ref='proto:elig:1',
                default_handling_decision_ref='proto:hand:1',
                default_operation_auth_ref='proto:oad:1',
                source_prefix='test:',
            )
            try:
                h = pipe.start_run(run_id='p1-04-run', tenant_id='tenant-p104')
                now = h.now_unix_nano()
                pipe.record_span(
                    h,
                    name='veronica.tool.exec',
                    stage='tool.exec',
                    start_time_unix_nano=now,
                    end_time_unix_nano=now + 1000,
                    status_code='error',
                    level='ERROR',
                    status_message=raw_err,
                    attrs={'veronica.diagnostic.input_summary': raw_err},
                )
                pipe.finish_run(h)
                pipe.flush(timeout_seconds=2.0)
            finally:
                pipe.close(timeout_seconds=1.0)
            self.assertGreaterEqual(len(collector.requests), 1, msg='Expected exported spans before leak check')
            wire = b''.join(r['body'] for r in collector.requests).decode('utf-8')
            self.assertIn('[REDACTED_QUERY]', wire)
            for canary in leaked_canaries:
                self.assertNotIn(canary, wire)
        finally:
            collector.close()

    def test_blocking_and_raising_authorizer_never_hangs_business_or_lifecycle_drain(self) -> None:
        """Regression for P1-05: hanging custom authorizer or raising revocation_version fails closed & releases lease."""
        gate = threading.Event()

        class _HangingAuthorizer:
            def __init__(self, *, hang_on_call: int = 2) -> None:
                self._n = 0
                self._hang_on = hang_on_call

            def authorize_export(self, req: ExportAuthRequest) -> ExportAuthDecision:
                self._n += 1
                if self._n >= self._hang_on:
                    gate.wait(timeout=5.0)
                return ExportAuthDecision(
                    allowed=True,
                    outcome='eligible_and_allowed',
                    reason='ok',
                    policy_version=req.policy_version,
                    bound_source_id=req.source_id,
                    bound_tenant_id=req.tenant_id,
                )

        # 1. Hanging worker authorizer during lifecycle drain -> closes promptly with active_leases == 0.
        lc = RuntimeLifecycleManager(finalizer=lambda: None)
        auth_hang = _HangingAuthorizer(hang_on_call=2)
        cfg = _make_local_sink_cfg(
            'http://127.0.0.1:4318/api/public/otel/v1/traces',
            port=4318,
            flush_interval_seconds=0.01,
            shutdown_drain_budget_seconds=0.12,
            auth_timeout_seconds=0.06,
        )
        sink = OtlpHttpJsonSink(cfg, authorizer=auth_hang, lifecycle=lc)
        span = _make_sample_span()
        req = build_export_auth_request_for_span(
            span,
            destination_id=cfg.destination_id,
            policy_version='v1',
            export_eligibility_ref='proto:elig:e2e',
            handling_decision_ref='proto:hand:e2e',
            operation_auth_ref='proto:oad:e2e',
            parent_allowed=True,
            destination_is_local_or_private=True,
            tenant_id='tenant-hang',
        )
        try:
            self.assertTrue(sink.emit(span, auth_request=req))
            time.sleep(0.03)
            t0 = time.monotonic()
            lc.close(drain_timeout_seconds=0.6)
            elapsed = time.monotonic() - t0
            self.assertEqual(lc.state(), 'CLOSED')
            self.assertEqual(lc.active_lease_count(), 0)
            self.assertLess(elapsed, 0.55)
        finally:
            gate.set()
            sink.close(timeout_seconds=0.5)

        # 2. Raising revocation_version() fails closed with 0 bytes exported.
        class _RaisingEpochAuthorizer:
            def revocation_version(self) -> int:
                raise RuntimeError('epoch-store-unavailable')

            def authorize_export(self, req: ExportAuthRequest) -> ExportAuthDecision:
                return ExportAuthDecision(
                    allowed=True,
                    outcome='eligible_and_allowed',
                    reason='ok',
                    policy_version=req.policy_version,
                    bound_source_id=req.source_id,
                    bound_tenant_id=req.tenant_id,
                )

        collector = _MockOtlpCollector()
        try:
            cfg2 = _make_local_sink_cfg(collector.url, port=collector.port, flush_interval_seconds=0.01)
            sink2 = OtlpHttpJsonSink(cfg2, authorizer=_RaisingEpochAuthorizer())
            try:
                self.assertTrue(sink2.emit(span, auth_request=req))
                sink2.flush(timeout_seconds=1.0)
                self.assertEqual(len(collector.requests), 0)
                self.assertGreaterEqual(sink2.stats()['dropped_auth_revoked_total'], 1)
            finally:
                sink2.close(timeout_seconds=0.5)
        finally:
            collector.close()

    def test_public_https_rejects_non_global_special_use_ips_and_supports_multi_ip_failover(self) -> None:
        """Regressions for P1-07 (non-global CGNAT/benchmarking/doc IPs) and P2-13 (multi-IP failover)."""
        from veronica.adapters.sandbox_egress_boundary import PinnedEgressHttpClient

        pol_pub = OtlpEgressPolicy(
            allowed_host='cloud.langfuse.com',
            allowed_port=443,
            allowed_path='/api/public/otel/v1/traces',
            allow_insecure_local_http=False,
            allowed_private_cidrs=(),
            allow_public_https=True,
        )
        for bad_ip in ('100.64.0.1', '198.18.0.1', '192.0.2.1', '::ffff:100.64.0.1'):
            with self.assertRaises(OtlpEgressError):
                pol_pub.resolve_with_ips('https://cloud.langfuse.com/api/public/otel/v1/traces', [bad_ip])
        with self.assertRaises(OtlpEgressError) as ctx_mix:
            pol_pub.resolve_with_ips('https://cloud.langfuse.com/api/public/otel/v1/traces', ['93.184.216.34', '100.64.0.1'])
        self.assertEqual(ctx_mix.exception.code, 'otlp-dns-mixed-public-private-blocked')

        # P2-13: multi-IP failover when first validated IP fails pre-write TCP connect -> second IP succeeds.
        collector = _MockOtlpCollector()
        try:
            attempts: List[str] = []

            def _multi_resolver(host: str, port: int, *args: Any, **kwargs: Any) -> list:
                return [
                    (socket.AF_INET6, socket.SOCK_STREAM, 6, '', ('::1', port, 0, 0)),
                    (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', port)),
                ]

            cfg = _make_local_sink_cfg(
                f'http://dualstack.local:{collector.port}/api/public/otel/v1/traces',
                host='dualstack.local',
                port=collector.port,
                flush_interval_seconds=0.02,
            )
            auth = PrototypeDeploymentExportAuthorizer(
                allowed_destination_ids=('local_test',),
                local_dev_prototype_opt_in=True,
                allowed_eligibility_refs=('proto:elig:1',),
                allowed_handling_refs=('proto:hand:1',),
                allowed_operation_auth_refs=('proto:oad:1',),
            )
            real_client = PinnedEgressHttpClient(cfg.egress_policy.to_base_safe_policy())

            class _FailFirstIpClient:
                def request_resolved_bytes(self, method: str, target: Any, **kwargs: Any) -> Tuple[int, Dict[str, str], bytes]:
                    attempts.append(target.pinned_ip)
                    if target.pinned_ip == '::1':
                        raise OSError('simulated-ipv6-unreachable')
                    return real_client.request_resolved_bytes(method, target, **kwargs)

            sink = OtlpHttpJsonSink(cfg, authorizer=auth, resolver=_multi_resolver, http_client=_FailFirstIpClient())  # type: ignore[arg-type]
            pipe = TelemetryPipeline(
                config=TelemetryConfig(enabled=True, profile='prod_zero_pii'),
                sink=sink,
                authorizer=auth,
                default_export_eligibility_ref='proto:elig:1',
                default_handling_decision_ref='proto:hand:1',
                default_operation_auth_ref='proto:oad:1',
                source_prefix='test:',
            )
            try:
                h = pipe.start_run(run_id='multi-ip-1', tenant_id='tenant-multi-ip')
                pipe.finish_run(h)
                pipe.flush(timeout_seconds=2.0)
                self.assertEqual(attempts, ['::1', '127.0.0.1'])
                self.assertEqual(len(collector.requests), 1)
            finally:
                pipe.close(timeout_seconds=1.0)
        finally:
            collector.close()

    def test_config_validation_atomic_basic_auth_and_strict_ascii_partial_success(self) -> None:
        """Regressions for P2-01, P2-03, P2-08, and P2-12."""
        # P2-12 / P2-B: reject Unicode digits, non-ASCII whitespace (\u00a0), and > INT64_MAX in partialSuccess.rejectedSpans.
        for bad_val in ('²', '١', '４２', '\u00a01\u00a0', str((1 << 63)), (1 << 63)):
            body = json.dumps({'partialSuccess': {'rejectedSpans': bad_val}}).encode('utf-8')
            _rej, _msg, valid = parse_otlp_partial_success_strict(body)
            self.assertFalse(valid, msg=f'Should reject non-ASCII or >INT64_MAX rejectedSpans={bad_val!r}')

        otlp_url = 'http://127.0.0.1:4318/api/public/otel/v1/traces'
        # P2-08: reject zero/negative/bool/NaN resource limits and mismatched backoff ranges.
        with self.assertRaises(ValueError):
            _make_local_sink_cfg(otlp_url, port=4318, max_batch_spans=0)
        with self.assertRaises(ValueError):
            _make_local_sink_cfg(otlp_url, port=4318, max_batch_spans=True)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            _make_local_sink_cfg(otlp_url, port=4318, flush_interval_seconds=float('nan'))
        with self.assertRaises(ValueError):
            _make_local_sink_cfg(
                otlp_url,
                port=4318,
                breaker_base_backoff_seconds=10.0,
                breaker_max_backoff_seconds=5.0,
            )

        # P2-03: incompatible projection/version rejected; half OTLP Basic Auth NEVER mixes with Langfuse keys; malformed extra header rejected.
        with self.assertRaises(ValueError):
            _make_local_sink_cfg(otlp_url, port=4318, projection='langfuse_v4', langfuse_ingestion_version='3')
        with self.assertRaises(ValueError):
            _make_local_sink_cfg(otlp_url, port=4318, projection='langfuse_v3', langfuse_ingestion_version='4')
        env_half_mix = {
            'VERONICA_OTLP_EXPORT_ENABLED': 'true',
            'VERONICA_OTLP_ENDPOINT': 'http://127.0.0.1:4318/api/public/otel/v1/traces',
            'VERONICA_OTLP_PROJECTION': 'langfuse_v4',
            'VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP': 'true',
            'VERONICA_OTLP_ALLOW_LOOPBACK': 'true',
            'VERONICA_OTLP_BASIC_USER': 'explicit-only-user',
            'VERONICA_LANGFUSE_PUBLIC_KEY': 'pk-lf-ignored',
            'VERONICA_LANGFUSE_SECRET_KEY': 'sk-lf-must-not-mix',
        }
        with mock.patch.dict(os.environ, env_half_mix, clear=True):
            with self.assertRaises(ValueError):
                build_telemetry_pipeline_from_env()

        env_bad_hdr = {
            'VERONICA_OTLP_EXPORT_ENABLED': 'true',
            'VERONICA_OTLP_ENDPOINT': 'http://127.0.0.1:4318/api/public/otel/v1/traces',
            'VERONICA_OTLP_PROJECTION': 'standard',
            'VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP': 'true',
            'VERONICA_OTLP_ALLOW_LOOPBACK': 'true',
            'VERONICA_OTLP_EXTRA_HEADERS': 'malformed_no_equals',
        }
        with mock.patch.dict(os.environ, env_bad_hdr, clear=True):
            with self.assertRaises(ValueError):
                build_telemetry_pipeline_from_env()

        # P2-01: env-configured known_safe_* allowlists populate TelemetryConfig.
        env_safe = {
            'VERONICA_OTLP_EXPORT_ENABLED': 'true',
            'VERONICA_OTLP_ENDPOINT': 'https://cloud.langfuse.com/api/public/otel/v1/traces',
            'VERONICA_OTLP_PROJECTION': 'langfuse_v4',
            'VERONICA_OTLP_KNOWN_SAFE_MODELS': 'gpt-4.1-mini, deepseek-chat',
            'VERONICA_OTLP_KNOWN_SAFE_PROVIDERS': 'openai_compat,anthropic',
            'VERONICA_OTLP_KNOWN_SAFE_OFFERINGS': 'off-primary',
        }
        with mock.patch.dict(os.environ, env_safe, clear=True):
            pipe_safe = build_telemetry_pipeline_from_env()
            try:
                self.assertIn('gpt-4.1-mini', pipe_safe._config.known_safe_models)
                self.assertIn('deepseek-chat', pipe_safe._config.known_safe_models)
                self.assertIn('openai_compat', pipe_safe._config.known_safe_providers)
                self.assertIn('off-primary', pipe_safe._config.known_safe_offerings)
                self.assertEqual(pipe_safe.stats()['telemetry_enabled'], 1)
                self.assertEqual(pipe_safe.stats()['authorizer_configured'], 0)
            finally:
                pipe_safe.close(timeout_seconds=0.5)

        # P2-A: empty VERONICA_OTLP_ALLOW_PUBLIC_HTTPS (Compose passthrough) preserves auto-derivation for private VPC CIDRs.
        env_vpc = {
            'VERONICA_OTLP_EXPORT_ENABLED': 'true',
            'VERONICA_OTLP_ENDPOINT': 'https://langfuse.internal.example/api/public/otel/v1/traces',
            'VERONICA_OTLP_PROJECTION': 'langfuse_v4',
            'VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS': '10.20.0.0/16',
            'VERONICA_OTLP_ALLOW_PUBLIC_HTTPS': '',
        }
        with mock.patch.dict(os.environ, env_vpc, clear=True):
            pipe_vpc = build_telemetry_pipeline_from_env()
            try:
                self.assertFalse(pipe_vpc.sink._cfg.egress_policy.allow_public_https)  # type: ignore[attr-defined]
                self.assertTrue(pipe_vpc.sink.is_local_or_private_only)  # type: ignore[attr-defined]
            finally:
                pipe_vpc.close(timeout_seconds=0.5)

    def test_round2_regressions_url_parens_long_userinfo_auth_ttl_timeout_subclasses_and_composite_stats(self) -> None:
        """Regressions for Round 2 P1-B, P1-C, P1-D, and P2-D."""
        from veronica.telemetry.policy import read_revocation_version_bounded

        # 1. P1-B: URLs with parentheses in path/query, >128-char userinfo, and standalone fragments never leak on wire.
        long_userinfo = 'u' * 129
        url_cases = (
            'err https://example.test/a(b)?custom=LEAK_P1B_1#LEAK_P1B_2',
            'err https://example.test/?custom=(LEAK_P1B_3)&foo=LEAK_P1B_4',
            f'err https://{long_userinfo}@host.test/path',
            'err https://example.test/path#LEAK_P1B_5',
            "err https://example.test/a'b?state=LEAK_P1B_6",
            "err https://example.org/a?state=abc'LEAK_P1B_7",
        )
        collector = _MockOtlpCollector()
        try:
            cfg = _make_local_sink_cfg(
                collector.url,
                port=collector.port,
                profile='dev_whitebox',
                projection='langfuse_v4',
                flush_interval_seconds=0.02,
            )
            auth = PrototypeDeploymentExportAuthorizer(
                allowed_destination_ids=('local_test',),
                local_dev_prototype_opt_in=True,
                allow_dev_whitebox=True,
                allowed_eligibility_refs=('proto:elig:1',),
                allowed_handling_refs=('proto:hand:1',),
                allowed_operation_auth_refs=('proto:oad:1',),
            )
            sink = OtlpHttpJsonSink(cfg, authorizer=auth)
            pipe = TelemetryPipeline(
                config=TelemetryConfig(enabled=True, profile='dev_whitebox'),
                sink=sink,
                authorizer=auth,
                default_export_eligibility_ref='proto:elig:1',
                default_handling_decision_ref='proto:hand:1',
                default_operation_auth_ref='proto:oad:1',
                source_prefix='test:',
            )
            try:
                h = pipe.start_run(run_id='p1b-run', tenant_id='tenant-p1b')
                now = h.now_unix_nano()
                for idx, raw_msg in enumerate(url_cases):
                    pipe.record_span(
                        h,
                        name='veronica.tool.exec',
                        stage='tool.exec',
                        start_time_unix_nano=now + idx * 1000,
                        end_time_unix_nano=now + idx * 1000 + 500,
                        status_code='error',
                        level='ERROR',
                        status_message=raw_msg,
                        attrs={'veronica.diagnostic.input_summary': raw_msg},
                    )
                pipe.finish_run(h)
                pipe.flush(timeout_seconds=2.0)
            finally:
                pipe.close(timeout_seconds=1.0)
            self.assertGreaterEqual(len(collector.requests), 1)
            wire = b''.join(r['body'] for r in collector.requests).decode('utf-8')
            for forbidden in (
                'LEAK_P1B_1',
                'LEAK_P1B_2',
                'LEAK_P1B_3',
                'LEAK_P1B_4',
                'LEAK_P1B_5',
                'LEAK_P1B_6',
                'LEAK_P1B_7',
                long_userinfo,
            ):
                self.assertNotIn(forbidden, wire)
        finally:
            collector.close()

        # 2. P1-C: Deadline-honoring client timing out at auth TTL BEFORE before_send must NOT trip circuit breaker.
        http_calls: List[int] = []

        class _DeadlineHonoringSlowConnectClient:
            def request_resolved_bytes(
                self,
                method: str,
                target: Any,
                *,
                body: Optional[bytes] = None,
                headers: Optional[Dict[str, str]] = None,
                timeout: Optional[float] = None,
                deadline_monotonic: Optional[float] = None,
                on_conn_open: Any = None,
                on_conn_close: Any = None,
                before_send: Any = None,
            ) -> Tuple[int, Dict[str, str], bytes]:
                connect_end = time.monotonic() + 0.08
                while time.monotonic() < connect_end:
                    if deadline_monotonic is not None and time.monotonic() >= deadline_monotonic:
                        raise TimeoutError('egress-tls-handshake-timeout')
                    time.sleep(0.005)
                if before_send is not None:
                    before_send()
                http_calls.append(1)
                return 200, {}, b'{}'

        class _Ttl50msAuthorizer:
            def __init__(self) -> None:
                self._exp = time.monotonic() + 0.045

            def authorize_export(self, req: ExportAuthRequest) -> ExportAuthDecision:
                if time.monotonic() >= self._exp:
                    return ExportAuthDecision(False, 'denied', 'expired', req.policy_version)
                return ExportAuthDecision(
                    allowed=True,
                    outcome='eligible_and_allowed',
                    reason='ok',
                    policy_version=req.policy_version,
                    expires_at_monotonic=self._exp,
                    bound_source_id=req.source_id,
                    bound_tenant_id=req.tenant_id,
                )

        auth_ttl = _Ttl50msAuthorizer()
        cfg_ttl = _make_local_sink_cfg(
            'http://127.0.0.1:4318/api/public/otel/v1/traces',
            port=4318,
            flush_interval_seconds=0.01,
            breaker_failure_threshold=1,
        )
        sink_ttl = OtlpHttpJsonSink(cfg_ttl, authorizer=auth_ttl, http_client=_DeadlineHonoringSlowConnectClient())  # type: ignore[arg-type]
        pipe_ttl = TelemetryPipeline(
            config=TelemetryConfig(enabled=True, profile='prod_zero_pii'),
            sink=sink_ttl,
            authorizer=auth_ttl,
            default_export_eligibility_ref='proto:elig:1',
            default_handling_decision_ref='proto:hand:1',
            default_operation_auth_ref='proto:oad:1',
            source_prefix='test:',
        )
        try:
            h_ttl = pipe_ttl.start_run(run_id='p1c-run', tenant_id='tenant-p1c')
            pipe_ttl.finish_run(h_ttl)
            pipe_ttl.flush(timeout_seconds=1.5)
            st_ttl = sink_ttl.stats()
            self.assertEqual(http_calls, [])
            self.assertGreaterEqual(st_ttl['dropped_auth_revoked_total'], 1)
            self.assertEqual(st_ttl['export_timeouts_total'], 0)
            self.assertEqual(st_ttl['export_failures_total'], 0)
            self.assertEqual(st_ttl['circuit_open'], 0)
        finally:
            pipe_ttl.close(timeout_seconds=0.5)

        # 3. P1-D: Subclass of builtin authorizer + blocking @property revocation_version + InMemorySink under Composite.
        gate_d = threading.Event()

        class _SlowProtoSubclass(PrototypeDeploymentExportAuthorizer):
            def revocation_version(self) -> int:
                gate_d.wait(timeout=2.0)
                return 1

        class _BlockingPropertyAuthorizer:
            @property
            def revocation_version(self) -> Any:
                gate_d.wait(timeout=2.0)
                return lambda: 1

            def authorize_export(self, req: ExportAuthRequest) -> ExportAuthDecision:
                gate_d.wait(timeout=2.0)
                return ExportAuthDecision(False, 'denied', 'slow', req.policy_version)

        try:
            sub_auth = _SlowProtoSubclass(allowed_destination_ids=('local_test',), local_dev_prototype_opt_in=True)
            t0 = time.monotonic()
            ok_sub, _ = read_revocation_version_bounded(sub_auth, sem=threading.Semaphore(1), timeout_seconds=0.015)
            self.assertFalse(ok_sub)
            self.assertLess(time.monotonic() - t0, 0.12)

            prop_auth = _BlockingPropertyAuthorizer()
            t1 = time.monotonic()
            ok_prop, _ = read_revocation_version_bounded(prop_auth, sem=threading.Semaphore(1), timeout_seconds=0.015)
            self.assertFalse(ok_prop)
            self.assertLess(time.monotonic() - t1, 0.12)

            # Blocking InMemoryTelemetrySink inside CompositeTelemetrySink must not block sibling sink.
            slow_mem = InMemoryTelemetrySink(destination_id='slow_mem', authorizer=prop_auth, auth_timeout_seconds=0.015)
            fast_auth = PrototypeDeploymentExportAuthorizer(
                allowed_destination_ids=('fast_mem',),
                local_dev_prototype_opt_in=True,
                allowed_eligibility_refs=('proto:elig:1',),
                allowed_handling_refs=('proto:hand:1',),
                allowed_operation_auth_refs=('proto:oad:1',),
            )
            fast_mem = InMemoryTelemetrySink(destination_id='fast_mem', authorizer=fast_auth)
            comp_d = CompositeTelemetrySink((slow_mem, fast_mem))
            pipe_d = TelemetryPipeline(
                config=TelemetryConfig(enabled=True, profile='prod_zero_pii'),
                sink=comp_d,
                default_export_eligibility_ref='proto:elig:1',
                default_handling_decision_ref='proto:hand:1',
                default_operation_auth_ref='proto:oad:1',
                source_prefix='test:',
            )
            t2 = time.monotonic()
            h_d = pipe_d.start_run(run_id='p1d-comp', tenant_id='tenant-p1d')
            pipe_d.finish_run(h_d)
            self.assertLess(time.monotonic() - t2, 0.15)
            self.assertEqual(len(fast_mem.snapshot()), 1)
            self.assertEqual(len(slow_mem.snapshot()), 0)

            # P1-D: @property raising AttributeError on revocation_version MUST fail closed even when __getattr__ exists.
            class _AttrErrorWithFallbackAuthorizer(PrototypeDeploymentExportAuthorizer):
                @property
                def revocation_version(self) -> Any:
                    raise AttributeError('epoch unavailable')

                def __getattr__(self, name: str) -> Any:
                    return None

            attr_err_auth = _AttrErrorWithFallbackAuthorizer(
                allowed_destination_ids=('local_test',),
                local_dev_prototype_opt_in=True,
                allowed_eligibility_refs=('proto:elig:1',),
                allowed_handling_refs=('proto:hand:1',),
                allowed_operation_auth_refs=('proto:oad:1',),
            )
            self.assertEqual(
                read_revocation_version_bounded(attr_err_auth, sem=threading.Semaphore(1), timeout_seconds=0.05),
                (False, None),
            )

            # Verify all 5 `revocation_version` authorizer forms end-to-end through OtlpHttpJsonSink:
            # 1) @property raising AttributeError + __getattr__ fallback -> (False, None) & 0 spans exported
            # 2) normal method -> (True, 9) & 1 span exported
            # 3) instance-assigned zero-arg lambda -> (True, 7) & 1 span exported
            # 4) instance-assigned callable object -> (True, 11) & 1 span exported
            # 5) authorizer without revocation_version -> (True, None) & 1 span exported
            class _InstAllowAuthorizer:
                def authorize_export(self, req: ExportAuthRequest) -> ExportAuthDecision:
                    return ExportAuthDecision(True, 'eligible_and_allowed', 'ok', req.policy_version)

            class _MethodEpochAuthorizer(_InstAllowAuthorizer):
                def revocation_version(self) -> int:
                    return 9

            class _CallableEpochObj:
                def __call__(self) -> int:
                    return 11

            inst_lam = _InstAllowAuthorizer()
            inst_lam.revocation_version = lambda: 7  # type: ignore[attr-defined]
            inst_obj = _InstAllowAuthorizer()
            inst_obj.revocation_version = _CallableEpochObj()  # type: ignore[attr-defined]

            epoch_cases = (
                ('attr_err_fallback', attr_err_auth, (False, None), 0),
                ('method', _MethodEpochAuthorizer(), (True, 9), 1),
                ('instance_lambda', inst_lam, (True, 7), 1),
                ('instance_callable', inst_obj, (True, 11), 1),
                ('absent', _InstAllowAuthorizer(), (True, None), 1),
            )
            for label, auth_case, expected_epoch, expected_exported in epoch_cases:
                self.assertEqual(
                    read_revocation_version_bounded(auth_case, sem=threading.Semaphore(1), timeout_seconds=0.05),
                    expected_epoch,
                    msg=f'Unexpected revocation_version result for {label}',
                )
                collector_ae = _MockOtlpCollector()
                try:
                    cfg_ae = _make_local_sink_cfg(collector_ae.url, port=collector_ae.port, flush_interval_seconds=0.02)
                    sink_ae = OtlpHttpJsonSink(cfg_ae, authorizer=auth_case)
                    pipe_ae = TelemetryPipeline(
                        config=TelemetryConfig(enabled=True, profile='prod_zero_pii'),
                        sink=sink_ae,
                        authorizer=auth_case,
                        default_export_eligibility_ref='proto:elig:1',
                        default_handling_decision_ref='proto:hand:1',
                        default_operation_auth_ref='proto:oad:1',
                        source_prefix='test:',
                    )
                    try:
                        h_ae = pipe_ae.start_run(run_id=f'ae-{label}-1', tenant_id='tenant-ae')
                        pipe_ae.finish_run(h_ae)
                        pipe_ae.flush(timeout_seconds=1.0)
                        st_ae = sink_ae.stats()
                        self.assertEqual(len(collector_ae.requests), expected_exported, msg=f'requests mismatch for {label}')
                        self.assertEqual(st_ae['spans_exported_total'], expected_exported, msg=f'exported mismatch for {label}')
                        if expected_exported == 0:
                            self.assertGreaterEqual(st_ae['dropped_auth_revoked_total'], 1)
                        else:
                            self.assertEqual(st_ae['dropped_auth_revoked_total'], 0)
                    finally:
                        pipe_ae.close(timeout_seconds=0.5)
                finally:
                    collector_ae.close()

            # P2-D: InMemoryTelemetrySink drop reason counters (queue_full & shutdown) propagate through CompositeTelemetrySink.
            capped_mem = InMemoryTelemetrySink(destination_id='capped_mem', max_spans=1)
            comp_cap = CompositeTelemetrySink((capped_mem,))
            pipe_cap = TelemetryPipeline(
                config=TelemetryConfig(enabled=True, profile='prod_zero_pii'),
                sink=comp_cap,
                default_export_eligibility_ref='proto:elig:1',
                default_handling_decision_ref='proto:hand:1',
                default_operation_auth_ref='proto:oad:1',
                source_prefix='test:',
            )
            for idx in range(6):
                hc = pipe_cap.start_run(run_id=f'cap-{idx}', tenant_id='tenant-cap')
                pipe_cap.finish_run(hc)
            capped_mem.close()
            for idx in range(6):
                hc2 = pipe_cap.start_run(run_id=f'cap-closed-{idx}', tenant_id='tenant-cap')
                pipe_cap.finish_run(hc2)
            cap_st = pipe_cap.stats()
            self.assertEqual(cap_st['spans_exported_total'], 1)
            self.assertEqual(cap_st['dropped_queue_full_total'], 5)
            self.assertEqual(cap_st['dropped_shutdown_total'], 6)
            self.assertEqual(cap_st['spans_dropped_total'], 11)

            # 4. P2-D: CompositeTelemetrySink + TelemetryPipeline aggregate breakdown counters and child authorizer_configured.
            class _StubBreakdownSink:
                destination_id = 'stub_bd'
                is_local_or_private_only = True

                def emit(self, span: TelemetrySpan, *, auth_request: ExportAuthRequest) -> bool:
                    return True

                def flush(self, timeout_seconds: float = 1.0) -> bool:
                    return True

                def close(self, timeout_seconds: float = 0.5) -> None:
                    return None

                def stats(self) -> Dict[str, int]:
                    st = NoopTelemetrySink().stats()
                    st['export_auth_errors_total'] = 2
                    st['export_timeouts_total'] = 3
                    st['dropped_queue_full_total'] = 4
                    st['authorizer_configured'] = 1
                    return st

            comp_bd = CompositeTelemetrySink((_StubBreakdownSink(), fast_mem))
            pipe_bd = TelemetryPipeline(config=TelemetryConfig(enabled=True), sink=comp_bd)
            bd_stats = pipe_bd.stats()
            self.assertEqual(bd_stats['export_auth_errors_total'], 2)
            self.assertEqual(bd_stats['export_timeouts_total'], 3)
            self.assertEqual(bd_stats['dropped_queue_full_total'], 4)
            self.assertEqual(bd_stats['authorizer_configured'], 1)
        finally:
            gate_d.set()

    def test_wave1_3_closed_vocabularies_strict_typing_and_atomic_groups(self) -> None:
        """Verify Wave 1-3 vocabularies, strict prod/dev scalar typing, and atomic attr group caps."""
        from veronica.memory_store import build_untrusted_memory_context_with_count
        from veronica.telemetry.model import BUILTIN_TOOL_NAMES, VALID_ANOMALY_CODES, VALID_PROVIDER_KINDS

        # 1. All Wave 1-3 builtin tools, gemini provider/protocol, and anomaly codes registered
        for tool_name in (
            'sandbox_exec', 'sandbox_glob', 'sandbox_str_replace', 'sandbox_verify_artifact',
            'sandbox_read_tool_result', 'sandbox_list_capabilities', 'sandbox_ensure_capability',
            'sandbox_browser_snapshot', 'sandbox_browser_action', 'sandbox_view_image',
            'present_files', 'artifact_lookup', 'ask_clarification', 'tool_search',
            'memory_search', 'memory_save', 'memory_delete',
        ):
            self.assertIn(tool_name, BUILTIN_TOOL_NAMES)
        self.assertIn('gemini', VALID_PROVIDER_KINDS)
        for anom in (
            'GENERATION_ABORTED', 'TOOL_CLAIM_RECONCILIATION_REQUIRED',
            'VERIFICATION_BLOCKING_DEFECTS', 'COMPLETION_GATE_NUDGE', 'COMPLETION_GATE_FAILED',
        ):
            self.assertIn(anom, VALID_ANOMALY_CODES)

        # 2. Prod vs dev projection: new fields, strict scalar typing, MCP PII stripping, guard & gate enums
        raw_attrs = {
            'veronica.wire_protocol': 'gemini_generate',
            'veronica.provider_kind': 'gemini',
            'veronica.delegation.mode': 'explorer',
            'veronica.delegation.steps_used': 2,
            'veronica.delegation.tools_attempted_count': 3,
            'veronica.delegation.tools_completed_count': 2,
            'veronica.delegation.total_tokens': 450,
            'veronica.delegation.is_subagent_tool': True,
            'veronica.tool_name': 'sandbox_verify_artifact',
            'veronica.tool.source': 'external_mcp',
            'veronica.mcp.server_id': 'acme-jira-prod',
            'veronica.mcp.remote_tool_name': 'search_issues',
            'veronica.tool_proj.slimmed_utf8_bytes': 1024,
            'veronica.verifier.status': 'failed',
            'veronica.verifier.blocking_defect_count': 2,
            'veronica.verifier.warning_defect_count': 1,
            'veronica.vision.is_draft': True,
            'veronica.guard.reason': 'repeated-equivalent-failure',
            'veronica.completion_gate.phase': 'final',
            'veronica.completion_gate.unmet_reasons': [
                'unfinished_plan_steps',
                'stop_reason:step-cap',
                'stop_reason:no-effective-progress',
                'stop_reason:custom-secret-leak',
                'totally-untrusted-string',
            ] + ['output_truncated'] * 20,
            'veronica.harvest.main_loop_prompt_tokens': 100,
            'veronica.harvest.cached_prompt_tokens': 60,
            'veronica.harvest.cache_hit_ratio': 1.75,
            'gen_ai.usage.input_tokens': 100,
            'gen_ai.usage.cache_read.input_tokens': 140,  # clamped to input_tokens=100
        }
        sp_prod = project_span(
            trace_id=generate_trace_id(), span_id=generate_span_id(), parent_span_id='',
            name='veronica.tool.exec', stage='tool.exec', kind='internal', observation_type='span',
            start_time_unix_nano=1000, end_time_unix_nano=2000, status_code='ok', level='DEFAULT',
            status_message='', anomaly_code='GENERATION_ABORTED', code_anchor=ANCHOR_REGISTRY['tool.exec'],
            profile='prod_zero_pii', is_root=False, tenant_bucket='tb', source_id='test:1', source_cut='c1',
            raw_attrs=raw_attrs,
        )
        ap = dict(sp_prod.attributes)
        self.assertEqual(sp_prod.anomaly_code, 'GENERATION_ABORTED')
        self.assertEqual(ap['veronica.wire_protocol'], 'gemini_generate')
        self.assertEqual(ap['veronica.delegation.mode'], 'explorer')
        self.assertEqual(ap['veronica.tool_proj.slimmed_utf8_bytes'], 1024)
        self.assertEqual(ap['veronica.tool_name'], 'sandbox_verify_artifact')
        self.assertEqual(ap['veronica.tool.source'], 'external_mcp')
        self.assertNotIn('veronica.mcp.server_id', ap)
        self.assertNotIn('veronica.mcp.remote_tool_name', ap)
        self.assertEqual(ap['veronica.guard.reason'], 'repeated_equivalent_failure')
        self.assertEqual(
            ap['veronica.completion_gate.unmet_reasons'],
            (
                'unfinished_plan_steps',
                'stop_reason_step_cap',
                'stop_reason_no_effective_progress',
                'stop_reason_other',
                'unknown',
                'output_truncated',
            ),
        )
        self.assertEqual(ap['veronica.harvest.cache_hit_ratio'], 1.0)
        self.assertEqual(ap['gen_ai.usage.cache_read.input_tokens'], 100)

        # dev_whitebox exposes redacted MCP ids AND enforces identical strict scalar types
        sp_dev = project_span(
            trace_id=generate_trace_id(), span_id=generate_span_id(), parent_span_id='',
            name='veronica.tool.exec', stage='tool.exec', kind='internal', observation_type='span',
            start_time_unix_nano=1000, end_time_unix_nano=2000, status_code='ok', level='DEFAULT',
            status_message='', anomaly_code='', code_anchor='',
            profile='dev_whitebox', is_root=False, tenant_bucket='tb', source_id='test:1', source_cut='c1',
            raw_attrs={
                'veronica.mcp.server_id': 'acme-jira-prod',
                'veronica.mcp.remote_tool_name': 'search_issues',
                'veronica.step': True,  # bool rejected for non-neg int!
                'veronica.latency_ms': -5,  # negative rejected!
                'veronica.vision.is_draft': 'yes',  # str rejected for bool!
                'veronica.harvest.main_loop_prompt_tokens': 100,
                'veronica.harvest.cached_prompt_tokens': 50,
                'veronica.harvest.cache_hit_ratio': float('nan'),  # NaN rejected -> trio atomically dropped!
                'veronica.guard.reason': 'no-effective-progress',
            },
            raw_events=[(
                'veronica.completion.gate',
                1500,
                {
                    'veronica.step': -1,
                    'veronica.completion_gate.unmet_reasons': 'not-a-list',
                    'veronica.delegation.is_subagent_tool': 1,
                },
            )],
            raw_links=(SpanLink(
                trace_id=generate_trace_id(),
                span_id=generate_span_id(),
                attributes=(('veronica.verifier.blocking_defect_count', -3), ('veronica.vision.is_draft', True)),
            ),),
        )
        ad = dict(sp_dev.attributes)
        self.assertEqual(ad['veronica.mcp.server_id'], 'acme-jira-prod')
        self.assertEqual(ad['veronica.mcp.remote_tool_name'], 'search_issues')
        self.assertEqual(ad['veronica.guard.reason'], 'no_effective_progress')
        self.assertNotIn('veronica.step', ad)
        self.assertNotIn('veronica.latency_ms', ad)
        self.assertNotIn('veronica.vision.is_draft', ad)
        for k_trio in ('veronica.harvest.main_loop_prompt_tokens', 'veronica.harvest.cached_prompt_tokens', 'veronica.harvest.cache_hit_ratio'):
            self.assertNotIn(k_trio, ad)
        ev_attrs = dict(sp_dev.events[0].attributes)
        self.assertEqual(ev_attrs, {})
        lk_attrs = dict(sp_dev.links[0].attributes)
        self.assertEqual(lk_attrs, {'veronica.vision.is_draft': True})

        # 3. Tight max_attributes_per_span MUST NOT split atomic cache groups
        sp_tight_cache = project_span(
            trace_id=generate_trace_id(), span_id=generate_span_id(), parent_span_id='',
            name='veronica.llm.generation', stage='llm.generation', kind='client', observation_type='generation',
            start_time_unix_nano=1000, end_time_unix_nano=2000, status_code='ok', level='DEFAULT',
            status_message='', anomaly_code='', code_anchor='',
            profile='prod_zero_pii', is_root=False, tenant_bucket='tb', source_id='test:1', source_cut='c1',
            raw_attrs={
                'gen_ai.operation.name': 'chat',
                'gen_ai.usage.cache_read.input_tokens': 40,
                'gen_ai.usage.input_tokens': 100,
            },
            max_attributes_per_span=5,  # 3 base + gen_ai.operation.name + cache_read (cuts off input_tokens!)
        )
        self.assertNotIn('gen_ai.usage.cache_read.input_tokens', dict(sp_tight_cache.attributes))

        sp_tight_trio = project_span(
            trace_id=generate_trace_id(), span_id=generate_span_id(), parent_span_id='',
            name='veronica.agent.run', stage='agent.run', kind='server', observation_type='span',
            start_time_unix_nano=1000, end_time_unix_nano=2000, status_code='ok', level='DEFAULT',
            status_message='', anomaly_code='', code_anchor='',
            profile='prod_zero_pii', is_root=True, tenant_bucket='tb', source_id='test:1', source_cut='c1',
            raw_attrs={
                'veronica.harvest.cache_hit_ratio': 0.5,
                'veronica.harvest.cached_prompt_tokens': 50,
                'veronica.harvest.main_loop_prompt_tokens': 100,
            },
            max_attributes_per_span=5,  # Only 2 of 3 fit -> entire trio dropped atomically
        )
        for k_trio in ('veronica.harvest.main_loop_prompt_tokens', 'veronica.harvest.cached_prompt_tokens', 'veronica.harvest.cache_hit_ratio'):
            self.assertNotIn(k_trio, dict(sp_tight_trio.attributes))

        # SpanLink 8-attribute cap MUST NOT leave orphaned cache_read or split harvest trio in either profile
        for prof in ('prod_zero_pii', 'dev_whitebox'):
            lk_split_cache = SpanLink(
                trace_id=generate_trace_id(),
                span_id=generate_span_id(),
                attributes=(
                    ('gen_ai.operation.name', 'chat'),
                    ('gen_ai.provider.name', 'gemini'),
                    ('gen_ai.request.max_tokens', 512),
                    ('gen_ai.request.model', 'veronica-stub-v1'),
                    ('gen_ai.response.finish_reasons', ('stop',)),
                    ('gen_ai.response.model', 'veronica-stub-v1'),
                    ('gen_ai.system', 'gemini'),
                    ('gen_ai.usage.cache_read.input_tokens', 40),
                    ('gen_ai.usage.input_tokens', 100),  # 9th sorted key -> truncated by 8-attr cap
                ),
            )
            lk_split_trio = SpanLink(
                trace_id=generate_trace_id(),
                span_id=generate_span_id(),
                attributes=(
                    ('gen_ai.operation.name', 'chat'),
                    ('gen_ai.provider.name', 'gemini'),
                    ('gen_ai.request.max_tokens', 512),
                    ('gen_ai.request.model', 'veronica-stub-v1'),
                    ('gen_ai.response.finish_reasons', ('stop',)),
                    ('gen_ai.response.model', 'veronica-stub-v1'),
                    ('veronica.harvest.cache_hit_ratio', 0.5),
                    ('veronica.harvest.cached_prompt_tokens', 50),
                    ('veronica.harvest.main_loop_prompt_tokens', 100),  # 9th sorted key -> truncated by 8-attr cap
                ),
            )
            sp_lk = project_span(
                trace_id=generate_trace_id(), span_id=generate_span_id(), parent_span_id='',
                name='veronica.agent.run', stage='agent.run', kind='server', observation_type='span',
                start_time_unix_nano=1000, end_time_unix_nano=2000, status_code='ok', level='DEFAULT',
                status_message='', anomaly_code='', code_anchor='',
                profile=prof, is_root=True, tenant_bucket='tb', source_id='test:1', source_cut='c1',
                raw_links=(lk_split_cache, lk_split_trio),
            )
            self.assertNotIn('gen_ai.usage.cache_read.input_tokens', dict(sp_lk.links[0].attributes))
            lk1_attrs = dict(sp_lk.links[1].attributes)
            for k_trio in ('veronica.harvest.main_loop_prompt_tokens', 'veronica.harvest.cached_prompt_tokens', 'veronica.harvest.cache_hit_ratio'):
                self.assertNotIn(k_trio, lk1_attrs)

        # 4. expose_code_anchors=False omits code_anchor even for newly added stages
        mem_no_anchor = InMemoryTelemetrySink(destination_id='mem_na')
        auth_na = PrototypeDeploymentExportAuthorizer(allowed_destination_ids=('mem_na',), local_dev_prototype_opt_in=True)
        pipe_na = TelemetryPipeline(
            config=TelemetryConfig(enabled=True, expose_code_anchors=False),
            sink=mem_no_anchor, authorizer=auth_na,
            default_export_eligibility_ref='proto:elig:e2e',
            default_handling_decision_ref='proto:hand:e2e',
            default_operation_auth_ref='proto:oad:e2e',
            source_prefix='test:',
        )
        h_na = pipe_na.start_run(run_id='na-1', tenant_id='t1')
        obs = compose_telemetry_observer(pipe_na, h_na, None)
        assert obs is not None
        obs({'kind': 'completion.gate.nudge', 'step': 1, 'unmet_reasons': ['unfinished_plan_steps', 'stop_reason:step-cap']})
        obs({'kind': 'plan.updated', 'step': 1})
        obs({'kind': 'tool.claim_reconciliation_required', 'step': 1, 'call_id': 'raw-secret-call-1', 'orphan_call_ids': ['c1', 'c2'], 'reason': 'claim-cleanup-failed'})
        obs({'kind': 'tool.started', 'step': 1, 'tool_name': 'sandbox_exec'})
        obs({'kind': 'tool.completed', 'step': 1, 'tool_name': 'sandbox_exec'})
        obs({'kind': 'tool.failed', 'step': 1, 'tool_name': 'sandbox_exec', 'error': 'boom'})
        pipe_na.finish_run(h_na)
        snaps_na = mem_no_anchor.snapshot()
        by_name_na = {s.name: s for s in snaps_na}
        self.assertEqual(
            set(by_name_na.keys()),
            {'veronica.agent.run', 'veronica.completion.gate', 'veronica.plan.updated', 'veronica.tool.claim_reconciliation'},
        )
        for s in snaps_na:
            self.assertEqual(s.code_anchor, '')
        cg_attrs = dict(by_name_na['veronica.completion.gate'].attributes)
        self.assertEqual(cg_attrs['veronica.completion_gate.phase'], 'nudge')
        self.assertEqual(cg_attrs['veronica.completion_gate.unmet_reasons'], ('unfinished_plan_steps', 'stop_reason_step_cap'))
        rec_sp = by_name_na['veronica.tool.claim_reconciliation']
        rec_attrs = dict(rec_sp.attributes)
        self.assertEqual(rec_attrs['veronica.reconciliation.orphan_count'], 2)
        self.assertEqual(rec_attrs['veronica.guard.reason'], 'claim_cleanup_failed')
        self.assertNotIn('veronica.tool_name', rec_attrs)
        self.assertNotIn('raw-secret-call-1', str(rec_sp))

        # 5. build_untrusted_memory_context_with_count reflects exact post-filter, post-truncation count
        block, cnt = build_untrusted_memory_context_with_count(
            [
                {'memory_key': 'good-1', 'scope': 'principal', 'category': 'preference', 'value': 'A' * 120},
                {'memory_key': 'bad-secret', 'scope': 'principal', 'category': 'preference', 'value': 'sk-1234567890abcdef1234'},
                {'memory_key': 'good-2', 'scope': 'principal', 'category': 'preference', 'value': 'B' * 120},
                {'memory_key': 'good-3', 'scope': 'principal', 'category': 'preference', 'value': 'C' * 120},
            ],
            max_chars=340,
        )
        self.assertTrue(block)
        self.assertEqual(cnt, 1)

    def test_langfuse_cache_usage_details_six_row_truth_table(self) -> None:
        """Verify all 6 edge cases of mutually exclusive Langfuse v3/v4 usage_details."""
        cases = (
            # (in, out, cached, total, expected_usage_details)
            (100, 20, 40, 120, {'input': 60, 'input_cache_read': 40, 'output': 20, 'total': 120}),
            (100, 20, 40, None, {'input': 60, 'input_cache_read': 40, 'output': 20, 'total': 120}),
            (100, 20, 40, 135, {'input': 60, 'input_cache_read': 40, 'output': 20, 'total': 135}),
            (None, 20, 40, None, {'output': 20}),
            (0, 20, 40, 20, {'input': 0, 'output': 20, 'total': 20}),
            (100, None, 40, None, {'input': 60, 'input_cache_read': 40}),
            (0, 0, 0, 0, {'input': 0, 'output': 0, 'total': 0}),
            (100, 20, 0, 120, {'input': 100, 'output': 20, 'total': 120}),
        )
        for proj in (LangfuseV3Projection(), LangfuseV4Projection()):
            for in_t, out_t, cache_t, tot_t, expected in cases:
                attrs = {'gen_ai.request.model': 'gpt-4o-mini'}
                if in_t is not None:
                    attrs['gen_ai.usage.input_tokens'] = in_t
                if out_t is not None:
                    attrs['gen_ai.usage.output_tokens'] = out_t
                if cache_t is not None:
                    attrs['gen_ai.usage.cache_read.input_tokens'] = cache_t
                if tot_t is not None:
                    attrs['gen_ai.usage.total_tokens'] = tot_t
                sp = TelemetrySpan(
                    trace_id=generate_trace_id(), span_id=generate_span_id(), parent_span_id='',
                    name='veronica.llm.generation', stage='llm.generation', kind='client',
                    observation_type='generation', start_time_unix_nano=1000, end_time_unix_nano=2000,
                    status_code='ok', level='DEFAULT', status_message='', anomaly_code='',
                    code_anchor='', profile='prod_zero_pii', is_root=False, tenant_bucket='tb',
                    source_id='test:1', source_cut='c1', attributes=tuple(sorted(attrs.items())),
                )
                extras = dict(proj.project_span_extras(sp))
                self.assertEqual(
                    json.loads(str(extras['langfuse.observation.usage_details'])),
                    expected,
                    msg=f'Mismatch for {proj.dialect_name} case {(in_t, out_t, cache_t, tot_t)}',
                )

    def test_telemetry_vocabularies_stay_in_sync_with_runtime_sources(self) -> None:
        """CI drift guard preventing future runtime tools/protocols/spans from silently dropping in telemetry."""
        from veronica.adapters.llm_wire_core import _WIRE_PROTOCOLS
        from veronica.adapters.sandbox_tools import (
            builtin_planner_tool_definitions,
            builtin_sandbox_tool_definitions,
        )
        from veronica.artifact_verifier import _VALID_VERIFICATION_STATUSES
        from veronica.deferred_tools import TOOL_SEARCH_DEFINITION
        from veronica.delegation import ALL_DELEGATION_MODES, SUBAGENT_READONLY_TOOLS
        from veronica.telemetry.model import (
            BUILTIN_TOOL_NAMES,
            VALID_ANOMALY_CODES,
            VALID_SPAN_NAMES,
        )
        from veronica.telemetry.policy import (
            PROD_ZERO_PII_ALLOWED_ATTR_KEYS,
            _DEV_ALLOWED_EXTRA_KEYS,
            _PROD_CLOSED_ENUM_VALUES,
            _STRICT_BOOL_ATTR_KEYS,
            _STRICT_NONNEG_INT_ATTR_KEYS,
            _STRICT_UNIT_RATIO_ATTR_KEYS,
        )

        # 1. All runtime builtin tools must be listed in BUILTIN_TOOL_NAMES
        runtime_builtins = {
            *(td.name for td in builtin_sandbox_tool_definitions(16)),
            *(td.name for td in builtin_planner_tool_definitions()),
            TOOL_SEARCH_DEFINITION.name,
            *SUBAGENT_READONLY_TOOLS,
            'present_files',
            'activate_skill',
            'web_search',
            'web_fetch',
            'ask_clarification',
            'sandbox_view_image',
            'artifact_lookup',
            'update_plan',
            'spawn_subagent',
            'memory_search',
            'memory_save',
            'memory_delete',
        }
        missing_tools = sorted(runtime_builtins - set(BUILTIN_TOOL_NAMES))
        self.assertEqual(
            missing_tools,
            [],
            msg=f'New runtime builtin tools missing from telemetry BUILTIN_TOOL_NAMES: {missing_tools}',
        )

        # 2. All LLM wire protocols, delegation modes, and verifier statuses must stay in closed enums
        missing_protos = sorted(set(_WIRE_PROTOCOLS) - set(_PROD_CLOSED_ENUM_VALUES['veronica.wire_protocol']))
        self.assertEqual(missing_protos, [], msg=f'Wire protocols missing from telemetry policy: {missing_protos}')

        missing_modes = sorted(set(ALL_DELEGATION_MODES) - set(_PROD_CLOSED_ENUM_VALUES['veronica.delegation.mode']))
        self.assertEqual(missing_modes, [], msg=f'Delegation modes missing from telemetry policy: {missing_modes}')

        missing_vstat = sorted(
            set(_VALID_VERIFICATION_STATUSES) - set(_PROD_CLOSED_ENUM_VALUES['veronica.verifier.status'])
        )
        self.assertEqual(missing_vstat, [], msg=f'Verifier statuses missing from telemetry policy: {missing_vstat}')

        # 3. PROD_ZERO_PII_ALLOWED_ATTR_KEYS must be 100% covered by disjoint explicit handlers
        special_handlers = frozenset((
            'gen_ai.request.model',
            'gen_ai.response.model',
            'veronica.offering_id',
            'veronica.provider_id',
            'veronica.tool_name',
            'veronica.anomaly_code',
            'veronica.code_anchor',
            'veronica.stage',
            'veronica.guard.reason',
            'veronica.budget.cap_constraints',
            'gen_ai.response.finish_reasons',
            'veronica.completion_gate.unmet_reasons',
        ))
        enum_keys = frozenset(_PROD_CLOSED_ENUM_VALUES.keys())
        buckets = (
            ('bool', _STRICT_BOOL_ATTR_KEYS),
            ('nonneg_int', _STRICT_NONNEG_INT_ATTR_KEYS),
            ('unit_ratio', _STRICT_UNIT_RATIO_ATTR_KEYS),
            ('enum', enum_keys),
            ('special', special_handlers),
        )
        seen_all: set[str] = set()
        for bname, bset in buckets:
            extra_unlisted = sorted(bset - set(PROD_ZERO_PII_ALLOWED_ATTR_KEYS))
            self.assertEqual(extra_unlisted, [], msg=f'Handler bucket {bname} has keys not in PROD_ZERO_PII_ALLOWED_ATTR_KEYS: {extra_unlisted}')
            overlap = sorted(seen_all & set(bset))
            self.assertEqual(overlap, [], msg=f'Overlapping handler bucket {bname}: {overlap}')
            seen_all.update(bset)
        unhandled = sorted(set(PROD_ZERO_PII_ALLOWED_ATTR_KEYS) - seen_all)
        self.assertEqual(unhandled, [], msg=f'PROD_ZERO_PII_ALLOWED_ATTR_KEYS entries missing explicit type handler: {unhandled}')

        # 4. AST drift scan across src/veronica/: emitted span names, anchors, anomaly codes & attr keys must be registered
        all_known_attr_keys = set(PROD_ZERO_PII_ALLOWED_ATTR_KEYS) | set(_DEV_ALLOWED_EXTRA_KEYS)
        src_root = Path(__file__).resolve().parents[2] / 'src' / 'veronica'
        traced_call_names = frozenset(('record_span', 'span_scope', 'safe_span_scope', 'finish_run', '_record_llm_generation_span'))

        def _iter_str_literals(node: ast.AST) -> list[str]:
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                return [node.value]
            if isinstance(node, ast.IfExp):
                return _iter_str_literals(node.body) + _iter_str_literals(node.orelse)
            return []

        for py_file in sorted(src_root.rglob('*.py')):
            tree = ast.parse(py_file.read_text(encoding='utf-8'), filename=str(py_file))
            rel = py_file.relative_to(src_root)
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                fn_name = (
                    node.func.id if isinstance(node.func, ast.Name)
                    else (node.func.attr if isinstance(node.func, ast.Attribute) else '')
                )
                if fn_name not in traced_call_names:
                    continue
                for kw in node.keywords:
                    if kw.arg == 'name':
                        for lit in _iter_str_literals(kw.value):
                            if lit.startswith('veronica.'):
                                self.assertIn(lit, VALID_SPAN_NAMES, msg=f'Unregistered span name {lit!r} in {rel}:{kw.lineno}')
                    elif kw.arg == 'anchor_key':
                        for lit in _iter_str_literals(kw.value):
                            if lit:
                                self.assertIn(lit, ANCHOR_REGISTRY, msg=f'Unregistered anchor_key {lit!r} in {rel}:{kw.lineno}')
                    elif kw.arg == 'anomaly_code':
                        for lit in _iter_str_literals(kw.value):
                            if lit:
                                self.assertIn(lit, VALID_ANOMALY_CODES, msg=f'Unregistered anomaly_code {lit!r} in {rel}:{kw.lineno}')
                    elif kw.arg == 'attrs' and isinstance(kw.value, ast.Dict):
                        for k_node in kw.value.keys:
                            if isinstance(k_node, ast.Constant) and isinstance(k_node.value, str):
                                key_s = k_node.value
                                if key_s.startswith(('veronica.', 'gen_ai.')):
                                    self.assertIn(
                                        key_s,
                                        all_known_attr_keys,
                                        msg=f'Unregistered telemetry attr key {key_s!r} in {rel}:{k_node.lineno}',
                                    )


if __name__ == '__main__':
    unittest.main()
