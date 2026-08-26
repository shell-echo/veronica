#!/usr/bin/env python3
"""Closed-schema, no-side-effect verifier for the F3B2 technical candidate."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import types
from pathlib import Path


F3A_FILES = (
    "README.md",
    "LOCKS.md",
    "artifacts.lock.json",
    "reference_model.py",
    "verify_preflight.py",
    "tests/test_reference_model.py",
)
F3B1_STATIC_FILES = (
    "RUNTIME_LOCK.md",
    "acquire_runtime.py",
    "verify_runtime_unit.py",
    "tests/test_acquire_runtime.py",
)
RUNTIME_OBSERVATION = "RUNTIME_OBSERVATION.json"
TECHNICAL_FILES = (
    "DEV_SERVER_EXECUTION_LOCK.md",
    "execute_dev_server.py",
    "verify_dev_server_unit.py",
    "tests/test_execute_dev_server.py",
)
F1_FILES = (
    "README.md",
    "CANDIDATES.md",
    "environment_probe.py",
    "runner.py",
    "verify_baseline.py",
    "tests/test_baseline.py",
)
R24_PACKAGE = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024"
R24_FILES = (
    "00_ARCHITECTURE_BASELINE.md",
    "01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
    "02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md",
    "03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md",
    "04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md",
    "05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md",
    "06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md",
    "07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md",
    "08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md",
    "ACCEPTANCE_RECORD",
    "DECISIONS.md",
    "README.md",
    "verify_revision.py",
)
BOUND_VALUES = (
    "veronica-blueprint-kernel-v1-revision-0024",
    "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
    "veronica-repository-owner",
    "acc91327-c65a-45dd-a99b-c8e9f7ce74d0",
    "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332",
)
F3A_ARTIFACT_LOCK_DIGEST = "sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
EXPECTED_VERSIONS = {
    "cli": "1.8.2",
    "embedded_server": "1.31.2",
    "python": "3.14.7",
    "temporal_sdk": "1.31.0",
}
OBSERVATION_KIND = "tf00-f3b2-dev-server-smoke-v1"
OBSERVATION_FILENAME = "DEV_SERVER_OBSERVATION.json"
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


class VerificationError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise VerificationError(message)


def checked_root(root: Path) -> Path:
    try:
        details = root.lstat()
    except OSError as error:
        raise VerificationError("cannot inspect root") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("root is not a regular directory")
    return root.resolve(strict=True)


def checked_bytes(path: Path, *, text: bool = True) -> bytes:
    try:
        details = path.lstat()
    except OSError as error:
        raise VerificationError(f"cannot inspect {path}") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        fail(f"non-regular or hardlinked file: {path}")
    try:
        data = path.read_bytes()
    except OSError as error:
        raise VerificationError(f"cannot read {path}") from error
    if text:
        if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
            fail(f"invalid final LF: {path}")
        if b"\r" in data or b"\x00" in data:
            fail(f"invalid text encoding: {path}")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as error:
            raise VerificationError(f"not UTF-8: {path}") from error
        for pattern in SECRET_PATTERNS:
            if pattern.search(data):
                fail(f"secret-like bytes: {path}")
    return data


def checked_relative(root: Path, relative: str) -> bytes:
    current = root
    for index, part in enumerate(Path(relative).parts):
        current = current / part
        try:
            details = current.lstat()
        except OSError as error:
            raise VerificationError(f"cannot resolve {relative}") from error
        if stat.S_ISLNK(details.st_mode):
            fail(f"symlink path component: {relative}")
        if index < len(Path(relative).parts) - 1 and not stat.S_ISDIR(details.st_mode):
            fail(f"non-directory path component: {relative}")
    return checked_bytes(current)


def exclusive_copy(destination: Path, data: bytes) -> None:
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(destination, flags, 0o600)
    with os.fdopen(descriptor, "wb") as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())


def load_module(data: bytes, filename: Path, name: str):
    module = types.ModuleType(name)
    module.__file__ = os.fspath(filename)
    module.__package__ = ""
    sys.modules[name] = module
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        exec(compile(data, os.fspath(filename), "exec", dont_inherit=True), module.__dict__)
    except (ImportError, OSError, SyntaxError) as error:
        raise VerificationError(f"cannot execute authenticated module {filename}") from error
    finally:
        sys.dont_write_bytecode = previous
        sys.modules.pop(name, None)
    return module


def exact_tree(root: Path, expect_observation: bool | None = None) -> dict[str, bytes]:
    package = root / "feasibility/tf00/f3"
    try:
        details = package.lstat()
    except OSError as error:
        raise VerificationError("cannot inspect F3 package") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("F3 package is not a regular directory")
    expected = set(F3A_FILES) | set(F3B1_STATIC_FILES) | {RUNTIME_OBSERVATION} | set(TECHNICAL_FILES)
    observation_exists = (package / OBSERVATION_FILENAME).exists()
    if expect_observation is True and not observation_exists:
        fail("observation is required")
    if expect_observation is False and observation_exists:
        fail("observation must be absent")
    if observation_exists:
        expected.add(OBSERVATION_FILENAME)
    actual_files: set[str] = set()
    actual_directories: set[str] = set()
    for current, directories, files in os.walk(package, followlinks=False):
        current_path = Path(current)
        for directory in directories:
            child = current_path / directory
            if child.is_symlink():
                fail(f"symlink directory: {child}")
            actual_directories.add(child.relative_to(package).as_posix())
        for filename in files:
            child = current_path / filename
            actual_files.add(child.relative_to(package).as_posix())
    if actual_files != expected or actual_directories != {"tests"}:
        fail("F3 technical tree has missing, extra, or replaced paths")
    contents = {relative: checked_relative(package, relative) for relative in sorted(expected)}
    return contents


def verify_lock(data: bytes) -> None:
    text = data.decode("utf-8")
    for value in BOUND_VALUES:
        if text.count(value) != 1:
            fail(f"bound value missing or duplicated: {value}")
    required = (
        "pre-smoke",
        "0 blocker / 0 major / 0 minor",
        "CLI `1.8.2`",
        "Server `1.31.2`",
        "Python `3.14.7`",
        "SDK `1.31.0`",
        "127.0.0.1",
        "::1",
        "absolute",
        "--headless",
        "--ui-port 0",
        "--metrics-port 0",
        "SIGTERM",
        "SIGKILL",
        "process group",
        "single monotonic absolute deadline",
        "256 open files",
        "300 CPU seconds",
        "1 GiB file-size limit",
        "4 GiB process-group RSS limit",
        "2 GiB total scratch bytes",
        "RunOutcome",
        "CandidateDisposition",
        "HypothesisDisposition",
        "exclusive atomic create",
        "F3A artifact lock Digest",
        "F3B1 runtime observation",
    )
    for value in required:
        if value not in text:
            fail(f"execution lock boundary missing: {value}")


def verify_runner_module(data: bytes, filename: Path) -> None:
    runner = load_module(data, filename, "_tf00_f3b2_candidate_runner")
    required = {
        "CLI_VERSION": "1.8.2",
        "EMBEDDED_SERVER_VERSION": "1.31.2",
        "PYTHON_VERSION": "3.14.7",
        "TEMPORAL_SDK_VERSION": "1.31.0",
        "WHOLE_DEADLINE_SECONDS": 300,
        "MAX_OPEN_FILES": 256,
        "MAX_CPU_SECONDS": 300,
        "MAX_FILE_SIZE_BYTES": 1024**3,
        "MAX_SCRATCH_BYTES": 2 * 1024**3,
        "MAX_GROUP_MEMBERS": 8,
        "MAX_GROUP_RSS_BYTES": 4 * 1024**3,
        "OBSERVATION_KIND": OBSERVATION_KIND,
    }
    for name, value in required.items():
        if getattr(runner, name, None) != value:
            fail(f"runner constant drift: {name}")
    if getattr(runner, "EXPECTED_VERSIONS", None) != EXPECTED_VERSIONS:
        fail("runner version map drift")
    smoke_parameters = tuple(inspect.signature(runner.run_smoke).parameters)
    if smoke_parameters[:4] != ("cli", "python_runtime", "runtime_root", "scratch_parent"):
        fail("runner does not require task-local Python and scratch roots")
    source = data.decode("utf-8")
    for marker in (
        "probe_python_runtime(runtime_python",
        "TemporaryDirectory(prefix=\"veronica-f3b2-\", dir=scratch_parent)",
        "assert_group_limits(pgid)",
        "verify_running_listener_delta(before_listeners, running_listeners, host, port)",
        "cleanup_sqlite_files(database)",
        "install_signal_handlers()",
        "run_bounded_child(",
    ):
        if marker not in source:
            fail(f"runner proof boundary missing: {marker}")
    if tuple(runner.ALLOWED_LOOPBACK_HOSTS) not in (("127.0.0.1", "::1"), ("::1", "127.0.0.1")):
        fail("loopback allowlist drift")
    for invalid in ("0.0.0.0", "localhost", "", "192.0.2.1"):
        try:
            runner.validate_loopback_host(invalid)
        except runner.SmokeError:
            pass
        else:
            fail("non-loopback host accepted")
    for invalid in (0, 65536, True, "7233"):
        try:
            runner.validate_port(invalid)
        except runner.SmokeError:
            pass
        else:
            fail("invalid port accepted")
    command = runner.build_server_command(Path("/task/temporal"), "127.0.0.1", 7233, Path("/task/db.sqlite"))
    if command[-5:] != ["--headless", "--ui-port", "0", "--metrics-port", "0"]:
        fail("server command does not close management surfaces")
    for flag in ("--ip", "127.0.0.1", "--port", "7233", "--db-filename", "/task/db.sqlite"):
        if flag not in command:
            fail(f"server command missing explicit boundary: {flag}")
    try:
        runner.require_pre_smoke_gates("0/0/0", "0/0/0")
    except runner.SmokeError as error:
        raise VerificationError("valid pre-smoke gates rejected") from error
    for gate in ("0/1/0", "1/0/0", "", "pass"):
        try:
            runner.require_pre_smoke_gates(gate, "0/0/0")
        except runner.SmokeError:
            pass
        else:
            fail("non-zero ProjectControl gate accepted")


def verify_observation(data: bytes) -> None:
    try:
        document = json.loads(data)
    except json.JSONDecodeError as error:
        raise VerificationError("observation JSON is malformed") from error
    if not isinstance(document, dict):
        fail("observation root is not an object")
    canonical = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if data != canonical:
        fail("observation is not canonical sorted JSON")
    expected_fields = {
        "bindings",
        "cleanup",
        "controls",
        "deadline",
        "loopback",
        "observation_kind",
        "process_group",
        "schema_version",
        "versions",
    }
    if set(document) != expected_fields:
        fail("observation fields mismatch")
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        fail("observation schema version mismatch")
    if type(document["observation_kind"]) is not str or document["observation_kind"] != OBSERVATION_KIND:
        fail("observation identity mismatch")
    if document["bindings"] != {
        "acceptance_authority": BOUND_VALUES[2],
        "acceptance_record_digest": BOUND_VALUES[4],
        "acceptance_record_identity": BOUND_VALUES[3],
        "blueprint_digest": BOUND_VALUES[1],
        "blueprint_revision": BOUND_VALUES[0],
        "f3a_artifact_lock_digest": F3A_ARTIFACT_LOCK_DIGEST,
        "f1_families": {
            "T2": ["temporal-server", "python-state-machine-reference"],
            "T3": ["temporal-server", "python-state-machine-reference"],
        },
    }:
        fail("observation bindings mismatch")
    versions = document["versions"]
    if (
        not isinstance(versions, dict)
        or set(versions) != set(EXPECTED_VERSIONS)
        or any(type(value) is not str for value in versions.values())
        or versions != EXPECTED_VERSIONS
    ):
        fail("observation versions mismatch")
    controls = document["controls"]
    if (
        not isinstance(controls, dict)
        or set(controls) != {"headless", "http", "metrics", "news", "ui"}
        or any(type(value) is not bool for value in controls.values())
        or controls != {"headless": True, "http": False, "metrics": False, "news": False, "ui": False}
    ):
        fail("disabled-control proof mismatch")
    deadline = document["deadline"]
    if (
        not isinstance(deadline, dict)
        or set(deadline) != {"seconds", "single_monotonic_absolute"}
        or type(deadline.get("seconds")) is not int
        or type(deadline.get("single_monotonic_absolute")) is not bool
        or deadline != {"seconds": 300, "single_monotonic_absolute": True}
    ):
        fail("deadline proof mismatch")
    loopback = document["loopback"]
    if (
        not isinstance(loopback, dict)
        or loopback.get("host") not in ("127.0.0.1", "::1")
        or not isinstance(loopback.get("port"), int)
        or isinstance(loopback.get("port"), bool)
        or not 1 <= loopback["port"] <= 65535
        or loopback.get("readiness") != "pass"
    ):
        fail("loopback readiness proof mismatch")
    process_group = document["process_group"]
    if (
        not isinstance(process_group, dict)
        or set(process_group) != {"owned", "reaped", "signal_escalation"}
        or type(process_group.get("owned")) is not bool
        or type(process_group.get("reaped")) is not bool
        or process_group != {"owned": True, "reaped": True, "signal_escalation": ["SIGTERM", "SIGKILL"]}
    ):
        fail("process-group proof mismatch")
    cleanup = document["cleanup"]
    if (
        not isinstance(cleanup, dict)
        or set(cleanup)
        != {
            "listener_snapshot_unchanged",
            "owned_process_group_empty",
            "scratch_removed",
            "socket_absent",
            "sqlite_removed",
            "temporary_root_removed",
        }
        or any(type(value) is not bool for value in cleanup.values())
        or cleanup
        != {
        "listener_snapshot_unchanged": True,
        "owned_process_group_empty": True,
        "scratch_removed": True,
        "socket_absent": True,
        "sqlite_removed": True,
        "temporary_root_removed": True,
        }
    ):
        fail("cleanup proof mismatch")
    serialized = json.dumps(document, sort_keys=True)
    for forbidden in (
        *("RunOutcome", "CandidateDisposition", "HypothesisDisposition"),
        "selection",
        "maturity",
        "/private/tmp/",
        "/var/folders/",
        "workflow",
        "history",
    ):
        if forbidden in serialized:
            fail("observation contains forbidden private or temporary data")


def verify_upstream_projection(root: Path, contents: dict[str, bytes]) -> None:
    projection: Path | None = None
    previous = sys.dont_write_bytecode
    try:
        with tempfile.TemporaryDirectory(prefix="veronica-f3b2-upstream-") as temporary_name:
            projection = Path(temporary_name)
            for relative in F1_FILES:
                exclusive_copy(projection / "feasibility/tf00" / relative, checked_relative(root / "feasibility/tf00", relative))
            for relative in R24_FILES:
                exclusive_copy(projection / R24_PACKAGE / relative, checked_relative(root / R24_PACKAGE, relative))
            for relative in F3A_FILES + F3B1_STATIC_FILES + (RUNTIME_OBSERVATION,):
                exclusive_copy(projection / "feasibility/tf00/f3" / relative, contents[relative])
            verifier_data = checked_relative(root / "feasibility/tf00/f3", "verify_runtime_unit.py")
            verifier = load_module(verifier_data, projection / "verify_runtime_unit.py", "_tf00_f3b1_projection")
            try:
                verifier.verify(projection, run_tests=False, expect_observation=True)
            except (Exception, SystemExit) as error:
                raise VerificationError("F3A/F3B1 no-Git projection failed") from error
    finally:
        sys.dont_write_bytecode = previous
    if projection is None or projection.exists():
        fail("upstream projection cleanup failed")


def run_unit_tests(root: Path, package: Path) -> None:
    environment = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "LANG": "C",
        "LC_ALL": "C",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": os.fspath(package),
    }
    try:
        completed = subprocess.run(
            [sys.executable, os.fspath(package / "tests/test_execute_dev_server.py")],
            cwd=root,
            env=environment,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise VerificationError("technical candidate tests failed to execute") from error
    if completed.returncode != 0:
        fail("technical candidate tests failed:\n" + completed.stdout[-4000:])


def verify(root: Path, *, run_tests: bool = True, expect_observation: bool | None = None) -> None:
    root = checked_root(root)
    package = root / "feasibility/tf00/f3"
    contents = exact_tree(root, expect_observation=expect_observation)
    verify_lock(contents["DEV_SERVER_EXECUTION_LOCK.md"])
    verify_runner_module(contents["execute_dev_server.py"], package / "execute_dev_server.py")
    verify_upstream_projection(root, contents)
    if OBSERVATION_FILENAME in contents:
        verify_observation(contents[OBSERVATION_FILENAME])
    if run_tests:
        run_unit_tests(root, package)
    state = "completed observation" if OBSERVATION_FILENAME in contents else "pre-smoke candidate"
    print(f"TF00 F3B2 {state} verified; no service or workflow started")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--pre-smoke", action="store_true")
    arguments = parser.parse_args()
    try:
        verify(
            arguments.root,
            run_tests=not arguments.skip_tests,
            expect_observation=False if arguments.pre_smoke else None,
        )
    except (VerificationError, OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SystemExit(f"TF00 F3B2 verification failed: {error}") from error
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
