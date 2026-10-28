#!/usr/bin/env python3
"""Verify the no-record candidate offline without loading the acquisition helper."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import types
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

sys.dont_write_bytecode = True

CANDIDATE_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8"
FROZEN_MANIFEST_PATH = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8.manifest.json"
MAX_FROZEN_MANIFEST_BYTES = 8192
MAX_PROTECTED_TEXT_BYTES = 4 * 1024 * 1024
HELPER_NAMESPACE = "feasibility/tf00/f3b1_successor_r4"
R4_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_r4"
R24_NAMESPACE = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024"
R24_STATIC_FILES = (
    "00_ARCHITECTURE_BASELINE.md",
    "01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
    "02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md",
    "03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md",
    "04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md",
    "05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md",
    "06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md",
    "07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md",
    "08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md",
    "DECISIONS.md",
    "README.md",
    "ACCEPTANCE_RECORD",
    "verify_revision.py",
)
R24_VERIFIER_SHA256 = "04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d"
F3A_ARTIFACT_LOCK_SHA256 = "8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
F3B1_HELPER_SHA256 = "727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf"
F3B1_CONTRACT_SHA256 = "5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88"
F3B1_RUNTIME_LOCK_SHA256 = "3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db"
F3B1_VERIFIER_SHA256 = "cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760"
F3B1_TEST_EXECUTE_SHA256 = "e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7"
F3B1_TEST_VERIFY_SHA256 = "ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233"
R4_RUNNER_SHA256 = "df5a7ea671e14de692ea16483b5db29d27bd9d9d9970a36f273c6e4d84eba7fa"
R4_LOCK_SHA256 = "597f267b143479309b43d2c6d5a1cd454e4912cef8d84613998015e26f4fc7a5"
BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
ACCEPTANCE_AUTHORITY = "veronica-repository-owner"
ACCEPTANCE_RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
ACCEPTANCE_RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"
RECORD_KIND = "tf00-f3b2-transfer-no-record-terminal-reason-v1"
RECORD_DIGEST_BASIS = "canonical-json-with-record_sha256-omitted"
RECORD_FILENAME = "NO_RECORD_TERMINAL_REASON.json"
LEGACY_RECORD_FILENAME = "TRANSFER_FAILURE_RECORD.json"
STATIC_FILES = (
    "README.md",
    "TERMINAL_REASON_CONTRACT.md",
    "NO_RECORD_DIAGNOSTIC_LOCK.md",
    "execute_no_record_diagnostic.py",
    "verify_no_record_diagnostic_unit.py",
    "tests/test_execute_no_record_diagnostic.py",
    "tests/test_verify_no_record_diagnostic_unit.py",
)
TERMINAL_REGIONS = (
    "cli-argument", "signal-setup", "preflight", "acquisition-before-record",
    "cleanup-or-signal-restoration", "post-cleanup-proof",
    "record-construction-publication-rollback", "unexpected-main-result", "unknown",
)
PAIR_BY_REGION = {
    "cli-argument": "argument-error", "signal-setup": "signal-setup-error",
    "preflight": "preflight-error", "acquisition-before-record": "acquisition-unrecordable",
    "cleanup-or-signal-restoration": "cleanup-error", "post-cleanup-proof": "proof-error",
    "record-construction-publication-rollback": "publication-or-rollback-error",
    "unexpected-main-result": "unexpected-result", "unknown": "unknown",
}
SHA256_RE = re.compile(r"\Asha256:[0-9a-f]{64}\Z")
_AUTHORITY: Any | None = None


class VerificationError(RuntimeError):
    """A candidate or envelope failed a closed validation boundary."""


def fail(message: str) -> None:
    raise VerificationError(message)


def _bound_authority() -> Any:
    if _AUTHORITY is None:
        fail("externally bootstrapped authority context is required")
    return _AUTHORITY


def bind_authority(authority: Any) -> None:
    global _AUTHORITY
    if _AUTHORITY is not None:
        fail("authority context is already bound")
    required = {
        "root_path",
        "manifest_bytes",
        "expected_manifest_sha256",
        "manifest_bindings",
        "candidate_bytes",
        "inventory",
        "upstream_inventories",
        "read_protected",
    }
    if any(not hasattr(authority, name) for name in required):
        fail("authority context is incomplete")
    if type(authority.manifest_bytes) is not bytes:
        fail("authority manifest must retain exact bytes")
    if "sha256:" + sha256_bytes(authority.manifest_bytes) != authority.expected_manifest_sha256:
        fail("authority manifest Digest mismatch")
    parsed = parse_frozen_manifest_bytes(authority.manifest_bytes)
    if parsed != dict(authority.manifest_bindings):
        fail("bootstrap and verifier manifest parsers disagree")
    expected_paths = tuple(f"{CANDIDATE_NAMESPACE}/{relative}" for relative in STATIC_FILES)
    if tuple(authority.inventory) != expected_paths:
        fail("authority candidate inventory mismatch")
    if set(authority.candidate_bytes) != set(expected_paths):
        fail("authority candidate byte map mismatch")
    for path in expected_paths:
        data = authority.candidate_bytes[path]
        if type(data) is not bytes or "sha256:" + sha256_bytes(data) != parsed[path]:
            fail("authority candidate bytes mismatch")
    if not callable(authority.read_protected):
        fail("authority protected reader is unavailable")
    _AUTHORITY = authority


def upstream_inventory_specs() -> tuple[tuple[str, tuple[str, ...]], ...]:
    return ((R24_NAMESPACE, R24_STATIC_FILES),)


def _validate_invocation(root: Path, expected_manifest_sha256: str) -> Any:
    authority = _bound_authority()
    absolute = Path(os.path.abspath(os.fspath(root)))
    if absolute != authority.root_path:
        fail("invocation root differs from the pinned authority root")
    if expected_manifest_sha256 != authority.expected_manifest_sha256:
        fail("invocation manifest Digest differs from external authority")
    return authority


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json_bytes(document: Mapping[str, Any], *, omit_record_digest: bool = False) -> bytes:
    value = dict(document)
    if omit_record_digest:
        value.pop("record_sha256", None)
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def strict_json_loads(data: bytes) -> Any:
    def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise VerificationError("duplicate JSON field")
            result[key] = value
        return result

    return json.loads(data.decode("utf-8"), object_pairs_hook=reject_duplicates)


def load_module_bytes(data: bytes, relative: str, name: str, expected_sha256: str) -> types.ModuleType:
    if type(data) is not bytes or sha256_bytes(data) != expected_sha256:
        fail("immutable source Digest mismatch")
    module = types.ModuleType(name)
    module.__file__ = relative
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(data, relative, "exec", dont_inherit=True)
        exec(code, module.__dict__)
    except Exception as error:
        raise VerificationError("immutable source module could not be loaded") from error
    finally:
        sys.modules.pop(name, None)
    return module


def _controlled_manifest_bytes(_root: Path | None = None) -> bytes:
    return _bound_authority().manifest_bytes


def parse_frozen_manifest_bytes(data: bytes) -> dict[str, str]:
    if type(data) is not bytes:
        fail("frozen manifest parser requires exact raw bytes")
    if len(data) > MAX_FROZEN_MANIFEST_BYTES:
        fail("frozen manifest parser rejected oversized bytes")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise VerificationError("frozen manifest is not UTF-8") from error
    if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
        fail("frozen manifest violates the UTF-8/LF boundary")
    try:
        document = strict_json_loads(data)
    except (TypeError, ValueError, VerificationError) as error:
        raise VerificationError("frozen manifest is not strict JSON") from error
    if not isinstance(document, dict) or set(document) != {
        "candidate_namespace", "files", "schema_version",
    }:
        fail("frozen manifest top-level fields mismatch")
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        fail("frozen manifest schema version mismatch")
    if document["candidate_namespace"] != CANDIDATE_NAMESPACE:
        fail("frozen manifest candidate namespace mismatch")
    entries = document["files"]
    if not isinstance(entries, list) or len(entries) != len(STATIC_FILES):
        fail("frozen manifest entry count mismatch")
    expected_paths = tuple(f"{CANDIDATE_NAMESPACE}/{relative}" for relative in STATIC_FILES)
    result: dict[str, str] = {}
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or set(entry) != {"path", "sha256"}:
            fail("frozen manifest entry fields mismatch")
        path = entry["path"]
        digest_value = entry["sha256"]
        if type(path) is not str or path != expected_paths[index]:
            fail("frozen manifest path order or identity mismatch")
        if PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts:
            fail("frozen manifest path is not normalized")
        if type(digest_value) is not str or not SHA256_RE.fullmatch(digest_value):
            fail("frozen manifest Digest is malformed")
        if path in result:
            fail("frozen manifest path is duplicated")
        result[path] = digest_value
    if data != canonical_json_bytes(document):
        fail("frozen manifest is not canonical JSON")
    return result


def authenticate_frozen_manifest(root: Path, expected_manifest_sha256: str) -> dict[str, str]:
    authority = _validate_invocation(root, expected_manifest_sha256)
    parsed = parse_frozen_manifest_bytes(authority.manifest_bytes)
    if parsed != dict(authority.manifest_bindings):
        fail("authenticated manifest bindings changed")
    return parsed


def candidate_digests(root: Path, expected_manifest_sha256: str) -> dict[str, str]:
    authority = _validate_invocation(root, expected_manifest_sha256)
    manifest = authenticate_frozen_manifest(root, expected_manifest_sha256)
    for path, expected in manifest.items():
        data = authority.candidate_bytes[path]
        if "sha256:" + sha256_bytes(data) != expected:
            fail("pinned candidate bytes do not match the authenticated manifest")
    return manifest


def validate_candidate_tree(root: Path, expected_manifest_sha256: str) -> None:
    authority = _validate_invocation(root, expected_manifest_sha256)
    expected = tuple(f"{CANDIDATE_NAMESPACE}/{relative}" for relative in STATIC_FILES)
    if tuple(authority.inventory) != expected:
        fail("authenticated candidate namespace inventory is not exact")
    if any(path.endswith((RECORD_FILENAME, LEGACY_RECORD_FILENAME)) for path in authority.inventory):
        fail("candidate inventory contains a generated or legacy record")
    candidate_digests(root, expected_manifest_sha256)


def protected_checked_bytes(relative: str, *, byte_limit: int = MAX_PROTECTED_TEXT_BYTES) -> bytes:
    authority = _bound_authority()
    try:
        data = authority.read_protected(relative, byte_limit)
    except Exception as error:
        raise VerificationError("protected authority input is unavailable") from error
    if type(data) is not bytes or not data:
        fail("protected authority input is empty or not exact bytes")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise VerificationError("protected authority input is not UTF-8") from error
    if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
        fail("protected authority input violates the UTF-8/LF boundary")
    return data


def upstream_digests(root: Path) -> dict[str, str]:
    authority = _bound_authority()
    if Path(os.path.abspath(os.fspath(root))) != authority.root_path:
        fail("upstream root differs from pinned authority root")
    paths = {
        "helper_sha256": f"{HELPER_NAMESPACE}/acquire_runtime.py",
        "contract_sha256": f"{HELPER_NAMESPACE}/FAILURE_PHASE_CONTRACT.md",
        "runtime_lock_sha256": f"{HELPER_NAMESPACE}/RUNTIME_LOCK.md",
        "verifier_sha256": f"{HELPER_NAMESPACE}/verify_runtime_unit.py",
        "test_execute_sha256": f"{HELPER_NAMESPACE}/tests/test_acquire_runtime.py",
        "test_verify_sha256": f"{HELPER_NAMESPACE}/tests/test_verify_runtime_unit.py",
    }
    return {key: "sha256:" + sha256_bytes(protected_checked_bytes(path)) for key, path in paths.items()}


def _r24_expected_paths(r24_module: types.ModuleType) -> set[str]:
    names = set(r24_module.MEMBER_FILENAMES)
    names.update({"ACCEPTANCE_RECORD", "verify_revision.py"})
    return names


def verify_r24(root: Path) -> None:
    authority = _bound_authority()
    if Path(os.path.abspath(os.fspath(root))) != authority.root_path:
        fail("r24 root differs from pinned authority root")
    expected_inventory = tuple(f"{R24_NAMESPACE}/{name}" for name in R24_STATIC_FILES)
    if tuple(authority.upstream_inventories.get(R24_NAMESPACE, ())) != expected_inventory:
        fail("accepted r24 package inventory is not exact")
    verifier_relative = f"{R24_NAMESPACE}/verify_revision.py"
    verifier_bytes = protected_checked_bytes(verifier_relative)
    r24 = load_module_bytes(
        verifier_bytes, verifier_relative, "_tf00_r24_verify", R24_VERIFIER_SHA256,
    )
    try:
        readme_relative = f"{R24_NAMESPACE}/README.md"
        readme = protected_checked_bytes(readme_relative)
        if r24.LIFECYCLE_FIELD_RE.search(r24.governance_shadow(readme.decode("utf-8"))):
            fail("r24 README contains a forbidden lifecycle field")
        metadata = r24.parse_metadata(readme)
        members: list[tuple[str, bytes]] = []
        decisions: bytes | None = None
        for member in metadata.members:
            data = protected_checked_bytes(member)
            if r24.LIFECYCLE_FIELD_RE.search(r24.governance_shadow(data.decode("utf-8"))):
                fail("r24 member contains a forbidden lifecycle field")
            if member == readme_relative:
                data = r24.canonical_readme(data, metadata)
            if member.endswith("/DECISIONS.md"):
                decisions = protected_checked_bytes(member)
            members.append((member, data))
        if decisions is None:
            fail("r24 decisions member is missing")
        adrs = r24.parse_adrs(decisions)
        computed_blueprint_digest = r24.digest_blueprint(tuple(members))
        acceptance = protected_checked_bytes(f"{R24_NAMESPACE}/ACCEPTANCE_RECORD")
        authority, record_id, computed_record_digest = r24.parse_record(
            acceptance, metadata.revision_id, computed_blueprint_digest, adrs,
        )
    except Exception as error:
        raise VerificationError("authoritative r24 accepted-consumption failed") from error
    if (
        metadata.revision_id != BLUEPRINT_REVISION
        or computed_blueprint_digest != BLUEPRINT_DIGEST
        or authority != ACCEPTANCE_AUTHORITY
        or record_id != ACCEPTANCE_RECORD_ID
        or computed_record_digest != ACCEPTANCE_RECORD_DIGEST
    ):
        fail("authoritative r24 tuple mismatch")


def verify_artifact_lock(root: Path) -> None:
    authority = _bound_authority()
    if Path(os.path.abspath(os.fspath(root))) != authority.root_path:
        fail("artifact-lock root differs from pinned authority root")
    data = protected_checked_bytes("feasibility/tf00/f3/artifacts.lock.json")
    if sha256_bytes(data) != F3A_ARTIFACT_LOCK_SHA256:
        fail("F3A artifact lock Digest mismatch")
    try:
        document = strict_json_loads(data)
    except (TypeError, ValueError, VerificationError) as error:
        raise VerificationError("F3A artifact lock is not JSON") from error
    artifacts = document.get("artifacts") if isinstance(document, dict) else None
    expected_ids = (
        "temporal-cli-1.8.2-darwin-arm64", "cpython-3.14.7-20260814-darwin-arm64",
        "temporalio-1.31.0-cp310-abi3-darwin-arm64", "nexus-rpc-1.4.0-py3-none-any",
        "protobuf-7.36.0-py3-none-any", "types-protobuf-7.35.1.20260825-py3-none-any",
        "typing-extensions-4.16.0-py3-none-any",
    )
    if not isinstance(artifacts, list) or tuple(item.get("id") for item in artifacts) != expected_ids:
        fail("locked artifact order mismatch")
    if sum(item.get("size", 0) for item in artifacts) != 80_194_803:
        fail("locked artifact total size mismatch")


def _expected_bindings(root: Path, expected_manifest_sha256: str) -> dict[str, Any]:
    return {
        "r24": {
            "revision": BLUEPRINT_REVISION, "blueprint_digest": BLUEPRINT_DIGEST,
            "authority": ACCEPTANCE_AUTHORITY, "record_id": ACCEPTANCE_RECORD_ID,
            "record_digest": ACCEPTANCE_RECORD_DIGEST,
            "verifier_path": f"{R24_NAMESPACE}/verify_revision.py",
            "verifier_sha256": "sha256:" + R24_VERIFIER_SHA256,
        },
        "f3a": {
            "artifact_lock_path": "feasibility/tf00/f3/artifacts.lock.json",
            "artifact_lock_sha256": "sha256:" + F3A_ARTIFACT_LOCK_SHA256,
        },
        "f3b1": {
            "namespace": HELPER_NAMESPACE, "contract_id": "tf00-f3b1-successor-failure-phase-v4",
            "helper_sha256": "sha256:" + F3B1_HELPER_SHA256,
            "contract_sha256": "sha256:" + F3B1_CONTRACT_SHA256,
            "runtime_lock_sha256": "sha256:" + F3B1_RUNTIME_LOCK_SHA256,
            "verifier_sha256": "sha256:" + F3B1_VERIFIER_SHA256,
            "test_execute_sha256": "sha256:" + F3B1_TEST_EXECUTE_SHA256,
            "test_verify_sha256": "sha256:" + F3B1_TEST_VERIFY_SHA256,
        },
        "r4": {
            "runner_path": "feasibility/tf00/f3b2_transfer_diagnostic_r4/execute_transfer_diagnostic.py",
            "runner_sha256": "sha256:" + R4_RUNNER_SHA256,
            "lock_path": "feasibility/tf00/f3b2_transfer_diagnostic_r4/TRANSFER_DIAGNOSTIC_LOCK.md",
            "lock_sha256": "sha256:" + R4_LOCK_SHA256,
            "outer_deadline_seconds": 1560,
        },
        "candidate": {"file_sha256": candidate_digests(root, expected_manifest_sha256)},
    }


def validate_envelope_bytes(root: Path, data: bytes, expected_manifest_sha256: str) -> None:
    if type(data) is not bytes:
        fail("candidate envelope verifier requires exact raw bytes")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise VerificationError("candidate envelope is not UTF-8") from error
    if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
        fail("candidate envelope violates UTF-8/LF boundary")
    try:
        document = strict_json_loads(data)
    except (TypeError, ValueError, VerificationError) as error:
        raise VerificationError("candidate envelope is not JSON") from error
    expected_keys = {
        "record_kind", "schema_version", "record_digest_basis", "bindings", "terminal",
        "cleanup_complete", "observation_status", "record_sha256",
    }
    if not isinstance(document, dict) or set(document) != expected_keys:
        fail("envelope top-level fields mismatch")
    if (
        document["record_kind"] != RECORD_KIND or type(document["schema_version"]) is not int
        or document["schema_version"] != 1 or document["record_digest_basis"] != RECORD_DIGEST_BASIS
        or document["cleanup_complete"] is not True or document["observation_status"] != "absent"
    ):
        fail("envelope identity or status mismatch")
    if not isinstance(document["record_sha256"], str) or not SHA256_RE.fullmatch(document["record_sha256"]):
        fail("envelope self-Digest format mismatch")
    if document["record_sha256"] != "sha256:" + sha256_bytes(canonical_json_bytes(document, omit_record_digest=True)):
        fail("envelope self-Digest mismatch")
    if data != canonical_json_bytes(document):
        fail("envelope is not canonical JSON")
    terminal = document["terminal"]
    if not isinstance(terminal, dict) or set(terminal) != {"region", "code", "visibility"}:
        fail("terminal fields mismatch")
    if terminal["region"] not in TERMINAL_REGIONS or terminal["code"] != PAIR_BY_REGION[terminal["region"]] or terminal["visibility"] != "candidate-private":
        fail("terminal value mismatch")
    if document["bindings"] != _expected_bindings(root, expected_manifest_sha256):
        fail("envelope binding mismatch")


def validate_envelope(root: Path, expected_manifest_sha256: str) -> None:
    validate_envelope_bytes(
        root,
        protected_checked_bytes(f"{CANDIDATE_NAMESPACE}/{RECORD_FILENAME}"),
        expected_manifest_sha256,
    )


def verify_immutable_inputs(root: Path) -> None:
    verify_r24(root)
    expected_upstream = {
        "helper_sha256": "sha256:" + F3B1_HELPER_SHA256,
        "contract_sha256": "sha256:" + F3B1_CONTRACT_SHA256,
        "runtime_lock_sha256": "sha256:" + F3B1_RUNTIME_LOCK_SHA256,
        "verifier_sha256": "sha256:" + F3B1_VERIFIER_SHA256,
        "test_execute_sha256": "sha256:" + F3B1_TEST_EXECUTE_SHA256,
        "test_verify_sha256": "sha256:" + F3B1_TEST_VERIFY_SHA256,
    }
    if upstream_digests(root) != expected_upstream:
        fail("immutable F3B1 source Digest drifted")
    verify_artifact_lock(root)
    r4_runner = protected_checked_bytes(f"{R4_NAMESPACE}/execute_transfer_diagnostic.py")
    r4_lock = protected_checked_bytes(f"{R4_NAMESPACE}/TRANSFER_DIAGNOSTIC_LOCK.md")
    if sha256_bytes(r4_runner) != R4_RUNNER_SHA256 or sha256_bytes(r4_lock) != R4_LOCK_SHA256:
        fail("immutable r4 source Digest drifted")


def verify_envelope_bytes(
    root: Path, expected_manifest_sha256: str, data: bytes,
) -> None:
    _validate_invocation(root, expected_manifest_sha256)
    validate_candidate_tree(root, expected_manifest_sha256)
    candidate_digests(root, expected_manifest_sha256)
    verify_immutable_inputs(root)
    validate_envelope_bytes(root, data, expected_manifest_sha256)


def verify(
    root: Path, *, expected_manifest_sha256: str, expect_envelope: bool = False,
) -> None:
    _validate_invocation(root, expected_manifest_sha256)
    validate_candidate_tree(root, expected_manifest_sha256)
    candidate_digests(root, expected_manifest_sha256)
    verify_immutable_inputs(root)
    if expect_envelope:
        validate_envelope(root, expected_manifest_sha256)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--envelope", choices=("absent", "present"), required=True)
    parser.add_argument("--expected-manifest-sha256", required=True)
    if _AUTHORITY is None:
        return 1
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return int(error.code)
    try:
        verify(
            args.root,
            expected_manifest_sha256=args.expected_manifest_sha256,
            expect_envelope=args.envelope == "present",
        )
    except (VerificationError, OSError, ValueError, TypeError):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
