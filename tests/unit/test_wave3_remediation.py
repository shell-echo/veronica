"""Wave 3 remediation regression & multi-replica test suite.

Covers every Wave 3 item:
- P0-01 & P2-09 (backend): Cross-replica BP03R2 plaintext cleanup barrier (`cleanup_id`,
  `replica_incarnation_id`, `pod_uid`, `storage_instance_id`, `generation`, `rel_path`, `status`),
  atomic `is_erased()` + obligation registration in same tx & scope lock, fail-closed delete + raise
  on registration failure, `preview_share_service.py` both temp dirs registered, fencing-token
  claim/CAS distinguishing true `ENOENT` vs `storage_unavailable`, cross-replica honesty (never
  fabricating completion across replicas; audited recovery via `acknowledge_orphaned_plaintext_cleanup`),
  and true `COUNT(*)` `pending_obligations` in `erasure_status()` / `preview_service`.
- P0-02 & P1-19: Dual real Worker HTTP replicas with `worker_instance_id`, startup `/tmp` sweep,
  cleanup-before-response (`plaintext_cleaned: true`), persistent open-holder tracking
  (`preview_worker_holders`), Headless Service DNS / static peer round-robin & failover,
  `stage_id -> worker_instance_id` affinity, `open holders ∪ discovered instances` purge
  (`cleanup_unknown` on unreachable open holder, zero rolling-upgrade deadlock when no open holder),
  TLS/SNI & Host preservation with zero redirects & zero env proxy inheritance, and removal of
  `TypeError` generation-less fallback.
- P0-03, P0-06, P0-04 (full cascade): Default-enabled `PostgresSandboxStateStore` in PG mode
  (including `create=False`, fail-closed when PG backend missing), persistent `slot_grants` (atomic
  32 quota), `ctk_evidence`, `formal_admissions`, `explicit_grants`, `SharedLogicalSecretAdapter`,
  `ComputerTimelineStorePort` + `PostgresComputerTimelineStore` (6 composite-key tables + PG BYTEA
  frame blobs + `EncryptedStreamingRecordingBlobStore` HEAD/ETag/Range <=512 MiB), `SandboxRecordingPort`
  Protocol alignment (`expected_workspace_generation` + `list_workspace_recordings`), 3 decoupled
  persistent state machines (`Recording` with `UNKNOWN`, `Control` with persistent `takeover_intent`,
  `Archive`), conservative timeout reconciliation (never trusting missing-RID early return, arbitrary
  dict, or 404), conditional `upsert_lease` never resurrecting terminal rows, and full Grant
  revocation & budget-freeze cascade with persistent compensation on remote release failure.
- P0-07: Persistent `reserved -> dispatching -> committed / definitively_failed / outcome_unknown`
  write coordination unifying WOPI `LOCK/UNLOCK/REFRESH_LOCK`, `PutFile` (preserving empty-file
  unlocked `PutFile`), OOXML Patch, ONLYOFFICE callback, and `revoke`, with physical source key
  normalization and permanent WOPI `LOCK` blocking once `dispatching`/`outcome_unknown` is entered
  even after lease expiry.
- P1-02: Canonical PG preview advisory lock domains & stable total order, nested `BEGIN IMMEDIATE`
  explicitly raising, `_active_tx_slots` active-only cleanup, rolling-upgrade `dual_lock_mode`, and
  removal of global `_LEGACY_WRITE_TX_LOCK_KEYS` in default mode verified under concurrent connections.
- P1-14: Split `logical_key_destroyed` vs `physical_irreversibility_verified` + `keys.sqlite`
  `PRAGMA wal_checkpoint(TRUNCATE)` busy check.
- P1-15 (server): `client_overlay_deterrent` vs `server_rasterized` watermark contract, fail-closed
  when enforced without Pillow across all exits, and per-user cache isolation + erasure purge.
- P1-20: `PostgresUploadStore` (BYTEA chunks + `INSTALLING` owner-epoch claim preventing dual-replica
  duplicate install).
- P1-22: `PinnedEgressHttpClient` incremental `read1` SSE streaming + all 3 LLM paths
  (`complete`, `stream`, `probe_openai_compatible_provider`) enforcing `SafeEgressPolicy` with
  IMDS/DNS-rebinding/redirect/proxy blocking and loopback-host-bound port allowlist.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import socket
import struct
import tempfile
import threading
import time
import unittest
import zipfile
import zlib

from veronica.adapters.llm_provider_boundary import (
    LlmCompletionRequest,
    LlmMessage,
    LlmProviderError,
    OpenAICompatibleHttpAdapter,
    build_llm_egress_policy,
    probe_openai_compatible_provider,
)
from veronica.adapters.office_engine_boundary import (
    OfficeEngineError,
    normalize_physical_source_key,
)
from veronica.adapters.postgres_computer_store import (
    EncryptedStreamingRecordingBlobStore,
    PostgresComputerTimelineStore,
)
from veronica.adapters.postgres_upload_store import PostgresUploadStore
from veronica.adapters.preview_postgres_store import (
    PREVIEW_LOCK_DOMAIN_ORDER,
    PostgresPreviewConnection,
    acquire_preview_advisory_locks,
    preview_advisory_lock_keys,
)
from veronica.adapters.sandbox_boundary import (
    ShellEchoSandboxAdapter,
    SandboxBoundaryError,
    SandboxRecordingPort,
)
from veronica.adapters.sandbox_egress_boundary import (
    PinnedEgressHttpClient,
    SafeEgressPolicy,
    SandboxEgressError,
    SharedLogicalSecretAdapter,
)
from veronica.adapters.sandbox_state_store import (
    MAX_ACTIVE_SLOT_GRANTS_PER_SESSION,
    SandboxStateConflictError,
    SqliteSandboxStateStore,
)
from veronica.adapters.watermark_rasterizer import ServerWatermarkRasterizer
from veronica.computer_store import (
    ComputerTimelineStore,
    ComputerTimelineStorePort,
    RecordingBlobStorePort,
)
from veronica.preview_contract import (
    PreviewContractError,
    WatermarkPolicyConfig,
    build_dynamic_watermark,
)
from veronica.preview_service import (
    PreviewForbiddenError,
    PreviewPreconditionFailedError,
    PreviewService,
)
from veronica.preview_share_service import PreviewShareService
from veronica.preview_worker_service import (
    IsolatedLocalConversionWorker,
    RemotePreviewWorkerClient,
    _sweep_residual_worker_tmp_dirs,
    create_preview_worker_server,
)
from veronica.tenant_runtime import MultiTenantPlatformRuntime


def _make_minimal_png(width: int = 2, height: int = 2) -> bytes:
    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    raw = b''.join(b'\x00' + (b'\x10\x20\x30' * width) for _ in range(height))
    return b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', ihdr) + _chunk(b'IDAT', zlib.compress(raw)) + _chunk(b'IEND', b'')


def _make_minimal_pdf() -> bytes:
    return (
        b'%PDF-1.4\n'
        b'1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n'
        b'2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n'
        b'3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >> endobj\n'
        b'xref\n0 4\n0000000000 65535 f \n'
        b'trailer << /Size 4 /Root 1 0 R >>\nstartxref\n180\n%%EOF\n'
    )


def _make_minimal_xlsx() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            '[Content_Types].xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>',
        )
        zf.writestr(
            '_rels/.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'xl/workbook.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        zf.writestr(
            'xl/_rels/workbook.xml.rels',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            'xl/worksheets/sheet1.xml',
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Hello</t></is></c></row></sheetData></worksheet>',
        )
    return buf.getvalue()


class _FakePgTx:
    def __init__(self, conn: '_FakePgConn') -> None:
        self._conn = conn
        self.active = False

    async def start(self) -> None:
        self.active = True

    async def commit(self) -> None:
        self.active = False
        self._conn.locks_held.clear()

    async def rollback(self) -> None:
        self.active = False
        self._conn.locks_held.clear()

    async def __aenter__(self) -> '_FakePgTx':
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            await self.commit()
        else:
            await self.rollback()


class _FakePgConn:
    """In-memory asyncpg connection fake recording advisory locks and executing simple upload/preview queries."""

    def __init__(self, log: list, *, shared_state: dict | None = None) -> None:
        self.log = log
        self.locks_held: list = []
        self.shared_state = shared_state if shared_state is not None else {}

    def transaction(self) -> _FakePgTx:
        return _FakePgTx(self)

    async def execute(self, sql: str, *args) -> str:
        s = sql.strip()
        if 'pg_advisory_xact_lock' in s or 'pg_advisory_lock' in s:
            self.log.append((s, args))
            self.locks_held.append((s, args))
        return 'SELECT 1'

    async def fetch(self, sql: str, *args):
        s = sql.strip()
        if 'pg_advisory_xact_lock' in s or 'pg_advisory_lock' in s:
            self.log.append((s, args))
            self.locks_held.append((s, args))
        return []

    async def fetchrow(self, sql: str, *args):
        return None

    async def fetchval(self, sql: str, *args):
        return 0

    def terminate(self) -> None:
        self.locks_held.clear()


class _FakePgAcquire:
    def __init__(self, pool: '_FakePgPool') -> None:
        self._pool = pool
        self._conn: _FakePgConn | None = None

    async def __aenter__(self) -> _FakePgConn:
        self._conn = await self._pool.acquire()
        return self._conn

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._conn is not None:
            await self._pool.release(self._conn)


class _FakePgPool:
    def __init__(self) -> None:
        self.log: list = []
        self.acquired = 0
        self.released = 0

    def acquire(self):
        return _FakePgAcquireOrAwait(self)

    async def _do_acquire(self) -> _FakePgConn:
        self.acquired += 1
        return _FakePgConn(self.log)

    async def release(self, conn: _FakePgConn) -> None:
        self.released += 1

    async def close(self) -> None:
        return


class _FakePgAcquireOrAwait:
    def __init__(self, pool: _FakePgPool) -> None:
        self._pool = pool
        self._conn: _FakePgConn | None = None

    def __await__(self):
        return self._pool._do_acquire().__await__()

    async def __aenter__(self) -> _FakePgConn:
        self._conn = await self._pool._do_acquire()
        return self._conn

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._conn is not None:
            await self._pool.release(self._conn)


# ── P0-01, P2-09 (backend), P1-14 ────────────────────────────────────────────


class TestP001P209P114PlaintextBarrierAndErasureEvidence(unittest.TestCase):
    def test_cross_replica_plaintext_barrier_honest_pending_and_audited_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            svc_a = PreviewService(
                root,
                replica_incarnation_id='rep_A',
                pod_uid='pod-a-uid',
                storage_instance_id='local:node-A',
            )
            try:
                scope_id = 'session:sess-p001'
                gen = svc_a.keys.current_generation('t1', scope_id)
                tmp_dir = Path(tempfile.mkdtemp(prefix='veronica_p001_test_'))
                (tmp_dir / 'secret.txt').write_text('sensitive-plaintext', encoding='utf-8')
                try:
                    cid = svc_a._register_plaintext_obligation_atomic(
                        tenant_id='t1',
                        scope_id=scope_id,
                        generation=gen,
                        path=tmp_dir,
                    )
                    # Verify full P0-01 metadata columns persisted
                    row = svc_a._db.execute(
                        'SELECT * FROM pending_plaintext_cleanup WHERE cleanup_id = ?',
                        (cid,),
                    ).fetchone()
                    self.assertIsNotNone(row)
                    self.assertEqual(row['replica_incarnation_id'], 'rep_A')
                    self.assertEqual(row['pod_uid'], 'pod-a-uid')
                    self.assertEqual(row['storage_instance_id'], 'local:node-A')
                    self.assertEqual(int(row['generation']), gen)
                    self.assertEqual(row['status'], 'active')
                    self.assertTrue(bool(row['rel_path']))

                    # Replica B shares DB but has a DIFFERENT storage_instance_id ('local:node-B').
                    # Even if Replica B cannot see tmp_dir on its own filesystem, it MUST NOT fabricate completion!
                    svc_b = PreviewService(
                        root,
                        replica_incarnation_id='rep_B',
                        pod_uid='pod-b-uid',
                        storage_instance_id='local:node-B',
                        defer_startup_replay=True,
                    )
                    try:
                        st_b = svc_b.erase_session_previews_internal(
                            tenant_id='t1',
                            session_id='sess-p001',
                            reason='test-cross-replica-erase',
                        )
                        self.assertFalse(st_b['verified_erased'])
                        self.assertTrue(st_b['cleanup_pending'])
                        self.assertGreaterEqual(st_b['pending_obligations'], 1)
                        # P1-14: Logical key IS destroyed even while physical cleanup is pending
                        self.assertTrue(st_b['logical_key_destroyed'])
                        self.assertFalse(st_b['physical_irreversibility_verified'])
                        self.assertEqual(st_b['deletion_completion_decision'], 'incomplete')

                        # Plaintext dir on Replica A is still untouched (Replica B never falsely marked it cleaned)
                        ob_row = svc_b._db.execute(
                            'SELECT status, last_error FROM pending_plaintext_cleanup WHERE cleanup_id = ?',
                            (cid,),
                        ).fetchone()
                        self.assertEqual(ob_row['status'], 'cleanup_pending')
                        self.assertEqual(ob_row['last_error'], 'foreign-replica-storage-unverified')

                        # Explicit audited recovery transitions obligation to audited_recovered and allows completion
                        rec = svc_b.acknowledge_orphaned_plaintext_cleanup(
                            tenant_id='t1',
                            scope_id=scope_id,
                            cleanup_id=cid,
                            actor_principal_id='admin@t1',
                            reason='pod-a-terminated-and-disk-wiped',
                        )
                        self.assertTrue(rec['ok'])
                        self.assertTrue(rec['erasure_status']['verified_erased'])
                        self.assertEqual(rec['erasure_status']['pending_obligations'], 0)
                        # P1-14: Even when verified_erased=True, physical_irreversibility_verified stays honest False
                        # unless externally attested, and SQLite WAL checkpoint was executed with busy == 0
                        self.assertTrue(rec['erasure_status']['logical_key_destroyed'])
                        self.assertFalse(rec['erasure_status']['physical_irreversibility_verified'])
                        self.assertTrue(rec['erasure_status']['key_wal_checkpoint']['attempted'])
                        self.assertEqual(rec['erasure_status']['key_wal_checkpoint']['busy'], 0)
                    finally:
                        svc_b.close()
                finally:
                    if tmp_dir.exists():
                        import shutil
                        shutil.rmtree(tmp_dir, ignore_errors=True)
            finally:
                svc_a.close()

    def test_p001_atomic_erasure_fence_fail_closed_and_storage_unavailable_vs_enoent(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            svc = PreviewService(Path(td), storage_instance_id='local:same-node')
            try:
                scope_id = 'session:sess-erased-fence'
                gen = svc.keys.current_generation('t1', scope_id)
                svc.erase_session_previews_internal(tenant_id='t1', session_id='sess-erased-fence')

                # Registering temp dir on erased scope MUST fail closed AND immediately delete temp dir
                d1 = Path(tempfile.mkdtemp(prefix='veronica_erased_fence_'))
                self.assertTrue(d1.exists())
                with self.assertRaises(PreviewForbiddenError):
                    svc._register_plaintext_obligation_atomic(
                        tenant_id='t1', scope_id=scope_id, generation=gen, path=d1
                    )
                self.assertFalse(d1.exists())

                # Storage unavailable (parent mount missing) MUST NOT be mistaken for true ENOENT!
                scope2 = 'session:sess-storage-unavail'
                gen2 = svc.keys.current_generation('t1', scope2)
                missing_mount = Path(td) / 'unmounted_vol' / 'work_dir'
                cid = svc._register_plaintext_obligation_atomic(
                    tenant_id='t1', scope_id=scope2, generation=gen2, path=missing_mount
                )
                ok_clean, err = svc._claim_and_verify_local_plaintext_removal(
                    cleanup_id=cid,
                    tenant_id='t1',
                    scope_id=scope2,
                    path=missing_mount,
                    storage_instance_id='local:same-node',
                )
                self.assertFalse(ok_clean)
                self.assertTrue(err.startswith('storage-unavailable:'), err)
                row = svc._db.execute(
                    'SELECT status, fencing_token FROM pending_plaintext_cleanup WHERE cleanup_id = ?',
                    (cid,),
                ).fetchone()
                self.assertEqual(row['status'], 'storage_unavailable')
                self.assertEqual(int(row['fencing_token']), 1)

                # Once parent mount is accessible and target is genuinely ENOENT -> transitions to cleaned!
                missing_mount.parent.mkdir(parents=True, exist_ok=True)
                ok_clean2, err2 = svc._claim_and_verify_local_plaintext_removal(
                    cleanup_id=cid,
                    tenant_id='t1',
                    scope_id=scope2,
                    path=missing_mount,
                    storage_instance_id='local:same-node',
                )
                self.assertTrue(ok_clean2, err2)
                row2 = svc._db.execute(
                    'SELECT status, fencing_token FROM pending_plaintext_cleanup WHERE cleanup_id = ?',
                    (cid,),
                ).fetchone()
                self.assertEqual(row2['status'], 'cleaned')
                self.assertEqual(int(row2['fencing_token']), 2)
            finally:
                svc.close()

    def test_p209_true_count_pending_obligations_beyond_limit_20(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            svc = PreviewService(Path(td))
            try:
                scope_id = 'session:sess-many-obs'
                now = time.time()
                # Insert 25 pending obligations (> LIMIT 20)
                with svc.keys._lock:
                    with svc.keys._conn:
                        svc.keys._conn.execute(
                            """
                            INSERT INTO session_generations
                                (tenant_id, scope_id, current_generation, erasure_state, erased_below_generation, last_reason, updated_at)
                            VALUES ('t1', ?, 2, 'cleanup_pending', 1, 'test', ?)
                            ON CONFLICT(tenant_id, scope_id) DO UPDATE SET erasure_state = 'cleanup_pending', erased_below_generation = 1
                            """,
                            (scope_id, now),
                        )
                        for idx in range(25):
                            svc.keys._conn.execute(
                                """
                                INSERT INTO erasure_obligations
                                    (obligation_id, tenant_id, scope_id, erased_generation, state, attempts, last_error, reason, created_at, updated_at)
                                VALUES (?, 't1', ?, 1, 'cleanup_pending', 1, 'err', 'test', ?, ?)
                                """,
                                (f'erob_many_{idx:02d}', scope_id, now + idx, now + idx),
                            )
                st = svc.keys.erasure_status('t1', scope_id)
                self.assertEqual(st['pending_obligations'], 25)
                self.assertEqual(len(st['obligations']), 20)
                self.assertTrue(st['cleanup_pending'])
                self.assertFalse(st['verified_erased'])
            finally:
                svc.close()


# ── P0-02 & P1-19: Remote Worker Open-Holder Tracking & Multi-Replica Routing ─


class TestP002P119RemoteWorkerMultiReplicaAndHolders(unittest.TestCase):
    def test_dual_worker_round_robin_stage_affinity_cleanup_before_response_and_purge(self) -> None:
        secret = 'wave3-worker-secret-0123456789abcdef'
        srv1 = create_preview_worker_server(
            host='127.0.0.1', port=0, shared_secret=secret,
            worker=IsolatedLocalConversionWorker(force_minimal=True),
            worker_instance_id='wrk_replica_1',
            sweep_tmp_on_startup=False,
        )
        srv2 = create_preview_worker_server(
            host='127.0.0.1', port=0, shared_secret=secret,
            worker=IsolatedLocalConversionWorker(force_minimal=True),
            worker_instance_id='wrk_replica_2',
            sweep_tmp_on_startup=False,
        )
        t1 = threading.Thread(target=srv1.serve_forever, daemon=True)
        t2 = threading.Thread(target=srv2.serve_forever, daemon=True)
        t1.start()
        t2.start()
        ep1 = f'http://127.0.0.1:{srv1.server_address[1]}'
        ep2 = f'http://127.0.0.1:{srv2.server_address[1]}'
        try:
            with tempfile.TemporaryDirectory() as td:
                client = RemotePreviewWorkerClient(
                    base_url=ep1,
                    shared_secret=secret,
                    peers=[ep1, ep2],
                )
                svc = PreviewService(Path(td), conversion_worker=client)
                try:
                    # 1. Round-robin distributes across both workers AND advances holders to worker_cleaned
                    seen_wids = set()
                    xlsx = _make_minimal_xlsx()
                    for i in range(4):
                        res = client.probe_and_convert(
                            tenant_id='t1',
                            session_id='sess-rr',
                            job_id=f'job_rr_{i}',
                            attempt=1,
                            source_version='v1',
                            policy_version=1,
                            filename='doc.xlsx',
                            data=xlsx,
                            detected_format='xlsx',
                            max_pages=10,
                            session_generation=1,
                        )
                        self.assertTrue(res['ok'])
                        self.assertTrue(res.get('plaintext_cleaned'))
                        seen_wids.add(res['worker_instance_id'])
                    self.assertEqual(seen_wids, {'wrk_replica_1', 'wrk_replica_2'})

                    # Verify all 4 holders advanced to worker_cleaned (zero open holders!)
                    open_h = svc._worker_holder_store.list_open_holders(
                        tenant_id='t1', scope_id='session:sess-rr', erased_generation=1
                    )
                    self.assertEqual(open_h, [])

                    # 2. Stage a PDF on one replica -> open holder persisted with state='staged'
                    pdf_bytes = _make_minimal_pdf()
                    pdf_path = Path(td) / 'sample.pdf'
                    pdf_path.write_bytes(pdf_bytes)
                    pdf_sha = hashlib.sha256(pdf_bytes).hexdigest()
                    stg = client.stage_pdf_stream(
                        tenant_id='t1',
                        scope_id='session:sess-stg',
                        job_id='job_stg_1',
                        attempt=1,
                        policy_version=1,
                        input_sha256=pdf_sha,
                        file_path=pdf_path,
                        session_generation=1,
                    )
                    self.assertIn(stg['worker_instance_id'], ('wrk_replica_1', 'wrk_replica_2'))
                    open_stg = svc._worker_holder_store.list_open_holders(
                        tenant_id='t1', scope_id='session:sess-stg', erased_generation=1
                    )
                    self.assertEqual(len(open_stg), 1)
                    self.assertEqual(open_stg[0]['state'], 'staged')

                    # 3. Unreachable open holder MUST keep purge in cleanup_unknown (fail-closed!)
                    svc._worker_holder_store.record_open_holder(
                        worker_instance_id='wrk_dead_pod_999',
                        worker_endpoint='http://127.0.0.1:1',
                        job_id='job_dead',
                        attempt=1,
                        tenant_id='t1',
                        scope_hash=hashlib.sha256(b'session:sess-dead').hexdigest()[:24],
                        scope_id='session:sess-dead',
                        generation=1,
                        state='unconfirmed',
                    )
                    st_dead = svc.erase_session_previews_internal(tenant_id='t1', session_id='sess-dead')
                    self.assertFalse(st_dead['verified_erased'])
                    self.assertTrue(st_dead['cleanup_pending'])

                    # 4. Normal purge on sess-stg cleans both replicas & advances staged holder to worker_cleaned!
                    st_stg = svc.erase_session_previews_internal(tenant_id='t1', session_id='sess-stg')
                    self.assertTrue(st_stg['verified_erased'])
                    self.assertEqual(
                        svc._worker_holder_store.list_open_holders(
                            tenant_id='t1', scope_id='session:sess-stg', erased_generation=1
                        ),
                        [],
                    )

                    # 5. Failover when srv1 shuts down: requests route cleanly to srv2!
                    srv1.shutdown()
                    srv1.server_close()
                    res_failover = client.probe_and_convert(
                        tenant_id='t1',
                        session_id='sess-failover',
                        job_id='job_fo_1',
                        attempt=1,
                        source_version='v1',
                        policy_version=1,
                        filename='doc.xlsx',
                        data=xlsx,
                        detected_format='xlsx',
                        max_pages=10,
                        session_generation=1,
                    )
                    self.assertTrue(res_failover['ok'])
                    self.assertEqual(res_failover['worker_instance_id'], 'wrk_replica_2')
                finally:
                    svc.close()
        finally:
            try:
                srv1.shutdown()
                srv1.server_close()
            except Exception:
                pass
            srv2.shutdown()
            srv2.server_close()

    def test_worker_startup_tmp_sweep_and_no_typeerror_generationless_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as fake_tmp:
            stale1 = Path(fake_tmp) / 'veronica_wbin_stale1'
            stale1.mkdir()
            (stale1 / 'plain.pdf').write_bytes(b'secret')
            keep = Path(fake_tmp) / 'unrelated_dir'
            keep.mkdir()
            swept = _sweep_residual_worker_tmp_dirs(tmp_root=Path(fake_tmp))
            self.assertEqual(swept, 1)
            self.assertFalse(stale1.exists())
            self.assertTrue(keep.exists())

        # Verify TypeError generation-less fallback was removed
        class _LegacyNoGenWorker:
            capability_mode = 'legacy'
            def purge_scope(self, *, tenant_id: str, scope_id: str) -> bool:
                return True

        with tempfile.TemporaryDirectory() as td:
            svc = PreviewService(Path(td), conversion_worker=_LegacyNoGenWorker())
            try:
                st = svc.erase_session_previews_internal(tenant_id='t1', session_id='sess-no-fallback')
                # Must fail closed (TypeError propagated into cleanup_pending, NOT swallowed!)
                self.assertFalse(st['verified_erased'])
                self.assertTrue(st['cleanup_pending'])
            finally:
                svc.close()


# ── P0-07: Persistent WOPI & OOXML Cross-Replica Write Coordination ──────────


class TestP007PersistentWopiAndOoxmlCoordination(unittest.TestCase):
    def test_physical_key_normalization_and_dispatching_outcome_unknown_blocks_lock_past_lease_expiry(self) -> None:
        self.assertEqual(
            normalize_physical_source_key('sandbox_file:s1:/a//b/./doc.xlsx'),
            'sandbox_file:s1:/a/b/doc.xlsx',
        )
        self.assertEqual(
            normalize_physical_source_key('obj:c1:bkt:dir//file.xlsx?v=1#frag'),
            'obj:c1:bkt:dir/file.xlsx',
        )

        with tempfile.TemporaryDirectory() as td:
            svc = PreviewService(Path(td))
            try:
                mgr = svc.office_sessions
                # Reserve a write coord with a very short 1s lease, transition to `dispatching`
                cid, _ = mgr.reserve_source_write(
                    tenant_id='t1',
                    source_key='sandbox_file:s1:/a//doc.xlsx',
                    scope_id='session:s1',
                    writer_kind='ooxml_patch',
                    owner_id='u1',
                    lease_seconds=1.0,
                )
                mgr.mark_source_write_dispatching(
                    tenant_id='t1',
                    source_key='sandbox_file:s1:/a/doc.xlsx',
                    coord_id=cid,
                )
                # Force lease_until into the past to simulate a 35s+ slow storage write
                with mgr._lock:
                    with mgr._db:
                        mgr._db.execute(
                            'UPDATE preview_source_write_coords SET lease_until = ? WHERE coord_id = ?',
                            (time.time() - 60.0, cid),
                        )

                # Even past lease_until, conflicting reservation MUST fail with 409!
                with self.assertRaises(OfficeEngineError) as cm:
                    mgr.reserve_source_write(
                        tenant_id='t1',
                        source_key='sandbox_file:s1:/a/doc.xlsx',
                        scope_id='session:s1',
                        writer_kind='wopi_put',
                        owner_id='sess_wopi',
                        allow_unlocked_empty=True,
                    )
                self.assertEqual(cm.exception.status_code, 409)
                self.assertIn('dispatching', cm.exception.code)

                # `revoke_for_scope` MUST NOT clear `dispatching` or `outcome_unknown`!
                mgr.revoke_for_scope('t1', 'session:s1')
                self.assertTrue(mgr.has_active_write_lock('t1', 'sandbox_file:s1:/a/doc.xlsx'))

                # Transition to outcome_unknown -> STILL blocks until explicit admin reconciliation!
                mgr.finalize_source_write(
                    tenant_id='t1',
                    source_key='sandbox_file:s1:/a/doc.xlsx',
                    coord_id=cid,
                    state='outcome_unknown',
                    last_error='storage-timeout',
                )
                self.assertTrue(mgr.has_active_write_lock('t1', 'sandbox_file:s1:/a/doc.xlsx'))

                # Explicit audited reconciliation unblocks cleanly
                rec = mgr.reconcile_source_write_coord(
                    tenant_id='t1',
                    coord_id=cid,
                    resolution='mark_definitively_failed',
                    actor_principal_id='admin@t1',
                    reason='verified-object-etag-unchanged',
                )
                self.assertEqual(rec['state'], 'definitively_failed')
                self.assertFalse(mgr.has_active_write_lock('t1', 'sandbox_file:s1:/a/doc.xlsx'))

                # Empty-file unlocked PutFile reservation succeeds cleanly when no lock/coord blocks!
                cid_empty, _ = mgr.reserve_source_write(
                    tenant_id='t1',
                    source_key='sandbox_file:s1:/a/doc.xlsx',
                    scope_id='session:s1',
                    writer_kind='wopi_put',
                    owner_id='sess_wopi',
                    lock_id='',
                    allow_unlocked_empty=True,
                )
                self.assertTrue(cid_empty.startswith('swcrd_'))
                mgr.finalize_source_write(
                    tenant_id='t1',
                    source_key='sandbox_file:s1:/a/doc.xlsx',
                    coord_id=cid_empty,
                    state='committed',
                    target_version_token='v2',
                )
            finally:
                svc.close()


# ── P1-02: PG Preview Advisory Lock Domains, Nested BEGIN IMMEDIATE, Dual-Lock ─


class TestP102PostgresPreviewLockDomains(unittest.TestCase):
    def test_stable_total_order_nested_begin_immediate_raises_and_dual_lock_mode(self) -> None:
        pool = _FakePgPool()

        async def _factory(dsn, **kwargs):
            return pool

        conn = PostgresPreviewConnection(
            'postgresql://u:p@127.0.0.1:5432/veronica',
            pool_factory=_factory,
            dual_lock_mode=False,
        )
        try:
            # 1. Default mode (`dual_lock_mode=False`) MUST NOT acquire legacy global write lock on BEGIN IMMEDIATE!
            pool.log.clear()
            conn.execute('BEGIN IMMEDIATE')
            self.assertEqual(len(conn._active_tx_slots), 1)
            self.assertEqual(pool.log, [])

            # 2. Nested BEGIN IMMEDIATE MUST raise explicitly instead of silently skipping locks!
            with self.assertRaisesRegex(RuntimeError, 'preview-postgres-nested-begin-immediate-forbidden'):
                conn.execute('BEGIN IMMEDIATE')

            # 3. Canonical lock ordering: passing domains out of order always acquires in ascending `(rank, k1, k2)`!
            acquired = acquire_preview_advisory_locks(
                conn,
                [
                    ('policy', ('t1', 'default')),
                    ('share', ('t1', 'sh1')),
                    ('scope', ('t1', 'session:s1')),
                    ('source', ('t1', 'session:s1', 'k1')),
                    ('scope', ('t1', 'session:s1')),  # duplicate deduplicated
                ],
                is_pg=True,
            )
            ranks = [r for r, _, _ in acquired]
            self.assertEqual(ranks, sorted(ranks))
            self.assertEqual(
                ranks,
                [
                    PREVIEW_LOCK_DOMAIN_ORDER['scope'],
                    PREVIEW_LOCK_DOMAIN_ORDER['source'],
                    PREVIEW_LOCK_DOMAIN_ORDER['share'],
                    PREVIEW_LOCK_DOMAIN_ORDER['policy'],
                ],
            )
            conn.commit()
            # `_active_tx_slots` MUST be empty once tx commits!
            self.assertEqual(len(conn._active_tx_slots), 0)
        finally:
            conn.close()

        # 4. Rolling-upgrade `dual_lock_mode=True` holds legacy global lock + legacy scope locks + canonical v2
        pool_dual = _FakePgPool()

        async def _factory_dual(dsn, **kwargs):
            return pool_dual

        conn_dual = PostgresPreviewConnection(
            'postgresql://u:p@127.0.0.1:5432/veronica',
            pool_factory=_factory_dual,
            dual_lock_mode=True,
        )
        try:
            pool_dual.log.clear()
            conn_dual.execute('BEGIN IMMEDIATE')
            self.assertEqual(len(pool_dual.log), 1)  # legacy global write lock acquired first
            acquire_preview_advisory_locks(conn_dual, [('scope', ('t1', 'session:s1'))], is_pg=True)
            # Legacy hashtextextended + legacy sha256 pair + canonical v2 lock = 3 more calls
            self.assertEqual(len(pool_dual.log), 4)
            self.assertIn('hashtextextended', pool_dual.log[1][0])
            conn_dual.rollback()
            self.assertEqual(len(conn_dual._active_tx_slots), 0)
        finally:
            conn_dual.close()


# ── P0-03, P0-06, P0-04: Sandbox/Computer/Recording/Grant State Machines ─────


class TestP003P006P004SandboxComputerRecordingAndGrantCascade(unittest.TestCase):
    def test_pg_mode_fail_closed_when_shared_backends_missing_and_slot_grant_32_quota(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            # PG DSN configured without asyncpg -> _get_sandbox_state_store(create=False) MUST fail closed (NOT SQLite!)
            rt = MultiTenantPlatformRuntime(
                Path(td),
                agent_postgres_dsn='postgresql://u:p@127.0.0.1:5432/veronica',
            )
            try:
                with self.assertRaisesRegex(PermissionError, 'shared-sandbox-state-store-unavailable'):
                    rt._get_sandbox_state_store(create=False)
                with self.assertRaisesRegex(PermissionError, 'shared-computer-store-unavailable'):
                    rt._get_computer_store('t1')
                with self.assertRaisesRegex(PermissionError, 'shared-upload-store-unavailable'):
                    rt._get_upload_store(create=True)
            finally:
                rt.close()

            # Atomic 32-slot-grant quota + persistent CTK / formal admission / explicit grants / compensations
            st = SqliteSandboxStateStore(Path(td) / 'sbx.sqlite')
            try:
                for i in range(MAX_ACTIVE_SLOT_GRANTS_PER_SESSION):
                    st.register_slot_grant(
                        tenant_id='t1',
                        session_id='s1',
                        grant_id=f'sg_{i:02d}',
                        agent_grant_id='ag_1',
                        slot='coding',
                    )
                with self.assertRaises(SandboxStateConflictError) as cm:
                    st.register_slot_grant(
                        tenant_id='t1',
                        session_id='s1',
                        grant_id='sg_overflow',
                        agent_grant_id='ag_1',
                        slot='coding',
                    )
                self.assertEqual(cm.exception.code, 'sandbox-slot-grant-quota-exceeded')

                st.record_ctk_evidence(
                    tenant_id='t1', connection_id='c1', config_version=1,
                    evidence={'endpoint_fencing_proven': True},
                )
                self.assertTrue(st.get_ctk_evidence(tenant_id='t1', connection_id='c1', config_version=1)['endpoint_fencing_proven'])
                st.record_formal_admission(
                    tenant_id='t1', connection_id='c1', config_version=1,
                    admission={'approved_by': 'admin'}, admitted_by='admin',
                )
                self.assertEqual(st.get_formal_admission(tenant_id='t1', connection_id='c1', config_version=1)['approved_by'], 'admin')
                st.record_explicit_grant(
                    tenant_id='t1', connection_id='c1', config_version=1, granted_by='tenant-admin', reason='approved'
                )
                self.assertIsNotNone(st.get_explicit_grant(tenant_id='t1', connection_id='c1', config_version=1))

                # Revoking by agent_grant_id revokes all 32 slot grants & blocks resurrection
                revoked = st.revoke_slot_grants_for_agent_grant(tenant_id='t1', agent_grant_id='ag_1')
                self.assertEqual(len(revoked), MAX_ACTIVE_SLOT_GRANTS_PER_SESSION)
                with self.assertRaises(SandboxStateConflictError):
                    st.register_slot_grant(tenant_id='t1', session_id='s1', grant_id='sg_00', agent_grant_id='ag_1')
            finally:
                st.close()

    def test_shared_logical_secret_adapter_and_encrypted_streaming_recording_blob_store(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sec_file = Path(td) / 'secrets.json'
            sec_file.write_text(
                json.dumps({
                    'sbx-prod-key': {
                        'tenant_id': 't1',
                        'service_identity': 'sandbox-svc',
                        'purpose': 'sandbox_api',
                        'auth_mode': 'bearer',
                        'secret_value': 'super-shared-secret',
                        'allowed_endpoints': ['https://sbx.internal:8443'],
                    }
                }),
                encoding='utf-8',
            )
            adapter = SharedLogicalSecretAdapter(secrets_file=str(sec_file))
            self.assertTrue(adapter.is_shared)
            val = adapter.resolve_secret(
                'sbx-prod-key',
                tenant_id='t1',
                service_identity='sandbox-svc',
                purpose='sandbox_api',
                auth_mode='bearer',
                target_endpoint='https://sbx.internal:8443/v1/exec',
            )
            self.assertEqual(val, 'super-shared-secret')
            with self.assertRaises(PermissionError):
                adapter.resolve_secret(
                    'sbx-prod-key',
                    tenant_id='t1',
                    service_identity='sandbox-svc',
                    purpose='sandbox_api',
                    auth_mode='bearer',
                    target_endpoint='https://evil.internal:8443/v1/exec',
                )

            # EncryptedStreamingRecordingBlobStore: WebM magic + HEAD/ETag/Range + deletion
            blob_store = EncryptedStreamingRecordingBlobStore(Path(td) / 'rec_blobs')
            self.assertIsInstance(blob_store, RecordingBlobStorePort)
            webm = b'\x1a\x45\xdf\xa3' + (b'WEBM_PAYLOAD_0123456789' * 200)
            put_meta = blob_store.put_recording_stream(
                tenant_id='t1',
                session_id='s1',
                recording_id='rec_1',
                chunks=iter([webm[:100], webm[100:500], webm[500:]]),
            )
            head = blob_store.head_recording(
                tenant_id='t1', session_id='s1', recording_id='rec_1',
                storage_object_key=put_meta['storage_object_key'],
            )
            self.assertIsNotNone(head)
            self.assertEqual(head['size_bytes'], len(webm))
            self.assertEqual(head['etag'], put_meta['etag'])
            sliced = b''.join(
                blob_store.open_recording_range(
                    tenant_id='t1', session_id='s1', recording_id='rec_1',
                    storage_object_key=put_meta['storage_object_key'],
                    start=10, end=109,
                )
            )
            self.assertEqual(sliced, webm[10:110])
            # Non-WebM magic fails closed
            with self.assertRaisesRegex(ValueError, 'recording-invalid-webm-magic'):
                blob_store.put_recording_stream(
                    tenant_id='t1', session_id='s1', recording_id='rec_bad',
                    chunks=iter([b'NOT_WEBM_DATA']),
                )
            self.assertTrue(
                blob_store.delete_recording_blob(
                    tenant_id='t1', session_id='s1', recording_id='rec_1',
                    storage_object_key=put_meta['storage_object_key'],
                )
            )
            self.assertIsNone(
                blob_store.head_recording(
                    tenant_id='t1', session_id='s1', recording_id='rec_1',
                    storage_object_key=put_meta['storage_object_key'],
                )
            )

    def test_computer_store_terminal_lease_never_resurrects_and_conservative_recording_reconciliation(self) -> None:
        self.assertTrue(isinstance(ShellEchoSandboxAdapter('http://127.0.0.1:8081'), SandboxRecordingPort))
        with tempfile.TemporaryDirectory() as td:
            cstore = ComputerTimelineStore(Path(td) / 'comp', 't1')
            self.assertIsInstance(cstore, ComputerTimelineStorePort)
            try:
                # 1. Terminal lease row MUST NEVER be resurrected by UPSERT (P0-04)
                cstore.upsert_lease(
                    lease_id='cl_1', session_id='s1', principal_id='u1', workspace_id='ws1',
                    lease_kind='control_lease', slot='desktop', access_mode='control',
                    expires_at=time.time() + 60.0, agent_grant_id='ag_1',
                )
                revoked = cstore.revoke_leases_for_agent_grant('ag_1')
                self.assertEqual(len(revoked), 1)
                self.assertEqual(cstore.get_session_auth_generation('s1'), 2)
                with self.assertRaisesRegex(PermissionError, 'computer-lease-terminal-cannot-resurrect'):
                    cstore.upsert_lease(
                        lease_id='cl_1', session_id='s1', principal_id='u1', workspace_id='ws1',
                        lease_kind='control_lease', slot='desktop', access_mode='control',
                        expires_at=time.time() + 120.0, agent_grant_id='ag_1',
                    )
                # Stale auth_generation on a NEW lease MUST also be rejected!
                with self.assertRaisesRegex(PermissionError, 'computer-lease-stale-auth-generation'):
                    cstore.upsert_lease(
                        lease_id='cl_2', session_id='s1', principal_id='u1', workspace_id='ws1',
                        lease_kind='control_lease', slot='desktop', access_mode='control',
                        expires_at=time.time() + 120.0, agent_grant_id='ag_1', auth_generation=1,
                    )

                # 2. Takeover intent blocks new recordings across replicas
                cstore.set_takeover_intent('s2', principal_id='human1', workspace_id='ws2', active=True)
                ok_start, _, _ = cstore.begin_recording_operation(
                    session_id='s2', principal_id='u1', workspace_id='ws2',
                    op_id='op1', idempotency_key='idem1',
                )
                self.assertFalse(ok_start)
                cstore.set_takeover_intent('s2', principal_id='human1', workspace_id='ws2', active=False)

                # 3. Missing-RID UNKNOWN recording blocks takeover when list_workspace_recordings does not prove non-creation
                ok_start2, _, _ = cstore.begin_recording_operation(
                    session_id='s2', principal_id='u1', workspace_id='ws2',
                    op_id='op2', idempotency_key='idem2',
                )
                self.assertTrue(ok_start2)
                cstore.mark_recording_unknown(session_id='s2', op_id='op2', reason='start-timeout')

                class _FakeProvider:
                    def provider_name(self) -> str:
                        return 'fake'
                    def is_configured(self) -> bool:
                        return True
                    def health(self) -> dict:
                        return {'configured': True, 'reachable': True}
                    def list_capabilities(self) -> list:
                        return []
                    def create_workspace(self, *a, **kw):
                        return {}
                    def inspect_workspace(self, *a, **kw):
                        return {}
                    def ensure_capability(self, *a, **kw):
                        return {}
                    def detach_capability(self, *a, **kw):
                        return {}
                    def exec_in_workspace(self, *a, **kw):
                        return {}
                    def execute_workspace_python(self, *a, **kw):
                        return {}
                    def list_workspace_files(self, *a, **kw):
                        return {}
                    def read_workspace_file(self, *a, **kw):
                        return {}
                    def write_workspace_file(self, *a, **kw):
                        return {}
                    def issue_slot_grant(self, *a, **kw):
                        return {}
                    def revoke_grant(self, *a, **kw):
                        raise RuntimeError('remote-unreachable')
                    def destroy_workspace(self, *a, **kw):
                        return {}
                    def list_workspace_recordings(self, workspace_id: str, *, limit: int = 50, cursor: str = ''):
                        # Returns empty list WITHOUT idempotency_key_echoed=True -> cannot prove non-creation!
                        return {'recordings': []}
                    def finalize_recording(self, rid: str):
                        return {'ok': True}
                    def get_recording(self, rid: str):
                        raise SandboxBoundaryError(404, 'not-found')

                rt = MultiTenantPlatformRuntime(
                    Path(td) / 'rt',
                    sandbox_provider=_FakeProvider(),
                    computer_store_factory=lambda _tid: cstore,
                )
                try:
                    # Missing-RID UNKNOWN MUST block takeover (never trust empty listing without echo proof!)
                    with self.assertRaisesRegex(PermissionError, 'computer-recording-unknown-blocks-takeover'):
                        rt._stop_recording_for_control_takeover('t1', 's2', principal_id='human1')

                    # Known-RID getting HTTP 404 on get_recording MUST ALSO stay UNKNOWN and block takeover!
                    cstore.adopt_unknown_recording_id(session_id='s2', op_id='op2', recording_id='rec_known_404', new_state='unknown')
                    with self.assertRaisesRegex(PermissionError, 'computer-recording-unknown-blocks-takeover'):
                        rt._stop_recording_for_control_takeover('t1', 's2', principal_id='human1')

                    # Grant cascade compensation when remote release fails!
                    sbx_st = rt._get_sandbox_state_store(create=True)
                    sbx_st.register_slot_grant(tenant_id='t1', session_id='s3', grant_id='sg_remote_fail', agent_grant_id='ag_fail')
                    cascade = rt._cascade_revoke_agent_grant_resources('t1', 'ag_fail', reason='grant-revoked')
                    self.assertEqual(cascade['revoked_slot_grants'], 1)
                    self.assertGreaterEqual(cascade['compensations'], 1)
                    comps = sbx_st.list_grant_compensations(tenant_id='t1')
                    self.assertEqual(len(comps), 1)
                    self.assertEqual(comps[0]['target_id'], 'sg_remote_fail')
                finally:
                    rt.close()
            finally:
                cstore.close()


# ── P1-15 (server): Server-Side Watermark Rasterization ──────────────────────


class TestP115ServerSideWatermarkRasterization(unittest.TestCase):
    def test_contract_modes_fail_closed_without_pillow_and_per_user_cache_isolation(self) -> None:
        cfg_default = WatermarkPolicyConfig.from_payload({'enabled': True, 'apply_to_workspace': True})
        self.assertEqual(cfg_default.mode, 'client_overlay_deterrent')
        cfg_srv = WatermarkPolicyConfig.from_payload({
            'enabled': True, 'apply_to_workspace': True, 'enforced': True, 'mode': 'server_rasterized'
        })
        self.assertEqual(cfg_srv.mode, 'server_rasterized')
        wm = build_dynamic_watermark(cfg_srv, surface='workspace', tenant_id='t1', viewer_principal_id='alice')
        self.assertEqual(wm['mode'], 'server_rasterized')
        with self.assertRaises(PreviewContractError):
            WatermarkPolicyConfig.from_payload({'mode': 'invalid_mode'})

        # 1. Fail-closed when `server_rasterized` + `enforced=True` and Pillow is missing
        png_bytes = _make_minimal_png()
        with tempfile.TemporaryDirectory() as td:
            # Force missing Pillow rasterizer
            def _fail_missing(_b, _m, _w):
                from veronica.adapters.watermark_rasterizer import WatermarkRasterizerError
                raise WatermarkRasterizerError('watermark-rasterizer-dependency-missing', 'pillow-not-installed')

            svc_fail = PreviewService(
                Path(td) / 'fail',
                watermark_rasterizer=ServerWatermarkRasterizer(rasterizer_fn=_fail_missing),
                sandbox_resolver=lambda **kw: {'raw_bytes': png_bytes, 'filename': 'photo.png', 'version_token': 'v1', 'mime_type': 'image/png'},
            )
            try:
                svc_fail.governance.upsert_policy(
                    tenant_id='t1',
                    app_id=None,
                    expected_version=0,
                    policy_payload={
                        'watermark': {
                            'enabled': True,
                            'apply_to_workspace': True,
                            'enforced': True,
                            'mode': 'server_rasterized',
                        }
                    },
                    actor_principal_id='admin',
                )
                desc = svc_fail.resolve_preview(
                    tenant_id='t1',
                    principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/photo.png'},
                )
                with self.assertRaisesRegex(PreviewForbiddenError, 'preview-server-watermark-unavailable'):
                    svc_fail.open_content_stream(
                        tenant_id='t1',
                        principal_id='alice',
                        descriptor_id=desc['descriptor_id'],
                        method='GET',
                    )
            finally:
                svc_fail.close()

            # 2. With rasterizer active: per-user cache isolation (Alice != Bob bytes & ETags) + scope erasure purge
            calls = []

            def _stub_rasterize(raw: bytes, mime: str, wm_doc: dict):
                tag = str(wm_doc.get('primary_text') or '').encode('utf-8')
                calls.append(tag)
                return mime, raw + b'WM:' + tag

            rast = ServerWatermarkRasterizer(rasterizer_fn=_stub_rasterize)
            svc_ok = PreviewService(
                Path(td) / 'ok',
                watermark_rasterizer=rast,
                sandbox_resolver=lambda **kw: {'raw_bytes': png_bytes, 'filename': 'photo.png', 'version_token': 'v1', 'mime_type': 'image/png'},
            )
            try:
                svc_ok.governance.upsert_policy(
                    tenant_id='t1',
                    app_id=None,
                    expected_version=0,
                    policy_payload={
                        'watermark': {
                            'enabled': True,
                            'apply_to_workspace': True,
                            'enforced': True,
                            'mode': 'server_rasterized',
                        }
                    },
                    actor_principal_id='admin',
                )
                d_alice = svc_ok.resolve_preview(
                    tenant_id='t1', principal_id='alice',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/photo.png'},
                )
                d_bob = svc_ok.resolve_preview(
                    tenant_id='t1', principal_id='bob',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/photo.png'},
                )
                s_alice = svc_ok.open_content_stream(
                    tenant_id='t1', principal_id='alice', descriptor_id=d_alice['descriptor_id'], method='GET'
                )
                s_bob = svc_ok.open_content_stream(
                    tenant_id='t1', principal_id='bob', descriptor_id=d_bob['descriptor_id'], method='GET'
                )
                b_alice = b''.join(s_alice.chunks or ())
                b_bob = b''.join(s_bob.chunks or ())
                self.assertIn(b'alice', b_alice)
                self.assertNotIn(b'bob', b_alice)
                self.assertIn(b'bob', b_bob)
                self.assertNotIn(b'alice', b_bob)
                self.assertEqual(dict(s_alice.headers).get('x-veronica-watermark-mode'), 'server_rasterized')
                # Scope erasure purges rasterizer cache entries
                svc_ok.erase_session_previews_internal(tenant_id='t1', session_id='s1')
                self.assertEqual(len(rast._cache), 0)
            finally:
                svc_ok.close()


# ── P1-20: PostgresUploadStore (BYTEA chunks + INSTALLING owner-epoch claim) ─


class _InMemoryUploadPgPool:
    """In-memory asyncpg pool fake simulating PG row locks & BYTEA chunk storage for PostgresUploadStore."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.uploads: dict[str, dict] = {}
        self.chunks: dict[tuple[str, int], bytes] = {}

    def acquire(self):
        return _UploadPoolCtx(self)

    async def close(self) -> None:
        return


