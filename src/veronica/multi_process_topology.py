"""Multi-process per-owner service topology (BP01/BP02/BP03/BP04 + read-only B18 Gateway) for CT617/CT618/CT619.

Zero unlocked third-party dependencies, zero test-module/unittest imports.
Honesty boundary: demonstrates process-level per-owner SQLite directory isolation, cross-process
HMAC-SHA256 authentication with replay protection, and single-process SIGKILL crash recovery locally;
does NOT constitute formal ContractArtifactGate, PlatformIntegrationGate, DeploymentQualificationGate,
or ProductionApproval.
"""

from __future__ import annotations

from dataclasses import asdict
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from typing import Dict, Optional
from urllib import error as urlerror, request as urlrequest

from veronica import (
    APPLICATION_DEPENDENCY_LOCK_PASSED,
    FORMAL_CONTRACT_GATE_PASSED,
    PLATFORM_INTEGRATION_GATE_PASSED,
    PRODUCTION_APPROVED,
)
from veronica.http_server import MAX_BODY_BYTES, _VeronicaThreadingHTTPServer
from veronica.trust_runtime import LocalHmacTrustRuntime, make_ref as ref, seal_with

from admission_r36 import admission_store as adm
from artifact_eligibility_r36 import eligibility_store as art
from capability_grant_r36 import grant_store as gs
from capacity_r36 import capacity_store as caps
from context_r36 import context_store as ctxs
from credential_r36 import credential_store as creds
from data_handling_r36 import common as dhc
from data_handling_r36 import handling_store as dhs
from dispatch_r36 import dispatch_store as disps
from evidence_trust_r36.model import Ref
from execution_lifecycle_r36 import execution_store as es
from observation_r36 import projector as obs
from operability_reliability_r36 import ops_stores as ops
from provider_convergence_r36 import convergence_store as convs
from resource_cleanup_r36 import cleanup_store as cln
from shared_store_r36.sqlite_tx import open_uri_transaction
from technical_accounting_r36 import budget_settlement_store as bdg
from technical_accounting_r36 import common as acc
from technical_accounting_r36 import usage_store as usg


TOPOLOGY_FORMAT = 'veronica-ap00-multiprocess-topology-v1'
ROLE_METRICS_FORMAT = 'veronica-ap00-role-metrics-v1'
TOPOLOGY_METRICS_FORMAT = 'veronica-ap00-topology-metrics-v1'
SECRET_ENV_VAR = 'VERONICA_INTERSERVICE_SECRET'
PREVIOUS_SECRET_ENV_VAR = 'VERONICA_INTERSERVICE_PREVIOUS_SECRET'
ALLOWED_ROLES = frozenset(('bp01', 'bp02', 'bp03', 'bp04', 'gateway'))
EXPECTED_STORE_COUNTS = {'bp03': 8, 'bp01': 2, 'bp02': 1, 'bp04': 6, 'gateway': 0}
MAX_CLOCK_SKEW_SECONDS = 60
MAX_NONCE_CACHE = 4096
SIG_VERSION_HEADER = 'X-Veronica-Sig-Version'
SIGNED_HEADERS_HEADER = 'X-Veronica-Signed-Headers'
SENSITIVE_ROUTING_HEADERS = frozenset((
    'x-veronica-tenant-id',
    'x-veronica-principal-id',
    'x-veronica-role',
    'x-veronica-grant-id',
    'x-veronica-work-order-id',
    'authorization',
    'mcp-protocol-version',
))
_SINGLE_VALUE_SECURITY_PREFIXES = ('x-veronica-',)
_SINGLE_VALUE_SECURITY_EXACT = frozenset(('authorization', 'mcp-protocol-version', 'host', 'origin'))


_AUTH_ENVELOPE_SINGLE_HEADERS = frozenset((
    'x-veronica-sig-version',
    'x-veronica-signed-headers',
    'x-veronica-signature',
    'x-veronica-ed25519-signature',
    'x-veronica-key-id',
    'x-veronica-timestamp',
    'x-veronica-nonce',
    'x-veronica-tenant-id',
    'x-veronica-principal-id',
    'x-veronica-role',
))


def _iter_raw_header_pairs(headers) -> List[tuple]:
    if headers is None:
        return []
    raw_items_fn = getattr(headers, 'raw_items', None)
    if callable(raw_items_fn):
        return list(raw_items_fn())
    items_fn = getattr(headers, 'items', None)
    if callable(items_fn):
        return list(items_fn())
    return list(headers)


def normalize_unique_headers(
    headers,
    *,
    extra_single_names: tuple = (),
    err_cls=PermissionError,
) -> tuple:
    """Normalize HTTP headers case-insensitively while tracking duplicate counts."""
    strict_always = set(_AUTH_ENVELOPE_SINGLE_HEADERS)
    for n in extra_single_names:
        if isinstance(n, str) and n.strip():
            strict_always.add(n.strip().lower())
    out: Dict[str, str] = {}
    seen_counts: Dict[str, int] = {}
    for k, v in _iter_raw_header_pairs(headers):
        if not isinstance(k, str):
            continue
        lk = k.strip().lower()
        if not lk:
            continue
        val = str(v).strip()
        seen_counts[lk] = seen_counts.get(lk, 0) + 1
        if seen_counts[lk] > 1 and lk in strict_always:
            raise err_cls(f'auth-duplicate-header:{lk}')
        out[lk] = val
    return out, seen_counts


def extract_v2_signing_context(
    headers,
    *,
    extra_signed_headers: tuple = (),
    require_v2: bool = False,
    err_cls=PermissionError,
) -> tuple:
    """Resolve explicit signature version (`'1'` vs `'2'`) and verify anti-downgrade header binding."""
    clean, seen_counts = normalize_unique_headers(headers, extra_single_names=extra_signed_headers, err_cls=err_cls)
    sig_ver = clean.get('x-veronica-sig-version')
    raw_signed_hdrs = clean.get('x-veronica-signed-headers')
    if sig_ver is None:
        if raw_signed_hdrs is not None:
            raise err_cls('auth-invalid-sig-version')
        if require_v2:
            raise err_cls('auth-signature-v2-required')
        return '1', {}, clean
    if sig_ver == '1':
        if raw_signed_hdrs is not None:
            raise err_cls('auth-invalid-sig-version')
        if require_v2:
            raise err_cls('auth-signature-v2-required')
        return '1', {}, clean
    if sig_ver != '2':
        raise err_cls('auth-invalid-sig-version')

    for sens in SENSITIVE_ROUTING_HEADERS | _SINGLE_VALUE_SECURITY_EXACT:
        if seen_counts.get(sens, 0) > 1:
            raise err_cls(f'auth-duplicate-header:{sens}')

    if not raw_signed_hdrs:
        raise err_cls('auth-signed-headers-missing')
    declared: List[str] = []
    seen: set = set()
    for token in raw_signed_hdrs.split(','):
        name = token.strip().lower()
        if not name or any(ch.isspace() for ch in name):
            raise err_cls('auth-signed-headers-invalid')
        if name in seen:
            raise err_cls(f'auth-signed-headers-duplicate:{name}')
        if seen_counts.get(name, 0) > 1 or name.startswith(_SINGLE_VALUE_SECURITY_PREFIXES) and seen_counts.get(name, 0) > 1:
            raise err_cls(f'auth-duplicate-header:{name}')
        seen.add(name)
        declared.append(name)

    for req_extra in extra_signed_headers:
        rn = req_extra.strip().lower()
        if rn not in seen:
            raise err_cls(f'auth-signed-header-missing:{rn}')
    for sens in SENSITIVE_ROUTING_HEADERS:
        if sens in clean and sens not in seen:
            raise err_cls(f'auth-sensitive-header-unsigned:{sens}')

    bound_map: Dict[str, str] = {
        'x-veronica-sig-version': '2',
        'x-veronica-signed-headers': ','.join(sorted(declared)),
    }
    for name in sorted(declared):
        if name not in clean:
            raise err_cls(f'auth-signed-header-missing:{name}')
        bound_map[name] = clean[name]
    return '2', bound_map, clean


def _validate_secret(secret: str) -> bytes:
    if not isinstance(secret, str) or len(secret) < 16:
        raise ValueError('interservice-secret-invalid')
    return secret.encode('utf-8')


def _canonical_sig_input(
    method: str,
    path: str,
    timestamp: str,
    nonce: str,
    body: bytes,
    *,
    extra_headers: Optional[dict] = None,
    sig_version: str = '1',
    v2_bound_headers: Optional[dict] = None,
) -> bytes:
    body_hash = hashlib.sha256(body).hexdigest()
    if sig_version == '2':
        lines = [
            'veronica-hmac-req-v2',
            method.upper(),
            path,
            timestamp,
            nonce,
            body_hash,
        ]
        if v2_bound_headers:
            for k in sorted(v2_bound_headers, key=lambda s: s.lower()):
                lines.append(f'{k.lower()}:{v2_bound_headers[k]}')
        return '\n'.join(lines).encode('utf-8')
    base = f'{method.upper()}\n{path}\n{timestamp}\n{nonce}\n{body_hash}'
    if extra_headers:
        suffix = ''.join(f'\n{k.lower()}:{extra_headers[k]}' for k in sorted(extra_headers, key=lambda s: s.lower()))
        base += suffix
    return base.encode('utf-8')


def sign_interservice_headers(
    secret: str,
    method: str,
    path: str,
    body: bytes,
    *,
    now: Optional[int] = None,
    extra_headers: Optional[dict] = None,
    sig_version: int = 1,
    signed_headers: Optional[tuple] = None,
) -> dict:
    key = _validate_secret(secret)
    ts = str(int(time.time()) if now is None else int(now))
    nonce = secrets.token_hex(16)
    if sig_version == 2:
        hdrs_map = {str(k).strip().lower(): str(v).strip() for k, v in (extra_headers or {}).items()}
        decl = sorted({str(k).strip().lower() for k in (signed_headers or hdrs_map.keys()) if str(k).strip()})
        for name in decl:
            if name not in hdrs_map:
                raise ValueError(f'sign-v2-missing-header:{name}')
        sh_val = ','.join(decl)
        v2_bound = dict({k: hdrs_map[k] for k in decl}, **{
            'x-veronica-sig-version': '2',
            'x-veronica-signed-headers': sh_val,
        })
        sig_in = _canonical_sig_input(
            method,
            path,
            ts,
            nonce,
            body,
            sig_version='2',
            v2_bound_headers=v2_bound,
        )
        mac = hmac.new(key, sig_in, hashlib.sha256).hexdigest()
        result = {
            'X-Veronica-Timestamp': ts,
            'X-Veronica-Nonce': nonce,
            'X-Veronica-Signature': 'sha256:' + mac,
            SIG_VERSION_HEADER: '2',
            SIGNED_HEADERS_HEADER: sh_val,
        }
        if extra_headers:
            for k, v in extra_headers.items():
                result[k] = str(v)
        return result
    if sig_version != 1:
        raise ValueError('auth-invalid-sig-version')
    mac = hmac.new(
        key,
        _canonical_sig_input(method, path, ts, nonce, body, extra_headers=extra_headers),
        hashlib.sha256,
    ).hexdigest()
    result = {
        'X-Veronica-Timestamp': ts,
        'X-Veronica-Nonce': nonce,
        'X-Veronica-Signature': 'sha256:' + mac,
    }
    if extra_headers:
        for k, v in extra_headers.items():
            result[k] = str(v)
    return result


class InterserviceAuthVerifier:
    """Fail-closed HMAC-SHA256 + timestamp-window + nonce replay verifier with dual-secret rotation."""

    def __init__(
        self,
        secret: str,
        *,
        previous_secret: Optional[str] = None,
        nonce_store=None,
        evict_on_full: bool = False,
    ) -> None:
        primary = _validate_secret(secret)
        keys = [primary]
        if previous_secret is not None and previous_secret != '':
            try:
                prev = _validate_secret(previous_secret)
            except ValueError as err:
                raise ValueError('interservice-previous-secret-invalid') from err
            if prev != primary:
                keys.append(prev)
        self._keys = tuple(keys)
        self._nonce_store = nonce_store
        self._evict_on_full = bool(evict_on_full)
        self._lock = threading.Lock()
        self._seen_nonces: Dict[str, int] = {}

    def verify_startup(self) -> None:
        if self._nonce_store is not None and hasattr(self._nonce_store, 'verify_startup'):
            self._nonce_store.verify_startup()

    def close(self) -> None:
        if self._nonce_store is not None:
            self._nonce_store.close()

    def verify(
        self,
        method: str,
        path: str,
        headers,
        body: bytes,
        *,
        extra_signed_headers: tuple = (),
        require_v2: bool = False,
    ) -> None:
        sig_ver, v2_bound, clean_headers = extract_v2_signing_context(
            headers,
            extra_signed_headers=extra_signed_headers,
            require_v2=require_v2,
            err_cls=PermissionError,
        )
        ts_raw = clean_headers.get('x-veronica-timestamp')
        nonce = clean_headers.get('x-veronica-nonce')
        sig = clean_headers.get('x-veronica-signature')
        if not ts_raw or not nonce or not sig:
            raise PermissionError('auth-headers-missing')
        extra_map = None
        if sig_ver == '1' and extra_signed_headers:
            extra_map = {}
            for hdr_name in extra_signed_headers:
                hdr_val = clean_headers.get(hdr_name.lower())
                if not hdr_val:
                    raise PermissionError('auth-headers-missing')
                extra_map[hdr_name] = str(hdr_val)
        try:
            ts = int(ts_raw)
        except (TypeError, ValueError) as err:
            raise PermissionError('auth-timestamp-invalid') from err
        now = int(time.time())
        if abs(now - ts) > MAX_CLOCK_SKEW_SECONDS:
            raise PermissionError('auth-timestamp-expired')
        if not isinstance(nonce, str) or len(nonce) < 16 or len(nonce) > 128:
            raise PermissionError('auth-nonce-invalid')
        sig_input = _canonical_sig_input(
            method,
            path,
            ts_raw,
            nonce,
            body,
            extra_headers=extra_map,
            sig_version=sig_ver,
            v2_bound_headers=v2_bound if sig_ver == '2' else None,
        )
        sig_str = str(sig)
        matched = False
        for key in self._keys:
            expected = 'sha256:' + hmac.new(key, sig_input, hashlib.sha256).hexdigest()
            if hmac.compare_digest(expected, sig_str):
                matched = True
        if not matched:
            raise PermissionError('auth-signature-invalid')
        if self._nonce_store is not None:
            try:
                accepted = self._nonce_store.check_and_record(nonce, ts, ttl_seconds=MAX_CLOCK_SKEW_SECONDS * 2)
            except Exception as exc:
                raise PermissionError('auth-nonce-store-unavailable') from exc
            if not accepted:
                raise PermissionError('auth-nonce-replayed')
            return
        with self._lock:
            cutoff = now - (MAX_CLOCK_SKEW_SECONDS * 2)
            expired = [k for k, v in self._seen_nonces.items() if v < cutoff]
            for k in expired:
                del self._seen_nonces[k]
            if nonce in self._seen_nonces:
                raise PermissionError('auth-nonce-replayed')
            if len(self._seen_nonces) >= MAX_NONCE_CACHE:
                if self._evict_on_full:
                    del self._seen_nonces[next(iter(self._seen_nonces))]
                else:
                    raise PermissionError('auth-nonce-cache-full')
            self._seen_nonces[nonce] = ts


