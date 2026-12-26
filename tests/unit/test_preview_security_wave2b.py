"""Wave 2B Enterprise Document Security Verification Suite.

Covers:
  1. Policy-controlled dynamic anti-leak watermark (`P1-10`):
     - `WatermarkPolicyConfig` validation, clamping (`[0.04, 0.35]`, `[-60, 60]`),
       plain-text sanitization, and backward-compatible defaults.
     - Dynamic per-request computation on `resolve_preview`, `get_descriptor`,
       `get_public_share_view`, and `get_shared_item_descriptor` — NEVER persisted
       in `descriptor_sealed` or leaked across viewers/visitors.
     - `Cache-Control: private, no-store` on all watermarked descriptor/manifest HTTP responses.
  2. Share access audit logs & deterministic anomaly detection (`P0-04`, `P1-08`, `P1-09`, `P1-12`):
     - `view_manifest`, `view_item`, `download_item`, `denied`, `rate_limited`, `expired_hit`.
     - HMAC client IP hashing (raw IP NEVER persisted in SQLite or returned via API) &
       HMAC-signed `X-Veronica-Share-Visitor-Sig` tamper rejection.
     - Deterministic DB-transaction window anomalies: `burst_access`, `multi_client_spread`,
       `denied_spike`, `bulk_download`.
     - Strict RBAC & static-first route ordering: `audit-summary` fails closed (403) when RBAC
       absent or for ordinary share owner, succeeds (200) for explicit RBAC admin; `access-logs`
       allows owner & admin, blocks unrelated principal.
     - BP03R2 erasure alignment (`P0-04`): `revoke_share` and `cascade_revoke_for_session` purge
       all identifiable `preview_share_access_logs` rows; subsequent hits against revoked/erased
       shares ONLY increment `preview_share_erased_counters` and NEVER store visitor details.
  3. Encrypted BP03R2 document annotations (`P0-02`, `P0-03`, `P1-06`, `P1-07`, `P1-12`):
     - Ciphertext-at-rest verification (plaintext body NEVER appears in SQLite file bytes).
     - Strict `(source_key, version_token)` cross-version isolation on file edits.
     - Auth matrix: collaborator read/create/resolve vs author-only body edit & author/admin delete;
       public shares strictly forbidden.
     - Atomic CAS (`428` missing, `409` conflict) and atomic 200-annotations-per-version cap (`409`).
     - BP03R2 session erasure destroys generation key, purges annotation rows, and blocks late writes.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
import tempfile
import time
import unittest

from veronica.adapters.preview_annotations_store import (
    AnnotationConflictError,
    AnnotationForbiddenError,
    AnnotationPreconditionRequiredError,
    MAX_ANNOTATIONS_PER_VERSION,
)
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.preview_contract import (
    PreviewContractError,
    TenantPreviewPolicy,
    WatermarkPolicyConfig,
    build_dynamic_watermark,
)
from veronica.preview_http_router import (
    dispatch_preview_http_request,
    dispatch_public_share_http_request,
    preview_extra_signed_headers,
)
from veronica.preview_service import PreviewForbiddenError, PreviewNotFoundError, PreviewService
from veronica.preview_share_service import (
    PreviewShareService,
    SharePasscodeRequiredError,
    ShareRateLimitedError,
)


class _DummyRuntime:
    """Minimal runtime harness for testing `preview_http_router` directly."""

    def __init__(
        self,
        preview_service: PreviewService,
        share_service: PreviewShareService,
        *,
        rbac_policy: StaticTenantRbacPolicy | None = None,
        shared_secret: str = 'test-interservice-secret-0123456789abcdef',
    ) -> None:
        self.preview_service = preview_service
        self.preview_share_service = share_service
        self._rbac_policy = rbac_policy
        self.interservice_auth = type('_Auth', (), {'_shared_secret': shared_secret})()

    def _enforce_tenant_lifecycle(self, tenant_id: str, *, is_write: bool = False) -> None:
        return None

    def _effective_tenant_rbac(self, tenant_id: str) -> StaticTenantRbacPolicy | None:
        return self._rbac_policy


def _sign_visitor_ctx(
    secret: str,
    *,
    tenant_id: str = '',
    principal_id: str = '',
    session_id: str = '',
    client_ip: str = '',
) -> str:
    canonical = f'v1|{tenant_id}|{principal_id}|{session_id}|{client_ip}'.encode('utf-8')
    return hmac.new(secret.encode('utf-8'), canonical, hashlib.sha256).hexdigest()


class Wave2BWatermarkTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._tmp.name)
        self.files: dict[str, bytes] = {
            '/mnt/user-data/workspace/secret-plan.md': b'# Confidential Roadmap\n\nLaunch Q3.\n',
        }
        self.versions: dict[str, str] = {
            '/mnt/user-data/workspace/secret-plan.md': 'sbx:v1_00000001',
        }

        def _sandbox_resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int):
            if path not in self.files:
                raise FileNotFoundError(path)
            raw = self.files[path]
            return {
                'filename': Path(path).name,
                'raw_bytes': raw,
                'byte_length': len(raw),
                'version_token': self.versions[path],
                'sha256': hashlib.sha256(raw).hexdigest(),
                'content_type': 'text/markdown',
            }

        self.svc = PreviewService(
            self.data_dir,
            sandbox_resolver=_sandbox_resolver,
        )
        self.share_svc = PreviewShareService(
            self.svc,
            audit_salt=b'0123456789abcdef0123456789abcdef',
        )
        self.svc.add_session_erasure_listener(
            lambda tid, sid, reason: self.share_svc.cascade_revoke_for_session(
                tenant_id=tid, session_id=sid, reason=reason
            )
        )

    def tearDown(self) -> None:
        self.svc.close()
        self._tmp.cleanup()

    def test_watermark_policy_validation_clamping_and_defaults(self) -> None:
        # Backward compatible defaults when `watermark` key omitted
        pol = TenantPreviewPolicy.from_payload({'max_pages': 50})
        self.assertFalse(pol.watermark.enabled)
        self.assertFalse(pol.watermark.apply_to_workspace)
        self.assertTrue(pol.watermark.apply_to_share)
        self.assertFalse(pol.watermark.enforced)
        self.assertAlmostEqual(pol.watermark.opacity, 0.14)
        self.assertEqual(pol.watermark.angle_deg, -28)

        # Clamping & plain-text sanitization
        wm = WatermarkPolicyConfig.from_payload({
            'enabled': True,
            'apply_to_workspace': True,
            'apply_to_share': True,
            'enforced': True,
            'text_template': '<script>alert(1)</script>{tenant_id}\n\x00 · {viewer} · {timestamp}' + ('X' * 200),
            'opacity': 0.99,
            'angle_deg': -180,
        })
        self.assertEqual(wm.opacity, 0.35)
        self.assertEqual(wm.angle_deg, -60)
        self.assertNotIn('<', wm.text_template)
        self.assertNotIn('>', wm.text_template)
        self.assertNotIn('\n', wm.text_template)
        self.assertNotIn('\x00', wm.text_template)
        self.assertLessEqual(len(wm.text_template), 160)

        wm_low = WatermarkPolicyConfig.from_payload({'opacity': 0.001, 'angle_deg': 120})
        self.assertEqual(wm_low.opacity, 0.04)
        self.assertEqual(wm_low.angle_deg, 60)

        # Non-finite / bool rejected fail-closed
        with self.assertRaises(PreviewContractError):
            WatermarkPolicyConfig.from_payload({'opacity': True})
        with self.assertRaises(PreviewContractError):
            WatermarkPolicyConfig.from_payload({'opacity': float('nan')})
        with self.assertRaises(PreviewContractError):
            WatermarkPolicyConfig.from_payload({'angle_deg': False})

    def test_dynamic_watermark_per_viewer_and_never_persisted_in_db(self) -> None:
        # Enable watermark on workspace + share
        self.svc.put_preview_policy(
            tenant_id='tenant-wm',
            principal_id='admin-1',
            payload={
                'expected_version': 0,
                'policy': {
                    'allow_external_share': True,
                    'allow_public_link_share': True,
                    'watermark': {
                        'enabled': True,
                        'apply_to_workspace': True,
                        'apply_to_share': True,
                        'enforced': True,
                        'text_template': '{tenant_id} · {viewer} · {timestamp}',
                        'opacity': 0.18,
                        'angle_deg': -30,
                    },
                },
            },
        )

        src = {'kind': 'sandbox_file', 'session_id': 'sess-wm', 'path': '/mnt/user-data/workspace/secret-plan.md'}
        desc_alice = self.svc.resolve_preview(tenant_id='tenant-wm', principal_id='alice', source_payload=src)
        desc_bob = self.svc.resolve_preview(tenant_id='tenant-wm', principal_id='bob', source_payload=src)

        self.assertIsNotNone(desc_alice.get('watermark'))
        self.assertIsNotNone(desc_bob.get('watermark'))
        self.assertTrue(desc_alice['watermark']['enabled'])
        self.assertTrue(desc_alice['watermark']['enforced'])
        self.assertIn('alice', desc_alice['watermark']['primary_text'])
        self.assertNotIn('bob', desc_alice['watermark']['primary_text'])
        self.assertIn('bob', desc_bob['watermark']['primary_text'])
        self.assertNotIn('alice', desc_bob['watermark']['primary_text'])

        # get_descriptor recomputes dynamically per request
        fetched_alice = self.svc.get_descriptor(
            tenant_id='tenant-wm', principal_id='alice', descriptor_id=desc_alice['descriptor_id']
        )
        self.assertIn('alice', fetched_alice['watermark']['primary_text'])

        # Verify sealed descriptor inside SQLite NEVER contains watermark key
        row = self.svc._db.execute(
            'SELECT * FROM preview_descriptors WHERE descriptor_id = ?',
            (desc_alice['descriptor_id'],),
        ).fetchone()
        aad = (
            f"descriptor|tenant-wm|alice|{row['scope_id']}|{row['session_generation']}|{row['descriptor_id']}"
        ).encode('utf-8')
        stored_doc = json.loads(
            self.svc.keys.unseal(
                'tenant-wm', row['scope_id'], int(row['session_generation']), aad=aad, ciphertext=bytes(row['descriptor_sealed'])
            ).decode('utf-8')
        )
        self.assertNotIn('watermark', stored_doc)

        # Public share: two anonymous visitors with different client IPs get distinct watermarks
        created = self.share_svc.create_share(
            tenant_id='tenant-wm',
            principal_id='alice',
            payload={
                'session_id': 'sess-wm',
                'title': 'Roadmap Share',
                'visibility': 'public_link',
                'items': [src],
            },
        )
        tok = created['share_token']
        share_id = created['share_id']
        view_ip1 = self.share_svc.get_public_share_view(token=tok, client_ip='203.0.113.10', user_agent='UA-1')
        view_ip2 = self.share_svc.get_public_share_view(token=tok, client_ip='198.51.100.22', user_agent='UA-2')
        self.assertIn(f'Public · {share_id[:10]}', view_ip1['watermark']['primary_text'])
        self.assertIn(f'Public · {share_id[:10]}', view_ip2['watermark']['primary_text'])
        self.assertNotEqual(view_ip1['watermark']['primary_text'], view_ip2['watermark']['primary_text'])
        # Raw IP never leaks into watermark text
        self.assertNotIn('203.0.113.10', view_ip1['watermark']['primary_text'])
        self.assertNotIn('198.51.100.22', view_ip2['watermark']['primary_text'])

        item_id = view_ip1['items'][0]['item_id']
        d_ip1 = self.share_svc.get_shared_item_descriptor(token=tok, item_id=item_id, client_ip='203.0.113.10')
        d_ip2 = self.share_svc.get_shared_item_descriptor(token=tok, item_id=item_id, client_ip='198.51.100.22')
        self.assertNotEqual(d_ip1['watermark']['primary_text'], d_ip2['watermark']['primary_text'])

        # HTTP router returns Cache-Control: private, no-store on all watermarked descriptor/manifest responses
        rt = _DummyRuntime(self.svc, self.share_svc)
        res_ws = dispatch_preview_http_request(
            rt,
            method='GET',
            path=f'/v1/tenants/tenant-wm/preview/descriptors/{desc_alice["descriptor_id"]}',
            headers={},
            raw_body=b'',
            caller_tenant='tenant-wm',
            caller_principal='alice',
        )
        assert res_ws is not None
        ws_hdrs = {k.lower(): v for k, v in res_ws.headers}
        self.assertEqual(res_ws.status_code, 200)
        self.assertEqual(ws_hdrs.get('cache-control'), 'private, no-store')

        res_sh = dispatch_public_share_http_request(
            rt,
            method='GET',
            path=f'/v1/public/shares/{tok}',
            headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Visitor-Client-Ip': '203.0.113.10',
                'X-Veronica-Share-Visitor-Sig': _sign_visitor_ctx(
                    rt.interservice_auth._shared_secret, client_ip='203.0.113.10'
                ),
            },
            raw_body=b'',
        )
        assert res_sh is not None
        sh_hdrs = {k.lower(): v for k, v in res_sh.headers}
        self.assertEqual(res_sh.status_code, 200)
        self.assertEqual(sh_hdrs.get('cache-control'), 'private, no-store')
        self.assertTrue(json.loads(res_sh.body.decode('utf-8'))['watermark']['enabled'])


class Wave2BShareAuditAndAnomalyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._tmp.name)
        self.raw_doc = b'Sensitive Financial Report Q4 2026\n' * 10

        def _delivery_resolver(*, tenant_id: str, principal_id: str, session_id: str, revision_id: str, asset_id=None):
            return ({'filename': 'q4.txt', 'revision_id': revision_id, 'content_type': 'text/plain'}, self.raw_doc)

        self.svc = PreviewService(self.data_dir, delivery_resolver=_delivery_resolver)
        self.share_svc = PreviewShareService(self.svc, audit_salt=b'wave2b-audit-salt-0123456789abcdef')
        self.svc.add_session_erasure_listener(
            lambda tid, sid, reason: self.share_svc.cascade_revoke_for_session(
                tenant_id=tid, session_id=sid, reason=reason
            )
        )
        self.svc.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={
                'expected_version': 0,
                'policy': {
                    'allow_external_share': True,
                    'allow_public_link_share': True,
                    'allow_share_download': True,
                },
            },
        )
        self.rbac = StaticTenantRbacPolicy(
            {
                't1': {
                    'admin-user': ['tenant_admin'],
                    'owner-alice': ['agent_operator'],
                    'other-bob': ['agent_operator'],
                }
            }
        )

    def tearDown(self) -> None:
        self.svc.close()
        self._tmp.cleanup()

    def _create_public_share(self, *, session_id: str = 's1', passcode: str | None = None, ttl: int = 3600) -> dict:
        payload = {
            'session_id': session_id,
            'title': 'Audit Target Share',
            'visibility': 'public_link',
            'allow_download': True,
            'expires_in_seconds': ttl,
            'items': [{'kind': 'delivery_revision', 'session_id': session_id, 'revision_id': 'rev1'}],
        }
        if passcode is not None:
            payload['passcode'] = passcode
        return self.share_svc.create_share(tenant_id='t1', principal_id='owner-alice', payload=payload)

    def test_access_logging_ip_hashing_and_all_four_anomaly_flags(self) -> None:
        created = self._create_public_share()
        tok = created['share_token']
        share_id = created['share_id']

        # 1. multi_client_spread (> 5 distinct client_ip_hash in 600s)
        for idx in range(6):
            ip = f'198.51.100.{idx + 1}'
            view = self.share_svc.get_public_share_view(token=tok, client_ip=ip, user_agent=f'Browser/{idx}')
        item_id = view['items'][0]['item_id']

        logs = self.share_svc.get_share_access_logs(
            tenant_id='t1', share_id=share_id, principal_id='owner-alice', is_admin=False
        )
        self.assertIn('multi_client_spread', logs['summary']['active_anomalies'])
        self.assertEqual(logs['summary']['distinct_clients'], 6)

        # Raw PII IP MUST NOT appear in returned logs or SQLite file on disk
        self.svc._db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        raw_db_bytes = (self.data_dir / 'preview_service' / 'descriptors.sqlite').read_bytes()
        for idx in range(6):
            self.assertNotIn(f'198.51.100.{idx + 1}'.encode('utf-8'), raw_db_bytes)
        self.assertNotIn('198.51.100.', json.dumps(logs))

        # 2. bulk_download (> 5 download_item hits in 300s)
        for _ in range(6):
            stream = self.share_svc.open_shared_item_stream(
                token=tok, item_id=item_id, method='GET', download=True, client_ip='198.51.100.1', user_agent='Downloader/1'
            )
            _ = b''.join(stream.chunks or ())
            stream.close()

        logs = self.share_svc.get_share_access_logs(
            tenant_id='t1', share_id=share_id, principal_id='owner-alice', is_admin=False
        )
        self.assertIn('bulk_download', logs['summary']['active_anomalies'])
        self.assertEqual(logs['summary']['download_item_count'], 6)
        self.assertGreater(logs['summary']['bytes_sent_total'], 0)

        # 3. burst_access (> 30 events in 60s on same share)
        for _ in range(20):
            self.share_svc.get_shared_item_descriptor(
                token=tok, item_id=item_id, client_ip='198.51.100.1', user_agent='BurstBot/1'
            )
        logs = self.share_svc.get_share_access_logs(
            tenant_id='t1', share_id=share_id, principal_id='owner-alice', is_admin=False
        )
        self.assertIn('burst_access', logs['summary']['active_anomalies'])

        # 4. denied_spike (> 5 denied / rate_limited hits in 300s)
        pc_share = self._create_public_share(session_id='s2', passcode='secret1234')
        pc_tok = pc_share['share_token']
        pc_id = pc_share['share_id']
        for attempt in range(6):
            try:
                self.share_svc.verify_share_passcode(
                    token=pc_tok, passcode='wrongpass', client_ip='203.0.113.55', user_agent='Brute/1'
                )
            except (SharePasscodeRequiredError, ShareRateLimitedError):
                pass
        pc_logs = self.share_svc.get_share_access_logs(
            tenant_id='t1', share_id=pc_id, principal_id='owner-alice', is_admin=False
        )
        self.assertIn('denied_spike', pc_logs['summary']['active_anomalies'])
        self.assertGreaterEqual(
            pc_logs['summary']['denied_count'] + pc_logs['summary']['rate_limited_count'], 6
        )

    def test_strict_rbac_and_static_first_audit_routes(self) -> None:
        created = self._create_public_share()
        tok = created['share_token']
        share_id = created['share_id']
        self.share_svc.get_public_share_view(token=tok, client_ip='203.0.113.9', user_agent='Agent/1')

        # 1. When RBAC is unconfigured, audit-summary MUST fail closed (403) even for share owner!
        rt_no_rbac = _DummyRuntime(self.svc, self.share_svc, rbac_policy=None)
        r_fail_closed = dispatch_preview_http_request(
            rt_no_rbac,
            method='GET',
            path='/v1/tenants/t1/preview/shares/audit-summary',
            headers={},
            raw_body=b'',
            caller_tenant='t1',
            caller_principal='owner-alice',
        )
        assert r_fail_closed is not None
        self.assertEqual(r_fail_closed.status_code, 403)

        # 2. With explicit RBAC:
        rt_rbac = _DummyRuntime(self.svc, self.share_svc, rbac_policy=self.rbac)
        # Ordinary share owner -> 403 on tenant-wide audit-summary
        r_owner_sum = dispatch_preview_http_request(
            rt_rbac,
            method='GET',
            path='/v1/tenants/t1/preview/shares/audit-summary',
            headers={},
            raw_body=b'',
            caller_tenant='t1',
            caller_principal='owner-alice',
        )
        assert r_owner_sum is not None
        self.assertEqual(r_owner_sum.status_code, 403)

        # Admin -> 200 on audit-summary (proving static-first route matched BEFORE `{share_id}`!)
        r_admin_sum = dispatch_preview_http_request(
            rt_rbac,
            method='GET',
            path='/v1/tenants/t1/preview/shares/audit-summary?window_seconds=3600',
            headers={},
            raw_body=b'',
            caller_tenant='t1',
            caller_principal='admin-user',
        )
        assert r_admin_sum is not None
        self.assertEqual(r_admin_sum.status_code, 200)
        sum_doc = json.loads(r_admin_sum.body.decode('utf-8'))
        self.assertEqual(sum_doc['tenant_id'], 't1')
        self.assertGreaterEqual(sum_doc['events']['total'], 1)

        # access-logs: owner -> 200, admin -> 200, unrelated principal -> 403
        for caller, expected in (('owner-alice', 200), ('admin-user', 200), ('other-bob', 403)):
            r_logs = dispatch_preview_http_request(
                rt_rbac,
                method='GET',
                path=f'/v1/tenants/t1/preview/shares/{share_id}/access-logs?limit=50&offset=0',
                headers={},
                raw_body=b'',
                caller_tenant='t1',
                caller_principal=caller,
            )
            assert r_logs is not None
            self.assertEqual(r_logs.status_code, expected, f'caller={caller}')

    def test_signed_visitor_ip_context_and_tamper_rejection(self) -> None:
        created = self._create_public_share()
        tok = created['share_token']
        share_id = created['share_id']
        secret = 'test-interservice-secret-0123456789abcdef'
        rt = _DummyRuntime(self.svc, self.share_svc, rbac_policy=self.rbac, shared_secret=secret)

        # Verify Sig v2 extra signed headers include client IP + visitor sig
        extra = preview_extra_signed_headers(
            f'/v1/public/shares/{tok}',
            {
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Visitor-Client-Ip': '198.51.100.77',
                'X-Veronica-Share-Visitor-Sig': 'abc',
            },
        )
        self.assertIn('X-Veronica-Visitor-Client-Ip', extra)
        self.assertIn('X-Veronica-Share-Visitor-Sig', extra)

        # Valid HMAC visitor sig -> hashed using real IP
        good_sig = _sign_visitor_ctx(secret, client_ip='198.51.100.77')
        r_good = dispatch_public_share_http_request(
            rt,
            method='GET',
            path=f'/v1/public/shares/{tok}',
            headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Visitor-Client-Ip': '198.51.100.77',
                'X-Veronica-Share-Visitor-Sig': good_sig,
                'X-Veronica-Visitor-User-Agent': 'TrustedClient/2.0',
            },
            raw_body=b'',
        )
        assert r_good is not None and r_good.status_code == 200

        # Tampered HMAC visitor sig -> fail closed to 'unverified' hash (distinct from real IP hash!)
        r_bad = dispatch_public_share_http_request(
            rt,
            method='GET',
            path=f'/v1/public/shares/{tok}',
            headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Visitor-Client-Ip': '198.51.100.77',
                'X-Veronica-Share-Visitor-Sig': '0' * 64,
            },
            raw_body=b'',
        )
        assert r_bad is not None and r_bad.status_code == 200

        # P1-09 #1: Missing X-Veronica-Share-Visitor-Sig MUST also force 'unverified' (never trust raw IP header!)
        r_missing_sig = dispatch_public_share_http_request(
            rt,
            method='GET',
            path=f'/v1/public/shares/{tok}',
            headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Visitor-Client-Ip': '198.51.100.88',
            },
            raw_body=b'',
        )
        assert r_missing_sig is not None and r_missing_sig.status_code == 200

        # Missing HMAC secret on runtime -> MUST also force 'unverified'
        rt_no_secret = _DummyRuntime(self.svc, self.share_svc, rbac_policy=self.rbac, shared_secret='')
        r_no_secret = dispatch_public_share_http_request(
            rt_no_secret,
            method='GET',
            path=f'/v1/public/shares/{tok}',
            headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Visitor-Client-Ip': '198.51.100.99',
                'X-Veronica-Share-Visitor-Sig': good_sig,
            },
            raw_body=b'',
        )
        assert r_no_secret is not None and r_no_secret.status_code == 200

        logs = self.share_svc.get_share_access_logs(
            tenant_id='t1', share_id=share_id, principal_id='owner-alice'
        )
        expected_real_hash = self.share_svc._hash_client_ip('t1', share_id, '198.51.100.77')
        expected_unverified_hash = self.share_svc._hash_client_ip('t1', share_id, 'unverified')
        spoofed_88_hash = self.share_svc._hash_client_ip('t1', share_id, '198.51.100.88')
        spoofed_99_hash = self.share_svc._hash_client_ip('t1', share_id, '198.51.100.99')
        seen_hashes = [it['client_ip_hash'] for it in logs['items']]
        self.assertIn(expected_real_hash, seen_hashes)
        self.assertEqual(seen_hashes.count(expected_unverified_hash), 3)
        self.assertNotIn(spoofed_88_hash, seen_hashes)
        self.assertNotIn(spoofed_99_hash, seen_hashes)
        self.assertNotEqual(expected_real_hash, expected_unverified_hash)

    def test_startup_replay_purges_share_logs_before_share_service_init(self) -> None:
        """P0-04 #1: Startup erasure replay in PreviewService purges preview_share_access_logs even before PreviewShareService is created."""
        created = self._create_public_share(session_id='s-replay')
        tok = created['share_token']
        share_id = created['share_id']
        self.share_svc.get_public_share_view(token=tok, client_ip='203.0.113.42', user_agent='PreCrashUA')
        self.assertEqual(
            int(
                self.svc._db.execute(
                    'SELECT COUNT(*) FROM preview_share_access_logs WHERE share_id = ?', (share_id,)
                ).fetchone()[0]
            ),
            1,
        )

        # Simulate a pending erasure disposition recorded for the origin session BEFORE crash/restart
        # (key marked erased with cleanup_pending obligation while share access logs still existed)
        now = time.time()
        with self.svc._lock:
            with self.svc.keys._conn:
                self.svc.keys._conn.execute(
                    """
                    INSERT INTO session_generations
                        (tenant_id, scope_id, current_generation, erasure_state, erased_below_generation, last_reason, updated_at)
                    VALUES ('t1', 'session:s-replay', 2, 'cleanup_pending', 1, 'crash-recovery', ?)
                    ON CONFLICT (tenant_id, scope_id) DO UPDATE SET
                        current_generation = 2, erasure_state = 'cleanup_pending', erased_below_generation = 1
                    """,
                    (now,),
                )
                self.svc.keys._conn.execute(
                    """
                    INSERT INTO erasure_obligations
                        (obligation_id, tenant_id, scope_id, erased_generation, state, attempts, last_error, reason, created_at, updated_at)
                    VALUES ('obl_replay_1', 't1', 'session:s-replay', 1, 'cleanup_pending', 1, 'crash', 'crash-recovery', ?, ?)
                    """,
                    (now, now),
                )

        # Close and reopen ONLY PreviewService (do NOT instantiate PreviewShareService!)
        self.svc.close()
        restarted_svc = PreviewService(self.data_dir)
        self.svc = restarted_svc
        remaining = int(
            restarted_svc._db.execute(
                'SELECT COUNT(*) FROM preview_share_access_logs WHERE share_id = ?', (share_id,)
            ).fetchone()[0]
        )
        self.assertEqual(remaining, 0)

    def test_origin_session_erasure_blocks_identifiable_audit_inserts_even_on_expired_share(self) -> None:
        """P0-04 #2: When origin session is erased, even expired/denied hits NEVER insert visitor PII into preview_share_access_logs."""
        created = self._create_public_share(session_id='s-origin-erased', ttl=60)
        tok = created['share_token']
        share_id = created['share_id']

        # Force share into expired state AND erase origin session directly in keys (without cascading grant state yet)
        with self.svc._lock:
            with self.svc._db:
                self.svc._db.execute(
                    "UPDATE preview_share_grants SET state = 'expired', expires_at = ? WHERE share_id = ?",
                    (time.time() - 10.0, share_id),
                )
        self.svc.keys.erase_scope('t1', 'session:s-origin-erased', reason='origin-erased')

        with self.assertRaises(PreviewNotFoundError):
            self.share_svc.get_public_share_view(
                token=tok, client_ip='203.0.113.123', user_agent='ShouldNotBeLogged/1.0'
            )

        # Zero rows in preview_share_access_logs, and revoked_hit_count incremented!
        log_cnt = int(
            self.svc._db.execute(
                'SELECT COUNT(*) FROM preview_share_access_logs WHERE share_id = ?', (share_id,)
            ).fetchone()[0]
        )
        self.assertEqual(log_cnt, 0)
        ctr = self.svc._db.execute(
            'SELECT revoked_hit_count FROM preview_share_erased_counters WHERE tenant_id = ? AND share_id = ?',
            ('t1', share_id),
        ).fetchone()
        self.assertIsNotNone(ctr)
        self.assertGreaterEqual(int(ctr['revoked_hit_count']), 1)

    def test_pg_mode_shared_audit_salt_consistent_across_replicas(self) -> None:
        """P1-09 #2: Multi-replica PostgreSQL mode converges on one shared DB salt without replica-local files."""
        import os
        import sqlite3

        shared_db = sqlite3.connect(':memory:', check_same_thread=False)
        shared_db.row_factory = sqlite3.Row
        shared_db.execute(
            """
            CREATE TABLE preview_share_runtime_config (
                config_key TEXT PRIMARY KEY,
                config_value BLOB NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )

        # Temporarily clear env vars that could override salt derivation
        saved_salt = os.environ.pop('VERONICA_SHARE_AUDIT_SALT', None)
        saved_inter = os.environ.pop('VERONICA_INTERSERVICE_SECRET', None)
        try:
            with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
                # Build two fake replica preview services sharing `shared_db` with `_pg_conn` non-None
                class _StubKeys:
                    def add_cleanup_hook(self, _fn):
                        pass

                class _ReplicaPreview:
                    def __init__(self, root: Path):
                        self._pg_conn = object()
                        self._lock = self_lock
                        self._db = shared_db
                        self._root = root
                        self.keys = _StubKeys()

                import threading
                self_lock = threading.RLock()
                r1 = PreviewShareService(_ReplicaPreview(Path(d1)))  # type: ignore[arg-type]
                r2 = PreviewShareService(_ReplicaPreview(Path(d2)))  # type: ignore[arg-type]

                self.assertEqual(r1._audit_salt, r2._audit_salt)
                self.assertEqual(
                    r1._hash_client_ip('t1', 'shr_1', '198.51.100.5'),
                    r2._hash_client_ip('t1', 'shr_1', '198.51.100.5'),
                )
                # Verify neither replica created a replica-local `.share_audit_salt` file
                self.assertFalse((Path(d1) / '.share_audit_salt').exists())
                self.assertFalse((Path(d2) / '.share_audit_salt').exists())
        finally:
            shared_db.close()
            if saved_salt is not None:
                os.environ['VERONICA_SHARE_AUDIT_SALT'] = saved_salt
            if saved_inter is not None:
                os.environ['VERONICA_INTERSERVICE_SECRET'] = saved_inter

    def test_bp03r2_erasure_purges_logs_and_post_revoke_hits_only_increment_counters(self) -> None:
        created = self._create_public_share(session_id='s-erase')
        tok = created['share_token']
        share_id = created['share_id']

        self.share_svc.get_public_share_view(token=tok, client_ip='203.0.113.88', user_agent='VisitorBeforeErase')
        before = self.share_svc.get_share_access_logs(
            tenant_id='t1', share_id=share_id, principal_id='owner-alice'
        )
        self.assertEqual(before['total_logs'], 1)

        # Erase origin session -> cascades revocation & purges identifiable logs!
        status = self.svc.erase_session_previews(
            tenant_id='t1', session_id='s-erase', actor_principal_id='owner-alice', reason='gdpr-erasure'
        )
        self.assertTrue(status['verified_erased'])

        after_erase = self.share_svc.get_share_access_logs(
            tenant_id='t1', share_id=share_id, principal_id='owner-alice'
        )
        self.assertEqual(after_erase['total_logs'], 0)
        self.assertEqual(after_erase['items'], [])

        # Subsequent hits against revoked/erased share MUST NOT insert into preview_share_access_logs!
        for _ in range(3):
            with self.assertRaises(PreviewNotFoundError):
                self.share_svc.get_public_share_view(
                    token=tok, client_ip='203.0.113.99', user_agent='PostEraseVisitor/1.0'
                )

        after_hits = self.share_svc.get_share_access_logs(
            tenant_id='t1', share_id=share_id, principal_id='owner-alice'
        )
        self.assertEqual(after_hits['total_logs'], 0)
        self.assertEqual(after_hits['items'], [])
        self.assertEqual(after_hits['summary']['revoked_hit_count'], 3)
        # Double-check raw table directly
        raw_cnt = int(
            self.svc._db.execute(
                'SELECT COUNT(*) FROM preview_share_access_logs WHERE tenant_id = ? AND share_id = ?',
                ('t1', share_id),
            ).fetchone()[0]
        )
        self.assertEqual(raw_cnt, 0)


class Wave2BEncryptedAnnotationsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._tmp.name)
        self.files: dict[str, bytes] = {
            '/mnt/user-data/workspace/spec.md': b'# Architecture Spec v1\n\nLine 3 content.\n',
        }
        self.versions: dict[str, str] = {
            '/mnt/user-data/workspace/spec.md': 'sbx:version_token_0001',
        }

        def _sandbox_resolver(*, tenant_id: str, principal_id: str, session_id: str, path: str, max_bytes: int):
            if path not in self.files:
                raise FileNotFoundError(path)
            raw = self.files[path]
            return {
                'filename': Path(path).name,
                'raw_bytes': raw,
                'byte_length': len(raw),
                'version_token': self.versions[path],
                'sha256': hashlib.sha256(raw).hexdigest(),
                'content_type': 'text/markdown',
            }

        self.svc = PreviewService(self.data_dir, sandbox_resolver=_sandbox_resolver)
        self.share_svc = PreviewShareService(self.svc)
        self.rbac = StaticTenantRbacPolicy(
            {
                't1': {
                    'admin-user': ['tenant_admin'],
                    'alice': ['agent_operator'],
                    'bob': ['agent_operator'],
                }
            }
        )
        self.rt = _DummyRuntime(self.svc, self.share_svc, rbac_policy=self.rbac)

    def tearDown(self) -> None:
        self.svc.close()
        self._tmp.cleanup()

    def _resolve_for(self, principal_id: str, session_id: str = 'sess-ann') -> dict:
        return self.svc.resolve_preview(
            tenant_id='t1',
            principal_id=principal_id,
            source_payload={
                'kind': 'sandbox_file',
                'session_id': session_id,
                'path': '/mnt/user-data/workspace/spec.md',
            },
        )

    def test_ciphertext_at_rest_version_isolation_auth_matrix_and_cas(self) -> None:
        desc_alice = self._resolve_for('alice')
        desc_bob = self._resolve_for('bob')
        desc_admin = self._resolve_for('admin-user')

        secret_note = 'ULTRA_CONFIDENTIAL_ANNOTATION_BODY_991122'
        created = self.svc.create_annotation(
            tenant_id='t1',
            principal_id='alice',
            descriptor_id=desc_alice['descriptor_id'],
            payload={'anchor_kind': 'line', 'anchor': {'line': 3}, 'body': secret_note},
        )
        ann_id = created['annotation_id']
        self.assertEqual(created['version'], 1)
        self.assertEqual(created['state'], 'open')
        self.assertEqual(created['body'], secret_note)

        # Plaintext body MUST NEVER appear in SQLite file on disk (BP03R2 ciphertext-at-rest!)
        self.svc._db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        raw_sqlite = (self.data_dir / 'preview_service' / 'descriptors.sqlite').read_bytes()
        self.assertNotIn(secret_note.encode('utf-8'), raw_sqlite)

        # Collaborator (bob) can list and resolve, CANNOT edit body (403), CANNOT delete (403)
        bob_list = self.svc.list_annotations(
            tenant_id='t1', principal_id='bob', descriptor_id=desc_bob['descriptor_id']
        )
        self.assertEqual(len(bob_list['items']), 1)
        self.assertEqual(bob_list['open_count'], 1)

        with self.assertRaises(AnnotationForbiddenError):
            self.svc.patch_annotation(
                tenant_id='t1',
                principal_id='bob',
                descriptor_id=desc_bob['descriptor_id'],
                annotation_id=ann_id,
                payload={'expected_version': 1, 'body': 'tampered by bob'},
            )

        with self.assertRaises(AnnotationForbiddenError):
            self.svc.delete_annotation(
                tenant_id='t1',
                principal_id='bob',
                descriptor_id=desc_bob['descriptor_id'],
                annotation_id=ann_id,
                expected_version=1,
                is_admin=False,
            )

        # P1-07: DELETE without expected_version MUST fail closed with 428 Precondition Required
        with self.assertRaises(AnnotationPreconditionRequiredError):
            self.svc.delete_annotation(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc_alice['descriptor_id'],
                annotation_id=ann_id,
                expected_version=None,
                is_admin=False,
            )

        # Missing expected_version on PATCH -> 428
        with self.assertRaises(AnnotationPreconditionRequiredError):
            self.svc.patch_annotation(
                tenant_id='t1',
                principal_id='bob',
                descriptor_id=desc_bob['descriptor_id'],
                annotation_id=ann_id,
                payload={'state': 'resolved'},
            )

        # Collaborator resolves with valid CAS expected_version=1 -> version becomes 2
        resolved = self.svc.patch_annotation(
            tenant_id='t1',
            principal_id='bob',
            descriptor_id=desc_bob['descriptor_id'],
            annotation_id=ann_id,
            payload={'expected_version': 1, 'state': 'resolved'},
        )
        self.assertEqual(resolved['version'], 2)
        self.assertEqual(resolved['state'], 'resolved')
        self.assertEqual(resolved['resolved_by'], 'bob')

        # Stale CAS expected_version=1 -> 409 Conflict
        with self.assertRaises(AnnotationConflictError) as ctx_409:
            self.svc.patch_annotation(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc_alice['descriptor_id'],
                annotation_id=ann_id,
                payload={'expected_version': 1, 'body': 'stale edit'},
            )
        self.assertEqual(ctx_409.exception.status_code, 409)

        # Author edits body with expected_version=2 -> version becomes 3
        edited = self.svc.patch_annotation(
            tenant_id='t1',
            principal_id='alice',
            descriptor_id=desc_alice['descriptor_id'],
            annotation_id=ann_id,
            payload={'expected_version': 2, 'body': 'Updated by Alice'},
        )
        self.assertEqual(edited['version'], 3)
        self.assertEqual(edited['body'], 'Updated by Alice')

        # Cross-version isolation: updating file produces new version_token -> isolated empty list!
        self.files['/mnt/user-data/workspace/spec.md'] = b'# Architecture Spec v2\n\nNew content.\n'
        self.versions['/mnt/user-data/workspace/spec.md'] = 'sbx:version_token_0002'
        desc_v2 = self._resolve_for('alice')
        v2_list = self.svc.list_annotations(
            tenant_id='t1', principal_id='alice', descriptor_id=desc_v2['descriptor_id']
        )
        self.assertEqual(v2_list['items'], [])

        # HTTP router end-to-end: admin can DELETE alice's v1 annotation via HTTP (with CAS check)
        # Re-resolve v1 not needed; use desc_admin on v1 (still active if not invalidated—note resolve_preview v2 invalidated v1 descriptors!)
        # Let's create a fresh annotation on v2 and test HTTP GET/POST/PATCH/DELETE!
        r_post = dispatch_preview_http_request(
            self.rt,
            method='POST',
            path=f'/v1/tenants/t1/preview/descriptors/{desc_v2["descriptor_id"]}/annotations',
            headers={},
            raw_body=json.dumps({'anchor_kind': 'document', 'body': 'HTTP created note'}).encode('utf-8'),
            caller_tenant='t1',
            caller_principal='alice',
        )
        assert r_post is not None
        self.assertEqual(r_post.status_code, 201)
        http_ann = json.loads(r_post.body.decode('utf-8'))

        # Admin resolves own descriptor on v2 and deletes Alice's annotation via HTTP DELETE
        desc_admin_v2 = self._resolve_for('admin-user')
        # Missing expected_version -> 428 Precondition Required (P1-07)
        r_del_428 = dispatch_preview_http_request(
            self.rt,
            method='DELETE',
            path=f'/v1/tenants/t1/preview/descriptors/{desc_admin_v2["descriptor_id"]}/annotations/{http_ann["annotation_id"]}',
            headers={},
            raw_body=b'',
            caller_tenant='t1',
            caller_principal='admin-user',
        )
        assert r_del_428 is not None
        self.assertEqual(r_del_428.status_code, 428)

        # Stale expected_version -> 409 Conflict
        r_del_conflict = dispatch_preview_http_request(
            self.rt,
            method='DELETE',
            path=f'/v1/tenants/t1/preview/descriptors/{desc_admin_v2["descriptor_id"]}/annotations/{http_ann["annotation_id"]}?expected_version=99',
            headers={},
            raw_body=b'',
            caller_tenant='t1',
            caller_principal='admin-user',
        )
        assert r_del_conflict is not None
        self.assertEqual(r_del_conflict.status_code, 409)

        # Valid If-Match header ("1") -> 200 OK
        r_del_ok = dispatch_preview_http_request(
            self.rt,
            method='DELETE',
            path=f'/v1/tenants/t1/preview/descriptors/{desc_admin_v2["descriptor_id"]}/annotations/{http_ann["annotation_id"]}',
            headers={'If-Match': '"1"'},
            raw_body=b'',
            caller_tenant='t1',
            caller_principal='admin-user',
        )
        assert r_del_ok is not None
        self.assertEqual(r_del_ok.status_code, 200)

    def test_atomic_200_annotation_cap_and_bp03r2_erasure(self) -> None:
        desc = self._resolve_for('alice', session_id='sess-cap')
        for i in range(MAX_ANNOTATIONS_PER_VERSION):
            self.svc.create_annotation(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc['descriptor_id'],
                payload={'anchor_kind': 'page', 'anchor': {'page': 1}, 'body': f'Note #{i + 1}'},
            )
        # 201st fails atomically with 409 Conflict
        with self.assertRaises(AnnotationConflictError) as ctx:
            self.svc.create_annotation(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc['descriptor_id'],
                payload={'anchor_kind': 'document', 'body': 'Overflow note'},
            )
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertEqual(ctx.exception.code, 'annotation-limit-exceeded')

        # BP03R2 session erasure destroys generation key, purges all rows, and blocks late writes!
        status = self.svc.erase_session_previews(
            tenant_id='t1', session_id='sess-cap', actor_principal_id='alice', reason='bp03r2-test'
        )
        self.assertTrue(status['verified_erased'])

        remaining = int(
            self.svc._db.execute(
                "SELECT COUNT(*) FROM preview_annotations WHERE tenant_id = 't1' AND scope_id = 'session:sess-cap'"
            ).fetchone()[0]
        )
        self.assertEqual(remaining, 0)

        with self.assertRaises(PreviewForbiddenError):
            self.svc.list_annotations(
                tenant_id='t1', principal_id='alice', descriptor_id=desc['descriptor_id']
            )
        with self.assertRaises(PreviewForbiddenError):
            self.svc.create_annotation(
                tenant_id='t1',
                principal_id='alice',
                descriptor_id=desc['descriptor_id'],
                payload={'anchor_kind': 'document', 'body': 'Late write after erasure'},
            )

    def test_annotations_blocked_on_public_share_descriptors(self) -> None:
        self.svc.put_preview_policy(
            tenant_id='t1',
            principal_id='admin-user',
            payload={
                'expected_version': 0,
                'policy': {'allow_external_share': True, 'allow_public_link_share': True},
            },
        )
        created = self.share_svc.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'session_id': 'sess-sh-ann',
                'title': 'Share No Annotations',
                'visibility': 'public_link',
                'items': [{'kind': 'sandbox_file', 'session_id': 'sess-sh-ann', 'path': '/mnt/user-data/workspace/spec.md'}],
            },
        )
        share_id = created['share_id']
        desc_row = self.svc._db.execute(
            'SELECT descriptor_id FROM preview_descriptors WHERE scope_id = ?',
            (f'share:{share_id}',),
        ).fetchone()
        assert desc_row is not None
        with self.assertRaises(PreviewForbiddenError):
            self.svc.list_annotations(
                tenant_id='t1', principal_id='alice', descriptor_id=str(desc_row['descriptor_id'])
            )


if __name__ == '__main__':
    unittest.main()
