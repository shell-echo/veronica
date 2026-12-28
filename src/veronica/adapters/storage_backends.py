"""Governed Object Storage (S3/OSS/GCS/MinIO) and Cloud FS (NFS/EFS/CFS/Managed Drive) adapters.

Zero external dependencies (Python 3.14+ stdlib only).

Security invariants:
  - Endpoints validated against `SafeEgressPolicy` + `PinnedEgressHttpClient` (anti-SSRF,
    anti-DNS-rebinding, anti-IMDS, zero redirects, zero ambient proxies).
  - Credentials resolved strictly via `LogicalSecretRegistry` bound to `(tenant_id, connection_id, purpose, auth_mode)`.
  - Object Storage overwrite uses native conditional writes ONLY (`If-Match` / `If-None-Match: *` on S3-compat,
    `ifGenerationMatch` on GCS). Never performs HEAD-then-unconditional-PUT. Backends without
    reliable conditional write support fail closed on overwrite and permit create-only save-as.
  - Cloud FS resolves every path component relative to a deployment-registered root directory fd
    with `O_NOFOLLOW`, rejecting path traversal, symlink swaps, and non-regular files.
    Atomic overwrite requires exclusive lock + in-lock identity/version check + O_EXCL temp file +
    fsync + atomic `os.replace` + parent dir fsync; mounts lacking lock/atomicity fail closed on overwrite.
"""

from __future__ import annotations

import datetime
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path, PurePosixPath
import socket
import stat
import time
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple
from urllib import parse as urlparse
from uuid import uuid4
from veronica.safe_archive import SafeXmlError, parse_xml_strict

from veronica.adapters.sandbox_egress_boundary import (
    LogicalSecretRegistry,
    PinnedEgressHttpClient,
    SafeEgressPolicy,
    SandboxEgressError,
)
from veronica.governed_registries import StorageProtocolDescriptor, StorageProtocolRegistry
from veronica.preview_contract import (
    HARD_MAX_INLINE_BYTES,
    PreviewContractError,
    PreviewSource,
    SourceSnapshot,
    StorageConnectionSpec,
    StreamedSourceHandle,
    normalize_relative_path,
)


class StorageConflictError(ValueError):
    """Raised on CAS version conflict or create-only target collision (HTTP 409/412)."""

    def __init__(self, code: str, *, status_code: int = 409) -> None:
        self.code = code
        self.status_code = status_code
        super().__init__(code)


class StoragePreconditionRequiredError(ValueError):
    """Raised when an overwrite lacks the mandatory baseline version token (HTTP 428)."""


class StorageNotFoundError(FileNotFoundError):
    """Raised when the requested object or file does not exist (HTTP 404)."""


def _prefix_allowed(key: str, allowed_prefixes: Sequence[str]) -> bool:
    norm = normalize_relative_path(key, field_name='object_key', allow_empty=True)
    for raw_prefix in allowed_prefixes:
        pref = normalize_relative_path(raw_prefix, field_name='allowed_prefix', allow_empty=True)
        if not pref:
            return True
        if norm == pref or norm.startswith(pref + '/'):
            return True
    return False


# ── Pure-Stdlib AWS SigV4 Signer ─────────────────────────────────────────────

def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()