def _decode_ref(data: dict) -> Ref:
    if not isinstance(data, dict):
        raise ValueError('invalid-ref-payload')
    try:
        return Ref(
            owner=data['owner'],
            identity=data['identity'],
            revision=data['revision'],
            digest=data['digest'],
        )
    except (KeyError, TypeError) as err:
        raise ValueError('invalid-ref-payload') from err


def _decode_opt_ref(data) -> Optional[Ref]:
    return None if data is None else _decode_ref(data)


def _decode_data_handling_decision(data: dict) -> dhs.DataHandlingDecision:
    if not isinstance(data, dict):
        raise ValueError('invalid-dh-decision-payload')
    try:
        lin = data['lineage']
        if not isinstance(lin, dict):
            raise ValueError('invalid-dh-decision-payload')
        return dhs.DataHandlingDecision(
            reference=_decode_ref(data['reference']),
            decision_identity=data['decision_identity'],
            subject_ref=_decode_ref(data['subject_ref']),
            classification_tier=data['classification_tier'],
            allowed_purposes=tuple(data['allowed_purposes']),
            redaction_fields=tuple(data['redaction_fields']),
            lineage=dhc.DataLineage(
                _decode_ref(lin['business_application']),
                _decode_ref(lin['client_application']),
                _decode_ref(lin['tenant']),
                _decode_ref(lin['principal']),
            ),
            outcome=data['outcome'],
            valid_from=data['valid_from'],
            expires_at=data['expires_at'],
            revoked=data['revoked'],
            revocation_reason=data['revocation_reason'],
            previous_ref=_decode_opt_ref(data['previous_ref']),
            source_command_ref=_decode_ref(data['source_command_ref']),
        )
    except (KeyError, TypeError) as err:
        raise ValueError('invalid-dh-decision-payload') from err


def _decode_artifact_scan_record(data: dict) -> art.ArtifactScanRecord:
    if not isinstance(data, dict):
        raise ValueError('invalid-scan-record-payload')
    try:
        lin = data['lineage']
        if not isinstance(lin, dict):
            raise ValueError('invalid-scan-record-payload')
        return art.ArtifactScanRecord(
            reference=_decode_ref(data['reference']),
            decision_identity=data['decision_identity'],
            previous=_decode_opt_ref(data['previous']),
            command=_decode_ref(data['command']),
            artifact_revision=_decode_ref(data['artifact_revision']),
            content_digest=data['content_digest'],
            byte_length=data['byte_length'],
            representation=data['representation'],
            closure_digest=data['closure_digest'],
            scan_purpose=data['scan_purpose'],
            policy_revision=_decode_ref(data['policy_revision']),
            rule_set_revision=_decode_ref(data['rule_set_revision']),
            profile_revision=_decode_ref(data['profile_revision']),
            outcome=data['outcome'],
            valid_from=data['valid_from'],
            valid_until=data['valid_until'],
            lineage=acc.AccountingLineage(
                _decode_ref(lin['business_application']),
                _decode_ref(lin['client_application']),
                _decode_ref(lin['tenant']),
                _decode_ref(lin['principal']),
            ),
        )
    except (KeyError, TypeError) as err:
        raise ValueError('invalid-scan-record-payload') from err


def _signed_http_json(
    secret: str,
    method: str,
    base_url: str,
    path: str,
    payload: Optional[dict] = None,
    *,
    timeout: float = 15.0,
) -> tuple:
    body = b'' if payload is None else json.dumps(payload, sort_keys=True).encode('utf-8')
    headers = sign_interservice_headers(secret, method, path, body)
    if payload is not None:
        headers['Content-Type'] = 'application/json'
    req = urlrequest.Request(f'{base_url}{path}', data=(body if method == 'POST' else None), headers=headers, method=method)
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


def _plain_http_json(method: str, url: str, payload: Optional[dict] = None, *, timeout: float = 10.0) -> tuple:
    body = None if payload is None else json.dumps(payload, sort_keys=True).encode('utf-8')
    headers = {'Content-Type': 'application/json'} if body is not None else {}
    req = urlrequest.Request(url, data=body, headers=headers, method=method)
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


class _SharedIdentityFixtures:
    """Deterministic canonical identities shared across independent owner processes."""

    def __init__(self, work_order_identity: str = 'wo-mp-1') -> None:
        self.work_order_identity = work_order_identity
        self.acc_lineage = acc.AccountingLineage(
            ref(acc.LINEAGE_OWNER, 'biz-app-1'),
            ref(acc.LINEAGE_OWNER, 'client-app-1'),
            ref(acc.LINEAGE_OWNER, 'tenant-1'),
            ref(acc.LINEAGE_OWNER, 'principal-1'),
        )
        self.exec_lineage = es.ExecutionLineage(
            self.acc_lineage.business_application,
            self.acc_lineage.client_application,
            self.acc_lineage.tenant,
            self.acc_lineage.principal,
        )
        self.data_lineage = dhc.DataLineage(
            self.acc_lineage.business_application,
            self.acc_lineage.client_application,
            self.acc_lineage.tenant,
            self.acc_lineage.principal,
        )
        self.other_data_lineage = dhc.DataLineage(
            ref(acc.LINEAGE_OWNER, 'biz-app-2'),
            ref(acc.LINEAGE_OWNER, 'client-app-2'),
            ref(acc.LINEAGE_OWNER, 'tenant-2'),
            ref(acc.LINEAGE_OWNER, 'principal-2'),
        )
        self.actor = ref('Operation Actor Authority', 'actor-mp-1')
        self.bp03_issuer = ref(dhc.BP03_AUTH_OWNER, 'bp03-issuer-mp')

        self.adm_scope = ref('BP03 Admission Domain', 'adm-domain-mp')
        self.adm_auth = ref(adm.ADMISSION_OWNER, 'bp03-adm-auth-mp')
        self.proj_auth = ref(adm.COMMERCIAL_PROJECTION_OWNER, 'bp03-proj-mp')
        self.comm_issuer = ref('BusinessApplication Authority', 'ba-comm-mp')

        self.grant_scope = ref('BP03 Grant Domain', 'grant-domain-mp')
        self.grant_auth = ref(gs.GRANT_OWNER, 'bp03-grant-auth-mp')

        self.exec_scope = ref('BP01 Execution Scope', 'exec-scope-mp')
        self.exec_auth = ref(es.BP01_OWNER, 'bp01-exec-auth-mp')
        self.ctrl_auth = ref(es.CONTROL_OWNER, 'bp01-ctrl-auth-mp')
        self.ctx_scope = ref('BP01 Context Scope', 'ctx-scope-mp')
        self.ctx_auth = ref(ctxs.CONTEXT_OWNER, 'bp01-ctx-auth-mp')

        self.cred_scope = ref('BP03 Credential Scope', 'cred-scope-mp')
        self.cred_auth = ref(creds.CREDENTIAL_OWNER, 'bp03-cred-auth-mp')
        self.handling_scope = ref('BP03R2 Handling Scope', 'handling-scope-mp')
        self.handling_auth = ref(dhc.HANDLING_OWNER, 'bp03r2-handling-auth-mp')

        self.art_scope = ref('Artifact Governance Scope', 'art-scope-mp')
        self.scan_auth = ref(art.SCAN_OWNER, 'bp03r3-scan-auth-mp')
        self.elig_auth = ref(art.ELIGIBILITY_OWNER, 'bp02-elig-auth-mp')
        self.art_dh_auth = ref(art.BP03R2_OWNER, 'bp03r2-art-dh-auth-mp')
        self.art_rev = ref('BP02 Artifact Authority', 'art-rev-mp-1')
        self.scan_pol_rev = ref('BP03R3 Policy Authority', 'scan-pol-v1')
        self.scan_rule_rev = ref('BP03R3 Policy Authority', 'scan-rules-v1')
        self.scan_prof_rev = ref('BP03R3 Policy Authority', 'scan-prof-v1')

        self.acct_scope = ref('Accounting Scope Authority', 'scope-acct-mp')
        self.usage_auth = ref(acc.USAGE_OWNER, 'bp03-usage-auth-mp')
        self.budget_auth = ref(acc.BUDGET_OWNER, 'bp03-budget-auth-mp')
        self.settlement_auth = ref(acc.SETTLEMENT_OWNER, 'bp03-settlement-auth-mp')
        self.bp04_exec = ref(acc.BP04_EXECUTOR_OWNER, 'bp04-executor-mp')
        self.dim_unit = acc.DimensionUnit(
            ref('Dimension Registry', 'dim-compute-units'),
            ref('Unit Registry', 'unit-millicpu-sec'),
            ref('Normalization Registry', 'norm-rule-v1'),
        )
        self.budget_account = ref(acc.BUDGET_OWNER, 'budget-account-mp')
        self.budget_policy_rev = ref(acc.BUDGET_OWNER, 'budget-policy-v1')
        self.settlement_scope_rev = ref(acc.SETTLEMENT_OWNER, 'settlement-scope-v1')

        self.cap_scope = ref('BP04 Capacity Scope', 'cap-scope-mp')
        self.cap_auth = ref(caps.CAPACITY_OWNER, 'bp04-cap-auth-mp')
        self.disp_scope = ref('BP04 Dispatch Scope', 'disp-scope-mp')
        self.disp_auth = ref(disps.DISPATCH_OWNER, 'bp04-disp-auth-mp')
        self.conv_scope = ref('BP04 Convergence Scope', 'conv-scope-mp')
        self.conv_auth = ref(convs.CONVERGENCE_OWNER, 'bp04-conv-auth-mp')
        self.handoff_scope = ref('BP04 Handoff Scope', 'handoff-scope-mp')
        self.handoff_auth = ref(ops.HANDOFF_OWNER, 'bp04-handoff-auth-mp')
        self.cleanup_scope = ref('Workspace Scope Authority', 'ws-cleanup-scope-mp')
        self.cleanup_lc_auth = ref(cln.LIFECYCLE_OWNER, 'bp04-cleanup-lc-auth-mp')
        self.cleanup_dp_auth = ref(cln.DISPATCH_OWNER, 'bp04-cleanup-dp-auth-mp')
        self.cleanup_route = cln.CleanupRoute(
            ref('BP02 Capability Registry', 'cap-cleanup-v1'),
            ref('BP02 Provider Registry', 'prov-binding-v1'),
            ref('BP02 Provider Registry', 'prov-config-v1'),
            ref('Protected Endpoint Registry', 'endpoint-sandbox-1'),
        )
        self.former_holder = ref('BP04 Holder Binding', 'holder-binding-old')
        self.cleanup_actor = ref('Cleanup Actor Registry', 'cleanup-actor-mp')


