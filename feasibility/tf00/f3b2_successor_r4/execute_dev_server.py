#!/usr/bin/env python3
"""Run the single F3B2 loopback development-server smoke.

The module has no import-time side effects.  It never starts a worker or workflow and only writes
the normalized observation after every cleanup assertion succeeds.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import errno
import fcntl
import hashlib
import ipaddress
import json
import os
import resource
import selectors
import signal
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import time
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Sequence


BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
ACCEPTANCE_AUTHORITY = "veronica-repository-owner"
ACCEPTANCE_RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
ACCEPTANCE_RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"
F3A_ARTIFACT_LOCK_DIGEST = "sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
F3B1_SUCCESSOR_NAMESPACE = "feasibility/tf00/f3b1_successor_r4"
F3B1_SUCCESSOR_CONTRACT_ID = "tf00-f3b1-successor-failure-phase-v4"
F3B1_SUCCESSOR_HELPER_SHA256 = "727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf"
F3B1_SUCCESSOR_CONTRACT_SHA256 = "5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88"
F3B1_SUCCESSOR_RUNTIME_LOCK_SHA256 = "3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db"
F3B1_SUCCESSOR_VERIFIER_SHA256 = "cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760"
F3B1_SUCCESSOR_TEST_ACQUIRE_SHA256 = "e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7"
F3B1_SUCCESSOR_TEST_VERIFY_SHA256 = "ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233"
F3B1_ACQUISITION_HELPER_SHA256 = F3B1_SUCCESSOR_HELPER_SHA256
CLI_VERSION = "1.8.2"
EMBEDDED_SERVER_VERSION = "1.31.2"
PYTHON_VERSION = "3.14.7"
TEMPORAL_SDK_VERSION = "1.31.0"
EXPECTED_VERSIONS = {
    "cli": CLI_VERSION,
    "embedded_server": EMBEDDED_SERVER_VERSION,
    "python": PYTHON_VERSION,
    "temporal_sdk": TEMPORAL_SDK_VERSION,
}
OBSERVATION_KIND = "tf00-f3b2-successor-dev-server-smoke-v1"
OBSERVATION_SCHEMA_VERSION = 1
WHOLE_DEADLINE_SECONDS = 300
OUTER_LIFECYCLE_DEADLINE_SECONDS = 1560
ACQUISITION_DEADLINE_SECONDS = 1200
NORMAL_CLEANUP_RESERVE_SECONDS = 60
EMERGENCY_LIFECYCLE_CLEANUP_SECONDS = 30
READINESS_TIMEOUT_SECONDS = 30
STOP_GRACE_SECONDS = 5
KILL_GRACE_SECONDS = 5
EMERGENCY_CLEANUP_GRACE_SECONDS = 0
MAX_OUTPUT_BYTES = 128 * 1024
MAX_OPEN_FILES = 256
MAX_CPU_SECONDS = 300
MAX_FILE_SIZE_BYTES = 1024**3
MAX_SCRATCH_BYTES = 2 * 1024**3
MAX_GROUP_MEMBERS = 8
MAX_GROUP_RSS_BYTES = 4 * 1024**3
OBSERVATION_FILENAME = "DEV_SERVER_OBSERVATION.json"
TECHNICAL_CANDIDATE_FILES = (
    "README.md",
    "DEV_SERVER_EXECUTION_LOCK.md",
    "execute_dev_server.py",
    "verify_dev_server_unit.py",
    "tests/test_execute_dev_server.py",
)
ALLOWED_LOOPBACK_HOSTS = frozenset(("127.0.0.1", "::1"))
REQUIRED_START_DEV_FLAGS = (
    "--db-filename",
    "--headless",
    "--ip",
    "--metrics-port",
    "--port",
    "--ui-port",
)
FORBIDDEN_RESULT_WORDS = (
    "RunOutcome",
    "CandidateDisposition",
    "HypothesisDisposition",
    "workflow_id",
    "history_id",
)
INTERRUPT_SIGNALS = frozenset((signal.SIGTERM, signal.SIGINT))
ACQUISITION_CHILDREN_UNKNOWN = "enumeration-pending"
CORESERVICES_PATH = "/System/Library/Frameworks/CoreServices.framework/CoreServices"
FS_FILE_NOT_FOUND = -43
FS_DUPLICATE_NAME = -48
FS_REFS_DIFFERENT = -1420
FS_WRITE_PERMISSION = 0x02
FS_FROM_START = 1
TEXT_ENCODING_UNKNOWN = 0xFFFF


class SmokeError(RuntimeError):
    """Raised when the bounded smoke cannot prove its contract."""


def _fail(message: str) -> None:
    raise SmokeError(message)


class Deadline:
    def __init__(self, seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        if seconds <= 0:
            _fail("deadline must be positive")
        self._clock = clock
        self.end = clock() + seconds

    @classmethod
    def from_end(
        cls, end: float, clock: Callable[[], float] = time.monotonic
    ) -> "Deadline":
        if end <= clock():
            _fail("deadline must end in the future")
        instance = cls.__new__(cls)
        instance._clock = clock
        instance.end = end
        return instance

    def remaining(self) -> float:
        value = self.end - self._clock()
        if value <= 0:
            _fail("single absolute deadline expired")
        return value

    def bounded(self, maximum: float) -> float:
        return min(maximum, self.remaining())


def validate_review_gate(value: str) -> None:
    if value != "0/0/0":
        _fail("pre-smoke review gate is not exact 0/0/0")


def require_pre_smoke_gates(
    project_control_review: str,
    previous_technical_candidate_review: str,
    runtime_handoff_correction_review: str,
    technical_correction_candidate_review: str,
) -> None:
    validate_review_gate(project_control_review)
    validate_review_gate(previous_technical_candidate_review)
    validate_review_gate(runtime_handoff_correction_review)
    validate_review_gate(technical_correction_candidate_review)


def validate_loopback_host(host: str) -> str:
    if not isinstance(host, str) or host not in ALLOWED_LOOPBACK_HOSTS:
        _fail("server bind must be the exact IPv4 or IPv6 loopback literal")
    try:
        address = ipaddress.ip_address(host)
    except ValueError as error:
        raise SmokeError("invalid loopback address") from error
    if not address.is_loopback:
        _fail("server bind is not loopback")
    return host


def validate_port(port: int) -> int:
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        _fail("server port must be a concrete TCP port")
    return port


def checked_regular(path: Path, *, executable: bool = False) -> Path:
    try:
        details = path.lstat()
    except OSError as error:
        raise SmokeError(f"cannot inspect runtime path: {path}") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        _fail("runtime executable must be a regular single-link file")
    if executable and not os.access(path, os.X_OK):
        _fail("runtime executable is not executable")
    return path


def checked_local_bytes(path: Path) -> bytes:
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise SmokeError("cannot open local candidate input") from error
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            _fail("local candidate input is not a regular single-link file")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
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
            _fail("local candidate input changed while reading")
    finally:
        os.close(descriptor)
    data = b"".join(chunks)
    if not data or b"\x00" in data or b"\r" in data:
        _fail("local candidate input bytes are invalid")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise SmokeError("local candidate input is not UTF-8") from error
    return data


def technical_candidate_signature(package: Path) -> str:
    digest = hashlib.sha256()
    for relative in TECHNICAL_CANDIDATE_FILES:
        data = checked_local_bytes(package / relative)
        digest.update(relative.encode("utf-8") + b"\x00")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def load_local_module(path: Path, name: str, *, expected_sha256: str | None = None):
    data = checked_local_bytes(path)
    if expected_sha256 is not None and hashlib.sha256(data).hexdigest() != expected_sha256:
        _fail("local helper module Digest mismatch")
    module = types.ModuleType(name)
    module.__file__ = os.fspath(path)
    module.__package__ = ""
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    sys.modules[name] = module
    try:
        exec(compile(data, os.fspath(path), "exec", dont_inherit=True), module.__dict__)
    except (ImportError, OSError, SyntaxError) as error:
        raise SmokeError("cannot load authenticated local helper") from error
    finally:
        sys.dont_write_bytecode = previous
        sys.modules.pop(name, None)
    return module


def path_below(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
    except ValueError:
        return False
    return True


def validate_package_root(root: Path) -> Path:
    package = root
    for part in ("feasibility", "tf00", "f3b2_successor_r4"):
        package /= part
        try:
            details = package.lstat()
        except OSError as error:
            raise SmokeError("cannot inspect candidate package path") from error
        if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
            _fail("candidate package path components must be regular directories")
    return package.resolve(strict=True)


def validate_task_path(path: Path, root: Path, *, executable: bool = False) -> Path:
    try:
        root_details = root.lstat()
    except OSError as error:
        raise SmokeError("cannot inspect task-local runtime root") from error
    if stat.S_ISLNK(root_details.st_mode) or not stat.S_ISDIR(root_details.st_mode):
        _fail("task-local runtime root must be a regular directory")
    checked_regular(path, executable=executable)
    root = root.resolve(strict=True)
    resolved = path.resolve(strict=True)
    if not path_below(resolved, root):
        _fail("runtime path escapes task-local root")
    return resolved


def validate_runtime_root(root: Path, scratch_parent: Path) -> Path:
    try:
        details = root.lstat()
    except OSError as error:
        raise SmokeError("cannot inspect task-local runtime root") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        _fail("runtime root must be a regular directory")
    resolved = root.resolve(strict=True)
    if not path_below(resolved, scratch_parent):
        _fail("runtime root must be below the task-local scratch parent")
    if resolved == scratch_parent.resolve(strict=True):
        _fail("runtime root must be a dedicated task-local child")
    return resolved


def validate_sdk_root(root: Path, runtime_root: Path) -> Path:
    try:
        details = root.lstat()
    except OSError as error:
        raise SmokeError("cannot inspect task-local SDK root") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        _fail("task-local SDK root must be a regular directory")
    resolved = root.resolve(strict=True)
    if resolved == runtime_root or not path_below(resolved, runtime_root):
        _fail("task-local SDK root must be below the runtime root")
    for current, directories, files in os.walk(resolved, followlinks=False):
        current_path = Path(current)
        for name in directories:
            item = current_path / name
            if item.is_symlink() or not item.is_dir():
                _fail("task-local SDK root contains a symlink or non-directory")
        for name in files:
            item = current_path / name
            item_details = item.lstat()
            if (
                stat.S_ISLNK(item_details.st_mode)
                or not stat.S_ISREG(item_details.st_mode)
                or item_details.st_nlink != 1
            ):
                _fail("task-local SDK root contains a non-regular file")
    return resolved


def validate_database_path(database: Path, scratch: Path) -> Path:
    if not database.is_absolute():
        _fail("SQLite filename must be absolute")
    scratch_resolved = scratch.resolve(strict=True)
    database_resolved = database.resolve(strict=False)
    if not path_below(database_resolved, scratch_resolved):
        _fail("SQLite filename must be below task-local scratch root")
    if database_resolved == scratch_resolved:
        _fail("SQLite filename must name a file below scratch root")
    if database.is_symlink():
        _fail("SQLite filename must not be a symlink")
    return database_resolved


def cleanup_sqlite_files(database: Path) -> None:
    for candidate in (database, Path(os.fspath(database) + "-wal"), Path(os.fspath(database) + "-shm")):
        if candidate.is_symlink():
            _fail("SQLite cleanup encountered a symlink")
        if candidate.exists():
            try:
                candidate.unlink()
            except OSError as error:
                raise SmokeError("SQLite cleanup failed") from error
        if candidate.exists() or candidate.is_symlink():
            _fail("SQLite sidecar remains after cleanup")


def scratch_bytes(scratch: Path) -> int:
    total = 0
    for current, directories, files in os.walk(scratch, followlinks=False):
        for name in directories:
            if (Path(current) / name).is_symlink():
                _fail("scratch root contains a symlink directory")
        for name in files:
            item = Path(current) / name
            if item.is_symlink():
                _fail("scratch root contains a symlink file")
            try:
                total += item.stat().st_size
            except OSError as error:
                raise SmokeError("cannot inspect scratch usage") from error
            if total > MAX_SCRATCH_BYTES:
                _fail("scratch byte cap exceeded")
    return total


def check_scratch_usage(
    root: Path | None,
    counter: Callable[[Path], int],
) -> None:
    if root is not None:
        counter(root)


def aggregate_regular_bytes(root: Path) -> int:
    total = 0
    for current, directories, files in os.walk(root, followlinks=False):
        current_path = Path(current)
        directories[:] = [
            name for name in directories if not (current_path / name).is_symlink()
        ]
        for name in files:
            item = current_path / name
            details = item.lstat()
            if stat.S_ISLNK(details.st_mode):
                continue
            if not stat.S_ISREG(details.st_mode):
                _fail("lifecycle root contains a non-regular file")
            total += details.st_size
            if total > MAX_SCRATCH_BYTES:
                _fail("aggregate lifecycle scratch byte cap exceeded")
    return total


def validate_scratch_residue(scratch: Path) -> None:
    for item in scratch.rglob("*"):
        if item.is_socket():
            _fail("socket file remains in scratch root")
    scratch_bytes(scratch)


def build_server_command(cli: Path, host: str, port: int, database: Path) -> list[str]:
    validate_loopback_host(host)
    validate_port(port)
    if not database.is_absolute():
        _fail("SQLite filename must be absolute")
    return [
        os.fspath(cli),
        "server",
        "start-dev",
        "--ip",
        host,
        "--port",
        str(port),
        "--db-filename",
        os.fspath(database),
        "--headless",
        "--ui-port",
        "0",
        "--metrics-port",
        "0",
    ]


def validate_scratch_parent(parent: Path) -> Path:
    try:
        details = parent.lstat()
    except OSError as error:
        raise SmokeError("cannot inspect scratch parent") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        _fail("scratch parent must be a regular directory")
    resolved = parent.resolve(strict=True)
    temporary_root = Path(tempfile.gettempdir()).resolve(strict=True)
    if not path_below(resolved, temporary_root):
        _fail("scratch parent is outside the task-local temporary root")
    if resolved == temporary_root:
        _fail("scratch parent must be a task-local child directory")
    return resolved


def minimal_environment(scratch: Path, cli: Path, sdk_root: Path) -> dict[str, str]:
    home = scratch / "home"
    config = scratch / "config"
    cache = scratch / "cache"
    data = scratch / "data"
    temporary = scratch / "tmp"
    for directory in (home, config, cache, data, temporary):
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return {
        "PATH": os.fspath(cli.parent),
        "HOME": os.fspath(home),
        "TMPDIR": os.fspath(temporary),
        "XDG_CONFIG_HOME": os.fspath(config),
        "XDG_CACHE_HOME": os.fspath(cache),
        "XDG_DATA_HOME": os.fspath(data),
        "LANG": "C",
        "LC_ALL": "C",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": os.fspath(sdk_root),
    }


def allocate_loopback_port(host: str) -> int:
    validate_loopback_host(host)
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((host, 0))
        return int(listener.getsockname()[1])


def normalized_listener_snapshot(
    deadline: Deadline,
    *,
    monitor_pgid: int | None = None,
    scratch_root: Path | None = None,
    scratch_counter: Callable[[Path], int] = scratch_bytes,
) -> str:
    command = ["/usr/sbin/lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpn"]
    if not Path(command[0]).is_file():
        _fail("required read-only listener snapshot command is unavailable")
    try:
        completed = run_bounded_child(
            command,
            cwd=Path.cwd(),
            environment={"PATH": "/usr/sbin:/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
            deadline=deadline,
            timeout_seconds=15,
            monitor_pgid=monitor_pgid,
            scratch_root=scratch_root,
            scratch_counter=scratch_counter,
        )
    except SmokeError as error:
        raise SmokeError("listener snapshot failed") from error
    if completed.returncode != 0 or completed.stderr:
        _fail("listener snapshot returned an error")
    lines = sorted(line for line in completed.stdout.decode("utf-8").splitlines() if line)
    return "\n".join(lines) + ("\n" if lines else "")


def verify_running_listener_delta(before: str, running: str, host: str, port: int) -> None:
    validate_loopback_host(host)
    validate_port(port)
    before_endpoints = {line for line in before.splitlines() if line.startswith("n")}
    running_endpoints = {line for line in running.splitlines() if line.startswith("n")}
    added = running_endpoints - before_endpoints
    expected = {f"n{host}:{port}", f"n[{host}]:{port}"}
    if len(added) != 1 or not added.issubset(expected):
        _fail("server exposed an unexpected UI, HTTP, metrics, wildcard, or public listener")


def _read_bounded(stream, limit: int = MAX_OUTPUT_BYTES) -> bytes:
    if stream is None:
        return b""
    if isinstance(stream, bytes):
        if len(stream) > limit:
            _fail("child output exceeds bounded limit")
        return stream
    data = stream.read(limit + 1)
    if len(data) > limit:
        _fail("child output exceeds bounded limit")
    return data


def apply_child_limits() -> None:
    """Apply only limits already below the inherited F3B1 envelope."""
    try:
        signal.pthread_sigmask(signal.SIG_UNBLOCK, INTERRUPT_SIGNALS)
    except (AttributeError, OSError) as error:
        raise SmokeError("child interrupt signals could not be unblocked") from error
    limits = (
        (resource.RLIMIT_NOFILE, MAX_OPEN_FILES),
        (resource.RLIMIT_CPU, MAX_CPU_SECONDS),
        (resource.RLIMIT_FSIZE, MAX_FILE_SIZE_BYTES),
    )
    for kind, maximum in limits:
        current_soft, current_hard = resource.getrlimit(kind)
        hard = min(current_hard, maximum) if current_hard != resource.RLIM_INFINITY else maximum
        soft = min(current_soft, hard) if current_soft != resource.RLIM_INFINITY else hard
        resource.setrlimit(kind, (soft, hard))


def probe_version(
    cli: Path,
    environment: Mapping[str, str],
    deadline: Deadline,
    *,
    scratch_root: Path | None = None,
    scratch_counter: Callable[[Path], int] = scratch_bytes,
) -> dict[str, str]:
    try:
        completed = run_bounded_child(
            [os.fspath(cli), "version"],
            cwd=cli.parent,
            environment=environment,
            deadline=deadline,
            timeout_seconds=READINESS_TIMEOUT_SECONDS,
            scratch_root=scratch_root,
            scratch_counter=scratch_counter,
        )
    except SmokeError as error:
        raise SmokeError("CLI version probe failed") from error
    if completed.returncode != 0 or completed.stderr:
        _fail("CLI version probe returned an error")
    output = completed.stdout.decode("utf-8").strip()
    prefix = "Temporal version "
    if not output.startswith(prefix):
        _fail("CLI version output grammar mismatch")
    version = output[len(prefix) :].split(" ", 1)[0]
    if version != CLI_VERSION or f"Server {EMBEDDED_SERVER_VERSION}" not in output:
        _fail("locked CLI or embedded Server version mismatch")
    return {"cli": CLI_VERSION, "embedded_server": EMBEDDED_SERVER_VERSION}


def probe_python_runtime(
    python: Path,
    sdk_root: Path,
    environment: Mapping[str, str],
    deadline: Deadline,
    *,
    scratch_root: Path | None = None,
    scratch_counter: Callable[[Path], int] = scratch_bytes,
) -> dict[str, str]:
    commands = (
        ([os.fspath(python), "--version"], "version"),
        (
            [
                os.fspath(python),
                "-c",
                "import importlib.metadata as m; print(m.version('temporalio'))",
            ],
            "sdk",
        ),
    )
    if environment.get("PYTHONPATH") != os.fspath(sdk_root):
        _fail("task-local SDK root is not the only Python path")
    values: dict[str, str] = {}
    for command, kind in commands:
        try:
            completed = run_bounded_child(
                command,
                cwd=python.parent,
                environment=environment,
                deadline=deadline,
                timeout_seconds=READINESS_TIMEOUT_SECONDS,
                scratch_root=scratch_root,
                scratch_counter=scratch_counter,
            )
        except SmokeError as error:
            raise SmokeError("task-local Python version probe failed") from error
        if completed.returncode != 0 or completed.stderr:
            _fail("task-local Python version probe returned an error")
        try:
            output = completed.stdout.decode("utf-8").strip()
        except UnicodeDecodeError as error:
            raise SmokeError("task-local Python probe is not UTF-8") from error
        if kind == "version":
            if output != f"Python {PYTHON_VERSION}":
                _fail("locked Python version mismatch")
            values["python"] = PYTHON_VERSION
        else:
            if output != TEMPORAL_SDK_VERSION:
                _fail("locked Temporal SDK version mismatch")
            values["temporal_sdk"] = TEMPORAL_SDK_VERSION
    return values


def verify_start_dev_capabilities(
    cli: Path,
    environment: Mapping[str, str],
    deadline: Deadline,
    *,
    scratch_root: Path | None = None,
    scratch_counter: Callable[[Path], int] = scratch_bytes,
) -> None:
    try:
        completed = run_bounded_child(
            [os.fspath(cli), "server", "start-dev", "--help"],
            cwd=cli.parent,
            environment=environment,
            deadline=deadline,
            timeout_seconds=READINESS_TIMEOUT_SECONDS,
            scratch_root=scratch_root,
            scratch_counter=scratch_counter,
        )
    except SmokeError as error:
        raise SmokeError("start-dev capability probe failed") from error
    if completed.returncode != 0 or completed.stderr:
        _fail("start-dev capability probe returned an error")
    try:
        help_text = completed.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise SmokeError("start-dev help is not UTF-8") from error
    for flag in REQUIRED_START_DEV_FLAGS:
        if flag not in help_text:
            _fail(f"locked start-dev flag is unsupported: {flag}")


def wait_ready(
    process: subprocess.Popen,
    host: str,
    port: int,
    deadline: Deadline,
    *,
    monitor_pgid: int | None = None,
    scratch_root: Path | None = None,
    scratch_counter: Callable[[Path], int] = scratch_bytes,
) -> None:
    validate_loopback_host(host)
    validate_port(port)
    next_scratch_check = time.monotonic()
    while True:
        if child_exited_without_reap(process.pid):
            _fail("server exited before loopback readiness")
        if monitor_pgid is not None:
            assert_group_limits(monitor_pgid)
        if scratch_root is not None and time.monotonic() >= next_scratch_check:
            check_scratch_usage(scratch_root, scratch_counter)
            next_scratch_check = time.monotonic() + 0.25
        try:
            family = socket.AF_INET6 if ":" in host else socket.AF_INET
            with socket.socket(family, socket.SOCK_STREAM) as connection:
                connection.settimeout(deadline.bounded(0.5))
                connection.connect((host, port))
            return
        except OSError:
            if deadline.remaining() <= 0:
                _fail("loopback readiness deadline expired")
            time.sleep(min(0.05, deadline.bounded(0.05)))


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


def process_group_pids(pgid: int) -> set[int]:
    if sys.platform != "darwin":
        _fail("process-group resource proof requires the locked Darwin host")
    library = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    library.proc_listpgrppids.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    library.proc_listpgrppids.restype = ctypes.c_int
    required = library.proc_listpgrppids(pgid, None, 0)
    if required < 0:
        _fail("cannot size process-group enumeration")
    capacity = required + 256
    pids = (ctypes.c_int * capacity)()
    returned = library.proc_listpgrppids(pgid, pids, ctypes.sizeof(pids))
    if returned < 0 or returned >= capacity:
        _fail("process-group enumeration failed or was truncated")
    return {pid for pid in pids[:returned] if pid > 0}


def process_group_snapshot(pgid: int) -> tuple[set[int], int]:
    members = process_group_pids(pgid)
    library = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    library.proc_pid_rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    library.proc_pid_rusage.restype = ctypes.c_int
    resident = 0
    for pid in members:
        usage = RusageInfoV0()
        if library.proc_pid_rusage(pid, 0, ctypes.byref(usage)) != 0:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                continue
            _fail("cannot inspect process-group RSS")
        resident += usage.ri_resident_size
    return members, resident


def process_group_resources(pgid: int) -> tuple[int, int]:
    members, resident = process_group_snapshot(pgid)
    return len(members), resident


def direct_child_pids(parent_pid: int | None = None) -> set[int]:
    if sys.platform != "darwin":
        _fail("direct-child ownership proof requires the locked Darwin host")
    parent_pid = os.getpid() if parent_pid is None else parent_pid
    library = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    library.proc_listchildpids.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    library.proc_listchildpids.restype = ctypes.c_int
    required = library.proc_listchildpids(parent_pid, None, 0)
    if required < 0:
        _fail("cannot size direct-child enumeration")
    capacity = required + 256
    pids = (ctypes.c_int * capacity)()
    returned = library.proc_listchildpids(parent_pid, pids, ctypes.sizeof(pids))
    if returned < 0 or returned >= capacity:
        _fail("direct-child enumeration failed or was truncated")
    return {pid for pid in pids[:returned] if pid > 0}


def assert_group_limits(pgid: int) -> None:
    members, resident = process_group_resources(pgid)
    if not 1 <= members <= MAX_GROUP_MEMBERS:
        _fail("process-group member count exceeds the locked boundary")
    if resident > MAX_GROUP_RSS_BYTES:
        _fail("process-group RSS exceeds the locked boundary")


def assert_bounded_child_group_limits(
    process: subprocess.Popen, pgid: int
) -> bool:
    settled, members, resident = inspect_owned_process_group(process, pgid)
    if settled:
        return True
    if not members:
        _fail("process-group member count exceeds the locked boundary")
    if len(members) > MAX_GROUP_MEMBERS:
        _fail("process-group member count exceeds the locked boundary")
    if resident > MAX_GROUP_RSS_BYTES:
        _fail("process-group RSS exceeds the locked boundary")
    return False


def process_group_empty(pgid: int) -> bool:
    return not process_group_pids(pgid)


class DarwinSiginfo(ctypes.Structure):
    _fields_ = [
        ("si_signo", ctypes.c_int),
        ("si_errno", ctypes.c_int),
        ("si_code", ctypes.c_int),
        ("si_pid", ctypes.c_int),
        ("si_uid", ctypes.c_uint),
        ("si_status", ctypes.c_int),
        ("si_addr", ctypes.c_void_p),
        ("si_value", ctypes.c_void_p),
        ("si_band", ctypes.c_long),
        ("_pad", ctypes.c_ulong * 7),
    ]


@dataclass
class AcquisitionChildOwnership:
    pids: frozenset[int]
    groups: frozenset[int]
    individuals: frozenset[int]
    signaling_complete: bool = False


def child_exited_without_reap(pid: int) -> bool:
    library = ctypes.CDLL(None, use_errno=True)
    try:
        waitid = library.waitid
    except AttributeError as error:
        raise SmokeError("Darwin waitid with WNOWAIT is unavailable") from error
    waitid.argtypes = [ctypes.c_int, ctypes.c_uint, ctypes.POINTER(DarwinSiginfo), ctypes.c_int]
    waitid.restype = ctypes.c_int
    information = DarwinSiginfo()
    options = os.WEXITED | os.WNOHANG | os.WNOWAIT
    if waitid(os.P_PID, pid, ctypes.byref(information), options) != 0:
        error_number = ctypes.get_errno()
        raise SmokeError("cannot inspect acquisition child without reaping") from OSError(
            error_number, os.strerror(error_number)
        )
    return information.si_pid == pid


def signal_owned_process_group(pgid: int, signum: int) -> bool:
    try:
        os.killpg(pgid, signum)
    except ProcessLookupError:
        return False
    except OSError as error:
        raise SmokeError("cannot signal owned process group") from error
    return True


def inspect_owned_process_group(
    process: subprocess.Popen, pgid: int
) -> tuple[bool, set[int], int]:
    leader_exited = child_exited_without_reap(process.pid)
    members, resident = process_group_snapshot(pgid)
    settled = leader_exited and not members - {process.pid}
    return settled, members, resident


def freeze_acquisition_child_ownership(pids: set[int]) -> AcquisitionChildOwnership:
    groups: set[int] = set()
    individuals: set[int] = set()
    own_group = os.getpgrp()
    for pid in sorted(pids):
        try:
            pgid = os.getpgid(pid)
        except ProcessLookupError:
            if not child_exited_without_reap(pid):
                _fail("acquisition child identity disappeared before ownership freeze")
            # Every immutable-helper child starts a new session. Darwin no longer exposes
            # getpgid() for its zombie leader, but the unreaped PID still reserves PGID == PID.
            groups.add(pid)
            continue
        if pgid == own_group:
            individuals.add(pid)
        else:
            groups.add(pgid)
    return AcquisitionChildOwnership(
        pids=frozenset(pids),
        groups=frozenset(groups),
        individuals=frozenset(individuals),
    )


def capture_acquisition_child_ownership() -> AcquisitionChildOwnership:
    return freeze_acquisition_child_ownership(direct_child_pids())


def terminate_unregistered_acquisition_children(
    ownership: AcquisitionChildOwnership,
) -> None:
    if not ownership.pids:
        return

    def signal_children(signum: int) -> None:
        for pid in ownership.individuals:
            try:
                os.kill(pid, signum)
            except ProcessLookupError:
                pass
        for pgid in ownership.groups:
            try:
                os.killpg(pgid, signum)
            except ProcessLookupError:
                pass

    def targets_settled() -> bool:
        exited = {pid for pid in ownership.pids if child_exited_without_reap(pid)}
        if exited != set(ownership.pids):
            return False
        for pgid in ownership.groups:
            if process_group_pids(pgid) - exited:
                return False
        return True

    def wait_for_targets(seconds: float) -> bool:
        end = time.monotonic() + seconds
        while not targets_settled() and time.monotonic() < end:
            time.sleep(0.05)
        return targets_settled()

    if not ownership.signaling_complete:
        signal_children(signal.SIGTERM)
        if not wait_for_targets(STOP_GRACE_SECONDS):
            signal_children(signal.SIGKILL)
            if not wait_for_targets(KILL_GRACE_SECONDS):
                _fail("unregistered acquisition child cleanup failed")
        ownership.signaling_complete = True

    for pid in ownership.pids:
        try:
            waited, _status = os.waitpid(pid, os.WNOHANG)
        except (ChildProcessError, ProcessLookupError):
            waited = pid
        if waited not in (0, pid):
            _fail("unexpected acquisition child reap identity")
        if waited == 0:
            _fail("acquisition child remained live after frozen escalation")
    if direct_child_pids() or any(process_group_pids(pgid) for pgid in ownership.groups):
        _fail("unregistered acquisition child cleanup failed")


def terminate_process_group(
    process: subprocess.Popen,
    pgid: int,
    deadline: Deadline,
    *,
    scratch_root: Path | None = None,
    scratch_counter: Callable[[Path], int] = scratch_bytes,
) -> tuple[bytes, bytes]:
    # Ownership remains registered until deferred interrupts are delivered after teardown.
    with deferred_interrupt_signals():
        return _terminate_process_group(
            process,
            pgid,
            deadline,
            scratch_root=scratch_root,
            scratch_counter=scratch_counter,
        )


def _terminate_process_group(
    process: subprocess.Popen,
    pgid: int,
    deadline: Deadline,
    *,
    scratch_root: Path | None = None,
    scratch_counter: Callable[[Path], int] = scratch_bytes,
) -> tuple[bytes, bytes]:
    scratch_violation = False

    def cleanup_seconds(maximum: float) -> float:
        # The caller supplies either the service deadline or the one outer emergency deadline.
        remaining = deadline.end + EMERGENCY_CLEANUP_GRACE_SECONDS - time.monotonic()
        return min(maximum, remaining) if remaining > 0 else 0.0

    def group_settled_or_unknown() -> bool:
        try:
            settled, _members, _resident = inspect_owned_process_group(process, pgid)
            return settled
        except SmokeError:
            return False

    def wait_for_group(seconds: float) -> bool:
        nonlocal scratch_violation
        end = time.monotonic() + cleanup_seconds(seconds)
        while not group_settled_or_unknown() and time.monotonic() < end:
            if scratch_root is not None:
                try:
                    check_scratch_usage(scratch_root, scratch_counter)
                except (SmokeError, OSError):
                    scratch_violation = True
                    return False
            time.sleep(min(0.05, max(0.0, end - time.monotonic())))
        return group_settled_or_unknown()

    try:
        if not group_settled_or_unknown():
            signal_owned_process_group(pgid, signal.SIGTERM)
            if not wait_for_group(STOP_GRACE_SECONDS):
                signal_owned_process_group(pgid, signal.SIGKILL)
                if not wait_for_group(KILL_GRACE_SECONDS):
                    _fail("process-group did not terminate within bounded grace")
        process.wait(timeout=cleanup_seconds(KILL_GRACE_SECONDS))
        stdout, stderr = process.communicate(timeout=cleanup_seconds(KILL_GRACE_SECONDS))
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SmokeError("process-group termination or reap failed") from error
    if scratch_violation:
        _fail("scratch byte cap exceeded during teardown")
    return _read_bounded(stdout), _read_bounded(stderr)


def run_bounded_child(
    argv: Sequence[str],
    *,
    cwd: Path,
    environment: Mapping[str, str],
    deadline: Deadline,
    timeout_seconds: float,
    monitor_pgid: int | None = None,
    scratch_root: Path | None = None,
    scratch_counter: Callable[[Path], int] = scratch_bytes,
) -> subprocess.CompletedProcess:
    """Drain bounded stdout/stderr while retaining group cleanup on timeout."""
    deadline.remaining()
    process: subprocess.Popen | None = None
    pgid: int | None = None
    try:
        with deferred_interrupt_signals():
            process = subprocess.Popen(
                list(argv),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=cwd,
                env=dict(environment),
                start_new_session=True,
                preexec_fn=apply_child_limits,
            )
            pgid = process.pid
    except BaseException as error:
        if process is not None:
            try:
                if pgid is None:
                    try:
                        pgid = os.getpgid(process.pid)
                    except ProcessLookupError:
                        process.wait()
                if pgid is not None:
                    terminate_process_group(
                        process,
                        pgid,
                        deadline,
                        scratch_root=scratch_root,
                        scratch_counter=scratch_counter,
                    )
            except BaseException as cleanup_error:
                raise SmokeError("bounded child startup cleanup failed") from cleanup_error
        if isinstance(error, (OSError, subprocess.SubprocessError)):
            raise SmokeError("bounded child could not start") from error
        raise
    selector = None
    terminated = False
    group_settled = False
    leader_reaped = False

    def reap_settled_leader() -> None:
        nonlocal leader_reaped
        if leader_reaped:
            return
        with deferred_interrupt_signals():
            process.wait(timeout=KILL_GRACE_SECONDS)
            leader_reaped = True

    try:
        selector = selectors.DefaultSelector()
        streams = {process.stdout: bytearray(), process.stderr: bytearray()}
        for stream in streams:
            if stream is not None:
                selector.register(stream, selectors.EVENT_READ)
        child_end = min(deadline.end, time.monotonic() + timeout_seconds)
        next_scratch_check = time.monotonic()
        while selector.get_map() or not group_settled:
            remaining = child_end - time.monotonic()
            if remaining <= 0:
                if not group_settled:
                    terminate_process_group(
                        process,
                        pgid,
                        deadline,
                        scratch_root=scratch_root,
                        scratch_counter=scratch_counter,
                    )
                    terminated = True
                raise SmokeError("bounded child deadline expired")
            if not group_settled:
                with deferred_interrupt_signals():
                    group_settled = assert_bounded_child_group_limits(process, pgid)
            if monitor_pgid is not None:
                assert_group_limits(monitor_pgid)
            if scratch_root is not None and time.monotonic() >= next_scratch_check:
                check_scratch_usage(scratch_root, scratch_counter)
                next_scratch_check = time.monotonic() + 0.25
            for key, _ in selector.select(timeout=min(0.25, remaining)):
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                buffer = streams[key.fileobj]
                buffer.extend(chunk)
                if len(buffer) > MAX_OUTPUT_BYTES:
                    if not group_settled:
                        terminate_process_group(
                            process,
                            pgid,
                            deadline,
                            scratch_root=scratch_root,
                            scratch_counter=scratch_counter,
                        )
                        terminated = True
                    raise SmokeError("child output exceeds bounded limit")
        reap_settled_leader()
        return subprocess.CompletedProcess(
            list(argv),
            process.returncode,
            bytes(streams.get(process.stdout, b"")),
            bytes(streams.get(process.stderr, b"")),
        )
    except BaseException as error:
        if group_settled and not leader_reaped:
            try:
                reap_settled_leader()
            except BaseException as cleanup_error:
                raise SmokeError("bounded child settled leader reap failed") from cleanup_error
        elif not terminated:
            try:
                terminate_process_group(
                    process,
                    pgid,
                    deadline,
                    scratch_root=scratch_root,
                    scratch_counter=scratch_counter,
                )
            except BaseException as cleanup_error:
                raise SmokeError("bounded child termination failed") from cleanup_error
        if isinstance(error, (OSError, subprocess.TimeoutExpired)):
            raise SmokeError("bounded child termination failed") from error
        raise
    finally:
        if selector is not None:
            selector.close()


def install_signal_handlers(
    interruption_state: dict[str, bool] | None = None,
) -> dict[int, object]:
    previous: dict[int, object] = {}

    def interrupted(signum, _frame):
        if interruption_state is not None:
            interruption_state["interrupted"] = True
        raise SmokeError(f"smoke interrupted by signal {signum}")

    try:
        for signum in INTERRUPT_SIGNALS:
            previous[signum] = signal.getsignal(signum)
            signal.signal(signum, interrupted)
    except ValueError as error:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
        raise SmokeError("smoke must run on the main thread") from error
    return previous


def restore_signal_handlers(previous: Mapping[int, object]) -> None:
    for signum, handler in previous.items():
        signal.signal(signum, handler)


@contextlib.contextmanager
def ignored_interrupt_signals():
    previous: dict[int, object] = {}
    try:
        for signum in INTERRUPT_SIGNALS:
            previous[signum] = signal.getsignal(signum)
            signal.signal(signum, signal.SIG_IGN)
    except ValueError as error:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
        raise SmokeError("cleanup must run on the main thread") from error
    try:
        yield
    finally:
        restore_signal_handlers(previous)


@contextlib.contextmanager
def deferred_interrupt_signals():
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, INTERRUPT_SIGNALS)
    except (AttributeError, OSError) as error:
        raise SmokeError("cannot defer interrupt signals for cleanup ownership") from error
    try:
        yield
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def regular_file_identity(path: Path) -> tuple[int, int]:
    try:
        details = path.lstat()
    except OSError as error:
        raise SmokeError("cannot inspect publication-owned file") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode):
        _fail("publication-owned path is not a regular file")
    return details.st_dev, details.st_ino


def fsync_directory(path: Path, descriptor: int | None = None) -> None:
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    owned_descriptor = descriptor is None
    try:
        if descriptor is None:
            descriptor = os.open(path, flags)
        try:
            os.fsync(descriptor)
        finally:
            if owned_descriptor:
                os.close(descriptor)
    except OSError as error:
        raise SmokeError("publication directory fsync failed") from error


class DarwinFileReference(ctypes.Structure):
    _fields_ = [("opaque", ctypes.c_uint8 * 80)]


def darwin_file_manager():
    if sys.platform != "darwin":
        _fail("object-referenced publication requires the locked Darwin host")
    try:
        library = ctypes.CDLL(CORESERVICES_PATH, use_errno=True)
        library.FSPathMakeRef.argtypes = [
            ctypes.c_char_p,
            ctypes.POINTER(DarwinFileReference),
            ctypes.POINTER(ctypes.c_uint8),
        ]
        library.FSPathMakeRef.restype = ctypes.c_int32
        library.FSCreateFileUnicode.argtypes = [
            ctypes.POINTER(DarwinFileReference),
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_uint16),
            ctypes.c_uint32,
            ctypes.c_void_p,
            ctypes.POINTER(DarwinFileReference),
            ctypes.c_void_p,
        ]
        library.FSCreateFileUnicode.restype = ctypes.c_int16
        library.FSOpenFork.argtypes = [
            ctypes.POINTER(DarwinFileReference),
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_uint16),
            ctypes.c_int8,
            ctypes.POINTER(ctypes.c_int),
        ]
        library.FSOpenFork.restype = ctypes.c_int16
        library.FSWriteFork.argtypes = [
            ctypes.c_int,
            ctypes.c_uint16,
            ctypes.c_int64,
            ctypes.c_ulong,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_ulong),
        ]
        library.FSWriteFork.restype = ctypes.c_int16
        library.FSFlushFork.argtypes = [ctypes.c_int]
        library.FSFlushFork.restype = ctypes.c_int16
        library.FSCloseFork.argtypes = [ctypes.c_int]
        library.FSCloseFork.restype = ctypes.c_int16
        library.FSRenameUnicode.argtypes = [
            ctypes.POINTER(DarwinFileReference),
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_uint16),
            ctypes.c_uint32,
            ctypes.POINTER(DarwinFileReference),
        ]
        library.FSRenameUnicode.restype = ctypes.c_int16
        library.FSCompareFSRefs.argtypes = [
            ctypes.POINTER(DarwinFileReference),
            ctypes.POINTER(DarwinFileReference),
        ]
        library.FSCompareFSRefs.restype = ctypes.c_int16
        library.FSDeleteObject.argtypes = [ctypes.POINTER(DarwinFileReference)]
        library.FSDeleteObject.restype = ctypes.c_int16
    except (AttributeError, OSError) as error:
        raise SmokeError("Darwin object-reference file operations are unavailable") from error
    return library


def darwin_unicode_name(name: str):
    if not name or not name.isascii() or "/" in name or "\x00" in name:
        _fail("publication name is not a non-empty ASCII leaf")
    return (ctypes.c_uint16 * len(name))(*(ord(character) for character in name))


def darwin_path_reference(path: Path, *, directory: bool = False) -> DarwinFileReference:
    library = darwin_file_manager()
    reference = DarwinFileReference()
    is_directory = ctypes.c_uint8()
    status = library.FSPathMakeRef(
        os.fsencode(path), ctypes.byref(reference), ctypes.byref(is_directory)
    )
    if status == FS_FILE_NOT_FOUND:
        raise FileNotFoundError(errno.ENOENT, "Darwin file reference path is absent", path)
    if status != 0:
        raise SmokeError("cannot create Darwin file reference") from OSError(status)
    if directory != bool(is_directory.value):
        _fail("Darwin file reference type mismatch")
    return reference


def create_darwin_file_reference(
    parent: DarwinFileReference,
    name: str,
) -> DarwinFileReference:
    library = darwin_file_manager()
    encoded_name = darwin_unicode_name(name)
    reference = DarwinFileReference()
    previous_umask = os.umask(0o077)
    try:
        status = library.FSCreateFileUnicode(
            ctypes.byref(parent),
            len(encoded_name),
            encoded_name,
            0,
            None,
            ctypes.byref(reference),
            None,
        )
    finally:
        os.umask(previous_umask)
    if status == FS_DUPLICATE_NAME:
        raise FileExistsError(errno.EEXIST, "Darwin publication name already exists", name)
    if status != 0:
        raise SmokeError("Darwin object-referenced file creation failed") from OSError(status)
    return reference


def write_darwin_file_reference(reference: DarwinFileReference, data: bytes) -> None:
    library = darwin_file_manager()
    fork = ctypes.c_int(-1)
    status = library.FSOpenFork(
        ctypes.byref(reference), 0, None, FS_WRITE_PERMISSION, ctypes.byref(fork)
    )
    if status != 0:
        raise SmokeError("Darwin publication fork open failed") from OSError(status)
    operation_error: BaseException | None = None
    try:
        payload = ctypes.create_string_buffer(data)
        written = ctypes.c_ulong()
        status = library.FSWriteFork(
            fork.value,
            FS_FROM_START,
            0,
            len(data),
            payload,
            ctypes.byref(written),
        )
        if status != 0 or written.value != len(data):
            raise SmokeError("Darwin publication fork write failed") from OSError(status)
        status = library.FSFlushFork(fork.value)
        if status != 0:
            raise SmokeError("Darwin publication fork flush failed") from OSError(status)
    except BaseException as error:
        operation_error = error
    close_status = library.FSCloseFork(fork.value)
    if close_status != 0 and operation_error is None:
        operation_error = SmokeError("Darwin publication fork close failed")
        operation_error.__cause__ = OSError(close_status)
    if operation_error is not None:
        raise operation_error


def rename_darwin_file_reference(
    reference: DarwinFileReference,
    destination_name: str,
) -> DarwinFileReference:
    library = darwin_file_manager()
    encoded_name = darwin_unicode_name(destination_name)
    renamed = DarwinFileReference()
    status = library.FSRenameUnicode(
        ctypes.byref(reference),
        len(encoded_name),
        encoded_name,
        TEXT_ENCODING_UNKNOWN,
        ctypes.byref(renamed),
    )
    if status == FS_DUPLICATE_NAME:
        raise FileExistsError(
            errno.EEXIST, "Darwin publication destination already exists", destination_name
        )
    if status != 0:
        raise SmokeError("Darwin object-referenced rename failed") from OSError(status)
    return renamed


def darwin_reference_matches_path(reference: DarwinFileReference, path: Path) -> bool:
    try:
        current = darwin_path_reference(path)
    except FileNotFoundError:
        return False
    status = darwin_file_manager().FSCompareFSRefs(
        ctypes.byref(reference), ctypes.byref(current)
    )
    if status == 0:
        return True
    if status == FS_REFS_DIFFERENT:
        return False
    raise SmokeError("Darwin file-reference comparison failed") from OSError(status)


def delete_darwin_file_reference(reference: DarwinFileReference) -> bool:
    status = darwin_file_manager().FSDeleteObject(ctypes.byref(reference))
    if status == 0:
        return True
    if status == FS_FILE_NOT_FOUND:
        return False
    raise SmokeError("Darwin object-referenced deletion failed") from OSError(status)


class PublicationState:
    def __init__(self, observation_path: Path) -> None:
        self.observation_path = observation_path
        self.parent_reference: DarwinFileReference | None = None
        self.observation_reference: DarwinFileReference | None = None
        self.observation_identity: tuple[int, int] | None = None
        self.observation_fsync_pending = False
        self.temporary_path: Path | None = None
        self.temporary_reference: DarwinFileReference | None = None
        self.temporary_identity: tuple[int, int] | None = None
        self.temporary_fsync_pending = False
        self.lock_descriptor = -1
        self.committed = False


def acquire_publication_lock(state: PublicationState) -> None:
    if state.lock_descriptor != -1:
        return
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    try:
        with deferred_interrupt_signals():
            descriptor = os.open(state.observation_path.parent, flags)
            state.lock_descriptor = descriptor
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BaseException as lock_error:
                try:
                    release_publication_lock(state)
                except BaseException as cleanup_error:
                    raise SmokeError("failed publication lock cleanup failed") from cleanup_error
                if isinstance(lock_error, OSError):
                    raise SmokeError("cannot acquire exclusive publication directory lock") from lock_error
                raise
    except OSError as error:
        raise SmokeError("cannot acquire exclusive publication directory lock") from error


def release_publication_lock(state: PublicationState) -> None:
    if state.lock_descriptor == -1:
        return
    descriptor = state.lock_descriptor
    try:
        with deferred_interrupt_signals():
            os.close(descriptor)
            state.lock_descriptor = -1
    except OSError as error:
        try:
            fcntl.fcntl(descriptor, fcntl.F_GETFD)
        except OSError as inspection_error:
            if inspection_error.errno == errno.EBADF:
                state.lock_descriptor = -1
            else:
                raise SmokeError("publication lock release state is unknown") from inspection_error
        raise SmokeError("cannot release publication directory lock") from error


def publication_cleanup_complete(state: PublicationState) -> bool:
    return (
        state.temporary_reference is None
        and state.temporary_identity is None
        and not state.temporary_fsync_pending
        and state.observation_reference is None
        and state.observation_identity is None
        and not state.observation_fsync_pending
    )


def clear_observation_ownership(state: PublicationState) -> None:
    state.observation_reference = None
    state.observation_identity = None
    state.observation_fsync_pending = False


def clear_temporary_ownership(state: PublicationState) -> None:
    state.temporary_path = None
    state.temporary_reference = None
    state.temporary_identity = None
    state.temporary_fsync_pending = False


def delete_owned_file(state: PublicationState, kind: str) -> bool:
    if state.lock_descriptor == -1:
        _fail("publication cleanup requires the exclusive directory lock")
    if kind not in ("observation", "temporary"):
        _fail("unknown publication ownership kind")
    reference = getattr(state, f"{kind}_reference")
    pending = getattr(state, f"{kind}_fsync_pending")
    if pending:
        fsync_directory(state.observation_path.parent, state.lock_descriptor)
        if kind == "observation":
            clear_observation_ownership(state)
        else:
            clear_temporary_ownership(state)
        return True
    if reference is None:
        return False
    deleted = delete_darwin_file_reference(reference)
    if not deleted:
        if kind == "observation":
            clear_observation_ownership(state)
        else:
            clear_temporary_ownership(state)
        return False
    setattr(state, f"{kind}_fsync_pending", True)
    fsync_directory(state.observation_path.parent, state.lock_descriptor)
    if kind == "observation":
        clear_observation_ownership(state)
    else:
        clear_temporary_ownership(state)
    return True


def rollback_owned_publication(state: PublicationState) -> None:
    failures: list[BaseException] = []
    acquire_publication_lock(state)
    for kind in ("temporary", "observation"):
        try:
            with deferred_interrupt_signals():
                delete_owned_file(state, kind)
        except BaseException as error:
            failures.append(error)
    if publication_cleanup_complete(state):
        try:
            release_publication_lock(state)
        except BaseException as error:
            failures.append(error)
    if failures:
        raise SmokeError("owned publication rollback failed") from failures[0]


def exclusive_atomic_json(
    path: Path, document: dict, state: PublicationState
) -> PublicationState:
    if state.observation_path != path or state.committed:
        _fail("publication ownership state mismatch")
    if (
        state.observation_identity is not None
        or state.observation_reference is not None
        or state.temporary_identity is not None
        or state.temporary_reference is not None
        or state.observation_fsync_pending
        or state.temporary_fsync_pending
    ):
        _fail("publication ownership state is not empty")
    encoded = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
    acquire_publication_lock(state)
    publication_error: BaseException | None = None
    try:
        state.parent_reference = darwin_path_reference(path.parent, directory=True)
        if path.exists() or path.is_symlink():
            _fail("observation already exists")
        with deferred_interrupt_signals():
            for _attempt in range(8):
                temporary_name = f".{path.name}.{os.urandom(16).hex()}"
                try:
                    state.temporary_reference = create_darwin_file_reference(
                        state.parent_reference, temporary_name
                    )
                except FileExistsError:
                    continue
                state.temporary_path = path.parent / temporary_name
                break
            else:
                _fail("cannot allocate object-referenced publication temporary")
        write_darwin_file_reference(state.temporary_reference, encoded)
        if not darwin_reference_matches_path(
            state.temporary_reference, state.temporary_path
        ):
            _fail("publication temporary path no longer names the owned object")
        state.temporary_identity = regular_file_identity(state.temporary_path)
        with deferred_interrupt_signals():
            state.observation_reference = rename_darwin_file_reference(
                state.temporary_reference, path.name
            )
            state.temporary_reference = None
            state.temporary_path = None
            state.temporary_identity = None
            if not darwin_reference_matches_path(state.observation_reference, path):
                _fail("object-referenced publication destination mismatch")
            state.observation_identity = regular_file_identity(path)
            fsync_directory(path.parent, state.lock_descriptor)
    except FileExistsError as error:
        publication_error = SmokeError("observation already exists")
        publication_error.__cause__ = error
    except BaseException as error:
        publication_error = error
    if publication_error is None:
        return state
    try:
        with deferred_interrupt_signals():
            rollback_owned_publication(state)
    except BaseException as cleanup_error:
        raise SmokeError("observation publication cleanup failed") from cleanup_error
    if isinstance(publication_error, (OSError, subprocess.SubprocessError)):
        raise SmokeError("observation exclusive create failed") from publication_error
    raise publication_error


def verify_owned_observation(state: PublicationState) -> None:
    if (
        state.lock_descriptor == -1
        or state.observation_reference is None
        or state.observation_identity is None
    ):
        _fail("publication commit lacks observation ownership")
    if (
        state.temporary_reference is not None
        or state.temporary_identity is not None
        or state.temporary_fsync_pending
    ):
        _fail("publication commit retains a hidden temporary")
    if state.observation_fsync_pending:
        _fail("publication commit has an unpersisted directory update")
    if not darwin_reference_matches_path(
        state.observation_reference, state.observation_path
    ):
        _fail("publication destination object changed before commit")
    if regular_file_identity(state.observation_path) != state.observation_identity:
        _fail("publication destination ownership changed before commit")


def commit_owned_publication(
    state: PublicationState,
    previous_signals: Mapping[int, object],
    completion_state: dict[str, bool],
    outer_deadline: Deadline | None = None,
) -> None:
    if outer_deadline is not None:
        outer_deadline.remaining()
    # Phase one flushes every interrupt that predates the atomic final mask transition.
    with deferred_interrupt_signals():
        if outer_deadline is not None:
            outer_deadline.remaining()
        verify_owned_observation(state)
    # Entering this second blocked section is the success commit point. Later interrupts belong to
    # the caller and are delivered only after its handlers have been restored.
    with deferred_interrupt_signals():
        if outer_deadline is not None:
            outer_deadline.remaining()
        state.committed = True
        release_publication_lock(state)
        restore_signal_handlers(previous_signals)
        completion_state["handlers_restored"] = True
        completion_state["succeeded"] = True


def make_observation(
    host: str,
    port: int,
    versions: Mapping[str, str],
    before: str,
    after: str,
    scratch_removed: bool,
    runtime_root_removed: bool,
    successor_binding: Mapping[str, object],
) -> dict:
    validate_loopback_host(host)
    validate_port(port)
    if before != after:
        _fail("listener snapshots differ")
    if not scratch_removed:
        _fail("scratch root was not removed")
    if not runtime_root_removed:
        _fail("runtime root was not removed")
    if dict(versions) != EXPECTED_VERSIONS:
        _fail("locked runtime version set is incomplete or drifted")
    if not isinstance(successor_binding, Mapping):
        _fail("F3B1 successor binding is missing")
    return {
        "bindings": {
            "acceptance_authority": ACCEPTANCE_AUTHORITY,
            "acceptance_record_digest": ACCEPTANCE_RECORD_DIGEST,
            "acceptance_record_identity": ACCEPTANCE_RECORD_ID,
            "blueprint_digest": BLUEPRINT_DIGEST,
            "blueprint_revision": BLUEPRINT_REVISION,
            "f3a_artifact_lock_digest": F3A_ARTIFACT_LOCK_DIGEST,
            "f1_families": {
                "T2": ["temporal-server", "python-state-machine-reference"],
                "T3": ["temporal-server", "python-state-machine-reference"],
            },
            "f3b1_successor": dict(successor_binding),
        },
        "cleanup": {
            "listener_snapshot_unchanged": True,
            "owned_process_group_empty": True,
            "runtime_root_removed": True,
            "scratch_removed": True,
            "socket_absent": True,
            "sqlite_removed": True,
            "temporary_root_removed": True,
        },
        "controls": {"headless": True, "http": False, "metrics": False, "news": False, "ui": False},
        "deadline": {
            "acquisition_seconds": ACQUISITION_DEADLINE_SECONDS,
            "emergency_cleanup_seconds": EMERGENCY_LIFECYCLE_CLEANUP_SECONDS,
            "normal_cleanup_reserve_seconds": NORMAL_CLEANUP_RESERVE_SECONDS,
            "outer_lifecycle_seconds": OUTER_LIFECYCLE_DEADLINE_SECONDS,
            "service_seconds": WHOLE_DEADLINE_SECONDS,
            "single_monotonic_outer": True,
        },
        "loopback": {"host": host, "port": port, "readiness": "pass"},
        "observation_kind": OBSERVATION_KIND,
        "process_group": {"owned": True, "reaped": True, "signal_escalation": ["SIGTERM", "SIGKILL"]},
        "schema_version": OBSERVATION_SCHEMA_VERSION,
        "versions": dict(versions),
    }


def _run_smoke(
    cli: Path,
    python_runtime: Path,
    sdk_root: Path,
    runtime_root: Path,
    scratch_parent: Path,
    package: Path,
    deadline: Deadline,
    aggregate_root: Path,
    lifecycle_state: dict[str, object | None],
    *,
    host: str = "127.0.0.1",
    project_control_review: str = "",
    previous_technical_candidate_review: str = "",
    runtime_handoff_correction_review: str = "",
    technical_correction_candidate_review: str = "",
) -> dict:
    require_pre_smoke_gates(
        project_control_review,
        previous_technical_candidate_review,
        runtime_handoff_correction_review,
        technical_correction_candidate_review,
    )
    validate_loopback_host(host)
    scratch_parent = validate_scratch_parent(scratch_parent)
    runtime_root = validate_runtime_root(runtime_root, scratch_parent)
    runtime_cli = validate_task_path(cli, runtime_root, executable=True)
    runtime_python = validate_task_path(python_runtime, runtime_root, executable=True)
    runtime_sdk = validate_sdk_root(sdk_root, runtime_root)
    try:
        package_details = package.lstat()
    except OSError as error:
        raise SmokeError("candidate package cannot be inspected") from error
    if stat.S_ISLNK(package_details.st_mode) or not stat.S_ISDIR(package_details.st_mode):
        _fail("candidate package must be a regular directory")
    package = package.resolve(strict=True)
    observation = package / OBSERVATION_FILENAME
    if observation.exists() or observation.is_symlink():
        _fail("observation must be absent before smoke")
    before_scratch: Path | None = None
    before_listeners = ""
    after_listeners = ""
    result: dict | None = None
    with deferred_interrupt_signals():
        scratch = Path(tempfile.mkdtemp(prefix="veronica-f3b2-smoke-", dir=scratch_parent))
        lifecycle_state["scratch"] = scratch
        scratch.chmod(0o700)
    try:
        before_scratch = scratch
        environment = minimal_environment(scratch, runtime_cli, runtime_sdk)
        aggregate_regular_bytes(aggregate_root)
        versions = probe_version(
            runtime_cli,
            environment,
            deadline,
            scratch_root=aggregate_root,
            scratch_counter=aggregate_regular_bytes,
        )
        versions.update(
            probe_python_runtime(
                runtime_python,
                runtime_sdk,
                environment,
                deadline,
                scratch_root=aggregate_root,
                scratch_counter=aggregate_regular_bytes,
            )
        )
        verify_start_dev_capabilities(
            runtime_cli,
            environment,
            deadline,
            scratch_root=aggregate_root,
            scratch_counter=aggregate_regular_bytes,
        )
        port = allocate_loopback_port(host)
        database = validate_database_path(scratch / "state" / "temporal.sqlite", scratch)
        lifecycle_state["database"] = database
        database.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        before_listeners = normalized_listener_snapshot(
            deadline,
            scratch_root=aggregate_root,
            scratch_counter=aggregate_regular_bytes,
        )
        command = build_server_command(runtime_cli, host, port, database)
        with deferred_interrupt_signals():
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=scratch,
                env=environment,
                start_new_session=True,
                preexec_fn=apply_child_limits,
            )
            lifecycle_state["process"] = process
            pgid = process.pid
            lifecycle_state["pgid"] = pgid
        wait_ready(
            process,
            host,
            port,
            deadline,
            monitor_pgid=pgid,
            scratch_root=aggregate_root,
            scratch_counter=aggregate_regular_bytes,
        )
        assert_group_limits(pgid)
        running_listeners = normalized_listener_snapshot(
            deadline,
            monitor_pgid=pgid,
            scratch_root=aggregate_root,
            scratch_counter=aggregate_regular_bytes,
        )
        verify_running_listener_delta(before_listeners, running_listeners, host, port)
        terminate_process_group(
            process,
            pgid,
            deadline,
            scratch_root=aggregate_root,
            scratch_counter=aggregate_regular_bytes,
        )
        lifecycle_state["process"] = None
        lifecycle_state["pgid"] = None
        aggregate_regular_bytes(aggregate_root)
        cleanup_sqlite_files(database)
        lifecycle_state["database"] = None
        validate_scratch_residue(scratch)
        after_listeners = normalized_listener_snapshot(
            deadline,
            scratch_root=aggregate_root,
            scratch_counter=aggregate_regular_bytes,
        )
        result = {
            "host": host,
            "port": port,
            "versions": {
                "cli": versions["cli"],
                "embedded_server": versions["embedded_server"],
                "python": PYTHON_VERSION,
                "temporal_sdk": TEMPORAL_SDK_VERSION,
            },
            "before_listeners": before_listeners,
            "after_listeners": after_listeners,
        }
    except BaseException:
        raise
    remove_lifecycle_root(scratch)
    lifecycle_state["scratch"] = None
    if before_scratch is None or before_scratch.exists():
        _fail("temporary scratch root remains")
    if result is None:
        _fail("smoke produced no result")
    return result


def verify_helper_constants(acquisition) -> None:
    expected = {
        "ARTIFACT_LOCK_SHA256": F3A_ARTIFACT_LOCK_DIGEST.removeprefix("sha256:"),
        "TOTAL_DOWNLOAD_BYTES": 80_194_803,
        "WHOLE_DEADLINE": ACQUISITION_DEADLINE_SECONDS,
        "SCRATCH_LIMIT": MAX_SCRATCH_BYTES,
        "RSS_LIMIT": MAX_GROUP_RSS_BYTES,
    }
    for name, value in expected.items():
        if getattr(acquisition, name, None) != value:
            _fail(f"immutable acquisition helper drift: {name}")
    if getattr(acquisition, "EXPECTED_VERSIONS", None) != {
        "cli": CLI_VERSION,
        "embedded_server": EMBEDDED_SERVER_VERSION,
        "python": PYTHON_VERSION,
        "temporalio": TEMPORAL_SDK_VERSION,
    }:
        _fail("immutable acquisition version set drift")


def call_immutable_acquisition_child(
    action: Callable,
    lifecycle_state: dict[str, object | None],
    *arguments,
):
    # The immutable helper has a Popen-to-try gap. Keep signals deliverable, then own any direct child
    # exposed by exceptional unwinding before the helper had a chance to register its local Popen.
    lifecycle_state["acquisition_children"] = ACQUISITION_CHILDREN_UNKNOWN
    initial = capture_acquisition_child_ownership()
    if initial.pids:
        lifecycle_state["acquisition_children"] = initial
        _fail("acquisition helper started with an unowned direct child")
    lifecycle_state["acquisition_children"] = ACQUISITION_CHILDREN_UNKNOWN
    try:
        result = action(*arguments)
    except BaseException as action_error:
        ownership = capture_acquisition_child_ownership()
        lifecycle_state["acquisition_children"] = ownership
        try:
            terminate_unregistered_acquisition_children(ownership)
            lifecycle_state["acquisition_children"] = None
        except BaseException as cleanup_error:
            raise SmokeError("immutable acquisition child cleanup failed") from cleanup_error
        raise action_error
    ownership = capture_acquisition_child_ownership()
    lifecycle_state["acquisition_children"] = ownership
    if ownership.pids:
        terminate_unregistered_acquisition_children(ownership)
        lifecycle_state["acquisition_children"] = None
        _fail("immutable acquisition helper left an unowned direct child")
    lifecycle_state["acquisition_children"] = None
    return result


def download_locked_artifact(
    acquisition,
    item: Mapping[str, object],
    destination: Path,
    context: ssl.SSLContext,
    acquisition_end: float,
    scratch_baseline: int,
):
    initial = acquisition.validate_initial_url(item)
    artifact_id = item.get("id")
    initial_host = initial.hostname
    if not isinstance(artifact_id, str) or not artifact_id:
        _fail("locked artifact ID is invalid")
    if not isinstance(initial_host, str) or not initial_host:
        _fail("locked artifact initial host is invalid")
    try:
        return acquisition.download_artifact(
            item,
            destination,
            context,
            acquisition_end,
            scratch_baseline,
        )
    except Exception as error:
        raise SmokeError(
            "locked artifact download transfer failed: "
            f"artifact_id={artifact_id} initial_host={initial_host} "
            "phase=download-transfer"
        ) from error


def acquire_runtime_bundle(
    root: Path,
    lifecycle_root: Path,
    lifecycle_state: dict[str, object | None],
    acquisition,
    acquisition_end: float,
) -> dict[str, Path]:
    document = acquisition.load_artifact_lock(root)
    bundle = lifecycle_root / "runtime-bundle"
    bundle.mkdir(mode=0o700)
    downloads = bundle / "downloads"
    downloads.mkdir(mode=0o700)
    context = ssl.create_default_context()
    acquisition.reject_tls_key_logging(context)
    downloaded: dict[str, Path] = {}
    observed = []
    for item in document["artifacts"]:
        if time.monotonic() >= acquisition_end:
            _fail("runtime acquisition deadline exceeded")
        destination = downloads / item["filename"]
        observed.append(
            download_locked_artifact(
                acquisition,
                item,
                destination,
                context,
                acquisition_end,
                aggregate_regular_bytes(lifecycle_root),
            )
        )
        downloaded[item["id"]] = destination
        aggregate_regular_bytes(lifecycle_root)
    if sum(item.size for item in observed) != acquisition.TOTAL_DOWNLOAD_BYTES:
        _fail("runtime acquisition byte total mismatch")

    cli_id = "temporal-cli-1.8.2-darwin-arm64"
    python_id = "cpython-3.14.7-20260814-darwin-arm64"
    cli_root = bundle / "cli"
    python_root = bundle / "runtime"
    cli_observation = acquisition.extract_archive(
        downloaded[cli_id],
        cli_root,
        cli_id,
        min(time.monotonic() + acquisition.ARCHIVE_DEADLINE, acquisition_end),
        aggregate_regular_bytes(lifecycle_root),
    )
    python_observation = acquisition.extract_archive(
        downloaded[python_id],
        python_root,
        python_id,
        min(time.monotonic() + acquisition.ARCHIVE_DEADLINE, acquisition_end),
        aggregate_regular_bytes(lifecycle_root),
    )
    if (
        cli_observation.expanded_bytes + python_observation.expanded_bytes
        > acquisition.COMBINED_EXPANDED_LIMIT
    ):
        _fail("combined runtime archive cap exceeded")
    aggregate_regular_bytes(lifecycle_root)

    budget = acquisition.ChildBudget(acquisition.PRE_ACQUISITION_CHILD_INVOCATIONS)
    environment = acquisition.minimal_child_environment(bundle)
    listeners_before = call_immutable_acquisition_child(
        acquisition.listener_snapshot,
        lifecycle_state,
        bundle,
        environment,
        budget,
        acquisition_end,
    )
    versions, _commands = call_immutable_acquisition_child(
        acquisition.inspect_runtime,
        lifecycle_state,
        bundle,
        cli_root,
        python_root,
        document["artifacts"][2:],
        downloaded,
        budget,
        acquisition_end,
    )
    listeners_after = call_immutable_acquisition_child(
        acquisition.listener_snapshot,
        lifecycle_state,
        bundle,
        environment,
        budget,
        acquisition_end,
    )
    if listeners_before.stdout != listeners_after.stdout:
        _fail("runtime acquisition listener snapshot changed")
    if budget.invocations != acquisition.ACQUISITION_CHILD_INVOCATIONS:
        _fail("runtime acquisition child invocation count mismatch")
    if {
        "cli": versions.get("cli"),
        "embedded_server": versions.get("embedded_server"),
        "python": versions.get("python"),
        "temporalio": versions.get("temporalio"),
    } != {
        "cli": CLI_VERSION,
        "embedded_server": EMBEDDED_SERVER_VERSION,
        "python": PYTHON_VERSION,
        "temporalio": TEMPORAL_SDK_VERSION,
    }:
        _fail("acquired runtime versions drifted")

    cli = acquisition.find_exact_name(cli_root, "temporal")
    python = (python_root / "python/bin/python3").resolve(strict=True)
    sdk_root = validate_sdk_root(bundle / "site-packages", bundle.resolve(strict=True))
    validate_task_path(cli, bundle, executable=True)
    validate_task_path(python, bundle, executable=True)
    aggregate_regular_bytes(lifecycle_root)
    return {
        "cli": cli,
        "python": python,
        "sdk_root": sdk_root,
        "runtime_root": bundle.resolve(strict=True),
    }


def remove_lifecycle_root(path: Path) -> None:
    if path.is_symlink():
        _fail("lifecycle root became a symlink")
    if path.exists():
        shutil.rmtree(path)
    if path.exists() or path.is_symlink():
        _fail("lifecycle root cleanup failed")


def emergency_lifecycle_cleanup(
    publication_state: PublicationState,
    lifecycle_state: dict[str, object | None],
    acquisition,
    parent_deadline: float | None = None,
) -> None:
    failures: list[BaseException] = []
    emergency_started = time.monotonic()
    emergency_end = emergency_started + EMERGENCY_LIFECYCLE_CLEANUP_SECONDS
    if parent_deadline is not None:
        emergency_end = min(emergency_end, parent_deadline)
        if emergency_end <= emergency_started:
            raise SmokeError("parent lifecycle deadline exhausted before emergency cleanup")

    def attempt(action: Callable[[], None]) -> bool:
        succeeded = False
        try:
            action()
            succeeded = True
        except BaseException as error:
            failures.append(error)
        if time.monotonic() >= emergency_end:
            raise SmokeError("emergency F3B2 lifecycle cleanup deadline exceeded")
        return succeeded

    with acquisition.absolute_deadline(
        emergency_end,
        "emergency F3B2 lifecycle cleanup deadline exceeded",
    ):
        with ignored_interrupt_signals():
            attempt(lambda: rollback_owned_publication(publication_state))
            acquisition_children = lifecycle_state.get("acquisition_children")
            acquisition_children_settled = acquisition_children is None
            if acquisition_children == ACQUISITION_CHILDREN_UNKNOWN:
                try:
                    acquisition_children = capture_acquisition_child_ownership()
                    lifecycle_state["acquisition_children"] = acquisition_children
                except BaseException as error:
                    failures.append(error)
            if isinstance(acquisition_children, AcquisitionChildOwnership):
                if attempt(lambda: terminate_unregistered_acquisition_children(acquisition_children)):
                    lifecycle_state["acquisition_children"] = None
                    acquisition_children_settled = True
            elif acquisition_children not in (None, ACQUISITION_CHILDREN_UNKNOWN):
                failures.append(SmokeError("unknown acquisition-child ownership state"))
            process = lifecycle_state.get("process")
            service_process_settled = process is None
            if process is not None:
                pgid = lifecycle_state.get("pgid")
                process_group = pgid if isinstance(pgid, int) else process.pid
                if attempt(
                    lambda: terminate_process_group(
                        process,
                        process_group,
                        Deadline.from_end(emergency_end),
                        scratch_root=lifecycle_state.get("lifecycle_root"),
                        scratch_counter=aggregate_regular_bytes,
                    )
                ):
                    lifecycle_state["process"] = None
                    lifecycle_state["pgid"] = None
                    service_process_settled = True
            lifecycle_root = lifecycle_state.get("lifecycle_root")
            if (
                lifecycle_root is not None
                and acquisition_children_settled
                and service_process_settled
                and attempt(lambda: remove_lifecycle_root(lifecycle_root))
            ):
                lifecycle_state["lifecycle_root"] = None
                lifecycle_state["scratch"] = None
                lifecycle_state["database"] = None
    if failures:
        raise SmokeError("emergency lifecycle cleanup failed") from failures[0]


def run_acquired_smoke(
    root: Path,
    scratch_parent: Path,
    *,
    host: str = "127.0.0.1",
    project_control_review: str = "",
    previous_technical_candidate_review: str = "",
    runtime_handoff_correction_review: str = "",
    technical_correction_candidate_review: str = "",
) -> dict:
    require_pre_smoke_gates(
        project_control_review,
        previous_technical_candidate_review,
        runtime_handoff_correction_review,
        technical_correction_candidate_review,
    )
    outer_started = time.monotonic()
    outer_end = outer_started + OUTER_LIFECYCLE_DEADLINE_SECONDS
    acquisition_end = outer_started + ACQUISITION_DEADLINE_SECONDS
    root = Path(os.path.abspath(os.fspath(root)))
    try:
        root_details = root.lstat()
    except OSError as error:
        raise SmokeError("cannot inspect repository root") from error
    if stat.S_ISLNK(root_details.st_mode) or not stat.S_ISDIR(root_details.st_mode):
        _fail("repository root must be a regular directory")
    root = root.resolve(strict=True)
    package = validate_package_root(root)
    candidate_signature = technical_candidate_signature(package)
    scratch_parent = validate_scratch_parent(scratch_parent)
    observation = package / OBSERVATION_FILENAME
    if observation.exists() or observation.is_symlink():
        _fail("observation must be absent before acquired smoke")
    interruption_state = {"interrupted": False}
    previous_signals: dict[int, object] = {}
    completion_state = {"handlers_restored": False, "succeeded": False}
    lifecycle_root: Path | None = None
    acquisition = None
    publication_state = PublicationState(observation)
    lifecycle_state: dict[str, object | None] = {
        "acquisition_children": None,
        "database": None,
        "lifecycle_root": None,
        "pgid": None,
        "process": None,
        "scratch": None,
    }
    document: dict | None = None
    try:
        acquisition = load_local_module(
            root / F3B1_SUCCESSOR_NAMESPACE / "acquire_runtime.py",
            "_tf00_f3b1_successor_r4_acquisition_helper",
            expected_sha256=F3B1_ACQUISITION_HELPER_SHA256,
        )
        verifier = load_local_module(
            package / "verify_dev_server_unit.py", "_tf00_f3b2_final_verifier"
        )
        verify_helper_constants(acquisition)
        acquisition.check_environment(os.environ)
        before_global = acquisition.global_state_signature(root)
        outer_deadline_context = acquisition.absolute_deadline(
            outer_end, "outer F3B2 lifecycle deadline exceeded"
        )
        outer_deadline_context.__enter__()
        try:
            previous_signals = install_signal_handlers(interruption_state)
            before_listeners = normalized_listener_snapshot(
                Deadline.from_end(acquisition_end)
            )
            with deferred_interrupt_signals():
                lifecycle_root = Path(
                    tempfile.mkdtemp(prefix="veronica-f3b2-lifecycle-", dir=scratch_parent)
                )
                lifecycle_state["lifecycle_root"] = lifecycle_root
                lifecycle_root.chmod(0o700)
            try:
                verifier.verify(
                    root,
                    run_tests=False,
                    expect_observation=False,
                    verify_projection=True,
                    projection_parent=lifecycle_root,
                )
            except Exception as error:
                raise SmokeError("pre-smoke candidate verification failed") from error
            aggregate_regular_bytes(lifecycle_root)
            runtime = acquire_runtime_bundle(
                root,
                lifecycle_root,
                lifecycle_state,
                acquisition,
                acquisition_end,
            )
            service_end = min(
                time.monotonic() + WHOLE_DEADLINE_SECONDS,
                outer_end - NORMAL_CLEANUP_RESERVE_SECONDS,
            )
            if service_end <= time.monotonic():
                _fail("normal lifecycle cleanup reserve was exhausted")
            evidence = _run_smoke(
                runtime["cli"],
                runtime["python"],
                runtime["sdk_root"],
                runtime["runtime_root"],
                lifecycle_root,
                package,
                Deadline.from_end(service_end),
                lifecycle_root,
                lifecycle_state,
                host=host,
                project_control_review=project_control_review,
                previous_technical_candidate_review=previous_technical_candidate_review,
                runtime_handoff_correction_review=runtime_handoff_correction_review,
                technical_correction_candidate_review=technical_correction_candidate_review,
            )
            aggregate_regular_bytes(lifecycle_root)
            with deferred_interrupt_signals():
                remove_lifecycle_root(lifecycle_root)
                lifecycle_state["lifecycle_root"] = None
                lifecycle_state["scratch"] = None
                lifecycle_state["database"] = None
            if technical_candidate_signature(package) != candidate_signature:
                _fail("technical candidate bytes drifted during smoke")
            after_listeners = normalized_listener_snapshot(
                Deadline.from_end(outer_end)
            )
            if before_listeners != after_listeners:
                _fail("outer lifecycle listener snapshot changed")
            if acquisition.global_state_signature(root) != before_global:
                _fail("global cache or package state changed")
            successor_binding = verifier.load_r4_binding(root)
            document = make_observation(
                evidence["host"],
                evidence["port"],
                evidence["versions"],
                before_listeners,
                after_listeners,
                scratch_removed=True,
                runtime_root_removed=True,
                successor_binding=successor_binding,
            )
            for forbidden in FORBIDDEN_RESULT_WORDS:
                if forbidden in json.dumps(document, sort_keys=True):
                    _fail("observation contains forbidden private result identity")
            exclusive_atomic_json(observation, document, publication_state)
            try:
                verifier.verify(
                    root,
                    run_tests=False,
                    expect_observation=True,
                    verify_projection=False,
                )
                if technical_candidate_signature(package) != candidate_signature:
                    _fail("technical candidate bytes drifted during final verification")
            except Exception as error:
                with deferred_interrupt_signals():
                    rollback_owned_publication(publication_state)
                raise SmokeError("final observation verification failed") from error
            if document is None:
                _fail("smoke produced no publishable observation")
            commit_owned_publication(
                publication_state,
                previous_signals,
                completion_state,
                Deadline.from_end(outer_end),
            )
        finally:
            cleanup_error: BaseException | None = None
            try:
                if (
                    not completion_state["succeeded"] or interruption_state["interrupted"]
                ) and acquisition is not None:
                    emergency_lifecycle_cleanup(
                        publication_state,
                        lifecycle_state,
                        acquisition,
                        outer_end,
                    )
            except BaseException as error:
                cleanup_error = error
            finally:
                try:
                    if not completion_state["handlers_restored"]:
                        restore_signal_handlers(previous_signals)
                finally:
                    outer_deadline_context.__exit__(*sys.exc_info())
            if cleanup_error is not None:
                raise SmokeError("emergency lifecycle cleanup failed") from cleanup_error
        if document is None:
            _fail("smoke produced no publishable observation")
    finally:
        pass
    return document


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scratch-parent", required=True, type=Path)
    parser.add_argument("--project-control-review", required=True)
    parser.add_argument("--previous-technical-candidate-review", required=True)
    parser.add_argument("--runtime-handoff-correction-review", required=True)
    parser.add_argument("--technical-correction-candidate-review", required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--execute", action="store_true")
    arguments = parser.parse_args()
    if not arguments.execute:
        raise SystemExit("F3B2 acquired smoke requires explicit --execute")
    try:
        run_acquired_smoke(
            arguments.root,
            arguments.scratch_parent,
            project_control_review=arguments.project_control_review,
            previous_technical_candidate_review=arguments.previous_technical_candidate_review,
            runtime_handoff_correction_review=arguments.runtime_handoff_correction_review,
            technical_correction_candidate_review=arguments.technical_correction_candidate_review,
        )
    except (SmokeError, OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"TF00 F3B2 smoke failed: {error}") from error
    print("TF00 F3B2 loopback dev-server smoke passed; observation created")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
