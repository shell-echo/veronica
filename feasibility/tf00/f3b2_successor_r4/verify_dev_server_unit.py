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
F3B1_SUCCESSOR_NAMESPACE = "feasibility/tf00/f3b1_successor_r4"
F3B1_SUCCESSOR_STATIC_FILES = (
    "README.md",
    "FAILURE_PHASE_CONTRACT.md",
    "RUNTIME_LOCK.md",
    "acquire_runtime.py",
    "verify_runtime_unit.py",
    "tests/test_acquire_runtime.py",
    "tests/test_verify_runtime_unit.py",
)
F3B1_SUCCESSOR_DIGESTS = {
    "README.md": "4365ebcae4b9fa732d0925017095d4f55abe15eabd3a695ee7bc9ecc95e3980c",
    "FAILURE_PHASE_CONTRACT.md": "5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88",
    "RUNTIME_LOCK.md": "3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db",
    "acquire_runtime.py": "727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf",
    "verify_runtime_unit.py": "cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760",
    "tests/test_acquire_runtime.py": "e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7",
    "tests/test_verify_runtime_unit.py": "ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233",
}
F3B1_SUCCESSOR_OBSERVATION = "RUNTIME_OBSERVATION.json"
F3B1_SUCCESSOR_OBSERVATION_SHA256 = "sha256:ccc0f305ad16b883c1e8c7cd2ed9467d49ab231d1731fdd98889222df0156531"
TECHNICAL_FILES = (
    "DEV_SERVER_EXECUTION_LOCK.md",
    "execute_dev_server.py",
    "verify_dev_server_unit.py",
    "tests/test_execute_dev_server.py",
)
CANDIDATE_FILES = ("README.md",) + TECHNICAL_FILES
F1_FILES = (
    "README.md",
    "CANDIDATES.md",
    "environment_probe.py",
    "runner.py",
    "verify_baseline.py",
    "tests/test_baseline.py",
)
R24_PACKAGE = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024"
R24_VERIFIER_SHA256 = "04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d"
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
OBSERVATION_KIND = "tf00-f3b2-successor-dev-server-smoke-v1"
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


def checked_directory(root: Path, relative: str) -> Path:
    current = root
    for part in Path(relative).parts:
        current = current / part
        try:
            details = current.lstat()
        except OSError as error:
            raise VerificationError(f"cannot resolve directory {relative}") from error
        if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
            fail(f"directory path is not a regular directory: {relative}")
    return current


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
    package = checked_directory(root, "feasibility/tf00/f3b2_successor_r4")
    try:
        details = package.lstat()
    except OSError as error:
        raise VerificationError("cannot inspect F3B2 successor package") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("F3B2 successor package is not a regular directory")
    expected = set(CANDIDATE_FILES)
    observation_path = package / OBSERVATION_FILENAME
    observation_exists = observation_path.exists() or observation_path.is_symlink()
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
        fail("F3B2 successor technical tree has missing, extra, or replaced paths")
    contents = {relative: checked_relative(package, relative) for relative in sorted(expected)}
    if observation_exists:
        contents[OBSERVATION_FILENAME] = checked_relative(package, OBSERVATION_FILENAME)
    return contents


def _r4_exact_tree(root: Path) -> dict[str, bytes]:
    """Read the accepted r4 namespace without discovering or following paths."""
    package = checked_directory(root, F3B1_SUCCESSOR_NAMESPACE)
    expected = set(F3B1_SUCCESSOR_STATIC_FILES) | {F3B1_SUCCESSOR_OBSERVATION}
    actual_files: set[str] = set()
    actual_directories: set[str] = set()
    for current, directories, files in os.walk(package, followlinks=False):
        current_path = Path(current)
        for directory in directories:
            child = current_path / directory
            if child.is_symlink():
                fail(f"r4 symlink directory: {child}")
            actual_directories.add(child.relative_to(package).as_posix())
        for filename in files:
            actual_files.add((current_path / filename).relative_to(package).as_posix())
    if actual_files != expected or actual_directories != {"tests"}:
        fail("F3B1 successor namespace has missing, extra, or replaced paths")
    contents = {
        relative: checked_relative(package, relative) for relative in sorted(expected)
    }
    for relative, expected_digest in F3B1_SUCCESSOR_DIGESTS.items():
        if hashlib.sha256(contents[relative]).hexdigest() != expected_digest:
            fail(f"F3B1 successor immutable input Digest mismatch: {relative}")
    return contents


