"""End-to-end acceptance suite for sandbox lifecycle, capability governance, concurrency, DR-09 cleanup, and neutral parity."""

from __future__ import annotations

import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import sqlite3
import tempfile
import threading
import time
import unittest
from typing import Any, Dict, List, Mapping, Optional, Tuple
from unittest.mock import patch

from veronica.adapters import StaticTenantRbacPolicy
from veronica.adapters.sandbox_boundary import (
    SandboxBoundaryError,
    SandboxObservationPort,
    SandboxRecordingPort,
    ShellEchoSandboxAdapter,
    UnconfiguredSandboxAdapter,
    derive_sandbox_workspace_id,
)
from veronica.adapters.sandbox_ctk import verify_sandbox_adapter
from veronica.adapters.sandbox_egress_boundary import LogicalSecretRegistry, SafeEgressPolicy
from veronica.adapters.sandbox_provider_adapters import NeutralHttpSandboxAdapter
from veronica.adapters.sandbox_state_store import (
    SandboxOperationFrozenError,
    SandboxStateConflictError,
    SqliteSandboxStateStore,
)
from veronica.adapters.sandbox_tools import build_autonomous_tool_dispatcher
from veronica.computer_store import ComputerTimelineStore
from veronica.sandbox_contract import (
    UINT64_MAX,
    format_uint64_text,
    normalize_capability_catalog,
    parse_uint64_text,
    requires_hitl_approval,
    resolve_operation_mapping,
)
from veronica.sandbox_maintenance import SandboxMaintenanceCoordinator, classify_failed_computer_path
from veronica.tenant_runtime import MultiTenantPlatformRuntime


class _RichStubSandbox(UnconfiguredSandboxAdapter):
    """In-memory composable sandbox stub supporting capabilities, exec, files, live connections, recordings, and hibernation."""

    def __init__(
        self,
        *,
        capabilities: Optional[List[Dict[str, Any]]] = None,
        default_network_policy_ref: Optional[str] = 'isolated',
    ) -> None:
        self._caps: List[Dict[str, Any]] = list(
            capabilities
            if capabilities is not None
            else [
                {'id': 'coding', 'enabled': True, 'category': 'runtime', 'adapter': 'exec'},
                {'id': 'office', 'enabled': True, 'category': 'document', 'adapter': 'exec'},
                {'id': 'full', 'enabled': True, 'category': 'gui', 'adapter': 'exec'},
                {'id': 'browser', 'enabled': True, 'category': 'gui', 'adapter': 'browser'},
                {'id': 'desktop', 'enabled': True, 'category': 'gui', 'adapter': 'desktop'},
            ]
        )
        self.default_network_policy_ref = default_network_policy_ref
        self.workspaces: Dict[str, Dict[str, Any]] = {}
        self.deleted_workspaces: set[str] = set()
        self.hibernated: Dict[str, int] = {}
        self.files: Dict[Tuple[str, str], bytes] = {}
        self.recordings: Dict[str, Dict[str, Any]] = {}
        self.deleted_recordings: set[str] = set()
        self.grants: Dict[str, Dict[str, Any]] = {}
        self.connections: Dict[str, Dict[str, Any]] = {}
        self.calls: List[Tuple[str, Any]] = []
        self.fail_create_with: Optional[SandboxBoundaryError] = None
        self.fail_hydrate_with: Optional[SandboxBoundaryError] = None
        self.fail_destroy_with: Optional[SandboxBoundaryError] = None
        self.fail_delete_recording_with: Optional[SandboxBoundaryError] = None
        self.create_barrier: Optional[threading.Barrier] = None
        self.include_owner_metadata: bool = True
        self._hib_seq = 0
        self._rec_seq = 0
        self._grant_seq = 0
        self._conn_seq = 0
        self._lock = threading.Lock()

    def provider_name(self) -> str:
        return 'rich-stub-composable'

    def is_configured(self) -> bool:
        return True

    def health(self) -> Dict[str, Any]:
        return {'provider': self.provider_name(), 'configured': True, 'reachable': True}

    def list_capabilities(self) -> List[Dict[str, Any]]:
        self.calls.append(('list_capabilities', None))
        return [dict(c) for c in self._caps]

    def create_workspace(
        self,
        workspace_id: str,
        capabilities: List[str],
        *,
        network_policy_ref: Optional[str] = None,
    ) -> Dict[str, Any]:
        self.calls.append(('create_workspace', (workspace_id, list(capabilities), network_policy_ref)))
        if self.create_barrier is not None:
            try:
                self.create_barrier.wait(timeout=5.0)
            except threading.BrokenBarrierError:
                pass
        if self.fail_create_with is not None:
            raise self.fail_create_with
        with self._lock:
            if workspace_id in self.workspaces:
                raise SandboxBoundaryError(409, 'sandbox-workspace-already-exists', 'already exists')
            doc: Dict[str, Any] = {
                'id': workspace_id,
                'slots': [{'capability': c} for c in capabilities],
                'network_policy_ref': network_policy_ref if network_policy_ref is not None else (self.default_network_policy_ref or ''),
                'generation': 1,
            }
            if self.include_owner_metadata and workspace_id == derive_sandbox_workspace_id('acme', 's1'):
                doc['owner_tenant_id'] = 'acme'
                doc['owner_session_id'] = 's1'
            self.workspaces[workspace_id] = doc
            self.hibernated.pop(workspace_id, None)
            self.deleted_workspaces.discard(workspace_id)
            return dict(doc)

    def inspect_workspace(self, workspace_id: str) -> Dict[str, Any]:
        self.calls.append(('inspect_workspace', workspace_id))
        with self._lock:
            ws = self.workspaces.get(workspace_id)
            if ws is None:
                if workspace_id in self.deleted_workspaces:
                    return {'id': workspace_id, 'state': 'deleted'}
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            return dict(ws)

    def ensure_capability(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        if_match: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ) -> Dict[str, Any]:
        self.calls.append(('ensure_capability', (workspace_id, capability, access_mode, timeout_seconds)))
        with self._lock:
            ws = self.workspaces.get(workspace_id)
            if ws is None:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            if not any(s.get('capability') == capability for s in ws['slots']):
                ws['slots'].append({'capability': capability})
            return {'workspace_id': workspace_id, 'capability': capability, 'attached': True}

    def detach_capability(self, workspace_id: str, capability: str, *, if_match: Optional[str] = None) -> Dict[str, Any]:
        self.calls.append(('detach_capability', (workspace_id, capability)))
        with self._lock:
            ws = self.workspaces.get(workspace_id)
            if ws is None:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            ws['slots'] = [s for s in ws['slots'] if s.get('capability') != capability]
            return {'workspace_id': workspace_id, 'capability': capability, 'detached': True}

    def exec_in_workspace(
        self,
        workspace_id: str,
        command: str,
        *,
        capability: Optional[str] = None,
        cwd: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        if_match: Optional[str] = None,
    ) -> Dict[str, Any]:
        self.calls.append(('exec_in_workspace', (workspace_id, capability, command[:40])))
        with self._lock:
            if workspace_id not in self.workspaces:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
        return {'capability': capability or 'coding', 'result': {'exit_code': 0, 'stdout': f'ran:{capability or "coding"}', 'stderr': ''}}

    def execute_workspace_python(
        self,
        workspace_id: str,
        code: str,
        *,
        capability: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
    ) -> Dict[str, Any]:
        self.calls.append(('execute_workspace_python', (workspace_id, capability)))
        with self._lock:
            if workspace_id not in self.workspaces:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
        return {'capability': capability or 'coding', 'exit_code': 0, 'stdout': '2', 'stderr': ''}

    def list_workspace_files(self, workspace_id: str, *, path: str = '/mnt/user-data/workspace') -> Dict[str, Any]:
        self.calls.append(('list_workspace_files', (workspace_id, path)))
        with self._lock:
            if workspace_id not in self.workspaces:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            entries = [
                {'name': p.rsplit('/', 1)[-1], 'path': p, 'is_dir': False, 'size': len(b)}
                for (w, p), b in self.files.items()
                if w == workspace_id and p.startswith(path.rstrip('/') + '/')
            ]
        return {'path': path, 'exists': True, 'is_dir': True, 'entries': entries}

    def read_workspace_file(self, workspace_id: str, path: str, *, max_bytes: int = 262144) -> Dict[str, Any]:
        self.calls.append(('read_workspace_file', (workspace_id, path)))
        with self._lock:
            if workspace_id not in self.workspaces:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            data = self.files.get((workspace_id, path))
            if data is None:
                raise SandboxBoundaryError(404, 'sandbox-file-not-found', 'missing file')
        return {'path': path, 'size': len(data), 'is_text': True, 'content': data.decode('utf-8'), 'truncated': False}

    def write_workspace_file(self, workspace_id: str, path: str, content_bytes: bytes) -> Dict[str, Any]:
        self.calls.append(('write_workspace_file', (workspace_id, path, len(content_bytes))))
        with self._lock:
            if workspace_id not in self.workspaces:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            self.files[(workspace_id, path)] = bytes(content_bytes)
        return {'path': path, 'size': len(content_bytes)}

    def issue_slot_grant(
        self,
        workspace_id: str,
        capability: str,
        *,
        access_mode: Optional[str] = None,
        auto_attach: bool = True,
    ) -> Dict[str, Any]:
        self.calls.append(('issue_slot_grant', (workspace_id, capability, access_mode)))
        with self._lock:
            if workspace_id not in self.workspaces:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            self._grant_seq += 1
            gid = f'sg-{self._grant_seq}'
            self.grants[gid] = {'grant_id': gid, 'workspace_id': workspace_id, 'capability': capability}
            return {'grant_id': gid, 'capability': capability, 'access_mode': access_mode or 'view', 'expires_at': time.time() + 300.0}

    def revoke_grant(self, grant_id: str) -> Dict[str, Any]:
        self.calls.append(('revoke_grant', grant_id))
        with self._lock:
            if grant_id not in self.grants:
                raise SandboxBoundaryError(404, 'sandbox-grant-not-found', 'not found')
            self.grants.pop(grant_id, None)
        return {'grant_id': grant_id, 'revoked': True}

    def destroy_workspace(self, workspace_id: str, *, if_match: Optional[str] = None) -> Dict[str, Any]:
        self.calls.append(('destroy_workspace', workspace_id))
        if self.fail_destroy_with is not None:
            raise self.fail_destroy_with
        with self._lock:
            if workspace_id not in self.workspaces and workspace_id not in self.hibernated:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            self.workspaces.pop(workspace_id, None)
            self.hibernated.pop(workspace_id, None)
        return {'workspace_id': workspace_id, 'destroyed': True}

    # Observation port methods
    def issue_live_connection(self, workspace_id: str, slot: str, **kw: Any) -> Dict[str, Any]:
        self.calls.append(('issue_live_connection', (workspace_id, slot, kw.get('access_mode'))))
        with self._lock:
            if workspace_id not in self.workspaces:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            self._conn_seq += 1
            cid = f'conn-{self._conn_seq}'
            self.connections[cid] = {'connection_id': cid, 'workspace_id': workspace_id, 'slot': slot}
            return {'connection_id': cid, 'ticket': f'tk-{cid}', 'slot': slot, 'access_mode': kw.get('access_mode', 'view')}

    def revoke_live_connection(self, connection_id: str) -> Dict[str, Any]:
        self.calls.append(('revoke_live_connection', connection_id))
        with self._lock:
            self.connections.pop(connection_id, None)
        return {'connection_id': connection_id, 'revoked': True}

    def acquire_control_lease(self, workspace_id: str, slot: str, **kw: Any) -> Dict[str, Any]:
        return {'control_lease_id': 'cl-1', 'expires_at': time.time() + 30.0}

    def renew_control_lease(self, control_lease_id: str, **kw: Any) -> Dict[str, Any]:
        return {'control_lease_id': control_lease_id, 'expires_at': time.time() + 30.0}

    def release_control_lease(self, control_lease_id: str) -> Dict[str, Any]:
        self.calls.append(('release_control_lease', control_lease_id))
        return {'control_lease_id': control_lease_id, 'released': True}

    def capture_slot_frame(self, workspace_id: str, slot: str, **kw: Any) -> Dict[str, Any]:
        return {'not_modified': True}

    # Recording port methods
    def start_slot_recording(self, workspace_id: str, slot: str, **kw: Any) -> Dict[str, Any]:
        self.calls.append(('start_slot_recording', (workspace_id, slot)))
        with self._lock:
            self._rec_seq += 1
            rid = f'rec-{self._rec_seq}'
            self.recordings[rid] = {'recording_id': rid, 'state': 'recording'}
            return {'recording_id': rid, 'state': 'recording'}

    def finalize_recording(self, recording_id: str) -> Dict[str, Any]:
        self.calls.append(('finalize_recording', recording_id))
        with self._lock:
            if recording_id in self.recordings:
                self.recordings[recording_id]['state'] = 'ready'
        return {'recording_id': recording_id, 'state': 'ready'}

    def get_recording(self, recording_id: str) -> Dict[str, Any]:
        self.calls.append(('get_recording', recording_id))
        with self._lock:
            rec = self.recordings.get(recording_id)
            if rec is None:
                if recording_id in self.deleted_recordings:
                    return {'recording_id': recording_id, 'state': 'deleted'}
                raise SandboxBoundaryError(404, 'recording-not-found', 'not found')
            return dict(rec)

    def list_workspace_recordings(self, workspace_id: str, *, limit: int = 50, cursor: str = '') -> Dict[str, Any]:
        return {'recordings': list(self.recordings.values()), 'next_cursor': ''}

    def download_recording_video_to_file(
        self,
        recording_id: str,
        dest_path: str,
        *,
        max_bytes: int = 512 * 1024 * 1024,
        timeout_seconds: float = 120.0,
        expected_size_bytes: Optional[int] = None,
        expected_sha256: Optional[str] = None,
    ) -> Dict[str, Any]:
        Path(dest_path).write_bytes(b'webm')
        return {'size_bytes': 4, 'sha256': '0' * 64}

    def sample_recording_clock(self, recording_id: str) -> Dict[str, Any]:
        return {'state': 'recording', 'media_time_ms': 100}

    def stream_recording_media(self, recording_id: str, *, chunk_size: int = 65536):
        return iter([b'webm']), 'video/webm', 4

    def delete_recording(self, recording_id: str) -> Dict[str, Any]:
        self.calls.append(('delete_recording', recording_id))
        if self.fail_delete_recording_with is not None:
            raise self.fail_delete_recording_with
        with self._lock:
            if recording_id not in self.recordings:
                raise SandboxBoundaryError(404, 'recording-not-found', 'not found')
            self.recordings.pop(recording_id, None)
        return {'recording_id': recording_id, 'deleted': True}

    # Hibernation / Hydration methods
    def hibernate_workspace(self, workspace_id: str) -> Dict[str, Any]:
        self.calls.append(('hibernate_workspace', workspace_id))
        with self._lock:
            if workspace_id not in self.workspaces:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')
            self._hib_seq += 1
            self.workspaces.pop(workspace_id, None)
            self.hibernated[workspace_id] = self._hib_seq
            return {'workspace_id': workspace_id, 'state': 'HIBERNATED', 'hibernation_generation': self._hib_seq, 'generation': 1}

    def hydrate_workspace(self, workspace_id: str) -> Dict[str, Any]:
        self.calls.append(('hydrate_workspace', workspace_id))
        if self.fail_hydrate_with is not None:
            raise self.fail_hydrate_with
        with self._lock:
            if workspace_id not in self.hibernated:
                raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not hibernated')
            self.hibernated.pop(workspace_id, None)
            self.workspaces[workspace_id] = {'id': workspace_id, 'slots': [{'capability': 'coding'}], 'generation': 2}
            return {'workspace_id': workspace_id, 'state': 'READY', 'generation': 2}

    def get_hibernation_status(self, workspace_id: str) -> Dict[str, Any]:
        self.calls.append(('get_hibernation_status', workspace_id))
        with self._lock:
            if workspace_id in self.hibernated:
                return {'workspace_id': workspace_id, 'state': 'HIBERNATED', 'hibernation_generation': self.hibernated[workspace_id]}
            if workspace_id in self.workspaces:
                return {'workspace_id': workspace_id, 'state': 'ACTIVE', 'hibernation_generation': 0}
            raise SandboxBoundaryError(404, 'sandbox-workspace-not-found', 'not found')


class _NeutralMockServer:
    """Configurable local HTTP server implementing NeutralHttpSandboxAdapter contract + optional extensions."""

    def __init__(
        self,
        *,
        dynamic_capabilities_flag: Any = False,
        hibernation_flag: Any = False,
        enforce_attach_fencing: bool = True,
        enforce_detach_fencing: bool = True,
        enforce_hibernate_fencing: bool = True,
        enforce_hydrate_fencing: bool = True,
        cleanup_mode: str = 'verified',  # 'verified' | '202' | 'missing_receipt' | 'bad_gen' | 'bad_fence' | 'high_fence' | 'bad_ws' | 'missing_cb' | 'bad_exec'
        initial_generation: int = 10,
    ) -> None:
        self.dynamic_capabilities_flag = dynamic_capabilities_flag
        self.hibernation_flag = hibernation_flag
        self.enforce_attach_fencing = enforce_attach_fencing
        self.enforce_detach_fencing = enforce_detach_fencing
        self.enforce_hibernate_fencing = enforce_hibernate_fencing
        self.enforce_hydrate_fencing = enforce_hydrate_fencing
        self.cleanup_mode = cleanup_mode
        self.initial_generation = initial_generation
        self.lock = threading.Lock()
        self.workspaces: Dict[str, Dict[str, Any]] = {}
        self.ops: Dict[str, Dict[str, Any]] = {}
        self.create_idem: Dict[str, str] = {}
        self.cleanup_receipts: Dict[str, Dict[str, Any]] = {}
        self.destroy_calls: List[str] = []
        self.receipt_calls: List[str] = []
        self._issued_cleanup_auths: Dict[str, Dict[str, Any]] = {}
        self._authority_runtime: Any = None
        self.capabilities_payload: Any = None
        self._ws_seq = 0
        self._hib_seq = 0
        self.base_url = ''
        self._srv: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def bind_authority_runtime(self, runtime: Any) -> None:
        self._authority_runtime = runtime

    def issue_valid(self, ws_id: str, *, ttl_seconds: float = 300.0) -> Tuple[str, str, str]:
        cb = f'clnb_{secrets.token_hex(12)}'
        tag = secrets.token_hex(6)
        adm = f'bp04:adm:acme:ctk:r1:{tag}'
        eff = f'bp03:eff:acme:ctk:r1:{tag}:{secrets.token_hex(6)}'
        with self.lock:
            self._issued_cleanup_auths[cb] = {
                'workspace_id': ws_id,
                'adm': adm,
                'eff': eff,
                'revoked': False,
                'expires_at': time.time() + float(ttl_seconds),
            }
        return cb, adm, eff

    def issue_revoked(self, ws_id: str) -> Tuple[str, str, str]:
        cb, adm, eff = self.issue_valid(ws_id, ttl_seconds=300.0)
        with self.lock:
            self._issued_cleanup_auths[cb]['revoked'] = True
        return cb, adm, eff

    def issue_expired(self, ws_id: str) -> Tuple[str, str, str]:
        return self.issue_valid(ws_id, ttl_seconds=-10.0)

    def _verify_authoritative_cleanup_auth(self, ws_id: str, cb_id: str, adm_ref: str, eff_ref: str) -> bool:
        if not (cb_id and adm_ref and eff_ref):
            return False
        with self.lock:
            rec = self._issued_cleanup_auths.get(cb_id)
        if rec is not None:
            return (
                rec['workspace_id'] == ws_id
                and rec['adm'] == adm_ref
                and rec['eff'] == eff_ref
                and not rec['revoked']
                and float(rec['expires_at']) > time.time()
            )
        rt = self._authority_runtime
        if rt is not None:
            st = rt._get_sandbox_state_store(create=False)
            if st is not None:
                row = st._conn.execute(
                    'SELECT * FROM sandbox_cleanup_bindings WHERE cleanup_binding_id = ?',
                    (cb_id,),
                ).fetchone()
                if row is not None:
                    now_ts = time.time()
                    if (
                        str(row['status']) == 'active'
                        and float(row['revoked_at'] or 0.0) == 0.0
                        and float(row['expires_at'] or 0.0) > now_ts
                        and str(row['bp04_admission_ref']) == adm_ref
                        and str(row['bp03_effect_auth_ref']) == eff_ref
                    ):
                        if str(row['issued_by'] or '') == f'ctk-scope:{ws_id}':
                            return True
                        ob_match = st._conn.execute(
                            'SELECT 1 FROM sandbox_cleanup_obligations WHERE cleanup_binding_id = ? AND remote_workspace_id = ? LIMIT 1',
                            (cb_id, ws_id),
                        ).fetchone()
                        b_match = st._conn.execute(
                            'SELECT 1 FROM sandbox_bindings WHERE tenant_id = ? AND connection_id = ? AND remote_workspace_id = ? LIMIT 1',
                            (str(row['tenant_id']), str(row['connection_id']), ws_id),
                        ).fetchone()
                        if ob_match is not None or b_match is not None:
                            return True
        return False

    def start(self) -> str:
        srv_ref = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:
                pass

            def _send(self, code: int, body: Dict[str, Any]) -> None:
                raw = json.dumps(body).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _json(self) -> Dict[str, Any]:
                n = int(self.headers.get('Content-Length', '0') or '0')
                return json.loads(self.rfile.read(n).decode('utf-8')) if n > 0 else {}

            def do_GET(self) -> None:
                path = self.path.split('?', 1)[0]
                parts = [p for p in path.split('/') if p]
                if path == '/v1/capabilities' and srv_ref.capabilities_payload is not None:
                    self._send(200, srv_ref.capabilities_payload)
                    return
                if path in ('/v1/manifest', '/v1/capabilities'):
                    doc: Dict[str, Any] = {
                        'provider_name': 'neutral-test',
                        'provider_version': '1.0.0',
                        'guarantee_tier': 'durable_dedup_exec',
                        'endpoint_fencing_supported': True,
                        'profiles': [
                            'veronica.sandbox.workspace@1.0.0/workspace-v1',
                            'veronica.sandbox.exec@1.0.0/exec-v1',
                        ],
                        'capabilities': [{'id': 'coding', 'enabled': True}, {'id': 'office', 'enabled': True}],
                    }
                    if srv_ref.dynamic_capabilities_flag is not None:
                        doc['dynamic_capabilities_supported'] = srv_ref.dynamic_capabilities_flag
                    if srv_ref.hibernation_flag is not None:
                        doc['hibernation_supported'] = srv_ref.hibernation_flag
                    self._send(200, doc)
                    return
                if len(parts) == 3 and parts[:2] == ['v1', 'workspaces']:
                    with srv_ref.lock:
                        ws = srv_ref.workspaces.get(parts[2])
                    if ws is None:
                        self._send(404, {'error_code': 'not-found'})
                        return
                    self._send(200, {'workspace_id': parts[2], 'generation': ws['gen'], 'fencing_token': ws['fence'], 'status': ws['status']})
                    return
                if len(parts) == 4 and parts[:2] == ['v1', 'workspaces'] and parts[3] == 'hibernation':
                    with srv_ref.lock:
                        ws = srv_ref.workspaces.get(parts[2])
                    if ws is None:
                        self._send(404, {'error_code': 'not-found'})
                        return
                    self._send(200, {'workspace_id': parts[2], 'state': 'HIBERNATED' if ws['status'] == 'hibernated' else 'ACTIVE', 'hibernation_generation': ws['hgen']})
                    return
                if len(parts) == 5 and parts[:2] == ['v1', 'workspaces'] and parts[3] == 'cleanup-receipts':
                    ws_id, op_id = parts[2], parts[4]
                    srv_ref.receipt_calls.append(op_id)
                    with srv_ref.lock:
                        rcpt = srv_ref.cleanup_receipts.get(op_id)
                    if rcpt is None:
                        self._send(404, {'error_code': 'receipt-not-found'})
                        return
                    self._send(200, dict(rcpt))
                    return
                if len(parts) == 3 and parts[:2] == ['v1', 'operations']:
                    with srv_ref.lock:
                        op = srv_ref.ops.get(parts[2])
                    if op is None:
                        self._send(404, {'error_code': 'op-not-found'})
                        return
                    self._send(200, dict(op))
                    return
                self._send(404, {'error_code': 'not-found'})

            def do_POST(self) -> None:
                path = self.path.split('?', 1)[0]
                parts = [p for p in path.split('/') if p]
                body = self._json()
                if path == '/v1/workspaces':
                    fence = int(body.get('fencing_token') or 1)
                    idem = str(body.get('idempotency_key') or '')
                    with srv_ref.lock:
                        if idem and idem in srv_ref.create_idem and srv_ref.create_idem[idem] in srv_ref.workspaces:
                            ws_id = srv_ref.create_idem[idem]
                            ws_doc = srv_ref.workspaces[ws_id]
                            gen_v, fence_v = ws_doc['gen'], ws_doc['fence']
                        else:
                            srv_ref._ws_seq += 1
                            ws_id = f'nws_{srv_ref._ws_seq}'
                            init_gen = srv_ref.initial_generation
                            srv_ref.workspaces[ws_id] = {'gen': init_gen, 'fence': fence, 'status': 'active', 'hgen': 0, 'caps': set()}
                            if idem:
                                srv_ref.create_idem[idem] = ws_id
                            gen_v, fence_v = init_gen, fence
                    self._send(200, {'workspace_id': ws_id, 'generation': gen_v, 'fencing_token': fence_v, 'status': 'active'})
                    return
                if len(parts) == 4 and parts[:2] == ['v1', 'workspaces'] and parts[3] == 'exec':
                    ws_id = parts[2]
                    fence = int(body.get('fencing_token') or 0)
                    op_id = str(body.get('operation_id') or '')
                    digest = str(body.get('request_digest') or '')
                    with srv_ref.lock:
                        ws = srv_ref.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'error_code': 'not-found'})
                            return
                        if fence < ws['fence']:
                            self._send(409, {'error_code': 'fencing-token-stale'})
                            return
                        ws['fence'] = max(ws['fence'], fence)
                        if op_id in srv_ref.ops:
                            prev = srv_ref.ops[op_id]
                            if prev['request_digest'] != digest:
                                self._send(409, {'error_code': 'idempotency-digest-conflict'})
                                return
                            self._send(200, {**prev, 'deduplicated': True})
                            return
                        cmd_str = str(body.get('command') or '')
                        out_str = 'ctk-probe' if 'ctk-probe' in cmd_str else 'neutral-ok'
                        res = {
                            'operation_id': op_id,
                            'status': 'completed',
                            'ok': True,
                            'exit_code': 0,
                            'stdout': out_str,
                            'stderr': '',
                            'request_digest': digest,
                            'result': {'exit_code': 0, 'stdout': out_str, 'stderr': ''},
                            'exec': {'exit_code': 0, 'stdout': out_str, 'stderr': ''},
                        }
                        srv_ref.ops[op_id] = res
                    self._send(200, res)
                    return
                if len(parts) == 4 and parts[:2] == ['v1', 'workspaces'] and parts[3] == 'capabilities':
                    ws_id = parts[2]
                    fence = int(body.get('fencing_token') or 0)
                    cap = str(body.get('profile_ref') or body.get('capability') or '')
                    with srv_ref.lock:
                        ws = srv_ref.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'error_code': 'not-found'})
                            return
                        if srv_ref.enforce_attach_fencing and fence < ws['fence']:
                            self._send(409, {'error_code': 'fencing-token-stale'})
                            return
                        ws['fence'] = max(ws['fence'], fence)
                        ws['caps'].add(cap)
                        cur_gen = ws['gen']
                    self._send(200, {'workspace_id': ws_id, 'profile_ref': cap, 'attached': True, 'generation': cur_gen, 'operation_id': body.get('operation_id')})
                    return
                if len(parts) == 4 and parts[:2] == ['v1', 'workspaces'] and parts[3] == 'hibernate':
                    ws_id = parts[2]
                    fence = int(body.get('fencing_token') or 0)
                    with srv_ref.lock:
                        ws = srv_ref.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'error_code': 'not-found'})
                            return
                        if srv_ref.enforce_hibernate_fencing and fence < ws['fence']:
                            self._send(409, {'error_code': 'fencing-token-stale'})
                            return
                        ws['fence'] = max(ws['fence'], fence)
                        srv_ref._hib_seq += 1
                        ws['hgen'] = srv_ref._hib_seq
                        ws['status'] = 'hibernated'
                        hgen = ws['hgen']
                        gen = ws['gen']
                    self._send(200, {'workspace_id': ws_id, 'state': 'HIBERNATED', 'hibernation_generation': hgen, 'generation': gen, 'operation_id': body.get('operation_id')})
                    return
                if len(parts) == 4 and parts[:2] == ['v1', 'workspaces'] and parts[3] == 'hydrate':
                    ws_id = parts[2]
                    fence = int(body.get('fencing_token') or 0)
                    with srv_ref.lock:
                        ws = srv_ref.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'error_code': 'not-found'})
                            return
                        if srv_ref.enforce_hydrate_fencing and fence < ws['fence']:
                            self._send(409, {'error_code': 'fencing-token-stale'})
                            return
                        ws['fence'] = max(ws['fence'], fence)
                        ws['gen'] += 1
                        ws['status'] = 'active'
                        gen = ws['gen']
                    self._send(200, {'workspace_id': ws_id, 'state': 'READY', 'generation': gen, 'operation_id': body.get('operation_id')})
                    return
                self._send(404, {'error_code': 'not-found'})

            def do_DELETE(self) -> None:
                path = self.path.split('?', 1)[0]
                parts = [p for p in path.split('/') if p]
                if len(parts) == 5 and parts[:2] == ['v1', 'workspaces'] and parts[3] == 'capabilities':
                    ws_id, cap = parts[2], parts[4]
                    fence = int(self.headers.get('X-Veronica-Fencing-Token') or '0')
                    with srv_ref.lock:
                        ws = srv_ref.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'error_code': 'not-found'})
                            return
                        if srv_ref.enforce_detach_fencing and fence < ws['fence']:
                            self._send(409, {'error_code': 'fencing-token-stale'})
                            return
                        ws['fence'] = max(ws['fence'], fence)
                        ws['caps'].discard(cap)
                    self._send(200, {'workspace_id': ws_id, 'capability': cap, 'detached': True, 'operation_id': self.headers.get('X-Veronica-Operation-Id', '')})
                    return
                if len(parts) == 3 and parts[:2] == ['v1', 'workspaces']:
                    ws_id = parts[2]
                    op_id = self.headers.get('X-Veronica-Operation-Id', '')
                    fence = int(self.headers.get('X-Veronica-Fencing-Token') or '0')
                    cb_id = self.headers.get('X-Veronica-Cleanup-Binding-Id', '').strip()
                    adm_ref = self.headers.get('X-Veronica-Admission-Ref', '').strip()
                    eff_ref = self.headers.get('X-Veronica-Effect-Auth-Ref', '').strip()
                    verifier = getattr(srv_ref, 'cleanup_auth_verifier', None)
                    if callable(verifier):
                        auth_ok = bool(verifier(ws_id, cb_id, adm_ref, eff_ref))
                    else:
                        auth_ok = srv_ref._verify_authoritative_cleanup_auth(ws_id, cb_id, adm_ref, eff_ref)
                    if not auth_ok:
                        self._send(403, {'error_code': 'cleanup-authorization-rejected'})
                        return
                    srv_ref.destroy_calls.append(op_id)
                    with srv_ref.lock:
                        ws = srv_ref.workspaces.get(ws_id)
                        if ws is None:
                            self._send(404, {'error_code': 'not-found'})
                            return
                        if fence < ws['fence']:
                            self._send(409, {'error_code': 'fencing-token-stale'})
                            return
                        gen = ws['gen']
                        mode = srv_ref.cleanup_mode
                        if mode == '202':
                            self._send(202, {'operation_id': op_id, 'status': 'accepted'})
                            return
                        if mode == 'missing_receipt':
                            self._send(200, {'operation_id': op_id, 'verified_deleted': True})
                            return
                        if mode == 'bad_gen':
                            self._send(200, {'workspace_id': ws_id, 'operation_id': op_id, 'cleanup_binding_id': cb_id, 'verified_deleted': True, 'deletion_receipt_id': 'r1', 'generation': gen + 99, 'fencing_token': fence, 'executor_identity': srv_ref.base_url})
                            return
                        if mode == 'bad_fence':
                            self._send(200, {'workspace_id': ws_id, 'operation_id': op_id, 'cleanup_binding_id': cb_id, 'verified_deleted': True, 'deletion_receipt_id': 'r1', 'generation': gen, 'fencing_token': max(0, fence - 1), 'executor_identity': srv_ref.base_url})
                            return
                        if mode == 'high_fence':
                            self._send(200, {'workspace_id': ws_id, 'operation_id': op_id, 'cleanup_binding_id': cb_id, 'verified_deleted': True, 'deletion_receipt_id': 'r1', 'generation': gen, 'fencing_token': fence + 5, 'executor_identity': srv_ref.base_url})
                            return
                        if mode == 'bad_ws':
                            self._send(200, {'workspace_id': 'different-workspace', 'operation_id': op_id, 'cleanup_binding_id': cb_id, 'verified_deleted': True, 'deletion_receipt_id': 'r1', 'generation': gen, 'fencing_token': fence, 'executor_identity': srv_ref.base_url})
                            return
                        if mode == 'missing_cb':
                            self._send(200, {'workspace_id': ws_id, 'operation_id': op_id, 'verified_deleted': True, 'deletion_receipt_id': 'r1', 'generation': gen, 'fencing_token': fence, 'executor_identity': srv_ref.base_url})
                            return
                        if mode == 'bad_exec':
                            self._send(200, {'workspace_id': ws_id, 'operation_id': op_id, 'cleanup_binding_id': cb_id, 'verified_deleted': True, 'deletion_receipt_id': 'r1', 'generation': gen, 'fencing_token': fence, 'executor_identity': 'https://wrong-executor.example'})
                            return
                        srv_ref.workspaces.pop(ws_id, None)
                        rcpt = {
                            'workspace_id': ws_id,
                            'operation_id': op_id,
                            'cleanup_binding_id': cb_id,
                            'verified_deleted': True,
                            'deletion_receipt_id': f'rcpt_{op_id}',
                            'generation': gen,
                            'fencing_token': fence,
                            'executor_identity': srv_ref.base_url,
                        }
                        srv_ref.cleanup_receipts[op_id] = rcpt
                    self._send(200, rcpt)
                    return
                self._send(404, {'error_code': 'not-found'})

        self._srv = ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
        port = self._srv.server_address[1]
        self.base_url = f'http://127.0.0.1:{port}'
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)
        self._thread.start()
        return self.base_url

    def stop(self) -> None:
        if self._srv is not None:
            self._srv.shutdown()
            self._srv.server_close()


