#!/usr/bin/env python3
"""Single-use, fail-closed OpenTelemetry Collector admission helper.

The module is inert on import.  Network and child-process operations are only
reachable through ``main --run`` after the reviewed policy and repository
preconditions have been checked.
"""

import argparse
import errno
import hashlib
import http.client
import io
import json
import os
import posixpath
import re
import selectors
import signal
import ssl
import stat
import struct
import subprocess
import sys
import tarfile
import time
from pathlib import Path
from urllib.parse import parse_qsl, quote, unquote, urljoin, urlsplit, urlunsplit


SCHEMA = "veronica-f6-t7-request-policy-v1"
BUNDLE_SCHEMA = "veronica-official-evidence-bundle-v1"
MANIFEST_SCHEMA = "veronica-f6-t7-evidence-manifest-v1"
ATTEMPT_SCHEMA = "veronica-f6-t7-attempt-started-v1"
ADMISSION_SCHEMA = "veronica-f6-t7-admission-success-v1"
PREEXECUTION_SCHEMA = "veronica-f6-t7-preexecution-outcome-v1"
READ_CHUNK = 65536
ATTEMPT_MAX_BYTES = 65536
MACHO_COMMAND_BYTES_MAX = 16 * 1024 * 1024
SENSITIVE_QUERY_KEYS = {
    "access_token", "api_key", "apikey", "auth", "authorization",
    "key", "password", "secret", "token",
}
PROXY_AND_CREDENTIAL_ENV = {
    "ALL_PROXY", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
    "all_proxy", "https_proxy", "http_proxy", "no_proxy",
    "NETRC", "GITHUB_TOKEN", "GH_TOKEN", "SSL_CERT_FILE", "SSL_CERT_DIR",
    "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE",
}
EXECUTION_BASELINE = "7098a3ce14478f21868ca61da6a27aab78a12cee"
UPSTREAM_LOCKS = {
    "feasibility/tf00/CANDIDATES.md": "fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4",
    "feasibility/tf00/README.md": "09751a9e8aa985750ab886d5c619e2f205dce5de11a95d5689cecceb88d4d303",
    "feasibility/tf00/environment_probe.py": "cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca",
    "feasibility/tf00/runner.py": "94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323",
    "feasibility/tf00/tests/test_baseline.py": "7988df3392071395b394e97406b0ac2bd7d1f572ed10b9fc48a1d8a9157984b6",
    "feasibility/tf00/verify_baseline.py": "bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4",
    "plans/TF00_F6_T7_OBSERVABILITY_READINESS.md": "cf10354a03a8827528806badc270e145956324214856bba19fc7207dcf561b83",
    "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/ACCEPTANCE_RECORD": "ab132fb5b578214885ebcfa7f58caa8e2730bdaa47620f9bfeb4bb88d92276fd",
}
GATE_A_PATHS = {
    "feasibility/tf00/f6_t7_admission_v1/README.md",
    "feasibility/tf00/f6_t7_admission_v1/REQUEST_POLICY.json",
    "feasibility/tf00/f6_t7_admission_v1/admit_collector.py",
    "feasibility/tf00/f6_t7_admission_v1/verify_admission_tool.py",
    "feasibility/tf00/f6_t7_admission_v1/tests/test_admit_collector.py",
}
PROJECT_CONTROL_PATHS = {
    "STATUS.md",
    "plans/README.md",
    "plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md",
    "plans/TF00_F6_T7_ARTIFACT_ADMISSION_OFFLINE_CANDIDATE.md",
}


class AdmissionFailure(Exception):
    def __init__(self, reason, message, facts=None):
        super().__init__(message)
        self.reason = reason
        self.message = message
        self.facts = dict(facts or {})


class PartialReadError(Exception):
    def __init__(self, cause, body, digest, size):
        super().__init__(str(cause))
        self.cause = cause
        self.body = body
        self.digest = digest
        self.size = size


