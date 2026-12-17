"""Automated r36 Production Readiness, Module Admission & Scenario Evaluation verifier (CT741).

Pure Python 3.9+ standard library, zero third-party dependencies, zero test imports.
Executes 8 hermetic, deterministic checks (`PR-01`..`PR-08`) covering governed module
admission & revocation cascade (`modules/`), end-to-end governed Agent/OpenAI/MCP/UI+RBAC
scenario evaluations, upstream r36 8+1 Ed25519 signoff integrity, live `DQ-01`..`DQ-08`
deployment qualification anchoring, self-contained governance runbook verification, and
honesty / zero-dependency boundaries.

Emits a tamper-evident `veronica-r36-production-readiness-v1` candidate dossier bound to:
  - `kernel_baseline_digest`
  - `archived_keyring_digest`
  - `archived_signed_bundle_digest`
  - `deployment_qualification_digest`
  - `module_catalog_digest`

Honesty boundary (r36 `12_EXTENSION_AND_KERNEL_FREEZE.md`):
  Local/CI production readiness candidate dossiers NEVER constitute formal
  `ModuleAdmissionGate`, `ScenarioEvaluation`, `ProductionReadiness`, public activation,
  or `ProductionApproval` (`prototype_only: true`, `formal_module_admission_passed: false`,
  `formal_scenario_evaluation_passed: false`, `formal_production_readiness_passed: false`,
  `public_activation_created: false`, `production_approved: false`, and all 8 subject
  maturity flags preserved unchanged).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
from tempfile import TemporaryDirectory
from typing import Any, Dict, List, Optional, Tuple

from veronica.adapters.http_boundary import (
    HttpAdapterRequest,
    MultiTenantAsgiAdapter,
)
from veronica.adapters.llm_provider_boundary import DeterministicStubLlmAdapter
from veronica.adapters.rbac_boundary import StaticTenantRbacPolicy
from veronica.adapters.signature_boundary import HmacSignatureAdapter
from veronica.adapters.store_boundary import AGENT_SESSION_STORE_FILENAME
from veronica.dependency_lock_verifier import _parse_pyproject_runtime_dependencies
from veronica.deployment_qualification_verifier import (
    run_deployment_qualification_verifier,
    verify_deployment_qualification_bundle,
)
from veronica.gate_evidence_verifiers import (
    _canonical_digest,
    _hermetic_probe_env,
    _run_check,
    _verify_go_mod_zero_dependencies,
    load_gate_evidence_file,
)
from veronica.governed_agent_runner import verify_agent_audit_snapshot
from veronica.kernel_freeze_chain import (
    ALL_KERNEL_FREEZE_CHAIN_GATES,
    _honest_maturity,
    _parse_utc_iso8601,
    build_kernel_baseline_revision,
    evaluate_kernel_freeze_chain,
    verify_kernel_baseline_revision,
    verify_kernel_freeze_chain_report,
)
from veronica.module_host import _honest_maturity as _module_honest_maturity
from veronica.multi_process_topology import InterserviceAuthVerifier, sign_interservice_headers
from veronica.signed_gate_bundle import (
    SIGNED_GATE_BUNDLE_FORMAT,
    _SIGNED_BUNDLE_BODY_KEYS,
    validate_keyring_separation_of_duties,
    verify_gate_keyring,
    verify_signed_gate_result,
)
from veronica.tenant_runtime import (
    MultiTenantPlatformRuntime,
    verify_audit_snapshot,
    verify_module_audit_snapshot,
)
from veronica.workbench_ui import WORKBENCH_CSP


PRODUCTION_READINESS_FORMAT = 'veronica-r36-production-readiness-v1'
PRODUCTION_READINESS_SUBJECT_BRANCH = 'ProductionReadinessSubjectRevision'
CANONICAL_MODULE_DIRS: Tuple[str, ...] = (
    'audit_summary_module',
    'echo_governed_module',
    'json_policy_eval_module',
    'workspace_search_module',
)
EXPECTED_PR_CHECK_IDS: Tuple[str, ...] = (
    'PR-01',
    'PR-02',
    'PR-03',
    'PR-04',
    'PR-05',
    'PR-06',
    'PR-07',
    'PR-08',
)

_SHA256_RE = re.compile(r'^sha256:[0-9a-f]{64}\Z')
_CHECK_ENTRY_KEYS = frozenset(('check_id', 'domain', 'passed', 'detail'))
_PR_BODY_KEYS = frozenset((
    'format',
    'subject_branch',
    'kernel_baseline_digest',
    'archived_keyring_digest',
    'archived_signed_bundle_digest',
    'deployment_qualification_digest',
    'module_catalog_digest',
    'checks',
    'check_count',
    'passed_count',
    'failed_count',
    'all_checks_passed',
    'prototype_only',
    'formal_module_admission_passed',
    'formal_scenario_evaluation_passed',
    'formal_production_readiness_passed',
    'public_activation_created',
    'production_approved',
    'maturity',
))
_PRIVATE_KEY_MARKERS: Tuple[str, ...] = (
    'BEGIN PRIVATE KEY',
    'BEGIN OPENSSH PRIVATE KEY',
    'BEGIN EC PRIVATE KEY',
    'BEGIN RSA PRIVATE KEY',
)
_O_NOFOLLOW = getattr(os, 'O_NOFOLLOW', 0)
_O_NONBLOCK = getattr(os, 'O_NONBLOCK', 0)


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def _headers_lower_map(headers: Tuple[Tuple[str, str], ...]) -> Dict[str, str]:
    return {k.lower(): v for k, v in headers}


def _assert_regular_non_symlink(path: Path, err_prefix: str) -> None:
    _require(not path.is_symlink(), f'{err_prefix}-symlink-rejected')
    try:
        st = os.lstat(str(path))
    except FileNotFoundError as exc:
        raise ValueError(f'{err_prefix}-missing') from exc
    _require(stat.S_ISREG(st.st_mode), f'{err_prefix}-not-regular-file')


def _read_regular_file_bytes_nofollow(path: Path, err_prefix: str, max_bytes: int = 1048576) -> bytes:
    """Read a regular non-symlink file using `O_RDONLY | O_NOFOLLOW | O_NONBLOCK` + `fstat`."""
    _assert_regular_non_symlink(path, err_prefix)
    flags = os.O_RDONLY | _O_NOFOLLOW | _O_NONBLOCK
    try:
        fd = os.open(str(path), flags)
    except OSError as exc:
        raise ValueError(f'{err_prefix}-open-failed') from exc
    try:
        st = os.fstat(fd)
        _require(stat.S_ISREG(st.st_mode), f'{err_prefix}-not-regular-file')
        chunks: List[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            total += len(chunk)
            _require(total <= max_bytes, f'{err_prefix}-too-large')
            chunks.append(chunk)
        return b''.join(chunks)
    finally:
        os.close(fd)


def _compute_module_catalog_digest(modules_root: Path) -> Tuple[str, List[dict]]:
    """Deterministically verify and hash all 4 canonical `modules/` manifests and entrypoints."""
    _require(modules_root.exists() and not modules_root.is_symlink() and modules_root.is_dir(), 'pr-modules-root-invalid')
    catalog_entries: List[dict] = []
    for mod_dir_name in CANONICAL_MODULE_DIRS:
        mod_dir = modules_root / mod_dir_name
        _require(mod_dir.exists() and not mod_dir.is_symlink() and mod_dir.is_dir(), f'pr-module-dir-invalid:{mod_dir_name}')
        manifest_path = mod_dir / 'manifest.json'
        _assert_regular_non_symlink(manifest_path, f'pr-module-manifest:{mod_dir_name}')
        manifest = load_gate_evidence_file(manifest_path)
        _require(type(manifest) is dict, f'pr-module-manifest-not-object:{mod_dir_name}')
        _require(manifest.get('format') == 'veronica-module-manifest-v1', f'pr-module-manifest-format:{mod_dir_name}')
        _require(manifest.get('prototype_only') is True, f'pr-module-prototype-only:{mod_dir_name}')
        claimed_manifest_digest = manifest.get('manifest_digest')
        _require(
            type(claimed_manifest_digest) is str and _SHA256_RE.fullmatch(claimed_manifest_digest) is not None,
            f'pr-module-manifest-digest-invalid:{mod_dir_name}',
        )
        manifest_body = {k: v for k, v in manifest.items() if k != 'manifest_digest'}
        _require(
            _canonical_digest(manifest_body) == claimed_manifest_digest,
            f'pr-module-manifest-digest-tampered:{mod_dir_name}',
        )

        entry_name = manifest.get('entrypoint')
        _require(
            type(entry_name) is str
            and entry_name.endswith('.py')
            and '/' not in entry_name
            and '\\' not in entry_name
            and '..' not in entry_name,
            f'pr-module-entrypoint-name-invalid:{mod_dir_name}',
        )
        entry_path = mod_dir / entry_name
        entry_bytes = _read_regular_file_bytes_nofollow(entry_path, f'pr-module-entrypoint:{mod_dir_name}')
        actual_entry_sha = 'sha256:' + hashlib.sha256(entry_bytes).hexdigest()
        _require(
            manifest.get('entrypoint_sha256') == actual_entry_sha,
            f'pr-module-entrypoint-sha-mismatch:{mod_dir_name}',
        )
        _require(
            type(manifest.get('module_id')) is str and bool(manifest['module_id'].strip()),
            f'pr-module-id-invalid:{mod_dir_name}',
        )
        _require(
            type(manifest.get('version')) is str and bool(manifest['version'].strip()),
            f'pr-module-version-invalid:{mod_dir_name}',
        )
        dep_ids = manifest.get('dependency_ids', [])
        caps = manifest.get('capabilities', [])
        _require(
            type(dep_ids) is list and all(type(x) is str for x in dep_ids),
            f'pr-module-dependencies-invalid:{mod_dir_name}',
        )
        _require(
            type(caps) is list and all(type(x) is str for x in caps),
            f'pr-module-capabilities-invalid:{mod_dir_name}',
        )
        catalog_entries.append({
            'dir_name': mod_dir_name,
            'module_id': manifest['module_id'],
            'version': manifest['version'],
            'manifest_digest': claimed_manifest_digest,
            'entrypoint_sha256': actual_entry_sha,
            'dependency_ids': list(dep_ids),
            'capabilities': list(caps),
        })
    catalog_obj = {'canonical_modules': catalog_entries}
    return _canonical_digest(catalog_obj), catalog_entries


def _verify_archived_8gate_signoff(
    resolved_root: Path,
    kernel_digest: str,
    *,
    verify_crypto: Optional[bool] = None,
) -> Tuple[str, str]:
    """Verify archived CT737 8+1 signoff structure, SoD, chain, and (when available/required) Ed25519 signatures."""
    if verify_crypto is None:
        effective_verify_crypto = importlib.util.find_spec('cryptography') is not None
    else:
        _require(type(verify_crypto) is bool, 'pr-verify-crypto-must-be-bool')
        effective_verify_crypto = verify_crypto
    signoff_dir = resolved_root / 'plans' / 'contract_foundation' / 'r36_8gate_signoff'
    _require(signoff_dir.exists() and not signoff_dir.is_symlink() and signoff_dir.is_dir(), 'pr-signoff-dir-invalid')
    kr_path = signoff_dir / 'trusted_keyring.json'
    bundle_path = signoff_dir / 'signed_gate_bundle.json'
    _assert_regular_non_symlink(kr_path, 'pr-archived-keyring')
    _assert_regular_non_symlink(bundle_path, 'pr-archived-bundle')

    archived_kr = load_gate_evidence_file(kr_path)
    archived_bundle = load_gate_evidence_file(bundle_path)
    _require(type(archived_kr) is dict, 'pr-archived-keyring-must-be-object')
    _require(type(archived_bundle) is dict, 'pr-archived-bundle-must-be-object')

    kr_info = verify_gate_keyring(archived_kr)
    archived_kr_digest = kr_info['keyring_digest']
    sod = validate_keyring_separation_of_duties(archived_kr)
    _require(sod['separation_of_duties_verified'] is True, 'pr-archived-sod-failed')
    _require(sod['active_key_count'] == len(ALL_KERNEL_FREEZE_CHAIN_GATES), 'pr-archived-sod-key-count-drift')
    _require(sod['active_authority_count'] == len(ALL_KERNEL_FREEZE_CHAIN_GATES), 'pr-archived-sod-authority-count-drift')
    _require(
        tuple(sod['covered_gates']) == tuple(sorted(ALL_KERNEL_FREEZE_CHAIN_GATES)),
        'pr-archived-sod-covered-gates-drift',
    )

    archived_bundle_digest = archived_bundle.get('signed_gate_bundle_digest')
    _require(
        type(archived_bundle_digest) is str and _SHA256_RE.fullmatch(archived_bundle_digest) is not None,
        'pr-archived-bundle-digest-invalid',
    )
    b_body = {k: v for k, v in archived_bundle.items() if k != 'signed_gate_bundle_digest'}
    _require(set(b_body.keys()) == _SIGNED_BUNDLE_BODY_KEYS, 'pr-archived-bundle-keys-invalid')
    _require(
        type(b_body['format']) is str and b_body['format'] == SIGNED_GATE_BUNDLE_FORMAT,
        'pr-archived-bundle-format-mismatch',
    )
    _parse_utc_iso8601(b_body['as_of_utc'], 'as-of-utc')
    kb_ver = verify_kernel_baseline_revision(b_body['kernel_baseline'])
    _require(kb_ver['kernel_baseline_digest'] == kernel_digest, 'pr-archived-bundle-baseline-drift')
    kr_ver = verify_gate_keyring(b_body['authority_keyring'])
    _require(kr_ver['keyring_digest'] == archived_kr_digest, 'pr-archived-bundle-keyring-drift')

    entries = b_body['signed_gate_results']
    _require(type(entries) is list and len(entries) == len(ALL_KERNEL_FREEZE_CHAIN_GATES), 'pr-archived-bundle-entries-invalid')
    _require(
        type(b_body['signed_result_count']) is int and b_body['signed_result_count'] == len(entries),
        'pr-archived-bundle-result-count-drift',
    )
    seen_digests = set()
    unwrapped: List[dict] = []
    for entry in entries:
        ev = verify_signed_gate_result(
            entry,
            archived_kr,
            expected_kernel_baseline_digest=kernel_digest,
            verify_crypto=effective_verify_crypto,
        )
        gr_dig = ev['gate_result_digest']
        _require(gr_dig not in seen_digests, f'pr-archived-bundle-duplicate-result:{gr_dig}')
        seen_digests.add(gr_dig)
        unwrapped.append(entry['gate_result'])

    chain_eval = b_body['chain_evaluation']
    chain_ver = verify_kernel_freeze_chain_report(chain_eval)
    _require(chain_ver['kernel_baseline_digest'] == kernel_digest, 'pr-archived-chain-baseline-drift')
    recomputed_chain = evaluate_kernel_freeze_chain(
        b_body['kernel_baseline'],
        unwrapped,
        as_of_utc=b_body['as_of_utc'],
    )
    _require(
        chain_ver['chain_evaluation_digest'] == recomputed_chain['chain_evaluation_digest'],
        'pr-archived-chain-recompute-mismatch',
    )
    _require(chain_ver['eligible_for_freeze_decision'] is True, 'pr-archived-chain-not-eligible')
    _require(b_body['all_signatures_verified'] is True, 'pr-archived-all-signatures-flag-invalid')
    _require(b_body['public_activation_created'] is False, 'pr-archived-public-activation-drift')
    _require(b_body['production_approved'] is False, 'pr-archived-production-approved-drift')

    b_mat = b_body['maturity']
    expected_mat = _honest_maturity()
    _require(
        type(b_mat) is dict and set(b_mat.keys()) == set(expected_mat.keys()),
        'pr-archived-bundle-maturity-keys-invalid',
    )
    for mk, mv in expected_mat.items():
        _require(type(b_mat[mk]) is type(mv) and b_mat[mk] == mv, f'pr-archived-bundle-maturity-mismatch:{mk}')

    _require(_canonical_digest(b_body) == archived_bundle_digest, 'pr-archived-bundle-digest-tampered')
    return archived_kr_digest, archived_bundle_digest


def run_production_readiness_verifier(
    repo_root: Path,
    *,
    verify_archived_crypto: Optional[bool] = None,
) -> dict:
    """Execute 8 live, hermetic production-readiness checks and emit a candidate dossier."""
    resolved_root = Path(repo_root).resolve(strict=True)
    baseline = build_kernel_baseline_revision(resolved_root)
    verify_kernel_baseline_revision(baseline)
    kernel_digest = baseline['kernel_baseline_digest']

    modules_root = resolved_root / 'modules'
    module_catalog_digest, catalog_entries = _compute_module_catalog_digest(modules_root)
    archived_kr_digest, archived_bundle_digest = _verify_archived_8gate_signoff(
        resolved_root,
        kernel_digest,
        verify_crypto=verify_archived_crypto,
    )
    dq_report = run_deployment_qualification_verifier(resolved_root)
    dq_ver = verify_deployment_qualification_bundle(dq_report)
    dq_digest = dq_ver['deployment_qualification_digest']

    stub_llm = DeterministicStubLlmAdapter(provider_id='veronica-pr-stub-llm')
    checks: List[Dict[str, Any]] = []

    with _hermetic_probe_env(), TemporaryDirectory(prefix='veronica-pr-') as tmp:
        tmp_root = Path(tmp)

        # PR-01: Full B08 governed module admission lifecycle, sandbox guards & revocation cascade
        def _pr01() -> str:
            _require(len(catalog_entries) == 4, f'expected 4 canonical modules got {len(catalog_entries)}')
            sandbox_dir = tmp_root / 'pr01_workspace'
            sandbox_dir.mkdir(parents=True, exist_ok=True)
            (sandbox_dir / 'readme.txt').write_text('veronica-governed-doc\n', encoding='utf-8')
            (sandbox_dir / '.env').write_text('SECRET_TOKEN=must-never-be-read\n', encoding='utf-8')

            rt = MultiTenantPlatformRuntime(tmp_root / 'pr01_rt', modules_root=modules_root, llm_provider=stub_llm)
            prev_ws_root = os.environ.get('VERONICA_WORKSPACE_SEARCH_ROOT')
            os.environ['VERONICA_WORKSPACE_SEARCH_ROOT'] = str(sandbox_dir)
            try:
                # 1) Dependency closure MUST reject audit_summary_module before echo_governed_module is active
                dep_blocked = False
                try:
                    rt.admit_module('t-mod', 'p-mod', 't-mod', 'audit_summary_module')
                except PermissionError as exc:
                    dep_blocked = 'module-dependency-not-active' in str(exc)
                _require(dep_blocked, 'audit_summary_module admitted without dependency')

                # 2) Admit all 4 canonical modules in valid topological order
                for mod_name in (
                    'echo_governed_module',
                    'audit_summary_module',
                    'workspace_search_module',
                    'json_policy_eval_module',
                ):
                    admitted = rt.admit_module('t-mod', 'p-mod', 't-mod', mod_name)
                    _require(admitted.get('state') == 'active', f'module not active: {mod_name}')

                # 3) Invoke each module & verify workspace sandbox blocks .env and traversal
                echo_res = rt.invoke_module('t-mod', 'p-mod', 't-mod', 'echo_governed_module', {'message': 'pr01'})
                _require(echo_res['result'].get('echo') == 'pr01', f'echo result {echo_res}')

                sum_res = rt.invoke_module('t-mod', 'p-mod', 't-mod', 'audit_summary_module', {'entries': ['x', 'y']})
                _require(sum_res['result'].get('entry_count') == 2, f'summary result {sum_res}')

                ws_read = rt.invoke_module(
                    't-mod', 'p-mod', 't-mod', 'workspace_search_module',
                    {'action': 'read', 'path': 'readme.txt'},
                )
                _require('veronica-governed-doc' in ws_read['result'].get('content', ''), f'ws read {ws_read}')

                env_blocked = False
                try:
                    rt.invoke_module(
                        't-mod', 'p-mod', 't-mod', 'workspace_search_module',
                        {'action': 'read', 'path': '.env'},
                    )
                except (PermissionError, ValueError):
                    env_blocked = True
                _require(env_blocked, 'workspace_search_module failed to block .env')

                trav_blocked = False
                try:
                    rt.invoke_module(
                        't-mod', 'p-mod', 't-mod', 'workspace_search_module',
                        {'action': 'read', 'path': '../pr01_workspace/readme.txt'},
                    )
                except (PermissionError, ValueError):
                    trav_blocked = True
                _require(trav_blocked, 'workspace_search_module failed to block path traversal')

                pol_res = rt.invoke_module(
                    't-mod', 'p-mod', 't-mod', 'json_policy_eval_module',
                    {
                        'action': 'check_required_keys',
                        'document': {'kernel_baseline_digest': kernel_digest, 'production_approved': False},
                        'required_keys': ['kernel_baseline_digest', 'production_approved'],
                        'forbidden_keys': ['private_key'],
                    },
                )
                _require(pol_res['result'].get('passed') is True, f'json_policy_eval failed {pol_res}')

                # 4) Revoking upstream echo_governed_module MUST cascade-block audit_summary_module immediately
                rt.revoke_module('t-mod', 'p-mod', 't-mod', 'echo_governed_module')
                for blocked_mod, payload, expected_err in (
                    ('echo_governed_module', {'message': 'after-revoke'}, 'formal-admission-revoked'),
                    ('audit_summary_module', {'entries': ['after-revoke']}, 'formal-lifecycle-state-blocked'),
                ):
                    rev_blocked = False
                    try:
                        rt.invoke_module('t-mod', 'p-mod', 't-mod', blocked_mod, payload)
                    except (PermissionError, ValueError) as exc:
                        rev_blocked = expected_err in str(exc)
                    _require(rev_blocked, f'revocation failed to block {blocked_mod}')

                # 5) Offline tamper-evident verification of module audit snapshot
                mod_snap = rt.get_module_audit_snapshot('t-mod', 'p-mod', 't-mod')
                _require(verify_module_audit_snapshot(mod_snap)['verified'] is True, 'module audit verify failed')
                return '4-modules-admitted,sandbox-env-and-traversal-blocked,revocation-cascade-enforced,module-audit-verified'
            finally:
                if prev_ws_root is None:
                    os.environ.pop('VERONICA_WORKSPACE_SEARCH_ROOT', None)
                else:
                    os.environ['VERONICA_WORKSPACE_SEARCH_ROOT'] = prev_ws_root
                rt.close()

        checks.append(_run_check('PR-01', 'module_admission_lifecycle_and_revocation_cascade', _pr01))

        # PR-02: End-to-end governed multi-turn Agent session with B08 tool call + BP03R2 byte-level erasure
        def _pr02() -> str:
            rt_dir = tmp_root / 'pr02_rt'
            rt = MultiTenantPlatformRuntime(rt_dir, modules_root=modules_root, llm_provider=stub_llm)
            secret_marker = 'PR02_CONFIDENTIAL_SESSION_MARKER_94817263'
            try:
                rt.admit_module('t-eval', 'p-eval', 't-eval', 'echo_governed_module')
                rt.issue_agent_grant(
                    't-eval', 'p-eval', 't-eval',
                    {
                        'grant_id': 'g-eval',
                        'allowed_models': ['gpt-4o-mini'],
                        'budget_token_limit': 520,
                        'max_tokens_per_call': 40,
                    },
                )
                created = rt.create_agent_session(
                    't-eval', 'p-eval', 't-eval',
                    {'session_id': 's-eval', 'grant_id': 'g-eval'},
                )
                _require(created.get('state') == 'active', f'session not active {created}')

                # Turn 1: real B08 governed tool call inside persistent session
                t1 = rt.execute_agent_session_turn(
                    't-eval', 'p-eval', 't-eval', 's-eval',
                    {
                        'work_order_id': 'wo-eval-1',
                        'model': 'gpt-4o-mini',
                        'message': secret_marker,
                        'max_tokens': 30,
                        'tools': [{'name': 'echo_governed_module', 'description': 'Governed echo tool'}],
                    },
                )
                _require(t1.get('status') == 'completed', f'turn 1 failed {t1}')
                tool_inv = t1.get('tool_invocations')
                _require(
                    isinstance(tool_inv, list)
                    and len(tool_inv) >= 1
                    and tool_inv[0].get('tool_name') == 'echo_governed_module',
                    f'expected echo_governed_module tool invocation got {tool_inv}',
                )

                # Turn 2: follow-up turn inside same session proving multi-turn continuity
                t2 = rt.execute_agent_session_turn(
                    't-eval', 'p-eval', 't-eval', 's-eval',
                    {
                        'work_order_id': 'wo-eval-2',
                        'model': 'gpt-4o-mini',
                        'message': 'follow-up-turn',
                        'max_tokens': 25,
                    },
                )
                _require(t2.get('status') == 'completed' and t2.get('message_count', 0) >= 6, f'turn 2 failed {t2}')

                # Disallowed model MUST fail closed
                model_blocked = False
                try:
                    rt.execute_agent_session_turn(
                        't-eval', 'p-eval', 't-eval', 's-eval',
                        {
                            'work_order_id': 'wo-eval-bad-model',
                            'model': 'disallowed-model-x',
                            'message': 'bad-model',
                            'max_tokens': 10,
                        },
                    )
                except PermissionError as exc:
                    model_blocked = 'agent-model-not-allowed' in str(exc)
                _require(model_blocked, 'disallowed model was not rejected')

                # Exceeding budget ceiling MUST fail closed
                budget_blocked = False
                try:
                    for idx in range(5):
                        rt.execute_agent_session_turn(
                            't-eval', 'p-eval', 't-eval', 's-eval',
                            {
                                'work_order_id': f'wo-eval-over-{idx}',
                                'model': 'gpt-4o-mini',
                                'message': 'push-over-budget',
                                'max_tokens': 35,
                            },
                        )
                except PermissionError as exc:
                    budget_blocked = 'agent-budget-exceeded' in str(exc)
                _require(budget_blocked, 'hard budget ceiling was not enforced')

                # BP03R2 explicit session deletion + byte-level erasure verification
                deleted = rt.delete_agent_session(
                    't-eval', 'p-eval', 't-eval', 's-eval',
                    {'reason': 'pr02-bp03r2-erasure-eval'},
                )
                _require(deleted.get('state') == 'deleted', f'session delete failed {deleted}')
                _require(
                    type(deleted.get('erased_message_count')) is int and deleted['erased_message_count'] >= 6,
                    f'erased message count missing {deleted}',
                )
                _require(
                    type(deleted.get('tombstone_digest')) is str
                    and _SHA256_RE.fullmatch(deleted['tombstone_digest']) is not None,
                    f'tombstone digest invalid {deleted}',
                )

                ag_snap = rt.get_agent_audit_snapshot('t-eval', 'p-eval', 't-eval')
                _require(verify_agent_audit_snapshot(ag_snap)['verified'] is True, 'agent audit verify failed')
            finally:
                rt.close()

            # Verify secret_marker bytes are physically absent from the session SQLite file after close/checkpoint
            session_dbs = list(rt_dir.rglob(AGENT_SESSION_STORE_FILENAME))
            _require(len(session_dbs) == 1, f'expected 1 session db got {len(session_dbs)}')
            raw_db_bytes = session_dbs[0].read_bytes()
            _require(secret_marker.encode('utf-8') not in raw_db_bytes, 'bp03r2-erasure-marker-still-in-sqlite')
            return 'multiturn-tool-session-executed,model-and-budget-enforced,bp03r2-bytes-erased,agent-audit-verified'

        checks.append(_run_check('PR-02', 'scenario_eval_governed_agent_session_and_bp03r2_erasure', _pr02))

        # PR-03: End-to-end OpenAI-compatible gateway & MCP JSON-RPC 2.0 governance scenario
        def _pr03() -> str:
            rt = MultiTenantPlatformRuntime(tmp_root / 'pr03_rt', modules_root=modules_root, llm_provider=stub_llm)
            try:
                app = MultiTenantAsgiAdapter(rt)
                rt.issue_agent_grant(
                    't-eco', 'p-eco', 't-eco',
                    {
                        'grant_id': 'g-eco',
                        'allowed_models': ['gpt-4o-mini'],
                        'budget_token_limit': 27,
                        'max_tokens_per_call': 20,
                    },
                )
                oai_hdrs = (
                    ('X-Veronica-Tenant-Id', 't-eco'),
                    ('X-Veronica-Principal-Id', 'p-eco'),
                    ('Authorization', 'Bearer g-eco'),
                )
                m_resp = app.handle_request(HttpAdapterRequest(
                    method='GET', path='/v1/tenants/t-eco/openai/v1/models', headers=oai_hdrs, body=b'',
                ))
                _require(m_resp.status_code == 200, f'openai models status {m_resp.status_code}')

                ok_body = json.dumps({
                    'model': 'gpt-4o-mini',
                    'max_tokens': 20,
                    'messages': [{'role': 'user', 'content': 'pr03-openai'}],
                }).encode('utf-8')
                c_resp = app.handle_request(HttpAdapterRequest(
                    method='POST', path='/v1/tenants/t-eco/openai/v1/chat/completions', headers=oai_hdrs, body=ok_body,
                ))
                _require(c_resp.status_code == 200, f'openai chat status {c_resp.status_code}')
                c_doc = json.loads(c_resp.body.decode('utf-8'))
                _require(c_doc.get('object') == 'chat.completion', f'bad openai doc {c_doc}')

                # Streaming stream:true MUST produce valid governed SSE frames and reject non-boolean stream
                stream_body = json.dumps({
                    'model': 'gpt-4o-mini',
                    'max_tokens': 4,
                    'stream': True,
                    'messages': [{'role': 'user', 'content': 'stream'}],
                }).encode('utf-8')
                st_resp = app.handle_request(HttpAdapterRequest(
                    method='POST', path='/v1/tenants/t-eco/openai/v1/chat/completions', headers=oai_hdrs, body=stream_body,
                ))
                _require(st_resp.status_code == 200, f'stream:true expected 200 got {st_resp.status_code}')
                sse_text = st_resp.body.decode('utf-8')
                _require(
                    'chat.completion.chunk' in sse_text and 'data: [DONE]' in sse_text,
                    'stream:true missing chat.completion.chunk or [DONE]',
                )
                bad_stream_body = json.dumps({
                    'model': 'gpt-4o-mini',
                    'stream': 'invalid',
                    'messages': [{'role': 'user', 'content': 'bad'}],
                }).encode('utf-8')
                bad_st_resp = app.handle_request(HttpAdapterRequest(
                    method='POST', path='/v1/tenants/t-eco/openai/v1/chat/completions', headers=oai_hdrs, body=bad_stream_body,
                ))
                _require(bad_st_resp.status_code == 400, f'invalid stream expected 400 got {bad_st_resp.status_code}')

                # Hard cumulative budget ceiling MUST fail closed 403 with exact error `agent-budget-exceeded`
                over_body = json.dumps({
                    'model': 'gpt-4o-mini',
                    'max_tokens': 20,
                    'messages': [{'role': 'user', 'content': 'pr03-over-budget-trigger-exceeded-check'}],
                }).encode('utf-8')
                over_resp = app.handle_request(HttpAdapterRequest(
                    method='POST', path='/v1/tenants/t-eco/openai/v1/chat/completions', headers=oai_hdrs, body=over_body,
                ))
                over_doc = json.loads(over_resp.body.decode('utf-8'))
                _require(
                    over_resp.status_code == 403 and over_doc.get('error') == 'agent-budget-exceeded',
                    f'openai over-budget expected 403 agent-budget-exceeded got {over_resp.status_code} {over_doc}',
                )

                # Emergency grant revocation MUST immediately block OpenAI calls with 403 `agent-grant-revoked`
                rt.revoke_agent_grant('t-eco', 'p-eco', 't-eco', 'g-eco')
                rev_resp = app.handle_request(HttpAdapterRequest(
                    method='POST', path='/v1/tenants/t-eco/openai/v1/chat/completions', headers=oai_hdrs, body=ok_body,
                ))
                rev_doc = json.loads(rev_resp.body.decode('utf-8'))
                _require(
                    rev_resp.status_code == 403 and rev_doc.get('error') == 'agent-grant-revoked',
                    f'revoked grant expected 403 agent-grant-revoked got {rev_resp.status_code} {rev_doc}',
                )

                # MCP JSON-RPC 2.0 tool admission, execution & immediate revocation block (-32003)
                mcp_hdrs = (('X-Veronica-Tenant-Id', 't-eco'), ('X-Veronica-Principal-Id', 'p-eco'))
                mcp_path = '/v1/tenants/t-eco/mcp'
                init_resp = app.handle_request(HttpAdapterRequest(
                    method='POST', path=mcp_path, headers=mcp_hdrs,
                    body=json.dumps({
                        'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
                        'params': {'protocolVersion': '2025-03-26', 'clientInfo': {'name': 'pr03', 'version': '1.0'}},
                    }).encode('utf-8'),
                ))
                _require(
                    init_resp.status_code == 200 and json.loads(init_resp.body.decode('utf-8'))['result']['protocolVersion'] == '2025-03-26',
                    f'mcp init failed {init_resp.status_code}',
                )

                rt.admit_module('t-eco', 'p-eco', 't-eco', 'json_policy_eval_module')
                tl_resp = app.handle_request(HttpAdapterRequest(
                    method='POST', path=mcp_path, headers=mcp_hdrs,
                    body=b'{"jsonrpc":"2.0","id":2,"method":"tools/list"}',
                ))
                tool_names = [t['name'] for t in json.loads(tl_resp.body.decode('utf-8'))['result']['tools']]
                _require(tool_names == ['json_policy_eval_module'], f'unexpected mcp tools {tool_names}')

                tc_body = json.dumps({
                    'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call',
                    'params': {
                        'name': 'json_policy_eval_module',
                        'arguments': {'action': 'digest', 'document': {'env': 'prod-candidate'}},
                    },
                }).encode('utf-8')
                tc_resp = app.handle_request(HttpAdapterRequest(
                    method='POST', path=mcp_path, headers=mcp_hdrs, body=tc_body,
                ))
                tc_doc = json.loads(tc_resp.body.decode('utf-8'))
                _require(tc_resp.status_code == 200 and tc_doc['result']['isError'] is False, f'mcp call failed {tc_doc}')

                rt.revoke_module('t-eco', 'p-eco', 't-eco', 'json_policy_eval_module')
                tc_rev = app.handle_request(HttpAdapterRequest(
                    method='POST', path=mcp_path, headers=mcp_hdrs, body=tc_body,
                ))
                tc_rev_doc = json.loads(tc_rev.body.decode('utf-8'))
                _require(
                    tc_rev.status_code == 200 and tc_rev_doc.get('error', {}).get('code') == -32003,
                    f'mcp revoked call expected -32003 got {tc_rev_doc}',
                )
                return 'openai-200-stream400-budget403-revoke403,mcp-init-list-call-revoke-32003'
            finally:
                rt.close()

        checks.append(_run_check('PR-03', 'scenario_eval_openai_gateway_and_mcp_governance', _pr03))

        # PR-04: Zero-CDN Workbench UI + HMAC + RBAC separation of duties + cross-tenant isolation
        def _pr04() -> str:
            secret = 'veronica-pr04-rbac-hmac-secret-0123456789'
            policy = StaticTenantRbacPolicy({
                't-alpha': {
                    'admin-a': ['tenant_admin'],
                    'agent-op-a': ['agent_operator'],
                    'auditor-a': ['auditor'],
                },
                't-beta': {
                    'admin-b': ['tenant_admin'],
                },
            })
            rt = MultiTenantPlatformRuntime(
                tmp_root / 'pr04_rt',
                modules_root=modules_root,
                llm_provider=stub_llm,
                rbac_policy=policy,
            )
            try:
                verifier = HmacSignatureAdapter(InterserviceAuthVerifier(secret))
                app = MultiTenantAsgiAdapter(rt, signature_verifier=verifier)

                def _signed(method: str, path: str, tenant: str, principal: str, payload: Any = None) -> Any:
                    raw = b'' if payload is None else json.dumps(payload, separators=(',', ':')).encode('utf-8')
                    hdrs = sign_interservice_headers(
                        secret,
                        method,
                        path,
                        raw,
                        extra_headers={'X-Veronica-Tenant-Id': tenant, 'X-Veronica-Principal-Id': principal},
                    )
                    return app.handle_request(HttpAdapterRequest(
                        method=method, path=path, headers=tuple(hdrs.items()), body=raw,
                    ))

                # 1) Zero-CDN /ui with strict CSP & zero external script sources
                ui_resp = app.handle_request(HttpAdapterRequest(method='GET', path='/ui', headers=(), body=b''))
                _require(ui_resp.status_code == 200, f'ui status {ui_resp.status_code}')
                ui_hdrs = _headers_lower_map(ui_resp.headers)
                _require(ui_hdrs.get('content-security-policy') == WORKBENCH_CSP, 'ui-csp-drift')
                _require(ui_hdrs.get('x-content-type-options') == 'nosniff', 'ui-nosniff-missing')
                ui_html = ui_resp.body.decode('utf-8')
                _require('<script src="http' not in ui_html.lower() and 'cdn.' not in ui_html.lower(), 'ui-external-cdn-detected')

                # 2) tenant_admin seeds workorder, module, and grant
                r_wo = _signed('POST', '/v1/tenants/t-alpha/workorders/wo-rb-1/run', 't-alpha', 'admin-a', {})
                _require(r_wo.status_code == 200, f'admin workorder status {r_wo.status_code}')
                r_mod = _signed('POST', '/v1/tenants/t-alpha/modules/echo_governed_module/admit', 't-alpha', 'admin-a', {})
                _require(r_mod.status_code == 200, f'admin admit status {r_mod.status_code}')
                r_gr = _signed(
                    'POST', '/v1/tenants/t-alpha/agent/grants', 't-alpha', 'admin-a',
                    {
                        'grant_id': 'g-rb',
                        'principal_id': 'agent-op-a',
                        'allowed_models': ['gpt-4o-mini'],
                        'budget_token_limit': 100,
                        'max_tokens_per_call': 30,
                    },
                )
                _require(r_gr.status_code == 200, f'admin grant status {r_gr.status_code}')

                # 3) agent_operator can execute turns, MUST be blocked 403 from admitting/revoking modules or issuing grants
                r_turn = _signed(
                    'POST', '/v1/tenants/t-alpha/agent/turns', 't-alpha', 'agent-op-a',
                    {
                        'grant_id': 'g-rb', 'work_order_id': 'wo-rb-1', 'model': 'gpt-4o-mini',
                        'messages': [{'role': 'user', 'content': 'rbac-turn'}], 'max_tokens': 20,
                    },
                )
                _require(r_turn.status_code == 200, f'operator turn status {r_turn.status_code}')
                r_op_admit = _signed('POST', '/v1/tenants/t-alpha/modules/json_policy_eval_module/admit', 't-alpha', 'agent-op-a', {})
                _require(r_op_admit.status_code == 403, f'operator admit expected 403 got {r_op_admit.status_code}')
                r_op_grant = _signed(
                    'POST', '/v1/tenants/t-alpha/agent/grants', 't-alpha', 'agent-op-a',
                    {'grant_id': 'g-bad', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 10, 'max_tokens_per_call': 10},
                )
                _require(r_op_grant.status_code == 403, f'operator grant expected 403 got {r_op_grant.status_code}')

                # 4) auditor can read tenant-wide module/agent audits + Prometheus /metrics, MUST be blocked 403
                #    from mutating AND from reading another principal's private workorder audit
                for audit_path, verifier_fn in (
                    ('/v1/tenants/t-alpha/modules/audit', verify_module_audit_snapshot),
                    ('/v1/tenants/t-alpha/agent/audit', verify_agent_audit_snapshot),
                ):
                    r_aud = _signed('GET', audit_path, 't-alpha', 'auditor-a')
                    _require(r_aud.status_code == 200, f'auditor read {audit_path} status {r_aud.status_code}')
                    snap = json.loads(r_aud.body.decode('utf-8'))
                    _require(verifier_fn(snap)['verified'] is True, f'auditor snapshot failed verify {audit_path}')

                r_aud_wo_denied = _signed('GET', '/v1/tenants/t-alpha/workorders/wo-rb-1/audit', 't-alpha', 'auditor-a')
                _require(r_aud_wo_denied.status_code == 403, f'cross-principal wo audit expected 403 got {r_aud_wo_denied.status_code}')

                r_own_wo = _signed('GET', '/v1/tenants/t-alpha/workorders/wo-rb-1/audit', 't-alpha', 'admin-a')
                _require(r_own_wo.status_code == 200, f'owner wo audit status {r_own_wo.status_code}')
                _require(
                    verify_audit_snapshot(json.loads(r_own_wo.body.decode('utf-8')))['verified'] is True,
                    'owner workorder audit verify failed',
                )

                h_prom = sign_interservice_headers(secret, 'GET', '/metrics?format=prometheus', b'')
                r_prom = app.handle_request(HttpAdapterRequest(
                    method='GET', path='/metrics?format=prometheus', headers=tuple(h_prom.items()), body=b'',
                ))
                _require(r_prom.status_code == 200, f'metrics status {r_prom.status_code}')
                prom_text = r_prom.body.decode('utf-8')
                _require('veronica_formal_gate_passed{gate="production_approved"} 0' in prom_text, 'prom honesty missing')
                _require('t-alpha' not in prom_text and 'auditor-a' not in prom_text, 'prom pii leaked')

                r_aud_write = _signed('POST', '/v1/tenants/t-alpha/workorders/wo-bad/run', 't-alpha', 'auditor-a', {})
                _require(r_aud_write.status_code == 403, f'auditor write expected 403 got {r_aud_write.status_code}')

                # 5) Cross-tenant access by t-beta admin into t-alpha MUST fail closed 403
                for x_path in (
                    '/v1/tenants/t-alpha/workorders/wo-rb-1/audit',
                    '/v1/tenants/t-alpha/modules/audit',
                    '/v1/tenants/t-alpha/agent/audit',
                ):
                    r_x = _signed('GET', x_path, 't-beta', 'admin-b')
                    _require(r_x.status_code == 403, f'cross-tenant {x_path} expected 403 got {r_x.status_code}')

                return 'ui-zero-cdn-csp,rbac-admin-operator-auditor-enforced,3-audits-and-prom-verified,cross-tenant-403'
            finally:
                rt.close()

        checks.append(_run_check('PR-04', 'scenario_eval_workbench_ui_and_rbac_separation', _pr04))

        # PR-05: Upstream archived r36 8+1 Ed25519 signoff bundle & 9-authority SoD integrity
        def _pr05() -> str:
            kr_d, b_d = _verify_archived_8gate_signoff(resolved_root, kernel_digest)
            _require(kr_d == archived_kr_digest and b_d == archived_bundle_digest, 'archived-8gate-digest-drift')
            return '9-authority-sod-verified,8-predecessors-plus-freeze-chain-recomputed,kernel-baseline-anchored'

        checks.append(_run_check('PR-05', 'upstream_8gate_signed_bundle_and_sod_integrity', _pr05))

        # PR-06: Upstream live Deployment Qualification (`DQ-01`..`DQ-08` 8/8) verification & binding
        def _pr06() -> str:
            _require(dq_ver['verified'] is True, 'dq-not-verified')
            _require(dq_ver['all_checks_passed'] is True and dq_ver['passed_count'] == 8 and dq_ver['failed_count'] == 0, 'dq-not-8of8')
            _require(dq_ver['kernel_baseline_digest'] == kernel_digest, 'dq-kernel-baseline-drift')
            _require(dq_ver['archived_keyring_digest'] == archived_kr_digest, 'dq-keyring-drift')
            _require(dq_ver['archived_signed_bundle_digest'] == archived_bundle_digest, 'dq-signed-bundle-drift')
            _require(
                dq_ver['prototype_only'] is True
                and dq_ver['formal_deployment_qualification_passed'] is False
                and dq_ver['public_activation_created'] is False
                and dq_ver['production_approved'] is False,
                'dq-honesty-flags-drift',
            )
            return 'dq-01-to-dq-08-passed-8of8,offline-verified,upstream-anchors-matched'

        checks.append(_run_check('PR-06', 'upstream_deployment_qualification_dq01_to_dq08', _pr06))

        # PR-07: Self-contained no-.git governance packets & runbooks anchor and secret-hygiene check
        def _pr07() -> str:
            cf_dir = resolved_root / 'plans' / 'contract_foundation'
            packet_path = cf_dir / 'R36_8GATE_KERNEL_FREEZE_SIGNOFF_PACKET.md'
            record_path = cf_dir / 'R36_8GATE_OWNER_FORMAL_SIGNOFF_RECORD.md'
            runbook_path = cf_dir / 'R36_DEPLOYMENT_QUALIFICATION_RUNBOOK.md'
            docs_text: Dict[str, str] = {}
            for name, p in (('packet', packet_path), ('record', record_path), ('runbook', runbook_path)):
                _assert_regular_non_symlink(p, f'pr-doc:{name}')
                txt = p.read_text(encoding='utf-8')
                for marker in _PRIVATE_KEY_MARKERS:
                    _require(marker not in txt, f'pr-doc-private-key-leak:{name}')
                _require(kernel_digest in txt, f'pr-doc-missing-kernel-baseline:{name}')
                docs_text[name] = txt

            for name in ('record', 'runbook'):
                _require(archived_kr_digest in docs_text[name], f'pr-doc-missing-keyring-digest:{name}')
                _require(archived_bundle_digest in docs_text[name], f'pr-doc-missing-bundle-digest:{name}')
            _require(dq_digest in docs_text['runbook'], 'pr-runbook-missing-dq-digest')
            return '3-governance-docs-regular-utf8,zero-private-key-markers,canonical-anchors-matched'

        checks.append(_run_check('PR-07', 'governance_runbooks_and_signoff_packets_self_contained', _pr07))

        # PR-08: Honesty maturity flags, zero-external-dep runtime/Go Witness & ProductionApproval boundary
        def _pr08() -> str:
            mat = _honest_maturity()
            expected_mat_keys = frozenset((
                'formal_contract_gate_passed',
                'contract_issued',
                'application_dependency_lock_passed',
                'platform_integration_gate_passed',
                'deployment_qualified',
                'production_approved',
                'original_parents_open',
                'r36_49_formal_status',
            ))
            _require(set(mat.keys()) == expected_mat_keys, 'honesty-maturity-keys-drift')
            _require(mat['formal_contract_gate_passed'] is False, 'honesty-contract-gate-drift')
            _require(mat['contract_issued'] is False, 'honesty-contract-issued-drift')
            _require(mat['application_dependency_lock_passed'] is False, 'honesty-dep-lock-drift')
            _require(mat['platform_integration_gate_passed'] is False, 'honesty-platform-int-drift')
            _require(mat['deployment_qualified'] is False, 'honesty-dq-drift')
            _require(mat['production_approved'] is False, 'honesty-prod-approved-drift')
            _require(
                type(mat['original_parents_open']) is int and mat['original_parents_open'] == 8600,
                'honesty-parents-open-drift',
            )
            _require(mat['r36_49_formal_status'] == 'not_executed', 'honesty-r36-49-drift')
            mod_mat = _module_honest_maturity()
            _require(mod_mat['module_formally_admitted_for_production'] is False, 'honesty-module-admitted-drift')

            pyproject_path = resolved_root / 'pyproject.toml'
            _assert_regular_non_symlink(pyproject_path, 'pr-pyproject')
            parsed_deps = _parse_pyproject_runtime_dependencies(pyproject_path)
            _require(parsed_deps == [], f'pyproject-dependencies-not-empty:{parsed_deps}')

            _verify_go_mod_zero_dependencies(resolved_root / 'tools' / 'witness_go' / 'go.mod')
            return '8-honesty-flags-intact,pyproject-zero-deps,go-witness-zero-deps,production-approval-external'

        checks.append(_run_check('PR-08', 'honesty_and_production_approval_boundary_enforcement', _pr08))

    passed_count = sum(1 for c in checks if c['passed'] is True)
    failed_count = len(checks) - passed_count
    body = {
        'format': PRODUCTION_READINESS_FORMAT,
        'subject_branch': PRODUCTION_READINESS_SUBJECT_BRANCH,
        'kernel_baseline_digest': kernel_digest,
        'archived_keyring_digest': archived_kr_digest,
        'archived_signed_bundle_digest': archived_bundle_digest,
        'deployment_qualification_digest': dq_digest,
        'module_catalog_digest': module_catalog_digest,
        'checks': checks,
        'check_count': len(checks),
        'passed_count': passed_count,
        'failed_count': failed_count,
        'all_checks_passed': (failed_count == 0 and len(checks) == len(EXPECTED_PR_CHECK_IDS)),
        'prototype_only': True,
        'formal_module_admission_passed': False,
        'formal_scenario_evaluation_passed': False,
        'formal_production_readiness_passed': False,
        'public_activation_created': False,
        'production_approved': False,
        'maturity': _honest_maturity(),
    }
    return {**body, 'production_readiness_digest': _canonical_digest(body)}


def verify_production_readiness_bundle(bundle: Any) -> dict:
    """Offline fail-closed verification of a `veronica-r36-production-readiness-v1` document."""
    _require(type(bundle) is dict, 'pr-bundle-must-be-object')
    _require('production_readiness_digest' in bundle, 'pr-bundle-missing-digest')
    claimed = bundle['production_readiness_digest']
    _require(type(claimed) is str and _SHA256_RE.fullmatch(claimed) is not None, 'pr-bundle-invalid-digest-format')

    body = {k: v for k, v in bundle.items() if k != 'production_readiness_digest'}
    _require(set(body.keys()) == _PR_BODY_KEYS, 'pr-bundle-unexpected-or-missing-keys')
    _require(
        type(body['format']) is str and body['format'] == PRODUCTION_READINESS_FORMAT,
        'pr-bundle-format-mismatch',
    )
    _require(
        type(body['subject_branch']) is str and body['subject_branch'] == PRODUCTION_READINESS_SUBJECT_BRANCH,
        'pr-bundle-subject-branch-mismatch',
    )
    for dkey in (
        'kernel_baseline_digest',
        'archived_keyring_digest',
        'archived_signed_bundle_digest',
        'deployment_qualification_digest',
        'module_catalog_digest',
    ):
        val = body[dkey]
        _require(type(val) is str and _SHA256_RE.fullmatch(val) is not None, f'pr-bundle-invalid-{dkey}')

    _require(body['prototype_only'] is True, 'pr-bundle-prototype-only-must-be-true')
    _require(
        body['formal_module_admission_passed'] is False,
        'pr-bundle-formal-module-admission-must-be-false',
    )
    _require(
        body['formal_scenario_evaluation_passed'] is False,
        'pr-bundle-formal-scenario-eval-must-be-false',
    )
    _require(
        body['formal_production_readiness_passed'] is False,
        'pr-bundle-formal-pr-passed-must-be-false',
    )
    _require(body['public_activation_created'] is False, 'pr-bundle-public-activation-must-be-false')
    _require(body['production_approved'] is False, 'pr-bundle-production-approved-must-be-false')

    mat = body['maturity']
    expected_mat = _honest_maturity()
    _require(type(mat) is dict and set(mat.keys()) == set(expected_mat.keys()), 'pr-bundle-maturity-keys-invalid')
    for mk, mv in expected_mat.items():
        _require(type(mat[mk]) is type(mv) and mat[mk] == mv, f'pr-bundle-maturity-mismatch:{mk}')

    checks = body['checks']
    _require(type(checks) is list and len(checks) == len(EXPECTED_PR_CHECK_IDS), 'pr-bundle-checks-count-invalid')
    calc_passed = 0
    for idx, item in enumerate(checks):
        _require(type(item) is dict and set(item.keys()) == _CHECK_ENTRY_KEYS, 'pr-bundle-check-entry-keys-invalid')
        expected_cid = EXPECTED_PR_CHECK_IDS[idx]
        _require(
            type(item['check_id']) is str and item['check_id'] == expected_cid,
            f'pr-bundle-check-id-order-mismatch:{expected_cid}',
        )
        _require(type(item['domain']) is str and bool(item['domain'].strip()), 'pr-bundle-check-domain-invalid')
        _require(type(item['passed']) is bool, 'pr-bundle-check-passed-must-be-bool')
        _require(type(item['detail']) is str and bool(item['detail'].strip()), 'pr-bundle-check-detail-invalid')
        if item['passed']:
            calc_passed += 1

    calc_failed = len(checks) - calc_passed
    _require(type(body['check_count']) is int and body['check_count'] == len(checks), 'pr-bundle-check-count-mismatch')
    _require(type(body['passed_count']) is int and body['passed_count'] == calc_passed, 'pr-bundle-passed-count-mismatch')
    _require(type(body['failed_count']) is int and body['failed_count'] == calc_failed, 'pr-bundle-failed-count-mismatch')
    _require(
        type(body['all_checks_passed']) is bool and body['all_checks_passed'] == (calc_failed == 0),
        'pr-bundle-all-passed-mismatch',
    )

    recomputed = _canonical_digest(body)
    _require(recomputed == claimed, 'pr-bundle-digest-tampered')
    return {
        'verified': True,
        'format': PRODUCTION_READINESS_FORMAT,
        'subject_branch': PRODUCTION_READINESS_SUBJECT_BRANCH,
        'kernel_baseline_digest': body['kernel_baseline_digest'],
        'archived_keyring_digest': body['archived_keyring_digest'],
        'archived_signed_bundle_digest': body['archived_signed_bundle_digest'],
        'deployment_qualification_digest': body['deployment_qualification_digest'],
        'module_catalog_digest': body['module_catalog_digest'],
        'check_count': len(checks),
        'passed_count': calc_passed,
        'failed_count': calc_failed,
        'all_checks_passed': body['all_checks_passed'],
        'production_readiness_digest': claimed,
        'prototype_only': True,
        'formal_module_admission_passed': False,
        'formal_scenario_evaluation_passed': False,
        'formal_production_readiness_passed': False,
        'public_activation_created': False,
        'production_approved': False,
    }
