"""Governed pluggable module host over BP02 FormalAdmissionStore (CT649).

Loads declarative modules from `modules/<name>/`, verifies `manifest_digest` and
`entrypoint_sha256` (rejecting symlinks and path traversal), commits admission,
activation, and revocation into an independent BP02 `FormalAdmissionStore`
SQLite database (`bp02_formal_admission.sqlite`) using real HMAC-SHA256
`LocalHmacTrustRuntime` frames, and enforces all three B08 zero-writer
consumption guards (`verify_formal_admission_consumption`,
`verify_formal_lifecycle_consumption`, `verify_formal_activation_set_consumption`)
before every module invocation.

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: local AP00/Modules prototype host; does NOT constitute formal
Module Admission Gate, ContractArtifactGate, Kernel Freeze,
DeploymentQualificationGate, or ProductionApproval.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import types
import time
from typing import Dict, Optional, Sequence, Tuple

from data_handling_r36 import common as dhc
from evidence_trust_r36.model import Ref
from module_lifecycle_r36 import formal_admission_store as fa

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.trust_runtime import LocalHmacTrustRuntime, make_ref


MODULE_MANIFEST_FORMAT = 'veronica-module-manifest-v1'
MODULE_LIFECYCLE_REPORT_FORMAT = 'veronica-ap00-module-lifecycle-v1'
POINTER_INDEX_FILENAME = 'module_admission_pointers.json'
DEFAULT_ADMISSION_TTL_TICKS = 10_000_000
ALLOWED_EXECUTION_ISOLATION_MODES = frozenset(('in_process', 'subprocess'))
MODULE_ISOLATION_ENV_VAR = 'VERONICA_MODULE_EXECUTION_ISOLATION'
EXTRA_MODULES_DIR_ENV_VAR = 'VERONICA_EXTRA_MODULES_DIR'
DEFAULT_SUBPROCESS_TIMEOUT_SECONDS = 10.0
MAX_SUBPROCESS_OUTPUT_BYTES = 1024 * 1024
MAX_SUBPROCESS_STDERR_BYTES = 64 * 1024
_SAFE_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z')
_HEX64_RE = re.compile(r'^[0-9a-f]{64}\Z')

_SUBPROCESS_BOOTSTRAP = (
    'import hashlib, json, os, sys, types\n'
    'ipc_fd = os.dup(1)\n'
    'sys.stdout = sys.stderr\n'
    'ep_path = sys.argv[1]\n'
    'mod_name = sys.argv[2]\n'
    'expected_sha = sys.argv[3]\n'
    'payload = json.loads(sys.stdin.read())\n'
    'with open(ep_path, "rb") as ep_f:\n'
    '    raw_src = ep_f.read()\n'
    'if "sha256:" + hashlib.sha256(raw_src).hexdigest() != expected_sha:\n'
    '    raise ValueError("module-entrypoint-tampered")\n'
    'mod = types.ModuleType(mod_name)\n'
    'mod.__file__ = ep_path\n'
    'exec(compile(raw_src, ep_path, "exec"), mod.__dict__)\n'
    'try:\n'
    '    res = mod.handle(payload)\n'
    '    out = json.dumps({"ok": True, "result": res}, ensure_ascii=False)\n'
    'except PermissionError as exc:\n'
    '    out = json.dumps({"ok": False, "error_type": "PermissionError", "error": str(exc)}, ensure_ascii=False)\n'
    'except FileNotFoundError as exc:\n'
    '    out = json.dumps({"ok": False, "error_type": "FileNotFoundError", "error": str(exc)}, ensure_ascii=False)\n'
    'except ValueError as exc:\n'
    '    out = json.dumps({"ok": False, "error_type": "ValueError", "error": str(exc)}, ensure_ascii=False)\n'
    'except Exception as exc:\n'
    '    out = json.dumps({"ok": False, "error_type": "RuntimeError", "error": f"{type(exc).__name__}:{exc}"}, ensure_ascii=False)\n'
    'with os.fdopen(ipc_fd, "w", encoding="utf-8") as ipc_out:\n'
    '    ipc_out.write(out)\n'
    '    ipc_out.flush()\n'
)


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _is_valid_sha256(val: object) -> bool:
    return isinstance(val, str) and val.startswith('sha256:') and bool(_HEX64_RE.match(val[7:]))


def _honest_maturity() -> dict:
    return {
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'module_formally_admitted_for_production': False,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }


def _encode_ref(r: Ref) -> dict:
    return {'owner': r.owner, 'identity': r.identity, 'revision': r.revision, 'digest': r.digest}


def _decode_ref(raw: dict) -> Ref:
    if not isinstance(raw, dict):
        raise ValueError('module-pointer-ref-invalid')
    return Ref(str(raw['owner']), str(raw['identity']), str(raw['revision']), str(raw['digest']))


def parse_extra_modules_roots_from_env(env_value: Optional[str] = None) -> Tuple[Path, ...]:
    """Parse pathsep-separated VERONICA_EXTRA_MODULES_DIR entries fail-closed (rejecting symlinks)."""
    raw = os.environ.get(EXTRA_MODULES_DIR_ENV_VAR, '') if env_value is None else env_value
    if not raw or not raw.strip():
        return ()
    roots: list[Path] = []
    seen: set[Path] = set()
    for part in raw.split(os.pathsep):
        cleaned = part.strip()
        if not cleaned:
            continue
        p = Path(cleaned)
        if p.is_symlink() or not p.is_dir():
            raise ValueError(f'extra-modules-root-invalid:{cleaned}')
        resolved = p.resolve()
        if resolved not in seen:
            seen.add(resolved)
            roots.append(resolved)
    return tuple(roots)


class GovernedModuleHost:
    """Hosts governed prototype modules backed by BP02 FormalAdmissionStore."""

    def __init__(
        self,
        data_dir: Path,
        modules_root: Path,
        *,
        extra_modules_roots: Optional[Sequence[Path]] = None,
        tenant_identity: str = 'tenant-mod-1',
        principal_identity: str = 'principal-mod-1',
        execution_isolation: Optional[str] = None,
        subprocess_timeout_seconds: float = DEFAULT_SUBPROCESS_TIMEOUT_SECONDS,
    ) -> None:
        self.data_dir = Path(data_dir).resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.modules_root = Path(modules_root).resolve()
        resolved_extras: list[Path] = []
        seen_roots: set[Path] = {self.modules_root}
        if extra_modules_roots is not None:
            for item in extra_modules_roots:
                p = Path(item)
                if p.is_symlink() or not p.is_dir():
                    raise ValueError(f'extra-modules-root-invalid:{item}')
                rp = p.resolve()
                if rp not in seen_roots:
                    seen_roots.add(rp)
                    resolved_extras.append(rp)
        self.extra_modules_roots: Tuple[Path, ...] = tuple(resolved_extras)
        raw_mode = (
            execution_isolation
            if execution_isolation is not None
            else (os.environ.get(MODULE_ISOLATION_ENV_VAR, '').strip() or 'subprocess')
        )
        if raw_mode not in ALLOWED_EXECUTION_ISOLATION_MODES:
            raise ValueError(f'module-invalid-execution-isolation:{raw_mode}')
        if (
            isinstance(subprocess_timeout_seconds, bool)
            or not isinstance(subprocess_timeout_seconds, (int, float))
            or not math.isfinite(float(subprocess_timeout_seconds))
            or float(subprocess_timeout_seconds) <= 0
        ):
            raise ValueError('module-invalid-subprocess-timeout')
        self._execution_isolation = raw_mode
        self._subprocess_timeout_seconds = float(subprocess_timeout_seconds)
        self._lock = threading.RLock()
        self.trust = LocalHmacTrustRuntime()

        self.scope = make_ref('BP02 Formal Admission Scope', 'veronica-module-host-scope')
        self.authority = make_ref(fa.FORMAL_ADMISSION_OWNER, 'bp02-module-host-auth')
        self.bp03_issuer = make_ref(dhc.BP03_AUTH_OWNER, 'bp03-module-host-issuer')
        self.freeze_ref = make_ref(fa.KERNEL_FREEZE_OWNER, 'prototype-kernel-freeze-ref-1')
        self.gate_ref = make_ref(fa.GATE_OWNER, 'prototype-gate-decision-ref-1')
        self.lineage = dhc.DataLineage(
            make_ref(dhc.LINEAGE_OWNER, 'biz-mod-1'),
            make_ref(dhc.LINEAGE_OWNER, 'client-mod-1'),
            make_ref(dhc.LINEAGE_OWNER, tenant_identity),
            make_ref(dhc.LINEAGE_OWNER, principal_identity),
        )
        self.db_path = self.data_dir / 'bp02_formal_admission.sqlite'
        self.store = fa.FormalAdmissionStore(
            self.db_path,
            scope=self.scope,
            authority=self.authority,
            lineage=self.lineage,
            create=not self.db_path.exists(),
        )
        self._pointer_path = self.data_dir / POINTER_INDEX_FILENAME
        self._pointers: Dict[str, dict] = self._load_pointers()
        self._seq = 0

    def _load_pointers(self) -> Dict[str, dict]:
        if not self._pointer_path.exists():
            return {}
        if self._pointer_path.is_symlink() or not self._pointer_path.is_file():
            raise ValueError('module-pointer-index-invalid')
        parsed = json.loads(self._pointer_path.read_text(encoding='utf-8'))
        if not isinstance(parsed, dict):
            raise ValueError('module-pointer-index-invalid')
        return dict(parsed)

    def _save_pointers(self) -> None:
        tmp = self.data_dir / f'.{POINTER_INDEX_FILENAME}.tmp.{os.getpid()}'
        tmp.write_text(json.dumps(self._pointers, indent=2, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
        os.replace(tmp, self._pointer_path)

    def _resolve_module_dir(self, module_dir_name: str) -> Tuple[Path, Path, str]:
        """Resolve a module directory across primary and extra roots fail-closed (no symlinks, no shadowing)."""
        if not isinstance(module_dir_name, str) or not _SAFE_NAME_RE.match(module_dir_name) or '..' in module_dir_name:
            raise ValueError('module-dir-name-invalid')
        matches: list[Tuple[Path, Path, str]] = []
        roots_with_source = [(self.modules_root, 'builtin')] + [(r, 'extension') for r in self.extra_modules_roots]
        for root, source in roots_with_source:
            candidate = root / module_dir_name
            if candidate.is_symlink():
                raise ValueError('module-dir-missing-or-symlink')
            if candidate.exists():
                if not candidate.is_dir():
                    raise ValueError('module-dir-missing-or-symlink')
                resolved_mod = candidate.resolve()
                try:
                    resolved_mod.relative_to(root)
                except ValueError as exc:
                    raise ValueError('module-dir-escapes-root') from exc
                matches.append((root, resolved_mod, source))
        if not matches:
            raise ValueError('module-dir-missing-or-symlink')
        if len(matches) > 1:
            raise ValueError(f'module-dir-duplicate-across-roots:{module_dir_name}')
        return matches[0]

    def load_manifest(self, module_dir_name: str, *, _check_cross_root_ids: bool = True) -> dict:
        """Load and fail-closed verify manifest.json and entrypoint_sha256 for a module directory."""
        _root, resolved_mod, source = self._resolve_module_dir(module_dir_name)

        manifest_path = resolved_mod / 'manifest.json'
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise ValueError('module-manifest-missing-or-symlink')
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        if not isinstance(manifest, dict) or manifest.get('format') != MODULE_MANIFEST_FORMAT:
            raise ValueError('module-manifest-format-invalid')
        if manifest.get('prototype_only') is not True:
            raise ValueError('module-manifest-prototype-flag-required')
        claimed = manifest.get('manifest_digest')
        if not _is_valid_sha256(claimed):
            raise ValueError('module-manifest-digest-missing')
        body = {k: v for k, v in manifest.items() if k != 'manifest_digest'}
        if _canonical_digest(body) != claimed:
            raise ValueError('module-manifest-tampered')

        ep_name = manifest.get('entrypoint')
        if not isinstance(ep_name, str) or not ep_name.endswith('.py') or '/' in ep_name or '\\' in ep_name or '..' in ep_name:
            raise ValueError('module-entrypoint-invalid')
        ep_path = resolved_mod / ep_name
        if ep_path.is_symlink() or not ep_path.is_file():
            raise ValueError('module-entrypoint-missing-or-symlink')
        actual_ep_sha = 'sha256:' + hashlib.sha256(ep_path.read_bytes()).hexdigest()
        if actual_ep_sha != manifest.get('entrypoint_sha256'):
            raise ValueError('module-entrypoint-tampered')

        raw_deps = manifest.get('dependency_ids')
        if not isinstance(raw_deps, list):
            raise ValueError('module-dependency-ids-invalid')
        mod_id = manifest.get('module_id')
        if not isinstance(mod_id, str) or not _SAFE_NAME_RE.match(mod_id):
            raise ValueError('module-id-invalid')
        seen_deps = set()
        for dep_id in raw_deps:
            if (
                not isinstance(dep_id, str)
                or not _SAFE_NAME_RE.match(dep_id)
                or dep_id == mod_id
                or dep_id in seen_deps
            ):
                raise ValueError('module-dependency-ids-invalid')
            seen_deps.add(dep_id)
        if _check_cross_root_ids and self.extra_modules_roots and source == 'extension':
            for root_idx, scan_root in enumerate((self.modules_root, *self.extra_modules_roots)):
                if scan_root.is_symlink() or not scan_root.is_dir():
                    raise ValueError('modules-root-invalid')
                for entry in sorted(scan_root.iterdir(), key=lambda p: p.name):
                    if (
                        entry.is_symlink()
                        or not entry.is_dir()
                        or entry.name == '__pycache__'
                        or entry.name.startswith('.')
                    ):
                        continue
                    if entry.resolve() == resolved_mod:
                        continue
                    other_manifest_path = entry / 'manifest.json'
                    if other_manifest_path.is_file() and not other_manifest_path.is_symlink():
                        try:
                            other_raw = json.loads(other_manifest_path.read_text(encoding='utf-8'))
                        except Exception:
                            if root_idx == 0:
                                raise
                            continue
                        if isinstance(other_raw, dict) and other_raw.get('module_id') == mod_id:
                            if root_idx == 0:
                                raise ValueError(f'module-id-shadowing-builtin:{mod_id}')
                            raise ValueError(f'module-id-duplicate-across-roots:{mod_id}')
        return {**manifest, '_entrypoint_path': str(ep_path), '_module_source': source}

    def _module_ref(self, manifest: dict) -> Ref:
        return Ref(
            'Veronica Module Artifact Authority',
            str(manifest['module_id']),
            str(manifest['version']),
            str(manifest['manifest_digest']),
        )

    def _auth_pair(self, cmd, purpose: str, now: int):
        auth = dhc.seal_record(
            dhc.ActionAuthorization(
                make_ref(dhc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
                self.bp03_issuer,
                cmd.reference,
                self.lineage,
                now,
                now + 500,
                'allowed',
            ),
            fa.FORMAL_ADMISSION_FORMAT,
        )
        frame = self.trust.make_frame(
            policy_ref=self.authority,
            scope=self.scope,
            execution=cmd.reference,
            artifact=auth.reference,
            artifact_class=fa.FORMAL_ADMISSION_AUTH_CLASS,
            issuer=self.bp03_issuer,
            purpose=purpose,
            reader=self.authority,
            lineage_principal=self.lineage.principal,
            now=now,
        )
        return auth, frame

    def _read_current_record(self, expected_ref: Ref, *, now: int) -> fa.FormalAdmissionRecord:
        frame = self.trust.make_frame(
            policy_ref=self.authority,
            scope=self.scope,
            execution=expected_ref,
            artifact=expected_ref,
            artifact_class='formal-admission-current',
            issuer=self.authority,
            purpose=fa.READ_CURRENT_PURPOSE,
            reader=self.authority,
            lineage_principal=self.lineage.principal,
            now=now,
        )
        return self.store.read_current(
            expected=expected_ref,
            frame=frame,
            reader=self.authority,
            lineage_ref=self.lineage.principal,
            now=now,
            verify=self.trust.verify,
        )

    def _collect_activation_set(self, root_record: fa.FormalAdmissionRecord, *, now: int) -> tuple:
        """Collect transitive dependency closure of authoritative BP02 records for activation-set consumption."""
        collected = [root_record]
        seen = {root_record.module_ref.identity}
        queue = list(root_record.dependency_refs)
        while queue:
            dep_ref = queue.pop(0)
            dep_id = dep_ref.identity
            if dep_id in seen:
                continue
            ptr = self._pointers.get(dep_id)
            if not ptr:
                raise PermissionError(f'module-dependency-not-admitted:{dep_id}')
            dep_rec = self._read_current_record(_decode_ref(ptr['record_ref']), now=now)
            collected.append(dep_rec)
            seen.add(dep_id)
            queue.extend(dep_rec.dependency_refs)
        return tuple(collected)

    def admit_and_activate(self, module_dir_name: str, *, now: int = 20) -> dict:
        with self._lock, self.trust.frame_scope():
            manifest = self.load_manifest(module_dir_name)
            mod_id = str(manifest['module_id'])
            mod_ref = self._module_ref(manifest)
            adm_id = f'adm-{mod_id}'

            # Resolve and verify every declared dependency is currently admitted & active in BP02 (CT649 P3-1 / CT650)
            dep_refs = []
            for dep_id in manifest['dependency_ids']:
                dep_ptr = self._pointers.get(dep_id)
                if not dep_ptr:
                    raise PermissionError(f'module-dependency-not-active:{dep_id}')
                dep_rec = self._read_current_record(_decode_ref(dep_ptr['record_ref']), now=now)
                try:
                    fa.verify_formal_lifecycle_consumption(
                        dep_rec, required_states=('active',), lineage=self.lineage, now=now,
                    )
                except ValueError as exc:
                    raise PermissionError(f'module-dependency-not-active:{dep_id}') from exc
                if dep_rec.module_ref.identity != dep_id:
                    raise ValueError(f'module-dependency-pointer-mismatch:{dep_id}')
                dep_refs.append(dep_rec.module_ref)

            self._seq += 1

            issue_cmd = dhc.seal_record(
                fa.IssueFormalAdmissionCommand(
                    reference=make_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-issue-{mod_id}-{self._seq}'),
                    scope=self.scope,
                    authority=self.authority,
                    lineage=self.lineage,
                    admission_identity=adm_id,
                    module_ref=mod_ref,
                    kernel_freeze_ref=self.freeze_ref,
                    gate_decision_ref=self.gate_ref,
                    dependency_refs=tuple(dep_refs),
                    outcome='admitted',
                    valid_from=now - 5,
                    expires_at=now + DEFAULT_ADMISSION_TTL_TICKS,
                    reason='prototype-module-admission',
                    request=f'req-issue-{mod_id}-{self._seq}',
                    issued_at=now,
                ),
                fa.FORMAL_ADMISSION_FORMAT,
            )
            auth1, frame1 = self._auth_pair(issue_cmd, fa.ISSUE_ADMISSION_PURPOSE, now)
            rcpt1 = self.store.issue_formal_admission(
                selected=issue_cmd,
                observed=issue_cmd,
                authorization=auth1,
                auth_frame=frame1,
                lineage_ref=self.lineage.principal,
                now=now,
                verify=self.trust.verify,
            )

            self._seq += 1
            act_cmd = dhc.seal_record(
                fa.TransitionFormalLifecycleCommand(
                    reference=make_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-act-{mod_id}-{self._seq}'),
                    scope=self.scope,
                    authority=self.authority,
                    lineage=self.lineage,
                    admission_identity=adm_id,
                    expected_previous=rcpt1.entity.reference,
                    target_state='active',
                    reason='prototype-module-activation',
                    request=f'req-act-{mod_id}-{self._seq}',
                    issued_at=now + 1,
                ),
                fa.FORMAL_ADMISSION_FORMAT,
            )
            auth2, frame2 = self._auth_pair(act_cmd, fa.TRANSITION_LIFECYCLE_PURPOSE, now + 1)
            rcpt2 = self.store.transition_formal_lifecycle(
                selected=act_cmd,
                observed=act_cmd,
                authorization=auth2,
                auth_frame=frame2,
                lineage_ref=self.lineage.principal,
                now=now + 1,
                verify=self.trust.verify,
            )
            self._pointers[mod_id] = {
                'admission_identity': adm_id,
                'record_ref': _encode_ref(rcpt2.entity.reference),
            }
            self._save_pointers()
            return {
                'module_id': mod_id,
                'admission_identity': adm_id,
                'state': rcpt2.entity.state,
                'record_digest': rcpt2.entity.reference.digest,
            }

    def deprecate_module(self, module_dir_name: str, *, now: int = 28) -> dict:
        with self._lock, self.trust.frame_scope():
            manifest = self.load_manifest(module_dir_name)
            mod_id = str(manifest['module_id'])
            ptr = self._pointers.get(mod_id)
            if not ptr:
                raise PermissionError(f'module-not-admitted:{mod_id}')
            current = self._read_current_record(_decode_ref(ptr['record_ref']), now=now)
            if current.module_ref != self._module_ref(manifest):
                raise ValueError('module-deprecate-pointer-mismatch')
            self._seq += 1
            dep_cmd = dhc.seal_record(
                fa.TransitionFormalLifecycleCommand(
                    reference=make_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-dep-{mod_id}-{self._seq}'),
                    scope=self.scope,
                    authority=self.authority,
                    lineage=self.lineage,
                    admission_identity=ptr['admission_identity'],
                    expected_previous=current.reference,
                    target_state='deprecated',
                    reason='prototype-module-deprecation',
                    request=f'req-dep-{mod_id}-{self._seq}',
                    issued_at=now,
                ),
                fa.FORMAL_ADMISSION_FORMAT,
            )
            auth, frame = self._auth_pair(dep_cmd, fa.TRANSITION_LIFECYCLE_PURPOSE, now)
            rcpt = self.store.transition_formal_lifecycle(
                selected=dep_cmd,
                observed=dep_cmd,
                authorization=auth,
                auth_frame=frame,
                lineage_ref=self.lineage.principal,
                now=now,
                verify=self.trust.verify,
            )
            self._pointers[mod_id] = {
                'admission_identity': ptr['admission_identity'],
                'record_ref': _encode_ref(rcpt.entity.reference),
            }
            self._save_pointers()
            return {
                'module_id': mod_id,
                'state': rcpt.entity.state,
                'record_digest': rcpt.entity.reference.digest,
            }

    def revoke_module(self, module_dir_name: str, *, now: int = 30) -> dict:
        with self._lock, self.trust.frame_scope():
            manifest = self.load_manifest(module_dir_name)
            mod_id = str(manifest['module_id'])
            ptr = self._pointers.get(mod_id)
            if not ptr:
                raise PermissionError(f'module-not-admitted:{mod_id}')
            current = self._read_current_record(_decode_ref(ptr['record_ref']), now=now)
            if current.module_ref != self._module_ref(manifest):
                raise ValueError('module-revoke-pointer-mismatch')
            self._seq += 1
            rev_cmd = dhc.seal_record(
                fa.TransitionFormalLifecycleCommand(
                    reference=make_ref(fa.FORMAL_ADMISSION_OWNER, f'cmd-rev-{mod_id}-{self._seq}'),
                    scope=self.scope,
                    authority=self.authority,
                    lineage=self.lineage,
                    admission_identity=ptr['admission_identity'],
                    expected_previous=current.reference,
                    target_state='revoked',
                    reason='prototype-module-revocation',
                    request=f'req-rev-{mod_id}-{self._seq}',
                    issued_at=now,
                ),
                fa.FORMAL_ADMISSION_FORMAT,
            )
            auth, frame = self._auth_pair(rev_cmd, fa.TRANSITION_LIFECYCLE_PURPOSE, now)
            rcpt = self.store.transition_formal_lifecycle(
                selected=rev_cmd,
                observed=rev_cmd,
                authorization=auth,
                auth_frame=frame,
                lineage_ref=self.lineage.principal,
                now=now,
                verify=self.trust.verify,
            )
            self._pointers[mod_id] = {
                'admission_identity': ptr['admission_identity'],
                'record_ref': _encode_ref(rcpt.entity.reference),
            }
            self._save_pointers()
            return {
                'module_id': mod_id,
                'state': rcpt.entity.state,
                'record_digest': rcpt.entity.reference.digest,
            }

    def _invoke_in_subprocess(self, ep_path: Path, mod_id: str, payload: dict, expected_sha: str) -> dict:
        clean_env: Dict[str, str] = {
            'PYTHONDONTWRITEBYTECODE': '1',
            'LANG': os.environ.get('LANG', 'C.UTF-8'),
            'LC_ALL': os.environ.get('LC_ALL', 'C.UTF-8'),
        }
        ws_root = os.environ.get('VERONICA_WORKSPACE_SEARCH_ROOT')
        if ws_root is not None:
            clean_env['VERONICA_WORKSPACE_SEARCH_ROOT'] = ws_root

        # Prevent json.dumps from silently coercing Python tuples into JSON arrays across subprocess IPC,
        # while detecting cyclic containers fail-closed without spinning.
        stack: list[Tuple[object, bool]] = [(payload, False)]
        active_ids: set[int] = set()
        while stack:
            cur, exiting = stack.pop()
            if exiting:
                active_ids.discard(id(cur))
                continue
            if isinstance(cur, tuple):
                raise ValueError(f'module-payload-not-strict-json:{mod_id}:tuple')
            if isinstance(cur, (dict, list)):
                cid = id(cur)
                if cid in active_ids:
                    raise ValueError(f'module-payload-not-json-serializable:{mod_id}')
                active_ids.add(cid)
                stack.append((cur, True))
                children = cur.values() if isinstance(cur, dict) else cur
                for item in children:
                    stack.append((item, False))
        try:
            payload_json = json.dumps(payload, ensure_ascii=False)
        except Exception as exc:
            raise ValueError(f'module-payload-not-json-serializable:{mod_id}') from exc
        popen_kwargs: Dict[str, object] = {
            'stdin': subprocess.PIPE,
            'stdout': subprocess.PIPE,
            'stderr': subprocess.PIPE,
            'cwd': str(ep_path.parent),
            'env': clean_env,
        }
        if os.name == 'posix':
            popen_kwargs['start_new_session'] = True
        proc = subprocess.Popen(
            [
                sys.executable,
                '-I',
                '-B',
                '-c',
                _SUBPROCESS_BOOTSTRAP,
                str(ep_path),
                f'veronica_mod_{mod_id.replace("-", "_")}',
                expected_sha,
            ],
            **popen_kwargs,  # type: ignore[arg-type]
        )

        def _terminate_tree() -> None:
            try:
                if os.name == 'posix':
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    proc.kill()
            except OSError:
                try:
                    proc.kill()
                except OSError:
                    pass

        stdout_chunks: list[bytes] = []
        stdout_oversized = [False]
        stderr_oversized = [False]
        payload_bytes = payload_json.encode('utf-8')

        def _feed_stdin(stream) -> None:
            try:
                stream.write(payload_bytes)
            except (BrokenPipeError, OSError):
                pass
            finally:
                try:
                    stream.close()
                except OSError:
                    pass

        def _drain_stream(stream, sink: Optional[list], limit: int, flag: list) -> None:
            total = 0
            try:
                while True:
                    chunk = stream.read(16384)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > limit:
                        flag[0] = True
                        _terminate_tree()
                        break
                    if sink is not None:
                        sink.append(chunk)
            finally:
                try:
                    stream.close()
                except OSError:
                    pass

        assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
        t_in = threading.Thread(target=_feed_stdin, args=(proc.stdin,), daemon=True)
        t_out = threading.Thread(target=_drain_stream, args=(proc.stdout, stdout_chunks, MAX_SUBPROCESS_OUTPUT_BYTES, stdout_oversized), daemon=True)
        t_err = threading.Thread(target=_drain_stream, args=(proc.stderr, None, MAX_SUBPROCESS_STDERR_BYTES, stderr_oversized), daemon=True)
        t_in.start()
        t_out.start()
        t_err.start()
        try:
            try:
                rc = proc.wait(timeout=self._subprocess_timeout_seconds)
            except subprocess.TimeoutExpired as exc:
                raise TimeoutError(f'module-subprocess-timeout:{mod_id}') from exc
        finally:
            # Reap any remaining descendant processes in the isolated process group on all
            # exit paths (normal completion, overflow, or timeout) before joining stream readers.
            _terminate_tree()
            try:
                proc.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                pass
            t_in.join(timeout=2.0)
            t_out.join(timeout=2.0)
            t_err.join(timeout=2.0)

        if stdout_oversized[0] or stderr_oversized[0]:
            raise RuntimeError(f'module-subprocess-output-too-large:{mod_id}')
        raw_stdout = b''.join(stdout_chunks)
        if rc != 0:
            raise RuntimeError(f'module-subprocess-failed:{mod_id}:rc={rc}')
        try:
            envelope = json.loads(raw_stdout.decode('utf-8'))
        except Exception as exc:
            raise RuntimeError(f'module-subprocess-invalid-output:{mod_id}') from exc
        if not isinstance(envelope, dict):
            raise RuntimeError(f'module-subprocess-invalid-output:{mod_id}')
        if envelope.get('ok') is True:
            result = envelope.get('result')
            if not isinstance(result, dict):
                raise RuntimeError(f'module-subprocess-invalid-result:{mod_id}')
            return result
        err_type = envelope.get('error_type')
        err_msg = str(envelope.get('error') or f'module-subprocess-error:{mod_id}')
        if err_type == 'PermissionError':
            raise PermissionError(err_msg)
        if err_type == 'FileNotFoundError':
            raise FileNotFoundError(err_msg)
        if err_type == 'ValueError':
            raise ValueError(err_msg)
        raise RuntimeError(err_msg)

    def invoke_module(
        self,
        module_dir_name: str,
        payload: dict,
        *,
        now: int = 25,
        execution_isolation: Optional[str] = None,
    ) -> dict:
        mode = self._execution_isolation if execution_isolation is None else execution_isolation
        if mode not in ALLOWED_EXECUTION_ISOLATION_MODES:
            raise ValueError(f'module-invalid-execution-isolation:{mode}')
        with self._lock, self.trust.frame_scope():
            manifest = self.load_manifest(module_dir_name)
            mod_id = str(manifest['module_id'])
            mod_ref = self._module_ref(manifest)
            ptr = self._pointers.get(mod_id)
            if not ptr:
                raise PermissionError(f'module-not-admitted:{mod_id}')

            # Authoritative BP02 current read + all three B08 zero-writer consumption guards
            current = self._read_current_record(_decode_ref(ptr['record_ref']), now=now)
            fa.verify_formal_admission_consumption(
                current,
                expected_module_ref=mod_ref,
                expected_freeze_ref=self.freeze_ref,
                lineage=self.lineage,
                now=now,
            )
            fa.verify_formal_lifecycle_consumption(
                current,
                required_states=('active',),
                lineage=self.lineage,
                now=now,
            )
            activation_set = self._collect_activation_set(current, now=now)
            fa.verify_formal_activation_set_consumption(
                activation_set,
                lineage=self.lineage,
                now=now,
            )

            ep_path = Path(manifest['_entrypoint_path'])
            expected_ep_sha = str(manifest['entrypoint_sha256'])
            if mode == 'subprocess':
                result = self._invoke_in_subprocess(ep_path, mod_id, payload, expected_ep_sha)
            else:
                if ep_path.is_symlink() or not ep_path.is_file():
                    raise ValueError('module-entrypoint-missing-or-symlink')
                ep_bytes = ep_path.read_bytes()
                if 'sha256:' + hashlib.sha256(ep_bytes).hexdigest() != expected_ep_sha:
                    raise ValueError('module-entrypoint-tampered')
                mod = types.ModuleType(f'veronica_mod_{mod_id.replace("-", "_")}')
                mod.__file__ = str(ep_path)
                exec(compile(ep_bytes, str(ep_path), 'exec'), mod.__dict__)
                result = mod.handle(payload)
            return {
                'module_id': mod_id,
                'admission_record_digest': current.reference.digest,
                'state': current.state,
                'execution_isolation': mode,
                'result': result,
                'response_digest': _canonical_digest(result),
            }

    def list_modules(self, *, now: int = 25) -> list:
        """Read-only inventory of discovered governed modules and their authoritative BP02 lifecycle state."""
        with self._lock, self.trust.frame_scope():
            all_roots = [self.modules_root, *self.extra_modules_roots]
            for root in all_roots:
                if not root.is_dir() or root.is_symlink():
                    raise ValueError('modules-root-invalid')
            discovered_names: list[str] = []
            seen_names: set[str] = set()
            for root in all_roots:
                for entry in sorted(root.iterdir(), key=lambda p: p.name):
                    if entry.is_symlink():
                        raise ValueError('module-dir-missing-or-symlink')
                    if not entry.is_dir():
                        continue
                    if entry.name == '__pycache__' or entry.name.startswith('.'):
                        continue
                    if entry.name in seen_names:
                        raise ValueError(f'module-dir-duplicate-across-roots:{entry.name}')
                    seen_names.add(entry.name)
                    discovered_names.append(entry.name)
            items = []
            seen_module_ids: dict[str, str] = {}
            for mod_dir_name in sorted(discovered_names):
                manifest = self.load_manifest(mod_dir_name, _check_cross_root_ids=False)
                mod_id = str(manifest['module_id'])
                mod_source = str(manifest.get('_module_source', 'builtin'))
                prev_source = seen_module_ids.get(mod_id)
                if prev_source is not None:
                    if prev_source == 'builtin' or mod_source == 'builtin':
                        raise ValueError(f'module-id-shadowing-builtin:{mod_id}')
                    raise ValueError(f'module-id-duplicate-across-roots:{mod_id}')
                seen_module_ids[mod_id] = mod_source
                ptr = self._pointers.get(mod_id)
                if ptr:
                    current = self._read_current_record(_decode_ref(ptr['record_ref']), now=now)
                    if current.module_ref != self._module_ref(manifest):
                        raise ValueError(f'module-pointer-mismatch:{mod_id}')
                    state = current.state
                    record_digest = current.reference.digest
                else:
                    state = 'unadmitted'
                    record_digest = None
                items.append({
                    'module_dir': mod_dir_name,
                    'module_id': mod_id,
                    'version': str(manifest.get('version', '')),
                    'source': manifest.get('_module_source', 'builtin'),
                    'dependency_ids': list(manifest['dependency_ids']),
                    'state': state,
                    'record_digest': record_digest,
                })
            return items

    def close(self) -> None:
        self.trust.close()


def verify_module_lifecycle_prototype(repo_root: Path, data_dir: Path) -> dict:
    """End-to-end verification of governed module admission, invocation, cold restart, and revocation."""
    root = Path(repo_root).resolve()
    modules_root = root / 'modules'
    target_data = Path(data_dir).resolve()
    if target_data.exists() and any(target_data.iterdir()):
        raise ValueError('module-lifecycle-data-dir-not-empty')
    target_data.mkdir(parents=True, exist_ok=True)

    sample_payload = {'message': 'hello-veronica-b08'}
    dep_payload = {'entries': ['event-1', 'event-2']}
    host1 = GovernedModuleHost(target_data, modules_root)
    try:
        # 1. Unadmitted module invocation & dependency-missing admission MUST fail closed
        unadmitted_blocked = False
        try:
            host1.invoke_module('echo_governed_module', sample_payload, now=25)
        except PermissionError:
            unadmitted_blocked = True
        if not unadmitted_blocked:
            raise RuntimeError('unadmitted-module-was-not-blocked')

        dep_missing_blocked = False
        try:
            host1.admit_and_activate('audit_summary_module', now=20)
        except PermissionError as exc:
            if 'module-dependency-not-active:echo-governed-module' in str(exc):
                dep_missing_blocked = True
        if not dep_missing_blocked:
            raise RuntimeError('dependent-module-missing-dep-was-not-blocked')

        # 2. Admit + activate echo_governed_module then audit_summary_module via BP02 FormalAdmissionStore, then invoke
        adm_info = host1.admit_and_activate('echo_governed_module', now=20)
        dep_adm = host1.admit_and_activate('audit_summary_module', now=22)
        inv1 = host1.invoke_module('echo_governed_module', sample_payload, now=25)
        dep_inv1 = host1.invoke_module('audit_summary_module', dep_payload, now=25)
    finally:
        host1.close()

    # 3. Cold restart: reopen GovernedModuleHost against exact same bp02_formal_admission.sqlite
    host2 = GovernedModuleHost(target_data, modules_root)
    try:
        inv2 = host2.invoke_module('echo_governed_module', sample_payload, now=26)
        if inv2['response_digest'] != inv1['response_digest']:
            raise RuntimeError('module-cold-restart-response-digest-drift')
        dep_inv2 = host2.invoke_module('audit_summary_module', dep_payload, now=26)
        if dep_inv2['response_digest'] != dep_inv1['response_digest']:
            raise RuntimeError('dependent-module-cold-restart-response-digest-drift')

        # 4. Revoke echo_governed_module -> both echo and dependent audit_summary MUST fail closed
        rev_info = host2.revoke_module('echo_governed_module', now=30)
        revoked_blocked = False
        try:
            host2.invoke_module('echo_governed_module', sample_payload, now=35)
        except ValueError as exc:
            if 'formal-admission-revoked' in str(exc) or 'formal-lifecycle-state-blocked' in str(exc):
                revoked_blocked = True
        if not revoked_blocked:
            raise RuntimeError('revoked-module-was-not-blocked')

        cascading_revocation_blocked = False
        try:
            host2.invoke_module('audit_summary_module', dep_payload, now=35)
        except ValueError as exc:
            if 'formal-lifecycle-state-blocked' in str(exc):
                cascading_revocation_blocked = True
        if not cascading_revocation_blocked:
            raise RuntimeError('cascading-revocation-was-not-blocked')
    finally:
        host2.close()

    body = {
        'format': MODULE_LIFECYCLE_REPORT_FORMAT,
        'verified': True,
        'module_id': adm_info['module_id'],
        'dependent_module_id': dep_adm['module_id'],
        'unadmitted_invocation_blocked': True,
        'dependent_module_missing_dep_blocked': True,
        'admitted_and_activated_state': adm_info['state'],
        'cold_restart_invocation_verified': True,
        'response_digest': inv1['response_digest'],
        'dependent_module_response_digest': dep_inv1['response_digest'],
        'revoked_state': rev_info['state'],
        'revoked_invocation_blocked': True,
        'cascading_revocation_blocked': True,
        'bp02_store_exists': (target_data / 'bp02_formal_admission.sqlite').is_file(),
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'module_lifecycle_report_digest': _canonical_digest(body),
    }
