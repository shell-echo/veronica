#!/usr/bin/env python3
"""Acquire and inspect the exact F3B1 runtime without starting a service."""

from __future__ import annotations

import sys

# Keep the helper's own lazy imports from mutating the monitored Python cache tree.
sys.dont_write_bytecode = True

import argparse
import contextlib
import ctypes
import hashlib
import http.client
import json
import os
import platform
import pwd
import re
import resource
import signal
import ssl
import stat
import subprocess
import tarfile
import tempfile
import threading
import time
import types
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from urllib.parse import SplitResult, urlsplit


ARTIFACT_LOCK_SHA256 = "8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
TOTAL_DOWNLOAD_BYTES = 80_194_803
USER_AGENT = "veronica-tf00-f3b1/1"
HEADER_LIMIT = 64 * 1024
READ_SIZE = 1024 * 1024
WHOLE_DEADLINE = 1200
ARTIFACT_DEADLINE = 300
IO_TIMEOUT = 30
ARCHIVE_DEADLINE = 180
PIP_DEADLINE = 300
PROBE_DEADLINE = 60
SCRATCH_LIMIT = 2 * 1024**3
MEMBER_LIMIT = 20_000
FILE_LIMIT = 512 * 1024**2
ARCHIVE_EXPANDED_LIMIT = 768 * 1024**2
COMBINED_EXPANDED_LIMIT = 1024**3
OUTPUT_LIMIT = 1024 * 1024
MAX_CHILD_INVOCATIONS = 12
PRE_ACQUISITION_CHILD_INVOCATIONS = 0
ACQUISITION_CHILD_INVOCATIONS = 7
MAX_PROCESS_GROUP_MEMBERS = 8
RSS_LIMIT = 4 * 1024**3
SUCCESSOR_NAMESPACE = "feasibility/tf00/f3b1_successor_r3"
CONTRACT_ID = "tf00-f3b1-successor-failure-phase-v3"
OBSERVATION_DIGEST_BASIS = "canonical-json-with-observation_sha256-omitted"
PHASES = (
    "preflight",
    "connect",
    "request",
    "response-headers",
    "redirect-validation",
    "response-body",
    "artifact-validation",
    "archive-inspection",
    "archive-extraction",
    "runtime-probe",
    "dependency-probe",
    "cleanup",
)
FAILURE_CODES = (
    "deadline",
    "io-error",
    "protocol-error",
    "validation-error",
    "resource-limit",
    "cleanup-error",
    "unknown-phase",
)
SCOPE_RANKS = {"run": 0, "artifact": 1, "archive": 2, "runtime": 3, "dependency": 4, "cleanup": 5}
PHASE_RANKS = {
    "preflight": 0,
    "connect": 10,
    "request": 20,
    "response-headers": 30,
    "redirect-validation": 40,
    "response-body": 50,
    "artifact-validation": 60,
    "archive-inspection": 10,
    "archive-extraction": 20,
    "runtime-probe": 10,
    "dependency-probe": 20,
    "cleanup": 10,
}
EXPECTED_VERSIONS = {
    "cli": "1.8.2",
    "embedded_server": "1.31.2",
    "python": "3.14.7",
    "temporalio": "1.31.0",
}
GITHUB_REDIRECTS = {
    "temporal-cli-1.8.2-darwin-arm64": (
        "release-assets.githubusercontent.com",
        "/github-production-release-asset/559700601/6e8fa200-6b71-4e27-a1f3-970099d0bebb",
    ),
    "cpython-3.14.7-20260814-darwin-arm64": (
        "release-assets.githubusercontent.com",
        "/github-production-release-asset/162334160/c2675dbc-3ec0-418f-83f2-cb32f38f5a2a",
    ),
}
FORBIDDEN_ENVIRONMENT = {
    "all_proxy",
    "curl_ca_bundle",
    "http_proxy",
    "https_proxy",
    "netrc",
    "no_proxy",
    "pip_config_file",
    "pip_extra_index_url",
    "pip_index_url",
    "pip_trusted_host",
    "pythonhome",
    "pythonpath",
    "requests_ca_bundle",
    "ssl_cert_dir",
    "ssl_cert_file",
    "sslkeylogfile",
    "pythonpycacheprefix",
    "git_askpass",
    "ssh_askpass",
    "pip_cert",
}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
CLI_VERSION_RE = re.compile(
    r"\Atemporal version (?P<cli>[0-9]+\.[0-9]+\.[0-9]+) "
    r"\(Server (?P<server>[0-9]+\.[0-9]+\.[0-9]+), "
    r"UI (?P<ui>[0-9]+\.[0-9]+\.[0-9]+)\)\n?\Z"
)
PYTHON_VERSION_RE = re.compile(r"\APython (?P<python>[0-9]+\.[0-9]+\.[0-9]+)\n?\Z")


class AcquisitionError(RuntimeError):
    pass


class PhaseTraceError(AcquisitionError):
    pass


