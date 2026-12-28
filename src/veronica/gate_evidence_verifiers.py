"""Automated r36 post-integration Gate evidence verifiers (CT724–CT727).

Pure Python 3.9+ standard library, zero third-party dependencies, zero test imports.
Emits deterministic, tamper-evident `veronica-r36-gate-evidence-v1` candidate evidence
bundles bound to `KernelBaselineRevision.kernel_baseline_digest` for:
  - `SecurityGate` (CT724)
  - `ReliabilityGate` (CT725)
  - `CompatibilityEvolutionGate` (CT726)

Honesty boundary (r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`):
  Local/CI candidate evidence bundles NEVER constitute formal Gate approval, public
  activation, or production traffic authorization (`prototype_only: true`,
  `formal_gate_passed: false`, and all 8 subject maturity flags preserved unchanged).
"""

from __future__ import annotations

import contextlib
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import socket
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import time
import types
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple
from urllib import error as urlerror, request as urlrequest

from veronica.adapters.http_boundary import (
    HttpAdapterRequest,
    MultiTenantAsgiAdapter,
    build_openapi_schema,
)
from veronica.adapters.llm_provider_boundary import DeterministicStubLlmAdapter
from veronica.adapters.mcp_server_boundary import JSONRPC_GOVERNANCE_DENIED
from veronica.adapters.postgres_store_boundary import (
    PostgresAgentStoreBundle,
    _is_stale_connection_error,
)
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.dependency_lock_verifier import (
    collect_dependency_lock_baseline,
    verify_lock_baseline_report,
    verify_runtime_candidate_lock,
)
from veronica.governed_agent_runner import (
    AGENT_STORE_FILENAMES,
    verify_agent_audit_snapshot,
)
from veronica.kernel_freeze_chain import (
    _honest_maturity,
    build_kernel_baseline_revision,
    evaluate_kernel_freeze_chain,
    verify_kernel_freeze_chain_report,
)
from veronica.module_host import GovernedModuleHost
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.reproducible_check import verify_reproducible_without_git
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    WorkOrderMetadataCorruptedError,
    verify_module_audit_snapshot,
)
from veronica.workbench_ui import WORKBENCH_CSP, render_workbench_html


GATE_EVIDENCE_FORMAT = 'veronica-r36-gate-evidence-v1'
GATE_EVIDENCE_SUBJECT_BRANCH = 'KernelBaselineRevision'
SUPPORTED_EVIDENCE_GATES: Tuple[str, ...] = (
    'SecurityGate',
    'ReliabilityGate',
    'CompatibilityEvolutionGate',
)
MAX_JSON_INT_STR_DIGITS = 4300

_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}\Z')
_CHECK_ID_RE = re.compile(r'^[A-Z]{2,8}-[0-9]{2,3}\Z')
_EVIDENCE_BODY_KEYS = frozenset((
    'format',
    'gate_name',
    'subject_branch',
    'kernel_baseline_digest',
    'checks',
    'check_count',
    'passed_count',
    'failed_count',
    'all_checks_passed',
    'prototype_only',
    'formal_gate_passed',
    'maturity',
))
_CHECK_ENTRY_KEYS = frozenset(('check_id', 'domain', 'passed', 'detail'))
_TEST_IMPORT_RE = re.compile(r'(^|\s)(import|from)\s+(unittest|pytest|test_)')
_REAL_SECRET_PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
    ('openai_or_deepseek_key', re.compile(r'\bsk-[A-Za-z0-9]{24,}\b')),
    ('aws_access_key', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('github_pat', re.compile(r'\bghp_[A-Za-z0-9]{30,}\b')),
    ('private_key_block', re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')),
)


MAX_EVIDENCE_FILE_BYTES = 16 * 1024 * 1024


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _canonical_digest(obj: Any) -> str:
    payload = json.dumps(
        obj,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False,
        allow_nan=False,
    ).encode('utf-8')
    return 'sha256:' + hashlib.sha256(payload).hexdigest()


def _strict_no_duplicate_keys(pairs: List[Tuple[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f'gate-evidence-duplicate-json-key:{k}')
        out[k] = v
    return out


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f'gate-evidence-non-finite-json-constant:{token}')


def _bounded_parse_int(raw: str) -> int:
    digits = raw[1:] if raw.startswith('-') else raw
    if len(digits) > MAX_JSON_INT_STR_DIGITS:
        raise ValueError(f'gate-evidence-json-integer-digits-exceeded:{len(digits)}')
    return int(raw)


def load_gate_evidence_file(path: Path) -> Any:
    """Strictly load a gate evidence JSON file (no symlinks, regular file only, RFC 8259 strict)."""
    target = Path(path)
    if target.is_symlink():
        raise ValueError('gate-evidence-file-symlink-rejected')
    flags = os.O_RDONLY
    if hasattr(os, 'O_NOFOLLOW'):
        flags |= os.O_NOFOLLOW
    if hasattr(os, 'O_NONBLOCK'):
        flags |= os.O_NONBLOCK
    try:
        fd = os.open(str(target), flags)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.EMLINK):
            raise ValueError('gate-evidence-file-symlink-rejected') from exc
        if exc.errno == errno.EISDIR:
            raise ValueError('gate-evidence-file-must-be-regular') from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError('gate-evidence-file-must-be-regular')
        if st.st_size > MAX_EVIDENCE_FILE_BYTES:
            raise ValueError('gate-evidence-file-too-large')
        chunks: List[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_EVIDENCE_FILE_BYTES:
                raise ValueError('gate-evidence-file-too-large')
            chunks.append(chunk)
        raw_text = b''.join(chunks).decode('utf-8')
    finally:
        os.close(fd)
    return json.loads(
        raw_text,
        object_pairs_hook=_strict_no_duplicate_keys,
        parse_constant=_reject_non_finite_constant,
        parse_int=_bounded_parse_int,
    )


def validate_gate_evidence_output_path(path: Path) -> None:
    """Fail fast on symlinked or non-regular output targets before running probes."""
    target = Path(path)
    if target.is_symlink():
        raise ValueError('gate-evidence-output-symlink-rejected')
    if target.parent.is_symlink():
        raise ValueError('gate-evidence-output-parent-symlink-rejected')
    try:
        st = os.lstat(str(target))
    except FileNotFoundError:
        return
    if stat.S_ISLNK(st.st_mode):
        raise ValueError('gate-evidence-output-symlink-rejected')
    if not stat.S_ISREG(st.st_mode):
        raise ValueError('gate-evidence-output-must-be-regular')


def write_gate_evidence_file(path: Path, encoded_json: str) -> None:
    """Write a gate evidence JSON file rejecting symlinks and non-regular files."""
    target = Path(path)
    validate_gate_evidence_output_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, 'O_NOFOLLOW'):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(str(target), flags, 0o644)
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.EMLINK):
            raise ValueError('gate-evidence-output-symlink-rejected') from exc
        if exc.errno == errno.EISDIR:
            raise ValueError('gate-evidence-output-must-be-regular') from exc
        raise
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError('gate-evidence-output-must-be-regular')
        data = (encoded_json + '\n').encode('utf-8')
        view = memoryview(data)
        written = 0
        while written < len(data):
            n = os.write(fd, view[written:])
            if n <= 0:
                raise OSError('short write while writing gate evidence file')
            written += n
    finally:
        os.close(fd)


@contextlib.contextmanager
def _hermetic_probe_env() -> Iterator[None]:
    saved = {k: v for k, v in os.environ.items() if k.startswith('VERONICA_')}
    try:
        for k in list(saved.keys()):
            os.environ.pop(k, None)
        yield
    finally:
        for k in list(os.environ.keys()):
            if k.startswith('VERONICA_') and k not in saved:
                os.environ.pop(k, None)
        for k, prev in saved.items():
            os.environ[k] = prev


def _build_evidence_bundle(
    gate_name: str,
    kernel_baseline_digest: str,
    checks: List[Dict[str, Any]],
) -> dict:
    _require(gate_name in SUPPORTED_EVIDENCE_GATES, f'gate-evidence-unsupported-gate:{gate_name}')
    _require(
        type(kernel_baseline_digest) is str and _SHA256_RE.fullmatch(kernel_baseline_digest) is not None,
        'gate-evidence-invalid-baseline-digest',
    )
    _require(len(checks) > 0, 'gate-evidence-empty-checks')
    passed_count = sum(1 for c in checks if c['passed'] is True)
    failed_count = len(checks) - passed_count
    body = {
        'format': GATE_EVIDENCE_FORMAT,
        'gate_name': gate_name,
        'subject_branch': GATE_EVIDENCE_SUBJECT_BRANCH,
        'kernel_baseline_digest': kernel_baseline_digest,
        'checks': checks,
        'check_count': len(checks),
        'passed_count': passed_count,
        'failed_count': failed_count,
        'all_checks_passed': (failed_count == 0 and len(checks) > 0),
        'prototype_only': True,
        'formal_gate_passed': False,
        'maturity': _honest_maturity(),
    }
    return {**body, 'evidence_digest': _canonical_digest(body)}


