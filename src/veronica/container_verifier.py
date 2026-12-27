"""5-service read-only Docker Compose container stack verifier (CT620/CT621).

Provides:
  1. Static fail-closed contract validation for Dockerfile, .dockerignore, and Compose manifests
     (zero-Docker-required, safe for dual-Python CI).
  2. Live 5-container Docker Compose verification: build, boot with read_only rootfs &
     non-root user, HMAC-SHA256 401 anti-tamper/anti-replay, /v1/topology/health aggregate
     health check, all 8 fixed functional targets over container network, sequential SIGKILL
     isolated recovery across all 5 containers (bp01, bp03, bp02, bp04, gateway) with
     identical observation_digest, /tmp Read-only file system enforcement, and guaranteed
     `docker compose down -v --remove-orphans` teardown.

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: verifies the AP00 local/staging container prototype; does NOT constitute
formal ContractArtifactGate, ApplicationDependencyLockGate, PlatformIntegrationGate,
DeploymentQualificationGate, or ProductionApproval.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import secrets
import shlex
import socket
import subprocess
import sys
import tempfile
import time
from typing import Optional
from urllib import error as urlerror, request as urlrequest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.dependency_lock_verifier import verify_runtime_candidate_lock
from veronica.governed_agent_runner import verify_agent_audit_snapshot
from veronica.multi_process_topology import (
    _signed_http_json,
    sign_interservice_headers,
)
from veronica.tenant_runtime import verify_audit_snapshot, verify_module_audit_snapshot


CONTAINER_STACK_FORMAT = 'veronica-ap00-container-stack-v1'
MULTITENANT_CONTAINER_FORMAT = 'veronica-ap00-multitenant-container-v1'
A3_CONTAINER_STACK_FORMAT = 'veronica-ap00-a3-container-stack-v1'
K8S_A3_CONTRACTS_FORMAT = 'veronica-ap00-k8s-a3-contracts-v1'
K8S_PREVIEW_CONTRACTS_FORMAT = 'veronica-ap00-k8s-preview-contracts-v1'
A3_MULTI_REPLICA_FORMAT = 'veronica-ap00-a3-multi-replica-v1'
BLUEPRINT_REVISION = 'veronica-blueprint-kernel-v1-revision-0036'
_K8S_PREVIEW_REQUIRED_FILES = (
    'README.md',
    'kustomization.yaml',
    'preview-stack.yaml',
    'render_preview_manifests.py',
    'veronica-a3-preview-patch.yaml',
)
_K8S_INLINE_PG_CREDS_RE = re.compile(r'postgres(?:ql)?://[^\s"\']*@', re.IGNORECASE)
_K8S_SECRET_KIND_RE = re.compile(r'''(?m)^\s*kind:\s*["']?Secret["']?(?:\s+#.*)?\s*$''')
_K8S_PRIVATE_KEY_RE = re.compile(r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----')
_K8S_INLINE_DSN_VALUE_RE = re.compile(r'''(?m)^\s*-\s*name:\s*["']?VERONICA_AGENT_POSTGRES_DSN["']?\s*\n\s*value\s*:''')
_K8S_REQUIRED_FILES = (
    'deployment.yaml',
    'service.yaml',
    'pdb.yaml',
    'networkpolicy.yaml',
    'configmap.example.yaml',
    'README.md',
)
_FIVE_PROCESS_COMPOSE_REL = 'deploy/compose/five-process.yaml'
_MULTITENANT_COMPOSE_REL = 'deploy/compose/multitenant.yaml'
_A3_COMPOSE_REL = 'compose.yaml'
EXPECTED_SERVICES = ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')
EXPECTED_VOLUMES = ('bp03_data', 'bp02_data', 'bp01_data', 'bp04_data')


def _canonical_digest(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


def _honest_maturity() -> dict:
    return {
        'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
        'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
        'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
        'deployment_qualified': False,
        'production_approved': PRODUCTION_APPROVED,
        'original_parents_open': 8600,
        'r36_49_formal_status': 'not_executed',
    }


def _cleanup_container_bind_dirs(
    run_docker,
    image_tag: str,
    dirs: tuple,
) -> None:
    """Clear container-owned bind-mount contents using `image_tag`'s non-root UID before host rmtree.

    On Linux hosts, files/subdirectories created inside `/var/lib/veronica` by the container's
    non-root `veronica` UID cannot be unlinked by the unprivileged host runner UID during
    `TemporaryDirectory` cleanup. Rejects symlink mount roots fail-closed and propagates any
    Docker cleanup errors so teardown failures are never masked silently.
    """
    existing = []
    for raw_dir in dirs:
        p = Path(raw_dir)
        if p.is_symlink():
            raise ValueError(f'container-cleanup-symlink-root-forbidden:{p}')
        if not p.exists():
            continue
        if not p.is_dir():
            raise ValueError(f'container-cleanup-non-dir-mount:{p}')
        if any(p.iterdir()):
            existing.append(p)
    if not existing:
        return
    mounts = []
    targets = []
    for idx, p in enumerate(existing):
        mount_target = f'/tmp/veronica_cleanup_{idx}'
        mounts.extend(['-v', f'{p}:{mount_target}'])
        targets.append(mount_target)
    clean_code = '\n'.join([
        'import os, pathlib, shutil, sys',
        'for root in sys.argv[1:]:',
        '    p = pathlib.Path(root)',
        '    if not p.is_dir() or p.is_symlink():',
        '        continue',
        '    for entry in list(p.iterdir()):',
        '        if entry.is_dir() and not entry.is_symlink():',
        '            for cur, _, _ in os.walk(entry):',
        '                os.chmod(cur, 0o700)',
        '            shutil.rmtree(entry, ignore_errors=False)',
        '        else:',
        '            entry.unlink()',
    ])
    res = run_docker(
        [
            'run', '--rm',
            '--cap-drop=ALL', '--security-opt=no-new-privileges',
            *mounts,
            '--entrypoint', '/opt/veronica-a3-venv/bin/python',
            image_tag, '-B', '-c', clean_code, *targets,
        ],
        timeout=30.0,
    )
    if res.returncode != 0:
        detail = (res.stderr or res.stdout or '').strip()
        raise RuntimeError(f'container-cleanup-failed:{res.returncode}:{detail}')


def _assert_a3_image_nonroot(run_docker, image_tag: str, prefix: str) -> None:
    """Verify the target A3 image runs as a non-zero UID before launching containers."""
    uid_res = run_docker(
        [
            'run', '--rm',
            '--entrypoint', '/opt/veronica-a3-venv/bin/python',
            image_tag, '-B', '-c', 'import os; print(os.getuid())',
        ],
        timeout=30.0,
    )
    if uid_res.returncode != 0:
        detail = (uid_res.stderr or uid_res.stdout or '').strip()
        raise RuntimeError(f'{prefix}-image-uid-check-failed:{uid_res.returncode}:{detail}')
    uid_text = uid_res.stdout.strip()
    if not uid_text.isdigit() or int(uid_text) != 10001:
        raise RuntimeError(f'{prefix}-image-must-be-nonroot-uid-10001:{uid_text!r}')


def _teardown_a3_resources(
    run_docker,
    *,
    containers: list,
    net_name: str,
    network_created: bool,
    bind_dirs: tuple,
    image_tag: str,
    remove_image: bool,
    image_built: bool,
    prefix: str,
) -> None:
    """Isolate each teardown phase so an earlier timeout/error never skips bind-dir or image cleanup."""
    cleanup_errors = []

    def _run_step(label: str, fn) -> None:
        try:
            fn()
        except Exception as exc:
            cleanup_errors.append(f'{label}:{exc}')

    def _checked(args: list, timeout: float, label: str) -> None:
        res = run_docker(args, timeout=timeout)
        if res.returncode != 0:
            detail = (res.stderr or res.stdout or '').strip()
            raise RuntimeError(f'{label}-rc-{res.returncode}:{detail}')

    if containers:
        _run_step('rm-containers', lambda: _checked(['rm', '-f', *containers], 30.0, 'rm-containers'))
    if network_created:
        _run_step('rm-network', lambda: _checked(['network', 'rm', net_name], 20.0, 'rm-network'))
    _run_step('cleanup-bind-dirs', lambda: _cleanup_container_bind_dirs(run_docker, image_tag, bind_dirs))
    if remove_image and image_built:
        _run_step('rmi-image', lambda: _checked(['rmi', '-f', image_tag], 30.0, 'rmi-image'))

    if cleanup_errors and sys.exc_info()[1] is None:
        raise RuntimeError(f'{prefix}-cleanup-failed:' + ';'.join(cleanup_errors))


def _normalize_dockerfile_instruction(line: str) -> str:
    """Uppercase Dockerfile instruction keyword while preserving case-sensitive arguments."""
    parts = line.split(None, 1)
    if not parts:
        return ''
    return parts[0].upper() + (' ' + parts[1] if len(parts) > 1 else '')


def _split_leading_copy_flag(body: str) -> Optional[tuple]:
    """Split one leading quote-aware `--flag` token and remainder, returning None on unclosed quotes."""
    in_single = False
    in_double = False
    escaped = False
    idx = 0
    n = len(body)
    while idx < n:
        ch = body[idx]
        if in_single:
            if ch == "'":
                in_single = False
        elif in_double:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double = False
        else:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == "'":
                in_single = True
            elif ch == '"':
                in_double = True
            elif ch.isspace():
                break
        idx += 1
    if in_single or in_double or escaped:
        return None
    raw_flag = body[:idx]
    rest = body[idx:].strip()
    try:
        flag_toks = shlex.split(raw_flag)
    except ValueError:
        return None
    if len(flag_toks) != 1 or not flag_toks[0].startswith('--'):
        return None
    flag_tok = flag_toks[0]
    if '=' in flag_tok:
        flag_name, flag_val = flag_tok.split('=', 1)
        if flag_name not in ('--from', '--chown', '--chmod') or not flag_val.strip():
            return None
    elif flag_tok != '--link':
        return None
    return flag_tok, rest


def _parse_dockerfile_copy(line: str) -> Optional[tuple]:
    """Parse a COPY instruction into `(flags, sources, dest)`."""
    body = line[4:].strip()
    if not body:
        return None
    flags = []
    while body.startswith('--'):
        flag_split = _split_leading_copy_flag(body)
        if flag_split is None:
            return None
        flag_tok, body = flag_split
        flags.append(flag_tok)
    if not body:
        return None
    if body.startswith('['):
        try:
            items = json.loads(body)
        except Exception:
            return None
        if not isinstance(items, list) or len(items) < 2 or not all(isinstance(x, str) and bool(x.strip()) for x in items):
            return None
        return flags, items[:-1], items[-1]
    try:
        items = shlex.split(body)
    except ValueError:
        return None
    if len(items) < 2 or not all(bool(x.strip()) for x in items):
        return None
    return flags, items[:-1], items[-1]


def _normalize_dockerfile_copy_dest(workdir: str, raw_dest: str) -> str:
    """Normalize a COPY destination against WORKDIR while preserving directory trailing-slash semantics."""
    is_dir_dest = raw_dest in ('.', '..') or raw_dest.endswith(('/', '/.', '/..'))
    joined = raw_dest if raw_dest.startswith('/') else posixpath.join(workdir or '/', raw_dest)
    norm = posixpath.normpath(joined)
    if is_dir_dest and norm != '/':
        return norm + '/'
    return norm


def _parse_dockerfile_env(line: str, env_vars: dict) -> None:
    """Update stage environment mapping from an ENV instruction."""
    body = line[3:].strip()
    if not body:
        return
    try:
        tokens = shlex.split(body)
    except ValueError:
        tokens = body.split()
    if tokens and '=' in tokens[0]:
        for tok in tokens:
            if '=' in tok:
                k, v = tok.split('=', 1)
                if k:
                    env_vars[k] = v
    else:
        parts = body.split(None, 1)
        if len(parts) == 2:
            env_vars[parts[0]] = parts[1]


def _split_unconditional_and_subcommands(cmd: str) -> Optional[list]:
    """Split a RUN command strictly on unquoted `&&`, rejecting conditional/redirection shell operators."""
    segments = []
    buf = []
    in_single = False
    in_double = False
    escaped = False
    idx = 0
    while idx < len(cmd):
        ch = cmd[idx]
        if in_single:
            buf.append(ch)
            if ch == "'":
                in_single = False
            idx += 1
            continue
        if in_double:
            if not escaped and cmd[idx:idx + 2] == '$(':
                return None
            if not escaped and ch == '`':
                return None
            buf.append(ch)
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double = False
            idx += 1
            continue
        if ch == "'":
            in_single = True
            buf.append(ch)
            idx += 1
            continue
        if ch == '"':
            in_double = True
            buf.append(ch)
            idx += 1
            continue
        if ch == '\\' and idx + 1 < len(cmd):
            buf.append(ch)
            buf.append(cmd[idx + 1])
            idx += 2
            continue
        if cmd[idx:idx + 2] == '&&':
            segments.append(''.join(buf))
            buf = []
            idx += 2
            continue
        if cmd[idx:idx + 2] in ('||', '$(', '>>', '<<') or ch in (';', '|', '&', '>', '<', '`', '\n'):
            return None
        buf.append(ch)
        idx += 1
    if in_single or in_double or escaped:
        return None
    segments.append(''.join(buf))
    parsed = []
    for seg in segments:
        seg_s = seg.strip()
        if not seg_s:
            return None
        try:
            toks = shlex.split(seg_s)
        except ValueError:
            return None
        if not toks:
            return None
        parsed.append(toks)
    return parsed


def _parse_dockerfile_stages(df_text: str) -> list:
    """Parse multi-stage Dockerfile instructions case-insensitively into per-stage metadata."""
    if df_text.startswith('\ufeff'):
        raise ValueError('container-contract-dockerfile-unsupported-bom')
    normalized_text = df_text.replace('\r\n', '\n')
    if '\r' in normalized_text:
        raise ValueError('container-contract-dockerfile-unsupported-cr')
    logical_lines = []
    buf = ''
    in_cont = False
    seen_instruction = False
    for raw_line in normalized_text.split('\n'):
        stripped = raw_line.strip()
        if not in_cont and not seen_instruction:
            esc_match = re.match(r'^#\s*escape\s*=\s*(.+)$', stripped, re.IGNORECASE)
            if esc_match:
                esc_val = esc_match.group(1).strip()
                if esc_val != '\\':
                    raise ValueError(f'container-contract-dockerfile-unsupported-escape:{esc_val}')
                continue
            syn_match = re.match(r'^#\s*syntax\s*=\s*(.+)$', stripped, re.IGNORECASE)
            if syn_match:
                raise ValueError(f'container-contract-dockerfile-unsupported-syntax:{syn_match.group(1).strip()}')
        if not stripped or stripped.startswith('#'):
            continue
        seen_instruction = True
        piece = raw_line.lstrip() if (not in_cont or (buf and buf[-1].isspace())) else raw_line
        candidate = piece.rstrip()
        slash_count = len(candidate) - len(candidate.rstrip('\\'))
        if slash_count > 1:
            raise ValueError(f'container-contract-dockerfile-ambiguous-backslash:{raw_line.strip()}')
        if slash_count == 1:
            buf += candidate[:-1]
            in_cont = True
            continue
        buf += candidate
        if buf.strip():
            logical_lines.append((in_cont, _normalize_dockerfile_instruction(buf.strip())))
        buf = ''
        in_cont = False
    if in_cont or buf.strip():
        raise ValueError('container-contract-dockerfile-dangling-continuation')

    stages = []
    stage_meta = {}
    current = None
    for is_cont, line in logical_lines:
        from_match = re.match(
            r'^FROM\s+(?:--platform=\S+\s+)?([^\s]+)(?:\s+AS\s+([^\s]+))?$',
            line,
            re.IGNORECASE,
        )
        if from_match:
            base_img = from_match.group(1).strip()
            stage_name = (from_match.group(2) or '').strip().lower()
            parent = stage_meta.get(base_img.lower(), {})
            current = {
                'name': stage_name,
                'base': base_img.lower() if base_img.lower() in stage_meta else base_img,
                'instructions': [line],
                'raw_text': line,
                'effective_user': parent.get('effective_user', ''),
                'effective_entrypoint': parent.get('effective_entrypoint', ''),
                'effective_cmd': parent.get('effective_cmd', ''),
                'workdir': parent.get('workdir', '/'),
                'env_vars': dict(parent.get('env_vars', {})),
                'copy_ops': [],
                'add_ops': [],
                'run_cmds': [],
                'has_healthcheck': False,
            }
            stages.append(current)
            if stage_name:
                stage_meta[stage_name] = current
            continue
        if current is None:
            if re.match(r'^ARG(?:\s|$)', line, re.IGNORECASE):
                continue
            raise ValueError(f'container-contract-dockerfile-instruction-before-from:{line}')
        if re.match(r'^ONBUILD(?:\s|$)', line, re.IGNORECASE):
            raise ValueError(f'container-contract-dockerfile-unsupported-onbuild:{line}')
        if re.match(r'^SHELL(?:\s|$)', line, re.IGNORECASE):
            raise ValueError(f'container-contract-dockerfile-unsupported-shell:{line}')
        if re.match(r'^VOLUME(?:\s|$)', line, re.IGNORECASE):
            raise ValueError(f'container-contract-dockerfile-unsupported-volume:{line}')
        if re.match(r'^(?:COPY|ADD|RUN)\b.*<<', line, re.IGNORECASE):
            raise ValueError(f'container-contract-dockerfile-unsupported-heredoc:{line}')
        if re.match(r'^USER(?:\s|$)', line, re.IGNORECASE):
            if is_cont:
                raise ValueError(f'container-contract-dockerfile-multiline-user-forbidden:{line}')
            user_match = re.match(r'^USER\s+([^\s:]+)(?::([^\s:]+))?$', line, re.IGNORECASE)
            if not user_match:
                raise ValueError(f'container-contract-dockerfile-invalid-user:{line}')
            current['instructions'].append(line)
            current['raw_text'] += '\n' + line
            uid_name = user_match.group(1).strip()
            gid_name = user_match.group(2).strip() if user_match.group(2) is not None else ''
            effective = uid_name if not gid_name else f'{uid_name}:{gid_name}'
            current['effective_user'] = effective
            if current['name']:
                stage_meta[current['name']]['effective_user'] = effective
            continue
        current['instructions'].append(line)
        current['raw_text'] += '\n' + line
        if re.match(r'^HEALTHCHECK\s+NONE\b', line, re.IGNORECASE):
            current['has_healthcheck'] = False
        elif re.match(r'^HEALTHCHECK\b', line, re.IGNORECASE):
            current['has_healthcheck'] = True
        elif re.match(r'^ENTRYPOINT\s+', line, re.IGNORECASE):
            current['effective_entrypoint'] = line
        elif re.match(r'^CMD\s+', line, re.IGNORECASE):
            current['effective_cmd'] = line
        elif re.match(r'^ENV\s+', line, re.IGNORECASE):
            _parse_dockerfile_env(line, current['env_vars'])
        elif re.match(r'^WORKDIR\s+', line, re.IGNORECASE):
            wd_arg = line[7:].strip()
            if wd_arg.startswith('/'):
                current['workdir'] = posixpath.normpath(wd_arg)
            else:
                current['workdir'] = posixpath.normpath(posixpath.join(current.get('workdir', '/'), wd_arg))
        elif re.match(r'^COPY(?:\s|$)', line, re.IGNORECASE):
            parsed_copy = _parse_dockerfile_copy(line)
            if parsed_copy is None:
                raise ValueError(f'container-contract-dockerfile-invalid-copy:{line}')
            flags, srcs, raw_dest = parsed_copy
            resolved_dest = _normalize_dockerfile_copy_dest(current.get('workdir', '/'), raw_dest)
            current['copy_ops'].append((flags, srcs, resolved_dest))
        elif re.match(r'^ADD(?:\s|$)', line, re.IGNORECASE):
            current['add_ops'].append(line)
        elif re.match(r'^RUN(?:\s|$)', line, re.IGNORECASE):
            current['run_cmds'].append(line[3:].strip())
    return stages


def _validate_app_base_and_uid(
    app_base: Optional[dict],
    *,
    extra_stages: tuple = (),
    err_prefix: str,
) -> None:
    """Validate `app-base` Python base image, exact parsed COPY/ENV, and strict unconditional UID 10001 creation."""
    if app_base is None or app_base['base'] != 'python:3.14-slim':
        raise ValueError(f'{err_prefix}-dockerfile-missing:FROM python:3.14-slim')
    if not any(
        _flags == [] and _srcs == ['modules'] and _dest == '/app/modules'
        for _flags, _srcs, _dest in app_base['copy_ops']
    ):
        raise ValueError(f'{err_prefix}-dockerfile-missing:COPY modules /app/modules')
    expected_app_base_copies = [
        ([], ['pyproject.toml'], '/app/pyproject.toml'),
        ([], ['src/veronica'], '/app/src/veronica'),
        ([], ['spec/contract/source_inputs'], '/app/spec/contract/source_inputs'),
        ([], ['modules'], '/app/modules'),
        ([], ['extensions/skills'], '/app/extensions/skills'),
        ([], ['plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md'], '/app/plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md'),
    ]
    if app_base['env_vars'].get('PYTHONDONTWRITEBYTECODE') != '1':
        raise ValueError(f'{err_prefix}-dockerfile-missing:PYTHONDONTWRITEBYTECODE=1')

    expected_setup_cmds = [
        ['useradd', '--create-home', '--uid', '10001', 'veronica'],
        ['mkdir', '-p', '/var/lib/veronica', '/etc/veronica'],
        ['chown', '-R', 'veronica:veronica', '/var/lib/veronica'],
    ]
    if len(app_base['run_cmds']) != 1 or _split_unconditional_and_subcommands(app_base['run_cmds'][0]) != expected_setup_cmds:
        raise ValueError(f'{err_prefix}-dockerfile-nonroot-uid-10001-required')
    if app_base['effective_user'] != 'veronica':
        raise ValueError(f"{err_prefix}-dockerfile-nonroot-required:app-base:{app_base['effective_user']}")

    for stage in (app_base, *extra_stages):
        if stage is None:
            continue
        if stage.get('add_ops'):
            raise ValueError(f'{err_prefix}-dockerfile-nonroot-uid-tampered')
        for _flags, _srcs, norm_dest in stage.get('copy_ops', ()):
            if norm_dest == '/etc' or norm_dest.startswith('/etc/'):
                raise ValueError(f'{err_prefix}-dockerfile-nonroot-uid-tampered')
        if stage is not app_base and stage.get('run_cmds'):
            raise ValueError(f'{err_prefix}-dockerfile-nonroot-uid-tampered')
    if app_base['copy_ops'] != expected_app_base_copies:
        raise ValueError(f'{err_prefix}-dockerfile-unexpected-copy')


def _strip_yaml_comment(line: str) -> str:
    """Strip unquoted YAML `# ...` comments while preserving `#` inside single/double quotes."""
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if in_double:
            if escaped:
                escaped = False
            elif ch == '\\':
                escaped = True
            elif ch == '"':
                in_double = False
            continue
        if in_single:
            if ch == "'":
                in_single = False
            continue
        if ch == '"':
            in_double = True
        elif ch == "'":
            in_single = True
        elif ch == '#' and (idx == 0 or line[idx - 1] in (' ', '\t')):
            return line[:idx].rstrip(' \t')
    return line.rstrip(' \t')


def _scan_yaml_quoted(text: str) -> tuple:
    """Scan a YAML single- or double-quoted scalar starting at index 0 -> (value, end_index)."""
    q = text[0]
    idx = 1
    out = []
    while idx < len(text):
        ch = text[idx]
        if q == '"':
            if ch == '\\':
                raise ValueError(f'compose-yaml-double-quoted-escape-unsupported:{text}')
            if ch == '"':
                return ''.join(out), idx + 1
            out.append(ch)
            idx += 1
        else:
            if ch == "'":
                if idx + 1 < len(text) and text[idx + 1] == "'":
                    out.append("'")
                    idx += 2
                    continue
                return ''.join(out), idx + 1
            out.append(ch)
            idx += 1
    raise ValueError(f'compose-yaml-unterminated-quote:{text}')


def _unquote_yaml_scalar(raw: str, *, in_flow: bool = False) -> str:
    val = raw.strip(' \t')
    if not val:
        return ''
    if val[0] in ('"', "'"):
        unquoted, end_idx = _scan_yaml_quoted(val)
        if end_idx != len(val):
            raise ValueError(f'compose-yaml-unsupported-scalar:{val}')
        return unquoted
    if val[0] in ('!', '&', '*', '|', '>', '{', '[', '@', '`', '%', ',', ']', '}'):
        raise ValueError(f'compose-yaml-unsupported-syntax:{val}')
    if val[0] in ('-', '?', ':') and (len(val) == 1 or val[1] in (' ', '\t')):
        raise ValueError(f'compose-yaml-unsupported-syntax:{val}')
    if '"' in val or "'" in val:
        raise ValueError(f'compose-yaml-unsupported-quote:{val}')
    if '[' in val or ']' in val:
        raise ValueError(f'compose-yaml-unsupported-flow:{val}')
    if re.search(r':(?:[ \t]|$)', val):
        raise ValueError(f'compose-yaml-unsupported-mapping-or-colon:{val}')
    if in_flow and (',' in val or '{' in val or '}' in val):
        raise ValueError(f'compose-yaml-unsupported-flow:{val}')
    return val


def _parse_yaml_flow_list(raw: str) -> list:
    """Parse a flat unquoted YAML flow sequence `[a, b]` fail-closed."""
    text = raw.strip(' \t')
    if not (text.startswith('[') and text.endswith(']')):
        raise ValueError(f'compose-yaml-unsupported-flow:{raw}')
    inner = text[1:-1].strip(' \t')
    if not inner:
        return []
    items = []
    idx = 0
    while idx < len(inner):
        while idx < len(inner) and inner[idx] in (' ', '\t'):
            idx += 1
        if idx >= len(inner):
            raise ValueError(f'compose-yaml-unsupported-flow:{raw}')
        if inner[idx] in ('"', "'"):
            item_val, end_rel = _scan_yaml_quoted(inner[idx:])
            items.append(item_val)
            idx += end_rel
            while idx < len(inner) and inner[idx] in (' ', '\t'):
                idx += 1
            if idx < len(inner):
                if inner[idx] != ',':
                    raise ValueError(f'compose-yaml-unsupported-flow:{raw}')
                idx += 1
                if idx >= len(inner):
                    raise ValueError(f'compose-yaml-unsupported-flow:{raw}')
            continue
        comma_pos = inner.find(',', idx)
        if comma_pos == -1:
            part = inner[idx:].strip(' \t')
            if not part:
                raise ValueError(f'compose-yaml-unsupported-flow:{raw}')
            items.append(_unquote_yaml_scalar(part, in_flow=True))
            break
        part = inner[idx:comma_pos].strip(' \t')
        if not part:
            raise ValueError(f'compose-yaml-unsupported-flow:{raw}')
        items.append(_unquote_yaml_scalar(part, in_flow=True))
        idx = comma_pos + 1
        if idx >= len(inner):
            raise ValueError(f'compose-yaml-unsupported-flow:{raw}')
    return items


def _parse_yaml_scalar_or_flow(raw: str):
    val = raw.strip(' \t')
    if not val:
        return ''
    if val[0] == '[':
        return _parse_yaml_flow_list(val)
    return _unquote_yaml_scalar(val)


def _split_yaml_mapping_entry(text: str):
    """Split a comment-free YAML mapping line into (key, raw_value), supporting quoted keys."""
    if text and text[0] in ('"', "'"):
        key, idx = _scan_yaml_quoted(text)
        while idx < len(text) and text[idx] in (' ', '\t'):
            idx += 1
        if idx >= len(text) or text[idx] != ':':
            return None
        rest = text[idx + 1:]
        if rest and rest[0] not in (' ', '\t'):
            return None
        return key, rest.strip(' \t')
    for idx, ch in enumerate(text):
        if ch == ':' and (idx + 1 == len(text) or text[idx + 1] in (' ', '\t')):
            key = text[:idx].strip(' \t')
            if not key or re.fullmatch(r'[A-Za-z0-9._-]+', key) is None:
                return None
            return key, text[idx + 1:].strip(' \t')
    return None


def _parse_yaml_node(tokens: list, idx: int, expected_indent: int) -> tuple:
    """Parse a deterministic YAML mapping or sequence block preserving exact nesting."""
    _, text0 = tokens[idx]
    if text0 == '-' or text0.startswith('- '):
        seq = []
        while idx < len(tokens):
            ind, text = tokens[idx]
            if ind != expected_indent or not (text == '-' or text.startswith('- ')):
                break
            rest = text[1:].strip(' \t')
            idx += 1
            if not rest:
                if idx < len(tokens) and tokens[idx][0] > expected_indent:
                    child, idx = _parse_yaml_node(tokens, idx, tokens[idx][0])
                    seq.append(child)
                else:
                    seq.append(None)
            else:
                seq.append(_parse_yaml_scalar_or_flow(rest))
        return seq, idx

    mapping = {}
    while idx < len(tokens):
        ind, text = tokens[idx]
        if ind != expected_indent or text == '-' or text.startswith('- '):
            break
        kv = _split_yaml_mapping_entry(text)
        if kv is None:
            raise ValueError(f'compose-yaml-unsupported-line:{text}')
        key, val_str = kv
        if key in mapping:
            raise ValueError(f'compose-yaml-duplicate-key:{key}')
        idx += 1
        if val_str:
            mapping[key] = _parse_yaml_scalar_or_flow(val_str)
        elif idx < len(tokens):
            next_ind, next_text = tokens[idx]
            if next_ind > expected_indent or (
                next_ind == expected_indent and (next_text == '-' or next_text.startswith('- '))
            ):
                child, idx = _parse_yaml_node(tokens, idx, next_ind)
                mapping[key] = child
            else:
                mapping[key] = None
        else:
            mapping[key] = None
    return mapping, idx


def _parse_compose_doc(compose_text: str) -> dict:
    """Parse comment-stripped top-level Compose document (`services`, `volumes`, etc.)."""
    if compose_text.startswith('\ufeff'):
        raise ValueError('compose-yaml-unsupported-bom')
    tokens = []
    for raw_line in compose_text.splitlines():
        clean = _strip_yaml_comment(raw_line)
        if not clean.strip(' \t'):
            continue
        leading = clean[:len(clean) - len(clean.lstrip(' \t'))]
        if '\t' in leading:
            raise ValueError(f'compose-yaml-tab-indent-forbidden:{clean}')
        indent = len(leading)
        tokens.append((indent, clean.strip(' \t')))
    if not tokens:
        return {}
    doc, end_idx = _parse_yaml_node(tokens, 0, tokens[0][0])
    if end_idx != len(tokens):
        raise ValueError(f'compose-yaml-unparsed-trailing-token:{tokens[end_idx][1]}')
    return doc if isinstance(doc, dict) else {}


def _compose_env_keys(svc: dict) -> set:
    env = svc.get('environment')
    if isinstance(env, dict):
        return set(env.keys())
    if isinstance(env, list):
        keys = set()
        for item in env:
            if not isinstance(item, str) or not item:
                continue
            key = item.split('=', 1)[0]
            if key:
                keys.add(key)
        return keys
    return set()


def _compose_list_contains(svc: dict, key: str, expected_item: str) -> bool:
    val = svc.get(key)
    if not isinstance(val, list):
        return False
    return any(isinstance(item, str) and item == expected_item for item in val)


def _check_compose_build_cfg(
    build_cfg: object,
    *,
    expected_context: str,
    expected_target: str,
    repo_root: Path,
    compose_dir: Path,
    dockerfile_err: str,
    context_err: str,
    target_err: str,
) -> None:
    """Validate that Compose `build` binds strictly to the reviewed repo-root Dockerfile and target."""
    if not isinstance(build_cfg, dict) or 'dockerfile_inline' in build_cfg or build_cfg.get('dockerfile') != 'Dockerfile':
        raise ValueError(dockerfile_err)
    if 'additional_contexts' in build_cfg:
        raise ValueError(context_err)
    ctx = build_cfg.get('context')
    if (
        not isinstance(ctx, str)
        or ctx != expected_context
        or (compose_dir / ctx).resolve() != repo_root
    ):
        raise ValueError(context_err)
    if build_cfg.get('target') != expected_target:
        raise ValueError(target_err)
    if 'args' in build_cfg:
        raise ValueError(f'{dockerfile_err}:args-forbidden')
    if 'privileged' in build_cfg:
        raise ValueError(f'{dockerfile_err}:privileged-forbidden')
    extra_build_keys = sorted(set(build_cfg.keys()) - {'context', 'dockerfile', 'target'})
    if extra_build_keys:
        raise ValueError(f'{dockerfile_err}:unsupported-build-key:{extra_build_keys[0]}')


def _check_compose_service_isolation(
    svc_cfg: dict,
    *,
    prefix: str,
    service_suffix: str = '',
    forbid_user: bool = True,
    forbid_image: bool = True,
) -> None:
    """Enforce fail-closed no-inheritance, no-hook, non-root user, and privilege guards on a Compose service."""
    sfx = f':{service_suffix}' if service_suffix else ''
    for forbidden_key in (
        'extends',
        'post_start',
        'pre_stop',
        'network_mode',
        'pid',
        'ipc',
        'uts',
        'cgroup',
        'userns_mode',
        'devices',
        'device_cgroup_rules',
        'provider',
        'tmpfs',
        'entrypoint',
        'volumes_from',
    ):
        if forbidden_key in svc_cfg:
            raise ValueError(f"{prefix}-{forbidden_key.replace('_', '-')}-forbidden{sfx}")
    if forbid_user and 'user' in svc_cfg:
        raise ValueError(f'{prefix}-user-forbidden{sfx}')
    if forbid_image and 'image' in svc_cfg:
        raise ValueError(f'{prefix}-image-forbidden{sfx}')
    if 'privileged' in svc_cfg and svc_cfg['privileged'] != 'false':
        raise ValueError(f'{prefix}-privileged-forbidden{sfx}')
    if 'cap_add' in svc_cfg:
        raise ValueError(f'{prefix}-cap-add-forbidden{sfx}')
    if 'security_opt' in svc_cfg:
        sec_opts = svc_cfg['security_opt']
        if (
            not isinstance(sec_opts, list)
            or not sec_opts
            or any(not isinstance(opt, str) or opt != 'no-new-privileges:true' for opt in sec_opts)
        ):
            raise ValueError(f'{prefix}-security-opt-unconfined-forbidden{sfx}')


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def _http_json_raw(method: str, url: str, raw_body: bytes, headers: dict, timeout: float = 30.0) -> tuple:
    req = urlrequest.Request(url, data=(raw_body if method != 'GET' else None), headers=headers, method=method)
    try:
        with urlrequest.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urlerror.HTTPError as err:
        try:
            raw = err.read().decode('utf-8', errors='replace')
            code = err.code
        finally:
            err.close()
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {'raw': raw}
        return code, parsed


def validate_container_packaging_contracts(repo_root: Path) -> dict:
    """Fail-closed static verification of Dockerfile, deploy/compose/five-process.yaml, and .dockerignore."""
    root = Path(repo_root).resolve()
    dockerfile_path = root / 'Dockerfile'
    compose_path = root / _FIVE_PROCESS_COMPOSE_REL
    dockerignore_path = root / '.dockerignore'

    if not dockerfile_path.is_file():
        raise ValueError('container-contract-missing-dockerfile')
    if not compose_path.is_file():
        raise ValueError('container-contract-missing-compose')
    if not dockerignore_path.is_file():
        raise ValueError('container-contract-missing-dockerignore')

    dockerfile = dockerfile_path.read_bytes().decode('utf-8')
    compose = compose_path.read_text(encoding='utf-8')
    dockerignore = dockerignore_path.read_text(encoding='utf-8')

    # Stage-aware Dockerfile invariants (`app-base` -> `core`)
    stages = _parse_dockerfile_stages(dockerfile)
    if 'pip install' in dockerfile:
        raise ValueError('container-contract-dockerfile-forbidden-pip-install')
    if 'chown -R veronica:veronica /app' in dockerfile:
        raise ValueError('container-contract-dockerfile-app-must-be-readonly')
    stage_map = {st['name']: st for st in stages if st['name']}
    app_base = stage_map.get('app-base')
    core_stage = stage_map.get('core')
    if app_base is None:
        raise ValueError('container-contract-dockerfile-missing:FROM ... AS app-base')
    if core_stage is None or core_stage['base'] != 'app-base':
        raise ValueError('container-contract-dockerfile-missing:FROM app-base AS core')
    _validate_app_base_and_uid(app_base, extra_stages=(core_stage,), err_prefix='container-contract')
    if core_stage['env_vars'].get('PYTHONDONTWRITEBYTECODE') != '1':
        raise ValueError('container-contract-dockerfile-missing:PYTHONDONTWRITEBYTECODE=1')
    if core_stage['effective_user'] != 'veronica':
        raise ValueError(f"container-contract-dockerfile-nonroot-required:core:{core_stage['effective_user']}")
    if core_stage['copy_ops']:
        raise ValueError('container-contract-dockerfile-unexpected-copy:core')
    if not core_stage['has_healthcheck']:
        raise ValueError('container-contract-dockerfile-missing:HEALTHCHECK')
    if core_stage['effective_entrypoint'] != 'ENTRYPOINT ["python", "-B", "-m", "veronica.cli"]':
        raise ValueError('container-contract-dockerfile-missing:veronica.cli')

    # Per-service five-process compose invariants (nested YAML mapping/list aware)
    comp_doc = _parse_compose_doc(compose)
    if 'include' in comp_doc:
        raise ValueError('container-contract-compose-include-forbidden')
    services = comp_doc.get('services') if isinstance(comp_doc.get('services'), dict) else {}
    top_volumes = comp_doc.get('volumes') if isinstance(comp_doc.get('volumes'), dict) else {}
    gateway_cfg = services.get('gateway') if isinstance(services.get('gateway'), dict) else {}
    has_gateway_data_ref = (
        'gateway_data' in top_volumes
        or any(k in gateway_cfg for k in ('volumes', 'volumes_from', 'extends', 'tmpfs', 'configs', 'secrets'))
        or any(
            isinstance(scfg, dict)
            and isinstance(scfg.get('volumes'), list)
            and any(isinstance(v, str) and v.split(':', 1)[0] == 'gateway_data' for v in scfg['volumes'])
            for scfg in services.values()
        )
    )
    if has_gateway_data_ref:
        raise ValueError('container-contract-compose-gateway-must-be-stateless')
    unexpected_services = sorted(set(services.keys()) - set(EXPECTED_SERVICES))
    if unexpected_services:
        raise ValueError(f'container-contract-compose-unexpected-service:{unexpected_services[0]}')
    for svc in EXPECTED_SERVICES:
        svc_cfg = services.get(svc)
        if not isinstance(svc_cfg, dict):
            raise ValueError(f'container-contract-compose-missing-service:{svc}')
        if svc_cfg.get('read_only') != 'true':
            raise ValueError('container-contract-compose-missing-read-only')
        build_cfg = svc_cfg.get('build')
        _check_compose_build_cfg(
            build_cfg,
            expected_context='../..',
            expected_target='core',
            repo_root=root,
            compose_dir=compose_path.parent,
            dockerfile_err=f'container-contract-compose-missing-dockerfile:{svc}',
            context_err=f'container-contract-compose-invalid-build-context:{svc}',
            target_err='container-contract-compose-missing-target-core',
        )
        if not _compose_list_contains(svc_cfg, 'cap_drop', 'ALL'):
            raise ValueError(f'container-contract-compose-missing-cap-drop:{svc}')
        if not _compose_list_contains(svc_cfg, 'security_opt', 'no-new-privileges:true'):
            raise ValueError(f'container-contract-compose-missing-nnp:{svc}')
        _check_compose_service_isolation(
            svc_cfg,
            prefix='container-contract-compose',
            service_suffix=svc,
            forbid_user=True,
        )
        if 'VERONICA_INTERSERVICE_SECRET' not in _compose_env_keys(svc_cfg):
            raise ValueError('container-contract-compose-missing-secret-env')
        if svc != 'gateway':
            svc_vols = svc_cfg.get('volumes')
            if not isinstance(svc_vols, list) or svc_vols != [f'{svc}_data:/var/lib/veronica']:
                raise ValueError(f'container-contract-compose-invalid-volume-binding:{svc}')
    for vol in EXPECTED_VOLUMES:
        if vol not in top_volumes:
            raise ValueError(f'container-contract-compose-missing-volume:{vol}')
    extra_top_vols = sorted(set(top_volumes.keys()) - set(EXPECTED_VOLUMES))
    if extra_top_vols:
        raise ValueError(f'container-contract-compose-unexpected-volume:{extra_top_vols[0]}')
    for vol in EXPECTED_VOLUMES:
        if top_volumes[vol] is not None:
            raise ValueError(f'container-contract-compose-volume-options-forbidden:{vol}')

    # .dockerignore invariants
    ignore_lines = {line.strip() for line in dockerignore.splitlines() if line.strip() and not line.strip().startswith('#')}
    for req_ignore in (
        '.git',
        'tools/*',
        '!tools/runtime/requirements.a2.lock.json',
        '!tools/runtime/requirements.a3.lock.json',
        '!tools/runtime/install_a2_container_wheels.py',
        '!plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md',
    ):
        if req_ignore not in ignore_lines:
            raise ValueError(f'container-contract-dockerignore-missing:{req_ignore}')

    contract_digests = {
        'dockerfile_sha256': 'sha256:' + hashlib.sha256(dockerfile.encode('utf-8')).hexdigest(),
        'compose_sha256': 'sha256:' + hashlib.sha256(compose.encode('utf-8')).hexdigest(),
        'dockerignore_sha256': 'sha256:' + hashlib.sha256(dockerignore.encode('utf-8')).hexdigest(),
    }
    body = {
        'format': CONTAINER_STACK_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'mode': 'contracts_only',
        'contracts_verified': True,
        'services': list(EXPECTED_SERVICES),
        'volumes': list(EXPECTED_VOLUMES),
        'contract_digests': contract_digests,
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'container_stack_digest': _canonical_digest(body),
    }


def _run_compose(
    root: Path,
    project_name: str,
    env: dict,
    args: list,
    *,
    compose_file: str = _FIVE_PROCESS_COMPOSE_REL,
    timeout: float = 300.0,
    check: bool = True,
) -> subprocess.CompletedProcess:
    cmd = ['docker', 'compose', '-p', project_name, '-f', str(root / compose_file), *args]
    return subprocess.run(
        cmd,
        cwd=str(root),
        env=env,
        capture_output=True,
        text=True,
        check=check,
        timeout=timeout,
    )


def _wait_gateway_health(base_url: str, timeout_seconds: float) -> dict:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            req = urlrequest.Request(f'{base_url}/health', method='GET')
            with urlrequest.urlopen(req, timeout=2.0) as resp:
                body = json.loads(resp.read().decode('utf-8'))
                if resp.status == 200 and body.get('status') == 'ok' and body.get('role') == 'gateway':
                    return body
        except (urlerror.URLError, OSError, ValueError):
            pass
        time.sleep(0.5)
    raise RuntimeError('container-stack-gateway-health-timeout')


def _wait_service_healthy(
    root: Path,
    project_name: str,
    env: dict,
    service: str,
    timeout_seconds: float = 60.0,
    *,
    compose_file: str = _FIVE_PROCESS_COMPOSE_REL,
) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        proc = _run_compose(
            root, project_name, env,
            ['ps', '--format', '{{.Service}}:{{.State}}:{{.Health}}', service],
            compose_file=compose_file,
            timeout=15.0,
            check=False,
        )
        if proc.returncode == 0 and f'{service}:running:healthy' in proc.stdout:
            return
        time.sleep(0.5)
    raise RuntimeError(f'container-stack-service-healthy-timeout:{service}')


def verify_container_stack(
    repo_root: Path,
    *,
    project_name: Optional[str] = None,
    build: bool = True,
    contracts_only: bool = False,
    startup_timeout_seconds: float = 90.0,
) -> dict:
    """Validate container packaging contracts and (unless contracts_only) run live 5-container verification."""
    root = Path(repo_root).resolve()
    contracts_report = validate_container_packaging_contracts(root)
    if contracts_only:
        return contracts_report

    # Check docker compose availability fail-closed
    check_docker = subprocess.run(
        ['docker', 'compose', 'version'],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    if check_docker.returncode != 0:
        raise RuntimeError(f'docker-compose-unavailable:{check_docker.stderr.strip()}')

    proj = project_name or f'veronica-ct620-{secrets.token_hex(4)}'
    gateway_port = _find_free_port()
    secret = secrets.token_hex(24)
    base_url = f'http://127.0.0.1:{gateway_port}'

    env = os.environ.copy()
    env['VERONICA_INTERSERVICE_SECRET'] = secret
    env.pop('VERONICA_INTERSERVICE_PREVIOUS_SECRET', None)
    env['VERONICA_GATEWAY_PORT'] = str(gateway_port)

    try:
        up_args = ['up', '-d', '--wait']
        if build:
            up_args.append('--build')
        up_proc = _run_compose(root, proj, env, up_args, timeout=600.0, check=False)
        if up_proc.returncode != 0:
            raise RuntimeError(
                f'container-stack-up-failed:{up_proc.returncode}:{up_proc.stderr.strip() or up_proc.stdout.strip()}'
            )

        _wait_gateway_health(base_url, startup_timeout_seconds)

        # 1. Unsigned / tampered / nonce-replayed requests rejected with 401
        st_unsigned, _ = _http_json_raw('POST', f'{base_url}/v1/topology/run', b'{}', {'Content-Type': 'application/json'})
        if st_unsigned != 401:
            raise RuntimeError(f'container-unsigned-expected-401:{st_unsigned}')

        tamper_headers = sign_interservice_headers(secret, 'POST', '/v1/topology/run', b'{}')
        tamper_headers['Content-Type'] = 'application/json'
        st_tampered, _ = _http_json_raw('POST', f'{base_url}/v1/topology/run', b'{"tampered":true}', tamper_headers)
        if st_tampered != 401:
            raise RuntimeError(f'container-tampered-expected-401:{st_tampered}')

        replay_headers = sign_interservice_headers(secret, 'GET', '/v1/topology/health', b'')
        st_topo_health, body_topo_health = _http_json_raw('GET', f'{base_url}/v1/topology/health', b'', replay_headers)
        if st_topo_health != 200 or body_topo_health.get('status') != 'ok':
            raise RuntimeError(f'container-topology-health-failed:{st_topo_health}:{body_topo_health}')

        st_replayed, _ = _http_json_raw('GET', f'{base_url}/v1/topology/health', b'', replay_headers)
        if st_replayed != 401:
            raise RuntimeError(f'container-replay-expected-401:{st_replayed}')

        # 2. Full 8 fixed functional targets over live 5-container network
        st_run1, run1 = _signed_http_json(secret, 'POST', base_url, '/v1/topology/run', {'verify_negative_guards': True})
        if st_run1 != 200:
            raise RuntimeError(f'container-run1-failed:{st_run1}:{run1}')
        if run1.get('targets_verified') != [1, 2, 3, 4, 5, 6, 7, 8]:
            raise RuntimeError(f'container-targets-incomplete:{run1.get("targets_verified")}')
        obs_digest1 = run1['observation']['observation_digest']
        if not isinstance(obs_digest1, str) or not obs_digest1.startswith('sha256:'):
            raise RuntimeError('container-observation-digest-invalid')

        # 3. Sequentially SIGKILL all 5 containers (bp01, bp03, bp02, bp04, gateway) -> verify 4 peers stay running -> restart -> idempotent replay
        recovered_containers = []
        for killed_svc in ('bp01', 'bp03', 'bp02', 'bp04', 'gateway'):
            _run_compose(root, proj, env, ['kill', '-s', 'SIGKILL', killed_svc], timeout=30.0, check=True)
            ps_after_kill = _run_compose(
                root, proj, env, ['ps', '--format', '{{.Service}}:{{.State}}'], timeout=15.0, check=True
            ).stdout
            for peer in EXPECTED_SERVICES:
                if peer == killed_svc:
                    continue
                if f'{peer}:running' not in ps_after_kill:
                    raise RuntimeError(f'container-peer-not-running-after-{killed_svc}-sigkill:{peer}:{ps_after_kill}')

            _run_compose(root, proj, env, ['up', '-d', killed_svc], timeout=60.0, check=True)
            _wait_service_healthy(root, proj, env, killed_svc, timeout_seconds=startup_timeout_seconds)
            if killed_svc == 'gateway':
                _wait_gateway_health(base_url, startup_timeout_seconds)

            st_replay, run_replay = _signed_http_json(
                secret, 'POST', base_url, '/v1/topology/run', {'verify_negative_guards': False}
            )
            if st_replay != 200:
                raise RuntimeError(f'container-replay-after-{killed_svc}-sigkill-failed:{st_replay}:{run_replay}')
            if run_replay['bp01'].get('historical') is not True:
                raise RuntimeError(f'container-bp01-expected-historical-after-{killed_svc}:{run_replay["bp01"]}')
            if run_replay['observation']['observation_digest'] != obs_digest1:
                raise RuntimeError(f'container-observation-digest-drift-after-{killed_svc}-sigkill')
            recovered_containers.append(killed_svc)

        # 4. Empirically verify read_only: true rootfs on gateway container via /tmp (mode 1777 unless read-only)
        ro_probe = _run_compose(
            root, proj, env,
            ['exec', '-T', 'gateway', 'python', '-B', '-c', "open('/tmp/ro_probe.txt', 'w').write('x')"],
            timeout=15.0,
            check=False,
        )
        if ro_probe.returncode == 0 or 'Read-only file system' not in ro_probe.stderr:
            raise RuntimeError(
                f'container-gateway-read-only-rootfs-not-enforced:rc={ro_probe.returncode}:stderr={ro_probe.stderr.strip()}'
            )
    finally:
        _run_compose(root, proj, env, ['down', '-v', '--remove-orphans'], timeout=120.0, check=False)

    body = {
        'format': CONTAINER_STACK_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'mode': 'live_5_containers',
        'verified': True,
        'contracts_verified': True,
        'services_verified': list(EXPECTED_SERVICES),
        'targets_verified': run1['targets_verified'],
        'topology_health_verified': True,
        'negative_guards_verified': run1['negative_guards_verified'],
        'auth_guards_verified': {
            'unsigned_rejected_401': True,
            'tampered_rejected_401': True,
            'nonce_replay_rejected_401': True,
        },
        'bp01_container_sigkill_recovery_verified': True,
        'stateful_containers_sigkill_recovery_verified': [s for s in recovered_containers if s != 'gateway'],
        'all_containers_sigkill_recovery_verified': recovered_containers,
        'gateway_read_only_rootfs_verified': True,
        'observation_digest': obs_digest1,
        'contract_digests': contracts_report['contract_digests'],
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'container_stack_digest': _canonical_digest(body),
    }


def validate_multitenant_container_contracts(repo_root: Path) -> dict:
    """Fail-closed static verification of Dockerfile, .dockerignore, and deploy/compose/multitenant.yaml."""
    root = Path(repo_root).resolve()
    base = validate_container_packaging_contracts(root)
    compose_mt_path = root / _MULTITENANT_COMPOSE_REL
    if not compose_mt_path.is_file():
        raise ValueError('multitenant-container-contract-missing-compose')
    compose_mt = compose_mt_path.read_text(encoding='utf-8')

    mt_doc = _parse_compose_doc(compose_mt)
    if 'include' in mt_doc:
        raise ValueError('multitenant-container-contract-compose-include-forbidden')
    mt_services = mt_doc.get('services') if isinstance(mt_doc.get('services'), dict) else {}
    unexpected_mt = sorted(set(mt_services.keys()) - {'multitenant'})
    if unexpected_mt:
        raise ValueError(f'multitenant-container-contract-compose-unexpected-service:{unexpected_mt[0]}')
    mt_volumes = mt_doc.get('volumes') if isinstance(mt_doc.get('volumes'), dict) else {}
    mt_cfg = mt_services.get('multitenant')
    if not isinstance(mt_cfg, dict):
        raise ValueError('multitenant-container-contract-compose-missing:  multitenant:')

    mt_build = mt_cfg.get('build')
    _check_compose_build_cfg(
        mt_build,
        expected_context='../..',
        expected_target='core',
        repo_root=root,
        compose_dir=compose_mt_path.parent,
        dockerfile_err='multitenant-container-contract-compose-missing:dockerfile: Dockerfile',
        context_err='multitenant-container-contract-compose-invalid-build-context',
        target_err='multitenant-container-contract-compose-missing:target: core',
    )
    mt_cmd = mt_cfg.get('command') if isinstance(mt_cfg.get('command'), list) else []
    for req_cmd in ('serve-multitenant', '--require-hmac'):
        if req_cmd not in mt_cmd:
            raise ValueError(f'multitenant-container-contract-compose-missing:{req_cmd}')
    if mt_cfg.get('read_only') != 'true':
        raise ValueError('multitenant-container-contract-compose-missing:read_only: true')
    if 'cap_drop' not in mt_cfg:
        raise ValueError('multitenant-container-contract-compose-missing:cap_drop:')
    if not _compose_list_contains(mt_cfg, 'cap_drop', 'ALL'):
        raise ValueError('multitenant-container-contract-compose-missing:- ALL')
    if not _compose_list_contains(mt_cfg, 'security_opt', 'no-new-privileges:true'):
        raise ValueError('multitenant-container-contract-compose-missing:no-new-privileges:true')
    _check_compose_service_isolation(
        mt_cfg,
        prefix='multitenant-container-contract-compose',
        forbid_user=True,
    )
    mt_env_keys = _compose_env_keys(mt_cfg)
    for req_env in ('VERONICA_INTERSERVICE_SECRET', 'VERONICA_INTERSERVICE_PREVIOUS_SECRET'):
        if req_env not in mt_env_keys:
            raise ValueError(f'multitenant-container-contract-compose-missing:{req_env}')
    mt_vols = mt_cfg.get('volumes')
    if not _compose_list_contains(mt_cfg, 'volumes', 'multitenant_data:/var/lib/veronica'):
        raise ValueError('multitenant-container-contract-compose-missing:multitenant_data:/var/lib/veronica')
    if not isinstance(mt_vols, list) or mt_vols != ['multitenant_data:/var/lib/veronica']:
        raise ValueError('multitenant-container-contract-compose-invalid-volume-binding')
    if 'multitenant_data' not in mt_volumes:
        raise ValueError('multitenant-container-contract-compose-missing:  multitenant_data:')
    extra_mt_vols = sorted(set(mt_volumes.keys()) - {'multitenant_data'})
    if extra_mt_vols:
        raise ValueError(f'multitenant-container-contract-compose-unexpected-volume:{extra_mt_vols[0]}')
    if mt_volumes['multitenant_data'] is not None:
        raise ValueError('multitenant-container-contract-compose-volume-options-forbidden:multitenant_data')

    contract_digests = {
        'dockerfile_sha256': base['contract_digests']['dockerfile_sha256'],
        'dockerignore_sha256': base['contract_digests']['dockerignore_sha256'],
        'compose_multitenant_sha256': 'sha256:' + hashlib.sha256(compose_mt.encode('utf-8')).hexdigest(),
    }
    body = {
        'format': MULTITENANT_CONTAINER_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'mode': 'contracts_only',
        'contracts_verified': True,
        'service': 'multitenant',
        'volume': 'multitenant_data',
        'contract_digests': contract_digests,
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'multitenant_container_digest': _canonical_digest(body),
    }


def _wait_multitenant_http_health(base_url: str, timeout_seconds: float) -> dict:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            req = urlrequest.Request(f'{base_url}/health', method='GET')
            with urlrequest.urlopen(req, timeout=2.0) as resp:
                body = json.loads(resp.read().decode('utf-8'))
                if resp.status == 200 and body.get('status') == 'ok' and body.get('mode') == 'multitenant':
                    return body
        except (urlerror.URLError, OSError, ValueError):
            pass
        time.sleep(0.5)
    raise RuntimeError('multitenant-container-health-timeout')


def verify_multitenant_container(
    repo_root: Path,
    *,
    project_name: Optional[str] = None,
    build: bool = True,
    contracts_only: bool = False,
    startup_timeout_seconds: float = 90.0,
) -> dict:
    """Validate deploy/compose/multitenant.yaml contracts and optionally run live read-only Docker verification."""
    root = Path(repo_root).resolve()
    contracts_report = validate_multitenant_container_contracts(root)
    if contracts_only:
        return contracts_report

    check_docker = subprocess.run(
        ['docker', 'compose', 'version'],
        capture_output=True,
        text=True,
        check=False,
        timeout=15,
    )
    if check_docker.returncode != 0:
        raise RuntimeError(f'docker-compose-unavailable:{check_docker.stderr.strip()}')

    proj = project_name or f'veronicamt{secrets.token_hex(4)}'
    host_port = _find_free_port()
    secret = f'veronica-mt-container-{secrets.token_hex(16)}'
    base_url = f'http://127.0.0.1:{host_port}'

    env = os.environ.copy()
    env['VERONICA_INTERSERVICE_SECRET'] = secret
    env.pop('VERONICA_INTERSERVICE_PREVIOUS_SECRET', None)
    env['VERONICA_MULTITENANT_PORT'] = str(host_port)

    specs = (
        ('tenant-alpha', 'principal-a1', 'wo-c-a1'),
        ('tenant-beta', 'principal-b1', 'wo-c-b1'),
    )
    compose_file = _MULTITENANT_COMPOSE_REL

    def _signed_mt(method: str, path: str, tenant_id: str, principal_id: str, body: Optional[dict] = None) -> tuple:
        raw = b'' if body is None else json.dumps(body, sort_keys=True, separators=(',', ':')).encode('utf-8')
        hdrs = sign_interservice_headers(
            secret,
            method,
            path,
            raw,
            extra_headers={
                'X-Veronica-Tenant-Id': tenant_id,
                'X-Veronica-Principal-Id': principal_id,
            },
        )
        if body is not None:
            hdrs['Content-Type'] = 'application/json'
        return _http_json_raw(method, f'{base_url}{path}', raw, hdrs, timeout=30.0)

    try:
        up_args = ['up', '-d', '--wait']
        if build:
            up_args.insert(2, '--build')
        up_proc = _run_compose(root, proj, env, up_args, compose_file=compose_file, timeout=300.0, check=False)
        if up_proc.returncode != 0:
            raise RuntimeError(
                f'mt-container-compose-up-failed:{up_proc.returncode}:{up_proc.stderr.strip() or up_proc.stdout.strip()}'
            )
        _wait_service_healthy(root, proj, env, 'multitenant', timeout_seconds=startup_timeout_seconds, compose_file=compose_file)
        _wait_multitenant_http_health(base_url, startup_timeout_seconds)

        # 1. Execute signed work orders for 2 tenants
        digests_before: dict = {}
        for t_id, p_id, wo_id in specs:
            st, body = _signed_mt('POST', f'/v1/tenants/{t_id}/workorders/{wo_id}/run', t_id, p_id, body={})
            if st != 200:
                raise RuntimeError(f'mt-container-run-failed:{t_id}/{wo_id}:{st}:{body}')
            digests_before[f'{t_id}/{wo_id}'] = body['observation_digest']
        if len(set(digests_before.values())) != len(specs):
            raise RuntimeError(f'mt-container-digests-not-distinct:{digests_before}')

        # 2. Unsigned 401, forged principal 401, cross-tenant 403
        obs_path_a = '/v1/tenants/tenant-alpha/workorders/wo-c-a1/observation'
        st_unsigned, _ = _http_json_raw(
            'GET', f'{base_url}{obs_path_a}', b'',
            {'X-Veronica-Tenant-Id': 'tenant-alpha', 'X-Veronica-Principal-Id': 'principal-a1'},
        )
        if st_unsigned != 401:
            raise RuntimeError(f'mt-container-expected-unsigned-401:{st_unsigned}')

        forged_hdrs = sign_interservice_headers(
            secret, 'GET', obs_path_a, b'',
            extra_headers={'X-Veronica-Tenant-Id': 'tenant-alpha', 'X-Veronica-Principal-Id': 'principal-a1'},
        )
        forged_hdrs['X-Veronica-Principal-Id'] = 'principal-forged'
        st_forged, _ = _http_json_raw('GET', f'{base_url}{obs_path_a}', b'', forged_hdrs)
        if st_forged != 401:
            raise RuntimeError(f'mt-container-expected-forged-principal-401:{st_forged}')

        st_xt, _ = _signed_mt('GET', obs_path_a, 'tenant-beta', 'principal-b1')
        if st_xt != 403:
            raise RuntimeError(f'mt-container-expected-cross-tenant-403:{st_xt}')

        # 2b. Verify tamper-evident /audit snapshot and cross-tenant /audit 403
        audit_path_a = '/v1/tenants/tenant-alpha/workorders/wo-c-a1/audit'
        st_aud_before, aud_before = _signed_mt('GET', audit_path_a, 'tenant-alpha', 'principal-a1')
        if st_aud_before != 200 or verify_audit_snapshot(aud_before)['verified'] is not True:
            raise RuntimeError(f'mt-container-audit-before-failed:{st_aud_before}')
        st_aud_xt, _ = _signed_mt('GET', audit_path_a, 'tenant-beta', 'principal-b1')
        if st_aud_xt != 403:
            raise RuntimeError(f'mt-container-audit-cross-tenant-not-403:{st_aud_xt}')

        # 2c. Verify governed multi-module isolation, dependency closure & cascading revocation inside read-only container (CT653)
        mod_payload = {'entries': ['container-event-1', 'container-event-2']}
        st_mod_a1, _ = _signed_mt('POST', '/v1/tenants/tenant-alpha/modules/echo_governed_module/admit', 'tenant-alpha', 'principal-a1', body={})
        st_mod_a2, _ = _signed_mt('POST', '/v1/tenants/tenant-alpha/modules/audit_summary_module/admit', 'tenant-alpha', 'principal-a1', body={})
        if st_mod_a1 != 200 or st_mod_a2 != 200:
            raise RuntimeError(f'mt-container-module-admit-alpha-failed:{st_mod_a1}:{st_mod_a2}')
        st_mod_inv_a, mod_inv_a = _signed_mt('POST', '/v1/tenants/tenant-alpha/modules/audit_summary_module/invoke', 'tenant-alpha', 'principal-a1', body=mod_payload)
        if st_mod_inv_a != 200 or not str(mod_inv_a.get('response_digest', '')).startswith('sha256:'):
            raise RuntimeError(f'mt-container-module-invoke-alpha-failed:{st_mod_inv_a}:{mod_inv_a}')
        mod_expected_digest = mod_inv_a['response_digest']

        # Tenant beta unadmitted (403) & cross-tenant access to alpha (403)
        st_mod_b_unadm, _ = _signed_mt('POST', '/v1/tenants/tenant-beta/modules/echo_governed_module/invoke', 'tenant-beta', 'principal-b1', body={'message': 'hi'})
        st_mod_xt, _ = _signed_mt('POST', '/v1/tenants/tenant-alpha/modules/audit_summary_module/invoke', 'tenant-beta', 'principal-b1', body=mod_payload)
        if st_mod_b_unadm != 403 or st_mod_xt != 403:
            raise RuntimeError(f'mt-container-module-isolation-failed:{st_mod_b_unadm}:{st_mod_xt}')

        # Tenant beta admits its own modules; revoking alpha's echo blocks alpha's audit_summary (400) while beta remains 200
        st_mod_b1, _ = _signed_mt('POST', '/v1/tenants/tenant-beta/modules/echo_governed_module/admit', 'tenant-beta', 'principal-b1', body={})
        st_mod_b2, _ = _signed_mt('POST', '/v1/tenants/tenant-beta/modules/audit_summary_module/admit', 'tenant-beta', 'principal-b1', body={})
        if st_mod_b1 != 200 or st_mod_b2 != 200:
            raise RuntimeError(f'mt-container-module-admit-beta-failed:{st_mod_b1}:{st_mod_b2}')
        st_mod_rev_a, _ = _signed_mt('POST', '/v1/tenants/tenant-alpha/modules/echo_governed_module/revoke', 'tenant-alpha', 'principal-a1', body={})
        if st_mod_rev_a != 200:
            raise RuntimeError(f'mt-container-module-revoke-alpha-failed:{st_mod_rev_a}')
        st_mod_a_blk, mod_a_blk = _signed_mt('POST', '/v1/tenants/tenant-alpha/modules/audit_summary_module/invoke', 'tenant-alpha', 'principal-a1', body=mod_payload)
        st_mod_b_ok, mod_b_ok = _signed_mt('POST', '/v1/tenants/tenant-beta/modules/audit_summary_module/invoke', 'tenant-beta', 'principal-b1', body=mod_payload)
        if st_mod_a_blk != 400 or 'formal-lifecycle-state-blocked' not in str(mod_a_blk.get('error', '')):
            raise RuntimeError(f'mt-container-module-cascade-revoke-not-blocked:{st_mod_a_blk}:{mod_a_blk}')
        if st_mod_b_ok != 200 or mod_b_ok.get('response_digest') != mod_expected_digest:
            raise RuntimeError(f'mt-container-module-beta-affected-by-alpha-revoke:{st_mod_b_ok}:{mod_b_ok}')

        def _assert_module_list_states(tag: str) -> None:
            st_la, la = _signed_mt('GET', '/v1/tenants/tenant-alpha/modules', 'tenant-alpha', 'principal-a1')
            st_lb, lb = _signed_mt('GET', '/v1/tenants/tenant-beta/modules', 'tenant-beta', 'principal-b1')
            st_lxt, _ = _signed_mt('GET', '/v1/tenants/tenant-alpha/modules', 'tenant-beta', 'principal-b1')
            if st_la != 200 or st_lb != 200 or st_lxt != 403:
                raise RuntimeError(f'mt-container-module-list-{tag}-status-failed:{st_la}:{st_lb}:{st_lxt}')
            map_a = {m['module_id']: m['state'] for m in la.get('modules', [])}
            map_b = {m['module_id']: m['state'] for m in lb.get('modules', [])}
            if map_a.get('echo-governed-module') != 'revoked' or map_a.get('audit-summary-module') != 'active':
                raise RuntimeError(f'mt-container-module-list-{tag}-alpha-state-invalid:{map_a}')
            if map_b.get('echo-governed-module') != 'active' or map_b.get('audit-summary-module') != 'active':
                raise RuntimeError(f'mt-container-module-list-{tag}-beta-state-invalid:{map_b}')

        _assert_module_list_states('before-sigkill')

        def _capture_module_audit(tag: str) -> dict:
            st_ma, ma = _signed_mt('GET', '/v1/tenants/tenant-alpha/modules/audit', 'tenant-alpha', 'principal-a1')
            st_mb, mb = _signed_mt('GET', '/v1/tenants/tenant-beta/modules/audit', 'tenant-beta', 'principal-b1')
            st_mxt, _ = _signed_mt('GET', '/v1/tenants/tenant-alpha/modules/audit', 'tenant-beta', 'principal-b1')
            if st_ma != 200 or st_mb != 200 or st_mxt != 403:
                raise RuntimeError(f'mt-container-module-audit-{tag}-status-failed:{st_ma}:{st_mb}:{st_mxt}')
            if verify_module_audit_snapshot(ma)['verified'] is not True or verify_module_audit_snapshot(mb)['verified'] is not True:
                raise RuntimeError(f'mt-container-module-audit-{tag}-verify-failed')
            return {'alpha': ma, 'beta': mb}

        mod_audit_before = _capture_module_audit('before-sigkill')

        # 3. SIGKILL container -> restart -> verify rediscovery, identical digests & 403 guard
        _run_compose(root, proj, env, ['kill', '-s', 'SIGKILL', 'multitenant'], compose_file=compose_file, timeout=30.0, check=True)
        _run_compose(root, proj, env, ['up', '-d', 'multitenant'], compose_file=compose_file, timeout=60.0, check=True)
        _wait_service_healthy(root, proj, env, 'multitenant', timeout_seconds=startup_timeout_seconds, compose_file=compose_file)
        h_after = _wait_multitenant_http_health(base_url, startup_timeout_seconds)
        if h_after.get('tenant_count') != 2 or h_after.get('work_order_count') != 2:
            raise RuntimeError(f'mt-container-sigkill-rediscovery-failed:{h_after}')

        for t_id, p_id, wo_id in specs:
            st_obs, obs_body = _signed_mt('GET', f'/v1/tenants/{t_id}/workorders/{wo_id}/observation', t_id, p_id)
            if st_obs != 200 or obs_body['observation']['observation_digest'] != digests_before[f'{t_id}/{wo_id}']:
                raise RuntimeError(f'mt-container-sigkill-digest-drift:{t_id}/{wo_id}:{st_obs}')

        st_xt_after, _ = _signed_mt('GET', obs_path_a, 'tenant-beta', 'principal-b1')
        if st_xt_after != 403:
            raise RuntimeError(f'mt-container-sigkill-cross-tenant-not-403:{st_xt_after}')

        st_aud_after, aud_after = _signed_mt('GET', audit_path_a, 'tenant-alpha', 'principal-a1')
        if (
            st_aud_after != 200
            or verify_audit_snapshot(aud_after)['verified'] is not True
            or aud_after['observation_digest'] != digests_before['tenant-alpha/wo-c-a1']
        ):
            raise RuntimeError(f'mt-container-audit-after-sigkill-failed:{st_aud_after}')

        # 3b. Verify governed module state survives SIGKILL (alpha stays revoked 400, beta stays active 200)
        st_mod_a_sk, mod_a_sk = _signed_mt('POST', '/v1/tenants/tenant-alpha/modules/audit_summary_module/invoke', 'tenant-alpha', 'principal-a1', body=mod_payload)
        st_mod_b_sk, mod_b_sk = _signed_mt('POST', '/v1/tenants/tenant-beta/modules/audit_summary_module/invoke', 'tenant-beta', 'principal-b1', body=mod_payload)
        if st_mod_a_sk != 400 or 'formal-lifecycle-state-blocked' not in str(mod_a_sk.get('error', '')):
            raise RuntimeError(f'mt-container-module-sigkill-alpha-not-blocked:{st_mod_a_sk}:{mod_a_sk}')
        if st_mod_b_sk != 200 or mod_b_sk.get('response_digest') != mod_expected_digest:
            raise RuntimeError(f'mt-container-module-sigkill-beta-failed:{st_mod_b_sk}:{mod_b_sk}')
        _assert_module_list_states('after-sigkill')
        mod_audit_after = _capture_module_audit('after-sigkill')
        for t_key in ('alpha', 'beta'):
            if (
                mod_audit_after[t_key]['bp02_store_sha256'] != mod_audit_before[t_key]['bp02_store_sha256']
                or mod_audit_after[t_key]['module_audit_snapshot_digest'] != mod_audit_before[t_key]['module_audit_snapshot_digest']
            ):
                raise RuntimeError(f'mt-container-module-audit-sigkill-drift:{t_key}')

        # 4. Empirically verify read_only: true rootfs via /tmp probe
        ro_probe = _run_compose(
            root, proj, env,
            ['exec', '-T', 'multitenant', 'python', '-B', '-c', "open('/tmp/ro_probe.txt', 'w').write('x')"],
            compose_file=compose_file,
            timeout=15.0,
            check=False,
        )
        if ro_probe.returncode == 0 or 'Read-only file system' not in ro_probe.stderr:
            raise RuntimeError(
                f'mt-container-read-only-rootfs-not-enforced:rc={ro_probe.returncode}:stderr={ro_probe.stderr.strip()}'
            )

        # 5. Live Docker 2-step zero-downtime HMAC dual-secret rotation + /metrics zero-PII check (CT647)
        secret_b = f'veronica-mt-container-rot-b-{secrets.token_hex(16)}'

        def _signed_mt_with(key: str, method: str, path: str, tenant_id: str, principal_id: str) -> tuple:
            hdrs = sign_interservice_headers(
                key, method, path, b'',
                extra_headers={'X-Veronica-Tenant-Id': tenant_id, 'X-Veronica-Principal-Id': principal_id},
            )
            return _http_json_raw(method, f'{base_url}{path}', b'', hdrs, timeout=30.0)

        # 5a. Overlap window: active=secret_b, previous=secret (old key A)
        env_overlap = dict(env)
        env_overlap['VERONICA_INTERSERVICE_SECRET'] = secret_b
        env_overlap['VERONICA_INTERSERVICE_PREVIOUS_SECRET'] = secret
        up_ov = _run_compose(root, proj, env_overlap, ['up', '-d', '--wait', 'multitenant'], compose_file=compose_file, timeout=90.0, check=False)
        if up_ov.returncode != 0:
            raise RuntimeError(f'mt-container-rotation-overlap-up-failed:{up_ov.returncode}:{up_ov.stderr.strip()}')
        _wait_service_healthy(root, proj, env_overlap, 'multitenant', timeout_seconds=startup_timeout_seconds, compose_file=compose_file)
        _wait_multitenant_http_health(base_url, startup_timeout_seconds)

        ov_hdrs_a = sign_interservice_headers(
            secret, 'GET', obs_path_a, b'',
            extra_headers={'X-Veronica-Tenant-Id': 'tenant-alpha', 'X-Veronica-Principal-Id': 'principal-a1'},
        )
        st_ov_a, body_ov_a = _http_json_raw('GET', f'{base_url}{obs_path_a}', b'', ov_hdrs_a, timeout=30.0)
        st_ov_a_rep, _ = _http_json_raw('GET', f'{base_url}{obs_path_a}', b'', ov_hdrs_a, timeout=30.0)
        if st_ov_a != 200 or body_ov_a['observation']['observation_digest'] != digests_before['tenant-alpha/wo-c-a1']:
            raise RuntimeError(f'mt-container-rotation-overlap-old-key-failed:{st_ov_a}')
        if st_ov_a_rep != 401:
            raise RuntimeError(f'mt-container-rotation-overlap-replay-not-401:{st_ov_a_rep}')

        st_ov_b, body_ov_b = _signed_mt_with(secret_b, 'GET', '/v1/tenants/tenant-beta/workorders/wo-c-b1/observation', 'tenant-beta', 'principal-b1')
        if st_ov_b != 200 or body_ov_b['observation']['observation_digest'] != digests_before['tenant-beta/wo-c-b1']:
            raise RuntimeError(f'mt-container-rotation-overlap-new-key-failed:{st_ov_b}')

        # 5b. Cutover: active=secret_b only, previous cleared -> old key A revoked 401, /metrics 200 & zero PII
        env_cut = dict(env)
        env_cut['VERONICA_INTERSERVICE_SECRET'] = secret_b
        env_cut.pop('VERONICA_INTERSERVICE_PREVIOUS_SECRET', None)
        up_cut = _run_compose(root, proj, env_cut, ['up', '-d', '--wait', 'multitenant'], compose_file=compose_file, timeout=90.0, check=False)
        if up_cut.returncode != 0:
            raise RuntimeError(f'mt-container-rotation-cutover-up-failed:{up_cut.returncode}:{up_cut.stderr.strip()}')
        _wait_service_healthy(root, proj, env_cut, 'multitenant', timeout_seconds=startup_timeout_seconds, compose_file=compose_file)
        _wait_multitenant_http_health(base_url, startup_timeout_seconds)

        st_cut_b, body_cut_b = _signed_mt_with(secret_b, 'GET', obs_path_a, 'tenant-alpha', 'principal-a1')
        if st_cut_b != 200 or body_cut_b['observation']['observation_digest'] != digests_before['tenant-alpha/wo-c-a1']:
            raise RuntimeError(f'mt-container-rotation-cutover-new-key-failed:{st_cut_b}')
        st_cut_a, _ = _signed_mt_with(secret, 'GET', obs_path_a, 'tenant-alpha', 'principal-a1')
        if st_cut_a != 401:
            raise RuntimeError(f'mt-container-rotation-cutover-old-key-not-401:{st_cut_a}')

        # Invoke beta's governed module under rotated secret_b, then check /metrics (incl. module_invocations_total) & zero PII
        raw_mod_b = json.dumps(mod_payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
        mod_b_cut_hdrs = sign_interservice_headers(
            secret_b, 'POST', '/v1/tenants/tenant-beta/modules/audit_summary_module/invoke', raw_mod_b,
            extra_headers={'X-Veronica-Tenant-Id': 'tenant-beta', 'X-Veronica-Principal-Id': 'principal-b1'},
        )
        mod_b_cut_hdrs['Content-Type'] = 'application/json'
        st_mod_b_cut, mod_b_cut = _http_json_raw(
            'POST', f'{base_url}/v1/tenants/tenant-beta/modules/audit_summary_module/invoke', raw_mod_b, mod_b_cut_hdrs, timeout=30.0,
        )
        if st_mod_b_cut != 200 or mod_b_cut.get('response_digest') != mod_expected_digest:
            raise RuntimeError(f'mt-container-rotation-cutover-module-failed:{st_mod_b_cut}:{mod_b_cut}')

        m_hdrs = sign_interservice_headers(secret_b, 'GET', '/metrics', b'')
        st_met, body_met = _http_json_raw('GET', f'{base_url}/metrics', b'', m_hdrs, timeout=30.0)
        if (
            st_met != 200
            or body_met.get('tenant_count') != 2
            or body_met.get('work_order_count') != 2
            or body_met.get('module_invocations_total') != 1
        ):
            raise RuntimeError(f'mt-container-metrics-failed:{st_met}:{body_met}')
        met_serialized = json.dumps(body_met)
        if any(tok in met_serialized for spec in specs for tok in spec):
            raise RuntimeError('mt-container-metrics-pii-leaked')
    finally:
        _run_compose(root, proj, env, ['down', '-v', '--remove-orphans'], compose_file=compose_file, timeout=120.0, check=False)

    body = {
        'format': MULTITENANT_CONTAINER_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'mode': 'live_multitenant_container',
        'verified': True,
        'contracts_verified': True,
        'tenants_verified': len(specs),
        'work_orders_verified': len(specs),
        'auth_and_isolation_verified': {
            'unsigned_rejected_401': True,
            'forged_principal_rejected_401': True,
            'cross_tenant_rejected_403': True,
        },
        'sigkill_cold_recovery_verified': True,
        'read_only_rootfs_verified': True,
        'governed_modules_verified': True,
        'module_audit_verified': True,
        'contract_digests': contracts_report['contract_digests'],
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'multitenant_container_digest': _canonical_digest(body),
    }


def validate_a3_container_contracts(repo_root: Path) -> dict:
    """Fail-closed static verification of Option A3 Dockerfile target `a3`, compose.yaml, and A3 lock (CT694)."""
    root = Path(repo_root).resolve()
    dockerfile_path = root / 'Dockerfile'
    dockerignore_path = root / '.dockerignore'
    compose_path = root / _A3_COMPOSE_REL
    a3_lock_path = root / 'tools' / 'runtime' / 'requirements.a3.lock.json'

    if dockerfile_path.is_symlink() or not dockerfile_path.is_file():
        raise ValueError('a3-container-contract-missing-dockerfile')
    if dockerignore_path.is_symlink() or not dockerignore_path.is_file():
        raise ValueError('a3-container-contract-missing-dockerignore')
    if compose_path.is_symlink() or not compose_path.is_file():
        raise ValueError('a3-container-contract-missing-compose')
    if a3_lock_path.is_symlink() or not a3_lock_path.is_file():
        raise ValueError('a3-container-contract-missing-lock')

    lock_summary = verify_runtime_candidate_lock(a3_lock_path)
    if lock_summary.get('stack_option') != 'A3' or lock_summary.get('total_package_count') != 14:
        raise ValueError('a3-container-contract-invalid-lock')

    df_text = dockerfile_path.read_bytes().decode('utf-8')
    stages = _parse_dockerfile_stages(df_text)
    if 'pip install' in df_text:
        raise ValueError('a3-container-contract-dockerfile-forbidden-pip-install')
    if 'chown -R veronica:veronica /app' in df_text:
        raise ValueError('a3-container-contract-dockerfile-app-must-be-readonly')
    stage_map = {st['name']: st for st in stages if st['name']}
    builder_base = stage_map.get('builder-base')
    builder_a3 = stage_map.get('builder-a3')
    app_base = stage_map.get('app-base')
    a3_stage = stage_map.get('a3')

    if builder_base is None or builder_base['base'] != 'python:3.14-slim':
        raise ValueError('a3-container-contract-dockerfile-missing:FROM python:3.14-slim AS builder-base')
    if builder_a3 is None or builder_a3['base'] != 'builder-base':
        raise ValueError('a3-container-contract-dockerfile-missing:FROM builder-base AS builder-a3')
    if a3_stage is None or a3_stage['base'] != 'app-base':
        raise ValueError('a3-container-contract-dockerfile-missing:FROM app-base AS a3')
    _validate_app_base_and_uid(app_base, extra_stages=(a3_stage,), err_prefix='a3-container-contract')
    if a3_stage['env_vars'].get('PYTHONDONTWRITEBYTECODE') != '1':
        raise ValueError('a3-container-contract-dockerfile-missing:PYTHONDONTWRITEBYTECODE=1')
    expected_builder_base_copies = [
        ([], ['src/veronica/__init__.py'], '/build/src/veronica/__init__.py'),
        ([], ['src/veronica/dependency_lock_verifier.py'], '/build/src/veronica/dependency_lock_verifier.py'),
        ([], ['spec/contract/source_inputs'], '/build/spec/contract/source_inputs'),
        ([], ['tools/runtime/install_a2_container_wheels.py'], '/build/tools/runtime/install_a2_container_wheels.py'),
    ]
    if builder_base['copy_ops'] != expected_builder_base_copies or builder_base['run_cmds'] or builder_base['add_ops']:
        raise ValueError('a3-container-contract-dockerfile-missing:install_a2_container_wheels.py')
    expected_builder_a3_copies = [
        ([], ['tools/runtime/requirements.a3.lock.json'], '/build/tools/runtime/requirements.a3.lock.json'),
    ]
    if builder_a3['copy_ops'] != expected_builder_a3_copies or builder_a3['add_ops']:
        raise ValueError('a3-container-contract-dockerfile-missing:requirements.a3.lock.json')
    expected_installer_cmds = [[
        'python', '-B',
        '/build/tools/runtime/install_a2_container_wheels.py',
        '--lock-file', '/build/tools/runtime/requirements.a3.lock.json',
        '--venv-dir', '/opt/veronica-a3-venv',
    ]]
    if len(builder_a3['run_cmds']) != 1 or _split_unconditional_and_subcommands(builder_a3['run_cmds'][0]) != expected_installer_cmds:
        raise ValueError('a3-container-contract-dockerfile-missing:install_a2_container_wheels.py')
    if a3_stage['effective_user'] != 'veronica':
        raise ValueError(f"a3-container-contract-dockerfile-nonroot-required:{a3_stage['effective_user']}")
    if not a3_stage['has_healthcheck']:
        raise ValueError('a3-container-contract-dockerfile-missing:HEALTHCHECK')
    if not any(
        flags == ['--from=builder-a3']
        and srcs == ['/opt/veronica-a3-venv']
        and dest == '/opt/veronica-a3-venv'
        for flags, srcs, dest in a3_stage['copy_ops']
    ):
        raise ValueError('a3-container-contract-dockerfile-missing:COPY --from=builder-a3')
    expected_a3_copies = [
        (['--from=builder-a3'], ['/opt/veronica-a3-venv'], '/opt/veronica-a3-venv'),
        ([], ['tools/runtime/requirements.a3.lock.json'], '/app/tools/runtime/requirements.a3.lock.json'),
    ]
    if a3_stage['copy_ops'] != expected_a3_copies:
        raise ValueError('a3-container-contract-dockerfile-missing:requirements.a3.lock.json')
    if a3_stage['effective_entrypoint'] != 'ENTRYPOINT ["/opt/veronica-a3-venv/bin/python", "-B", "-m", "veronica.cli"]':
        raise ValueError('a3-container-contract-dockerfile-missing:ENTRYPOINT ["/opt/veronica-a3-venv/bin/python"')
    if not stages or stages[-1]['name'] != 'a3':
        raise ValueError('a3-container-contract-dockerfile-default-target-must-be-a3')

    di_text = dockerignore_path.read_text(encoding='utf-8')
    for token in (
        '!tools/runtime/requirements.a3.lock.json',
        '!tools/runtime/install_a2_container_wheels.py',
    ):
        if token not in di_text:
            raise ValueError(f'a3-container-contract-dockerignore-missing:{token}')

    comp_text = compose_path.read_text(encoding='utf-8')
    a3_doc = _parse_compose_doc(comp_text)
    if 'include' in a3_doc:
        raise ValueError('a3-container-contract-compose-include-forbidden')
    a3_services = a3_doc.get('services') if isinstance(a3_doc.get('services'), dict) else {}
    unexpected_a3 = sorted(set(a3_services.keys()) - {'veronica-postgres', 'veronica-a3'})
    if unexpected_a3:
        raise ValueError(f'a3-container-contract-compose-unexpected-service:{unexpected_a3[0]}')
    pg_cfg = a3_services.get('veronica-postgres')
    app_cfg = a3_services.get('veronica-a3')
    if not isinstance(pg_cfg, dict) or pg_cfg.get('image') != 'postgres:18-alpine':
        raise ValueError('a3-container-contract-compose-missing:postgres:18-alpine')
    if 'build' in pg_cfg:
        raise ValueError('a3-container-contract-compose-postgres-build-forbidden')
    _check_compose_service_isolation(
        pg_cfg,
        prefix='a3-container-contract-compose',
        service_suffix='veronica-postgres',
        forbid_user=False,
        forbid_image=False,
    )
    if not isinstance(app_cfg, dict):
        raise ValueError('a3-container-contract-compose-missing:veronica-a3')
    a3_build = app_cfg.get('build')
    _check_compose_build_cfg(
        a3_build,
        expected_context='.',
        expected_target='a3',
        repo_root=root,
        compose_dir=compose_path.parent,
        dockerfile_err='a3-container-contract-compose-missing:dockerfile: Dockerfile',
        context_err='a3-container-contract-compose-invalid-build-context',
        target_err='a3-container-contract-compose-missing:target: a3',
    )
    if app_cfg.get('read_only') != 'true':
        raise ValueError('a3-container-contract-compose-missing:read_only: true')
    if 'cap_drop' not in app_cfg:
        raise ValueError('a3-container-contract-compose-missing:cap_drop:')
    if not _compose_list_contains(app_cfg, 'cap_drop', 'ALL'):
        raise ValueError('a3-container-contract-compose-missing:- ALL')
    if not _compose_list_contains(app_cfg, 'security_opt', 'no-new-privileges:true'):
        raise ValueError('a3-container-contract-compose-missing:no-new-privileges:true')
    _check_compose_service_isolation(
        app_cfg,
        prefix='a3-container-contract-compose',
        forbid_user=True,
    )
    pg_env = pg_cfg.get('environment') if isinstance(pg_cfg.get('environment'), dict) else {}
    pg_pw_val = pg_env.get('POSTGRES_PASSWORD')
    if not isinstance(pg_pw_val, str) or re.fullmatch(r'\$\{VERONICA_POSTGRES_PASSWORD:\?[^{}]+\}', pg_pw_val) is None:
        raise ValueError('a3-container-contract-compose-missing:VERONICA_POSTGRES_PASSWORD:?')
    a3_env = app_cfg.get('environment') if isinstance(app_cfg.get('environment'), dict) else {}
    dsn_val = a3_env.get('VERONICA_AGENT_POSTGRES_DSN')
    if not isinstance(dsn_val, str) or not dsn_val:
        raise ValueError('a3-container-contract-compose-missing:VERONICA_AGENT_POSTGRES_DSN:')
    dsn_re = re.compile(
        r'^postgresql://'
        r'(?:[A-Za-z0-9._-]+|\$\{VERONICA_POSTGRES_USER:[-?][A-Za-z0-9._-]+\}):'
        r'\$\{VERONICA_POSTGRES_PASSWORD:\?[^{}]+\}'
        r'@veronica-postgres:5432/'
        r'(?:[A-Za-z0-9._-]+|\$\{VERONICA_POSTGRES_DB:[-?][A-Za-z0-9._-]+\})$'
    )
    if dsn_re.match(dsn_val) is None:
        raise ValueError('a3-container-contract-compose-missing:VERONICA_POSTGRES_PASSWORD:?')
    a3_top_vols = a3_doc.get('volumes') if isinstance(a3_doc.get('volumes'), dict) else {}
    if pg_cfg.get('volumes') != ['veronica_a3_pgdata:/var/lib/postgresql']:
        raise ValueError('a3-container-contract-compose-invalid-postgres-volume-binding')
    if set(a3_top_vols.keys()) != {'veronica_a3_data', 'veronica_a3_pgdata'} or any(
        v is not None for v in a3_top_vols.values()
    ):
        raise ValueError('a3-container-contract-compose-invalid-top-volumes')
    a3_vols = app_cfg.get('volumes') if isinstance(app_cfg.get('volumes'), list) else []
    pubkeys_vol_re = re.compile(
        r'^\$\{VERONICA_ED25519_PUBKEYS_FILE:\?[^}]+\}:/etc/veronica/ed25519_pubkeys\.json:ro$'
    )
    if not any(isinstance(v, str) and pubkeys_vol_re.match(v) for v in a3_vols):
        raise ValueError('a3-container-contract-compose-missing:VERONICA_ED25519_PUBKEYS_FILE:?')
    if len(a3_vols) != 2 or 'veronica_a3_data:/var/lib/veronica' not in a3_vols:
        raise ValueError('a3-container-contract-compose-invalid-volume-binding')
    dep = app_cfg.get('depends_on')
    pg_dep = dep.get('veronica-postgres') if isinstance(dep, dict) else None
    if not isinstance(pg_dep, dict) or pg_dep.get('condition') != 'service_healthy':
        raise ValueError('a3-container-contract-compose-missing:service_healthy')

    body = {
        'format': A3_CONTAINER_STACK_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'mode': 'contracts_only',
        'verified': True,
        'contracts_verified': True,
        'lock_package_count': lock_summary['total_package_count'],
        'contract_digests': {
            'dockerfile_a3_sha256': 'sha256:' + hashlib.sha256(dockerfile_path.read_bytes()).hexdigest(),
            'dockerignore_a3_sha256': 'sha256:' + hashlib.sha256(dockerignore_path.read_bytes()).hexdigest(),
            'compose_a3_sha256': 'sha256:' + hashlib.sha256(compose_path.read_bytes()).hexdigest(),
            'requirements_a3_lock_sha256': lock_summary['runtime_lock_sha256'],
            'runtime_lock_summary_digest': lock_summary['runtime_lock_summary_digest'],
        },
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'a3_container_stack_digest': _canonical_digest(body),
    }


def verify_a3_container_stack(
    repo_root: Path,
    *,
    contracts_only: bool = False,
    build: bool = True,
    image_tag: Optional[str] = None,
    startup_timeout_seconds: float = 45.0,
) -> dict:
    """Verify Option A3 read-only Dockerfile target `a3` + postgres:18-alpine stack with zero host third-party deps (CT694)."""
    root = Path(repo_root).resolve()
    contracts_report = validate_a3_container_contracts(root)
    if contracts_only:
        return contracts_report
    if not build and not image_tag:
        raise ValueError('a3-container-no-build-requires-image-tag')

    suffix = secrets.token_hex(6)
    net_name = f'veronica-a3-net-{suffix}'
    pg_name = f'veronica-a3-pg-{suffix}'
    app_name = f'veronica-a3-app-{suffix}'
    tag = image_tag or f'veronica-a3-verify:{suffix}'
    remove_image = image_tag is None and build
    pg_password = secrets.token_hex(16)
    pg_dsn = f'postgresql://veronica:{pg_password}@{pg_name}:5432/veronica_a3'

    def _run_docker(args: list, *, timeout: float = 120.0, env_extra: Optional[dict] = None) -> subprocess.CompletedProcess:
        env = dict(os.environ)
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            ['docker', *args],
            cwd=str(root),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

    with tempfile.TemporaryDirectory(prefix='veronica_a3_verify_') as tmp_str:
        tmp_dir = Path(tmp_str)
        created_containers = []
        network_created = False
        image_built = False
        try:
            if build:
                b_res = _run_docker(['build', '-f', 'Dockerfile', '--target', 'a3', '-t', tag, '.'], timeout=300.0)
                if b_res.returncode != 0:
                    raise RuntimeError(f'a3-container-build-failed:{b_res.returncode}:{b_res.stderr.strip()}')
                image_built = True

            _assert_a3_image_nonroot(_run_docker, tag, 'a3-container')

            n_res = _run_docker(['network', 'create', net_name], timeout=30.0)
            if n_res.returncode != 0:
                raise RuntimeError(f'a3-container-network-failed:{n_res.returncode}:{n_res.stderr.strip()}')
            network_created = True

            created_containers.append(pg_name)
            pg_res = _run_docker(
                [
                    'run', '-d', '--name', pg_name, '--network', net_name,
                    '-e', 'POSTGRES_DB=veronica_a3',
                    '-e', 'POSTGRES_USER=veronica',
                    '-e', 'POSTGRES_PASSWORD',
                    'postgres:18-alpine',
                ],
                timeout=60.0,
                env_extra={'POSTGRES_PASSWORD': pg_password},
            )
            if pg_res.returncode != 0:
                raise RuntimeError(f'a3-container-postgres-start-failed:{pg_res.returncode}:{pg_res.stderr.strip()}')

            deadline = time.monotonic() + startup_timeout_seconds
            while time.monotonic() < deadline:
                chk = _run_docker(['exec', pg_name, 'pg_isready', '-U', 'veronica', '-d', 'veronica_a3'], timeout=10.0)
                if chk.returncode == 0:
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError('a3-container-postgres-not-ready')

            # Generate ephemeral Ed25519 keypair inside the built A3 image (zero host cryptography required)
            keygen_code = (
                "import json; "
                "from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; "
                "from cryptography.hazmat.primitives import serialization; "
                "sk = Ed25519PrivateKey.generate(); "
                "print(json.dumps({"
                "'priv_hex': sk.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()).hex(), "
                "'pub_hex': sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()"
                "}))"
            )
            kg_res = _run_docker(
                ['run', '--rm', '--entrypoint', '/opt/veronica-a3-venv/bin/python', tag, '-B', '-c', keygen_code],
                timeout=30.0,
            )
            if kg_res.returncode != 0:
                raise RuntimeError(f'a3-container-keygen-failed:{kg_res.returncode}:{kg_res.stderr.strip()}')
            keypair = json.loads(kg_res.stdout.strip())
            priv_hex = str(keypair['priv_hex'])
            pubkeys_file = tmp_dir / 'ed25519_pubkeys.json'
            pubkeys_file.write_text(json.dumps({'keys': {'k-a3': keypair['pub_hex']}}) + '\n', encoding='utf-8')
            rbac_file = tmp_dir / 'rbac_policy.json'
            rbac_file.write_text(
                json.dumps({
                    'format': 'veronica-rbac-policy-v1',
                    'tenants': {
                        'tenant-a3': {
                            'principal-admin': ['tenant_admin'],
                            'principal-agent': ['agent_operator'],
                            'principal-audit': ['auditor'],
                        }
                    },
                }) + '\n',
                encoding='utf-8',
            )

            def _start_app(data_vol: Path) -> None:
                data_vol.mkdir(parents=True, exist_ok=True)
                os.chmod(str(data_vol), 0o777)
                if app_name not in created_containers:
                    created_containers.append(app_name)
                a_res = _run_docker(
                    [
                        'run', '-d', '--name', app_name, '--network', net_name,
                        '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
                        '-e', 'VERONICA_AGENT_POSTGRES_DSN',
                        '-v', f'{data_vol}:/var/lib/veronica',
                        '-v', f'{pubkeys_file}:/etc/veronica/ed25519_pubkeys.json:ro',
                        '-v', f'{rbac_file}:/etc/veronica/rbac_policy.json:ro',
                        tag,
                        'serve-asgi', '--data-dir', '/var/lib/veronica', '--host', '0.0.0.0', '--port', '8080',
                        '--ed25519-pubkeys-file', '/etc/veronica/ed25519_pubkeys.json',
                        '--rbac-policy-file', '/etc/veronica/rbac_policy.json',
                        '--modules-root', '/app/modules',
                    ],
                    timeout=60.0,
                    env_extra={'VERONICA_AGENT_POSTGRES_DSN': pg_dsn},
                )
                if a_res.returncode != 0:
                    raise RuntimeError(f'a3-container-app-start-failed:{a_res.returncode}:{a_res.stderr.strip()}')

                health_code = (
                    f"import urllib.request; "
                    f"r = urllib.request.urlopen('http://{app_name}:8080/health', timeout=2); "
                    f"assert r.status == 200"
                )
                app_deadline = time.monotonic() + startup_timeout_seconds
                while time.monotonic() < app_deadline:
                    h_res = _run_docker(
                        [
                            'run', '--rm', '--network', net_name,
                            '--entrypoint', '/opt/veronica-a3-venv/bin/python', tag, '-B', '-c', health_code,
                        ],
                        timeout=15.0,
                    )
                    if h_res.returncode == 0:
                        return
                    time.sleep(0.4)
                raise RuntimeError('a3-container-app-not-healthy')

            # 1. Start read-only app container #1 and run Ed25519 + RBAC multi-tenant Postgres E2E probe
            _start_app(tmp_dir / 'data1')

            ro_chk = _run_docker(['exec', app_name, 'sh', '-c', 'touch /tmp/ro_probe_should_fail'], timeout=15.0)
            if ro_chk.returncode == 0 or 'Read-only file system' not in ro_chk.stderr:
                raise RuntimeError(f'a3-container-rootfs-not-readonly:{ro_chk.returncode}:{ro_chk.stderr.strip()}')

            probe1_code = (
                "import json, os, httpx\n"
                "from veronica.adapters.ed25519_boundary import sign_ed25519_request\n"
                f"base = 'http://{app_name}:8080'\n"
                "priv = bytes.fromhex(os.environ['VERONICA_PROBE_PRIV_HEX'])\n"
                "def req(m, p, t, pr, b=None, sign=True):\n"
                "    raw = json.dumps(b).encode('utf-8') if b is not None else b''\n"
                "    hdrs = {'X-Veronica-Tenant-Id': t, 'X-Veronica-Principal-Id': pr}\n"
                "    if b is not None:\n"
                "        hdrs['Content-Type'] = 'application/json'\n"
                "    if sign:\n"
                "        hdrs.update(sign_ed25519_request('k-a3', priv, m, p, raw, extra_headers={'X-Veronica-Tenant-Id': t, 'X-Veronica-Principal-Id': pr}))\n"
                "    return httpx.request(m, base + p, headers=hdrs, content=raw, timeout=15.0)\n"
                "assert httpx.get(base + '/health', timeout=5.0).status_code == 200\n"
                "rrdy = httpx.get(base + '/ready', timeout=5.0)\n"
                "assert rrdy.status_code == 200 and rrdy.json()['status'] == 'ready' and rrdy.json()['agent_store_backend'] == 'postgres' and rrdy.json()['rbac_enabled'] is True and rrdy.json()['checks'] == {'data_dir': 'ok', 'postgres': 'ok'}, rrdy.text\n"
                "assert req('GET', '/v1/tenants/tenant-a3/agent/audit', 'tenant-a3', 'principal-audit', sign=False).status_code == 401\n"
                "rw = req('GET', '/v1/tenants/tenant-a3/rbac/whoami', 'tenant-a3', 'principal-agent')\n"
                "assert rw.status_code == 200 and rw.json()['rbac_enabled'] is True and 'agent:turn:execute' in rw.json()['permissions'], rw.text\n"
                "rg = req('POST', '/v1/tenants/tenant-a3/agent/grants', 'tenant-a3', 'principal-admin', {'grant_id': 'g-a3-cli', 'principal_id': 'principal-agent', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 120, 'max_tokens_per_call': 40})\n"
                "assert rg.status_code == 200, rg.text\n"
                "rt = req('POST', '/v1/tenants/tenant-a3/agent/turns', 'tenant-a3', 'principal-agent', {'grant_id': 'g-a3-cli', 'work_order_id': 'wo-a3-cli', 'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'a3 cli probe'}], 'max_tokens': 20})\n"
                "assert rt.status_code == 200 and rt.json()['status'] == 'completed', rt.text\n"
                "assert req('POST', '/v1/tenants/tenant-a3/agent/turns', 'tenant-a3', 'principal-audit', {'grant_id': 'g-a3-cli', 'work_order_id': 'wo-a3-forbid', 'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'forbid'}], 'max_tokens': 10}).status_code == 403\n"
                "assert req('GET', '/v1/tenants/tenant-a3/agent/audit', 'tenant-other', 'principal-other').status_code == 403\n"
                "rrev = req('POST', '/v1/tenants/tenant-a3/agent/grants/g-a3-cli/revoke', 'tenant-a3', 'principal-admin', {})\n"
                "assert rrev.status_code == 200 and rrev.json()['state'] == 'revoked', rrev.text\n"
                "assert req('POST', '/v1/tenants/tenant-a3/agent/turns', 'tenant-a3', 'principal-agent', {'grant_id': 'g-a3-cli', 'work_order_id': 'wo-a3-after-rev', 'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'revoked'}], 'max_tokens': 10}).status_code == 403\n"
                "ra = req('GET', '/v1/tenants/tenant-a3/agent/audit', 'tenant-a3', 'principal-audit')\n"
                "assert ra.status_code == 200, ra.text\n"
                "print(ra.text)\n"
            )
            p1_res = _run_docker(
                [
                    'run', '--rm', '--network', net_name,
                    '-e', 'VERONICA_PROBE_PRIV_HEX',
                    '--entrypoint', '/opt/veronica-a3-venv/bin/python', tag, '-B', '-c', probe1_code,
                ],
                timeout=45.0,
                env_extra={'VERONICA_PROBE_PRIV_HEX': priv_hex},
            )
            if p1_res.returncode != 0:
                raise RuntimeError(f'a3-container-probe1-failed:{p1_res.returncode}:{p1_res.stderr.strip()}')
            snap_before = json.loads(p1_res.stdout.strip())
            if verify_agent_audit_snapshot(snap_before).get('verified') is not True or snap_before.get('completed_turn_count') != 1:
                raise RuntimeError('a3-container-audit-before-invalid')

            # 2. SIGKILL container #1 and cold-restart container #2 on brand-new empty data dir
            k_res = _run_docker(['kill', '-s', 'SIGKILL', app_name], timeout=20.0)
            if k_res.returncode != 0:
                raise RuntimeError(f'a3-container-sigkill-failed:{k_res.returncode}')
            rm_res = _run_docker(['rm', '-f', app_name], timeout=20.0)
            if rm_res.returncode != 0:
                raise RuntimeError(f'a3-container-rm-failed:{rm_res.returncode}:{rm_res.stderr.strip()}')
            created_containers[:] = [c for c in created_containers if c != app_name]
            _start_app(tmp_dir / 'data2')

            probe2_code = (
                "import os, httpx\n"
                "from veronica.adapters.ed25519_boundary import sign_ed25519_request\n"
                f"base = 'http://{app_name}:8080'\n"
                "rrdy2 = httpx.get(base + '/ready', timeout=5.0)\n"
                "assert rrdy2.status_code == 200 and rrdy2.json()['status'] == 'ready' and rrdy2.json()['agent_store_backend'] == 'postgres' and rrdy2.json()['rbac_enabled'] is True and rrdy2.json()['checks'] == {'data_dir': 'ok', 'postgres': 'ok'}, rrdy2.text\n"
                "priv = bytes.fromhex(os.environ['VERONICA_PROBE_PRIV_HEX'])\n"
                "hdrs = {'X-Veronica-Tenant-Id': 'tenant-a3', 'X-Veronica-Principal-Id': 'principal-audit'}\n"
                "hdrs.update(sign_ed25519_request('k-a3', priv, 'GET', '/v1/tenants/tenant-a3/agent/audit', b'', extra_headers=dict(hdrs)))\n"
                "ra = httpx.get(base + '/v1/tenants/tenant-a3/agent/audit', headers=hdrs, timeout=15.0)\n"
                "assert ra.status_code == 200, ra.text\n"
                "print(ra.text)\n"
            )
            p2_res = _run_docker(
                [
                    'run', '--rm', '--network', net_name,
                    '-e', 'VERONICA_PROBE_PRIV_HEX',
                    '--entrypoint', '/opt/veronica-a3-venv/bin/python', tag, '-B', '-c', probe2_code,
                ],
                timeout=45.0,
                env_extra={'VERONICA_PROBE_PRIV_HEX': priv_hex},
            )
            if p2_res.returncode != 0:
                raise RuntimeError(f'a3-container-probe2-failed:{p2_res.returncode}:{p2_res.stderr.strip()}')
            snap_after = json.loads(p2_res.stdout.strip())
            if (
                verify_agent_audit_snapshot(snap_after).get('verified') is not True
                or snap_after.get('agent_audit_snapshot_digest') != snap_before.get('agent_audit_snapshot_digest')
            ):
                raise RuntimeError('a3-container-sigkill-digest-mismatch')
        finally:
            _teardown_a3_resources(
                _run_docker,
                containers=created_containers,
                net_name=net_name,
                network_created=network_created,
                bind_dirs=(tmp_dir / 'data1', tmp_dir / 'data2'),
                image_tag=tag,
                remove_image=remove_image,
                image_built=image_built,
                prefix='a3-container',
            )

    body = {
        'format': A3_CONTAINER_STACK_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'mode': 'live_a3_container_stack',
        'verified': True,
        'contracts_verified': True,
        'lock_package_count': contracts_report['lock_package_count'],
        'postgres_backend_verified': True,
        'ed25519_auth_verified': True,
        'unsigned_rejected_401': True,
        'cross_tenant_rejected_403': True,
        'read_only_rootfs_verified': True,
        'sigkill_cold_recovery_verified': True,
        'agent_audit_snapshot_digest': snap_after['agent_audit_snapshot_digest'],
        'contract_digests': contracts_report['contract_digests'],
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'a3_container_stack_digest': _canonical_digest(body),
    }


def _extract_yaml_block_scalar(yaml_text: str, key_name: str) -> str:
    """Extract a `key_name: |` literal block scalar from a YAML ConfigMap using stdlib only."""
    lines = yaml_text.splitlines()
    for idx, line in enumerate(lines):
        if re.match(rf'^\s*{re.escape(key_name)}:\s*\|\s*$', line):
            base_indent = len(line) - len(line.lstrip(' '))
            block_lines = []
            for body_line in lines[idx + 1 :]:
                if not body_line.strip():
                    block_lines.append('')
                    continue
                cur_indent = len(body_line) - len(body_line.lstrip(' '))
                if cur_indent <= base_indent:
                    break
                block_lines.append(body_line)
            if not block_lines:
                raise ValueError(f'k8s-a3-configmap-empty-block:{key_name}')
            min_indent = min(len(bl) - len(bl.lstrip(' ')) for bl in block_lines if bl.strip())
            return '\n'.join(bl[min_indent:] if len(bl) >= min_indent else '' for bl in block_lines)
    raise ValueError(f'k8s-a3-configmap-missing-block:{key_name}')


def validate_k8s_a3_deployment_contracts(repo_root: Path) -> dict:
    """Fail-closed static verification of Option A3 Kubernetes production-hardened manifests (`deploy/k8s/`)."""
    root = Path(repo_root).resolve()
    deploy_dir = root / 'deploy'
    if deploy_dir.is_symlink():
        raise ValueError('k8s-a3-contracts-symlink-rejected:deploy')
    k8s_dir = deploy_dir / 'k8s'
    if k8s_dir.is_symlink():
        raise ValueError('k8s-a3-contracts-symlink-rejected:k8s')
    if not k8s_dir.is_dir():
        raise ValueError('k8s-a3-contracts-dir-missing')

    allowed_names = set(_K8S_REQUIRED_FILES)
    for entry in sorted(k8s_dir.iterdir()):
        if entry.name not in allowed_names:
            raise ValueError(f'k8s-a3-contracts-unexpected-entry:{entry.name}')

    texts: dict = {}
    manifest_digests: dict = {}
    for filename in _K8S_REQUIRED_FILES:
        fpath = k8s_dir / filename
        if fpath.is_symlink():
            raise ValueError(f'k8s-a3-contracts-symlink-rejected:{filename}')
        if not fpath.is_file():
            raise ValueError(f'k8s-a3-contracts-missing-file:{filename}')
        raw = fpath.read_bytes()
        text = raw.decode('utf-8')
        if _K8S_PRIVATE_KEY_RE.search(text) is not None:
            raise ValueError(f'k8s-a3-contracts-private-key-forbidden:{filename}')
        if filename.endswith('.yaml'):
            if _K8S_INLINE_PG_CREDS_RE.search(text) is not None:
                raise ValueError(f'k8s-a3-contracts-inline-postgres-creds-forbidden:{filename}')
            if _K8S_SECRET_KIND_RE.search(text) is not None:
                raise ValueError(f'k8s-a3-contracts-committed-secret-forbidden:{filename}')
        texts[filename] = text
        manifest_digests[filename] = 'sha256:' + hashlib.sha256(raw).hexdigest()

    dep = texts['deployment.yaml']
    if _K8S_INLINE_DSN_VALUE_RE.search(dep) is not None:
        raise ValueError('k8s-a3-deployment-inline-dsn-value-forbidden')
    for token in (
        'kind: Deployment',
        'app.kubernetes.io/name: veronica-a3',
        'replicas: 2',
        'maxUnavailable: 0',
        'automountServiceAccountToken: false',
        'runAsNonRoot: true',
        'runAsUser: 10001',
        'runAsGroup: 10001',
        'fsGroup: 10001',
        'readOnlyRootFilesystem: true',
        'allowPrivilegeEscalation: false',
        '- ALL',
        'type: RuntimeDefault',
        'podAntiAffinity:',
        'serve-asgi',
        '--ed25519-pubkeys-file',
        '--rbac-policy-file',
        'VERONICA_AGENT_POSTGRES_DSN',
        'secretKeyRef:',
        'optional: false',
        'path: /health',
        'path: /ready',
        'emptyDir:',
        '/var/lib/veronica',
        'readOnly: true',
    ):
        if token not in dep:
            raise ValueError(f'k8s-a3-deployment-missing:{token}')
    if dep.count('readOnly: true') < 2:
        raise ValueError('k8s-a3-deployment-config-mounts-must-be-readonly')

    svc = texts['service.yaml']
    for token in ('kind: Service', 'app.kubernetes.io/name: veronica-a3', 'type: ClusterIP', 'port: 80', 'targetPort: http'):
        if token not in svc:
            raise ValueError(f'k8s-a3-service-missing:{token}')

    pdb = texts['pdb.yaml']
    for token in ('kind: PodDisruptionBudget', 'minAvailable: 1', 'app.kubernetes.io/name: veronica-a3'):
        if token not in pdb:
            raise ValueError(f'k8s-a3-pdb-missing:{token}')

    netpol = texts['networkpolicy.yaml']
    for token in (
        'kind: NetworkPolicy',
        'app.kubernetes.io/name: veronica-a3',
        '- Ingress',
        '- Egress',
        'port: 8080',
        'port: 5432',
        'port: 53',
        'port: 443',
    ):
        if token not in netpol:
            raise ValueError(f'k8s-a3-networkpolicy-missing:{token}')

    cm = texts['configmap.example.yaml']
    for token in ('kind: ConfigMap', 'ed25519_pubkeys.json:', 'rbac_policy.json:', 'veronica-rbac-policy-v1'):
        if token not in cm:
            raise ValueError(f'k8s-a3-configmap-missing:{token}')
    try:
        pubkeys_obj = json.loads(_extract_yaml_block_scalar(cm, 'ed25519_pubkeys.json'))
        rbac_obj = json.loads(_extract_yaml_block_scalar(cm, 'rbac_policy.json'))
    except json.JSONDecodeError as exc:
        raise ValueError('k8s-a3-configmap-invalid-json') from exc
    if not isinstance(pubkeys_obj, dict) or not isinstance(pubkeys_obj.get('keys'), dict) or not pubkeys_obj['keys']:
        raise ValueError('k8s-a3-configmap-invalid-pubkeys-schema')
    if (
        not isinstance(rbac_obj, dict)
        or rbac_obj.get('format') != 'veronica-rbac-policy-v1'
        or not isinstance(rbac_obj.get('tenants'), dict)
        or not rbac_obj['tenants']
    ):
        raise ValueError('k8s-a3-configmap-invalid-rbac-schema')

    body = {
        'format': K8S_A3_CONTRACTS_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'verified': True,
        'file_count': len(_K8S_REQUIRED_FILES),
        'replicas_configured': 2,
        'readiness_probe_path': '/ready',
        'liveness_probe_path': '/health',
        'zero_inline_secrets_verified': True,
        'hardened_security_context_verified': True,
        'pdb_and_networkpolicy_verified': True,
        'manifest_digests': manifest_digests,
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'k8s_a3_contracts_digest': _canonical_digest(body),
    }


def validate_k8s_preview_contracts(repo_root: Path) -> dict:
    """Fail-closed static verification of Kubernetes preview overlay (`deploy/k8s-preview/`) and preview Dockerfiles."""
    root = Path(repo_root).resolve()
    core_k8s = validate_k8s_a3_deployment_contracts(root)

    deploy_dir = root / 'deploy'
    if deploy_dir.is_symlink():
        raise ValueError('k8s-preview-contracts-symlink-rejected:deploy')
    preview_dir = deploy_dir / 'k8s-preview'
    if preview_dir.is_symlink():
        raise ValueError('k8s-preview-contracts-symlink-rejected:k8s-preview')
    if not preview_dir.is_dir():
        raise ValueError('k8s-preview-contracts-dir-missing')

    allowed_names = set(_K8S_PREVIEW_REQUIRED_FILES)
    for entry in sorted(preview_dir.iterdir()):
        if entry.name not in allowed_names:
            raise ValueError(f'k8s-preview-contracts-unexpected-entry:{entry.name}')

    texts: dict = {}
    manifest_digests: dict = {}
    for filename in _K8S_PREVIEW_REQUIRED_FILES:
        fpath = preview_dir / filename
        if fpath.is_symlink():
            raise ValueError(f'k8s-preview-contracts-symlink-rejected:{filename}')
        if not fpath.is_file():
            raise ValueError(f'k8s-preview-contracts-missing-file:{filename}')
        raw = fpath.read_bytes()
        text = raw.decode('utf-8')
        if _K8S_PRIVATE_KEY_RE.search(text) is not None:
            raise ValueError(f'k8s-preview-contracts-private-key-forbidden:{filename}')
        if filename.endswith('.yaml'):
            if _K8S_INLINE_PG_CREDS_RE.search(text) is not None:
                raise ValueError(f'k8s-preview-contracts-inline-postgres-creds-forbidden:{filename}')
            if _K8S_SECRET_KIND_RE.search(text) is not None:
                raise ValueError(f'k8s-preview-contracts-committed-secret-forbidden:{filename}')
        texts[filename] = text
        manifest_digests[filename] = 'sha256:' + hashlib.sha256(raw).hexdigest()

    stack = texts['preview-stack.yaml']
    patch = texts['veronica-a3-preview-patch.yaml']
    kustom = texts['kustomization.yaml']

    for forbidden, code in (
        ('veronica-control', 'k8s-preview-legacy-control-label-forbidden'),
        ('/opt/veronica-a3-venv/bin/python', 'k8s-preview-worker-invalid-venv-command'),
        (':latest', 'k8s-preview-unpinned-latest-image-forbidden'),
    ):
        if forbidden in stack or forbidden in patch:
            raise ValueError(code)

    for token in (
        'kind: PersistentVolumeClaim',
        'name: veronica-shared-preview-pvc',
        'ReadWriteMany',
        'name: veronica-cookieless-frame',
        'name: veronica-cookieless-frame-pdb',
        'name: veronica-preview-worker',
        'name: veronica-preview-worker-pdb',
        'name: veronica-preview-worker-headless',
        'clusterIP: None',
        'runAsUser: 10002',
        'command: ["python", "-B", "-m", "veronica.preview_worker_service"]',
        'name: veronica-office-engine',
        'name: veronica-office-engine-pdb',
        'value: "http://veronica-a3:80"',
        'name: veronica-a3-preview-egress',
        'port: 8091',
        'port: 9980',
        'port: 8080',
        'app.kubernetes.io/name: veronica-a3',
    ):
        if token not in stack:
            raise ValueError(f'k8s-preview-stack-missing:{token}')

    if stack.count('livenessProbe:') < 3:
        raise ValueError('k8s-preview-stack-missing-liveness-probes')
    if stack.count('readinessProbe:') < 3:
        raise ValueError('k8s-preview-stack-missing-readiness-probes')
    if stack.count('kind: PodDisruptionBudget') < 3:
        raise ValueError('k8s-preview-stack-missing-pdbs')
    if stack.count('runAsNonRoot: true') < 3:
        raise ValueError('k8s-preview-stack-missing-run-as-non-root')
    if stack.count('allowPrivilegeEscalation: false') < 3:
        raise ValueError('k8s-preview-stack-missing-no-privilege-escalation')
    if stack.count('app.kubernetes.io/name: veronica-a3') < 4:
        raise ValueError('k8s-preview-stack-control-selector-incomplete')

    for token in (
        'name: veronica-a3',
        'fsGroup: 10001',
        'VERONICA_SHARED_PREVIEW_DIR',
        '/mnt/shared-preview',
        'VERONICA_WOPI_HOST_BASE_URL',
        'http://veronica-a3:80',
        'VERONICA_PREVIEW_WORKER_MODE',
        'VERONICA_PREVIEW_REQUIRE_SHARED_PG',
        'VERONICA_PREVIEW_USE_AESGCM',
        'mountPath: /tmp',
        'claimName: veronica-shared-preview-pvc',
    ):
        if token not in patch:
            raise ValueError(f'k8s-preview-patch-missing:{token}')

    for token in (
        '../k8s/deployment.yaml',
        '../k8s/service.yaml',
        '../k8s/pdb.yaml',
        '../k8s/networkpolicy.yaml',
        'preview-stack.yaml',
        'veronica-a3-preview-patch.yaml',
    ):
        if token not in kustom:
            raise ValueError(f'k8s-preview-kustomization-missing:{token}')

    # Verify companion preview Dockerfiles & Compose hardening
    df_ctrl = root / 'deploy' / 'docker' / 'Dockerfile.preview-control'
    df_frame = root / 'deploy' / 'docker' / 'Dockerfile.cookieless-frame'
    comp_prod = root / 'deploy' / 'compose' / 'preview-production.yaml'
    comp_oo = root / 'deploy' / 'compose' / 'preview-production.onlyoffice.yaml'
    web_df = root / 'apps' / 'web' / 'Dockerfile'
    for p, err in (
        (df_ctrl, 'k8s-preview-missing-dockerfile-preview-control'),
        (df_frame, 'k8s-preview-missing-dockerfile-cookieless-frame'),
        (comp_prod, 'k8s-preview-missing-compose-preview-production'),
        (comp_oo, 'k8s-preview-missing-compose-onlyoffice-override'),
        (web_df, 'k8s-preview-missing-web-dockerfile'),
    ):
        if p.is_symlink() or not p.is_file():
            raise ValueError(err)

    df_ctrl_text = df_ctrl.read_text(encoding='utf-8')
    for token in ('ARG BASE_IMAGE', '/mnt/shared-preview', '10001:10001', 'USER veronica'):
        if token not in df_ctrl_text:
            raise ValueError(f'k8s-preview-dockerfile-control-missing:{token}')

    df_frame_text = df_frame.read_text(encoding='utf-8')
    for token in ('preview-server.ts', 'USER 65532:65532', 'ENTRYPOINT ["node", "/srv/frame/preview-server.ts"]'):
        if token not in df_frame_text:
            raise ValueError(f'k8s-preview-dockerfile-frame-missing:{token}')

    comp_prod_text = comp_prod.read_text(encoding='utf-8')
    if 'ONLYOFFICE_JWT_SECRET:-' in comp_prod_text:
        raise ValueError('k8s-preview-compose-empty-onlyoffice-jwt-forbidden')
    if 'preview-server.ts:/srv/frame/preview-server.ts' in comp_prod_text:
        raise ValueError('k8s-preview-compose-single-file-frame-bindmount-forbidden')
    for token in ('deploy/docker/Dockerfile.preview-control', 'deploy/docker/Dockerfile.cookieless-frame'):
        if token not in comp_prod_text:
            raise ValueError(f'k8s-preview-compose-prod-missing:{token}')

    comp_oo_text = comp_oo.read_text(encoding='utf-8')
    if '${ONLYOFFICE_JWT_SECRET:?' not in comp_oo_text:
        raise ValueError('k8s-preview-compose-onlyoffice-jwt-required-missing')

    web_df_text = web_df.read_text(encoding='utf-8')
    if 'COPY --from=builder --chown=studio:studio /app/public ./public' not in web_df_text:
        raise ValueError('k8s-preview-web-dockerfile-missing-public-copy')

    body = {
        'format': K8S_PREVIEW_CONTRACTS_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'verified': True,
        'core_k8s_a3_contracts_digest': core_k8s['k8s_a3_contracts_digest'],
        'file_count': len(_K8S_PREVIEW_REQUIRED_FILES),
        'preview_workloads_verified': 3,
        'worker_headless_service_verified': True,
        'shared_rwx_pvc_verified': True,
        'manifest_digests': manifest_digests,
        'maturity': _honest_maturity(),
    }
    return {
        **body,
        'k8s_preview_contracts_digest': _canonical_digest(body),
    }


def verify_a3_multi_replica_stack(
    repo_root: Path,
    *,
    contracts_only: bool = False,
    build: bool = True,
    image_tag: Optional[str] = None,
    startup_timeout_seconds: float = 45.0,
) -> dict:
    """Verify 2 simultaneous read-only Option A3 (`target: a3`) replicas over shared `postgres:18-alpine` (CT709).

    Proves live cross-replica concurrency & HA with zero host third-party deps:
      - Both replicas enforce read-only rootfs and pass `GET /ready` (`SELECT 1`, `postgres`, `rbac_enabled`).
      - Concurrent barrier-synchronized turns against replica-a & replica-b competing for a tight budget
        yield strictly `1x200 + 1x403` (zero double-spend, zero `turn_id` collision).
      - Cross-replica emergency revoke on replica-b immediately blocks replica-a (`403`).
      - Both replicas emit byte-identical `agent_audit_snapshot_digest` verified offline.
      - `SIGKILL` replica-a leaves replica-b serving `/ready` (`200`) and identical `/agent/audit` (`200`).
    """
    root = Path(repo_root).resolve()
    a3_contracts = validate_a3_container_contracts(root)
    k8s_contracts = validate_k8s_a3_deployment_contracts(root)
    if contracts_only:
        body = {
            'format': A3_MULTI_REPLICA_FORMAT,
            'blueprint_revision': BLUEPRINT_REVISION,
            'mode': 'contracts_only',
            'verified': True,
            'contracts_verified': True,
            'replicas_configured': k8s_contracts['replicas_configured'],
            'a3_container_contracts_digest': a3_contracts['a3_container_stack_digest'],
            'k8s_a3_contracts_digest': k8s_contracts['k8s_a3_contracts_digest'],
            'maturity': _honest_maturity(),
        }
        return {**body, 'a3_multi_replica_digest': _canonical_digest(body)}

    if not build and not image_tag:
        raise ValueError('a3-multi-replica-no-build-requires-image-tag')

    def _run_docker(
        args: list,
        *,
        timeout: float = 60.0,
        env_extra: Optional[dict] = None,
    ) -> subprocess.CompletedProcess:
        env = None
        if env_extra:
            env = os.environ.copy()
            env.update(env_extra)
        return subprocess.run(
            ['docker', *args],
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
            env=env,
        )

    chk_docker = _run_docker(['version', '--format', '{{.Server.Version}}'], timeout=15.0)
    if chk_docker.returncode != 0:
        raise RuntimeError(f'a3-multi-replica-docker-unavailable:{chk_docker.stderr.strip()}')

    run_id = secrets.token_hex(6)
    net_name = f'veronica-a3-mr-net-{run_id}'
    pg_name = f'veronica-a3-mr-pg-{run_id}'
    rep_a = f'veronica-a3-mr-a-{run_id}'
    rep_b = f'veronica-a3-mr-b-{run_id}'
    tag = image_tag or f'veronica-a3-mr-verify:{run_id}'
    remove_image = image_tag is None and build
    pg_password = f'veronica-a3-mr-pg-{secrets.token_hex(12)}'
    pg_dsn = f'postgresql://veronica:{pg_password}@{pg_name}:5432/veronica_a3'

    with tempfile.TemporaryDirectory(prefix='veronica-a3-mr-') as td:
        tmp_dir = Path(td)
        created_containers = []
        network_created = False
        image_built = False
        try:
            if build:
                b_res = _run_docker(
                    ['build', '-f', str(root / 'Dockerfile'), '--target', 'a3', '-t', tag, str(root)],
                    timeout=300.0,
                )
                if b_res.returncode != 0:
                    raise RuntimeError(f'a3-multi-replica-build-failed:{b_res.returncode}:{b_res.stderr.strip()}')
                image_built = True

            _assert_a3_image_nonroot(_run_docker, tag, 'a3-multi-replica')

            n_res = _run_docker(['network', 'create', net_name], timeout=30.0)
            if n_res.returncode != 0:
                raise RuntimeError(f'a3-multi-replica-network-failed:{n_res.returncode}:{n_res.stderr.strip()}')
            network_created = True

            created_containers.append(pg_name)
            pg_res = _run_docker(
                [
                    'run', '-d', '--name', pg_name, '--network', net_name,
                    '-e', 'POSTGRES_DB=veronica_a3',
                    '-e', 'POSTGRES_USER=veronica',
                    '-e', 'POSTGRES_PASSWORD',
                    'postgres:18-alpine',
                ],
                timeout=60.0,
                env_extra={'POSTGRES_PASSWORD': pg_password},
            )
            if pg_res.returncode != 0:
                raise RuntimeError(f'a3-multi-replica-postgres-start-failed:{pg_res.returncode}:{pg_res.stderr.strip()}')

            deadline = time.monotonic() + startup_timeout_seconds
            while time.monotonic() < deadline:
                chk = _run_docker(['exec', pg_name, 'pg_isready', '-U', 'veronica', '-d', 'veronica_a3'], timeout=10.0)
                if chk.returncode == 0:
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError('a3-multi-replica-postgres-not-ready')

            keygen_code = (
                "import json; "
                "from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; "
                "from cryptography.hazmat.primitives import serialization; "
                "sk = Ed25519PrivateKey.generate(); "
                "print(json.dumps({"
                "'priv_hex': sk.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()).hex(), "
                "'pub_hex': sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()"
                "}))"
            )
            kg_res = _run_docker(
                ['run', '--rm', '--entrypoint', '/opt/veronica-a3-venv/bin/python', tag, '-B', '-c', keygen_code],
                timeout=30.0,
            )
            if kg_res.returncode != 0:
                raise RuntimeError(f'a3-multi-replica-keygen-failed:{kg_res.returncode}:{kg_res.stderr.strip()}')
            keypair = json.loads(kg_res.stdout.strip())
            priv_hex = str(keypair['priv_hex'])
            pubkeys_file = tmp_dir / 'ed25519_pubkeys.json'
            pubkeys_file.write_text(json.dumps({'keys': {'k-mr': keypair['pub_hex']}}) + '\n', encoding='utf-8')
            rbac_file = tmp_dir / 'rbac_policy.json'
            rbac_file.write_text(
                json.dumps({
                    'format': 'veronica-rbac-policy-v1',
                    'tenants': {
                        'tenant-mr': {
                            'principal-admin': ['tenant_admin'],
                            'principal-agent': ['agent_operator'],
                            'principal-audit': ['auditor'],
                        }
                    },
                }) + '\n',
                encoding='utf-8',
            )

            def _start_replica(name: str, data_vol: Path) -> None:
                data_vol.mkdir(parents=True, exist_ok=True)
                os.chmod(str(data_vol), 0o777)
                if name not in created_containers:
                    created_containers.append(name)
                a_res = _run_docker(
                    [
                        'run', '-d', '--name', name, '--network', net_name,
                        '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
                        '-e', 'VERONICA_AGENT_POSTGRES_DSN',
                        '-v', f'{data_vol}:/var/lib/veronica',
                        '-v', f'{pubkeys_file}:/etc/veronica/ed25519_pubkeys.json:ro',
                        '-v', f'{rbac_file}:/etc/veronica/rbac_policy.json:ro',
                        tag,
                        'serve-asgi', '--data-dir', '/var/lib/veronica', '--host', '0.0.0.0', '--port', '8080',
                        '--ed25519-pubkeys-file', '/etc/veronica/ed25519_pubkeys.json',
                        '--rbac-policy-file', '/etc/veronica/rbac_policy.json',
                        '--modules-root', '/app/modules',
                    ],
                    timeout=60.0,
                    env_extra={'VERONICA_AGENT_POSTGRES_DSN': pg_dsn},
                )
                if a_res.returncode != 0:
                    raise RuntimeError(f'a3-multi-replica-start-failed:{name}:{a_res.returncode}:{a_res.stderr.strip()}')

                ready_code = (
                    "import json, urllib.request; "
                    f"r = urllib.request.urlopen('http://{name}:8080/ready', timeout=4); "
                    "b = json.loads(r.read().decode('utf-8')); "
                    "assert r.status == 200 and b['status'] == 'ready' and b['agent_store_backend'] == 'postgres' and b['rbac_enabled'] is True and b['checks'] == {'data_dir': 'ok', 'postgres': 'ok'}"
                )
                app_deadline = time.monotonic() + startup_timeout_seconds
                while time.monotonic() < app_deadline:
                    h_res = _run_docker(
                        [
                            'run', '--rm', '--network', net_name,
                            '--entrypoint', '/opt/veronica-a3-venv/bin/python', tag, '-B', '-c', ready_code,
                        ],
                        timeout=15.0,
                    )
                    if h_res.returncode == 0:
                        return
                    time.sleep(0.4)
                raise RuntimeError(f'a3-multi-replica-not-ready:{name}')

            # 1. Start BOTH replicas concurrently against the single shared PostgreSQL 18 container
            _start_replica(rep_a, tmp_dir / 'data_a')
            _start_replica(rep_b, tmp_dir / 'data_b')

            for cname in (rep_a, rep_b):
                ro_chk = _run_docker(['exec', cname, 'sh', '-c', 'touch /tmp/ro_mr_should_fail'], timeout=15.0)
                if ro_chk.returncode == 0 or 'Read-only file system' not in ro_chk.stderr:
                    raise RuntimeError(f'a3-multi-replica-rootfs-not-readonly:{cname}:{ro_chk.returncode}')

            # 2. Live cross-replica probe: concurrent budget race (1x200 + 1x403), cross-replica revoke, identical audit
            mr_probe_code = (
                "import concurrent.futures, json, os, threading, httpx\n"
                "from veronica.adapters.ed25519_boundary import sign_ed25519_request\n"
                f"base_a = 'http://{rep_a}:8080'\n"
                f"base_b = 'http://{rep_b}:8080'\n"
                "priv = bytes.fromhex(os.environ['VERONICA_PROBE_PRIV_HEX'])\n"
                "def req(base, m, p, t, pr, b=None):\n"
                "    raw = json.dumps(b).encode('utf-8') if b is not None else b''\n"
                "    hdrs = {'X-Veronica-Tenant-Id': t, 'X-Veronica-Principal-Id': pr}\n"
                "    if b is not None:\n"
                "        hdrs['Content-Type'] = 'application/json'\n"
                "    hdrs.update(sign_ed25519_request('k-mr', priv, m, p, raw, extra_headers={'X-Veronica-Tenant-Id': t, 'X-Veronica-Principal-Id': pr}))\n"
                "    return httpx.request(m, base + p, headers=hdrs, content=raw, timeout=20.0)\n"
                "rg1 = req(base_a, 'POST', '/v1/tenants/tenant-mr/agent/grants', 'tenant-mr', 'principal-admin', {'grant_id': 'g-mr-race', 'principal_id': 'principal-agent', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 34, 'max_tokens_per_call': 30})\n"
                "assert rg1.status_code == 200, rg1.text\n"
                "bar = threading.Barrier(2)\n"
                "def _race(base, tag_lbl):\n"
                "    bar.wait()\n"
                "    return req(base, 'POST', '/v1/tenants/tenant-mr/agent/turns', 'tenant-mr', 'principal-agent', {'grant_id': 'g-mr-race', 'work_order_id': 'wo-mr-race', 'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'race ' + tag_lbl}], 'max_tokens': 30})\n"
                "with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:\n"
                "    fa = ex.submit(_race, base_a, 'a')\n"
                "    fb = ex.submit(_race, base_b, 'b')\n"
                "    ra, rb = fa.result(), fb.result()\n"
                "statuses = sorted([ra.status_code, rb.status_code])\n"
                "assert statuses == [200, 403], (ra.status_code, ra.text, rb.status_code, rb.text)\n"
                "winner, loser = (ra, rb) if ra.status_code == 200 else (rb, ra)\n"
                "assert winner.json().get('status') == 'completed', winner.text\n"
                "assert loser.json().get('error') == 'agent-budget-exceeded', loser.text\n"
                "rg2 = req(base_a, 'POST', '/v1/tenants/tenant-mr/agent/grants', 'tenant-mr', 'principal-admin', {'grant_id': 'g-mr-rev', 'principal_id': 'principal-agent', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 120, 'max_tokens_per_call': 40})\n"
                "assert rg2.status_code == 200, rg2.text\n"
                "rt_b = req(base_b, 'POST', '/v1/tenants/tenant-mr/agent/turns', 'tenant-mr', 'principal-agent', {'grant_id': 'g-mr-rev', 'work_order_id': 'wo-mr-rev', 'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'cross replica turn'}], 'max_tokens': 20})\n"
                "assert rt_b.status_code == 200 and rt_b.json()['status'] == 'completed', rt_b.text\n"
                "rrev = req(base_b, 'POST', '/v1/tenants/tenant-mr/agent/grants/g-mr-rev/revoke', 'tenant-mr', 'principal-admin', {})\n"
                "assert rrev.status_code == 200 and rrev.json()['state'] == 'revoked', rrev.text\n"
                "rblk = req(base_a, 'POST', '/v1/tenants/tenant-mr/agent/turns', 'tenant-mr', 'principal-agent', {'grant_id': 'g-mr-rev', 'work_order_id': 'wo-mr-rev2', 'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'must block'}], 'max_tokens': 10})\n"
                "assert rblk.status_code == 403 and rblk.json().get('error') == 'agent-grant-revoked', (rblk.status_code, rblk.text)\n"
                "# Prompt-token budget overrun pre-check blocks oversized prompt before LLM call\n"
                "rg_big = req(base_a, 'POST', '/v1/tenants/tenant-mr/agent/grants', 'tenant-mr', 'principal-admin', {'grant_id': 'g-mr-prompt', 'principal_id': 'principal-agent', 'allowed_models': ['gpt-4o-mini'], 'budget_token_limit': 25, 'max_tokens_per_call': 10})\n"
                "assert rg_big.status_code == 200, rg_big.text\n"
                "rbig = req(base_b, 'POST', '/v1/tenants/tenant-mr/agent/turns', 'tenant-mr', 'principal-agent', {'grant_id': 'g-mr-prompt', 'work_order_id': 'wo-mr-big', 'model': 'gpt-4o-mini', 'messages': [{'role': 'user', 'content': 'x' * 200}], 'max_tokens': 1})\n"
                "assert rbig.status_code == 403 and rbig.json().get('error') == 'agent-budget-exceeded', (rbig.status_code, rbig.text)\n"
                "# Cross-replica distributed Ed25519 nonce replay protection via shared Postgres UNLOGGED table\n"
                "rep_hdrs = {'X-Veronica-Tenant-Id': 'tenant-mr', 'X-Veronica-Principal-Id': 'principal-audit'}\n"
                "rep_hdrs.update(sign_ed25519_request('k-mr', priv, 'GET', '/v1/tenants/tenant-mr/agent/audit', b'', extra_headers=dict(rep_hdrs)))\n"
                "r_once = httpx.get(base_a + '/v1/tenants/tenant-mr/agent/audit', headers=rep_hdrs, timeout=20.0)\n"
                "assert r_once.status_code == 200, r_once.text\n"
                "r_replay_b = httpx.get(base_b + '/v1/tenants/tenant-mr/agent/audit', headers=rep_hdrs, timeout=20.0)\n"
                "assert r_replay_b.status_code == 401 and r_replay_b.json().get('error') == 'ed25519-nonce-replay', (r_replay_b.status_code, r_replay_b.text)\n"
                "# Cross-replica shared WorkOrder state (run on A -> list/audit on B, cross-principal 403)\n"
                "rwo_a = req(base_a, 'POST', '/v1/tenants/tenant-mr/workorders/wo-mr-shared/run', 'tenant-mr', 'principal-admin', {})\n"
                "assert rwo_a.status_code == 200, rwo_a.text\n"
                "rwo_list_b = req(base_b, 'GET', '/v1/tenants/tenant-mr/workorders', 'tenant-mr', 'principal-admin')\n"
                "assert rwo_list_b.status_code == 200 and 'wo-mr-shared' in rwo_list_b.json().get('work_orders', []), rwo_list_b.text\n"
                "rwo_aud_a = req(base_a, 'GET', '/v1/tenants/tenant-mr/workorders/wo-mr-shared/audit', 'tenant-mr', 'principal-admin')\n"
                "rwo_aud_b = req(base_b, 'GET', '/v1/tenants/tenant-mr/workorders/wo-mr-shared/audit', 'tenant-mr', 'principal-admin')\n"
                "assert rwo_aud_a.status_code == 200 and rwo_aud_b.status_code == 200 and rwo_aud_a.json() == rwo_aud_b.json()\n"
                "rwo_403 = req(base_b, 'GET', '/v1/tenants/tenant-mr/workorders/wo-mr-shared/audit', 'tenant-mr', 'principal-audit')\n"
                "assert rwo_403.status_code == 403, (rwo_403.status_code, rwo_403.text)\n"
                "# Cross-replica shared Governed Module lifecycle (admit A -> invoke B -> revoke A -> blocked B)\n"
                "rm_adm = req(base_a, 'POST', '/v1/tenants/tenant-mr/modules/echo_governed_module/admit', 'tenant-mr', 'principal-admin', {})\n"
                "assert rm_adm.status_code == 200, rm_adm.text\n"
                "rm_inv_b = req(base_b, 'POST', '/v1/tenants/tenant-mr/modules/echo_governed_module/invoke', 'tenant-mr', 'principal-agent', {'message': 'cross-replica-mod'})\n"
                "assert rm_inv_b.status_code == 200 and rm_inv_b.json()['result']['echo'] == 'cross-replica-mod', rm_inv_b.text\n"
                "rm_rev_a = req(base_a, 'POST', '/v1/tenants/tenant-mr/modules/echo_governed_module/revoke', 'tenant-mr', 'principal-admin', {})\n"
                "assert rm_rev_a.status_code == 200 and rm_rev_a.json()['state'] == 'revoked', rm_rev_a.text\n"
                "rm_blk_b = req(base_b, 'POST', '/v1/tenants/tenant-mr/modules/echo_governed_module/invoke', 'tenant-mr', 'principal-agent', {'message': 'must-fail'})\n"
                "assert rm_blk_b.status_code in (400, 403), (rm_blk_b.status_code, rm_blk_b.text)\n"
                "rm_aud_a = req(base_a, 'GET', '/v1/tenants/tenant-mr/modules/audit', 'tenant-mr', 'principal-audit')\n"
                "rm_aud_b = req(base_b, 'GET', '/v1/tenants/tenant-mr/modules/audit', 'tenant-mr', 'principal-audit')\n"
                "assert rm_aud_a.status_code == 200 and rm_aud_b.status_code == 200 and rm_aud_a.json() == rm_aud_b.json()\n"
                "sa = req(base_a, 'GET', '/v1/tenants/tenant-mr/agent/audit', 'tenant-mr', 'principal-audit')\n"
                "sb = req(base_b, 'GET', '/v1/tenants/tenant-mr/agent/audit', 'tenant-mr', 'principal-audit')\n"
                "assert sa.status_code == 200 and sb.status_code == 200\n"
                "ja, jb = sa.json(), sb.json()\n"
                "assert ja == jb, (ja, jb)\n"
                "print(json.dumps(ja, sort_keys=True))\n"
            )
            p1_res = _run_docker(
                [
                    'run', '--rm', '--network', net_name,
                    '-e', 'VERONICA_PROBE_PRIV_HEX',
                    '--entrypoint', '/opt/veronica-a3-venv/bin/python', tag, '-B', '-c', mr_probe_code,
                ],
                timeout=60.0,
                env_extra={'VERONICA_PROBE_PRIV_HEX': priv_hex},
            )
            if p1_res.returncode != 0:
                raise RuntimeError(f'a3-multi-replica-probe-failed:{p1_res.returncode}:{p1_res.stderr.strip()}')
            snap_before = json.loads(p1_res.stdout.strip())
            if (
                verify_agent_audit_snapshot(snap_before).get('verified') is not True
                or snap_before.get('completed_turn_count') != 2
                or snap_before.get('grant_count') != 3
                or snap_before.get('active_grant_count') != 2
            ):
                raise RuntimeError('a3-multi-replica-audit-before-invalid')

            # 3. SIGKILL replica-a -> replica-b continues serving /ready (200) and identical /agent/audit (200)
            k_res = _run_docker(['kill', '-s', 'SIGKILL', rep_a], timeout=20.0)
            if k_res.returncode != 0:
                raise RuntimeError(f'a3-multi-replica-sigkill-failed:{k_res.returncode}')
            rm_res = _run_docker(['rm', '-f', rep_a], timeout=20.0)
            if rm_res.returncode != 0:
                raise RuntimeError(f'a3-multi-replica-rm-failed:{rm_res.returncode}:{rm_res.stderr.strip()}')
            created_containers[:] = [c for c in created_containers if c != rep_a]

            failover_code = (
                "import json, os, httpx\n"
                "from veronica.adapters.ed25519_boundary import sign_ed25519_request\n"
                f"base_b = 'http://{rep_b}:8080'\n"
                "rr = httpx.get(base_b + '/ready', timeout=5.0)\n"
                "assert rr.status_code == 200 and rr.json()['status'] == 'ready' and rr.json()['agent_store_backend'] == 'postgres' and rr.json()['rbac_enabled'] is True and rr.json()['checks'] == {'data_dir': 'ok', 'postgres': 'ok'}, rr.text\n"
                "priv = bytes.fromhex(os.environ['VERONICA_PROBE_PRIV_HEX'])\n"
                "hdrs = {'X-Veronica-Tenant-Id': 'tenant-mr', 'X-Veronica-Principal-Id': 'principal-audit'}\n"
                "hdrs.update(sign_ed25519_request('k-mr', priv, 'GET', '/v1/tenants/tenant-mr/agent/audit', b'', extra_headers=dict(hdrs)))\n"
                "ra = httpx.get(base_b + '/v1/tenants/tenant-mr/agent/audit', headers=hdrs, timeout=15.0)\n"
                "assert ra.status_code == 200, ra.text\n"
                "print(ra.text)\n"
            )
            p2_res = _run_docker(
                [
                    'run', '--rm', '--network', net_name,
                    '-e', 'VERONICA_PROBE_PRIV_HEX',
                    '--entrypoint', '/opt/veronica-a3-venv/bin/python', tag, '-B', '-c', failover_code,
                ],
                timeout=45.0,
                env_extra={'VERONICA_PROBE_PRIV_HEX': priv_hex},
            )
            if p2_res.returncode != 0:
                raise RuntimeError(f'a3-multi-replica-failover-failed:{p2_res.returncode}:{p2_res.stderr.strip()}')
            snap_after = json.loads(p2_res.stdout.strip())
            if (
                verify_agent_audit_snapshot(snap_after).get('verified') is not True
                or snap_after.get('agent_audit_snapshot_digest') != snap_before.get('agent_audit_snapshot_digest')
            ):
                raise RuntimeError('a3-multi-replica-failover-digest-mismatch')
        finally:
            _teardown_a3_resources(
                _run_docker,
                containers=created_containers,
                net_name=net_name,
                network_created=network_created,
                bind_dirs=(tmp_dir / 'data_a', tmp_dir / 'data_b'),
                image_tag=tag,
                remove_image=remove_image,
                image_built=image_built,
                prefix='a3-multi-replica',
            )

    body = {
        'format': A3_MULTI_REPLICA_FORMAT,
        'blueprint_revision': BLUEPRINT_REVISION,
        'mode': 'live_2_replicas_postgres',
        'verified': True,
        'contracts_verified': True,
        'replicas_verified': 2,
        'both_replicas_ready_verified': True,
        'both_replicas_readonly_rootfs_verified': True,
        'cross_replica_budget_race_fenced_200_403': True,
        'cross_replica_revoke_propagated_403': True,
        'cross_replica_audit_digest_identical': True,
        'replica_a_sigkill_failover_to_b_verified': True,
        'agent_audit_snapshot_digest': snap_after['agent_audit_snapshot_digest'],
        'a3_container_contracts_digest': a3_contracts['a3_container_stack_digest'],
        'k8s_a3_contracts_digest': k8s_contracts['k8s_a3_contracts_digest'],
        'maturity': _honest_maturity(),
    }
    return {**body, 'a3_multi_replica_digest': _canonical_digest(body)}
