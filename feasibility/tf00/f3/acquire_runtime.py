#!/usr/bin/env python3
"""Acquire and inspect the exact F3B1 runtime without starting a service."""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import http.client
import json
import os
import platform
import re
import resource
import signal
import ssl
import stat
import subprocess
import sys
import tarfile
import tempfile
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
PRE_ACQUISITION_CHILD_INVOCATIONS = 6
MAX_PROCESS_GROUP_MEMBERS = 8
RSS_LIMIT = 4 * 1024**3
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
}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class AcquisitionError(RuntimeError):
    pass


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
    if path.is_symlink() or not path.is_file():
        raise AcquisitionError(f"non-regular text file: {path}")
    data = path.read_bytes()
    if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
        raise AcquisitionError(f"invalid final LF: {path}")
    if b"\r" in data or b"\x00" in data:
        raise AcquisitionError(f"invalid text encoding: {path}")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise AcquisitionError(f"not UTF-8: {path}") from error
    return data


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
    forbidden = sorted(key for key in environ if key.casefold() in FORBIDDEN_ENVIRONMENT)
    if forbidden:
        raise AcquisitionError("forbidden inherited environment names: " + ", ".join(forbidden))
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise AcquisitionError("root execution is forbidden")
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise AcquisitionError("F3B1 requires macOS arm64")


def response_header_bytes(response: http.client.HTTPResponse) -> int:
    total = len(f"HTTP/1.1 {response.status}\r\n".encode("ascii"))
    for name, value in response.getheaders():
        total += len(name.encode("latin-1")) + len(value.encode("latin-1")) + 4
    return total + 2


def open_response(parts: SplitResult, context: ssl.SSLContext) -> tuple[http.client.HTTPSConnection, http.client.HTTPResponse]:
    connection = http.client.HTTPSConnection(
        parts.hostname,
        port=443,
        timeout=IO_TIMEOUT,
        context=context,
    )
    target = parts.path + (("?" + parts.query) if parts.query else "")
    try:
        connection.putrequest("GET", target, skip_accept_encoding=True)
        connection.putheader("User-Agent", USER_AGENT)
        connection.putheader("Accept", "application/octet-stream")
        connection.endheaders()
        response = connection.getresponse()
    except BaseException:
        connection.close()
        raise
    if response_header_bytes(response) > HEADER_LIMIT:
        connection.close()
        raise AcquisitionError("response header limit exceeded")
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
                if time.monotonic() >= deadline:
                    raise AcquisitionError("artifact deadline exceeded")
                chunk = response.read(min(READ_SIZE, expected_size - count))
                if not chunk:
                    raise AcquisitionError("partial artifact response")
                if len(prefix) < 256:
                    prefix.extend(chunk[: 256 - len(prefix)])
                count += len(chunk)
                digest.update(chunk)
                output.write(chunk)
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
) -> DownloadObservation:
    started = time.monotonic()
    deadline = min(started + ARTIFACT_DEADLINE, whole_deadline)
    initial = validate_initial_url(item)
    connection, response = open_response(initial, context)
    redirect_count = 0
    final = initial
    try:
        if item["id"] in GITHUB_REDIRECTS:
            if response.status != 302:
                raise AcquisitionError("GitHub artifact did not return exact 302")
            location = response.getheader("Location")
            if location is None:
                raise AcquisitionError("GitHub redirect missing Location")
            final = validate_redirect(item["id"], location)
            redirect_count = 1
            response.close()
            connection.close()
            connection, response = open_response(final, context)
        if response.status != 200:
            raise AcquisitionError("final artifact response is not 200")
        size, digest = stream_verified_body(
            response,
            destination,
            item["size"],
            item["sha256"],
            deadline,
        )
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


def inspect_archive(
    path: Path,
    artifact_id: str,
    deadline: float | None = None,
) -> tuple[list[ArchiveEntry], ArchiveObservation]:
    deadline = time.monotonic() + ARCHIVE_DEADLINE if deadline is None else deadline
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


def destination_for(root: Path, name: str) -> Path:
    destination = root.joinpath(*PurePosixPath(name).parts)
    resolved_parent = destination.parent.resolve()
    if not resolved_parent.is_relative_to(root.resolve()):
        raise AcquisitionError("archive destination escapes root")
    return destination