def _bootstrap_session(rt: MultiTenantPlatformRuntime, tenant_id: str = 'acme', principal_id: str = 'alice', session_id: str = 's1', grant_id: str = 'g1') -> None:
    rt.issue_agent_grant(tenant_id, principal_id, tenant_id, {
        'grant_id': grant_id,
        'principal_id': principal_id,
        'allowed_models': ['m'],
        'budget_token_limit': 100000,
        'max_tokens_per_call': 512,
    })
    rt.create_agent_session(tenant_id, principal_id, tenant_id, {'session_id': session_id, 'grant_id': grant_id})


def _set_entitlement(
    rt: MultiTenantPlatformRuntime,
    tenant_id: str,
    *,
    sandbox_enabled: bool = True,
    allowed_sandbox_profiles: List[str],
    expected_version: int = 0,
) -> None:
    store = rt._get_capability_policy_store(create=True)
    assert store is not None
    store.put_tenant_entitlement(
        tenant_id,
        expected_version=expected_version,
        payload={
            'sandbox_enabled': sandbox_enabled,
            'allowed_sandbox_profiles': allowed_sandbox_profiles,
            'max_sandbox_connections': 4,
            'allow_tenant_custom_modules': False,
            'allow_tenant_custom_skills': False,
            'allow_tenant_custom_extensions': False,
        },
        actor='platform:admin',
        reason='test-policy',
    )


class TestSandboxAuthorizationAndHitl(unittest.TestCase):
    def test_disabled_profiles_denied_with_zero_remote_side_effects(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub, enforce_capability_entitlements=True)
            self.addCleanup(rt.close)
            _set_entitlement(rt, 'acme', allowed_sandbox_profiles=['workspace', 'exec', 'files'])
            _bootstrap_session(rt)
            stub.calls.clear()

            # browser / full / desktop / office all denied BEFORE any remote call!
            for cap in ('office', 'browser', 'desktop', 'full'):
                with self.assertRaises(PermissionError):
                    rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', cap)
            # observation & takeover denied on slot grant and live computer connection
            with self.assertRaises(PermissionError):
                rt.issue_session_sandbox_grant('acme', 'alice', 'acme', 's1', {'capability': 'coding', 'access_mode': 'view'})
            with self.assertRaises(PermissionError):
                rt.issue_session_computer_connection('acme', 'alice', 'acme', 's1', {'slot': 'full', 'protocol_profile': 'product-terminal.v1', 'access_mode': 'view'})
            # auto-recording silently skipped when `recording` profile is disabled
            rt._ensure_session_recording_started_best_effort('acme', 'alice', 's1', slot='full')
            # NON_EXEC_SANDBOX_SLOTS rejected fail-closed on exec & python
            for non_exec in ('browser', 'desktop'):
                with self.assertRaises(SandboxBoundaryError) as ctx_e:
                    rt.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo hi', 'capability': non_exec})
                self.assertEqual(ctx_e.exception.status_code, 400)
                self.assertEqual(ctx_e.exception.error_code, 'sandbox-slot-does-not-support-exec')

            # Unregistered custom slot is also statically denied BEFORE any remote catalog query!
            with self.assertRaises(PermissionError):
                rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'unregistered-gpu-slot')

            # ZERO remote calls of ANY kind (not even `list_capabilities`!) on static denials!
            self.assertEqual(stub.calls, [])

    def test_untrusted_forged_conflicting_custom_slots_vs_trusted_registry(self) -> None:
        stub = _RichStubSandbox(
            capabilities=[
                {'id': 'coding', 'enabled': True, 'description': 'Base coding'},
                {'id': 'gpu-ml', 'enabled': True, 'description': 'CUDA\u202e\x07 worker'},
                {'id': 'forged-slot', 'enabled': True, 'required_profiles': []},
                {'id': 'dup-slot', 'enabled': True, 'adapter': 'exec'},
                {'id': 'dup-slot', 'enabled': False, 'adapter': 'browser'},
            ]
        )
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub, enforce_capability_entitlements=True)
            self.addCleanup(rt.close)
            _set_entitlement(rt, 'acme', allowed_sandbox_profiles=['workspace', 'exec', 'files'])
            _bootstrap_session(rt)

            # Unregistered/forged/conflicting custom slots are hidden AND rejected!
            entitled = rt._list_entitled_sandbox_capabilities('acme', session_id='s1')
            self.assertEqual([c['id'] for c in entitled], ['coding'])
            for denied_cap in ('gpu-ml', 'forged-slot', 'dup-slot'):
                with self.assertRaises(PermissionError):
                    rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', denied_cap)

            # Register server-owned trusted slot profile for `gpu-ml` -> now discoverable & sanitized!
            rt.register_trusted_slot_profile('acme', 'alice', 'acme', 'gpu-ml', ['workspace', 'exec'])
            entitled2 = rt._list_entitled_sandbox_capabilities('acme', session_id='s1')
            ids2 = [c['id'] for c in entitled2]
            self.assertIn('gpu-ml', ids2)
            self.assertNotIn('forged-slot', ids2)
            self.assertNotIn('dup-slot', ids2)
            gpu_desc = next(c for c in entitled2 if c['id'] == 'gpu-ml')
            self.assertNotIn('\u202e', gpu_desc['description'])
            self.assertNotIn('\x07', gpu_desc['description'])

            # `sandbox_list_capabilities` tool returns paginated bounded data <= 6 KiB
            _, _, dispatcher = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's1', {'enable_sandbox_tools': True, 'work_order_id': 'wo-1'}
            )
            assert dispatcher is not None
            listed = dispatcher('sandbox_list_capabilities', {'limit': 1, 'offset': 0})
            self.assertTrue(listed['ok'])
            self.assertEqual(len(listed['capabilities']), 1)
            self.assertEqual(listed['total'], 2)
            self.assertTrue(listed['has_more'])
            self.assertLessEqual(len(json.dumps(listed).encode('utf-8')), 6 * 1024)

    def test_parameter_aware_hitl_and_files_without_exec_isolation(self) -> None:
        m_default = resolve_operation_mapping('sandbox_ensure_capability', args={'capability': 'office'})
        self.assertEqual(m_default.operation_id, 'sandbox.capability.attach')
        self.assertFalse(requires_hitl_approval('sandbox_ensure_capability', args={'capability': 'office'}))

        m_ctrl = resolve_operation_mapping('sandbox_ensure_capability', args={'capability': 'full', 'access_mode': 'control'})
        self.assertEqual(m_ctrl.operation_id, 'sandbox.capability.attach_control')
        self.assertTrue(m_ctrl.default_hitl_required)
        self.assertTrue(requires_hitl_approval('sandbox_ensure_capability', args={'capability': 'full', 'access_mode': 'control'}))

        # Runtime HITL + Additive Control RBAC enforcement through BOTH direct API & Agent tool dispatcher!
        stub = _RichStubSandbox()

        class _GranularPermRbacPolicy(StaticTenantRbacPolicy):
            def __init__(self) -> None:
                super().__init__({'acme': {'alice': ('tenant_admin',)}})
                self._permissions['acme']['op_no_obs'] = frozenset((
                    'agent:turn:execute', 'agent:grant:read', 'sandbox:use', 'sandbox:takeover',
                ))
                self._permissions['acme']['viewer_no_use'] = frozenset((
                    'agent:turn:execute', 'agent:grant:read',
                ))

        policy = _GranularPermRbacPolicy()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td), sandbox_provider=stub, rbac_policy=policy, enforce_capability_entitlements=True
            )
            self.addCleanup(rt.close)
            _set_entitlement(
                rt,
                'acme',
                allowed_sandbox_profiles=['workspace', 'exec', 'files', 'code_interpreter', 'browser', 'observation', 'takeover', 'recording'],
            )
            _bootstrap_session(rt, principal_id='alice', session_id='s1', grant_id='g1')
            # Issue session for op_no_obs (has sandbox:use + sandbox:takeover, MISSING sandbox:observe!)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-op', 'principal_id': 'op_no_obs', 'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 512,
            })
            rt.create_agent_session('acme', 'op_no_obs', 'acme', {'session_id': 's-op', 'grant_id': 'g-op'})
            # Issue session for viewer_no_use (MISSING sandbox:use!)
            rt.issue_agent_grant('acme', 'alice', 'acme', {
                'grant_id': 'g-v', 'principal_id': 'viewer_no_use', 'allowed_models': ['m'], 'budget_token_limit': 50000, 'max_tokens_per_call': 512,
            })
            rt.create_agent_session('acme', 'viewer_no_use', 'acme', {'session_id': 's-v', 'grant_id': 'g-v'})
            stub.calls.clear()

            # 1. Missing `sandbox:observe` MUST be refused on control attach, slot grant, and computer connection!
            with self.assertRaisesRegex(PermissionError, 'rbac-permission-denied:sandbox:observe'):
                rt.ensure_session_sandbox_capability('acme', 'op_no_obs', 'acme', 's-op', 'full', {'access_mode': 'control'})
            with self.assertRaisesRegex(PermissionError, 'rbac-permission-denied:sandbox:observe'):
                rt.issue_session_sandbox_grant('acme', 'op_no_obs', 'acme', 's-op', {'capability': 'full', 'access_mode': 'control'})
            with self.assertRaisesRegex(PermissionError, 'rbac-permission-denied:sandbox:observe'):
                rt.issue_session_computer_connection('acme', 'op_no_obs', 'acme', 's-op', {'slot': 'full', 'protocol_profile': 'product-terminal.v1', 'access_mode': 'control'})

            # 2. Missing `sandbox:use` MUST be refused on `sandbox_list_capabilities` tool!
            _, _, disp_v = rt._resolve_session_tools_and_executor(
                'acme', 'viewer_no_use', 'acme', 's-v', {'enable_sandbox_tools': True, 'work_order_id': 'wo-v'}
            )
            assert disp_v is not None
            with self.assertRaisesRegex(PermissionError, 'rbac-permission-denied:sandbox:use'):
                disp_v('sandbox_list_capabilities', {})

            # 3. Real runtime HITL gate: unapproved `access_mode='control'` blocked on BOTH direct API & dispatcher with ZERO remote calls!
            pre_hitl_calls = [c for c in stub.calls if c[0] != 'list_capabilities']
            with self.assertRaisesRegex(PermissionError, 'hitl-approval-required:sandbox.capability.attach_control'):
                rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'full', {'access_mode': 'control'})
            _, _, disp_a = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's1', {'enable_sandbox_tools': True, 'work_order_id': 'wo-a'}
            )
            assert disp_a is not None
            with self.assertRaisesRegex(PermissionError, 'hitl-approval-required:sandbox.capability.attach_control'):
                disp_a('sandbox_ensure_capability', {'capability': 'full', 'access_mode': 'control'})
            self.assertEqual([c for c in stub.calls if c[0] != 'list_capabilities'], pre_hitl_calls)

            # 4. Server-issued parameter-bound HITL approval succeeds ONCE for exact target, rejects mismatched cap & replay!
            app_res = rt.issue_sandbox_hitl_approval(
                'acme', 'alice', 'acme', 's1', capability='full', access_mode='control', reason='operator approved'
            )
            app_id = app_res['approval']['approval_id']
            with self.assertRaisesRegex(PermissionError, 'hitl-approval-required'):
                rt.ensure_session_sandbox_capability(
                    'acme', 'alice', 'acme', 's1', 'desktop', {'access_mode': 'control', 'hitl_approval_id': app_id}
                )
            ok_ctrl = rt.ensure_session_sandbox_capability(
                'acme', 'alice', 'acme', 's1', 'full', {'access_mode': 'control', 'hitl_approval_id': app_id}
            )
            self.assertTrue(ok_ctrl['ensured']['attached'])
            # Replay of consumed approval fails closed!
            with self.assertRaisesRegex(PermissionError, 'hitl-approval-required'):
                rt.ensure_session_sandbox_capability(
                    'acme', 'alice', 'acme', 's1', 'full', {'access_mode': 'control', 'hitl_approval_id': app_id}
                )

        with tempfile.TemporaryDirectory() as td2:
            rt2 = MultiTenantPlatformRuntime(Path(td2), sandbox_provider=stub, enforce_capability_entitlements=True)
            self.addCleanup(rt2.close)
            # Files-only tenant (NO `exec` and NO `code_interpreter`!)
            _set_entitlement(rt2, 'acme', allowed_sandbox_profiles=['workspace', 'files'])
            _bootstrap_session(rt2)
            stub.calls.clear()

            # Write/read/list files succeed cleanly without `exec` entitlement!
            w = rt2.write_session_sandbox_file('acme', 'alice', 'acme', 's1', {'path': '/mnt/user-data/workspace/note.txt', 'content': 'hello'})
            self.assertEqual(w['file']['size'], 5)
            r = rt2.read_session_sandbox_file('acme', 'alice', 'acme', 's1', path='/mnt/user-data/workspace/note.txt')
            self.assertEqual(r['file']['content'], 'hello')
            ls = rt2.list_session_sandbox_files('acme', 'alice', 'acme', 's1', path='/mnt/user-data/workspace')
            self.assertEqual(len(ls['listing']['entries']), 1)

            # Trusted structured file worker rejects arbitrary non-file operations; raw transport is removed!
            self.assertFalse(hasattr(rt2, '_exec_session_sandbox_file_transport'))
            with self.assertRaisesRegex(ValueError, 'sandbox-file-invalid-operation'):
                rt2._execute_session_sandbox_file_request(
                    'acme', 'alice', 'acme', 's1', req={'operation': 'shell_exec', 'command': 'id'}, call_id='c-bad'
                )

            # Arbitrary exec & python MUST remain blocked with zero remote calls!
            pre_calls = len(stub.calls)
            with self.assertRaises(PermissionError):
                rt2.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'id'})
            with self.assertRaises(PermissionError):
                rt2.exec_session_sandbox_python('acme', 'alice', 'acme', 's1', code='1+1')
            self.assertEqual(len(stub.calls), pre_calls)

        # Observable-only tenant (`workspace + browser + observation`, NO `exec`): cold-create MUST NOT inject `coding`!
        stub_obs = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td3:
            rt3 = MultiTenantPlatformRuntime(Path(td3), sandbox_provider=stub_obs, enforce_capability_entitlements=True)
            self.addCleanup(rt3.close)
            _set_entitlement(rt3, 'acme', allowed_sandbox_profiles=['workspace', 'browser', 'observation'])
            _bootstrap_session(rt3)
            rt3.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'browser', {'access_mode': 'view'})
            create_calls = [c for c in stub_obs.calls if c[0] == 'create_workspace']
            self.assertEqual(len(create_calls), 1)
            self.assertEqual(create_calls[0][1][1], ['browser'])


class TestSandboxLifecycleAndHibernation(unittest.TestCase):
    def test_idle_hibernation_get_without_wake_and_auto_hydration(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')

            # Not yet idle -> skipped
            res_early = rt.reap_idle_sandboxes(now=time.time() + 10.0, idle_hibernate_seconds=300.0)
            self.assertEqual(res_early['workspaces_hibernated'], 0)

            # Past idle threshold -> hibernated cleanly!
            res_hib = rt.reap_idle_sandboxes(now=time.time() + 600.0, idle_hibernate_seconds=300.0)
            self.assertEqual(res_hib['workspaces_hibernated'], 1)

            # GET session sandbox reports hibernated=True WITHOUT calling hydrate_workspace!
            pre_hyd = sum(1 for c in stub.calls if c[0] == 'hydrate_workspace')
            snap = rt.get_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertTrue(snap['hibernated'])
            self.assertFalse(snap['attached'])
            self.assertFalse(snap.get('workspace_lost', False))
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'hydrate_workspace'), pre_hyd)

            # Foreground exec auto-hydrates transparently and succeeds!
            ex = rt.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo awake'})
            self.assertEqual(ex['exec']['result']['exit_code'], 0)
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'hydrate_workspace'), pre_hyd + 1)
            snap2 = rt.get_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertTrue(snap2['attached'])
            self.assertFalse(snap2['hibernated'])

    def test_out_of_band_hibernation_vs_immutable_workspace_lost(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            ws_id = derive_sandbox_workspace_id('acme', 's1')

            # Simulate out-of-band upstream hibernation (active workspace disappears, hibernation status says HIBERNATED)
            stub.workspaces.pop(ws_id, None)
            stub.hibernated[ws_id] = 7
            snap = rt.get_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertTrue(snap['hibernated'])
            self.assertFalse(snap['workspace_lost'])
            # Auto-hydrates cleanly on exec!
            ex = rt.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo ok'})
            self.assertEqual(ex['exec']['result']['exit_code'], 0)

            # Simulate true workspace loss (neither active nor hibernated)
            stub.workspaces.pop(ws_id, None)
            stub.hibernated.pop(ws_id, None)
            snap_lost = rt.get_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertTrue(snap_lost['workspace_lost'])
            self.assertFalse(snap_lost['hibernated'])

            # Persisted in SandboxStateStore! Legacy ensure_session_sandbox WITHOUT reset=True MUST fail closed!
            with self.assertRaises(SandboxBoundaryError) as ctx_ens:
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertEqual(ctx_ens.exception.status_code, 409)
            self.assertEqual(ctx_ens.exception.error_code, 'sandbox-workspace-lost')

            # _mark_session_sandbox_bound(reset=False) MUST NEVER auto-recover workspace_lost!
            with self.assertRaises(SandboxBoundaryError) as ctx_mark:
                rt._mark_session_sandbox_bound('acme', 's1', workspace_id=ws_id, reset=False)
            self.assertEqual(ctx_mark.exception.error_code, 'sandbox-workspace-lost')

            # Regression: `active -> hibernated -> hydrating+outcome_unknown` MUST refuse
            # ordinary `update_binding_state(..., workspace_lost)` AND even raw DB tamper MUST NEVER
            # let `reconcile_operation(completed)` recover `workspace_lost` back to `active`!
            sbx_st = rt._get_sandbox_state_store(create=False)
            assert sbx_st is not None
            b2, _ = sbx_st.claim_or_get_binding(
                tenant_id='acme', session_id='s-hyd-unk', connection_id='c1', connection_revision=1,
                adapter_kind='legacy_composable', approved_profiles=['workspace'], network_policy_ref='',
                guarantee_tier='single_dispatch_attempt', endpoint_fencing_proven=False, remote_workspace_id='ws-hyd-unk',
            )
            sbx_st.update_binding_state(tenant_id='acme', session_id='s-hyd-unk', new_state='active', expected_allocation_gen=b2['allocation_gen'])
            sbx_st.record_observed_hibernation(tenant_id='acme', session_id='s-hyd-unk', expected_allocation_gen=b2['allocation_gen'], hibernation_gen=1)
            b_hib = sbx_st.get_binding(tenant_id='acme', session_id='s-hyd-unk')
            assert b_hib is not None
            b_hyd, _ = sbx_st.begin_lifecycle_operation(
                tenant_id='acme', session_id='s-hyd-unk', operation_kind='sandbox.workspace.hydrate',
                request_ref='hyd-unk', args_digest='hyd', expected_allocation_gen=b_hib['allocation_gen'],
                expected_state_version=b_hib['state_version'], lifecycle_op_id='op_hyd_unk', lease_expires_at=time.time() + 60.0,
            )
            sbx_st.complete_lifecycle_operation(
                tenant_id='acme', session_id='s-hyd-unk', expected_allocation_gen=b_hyd['allocation_gen'],
                expected_state_version=b_hyd['state_version'], lifecycle_op_id='op_hyd_unk',
                target_binding_state='hydrating', op_status='outcome_unknown', error_code='timeout',
            )
            # Layer 1: ordinary update_binding_state MUST reject updating while lifecycle reservation is active!
            with self.assertRaises(SandboxStateConflictError) as ctx_upd:
                sbx_st.update_binding_state(
                    tenant_id='acme', session_id='s-hyd-unk', new_state='workspace_lost', expected_allocation_gen=b_hyd['allocation_gen']
                )
            self.assertEqual(ctx_upd.exception.code, 'sandbox-binding-lifecycle-reservation-active')
            # Layer 2: even if DB row were forced to workspace_lost with lifecycle_op_id still attached,
            # reconcile_operation(completed) MUST refuse to recover workspace_lost!
            sbx_st._conn.execute(
                "UPDATE sandbox_bindings SET state = 'workspace_lost' WHERE tenant_id = 'acme' AND session_id = 's-hyd-unk'"
            )
            sbx_st._conn.commit()
            with self.assertRaises(SandboxStateConflictError) as ctx_rec:
                sbx_st.reconcile_operation(
                    operation_id='op_hyd_unk', reconciled_by='principal:admin', observed_status='completed'
                )
            self.assertEqual(ctx_rec.exception.code, 'sandbox-reconcile-terminal-binding-forbidden')
            b_after = sbx_st.get_binding(tenant_id='acme', session_id='s-hyd-unk')
            assert b_after is not None
            self.assertEqual(b_after['state'], 'workspace_lost')

    def test_hydration_timeout_freezes_and_failed_reset_preserves_or_freezes(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            ws_id = derive_sandbox_workspace_id('acme', 's1')

            # 1. Deterministic 400 failure on reset=True preserves original workspace_lost binding untouched!
            stub.workspaces.pop(ws_id, None)
            rt.get_session_sandbox('acme', 'alice', 'acme', 's1')
            sbx_store = rt._get_sandbox_state_store(create=False)
            assert sbx_store is not None
            b_before = sbx_store.get_binding(tenant_id='acme', session_id='s1')
            assert b_before is not None and b_before['state'] == 'workspace_lost'

            stub.fail_create_with = SandboxBoundaryError(400, 'sandbox-bad-request', 'invalid cap')
            with self.assertRaises(SandboxBoundaryError):
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            b_after_400 = sbx_store.get_binding(tenant_id='acme', session_id='s1')
            assert b_after_400 is not None
            self.assertEqual(b_after_400['state'], 'workspace_lost')
            self.assertEqual(b_after_400['allocation_gen'], b_before['allocation_gen'])
            self.assertEqual(b_after_400['lifecycle_op_id'], '')

            # 2. Ambiguous 503 failure on reset=True freezes binding (outcome_unknown)!
            stub.fail_create_with = SandboxBoundaryError(503, 'sandbox-upstream-timeout', 'timeout')
            with self.assertRaises(SandboxBoundaryError):
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            b_frozen = sbx_store.get_binding(tenant_id='acme', session_id='s1')
            assert b_frozen is not None
            self.assertTrue(bool(b_frozen['lifecycle_op_id']))
            # Second reset is blocked until reconciled!
            stub.fail_create_with = None
            with self.assertRaises(SandboxStateConflictError):
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            # Reconcile failed reset -> unfreezes binding cleanly!
            sbx_store.reconcile_operation(
                operation_id=b_frozen['lifecycle_op_id'],
                reconciled_by='principal:admin',
                observed_status='failed',
                note='verified not allocated',
            )
            rebound = rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            self.assertTrue(rebound['attached'])

            # 3. Hydration 504 timeout freezes binding in `hydrating` with `outcome_unknown`!
            rt.hibernate_session_sandbox('acme', 'alice', 'acme', 's1')
            stub.fail_hydrate_with = SandboxBoundaryError(504, 'sandbox-hydrate-timeout', 'timeout')
            with self.assertRaises(SandboxBoundaryError) as ctx_h:
                rt.hydrate_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertEqual(ctx_h.exception.error_code, 'sandbox-hydrate-outcome-unknown')
            b_hyd_frozen = sbx_store.get_binding(tenant_id='acme', session_id='s1')
            assert b_hyd_frozen is not None
            self.assertEqual(b_hyd_frozen['state'], 'hydrating')
            self.assertTrue(bool(b_hyd_frozen['lifecycle_op_id']))

    def test_uint64_generation_boundaries(self) -> None:
        self.assertEqual(format_uint64_text(2**63), '9223372036854775808')
        self.assertEqual(format_uint64_text(UINT64_MAX), '18446744073709551615')
        self.assertEqual(parse_uint64_text('18446744073709551615'), UINT64_MAX)
        for bad in (-1, UINT64_MAX + 1, True, '01', '18446744073709551616', '', ' 1 ', None):
            with self.assertRaises(ValueError):
                parse_uint64_text(bad)

        with tempfile.TemporaryDirectory() as td:
            st = SqliteSandboxStateStore(Path(td) / 'sbx.sqlite')
            self.addCleanup(st.close)
            b, _ = st.claim_or_get_binding(
                tenant_id='acme', session_id='s-u64', connection_id='c1', connection_revision=1,
                adapter_kind='neutral_http', approved_profiles=['workspace'], network_policy_ref='',
                guarantee_tier='durable_dedup_exec', endpoint_fencing_proven=True, remote_workspace_id='w1',
            )
            st.update_binding_state(
                tenant_id='acme', session_id='s-u64', new_state='active',
                expected_allocation_gen=b['allocation_gen'], remote_generation=2**63,
            )
            st.record_observed_hibernation(
                tenant_id='acme', session_id='s-u64',
                expected_allocation_gen=b['allocation_gen'], hibernation_gen=UINT64_MAX,
            )
            loaded = st.get_binding(tenant_id='acme', session_id='s-u64')
            assert loaded is not None
            self.assertEqual(loaded['remote_generation'], 2**63)
            self.assertEqual(loaded['hibernation_gen'], UINT64_MAX)

            # ComputerTimelineStore recording `workspace_generation` TEXT storage handles 2^63 and UINT64_MAX losslessly!
            from veronica.computer_store import ComputerTimelineStore
            comp = ComputerTimelineStore(Path(td) / 'computer', 'acme')
            self.addCleanup(comp.close)
            ok_rec, rec_row, _ = comp.begin_recording_operation(
                session_id='s-u64', principal_id='alice', workspace_id='w1',
                op_id='op-u64', idempotency_key='idem-u64', workspace_generation=UINT64_MAX,
            )
            self.assertTrue(ok_rec)
            assert rec_row is not None
            self.assertEqual(rec_row['workspace_generation'], UINT64_MAX)
            recs = comp.list_recordings('s-u64')
            self.assertEqual(recs[0]['workspace_generation'], UINT64_MAX)

        # Neutral HTTP adapter strictly parses UINT64_MAX without signed-64 truncation!
        srv_u64 = _NeutralMockServer(initial_generation=UINT64_MAX)
        url_u64 = srv_u64.start()
        self.addCleanup(srv_u64.stop)
        port_u64 = int(url_u64.rsplit(':', 1)[-1])
        egress_u64 = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port_u64,),
            allow_http_for_loopback_only=True,
        )
        ad_u64 = NeutralHttpSandboxAdapter(
            base_url=url_u64, egress_policy=egress_u64, tenant_id='acme', service_identity=url_u64
        )
        ws_u64 = ad_u64.create_workspace(
            allocation_id='alloc-u64', idempotency_key='alloc-u64', fencing_token=1,
            profiles=['veronica.sandbox.workspace@1.0.0/workspace-v1'],
        )
        self.assertEqual(ws_u64['generation'], UINT64_MAX)
        insp_u64 = ad_u64.inspect_workspace(ws_u64['remote_workspace_id'])
        self.assertEqual(insp_u64['generation'], UINT64_MAX)


