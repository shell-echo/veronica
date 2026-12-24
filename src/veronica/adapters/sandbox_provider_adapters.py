"""Dual Production Sandbox Adapters: `ShellEchoProviderAdapter` & `NeutralHttpSandboxAdapter`.

Both adapters implement `NeutralSandboxWorkspacePort` and `NeutralSandboxExecPort`, share the
exact same `PinnedEgressHttpClient`, `LogicalSecretRegistry` (`SecretRefPort`), and
`normalize_bounded_exec_output` governance boundary, with zero special architectural privilege
for Shell Echo (DR-02, DR-04).

Zero third-party dependencies (pure Python 3.14+ stdlib).
"""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from typing import Any, Dict, Mapping, Optional, Sequence
from urllib import parse as urlparse

from veronica.adapters.sandbox_boundary import SandboxBoundaryError
from veronica.adapters.sandbox_egress_boundary import (
    PinnedEgressHttpClient,
    SafeEgressPolicy,
    SandboxEgressError,
)
from veronica.sandbox_contract import (
    DEFAULT_INLINE_OUTPUT_MAX_BYTES,
    NeutralSandboxExecPort,
    NeutralSandboxWorkspacePort,
    SecretRefPort,
    normalize_bounded_exec_output,
    resolve_capability_ref,
)


_SUPPORTED_ADAPTER_AUTH_MODES = frozenset(('bearer', 'api_key_header'))
_SHELL_ECHO_WORKDIR_RE = re.compile(r'^/(workspace|tmp)(/[A-Za-z0-9_-][A-Za-z0-9._-]*)*\Z')


def _to_shell_echo_command_argv(command: str) -> list[str]:
    """Encode a shell command into Provider exec `command: string[]` with zero CR/LF, <=4096 chars, preserving stdin."""
    if not isinstance(command, str) or not command.strip() or '\x00' in command:
        raise ValueError('sandbox-exec-invalid-command')
    if '\n' in command or '\r' in command:
        encoded = base64.b64encode(command.encode('utf-8')).decode('ascii')
        # Using `eval "$(...)"` preserves FD 0 stdin for the script while containing zero CR/LF.
        wrapper = f'eval "$(printf %s {encoded} | base64 -d)"'
        if len(wrapper) > 4096:
            raise ValueError('sandbox-exec-command-exceeds-schema-item-limit')
        return ['/bin/sh', '-c', wrapper]
    if len(command) > 4096:
        raise ValueError('sandbox-exec-command-exceeds-schema-item-limit')
    return ['/bin/sh', '-c', command]


def _to_shell_echo_working_dir(cwd: Optional[str]) -> str:
    """Map neutral/legacy workspace paths into Provider exec `working_directory` (^/(workspace|tmp)... <=256)."""
    if not cwd or not cwd.strip():
        return '/workspace'
    cleaned = cwd.strip()
    if cleaned.startswith('/mnt/user-data/workspace'):
        suffix = cleaned[len('/mnt/user-data/workspace'):]
        cleaned = '/workspace' + suffix
    if len(cleaned) > 256 or _SHELL_ECHO_WORKDIR_RE.fullmatch(cleaned) is None:
        raise ValueError(f'sandbox-provider-invalid-working-directory:{cleaned}')
    return cleaned


class SandboxFencingRejectedError(SandboxBoundaryError):
    """Raised when the remote mutation endpoint rejects a stale fencing token or generation."""

    def __init__(self, status_code: int = 409, detail: str = '') -> None:
        super().__init__(status_code, 'sandbox-fencing-token-rejected', detail)


class SandboxIdempotencyConflictError(SandboxBoundaryError):
    """Raised when the remote endpoint detects conflicting payload digest on an existing idempotency key."""

    def __init__(self, status_code: int = 409, detail: str = '') -> None:
        super().__init__(status_code, 'sandbox-idempotency-digest-conflict', detail)


def compute_exec_request_digest(*, command: str, cwd: Optional[str], timeout_seconds: int) -> str:
    canonical = json.dumps(
        {'command': command, 'cwd': cwd or '', 'timeout_seconds': int(timeout_seconds)},
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=False,
    ).encode('utf-8')
    return 'sha256:' + hashlib.sha256(canonical).hexdigest()