class PhaseTrace:
    """Emit only bounded phase facts; never persist the exception that caused a failure."""

    def __init__(self) -> None:
        self.events: list[dict] = []
        self.failures: list[dict] = []
        self.items: dict[tuple[str, int], tuple[str | None, str | None]] = {}

    @staticmethod
    def _key(event: dict) -> tuple[int, int, int, int]:
        try:
            return (
                SCOPE_RANKS[event["scope"]],
                int(event["item_ordinal"]),
                int(event["hop_ordinal"]),
                PHASE_RANKS[event["phase"]],
            )
        except (KeyError, TypeError, ValueError) as error:
            raise PhaseTraceError("unknown or malformed phase") from error

    def emit(self, scope: str, item_ordinal: int, hop_ordinal: int, phase: str) -> None:
        event = {
            "scope": scope,
            "item_ordinal": item_ordinal,
            "hop_ordinal": hop_ordinal,
            "phase": phase,
        }
        if phase not in PHASES or phase not in PHASE_RANKS or scope not in SCOPE_RANKS:
            raise PhaseTraceError("unknown phase")
        if not isinstance(item_ordinal, int) or isinstance(item_ordinal, bool) or item_ordinal < 0:
            raise PhaseTraceError("invalid item ordinal")
        if not isinstance(hop_ordinal, int) or isinstance(hop_ordinal, bool) or hop_ordinal not in (0, 1):
            raise PhaseTraceError("invalid hop ordinal")
        candidate = [*self.events, event]
        _validate_phase_prefix(candidate)
        self.events.append(event)

    def register_item(
        self,
        scope: str,
        item_ordinal: int,
        artifact_id: str | None,
        initial_host: str | None,
    ) -> None:
        if scope not in SCOPE_RANKS or not isinstance(item_ordinal, int) or item_ordinal < 0:
            raise PhaseTraceError("invalid phase item registration")
        if artifact_id is not None and (not isinstance(artifact_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", artifact_id)):
            raise PhaseTraceError("invalid artifact identity")
        if initial_host is not None and initial_host not in {"github.com", "files.pythonhosted.org"}:
            raise PhaseTraceError("invalid initial host")
        key = (scope, item_ordinal)
        if key in self.items:
            raise PhaseTraceError("phase item registration repeated")
        self.items[key] = (artifact_id, initial_host)

    def fail(self, code: str, _cause: object = None, cleanup_complete: bool = False) -> None:
        if code not in FAILURE_CODES:
            code = "unknown-phase"
        if self.events:
            current = self.events[-1]
            artifact_id, initial_host = self.items.get((current["scope"], current["item_ordinal"]), (None, None))
            self.failures.append(
                {
                    "artifact_id": artifact_id,
                    "initial_host": initial_host,
                    "phase": current["phase"],
                    "code": code,
                    "cleanup_complete": bool(cleanup_complete),
                }
            )

    def valid(self) -> bool:
        try:
            _validate_phase_prefix(self.events)
        except PhaseTraceError:
            return False
        return True

    def payload(self) -> dict:
        return {"events": list(self.events), "failures": list(self.failures)}


def sanitized_failure_code(error: BaseException, fallback: str = "validation-error") -> str:
    """Map local failures to the finite contract without persisting exception text."""
    if isinstance(error, PhaseTraceError):
        return "unknown-phase"
    message = str(error).casefold()
    if isinstance(error, (TimeoutError,)) or "deadline" in message or "timed out" in message:
        return "deadline"
    if "limit" in message or "cap" in message or "rss" in message:
        return "resource-limit"
    if isinstance(error, (OSError, ssl.SSLError)):
        return "io-error"
    if any(token in message for token in ("response", "header", "redirect", "http", "protocol")):
        return "protocol-error"
    return fallback if fallback in FAILURE_CODES else "validation-error"


def _validate_phase_prefix(events: list[dict]) -> None:
    """Validate a legal prefix of the published run-level phase graph."""
    if not events:
        return
    previous_key: tuple[int, int, int, int] | None = None
    previous: dict | None = None
    scope_seen: set[str] = set()
    artifact_items: dict[int, list[dict]] = {}
    archive_items: dict[int, list[dict]] = {}
    for event in events:
        if set(event) != {"scope", "item_ordinal", "hop_ordinal", "phase"}:
            raise PhaseTraceError("phase event fields mismatch")
        if event["scope"] not in SCOPE_RANKS or event["phase"] not in PHASES:
            raise PhaseTraceError("unknown phase")
        if not isinstance(event["item_ordinal"], int) or isinstance(event["item_ordinal"], bool) or event["item_ordinal"] < 0:
            raise PhaseTraceError("invalid item ordinal")
        if not isinstance(event["hop_ordinal"], int) or isinstance(event["hop_ordinal"], bool) or event["hop_ordinal"] not in (0, 1):
            raise PhaseTraceError("invalid hop ordinal")
        key = PhaseTrace._key(event)
        if previous_key is not None and key <= previous_key:
            raise PhaseTraceError("phase transition is not strictly increasing")
        scope = event["scope"]
        phase = event["phase"]
        if previous is not None and scope != previous["scope"]:
            allowed_next = {
                "run": "artifact",
                "artifact": "archive",
                "archive": "runtime",
                "runtime": "dependency",
                "dependency": "cleanup",
            }
            if allowed_next.get(previous["scope"]) != scope:
                raise PhaseTraceError("phase scope transition skipped or moved backwards")
        scope_seen.add(scope)
        if scope == "run":
            if event != {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}:
                raise PhaseTraceError("run phase graph mismatch")
        elif scope == "artifact":
            artifact_items.setdefault(event["item_ordinal"], []).append(event)
        elif scope == "archive":
            archive_items.setdefault(event["item_ordinal"], []).append(event)
        elif scope == "runtime":
            if event != {"scope": "runtime", "item_ordinal": 0, "hop_ordinal": 0, "phase": "runtime-probe"}:
                raise PhaseTraceError("runtime phase graph mismatch")
        elif scope == "dependency":
            if event != {"scope": "dependency", "item_ordinal": 0, "hop_ordinal": 0, "phase": "dependency-probe"}:
                raise PhaseTraceError("dependency phase graph mismatch")
        elif scope == "cleanup":
            if event != {"scope": "cleanup", "item_ordinal": 0, "hop_ordinal": 0, "phase": "cleanup"}:
                raise PhaseTraceError("cleanup phase graph mismatch")
        if previous is not None and SCOPE_RANKS[previous["scope"]] > SCOPE_RANKS[scope]:
            raise PhaseTraceError("phase scope moved backwards")
        previous_key = key
        previous = event

    if events[0] != {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}:
        raise PhaseTraceError("preflight must be first")
    if sum(1 for event in events if event["scope"] == "run") != 1:
        raise PhaseTraceError("run phase repeated")
    if "artifact" in scope_seen:
        expected_item = 0
        for ordinal in sorted(artifact_items):
            if ordinal != expected_item:
                raise PhaseTraceError("artifact ordinal skipped or repeated")
            item_events = artifact_items[ordinal]
            phases = [(item["hop_ordinal"], item["phase"]) for item in item_events]
            allowed = [
                [(0, "connect"), (0, "request"), (0, "response-headers"), (0, "response-body"), (0, "artifact-validation")],
                [(0, "connect"), (0, "request"), (0, "response-headers"), (0, "redirect-validation"),
                 (1, "connect"), (1, "request"), (1, "response-headers"), (1, "response-body"), (1, "artifact-validation")],
            ]
            if not any(candidate[: len(phases)] == phases for candidate in allowed):
                raise PhaseTraceError("artifact phase transition mismatch")
            expected_item += 1
    if "archive" in scope_seen:
        expected_item = 0
        for ordinal in sorted(archive_items):
            phases = [(item["hop_ordinal"], item["phase"]) for item in archive_items[ordinal]]
            if ordinal != expected_item or phases not in ([(0, "archive-inspection")], [(0, "archive-inspection"), (0, "archive-extraction")]):
                raise PhaseTraceError("archive phase transition mismatch")
            expected_item += 1
    if artifact_items:
        artifact_ordinals = sorted(artifact_items)
        for ordinal in artifact_ordinals[:-1] if "archive" not in scope_seen else artifact_ordinals:
            if len(artifact_items[ordinal]) not in (5, 9) or artifact_items[ordinal][-1]["phase"] != "artifact-validation":
                raise PhaseTraceError("artifact item ended before validation")
    if archive_items:
        archive_ordinals = sorted(archive_items)
        for ordinal in archive_ordinals[:-1] if "runtime" not in scope_seen else archive_ordinals:
            if len(archive_items[ordinal]) != 2 or archive_items[ordinal][-1]["phase"] != "archive-extraction":
                raise PhaseTraceError("archive item ended before extraction")


def validate_complete_phase_trace(trace: PhaseTrace) -> None:
    _validate_phase_prefix(trace.events)
    scopes = [event["scope"] for event in trace.events]
    if scopes.count("run") != 1 or scopes.count("artifact") == 0 or scopes.count("archive") == 0:
        raise PhaseTraceError("required phase scope missing")
    artifact_ordinals = {event["item_ordinal"] for event in trace.events if event["scope"] == "artifact"}
    archive_ordinals = {event["item_ordinal"] for event in trace.events if event["scope"] == "archive"}
    if len(artifact_ordinals) != 7 or len(archive_ordinals) != 2:
        raise PhaseTraceError("locked phase item count mismatch")
    if scopes[-3:] != ["runtime", "dependency", "cleanup"] or trace.failures:
        raise PhaseTraceError("phase trace is not a successful complete run")


def canonical_json_bytes(document: dict, omit_observation_digest: bool = False) -> bytes:
    value = dict(document)
    if omit_observation_digest:
        value.pop("observation_sha256", None)
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def observation_digest(document: dict) -> str:
    return "sha256:" + sha256_bytes(canonical_json_bytes(document, omit_observation_digest=True))


@dataclass(frozen=True)
class DownloadObservation:
    artifact_id: str
    size: int
    sha256: str
    initial_host: str
    redirect_count: int
    final_host: str
    final_path: str


@dataclass(frozen=True)
class ArchiveObservation:
    artifact_id: str
    member_count: int
    expanded_bytes: int


@dataclass(frozen=True)
class ArchiveEntry:
    member: tarfile.TarInfo
    name: str
    kind: str
    link_target: str | None


class ChildBudget:
    def __init__(self, initial_invocations: int = 0) -> None:
        if not 0 <= initial_invocations <= MAX_CHILD_INVOCATIONS:
            raise AcquisitionError("invalid initial child invocation count")
        self.invocations = initial_invocations

    def consume(self) -> None:
        if self.invocations >= MAX_CHILD_INVOCATIONS:
            raise AcquisitionError("child invocation cap exceeded")
        self.invocations += 1


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checked_text(path: Path) -> bytes:
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise AcquisitionError(f"cannot open regular text file: {path}") from error
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise AcquisitionError(f"non-regular or hardlinked text file: {path}")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, READ_SIZE)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
        if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev,
            after.st_ino,
            after.st_size,
            after.st_mtime_ns,
        ):
            raise AcquisitionError(f"text file changed while reading: {path}")
        data = b"".join(chunks)
    finally:
        os.close(descriptor)
    if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
        raise AcquisitionError(f"invalid final LF: {path}")
    if b"\r" in data or b"\x00" in data:
        raise AcquisitionError(f"invalid text encoding: {path}")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise AcquisitionError(f"not UTF-8: {path}") from error
    return data