def verify_gate_evidence_bundle(
    bundle: Any,
    *,
    expected_gate_name: Optional[str] = None,
) -> dict:
    """Offline fail-closed verification of a `veronica-r36-gate-evidence-v1` document."""
    if expected_gate_name is not None:
        _require(
            type(expected_gate_name) is str and expected_gate_name in SUPPORTED_EVIDENCE_GATES,
            'gate-evidence-unsupported-expected-gate',
        )
    _require(type(bundle) is dict, 'gate-evidence-must-be-object')
    _require('evidence_digest' in bundle, 'gate-evidence-missing-digest')
    claimed = bundle['evidence_digest']
    _require(type(claimed) is str and _SHA256_RE.fullmatch(claimed) is not None, 'gate-evidence-invalid-digest-format')

    body = {k: v for k, v in bundle.items() if k != 'evidence_digest'}
    _require(set(body.keys()) == _EVIDENCE_BODY_KEYS, 'gate-evidence-unexpected-or-missing-keys')
    _require(type(body['format']) is str and body['format'] == GATE_EVIDENCE_FORMAT, 'gate-evidence-format-mismatch')
    _require(type(body['gate_name']) is str and body['gate_name'] in SUPPORTED_EVIDENCE_GATES, 'gate-evidence-unsupported-gate')
    if expected_gate_name is not None:
        _require(body['gate_name'] == expected_gate_name, 'gate-evidence-gate-name-mismatch')
    _require(
        type(body['subject_branch']) is str and body['subject_branch'] == GATE_EVIDENCE_SUBJECT_BRANCH,
        'gate-evidence-subject-branch-mismatch',
    )
    _require(
        type(body['kernel_baseline_digest']) is str
        and _SHA256_RE.fullmatch(body['kernel_baseline_digest']) is not None,
        'gate-evidence-invalid-baseline-digest',
    )
    _require(body['prototype_only'] is True, 'gate-evidence-prototype-only-must-be-true')
    _require(body['formal_gate_passed'] is False, 'gate-evidence-formal-gate-must-be-false')

    mat = body['maturity']
    expected_mat = _honest_maturity()
    _require(type(mat) is dict and set(mat.keys()) == set(expected_mat.keys()), 'gate-evidence-maturity-keys-invalid')
    for mk, mv in expected_mat.items():
        _require(type(mat[mk]) is type(mv) and mat[mk] == mv, f'gate-evidence-maturity-mismatch:{mk}')

    checks = body['checks']
    _require(type(checks) is list and len(checks) > 0, 'gate-evidence-checks-invalid')
    seen_ids = set()
    calc_passed = 0
    for item in checks:
        _require(type(item) is dict and set(item.keys()) == _CHECK_ENTRY_KEYS, 'gate-evidence-check-entry-keys-invalid')
        cid = item['check_id']
        _require(type(cid) is str and _CHECK_ID_RE.fullmatch(cid) is not None, 'gate-evidence-check-id-invalid')
        _require(cid not in seen_ids, f'gate-evidence-duplicate-check-id:{cid}')
        seen_ids.add(cid)
        _require(type(item['domain']) is str and bool(item['domain'].strip()), 'gate-evidence-check-domain-invalid')
        _require(type(item['passed']) is bool, 'gate-evidence-check-passed-must-be-bool')
        _require(type(item['detail']) is str and bool(item['detail'].strip()), 'gate-evidence-check-detail-invalid')
        if item['passed']:
            calc_passed += 1

    calc_failed = len(checks) - calc_passed
    _require(type(body['check_count']) is int and body['check_count'] == len(checks), 'gate-evidence-check-count-mismatch')
    _require(type(body['passed_count']) is int and body['passed_count'] == calc_passed, 'gate-evidence-passed-count-mismatch')
    _require(type(body['failed_count']) is int and body['failed_count'] == calc_failed, 'gate-evidence-failed-count-mismatch')
    _require(
        type(body['all_checks_passed']) is bool and body['all_checks_passed'] == (calc_failed == 0),
        'gate-evidence-all-passed-mismatch',
    )

    recomputed = _canonical_digest(body)
    _require(recomputed == claimed, 'gate-evidence-digest-mismatch')
    return {
        'verified': True,
        'format': GATE_EVIDENCE_FORMAT,
        'gate_name': body['gate_name'],
        'kernel_baseline_digest': body['kernel_baseline_digest'],
        'check_count': len(checks),
        'passed_count': calc_passed,
        'failed_count': calc_failed,
        'all_checks_passed': body['all_checks_passed'],
        'evidence_digest': claimed,
        'prototype_only': True,
        'formal_gate_passed': False,
    }


def _run_check(check_id: str, domain: str, fn: Callable[[], str]) -> Dict[str, Any]:
    try:
        detail = fn()
        return {'check_id': check_id, 'domain': domain, 'passed': True, 'detail': detail}
    except Exception as exc:
        return {'check_id': check_id, 'domain': domain, 'passed': False, 'detail': f'failed:{type(exc).__name__}:{exc}'}


def _asgi_call_sync(
    app: MultiTenantAsgiAdapter,
    method: str,
    path: str,
    *,
    headers: Tuple[Tuple[str, str], ...] = (),
    body: bytes = b'',
) -> Tuple[int, Any]:
    req = HttpAdapterRequest(method=method, path=path, headers=headers, body=body)
    resp = app.handle_request(req)
    parsed = json.loads(resp.body.decode('utf-8')) if resp.body else None
    return resp.status_code, parsed