class _BaseNeutralHttpAdapter:
    """Shared egress, purpose-scoped secret binding, and fail-closed error handling."""

    def __init__(
        self,
        *,
        base_url: str,
        egress_policy: SafeEgressPolicy,
        tenant_id: str,
        service_identity: str,
        secret_resolver: Optional[SecretRefPort] = None,
        logical_secret_id: Optional[str] = None,
        cleanup_logical_secret_id: Optional[str] = None,
        auth_mode: str = 'bearer',
        http_client: Optional[PinnedEgressHttpClient] = None,
    ) -> None:
        if auth_mode not in _SUPPORTED_ADAPTER_AUTH_MODES:
            raise ValueError(f'sandbox-adapter-unsupported-auth-mode:{auth_mode}')
        self._base_url = base_url.rstrip('/')
        self._tenant_id = tenant_id
        self._service_identity = service_identity
        self._secret_resolver = secret_resolver
        self._logical_secret_id = logical_secret_id
        self._cleanup_logical_secret_id = cleanup_logical_secret_id
        self._auth_mode = auth_mode
        self._client = http_client if http_client is not None else PinnedEgressHttpClient(egress_policy)

    def _auth_headers(self, *, purpose: str) -> Dict[str, str]:
        if self._secret_resolver is None:
            return {}
        # P2-01: Purpose-scoped logical secret ID (cleanup uses its own dedicated secret ID if configured).
        secret_id = (
            self._cleanup_logical_secret_id
            if purpose == 'sandbox_cleanup' and self._cleanup_logical_secret_id
            else self._logical_secret_id
        )
        if not secret_id:
            return {}
        secret = self._secret_resolver.resolve_secret(
            logical_secret_id=secret_id,
            tenant_id=self._tenant_id,
            service_identity=self._service_identity,
            purpose=purpose,
            auth_mode=self._auth_mode,
        )
        if self._auth_mode == 'bearer':
            return {'Authorization': f'Bearer {secret}'}
        return {'X-Sandbox-Api-Key': secret}

    def _call_json(
        self,
        method: str,
        path: str,
        *,
        purpose: str = 'sandbox_api',
        payload: Optional[Mapping[str, Any]] = None,
        extra_headers: Optional[Mapping[str, str]] = None,
        timeout: Optional[float] = None,
    ) -> tuple[int, Dict[str, str], Any]:
        headers = self._auth_headers(purpose=purpose)
        if extra_headers:
            headers.update({str(k): str(v) for k, v in extra_headers.items()})
        try:
            return self._client.request_json(
                method,
                f'{self._base_url}{path}',
                payload=payload,
                headers=headers,
                timeout=timeout,
            )
        except SandboxEgressError as exc:
            raise SandboxBoundaryError(502, exc.code, exc.detail) from exc
        except OSError as exc:
            raise SandboxBoundaryError(503, 'sandbox-transport-unreachable', str(exc)) from exc

    @staticmethod
    def _raise_for_conflict_or_error(status: int, data: Any, default_code: str) -> None:
        err_code = ''
        detail = ''
        if isinstance(data, Mapping):
            err_code = str(data.get('error_code') or data.get('error') or data.get('code') or '')
            detail = str(data.get('message') or data.get('detail') or '')
        low = f'{err_code} {detail}'.lower()
        if status == 409:
            if 'fenc' in low or 'generation' in low or 'stale' in low:
                raise SandboxFencingRejectedError(409, detail or err_code)
            if 'idempoten' in low or 'digest' in low:
                raise SandboxIdempotencyConflictError(409, detail or err_code)
            raise SandboxBoundaryError(409, err_code or 'sandbox-conflict', detail)
        if status >= 400:
            raise SandboxBoundaryError(status, err_code or default_code, detail)