def checked_root(root: Path) -> Path:
    absolute = Path(os.path.abspath(os.fspath(root)))
    try:
        details = absolute.lstat()
    except OSError as error:
        raise AcquisitionError(f"cannot inspect root: {absolute}") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        raise AcquisitionError(f"root is not a regular directory: {absolute}")
    return absolute


def load_artifact_lock(root: Path) -> dict:
    lock_path = root / "feasibility/tf00/f3/artifacts.lock.json"
    data = checked_text(lock_path)
    if sha256_bytes(data) != ARTIFACT_LOCK_SHA256:
        raise AcquisitionError("artifact lock byte Digest mismatch")
    document = json.loads(data)
    artifacts = document.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) != 7:
        raise AcquisitionError("artifact set mismatch")
    if sum(item.get("size", 0) for item in artifacts) != TOTAL_DOWNLOAD_BYTES:
        raise AcquisitionError("artifact total byte count mismatch")
    if document.get("embedded_server", {}).get("version") != EXPECTED_VERSIONS["embedded_server"]:
        raise AcquisitionError("embedded server version mismatch")
    seen_ids: set[str] = set()
    seen_names: set[str] = set()
    for item in artifacts:
        if not isinstance(item, dict):
            raise AcquisitionError("artifact entry is not an object")
        if item.get("id") in seen_ids or item.get("filename") in seen_names:
            raise AcquisitionError("artifact identity or filename duplicated")
        if not isinstance(item.get("size"), int) or isinstance(item.get("size"), bool):
            raise AcquisitionError("artifact size is not an integer")
        if not isinstance(item.get("sha256"), str) or not SHA256_RE.fullmatch(item["sha256"]):
            raise AcquisitionError("artifact Digest malformed")
        validate_initial_url(item)
        seen_ids.add(item["id"])
        seen_names.add(item["filename"])
    return document


def effective_port(parts: SplitResult) -> int:
    try:
        port = parts.port
    except ValueError as error:
        raise AcquisitionError("malformed URL port") from error
    return 443 if port is None else port


def validate_https_target(parts: SplitResult) -> None:
    if (
        parts.scheme != "https"
        or not parts.hostname
        or effective_port(parts) != 443
        or parts.username is not None
        or parts.password is not None
        or parts.fragment
    ):
        raise AcquisitionError("HTTPS target boundary mismatch")


def validate_initial_url(item: dict) -> SplitResult:
    url = item.get("url")
    if not isinstance(url, str):
        raise AcquisitionError("artifact URL missing")
    parts = urlsplit(url)
    validate_https_target(parts)
    expected_host = "github.com" if item.get("id") in GITHUB_REDIRECTS else "files.pythonhosted.org"
    if parts.hostname != expected_host or not parts.path or parts.query:
        raise AcquisitionError("initial artifact URL boundary mismatch")
    return parts


def validate_redirect(artifact_id: str, location: str) -> SplitResult:
    if artifact_id not in GITHUB_REDIRECTS:
        raise AcquisitionError("redirect forbidden for artifact")
    parts = urlsplit(location)
    validate_https_target(parts)
    expected_host, expected_path = GITHUB_REDIRECTS[artifact_id]
    if parts.hostname != expected_host or parts.path != expected_path or not parts.query:
        raise AcquisitionError("redirect target mismatch")
    return parts


def check_environment(environ: dict[str, str] | os._Environ[str]) -> None:
    forbidden = sorted(
        key
        for key in environ
        if key.casefold() in FORBIDDEN_ENVIRONMENT or key.casefold().startswith("sudo_")
    )
    if forbidden:
        raise AcquisitionError("forbidden inherited environment names: " + ", ".join(forbidden))
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise AcquisitionError("root execution is forbidden")
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise AcquisitionError("F3B1 requires macOS arm64")


def reject_tls_key_logging(context: ssl.SSLContext) -> None:
    if getattr(context, "keylog_filename", None) is not None:
        raise AcquisitionError("TLS key logging is forbidden")


@contextlib.contextmanager
def absolute_deadline(deadline: float, message: str):
    if threading.current_thread() is not threading.main_thread():
        raise AcquisitionError("hard deadline requires the main thread")
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise AcquisitionError(message)
    previous_handler = signal.getsignal(signal.SIGALRM)
    previous_delay, previous_interval = signal.getitimer(signal.ITIMER_REAL)
    if previous_delay > 0 and previous_delay <= remaining:
        yield
        return
    started = time.monotonic()
    def expire(_signum, _frame):
        raise AcquisitionError(message)

    signal.signal(signal.SIGALRM, expire)
    signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)
        if previous_delay > 0:
            restored = previous_delay - (time.monotonic() - started)
            if restored > 0:
                signal.setitimer(signal.ITIMER_REAL, restored, previous_interval)


class HeaderLimitedReader:
    def __init__(self, raw, limit: int, deadline: float):
        self.raw = raw
        self.limit = limit
        self.deadline = deadline
        self.count = 0
        self.enabled = True

    def readline(self, size: int = -1) -> bytes:
        if time.monotonic() >= self.deadline:
            raise AcquisitionError("artifact deadline exceeded while reading headers")
        data = self.raw.readline(size)
        if time.monotonic() >= self.deadline:
            raise AcquisitionError("artifact deadline exceeded while reading headers")
        if self.enabled:
            self.count += len(data)
            if self.count > self.limit:
                raise http.client.LineTooLong("response header block exceeds 64 KiB")
        return data

    def __getattr__(self, name):
        return getattr(self.raw, name)


class BoundedHTTPResponse(http.client.HTTPResponse):
    def __init__(self, sock, *, deadline: float, **kwargs):
        self.deadline = deadline
        super().__init__(sock, **kwargs)

    def begin(self) -> None:
        if self.headers is not None:
            return
        limited = HeaderLimitedReader(self.fp, HEADER_LIMIT, self.deadline)
        self.fp = limited
        try:
            super().begin()
        finally:
            limited.enabled = False


def response_header_bytes(response: http.client.HTTPResponse) -> int:
    total = len(f"HTTP/1.1 {response.status}\r\n".encode("ascii"))
    for name, value in response.getheaders():
        total += len(name.encode("latin-1")) + len(value.encode("latin-1")) + 4
    return total + 2


def open_response(
    parts: SplitResult,
    context: ssl.SSLContext,
    deadline: float,
    trace: PhaseTrace | None = None,
    item_ordinal: int = 0,
    hop_ordinal: int = 0,
) -> tuple[http.client.HTTPSConnection, http.client.HTTPResponse]:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise AcquisitionError("artifact deadline exceeded before connection")
    connection: http.client.HTTPSConnection | None = None
    try:
        connection = http.client.HTTPSConnection(
            parts.hostname,
            port=443,
            timeout=min(IO_TIMEOUT, remaining),
            context=context,
        )
        connection.response_class = lambda sock, **kwargs: BoundedHTTPResponse(
            sock,
            deadline=deadline,
            **kwargs,
        )
        target = parts.path + (("?" + parts.query) if parts.query else "")
        with absolute_deadline(deadline, "artifact deadline exceeded during TLS or headers"):
            if trace is not None:
                trace.emit("artifact", item_ordinal, hop_ordinal, "request")
            connection.putrequest("GET", target, skip_accept_encoding=True)
            connection.putheader("User-Agent", USER_AGENT)
            connection.putheader("Accept", "application/octet-stream")
            connection.endheaders()
            if trace is not None:
                trace.emit("artifact", item_ordinal, hop_ordinal, "response-headers")
            response = connection.getresponse()
    except BaseException:
        if connection is not None:
            connection.close()
        raise
    if response_header_bytes(response) > HEADER_LIMIT:
        connection.close()
        raise AcquisitionError("response header limit exceeded")
    assert connection is not None
    return connection, response


def exclusive_binary_file(path: Path):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(path, flags, 0o600)
    return os.fdopen(descriptor, "wb")