class TestSandboxConcurrencyAndLeases(unittest.TestCase):
    def test_dual_runtime_foreground_lease_blocks_idle_hibernation_and_renew_fencing(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt_a = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            rt_b = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt_a.close)
            self.addCleanup(rt_b.close)
            _bootstrap_session(rt_a)
            rt_a.ensure_session_sandbox('acme', 'alice', 'acme', 's1')

            sbx_store = rt_a._get_sandbox_state_store(create=False)
            assert sbx_store is not None
            # Runtime A acquires foreground lease; Runtime B tries to reap idle -> MUST skip!
            with rt_a._sandbox_foreground_lease('acme', 's1', lease_kind='turn', ttl_seconds=120.0) as lease_pair:
                assert lease_pair is not None
                lid, epoch = lease_pair
                # Renewal increments epoch cleanly
                epoch2 = sbx_store.renew_foreground_lease(lease_id=lid, expected_epoch=epoch, ttl_seconds=120.0)
                self.assertEqual(epoch2, epoch + 1)
                # Stale epoch rejected!
                with self.assertRaises(SandboxStateConflictError):
                    sbx_store.renew_foreground_lease(lease_id=lid, expected_epoch=epoch, ttl_seconds=120.0)
                # Dual runtime B sees lease atomically in shared SQLite WAL and skips hibernation!
                r_busy = rt_b.reap_idle_sandboxes(now=time.time() + 10.0, idle_hibernate_seconds=0.001)
                self.assertEqual(r_busy['workspaces_hibernated'], 0)
                self.assertEqual(sum(1 for c in stub.calls if c[0] == 'hibernate_workspace'), 0)

            # Once foreground lease is released and idle window passes, Runtime B hibernates cleanly!
            r_idle = rt_b.reap_idle_sandboxes(now=time.time() + 600.0, idle_hibernate_seconds=300.0)
            self.assertEqual(r_idle['workspaces_hibernated'], 1)

            # Automatic TTL/3 heartbeat renewal AND lost-lease cancellation signal!
            rt_a.hydrate_session_sandbox('acme', 'alice', 'acme', 's1')
            cancel_ev = threading.Event()
            with rt_a._sandbox_foreground_lease(
                'acme', 's1', lease_kind='turn_stream', ttl_seconds=0.4,
                renew_interval_seconds=0.08, cancel_event=cancel_ev,
            ) as fg_h:
                time.sleep(0.22)
                self.assertGreaterEqual(fg_h.epoch, 2)
                self.assertFalse(cancel_ev.is_set())
                # Externally fence/delete the lease row -> heartbeat detects loss and fires cancel_event!
                sbx_store._conn.execute('DELETE FROM sandbox_activity_leases WHERE lease_id = ?', (fg_h.lease_id,))
                sbx_store._conn.commit()
                self.assertTrue(cancel_ev.wait(timeout=1.5))
                self.assertTrue(fg_h.lost_event.is_set())

            # Running `agent_run_intents` row blocks idle hibernation via `has_active_turn_lease`!
            with rt_a._lease_agent_runner('acme', 'alice', 'acme') as runner_a:
                runner_a._store.register_run_intent(
                    tenant_id='acme', run_id='run-active-1', principal_id='alice',
                    session_id='s1', execution_id='exec-1',
                )
            r_intent_busy = rt_b.reap_idle_sandboxes(now=time.time() + 1200.0, idle_hibernate_seconds=60.0)
            self.assertEqual(r_intent_busy['workspaces_hibernated'], 0)
            with rt_a._lease_agent_runner('acme', 'alice', 'acme') as runner_a:
                runner_a._store.complete_run_intent(tenant_id='acme', run_id='run-active-1', final_state='completed')

            # Legacy attach/detach bumps `state_version` across dual runtimes so replica B sees new signature!
            b_initial = sbx_store.get_binding(tenant_id='acme', session_id='s1')
            assert b_initial is not None
            rt_a.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
            b_after_attach = sbx_store.get_binding(tenant_id='acme', session_id='s1')
            assert b_after_attach is not None
            self.assertGreater(b_after_attach['state_version'], b_initial['state_version'])
            rt_a.detach_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
            b_after_detach = sbx_store.get_binding(tenant_id='acme', session_id='s1')
            assert b_after_detach is not None
            self.assertGreater(b_after_detach['state_version'], b_after_attach['state_version'])

    def test_concurrent_409_create_convergence_and_missing_proof_rejection(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            # 1. Real two-thread concurrent create race -> 1 creates, 1 converges cleanly on verified 409!
            stub.create_barrier = threading.Barrier(2)
            results: List[Dict[str, Any]] = []
            errors: List[Exception] = []

            def _worker() -> None:
                try:
                    results.append(rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'capabilities': ['coding', 'office']}))
                except Exception as exc:
                    errors.append(exc)

            t1 = threading.Thread(target=_worker)
            t2 = threading.Thread(target=_worker)
            t1.start()
            t2.start()
            t1.join(timeout=10.0)
            t2.join(timeout=10.0)
            stub.create_barrier = None
            self.assertEqual(errors, [])
            self.assertEqual(len(results), 2)
            self.assertEqual(sum(1 for r in results if r['created']), 1)
            self.assertTrue(all(r['attached'] for r in results))

            # 2. Completely MISSING ownership proof on 409 MUST fail closed!
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-missing-proof', 'grant_id': 'g1'})
            ws_missing = derive_sandbox_workspace_id('acme', 's-missing-proof')
            stub.workspaces[ws_missing] = {
                'id': ws_missing,
                'slots': [{'capability': 'coding'}],
                'network_policy_ref': 'isolated',
                'generation': 1,
                # NO owner_tenant_id / owner_session_id!
            }
            with self.assertRaises(SandboxBoundaryError) as ctx_miss:
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-missing-proof')
            self.assertEqual(ctx_miss.exception.status_code, 409)

            # 3. Missing generation proof on 409 MUST fail closed!
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-missing-gen', 'grant_id': 'g1'})
            ws_nogen = derive_sandbox_workspace_id('acme', 's-missing-gen')
            stub.workspaces[ws_nogen] = {
                'id': ws_nogen,
                'slots': [{'capability': 'coding'}],
                'network_policy_ref': 'isolated',
                'owner_tenant_id': 'acme',
                'owner_session_id': 's-missing-gen',
                # NO generation!
            }
            with self.assertRaises(SandboxBoundaryError) as ctx_ng:
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-missing-gen')
            self.assertEqual(ctx_ng.exception.status_code, 409)

            # 4. Mismatched owner on 409 MUST fail closed!
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's2', 'grant_id': 'g1'})
            ws_id2 = derive_sandbox_workspace_id('acme', 's2')
            stub.workspaces[ws_id2] = {
                'id': ws_id2,
                'slots': [{'capability': 'coding'}],
                'network_policy_ref': 'isolated',
                'owner_tenant_id': 'other-tenant',
                'owner_session_id': 's2',
                'generation': 1,
            }
            with self.assertRaises(SandboxBoundaryError) as ctx_409:
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's2')
            self.assertEqual(ctx_409.exception.status_code, 409)

    def test_dual_worker_claim_due_erasure_jobs_epoch_fencing(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            comp = rt._get_computer_store('acme')
            job_id = comp.record_erasure_job(
                session_id='s-erase',
                workspace_id='ws-erase',
                pending_refs=[{'kind': 'sqlite_wal_checkpoint', 'id': 'sqlite:wal_checkpoint_busy', 'state': 'pending'}],
                last_error='busy',
            )
            t0 = time.time() + 1.0
            claimed_a = comp.claim_due_erasure_jobs(owner='worker-a', now=t0, lease_seconds=30.0)
            self.assertEqual(len(claimed_a), 1)
            self.assertEqual(claimed_a[0]['claim_epoch'], 1)
            # Worker B cannot steal active lease
            self.assertEqual(comp.claim_due_erasure_jobs(owner='worker-b', now=t0 + 5.0, lease_seconds=30.0), [])
            # After lease expiry, Worker B claims with epoch=2
            claimed_b = comp.claim_due_erasure_jobs(owner='worker-b', now=t0 + 60.0, lease_seconds=30.0)
            self.assertEqual(len(claimed_b), 1)
            self.assertEqual(claimed_b[0]['claim_epoch'], 2)
            # Stale Worker A update with epoch=1 is fenced and rejected!
            ok_stale = comp.update_erasure_job_progress(
                job_id=job_id, claim_owner='worker-a', claim_epoch=1,
                pending_refs=[], status='completed', now=t0 + 61.0,
            )
            self.assertFalse(ok_stale)
            # Worker B update with epoch=2 succeeds!
            ok_fresh = comp.update_erasure_job_progress(
                job_id=job_id, claim_owner='worker-b', claim_epoch=2,
                pending_refs=[], status='completed', now=t0 + 62.0,
            )
            self.assertTrue(ok_fresh)


class TestSandboxCleanupAndDr09(unittest.TestCase):
    def test_crash_between_delete_session_and_teardown_recovered_via_outbox(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt1 = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            _bootstrap_session(rt1)
            rt1.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            self.assertIn(ws_id, stub.workspaces)

            # Simulate process crash immediately after delete_session() commit before teardown completes!
            with patch.object(rt1, '_acquire_session_cleanup_outbox_for_sync', side_effect=RuntimeError('process-crash')):
                with self.assertRaises(RuntimeError):
                    rt1.delete_agent_session('acme', 'alice', 'acme', 's1')
            rt1.close()

            # Fresh runtime starts up and runs maintenance pass -> recovers via transactional outbox!
            rt2 = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt2.close)
            m1 = rt2.run_sandbox_maintenance_pass(now=time.time() + 1.0)
            self.assertEqual(m1['outbox_claimed'], 1)
            self.assertEqual(m1['outbox_completed'], 1)
            self.assertNotIn(ws_id, stub.workspaces)

            # Second maintenance pass claims ZERO duplicate outbox rows!
            destroys_before = sum(1 for c in stub.calls if c[0] == 'destroy_workspace')
            m2 = rt2.run_sandbox_maintenance_pass(now=time.time() + 100.0)
            self.assertEqual(m2['outbox_claimed'], 0)
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'destroy_workspace'), destroys_before)

    def test_pre_dispatch_dispatched_unknown_prevents_blind_resend(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            # Seed real lease, slot grant, and recording on normal teardown path
            rt.issue_session_sandbox_grant('acme', 'alice', 'acme', 's1', {'capability': 'desktop', 'access_mode': 'view'})
            rt.issue_session_computer_connection('acme', 'alice', 'acme', 's1', {'slot': 'full', 'protocol_profile': 'product-terminal.v1', 'access_mode': 'view'})
            comp = rt._get_computer_store('acme')
            comp.upsert_recording(recording_id='rec-99', session_id='s1', principal_id='alice', workspace_id=ws_id, state='ready')
            stub.recordings['rec-99'] = {'recording_id': 'rec-99', 'state': 'ready'}

            # Normal delete_agent_session fails with 503 during remote destroy & delete -> MUST persist
            # pre-delete manifest + `dispatched_unknown` BEFORE every remote call!
            stub.fail_destroy_with = SandboxBoundaryError(503, 'upstream-timeout', 'timeout')
            stub.fail_delete_recording_with = SandboxBoundaryError(503, 'upstream-timeout', 'timeout')
            del_doc = rt.delete_agent_session('acme', 'alice', 'acme', 's1')
            self.assertEqual(del_doc['sandbox_teardown'], 'deferred_erasure_job')
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'destroy_workspace'), 1)
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'delete_recording'), 1)
            jobs = comp.list_erasure_jobs()
            self.assertEqual(len(jobs), 1)
            for ref in jobs[0]['pending_refs']:
                self.assertEqual(ref['state'], 'dispatched_unknown')
                self.assertTrue(bool(ref.get('dispatch_attempt_id')))

            # Remote actually deleted them before timeout and returns explicit `state='deleted'` on read-only inspect!
            stub.fail_destroy_with = None
            stub.fail_delete_recording_with = None
            stub.workspaces.pop(ws_id, None)
            stub.deleted_workspaces.add(ws_id)
            stub.recordings.pop('rec-99', None)
            stub.deleted_recordings.add('rec-99')

            # Second pass after backoff MUST reconcile strictly read-only (`inspect_workspace` / `get_recording`), NEVER re-dispatching destroy/delete!
            m2 = rt.run_sandbox_maintenance_pass(now=time.time() + 600.0)
            self.assertEqual(m2['erasure_jobs_completed'], 1)
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'destroy_workspace'), 1)
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'delete_recording'), 1)
            self.assertGreaterEqual(sum(1 for c in stub.calls if c[0] == 'inspect_workspace'), 1)
            self.assertGreaterEqual(sum(1 for c in stub.calls if c[0] == 'get_recording'), 1)

            # DR-09: bare HTTP 404 WITHOUT positive deletion proof MUST quarantine, NEVER blindly mark completed!
            comp.record_erasure_job(
                session_id='s-404',
                workspace_id='ws-bare-404',
                pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-bare-404', 'state': 'dispatched_unknown', 'dispatch_attempt_id': 'disp_1'}],
                last_error='timeout',
            )
            m3 = rt.run_sandbox_maintenance_pass(now=time.time() + 700.0)
            self.assertEqual(m3['erasure_jobs_quarantined'], 1)
            self.assertEqual(m3['erasure_jobs_completed'], 0)

    def test_dr09_neutral_cleanup_receipt_validation_and_single_dispatch(self) -> None:
        srv = _NeutralMockServer(cleanup_mode='202')
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[-1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td),
                sandbox_provider=UnconfiguredSandboxAdapter(),
                sandbox_egress_policy=egress,
            )
            self.addCleanup(rt.close)
            srv.bind_authority_runtime(rt)
            _bootstrap_session(rt)
            up = rt.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'neut-cln',
                'adapter_kind': 'neutral_http',
                'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec'],
            })
            # Temporarily switch to verified mode during CTK probe so probe passes cleanup check
            srv.cleanup_mode = 'verified'
            pr = rt.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'neut-cln')
            self.assertTrue(pr['ctk_report']['all_required_passed'])
            rt.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'neut-cln', {
                'state': 'active', 'expected_version': pr['connection']['version'],
            })
            ens = rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'neut-cln'})
            ws_id = ens['workspace_id']
            srv.destroy_calls.clear()
            srv.receipt_calls.clear()

            # Switch cleanup server to HTTP 202 (accepted, NOT verified deleted) -> must hold `reconciling` + `draining`!
            srv.cleanup_mode = '202'
            d_res = rt.destroy_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertFalse(d_res['destroyed'])
            ob = d_res['cleanup_obligation']
            self.assertEqual(ob['status'], 'reconciling')
            self.assertEqual(len(srv.destroy_calls), 1)

            # DR-09 single-dispatch stability: second cleanup obligation with a fresh auth_ref MUST be forbidden!
            sbx_store = rt._get_sandbox_state_store(create=False)
            assert sbx_store is not None
            with self.assertRaises(SandboxStateConflictError) as ctx_dup:
                sbx_store.create_cleanup_obligation(
                    tenant_id='acme', session_id='s1',
                    binding_id=ens['binding_id'], allocation_gen=ens['allocation_gen'],
                    cleanup_binding_id='cln:forged', authorization_ref='destroy:forged:new-ref',
                    resource_handles=[ens['binding_id']],
                )
            self.assertEqual(ctx_dup.exception.code, 'sandbox-cleanup-duplicate-attempt-forbidden')

            # Raw HTTP receipt attacks — wrong workspace, missing cleanup_binding_id,
            # wrong executor, lower fencing, AND higher fencing MUST ALL fail verification!
            for bad_rcpt in (
                {'workspace_id': 'different-ws', 'operation_id': ob['obligation_id'], 'cleanup_binding_id': ob['cleanup_binding_id'], 'verified_deleted': True, 'deletion_receipt_id': 'r-ws', 'generation': 10, 'fencing_token': ens['fencing_token'], 'executor_identity': base_url},
                {'workspace_id': ws_id, 'operation_id': ob['obligation_id'], 'verified_deleted': True, 'deletion_receipt_id': 'r-cb', 'generation': 10, 'fencing_token': ens['fencing_token'], 'executor_identity': base_url},
                {'workspace_id': ws_id, 'operation_id': ob['obligation_id'], 'cleanup_binding_id': ob['cleanup_binding_id'], 'verified_deleted': True, 'deletion_receipt_id': 'r-exec', 'generation': 10, 'fencing_token': ens['fencing_token'], 'executor_identity': 'https://forged.example'},
                {'workspace_id': ws_id, 'operation_id': ob['obligation_id'], 'cleanup_binding_id': ob['cleanup_binding_id'], 'verified_deleted': True, 'deletion_receipt_id': 'r-low', 'generation': 10, 'fencing_token': 0, 'executor_identity': base_url},
                {'workspace_id': ws_id, 'operation_id': ob['obligation_id'], 'cleanup_binding_id': ob['cleanup_binding_id'], 'verified_deleted': True, 'deletion_receipt_id': 'r-high', 'generation': 10, 'fencing_token': ens['fencing_token'] + 1, 'executor_identity': base_url},
            ):
                srv.cleanup_receipts[ob['obligation_id']] = bad_rcpt
                m_bad = rt.run_sandbox_maintenance_pass(now=time.time() + 5.0)
                self.assertEqual(m_bad['cleanup_obligations_completed'], 0, bad_rcpt)
                self.assertEqual(len(srv.destroy_calls), 1)

            # Raw adapter destroy_workspace NEVER fabricates missing/wrong workspace_id or high fencing!
            ad_raw = NeutralHttpSandboxAdapter(
                base_url=base_url, egress_policy=egress, tenant_id='acme', service_identity=base_url
            )
            for bad_mode in ('bad_ws', 'missing_cb', 'high_fence', 'bad_exec', 'bad_gen'):
                srv.cleanup_mode = bad_mode
                ws_tmp = ad_raw.create_workspace(
                    allocation_id=f'tmp-{bad_mode}', idempotency_key=f'tmp-{bad_mode}', fencing_token=2,
                    profiles=['veronica.sandbox.workspace@1.0.0/workspace-v1'],
                )
                cb_t, adm_t, eff_t = srv.issue_valid(ws_tmp['remote_workspace_id'])
                d_bad = ad_raw.destroy_workspace(
                    ws_tmp['remote_workspace_id'], expected_generation=10, fencing_token=2,
                    operation_id=f'op-{bad_mode}', cleanup_binding_id=cb_t,
                    bp04_admission_ref=adm_t,
                    bp03_effect_auth_ref=eff_t,
                )
                self.assertFalse(d_bad['verified_deleted'], bad_mode)
            srv.cleanup_mode = '202'

            # Valid receipt matching full tuple -> completes via read-only reconciliation + binding becomes `revoked`!
            srv.cleanup_receipts[ob['obligation_id']] = {
                'workspace_id': ws_id,
                'operation_id': ob['obligation_id'],
                'cleanup_binding_id': ob['cleanup_binding_id'],
                'verified_deleted': True,
                'deletion_receipt_id': 'rcpt-valid-full',
                'generation': 10,
                'fencing_token': ens['fencing_token'],
                'executor_identity': base_url,
            }
            m_ok = rt.run_sandbox_maintenance_pass(now=time.time() + 10.0)
            self.assertEqual(m_ok['cleanup_obligations_completed'], 1)
            self.assertEqual(len(srv.destroy_calls), 1 + 5)  # 1 session destroy + 5 raw adapter negative tests
            self.assertGreaterEqual(len(srv.receipt_calls), 6)
            b_final = sbx_store.get_binding(tenant_id='acme', session_id='s1')
            assert b_final is not None
            self.assertEqual(b_final['state'], 'revoked')

            # Revoking CleanupExecutorBinding blocks reconciling completion (quarantines immediately!)
            rt.create_agent_session('acme', 'alice', 'acme', {'session_id': 's-rev-cb', 'grant_id': 'g1'})
            ens2 = rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-rev-cb', {'connection_id': 'neut-cln'})
            srv.cleanup_mode = '202'
            d2 = rt.destroy_session_sandbox('acme', 'alice', 'acme', 's-rev-cb')
            ob2 = d2['cleanup_obligation']
            sbx_store.revoke_cleanup_bindings(tenant_id='acme', connection_id='neut-cln', reason='security-revoke')
            srv.cleanup_receipts[ob2['obligation_id']] = {
                'workspace_id': ens2['workspace_id'],
                'operation_id': ob2['obligation_id'],
                'cleanup_binding_id': ob2['cleanup_binding_id'],
                'verified_deleted': True,
                'deletion_receipt_id': 'rcpt-after-revoke',
                'generation': 10,
                'fencing_token': ens2['fencing_token'],
                'executor_identity': base_url,
            }
            m_rev = rt.run_sandbox_maintenance_pass(now=time.time() + 15.0)
            self.assertEqual(m_rev['cleanup_obligations_completed'], 0)
            self.assertEqual(m_rev['cleanup_obligations_quarantined'], 1)

    def test_typed_erasure_refs_and_hardened_erase_workspace_validation(self) -> None:
        self.assertEqual(classify_failed_computer_path('sqlite:wal_checkpoint_busy')['kind'], 'sqlite_wal_checkpoint')
        self.assertEqual(classify_failed_computer_path('recording_blob:obj-123')['kind'], 'recording_blob')
        self.assertEqual(classify_failed_computer_path('frames/f1.png')['kind'], 'local_asset')
        self.assertEqual(classify_failed_computer_path('/etc/passwd')['state'], 'quarantined')
        self.assertEqual(classify_failed_computer_path('../escape.png')['state'], 'quarantined')

        # Hardened ShellEchoSandboxAdapter.erase_workspace rejects missing/non-zero counts and NEVER calls destroy_workspace
        adapter = ShellEchoSandboxAdapter('http://127.0.0.1:1')
        base_erasure = {
            'workspace_id': 'ws-1',
            'workspace_generation': 1,
            'receipt_id': 'er-1',
            'state': 'ERASED',
            'digest_sha256': 'a' * 64,
            'remaining_volumes': 0,
        }
        with patch.object(adapter, 'destroy_workspace', side_effect=AssertionError('must never fallback to destroy')) as mock_dest:
            with patch.object(adapter, '_request', return_value=(dict(base_erasure), None)):
                # Missing `remaining_snapshots` MUST fail closed (never default to 0)!
                with self.assertRaises(SandboxBoundaryError) as ctx_miss:
                    adapter.erase_workspace('ws-1', expected_generation=1)
                self.assertEqual(ctx_miss.exception.error_code, 'sandbox-invalid-erasure-payload')
            with patch.object(adapter, '_request', return_value=({**base_erasure, 'remaining_volumes': 1, 'remaining_snapshots': 0}, None)):
                with self.assertRaises(SandboxBoundaryError) as ctx_rem:
                    adapter.erase_workspace('ws-1', expected_generation=1)
                self.assertEqual(ctx_rem.exception.error_code, 'sandbox-invalid-erasure-payload')
            with patch.object(adapter, '_request', return_value=({**base_erasure, 'remaining_snapshots': 0}, None)):
                ok_doc = adapter.erase_workspace('ws-1', expected_generation=1)
                self.assertEqual(ok_doc['state'], 'ERASED')
            self.assertEqual(mock_dest.call_count, 0)


class TestSandboxCompatEfficiencyAndWorker(unittest.TestCase):
    def test_minimal_neutral_provider_runtime_tool_parity_and_strict_manifest_bools(self) -> None:
        # String "false" / "true" MUST fail closed to False in manifest parsing!
        srv = _NeutralMockServer(dynamic_capabilities_flag='true', hibernation_flag='false')
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[-1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td),
                sandbox_provider=UnconfiguredSandboxAdapter(),
                sandbox_egress_policy=egress,
            )
            self.addCleanup(rt.close)
            srv.bind_authority_runtime(rt)
            _bootstrap_session(rt)
            rt.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'min-neut',
                'adapter_kind': 'neutral_http',
                'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec'],
            })
            pr = rt.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'min-neut')
            self.assertTrue(pr['ctk_report']['all_required_passed'])
            # String flags MUST NOT enable optional extensions!
            self.assertFalse(pr['ctk_report']['endpoint_evidence']['attach_capability_fencing_proven'])
            self.assertFalse(pr['ctk_report']['endpoint_evidence']['hibernate_fencing_proven'])
            rt.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'min-neut', {
                'state': 'active', 'expected_version': pr['connection']['version'],
            })

            # Minimal Neutral provider exposes ONLY `sandbox_exec` with ZERO legacy `coding`/`office`/`full`/`/mnt/user-data` in serialized tool schema!
            tdefs, _, _ = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's1', {'enable_sandbox_tools': True, 'work_order_id': 'wo-1'}
            )
            sbx_defs = [td_i for td_i in tdefs if td_i.name.startswith('sandbox_') or td_i.name == 'present_files']
            self.assertEqual({td_i.name for td_i in sbx_defs}, {'sandbox_exec'})
            serialized_tools = json.dumps([
                {'name': td_i.name, 'description': td_i.description, 'parameters': json.loads(td_i.parameters_json)}
                for td_i in sbx_defs
            ])
            self.assertNotIn('/mnt/user-data', serialized_tools)
            self.assertNotIn('coding', serialized_tools)
            self.assertNotIn('office', serialized_tools)
            self.assertNotIn('"full"', serialized_tools)

            # Runtime context uses Neutral mode with ZERO legacy `coding` or `/mnt/user-data` assumptions!
            ctx = rt._build_turn_runtime_context(
                'acme', 'alice', 'acme', 's1', {}, sandbox_enabled=True, planner_enabled=False
            )
            assert ctx is not None
            self.assertIn('[Sandbox Neutral Provider Mode]', ctx)
            self.assertNotIn('/mnt/user-data', ctx)
            self.assertNotIn('`coding`', ctx)

            # Exec routes cleanly to Neutral connection!
            ex = rt.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo hi'})
            self.assertEqual(ex['connection_id'], 'min-neut')
            self.assertEqual(ex['exec']['result']['stdout'], 'neutral-ok')

    def test_neutral_runtime_full_extensions_attach_detach_hibernate_hydrate(self) -> None:
        """End-to-end real Neutral runtime execution of list/attach/detach/hibernate/hydrate."""
        srv = _NeutralMockServer(dynamic_capabilities_flag=True, hibernation_flag=True)
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[-1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td), sandbox_provider=UnconfiguredSandboxAdapter(), sandbox_egress_policy=egress
            )
            self.addCleanup(rt.close)
            srv.bind_authority_runtime(rt)
            _bootstrap_session(rt)
            rt.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'neut-ext',
                'adapter_kind': 'neutral_http',
                'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec', 'document_render'],
            })
            pr = rt.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'neut-ext')
            self.assertTrue(pr['ctk_report']['all_required_passed'])
            self.assertTrue(all(pr['ctk_report']['endpoint_evidence'].values()))
            rt.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'neut-ext', {
                'state': 'active', 'expected_version': pr['connection']['version'],
            })

            # List capabilities via Neutral catalog port
            caps_res = rt.list_tenant_sandbox_capabilities('acme', 'alice', 'acme')
            self.assertIn('office', [c['id'] for c in caps_res['capabilities']])

            # Attach & detach `office` (mapped to canonical `document_render` profile ref!)
            att = rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
            self.assertTrue(att['ensured']['attached'])
            self.assertEqual(att['profile_ref'], 'veronica.sandbox.document_render@1.0.0/document-render-v1')
            det = rt.detach_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
            self.assertTrue(det['detached']['detached'])

            # Hibernate & hydrate Neutral workspace end-to-end!
            hib = rt.hibernate_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertTrue(hib['hibernated'])
            hyd = rt.hydrate_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertEqual(hyd['binding']['state'], 'active')

    def test_per_endpoint_ctk_fencing_evidence_gates_neutral_extensions(self) -> None:
        # Provider declares both extensions=True, but FAILS attach fencing check!
        srv = _NeutralMockServer(
            dynamic_capabilities_flag=True,
            hibernation_flag=True,
            enforce_attach_fencing=False,
        )
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[-1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        adapter = NeutralHttpSandboxAdapter(
            base_url=base_url, egress_policy=egress, tenant_id='acme', service_identity=base_url
        )
        report = verify_sandbox_adapter(adapter, cleanup_auth_fixture=srv)
        self.assertTrue(report.endpoint_evidence['exec_fencing_proven'])
        self.assertFalse(report.endpoint_evidence['attach_capability_fencing_proven'])
        self.assertTrue(report.endpoint_evidence['detach_capability_fencing_proven'])
        self.assertTrue(report.endpoint_evidence['hibernate_fencing_proven'])
        self.assertTrue(report.endpoint_evidence['hydrate_fencing_proven'])
        self.assertTrue(report.endpoint_evidence['cleanup_receipt_proven'])

        # Now enforce attach fencing -> all 6 per-endpoint proofs pass!
        srv.enforce_attach_fencing = True
        report_ok = verify_sandbox_adapter(adapter, cleanup_auth_fixture=srv)
        self.assertTrue(all(report_ok.endpoint_evidence.values()), report_ok.endpoint_evidence)

    def test_provider_catalog_ttl_cache_cold_skip_and_immediate_policy_tightening(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub, enforce_capability_entitlements=True)
            self.addCleanup(rt.close)
            _set_entitlement(rt, 'acme', allowed_sandbox_profiles=['workspace', 'exec', 'document_render'])
            _bootstrap_session(rt)
            stub.calls.clear()

            # Multiple catalog consumers + cold-start runtime context -> ONLY 1 upstream list_capabilities & 0 exec probes!
            c1 = rt._list_entitled_sandbox_capabilities('acme', session_id='s1')
            c2 = rt.list_tenant_sandbox_capabilities('acme', 'alice', 'acme')['capabilities']
            ctx = rt._build_turn_runtime_context('acme', 'alice', 'acme', 's1', {}, sandbox_enabled=True, planner_enabled=False)
            self.assertIn('office', [c['id'] for c in c1])
            self.assertIn('office', [c['id'] for c in c2])
            self.assertIn('`office`', ctx or '')
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'list_capabilities'), 1)
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'exec_in_workspace'), 0)

            # Tighten live entitlement (revoke `document_render`) -> takes effect IMMEDIATELY without waiting for cache TTL!
            _set_entitlement(rt, 'acme', allowed_sandbox_profiles=['workspace', 'exec'], expected_version=1)
            c3 = rt._list_entitled_sandbox_capabilities('acme', session_id='s1')
            self.assertNotIn('office', [c['id'] for c in c3])
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'list_capabilities'), 1)

    def test_legacy_db_upgrade_grace_window_and_worker_drain_safety(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            db_path = Path(td) / 'sandbox_state.sqlite'
            # Create pre-upgrade legacy `sandbox_bindings` table WITHOUT the 6 new columns and an old `updated_at`
            conn = sqlite3.connect(str(db_path))
            conn.execute(
                """
                CREATE TABLE sandbox_bindings (
                    tenant_id TEXT NOT NULL, session_id TEXT NOT NULL, binding_id TEXT NOT NULL,
                    connection_id TEXT NOT NULL, connection_revision INTEGER NOT NULL, adapter_kind TEXT NOT NULL,
                    approved_profiles_json TEXT NOT NULL, network_policy_ref TEXT NOT NULL,
                    guarantee_tier TEXT NOT NULL, endpoint_fencing_proven INTEGER NOT NULL,
                    state TEXT NOT NULL, allocation_gen INTEGER NOT NULL, fencing_token INTEGER NOT NULL,
                    remote_workspace_id TEXT NOT NULL DEFAULT '', created_at REAL NOT NULL, updated_at REAL NOT NULL,
                    PRIMARY KEY (tenant_id, session_id)
                )
                """
            )
            conn.execute(
                """
                INSERT INTO sandbox_bindings VALUES (
                    'acme', 's-old', 'sbb_old', 'rich-stub-composable', 1, 'legacy_composable',
                    '["veronica.sandbox.workspace@1.0.0/workspace-v1"]', '', 'single_dispatch_attempt', 0,
                    'active', 1, 1, 'ws_old', 1000.0, 1000.0
                )
                """
            )
            conn.commit()
            conn.close()

            before_mig = time.time()
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub, sandbox_maintenance_interval_seconds=60.0)
            sbx_store = rt._get_sandbox_state_store(create=True)
            assert sbx_store is not None
            migrated = sbx_store.get_binding(tenant_id='acme', session_id='s-old')
            assert migrated is not None
            # Upgrade grace window: last_activity_at backfilled to migration_now, NOT historical 1000.0!
            self.assertGreaterEqual(migrated['last_activity_at'], before_mig - 1.0)
            reap_now = rt.reap_idle_sandboxes(now=before_mig + 10.0, idle_hibernate_seconds=300.0)
            self.assertEqual(reap_now['workspaces_hibernated'], 0)

            # Worker thread started cleanly and drains cleanly even when interrupted mid-pass!
            self.assertIsNotNone(rt._sandbox_maintenance._thread)
            self.assertTrue(rt._sandbox_maintenance._thread.is_alive())
            # Trigger mid-pass drain while maintenance pass is running -> stops cleanly and releases lifecycle lease!
            pass_entered = threading.Event()
            orig_reap = rt._sandbox_maintenance._process_session_cleanup_outbox

            def _slow_phase(now_ts: float, metrics_d: Dict[str, Any]) -> None:
                pass_entered.set()
                rt._lifecycle.stop_event.wait(timeout=2.0)
                orig_reap(now_ts, metrics_d)

            with patch.object(rt._sandbox_maintenance, '_process_session_cleanup_outbox', side_effect=_slow_phase):
                pass_t = threading.Thread(target=rt.run_sandbox_maintenance_pass, daemon=True)
                pass_t.start()
                self.assertTrue(pass_entered.wait(timeout=2.0))
                rt.close()
                pass_t.join(timeout=3.0)
            self.assertFalse(rt._sandbox_maintenance._thread.is_alive())
            self.assertFalse(pass_t.is_alive())

        # Thread.start() failure releases RuntimeLifecycleManager background lease without leak!
        with tempfile.TemporaryDirectory() as td2:
            rt2 = MultiTenantPlatformRuntime(Path(td2), sandbox_provider=stub)
            self.addCleanup(rt2.close)
            with patch('threading.Thread.start', side_effect=RuntimeError('cannot-start-thread')):
                with self.assertRaises(RuntimeError):
                    rt2._sandbox_maintenance.start_background_worker(interval_seconds=10.0)
            # Runtime closes cleanly without hanging on leaked background lease!
            rt2.close()