class ShellEchoProviderAdapter(_BaseNeutralHttpAdapter):
    """Production adapter targeting the `shell-echo/sandbox` Provider API."""

    def adapter_kind(self) -> str:
        return 'shell_echo_provider'

    def manifest(self) -> Dict[str, Any]:
        status, _, data = self._call_json('GET', '/v1/capabilities')
        self._raise_for_conflict_or_error(status, data, 'sandbox-manifest-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-manifest')
        raw_caps = data.get('capabilities') or []
        profiles = ['veronica.sandbox.workspace@1.0.0/workspace-v1']
        for item in raw_caps:
            cid = str(item.get('id') if isinstance(item, Mapping) else item)
            if cid in ('sandbox.exec', 'coding', 'shell', 'exec'):
                ref = resolve_capability_ref('exec').canonical_ref
                if ref not in profiles:
                    profiles.append(ref)
            elif cid in ('sandbox.files', 'files'):
                ref = resolve_capability_ref('files').canonical_ref
                if ref not in profiles:
                    profiles.append(ref)
            elif cid in ('sandbox.browser', 'browser'):
                ref = resolve_capability_ref('browser').canonical_ref
                if ref not in profiles:
                    profiles.append(ref)
        # P1-10: Fail-closed defaults — never optimistically assume durable_dedup_exec or fencing if omitted!
        return {
            'adapter_kind': self.adapter_kind(),
            'provider_name': str(data.get('provider_name') or 'shell-echo-provider-v1'),
            'provider_version': str(data.get('provider_version') or data.get('version') or '0.0.0'),
            'guarantee_tier': str(data.get('guarantee_tier') or 'single_dispatch_attempt'),
            'endpoint_fencing_supported': bool(data.get('endpoint_fencing_supported', False)),
            'profiles': profiles,
        }

    def create_workspace(
        self,
        *,
        allocation_id: str,
        idempotency_key: str,
        fencing_token: int,
        profiles: Sequence[str],
        network_policy_ref: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            'allocation_id': allocation_id,
            'idempotency_key': idempotency_key,
            'fencing_token': int(fencing_token),
            'profiles': [resolve_capability_ref(p).canonical_ref for p in profiles],
        }
        if network_policy_ref:
            body['network_policy_ref'] = network_policy_ref
        if ttl_seconds is not None:
            body['ttl_seconds'] = int(ttl_seconds)
        status, _, data = self._call_json(
            'POST',
            '/v1/sandboxes',
            payload=body,
            extra_headers={'Idempotency-Key': idempotency_key},
        )
        self._raise_for_conflict_or_error(status, data, 'sandbox-create-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-create-response')
        remote_id = str(data.get('sandbox_id') or data.get('workspace_id') or '').strip()
        if not remote_id:
            raise SandboxBoundaryError(502, 'sandbox-missing-remote-workspace-id')
        return {
            'remote_workspace_id': remote_id,
            'generation': int(data.get('generation') or 1),
            'fencing_token': int(data.get('fencing_token') or fencing_token),
            'operation_id': str(data.get('operation_id') or ''),
            'status': str(data.get('status') or 'active'),
        }

    def inspect_workspace(self, remote_workspace_id: str) -> Dict[str, Any]:
        qid = urlparse.quote(remote_workspace_id, safe='')
        status, _, data = self._call_json('GET', f'/v1/sandboxes/{qid}')
        self._raise_for_conflict_or_error(status, data, 'sandbox-inspect-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-inspect-response')
        return {
            'remote_workspace_id': str(data.get('sandbox_id') or remote_workspace_id),
            'generation': int(data.get('generation') or 1),
            'fencing_token': int(data.get('fencing_token') or 0),
            'status': str(data.get('status') or 'active'),
        }

    def destroy_workspace(
        self,
        remote_workspace_id: str,
        *,
        expected_generation: int,
        fencing_token: int,
        operation_id: str,
        cleanup_binding_id: str,
    ) -> Dict[str, Any]:
        qid = urlparse.quote(remote_workspace_id, safe='')
        status, _, data = self._call_json(
            'POST',
            f'/v1/sandboxes/{qid}:terminate',
            purpose='sandbox_cleanup',
            payload={
                'operation_id': operation_id,
                'expected_generation': int(expected_generation),
                'fencing_token': int(fencing_token),
                'cleanup_binding_id': cleanup_binding_id,
            },
        )
        self._raise_for_conflict_or_error(status, data, 'sandbox-destroy-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-destroy-response')
        # P0-03: Never assume physical deletion on HTTP 202 or missing receipt!
        receipt_id = str(data.get('deletion_receipt_id') or data.get('receipt_id') or '').strip()
        verified = (
            status in (200, 204)
            and data.get('verified_deleted') is True
            and bool(receipt_id)
        )
        return {
            'remote_workspace_id': remote_workspace_id,
            'operation_id': str(data.get('operation_id') or operation_id),
            'deletion_receipt_id': receipt_id,
            'verified_deleted': verified,
            'http_status': status,
        }

    def submit_exec(
        self,
        remote_workspace_id: str,
        *,
        operation_id: str,
        attempt_id: str,
        idempotency_key: str,
        request_digest: str,
        expected_generation: int,
        fencing_token: int,
        command: str,
        cwd: Optional[str] = None,
        timeout_seconds: int = 30,
        max_output_bytes: int = DEFAULT_INLINE_OUTPUT_MAX_BYTES,
    ) -> Dict[str, Any]:
        qid = urlparse.quote(remote_workspace_id, safe='')
        eff_timeout = max(1, int(timeout_seconds))
        deadline_at = (datetime.now(timezone.utc) + timedelta(seconds=eff_timeout)).strftime('%Y-%m-%dT%H:%M:%SZ')
        # Strict alignment with shell-echo/sandbox contract/schemas/exec-request.schema.json (additionalProperties: false)
        body: Dict[str, Any] = {
            'operation_id': operation_id,
            'attempt_id': attempt_id,
            'fencing_token': int(fencing_token),
            'idempotency_key': idempotency_key,
            'request_digest': request_digest,
            'deadline_at': deadline_at,
            'expected_generation': int(expected_generation),
            'command': _to_shell_echo_command_argv(command),
            'working_directory': _to_shell_echo_working_dir(cwd),
            'result_retention_seconds': 3600,
            'capture': {
                'stdout': True,
                'stderr': True,
                'max_bytes': max(1, min(int(max_output_bytes), 8 * 1024 * 1024)),
            },
        }
        status, _, data = self._call_json(
            'POST',
            f'/v1/sandboxes/{qid}/exec',
            payload=body,
            extra_headers={'Idempotency-Key': idempotency_key},
            timeout=max(10.0, float(eff_timeout) + 10.0),
        )
        self._raise_for_conflict_or_error(status, data, 'sandbox-exec-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-exec-response')
        raw_res = data.get('exec_result') if isinstance(data.get('exec_result'), Mapping) else data.get('result')
        if isinstance(raw_res, Mapping):
            norm = normalize_bounded_exec_output(
                raw_res,
                max_inline_bytes=max_output_bytes,
                source_truncated=bool(raw_res.get('truncated', False)),
            )
            return {
                'remote_operation_id': str(data.get('operation_id') or operation_id),
                'deduplicated': bool(data.get('deduplicated', False)),
                **norm,
            }
        return {
            'remote_operation_id': str(data.get('operation_id') or operation_id),
            'status': str(data.get('status') or 'accepted'),
            'ok': False,
        }

    def get_operation(self, remote_operation_id: str) -> Dict[str, Any]:
        qop = urlparse.quote(remote_operation_id, safe='')
        status, _, data = self._call_json('GET', f'/v1/operations/{qop}')
        self._raise_for_conflict_or_error(status, data, 'sandbox-operation-lookup-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-operation-response')
        raw_op_status = str(data.get('status') or 'outcome_unknown')
        op_status = 'completed' if raw_op_status == 'succeeded' else raw_op_status
        out: Dict[str, Any] = {
            'remote_operation_id': str(data.get('operation_id') or remote_operation_id),
            'status': op_status,
            'request_digest': str(data.get('request_digest') or ''),
        }
        raw_res = data.get('exec_result') or data.get('result')
        if isinstance(raw_res, Mapping):
            out['exec'] = normalize_bounded_exec_output(raw_res)
        elif op_status in ('completed', 'failed'):
            # Per provider-operation schema, exec results live at /v1/operations/{id}/exec-result without a custom flag
            rs, _, rdata = self._call_json('GET', f'/v1/operations/{qop}/exec-result')
            if rs == 200 and isinstance(rdata, Mapping):
                out['exec'] = normalize_bounded_exec_output(rdata)
            elif rs != 404:
                self._raise_for_conflict_or_error(rs, rdata, 'sandbox-exec-result-lookup-failed')
        return out

    def cancel_operation(
        self,
        remote_workspace_id: str,
        remote_operation_id: str,
        *,
        expected_generation: int,
        fencing_token: int,
    ) -> Dict[str, Any]:
        qid = urlparse.quote(remote_workspace_id, safe='')
        status, _, data = self._call_json(
            'POST',
            f'/v1/sandboxes/{qid}/exec:cancel',
            payload={
                'operation_id': remote_operation_id,
                'expected_generation': int(expected_generation),
                'fencing_token': int(fencing_token),
            },
        )
        self._raise_for_conflict_or_error(status, data, 'sandbox-cancel-failed')
        return dict(data) if isinstance(data, Mapping) else {'cancelled': True}


