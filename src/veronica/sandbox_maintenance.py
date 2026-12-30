"""Self-healing sandbox lifecycle maintenance & DR-09 cleanup reconciliation coordinator.

Zero mandatory external dependencies (Python 3.14+ stdlib only).

Responsibilities:
1. Deliver durable transactional session-deletion outbox barriers (`agent_session_cleanup_outbox` /
   `bp01_agent_session_cleanup_outbox`) after crashes between session deletion and teardown.
2. Process `computer_erasure_jobs` using multi-replica recoverable claims (`claim_owner`,
   `claim_epoch`), typed resource handlers, and strict pre-dispatch durable `dispatched_unknown`
   recording before any remote side-effecting call (reconciling read-only on crash/expiry).
3. Perform DR-09 read-only receipt reconciliation on `sandbox_cleanup_obligations` without EVER
   blindly re-dispatching a potentially sent neutral destroy/terminate call.
4. Hibernate idle `active` workspaces (opt-in, default-off) through atomic persistent lifecycle
   CAS (`begin_lifecycle_operation`) with strict exclusion of active turns, foreground leases,
   control leases, live connections, recordings, and slot grants.
5. Run optionally as an interruptible background thread leased through `RuntimeLifecycleManager`.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import random
import secrets
import threading
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from veronica.adapters.sandbox_boundary import (
    SandboxBoundaryError,
    SandboxObservationPort,
    SandboxRecordingPort,
    validate_legacy_cleanup_response,
)
from veronica.adapters.sandbox_state_store import (
    SandboxOperationFrozenError,
    SandboxStateConflictError,
)
from veronica.sandbox_contract import (
    NeutralSandboxCleanupReceiptPort,
    NeutralSandboxLifecyclePort,
    parse_uint64_text,
)

_LOGGER = logging.getLogger('veronica.sandbox.maintenance')

REMOTE_SIDE_EFFECT_REF_KINDS = frozenset((
    'workspace_legacy',
    'remote_recording',
    'recording',
    'slot_grant',
    'connection',
    'live_connection',
    'control_lease',
))

DEFAULT_RECONCILE_QUARANTINE_SECONDS = 3600.0
DEFAULT_BACKOFF_BASE_SECONDS = 5.0
DEFAULT_BACKOFF_CAP_SECONDS = 300.0


def _compute_backoff_seconds(attempts: int, *, base: float = DEFAULT_BACKOFF_BASE_SECONDS, cap: float = DEFAULT_BACKOFF_CAP_SECONDS) -> float:
    exp = min(cap, base * (2 ** max(0, min(int(attempts), 10))))
    jitter = random.uniform(0.0, min(2.0, exp * 0.2))
    return exp + jitter


def classify_failed_computer_path(raw_path: str) -> Dict[str, Any]:
    """Convert raw `failed_disk_paths` entries into explicit typed erasure refs (never conflating WAL/blobs)."""
    s = str(raw_path or '').strip()
    if s in ('sqlite:wal_checkpoint_busy', 'sqlite:wal_checkpoint_error'):
        return {'kind': 'sqlite_wal_checkpoint', 'id': s, 'state': 'pending'}
    if s.startswith('recording_blob:'):
        blob_key = s[len('recording_blob:'):].strip()
        if blob_key:
            return {'kind': 'recording_blob', 'id': blob_key, 'state': 'pending'}
        return {'kind': 'malformed_ref', 'id': s, 'state': 'quarantined', 'error': 'empty-blob-key'}
    if not s or s.startswith('/') or '..' in Path(s).parts:
        return {'kind': 'malformed_ref', 'id': s[:128], 'state': 'quarantined', 'error': 'unsafe-local-asset-path'}
    return {'kind': 'local_asset', 'id': s, 'state': 'pending'}


class SandboxMaintenanceCoordinator:
    """Coordinated, clock-injectable maintenance pass & optional background worker."""

    def __init__(
        self,
        runtime: Any,
        *,
        clock: Optional[Callable[[], float]] = None,
        worker_id: Optional[str] = None,
        reconcile_quarantine_seconds: float = DEFAULT_RECONCILE_QUARANTINE_SECONDS,
    ) -> None:
        self._runtime = runtime
        self._custom_clock: Optional[Callable[[], float]] = None if (clock is None or clock is time.time) else clock
        self._clock: Callable[[], float] = self._now
        self._worker_id = worker_id or f'sbx-maint-{os.getpid()}-{secrets.token_hex(4)}'
        self._reconcile_quarantine_seconds = max(30.0, float(reconcile_quarantine_seconds))
        self._thread_lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None

    def _now(self) -> float:
        return float(self._custom_clock()) if self._custom_clock is not None else time.time()

    def _is_stopping(self) -> bool:
        lc = getattr(self._runtime, '_lifecycle', None)
        if lc is None:
            return False
        return bool(lc.is_draining or lc.stop_event.is_set())

    def start_background_worker(
        self,
        *,
        interval_seconds: float,
        idle_hibernate_seconds: float = 0.0,
    ) -> bool:
        """Start an interruptible background maintenance thread leased via `RuntimeLifecycleManager`."""
        interval = max(1.0, float(interval_seconds))
        with self._thread_lock:
            if self._thread is not None and self._thread.is_alive():
                return True
            lc = getattr(self._runtime, '_lifecycle', None)
            if lc is None:
                return False
            lease = lc.try_acquire_background_lease(interruptible=True)
            if lease is None:
                return False

            def _loop() -> None:
                try:
                    while not lc.stop_event.wait(timeout=interval):
                        if lc.stop_event.is_set():
                            break
                        try:
                            self.run_maintenance_pass(idle_hibernate_seconds=idle_hibernate_seconds)
                        except Exception as exc:
                            _LOGGER.warning('sandbox maintenance pass error: %s', type(exc).__name__)
                finally:
                    lease.release()

            t = threading.Thread(target=_loop, name=f'veronica-{self._worker_id}', daemon=True)
            try:
                t.start()
            except BaseException:
                lease.release()
                raise
            self._thread = t
            return True

    def run_maintenance_pass(
        self,
        *,
        now: Optional[float] = None,
        idle_hibernate_seconds: float = 0.0,
    ) -> Dict[str, Any]:
        """Execute one deterministic bounded pass across outbox, erasure jobs, cleanup obligations, and idle hibernation."""
        ts = self._clock() if now is None else float(now)
        metrics: Dict[str, Any] = {
            'timestamp': ts,
            'outbox_claimed': 0,
            'outbox_completed': 0,
            'erasure_jobs_claimed': 0,
            'erasure_jobs_completed': 0,
            'erasure_jobs_quarantined': 0,
            'cleanup_obligations_checked': 0,
            'cleanup_obligations_completed': 0,
            'cleanup_obligations_quarantined': 0,
            'workspaces_hibernated': 0,
            'workspaces_skipped': 0,
            'errors': [],
        }

        if self._is_stopping():
            return metrics

        self._process_session_cleanup_outbox(ts, metrics)
        if self._is_stopping():
            return metrics

        self._process_computer_erasure_jobs(ts, metrics, explicit_now=(now is not None))
        if self._is_stopping():
            return metrics

        self._reconcile_sandbox_cleanup_obligations(ts, metrics, explicit_now=(now is not None))
        if self._is_stopping():
            return metrics

        if float(idle_hibernate_seconds) > 0.0:
            self.reap_idle_sandboxes(
                now=ts,
                idle_hibernate_seconds=float(idle_hibernate_seconds),
                metrics=metrics,
            )

        return metrics

    # ── Outbox Recovery: Transactional Session Deletion Outbox ──────────────

    def _discover_sqlite_tenant_ids(self) -> List[str]:
        root = getattr(self._runtime, '_tenants_root', None)
        if not isinstance(root, Path) or not root.is_dir():
            return []
        tids: List[str] = []
        try:
            for child in sorted(root.iterdir()):
                if child.is_dir() and not child.is_symlink() and not child.name.startswith('.'):
                    tids.append(child.name)
        except OSError:
            pass
        return tids

    def _process_session_cleanup_outbox(self, now: float, metrics: Dict[str, Any]) -> None:
        pg_dsn = getattr(self._runtime, '_agent_postgres_dsn', None)
        if pg_dsn is not None:
            sess_store: Any = None
            temp_store: Any = None
            with self._runtime._registry_lock:
                runners = list(self._runtime._agent_runners.values())
            if runners:
                sess_store = getattr(runners[0], '_store', None)
            if sess_store is None or not hasattr(sess_store, 'claim_due_cleanup_outbox'):
                try:
                    from veronica.adapters.postgres_store_boundary import PostgresAgentStoreBundle
                    temp_store = PostgresAgentStoreBundle(pg_dsn, 'maintenance')
                    sess_store = temp_store
                except Exception as exc:
                    metrics['errors'].append(f'outbox-pg-open:{type(exc).__name__}')
                    return
            try:
                rows = sess_store.claim_due_cleanup_outbox(
                    owner=self._worker_id, now=now, lease_seconds=60.0, limit=16, cross_tenant=True
                )
            except Exception as exc:
                metrics['errors'].append(f'outbox-pg-claim:{type(exc).__name__}')
                if temp_store is not None:
                    try:
                        temp_store.close()
                    except Exception:
                        pass
                return
            try:
                for row in rows:
                    if self._is_stopping():
                        break
                    metrics['outbox_claimed'] += 1
                    tid = str(row['tenant_id'])
                    sid = str(row['session_id'])
                    try:
                        outbox_done, outbox_err = self._run_full_session_outbox_cleanup(tid, sid)
                    except Exception as exc:
                        outbox_done, outbox_err = False, f'handoff_failed:{type(exc).__name__}'
                    if outbox_done:
                        sess_store.update_cleanup_outbox(
                            session_id=sid, status='completed',
                            claim_owner=row['claim_owner'], claim_epoch=int(row['claim_epoch']),
                            now=now, tenant_id=tid,
                        )
                        metrics['outbox_completed'] += 1
                    else:
                        sess_store.update_cleanup_outbox(
                            session_id=sid, status='pending', last_error=outbox_err,
                            next_retry_at=now + _compute_backoff_seconds(int(row.get('attempts') or 1)),
                            claim_owner=row['claim_owner'], claim_epoch=int(row['claim_epoch']),
                            now=now, tenant_id=tid,
                        )
            finally:
                if temp_store is not None:
                    try:
                        temp_store.close()
                    except Exception:
                        pass
            return

        # SQLite mode: scan tenant session DBs on disk so unvisited tenants recover after restart!
        from veronica.adapters.store_boundary import AGENT_SESSION_STORE_FILENAME, SqliteAgentStoreBundle
        for tid in self._discover_sqlite_tenant_ids():
            if self._is_stopping():
                break
            sess_db_path = self._runtime._tenants_root / tid / 'agent' / AGENT_SESSION_STORE_FILENAME
            if not sess_db_path.is_file():
                continue
            cached_store: Any = None
            with self._runtime._registry_lock:
                cached_runner = self._runtime._agent_runners.get(tid)
                if cached_runner is not None:
                    cached_store = getattr(cached_runner, '_store', None)
            temp_bundle: Any = None
            if cached_store is not None and hasattr(cached_store, 'claim_due_cleanup_outbox'):
                store = cached_store
            else:
                temp_bundle = SqliteAgentStoreBundle(sess_db_path.parent)
                store = temp_bundle
            try:
                rows = store.claim_due_cleanup_outbox(owner=self._worker_id, now=now, lease_seconds=60.0, limit=16)
                for row in rows:
                    if self._is_stopping():
                        break
                    metrics['outbox_claimed'] += 1
                    sid = str(row['session_id'])
                    try:
                        outbox_done, outbox_err = self._run_full_session_outbox_cleanup(tid, sid)
                    except Exception as exc:
                        outbox_done, outbox_err = False, f'handoff_failed:{type(exc).__name__}'
                    if outbox_done:
                        store.update_cleanup_outbox(
                            session_id=sid, status='completed',
                            claim_owner=row['claim_owner'], claim_epoch=int(row['claim_epoch']), now=now,
                        )
                        metrics['outbox_completed'] += 1
                    else:
                        store.update_cleanup_outbox(
                            session_id=sid, status='pending', last_error=outbox_err,
                            next_retry_at=now + _compute_backoff_seconds(int(row.get('attempts') or 1)),
                            claim_owner=row['claim_owner'], claim_epoch=int(row['claim_epoch']), now=now,
                        )
            except Exception as exc:
                metrics['errors'].append(f'outbox-sqlite:{tid}:{type(exc).__name__}')
            finally:
                if temp_bundle is not None:
                    try:
                        temp_bundle.close()
                    except Exception:
                        pass

    # ── Erasure Job Execution: Typed Computer Erasure Jobs (Pre-Dispatch) ───

    def _discover_computer_stores(self) -> List[Tuple[str, Any, bool]]:
        pg_dsn = getattr(self._runtime, '_agent_postgres_dsn', None)
        if pg_dsn is not None:
            with self._runtime._computer_stores_lock:
                if self._runtime._computer_stores:
                    tid, st = next(iter(self._runtime._computer_stores.items()))
                    return [(tid, st, False)]
            try:
                from veronica.adapters.postgres_computer_store import PostgresComputerTimelineStore
                return [('maintenance', PostgresComputerTimelineStore(pg_dsn, 'maintenance'), True)]
            except Exception:
                return []
        stores: List[Tuple[str, Any, bool]] = []
        seen: set[str] = set()
        with self._runtime._computer_stores_lock:
            for tid, st in self._runtime._computer_stores.items():
                stores.append((tid, st, False))
                seen.add(tid)
        for tid in self._discover_sqlite_tenant_ids():
            if tid in seen:
                continue
            comp_dir = self._runtime._tenants_root / tid / 'computer'
            if (comp_dir / 'computer_timeline.sqlite').is_file():
                try:
                    stores.append((tid, self._runtime._get_computer_store(tid), False))
                    seen.add(tid)
                except Exception:
                    continue
        return stores

    def _process_computer_erasure_jobs(
        self,
        now: float,
        metrics: Dict[str, Any],
        *,
        explicit_now: bool = False,
    ) -> None:
        pg_mode = getattr(self._runtime, '_agent_postgres_dsn', None) is not None
        for tid, comp_store, should_close in self._discover_computer_stores():
            try:
                if self._is_stopping():
                    break
                if not hasattr(comp_store, 'claim_due_erasure_jobs'):
                    continue
                try:
                    claim_now = float(now) if explicit_now else self._clock()
                    claim_kw: Dict[str, Any] = dict(owner=self._worker_id, now=claim_now, lease_seconds=60.0, limit=16)
                    if pg_mode:
                        claim_kw['cross_tenant'] = True
                    jobs = comp_store.claim_due_erasure_jobs(**claim_kw)
                except Exception as exc:
                    metrics['errors'].append(f'erasure-claim:{tid}:{type(exc).__name__}')
                    continue
                for job in jobs:
                    if self._is_stopping():
                        break
                    metrics['erasure_jobs_claimed'] += 1
                    job_now = float(now) if explicit_now else self._clock()
                    self._execute_single_erasure_job(
                        comp_store,
                        job,
                        now=job_now,
                        metrics=metrics,
                        pg_mode=pg_mode,
                        use_live_clock=(not explicit_now),
                    )
            finally:
                if should_close:
                    try:
                        comp_store.close()
                    except Exception:
                        pass

    def _run_full_session_outbox_cleanup(self, tenant_id: str, session_id: str) -> Tuple[bool, str]:
        """Run all session cleanup scopes (incl. Wave 2 CAP-03/CAP-14) before acknowledging outbox."""
        if hasattr(self._runtime, '_erase_wave2_session_state'):
            try:
                w2_rep = self._runtime._erase_wave2_session_state(tenant_id, session_id, reason='outbox-cleanup')
            except Exception as exc:
                return False, f'wave2_erasure_failed:{type(exc).__name__}'
            if not (
                isinstance(w2_rep, Mapping)
                and w2_rep.get('barriers_written')
                and w2_rep.get('physical_cleanup_complete')
            ):
                return False, 'wave2_erasure_incomplete'
        if hasattr(self._runtime, '_teardown_session_sandbox_with_handoff'):
            status, handoff_id = self._runtime._teardown_session_sandbox_with_handoff(tenant_id, session_id)
        else:
            status = self._runtime._teardown_session_sandbox_best_effort(tenant_id, session_id)
            handoff_id = ''
        tool_result_erasure = 'erased'
        if hasattr(self._runtime, '_erase_session_tool_results'):
            tool_result_erasure = str(self._runtime._erase_session_tool_results(tenant_id, session_id))
        if tool_result_erasure != 'erased':
            return False, f'tool_result_erasure_failed:{tool_result_erasure}'
        if hasattr(self._runtime, '_delete_session_context_checkpoint'):
            try:
                self._runtime._delete_session_context_checkpoint(tenant_id, session_id)
            except Exception as exc:
                return False, f'context_checkpoint_cleanup_failed:{type(exc).__name__}'
        if status in ('destroyed', 'not_found', 'not_configured'):
            return True, ''
        if status == 'deferred_erasure_job' and handoff_id:
            return True, ''
        return False, status or 'sandbox_teardown_incomplete'

    def _reconcile_dispatched_unknown_ref(self, ref: Dict[str, Any]) -> Tuple[str, str]:
        """Strictly read-only reconciliation for a remote ref marked `dispatched_unknown` before HTTP call."""
        kind = str(ref.get('kind') or '')
        rid = str(ref.get('id') or ref.get('ref_id') or '').strip()
        provider = self._runtime._sandbox_provider
        if not provider.is_configured():
            return 'dispatched_unknown', 'sandbox-not-configured'
        if kind == 'workspace_legacy':
            try:
                ws_info = provider.inspect_workspace(rid)
                if isinstance(ws_info, Mapping):
                    if ('http_status' in ws_info and ws_info['http_status'] != 200) or ws_info.get('pending') is True or ws_info.get('accepted_pending') is True:
                        return 'dispatched_unknown', 'workspace-reconcile-non-200-or-pending'
                ws_state = str(ws_info.get('state') or '').strip().lower() if isinstance(ws_info, Mapping) else ''
                if ws_state in ('deleted', 'erased', 'terminated', 'destroyed'):
                    return 'completed', ''
                if ws_state in ('deleting', 'destroying', 'pending', 'accepted', 'draining', 'erasing', 'in_progress', 'in-progress'):
                    return 'dispatched_unknown', 'workspace-deletion-still-pending'
                # Still exists after ambiguous prior dispatch -> quarantine rather than blind destroy resend!
                return 'quarantined', 'workspace-still-present-after-unknown-dispatch'
            except SandboxBoundaryError as exc:
                if exc.status_code == 404:
                    # DR-09: bare HTTP 404 without positive deletion receipt/erasure confirmation NEVER marks completed!
                    return 'quarantined', 'workspace-404-without-deletion-proof'
                return 'dispatched_unknown', exc.error_code
        if kind in ('remote_recording', 'recording') and callable(getattr(provider, 'get_recording', None)):
            try:
                rec = provider.get_recording(rid)  # type: ignore[attr-defined]
                if isinstance(rec, Mapping):
                    if ('http_status' in rec and rec['http_status'] != 200) or rec.get('pending') is True or rec.get('accepted_pending') is True:
                        return 'dispatched_unknown', 'recording-reconcile-non-200-or-pending'
                rec_state = str(rec.get('state') or '').strip().lower() if isinstance(rec, Mapping) else ''
                if rec_state in ('deleted', 'erased', 'purged'):
                    return 'completed', ''
                if rec_state in ('deleting', 'pending', 'accepted', 'erasing', 'in_progress', 'in-progress'):
                    return 'dispatched_unknown', 'recording-deletion-still-pending'
                return 'quarantined', 'recording-present-after-unknown-dispatch'
            except SandboxBoundaryError as exc:
                if exc.status_code == 404:
                    return 'quarantined', 'recording-404-without-deletion-proof'
                return 'dispatched_unknown', exc.error_code
        # Grants, live connections, and control leases are ephemeral short-lived tokens; if unknown
        # after crash, quarantine for operator inspection instead of blind mutation.
        return 'quarantined', f'unknown-dispatch-requires-review:{kind}'

    def execute_claimed_erasure_job(
        self,
        comp_store: Any,
        job: Dict[str, Any],
        *,
        now: Optional[float] = None,
        metrics: Optional[Dict[str, Any]] = None,
        pg_mode: Optional[bool] = None,
    ) -> str:
        """Execute an already-claimed erasure job via the single pre-dispatch `dispatched_unknown` engine."""
        use_live_clock = now is None
        ts = self._clock() if use_live_clock else float(now)
        eff_pg = (getattr(self._runtime, '_agent_postgres_dsn', None) is not None) if pg_mode is None else bool(pg_mode)
        eff_metrics = metrics if metrics is not None else {'erasure_jobs_completed': 0, 'erasure_jobs_quarantined': 0}
        return self._execute_single_erasure_job(
            comp_store, job, now=ts, metrics=eff_metrics, pg_mode=eff_pg, use_live_clock=use_live_clock
        )

    def _execute_single_erasure_job(
        self,
        comp_store: Any,
        job: Dict[str, Any],
        *,
        now: float,
        metrics: Dict[str, Any],
        pg_mode: bool,
        use_live_clock: bool = False,
    ) -> str:
        job_id = str(job['job_id'])
        job_tid = str(job.get('tenant_id') or '')
        job_sid = str(job.get('session_id') or '')
        claim_owner = str(job['claim_owner'])
        claim_epoch = int(job['claim_epoch'])
        refs: List[Dict[str, Any]] = [dict(r) if isinstance(r, Mapping) else {'kind': 'malformed_ref', 'id': str(r), 'state': 'quarantined'} for r in (job.get('pending_refs') or [])]
        provider = self._runtime._sandbox_provider
        has_obs = isinstance(provider, SandboxObservationPort)
        try:
            sbx_store = self._runtime._get_sandbox_state_store(create=False)
        except Exception:
            sbx_store = None

        def _eff_now() -> float:
            return self._clock() if use_live_clock else now

        def _converge_binding_revoked(
            *,
            expected_binding_id: Optional[str] = None,
            expected_allocation_gen: Optional[int] = None,
            expected_adapter_kind: Optional[str] = None,
        ) -> Tuple[bool, str]:
            if sbx_store is None:
                return False, 'sandbox-state-store-unavailable'
            try:
                cur_b = sbx_store.get_binding(tenant_id=job_tid, session_id=job_sid)
                if cur_b is None:
                    return True, ''
                if expected_adapter_kind is not None and cur_b.get('adapter_kind') != expected_adapter_kind:
                    return True, ''
                if expected_binding_id is not None and str(cur_b.get('binding_id') or '') != expected_binding_id:
                    return True, ''
                if expected_allocation_gen is not None and int(cur_b.get('allocation_gen') or 0) != int(expected_allocation_gen):
                    return True, ''
                if cur_b['state'] in ('revoked', 'workspace_lost'):
                    return True, ''
                sbx_store.update_binding_state(
                    tenant_id=job_tid,
                    session_id=job_sid,
                    new_state='revoked',
                    expected_allocation_gen=cur_b['allocation_gen'],
                )
                return True, ''
            except Exception as conv_exc:
                return False, f'binding-revoke-failed:{type(conv_exc).__name__}'

        def _converge_legacy_workspace_binding() -> Tuple[bool, str]:
            if not hasattr(self._runtime, '_clear_session_sandbox_binding'):
                return True, ''
            try:
                try:
                    self._runtime._clear_session_sandbox_binding(
                        job_tid, job_sid, expected_adapter_kind='legacy_composable'
                    )
                except TypeError:
                    self._runtime._clear_session_sandbox_binding(job_tid, job_sid)
                return True, ''
            except Exception as clr_exc:
                return False, f'binding-revoke-failed:{type(clr_exc).__name__}'

        def _persist(cur_refs: List[Dict[str, Any]], *, status: Optional[str] = None, err: str = '', next_retry: Optional[float] = None, inc: bool = False) -> bool:
            kw: Dict[str, Any] = dict(
                job_id=job_id,
                claim_owner=claim_owner,
                claim_epoch=claim_epoch,
                pending_refs=cur_refs,
                status=status,
                last_error=err,
                next_retry_at=next_retry,
                increment_attempts=inc,
                # When using live clock, leave `now=None` (and forward custom `clock` if any) so the store
                # samples a fresh timestamp AFTER acquiring its transaction / FOR UPDATE write lock!
                now=None if use_live_clock else now,
            )
            if use_live_clock and self._custom_clock is not None:
                kw['clock'] = self._custom_clock
            if pg_mode:
                kw['tenant_id'] = job_tid
            return bool(comp_store.update_erasure_job_progress(**kw))

        last_err = ''
        idx = 0
        while idx < len(refs):
            ref = refs[idx]
            idx += 1
            if self._is_stopping():
                break
            kind = str(ref.get('kind') or '').strip()
            rid = str(ref.get('id') or ref.get('ref_id') or '').strip()
            if rid and 'id' not in ref:
                ref['id'] = rid
            rstate = str(ref.get('state') or 'pending')
            if rstate in ('completed', 'quarantined'):
                continue
            if not kind or not rid or kind == 'malformed_ref' or kind == 'workspace':
                # Legacy untyped `workspace` or malformed refs are quarantined rather than blindly re-dispatched.
                ref['state'] = 'quarantined'
                ref['error'] = f'untyped-or-malformed-ref:{kind}'
                last_err = ref['error']
                continue

            if kind == 'cleanup_obligation':
                if sbx_store is None or not hasattr(sbx_store, 'get_cleanup_obligation'):
                    last_err = 'sandbox-state-store-unavailable'
                    continue
                ob = sbx_store.get_cleanup_obligation(obligation_id=rid)
                if ob is None:
                    # Missing cleanup obligation MUST quarantine, NEVER silently complete!
                    ref['state'] = 'quarantined'
                    ref['error'] = 'cleanup-obligation-not-found'
                    last_err = ref['error']
                elif ob['status'] == 'completed':
                    conv_ok, conv_err = _converge_binding_revoked(
                        expected_binding_id=str(ob.get('binding_id') or '') or None,
                        expected_allocation_gen=int(ob['allocation_gen']) if ob.get('allocation_gen') is not None else None,
                    )
                    if conv_ok:
                        ref['state'] = 'completed'
                    else:
                        last_err = conv_err
                        ref['error'] = conv_err
                elif ob['status'] == 'quarantined':
                    ref['state'] = 'quarantined'
                    ref['error'] = ob.get('last_error') or 'cleanup-obligation-quarantined'
                    last_err = ref['error']
                else:
                    last_err = f'cleanup-obligation-{ob["status"]}'
                continue

            if kind == 'sqlite_wal_checkpoint':
                if hasattr(comp_store, 'checkpoint_wal_truncate') and comp_store.checkpoint_wal_truncate():
                    ref['state'] = 'completed'
                else:
                    last_err = 'sqlite-wal-checkpoint-busy'
                continue

            if kind == 'recording_blob':
                blob_store = getattr(self._runtime, '_recording_blob_store', None)
                if blob_store is None:
                    ref['state'] = 'quarantined'
                    ref['error'] = 'recording-blob-store-unavailable'
                    last_err = ref['error']
                else:
                    try:
                        if blob_store.delete_recording_blob(
                            tenant_id=job_tid,
                            session_id=job_sid,
                            recording_id=str(ref.get('recording_id') or ''),
                            storage_object_key=rid,
                        ):
                            ref['state'] = 'completed'
                        else:
                            last_err = 'recording-blob-delete-failed'
                    except Exception as exc:
                        last_err = f'recording-blob-delete:{type(exc).__name__}'
                continue

            if kind == 'local_asset':
                if rid.startswith('sqlite:') or '..' in Path(rid).parts or rid.startswith('/'):
                    ref['state'] = 'quarantined'
                    ref['error'] = 'unsafe-local-asset-ref'
                    last_err = ref['error']
                elif hasattr(comp_store, 'unlink_confined_asset'):
                    try:
                        if comp_store.unlink_confined_asset(rid):
                            ref['state'] = 'completed'
                        else:
                            last_err = 'local-asset-unlink-rejected'
                    except Exception as exc:
                        last_err = f'local-asset-unlink:{type(exc).__name__}'
                else:
                    ref['state'] = 'quarantined'
                    ref['error'] = 'local-asset-handler-unavailable'
                    last_err = ref['error']
                continue

            if kind == 'context_store':
                try:
                    self._runtime._context_store(job_tid).clear(job_sid, erase=True)
                    ref['state'] = 'completed'
                except Exception as exc:
                    last_err = f'context-store-erase:{type(exc).__name__}'
                continue

            if kind == 'computer_session':
                try:
                    ws_target = str(ref.get('workspace_id') or job.get('workspace_id') or '')
                    erase_out = comp_store.erase_session(job_sid, workspace_id=ws_target)
                    for fp in (erase_out.get('failed_disk_paths') or []):
                        refs.append(classify_failed_computer_path(fp))
                    for lrow in (erase_out.get('tracked_leases') or []):
                        lid = str(lrow.get('lease_id') or '').strip()
                        lkind = str(lrow.get('lease_kind') or '')
                        if lid and lkind in ('connection', 'live_connection', 'control_lease', 'slot_grant'):
                            refs.append({'kind': 'connection' if lkind == 'live_connection' else lkind, 'id': lid, 'state': 'pending'})
                    for rec_id in (erase_out.get('tracked_recording_ids') or erase_out.get('tracked_recordings') or []):
                        if rec_id and not str(rec_id).startswith('pending:'):
                            refs.append({'kind': 'remote_recording', 'id': str(rec_id), 'state': 'pending'})
                    ref['state'] = 'completed'
                except Exception as exc:
                    last_err = f'computer-session-erase:{type(exc).__name__}'
                continue

            if kind == 'preview_session':
                if hasattr(self._runtime, '_erase_session_preview_scope'):
                    err = self._runtime._erase_session_preview_scope(job_tid, job_sid)
                    if not err:
                        ref['state'] = 'completed'
                    else:
                        last_err = err
                else:
                    ref['state'] = 'quarantined'
                    ref['error'] = 'preview-session-handler-unavailable'
                    last_err = ref['error']
                continue

            if kind == 'delivery_session':
                if hasattr(self._runtime, '_erase_session_delivery_scope'):
                    err = self._runtime._erase_session_delivery_scope(job_tid, job_sid)
                    if not err:
                        ref['state'] = 'completed'
                    else:
                        last_err = err
                else:
                    ref['state'] = 'quarantined'
                    ref['error'] = 'delivery-session-handler-unavailable'
                    last_err = ref['error']
                continue

            if kind == 'project_session_bindings':
                if hasattr(self._runtime, '_erase_session_project_bindings_scope'):
                    err = self._runtime._erase_session_project_bindings_scope(job_tid, job_sid)
                    if not err:
                        ref['state'] = 'completed'
                    else:
                        last_err = err
                else:
                    ref['state'] = 'quarantined'
                    ref['error'] = 'project-session-handler-unavailable'
                    last_err = ref['error']
                continue

            if kind == 'sandbox_state_store':
                if sbx_store is None:
                    last_err = 'sandbox-state-store-unavailable'
                    continue
                try:
                    persisted_b = sbx_store.get_binding(tenant_id=job_tid, session_id=job_sid)
                    if hasattr(sbx_store, 'list_active_slot_grants'):
                        existing_gids = {
                            str(r.get('id') or '') for r in refs if str(r.get('kind') or '') == 'slot_grant'
                        }
                        for sg in sbx_store.list_active_slot_grants(tenant_id=job_tid, session_id=job_sid):
                            gid = str(sg.get('grant_id') or '').strip()
                            if gid and gid not in existing_gids:
                                refs.append({'kind': 'slot_grant', 'id': gid, 'state': 'pending'})
                                existing_gids.add(gid)
                    if persisted_b is None or persisted_b['state'] == 'revoked':
                        if persisted_b is None and ref.get('had_in_mem_legacy_ws'):
                            ws_mem = str(ref.get('workspace_id') or job.get('workspace_id') or '')
                            if ws_mem and self._runtime._sandbox_provider.is_configured():
                                if not any(r.get('kind') == 'workspace_legacy' and r.get('id') == ws_mem for r in refs):
                                    refs.append({'kind': 'workspace_legacy', 'id': ws_mem, 'state': 'pending'})
                                ref['state'] = 'completed'
                            else:
                                last_err = 'sandbox-provider-not-configured'
                        else:
                            ref['state'] = 'completed'
                    elif persisted_b['adapter_kind'] in ('shell_echo_provider', 'neutral_http'):
                        existing_ob = next(
                            (
                                o for o in sbx_store.list_cleanup_obligations(tenant_id=job_tid, session_id=job_sid)
                                if o['binding_id'] == persisted_b['binding_id']
                                and int(o['allocation_gen']) == int(persisted_b['allocation_gen'])
                            ),
                            None,
                        )
                        if existing_ob is not None:
                            ob_id = str(existing_ob['obligation_id'])
                            if existing_ob['status'] == 'completed':
                                conv_ok, conv_err = _converge_binding_revoked(
                                    expected_binding_id=str(persisted_b['binding_id']),
                                    expected_allocation_gen=int(persisted_b['allocation_gen']),
                                )
                                if conv_ok:
                                    ref['state'] = 'completed'
                                else:
                                    last_err = conv_err
                                    ref['error'] = conv_err
                            else:
                                if not any(r.get('kind') == 'cleanup_obligation' and r.get('id') == ob_id for r in refs):
                                    refs.append({'kind': 'cleanup_obligation', 'id': ob_id, 'state': 'pending'})
                                ref['state'] = 'completed'
                        elif not str(persisted_b.get('remote_workspace_id') or '').strip():
                            # Neutral binding in `allocating` before remote_workspace_id is recorded MUST
                            # NEVER fall through to legacy workspace deletion; keep pending for reconciliation!
                            last_err = 'neutral-binding-remote-workspace-pending'
                            ref['error'] = last_err
                        else:
                            td_status, _ = self._runtime._teardown_session_sandbox_with_handoff(job_tid, job_sid)
                            if td_status == 'destroyed':
                                conv_ok, conv_err = _converge_binding_revoked(
                                    expected_binding_id=str(persisted_b['binding_id']),
                                    expected_allocation_gen=int(persisted_b['allocation_gen']),
                                )
                                if conv_ok:
                                    ref['state'] = 'completed'
                                else:
                                    last_err = conv_err
                                    ref['error'] = conv_err
                            else:
                                created_ob = next(
                                    (
                                        o for o in sbx_store.list_cleanup_obligations(tenant_id=job_tid, session_id=job_sid)
                                        if o['binding_id'] == persisted_b['binding_id']
                                        and int(o['allocation_gen']) == int(persisted_b['allocation_gen'])
                                    ),
                                    None,
                                )
                                if created_ob is not None:
                                    ob_id = str(created_ob['obligation_id'])
                                    if not any(r.get('kind') == 'cleanup_obligation' and r.get('id') == ob_id for r in refs):
                                        refs.append({'kind': 'cleanup_obligation', 'id': ob_id, 'state': 'pending'})
                                    ref['state'] = 'completed'
                                else:
                                    last_err = f'sandbox-state-handoff-{td_status}'
                    elif persisted_b['adapter_kind'] == 'legacy_composable':
                        ws_target = str(persisted_b.get('remote_workspace_id') or job.get('workspace_id') or '')
                        if ws_target and self._runtime._sandbox_provider.is_configured():
                            if not any(r.get('kind') == 'workspace_legacy' and r.get('id') == ws_target for r in refs):
                                refs.append({'kind': 'workspace_legacy', 'id': ws_target, 'state': 'pending'})
                            ref['state'] = 'completed'
                        else:
                            last_err = 'sandbox-provider-not-configured'
                    else:
                        ref['state'] = 'quarantined'
                        ref['error'] = f'unknown-binding-adapter-kind:{persisted_b["adapter_kind"]}'
                        last_err = ref['error']
                except Exception as exc:
                    last_err = f'sandbox-state-reconcile:{type(exc).__name__}'
                continue

            if kind in REMOTE_SIDE_EFFECT_REF_KINDS:
                if rstate == 'pending_binding_revoke' and kind == 'workspace_legacy':
                    conv_ok, conv_err = _converge_legacy_workspace_binding()
                    if conv_ok:
                        ref['state'] = 'completed'
                        ref.pop('error', None)
                    else:
                        ref['error'] = conv_err
                        last_err = conv_err
                    continue
                if rstate == 'dispatched_unknown':
                    prior_disp = None
                    if hasattr(comp_store, 'get_remote_erasure_dispatch'):
                        try:
                            prior_disp = comp_store.get_remote_erasure_dispatch(
                                session_id=job_sid, ref_kind=kind, ref_id=rid, tenant_id=job_tid
                            )
                        except Exception as disp_exc:
                            # Never conflate a transient dispatch-table read failure with absence of
                            # completion proof (otherwise a subsequent remote 404 could falsely quarantine!).
                            ref['error'] = f'dispatch-lookup-failed:{type(disp_exc).__name__}'
                            last_err = ref['error']
                            continue
                    if prior_disp is not None and str(prior_disp.get('state') or '') == 'completed':
                        if kind == 'workspace_legacy':
                            conv_ok, conv_err = _converge_legacy_workspace_binding()
                            if not conv_ok:
                                ref['state'] = 'pending_binding_revoke'
                                ref['error'] = conv_err
                                last_err = conv_err
                                continue
                        ref['state'] = 'completed'
                        ref.pop('error', None)
                        continue
                    new_st, err_s = self._reconcile_dispatched_unknown_ref(ref)
                    if new_st in ('completed', 'quarantined') and hasattr(comp_store, 'update_remote_erasure_dispatch_state'):
                        try:
                            comp_store.update_remote_erasure_dispatch_state(
                                session_id=job_sid,
                                ref_kind=kind,
                                ref_id=rid,
                                state=new_st,
                                last_error=err_s,
                                tenant_id=job_tid,
                                now=_eff_now(),
                            )
                        except Exception:
                            pass
                    if new_st == 'completed' and kind == 'workspace_legacy':
                        conv_ok, conv_err = _converge_legacy_workspace_binding()
                        if not conv_ok:
                            ref['state'] = 'pending_binding_revoke'
                            ref['error'] = conv_err
                            last_err = conv_err
                            continue
                    ref['state'] = new_st
                    if err_s:
                        ref['error'] = err_s
                        last_err = err_s
                    continue
                if not provider.is_configured():
                    last_err = 'sandbox-not-configured'
                    continue
                # CRITICAL DR-09 INVARIANT:
                # 1. Fence claim ownership + expiry via `_persist(dispatched_unknown)` BEFORE reserving or touching remote
                #    so an expired/stolen worker returns `lost_claim` without poisoning dispatch guards or calling remote!
                # 2. Enforce cross-job resource-level single-dispatch reservation pinned to actual business tenant `job_tid`.
                # 3. Validate terminal completion proof on ALL 5 legacy resource types; HTTP 202 / pending / missing proof
                #    stays `dispatched_unknown` and NEVER marks `completed` or blindly re-dispatches!
                disp_attempt_id = f'disp_{secrets.token_hex(8)}'
                ref['state'] = 'dispatched_unknown'
                ref['dispatch_attempt_id'] = disp_attempt_id
                if not _persist(refs, status='retrying', err=last_err):
                    # Lost or expired claim before remote call -> abort immediately without touching remote!
                    return 'lost_claim'
                if hasattr(comp_store, 'reserve_remote_erasure_dispatch'):
                    reserved, existing_disp = comp_store.reserve_remote_erasure_dispatch(
                        session_id=job_sid,
                        ref_kind=kind,
                        ref_id=rid,
                        dispatch_attempt_id=disp_attempt_id,
                        job_id=job_id,
                        tenant_id=job_tid,
                        now=_eff_now(),
                    )
                    if not reserved and existing_disp is not None:
                        ex_state = str(existing_disp.get('state') or 'dispatched_unknown')
                        ref['dispatch_attempt_id'] = str(existing_disp.get('dispatch_attempt_id') or '')
                        if ex_state == 'completed':
                            if kind == 'workspace_legacy':
                                conv_ok, conv_err = _converge_legacy_workspace_binding()
                                if not conv_ok:
                                    ref['state'] = 'pending_binding_revoke'
                                    ref['error'] = conv_err
                                    last_err = conv_err
                                    continue
                            ref['state'] = 'completed'
                        elif ex_state == 'quarantined':
                            ref['state'] = 'quarantined'
                            ref['error'] = str(existing_disp.get('last_error') or 'already-quarantined')
                            last_err = ref['error']
                        else:
                            ref['state'] = 'dispatched_unknown'
                            new_st, err_s = self._reconcile_dispatched_unknown_ref(ref)
                            if new_st in ('completed', 'quarantined') and hasattr(comp_store, 'update_remote_erasure_dispatch_state'):
                                try:
                                    comp_store.update_remote_erasure_dispatch_state(
                                        session_id=job_sid,
                                        ref_kind=kind,
                                        ref_id=rid,
                                        state=new_st,
                                        last_error=err_s,
                                        tenant_id=job_tid,
                                        now=_eff_now(),
                                    )
                                except Exception:
                                    pass
                            if new_st == 'completed' and kind == 'workspace_legacy':
                                conv_ok, conv_err = _converge_legacy_workspace_binding()
                                if not conv_ok:
                                    ref['state'] = 'pending_binding_revoke'
                                    ref['error'] = conv_err
                                    last_err = conv_err
                                    continue
                            ref['state'] = new_st
                            if err_s:
                                ref['error'] = err_s
                                last_err = err_s
                        continue
                canonical_kind = {
                    'recording': 'remote_recording',
                    'live_connection': 'connection',
                }.get(kind, kind)
                try:
                    if kind == 'workspace_legacy':
                        cleanup_res = provider.destroy_workspace(rid)
                    elif kind in ('remote_recording', 'recording') and hasattr(provider, 'delete_recording'):
                        cleanup_res = provider.delete_recording(rid)
                    elif kind == 'slot_grant':
                        cleanup_res = provider.revoke_grant(rid)
                    elif kind in ('connection', 'live_connection') and has_obs:
                        cleanup_res = provider.revoke_live_connection(rid)  # type: ignore[union-attr]
                    elif kind == 'control_lease' and has_obs:
                        cleanup_res = provider.release_control_lease(rid)  # type: ignore[union-attr]
                    else:
                        ref['state'] = 'quarantined'
                        ref['error'] = f'unsupported-remote-handler:{kind}'
                        last_err = ref['error']
                        if hasattr(comp_store, 'update_remote_erasure_dispatch_state'):
                            try:
                                comp_store.update_remote_erasure_dispatch_state(
                                    session_id=job_sid, ref_kind=kind, ref_id=rid,
                                    state='quarantined', last_error=last_err, tenant_id=job_tid, now=_eff_now(),
                                )
                            except Exception:
                                pass
                        continue
                    # Defense-in-depth terminal proof verification (guards both HTTP adapters & custom providers).
                    emb_status = (
                        cleanup_res['http_status']
                        if isinstance(cleanup_res, Mapping) and type(cleanup_res.get('http_status')) is int
                        else 200
                    )
                    validate_legacy_cleanup_response(
                        cleanup_res,
                        http_status=emb_status,
                        resource_kind=canonical_kind,
                        resource_id=rid,
                        invalid_payload_code=f'sandbox-invalid-{canonical_kind}-cleanup-payload',
                    )
                    if hasattr(comp_store, 'update_remote_erasure_dispatch_state'):
                        try:
                            comp_store.update_remote_erasure_dispatch_state(
                                session_id=job_sid, ref_kind=kind, ref_id=rid,
                                state='completed', last_error='', tenant_id=job_tid, now=_eff_now(),
                            )
                        except Exception:
                            pass
                    if kind == 'workspace_legacy':
                        conv_ok, conv_err = _converge_legacy_workspace_binding()
                        if not conv_ok:
                            ref['state'] = 'pending_binding_revoke'
                            ref['error'] = conv_err
                            last_err = conv_err
                            continue
                    ref['state'] = 'completed'
                except SandboxBoundaryError as exc:
                    # DR-09: bare HTTP 404 without proof quarantines; HTTP 202 / pending / missing proof
                    # or transient error keeps `dispatched_unknown` for read-only reconciliation (NEVER completed!).
                    ref['error'] = f'http-404-unverified:{exc.error_code}' if exc.status_code == 404 else exc.error_code
                    last_err = ref['error']
                    if exc.status_code == 404:
                        ref['state'] = 'quarantined'
                        if hasattr(comp_store, 'update_remote_erasure_dispatch_state'):
                            try:
                                comp_store.update_remote_erasure_dispatch_state(
                                    session_id=job_sid, ref_kind=kind, ref_id=rid,
                                    state='quarantined', last_error=last_err, tenant_id=job_tid, now=_eff_now(),
                                )
                            except Exception:
                                pass
                except Exception as exc:
                    ref['error'] = type(exc).__name__
                    last_err = type(exc).__name__
                continue

            ref['state'] = 'quarantined'
            ref['error'] = f'unknown-ref-kind:{kind}'
            last_err = ref['error']

        remaining = [r for r in refs if r.get('state') != 'completed']
        if not remaining:
            if _persist([], status='completed', err='', next_retry=0.0, inc=True):
                metrics['erasure_jobs_completed'] += 1
                return 'completed'
            return 'lost_claim'
        if all(r.get('state') == 'quarantined' for r in remaining):
            if _persist(remaining, status='quarantined', err=last_err or 'erasure-refs-quarantined', next_retry=0.0, inc=True):
                metrics['erasure_jobs_quarantined'] += 1
                return 'quarantined'
            return 'lost_claim'
        backoff = _compute_backoff_seconds(int(job.get('attempts') or 1))
        if _persist(remaining, status='pending', err=last_err, next_retry=_eff_now() + backoff, inc=True):
            return 'pending'
        return 'lost_claim'

    # ── Neutral Cleanup Reconciliation: DR-09 Read-Only Receipt Polling ────

    def _verify_cleanup_authorization_chain(
        self,
        sbx_store: Any,
        ob: Mapping[str, Any],
        conn: Optional[Mapping[str, Any]],
        *,
        now: float,
    ) -> Tuple[bool, str]:
        """Verify live server-issued CleanupExecutorBinding, distinct dual-BP03 refs, BP04 admission, and connection pinning."""
        tid = str(ob.get('tenant_id') or '')
        conn_id = str(ob.get('provider_id') or '').strip()
        cb_id = str(ob.get('cleanup_binding_id') or '').strip()
        bp03_bind = str(ob.get('bp03_binding_auth_ref') or '').strip()
        bp03_eff = str(ob.get('bp03_effect_auth_ref') or '').strip()
        bp04_adm = str(ob.get('bp04_admission_ref') or '').strip()
        ob_origin = str(ob.get('endpoint_origin') or '').strip().lower()
        ob_exec = str(ob.get('executor_identity') or '').strip().lower()
        ob_ws = str(ob.get('remote_workspace_id') or '').strip()
        ob_rev = int(ob.get('connection_revision') or 0)
        ob_fence = int(ob.get('fencing_token') or 0)
        try:
            ob_gen = parse_uint64_text(ob.get('remote_generation'))
        except ValueError:
            ob_gen = 0
        if not (conn_id and cb_id and bp03_bind and bp03_eff and bp04_adm and ob_origin and ob_exec and ob_ws):
            return False, 'cleanup-authorization-incomplete'
        # Require explicit workspace scope handle matching `remote_workspace_id`!
        raw_handles = ob.get('resource_handles')
        if not isinstance(raw_handles, (list, tuple)) or f'workspace:{ob_ws}' not in raw_handles:
            return False, 'cleanup-resource-scope-mismatch'
        if bp03_bind == bp03_eff:
            return False, 'cleanup-bp03-refs-not-distinct'
        if ob_rev <= 0 or ob_gen <= 0 or ob_fence <= 0:
            return False, 'cleanup-fencing-or-generation-unknown'
        if conn is None:
            return False, 'cleanup-connection-missing'
        if int(conn.get('config_revision', conn.get('version', 0))) != ob_rev:
            return False, 'cleanup-connection-revision-mismatch'
        try:
            conn_origin = str(self._runtime._canonical_endpoint_origin(str(conn['endpoint_url']))).strip().lower()
        except Exception:
            return False, 'cleanup-connection-origin-invalid'
        if conn_origin != ob_origin:
            return False, 'cleanup-endpoint-origin-mismatch'
        conn_exec = str(conn.get('service_identity') or '').strip().lower()
        if not conn_exec or conn_exec != ob_exec:
            return False, 'cleanup-executor-identity-mismatch'
        if not hasattr(sbx_store, 'get_active_cleanup_binding'):
            return False, 'cleanup-binding-registry-unavailable'
        cb = sbx_store.get_active_cleanup_binding(
            tenant_id=tid,
            connection_id=conn_id,
            connection_revision=ob_rev,
            cleanup_binding_id=cb_id,
            now=now,
        )
        if cb is None:
            return False, 'cleanup-binding-invalid-or-revoked'
        if (
            str(cb.get('bp03_binding_auth_ref') or '').strip() != bp03_bind
            or str(cb.get('bp03_effect_auth_ref') or '').strip() != bp03_eff
            or str(cb.get('bp04_admission_ref') or '').strip() != bp04_adm
            or str(cb.get('endpoint_origin') or '').strip().lower() != ob_origin
            or str(cb.get('executor_identity') or '').strip().lower() != ob_exec
        ):
            return False, 'cleanup-binding-proof-mismatch'
        return True, ''

    def _reconcile_sandbox_cleanup_obligations(
        self,
        now: float,
        metrics: Dict[str, Any],
        *,
        explicit_now: bool = True,
    ) -> None:
        try:
            sbx_store = self._runtime._get_sandbox_state_store(create=False)
        except Exception:
            sbx_store = None
        if sbx_store is None or not hasattr(sbx_store, 'list_due_cleanup_obligations'):
            return
        try:
            obligations = sbx_store.list_due_cleanup_obligations(statuses=('pending', 'reconciling'), limit=64)
        except Exception as exc:
            metrics['errors'].append(f'cleanup-list:{type(exc).__name__}')
            return

        for ob in obligations:
            if self._is_stopping():
                break
            metrics['cleanup_obligations_checked'] += 1
            # Re-sample fresh clock per obligation when not running under deterministic explicit `now`
            cur_now = float(now) if explicit_now else float(self._clock())
            ob_id = str(ob['obligation_id'])
            status = str(ob['status'])
            tid = str(ob['tenant_id'])
            sid = str(ob['session_id'])
            conn_id = str(ob.get('provider_id') or '').strip()
            conn = sbx_store.get_connection(tenant_id=tid, connection_id=conn_id) if conn_id else None

            if status == 'pending':
                auth_ok, auth_err = self._verify_cleanup_authorization_chain(sbx_store, ob, conn, now=cur_now)
                if not auth_ok:
                    if (
                        auth_err in (
                            'cleanup-connection-revision-mismatch',
                            'cleanup-endpoint-origin-mismatch',
                            'cleanup-executor-identity-mismatch',
                            'cleanup-binding-invalid-or-revoked',
                            'cleanup-binding-proof-mismatch',
                            'cleanup-bp03-refs-not-distinct',
                            'cleanup-resource-scope-mismatch',
                        )
                        or (cur_now - float(ob.get('created_at') or cur_now)) >= self._reconcile_quarantine_seconds
                    ):
                        try:
                            sbx_store.mark_cleanup_quarantined(obligation_id=ob_id, error_code=auth_err)
                            metrics['cleanup_obligations_quarantined'] += 1
                        except SandboxStateConflictError:
                            pass
                    continue
                assert conn is not None
                try:
                    sbx_store.claim_cleanup_dispatch(obligation_id=ob_id)
                except SandboxStateConflictError as claim_exc:
                    if getattr(claim_exc, 'code', '') == 'sandbox-cleanup-binding-revoked-before-dispatch':
                        metrics['cleanup_obligations_quarantined'] += 1
                    continue
                try:
                    adapter = self._runtime._build_neutral_adapter_for_connection(tid, conn)
                    destroy_res = adapter.destroy_workspace(
                        str(ob['remote_workspace_id']),
                        expected_generation=parse_uint64_text(ob.get('remote_generation')),
                        fencing_token=int(ob['fencing_token']),
                        operation_id=ob_id,
                        cleanup_binding_id=str(ob['cleanup_binding_id']),
                        bp04_admission_ref=str(ob['bp04_admission_ref']),
                        bp03_effect_auth_ref=str(ob['bp03_effect_auth_ref']),
                    )
                    verified = self._verify_cleanup_receipt_match(ob, destroy_res)
                    updated = sbx_store.mark_cleanup_outcome(
                        obligation_id=ob_id,
                        verified_deleted=verified,
                        http_status=destroy_res.get('http_status'),
                        deletion_receipt_id=str(destroy_res.get('deletion_receipt_id') or '') if verified else '',
                        error_code='' if verified else 'cleanup-receipt-verification-failed',
                    )
                    if updated['status'] == 'completed':
                        self._finalize_binding_revoked_after_cleanup(sbx_store, tid, sid, int(ob['allocation_gen']))
                        metrics['cleanup_obligations_completed'] += 1
                    elif updated['status'] == 'quarantined':
                        metrics['cleanup_obligations_quarantined'] += 1
                except Exception as exc:
                    try:
                        sbx_store.mark_cleanup_outcome(
                            obligation_id=ob_id,
                            verified_deleted=False,
                            http_status=getattr(exc, 'status_code', None),
                            error_code=getattr(exc, 'error_code', type(exc).__name__),
                        )
                    except Exception:
                        pass
                continue

            # `reconciling`: STRICTLY READ-ONLY receipt verification — NEVER re-dispatch destroy!
            # MUST re-verify live CleanupExecutorBinding, connection revision, and endpoint origin!
            auth_ok, auth_err = self._verify_cleanup_authorization_chain(sbx_store, ob, conn, now=cur_now)
            if not auth_ok:
                if (
                    auth_err in (
                        'cleanup-connection-revision-mismatch',
                        'cleanup-endpoint-origin-mismatch',
                        'cleanup-executor-identity-mismatch',
                        'cleanup-binding-invalid-or-revoked',
                        'cleanup-binding-proof-mismatch',
                        'cleanup-resource-scope-mismatch',
                    )
                    or (cur_now - float(ob.get('updated_at') or cur_now)) >= self._reconcile_quarantine_seconds
                ):
                    try:
                        sbx_store.mark_cleanup_quarantined(obligation_id=ob_id, error_code=auth_err)
                        metrics['cleanup_obligations_quarantined'] += 1
                    except SandboxStateConflictError:
                        pass
                continue
            assert conn is not None
            try:
                adapter = self._runtime._build_neutral_adapter_for_connection(tid, conn)
                if isinstance(adapter, NeutralSandboxCleanupReceiptPort):
                    rcpt = adapter.get_cleanup_receipt(
                        str(ob['remote_workspace_id']),
                        operation_id=ob_id,
                        expected_generation=parse_uint64_text(ob.get('remote_generation')),
                        cleanup_binding_id=str(ob['cleanup_binding_id']),
                    )
                    if self._verify_cleanup_receipt_match(ob, rcpt):
                        updated = sbx_store.mark_cleanup_outcome(
                            obligation_id=ob_id,
                            verified_deleted=True,
                            http_status=int(rcpt.get('http_status') or 200),
                            deletion_receipt_id=str(rcpt['deletion_receipt_id']),
                        )
                        if updated['status'] == 'completed':
                            self._finalize_binding_revoked_after_cleanup(sbx_store, tid, sid, int(ob['allocation_gen']))
                            metrics['cleanup_obligations_completed'] += 1
                        elif updated['status'] == 'quarantined':
                            metrics['cleanup_obligations_quarantined'] += 1
                        continue
            except Exception as exc:
                metrics['errors'].append(f'cleanup-reconcile:{ob_id}:{type(exc).__name__}')

            if (cur_now - float(ob.get('created_at') or cur_now)) >= self._reconcile_quarantine_seconds:
                try:
                    sbx_store.mark_cleanup_quarantined(obligation_id=ob_id, error_code='cleanup-reconciliation-window-expired')
                    metrics['cleanup_obligations_quarantined'] += 1
                except SandboxStateConflictError:
                    pass

    @staticmethod
    def _verify_cleanup_receipt_match(ob: Mapping[str, Any], receipt: Mapping[str, Any]) -> bool:
        """Verify full DR-09 receipt tuple with strict string types (rejects bool/int/whitespace padding)."""
        if not isinstance(receipt, Mapping):
            return False
        if receipt.get('verified_deleted') is not True:
            return False
        if receipt.get('http_status') not in (200, 204):
            return False

        def _exact_str(val: Any) -> str:
            return val if (type(val) is str and bool(val) and val == val.strip()) else ''

        receipt_id = _exact_str(receipt.get('deletion_receipt_id'))
        if not receipt_id:
            return False
        rcpt_op = _exact_str(receipt.get('operation_id'))
        if not rcpt_op or rcpt_op != _exact_str(ob.get('obligation_id')):
            return False
        exp_ws = _exact_str(ob.get('remote_workspace_id'))
        rcpt_ws = _exact_str(receipt.get('remote_workspace_id'))
        if not exp_ws or rcpt_ws != exp_ws:
            return False
        exp_cb = _exact_str(ob.get('cleanup_binding_id'))
        rcpt_cb = _exact_str(receipt.get('cleanup_binding_id'))
        if not exp_cb or rcpt_cb != exp_cb:
            return False
        try:
            exp_gen = parse_uint64_text(ob.get('remote_generation'))
            rcpt_gen = parse_uint64_text(receipt.get('remote_generation'))
        except ValueError:
            return False
        if exp_gen <= 0 or rcpt_gen != exp_gen:
            return False
        raw_exp_fence = ob.get('fencing_token')
        raw_rcpt_fence = receipt.get('fencing_token')
        if type(raw_exp_fence) is not int or raw_exp_fence <= 0:
            return False
        if type(raw_rcpt_fence) is not int or raw_rcpt_fence != raw_exp_fence:
            return False
        exp_exec = _exact_str(ob.get('executor_identity')).lower()
        rcpt_exec = _exact_str(receipt.get('executor_identity')).lower()
        if not exp_exec or rcpt_exec != exp_exec:
            return False
        return True

    @staticmethod
    def _finalize_binding_revoked_after_cleanup(sbx_store: Any, tenant_id: str, session_id: str, allocation_gen: int) -> None:
        try:
            b = sbx_store.get_binding(tenant_id=tenant_id, session_id=session_id)
            if b is not None and b['state'] == 'draining' and int(b['allocation_gen']) == int(allocation_gen):
                sbx_store.update_binding_state(
                    tenant_id=tenant_id,
                    session_id=session_id,
                    new_state='revoked',
                    expected_allocation_gen=allocation_gen,
                )
        except Exception:
            pass

    # ── Idle Workspace Hibernation: Cross-Replica Safe Reaping ─────────────

    def _has_active_external_session_work(self, tenant_id: str, session_id: str, *, now: float) -> bool:
        """Pre-dispatch active-work check across turns, computer leases/takeover, recordings, and slot grants."""
        # 1. Check persisted active turn lease (works across processes even if runner is not cached locally!)
        try:
            with self._runtime._registry_lock:
                runner = self._runtime._agent_runners.get(tenant_id)
            sess_store = getattr(runner, '_store', None) if runner is not None else None
            if sess_store is not None and hasattr(sess_store, 'has_active_turn_lease'):
                if sess_store.has_active_turn_lease(session_id, now=now):
                    return True
            else:
                pg_dsn = getattr(self._runtime, '_agent_postgres_dsn', None)
                if pg_dsn is not None:
                    from veronica.adapters.postgres_store_boundary import PostgresAgentStoreBundle
                    tmp_pg = PostgresAgentStoreBundle(pg_dsn, tenant_id)
                    try:
                        if tmp_pg.has_active_turn_lease(session_id, now=now):
                            return True
                    finally:
                        tmp_pg.close()
                else:
                    from veronica.adapters.store_boundary import AGENT_SESSION_STORE_FILENAME, SqliteAgentStoreBundle
                    sess_db_path = self._runtime._tenants_root / tenant_id / 'agent' / AGENT_SESSION_STORE_FILENAME
                    if sess_db_path.is_file():
                        tmp_sq = SqliteAgentStoreBundle(sess_db_path.parent)
                        try:
                            if tmp_sq.has_active_turn_lease(session_id, now=now):
                                return True
                        finally:
                            tmp_sq.close()
        except Exception:
            return True

        # 2. Check active in-memory recordings
        key = (tenant_id, session_id)
        with self._runtime._active_recordings_lock:
            if key in self._runtime._active_recordings or key in self._runtime._recording_finalizing_keys:
                return True

        # 3. Check persistent computer leases, takeover intent, and unresolved/active recordings
        try:
            comp_store = self._runtime._get_computer_store(tenant_id)
            if comp_store.get_active_control_lease(session_id) is not None:
                return True
            if comp_store.is_takeover_intent_active(session_id):
                return True
            if hasattr(comp_store, 'list_active_leases'):
                if comp_store.list_active_leases(session_id):
                    return True
            if hasattr(comp_store, 'list_unresolved_recordings'):
                if comp_store.list_unresolved_recordings(session_id):
                    return True
        except Exception:
            return True

        # 4. Check active durable slot grants
        try:
            sbx_store = self._runtime._get_sandbox_state_store(create=False)
            if sbx_store is not None and hasattr(sbx_store, 'list_active_slot_grants'):
                grants = sbx_store.list_active_slot_grants(tenant_id=tenant_id, session_id=session_id)
                if any(g.get('expires_at') is None or float(g['expires_at']) > now for g in grants):
                    return True
        except Exception:
            return True

        return False

    def reap_idle_sandboxes(
        self,
        *,
        now: Optional[float] = None,
        idle_hibernate_seconds: float,
        limit: int = 32,
        metrics: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Hibernate idle `active` sandbox bindings safely without touching active sessions."""
        ts = self._clock() if now is None else float(now)
        out = metrics if metrics is not None else {'workspaces_hibernated': 0, 'workspaces_skipped': 0, 'errors': []}
        threshold = float(idle_hibernate_seconds)
        if threshold <= 0.0:
            return out
        try:
            sbx_store = self._runtime._get_sandbox_state_store(create=False)
        except Exception:
            sbx_store = None
        if sbx_store is None or not hasattr(sbx_store, 'list_idle_active_bindings'):
            return out
        idle_before = ts - threshold
        candidates = sbx_store.list_idle_active_bindings(idle_before_ts=idle_before, limit=limit)
        for binding in candidates:
            if self._is_stopping():
                break
            tid = str(binding['tenant_id'])
            sid = str(binding['session_id'])
            try:
                hibernated = self._runtime._hibernate_binding_internal(
                    tid,
                    sid,
                    binding=binding,
                    idle_before_ts=idle_before,
                    now=ts,
                    active_work_checker=lambda _t=tid, _s=sid, _n=ts: self._has_active_external_session_work(_t, _s, now=_n),
                )
                if hibernated:
                    out['workspaces_hibernated'] += 1
                else:
                    out['workspaces_skipped'] += 1
            except (SandboxStateConflictError, SandboxOperationFrozenError):
                out['workspaces_skipped'] += 1
            except Exception as exc:
                out['workspaces_skipped'] += 1
                out['errors'].append(f'hibernate:{tid}:{sid}:{type(exc).__name__}')
        return out