class TestSandboxAdversarialGovernanceRegressions(unittest.TestCase):
    """Permanent adversarial regressions covering receipt, HITL, capability, and cleanup boundary invariants."""

    def test_strict_receipt_rejects_bool_id_and_padded_workspace(self) -> None:
        from veronica.adapters.sandbox_provider_adapters import (
            NeutralHttpSandboxAdapter,
            ShellEchoProviderAdapter,
        )

        # Fake HTTP client returning crafted malicious receipt payloads
        class _CraftedClient:
            def __init__(self) -> None:
                self.payload: Dict[str, Any] = {}

            def request_json(self, method: str, url: str, *, payload: Any = None, headers: Any = None, timeout: float = 10.0):
                return 200, {}, dict(self.payload)

        reg = LogicalSecretRegistry()
        for sid_name, svc in (('sec-n', 'https://neutral.example'), ('sec-s', 'https://shellecho.example')):
            reg.register_secret(f'{sid_name}-api', tenant_id='acme', service_identity=svc, purpose='sandbox_api', auth_mode='bearer', secret_value='tok1')
            reg.register_secret(f'{sid_name}-cln', tenant_id='acme', service_identity=svc, purpose='sandbox_cleanup', auth_mode='bearer', secret_value='tok2')
        egress = SafeEgressPolicy(allowed_schemes=('https',), allowed_ports=(443,))

        n_ad = NeutralHttpSandboxAdapter(
            base_url='https://neutral.example', egress_policy=egress, tenant_id='acme',
            service_identity='https://neutral.example', secret_resolver=reg,
            logical_secret_id='sec-n-api', cleanup_logical_secret_id='sec-n-cln',
        )
        s_ad = ShellEchoProviderAdapter(
            base_url='https://shellecho.example', egress_policy=egress, tenant_id='acme',
            service_identity='https://shellecho.example', secret_resolver=reg,
            logical_secret_id='sec-s-api', cleanup_logical_secret_id='sec-s-cln',
        )
        n_cli, s_cli = _CraftedClient(), _CraftedClient()
        n_ad._client = n_cli  # type: ignore[assignment]
        s_ad._client = s_cli  # type: ignore[assignment]

        for label, ad, cli, ws_key, svc in (
            ('neutral', n_ad, n_cli, 'workspace_id', 'https://neutral.example'),
            ('shellecho', s_ad, s_cli, 'sandbox_id', 'https://shellecho.example'),
        ):
            base = {
                ws_key: 'w',
                'operation_id': 'op-1',
                'cleanup_binding_id': 'cb-1',
                'generation': 5,
                'fencing_token': 2,
                'executor_identity': svc,
                'verified_deleted': True,
                'deletion_receipt_id': 'rcpt-ok',
            }
            # 1) Boolean deletion_receipt_id MUST be rejected (not stringified to "True")
            cli.payload = {**base, 'deletion_receipt_id': True}
            res_bool = ad.destroy_workspace(
                'w', expected_generation=5, fencing_token=2, operation_id='op-1', cleanup_binding_id='cb-1',
            )
            self.assertFalse(res_bool['verified_deleted'], f'{label} accepted boolean receipt id')
            self.assertEqual(res_bool['deletion_receipt_id'], '')

            # 2) Whitespace-padded workspace ID " w " MUST be rejected when expecting "w"
            cli.payload = {**base, ws_key: ' w '}
            res_pad = ad.destroy_workspace(
                'w', expected_generation=5, fencing_token=2, operation_id='op-1', cleanup_binding_id='cb-1',
            )
            self.assertFalse(res_pad['verified_deleted'], f'{label} accepted padded workspace id')

            # 3) Exact valid receipt passes
            cli.payload = dict(base)
            res_ok = ad.destroy_workspace(
                'w', expected_generation=5, fencing_token=2, operation_id='op-1', cleanup_binding_id='cb-1',
            )
            self.assertTrue(res_ok['verified_deleted'], f'{label} rejected valid receipt')

        # Coordinator matcher also rejects non-str receipt_id & padded workspace_id
        ob = {
            'obligation_id': 'op-1',
            'remote_workspace_id': 'w',
            'cleanup_binding_id': 'cb-1',
            'remote_generation': '5',
            'fencing_token': 2,
            'executor_identity': 'https://neutral.example',
        }
        self.assertFalse(SandboxMaintenanceCoordinator._verify_cleanup_receipt_match(ob, {
            'verified_deleted': True, 'http_status': 200, 'deletion_receipt_id': True,
            'operation_id': 'op-1', 'remote_workspace_id': 'w', 'cleanup_binding_id': 'cb-1',
            'remote_generation': 5, 'fencing_token': 2, 'executor_identity': 'https://neutral.example',
        }))
        self.assertFalse(SandboxMaintenanceCoordinator._verify_cleanup_receipt_match(ob, {
            'verified_deleted': True, 'http_status': 200, 'deletion_receipt_id': 'r1',
            'operation_id': 'op-1', 'remote_workspace_id': ' w ', 'cleanup_binding_id': 'cb-1',
            'remote_generation': 5, 'fencing_token': 2, 'executor_identity': 'https://neutral.example',
        }))

    def test_inflight_cleanup_binding_revocation_quarantines_before_commit(self) -> None:
        srv = _NeutralMockServer()
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td),
                sandbox_provider=UnconfiguredSandboxAdapter(),
                sandbox_egress_policy=egress,
            )
            self.addCleanup(rt.close)
            srv.bind_authority_runtime(rt)
            _bootstrap_session(rt)
            rt.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'conn-rev',
                'adapter_kind': 'neutral_http',
                'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec'],
            })
            ctk = rt.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'conn-rev')
            self.assertTrue(ctk['ctk_report']['all_required_passed'])
            self.assertTrue(ctk['ctk_report']['endpoint_evidence']['cleanup_auth_rejected'])

            store = rt._get_sandbox_state_store(create=True)
            assert store is not None
            act = rt.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'conn-rev', {
                'state': 'active', 'expected_version': ctk['connection']['version'],
            })
            cb_id = act['cleanup_binding']['cleanup_binding_id']
            self.assertIn('conn-rev', act['cleanup_binding']['bp03_binding_auth_ref'])
            self.assertIn('conn-rev', act['cleanup_binding']['bp03_effect_auth_ref'])

            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'conn-rev'})

            # Revoke CleanupExecutorBinding IN-FLIGHT during destroy_workspace() BEFORE mark_cleanup_outcome commits!
            orig_build = rt._build_neutral_adapter_for_connection

            def _revoking_adapter(tid: str, conn: Mapping[str, Any]):
                ad = orig_build(tid, conn)
                orig_destroy = ad.destroy_workspace

                def _destroy_with_midflight_revoke(*a: Any, **kw: Any):
                    res = orig_destroy(*a, **kw)
                    revoked_n = store.revoke_cleanup_bindings(
                        tenant_id='acme', connection_id='conn-rev', cleanup_binding_id=cb_id, reason='midflight-revoke',
                    )
                    self.assertEqual(revoked_n, 1)
                    return res

                ad.destroy_workspace = _destroy_with_midflight_revoke  # type: ignore[method-assign]
                return ad

            with patch.object(rt, '_build_neutral_adapter_for_connection', side_effect=_revoking_adapter):
                rt.destroy_session_sandbox('acme', 'alice', 'acme', 's1')

            obs = store.list_cleanup_obligations(tenant_id='acme', session_id='s1')
            self.assertEqual(len(obs), 1)
            self.assertEqual(obs[0]['status'], 'quarantined')
            self.assertEqual(obs[0]['last_error'], 'cleanup-binding-revoked-before-commit')
            # Binding MUST stay draining (never revoked when cleanup was quarantined!)
            b_after = store.get_binding(tenant_id='acme', session_id='s1')
            assert b_after is not None
            self.assertEqual(b_after['state'], 'draining')

    def test_reentrant_teardown_cross_job_single_dispatch_and_outbox_claim_skip(self) -> None:
        stub = _RichStubSandbox()
        stub.fail_destroy_with = SandboxBoundaryError(503, 'sandbox-transport-timeout', 'timeout')
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            stub.calls.clear()

            # First teardown creates 1 erasure job and dispatches destroy_workspace ONCE (503 timeout -> dispatched_unknown)
            st1, jid1 = rt._teardown_session_sandbox_with_handoff('acme', 's1')
            self.assertEqual(st1, 'deferred_erasure_job')
            self.assertTrue(bool(jid1))
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'destroy_workspace'), 1)

            # Re-entrant second teardown MUST NOT create a second job or send a second destroy_workspace!
            rt._teardown_session_sandbox_with_handoff('acme', 's1')
            comp_store = rt._get_computer_store('acme')
            assert comp_store is not None
            jobs = comp_store.list_erasure_jobs()
            self.assertEqual(len(jobs), 1)
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'destroy_workspace'), 1)

            # Even if a separate second job with the same workspace ref were inserted directly,
            # `computer_erasure_dispatches` PRIMARY KEY guarantees ZERO duplicate remote destroy calls!
            stub.fail_destroy_with = None
            comp_store._conn.execute(
                """
                INSERT INTO computer_erasure_jobs (
                    job_id, session_id, tenant_id, workspace_id, status,
                    pending_refs_json, last_error, attempts, max_attempts,
                    next_retry_at, claim_owner, claim_epoch, claim_expires_at,
                    last_attempt_at, created_at, updated_at
                ) VALUES ('cej-manual-dup', 's1', 'acme', ?, 'pending', ?, '', 0, 8, 0, '', 0, 0, 0, ?, ?)
                """,
                (
                    ws_id,
                    json.dumps([{'kind': 'workspace_legacy', 'id': ws_id, 'ref_id': ws_id, 'state': 'pending'}]),
                    time.time(),
                    time.time(),
                ),
            )
            comp_store._conn.commit()
            rt.run_sandbox_maintenance_pass(now=time.time() + 120.0)
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'destroy_workspace'), 1)

        # Sync `delete_agent_session` MUST NOT run teardown concurrently when outbox is claimed by another owner!
        stub2 = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td2:
            rt2 = MultiTenantPlatformRuntime(Path(td2), sandbox_provider=stub2)
            self.addCleanup(rt2.close)
            _bootstrap_session(rt2, session_id='s-race')
            rt2.ensure_session_sandbox('acme', 'alice', 'acme', 's-race')
            stub2.calls.clear()

            with (
                patch.object(rt2, '_claim_session_cleanup_outbox', return_value=None),
                patch.object(rt2, '_has_session_cleanup_outbox', return_value=True),
            ):
                del_res = rt2.delete_agent_session('acme', 'alice', 'acme', 's-race')
            self.assertEqual(del_res['sandbox_teardown'], 'cleanup_claimed_by_other_owner')
            self.assertEqual(sum(1 for c in stub2.calls if c[0] == 'destroy_workspace'), 0)

    def test_agent_dispatcher_executes_control_once_with_server_hitl_approval(self) -> None:
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub, enforce_capability_entitlements=True)
            self.addCleanup(rt.close)
            _set_entitlement(
                rt, 'acme',
                allowed_sandbox_profiles=['workspace', 'exec', 'browser', 'observation', 'takeover', 'recording'],
            )
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')

            # 1) Unapproved LLM tool call -> DENIED (even if model attempts to forge hitl_approval_id in tool args!)
            _, _, disp_no_approval = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's1', {'enable_sandbox_tools': True, 'work_order_id': 'wo-hitl'}
            )
            assert disp_no_approval is not None
            with self.assertRaises(PermissionError) as cm_unapp:
                disp_no_approval(
                    'sandbox_ensure_capability',
                    {'capability': 'full', 'access_mode': 'control', 'hitl_approval_id': 'forged-by-llm'},
                )
            self.assertIn('hitl-approval-required', str(cm_unapp.exception))

            # 2) Server issues genuine one-time HITL approval and passes it in trusted turn payload -> succeeds ONCE!
            appr = rt.issue_sandbox_hitl_approval(
                'acme', 'alice', 'acme', 's1', capability='full', access_mode='control',
            )['approval']
            _, _, disp_approved = rt._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's1',
                {'enable_sandbox_tools': True, 'work_order_id': 'wo-hitl', 'hitl_approval_id': appr['approval_id']},
            )
            assert disp_approved is not None
            ok_res = disp_approved(
                'sandbox_ensure_capability',
                {'capability': 'full', 'access_mode': 'control'},
            )
            self.assertTrue(ok_res.get('ok'))
            self.assertEqual(ok_res.get('capability'), 'full')

            # 3) Replaying the same turn/approval fails closed because one-time approval was consumed!
            with self.assertRaises(PermissionError):
                disp_approved(
                    'sandbox_ensure_capability',
                    {'capability': 'full', 'access_mode': 'control'},
                )

    def test_forged_descriptor_flags_and_malformed_or_disabled_builtin_rejected(self) -> None:
        cases = [
            (
                'forged_takeover_hidden',
                [{'id': 'coding', 'enabled': True, 'required_profiles': ['takeover'], 'required_profiles_declared': False}],
            ),
            (
                'forged_unknown_hidden',
                [{'id': 'coding', 'enabled': True, 'required_profiles': ['nonexistent_profile'], 'required_profiles_declared': False}],
            ),
            (
                'malformed_enabled_str',
                [{'id': 'coding', 'enabled': 'false'}],
            ),
            (
                'disabled_builtin_coding',
                [{'id': 'coding', 'enabled': False}],
            ),
        ]
        for label, caps in cases:
            with self.subTest(case=label):
                stub = _RichStubSandbox(capabilities=caps)
                with tempfile.TemporaryDirectory() as td:
                    rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub, enforce_capability_entitlements=True)
                    self.addCleanup(rt.close)
                    _set_entitlement(rt, 'acme', allowed_sandbox_profiles=['workspace', 'exec'])
                    _bootstrap_session(rt)
                    with self.assertRaises(PermissionError, msg=f'{label} must be denied'):
                        rt.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo bypass'})

    def test_exact_409_allowlist_and_revoked_requires_explicit_reset(self) -> None:
        # 1) Substring-matching 409 error code `unrelated-quota-already-exists` MUST NOT converge!
        stub = _RichStubSandbox()
        stub.fail_create_with = SandboxBoundaryError(409, 'unrelated-quota-already-exists', 'quota conflict')
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            with self.assertRaises(SandboxBoundaryError) as cm_409:
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertEqual(cm_409.exception.error_code, 'unrelated-quota-already-exists')
            st = rt._get_sandbox_state_store(create=False)
            assert st is not None
            b = st.get_binding(tenant_id='acme', session_id='s1')
            assert b is not None
            self.assertNotEqual(b['state'], 'active')

        # 2) Legacy `destroy -> revoked -> ensure(no reset)` MUST fail 409; explicit `reset=True` recovers!
        stub2 = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td2:
            rt2 = MultiTenantPlatformRuntime(Path(td2), sandbox_provider=stub2)
            self.addCleanup(rt2.close)
            _bootstrap_session(rt2)
            rt2.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            rt2.destroy_session_sandbox('acme', 'alice', 'acme', 's1')
            with self.assertRaises(SandboxBoundaryError) as cm_rev:
                rt2.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            self.assertEqual(cm_rev.exception.error_code, 'sandbox-workspace-revoked')
            rec = rt2.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            self.assertTrue(rec['attached'])

        # 3) Neutral `destroy -> revoked -> ensure(no reset)` MUST also fail 409; `reset=True` recovers!
        srv = _NeutralMockServer()
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        with tempfile.TemporaryDirectory() as td3:
            rt3 = MultiTenantPlatformRuntime(
                Path(td3), sandbox_provider=UnconfiguredSandboxAdapter(), sandbox_egress_policy=egress
            )
            self.addCleanup(rt3.close)
            srv.bind_authority_runtime(rt3)
            _bootstrap_session(rt3)
            rt3.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'c-rev', 'adapter_kind': 'neutral_http', 'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec'],
            })
            pr3 = rt3.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-rev')
            self.assertTrue(pr3['ctk_report']['all_required_passed'])
            rt3.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'c-rev', {
                'state': 'active', 'expected_version': pr3['connection']['version'],
            })
            rt3.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'c-rev'})
            rt3.destroy_session_sandbox('acme', 'alice', 'acme', 's1')
            with self.assertRaises(SandboxBoundaryError) as cm_nrev:
                rt3.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'c-rev'})
            self.assertEqual(cm_nrev.exception.error_code, 'sandbox-workspace-revoked')
            rec3 = rt3.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'c-rev', 'reset': True})
            self.assertTrue(rec3['attached'])

    def test_fencing_lease_generation_migration_and_pagination_hardening(self) -> None:
        # 1) Missing `exec_fencing_proven` in CTK evidence MUST refuse Neutral exec!
        srv = _NeutralMockServer()
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        with tempfile.TemporaryDirectory() as td_n:
            rt_n = MultiTenantPlatformRuntime(
                Path(td_n),
                sandbox_provider=UnconfiguredSandboxAdapter(),
                sandbox_egress_policy=egress,
                enforce_capability_entitlements=True,
            )
            self.addCleanup(rt_n.close)
            srv.bind_authority_runtime(rt_n)
            _set_entitlement(rt_n, 'acme', allowed_sandbox_profiles=['workspace', 'exec'])
            _bootstrap_session(rt_n)
            rt_n.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'c-nofence', 'adapter_kind': 'neutral_http', 'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec'],
            })
            pr_n = rt_n.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-nofence')
            st_n = rt_n._get_sandbox_state_store(create=True)
            assert st_n is not None
            rt_n.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'c-nofence', {
                'state': 'active', 'expected_version': pr_n['connection']['version'],
            })
            ens_n = rt_n.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'c-nofence'})
            # Neutral view reflects real Neutral connection & live policy!
            nv = ens_n['neutral_view']
            self.assertEqual(nv['provider'], 'c-nofence')
            self.assertEqual(nv['adapter_kind'], 'neutral_http')
            self.assertEqual(nv['available_profile_catalog'], ['exec', 'workspace'])
            # Delete `exec_fencing_proven` from active revision CTK evidence -> exec MUST fail closed!
            active_cfg_rev = int(pr_n['connection'].get('config_revision', pr_n['connection']['version']))
            rt_n._verified_sandbox_ctk_evidence.clear()
            st_n.record_ctk_evidence(
                tenant_id='acme', connection_id='c-nofence', config_version=active_cfg_rev,
                evidence={
                    'all_required_passed': True,
                    'endpoint_fencing_proven': True,
                    'endpoint_evidence': {'cleanup_auth_rejected': True, 'cleanup_receipt_proven': True},
                },
            )
            with self.assertRaises(PermissionError) as cm_ef:
                rt_n.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo nope'})
            self.assertIn('exec-fencing-unproven', str(cm_ef.exception))

        # 2) Foreground lease expiry after repeated OSError renewal failures triggers cancel_event + assert_alive()!
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            st = rt._get_sandbox_state_store(create=False)
            assert st is not None
            cancel_ev = threading.Event()
            with patch.object(st, 'renew_foreground_lease', side_effect=OSError('transient-io')):
                with rt._sandbox_foreground_lease(
                    'acme', 's1', lease_kind='exec', ttl_seconds=0.15, renew_interval_seconds=0.05, cancel_event=cancel_ev,
                ) as handle:
                    time.sleep(0.25)
                    self.assertTrue(cancel_ev.is_set() or handle.lost_event.is_set())
                    with self.assertRaises(SandboxStateConflictError):
                        handle.assert_alive()

            # 3) Legacy hibernate with remote_generation=0 inspects workspace and refuses if generation stays 0!
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            st._conn.execute("UPDATE sandbox_bindings SET remote_generation = '0' WHERE tenant_id = 'acme' AND session_id = 's1'")
            st._conn.commit()
            stub.workspaces[ws_id].pop('generation', None)
            with self.assertRaises(SandboxStateConflictError):
                rt._hibernate_binding_internal('acme', 's1', strict=True)

            # 4) Workspace 404 + hibernation status 'UNKNOWN' MUST NOT persist `workspace_lost`!
            stub.workspaces.pop(ws_id, None)
            with patch.object(stub, 'get_hibernation_status', return_value={'state': 'UNKNOWN'}):
                with self.assertRaises(SandboxBoundaryError) as cm_amb:
                    rt._handle_bound_workspace_404('acme', 's1', workspace_id=ws_id, confirm_missing=True)
            self.assertEqual(cm_amb.exception.error_code, 'sandbox-hibernation-status-ambiguous')
            b_still_active = st.get_binding(tenant_id='acme', session_id='s1')
            assert b_still_active is not None
            self.assertEqual(b_still_active['state'], 'active')

            # 5) Reset response missing `generation` freezes as `outcome_unknown` instead of committing `active`!
            def _create_no_gen(wid: str, caps: List[str], **kw: Any) -> Dict[str, Any]:
                return {'id': wid, 'slots': [{'capability': c} for c in caps]}

            with patch.object(stub, 'create_workspace', side_effect=_create_no_gen):
                with self.assertRaises(SandboxBoundaryError) as cm_nog:
                    rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            self.assertEqual(cm_nog.exception.error_code, 'sandbox-reset-missing-generation')
            ops_rst = [o for o in st.list_operations(tenant_id='acme', session_id='s1') if o['operation_kind'] == 'sandbox.workspace.reset']
            self.assertTrue(any(o['status'] == 'outcome_unknown' for o in ops_rst))

            # 6) Non-active persisted binding rejects detach instead of bypassing ledger!
            _bootstrap_session(rt, session_id='s-det', grant_id='g-det')
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-det')
            rt.destroy_session_sandbox('acme', 'alice', 'acme', 's-det')
            with self.assertRaises(SandboxBoundaryError) as cm_det:
                rt.detach_session_sandbox_capability('acme', 'alice', 'acme', 's-det', 'coding')
            self.assertEqual(cm_det.exception.error_code, 'sandbox-workspace-revoked')

        # 7) Legacy SQLite `computer_recordings.workspace_generation INTEGER` losslessly migrates to TEXT for 2^64-1!
        with tempfile.TemporaryDirectory() as td_rec:
            rec_db = Path(td_rec) / 'computer_timeline.sqlite'
            c_old = sqlite3.connect(str(rec_db))
            c_old.execute(
                """
                CREATE TABLE computer_recordings (
                    recording_id TEXT PRIMARY KEY, session_id TEXT NOT NULL, tenant_id TEXT NOT NULL,
                    principal_id TEXT NOT NULL, workspace_id TEXT NOT NULL, epoch INTEGER NOT NULL DEFAULT 1,
                    run_id TEXT NOT NULL DEFAULT '', turn_id TEXT NOT NULL DEFAULT '', slot TEXT NOT NULL DEFAULT 'full',
                    surface TEXT NOT NULL DEFAULT 'desktop_display', state TEXT NOT NULL DEFAULT 'recording',
                    op_id TEXT NOT NULL DEFAULT '', idempotency_key TEXT NOT NULL DEFAULT '',
                    workspace_generation INTEGER NOT NULL DEFAULT 0, slot_generation INTEGER NOT NULL DEFAULT 0,
                    archive_state TEXT NOT NULL DEFAULT 'pending', storage_object_key TEXT NOT NULL DEFAULT '',
                    mime_type TEXT NOT NULL DEFAULT 'video/webm', codec TEXT NOT NULL DEFAULT 'vp8',
                    width INTEGER NOT NULL DEFAULT 0, height INTEGER NOT NULL DEFAULT 0, duration_ms INTEGER NOT NULL DEFAULT 0,
                    size_bytes INTEGER NOT NULL DEFAULT 0, sha256 TEXT NOT NULL DEFAULT '', etag TEXT NOT NULL DEFAULT '',
                    complete INTEGER NOT NULL DEFAULT 0, stop_reason TEXT NOT NULL DEFAULT '',
                    started_at REAL NOT NULL, ended_at REAL NOT NULL DEFAULT 0, media_started_at REAL NOT NULL DEFAULT 0,
                    rel_path TEXT NOT NULL DEFAULT '', created_at REAL NOT NULL, updated_at REAL NOT NULL
                )
                """
            )
            c_old.execute(
                "INSERT INTO computer_recordings (recording_id, session_id, tenant_id, principal_id, workspace_id, state, workspace_generation, started_at, created_at, updated_at) "
                "VALUES ('rec-old', 's1', 'acme', 'alice', 'ws1', 'ready', 42, 1.0, 1.0, 1.0)"
            )
            c_old.commit()
            c_old.close()

            cs = ComputerTimelineStore(Path(td_rec), tenant_id='acme')
            self.addCleanup(cs.close)
            col_types = {r['name']: str(r['type']).upper() for r in cs._conn.execute('PRAGMA table_info(computer_recordings)').fetchall()}
            self.assertEqual(col_types['workspace_generation'], 'TEXT')
            u64_max = (1 << 64) - 1
            ok_rec, rec_doc, _ = cs.begin_recording_operation(
                session_id='s1', principal_id='alice', workspace_id='ws1',
                op_id='op-u64', idempotency_key='idem-u64', workspace_generation=u64_max, slot_generation=1,
            )
            self.assertTrue(ok_rec)
            assert rec_doc is not None
            self.assertEqual(rec_doc['workspace_generation'], u64_max)
            recs = {r['recording_id']: r for r in cs.list_recordings('s1')}
            self.assertEqual(recs['rec-old']['workspace_generation'], 42)
            self.assertEqual(recs['pending:op-u64']['workspace_generation'], u64_max)

        # 8) Pagination byte budget NEVER overshoots 6144 bytes (even with truncated=False, has_more=False)!
        big_caps = [
            {
                'id': f'cap-{i:02d}',
                'enabled': True,
                'adapter': 'exec-adapter-long-name-0123456',
                'category': 'category-long-name-01234567890',
                'description': 'X' * 160,
                'tags': [f'tag-{j:02d}-abcdefghijklmnopqrstuv' for j in range(8)],
            }
            for i in range(15)
        ]
        stub_pg = _RichStubSandbox(capabilities=big_caps)
        with tempfile.TemporaryDirectory() as td_pg:
            rt_pg = MultiTenantPlatformRuntime(Path(td_pg), sandbox_provider=stub_pg)
            self.addCleanup(rt_pg.close)
            _bootstrap_session(rt_pg)
            _, _, disp_pg = rt_pg._resolve_session_tools_and_executor(
                'acme', 'alice', 'acme', 's1', {'enable_sandbox_tools': True, 'work_order_id': 'wo-pag'}
            )
            assert disp_pg is not None
            for lim in range(1, 16):
                res_p = disp_pg('sandbox_list_capabilities', {'offset': 0, 'limit': lim})
                encoded = json.dumps(res_p, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
                self.assertLessEqual(len(encoded), 6144, f'limit={lim} overshot budget: {len(encoded)} bytes')


class TestSandboxHardeningAndLegacyCleanupRegressions(unittest.TestCase):
    """Permanent regressions for concurrency, expiration, cross-tenant, legacy cleanup, and fail-closed probes."""

    def test_409_convergence_reservation_allocation_and_final_proof_drift(self) -> None:
        # Probe A: Binding enters draining during first inspect -> reservation rejects BEFORE any ensure_capability!
        stub_a = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td_a:
            rt_a = MultiTenantPlatformRuntime(Path(td_a), sandbox_provider=stub_a)
            self.addCleanup(rt_a.close)
            _bootstrap_session(rt_a)
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            stub_a.workspaces[ws_id] = {
                'id': ws_id, 'slots': [], 'generation': 1, 'network_policy_ref': 'isolated',
                'owner_tenant_id': 'acme', 'owner_session_id': 's1', 'allocation_gen': 1,
            }
            orig_insp = stub_a.inspect_workspace

            def _insp_then_drain(wid: str) -> Dict[str, Any]:
                res = orig_insp(wid)
                st = rt_a._get_sandbox_state_store(create=False)
                assert st is not None
                b = st.get_binding(tenant_id='acme', session_id='s1')
                assert b is not None
                st.update_binding_state(
                    tenant_id='acme', session_id='s1', new_state='draining', expected_allocation_gen=b['allocation_gen']
                )
                return res

            with patch.object(stub_a, 'inspect_workspace', side_effect=_insp_then_drain):
                with self.assertRaises(SandboxStateConflictError):
                    rt_a.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'capabilities': ['coding']})
            self.assertEqual(sum(1 for c in stub_a.calls if c[0] == 'ensure_capability'), 0)

        # Probe B: Second inspect drifts owner & generation -> rejected AND convergence op frozen as outcome_unknown!
        stub_b = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td_b:
            rt_b = MultiTenantPlatformRuntime(Path(td_b), sandbox_provider=stub_b)
            self.addCleanup(rt_b.close)
            _bootstrap_session(rt_b)
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            stub_b.workspaces[ws_id] = {
                'id': ws_id, 'slots': [], 'generation': 1, 'network_policy_ref': 'isolated',
                'owner_tenant_id': 'acme', 'owner_session_id': 's1', 'allocation_gen': 1,
            }
            insp_n = {'count': 0}

            def _drifting_insp(wid: str) -> Dict[str, Any]:
                insp_n['count'] += 1
                if insp_n['count'] == 1:
                    return dict(stub_b.workspaces[wid])
                return {
                    'id': wid, 'slots': [{'capability': 'coding'}], 'generation': 88,
                    'network_policy_ref': 'isolated', 'owner_tenant_id': 'other-tenant', 'owner_session_id': 's1',
                }

            with patch.object(stub_b, 'inspect_workspace', side_effect=_drifting_insp):
                with self.assertRaises(SandboxBoundaryError):
                    rt_b.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'capabilities': ['coding']})
            st_b = rt_b._get_sandbox_state_store(create=False)
            assert st_b is not None
            b_after = st_b.get_binding(tenant_id='acme', session_id='s1')
            assert b_after is not None
            self.assertNotEqual(b_after['state'], 'active')
            ops = st_b.list_operations(tenant_id='acme', session_id='s1')
            self.assertTrue(any(o['operation_kind'] == 'sandbox.workspace.converge' and o['status'] == 'outcome_unknown' for o in ops))

        # Probe C: Remote allocation_gen mismatch (999) rejected BEFORE any ensure_capability!
        stub_c = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td_c:
            rt_c = MultiTenantPlatformRuntime(Path(td_c), sandbox_provider=stub_c)
            self.addCleanup(rt_c.close)
            _bootstrap_session(rt_c)
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            stub_c.workspaces[ws_id] = {
                'id': ws_id, 'slots': [], 'generation': 1, 'network_policy_ref': 'isolated',
                'owner_tenant_id': 'acme', 'owner_session_id': 's1', 'allocation_gen': 999,
            }
            with self.assertRaises(SandboxBoundaryError) as cm_ag:
                rt_c.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'capabilities': ['coding']})
            self.assertEqual(cm_ag.exception.error_code, 'sandbox-allocation-proof-mismatch')
            self.assertEqual(sum(1 for c in stub_c.calls if c[0] == 'ensure_capability'), 0)

    def test_cleanup_expiry_under_lock_scope_parity_and_ctk_rejects_naive_endpoint(self) -> None:
        srv = _NeutralMockServer()
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )

        # 1) Endpoint that ONLY checks non-empty auth fields MUST FAIL CTK!
        srv.cleanup_auth_verifier = lambda ws_id, cb, adm, eff: bool(cb and adm and eff)
        naive_ad = NeutralHttpSandboxAdapter(
            base_url=base_url, egress_policy=egress, tenant_id='acme', service_identity=base_url,
        )
        naive_rep = verify_sandbox_adapter(naive_ad, cleanup_auth_fixture=srv)
        self.assertFalse(naive_rep.all_required_passed)
        self.assertFalse(naive_rep.endpoint_evidence['cleanup_unissued_auth_rejected'])
        self.assertFalse(naive_rep.endpoint_evidence['cleanup_auth_rejected'])
        srv.cleanup_auth_verifier = None

        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td), sandbox_provider=UnconfiguredSandboxAdapter(), sandbox_egress_policy=egress,
            )
            self.addCleanup(rt.close)
            srv.bind_authority_runtime(rt)
            _bootstrap_session(rt)
            rt.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'c-exp', 'adapter_kind': 'neutral_http', 'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec'],
            })
            pr = rt.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-exp')
            self.assertTrue(pr['ctk_report']['all_required_passed'])
            self.assertTrue(pr['ctk_report']['endpoint_evidence']['cleanup_unissued_auth_rejected'])
            self.assertTrue(pr['ctk_report']['endpoint_evidence']['cleanup_wrong_scope_rejected'])
            self.assertTrue(pr['ctk_report']['endpoint_evidence']['cleanup_revoked_auth_rejected'])
            act = rt.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'c-exp', {
                'state': 'active', 'expected_version': pr['connection']['version'],
            })
            cb_id = act['cleanup_binding']['cleanup_binding_id']

            # 2) `_teardown_session_sandbox_with_handoff` binds explicit `workspace:<remote_ws_id>` scope!
            ens = rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'c-exp'})
            ws_id = ens['workspace_id']
            srv.cleanup_mode = '202'
            st_handoff, _ = rt._teardown_session_sandbox_with_handoff('acme', 's1')
            self.assertEqual(st_handoff, 'deferred_erasure_job')
            store = rt._get_sandbox_state_store(create=False)
            assert store is not None
            obs = store.list_cleanup_obligations(tenant_id='acme', session_id='s1')
            self.assertEqual(len(obs), 1)
            ob = obs[0]
            ob_id = ob['obligation_id']
            self.assertIn(f'workspace:{ws_id}', ob['resource_handles'])

            # 3) Expiration occurring WHILE waiting to acquire write lock quarantines (NEVER completes)!
            if ob['status'] == 'pending':
                store.claim_cleanup_dispatch(obligation_id=ob_id)
            store._conn.execute(
                'UPDATE sandbox_cleanup_bindings SET expires_at = ? WHERE cleanup_binding_id = ?',
                (time.time() + 0.08, cb_id),
            )
            store._conn.commit()
            orig_tx = store._write_tx

            def _delayed_tx():
                time.sleep(0.15)
                return orig_tx()

            with patch.object(store, '_write_tx', side_effect=_delayed_tx):
                done_ob = store.mark_cleanup_outcome(
                    obligation_id=ob_id, verified_deleted=True, http_status=200, deletion_receipt_id='rcpt-late',
                )
            self.assertEqual(done_ob['status'], 'quarantined')
            self.assertEqual(done_ob['last_error'], 'cleanup-binding-revoked-before-commit')
            srv.cleanup_mode = 'verified'

            # 4) Disabling bound Neutral connection preserves real Neutral identity & closes capability projections!
            _bootstrap_session(rt, session_id='s-view', grant_id='g-view')
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-view', {'connection_id': 'c-exp'})
            rt.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'c-exp', {
                'state': 'disabled', 'expected_version': act['connection']['version'],
            })
            nv_disabled = rt._build_neutral_sandbox_view('acme', 's-view', attached=False)
            self.assertEqual(nv_disabled['provider'], 'c-exp')
            self.assertEqual(nv_disabled['adapter_kind'], 'neutral_http')
            self.assertEqual(nv_disabled['enabled_profiles'], [])
            self.assertEqual(nv_disabled['available_profile_catalog'], [])

    def test_pg_maintenance_dispatch_uses_actual_business_tenant(self) -> None:
        from veronica.adapters.postgres_computer_store import PostgresComputerTimelineStore

        captured_sql: List[Tuple[str, Tuple[Any, ...]]] = []

        class _FakeConn:
            async def execute(self, sql: str, *args: Any) -> str:
                captured_sql.append((sql.strip(), args))
                return 'UPDATE 1'

            async def fetchrow(self, sql: str, *args: Any):
                captured_sql.append((sql.strip(), args))
                if 'INSERT INTO computer_erasure_dispatches' in sql:
                    return {'ref_id': args[3]}
                return {'job_id': 'cej-1'}

            def transaction(self):
                class _Tx:
                    async def __aenter__(self_inner):
                        return self_inner

                    async def __aexit__(self_inner, *exc):
                        return False
                return _Tx()

        class _FakePool:
            def acquire(self):
                class _Acq:
                    async def __aenter__(self_inner):
                        return _FakeConn()

                    async def __aexit__(self_inner, *exc):
                        return False
                return _Acq()

        pg_store = object.__new__(PostgresComputerTimelineStore)
        pg_store._tenant_id = 'maintenance'
        pg_store._pool = _FakePool()
        import asyncio
        loop = asyncio.new_event_loop()
        self.addCleanup(loop.close)
        pg_store._run = loop.run_until_complete  # type: ignore[assignment]

        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            stub.workspaces[ws_id] = {'id': ws_id, 'slots': [], 'generation': 1}
            coord = SandboxMaintenanceCoordinator(rt)
            job = {
                'job_id': 'cej-pg-1', 'tenant_id': 'acme', 'session_id': 's1', 'workspace_id': ws_id,
                'status': 'retrying', 'claim_owner': 'w1', 'claim_epoch': 1, 'attempts': 0, 'max_attempts': 8,
                'pending_refs': [{'kind': 'workspace_legacy', 'id': ws_id, 'ref_id': ws_id, 'state': 'pending'}],
            }
            metrics = {'erasure_jobs_completed': 0, 'erasure_jobs_quarantined': 0, 'errors': []}
            with patch.object(pg_store, 'update_erasure_job_progress', return_value=True):
                res = coord._execute_single_erasure_job(pg_store, job, now=time.time(), metrics=metrics, pg_mode=True)
            self.assertEqual(res, 'completed')
            ins_calls = [args for sql, args in captured_sql if 'INSERT INTO computer_erasure_dispatches' in sql]
            upd_calls = [args for sql, args in captured_sql if 'UPDATE computer_erasure_dispatches' in sql]
            self.assertEqual(len(ins_calls), 1)
            self.assertEqual(ins_calls[0][0], 'acme')
            self.assertEqual(len(upd_calls), 1)
            self.assertEqual(upd_calls[0][3], 'acme')

    def test_catalog_503_outbox_err_blocked_renew_and_reset_identity_hardening(self) -> None:
        # 1) Disabled builtin coding stays DENIED when provider catalog returns 503!
        stub = _RichStubSandbox(capabilities=[{'id': 'coding', 'enabled': False}])
        with tempfile.TemporaryDirectory() as td:
            with patch.dict(os.environ, {'VERONICA_SANDBOX_CAP_CACHE_TTL_SECONDS': '0'}):
                rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub, enforce_capability_entitlements=True)
                self.addCleanup(rt.close)
                _set_entitlement(rt, 'acme', allowed_sandbox_profiles=['workspace', 'exec'])
                _bootstrap_session(rt)
                with self.assertRaises(PermissionError):
                    rt.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo 1'})
                rt._invalidate_sandbox_cap_cache()
                with patch.object(stub, 'list_capabilities', side_effect=SandboxBoundaryError(503, 'catalog-down', '503')):
                    with self.assertRaises(PermissionError) as cm_503:
                        rt.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo 2'})
                self.assertIn('catalog_unavailable', str(cm_503.exception))

        # 2) Outbox claim & existence OSError skips sync teardown fail-closed (0 destroy calls)!
        stub2 = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td2:
            rt2 = MultiTenantPlatformRuntime(Path(td2), sandbox_provider=stub2)
            self.addCleanup(rt2.close)
            _bootstrap_session(rt2)
            rt2.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            stub2.calls.clear()
            with (
                patch.object(rt2, '_claim_session_cleanup_outbox', side_effect=OSError('db-io-err')),
                patch.object(rt2, '_has_session_cleanup_outbox', side_effect=OSError('db-io-err')),
            ):
                del_doc = rt2.delete_agent_session('acme', 'alice', 'acme', 's1')
            self.assertEqual(del_doc['sandbox_teardown'], 'cleanup_deferred_outbox_unavailable')
            self.assertEqual(sum(1 for c in stub2.calls if c[0] == 'destroy_workspace'), 0)

        # 3) Blocked renewal I/O past TTL STILL fires cancel_event & lost_event via independent timer
        # AND late renewal return NEVER resurrects the lost lease!
        stub3 = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td3:
            rt3 = MultiTenantPlatformRuntime(Path(td3), sandbox_provider=stub3)
            self.addCleanup(rt3.close)
            _bootstrap_session(rt3)
            rt3.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            st3 = rt3._get_sandbox_state_store(create=False)
            assert st3 is not None
            unblock_renew = threading.Event()
            renew_entered = threading.Event()

            def _blocking_renew(**kw: Any) -> int:
                renew_entered.set()
                unblock_renew.wait(timeout=2.0)
                return int(kw.get('expected_epoch', 1)) + 1

            cancel_ev = threading.Event()
            with patch.object(st3, 'renew_foreground_lease', side_effect=_blocking_renew):
                with rt3._sandbox_foreground_lease(
                    'acme', 's1', lease_kind='exec', ttl_seconds=0.25, renew_interval_seconds=0.05, cancel_event=cancel_ev,
                ) as handle:
                    self.assertTrue(renew_entered.wait(timeout=1.0))
                    # Wait past 0.25s TTL while renew_foreground_lease is STILL blocked!
                    self.assertTrue(cancel_ev.wait(timeout=0.5))
                    self.assertTrue(handle.lost_event.is_set())
                    # Now let the late renewal return -> MUST NOT resurrect lost lease!
                    unblock_renew.set()
                    time.sleep(0.05)
                    self.assertTrue(handle.lost_event.is_set())
                    with self.assertRaises(SandboxStateConflictError):
                        handle.assert_alive()

            # 4) Legacy reset returning mismatched workspace id 'other' OR conflicting alias freezes outcome_unknown!
            with patch.object(stub3, 'create_workspace', return_value={'id': 'other', 'generation': 8, 'slots': []}):
                with self.assertRaises(SandboxBoundaryError) as cm_wid:
                    rt3.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            self.assertEqual(cm_wid.exception.error_code, 'sandbox-reset-workspace-id-mismatch')
            ops_reset = [o for o in st3.list_operations(tenant_id='acme', session_id='s1') if o['operation_kind'] == 'sandbox.workspace.reset']
            self.assertTrue(any(o['status'] == 'outcome_unknown' for o in ops_reset))
            # While scope has an unresolved `outcome_unknown` op, legacy exec MUST fail closed with 0 remote calls!
            stub3.calls.clear()
            with self.assertRaises(SandboxOperationFrozenError):
                rt3.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo blocked'})
            self.assertEqual(sum(1 for c in stub3.calls if c[0] == 'exec_in_workspace'), 0)

    def test_reset_aliases_reprobe_db_lease_and_dispatch_expiry_hardening(self) -> None:
        # 1) Conflicting workspace/ownership aliases rejected on both 409 converge AND legacy reset!
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            # Conflicting tenant alias on 409 converge rejected BEFORE any ensure_capability
            stub.workspaces[ws_id] = {
                'id': ws_id, 'workspace_id': ws_id, 'slots': [], 'generation': 1, 'network_policy_ref': 'isolated',
                'owner_tenant_id': 'acme', 'tenant_id': 'evil', 'owner_session_id': 's1',
            }
            with self.assertRaises(SandboxBoundaryError) as cm_ta:
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'capabilities': ['coding']})
            self.assertEqual(cm_ta.exception.error_code, 'sandbox-ownership-proof-missing-tenant')
            self.assertEqual(sum(1 for c in stub.calls if c[0] == 'ensure_capability'), 0)

            # Nested metadata.workspace_id and labels.workspace_generation conflicts rejected on 409 converge!
            stub.workspaces[ws_id] = {
                'id': ws_id, 'slots': [], 'generation': 1, 'network_policy_ref': 'isolated',
                'owner_tenant_id': 'acme', 'owner_session_id': 's1',
                'metadata': {'workspace_id': 'other-ws'},
            }
            with self.assertRaises(SandboxBoundaryError) as cm_mw:
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'capabilities': ['coding']})
            self.assertEqual(cm_mw.exception.error_code, 'sandbox-ownership-proof-mismatch')

            stub.workspaces[ws_id] = {
                'id': ws_id, 'slots': [], 'generation': 1, 'network_policy_ref': 'isolated',
                'owner_tenant_id': 'acme', 'owner_session_id': 's1',
                'labels': {'workspace_generation': 99},
            }
            with self.assertRaises(SandboxBoundaryError) as cm_lg:
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'capabilities': ['coding']})
            self.assertEqual(cm_lg.exception.error_code, 'sandbox-generation-proof-invalid')

            # Conflicting workspace_id alias on reset rejected & freezes outcome_unknown!
            stub.workspaces.clear()
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            with patch.object(stub, 'create_workspace', return_value={'id': ws_id, 'workspace_id': 'other', 'generation': 9, 'slots': []}):
                with self.assertRaises(SandboxBoundaryError) as cm_ra:
                    rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            self.assertEqual(cm_ra.exception.error_code, 'sandbox-reset-workspace-id-mismatch')
            # Non-reset ensure_session_sandbox MUST ALSO fail closed while outcome_unknown is unresolved!
            stub.calls.clear()
            with self.assertRaises(SandboxOperationFrozenError):
                rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'capabilities': ['coding']})
            self.assertEqual(len(stub.calls), 0)

        # 2) Failed CTK re-probe invalidates prior passing CTK evidence & blocks activation on same revision!
        srv = _NeutralMockServer()
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        with tempfile.TemporaryDirectory() as td2:
            rt2 = MultiTenantPlatformRuntime(
                Path(td2), sandbox_provider=UnconfiguredSandboxAdapter(), sandbox_egress_policy=egress,
            )
            self.addCleanup(rt2.close)
            srv.bind_authority_runtime(rt2)
            _bootstrap_session(rt2)
            rt2.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'c-reprobe', 'adapter_kind': 'neutral_http', 'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec'],
            })
            pr1 = rt2.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-reprobe')
            self.assertTrue(pr1['ctk_report']['all_required_passed'])
            # Now make endpoint naive so re-probe FAILS on the same config_revision!
            srv.cleanup_auth_verifier = lambda wid, cb, adm, eff: bool(cb and adm and eff)
            pr2 = rt2.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-reprobe')
            self.assertFalse(pr2['ctk_report']['all_required_passed'])
            self.assertEqual(pr2['connection']['health_status'], 'unhealthy')
            with self.assertRaises(PermissionError):
                rt2.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'c-reprobe', {
                    'state': 'active', 'expected_version': pr2['connection']['version'],
                })
            srv.cleanup_auth_verifier = None

            # 3) Cleanup binding expiring right before maintenance dispatch quarantines atomically with 0 DELETE dispatches!
            pr3 = rt2.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-reprobe')
            self.assertTrue(pr3['ctk_report']['all_required_passed'])
            act = rt2.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'c-reprobe', {
                'state': 'active', 'expected_version': pr3['connection']['version'],
            })
            cb_id = act['cleanup_binding']['cleanup_binding_id']
            ens = rt2.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'c-reprobe'})
            rem_ws = ens['workspace_id']
            st2 = rt2._get_sandbox_state_store(create=False)
            assert st2 is not None
            # Create a pending obligation directly (simulating outbox/handoff defer before dispatch)
            b = st2.get_binding(tenant_id='acme', session_id='s1')
            assert b is not None
            cb_row = st2.get_active_cleanup_binding(
                tenant_id='acme', connection_id='c-reprobe',
                connection_revision=int(b['connection_revision']), cleanup_binding_id=cb_id,
            )
            assert cb_row is not None
            ob = st2.create_cleanup_obligation(
                tenant_id='acme', session_id='s1', binding_id=b['binding_id'], allocation_gen=int(b['allocation_gen']),
                cleanup_binding_id=cb_id, authorization_ref=cb_row['bp03_binding_auth_ref'],
                resource_handles=[f'workspace:{rem_ws}'],
                bp03_binding_auth_ref=cb_row['bp03_binding_auth_ref'],
                bp03_effect_auth_ref=cb_row['bp03_effect_auth_ref'],
                bp04_admission_ref=cb_row['bp04_admission_ref'],
                provider_id='c-reprobe', connection_revision=int(b['connection_revision']),
                endpoint_origin=cb_row['endpoint_origin'], executor_identity=cb_row['executor_identity'],
                remote_workspace_id=rem_ws, remote_generation=int(b['remote_generation']),
                fencing_token=int(b['fencing_token']),
            )
            # Expire binding AFTER a stale pass timestamp `stale_now`, verify worker dispatches 0 DELETEs & quarantines!
            stale_now = time.time()
            st2._conn.execute(
                'UPDATE sandbox_cleanup_bindings SET expires_at = ? WHERE cleanup_binding_id = ?',
                (stale_now - 0.01, cb_id),
            )
            st2._conn.commit()
            del_before = len(srv.destroy_calls)
            coord = SandboxMaintenanceCoordinator(rt2)
            coord.run_maintenance_pass(now=stale_now - 10.0)
            del_after = len(srv.destroy_calls)
            self.assertEqual(del_after, del_before)
            self.assertIn(rem_ws, srv.workspaces)
            ob_after = [o for o in st2.list_cleanup_obligations(tenant_id='acme', session_id='s1') if o['obligation_id'] == ob['obligation_id']][0]
            self.assertEqual(ob_after['status'], 'quarantined')

            # 4) Sub-second DB foreground lease cannot be renewed in DB after TTL expiry!
            lid, ep = st2.acquire_foreground_lease(
                tenant_id='acme', session_id='s1', lease_kind='exec', holder_id='h1', ttl_seconds=0.06,
            )
            time.sleep(0.10)
            with self.assertRaises(SandboxStateConflictError):
                st2.renew_foreground_lease(lease_id=lid, expected_epoch=ep, ttl_seconds=0.06)

            # 5) SQLite ComputerTimelineStore matches PG signature (`tenant_id=...`)!
            cs = rt2._get_computer_store('acme')
            jid = cs.record_erasure_job(
                session_id='s-sig', workspace_id='ws-sig',
                pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-sig'}],
                last_error='test', tenant_id='acme',
            )
            self.assertTrue(bool(jid))
            claimed = cs.claim_due_erasure_jobs(owner='w-sig', now=time.time() + 1.0)
            jrow = next(r for r in claimed if r['job_id'] == jid)
            self.assertTrue(cs.update_erasure_job_progress(
                job_id=jid, claim_owner='w-sig', claim_epoch=int(jrow['claim_epoch']),
                pending_refs=[], status='completed', tenant_id='acme',
            ))

        # 6) PG18 renew_foreground_lease re-checks expiry AFTER acquiring second row lock (sandbox_bindings FOR UPDATE)!
        import asyncio
        from veronica.adapters.sandbox_state_store import PostgresSandboxStateStore

        pg_execs: List[str] = []
        exp_ts = time.time() + 0.05

        class _SlowSecondLockConn:
            async def fetchrow(self, sql: str, *args: Any):
                if 'FROM sandbox_activity_leases' in sql:
                    return {'tenant_id': 'acme', 'session_id': 's1', 'lease_epoch': 1, 'expires_at': exp_ts}
                if 'FROM sandbox_bindings' in sql:
                    await asyncio.sleep(0.08)  # Cross exp_ts while waiting for second FOR UPDATE lock!
                    return {'state': 'active', 'lifecycle_op_id': ''}
                return None

            async def execute(self, sql: str, *args: Any) -> str:
                pg_execs.append(sql.strip())
                return 'OK'

            def transaction(self):
                class _Tx:
                    async def __aenter__(self_in):
                        return self_in

                    async def __aexit__(self_in, *exc):
                        return False
                return _Tx()

        class _SlowPool:
            def acquire(self):
                class _Acq:
                    async def __aenter__(self_in):
                        return _SlowSecondLockConn()

                    async def __aexit__(self_in, *exc):
                        return False
                return _Acq()

        pg_sb = object.__new__(PostgresSandboxStateStore)
        pg_sb._pool = _SlowPool()
        lp = asyncio.new_event_loop()
        self.addCleanup(lp.close)
        pg_sb._run = lp.run_until_complete  # type: ignore[assignment]
        with self.assertRaises(SandboxStateConflictError):
            pg_sb.renew_foreground_lease(lease_id='sbl_1', expected_epoch=1, ttl_seconds=0.05)
        self.assertTrue(any('DELETE FROM sandbox_activity_leases' in s for s in pg_execs))
        self.assertFalse(any('UPDATE sandbox_activity_leases' in s for s in pg_execs))

    def test_convergence_null_aliases_ctk_db_evidence_and_catalog_symmetry(self) -> None:
        # 1) Reset 409 final inspect missing `allocation_gen` MUST freeze outcome_unknown (NOT commit rebind)!
        stub_r = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td_r:
            rt_r = MultiTenantPlatformRuntime(Path(td_r), sandbox_provider=stub_r)
            self.addCleanup(rt_r.close)
            _bootstrap_session(rt_r)
            rt_r.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            st_r = rt_r._get_sandbox_state_store(create=False)
            assert st_r is not None
            inspect_calls = {'n': 0}

            def _flaky_reset_inspect(target_ws: str) -> Dict[str, Any]:
                inspect_calls['n'] += 1
                if inspect_calls['n'] == 1:
                    return {
                        'id': target_ws, 'slots': [], 'generation': 8, 'network_policy_ref': 'isolated',
                        'owner_tenant_id': 'acme', 'owner_session_id': 's1', 'allocation_gen': 2,
                    }
                # Final inspect DROPS allocation_gen -> MUST reject & freeze!
                return {
                    'id': target_ws, 'slots': [], 'generation': 8, 'network_policy_ref': 'isolated',
                    'owner_tenant_id': 'acme', 'owner_session_id': 's1',
                }

            with (
                patch.object(stub_r, 'create_workspace', side_effect=SandboxBoundaryError(409, 'sandbox-workspace-already-exists', 'exists')),
                patch.object(stub_r, 'inspect_workspace', side_effect=_flaky_reset_inspect),
            ):
                with self.assertRaises(SandboxBoundaryError) as cm_drop:
                    rt_r.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'reset': True})
            self.assertEqual(cm_drop.exception.error_code, 'sandbox-allocation-proof-mismatch')
            b_after = st_r.get_binding(tenant_id='acme', session_id='s1')
            assert b_after is not None
            self.assertEqual(int(b_after['allocation_gen']), 1)
            ops_drop = [o for o in st_r.list_operations(tenant_id='acme', session_id='s1') if o['operation_kind'] == 'sandbox.workspace.reset']
            self.assertTrue(any(o['status'] == 'outcome_unknown' for o in ops_drop))

            # Explicit reset=True from `revoked` encountering a valid 409 WITH allocation_gen on BOTH inspects recovers cleanly!
            _bootstrap_session(rt_r, session_id='s-rev409', grant_id='g-rev409')
            rt_r.ensure_session_sandbox('acme', 'alice', 'acme', 's-rev409')
            rt_r.destroy_session_sandbox('acme', 'alice', 'acme', 's-rev409')
            ws_rev = derive_sandbox_workspace_id('acme', 's-rev409')
            valid_reset_doc = {
                'id': ws_rev, 'slots': [], 'generation': 9, 'network_policy_ref': 'isolated',
                'owner_tenant_id': 'acme', 'owner_session_id': 's-rev409', 'allocation_gen': 2,
            }
            stub_r.workspaces[ws_rev] = dict(valid_reset_doc)
            with (
                patch.object(stub_r, 'create_workspace', side_effect=SandboxBoundaryError(409, 'sandbox-workspace-already-exists', 'exists')),
                patch.object(stub_r, 'inspect_workspace', return_value=valid_reset_doc),
            ):
                res_rev = rt_r.ensure_session_sandbox('acme', 'alice', 'acme', 's-rev409', {'reset': True})
            self.assertEqual(res_rev['workspace_id'], ws_rev)
            b_rev_ok = st_r.get_binding(tenant_id='acme', session_id='s-rev409')
            assert b_rev_ok is not None
            self.assertEqual(b_rev_ok['state'], 'active')
            self.assertEqual(int(b_rev_ok['allocation_gen']), 2)

            # 2) Explicit null aliases on reset (`workspace_id=None`, `workspace_generation=None`, `id=None` + metadata) MUST reject & freeze!
            for idx_null, bad_doc in enumerate((
                {'id': ws_id, 'workspace_id': None, 'generation': 8, 'workspace_generation': None, 'slots': []},
                {'id': None, 'generation': None, 'metadata': {'id': ws_id, 'generation': 9}, 'slots': []},
            )):
                sid_n = f's-null-{idx_null}'
                _bootstrap_session(rt_r, session_id=sid_n, grant_id=f'g-null-{idx_null}')
                rt_r.ensure_session_sandbox('acme', 'alice', 'acme', sid_n)
                ws_n = derive_sandbox_workspace_id('acme', sid_n)
                doc_n = dict(bad_doc)
                if doc_n.get('id') == ws_id:
                    doc_n['id'] = ws_n
                if isinstance(doc_n.get('metadata'), dict):
                    doc_n['metadata'] = {'id': ws_n, 'generation': 9}
                with patch.object(stub_r, 'create_workspace', return_value=doc_n):
                    with self.assertRaises(SandboxBoundaryError):
                        rt_r.ensure_session_sandbox('acme', 'alice', 'acme', sid_n, {'reset': True})
                ops_n = [o for o in st_r.list_operations(tenant_id='acme', session_id=sid_n) if o['operation_kind'] == 'sandbox.workspace.reset']
                self.assertTrue(any(o['status'] == 'outcome_unknown' for o in ops_n))

        # 3) Authoritative opaque CTK fixture, format-only rejection,
        #    active+unhealthy view & cross-runtime execution block, and Neutral malformed HTTP 200 catalog fail-closed!
        srv = _NeutralMockServer(dynamic_capabilities_flag=True)
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        ad = NeutralHttpSandboxAdapter(
            base_url=base_url, egress_policy=egress, tenant_id='acme', service_identity=base_url,
        )
        # 3a) Full opaque fixture CTK (all 5 probes use indistinguishable clnb_<hex> format, zero negative keywords!)
        rep_auth = verify_sandbox_adapter(ad, cleanup_auth_fixture=srv)
        self.assertTrue(rep_auth.all_required_passed)
        self.assertTrue(rep_auth.endpoint_evidence['cleanup_unissued_auth_rejected'])
        self.assertTrue(rep_auth.endpoint_evidence['cleanup_wrong_scope_rejected'])
        self.assertTrue(rep_auth.endpoint_evidence['cleanup_revoked_auth_rejected'])
        self.assertTrue(rep_auth.endpoint_evidence['cleanup_expired_auth_rejected'])
        self.assertTrue(rep_auth.endpoint_evidence['cleanup_auth_rejected'])

        # 3b) Direct DELETE with same-format unissued `clnb_<hex>` MUST return HTTP 403 on default authoritative server!
        w_direct = ad.create_workspace(
            allocation_id='a-dir', idempotency_key='a-dir', fencing_token=1, profiles=['workspace'],
        )
        with self.assertRaises(SandboxBoundaryError) as cm_uniss:
            ad.destroy_workspace(
                w_direct['remote_workspace_id'],
                expected_generation=int(w_direct['generation']),
                fencing_token=1,
                operation_id='op-uniss',
                cleanup_binding_id=f'clnb_{secrets.token_hex(12)}',
                bp04_admission_ref='bp04:adm:acme:ctk:r1:abcdef123456',
                bp03_effect_auth_ref='bp03:eff:acme:ctk:r1:abcdef123456:fedcba654321',
            )
        self.assertEqual(cm_uniss.exception.status_code, 403)

        # 3c) Format-only server (`clnb_*` prefix regex) MUST FAIL CTK!
        srv.cleanup_auth_verifier = lambda wid, cb, adm, eff: (
            cb.startswith('clnb_') and adm.startswith('bp04:adm:') and eff.startswith('bp03:eff:')
        )
        rep_fmt = verify_sandbox_adapter(ad, cleanup_auth_fixture=srv)
        self.assertFalse(rep_fmt.all_required_passed)
        self.assertFalse(rep_fmt.endpoint_evidence['cleanup_unissued_auth_rejected'])
        srv.cleanup_auth_verifier = None

        with tempfile.TemporaryDirectory() as td_n:
            with patch.dict(os.environ, {'VERONICA_SANDBOX_CAP_CACHE_TTL_SECONDS': '0'}):
                rt1 = MultiTenantPlatformRuntime(
                    Path(td_n),
                    sandbox_provider=UnconfiguredSandboxAdapter(),
                    sandbox_egress_policy=egress,
                    enforce_capability_entitlements=True,
                )
                self.addCleanup(rt1.close)
                srv.bind_authority_runtime(rt1)
                _set_entitlement(rt1, 'acme', allowed_sandbox_profiles=['workspace', 'exec'])
                _bootstrap_session(rt1)
                rt1.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                    'connection_id': 'c-neutral-sym', 'adapter_kind': 'neutral_http', 'endpoint_url': base_url,
                    'approved_profiles': ['workspace', 'exec'],
                })
                pr_ok = rt1.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-neutral-sym')
                self.assertTrue(pr_ok['ctk_report']['all_required_passed'])
                rt1.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'c-neutral-sym', {
                    'state': 'active', 'expected_version': pr_ok['connection']['version'],
                })
                rt1.ensure_session_sandbox('acme', 'alice', 'acme', 's1', {'connection_id': 'c-neutral-sym'})

                # 3d) Neutral malformed HTTP 200 catalog MUST fail closed (NEVER re-enable disabled coding!),
                #     while valid empty `{"capabilities": []}` succeeds!
                srv.capabilities_payload = {'capabilities': [{'id': 'coding', 'enabled': False}]}
                with self.assertRaises(PermissionError) as cm_dis:
                    rt1.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo 1'})
                self.assertIn('slot_disabled:coding', str(cm_dis.exception))

                for bad_cat in ({'capabilities': None}, {'other': 1}, {'capabilities': ['not-a-dict']}, {'capabilities': [{'id': 'coding', 'enabled': 'yes'}]}):
                    rt1._invalidate_sandbox_cap_cache()
                    srv.capabilities_payload = bad_cat
                    with self.assertRaises(PermissionError) as cm_bad:
                        rt1.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo bad'})
                    self.assertIn('catalog_unavailable', str(cm_bad.exception))

                rt1._invalidate_sandbox_cap_cache()
                srv.capabilities_payload = {'capabilities': []}
                ok_empty = rt1.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo ok-empty'})
                self.assertTrue(ok_empty['exec']['result']['ok'])
                srv.capabilities_payload = None

                # 3e) Cross-runtime health & CTK enforcement: Active connection fails re-probe -> stays active+unhealthy,
                #     neutral_view empties capabilities while preserving real identity, AND a SECOND runtime
                #     with stale in-memory CTK cache IMMEDIATELY blocks execution!
                rt2 = MultiTenantPlatformRuntime(
                    Path(td_n),
                    sandbox_provider=UnconfiguredSandboxAdapter(),
                    sandbox_egress_policy=egress,
                    enforce_capability_entitlements=True,
                )
                self.addCleanup(rt2.close)
                # Prime rt2's in-memory cache while healthy
                rt2.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo rt2-ok'})
                # Now rt1 fails re-probe on active connection
                srv.cleanup_auth_verifier = lambda wid, cb, adm, eff: True
                pr_fail = rt1.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-neutral-sym')
                self.assertFalse(pr_fail['ctk_report']['all_required_passed'])
                self.assertEqual(pr_fail['connection']['state'], 'active')
                self.assertEqual(pr_fail['connection']['health_status'], 'unhealthy')
                srv.cleanup_auth_verifier = None

                nv_unh = rt1._build_neutral_sandbox_view('acme', 's1', attached=True)
                self.assertEqual(nv_unh['provider'], 'c-neutral-sym')
                self.assertEqual(nv_unh['adapter_kind'], 'neutral_http')
                self.assertEqual(nv_unh['health_status'], 'unhealthy')
                self.assertEqual(nv_unh['enabled_profiles'], [])
                self.assertEqual(nv_unh['available_profile_catalog'], [])

                with self.assertRaises(PermissionError) as cm_rt2:
                    rt2.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo rt2-blocked'})
                self.assertIn('unhealthy', str(cm_rt2.exception))

                # 3f) Even when connection stays `active` + `healthy`, missing/incomplete/invalidated DB CTK
                #     evidence MUST immediately reject execution on a second runtime holding stale in-memory cache!
                pr_recover = rt1.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-neutral-sym')
                self.assertTrue(pr_recover['ctk_report']['all_required_passed'])
                self.assertEqual(pr_recover['connection']['health_status'], 'healthy')
                rt2.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo rt2-primed-again'})
                st1 = rt1._get_sandbox_state_store(create=False)
                assert st1 is not None
                cfg_rev = int(pr_recover['connection'].get('config_revision', pr_recover['connection']['version']))
                # Case i: Missing endpoint_evidence in DB while connection stays healthy
                st1.record_ctk_evidence(
                    tenant_id='acme', connection_id='c-neutral-sym', config_version=cfg_rev,
                    evidence={'all_required_passed': True, 'endpoint_fencing_proven': True},
                )
                with self.assertRaises(PermissionError) as cm_incomp:
                    rt2.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo no-ep-ev'})
                self.assertIn('ctk-evidence-invalidated', str(cm_incomp.exception))
                # Case ii: Deleted CTK evidence row in DB while rt2 still has stale in-memory cache
                rt2._verified_sandbox_ctk_evidence[('acme', 'c-neutral-sym', cfg_rev)] = {
                    'all_required_passed': True, 'endpoint_fencing_proven': True,
                    'endpoint_evidence': {'cleanup_auth_rejected': True, 'cleanup_receipt_proven': True, 'exec_fencing_proven': True},
                }
                st1._conn.execute(
                    'DELETE FROM sandbox_ctk_evidence WHERE tenant_id = ? AND connection_id = ? AND config_version = ?',
                    ('acme', 'c-neutral-sym', cfg_rev),
                )
                st1._conn.commit()
                with self.assertRaises(PermissionError) as cm_missing:
                    rt2.exec_session_sandbox('acme', 'alice', 'acme', 's1', {'command': 'echo missing-db-ev'})
                self.assertIn('ctk-evidence-invalidated', str(cm_missing.exception))

        # 3g) Authoritative server MUST reject unissued fixed `ctk:cb:*` tuple when no record/store exists!
        srv_isolated = _NeutralMockServer()
        self.assertFalse(
            srv_isolated._verify_authoritative_cleanup_auth(
                'ws_1', 'ctk:cb:ws_1', 'bp04:adm:ctk:ws_1:active', 'bp03:eff:ctk:ws_1:active'
            )
        )

        # 3h) Fully symmetric strict catalog validation matrix across BOTH Neutral AND ShellEcho adapters!
        se_ad = ShellEchoSandboxAdapter('http://127.0.0.1:1')
        shared_valid_entries: List[List[Dict[str, Any]]] = [
            [],
            [{'id': 'coding', 'enabled': True, 'required_profiles': []}],
            [{'id': 'coding', 'enabled': True, 'required_profiles': ['workspace', 'exec']}],
            [{'id': 'office', 'enabled': False, 'required_profiles': ['workspace', 'document_render']}],
        ]
        shared_invalid_entries: List[Any] = [
            ['not-a-dict'],
            [{'id': ''}],
            [{'id': '   '}],
            [{'id': 123}],
            [{'id': 'coding', 'enabled': 'yes'}],
            [{'id': 'coding', 'required_profiles': 'exec'}],
            [{'id': 'coding', 'required_profiles': None}],
            [{'id': 'coding', 'required_profiles': [123]}],
            [{'id': 'coding', 'required_profiles': ['']}],
            [{'id': 'coding', 'required_profiles': ['   ']}],
            [{'id': 'coding', 'required_profiles': ['exec', '   ']}],
        ]
        # Valid entries accepted symmetrically on BOTH Neutral (object & list envelopes) and ShellEcho (list envelope)
        for valid_list in shared_valid_entries:
            with patch.object(se_ad, '_request', return_value=(valid_list, {})):
                self.assertEqual(se_ad.list_capabilities(), valid_list)
            for neut_payload in ({'capabilities': valid_list}, valid_list):
                with patch.object(ad, '_call_json', return_value=(200, {}, neut_payload)):
                    self.assertEqual(ad.list_capabilities(), valid_list)

        # Invalid container shapes rejected with 502 on BOTH adapters
        for bad_container in ({'capabilities': None}, {'other': 1}, {}, 'not-a-list', 42, None):
            with patch.object(se_ad, '_request', return_value=(bad_container, {})):
                with self.assertRaises(SandboxBoundaryError) as cm_sec:
                    se_ad.list_capabilities()
                self.assertEqual(cm_sec.exception.status_code, 502)
                self.assertEqual(cm_sec.exception.error_code, 'sandbox-invalid-capabilities-payload')
            with patch.object(ad, '_call_json', return_value=(200, {}, bad_container)):
                with self.assertRaises(SandboxBoundaryError) as cm_nec:
                    ad.list_capabilities()
                self.assertEqual(cm_nec.exception.status_code, 502)
                self.assertEqual(cm_nec.exception.error_code, 'sandbox-invalid-capabilities-payload')

        # ShellEcho strictly enforces JSON array wire contract (`{"capabilities": []}` rejected as non-list)
        with patch.object(se_ad, '_request', return_value=({'capabilities': []}, {})):
            with self.assertRaises(SandboxBoundaryError) as cm_se_obj:
                se_ad.list_capabilities()
            self.assertEqual(cm_se_obj.exception.status_code, 502)
            self.assertEqual(cm_se_obj.exception.error_code, 'sandbox-invalid-capabilities-payload')

        # Invalid entry schemas rejected symmetrically with 502 on BOTH Neutral (object & list) and ShellEcho
        for bad_list in shared_invalid_entries:
            with patch.object(se_ad, '_request', return_value=(bad_list, {})):
                with self.assertRaises(SandboxBoundaryError) as cm_se:
                    se_ad.list_capabilities()
                self.assertEqual(cm_se.exception.status_code, 502)
                self.assertEqual(cm_se.exception.error_code, 'sandbox-invalid-capabilities-payload')
            for neut_bad in ({'capabilities': bad_list}, bad_list):
                with patch.object(ad, '_call_json', return_value=(200, {}, neut_bad)):
                    with self.assertRaises(SandboxBoundaryError) as cm_ne:
                        ad.list_capabilities()
                    self.assertEqual(cm_ne.exception.status_code, 502)
                    self.assertEqual(cm_ne.exception.error_code, 'sandbox-invalid-capabilities-payload')

        # 4) Missing outbox `_store` or missing `has_session_cleanup_outbox` MUST return `store_error` (NEVER `no_outbox`)!
        stub_ob = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td_ob:
            rt_ob = MultiTenantPlatformRuntime(Path(td_ob), sandbox_provider=stub_ob)
            self.addCleanup(rt_ob.close)
            _bootstrap_session(rt_ob)

            class _RunnerNoStore:
                _store = None

            @contextlib.contextmanager
            def _lease_no_store(*_a: Any, **_k: Any):
                yield _RunnerNoStore()

            with patch.object(rt_ob, '_lease_agent_runner', side_effect=_lease_no_store):
                st_ob, ob_row = rt_ob._acquire_session_cleanup_outbox_for_sync('acme', 'alice', 's1', owner='w1')
            self.assertEqual((st_ob, ob_row), ('store_error', None))

    def test_legacy_cleanup_five_resources_202_faults_claim_expiry_no_duplicate_dispatch(self) -> None:
        """Permanent regression across ALL 5 legacy cleanup resource types.

        Verifies through REAL `ShellEchoSandboxAdapter`, REAL `SandboxMaintenanceCoordinator`,
        REAL `ComputerTimelineStore`, and real HTTP status/body responses:
        1. HTTP 202 (`{"state":"pending"}`, `{"deleted":true}`, `{}`) NEVER marks `completed`
           on any of the 5 legacy resource types; `pending_refs` stay non-empty & read-only
           reconciliation/quarantine runs with ZERO duplicate DELETEs.
        2. HTTP 200 missing terminal proof (`{}`, `{"state":"pending"}`, `{"deleted":false}` /
           `{"revoked":false}` / `{"released":false}`) NEVER marks `completed`.
        3. Post-dispatch timeout / HTTP 503 keeps `dispatched_unknown` and NEVER re-dispatches DELETE.
        4. Pre-dispatch expired claim returns `lost_claim` with ZERO remote calls and does NOT
           poison `computer_erasure_dispatches`, letting a fresh valid worker execute cleanly once
           (verifying both HTTP 204 No Content and valid HTTP 200 terminal proofs).
        5. Cross-job duplicate dispatch guard prevents a second job from sending a second DELETE.
        """
        import urllib.error
        import urllib.parse
        from veronica.adapters.sandbox_boundary import _NO_REDIRECT_OPENER
        from veronica.sandbox_maintenance import SandboxMaintenanceCoordinator

        five_resources = (
            ('workspace_legacy', 'ws-legacy-1', '/composable/workspaces/ws-legacy-1', {'workspace_id': 'ws-legacy-1', 'destroyed': True}, 'deleted'),
            ('remote_recording', 'rec-legacy-1', '/composable/recordings/rec-legacy-1', {'recording_id': 'rec-legacy-1', 'deleted': True}, 'deleted'),
            ('slot_grant', 'sg-legacy-1', '/composable/grants/sg-legacy-1', {'grant_id': 'sg-legacy-1', 'revoked': True}, 'revoked'),
            ('connection', 'conn-legacy-1', '/composable/connections/conn-legacy-1', {'connection_id': 'conn-legacy-1', 'revoked': True}, 'revoked'),
            ('control_lease', 'cl-legacy-1', '/composable/control-leases/cl-legacy-1', {'control_lease_id': 'cl-legacy-1', 'released': True}, 'released'),
        )

        class _MemHttpResp:
            def __init__(self, status: int, body: Any, headers: Optional[Dict[str, str]] = None) -> None:
                self.status = status
                self._raw = b'' if body is None else json.dumps(body).encode('utf-8')
                self.headers = headers or {'Content-Type': 'application/json'}

            def read(self, _n: int = -1) -> bytes:
                return self._raw

            def __enter__(self) -> '_MemHttpResp':
                return self

            def __exit__(self, *_a: Any) -> bool:
                return False

        # (A) Real HTTP 202 + {"state": "pending"} + read-only reconciliation + zero duplicate DELETE across all 5 types!
        for kind, rid, expected_path, _valid_body, _bool_key in five_resources:
            http_calls: List[Tuple[str, str]] = []
            get_state = {'ws': 'deleting', 'rec': 'deleting'}

            def _fake_open_202(req: Any, timeout: float = 10.0) -> _MemHttpResp:
                method = req.get_method()
                path = urllib.parse.urlparse(req.full_url).path
                http_calls.append((method, path))
                if method == 'DELETE' and path == expected_path:
                    return _MemHttpResp(202, {'state': 'pending'})
                if method == 'GET' and path == f'/composable/workspaces/{rid}':
                    return _MemHttpResp(200, {'success': True, 'data': {'id': rid, 'state': get_state['ws']}})
                if method == 'GET' and path == f'/composable/recordings/{rid}':
                    return _MemHttpResp(200, {'success': True, 'data': {'recording_id': rid, 'state': get_state['rec']}})
                raise AssertionError(f'unexpected HTTP call: {method} {path}')

            ad = ShellEchoSandboxAdapter('http://127.0.0.1:9999')
            with tempfile.TemporaryDirectory() as td, patch.object(_NO_REDIRECT_OPENER, 'open', side_effect=_fake_open_202):
                rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=ad)
                self.addCleanup(rt.close)
                comp = rt._get_computer_store('acme')
                t0 = time.time()
                jid = comp.record_erasure_job(
                    session_id=f's-202-{kind}',
                    workspace_id=rid if kind == 'workspace_legacy' else 'ws-other',
                    pending_refs=[{'kind': kind, 'id': rid, 'state': 'pending'}],
                    last_error='initial',
                )
                claimed = comp.claim_due_erasure_jobs(owner='w1', now=t0 + 2.0, lease_seconds=60.0)
                self.assertEqual(len(claimed), 1)
                maint = SandboxMaintenanceCoordinator(rt)
                res1 = maint.execute_claimed_erasure_job(comp, claimed[0], now=t0 + 3.0)
                self.assertEqual(res1, 'pending', f'{kind}: HTTP 202 must NOT mark completed')
                jobs_after = comp.list_erasure_jobs()
                self.assertEqual(len(jobs_after), 1)
                self.assertEqual(jobs_after[0]['job_id'], jid)
                self.assertEqual(jobs_after[0]['status'], 'pending')
                self.assertEqual(len(jobs_after[0]['pending_refs']), 1)
                self.assertEqual(jobs_after[0]['pending_refs'][0]['state'], 'dispatched_unknown')
                self.assertEqual(sum(1 for m, _ in http_calls if m == 'DELETE'), 1)

                # Re-entrant same-session record_erasure_job deduplicates to existing job `jid`,
                # AND a separate competing job row for the same `(tenant, session, kind, id)` hits
                # `computer_erasure_dispatches` — NEITHER may issue a second DELETE!
                jid_dedup = comp.record_erasure_job(
                    session_id=f's-202-{kind}',
                    workspace_id=rid if kind == 'workspace_legacy' else 'ws-other',
                    pending_refs=[{'kind': kind, 'id': rid, 'state': 'pending'}],
                    last_error='dup-job',
                )
                self.assertEqual(jid_dedup, jid)
                jid_competing = f'cej-comp-{kind}'
                comp._conn.execute(
                    """
                    INSERT INTO computer_erasure_jobs(
                        job_id, tenant_id, session_id, workspace_id, status, pending_refs_json,
                        attempts, max_attempts, next_retry_at, last_error, created_at, updated_at,
                        claim_owner, claim_epoch, claim_expires_at
                    ) VALUES (?, 'acme', ?, ?, 'pending', ?, 0, 8, ?, 'competing', ?, ?, '', 0, 0.0)
                    """,
                    (
                        jid_competing,
                        f's-202-{kind}',
                        rid if kind == 'workspace_legacy' else 'ws-other',
                        json.dumps([{'kind': kind, 'id': rid, 'state': 'pending'}]),
                        t0 + 5.0,
                        t0 + 5.0,
                        t0 + 5.0,
                    ),
                )
                comp._conn.commit()
                claimed2 = comp.claim_due_erasure_jobs(owner='w2', now=t0 + 6.0, lease_seconds=60.0)
                dup_job = next(j for j in claimed2 if j['job_id'] == jid_competing)
                res_dup = maint.execute_claimed_erasure_job(comp, dup_job, now=t0 + 7.0)
                self.assertEqual(sum(1 for m, _ in http_calls if m == 'DELETE'), 1, f'{kind}: dup job sent duplicate DELETE')
                if kind in ('workspace_legacy', 'remote_recording'):
                    # Still deleting -> remains pending (dispatched_unknown), read-only GET only
                    self.assertEqual(res_dup, 'pending')
                    # Once remote transitions to terminal `deleted`, read-only reconcile completes with 0 extra DELETE!
                    get_state['ws'] = 'deleted'
                    get_state['rec'] = 'deleted'
                    claimed3 = comp.claim_due_erasure_jobs(owner='w3', now=t0 + 600.0, lease_seconds=60.0)
                    j1_reclaim = next(j for j in claimed3 if j['job_id'] == jid)
                    res_done = maint.execute_claimed_erasure_job(comp, j1_reclaim, now=t0 + 601.0)
                    self.assertEqual(res_done, 'completed')
                    self.assertEqual(sum(1 for m, _ in http_calls if m == 'DELETE'), 1)
                else:
                    # Ephemeral resources without read-only verification quarantine cleanly without re-sending DELETE!
                    self.assertEqual(res_dup, 'quarantined')
                    self.assertEqual(sum(1 for m, _ in http_calls if m == 'DELETE'), 1)

        # (B) HTTP 200 missing proof / pending / false flag AND HTTP 202 even with {"deleted": true} -> NEVER completed!
        for kind, rid, expected_path, _valid_body, bool_key in five_resources:
            ad = ShellEchoSandboxAdapter('http://127.0.0.1:9999')
            invalid_cases = (
                (202, {'state': 'pending'}),
                (202, {bool_key: True}),
                (202, {}),
                (200, {'state': 'pending'}),
                (200, {'status': 'accepted'}),
                (200, {bool_key: False}),
                (200, {}),
            )
            for st_code, payload in invalid_cases:
                with patch.object(_NO_REDIRECT_OPENER, 'open', return_value=_MemHttpResp(st_code, payload)):
                    with self.assertRaises(SandboxBoundaryError) as cm_inv:
                        if kind == 'workspace_legacy':
                            ad.destroy_workspace(rid)
                        elif kind == 'remote_recording':
                            ad.delete_recording(rid)
                        elif kind == 'slot_grant':
                            ad.revoke_grant(rid)
                        elif kind == 'connection':
                            ad.revoke_live_connection(rid)
                        else:
                            ad.release_control_lease(rid)
                    self.assertEqual(cm_inv.exception.status_code, 202, f'{kind} ({st_code}, {payload})')

        # erase_workspace MUST also reject HTTP 202!
        ad_er = ShellEchoSandboxAdapter('http://127.0.0.1:9999')
        with patch.object(_NO_REDIRECT_OPENER, 'open', return_value=_MemHttpResp(202, {'state': 'pending'})):
            with self.assertRaises(SandboxBoundaryError) as cm_er202:
                ad_er.erase_workspace('ws-er-1', expected_generation=1)
            self.assertEqual(cm_er202.exception.status_code, 202)

        # (C) Pre-dispatch claim expiry (`lost_claim` -> 0 remote calls & no dispatch poisoning),
        #     post-dispatch timeout (1 remote call, 0 duplicate retries), and valid HTTP 204 / 200 completion across all 5!
        for idx_r, (kind, rid, expected_path, valid_body, _bool_key) in enumerate(five_resources):
            http_calls_c: List[Tuple[str, str]] = []
            mode = {'op': 'timeout'}

            def _fake_open_faults(req: Any, timeout: float = 10.0) -> _MemHttpResp:
                method = req.get_method()
                path = urllib.parse.urlparse(req.full_url).path
                http_calls_c.append((method, path))
                if method == 'DELETE' and path == expected_path:
                    if mode['op'] == 'timeout':
                        raise urllib.error.URLError('timed out')
                    if mode['op'] == '204':
                        return _MemHttpResp(204, None)
                    return _MemHttpResp(200, {'success': True, 'data': valid_body})
                if method == 'GET':
                    return _MemHttpResp(200, {'success': True, 'data': {'id': rid, 'recording_id': rid, 'state': 'deleted'}})
                raise AssertionError(f'unexpected call: {method} {path}')

            ad_c = ShellEchoSandboxAdapter('http://127.0.0.1:9999')
            with tempfile.TemporaryDirectory() as td, patch.object(_NO_REDIRECT_OPENER, 'open', side_effect=_fake_open_faults):
                rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=ad_c)
                self.addCleanup(rt.close)
                comp = rt._get_computer_store('acme')
                maint = SandboxMaintenanceCoordinator(rt)
                t0 = time.time()

                # 1) Pre-dispatch claim expiry -> `lost_claim`, ZERO remote calls, fresh worker completes once!
                mode['op'] = '204' if (idx_r % 2 == 0) else '200'
                jid_exp = comp.record_erasure_job(
                    session_id=f's-exp-{kind}',
                    workspace_id=rid if kind == 'workspace_legacy' else 'ws-other',
                    pending_refs=[{'kind': kind, 'id': rid, 'state': 'pending'}],
                    last_error='exp-test',
                )
                claimed_exp = comp.claim_due_erasure_jobs(owner='stale-worker', now=t0 + 1.0, lease_seconds=5.0)
                self.assertEqual(len(claimed_exp), 1)
                # Advance clock past claim_expires_at (t0 + 6.0) BEFORE stale-worker executes!
                res_lost = maint.execute_claimed_erasure_job(comp, claimed_exp[0], now=t0 + 10.0)
                self.assertEqual(res_lost, 'lost_claim', f'{kind}: expired claim must abort before remote call')
                self.assertEqual(http_calls_c, [], f'{kind}: expired claim sent remote call!')

                # Fresh worker reclaims and succeeds cleanly with exactly 1 DELETE (HTTP 204 or 200)!
                claimed_fresh = comp.claim_due_erasure_jobs(owner='fresh-worker', now=t0 + 11.0, lease_seconds=60.0)
                self.assertEqual(len(claimed_fresh), 1)
                self.assertEqual(claimed_fresh[0]['job_id'], jid_exp)
                res_ok = maint.execute_claimed_erasure_job(comp, claimed_fresh[0], now=t0 + 12.0)
                self.assertEqual(res_ok, 'completed', f'{kind}: fresh worker must succeed after stale lost_claim')
                self.assertEqual(sum(1 for m, _ in http_calls_c if m == 'DELETE'), 1)

                # 2) Post-dispatch timeout -> 1 DELETE only, subsequent reclaim NEVER re-dispatches DELETE!
                http_calls_c.clear()
                mode['op'] = 'timeout'
                jid_to = comp.record_erasure_job(
                    session_id=f's-to-{kind}',
                    workspace_id=rid if kind == 'workspace_legacy' else 'ws-other',
                    pending_refs=[{'kind': kind, 'id': rid, 'state': 'pending'}],
                    last_error='timeout-test',
                )
                c_to1 = comp.claim_due_erasure_jobs(owner='w-to1', now=t0 + 101.0, lease_seconds=30.0)
                j_to1 = next(j for j in c_to1 if j['job_id'] == jid_to)
                res_to1 = maint.execute_claimed_erasure_job(comp, j_to1, now=t0 + 102.0)
                self.assertEqual(res_to1, 'pending')
                self.assertEqual(sum(1 for m, _ in http_calls_c if m == 'DELETE'), 1)

                c_to2 = comp.claim_due_erasure_jobs(owner='w-to2', now=t0 + 800.0, lease_seconds=30.0)
                j_to2 = next(j for j in c_to2 if j['job_id'] == jid_to)
                res_to2 = maint.execute_claimed_erasure_job(comp, j_to2, now=t0 + 801.0)
                self.assertIn(res_to2, ('completed', 'quarantined'))
                self.assertEqual(sum(1 for m, _ in http_calls_c if m == 'DELETE'), 1, f'{kind}: timeout retry sent duplicate DELETE')

        # (D) Read-only reconciliation GET returning HTTP 202 WITH terminal body `{"state": "deleted"}`
        #     MUST NEVER mark `completed` on `workspace_legacy` or `remote_recording`!
        for kind, rid, expected_path, _valid_body, _bool_key in five_resources[:2]:
            http_calls_d: List[Tuple[str, str]] = []
            get_status = {'code': 202}

            def _fake_open_get202(req: Any, timeout: float = 10.0) -> _MemHttpResp:
                method = req.get_method()
                path = urllib.parse.urlparse(req.full_url).path
                http_calls_d.append((method, path))
                if method == 'DELETE' and path == expected_path:
                    return _MemHttpResp(202, {'state': 'pending'})
                if method == 'GET' and path in (f'/composable/workspaces/{rid}', f'/composable/recordings/{rid}'):
                    return _MemHttpResp(get_status['code'], {'success': True, 'data': {'id': rid, 'recording_id': rid, 'state': 'deleted'}})
                raise AssertionError(f'unexpected HTTP call: {method} {path}')

            ad_d = ShellEchoSandboxAdapter('http://127.0.0.1:9999')
            with tempfile.TemporaryDirectory() as td, patch.object(_NO_REDIRECT_OPENER, 'open', side_effect=_fake_open_get202):
                rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=ad_d)
                self.addCleanup(rt.close)
                comp = rt._get_computer_store('acme')
                maint = SandboxMaintenanceCoordinator(rt)
                t0 = time.time()
                jid = comp.record_erasure_job(
                    session_id=f's-get202-{kind}',
                    workspace_id=rid if kind == 'workspace_legacy' else 'ws-other',
                    pending_refs=[{'kind': kind, 'id': rid, 'state': 'pending'}],
                    last_error='get202-test',
                )
                c1 = comp.claim_due_erasure_jobs(owner='w1', now=t0 + 1.0, lease_seconds=60.0)
                self.assertEqual(maint.execute_claimed_erasure_job(comp, c1[0], now=t0 + 2.0), 'pending')
                # Pass 2: GET returns HTTP 202 with `state: deleted` -> MUST stay `pending` (NEVER completed)!
                c2 = comp.claim_due_erasure_jobs(owner='w2', now=t0 + 600.0, lease_seconds=60.0)
                self.assertEqual(maint.execute_claimed_erasure_job(comp, c2[0], now=t0 + 601.0), 'pending')
                j_mid = next(j for j in comp.list_erasure_jobs() if j['job_id'] == jid)
                self.assertEqual(j_mid['status'], 'pending')
                self.assertEqual(j_mid['pending_refs'][0]['state'], 'dispatched_unknown')
                self.assertEqual(sum(1 for m, _ in http_calls_d if m == 'DELETE'), 1)
                # Pass 3: GET returns HTTP 200 with `state: deleted` -> NOW completes with 0 extra DELETE!
                get_status['code'] = 200
                c3 = comp.claim_due_erasure_jobs(owner='w3', now=t0 + 1200.0, lease_seconds=60.0)
                self.assertEqual(maint.execute_claimed_erasure_job(comp, c3[0], now=t0 + 1201.0), 'completed')
                self.assertEqual(sum(1 for m, _ in http_calls_d if m == 'DELETE'), 1)

        # Also verify `get_erasure_status` rejects HTTP 202!
        ad_es = ShellEchoSandboxAdapter('http://127.0.0.1:9999')
        with patch.object(_NO_REDIRECT_OPENER, 'open', return_value=_MemHttpResp(202, {'workspace_id': 'ws-es-1', 'state': 'ERASED'})):
            with self.assertRaises(SandboxBoundaryError) as cm_es202:
                ad_es.get_erasure_status('ws-es-1')
            self.assertEqual(cm_es202.exception.status_code, 202)

        # (E) Lock-wait claim expiry (clock crosses claim_expires_at DURING SQLite `BEGIN IMMEDIATE`)
        #     across ALL 5 legacy resource types -> `lost_claim`, 0 DELETE calls, 0 dispatch rows written!
        for kind, rid, expected_path, valid_body, _bool_key in five_resources:
            http_calls_e: List[Tuple[str, str]] = []
            sim_clock = {'t': 3_000_000_000.0}
            trace_armed = {'on': False}

            def _fake_open_e(req: Any, timeout: float = 10.0) -> _MemHttpResp:
                http_calls_e.append((req.get_method(), urllib.parse.urlparse(req.full_url).path))
                return _MemHttpResp(200, {'success': True, 'data': valid_body})

            ad_e = ShellEchoSandboxAdapter('http://127.0.0.1:9999')
            with tempfile.TemporaryDirectory() as td, patch.object(_NO_REDIRECT_OPENER, 'open', side_effect=_fake_open_e):
                rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=ad_e)
                self.addCleanup(rt.close)
                comp = rt._get_computer_store('acme')
                maint = SandboxMaintenanceCoordinator(rt, clock=lambda: sim_clock['t'])
                comp.record_erasure_job(
                    session_id=f's-lockexp-{kind}',
                    workspace_id=rid if kind == 'workspace_legacy' else 'ws-other',
                    pending_refs=[{'kind': kind, 'id': rid, 'state': 'pending'}],
                    last_error='lock-exp-test',
                )
                # Claim at T with 5s lease -> expires at T + 5.0
                claimed_e = comp.claim_due_erasure_jobs(owner='w-lock', now=sim_clock['t'], lease_seconds=5.0)
                self.assertEqual(len(claimed_e), 1)
                # Advance clock to T + 6.0 (past expiry) ONLY when SQLite enters BEGIN IMMEDIATE!
                def _on_sql(stmt: str) -> None:
                    if trace_armed['on'] and 'BEGIN IMMEDIATE' in stmt.upper():
                        sim_clock['t'] = 3_000_000_006.0
                        trace_armed['on'] = False

                comp._conn.set_trace_callback(_on_sql)
                sim_clock['t'] = 3_000_000_004.0  # Still valid BEFORE acquiring lock!
                trace_armed['on'] = True
                try:
                    res_lock_exp = maint.execute_claimed_erasure_job(comp, claimed_e[0], now=None)
                finally:
                    comp._conn.set_trace_callback(None)
                self.assertEqual(res_lock_exp, 'lost_claim', f'{kind}: lock-wait expiry must abort before DELETE')
                self.assertEqual(http_calls_e, [], f'{kind}: sent DELETE after lock-wait claim expiry!')
                disp_cnt = comp._conn.execute('SELECT COUNT(*) FROM computer_erasure_dispatches').fetchone()[0]
                self.assertEqual(disp_cnt, 0, f'{kind}: wrote dispatch row after lock-wait claim expiry!')

        # (F) Real batch `run_maintenance_pass()` (now=None) where Job 1 takes 61s under 60s lease ->
        #     Job 2 MUST immediately abort with `lost_claim` (0 DELETE, 0 dispatch rows)!
        #     PLUS PG18 `PostgresComputerTimelineStore.update_erasure_job_progress` lock-wait expiry check!
        batch_calls: List[Tuple[str, str]] = []
        batch_clock = {'t': 3_100_000_000.0}

        def _fake_open_batch(req: Any, timeout: float = 10.0) -> _MemHttpResp:
            path = urllib.parse.urlparse(req.full_url).path
            batch_calls.append((req.get_method(), path))
            if path.endswith('/ws-batch-1'):
                batch_clock['t'] += 61.0  # Exceed 60s claim lease during Job 1!
                return _MemHttpResp(200, {'success': True, 'data': {'workspace_id': 'ws-batch-1', 'destroyed': True}})
            raise AssertionError(f'Job 2 must NEVER send DELETE after lease expired: {path}')

        ad_b = ShellEchoSandboxAdapter('http://127.0.0.1:9999')
        with tempfile.TemporaryDirectory() as td, patch.object(_NO_REDIRECT_OPENER, 'open', side_effect=_fake_open_batch):
            rt_b = MultiTenantPlatformRuntime(Path(td), sandbox_provider=ad_b)
            self.addCleanup(rt_b.close)
            comp_b = rt_b._get_computer_store('acme')
            comp_b.record_erasure_job(
                session_id='s-batch-1', workspace_id='ws-batch-1',
                pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-batch-1', 'state': 'pending'}],
                last_error='b1',
            )
            comp_b.record_erasure_job(
                session_id='s-batch-2', workspace_id='ws-batch-2',
                pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-batch-2', 'state': 'pending'}],
                last_error='b2',
            )
            # Make both jobs due at batch_clock['t']
            comp_b._conn.execute('UPDATE computer_erasure_jobs SET next_retry_at = ?', (batch_clock['t'] - 1.0,))
            comp_b._conn.commit()
            maint_b = SandboxMaintenanceCoordinator(rt_b, clock=lambda: batch_clock['t'])
            m_batch = maint_b.run_maintenance_pass(now=None)
            self.assertEqual(m_batch['erasure_jobs_claimed'], 2)
            self.assertEqual(batch_calls, [('DELETE', '/composable/workspaces/ws-batch-1')])
            j2_disp = comp_b._conn.execute(
                "SELECT COUNT(*) FROM computer_erasure_dispatches WHERE ref_id = 'ws-batch-2'"
            ).fetchone()[0]
            self.assertEqual(j2_disp, 0)

        # PG18 `update_erasure_job_progress` checks fresh clock AFTER `SELECT ... FOR UPDATE`!
        import asyncio
        from veronica.adapters.postgres_computer_store import PostgresComputerTimelineStore
        pg_clock = {'t': 4_000_000_000.0}
        pg_updates: List[str] = []

        class _SlowPgErasureConn:
            async def fetchrow(self, sql: str, *args: Any):
                if 'SELECT status' in sql and 'FOR UPDATE' in sql:
                    pg_clock['t'] = 4_000_000_006.0  # Cross claim_expires_at (T+5) while waiting on FOR UPDATE!
                    return {
                        'status': 'retrying',
                        'attempts': 0,
                        'max_attempts': 8,
                        'next_retry_at': 0.0,
                        'claim_expires_at': 4_000_000_005.0,
                    }
                if 'UPDATE computer_erasure_jobs' in sql:
                    pg_updates.append(sql)
                    return {'job_id': 'cej-pg-1'}
                return None

            def transaction(self):
                class _Tx:
                    async def __aenter__(self_inner): return self_inner
                    async def __aexit__(self_inner, *_a): return False
                return _Tx()

        class _SlowPgErasurePool:
            def acquire(self):
                class _Acq:
                    async def __aenter__(self_inner): return _SlowPgErasureConn()
                    async def __aexit__(self_inner, *_a): return False
                return _Acq()

        pg_cs = PostgresComputerTimelineStore.__new__(PostgresComputerTimelineStore)
        pg_cs._tenant_id = 'acme'
        pg_cs._pool = _SlowPgErasurePool()
        pg_cs._run = lambda coro: asyncio.run(coro)
        pg_ok = pg_cs.update_erasure_job_progress(
            job_id='cej-pg-1',
            claim_owner='w-pg',
            claim_epoch=1,
            pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-pg-1', 'state': 'dispatched_unknown'}],
            status='retrying',
            now=None,
            tenant_id='acme',
            clock=lambda: pg_clock['t'],
        )
        self.assertFalse(pg_ok)
        self.assertEqual(pg_updates, [])

    def test_teardown_sandbox_state_store_outage_defers_and_recovers_cleanly(self) -> None:
        """Transient sandbox_state_store outage during teardown defers safely and recovers via maintenance."""
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            ws_id = derive_sandbox_workspace_id('acme', 's1')
            stub.calls.clear()

            # 1) Outage during teardown must NOT raise uncaught or lose erasure tracking;
            #    it defers `sandbox_state_store` cleanly without dropping computer erasure.
            with patch.object(
                rt,
                '_get_sandbox_state_store',
                side_effect=PermissionError('shared-sandbox-state-store-unavailable:RuntimeError'),
            ):
                status, jid = rt._teardown_session_sandbox_with_handoff('acme', 's1')
                self.assertEqual(status, 'deferred_erasure_job')
                self.assertTrue(jid)
                # Maintenance pass while store is still unavailable keeps ref pending (never falsely completes!)
                res_down = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 120.0, idle_hibernate_seconds=0.0)
                self.assertEqual(res_down['erasure_jobs_completed'], 0)
                self.assertEqual(res_down['erasure_jobs_quarantined'], 0)
                self.assertEqual([c for c in stub.calls if c[0] == 'destroy_workspace'], [])

            comp_store = rt._get_computer_store('acme')
            pending_jobs = [j for j in comp_store.list_erasure_jobs() if j['status'] in ('pending', 'retrying')]
            self.assertEqual(len(pending_jobs), 1)
            self.assertTrue(any(r.get('kind') == 'sandbox_state_store' for r in pending_jobs[0]['pending_refs']))

            # 2) Once sandbox_state_store recovers, maintenance reconciles the persisted binding,
            #    destroys the legacy workspace once, and completes the erasure job cleanly!
            res_rec = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 300.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_rec['erasure_jobs_completed'], 1)
            self.assertEqual(res_rec['erasure_jobs_quarantined'], 0)
            unfinished = [j for j in comp_store.list_erasure_jobs() if j['status'] in ('pending', 'retrying', 'quarantined')]
            self.assertEqual(unfinished, [])
            destroy_calls = [c for c in stub.calls if c[0] == 'destroy_workspace' and c[1] == ws_id]
            self.assertEqual(len(destroy_calls), 1)
            sbx_st_rec = rt._get_sandbox_state_store(create=False)
            assert sbx_st_rec is not None
            b_rec = sbx_st_rec.get_binding(tenant_id='acme', session_id='s1')
            self.assertTrue(b_rec is None or b_rec['state'] == 'revoked')

            # 3) Neutral allocating binding with empty `remote_workspace_id` MUST NEVER fall back to legacy destroy!
            sbx_st_rec.claim_or_get_binding(
                tenant_id='acme', session_id='s-alloc', connection_id='c-neutral', connection_revision=1,
                adapter_kind='neutral_http', approved_profiles=['workspace'], network_policy_ref='',
                guarantee_tier='durable_dedup_exec', endpoint_fencing_proven=True, remote_workspace_id='',
            )
            stub.calls.clear()
            comp_store.record_erasure_job(
                session_id='s-alloc',
                workspace_id=derive_sandbox_workspace_id('acme', 's-alloc'),
                pending_refs=[{'kind': 'sandbox_state_store', 'id': 'acme:s-alloc', 'state': 'pending'}],
                last_error='sandbox-state-store-unavailable',
            )
            res_alloc = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 600.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_alloc['erasure_jobs_completed'], 0)
            self.assertEqual([c for c in stub.calls if c[0] == 'destroy_workspace'], [])
            b_alloc = sbx_st_rec.get_binding(tenant_id='acme', session_id='s-alloc')
            assert b_alloc is not None
            self.assertEqual(b_alloc['state'], 'allocating')

            # 4) Custom store returning failed_disk_paths without erasure_job MUST preserve BOTH pre_delete_refs & disk_refs!
            recorded_merged: List[Dict[str, Any]] = []

            class _CustomCompStore:
                def erase_session(self, *_a: Any, **_kw: Any) -> Dict[str, Any]:
                    return {'tracked_leases': [], 'tracked_recording_ids': [], 'failed_disk_paths': ['sqlite:wal_checkpoint_busy']}

                def record_erasure_job(self, **kw: Any) -> str:
                    recorded_merged.append(kw)
                    return 'cej-merged-1'

            with (
                patch.object(
                    rt,
                    '_get_sandbox_state_store',
                    side_effect=PermissionError('shared-sandbox-state-store-unavailable:RuntimeError'),
                ),
                patch.object(rt, '_get_computer_store', return_value=_CustomCompStore()),
            ):
                st_m, jid_m = rt._teardown_session_sandbox_with_handoff('acme', 's-merged')
            self.assertEqual((st_m, jid_m), ('deferred_erasure_job', 'cej-merged-1'))
            self.assertEqual(len(recorded_merged), 1)
            merged_kinds = {r['kind'] for r in recorded_merged[0]['pending_refs']}
            self.assertIn('sandbox_state_store', merged_kinds)
            self.assertIn('sqlite_wal_checkpoint', merged_kinds)

            # 5) Neutral recovery with already-completed cleanup obligation MUST converge draining binding -> revoked!
            b_neu, _ = sbx_st_rec.claim_or_get_binding(
                tenant_id='acme', session_id='s-neu-conv', connection_id='c-neu-conv', connection_revision=1,
                adapter_kind='neutral_http', approved_profiles=['workspace'], network_policy_ref='',
                guarantee_tier='durable_dedup_exec', endpoint_fencing_proven=True, remote_workspace_id='ws-neu-conv',
            )
            sbx_st_rec.update_binding_state(
                tenant_id='acme', session_id='s-neu-conv', new_state='draining', expected_allocation_gen=b_neu['allocation_gen']
            )
            sbx_st_rec.upsert_connection(
                tenant_id='acme', connection_id='c-neu-conv', adapter_kind='neutral_http',
                endpoint_url='http://127.0.0.1:9999', service_identity='svc:neu-conv',
                logical_secret_id=None, egress_scope='loopback', guarantee_tier='durable_dedup_exec',
                endpoint_fencing_proven=True, approved_profiles=['workspace'],
            )
            cb_conv = sbx_st_rec.issue_cleanup_binding(
                tenant_id='acme', connection_id='c-neu-conv', provider_id='c-neu-conv', connection_revision=1,
                endpoint_origin='http://127.0.0.1:9999', executor_identity='http://127.0.0.1:9999',
                bp03_binding_auth_ref='bp03:bind:conv', bp03_effect_auth_ref='bp03:eff:conv',
                bp04_admission_ref='bp04:adm:conv', ttl_seconds=3600.0,
            )
            ob_conv = sbx_st_rec.create_cleanup_obligation(
                tenant_id='acme', session_id='s-neu-conv', binding_id=b_neu['binding_id'],
                allocation_gen=b_neu['allocation_gen'], cleanup_binding_id=cb_conv['cleanup_binding_id'],
                authorization_ref='bp03:bind:conv', resource_handles=['workspace:ws-neu-conv'],
                bp03_binding_auth_ref='bp03:bind:conv', bp03_effect_auth_ref='bp03:eff:conv',
                bp04_admission_ref='bp04:adm:conv', provider_id='c-neu-conv', connection_revision=1,
                endpoint_origin='http://127.0.0.1:9999', executor_identity='http://127.0.0.1:9999',
                remote_workspace_id='ws-neu-conv', remote_generation=1, fencing_token=1,
            )
            sbx_st_rec.claim_cleanup_dispatch(obligation_id=ob_conv['obligation_id'])
            sbx_st_rec.mark_cleanup_outcome(
                obligation_id=ob_conv['obligation_id'], verified_deleted=True, http_status=200,
                deletion_receipt_id='rcpt-conv-1',
            )
            comp_store.record_erasure_job(
                session_id='s-neu-conv', workspace_id='ws-neu-conv',
                pending_refs=[{'kind': 'sandbox_state_store', 'id': 'acme:s-neu-conv', 'state': 'pending'}],
                last_error='sandbox-state-store-unavailable',
            )
            res_neu_conv = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 900.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_neu_conv['erasure_jobs_completed'], 1)
            b_neu_after = sbx_st_rec.get_binding(tenant_id='acme', session_id='s-neu-conv')
            assert b_neu_after is not None
            self.assertEqual(b_neu_after['state'], 'revoked')

            # 6a) Legacy `dispatched_unknown` reconciled via read-only `state=deleted`, revoke fails,
            #     THEN remote deletes record (inspect returns 404): retry MUST still converge via
            #     `pending_binding_revoke` WITHOUT quarantining on 404 or re-dispatching destroy!
            ws_du = derive_sandbox_workspace_id('acme', 's-du-conv')
            b_du, _ = sbx_st_rec.claim_or_get_binding(
                tenant_id='acme', session_id='s-du-conv', connection_id='legacy_composable', connection_revision=1,
                adapter_kind='legacy_composable', approved_profiles=['workspace'], network_policy_ref='',
                guarantee_tier='single_dispatch_attempt', endpoint_fencing_proven=False, remote_workspace_id=ws_du,
            )
            sbx_st_rec.update_binding_state(
                tenant_id='acme', session_id='s-du-conv', new_state='active', expected_allocation_gen=b_du['allocation_gen']
            )
            stub.workspaces[ws_du] = {'id': ws_du, 'state': 'deleted', 'slots': [], 'generation': 1}
            stub.calls.clear()
            comp_store.record_erasure_job(
                session_id='s-du-conv', workspace_id=ws_du,
                pending_refs=[{'kind': 'workspace_legacy', 'id': ws_du, 'state': 'dispatched_unknown'}],
                last_error='previous-timeout',
            )
            with patch.object(rt, '_clear_session_sandbox_binding', side_effect=RuntimeError('db-busy')):
                res_du_fail = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 1200.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_du_fail['erasure_jobs_completed'], 0)
            self.assertEqual(res_du_fail['erasure_jobs_quarantined'], 0)
            b_du_mid = sbx_st_rec.get_binding(tenant_id='acme', session_id='s-du-conv')
            assert b_du_mid is not None
            self.assertEqual(b_du_mid['state'], 'active')
            # Now remote GC removes ws_du so any further inspect_workspace would return bare HTTP 404!
            stub.workspaces.pop(ws_du, None)
            stub.calls.clear()
            res_du_ok = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 1600.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_du_ok['erasure_jobs_completed'], 1)
            self.assertEqual(res_du_ok['erasure_jobs_quarantined'], 0)
            b_du_after = sbx_st_rec.get_binding(tenant_id='acme', session_id='s-du-conv')
            assert b_du_after is not None
            self.assertEqual(b_du_after['state'], 'revoked')
            self.assertEqual([c for c in stub.calls if c[0] in ('destroy_workspace', 'inspect_workspace')], [])

            # 6b) Direct destroy succeeds (remote removes workspace -> future inspect returns 404),
            #     local binding revoke fails once -> retry MUST converge cleanly with 0 extra remote calls!
            ws_dir = derive_sandbox_workspace_id('acme', 's-dir-conv')
            b_dir, _ = sbx_st_rec.claim_or_get_binding(
                tenant_id='acme', session_id='s-dir-conv', connection_id='legacy_composable', connection_revision=1,
                adapter_kind='legacy_composable', approved_profiles=['workspace'], network_policy_ref='',
                guarantee_tier='single_dispatch_attempt', endpoint_fencing_proven=False, remote_workspace_id=ws_dir,
            )
            sbx_st_rec.update_binding_state(
                tenant_id='acme', session_id='s-dir-conv', new_state='active', expected_allocation_gen=b_dir['allocation_gen']
            )
            stub.workspaces[ws_dir] = {'id': ws_dir, 'slots': [], 'generation': 1}
            stub.calls.clear()
            comp_store.record_erasure_job(
                session_id='s-dir-conv', workspace_id=ws_dir,
                pending_refs=[{'kind': 'workspace_legacy', 'id': ws_dir, 'state': 'pending'}],
                last_error='teardown-deferred',
            )
            with patch.object(rt, '_clear_session_sandbox_binding', side_effect=RuntimeError('db-busy')):
                res_dir_fail = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 2000.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_dir_fail['erasure_jobs_completed'], 0)
            self.assertEqual(res_dir_fail['erasure_jobs_quarantined'], 0)
            self.assertEqual(len([c for c in stub.calls if c[0] == 'destroy_workspace' and c[1] == ws_dir]), 1)
            self.assertNotIn(ws_dir, stub.workspaces)  # Remote now returns 404 on inspect!
            stub.calls.clear()
            res_dir_ok = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 2400.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_dir_ok['erasure_jobs_completed'], 1)
            self.assertEqual(res_dir_ok['erasure_jobs_quarantined'], 0)
            b_dir_after = sbx_st_rec.get_binding(tenant_id='acme', session_id='s-dir-conv')
            assert b_dir_after is not None
            self.assertEqual(b_dir_after['state'], 'revoked')
            self.assertEqual([c for c in stub.calls if c[0] in ('destroy_workspace', 'inspect_workspace')], [])

            # 6c) Cross-job `ex_state == 'completed'` hit: Job B queued before Job A completes remote destroy;
            #     when Job B runs and binding revoke fails once -> retry converges cleanly even with remote 404!
            ws_xj = derive_sandbox_workspace_id('acme', 's-xj-conv')
            b_xj, _ = sbx_st_rec.claim_or_get_binding(
                tenant_id='acme', session_id='s-xj-conv', connection_id='legacy_composable', connection_revision=1,
                adapter_kind='legacy_composable', approved_profiles=['workspace'], network_policy_ref='',
                guarantee_tier='single_dispatch_attempt', endpoint_fencing_proven=False, remote_workspace_id=ws_xj,
            )
            sbx_st_rec.update_binding_state(
                tenant_id='acme', session_id='s-xj-conv', new_state='active', expected_allocation_gen=b_xj['allocation_gen']
            )
            stub.workspaces.pop(ws_xj, None)
            comp_store.record_erasure_job(
                session_id='s-xj-conv', workspace_id=ws_xj,
                pending_refs=[{'kind': 'workspace_legacy', 'id': ws_xj, 'state': 'pending'}],
                last_error='cross-job-dup',
            )
            comp_store.reserve_remote_erasure_dispatch(
                session_id='s-xj-conv', ref_kind='workspace_legacy', ref_id=ws_xj,
                dispatch_attempt_id='disp-prior', job_id='cej-prior', tenant_id='acme', now=time.time(),
            )
            comp_store.update_remote_erasure_dispatch_state(
                session_id='s-xj-conv', ref_kind='workspace_legacy', ref_id=ws_xj,
                state='completed', last_error='', tenant_id='acme', now=time.time(),
            )
            stub.calls.clear()
            with patch.object(rt, '_clear_session_sandbox_binding', side_effect=RuntimeError('db-busy')):
                res_xj_fail = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 2800.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_xj_fail['erasure_jobs_completed'], 0)
            self.assertEqual(res_xj_fail['erasure_jobs_quarantined'], 0)
            res_xj_ok = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 3200.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_xj_ok['erasure_jobs_completed'], 1)
            self.assertEqual(res_xj_ok['erasure_jobs_quarantined'], 0)
            b_xj_after = sbx_st_rec.get_binding(tenant_id='acme', session_id='s-xj-conv')
            assert b_xj_after is not None
            self.assertEqual(b_xj_after['state'], 'revoked')
            self.assertEqual([c for c in stub.calls if c[0] in ('destroy_workspace', 'inspect_workspace')], [])

            # 6d) Crash-window `dispatched_unknown` while `computer_erasure_dispatches` already records `completed`
            #     and remote returns 404: uses persisted completion proof, skips remote 404, and revokes binding!
            ws_cw = derive_sandbox_workspace_id('acme', 's-cw-conv')
            b_cw, _ = sbx_st_rec.claim_or_get_binding(
                tenant_id='acme', session_id='s-cw-conv', connection_id='legacy_composable', connection_revision=1,
                adapter_kind='legacy_composable', approved_profiles=['workspace'], network_policy_ref='',
                guarantee_tier='single_dispatch_attempt', endpoint_fencing_proven=False, remote_workspace_id=ws_cw,
            )
            sbx_st_rec.update_binding_state(
                tenant_id='acme', session_id='s-cw-conv', new_state='active', expected_allocation_gen=b_cw['allocation_gen']
            )
            stub.workspaces.pop(ws_cw, None)
            comp_store.record_erasure_job(
                session_id='s-cw-conv', workspace_id=ws_cw,
                pending_refs=[{'kind': 'workspace_legacy', 'id': ws_cw, 'state': 'dispatched_unknown'}],
                last_error='crash-after-dispatch-complete',
            )
            comp_store.reserve_remote_erasure_dispatch(
                session_id='s-cw-conv', ref_kind='workspace_legacy', ref_id=ws_cw,
                dispatch_attempt_id='disp-cw', job_id='cej-cw', tenant_id='acme', now=time.time(),
            )
            comp_store.update_remote_erasure_dispatch_state(
                session_id='s-cw-conv', ref_kind='workspace_legacy', ref_id=ws_cw,
                state='completed', last_error='', tenant_id='acme', now=time.time(),
            )
            stub.calls.clear()
            # 6e) Transient read failure on `get_remote_erasure_dispatch` MUST keep `dispatched_unknown`
            #     with 0 remote calls (NEVER fall through to bare 404 quarantine!); recovery revokes & completes!
            with patch.object(comp_store, 'get_remote_erasure_dispatch', side_effect=RuntimeError('select-denied')):
                res_cw_err = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 3600.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_cw_err['erasure_jobs_completed'], 0)
            self.assertEqual(res_cw_err['erasure_jobs_quarantined'], 0)
            self.assertEqual([c for c in stub.calls if c[0] in ('destroy_workspace', 'inspect_workspace')], [])
            res_cw_ok = rt._sandbox_maintenance.run_maintenance_pass(now=time.time() + 4000.0, idle_hibernate_seconds=0.0)
            self.assertEqual(res_cw_ok['erasure_jobs_completed'], 1)
            self.assertEqual(res_cw_ok['erasure_jobs_quarantined'], 0)
            b_cw_after = sbx_st_rec.get_binding(tenant_id='acme', session_id='s-cw-conv')
            assert b_cw_after is not None
            self.assertEqual(b_cw_after['state'], 'revoked')
            self.assertEqual([c for c in stub.calls if c[0] in ('destroy_workspace', 'inspect_workspace')], [])

    def test_neutral_async_202_and_unconfirmed_capability_mutations_freeze_outcome_unknown(self) -> None:
        """Neutral attach/detach/hibernate/hydrate reject HTTP 202, pending, and unconfirmed bodies."""
        class _StaticClient:
            def __init__(self) -> None:
                self.status = 200
                self.payload: Any = {}

            def request_json(self, method: str, url: str, payload: Any = None, headers: Any = None, timeout: Any = None):
                return self.status, {}, self.payload

        client = _StaticClient()
        static_egress = SafeEgressPolicy(
            allowed_schemes=('http',),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(9999,),
            allow_http_for_loopback_only=True,
        )
        ad = NeutralHttpSandboxAdapter(
            base_url='http://127.0.0.1:9999',
            egress_policy=static_egress,
            tenant_id='acme',
            service_identity='http://127.0.0.1:9999',
        )
        ad._client = client  # type: ignore[assignment]

        # 1) Direct adapter checks for attach_capability (including conflicting status/state, explicit null & non-bool flags)
        for st, body, exp_status, exp_code in (
            (202, {}, 202, 'sandbox-attach-capability-pending'),
            (202, {'status': 'pending'}, 202, 'sandbox-attach-capability-pending'),
            (202, {'attached': True}, 202, 'sandbox-attach-capability-pending'),
            (200, {'status': 'attaching'}, 202, 'sandbox-attach-capability-pending'),
            (200, {'pending': True}, 202, 'sandbox-attach-capability-pending'),
            (200, {'status': 'completed', 'state': 'pending', 'attached': True}, 202, 'sandbox-attach-capability-pending'),
            (200, {'pending': 'true', 'attached': True}, 502, 'sandbox-invalid-attach-response'),
            (200, {'pending': None, 'attached': True}, 502, 'sandbox-invalid-attach-response'),
            (200, {'accepted_pending': None, 'attached': True}, 502, 'sandbox-invalid-attach-response'),
            (200, {'status': None, 'attached': True}, 502, 'sandbox-invalid-attach-response'),
            (200, {'state': None, 'attached': True}, 502, 'sandbox-invalid-attach-response'),
            (200, {'pending': True, 'status': None, 'attached': True}, 502, 'sandbox-invalid-attach-response'),
            (200, {'status': 'failed', 'attached': True}, 502, 'sandbox-attach-capability-unconfirmed'),
            (200, {}, 502, 'sandbox-attach-capability-unconfirmed'),
            (200, {'attached': False}, 502, 'sandbox-attach-capability-unconfirmed'),
            (200, {'attached': 'true'}, 502, 'sandbox-invalid-attach-response'),
        ):
            client.status, client.payload = st, body
            with self.assertRaises(SandboxBoundaryError) as cm_att:
                ad.attach_capability(
                    'ws-1', capability_profile_ref='document_render', operation_id='op-a',
                    idempotency_key='ik-a', expected_generation=1, fencing_token=1,
                )
            self.assertEqual(cm_att.exception.status_code, exp_status, f'attach status {(st, body)}')
            self.assertEqual(cm_att.exception.error_code, exp_code, f'attach case {(st, body)}')

        for st, body in (
            (200, {'attached': True, 'generation': 2}),
            (201, {'status': 'attached', 'generation': 3}),
        ):
            client.status, client.payload = st, body
            ok_att = ad.attach_capability(
                'ws-1', capability_profile_ref='document_render', operation_id='op-a',
                idempotency_key='ik-a', expected_generation=1, fencing_token=1,
            )
            self.assertIs(ok_att['attached'], True)

        # 2) Direct adapter checks for detach_capability (including conflicting status/state, explicit null & non-bool flags)
        for st, body, exp_status, exp_code in (
            (202, {}, 202, 'sandbox-detach-capability-pending'),
            (202, {'detached': True}, 202, 'sandbox-detach-capability-pending'),
            (200, {'status': 'detaching'}, 202, 'sandbox-detach-capability-pending'),
            (200, {'pending': True}, 202, 'sandbox-detach-capability-pending'),
            (200, {'status': 'completed', 'state': 'pending', 'detached': True}, 202, 'sandbox-detach-capability-pending'),
            (200, {'accepted_pending': 'true', 'detached': True}, 502, 'sandbox-invalid-detach-response'),
            (200, {'pending': None, 'detached': True}, 502, 'sandbox-invalid-detach-response'),
            (200, {'accepted_pending': None, 'detached': True}, 502, 'sandbox-invalid-detach-response'),
            (200, {'status': None, 'detached': True}, 502, 'sandbox-invalid-detach-response'),
            (200, {'state': None, 'detached': True}, 502, 'sandbox-invalid-detach-response'),
            (200, {'pending': True, 'status': None, 'detached': True}, 502, 'sandbox-invalid-detach-response'),
            (200, {'status': 'failed', 'detached': True}, 502, 'sandbox-detach-capability-unconfirmed'),
            (200, {}, 502, 'sandbox-detach-capability-unconfirmed'),
            (200, {'detached': False}, 502, 'sandbox-detach-capability-unconfirmed'),
            (200, {'detached': 'true'}, 502, 'sandbox-invalid-detach-response'),
        ):
            client.status, client.payload = st, body
            with self.assertRaises(SandboxBoundaryError) as cm_det:
                ad.detach_capability(
                    'ws-1', capability_profile_ref='document_render', operation_id='op-d',
                    idempotency_key='ik-d', expected_generation=1, fencing_token=1,
                )
            self.assertEqual(cm_det.exception.status_code, exp_status, f'detach status {(st, body)}')
            self.assertEqual(cm_det.exception.error_code, exp_code, f'detach case {(st, body)}')

        for st, body in (
            (204, {}),
            (200, {'detached': True}),
            (200, {'status': 'detached'}),
        ):
            client.status, client.payload = st, body
            ok_det = ad.detach_capability(
                'ws-1', capability_profile_ref='document_render', operation_id='op-d',
                idempotency_key='ik-d', expected_generation=1, fencing_token=1,
            )
            self.assertIs(ok_det['detached'], True)

        # 3) Hibernate / Hydrate reject HTTP 202 AND HTTP 200 with pending / explicit null / conflicting status flags
        for st, body, exp_status, exp_code in (
            (202, {'state': 'HIBERNATED', 'hibernation_generation': 1}, 202, 'sandbox-hibernate-pending'),
            (200, {'state': 'HIBERNATED', 'pending': True, 'hibernation_generation': 1}, 202, 'sandbox-hibernate-pending'),
            (200, {'state': 'HIBERNATED', 'status': 'pending', 'hibernation_generation': 1}, 202, 'sandbox-hibernate-pending'),
            (200, {'state': 'HIBERNATED', 'pending': 'true', 'hibernation_generation': 1}, 502, 'sandbox-invalid-hibernation-response'),
            (200, {'state': 'HIBERNATED', 'pending': None, 'hibernation_generation': 1}, 502, 'sandbox-invalid-hibernation-response'),
            (200, {'state': 'HIBERNATED', 'accepted_pending': None, 'hibernation_generation': 1}, 502, 'sandbox-invalid-hibernation-response'),
            (200, {'state': 'HIBERNATED', 'status': None, 'hibernation_generation': 1}, 502, 'sandbox-invalid-hibernation-response'),
            (200, {'state': None, 'hibernation_generation': 1}, 502, 'sandbox-invalid-hibernation-response'),
            (200, {'state': 'HIBERNATED', 'pending': True, 'status': None, 'hibernation_generation': 1}, 502, 'sandbox-invalid-hibernation-response'),
        ):
            client.status, client.payload = st, body
            with self.assertRaises(SandboxBoundaryError) as cm_hib:
                ad.hibernate_workspace('ws-1', operation_id='op-h', idempotency_key='ik-h', expected_generation=1, fencing_token=1)
            self.assertEqual(cm_hib.exception.status_code, exp_status, f'hibernate status {(st, body)}')
            self.assertEqual(cm_hib.exception.error_code, exp_code, f'hibernate case {(st, body)}')
        for st, body, exp_status, exp_code in (
            (202, {'state': 'READY', 'generation': 2}, 202, 'sandbox-hydrate-pending'),
            (200, {'state': 'READY', 'status': 'pending', 'generation': 2}, 202, 'sandbox-hydrate-pending'),
            (200, {'state': 'READY', 'pending': True, 'generation': 2}, 202, 'sandbox-hydrate-pending'),
            (200, {'state': 'READY', 'pending': None, 'generation': 2}, 502, 'sandbox-invalid-hydration-response'),
            (200, {'state': 'READY', 'accepted_pending': None, 'generation': 2}, 502, 'sandbox-invalid-hydration-response'),
            (200, {'state': 'READY', 'status': None, 'generation': 2}, 502, 'sandbox-invalid-hydration-response'),
            (200, {'state': None, 'generation': 2}, 502, 'sandbox-invalid-hydration-response'),
            (200, {'state': 'READY', 'pending': True, 'status': None, 'generation': 2}, 502, 'sandbox-invalid-hydration-response'),
            (200, {'state': 'READY', 'status': 'failed', 'generation': 2}, 502, 'sandbox-invalid-hydration-response'),
        ):
            client.status, client.payload = st, body
            with self.assertRaises(SandboxBoundaryError) as cm_hyd:
                ad.hydrate_workspace('ws-1', operation_id='op-hy', idempotency_key='ik-hy', expected_hibernation_generation=1, fencing_token=1)
            self.assertEqual(cm_hyd.exception.status_code, exp_status, f'hydrate status {(st, body)}')
            self.assertEqual(cm_hyd.exception.error_code, exp_code, f'hydrate case {(st, body)}')

        # 4) End-to-end runtime verification: Neutral HTTP 202 on attach & detach freezes `outcome_unknown` (NEVER completed!)
        srv = _NeutralMockServer(dynamic_capabilities_flag=True)
        base_url = srv.start()
        self.addCleanup(srv.stop)
        port = int(base_url.rsplit(':', 1)[1])
        egress = SafeEgressPolicy(
            allowed_schemes=('http', 'https'),
            allow_loopback_hosts=('127.0.0.1',),
            allow_loopback_ports=(port,),
            allow_http_for_loopback_only=True,
        )
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(
                Path(td),
                sandbox_provider=UnconfiguredSandboxAdapter(),
                sandbox_egress_policy=egress,
                enforce_capability_entitlements=True,
            )
            self.addCleanup(rt.close)
            srv.bind_authority_runtime(rt)
            _set_entitlement(rt, 'acme', allowed_sandbox_profiles=['workspace', 'exec', 'document_render'])
            _bootstrap_session(rt, session_id='s-att-202', grant_id='g1')
            _bootstrap_session(rt, session_id='s-det-202', grant_id='g2')
            rt.upsert_tenant_sandbox_connection('acme', 'alice', 'acme', {
                'connection_id': 'c-async', 'adapter_kind': 'neutral_http', 'endpoint_url': base_url,
                'approved_profiles': ['workspace', 'exec', 'document_render'],
            })
            pr = rt.probe_tenant_sandbox_connection('acme', 'alice', 'acme', 'c-async')
            self.assertTrue(pr['ctk_report']['all_required_passed'])
            rt.transition_tenant_sandbox_connection_state('acme', 'alice', 'acme', 'c-async', {
                'state': 'active', 'expected_version': pr['connection']['version'],
            })
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-att-202', {'connection_id': 'c-async'})
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's-det-202', {'connection_id': 'c-async'})

            orig_call = NeutralHttpSandboxAdapter._call_json

            def _call_attach_202(ad_self, method, path, **kw):
                if method == 'POST' and path.endswith('/capabilities'):
                    return 202, {}, {'operation_id': 'remote-att-202', 'status': 'pending'}
                return orig_call(ad_self, method, path, **kw)

            with patch.object(NeutralHttpSandboxAdapter, '_call_json', _call_attach_202):
                with self.assertRaises(SandboxBoundaryError) as cm_rt_att:
                    rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's-att-202', 'office')
            self.assertEqual(cm_rt_att.exception.error_code, 'sandbox-attach-capability-pending')
            st = rt._get_sandbox_state_store(create=False)
            assert st is not None
            att_ops = [o for o in st.list_operations(tenant_id='acme', session_id='s-att-202') if o['operation_kind'] == 'sandbox.capability.attach']
            self.assertEqual(len(att_ops), 1)
            self.assertEqual(att_ops[0]['status'], 'outcome_unknown')
            self.assertEqual(att_ops[0]['error_code'], 'sandbox-attach-capability-pending')
            self.assertEqual(att_ops[0]['remote_operation_id'], 'remote-att-202')

            def _call_detach_202(ad_self, method, path, **kw):
                if method == 'DELETE' and '/capabilities/' in path:
                    return 202, {}, {'operation_id': 'remote-det-202', 'status': 'pending'}
                return orig_call(ad_self, method, path, **kw)

            with patch.object(NeutralHttpSandboxAdapter, '_call_json', _call_detach_202):
                with self.assertRaises(SandboxBoundaryError) as cm_rt_det:
                    rt.detach_session_sandbox_capability('acme', 'alice', 'acme', 's-det-202', 'office')
            self.assertEqual(cm_rt_det.exception.error_code, 'sandbox-detach-capability-pending')
            det_ops = [o for o in st.list_operations(tenant_id='acme', session_id='s-det-202') if o['operation_kind'] == 'sandbox.capability.detach']
            self.assertEqual(len(det_ops), 1)
            self.assertEqual(det_ops[0]['status'], 'outcome_unknown')
            self.assertEqual(det_ops[0]['error_code'], 'sandbox-detach-capability-pending')
            self.assertEqual(det_ops[0]['remote_operation_id'], 'remote-det-202')

    def test_foreground_lease_blocks_concurrent_capability_mutations_with_turn_attach_parity(self) -> None:
        """Active foreground work leases block attach & detach; turn leases block detach while allowing on-demand attach."""
        stub = _RichStubSandbox()
        with tempfile.TemporaryDirectory() as td:
            rt = MultiTenantPlatformRuntime(Path(td), sandbox_provider=stub)
            self.addCleanup(rt.close)
            _bootstrap_session(rt)
            rt.ensure_session_sandbox('acme', 'alice', 'acme', 's1')
            st = rt._get_sandbox_state_store(create=False)
            assert st is not None

            # 1) Active `exec` or `files` foreground lease MUST block BOTH attach and detach with 0 remote calls!
            for kind_name in ('exec', 'files'):
                stub.calls.clear()
                with rt._sandbox_foreground_lease('acme', 's1', lease_kind=kind_name, ttl_seconds=60.0):
                    with self.assertRaises(SandboxStateConflictError) as cm_a:
                        rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
                    self.assertEqual(cm_a.exception.code, 'sandbox-workspace-active-foreground-lease')
                    with self.assertRaises(SandboxStateConflictError) as cm_d:
                        rt.detach_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
                    self.assertEqual(cm_d.exception.code, 'sandbox-workspace-active-foreground-lease')
                self.assertEqual(stub.calls, [])

            # 2) Active `turn` & `turn_stream` leases block `detach`, allow on-demand `attach`,
            #    AND allow renewal during `sandbox.capability.attach`!
            for turn_kind in ('turn', 'turn_stream'):
                with rt._sandbox_foreground_lease('acme', 's1', lease_kind=turn_kind, ttl_seconds=60.0) as turn_h:
                    stub.calls.clear()
                    with self.assertRaises(SandboxStateConflictError) as cm_td:
                        rt.detach_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
                    self.assertEqual(cm_td.exception.code, 'sandbox-workspace-active-foreground-lease')
                    self.assertEqual(stub.calls, [])

                    # On-demand attach inside an active turn succeeds cleanly!
                    att = rt.ensure_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
                    self.assertEqual(att['capability'], 'office')

                    # Renewing `turn` / `turn_stream` while `sandbox.capability.attach` holds `lifecycle_op_id` succeeds!
                    b_cur = st.get_binding(tenant_id='acme', session_id='s1')
                    assert b_cur is not None
                    op_name = f'op_att_{turn_kind}_renew'
                    b_att, _ = st.begin_lifecycle_operation(
                        tenant_id='acme', session_id='s1', operation_kind='sandbox.capability.attach',
                        request_ref=f'att-in-{turn_kind}', args_digest='att', expected_allocation_gen=b_cur['allocation_gen'],
                        expected_state_version=b_cur['state_version'], lifecycle_op_id=op_name,
                        lease_expires_at=time.time() + 60.0,
                    )
                    ep2 = st.renew_foreground_lease(lease_id=turn_h.lease_id, expected_epoch=turn_h.epoch, ttl_seconds=60.0)
                    self.assertEqual(ep2, turn_h.epoch + 1)
                    st.complete_lifecycle_operation(
                        tenant_id='acme', session_id='s1', expected_allocation_gen=b_att['allocation_gen'],
                        expected_state_version=b_att['state_version'], lifecycle_op_id=op_name,
                        target_binding_state='active', op_status='completed',
                    )

            # 2b) `ignore_lease_id` consistently applies to hibernate as well as attach/detach!
            with rt._sandbox_foreground_lease('acme', 's1', lease_kind='exec', ttl_seconds=60.0) as own_h:
                b_cur = st.get_binding(tenant_id='acme', session_id='s1')
                assert b_cur is not None
                with self.assertRaises(SandboxStateConflictError):
                    st.begin_lifecycle_operation(
                        tenant_id='acme', session_id='s1', operation_kind='sandbox.workspace.hibernate',
                        request_ref='hib-blocked', args_digest='hib', expected_allocation_gen=b_cur['allocation_gen'],
                        expected_state_version=b_cur['state_version'], lifecycle_op_id='op_hib_blocked',
                        lease_expires_at=time.time() + 60.0,
                    )
                b_hib_ign, _ = st.begin_lifecycle_operation(
                    tenant_id='acme', session_id='s1', operation_kind='sandbox.workspace.hibernate',
                    request_ref='hib-ign', args_digest='hib', expected_allocation_gen=b_cur['allocation_gen'],
                    expected_state_version=b_cur['state_version'], lifecycle_op_id='op_hib_ign',
                    lease_expires_at=time.time() + 60.0, ignore_lease_id=own_h.lease_id,
                )
                st.complete_lifecycle_operation(
                    tenant_id='acme', session_id='s1', expected_allocation_gen=b_hib_ign['allocation_gen'],
                    expected_state_version=b_hib_ign['state_version'], lifecycle_op_id='op_hib_ign',
                    target_binding_state='active', op_status='failed', error_code='cancelled-test',
                )

            # 3) Once leases are released, detach succeeds cleanly!
            det_ok = rt.detach_session_sandbox_capability('acme', 'alice', 'acme', 's1', 'office')
            self.assertEqual(det_ok['capability'], 'office')

        # 4) PostgreSQL SQL/logic parity for begin_lifecycle_operation & renew_foreground_lease!
        import asyncio
        from veronica.adapters.sandbox_state_store import PostgresSandboxStateStore

        def _make_pg_store(conn_obj: Any) -> PostgresSandboxStateStore:
            class _Pool:
                def acquire(self):
                    class _Acq:
                        async def __aenter__(self_in):
                            return conn_obj

                        async def __aexit__(self_in, *exc):
                            return False
                    return _Acq()

            pg = object.__new__(PostgresSandboxStateStore)
            pg._pool = _Pool()
            pg._run = lambda coro: asyncio.run(coro)  # type: ignore[assignment]
            return pg

        class _PgLeaseConn:
            def __init__(self, active_lease_kind: Optional[str], active_lease_id: str = 'sbl_active') -> None:
                self.active_lease_kind = active_lease_kind
                self.active_lease_id = active_lease_id
                self.seen_sqls: List[str] = []

            async def fetchrow(self, sql: str, *args: Any):
                self.seen_sqls.append(sql)
                if 'FROM sandbox_bindings' in sql:
                    return {
                        'binding_id': 'sb_1', 'tenant_id': 'acme', 'session_id': 's1',
                        'allocation_gen': 1, 'state_version': 1, 'fencing_token': 1,
                        'state': 'active', 'lifecycle_op_id': '',
                    }
                if 'FROM sandbox_activity_leases' in sql:
                    if self.active_lease_kind is None:
                        return None
                    if 'lease_id != $4' in sql and len(args) >= 4 and args[3] == self.active_lease_id:
                        return None
                    if "lease_kind NOT IN ('turn', 'turn_stream')" in sql and self.active_lease_kind in ('turn', 'turn_stream'):
                        return None
                    return {'lease_id': self.active_lease_id}
                if 'INSERT INTO sandbox_operations' in sql:
                    return {
                        'operation_id': args[0], 'tenant_id': args[1], 'session_id': args[2],
                        'request_ref': args[3], 'binding_id': args[4], 'allocation_gen': args[5],
                        'fencing_token': args[6], 'operation_kind': args[7], 'args_digest': args[8],
                        'status': 'pending', 'remote_operation_id': '', 'result_json': '{}',
                        'error_code': '', 'reconciled_by': '', 'reconciliation_note': '',
                        'created_at': args[9], 'updated_at': args[9],
                    }
                if 'UPDATE sandbox_bindings' in sql:
                    return {
                        'binding_id': 'sb_1', 'tenant_id': 'acme', 'session_id': 's1',
                        'connection_id': 'c1', 'connection_revision': 1, 'adapter_kind': 'neutral_http',
                        'allocation_gen': 1, 'state_version': 2, 'fencing_token': 1,
                        'remote_workspace_id': 'ws-1', 'remote_generation': '1', 'hibernation_gen': '0',
                        'state': 'hibernating', 'lifecycle_op_id': 'op_hib_ign',
                        'approved_profiles_json': '["workspace"]', 'network_policy_ref': '',
                        'guarantee_tier': 'durable_dedup_exec', 'endpoint_fencing_proven': 1,
                        'last_activity_at': 1.0, 'created_at': 1.0, 'updated_at': 1.0,
                    }
                return None

            def transaction(self):
                class _Tx:
                    async def __aenter__(self_in):
                        return self_in

                    async def __aexit__(self_in, *exc):
                        return False
                return _Tx()

        # PostgreSQL blocks attach when active `exec` lease exists
        pg_exec = _make_pg_store(_PgLeaseConn('exec'))
        with self.assertRaises(SandboxStateConflictError) as cm_pg_att:
            pg_exec.begin_lifecycle_operation(
                tenant_id='acme', session_id='s1', operation_kind='sandbox.capability.attach',
                request_ref='req-att', args_digest='dig-att', expected_allocation_gen=1, expected_state_version=1,
                lifecycle_op_id='op-att-pg', lease_expires_at=time.time() + 60.0,
            )
        self.assertEqual(cm_pg_att.exception.code, 'sandbox-workspace-active-foreground-lease')

        # PostgreSQL blocks detach when active `turn` or `turn_stream` lease exists
        for pg_tk in ('turn', 'turn_stream'):
            pg_turn = _make_pg_store(_PgLeaseConn(pg_tk))
            with self.assertRaises(SandboxStateConflictError) as cm_pg_det:
                pg_turn.begin_lifecycle_operation(
                    tenant_id='acme', session_id='s1', operation_kind='sandbox.capability.detach',
                    request_ref=f'req-det-{pg_tk}', args_digest='dig-det', expected_allocation_gen=1, expected_state_version=1,
                    lifecycle_op_id=f'op-det-{pg_tk}', lease_expires_at=time.time() + 60.0,
                )
            self.assertEqual(cm_pg_det.exception.code, 'sandbox-workspace-active-foreground-lease')

        # PostgreSQL honors `ignore_lease_id` on hibernate as well
        pg_hib_ign = _make_pg_store(_PgLeaseConn('exec', active_lease_id='sbl_own'))
        b_pg_ign, _ = pg_hib_ign.begin_lifecycle_operation(
            tenant_id='acme', session_id='s1', operation_kind='sandbox.workspace.hibernate',
            request_ref='r-hib-ign', args_digest='d-hib', expected_allocation_gen=1, expected_state_version=1,
            lifecycle_op_id='op_hib_ign', lease_expires_at=time.time() + 60.0, ignore_lease_id='sbl_own',
        )
        self.assertEqual(b_pg_ign['state'], 'hibernating')

        # PostgreSQL allows `turn` / `turn_stream` renewal during active `sandbox.capability.attach`
        for pg_tk in ('turn', 'turn_stream'):
            class _PgTurnRenewConn:
                def __init__(self, lk: str) -> None:
                    self.lk = lk
                    self.updated = False

                async def fetchrow(self, sql: str, *args: Any):
                    if 'FROM sandbox_activity_leases' in sql:
                        return {'tenant_id': 'acme', 'session_id': 's1', 'lease_kind': self.lk, 'lease_epoch': 1, 'expires_at': time.time() + 30.0}
                    if 'FROM sandbox_bindings' in sql:
                        return {'state': 'active', 'lifecycle_op_id': 'op_att_pg'}
                    if 'FROM sandbox_operations' in sql:
                        return {'operation_kind': 'sandbox.capability.attach'}
                    return None

                async def execute(self, sql: str, *args: Any) -> str:
                    if 'UPDATE sandbox_activity_leases' in sql:
                        self.updated = True
                    return 'OK'

                def transaction(self):
                    class _Tx:
                        async def __aenter__(self_in):
                            return self_in

                        async def __aexit__(self_in, *exc):
                            return False
                    return _Tx()

            pg_ren_conn = _PgTurnRenewConn(pg_tk)
            pg_ren = _make_pg_store(pg_ren_conn)
            self.assertEqual(pg_ren.renew_foreground_lease(lease_id=f'sbl_{pg_tk}', expected_epoch=1, ttl_seconds=60.0), 2)
            self.assertTrue(pg_ren_conn.updated)


