#!/usr/bin/env python3
"""Verify the exact F3B1 acquisition unit and its F3A-only projection."""

from __future__ import annotations

import argparse
import hashlib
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
F3A_DIGESTS = {
    "README.md": "96c2bf722b2a815fdc01d953eb78e53317bc508704bd0c1e6c06dbdc52321c40",
    "LOCKS.md": "f31a9313b17d1f2a05e276107ea380e5d4124a24e35034e9d840eee7882384c7",
    "artifacts.lock.json": "8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c",
    "reference_model.py": "cf7ef58609936793bdb7d33d338725cbc1ba278ae15fea80442ace71025bf98b",
    "verify_preflight.py": "3e7a704fd5115aace69574da2562bb5d2118f58b5a8f28da3a23c96df79deb83",
    "tests/test_reference_model.py": "491f3346167a3c50693c33d71e6fb3ef4572f012282fc3ad79844ac010fb8e89",
}
F3B1_STATIC_FILES = (
    "RUNTIME_LOCK.md",
    "acquire_runtime.py",
    "verify_runtime_unit.py",
    "tests/test_acquire_runtime.py",
)
OBSERVATION = "RUNTIME_OBSERVATION.json"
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
EXPECTED_ARTIFACT_IDS = (
    "temporal-cli-1.8.2-darwin-arm64",
    "cpython-3.14.7-20260814-darwin-arm64",
    "temporalio-1.31.0-cp310-abi3-darwin-arm64",
    "nexus-rpc-1.4.0-py3-none-any",
    "protobuf-7.36.0-py3-none-any",
    "types-protobuf-7.35.1.20260825-py3-none-any",
    "typing-extensions-4.16.0-py3-none-any",
)
EXPECTED_COMMANDS = (
    "listener-snapshot-before",
    "temporal-cli-version",
    "python-version",
    "offline-hash-install",
    "distribution-import-version",
    "offline-pip-check",
    "listener-snapshot-after",
)
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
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
    absolute = Path(os.path.abspath(os.fspath(root)))
    try:
        details = absolute.lstat()
    except OSError as error:
        fail(f"cannot inspect root {absolute}: {error}")
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail(f"root is not a regular directory: {absolute}")
    return absolute


def checked_regular(path: Path, text: bool = True, single_link: bool = False) -> bytes:
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        fail(f"cannot open file {path}: {error}")
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            fail(f"non-regular file: {path}")
        if single_link and before.st_nlink != 1:
            fail(f"hardlinked input: {path}")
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
            fail(f"file changed while reading: {path}")
        data = b"".join(chunks)
    finally:
        os.close(descriptor)
    if text:
        if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
            fail(f"invalid final LF: {path}")
        if b"\r" in data or b"\x00" in data:
            fail(f"invalid text encoding: {path}")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            fail(f"not UTF-8: {path}")
        for pattern in SECRET_PATTERNS:
            if pattern.search(data):
                fail(f"secret-like bytes: {path}")
    return data


def checked_path(root: Path, relative: str, single_link: bool = False) -> bytes:
    current = root
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        current = current / part
        try:
            details = current.lstat()
        except OSError as error:
            fail(f"cannot resolve {relative}: {error}")
        if stat.S_ISLNK(details.st_mode):
            fail(f"symlink path component: {relative}")
        if index < len(parts) - 1 and not stat.S_ISDIR(details.st_mode):
            fail(f"non-directory path component: {relative}")
    return checked_regular(current, single_link=single_link)


def exact_f3_tree(root: Path, expect_observation: bool) -> dict[str, bytes]:
    package = root / "feasibility/tf00/f3"
    if package.is_symlink() or not package.is_dir():
        fail("F3 package directory is not regular")
    expected_files = set(F3A_FILES) | set(F3B1_STATIC_FILES)
    if expect_observation:
        expected_files.add(OBSERVATION)
    actual_files: set[str] = set()
    actual_directories: set[str] = set()
    for item in package.rglob("*"):
        relative = item.relative_to(package).as_posix()
        if item.is_file() or item.is_symlink():
            actual_files.add(relative)
        elif item.is_dir():
            actual_directories.add(relative)
        else:
            fail(f"unsupported F3 path: {relative}")
    if actual_files != expected_files:
        fail("F3 files are missing, extra or replaced")
    if actual_directories != {"tests"}:
        fail("F3 directories are missing, extra or replaced")
    contents = {
        relative: checked_path(
            root,
            f"feasibility/tf00/f3/{relative}",
            single_link=True,
        )
        for relative in expected_files
    }
    for relative, expected in F3A_DIGESTS.items():
        if hashlib.sha256(contents[relative]).hexdigest() != expected:
            fail(f"F3A immutable input Digest mismatch: {relative}")
    return contents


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