class _UploadPoolCtx:
    def __init__(self, pool: _InMemoryUploadPgPool) -> None:
        self._pool = pool

    async def __aenter__(self):
        return _UploadFakeConn(self._pool)

    async def __aexit__(self, exc_type, exc, tb):
        return


class _UploadFakeConn:
    def __init__(self, pool: _InMemoryUploadPgPool) -> None:
        self._pool = pool

    def transaction(self):
        return _UploadFakeTx()

    async def execute(self, sql: str, *args) -> str:
        s = ' '.join(sql.split())
        with self._pool._lock:
            if s.startswith(('CREATE ', 'SELECT pg_advisory')):
                return 'OK'
            if s.startswith('DELETE FROM veronica_uploads WHERE expires <= $1'):
                now = int(args[0])
                for uid in [k for k, v in self._pool.uploads.items() if v['expires'] <= now]:
                    self._pool.uploads.pop(uid, None)
                    for ck in [k for k in self._pool.chunks if k[0] == uid]:
                        self._pool.chunks.pop(ck, None)
                return 'DELETE 0'
            if s.startswith('DELETE FROM veronica_uploads WHERE id = $1'):
                self._pool.uploads.pop(args[0], None)
                return 'DELETE 1'
            if s.startswith('DELETE FROM veronica_upload_chunks WHERE id = $1'):
                for ck in [k for k in self._pool.chunks if k[0] == args[0]]:
                    self._pool.chunks.pop(ck, None)
                return 'DELETE 1'
            if s.startswith('INSERT INTO veronica_uploads'):
                uid, tenant, sid, principal, key, spec, expires, grant = args
                self._pool.uploads[uid] = {
                    'id': uid, 'tenant': tenant, 'sid': sid, 'principal': principal,
                    'request': key, 'spec': spec, 'expires': int(expires),
                    'state': 'UPLOADING', 'install_owner': '', 'install_epoch': 0,
                    'install_lease_until': 0, 'result': None, 'grant_id': grant,
                }
                return 'INSERT 0 1'
            if s.startswith('INSERT INTO veronica_upload_chunks'):
                uid, idx, data = args
                self._pool.chunks.setdefault((uid, int(idx)), bytes(data))
                return 'INSERT 0 1'
            if 'SET state = \'INSTALLING\'' in s:
                owner, epoch, lease_until, res_json, expires, uid = args
                row = self._pool.uploads[uid]
                row.update({
                    'state': 'INSTALLING', 'install_owner': owner, 'install_epoch': int(epoch),
                    'install_lease_until': int(lease_until), 'result': res_json, 'expires': int(expires),
                })
                return 'UPDATE 1'
            if 'SET state = \'READY\'' in s:
                res_json, uid, owner, epoch = args
                row = self._pool.uploads[uid]
                if row['install_owner'] == owner and row['install_epoch'] == int(epoch):
                    row.update({'state': 'READY', 'result': res_json, 'install_lease_until': 0})
                    return 'UPDATE 1'
                return 'UPDATE 0'
            if 'SET state = \'VERIFIED\'' in s:
                res_json, uid, owner, epoch = args
                row = self._pool.uploads[uid]
                if row['state'] == 'INSTALLING' and row['install_owner'] == owner and row['install_epoch'] == int(epoch):
                    row.update({'state': 'VERIFIED', 'install_owner': '', 'install_lease_until': 0, 'result': res_json})
                    return 'UPDATE 1'
                return 'UPDATE 0'
        return 'OK'

    async def fetch(self, sql: str, *args):
        s = ' '.join(sql.split())
        with self._pool._lock:
            if 'FROM veronica_uploads WHERE tenant = $1' in s:
                t, sid, p = args
                return [
                    dict(v) for v in self._pool.uploads.values()
                    if v['tenant'] == t and v['sid'] == sid and v['principal'] == p
                ]
            if 'FROM veronica_upload_chunks WHERE id = $1' in s:
                uid = args[0]
                items = sorted((idx, data) for (u, idx), data in self._pool.chunks.items() if u == uid)
                return [{'data': d} for _, d in items]
        return []

    async def fetchrow(self, sql: str, *args):
        s = ' '.join(sql.split())
        with self._pool._lock:
            if 'FROM veronica_upload_chunks WHERE id = $1 AND idx = $2' in s:
                d = self._pool.chunks.get((args[0], int(args[1])))
                return {'data': d} if d is not None else None
            if 'FROM veronica_uploads WHERE id = $1 AND tenant = $2' in s:
                uid, t, sid, p = args
                row = self._pool.uploads.get(uid)
                if row and row['tenant'] == t and row['sid'] == sid and row['principal'] == p:
                    return dict(row)
                return None
            if 'FROM veronica_uploads WHERE id = $1' in s:
                row = self._pool.uploads.get(args[0])
                return dict(row) if row else None
        return None


