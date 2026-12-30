"""Live ingestion + readback smoke test against a real pinned self-hosted Langfuse v4 instance.

Gate policy:
- Executes ONLY when `VERONICA_TEST_LANGFUSE_URL`, `VERONICA_TEST_LANGFUSE_PUBLIC_KEY`, and
  `VERONICA_TEST_LANGFUSE_SECRET_KEY` are explicitly provided in the environment.
- Offline mock OTLP tests do NOT declare real Langfuse v4 compatibility proven; this smoke test
  is the formal readback qualification gate proving real native v4 OTLP ingestion
  (`projection='langfuse_v4'`, `x-langfuse-ingestion-version: 4`), full parent-child tree
  integrity (exact `traceId` + observation ID set) via `/api/public/v2/observations`,
  `GENERATION` type, model name, `12/18/30` `usageDetails`, status/level rendering,
  `prod_zero_pii` full-payload (including `metadata`) zero-leak isolation, and `dev_whitebox`
  `sessionId` + redacted diagnostic IO + obfuscated-secret scrubbing in Langfuse v4.
- Readback uses `PinnedEgressHttpClient` (exact pinned host/port, CIDR validation, zero redirects,
  no ambient proxy) with strict absolute monotonic deadline enforcement across DNS and HTTP,
  immediate failure on permanent HTTP 4xx / egress errors, and leak-safe diagnostic errors.
"""

from __future__ import annotations

import base64
from dataclasses import replace
import json
import os
import socket
import threading
import time
from typing import Any, Mapping, Sequence
import unittest
from urllib import parse as urlparse

from veronica.adapters.otlp_http_sink import (
    OtlpEgressError,
    OtlpEgressPolicy,
    OtlpHttpJsonSink,
    OtlpHttpSinkConfig,
    _RedactedSecret,
)
from veronica.adapters.sandbox_egress_boundary import PinnedEgressHttpClient, SandboxEgressError
from veronica.telemetry.model import TelemetryConfig
from veronica.telemetry.pipeline import TelemetryPipeline
from veronica.telemetry.policy import PrototypeDeploymentExportAuthorizer, contains_normalized_token


_LF_URL = os.environ.get('VERONICA_TEST_LANGFUSE_URL', '').strip().rstrip('/')
_LF_PK = os.environ.get('VERONICA_TEST_LANGFUSE_PUBLIC_KEY', '').strip()
_LF_SK = os.environ.get('VERONICA_TEST_LANGFUSE_SECRET_KEY', '').strip()
_LF_PRIVATE_CIDRS = tuple(
    c.strip()
    for c in os.environ.get('VERONICA_TEST_LANGFUSE_ALLOWED_PRIVATE_CIDRS', '').split(',')
    if c.strip()
)


def _live_smoke_private_cidrs(scheme: str) -> tuple[str, ...]:
    if _LF_PRIVATE_CIDRS:
        return _LF_PRIVATE_CIDRS
    if scheme == 'http':
        return ('127.0.0.1/32', '::1/128')
    return ()
_RETRYABLE_READBACK_4XX = frozenset((408, 425, 429))


def _is_permanent_readback_status(status: int) -> bool:
    return 400 <= status < 500 and status not in _RETRYABLE_READBACK_4XX


class _ReadbackPermanentFailure(Exception):
    """Internal sentinel for permanent HTTP / egress readback failures (never echoes raw body/message)."""

    def __init__(self, summary: str) -> None:
        self.summary = summary
        super().__init__(summary)