def execute_module(data: bytes, filename: Path, name: str):
    module = types.ModuleType(name)
    module.__file__ = str(filename)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(data, str(filename), "exec", dont_inherit=True)
        exec(code, module.__dict__)
    except (ImportError, OSError, SyntaxError) as error:
        fail(f"cannot execute authenticated verifier bytes: {error}")
    finally:
        sys.modules.pop(name, None)
    return module


def copy_projection_input(source_root: Path, destination_root: Path, relative: str) -> None:
    data = checked_path(source_root, relative, single_link=True)
    exclusive_copy(destination_root / relative, data)


def verify_f3a_projection(
    root: Path,
    f3a_contents: dict[str, bytes],
    run_tests: bool,
) -> None:
    temporary_path: Path | None = None
    previous_bytecode = sys.dont_write_bytecode
    try:
        with tempfile.TemporaryDirectory(prefix="veronica-f3a-projection-") as temporary_name:
            temporary_path = Path(temporary_name)
            for relative in F1_FILES:
                copy_projection_input(root, temporary_path, f"feasibility/tf00/{relative}")
            for relative in R24_FILES:
                copy_projection_input(root, temporary_path, f"{R24_PACKAGE}/{relative}")
            for relative in F3A_FILES:
                exclusive_copy(temporary_path / "feasibility/tf00/f3" / relative, f3a_contents[relative])
            sys.dont_write_bytecode = True
            verifier = execute_module(
                f3a_contents["verify_preflight.py"],
                temporary_path / "feasibility/tf00/f3/verify_preflight.py",
                "_tf00_f3b1_f3a_projection",
            )
            try:
                verifier.verify(temporary_path, run_tests=run_tests)
            except (SystemExit, OSError, subprocess.SubprocessError) as error:
                fail(f"F3A projection verification failed: {error}")
    finally:
        sys.dont_write_bytecode = previous_bytecode
    if temporary_path is None or temporary_path.exists():
        fail("F3A verification projection cleanup failed")


def verify_runtime_lock(data: bytes) -> None:
    text = data.decode("utf-8")
    required = (
        "`80194803` bytes",
        "Whole F3B1 wall deadline: 1200 seconds",
        "At most 20000 members per archive",
        "At most 512 MiB for one regular file",
        "At most 768 MiB expanded regular bytes per archive",
        "At most 1 GiB combined expanded regular bytes",
        "at most 12 child invocations total",
        "/github-production-release-asset/559700601/6e8fa200-6b71-4e27-a1f3-970099d0bebb",
        "/github-production-release-asset/162334160/c2675dbc-3ec0-418f-83f2-cb32f38f5a2a",
        "does not start a\nTemporal service",
    )
    for value in BOUND_VALUES + required:
        if text.count(value) != 1:
            fail(f"runtime lock boundary missing or duplicated: {value}")


def load_acquisition_module(contents: dict[str, bytes], package: Path):
    module = execute_module(
        contents["acquire_runtime.py"],
        package / "acquire_runtime.py",
        "_tf00_f3b1_acquisition_input",
    )
    expected = {
        "TOTAL_DOWNLOAD_BYTES": 80_194_803,
        "WHOLE_DEADLINE": 1200,
        "SCRATCH_LIMIT": 2 * 1024**3,
        "MEMBER_LIMIT": 20_000,
        "FILE_LIMIT": 512 * 1024**2,
        "ARCHIVE_EXPANDED_LIMIT": 768 * 1024**2,
        "COMBINED_EXPANDED_LIMIT": 1024**3,
        "MAX_CHILD_INVOCATIONS": 12,
        "PRE_ACQUISITION_CHILD_INVOCATIONS": 0,
        "ACQUISITION_CHILD_INVOCATIONS": 7,
    }
    for name, value in expected.items():
        if getattr(module, name, None) != value:
            fail(f"acquisition cap drift: {name}")
    if module.GITHUB_REDIRECTS != {
        "temporal-cli-1.8.2-darwin-arm64": (
            "release-assets.githubusercontent.com",
            "/github-production-release-asset/559700601/6e8fa200-6b71-4e27-a1f3-970099d0bebb",
        ),
        "cpython-3.14.7-20260814-darwin-arm64": (
            "release-assets.githubusercontent.com",
            "/github-production-release-asset/162334160/c2675dbc-3ec0-418f-83f2-cb32f38f5a2a",
        ),
    }:
        fail("acquisition redirect map drift")
    return module