def run_security_gate_evidence(repo_root: Path) -> dict:
    """Execute 10 live negative security checks and emit a `SecurityGate` evidence bundle."""
    resolved_root = Path(repo_root).resolve(strict=True)
    baseline = build_kernel_baseline_revision(resolved_root)
    kernel_digest = baseline['kernel_baseline_digest']
    modules_root = resolved_root / 'modules'

    secret_a = 'veronica-secgate-secret-a-0123456789abcdef'
    secret_b = 'veronica-secgate-secret-b-fedcba9876543210'

    checks: List[Dict[str, Any]] = []
    stub_llm = DeterministicStubLlmAdapter(provider_id='veronica-stub-llm')

    with _hermetic_probe_env(), TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)

        # SEC-01: Tenant & principal isolation + missing auth rejection
        def _sec01() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'sec01', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                st_401, _ = _asgi_call_sync(app, 'GET', '/v1/tenants/t-a/workorders')
                _require(st_401 == 401, f'expected 401 got {st_401}')
                st_ct, _ = _asgi_call_sync(
                    app, 'GET', '/v1/tenants/t-victim/workorders',
                    headers=(('X-Veronica-Tenant-Id', 't-a'), ('X-Veronica-Principal-Id', 'p-1')),
                )
                _require(st_ct == 403, f'expected 403 cross-tenant got {st_ct}')
                rt.issue_agent_grant(
                    't-a', 'p-1', 't-a',
                    {'grant_id': 'g-iso', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 50, 'max_tokens_per_call': 20},
                )
                grants_p2 = rt.list_agent_grants('t-a', 'p-2', 't-a')
                _require(grants_p2['grant_count'] == 0, 'cross-principal grant leaked')
                return 'missing-headers-401,cross-tenant-403,cross-principal-zero-leak'
            finally:
                rt.close()

        checks.append(_run_check('SEC-01', 'tenant_and_principal_isolation', _sec01))

        # SEC-02: HMAC tamper, replay, timestamp expiry, and dual-secret rotation revocation
        def _sec02() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'sec02', modules_root=modules_root, llm_provider=stub_llm)
            try:
                v_a = InterserviceAuthVerifier(secret_a)
                app_a = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(v_a))
                path = '/v1/tenants/t-h/workorders'
                extra = {'X-Veronica-Tenant-Id': 't-h', 'X-Veronica-Principal-Id': 'p-h'}
                hdrs = sign_interservice_headers(secret_a, 'GET', path, b'', extra_headers=extra)
                pairs = tuple(hdrs.items())
                st_ok, _ = _asgi_call_sync(app_a, 'GET', path, headers=pairs)
                _require(st_ok == 200, f'expected 200 got {st_ok}')
                st_rep, body_rep = _asgi_call_sync(app_a, 'GET', path, headers=pairs)
                _require(st_rep == 401 and body_rep.get('error') == 'auth-nonce-replayed', f'expected 401 replay got {st_rep} {body_rep}')
                fresh_tamper = sign_interservice_headers(secret_a, 'GET', path, b'', extra_headers=extra)
                fresh_tamper['X-Veronica-Signature'] = 'sha256:' + '0' * 64
                st_tam, body_tam = _asgi_call_sync(app_a, 'GET', path, headers=tuple(fresh_tamper.items()))
                _require(st_tam == 401 and body_tam.get('error') == 'auth-signature-invalid', f'expected 401 tamper got {st_tam} {body_tam}')
                expired_hdrs = sign_interservice_headers(
                    secret_a, 'GET', path, b'',
                    now=int(time.time()) - 300,
                    extra_headers=extra,
                )
                st_exp, body_exp = _asgi_call_sync(app_a, 'GET', path, headers=tuple(expired_hdrs.items()))
                _require(st_exp == 401 and body_exp.get('error') == 'auth-timestamp-expired', f'expected 401 expired got {st_exp} {body_exp}')
                v_dual = InterserviceAuthVerifier(secret_b, previous_secret=secret_a)
                app_dual = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(v_dual))
                hdrs_dual_a = sign_interservice_headers(secret_a, 'GET', path, b'', extra_headers=extra)
                hdrs_dual_b = sign_interservice_headers(secret_b, 'GET', path, b'', extra_headers=extra)
                st_da, _ = _asgi_call_sync(app_dual, 'GET', path, headers=tuple(hdrs_dual_a.items()))
                st_db, _ = _asgi_call_sync(app_dual, 'GET', path, headers=tuple(hdrs_dual_b.items()))
                _require(st_da == 200 and st_db == 200, f'expected 200 dual-secret overlap got {st_da}/{st_db}')
                v_b = InterserviceAuthVerifier(secret_b)
                app_b = MultiTenantAsgiAdapter(rt, signature_verifier=HmacSignatureAdapter(v_b))
                hdrs_old = sign_interservice_headers(secret_a, 'GET', path, b'', extra_headers=extra)
                st_old, body_old = _asgi_call_sync(app_b, 'GET', path, headers=tuple(hdrs_old.items()))
                _require(st_old == 401 and body_old.get('error') == 'auth-signature-invalid', f'expected 401 old secret got {st_old} {body_old}')
                return 'hmac-valid-200,replay-401,tamper-401,expired-401,dual-secret-200,rotated-old-secret-401'
            finally:
                rt.close()

        checks.append(_run_check('SEC-02', 'hmac_anti_tamper_replay_and_rotation', _sec02))

        # SEC-03: RBAC default-deny separation of duties
        def _sec03() -> str:
            rbac = StaticTenantRbacPolicy({
                't-rbac': {
                    'admin': ('tenant_admin',),
                    'agent': ('agent_operator',),
                    'auditor': ('auditor',),
                }
            })
            rt = MultiTenantPlatformRuntime(tmp_root / 'sec03', modules_root=modules_root, llm_provider=stub_llm, rbac_policy=rbac)
            try:
                app = MultiTenantAsgiAdapter(rt)
                grant_b = json.dumps({
                    'grant_id': 'g-rbac', 'principal_id': 'agent',
                    'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 100, 'max_tokens_per_call': 30,
                }).encode('utf-8')
                st_ag, _ = _asgi_call_sync(
                    app, 'POST', '/v1/tenants/t-rbac/agent/grants',
                    headers=(('X-Veronica-Tenant-Id', 't-rbac'), ('X-Veronica-Principal-Id', 'agent')),
                    body=grant_b,
                )
                _require(st_ag == 403, f'expected 403 agent grant write got {st_ag}')
                st_adm, _ = _asgi_call_sync(
                    app, 'POST', '/v1/tenants/t-rbac/agent/grants',
                    headers=(('X-Veronica-Tenant-Id', 't-rbac'), ('X-Veronica-Principal-Id', 'admin')),
                    body=grant_b,
                )
                _require(st_adm == 200, f'expected 200 admin grant write got {st_adm}')
                turn_b = json.dumps({
                    'grant_id': 'g-rbac', 'work_order_id': 'wo-1', 'model': 'gpt-4o-mini',
                    'messages': [{'role': 'user', 'content': 'hi'}], 'max_tokens': 20,
                }).encode('utf-8')
                st_aud, _ = _asgi_call_sync(
                    app, 'POST', '/v1/tenants/t-rbac/agent/turns',
                    headers=(('X-Veronica-Tenant-Id', 't-rbac'), ('X-Veronica-Principal-Id', 'auditor')),
                    body=turn_b,
                )
                _require(st_aud == 403, f'expected 403 auditor turn got {st_aud}')
                st_who, who_body = _asgi_call_sync(
                    app, 'GET', '/v1/tenants/t-rbac/rbac/whoami',
                    headers=(('X-Veronica-Tenant-Id', 't-rbac'), ('X-Veronica-Principal-Id', 'stranger')),
                )
                _require(st_who == 200 and who_body['permissions'] == [], f'unexpected stranger whoami {st_who} {who_body}')
                st_unk, _ = _asgi_call_sync(
                    app, 'GET', '/v1/tenants/t-rbac/workorders',
                    headers=(('X-Veronica-Tenant-Id', 't-rbac'), ('X-Veronica-Principal-Id', 'stranger')),
                )
                _require(st_unk == 403, f'expected 403 unknown principal got {st_unk}')
                return 'default-deny-403,agent-grant-write-403,auditor-execute-403,admin-delegation-200'
            finally:
                rt.close()

        checks.append(_run_check('SEC-03', 'rbac_separation_of_duties', _sec03))

        # SEC-04: B08 workspace_search_module sandbox traversal, symlink, FIFO, and .env* guards
        def _sec04() -> str:
            outside = tmp_root / 'sec04_outside'
            outside.mkdir()
            (outside / 'normal.txt').write_text('OUTSIDE', encoding='utf-8')
            jail = tmp_root / 'sec04_jail'
            jail.mkdir()
            (jail / 'safe.txt').write_text('SAFE_CONTENT\n', encoding='utf-8')
            (jail / '.envrc').write_text('SECRET=1\n', encoding='utf-8')
            (jail / 'esc_dir').symlink_to(outside)
            if hasattr(os, 'mkfifo'):
                os.mkfifo(str(jail / 'pipe.fifo'))

            prev_env = os.environ.get('VERONICA_WORKSPACE_SEARCH_ROOT')
            host = GovernedModuleHost(tmp_root / 'sec04_host', modules_root)
            try:
                host.admit_and_activate('workspace_search_module', now=10)
                os.environ['VERONICA_WORKSPACE_SEARCH_ROOT'] = str(jail)
                lst = host.invoke_module('workspace_search_module', {'action': 'list'}, now=11)['result']
                _require(lst['entries'] == ['safe.txt'], f'unexpected entries {lst}')
                for bad_p in ('../sec04_outside/normal.txt', '.envrc', 'esc_dir/normal.txt'):
                    blocked = False
                    try:
                        host.invoke_module('workspace_search_module', {'action': 'read', 'path': bad_p}, now=12)
                    except PermissionError:
                        blocked = True
                    _require(blocked, f'path not blocked: {bad_p}')
                if hasattr(os, 'mkfifo'):
                    fifo_blocked = False
                    try:
                        host.invoke_module('workspace_search_module', {'action': 'read', 'path': 'pipe.fifo'}, now=13)
                    except PermissionError:
                        fifo_blocked = True
                    _require(fifo_blocked, 'fifo not blocked')
                return 'traversal-blocked,symlink-blocked,dotenv-blocked,fifo-nonblocking-blocked'
            finally:
                host.close()
                if prev_env is None:
                    os.environ.pop('VERONICA_WORKSPACE_SEARCH_ROOT', None)
                else:
                    os.environ['VERONICA_WORKSPACE_SEARCH_ROOT'] = prev_env

        checks.append(_run_check('SEC-04', 'b08_workspace_sandbox_guards', _sec04))

        # SEC-05: B08 json_policy_eval_module strict JSON, depth, and size guards
        def _sec05() -> str:
            host = GovernedModuleHost(tmp_root / 'sec05_host', modules_root)
            try:
                host.admit_and_activate('json_policy_eval_module', now=10)
                deep: dict = {}
                cur = deep
                for _ in range(20):
                    cur['n'] = {}
                    cur = cur['n']
                for bad_payload in (
                    {'action': 'digest', 'document': deep},
                    {'action': 'digest', 'document': {'x': 'a' * 40000}},
                    {'action': 'digest', 'document': {'x': float('nan')}},
                    {'action': 'digest', 'document': {'x': (1, 2)}},
                ):
                    rejected = False
                    try:
                        host.invoke_module('json_policy_eval_module', bad_payload, now=11)
                    except ValueError:
                        rejected = True
                    _require(rejected, 'invalid JSON policy payload not rejected')
                return 'depth-cap-enforced,size-cap-enforced,nan-and-tuple-rejected'
            finally:
                host.close()

        checks.append(_run_check('SEC-05', 'b08_json_policy_strict_bounds', _sec05))

        # SEC-06: OpenAI gateway duplicate Authorization conflict, SSE stream + invalid stream, and BP03 budget cap
        def _sec06() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'sec06', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                rt.issue_agent_grant(
                    't-oa', 'p-oa', 't-oa',
                    {'grant_id': 'g-oa', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 34, 'max_tokens_per_call': 30},
                )
                chat_path = '/v1/tenants/t-oa/openai/v1/chat/completions'
                base_hdrs = (('X-Veronica-Tenant-Id', 't-oa'), ('X-Veronica-Principal-Id', 'p-oa'))
                st_dup, _ = _asgi_call_sync(
                    app, 'POST', chat_path,
                    headers=base_hdrs + (('Authorization', 'Bearer g-oa'), ('Authorization', 'Bearer g-other')),
                    body=b'{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hi"}]}',
                )
                _require(st_dup == 400, f'expected 400 dup auth got {st_dup}')
                st_bad_str, _ = _asgi_call_sync(
                    app, 'POST', chat_path,
                    headers=base_hdrs + (('Authorization', 'Bearer g-oa'),),
                    body=b'{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hi"}],"stream":"bad"}',
                )
                _require(st_bad_str == 400, f'expected 400 invalid stream got {st_bad_str}')
                st_str = app.handle_request(
                    HttpAdapterRequest(
                        method='POST',
                        path=chat_path,
                        headers=base_hdrs + (('Authorization', 'Bearer g-oa'),),
                        body=b'{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hi"}],"max_tokens":4,"stream":true}',
                    )
                )
                _require(
                    st_str.status_code == 200 and 'chat.completion.chunk' in st_str.body.decode('utf-8'),
                    f'expected 200 sse stream got {st_str.status_code}',
                )
                st_ok, _ = _asgi_call_sync(
                    app, 'POST', chat_path,
                    headers=base_hdrs + (('Authorization', 'Bearer g-oa'),),
                    body=b'{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hi"}],"max_tokens":15}',
                )
                _require(st_ok == 200, f'expected 200 turn1 got {st_ok}')
                st_bud, _ = _asgi_call_sync(
                    app, 'POST', chat_path,
                    headers=base_hdrs + (('Authorization', 'Bearer g-oa'),),
                    body=b'{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hi"}],"max_tokens":30}',
                )
                _require(st_bud == 403, f'expected 403 budget got {st_bud}')
                return 'dup-auth-400,stream-sse-200,invalid-stream-400,bp03-budget-403'
            finally:
                rt.close()

        checks.append(_run_check('SEC-06', 'openai_gateway_protocol_and_budget', _sec06))

        # SEC-07: MCP pre-frame cross-tenant 403 & unadmitted/revoked -32003
        def _sec07() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'sec07', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                st_ct, _ = _asgi_call_sync(
                    app, 'POST', '/v1/tenants/t-victim/mcp',
                    headers=(('X-Veronica-Tenant-Id', 't-mcp'), ('X-Veronica-Principal-Id', 'p-mcp')),
                    body=b'{"jsonrpc":"2.0","method":"notifications/initialized","params":[]}',
                )
                _require(st_ct == 403, f'expected 403 pre-frame got {st_ct}')
                st_un, res_un = _asgi_call_sync(
                    app, 'POST', '/v1/tenants/t-mcp/mcp',
                    headers=(('X-Veronica-Tenant-Id', 't-mcp'), ('X-Veronica-Principal-Id', 'p-mcp')),
                    body=b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"echo_governed_module","arguments":{"message":"hi"}}}',
                )
                _require(st_un == 200 and res_un['error']['code'] == JSONRPC_GOVERNANCE_DENIED, f'unexpected {res_un}')
                rt.admit_module('t-mcp', 'p-mcp', 't-mcp', 'echo_governed_module')
                rt.revoke_module('t-mcp', 'p-mcp', 't-mcp', 'echo_governed_module')
                st_rv, res_rv = _asgi_call_sync(
                    app, 'POST', '/v1/tenants/t-mcp/mcp',
                    headers=(('X-Veronica-Tenant-Id', 't-mcp'), ('X-Veronica-Principal-Id', 'p-mcp')),
                    body=b'{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"echo_governed_module","arguments":{"message":"hi"}}}',
                )
                _require(st_rv == 200 and res_rv['error']['code'] == JSONRPC_GOVERNANCE_DENIED, f'unexpected {res_rv}')
                return 'pre-frame-cross-tenant-403,unadmitted-denied-32003,revoked-denied-32003'
            finally:
                rt.close()

        checks.append(_run_check('SEC-07', 'mcp_pre_auth_and_b08_gating', _sec07))

        # SEC-08: Workbench UI zero-CDN, strict CSP, zero client storage, zero XSS sinks
        def _sec08() -> str:
            html = render_workbench_html()
            _require(re.search(r'https?://', html, flags=re.IGNORECASE) is None, 'external URL found in /ui')
            _require("default-src 'none'" in WORKBENCH_CSP and "frame-ancestors 'none'" in WORKBENCH_CSP, 'weak CSP')
            for forbidden in ('localStorage', 'sessionStorage', 'document.cookie', 'innerHTML', 'outerHTML', 'eval('):
                _require(forbidden not in html, f'forbidden token in /ui: {forbidden}')
            return 'zero-cdn,strict-csp,zero-client-storage,zero-xss-sinks'

        checks.append(_run_check('SEC-08', 'workbench_ui_csp_and_zero_cdn', _sec08))

        # SEC-09: BP03R2 session erasure immutable tombstone + SQLite byte-level wipe
        def _sec09() -> str:
            marker = 'VERONICA_SECGATE_BP03R2_ERASE_MARKER_724'
            rt_dir = tmp_root / 'sec09'
            rt = MultiTenantPlatformRuntime(rt_dir, modules_root=modules_root, llm_provider=stub_llm)
            try:
                rt.issue_agent_grant(
                    't-er', 'p-er', 't-er',
                    {'grant_id': 'g-er', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 100, 'max_tokens_per_call': 30},
                )
                rt.create_agent_session('t-er', 'p-er', 't-er', {'session_id': 's-er', 'grant_id': 'g-er'})
                rt.execute_agent_session_turn(
                    't-er', 'p-er', 't-er', 's-er',
                    {'work_order_id': 'wo-er', 'model': 'gpt-4o-mini', 'message': marker, 'max_tokens': 20},
                )
                erased = rt.delete_agent_session('t-er', 'p-er', 't-er', 's-er', {'reason': 'sec09-check'})
                _require(erased['state'] == 'deleted' and erased['erased_message_count'] == 2, 'erasure count mismatch')
                _require(_SHA256_RE.fullmatch(erased['tombstone_digest']) is not None, 'invalid tombstone digest')
            finally:
                rt.close()
            db_bytes = (rt_dir / 'tenants' / 't-er' / 'agent' / 'bp01_agent_sessions.sqlite').read_bytes()
            _require(marker.encode('utf-8') not in db_bytes, 'erased marker survived in SQLite bytes')
            return 'bp03r2-tombstone-recorded,sqlite-secure-delete-byte-wiped'

        checks.append(_run_check('SEC-09', 'bp03r2_byte_level_erasure', _sec09))

        # SEC-10: Production source tree zero secrets & zero test imports
        def _sec10() -> str:
            scanned = 0
            for root_name in ('src/veronica', 'modules'):
                base = resolved_root / root_name
                _require(base.is_dir(), f'missing dir {root_name}')
                for path in sorted(base.rglob('*.py')):
                    if '__pycache__' in path.parts:
                        continue
                    scanned += 1
                    txt = path.read_text(encoding='utf-8')
                    _require(_TEST_IMPORT_RE.search(txt) is None, f'test import in {path.relative_to(resolved_root)}')
                    for label, pat in _REAL_SECRET_PATTERNS:
                        _require(pat.search(txt) is None, f'secret pattern {label} in {path.relative_to(resolved_root)}')
            _require(scanned > 0, 'no python source files scanned')
            return f'scanned-python-files={scanned},zero-secrets,zero-test-imports'

        checks.append(_run_check('SEC-10', 'source_hygiene_and_zero_secret_leak', _sec10))

    return _build_evidence_bundle('SecurityGate', kernel_digest, checks)