class OwnerRoleService:
    """Process-isolated service mounting ONLY its own owner's SQLite stores."""

    def __init__(self, role: str, data_dir: Optional[Path], *, peers: Optional[dict] = None, secret: str = '') -> None:
        if role not in ALLOWED_ROLES:
            raise ValueError(f'invalid-role:{role}')
        self.role = role
        self._lock = threading.RLock()
        self.ids = _SharedIdentityFixtures()
        self.trust = LocalHmacTrustRuntime() if role != 'gateway' else None
        self.peers = dict(peers or {})
        self.secret = secret
        self.role_dir: Optional[Path] = None

        if role != 'gateway':
            if data_dir is None:
                raise ValueError('role-data-dir-required')
            self.role_dir = (Path(data_dir).resolve() / role)
            self.role_dir.mkdir(parents=True, exist_ok=True)
            self._init_role_stores()

    def _init_role_stores(self) -> None:
        d = self.role_dir
        assert d is not None
        if self.role == 'bp03':
            self.adm_store = adm.WorkOrderAdmissionStore(
                d / 'bp03_admission.sqlite',
                scope=self.ids.adm_scope, authority=self.ids.adm_auth, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_admission.sqlite').exists(),
            )
            self.grant_store = gs.TwoTierGrantStore(
                d / 'bp03_grants.sqlite',
                scope=self.ids.grant_scope, authority=self.ids.grant_auth,
                work_order_identity=self.ids.work_order_identity, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_grants.sqlite').exists(),
            )
            self.cred_store = creds.CredentialGrantStore(
                d / 'bp03_credential.sqlite',
                scope=self.ids.cred_scope, authority=self.ids.cred_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp03_credential.sqlite').exists(),
            )
            self.handling_store = dhs.DataHandlingStore(
                d / 'bp03r2_handling.sqlite',
                scope=self.ids.handling_scope, authority=self.ids.handling_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp03r2_handling.sqlite').exists(),
            )
            self.scan_store = art.ArtifactScanStore(
                d / 'bp03r3_artifact_scan.sqlite',
                scope=self.ids.art_scope, authority=self.ids.scan_auth, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03r3_artifact_scan.sqlite').exists(),
            )
            self.usage_store = usg.UsageLedgerStore(
                d / 'bp03_technical_usage.sqlite',
                scope=self.ids.acct_scope, authority=self.ids.usage_auth,
                bp04_executor=self.ids.bp04_exec, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_technical_usage.sqlite').exists(),
            )
            self.budget_store = bdg.BudgetLedgerStore(
                d / 'bp03_budget_ledger.sqlite',
                scope=self.ids.acct_scope, authority=self.ids.budget_auth,
                bp04_executor=self.ids.bp04_exec, account=self.ids.budget_account,
                policy_revision=self.ids.budget_policy_rev, dimension_unit=self.ids.dim_unit,
                limit_amount=100, lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_budget_ledger.sqlite').exists(),
            )
            self.settlement_store = bdg.SettlementStore(
                d / 'bp03_settlement.sqlite',
                scope=self.ids.acct_scope, authority=self.ids.settlement_auth,
                bp04_executor=self.ids.bp04_exec, scope_revision=self.ids.settlement_scope_rev,
                lineage=self.ids.acc_lineage,
                create=not (d / 'bp03_settlement.sqlite').exists(),
            )
        elif self.role == 'bp01':
            self.exec_store = es.ExecutionLifecycleStore(
                d / 'bp01_execution.sqlite',
                scope=self.ids.exec_scope, authority=self.ids.exec_auth, control_authority=self.ids.ctrl_auth,
                lineage=self.ids.exec_lineage,
                create=not (d / 'bp01_execution.sqlite').exists(),
            )
            self.ctx_store = ctxs.ContextHistoryStore(
                d / 'bp01_context.sqlite',
                scope=self.ids.ctx_scope, authority=self.ids.ctx_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp01_context.sqlite').exists(),
            )
        elif self.role == 'bp02':
            self.elig_store = art.ArtifactEligibilityStore(
                d / 'bp02_artifact_eligibility.sqlite',
                scope=self.ids.art_scope, authority=self.ids.elig_auth,
                scan_authority=self.ids.scan_auth, data_handling_authority=self.ids.art_dh_auth,
                lineage=self.ids.acc_lineage,
                create=not (d / 'bp02_artifact_eligibility.sqlite').exists(),
            )
        elif self.role == 'bp04':
            self.cap_store = caps.CapacityReservationStore(
                d / 'bp04_capacity.sqlite',
                scope=self.ids.cap_scope, authority=self.ids.cap_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp04_capacity.sqlite').exists(),
            )
            self.disp_store = disps.DispatchKnowledgeStore(
                d / 'bp04_dispatch.sqlite',
                scope=self.ids.disp_scope, authority=self.ids.disp_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp04_dispatch.sqlite').exists(),
            )
            self.conv_store = convs.ProviderConvergenceStore(
                d / 'bp04_convergence.sqlite',
                scope=self.ids.conv_scope, authority=self.ids.conv_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp04_convergence.sqlite').exists(),
            )
            self.handoff_store = ops.ResourceHandoffStore(
                d / 'bp04_handoff.sqlite',
                scope=self.ids.handoff_scope, authority=self.ids.handoff_auth, lineage=self.ids.data_lineage,
                create=not (d / 'bp04_handoff.sqlite').exists(),
            )
            self.cleanup_lc_store = cln.ResourceLifecycleCleanupStore(
                d / 'bp04_resource_cleanup.sqlite',
                scope=self.ids.cleanup_scope, authority=self.ids.cleanup_lc_auth,
                resource_key='rkey-ws-mp-1', lineage=self.ids.acc_lineage,
                create=not (d / 'bp04_resource_cleanup.sqlite').exists(),
            )
            self.cleanup_dp_store = cln.CleanupDispatchStore(
                d / 'bp04_cleanup_dispatch.sqlite',
                scope=self.ids.cleanup_scope, authority=self.ids.cleanup_dp_auth,
                lineage=self.ids.acc_lineage,
                create=not (d / 'bp04_cleanup_dispatch.sqlite').exists(),
            )

    def close(self) -> None:
        with self._lock:
            if self.trust is not None:
                self.trust.close()

    def _b13_auth(self, store, cmd, purpose: str, now: int, lineage=None, *, fmt: str = None, auth_class: str = None):
        lin = self.ids.data_lineage if lineage is None else lineage
        record_fmt = store.FORMAT if fmt is None else fmt
        record_auth_class = store.AUTH_CLASS if auth_class is None else auth_class
        auth = dhc.seal_record(
            dhc.ActionAuthorization(
                ref(dhc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
                self.ids.bp03_issuer, cmd.reference, lin, now, now + 50, 'allowed',
            ),
            record_fmt,
        )
        frame = self.trust.make_frame(
            policy_ref=store._authority, scope=store._scope, execution=cmd.reference,
            artifact=auth.reference, artifact_class=record_auth_class,
            issuer=self.ids.bp03_issuer, purpose=purpose,
            reader=store._authority, lineage_principal=lin.principal, now=now,
        )
        return auth, frame

    def _acct_app_args(self, decision, *, format_tag: str, authority, artifact_class: str, purpose: str, now: int) -> dict:
        app = seal_with(
            acc.ApplicationAuthorization(
                ref(acc.BP04_EXECUTOR_OWNER, 'app-' + decision.request),
                self.ids.bp04_exec, decision.reference, self.ids.acc_lineage, now, now + 50, 'allowed',
            ),
            lambda r: acc.content_digest(r, format_tag),
        )
        app_frame = self.trust.make_frame(
            policy_ref=authority, scope=self.ids.acct_scope, execution=decision.reference,
            artifact=app.reference, artifact_class=artifact_class,
            issuer=app.executor, purpose=purpose, reader=authority,
            lineage_principal=self.ids.acc_lineage.principal, now=now,
        )
        return dict(
            selected=decision, observed=decision, application=app, app_frame=app_frame,
            lineage_ref=self.ids.acc_lineage.principal, now=now, verify=self.trust.verify,
        )

    def _cleanup_auth_args(self, cmd, *, format_tag: str, authority, artifact_class: str, stage: str, purpose: str, now: int) -> dict:
        auth = seal_with(
            cln.CleanupAuthorization(
                ref(cln.BP03_AUTH_OWNER, 'cauth-' + cmd.request),
                self.ids.bp03_issuer, stage, cmd.reference, self.ids.acc_lineage, now, now + 50, 'allowed',
            ),
            lambda r: acc.content_digest(r, format_tag),
        )
        auth_frame = self.trust.make_frame(
            policy_ref=authority, scope=self.ids.cleanup_scope, execution=cmd.reference,
            artifact=auth.reference, artifact_class=artifact_class,
            issuer=auth.issuer, purpose=purpose, reader=authority,
            lineage_principal=self.ids.acc_lineage.principal, now=now,
        )
        return dict(
            selected=cmd, observed=cmd, authorization=auth, auth_frame=auth_frame,
            lineage_ref=self.ids.acc_lineage.principal, now=now, verify=self.trust.verify,
        )

    def health(self) -> dict:
        count = 0 if self.role_dir is None else len(list(self.role_dir.glob('*.sqlite')))
        return {
            'status': 'ok',
            'role': self.role,
            'sqlite_store_count': count,
        }

    def bp03_admit_and_grant(self, now: int = 20) -> dict:
        with self._lock, self.trust.frame_scope():
            comm_bounds = gs.GrantBounds(('cap-a', 'cap-b'), ('op-read', 'op-write'), ('tgt-1',), 10, 10, 200)
            req_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 8, 15, 180)
            intent = seal_with(adm.CommercialIntentSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'intent-mp'), self.ids.proj_auth, self.ids.comm_issuer,
                self.ids.acc_lineage, 'work-order-exec', comm_bounds, 20, 150,
            ), adm.admission_digest)
            grant_snap = seal_with(gs.CommercialGrantSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'gsnap-mp'), self.ids.proj_auth, self.ids.comm_issuer,
                self.ids.acc_lineage, comm_bounds, 'active', 20, 150,
            ), gs.grant_digest)
            grant_status = seal_with(adm.CommercialGrantStatusSnapshot(
                ref(adm.COMMERCIAL_PROJECTION_OWNER, 'gstat-mp'), self.ids.proj_auth, self.ids.comm_issuer,
                grant_snap.reference, self.ids.acc_lineage, 'active', 20, 150,
            ), adm.admission_digest)
            policy = seal_with(adm.AdmissionPolicyRecord(
                ref(adm.ADMISSION_OWNER, 'pol-mp'), self.ids.adm_auth, self.ids.adm_scope,
                self.ids.acc_lineage, comm_bounds, 'allow', 10, 190,
            ), adm.admission_digest)
            adm_req = seal_with(adm.WorkOrderAdmissionRequest(
                ref(adm.ADMISSION_OWNER, 'cmd-adm-mp'), self.ids.adm_scope, self.ids.adm_auth, self.ids.acc_lineage,
                self.ids.actor, self.ids.work_order_identity, 'adm-dec-mp', intent.reference, grant_snap.reference,
                grant_status.reference, policy.reference, 'work-order-exec', req_bounds,
                'req-adm-mp', None, now,
            ), adm.admission_digest)
            adm_eval_auth = seal_with(adm.AdmissionEvaluationAuthorization(
                ref(adm.ADMISSION_OWNER, 'auth-adm-mp'), self.ids.adm_auth, adm_req.reference,
                self.ids.acc_lineage, now, now + 50, 'allowed',
            ), adm.admission_digest)
            adm_common = dict(
                policy_ref=self.ids.adm_scope, scope=adm_req.reference, execution=self.ids.adm_auth,
                purpose=adm.EVALUATE_PURPOSE, reader=self.ids.adm_auth,
                lineage_principal=self.ids.acc_lineage.principal, now=now,
            )
            adm_rec = self.adm_store.evaluate_admission(
                selected=adm_req, observed=adm_req,
                authorization=adm_eval_auth,
                authorization_frame=self.trust.make_frame(
                    artifact=adm_eval_auth.reference, artifact_class='AdmissionEvaluationAuthorization',
                    issuer=self.ids.adm_auth, **adm_common,
                ),
                intent_snapshot=intent,
                intent_frame=self.trust.make_frame(
                    artifact=intent.reference, artifact_class='CommercialIntentSnapshot',
                    issuer=self.ids.proj_auth, **adm_common,
                ),
                grant_snapshot=grant_snap,
                grant_frame=self.trust.make_frame(
                    artifact=grant_snap.reference, artifact_class='CommercialGrantSnapshot',
                    issuer=self.ids.proj_auth, **adm_common,
                ),
                grant_status=grant_status,
                grant_status_frame=self.trust.make_frame(
                    artifact=grant_status.reference, artifact_class='CommercialGrantStatusSnapshot',
                    issuer=self.ids.proj_auth, **adm_common,
                ),
                policy=policy,
                policy_frame=self.trust.make_frame(
                    artifact=policy.reference, artifact_class='AdmissionPolicyRecord',
                    issuer=self.ids.adm_auth, **adm_common,
                ),
                now=now, verify=self.trust.verify,
            )
            wo_gcmd = seal_with(gs.IssueWorkOrderGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-wog-mp'), self.ids.grant_scope, self.ids.grant_auth, self.ids.acc_lineage,
                self.ids.work_order_identity, 'wo-grant-mp', grant_snap.reference, self.ids.actor,
                ref('BP03 Proposal', 'prop-wo-mp'), req_bounds, 'wo-grant', 'req-wog-mp', now,
            ), gs.grant_digest)
            wo_gov = seal_with(gs.GrantGovernanceAuthorization(
                ref(gs.GRANT_OWNER, 'gov-wog-mp'), self.ids.grant_auth, wo_gcmd.reference,
                self.ids.acc_lineage, now, now + 50, 'allowed',
            ), gs.grant_digest)
            wo_grec = self.grant_store.issue_work_order_grant(
                selected=wo_gcmd, observed=wo_gcmd, commercial_snapshot=grant_snap, authorization=wo_gov,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.ids.grant_auth, scope=self.ids.grant_scope, execution=wo_gcmd.reference,
                    artifact=wo_gov.reference, artifact_class='grant-authorization',
                    issuer=self.ids.grant_auth, purpose=gs.ISSUE_WO_PURPOSE, reader=self.ids.grant_auth,
                    lineage_principal=self.ids.acc_lineage.principal, now=now,
                ),
                lineage_ref=self.ids.acc_lineage.principal, now=now, verify=self.trust.verify,
            )
            root_bounds = gs.GrantBounds(('cap-a',), ('op-read',), ('tgt-1',), 4, 18, 160)
            root_gcmd = seal_with(gs.IssueRunGrantCommand(
                ref(gs.GRANT_OWNER, 'cmd-rg-mp'), self.ids.grant_scope, self.ids.grant_auth, self.ids.acc_lineage,
                self.ids.work_order_identity, 'run-root-1', 'root', None, 'root-grant-mp',
                grant_snap.reference, wo_grec.grant.reference, None, self.ids.actor,
                ref('BP03 Proposal', 'prop-root-mp'), root_bounds, 'root-grant', 'req-rg-mp', now,
            ), gs.grant_digest)
            root_gov = seal_with(gs.GrantGovernanceAuthorization(
                ref(gs.GRANT_OWNER, 'gov-rg-mp'), self.ids.grant_auth, root_gcmd.reference,
                self.ids.acc_lineage, now, now + 50, 'allowed',
            ), gs.grant_digest)
            root_grec = self.grant_store.issue_run_grant(
                selected=root_gcmd, observed=root_gcmd, commercial_snapshot=grant_snap, authorization=root_gov,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.ids.grant_auth, scope=self.ids.grant_scope, execution=root_gcmd.reference,
                    artifact=root_gov.reference, artifact_class='grant-authorization',
                    issuer=self.ids.grant_auth, purpose=gs.ISSUE_RUN_PURPOSE, reader=self.ids.grant_auth,
                    lineage_principal=self.ids.acc_lineage.principal, now=now,
                ),
                lineage_ref=self.ids.acc_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'role': 'bp03',
                'admission_ref': asdict(adm_rec.decision.reference),
                'wo_grant_ref': asdict(wo_grec.grant.reference),
                'root_grant_ref': asdict(root_grec.grant.reference),
                'historical': bool(adm_rec.historical and wo_grec.historical and root_grec.historical),
            }

    def bp03_issue_credential(self, *, now: int = 25, cross_tenant: bool = False) -> dict:
        with self._lock, self.trust.frame_scope():
            lin = self.ids.other_data_lineage if cross_tenant else self.ids.data_lineage
            cred_cmd = creds.IssueCredentialGrantCommand(
                reference=ref('Caller', 'cmd-mp-cred-1'),
                request='req-mp-cred-1',
                scope=self.ids.cred_scope,
                authority=self.ids.cred_auth,
                lineage=lin,
                grant_identity='cgrant-mp-1',
                credential_ref=ref('Credential Vault Owner', 'vault-cred-1'),
                work_order_ref=ref(es.BP01_OWNER, self.ids.work_order_identity),
                agent_run_ref=ref(es.BP01_OWNER, 'run-root-1'),
                provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-mp-1'),
                purpose='provider-call',
                action='invoke',
                protocol='https-mtls',
                direction='outbound',
                one_use=True,
                remaining_uses=1,
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            ca, cf = self._b13_auth(self.cred_store, cred_cmd, 'bp03-credential-grant-issue', now, lineage=lin)
            rcpt = self.cred_store.issue_grant(
                selected=cred_cmd, observed=cred_cmd, authorization=ca, auth_frame=cf,
                lineage_ref=lin.principal, now=now, verify=self.trust.verify,
            )
            return {'role': 'bp03', 'credential_state': rcpt.entity.state, 'historical': rcpt.historical}

    def bp03_issue_data_handling(self, *, now: int = 30) -> dict:
        with self._lock, self.trust.frame_scope():
            subj = ref('Subject Owner', 'context-doc-1')
            dh_cmd = dhc.seal_record(
                dhs.IssueHandlingDecisionCommand(
                    reference=ref(dhs.HANDLING_OWNER, 'cmd-mp-dh-1'),
                    request='req-mp-dh-1',
                    scope=self.ids.handling_scope,
                    authority=self.ids.handling_auth,
                    lineage=self.ids.data_lineage,
                    decision_identity='dh-mp-1',
                    subject_ref=subj,
                    classification_tier='internal',
                    allowed_purposes=('context-read',),
                    redaction_fields=('secret-note',),
                    outcome='permitted',
                    valid_from=10,
                    expires_at=500,
                    issued_at=now,
                ),
                dhs.HANDLING_FORMAT,
            )
            dha, dhf = self._b13_auth(
                self.handling_store, dh_cmd, dhs.HANDLING_ISSUE_PURPOSE, now,
                fmt=dhs.HANDLING_FORMAT, auth_class='data-handling-authorization',
            )
            dh_rcpt = self.handling_store.issue_decision(
                selected=dh_cmd, observed=dh_cmd, authorization=dha, auth_frame=dhf,
                lineage_ref=self.ids.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'role': 'bp03',
                'handling_decision': asdict(dh_rcpt.decision),
                'outcome': dh_rcpt.decision.outcome,
                'historical': dh_rcpt.historical,
            }

    def bp03_scan_and_accounting(self, *, now: int = 32) -> dict:
        with self._lock, self.trust.frame_scope():
            scan_cmd = seal_with(art.ArtifactScanCommand(
                ref(art.SCAN_OWNER, 'cmd-mp-scan-1'), self.ids.art_scope, self.ids.scan_auth, self.ids.acc_lineage,
                'scan-mp-1', self.ids.art_rev, 'dg-bytes-mp-1', 1024, 'application-pdf', 'cls-mp-1',
                'deliver-artifact', self.ids.scan_pol_rev, self.ids.scan_rule_rev, self.ids.scan_prof_rev,
                ref('Scanner Attestation', 'att-mp-1'), ref('BP03R3 ContentSafety', 'cs-mp-1'),
                ref('BP03R3 InterpretationSafety', 'is-mp-1'), ref(art.BP03R2_OWNER, 'pred-mp-1'),
                True, False, False, False, 'passed', 10, 500, None, 'scan-clean', 'req-mp-scan-1', now,
            ), art.scan_digest)
            scan_auth = seal_with(
                art.ActionAuthorization(
                    ref(art.BP03_AUTH_OWNER, 'sauth-mp-scan-1'), self.ids.bp03_issuer,
                    scan_cmd.reference, self.ids.acc_lineage, now, now + 50, 'allowed',
                ),
                lambda r: acc.content_digest(r, art.SCAN_FORMAT),
            )
            scan_rcpt = self.scan_store.record_scan_decision(
                selected=scan_cmd, observed=scan_cmd, authorization=scan_auth,
                auth_frame=self.trust.make_frame(
                    policy_ref=self.ids.scan_auth, scope=self.ids.art_scope, execution=scan_cmd.reference,
                    artifact=scan_auth.reference, artifact_class='scan-authorization',
                    issuer=scan_auth.issuer, purpose=art.SCAN_RECORD_PURPOSE, reader=self.ids.scan_auth,
                    lineage_principal=self.ids.acc_lineage.principal, now=now,
                ),
                lineage_ref=self.ids.acc_lineage.principal, now=now, verify=self.trust.verify,
            )

            op_dec = seal_with(usg.PlatformTechnicalOperation(
                ref(acc.USAGE_OWNER, 'op-mp-1'), self.ids.acct_scope, self.ids.usage_auth, self.ids.acc_lineage,
                ref(es.BP01_OWNER, self.ids.work_order_identity), ref(es.BP01_OWNER, 'run-root-1'),
                ref(dhc.BP03_AUTH_OWNER, 'op-auth-mp-1'), ref('Capability Registry', 'cap-prof-1'),
                'op-1', 'req-mp-uop-1', now,
            ), usg.usage_digest)
            self.usage_store.register_operation(**self._acct_app_args(
                op_dec, format_tag=usg.USAGE_FORMAT, authority=self.ids.usage_auth,
                artifact_class='usage-application', purpose=usg.REGISTER_OP_PURPOSE, now=now,
            ))
            obs_dec = seal_with(usg.TechnicalUsageSourceObservation(
                ref(acc.USAGE_OWNER, 'uobs-mp-1'), self.ids.acct_scope, self.ids.usage_auth, self.ids.acc_lineage,
                'op-1', 'src-runtime-1', 'runtime-meter', ref('Runtime Collector', 'col-r'),
                ref('Evidence Store', 'raw-u-1'), self.ids.dim_unit, 40, 'req-mp-uobs-1', now + 1,
            ), usg.usage_digest)
            self.usage_store.register_observation(**self._acct_app_args(
                obs_dec, format_tag=usg.USAGE_FORMAT, authority=self.ids.usage_auth,
                artifact_class='usage-application', purpose=usg.REGISTER_OBS_PURPOSE, now=now + 1,
            ))
            rec_dec = seal_with(usg.TechnicalUsageRecognitionDecision(
                ref(acc.USAGE_OWNER, 'urec-mp-1'), self.ids.acct_scope, self.ids.usage_auth, self.ids.acc_lineage,
                'op-1', ('src-runtime-1',), 'occ-mp-1', 'entry-mp-1',
                self.ids.dim_unit, 40, 'allowed', False, None, 'reconciled-usage', 'req-mp-urec-1', now + 2,
            ), usg.usage_digest)
            u_rcpt = self.usage_store.apply_recognition(**self._acct_app_args(
                rec_dec, format_tag=usg.USAGE_FORMAT, authority=self.ids.usage_auth,
                artifact_class='usage-application', purpose=usg.RECOGNIZE_PURPOSE, now=now + 2,
            ))

            b_auth = seal_with(bdg.BudgetAuthorizationDecision(
                ref(acc.BUDGET_OWNER, 'bauth-mp-1'), self.ids.acct_scope, self.ids.budget_auth, self.ids.acc_lineage,
                self.ids.budget_account, self.ids.budget_policy_rev, ref(dhc.BP03_AUTH_OWNER, 'op-auth-mp-1'),
                self.ids.dim_unit, 'bauth-1', 60, 'authorized', None, 'budget-ok', 'req-mp-bauth-1', now,
            ), bdg.budget_digest)
            self.budget_store.record_authorization(**self._acct_app_args(
                b_auth, format_tag=bdg.BUDGET_FORMAT, authority=self.ids.budget_auth,
                artifact_class='budget-application', purpose=bdg.BUDGET_AUTH_PURPOSE, now=now,
            ))
            b_res = seal_with(bdg.BudgetTransitionDecision(
                ref(acc.BUDGET_OWNER, 'bres-mp-1'), self.ids.acct_scope, self.ids.budget_auth, self.ids.acc_lineage,
                self.ids.budget_account, self.ids.dim_unit, 'reserve', 'res-mp-1', 'bauth-1',
                None, None, None, 60, 'not_dispatched', None, 'allowed', 'reserve-mp', 'req-mp-bres-1', now + 1,
            ), bdg.budget_digest)
            r_res = self.budget_store.apply_transition(**self._acct_app_args(
                b_res, format_tag=bdg.BUDGET_FORMAT, authority=self.ids.budget_auth,
                artifact_class='budget-application', purpose=bdg.BUDGET_TRANSITION_PURPOSE, now=now + 1,
            ))
            b_cons = seal_with(bdg.BudgetTransitionDecision(
                ref(acc.BUDGET_OWNER, 'bcons-mp-1'), self.ids.acct_scope, self.ids.budget_auth, self.ids.acc_lineage,
                self.ids.budget_account, self.ids.dim_unit, 'consume', 'cons-mp-1', None, 'res-mp-1',
                r_res.entry.reference, r_res.watermark, 40, 'known_committed', None, 'allowed',
                'consume-actual', 'req-mp-bcons-1', now + 2,
            ), bdg.budget_digest)
            r_cons = self.budget_store.apply_transition(**self._acct_app_args(
                b_cons, format_tag=bdg.BUDGET_FORMAT, authority=self.ids.budget_auth,
                artifact_class='budget-application', purpose=bdg.BUDGET_TRANSITION_PURPOSE, now=now + 2,
            ))
            b_rel = seal_with(bdg.BudgetTransitionDecision(
                ref(acc.BUDGET_OWNER, 'brel-mp-1'), self.ids.acct_scope, self.ids.budget_auth, self.ids.acc_lineage,
                self.ids.budget_account, self.ids.dim_unit, 'release', 'rel-mp-1', None, 'res-mp-1',
                r_cons.entry.reference, r_cons.watermark, 20, 'known_not_committed', 'reconciled',
                'allowed', 'release-unused', 'req-mp-brel-1', now + 3,
            ), bdg.budget_digest)
            r_rel = self.budget_store.apply_transition(**self._acct_app_args(
                b_rel, format_tag=bdg.BUDGET_FORMAT, authority=self.ids.budget_auth,
                artifact_class='budget-application', purpose=bdg.BUDGET_TRANSITION_PURPOSE, now=now + 3,
            ))

            cl_dec = seal_with(bdg.SettlementClosureDecision(
                ref(acc.SETTLEMENT_OWNER, 'close-mp-1'), self.ids.acct_scope, self.ids.settlement_auth, self.ids.acc_lineage,
                self.ids.settlement_scope_rev, None, u_rcpt.watermark, r_rel.watermark,
                ref(es.BP01_OWNER, 'op-cut-mp-1'), ref(acc.USAGE_OWNER, 'src-cut-mp-1'),
                ref(acc.BP04_EXECUTOR_OWNER, 'rec-cut-mp-1'),
                False, False, False, False, False, 0, False, False, 'closed', 'all-clear', 'req-mp-close-1', now + 4,
            ), bdg.settlement_digest)
            s_rcpt = self.settlement_store.apply_closure(**self._acct_app_args(
                cl_dec, format_tag=bdg.SETTLEMENT_FORMAT, authority=self.ids.settlement_auth,
                artifact_class='settlement-application', purpose=bdg.CLOSURE_PURPOSE, now=now + 4,
            ))
            return {
                'role': 'bp03',
                'scan_record': asdict(scan_rcpt.record),
                'scan_outcome': scan_rcpt.record.outcome,
                'usage_quantity': u_rcpt.entry.quantity,
                'budget_consumed': r_rel.consumed_total,
                'settlement_phase': s_rcpt.state.phase,
                'historical': s_rcpt.historical,
            }

    def bp02_evaluate(self, scan_record: Optional[art.ArtifactScanRecord] = None, *, now: int = 33) -> dict:
        with self._lock:
            if scan_record is None:
                return {
                    'role': 'bp02',
                    'store_count': len(list(self.role_dir.glob('*.sqlite'))),
                    'eligibility_ready': True,
                }
            with self.trust.frame_scope():
                dh_rec = seal_with(art.DataHandlingDecisionRecord(
                    ref(art.BP03R2_OWNER, 'dh-mp-elig-1'), self.ids.art_dh_auth, self.ids.art_rev,
                    'deliver-artifact', scan_record.reference, self.ids.acc_lineage, 'allowed', 10, 500,
                ), art.eligibility_digest)
                elig_cmd = seal_with(art.EvaluateArtifactEligibilityCommand(
                    ref(art.ELIGIBILITY_OWNER, 'cmd-mp-elig-1'), self.ids.art_scope, self.ids.elig_auth, self.ids.acc_lineage,
                    'elig-mp-1', self.ids.art_rev, 'dg-bytes-mp-1', 1024, 'application-pdf', 'cls-mp-1',
                    'deliver-artifact', self.ids.scan_pol_rev, self.ids.scan_rule_rev, self.ids.scan_prof_rev,
                    scan_record.reference, dh_rec.reference, 'eligible', None, 'elig-clean', 'req-mp-elig-1', now,
                ), art.eligibility_digest)
                elig_auth = seal_with(
                    art.ActionAuthorization(
                        ref(art.BP03_AUTH_OWNER, 'eauth-mp-elig-1'), self.ids.bp03_issuer,
                        elig_cmd.reference, self.ids.acc_lineage, now, now + 50, 'authorized',
                    ),
                    lambda r: acc.content_digest(r, art.ELIGIBILITY_FORMAT),
                )
                elig_rcpt = self.elig_store.evaluate_eligibility(
                    selected=elig_cmd, observed=elig_cmd,
                    scan_record=scan_record,
                    scan_frame=self.trust.make_frame(
                        policy_ref=self.ids.elig_auth, scope=self.ids.art_scope, execution=elig_cmd.reference,
                        artifact=scan_record.reference, artifact_class='artifact-scan-decision',
                        issuer=self.ids.scan_auth, purpose=art.ELIGIBILITY_EVAL_PURPOSE, reader=self.ids.elig_auth,
                        lineage_principal=self.ids.acc_lineage.principal, now=now,
                    ),
                    data_handling_record=dh_rec,
                    data_handling_frame=self.trust.make_frame(
                        policy_ref=self.ids.elig_auth, scope=self.ids.art_scope, execution=elig_cmd.reference,
                        artifact=dh_rec.reference, artifact_class='data-handling-decision',
                        issuer=self.ids.art_dh_auth, purpose=art.ELIGIBILITY_EVAL_PURPOSE, reader=self.ids.elig_auth,
                        lineage_principal=self.ids.acc_lineage.principal, now=now,
                    ),
                    authorization=elig_auth,
                    auth_frame=self.trust.make_frame(
                        policy_ref=self.ids.elig_auth, scope=self.ids.art_scope, execution=elig_cmd.reference,
                        artifact=elig_auth.reference, artifact_class='eligibility-authorization',
                        issuer=elig_auth.issuer, purpose=art.ELIGIBILITY_EVAL_PURPOSE, reader=self.ids.elig_auth,
                        lineage_principal=self.ids.acc_lineage.principal, now=now,
                    ),
                    lineage_ref=self.ids.acc_lineage.principal, now=now, verify=self.trust.verify,
                )
                return {
                    'role': 'bp02',
                    'eligibility_outcome': elig_rcpt.record.outcome,
                    'historical': elig_rcpt.historical,
                }

    def bp01_create_work_order(self, admission_ref: Ref, wo_grant_ref: Ref, root_grant_ref: Ref, now: int = 20) -> dict:
        with self._lock, self.trust.frame_scope():
            adm_dec = seal_with(es.AdmissionDecision(
                ref(es.BP01_OWNER, f'bp01-{admission_ref.identity}'), self.ids.exec_auth, self.ids.exec_scope,
                self.ids.exec_lineage, wo_grant_ref, root_grant_ref, 'admitted', now, now + 130,
            ), es.content_digest)
            cmd = seal_with(es.CreateWorkOrderCommand(
                ref(es.BP01_OWNER, 'cmd-wo-mp'), self.ids.exec_scope, self.ids.exec_auth, self.ids.exec_lineage,
                adm_dec.reference, wo_grant_ref, root_grant_ref,
                self.ids.work_order_identity, 'run-root-1', 'req-wo-mp', None, now,
            ), es.content_digest)
            authz = seal_with(es.ExecutionAuthorization(
                ref(es.BP03_POLICY_OWNER, 'auth-wo-mp'), self.ids.bp03_issuer,
                cmd.reference, self.ids.exec_lineage, now, now + 50, 'allowed',
            ), es.content_digest)
            rcpt = self.exec_store.create_work_order(
                selected=cmd, observed=cmd, admission=adm_dec, authorization=authz,
                admission_frame=self.trust.make_frame(
                    policy_ref=self.ids.exec_auth, scope=self.ids.exec_scope, execution=cmd.reference,
                    artifact=adm_dec.reference, artifact_class='execution-admission',
                    issuer=self.ids.exec_auth, purpose=es.CREATE_PURPOSE, reader=self.ids.exec_auth,
                    lineage_principal=self.ids.exec_lineage.principal, now=now,
                ),
                auth_frame=self.trust.make_frame(
                    policy_ref=self.ids.exec_auth, scope=self.ids.exec_scope, execution=cmd.reference,
                    artifact=authz.reference, artifact_class='execution-authorization',
                    issuer=self.ids.bp03_issuer, purpose=es.CREATE_PURPOSE,
                    reader=self.ids.exec_auth, lineage_principal=self.ids.exec_lineage.principal, now=now,
                ),
                lineage_ref=self.ids.exec_lineage.principal,
                now=now, verify=self.trust.verify,
            )
            return {
                'role': 'bp01',
                'work_order_identity': rcpt.work_order.identity,
                'phase': rcpt.work_order.phase,
                'historical': rcpt.historical,
            }

    def bp01_issue_context_revision(self, handling_decision: dhs.DataHandlingDecision, *, now: int = 30) -> dict:
        with self._lock, self.trust.frame_scope():
            subj = handling_decision.subject_ref
            cut_cmd = dhc.seal_record(
                ctxs.IssueHistoryCutCommand(
                    reference=ref(ctxs.CONTEXT_OWNER, 'cmd-mp-cut-1'),
                    request='req-mp-cut-1',
                    scope=self.ids.ctx_scope,
                    authority=self.ids.ctx_auth,
                    lineage=self.ids.data_lineage,
                    work_order_identity=self.ids.work_order_identity,
                    cut_identity='hcut-mp-1',
                    source_refs=(subj,),
                    watermark_sequence=1,
                    valid_from=10,
                    expires_at=500,
                    issued_at=now,
                ),
                ctxs.CONTEXT_FORMAT,
            )
            ca, cf = self._b13_auth(
                self.ctx_store, cut_cmd, ctxs.CUT_ISSUE_PURPOSE, now,
                fmt=ctxs.CONTEXT_FORMAT, auth_class='context-authority-authorization',
            )
            cut_rcpt = self.ctx_store.issue_history_cut(
                selected=cut_cmd, observed=cut_cmd, authorization=ca, auth_frame=cf,
                lineage_ref=self.ids.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            rev_cmd = dhc.seal_record(
                ctxs.IssueContextRevisionCommand(
                    reference=ref(ctxs.CONTEXT_OWNER, 'cmd-mp-ctx-1'),
                    request='req-mp-ctx-1',
                    scope=self.ids.ctx_scope,
                    authority=self.ids.ctx_auth,
                    lineage=self.ids.data_lineage,
                    work_order_identity=self.ids.work_order_identity,
                    context_identity='ctx-mp-1',
                    content_ref=subj,
                    handling_ref=handling_decision.reference,
                    purpose='context-read',
                    history_cut_ref=cut_rcpt.entity.reference,
                    expected_previous=None,
                    issued_at=now,
                ),
                ctxs.CONTEXT_FORMAT,
            )
            ra, rf = self._b13_auth(
                self.ctx_store, rev_cmd, ctxs.CONTEXT_ISSUE_PURPOSE, now,
                fmt=ctxs.CONTEXT_FORMAT, auth_class='context-authority-authorization',
            )
            hf = self.trust.make_frame(
                policy_ref=self.ids.ctx_auth, scope=self.ids.ctx_scope, execution=rev_cmd.reference,
                artifact=handling_decision.reference, artifact_class='data-handling-decision-current',
                issuer=self.ids.handling_auth, purpose=ctxs.CONTEXT_ISSUE_PURPOSE,
                reader=self.ids.ctx_auth, lineage_principal=self.ids.data_lineage.principal, now=now,
            )
            rev_rcpt = self.ctx_store.issue_context_revision(
                selected=rev_cmd, observed=rev_cmd,
                handling=handling_decision, handling_authority=self.ids.handling_auth,
                handling_frame=hf, authorization=ra, auth_frame=rf,
                lineage_ref=self.ids.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'role': 'bp01',
                'history_cut_ref': cut_rcpt.entity.reference.identity,
                'context_revision_ref': rev_rcpt.entity.reference.identity,
                'historical': rev_rcpt.historical,
            }

    def bp01_observation(self, now: int = 25) -> dict:
        with self._lock:
            uri = (self.role_dir / 'bp01_execution.sqlite').resolve().as_uri()
            with open_uri_transaction(
                uri, write=False, create=False,
                isolation_reason='b18-read-iso', durability_reason='b18-read-dur',
                set_synchronous=True, read_commit=True,
            ) as db:
                _, _, _, receipts_map, _, _, _ = self.exec_store._history(db)
                receipts = tuple(receipts_map.values())
            if not receipts:
                raise LookupError('bp01-no-execution-history')
            vis = obs.VisibilityPolicy(
                client_application=self.ids.exec_lineage.client_application,
                lineage=self.ids.exec_lineage,
                exposed_fields=(),
            )
            snap = obs.project_execution_observation(
                receipts,
                scope=self.ids.exec_scope,
                authority=self.ids.exec_auth,
                lineage=self.ids.exec_lineage,
                work_order_identity=self.ids.work_order_identity,
                visibility=vis,
                current_head_ref=receipts[-1].reference,
            )
            ack = obs.record_client_ack(
                snap, ack_identity='ack-mp-1', client_application=self.ids.exec_lineage.client_application,
            )
            return {
                'role': 'bp01',
                'work_order_identity': snap.work_order_identity,
                'latest_sequence': snap.latest_sequence,
                'observation_digest': snap.observation_digest,
                'ack_digest': ack.ack_digest,
                'is_current_cut': snap.is_current_cut,
            }

    def bp04_reserve_capacity(self, now: int = 25) -> dict:
        with self._lock, self.trust.frame_scope():
            cmd = caps.AdmitCapacityCommand(
                reference=ref('Caller', 'cmd-cap-mp'),
                request='req-cap-mp',
                scope=self.ids.cap_scope,
                authority=self.ids.cap_auth,
                lineage=self.ids.data_lineage,
                reservation_identity='cap-res-mp-1',
                bucket_id='tenant-1-exec',
                bucket_limit=10,
                requested_units=4,
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            authz = dhc.seal_record(dhc.ActionAuthorization(
                reference=ref(dhc.BP03_AUTH_OWNER, 'auth-cap-mp'),
                issuer=self.ids.bp03_issuer,
                command=cmd.reference,
                lineage=self.ids.data_lineage,
                observed_at=now,
                expires_at=now + 50,
                outcome='allowed',
            ), self.cap_store.FORMAT)
            frame = self.trust.make_frame(
                policy_ref=self.ids.cap_auth, scope=self.ids.cap_scope, execution=cmd.reference,
                artifact=authz.reference, artifact_class=self.cap_store.AUTH_CLASS,
                issuer=self.ids.bp03_issuer, purpose='bp04-capacity-admit',
                reader=self.ids.cap_auth, lineage_principal=self.ids.data_lineage.principal, now=now,
            )
            rcpt = self.cap_store.admit(
                selected=cmd, observed=cmd, authorization=authz, auth_frame=frame,
                lineage_ref=self.ids.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            return {
                'role': 'bp04',
                'reservation_identity': rcpt.entity.reservation_identity,
                'state': rcpt.entity.state,
                'historical': rcpt.historical,
            }

    def bp04_dispatch_and_converge(self, *, now: int = 35) -> dict:
        with self._lock, self.trust.frame_scope():
            beg = disps.BeginDispatchAttemptCommand(
                reference=ref('Caller', 'cmd-mp-disp-1'),
                request='req-mp-disp-1',
                scope=self.ids.disp_scope,
                authority=self.ids.disp_auth,
                lineage=self.ids.data_lineage,
                attempt_identity='disp-att-mp-1',
                attempt_number=1,
                invocation_ref=ref('Dispatch Authority', 'inv-mp-1'),
                oad_ref=ref(dhc.BP03_AUTH_OWNER, 'oad-mp-1'),
                credential_ref=ref(creds.CREDENTIAL_OWNER, 'cgrant-mp-1'),
                lease_ref=ref('BP04 Resource Lifecycle Authority', 'lease-mp-1'),
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            ba, bf = self._b13_auth(self.disp_store, beg, 'bp04-dispatch-begin', now)
            b_rcpt = self.disp_store.begin_attempt(
                selected=beg, observed=beg, authorization=ba, auth_frame=bf,
                lineage_ref=self.ids.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            op = convs.OpenConvergenceCommand(
                reference=ref('Caller', 'cmd-mp-conv-open'),
                request='req-mp-conv-open',
                scope=self.ids.conv_scope,
                authority=self.ids.conv_auth,
                lineage=self.ids.data_lineage,
                convergence_identity='conv-mp-1',
                operation_ref=ref('Operation Authority', 'op-mp-1'),
                attempt_ref=b_rcpt.entity.reference,
                provider_binding_ref=ref('BP02 Provider Lifecycle Authority', 'pb-mp-1'),
                lease_fence_token=1,
                valid_from=10,
                expires_at=500,
                issued_at=now,
            )
            oa, of = self._b13_auth(self.conv_store, op, 'bp04-provider-convergence-open', now)
            o_rcpt = self.conv_store.open_convergence(
                selected=op, observed=op, authorization=oa, auth_frame=of,
                lineage_ref=self.ids.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            ctrl = convs.ApplyConvergenceControlCommand(
                reference=ref('Caller', 'cmd-mp-conv-ctrl'),
                request='req-mp-conv-ctrl',
                scope=self.ids.conv_scope,
                authority=self.ids.conv_auth,
                lineage=self.ids.data_lineage,
                convergence_identity='conv-mp-1',
                expected_previous=o_rcpt.entity.reference,
                control_ref=ref(es.CONTROL_OWNER, 'ctrl-cancel-mp-1'),
                control_kind='cancel',
                reason='operator-cancelled',
                issued_at=now + 1,
            )
            ca, cf = self._b13_auth(self.conv_store, ctrl, 'bp04-provider-convergence-control', now + 1)
            c_rcpt = self.conv_store.apply_control(
                selected=ctrl, observed=ctrl, authorization=ca, auth_frame=cf,
                lineage_ref=self.ids.data_lineage.principal, now=now + 1, verify=self.trust.verify,
            )
            late_ok = convs.RecordConvergenceObservationCommand(
                reference=ref('Caller', 'cmd-mp-conv-late'),
                request='req-mp-conv-late',
                scope=self.ids.conv_scope,
                authority=self.ids.conv_auth,
                lineage=self.ids.data_lineage,
                convergence_identity='conv-mp-1',
                expected_previous=c_rcpt.entity.reference,
                channel='callback',
                source_ref=ref('Provider Callback Endpoint', 'cb-1'),
                source_sequence=1,
                payload_digest='sha256:' + ('a' * 64),
                reported_outcome='succeeded',
                observed_at=now + 2,
                issued_at=now + 2,
            )
            la, lf = self._b13_auth(self.conv_store, late_ok, 'bp04-provider-convergence-observe', now + 2)
            l_rcpt = self.conv_store.record_observation(
                selected=late_ok, observed=late_ok, authorization=la, auth_frame=lf,
                lineage_ref=self.ids.data_lineage.principal, now=now + 2, verify=self.trust.verify,
            )
            return {
                'role': 'bp04',
                'dispatch_knowledge': b_rcpt.entity.knowledge,
                'convergence_state': l_rcpt.entity.state,
                'control_applied': l_rcpt.entity.control_applied,
                'permission_restored': l_rcpt.permission_restored,
                'historical': l_rcpt.historical,
            }

    def bp04_handoff_and_cleanup(self, *, now: int = 45, attempt_reuse_while_unknown: bool = False) -> dict:
        with self._lock, self.trust.frame_scope():
            prop = dhc.seal_record(
                ops.ProposeHandoffCommand(
                    reference=ref(ops.HANDOFF_OWNER, 'cmd-mp-ho-prop'),
                    request='req-mp-ho-prop',
                    scope=self.ids.handoff_scope,
                    authority=self.ids.handoff_auth,
                    lineage=self.ids.data_lineage,
                    handoff_identity='handoff-mp-1',
                    resource_ref=ref('Resource Owner', 'res-mp-1'),
                    lease_ref=ref(ops.HANDOFF_OWNER, 'lease-mp-1'),
                    from_holder_ref=ref('Holder Owner', 'holder-a'),
                    to_holder_ref=ref('Holder Owner', 'holder-b'),
                    fence_token=1,
                    reason='planned-transfer',
                    issued_at=now,
                ),
                ops.HANDOFF_FORMAT,
            )
            pa, pf = self._b13_auth(self.handoff_store, prop, 'resource-handoff-propose', now)
            p_rcpt = self.handoff_store.propose_handoff(
                selected=prop, observed=prop, authorization=pa, auth_frame=pf,
                lineage_ref=self.ids.data_lineage.principal, now=now, verify=self.trust.verify,
            )
            acc_cmd = dhc.seal_record(
                ops.ResolveHandoffCommand(
                    reference=ref(ops.HANDOFF_OWNER, 'cmd-mp-ho-acc'),
                    request='req-mp-ho-acc',
                    scope=self.ids.handoff_scope,
                    authority=self.ids.handoff_auth,
                    lineage=self.ids.data_lineage,
                    handoff_identity='handoff-mp-1',
                    expected_previous=p_rcpt.entity.reference,
                    target_state='accepted',
                    reason='holder-confirmed',
                    issued_at=now + 1,
                ),
                ops.HANDOFF_FORMAT,
            )
            aa, af = self._b13_auth(self.handoff_store, acc_cmd, 'resource-handoff-resolve', now + 1)
            a_rcpt = self.handoff_store.resolve_handoff(
                selected=acc_cmd, observed=acc_cmd, authorization=aa, auth_frame=af,
                lineage_ref=self.ids.data_lineage.principal, now=now + 1, verify=self.trust.verify,
            )
            neg = seal_with(cln.NegativeCleanupLifecycleCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-mp-cneg-1'), self.ids.cleanup_scope, self.ids.cleanup_lc_auth,
                'rkey-ws-mp-1', self.ids.acc_lineage, ref('BP04 Allocation', 'alloc-mp-1'),
                self.ids.former_holder, 1, 'fence-tok-mp-1', None, 'orphan-cleanup', 'req-mp-cneg-1', now,
            ), cln.lifecycle_digest)
            r_neg = self.cleanup_lc_store.record_negative_lifecycle(**self._cleanup_auth_args(
                neg, format_tag=cln.LIFECYCLE_FORMAT, authority=self.ids.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='negative_lifecycle',
                purpose=cln.NEGATIVE_PURPOSE, now=now,
            ))
            bind = seal_with(cln.IssueCleanupBindingCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-mp-cbind-1'), self.ids.cleanup_scope, self.ids.cleanup_lc_auth,
                'rkey-ws-mp-1', self.ids.acc_lineage, 'catt-mp-1', 'cbind-mp-1',
                self.ids.cleanup_actor, self.ids.cleanup_route, 'cmd-digest-mp-1',
                r_neg.state.head, 'bind-executor', 'req-mp-cbind-1', now + 1,
            ), cln.lifecycle_digest)
            r_bind = self.cleanup_lc_store.issue_executor_binding(**self._cleanup_auth_args(
                bind, format_tag=cln.LIFECYCLE_FORMAT, authority=self.ids.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='binding_creation',
                purpose=cln.BINDING_PURPOSE, now=now + 1,
            ))
            cadm = seal_with(cln.IssueCleanupAdmissionCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-mp-cadm-1'), self.ids.cleanup_scope, self.ids.cleanup_lc_auth,
                'rkey-ws-mp-1', self.ids.acc_lineage, 'catt-mp-1', 'cadm-mp-1', 'cbind-mp-1',
                r_bind.binding.reference, r_bind.state.head, 'cmd-digest-mp-1',
                'admit-cleanup', 'req-mp-cadm-1', now + 2,
            ), cln.lifecycle_digest)
            r_cadm = self.cleanup_lc_store.issue_cleanup_admission(**self._cleanup_auth_args(
                cadm, format_tag=cln.LIFECYCLE_FORMAT, authority=self.ids.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='cleanup_effect',
                purpose=cln.ADMISSION_PURPOSE, now=now + 2,
            ))
            dp_cmd = seal_with(cln.CommitDispatchAttemptCommand(
                ref(cln.DISPATCH_OWNER, 'cmd-mp-cdp-1'), self.ids.cleanup_scope, self.ids.cleanup_dp_auth,
                self.ids.acc_lineage, 'catt-mp-1', r_cadm.admission.reference, r_bind.binding.reference,
                self.ids.cleanup_actor, self.ids.cleanup_route, 'cmd-digest-mp-1', 'req-mp-cdp-1', now + 3,
            ), cln.dispatch_digest)
            r_dp = self.cleanup_dp_store.commit_dispatch_attempt(**self._cleanup_auth_args(
                dp_cmd, format_tag=cln.DISPATCH_FORMAT, authority=self.ids.cleanup_dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_commit',
                purpose=cln.DISPATCH_COMMIT_PURPOSE, now=now + 3,
            ))
            obs_to = seal_with(cln.RecordDispatchObservationCommand(
                ref(cln.DISPATCH_OWNER, 'cmd-mp-cobs-to'), self.ids.cleanup_scope, self.ids.cleanup_dp_auth,
                self.ids.acc_lineage, 'catt-mp-1', r_dp.attempt.reference, 'timeout',
                ref('Transport', 'tx-mp-1'), ref('Evidence Store', 'raw-cto-1'), 'req-mp-cobs-to', now + 4,
            ), cln.dispatch_digest)
            r_to = self.cleanup_dp_store.record_dispatch_observation(**self._cleanup_auth_args(
                obs_to, format_tag=cln.DISPATCH_FORMAT, authority=self.ids.cleanup_dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_observation',
                purpose=cln.DISPATCH_OBS_PURPOSE, now=now + 4,
            ))
            rec_unk = seal_with(cln.ReconcileCleanupCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-mp-crec-unk'), self.ids.cleanup_scope, self.ids.cleanup_lc_auth,
                'rkey-ws-mp-1', self.ids.acc_lineage, 'cadm-mp-1', r_cadm.admission.reference,
                r_to.reference, r_cadm.state.head, 'unknown', False, False, False, 'unknown',
                'timeout-unknown', 'req-mp-crec-unk', now + 5,
            ), cln.lifecycle_digest)
            r_rec_unk = self.cleanup_lc_store.reconcile_cleanup(**self._cleanup_auth_args(
                rec_unk, format_tag=cln.LIFECYCLE_FORMAT, authority=self.ids.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='reconciliation',
                purpose=cln.RECONCILE_PURPOSE, now=now + 5,
            ))
            if attempt_reuse_while_unknown:
                bad_reuse = seal_with(cln.AuthorizeScopeReuseCommand(
                    ref(cln.LIFECYCLE_OWNER, 'cmd-mp-reuse-bad'), self.ids.cleanup_scope, self.ids.cleanup_lc_auth,
                    'rkey-ws-mp-1', self.ids.acc_lineage, ref('BP04 Allocation', 'alloc-mp-premature'),
                    r_rec_unk.state.head, 'premature-reuse', 'req-mp-reuse-bad', now + 6,
                ), cln.lifecycle_digest)
                self.cleanup_lc_store.authorize_scope_reuse(**self._cleanup_auth_args(
                    bad_reuse, format_tag=cln.LIFECYCLE_FORMAT, authority=self.ids.cleanup_lc_auth,
                    artifact_class='cleanup-authorization', stage='reuse_authorization',
                    purpose=cln.REUSE_PURPOSE, now=now + 6,
                ))
            obs_ok = seal_with(cln.RecordDispatchObservationCommand(
                ref(cln.DISPATCH_OWNER, 'cmd-mp-cobs-ok'), self.ids.cleanup_scope, self.ids.cleanup_dp_auth,
                self.ids.acc_lineage, 'catt-mp-1', r_to.attempt.reference, 'physical_succeeded',
                ref('Protected Endpoint', 'ep-mp-1'), ref('Evidence Store', 'raw-cok-1'), 'req-mp-cobs-ok', now + 6,
            ), cln.dispatch_digest)
            r_obs_ok = self.cleanup_dp_store.record_dispatch_observation(**self._cleanup_auth_args(
                obs_ok, format_tag=cln.DISPATCH_FORMAT, authority=self.ids.cleanup_dp_auth,
                artifact_class='dispatch-authorization', stage='dispatch_observation',
                purpose=cln.DISPATCH_OBS_PURPOSE, now=now + 6,
            ))
            rec_ok = seal_with(cln.ReconcileCleanupCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-mp-crec-ok'), self.ids.cleanup_scope, self.ids.cleanup_lc_auth,
                'rkey-ws-mp-1', self.ids.acc_lineage, 'cadm-mp-1', r_cadm.admission.reference,
                r_obs_ok.reference, r_rec_unk.state.head, 'succeeded', True, True, False, 'succeeded',
                'full-release-proof', 'req-mp-crec-ok', now + 7,
            ), cln.lifecycle_digest)
            r_rec = self.cleanup_lc_store.reconcile_cleanup(**self._cleanup_auth_args(
                rec_ok, format_tag=cln.LIFECYCLE_FORMAT, authority=self.ids.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='reconciliation',
                purpose=cln.RECONCILE_PURPOSE, now=now + 7,
            ))
            reuse = seal_with(cln.AuthorizeScopeReuseCommand(
                ref(cln.LIFECYCLE_OWNER, 'cmd-mp-reuse-ok'), self.ids.cleanup_scope, self.ids.cleanup_lc_auth,
                'rkey-ws-mp-1', self.ids.acc_lineage, ref('BP04 Allocation', 'alloc-mp-2'),
                r_rec.state.head, 'reuse-after-release', 'req-mp-reuse-ok', now + 8,
            ), cln.lifecycle_digest)
            r_reuse = self.cleanup_lc_store.authorize_scope_reuse(**self._cleanup_auth_args(
                reuse, format_tag=cln.LIFECYCLE_FORMAT, authority=self.ids.cleanup_lc_auth,
                artifact_class='cleanup-authorization', stage='reuse_authorization',
                purpose=cln.REUSE_PURPOSE, now=now + 8,
            ))
            return {
                'role': 'bp04',
                'handoff_state': a_rcpt.entity.state,
                'cleanup_phase': r_reuse.state.phase,
                'cleanup_reuse_blocked': r_reuse.state.reuse_blocked,
                'historical': a_rcpt.historical,
            }

    def gateway_health(self) -> dict:
        peer_health = {}
        for role in ('bp03', 'bp02', 'bp01', 'bp04'):
            url = self.peers.get(role)
            if not url:
                raise ValueError(f'missing-peer:{role}')
            st, body = _plain_http_json('GET', f'{url}/health')
            if st != 200 or body.get('status') != 'ok':
                raise RuntimeError(f'peer-unhealthy:{role}:{st}:{body}')
            peer_health[role] = body
        return {'status': 'ok', 'role': 'gateway', 'sqlite_store_count': 0, 'peers': peer_health}

    def gateway_metrics(self, gateway_self_metrics: dict) -> tuple:
        peers_metrics: dict = {}
        healthy_roles: list = []
        degraded_roles: list = []
        for role in ('bp03', 'bp02', 'bp01', 'bp04'):
            url = self.peers.get(role)
            if not url:
                degraded_roles.append(role)
                peers_metrics[role] = {'status': 'degraded', 'error': f'missing-peer:{role}'}
                continue
            t0 = time.monotonic()
            try:
                st, body = _signed_http_json(self.secret, 'GET', url, '/metrics', None, timeout=5.0)
                latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
                if st == 200 and isinstance(body, dict) and body.get('role') == role:
                    healthy_roles.append(role)
                    peers_metrics[role] = {'status': 'ok', 'latency_ms': latency_ms, 'metrics': body}
                else:
                    degraded_roles.append(role)
                    peers_metrics[role] = {
                        'status': 'degraded',
                        'latency_ms': latency_ms,
                        'http_status': st,
                        'error': body.get('error', 'unexpected-metrics-response') if isinstance(body, dict) else 'unexpected-metrics-response',
                    }
            except Exception as exc:
                latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
                degraded_roles.append(role)
                peers_metrics[role] = {
                    'status': 'degraded',
                    'latency_ms': latency_ms,
                    'error': f'unreachable:{type(exc).__name__}',
                }
        all_ok = len(degraded_roles) == 0
        payload = {
            'format': TOPOLOGY_METRICS_FORMAT,
            'status': 'ok' if all_ok else 'degraded',
            'role': 'gateway',
            'healthy_roles': healthy_roles,
            'degraded_roles': degraded_roles,
            'gateway': gateway_self_metrics,
            'peers': peers_metrics,
            'maturity': {
                'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
                'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
                'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
                'deployment_qualified': False,
                'production_approved': PRODUCTION_APPROVED,
            },
        }
        return (200 if all_ok else 503), payload

    def gateway_run_topology(self, *, verify_negative_guards: bool = True) -> dict:
        # Target 1: bp03 admit/grant -> bp01 create work order
        st3, r3 = _signed_http_json(self.secret, 'POST', self.peers['bp03'], '/v1/bp03/admit-and-grant', {})
        if st3 != 200:
            raise RuntimeError(f'bp03-failed:{st3}:{r3}')
        st1, r1 = _signed_http_json(self.secret, 'POST', self.peers['bp01'], '/v1/bp01/create-work-order', {
            'admission_ref': r3['admission_ref'],
            'wo_grant_ref': r3['wo_grant_ref'],
            'root_grant_ref': r3['root_grant_ref'],
        })
        if st1 != 200:
            raise RuntimeError(f'bp01-failed:{st1}:{r1}')

        # Target 2: bp03 credential (+ cross-tenant negative guard) + bp04 capacity
        cross_tenant_rejected = False
        if verify_negative_guards:
            st_ct, r_ct = _signed_http_json(
                self.secret, 'POST', self.peers['bp03'], '/v1/bp03/credential', {'cross_tenant': True},
            )
            if st_ct != 400:
                raise RuntimeError(f'expected-400-cross-tenant:{st_ct}:{r_ct}')
            cross_tenant_rejected = True
        st_cred, r_cred = _signed_http_json(
            self.secret, 'POST', self.peers['bp03'], '/v1/bp03/credential', {'cross_tenant': False},
        )
        if st_cred != 200:
            raise RuntimeError(f'bp03-cred-failed:{st_cred}:{r_cred}')
        st4, r4 = _signed_http_json(self.secret, 'POST', self.peers['bp04'], '/v1/bp04/reserve-capacity', {})
        if st4 != 200:
            raise RuntimeError(f'bp04-cap-failed:{st4}:{r4}')

        # Target 3: bp03 data-handling -> bp01 context-revision
        st_dh, r_dh = _signed_http_json(self.secret, 'POST', self.peers['bp03'], '/v1/bp03/data-handling', {})
        if st_dh != 200:
            raise RuntimeError(f'bp03-dh-failed:{st_dh}:{r_dh}')
        st_ctx, r_ctx = _signed_http_json(
            self.secret, 'POST', self.peers['bp01'], '/v1/bp01/context-revision',
            {'handling_decision': r_dh['handling_decision']},
        )
        if st_ctx != 200:
            raise RuntimeError(f'bp01-ctx-failed:{st_ctx}:{r_ctx}')

        # Target 4: bp03 scan + accounting -> bp02 artifact eligibility
        st_sa, r_sa = _signed_http_json(self.secret, 'POST', self.peers['bp03'], '/v1/bp03/scan-and-accounting', {})
        if st_sa != 200:
            raise RuntimeError(f'bp03-scan-acct-failed:{st_sa}:{r_sa}')
        st2, r2 = _signed_http_json(
            self.secret, 'POST', self.peers['bp02'], '/v1/bp02/evaluate',
            {'scan_record': r_sa['scan_record']},
        )
        if st2 != 200:
            raise RuntimeError(f'bp02-elig-failed:{st2}:{r2}')

        # Target 5: bp01 derived-only B18 observation + ack
        sto, obs_body = _signed_http_json(self.secret, 'GET', self.peers['bp01'], '/v1/bp01/observation', None)
        if sto != 200:
            raise RuntimeError(f'bp01-obs-failed:{sto}:{obs_body}')

        # Target 6 & 7: bp04 dispatch + cancel/control + late-success guard
        st67, r67 = _signed_http_json(self.secret, 'POST', self.peers['bp04'], '/v1/bp04/dispatch-and-converge', {})
        if st67 != 200:
            raise RuntimeError(f'bp04-disp-conv-failed:{st67}:{r67}')

        # Target 8: bp04 handoff + cleanup unknown-blocks-reuse negative guard + release
        unknown_cleanup_blocked = False
        if verify_negative_guards:
            st8_bad, r8_bad = _signed_http_json(
                self.secret, 'POST', self.peers['bp04'], '/v1/bp04/handoff-and-cleanup',
                {'attempt_reuse_while_unknown': True},
            )
            if st8_bad != 400 or 'cleanup-unknown-blocks-reuse' not in str(r8_bad.get('error', '')):
                raise RuntimeError(f'expected-400-cleanup-unknown:{st8_bad}:{r8_bad}')
            unknown_cleanup_blocked = True
        st8, r8 = _signed_http_json(
            self.secret, 'POST', self.peers['bp04'], '/v1/bp04/handoff-and-cleanup',
            {'attempt_reuse_while_unknown': False},
        )
        if st8 != 200:
            raise RuntimeError(f'bp04-handoff-cleanup-failed:{st8}:{r8}')

        return {
            'format': TOPOLOGY_FORMAT,
            'targets_verified': [1, 2, 3, 4, 5, 6, 7, 8],
            'negative_guards_verified': {
                'cross_tenant_rejected_400': cross_tenant_rejected,
                'unknown_cleanup_reuse_blocked_400': unknown_cleanup_blocked,
            },
            'bp03': r3,
            'bp03_credential': r_cred,
            'bp03_scan_accounting': {k: v for k, v in r_sa.items() if k != 'scan_record'},
            'bp02': r2,
            'bp01': r1,
            'bp01_context': r_ctx,
            'bp04_capacity': r4,
            'bp04_dispatch_convergence': r67,
            'bp04_handoff_cleanup': r8,
            'observation': obs_body,
            'maturity': {
                'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
                'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
                'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
                'deployment_qualified': False,
                'production_approved': PRODUCTION_APPROVED,
            },
        }


class _RoleMetrics:
    """Thread-safe per-role operational metrics counter."""

    def __init__(self, role: str, store_count_fn) -> None:
        self._role = role
        self._store_count_fn = store_count_fn
        self._lock = threading.Lock()
        self._started_at = time.monotonic()
        self._requests_total = 0
        self._requests_by_status: Dict[str, int] = {}
        self._auth_rejections_401 = 0
        self._errors_500 = 0

    def record_response(self, status: int) -> None:
        key = str(int(status))
        with self._lock:
            self._requests_total += 1
            self._requests_by_status[key] = self._requests_by_status.get(key, 0) + 1
            if status == 401:
                self._auth_rejections_401 += 1
            elif status == 500:
                self._errors_500 += 1

    def snapshot(self) -> dict:
        live_store_count = int(self._store_count_fn())
        with self._lock:
            return {
                'format': ROLE_METRICS_FORMAT,
                'role': self._role,
                'sqlite_store_count': live_store_count,
                'uptime_seconds': round(max(0.0, time.monotonic() - self._started_at), 3),
                'requests_total': self._requests_total,
                'requests_by_status': dict(self._requests_by_status),
                'auth_rejections_401': self._auth_rejections_401,
                'errors_500': self._errors_500,
                'maturity': {
                    'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
                    'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
                    'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
                    'deployment_qualified': False,
                    'production_approved': PRODUCTION_APPROVED,
                },
            }


def _make_role_handler(service: OwnerRoleService, verifier: InterserviceAuthVerifier):
    role_metrics = _RoleMetrics(service.role, lambda: service.health()['sqlite_store_count'])

    class RoleHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, status: int, body: dict) -> None:
            role_metrics.record_response(status)
            raw = json.dumps(body, sort_keys=True, ensure_ascii=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            try:
                if self.path == '/health':
                    self._send_json(200, service.health())
                    return
                verifier.verify('GET', self.path, self.headers, b'')
                if self.path == '/metrics':
                    self._send_json(200, role_metrics.snapshot())
                    return
                if service.role == 'bp01' and self.path == '/v1/bp01/observation':
                    self._send_json(200, service.bp01_observation())
                    return
                if service.role == 'gateway' and self.path == '/v1/topology/health':
                    self._send_json(200, service.gateway_health())
                    return
                if service.role == 'gateway' and self.path == '/v1/topology/metrics':
                    st_m, body_m = service.gateway_metrics(role_metrics.snapshot())
                    self._send_json(st_m, body_m)
                    return
                self._send_json(404, {'error': 'not-found', 'role': service.role, 'path': self.path})
            except PermissionError as exc:
                self._send_json(401, {'error': str(exc)})
            except LookupError as exc:
                self._send_json(404, {'error': str(exc)})
            except ValueError as exc:
                self._send_json(400, {'error': str(exc)})
            except Exception as exc:
                self._send_json(500, {'error': f'internal-error:{type(exc).__name__}'})

        def do_POST(self) -> None:
            raw_len = self.headers.get('Content-Length', '0')
            try:
                length = int(raw_len)
            except (TypeError, ValueError):
                self._send_json(400, {'error': 'invalid-content-length'})
                return
            if length < 0 or length > MAX_BODY_BYTES:
                self._send_json(400, {'error': 'invalid-content-length'})
                return
            raw_body = self.rfile.read(length) if length > 0 else b''
            try:
                verifier.verify('POST', self.path, self.headers, raw_body)
            except PermissionError as exc:
                self._send_json(401, {'error': str(exc)})
                return
            try:
                payload = json.loads(raw_body.decode('utf-8')) if raw_body else {}
            except Exception:
                self._send_json(400, {'error': 'invalid-json-body'})
                return
            if not isinstance(payload, dict):
                self._send_json(400, {'error': 'json-body-must-be-object'})
                return

            try:
                if service.role == 'bp03' and self.path == '/v1/bp03/admit-and-grant':
                    self._send_json(200, service.bp03_admit_and_grant())
                    return
                if service.role == 'bp03' and self.path == '/v1/bp03/credential':
                    raw_ct = payload.get('cross_tenant', False)
                    if type(raw_ct) is not bool:
                        self._send_json(400, {'error': 'invalid-cross-tenant-flag'})
                        return
                    self._send_json(200, service.bp03_issue_credential(cross_tenant=raw_ct))
                    return
                if service.role == 'bp03' and self.path == '/v1/bp03/data-handling':
                    self._send_json(200, service.bp03_issue_data_handling())
                    return
                if service.role == 'bp03' and self.path == '/v1/bp03/scan-and-accounting':
                    self._send_json(200, service.bp03_scan_and_accounting())
                    return
                if service.role == 'bp02' and self.path == '/v1/bp02/evaluate':
                    scan_raw = payload.get('scan_record')
                    scan_rec = None if scan_raw is None else _decode_artifact_scan_record(scan_raw)
                    self._send_json(200, service.bp02_evaluate(scan_record=scan_rec))
                    return
                if service.role == 'bp01' and self.path == '/v1/bp01/create-work-order':
                    self._send_json(200, service.bp01_create_work_order(
                        _decode_ref(payload.get('admission_ref')),
                        _decode_ref(payload.get('wo_grant_ref')),
                        _decode_ref(payload.get('root_grant_ref')),
                    ))
                    return
                if service.role == 'bp01' and self.path == '/v1/bp01/context-revision':
                    self._send_json(200, service.bp01_issue_context_revision(
                        _decode_data_handling_decision(payload.get('handling_decision')),
                    ))
                    return
                if service.role == 'bp04' and self.path == '/v1/bp04/reserve-capacity':
                    self._send_json(200, service.bp04_reserve_capacity())
                    return
                if service.role == 'bp04' and self.path == '/v1/bp04/dispatch-and-converge':
                    self._send_json(200, service.bp04_dispatch_and_converge())
                    return
                if service.role == 'bp04' and self.path == '/v1/bp04/handoff-and-cleanup':
                    raw_unk = payload.get('attempt_reuse_while_unknown', False)
                    if type(raw_unk) is not bool:
                        self._send_json(400, {'error': 'invalid-attempt-reuse-flag'})
                        return
                    self._send_json(200, service.bp04_handoff_and_cleanup(attempt_reuse_while_unknown=raw_unk))
                    return
                if service.role == 'gateway' and self.path == '/v1/topology/run':
                    raw_neg = payload.get('verify_negative_guards', True)
                    if type(raw_neg) is not bool:
                        self._send_json(400, {'error': 'invalid-verify-negative-guards-flag'})
                        return
                    self._send_json(200, service.gateway_run_topology(verify_negative_guards=raw_neg))
                    return
                self._send_json(404, {'error': 'not-found', 'role': service.role, 'path': self.path})
            except ValueError as exc:
                self._send_json(400, {'error': str(exc)})
            except Exception as exc:
                self._send_json(500, {'error': f'internal-error:{type(exc).__name__}'})

    return RoleHandler


def serve_role(
    role: str,
    *,
    data_dir: Optional[Path] = None,
    host: str = '127.0.0.1',
    port: int = 8080,
    peers: Optional[dict] = None,
    secret: Optional[str] = None,
    previous_secret: Optional[str] = None,
) -> None:
    resolved_secret = os.environ.get(SECRET_ENV_VAR, '') if secret is None else secret
    if previous_secret is None:
        env_prev = os.environ.get(PREVIOUS_SECRET_ENV_VAR, '')
        resolved_prev = env_prev if env_prev else None
    else:
        resolved_prev = previous_secret
    if role not in ALLOWED_ROLES:
        raise ValueError(f'invalid-role:{role}')
    nonce_store = None
    verifier = None
    service = None
    server = None
    try:
        if data_dir is not None:
            raw_dd = Path(data_dir)
            if raw_dd.is_symlink():
                raise ValueError('data-dir-symlink-rejected')
            # Validate HMAC secrets before creating SQLite replay nonce DB.
            InterserviceAuthVerifier(resolved_secret, previous_secret=resolved_prev, nonce_store=None)
            from veronica.adapters.signature_boundary import SqliteNonceStore

            nonce_store = SqliteNonceStore(raw_dd / f'.veronica_replay_nonces_{role}.db')
        verifier = InterserviceAuthVerifier(resolved_secret, previous_secret=resolved_prev, nonce_store=nonce_store)
        service = OwnerRoleService(role, data_dir, peers=peers, secret=resolved_secret)
        server = _VeronicaThreadingHTTPServer((host, port), _make_role_handler(service, verifier))

        def _handle_stop(signum, frame):
            raise SystemExit(0)

        prev_term = signal.signal(signal.SIGTERM, _handle_stop)
        prev_int = signal.signal(signal.SIGINT, _handle_stop)
        try:
            try:
                server.serve_forever(poll_interval=0.1)
            except (KeyboardInterrupt, SystemExit):
                pass
        finally:
            signal.signal(signal.SIGTERM, prev_term)
            signal.signal(signal.SIGINT, prev_int)
    finally:
        if server is not None:
            server.server_close()
        try:
            if service is not None:
                service.close()
        finally:
            if verifier is not None:
                verifier.close()
            elif nonce_store is not None:
                nonce_store.close()


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def _wait_role_health(base_url: str, proc: subprocess.Popen, expected_role: str, timeout: float = 45.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            err = proc.stderr.read().decode('utf-8', errors='replace') if proc.stderr else ''
            raise RuntimeError(f'role-process-exited:{expected_role}:{proc.returncode}:{err}')
        try:
            st, body = _plain_http_json('GET', f'{base_url}/health', timeout=2.0)
            if st == 200 and body.get('status') == 'ok' and body.get('role') == expected_role:
                return body
        except Exception:
            pass
        time.sleep(0.1)
    raise RuntimeError(f'role-health-timeout:{expected_role}')


def _stop_proc(proc: subprocess.Popen, *, sig: int = signal.SIGTERM) -> int:
    try:
        if proc.poll() is None:
            proc.send_signal(sig)
            try:
                proc.wait(timeout=10.0)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5.0)
        return int(proc.returncode if proc.returncode is not None else -1)
    finally:
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass


def verify_multiprocess_topology(
    data_dir: Path,
    *,
    python_executable: Optional[str] = None,
) -> dict:
    """Launch all 5 real OS processes, verify HMAC auth, isolation, and single-process SIGKILL recovery."""
    root_data = Path(data_dir).resolve()
    if root_data.exists() and any(root_data.iterdir()):
        raise ValueError('multiprocess-data-dir-not-empty')
    root_data.mkdir(parents=True, exist_ok=True)

    py = python_executable or sys.executable
    secret = secrets.token_hex(24)
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join([
        str((repo_root / 'src').resolve()),
        str((repo_root / 'spec/contract/source_inputs').resolve()),
    ])
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env[SECRET_ENV_VAR] = secret
    env.pop(PREVIOUS_SECRET_ENV_VAR, None)

    ports = {role: _find_free_port() for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')}
    urls = {role: f'http://127.0.0.1:{ports[role]}' for role in ports}
    peers_json = json.dumps({r: urls[r] for r in ('bp03', 'bp02', 'bp01', 'bp04')}, sort_keys=True)

    procs: Dict[str, subprocess.Popen] = {}

    def _spawn(role: str) -> subprocess.Popen:
        cmd = [
            py, '-B', '-m', 'veronica.cli', 'serve-role',
            '--role', role, '--host', '127.0.0.1', '--port', str(ports[role]),
        ]
        if role == 'gateway':
            cmd.extend(['--peers-json', peers_json])
        else:
            cmd.extend(['--data-dir', str(root_data)])
        return subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            procs[role] = _spawn(role)
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            _wait_role_health(urls[role], procs[role], role)

        # 1. Unsigned request to protected backend endpoint MUST fail closed with 401
        st_unauth, _ = _plain_http_json('POST', f'{urls["bp03"]}/v1/bp03/admit-and-grant', {})
        if st_unauth != 401:
            raise RuntimeError(f'expected-401-unsigned:{st_unauth}')

        # 2. Tampered signature MUST fail closed with 401
        st_tamper, _ = _signed_http_json('wrong-secret-0123456789', 'POST', urls['bp03'], '/v1/bp03/admit-and-grant', {})
        if st_tamper != 401:
            raise RuntimeError(f'expected-401-tampered:{st_tamper}')

        # 3. Replay of exact signed headers MUST fail closed with 401
        body_bytes = b'{}'
        replay_headers = sign_interservice_headers(secret, 'POST', '/v1/bp02/evaluate', body_bytes)
        replay_headers['Content-Type'] = 'application/json'
        req_first = urlrequest.Request(f'{urls["bp02"]}/v1/bp02/evaluate', data=body_bytes, headers=replay_headers, method='POST')
        with urlrequest.urlopen(req_first, timeout=10.0) as resp:
            if resp.status != 200:
                raise RuntimeError(f'bp02-first-failed:{resp.status}')
        req_replay = urlrequest.Request(f'{urls["bp02"]}/v1/bp02/evaluate', data=body_bytes, headers=replay_headers, method='POST')
        try:
            with urlrequest.urlopen(req_replay, timeout=10.0):
                pass
            raise RuntimeError('expected-401-nonce-replay')
        except urlerror.HTTPError as err:
            try:
                err.read()
                code = err.code
            finally:
                err.close()
            if code != 401:
                raise RuntimeError(f'expected-401-nonce-replay:{code}')

        # 3b. Empty-store bp01 observation returns explicit 404 with bp01-no-execution-history (CT617/CT618 P3-2)
        st_empty_obs, body_empty_obs = _signed_http_json(secret, 'GET', urls['bp01'], '/v1/bp01/observation', None)
        if st_empty_obs != 404 or body_empty_obs.get('error') != 'bp01-no-execution-history':
            raise RuntimeError(f'expected-404-empty-observation:{st_empty_obs}:{body_empty_obs}')

        # 4. Execute full 5-process all-8-targets flow via gateway
        st_run1, run1 = _signed_http_json(secret, 'POST', urls['gateway'], '/v1/topology/run', {})
        if st_run1 != 200:
            raise RuntimeError(f'topology-run1-failed:{st_run1}:{run1}')
        obs_digest1 = run1['observation']['observation_digest']
        if not isinstance(obs_digest1, str) or not obs_digest1:
            raise RuntimeError('topology-obs-digest-missing')

        # 5-6. Sequentially hard-kill all 5 roles (bp01, bp03, bp02, bp04, gateway) with SIGKILL (-9),
        # verify the other 4 processes stay alive, restart ONLY the killed role, and replay full 8 targets.
        recovered_roles = []
        for killed_role in ('bp01', 'bp03', 'bp02', 'bp04', 'gateway'):
            _stop_proc(procs[killed_role], sig=signal.SIGKILL)
            for peer_role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
                if peer_role == killed_role:
                    continue
                if procs[peer_role].poll() is not None:
                    raise RuntimeError(f'peer-died-during-{killed_role}-sigkill:{peer_role}')
            procs[killed_role] = _spawn(killed_role)
            _wait_role_health(urls[killed_role], procs[killed_role], killed_role)

            st_replay, run_replay = _signed_http_json(
                secret, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False},
            )
            if st_replay != 200:
                raise RuntimeError(f'topology-replay-after-{killed_role}-sigkill-failed:{st_replay}:{run_replay}')
            if run_replay['bp01'].get('historical') is not True:
                raise RuntimeError(f'bp01-expected-historical-after-{killed_role}-sigkill:{run_replay["bp01"]}')
            if run_replay['observation']['observation_digest'] != obs_digest1:
                raise RuntimeError(f'observation-digest-drift-after-{killed_role}-sigkill')
            recovered_roles.append(killed_role)

        # 7. Verify strict physical per-role SQLite isolation on disk
        actual_counts = {
            role: (
                0 if not (root_data / role).exists() else len(list((root_data / role).glob('*.sqlite')))
            )
            for role in ('bp03', 'bp01', 'bp02', 'bp04', 'gateway')
        }
        if actual_counts != EXPECTED_STORE_COUNTS:
            raise RuntimeError(f'store-isolation-mismatch:{actual_counts}')
        if (root_data / 'gateway').exists():
            raise RuntimeError('gateway-created-data-dir')

        exit_codes = {role: _stop_proc(proc, sig=signal.SIGTERM) for role, proc in procs.items()}
        procs.clear()
        if any(code != 0 for code in exit_codes.values()):
            raise RuntimeError(f'unclean-sigterm-exit:{exit_codes}')
    finally:
        for proc in procs.values():
            _stop_proc(proc, sig=signal.SIGTERM)

    return {
        'format': TOPOLOGY_FORMAT,
        'verified': True,
        'processes_verified': 5,
        'targets_verified': run1['targets_verified'],
        'empty_observation_404_verified': True,
        'negative_guards_verified': run1['negative_guards_verified'],
        'auth_guards_verified': {
            'unsigned_rejected_401': True,
            'tampered_rejected_401': True,
            'nonce_replay_rejected_401': True,
        },
        'bp01_sigkill_isolated_recovery_verified': True,
        'stateful_roles_sigkill_recovery_verified': [r for r in recovered_roles if r != 'gateway'],
        'all_roles_sigkill_recovery_verified': recovered_roles,
        'observation_digest': obs_digest1,
        'per_role_sqlite_counts': actual_counts,
        'total_sqlite_stores': sum(actual_counts.values()),
        'maturity': {
            'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
            'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
            'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
            'deployment_qualified': False,
            'production_approved': PRODUCTION_APPROVED,
        },
    }


def verify_live_secret_rotation_multiprocess(
    data_dir: Path,
    *,
    python_executable: Optional[str] = None,
) -> dict:
    """Empirically verify 4-phase zero-downtime HMAC secret rotation across 5 live OS processes."""
    root_data = Path(data_dir).resolve()
    if root_data.exists() and any(root_data.iterdir()):
        raise ValueError('multiprocess-data-dir-not-empty')
    root_data.mkdir(parents=True, exist_ok=True)

    py = python_executable or sys.executable
    secret_v1 = secrets.token_hex(24)
    secret_v2 = secrets.token_hex(24)
    repo_root = Path(__file__).resolve().parents[2]
    base_env = os.environ.copy()
    base_env['PYTHONPATH'] = os.pathsep.join([
        str((repo_root / 'src').resolve()),
        str((repo_root / 'spec/contract/source_inputs').resolve()),
    ])
    base_env['PYTHONDONTWRITEBYTECODE'] = '1'
    base_env.pop(PREVIOUS_SECRET_ENV_VAR, None)

    ports = {role: _find_free_port() for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')}
    urls = {role: f'http://127.0.0.1:{ports[role]}' for role in ports}
    peers_json = json.dumps({r: urls[r] for r in ('bp03', 'bp02', 'bp01', 'bp04')}, sort_keys=True)
    procs: Dict[str, subprocess.Popen] = {}

    def _spawn(role: str, primary: str, previous: Optional[str] = None) -> subprocess.Popen:
        proc_env = base_env.copy()
        proc_env[SECRET_ENV_VAR] = primary
        if previous:
            proc_env[PREVIOUS_SECRET_ENV_VAR] = previous
        else:
            proc_env.pop(PREVIOUS_SECRET_ENV_VAR, None)
        cmd = [
            py, '-B', '-m', 'veronica.cli', 'serve-role',
            '--role', role, '--host', '127.0.0.1', '--port', str(ports[role]),
        ]
        if role == 'gateway':
            cmd.extend(['--peers-json', peers_json])
        else:
            cmd.extend(['--data-dir', str(root_data)])
        return subprocess.Popen(cmd, env=proc_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        # Phase 1: Boot all 5 roles on secret_v1
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            procs[role] = _spawn(role, secret_v1, None)
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            _wait_role_health(urls[role], procs[role], role)

        st1, run1 = _signed_http_json(secret_v1, 'POST', urls['gateway'], '/v1/topology/run', {})
        if st1 != 200:
            raise RuntimeError(f'rotation-phase1-failed:{st1}:{run1}')
        obs_digest1 = run1['observation']['observation_digest']

        # Phase 2: Roll 4 backends to (secret_v2, secret_v1) while gateway stays on secret_v1 -> zero downtime
        for backend in ('bp03', 'bp02', 'bp01', 'bp04'):
            _stop_proc(procs[backend], sig=signal.SIGTERM)
            procs[backend] = _spawn(backend, secret_v2, secret_v1)
            _wait_role_health(urls[backend], procs[backend], backend)
        st2, run2 = _signed_http_json(
            secret_v1, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False},
        )
        if st2 != 200 or run2['observation']['observation_digest'] != obs_digest1:
            raise RuntimeError(f'rotation-phase2-backend-rollover-failed:{st2}:{run2}')

        # Phase 3: Roll gateway to (secret_v2, secret_v1) -> both secret_v1 and secret_v2 accepted
        _stop_proc(procs['gateway'], sig=signal.SIGTERM)
        procs['gateway'] = _spawn('gateway', secret_v2, secret_v1)
        _wait_role_health(urls['gateway'], procs['gateway'], 'gateway')
        st3_old, run3_old = _signed_http_json(
            secret_v1, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False},
        )
        st3_new, run3_new = _signed_http_json(
            secret_v2, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False},
        )
        if (
            st3_old != 200 or run3_old['observation']['observation_digest'] != obs_digest1
            or st3_new != 200 or run3_new['observation']['observation_digest'] != obs_digest1
        ):
            raise RuntimeError(f'rotation-phase3-dual-key-failed:{st3_old}:{st3_new}')

        # Phase 4: Revoke secret_v1 across all 5 roles -> secret_v1 rejected 401, secret_v2 accepted 200
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            _stop_proc(procs[role], sig=signal.SIGTERM)
            procs[role] = _spawn(role, secret_v2, None)
            _wait_role_health(urls[role], procs[role], role)
        st4_old, _ = _signed_http_json(
            secret_v1, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False},
        )
        if st4_old != 401:
            raise RuntimeError(f'rotation-phase4-old-secret-not-revoked:{st4_old}')
        st4_new, run4_new = _signed_http_json(
            secret_v2, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False},
        )
        if st4_new != 200 or run4_new['observation']['observation_digest'] != obs_digest1:
            raise RuntimeError(f'rotation-phase4-new-secret-failed:{st4_new}:{run4_new}')

        exit_codes = {role: _stop_proc(proc, sig=signal.SIGTERM) for role, proc in procs.items()}
        procs.clear()
        if any(code != 0 for code in exit_codes.values()):
            raise RuntimeError(f'rotation-unclean-sigterm-exit:{exit_codes}')
    finally:
        for proc in procs.values():
            _stop_proc(proc, sig=signal.SIGTERM)

    return {
        'format': 'veronica-ap00-secret-rotation-v1',
        'verified': True,
        'phases_verified': [
            'v1_baseline',
            'backends_v2_plus_v1_gateway_v1_zero_downtime',
            'all_roles_v2_plus_v1_dual_key_accepted',
            'v1_revoked_401_v2_only_200',
        ],
        'observation_digest': obs_digest1,
        'maturity': {
            'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
            'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
            'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
            'deployment_qualified': False,
            'production_approved': PRODUCTION_APPROVED,
        },
    }


