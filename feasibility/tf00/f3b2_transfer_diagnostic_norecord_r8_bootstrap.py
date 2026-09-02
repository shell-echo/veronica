#!/usr/bin/env python3
"""Authenticate and load the r8 no-record candidate from pinned repository bytes."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
import types
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Callable, Mapping, MutableSequence

sys.dont_write_bytecode = True

CANDIDATE_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8"
FROZEN_MANIFEST_PATH = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8.manifest.json"
BOOTSTRAP_PATH = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r8_bootstrap.py"
STATIC_FILES = (
    "README.md",
    "TERMINAL_REASON_CONTRACT.md",
    "NO_RECORD_DIAGNOSTIC_LOCK.md",
    "execute_no_record_diagnostic.py",
    "verify_no_record_diagnostic_unit.py",
    "tests/test_execute_no_record_diagnostic.py",
    "tests/test_verify_no_record_diagnostic_unit.py",
)
STATIC_PATHS = tuple(f"{CANDIDATE_NAMESPACE}/{relative}" for relative in STATIC_FILES)
MAX_MANIFEST_BYTES = 8192
MAX_SOURCE_BYTES = 256 * 1024
MAX_PROTECTED_BYTES = 4 * 1024 * 1024
SHA256_RE = re.compile(r"\Asha256:[0-9a-f]{64}\Z")


class BootstrapError(RuntimeError):
    """The externally authenticated bootstrap could not bind exact candidate bytes."""


def fail(message: str) -> None:
    raise BootstrapError(message)


def sha256_digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def canonical_json_bytes(document: Mapping[str, Any]) -> bytes:
    return (json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def strict_json_loads(data: bytes) -> Any:
    def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                fail("bootstrap manifest parser rejected a duplicate JSON field")
            result[key] = value
        return result

    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=reject_duplicates)
    except (UnicodeDecodeError, ValueError, TypeError) as error:
        raise BootstrapError("bootstrap manifest parser rejected invalid JSON") from error


def _relative_parts(relative: str) -> tuple[str, ...]:
    if type(relative) is not str or not relative or relative.startswith("/"):
        fail("protected path is not repository-relative")
    if "\\" in relative or "\x00" in relative or "//" in relative:
        fail("protected path is not normalized")
    parts = tuple(relative.split("/"))
    if any(part in {"", ".", ".."} for part in parts) or "/".join(parts) != relative:
        fail("protected path is not normalized")
    return parts


def _directory_flags() -> int:
    required = ("O_DIRECTORY", "O_NOFOLLOW")
    if any(not hasattr(os, name) for name in required):
        fail("descriptor-relative no-follow directory open is unavailable")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return flags


def _file_flags() -> int:
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_NONBLOCK"):
        fail("nonblocking no-follow file open is unavailable")
    flags = os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    return flags


def _audit(
    events: MutableSequence[tuple[str, str, int]] | None,
    action: str,
    label: str,
    descriptor: int,
) -> None:
    if events is not None:
        events.append((action, label, descriptor))


def _open_relative_directory(
    root_fd: int,
    relative: str,
    events: MutableSequence[tuple[str, str, int]] | None = None,
) -> int:
    parts = _relative_parts(relative)
    current = root_fd
    current_owned = False
    try:
        for index, part in enumerate(parts):
            label = "/".join(parts[: index + 1])
            descriptor = os.open(part, _directory_flags(), dir_fd=current)
            _audit(events, "open-dir", label, descriptor)
            if current_owned:
                _audit(events, "close-dir", "/".join(parts[:index]), current)
                os.close(current)
            current = descriptor
            current_owned = True
        return current
    except (OSError, ValueError) as error:
        if current_owned:
            _audit(events, "close-dir", relative, current)
            os.close(current)
        raise BootstrapError("protected directory cannot be opened safely") from error


def read_protected_file(
    root_fd: int,
    relative: str,
    byte_limit: int,
    events: MutableSequence[tuple[str, str, int]] | None = None,
) -> bytes:
    if type(root_fd) is not int or root_fd < 0:
        fail("pinned repository descriptor is required")
    if type(byte_limit) is not int or not 0 < byte_limit <= MAX_PROTECTED_BYTES:
        fail("protected read byte limit is invalid")
    parts = _relative_parts(relative)
    current = root_fd
    owned_directories: list[tuple[int, str]] = []
    descriptor = -1
    try:
        for index, part in enumerate(parts[:-1]):
            label = "/".join(parts[: index + 1])
            opened = os.open(part, _directory_flags(), dir_fd=current)
            _audit(events, "open-dir", label, opened)
            owned_directories.append((opened, label))
            current = opened
        descriptor = os.open(parts[-1], _file_flags(), dir_fd=current)
        _audit(events, "open-file", relative, descriptor)
        details = os.fstat(descriptor)
        if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
            fail("protected path is not a regular single-link file")
        if details.st_size > byte_limit:
            fail("protected file exceeds its byte limit")
        chunks: list[bytes] = []
        remaining = byte_limit + 1
        while remaining:
            chunk = os.read(descriptor, min(remaining, 65536))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        data = b"".join(chunks)
        if len(data) > byte_limit:
            fail("protected file exceeds its byte limit")
        return data
    except (OSError, ValueError) as error:
        raise BootstrapError("protected file cannot be read safely") from error
    finally:
        if descriptor >= 0:
            _audit(events, "close-file", relative, descriptor)
            os.close(descriptor)
        for opened, label in reversed(owned_directories):
            _audit(events, "close-dir", label, opened)
            os.close(opened)


def _scan_directory(
    descriptor: int,
    label: str,
    maximum: int,
) -> dict[str, os.stat_result]:
    entries: dict[str, os.stat_result] = {}
    try:
        with os.scandir(descriptor) as iterator:
            for entry in iterator:
                if len(entries) >= maximum:
                    fail(f"{label} inventory exceeds its entry bound")
                name = entry.name
                if type(name) is not str or not name or name in {".", ".."} or "/" in name:
                    fail(f"{label} inventory contains a non-normalized name")
                if entry.is_symlink():
                    fail(f"{label} inventory contains a symlink")
                details = entry.stat(follow_symlinks=False)
                entries[name] = details
    except OSError as error:
        raise BootstrapError(f"{label} inventory cannot be enumerated") from error
    return entries


def inventory_candidate(
    root_fd: int,
    events: MutableSequence[tuple[str, str, int]] | None = None,
) -> tuple[str, ...]:
    candidate_fd = _open_relative_directory(root_fd, CANDIDATE_NAMESPACE, events)
    try:
        root_entries = _scan_directory(candidate_fd, "candidate root", 6)
        expected_root = {
            "README.md",
            "TERMINAL_REASON_CONTRACT.md",
            "NO_RECORD_DIAGNOSTIC_LOCK.md",
            "execute_no_record_diagnostic.py",
            "verify_no_record_diagnostic_unit.py",
            "tests",
        }
        if set(root_entries) != expected_root:
            fail("candidate root inventory is not exact")
        for name in expected_root - {"tests"}:
            details = root_entries[name]
            if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
                fail("candidate root inventory contains a non-regular file")
        if not stat.S_ISDIR(root_entries["tests"].st_mode):
            fail("candidate tests inventory path is not a directory")
        tests_fd = os.open("tests", _directory_flags(), dir_fd=candidate_fd)
        _audit(events, "open-dir", f"{CANDIDATE_NAMESPACE}/tests", tests_fd)
        try:
            test_entries = _scan_directory(tests_fd, "candidate tests", 2)
            expected_tests = {
                "test_execute_no_record_diagnostic.py",
                "test_verify_no_record_diagnostic_unit.py",
            }
            if set(test_entries) != expected_tests:
                fail("candidate tests inventory is not exact")
            for details in test_entries.values():
                if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
                    fail("candidate tests inventory contains a non-regular file")
        finally:
            _audit(events, "close-dir", f"{CANDIDATE_NAMESPACE}/tests", tests_fd)
            os.close(tests_fd)
    finally:
        _audit(events, "close-dir", CANDIDATE_NAMESPACE, candidate_fd)
        os.close(candidate_fd)
    return STATIC_PATHS


def inventory_flat_directory(
    root_fd: int,
    relative: str,
    expected_names: tuple[str, ...],
    events: MutableSequence[tuple[str, str, int]] | None = None,
) -> tuple[str, ...]:
    if (
        type(expected_names) is not tuple
        or not expected_names
        or len(expected_names) > 64
        or len(set(expected_names)) != len(expected_names)
    ):
        fail("upstream inventory specification is invalid")
    for name in expected_names:
        if type(name) is not str or len(_relative_parts(name)) != 1:
            fail("upstream inventory name is not one normalized component")
    descriptor = _open_relative_directory(root_fd, relative, events)
    try:
        entries = _scan_directory(descriptor, f"{relative} upstream", len(expected_names))
        if set(entries) != set(expected_names):
            fail(f"{relative} upstream inventory is not exact")
        for details in entries.values():
            if not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
                fail(f"{relative} upstream inventory contains a non-regular file")
    finally:
        _audit(events, "close-dir", relative, descriptor)
        os.close(descriptor)
    return tuple(f"{relative}/{name}" for name in expected_names)


def parse_frozen_manifest_bytes(data: bytes) -> dict[str, str]:
    if type(data) is not bytes:
        fail("bootstrap manifest parser requires exact bytes")
    if len(data) > MAX_MANIFEST_BYTES:
        fail("bootstrap manifest parser rejected oversized bytes")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise BootstrapError("bootstrap manifest parser rejected invalid UTF-8") from error
    if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
        fail("bootstrap manifest parser rejected the UTF-8/LF boundary")
    document = strict_json_loads(data)
    if not isinstance(document, dict) or set(document) != {
        "candidate_namespace",
        "files",
        "schema_version",
    }:
        fail("bootstrap manifest parser rejected top-level fields")
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        fail("bootstrap manifest parser rejected schema version")
    if document["candidate_namespace"] != CANDIDATE_NAMESPACE:
        fail("bootstrap manifest parser rejected candidate namespace")
    entries = document["files"]
    if not isinstance(entries, list) or len(entries) != len(STATIC_PATHS):
        fail("bootstrap manifest parser rejected entry count")
    bindings: dict[str, str] = {}
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or set(entry) != {"path", "sha256"}:
            fail("bootstrap manifest parser rejected entry fields")
        path = entry["path"]
        digest = entry["sha256"]
        if type(path) is not str or path != STATIC_PATHS[index]:
            fail("bootstrap manifest parser rejected path identity or order")
        _relative_parts(path)
        if type(digest) is not str or not SHA256_RE.fullmatch(digest):
            fail("bootstrap manifest parser rejected malformed Digest")
        if path in bindings:
            fail("bootstrap manifest parser rejected duplicate path")
        bindings[path] = digest
    if data != canonical_json_bytes(document):
        fail("bootstrap manifest parser rejected noncanonical JSON")
    return bindings


def _load_module_bytes(source: bytes, relative: str, name: str) -> types.ModuleType:
    if type(source) is not bytes:
        fail("authenticated module source must be exact bytes")
    try:
        source.decode("utf-8")
    except UnicodeDecodeError as error:
        raise BootstrapError("authenticated module source is not UTF-8") from error
    module = types.ModuleType(name)
    module.__file__ = relative
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(source, relative, "exec", dont_inherit=True)
        exec(code, module.__dict__)
    except Exception as error:
        raise BootstrapError("authenticated module could not be loaded") from error
    finally:
        sys.modules.pop(name, None)
    return module


@dataclass(frozen=True)
class AuthorityContext:
    root_path: Path
    manifest_bytes: bytes
    expected_manifest_sha256: str
    manifest_bindings: Mapping[str, str]
    candidate_bytes: Mapping[str, bytes]
    inventory: tuple[str, ...]
    upstream_inventories: Mapping[str, tuple[str, ...]]
    read_protected: Callable[[str, int], bytes]


@dataclass(frozen=True)
class AuthenticatedCandidate:
    authority: AuthorityContext
    verifier: types.ModuleType
    runner: types.ModuleType


def load_candidate(
    root_fd: int,
    root_path: Path,
    expected_manifest_sha256: str,
    *,
    audit: MutableSequence[tuple[str, str, int]] | None = None,
) -> AuthenticatedCandidate:
    if type(expected_manifest_sha256) is not str or not SHA256_RE.fullmatch(
        expected_manifest_sha256
    ):
        fail("externally reviewed manifest Digest is required")
    if type(root_fd) is not int or root_fd < 0:
        fail("pinned repository descriptor is required")
    root_path = Path(os.path.abspath(os.fspath(root_path)))
    os.fstat(root_fd)

    manifest_bytes = read_protected_file(
        root_fd, FROZEN_MANIFEST_PATH, MAX_MANIFEST_BYTES, audit
    )
    if sha256_digest(manifest_bytes) != expected_manifest_sha256:
        fail("externally reviewed manifest Digest mismatch")
    bindings = parse_frozen_manifest_bytes(manifest_bytes)
    inventory = inventory_candidate(root_fd, audit)
    if inventory != tuple(bindings):
        fail("manifest bindings and candidate inventory differ")

    candidate_bytes: dict[str, bytes] = {}
    for path, expected in bindings.items():
        data = read_protected_file(root_fd, path, MAX_SOURCE_BYTES, audit)
        if sha256_digest(data) != expected:
            fail("candidate file does not match the authenticated manifest")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as error:
            raise BootstrapError("authenticated candidate file is not UTF-8") from error
        if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
            fail("authenticated candidate file violates the UTF-8/LF boundary")
        candidate_bytes[path] = data

    verifier_path = f"{CANDIDATE_NAMESPACE}/verify_no_record_diagnostic_unit.py"
    runner_path = f"{CANDIDATE_NAMESPACE}/execute_no_record_diagnostic.py"
    verifier = _load_module_bytes(
        candidate_bytes[verifier_path], verifier_path, "_tf00_norecord_r8_verifier"
    )
    runner = _load_module_bytes(
        candidate_bytes[runner_path], runner_path, "_tf00_norecord_r8_runner"
    )

    try:
        inventory_specs = verifier.upstream_inventory_specs()
    except Exception as error:
        raise BootstrapError("authenticated verifier inventory specification failed") from error
    if type(inventory_specs) is not tuple or len(inventory_specs) != 1:
        fail("authenticated verifier inventory specification is not exact")
    upstream_inventories: dict[str, tuple[str, ...]] = {}
    for relative, expected_names in inventory_specs:
        upstream_inventories[relative] = inventory_flat_directory(
            root_fd, relative, expected_names, audit,
        )

    def protected_reader(relative: str, byte_limit: int) -> bytes:
        return read_protected_file(root_fd, relative, byte_limit, audit)

    authority = AuthorityContext(
        root_path=root_path,
        manifest_bytes=manifest_bytes,
        expected_manifest_sha256=expected_manifest_sha256,
        manifest_bindings=MappingProxyType(dict(bindings)),
        candidate_bytes=MappingProxyType(dict(candidate_bytes)),
        inventory=inventory,
        upstream_inventories=MappingProxyType(dict(upstream_inventories)),
        read_protected=protected_reader,
    )
    try:
        verifier.bind_authority(authority)
        runner.bind_authority(authority, verifier)
    except Exception as error:
        raise BootstrapError("authenticated candidate rejected the authority context") from error
    return AuthenticatedCandidate(authority=authority, verifier=verifier, runner=runner)


def main(_argv: list[str] | None = None) -> int:
    # The bootstrap itself must first be authenticated by the caller-owned launcher.
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
