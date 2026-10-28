#!/usr/bin/env python3
"""Verify the no-record candidate offline without loading the acquisition helper."""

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

CANDIDATE_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r7"
FROZEN_MANIFEST_PATH = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r7.manifest.json"
MAX_FROZEN_MANIFEST_BYTES = 8192
HELPER_NAMESPACE = "feasibility/tf00/f3b1_successor_r4"
R4_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_r4"
R24_NAMESPACE = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024"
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


class VerificationError(RuntimeError):
    """A candidate or envelope failed a closed validation boundary."""


def fail(message: str) -> None:
    raise VerificationError(message)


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


def checked_bytes(path: Path) -> bytes:
    try:
        details = path.lstat()
        data = path.read_bytes()
    except OSError as error:
        raise VerificationError("required path is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        fail("required path is not a regular single-link file")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise VerificationError("required path is not UTF-8") from error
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


def safe_path(root: Path, relative: str, *, directory: bool = False) -> Path:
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
    details = current.lstat()
    if directory and not stat.S_ISDIR(details.st_mode):
        fail("protected path is not a directory")
    if not directory and (not stat.S_ISREG(details.st_mode) or details.st_nlink != 1):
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


def _actual_relative_paths(package: Path) -> tuple[set[str], set[str]]:
    files: set[str] = set()
    directories: set[str] = set()
    try:
        for path in package.rglob("*"):
            relative = path.relative_to(package).as_posix()
            details = path.lstat()
            if stat.S_ISDIR(details.st_mode) and not stat.S_ISLNK(details.st_mode):
                directories.add(relative)
            else:
                files.add(relative)
    except OSError as error:
        raise VerificationError("candidate tree cannot be enumerated") from error
    return files, directories


def _controlled_manifest_bytes(root: Path) -> bytes:
    path = safe_path(root, FROZEN_MANIFEST_PATH)
    if not hasattr(os, "O_NOFOLLOW"):
        fail("manifest no-follow open is unavailable")
    flags = os.O_RDONLY | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    descriptor = -1
    try:
        descriptor = os.open(path, flags)
        details = os.fstat(descriptor)
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
            fail("frozen manifest is not a regular single-link file")
        chunks: list[bytes] = []
        remaining = MAX_FROZEN_MANIFEST_BYTES + 1
        while remaining:
            chunk = os.read(descriptor, remaining)
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
        if len(data) > MAX_FROZEN_MANIFEST_BYTES:
            fail("frozen manifest exceeds the byte limit")
        return data
    except OSError as error:
        raise VerificationError("frozen manifest cannot be read safely") from error
    finally:
        if descriptor >= 0:
            os.close(descriptor)


def parse_frozen_manifest_bytes(data: bytes) -> dict[str, str]:
    if type(data) is not bytes:
        fail("frozen manifest parser requires exact raw bytes")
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
    if type(expected_manifest_sha256) is not str or not SHA256_RE.fullmatch(expected_manifest_sha256):
        fail("expected frozen manifest Digest is required")
    data = _controlled_manifest_bytes(root)
    if "sha256:" + sha256_bytes(data) != expected_manifest_sha256:
        fail("frozen manifest Digest mismatch")
    return parse_frozen_manifest_bytes(data)


def candidate_digests(root: Path, expected_manifest_sha256: str) -> dict[str, str]:
    package = candidate_dir(root)
    manifest = authenticate_frozen_manifest(root, expected_manifest_sha256)
    for relative in STATIC_FILES:
        path = f"{CANDIDATE_NAMESPACE}/{relative}"
        if "sha256:" + sha256_bytes(checked_bytes(package / relative)) != manifest[path]:
            fail("candidate file does not match the frozen manifest")
    return manifest


def validate_candidate_tree(root: Path, *, expect_envelope: bool) -> None:
    package = candidate_dir(root)
    files, directories = _actual_relative_paths(package)
    expected_files = set(STATIC_FILES)
    if expect_envelope:
        expected_files.add(RECORD_FILENAME)
    if files != expected_files or directories != {"tests"}:
        fail("candidate namespace has extra or missing paths")
    if not expect_envelope and (package / RECORD_FILENAME).exists():
        fail("candidate envelope must be absent during review")
    if LEGACY_RECORD_FILENAME in files:
        fail("legacy failure record is outside the candidate allowlist")
    for relative in STATIC_FILES:
        checked_bytes(package / relative)


def upstream_digests(root: Path) -> dict[str, str]:
    paths = {
        "helper_sha256": f"{HELPER_NAMESPACE}/acquire_runtime.py",
        "contract_sha256": f"{HELPER_NAMESPACE}/FAILURE_PHASE_CONTRACT.md",
        "runtime_lock_sha256": f"{HELPER_NAMESPACE}/RUNTIME_LOCK.md",
        "verifier_sha256": f"{HELPER_NAMESPACE}/verify_runtime_unit.py",
        "test_execute_sha256": f"{HELPER_NAMESPACE}/tests/test_acquire_runtime.py",
        "test_verify_sha256": f"{HELPER_NAMESPACE}/tests/test_verify_runtime_unit.py",
    }
    return {key: "sha256:" + sha256_bytes(checked_bytes(safe_path(root, path))) for key, path in paths.items()}


def _r24_expected_paths(r24_module: types.ModuleType) -> set[str]:
    names = set(r24_module.MEMBER_FILENAMES)
    names.update({"ACCEPTANCE_RECORD", "verify_revision.py"})
    return names


def verify_r24(root: Path) -> None:
    package = safe_path(root, R24_NAMESPACE, directory=True)
    verifier_path = safe_path(root, f"{R24_NAMESPACE}/verify_revision.py")
    r24 = load_module(verifier_path, "_tf00_r24_verify", R24_VERIFIER_SHA256)
    files, directories = _actual_relative_paths(package)
    if files != _r24_expected_paths(r24) or directories:
        fail("accepted r24 package tree is not exact")
    args = argparse.Namespace(
        root=str(root), expected_revision_id=BLUEPRINT_REVISION,
        expected_blueprint_digest=BLUEPRINT_DIGEST, require_accepted=True,
        trusted_authority_id=ACCEPTANCE_AUTHORITY, trusted_record_id=ACCEPTANCE_RECORD_ID,
        trusted_record_digest=ACCEPTANCE_RECORD_DIGEST,
    )
    try:
        metadata, adrs, computed_blueprint_digest = r24.verify_candidate(args)
        acceptance = checked_bytes(package / "ACCEPTANCE_RECORD")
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
    path = safe_path(root, "feasibility/tf00/f3/artifacts.lock.json")
    data = checked_bytes(path)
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
        root, checked_bytes(candidate_dir(root) / RECORD_FILENAME), expected_manifest_sha256,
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
    r4_runner = safe_path(root, f"{R4_NAMESPACE}/execute_transfer_diagnostic.py")
    r4_lock = safe_path(root, f"{R4_NAMESPACE}/TRANSFER_DIAGNOSTIC_LOCK.md")
    if sha256_bytes(checked_bytes(r4_runner)) != R4_RUNNER_SHA256 or sha256_bytes(checked_bytes(r4_lock)) != R4_LOCK_SHA256:
        fail("immutable r4 source Digest drifted")


def verify_envelope_bytes(
    root: Path, expected_manifest_sha256: str, data: bytes,
) -> None:
    root = checked_root(root)
    validate_candidate_tree(root, expect_envelope=False)
    candidate_digests(root, expected_manifest_sha256)
    verify_immutable_inputs(root)
    validate_envelope_bytes(root, data, expected_manifest_sha256)


def verify(
    root: Path, *, expected_manifest_sha256: str, expect_envelope: bool = False,
) -> None:
    root = checked_root(root)
    validate_candidate_tree(root, expect_envelope=expect_envelope)
    candidate_digests(root, expected_manifest_sha256)
    verify_immutable_inputs(root)
    marker = candidate_dir(root) / RECORD_FILENAME
    if expect_envelope:
        validate_envelope(root, expected_manifest_sha256)
    elif marker.exists() or marker.is_symlink():
        fail("candidate envelope must be absent")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--envelope", choices=("absent", "present"), required=True)
    parser.add_argument("--expected-manifest-sha256", required=True)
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