def stream_verified_body(
    response: http.client.HTTPResponse,
    destination: Path,
    expected_size: int,
    expected_sha256: str,
    deadline: float,
    connection: http.client.HTTPSConnection | None = None,
    scratch_baseline: int = 0,
) -> tuple[int, str]:
    content_length = response.getheader("Content-Length")
    if content_length is None or not content_length.isdecimal() or int(content_length) != expected_size:
        raise AcquisitionError("response Content-Length mismatch")
    encoding = response.getheader("Content-Encoding")
    if encoding not in (None, "identity"):
        raise AcquisitionError("encoded artifact response forbidden")
    digest = hashlib.sha256()
    count = 0
    prefix = bytearray()
    try:
        with exclusive_binary_file(destination) as output:
            while count < expected_size:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise AcquisitionError("artifact deadline exceeded")
                if connection is not None and connection.sock is not None:
                    connection.sock.settimeout(min(IO_TIMEOUT, remaining))
                chunk = response.read(min(READ_SIZE, expected_size - count))
                if not chunk:
                    raise AcquisitionError("partial artifact response")
                if len(prefix) < 256:
                    prefix.extend(chunk[: 256 - len(prefix)])
                count += len(chunk)
                if scratch_baseline + count > SCRATCH_LIMIT:
                    raise AcquisitionError("scratch byte cap exceeded during download")
                digest.update(chunk)
                output.write(chunk)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AcquisitionError("artifact deadline exceeded")
            if connection is not None and connection.sock is not None:
                connection.sock.settimeout(min(IO_TIMEOUT, remaining))
            if response.read(1):
                raise AcquisitionError("extra artifact response bytes")
            output.flush()
            os.fsync(output.fileno())
        lowered = bytes(prefix).lstrip().lower()
        if lowered.startswith((b"<!doctype html", b"<html")):
            raise AcquisitionError("HTML artifact replacement")
        computed = digest.hexdigest()
        if count != expected_size or computed != expected_sha256:
            raise AcquisitionError("artifact size or Digest mismatch")
        return count, computed
    except BaseException:
        try:
            destination.unlink()
        except FileNotFoundError:
            pass
        raise


def download_artifact(
    item: dict,
    destination: Path,
    context: ssl.SSLContext,
    whole_deadline: float,
    scratch_baseline: int,
    trace: PhaseTrace | None = None,
    item_ordinal: int = 0,
) -> DownloadObservation:
    started = time.monotonic()
    deadline = min(started + ARTIFACT_DEADLINE, whole_deadline)
    initial = validate_initial_url(item)
    hop_ordinal = 0
    if trace is not None:
        trace.register_item("artifact", item_ordinal, item["id"], initial.hostname or "")
        trace.emit("artifact", item_ordinal, hop_ordinal, "connect")
    try:
        connection, response = open_response(initial, context, deadline, trace, item_ordinal, hop_ordinal)
    except BaseException as error:
        if trace is not None:
            trace.fail(sanitized_failure_code(error, "io-error"), error)
        raise
    redirect_count = 0
    final = initial
    try:
        if item["id"] in GITHUB_REDIRECTS:
            if response.status != 302:
                raise AcquisitionError("GitHub artifact did not return exact 302")
            location = response.getheader("Location")
            if location is None:
                raise AcquisitionError("GitHub redirect missing Location")
            if trace is not None:
                trace.emit("artifact", item_ordinal, hop_ordinal, "redirect-validation")
            final = validate_redirect(item["id"], location)
            redirect_count = 1
            response.close()
            connection.close()
            hop_ordinal = 1
            if trace is not None:
                trace.emit("artifact", item_ordinal, hop_ordinal, "connect")
            connection, response = open_response(final, context, deadline, trace, item_ordinal, hop_ordinal)
        if response.status != 200:
            raise AcquisitionError("final artifact response is not 200")
        if trace is not None:
            trace.emit("artifact", item_ordinal, hop_ordinal, "response-body")
        size, digest = stream_verified_body(
            response,
            destination,
            item["size"],
            item["sha256"],
            deadline,
            connection,
            scratch_baseline,
        )
        if trace is not None:
            trace.emit("artifact", item_ordinal, hop_ordinal, "artifact-validation")
    except BaseException as error:
        if trace is not None:
            trace.fail(sanitized_failure_code(error), error)
        raise
    finally:
        response.close()
        connection.close()
    return DownloadObservation(
        artifact_id=item["id"],
        size=size,
        sha256=digest,
        initial_host=initial.hostname or "",
        redirect_count=redirect_count,
        final_host=final.hostname or "",
        final_path=final.path,
    )


def normalize_archive_name(name: str) -> str:
    if not name or "\x00" in name or "\\" in name or name.startswith("/"):
        raise AcquisitionError("invalid archive member name")
    raw = name[:-1] if name.endswith("/") else name
    if not raw:
        raise AcquisitionError("empty archive member name")
    pieces = raw.split("/")
    if any(piece in ("", ".", "..") for piece in pieces):
        raise AcquisitionError("archive path traversal or ambiguity")
    normalized = "/".join(unicodedata.normalize("NFC", piece) for piece in pieces)
    if normalized != raw:
        raise AcquisitionError("archive member is not NFC")
    path = PurePosixPath(normalized)
    if path.is_absolute() or ".." in path.parts:
        raise AcquisitionError("archive member escapes root")
    return path.as_posix()


def normalize_link_target(member_name: str, linkname: str, relative: bool) -> str:
    if not linkname or "\x00" in linkname or "\\" in linkname or linkname.startswith("/"):
        raise AcquisitionError("invalid archive link target")
    base = PurePosixPath(member_name).parent if relative else PurePosixPath()
    pieces: list[str] = []
    for piece in (base / PurePosixPath(linkname)).parts:
        if piece in ("", "."):
            continue
        if piece == "..":
            if not pieces:
                raise AcquisitionError("archive link escapes root")
            pieces.pop()
        else:
            normalized = unicodedata.normalize("NFC", piece)
            if normalized != piece:
                raise AcquisitionError("archive link is not NFC")
            pieces.append(piece)
    if not pieces:
        raise AcquisitionError("archive link target is empty")
    return "/".join(pieces)


def _inspect_archive(
    path: Path,
    artifact_id: str,
    deadline: float | None = None,
) -> tuple[list[ArchiveEntry], ArchiveObservation]:
    deadline = time.monotonic() + ARCHIVE_DEADLINE if deadline is None else deadline
    if time.monotonic() >= deadline:
        raise AcquisitionError("archive inspection deadline exceeded")
    entries: list[ArchiveEntry] = []
    by_name: dict[str, ArchiveEntry] = {}
    casefolded: set[str] = set()
    expanded = 0
    with tarfile.open(path, mode="r:gz") as archive:
        for index, member in enumerate(archive):
            if index >= MEMBER_LIMIT:
                raise AcquisitionError("archive member cap exceeded")
            if time.monotonic() >= deadline:
                raise AcquisitionError("archive inspection deadline exceeded")
            name = normalize_archive_name(member.name)
            folded = unicodedata.normalize("NFC", name).casefold()
            if name in by_name or folded in casefolded:
                raise AcquisitionError("duplicate or case-colliding archive member")
            if member.isdir():
                kind = "directory"
                target = None
            elif member.isreg():
                kind = "regular"
                target = None
                if member.size < 0 or member.size > FILE_LIMIT:
                    raise AcquisitionError("archive regular file size cap exceeded")
                expanded += member.size
                if expanded > ARCHIVE_EXPANDED_LIMIT:
                    raise AcquisitionError("archive expanded byte cap exceeded")
            elif member.issym():
                kind = "symlink"
                target = normalize_link_target(name, member.linkname, True)
            elif member.islnk():
                kind = "hardlink"
                target = normalize_link_target(name, member.linkname, False)
            else:
                raise AcquisitionError("unsupported archive member type")
            entry = ArchiveEntry(member=member, name=name, kind=kind, link_target=target)
            entries.append(entry)
            by_name[name] = entry
            casefolded.add(folded)
    for entry in entries:
        if entry.kind == "hardlink":
            target = by_name.get(entry.link_target or "")
            if target is None or target.kind != "regular":
                raise AcquisitionError("hardlink target is not a declared regular file")
        elif entry.kind == "symlink":
            target_name = entry.link_target
            visited = {entry.name}
            for _ in range(8):
                target = by_name.get(target_name or "")
                if target is None:
                    raise AcquisitionError("symlink target is not declared")
                if target.kind in ("regular", "directory"):
                    break
                if target.kind == "hardlink":
                    hard_target = by_name.get(target.link_target or "")
                    if hard_target is None or hard_target.kind != "regular":
                        raise AcquisitionError("symlink resolves through invalid hardlink")
                    break
                if target.name in visited:
                    raise AcquisitionError("archive symlink cycle")
                visited.add(target.name)
                target_name = target.link_target
            else:
                raise AcquisitionError("archive symlink hop cap exceeded")
    return entries, ArchiveObservation(artifact_id, len(entries), expanded)