def extract_archive(
    path: Path,
    destination: Path,
    artifact_id: str,
    deadline: float | None = None,
) -> ArchiveObservation:
    deadline = time.monotonic() + ARCHIVE_DEADLINE if deadline is None else deadline
    entries, observation = inspect_archive(path, artifact_id, deadline)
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


def apply_child_limits() -> None:
    limits = (
        (resource.RLIMIT_NOFILE, 256),
        (resource.RLIMIT_CPU, 300),
        (resource.RLIMIT_FSIZE, 1024**3),
    )
    if hasattr(resource, "RLIMIT_NPROC"):
        limits += ((resource.RLIMIT_NPROC, 8),)
    for key, requested in limits:
        soft, hard = resource.getrlimit(key)
        value = requested if hard == resource.RLIM_INFINITY else min(requested, hard)
        resource.setrlimit(key, (value, value))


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
    library.proc_listpgrppids.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    library.proc_listpgrppids.restype = ctypes.c_int
    library.proc_pid_rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    library.proc_pid_rusage.restype = ctypes.c_int
    pids = (ctypes.c_int * (MAX_PROCESS_GROUP_MEMBERS + 1))()
    returned = library.proc_listpgrppids(process_group, pids, ctypes.sizeof(pids))
    if returned < 0:
        raise AcquisitionError("cannot enumerate child process group")
    count = returned // ctypes.sizeof(ctypes.c_int)
    resident = 0
    for pid in pids[:count]:
        usage = RusageInfoV0()
        if library.proc_pid_rusage(pid, 0, ctypes.byref(usage)) == 0:
            resident += usage.ri_resident_size
    return count, resident


def terminate_group(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=2)
        return
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=2)


def run_child(
    argv: list[str],
    cwd: Path,
    environment: dict[str, str],
    timeout: int,
    budget: ChildBudget,
) -> subprocess.CompletedProcess[str]:
    budget.consume()
    with tempfile.TemporaryFile(dir=cwd) as stdout_file, tempfile.TemporaryFile(dir=cwd) as stderr_file:
        process = subprocess.Popen(
            argv,
            cwd=cwd,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=stdout_file,
            stderr=stderr_file,
            start_new_session=True,
            preexec_fn=apply_child_limits,
        )
        try:
            deadline = time.monotonic() + timeout
            while True:
                returncode = process.poll()
                if returncode is not None:
                    break
                if time.monotonic() >= deadline:
                    raise AcquisitionError("child deadline exceeded")
                members, resident = process_group_resources(process.pid)
                if members > MAX_PROCESS_GROUP_MEMBERS:
                    raise AcquisitionError("child process-group cap exceeded")
                if resident > RSS_LIMIT:
                    raise AcquisitionError("child RSS cap exceeded")
                time.sleep(0.05)
        except BaseException:
            terminate_group(process)
            raise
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
) -> tuple[dict, list[dict]]:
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
    )
    cli_text = (cli_version.stdout + cli_version.stderr).strip()
    if EXPECTED_VERSIONS["cli"] not in cli_text:
        raise AcquisitionError("Temporal CLI version mismatch")
    commands.append({"id": "temporal-cli-version", "exit_code": 0, "output_digest": normalized_output_digest(cli_version)})

    python_version = run_child(
        [str(resolved_python), "--version"],
        scratch,
        environment,
        bounded_timeout(whole_deadline, PROBE_DEADLINE),
        budget,
    )
    python_text = (python_version.stdout + python_version.stderr).strip()
    if python_text != "Python " + EXPECTED_VERSIONS["python"]:
        raise AcquisitionError("task-local Python version mismatch")
    commands.append({"id": "python-version", "exit_code": 0, "output_digest": normalized_output_digest(python_version)})

    requirements = scratch / "requirements.txt"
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
    )
    try:
        distributions = json.loads(probe.stdout)
    except json.JSONDecodeError as error:
        raise AcquisitionError("distribution probe output malformed") from error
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
    )
    if "No broken requirements found." not in pip_check.stdout:
        raise AcquisitionError("offline pip check did not confirm dependency closure")
    commands.append({"id": "offline-pip-check", "exit_code": 0, "output_digest": normalized_output_digest(pip_check)})

    versions = {
        "cli": EXPECTED_VERSIONS["cli"],
        "embedded_server": EXPECTED_VERSIONS["embedded_server"],
        "python": EXPECTED_VERSIONS["python"],
        "temporalio": distributions["temporalio"],
        "distributions": distributions,
    }
    return versions, commands