def verify_multiprocess_concurrent_burst(
    data_dir: Path,
    *,
    concurrency: int = 16,
    python_executable: Optional[str] = None,
) -> dict:
    """Launch 5 processes and fire a synchronized N-thread signed HTTP burst against gateway."""
    if type(concurrency) is not int or concurrency < 2 or concurrency > 64:
        raise ValueError('invalid-burst-concurrency')
    root_data = Path(data_dir).resolve()
    if root_data.exists() and any(root_data.iterdir()):
        raise ValueError('multiprocess-data-dir-not-empty')
    root_data.mkdir(parents=True, exist_ok=True)

    py = python_executable or sys.executable
    secret = secrets.token_hex(24)
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join([
        str((repo_root / 'src').resolve()),
        str((repo_root / 'spec/contract/source_inputs').resolve()),
    ])
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env[SECRET_ENV_VAR] = secret
    env.pop(PREVIOUS_SECRET_ENV_VAR, None)

    ports = {role: _find_free_port() for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')}
    urls = {role: f'http://127.0.0.1:{ports[role]}' for role in ports}
    peers_json = json.dumps({r: urls[r] for r in ('bp03', 'bp02', 'bp01', 'bp04')}, sort_keys=True)
    procs: Dict[str, subprocess.Popen] = {}

    def _spawn(role: str) -> subprocess.Popen:
        cmd = [
            py, '-B', '-m', 'veronica.cli', 'serve-role',
            '--role', role, '--host', '127.0.0.1', '--port', str(ports[role]),
        ]
        if role == 'gateway':
            cmd.extend(['--peers-json', peers_json])
        else:
            cmd.extend(['--data-dir', str(root_data)])
        return subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            procs[role] = _spawn(role)
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            _wait_role_health(urls[role], procs[role], role)

        barrier = threading.Barrier(concurrency)
        outcomes: list = [None] * concurrency
        errors: list = []
        err_lock = threading.Lock()

        def _worker(idx: int) -> None:
            try:
                barrier.wait(timeout=15.0)
                st, body = _signed_http_json(
                    secret, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False},
                )
                outcomes[idx] = (st, body)
            except Exception as exc:
                with err_lock:
                    errors.append(f'worker-{idx}:{type(exc).__name__}:{exc}')

        threads = [threading.Thread(target=_worker, args=(i,)) for i in range(concurrency)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=90.0)

        if errors:
            raise RuntimeError(f'multiprocess-burst-errors:{errors}')
        if any(item is None for item in outcomes):
            raise RuntimeError('multiprocess-burst-incomplete')
        statuses = [st for st, _ in outcomes]
        if any(st != 200 for st in statuses):
            raise RuntimeError(f'multiprocess-burst-non-200:{statuses}')
        digests = {body['observation']['observation_digest'] for _, body in outcomes}
        if len(digests) != 1:
            raise RuntimeError(f'multiprocess-burst-digest-divergence:{digests}')
        obs_digest = next(iter(digests))

        actual_counts = {
            role: (
                0 if not (root_data / role).exists() else len(list((root_data / role).glob('*.sqlite')))
            )
            for role in ('bp03', 'bp01', 'bp02', 'bp04', 'gateway')
        }
        if actual_counts != EXPECTED_STORE_COUNTS or (root_data / 'gateway').exists():
            raise RuntimeError(f'multiprocess-burst-store-isolation-mismatch:{actual_counts}')

        exit_codes = {role: _stop_proc(proc, sig=signal.SIGTERM) for role, proc in procs.items()}
        procs.clear()
        if any(code != 0 for code in exit_codes.values()):
            raise RuntimeError(f'multiprocess-burst-unclean-sigterm:{exit_codes}')
    finally:
        for proc in procs.values():
            _stop_proc(proc, sig=signal.SIGTERM)

    return {
        'format': 'veronica-ap00-multiprocess-burst-v1',
        'verified': True,
        'concurrency': concurrency,
        'responses_200': len(statuses),
        'unique_observation_digests': 1,
        'observation_digest': obs_digest,
        'per_role_sqlite_counts': actual_counts,
        'maturity': {
            'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
            'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
            'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
            'deployment_qualified': False,
            'production_approved': PRODUCTION_APPROVED,
        },
    }