_LIVE_PG18_DSN = os.environ.get('VERONICA_TEST_POSTGRES_DSN', '').strip()
try:
    import asyncpg as _asyncpg_mod  # type: ignore[import-not-found]
    _HAS_LIVE_ASYNCPG = True
except Exception:
    _asyncpg_mod = None
    _HAS_LIVE_ASYNCPG = False


@unittest.skipUnless(
    bool(_LIVE_PG18_DSN) and _HAS_LIVE_ASYNCPG,
    'Set VERONICA_TEST_POSTGRES_DSN with asyncpg installed for Live PostgreSQL 18 HA tests',
)
class TestLivePostgres18MultiReplicaHA(unittest.TestCase):
    """Real PostgreSQL 18 multi-replica HA verification for sandbox concurrency, locks, and DR-09."""

    def _run_pg_sql(self, sql: str, *args: Any) -> Any:
        import asyncio

        async def _op() -> Any:
            conn = await _asyncpg_mod.connect(_LIVE_PG18_DSN)
            try:
                return await conn.fetch(sql, *args)
            finally:
                await conn.close()

        return asyncio.run(_op())

    def _seed_active_pg_conn(self, store: Any, tenant_id: str, connection_id: str) -> Dict[str, Any]:
        c = store.upsert_connection(
            tenant_id=tenant_id,
            connection_id=connection_id,
            adapter_kind='neutral_http',
            endpoint_url='https://sandbox.example.com',
            service_identity='svc-ha',
            logical_secret_id=None,
            egress_scope='external',
            guarantee_tier='reconcilable_exec',
            endpoint_fencing_proven=True,
            approved_profiles=['workspace', 'exec'],
            state='draft',
        )
        c = store.transition_connection_state(
            tenant_id=tenant_id,
            connection_id=connection_id,
            new_state='active',
            expected_version=int(c['version']),
            formal_admitted=True,
            tenant_explicit_grant=True,
        )
        return store.record_connection_health_snapshot(
            tenant_id=tenant_id,
            connection_id=connection_id,
            health_status='healthy',
        )

    def test_pg18_ha_dual_replica_foreground_lease_row_lock_wait_expiry_and_hibernation_exclusion(self) -> None:
        import asyncio
        from veronica.adapters.sandbox_state_store import PostgresSandboxStateStore

        tid = f'pg18_ha_lease_{secrets.token_hex(4)}'
        sid = 'sess-ha-1'
        st1 = PostgresSandboxStateStore(_LIVE_PG18_DSN)
        st2 = PostgresSandboxStateStore(_LIVE_PG18_DSN)
        self.addCleanup(st1.close)
        self.addCleanup(st2.close)

        c = self._seed_active_pg_conn(st1, tid, 'conn-ha')
        binding, created = st1.claim_or_get_binding(
            tenant_id=tid,
            session_id=sid,
            connection_id='conn-ha',
            connection_revision=int(c['config_revision']),
            adapter_kind='neutral_http',
            approved_profiles=['workspace', 'exec'],
            network_policy_ref='',
            guarantee_tier='reconcilable_exec',
            endpoint_fencing_proven=True,
            remote_workspace_id='ws-ha-1',
        )
        self.assertTrue(created)
        b_act = st1.update_binding_state(
            tenant_id=tid,
            session_id=sid,
            new_state='active',
            expected_allocation_gen=int(binding['allocation_gen']),
            remote_workspace_id='ws-ha-1',
            remote_generation=1,
        )

        # 1) Replica 1 holds foreground lease -> Replica 2 hibernate CAS is strictly blocked!
        lid_block, _ep_block = st1.acquire_foreground_lease(
            tenant_id=tid, session_id=sid, lease_kind='exec', holder_id='rep-1', ttl_seconds=30.0,
        )
        with self.assertRaises(SandboxStateConflictError):
            st2.begin_lifecycle_operation(
                tenant_id=tid,
                session_id=sid,
                operation_kind='sandbox.workspace.hibernate',
                request_ref='req-hib-ha-1',
                args_digest='sha256:' + '0' * 64,
                expected_allocation_gen=int(b_act['allocation_gen']),
                expected_state_version=int(b_act['state_version']),
                lifecycle_op_id='op-hib-ha-1',
                lease_expires_at=time.time() + 30.0,
            )
        st1.release_foreground_lease(lease_id=lid_block)

        # 2) Sub-second foreground lease expires WHILE Replica 2 waits on REAL PG18 FOR UPDATE row lock!
        lid_exp, ep_exp = st1.acquire_foreground_lease(
            tenant_id=tid, session_id=sid, lease_kind='exec', holder_id='rep-1', ttl_seconds=0.35,
        )
        lock_acquired = threading.Event()
        renew_err: List[BaseException] = []
        renew_timing: Dict[str, float] = {}

        def _hold_binding_row_lock() -> None:
            async def _hold() -> None:
                conn = await _asyncpg_mod.connect(_LIVE_PG18_DSN)
                try:
                    async with conn.transaction():
                        await conn.fetchrow(
                            'SELECT binding_id FROM sandbox_bindings WHERE tenant_id = $1 AND session_id = $2 FOR UPDATE',
                            tid, sid,
                        )
                        lock_acquired.set()
                        await asyncio.sleep(0.60)  # Hold PG18 row lock past 0.35s lease expiry!
                finally:
                    await conn.close()
            asyncio.run(_hold())

        def _contending_renew() -> None:
            self.assertTrue(lock_acquired.wait(timeout=5.0))
            t0 = time.monotonic()
            try:
                st2.renew_foreground_lease(lease_id=lid_exp, expected_epoch=ep_exp, ttl_seconds=10.0)
            except BaseException as exc:
                renew_err.append(exc)
            finally:
                renew_timing['elapsed'] = time.monotonic() - t0

        t_hold = threading.Thread(target=_hold_binding_row_lock)
        t_renew = threading.Thread(target=_contending_renew)
        t_hold.start()
        t_renew.start()
        t_hold.join(timeout=10.0)
        t_renew.join(timeout=10.0)
        self.assertEqual(len(renew_err), 1)
        self.assertIsInstance(renew_err[0], SandboxStateConflictError)
        # Prove contending thread genuinely blocked on PG18 FOR UPDATE row lock rather than pre-expiring!
        self.assertGreaterEqual(renew_timing.get('elapsed', 0.0), 0.35)

    def test_pg18_ha_cleanup_authorization_expiry_under_real_row_lock_contention(self) -> None:
        import asyncio
        from veronica.adapters.sandbox_state_store import PostgresSandboxStateStore

        tid = f'pg18_ha_cln_{secrets.token_hex(4)}'
        st1 = PostgresSandboxStateStore(_LIVE_PG18_DSN)
        st2 = PostgresSandboxStateStore(_LIVE_PG18_DSN)
        self.addCleanup(st1.close)
        self.addCleanup(st2.close)

        c = self._seed_active_pg_conn(st1, tid, 'conn-cln')
        cfg_rev = int(c['config_revision'])
        cb1 = st1.issue_cleanup_binding(
            tenant_id=tid,
            connection_id='conn-cln',
            provider_id='conn-cln',
            connection_revision=cfg_rev,
            endpoint_origin='https://sandbox.example.com',
            executor_identity='veronica-cleaner',
            bp03_binding_auth_ref='bp03-bind-1',
            bp03_effect_auth_ref='bp03-eff-1',
            bp04_admission_ref='bp04-adm-1',
        )
        ob1 = st1.create_cleanup_obligation(
            tenant_id=tid,
            session_id='s-cln-1',
            binding_id='bind-1',
            allocation_gen=1,
            cleanup_binding_id=cb1['cleanup_binding_id'],
            authorization_ref='bp03-bind-1',
            resource_handles=['workspace:ws-cln-1'],
            bp03_binding_auth_ref='bp03-bind-1',
            bp03_effect_auth_ref='bp03-eff-1',
            bp04_admission_ref='bp04-adm-1',
            provider_id='conn-cln',
            connection_revision=cfg_rev,
            endpoint_origin='https://sandbox.example.com',
            executor_identity='veronica-cleaner',
            remote_workspace_id='ws-cln-1',
            remote_generation=1,
            fencing_token=1,
        )
        # Set binding expires_at to T + 0.35s in real PG18!
        self._run_pg_sql(
            'UPDATE sandbox_cleanup_bindings SET expires_at = $1 WHERE cleanup_binding_id = $2',
            time.time() + 0.35,
            cb1['cleanup_binding_id'],
        )

        # Hold REAL PG18 FOR UPDATE row lock on obligation while expires_at elapses -> claim_cleanup_dispatch quarantines!
        ob_locked = threading.Event()
        claim_err: List[BaseException] = []
        claim_timing: Dict[str, float] = {}

        def _hold_ob_lock() -> None:
            async def _hold() -> None:
                conn = await _asyncpg_mod.connect(_LIVE_PG18_DSN)
                try:
                    async with conn.transaction():
                        await conn.fetchrow(
                            'SELECT obligation_id FROM sandbox_cleanup_obligations WHERE obligation_id = $1 FOR UPDATE',
                            ob1['obligation_id'],
                        )
                        ob_locked.set()
                        await asyncio.sleep(0.60)
                finally:
                    await conn.close()
            asyncio.run(_hold())

        def _contending_claim() -> None:
            self.assertTrue(ob_locked.wait(timeout=5.0))
            t0 = time.monotonic()
            try:
                st2.claim_cleanup_dispatch(obligation_id=ob1['obligation_id'])
            except BaseException as exc:
                claim_err.append(exc)
            finally:
                claim_timing['elapsed'] = time.monotonic() - t0

        t1 = threading.Thread(target=_hold_ob_lock)
        t2 = threading.Thread(target=_contending_claim)
        t1.start()
        t2.start()
        t1.join(timeout=10.0)
        t2.join(timeout=10.0)
        self.assertEqual(len(claim_err), 1)
        self.assertIsInstance(claim_err[0], SandboxStateConflictError)
        self.assertGreaterEqual(claim_timing.get('elapsed', 0.0), 0.35)
        obs_after = st1.list_cleanup_obligations(tenant_id=tid, session_id='s-cln-1')
        self.assertEqual(obs_after[0]['status'], 'quarantined')

        # Now test mark_cleanup_outcome when binding is revoked in-flight by Replica 2 BEFORE Replica 1 commits!
        cb2 = st1.issue_cleanup_binding(
            tenant_id=tid,
            connection_id='conn-cln',
            provider_id='conn-cln',
            connection_revision=cfg_rev,
            endpoint_origin='https://sandbox.example.com',
            executor_identity='veronica-cleaner',
            bp03_binding_auth_ref='bp03-bind-2',
            bp03_effect_auth_ref='bp03-eff-2',
            bp04_admission_ref='bp04-adm-2',
        )
        ob2 = st1.create_cleanup_obligation(
            tenant_id=tid,
            session_id='s-cln-2',
            binding_id='bind-2',
            allocation_gen=1,
            cleanup_binding_id=cb2['cleanup_binding_id'],
            authorization_ref='bp03-bind-2',
            resource_handles=['workspace:ws-cln-2'],
            bp03_binding_auth_ref='bp03-bind-2',
            bp03_effect_auth_ref='bp03-eff-2',
            bp04_admission_ref='bp04-adm-2',
            provider_id='conn-cln',
            connection_revision=cfg_rev,
            endpoint_origin='https://sandbox.example.com',
            executor_identity='veronica-cleaner',
            remote_workspace_id='ws-cln-2',
            remote_generation=2,
            fencing_token=2,
        )
        st1.claim_cleanup_dispatch(obligation_id=ob2['obligation_id'])
        st2.revoke_cleanup_bindings(tenant_id=tid, connection_id='conn-cln', reason='ha-inflight-revoke')
        marked = st1.mark_cleanup_outcome(
            obligation_id=ob2['obligation_id'],
            verified_deleted=True,
            http_status=200,
            deletion_receipt_id='rcpt-ha-2',
        )
        self.assertEqual(marked['status'], 'quarantined')

    def test_pg18_ha_advisory_lock_dispatch_serialization_dual_worker_claims_and_lock_wait_expiry(self) -> None:
        import asyncio
        from veronica.adapters.postgres_computer_store import PostgresComputerTimelineStore

        tid = f'pg18_ha_er_{secrets.token_hex(4)}'
        cs1 = PostgresComputerTimelineStore(_LIVE_PG18_DSN, tid)
        cs2 = PostgresComputerTimelineStore(_LIVE_PG18_DSN, tid)
        self.addCleanup(cs1.close)
        self.addCleanup(cs2.close)

        # 1) Atomic single-winner `ON CONFLICT DO NOTHING` on competing reserve_remote_erasure_dispatch calls!
        barrier = threading.Barrier(2)
        results: List[Tuple[bool, Optional[Dict[str, Any]]]] = []
        race_errs: List[BaseException] = []
        res_lock = threading.Lock()

        def _race_reserve(store: Any, tag: str) -> None:
            try:
                barrier.wait(timeout=5.0)
                out = store.reserve_remote_erasure_dispatch(
                    session_id='s-race-1',
                    ref_kind='workspace_legacy',
                    ref_id='ws-race-1',
                    dispatch_attempt_id=f'att-{tag}',
                    job_id=f'job-{tag}',
                    tenant_id=tid,
                )
                with res_lock:
                    results.append(out)
            except BaseException as exc:
                with res_lock:
                    race_errs.append(exc)

        tr1 = threading.Thread(target=_race_reserve, args=(cs1, 'a'))
        tr2 = threading.Thread(target=_race_reserve, args=(cs2, 'b'))
        tr1.start()
        tr2.start()
        tr1.join(timeout=10.0)
        tr2.join(timeout=10.0)
        self.assertEqual(race_errs, [])
        self.assertEqual(len(results), 2)
        self.assertEqual(sum(1 for ok, _ in results if ok), 1)
        self.assertEqual(sum(1 for ok, ex in results if not ok and ex is not None), 1)

        # 1b) Real PG18 `pg_advisory_xact_lock` serializes competing `record_erasure_job` for the SAME session:
        #     - Identical ref race: BOTH return the EXACT SAME deduplicated job_id (only 1 row in PG18)!
        #     - Overlapping ref race: each `(kind, id)` appears in EXACTLY ONE job row (zero duplicate refs)!
        adv_barrier = threading.Barrier(2)
        adv_jids: List[str] = []
        adv_errs: List[BaseException] = []

        def _race_record_identical(store: Any) -> None:
            try:
                adv_barrier.wait(timeout=5.0)
                jid = store.record_erasure_job(
                    session_id='s-adv-race',
                    workspace_id='ws-adv-1',
                    pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-adv-1', 'state': 'pending'}],
                    last_error='err-dup',
                    tenant_id=tid,
                )
                with res_lock:
                    adv_jids.append(jid)
            except BaseException as exc:
                with res_lock:
                    adv_errs.append(exc)

        ta1 = threading.Thread(target=_race_record_identical, args=(cs1,))
        ta2 = threading.Thread(target=_race_record_identical, args=(cs2,))
        ta1.start()
        ta2.start()
        ta1.join(timeout=10.0)
        ta2.join(timeout=10.0)
        self.assertEqual(adv_errs, [])
        self.assertEqual(len(adv_jids), 2)
        self.assertEqual(adv_jids[0], adv_jids[1])
        same_sess_jobs = [j for j in cs1.list_erasure_jobs() if j['session_id'] == 's-adv-race']
        self.assertEqual(len(same_sess_jobs), 1)

        ov_barrier = threading.Barrier(2)
        ov_errs: List[BaseException] = []

        def _race_record_overlap(store: Any, refs: List[Dict[str, Any]]) -> None:
            try:
                ov_barrier.wait(timeout=5.0)
                store.record_erasure_job(
                    session_id='s-adv-overlap',
                    workspace_id='ws-ov-1',
                    pending_refs=refs,
                    last_error='err-ov',
                    tenant_id=tid,
                )
            except BaseException as exc:
                with res_lock:
                    ov_errs.append(exc)

        to_ov1 = threading.Thread(
            target=_race_record_overlap,
            args=(cs1, [{'kind': 'workspace_legacy', 'id': 'ws-ov-1', 'state': 'pending'}]),
        )
        to_ov2 = threading.Thread(
            target=_race_record_overlap,
            args=(cs2, [
                {'kind': 'workspace_legacy', 'id': 'ws-ov-1', 'state': 'pending'},
                {'kind': 'remote_recording', 'id': 'rec-ov-1', 'state': 'pending'},
            ]),
        )
        to_ov1.start()
        to_ov2.start()
        to_ov1.join(timeout=10.0)
        to_ov2.join(timeout=10.0)
        self.assertEqual(ov_errs, [])
        ov_jobs = [j for j in cs1.list_erasure_jobs() if j['session_id'] == 's-adv-overlap']
        ov_all_refs = [(r['kind'], r['id']) for j in ov_jobs for r in j['pending_refs']]
        self.assertEqual(sorted(ov_all_refs), [('remote_recording', 'rec-ov-1'), ('workspace_legacy', 'ws-ov-1')])
        # Complete the advisory-lock test jobs so subsequent dual-worker claim queue sees only j1/j2
        c_adv = cs1.claim_due_erasure_jobs(owner='w-adv-clean', now=time.time() + 1.0, lease_seconds=60.0, limit=16)
        for row_adv in c_adv:
            cs1.update_erasure_job_progress(
                job_id=row_adv['job_id'], claim_owner='w-adv-clean', claim_epoch=int(row_adv['claim_epoch']),
                pending_refs=[], status='completed', tenant_id=tid,
            )

        # 2) Dual workers racing claim_due_erasure_jobs via REAL PG18 FOR UPDATE SKIP LOCKED get disjoint jobs!
        j1 = cs1.record_erasure_job(
            session_id='s-q-1', workspace_id='ws-q-1',
            pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-q-1', 'state': 'pending'}],
            last_error='e1', tenant_id=tid,
        )
        j2 = cs2.record_erasure_job(
            session_id='s-q-2', workspace_id='ws-q-2',
            pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-q-2', 'state': 'pending'}],
            last_error='e2', tenant_id=tid,
        )
        claim_barrier = threading.Barrier(2)
        claimed_ids: List[List[str]] = []
        claim_errs: List[BaseException] = []

        def _race_claim(store: Any, owner: str) -> None:
            try:
                claim_barrier.wait(timeout=5.0)
                rows = store.claim_due_erasure_jobs(owner=owner, now=time.time() + 1.0, lease_seconds=60.0, limit=1, cross_tenant=False)
                with res_lock:
                    claimed_ids.append([r['job_id'] for r in rows])
            except BaseException as exc:
                with res_lock:
                    claim_errs.append(exc)

        tc1 = threading.Thread(target=_race_claim, args=(cs1, 'worker-ha-1'))
        tc2 = threading.Thread(target=_race_claim, args=(cs2, 'worker-ha-2'))
        tc1.start()
        tc2.start()
        tc1.join(timeout=10.0)
        tc2.join(timeout=10.0)
        self.assertEqual(claim_errs, [])
        self.assertEqual(len(claimed_ids), 2)
        self.assertEqual(sorted(len(sub) for sub in claimed_ids), [1, 1])
        flat = [jid for sub in claimed_ids for jid in sub]
        self.assertEqual(sorted(flat), sorted([j1, j2]))

        # 3) Real PG18 FOR UPDATE lock-wait expiry on update_erasure_job_progress!
        j3 = cs1.record_erasure_job(
            session_id='s-lock-exp', workspace_id='ws-lock-exp',
            pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-lock-exp', 'state': 'pending'}],
            last_error='e3', tenant_id=tid,
        )
        c3 = cs1.claim_due_erasure_jobs(owner='worker-exp', now=time.time() + 1.0, lease_seconds=60.0, limit=1)
        self.assertEqual(len(c3), 1)
        self.assertEqual(c3[0]['job_id'], j3)
        self._run_pg_sql(
            'UPDATE computer_erasure_jobs SET claim_expires_at = $1 WHERE tenant_id = $2 AND job_id = $3',
            time.time() + 0.35, tid, j3,
        )
        job_locked = threading.Event()
        upd_out: List[bool] = []
        upd_errs: List[BaseException] = []
        upd_timing: Dict[str, float] = {}

        def _hold_job_lock() -> None:
            async def _hold() -> None:
                conn = await _asyncpg_mod.connect(_LIVE_PG18_DSN)
                try:
                    async with conn.transaction():
                        await conn.fetchrow(
                            'SELECT job_id FROM computer_erasure_jobs WHERE tenant_id = $1 AND job_id = $2 FOR UPDATE',
                            tid, j3,
                        )
                        job_locked.set()
                        await asyncio.sleep(0.60)  # Cross claim_expires_at during real PG18 FOR UPDATE wait!
                finally:
                    await conn.close()
            asyncio.run(_hold())

        def _contending_progress() -> None:
            self.assertTrue(job_locked.wait(timeout=5.0))
            t0 = time.monotonic()
            try:
                ok = cs2.update_erasure_job_progress(
                    job_id=j3,
                    claim_owner='worker-exp',
                    claim_epoch=int(c3[0]['claim_epoch']),
                    pending_refs=[{'kind': 'workspace_legacy', 'id': 'ws-lock-exp', 'state': 'dispatched_unknown'}],
                    status='retrying',
                    now=None,
                    tenant_id=tid,
                )
                upd_out.append(ok)
            except BaseException as exc:
                upd_errs.append(exc)
            finally:
                upd_timing['elapsed'] = time.monotonic() - t0

        tj1 = threading.Thread(target=_hold_job_lock)
        tj2 = threading.Thread(target=_contending_progress)
        tj1.start()
        tj2.start()
        tj1.join(timeout=10.0)
        tj2.join(timeout=10.0)
        self.assertEqual(upd_errs, [])
        self.assertEqual(upd_out, [False])
        self.assertGreaterEqual(upd_timing.get('elapsed', 0.0), 0.35)

    def test_pg18_ha_transactional_deletion_outbox_race_and_cross_replica_ctk_eviction(self) -> None:
        from veronica.adapters.postgres_store_boundary import PostgresAgentStoreBundle
        from veronica.adapters.sandbox_state_store import PostgresSandboxStateStore

        tid = f'pg18_ha_ob_{secrets.token_hex(4)}'
        b1 = PostgresAgentStoreBundle(_LIVE_PG18_DSN, tid)
        b2 = PostgresAgentStoreBundle(_LIVE_PG18_DSN, tid)
        self.addCleanup(b1.close)
        self.addCleanup(b2.close)

        # 1) Real PG18 transactional delete_session -> outbox race via FOR UPDATE SKIP LOCKED (exactly 1 winner)!
        b1.issue_grant(
            grant_id='g-ha-1',
            tenant_id=tid,
            principal_id='alice',
            allowed_models=['gpt-4o-mini'],
            budget_token_limit=1000,
            max_tokens_per_call=256,
        )
        b1.create_session(session_id='s-ob-ha', tenant_id=tid, principal_id='alice', grant_id='g-ha-1', system_prompt='ha')
        b1.delete_session(
            session_id='s-ob-ha',
            caller_tenant_id=tid,
            caller_principal_id='alice',
            reason='ha-delete',
        )
        self.assertTrue(b2.has_session_cleanup_outbox('s-ob-ha'))

        ob_barrier = threading.Barrier(2)
        ob_claims: List[List[Dict[str, Any]]] = []
        ob_errs: List[BaseException] = []
        ob_lock = threading.Lock()

        def _race_outbox(bundle: Any, owner: str) -> None:
            try:
                ob_barrier.wait(timeout=5.0)
                rows = bundle.claim_due_cleanup_outbox(owner=owner, now=time.time() + 1.0, lease_seconds=60.0, limit=16, cross_tenant=False)
                with ob_lock:
                    ob_claims.append([r for r in rows if r.get('session_id') == 's-ob-ha'])
            except BaseException as exc:
                with ob_lock:
                    ob_errs.append(exc)

        to1 = threading.Thread(target=_race_outbox, args=(b1, 'ob-w1'))
        to2 = threading.Thread(target=_race_outbox, args=(b2, 'ob-w2'))
        to1.start()
        to2.start()
        to1.join(timeout=10.0)
        to2.join(timeout=10.0)
        self.assertEqual(ob_errs, [])
        self.assertEqual(len(ob_claims), 2)
        self.assertEqual(sorted(len(sub) for sub in ob_claims), [0, 1])
        all_ob = [r for sub in ob_claims for r in sub]
        self.assertEqual(len(all_ob), 1)
        self.assertTrue(b1.update_cleanup_outbox(
            session_id='s-ob-ha',
            status='completed',
            claim_owner=all_ob[0]['claim_owner'],
            claim_epoch=int(all_ob[0]['claim_epoch']),
        ))
        self.assertEqual(b2.claim_due_cleanup_outbox(owner='ob-w3', now=time.time() + 100.0, lease_seconds=60.0), [])

        # 2) Cross-replica real PG18 DB-first CTK evidence invalidation directly evicts stale in-memory cache!
        with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
            rt1 = MultiTenantPlatformRuntime(Path(td1), agent_postgres_dsn=_LIVE_PG18_DSN)
            rt2 = MultiTenantPlatformRuntime(Path(td2), agent_postgres_dsn=_LIVE_PG18_DSN)
            self.addCleanup(rt1.close)
            self.addCleanup(rt2.close)
            st1 = rt1._get_sandbox_state_store(create=True)
            st2 = rt2._get_sandbox_state_store(create=True)
            self.assertIsInstance(st1, PostgresSandboxStateStore)
            self.assertIsInstance(st2, PostgresSandboxStateStore)

            conn_doc = self._seed_active_pg_conn(st1, tid, 'conn-ctk-ha')
            cfg_rev = int(conn_doc['config_revision'])
            cache_key = (tid, 'conn-ctk-ha', cfg_rev)
            st1.record_ctk_evidence(
                tenant_id=tid,
                connection_id='conn-ctk-ha',
                config_version=cfg_rev,
                evidence={
                    'all_required_passed': True,
                    'guarantee_tier': 'reconcilable_exec',
                    'endpoint_fencing_proven': True,
                    'endpoint_evidence': {
                        'cleanup_auth_rejected': True,
                        'cleanup_receipt_proven': True,
                    },
                },
            )
            # Replica 1 admits connection & populates in-memory CTK evidence cache
            rt1._verify_connection_execution_admission(conn_doc)
            self.assertIn(cache_key, rt1._verified_sandbox_ctk_evidence)

            # Case 2a: Replica 2 marks connection unhealthy in shared PG18 -> Replica 1 fresh read fails closed!
            st2.record_connection_health_snapshot(
                tenant_id=tid, connection_id='conn-ctk-ha', health_status='unhealthy', health_error='probe-failed',
            )
            fresh_unhealthy = st1.get_connection(tenant_id=tid, connection_id='conn-ctk-ha')
            self.assertIsNotNone(fresh_unhealthy)
            with self.assertRaises(PermissionError):
                rt1._verify_connection_execution_admission(fresh_unhealthy)
            st2.record_connection_health_snapshot(
                tenant_id=tid, connection_id='conn-ctk-ha', health_status='healthy',
            )
            rt1._verify_connection_execution_admission(st1.get_connection(tenant_id=tid, connection_id='conn-ctk-ha'))
            self.assertIn(cache_key, rt1._verified_sandbox_ctk_evidence)

            # Case 2b: CTK evidence row deleted in shared PG18 -> Replica 1 rejects AND evicts stale cache key!
            self._run_pg_sql(
                'DELETE FROM sandbox_ctk_evidence WHERE tenant_id = $1 AND connection_id = $2',
                tid, 'conn-ctk-ha',
            )
            with self.assertRaises(PermissionError):
                rt1._verify_connection_execution_admission(st1.get_connection(tenant_id=tid, connection_id='conn-ctk-ha'))
            self.assertNotIn(cache_key, rt1._verified_sandbox_ctk_evidence)


if __name__ == '__main__':
    unittest.main()