def global_state_signature(root: Path) -> str:
    candidates = [
        Path.home() / "Library/Caches/pip",
        Path.home() / "Library/Python",
        Path(sys.pycache_prefix) / root.resolve().relative_to("/") if sys.pycache_prefix else None,
    ]
    rows: list[str] = []
    for candidate in candidates:
        if candidate is None:
            continue
        try:
            details = candidate.lstat()
        except FileNotFoundError:
            rows.append("absent")
        else:
            rows.append(f"{stat.S_IFMT(details.st_mode)}:{details.st_ino}:{details.st_size}:{details.st_mtime_ns}")
    return sha256_bytes("\n".join(rows).encode("utf-8"))


def exclusive_atomic_json(path: Path, document: dict) -> None:
    if path.exists() or path.is_symlink():
        raise AcquisitionError("observation already exists")
    data = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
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
    verifier_path = root / "feasibility/tf00/f3/verify_runtime_unit.py"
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
            module.verify(root, run_tests=True, expect_observation=False)
        except module.VerificationError as error:
            raise AcquisitionError(f"pre-acquisition verification failed: {error}") from error
    finally:
        sys.modules.pop(module.__name__, None)


def perform_acquisition(root: Path, document: dict, whole_deadline: float) -> tuple[dict, ChildBudget]:
    temporary_path: Path | None = None
    payload: dict
    with tempfile.TemporaryDirectory(prefix="veronica-tf00-f3b1-") as temporary_name:
        temporary_path = Path(temporary_name)
        temporary_path.chmod(0o700)
        downloads = temporary_path / "downloads"
        downloads.mkdir(mode=0o700)
        context = ssl.create_default_context()
        download_observations: list[DownloadObservation] = []
        downloaded: dict[str, Path] = {}
        for item in document["artifacts"]:
            if time.monotonic() >= whole_deadline:
                raise AcquisitionError("whole F3B1 deadline exceeded")
            destination = downloads / item["filename"]
            result = download_artifact(item, destination, context, whole_deadline)
            download_observations.append(result)
            downloaded[item["id"]] = destination
            scratch_bytes(temporary_path)
        if sum(item.size for item in download_observations) != TOTAL_DOWNLOAD_BYTES:
            raise AcquisitionError("download observation total mismatch")

        cli_id = "temporal-cli-1.8.2-darwin-arm64"
        python_id = "cpython-3.14.7-20260814-darwin-arm64"
        cli_root = temporary_path / "cli"
        python_root = temporary_path / "runtime"
        cli_archive = extract_archive(
            downloaded[cli_id],
            cli_root,
            cli_id,
            min(time.monotonic() + ARCHIVE_DEADLINE, whole_deadline),
        )
        python_archive = extract_archive(
            downloaded[python_id],
            python_root,
            python_id,
            min(time.monotonic() + ARCHIVE_DEADLINE, whole_deadline),
        )
        if cli_archive.expanded_bytes + python_archive.expanded_bytes > COMBINED_EXPANDED_LIMIT:
            raise AcquisitionError("combined archive expanded byte cap exceeded")
        scratch_bytes(temporary_path)

        wheel_items = document["artifacts"][2:]
        budget = ChildBudget(PRE_ACQUISITION_CHILD_INVOCATIONS)
        versions, commands = inspect_runtime(
            temporary_path,
            cli_root,
            python_root,
            wheel_items,
            downloaded,
            budget,
            whole_deadline,
        )
        scratch_bytes(temporary_path)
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
            "schema_version": 1,
            "versions": versions,
        }
    if temporary_path is None or temporary_path.exists():
        raise AcquisitionError("acquisition scratch cleanup failed")
    return payload, budget


def execute(root: Path) -> dict:
    root = root.resolve(strict=True)
    whole_deadline = time.monotonic() + WHOLE_DEADLINE
    check_environment(os.environ)
    before_global = global_state_signature(root)
    observation_path = root / "feasibility/tf00/f3/RUNTIME_OBSERVATION.json"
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
    payload["cleanup"] = {
        "child_invocations": budget.invocations,
        "global_state_unchanged": True,
        "listeners_started": False,
        "scratch_removed": True,
        "service_started": False,
    }
    exclusive_atomic_json(observation_path, payload)
    return payload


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
