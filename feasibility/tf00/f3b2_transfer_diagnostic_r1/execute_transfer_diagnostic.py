#!/usr/bin/env python3
"""Run one acquisition-only transfer diagnostic with the immutable F3B1 r4 helper."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import ssl
import stat
import sys
import tempfile
import time
import types
from pathlib import Path
from typing import Any, Mapping

sys.dont_write_bytecode = True


CANDIDATE_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_r1"
HELPER_NAMESPACE = "feasibility/tf00/f3b1_successor_r4"
F3A_ARTIFACT_LOCK_SHA256 = "8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
F3B1_HELPER_SHA256 = "727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf"
F3B1_CONTRACT_SHA256 = "5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88"
F3B1_RUNTIME_LOCK_SHA256 = "3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db"
F3B1_VERIFIER_SHA256 = "cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760"
F3B1_TEST_ACQUIRE_SHA256 = "e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7"
F3B1_TEST_VERIFY_SHA256 = "ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233"
BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
ACCEPTANCE_AUTHORITY = "veronica-repository-owner"
ACCEPTANCE_RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
ACCEPTANCE_RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"
CONTRACT_ID = "tf00-f3b2-transfer-diagnostic-v1"
RECORD_KIND = "tf00-f3b2-transfer-failure-v1"
RECORD_FILENAME = "TRANSFER_FAILURE_RECORD.json"
OUTER_DEADLINE_SECONDS = 1560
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
STATIC_FILES = (
    "README.md",
    "FAILURE_PHASE_CONTRACT.md",
    "TRANSFER_DIAGNOSTIC_LOCK.md",
    "execute_transfer_diagnostic.py",
    "verify_transfer_diagnostic_unit.py",
    "tests/test_execute_transfer_diagnostic.py",
    "tests/test_verify_transfer_diagnostic_unit.py",
)


class DiagnosticError(RuntimeError):
    """A failure that must never be persisted as raw diagnostic data."""


def fail(message: str) -> None:
    raise DiagnosticError(message)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json_bytes(document: Mapping[str, Any], *, omit_record_digest: bool = False) -> bytes:
    value = dict(document)
    if omit_record_digest:
        value.pop("record_sha256", None)
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def checked_bytes(path: Path) -> bytes:
    try:
        details = path.lstat()
    except OSError as error:
        raise DiagnosticError("candidate input is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        fail("candidate input is not a regular single-link file")
    data = path.read_bytes()
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise DiagnosticError("candidate input is not UTF-8") from error
    if b"\x00" in data or b"\r" in data or not data.endswith(b"\n"):
        fail("candidate input encoding boundary mismatch")
    return data


def load_module(path: Path, name: str, expected_sha256: str | None = None) -> types.ModuleType:
    data = checked_bytes(path)
    if expected_sha256 is not None and sha256_bytes(data) != expected_sha256:
        fail("immutable helper Digest mismatch")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(data, str(path), "exec", dont_inherit=True)
        exec(code, module.__dict__)
    except Exception as error:
        raise DiagnosticError("candidate module could not be loaded") from error
    return module


def validate_root(root: Path) -> Path:
    absolute = Path(os.path.abspath(os.fspath(root)))
    try:
        details = absolute.lstat()
    except OSError as error:
        raise DiagnosticError("repository root is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("repository root is not a regular directory")
    return absolute.resolve(strict=True)


def validate_scratch_parent(parent: Path) -> Path:
    absolute = Path(os.path.abspath(os.fspath(parent)))
    try:
        details = absolute.lstat()
    except OSError as error:
        raise DiagnosticError("scratch parent is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("scratch parent is not a regular directory")
    return absolute.resolve(strict=True)


def validate_gates(gates: Mapping[str, str]) -> None:
    if set(gates) != {"project_control", "previous_candidate", "dispatch", "technical_candidate"}:
        fail("review gate set mismatch")
    if any(value != "0/0/0" for value in gates.values()):
        fail("review gate is not exact 0/0/0")


def candidate_dir(root: Path) -> Path:
    return root / CANDIDATE_NAMESPACE


def record_path(root: Path) -> Path:
    return candidate_dir(root) / RECORD_FILENAME


def candidate_digests(root: Path) -> dict[str, str]:
    package = candidate_dir(root)
    values: dict[str, str] = {}
    for relative in STATIC_FILES:
        values[relative] = sha256_bytes(checked_bytes(package / relative))
    return values


def validate_trace_payload(helper: types.ModuleType, payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    events = payload.get("events")
    if not isinstance(events, list) or not events:
        fail("phase trace is empty")
    normalized: list[dict[str, Any]] = []
    for event in events:
        if not isinstance(event, dict) or set(event) != {"scope", "item_ordinal", "hop_ordinal", "phase"}:
            fail("phase event schema mismatch")
        normalized.append(dict(event))
    trace = helper.PhaseTrace()
    trace.events = normalized
    if not trace.valid():
        fail("phase trace prefix is invalid")
    return normalized


def build_failure_record(
    root: Path,
    helper: types.ModuleType,
    trace_payload: Mapping[str, Any],
    failure_payload: Mapping[str, Any],
) -> dict[str, Any]:
    events = validate_trace_payload(helper, trace_payload)
    if set(failure_payload) != {"artifact_id", "initial_host", "phase", "code", "cleanup_complete"}:
        fail("failure payload schema mismatch")
    artifact_id = failure_payload["artifact_id"]
    initial_host = failure_payload["initial_host"]
    phase = failure_payload["phase"]
    code = failure_payload["code"]
    if not isinstance(artifact_id, str) or not artifact_id:
        fail("failure artifact identity missing")
    if not isinstance(initial_host, str) or initial_host not in {"github.com", "files.pythonhosted.org"}:
        fail("failure initial host is not locked")
    if phase not in PHASES or code not in FAILURE_CODES:
        fail("failure phase or code is not contracted")
    if failure_payload["cleanup_complete"] is not False:
        fail("helper failure payload must be pre-cleanup")
    if not events or phase != events[-1]["phase"]:
        fail("failure phase does not match the final trace event")
    locked = helper.load_artifact_lock(root)
    locked_hosts = {
        item["id"]: helper.validate_initial_url(item).hostname
        for item in locked["artifacts"]
    }
    if artifact_id not in locked_hosts or locked_hosts[artifact_id] != initial_host:
        fail("failure artifact is not the locked artifact")
    digests = candidate_digests(root)
    document: dict[str, Any] = {
        "record_kind": RECORD_KIND,
        "schema_version": 1,
        "record_digest_basis": "canonical-json-with-record_sha256-omitted",
        "bindings": {
            "r24": {
                "revision": BLUEPRINT_REVISION,
                "blueprint_digest": BLUEPRINT_DIGEST,
                "acceptance_authority": ACCEPTANCE_AUTHORITY,
                "acceptance_record_id": ACCEPTANCE_RECORD_ID,
                "acceptance_record_digest": ACCEPTANCE_RECORD_DIGEST,
            },
            "f3a_artifact_lock_sha256": "sha256:" + F3A_ARTIFACT_LOCK_SHA256,
            "f3b1": {
                "namespace": HELPER_NAMESPACE,
                "helper_sha256": "sha256:" + F3B1_HELPER_SHA256,
                "contract_sha256": "sha256:" + F3B1_CONTRACT_SHA256,
                "runtime_lock_sha256": "sha256:" + F3B1_RUNTIME_LOCK_SHA256,
                "verifier_sha256": "sha256:" + F3B1_VERIFIER_SHA256,
                "test_acquire_sha256": "sha256:" + F3B1_TEST_ACQUIRE_SHA256,
                "test_verify_sha256": "sha256:" + F3B1_TEST_VERIFY_SHA256,
            },
            "candidate": {
                "namespace": CANDIDATE_NAMESPACE,
                "contract_id": CONTRACT_ID,
                "file_sha256": {key: "sha256:" + value for key, value in sorted(digests.items())},
            },
        },
        "artifact": {"id": artifact_id, "initial_host": initial_host},
        "events": events,
        "failure": {"phase": phase, "code": code},
        "cleanup_complete": True,
        "observation_status": "absent",
        "record_sha256": "",
    }
    document["record_sha256"] = sha256_bytes(canonical_json_bytes(document, omit_record_digest=True))
    return document


def exclusive_atomic_json(path: Path, document: Mapping[str, Any]) -> None:
    if path.exists() or path.is_symlink():
        fail("failure record already exists")
    data = canonical_json_bytes(document)
    temporary = path.with_name("." + path.name + ".tmp")
    descriptor: int | None = None
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as output:
            descriptor = None
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        os.link(temporary, path, follow_symlinks=False)
    except FileExistsError as error:
        raise DiagnosticError("failure record publication raced") from error
    except OSError as error:
        raise DiagnosticError("failure record publication failed") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def remove_lifecycle_root(path: Path) -> None:
    if path.is_symlink():
        fail("lifecycle root became a symlink")
    if path.exists():
        shutil.rmtree(path)
    if path.exists() or path.is_symlink():
        fail("lifecycle root cleanup failed")


def run(
    root: Path,
    scratch_parent: Path,
    gates: Mapping[str, str],
) -> str:
    root = validate_root(root)
    scratch_parent = validate_scratch_parent(scratch_parent)
    validate_gates(gates)
    package = candidate_dir(root)
    verifier = load_module(package / "verify_transfer_diagnostic_unit.py", "_tf00_transfer_verifier")
    verifier.verify(root, expect_record=False)
    helper_path = root / HELPER_NAMESPACE / "acquire_runtime.py"
    helper = load_module(helper_path, "_tf00_f3b1_r4_helper", F3B1_HELPER_SHA256)
    helper.check_environment(os.environ)
    lock = helper.load_artifact_lock(root)
    before_global = helper.global_state_signature(root)
    lifecycle_root: Path | None = None
    trace = helper.PhaseTrace()
    failure: Mapping[str, Any] | None = None
    unsanitized_error: BaseException | None = None
    before_listener: str | None = None
    deadline = time.monotonic() + OUTER_DEADLINE_SECONDS
    try:
        lifecycle_root = Path(tempfile.mkdtemp(prefix="veronica-f3b2-transfer-", dir=scratch_parent))
        lifecycle_root.chmod(0o700)
        environment = helper.minimal_child_environment(lifecycle_root)
        budget = helper.ChildBudget()
        before = helper.listener_snapshot(lifecycle_root, environment, budget, deadline)
        before_listener = before.stdout
        trace.emit("run", 0, 0, "preflight")
        context = ssl.create_default_context()
        helper.reject_tls_key_logging(context)
        downloads = lifecycle_root / "downloads"
        downloads.mkdir(mode=0o700)
        for ordinal, item in enumerate(lock["artifacts"]):
            if time.monotonic() >= deadline:
                fail("outer lifecycle deadline expired")
            destination = downloads / item["filename"]
            try:
                helper.download_artifact(
                    item,
                    destination,
                    context,
                    deadline,
                    helper.scratch_bytes(lifecycle_root),
                    trace=trace,
                    item_ordinal=ordinal,
                )
            except BaseException as error:
                if trace.failures:
                    failure = dict(trace.failures[-1])
                else:
                    unsanitized_error = error
                break
        after = helper.listener_snapshot(lifecycle_root, environment, budget, deadline)
        if before_listener != after.stdout:
            fail("listener snapshot changed")
        if helper.global_state_signature(root) != before_global:
            fail("global state changed")
    finally:
        if lifecycle_root is not None:
            try:
                remove_lifecycle_root(lifecycle_root)
            except BaseException:
                failure = None
                raise
    if unsanitized_error is not None:
        raise DiagnosticError("transfer failure had no sanitized trace") from unsanitized_error
    if failure is None:
        return "no-transfer-failure"
    verifier.verify(root, expect_record=False)
    document = build_failure_record(root, helper, trace.payload(), failure)
    exclusive_atomic_json(record_path(root), document)
    return "failure-record-published"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--scratch-parent", type=Path, required=True)
    parser.add_argument("--project-control-review", required=True)
    parser.add_argument("--previous-candidate-review", required=True)
    parser.add_argument("--dispatch-review", required=True)
    parser.add_argument("--technical-candidate-review", required=True)
    args = parser.parse_args(argv)
    gates = {
        "project_control": args.project_control_review,
        "previous_candidate": args.previous_candidate_review,
        "dispatch": args.dispatch_review,
        "technical_candidate": args.technical_candidate_review,
    }
    try:
        result = run(args.root, args.scratch_parent, gates)
    except DiagnosticError:
        return 2
    return 0 if result in {"no-transfer-failure", "failure-record-published"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
