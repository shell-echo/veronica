"""Stage 3 integration verification: TWO separate HTTP servers, real LogicalSecretRegistry, CTK, and cold restart.

Proves all Stage 3 acceptance criteria without shortcuts:
  1. Two genuinely separate HTTP server implementations:
     - `_ShellEchoProviderV1Server` (Shell Echo Provider API v1: `/v1/capabilities`, `/v1/sandboxes`,
       `argv[]`, `:terminate`, `/v1/operations/{id}/exec-result`)
     - `_MinimalIndependentNeutralServer` (independent third-party minimal neutral HTTP service:
       `/v1/manifest`, `/v1/workspaces`, `/v1/workspaces/{id}/exec`, `/v1/operations/{id}`, `DELETE /v1/workspaces/{id}`)
  2. Real `LogicalSecretRegistry` with separate `sandbox_api` and `sandbox_cleanup` logical secrets (`P2-01`).
  3. Real cold-restart reconciliation: closes SQLite store + discards adapter, opens fresh store & fresh
     adapter on the same DB file, verifies scope remains frozen until reconciled via `get_operation()` with
     zero duplicate command execution.
  4. HTTP 202 destroy (accepted without physical deletion receipt) fails CTK `fenced_destroy_cleanup` (`P0-03`/`P1-10`).
  5. Independent implementation upgrades in-place (`1.0.0 -> 1.1.0 -> 1.0.0`) with zero Veronica rebuild.
"""

from __future__ import annotations

import http.server
import json
from pathlib import Path
import secrets
import tempfile
import threading
import time
import unittest
from typing import Any, Dict, Tuple

from veronica.adapters.sandbox_boundary import SandboxBoundaryError
from veronica.adapters.sandbox_ctk import verify_sandbox_adapter
from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry, SafeEgressPolicy
from veronica.adapters.sandbox_provider_adapters import (
    NeutralHttpSandboxAdapter,
    SandboxFencingRejectedError,
    ShellEchoProviderAdapter,
    compute_exec_request_digest,
)
from veronica.adapters.sandbox_state_store import SandboxOperationFrozenError, SqliteSandboxStateStore


