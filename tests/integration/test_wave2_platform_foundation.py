"""Comprehensive integration & security test suite for Wave 2 Platform Extension Foundation.

Covers:
  - CAP-03: Session structured documents CAS, idempotency, If-Match, strict JSON, concurrency,
            server-side Action/HITL protocol, SoD + minimal approval-view, turn approval closure,
            and BP03R2 erasure barrier.
  - CAP-14: Governed multi-artifact ZIP bundle (zip-slip protection, sanitized manifest, active-branch
            verification) & isolated `public_handoff` external media handoff (default-closed outbound
            policy, watermark block, PNG/JPEG gate, parent-bound prepare/fetch/egress budgets,
            single-range 206/416, HEAD non-debit, revocation, live policy revocation, BP03R2 erasure).
  - CAP-08: Opt-in external governed skill catalog (`VERONICA_EXTRA_SKILLS_DIR` + mandatory digest
            trust anchor, anti-symlink O_NOFOLLOW, anti-shadowing `ext.<ns>.<name>`, default-deny
            entitlements, B07/B14 catalog_source+catalog_digest evidence binding, revocation across
            discover/package/validate_set, strict closed output set).
  - Transport & OpenAPI parity: ASGI 3.0 + stdlib HTTP + Sig v2 + OpenAPI 3.1.0 contract.
"""

from __future__ import annotations

from dataclasses import replace
import base64
import concurrent.futures
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import shlex
import sqlite3
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile
import zlib

from veronica import external_skills, skills
from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.llm_provider_boundary import DeterministicStubLlmAdapter, LlmToolCall
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.sandbox_boundary import ShellEchoSandboxAdapter
from veronica.adapters.sandbox_file_worker import operate
from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
from veronica.adapters.media_handoff_store import PostgresMediaHandoffStore, SqliteMediaHandoffStore, _pg_lock_key as _mh_pg_lock_key
from veronica.adapters.session_action_store import PostgresSessionActionStore, SqliteSessionActionStore, _pg_lock_key as _sa_pg_lock_key
from veronica.sandbox_maintenance import SandboxMaintenanceCoordinator
from veronica.artifact_acceptance import AcceptanceRules
from veronica.artifact_delivery import ArtifactDelivery
from veronica.capability_policy import TenantCapabilityEntitlement
from veronica.interservice_auth import InterserviceAuthVerifier, sign_interservice_headers
from veronica.openapi_schema import build_openapi_schema
from veronica.preview_contract import FormatPolicyRule, TenantPreviewPolicy, WatermarkPolicyConfig
from veronica.session_actions import SessionErasureReport, compute_canonical_digest
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    _VeronicaThreadingHTTPServer,
    _make_multitenant_handler,
)


SECRET = 'wave2-test-hmac-secret-at-least-32-bytes-long!'
TENANT = 'tenant-wave2'
USER_A = 'alice'
USER_B = 'bob'
APPROVER = 'carol-approver'

def _build_valid_png() -> bytes:
    def _chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)

    # 512x1 RGB PNG compressed at level 0 (~1.6 KiB) so real `max_file_bytes=1024` policy tightening triggers cleanly
    ihdr = struct.pack('>IIBBBBB', 512, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b'\x00' + (b'\xff\x00\x80' * 512), level=0)
    return b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr) + _chunk(b'IDAT', idat) + _chunk(b'IEND', b'')


MINIMAL_PNG = _build_valid_png()


def _sign_v2(
    method: str,
    path: str,
    body: bytes = b'',
    *,
    tenant: str | None = TENANT,
    principal: str | None = USER_A,
    extra: dict[str, str] | None = None,
) -> tuple[tuple[str, str], ...]:
    bound: dict[str, str] = {}
    if tenant is not None and principal is not None:
        bound['X-Veronica-Tenant-Id'] = tenant
        bound['X-Veronica-Principal-Id'] = principal
    if extra:
        bound.update(extra)
    signed = sign_interservice_headers(
        SECRET,
        method.upper(),
        path,
        body,
        extra_headers=bound,
        sig_version=2,
    )
    if body:
        signed['Content-Type'] = 'application/json; charset=utf-8'
    return tuple(signed.items())


def _make_runtime(
    tmpdir: Path,
    *,
    rbac_policy: StaticTenantRbacPolicy | None = None,
    enforce_capability_entitlements: bool = False,
    grant_creator: str = USER_A,
    llm_provider: object | None = None,
    sandbox_provider: object | None = None,
) -> tuple[MultiTenantPlatformRuntime, MultiTenantAsgiAdapter, str]:
    rt = MultiTenantPlatformRuntime(
        tmpdir / 'runtime_data',
        llm_provider=llm_provider if llm_provider is not None else DeterministicStubLlmAdapter(),
        sandbox_provider=sandbox_provider,
        rbac_policy=rbac_policy,
        enforce_capability_entitlements=enforce_capability_entitlements,
    )
    verifier = HmacSignatureAdapter(InterserviceAuthVerifier(SECRET, nonce_store=InMemoryNonceStore()))
    asgi = MultiTenantAsgiAdapter(rt, signature_verifier=verifier)
    grant_path = f'/v1/tenants/{TENANT}/agent/grants'
    grant_body = json.dumps({
        'grant_id': 'grant-w2',
        'principal_id': USER_A,
        'allowed_models': ['gpt-test'],
        'budget_token_limit': 50000,
    }).encode('utf-8')
    g_res = asgi.handle_request(
        HttpAdapterRequest('POST', grant_path, _sign_v2('POST', grant_path, grant_body, principal=grant_creator), grant_body)
    )
    assert g_res.status_code == 200, g_res.body
    sess_path = f'/v1/tenants/{TENANT}/agent/sessions'
    sess_body = json.dumps({'session_id': 'sess-w2', 'grant_id': 'grant-w2'}).encode('utf-8')
    s_res = asgi.handle_request(
        HttpAdapterRequest('POST', sess_path, _sign_v2('POST', sess_path, sess_body, principal=USER_A), sess_body)
    )
    assert s_res.status_code == 200, s_res.body
    return rt, asgi, json.loads(s_res.body)['session_id']


class _PublishArtifactsLlm:
    def __init__(self, file_names: list[str]) -> None:
        self._file_names = list(file_names)

    def complete(self, request):
        response = DeterministicStubLlmAdapter().complete(replace(request, tools=()))
        if request.messages[-1].role != 'user':
            return replace(response, content='Delivered')
        files = [{'path': f'/mnt/user-data/outputs/{n}'} for n in self._file_names]
        tc = LlmToolCall(call_id='pub-call-1', name='present_files', arguments_json=json.dumps({'files': files}))
        return replace(response, finish_reason='tool_calls', content='', tool_calls=(tc,))


def _make_runtime_with_published_artifacts(
    tmpdir: Path,
    files: dict[str, bytes],
) -> tuple[MultiTenantPlatformRuntime, MultiTenantAsgiAdapter, str, list[dict]]:
    """Publish real verified artifacts via genuine `present_files` turn + `ArtifactDelivery`."""
    sandbox_dir = tmpdir / 'sandbox'
    out_dir = sandbox_dir / 'outputs'
    out_dir.mkdir(parents=True, exist_ok=True)
    for fname, content in files.items():
        (out_dir / fname).write_bytes(content)

    sb = ShellEchoSandboxAdapter('http://127.0.0.1:1')

    def _exec(ws, command, **kwargs):
        tokens = shlex.split(command)
        req = json.loads(base64.b64decode(tokens[-1]))
        return {'result': {'exit_code': 0, 'stdout': json.dumps(operate(req, sandbox_dir))}}

    sb.exec_in_workspace = _exec  # type: ignore[method-assign]
    rt, asgi, sid = _make_runtime(
        tmpdir,
        llm_provider=_PublishArtifactsLlm(list(files.keys())),
        sandbox_provider=sb,
    )
    turn_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/turns'
    turn_body = json.dumps({
        'model': 'gpt-test',
        'message': 'Publish deliverables',
        'work_order_id': 'wo-wave2-pub',
        'enable_sandbox_tools': True,
    }).encode('utf-8')
    t_res = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, turn_body), turn_body))
    assert t_res.status_code == 200, t_res.body
    art_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/artifacts'
    a_res = asgi.handle_request(HttpAdapterRequest('GET', art_path, _sign_v2('GET', art_path)))
    assert a_res.status_code == 200, a_res.body
    arts = json.loads(a_res.body)['artifacts']
    by_name = {a['filename']: a for a in arts}
    ordered = [by_name[name] for name in files.keys()]
    return rt, asgi, sid, ordered