def _find_forbidden_token_leak(
    payload: Any,
    forbidden_tokens: Sequence[str],
    *,
    _path: str = '$',
    _depth: int = 0,
) -> tuple[int, str] | None:
    """Recursively scan payload (including nested JSON strings) without echoing leaked keys or values."""
    if _depth > 16:
        return (0, f'{_path}<max_depth>')
    if isinstance(payload, Mapping):
        for k_idx, (k, v) in enumerate(payload.items()):
            ks = str(k)
            for idx, tok in enumerate(forbidden_tokens):
                if contains_normalized_token(ks, tok):
                    return (idx, f'{_path}.<key#{k_idx}>')
            hit = _find_forbidden_token_leak(v, forbidden_tokens, _path=f'{_path}.<entry#{k_idx}>', _depth=_depth + 1)
            if hit is not None:
                return hit
        return None
    if isinstance(payload, (list, tuple)):
        for i, item in enumerate(payload):
            hit = _find_forbidden_token_leak(item, forbidden_tokens, _path=f'{_path}[{i}]', _depth=_depth + 1)
            if hit is not None:
                return hit
        return None
    if isinstance(payload, str):
        for idx, tok in enumerate(forbidden_tokens):
            if contains_normalized_token(payload, tok):
                return (idx, _path)
        stripped = payload.strip()
        if stripped and stripped[0] in ('{', '[', '"'):
            try:
                nested = json.loads(stripped)
            except Exception:
                nested = None
            if nested is not None and nested != payload:
                hit = _find_forbidden_token_leak(nested, forbidden_tokens, _path=f'{_path}<json>', _depth=_depth + 1)
                if hit is not None:
                    return hit
    elif payload is not None and not isinstance(payload, bool):
        for idx, tok in enumerate(forbidden_tokens):
            if contains_normalized_token(payload, tok):
                return (idx, _path)
    return None


def _decode_json_field(val: Any) -> Any:
    cur = val
    for _ in range(3):
        if isinstance(cur, str):
            s = cur.strip()
            if s and s[0] in ('{', '[', '"'):
                try:
                    nxt = json.loads(s)
                    if nxt != cur:
                        cur = nxt
                        continue
                except Exception:
                    break
        break
    return cur


def _resolve_host_bounded(host: str, port: int, timeout_seconds: float) -> list[str]:
    if timeout_seconds <= 0.0:
        raise TimeoutError('dns-resolve-timeout')
    result: dict[str, object] = {}

    def _worker() -> None:
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            result['ips'] = list(
                dict.fromkeys(str(info[4][0]).split('%', 1)[0] for info in infos if info[4])
            )
        except Exception as exc:
            result['exc'] = exc

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    t.join(timeout=timeout_seconds)
    if t.is_alive():
        raise TimeoutError('dns-resolve-timeout')
    if 'exc' in result:
        raise result['exc']  # type: ignore[misc]
    return list(result.get('ips') or [])  # type: ignore[arg-type]