def _pick_free_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return int(s.getsockname()[1])


def _http_json_request(
    method: str,
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    body: Optional[bytes] = None,
    timeout: float = 5.0,
) -> Tuple[int, Any]:
    req = urlrequest.Request(url, data=body, method=method, headers=headers or {})
    opener = urlrequest.build_opener(urlrequest.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read()
            return int(resp.status), json.loads(raw.decode('utf-8')) if raw else None
    except urlerror.HTTPError as exc:
        try:
            raw = exc.read()
            code = int(exc.code)
        finally:
            exc.close()
        parsed = None
        if raw:
            try:
                parsed = json.loads(raw.decode('utf-8'))
            except Exception:
                parsed = raw.decode('utf-8', errors='replace')
        return code, parsed


def _wait_for_ready(port: int, proc: subprocess.Popen, *, timeout_s: float = 45.0) -> None:
    deadline = time.monotonic() + timeout_s
    last_err = 'not-ready'
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            stderr = proc.stderr.read().decode('utf-8', errors='replace') if proc.stderr else ''
            raise RuntimeError(f'server-exited-early:{proc.returncode}:{stderr[:200]}')
        try:
            st, body = _http_json_request('GET', f'http://127.0.0.1:{port}/ready', timeout=1.0)
            if st == 200 and isinstance(body, dict) and body.get('status') == 'ready':
                return
            last_err = f'status={st}'
        except Exception as exc:
            last_err = type(exc).__name__
        time.sleep(0.05)
    raise RuntimeError(f'server-ready-timeout:{last_err}')


def _terminate_process_cleanly(proc: Optional[subprocess.Popen]) -> Optional[int]:
    if proc is None:
        return None
    rc: Optional[int] = None
    try:
        if proc.poll() is None:
            try:
                proc.send_signal(signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                rc = proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
                rc = proc.wait(timeout=5.0)
        else:
            rc = proc.returncode
    finally:
        if proc.stdout is not None:
            try:
                proc.stdout.close()
            except Exception:
                pass
        if proc.stderr is not None:
            try:
                proc.stderr.close()
            except Exception:
                pass
    return rc


def run_reliability_gate_evidence(repo_root: Path) -> dict:
    """Execute 8 live reliability, concurrency, and recovery checks and emit a `ReliabilityGate` evidence bundle."""
    resolved_root = Path(repo_root).resolve(strict=True)
    baseline = build_kernel_baseline_revision(resolved_root)
    kernel_digest = baseline['kernel_baseline_digest']
    modules_root = resolved_root / 'modules'
    stub_llm = DeterministicStubLlmAdapter(provider_id='veronica-stub-llm')

    checks: List[Dict[str, Any]] = []

    with _hermetic_probe_env(), TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)

        # REL-01: Concurrent barrier BP03 budget race (strict 1x200 + 1x403, zero double-spend)
        def _rel01() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'rel01', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                rt.issue_agent_grant(
                    't-race', 'p-race', 't-race',
                    {'grant_id': 'g-race', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 30, 'max_tokens_per_call': 28},
                )
                barrier = threading.Barrier(2)
                results: List[Tuple[int, Any]] = []
                errors: List[BaseException] = []
                lock = threading.Lock()

                def _worker(idx: int) -> None:
                    try:
                        barrier.wait(timeout=5.0)
                        payload = json.dumps({
                            'grant_id': 'g-race',
                            'work_order_id': f'wo-race-{idx}',
                            'model': 'gpt-4o-mini',
                            'messages': [{'role': 'user', 'content': f'race-{idx}'}],
                            'max_tokens': 28,
                        }).encode('utf-8')
                        st, body = _asgi_call_sync(
                            app, 'POST', '/v1/tenants/t-race/agent/turns',
                            headers=(('X-Veronica-Tenant-Id', 't-race'), ('X-Veronica-Principal-Id', 'p-race')),
                            body=payload,
                        )
                        with lock:
                            results.append((st, body))
                    except Exception as exc:
                        with lock:
                            errors.append(exc)

                threads = [threading.Thread(target=_worker, args=(i,)) for i in range(2)]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join(timeout=10.0)
                    _require(not t.is_alive(), 'budget-race-thread-hung')
                if errors:
                    raise ValueError(f'budget-race-worker-error:{errors[0]!r}')
                statuses = sorted(st for st, _ in results)
                _require(statuses == [200, 403], f'expected [200, 403] got {statuses}')
                denied = [b for st, b in results if st == 403][0]
                _require(isinstance(denied, dict) and denied.get('error') == 'agent-budget-exceeded', f'unexpected 403 {denied}')
                grants = rt.list_agent_grants('t-race', 'p-race', 't-race')
                _require(grants['grant_count'] == 1, 'missing grant')
                used = grants['grants'][0]['used_tokens']
                _require(0 < used <= 30, f'budget overdrawn used={used}')
                snap = rt.get_agent_audit_snapshot('t-race', 'p-race', 't-race')
                _require(snap['completed_turn_count'] == 1, f'expected 1 turn got {snap["completed_turn_count"]}')
                return 'barrier-2-race=1x200+1x403,zero-double-spend,single-turn-committed'
            finally:
                rt.close()

        checks.append(_run_check('REL-01', 'concurrent_budget_race_fencing', _rel01))

        # REL-02: Multi-tenant concurrent work-order burst with zero cross-tenant interference
        def _rel02() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'rel02', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                tenants = ('t-b1', 't-b2', 't-b3')
                barrier = threading.Barrier(len(tenants))
                outcomes: Dict[str, int] = {}
                errors: List[BaseException] = []
                lock = threading.Lock()

                def _worker(tid: str) -> None:
                    try:
                        barrier.wait(timeout=5.0)
                        st, _ = _asgi_call_sync(
                            app, 'POST', f'/v1/tenants/{tid}/workorders/wo-1/run',
                            headers=(('X-Veronica-Tenant-Id', tid), ('X-Veronica-Principal-Id', f'p-{tid}')),
                            body=b'{}',
                        )
                        with lock:
                            outcomes[tid] = st
                    except Exception as exc:
                        with lock:
                            errors.append(exc)

                threads = [threading.Thread(target=_worker, args=(tid,)) for tid in tenants]
                for t in threads:
                    t.start()
                for t in threads:
                    t.join(timeout=15.0)
                    _require(not t.is_alive(), 'tenant-burst-thread-hung')
                if errors:
                    raise ValueError(f'tenant-burst-worker-error:{errors[0]!r}')
                _require(all(outcomes.get(tid) == 200 for tid in tenants), f'burst failures {outcomes}')
                for tid in tenants:
                    listed = rt.list_work_orders(tid, f'p-{tid}', tid)
                    _require(listed['work_orders'] == ['wo-1'], f'tenant isolation drift {tid} {listed}')
                return 'concurrent-3-tenants-200,zero-cross-tenant-interference'
            finally:
                rt.close()

        checks.append(_run_check('REL-02', 'multitenant_concurrent_isolation', _rel02))

        # REL-03: Full-state cold-restart durability across close() + fresh reopen
        def _rel03() -> str:
            data_dir = tmp_root / 'rel03'
            rt1 = MultiTenantPlatformRuntime(data_dir, modules_root=modules_root, llm_provider=stub_llm)
            try:
                rt1.run_work_order('t-cold', 'p-cold', 't-cold', 'wo-cold')
                rt1.admit_module('t-cold', 'p-cold', 't-cold', 'echo_governed_module')
                rt1.issue_agent_grant(
                    't-cold', 'p-cold', 't-cold',
                    {'grant_id': 'g-cold', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 200, 'max_tokens_per_call': 50},
                )
                rt1.create_agent_session('t-cold', 'p-cold', 't-cold', {'session_id': 's-cold', 'grant_id': 'g-cold'})
                rt1.execute_agent_session_turn(
                    't-cold', 'p-cold', 't-cold', 's-cold',
                    {'work_order_id': 'wo-cold-t1', 'model': 'gpt-4o-mini', 'message': 'persist-check', 'max_tokens': 30},
                )
                used_before = rt1.list_agent_grants('t-cold', 'p-cold', 't-cold')['grants'][0]['used_tokens']
                _require(used_before > 0, 'expected positive token spend')
            finally:
                rt1.close()

            rt2 = MultiTenantPlatformRuntime(data_dir, modules_root=modules_root, llm_provider=stub_llm)
            try:
                wos = rt2.list_work_orders('t-cold', 'p-cold', 't-cold')
                _require(wos['work_orders'] == ['wo-cold'], f'workorder lost on restart {wos}')
                mods = rt2.list_modules('t-cold', 'p-cold', 't-cold')
                active_mods = [m['module_dir'] for m in mods['modules'] if m['state'] == 'active']
                _require('echo_governed_module' in active_mods, f'module lost on restart {mods}')
                grants = rt2.list_agent_grants('t-cold', 'p-cold', 't-cold')
                _require(grants['grant_count'] == 1 and grants['grants'][0]['used_tokens'] == used_before, 'grant ledger lost on restart')
                sess = rt2.get_agent_session('t-cold', 'p-cold', 't-cold', 's-cold')
                _require(sess['state'] == 'active' and len(sess['messages']) == 2, f'session history lost {sess}')
                return 'workorders-modules-grants-sessions-survived-cold-restart'
            finally:
                rt2.close()

        checks.append(_run_check('REL-03', 'cold_restart_full_state_durability', _rel03))

        # REL-04: Live subprocess SIGKILL (-9) crash recovery & clean SIGTERM shutdown
        def _rel04() -> str:
            data_dir = tmp_root / 'rel04'
            data_dir.mkdir()
            proxy_keys = frozenset(('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy'))
            child_env = {
                k: v for k, v in os.environ.items()
                if not k.startswith('VERONICA_') and k not in proxy_keys
            }
            child_env['PYTHONPATH'] = f"{resolved_root / 'src'}:{resolved_root / 'spec' / 'contract' / 'source_inputs'}"
            child_env['PYTHONDONTWRITEBYTECODE'] = '1'
            hdrs = {'X-Veronica-Tenant-Id': 't-kill', 'X-Veronica-Principal-Id': 'p-kill', 'Content-Type': 'application/json'}

            p1: Optional[subprocess.Popen] = None
            p2: Optional[subprocess.Popen] = None
            try:
                port1 = _pick_free_loopback_port()
                p1 = subprocess.Popen(
                    [
                        sys.executable, '-B', '-m', 'veronica.cli', 'serve-multitenant',
                        '--data-dir', str(data_dir), '--host', '127.0.0.1', '--port', str(port1),
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=child_env,
                )
                _wait_for_ready(port1, p1)
                st_wo, _ = _http_json_request('POST', f'http://127.0.0.1:{port1}/v1/tenants/t-kill/workorders/wo-k1/run', headers=hdrs, body=b'{}')
                _require(st_wo == 200, f'pre-kill workorder failed {st_wo}')
                st_gr, _ = _http_json_request(
                    'POST', f'http://127.0.0.1:{port1}/v1/tenants/t-kill/agent/grants',
                    headers=hdrs,
                    body=json.dumps({
                        'grant_id': 'g-k1', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 120, 'max_tokens_per_call': 40,
                    }).encode('utf-8'),
                )
                _require(st_gr == 200, f'pre-kill grant failed {st_gr}')
                st_tn, _ = _http_json_request(
                    'POST', f'http://127.0.0.1:{port1}/v1/tenants/t-kill/agent/turns',
                    headers=hdrs,
                    body=json.dumps({
                        'grant_id': 'g-k1', 'work_order_id': 'wo-k1', 'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'sigkill-durability'}], 'max_tokens': 20,
                    }).encode('utf-8'),
                )
                _require(st_tn == 200, f'pre-kill turn failed {st_tn}')

                p1.kill()
                kill_rc = p1.wait(timeout=5.0)
                _require(kill_rc != 0, f'expected non-zero SIGKILL rc got {kill_rc}')
                _terminate_process_cleanly(p1)
                p1 = None

                port2 = _pick_free_loopback_port()
                p2 = subprocess.Popen(
                    [
                        sys.executable, '-B', '-m', 'veronica.cli', 'serve-multitenant',
                        '--data-dir', str(data_dir), '--host', '127.0.0.1', '--port', str(port2),
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    env=child_env,
                )
                _wait_for_ready(port2, p2)
                st_wos, wos_body = _http_json_request('GET', f'http://127.0.0.1:{port2}/v1/tenants/t-kill/workorders', headers=hdrs)
                _require(st_wos == 200 and wos_body['work_orders'] == ['wo-k1'], f'post-kill workorders missing {wos_body}')
                st_grs, grs_body = _http_json_request('GET', f'http://127.0.0.1:{port2}/v1/tenants/t-kill/agent/grants', headers=hdrs)
                _require(
                    st_grs == 200 and grs_body['grant_count'] == 1 and grs_body['grants'][0]['used_tokens'] > 0,
                    f'post-kill grant ledger missing {grs_body}',
                )
                sigterm_rc = _terminate_process_cleanly(p2)
                p2 = None
                _require(sigterm_rc == 0, f'expected SIGTERM exit 0 got {sigterm_rc}')
                return 'live-sigkill-recovered,ready-200,state-preserved,sigterm-exit-0'
            finally:
                _terminate_process_cleanly(p1)
                _terminate_process_cleanly(p2)

        checks.append(_run_check('REL-04', 'live_sigkill_process_recovery', _rel04))

        # REL-05: Store integrity tamper fail-closed & tenant blast-radius isolation
        def _rel05() -> str:
            data_dir = tmp_root / 'rel05'
            rt1 = MultiTenantPlatformRuntime(data_dir, modules_root=modules_root, llm_provider=stub_llm)
            try:
                rt1.run_work_order('t-bad', 'p-bad', 't-bad', 'wo-bad')
                rt1.run_work_order('t-good', 'p-good', 't-good', 'wo-good')
            finally:
                rt1.close()

            # Corrupt a SQLite store belonging only to t-bad
            bad_wo_dir = data_dir / 'tenants' / 't-bad' / 'workorders' / 'wo-bad'
            sqlite_files = sorted(bad_wo_dir.glob('*.sqlite'))
            _require(len(sqlite_files) > 0, 'no workorder sqlite files found')
            sqlite_files[0].write_bytes(b'CORRUPTED_SQLITE_BYTES_REL05')

            rt2 = MultiTenantPlatformRuntime(data_dir, modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt2)
                st_bad, _ = _asgi_call_sync(
                    app, 'GET', '/v1/tenants/t-bad/workorders/wo-bad/observation',
                    headers=(('X-Veronica-Tenant-Id', 't-bad'), ('X-Veronica-Principal-Id', 'p-bad')),
                )
                _require(st_bad == 500, f'expected 500 on corrupted store got {st_bad}')
                st_good, _ = _asgi_call_sync(
                    app, 'GET', '/v1/tenants/t-good/workorders/wo-good/observation',
                    headers=(('X-Veronica-Tenant-Id', 't-good'), ('X-Veronica-Principal-Id', 'p-good')),
                )
                _require(st_good == 200, f'expected healthy tenant 200 got {st_good}')
            finally:
                rt2.close()

            # Tampering owner metadata must fail closed on cold startup
            owner_meta = bad_wo_dir / 'workorder_owner.json'
            owner_doc = json.loads(owner_meta.read_text(encoding='utf-8'))
            owner_doc['principal_id'] = 'p-hijacked'
            owner_meta.write_text(json.dumps(owner_doc), encoding='utf-8')
            startup_blocked = False
            try:
                rt3 = MultiTenantPlatformRuntime(data_dir, modules_root=modules_root, llm_provider=stub_llm)
                rt3.close()
            except WorkOrderMetadataCorruptedError:
                startup_blocked = True
            _require(startup_blocked, 'tampered owner metadata not rejected at startup')
            return 'corrupt-tenant-500,healthy-tenant-200,tampered-owner-startup-fail-closed'

        checks.append(_run_check('REL-05', 'tamper_fail_closed_and_blast_radius', _rel05))

        # REL-06: GET /ready fail-closed 503 on unreachable PostgreSQL DSN with zero credential leakage
        def _rel06() -> str:
            secret_pw = 'VERONICA_REL06_SECRET_PG_PASS_NEVER_LEAK'
            rt_pg = MultiTenantPlatformRuntime(
                tmp_root / 'rel06',
                modules_root=modules_root,
                llm_provider=stub_llm,
                agent_postgres_dsn=f'postgresql://veronica_user:{secret_pw}@127.0.0.1:1/veronica_db',
            )
            try:
                app = MultiTenantAsgiAdapter(rt_pg)
                req = HttpAdapterRequest(method='GET', path='/ready', headers=(), body=b'')
                resp = app.handle_request(req)
                raw_text = resp.body.decode('utf-8')
                _require(resp.status_code == 503, f'expected 503 got {resp.status_code}')
                _require(secret_pw not in raw_text, 'postgres password leaked in /ready body')
                _require('veronica_user' not in raw_text, 'postgres user leaked in /ready body')
                body = json.loads(raw_text)
                pg_status = body.get('checks', {}).get('postgres')
                _require(
                    body.get('status') == 'not_ready'
                    and pg_status in ('postgres-unreachable', 'postgres-asyncpg-dependency-missing'),
                    f'unexpected /ready body {body}',
                )
                return 'unreachable-postgres-ready-503,zero-dsn-password-leak'
            finally:
                rt_pg.close()

        checks.append(_run_check('REL-06', 'readiness_fail_closed_zero_leak', _rel06))

        # REL-07: Unmodified PostgresAgentStoreBundle stale-socket recovery & advisory-lock fail-closed state machine
        def _rel07() -> str:
            class _FakeTx:
                async def __aenter__(self) -> '_FakeTx':
                    return self

                async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> bool:
                    return False

            class _FakePgConn:
                def __init__(self, fail_first: bool) -> None:
                    self.closed = False
                    self.fail_first = fail_first
                    self.calls = 0

                def is_closed(self) -> bool:
                    return self.closed

                def transaction(self) -> _FakeTx:
                    return _FakeTx()

                async def execute(self, sql: str, *args: Any) -> str:
                    return 'OK'

                async def fetch(self, sql: str, *args: Any) -> List[Any]:
                    return []

                async def fetchrow(self, sql: str, *args: Any) -> Any:
                    return None

                async def fetchval(self, sql: str, *args: Any) -> Any:
                    self.calls += 1
                    if self.fail_first and self.calls == 1:
                        self.closed = True
                        raise ConnectionResetError('simulated-pg-restart')
                    if 'pg_try_advisory_lock' in sql or 'pg_advisory_unlock' in sql:
                        return True
                    return 'ok'

                async def close(self) -> None:
                    self.closed = True

            connect_count = 0

            async def _fake_connect(*, dsn: str, timeout: float) -> _FakePgConn:
                nonlocal connect_count
                connect_count += 1
                if connect_count == 1:
                    raise ConnectionRefusedError('simulated-initial-pg-down')
                # Attempts 2 & 4 drop once on first query (depth==0 auto-reconnect); 3 & 5 stay healthy
                return _FakePgConn(fail_first=(connect_count in (2, 4)))

            fake_asyncpg = types.ModuleType('asyncpg')
            fake_asyncpg.connect = _fake_connect  # type: ignore[attr-defined]
            had_asyncpg = 'asyncpg' in sys.modules
            prev_asyncpg = sys.modules.get('asyncpg')
            sys.modules['asyncpg'] = fake_asyncpg
            bundle = PostgresAgentStoreBundle(
                'postgresql://u:REL07_SECRET_PW@127.0.0.1:5432/veronica',
                't-pg-sim',
                connect_timeout=2.0,
            )
            try:
                _require('REL07_SECRET_PW' not in repr(bundle), 'password leaked in bundle repr')
                # 0) Initial connect failure leaves bundle recoverable (not permanently _closed=True)
                init_failed = False
                try:
                    bundle._ensure_connected()
                except ConnectionRefusedError:
                    init_failed = True
                _require(init_failed and not bundle._closed, 'connect failure left bundle closed')
                # 1) Stale socket on attempt 0 outside lock (depth==0) transparently reconnects via real _ensure_connected()
                with bundle.tenant_operation_lock():
                    pass
                _require(connect_count == 3, f'expected 3 connects on lock recovery got {connect_count}')
                # 2) Idempotent read outside lock transparently reconnects on stale socket
                bundle._drop_connection()
                val = bundle._run_db_op(lambda c: c.fetchval('SELECT 1'), idempotent_read=True)
                _require(val == 'ok' and connect_count == 5, f'expected read recovery got {val}/{connect_count}')
                # 3) Connection drop while holding advisory lock (depth > 0) hits real PostgresAgentStoreBundle._ensure_connected() fail-closed
                lock_lost_caught = False
                with bundle.tenant_operation_lock():
                    bundle._conn.closed = True
                    try:
                        bundle._run_db_op(lambda c: c.fetchval('SELECT 1'), idempotent_read=True)
                    except ConnectionError as exc:
                        if str(exc) == 'postgres-advisory-lock-connection-lost':
                            lock_lost_caught = True
                _require(lock_lost_caught, 'depth>0 connection loss did not fail closed')
                # 4) Timeout & non-network OSError are NOT misclassified as stale
                _require(not _is_stale_connection_error(TimeoutError('t'), None), 'timeout misclassified as stale')
                _require(not _is_stale_connection_error(PermissionError('p'), None), 'permission error misclassified as stale')
                return 'depth0-auto-reconnect,depth1-lock-loss-fail-closed,error-classification-strict,repr-redacted'
            finally:
                bundle.close()
                if had_asyncpg:
                    sys.modules['asyncpg'] = prev_asyncpg  # type: ignore[assignment]
                else:
                    sys.modules.pop('asyncpg', None)

        checks.append(_run_check('REL-07', 'postgres_failover_and_lock_fencing_state_machine', _rel07))

        # REL-08: Repeated audit snapshot determinism & offline tamper-evident verification
        def _rel08() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'rel08', modules_root=modules_root, llm_provider=stub_llm)
            try:
                rt.admit_module('t-aud', 'p-aud', 't-aud', 'echo_governed_module')
                rt.invoke_module('t-aud', 'p-aud', 't-aud', 'echo_governed_module', {'message': 'rel08'})
                rt.issue_agent_grant(
                    't-aud', 'p-aud', 't-aud',
                    {'grant_id': 'g-aud', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 100, 'max_tokens_per_call': 30},
                )
                rt.execute_agent_turn(
                    't-aud', 'p-aud', 't-aud',
                    {
                        'grant_id': 'g-aud', 'work_order_id': 'wo-aud', 'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'audit-det'}], 'max_tokens': 20,
                    },
                )
                ag1 = rt.get_agent_audit_snapshot('t-aud', 'p-aud', 't-aud')
                ag2 = rt.get_agent_audit_snapshot('t-aud', 'p-aud', 't-aud')
                _require(ag1['agent_audit_snapshot_digest'] == ag2['agent_audit_snapshot_digest'], 'agent audit snapshot non-deterministic')
                _require(verify_agent_audit_snapshot(ag1)['verified'] is True, 'agent audit snapshot failed verify')

                md1 = rt.get_module_audit_snapshot('t-aud', 'p-aud', 't-aud')
                md2 = rt.get_module_audit_snapshot('t-aud', 'p-aud', 't-aud')
                _require(md1['module_audit_snapshot_digest'] == md2['module_audit_snapshot_digest'], 'module audit snapshot non-deterministic')
                _require(verify_module_audit_snapshot(md1)['verified'] is True, 'module audit snapshot failed verify')
                return 'agent-audit-deterministic-verified,module-audit-deterministic-verified'
            finally:
                rt.close()

        checks.append(_run_check('REL-08', 'audit_snapshot_determinism_and_integrity', _rel08))

    return _build_evidence_bundle('ReliabilityGate', kernel_digest, checks)


def _verify_go_mod_zero_dependencies(gomod_path: Path) -> None:
    """Strictly verify a Go go.mod has zero external dependencies (allowlist-only, no go.sum/BOM/symlink)."""
    target = Path(gomod_path)
    _require(not target.is_symlink(), 'go-mod-symlink-rejected')
    try:
        st = os.lstat(str(target))
    except FileNotFoundError as exc:
        raise ValueError('go-mod-missing') from exc
    _require(stat.S_ISREG(st.st_mode), 'go-mod-must-be-regular')
    gosum = target.parent / 'go.sum'
    _require(not gosum.exists() and not gosum.is_symlink(), 'go-sum-forbidden-for-zero-dep-module')
    raw = target.read_text(encoding='utf-8')
    _require(not raw.startswith('\ufeff'), 'go-mod-utf8-bom-rejected')
    seen_module = False
    seen_go = False
    allowed_directives = frozenset(('module', 'go', 'toolchain'))
    for raw_line in raw.splitlines():
        stripped = raw_line.split('//', 1)[0].strip()
        if not stripped:
            continue
        _require('(' not in stripped and ')' not in stripped, f'go-mod-block-directive-forbidden:{stripped}')
        parts = stripped.split()
        directive = parts[0]
        _require(directive in allowed_directives, f'go-mod-disallowed-directive:{directive}')
        _require(len(parts) == 2, f'go-mod-malformed-directive:{stripped}')
        if directive == 'module':
            _require(not seen_module, 'go-mod-duplicate-module-directive')
            seen_module = True
        elif directive == 'go':
            _require(not seen_go, 'go-mod-duplicate-go-directive')
            seen_go = True
    _require(seen_module and seen_go, 'go-mod-missing-module-or-go-directive')


def run_compatibility_gate_evidence(repo_root: Path) -> dict:
    """Execute 8 live protocol, contract, and evolution compatibility checks (`CompatibilityEvolutionGate`)."""
    resolved_root = Path(repo_root).resolve(strict=True)
    baseline = build_kernel_baseline_revision(resolved_root)
    kernel_digest = baseline['kernel_baseline_digest']
    modules_root = resolved_root / 'modules'
    stub_llm = DeterministicStubLlmAdapter(provider_id='veronica-stub-llm')

    checks: List[Dict[str, Any]] = []

    with _hermetic_probe_env(), TemporaryDirectory() as tmp:
        tmp_root = Path(tmp)

        # CMP-01: OpenAPI 3.1.0 schema contract stability (all original 62 + 5 delivery + 4 upload baseline paths preserved,
        # plus additive Preview/Share/Annotations/Office/Projects/Storage/Sandbox/Computer routes & maturity metadata)
        def _cmp01() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'cmp01', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                st, doc = _asgi_call_sync(app, 'GET', '/openapi.json')
                _require(st == 200 and isinstance(doc, dict), f'expected 200 openapi got {st}')
                _require(doc.get('openapi') == '3.1.0', f'unexpected openapi version {doc.get("openapi")}')
                paths = doc.get('paths')
                delivery = {'/v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts' + suffix
                            for suffix in ('', '/{revision}', '/{revision}/content', '/{revision}/preview', '/{revision}/assets/{asset_id}')}
                uploads = {'/v1/tenants/{tenant_id}/agent/sessions/{session_id}/uploads' + suffix: method
                           for suffix, method in [('', 'post'), ('/{upload_id}/chunks', 'post'),
                                                  ('/{upload_id}/complete', 'post'), ('/{upload_id}', 'delete')]}
                _require(isinstance(paths, dict) and len(set(paths) - delivery - set(uploads)) >= 62,
                         'expected at least 62 non-delivery paths')
                _require(all(m in paths.get(p, {}) for p, m in uploads.items()), 'missing upload endpoint')
                _require(all('get' in paths.get(p, {}) for p in delivery), 'missing delivery endpoint')
                _require(isinstance(doc.get('x-veronica-maturity'), dict), 'missing x-veronica-maturity')
                canonical_expected = build_openapi_schema()
                _require(_canonical_digest(doc) == _canonical_digest(canonical_expected), 'openapi runtime/schema drift')
                return f'openapi-3.1.0,paths={len(paths)},maturity-present,schema-digest-matched'
            finally:
                rt.close()

        checks.append(_run_check('CMP-01', 'openapi_3_1_contract_stability', _cmp01))

        # CMP-02: OpenAI Chat Completions & Models wire compatibility
        def _cmp02() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'cmp02', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                rt.issue_agent_grant(
                    't-cmp', 'p-cmp', 't-cmp',
                    {'grant_id': 'g-cmp', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 200, 'max_tokens_per_call': 50},
                )
                hdrs = (
                    ('X-Veronica-Tenant-Id', 't-cmp'),
                    ('X-Veronica-Principal-Id', 'p-cmp'),
                    ('Authorization', 'Bearer g-cmp'),
                )
                st_m, models_doc = _asgi_call_sync(app, 'GET', '/v1/tenants/t-cmp/openai/v1/models', headers=hdrs)
                _require(st_m == 200 and models_doc.get('object') == 'list', f'unexpected models {st_m} {models_doc}')
                model_ids = [m.get('id') for m in models_doc.get('data', [])]
                _require('gpt-4o-mini' in model_ids, f'missing allowed model {model_ids}')
                chat_req = {
                    'model': 'gpt-4o-mini',
                    'max_completion_tokens': 20,
                    'messages': [
                        {'role': 'user', 'content': 'ping'},
                        {
                            'role': 'assistant',
                            'content': '',
                            'tool_calls': [
                                {
                                    'id': 'call_1',
                                    'type': 'function',
                                    'function': {'name': 'echo_governed_module', 'arguments': '{"message":"hi"}'},
                                }
                            ],
                        },
                        {'role': 'tool', 'tool_call_id': 'call_1', 'content': '{"echo":"hi"}'},
                    ],
                }
                st_c, chat_doc = _asgi_call_sync(
                    app, 'POST', '/v1/tenants/t-cmp/openai/v1/chat/completions',
                    headers=hdrs,
                    body=json.dumps(chat_req).encode('utf-8'),
                )
                _require(st_c == 200 and chat_doc.get('object') == 'chat.completion', f'unexpected chat {st_c} {chat_doc}')
                choices = chat_doc.get('choices', [])
                _require(len(choices) == 1 and choices[0].get('message', {}).get('role') == 'assistant', f'bad choices {choices}')
                xv = chat_doc.get('x_veronica')
                _require(isinstance(xv, dict) and xv.get('grant_id') == 'g-cmp', f'missing x_veronica {xv}')
                return 'openai-models-list,chat-completion-object,max-completion-tokens,tool-roundtrip,x-veronica'
            finally:
                rt.close()

        checks.append(_run_check('CMP-02', 'openai_protocol_wire_compatibility', _cmp02))

        # CMP-03: MCP JSON-RPC 2.0 version negotiation (2025-03-26 / 2024-11-05 / fallback) & tool lifecycle
        def _cmp03() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'cmp03', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                hdrs = (('X-Veronica-Tenant-Id', 't-mcp'), ('X-Veronica-Principal-Id', 'p-mcp'))
                mcp_path = '/v1/tenants/t-mcp/mcp'
                for req_id, requested, expected in (
                    (1, '2025-11-25', '2025-11-25'),
                    (2, '2025-06-18', '2025-06-18'),
                    (3, '2025-03-26', '2025-03-26'),
                    (4, '2024-11-05', '2024-11-05'),
                    (5, '2099-01-01', '2025-11-25'),
                ):
                    st, body = _asgi_call_sync(
                        app, 'POST', mcp_path, headers=hdrs,
                        body=json.dumps({
                            'jsonrpc': '2.0', 'id': req_id, 'method': 'initialize',
                            'params': {'protocolVersion': requested, 'clientInfo': {'name': 'cmp', 'version': '1.0'}},
                        }).encode('utf-8'),
                    )
                    _require(
                        st == 200 and body.get('result', {}).get('protocolVersion') == expected,
                        f'mcp init mismatch {requested}->{body}',
                    )
                st_ping, ping_body = _asgi_call_sync(
                    app, 'POST', mcp_path, headers=hdrs,
                    body=b'{"jsonrpc":"2.0","id":4,"method":"ping"}',
                )
                _require(st_ping == 200 and ping_body.get('result') == {}, f'mcp ping failed {ping_body}')
                st_not, not_body = _asgi_call_sync(
                    app, 'POST', mcp_path, headers=hdrs,
                    body=b'{"jsonrpc":"2.0","method":"notifications/initialized"}',
                )
                _require(st_not == 202 and not_body is None, f'mcp notification expected 202 got {st_not}')
                rt.admit_module('t-mcp', 'p-mcp', 't-mcp', 'echo_governed_module')
                st_tl, tl_body = _asgi_call_sync(
                    app, 'POST', mcp_path, headers=hdrs,
                    body=b'{"jsonrpc":"2.0","id":5,"method":"tools/list"}',
                )
                tool_names = [t.get('name') for t in tl_body.get('result', {}).get('tools', [])]
                _require(st_tl == 200 and 'echo_governed_module' in tool_names, f'mcp tools/list missing {tool_names}')
                st_tc, tc_body = _asgi_call_sync(
                    app, 'POST', mcp_path, headers=hdrs,
                    body=b'{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"echo_governed_module","arguments":{"message":"cmp03"}}}',
                )
                _require(st_tc == 200 and tc_body.get('result', {}).get('isError') is False, f'mcp tools/call failed {tc_body}')
                return 'mcp-2025-03-26,mcp-2024-11-05,unknown-fallback-2025-03-26,notify-202,tools-roundtrip'
            finally:
                rt.close()

        checks.append(_run_check('CMP-03', 'mcp_version_negotiation_compatibility', _cmp03))

        # CMP-04: 3-store Agent audit snapshot backward compatibility alongside CT716 4th session store
        def _cmp04() -> str:
            expected_3 = ('bp03_agent_grant.sqlite', 'bp03r1_llm_usage_ledger.sqlite', 'bp01_agent_turn_log.sqlite')
            _require(AGENT_STORE_FILENAMES == expected_3, f'AGENT_STORE_FILENAMES mutated: {AGENT_STORE_FILENAMES}')
            rt = MultiTenantPlatformRuntime(tmp_root / 'cmp04', modules_root=modules_root, llm_provider=stub_llm)
            try:
                rt.issue_agent_grant(
                    't-s3', 'p-s3', 't-s3',
                    {'grant_id': 'g-s3', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 100, 'max_tokens_per_call': 30},
                )
                rt.create_agent_session('t-s3', 'p-s3', 't-s3', {'session_id': 's-s3', 'grant_id': 'g-s3'})
                rt.execute_agent_session_turn(
                    't-s3', 'p-s3', 't-s3', 's-s3',
                    {'work_order_id': 'wo-s3', 'model': 'gpt-4o-mini', 'message': 'compat-session', 'max_tokens': 20},
                )
                rt.delete_agent_session('t-s3', 'p-s3', 't-s3', 's-s3', {'reason': 'cmp04'})
                snap = rt.get_agent_audit_snapshot('t-s3', 'p-s3', 't-s3')
                _require(set(snap['store_sha256s'].keys()) == set(expected_3), f'unexpected store keys {snap["store_sha256s"]}')
                _require(verify_agent_audit_snapshot(snap)['verified'] is True, 'agent audit verify failed')
                return 'agent-3-store-contract-preserved-alongside-ct716-session-store'
            finally:
                rt.close()

        checks.append(_run_check('CMP-04', 'agent_3store_audit_backward_compatibility', _cmp04))

        # CMP-05: B08 module manifest schema & dependency closure across all 4 canonical modules
        def _cmp05() -> str:
            canonical_mods = (
                'echo_governed_module',
                'audit_summary_module',
                'workspace_search_module',
                'json_policy_eval_module',
            )
            host = GovernedModuleHost(tmp_root / 'cmp05_host', modules_root)
            try:
                # audit_summary_module depends on echo_governed_module -> MUST fail closed before dependency is admitted
                dep_blocked = False
                try:
                    host.admit_and_activate('audit_summary_module', now=10)
                except PermissionError as exc:
                    dep_blocked = 'module-dependency-not-active' in str(exc)
                _require(dep_blocked, 'audit_summary_module admitted without dependency')

                for idx, mod_name in enumerate(canonical_mods, start=20):
                    rec = host.admit_and_activate(mod_name, now=idx)
                    _require(_SHA256_RE.fullmatch(rec['record_digest']) is not None, f'bad record digest for {mod_name}')
                res = host.invoke_module('audit_summary_module', {'entries': ['a', 'b']}, now=30)['result']
                _require(res['entry_count'] == 2 and _SHA256_RE.fullmatch(res['summary_digest']) is not None, f'bad summary {res}')
                return f'canonical-modules={len(canonical_mods)},dependency-closure-enforced,all-admitted'
            finally:
                host.close()

        checks.append(_run_check('CMP-05', 'b08_module_manifest_and_dependency_closure', _cmp05))

        # CMP-06: Dependency lock baseline + A2/A3 tri-platform candidate locks + Go zero external require
        def _cmp06() -> str:
            lb = collect_dependency_lock_baseline(resolved_root)
            _require(verify_lock_baseline_report(lb)['verified'] is True, 'lock baseline verify failed')
            _require(lb['runtime_dependency_count'] == 0, f'unlocked runtime deps: {lb["runtime_dependency_count"]}')
            a2 = verify_runtime_candidate_lock(resolved_root / 'tools' / 'runtime' / 'requirements.a2.lock.json')
            a3 = verify_runtime_candidate_lock(resolved_root / 'tools' / 'runtime' / 'requirements.a3.lock.json')
            _require(a2['verified'] is True and a3['verified'] is True, 'runtime candidate lock verify failed')
            gomod_path = resolved_root / 'tools' / 'witness_go' / 'go.mod'
            _verify_go_mod_zero_dependencies(gomod_path)
            return (
                f"pyproject-deps=0,a2-pkgs={a2['total_package_count']},"
                f"a3-pkgs={a3['total_package_count']},go-witness-deps=0"
            )

        checks.append(_run_check('CMP-06', 'dependency_locks_and_zero_dep_invariants', _cmp06))

        # CMP-07: No-.git isolated reproducible build & source-tree digest parity
        def _cmp07() -> str:
            rep = verify_reproducible_without_git(resolved_root)
            _require(rep.get('isolated_has_git') is False, 'isolated copy still has .git')
            _require(rep.get('source_tree_digest_matched') is True, 'source tree digest mismatch')
            _require(rep.get('evidence_bundle_digest_matched') is True, 'evidence bundle digest mismatch')
            _require(type(rep.get('file_count')) is int and rep['file_count'] > 0, 'invalid file count')
            return f"no-git-reproducible,source-tree-matched,evidence-bundle-matched,files={rep['file_count']}"

        checks.append(_run_check('CMP-07', 'no_git_reproducible_build_parity', _cmp07))

        # CMP-08: r36 non-circular KernelBaselineRevision & 8-Predecessor Gate-Chain contract compatibility
        def _cmp08() -> str:
            kfc = evaluate_kernel_freeze_chain(baseline, [], as_of_utc='2026-12-15T00:00:00Z')
            ver = verify_kernel_freeze_chain_report(kfc)
            _require(ver['verified'] is True, 'kernel freeze chain verify failed')
            _require(kfc['kernel_baseline']['kernel_baseline_digest'] == kernel_digest, 'baseline digest drift')
            _require(len(kfc['missing_predecessor_gates']) == 8 and len(kfc['gate_evaluations']) == 9, 'gate count drift')
            _require(
                kfc['public_activation_created'] is False
                and kfc['production_approved'] is False
                and kfc['kernel_freeze_gate_passed'] is False,
                'honesty freeze boundary violated',
            )
            return 'r36-non-circular-baseline,8-predecessors+freeze-gate,honesty-flags-preserved'

        checks.append(_run_check('CMP-08', 'r36_kernel_freeze_chain_contract_compatibility', _cmp08))

    return _build_evidence_bundle('CompatibilityEvolutionGate', kernel_digest, checks)
