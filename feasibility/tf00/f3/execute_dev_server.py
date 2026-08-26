#!/usr/bin/env python3
"""Run the single F3B2 loopback development-server smoke.

The module has no import-time side effects.  It never starts a worker or workflow and only writes
the normalized observation after every cleanup assertion succeeds.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import hashlib
import ipaddress
import json
import os
import resource
import selectors
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, Mapping, Sequence


BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
ACCEPTANCE_AUTHORITY = "veronica-repository-owner"
ACCEPTANCE_RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
ACCEPTANCE_RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"
F3A_ARTIFACT_LOCK_DIGEST = "sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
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
OBSERVATION_KIND = "tf00-f3b2-dev-server-smoke-v1"
OBSERVATION_SCHEMA_VERSION = 1
WHOLE_DEADLINE_SECONDS = 300
READINESS_TIMEOUT_SECONDS = 30
STOP_GRACE_SECONDS = 5
KILL_GRACE_SECONDS = 5
EMERGENCY_CLEANUP_GRACE_SECONDS = 4 * KILL_GRACE_SECONDS
MAX_OUTPUT_BYTES = 128 * 1024
MAX_OPEN_FILES = 256
MAX_CPU_SECONDS = 300
MAX_FILE_SIZE_BYTES = 1024**3
MAX_SCRATCH_BYTES = 2 * 1024**3
MAX_GROUP_MEMBERS = 8
MAX_GROUP_RSS_BYTES = 4 * 1024**3
OBSERVATION_FILENAME = "DEV_SERVER_OBSERVATION.json"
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
    project_control_review: str, technical_candidate_review: str
) -> None:
    validate_review_gate(project_control_review)
    validate_review_gate(technical_candidate_review)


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


def path_below(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(root.resolve(strict=False))
    except ValueError:
        return False
    return True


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


def validate_database_path(database: Path, scratch: Path) -> Path:
    if not database.is_absolute():
        _fail("SQLite filename must be absolute")
    scratch_resolved = scratch.resolve(strict=True)
    database_resolved = database.resolve(strict=False)
    if not path_below(database_resolved, scratch_resolved):
        _fail("SQLite filename must be below task-local scratch root")
    if database_resolved == scratch_resolved:
        _fail("SQLite filename must name a file below scratch root")
    if database.exists() and database.is_symlink():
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


def minimal_environment(scratch: Path, cli: Path) -> dict[str, str]:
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
) -> dict[str, str]:
    try:
        completed = run_bounded_child(
            [os.fspath(cli), "version"],
            cwd=cli.parent,
            environment=environment,
            deadline=deadline,
            timeout_seconds=READINESS_TIMEOUT_SECONDS,
            scratch_root=scratch_root,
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
    environment: Mapping[str, str],
    deadline: Deadline,
    *,
    scratch_root: Path | None = None,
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
) -> None:
    try:
        completed = run_bounded_child(
            [os.fspath(cli), "server", "start-dev", "--help"],
            cwd=cli.parent,
            environment=environment,
            deadline=deadline,
            timeout_seconds=READINESS_TIMEOUT_SECONDS,
            scratch_root=scratch_root,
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
) -> None:
    validate_loopback_host(host)
    validate_port(port)
    next_scratch_check = time.monotonic()
    while True:
        if process.poll() is not None:
            _fail("server exited before loopback readiness")
        if monitor_pgid is not None:
            assert_group_limits(monitor_pgid)
        if scratch_root is not None and time.monotonic() >= next_scratch_check:
            scratch_bytes(scratch_root)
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


def process_group_resources(pgid: int) -> tuple[int, int]:
    if sys.platform != "darwin":
        _fail("process-group resource proof requires the locked Darwin host")
    library = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    library.proc_listallpids.argtypes = [ctypes.c_void_p, ctypes.c_int]
    library.proc_listallpids.restype = ctypes.c_int
    library.proc_pid_rusage.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
    library.proc_pid_rusage.restype = ctypes.c_int
    required = library.proc_listallpids(None, 0)
    if required <= 0:
        _fail("cannot size process enumeration")
    capacity = required + 256
    pids = (ctypes.c_int * capacity)()
    returned = library.proc_listallpids(pids, ctypes.sizeof(pids))
    if returned < 0 or returned >= capacity:
        _fail("process enumeration failed or was truncated")
    members: list[int] = []
    for pid in pids[:returned]:
        try:
            if pid > 0 and os.getpgid(pid) == pgid:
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
            _fail("cannot inspect process-group RSS")
        resident += usage.ri_resident_size
    return len(members), resident


def assert_group_limits(pgid: int) -> None:
    members, resident = process_group_resources(pgid)
    if not 1 <= members <= MAX_GROUP_MEMBERS:
        _fail("process-group member count exceeds the locked boundary")
    if resident > MAX_GROUP_RSS_BYTES:
        _fail("process-group RSS exceeds the locked boundary")


def process_group_empty(pgid: int) -> bool:
    members, _ = process_group_resources(pgid)
    return members == 0


def terminate_process_group(
    process: subprocess.Popen,
    pgid: int,
    deadline: Deadline,
    *,
    scratch_root: Path | None = None,
) -> tuple[bytes, bytes]:
    # Cleanup must finish even when the caller is unwinding from an interrupt or timeout.
    with ignored_interrupt_signals():
        return _terminate_process_group(process, pgid, deadline, scratch_root=scratch_root)


def _terminate_process_group(
    process: subprocess.Popen,
    pgid: int,
    deadline: Deadline,
    *,
    scratch_root: Path | None = None,
) -> tuple[bytes, bytes]:
    scratch_violation = False

    def cleanup_seconds(maximum: float) -> float:
        # Normal teardown stays inside the absolute deadline. A single shared emergency window
        # covers group stop/kill, leader reap, and pipe drain if the deadline expires mid-cleanup.
        remaining = deadline.end + EMERGENCY_CLEANUP_GRACE_SECONDS - time.monotonic()
        return min(maximum, remaining) if remaining > 0 else 0.0

    def group_empty_or_unknown() -> bool:
        try:
            return process_group_empty(pgid)
        except SmokeError:
            return False

    def wait_for_group(seconds: float) -> bool:
        nonlocal scratch_violation
        end = time.monotonic() + cleanup_seconds(seconds)
        while not group_empty_or_unknown() and time.monotonic() < end:
            process.poll()
            if scratch_root is not None:
                try:
                    scratch_bytes(scratch_root)
                except (SmokeError, OSError):
                    scratch_violation = True
                    return False
            time.sleep(min(0.05, max(0.0, end - time.monotonic())))
        process.poll()
        return group_empty_or_unknown()

    try:
        if not group_empty_or_unknown():
            try:
                os.killpg(pgid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            if not wait_for_group(STOP_GRACE_SECONDS):
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                group_termination_failed = not wait_for_group(KILL_GRACE_SECONDS)
            else:
                group_termination_failed = False
        else:
            group_termination_failed = False
        if process.poll() is None:
            process.wait(timeout=cleanup_seconds(KILL_GRACE_SECONDS))
        else:
            process.wait()
        stdout, stderr = process.communicate(timeout=cleanup_seconds(KILL_GRACE_SECONDS))
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SmokeError("process-group termination or reap failed") from error
    if not process_group_empty(pgid):
        _fail("owned process-group is not empty after reap")
    if group_termination_failed:
        _fail("process-group did not terminate within bounded grace")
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
) -> subprocess.CompletedProcess:
    """Drain bounded stdout/stderr while retaining group cleanup on timeout."""
    deadline.remaining()
    process: subprocess.Popen | None = None
    pgid: int | None = None
    try:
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
        pgid = os.getpgid(process.pid)
    except BaseException as error:
        if process is not None:
            try:
                if pgid is None:
                    try:
                        pgid = os.getpgid(process.pid)
                    except ProcessLookupError:
                        process.wait()
                if pgid is not None:
                    terminate_process_group(process, pgid, deadline, scratch_root=scratch_root)
            except BaseException as cleanup_error:
                raise SmokeError("bounded child startup cleanup failed") from cleanup_error
        if isinstance(error, (OSError, subprocess.SubprocessError)):
            raise SmokeError("bounded child could not start") from error
        raise
    selector = None
    terminated = False
    try:
        selector = selectors.DefaultSelector()
        streams = {process.stdout: bytearray(), process.stderr: bytearray()}
        for stream in streams:
            if stream is not None:
                selector.register(stream, selectors.EVENT_READ)
        child_end = min(deadline.end, time.monotonic() + timeout_seconds)
        next_scratch_check = time.monotonic()
        while selector.get_map() or process.poll() is None:
            remaining = child_end - time.monotonic()
            if remaining <= 0:
                terminate_process_group(process, pgid, deadline, scratch_root=scratch_root)
                terminated = True
                raise SmokeError("bounded child deadline expired")
            if process.poll() is None:
                assert_group_limits(pgid)
            if monitor_pgid is not None:
                assert_group_limits(monitor_pgid)
            if scratch_root is not None and time.monotonic() >= next_scratch_check:
                scratch_bytes(scratch_root)
                next_scratch_check = time.monotonic() + 0.25
            for key, _ in selector.select(timeout=min(0.25, remaining)):
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                buffer = streams[key.fileobj]
                buffer.extend(chunk)
                if len(buffer) > MAX_OUTPUT_BYTES:
                    terminate_process_group(process, pgid, deadline, scratch_root=scratch_root)
                    terminated = True
                    raise SmokeError("child output exceeds bounded limit")
        process.wait(timeout=KILL_GRACE_SECONDS)
        if not process_group_empty(pgid):
            terminate_process_group(process, pgid, deadline, scratch_root=scratch_root)
            terminated = True
            _fail("bounded child left a descendant")
        return subprocess.CompletedProcess(
            list(argv),
            process.returncode,
            bytes(streams.get(process.stdout, b"")),
            bytes(streams.get(process.stderr, b"")),
        )
    except BaseException as error:
        if not terminated:
            try:
                terminate_process_group(process, pgid, deadline, scratch_root=scratch_root)
            except BaseException as cleanup_error:
                raise SmokeError("bounded child termination failed") from cleanup_error
        if isinstance(error, (OSError, subprocess.TimeoutExpired)):
            raise SmokeError("bounded child termination failed") from error
        raise
    finally:
        if selector is not None:
            selector.close()


def install_signal_handlers() -> dict[int, object]:
    previous: dict[int, object] = {}

    def interrupted(signum, _frame):
        raise SmokeError(f"smoke interrupted by signal {signum}")

    try:
        for signum in (signal.SIGTERM, signal.SIGINT):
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
        for signum in (signal.SIGTERM, signal.SIGINT):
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


def exclusive_atomic_json(path: Path, document: dict) -> None:
    if path.exists() or path.is_symlink():
        _fail("observation already exists")
    encoded = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
    temporary_path: Path | None = None
    published = False
    descriptor = -1
    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{path.name}.", dir=path.parent
        )
        temporary_path = Path(temporary_name)
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as output:
            descriptor = -1
            output.write(encoded)
            output.flush()
            os.fsync(output.fileno())
        os.link(temporary_path, path)
        published = True
        parent_descriptor = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(parent_descriptor)
        finally:
            os.close(parent_descriptor)
    except FileExistsError as error:
        if published:
            try:
                path.unlink()
            except OSError:
                pass
        raise SmokeError("observation already exists") from error
    except OSError as error:
        if published:
            try:
                path.unlink()
            except OSError:
                pass
        raise SmokeError("observation exclusive create failed") from error
    except Exception:
        if published:
            try:
                path.unlink()
            except OSError:
                pass
        raise
    finally:
        if descriptor != -1:
            os.close(descriptor)
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                if published:
                    try:
                        path.unlink()
                    except OSError:
                        pass
                raise SmokeError("observation temporary cleanup failed")


def make_observation(
    host: str,
    port: int,
    versions: Mapping[str, str],
    before: str,
    after: str,
    scratch_removed: bool,
) -> dict:
    validate_loopback_host(host)
    validate_port(port)
    if before != after:
        _fail("listener snapshots differ")
    if not scratch_removed:
        _fail("scratch root was not removed")
    if dict(versions) != EXPECTED_VERSIONS:
        _fail("locked runtime version set is incomplete or drifted")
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
        },
        "cleanup": {
            "listener_snapshot_unchanged": True,
            "owned_process_group_empty": True,
            "scratch_removed": True,
            "socket_absent": True,
            "sqlite_removed": True,
            "temporary_root_removed": True,
        },
        "controls": {"headless": True, "http": False, "metrics": False, "news": False, "ui": False},
        "deadline": {"seconds": WHOLE_DEADLINE_SECONDS, "single_monotonic_absolute": True},
        "loopback": {"host": host, "port": port, "readiness": "pass"},
        "observation_kind": OBSERVATION_KIND,
        "process_group": {"owned": True, "reaped": True, "signal_escalation": ["SIGTERM", "SIGKILL"]},
        "schema_version": OBSERVATION_SCHEMA_VERSION,
        "versions": dict(versions),
    }


def _run_smoke(
    cli: Path,
    python_runtime: Path,
    runtime_root: Path,
    scratch_parent: Path,
    package: Path,
    *,
    host: str = "127.0.0.1",
    project_control_review: str = "",
    technical_candidate_review: str = "",
) -> dict:
    require_pre_smoke_gates(project_control_review, technical_candidate_review)
    validate_loopback_host(host)
    scratch_parent = validate_scratch_parent(scratch_parent)
    runtime_root = validate_runtime_root(runtime_root, scratch_parent)
    runtime_cli = validate_task_path(cli, runtime_root, executable=True)
    runtime_python = validate_task_path(python_runtime, runtime_root, executable=True)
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
    deadline = Deadline(WHOLE_DEADLINE_SECONDS)
    temporary = tempfile.TemporaryDirectory(prefix="veronica-f3b2-", dir=scratch_parent)
    scratch = Path(temporary.name)
    try:
        before_scratch = scratch
        environment = minimal_environment(scratch, runtime_cli)
        versions = probe_version(runtime_cli, environment, deadline, scratch_root=scratch)
        versions.update(
            probe_python_runtime(runtime_python, environment, deadline, scratch_root=scratch)
        )
        verify_start_dev_capabilities(runtime_cli, environment, deadline, scratch_root=scratch)
        port = allocate_loopback_port(host)
        database = validate_database_path(scratch / "state" / "temporal.sqlite", scratch)
        database.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        before_listeners = normalized_listener_snapshot(deadline, scratch_root=scratch)
        command = build_server_command(runtime_cli, host, port, database)
        process: subprocess.Popen | None = None
        pgid: int | None = None
        try:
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
            pgid = os.getpgid(process.pid)
            wait_ready(process, host, port, deadline, monitor_pgid=pgid, scratch_root=scratch)
            assert_group_limits(pgid)
            running_listeners = normalized_listener_snapshot(
                deadline, monitor_pgid=pgid, scratch_root=scratch
            )
            verify_running_listener_delta(before_listeners, running_listeners, host, port)
        finally:
            if process is not None:
                if pgid is None:
                    try:
                        pgid = os.getpgid(process.pid)
                    except ProcessLookupError:
                        process.wait()
                if pgid is not None:
                    terminate_process_group(process, pgid, deadline, scratch_root=scratch)
        scratch_bytes(scratch)
        cleanup_sqlite_files(database)
        validate_scratch_residue(scratch)
        after_listeners = normalized_listener_snapshot(deadline, scratch_root=scratch)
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
    finally:
        with ignored_interrupt_signals():
            temporary.cleanup()
    if before_scratch is None or before_scratch.exists():
        _fail("temporary scratch root remains")
    if result is None:
        _fail("smoke produced no result")
    result = make_observation(
        result["host"],
        result["port"],
        result["versions"],
        result["before_listeners"],
        result["after_listeners"],
        scratch_removed=True,
    )
    for forbidden in FORBIDDEN_RESULT_WORDS:
        if forbidden in json.dumps(result, sort_keys=True):
            _fail("observation contains forbidden private result identity")
    # Once all evidence is proven, make publication and the successful return an uninterruptible
    # completion window; an interrupt cannot leave a published observation marked as unknown.
    with ignored_interrupt_signals():
        exclusive_atomic_json(package / OBSERVATION_FILENAME, result)
    return result


def run_smoke(
    cli: Path,
    python_runtime: Path,
    runtime_root: Path,
    scratch_parent: Path,
    package: Path,
    *,
    host: str = "127.0.0.1",
    project_control_review: str = "",
    technical_candidate_review: str = "",
) -> dict:
    previous_signals = install_signal_handlers()
    try:
        return _run_smoke(
            cli,
            python_runtime,
            runtime_root,
            scratch_parent,
            package,
            host=host,
            project_control_review=project_control_review,
            technical_candidate_review=technical_candidate_review,
        )
    finally:
        restore_signal_handlers(previous_signals)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--temporal-cli", required=True, type=Path)
    parser.add_argument("--python-runtime", required=True, type=Path)
    parser.add_argument("--runtime-root", required=True, type=Path)
    parser.add_argument("--scratch-parent", required=True, type=Path)
    parser.add_argument("--project-control-review", required=True)
    parser.add_argument("--technical-candidate-review", required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    arguments = parser.parse_args()
    package = arguments.root / "feasibility/tf00/f3"
    try:
        run_smoke(
            arguments.temporal_cli,
            arguments.python_runtime,
            arguments.runtime_root,
            arguments.scratch_parent,
            package,
            project_control_review=arguments.project_control_review,
            technical_candidate_review=arguments.technical_candidate_review,
        )
    except (SmokeError, OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"TF00 F3B2 smoke failed: {error}") from error
    print("TF00 F3B2 loopback dev-server smoke passed; observation created")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