def inspect_archive(
    path: Path,
    artifact_id: str,
    deadline: float | None = None,
) -> tuple[list[ArchiveEntry], ArchiveObservation]:
    deadline = time.monotonic() + ARCHIVE_DEADLINE if deadline is None else deadline
    with absolute_deadline(deadline, "archive inspection deadline exceeded"):
        return _inspect_archive(path, artifact_id, deadline)


def destination_for(root: Path, name: str) -> Path:
    destination = root.joinpath(*PurePosixPath(name).parts)
    resolved_parent = destination.parent.resolve()
    if not resolved_parent.is_relative_to(root.resolve()):
        raise AcquisitionError("archive destination escapes root")
    return destination


def _extract_archive(
    path: Path,
    destination: Path,
    artifact_id: str,
    deadline: float | None = None,
    scratch_baseline: int = 0,
    inspection: tuple[list[ArchiveEntry], ArchiveObservation] | None = None,
) -> ArchiveObservation:
    deadline = time.monotonic() + ARCHIVE_DEADLINE if deadline is None else deadline
    if time.monotonic() >= deadline:
        raise AcquisitionError("archive extraction deadline exceeded")
    entries, observation = inspect_archive(path, artifact_id, deadline) if inspection is None else inspection
    if scratch_baseline + observation.expanded_bytes > SCRATCH_LIMIT:
        raise AcquisitionError("scratch cap would be exceeded by archive")
    destination.mkdir(mode=0o700, parents=False, exist_ok=False)
    with tarfile.open(path, mode="r:gz") as archive:
        for entry in entries:
            if entry.kind == "directory":
                target = destination_for(destination, entry.name)
                target.mkdir(mode=0o755, parents=True, exist_ok=True)
        for entry in entries:
            if entry.kind != "regular":
                continue
            if time.monotonic() >= deadline:
                raise AcquisitionError("archive extraction deadline exceeded")
            target = destination_for(destination, entry.name)
            target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            source = archive.extractfile(entry.member)
            if source is None:
                raise AcquisitionError("archive regular member cannot be read")
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            descriptor = os.open(target, flags, 0o600)
            written = 0
            with source, os.fdopen(descriptor, "wb") as output:
                while written < entry.member.size:
                    chunk = source.read(min(READ_SIZE, entry.member.size - written))
                    if not chunk:
                        raise AcquisitionError("archive member truncated")
                    written += len(chunk)
                    if time.monotonic() >= deadline:
                        raise AcquisitionError("archive extraction deadline exceeded")
                    if scratch_baseline + written > SCRATCH_LIMIT:
                        raise AcquisitionError("scratch cap exceeded during extraction")
                    output.write(chunk)
                if source.read(1):
                    raise AcquisitionError("archive member has extra bytes")
            os.chmod(target, entry.member.mode & 0o755)
        for entry in entries:
            if entry.kind == "hardlink":
                source = destination_for(destination, entry.link_target or "")
                target = destination_for(destination, entry.name)
                target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
                os.link(source, target, follow_symlinks=False)
        for entry in entries:
            if entry.kind == "symlink":
                target = destination_for(destination, entry.name)
                target.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
                os.symlink(entry.member.linkname, target)
    return observation


def extract_archive(
    path: Path,
    destination: Path,
    artifact_id: str,
    deadline: float | None = None,
    scratch_baseline: int = 0,
    trace: PhaseTrace | None = None,
    archive_ordinal: int = 0,
) -> ArchiveObservation:
    deadline = time.monotonic() + ARCHIVE_DEADLINE if deadline is None else deadline
    with absolute_deadline(deadline, "archive extraction deadline exceeded"):
        if trace is not None:
            trace.register_item(
                "archive",
                archive_ordinal,
                artifact_id,
                "github.com" if artifact_id in GITHUB_REDIRECTS else "files.pythonhosted.org",
            )
            trace.emit("archive", archive_ordinal, 0, "archive-inspection")
        try:
            inspection = inspect_archive(path, artifact_id, deadline)
            if trace is not None:
                trace.emit("archive", archive_ordinal, 0, "archive-extraction")
            result = _extract_archive(path, destination, artifact_id, deadline, scratch_baseline, inspection)
            return result
        except BaseException as error:
            if trace is not None:
                trace.fail(sanitized_failure_code(error), error)
            raise


def scratch_bytes(root: Path) -> int:
    total = 0
    for directory, directories, files in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if not (Path(directory) / name).is_symlink()]
        for name in files:
            item = Path(directory) / name
            if item.is_symlink():
                continue
            total += item.stat().st_size
            if total > SCRATCH_LIMIT:
                raise AcquisitionError("scratch byte cap exceeded")
    return total


def apply_child_limits(forbid_descendants: bool = False) -> None:
    limits = (
        (resource.RLIMIT_NOFILE, 256),
        (resource.RLIMIT_CPU, 300),
        (resource.RLIMIT_FSIZE, 1024**3),
    )
    if forbid_descendants:
        limits += ((resource.RLIMIT_NPROC, 1),)
    for key, requested in limits:
        soft, hard = resource.getrlimit(key)
        value = requested if hard == resource.RLIM_INFINITY else min(requested, hard)
        resource.setrlimit(key, (value, value))


def apply_strict_child_limits() -> None:
    apply_child_limits(forbid_descendants=True)


class RusageInfoV0(ctypes.Structure):
    _fields_ = [
        ("ri_uuid", ctypes.c_uint8 * 16),
        ("ri_user_time", ctypes.c_uint64),
        ("ri_system_time", ctypes.c_uint64),
        ("ri_pkg_idle_wkups", ctypes.c_uint64),
        ("ri_interrupt_wkups", ctypes.c_uint64),
        ("ri_pageins", ctypes.c_uint64),
        ("ri_wired_size", ctypes.c_uint64),
        ("ri_resident_size", ctypes.c_uint64),
        ("ri_phys_footprint", ctypes.c_uint64),
        ("ri_proc_start_abstime", ctypes.c_uint64),
        ("ri_proc_exit_abstime", ctypes.c_uint64),
    ]


def process_group_resources(process_group: int) -> tuple[int, int]:
    library = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    library.proc_listallpids.argtypes = [ctypes.c_void_p, ctypes.c_int]
    library.proc_listallpids.restype = ctypes.c_int
    library.proc_pid_rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    library.proc_pid_rusage.restype = ctypes.c_int
    required = library.proc_listallpids(None, 0)
    if required <= 0:
        raise AcquisitionError("cannot size process enumeration")
    capacity = required + 256
    pids = (ctypes.c_int * capacity)()
    returned = library.proc_listallpids(pids, ctypes.sizeof(pids))
    if returned < 0:
        raise AcquisitionError("cannot enumerate processes")
    if returned >= capacity:
        raise AcquisitionError("process enumeration was truncated")
    members: list[int] = []
    for pid in pids[:returned]:
        try:
            if pid > 0 and os.getpgid(pid) == process_group:
                members.append(pid)
        except ProcessLookupError:
            continue
    resident = 0
    for pid in members:
        usage = RusageInfoV0()
        if library.proc_pid_rusage(pid, 0, ctypes.byref(usage)) != 0:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                continue
            raise AcquisitionError("cannot inspect child process RSS")
        resident += usage.ri_resident_size
    return len(members), resident