class _UploadFakeTx:
    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return


class TestP120PostgresUploadStore(unittest.TestCase):
    def test_bytea_chunks_and_dual_replica_installing_owner_epoch_prevents_duplicate_install(self) -> None:
        shared_pool = _InMemoryUploadPgPool()

        async def _factory(dsn, **kwargs):
            return shared_pool

        store_a = PostgresUploadStore(
            'postgresql://u:p@127.0.0.1:5432/veronica',
            replica_id='replica_A',
            pool_factory=_factory,
        )
        store_b = PostgresUploadStore(
            'postgresql://u:p@127.0.0.1:5432/veronica',
            replica_id='replica_B',
            pool_factory=_factory,
        )
        try:
            payload_bytes = b'hello-wave3-postgres-upload-content'
            sha = hashlib.sha256(payload_bytes).hexdigest()
            owner = ('t1', 's1', 'u1')
            lock_a = threading.Lock()
            lock_b = threading.Lock()

            created = store_a.dispatch(
                owner, [], {'filename': 'notes.txt', 'size': len(payload_bytes), 'sha256': sha, 'idempotency_key': 'k1'},
                None, lock_a, lambda: 'grant_1',
            )
            uid = created['upload_id']

            # Upload chunk via Replica B (cross-replica!)
            store_b.dispatch(
                owner, [uid, 'chunks'],
                {'index': 0, 'content_base64': base64.b64encode(payload_bytes).decode()},
                None, lock_b, lambda: 'grant_1',
            )

            # Simulate Replica A holding INSTALLING while Replica B concurrently calls /complete
            entered_put = threading.Event()
            release_put = threading.Event()
            install_calls = []

            def _exec_a(**kwargs):
                install_calls.append('A')
                entered_put.set()
                release_put.wait(timeout=5.0)
                return {'exec': {'result': {'exit_code': 0}}}

            def _exec_b(**kwargs):
                install_calls.append('B')
                return {'exec': {'result': {'exit_code': 0}}}

            res_a_box: list = []

            def _run_a():
                res_a_box.append(
                    store_a.dispatch(owner, [uid, 'complete'], {}, _exec_a, lock_a, lambda: 'grant_1')
                )

            ta = threading.Thread(target=_run_a)
            ta.start()
            self.assertTrue(entered_put.wait(timeout=3.0))

            # Replica B MUST be blocked by INSTALLING owner-epoch claim!
            with self.assertRaisesRegex(ValueError, 'upload-install-in-progress'):
                store_b.dispatch(owner, [uid, 'complete'], {}, _exec_b, lock_b, lambda: 'grant_1')

            release_put.set()
            ta.join(timeout=5.0)
            self.assertEqual(len(res_a_box), 1)
            self.assertEqual(res_a_box[0]['installation'], 'ready')
            # Strictly installed ONCE (only by Replica A, NEVER by Replica B)!
            self.assertEqual(install_calls, ['A'])
            # Subsequent complete on Replica B returns idempotent ready receipt without re-installing
            replay = store_b.dispatch(owner, [uid, 'complete'], {}, _exec_b, lock_b, lambda: 'grant_1')
            self.assertEqual(replay['installation'], 'ready')
            self.assertEqual(install_calls, ['A'])
        finally:
            store_a.close()
            store_b.close()


