#!/usr/bin/env python3
"""Offline, fail-closed verifier for the F3B2 transfer diagnostic r4 candidate."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import types
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

sys.dont_write_bytecode = True

CANDIDATE_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_r4"
HELPER_NAMESPACE = "feasibility/tf00/f3b1_successor_r4"
R24_NAMESPACE = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024"
R24_VERIFIER_SHA256 = "04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d"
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
CONTRACT_ID = "tf00-f3b2-transfer-diagnostic-v3"
RECORD_KIND = "tf00-f3b2-transfer-failure-v3"
RECORD_FILENAME = "TRANSFER_FAILURE_RECORD.json"
STATIC_FILES = (
    "README.md",
    "FAILURE_PHASE_CONTRACT.md",
    "TRANSFER_DIAGNOSTIC_LOCK.md",
    "execute_transfer_diagnostic.py",
    "verify_transfer_diagnostic_unit.py",
    "tests/test_execute_transfer_diagnostic.py",
    "tests/test_verify_transfer_diagnostic_unit.py",
)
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
TRANSFER_SCOPES = {"run", "artifact"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class VerificationError(RuntimeError):
    """A candidate or record failed a closed validation boundary."""


def fail(message: str) -> None:
    raise VerificationError(message)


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
        raise VerificationError("required path is missing") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        fail("required path is not a regular single-link file")
    try:
        data = path.read_bytes()
        data.decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise VerificationError("required path is not valid UTF-8") from error
    if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
        fail("required path violates UTF-8/LF boundary")
    return data


def checked_root(root: Path) -> Path:
    absolute = Path(os.path.abspath(os.fspath(root)))
    try:
        details = absolute.lstat()
    except OSError as error:
        raise VerificationError("repository root is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("repository root is not a regular directory")
    return absolute.resolve(strict=True)


def safe_path(root: Path, relative: str, *, directory: bool) -> Path:
    """Resolve a repository-relative path without traversing symlinked components."""
    base = checked_root(root)
    parts = PurePosixPath(relative).parts
    if not parts or PurePosixPath(relative).is_absolute() or ".." in parts:
        fail("protected path is not repository-relative")
    current = base
    for index, part in enumerate(parts):
        current = current / part
        try:
            details = current.lstat()
        except OSError as error:
            raise VerificationError("protected path is missing") from error
        if stat.S_ISLNK(details.st_mode):
            fail("protected path contains a symlink")
        if index < len(parts) - 1 and not stat.S_ISDIR(details.st_mode):
            fail("protected path component is not a directory")
    final = current.lstat()
    if directory and not stat.S_ISDIR(final.st_mode):
        fail("protected path is not a directory")
    if not directory and (not stat.S_ISREG(final.st_mode) or final.st_nlink != 1):
        fail("protected path is not a regular file")
    return current


def load_module(path: Path, name: str, expected_sha256: str | None = None) -> types.ModuleType:
    data = checked_bytes(path)
    if expected_sha256 is not None and sha256_bytes(data) != expected_sha256:
        fail("immutable source Digest mismatch")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(data, str(path), "exec", dont_inherit=True)
        exec(code, module.__dict__)
    except Exception as error:
        sys.modules.pop(name, None)
        raise VerificationError("source module could not be loaded") from error
    sys.modules.pop(name, None)
    return module


def candidate_dir(root: Path) -> Path:
    return safe_path(root, CANDIDATE_NAMESPACE, directory=True)


def candidate_digests(root: Path) -> dict[str, str]:
    package = candidate_dir(root)
    return {relative: sha256_bytes(checked_bytes(package / relative)) for relative in STATIC_FILES}


def upstream_digests(root: Path) -> dict[str, str]:
    base = safe_path(root, HELPER_NAMESPACE, directory=True)
    paths = {
        "helper_sha256": f"{HELPER_NAMESPACE}/acquire_runtime.py",
        "contract_sha256": f"{HELPER_NAMESPACE}/FAILURE_PHASE_CONTRACT.md",
        "runtime_lock_sha256": f"{HELPER_NAMESPACE}/RUNTIME_LOCK.md",
        "verifier_sha256": f"{HELPER_NAMESPACE}/verify_runtime_unit.py",
        "test_acquire_sha256": f"{HELPER_NAMESPACE}/tests/test_acquire_runtime.py",
        "test_verify_sha256": f"{HELPER_NAMESPACE}/tests/test_verify_runtime_unit.py",
    }
    return {key: sha256_bytes(checked_bytes(safe_path(root, relative, directory=False))) for key, relative in paths.items()}


def _actual_relative_paths(package: Path) -> tuple[set[str], set[str]]:
    files: set[str] = set()
    directories: set[str] = set()
    try:
        for path in package.rglob("*"):
            relative = path.relative_to(package).as_posix()
            details = path.lstat()
            if stat.S_ISLNK(details.st_mode):
                files.add(relative)
            elif stat.S_ISDIR(details.st_mode):
                directories.add(relative)
            elif stat.S_ISREG(details.st_mode):
                files.add(relative)
            else:
                files.add(relative)
    except OSError as error:
        raise VerificationError("candidate tree cannot be enumerated") from error
    return files, directories


def validate_candidate_tree(root: Path, *, expect_record: bool) -> None:
    package = candidate_dir(root)
    try:
        details = package.lstat()
    except OSError as error:
        raise VerificationError("candidate namespace is missing") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("candidate namespace is not a directory")
    files, directories = _actual_relative_paths(package)
    expected_files = set(STATIC_FILES)
    if expect_record:
        expected_files.add(RECORD_FILENAME)
    if files != expected_files or directories != {"tests"}:
        fail("candidate namespace has extra or missing paths")
    if not expect_record and (package / RECORD_FILENAME).exists():
        fail("failure record must be absent during candidate review")
    for relative in STATIC_FILES:
        checked_bytes(package / relative)


def _r24_expected_paths(r24_module: types.ModuleType) -> set[str]:
    names = set(r24_module.MEMBER_FILENAMES)
    names.update({"ACCEPTANCE_RECORD", "verify_revision.py"})
    return names


def verify_r24(root: Path) -> None:
    package = safe_path(root, R24_NAMESPACE, directory=True)
    verifier_path = safe_path(root, f"{R24_NAMESPACE}/verify_revision.py", directory=False)
    verifier_data = checked_bytes(verifier_path)
    if sha256_bytes(verifier_data) != R24_VERIFIER_SHA256:
        fail("accepted r24 verifier Digest mismatch")
    r24 = load_module(verifier_path, "_tf00_r24_verify", R24_VERIFIER_SHA256)
    files, directories = _actual_relative_paths(package)
    if files != _r24_expected_paths(r24) or directories:
        fail("accepted r24 package tree is not exact")
    args = argparse.Namespace(
        root=str(root),
        expected_revision_id=BLUEPRINT_REVISION,
        expected_blueprint_digest=BLUEPRINT_DIGEST,
        require_accepted=True,
        trusted_authority_id=ACCEPTANCE_AUTHORITY,
        trusted_record_id=ACCEPTANCE_RECORD_ID,
        trusted_record_digest=ACCEPTANCE_RECORD_DIGEST,
    )
    try:
        metadata, adrs, digest = r24.verify_candidate(args)
        record = checked_bytes(package / "ACCEPTANCE_RECORD")
        authority, record_id, computed = r24.parse_record(record, metadata.revision_id, digest, adrs)
    except Exception as error:
        raise VerificationError("authoritative r24 accepted-consumption failed") from error
    if digest != BLUEPRINT_DIGEST or authority != ACCEPTANCE_AUTHORITY or record_id != ACCEPTANCE_RECORD_ID:
        fail("authoritative r24 tuple mismatch")
    if computed != ACCEPTANCE_RECORD_DIGEST:
        fail("authoritative r24 record Digest mismatch")


def validate_gates(gates: Mapping[str, str]) -> None:
    expected = {"project_control", "previous_candidate", "dispatch", "technical_candidate"}
    if set(gates) != expected or any(value != "0/0/0" for value in gates.values()):
        fail("review gates must all be exact 0/0/0")


def _validate_transfer_events(helper: types.ModuleType, events: Any, lock: Mapping[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(events, list) or not events:
        fail("phase events must be a non-empty list")
    normalized: list[dict[str, Any]] = []
    for event in events:
        if not isinstance(event, dict) or set(event) != {"scope", "item_ordinal", "hop_ordinal", "phase"}:
            fail("phase event fields mismatch")
        if event["scope"] not in TRANSFER_SCOPES or event["phase"] not in PHASES:
            fail("phase scope or phase is outside transfer contract")
        if not isinstance(event["item_ordinal"], int) or isinstance(event["item_ordinal"], bool) or event["item_ordinal"] < 0:
            fail("phase item ordinal is malformed")
        if not isinstance(event["hop_ordinal"], int) or isinstance(event["hop_ordinal"], bool) or event["hop_ordinal"] not in (0, 1):
            fail("phase hop ordinal is malformed")
        normalized.append(dict(event))
    if normalized[0] != {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}:
        fail("run/preflight must be first")
    trace = helper.PhaseTrace()
    trace.events = list(normalized)
    if not trace.valid():
        fail("phase trace is not a legal immutable-helper prefix")
    if sum(event["scope"] == "run" for event in normalized) != 1:
        fail("run/preflight may occur only once")
    artifacts: dict[int, list[dict[str, Any]]] = {}
    for event in normalized:
        if event["scope"] == "artifact":
            artifacts.setdefault(event["item_ordinal"], []).append(event)
    if not artifacts:
        fail("transfer record must contain an artifact event")
    locked = lock.get("artifacts")
    if not isinstance(locked, list) or len(locked) != 7:
        fail("locked artifact set is malformed")
    ordinals = sorted(artifacts)
    if any(ordinal < 0 or ordinal >= len(locked) for ordinal in ordinals):
        fail("artifact ordinal exceeds locked artifact set")
    if ordinals != list(range(ordinals[-1] + 1)):
        fail("artifact ordinals must increase without gaps")
    for ordinal in ordinals:
        phases = [(event["hop_ordinal"], event["phase"]) for event in artifacts[ordinal]]
        base = [(0, "connect"), (0, "request"), (0, "response-headers"), (0, "response-body"), (0, "artifact-validation")]
        redirect = [
            (0, "connect"), (0, "request"), (0, "response-headers"), (0, "redirect-validation"),
            (1, "connect"), (1, "request"), (1, "response-headers"), (1, "response-body"), (1, "artifact-validation"),
        ]
        allowed = redirect if any(hop == 1 for hop, _ in phases) else base
        if phases != allowed[: len(phases)]:
            fail("artifact event prefix is invalid")
        if any(hop == 1 for hop, _ in phases):
            artifact_id = locked[ordinal].get("id") if ordinal < len(locked) else None
            if artifact_id not in {"temporal-cli-1.8.2-darwin-arm64", "cpython-3.14.7-20260814-darwin-arm64"}:
                fail("redirect is not allowed for this locked artifact")
    for ordinal in ordinals[:-1]:
        if artifacts[ordinal][-1]["phase"] != "artifact-validation":
            fail("a preceding artifact must be complete")
    return normalized


def validate_phase_events(helper: types.ModuleType, events: Any, lock: Mapping[str, Any]) -> list[dict[str, Any]]:
    return _validate_transfer_events(helper, events, lock)


def validate_record(root: Path, helper: types.ModuleType, lock: Mapping[str, Any]) -> None:
    path = candidate_dir(root) / RECORD_FILENAME
    data = checked_bytes(path)
    try:
        record = json.loads(data.decode("utf-8"))
    except (TypeError, ValueError) as error:
        raise VerificationError("failure record is not JSON") from error
    if not isinstance(record, dict):
        fail("failure record must be an object")
    expected_keys = {
        "record_kind", "schema_version", "record_digest_basis", "bindings", "artifact", "events",
        "failure", "cleanup_complete", "observation_status", "record_sha256",
    }
    if set(record) != expected_keys:
        fail("failure record top-level fields mismatch")
    if record["record_kind"] != RECORD_KIND or record["schema_version"] != 3:
        fail("failure record identity mismatch")
    if record["record_digest_basis"] != "canonical-json-with-record_sha256-omitted":
        fail("failure record Digest basis mismatch")
    if record["cleanup_complete"] is not True or record["observation_status"] != "absent":
        fail("failure record cleanup or observation status mismatch")
    if not isinstance(record["record_sha256"], str) or record["record_sha256"] != sha256_bytes(canonical_json_bytes(record, omit_record_digest=True)):
        fail("failure record self-Digest mismatch")
    if data != canonical_json_bytes(record):
        fail("failure record bytes are not canonical")
    bindings = record["bindings"]
    expected_r24 = {
        "revision": BLUEPRINT_REVISION,
        "blueprint_digest": BLUEPRINT_DIGEST,
        "acceptance_authority": ACCEPTANCE_AUTHORITY,
        "acceptance_record_id": ACCEPTANCE_RECORD_ID,
        "acceptance_record_digest": ACCEPTANCE_RECORD_DIGEST,
    }
    expected_f3b1 = {
        "namespace": HELPER_NAMESPACE,
        "helper_sha256": "sha256:" + F3B1_HELPER_SHA256,
        "contract_sha256": "sha256:" + F3B1_CONTRACT_SHA256,
        "runtime_lock_sha256": "sha256:" + F3B1_RUNTIME_LOCK_SHA256,
        "verifier_sha256": "sha256:" + F3B1_VERIFIER_SHA256,
        "test_acquire_sha256": "sha256:" + F3B1_TEST_ACQUIRE_SHA256,
        "test_verify_sha256": "sha256:" + F3B1_TEST_VERIFY_SHA256,
    }
    if not isinstance(bindings, dict) or set(bindings) != {"r24", "f3a_artifact_lock_sha256", "f3b1", "candidate"}:
        fail("failure record binding fields mismatch")
    if bindings["r24"] != expected_r24 or bindings["f3a_artifact_lock_sha256"] != "sha256:" + F3A_ARTIFACT_LOCK_SHA256:
        fail("r24 or F3A binding mismatch")
    if bindings["f3b1"] != expected_f3b1:
        fail("F3B1 binding mismatch")
    candidate = bindings["candidate"]
    if not isinstance(candidate, dict) or set(candidate) != {"namespace", "contract_id", "file_sha256"}:
        fail("candidate binding fields mismatch")
    if candidate["namespace"] != CANDIDATE_NAMESPACE or candidate["contract_id"] != CONTRACT_ID:
        fail("candidate binding identity mismatch")
    expected_files = {key: "sha256:" + value for key, value in sorted(candidate_digests(root).items())}
    if candidate["file_sha256"] != expected_files:
        fail("candidate file Digest binding mismatch")
    artifact = record["artifact"]
    if not isinstance(artifact, dict) or set(artifact) != {"id", "initial_host"}:
        fail("record artifact fields mismatch")
    if not isinstance(artifact["id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", artifact["id"]):
        fail("record artifact identity malformed")
    if artifact["initial_host"] not in {"github.com", "files.pythonhosted.org"}:
        fail("record initial host is not locked")
    events = validate_phase_events(helper, record["events"], lock)
    final = events[-1]
    ordinal = final["item_ordinal"]
    if ordinal < 0 or ordinal >= len(lock["artifacts"]) or lock["artifacts"][ordinal].get("id") != artifact["id"]:
        fail("record artifact does not match final trace ordinal")
    expected_host = helper.validate_initial_url(lock["artifacts"][ordinal]).hostname
    if expected_host != artifact["initial_host"]:
        fail("record initial host does not match F3A lock")
    failure = record["failure"]
    if not isinstance(failure, dict) or set(failure) != {"phase", "code"}:
        fail("failure fields mismatch")
    if failure["phase"] not in PHASES or failure["code"] not in FAILURE_CODES or failure["phase"] != final["phase"]:
        fail("failure phase or code is outside the final transfer event")


def verify(root: Path, *, expect_record: bool = False) -> None:
    root = checked_root(root)
    validate_candidate_tree(root, expect_record=expect_record)
    verify_r24(root)
    helper = load_module(root / HELPER_NAMESPACE / "acquire_runtime.py", "_tf00_f3b1_r4_helper", F3B1_HELPER_SHA256)
    if tuple(helper.PHASES) != PHASES or tuple(helper.FAILURE_CODES) != FAILURE_CODES:
        fail("immutable helper phase or failure contract drifted")
    expected_upstream = {
        "helper_sha256": F3B1_HELPER_SHA256,
        "contract_sha256": F3B1_CONTRACT_SHA256,
        "runtime_lock_sha256": F3B1_RUNTIME_LOCK_SHA256,
        "verifier_sha256": F3B1_VERIFIER_SHA256,
        "test_acquire_sha256": F3B1_TEST_ACQUIRE_SHA256,
        "test_verify_sha256": F3B1_TEST_VERIFY_SHA256,
    }
    if upstream_digests(root) != expected_upstream:
        fail("immutable F3B1 source Digest drifted")
    lock_path = safe_path(root, "feasibility/tf00/f3/artifacts.lock.json", directory=False)
    lock_data = checked_bytes(lock_path)
    if sha256_bytes(lock_data) != F3A_ARTIFACT_LOCK_SHA256:
        fail("F3A artifact lock Digest mismatch")
    try:
        lock = helper.load_artifact_lock(root)
    except Exception as error:
        raise VerificationError("F3A artifact lock failed authoritative helper validation") from error
    record = candidate_dir(root) / RECORD_FILENAME
    if expect_record:
        validate_record(root, helper, lock)
    elif record.exists() or record.is_symlink():
        fail("failure record must be absent")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--record", choices=("absent", "present"), required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return int(error.code)
    try:
        verify(args.root, expect_record=args.record == "present")
    except (VerificationError, OSError, ValueError, TypeError):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