def verify_multiprocess_disk_tamper_fail_closed(
    data_dir: Path,
    *,
    python_executable: Optional[str] = None,
) -> dict:
    """Verify that tampering bp01/bp01_execution.sqlite causes bp01 to fail closed on restart while 4 peers survive."""
    root_data = Path(data_dir).resolve()
    if root_data.exists() and any(root_data.iterdir()):
        raise ValueError('multiprocess-data-dir-not-empty')
    root_data.mkdir(parents=True, exist_ok=True)

    py = python_executable or sys.executable
    secret = secrets.token_hex(24)
    repo_root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join([
        str((repo_root / 'src').resolve()),
        str((repo_root / 'spec/contract/source_inputs').resolve()),
    ])
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env[SECRET_ENV_VAR] = secret
    env.pop(PREVIOUS_SECRET_ENV_VAR, None)

    ports = {role: _find_free_port() for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway')}
    urls = {role: f'http://127.0.0.1:{ports[role]}' for role in ports}
    peers_json = json.dumps({r: urls[r] for r in ('bp03', 'bp02', 'bp01', 'bp04')}, sort_keys=True)
    procs: Dict[str, subprocess.Popen] = {}

    def _spawn(role: str) -> subprocess.Popen:
        cmd = [
            py, '-B', '-m', 'veronica.cli', 'serve-role',
            '--role', role, '--host', '127.0.0.1', '--port', str(ports[role]),
        ]
        if role == 'gateway':
            cmd.extend(['--peers-json', peers_json])
        else:
            cmd.extend(['--data-dir', str(root_data)])
        return subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    try:
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            procs[role] = _spawn(role)
        for role in ('bp03', 'bp02', 'bp01', 'bp04', 'gateway'):
            _wait_role_health(urls[role], procs[role], role)

        st1, run1 = _signed_http_json(secret, 'POST', urls['gateway'], '/v1/topology/run', {})
        if st1 != 200:
            raise RuntimeError(f'tamper-setup-run-failed:{st1}:{run1}')

        # Stop ONLY bp01 cleanly, then corrupt bp01/bp01_execution.sqlite on disk
        bp01_stop_code = _stop_proc(procs.pop('bp01'), sig=signal.SIGTERM)
        if bp01_stop_code != 0:
            raise RuntimeError(f'tamper-bp01-stop-unclean:{bp01_stop_code}')

        bp01_db = root_data / 'bp01' / 'bp01_execution.sqlite'
        if not bp01_db.is_file():
            raise RuntimeError('tamper-bp01-db-missing')
        conn = sqlite3.connect(str(bp01_db))
        try:
            cur = conn.execute("UPDATE events SET content = X'deadbeef' WHERE sequence = 1")
            if cur.rowcount != 1:
                raise RuntimeError(f'tamper-bp01-unexpected-rowcount:{cur.rowcount}')
            conn.commit()
        finally:
            conn.close()

        # Restarting bp01 against tampered store MUST fail closed on startup
        tampered_bp01 = _spawn('bp01')
        try:
            _, stderr_bytes = tampered_bp01.communicate(timeout=15.0)
            bp01_rc = int(tampered_bp01.returncode if tampered_bp01.returncode is not None else 0)
            bp01_stderr = stderr_bytes.decode('utf-8', errors='replace')
        finally:
            if tampered_bp01.poll() is None:
                _stop_proc(tampered_bp01, sig=signal.SIGKILL)
        if bp01_rc == 0 or 'execution-record-content' not in bp01_stderr:
            raise RuntimeError(f'tamper-bp01-did-not-fail-closed:rc={bp01_rc}:stderr={bp01_stderr}')

        # Verify the other 4 processes stayed alive and gateway fails closed (non-200) on tampered bp01
        for peer in ('bp03', 'bp02', 'bp04', 'gateway'):
            if procs[peer].poll() is not None:
                raise RuntimeError(f'tamper-peer-died:{peer}')
        st_fail, _ = _signed_http_json(
            secret, 'POST', urls['gateway'], '/v1/topology/run', {'verify_negative_guards': False},
        )
        if st_fail == 200:
            raise RuntimeError('tamper-gateway-unexpectedly-returned-200')

        exit_codes = {role: _stop_proc(proc, sig=signal.SIGTERM) for role, proc in procs.items()}
        procs.clear()
        if any(code != 0 for code in exit_codes.values()):
            raise RuntimeError(f'tamper-peers-unclean-sigterm:{exit_codes}')
    finally:
        for proc in procs.values():
            _stop_proc(proc, sig=signal.SIGTERM)

    return {
        'format': 'veronica-ap00-multiprocess-disk-tamper-v1',
        'verified': True,
        'bp01_startup_failed_closed': True,
        'bp01_startup_returncode': bp01_rc,
        'bp01_tamper_error_detected': 'execution-record-content',
        'four_peers_remained_alive': True,
        'gateway_failed_closed_status': st_fail,
        'maturity': {
            'formal_contract_gate_passed': FORMAL_CONTRACT_GATE_PASSED,
            'application_dependency_lock_passed': APPLICATION_DEPENDENCY_LOCK_PASSED,
            'platform_integration_gate_passed': PLATFORM_INTEGRATION_GATE_PASSED,
            'deployment_qualified': False,
            'production_approved': PRODUCTION_APPROVED,
        },
    }