class TestWave2PlatformFoundation(unittest.TestCase):
    # ── CAP-03: Structured Documents + Action/HITL Protocol ────────────────

    def test_cap03_documents_cas_idempotency_if_match_strict_json_and_concurrency(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt, asgi, sid = _make_runtime(Path(td))
            try:
                doc_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/documents/deck.outline'

                # 1. Strict JSON rejections: duplicate key, NaN, bool revision, invalid doc_id
                dup_raw = b'{"document_type":"outline","expected_revision":0,"expected_revision":0,"idempotency_key":"idem-dup-0001","payload":{}}'
                r_dup = asgi.handle_request(HttpAdapterRequest('PUT', doc_path, _sign_v2('PUT', doc_path, dup_raw), dup_raw))
                self.assertEqual(r_dup.status_code, 400)
                self.assertEqual(json.loads(r_dup.body)['error'], 'json-duplicate-key-rejected')

                nan_raw = b'{"document_type":"outline","expected_revision":0,"idempotency_key":"idem-nan-0001","payload":{"x":NaN}}'
                r_nan = asgi.handle_request(HttpAdapterRequest('PUT', doc_path, _sign_v2('PUT', doc_path, nan_raw), nan_raw))
                self.assertEqual(r_nan.status_code, 400)

                bool_raw = json.dumps({
                    'document_type': 'outline',
                    'expected_revision': True,
                    'idempotency_key': 'idem-bool-0001',
                    'payload': {'a': 1},
                }).encode()
                r_bool = asgi.handle_request(HttpAdapterRequest('PUT', doc_path, _sign_v2('PUT', doc_path, bool_raw), bool_raw))
                self.assertEqual(r_bool.status_code, 400)

                bad_id_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/documents/bad:colon'
                r_bad_id = asgi.handle_request(HttpAdapterRequest('GET', bad_id_path, _sign_v2('GET', bad_id_path)))
                self.assertEqual(r_bad_id.status_code, 400)

                # 2. Header vs body idempotency key mismatch rejected
                create_body = json.dumps({
                    'document_type': 'outline',
                    'expected_revision': 0,
                    'idempotency_key': 'idem-create-0001',
                    'payload': {'slides': [{'id': 's1', 'title': 'Intro'}]},
                }).encode()
                r_mm = asgi.handle_request(HttpAdapterRequest(
                    'PUT',
                    doc_path,
                    _sign_v2('PUT', doc_path, create_body, extra={'X-Veronica-Idempotency-Key': 'idem-other-9999'}),
                    create_body,
                ))
                self.assertEqual(r_mm.status_code, 400)
                self.assertEqual(json.loads(r_mm.body)['error'], 'idempotency-key-header-body-mismatch')

                # 3. Create revision 0 -> 1 with strong If-Match: "0"
                r1 = asgi.handle_request(HttpAdapterRequest(
                    'PUT',
                    doc_path,
                    _sign_v2('PUT', doc_path, create_body, extra={'X-Veronica-Idempotency-Key': 'idem-create-0001', 'If-Match': '"0"'}),
                    create_body,
                ))
                self.assertEqual(r1.status_code, 200, r1.body)
                d1 = json.loads(r1.body)
                self.assertEqual(d1['revision'], 1)
                self.assertEqual(d1['etag'], '"1"')
                self.assertFalse(d1['idempotent_replay'])

                # 4. Exact idempotent replay returns 200 without incrementing revision (even with original If-Match: "0")
                r1_rep = asgi.handle_request(HttpAdapterRequest(
                    'PUT',
                    doc_path,
                    _sign_v2('PUT', doc_path, create_body, extra={'X-Veronica-Idempotency-Key': 'idem-create-0001', 'If-Match': '"0"'}),
                    create_body,
                ))
                self.assertEqual(r1_rep.status_code, 200)
                self.assertEqual(json.loads(r1_rep.body)['revision'], 1)
                self.assertTrue(json.loads(r1_rep.body)['idempotent_replay'])

                # 5. Reusing idempotency key with modified payload -> 409
                mutated_body = json.dumps({
                    'document_type': 'outline',
                    'expected_revision': 0,
                    'idempotency_key': 'idem-create-0001',
                    'payload': {'slides': [{'id': 's1', 'title': 'Tampered'}]},
                }).encode()
                r_idem_cf = asgi.handle_request(HttpAdapterRequest(
                    'PUT', doc_path, _sign_v2('PUT', doc_path, mutated_body), mutated_body
                ))
                self.assertEqual(r_idem_cf.status_code, 409)
                self.assertEqual(json.loads(r_idem_cf.body)['error'], 'idempotency-key-payload-mismatch')

                # 6. Weak/wildcard If-Match -> 400; stale If-Match -> 412; stale expected_revision -> 409
                upd_body = json.dumps({
                    'document_type': 'outline',
                    'expected_revision': 1,
                    'idempotency_key': 'idem-upd-0001',
                    'payload': {'slides': [{'id': 's1', 'title': 'V2'}]},
                }).encode()
                r_weak = asgi.handle_request(HttpAdapterRequest(
                    'PUT', doc_path, _sign_v2('PUT', doc_path, upd_body, extra={'If-Match': 'W/"1"'}), upd_body
                ))
                self.assertEqual(r_weak.status_code, 400)

                r_412 = asgi.handle_request(HttpAdapterRequest(
                    'PUT', doc_path, _sign_v2('PUT', doc_path, upd_body, extra={'If-Match': '"99"'}), upd_body
                ))
                self.assertEqual(r_412.status_code, 412)

                stale_body = json.dumps({
                    'document_type': 'outline',
                    'expected_revision': 0,
                    'idempotency_key': 'idem-stale-0001',
                    'payload': {'slides': []},
                }).encode()
                r_409 = asgi.handle_request(HttpAdapterRequest(
                    'PUT', doc_path, _sign_v2('PUT', doc_path, stale_body), stale_body
                ))
                self.assertEqual(r_409.status_code, 409)
                self.assertEqual(json.loads(r_409.body)['current_revision'], 1)

                # 7. Cross-principal isolation: USER_B denied
                r_bob = asgi.handle_request(HttpAdapterRequest(
                    'GET', doc_path, _sign_v2('GET', doc_path, principal=USER_B)
                ))
                self.assertEqual(r_bob.status_code, 403)

                # 8. Concurrent first-create race on a brand new doc: exactly 1 succeeds, 1 gets 409
                race_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/documents/race-doc'
                barrier = threading.Barrier(2)

                def _race_put(idx: int) -> int:
                    body = json.dumps({
                        'document_type': 'board',
                        'expected_revision': 0,
                        'idempotency_key': f'idem-race-key-{idx:04d}',
                        'payload': {'winner': idx},
                    }).encode()
                    barrier.wait()
                    res = asgi.handle_request(HttpAdapterRequest('PUT', race_path, _sign_v2('PUT', race_path, body), body))
                    return res.status_code

                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
                    statuses = sorted(ex.map(_race_put, (1, 2)))
                self.assertEqual(statuses, [200, 409])
            finally:
                rt.close()

    def test_cap03_actions_sod_approval_token_turn_binding_and_bp03r2_erasure(self) -> None:
        rbac = StaticTenantRbacPolicy(
            {
                TENANT: {
                    USER_A: ('agent_operator',),
                    APPROVER: ('tenant_admin',),
                    USER_B: ('auditor',),
                }
            }
        )
        with tempfile.TemporaryDirectory() as td:
            rt, asgi, sid = _make_runtime(Path(td), rbac_policy=rbac, grant_creator=APPROVER)
            try:
                # Seed a document at revision 1
                doc_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/documents/plan-doc'
                doc_body = json.dumps({
                    'document_type': 'plan',
                    'expected_revision': 0,
                    'idempotency_key': 'idem-plan-0001',
                    'payload': {'title': 'Launch'},
                }).encode()
                r_doc = asgi.handle_request(HttpAdapterRequest('PUT', doc_path, _sign_v2('PUT', doc_path, doc_body), doc_body))
                self.assertEqual(r_doc.status_code, 200)

                # Create sensitive SoD action (client tries requires_approval=False; server elevates to True!)
                act_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/actions'
                act_body = json.dumps({
                    'action_type': 'publish.external',
                    'idempotency_key': 'idem-act-sod-0001',
                    'doc_id': 'plan-doc',
                    'expected_revision': 1,
                    'requires_approval': False,
                    'enforce_sod': True,
                    'payload': {'secret_note': 'do-not-expose-in-approval-view'},
                }).encode()
                r_act = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, act_body), act_body))
                self.assertEqual(r_act.status_code, 201, r_act.body)
                act = json.loads(r_act.body)
                self.assertTrue(act['requires_approval'])
                self.assertTrue(act['enforce_sod'])
                self.assertEqual(act['status'], 'awaiting_approval')
                aid = act['action_id']

                # Minimal approval-view: approver can view redacted summary without raw payload; viewer USER_B denied
                av_path = f'{act_path}/{aid}/approval-view'
                r_av_ok = asgi.handle_request(HttpAdapterRequest('GET', av_path, _sign_v2('GET', av_path, principal=APPROVER)))
                self.assertEqual(r_av_ok.status_code, 200)
                av_data = json.loads(r_av_ok.body)
                self.assertNotIn('payload', av_data)
                self.assertIn('payload_digest', av_data)

                r_av_deny = asgi.handle_request(HttpAdapterRequest('GET', av_path, _sign_v2('GET', av_path, principal=USER_B)))
                self.assertEqual(r_av_deny.status_code, 403)

                # SoD violation: requester USER_A cannot approve own SoD action
                app_path = f'{act_path}/{aid}/approve'
                r_self_app = asgi.handle_request(HttpAdapterRequest('POST', app_path, _sign_v2('POST', app_path, b'{}'), b'{}'))
                self.assertEqual(r_self_app.status_code, 403)

                # Distinct approver approves -> mints one-time approval_token
                r_app = asgi.handle_request(HttpAdapterRequest(
                    'POST', app_path, _sign_v2('POST', app_path, b'{"reason":"verified"}', principal=APPROVER), b'{"reason":"verified"}'
                ))
                self.assertEqual(r_app.status_code, 200, r_app.body)
                approved = json.loads(r_app.body)
                token = approved['approval_token']
                self.assertTrue(token.startswith('vact_'))
                self.assertNotIn('payload', approved)

                # Verify raw approval_token is NEVER stored in SQLite
                conn = sqlite3.connect(str(Path(td) / 'runtime_data' / 'session_actions.sqlite'))
                try:
                    raw_dump = ' '.join(str(row) for row in conn.execute('SELECT * FROM session_actions').fetchall())
                    self.assertNotIn(token, raw_dump)
                    self.assertIn(hashlib.sha256(token.encode()).hexdigest(), raw_dump)
                finally:
                    conn.close()

                # Wrong token rejected 403
                con_path = f'{act_path}/{aid}/consume'
                bad_tok = json.dumps({'approval_token': 'vact_' + 'a' * 40}).encode()
                r_bad_tok = asgi.handle_request(HttpAdapterRequest('POST', con_path, _sign_v2('POST', con_path, bad_tok), bad_tok))
                self.assertEqual(r_bad_tok.status_code, 403)

                # Using an action approved for `publish.external` on POST /turns FAILS CLOSED (P0-02)!
                turn_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/turns'
                wrong_turn_body = json.dumps({
                    'model': 'gpt-test',
                    'work_order_id': 'wo-wave2-turn',
                    'message': 'Proceed with approved action',
                    'action_approval': {'action_id': aid, 'approval_token': token},
                }).encode()
                r_wrong_type = asgi.handle_request(
                    HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, wrong_turn_body), wrong_turn_body)
                )
                self.assertEqual(r_wrong_type.status_code, 409)
                self.assertEqual(json.loads(r_wrong_type.body)['error'], 'action-type-mismatch')

                # Now create & approve an action strictly bound to `turn.execute`, `target_id=sid` & exact canonical payload!
                # Also verify server forces `requires_approval=True` on `turn.execute` even if caller sends False (P0-A)!
                turn_msg = 'Proceed with bound turn action'
                turn_payload = {
                    'model': 'gpt-test',
                    'work_order_id': 'wo-wave2-turn',
                    'message_sha256': hashlib.sha256(turn_msg.encode('utf-8')).hexdigest(),
                    'allowed_tools': [],
                }
                t_act_body = json.dumps({
                    'action_type': 'turn.execute',
                    'target_id': sid,
                    'idempotency_key': 'idem-turn-bind-0001',
                    'requires_approval': False,
                    'payload': turn_payload,
                }).encode()
                r_ta = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, t_act_body), t_act_body))
                self.assertEqual(r_ta.status_code, 201, r_ta.body)
                ta_created = json.loads(r_ta.body)
                self.assertTrue(ta_created['requires_approval'])
                self.assertEqual(ta_created['status'], 'awaiting_approval')
                t_aid = ta_created['action_id']
                r_ta_app = asgi.handle_request(
                    HttpAdapterRequest('POST', f'{act_path}/{t_aid}/approve', _sign_v2('POST', f'{act_path}/{t_aid}/approve', b'{}'), b'{}')
                )
                self.assertEqual(r_ta_app.status_code, 200)
                t_tok = json.loads(r_ta_app.body)['approval_token']

                # Missing `target_id` (None) MUST be rejected with 409 action-target-mismatch (P0-A)!
                no_target_act = json.dumps({
                    'action_type': 'turn.execute',
                    'idempotency_key': 'idem-turn-no-target-01',
                    'payload': turn_payload,
                }).encode()
                r_nt = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, no_target_act), no_target_act))
                self.assertEqual(r_nt.status_code, 201)
                nt_aid = json.loads(r_nt.body)['action_id']
                nt_tok = json.loads(
                    asgi.handle_request(
                        HttpAdapterRequest('POST', f'{act_path}/{nt_aid}/approve', _sign_v2('POST', f'{act_path}/{nt_aid}/approve', b'{}'), b'{}')
                    ).body
                )['approval_token']
                nt_turn = json.dumps({
                    'model': 'gpt-test',
                    'work_order_id': 'wo-wave2-turn',
                    'message': turn_msg,
                    'action_approval': {'action_id': nt_aid, 'approval_token': nt_tok},
                }).encode()
                r_nt_res = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, nt_turn), nt_turn))
                self.assertEqual(r_nt_res.status_code, 409)
                self.assertEqual(json.loads(r_nt_res.body)['error'], 'action-target-mismatch')

                # Tampered message fails payload-digest binding WITHOUT consuming the approval (P0-02 + P1-01)
                tampered_turn = json.dumps({
                    'model': 'gpt-test',
                    'work_order_id': 'wo-wave2-turn',
                    'message': 'DIFFERENT MESSAGE',
                    'action_approval': {'action_id': t_aid, 'approval_token': t_tok},
                }).encode()
                r_tamp = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, tampered_turn), tampered_turn))
                self.assertEqual(r_tamp.status_code, 409)
                self.assertEqual(json.loads(r_tamp.body)['error'], 'action-payload-digest-mismatch')

                # Failing pre-check (invalid max_steps=99 -> 400) AND mismatched model (409)
                # MUST NOT consume the approval (P1-01)
                bad_steps_turn = json.dumps({
                    'model': 'gpt-test',
                    'work_order_id': 'wo-wave2-turn',
                    'message': turn_msg,
                    'max_steps': 99,
                    'action_approval': {'action_id': t_aid, 'approval_token': t_tok},
                }).encode()
                r_bs = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, bad_steps_turn), bad_steps_turn))
                self.assertEqual(r_bs.status_code, 400)

                bad_model_turn = json.dumps({
                    'model': 'ungranted-model',
                    'work_order_id': 'wo-wave2-turn',
                    'message': turn_msg,
                    'action_approval': {'action_id': t_aid, 'approval_token': t_tok},
                }).encode()
                r_bm = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, bad_model_turn), bad_model_turn))
                self.assertEqual(r_bm.status_code, 409)
                self.assertEqual(json.loads(r_bm.body)['error'], 'action-payload-digest-mismatch')

                # Exact matching Turn execution consumes approval_token atomically!
                turn_body = json.dumps({
                    'model': 'gpt-test',
                    'work_order_id': 'wo-wave2-turn',
                    'message': turn_msg,
                    'action_approval': {'action_id': t_aid, 'approval_token': t_tok},
                }).encode()
                r_turn = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, turn_body), turn_body))
                self.assertEqual(r_turn.status_code, 200, r_turn.body)

                # Replay with same token fails closed 409 action-already-consumed BEFORE running turn!
                r_turn_rep = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, turn_body), turn_body))
                self.assertEqual(r_turn_rep.status_code, 409)
                self.assertEqual(json.loads(r_turn_rep.body)['error'], 'action-already-consumed')

                # Server-enforced mandatory turn approval gating (`VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS=*`)
                # + strict target_id mismatch rejection!
                with patch.dict(os.environ, {'VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS': '*'}):
                    no_app_turn = json.dumps({
                        'model': 'gpt-test',
                        'work_order_id': 'wo-wave2-turn-req',
                        'message': 'Must require approval',
                    }).encode()
                    r_req_403 = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, no_app_turn), no_app_turn))
                    self.assertEqual(r_req_403.status_code, 403)
                    self.assertEqual(json.loads(r_req_403.body)['error'], 'action-approval-required')

                    # Action with mismatched target_id is rejected 409 action-target-mismatch
                    wrong_target_act = json.dumps({
                        'action_type': 'turn.execute',
                        'target_id': 'other-session-target',
                        'idempotency_key': 'idem-turn-wrong-target-01',
                        'requires_approval': True,
                        'payload': {
                            'model': 'gpt-test',
                            'work_order_id': 'wo-wave2-turn-req',
                            'message_sha256': hashlib.sha256(b'Must require approval').hexdigest(),
                            'allowed_tools': [],
                        },
                    }).encode()
                    r_wt = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, wrong_target_act), wrong_target_act))
                    self.assertEqual(r_wt.status_code, 201)
                    wt_aid = json.loads(r_wt.body)['action_id']
                    r_wt_app = asgi.handle_request(
                        HttpAdapterRequest('POST', f'{act_path}/{wt_aid}/approve', _sign_v2('POST', f'{act_path}/{wt_aid}/approve', b'{}'), b'{}')
                    )
                    wt_tok = json.loads(r_wt_app.body)['approval_token']
                    wt_turn = json.dumps({
                        'model': 'gpt-test',
                        'work_order_id': 'wo-wave2-turn-req',
                        'message': 'Must require approval',
                        'action_approval': {'action_id': wt_aid, 'approval_token': wt_tok},
                    }).encode()
                    r_wt_res = asgi.handle_request(HttpAdapterRequest('POST', turn_path, _sign_v2('POST', turn_path, wt_turn), wt_turn))
                    self.assertEqual(r_wt_res.status_code, 409)
                    self.assertEqual(json.loads(r_wt_res.body)['error'], 'action-target-mismatch')

                    # Streaming entrypoint (`open_agent_session_turn_stream`) ALSO enforces mandatory approval,
                    # AND early cancellation BEFORE loop transitions consumed action to `execution_failed` (P0-A + P1-1)!
                    with self.assertRaisesRegex(PermissionError, 'action-approval-required'):
                        _, gen = rt.open_agent_session_turn_stream(
                            TENANT, USER_A, TENANT, sid,
                            {'model': 'gpt-test', 'work_order_id': 'wo-wave2-stream', 'message': 'Stream msg'},
                        )
                        list(gen)

                    st_act_body = json.dumps({
                        'action_type': 'turn.execute',
                        'target_id': sid,
                        'idempotency_key': 'idem-stream-cancel-01',
                        'payload': {
                            'model': 'gpt-test',
                            'work_order_id': 'wo-wave2-stream',
                            'message_sha256': hashlib.sha256(b'Stream msg').hexdigest(),
                            'allowed_tools': [],
                        },
                    }).encode()
                    r_sa = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, st_act_body), st_act_body))
                    self.assertEqual(r_sa.status_code, 201)
                    sa_aid = json.loads(r_sa.body)['action_id']
                    sa_tok = json.loads(
                        asgi.handle_request(
                            HttpAdapterRequest('POST', f'{act_path}/{sa_aid}/approve', _sign_v2('POST', f'{act_path}/{sa_aid}/approve', b'{}'), b'{}')
                        ).body
                    )['approval_token']
                    cancel_ev = threading.Event()
                    cancel_ev.set()
                    first_frame, s_gen = rt.open_agent_session_turn_stream(
                        TENANT, USER_A, TENANT, sid,
                        {
                            'model': 'gpt-test',
                            'work_order_id': 'wo-wave2-stream',
                            'message': 'Stream msg',
                            'action_approval': {'action_id': sa_aid, 'approval_token': sa_tok},
                        },
                        cancel_event=cancel_ev,
                    )
                    frames = [first_frame, *list(s_gen)]
                    self.assertTrue(any(b'cancelled' in f for f in frames))
                    sa_after = rt.session_action_store.get_action(tenant_id=TENANT, session_id=sid, action_id=sa_aid)
                    self.assertIsNotNone(sa_after)
                    assert sa_after is not None
                    self.assertEqual(sa_after.status, 'execution_failed')
                    self.assertEqual(sa_after.terminal_reason, 'stream-turn-cancelled')

                    # Verify non-sensitive auto-approved action CANNOT satisfy `require_explicit_approval=True`!
                    auto_act_body = json.dumps({
                        'action_type': 'ui.note',
                        'target_id': sid,
                        'idempotency_key': 'idem-auto-no-bypass-01',
                        'requires_approval': False,
                        'payload': {'k': 1},
                    }).encode()
                    r_auto = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, auto_act_body), auto_act_body))
                    self.assertEqual(r_auto.status_code, 201)
                    auto_rec = json.loads(r_auto.body)
                    self.assertEqual(auto_rec['status'], 'approved')
                    with self.assertRaisesRegex(PermissionError, 'action-approval-required'):
                        rt.session_action_store.consume_action(
                            tenant_id=TENANT,
                            owner_principal_id=USER_A,
                            session_id=sid,
                            action_id=auto_rec['action_id'],
                            approval_token=None,
                            live_app_id=None,
                            live_branch_leaf_id=None,
                            expected_action_type='ui.note',
                            expected_target_id=sid,
                            require_explicit_approval=True,
                        )

                # Expired action: cancel MUST commit `status='expired'` (NOT roll back!) and return 409 (P1-4)
                exp_act_body = json.dumps({
                    'action_type': 'publish.expiring',
                    'idempotency_key': 'idem-exp-commit-0001',
                    'ttl_seconds': 30,
                    'payload': {'v': 1},
                }).encode()
                r_exp = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, exp_act_body), exp_act_body))
                self.assertEqual(r_exp.status_code, 201)
                exp_aid = json.loads(r_exp.body)['action_id']
                # Force expiry timestamp into the past in SQLite
                with rt.session_action_store._write_tx():  # type: ignore[attr-defined]
                    rt.session_action_store._conn.execute(  # type: ignore[attr-defined]
                        'UPDATE session_actions SET expires_at = 1 WHERE action_id = ?',
                        (exp_aid,),
                    )
                r_cancel_exp = asgi.handle_request(
                    HttpAdapterRequest('POST', f'{act_path}/{exp_aid}/cancel', _sign_v2('POST', f'{act_path}/{exp_aid}/cancel', b'{}'), b'{}')
                )
                self.assertEqual(r_cancel_exp.status_code, 409)
                self.assertEqual(json.loads(r_cancel_exp.body)['error'], 'action-expired')
                persisted_row = rt.session_action_store._conn.execute(  # type: ignore[attr-defined]
                    'SELECT status FROM session_actions WHERE action_id = ?', (exp_aid,)
                ).fetchone()
                self.assertEqual(str(persisted_row['status']), 'expired')

                # Doc revision drift blocks consume
                act2_body = json.dumps({
                    'action_type': 'sensitive.sync',
                    'idempotency_key': 'idem-act-drift-0001',
                    'doc_id': 'plan-doc',
                    'expected_revision': 1,
                    'payload': {'k': 1},
                }).encode()
                r_a2 = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, act2_body), act2_body))
                self.assertEqual(r_a2.status_code, 201)
                aid2 = json.loads(r_a2.body)['action_id']
                r_a2_app = asgi.handle_request(HttpAdapterRequest(
                    'POST', f'{act_path}/{aid2}/approve', _sign_v2('POST', f'{act_path}/{aid2}/approve', b'{}'), b'{}'
                ))
                tok2 = json.loads(r_a2_app.body)['approval_token']
                # Mutate doc to revision 2
                doc_v2 = json.dumps({
                    'document_type': 'plan',
                    'expected_revision': 1,
                    'idempotency_key': 'idem-plan-0002',
                    'payload': {'title': 'Mutated'},
                }).encode()
                self.assertEqual(
                    asgi.handle_request(HttpAdapterRequest('PUT', doc_path, _sign_v2('PUT', doc_path, doc_v2), doc_v2)).status_code,
                    200,
                )
                con2_body = json.dumps({'approval_token': tok2}).encode()
                r_drift = asgi.handle_request(HttpAdapterRequest(
                    'POST', f'{act_path}/{aid2}/consume', _sign_v2('POST', f'{act_path}/{aid2}/consume', con2_body), con2_body
                ))
                self.assertEqual(r_drift.status_code, 409)
                self.assertEqual(json.loads(r_drift.body)['error'], 'action-document-revision-drift')

                # BP03R2 Erasure Cascade + write-back barrier
                del_res = rt.delete_agent_session(TENANT, USER_A, TENANT, sid, {'reason': 'bp03r2-test'})
                self.assertTrue(del_res['wave2_erasure']['barriers_written'])
                self.assertTrue(del_res['wave2_erasure']['physical_cleanup_complete'])
                self.assertGreaterEqual(del_res['wave2_erasure']['session_actions']['purged_documents'], 1)

                r_after_erase = asgi.handle_request(HttpAdapterRequest('PUT', doc_path, _sign_v2('PUT', doc_path, doc_v2), doc_v2))
                self.assertEqual(r_after_erase.status_code, 410)
            finally:
                rt.close()

    def test_cap03_sod_fail_closed_when_rbac_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt, asgi, sid = _make_runtime(Path(td), rbac_policy=None)
            try:
                act_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/actions'
                body = json.dumps({
                    'action_type': 'publish.item',
                    'idempotency_key': 'idem-nosod-rbac-0001',
                    'enforce_sod': True,
                    'payload': {},
                }).encode()
                r = asgi.handle_request(HttpAdapterRequest('POST', act_path, _sign_v2('POST', act_path, body), body))
                self.assertEqual(r.status_code, 201)
                aid = json.loads(r.body)['action_id']
                # Even another principal CANNOT approve SoD when RBAC is disabled!
                r_app = asgi.handle_request(HttpAdapterRequest(
                    'POST', f'{act_path}/{aid}/approve', _sign_v2('POST', f'{act_path}/{aid}/approve', b'{}', principal=APPROVER), b'{}'
                ))
                self.assertEqual(r_app.status_code, 403)
                self.assertEqual(json.loads(r_app.body)['error'], 'action-sod-rbac-required')
            finally:
                rt.close()

    # ── CAP-14: Governed ZIP Bundle & Isolated Public Media Handoff ────────

    def test_cap14_zip_bundle_and_public_handoff_governance_budgets_range_and_erasure(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            rt, asgi, sid, published = _make_runtime_with_published_artifacts(
                Path(td),
                {
                    '01_cover.png': MINIMAL_PNG,
                    'notes.txt': b'Hello Wave 2 Bundle',
                },
            )
            try:
                png_rev = published[0]['revision_id']
                txt_rev = published[1]['revision_id']

                # 1. Governed ZIP bundle over ASGI (incl. multi-extension Windows reserved device name P2-01)
                zip_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/artifacts/bundle.zip'
                zip_req = json.dumps({
                    'revision_ids': [png_rev, txt_rev],
                    'bundle_name': 'release-pack',
                    'companion_text': 'Caption text here',
                    'companion_filename': '../../CON.notes.txt',
                    'include_manifest': True,
                }).encode()
                r_zip = asgi.handle_request(HttpAdapterRequest('POST', zip_path, _sign_v2('POST', zip_path, zip_req), zip_req))
                self.assertEqual(r_zip.status_code, 200, r_zip.body)
                hdrs = dict((k.lower(), v) for k, v in r_zip.headers)
                self.assertEqual(hdrs['content-type'], 'application/zip')
                self.assertTrue(hdrs['content-disposition'].startswith('attachment;'))
                self.assertEqual(hdrs['cross-origin-resource-policy'], 'same-origin')
                with zipfile.ZipFile(io.BytesIO(r_zip.body), 'r') as zf:
                    names = set(zf.namelist())
                    self.assertIn('01_cover.png', names)
                    self.assertIn('notes.txt', names)
                    self.assertIn('file_CON.notes.txt', names)
                    self.assertIn('manifest.json', names)
                    self.assertEqual(zf.read('01_cover.png'), MINIMAL_PNG)
                    manifest_raw = zf.read('manifest.json').decode('utf-8')
                    manifest_obj = json.loads(manifest_raw)
                    for item in manifest_obj['items']:
                        self.assertNotIn('filename', item)
                    self.assertNotIn(TENANT, manifest_raw)
                    self.assertNotIn(USER_A, manifest_raw)
                    self.assertNotIn(sid, manifest_raw)
                    self.assertNotIn(png_rev, manifest_raw)

                # Invalid companion suffix rejected
                bad_zip_req = json.dumps({
                    'revision_ids': [png_rev],
                    'companion_text': '<script>alert(1)</script>',
                    'companion_filename': 'evil.html',
                }).encode()
                r_bad_zip = asgi.handle_request(HttpAdapterRequest('POST', zip_path, _sign_v2('POST', zip_path, bad_zip_req), bad_zip_req))
                self.assertEqual(r_bad_zip.status_code, 400)

                # 2. Handoff is DEFAULT-CLOSED under default TenantPreviewPolicy!
                hnd_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/handoffs'
                hnd_req = json.dumps({
                    'revision_ids': [png_rev],
                    'title': 'Mobile Handoff Test',
                    'plain_text': 'Copy this caption',
                    'ttl_seconds': 300,
                }).encode()
                r_closed = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                self.assertEqual(r_closed.status_code, 403)
                self.assertEqual(json.loads(r_closed.body)['error'], 'handoff-policy-external-share-disabled')

                # 3. Watermark enabled blocks raw unwatermarked export!
                wm_policy = TenantPreviewPolicy(
                    allow_external_share=True,
                    allow_public_link_share=True,
                    allow_share_download=True,
                    watermark=WatermarkPolicyConfig(enabled=True, apply_to_share=True),
                )
                rt.preview_service.governance.upsert_policy(
                    tenant_id=TENANT,
                    app_id=None,
                    expected_version=0,
                    policy_payload=wm_policy.to_dict(),
                    actor_principal_id=USER_A,
                    reason='test-wm',
                )
                r_wm = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                self.assertEqual(r_wm.status_code, 403)
                self.assertEqual(json.loads(r_wm.body)['error'], 'handoff-policy-watermark-blocks-raw-export')

                # 3b. Policy `max_file_bytes` and `image.allow_preview=False` enforced (P0-04)
                no_prev_formats = dict(TenantPreviewPolicy.default().formats)
                no_prev_formats['image'] = FormatPolicyRule(allow_preview=False, allow_edit=False, allow_download=True)
                no_prev_policy = TenantPreviewPolicy(
                    allow_external_share=True,
                    allow_public_link_share=True,
                    allow_share_download=True,
                    watermark=WatermarkPolicyConfig(enabled=False, apply_to_share=False),
                    formats=no_prev_formats,
                )
                rt.preview_service.governance.upsert_policy(
                    tenant_id=TENANT,
                    app_id=None,
                    expected_version=1,
                    policy_payload=no_prev_policy.to_dict(),
                    actor_principal_id=USER_A,
                    reason='test-no-img-preview',
                )
                r_noprev = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                self.assertEqual(r_noprev.status_code, 403)
                self.assertEqual(json.loads(r_noprev.body)['error'], 'handoff-policy-image-preview-disabled')

                # 4. Enable outbound policy without share watermark -> non-PNG/JPEG still rejected 415!
                open_policy = TenantPreviewPolicy(
                    allow_external_share=True,
                    allow_public_link_share=True,
                    allow_share_download=True,
                    watermark=WatermarkPolicyConfig(enabled=False, apply_to_share=False),
                )
                rt.preview_service.governance.upsert_policy(
                    tenant_id=TENANT,
                    app_id=None,
                    expected_version=2,
                    policy_payload=open_policy.to_dict(),
                    actor_principal_id=USER_A,
                    reason='test-open',
                )
                txt_hnd = json.dumps({'revision_ids': [txt_rev], 'title': 'Bad'}).encode()
                r_txt = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, txt_hnd), txt_hnd))
                self.assertEqual(r_txt.status_code, 415)

                # 5. Create valid PNG handoff (first test effective-tool mandatory approval on sync & stream,
                # shared preview-share active quota, & mandatory handoff approval!)
                # Verify `VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS=present_files` triggers when
                # `enable_sandbox_tools=True` and `allowed_tools` is OMITTED (effective tools derived from `tool_defs`!)
                with patch.dict(os.environ, {'VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS': 'present_files'}):
                    turn_p = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/turns'
                    tool_turn_no_app = json.dumps({
                        'model': 'gpt-test',
                        'work_order_id': 'wo-eff-tools-01',
                        'message': 'Run with sandbox tools',
                        'enable_sandbox_tools': True,
                    }).encode()
                    r_eff_403 = asgi.handle_request(HttpAdapterRequest('POST', turn_p, _sign_v2('POST', turn_p, tool_turn_no_app), tool_turn_no_app))
                    self.assertEqual(r_eff_403.status_code, 403)
                    self.assertEqual(json.loads(r_eff_403.body)['error'], 'action-approval-required')
                    with self.assertRaisesRegex(PermissionError, 'action-approval-required'):
                        rt.open_agent_session_turn_stream(
                            TENANT, USER_A, TENANT, sid,
                            {
                                'model': 'gpt-test',
                                'work_order_id': 'wo-eff-tools-02',
                                'message': 'Stream with sandbox tools',
                                'enable_sandbox_tools': True,
                            },
                        )

                    # Resolve the exact effective tools and prove an approved `turn.execute` action succeeds on BOTH sync & stream!
                    td_list, at_list, _ = rt._resolve_session_tools_and_executor(
                        TENANT, USER_A, TENANT, sid, {'enable_sandbox_tools': True, 'work_order_id': 'wo-eff-tools-probe'}
                    )
                    eff_tools = rt._effective_turn_tool_names(td_list, at_list)
                    self.assertIn('present_files', eff_tools)
                    a_base = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/actions'
                    for idx_eff, (wo_id, msg_txt, is_stream) in enumerate((
                        ('wo-eff-tools-ok-sync', 'Approved sync tools', False),
                        ('wo-eff-tools-ok-stream', 'Approved stream tools', True),
                    ), 1):
                        a_req = json.dumps({
                            'action_type': 'turn.execute',
                            'target_id': sid,
                            'idempotency_key': f'idem-eff-tool-ok-{idx_eff:04d}',
                            'payload': {
                                'model': 'gpt-test',
                                'work_order_id': wo_id,
                                'message_sha256': hashlib.sha256(msg_txt.encode('utf-8')).hexdigest(),
                                'allowed_tools': eff_tools,
                            },
                        }).encode()
                        ra = asgi.handle_request(HttpAdapterRequest('POST', a_base, _sign_v2('POST', a_base, a_req), a_req))
                        self.assertEqual(ra.status_code, 201, ra.body)
                        aid_eff = json.loads(ra.body)['action_id']
                        tok_eff = json.loads(
                            asgi.handle_request(
                                HttpAdapterRequest('POST', f'{a_base}/{aid_eff}/approve', _sign_v2('POST', f'{a_base}/{aid_eff}/approve', b'{}'), b'{}')
                            ).body
                        )['approval_token']
                        t_payload = {
                            'model': 'gpt-test',
                            'work_order_id': wo_id,
                            'message': msg_txt,
                            'enable_sandbox_tools': True,
                            'action_approval': {'action_id': aid_eff, 'approval_token': tok_eff},
                        }
                        if not is_stream:
                            tb = json.dumps(t_payload).encode()
                            r_ok_s = asgi.handle_request(HttpAdapterRequest('POST', turn_p, _sign_v2('POST', turn_p, tb), tb))
                            self.assertEqual(r_ok_s.status_code, 200, r_ok_s.body)
                        else:
                            ff, sg = rt.open_agent_session_turn_stream(TENANT, USER_A, TENANT, sid, t_payload)
                            ev_bytes = b''.join([ff, *list(sg)])
                            self.assertIn(b'agent_end', ev_bytes)

                with patch.object(rt.preview_share_service, 'count_active_shares', return_value=open_policy.max_active_shares_per_tenant):
                    r_quota = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                    self.assertEqual(r_quota.status_code, 403)
                    self.assertEqual(json.loads(r_quota.body)['error'], 'handoff-active-quota-exceeded')

                with patch.dict(os.environ, {'VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL': '1'}):
                    r_hnd_need_app = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                    self.assertEqual(r_hnd_need_app.status_code, 403)
                    self.assertEqual(json.loads(r_hnd_need_app.body)['error'], 'action-approval-required')

                    # Create + approve exact `handoff.create` action, then simulate post-consume DB write error
                    # to verify action transitions honestly to `execution_failed` (P1-01).
                    h_act_path = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/actions'
                    h_act_body = json.dumps({
                        'action_type': 'handoff.create',
                        'target_id': sid,
                        'idempotency_key': 'idem-hnd-fail-0001',
                        'payload': {
                            'revision_ids': [png_rev],
                            'title': 'Mobile Handoff Test',
                            'plain_text': 'Copy this caption',
                            'ttl_seconds': 300,
                        },
                    }).encode()
                    r_ha = asgi.handle_request(HttpAdapterRequest('POST', h_act_path, _sign_v2('POST', h_act_path, h_act_body), h_act_body))
                    self.assertEqual(r_ha.status_code, 201, r_ha.body)
                    ha_id = json.loads(r_ha.body)['action_id']
                    r_ha_app = asgi.handle_request(
                        HttpAdapterRequest('POST', f'{h_act_path}/{ha_id}/approve', _sign_v2('POST', f'{h_act_path}/{ha_id}/approve', b'{}'), b'{}')
                    )
                    ha_tok = json.loads(r_ha_app.body)['approval_token']
                    hnd_with_app = json.dumps({
                        'revision_ids': [png_rev],
                        'title': 'Mobile Handoff Test',
                        'plain_text': 'Copy this caption',
                        'ttl_seconds': 300,
                        'action_approval': {'action_id': ha_id, 'approval_token': ha_tok},
                    }).encode()
                    with patch.object(rt.media_handoff_store, 'create_handoff', side_effect=RuntimeError('simulated-db-write-fail')):
                        r_fail = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_with_app), hnd_with_app))
                        self.assertEqual(r_fail.status_code, 500)
                    r_ha_list = asgi.handle_request(HttpAdapterRequest('GET', h_act_path, _sign_v2('GET', h_act_path)))
                    self.assertEqual(r_ha_list.status_code, 200)
                    actions_by_id = {row['action_id']: row for row in json.loads(r_ha_list.body)['actions']}
                    ha_rec = actions_by_id[ha_id]
                    self.assertEqual(ha_rec['status'], 'execution_failed')
                    self.assertEqual(ha_rec['terminal_reason'], 'handoff-create-failed:RuntimeError')
                    self.assertNotIn('simulated-db-write-fail', ha_rec['terminal_reason'])

                # 5b. Bidirectional & concurrent shared outbound quota between PreviewShareService & MediaHandoffStore (P0-B)
                quota_policy = TenantPreviewPolicy(
                    allow_external_share=True,
                    allow_public_link_share=True,
                    allow_share_download=True,
                    max_active_shares_per_tenant=2,
                    watermark=WatermarkPolicyConfig(enabled=False, apply_to_share=False),
                )
                rt.preview_service.governance.upsert_policy(
                    tenant_id=TENANT,
                    app_id=None,
                    expected_version=3,
                    policy_payload=quota_policy.to_dict(),
                    actor_principal_id=USER_A,
                    reason='test-shared-quota',
                )
                # Fill 1 slot with a Handoff, then create 1 real PreviewShare -> 2/2 full; next PreviewShare MUST fail!
                r_q_h1 = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                self.assertEqual(r_q_h1.status_code, 201, r_q_h1.body)
                q_hid1 = json.loads(r_q_h1.body)['handoff_id']
                ps_payload = {
                    'session_id': sid,
                    'title': 'Shared Quota Preview',
                    'visibility': 'public_link',
                    'expires_in_seconds': 300,
                    'items': [{'kind': 'delivery_revision', 'session_id': sid, 'revision_id': png_rev}],
                }
                ps1 = rt.preview_share_service.create_share(tenant_id=TENANT, principal_id=USER_A, payload=ps_payload)
                # Now 1 handoff + 1 preview share == 2 (ceiling): BOTH a 2nd PreviewShare AND a 2nd Handoff fail!
                with self.assertRaisesRegex(Exception, 'share-active-quota-exceeded'):
                    rt.preview_share_service.create_share(tenant_id=TENANT, principal_id=USER_A, payload=ps_payload)
                r_q_h2 = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                self.assertEqual(r_q_h2.status_code, 403)
                self.assertEqual(json.loads(r_q_h2.body)['error'], 'handoff-active-quota-exceeded')

                # Revoke the 1 handoff -> 1 slot left -> concurrent race between PreviewShare & Handoff allows EXACTLY 1!
                rt.revoke_session_media_handoff(TENANT, USER_A, TENANT, sid, q_hid1, {'reason': 'quota-race-setup'})
                race_bar = threading.Barrier(2)

                def _race_share() -> str:
                    race_bar.wait()
                    try:
                        s = rt.preview_share_service.create_share(tenant_id=TENANT, principal_id=USER_A, payload=ps_payload)
                        return f"ok:share:{s['share_id']}"
                    except Exception as exc:
                        return f'err:{exc}'

                def _race_handoff() -> str:
                    race_bar.wait()
                    r = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                    if r.status_code == 201:
                        return f"ok:handoff:{json.loads(r.body)['handoff_id']}"
                    return f'err:{r.status_code}'

                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
                    f_s = ex.submit(_race_share)
                    f_h = ex.submit(_race_handoff)
                    race_results = [f_s.result(), f_h.result()]
                ok_results = [x for x in race_results if x.startswith('ok:')]
                self.assertEqual(len(ok_results), 1, race_results)
                # Clean up race artifacts and restore open policy
                rt.preview_share_service.revoke_share(tenant_id=TENANT, share_id=ps1['share_id'], actor_principal_id=USER_A, reason='cleanup')
                for winner in ok_results:
                    if winner.startswith('ok:share:'):
                        rt.preview_share_service.revoke_share(tenant_id=TENANT, share_id=winner.split(':', 2)[2], actor_principal_id=USER_A, reason='cleanup')
                    elif winner.startswith('ok:handoff:'):
                        rt.revoke_session_media_handoff(TENANT, USER_A, TENANT, sid, winner.split(':', 2)[2], {'reason': 'cleanup'})
                rt.preview_service.governance.upsert_policy(
                    tenant_id=TENANT,
                    app_id=None,
                    expected_version=4,
                    policy_payload=open_policy.to_dict(),
                    actor_principal_id=USER_A,
                    reason='restore-open-after-quota',
                )

                r_cr = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                self.assertEqual(r_cr.status_code, 201, r_cr.body)
                created = json.loads(r_cr.body)
                hid = created['handoff_id']
                token = created['handoff_token']
                self.assertTrue(token.startswith('vhnd_'))

                # Verify raw token NEVER stored in SQLite
                conn = sqlite3.connect(str(Path(td) / 'runtime_data' / 'media_handoffs.sqlite'))
                try:
                    dump = ' '.join(str(row) for row in conn.execute('SELECT * FROM media_handoffs').fetchall())
                    self.assertNotIn(token, dump)
                finally:
                    conn.close()

                # 6. Public route requires Sig v2 + X-Veronica-Handoff-Access: public
                pub_meta_path = f'/v1/public/handoff/{token}'
                r_unsigned = asgi.handle_request(HttpAdapterRequest('GET', pub_meta_path, ()))
                self.assertEqual(r_unsigned.status_code, 401)

                r_meta = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    pub_meta_path,
                    _sign_v2('GET', pub_meta_path, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                ))
                self.assertEqual(r_meta.status_code, 200, r_meta.body)
                meta_text = r_meta.body.decode('utf-8')
                self.assertNotIn(TENANT, meta_text)
                self.assertNotIn(USER_A, meta_text)
                self.assertNotIn(sid, meta_text)
                self.assertNotIn(png_rev, meta_text)

                # 7. Prepare mints media_cap; verify HEAD, 200 GET, 206 single-range, 416 multi-range
                prep_path = f'/v1/public/handoff/{token}/prepare'
                r_prep1 = asgi.handle_request(HttpAdapterRequest(
                    'POST',
                    prep_path,
                    _sign_v2('POST', prep_path, b'{}', tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                    b'{}',
                ))
                self.assertEqual(r_prep1.status_code, 200, r_prep1.body)
                prep1 = json.loads(r_prep1.body)
                self.assertEqual(prep1['status'], 'launch_requested')
                cap1 = prep1['media'][0]['cap']
                fname = prep1['media'][0]['filename']
                self.assertEqual(fname, '01.png')
                media_path1 = f'/v1/public/handoff/media/{cap1}/{fname}'

                # HEAD does not consume GET fetch budget
                r_head = asgi.handle_request(HttpAdapterRequest(
                    'HEAD',
                    media_path1,
                    _sign_v2('HEAD', media_path1, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                ))
                self.assertEqual(r_head.status_code, 200)
                self.assertEqual(r_head.body, b'')
                head_hdrs = dict((k.lower(), v) for k, v in r_head.headers)
                self.assertEqual(head_hdrs['cross-origin-resource-policy'], 'cross-origin')
                self.assertEqual(head_hdrs['content-type'], 'image/png')

                # Single Range 206
                r_rng = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    media_path1,
                    _sign_v2('GET', media_path1, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public', 'Range': 'bytes=0-7'}),
                ))
                self.assertEqual(r_rng.status_code, 206)
                self.assertEqual(r_rng.body, MINIMAL_PNG[:8])

                # Multi-range rejected 416 without debiting fetch budget
                r_multi = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    media_path1,
                    _sign_v2('GET', media_path1, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public', 'Range': 'bytes=0-1,2-3'}),
                ))
                self.assertEqual(r_multi.status_code, 416)

                # Second prepare supersedes cap1 AND does NOT reset parent slot fetch budget!
                r_prep2 = asgi.handle_request(HttpAdapterRequest(
                    'POST',
                    prep_path,
                    _sign_v2('POST', prep_path, b'{}', tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                    b'{}',
                ))
                self.assertEqual(r_prep2.status_code, 200)
                prep2 = json.loads(r_prep2.body)
                self.assertEqual(prep2['media'][0]['remaining_fetches'], 11)
                cap2 = prep2['media'][0]['cap']

                # Old cap1 is now revoked (403)
                r_old_cap = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    media_path1,
                    _sign_v2('GET', media_path1, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                ))
                self.assertEqual(r_old_cap.status_code, 403)

                # Exhaust remaining 11 fetches on cap2 -> 12th succeeds, 13th returns 429!
                media_path2 = f'/v1/public/handoff/media/{cap2}/{fname}'
                for _ in range(11):
                    r_ok = asgi.handle_request(HttpAdapterRequest(
                        'GET',
                        media_path2,
                        _sign_v2('GET', media_path2, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                    ))
                    self.assertEqual(r_ok.status_code, 200)
                    self.assertEqual(r_ok.body, MINIMAL_PNG)
                r_429 = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    media_path2,
                    _sign_v2('GET', media_path2, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                ))
                self.assertEqual(r_429.status_code, 429)

                # Confirm records honest self-reported status
                conf_path = f'{hnd_path}/{hid}/confirm'
                r_conf = asgi.handle_request(HttpAdapterRequest('POST', conf_path, _sign_v2('POST', conf_path, b'{}'), b'{}'))
                self.assertEqual(r_conf.status_code, 200)
                conf_doc = json.loads(r_conf.body)
                self.assertEqual(conf_doc['status'], 'user_confirmed')
                self.assertEqual(conf_doc['confirmation_basis'], 'self_reported_by_caller')
                self.assertFalse(conf_doc['third_party_delivery_verified'])

                # Live policy size tightening immediately blocks already-issued handoff (P1-3)!
                tight_size_policy = TenantPreviewPolicy(
                    allow_external_share=True,
                    allow_public_link_share=True,
                    allow_share_download=True,
                    max_file_bytes=1024,
                    max_edit_bytes=1024,
                    watermark=WatermarkPolicyConfig(enabled=False, apply_to_share=False),
                )
                rt.preview_service.governance.upsert_policy(
                    tenant_id=TENANT,
                    app_id=None,
                    expected_version=5,
                    policy_payload=tight_size_policy.to_dict(),
                    actor_principal_id=USER_A,
                    reason='tighten-size',
                )
                r_size_blk = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    pub_meta_path,
                    _sign_v2('GET', pub_meta_path, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                ))
                self.assertEqual(r_size_blk.status_code, 403)
                self.assertEqual(json.loads(r_size_blk.body)['error'], 'handoff-policy-file-size-exceeded')

                # Live policy revocation immediately blocks public access
                closed_policy = TenantPreviewPolicy(allow_external_share=False)
                rt.preview_service.governance.upsert_policy(
                    tenant_id=TENANT,
                    app_id=None,
                    expected_version=6,
                    policy_payload=closed_policy.to_dict(),
                    actor_principal_id=USER_A,
                    reason='revoke-policy',
                )
                r_pol_rev = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    pub_meta_path,
                    _sign_v2('GET', pub_meta_path, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                ))
                self.assertEqual(r_pol_rev.status_code, 403)

                # Re-open policy, verify explicit revoke + BP03R2 erasure cascade
                rt.preview_service.governance.upsert_policy(
                    tenant_id=TENANT,
                    app_id=None,
                    expected_version=7,
                    policy_payload=open_policy.to_dict(),
                    actor_principal_id=USER_A,
                    reason='reopen',
                )
                rev_path = f'{hnd_path}/{hid}/revoke'
                r_rev = asgi.handle_request(HttpAdapterRequest('POST', rev_path, _sign_v2('POST', rev_path, b'{}'), b'{}'))
                self.assertEqual(r_rev.status_code, 200)
                self.assertEqual(json.loads(r_rev.body)['status'], 'revoked')
                r_after_rev = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    pub_meta_path,
                    _sign_v2('GET', pub_meta_path, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                ))
                self.assertEqual(r_after_rev.status_code, 403)

                # Create second handoff, erase session, confirm immediate erasure
                r_cr2 = asgi.handle_request(HttpAdapterRequest('POST', hnd_path, _sign_v2('POST', hnd_path, hnd_req), hnd_req))
                self.assertEqual(r_cr2.status_code, 201)
                tok2 = json.loads(r_cr2.body)['handoff_token']
                del_res = rt.delete_agent_session(TENANT, USER_A, TENANT, sid)
                self.assertGreaterEqual(del_res['wave2_erasure']['media_handoffs']['purged_handoffs'], 1)
                r_erased = asgi.handle_request(HttpAdapterRequest(
                    'GET',
                    f'/v1/public/handoff/{tok2}',
                    _sign_v2('GET', f'/v1/public/handoff/{tok2}', tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'}),
                ))
                self.assertEqual(r_erased.status_code, 404)
            finally:
                rt.close()

    def test_postgres_store_offline_construction_and_erasure_failure_propagation(self) -> None:
        # P0-01 & P1-02: Both PostgreSQL stores construct cleanly offline with Veronica's
        # `PostgresRuntimeLoop.acquire_pool(..., profile='runtime')` contract, execute schema DDL,
        # and acquire `pg_advisory_xact_lock` + `FOR UPDATE` row locks in strict canonical order!
        dsn = 'postgresql://veronica:secret@127.0.0.1:5432/veronica_test'
        recorded_ops: list[tuple[str, tuple]] = []

        class _FakeTx:
            async def __aenter__(self):
                recorded_ops.append(('BEGIN', ()))
                return self

            async def __aexit__(self, exc_type, exc, tb):
                recorded_ops.append(('ROLLBACK' if exc_type else 'COMMIT', ()))
                return False

        class _FakeConn:
            def transaction(self):
                return _FakeTx()

            async def execute(self, sql: str, *args):
                recorded_ops.append((sql.strip(), args))
                return 'UPDATE 1'

            async def fetchval(self, sql: str, *args):
                recorded_ops.append((sql.strip(), args))
                return 0

            async def fetch(self, sql: str, *args):
                recorded_ops.append((sql.strip(), args))
                return [
                    {
                        'handoff_id': 'hnd_' + '1' * 32,
                        'slot_index': 1,
                        'filename': '01.png',
                        'revision_id': 'rev_0001',
                        'entry_id': 'ent_0001',
                        'sha256': 'a' * 64,
                        'media_type': 'image/png',
                        'representation': 'png',
                        'byte_length': 64,
                        'fetch_count': 0,
                        'max_fetches': 12,
                    }
                ]

            async def fetchrow(self, sql: str, *args):
                q = sql.strip()
                recorded_ops.append((q, args))
                if 'erased' in q:
                    return None
                if 'SELECT handoff_id, tenant_id, session_id FROM media_handoffs' in q:
                    return {'handoff_id': 'hnd_' + '1' * 32, 'tenant_id': TENANT, 'session_id': 'sess-pg'}
                if 'JOIN media_handoffs' in q:
                    return {'handoff_id': 'hnd_' + '1' * 32, 'slot_index': 1, 'tenant_id': TENANT, 'session_id': 'sess-pg'}
                if 'FROM media_handoffs' in q or 'INTO media_handoffs' in q or 'UPDATE media_handoffs' in q:
                    return {
                        'handoff_id': 'hnd_' + '1' * 32,
                        'tenant_id': TENANT,
                        'owner_principal_id': USER_A,
                        'session_id': 'sess-pg',
                        'app_id': None,
                        'token_sha256': 'b' * 64,
                        'title': 'PG Test',
                        'plain_text': 'hi',
                        'status': 'handoff_issued',
                        'prepare_count': 0,
                        'max_prepares': 5,
                        'total_egress_bytes': 0,
                        'max_total_egress_bytes': 1024,
                        'total_source_bytes': 64,
                        'ttl_seconds': 300,
                        'created_at': 1700000000,
                        'updated_at': 1700000000,
                        'expires_at': 2999999999,
                        'revoked_at': None,
                        'revoked_reason': '',
                        'confirmed_at': None,
                    }
                if 'FROM media_handoff_slots' in q or 'UPDATE media_handoff_slots' in q:
                    return {
                        'handoff_id': 'hnd_' + '1' * 32,
                        'slot_index': 1,
                        'filename': '01.png',
                        'revision_id': 'rev_0001',
                        'entry_id': 'ent_0001',
                        'sha256': 'a' * 64,
                        'media_type': 'image/png',
                        'representation': 'png',
                        'byte_length': 64,
                        'fetch_count': 0,
                        'max_fetches': 12,
                    }
                if 'FROM media_handoff_caps' in q:
                    return {
                        'cap_sha256': 'c' * 64,
                        'handoff_id': 'hnd_' + '1' * 32,
                        'slot_index': 1,
                        'filename': '01.png',
                        'generation': 1,
                        'revoked': False,
                        'created_at': 1700000000,
                        'expires_at': 2999999999,
                    }
                return None

        class _FakeAcquireCtx:
            async def __aenter__(self):
                return _FakeConn()

            async def __aexit__(self, exc_type, exc, tb):
                return False

        class _FakePool:
            def acquire(self):
                return _FakeAcquireCtx()

            async def close(self):
                return None

        async def _fake_pool_factory(_dsn: str, **_kwargs):
            return _FakePool()

        pg_sa = PostgresSessionActionStore(dsn, pool_factory=_fake_pool_factory)
        pg_mh = PostgresMediaHandoffStore(dsn, pool_factory=_fake_pool_factory)
        try:
            self.assertIsNotNone(pg_sa._pool_handle)
            self.assertIsNotNone(pg_mh._pool_handle)
            self.assertFalse(pg_sa.is_session_erased(tenant_id=TENANT, session_id='sess-pg'))
            self.assertTrue(any('CREATE TABLE IF NOT EXISTS session_erased_barriers' in q for q, _ in recorded_ops))

            # Verify canonical PG lock ordering on `prepare` and `resolve_and_debit_media_cap` (P1-02)
            recorded_ops.clear()
            pg_mh.prepare_by_public_token('vhnd_' + 'a' * 43)
            prep_locks = [args[0] for q, args in recorded_ops if 'pg_advisory_xact_lock' in q]
            sess_key = _mh_pg_lock_key('handoff_session', TENANT, 'sess-pg')
            hid_key = _mh_pg_lock_key('handoff_id', 'hnd_' + '1' * 32)
            self.assertIn(sess_key, prep_locks)
            self.assertIn(hid_key, prep_locks)
            self.assertLess(prep_locks.index(sess_key), prep_locks.index(hid_key))

            recorded_ops.clear()
            pg_mh.resolve_and_debit_media_cap(
                cap_token='vmcp_' + 'b' * 43,
                filename='01.png',
                debit_bytes=64,
                is_head=False,
            )
            fetch_locks = [args[0] for q, args in recorded_ops if 'pg_advisory_xact_lock' in q]
            self.assertEqual(fetch_locks, [sess_key, hid_key])
            for_update_tables = [
                q for q, _ in recorded_ops if 'FOR UPDATE' in q
            ]
            self.assertEqual(len(for_update_tables), 3)
            self.assertIn('media_handoffs', for_update_tables[0])
            self.assertIn('media_handoff_slots', for_update_tables[1])
            self.assertIn('media_handoff_caps', for_update_tables[2])

            # Verify PG `erase_session` ALSO respects strict canonical lock order (P1-02)
            recorded_ops.clear()
            er_pg = pg_mh.erase_session(tenant_id=TENANT, session_id='sess-pg', reason='pg-lock-order-check')
            self.assertTrue(er_pg.ok)
            erase_locks = [args[0] for q, args in recorded_ops if 'pg_advisory_xact_lock' in q]
            self.assertEqual(erase_locks, [sess_key, hid_key])
            erase_for_updates = [q for q, _ in recorded_ops if 'FOR UPDATE' in q]
            self.assertEqual(len(erase_for_updates), 3)
            self.assertIn('media_handoffs', erase_for_updates[0])
            self.assertIn('media_handoff_slots', erase_for_updates[1])
            self.assertIn('media_handoff_caps', erase_for_updates[2])
        finally:
            pg_sa.close()
            pg_mh.close()

        # P0-C: Verify SQLite WAL busy during `PRAGMA wal_checkpoint(TRUNCATE)` fails closed (`ok=False`)!
        with tempfile.TemporaryDirectory() as td_wal:
            rt_wal, _, sid_wal = _make_runtime(Path(td_wal))
            try:
                _ = rt_wal.preview_service
                real_conn = rt_wal.session_action_store._conn  # type: ignore[attr-defined]

                class _WalBusyProxy:
                    def __getattr__(self, name: str):
                        return getattr(real_conn, name)

                    def execute(self, sql: str, *args, **kwargs):
                        if 'wal_checkpoint' in sql.lower():
                            class _BusyCur:
                                def fetchone(self):
                                    return (1, 2, 1)
                            return _BusyCur()
                        return real_conn.execute(sql, *args, **kwargs)

                with patch.object(rt_wal.session_action_store, '_conn', _WalBusyProxy()):
                    rep_wal = rt_wal.session_action_store.erase_session(tenant_id=TENANT, session_id=sid_wal)
                    self.assertFalse(rep_wal.ok)
                    self.assertTrue(rep_wal.barrier_written)
                    self.assertEqual(rep_wal.error, 'wal-checkpoint-busy')
            finally:
                rt_wal.close()

        # P0-03: Erasure listener MUST raise on incomplete Wave 2 cleanup so obligation executor retries
        with tempfile.TemporaryDirectory() as td:
            rt, _, sid = _make_runtime(Path(td))
            try:
                _ = rt.preview_service  # register listeners
                failing_report = SessionErasureReport(
                    ok=False,
                    barrier_written=False,
                    purged_documents=0,
                    purged_idempotency=0,
                    purged_actions=0,
                    error='simulated-disk-io-error',
                )
                with patch.object(rt.session_action_store, 'erase_session', return_value=failing_report):
                    # Preview erasure listener propagates failure into preview erasure obligation status
                    listeners = list(rt.preview_service._session_erasure_listeners)
                    self.assertGreaterEqual(len(listeners), 2)
                    with self.assertRaisesRegex(RuntimeError, 'wave2-erasure-incomplete'):
                        listeners[-1](TENANT, sid, 'test-failure')
                    del_res = rt.delete_agent_session(TENANT, USER_A, TENANT, sid)
                    self.assertTrue(del_res.get('erasure_cleanup_incomplete'))
                    self.assertFalse(del_res['wave2_erasure']['physical_cleanup_complete'])
            finally:
                rt.close()

    def test_stdlib_http_parity_for_wave2_routes_and_openapi(self) -> None:
        schema = build_openapi_schema()
        paths = schema['paths']
        params = schema['components']['parameters']
        for p_name in ('IfMatchHeader', 'IdempotencyKeyHeader', 'HandoffAccessHeader', 'RangeHeader'):
            self.assertIn(p_name, params, msg=f'Missing OpenAPI parameter: {p_name}')
        for expected_path in (
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/documents',
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/documents/{doc_id}',
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions',
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions/{action_id}/approval-view',
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions/{action_id}/approve',
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions/{action_id}/consume',
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/bundle.zip',
            '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs',
            '/v1/public/handoff/{token}',
            '/v1/public/handoff/{token}/prepare',
            '/v1/public/handoff/media/{cap}/{filename}',
        ):
            self.assertIn(expected_path, paths, msg=f'Missing OpenAPI path: {expected_path}')

        doc_get_op = paths['/v1/tenants/{tenant_id}/agent/sessions/{session_id}/documents/{doc_id}']['get']
        self.assertNotIn('412', doc_get_op['responses'])
        doc_put_op = paths['/v1/tenants/{tenant_id}/agent/sessions/{session_id}/documents/{doc_id}']['put']
        self.assertIn('409', doc_put_op['responses'])
        self.assertIn('412', doc_put_op['responses'])
        self.assertIn({'$ref': '#/components/parameters/IfMatchHeader'}, doc_put_op['parameters'])
        self.assertIn({'$ref': '#/components/parameters/VeronicaSigVersion'}, doc_put_op['parameters'])
        act_get_op = paths['/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions']['get']
        self.assertNotIn('201', act_get_op['responses'])
        act_post_op = paths['/v1/tenants/{tenant_id}/agent/sessions/{session_id}/actions']['post']
        self.assertIn('201', act_post_op['responses'])
        zip_op = paths['/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/bundle.zip']['post']
        self.assertIn('application/zip', zip_op['responses']['200']['content'])
        pub_meta_op = paths['/v1/public/handoff/{token}']['get']
        self.assertNotIn('206', pub_meta_op['responses'])
        self.assertNotIn('416', pub_meta_op['responses'])
        pub_head_op = paths['/v1/public/handoff/media/{cap}/{filename}']['head']
        self.assertNotIn('206', pub_head_op['responses'])
        self.assertNotIn('416', pub_head_op['responses'])
        self.assertIn('409', pub_head_op['responses'])
        pub_media_op = paths['/v1/public/handoff/media/{cap}/{filename}']['get']
        self.assertIn('206', pub_media_op['responses'])
        self.assertIn('409', pub_media_op['responses'])
        self.assertIn('416', pub_media_op['responses'])
        hnd_post_op = paths['/v1/tenants/{tenant_id}/agent/sessions/{session_id}/handoffs']['post']
        self.assertIn('201', hnd_post_op['responses'])
        self.assertNotIn('200', hnd_post_op['responses'])
        self.assertIn('413', hnd_post_op['responses'])
        self.assertIn('415', hnd_post_op['responses'])
        self.assertIn('422', hnd_post_op['responses'])
        self.assertIn({'$ref': '#/components/parameters/HandoffAccessHeader'}, pub_media_op['parameters'])
        self.assertIn({'$ref': '#/components/parameters/RangeHeader'}, pub_media_op['parameters'])

        # Live loopback stdlib HTTP parity check across CAP-03 PUT/POST + CAP-14 ZIP + public handoff
        with tempfile.TemporaryDirectory() as td:
            rt, _, sid, published = _make_runtime_with_published_artifacts(
                Path(td), {'01_cover.png': MINIMAL_PNG}
            )
            open_policy = TenantPreviewPolicy(
                allow_external_share=True,
                allow_public_link_share=True,
                allow_share_download=True,
                watermark=WatermarkPolicyConfig(enabled=False, apply_to_share=False),
            )
            rt.preview_service.governance.upsert_policy(
                tenant_id=TENANT,
                app_id=None,
                expected_version=0,
                policy_payload=open_policy.to_dict(),
                actor_principal_id=USER_A,
                reason='stdlib-test',
            )
            verifier = InterserviceAuthVerifier(SECRET)
            server = _VeronicaThreadingHTTPServer(
                ('127.0.0.1', 0),
                _make_multitenant_handler(rt, hmac_verifier=verifier),
            )
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                def _req(method: str, path: str, body: bytes = b'', **sig_kw):
                    hdrs = dict(_sign_v2(method, path, body, **sig_kw))
                    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
                    conn.request(method, path, body=body if body else None, headers=hdrs)
                    resp = conn.getresponse()
                    raw = resp.read()
                    conn.close()
                    return resp.status, dict((k.lower(), v) for k, v in resp.getheaders()), raw

                # 1. CAP-03 PUT document
                doc_p = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/documents/http-doc'
                doc_b = json.dumps({
                    'document_type': 'deck',
                    'expected_revision': 0,
                    'idempotency_key': 'idem-http-0001',
                    'payload': {'ok': True},
                }).encode()
                st, _, raw = _req('PUT', doc_p, doc_b, extra={'If-Match': '"0"'})
                self.assertEqual(st, 200, raw)
                self.assertEqual(json.loads(raw)['revision'], 1)

                # 2. CAP-14 ZIP bundle over stdlib HTTP
                zip_p = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/artifacts/bundle.zip'
                zip_b = json.dumps({'revision_ids': [published[0]['revision_id']]}).encode()
                st, z_hdrs, z_raw = _req('POST', zip_p, zip_b)
                self.assertEqual(st, 200, z_raw)
                self.assertEqual(z_hdrs.get('content-type'), 'application/zip')

                # 3. CAP-14 Handoff create + public GET over stdlib HTTP
                hnd_p = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/handoffs'
                hnd_b = json.dumps({'revision_ids': [published[0]['revision_id']], 'title': 'Stdlib'}).encode()
                st, _, h_raw = _req('POST', hnd_p, hnd_b)
                self.assertEqual(st, 201, h_raw)
                tok = json.loads(h_raw)['handoff_token']
                pub_p = f'/v1/public/handoff/{tok}'
                st, _, pub_raw = _req('GET', pub_p, tenant=None, principal=None, extra={'X-Veronica-Handoff-Access': 'public'})
                self.assertEqual(st, 200, pub_raw)
                self.assertEqual(json.loads(pub_raw)['title'], 'Stdlib')
            finally:
                server.shutdown()
                server.server_close()
                t.join(timeout=2)
                rt.close()

    # ── CAP-08: External Governed Skill Catalog ────────────────────────────

    def test_cap08_external_skill_catalog_trust_anchor_symlink_shadowing_entitlement_and_revocation(self) -> None:
        def _build_ext_catalog(root: Path, skill_name: str = 'ext.studio.storyboard', *, revoked: list[str] | None = None) -> tuple[str, str]:
            pkg = root / skill_name
            pkg.mkdir(parents=True, exist_ok=True)
            manifest = json.dumps({'outputs': ['story.md'], 'optional_outputs': ['notes.txt']}).encode('utf-8')
            guide = b'# Storyboard Guide\nFollow structured steps.'
            tmpl = b'# Template\n'
            (pkg / 'manifest.json').write_bytes(manifest)
            (pkg / 'SKILL.md').write_bytes(guide)
            (pkg / 'template.md').write_bytes(tmpl)
            spec = {
                'version': '1.0.0',
                'description': 'External storyboard methodology',
                'requires': ['present_files'],
                'files': {
                    'manifest.json': [len(manifest), hashlib.sha256(manifest).hexdigest()],
                    'SKILL.md': [len(guide), hashlib.sha256(guide).hexdigest()],
                    'template.md': [len(tmpl), hashlib.sha256(tmpl).hexdigest()],
                },
            }
            rev = external_skills.compute_skill_revision(spec)
            reg_doc = {
                'format': external_skills.EXTERNAL_CATALOG_FORMAT,
                'revoked_revisions': list(revoked or []),
                'skills': {skill_name: spec},
            }
            reg_raw = json.dumps(reg_doc, sort_keys=True).encode('utf-8')
            (root / 'registry.json').write_bytes(reg_raw)
            return hashlib.sha256(reg_raw).hexdigest(), rev

        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / 'ext_skills'
            root.mkdir()
            cat_digest, rev_hash = _build_ext_catalog(root)

            # 1. Missing mandatory digest trust anchor fails closed
            with self.assertRaisesRegex(PermissionError, 'external-skill-catalog-digest-required'):
                external_skills.load_external_catalog(builtin_names=skills.catalog().keys(), extra_dir=root, expected_digest='')

            # 2. Wrong digest fails closed
            with self.assertRaisesRegex(PermissionError, 'untrusted-external-skill-registry'):
                external_skills.load_external_catalog(builtin_names=skills.catalog().keys(), extra_dir=root, expected_digest='0' * 64)

            # 3. Anti-shadowing rejects built-in name
            shadow_root = Path(td) / 'shadow_skills'
            shadow_root.mkdir()
            shadow_dig, _ = _build_ext_catalog(shadow_root, skill_name='deep-research')
            with self.assertRaisesRegex(PermissionError, 'external-skill-namespace-violation'):
                external_skills.load_external_catalog(builtin_names=skills.catalog().keys(), extra_dir=shadow_root, expected_digest=shadow_dig)

            # 4. Symlink inside package, symlinked parent directory, AND FIFO rejected atomically (P1-05)
            sym_root = Path(td) / 'sym_skills'
            sym_root.mkdir()
            sym_dig, _ = _build_ext_catalog(sym_root)
            outside = Path(td) / 'outside.md'
            outside.write_text('secret', encoding='utf-8')
            (sym_root / 'ext.studio.storyboard' / 'SKILL.md').unlink()
            (sym_root / 'ext.studio.storyboard' / 'SKILL.md').symlink_to(outside)
            with self.assertRaises(PermissionError):
                skills.package('ext.studio.storyboard', '1.0.0', extra_dir=sym_root, extra_digest=sym_dig)

            # Symlinked ancestor directory rejected component-by-component with O_NOFOLLOW
            real_parent = Path(td) / 'real_parent'
            real_sub = real_parent / 'catalog'
            real_sub.mkdir(parents=True)
            anc_dig, _ = _build_ext_catalog(real_sub)
            sym_parent = Path(td) / 'sym_parent'
            sym_parent.symlink_to(real_parent)
            with self.assertRaisesRegex(PermissionError, 'external-skill-symlink-rejected'):
                external_skills.load_external_catalog(
                    builtin_names=skills.catalog().keys(),
                    extra_dir=sym_parent / 'catalog',
                    expected_digest=anc_dig,
                )

            # FIFO (named pipe) inside package fails closed immediately via O_NONBLOCK + S_ISREG
            if hasattr(os, 'mkfifo'):
                fifo_root = Path(td) / 'fifo_skills'
                fifo_root.mkdir()
                fifo_dig, _ = _build_ext_catalog(fifo_root)
                fifo_target = fifo_root / 'ext.studio.storyboard' / 'SKILL.md'
                fifo_target.unlink()
                os.mkfifo(fifo_target)
                with self.assertRaisesRegex(PermissionError, 'external-skill-non-regular-file'):
                    skills.package('ext.studio.storyboard', '1.0.0', extra_dir=fifo_root, extra_digest=fifo_dig)

            # 5. Built-in 5 skills untouched; external discovery requires explicit external_allowed
            disc_none = skills.discover({'present_files'}, include_external=True, external_allowed=None, extra_dir=root, extra_digest=cat_digest)
            self.assertFalse(any(s['name'].startswith('ext.') for s in disc_none))

            disc_ok = skills.discover(
                {'present_files'},
                include_external=True,
                external_allowed={'ext.studio.storyboard'},
                extra_dir=root,
                extra_digest=cat_digest,
            )
            self.assertTrue(any(s['name'] == 'ext.studio.storyboard' for s in disc_ok))

            # 6. Load external package + B07/B14 authorize_revision binds distinct catalog_source & catalog_digest
            pkg_rev = skills.package('ext.studio.storyboard', '1.0.0', extra_dir=root, extra_digest=cat_digest)
            self.assertEqual(pkg_rev.catalog_source, 'external')
            self.assertEqual(pkg_rev.catalog_digest, cat_digest)
            self.assertEqual(pkg_rev.revision, rev_hash)
            auth_dir = Path(td) / 'auth_dir'
            dec = skills.authorize_revision(auth_dir, (TENANT, USER_A, 'sess-1'), 'gpt-test', pkg_rev)
            self.assertEqual(dec.allowed_operations, ('read-guidance',))
            # Verify evidence digest differs from built-in CATALOG_DIGEST formula
            builtin_fake_ev = skills.digest(
                json.dumps([skills.CATALOG_DIGEST, pkg_rev.revision, (TENANT, USER_A, 'sess-1'), 'gpt-test', 'declarative_only', ['read-guidance']]).encode()
            )
            self.assertNotEqual(dec.scanner_evidence_ref.identity, builtin_fake_ev)

            # 7. Strict closed output set in validate_set: rejects extra undeclared output
            parts_map = {
                'story.md': b'# Story\nClean content',
                'extra.txt': b'undeclared',
            }
            with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (parts_map[p], 'v1')):
                bound = skills.validate_set(pkg_rev, [{'path': 'story.md'}], None)
                self.assertEqual(len(bound), 1)
                with self.assertRaisesRegex(ValueError, 'unexpected-skill-output'):
                    skills.validate_set(pkg_rev, [{'path': 'story.md'}, {'path': 'extra.txt'}], None)

            # 8. Revocation blocks discover, package, AND validate_set!
            rev_dig, _ = _build_ext_catalog(root, revoked=[rev_hash])
            disc_revoked = skills.discover(
                {'present_files'},
                include_external=True,
                external_allowed={'ext.studio.storyboard'},
                extra_dir=root,
                extra_digest=rev_dig,
            )
            self.assertFalse(any(s['name'] == 'ext.studio.storyboard' for s in disc_revoked))
            with self.assertRaisesRegex(PermissionError, 'external-skill-revision-revoked'):
                skills.package('ext.studio.storyboard', '1.0.0', extra_dir=root, extra_digest=rev_dig)
            # Existing pkg_rev bound to old catalog digest now detects catalog drift/revocation!
            with patch('veronica.adapters.artifact_blob_boundary.snapshot', side_effect=lambda p, _: (parts_map[p], 'v1')):
                with self.assertRaises(PermissionError):
                    skills.validate_set(pkg_rev, [{'path': 'story.md'}], None)

            # 9. Compat mode NEVER opens external skills implicitly in runtime!
            old_dir = os.environ.get(external_skills.EXTRA_SKILLS_DIR_ENV_VAR)
            old_dig = os.environ.get(external_skills.EXTRA_SKILLS_DIGEST_ENV_VAR)
            clean_root = Path(td) / 'ext_clean'
            clean_root.mkdir()
            clean_dig, _ = _build_ext_catalog(clean_root)
            os.environ[external_skills.EXTRA_SKILLS_DIR_ENV_VAR] = str(clean_root)
            os.environ[external_skills.EXTRA_SKILLS_DIGEST_ENV_VAR] = clean_dig
            try:
                rt_compat, _, sid_c = _make_runtime(Path(td) / 'rt_compat', enforce_capability_entitlements=False)
                try:
                    eff = rt_compat._resolve_effective_capability_policy(TENANT, session_id=sid_c)
                    self.assertFalse(eff.enforced)
                    # With enforced=False and no skill_policy, external skill MUST NOT be allowed
                    self.assertEqual(
                        skills.discover({'present_files'}, include_external=False),
                        skills.discover({'present_files'}),
                    )
                finally:
                    rt_compat.close()
            finally:
                if old_dir is None:
                    os.environ.pop(external_skills.EXTRA_SKILLS_DIR_ENV_VAR, None)
                else:
                    os.environ[external_skills.EXTRA_SKILLS_DIR_ENV_VAR] = old_dir
                if old_dig is None:
                    os.environ.pop(external_skills.EXTRA_SKILLS_DIGEST_ENV_VAR, None)
                else:
                    os.environ[external_skills.EXTRA_SKILLS_DIGEST_ENV_VAR] = old_dig

    def test_round3_hardening_whitespace_secure_delete_outbox_sanitization_and_outcomes(self) -> None:
        # 1. P0-01: Whitespace-padded explicit tool names normalize identically across approval & execution
        with patch.dict(os.environ, {'VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS': 'present_files'}):
            with tempfile.TemporaryDirectory() as td:
                rt, asgi, sid = _make_runtime(Path(td))
                try:
                    eff = rt._effective_turn_tool_names((), [' present_files ', '  '])
                    self.assertEqual(eff, ['present_files'])
                    self.assertTrue(rt._turn_requires_action_approval([' present_files ']))

                    turn_p = f'/v1/tenants/{TENANT}/agent/sessions/{sid}/turns'
                    padded_turn = json.dumps({
                        'model': 'gpt-test',
                        'work_order_id': 'wo-padded-tool-01',
                        'message': 'Attempt whitespace bypass',
                        'allowed_tools': [' present_files '],
                    }).encode()
                    r_pad = asgi.handle_request(HttpAdapterRequest('POST', turn_p, _sign_v2('POST', turn_p, padded_turn), padded_turn))
                    self.assertEqual(r_pad.status_code, 403)
                    self.assertEqual(json.loads(r_pad.body)['error'], 'action-approval-required')
                    with self.assertRaisesRegex(PermissionError, 'action-approval-required'):
                        rt.open_agent_session_turn_stream(
                            TENANT, USER_A, TENANT, sid,
                            {
                                'model': 'gpt-test',
                                'work_order_id': 'wo-padded-tool-02',
                                'message': 'Attempt stream whitespace bypass',
                                'allowed_tools': [' present_files '],
                            },
                        )

                    # Non-list `allowed_tools` (e.g. dict or string) MUST fail closed with 400!
                    dict_turn = json.dumps({
                        'model': 'gpt-test',
                        'work_order_id': 'wo-dict-tool-01',
                        'message': 'Attempt dict allowed_tools bypass',
                        'enable_sandbox_tools': True,
                        'allowed_tools': {'sandbox_write_file': True},
                    }).encode()
                    r_dict_400 = asgi.handle_request(HttpAdapterRequest('POST', turn_p, _sign_v2('POST', turn_p, dict_turn), dict_turn))
                    self.assertEqual(r_dict_400.status_code, 400)
                    self.assertEqual(json.loads(r_dict_400.body)['error'], 'agent-invalid-allowed-tools')
                    with self.assertRaisesRegex(ValueError, 'agent-invalid-allowed-tools'):
                        rt._effective_turn_tool_names((), {'sandbox_write_file': True})  # type: ignore[arg-type]

                    # 2. P1-01 & P1-02: Failure-state logger works without NameError AND erasure sanitizes errors
                    with patch.object(rt.session_action_store, 'mark_action_execution_failed', side_effect=RuntimeError('SECRET_LOCKED_999')):
                        rt._record_consumed_action_execution_failure(
                            tenant_id=TENANT,
                            session_id=sid,
                            consumed_action={'action_id': 'act_' + '1' * 32},
                            reason='turn-execution-failed:RuntimeError',
                        )
                    with patch.object(rt.session_action_store, 'erase_session', side_effect=RuntimeError('TOP_SECRET_MARKER_SA')), \
                         patch.object(rt.media_handoff_store, 'erase_session', side_effect=RuntimeError('TOP_SECRET_MARKER_MH')):
                        rep_san = rt._erase_wave2_session_state(TENANT, sid, reason='sanitize-test')
                    self.assertFalse(rep_san['barriers_written'])
                    self.assertFalse(rep_san['physical_cleanup_complete'])
                    self.assertEqual(rep_san['session_actions']['error'], 'store-error:RuntimeError')
                    self.assertEqual(rep_san['media_handoffs']['error'], 'store-error:RuntimeError')
                    self.assertNotIn('TOP_SECRET_MARKER', json.dumps(rep_san))

                    # 3. P0-03: Background PR #127 outbox worker refuses completion when Wave 2 erasure fails!
                    worker = SandboxMaintenanceCoordinator(rt)
                    with patch.object(
                        rt,
                        '_erase_wave2_session_state',
                        return_value={'barriers_written': False, 'physical_cleanup_complete': False},
                    ) as mock_w2:
                        ok_bg, err_bg = worker._run_full_session_outbox_cleanup(TENANT, sid)
                    self.assertFalse(ok_bg)
                    self.assertEqual(err_bg, 'wave2_erasure_incomplete')
                    self.assertEqual(mock_w2.call_count, 1)

                    # When Wave 2 erasure succeeds, outbox cleanup completes cleanly
                    ok_bg2, err_bg2 = worker._run_full_session_outbox_cleanup(TENANT, sid)
                    self.assertTrue(ok_bg2, err_bg2)

                    # Platform admin compliance erasure ALSO enforces Wave 2 completion before completing outbox!
                    with patch.object(rt, '_authorize_platform', return_value='platform-admin'), \
                         patch.object(
                             rt,
                             '_erase_wave2_session_state',
                             return_value={'barriers_written': False, 'physical_cleanup_complete': False},
                         ), \
                         patch.object(rt, '_mark_session_cleanup_outbox_completed') as mock_ob_done, \
                         patch.object(rt, '_mark_session_cleanup_outbox_pending') as mock_ob_pend, \
                         patch.object(
                             rt,
                             '_acquire_session_cleanup_outbox_for_sync',
                             return_value=('claimed', {'claim_owner': 'test', 'claim_epoch': 1}),
                         ):
                        pe_res = rt.platform_erase_tenant_session('platform-admin', TENANT, sid, {'reason': 'admin-check'})
                    self.assertTrue(pe_res.get('erasure_cleanup_incomplete'))
                    self.assertEqual(mock_ob_done.call_count, 0)
                    self.assertEqual(mock_ob_pend.call_count, 1)
                finally:
                    rt.close()

        # 4. P1-03: Non-completed sync turn outcome (`partial`) marks consumed action `execution_failed`
        with tempfile.TemporaryDirectory() as td_out:
            rt_o, asgi_o, sid_o = _make_runtime(Path(td_out))
            try:
                act_p = f'/v1/tenants/{TENANT}/agent/sessions/{sid_o}/actions'
                turn_p = f'/v1/tenants/{TENANT}/agent/sessions/{sid_o}/turns'
                msg_p = 'Partial turn outcome test'
                a_body = json.dumps({
                    'action_type': 'turn.execute',
                    'target_id': sid_o,
                    'idempotency_key': 'idem-partial-outcome-01',
                    'payload': {
                        'model': 'gpt-test',
                        'work_order_id': 'wo-partial-01',
                        'message_sha256': hashlib.sha256(msg_p.encode('utf-8')).hexdigest(),
                        'allowed_tools': [],
                    },
                }).encode()
                ra = asgi_o.handle_request(HttpAdapterRequest('POST', act_p, _sign_v2('POST', act_p, a_body), a_body))
                self.assertEqual(ra.status_code, 201)
                aid_p = json.loads(ra.body)['action_id']
                tok_p = json.loads(
                    asgi_o.handle_request(
                        HttpAdapterRequest('POST', f'{act_p}/{aid_p}/approve', _sign_v2('POST', f'{act_p}/{aid_p}/approve', b'{}'), b'{}')
                    ).body
                )['approval_token']
                t_body = json.dumps({
                    'model': 'gpt-test',
                    'work_order_id': 'wo-partial-01',
                    'message': msg_p,
                    'action_approval': {'action_id': aid_p, 'approval_token': tok_p},
                }).encode()
                with rt_o._lease_agent_runner(TENANT, USER_A, TENANT) as runner:
                    with patch.object(
                        runner,
                        'execute_session_turn',
                        return_value={'status': 'partial', 'task_outcome': 'partial', 'tool_invocations': []},
                    ):
                        r_part = asgi_o.handle_request(HttpAdapterRequest('POST', turn_p, _sign_v2('POST', turn_p, t_body), t_body))
                self.assertEqual(r_part.status_code, 200, r_part.body)
                rec_after = rt_o.session_action_store.get_action(tenant_id=TENANT, session_id=sid_o, action_id=aid_p)
                self.assertIsNotNone(rec_after)
                assert rec_after is not None
                self.assertEqual(rec_after.status, 'execution_failed')
                self.assertEqual(rec_after.terminal_reason, 'turn-outcome:partial')
            finally:
                rt_o.close()

        # 5. P0-02: Real disk SQLite `PRAGMA secure_delete=ON` + WAL truncate + close/reopen/byte-scan proof!
        with tempfile.TemporaryDirectory() as td_disk:
            sa_path = Path(td_disk) / 'sa.sqlite'
            mh_path = Path(td_disk) / 'mh.sqlite'
            sa_sentinel = b'UNIQUE_BP03R2_DOC_PLAINTEXT_SENTINEL_991188'
            mh_sentinel = b'UNIQUE_BP03R2_HANDOFF_PLAINTEXT_SENTINEL_772266'
            sa_store = SqliteSessionActionStore(sa_path)
            mh_store = SqliteMediaHandoffStore(mh_path)
            try:
                sa_store.put_document(
                    tenant_id=TENANT,
                    owner_principal_id=USER_A,
                    session_id='sess-disk',
                    doc_id='secret-doc',
                    document_type='notes',
                    expected_revision=0,
                    idempotency_key='idem-disk-0001',
                    payload={'secret': sa_sentinel.decode('ascii')},
                    app_id=None,
                    branch_leaf_id=None,
                    expected_branch_leaf_id=None,
                    session_version=1,
                )
                mh_store.create_handoff(
                    tenant_id=TENANT,
                    owner_principal_id=USER_A,
                    session_id='sess-disk',
                    app_id=None,
                    title='Confidential Handoff',
                    plain_text=mh_sentinel.decode('ascii'),
                    ttl_seconds=300,
                    max_active_for_tenant=5,
                    slots=[{
                        'slot_index': 1,
                        'filename': '01.png',
                        'revision_id': 'rev_disk_1',
                        'entry_id': 'ent_disk_1',
                        'sha256': 'a' * 64,
                        'media_type': 'image/png',
                        'representation': 'png',
                        'byte_length': len(MINIMAL_PNG),
                    }],
                )
                # Fault-recovery check (P0-02-R4): disabling `secure_delete` fails closed BEFORE deleting
                # any rows, so restoring `secure_delete=ON` and retrying zeroes ALL pages with 0 residue!
                sa_store._conn.execute('PRAGMA secure_delete=OFF')
                mh_store._conn.execute('PRAGMA secure_delete=OFF')
                rep_sa_off = sa_store.erase_session(tenant_id=TENANT, session_id='sess-disk', reason='fault-check')
                rep_mh_off = mh_store.erase_session(tenant_id=TENANT, session_id='sess-disk', reason='fault-check')
                self.assertFalse(rep_sa_off.ok)
                self.assertFalse(rep_sa_off.barrier_written)
                self.assertEqual(rep_sa_off.error, 'secure-delete-disabled')
                self.assertFalse(rep_mh_off.ok)
                self.assertFalse(rep_mh_off.barrier_written)
                self.assertEqual(rep_mh_off.error, 'secure-delete-disabled')
                # Rows were NOT deleted during the fault!
                self.assertIsNotNone(sa_store.get_document(tenant_id=TENANT, owner_principal_id=USER_A, session_id='sess-disk', doc_id='secret-doc'))
                self.assertEqual(len(mh_store.list_handoffs(tenant_id=TENANT, owner_principal_id=USER_A, session_id='sess-disk')), 1)

                # Restore `secure_delete=ON` and retry -> succeeds AND zeroes all freed pages!
                sa_store._conn.execute('PRAGMA secure_delete=ON')
                mh_store._conn.execute('PRAGMA secure_delete=ON')
                rep_sa = sa_store.erase_session(tenant_id=TENANT, session_id='sess-disk', reason='disk-check')
                rep_mh = mh_store.erase_session(tenant_id=TENANT, session_id='sess-disk', reason='disk-check')
                self.assertTrue(rep_sa.ok and rep_sa.barrier_written)
                self.assertTrue(rep_mh.ok and rep_mh.barrier_written)
                self.assertEqual(rep_sa.purged_documents, 1)
                self.assertEqual(rep_mh.purged_handoffs, 1)
            finally:
                sa_store.close()
                mh_store.close()

            # Inspect raw bytes of main DB, -wal, and -shm files on disk: ZERO plaintext residue!
            for base_p, sentinel in ((sa_path, sa_sentinel), (mh_path, mh_sentinel)):
                for suffix in ('', '-wal', '-shm'):
                    candidate = Path(str(base_p) + suffix)
                    if candidate.exists():
                        self.assertNotIn(sentinel, candidate.read_bytes(), msg=f'Plaintext leaked in {candidate.name}')

            # Reopen BOTH stores and verify barriers persist cleanly
            sa_reopen = SqliteSessionActionStore(sa_path)
            mh_reopen = SqliteMediaHandoffStore(mh_path)
            try:
                self.assertTrue(sa_reopen.is_session_erased(tenant_id=TENANT, session_id='sess-disk'))
                with self.assertRaisesRegex(Exception, 'handoff-session-erased'):
                    mh_reopen.list_handoffs(tenant_id=TENANT, owner_principal_id=USER_A, session_id='sess-disk')
            finally:
                sa_reopen.close()
                mh_reopen.close()


if __name__ == '__main__':
    unittest.main()