def verify_observation(data: bytes, lock: dict, acquisition) -> None:
    try:
        document = json.loads(data)
    except json.JSONDecodeError as error:
        fail(f"observation JSON malformed: {error}")
    if not isinstance(document, dict):
        fail("observation root is not an object")
    canonical = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if data != canonical:
        fail("observation is not canonical sorted JSON")
    if set(document) != {
        "artifacts",
        "bindings",
        "cleanup",
        "commands",
        "deviations",
        "environment",
        "extraction",
        "observation_kind",
        "schema_version",
        "versions",
    }:
        fail("observation root fields mismatch")
    if (
        not isinstance(document["schema_version"], int)
        or isinstance(document["schema_version"], bool)
        or document["schema_version"] != 1
        or document["observation_kind"] != "tf00-f3b1-runtime-version-inspection-v1"
    ):
        fail("observation identity mismatch")
    if document["deviations"] != []:
        fail("observation contains deviation")
    bindings = document["bindings"]
    if bindings != {
        "acceptance_authority": BOUND_VALUES[2],
        "acceptance_record_digest": BOUND_VALUES[4],
        "acceptance_record_identity": BOUND_VALUES[3],
        "artifact_lock_digest": "sha256:" + F3A_DIGESTS["artifacts.lock.json"],
        "blueprint_digest": BOUND_VALUES[1],
        "blueprint_revision": BOUND_VALUES[0],
        "f1_families": {
            "T2": ["temporal-server", "python-state-machine-reference"],
            "T3": ["temporal-server", "python-state-machine-reference"],
        },
    }:
        fail("observation bindings mismatch")
    locked = {item["id"]: item for item in lock["artifacts"]}
    artifacts = document["artifacts"]
    if not isinstance(artifacts, list) or tuple(item.get("artifact_id") for item in artifacts) != EXPECTED_ARTIFACT_IDS:
        fail("observation artifact order mismatch")
    for item in artifacts:
        if set(item) != {"artifact_id", "final_host", "final_path", "initial_host", "redirect_count", "sha256", "size"}:
            fail("observation artifact fields mismatch")
        expected = locked[item["artifact_id"]]
        if (
            not isinstance(item["size"], int)
            or isinstance(item["size"], bool)
            or item["size"] != expected["size"]
            or item["sha256"] != expected["sha256"]
        ):
            fail("observation artifact size or Digest mismatch")
        initial = acquisition.validate_initial_url(expected)
        if item["initial_host"] != initial.hostname:
            fail("observation initial host mismatch")
        if item["artifact_id"] in acquisition.GITHUB_REDIRECTS:
            host, path = acquisition.GITHUB_REDIRECTS[item["artifact_id"]]
            if not isinstance(item["redirect_count"], int) or isinstance(item["redirect_count"], bool):
                fail("observation redirect count type mismatch")
            if (item["redirect_count"], item["final_host"], item["final_path"]) != (1, host, path):
                fail("observation redirect mismatch")
        elif (item["redirect_count"], item["final_host"], item["final_path"]) != (
            0,
            initial.hostname,
            initial.path,
        ):
            fail("observation direct response mismatch")
    commands = document["commands"]
    if not isinstance(commands, list) or tuple(item.get("id") for item in commands) != EXPECTED_COMMANDS:
        fail("observation command order mismatch")
    for command in commands:
        if set(command) != {"exit_code", "id", "output_digest"} or command["exit_code"] != 0:
            fail("observation command fields mismatch")
        if not isinstance(command["output_digest"], str) or not DIGEST_RE.fullmatch(command["output_digest"]):
            fail("observation command output Digest malformed")
    environment = document["environment"]
    if set(environment) != {"architecture", "effective_user", "host_os", "host_os_release"}:
        fail("observation environment fields mismatch")
    if environment["architecture"] != "arm64" or environment["host_os"] != "Darwin" or environment["effective_user"] != "non-root":
        fail("observation host mismatch")
    if not isinstance(environment["host_os_release"], str) or not environment["host_os_release"]:
        fail("observation host release missing")
    extraction = document["extraction"]
    if not isinstance(extraction, list) or tuple(item.get("artifact_id") for item in extraction) != EXPECTED_ARTIFACT_IDS[:2]:
        fail("observation extraction order mismatch")
    if sum(item.get("expanded_bytes", 0) for item in extraction) > acquisition.COMBINED_EXPANDED_LIMIT:
        fail("observation combined expanded bytes exceed cap")
    for item in extraction:
        if set(item) != {"artifact_id", "expanded_bytes", "member_count"}:
            fail("observation extraction fields mismatch")
        if (
            not isinstance(item["member_count"], int)
            or isinstance(item["member_count"], bool)
            or not 0 < item["member_count"] <= acquisition.MEMBER_LIMIT
        ):
            fail("observation archive member count invalid")
        if (
            not isinstance(item["expanded_bytes"], int)
            or isinstance(item["expanded_bytes"], bool)
            or not 0 < item["expanded_bytes"] <= acquisition.ARCHIVE_EXPANDED_LIMIT
        ):
            fail("observation archive expanded bytes invalid")
    expected_distributions = {
        "nexus-rpc": "1.4.0",
        "protobuf": "7.36.0",
        "temporalio": "1.31.0",
        "types-protobuf": "7.35.1.20260825",
        "typing-extensions": "4.16.0",
    }
    if document["versions"] != {
        "cli": "1.8.2",
        "distributions": expected_distributions,
        "embedded_server": "1.31.2",
        "python": "3.14.7",
        "temporalio": "1.31.0",
    }:
        fail("observation versions mismatch")
    cleanup = document["cleanup"]
    if set(cleanup) != {
        "artifact_process_groups_empty",
        "child_invocations",
        "global_state_unchanged",
        "listener_snapshot_unchanged",
        "scratch_removed",
        "service_command_executed",
    }:
        fail("observation cleanup fields mismatch")
    if (
        not isinstance(cleanup["child_invocations"], int)
        or isinstance(cleanup["child_invocations"], bool)
        or cleanup["child_invocations"] != acquisition.ACQUISITION_CHILD_INVOCATIONS
    ):
        fail("observation child invocation count invalid")
    if not (
        cleanup["artifact_process_groups_empty"] is True
        and cleanup["global_state_unchanged"] is True
        and cleanup["listener_snapshot_unchanged"] is True
        and cleanup["scratch_removed"] is True
        and cleanup["service_command_executed"] is False
    ):
        fail("observation cleanup proof mismatch")
    serialized = json.dumps(document, sort_keys=True)
    for forbidden in ("RunOutcome", "CandidateDisposition", "HypothesisDisposition", "/private/tmp/", "/var/folders/"):
        if forbidden in serialized:
            fail("observation contains forbidden output or temporary path")


