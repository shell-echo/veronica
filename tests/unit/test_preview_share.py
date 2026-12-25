"""End-to-end verification suite for Governed Task & Artifact External Sharing (`PreviewShareService`).

Covers:
  1. Pure share contract fail-closed validation (unknown visibility, public_link without
     allow_external_share, invited without principals, token format, transcript sanitization).
  2. Default fail-closed tenant policy (`allow_external_share=False`, `allow_public_link_share=False`).
  3. All 3 visibility tiers (`tenant_internal`, `invited_principals`, `public_link`):
     one-time plaintext token issuance, anti-enumeration uniform 404, 401 on unauthenticated
     internal/invited shares, independent `share:<id>` key/scope isolation, distinct opaque ETag,
     strictly read-only descriptors (`edit_mode=none`, `save_modes=[]`), zero origin metadata leakage.
  4. Optional passcode protection (PBKDF2-HMAC-SHA256 + 5-failure 429 lockout) & atomic `max_views`.
  5. Cascading revocation:
     (a) explicit owner/admin revoke aborts in-flight Range stream & destroys share key;
     (b) origin session BP03R2 erasure automatically cascades and revokes all active shares;
     (c) withdrawing a pinned `delivery_revision` cascades and blocks access;
     (d) disabling tenant `allow_external_share` immediately blocks live share access;
     (e) suspending tenant immediately blocks live share access.
  6. Real Native HTTP Server + ASGI 3.0 Adapter dispatch over `/v1/tenants/<t>/preview/shares`
     and `/v1/public/shares/<token>/...` with Sig v2 verification (including Range 206/416,
     HEAD, If-Match 412, If-None-Match 304, and rejecting tampered visitor/passcode headers).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct
import tempfile
import threading
import time
import unittest
from urllib import error as urlerror
from urllib import request as urlrequest
import zlib

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
from veronica.http_server import _VeronicaThreadingHTTPServer
from veronica.multi_process_topology import InterserviceAuthVerifier
from veronica.preview_contract import PreviewContractError, PreviewSource, TenantPreviewPolicy
from veronica.preview_service import PreviewForbiddenError, PreviewNotFoundError, PreviewService
from veronica.preview_share_contract import (
    ShareGrantCreateRequest,
    sanitize_task_transcript,
    validate_share_token,
)
from veronica.preview_share_service import (
    PreviewShareService,
    ShareAuthRequiredError,
    SharePasscodeRequiredError,
    ShareRateLimitedError,
)
from veronica.preview_worker_service import sign_worker_dispatch_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime, _make_multitenant_handler


def _make_png(width: int = 2, height: int = 2) -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
        return struct.pack('>I', len(payload)) + tag + payload + struct.pack('>I', crc)

    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    raw_rows = b''.join(b'\x00' + b'\x40\x80\xc0' * width for _ in range(height))
    idat = zlib.compress(raw_rows)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', idat) + chunk(b'IEND', b'')


class PreviewShareContractTest(unittest.TestCase):
    def test_policy_fail_closed_defaults_and_coupling(self) -> None:
        default_pol = TenantPreviewPolicy.default()
        self.assertFalse(default_pol.allow_external_share)
        self.assertFalse(default_pol.allow_public_link_share)
        self.assertFalse(default_pol.allow_share_download)
        self.assertEqual(default_pol.max_share_ttl_seconds, 7 * 86400)

        # Public link cannot be enabled while external share is disabled
        bad = default_pol.to_dict()
        bad['allow_external_share'] = False
        bad['allow_public_link_share'] = True
        with self.assertRaises(PreviewContractError):
            TenantPreviewPolicy.from_payload(bad)

    def test_share_request_fail_closed_validation(self) -> None:
        # Unknown visibility rejected
        with self.assertRaises(PreviewContractError):
            ShareGrantCreateRequest.from_payload(
                {
                    'session_id': 's1',
                    'title': 'Test',
                    'visibility': 'world_writable',
                    'items': [{'kind': 'delivery_revision', 'session_id': 's1', 'revision_id': 'rev1'}],
                },
                tenant_id='t1',
            )

        # invited_principals without recipients rejected
        with self.assertRaises(PreviewContractError):
            ShareGrantCreateRequest.from_payload(
                {
                    'session_id': 's1',
                    'title': 'Test',
                    'visibility': 'invited_principals',
                    'items': [{'kind': 'delivery_revision', 'session_id': 's1', 'revision_id': 'rev1'}],
                },
                tenant_id='t1',
            )

        # share_snapshot cannot be re-shared
        with self.assertRaises(PreviewContractError):
            ShareGrantCreateRequest.from_payload(
                {
                    'session_id': 's1',
                    'title': 'Reshare',
                    'visibility': 'tenant_internal',
                    'items': [{'kind': 'share_snapshot', 'share_id': 'shr_1', 'item_id': 'sitem_1'}],
                },
                tenant_id='t1',
            )

        # Higher schema version rejected
        with self.assertRaises(PreviewContractError):
            ShareGrantCreateRequest.from_payload(
                {
                    'schema_version': 99,
                    'session_id': 's1',
                    'title': 'Future',
                    'visibility': 'tenant_internal',
                    'items': [{'kind': 'delivery_revision', 'session_id': 's1', 'revision_id': 'rev1'}],
                },
                tenant_id='t1',
            )

        # Token validation
        self.assertEqual(validate_share_token('vshr_' + 'A' * 43), 'vshr_' + 'A' * 43)
        with self.assertRaises(PreviewContractError):
            validate_share_token('bad_token')
        with self.assertRaises(PreviewContractError):
            validate_share_token('vshr_short')

    def test_transcript_sanitization_strips_secrets_and_paths(self) -> None:
        messages = [
            {'role': 'system', 'content': 'Internal system prompt with secret'},
            {'role': 'tool', 'content': 'raw tool output'},
            {
                'role': 'user',
                'content': 'Check /Users/alice/secret/file.env with Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig',
            },
            {
                'role': 'assistant',
                'content': 'Done! Key sk-1234567890abcdefghijklmnop and token vshr_abcdefghijklmnopqrstuvwxyz0123456789ABCD redacted.',
            },
        ]
        out = sanitize_task_transcript(messages)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]['role'], 'user')
        self.assertNotIn('/Users/alice', out[0]['content'])
        self.assertNotIn('eyJhbGci', out[0]['content'])
        self.assertEqual(out[1]['role'], 'assistant')
        self.assertNotIn('sk-1234567890', out[1]['content'])
        self.assertNotIn('vshr_abcdefgh', out[1]['content'])


class PreviewShareServiceE2ETest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._tmp.name)
        self.active_deliveries: dict[str, tuple[dict, bytes]] = {
            'rev_md': (
                {'filename': 'report.md', 'revision_id': 'rev_md', 'content_type': 'text/markdown'},
                b'# Q4 Summary\n\nAll systems operational.\n',
            ),
            'rev_png': (
                {'filename': 'chart.png', 'revision_id': 'rev_png', 'content_type': 'image/png'},
                _make_png(4, 4),
            ),
            'rev_csv': (
                {'filename': 'metrics.csv', 'revision_id': 'rev_csv', 'content_type': 'text/csv'},
                b'metric,value\nlatency_ms,42\nuptime,99.99\n',
            ),
            'rev_bin': (
                {'filename': 'media.txt', 'revision_id': 'rev_bin', 'content_type': 'text/plain'},
                b'0123456789ABCDEF' * 700,
            ),
        }
        self.withdrawn_revs: set[str] = set()
        self.tenant_active = True

        def _resolve_delivery(*, tenant_id: str, principal_id: str, session_id: str, revision_id: str, asset_id=None):
            if revision_id in self.withdrawn_revs or revision_id not in self.active_deliveries:
                raise FileNotFoundError(f'delivery-not-found:{revision_id}')
            return self.active_deliveries[revision_id]

        def _validate_delivery(*, tenant_id: str, principal_id: str, session_id: str, revision_id: str) -> bool:
            return revision_id in self.active_deliveries and revision_id not in self.withdrawn_revs

        def _resolve_transcript(*, tenant_id: str, principal_id: str, session_id: str):
            return [
                {'role': 'system', 'content': 'hidden system'},
                {'role': 'user', 'content': 'Generate report from /home/dev/private.txt'},
                {'role': 'assistant', 'content': 'Report ready! Token sk-abcdefghijklmnopqrstuvwxyz012345 omitted.'},
            ]

        self.preview = PreviewService(
            self.data_dir / 'preview_service',
            delivery_resolver=_resolve_delivery,
            delivery_validator=_validate_delivery,
            chunk_size=64,
            stream_recheck_interval_seconds=0.0,
            stream_recheck_byte_threshold=64,
        )
        self.shares = PreviewShareService(
            self.preview,
            transcript_resolver=_resolve_transcript,
            tenant_active_checker=lambda tid: self.tenant_active,
        )
        self.preview.add_session_erasure_listener(
            lambda tid, sid, rsn: self.shares.cascade_revoke_for_session(tenant_id=tid, session_id=sid, reason=rsn)
        )

    def tearDown(self) -> None:
        self.preview.close()
        self._tmp.cleanup()

    def _enable_sharing(self, *, public_link: bool = True, allow_download: bool = True) -> None:
        pol = TenantPreviewPolicy.default().to_dict()
        pol['allow_external_share'] = True
        pol['allow_public_link_share'] = public_link
        pol['allow_share_download'] = allow_download
        cur = self.preview.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        self.preview.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur['scope_version'], 'policy': pol, 'reason': 'enable-share-test'},
        )

    def test_default_deny_policy_blocks_share_creation(self) -> None:
        with self.assertRaises(PreviewForbiddenError):
            self.shares.create_share(
                tenant_id='t1',
                principal_id='alice',
                payload={
                    'title': 'Blocked by default',
                    'visibility': 'tenant_internal',
                    'session_id': 'sess_1',
                    'items': [{'kind': 'delivery_revision', 'session_id': 'sess_1', 'revision_id': 'rev_md'}],
                },
            )

        # Enable external share without public link -> public_link still blocked
        self._enable_sharing(public_link=False, allow_download=False)
        with self.assertRaises(PreviewForbiddenError):
            self.shares.create_share(
                tenant_id='t1',
                principal_id='alice',
                payload={
                    'title': 'Public blocked',
                    'visibility': 'public_link',
                    'session_id': 'sess_1',
                    'items': [{'kind': 'delivery_revision', 'session_id': 'sess_1', 'revision_id': 'rev_md'}],
                },
            )

    def test_visibility_tiers_isolation_passcode_and_max_views(self) -> None:
        self._enable_sharing(public_link=True, allow_download=True)

        # 1. tenant_internal share
        internal = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Internal Share',
                'visibility': 'tenant_internal',
                'session_id': 'sess_1',
                'items': [{'kind': 'delivery_revision', 'session_id': 'sess_1', 'revision_id': 'rev_md'}],
            },
        )
        tok_int = internal['share_token']
        self.assertTrue(tok_int.startswith('vshr_'))
        # Subsequent list/get MUST NOT expose plaintext share_token
        listed = self.shares.list_shares(tenant_id='t1', principal_id='alice', session_id='sess_1')
        self.assertEqual(len(listed), 1)
        self.assertNotIn('share_token', listed[0])

        # Anonymous visitor gets 401 auth required
        with self.assertRaises(ShareAuthRequiredError):
            self.shares.get_public_share_view(token=tok_int)
        # Cross-tenant visitor gets uniform 404 (anti-enumeration)
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=tok_int, visitor_tenant_id='t2', visitor_principal_id='mallory')
        # Same-tenant visitor succeeds
        v_int = self.shares.get_public_share_view(token=tok_int, visitor_tenant_id='t1', visitor_principal_id='bob')
        self.assertEqual(len(v_int['items']), 1)

        # 2. invited_principals share
        invited = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Partner Share',
                'visibility': 'invited_principals',
                'allowed_principals': ['t2:partner_bob'],
                'session_id': 'sess_1',
                'items': [{'kind': 'delivery_revision', 'session_id': 'sess_1', 'revision_id': 'rev_md'}],
            },
        )
        tok_inv = invited['share_token']
        with self.assertRaises(ShareAuthRequiredError):
            self.shares.get_public_share_view(token=tok_inv)
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=tok_inv, visitor_tenant_id='t2', visitor_principal_id='uninvited')
        v_inv = self.shares.get_public_share_view(
            token=tok_inv, visitor_tenant_id='t2', visitor_principal_id='partner_bob'
        )
        self.assertTrue(v_inv['unlocked'])

        # 3. public_link share with passcode + transcript + max_views=2
        pub = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Public Report',
                'description': 'Q4 deliverable',
                'visibility': 'public_link',
                'session_id': 'sess_1',
                'items': [
                    {'kind': 'delivery_revision', 'session_id': 'sess_1', 'revision_id': 'rev_md'},
                    {'kind': 'delivery_revision', 'session_id': 'sess_1', 'revision_id': 'rev_csv'},
                ],
                'passcode': 's3cret-pass',
                'include_sanitized_transcript': True,
                'allow_download': False,
                'max_views': 2,
            },
        )
        tok_pub = pub['share_token']

        # Locked view hides items and transcript
        locked_view = self.shares.get_public_share_view(token=tok_pub)
        self.assertTrue(locked_view['requires_passcode'])
        self.assertFalse(locked_view['unlocked'])
        self.assertEqual(locked_view['items'], [])
        self.assertIsNone(locked_view['transcript'])

        # Direct item access while locked & uncounted (max_views=2, view_count=0) is rejected fail-closed
        with self.assertRaises((SharePasscodeRequiredError, PreviewNotFoundError)):
            self.shares.get_shared_item_descriptor(token=tok_pub, item_id='any')

        # Wrong passcode rejected
        with self.assertRaises(SharePasscodeRequiredError):
            self.shares.verify_share_passcode(token=tok_pub, passcode='wrong')

        # Correct passcode unlocks
        unlock_res = self.shares.verify_share_passcode(token=tok_pub, passcode='s3cret-pass')
        self.assertTrue(unlock_res['unlocked'])

        # Unlocked view #1 exposes sanitized transcript and items (zero origin tenant/session leakage)
        v1 = self.shares.get_public_share_view(token=tok_pub, passcode_verified=True)
        self.assertTrue(v1['unlocked'])
        self.assertEqual(len(v1['items']), 2)
        self.assertIsNotNone(v1['transcript'])
        self.assertEqual(len(v1['transcript']), 2)
        self.assertNotIn('/home/dev', v1['transcript'][0]['content'])
        self.assertNotIn('sk-abcdefgh', v1['transcript'][1]['content'])
        self.assertNotIn('tenant_id', v1)
        self.assertNotIn('session_id', v1)

        # Descriptor isolation: share_snapshot, read-only, /api/share URL, distinct opaque ETag from origin
        origin_desc = self.preview.resolve_preview(
            tenant_id='t1',
            principal_id='alice',
            source_payload={'kind': 'delivery_revision', 'session_id': 'sess_1', 'revision_id': 'rev_md'},
        )
        md_item_id = v1['items'][0]['item_id']
        csv_item_id = v1['items'][1]['item_id']
        share_desc = self.shares.get_shared_item_descriptor(
            token=tok_pub, item_id=md_item_id, passcode_verified=True
        )
        self.assertEqual(share_desc['source']['kind'], 'share_snapshot')
        self.assertEqual(share_desc['edit_capability']['edit_mode'], 'none')
        self.assertEqual(share_desc['edit_capability']['save_modes'], [])
        self.assertFalse(share_desc['allowed_actions']['download'])
        self.assertTrue(share_desc['content_url'].startswith(f'/api/share/{tok_pub}/items/{md_item_id}/content'))
        self.assertNotEqual(share_desc['representation']['etag'], origin_desc['representation']['etag'])
        self.assertNotIn('sess_1', json.dumps(share_desc))

        # CSV sheet pagination works through share scope
        sheet = self.shares.get_shared_item_sheet(
            token=tok_pub, item_id=csv_item_id, sheet_index=0, passcode_verified=True
        )
        self.assertEqual(sheet['headers'], ['metric', 'value'])
        self.assertEqual(sheet['total_rows'], 2)

        # Unlocked view #2 reaches max_views=2; view #3 fails with uniform 404
        self.shares.get_public_share_view(token=tok_pub, passcode_verified=True)
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=tok_pub, passcode_verified=True)

    def test_passcode_brute_force_lockout(self) -> None:
        self._enable_sharing(public_link=True, allow_download=False)
        created = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Locked Share',
                'visibility': 'public_link',
                'session_id': 'sess_1',
                'items': [{'kind': 'delivery_revision', 'session_id': 'sess_1', 'revision_id': 'rev_md'}],
                'passcode': 'right-code',
            },
        )
        tok = created['share_token']
        for _ in range(4):
            with self.assertRaises(SharePasscodeRequiredError):
                self.shares.verify_share_passcode(token=tok, passcode='bad-code')
        # 5th failure triggers 429 lockout
        with self.assertRaises(ShareRateLimitedError):
            self.shares.verify_share_passcode(token=tok, passcode='bad-code')
        # Even the right passcode is blocked during lockout
        with self.assertRaises(ShareRateLimitedError):
            self.shares.verify_share_passcode(token=tok, passcode='right-code')

    def test_cascading_revocation_on_revoke_erasure_withdrawal_policy_and_suspension(self) -> None:
        self._enable_sharing(public_link=True, allow_download=True)

        # (a) Explicit revoke aborts an active in-flight Range stream
        s1 = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Stream Revoke',
                'visibility': 'public_link',
                'session_id': 'sess_stream',
                'items': [{'kind': 'delivery_revision', 'session_id': 'sess_stream', 'revision_id': 'rev_bin'}],
            },
        )
        tok1 = s1['share_token']
        v1 = self.shares.get_public_share_view(token=tok1)
        item1 = v1['items'][0]['item_id']
        stream = self.shares.open_shared_item_stream(token=tok1, item_id=item1, method='GET')
        try:
            first_chunk = next(stream.chunks)
            self.assertGreater(len(first_chunk), 0)
            self.shares.revoke_share(
                tenant_id='t1', actor_principal_id='alice', share_id=s1['share_id'], reason='manual'
            )
            with self.assertRaises(PermissionError):
                for _ in stream.chunks:
                    pass
        finally:
            stream.close()
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=tok1)

        # (b) Origin session BP03R2 erasure automatically cascades to active shares
        s2 = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Session Cascade',
                'visibility': 'public_link',
                'session_id': 'sess_erase',
                'items': [{'kind': 'delivery_revision', 'session_id': 'sess_erase', 'revision_id': 'rev_md'}],
            },
        )
        tok2 = s2['share_token']
        self.assertTrue(self.shares.get_public_share_view(token=tok2)['unlocked'])
        self.preview.erase_session_previews_internal(tenant_id='t1', session_id='sess_erase', reason='gdpr-delete')
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=tok2)

        # (c) Withdrawing pinned delivery_revision cascades & blocks share access
        s3 = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Delivery Withdrawal Cascade',
                'visibility': 'public_link',
                'session_id': 'sess_deliv',
                'items': [{'kind': 'delivery_revision', 'session_id': 'sess_deliv', 'revision_id': 'rev_png'}],
            },
        )
        tok3 = s3['share_token']
        self.assertTrue(self.shares.get_public_share_view(token=tok3)['unlocked'])
        self.withdrawn_revs.add('rev_png')
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=tok3)
        self.withdrawn_revs.discard('rev_png')

        # (d) Disabling tenant sharing policy blocks live share immediately
        s4 = self.shares.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Policy Revoke',
                'visibility': 'public_link',
                'session_id': 'sess_pol',
                'items': [{'kind': 'delivery_revision', 'session_id': 'sess_pol', 'revision_id': 'rev_md'}],
            },
        )
        tok4 = s4['share_token']
        self.assertTrue(self.shares.get_public_share_view(token=tok4)['unlocked'])
        pol_off = TenantPreviewPolicy.default().to_dict()
        cur = self.preview.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        self.preview.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur['scope_version'], 'policy': pol_off, 'reason': 'disable-sharing'},
        )
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=tok4)

        # (e) Re-enable policy, then suspend tenant -> blocks share immediately
        self._enable_sharing(public_link=True, allow_download=True)
        self.assertTrue(self.shares.get_public_share_view(token=tok4)['unlocked'])
        self.tenant_active = False
        with self.assertRaises(PreviewNotFoundError):
            self.shares.get_public_share_view(token=tok4)


class PreviewShareHttpAndAsgiTransportTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self._tmp.name)
        self.secret = 'veronica-share-test-secret-0123456789'
        self.runtime = MultiTenantPlatformRuntime(
            data_dir=self.data_dir,
            rbac_policy=StaticTenantRbacPolicy({'t1': {'admin': ['tenant_admin'], 'alice': ['agent_operator']}}),
        )
        self.runtime.issue_agent_grant(
            't1',
            'admin',
            't1',
            {
                'grant_id': 'g-http-share',
                'principal_id': 'alice',
                'allowed_models': ['m'],
                'budget_token_limit': 100000,
            },
        )
        sess = self.runtime.create_agent_session(
            caller_tenant_id='t1',
            caller_principal_id='alice',
            target_tenant_id='t1',
            payload={'session_id': 'sess-http-1', 'grant_id': 'g-http-share'},
        )
        self.session_id = str(sess['session_id'])
        # Seed a test delivery on preview_service directly for deterministic transport tests
        self._sample_bytes = b'ABCDEFGHIJ0123456789abcdefghij0123456789'
        self.runtime.preview_service._delivery_resolver = lambda **kw: (
            {'filename': 'sample.txt', 'revision_id': kw['revision_id'], 'content_type': 'text/plain'},
            self._sample_bytes,
        )
        self.runtime.preview_service._delivery_validator = lambda **kw: True

        # Enable external + public link sharing on tenant t1
        pol = TenantPreviewPolicy.default().to_dict()
        pol['allow_external_share'] = True
        pol['allow_public_link_share'] = True
        pol['allow_share_download'] = True
        cur = self.runtime.preview_service.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        self.runtime.preview_service.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur['scope_version'], 'policy': pol, 'reason': 'enable-http-test'},
        )

        # Native HTTP Server
        verifier = InterserviceAuthVerifier(self.secret, nonce_store=InMemoryNonceStore())
        handler_cls = _make_multitenant_handler(self.runtime, hmac_verifier=verifier)
        self.httpd = _VeronicaThreadingHTTPServer(('127.0.0.1', 0), handler_cls)
        self.port = self.httpd.server_address[1]
        self._thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._thread.start()

        # ASGI 3.0 Adapter
        self.asgi = MultiTenantAsgiAdapter(
            self.runtime,
            signature_verifier=HmacSignatureAdapter(
                InterserviceAuthVerifier(self.secret, nonce_store=InMemoryNonceStore())
            ),
        )

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self.runtime.close()
        self._tmp.cleanup()

    def _signed_headers(
        self,
        method: str,
        path: str,
        body: bytes = b'',
        *,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, str]:
        return sign_worker_dispatch_headers(
            secret=self.secret,
            method=method,
            path=path,
            body=body,
            bound_headers=dict(extra_headers or {}),
        )

    def _http_call(
        self,
        method: str,
        path: str,
        body: bytes = b'',
        *,
        extra_headers: dict[str, str] | None = None,
        tamper_headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        hdrs = self._signed_headers(method, path, body, extra_headers=extra_headers)
        if body:
            hdrs['Content-Type'] = 'application/json'
        if tamper_headers:
            hdrs.update(tamper_headers)
        req = urlrequest.Request(
            f'http://127.0.0.1:{self.port}{path}',
            data=body if method in ('POST', 'PUT', 'PATCH') else None,
            headers=hdrs,
            method=method,
        )
        try:
            with urlrequest.urlopen(req, timeout=10) as resp:
                return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read()
        except urlerror.HTTPError as exc:
            return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()

    def test_native_http_and_asgi_share_flow_range_and_sig_tampering(self) -> None:
        # 1. Create public share via Native HTTP control plane
        create_body = json.dumps(
            {
                'title': 'HTTP Transport Share',
                'visibility': 'public_link',
                'session_id': self.session_id,
                'items': [{'kind': 'delivery_revision', 'session_id': self.session_id, 'revision_id': 'rev_1'}],
                'passcode': 'pass-1234',
                'allow_download': True,
            }
        ).encode('utf-8')
        st, _, raw = self._http_call(
            'POST',
            '/v1/tenants/t1/preview/shares',
            create_body,
            extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'alice'},
        )
        self.assertEqual(st, 201, raw)
        created = json.loads(raw.decode('utf-8'))
        token = created['share_token']
        share_id = created['share_id']

        # 2. Tampering with X-Veronica-Share-Passcode-Verified after signing is rejected with 401!
        st_tamper, _, _ = self._http_call(
            'GET',
            f'/v1/public/shares/{token}',
            extra_headers={'X-Veronica-Share-Access': 'public'},
            tamper_headers={'X-Veronica-Share-Passcode-Verified': '1'},
        )
        self.assertEqual(st_tamper, 401)

        # 3. Unlock via Native HTTP (anonymous, only mandatory X-Veronica-Share-Access bound)
        st_u, hdr_u, raw_u = self._http_call(
            'POST',
            f'/v1/public/shares/{token}/unlock',
            json.dumps({'passcode': 'pass-1234'}).encode('utf-8'),
            extra_headers={'X-Veronica-Share-Access': 'public'},
        )
        self.assertEqual(st_u, 200, raw_u)
        self.assertEqual(hdr_u.get('referrer-policy'), 'no-referrer')
        self.assertEqual(hdr_u.get('x-robots-tag'), 'noindex, nofollow')

        # 4. Read public view via Native HTTP with signed passcode-verified header
        st_v, _, raw_v = self._http_call(
            'GET',
            f'/v1/public/shares/{token}',
            extra_headers={'X-Veronica-Share-Access': 'public', 'X-Veronica-Share-Passcode-Verified': '1'},
        )
        self.assertEqual(st_v, 200, raw_v)
        view = json.loads(raw_v.decode('utf-8'))
        item_id = view['items'][0]['item_id']

        # 5. Range 206, HEAD, 416, and If-Match 412 over Native HTTP
        content_path = f'/v1/public/shares/{token}/items/{item_id}/content'
        st_206, hdr_206, body_206 = self._http_call(
            'GET',
            content_path,
            extra_headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Share-Passcode-Verified': '1',
                'Range': 'bytes=0-9',
            },
        )
        self.assertEqual(st_206, 206)
        self.assertEqual(body_206, self._sample_bytes[:10])
        self.assertEqual(hdr_206.get('content-range'), f'bytes 0-9/{len(self._sample_bytes)}')
        etag = hdr_206['etag']

        st_head, hdr_head, body_head = self._http_call(
            'HEAD',
            content_path,
            extra_headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Share-Passcode-Verified': '1',
                'Range': 'bytes=0-5',
            },
        )
        self.assertEqual(st_head, 200)
        self.assertEqual(body_head, b'')
        self.assertEqual(hdr_head.get('content-length'), str(len(self._sample_bytes)))

        st_416, hdr_416, _ = self._http_call(
            'GET',
            content_path,
            extra_headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Share-Passcode-Verified': '1',
                'Range': 'bytes=999-1000',
            },
        )
        self.assertEqual(st_416, 416)
        self.assertEqual(hdr_416.get('content-range'), f'bytes */{len(self._sample_bytes)}')

        st_304, _, _ = self._http_call(
            'GET',
            content_path,
            extra_headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Share-Passcode-Verified': '1',
                'If-None-Match': etag,
            },
        )
        self.assertEqual(st_304, 304)

        st_412, _, _ = self._http_call(
            'GET',
            content_path,
            extra_headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Share-Passcode-Verified': '1',
                'If-Match': '"wrong-etag"',
            },
        )
        self.assertEqual(st_412, 412)

        # 6. Identical ASGI 3.0 dispatch for Range 206 & tamper rejection
        asgi_hdrs = self._signed_headers(
            'GET',
            content_path,
            extra_headers={
                'X-Veronica-Share-Access': 'public',
                'X-Veronica-Share-Passcode-Verified': '1',
                'Range': 'bytes=10-19',
            },
        )
        asgi_resp = self.asgi.handle_request(
            HttpAdapterRequest(
                method='GET',
                path=content_path,
                headers=tuple(asgi_hdrs.items()),
                body=b'',
            )
        )
        self.assertEqual(asgi_resp.status_code, 206)
        self.assertEqual(asgi_resp.body, self._sample_bytes[10:20])

        # Tampered visitor header over ASGI rejected with 401
        bad_asgi_hdrs = dict(asgi_hdrs)
        bad_asgi_hdrs['X-Veronica-Visitor-Tenant-Id'] = 't1'
        bad_asgi_resp = self.asgi.handle_request(
            HttpAdapterRequest(
                method='GET',
                path=content_path,
                headers=tuple(bad_asgi_hdrs.items()),
                body=b'',
            )
        )
        self.assertEqual(bad_asgi_resp.status_code, 401)

        # 7. Revoke via Native HTTP control plane -> public access immediately 404
        st_rev, _, _ = self._http_call(
            'POST',
            f'/v1/tenants/t1/preview/shares/{share_id}/revoke',
            json.dumps({'reason': 'done'}).encode('utf-8'),
            extra_headers={'X-Veronica-Tenant-Id': 't1', 'X-Veronica-Principal-Id': 'alice'},
        )
        self.assertEqual(st_rev, 200)
        st_after, _, _ = self._http_call(
            'GET',
            f'/v1/public/shares/{token}',
            extra_headers={'X-Veronica-Share-Access': 'public', 'X-Veronica-Share-Passcode-Verified': '1'},
        )
        self.assertEqual(st_after, 404)

    def test_share_security_hardening_regressions(self) -> None:
        # P0-01: Native HTTP & ASGI without signature verifier MUST fail-closed (401) on public share routes
        asgi_no_sig = MultiTenantAsgiAdapter(self.runtime, signature_verifier=None)
        no_sig_resp = asgi_no_sig.handle_request(
            HttpAdapterRequest(
                method='GET',
                path='/v1/public/shares/' + ('vshr_' + 'A' * 43),
                headers=(('X-Veronica-Share-Access', 'public'), ('X-Veronica-Share-Passcode-Verified', '1')),
                body=b'',
            )
        )
        self.assertEqual(no_sig_resp.status_code, 401)

        no_sig_srv = _VeronicaThreadingHTTPServer(
            ('127.0.0.1', 0), _make_multitenant_handler(self.runtime, hmac_verifier=None)
        )
        no_sig_port = no_sig_srv.server_address[1]
        threading.Thread(target=no_sig_srv.serve_forever, daemon=True).start()
        try:
            req = urlrequest.Request(
                f'http://127.0.0.1:{no_sig_port}/v1/public/shares/{"vshr_" + "A" * 43}',
                headers={'X-Veronica-Share-Access': 'public', 'X-Veronica-Share-Passcode-Verified': '1'},
                method='GET',
            )
            with self.assertRaises(urlerror.HTTPError) as ctx:
                urlrequest.urlopen(req, timeout=5)
            self.assertEqual(ctx.exception.code, 401)
            ctx.exception.close()
        finally:
            no_sig_srv.shutdown()
            no_sig_srv.server_close()

        # P2-02: Sanitizer strips PKCS#8 keys, Unicode paths, JSON secrets, and short tenant/session IDs
        from veronica.preview_share_contract import sanitize_transcript_text

        dirty = (
            'Tenant t1 session s1 tenant_id=a {"tenant_id":"a","password":12,"pin":1e+23} '
            'token=mytoken1234 password=P@ss!w0rd#99 password=|TestOnly123! password=abc,TestOnly456! '
            'https://s3.example.com/bucket/report.pdf?X-Amz-Signature=deadbeef1234&X-Amz-Credential=AKIA123456 '
            'path /Users/张三/My Secret Docs/机密.env '
            '{"password": "super\\"secret", "token": "abc"} '
            '-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG\n-----END PRIVATE KEY-----'
        )
        clean = sanitize_transcript_text(dirty, redact_tokens=('t1', 's1', 'a'))
        self.assertNotIn('张三', clean)
        self.assertNotIn('My Secret Docs', clean)
        self.assertNotIn('super', clean)
        self.assertNotIn('"abc"', clean)
        self.assertNotIn('"password":12', clean)
        self.assertNotIn('"tenant_id":"a"', clean)
        self.assertNotIn('mytoken1234', clean)
        self.assertNotIn('P@ss!w0rd#99', clean)
        self.assertNotIn('TestOnly123', clean)
        self.assertNotIn('TestOnly456', clean)
        self.assertNotIn('deadbeef1234', clean)
        self.assertNotIn('AKIA123456', clean)
        self.assertNotIn('MIIEvQIBADANBgkqhkiG', clean)
        self.assertNotIn(' t1 ', clean)
        self.assertNotIn(' s1 ', clean)
        self.assertNotIn('tenant_id=a', clean)

        # Transient delivery validator exception fails closed (404) WITHOUT destroying share keys
        s_tr = self.runtime.preview_share_service.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Transient Validator Share',
                'visibility': 'public_link',
                'session_id': self.session_id,
                'items': [{'kind': 'delivery_revision', 'session_id': self.session_id, 'revision_id': 'rev_1'}],
            },
        )
        tok_tr = s_tr['share_token']
        orig_val = self.runtime.preview_service._delivery_validator
        self.runtime.preview_service._delivery_validator = lambda **kw: (_ for _ in ()).throw(RuntimeError('transient-db-busy'))
        try:
            with self.assertRaises(PreviewNotFoundError):
                self.runtime.preview_share_service.get_public_share_view(token=tok_tr)
            # Share must NOT be permanently revoked or key-erased on a transient error
            self.assertFalse(self.runtime.preview_service.keys.is_erased('t1', f"share:{s_tr['share_id']}"))
            tr_sum = self.runtime.preview_share_service.get_share_summary(
                tenant_id='t1', share_id=s_tr['share_id'], principal_id='alice', is_admin=False
            )
            self.assertEqual(tr_sum['state'], 'active')
        finally:
            self.runtime.preview_service._delivery_validator = orig_val
        # Once transient error clears, share remains readable
        self.assertTrue(self.runtime.preview_share_service.get_public_share_view(token=tok_tr)['unlocked'])

        # Missing RBAC policy fails closed on cross-principal share inspect/revoke
        with tempfile.TemporaryDirectory() as no_rbac_tmp:
            rt_no_rbac = MultiTenantPlatformRuntime(data_dir=Path(no_rbac_tmp))
            try:
                rt_no_rbac.preview_service._delivery_resolver = lambda **kw: (
                    {'filename': 'f.txt', 'revision_id': kw['revision_id'], 'content_type': 'text/plain'},
                    b'hello',
                )
                rt_no_rbac.preview_service._delivery_validator = lambda **kw: True
                rt_no_rbac.issue_agent_grant(
                    't1', 'alice', 't1', {'grant_id': 'g-nr', 'principal_id': 'alice', 'allowed_models': ['m'], 'budget_token_limit': 10000}
                )
                rt_no_rbac.create_agent_session('t1', 'alice', 't1', {'session_id': 's-nr', 'grant_id': 'g-nr'})
                pol_nr = TenantPreviewPolicy.default().to_dict()
                pol_nr['allow_external_share'] = True
                pol_nr['allow_public_link_share'] = True
                cur_nr = rt_no_rbac.preview_service.get_preview_policy(tenant_id='t1', principal_id='alice', can_manage=True)
                rt_no_rbac.preview_service.put_preview_policy(
                    tenant_id='t1', principal_id='alice', payload={'expected_version': cur_nr['scope_version'], 'policy': pol_nr}
                )
                sh_nr = rt_no_rbac.preview_share_service.create_share(
                    tenant_id='t1',
                    principal_id='alice',
                    payload={
                        'title': 'Alice Private Share',
                        'visibility': 'tenant_internal',
                        'session_id': 's-nr',
                        'items': [{'kind': 'delivery_revision', 'session_id': 's-nr', 'revision_id': 'r1'}],
                    },
                )
                from veronica.preview_http_router import dispatch_preview_http_request

                r_bob_get = dispatch_preview_http_request(
                    rt_no_rbac,
                    method='GET',
                    path=f"/v1/tenants/t1/preview/shares/{sh_nr['share_id']}",
                    headers={},
                    raw_body=b'',
                    caller_tenant='t1',
                    caller_principal='bob',
                )
                assert r_bob_get is not None
                self.assertEqual(r_bob_get.status_code, 403)
                r_bob_rev = dispatch_preview_http_request(
                    rt_no_rbac,
                    method='POST',
                    path=f"/v1/tenants/t1/preview/shares/{sh_nr['share_id']}/revoke",
                    headers={},
                    raw_body=b'{}',
                    caller_tenant='t1',
                    caller_principal='bob',
                )
                assert r_bob_rev is not None
                self.assertEqual(r_bob_rev.status_code, 403)
            finally:
                rt_no_rbac.close()

        # P1-02: max_views=2 enforces visitor-scoped lease AND grace window even before max_views is reached
        s_mv2 = self.runtime.preview_share_service.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Share MV2',
                'visibility': 'public_link',
                'session_id': self.session_id,
                'items': [{'kind': 'delivery_revision', 'session_id': self.session_id, 'revision_id': 'rev_1'}],
                'max_views': 2,
            },
        )
        tok_mv2 = s_mv2['share_token']
        v_mv2_a = self.runtime.preview_share_service.get_public_share_view(
            token=tok_mv2, visitor_session_id='anon:browser-a'
        )
        item_mv2 = v_mv2_a['items'][0]['item_id']
        # Visitor A can read within lease
        self.assertEqual(
            self.runtime.preview_share_service.get_shared_item_descriptor(
                token=tok_mv2, item_id=item_mv2, visitor_session_id='anon:browser-a'
            )['descriptor_id'],
            self.runtime.preview_share_service.get_shared_item_descriptor(
                token=tok_mv2, item_id=item_mv2, visitor_session_id='anon:browser-a'
            )['descriptor_id'],
        )
        # Visitor B cannot borrow Visitor A's counted-view lease
        with self.assertRaises(PreviewNotFoundError):
            self.runtime.preview_share_service.get_shared_item_descriptor(
                token=tok_mv2, item_id=item_mv2, visitor_session_id='anon:browser-b'
            )
        # Once Visitor A's 300s lease expires, Visitor A cannot bypass view #2 even though view_count=1 < max_views=2
        with self.runtime.preview_share_service._lock:
            with self.runtime.preview_share_service._db:
                self.runtime.preview_share_service._db.execute(
                    'UPDATE preview_share_view_leases SET expires_at = ? WHERE share_id = ?',
                    (time.time() - 10.0, s_mv2['share_id']),
                )
        with self.assertRaises(PreviewNotFoundError):
            self.runtime.preview_share_service.get_shared_item_descriptor(
                token=tok_mv2, item_id=item_mv2, visitor_session_id='anon:browser-a'
            )

        # P1-03: Durable erasure obligation stays cleanup_pending on transient cascade failure
        # AND survives restart (deferred startup replay runs AFTER share-cascade hook is registered!)
        # AND propagates child share cleanup_pending to parent session.
        fail_once = {'armed': True}
        orig_revoke = self.runtime.preview_share_service.revoke_share

        def _flaky_revoke(*args, **kwargs):
            if fail_once['armed']:
                fail_once['armed'] = False
                raise RuntimeError('simulated-transient-db-error')
            return orig_revoke(*args, **kwargs)

        self.runtime.preview_share_service.revoke_share = _flaky_revoke  # type: ignore[method-assign]
        try:
            st_fail = self.runtime.preview_service.erase_session_previews_internal(
                tenant_id='t1', session_id=self.session_id, reason='gdpr-flaky-test'
            )
            self.assertFalse(st_fail['verified_erased'])
            self.assertEqual(st_fail['state'], 'cleanup_pending')
            st_later = self.runtime.preview_service.get_session_erasure_status(
                tenant_id='t1', session_id=self.session_id
            )
            self.assertFalse(st_later['verified_erased'])
            self.assertEqual(st_later['state'], 'cleanup_pending')
        finally:
            self.runtime.preview_share_service.revoke_share = orig_revoke  # type: ignore[method-assign]

        # Simulate process restart on the SAME data_dir -> startup replay MUST execute share cascade hook!
        rt_restarted = MultiTenantPlatformRuntime(
            data_dir=self.data_dir,
            rbac_policy=StaticTenantRbacPolicy({'t1': {'admin': ['tenant_admin'], 'alice': ['agent_operator']}}),
        )
        try:
            st_restarted = rt_restarted.preview_service.get_session_erasure_status(
                tenant_id='t1', session_id=self.session_id
            )
            self.assertTrue(st_restarted['verified_erased'])
            self.assertTrue(rt_restarted.preview_service.keys.is_erased('t1', f"share:{s_mv2['share_id']}"))
            sh_after = rt_restarted.preview_share_service.get_share_summary(
                tenant_id='t1', share_id=s_mv2['share_id'], principal_id='alice', is_admin=True
            )
            self.assertEqual(sh_after['state'], 'cascaded_revoked')
        finally:
            rt_restarted.close()

        # Re-open a fresh session for remaining P1-02/P1-06/P1-07 assertions
        self.runtime.issue_agent_grant(
            't1',
            'admin',
            't1',
            {
                'grant_id': 'g-http-share-2',
                'principal_id': 'alice',
                'allowed_models': ['m'],
                'budget_token_limit': 100000,
            },
        )
        sess2 = self.runtime.create_agent_session(
            caller_tenant_id='t1',
            caller_principal_id='alice',
            target_tenant_id='t1',
            payload={'session_id': 'sess-http-2', 'grant_id': 'g-http-share-2'},
        )
        self.session_id = str(sess2['session_id'])

        # P1-02 & P1-06: max_views=1 cannot be bypassed with ?count_view=0 or direct item access;
        # version_token is scope-bound (sv1:...) and differs across two shares of identical content
        s_a = self.runtime.preview_share_service.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Share A',
                'visibility': 'public_link',
                'session_id': self.session_id,
                'items': [{'kind': 'delivery_revision', 'session_id': self.session_id, 'revision_id': 'rev_1'}],
                'max_views': 1,
                'allow_download': True,
            },
        )
        s_b = self.runtime.preview_share_service.create_share(
            tenant_id='t1',
            principal_id='alice',
            payload={
                'title': 'Share B',
                'visibility': 'public_link',
                'session_id': self.session_id,
                'items': [{'kind': 'delivery_revision', 'session_id': self.session_id, 'revision_id': 'rev_1'}],
            },
        )
        tok_a = s_a['share_token']
        tok_b = s_b['share_token']

        # ?count_view=0 MUST NOT bypass max_views=1 over HTTP
        st_1, _, raw_1 = self._http_call(
            'GET',
            f'/v1/public/shares/{tok_a}?count_view=0',
            extra_headers={'X-Veronica-Share-Access': 'public'},
        )
        self.assertEqual(st_1, 200, raw_1)
        item_a = json.loads(raw_1.decode('utf-8'))['items'][0]['item_id']
        st_2, _, _ = self._http_call(
            'GET',
            f'/v1/public/shares/{tok_a}?count_view=0',
            extra_headers={'X-Veronica-Share-Access': 'public'},
        )
        self.assertEqual(st_2, 404)

        # P1-06: version_token is scope-bound sv1:... and uncorrelatable between Share A and Share B
        v_b = self.runtime.preview_share_service.get_public_share_view(token=tok_b)
        item_b = v_b['items'][0]['item_id']
        desc_a = self.runtime.preview_share_service.get_shared_item_descriptor(token=tok_a, item_id=item_a)
        desc_b = self.runtime.preview_share_service.get_shared_item_descriptor(token=tok_b, item_id=item_b)
        self.assertTrue(desc_a['representation']['version_token'].startswith('sv1:'))
        self.assertNotIn('rev_1', desc_a['representation']['version_token'])
        self.assertNotEqual(desc_a['representation']['version_token'], desc_b['representation']['version_token'])

        # P1-07: Disabling text format allow_preview immediately blocks item descriptor
        pol = TenantPreviewPolicy.default().to_dict()
        pol['allow_external_share'] = True
        pol['allow_public_link_share'] = True
        pol['allow_share_download'] = True
        pol['formats']['text']['allow_preview'] = False
        cur = self.runtime.preview_service.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        self.runtime.preview_service.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur['scope_version'], 'policy': pol, 'reason': 'disable-text'},
        )
        with self.assertRaises(PreviewNotFoundError):
            self.runtime.preview_share_service.get_shared_item_descriptor(token=tok_b, item_id=item_b)
        # Re-enable text preview
        pol['formats']['text']['allow_preview'] = True
        cur2 = self.runtime.preview_service.get_preview_policy(tenant_id='t1', principal_id='admin', can_manage=True)
        self.runtime.preview_service.put_preview_policy(
            tenant_id='t1',
            principal_id='admin',
            payload={'expected_version': cur2['scope_version'], 'policy': pol, 'reason': 'reenable-text'},
        )

        # P1-03: Expired share still gets its independent share:<id> key erased when origin session is erased
        with self.runtime.preview_share_service._lock:
            with self.runtime.preview_share_service._db:
                self.runtime.preview_share_service._db.execute(
                    "UPDATE preview_share_grants SET state = 'expired' WHERE share_id = ?",
                    (s_a['share_id'],),
                )
        self.runtime.preview_service.erase_session_previews_internal(
            tenant_id='t1', session_id=self.session_id, reason='gdpr-full-cascade'
        )
        self.assertTrue(self.runtime.preview_service.keys.is_erased('t1', f"share:{s_a['share_id']}"))
        self.assertTrue(self.runtime.preview_service.keys.is_erased('t1', f"share:{s_b['share_id']}"))

        # P1-01: Real runtime tenant suspension blocks live share access (using real _is_tenant_active)
        cp = self.runtime._get_control_plane_store(create=True)
        assert cp is not None
        cp.create_tenant(
            tenant_id='t1',
            display_name='Tenant 1',
            actor='platform-admin',
            request_digest='d' * 64,
        )
        self.assertTrue(self.runtime.preview_share_service._tenant_active_checker('t1'))
        cp.transition_tenant(
            tenant_id='t1',
            expected_version=1,
            target_state='suspended',
            actor='platform-admin',
            reason='compliance-hold',
            request_digest='e' * 64,
        )
        self.assertFalse(self.runtime.preview_share_service._tenant_active_checker('t1'))


if __name__ == '__main__':
    unittest.main()