def _sign_s3_v4_headers(
    *,
    method: str,
    host: str,
    canonical_uri: str,
    canonical_query: str,
    headers: Mapping[str, str],
    payload: bytes,
    access_key: str,
    secret_key: str,
    region: str,
    service: str = 's3',
    session_token: Optional[str] = None,
    now_utc: Optional[datetime.datetime] = None,
) -> Dict[str, str]:
    now = now_utc or datetime.datetime.now(datetime.timezone.utc)
    amz_date = now.strftime('%Y%m%dT%H%M%SZ')
    date_stamp = now.strftime('%Y%m%d')
    payload_hash = hashlib.sha256(payload).hexdigest()

    out = dict(headers)
    out['Host'] = host
    out['X-Amz-Date'] = amz_date
    out['X-Amz-Content-Sha256'] = payload_hash
    if session_token:
        out['X-Amz-Security-Token'] = session_token

    lower_map = {k.lower().strip(): ' '.join(str(v).strip().split()) for k, v in out.items()}
    signed_keys = sorted(lower_map.keys())
    canonical_headers = ''.join(f'{k}:{lower_map[k]}\n' for k in signed_keys)
    signed_headers = ';'.join(signed_keys)

    canonical_req = '\n'.join([
        method.upper(),
        canonical_uri,
        canonical_query,
        canonical_headers,
        signed_headers,
        payload_hash,
    ])
    scope = f'{date_stamp}/{region}/{service}/aws4_request'
    string_to_sign = '\n'.join([
        'AWS4-HMAC-SHA256',
        amz_date,
        scope,
        hashlib.sha256(canonical_req.encode('utf-8')).hexdigest(),
    ])
    k_date = _hmac_sha256(('AWS4' + secret_key).encode('utf-8'), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, service)
    k_signing = _hmac_sha256(k_service, 'aws4_request')
    signature = hmac.new(k_signing, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()

    out['Authorization'] = (
        f'AWS4-HMAC-SHA256 Credential={access_key}/{scope}, '
        f'SignedHeaders={signed_headers}, Signature={signature}'
    )
    return out


# ── Governed Object Storage Adapter (S3 / OSS / GCS / MinIO) ─────────────────

class ObjectStorageAdapter:
    """SSRF-hardened, conditional-write-enforcing Object Storage adapter."""

    def __init__(
        self,
        *,
        secret_registry: Optional[LogicalSecretRegistry] = None,
        resolver: Callable[..., Sequence[Tuple[Any, ...]]] = socket.getaddrinfo,
        allow_loopback_hosts: Tuple[str, ...] = (),
        allow_http_schemes: bool = False,
        max_response_bytes: int = 64 * 1024 * 1024,
    ) -> None:
        self._secrets = secret_registry
        self._resolver = resolver
        self._allow_loopback_hosts = tuple(allow_loopback_hosts)
        self._allow_http_schemes = bool(allow_http_schemes)
        self._max_response_bytes = int(max_response_bytes)

    def _build_client(self, conn: StorageConnectionSpec) -> Tuple[PinnedEgressHttpClient, urlparse.SplitResult]:
        if not conn.endpoint_url:
            raise PreviewContractError('storage-missing-endpoint-url')
        parsed = urlparse.urlsplit(conn.endpoint_url)
        host = (parsed.hostname or '').strip().lower()
        port = parsed.port or (443 if parsed.scheme.lower() == 'https' else 80)
        schemes = ('https', 'http') if self._allow_http_schemes else ('https',)
        policy = SafeEgressPolicy(
            allowed_schemes=schemes,
            allowed_hosts=(host,) if host else (),
            allowed_ports=(port,),
            allow_public_internet=False,
            allow_private_endpoints=conn.allow_private_endpoint,
            allow_loopback_hosts=self._allow_loopback_hosts,
            max_response_bytes=self._max_response_bytes,
            connect_timeout_seconds=5.0,
            read_timeout_seconds=30.0,
        )
        return PinnedEgressHttpClient(policy, resolver=self._resolver), parsed

    def _resolve_auth(self, conn: StorageConnectionSpec) -> Dict[str, str]:
        if not conn.logical_secret_id:
            return {}
        if self._secrets is None:
            raise PermissionError('storage-secret-registry-unavailable')
        proto = DEFAULT_STORAGE_PROTOCOL_REGISTRY.get(conn.provider)
        auth_mode = proto.auth_scheme if proto is not None else ('gcs_bearer' if conn.provider == 'gcs' else 's3_sigv4')
        raw = self._secrets.resolve_secret(
            conn.logical_secret_id,
            tenant_id=conn.tenant_id,
            service_identity=conn.connection_id,
            purpose='storage_object_access',
            auth_mode=auth_mode,
            target_endpoint=conn.endpoint_url,
        )
        if conn.provider == 'gcs':
            return {'bearer_token': raw}
        try:
            doc = json.loads(raw)
            if isinstance(doc, dict) and doc.get('access_key') and doc.get('secret_key'):
                return {
                    'access_key': str(doc['access_key']),
                    'secret_key': str(doc['secret_key']),
                    'session_token': str(doc.get('session_token') or ''),
                }
        except json.JSONDecodeError:
            pass
        if ':' in raw:
            ak, sk = raw.split(':', 1)
            return {'access_key': ak, 'secret_key': sk}
        raise PermissionError('storage-invalid-secret-material')

    def _select_bucket_and_key(
        self,
        conn: StorageConnectionSpec,
        *,
        bucket: Optional[str],
        object_key: str,
        allow_empty_key: bool = False,
    ) -> Tuple[str, str]:
        chosen_bucket = bucket or (conn.allowed_buckets[0] if conn.allowed_buckets else '')
        if not chosen_bucket or chosen_bucket not in conn.allowed_buckets:
            raise PermissionError('storage-bucket-not-allowlisted')
        norm_key = normalize_relative_path(object_key, field_name='object_key', allow_empty=allow_empty_key)
        if norm_key and not _prefix_allowed(norm_key, conn.allowed_prefixes):
            raise PermissionError('storage-prefix-not-allowlisted')
        if not norm_key and not allow_empty_key:
            raise PermissionError('storage-empty-key-forbidden')
        return chosen_bucket, norm_key

    def _build_object_url(
        self,
        conn: StorageConnectionSpec,
        parsed: urlparse.SplitResult,
        bucket: str,
        key: str,
        query_items: Sequence[Tuple[str, str]] = (),
        *,
        gcs_upload: bool = False,
    ) -> Tuple[str, str, str, str]:
        base_path = parsed.path.rstrip('/')
        if conn.provider == 'gcs':
            enc_bucket = urlparse.quote(bucket, safe='')
            if gcs_upload:
                # GCS JSON API objects.insert upload endpoint
                path = f'{base_path}/upload/storage/v1/b/{enc_bucket}/o'
            elif key:
                enc_key = urlparse.quote(key, safe='')
                path = f'{base_path}/storage/v1/b/{enc_bucket}/o/{enc_key}'
            else:
                path = f'{base_path}/storage/v1/b/{enc_bucket}/o'
        else:
            enc_bucket = urlparse.quote(bucket, safe='')
            enc_key = '/'.join(urlparse.quote(seg, safe='') for seg in key.split('/')) if key else ''
            if conn.path_style:
                path = f'{base_path}/{enc_bucket}/{enc_key}' if enc_key else f'{base_path}/{enc_bucket}'
            else:
                path = f'{base_path}/{enc_key}' if enc_key else (base_path or '/')

        sorted_q = sorted((str(k), str(v)) for k, v in query_items)
        canonical_query = '&'.join(
            f'{urlparse.quote(k, safe="-_.~")}={urlparse.quote(v, safe="-_.~")}' for k, v in sorted_q
        )
        scheme = parsed.scheme.lower()
        host = (parsed.hostname or '').strip().lower()
        port = parsed.port
        netloc = f'{host}:{port}' if port is not None else host
        full_url = f'{scheme}://{netloc}{path}' + (f'?{canonical_query}' if canonical_query else '')
        return full_url, netloc, path, canonical_query

    def _signed_request(
        self,
        conn: StorageConnectionSpec,
        method: str,
        bucket: str,
        key: str,
        *,
        query_items: Sequence[Tuple[str, str]] = (),
        extra_headers: Optional[Mapping[str, str]] = None,
        body: bytes = b'',
        gcs_upload: bool = False,
    ) -> Tuple[int, Dict[str, str], bytes]:
        client, parsed = self._build_client(conn)
        full_url, netloc, canonical_uri, canonical_query = self._build_object_url(
            conn, parsed, bucket, key, query_items, gcs_upload=gcs_upload
        )
        creds = self._resolve_auth(conn)
        headers: Dict[str, str] = dict(extra_headers or {})
        if conn.provider == 'gcs':
            if creds.get('bearer_token'):
                headers['Authorization'] = f"Bearer {creds['bearer_token']}"
        elif creds.get('access_key') and creds.get('secret_key'):
            headers = _sign_s3_v4_headers(
                method=method,
                host=netloc,
                canonical_uri=canonical_uri,
                canonical_query=canonical_query,
                headers=headers,
                payload=body,
                access_key=creds['access_key'],
                secret_key=creds['secret_key'],
                region=conn.region or 'us-east-1',
                session_token=creds.get('session_token') or None,
            )
        return client.request_bytes(method, full_url, body=body if body or method in ('PUT', 'POST') else None, headers=headers)

    def probe(self, conn: StorageConnectionSpec) -> Dict[str, Any]:
        started = time.monotonic()
        bucket = conn.allowed_buckets[0] if conn.allowed_buckets else ''
        prefix = conn.allowed_prefixes[0] if conn.allowed_prefixes else ''
        try:
            if conn.provider == 'gcs':
                q = [('maxResults', '1')]
                if prefix:
                    q.append(('prefix', prefix))
                status, _, _ = self._signed_request(conn, 'GET', bucket, '', query_items=q)
            else:
                q = [('list-type', '2'), ('max-keys', '1')]
                if prefix:
                    q.append(('prefix', prefix))
                status, _, _ = self._signed_request(conn, 'GET', bucket, '', query_items=q)
            ok = 200 <= status < 300
            return {
                'ok': ok,
                'status_code': status,
                'latency_ms': int((time.monotonic() - started) * 1000),
                'supports_conditional_write': (False if conn.provider == 'oss' else conn.supports_conditional_write),
                'checked_at': time.time(),
                'error': None if ok else f'storage-probe-http-{status}',
            }
        except (SandboxEgressError, PermissionError, OSError, ValueError) as exc:
            return {
                'ok': False,
                'status_code': None,
                'latency_ms': int((time.monotonic() - started) * 1000),
                'supports_conditional_write': (False if conn.provider == 'oss' else conn.supports_conditional_write),
                'checked_at': time.time(),
                'error': getattr(exc, 'code', str(exc))[:120],
            }

    def list_entries(
        self,
        conn: StorageConnectionSpec,
        *,
        bucket: Optional[str] = None,
        prefix: str = '',
    ) -> List[Dict[str, Any]]:
        if not conn.can_read():
            raise PermissionError('storage-connection-read-forbidden')
        chosen_bucket, norm_prefix = self._select_bucket_and_key(
            conn, bucket=bucket, object_key=prefix, allow_empty_key=True
        )
        # If no explicit prefix supplied and connection restricts prefixes, default to first allowed prefix
        if not norm_prefix and conn.allowed_prefixes and conn.allowed_prefixes[0]:
            norm_prefix = conn.allowed_prefixes[0]

        if conn.provider == 'gcs':
            q: List[Tuple[str, str]] = [('maxResults', '200')]
            if norm_prefix:
                q.append(('prefix', norm_prefix))
            status, _, raw = self._signed_request(conn, 'GET', chosen_bucket, '', query_items=q)
            if status != 200:
                raise PermissionError(f'storage-list-failed:{status}')
            doc = json.loads(raw.decode('utf-8'))
            entries: List[Dict[str, Any]] = []
            for item in doc.get('items', []):
                key = str(item.get('name') or '')
                if not key or not _prefix_allowed(key, conn.allowed_prefixes):
                    continue
                entries.append({
                    'name': PurePosixPath(key).name,
                    'path': key,
                    'bucket': chosen_bucket,
                    'is_dir': False,
                    'size': int(item.get('size') or 0),
                    'version_token': str(item.get('generation') or ''),
                })
            return entries

        q = [('list-type', '2'), ('max-keys', '200')]
        if norm_prefix:
            q.append(('prefix', norm_prefix))
        status, _, raw = self._signed_request(conn, 'GET', chosen_bucket, '', query_items=q)
        if status != 200:
            raise PermissionError(f'storage-list-failed:{status}')
        try:
            root = parse_xml_strict(raw, 's3-list-objects')
        except SafeXmlError as exc:
            raise PermissionError('storage-unsafe-xml-response') from exc
        entries = []
        for contents in root.findall('.//{*}Contents'):
            key = contents.findtext('{*}Key') or ''
            if not key or not _prefix_allowed(key, conn.allowed_prefixes):
                continue
            size_val = int(contents.findtext('{*}Size') or '0')
            etag = (contents.findtext('{*}ETag') or '').strip().strip('"')
            entries.append({
                'name': PurePosixPath(key).name,
                'path': key,
                'bucket': chosen_bucket,
                'is_dir': key.endswith('/'),
                'size': size_val,
                'version_token': f'etag:{etag}' if etag else '',
            })
        return entries

    def _signed_request_stream(
        self,
        conn: StorageConnectionSpec,
        method: str,
        bucket: str,
        key: str,
        *,
        query_items: Sequence[Tuple[str, str]] = (),
        extra_headers: Optional[Mapping[str, str]] = None,
        max_bytes: Optional[int] = None,
    ):
        client, parsed = self._build_client(conn)
        full_url, netloc, canonical_uri, canonical_query = self._build_object_url(
            conn, parsed, bucket, key, query_items, gcs_upload=False
        )
        creds = self._resolve_auth(conn)
        headers: Dict[str, str] = dict(extra_headers or {})
        if conn.provider == 'gcs':
            if creds.get('bearer_token'):
                headers['Authorization'] = f"Bearer {creds['bearer_token']}"
        elif creds.get('access_key') and creds.get('secret_key'):
            headers = _sign_s3_v4_headers(
                method=method,
                host=netloc,
                canonical_uri=canonical_uri,
                canonical_query=canonical_query,
                headers=headers,
                payload=b'',
                access_key=creds['access_key'],
                secret_key=creds['secret_key'],
                region=conn.region or 'us-east-1',
                session_token=creds.get('session_token') or None,
            )
        return client.request_stream(
            method,
            full_url,
            headers=headers,
            max_bytes=max_bytes if max_bytes is not None else self._max_response_bytes,
            chunk_size=256 * 1024,
        )

    @staticmethod
    def _parse_etag_header(raw_header: Optional[str]) -> Tuple[Optional[str], bool]:
        """Return `(strong_etag_unquoted, is_weak)`. Weak `W/` ETags are NEVER eligible for caching or `If-Match`."""
        raw = str(raw_header or '').strip()
        if not raw:
            return None, False
        if raw.startswith(('W/', 'w/')):
            return None, True
        cleaned = raw.strip('"').strip()
        if not cleaned or '\r' in cleaned or '\n' in cleaned or '"' in cleaned:
            return None, True
        return cleaned, False

    def stat_object(
        self,
        conn: StorageConnectionSpec,
        source: PreviewSource,
    ) -> Dict[str, Any]:
        """Issue a SigV4/Bearer `HEAD` via `PinnedEgressHttpClient` to inspect metadata without body transfer.

        Rejects weak `W/` ETags for caching/pinning (`etag` is returned as `None` when weak).
        """
        if source.kind != 'object_storage':
            raise PreviewContractError('storage-source-kind-mismatch')
        if not conn.can_read():
            raise PermissionError('storage-connection-read-forbidden')
        bucket, key = self._select_bucket_and_key(
            conn, bucket=source.bucket, object_key=source.object_key or '', allow_empty_key=False
        )
        query_items: List[Tuple[str, str]] = []
        if conn.provider == 'gcs':
            query_items.append(('alt', 'media'))
            if source.version_id:
                query_items.append(('generation', source.version_id))
        elif source.version_id:
            query_items.append(('versionId', source.version_id))

        with self._signed_request_stream(conn, 'HEAD', bucket, key, query_items=query_items) as (status, resp_headers, _):
            if status == 404:
                raise StorageNotFoundError('storage-object-not-found')
            if status in (401, 403):
                raise PermissionError('storage-upstream-forbidden')
            if status in (405, 501):
                return {
                    'supported': False,
                    'bucket': bucket,
                    'object_key': key,
                    'etag': None,
                    'is_weak_etag': False,
                    'version_id': source.version_id,
                    'generation': None,
                    'content_length': None,
                    'content_type': None,
                    'checksum_sha256': None,
                    'version_token': '',
                }
            if status != 200:
                raise RuntimeError(f'storage-stat-http-{status}')

            strong_etag, is_weak = self._parse_etag_header(resp_headers.get('etag'))
            raw_cl = (resp_headers.get('content-length') or '').strip()
            content_length = int(raw_cl) if raw_cl.isdigit() else None
            raw_gen = (resp_headers.get('x-goog-generation') or '').strip() or None
            # P1-8: Never silently substitute requested source.version_id when HEAD omits x-amz-version-id
            resp_vid = (resp_headers.get('x-amz-version-id') or '').strip()
            if resp_vid == 'null':
                resp_vid = ''
            if conn.provider == 'gcs':
                if source.version_id and raw_gen != source.version_id:
                    raise ValueError('source_changed')
            elif source.version_id and resp_vid != source.version_id:
                raise ValueError('source_changed')
            raw_vid = resp_vid or None
            content_type = (resp_headers.get('content-type') or '').split(';', 1)[0].strip().lower() or None
            checksum_sha256 = (resp_headers.get('x-amz-checksum-sha256') or '').strip() or None

            if conn.provider == 'gcs' and raw_gen:
                version_token = f'gcsgen:{raw_gen}'
            elif strong_etag:
                version_token = f'etag:{strong_etag}'
            elif raw_vid:
                version_token = f'vid:{raw_vid}'
            else:
                version_token = ''

            return {
                'supported': True,
                'bucket': bucket,
                'object_key': key,
                'etag': strong_etag,
                'is_weak_etag': is_weak,
                'version_id': raw_vid,
                'generation': raw_gen,
                'content_length': content_length,
                'content_type': content_type,
                'checksum_sha256': checksum_sha256,
                'version_token': version_token,
            }

    def read_snapshot(
        self,
        conn: StorageConnectionSpec,
        source: PreviewSource,
        *,
        max_bytes: int,
        pinned_stat: Optional[Mapping[str, Any]] = None,
    ) -> SourceSnapshot:
        if source.kind != 'object_storage':
            raise PreviewContractError('storage-source-kind-mismatch')
        if not conn.can_read():
            raise PermissionError('storage-connection-read-forbidden')
        bucket, key = self._select_bucket_and_key(
            conn, bucket=source.bucket, object_key=source.object_key or '', allow_empty_key=False
        )
        query_items: List[Tuple[str, str]] = []
        extra_headers: Dict[str, str] = {}
        pinned_etag: Optional[str] = None
        pinned_vid: Optional[str] = None
        pinned_gen: Optional[str] = None
        pinned_len: Optional[int] = None
        if isinstance(pinned_stat, Mapping) and pinned_stat.get('supported', True):
            raw_pe = pinned_stat.get('etag')
            if isinstance(raw_pe, str) and raw_pe.strip() and not pinned_stat.get('is_weak_etag'):
                pinned_etag = raw_pe.strip().strip('"')
            raw_pv = pinned_stat.get('version_id')
            if isinstance(raw_pv, str) and raw_pv.strip() and raw_pv.strip() != 'null':
                pinned_vid = raw_pv.strip()
            raw_pg = pinned_stat.get('generation')
            if isinstance(raw_pg, str) and raw_pg.strip():
                pinned_gen = raw_pg.strip()
            if pinned_stat.get('content_length') is not None:
                pinned_len = int(pinned_stat['content_length'])

        if conn.provider == 'gcs':
            query_items.append(('alt', 'media'))
            eff_gen = source.version_id or pinned_gen
            if eff_gen:
                query_items.append(('generation', eff_gen))
        else:
            eff_vid = source.version_id or pinned_vid
            if eff_vid:
                query_items.append(('versionId', eff_vid))
            if pinned_etag:
                extra_headers['If-Match'] = f'"{pinned_etag}"'

        # Probe response headers via streaming GET (never loads multi-GiB objects into RAM)
        ctx = self._signed_request_stream(
            conn,
            'GET',
            bucket,
            key,
            query_items=query_items,
            extra_headers=extra_headers,
            max_bytes=max_bytes,
        )
        try:
            status, resp_headers, body_iter = ctx.__enter__()
        except SandboxEgressError as exc:
            if exc.code == 'egress-response-too-large':
                raise ValueError('preview-file-exceeds-policy-limit') from exc
            raise
        try:
            if status == 404:
                raise StorageNotFoundError('storage-object-not-found')
            if status in (401, 403):
                raise PermissionError('storage-upstream-forbidden')
            if status == 412:
                raise ValueError('source_changed')
            if status != 200:
                raise RuntimeError(f'storage-read-http-{status}')
            raw_cl = (resp_headers.get('content-length') or '').strip()
            declared_len = int(raw_cl) if raw_cl.isdigit() else None
            if declared_len is not None and declared_len > max_bytes:
                raise ValueError('preview-file-exceeds-policy-limit')

            strong_etag, is_weak_etag = self._parse_etag_header(resp_headers.get('etag'))
            raw_etag = strong_etag or ''
            raw_gen = (resp_headers.get('x-goog-generation') or '').strip()
            # P1-8: Never silently substitute source.version_id when GET omits x-amz-version-id!
            raw_vid = (resp_headers.get('x-amz-version-id') or '').strip()
            if raw_vid == 'null':
                raw_vid = ''

            # P1-A1 & P1-8: Strictly verify GET response headers match HEAD/requested version & length
            if pinned_etag is not None and (is_weak_etag or strong_etag != pinned_etag):
                raise ValueError('source_changed')
            expected_vid = source.version_id or pinned_vid
            if conn.provider != 'gcs' and expected_vid is not None and raw_vid != expected_vid:
                raise ValueError('source_changed')
            expected_gen = (source.version_id if conn.provider == 'gcs' else None) or pinned_gen
            if expected_gen is not None and raw_gen != expected_gen:
                raise ValueError('source_changed')
            if pinned_len is not None and declared_len is not None and declared_len != pinned_len:
                raise ValueError('source_changed')

            effective_len = declared_len if declared_len is not None else pinned_len

            # Prefer immutable version identifiers (GCS generation) when writing GCS; for S3 keep `etag:`
            # when conditional overwrite uses `If-Match`, while retaining `x-amz-version-id` in metadata.
            if conn.provider == 'gcs' and raw_gen:
                version_token = f'gcsgen:{raw_gen}'
            elif strong_etag:
                version_token = f'etag:{strong_etag}'
            elif raw_vid:
                version_token = f'vid:{raw_vid}'
            else:
                version_token = ''
            is_historical_version = bool(source.version_id)
            declared_mime = (resp_headers.get('content-type') or '').split(';', 1)[0].strip().lower() or None

            # Small objects (<= 2 MiB): materialize raw_bytes immediately for full inline/parse compatibility
            if effective_len is not None and effective_len <= HARD_MAX_INLINE_BYTES:
                ram_limit = min(int(max_bytes), HARD_MAX_INLINE_BYTES)
                chunks: List[bytes] = []
                total = 0
                try:
                    for piece in body_iter:
                        total += len(piece)
                        if pinned_len is not None and total > pinned_len:
                            raise ValueError('source_changed')
                        if declared_len is not None and total > declared_len:
                            raise ValueError('source_changed')
                        if total > ram_limit:
                            raise ValueError('preview-file-exceeds-policy-limit')
                        chunks.append(piece)
                except SandboxEgressError as exc:
                    if exc.code == 'egress-response-too-large':
                        raise ValueError('preview-file-exceeds-policy-limit') from exc
                    if exc.code == 'egress-short-read':
                        raise ValueError('storage-short-read') from exc
                    raise
                ctx.__exit__(None, None, None)
                if declared_len is not None and total != declared_len:
                    raise ValueError('storage-short-read')
                if pinned_len is not None and total != pinned_len:
                    raise ValueError('source_changed')
                raw = b''.join(chunks)
                digest = hashlib.sha256(raw).hexdigest()
                if not version_token:
                    version_token = f'sha256:{digest[:32]}'
                return SourceSnapshot(
                    source=PreviewSource(
                        kind='object_storage',
                        tenant_id=conn.tenant_id,
                        connection_id=conn.connection_id,
                        bucket=bucket,
                        object_key=key,
                        version_id=source.version_id if is_historical_version else None,
                    ),
                    filename=PurePosixPath(key).name,
                    declared_mime=declared_mime,
                    byte_length=len(raw),
                    version_token=version_token,
                    sha256=digest,
                    raw_bytes=raw,
                    truncated=False,
                    supports_in_place_write=(conn.can_overwrite() and not is_historical_version),
                    immutable_source=is_historical_version,
                    metadata={
                        'bucket': bucket,
                        'object_key': key,
                        'etag': raw_etag,
                        'is_weak_etag': is_weak_etag,
                        'generation': raw_gen,
                        'version_id': raw_vid,
                    },
                )

            # Large / unknown-length objects: read bounded <= 64 KiB header and hand back lazy StreamedSourceHandle
            head_buf = bytearray()
            primed: List[bytes] = []
            try:
                while len(head_buf) < 65536:
                    try:
                        piece = next(body_iter)
                    except StopIteration:
                        break
                    if not piece:
                        continue
                    head_buf.extend(piece[:65536 - len(head_buf)])
                    primed.append(piece)
            except SandboxEgressError as exc:
                if exc.code == 'egress-response-too-large':
                    raise ValueError('preview-file-exceeds-policy-limit') from exc
                if exc.code == 'egress-short-read':
                    raise ValueError('storage-short-read') from exc
                raise
            head_bytes = bytes(head_buf)
            # Never fabricate a full-file version token from only the 64 KiB header prefix (P1-04);
            # leave empty so PreviewService upgrades it to `sha256:<full_digest[:32]>` after EOF.
            closed_flag = {'done': False}
            stream_seen = {'bytes': 0}

            def _close_stream() -> None:
                if not closed_flag['done']:
                    closed_flag['done'] = True
                    ctx.__exit__(None, None, None)

            def _open_stream() -> Iterator[bytes]:
                try:
                    for p in primed:
                        stream_seen['bytes'] += len(p)
                        yield p
                    primed.clear()
                    try:
                        for p in body_iter:
                            stream_seen['bytes'] += len(p)
                            yield p
                    except SandboxEgressError as exc:
                        if exc.code == 'egress-response-too-large':
                            raise ValueError('preview-file-exceeds-policy-limit') from exc
                        if exc.code == 'egress-short-read':
                            raise ValueError('storage-short-read') from exc
                        raise
                    # P1-8: Enforce pinned HEAD content_length at EOF even when GET omits Content-Length!
                    if pinned_len is not None and stream_seen['bytes'] != pinned_len:
                        raise ValueError('source_changed')
                finally:
                    _close_stream()

            return SourceSnapshot(
                source=PreviewSource(
                    kind='object_storage',
                    tenant_id=conn.tenant_id,
                    connection_id=conn.connection_id,
                    bucket=bucket,
                    object_key=key,
                    version_id=source.version_id if is_historical_version else None,
                ),
                filename=PurePosixPath(key).name,
                declared_mime=declared_mime,
                byte_length=effective_len if effective_len is not None else len(head_bytes),
                version_token=version_token,
                sha256='',
                raw_bytes=None,
                stream_handle=StreamedSourceHandle(
                    total_bytes=effective_len,
                    header_bytes=head_bytes,
                    stream_factory=_open_stream,
                    close_fn=_close_stream,
                ),
                truncated=False,
                supports_in_place_write=(conn.can_overwrite() and not is_historical_version),
                immutable_source=is_historical_version,
                metadata={
                    'bucket': bucket,
                    'object_key': key,
                    'etag': raw_etag,
                    'is_weak_etag': is_weak_etag,
                    'generation': raw_gen,
                    'version_id': raw_vid,
                    'streamed': True,
                },
            )
        except BaseException as exc:
            ctx.__exit__(type(exc), exc, exc.__traceback__)
            raise

    def write_conditional(
        self,
        conn: StorageConnectionSpec,
        source: PreviewSource,
        data: bytes,
        *,
        expected_version_token: Optional[str],
        create_only: bool = False,
        content_type: str = 'application/octet-stream',
    ) -> Dict[str, Any]:
        if source.kind != 'object_storage':
            raise PreviewContractError('storage-source-kind-mismatch')
        if conn.provider == 'oss':
            # P1-21: Fail closed for Alibaba Cloud OSS (S3 If-Match / If-None-Match semantics are not native OSS CAS).
            raise PermissionError('storage-oss-conditional-write-unsupported')
        if create_only:
            if not conn.can_create_copy():
                raise PermissionError('storage-connection-create-forbidden')
        else:
            if not conn.can_overwrite():
                raise PermissionError('storage-conditional-write-unsupported')
            if not expected_version_token:
                raise StoragePreconditionRequiredError('storage-overwrite-requires-baseline-version')

        bucket, key = self._select_bucket_and_key(
            conn, bucket=source.bucket, object_key=source.object_key or '', allow_empty_key=False
        )
        query_items: List[Tuple[str, str]] = []
        extra_headers: Dict[str, str] = {'Content-Type': content_type}

        resp_body = b''
        if conn.provider == 'gcs':
            # GCS JSON API objects.insert uses POST /upload/storage/v1/b/{bucket}/o?uploadType=media&name={key}&ifGenerationMatch={gen}
            query_items.extend([('uploadType', 'media'), ('name', key)])
            if create_only:
                query_items.append(('ifGenerationMatch', '0'))
            else:
                if not expected_version_token or not expected_version_token.startswith('gcsgen:'):
                    raise StorageConflictError('storage-gcs-generation-token-required', status_code=412)
                query_items.append(('ifGenerationMatch', expected_version_token.split(':', 1)[1]))
            status, resp_headers, resp_body = self._signed_request(
                conn,
                'POST',
                bucket,
                '',
                query_items=query_items,
                extra_headers=extra_headers,
                body=data,
                gcs_upload=True,
            )
        else:
            # S3 / MinIO / OSS native conditional PutObject
            if create_only:
                extra_headers['If-None-Match'] = '*'
            else:
                if not expected_version_token or not expected_version_token.startswith('etag:'):
                    raise StorageConflictError('storage-s3-etag-token-required', status_code=412)
                etag_val = expected_version_token.split(':', 1)[1].strip().strip('"')
                extra_headers['If-Match'] = f'"{etag_val}"'
            status, resp_headers, resp_body = self._signed_request(
                conn, 'PUT', bucket, key, query_items=query_items, extra_headers=extra_headers, body=data
            )

        if status == 412:
            raise StorageConflictError('storage-cas-precondition-failed', status_code=412)
        if status == 409:
            raise StorageConflictError('storage-cas-conflict', status_code=409)
        if status in (401, 403):
            raise PermissionError('storage-upstream-write-forbidden')
        if status not in (200, 201, 204):
            raise RuntimeError(f'storage-write-http-{status}')

        digest = hashlib.sha256(data).hexdigest()
        new_etag = (resp_headers.get('etag') or '').strip().strip('"')
        new_gen = (resp_headers.get('x-goog-generation') or '').strip()
        if conn.provider == 'gcs' and not new_gen and resp_body:
            try:
                parsed_gcs = json.loads(resp_body.decode('utf-8'))
                if isinstance(parsed_gcs, dict) and parsed_gcs.get('generation') is not None:
                    new_gen = str(parsed_gcs['generation'])
            except Exception:
                pass
        new_vid = (resp_headers.get('x-amz-version-id') or '').strip()
        if conn.provider == 'gcs' and new_gen:
            new_vt = f'gcsgen:{new_gen}'
        elif new_etag:
            new_vt = f'etag:{new_etag}'
        else:
            new_vt = f'sha256:{digest[:32]}'
        return {
            'version_token': new_vt,
            'sha256': digest,
            'byte_length': len(data),
            'bucket': bucket,
            'object_key': key,
            'version_id': new_vid or None,
        }


# ── Governed Cloud File System Adapter (NFS / EFS / CFS / Managed Drive) ─────

MAX_CLOUDFS_CAS_RECHECK_BYTES = 64 * 1024 * 1024


class CloudFsAdapter:
    """Descriptor-based (`dir_fd` + `O_NOFOLLOW`), tenant-bound, lock-guarded Cloud FS adapter."""

    def __init__(self, mount_roots: Optional[Mapping[Tuple[str, str], Path]] = None) -> None:
        self._mount_roots: Dict[Tuple[str, str], Path] = {}
        for key, path in (mount_roots or {}).items():
            tenant_id, root_id = key
            self.register_mount_root(root_id, path, tenant_id=tenant_id)

    def register_mount_root(self, mount_root_id: str, host_path: Path, *, tenant_id: str) -> None:
        if not tenant_id or not mount_root_id:
            raise ValueError('cloudfs-mount-root-requires-tenant-binding')
        p = Path(host_path).resolve()
        p.mkdir(parents=True, exist_ok=True)
        self._mount_roots[(tenant_id, mount_root_id)] = p

    def _resolve_root(self, conn: StorageConnectionSpec) -> Path:
        key = (conn.tenant_id, conn.mount_root_id or '')
        if not conn.mount_root_id or key not in self._mount_roots:
            raise PermissionError('cloudfs-mount-root-unregistered-for-tenant')
        root = self._mount_roots[key]
        if not root.exists() or not root.is_dir():
            raise PermissionError('cloudfs-mount-root-unavailable')
        return root

    def _check_subpath_allowed(self, conn: StorageConnectionSpec, rel_path: str) -> str:
        norm = normalize_relative_path(rel_path, field_name='relative_path', allow_empty=True)
        # Reject internal reserved Veronica lock/temp names anywhere in the path
        if norm and any(seg.startswith('.veronica_') for seg in norm.split('/')):
            raise PermissionError('cloudfs-reserved-internal-filename-forbidden')
        if norm and not _prefix_allowed(norm, conn.allowed_subpaths):
            raise PermissionError('cloudfs-subpath-not-allowlisted')
        return norm

    def _open_parent_dir_fd(self, root: Path, parts: Sequence[str], *, create_missing: bool = False) -> int:
        flags = os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0) | getattr(os, 'O_NOFOLLOW', 0)
        cur_fd = os.open(str(root), flags)
        try:
            for seg in parts:
                try:
                    nxt = os.open(seg, flags, dir_fd=cur_fd)
                except FileNotFoundError:
                    if not create_missing:
                        raise
                    os.mkdir(seg, 0o750, dir_fd=cur_fd)
                    nxt = os.open(seg, flags, dir_fd=cur_fd)
                os.close(cur_fd)
                cur_fd = nxt
            return cur_fd
        except BaseException:
            os.close(cur_fd)
            raise

    @staticmethod
    def _stat_version_token(st: os.stat_result, sha256_hex: str) -> str:
        return f'fs:{st.st_dev}:{st.st_ino}:{st.st_mtime_ns}:{st.st_size}:{sha256_hex[:16]}'

    @staticmethod
    def _stream_fd_sha256(fd: int, *, max_bytes: int) -> Tuple[int, str]:
        hasher = hashlib.sha256()
        total = 0
        os.lseek(fd, 0, os.SEEK_SET)
        while True:
            piece = os.read(fd, 256 * 1024)
            if not piece:
                break
            total += len(piece)
            if total > max_bytes:
                raise ValueError('cloudfs-file-exceeds-limit')
            hasher.update(piece)
        return total, hasher.hexdigest()

    def probe(self, conn: StorageConnectionSpec) -> Dict[str, Any]:
        started = time.monotonic()
        try:
            root = self._resolve_root(conn)
            fd = os.open(str(root), os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
            os.close(fd)
            return {
                'ok': True,
                'status_code': 200,
                'latency_ms': int((time.monotonic() - started) * 1000),
                'supports_atomic_replace': conn.supports_atomic_replace,
                'supports_exclusive_lock': conn.supports_exclusive_lock,
                'checked_at': time.time(),
                'error': None,
            }
        except (PermissionError, OSError) as exc:
            return {
                'ok': False,
                'status_code': None,
                'latency_ms': int((time.monotonic() - started) * 1000),
                'supports_atomic_replace': conn.supports_atomic_replace,
                'supports_exclusive_lock': conn.supports_exclusive_lock,
                'checked_at': time.time(),
                'error': str(exc)[:120],
            }

    def list_entries(
        self,
        conn: StorageConnectionSpec,
        *,
        bucket: Optional[str] = None,
        prefix: str = '',
    ) -> List[Dict[str, Any]]:
        if not conn.can_read():
            raise PermissionError('storage-connection-read-forbidden')
        root = self._resolve_root(conn)
        rel = self._check_subpath_allowed(conn, prefix)
        if not rel and conn.allowed_subpaths and conn.allowed_subpaths[0]:
            rel = conn.allowed_subpaths[0]
        parts = [p for p in rel.split('/') if p]
        try:
            dir_fd = self._open_parent_dir_fd(root, parts, create_missing=False)
        except FileNotFoundError:
            return []
        try:
            entries: List[Dict[str, Any]] = []
            for name in sorted(os.listdir(dir_fd)):
                if name.startswith('.veronica_'):
                    continue
                try:
                    st = os.lstat(name, dir_fd=dir_fd)
                except OSError:
                    continue
                if stat.S_ISLNK(st.st_mode):
                    continue  # Never expose symlinks
                if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
                    continue
                full_rel = f'{rel}/{name}' if rel else name
                if not _prefix_allowed(full_rel, conn.allowed_subpaths):
                    continue
                entries.append({
                    'name': name,
                    'path': full_rel,
                    'is_dir': stat.S_ISDIR(st.st_mode),
                    'size': int(st.st_size) if stat.S_ISREG(st.st_mode) else 0,
                })
            return entries
        finally:
            os.close(dir_fd)

    def read_snapshot(
        self,
        conn: StorageConnectionSpec,
        source: PreviewSource,
        *,
        max_bytes: int,
    ) -> SourceSnapshot:
        if source.kind != 'cloud_fs':
            raise PreviewContractError('storage-source-kind-mismatch')
        if not conn.can_read():
            raise PermissionError('storage-connection-read-forbidden')
        root = self._resolve_root(conn)
        rel = self._check_subpath_allowed(conn, source.relative_path or '')
        if not rel:
            raise PreviewContractError('cloudfs-empty-relative-path')
        parts = rel.split('/')
        parent_fd = self._open_parent_dir_fd(root, parts[:-1], create_missing=False)
        try:
            open_flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
            try:
                file_fd = os.open(parts[-1], open_flags, dir_fd=parent_fd)
            except FileNotFoundError:
                raise StorageNotFoundError('cloudfs-file-not-found') from None
            except OSError as exc:
                raise PermissionError(f'cloudfs-open-rejected:{exc.errno}') from None
            try:
                st_before = os.fstat(file_fd)
                if not stat.S_ISREG(st_before.st_mode):
                    raise PermissionError('cloudfs-non-regular-file-rejected')
                if st_before.st_size > max_bytes:
                    raise ValueError('preview-file-exceeds-policy-limit')

                # Small files (<= 2 MiB): read directly into raw_bytes
                if st_before.st_size <= HARD_MAX_INLINE_BYTES:
                    with os.fdopen(file_fd, 'rb', closefd=False) as fp:
                        data = fp.read(HARD_MAX_INLINE_BYTES + 1)
                    if len(data) > max_bytes:
                        raise ValueError('preview-file-exceeds-policy-limit')
                    st_after = os.fstat(file_fd)
                    if (
                        st_after.st_dev != st_before.st_dev
                        or st_after.st_ino != st_before.st_ino
                        or st_after.st_mtime_ns != st_before.st_mtime_ns
                        or st_after.st_ctime_ns != st_before.st_ctime_ns
                        or st_after.st_size != len(data)
                    ):
                        raise ValueError('source_changed')
                    digest = hashlib.sha256(data).hexdigest()
                    vt = self._stat_version_token(st_after, digest)
                    os.close(file_fd)
                    file_fd = -1
                    return SourceSnapshot(
                        source=PreviewSource(
                            kind='cloud_fs',
                            tenant_id=conn.tenant_id,
                            connection_id=conn.connection_id,
                            relative_path=rel,
                        ),
                        filename=parts[-1],
                        declared_mime=None,
                        byte_length=len(data),
                        version_token=vt,
                        sha256=digest,
                        raw_bytes=data,
                        truncated=False,
                        supports_in_place_write=conn.can_overwrite(),
                        immutable_source=False,
                        metadata={'relative_path': rel, 'ino': st_after.st_ino},
                    )

                # Large files (> 2 MiB): keep fd pinned until stream finishes, compute verified SHA-256
                # on the pinned fd so Verified Ingest Cache can hit without re-encrypting chunks AND
                # same-metadata-different-content never collides!
                head_bytes = os.pread(file_fd, 65536, 0)
                streamed_len, streamed_sha = self._stream_fd_sha256(file_fd, max_bytes=max_bytes)
                st_hashed = os.fstat(file_fd)
                if (
                    st_hashed.st_dev != st_before.st_dev
                    or st_hashed.st_ino != st_before.st_ino
                    or st_hashed.st_mtime_ns != st_before.st_mtime_ns
                    or st_hashed.st_ctime_ns != st_before.st_ctime_ns
                    or st_hashed.st_size != st_before.st_size
                    or streamed_len != st_before.st_size
                ):
                    raise ValueError('source_changed')
                os.lseek(file_fd, 0, os.SEEK_SET)
                fd_holder = {'fd': file_fd}
                file_fd = -1

                def _close_fd() -> None:
                    f = fd_holder['fd']
                    if f >= 0:
                        fd_holder['fd'] = -1
                        try:
                            os.close(f)
                        except OSError:
                            pass

                def _verify_after_eof() -> None:
                    f = fd_holder['fd']
                    if f < 0:
                        raise ValueError('source_changed')
                    st_after = os.fstat(f)
                    if (
                        st_after.st_dev != st_before.st_dev
                        or st_after.st_ino != st_before.st_ino
                        or st_after.st_mtime_ns != st_before.st_mtime_ns
                        or st_after.st_ctime_ns != st_before.st_ctime_ns
                        or st_after.st_size != st_before.st_size
                    ):
                        raise ValueError('source_changed')

                def _open_stream() -> Iterator[bytes]:
                    f = fd_holder['fd']
                    if f < 0:
                        raise ValueError('source_changed')
                    os.lseek(f, 0, os.SEEK_SET)
                    while True:
                        piece = os.read(f, 256 * 1024)
                        if not piece:
                            break
                        yield piece
                    # Keep FD open for finalize_check's verify_after_eof(); StreamedSourceHandle.close() owns closing.

                # Pre-EOF identity token (upgraded by PreviewService using verified SHA-256 to match CAS `_stat_version_token` — P1-01)
                pre_vt = f'fs-pending:{st_before.st_dev}:{st_before.st_ino}:{st_before.st_mtime_ns}:{st_before.st_size}'
                return SourceSnapshot(
                    source=PreviewSource(
                        kind='cloud_fs',
                        tenant_id=conn.tenant_id,
                        connection_id=conn.connection_id,
                        relative_path=rel,
                    ),
                    filename=parts[-1],
                    declared_mime=None,
                    byte_length=int(st_before.st_size),
                    version_token=pre_vt,
                    sha256=streamed_sha,
                    raw_bytes=None,
                    stream_handle=StreamedSourceHandle(
                        total_bytes=int(st_before.st_size),
                        header_bytes=head_bytes,
                        stream_factory=_open_stream,
                        verify_after_eof=_verify_after_eof,
                        close_fn=_close_fd,
                    ),
                    truncated=False,
                    supports_in_place_write=conn.can_overwrite(),
                    immutable_source=False,
                    metadata={'relative_path': rel, 'ino': st_before.st_ino, 'streamed': True},
                )
            finally:
                if file_fd >= 0:
                    os.close(file_fd)
        finally:
            os.close(parent_fd)

    def write_conditional(
        self,
        conn: StorageConnectionSpec,
        source: PreviewSource,
        data: bytes,
        *,
        expected_version_token: Optional[str],
        create_only: bool = False,
        content_type: str = 'application/octet-stream',
    ) -> Dict[str, Any]:
        if source.kind != 'cloud_fs':
            raise PreviewContractError('storage-source-kind-mismatch')
        if create_only:
            if not conn.can_create_copy():
                raise PermissionError('storage-connection-create-forbidden')
        else:
            if not conn.can_overwrite():
                raise PermissionError('cloudfs-atomic-overwrite-unsupported')
            if not expected_version_token:
                raise StoragePreconditionRequiredError('cloudfs-overwrite-requires-baseline-version')

        root = self._resolve_root(conn)
        rel = self._check_subpath_allowed(conn, source.relative_path or '')
        if not rel:
            raise PreviewContractError('cloudfs-empty-relative-path')
        parts = rel.split('/')
        parent_fd = self._open_parent_dir_fd(root, parts[:-1], create_missing=create_only)
        lock_fd = -1
        tmp_name = f'.veronica_tmp_{uuid4().hex}'
        try:
            lock_flags = os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0)
            lock_fd = os.open('.veronica_write.lock', lock_flags, 0o600, dir_fd=parent_fd)
            fcntl.flock(lock_fd, fcntl.LOCK_EX)

            target_name = parts[-1]
            # Re-verify target identity and version inside exclusive lock
            if create_only:
                try:
                    os.lstat(target_name, dir_fd=parent_fd)
                    raise StorageConflictError('cloudfs-target-already-exists', status_code=409)
                except FileNotFoundError:
                    pass
            else:
                try:
                    chk_fd = os.open(
                        target_name,
                        os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0),
                        dir_fd=parent_fd,
                    )
                except FileNotFoundError:
                    raise StorageConflictError('cloudfs-target-deleted', status_code=412) from None
                try:
                    st = os.fstat(chk_fd)
                    if not stat.S_ISREG(st.st_mode):
                        raise PermissionError('cloudfs-non-regular-file-rejected')
                    if st.st_size > MAX_CLOUDFS_CAS_RECHECK_BYTES:
                        raise StorageConflictError('cloudfs-cas-target-exceeds-recheck-limit', status_code=412)
                    try:
                        _, existing_sha = self._stream_fd_sha256(chk_fd, max_bytes=MAX_CLOUDFS_CAS_RECHECK_BYTES)
                    except ValueError as exc:
                        raise StorageConflictError('cloudfs-cas-target-exceeds-recheck-limit', status_code=412) from exc
                    actual_vt = self._stat_version_token(st, existing_sha)
                finally:
                    os.close(chk_fd)
                if actual_vt != expected_version_token:
                    raise StorageConflictError('cloudfs-cas-version-mismatch', status_code=412)

            # Write & fsync same-directory O_EXCL temp file first for both create_only and overwrite
            tmp_fd = os.open(
                tmp_name,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_NOFOLLOW', 0),
                0o640,
                dir_fd=parent_fd,
            )
            try:
                with os.fdopen(tmp_fd, 'wb', closefd=False) as fp:
                    fp.write(data)
                    fp.flush()
                    os.fsync(tmp_fd)
            except BaseException:
                os.close(tmp_fd)
                try:
                    os.unlink(tmp_name, dir_fd=parent_fd)
                except OSError:
                    pass
                raise
            os.close(tmp_fd)

            if create_only:
                # Atomic non-overwriting publish via hard-link + unlink temp + parent fsync
                try:
                    os.link(tmp_name, target_name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
                except FileExistsError:
                    try:
                        os.unlink(tmp_name, dir_fd=parent_fd)
                    except OSError:
                        pass
                    raise StorageConflictError('cloudfs-target-already-exists', status_code=409) from None
                except BaseException:
                    try:
                        os.unlink(tmp_name, dir_fd=parent_fd)
                    except OSError:
                        pass
                    raise
                os.unlink(tmp_name, dir_fd=parent_fd)
                os.fsync(parent_fd)
                new_st = os.lstat(target_name, dir_fd=parent_fd)
            else:
                try:
                    os.replace(tmp_name, target_name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
                except BaseException:
                    try:
                        os.unlink(tmp_name, dir_fd=parent_fd)
                    except OSError:
                        pass
                    raise
                os.fsync(parent_fd)
                new_st = os.lstat(target_name, dir_fd=parent_fd)

            digest = hashlib.sha256(data).hexdigest()
            return {
                'version_token': self._stat_version_token(new_st, digest),
                'sha256': digest,
                'byte_length': len(data),
                'relative_path': rel,
            }
        finally:
            if lock_fd >= 0:
                try:
                    fcntl.flock(lock_fd, fcntl.LOCK_UN)
                finally:
                    os.close(lock_fd)
            os.close(parent_fd)


def _build_default_storage_protocol_registry() -> StorageProtocolRegistry:
    registry = StorageProtocolRegistry()
    for prov, supports_cond, supports_create, notes in (
        ('s3', True, True, 'AWS S3 SigV4 with native If-Match / If-None-Match conditional writes'),
        ('minio', True, True, 'MinIO S3-compatible SigV4 with native If-Match / If-None-Match conditional writes'),
        ('s3_compatible', True, True, 'S3-compatible SigV4 with native If-Match / If-None-Match conditional writes'),
        ('oss', False, False, 'Alibaba Cloud OSS fail-closed on unverified conditional overwrite/create (P1-21)'),
    ):
        registry.register_descriptor(
            StorageProtocolDescriptor(
                provider=prov,
                backend_kind='object_storage',
                auth_scheme='s3_sigv4',
                supports_conditional_write_default=supports_cond,
                supports_create_only_default=supports_create,
                supports_native_versioning=True,
                adapter_factory=ObjectStorageAdapter,
                notes=notes,
            )
        )
    registry.register_descriptor(
        StorageProtocolDescriptor(
            provider='gcs',
            backend_kind='object_storage',
            auth_scheme='gcs_bearer',
            supports_conditional_write_default=True,
            supports_create_only_default=True,
            supports_native_versioning=True,
            adapter_factory=ObjectStorageAdapter,
            notes='Google Cloud Storage JSON API with ifGenerationMatch conditional writes',
        )
    )
    for prov, notes in (
        ('nfs', 'POSIX NFS mount with dirfd O_NOFOLLOW and flock/fsync atomic replace'),
        ('efs', 'POSIX EFS mount with dirfd O_NOFOLLOW and flock/fsync atomic replace'),
        ('cfs', 'POSIX CFS mount with dirfd O_NOFOLLOW and flock/fsync atomic replace'),
        ('managed_drive', 'Managed Cloud FS mount with dirfd O_NOFOLLOW and flock/fsync atomic replace'),
        ('local_fixture', 'Local test fixture Cloud FS mount with dirfd O_NOFOLLOW'),
    ):
        registry.register_descriptor(
            StorageProtocolDescriptor(
                provider=prov,
                backend_kind='cloud_fs',
                auth_scheme='posix_fd',
                supports_conditional_write_default=True,
                supports_create_only_default=True,
                supports_native_versioning=False,
                adapter_factory=CloudFsAdapter,
                notes=notes,
            )
        )
    return registry


DEFAULT_STORAGE_PROTOCOL_REGISTRY: StorageProtocolRegistry = _build_default_storage_protocol_registry()


def get_storage_protocol_registry() -> StorageProtocolRegistry:
    """Return the contract-whitelist-governed storage protocol registry."""
    return DEFAULT_STORAGE_PROTOCOL_REGISTRY


def resolve_storage_protocol_descriptor(provider: str) -> Optional[StorageProtocolDescriptor]:
    return DEFAULT_STORAGE_PROTOCOL_REGISTRY.get(provider)
