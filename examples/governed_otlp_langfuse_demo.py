"""Self-contained zero-dependency OTLP & Langfuse v4 observability demo.

Demonstrates Veronica's pure-stdlib internal tracing pipeline (`CAP-13`) with:
1. Fail-closed default governance for external endpoints without an authoritative BP03R2 authorizer.
2. Full Langfuse v4 OTLP/HTTP JSON trace tree (`x-langfuse-ingestion-version: 4`, Basic Auth,
   parent/child causal spans with monotonic containment, token usage, catalog-allowlisted model)
   in `prod_zero_pii`.
3. `dev_whitebox` URL credential/query-parameter stripping and `reasoning_content` blocking verified
   directly against final wire JSON bytes.
4. Optional `--live` mode to verify synthetic trace ingestion + strict IP-pinned
   `/api/public/v2/observations` readback against a running local or private-VPC Langfuse v4
   instance (never prints secrets).

Run offline (default, zero network/containers required):
    PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py

Run optional live synthetic check against a running local Langfuse v4 stack:
    VERONICA_DEMO_LANGFUSE_URL="http://127.0.0.1:3000" \
    VERONICA_DEMO_LANGFUSE_PUBLIC_KEY="pk-lf-..." \
    VERONICA_DEMO_LANGFUSE_SECRET_KEY="sk-lf-..." \
    PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py --live
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import replace as dataclass_replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import os
import socket
import sys
import threading
import time
from typing import Any, Dict, List, Tuple
from urllib import parse as urlparse

from veronica.adapters.otlp_http_sink import (
    OtlpEgressPolicy,
    OtlpHttpJsonSink,
    OtlpHttpSinkConfig,
    _RedactedSecret,
    build_telemetry_pipeline_from_env,
)
from veronica.adapters.sandbox_egress_boundary import PinnedEgressHttpClient
from veronica.telemetry.model import TelemetryConfig
from veronica.telemetry.pipeline import TelemetryPipeline
from veronica.telemetry.policy import PrototypeDeploymentExportAuthorizer


def _require(condition: bool, message: str) -> None:
    """Assertion helper that always runs even under `python3 -O`."""
    if not condition:
        raise RuntimeError(message)


class _LoopbackOtlpCollector:
    """In-process loopback mock OTLP/HTTP JSON collector for offline verification."""

    def __init__(self) -> None:
        self.batches: List[Tuple[Dict[str, str], bytes]] = []
        self._lock = threading.Lock()
        parent = self

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get('Content-Length') or '0')
                body = self.rfile.read(length) if length > 0 else b''
                hdrs = {k.lower(): v for k, v in self.headers.items()}
                with parent._lock:
                    parent.batches.append((hdrs, body))
                resp = b'{}'
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return None

        self._server = ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
        self.port = int(self._server.server_address[1])
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def endpoint(self) -> str:
        return f'http://127.0.0.1:{self.port}/api/public/otel/v1/traces'

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=2.0)


def _resolve_host_bounded(host: str, port: int, *, timeout_seconds: float = 2.0) -> List[str]:
    try:
        ipaddress.ip_address(host)
        return [host]
    except ValueError:
        pass
    out: List[str] = []
    err: List[BaseException] = []
    done = threading.Event()

    def _run() -> None:
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            seen: List[str] = []
            for info in infos:
                ip_s = str(info[4][0])
                if ip_s not in seen:
                    seen.append(ip_s)
            out.extend(seen)
        except BaseException as exc:
            err.append(exc)
        finally:
            done.set()

    threading.Thread(target=_run, name='veronica-demo-dns', daemon=True).start()
    if not done.wait(timeout=max(0.05, float(timeout_seconds))):
        raise TimeoutError(f'DNS resolution timed out for {host}')
    if err:
        raise RuntimeError(f'DNS resolution failed for {host}: {type(err[0]).__name__}') from None
    return out


def _extract_spans(batches: List[Tuple[Dict[str, str], bytes]]) -> List[Dict[str, Any]]:
    spans: List[Dict[str, Any]] = []
    for _hdrs, raw in batches:
        doc = json.loads(raw.decode('utf-8'))
        for rs in doc.get('resourceSpans') or ():
            for ss in rs.get('scopeSpans') or ():
                for sp in ss.get('spans') or ():
                    spans.append(sp)
    return spans


def _attr_map(span_doc: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for kv in span_doc.get('attributes') or ():
        key = str(kv.get('key', ''))
        val = kv.get('value') or {}
        if 'stringValue' in val:
            out[key] = val['stringValue']
        elif 'intValue' in val:
            out[key] = int(val['intValue'])
        elif 'doubleValue' in val:
            out[key] = float(val['doubleValue'])
        elif 'boolValue' in val:
            out[key] = bool(val['boolValue'])
    return out


def _emit_synthetic_trace(
    pipe: TelemetryPipeline,
    *,
    run_id: str,
    include_secret_error: bool = False,
) -> Tuple[str, str, List[str], Dict[str, str]]:
    h = pipe.start_run(
        run_id=run_id,
        tenant_id='demo-synthetic-tenant-001',
        session_id='demo-synthetic-session-001',
        surface='session_sync',
    )
    _require(h is not None, 'Expected sampled trace handle')
    assert h is not None
    # Keep all child spans strictly inside [root.start_time_unix_nano, root.end_time_unix_nano].
    base_ns = h.now_unix_nano()
    span_ids: List[str] = [h.root_span_id]
    expected_parents: Dict[str, str] = {h.root_span_id: ''}

    sid_ing = pipe.record_span(
        h,
        name='veronica.ingress.route_and_policy',
        stage='ingress.route_and_policy',
        start_time_unix_nano=base_ns + 100_000,
        end_time_unix_nano=base_ns + 500_000,
        anchor_key='ingress.route_and_policy',
        attrs={
            'gen_ai.request.model': 'veronica-stub-v1',
            'veronica.capability.tools_exposed_count': 6,
            'veronica.capability.deferred_tools_count': 4,
            'veronica.capability.sandbox_enabled': True,
            'veronica.capability.planner_enabled': True,
            'veronica.capability.external_mcp_enabled': True,
            'veronica.capability.external_mcp_tools_count': 2,
            'veronica.capability.external_mcp_errors_count': 0,
            'veronica.capability.memory_enabled': True,
            'veronica.memory.injected_count': 2,
            'veronica.recovery.receipt_injected': False,
            'veronica.routing.fallback_count': 1,
        },
    )
    sid_cmp = pipe.record_span(
        h,
        name='veronica.context.compaction',
        stage='context.compaction',
        start_time_unix_nano=base_ns + 600_000,
        end_time_unix_nano=base_ns + 1_200_000,
        anchor_key='context.compaction',
        attrs={
            'veronica.compaction.tier': 'L1_micro',
            'veronica.compaction.mode': 'micro',
            'veronica.compaction.trigger': 'automatic',
            'veronica.compaction.tokens_before': 3200,
            'veronica.compaction.tokens_after': 1850,
        },
    )
    sid_llm = pipe.record_span(
        h,
        name='veronica.llm.generation',
        stage='llm.generation',
        kind='client',
        observation_type='generation',
        start_time_unix_nano=base_ns + 1_300_000,
        end_time_unix_nano=base_ns + 3_500_000,
        anchor_key='llm.generation',
        attrs={
            'gen_ai.operation.name': 'chat',
            'gen_ai.provider.name': 'gemini',
            'gen_ai.request.model': 'veronica-stub-v1',
            'gen_ai.response.model': 'veronica-stub-v1',
            'veronica.provider_kind': 'gemini',
            'veronica.wire_protocol': 'gemini_generate',
            'gen_ai.usage.input_tokens': 142,
            'gen_ai.usage.cache_read.input_tokens': 80,
            'gen_ai.usage.output_tokens': 58,
            'gen_ai.usage.total_tokens': 200,
            'veronica.ttfe_ms': 18,
            'veronica.finish_reason': 'tool_calls',
            'veronica.diag.input.summary': 'Synthetic prompt canary MUST_NOT_EXPORT_IN_PROD',
            'veronica.diag.output.summary': 'Synthetic tool plan summary',
            'reasoning_content': 'FORBIDDEN_CHAIN_OF_THOUGHT_CANARY',
        },
    )
    tool_err = (
        'upstream failed calling https://svc:DEMO_PASS_9988@oauth.example.test/a(b)'
        '?client_secret=(DEMO_CLIENT_SECRET_7766)&x-api-key=DEMO_API_KEY_5544#frag'
        if include_secret_error
        else ''
    )
    sid_tool = pipe.record_span(
        h,
        name='veronica.tool.exec',
        stage='tool.exec',
        start_time_unix_nano=base_ns + 3_600_000,
        end_time_unix_nano=base_ns + 4_500_000,
        anchor_key='tool.exec',
        status_code='error' if include_secret_error else 'ok',
        level='ERROR' if include_secret_error else 'WARNING',
        status_message=tool_err,
        anomaly_code='' if include_secret_error else 'VERIFICATION_BLOCKING_DEFECTS',
        attrs={
            'veronica.tool_name': 'sandbox_verify_artifact',
            'veronica.tool.source': 'builtin',
            'veronica.tool_ok': not include_secret_error,
            'veronica.parallel_batch_size': 2,
            'veronica.verifier.status': 'failed',
            'veronica.verifier.blocking_defect_count': 1,
            'veronica.verifier.warning_defect_count': 0,
            'veronica.diag.input.summary': tool_err if include_secret_error else 'path=/mnt/user-data/outputs/report.pdf',
        },
    )
    sid_del = pipe.record_span(
        h,
        name='veronica.delegation.run',
        stage='delegation.run',
        start_time_unix_nano=base_ns + 4_600_000,
        end_time_unix_nano=base_ns + 5_300_000,
        anchor_key='delegation.run',
        attrs={
            'veronica.surface': 'delegation',
            'veronica.delegation.mode': 'explorer',
            'veronica.delegation.steps_used': 2,
            'veronica.delegation.tools_attempted_count': 1,
            'veronica.delegation.tools_completed_count': 1,
            'veronica.delegation.total_tokens': 90,
        },
    )
    sid_sub_tool = ''
    if sid_del:
        del_handle = h.child(sid_del)
        sid_sub_tool = pipe.record_span(
            del_handle,
            name='veronica.tool.exec',
            stage='tool.exec',
            start_time_unix_nano=base_ns + 4_700_000,
            end_time_unix_nano=base_ns + 5_100_000,
            anchor_key='tool.exec',
            attrs={
                'veronica.tool_name': 'sandbox_grep',
                'veronica.tool.source': 'builtin',
                'veronica.tool_ok': True,
                'veronica.delegation.is_subagent_tool': True,
            },
        )
    sid_gate = pipe.record_span(
        h,
        name='veronica.completion.gate',
        stage='completion.gate',
        observation_type='event',
        start_time_unix_nano=base_ns + 5_400_000,
        end_time_unix_nano=base_ns + 5_400_000,
        level='WARNING',
        anomaly_code='COMPLETION_GATE_NUDGE',
        anchor_key='completion.gate',
        attrs={
            'veronica.completion_gate.phase': 'nudge',
            'veronica.completion_gate.unmet_reasons': ('unrepaired_verification_defects',),
            'veronica.step': 1,
        },
    )
    sid_proj = pipe.record_span(
        h,
        name='veronica.tool.projection',
        stage='tool.projection',
        start_time_unix_nano=base_ns + 5_500_000,
        end_time_unix_nano=base_ns + 5_800_000,
        anchor_key='tool.projection',
        attrs={
            'veronica.tool_name': 'sandbox_grep',
            'veronica.tool_proj.raw_utf8_bytes': 24576,
            'veronica.tool_proj.slimmed_utf8_bytes': 16384,
            'veronica.tool_proj.projected_utf8_bytes': 2048,
            'veronica.tool_proj.result_ref_present': True,
            'veronica.tool_proj.source_truncated': False,
            'veronica.tool_proj.destructive_truncation': False,
        },
    )
    # Wait past the synthetic child end timestamp so root end_time_unix_nano encloses all children.
    while h.now_unix_nano() < (base_ns + 6_200_000):
        time.sleep(0.002)
    pipe.finish_run(
        h,
        status_code='ok',
        level='DEFAULT',
        attrs={
            'veronica.harvest.task_outcome': 'completed',
            'veronica.harvest.total_tokens': 290,
            'veronica.harvest.main_loop_prompt_tokens': 142,
            'veronica.harvest.cached_prompt_tokens': 80,
            'veronica.harvest.cache_hit_ratio': round(80 / 142, 4),
        },
    )
    for sid in (sid_ing, sid_cmp, sid_llm, sid_tool, sid_del, sid_gate, sid_proj):
        if sid:
            span_ids.append(sid)
            expected_parents[sid] = h.root_span_id
    if sid_sub_tool and sid_del:
        span_ids.append(sid_sub_tool)
        expected_parents[sid_sub_tool] = sid_del
    return h.trace_id, h.root_span_id, span_ids, expected_parents


def run_offline_demo() -> None:
    print('=== 1. Fail-Closed Default Governance (External Langfuse Cloud Without BP03R2 Authorizer) ===')
    saved_env = dict(os.environ)
    try:
        os.environ.clear()
        os.environ.update({
            'VERONICA_OTLP_EXPORT_ENABLED': 'true',
            'VERONICA_OTLP_ENDPOINT': 'https://cloud.langfuse.com/api/public/otel/v1/traces',
            'VERONICA_OTLP_PROJECTION': 'langfuse_v4',
            'VERONICA_OTLP_PROFILE': 'prod_zero_pii',
            'VERONICA_LANGFUSE_PUBLIC_KEY': 'pk-lf-synthetic-demo',
            'VERONICA_LANGFUSE_SECRET_KEY': 'sk-lf-synthetic-demo',
            'VERONICA_OTLP_KNOWN_SAFE_MODELS': 'veronica-stub-v1',
            'VERONICA_OTLP_KNOWN_SAFE_PROVIDERS': 'stub',
        })
        cloud_pipe = build_telemetry_pipeline_from_env()
        try:
            h_denied = cloud_pipe.start_run(run_id='runtime-demo-denied', tenant_id='acme', surface='session_sync')
            cloud_pipe.finish_run(h_denied)
            st_denied = cloud_pipe.stats()
            _require(st_denied['telemetry_enabled'] == 1, 'Expected telemetry_enabled=1')
            _require(st_denied['authorizer_configured'] == 0, 'Expected authorizer_configured=0')
            _require(st_denied['spans_exported_total'] == 0, 'Expected spans_exported_total=0')
            _require(st_denied['auth_denied_total'] >= 1, 'Expected auth_denied_total>=1')
            print(
                f"  Verified fail-closed external runtime export: enabled={st_denied['telemetry_enabled']} "
                f"authorizer_configured={st_denied['authorizer_configured']} "
                f"auth_denied_total={st_denied['auth_denied_total']} exported={st_denied['spans_exported_total']}"
            )
        finally:
            cloud_pipe.close(timeout_seconds=0.5)
    finally:
        os.environ.clear()
        os.environ.update(saved_env)

    print('\n=== 2. Offline Loopback Langfuse v4 Trace Tree (`prod_zero_pii`) ===')
    collector = _LoopbackOtlpCollector()
    try:
        egress = OtlpEgressPolicy(
            allowed_host='127.0.0.1',
            allowed_port=collector.port,
            allowed_path='/api/public/otel/v1/traces',
            allow_insecure_local_http=True,
            allowed_private_cidrs=('127.0.0.1/32', '::1/128'),
            allow_public_https=False,
        )
        cfg_prod = OtlpHttpSinkConfig(
            endpoint=collector.endpoint,
            destination_id='demo_langfuse_v4_local',
            egress_policy=egress,
            profile='prod_zero_pii',
            projection='langfuse_v4',
            basic_user=_RedactedSecret('pk-lf-synthetic-demo'),
            basic_password=_RedactedSecret('sk-lf-synthetic-demo'),
            flush_interval_seconds=0.05,
        )
        auth_prod = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('demo_langfuse_v4_local',),
            local_dev_prototype_opt_in=True,
            allow_dev_whitebox=False,
        )
        sink_prod = OtlpHttpJsonSink(cfg_prod, authorizer=auth_prod)
        pipe_prod = TelemetryPipeline(
            config=TelemetryConfig(
                enabled=True,
                profile='prod_zero_pii',
                known_safe_models=frozenset(('veronica-stub-v1',)),
                known_safe_providers=frozenset(('stub',)),
            ),
            sink=sink_prod,
            authorizer=auth_prod,
            default_export_eligibility_ref='proto:elig:local-dev',
            default_handling_decision_ref='proto:hand:local-dev',
            default_operation_auth_ref='proto:oad:local-dev',
            source_prefix='test:',
        )
        try:
            trace_id, root_id, expected_ids, expected_parents = _emit_synthetic_trace(
                pipe_prod, run_id='demo-prod-zero-pii-1'
            )
            flushed = pipe_prod.flush(timeout_seconds=2.0)
            _require(flushed, 'Expected offline prod_zero_pii flush to succeed')
            st_prod = pipe_prod.stats()
        finally:
            pipe_prod.close(timeout_seconds=1.0)

        _require(bool(collector.batches), 'Expected at least one OTLP batch')
        hdrs_prod = collector.batches[0][0]
        _require(hdrs_prod.get('x-langfuse-ingestion-version') == '4', 'Expected x-langfuse-ingestion-version=4')
        _require(hdrs_prod.get('authorization', '').startswith('Basic '), 'Expected Basic auth header')
        spans_prod = _extract_spans(collector.batches)
        _require(len(spans_prod) == len(expected_ids) == 9, f'Expected 9 spans, got {len(spans_prod)}')
        by_id = {sp['spanId']: sp for sp in spans_prod}
        _require(set(by_id.keys()) == set(expected_ids), 'Exported span IDs mismatch')
        root_sp = by_id[root_id]
        _require(not root_sp.get('parentSpanId'), 'Root span must not carry parentSpanId')
        root_start = int(root_sp['startTimeUnixNano'])
        root_end = int(root_sp['endTimeUnixNano'])
        for sid, sp in by_id.items():
            _require(sp['traceId'] == trace_id, 'Child span traceId mismatch')
            exp_parent = expected_parents[sid]
            if not exp_parent:
                _require(not sp.get('parentSpanId'), 'Root span must not have parentSpanId')
            else:
                _require(
                    sp.get('parentSpanId') == exp_parent,
                    f'Span {sp["name"]} parentSpanId mismatch: {sp.get("parentSpanId")} != {exp_parent}',
                )
                _require(
                    root_start <= int(sp['startTimeUnixNano']) <= int(sp['endTimeUnixNano']) <= root_end,
                    f'Child span {sp["name"]} outside root timeline bounds',
                )
        wire_prod = b''.join(body for _h, body in collector.batches).decode('utf-8')
        for forbidden in (
            'MUST_NOT_EXPORT_IN_PROD',
            'FORBIDDEN_CHAIN_OF_THOUGHT_CANARY',
            'demo-synthetic-tenant-001',
            'demo-synthetic-session-001',
        ):
            _require(forbidden not in wire_prod, f'Forbidden marker leaked in prod_zero_pii: {forbidden}')

        llm_sp = next(sp for sp in spans_prod if sp['name'] == 'veronica.llm.generation')
        llm_attrs = _attr_map(llm_sp)
        _require(llm_attrs.get('langfuse.observation.type') == 'generation', 'Expected Langfuse generation type')
        _require(llm_attrs.get('gen_ai.request.model') == 'veronica-stub-v1', 'Expected allowlisted model')
        _require(llm_attrs.get('veronica.wire_protocol') == 'gemini_generate', 'Expected gemini_generate wire_protocol')
        _require(llm_attrs.get('gen_ai.usage.cache_read.input_tokens') == 80, 'Expected cache_read=80')
        _require(
            json.loads(str(llm_attrs.get('langfuse.observation.usage_details') or '{}'))
            == {'input': 62, 'input_cache_read': 80, 'output': 58, 'total': 200},
            'Expected mutually exclusive Langfuse usage_details with input_cache_read',
        )
        del_sp = next(sp for sp in spans_prod if sp['name'] == 'veronica.delegation.run')
        _require(_attr_map(del_sp).get('veronica.delegation.mode') == 'explorer', 'Expected delegation mode explorer')
        print(
            f"  Exported trace_id={trace_id[:12]}... spans={len(spans_prod)} "
            f"header(x-langfuse-ingestion-version)={hdrs_prod.get('x-langfuse-ingestion-version')} "
            f"model={llm_attrs.get('gen_ai.request.model')} wire={llm_attrs.get('veronica.wire_protocol')} "
            f"usage_details={llm_attrs.get('langfuse.observation.usage_details')} "
            f"exported_total={st_prod['spans_exported_total']}"
        )

        print('\n=== 3. `dev_whitebox` URL Credential Stripping & Reasoning Isolation ===')
        collector.batches.clear()
        cfg_wb = OtlpHttpSinkConfig(
            endpoint=collector.endpoint,
            destination_id='demo_langfuse_v4_wb',
            egress_policy=egress,
            profile='dev_whitebox',
            projection='langfuse_v4',
            basic_user=_RedactedSecret('pk-lf-synthetic-demo'),
            basic_password=_RedactedSecret('sk-lf-synthetic-demo'),
            flush_interval_seconds=0.05,
        )
        auth_wb = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('demo_langfuse_v4_wb',),
            local_dev_prototype_opt_in=True,
            allow_dev_whitebox=True,
        )
        sink_wb = OtlpHttpJsonSink(cfg_wb, authorizer=auth_wb)
        pipe_wb = TelemetryPipeline(
            config=TelemetryConfig(
                enabled=True,
                profile='dev_whitebox',
                known_safe_models=frozenset(('veronica-stub-v1',)),
                known_safe_providers=frozenset(('stub',)),
            ),
            sink=sink_wb,
            authorizer=auth_wb,
            default_export_eligibility_ref='proto:elig:local-dev',
            default_handling_decision_ref='proto:hand:local-dev',
            default_operation_auth_ref='proto:oad:local-dev',
            source_prefix='test:',
        )
        try:
            trace_wb, _root_wb, _, _ = _emit_synthetic_trace(
                pipe_wb, run_id='demo-whitebox-1', include_secret_error=True
            )
            flushed_wb = pipe_wb.flush(timeout_seconds=2.0)
            _require(flushed_wb, 'Expected offline dev_whitebox flush to succeed')
        finally:
            pipe_wb.close(timeout_seconds=1.0)

        wire_wb = b''.join(body for _h, body in collector.batches).decode('utf-8')
        _require('[REDACTED_QUERY]' in wire_wb, 'Expected redacted query marker in dev_whitebox wire payload')
        for secret in (
            'DEMO_PASS_9988',
            'DEMO_CLIENT_SECRET_7766',
            'DEMO_API_KEY_5544',
            'FORBIDDEN_CHAIN_OF_THOUGHT_CANARY',
            'demo-synthetic-tenant-001',
        ):
            _require(secret not in wire_wb, f'Secret canary leaked in dev_whitebox: {secret}')
        print(
            f'  Exported redacted dev_whitebox trace_id={trace_wb[:12]}... '
            'verified URL credentials stripped ([REDACTED_QUERY]) and zero secret/reasoning leaks.'
        )
    finally:
        collector.close()


def run_live_demo() -> None:
    base_url = os.environ.get('VERONICA_DEMO_LANGFUSE_URL', '').strip().rstrip('/')
    pk = os.environ.get('VERONICA_DEMO_LANGFUSE_PUBLIC_KEY', '').strip()
    sk = os.environ.get('VERONICA_DEMO_LANGFUSE_SECRET_KEY', '').strip()
    if not (base_url and pk and sk):
        raise SystemExit(
            'Live mode requires VERONICA_DEMO_LANGFUSE_URL, VERONICA_DEMO_LANGFUSE_PUBLIC_KEY, '
            'and VERONICA_DEMO_LANGFUSE_SECRET_KEY.'
        )
    raw_cidrs = os.environ.get('VERONICA_DEMO_LANGFUSE_ALLOWED_PRIVATE_CIDRS', '').strip()
    parsed = urlparse.urlsplit(base_url)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or '').lower()
    port = parsed.port or (443 if scheme == 'https' else 80)
    private_cidrs = tuple(c.strip() for c in raw_cidrs.split(',') if c.strip())
    if not private_cidrs and scheme == 'http':
        private_cidrs = ('127.0.0.1/32', '::1/128')
    if not private_cidrs:
        raise SystemExit(
            'Prototype demo authorizer refuses public HTTPS endpoints by design. '
            'Target a local loopback or private-VPC Langfuse v4 instance with '
            'VERONICA_DEMO_LANGFUSE_ALLOWED_PRIVATE_CIDRS set.'
        )

    print(f'\n=== 4. Live Synthetic Langfuse v4 Check ({scheme}://{host}:{port}) ===')
    otlp_path = '/api/public/otel/v1/traces'
    egress = OtlpEgressPolicy(
        allowed_host=host,
        allowed_port=port,
        allowed_path=otlp_path,
        allow_insecure_local_http=(scheme == 'http'),
        allowed_private_cidrs=private_cidrs,
        allow_public_https=False,
        connect_timeout_seconds=3.0,
        read_timeout_seconds=5.0,
    )
    cfg = OtlpHttpSinkConfig(
        endpoint=f'{base_url}{otlp_path}',
        destination_id='demo_langfuse_v4_live',
        egress_policy=egress,
        profile='prod_zero_pii',
        projection='langfuse_v4',
        basic_user=_RedactedSecret(pk),
        basic_password=_RedactedSecret(sk),
        flush_interval_seconds=0.1,
    )
    auth = PrototypeDeploymentExportAuthorizer(
        allowed_destination_ids=('demo_langfuse_v4_live',),
        local_dev_prototype_opt_in=True,
        allow_dev_whitebox=False,
    )
    sink = OtlpHttpJsonSink(cfg, authorizer=auth)
    pipe = TelemetryPipeline(
        config=TelemetryConfig(
            enabled=True,
            profile='prod_zero_pii',
            known_safe_models=frozenset(('veronica-stub-v1',)),
            known_safe_providers=frozenset(('stub',)),
        ),
        sink=sink,
        authorizer=auth,
        default_export_eligibility_ref='proto:elig:local-dev',
        default_handling_decision_ref='proto:hand:local-dev',
        default_operation_auth_ref='proto:oad:local-dev',
        source_prefix='test:',
    )
    try:
        trace_id, root_id, expected_ids, expected_parents = _emit_synthetic_trace(
            pipe, run_id=f'demo-live-{int(time.time())}'
        )
        flushed_live = pipe.flush(timeout_seconds=5.0)
        _require(flushed_live, 'Expected live Langfuse v4 flush to succeed')
        st = pipe.stats()
        _require(st['spans_exported_total'] == len(expected_ids), f'Unexpected exported span count: {st}')
    finally:
        pipe.close(timeout_seconds=1.0)

    # Read back via Langfuse v4 Public API v2 using strict OtlpEgressPolicy CIDR & IP pinning (P1-E).
    read_path = '/api/public/v2/observations'
    read_egress = OtlpEgressPolicy(
        allowed_host=host,
        allowed_port=port,
        allowed_path=read_path,
        allow_insecure_local_http=(scheme == 'http'),
        allowed_private_cidrs=private_cidrs,
        allow_public_https=False,
        connect_timeout_seconds=3.0,
        read_timeout_seconds=5.0,
    )
    client = PinnedEgressHttpClient(read_egress.to_base_safe_policy())
    basic = base64.b64encode(f'{pk}:{sk}'.encode('utf-8')).decode('ascii')
    base_read_url = f'{base_url}{read_path}'
    query = urlparse.urlencode({'traceId': trace_id, 'limit': '20', 'fields': 'core,basic,time,model,usage'})
    expected_set = set(expected_ids)
    deadline = time.monotonic() + 15.0
    matched_rows: List[Dict[str, Any]] = []
    while time.monotonic() < deadline:
        rem = deadline - time.monotonic()
        if rem <= 0.0:
            break
        ips = _resolve_host_bounded(host, port, timeout_seconds=min(2.0, rem))
        verified_target = read_egress.resolve_with_ips(base_read_url, ips)
        query_target = dataclass_replace(
            verified_target,
            url=f'{base_read_url}?{query}',
            path_and_query=f'{read_path}?{query}',
        )
        status, _hdrs, body = client.request_resolved_bytes(
            'GET',
            query_target,
            headers={'Authorization': f'Basic {basic}', 'Accept': 'application/json'},
            timeout=min(3.0, max(0.05, deadline - time.monotonic())),
            deadline_monotonic=deadline,
        )
        if status == 200:
            rows = json.loads(body.decode('utf-8')).get('data') or []
            seen_ids = [str(r.get('id')) for r in rows]
            by_obs_id = {str(r.get('id')): r for r in rows}
            if len(seen_ids) == len(by_obs_id) and set(by_obs_id.keys()) == expected_set:
                matched_rows = [by_obs_id[oid] for oid in expected_ids]
                break
        time.sleep(0.4)

    _require(len(matched_rows) == len(expected_ids), f'Did not observe exact expected ID set ({len(expected_ids)}) in Langfuse v4')
    for row in matched_rows:
        oid = str(row.get('id'))
        _require(str(row.get('traceId')) == trace_id, 'Readback observation traceId mismatch')
        exp_parent = expected_parents[oid]
        if not exp_parent:
            _require(not row.get('parentObservationId'), 'Readback root observation must not have a parentObservationId')
        else:
            _require(
                str(row.get('parentObservationId')) == exp_parent,
                f'Readback observation {row.get("name")} parent mismatch',
            )
    gen_row = next(r for r in matched_rows if r.get('name') == 'veronica.llm.generation')
    _require(
        gen_row.get('usageDetails') == {'input': 62, 'input_cache_read': 80, 'output': 58, 'total': 200},
        f'Unexpected live Langfuse v4 usageDetails: {gen_row.get("usageDetails")}',
    )
    print(
        f'  Live Langfuse v4 readback verified: trace_id={trace_id} '
        f'observations={len(matched_rows)} usageDetails={gen_row.get("usageDetails")}'
    )


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Veronica OTLP & Langfuse v4 zero-dependency demo')
    parser.add_argument(
        '--live',
        action='store_true',
        help='Also run an explicit synthetic live trace check against a local/private Langfuse v4 instance.',
    )
    args = parser.parse_args(argv)
    run_offline_demo()
    if args.live:
        run_live_demo()
    print('\nDEMO_PASSED: Governed OTLP/Langfuse v4 trace tree, redaction boundaries, and fail-closed authorization verified.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