class NeutralHttpSandboxAdapter(_BaseNeutralHttpAdapter):
    """Candidate neutral HTTP adapter (`neutral_http`) for third-party & minimal custom Sandboxes."""

    def adapter_kind(self) -> str:
        return 'neutral_http'

    def manifest(self) -> Dict[str, Any]:
        status, _, data = self._call_json('GET', '/v1/manifest')
        self._raise_for_conflict_or_error(status, data, 'sandbox-manifest-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-manifest')
        raw_profiles = data.get('profiles') or []
        norm_profiles = [resolve_capability_ref(str(p)).canonical_ref for p in raw_profiles]
        # P1-10: Fail-closed defaults — never assume durable_dedup_exec or fencing if omitted!
        return {
            'adapter_kind': self.adapter_kind(),
            'provider_name': str(data.get('provider_name') or 'neutral-http-sandbox'),
            'provider_version': str(data.get('provider_version') or data.get('version') or '0.0.0'),
            'guarantee_tier': str(data.get('guarantee_tier') or 'single_dispatch_attempt'),
            'endpoint_fencing_supported': bool(data.get('endpoint_fencing_supported', False)),
            'profiles': norm_profiles,
        }

    def create_workspace(
        self,
        *,
        allocation_id: str,
        idempotency_key: str,
        fencing_token: int,
        profiles: Sequence[str],
        network_policy_ref: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            'allocation_id': allocation_id,
            'idempotency_key': idempotency_key,
            'fencing_token': int(fencing_token),
            'profiles': [resolve_capability_ref(p).canonical_ref for p in profiles],
        }
        if network_policy_ref:
            body['network_policy_ref'] = network_policy_ref
        if ttl_seconds is not None:
            body['ttl_seconds'] = int(ttl_seconds)
        status, _, data = self._call_json(
            'POST',
            '/v1/workspaces',
            payload=body,
            extra_headers={'Idempotency-Key': idempotency_key},
        )
        self._raise_for_conflict_or_error(status, data, 'sandbox-create-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-create-response')
        remote_id = str(data.get('workspace_id') or '').strip()
        if not remote_id:
            raise SandboxBoundaryError(502, 'sandbox-missing-remote-workspace-id')
        return {
            'remote_workspace_id': remote_id,
            'generation': int(data.get('generation') or 1),
            'fencing_token': int(data.get('fencing_token') or fencing_token),
            'status': str(data.get('status') or 'active'),
        }

    def inspect_workspace(self, remote_workspace_id: str) -> Dict[str, Any]:
        qid = urlparse.quote(remote_workspace_id, safe='')
        status, _, data = self._call_json('GET', f'/v1/workspaces/{qid}')
        self._raise_for_conflict_or_error(status, data, 'sandbox-inspect-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-inspect-response')
        return {
            'remote_workspace_id': str(data.get('workspace_id') or remote_workspace_id),
            'generation': int(data.get('generation') or 1),
            'fencing_token': int(data.get('fencing_token') or 0),
            'status': str(data.get('status') or 'active'),
        }

    def destroy_workspace(
        self,
        remote_workspace_id: str,
        *,
        expected_generation: int,
        fencing_token: int,
        operation_id: str,
        cleanup_binding_id: str,
    ) -> Dict[str, Any]:
        qid = urlparse.quote(remote_workspace_id, safe='')
        status, _, data = self._call_json(
            'DELETE',
            f'/v1/workspaces/{qid}',
            purpose='sandbox_cleanup',
            extra_headers={
                'X-Veronica-Expected-Generation': str(int(expected_generation)),
                'X-Veronica-Fencing-Token': str(int(fencing_token)),
                'X-Veronica-Operation-Id': operation_id,
                'X-Veronica-Cleanup-Binding-Id': cleanup_binding_id,
            },
        )
        self._raise_for_conflict_or_error(status, data, 'sandbox-destroy-failed')
        receipt_id = (
            str(data.get('deletion_receipt_id') or data.get('receipt_id') or '').strip()
            if isinstance(data, Mapping)
            else ''
        )
        verified = (
            status in (200, 204)
            and isinstance(data, Mapping)
            and data.get('verified_deleted') is True
            and bool(receipt_id)
        )
        return {
            'remote_workspace_id': remote_workspace_id,
            'operation_id': str(data.get('operation_id') if isinstance(data, Mapping) and data.get('operation_id') else operation_id),
            'deletion_receipt_id': receipt_id,
            'verified_deleted': verified,
            'http_status': status,
        }

    def submit_exec(
        self,
        remote_workspace_id: str,
        *,
        operation_id: str,
        attempt_id: str,
        idempotency_key: str,
        request_digest: str,
        expected_generation: int,
        fencing_token: int,
        command: str,
        cwd: Optional[str] = None,
        timeout_seconds: int = 30,
        max_output_bytes: int = DEFAULT_INLINE_OUTPUT_MAX_BYTES,
    ) -> Dict[str, Any]:
        qid = urlparse.quote(remote_workspace_id, safe='')
        body: Dict[str, Any] = {
            'operation_id': operation_id,
            'attempt_id': attempt_id,
            'idempotency_key': idempotency_key,
            'request_digest': request_digest,
            'expected_generation': int(expected_generation),
            'fencing_token': int(fencing_token),
            'command': command,
            'timeout_seconds': int(timeout_seconds),
            'max_output_bytes': int(max_output_bytes),
        }
        if cwd:
            body['cwd'] = cwd
        status, _, data = self._call_json(
            'POST',
            f'/v1/workspaces/{qid}/exec',
            payload=body,
            extra_headers={'Idempotency-Key': idempotency_key},
            timeout=max(10.0, float(timeout_seconds) + 10.0),
        )
        self._raise_for_conflict_or_error(status, data, 'sandbox-exec-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-exec-response')
        raw_res = data.get('result') if isinstance(data.get('result'), Mapping) else data
        norm = normalize_bounded_exec_output(
            raw_res,
            max_inline_bytes=max_output_bytes,
            source_truncated=bool(raw_res.get('truncated', False)),
        )
        return {
            'remote_operation_id': str(data.get('operation_id') or operation_id),
            'deduplicated': bool(data.get('deduplicated', False)),
            **norm,
        }

    def get_operation(self, remote_operation_id: str) -> Dict[str, Any]:
        qop = urlparse.quote(remote_operation_id, safe='')
        status, _, data = self._call_json('GET', f'/v1/operations/{qop}')
        self._raise_for_conflict_or_error(status, data, 'sandbox-operation-lookup-failed')
        if not isinstance(data, Mapping):
            raise SandboxBoundaryError(502, 'sandbox-invalid-operation-response')
        out: Dict[str, Any] = {
            'remote_operation_id': str(data.get('operation_id') or remote_operation_id),
            'status': str(data.get('status') or 'outcome_unknown'),
            'request_digest': str(data.get('request_digest') or ''),
        }
        raw_res = data.get('result')
        if isinstance(raw_res, Mapping):
            out['exec'] = normalize_bounded_exec_output(raw_res)
        return out

    def cancel_operation(
        self,
        remote_workspace_id: str,
        remote_operation_id: str,
        *,
        expected_generation: int,
        fencing_token: int,
    ) -> Dict[str, Any]:
        qid = urlparse.quote(remote_workspace_id, safe='')
        qop = urlparse.quote(remote_operation_id, safe='')
        status, _, data = self._call_json(
            'POST',
            f'/v1/workspaces/{qid}/operations/{qop}/cancel',
            payload={
                'expected_generation': int(expected_generation),
                'fencing_token': int(fencing_token),
            },
        )
        self._raise_for_conflict_or_error(status, data, 'sandbox-cancel-failed')
        return dict(data) if isinstance(data, Mapping) else {'cancelled': True}


__all__ = (
    'NeutralHttpSandboxAdapter',
    'NeutralSandboxExecPort',
    'NeutralSandboxWorkspacePort',
    'SandboxFencingRejectedError',
    'SandboxIdempotencyConflictError',
    'ShellEchoProviderAdapter',
    'compute_exec_request_digest',
)