# ── P1-22: PinnedEgressHttpClient read1 SSE & LLM SafeEgress ─────────────────


class TestP122LlmPinnedEgressAndIncrementalSse(unittest.TestCase):
    def test_loopback_host_bound_port_allowlist_and_imds_blocking(self) -> None:
        # Loopback port allowlist blocks non-allowlisted loopback port
        pol = build_llm_egress_policy('http://127.0.0.1:9999/v1', loopback_allowed_ports=(11434,))
        with self.assertRaises(SandboxEgressError) as cm:
            pol.validate_and_resolve('http://127.0.0.1:9999/v1/models')
        self.assertEqual(cm.exception.code, 'egress-port-forbidden')

        # Loopback allowlist NEVER leaks to external non-loopback host!
        pol_ext = build_llm_egress_policy('https://api.example.com/v1', loopback_allowed_ports=(11434,))
        with self.assertRaises(SandboxEgressError) as cm2:
            pol_ext.validate_and_resolve('https://api.example.com:11434/v1/models')
        self.assertEqual(cm2.exception.code, 'egress-port-forbidden')

        # DNS resolving to IMDS (169.254.169.254 / 100.100.100.200 / ::ffff:169.254.169.254) MUST be blocked on all 3 paths!
        for bad_ip in ('169.254.169.254', '100.100.100.200', '::ffff:169.254.169.254'):
            def _imds_resolver(host, port, type=0, _ip=bad_ip):
                fam = socket.AF_INET6 if ':' in _ip else socket.AF_INET
                return [(fam, socket.SOCK_STREAM, 6, '', (_ip, port))]

            probe = probe_openai_compatible_provider(
                'https://rebind.example.com/v1',
                api_key='sk-test',
                resolver=_imds_resolver,
            )
            self.assertFalse(probe['reachable'])
            self.assertIn('egress-ip-blocked', str(probe['error']))

            adapter = OpenAICompatibleHttpAdapter(
                base_url='https://rebind.example.com/v1',
                api_key='sk-test',
                resolver=_imds_resolver,
            )
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='hi'),))
            with self.assertRaisesRegex(LlmProviderError, 'egress-ip-blocked'):
                adapter.complete(req)
            with self.assertRaisesRegex(LlmProviderError, 'egress-ip-blocked'):
                list(adapter.stream(req))

    def test_incremental_read1_sse_yields_first_token_before_stream_ends(self) -> None:
        release_second = threading.Event()
        first_chunk_delivered = threading.Event()

        class _SlowSseHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                length = int(self.headers.get('Content-Length') or '0')
                if length:
                    self.rfile.read(length)
                self.send_response(200)
                self.send_header('Content-Type', 'text/event-stream')
                self.send_header('Transfer-Encoding', 'chunked')
                self.end_headers()

                def _send_chunk(data: bytes) -> None:
                    self.wfile.write(f'{len(data):x}\r\n'.encode('ascii') + data + b'\r\n')
                    self.wfile.flush()

                ev1 = 'data: ' + json.dumps({'choices': [{'index': 0, 'delta': {'content': 'FIRST'}}]}) + '\n\n'
                _send_chunk(ev1.encode('utf-8'))
                # Wait until client actually received the first token BEFORE sending the rest!
                release_second.wait(timeout=5.0)
                ev2 = 'data: ' + json.dumps({
                    'choices': [{'index': 0, 'delta': {'content': ' SECOND'}, 'finish_reason': 'stop'}],
                    'usage': {'prompt_tokens': 1, 'completion_tokens': 2, 'total_tokens': 3},
                }) + '\n\ndata: [DONE]\n\n'
                _send_chunk(ev2.encode('utf-8'))
                self.wfile.write(b'0\r\n\r\n')
                self.wfile.flush()

        srv = ThreadingHTTPServer(('127.0.0.1', 0), _SlowSseHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        port = srv.server_address[1]
        try:
            adapter = OpenAICompatibleHttpAdapter(
                base_url=f'http://127.0.0.1:{port}/v1',
                api_key='sk-test',
                loopback_allowed_ports=(port,),
            )
            req = LlmCompletionRequest(model='m', messages=(LlmMessage(role='user', content='go'),))
            received_deltas = []
            for ev in adapter.stream(req):
                if ev.event_type == 'text_delta':
                    received_deltas.append(ev.text_delta)
                    if ev.text_delta == 'FIRST':
                        first_chunk_delivered.set()
                        release_second.set()
            self.assertTrue(first_chunk_delivered.is_set())
            self.assertEqual(''.join(received_deltas), 'FIRST SECOND')
        finally:
            release_second.set()
            srv.shutdown()
            srv.server_close()


class TestWave3AdversarialReviewFixes(unittest.TestCase):
    def test_pillow_rasterizer_non_negative_dest_and_pre_convert_dimension_guard(self) -> None:
        import sys
        import types
        from veronica.adapters.watermark_rasterizer import (
            WatermarkRasterizerError,
            _rasterize_with_pillow,
        )

        class _StrictPillowImage:
            def __init__(self, size: tuple[int, int], *, reject_convert: bool = False) -> None:
                self.size = size
                self._reject_convert = reject_convert
                self.composites: list = []

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def convert(self, mode: str):
                if self._reject_convert:
                    raise AssertionError('convert() MUST NOT be called before dimension check!')
                return _StrictPillowImage(self.size)

            def rotate(self, angle: int, expand: bool = False):
                return _StrictPillowImage((self.size[0] + 20, self.size[1] + 20))

            def alpha_composite(self, other, dest=(0, 0), source=(0, 0)):
                # Enforce real Pillow invariant: dest and source coordinates MUST be non-negative!
                if dest[0] < 0 or dest[1] < 0 or source[0] < 0 or source[1] < 0:
                    raise ValueError('dest must be non-negative')
                self.composites.append((dest, source))

            def save(self, buf, format='PNG', **kwargs):
                buf.write(b'PNG_WATERMARKED_BYTES')

        composites_seen = []

        class _FakeImageModule:
            @staticmethod
            def open(bio):
                data = bio.read()
                if data == b'BOMB':
                    return _StrictPillowImage((10000, 10000), reject_convert=True)
                return _StrictPillowImage((320, 200))

            @staticmethod
            def new(mode, size, color=None):
                img = _StrictPillowImage(size)
                composites_seen.append(img)
                return img

            @staticmethod
            def alpha_composite(base, overlay):
                return base

        class _FakeDraw:
            def multiline_text(self, *args, **kwargs):
                return None

        class _FakeImageDrawModule:
            @staticmethod
            def Draw(im):
                return _FakeDraw()

        class _FakeImageFontModule:
            @staticmethod
            def load_default():
                return object()

        fake_pil = types.ModuleType('PIL')
        fake_pil.Image = _FakeImageModule  # type: ignore[attr-defined]
        fake_pil.ImageDraw = _FakeImageDrawModule  # type: ignore[attr-defined]
        fake_pil.ImageFont = _FakeImageFontModule  # type: ignore[attr-defined]
        prev_pil = sys.modules.get('PIL')
        sys.modules['PIL'] = fake_pil
        try:
            # 1. Valid image succeeds with strictly non-negative dest/source coordinates
            out_mime, out_bytes = _rasterize_with_pillow(
                b'VALID',
                mime_type='image/png',
                watermark={'primary_text': 'alice@t1', 'opacity': 0.14, 'angle_deg': -28},
            )
            self.assertEqual(out_mime, 'image/png')
            self.assertEqual(out_bytes, b'PNG_WATERMARKED_BYTES')
            self.assertGreater(len(composites_seen[0].composites), 0)

            # 2. Decompression bomb (>40M pixels) is rejected BEFORE convert('RGBA') is ever invoked!
            with self.assertRaises(WatermarkRasterizerError) as cm:
                _rasterize_with_pillow(
                    b'BOMB',
                    mime_type='image/png',
                    watermark={'primary_text': 'alice@t1'},
                )
            self.assertEqual(cm.exception.code, 'watermark-rasterize-invalid-dimensions')
        finally:
            if prev_pil is None:
                sys.modules.pop('PIL', None)
            else:
                sys.modules['PIL'] = prev_pil

    def test_asgi_serves_recording_video_from_shared_recording_blob_store(self) -> None:
        from veronica.adapters.http_boundary import MultiTenantAsgiAdapter

        with tempfile.TemporaryDirectory() as td:
            blob_store = EncryptedStreamingRecordingBlobStore(Path(td) / 'rec_blobs')
            webm = b'\x1a\x45\xdf\xa3' + (b'ASGI_WEBM_RANGE_DATA_' * 100)
            put_meta = blob_store.put_recording_stream(
                tenant_id='t1', session_id='s1', recording_id='rec_asgi_1', chunks=iter([webm])
            )

            class _BlobOnlyComputerStore:
                def head_recording_blob(self, sid: str, rid: str):
                    head = blob_store.head_recording(
                        tenant_id='t1', session_id=sid, recording_id=rid,
                        storage_object_key=put_meta['storage_object_key'],
                    )
                    return head, {'recording_id': rid, 'state': 'ready', **head}

                def open_recording_range(self, sid: str, rid: str, *, start: int, end: int):
                    it = blob_store.open_recording_range(
                        tenant_id='t1', session_id=sid, recording_id=rid,
                        storage_object_key=put_meta['storage_object_key'],
                        start=start, end=end,
                    )
                    return it, dict(put_meta)

                def close(self) -> None:
                    return

            rt = MultiTenantPlatformRuntime(
                Path(td) / 'rt',
                computer_store_factory=lambda _tid: _BlobOnlyComputerStore(),
            )
            try:
                from veronica.adapters.signature_boundary import HmacSignatureAdapter, InMemoryNonceStore
                from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers

                secret = 'asgi-recording-test-secret-0123456789'
                verifier = HmacSignatureAdapter(InterserviceAuthVerifier(secret, nonce_store=InMemoryNonceStore()))
                rt._require_session_for_sandbox = lambda ct, cp, tt, sid, **kw: (tt, sid)  # type: ignore[method-assign]
                asgi = MultiTenantAsgiAdapter(rt, signature_verifier=verifier)

                async def _call_asgi(method: str, extra_headers: list[tuple[bytes, bytes]]):
                    path = '/v1/tenants/t1/agent/sessions/s1/computer/recordings/rec_asgi_1/video'
                    caller_hdrs = {
                        'X-Veronica-Tenant-Id': 't1',
                        'X-Veronica-Principal-Id': 'u1',
                    }
                    signed = sign_interservice_headers(
                        secret,
                        method,
                        path,
                        b'',
                        extra_headers=caller_hdrs,
                        sig_version=2,
                        signed_headers=('x-veronica-tenant-id', 'x-veronica-principal-id'),
                    )
                    req_hdrs = [
                        (k.lower().encode('latin-1'), v.encode('latin-1'))
                        for k, v in {**caller_hdrs, **signed}.items()
                    ] + list(extra_headers)
                    sent = []
                    scope = {
                        'type': 'http',
                        'method': method,
                        'path': path,
                        'query_string': b'',
                        'headers': req_hdrs,
                    }

                    async def _receive():
                        await asyncio.sleep(60)
                        return {'type': 'http.disconnect'}

                    async def _send(ev):
                        sent.append(ev)

                    await asgi(scope, _receive, _send)
                    return sent

                head_evs = asyncio.run(_call_asgi('HEAD', []))
                self.assertEqual(head_evs[0]['status'], 200)
                head_hdrs = {k.decode(): v.decode() for k, v in head_evs[0]['headers']}
                self.assertEqual(head_hdrs['content-length'], str(len(webm)))
                self.assertEqual(head_hdrs['etag'], put_meta['etag'])

                get_evs = asyncio.run(_call_asgi('GET', [(b'range', b'bytes=10-59')]))
                self.assertEqual(get_evs[0]['status'], 206)
                body = b''.join(e.get('body', b'') for e in get_evs[1:])
                self.assertEqual(body, webm[10:60])
            finally:
                rt.close()

    def test_worker_sni_preserved_for_pod_ip_all_tmp_prefixes_swept_and_holder_monotonic(self) -> None:
        client = RemotePreviewWorkerClient(
            base_url='https://preview-worker.veronica.svc.cluster.local:8091',
            shared_secret='wave3-worker-sni-secret-0123456789',
            headless_service_host='preview-worker-headless.veronica.svc.cluster.local',
            dns_resolver=lambda _h, _p: ['10.244.0.15', 'fd00::15'],
        )
        self.assertEqual(
            client._resolve_tls_sni_host('https://10.244.0.15:8091'),
            'preview-worker.veronica.svc.cluster.local',
        )
        self.assertEqual(
            client._resolve_tls_sni_host('https://[fd00::15]:8091'),
            'preview-worker.veronica.svc.cluster.local',
        )
        # All worker temp prefixes swept on startup
        with tempfile.TemporaryDirectory() as fake_tmp:
            for pref in ('veronica_wbin_', 'veronica_office_', 'veronica_pdf_', 'veronica_lo2pdf_', 'veronica_probe_', 'veronica_media_'):
                (Path(fake_tmp) / f'{pref}residual').mkdir()
            swept = _sweep_residual_worker_tmp_dirs(tmp_root=Path(fake_tmp))
            self.assertEqual(swept, 6)

        # Holder state is monotonic: late update_holder_state cannot regress worker_cleaned back to unconfirmed
        with tempfile.TemporaryDirectory() as td:
            svc = PreviewService(Path(td))
            try:
                hid = svc._worker_holder_store.record_open_holder(
                    worker_instance_id='wrk_1', worker_endpoint='http://127.0.0.1:8091',
                    job_id='j1', attempt=1, tenant_id='t1', scope_hash='sh1', scope_id='session:s1', generation=1,
                )
                svc._worker_holder_store.update_holder_state(holder_id=hid, state='worker_cleaned')
                svc._worker_holder_store.update_holder_state(holder_id=hid, state='unconfirmed', last_error='late-timeout')
                self.assertEqual(
                    svc._worker_holder_store.list_open_holders(tenant_id='t1', scope_id='session:s1', erased_generation=1),
                    [],
                )
            finally:
                svc.close()

    def test_p007_idempotent_replay_does_not_leak_reserved_coord(self) -> None:
        xlsx = _make_minimal_xlsx()
        ver = {'tok': 'v1', 'raw': xlsx}

        def _resolver(**kw):
            return {
                'raw_bytes': ver['raw'],
                'filename': 'sheet.xlsx',
                'version_token': ver['tok'],
                'mime_type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'supports_in_place_write': True,
            }

        def _writer(**kw):
            ver['raw'] = kw['data']
            ver['tok'] = 'v2'
            return {'version_token': 'v2'}

        with tempfile.TemporaryDirectory() as td:
            svc = PreviewService(Path(td), sandbox_resolver=_resolver, sandbox_writer=_writer)
            try:
                svc.governance.upsert_policy(
                    tenant_id='t1',
                    app_id=None,
                    expected_version=0,
                    policy_payload={
                        'formats': {'xlsx': {'allow_preview': True, 'allow_edit': True}},
                    },
                    actor_principal_id='admin',
                )
                desc = svc.resolve_preview(
                    tenant_id='t1', principal_id='u1',
                    source_payload={'kind': 'sandbox_file', 'session_id': 's1', 'path': '/sheet.xlsx'},
                )
                ops = [{'op': 'xlsx_set_cell', 'sheet_r_id': 'rId1', 'cell_ref': 'A1', 'value': 'Updated', 'value_type': 'string'}]
                r1 = svc.apply_office_structured_patch(
                    tenant_id='t1', principal_id='u1', descriptor_id=desc['descriptor_id'],
                    operations=ops, save_mode='in_place_overwrite', expected_version_token='v1', idempotency_key='idem-patch-1',
                )
                self.assertEqual(r1['new_version_token'], 'v2')
                # Replay exact same idempotency key -> MUST NOT leak a `reserved` coord!
                r2 = svc.apply_office_structured_patch(
                    tenant_id='t1', principal_id='u1', descriptor_id=desc['descriptor_id'],
                    operations=ops, save_mode='in_place_overwrite', expected_version_token='v1', idempotency_key='idem-patch-1',
                )
                self.assertEqual(r2['new_version_token'], 'v2')
                self.assertFalse(svc.office_sessions.has_active_write_lock('t1', 'sandbox_file:s1:/sheet.xlsx'))
            finally:
                svc.close()

    def test_p102_governance_store_acquires_canonical_policy_advisory_locks_and_pg_secret_fail_closed(self) -> None:
        from veronica.adapters.storage_connection_store import PreviewGovernanceStore

        pool = _FakePgPool()

        async def _factory(dsn, **kwargs):
            return pool

        pg_conn = PostgresPreviewConnection(
            'postgresql://u:p@127.0.0.1:5432/veronica',
            pool_factory=_factory,
            dual_lock_mode=False,
        )
        try:
            with tempfile.TemporaryDirectory() as td:
                gov = PreviewGovernanceStore(Path(td) / 'gov.sqlite', pg_conn=pg_conn)
                pool.log.clear()
                gov.upsert_policy(
                    tenant_id='t1',
                    app_id=None,
                    expected_version=0,
                    policy_payload={'watermark': {'enabled': False}},
                    actor_principal_id='admin',
                )
                self.assertGreaterEqual(len(pool.log), 1)
                self.assertIn('pg_advisory_xact_lock', pool.log[0][0])
                self.assertEqual(len(pg_conn._active_tx_slots), 0)

                # P0-03: PG mode without SharedLogicalSecretAdapter MUST fail closed on register_sandbox_secret!
                rt = MultiTenantPlatformRuntime(
                    Path(td) / 'rt_pg',
                    agent_postgres_dsn='postgresql://u:p@127.0.0.1:5432/veronica',
                )
                try:
                    with self.assertRaisesRegex(PermissionError, 'shared-secret-resolver-unavailable'):
                        rt.register_sandbox_secret(
                            'sbx-k1',
                            tenant_id='t1',
                            service_identity='https://sbx.internal',
                            purpose='sandbox_api',
                            auth_mode='bearer',
                            secret_value='secret',
                        )
                finally:
                    rt.close()
        finally:
            pg_conn.close()


if __name__ == '__main__':
    unittest.main()