def _r4_module(root: Path, contents: dict[str, bytes]):
    package = root / F3B1_SUCCESSOR_NAMESPACE
    return load_module(
        contents["verify_runtime_unit.py"],
        package / "verify_runtime_unit.py",
        "_tf00_f3b1_successor_r4_verifier",
    )


def _r4_document(contents: dict[str, bytes], root: Path) -> dict:
    verifier = _r4_module(root, contents)
    try:
        verifier.verify(root, run_tests=False, expect_observation=True)
    except (Exception, SystemExit) as error:
        raise VerificationError("F3B1 successor observation verification failed") from error
    try:
        document = json.loads(contents[F3B1_SUCCESSOR_OBSERVATION])
    except json.JSONDecodeError as error:
        raise VerificationError("F3B1 successor observation JSON is malformed") from error
    if not isinstance(document, dict):
        fail("F3B1 successor observation is not an object")
    canonical = (json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    if contents[F3B1_SUCCESSOR_OBSERVATION] != canonical:
        fail("F3B1 successor observation is not canonical sorted JSON")
    digest_basis = dict(document)
    digest_basis.pop("observation_sha256", None)
    calculated = "sha256:" + hashlib.sha256(
        (json.dumps(digest_basis, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    ).hexdigest()
    if document.get("observation_sha256") != calculated:
        fail("F3B1 successor observation canonical Digest mismatch")
    if document.get("observation_sha256") != F3B1_SUCCESSOR_OBSERVATION_SHA256:
        fail("F3B1 successor observation Digest drift")
    return document


def verify_accepted_upstream(root: Path) -> None:
    """Run the accepted r24 verifier and bind its canonical record to the trusted tuple."""
    f3_root = checked_directory(root, "feasibility/tf00/f3")
    artifact_lock = checked_relative(f3_root, "artifacts.lock.json")
    if hashlib.sha256(artifact_lock).hexdigest() != F3A_ARTIFACT_LOCK_DIGEST.removeprefix("sha256:"):
        fail("F3A artifact lock Digest mismatch")
    r24_root = checked_directory(root, R24_PACKAGE)
    for relative in R24_FILES:
        checked_relative(r24_root, relative)
    actual = {
        child.name
        for child in r24_root.iterdir()
        if child.is_file() or child.is_symlink()
    }
    if actual != set(R24_FILES):
        fail("accepted r24 package has missing or extra files")
    verifier_path = r24_root / "verify_revision.py"
    verifier_data = checked_relative(r24_root, "verify_revision.py")
    if hashlib.sha256(verifier_data).hexdigest() != R24_VERIFIER_SHA256:
        fail("accepted r24 verifier Digest mismatch")
    try:
        revision = load_module(
            verifier_data,
            verifier_path,
            "_tf00_r24_accepted_verifier",
        )
        args = argparse.Namespace(
            root=os.fspath(root),
            expected_revision_id=BOUND_VALUES[0],
            expected_blueprint_digest=BOUND_VALUES[1],
            require_accepted=True,
            trusted_authority_id=BOUND_VALUES[2],
            trusted_record_id=BOUND_VALUES[3],
            trusted_record_digest=BOUND_VALUES[4],
            self_test=False,
        )
        metadata, adrs, digest = revision.verify_candidate(args)
        acceptance_record = checked_relative(r24_root, "ACCEPTANCE_RECORD")
        authority, record_id, record_digest = revision.parse_record(
            acceptance_record,
            metadata.revision_id,
            digest,
            adrs,
        )
    except (Exception, SystemExit) as error:
        raise VerificationError("accepted r24 authoritative verification failed") from error
    if digest != BOUND_VALUES[1]:
        fail("accepted r24 Blueprint Digest mismatch")
    if (
        authority != BOUND_VALUES[2]
        or record_id != BOUND_VALUES[3]
        or record_digest != BOUND_VALUES[4]
    ):
        fail("accepted r24 trusted tuple mismatch")


def load_r4_binding(root: Path) -> dict:
    """Return a complete, immutable binding for the accepted r4 observation."""
    root = checked_root(root)
    verify_accepted_upstream(root)
    contents = _r4_exact_tree(root)
    document = _r4_document(contents, root)
    binding = {
        "namespace": F3B1_SUCCESSOR_NAMESPACE,
        "contract_id": "tf00-f3b1-successor-failure-phase-v4",
        "observation_kind": document["observation_kind"],
        "observation_sha256": document["observation_sha256"],
        "static_sha256": {
            relative: hashlib.sha256(contents[relative]).hexdigest()
            for relative in F3B1_SUCCESSOR_STATIC_FILES
        },
        "provenance": document["provenance"],
        "bindings": document["bindings"],
        "versions": document["versions"],
        "artifacts": document["artifacts"],
        "phases": document["phases"],
        "cleanup": document["cleanup"],
    }
    return binding


def verify_lock(data: bytes) -> None:
    text = data.decode("utf-8")
    for value in BOUND_VALUES:
        if text.count(value) != 1:
            fail(f"bound value missing or duplicated: {value}")
    required = (
        "## Pre-smoke gates",
        "0 blocker / 0 major / 0 minor",
        "project_control_review",
        "previous_technical_candidate_review",
        "runtime_handoff_correction_review",
        "technical_correction_candidate_review",
        "CLI `1.8.2`",
        "Server `1.31.2`",
        "Python `3.14.7`",
        "SDK `1.31.0`",
        "127.0.0.1",
        "::1",
        "absolute SQLite filename",
        "--headless",
        "--ui-port 0",
        "--metrics-port 0",
        "SIGTERM",
        "SIGKILL",
        "process group",
        "monotonic outer lifecycle deadline",
        "first 1200",
        "60-second normal cleanup reserve",
        "shared 30-second",
        "exactly the seven locked artifacts",
        "F3A artifact lock Digest",
        "F3B1 successor observation Digest",
        "exclusive atomic create",
        "post-run closeout",
        "candidate-private JSON",
        "raw errors",
        "temporary absolute paths",
        "workflow/history IDs",
        "RunOutcome",
        "CandidateDisposition",
        "HypothesisDisposition",
        "worker, workflow",
        "SQLite/socket absence",
        "global-state stability",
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
        "OUTER_LIFECYCLE_DEADLINE_SECONDS": 1560,
        "ACQUISITION_DEADLINE_SECONDS": 1200,
        "NORMAL_CLEANUP_RESERVE_SECONDS": 60,
        "EMERGENCY_LIFECYCLE_CLEANUP_SECONDS": 30,
        "EMERGENCY_CLEANUP_GRACE_SECONDS": 0,
        "F3B1_ACQUISITION_HELPER_SHA256": F3B1_SUCCESSOR_DIGESTS["acquire_runtime.py"],
        "F3B1_SUCCESSOR_NAMESPACE": F3B1_SUCCESSOR_NAMESPACE,
        "F3B1_SUCCESSOR_CONTRACT_ID": "tf00-f3b1-successor-failure-phase-v4",
        "F3B1_SUCCESSOR_HELPER_SHA256": F3B1_SUCCESSOR_DIGESTS["acquire_runtime.py"],
        "F3B1_SUCCESSOR_CONTRACT_SHA256": F3B1_SUCCESSOR_DIGESTS["FAILURE_PHASE_CONTRACT.md"],
        "F3B1_SUCCESSOR_RUNTIME_LOCK_SHA256": F3B1_SUCCESSOR_DIGESTS["RUNTIME_LOCK.md"],
        "F3B1_SUCCESSOR_VERIFIER_SHA256": F3B1_SUCCESSOR_DIGESTS["verify_runtime_unit.py"],
        "F3B1_SUCCESSOR_TEST_ACQUIRE_SHA256": F3B1_SUCCESSOR_DIGESTS["tests/test_acquire_runtime.py"],
        "F3B1_SUCCESSOR_TEST_VERIFY_SHA256": F3B1_SUCCESSOR_DIGESTS["tests/test_verify_runtime_unit.py"],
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
    acquired_parameters = tuple(inspect.signature(runner.run_acquired_smoke).parameters)
    if acquired_parameters[:2] != ("root", "scratch_parent"):
        fail("runner does not own acquisition from the caller scratch parent")
    if acquired_parameters[3:] != (
        "project_control_review",
        "previous_technical_candidate_review",
        "runtime_handoff_correction_review",
        "technical_correction_candidate_review",
    ):
        fail("runner review-gate API drift")
    smoke_parameters = tuple(inspect.signature(runner._run_smoke).parameters)
    if smoke_parameters[:5] != (
        "cli",
        "python_runtime",
        "sdk_root",
        "runtime_root",
        "scratch_parent",
    ):
        fail("low-level smoke does not require the task-local SDK and runtime roots")
    source = data.decode("utf-8")
    for marker in (
        "probe_python_runtime(",
        "tempfile.mkdtemp(prefix=\"veronica-f3b2-lifecycle-\", dir=scratch_parent)",
        "tempfile.mkdtemp(prefix=\"veronica-f3b2-smoke-\", dir=scratch_parent)",
        "sdk_root = validate_sdk_root(bundle / \"site-packages\"",
        "expected_sha256=F3B1_ACQUISITION_HELPER_SHA256",
        "package = validate_package_root(root)",
        "candidate_signature = technical_candidate_signature(package)",
        "projection_parent=lifecycle_root",
        "verify_projection=False",
        "technical candidate bytes drifted during smoke",
        "technical candidate bytes drifted during final verification",
        "scratch_counter=aggregate_regular_bytes",
        "aggregate_regular_bytes(lifecycle_root)",
        "acquire_runtime_bundle(",
        "remove_lifecycle_root(lifecycle_root)",
        "runtime_root_removed=True",
        "emergency_lifecycle_cleanup(",
        "rollback_owned_publication(publication_state)",
        "assert_group_limits(pgid)",
        "group_settled = assert_bounded_child_group_limits(process, pgid)",
        "leader_exited = child_exited_without_reap(process.pid)",
        "members, resident = process_group_snapshot(pgid)",
        "proc_listpgrppids",
        "leader_reaped = False",
        "reap_settled_leader()",
        "elif not terminated:",
        "verify_running_listener_delta(before_listeners, running_listeners, host, port)",
        "cleanup_sqlite_files(database)",
        "install_signal_handlers(interruption_state)",
        "deferred_interrupt_signals()",
        "signal.pthread_sigmask(signal.SIG_UNBLOCK, INTERRUPT_SIGNALS)",
        "regular_file_identity(",
        "delete_owned_file(",
        "fcntl.flock(",
        "darwin_file_manager(",
        "create_darwin_file_reference(",
        "rename_darwin_file_reference(",
        "delete_darwin_file_reference(",
        "observation_reference",
        "observation_fsync_pending",
        "fsync_directory(state.observation_path.parent, state.lock_descriptor)",
        "call_immutable_acquisition_child(",
        "direct_child_pids(",
        "ACQUISITION_CHILDREN_UNKNOWN",
        "acquisition_children_settled",
        "service_process_settled",
        "child_exited_without_reap(",
        "freeze_acquisition_child_ownership(",
        "terminate_unregistered_acquisition_children(",
        "temporary_reference",
        "verify_owned_observation(",
        "commit_owned_publication(",
        "outer_deadline.remaining()",
        "restore_signal_handlers(previous_signals)",
        "outer_deadline_context.__enter__()",
        "outer_deadline_context.__exit__(*sys.exc_info())",
        "parent_deadline",
        "emergency_started",
        "parent lifecycle deadline exhausted before emergency cleanup",
        "run_bounded_child(",
        "load_r4_binding(root)",
        "F3B1_SUCCESSOR_NAMESPACE",
    ):
        if marker not in source:
            fail(f"runner proof boundary missing: {marker}")
    termination_source = inspect.getsource(runner._terminate_process_group)
    for forbidden in ("process.poll()", "process_group_empty("):
        if forbidden in termination_source:
            fail(f"termination reuses released process-group identity: {forbidden}")
    settled_guard = "if not group_settled_or_unknown():"
    first_term = "signal_owned_process_group(pgid, signal.SIGTERM)"
    if settled_guard not in termination_source:
        fail("termination does not preserve an already-settled group for reap")
    if termination_source.index(settled_guard) > termination_source.index(first_term):
        fail("termination signals an already-settled group before reap")
    group_source = inspect.getsource(runner.process_group_pids)
    if "proc_listpgrppids" not in group_source:
        fail("process-group enumeration is not group-native")
    for forbidden in ("proc_listallpids", "os.getpgid"):
        if forbidden in group_source:
            fail(f"process-group enumeration has a per-PID race: {forbidden}")
    readiness_source = inspect.getsource(runner.wait_ready)
    if "child_exited_without_reap(process.pid)" not in readiness_source:
        fail("service readiness does not preserve leader identity")
    if "process.poll()" in readiness_source:
        fail("service readiness reaps the leader before teardown")
    download_source = inspect.getsource(runner.download_locked_artifact)
    for marker in (
        "acquisition.validate_initial_url(item)",
        "artifact_id={artifact_id}",
        "initial_host={initial_host}",
        "phase=download-transfer",
        "raise SmokeError(",
    ):
        if marker not in download_source:
            fail(f"locked artifact download attribution missing: {marker}")
    acquisition_source = inspect.getsource(runner.acquire_runtime_bundle)
    if "download_locked_artifact(" not in acquisition_source:
        fail("runtime acquisition bypasses locked artifact attribution")
    if "acquisition.download_artifact(" in acquisition_source:
        fail("runtime acquisition directly calls the immutable downloader")
    acquired_source = inspect.getsource(runner.run_acquired_smoke)
    ordering = (
        "require_pre_smoke_gates(",
        "outer_started = time.monotonic()",
        "tempfile.mkdtemp(prefix=\"veronica-f3b2-lifecycle-\"",
        "projection_parent=lifecycle_root",
        "acquire_runtime_bundle(",
        "evidence = _run_smoke(",
        "remove_lifecycle_root(lifecycle_root)",
        "exclusive_atomic_json(observation, document, publication_state)",
        "expect_observation=True",
        "commit_owned_publication(",
    )
    positions = [acquired_source.find(marker) for marker in ordering]
    if any(position < 0 for position in positions) or positions != sorted(positions):
        fail("gate, lifecycle, cleanup, publication or final-verifier ordering drift")
    commit_lines = [
        line
        for line in acquired_source.splitlines()
        if "commit_owned_publication(" in line
    ]
    if len(commit_lines) != 1 or not commit_lines[0].startswith("            "):
        fail("publication commit escaped the outer deadline region")
    commit_source = inspect.getsource(runner.commit_owned_publication)
    if commit_source.count("outer_deadline.remaining()") < 3:
        fail("publication commit lacks per-phase deadline guards")
    outer_enter = acquired_source.find("outer_deadline_context.__enter__()")
    final_restore = acquired_source.rfind("restore_signal_handlers(previous_signals)")
    outer_exit = acquired_source.find("outer_deadline_context.__exit__(*sys.exc_info())")
    if min(outer_enter, final_restore, outer_exit) < 0 or not outer_enter < final_restore < outer_exit:
        fail("normal signal restoration escaped the outer deadline context")
    emergency_source = inspect.getsource(runner.emergency_lifecycle_cleanup)
    emergency_deadline = emergency_source.find("with acquisition.absolute_deadline(")
    ignored_signals = emergency_source.find("with ignored_interrupt_signals():")
    if min(emergency_deadline, ignored_signals) < 0 or emergency_deadline > ignored_signals:
        fail("emergency signal restoration escaped its deadline context")
    emergency_function = inspect.getsource(runner.emergency_lifecycle_cleanup)
    if "emergency_end = min(emergency_end, parent_deadline)" not in emergency_function:
        fail("emergency cleanup does not inherit the parent deadline")
    if "if emergency_end <= emergency_started:" not in emergency_function:
        fail("expired parent deadline starts emergency cleanup")
    emergency_call = acquired_source.find("emergency_lifecycle_cleanup(")
    outer_argument = acquired_source.find("outer_end,", emergency_call)
    if emergency_call < 0 or outer_argument < emergency_call:
        fail("normal failure cleanup does not receive the parent outer deadline")
    if "ignored_interrupt_signals" in inspect.getsource(runner.terminate_process_group):
        fail("normal process-group cleanup ignores interrupt signals")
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
        runner.require_pre_smoke_gates("0/0/0", "0/0/0", "0/0/0", "0/0/0")
    except runner.SmokeError as error:
        raise VerificationError("valid pre-smoke gates rejected") from error
    valid = ["0/0/0"] * 4
    for position in range(4):
        for gate in ("0/1/0", "1/0/0", "", "pass"):
            candidate = list(valid)
            candidate[position] = gate
            try:
                runner.require_pre_smoke_gates(*candidate)
            except runner.SmokeError:
                pass
            else:
                fail("non-zero pre-smoke gate accepted")


def verify_observation(data: bytes, successor_binding: dict | None = None) -> None:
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
    if not isinstance(successor_binding, dict):
        fail("F3B1 successor binding is required")
    expected_bindings = {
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
        "f3b1_successor": successor_binding,
    }
    if document["bindings"] != expected_bindings:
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
        or set(deadline)
        != {
            "acquisition_seconds",
            "emergency_cleanup_seconds",
            "normal_cleanup_reserve_seconds",
            "outer_lifecycle_seconds",
            "service_seconds",
            "single_monotonic_outer",
        }
        or any(type(value) is not int for key, value in deadline.items() if key != "single_monotonic_outer")
        or type(deadline.get("single_monotonic_outer")) is not bool
        or deadline
        != {
            "acquisition_seconds": 1200,
            "emergency_cleanup_seconds": 30,
            "normal_cleanup_reserve_seconds": 60,
            "outer_lifecycle_seconds": 1560,
            "service_seconds": 300,
            "single_monotonic_outer": True,
        }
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
            "runtime_root_removed",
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
        "runtime_root_removed": True,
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


def verify_upstream_projection(
    root: Path,
    contents: dict[str, bytes],
    temporary_parent: Path | None = None,
) -> None:
    if temporary_parent is not None:
        try:
            parent_details = temporary_parent.lstat()
        except OSError as error:
            raise VerificationError("cannot inspect projection parent") from error
        if stat.S_ISLNK(parent_details.st_mode) or not stat.S_ISDIR(parent_details.st_mode):
            fail("projection parent is not a regular directory")
        temporary_parent = temporary_parent.resolve(strict=True)
    projection: Path | None = None
    previous = sys.dont_write_bytecode
    try:
        with tempfile.TemporaryDirectory(
            prefix="veronica-f3b2-upstream-",
            dir=temporary_parent,
        ) as temporary_name:
            projection = Path(temporary_name)
            for relative in F1_FILES:
                exclusive_copy(projection / "feasibility/tf00" / relative, checked_relative(root / "feasibility/tf00", relative))
            for relative in R24_FILES:
                exclusive_copy(projection / R24_PACKAGE / relative, checked_relative(root / R24_PACKAGE, relative))
            for relative in F3A_FILES:
                exclusive_copy(
                    projection / "feasibility/tf00/f3" / relative,
                    checked_relative(root / "feasibility/tf00/f3", relative),
                )
            for relative in F3B1_SUCCESSOR_STATIC_FILES + (F3B1_SUCCESSOR_OBSERVATION,):
                source_key = f"{F3B1_SUCCESSOR_NAMESPACE}/{relative}"
                source_data = contents.get(
                    source_key,
                    checked_relative(root / F3B1_SUCCESSOR_NAMESPACE, relative),
                )
                exclusive_copy(
                    projection / F3B1_SUCCESSOR_NAMESPACE / relative,
                    source_data,
                )
            try:
                binding = load_r4_binding(projection)
            except (Exception, SystemExit) as error:
                raise VerificationError("F3A/F3B1 successor no-Git projection failed") from error
            if binding["observation_sha256"] != F3B1_SUCCESSOR_OBSERVATION_SHA256:
                fail("F3B1 successor projection binding drift")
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


def verify(
    root: Path,
    *,
    run_tests: bool = True,
    expect_observation: bool | None = None,
    verify_projection: bool = True,
    projection_parent: Path | None = None,
) -> None:
    root = checked_root(root)
    package = root / "feasibility/tf00/f3b2_successor_r4"
    contents = exact_tree(root, expect_observation=expect_observation)
    verify_accepted_upstream(root)
    successor_binding = load_r4_binding(root)
    verify_lock(contents["DEV_SERVER_EXECUTION_LOCK.md"])
    verify_runner_module(contents["execute_dev_server.py"], package / "execute_dev_server.py")
    if verify_projection:
        verify_upstream_projection(root, contents, temporary_parent=projection_parent)
    elif projection_parent is not None:
        fail("projection parent supplied while upstream projection is disabled")
    if OBSERVATION_FILENAME in contents:
        verify_observation(contents[OBSERVATION_FILENAME], successor_binding)
    if run_tests:
        run_unit_tests(root, package)
    state = "completed observation" if OBSERVATION_FILENAME in contents else "pre-smoke candidate"
    print(f"TF00 F3B2 successor {state} verified; no service or workflow started")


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