def _duplicate_key(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: %s" % key)
        result[key] = value
    return result


def strict_json_bytes(data):
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("strict_json_bytes requires bytes")
    text = bytes(data).decode("utf-8")
    value = json.loads(text, object_pairs_hook=_duplicate_key)
    return value


def canonical_json(value):
    return (json.dumps(value, ensure_ascii=True, separators=(",", ":"),
                       sort_keys=True) + "\n").encode("utf-8")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    size = 0
    with open(str(path), "rb") as stream:
        while True:
            chunk = stream.read(READ_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def evidence_url_fields(url):
    """Keep canonical origin/path while digesting ephemeral signed queries."""
    parts = urlsplit(url)
    fields = {
        "url": urlunsplit((parts.scheme, parts.netloc, parts.path, "", "")),
        "url_query_names": sorted(key for key, _value in
                                  parse_qsl(parts.query, keep_blank_values=True)),
        "url_query_sha256": sha256_bytes(parts.query.encode("utf-8")) if parts.query else None,
    }
    return fields


def require_regular(path):
    info = os.lstat(str(path))
    if not stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):
        raise ValueError("not a regular non-symlink file: %s" % path)
    return info


def verify_execution_locks(project_root, review_manifest_path,
                           expected_manifest_sha256):
    if not re.fullmatch(r"[0-9a-f]{64}", expected_manifest_sha256 or ""):
        raise ValueError("review manifest digest is not exact")
    manifest_path = Path(review_manifest_path)
    require_regular(manifest_path)
    manifest_bytes = manifest_path.read_bytes()
    if sha256_bytes(manifest_bytes) != expected_manifest_sha256:
        raise ValueError("review manifest digest mismatch")
    manifest = strict_json_bytes(manifest_bytes)
    if set(manifest) != {"execution_baseline", "files", "schema", "upstream"}:
        raise ValueError("review manifest schema keys drift")
    if manifest["schema"] != "veronica-f6-t7-gate-a-review-v2":
        raise ValueError("review manifest schema drift")
    if manifest["execution_baseline"] != EXECUTION_BASELINE:
        raise ValueError("execution baseline drift")
    file_records = manifest["files"]
    if not isinstance(file_records, list):
        raise ValueError("review manifest files is not a list")
    by_path = {}
    for record in file_records:
        if (not isinstance(record, dict) or
                set(record) != {"bytes", "path", "sha256"}):
            raise ValueError("review manifest file record drift")
        if record["path"] in by_path:
            raise ValueError("duplicate review manifest path")
        by_path[record["path"]] = record
    if set(by_path) != GATE_A_PATHS:
        raise ValueError("reviewed Gate A path set drift")
    for relative, record in by_path.items():
        path = Path(project_root) / relative
        require_regular(path)
        digest, size = sha256_file(path)
        if digest != record["sha256"] or size != record["bytes"]:
            raise ValueError("reviewed Gate A bytes drift: %s" % relative)
    if manifest["upstream"] != UPSTREAM_LOCKS:
        raise ValueError("review manifest upstream set drift")
    for relative, expected in UPSTREAM_LOCKS.items():
        path = Path(project_root) / relative
        require_regular(path)
        if sha256_file(path)[0] != expected:
            raise ValueError("upstream input drift: %s" % relative)
    acceptance = (Path(project_root) /
                  "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/"
                  "ACCEPTANCE_RECORD").read_text(encoding="utf-8")
    for required in (
        "acceptance_record_id: acc91327-c65a-45dd-a99b-c8e9f7ce74d0",
        "decision: accepted",
        "blueprint_revision_id: veronica-blueprint-kernel-v1-revision-0024",
        "blueprint_digest: sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
        "declared_record_digest: sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332",
    ):
        if required not in acceptance:
            raise ValueError("r24 acceptance binding drift")
    return manifest


def _current_project_control_record(text):
    marker = "`CurrentF6T7ArtifactAdmissionOfflineCandidate="
    if text.count(marker) != 1:
        raise ValueError("ProjectControl current tuple is not unique")
    start = text.index(marker) + 1
    end = text.index("`", start)
    tuple_text = text[start:end]
    detail_marker = "`PlanInput=f6-t7-observability-readiness-accepted-v1;"
    detail_start = text.find(detail_marker, end)
    if detail_start < 0:
        raise ValueError("ProjectControl current detail is absent")
    detail_start += 1
    detail_end = text.index("`", detail_start)
    return tuple_text, text[detail_start:detail_end]


def verify_project_control_locks(project_root, manifest_path,
                                 expected_manifest_sha256,
                                 gate_a_manifest_sha256):
    if not re.fullmatch(r"[0-9a-f]{64}", expected_manifest_sha256 or ""):
        raise ValueError("ProjectControl manifest digest is not exact")
    path = Path(manifest_path)
    require_regular(path)
    data = path.read_bytes()
    if sha256_bytes(data) != expected_manifest_sha256:
        raise ValueError("ProjectControl manifest digest mismatch")
    manifest = strict_json_bytes(data)
    if set(manifest) != {"files", "gate_a_review_manifest_sha256", "schema"}:
        raise ValueError("ProjectControl manifest schema keys drift")
    if manifest["schema"] != "veronica-f6-t7-project-control-execution-lock-v1":
        raise ValueError("ProjectControl manifest schema drift")
    if manifest["gate_a_review_manifest_sha256"] != gate_a_manifest_sha256:
        raise ValueError("ProjectControl manifest Gate A binding drift")
    records = manifest["files"]
    if not isinstance(records, list):
        raise ValueError("ProjectControl file records are not a list")
    by_path = {}
    for record in records:
        if (not isinstance(record, dict) or
                set(record) != {"bytes", "path", "sha256"} or
                record["path"] in by_path):
            raise ValueError("ProjectControl file record drift")
        by_path[record["path"]] = record
    if set(by_path) != PROJECT_CONTROL_PATHS:
        raise ValueError("ProjectControl path set drift")
    current = []
    for relative, record in by_path.items():
        file_path = Path(project_root) / relative
        require_regular(file_path)
        digest, size = sha256_file(file_path)
        if digest != record["sha256"] or size != record["bytes"]:
            raise ValueError("ProjectControl bytes drift: %s" % relative)
        current.append(_current_project_control_record(
            file_path.read_text(encoding="utf-8")
        ))
    if any(value != current[0] for value in current[1:]):
        raise ValueError("ProjectControl readers disagree")
    tuple_text, detail = current[0]
    expected_tuple = (
        "CurrentF6T7ArtifactAdmissionOfflineCandidate="
        "{f6-t7-artifact-admission-offline-candidate, in_progress, "
        "gate-b-single-bounded-attempt, four-path-ProjectControl-plus-five-static}; "
        "token=f6-t7-artifact-admission-offline-candidate-action1-gate-b-v1"
    )
    if tuple_text != expected_tuple:
        raise ValueError("ProjectControl execution tuple is not exact")
    required = (
        "CurrentGate=Gate-B",
        "GateAReviewState=passed",
        "GateAFinalReviewCounts=0/0/0",
        "GateAFinalCandidateManifestSHA256=sha256:%s" % gate_a_manifest_sha256,
        "ProjectControlExecutionLock=external-manifest-required",
        "NetworkAuthorization=consumed-single-attempt",
        "NoRetry=true",
    )
    if any(detail.count(value) != 1 for value in required):
        raise ValueError("ProjectControl Gate B authorization is not exact")
    return manifest


def load_policy(path):
    require_regular(path)
    policy = strict_json_bytes(Path(path).read_bytes())
    if policy.get("schema") != SCHEMA:
        raise ValueError("unexpected policy schema")
    required = {
        "allowed_https", "archive", "artifact", "caps", "child_process",
        "headers", "http", "publication", "reason_codes", "seed_urls",
    }
    if set(policy) != required | {"schema"}:
        raise ValueError("policy top-level keys are not exact")
    if policy["publication"]["attempt_id"] != "admission-run-1":
        raise ValueError("attempt id is not exact")
    if policy["publication"]["scratch_root"] != "/tmp/veronica-tf00-f6-t7-v1":
        raise ValueError("scratch root is not exact")
    if policy["publication"]["temp_suffix"] != ".tmp-admission-run-1":
        raise ValueError("temp suffix is not exact")
    if policy["http"]["max_redirects"] != 2:
        raise ValueError("redirect limit drift")
    if len(policy["seed_urls"]) != 1:
        raise ValueError("seed URL count drift")
    for value in (
        policy["caps"]["artifact_bytes"],
        policy["caps"]["evidence_body_bytes"],
        policy["caps"]["metadata_response_bytes"],
        policy["caps"]["total_transfer_bytes"],
        policy["archive"]["max_expanded_bytes"],
        policy["archive"]["max_members"],
    ):
        if type(value) is not int or value <= 0:
            raise ValueError("policy cap is not a positive integer")
    return policy


def sanitize_environment():
    removed = {}
    for name in sorted(PROXY_AND_CREDENTIAL_ENV):
        if name in os.environ:
            removed[name] = "removed"
            del os.environ[name]
    return removed


def validate_https_url(url, policy):
    if not isinstance(url, str) or not url:
        raise AdmissionFailure("acquisition-unknown", "URL is empty or non-string")
    parts = urlsplit(url)
    if parts.scheme.lower() != "https":
        raise AdmissionFailure("acquisition-unknown", "non-HTTPS URL rejected")
    if parts.username is not None or parts.password is not None:
        raise AdmissionFailure("acquisition-unknown", "URL credentials rejected")
    if parts.fragment:
        raise AdmissionFailure("acquisition-unknown", "URL fragment rejected")
    try:
        port = parts.port
    except ValueError:
        raise AdmissionFailure("acquisition-unknown", "invalid URL port")
    if port not in (None, 443):
        raise AdmissionFailure("acquisition-unknown", "non-443 URL port rejected")
    host = (parts.hostname or "").lower().rstrip(".")
    prefixes = policy["allowed_https"].get(host)
    if not prefixes:
        raise AdmissionFailure("acquisition-unknown", "URL host is not allowlisted")
    raw_path = parts.path or "/"
    if "%" in raw_path:
        raise AdmissionFailure("acquisition-unknown", "percent-encoded URL path rejected")
    decoded = unquote(raw_path)
    if "\x00" in decoded or "\\" in decoded:
        raise AdmissionFailure("acquisition-unknown", "unsafe URL path")
    segments = decoded.split("/")
    if any(segment in (".", "..") for segment in segments):
        raise AdmissionFailure("acquisition-unknown", "dot URL segment rejected")
    normalized = posixpath.normpath(decoded)
    if not normalized.startswith("/"):
        normalized = "/" + normalized
    if decoded.endswith("/") and not normalized.endswith("/"):
        normalized += "/"
    if not any(normalized.startswith(prefix) for prefix in prefixes):
        raise AdmissionFailure("acquisition-unknown", "URL path is not allowlisted")
    for key, _value in parse_qsl(parts.query, keep_blank_values=True):
        if key.lower() in SENSITIVE_QUERY_KEYS:
            raise AdmissionFailure("acquisition-unknown", "credential-like query rejected")
    netloc = host
    if unquote(decoded) != decoded:
        raise AdmissionFailure("acquisition-unknown", "multiply encoded URL path rejected")
    return urlunsplit(("https", netloc, quote(normalized, safe="/:@-._~"),
                       parts.query, ""))


class RawHTTPSResponse:
    def __init__(self, connection, response, peer_cert_der, deadline, clock):
        self.connection = connection
        self.response = response
        self.status = response.status
        self.headers = list(response.getheaders())
        self.peer_cert_der = peer_cert_der
        self.deadline = deadline
        self.clock = clock
        self.closed = False

    def read(self, count):
        remaining = self.deadline - self.clock()
        if remaining <= 0:
            raise TimeoutError("absolute request deadline exceeded")
        if self.connection.sock is not None:
            self.connection.sock.settimeout(remaining)
        return self.response.read(count)

    def close(self):
        if self.closed:
            return
        try:
            self.response.close()
        finally:
            self.connection.close()
            self.closed = True


class DirectHTTPSTransport:
    def __init__(self):
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        self.context.check_hostname = True
        self.context.verify_mode = ssl.CERT_REQUIRED
        self.context.load_default_certs(ssl.Purpose.SERVER_AUTH)

    def open(self, url, headers, deadline, clock):
        parts = urlsplit(url)
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError("absolute request deadline exceeded")
        connection = http.client.HTTPSConnection(
            parts.hostname, port=443, timeout=remaining, context=self.context
        )
        target = parts.path or "/"
        if parts.query:
            target += "?" + parts.query
        response = None
        try:
            connection.request("GET", target, headers=dict(headers))
            remaining = deadline - clock()
            if remaining <= 0:
                raise TimeoutError("absolute request deadline exceeded")
            if connection.sock is not None:
                connection.sock.settimeout(remaining)
            response = connection.getresponse()
            sock = connection.sock
            peer = sock.getpeercert(binary_form=True) if sock is not None else None
            if not peer:
                raise AdmissionFailure("acquisition-unknown",
                                       "peer certificate unavailable")
            return RawHTTPSResponse(connection, response, peer, deadline, clock)
        except Exception as cause:
            cleanup_errors = []
            if response is not None:
                try:
                    response.close()
                except Exception as exc:
                    cleanup_errors.append(type(exc).__name__)
            try:
                connection.close()
            except Exception as exc:
                cleanup_errors.append(type(exc).__name__)
            if cleanup_errors:
                raise AdmissionFailure(
                    "cleanup-unproven",
                    "HTTPS setup cleanup unproven: %s" % ",".join(cleanup_errors),
                ) from cause
            raise


class EvidenceLedger:
    def __init__(self, body_cap, overflow_root=None):
        self.body_cap = body_cap
        self.body_total = 0
        self.entries = []
        self.overflow_root = Path(overflow_root) if overflow_root is not None else None

    def _retain_cap_trigger(self, url, status, content_type, headers,
                            peer_cert_der, body):
        if self.overflow_root is None:
            raise AdmissionFailure(
                "evidence-bundle-incomplete",
                "official evidence body cap exceeded without retained trigger",
                facts={"body_sha256": sha256_bytes(body), "body_size": len(body),
                       "url": evidence_url_fields(url)["url"]},
            )
        try:
            if not self.overflow_root.exists():
                self.overflow_root.mkdir(mode=0o700)
                _fsync_directory(self.overflow_root.parent)
            root_info = os.lstat(str(self.overflow_root))
            if (not stat.S_ISDIR(root_info.st_mode) or
                    stat.S_ISLNK(root_info.st_mode) or
                    root_info.st_uid != os.getuid()):
                raise OSError("unsafe evidence overflow root")
            target = self.overflow_root / ("official-response-%04d.bin" % len(self.entries))
            with open(str(target), "xb") as stream:
                stream.write(body)
                stream.flush()
                os.fsync(stream.fileno())
            _fsync_directory(self.overflow_root)
        except Exception as exc:
            raise AdmissionFailure(
                "cleanup-unproven",
                "evidence cap trigger retention failed: %s" % type(exc).__name__,
            )
        digest = sha256_bytes(body)
        self.add_external(url, status, content_type, headers, peer_cert_der,
                          target, digest, len(body))
        raise AdmissionFailure(
            "evidence-bundle-incomplete",
            "official evidence body cap exceeded",
            facts={"body_external": str(target.relative_to(self.overflow_root.parent)),
                   "body_sha256": digest, "body_size": len(body),
                   "url": evidence_url_fields(url)["url"]},
        )

    def add_inline(self, url, status, content_type, headers, peer_cert_der, body):
        if self.body_total + len(body) > self.body_cap:
            self._retain_cap_trigger(url, status, content_type, headers,
                                     peer_cert_der, body)
        self.body_total += len(body)
        entry = {
            "body": body,
            "body_external": None,
            "body_sha256": sha256_bytes(body),
            "content_type": content_type,
            "headers": headers,
            "peer_certificate_der_sha256": sha256_bytes(peer_cert_der),
            "size": len(body),
            "status": status,
            "tls_hostname_validated": True,
        }
        entry.update(evidence_url_fields(url))
        self.entries.append(entry)

    def add_external(self, url, status, content_type, headers, peer_cert_der,
                     path, digest, size):
        entry = {
            "body": None,
            "body_external": str(path),
            "body_sha256": digest,
            "content_type": content_type,
            "headers": headers,
            "peer_certificate_der_sha256": sha256_bytes(peer_cert_der),
            "size": size,
            "status": status,
            "tls_hostname_validated": True,
        }
        entry.update(evidence_url_fields(url))
        self.entries.append(entry)

    def bundle_bytes(self):
        output = io.BytesIO()
        output.write((BUNDLE_SCHEMA + "\n").encode("ascii"))
        offsets = []
        for index, entry in enumerate(self.entries):
            body = entry["body"]
            header = {key: value for key, value in entry.items() if key != "body"}
            header["index"] = index
            header_bytes = canonical_json(header)
            body_bytes = body if body is not None else b""
            start = output.tell()
            output.write(len(header_bytes).to_bytes(8, "big"))
            output.write(header_bytes)
            output.write(len(body_bytes).to_bytes(8, "big"))
            output.write(body_bytes)
            offsets.append({
                "body_length": len(body_bytes),
                "entry_length": output.tell() - start,
                "index": index,
                "offset": start,
            })
        return output.getvalue(), offsets


def _safe_headers(headers, cap, base_url, policy):
    total = 0
    result = {"header_observations": []}
    redirect_location = None
    location_count = 0
    for name, value in headers:
        if not isinstance(name, str) or not isinstance(value, str):
            failure = AdmissionFailure("acquisition-unknown",
                                       "response header is not text")
            result["header_validation_error"] = "non-text-header"
            return result, None, failure
        lower = name.lower()
        name_bytes = name.encode("utf-8")
        value_bytes = value.encode("utf-8")
        result["header_observations"].append({
            "name": lower,
            "value_bytes": len(value_bytes),
            "value_sha256": sha256_bytes(value_bytes),
        })
        total += len(name_bytes) + len(value_bytes) + 4
        result["header_bytes_observed"] = total
        if total > cap:
            result["header_validation_error"] = "header-cap-exceeded"
            failure = AdmissionFailure(
                "acquisition-unknown", "response headers exceed cap",
                facts={"header_bytes_observed": total, "header_cap": cap},
            )
            return result, None, failure
        if lower in ("set-cookie", "authorization", "proxy-authorization"):
            continue
        if "token" in lower:
            continue
        if lower == "location":
            location_count += 1
            joined = urljoin(base_url, value)
            parts = urlsplit(joined)
            try:
                observed_port = parts.port
            except ValueError:
                observed_port = "invalid"
            result.update({
                "location_has_credentials": (parts.username is not None or
                                               parts.password is not None),
                "location_has_fragment": bool(parts.fragment),
                "location_host": (parts.hostname or "").lower().rstrip("."),
                "location_path_has_percent": "%" in (parts.path or "/"),
                "location_path_sha256": sha256_bytes(
                    (parts.path or "/").encode("utf-8")
                ),
                "location_port": observed_port,
                "location_query_names": sorted(
                    key for key, _item in parse_qsl(parts.query,
                                                    keep_blank_values=True)
                ),
                "location_query_sha256": (sha256_bytes(parts.query.encode("utf-8"))
                                           if parts.query else None),
                "location_scheme": parts.scheme.lower(),
            })
            if location_count != 1:
                result["header_validation_error"] = "duplicate-location"
                return result, None, AdmissionFailure(
                    "acquisition-unknown", "duplicate redirect Location"
                )
            try:
                redirect_location = validate_https_url(joined, policy)
            except AdmissionFailure as exc:
                result["header_validation_error"] = "location-rejected"
                return result, None, AdmissionFailure(
                    exc.reason, exc.message,
                    facts={"location_host": result["location_host"],
                           "location_path_sha256": result["location_path_sha256"],
                           "location_scheme": result["location_scheme"]},
                )
            fields = evidence_url_fields(redirect_location)
            result["location_url"] = fields["url"]
        elif lower in ("content-type", "content-length", "etag", "last-modified",
                       "digest"):
            result[lower] = value
    result["header_validation_error"] = None
    return result, redirect_location, None


class BoundedOfficialClient:
    REDIRECTS = {301, 302, 303, 307, 308}

    def __init__(self, policy, ledger, transport=None, clock=None,
                 network_guard=None):
        self.policy = policy
        self.ledger = ledger
        self.transport = transport or DirectHTTPSTransport()
        self.clock = clock or time.monotonic
        self.started = self.clock()
        self.deadline = self.started + policy["http"]["gate_deadline_seconds"]
        self.requested = set()
        self.total_transfer = 0
        self.network_guard = network_guard

    def _request_deadline(self):
        remaining = self.deadline - self.clock()
        if remaining <= 0:
            raise AdmissionFailure("acquisition-unknown", "Gate B deadline exceeded")
        return self.clock() + min(
            self.policy["http"]["per_request_timeout_seconds"], remaining
        )

    def _read(self, response, cap, sink=None):
        digest = hashlib.sha256()
        size = 0
        body = bytearray() if sink is None else None
        try:
            while True:
                if self.clock() > self.deadline:
                    raise AdmissionFailure("acquisition-unknown", "Gate B deadline exceeded")
                response_remaining = cap - size
                transfer_remaining = (self.policy["caps"]["total_transfer_bytes"] -
                                      self.total_transfer)
                if response_remaining <= 0:
                    raise AdmissionFailure("acquisition-unknown",
                                           "response body cap reached before EOF")
                if transfer_remaining <= 0:
                    raise AdmissionFailure("acquisition-unknown",
                                           "total transfer cap reached before EOF")
                read_size = min(READ_CHUNK, response_remaining, transfer_remaining)
                chunk = response.read(read_size)
                if not chunk:
                    break
                if not isinstance(chunk, bytes):
                    raise AdmissionFailure("acquisition-unknown", "transport returned non-bytes")
                if len(chunk) > read_size:
                    raise AdmissionFailure("acquisition-unknown",
                                           "transport exceeded requested read bound")
                if chunk:
                    digest.update(chunk)
                    if sink is None:
                        body.extend(chunk)
                    else:
                        sink.write(chunk)
                    size += len(chunk)
                self.total_transfer += len(chunk)
        except Exception as exc:
            raise PartialReadError(exc, bytes(body) if body is not None else None,
                                   digest.hexdigest(), size)
        return bytes(body) if body is not None else None, digest.hexdigest(), size

    def _request(self, start_url, cap, external_path=None):
        url = validate_https_url(start_url, self.policy)
        redirects = 0
        while True:
            if url in self.requested:
                raise AdmissionFailure("acquisition-unknown", "canonical URL requested twice")
            self.requested.add(url)
            if self.network_guard is not None:
                self.network_guard()
            request_deadline = self._request_deadline()
            response = self.transport.open(url, self.policy["headers"],
                                           request_deadline, self.clock)
            try:
                safe_headers, redirect_location, header_failure = _safe_headers(
                    response.headers, self.policy["caps"]["header_bytes"],
                    url, self.policy,
                )
                content_type = safe_headers.get("content-type", "")
                if header_failure is not None:
                    try:
                        rejected_body, _digest, _size = self._read(
                            response, self.policy["caps"]["metadata_response_bytes"]
                        )
                    except PartialReadError as exc:
                        self.ledger.add_inline(
                            url, response.status, content_type, safe_headers,
                            response.peer_cert_der, exc.body or b"",
                        )
                        raise AdmissionFailure(
                            "evidence-bundle-incomplete",
                            "rejected-header response body incomplete",
                            facts={"header_failure": header_failure.facts,
                                   "partial_sha256": exc.digest,
                                   "partial_size": exc.size},
                        )
                    self.ledger.add_inline(
                        url, response.status, content_type, safe_headers,
                        response.peer_cert_der, rejected_body,
                    )
                    raise header_failure
                if response.status in self.REDIRECTS:
                    try:
                        redirect_body, _digest, _size = self._read(
                            response, self.policy["caps"]["metadata_response_bytes"]
                        )
                    except PartialReadError as exc:
                        self.ledger.add_inline(url, response.status, content_type,
                                               safe_headers, response.peer_cert_der,
                                               exc.body or b"")
                        raise AdmissionFailure("evidence-bundle-incomplete",
                                               "redirect body incomplete",
                                               facts={"partial_sha256": exc.digest,
                                                      "partial_size": exc.size})
                    self.ledger.add_inline(url, response.status, content_type,
                                           safe_headers, response.peer_cert_der,
                                           redirect_body)
                    if (not redirect_location or
                            redirects >= self.policy["http"]["max_redirects"]):
                        raise AdmissionFailure("acquisition-unknown",
                                               "redirect missing or exceeds limit")
                    url = redirect_location
                    redirects += 1
                    continue
                if response.status < 200 or response.status >= 300:
                    try:
                        body, _digest, _size = self._read(
                            response, self.policy["caps"]["metadata_response_bytes"]
                        )
                    except PartialReadError as exc:
                        self.ledger.add_inline(url, response.status, content_type,
                                               safe_headers, response.peer_cert_der,
                                               exc.body or b"")
                        raise AdmissionFailure("evidence-bundle-incomplete",
                                               "error response body incomplete",
                                               facts={"partial_sha256": exc.digest,
                                                      "partial_size": exc.size})
                    self.ledger.add_inline(url, response.status, content_type,
                                           safe_headers, response.peer_cert_der, body)
                    raise AdmissionFailure("acquisition-unknown",
                                           "official source returned HTTP %d" % response.status)
                if external_path is None:
                    try:
                        body, _digest, _size = self._read(response, cap)
                    except PartialReadError as exc:
                        self.ledger.add_inline(url, response.status, content_type,
                                               safe_headers, response.peer_cert_der,
                                               exc.body or b"")
                        raise AdmissionFailure("evidence-bundle-incomplete",
                                               "metadata response incomplete",
                                               facts={"partial_sha256": exc.digest,
                                                      "partial_size": exc.size})
                    self.ledger.add_inline(url, response.status, content_type,
                                           safe_headers, response.peer_cert_der, body)
                    return body, url
                part = Path(str(external_path) + ".part")
                if part.exists() or part.is_symlink() or Path(external_path).exists():
                    raise AdmissionFailure("acquisition-unknown", "artifact path already exists")
                renamed = False
                try:
                    with open(str(part), "xb") as sink:
                        try:
                            _body, digest, size = self._read(response, cap, sink=sink)
                        except PartialReadError as exc:
                            sink.flush()
                            os.fsync(sink.fileno())
                            partial_evidence = Path(str(external_path) + ".partial-evidence")
                            if partial_evidence.exists() or partial_evidence.is_symlink():
                                raise AdmissionFailure("cleanup-unproven",
                                                       "partial evidence path exists")
                            os.replace(str(part), str(partial_evidence))
                            _fsync_directory(partial_evidence.parent)
                            self.ledger.add_external(
                                url, response.status, content_type, safe_headers,
                                response.peer_cert_der, partial_evidence,
                                exc.digest, exc.size,
                            )
                            raise AdmissionFailure(
                                "evidence-bundle-incomplete",
                                "artifact transfer incomplete",
                                facts={"partial_path": partial_evidence.name,
                                       "partial_sha256": exc.digest,
                                       "partial_size": exc.size},
                            )
                        sink.flush()
                        os.fsync(sink.fileno())
                    os.replace(str(part), str(external_path))
                    renamed = True
                    _fsync_directory(Path(external_path).parent)
                except AdmissionFailure:
                    raise
                except Exception as exc:
                    if renamed:
                        raise AdmissionFailure(
                            "cleanup-unproven",
                            "artifact publication durability unproven: %s" %
                            type(exc).__name__,
                        )
                    try:
                        part.unlink()
                        _fsync_directory(part.parent)
                    except FileNotFoundError:
                        pass
                    except Exception as cleanup_exc:
                        raise AdmissionFailure(
                            "cleanup-unproven",
                            "artifact partial cleanup unproven: %s" %
                            type(cleanup_exc).__name__,
                        ) from exc
                    raise
                self.ledger.add_external(url, response.status, content_type,
                                         safe_headers, response.peer_cert_der,
                                         external_path, digest, size)
                return {"path": str(external_path), "sha256": digest, "size": size,
                        "url": url}
            finally:
                try:
                    response.close()
                except Exception as exc:
                    raise AdmissionFailure("cleanup-unproven",
                                           "HTTPS handle closure unproven: %s" %
                                           type(exc).__name__)

    def get_bytes(self, url):
        return self._request(url, self.policy["caps"]["metadata_response_bytes"])

    def download_artifact(self, url, destination):
        return self._request(url, self.policy["caps"]["artifact_bytes"],
                             external_path=destination)


def _safe_archive_name(name):
    if not isinstance(name, str) or not name or "\x00" in name or "\\" in name:
        raise AdmissionFailure("archive-unsafe", "unsafe archive member name")
    if name.startswith("/"):
        raise AdmissionFailure("archive-unsafe", "absolute archive path")
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise AdmissionFailure("archive-unsafe", "archive dot/empty segment")
    normalized = posixpath.normpath(name)
    if normalized != name.rstrip("/"):
        raise AdmissionFailure("archive-unsafe", "noncanonical archive path")
    return normalized


def safe_extract_tar(archive_path, destination, policy):
    destination = Path(destination)
    destination.mkdir(mode=0o700)
    names = set()
    folded = set()
    count = 0
    expanded = 0
    extracted = []
    try:
        with tarfile.open(str(archive_path), mode="r:gz") as archive:
            for member in archive:
                count += 1
                if count > policy["archive"]["max_members"]:
                    raise AdmissionFailure("archive-unsafe", "archive member cap exceeded")
                name = _safe_archive_name(member.name)
                folded_name = name.casefold()
                if name in names or folded_name in folded:
                    raise AdmissionFailure("archive-unsafe", "duplicate/case-colliding member")
                names.add(name)
                folded.add(folded_name)
                if member.issym() or member.islnk() or member.isdev() or member.isfifo():
                    raise AdmissionFailure("archive-unsafe", "link or special member")
                if member.mode & (stat.S_ISUID | stat.S_ISGID):
                    raise AdmissionFailure("archive-unsafe", "set-id archive member")
                target = destination.joinpath(*name.split("/"))
                if member.isdir():
                    target.mkdir(mode=0o700, parents=True, exist_ok=True)
                    if target.is_symlink() or not target.is_dir():
                        raise AdmissionFailure("archive-unsafe", "directory target is unsafe")
                    continue
                if not member.isfile():
                    raise AdmissionFailure("archive-unsafe", "non-regular archive member")
                expanded += member.size
                if expanded > policy["archive"]["max_expanded_bytes"]:
                    raise AdmissionFailure("archive-unsafe", "expanded archive cap exceeded")
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                source = archive.extractfile(member)
                if source is None:
                    raise AdmissionFailure("archive-unsafe", "regular member has no stream")
                remaining = member.size
                with open(str(target), "xb") as sink:
                    while remaining:
                        chunk = source.read(min(READ_CHUNK, remaining))
                        if not chunk:
                            raise AdmissionFailure("archive-unsafe", "truncated archive member")
                        sink.write(chunk)
                        remaining -= len(chunk)
                    if source.read(1):
                        raise AdmissionFailure("archive-unsafe", "member exceeds declared size")
                    sink.flush()
                    os.fsync(sink.fileno())
                os.chmod(str(target), member.mode & 0o755)
                extracted.append(target)
    except Exception:
        if destination.exists():
            remove_owned_tree(destination)
        raise
    return extracted


def remove_owned_tree(root):
    root = Path(root)
    if root.is_symlink():
        raise AdmissionFailure("cleanup-unproven", "owned root became symlink")
    if not root.exists():
        return
    for directory, dirnames, filenames in os.walk(str(root), topdown=False,
                                                   followlinks=False):
        for filename in filenames:
            path = Path(directory) / filename
            if path.is_symlink() or not path.is_file():
                raise AdmissionFailure("cleanup-unproven", "unexpected owned inode")
            path.unlink()
        for dirname in dirnames:
            path = Path(directory) / dirname
            if path.is_symlink() or not path.is_dir():
                raise AdmissionFailure("cleanup-unproven", "unexpected owned directory")
            path.rmdir()
    root.rmdir()


def parse_checksum(body, artifact_name):
    matches = []
    for raw_line in body.decode("utf-8").splitlines():
        line = raw_line.strip()
        match = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?([^\s]+)", line)
        if match and match.group(2) == artifact_name:
            matches.append(match.group(1).lower())
    if len(matches) != 1:
        raise AdmissionFailure("checksum-unverified", "exact artifact checksum not unique")
    return matches[0]


def sbom_binds_artifact(body, artifact_name, artifact_digest):
    """Parse SPDX/CycloneDX JSON and require an exact SHA-256 relationship."""
    try:
        document = strict_json_bytes(body)
    except Exception:
        return False
    if not isinstance(document, dict):
        return False
    bindings = []
    if isinstance(document.get("spdxVersion"), str):
        for collection in (document.get("packages", []), document.get("files", [])):
            if not isinstance(collection, list):
                return False
            for item in collection:
                if not isinstance(item, dict):
                    return False
                names = []
                digests = []
                for key in ("name", "fileName", "packageFileName"):
                    if isinstance(item.get(key), str):
                        names.append(item[key])
                checksums = item.get("checksums", [])
                if not isinstance(checksums, list):
                    return False
                for checksum in checksums:
                    if (isinstance(checksum, dict) and
                            str(checksum.get("algorithm", "")).upper().replace("-", "") == "SHA256" and
                            isinstance(checksum.get("checksumValue"), str)):
                        digests.append(checksum["checksumValue"].lower())
                bindings.append((names, digests))
    elif document.get("bomFormat") == "CycloneDX":
        components = document.get("components", [])
        if not isinstance(components, list):
            return False
        for item in components:
            if not isinstance(item, dict):
                return False
            names = []
            digests = []
            if isinstance(item.get("name"), str):
                names.append(item["name"])
            hashes = item.get("hashes", [])
            if not isinstance(hashes, list):
                return False
            for checksum in hashes:
                    if (isinstance(checksum, dict) and
                            str(checksum.get("alg", "")).upper().replace("-", "") == "SHA256" and
                            isinstance(checksum.get("content"), str)):
                        digests.append(checksum["content"].lower())
            bindings.append((names, digests))
    else:
        return False
    for names, digests in bindings:
        exact_name = any(name == artifact_name or name.endswith("/" + artifact_name)
                         for name in names)
        if exact_name and artifact_digest.lower() in digests:
            return True
    return False


def parse_macho_arm64_executable(path):
    try:
        with open(str(path), "rb") as stream:
            header_bytes = stream.read(32)
            if len(header_bytes) != 32:
                raise AdmissionFailure("platform-mismatch", "Mach-O header is truncated")
            if header_bytes[:4] == b"\xcf\xfa\xed\xfe":
                endian = "<"
            elif header_bytes[:4] == b"\xfe\xed\xfa\xcf":
                endian = ">"
            else:
                raise AdmissionFailure("platform-mismatch", "binary is not thin Mach-O 64")
            header = struct.unpack(endian + "8I", header_bytes)
            (_magic, cpu_type, _subtype, file_type, command_count,
             command_bytes, _flags, _reserved) = header
            if cpu_type != 0x0100000C or file_type != 2:
                raise AdmissionFailure("platform-mismatch",
                                       "Mach-O is not arm64 MH_EXECUTE")
            if (command_count > 4096 or command_bytes < command_count * 8 or
                    command_bytes > MACHO_COMMAND_BYTES_MAX):
                raise AdmissionFailure("platform-mismatch",
                                       "Mach-O load-command bounds invalid")
            commands = stream.read(command_bytes)
            if len(commands) != command_bytes:
                raise AdmissionFailure("platform-mismatch",
                                       "Mach-O load-command region is truncated")
    except AdmissionFailure:
        raise
    except Exception as exc:
        raise AdmissionFailure("platform-mismatch",
                               "Mach-O bounded read failed: %s" % type(exc).__name__)
    if header_bytes[:4] == b"\xcf\xfa\xed\xfe":
        endian = "<"
    elif header_bytes[:4] == b"\xfe\xed\xfa\xcf":
        endian = ">"
    offset = 0
    min_macos = None
    has_code_signature = False
    for _index in range(command_count):
        if offset + 8 > len(commands):
            raise AdmissionFailure("platform-mismatch", "Mach-O command truncated")
        command, command_size = struct.unpack(endian + "2I", commands[offset:offset + 8])
        if command_size < 8 or offset + command_size > len(commands):
            raise AdmissionFailure("platform-mismatch", "Mach-O command size invalid")
        if command == 0x32 and command_size >= 24:  # LC_BUILD_VERSION
            _cmd, _size, platform, packed_min, _sdk, _tools = struct.unpack(
                endian + "6I", commands[offset:offset + 24]
            )
            if platform != 1:
                raise AdmissionFailure("platform-mismatch", "Mach-O platform is not macOS")
            min_macos = ((packed_min >> 16) & 0xffff,
                         (packed_min >> 8) & 0xff, packed_min & 0xff)
        elif command == 0x24 and command_size >= 16:  # LC_VERSION_MIN_MACOSX
            _cmd, _size, packed_min, _sdk = struct.unpack(
                endian + "4I", commands[offset:offset + 16]
            )
            min_macos = ((packed_min >> 16) & 0xffff,
                         (packed_min >> 8) & 0xff, packed_min & 0xff)
        elif command == 0x1D:  # LC_CODE_SIGNATURE
            has_code_signature = True
        offset += command_size
    if offset != command_bytes:
        raise AdmissionFailure("platform-mismatch",
                               "Mach-O command sizes do not fill declared region")
    if min_macos is None or min_macos == (0, 0, 0):
        raise AdmissionFailure("platform-mismatch", "minimum macOS is not encoded")
    return {"architecture": "arm64", "file_type": "MH_EXECUTE",
            "has_code_signature": has_code_signature,
            "minimum_macos": ".".join(str(value) for value in min_macos)}


def parse_component_manifest(text):
    modules = set(re.findall(
        r"(?m)^\s*-\s+gomod:\s+([^\s]+)\s+v[0-9]+\.[0-9]+\.[0-9]+\s*$", text
    ))
    required = {
        "go.opentelemetry.io/collector/receiver/otlpreceiver",
        "go.opentelemetry.io/collector/exporter/otlpexporter",
    }
    if not required.issubset(modules):
        raise AdmissionFailure("components-missing", "official manifest lacks exact OTLP modules")
    return sorted(required)


def _go_function_bodies(text):
    """Return comment-free Go function bodies with balanced string-aware braces."""
    cleaned = []
    index = 0
    state = "code"
    while index < len(text):
        char = text[index]
        next_char = text[index + 1] if index + 1 < len(text) else ""
        if state == "line-comment":
            if char == "\n":
                cleaned.append(char)
                state = "code"
            else:
                cleaned.append(" ")
        elif state == "block-comment":
            if char == "*" and next_char == "/":
                cleaned.extend("  ")
                index += 1
                state = "code"
            else:
                cleaned.append("\n" if char == "\n" else " ")
        elif state == "code" and char == "/" and next_char == "/":
            cleaned.extend("  ")
            index += 1
            state = "line-comment"
        elif state == "code" and char == "/" and next_char == "*":
            cleaned.extend("  ")
            index += 1
            state = "block-comment"
        else:
            cleaned.append(char)
            if state == "code" and char in ('"', "'", "`"):
                state = char
            elif state in ('"', "'") and char == "\\":
                if index + 1 < len(text):
                    cleaned.append(text[index + 1])
                    index += 1
            elif state in ('"', "'", "`") and char == state:
                state = "code"
        index += 1
    if state in ("block-comment", '"', "'", "`"):
        return []
    source = "".join(cleaned)
    bodies = []
    for match in re.finditer(r"(?m)^func\s+(?:\([^\n{}]*\)\s*)?[A-Za-z_][A-Za-z0-9_]*\s*\([^{}]*\)[^{]*\{", source):
        start = match.end() - 1
        depth = 0
        quote_state = None
        cursor = start
        while cursor < len(source):
            char = source[cursor]
            if quote_state is not None:
                if quote_state in ('"', "'") and char == "\\":
                    cursor += 2
                    continue
                if char == quote_state:
                    quote_state = None
            elif char in ('"', "'", "`"):
                quote_state = char
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    bodies.append(source[start + 1:cursor])
                    break
            cursor += 1
    return bodies


def listener_handoff_from_source(text):
    for body in _go_function_bodies(text):
        env_match = re.search(
            r'\b([A-Za-z_][A-Za-z0-9_]*)\s*:?=\s*'
            r'os\.Getenv\(\s*"LISTEN_FDS"\s*\)', body
        )
        if env_match:
            env_name = re.escape(env_match.group(1))
            count_match = re.search(
                r'\b([A-Za-z_][A-Za-z0-9_]*)\s*,\s*'
                r'([A-Za-z_][A-Za-z0-9_]*)\s*:?=\s*'
                r'strconv\.Atoi\(\s*' + env_name + r'\s*\)', body
            )
            if count_match:
                count_name = re.escape(count_match.group(1))
                file_match = re.search(
                    r'\b([A-Za-z_][A-Za-z0-9_]*)\s*:?=\s*'
                    r'os\.NewFile\(\s*3\s*,', body
                )
                if file_match:
                    file_name = re.escape(file_match.group(1))
                    listener_match = re.search(
                        r'\b([A-Za-z_][A-Za-z0-9_]*)\s*,\s*'
                        r'[A-Za-z_][A-Za-z0-9_]*\s*:?=\s*'
                        r'net\.FileListener\(\s*' + file_name + r'\s*\)', body
                    )
                    if (listener_match and
                            re.search(r'\bif\s+' + count_name + r'\s*<\s*1\b', body) and
                            re.search(r'\breturn\s+' +
                                      re.escape(listener_match.group(1)) + r'\b', body)):
                        return "inherited-fd"
        listen_match = re.search(
            r'\b([A-Za-z_][A-Za-z0-9_]*)\s*,\s*'
            r'[A-Za-z_][A-Za-z0-9_]*\s*:?=\s*'
            r'net\.Listen\([^,]+,\s*"[^"\n]*:0"\s*\)', body
        )
        if listen_match:
            listener_name = re.escape(listen_match.group(1))
            endpoint_match = re.search(
                r'\b([A-Za-z_][A-Za-z0-9_]*)\s*:?=\s*' +
                listener_name + r'\.Addr\(\)\.String\(\)', body
            )
            if endpoint_match:
                endpoint_name = re.escape(endpoint_match.group(1))
                durable_channel = re.search(
                    r'os\.WriteFile\([^\n]*\[\]byte\(\s*' + endpoint_name +
                    r'\s*\)[^\n]*\)', body
                )
                if (durable_channel and
                        re.search(r'\breturn\s+' + listener_name + r'\b', body)):
                    return "port-zero-machine-channel"
    return None


def safe_asset_basename(name):
    if (not isinstance(name, str) or not name or name in (".", "..") or
            "\x00" in name or "/" in name or "\\" in name or "%" in name or
            os.path.basename(name) != name):
        raise AdmissionFailure("acquisition-unknown", "release asset name is unsafe")
    return name


def release_notes_cover_upgrade_exit(text):
    if not isinstance(text, str):
        return False
    normalized = text.lower().replace("\r\n", "\n")
    upgrade = re.search(
        r'(?m)^#{1,6}\s+[^\n]*(?:upgrade|migration|breaking change)', normalized
    ) is not None
    exit_path = re.search(
        r'(?m)^#{1,6}\s+[^\n]*(?:rollback|downgrade|uninstall|revert)', normalized
    ) is not None
    return upgrade and exit_path


def signature_asset_names(assets):
    suffixes = (".sig", ".asc", ".pem", ".crt", ".cer", ".cert", ".p7s",
                ".minisig", ".intoto", ".att", ".attestation", ".pub",
                ".key", ".bundle", ".slsa")
    names = []
    for asset in assets:
        name = str(asset.get("name", ""))
        lower = name.lower()
        tokens = set(re.split(r"[^a-z0-9]+", lower))
        signature_tokens = {
            "asc", "att", "attest", "attestation", "attestations", "cer",
            "cert", "cosign", "crt", "intoto", "key", "minisig", "p7s",
            "pem", "provenance", "pub", "rekor", "sig", "signature",
            "sigstore", "slsa",
        }
        if (lower.endswith(suffixes) or tokens & signature_tokens):
            names.append(name)
    return sorted(names)


def reduce_process_events(events):
    """Pure lifecycle reducer used by the real supervisor and fake tests."""
    state = {"leader_waited": False, "group_absent": False, "kill_sent": False,
             "term_sent": False, "overflow": False, "timeout": False}
    for event in events:
        if event not in {
            "leader-waited", "group-absent", "kill-sent", "term-sent",
            "overflow", "timeout",
        }:
            raise ValueError("unknown process event")
        state[event.replace("-", "_")] = True
    state["cleanup_proven"] = state["leader_waited"] and state["group_absent"]
    return state


class RealChildAdapter:
    """Owns a child from spawn through final wait; never signals after wait."""

    def __init__(self, argv, env):
        self.argv = argv
        self.env = env
        self.process = None
        self.selector = None
        self.started = False
        self.waited = False

    def start(self):
        try:
            self.process = subprocess.Popen(
                self.argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, env=self.env, start_new_session=True,
            )
            self.started = True
            self.selector = selectors.DefaultSelector()
            for stream, name in ((self.process.stdout, "stdout"),
                                 (self.process.stderr, "stderr")):
                os.set_blocking(stream.fileno(), False)
                self.selector.register(stream, selectors.EVENT_READ, name)
        except Exception:
            raise

    def has_streams(self):
        return self.selector is not None and bool(self.selector.get_map())

    def read_ready(self, timeout):
        records = []
        for key, _mask in self.selector.select(timeout):
            try:
                chunk = os.read(key.fileobj.fileno(), READ_CHUNK)
            except BlockingIOError:
                continue
            if chunk:
                records.append((key.data, chunk, False))
            else:
                self.selector.unregister(key.fileobj)
                key.fileobj.close()
                records.append((key.data, b"", True))
        return records

    def close_io(self):
        errors = []
        if self.selector is not None:
            try:
                self.selector.close()
            except Exception as exc:
                errors.append(exc)
        if self.process is not None:
            for stream in (self.process.stdout, self.process.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except Exception as exc:
                        errors.append(exc)
        if errors:
            raise errors[0]

    def group_absent(self):
        if not self.started:
            return True
        try:
            os.killpg(self.process.pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            return False
        return False

    def signal_group(self, sig):
        if not self.started or self.waited:
            raise RuntimeError("refusing signal without live owned identity")
        try:
            os.killpg(self.process.pid, sig)
            return True
        except ProcessLookupError:
            return False

    def wait(self, timeout):
        if not self.started:
            return None
        value = self.process.wait(timeout=timeout)
        self.waited = True
        return value


def supervise_process(adapter, cap, timeout, grace, clock=None, sleeper=None):
    clock = clock or time.monotonic
    sleeper = sleeper or time.sleep
    deadline = clock() + timeout
    output = {"stdout": bytearray(), "stderr": bytearray()}
    events = []
    returncode = None
    start_error = None
    cleanup_errors = []
    try:
        adapter.start()
        while adapter.has_streams():
            remaining = deadline - clock()
            if remaining <= 0:
                events.append("timeout")
                break
            for name, chunk, _eof in adapter.read_ready(min(remaining, 0.1)):
                if chunk:
                    available = max(0, cap - len(output[name]))
                    output[name].extend(chunk[:available])
                    if len(chunk) > available:
                        events.append("overflow")
                        break
            if "overflow" in events:
                break
    except Exception as exc:
        start_error = exc
    finally:
        if adapter.started:
            try:
                adapter.close_io()
            except Exception as exc:
                cleanup_errors.append(("close-io", type(exc).__name__))
            try:
                group_absent = adapter.group_absent()
            except Exception as exc:
                cleanup_errors.append(("group-observe-before-term", type(exc).__name__))
                group_absent = False
            if not group_absent:
                try:
                    term_sent = adapter.signal_group(signal.SIGTERM)
                except Exception as exc:
                    cleanup_errors.append(("term", type(exc).__name__))
                    term_sent = False
                if term_sent:
                    events.append("term-sent")
                until = clock() + grace
                while clock() < until:
                    try:
                        if adapter.group_absent():
                            group_absent = True
                            break
                    except Exception as exc:
                        cleanup_errors.append(("group-observe-after-term",
                                               type(exc).__name__))
                        break
                    sleeper(min(0.02, max(0.0, until - clock())))
                if not group_absent:
                    try:
                        kill_sent = adapter.signal_group(signal.SIGKILL)
                    except Exception as exc:
                        cleanup_errors.append(("kill", type(exc).__name__))
                        kill_sent = False
                    if kill_sent:
                        events.append("kill-sent")
            try:
                returncode = adapter.wait(max(grace, 0.1))
                events.append("leader-waited")
            except Exception as exc:
                cleanup_errors.append(("wait", type(exc).__name__))
            # Passive observation only.  No signal is sent after wait, so a
            # recycled PID/PGID can never receive a task-owned signal.
            if adapter.waited:
                try:
                    if adapter.group_absent():
                        events.append("group-absent")
                except Exception as exc:
                    cleanup_errors.append(("group-observe-after-wait",
                                           type(exc).__name__))
    state = reduce_process_events(events)
    if adapter.started and (cleanup_errors or not state["cleanup_proven"]):
        raise AdmissionFailure("cleanup-unproven",
                               "child process group absence unproven",
                               facts={"cleanup_errors": cleanup_errors,
                                      "events": events})
    if start_error is not None:
        raise AdmissionFailure("acquisition-unknown",
                               "child setup/read failed: %s" % type(start_error).__name__,
                               facts={"events": events})
    return output, state, returncode


def run_readonly_child(argv, policy, empty_home, adapter_factory=None):
    allowed = policy["child_process"]["argv_templates"]
    template = list(argv)
    template[-1] = "<exact-task-binary>"
    if template not in allowed:
        raise AdmissionFailure("acquisition-unknown", "child argv is not allowlisted")
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": str(empty_home)}
    cap = policy["child_process"]["stream_cap_bytes"]
    adapter = (adapter_factory(argv, env) if adapter_factory is not None
               else RealChildAdapter(argv, env))
    output, state, returncode = supervise_process(
        adapter, cap, policy["child_process"]["timeout_seconds"],
        policy["child_process"]["grace_seconds"],
    )
    if state["timeout"] or state["overflow"]:
        raise AdmissionFailure("acquisition-unknown", "child timeout or output overflow",
                               facts={
                                   "argv_template": template,
                                   "stderr_sha256": sha256_bytes(bytes(output["stderr"])),
                                   "stderr_size": len(output["stderr"]),
                                   "stdout_sha256": sha256_bytes(bytes(output["stdout"])),
                                   "stdout_size": len(output["stdout"]),
                               })
    return {
        "argv_template": template,
        "returncode": returncode,
        "stderr_sha256": sha256_bytes(bytes(output["stderr"])),
        "stderr_size": len(output["stderr"]),
        "stdout_sha256": sha256_bytes(bytes(output["stdout"])),
        "stdout_size": len(output["stdout"]),
        "_stdout_text": bytes(output["stdout"]).decode("utf-8", "replace")[:4096],
    }


def _fsync_directory(path):
    descriptor = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def publish_no_replace(final_path, data, temp_suffix, hook=None):
    final_path = Path(final_path)
    temp = final_path.parent / ("." + final_path.name + temp_suffix)
    if final_path.exists() or final_path.is_symlink() or temp.exists() or temp.is_symlink():
        raise FileExistsError("publication path already exists")
    with open(str(temp), "xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    if hook is not None:
        hook("temp-fsynced")
    try:
        os.link(str(temp), str(final_path), follow_symlinks=False)
        if hook is not None:
            hook("final-linked")
        temp.unlink()
        if hook is not None:
            hook("temp-unlinked")
        _fsync_directory(final_path.parent)
    except Exception:
        raise


class GateOrder:
    def __init__(self):
        self.attempt_final = False
        self.scratch_created = False

    def attempt_published(self):
        self.attempt_final = True

    def before_scratch(self):
        if not self.attempt_final:
            raise RuntimeError("scratch before attempt final")

    def scratch_was_created(self):
        self.before_scratch()
        self.scratch_created = True

    def before_network(self):
        if not self.attempt_final or not self.scratch_created:
            raise RuntimeError("network before attempt final and scratch")


def cache_manifest(scratch):
    scratch = Path(scratch)
    root_info = os.lstat(str(scratch))
    if (not stat.S_ISDIR(root_info.st_mode) or stat.S_ISLNK(root_info.st_mode)):
        raise AdmissionFailure("cleanup-unproven", "scratch root inode drift")
    directories = []
    files = []
    for directory, dirnames, filenames in os.walk(str(scratch), followlinks=False):
        dirnames.sort()
        filenames.sort()
        directory_path = Path(directory)
        directory_info = os.lstat(str(directory_path))
        if (not stat.S_ISDIR(directory_info.st_mode) or
                stat.S_ISLNK(directory_info.st_mode)):
            raise AdmissionFailure("cleanup-unproven", "scratch directory inode drift")
        child_names = sorted(dirnames + filenames)
        directories.append({
            "children": child_names,
            "mode": oct(stat.S_IMODE(directory_info.st_mode)),
            "path": "." if directory_path == scratch else
                    str(directory_path.relative_to(scratch)),
            "uid": directory_info.st_uid,
        })
        for dirname in dirnames:
            child = directory_path / dirname
            child_info = os.lstat(str(child))
            if not stat.S_ISDIR(child_info.st_mode) or stat.S_ISLNK(child_info.st_mode):
                raise AdmissionFailure("cleanup-unproven", "unsafe scratch child directory")
        for name in filenames:
            path = Path(directory) / name
            info = require_regular(path)
            digest, size = sha256_file(path)
            files.append({
                "mode": oct(stat.S_IMODE(info.st_mode)),
                "path": str(path.relative_to(scratch)),
                "sha256": digest,
                "size": size,
                "uid": info.st_uid,
            })
    for record in sorted(directories, key=lambda item: item["path"], reverse=True):
        path = scratch if record["path"] == "." else scratch / record["path"]
        _fsync_directory(path)
    return {"directories": sorted(directories, key=lambda item: item["path"]),
            "files": sorted(files, key=lambda item: item["path"])}


def write_evidence_and_manifest(namespace, scratch, ledger, locks, policy):
    scratch_info = os.lstat(str(scratch))
    expected_scratch = locks["scratch"]
    actual_scratch = {"dev": scratch_info.st_dev, "ino": scratch_info.st_ino,
                      "mode": oct(stat.S_IMODE(scratch_info.st_mode)),
                      "uid": scratch_info.st_uid}
    if (not stat.S_ISDIR(scratch_info.st_mode) or stat.S_ISLNK(scratch_info.st_mode) or
            actual_scratch != expected_scratch):
        raise AdmissionFailure("cleanup-unproven", "scratch identity drift before terminal")
    cache = cache_manifest(scratch)
    bundle, offsets = ledger.bundle_bytes()
    bundle_path = namespace / "OFFICIAL_EVIDENCE.bundle"
    publish_no_replace(bundle_path, bundle, policy["publication"]["temp_suffix"])
    manifest = {
        "bundle": {"bytes": len(bundle), "sha256": sha256_bytes(bundle)},
        "cache": cache,
        "entries": offsets,
        "locks": locks,
        "schema": MANIFEST_SCHEMA,
    }
    manifest_bytes = canonical_json(manifest)
    publish_no_replace(namespace / "EVIDENCE_MANIFEST.json", manifest_bytes,
                       policy["publication"]["temp_suffix"])
    return manifest, sha256_bytes(manifest_bytes)


def select_assets(release, policy):
    if release.get("draft") is not False or release.get("prerelease") is not False:
        raise AdmissionFailure("release-unresolved", "latest release is draft/prerelease")
    tag = release.get("tag_name")
    if not isinstance(tag, str) or not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise AdmissionFailure("release-unresolved", "stable tag is not exact semver")
    assets = release.get("assets")
    if (not isinstance(assets, list) or
            any(not isinstance(asset, dict) for asset in assets)):
        raise AdmissionFailure("release-unresolved", "release assets are absent")
    pattern = re.compile(policy["artifact"]["allowed_name_pattern"])
    artifact = [asset for asset in assets if pattern.fullmatch(str(asset.get("name", "")))]
    checksums = [asset for asset in assets if "checksum" in str(asset.get("name", "")).lower()
                 and str(asset.get("name", "")).endswith(".txt")]
    sboms = [asset for asset in assets if any(token in str(asset.get("name", "")).lower()
             for token in ("sbom", "spdx", "cyclonedx"))]
    if len(artifact) != 1:
        raise AdmissionFailure("native-artifact-unavailable",
                               "Darwin arm64 artifact is not unique")
    if len(checksums) != 1:
        raise AdmissionFailure("checksum-unverified", "checksum asset is not unique")
    return tag, artifact[0], checksums[0], sboms


def _asset_url(asset):
    url = asset.get("browser_download_url")
    size = asset.get("size")
    if not isinstance(url, str) or type(size) is not int or size <= 0:
        raise AdmissionFailure("acquisition-unknown", "release asset metadata invalid")
    return url, size


def resolve_commit(client, repository, ref):
    url = "https://api.github.com/repos/open-telemetry/%s/commits/%s" % (
        repository, quote(ref, safe=""),
    )
    body, final_url = client.get_bytes(url)
    try:
        record = strict_json_bytes(body)
    except Exception as exc:
        raise AdmissionFailure("release-unresolved", "commit JSON invalid: %s" % exc)
    commit = record.get("sha")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise AdmissionFailure("release-unresolved", "commit SHA is not exact")
    return commit, final_url


def perform_admission(project_root, namespace, policy, client, scratch):
    release_body, release_url = client.get_bytes(policy["seed_urls"][0])
    try:
        release = strict_json_bytes(release_body)
    except Exception as exc:
        raise AdmissionFailure("release-unresolved", "release JSON invalid: %s" % exc)
    tag, artifact_asset, checksum_asset, sbom_assets = select_assets(release, policy)
    release_commit, release_commit_url = resolve_commit(
        client, "opentelemetry-collector-releases", tag
    )
    collector_commit, collector_commit_url = resolve_commit(
        client, "opentelemetry-collector", tag
    )
    artifact_url, expected_size = _asset_url(artifact_asset)
    checksum_url, _checksum_size = _asset_url(checksum_asset)
    checksum_body, checksum_final_url = client.get_bytes(checksum_url)
    expected_digest = parse_checksum(checksum_body, artifact_asset["name"])

    artifact_name = safe_asset_basename(artifact_asset["name"])
    artifact_path = scratch / artifact_name
    artifact = client.download_artifact(artifact_url, artifact_path)
    if artifact["size"] != expected_size or artifact["sha256"] != expected_digest:
        raise AdmissionFailure("checksum-unverified", "artifact size/digest mismatch")

    extracted = scratch / "extracted"
    files = safe_extract_tar(artifact_path, extracted, policy)
    binary = extracted / policy["artifact"]["binary_relative_path"]
    if binary not in files:
        raise AdmissionFailure("platform-mismatch", "exact Collector binary absent")
    binary_info = require_regular(binary)
    if binary_info.st_mode & (stat.S_ISUID | stat.S_ISGID):
        raise AdmissionFailure("platform-mismatch", "Collector binary is set-id")
    if not binary_info.st_mode & 0o111:
        raise AdmissionFailure("platform-mismatch", "Collector binary is not executable")
    macho = parse_macho_arm64_executable(binary)
    empty_home = scratch / "empty-home"
    empty_home.mkdir(mode=0o700)
    file_result = run_readonly_child(["/usr/bin/file", "-b", "--", str(binary)],
                                     policy, empty_home)
    file_text = file_result.pop("_stdout_text")
    if (file_result["returncode"] != 0 or
            "mach-o" not in file_text.lower() or
            "arm64" not in file_text.lower()):
        raise AdmissionFailure("platform-mismatch", "file(1) did not prove Mach-O arm64",
                               facts={"file": file_result, "macho": macho})
    codesign_result = None
    if Path("/usr/bin/codesign").exists():
        codesign_result = run_readonly_child(
            ["/usr/bin/codesign", "--display", "--verbose=4", "--", str(binary)],
            policy, empty_home,
        )
        codesign_result.pop("_stdout_text", None)

    manifest_url = (
        "https://raw.githubusercontent.com/open-telemetry/"
        "opentelemetry-collector-releases/%s/distributions/otelcol/manifest.yaml" %
        release_commit
    )
    component_body, component_url = client.get_bytes(manifest_url)
    component_text = component_body.decode("utf-8", "strict")
    exact_components = parse_component_manifest(component_text)

    license_url = (
        "https://raw.githubusercontent.com/open-telemetry/"
        "opentelemetry-collector-releases/%s/LICENSE" % release_commit
    )
    license_body, final_license_url = client.get_bytes(license_url)
    if b"Apache License" not in license_body or b"Version 2.0" not in license_body:
        raise AdmissionFailure("license-unverified", "Apache-2.0 license not proven")

    # An artifact-bound official SBOM is mandatory.  It is acquired only after
    # checksum and platform verification so the terminal evidence can bind it
    # to the exact archive.
    if not sbom_assets:
        raise AdmissionFailure("sbom-unverified", "official artifact-bound SBOM absent")
    exact_sboms = [asset for asset in sbom_assets
                   if (artifact_name.lower() in str(asset.get("name", "")).lower()
                       or policy["artifact"]["distribution"] in
                       str(asset.get("name", "")).lower())]
    if len(exact_sboms) != 1:
        raise AdmissionFailure("sbom-unverified", "artifact-bound SBOM is not unique")
    sbom_asset = exact_sboms[0]
    sbom_url, sbom_size = _asset_url(sbom_asset)
    sbom_body, final_sbom_url = client.get_bytes(sbom_url)
    if len(sbom_body) != sbom_size:
        raise AdmissionFailure("sbom-unverified", "SBOM release size mismatch")
    sbom_name = safe_asset_basename(sbom_asset.get("name"))
    sbom_path = scratch / sbom_name
    try:
        with open(str(sbom_path), "xb") as stream:
            stream.write(sbom_body)
            stream.flush()
            os.fsync(stream.fileno())
        _fsync_directory(scratch)
    except Exception as exc:
        raise AdmissionFailure("cleanup-unproven",
                               "SBOM cache durability unproven: %s" %
                               type(exc).__name__)
    if not sbom_binds_artifact(sbom_body, artifact_name,
                               artifact["sha256"]):
        raise AdmissionFailure("sbom-unverified", "SBOM does not bind the exact artifact")
    sbom = {"path": str(sbom_path), "sha256": sha256_bytes(sbom_body),
            "size": len(sbom_body), "url": final_sbom_url}

    listener_source_url = (
        "https://raw.githubusercontent.com/open-telemetry/"
        "opentelemetry-collector/%s/config/confignet/confignet.go" % collector_commit
    )
    listener_source, final_listener_source_url = client.get_bytes(listener_source_url)
    listener_text = listener_source.decode("utf-8", "strict")
    handoff = listener_handoff_from_source(listener_text)
    if handoff is None:
        raise AdmissionFailure("listener-handoff-unsupported",
                               "official source does not prove an accepted listener handoff",
                               facts={"listener_source_url": final_listener_source_url})

    proto_commit, proto_commit_url = resolve_commit(
        client, "opentelemetry-proto", "main"
    )
    specification_commit, specification_commit_url = resolve_commit(
        client, "opentelemetry-specification", "main"
    )
    proto_url = (
        "https://raw.githubusercontent.com/open-telemetry/opentelemetry-proto/%s/"
        "opentelemetry/proto/collector/trace/v1/trace_service.proto" % proto_commit
    )
    proto_body, final_proto_url = client.get_bytes(proto_url)
    if b"ExportTraceServiceRequest" not in proto_body:
        raise AdmissionFailure("protocol-unlocked", "OTLP trace service proto is incomplete")
    specification_url = (
        "https://raw.githubusercontent.com/open-telemetry/"
        "opentelemetry-specification/%s/specification/protocol/exporter.md" %
        specification_commit
    )
    specification_body, final_specification_url = client.get_bytes(specification_url)
    for required in (b"application/x-protobuf", b"HTTP", b"retry"):
        if required.lower() not in specification_body.lower():
            raise AdmissionFailure("protocol-unlocked", "OTLP HTTP semantics incomplete")

    security_url = (
        "https://raw.githubusercontent.com/open-telemetry/opentelemetry-collector/%s/"
        "SECURITY.md" % collector_commit
    )
    security_body, final_security_url = client.get_bytes(security_url)
    release_notes = release.get("body")
    advisories_url = (
        "https://api.github.com/repos/open-telemetry/"
        "opentelemetry-collector/security-advisories"
    )
    advisories_body, final_advisories_url = client.get_bytes(advisories_url)
    try:
        advisories = strict_json_bytes(advisories_body)
    except Exception as exc:
        raise AdmissionFailure("security-review-incomplete",
                               "security advisories JSON invalid: %s" % exc)
    if (not isinstance(advisories, list) or advisories or
            not release_notes_cover_upgrade_exit(release_notes) or
            b"security" not in security_body.lower()):
        raise AdmissionFailure("security-review-incomplete",
                               "advisory/security/upgrade-exit review is incomplete")

    signature_assets = signature_asset_names(release.get("assets", []))
    if signature_assets or macho["has_code_signature"]:
        raise AdmissionFailure("signature-policy-unresolved",
                               "signature/attestation exists but cannot be verified by allowed tools",
                               facts={"codesign": codesign_result,
                                      "signature_assets": signature_assets})

    return {
        "artifact": artifact,
        "codesign": codesign_result,
        "component_manifest_sha256": sha256_bytes(component_body),
        "component_manifest_url": component_url,
        "components": exact_components,
        "file": file_result,
        "license_sha256": sha256_bytes(license_body),
        "license_url": final_license_url,
        "listener_source_sha256": sha256_bytes(listener_source),
        "listener_source_url": final_listener_source_url,
        "listener_handoff": handoff,
        "macho": macho,
        "otlp_encoding": "application/x-protobuf",
        "proto_commit": proto_commit,
        "proto_commit_url": proto_commit_url,
        "proto_sha256": sha256_bytes(proto_body),
        "proto_url": final_proto_url,
        "release_commit": release_commit,
        "release_commit_url": release_commit_url,
        "release_tag": tag,
        "release_url": release_url,
        "residual_risks": ["official-signature-and-attestation-absent"],
        "sbom": sbom,
        "security_sha256": sha256_bytes(security_body),
        "security_url": final_security_url,
        "security_advisories_sha256": sha256_bytes(advisories_body),
        "security_advisories_url": final_advisories_url,
        "specification_commit": specification_commit,
        "specification_commit_url": specification_commit_url,
        "specification_sha256": sha256_bytes(specification_body),
        "specification_url": final_specification_url,
        "checksum_url": checksum_final_url,
        "collector_commit": collector_commit,
        "collector_commit_url": collector_commit_url,
    }


def ensure_gate_a_tree(namespace):
    expected = {
        "README.md", "REQUEST_POLICY.json", "admit_collector.py",
        "verify_admission_tool.py", "tests/test_admit_collector.py",
    }
    actual = set()
    directories = set()
    for directory, dirnames, filenames in os.walk(str(namespace), followlinks=False):
        for dirname in list(dirnames):
            path = Path(directory) / dirname
            if path.is_symlink():
                raise ValueError("symlink directory in Gate A tree")
            directories.add(str(path.relative_to(namespace)))
        for filename in filenames:
            path = Path(directory) / filename
            require_regular(path)
            actual.add(str(path.relative_to(namespace)))
    if actual != expected:
        raise ValueError("Gate A exact tree mismatch: %r" % sorted(actual ^ expected))
    if directories != {"tests"}:
        raise ValueError("Gate A exact directory tree mismatch: %r" %
                         sorted(directories))


def run_once(project_root, review_manifest_path, review_manifest_sha256,
             project_control_manifest_path,
             project_control_manifest_sha256):
    project_root = Path(project_root).resolve()
    namespace = project_root / "feasibility/tf00/f6_t7_admission_v1"
    ensure_gate_a_tree(namespace)
    reviewed = verify_execution_locks(project_root, review_manifest_path,
                                      review_manifest_sha256)
    project_control = verify_project_control_locks(
        project_root, project_control_manifest_path,
        project_control_manifest_sha256, review_manifest_sha256,
    )
    policy_path = namespace / "REQUEST_POLICY.json"
    policy = load_policy(policy_path)
    candidate_root = project_root / "feasibility/tf00/f6_t7_v1"
    scratch = Path(policy["publication"]["scratch_root"])
    for path in (
        namespace / "ATTEMPT_STARTED.json",
        namespace / "OFFICIAL_EVIDENCE.bundle",
        namespace / "EVIDENCE_MANIFEST.json",
        namespace / "ADMISSION_SUCCESS.json",
        namespace / "PREEXECUTION_OUTCOME.json",
        namespace / "RECONCILIATION_EVIDENCE.json",
        candidate_root, scratch,
    ):
        if path.exists() or path.is_symlink():
            raise SystemExit("preflight path exists: %s" % path)

    policy_digest, _size = sha256_file(policy_path)
    tool_digest, _size = sha256_file(namespace / "admit_collector.py")
    attempt = {
        "attempt_id": policy["publication"]["attempt_id"],
        "network_before_marker": False,
        "no_retry": True,
        "policy_sha256": policy_digest,
        "project_control_manifest_sha256": project_control_manifest_sha256,
        "schema": ATTEMPT_SCHEMA,
        "scratch": {"expected_mode": "0700", "path": str(scratch)},
        "tool_sha256": tool_digest,
    }
    attempt_bytes = canonical_json(attempt)
    if len(attempt_bytes) > ATTEMPT_MAX_BYTES:
        raise SystemExit("attempt witness exceeds cap")
    order = GateOrder()
    publish_no_replace(namespace / "ATTEMPT_STARTED.json", attempt_bytes,
                       policy["publication"]["temp_suffix"])
    order.attempt_published()

    order.before_scratch()
    os.mkdir(str(scratch), 0o700)
    order.scratch_was_created()
    scratch_info = os.lstat(str(scratch))
    if (not stat.S_ISDIR(scratch_info.st_mode) or
            stat.S_IMODE(scratch_info.st_mode) != 0o700 or
            scratch_info.st_uid != os.getuid()):
        raise SystemExit("scratch ownership/mode precondition failed")
    removed_env = sanitize_environment()
    ledger = EvidenceLedger(policy["caps"]["evidence_body_bytes"],
                            overflow_root=scratch / "evidence-cap-trigger")
    client = BoundedOfficialClient(policy, ledger,
                                   network_guard=order.before_network)
    locks = {
        "attempt_sha256": sha256_bytes(attempt_bytes),
        "environment_overrides_removed": sorted(removed_env),
        "policy_sha256": policy_digest,
        "scratch": {"dev": scratch_info.st_dev, "ino": scratch_info.st_ino,
                    "mode": oct(stat.S_IMODE(scratch_info.st_mode)),
                    "uid": scratch_info.st_uid},
        "tool_sha256": tool_digest,
        "gate_a_review_manifest_sha256": review_manifest_sha256,
        "project_control_manifest_sha256": project_control_manifest_sha256,
        "project_control": project_control,
        "execution_baseline": reviewed["execution_baseline"],
        "upstream": reviewed["upstream"],
    }
    failure = None
    try:
        success = perform_admission(project_root, namespace, policy, client, scratch)
    except AdmissionFailure as exc:
        failure = exc
        success = None
    except Exception as exc:
        failure = AdmissionFailure("attempt-aborted-before-terminal-publication",
                                   "%s: %s" % (type(exc).__name__, exc))

    if failure is not None and failure.reason in policy["reason_codes"]["reconciliation_only"]:
        print(canonical_json({
            "reason": failure.reason,
            "state": "nonterminal-reconciliation-required",
        }).decode("ascii"), end="")
        return 3

    manifest, manifest_digest = write_evidence_and_manifest(
        namespace, scratch, ledger, locks, policy
    )
    if failure is not None:
        if failure.reason not in policy["reason_codes"]["controlled"]:
            failure = AdmissionFailure("attempt-aborted-before-terminal-publication",
                                       "unrecognized failure reason")
        outcome = {
            "candidate_execution_count": 0,
            "candidate_root_present": False,
            "evidence_manifest_sha256": manifest_digest,
            "facts": failure.facts,
            "message": failure.message,
            "reason": failure.reason,
            "schema": PREEXECUTION_SCHEMA,
            "stage": "pre-admission",
        }
        publish_no_replace(namespace / "PREEXECUTION_OUTCOME.json",
                           canonical_json(outcome), policy["publication"]["temp_suffix"])
        print(canonical_json({"reason": failure.reason,
                              "state": "preexecution-unknown"}).decode("ascii"), end="")
        return 2

    admission = {
        "evidence_manifest_sha256": manifest_digest,
        "result": success,
        "schema": ADMISSION_SCHEMA,
        "zero_downloaded_binary_executions": True,
    }
    publish_no_replace(namespace / "ADMISSION_SUCCESS.json", canonical_json(admission),
                       policy["publication"]["temp_suffix"])
    print(canonical_json({"state": "admitted"}).decode("ascii"), end="")
    return 0


def self_check(project_root):
    root = Path(project_root).resolve()
    namespace = root / "feasibility/tf00/f6_t7_admission_v1"
    ensure_gate_a_tree(namespace)
    policy = load_policy(namespace / "REQUEST_POLICY.json")
    for seed in policy["seed_urls"]:
        validate_https_url(seed, policy)
    return {
        "policy_schema": policy["schema"],
        "state": "gate-a-static-valid",
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--review-manifest")
    parser.add_argument("--review-manifest-sha256")
    parser.add_argument("--project-control-manifest")
    parser.add_argument("--project-control-manifest-sha256")
    args = parser.parse_args(argv)
    if args.run:
        if (not args.review_manifest or not args.review_manifest_sha256 or
                not args.project_control_manifest or
                not args.project_control_manifest_sha256):
            parser.error("--run requires Gate A and ProjectControl manifests with SHA-256")
        return run_once(args.project_root, args.review_manifest,
                        args.review_manifest_sha256,
                        args.project_control_manifest,
                        args.project_control_manifest_sha256)
    print(canonical_json(self_check(args.project_root)).decode("ascii"), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