def group_is_empty(process_group: int) -> bool:
    members, _ = process_group_resources(process_group)
    return members == 0


def wait_for_empty_group(process_group: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if group_is_empty(process_group):
            return True
        time.sleep(0.05)
    return group_is_empty(process_group)


def terminate_group(process_group: int, leader: subprocess.Popen[str] | None = None) -> None:
    try:
        os.killpg(process_group, signal.SIGTERM)
    except ProcessLookupError:
        pass
    if leader is not None:
        try:
            leader.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
    try:
        empty_after_term = wait_for_empty_group(process_group, 2)
    except AcquisitionError:
        empty_after_term = False
    if empty_after_term and (leader is None or leader.poll() is not None):
        return
    try:
        os.killpg(process_group, signal.SIGKILL)
    except ProcessLookupError:
        pass
    if leader is not None:
        try:
            leader.wait(timeout=2)
        except subprocess.TimeoutExpired:
            leader.kill()
            leader.wait()
    if leader is not None and leader.poll() is None:
        leader.kill()
        leader.wait()
    if not wait_for_empty_group(process_group, 2):
        raise AcquisitionError("child process group could not be emptied")


def run_child(
    argv: list[str],
    cwd: Path,
    environment: dict[str, str],
    timeout: int,
    budget: ChildBudget,
    scratch_root: Path | None = None,
    forbid_descendants: bool = False,
    deny_network: bool = False,
) -> subprocess.CompletedProcess[str]:
    budget.consume()
    executed_argv = (
        [
            "/usr/bin/sandbox-exec",
            "-p",
            "(version 1) (deny network*) (allow default)",
            *argv,
        ]
        if deny_network
        else argv
    )
    with tempfile.TemporaryFile(dir=cwd) as stdout_file, tempfile.TemporaryFile(dir=cwd) as stderr_file:
        process = subprocess.Popen(
            executed_argv,
            cwd=cwd,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=stdout_file,
            stderr=stderr_file,
            start_new_session=True,
            preexec_fn=apply_strict_child_limits if forbid_descendants else apply_child_limits,
        )
        try:
            deadline = time.monotonic() + timeout
            next_scratch_check = time.monotonic()
            while True:
                returncode = process.poll()
                members, resident = process_group_resources(process.pid)
                if returncode is not None and members == 0:
                    break
                if returncode is not None and members != 0:
                    raise AcquisitionError("child descendant outlived group leader")
                if time.monotonic() >= deadline:
                    raise AcquisitionError("child deadline exceeded")
                if members > MAX_PROCESS_GROUP_MEMBERS:
                    raise AcquisitionError("child process-group cap exceeded")
                if resident > RSS_LIMIT:
                    raise AcquisitionError("child RSS cap exceeded")
                if scratch_root is not None and time.monotonic() >= next_scratch_check:
                    scratch_bytes(scratch_root)
                    next_scratch_check = time.monotonic() + 0.25
                time.sleep(0.05)
        except BaseException:
            terminate_group(process.pid, process)
            raise
        if not group_is_empty(process.pid):
            terminate_group(process.pid, process)
            raise AcquisitionError("child process group not empty after success")
        stdout_file.seek(0, os.SEEK_END)
        stderr_file.seek(0, os.SEEK_END)
        if stdout_file.tell() > OUTPUT_LIMIT or stderr_file.tell() > OUTPUT_LIMIT:
            raise AcquisitionError("child output cap exceeded")
        stdout_file.seek(0)
        stderr_file.seek(0)
        stdout = stdout_file.read().decode("utf-8", "strict")
        stderr = stderr_file.read().decode("utf-8", "strict")
    completed = subprocess.CompletedProcess(argv, returncode, stdout, stderr)
    if returncode != 0:
        raise AcquisitionError(f"child command failed: {Path(argv[0]).name}")
    return completed


def minimal_child_environment(scratch: Path, runtime_bin: Path | None = None) -> dict[str, str]:
    home = scratch / "home"
    temporary = scratch / "tmp"
    cache = scratch / "cache"
    for item in (home, temporary, cache):
        item.mkdir(mode=0o700, exist_ok=True)
    path = "/usr/bin:/bin:/usr/sbin:/sbin"
    if runtime_bin is not None:
        path = str(runtime_bin) + ":" + path
    return {
        "HOME": str(home),
        "TMPDIR": str(temporary),
        "PATH": path,
        "LANG": "C",
        "LC_ALL": "C",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PIP_CONFIG_FILE": os.devnull,
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PIP_NO_CACHE_DIR": "1",
        "PIP_NO_INDEX": "1",
        "PIP_CACHE_DIR": str(cache),
    }


def find_exact_name(root: Path, name: str) -> Path:
    matches = [item for item in root.rglob(name) if item.is_file() and not item.is_symlink()]
    if len(matches) != 1:
        raise AcquisitionError(f"expected exactly one extracted {name}")
    resolved = matches[0].resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise AcquisitionError("extracted executable escapes runtime root")
    return resolved


def normalized_output_digest(completed: subprocess.CompletedProcess[str]) -> str:
    return "sha256:" + sha256_bytes((completed.stdout + completed.stderr).encode("utf-8"))


def parse_cli_versions(stdout: str, stderr: str) -> tuple[str, str]:
    if stderr:
        raise AcquisitionError("Temporal CLI version command wrote stderr")
    match = CLI_VERSION_RE.fullmatch(stdout)
    if match is None:
        raise AcquisitionError("Temporal CLI version output grammar mismatch")
    cli = match.group("cli")
    server = match.group("server")
    if cli != EXPECTED_VERSIONS["cli"] or server != EXPECTED_VERSIONS["embedded_server"]:
        raise AcquisitionError("Temporal CLI or embedded Server version mismatch")
    return cli, server


def parse_python_version(stdout: str, stderr: str) -> str:
    combined = stdout + stderr
    match = PYTHON_VERSION_RE.fullmatch(combined)
    if match is None or (stdout and stderr):
        raise AcquisitionError("task-local Python version output grammar mismatch")
    version = match.group("python")
    if version != EXPECTED_VERSIONS["python"]:
        raise AcquisitionError("task-local Python version mismatch")
    return version


def validate_pip_check(stdout: str, stderr: str) -> None:
    if stdout != "No broken requirements found.\n" or stderr:
        raise AcquisitionError("offline pip check did not confirm dependency closure")


def bounded_timeout(whole_deadline: float, requested: int) -> int:
    remaining = whole_deadline - time.monotonic()
    if remaining < 1:
        raise AcquisitionError("whole F3B1 deadline exceeded")
    return max(1, min(requested, int(remaining)))


def inspect_runtime(
    scratch: Path,
    cli_root: Path,
    python_root: Path,
    wheel_items: list[dict],
    wheel_paths: dict[str, Path],
    budget: ChildBudget,
    whole_deadline: float,
    trace: PhaseTrace | None = None,
) -> tuple[dict, list[dict]]:
    if trace is not None:
        trace.register_item("runtime", 0, None, None)
        trace.emit("runtime", 0, 0, "runtime-probe")
    cli = find_exact_name(cli_root, "temporal")
    python = python_root / "python/bin/python3"
    resolved_python = python.resolve()
    if not python.exists() or not resolved_python.is_relative_to(python_root.resolve()):
        raise AcquisitionError("task-local Python executable missing or escaping")
    environment = minimal_child_environment(scratch, resolved_python.parent)
    commands: list[dict] = []

    cli_version = run_child(
        [str(cli), "--version"],
        scratch,
        environment,
        bounded_timeout(whole_deadline, PROBE_DEADLINE),
        budget,
        scratch,
        forbid_descendants=True,
        deny_network=True,
    )
    cli_observed, server_observed = parse_cli_versions(cli_version.stdout, cli_version.stderr)
    commands.append({"id": "temporal-cli-version", "exit_code": 0, "output_digest": normalized_output_digest(cli_version)})

    python_version = run_child(
        [str(resolved_python), "--version"],
        scratch,
        environment,
        bounded_timeout(whole_deadline, PROBE_DEADLINE),
        budget,
        scratch,
        forbid_descendants=True,
        deny_network=True,
    )
    python_observed = parse_python_version(python_version.stdout, python_version.stderr)
    commands.append({"id": "python-version", "exit_code": 0, "output_digest": normalized_output_digest(python_version)})

    requirements = scratch / "requirements.txt"
    if trace is not None:
        trace.register_item("dependency", 0, None, None)
        trace.emit("dependency", 0, 0, "dependency-probe")
    requirement_lines = [
        f"{wheel_paths[item['id']].as_uri()} --hash=sha256:{item['sha256']}"
        for item in wheel_items
    ]
    requirements.write_text("\n".join(requirement_lines) + "\n", encoding="utf-8")
    site_packages = scratch / "site-packages"
    site_packages.mkdir(mode=0o700)
    install = run_child(
        [
            str(resolved_python),
            "-m",
            "pip",
            "install",
            "--no-index",
            "--no-deps",
            "--require-hashes",
            "--only-binary=:all:",
            "--target",
            str(site_packages),
            "-r",
            str(requirements),
        ],
        scratch,
        environment,
        bounded_timeout(whole_deadline, PIP_DEADLINE),
        budget,
        scratch,
        forbid_descendants=True,
        deny_network=True,
    )
    commands.append({"id": "offline-hash-install", "exit_code": 0, "output_digest": normalized_output_digest(install)})

    probe_script = (
        "import importlib.metadata as m,json,sys;"
        f"sys.path.insert(0,{str(site_packages)!r});"
        "import temporalio,nexusrpc,google.protobuf,typing_extensions;"
        "names=('temporalio','nexus-rpc','protobuf','types-protobuf','typing-extensions');"
        "print(json.dumps({n:m.version(n) for n in names},sort_keys=True))"
    )
    probe = run_child(
        [str(resolved_python), "-I", "-c", probe_script],
        scratch,
        environment,
        bounded_timeout(whole_deadline, PROBE_DEADLINE),
        budget,
        scratch,
        forbid_descendants=True,
        deny_network=True,
    )
    try:
        distributions = json.loads(probe.stdout)
    except json.JSONDecodeError as error:
        raise AcquisitionError("distribution probe output malformed") from error
    if probe.stderr or probe.stdout != json.dumps(distributions, sort_keys=True) + "\n":
        raise AcquisitionError("distribution probe output grammar mismatch")
    expected_distributions = {
        "temporalio": "1.31.0",
        "nexus-rpc": "1.4.0",
        "protobuf": "7.36.0",
        "types-protobuf": "7.35.1.20260825",
        "typing-extensions": "4.16.0",
    }
    if distributions != expected_distributions:
        raise AcquisitionError("installed distribution version mismatch")
    commands.append({"id": "distribution-import-version", "exit_code": 0, "output_digest": normalized_output_digest(probe)})

    check_environment_values = dict(environment)
    check_environment_values["PYTHONPATH"] = str(site_packages)
    pip_check = run_child(
        [str(resolved_python), "-m", "pip", "check"],
        scratch,
        check_environment_values,
        bounded_timeout(whole_deadline, PROBE_DEADLINE),
        budget,
        scratch,
        forbid_descendants=True,
        deny_network=True,
    )
    validate_pip_check(pip_check.stdout, pip_check.stderr)
    commands.append({"id": "offline-pip-check", "exit_code": 0, "output_digest": normalized_output_digest(pip_check)})

    versions = {
        "cli": cli_observed,
        "embedded_server": server_observed,
        "python": python_observed,
        "temporalio": distributions["temporalio"],
        "distributions": distributions,
    }
    return versions, commands


def listener_snapshot(
    scratch: Path,
    environment: dict[str, str],
    budget: ChildBudget,
    whole_deadline: float,
) -> subprocess.CompletedProcess[str]:
    completed = run_child(
        ["/usr/sbin/lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpn"],
        scratch,
        environment,
        bounded_timeout(whole_deadline, PROBE_DEADLINE),
        budget,
        scratch,
    )
    if completed.stderr:
        raise AcquisitionError("listener snapshot wrote stderr")
    normalized = "\n".join(sorted(line for line in completed.stdout.splitlines() if line)) + "\n"
    return subprocess.CompletedProcess(completed.args, 0, normalized, "")


def recursive_state_signature(candidates: list[Path | None]) -> str:
    rows: list[str] = []
    for index, candidate in enumerate(candidates):
        if candidate is None:
            continue
        try:
            root_details = candidate.lstat()
        except FileNotFoundError:
            rows.append(f"{index}:absent")
            continue
        rows.append(
            f"{index}:root:{stat.S_IFMT(root_details.st_mode)}:{root_details.st_dev}:"
            f"{root_details.st_ino}:{root_details.st_nlink}:{root_details.st_size}:"
            f"{root_details.st_mtime_ns}:{root_details.st_ctime_ns}"
        )
        if not stat.S_ISDIR(root_details.st_mode) or stat.S_ISLNK(root_details.st_mode):
            continue
        for directory, directories, files in os.walk(candidate, followlinks=False):
            directories.sort()
            files.sort()
            directory_path = Path(directory)
            for name in [*directories, *files]:
                item = directory_path / name
                details = item.lstat()
                relative = item.relative_to(candidate).as_posix()
                rows.append(
                    f"{index}:{relative}:{stat.S_IFMT(details.st_mode)}:{details.st_dev}:"
                    f"{details.st_ino}:{details.st_nlink}:{details.st_size}:"
                    f"{details.st_mtime_ns}:{details.st_ctime_ns}"
                )
            directories[:] = [name for name in directories if not (directory_path / name).is_symlink()]
    return sha256_bytes("\n".join(rows).encode("utf-8"))


def global_state_signature(root: Path) -> str:
    user_home = Path(pwd.getpwuid(os.geteuid()).pw_dir)
    return recursive_state_signature(
        [
            user_home / "Library/Caches/pip",
            user_home / "Library/Python",
            user_home / ".cache/pip",
            user_home / ".local/lib",
            Path("/Library/Python"),
            Path(sys.pycache_prefix) / root.resolve().relative_to("/") if sys.pycache_prefix else None,
        ]
    )


def exclusive_atomic_json(path: Path, document: dict) -> None:
    if path.exists() or path.is_symlink():
        raise AcquisitionError("observation already exists")
    data = canonical_json_bytes(document)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    linked = False
    committed = False
    try:
        with exclusive_binary_file(temporary) as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        os.link(temporary, path, follow_symlinks=False)
        linked = True
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        committed = True
    except FileExistsError as error:
        raise AcquisitionError("observation exclusive create failed") from error
    finally:
        if linked and not committed:
            try:
                path.unlink()
            except FileNotFoundError:
                pass
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def verify_pre_acquisition(root: Path) -> None:
    verifier_path = root / SUCCESSOR_NAMESPACE / "verify_runtime_unit.py"
    data = checked_text(verifier_path)
    module = types.ModuleType("_tf00_f3b1_pre_acquisition_verifier")
    module.__file__ = str(verifier_path)
    module.__package__ = ""
    sys.modules[module.__name__] = module
    try:
        try:
            code = compile(data, str(verifier_path), "exec", dont_inherit=True)
            exec(code, module.__dict__)
        except (OSError, SyntaxError) as error:
            raise AcquisitionError(f"cannot load pre-acquisition verifier: {error}") from error
        try:
            module.verify(root, run_tests=False, expect_observation=False)
        except module.VerificationError as error:
            raise AcquisitionError(f"pre-acquisition verification failed: {error}") from error
    finally:
        sys.modules.pop(module.__name__, None)


def perform_acquisition(root: Path, document: dict, whole_deadline: float) -> tuple[dict, ChildBudget]:
    temporary_path: Path | None = None
    payload: dict
    trace = PhaseTrace()
    trace.emit("run", 0, 0, "preflight")
    with tempfile.TemporaryDirectory(prefix="veronica-tf00-f3b1-") as temporary_name:
        temporary_path = Path(temporary_name)
        temporary_path.chmod(0o700)
        downloads = temporary_path / "downloads"
        downloads.mkdir(mode=0o700)
        context = ssl.create_default_context()
        reject_tls_key_logging(context)
        download_observations: list[DownloadObservation] = []
        downloaded: dict[str, Path] = {}
        for item in document["artifacts"]:
            if time.monotonic() >= whole_deadline:
                raise AcquisitionError("whole F3B1 deadline exceeded")
            destination = downloads / item["filename"]
            result = download_artifact(
                item,
                destination,
                context,
                whole_deadline,
                scratch_bytes(temporary_path),
                trace,
                len(download_observations),
            )
            download_observations.append(result)
            downloaded[item["id"]] = destination
            scratch_bytes(temporary_path)
        if sum(item.size for item in download_observations) != TOTAL_DOWNLOAD_BYTES:
            raise AcquisitionError("download observation total mismatch")

        cli_id = "temporal-cli-1.8.2-darwin-arm64"
        python_id = "cpython-3.14.7-20260814-darwin-arm64"
        cli_root = temporary_path / "cli"
        python_root = temporary_path / "runtime"
        cli_scratch_baseline = scratch_bytes(temporary_path)
        cli_archive = extract_archive(
            downloaded[cli_id],
            cli_root,
            cli_id,
            min(time.monotonic() + ARCHIVE_DEADLINE, whole_deadline),
            cli_scratch_baseline,
            trace,
            0,
        )
        python_scratch_baseline = scratch_bytes(temporary_path)
        python_archive = extract_archive(
            downloaded[python_id],
            python_root,
            python_id,
            min(time.monotonic() + ARCHIVE_DEADLINE, whole_deadline),
            python_scratch_baseline,
            trace,
            1,
        )
        if cli_archive.expanded_bytes + python_archive.expanded_bytes > COMBINED_EXPANDED_LIMIT:
            raise AcquisitionError("combined archive expanded byte cap exceeded")
        scratch_bytes(temporary_path)

        wheel_items = document["artifacts"][2:]
        budget = ChildBudget(PRE_ACQUISITION_CHILD_INVOCATIONS)
        control_environment = minimal_child_environment(temporary_path)
        listeners_before = listener_snapshot(
            temporary_path,
            control_environment,
            budget,
            whole_deadline,
        )
        versions, commands = inspect_runtime(
            temporary_path,
            cli_root,
            python_root,
            wheel_items,
            downloaded,
            budget,
            whole_deadline,
            trace,
        )
        listeners_after = listener_snapshot(
            temporary_path,
            control_environment,
            budget,
            whole_deadline,
        )
        if listeners_after.stdout != listeners_before.stdout:
            raise AcquisitionError("listener snapshot changed during runtime inspection")
        if budget.invocations != ACQUISITION_CHILD_INVOCATIONS:
            raise AcquisitionError("acquisition child invocation count mismatch")
        commands = [
            {
                "id": "listener-snapshot-before",
                "exit_code": 0,
                "output_digest": normalized_output_digest(listeners_before),
            },
            *commands,
            {
                "id": "listener-snapshot-after",
                "exit_code": 0,
                "output_digest": normalized_output_digest(listeners_after),
            },
        ]
        scratch_bytes(temporary_path)
        trace.emit("cleanup", 0, 0, "cleanup")
        validate_complete_phase_trace(trace)
        payload = {
            "artifacts": [item.__dict__ for item in download_observations],
            "bindings": {
                "acceptance_authority": "veronica-repository-owner",
                "acceptance_record_digest": "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332",
                "acceptance_record_identity": "acc91327-c65a-45dd-a99b-c8e9f7ce74d0",
                "artifact_lock_digest": "sha256:" + ARTIFACT_LOCK_SHA256,
                "blueprint_digest": "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
                "blueprint_revision": "veronica-blueprint-kernel-v1-revision-0024",
                "f1_families": {
                    "T2": ["temporal-server", "python-state-machine-reference"],
                    "T3": ["temporal-server", "python-state-machine-reference"],
                },
            },
            "commands": commands,
            "deviations": [],
            "environment": {
                "architecture": platform.machine(),
                "host_os": platform.system(),
                "host_os_release": platform.mac_ver()[0],
                "effective_user": "non-root",
            },
            "extraction": [cli_archive.__dict__, python_archive.__dict__],
            "observation_kind": "tf00-f3b1-runtime-version-inspection-v1",
            "phases": trace.payload(),
            "schema_version": 1,
            "versions": versions,
        }
    if temporary_path is None or temporary_path.exists():
        raise AcquisitionError("acquisition scratch cleanup failed")
    return payload, budget


@contextlib.contextmanager
def acquisition_signal_handlers():
    previous: dict[int, object] = {}

    def interrupt(signum, _frame):
        raise AcquisitionError(f"acquisition interrupted by signal {signum}")

    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.getsignal(signum)
            signal.signal(signum, interrupt)
    except ValueError as error:
        raise AcquisitionError("acquisition must run on the main thread") from error
    try:
        yield
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)