class _ShellEchoProviderServer:
    """Dedicated Shell Echo Provider API v1 HTTP server (`/v1/capabilities`, `/v1/sandboxes`, `argv[]`, `:terminate`)."""

    def __init__(self, *, api_token: str, cleanup_token: str, return_202_on_terminate: bool = False) -> None:
        self.api_token = api_token
        self.cleanup_token = cleanup_token
        self.return_202_on_terminate = return_202_on_terminate
        self.lock = threading.Lock()
        self.sandboxes: Dict[str, Dict[str, Any]] = {}
        self.create_idem: Dict[str, str] = {}
        self.ops: Dict[str, Dict[str, Any]] = {}
        self.exec_idem: Dict[str, str] = {}
        self.cleanup_receipts: Dict[str, Dict[str, Any]] = {}
        self._authority_runtime: Any = None
        self._issued_cleanup_auths: Dict[str, Dict[str, Any]] = {}

        srv = self

        def _verify_se_cleanup_auth(sid: str, cb_val: str, adm_val: str, eff_val: str) -> bool:
            if not (cb_val and adm_val and eff_val):
                return False
            with srv.lock:
                rec = srv._issued_cleanup_auths.get(cb_val)
            if rec is not None:
                return (
                    rec['workspace_id'] == sid
                    and rec['adm'] == adm_val
                    and rec['eff'] == eff_val
                    and not rec['revoked']
                    and float(rec['expires_at']) > time.time()
                )
            rt = srv._authority_runtime
            if rt is not None:
                st = rt._get_sandbox_state_store(create=False)
                if st is not None:
                    row = st._conn.execute(
                        'SELECT * FROM sandbox_cleanup_bindings WHERE cleanup_binding_id = ?',
                        (cb_val,),
                    ).fetchone()
                    if row is not None and (
                        str(row['status']) == 'active'
                        and float(row['revoked_at'] or 0.0) == 0.0
                        and float(row['expires_at'] or 0.0) > time.time()
                        and str(row['bp04_admission_ref']) == adm_val
                        and str(row['bp03_effect_auth_ref']) == eff_val
                    ):
                        if str(row['issued_by'] or '') == f'ctk-scope:{sid}':
                            return True
                        ob_m = st._conn.execute(
                            'SELECT 1 FROM sandbox_cleanup_obligations WHERE cleanup_binding_id = ? AND remote_workspace_id = ? LIMIT 1',
                            (cb_val, sid),
                        ).fetchone()
                        b_m = st._conn.execute(
                            'SELECT 1 FROM sandbox_bindings WHERE tenant_id = ? AND connection_id = ? AND remote_workspace_id = ? LIMIT 1',
                            (str(row['tenant_id']), str(row['connection_id']), sid),
                        ).fetchone()
                        if ob_m is not None or b_m is not None:
                            return True
            return False

        class _Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def _send(self, code: int, body: Any) -> None:
                raw = json.dumps(body).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _auth_ok(self, *, cleanup: bool = False) -> bool:
                expected = srv.cleanup_token if cleanup else srv.api_token
                if self.headers.get('Authorization') != f'Bearer {expected}':
                    self._send(401, {'error_code': 'unauthorized'})
                    return False
                return True

            def _json(self) -> Dict[str, Any]:
                n = int(self.headers.get('Content-Length', '0') or '0')
                return json.loads(self.rfile.read(n).decode('utf-8')) if n > 0 else {}

            def do_GET(self) -> None:
                path = self.path.split('?', 1)[0]
                parts = [p for p in path.split('/') if p]
                if (
                    len(parts) == 3
                    and parts[:2] == ['v1', 'operations']
                    and self.headers.get('Authorization') == f'Bearer {srv.cleanup_token}'
                ):
                    with srv.lock:
                        rcpt = srv.cleanup_receipts.get(parts[2])
                    if rcpt is None:
                        self._send(404, {'error_code': 'cleanup-receipt-not-found'})
                        return
                    self._send(200, rcpt)
                    return
                if not self._auth_ok():
                    return
                if path == '/v1/capabilities':
                    self._send(200, {
                        'provider_name': 'shell-echo-provider-v1',
                        'provider_version': '1.0.0',
                        'guarantee_tier': 'durable_dedup_exec',
                        'endpoint_fencing_supported': True,
                        'capabilities': [{'id': 'sandbox.exec'}, {'id': 'sandbox.files'}],
                    })
                    return
                if len(parts) == 3 and parts[:2] == ['v1', 'sandboxes']:
                    with srv.lock:
                        sb = srv.sandboxes.get(parts[2])
                    if sb is None:
                        self._send(404, {'error_code': 'sandbox-not-found'})
                        return
                    self._send(200, {'sandbox_id': parts[2], 'generation': sb['gen'], 'fencing_token': sb['fence'], 'status': 'active'})
                    return
                if len(parts) == 3 and parts[:2] == ['v1', 'operations']:
                    with srv.lock:
                        op = srv.ops.get(parts[2])
                    if op is None:
                        self._send(404, {'error_code': 'op-not-found'})
                        return
                    self._send(200, {
                        'operation_id': op['operation_id'],
                        'status': op['status'],
                        'request_digest': op['request_digest'],
                        'has_exec_result': True,
                    })
                    return
                if len(parts) == 4 and parts[:2] == ['v1', 'operations'] and parts[3] == 'exec-result':
                    with srv.lock:
                        op = srv.ops.get(parts[2])
                    if op is None:
                        self._send(404, {'error_code': 'op-not-found'})
                        return
                    self._send(200, op['exec_result'])
                    return
                self._send(404, {'error_code': 'not-found'})

            def do_POST(self) -> None:
                path = self.path.split('?', 1)[0]
                if path.endswith(':terminate'):
                    if not self._auth_ok(cleanup=True):
                        return
                    body = self._json()
                    sid = path[len('/v1/sandboxes/'):-len(':terminate')]
                    cb_val = str(body.get('cleanup_binding_id') or '').strip()
                    adm_val = str(body.get('bp04_admission_ref') or '').strip()
                    eff_val = str(body.get('bp03_effect_auth_ref') or '').strip()
                    if not _verify_se_cleanup_auth(sid, cb_val, adm_val, eff_val):
                        self._send(403, {'error_code': 'cleanup-authorization-rejected'})
                        return
                    fence = int(body.get('fencing_token') or 0)
                    with srv.lock:
                        sb = srv.sandboxes.get(sid)
                        if sb is None:
                            self._send(404, {'error_code': 'sandbox-not-found'})
                            return
                        if fence < sb['fence']:
                            self._send(409, {'error_code': 'fencing-token-stale'})
                            return
                        if srv.return_202_on_terminate:
                            self._send(202, {'operation_id': body.get('operation_id'), 'status': 'accepted'})
                            return
                        srv.sandboxes.pop(sid, None)
                        op_id = str(body.get('operation_id') or '')
                        rcpt = {
                            'sandbox_id': sid,
                            'operation_id': op_id,
                            'cleanup_binding_id': body.get('cleanup_binding_id') or '',
                            'generation': sb['gen'],
                            'fencing_token': fence,
                            'executor_identity': srv.base_url,
                            'verified_deleted': True,
                            'deletion_receipt_id': f'se_rcpt_{sid}',
                        }
                        if op_id:
                            srv.cleanup_receipts[op_id] = rcpt
                    self._send(200, rcpt)
                    return

                if not self._auth_ok():
                    return
                body = self._json()
                if path == '/v1/sandboxes':
                    idem = str(body.get('idempotency_key') or '')
                    fence = int(body.get('fencing_token') or 1)
                    with srv.lock:
                        if idem in srv.create_idem:
                            sid = srv.create_idem[idem]
                            sb = srv.sandboxes[sid]
                        else:
                            sid = f'se_sb_{len(srv.sandboxes) + 1}'
                            sb = {'gen': 1, 'fence': fence}
                            srv.sandboxes[sid] = sb
                            srv.create_idem[idem] = sid
                    self._send(202, {'sandbox_id': sid, 'generation': sb['gen'], 'fencing_token': sb['fence'], 'status': 'active'})
                    return

                parts = [p for p in path.split('/') if p]
                if len(parts) == 4 and parts[:2] == ['v1', 'sandboxes'] and parts[3] == 'exec':
                    sid = parts[2]
                    # Strictly enforce shell-echo/sandbox contract/schemas/exec-request.schema.json (additionalProperties: false)
                    allowed_keys = {
                        'operation_id', 'attempt_id', 'fencing_token', 'idempotency_key', 'request_digest',
                        'deadline_at', 'expected_generation', 'command', 'working_directory',
                        'result_retention_seconds', 'capture', 'environment', 'secret_reference_ids',
                        'secret_grant_id', 'secret_grant_digest', 'stdin_reference',
                    }
                    required_keys = {
                        'operation_id', 'attempt_id', 'fencing_token', 'idempotency_key', 'request_digest',
                        'deadline_at', 'expected_generation', 'command', 'working_directory',
                        'result_retention_seconds',
                    }
                    if not required_keys.issubset(body.keys()) or not set(body.keys()).issubset(allowed_keys):
                        self._send(400, {'error_code': 'exec-request-schema-violation'})
                        return
                    cmd_arr = body.get('command')
                    if (
                        not isinstance(cmd_arr, list)
                        or not cmd_arr
                        or any(not isinstance(x, str) or not x or '\n' in x or '\r' in x for x in cmd_arr)
                    ):
                        self._send(400, {'error_code': 'invalid-command-array'})
                        return
                    op_id = str(body.get('operation_id') or '')
                    idem = str(body.get('idempotency_key') or '')
                    digest = str(body.get('request_digest') or '')
                    fence = int(body.get('fencing_token') or 0)
                    with srv.lock:
                        sb = srv.sandboxes.get(sid)
                        if sb is None:
                            self._send(404, {'error_code': 'sandbox-not-found'})
                            return
                        if fence < sb['fence']:
                            self._send(409, {'error_code': 'fencing-token-stale'})
                            return
                        sb['fence'] = max(sb['fence'], fence)
                        if idem in srv.exec_idem:
                            prev_id = srv.exec_idem[idem]
                            prev = srv.ops[prev_id]
                            if prev['request_digest'] != digest:
                                self._send(409, {'error_code': 'idempotency-digest-conflict'})
                                return
                            self._send(200, {'operation_id': prev_id, 'deduplicated': True, 'exec_result': prev['exec_result']})
                            return
                        res = {'exit_code': 0, 'timed_out': False, 'stdout': 'se-argv-ok', 'stderr': ''}
                        srv.ops[op_id] = {'operation_id': op_id, 'status': 'completed', 'request_digest': digest, 'exec_result': res}
                        srv.exec_idem[idem] = op_id
                    self._send(200, {'operation_id': op_id, 'deduplicated': False, 'exec_result': res})
                    return
                self._send(404, {'error_code': 'not-found'})

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
        self.port = self.server.server_address[1]
        self.base_url = f'http://127.0.0.1:{self.port}'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def bind_authority_runtime(self, runtime: Any) -> None:
        self._authority_runtime = runtime

    def issue_valid(self, ws_id: str, *, ttl_seconds: float = 300.0) -> Tuple[str, str, str]:
        cb = f'clnb_{secrets.token_hex(12)}'
        tag = secrets.token_hex(6)
        adm = f'bp04:adm:acme:se:r1:{tag}'
        eff = f'bp03:eff:acme:se:r1:{tag}:{secrets.token_hex(6)}'
        with self.lock:
            self._issued_cleanup_auths[cb] = {
                'workspace_id': ws_id, 'adm': adm, 'eff': eff,
                'revoked': False, 'expires_at': time.time() + float(ttl_seconds),
            }
        return cb, adm, eff

    def issue_revoked(self, ws_id: str) -> Tuple[str, str, str]:
        cb, adm, eff = self.issue_valid(ws_id, ttl_seconds=300.0)
        with self.lock:
            self._issued_cleanup_auths[cb]['revoked'] = True
        return cb, adm, eff

    def issue_expired(self, ws_id: str) -> Tuple[str, str, str]:
        return self.issue_valid(ws_id, ttl_seconds=-10.0)

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class _MinimalIndependentNeutralServer:
    """Completely separate minimal third-party HTTP sandbox (zero slots, zero Python, zero `/mnt/user-data`)."""

    def __init__(self, *, api_token: str, cleanup_token: str, enforce_fencing: bool = True) -> None:
        self.api_token = api_token
        self.cleanup_token = cleanup_token
        self.enforce_fencing = enforce_fencing
        self.version = '1.0.0'
        self.drop_next_exec_response = False
        self.exec_runs = 0
        self.lock = threading.Lock()
        self.ws_map: Dict[str, Dict[str, Any]] = {}
        self.idem_ws: Dict[str, str] = {}
        self.op_ledger: Dict[str, Dict[str, Any]] = {}
        self.idem_op: Dict[str, str] = {}
        self.cleanup_receipts: Dict[tuple[str, str], Dict[str, Any]] = {}
        self._authority_runtime: Any = None
        self._issued_cleanup_auths: Dict[str, Dict[str, Any]] = {}

        srv = self

        def _verify_min_cleanup_auth(wid: str, cb_val: str, adm_val: str, eff_val: str) -> bool:
            if not (cb_val and adm_val and eff_val):
                return False
            with srv.lock:
                rec = srv._issued_cleanup_auths.get(cb_val)
            if rec is not None:
                return (
                    rec['workspace_id'] == wid
                    and rec['adm'] == adm_val
                    and rec['eff'] == eff_val
                    and not rec['revoked']
                    and float(rec['expires_at']) > time.time()
                )
            rt = srv._authority_runtime
            if rt is not None:
                st = rt._get_sandbox_state_store(create=False)
                if st is not None:
                    row = st._conn.execute(
                        'SELECT * FROM sandbox_cleanup_bindings WHERE cleanup_binding_id = ?',
                        (cb_val,),
                    ).fetchone()
                    if row is not None and (
                        str(row['status']) == 'active'
                        and float(row['revoked_at'] or 0.0) == 0.0
                        and float(row['expires_at'] or 0.0) > time.time()
                        and str(row['bp04_admission_ref']) == adm_val
                        and str(row['bp03_effect_auth_ref']) == eff_val
                    ):
                        if str(row['issued_by'] or '') == f'ctk-scope:{wid}':
                            return True
                        ob_m = st._conn.execute(
                            'SELECT 1 FROM sandbox_cleanup_obligations WHERE cleanup_binding_id = ? AND remote_workspace_id = ? LIMIT 1',
                            (cb_val, wid),
                        ).fetchone()
                        b_m = st._conn.execute(
                            'SELECT 1 FROM sandbox_bindings WHERE tenant_id = ? AND connection_id = ? AND remote_workspace_id = ? LIMIT 1',
                            (str(row['tenant_id']), str(row['connection_id']), wid),
                        ).fetchone()
                        if ob_m is not None or b_m is not None:
                            return True
            return False

        class _MinHandler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                return

            def _reply(self, code: int, obj: Any) -> None:
                data = json.dumps(obj).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _verify(self, *, cleanup: bool = False) -> bool:
                tok = srv.cleanup_token if cleanup else srv.api_token
                if self.headers.get('Authorization') != f'Bearer {tok}':
                    self._reply(401, {'error': 'unauthorized'})
                    return False
                return True

            def _body(self) -> Dict[str, Any]:
                sz = int(self.headers.get('Content-Length', '0') or '0')
                return json.loads(self.rfile.read(sz).decode('utf-8')) if sz > 0 else {}

            def do_GET(self) -> None:
                path = self.path.split('?', 1)[0]
                segs = [p for p in path.split('/') if p]
                if len(segs) == 5 and segs[:2] == ['v1', 'workspaces'] and segs[3] == 'cleanup-receipts':
                    if not self._verify(cleanup=True):
                        return
                    with srv.lock:
                        rcpt = srv.cleanup_receipts.get((segs[2], segs[4]))
                    if rcpt is None:
                        self._reply(404, {'error': 'cleanup-receipt-not-found'})
                        return
                    self._reply(200, rcpt)
                    return
                if not self._verify():
                    return
                if path == '/v1/manifest':
                    doc: Dict[str, Any] = {
                        'provider_name': 'independent-minimal-sandbox',
                        'provider_version': srv.version,
                        'guarantee_tier': 'durable_dedup_exec',
                        'endpoint_fencing_supported': srv.enforce_fencing,
                        'profiles': ['workspace', 'exec'],
                    }
                    if srv.version == '1.1.0':
                        doc['extensions'] = ['warm-pool-v1']
                    self._reply(200, doc)
                    return
                if len(segs) == 3 and segs[:2] == ['v1', 'workspaces']:
                    with srv.lock:
                        rec = srv.ws_map.get(segs[2])
                    if rec is None:
                        self._reply(404, {'error': 'workspace-not-found'})
                        return
                    self._reply(200, {'workspace_id': segs[2], 'generation': rec['gen'], 'fencing_token': rec['fence'], 'status': 'active'})
                    return
                if len(segs) == 3 and segs[:2] == ['v1', 'operations']:
                    with srv.lock:
                        op = srv.op_ledger.get(segs[2])
                    if op is None:
                        self._reply(404, {'error': 'operation-not-found'})
                        return
                    self._reply(200, op)
                    return
                self._reply(404, {'error': 'unknown-route'})

            def do_POST(self) -> None:
                if not self._verify():
                    return
                path = self.path.split('?', 1)[0]
                body = self._body()
                if path == '/v1/workspaces':
                    idem = str(body.get('idempotency_key') or '')
                    fence = int(body.get('fencing_token') or 1)
                    with srv.lock:
                        if idem in srv.idem_ws:
                            wid = srv.idem_ws[idem]
                            rec = srv.ws_map[wid]
                        else:
                            wid = f'min_ws_{len(srv.ws_map) + 1}'
                            rec = {'gen': 1, 'fence': fence}
                            srv.ws_map[wid] = rec
                            srv.idem_ws[idem] = wid
                    self._reply(201, {'workspace_id': wid, 'generation': rec['gen'], 'fencing_token': rec['fence'], 'status': 'active'})
                    return
                segs = [p for p in path.split('/') if p]
                if len(segs) == 4 and segs[:2] == ['v1', 'workspaces'] and segs[3] == 'exec':
                    wid = segs[2]
                    op_id = str(body.get('operation_id') or '')
                    idem = str(body.get('idempotency_key') or '')
                    digest = str(body.get('request_digest') or '')
                    fence = int(body.get('fencing_token') or 0)
                    cmd = str(body.get('command') or '')
                    with srv.lock:
                        rec = srv.ws_map.get(wid)
                        if rec is None:
                            self._reply(404, {'error': 'workspace-not-found'})
                            return
                        if srv.enforce_fencing and fence < rec['fence']:
                            self._reply(409, {'error': 'fencing-token-stale'})
                            return
                        rec['fence'] = max(rec['fence'], fence)
                        if idem in srv.idem_op:
                            prev_id = srv.idem_op[idem]
                            prev = srv.op_ledger[prev_id]
                            if prev['request_digest'] != digest:
                                self._reply(409, {'error': 'idempotency-digest-conflict'})
                                return
                            self._reply(200, {'operation_id': prev_id, 'deduplicated': True, 'result': prev['result']})
                            return
                        srv.exec_runs += 1
                        res = {'exit_code': 0, 'timed_out': False, 'stdout': f'min:{cmd}:{srv.version}', 'stderr': ''}
                        srv.op_ledger[op_id] = {'operation_id': op_id, 'status': 'completed', 'request_digest': digest, 'result': res}
                        srv.idem_op[idem] = op_id
                        if srv.drop_next_exec_response:
                            srv.drop_next_exec_response = False
                            self.connection.close()
                            return
                    self._reply(200, {'operation_id': op_id, 'deduplicated': False, 'result': res})
                    return
                self._reply(404, {'error': 'unknown-route'})

            def do_DELETE(self) -> None:
                if not self._verify(cleanup=True):
                    return
                segs = [p for p in self.path.split('?', 1)[0].split('/') if p]
                if len(segs) == 3 and segs[:2] == ['v1', 'workspaces']:
                    wid = segs[2]
                    cb_val = str(self.headers.get('X-Veronica-Cleanup-Binding-Id') or '').strip()
                    adm_val = str(self.headers.get('X-Veronica-Admission-Ref') or '').strip()
                    eff_val = str(self.headers.get('X-Veronica-Effect-Auth-Ref') or '').strip()
                    if not _verify_min_cleanup_auth(wid, cb_val, adm_val, eff_val):
                        self._reply(403, {'error': 'cleanup-authorization-rejected'})
                        return
                    fence = int(self.headers.get('X-Veronica-Fencing-Token') or '0')
                    with srv.lock:
                        rec = srv.ws_map.get(wid)
                        if rec is None:
                            self._reply(404, {'error': 'workspace-not-found'})
                            return
                        if srv.enforce_fencing and fence < rec['fence']:
                            self._reply(409, {'error': 'fencing-token-stale'})
                            return
                        srv.ws_map.pop(wid, None)
                        op_id = str(self.headers.get('X-Veronica-Operation-Id') or '')
                        rcpt = {
                            'workspace_id': wid,
                            'operation_id': op_id,
                            'cleanup_binding_id': self.headers.get('X-Veronica-Cleanup-Binding-Id') or '',
                            'generation': rec['gen'],
                            'fencing_token': fence,
                            'executor_identity': srv.base_url,
                            'verified_deleted': True,
                            'deletion_receipt_id': f'min_rcpt_{wid}',
                        }
                        if op_id:
                            srv.cleanup_receipts[(wid, op_id)] = rcpt
                    self._reply(200, rcpt)
                    return
                self._reply(404, {'error': 'unknown-route'})

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _MinHandler)
        self.port = self.server.server_address[1]
        self.base_url = f'http://127.0.0.1:{self.port}'
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def bind_authority_runtime(self, runtime: Any) -> None:
        self._authority_runtime = runtime

    def issue_valid(self, ws_id: str, *, ttl_seconds: float = 300.0) -> Tuple[str, str, str]:
        cb = f'clnb_{secrets.token_hex(12)}'
        tag = secrets.token_hex(6)
        adm = f'bp04:adm:acme:min:r1:{tag}'
        eff = f'bp03:eff:acme:min:r1:{tag}:{secrets.token_hex(6)}'
        with self.lock:
            self._issued_cleanup_auths[cb] = {
                'workspace_id': ws_id, 'adm': adm, 'eff': eff,
                'revoked': False, 'expires_at': time.time() + float(ttl_seconds),
            }
        return cb, adm, eff

    def issue_revoked(self, ws_id: str) -> Tuple[str, str, str]:
        cb, adm, eff = self.issue_valid(ws_id, ttl_seconds=300.0)
        with self.lock:
            self._issued_cleanup_auths[cb]['revoked'] = True
        return cb, adm, eff

    def issue_expired(self, ws_id: str) -> Tuple[str, str, str]:
        return self.issue_valid(ws_id, ttl_seconds=-10.0)

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class TestStage3DualAdaptersAndCtk(unittest.TestCase):
    def test_two_independent_servers_pass_ctk_with_real_secret_registry_and_202_or_unfenced_fails_closed(self) -> None:
        reg = LogicalSecretRegistry()

        # 1. Shell Echo Provider API v1 with REAL purpose-separated LogicalSecretRegistry (P2-01)
        se_srv = _ShellEchoProviderServer(api_token='se-api-secret', cleanup_token='se-cleanup-secret')
        se_srv.start()
        self.addCleanup(se_srv.stop)
        reg.register_secret('se-api', tenant_id='acme', service_identity=se_srv.base_url, purpose='sandbox_api', auth_mode='bearer', secret_value='se-api-secret')
        reg.register_secret('se-cln', tenant_id='acme', service_identity=se_srv.base_url, purpose='sandbox_cleanup', auth_mode='bearer', secret_value='se-cleanup-secret')

        se_policy = SafeEgressPolicy(allowed_schemes=('http',), allowed_ports=(se_srv.port,), allow_loopback_hosts=('127.0.0.1',))
        # Cross-purpose secret isolation check: without cleanup_logical_secret_id, destroy fails closed!
        se_no_cleanup = ShellEchoProviderAdapter(
            base_url=se_srv.base_url, egress_policy=se_policy, tenant_id='acme',
            service_identity=se_srv.base_url, secret_resolver=reg, logical_secret_id='se-api',
        )
        with self.assertRaises(PermissionError):
            se_no_cleanup.destroy_workspace('se_sb_1', expected_generation=1, fencing_token=1, operation_id='op', cleanup_binding_id='cb')

        se_adapter = ShellEchoProviderAdapter(
            base_url=se_srv.base_url, egress_policy=se_policy, tenant_id='acme',
            service_identity=se_srv.base_url, secret_resolver=reg,
            logical_secret_id='se-api', cleanup_logical_secret_id='se-cln',
        )
        se_report = verify_sandbox_adapter(se_adapter, cleanup_auth_fixture=se_srv)
        self.assertTrue(se_report.all_required_passed, se_report.to_dict())
        self.assertTrue(se_report.endpoint_fencing_proven)
        self.assertEqual(se_report.observed_guarantee_tier, 'durable_dedup_exec')
        self.assertEqual(se_report.observed_qualification_candidate, 'ha_production_candidate_pending_formal_admission')
        self.assertFalse(se_report.to_dict()['formal_admission_granted'])

        # 2. HTTP 202 on terminate (accepted only, no physical deletion receipt) MUST fail CTK (P0-03/P1-10)
        se_202 = _ShellEchoProviderServer(api_token='se-api-202', cleanup_token='se-cln-202', return_202_on_terminate=True)
        se_202.start()
        self.addCleanup(se_202.stop)
        reg.register_secret('se202-api', tenant_id='acme', service_identity=se_202.base_url, purpose='sandbox_api', auth_mode='bearer', secret_value='se-api-202')
        reg.register_secret('se202-cln', tenant_id='acme', service_identity=se_202.base_url, purpose='sandbox_cleanup', auth_mode='bearer', secret_value='se-cln-202')
        se_202_adapter = ShellEchoProviderAdapter(
            base_url=se_202.base_url,
            egress_policy=SafeEgressPolicy(allowed_schemes=('http',), allowed_ports=(se_202.port,), allow_loopback_hosts=('127.0.0.1',)),
            tenant_id='acme', service_identity=se_202.base_url, secret_resolver=reg,
            logical_secret_id='se202-api', cleanup_logical_secret_id='se202-cln',
        )
        rep_202 = verify_sandbox_adapter(se_202_adapter, cleanup_auth_fixture=se_202)
        self.assertFalse(rep_202.all_required_passed)
        self.assertEqual(rep_202.observed_qualification_candidate, 'offline_evaluation_only')

        # 3. Independent Minimal Neutral HTTP Server with REAL LogicalSecretRegistry
        min_srv = _MinimalIndependentNeutralServer(api_token='min-api-secret', cleanup_token='min-cln-secret', enforce_fencing=True)
        min_srv.start()
        self.addCleanup(min_srv.stop)
        reg.register_secret('min-api', tenant_id='acme', service_identity=min_srv.base_url, purpose='sandbox_api', auth_mode='bearer', secret_value='min-api-secret')
        reg.register_secret('min-cln', tenant_id='acme', service_identity=min_srv.base_url, purpose='sandbox_cleanup', auth_mode='bearer', secret_value='min-cln-secret')
        min_adapter = NeutralHttpSandboxAdapter(
            base_url=min_srv.base_url,
            egress_policy=SafeEgressPolicy(allowed_schemes=('http',), allowed_ports=(min_srv.port,), allow_loopback_hosts=('127.0.0.1',)),
            tenant_id='acme', service_identity=min_srv.base_url, secret_resolver=reg,
            logical_secret_id='min-api', cleanup_logical_secret_id='min-cln',
        )
        min_report = verify_sandbox_adapter(min_adapter, cleanup_auth_fixture=min_srv)
        self.assertTrue(min_report.all_required_passed, min_report.to_dict())
        self.assertTrue(min_report.endpoint_fencing_proven)
        self.assertEqual(min_report.observed_qualification_candidate, 'ha_production_candidate_pending_formal_admission')

        # 4. Unfenced provider fails CTK fencing check -> offline_evaluation_only
        u_srv = _MinimalIndependentNeutralServer(api_token='u-api', cleanup_token='u-cln', enforce_fencing=False)
        u_srv.start()
        self.addCleanup(u_srv.stop)
        reg.register_secret('u-api', tenant_id='acme', service_identity=u_srv.base_url, purpose='sandbox_api', auth_mode='bearer', secret_value='u-api')
        reg.register_secret('u-cln', tenant_id='acme', service_identity=u_srv.base_url, purpose='sandbox_cleanup', auth_mode='bearer', secret_value='u-cln')
        u_adapter = NeutralHttpSandboxAdapter(
            base_url=u_srv.base_url,
            egress_policy=SafeEgressPolicy(allowed_schemes=('http',), allowed_ports=(u_srv.port,), allow_loopback_hosts=('127.0.0.1',)),
            tenant_id='acme', service_identity=u_srv.base_url, secret_resolver=reg,
            logical_secret_id='u-api', cleanup_logical_secret_id='u-cln',
        )
        u_report = verify_sandbox_adapter(u_adapter, cleanup_auth_fixture=u_srv)
        self.assertFalse(u_report.endpoint_fencing_proven)
        self.assertEqual(u_report.observed_qualification_candidate, 'offline_evaluation_only')

    def test_true_cold_restart_reconciliation_and_inplace_upgrade_rollback(self) -> None:
        srv = _MinimalIndependentNeutralServer(api_token='r-api', cleanup_token='r-cln', enforce_fencing=True)
        srv.start()
        self.addCleanup(srv.stop)
        reg = LogicalSecretRegistry()
        reg.register_secret('r-api', tenant_id='acme', service_identity=srv.base_url, purpose='sandbox_api', auth_mode='bearer', secret_value='r-api')
        reg.register_secret('r-cln', tenant_id='acme', service_identity=srv.base_url, purpose='sandbox_cleanup', auth_mode='bearer', secret_value='r-cln')
        policy = SafeEgressPolicy(allowed_schemes=('http',), allowed_ports=(srv.port,), allow_loopback_hosts=('127.0.0.1',))

        with tempfile.TemporaryDirectory() as td:
            db_file = Path(td) / 'state.sqlite'
            # Process 1: allocate, dispatch command, response dropped -> persist outcome_unknown, then SHUT DOWN store!
            store1 = SqliteSandboxStateStore(db_file)
            adapter1 = NeutralHttpSandboxAdapter(
                base_url=srv.base_url, egress_policy=policy, tenant_id='acme',
                service_identity=srv.base_url, secret_resolver=reg,
                logical_secret_id='r-api', cleanup_logical_secret_id='r-cln',
            )
            binding1, _ = store1.claim_or_get_binding(
                tenant_id='acme', session_id='sess-rec', connection_id='conn-min', connection_revision=1,
                adapter_kind='neutral_http', approved_profiles=['workspace', 'exec'],
                network_policy_ref='isolated', guarantee_tier='durable_dedup_exec', endpoint_fencing_proven=True,
            )
            ws = adapter1.create_workspace(
                allocation_id=binding1['binding_id'], idempotency_key=binding1['binding_id'],
                fencing_token=binding1['fencing_token'], profiles=['workspace', 'exec'],
            )
            store1.update_binding_state(
                tenant_id='acme', session_id='sess-rec', new_state='active',
                expected_allocation_gen=binding1['allocation_gen'], remote_workspace_id=ws['remote_workspace_id'],
            )
            cmd = 'touch /workspace/only-once.txt'
            digest = compute_exec_request_digest(command=cmd, cwd=None, timeout_seconds=15)
            op1, _ = store1.begin_operation_intent(
                tenant_id='acme', session_id='sess-rec', request_ref='turn-1:call-1',
                binding_id=binding1['binding_id'], allocation_gen=binding1['allocation_gen'],
                fencing_token=binding1['fencing_token'], operation_kind='sandbox.exec', args_digest=digest,
            )
            srv.drop_next_exec_response = True
            with self.assertRaises(SandboxBoundaryError):
                adapter1.submit_exec(
                    ws['remote_workspace_id'], operation_id=op1['operation_id'], attempt_id='att-1',
                    idempotency_key=op1['operation_id'], request_digest=digest,
                    expected_generation=1, fencing_token=binding1['fencing_token'],
                    command=cmd, timeout_seconds=15,
                )
            store1.record_operation_outcome(
                operation_id=op1['operation_id'], status='outcome_unknown',
                remote_operation_id=op1['operation_id'], error_code='response-dropped',
            )
            store1.close()  # Simulate Process 1 termination!
            self.assertEqual(srv.exec_runs, 1)

            # Process 2: brand-new store & brand-new adapter after cold restart!
            store2 = SqliteSandboxStateStore(db_file)
            self.addCleanup(store2.close)
            adapter2 = NeutralHttpSandboxAdapter(
                base_url=srv.base_url, egress_policy=policy, tenant_id='acme',
                service_identity=srv.base_url, secret_resolver=reg,
                logical_secret_id='r-api', cleanup_logical_secret_id='r-cln',
            )
            reloaded_binding = store2.get_binding(tenant_id='acme', session_id='sess-rec')
            assert reloaded_binding is not None
            # Scope MUST still be frozen after cold restart!
            with self.assertRaises(SandboxOperationFrozenError):
                store2.begin_operation_intent(
                    tenant_id='acme', session_id='sess-rec', request_ref='turn-2:after-restart',
                    binding_id=reloaded_binding['binding_id'], allocation_gen=reloaded_binding['allocation_gen'],
                    fencing_token=reloaded_binding['fencing_token'], operation_kind='sandbox.exec', args_digest='sha256:x',
                )
            # Reconcile from fresh adapter via get_operation() -> ZERO duplicate execution
            reconciled = adapter2.get_operation(op1['operation_id'])
            self.assertEqual(reconciled['status'], 'completed')
            self.assertEqual(reconciled['request_digest'], digest)
            self.assertEqual(srv.exec_runs, 1)
            store2.reconcile_operation(
                operation_id=op1['operation_id'], reconciled_by='reconciler:proc2',
                observed_status='completed', note='reconciled after cold restart',
                result_payload=reconciled['exec'],
            )

            # In-place upgrade 1.0.0 -> 1.1.0 and rollback -> 1.0.0
            srv.version = '1.1.0'
            self.assertEqual(adapter2.manifest()['provider_version'], '1.1.0')
            res_up = adapter2.submit_exec(
                reloaded_binding['remote_workspace_id'], operation_id='op-up', attempt_id='att-1',
                idempotency_key='op-up', request_digest=compute_exec_request_digest(command='echo up', cwd=None, timeout_seconds=15),
                expected_generation=1, fencing_token=reloaded_binding['fencing_token'], command='echo up', timeout_seconds=15,
            )
            self.assertIn('1.1.0', res_up['stdout'])

            srv.version = '1.0.0'
            self.assertEqual(adapter2.manifest()['provider_version'], '1.0.0')
            with self.assertRaises(SandboxFencingRejectedError):
                adapter2.submit_exec(
                    reloaded_binding['remote_workspace_id'], operation_id='op-stale', attempt_id='att-1',
                    idempotency_key='op-stale', request_digest=compute_exec_request_digest(command='echo x', cwd=None, timeout_seconds=15),
                    expected_generation=1, fencing_token=0, command='echo x', timeout_seconds=15,
                )


if __name__ == '__main__':
    unittest.main()
