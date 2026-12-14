"""5-service read-only Docker Compose container stack verifier (CT620/CT621).

Provides:
  1. Static fail-closed contract validation for Dockerfile, compose.yaml, and .dockerignore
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
import secrets
import socket
import subprocess
import time
from typing import Optional
from urllib import error as urlerror, request as urlrequest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.multi_process_topology import (
    _signed_http_json,
    sign_interservice_headers,
)
from veronica.tenant_runtime import verify_audit_snapshot, verify_module_audit_snapshot


CONTAINER_STACK_FORMAT = 'veronica-ap00-container-stack-v1'
MULTITENANT_CONTAINER_FORMAT = 'veronica-ap00-multitenant-container-v1'
BLUEPRINT_REVISION = 'veronica-blueprint-kernel-v1-revision-0036'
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
        raw = err.read().decode('utf-8', errors='replace')
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {'raw': raw}
        return err.code, parsed


def validate_container_packaging_contracts(repo_root: Path) -> dict:
    """Fail-closed static verification of Dockerfile, compose.yaml, and .dockerignore."""
    root = Path(repo_root).resolve()
    dockerfile_path = root / 'Dockerfile'
    compose_path = root / 'compose.yaml'
    dockerignore_path = root / '.dockerignore'

    if not dockerfile_path.is_file():
        raise ValueError('container-contract-missing-dockerfile')
    if not compose_path.is_file():
        raise ValueError('container-contract-missing-compose')
    if not dockerignore_path.is_file():
        raise ValueError('container-contract-missing-dockerignore')

    dockerfile = dockerfile_path.read_text(encoding='utf-8')
    compose = compose_path.read_text(encoding='utf-8')
    dockerignore = dockerignore_path.read_text(encoding='utf-8')

    # Dockerfile invariants
    for req in (
        'FROM python:3.13-slim',
        'COPY modules /app/modules',
        'USER veronica',
        'chown -R veronica:veronica /var/lib/veronica',
        'PYTHONDONTWRITEBYTECODE=1',
        'HEALTHCHECK',
        'veronica.cli',
    ):
        if req not in dockerfile:
            raise ValueError(f'container-contract-dockerfile-missing:{req}')
    if 'pip install' in dockerfile:
        raise ValueError('container-contract-dockerfile-forbidden-pip-install')
    if 'chown -R veronica:veronica /app' in dockerfile:
        raise ValueError('container-contract-dockerfile-app-must-be-readonly')

    # compose.yaml invariants
    for svc in EXPECTED_SERVICES:
        if f'  {svc}:' not in compose:
            raise ValueError(f'container-contract-compose-missing-service:{svc}')
    for vol in EXPECTED_VOLUMES:
        if f'  {vol}:' not in compose:
            raise ValueError(f'container-contract-compose-missing-volume:{vol}')
    if compose.count('read_only: true') < len(EXPECTED_SERVICES):
        raise ValueError('container-contract-compose-missing-read-only')
    if 'VERONICA_INTERSERVICE_SECRET' not in compose:
        raise ValueError('container-contract-compose-missing-secret-env')
    if 'gateway_data' in compose:
        raise ValueError('container-contract-compose-gateway-must-be-stateless')

    # .dockerignore invariants
    ignore_lines = {line.strip() for line in dockerignore.splitlines() if line.strip() and not line.strip().startswith('#')}
    for req_ignore in ('.git', 'tools', '!plans/contract_foundation/R36_49_REQUIREMENTS_COVERAGE_MAP.md'):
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
    compose_file: str = 'compose.yaml',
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
    compose_file: str = 'compose.yaml',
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
    """Fail-closed static verification of Dockerfile, .dockerignore, and compose.multitenant.yaml."""
    root = Path(repo_root).resolve()
    base = validate_container_packaging_contracts(root)
    compose_mt_path = root / 'compose.multitenant.yaml'
    if not compose_mt_path.is_file():
        raise ValueError('multitenant-container-contract-missing-compose')
    compose_mt = compose_mt_path.read_text(encoding='utf-8')

    for req in (
        '  multitenant:',
        'serve-multitenant',
        '--require-hmac',
        'read_only: true',
        'VERONICA_INTERSERVICE_SECRET',
        'VERONICA_INTERSERVICE_PREVIOUS_SECRET',
        'multitenant_data:/var/lib/veronica',
        '  multitenant_data:',
    ):
        if req not in compose_mt:
            raise ValueError(f'multitenant-container-contract-compose-missing:{req}')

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
    """Validate compose.multitenant.yaml contracts and optionally run live read-only Docker verification."""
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
    compose_file = 'compose.multitenant.yaml'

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