def _poll_v2_observations(
    *,
    base_url: str,
    host: str,
    port: int,
    scheme: str,
    pk: str,
    sk: str,
    trace_id: str,
    expected_ids: set[str],
    timeout_seconds: float = 20.0,
) -> list[dict]:
    read_path = '/api/public/v2/observations'
    private_cidrs = _live_smoke_private_cidrs(scheme)
    read_egress = OtlpEgressPolicy(
        allowed_host=host,
        allowed_port=port,
        allowed_path=read_path,
        allow_insecure_local_http=(scheme == 'http'),
        allowed_private_cidrs=private_cidrs,
        allow_public_https=(scheme == 'https' and not private_cidrs),
        connect_timeout_seconds=3.0,
        read_timeout_seconds=5.0,
    )
    read_client = PinnedEgressHttpClient(read_egress.to_base_safe_policy())
    basic = base64.b64encode(f'{pk}:{sk}'.encode('utf-8')).decode('ascii')
    base_read_url = f'{base_url}{read_path}'
    query = urlparse.urlencode({
        'traceId': trace_id,
        'limit': '20',
        'fields': 'core,basic,time,io,metadata,model,usage',
    })

    timeout_budget = float(timeout_seconds)
    deadline = time.monotonic() + timeout_budget
    last_status: int | None = None
    last_error = 'no_attempt'
    last_count = 0

    if timeout_budget <= 0.0:
        raise AssertionError(
            f'Langfuse v4 did not expose expected observations ({len(expected_ids)}) within {timeout_budget:.6f}s '
            '(last_status=None, last_count=0, last_error=non_positive_timeout_budget)'
        )

    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0.0:
            break
        try:
            ips = _resolve_host_bounded(host, port, timeout_seconds=min(2.0, remaining))
            # Enforce the exact OtlpEgressPolicy CIDR & mixed-IP checks on the pinned readback target (P1-10).
            verified_target = read_egress.resolve_with_ips(base_read_url, ips)
            query_target = replace(
                verified_target,
                url=f'{base_read_url}?{query}',
                path_and_query=f'{read_path}?{query}',
            )
            http_rem = deadline - time.monotonic()
            if http_rem <= 0.0:
                last_error = 'deadline_exhausted_before_http'
                break
            st, _hdrs, body = read_client.request_resolved_bytes(
                'GET',
                query_target,
                headers={'Authorization': f'Basic {basic}', 'Accept': 'application/json'},
                timeout=min(3.0, http_rem),
                deadline_monotonic=deadline,
            )
            last_status = st
            if _is_permanent_readback_status(st):
                raise _ReadbackPermanentFailure(
                    f'Langfuse v4 v2 observations readback failed permanently with HTTP {st}'
                )
            if time.monotonic() >= deadline:
                last_error = 'deadline_exceeded_after_http'
                break
            if st == 200:
                doc = json.loads(body.decode('utf-8'))
                if time.monotonic() >= deadline:
                    last_error = 'deadline_exceeded_after_decode'
                    break
                rows = doc.get('data') or []
                last_count = len(rows)
                row_ids = {str(o.get('id')) for o in rows}
                if expected_ids.issubset(row_ids):
                    if time.monotonic() >= deadline:
                        last_error = 'deadline_exceeded_before_return'
                        break
                    return rows
                last_error = f'waiting_for_ids(have={last_count},want={len(expected_ids)})'
            else:
                last_error = f'transient_http_{st}'
        except _ReadbackPermanentFailure as exc:
            raise AssertionError(exc.summary) from None
        except (OtlpEgressError, SandboxEgressError) as exc:
            err_code = getattr(exc, 'code', 'egress_error')
            raise AssertionError(
                f'Langfuse v4 readback blocked by egress policy ({type(exc).__name__}:{err_code})'
            ) from None
        except ValueError:
            raise AssertionError('Langfuse v4 readback failed due to invalid configuration') from None
        except Exception as exc:
            last_error = type(exc).__name__

        sleep_for = min(0.5, deadline - time.monotonic())
        if sleep_for <= 0.0:
            break
        time.sleep(sleep_for)

    raise AssertionError(
        f'Langfuse v4 did not expose expected observations ({len(expected_ids)}) within {timeout_budget:.6f}s '
        f'(last_status={last_status}, last_count={last_count}, last_error={last_error})'
    )


