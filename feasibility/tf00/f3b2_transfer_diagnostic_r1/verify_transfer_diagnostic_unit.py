#!/usr/bin/env python3
"""Side-effect-free verifier for the transfer diagnostic candidate."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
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
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class VerificationError(RuntimeError):
    pass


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
        raise VerificationError("required candidate path is missing") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        fail("candidate path must be a regular single-link file")
    data = path.read_bytes()
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise VerificationError("candidate path is not UTF-8") from error
    if b"\x00" in data or b"\r" in data or not data.endswith(b"\n"):
        fail("candidate path encoding is not canonical LF")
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
        raise VerificationError("module could not be loaded") from error
    finally:
        sys.modules.pop(name, None)
    return module


def candidate_dir(root: Path) -> Path:
    return root / CANDIDATE_NAMESPACE


def candidate_digests(root: Path) -> dict[str, str]:
    package = candidate_dir(root)
    return {relative: sha256_bytes(checked_bytes(package / relative)) for relative in STATIC_FILES}


def upstream_digests(root: Path) -> dict[str, str]:
    base = root / HELPER_NAMESPACE
    files = {
        "helper_sha256": base / "acquire_runtime.py",
        "contract_sha256": base / "FAILURE_PHASE_CONTRACT.md",
        "runtime_lock_sha256": base / "RUNTIME_LOCK.md",
        "verifier_sha256": base / "verify_runtime_unit.py",
        "test_acquire_sha256": base / "tests/test_acquire_runtime.py",
        "test_verify_sha256": base / "tests/test_verify_runtime_unit.py",
    }
    return {key: sha256_bytes(checked_bytes(path)) for key, path in files.items()}


def validate_phase_events(helper: types.ModuleType, events: Any) -> list[dict[str, Any]]:
    if not isinstance(events, list) or not events:
        fail("record events must be a non-empty list")
    normalized: list[dict[str, Any]] = []
    for event in events:
        if not isinstance(event, dict) or set(event) != {"scope", "item_ordinal", "hop_ordinal", "phase"}:
            fail("record event fields mismatch")
        normalized.append(dict(event))
    trace = helper.PhaseTrace()
    trace.events = normalized
    if not trace.valid():
        fail("record event graph is not a legal helper prefix")
    return normalized


def validate_record(root: Path, helper: types.ModuleType) -> None:
    path = candidate_dir(root) / RECORD_FILENAME
    data = checked_bytes(path)
    try:
        record = json.loads(data.decode("utf-8"))
    except (TypeError, ValueError) as error:
        raise VerificationError("failure record is not JSON") from error
    if not isinstance(record, dict):
        fail("failure record must be an object")
    expected_keys = {
        "record_kind",
        "schema_version",
        "record_digest_basis",
        "bindings",
        "artifact",
        "events",
        "failure",
        "cleanup_complete",
        "observation_status",
        "record_sha256",
    }
    if set(record) != expected_keys:
        fail("failure record top-level fields mismatch")
    if record["record_kind"] != RECORD_KIND or record["schema_version"] != 1:
        fail("failure record identity mismatch")
    if record["record_digest_basis"] != "canonical-json-with-record_sha256-omitted":
        fail("failure record Digest basis mismatch")
    if record["cleanup_complete"] is not True or record["observation_status"] != "absent":
        fail("failure record cleanup or observation status mismatch")
    expected_digest = sha256_bytes(canonical_json_bytes(record, omit_record_digest=True))
    if record["record_sha256"] != expected_digest:
        fail("failure record self-Digest mismatch")
    if data != canonical_json_bytes(record):
        fail("failure record bytes are not canonical")

    bindings = record["bindings"]
    if not isinstance(bindings, dict) or set(bindings) != {"r24", "f3a_artifact_lock_sha256", "f3b1", "candidate"}:
        fail("failure record binding fields mismatch")
    if bindings["f3a_artifact_lock_sha256"] != "sha256:" + F3A_ARTIFACT_LOCK_SHA256:
        fail("F3A artifact lock binding mismatch")
    r24 = bindings["r24"]
    if r24 != {
        "revision": BLUEPRINT_REVISION,
        "blueprint_digest": BLUEPRINT_DIGEST,
        "acceptance_authority": ACCEPTANCE_AUTHORITY,
        "acceptance_record_id": ACCEPTANCE_RECORD_ID,
        "acceptance_record_digest": ACCEPTANCE_RECORD_DIGEST,
    }:
        fail("r24 binding mismatch")
    f3b1 = bindings["f3b1"]
    expected_f3b1 = {
        "namespace": HELPER_NAMESPACE,
        "helper_sha256": "sha256:" + F3B1_HELPER_SHA256,
        "contract_sha256": "sha256:" + F3B1_CONTRACT_SHA256,
        "runtime_lock_sha256": "sha256:" + F3B1_RUNTIME_LOCK_SHA256,
        "verifier_sha256": "sha256:" + F3B1_VERIFIER_SHA256,
        "test_acquire_sha256": "sha256:" + F3B1_TEST_ACQUIRE_SHA256,
        "test_verify_sha256": "sha256:" + F3B1_TEST_VERIFY_SHA256,
    }
    if f3b1 != expected_f3b1:
        fail("F3B1 binding mismatch")
    candidate = bindings["candidate"]
    if not isinstance(candidate, dict) or candidate.get("namespace") != CANDIDATE_NAMESPACE or candidate.get("contract_id") != CONTRACT_ID:
        fail("candidate binding identity mismatch")
    digests = candidate.get("file_sha256")
    expected_digests = {key: "sha256:" + value for key, value in sorted(candidate_digests(root).items())}
    if digests != expected_digests:
        fail("candidate file Digest binding mismatch")

    artifact = record["artifact"]
    if not isinstance(artifact, dict) or set(artifact) != {"id", "initial_host"}:
        fail("record artifact fields mismatch")
    if not isinstance(artifact["id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", artifact["id"]):
        fail("record artifact ID is malformed")
    if artifact["initial_host"] not in {"github.com", "files.pythonhosted.org"}:
        fail("record initial host is not locked")
    lock = helper.load_artifact_lock(root)
    locked_hosts = {item["id"]: helper.validate_initial_url(item).hostname for item in lock["artifacts"]}
    if artifact["id"] not in locked_hosts or locked_hosts[artifact["id"]] != artifact["initial_host"]:
        fail("record artifact is not from the locked artifact set")
    validate_phase_events(helper, record["events"])
    failure = record["failure"]
    if not isinstance(failure, dict) or set(failure) != {"phase", "code"}:
        fail("record failure fields mismatch")
    if failure["phase"] not in PHASES or failure["code"] not in FAILURE_CODES:
        fail("record failure value is outside the contract")
    if failure["phase"] != record["events"][-1]["phase"]:
        fail("record failure phase does not match the final trace event")


def verify(root: Path, *, expect_record: bool = False) -> None:
    root = Path(os.path.abspath(os.fspath(root))).resolve(strict=True)
    package = candidate_dir(root)
    try:
        details = package.lstat()
    except OSError as error:
        raise VerificationError("candidate namespace is missing") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("candidate namespace is not a directory")
    actual = set()
    for path in package.rglob("*"):
        if path.is_file() or path.is_symlink():
            actual.add(path.relative_to(package).as_posix())
    expected = set(STATIC_FILES)
    if expect_record:
        expected.add(RECORD_FILENAME)
    if actual != expected:
        fail("candidate namespace has extra or missing paths")
    digests = candidate_digests(root)
    if any(not SHA256_RE.fullmatch(value) for value in digests.values()):
        fail("candidate Digest malformed")
    helper = load_module(root / HELPER_NAMESPACE / "acquire_runtime.py", "_tf00_helper", F3B1_HELPER_SHA256)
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
    lock_data = checked_bytes(root / "feasibility/tf00/f3/artifacts.lock.json")
    if sha256_bytes(lock_data) != F3A_ARTIFACT_LOCK_SHA256:
        fail("F3A artifact lock Digest mismatch")
    record = package / RECORD_FILENAME
    if expect_record:
        validate_record(root, helper)
    elif record.exists() or record.is_symlink():
        fail("failure record must be absent during candidate review")
