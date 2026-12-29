"""Live ingestion + readback smoke test against a real pinned self-hosted Langfuse v3 instance.

Gate policy:
- Executes ONLY when `VERONICA_TEST_LANGFUSE_URL`, `VERONICA_TEST_LANGFUSE_PUBLIC_KEY`, and
  `VERONICA_TEST_LANGFUSE_SECRET_KEY` are explicitly provided in the environment.
- Offline mock OTLP tests do NOT declare real Langfuse v3 compatibility proven; this smoke test
  is the formal readback qualification gate proving real trace ingestion, full 3-observation parent-child
  tree, `GENERATION` type, model name, `12/18/30` `usageDetails`, and status/level rendering in Langfuse v3.
- Readback uses `PinnedEgressHttpClient` (exact pinned host/port, zero redirects, no ambient proxy).
"""

from __future__ import annotations

import base64
import json
import os
import socket
import time
import unittest
from urllib import parse as urlparse

from veronica.adapters.otlp_http_sink import (
    OtlpEgressPolicy,
    OtlpHttpJsonSink,
    OtlpHttpSinkConfig,
    _RedactedSecret,
)
from veronica.adapters.sandbox_egress_boundary import PinnedEgressHttpClient
from veronica.telemetry.model import TelemetryConfig
from veronica.telemetry.pipeline import TelemetryPipeline
from veronica.telemetry.policy import PrototypeDeploymentExportAuthorizer


_LF_URL = os.environ.get('VERONICA_TEST_LANGFUSE_URL', '').strip().rstrip('/')
_LF_PK = os.environ.get('VERONICA_TEST_LANGFUSE_PUBLIC_KEY', '').strip()
_LF_SK = os.environ.get('VERONICA_TEST_LANGFUSE_SECRET_KEY', '').strip()


@unittest.skipUnless(
    bool(_LF_URL and _LF_PK and _LF_SK),
    'Live Langfuse v3 qualification gate requires VERONICA_TEST_LANGFUSE_URL, '
    'VERONICA_TEST_LANGFUSE_PUBLIC_KEY, and VERONICA_TEST_LANGFUSE_SECRET_KEY',
)
class TestLangfuseLiveSmoke(unittest.TestCase):
    def test_real_langfuse_v3_otlp_ingestion_and_public_api_readback(self) -> None:
        otlp_endpoint = f'{_LF_URL}/api/public/otel/v1/traces'
        parsed = urlparse.urlsplit(otlp_endpoint)
        host = (parsed.hostname or '127.0.0.1').lower()
        port = parsed.port or (443 if parsed.scheme == 'https' else 80)

        egress = OtlpEgressPolicy(
            allowed_host=host,
            allowed_port=port,
            allowed_path='/api/public/otel/v1/traces',
            allow_insecure_local_http=(parsed.scheme == 'http'),
            allowed_private_cidrs=('127.0.0.1/32', '::1/128') if parsed.scheme == 'http' else (),
            allow_public_https=(parsed.scheme == 'https'),
            connect_timeout_seconds=3.0,
            read_timeout_seconds=5.0,
        )
        cfg = OtlpHttpSinkConfig(
            endpoint=otlp_endpoint,
            destination_id='langfuse_live_smoke',
            egress_policy=egress,
            profile='prod_zero_pii',
            projection='langfuse_v3',
            basic_user=_RedactedSecret(_LF_PK),
            basic_password=_RedactedSecret(_LF_SK),
            flush_interval_seconds=0.1,
        )
        auth = PrototypeDeploymentExportAuthorizer(
            allowed_destination_ids=('langfuse_live_smoke',),
            local_dev_prototype_opt_in=True,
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
            default_export_eligibility_ref='proto:elig:live-smoke',
            default_handling_decision_ref='proto:hand:live-smoke',
            default_operation_auth_ref='proto:oad:live-smoke',
            source_prefix='test:',
        )
        try:
            h = pipe.start_run(run_id='lf-live-smoke-1', tenant_id='smoke-tenant', surface='session_sync')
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

        # Pinned, redirect-free Public API readback verifying full trace tree, usage, level, and status (P1-10).
        read_path = f'/api/public/traces/{h.trace_id}'
        read_egress = OtlpEgressPolicy(
            allowed_host=host,
            allowed_port=port,
            allowed_path=read_path,
            allow_insecure_local_http=(parsed.scheme == 'http'),
            allowed_private_cidrs=('127.0.0.1/32', '::1/128') if parsed.scheme == 'http' else (),
            allow_public_https=(parsed.scheme == 'https'),
            connect_timeout_seconds=3.0,
            read_timeout_seconds=5.0,
        )
        read_client = PinnedEgressHttpClient(read_egress.to_base_safe_policy())
        basic = base64.b64encode(f'{_LF_PK}:{_LF_SK}'.encode('utf-8')).decode('ascii')
        read_url = f'{_LF_URL}{read_path}'

        trace_doc = None
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            try:
                infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
                ips = list(dict.fromkeys(str(info[4][0]).split('%', 1)[0] for info in infos if info[4]))
                # Enforce the exact OtlpEgressPolicy CIDR & mixed-IP checks on readback (P1-10)!
                read_target = read_egress.resolve_with_ips(read_url, ips)
                st, _hdrs, body = read_client.request_resolved_bytes(
                    'GET',
                    read_target,
                    headers={'Authorization': f'Basic {basic}', 'Accept': 'application/json'},
                    timeout=3.0,
                )
                if st == 200:
                    doc = json.loads(body.decode('utf-8'))
                    if len(doc.get('observations') or []) >= 3:
                        trace_doc = doc
                        break
            except Exception:
                pass
            time.sleep(0.5)

        self.assertIsNotNone(trace_doc, msg='Langfuse did not expose all 3 ingested observations within 20s')
        obs = trace_doc.get('observations') or []
        by_id = {str(o.get('id')): o for o in obs}
        self.assertIn(h.root_span_id, by_id)
        self.assertIn(gen_sid, by_id)
        self.assertIn(tool_sid, by_id)

        gen_obs = by_id[gen_sid]
        tool_obs = by_id[tool_sid]
        self.assertEqual(str(gen_obs.get('type', '')).upper(), 'GENERATION')
        self.assertEqual(gen_obs.get('parentObservationId'), h.root_span_id)
        self.assertEqual(tool_obs.get('parentObservationId'), h.root_span_id)
        self.assertEqual(gen_obs.get('model'), 'veronica-stub-v1')
        usage = gen_obs.get('usageDetails') or gen_obs.get('usage') or {}
        self.assertEqual(int(usage.get('input', 0)), 12)
        self.assertEqual(int(usage.get('output', 0)), 18)
        self.assertEqual(int(usage.get('total', 0)), 30)
        self.assertEqual(str(gen_obs.get('level', '')).upper(), 'WARNING')
        self.assertEqual(str(gen_obs.get('statusMessage', '')), 'rate_limited')
        self.assertEqual(str(tool_obs.get('level', '')).upper(), 'ERROR')
        self.assertEqual(str(tool_obs.get('statusMessage', '')), 'tool_failed')


if __name__ == '__main__':
    unittest.main()