@unittest.skipUnless(
    bool(_LF_URL and _LF_PK and _LF_SK),
    'Live Langfuse v4 qualification gate requires VERONICA_TEST_LANGFUSE_URL, '
    'VERONICA_TEST_LANGFUSE_PUBLIC_KEY, and VERONICA_TEST_LANGFUSE_SECRET_KEY',
)
class TestLangfuseLiveSmoke(unittest.TestCase):
    def _assert_no_forbidden_tokens(
        self,
        payload: Any,
        *,
        forbidden_tokens: Sequence[str],
        label: str,
    ) -> None:
        hit = _find_forbidden_token_leak(payload, forbidden_tokens)
        if hit is not None:
            tok_idx, path = hit
            self.fail(
                f'Privacy gate failure: forbidden synthetic token #{tok_idx} leaked in {label} at {path}'
            )

    def _assert_field_eq(self, actual: Any, expected: Any, field_label: str) -> None:
        """Compare an untrusted response field without echoing untrusted values on failure."""
        if actual != expected:
            self.fail(
                f'Unexpected {field_label} value (actual_type={type(actual).__name__}, expected_type={type(expected).__name__})'
            )

    def _assert_field_truthy(self, actual: Any, field_label: str) -> None:
        if not actual:
            self.fail(f'Expected truthy {field_label} (actual_type={type(actual).__name__})')

    def _assert_field_falsy(self, actual: Any, field_label: str) -> None:
        if actual:
            self.fail(f'Expected empty/falsy {field_label} (actual_type={type(actual).__name__})')

    def _assert_field_none(self, actual: Any, field_label: str) -> None:
        if actual is not None:
            self.fail(f'Expected None for {field_label} (actual_type={type(actual).__name__})')

    def _assert_field_int_eq(self, actual: Any, expected: int, field_label: str) -> None:
        """Compare an untrusted numeric response field without echoing raw values on conversion or mismatch."""
        if isinstance(actual, bool) or actual is None:
            self.fail(f'Unexpected {field_label} type ({type(actual).__name__})')
        try:
            parsed = int(actual)
        except (TypeError, ValueError):
            raise self.failureException(
                f'Non-integer {field_label} value (actual_type={type(actual).__name__})'
            ) from None
        if parsed != expected:
            self.fail(f'Unexpected {field_label} integer value (actual_type={type(actual).__name__})')

    def _build_pipeline(self, *, profile: str) -> tuple[TelemetryPipeline, OtlpHttpJsonSink, str, int, str]:
        otlp_endpoint = f'{_LF_URL}/api/public/otel/v1/traces'
        parsed = urlparse.urlsplit(otlp_endpoint)
        host = (parsed.hostname or '127.0.0.1').lower()
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)

        private_cidrs = _live_smoke_private_cidrs(parsed.scheme)
        if parsed.scheme == 'https' and not private_cidrs:
            self.fail(
                'PrototypeDeploymentExportAuthorizer intentionally refuses public HTTPS targets. '
                'For private/VPC HTTPS Langfuse qualification, set VERONICA_TEST_LANGFUSE_ALLOWED_PRIVATE_CIDRS '
                'to the target private subnet; public Langfuse Cloud qualification requires an external BP03R2 authorizer.'
            )
        egress = OtlpEgressPolicy(
            allowed_host=host,
            allowed_port=port,
            allowed_path='/api/public/otel/v1/traces',
            allow_insecure_local_http=(parsed.scheme == 'http'),
            allowed_private_cidrs=private_cidrs,
            allow_public_https=False,
            connect_timeout_seconds=3.0,
            read_timeout_seconds=5.0,
        )
        cfg = OtlpHttpSinkConfig(
            endpoint=otlp_endpoint,
            destination_id='langfuse_live_smoke',
            egress_policy=egress,
            profile=profile,
            projection='langfuse_v4',
            basic_user=_RedactedSecret(_LF_PK),
            basic_password=_RedactedSecret(_LF_SK),
            flush_interval_seconds=0.1,
        )
        self.assertEqual(cfg.langfuse_ingestion_version, '4')
        auth = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('langfuse_live_smoke',),
            local_dev_prototype_opt_in=True,
            allow_dev_whitebox=(profile == 'dev_whitebox'),
        )
        sink = OtlpHttpJsonSink(cfg, authorizer=auth)
        pipe = TelemetryPipeline(
            config=TelemetryConfig(
                enabled=True,
                profile=profile,
                known_safe_models=frozenset(('veronica-stub-v1',)),
                known_safe_providers=frozenset(('stub',)),
            ),
            sink=sink,
            authorizer=auth,
            default_export_eligibility_ref='proto:elig:live-smoke',
            default_handling_decision_ref='proto:hand:live-smoke',
            default_operation_auth_ref='proto:oad:live-smoke',
            source_prefix='test:',
        )
        return pipe, sink, host, port, parsed.scheme

    def test_real_langfuse_v4_prod_zero_pii_otlp_ingestion_and_v2_readback(self) -> None:
        pipe, sink, host, port, scheme = self._build_pipeline(profile='prod_zero_pii')
        forbidden_markers = (
            'secret-session-must-not-export',
            'must not export in prod_zero_pii',
            'smoke-tenant-prod-pii',
        )
        try:
            h = pipe.start_run(
                run_id='lf4-live-smoke-prod-1',
                tenant_id='smoke-tenant-prod-pii',
                session_id='secret-session-must-not-export',
                surface='session_sync',
            )
            gen_sid = pipe.record_span(
                h,
                name='veronica.llm.generation',
                stage='llm.generation',
                kind='client',
                observation_type='generation',
                status_code='ok',
                level='WARNING',
                status_message='rate_limited',
                attrs={
                    'gen_ai.operation.name': 'chat',
                    'gen_ai.provider.name': 'stub',
                    'gen_ai.request.model': 'veronica-stub-v1',
                    'gen_ai.response.model': 'veronica-stub-v1',
                    'gen_ai.usage.input_tokens': 12,
                    'gen_ai.usage.output_tokens': 18,
                    'gen_ai.usage.total_tokens': 30,
                    'veronica.diag.input.summary': 'must not export in prod_zero_pii',
                },
            )
            tool_sid = pipe.record_span(
                h,
                name='veronica.tool.exec',
                stage='tool.exec',
                kind='internal',
                observation_type='span',
                status_code='error',
                level='ERROR',
                status_message='tool_failed',
                attrs={'veronica.tool_name': 'sandbox_read_file', 'veronica.tool_ok': False},
            )
            pipe.finish_run(h)
            self.assertTrue(pipe.flush(timeout_seconds=5.0))
            self.assertEqual(sink.stats()['spans_exported_total'], 3)
        finally:
            pipe.close()

        expected_ids = {h.root_span_id, gen_sid, tool_sid}
        obs = _poll_v2_observations(
            base_url=_LF_URL,
            host=host,
            port=port,
            scheme=scheme,
            pk=_LF_PK,
            sk=_LF_SK,
            trace_id=h.trace_id,
            expected_ids=expected_ids,
        )
        by_id = {str(o.get('id')): o for o in obs}
        if set(by_id.keys()) != expected_ids:
            self.fail(f'Unexpected observation ID set (actual_count={len(by_id)}, expected_count={len(expected_ids)})')
        for idx, o in enumerate(obs):
            self._assert_field_eq(o.get('traceId'), h.trace_id, f'obs[{idx}].traceId')

        root_obs = by_id[h.root_span_id]
        gen_obs = by_id[gen_sid]
        tool_obs = by_id[tool_sid]
        self._assert_field_truthy(root_obs.get('isRootObservation'), 'root.isRootObservation')
        self._assert_field_none(root_obs.get('parentObservationId'), 'root.parentObservationId')
        self._assert_field_eq(str(gen_obs.get('type', '')).upper(), 'GENERATION', 'gen.type')
        self._assert_field_eq(gen_obs.get('parentObservationId'), h.root_span_id, 'gen.parentObservationId')
        self._assert_field_eq(tool_obs.get('parentObservationId'), h.root_span_id, 'tool.parentObservationId')
        self._assert_field_eq(gen_obs.get('model'), 'veronica-stub-v1', 'gen.model')
        usage = gen_obs.get('usageDetails') or gen_obs.get('usage') or {}
        if not isinstance(usage, Mapping):
            self.fail(f'Unexpected gen.usageDetails type ({type(usage).__name__})')
        self._assert_field_int_eq(usage.get('input'), 12, 'gen.usage.input')
        self._assert_field_int_eq(usage.get('output'), 18, 'gen.usage.output')
        self._assert_field_int_eq(usage.get('total'), 30, 'gen.usage.total')
        self._assert_field_eq(str(gen_obs.get('level', '')).upper(), 'WARNING', 'gen.level')
        self._assert_field_eq(str(gen_obs.get('statusMessage', '')), 'rate_limited', 'gen.statusMessage')
        self._assert_field_eq(str(tool_obs.get('level', '')).upper(), 'ERROR', 'tool.level')
        self._assert_field_eq(str(tool_obs.get('statusMessage', '')), 'tool_failed', 'tool.statusMessage')

        # Zero-PII check across ALL fields INCLUDING metadata & raw/normalized variants (never echoes raw JSON on fail).
        self._assert_no_forbidden_tokens(obs, forbidden_tokens=forbidden_markers, label='prod_zero_pii_v2_observations')
        for idx, o in enumerate((root_obs, gen_obs, tool_obs)):
            self._assert_field_falsy(o.get('sessionId'), f'obs[{idx}].sessionId')
            self._assert_field_none(o.get('input'), f'obs[{idx}].input')
            self._assert_field_none(o.get('output'), f'obs[{idx}].output')

    def test_real_langfuse_v4_dev_whitebox_session_and_redacted_io_propagation(self) -> None:
        pipe, sink, host, port, scheme = self._build_pipeline(profile='dev_whitebox')
        synthetic_secret = 'sk-lf-syntheticsecret1234567890'
        try:
            h = pipe.start_run(
                run_id='lf4-live-smoke-dev-1',
                tenant_id='smoke-tenant-dev-secret',
                session_id='sess-v4-whitebox-smoke',
                surface='session_sync',
            )
            gen_sid = pipe.record_span(
                h,
                name='veronica.llm.generation',
                stage='llm.generation',
                kind='client',
                observation_type='generation',
                status_code='ok',
                level='DEFAULT',
                attrs={
                    'gen_ai.operation.name': 'chat',
                    'gen_ai.provider.name': 'stub',
                    'gen_ai.request.model': 'veronica-stub-v1',
                    'gen_ai.response.model': 'veronica-stub-v1',
                    'gen_ai.usage.input_tokens': 5,
                    'gen_ai.usage.output_tokens': 7,
                    'gen_ai.usage.total_tokens': 12,
                    'veronica.diag.input.summary': 'summarize deployment status',
                    'veronica.diag.input.a': f'scrubbed key {synthetic_secret}',
                    'veronica.diag.input.note': 'smuggled sk-l\x00f-nulsmuggled987654 must drop',
                    'veronica.diag.output.summary': 'all health checks green',
                    'veronica.diag.output.note': ['smoke-tenant-\rdev-secret'],
                },
            )
            pipe.finish_run(h)
            self.assertTrue(pipe.flush(timeout_seconds=5.0))
            self.assertEqual(sink.stats()['spans_exported_total'], 2)
        finally:
            pipe.close()

        expected_ids = {h.root_span_id, gen_sid}
        obs = _poll_v2_observations(
            base_url=_LF_URL,
            host=host,
            port=port,
            scheme=scheme,
            pk=_LF_PK,
            sk=_LF_SK,
            trace_id=h.trace_id,
            expected_ids=expected_ids,
        )
        by_id = {str(o.get('id')): o for o in obs}
        if set(by_id.keys()) != expected_ids:
            self.fail(f'Unexpected observation ID set (actual_count={len(by_id)}, expected_count={len(expected_ids)})')
        for idx, o in enumerate(obs):
            self._assert_field_eq(o.get('traceId'), h.trace_id, f'obs[{idx}].traceId')
            self._assert_field_eq(o.get('sessionId'), 'sess-v4-whitebox-smoke', f'obs[{idx}].sessionId')

        self._assert_no_forbidden_tokens(
            obs,
            forbidden_tokens=(
                synthetic_secret,
                'sk-lf-nulsmuggled987654',
                'sk-l\x00f-nulsmuggled987654',
                'smoke-tenant-dev-secret',
                'smoke-tenant-\rdev-secret',
            ),
            label='dev_whitebox_v2_observations',
        )

        gen_obs = by_id[gen_sid]
        in_obj = _decode_json_field(gen_obs.get('input'))
        out_obj = _decode_json_field(gen_obs.get('output'))
        expected_in = {
            'a': 'scrubbed key sk-[REDACTED]',
            'summary': 'summarize deployment status',
        }
        expected_out = {
            'summary': 'all health checks green',
        }
        # Exact full-object equality check without echoing untrusted response keys or values on failure!
        if not isinstance(in_obj, dict) or set(in_obj.keys()) != set(expected_in.keys()):
            self.fail(
                f'dev_whitebox input object key set mismatch '
                f'(actual_type={type(in_obj).__name__}, actual_count={len(in_obj) if isinstance(in_obj, dict) else -1}, '
                f'expected_count={len(expected_in)})'
            )
        for ek, ev in expected_in.items():
            if in_obj.get(ek) != ev:
                self.fail(f'dev_whitebox input field {ek!r} did not match expected redacted value')
        if not isinstance(out_obj, dict) or set(out_obj.keys()) != set(expected_out.keys()):
            self.fail(
                f'dev_whitebox output object key set mismatch '
                f'(actual_type={type(out_obj).__name__}, actual_count={len(out_obj) if isinstance(out_obj, dict) else -1}, '
                f'expected_count={len(expected_out)})'
            )
        for ek, ev in expected_out.items():
            if out_obj.get(ek) != ev:
                self.fail(f'dev_whitebox output field {ek!r} did not match expected redacted value')


if __name__ == '__main__':
    unittest.main()
