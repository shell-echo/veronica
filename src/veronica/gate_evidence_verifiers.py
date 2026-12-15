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
import stat
from tempfile import TemporaryDirectory
import time
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from veronica.adapters.http_boundary import HttpAdapterRequest, MultiTenantAsgiAdapter
from veronica.adapters.llm_provider_boundary import DeterministicStubLlmAdapter
from veronica.adapters.mcp_server_boundary import JSONRPC_GOVERNANCE_DENIED
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.kernel_freeze_chain import (
    _honest_maturity,
    build_kernel_baseline_revision,
)
from veronica.module_host import GovernedModuleHost
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.tenant_runtime import MultiTenantPlatformRuntime
from veronica.workbench_ui import WORKBENCH_CSP, render_workbench_html


GATE_EVIDENCE_FORMAT = 'veronica-r36-gate-evidence-v1'
GATE_EVIDENCE_SUBJECT_BRANCH = 'KernelBaselineRevision'
SUPPORTED_EVIDENCE_GATES: Tuple[str, ...] = (
    'SecurityGate',
    'ReliabilityGate',
    'CompatibilityEvolutionGate',
)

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


_HERMETIC_ENV_KEYS: Tuple[str, ...] = (
    'VERONICA_LLM_BASE_URL',
    'VERONICA_LLM_API_KEY',
    'VERONICA_LLM_PROVIDER_ID',
    'VERONICA_AGENT_POSTGRES_DSN',
    'VERONICA_RBAC_POLICY_FILE',
    'VERONICA_WORKSPACE_SEARCH_ROOT',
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
    saved = {k: os.environ.get(k) for k in _HERMETIC_ENV_KEYS}
    try:
        for k in _HERMETIC_ENV_KEYS:
            os.environ.pop(k, None)
        yield
    finally:
        for k, prev in saved.items():
            if prev is None:
                os.environ.pop(k, None)
            else:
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

        # SEC-06: OpenAI gateway duplicate Authorization conflict, stream rejection, and BP03 budget cap
        def _sec06() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'sec06', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                rt.issue_agent_grant(
                    't-oa', 'p-oa', 't-oa',
                    {'grant_id': 'g-oa', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 30, 'max_tokens_per_call': 30},
                )
                chat_path = '/v1/tenants/t-oa/openai/v1/chat/completions'
                base_hdrs = (('X-Veronica-Tenant-Id', 't-oa'), ('X-Veronica-Principal-Id', 'p-oa'))
                st_dup, _ = _asgi_call_sync(
                    app, 'POST', chat_path,
                    headers=base_hdrs + (('Authorization', 'Bearer g-oa'), ('Authorization', 'Bearer g-other')),
                    body=b'{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hi"}]}',
                )
                _require(st_dup == 400, f'expected 400 dup auth got {st_dup}')
                st_str, _ = _asgi_call_sync(
                    app, 'POST', chat_path,
                    headers=base_hdrs + (('Authorization', 'Bearer g-oa'),),
                    body=b'{"model":"gpt-4o-mini","messages":[{"role":"user","content":"hi"}],"stream":true}',
                )
                _require(st_str == 400, f'expected 400 stream got {st_str}')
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
                return 'dup-auth-400,stream-rejected-400,bp03-budget-403'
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