def run_unit_tests(root: Path, package: Path) -> None:
    completed = subprocess.run(
        [sys.executable, str(package / "tests/test_acquire_runtime.py")],
        cwd=root,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=120,
        env={
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "LANG": "C",
            "LC_ALL": "C",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPATH": str(package),
        },
    )
    if completed.returncode != 0:
        fail("F3B1 unit tests failed:\n" + completed.stdout)


def verify(root: Path, run_tests: bool = True, expect_observation: bool | None = None) -> None:
    root = checked_root(root)
    package = root / "feasibility/tf00/f3"
    if expect_observation is None:
        expect_observation = (package / OBSERVATION).exists()
    contents = exact_f3_tree(root, expect_observation)
    verify_f3a_projection(root, contents, run_tests=run_tests)
    verify_runtime_lock(contents["RUNTIME_LOCK.md"])
    acquisition = load_acquisition_module(contents, package)
    lock = json.loads(contents["artifacts.lock.json"])
    acquisition.load_artifact_lock(root)
    if expect_observation:
        verify_observation(contents[OBSERVATION], lock, acquisition)
    if run_tests:
        run_unit_tests(root, package)
    stage = "completed observation" if expect_observation else "pre-acquisition"
    print(f"TF00 F3B1 {stage} verified; no service or feasibility disposition")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--pre-acquisition", action="store_true")
    arguments = parser.parse_args()
    try:
        verify(
            arguments.root,
            run_tests=not arguments.skip_tests,
            expect_observation=False if arguments.pre_acquisition else None,
        )
    except (VerificationError, OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SystemExit(f"TF00 F3B1 verification failed: {error}") from error
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