def _execute_guarded(root: Path) -> dict:
    root = checked_root(root)
    whole_deadline = time.monotonic() + WHOLE_DEADLINE
    check_environment(os.environ)
    before_global = global_state_signature(root)
    observation_path = root / SUCCESSOR_NAMESPACE / "RUNTIME_OBSERVATION.json"
    if observation_path.exists() or observation_path.is_symlink():
        raise AcquisitionError("observation already exists")
    try:
        verify_pre_acquisition(root)
        document = load_artifact_lock(root)
        payload, budget = perform_acquisition(root, document, whole_deadline)
    except BaseException as error:
        if global_state_signature(root) != before_global:
            raise AcquisitionError("global cache or package state changed during failed acquisition") from error
        raise
    if global_state_signature(root) != before_global:
        raise AcquisitionError("global cache or package state changed")
    if budget.invocations != ACQUISITION_CHILD_INVOCATIONS:
        raise AcquisitionError("cleanup child invocation count mismatch")
    payload["cleanup"] = {
        "child_invocations": budget.invocations,
        "artifact_process_groups_empty": True,
        "global_state_unchanged": True,
        "listener_snapshot_unchanged": True,
        "scratch_removed": True,
        "service_command_executed": False,
    }
    package = root / SUCCESSOR_NAMESPACE
    digest_paths = (
        "acquire_runtime.py",
        "FAILURE_PHASE_CONTRACT.md",
        "RUNTIME_LOCK.md",
        "verify_runtime_unit.py",
        "tests/test_acquire_runtime.py",
        "tests/test_verify_runtime_unit.py",
    )
    payload["provenance"] = {
        "namespace": SUCCESSOR_NAMESPACE,
        "contract_id": CONTRACT_ID,
        "helper_sha256": sha256_bytes(checked_text(package / "acquire_runtime.py")),
        "contract_sha256": sha256_bytes(checked_text(package / "FAILURE_PHASE_CONTRACT.md")),
        "runtime_lock_sha256": sha256_bytes(checked_text(package / "RUNTIME_LOCK.md")),
        "verifier_sha256": sha256_bytes(checked_text(package / "verify_runtime_unit.py")),
        "tests_sha256": {
            relative: sha256_bytes(checked_text(package / relative))
            for relative in digest_paths[-2:]
        },
        "artifact_lock_sha256": ARTIFACT_LOCK_SHA256,
    }
    payload["observation_digest_basis"] = OBSERVATION_DIGEST_BASIS
    payload["observation_sha256"] = observation_digest(payload)
    exclusive_atomic_json(observation_path, payload)
    return payload


def execute(root: Path) -> dict:
    with acquisition_signal_handlers():
        with absolute_deadline(
            time.monotonic() + WHOLE_DEADLINE,
            "whole F3B1 deadline exceeded",
        ):
            return _execute_guarded(root)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--execute", action="store_true")
    arguments = parser.parse_args()
    if not arguments.execute:
        raise SystemExit("F3B1 acquisition requires explicit --execute")
    try:
        payload = execute(arguments.root)
    except (AcquisitionError, OSError, ssl.SSLError, tarfile.TarError, UnicodeError) as error:
        raise SystemExit(f"TF00 F3B1 acquisition failed: {error}") from error
    print(
        "TF00 F3B1 runtime version inspection completed; "
        f"{len(payload['artifacts'])} exact artifacts; no service or feasibility disposition"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
