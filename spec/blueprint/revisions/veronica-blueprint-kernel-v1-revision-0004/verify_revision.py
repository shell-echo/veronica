#!/usr/bin/env python3
"""Verify the explicit r4 base-plus-delta revision package."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


REVISION_ID = "veronica-blueprint-kernel-v1-revision-0004"
BASE_REVISION_ID = "veronica-blueprint-kernel-v1-revision-0002"
BASE_BLUEPRINT_DIGEST = "sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06"
CANDIDATE_RELATIVE_PATH = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004"
BASE_RELATIVE_PATH = "spec/blueprint"
BASE_ACCEPTANCE_RECORD = "spec/blueprint/ACCEPTANCE_RECORD"
CANDIDATE_ACCEPTANCE_RECORD = "ACCEPTANCE_RECORD"
BASE_README = "spec/blueprint/README.md"
BASE_DECISIONS = "spec/blueprint/DECISIONS.md"
BASE_CANONICALIZATION = "veronica-blueprint-c14n-v2"
BASE_ACCEPTANCE_CANONICALIZATION = "veronica-blueprint-acceptance-c14n-v1"
METADATA_START = "<!-- BLUEPRINT-METADATA-START -->\n"
METADATA_END = "<!-- BLUEPRINT-METADATA-END -->\n"
ADR_DECLARATIONS_START = "<!-- ADR-DECLARATIONS-START -->\n"
ADR_DECLARATIONS_END = "<!-- ADR-DECLARATIONS-END -->\n"
CANONICALIZATION = "veronica-blueprint-revision-c14n-v1"
ADR_CANONICALIZATION = "veronica-adr-c14n-v2"
DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}\Z")
IDENTITY_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,199}\Z")
ADR_ROW_RE = re.compile(
    r"\| `([^`]+)` \| `veronica-adr-c14n-v2` \| `(sha256:[0-9a-f]{64})` \|\n\Z"
)
ADR_MARKER_RE = re.compile(
    r"<!-- ADR-CANONICAL-(START|END):([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) -->\n\Z"
)
ACCEPTANCE_ADR_RE = re.compile(
    r"adr_decision_revision: ([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) "
    r"(sha256:[0-9a-f]{64})\Z"
)
LIFECYCLE_STATUS_RE = re.compile(br"(?i)(?:(?<!-)\bcandidate\b|\baccepted\b)")


class VerificationError(Exception):
    pass


@dataclass(frozen=True)
class Metadata:
    revision_id: str
    base_revision_id: str
    base_digest: str
    declared_digest: str
    inherited_members: tuple[str, ...]
    delta_members: tuple[str, ...]
    metadata_start: int
    metadata_end: int


@dataclass(frozen=True)
class Adr:
    identity: str
    digest: str


@dataclass(frozen=True)
class BaseMetadata:
    revision_id: str
    declared_digest: str
    members: tuple[str, ...]
    metadata_start: int
    metadata_end: int


def checked_bytes(path: Path, label: str) -> bytes:
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise VerificationError(f"{label}: cannot read {path}: {exc}") from exc
    if not data:
        raise VerificationError(f"{label}: empty input")
    if data.startswith(b"\xef\xbb\xbf") or b"\r" in data:
        raise VerificationError(f"{label}: BOM and CR bytes are forbidden")
    try:
        data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise VerificationError(f"{label}: invalid UTF-8: {exc}") from exc
    if not data.endswith(b"\n") or data.endswith(b"\n\n"):
        raise VerificationError(f"{label}: requires exactly one final LF")
    return data


def safe_relative_path(value: str, label: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if path.is_absolute() or str(path) != value or any(part in ("", ".", "..") for part in path.parts):
        raise VerificationError(f"{label}: invalid repository-relative path {value!r}")
    return path


def exact_child(root: Path, relative: str, label: str) -> Path:
    path = root.joinpath(*safe_relative_path(relative, label).parts)
    try:
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            raise VerificationError(f"{label}: symlink and nonregular entries are forbidden")
        resolved = path.resolve(strict=True)
        if os.path.commonpath((str(root), str(resolved))) != str(root) or not resolved.is_file():
            raise VerificationError(f"{label}: path is not a file inside the selected package")
    except OSError as exc:
        raise VerificationError(f"{label}: cannot resolve {relative}: {exc}") from exc
    return resolved


def require_lifecycle_neutral(data: bytes, label: str) -> None:
    match = LIFECYCLE_STATUS_RE.search(data)
    if match:
        raise VerificationError(f"{label}: lifecycle-status term {match.group().decode('ascii')} is forbidden")


def unique_region(data: bytes, start_text: str, end_text: str, label: str) -> tuple[int, int]:
    start = start_text.encode("ascii")
    end = end_text.encode("ascii")
    if data.count(start) != 1 or data.count(end) != 1:
        raise VerificationError(f"{label}: markers must each occur exactly once")
    start_at = data.index(start) + len(start)
    end_at = data.index(end)
    if start_at >= end_at:
        raise VerificationError(f"{label}: invalid marker order")
    return start_at, end_at


def parse_metadata(data: bytes) -> Metadata:
    start_at, end_at = unique_region(data, METADATA_START, METADATA_END, "metadata")
    block = data[start_at:end_at]
    if not block.startswith(b"```yaml\n") or not block.endswith(b"```\n"):
        raise VerificationError("metadata: expected exact YAML fence")
    lines = block[len(b"```yaml\n") : -len(b"```\n")].decode("utf-8").splitlines()
    expected = [
        ("metadata_version", "veronica-blueprint-revision-metadata-v1"),
        ("revision_id", REVISION_ID),
        ("canonicalization", CANONICALIZATION),
        ("physical_representation", "base_plus_delta"),
        ("base_revision_id", BASE_REVISION_ID),
        ("base_blueprint_digest", BASE_BLUEPRINT_DIGEST),
        ("digest_algorithm", "sha-256"),
    ]
    if len(lines) < len(expected) + 5:
        raise VerificationError("metadata: incomplete fields")
    for index, (key, expected_value) in enumerate(expected):
        if lines[index] != f"{key}: {expected_value}":
            raise VerificationError(f"metadata: expected {key}: {expected_value}")
    digest_prefix = "declared_digest: "
    if not lines[len(expected)].startswith(digest_prefix):
        raise VerificationError("metadata: expected declared_digest")
    declared_digest = lines[len(expected)][len(digest_prefix) :]
    if not DIGEST_RE.fullmatch(declared_digest):
        raise VerificationError("metadata: invalid declared_digest")
    cursor = len(expected) + 1
    if lines[cursor] != "inherited_members:":
        raise VerificationError("metadata: expected inherited_members")
    cursor += 1
    inherited: list[str] = []
    while cursor < len(lines) and lines[cursor].startswith("  - "):
        inherited.append(lines[cursor][4:])
        cursor += 1
    if lines[cursor] != "delta_members:":
        raise VerificationError("metadata: expected delta_members")
    cursor += 1
    delta: list[str] = []
    while cursor < len(lines) and lines[cursor].startswith("  - "):
        delta.append(lines[cursor][4:])
        cursor += 1
    if cursor != len(lines):
        raise VerificationError("metadata: unexpected content")
    expected_inherited = (
        "spec/blueprint/00_ARCHITECTURE_BASELINE.md",
        "spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
        "spec/blueprint/DECISIONS.md",
        "spec/blueprint/README.md",
    )
    expected_delta = (
        f"{CANDIDATE_RELATIVE_PATH}/00_ARCHITECTURE_BASELINE.md",
        f"{CANDIDATE_RELATIVE_PATH}/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
        f"{CANDIDATE_RELATIVE_PATH}/DECISIONS.md",
        f"{CANDIDATE_RELATIVE_PATH}/README.md",
    )
    if tuple(inherited) != expected_inherited or tuple(delta) != expected_delta:
        raise VerificationError("metadata: member declarations differ from the locked r4 boundary")
    if len(set(inherited + delta)) != len(inherited) + len(delta):
        raise VerificationError("metadata: duplicate effective member")
    for member in inherited + delta:
        safe_relative_path(member, "metadata")
    return Metadata(REVISION_ID, BASE_REVISION_ID, BASE_BLUEPRINT_DIGEST, declared_digest, tuple(inherited), tuple(delta), start_at, end_at)


def canonical_readme(data: bytes, metadata: Metadata) -> bytes:
    region = data[metadata.metadata_start : metadata.metadata_end]
    declaration = f"declared_digest: {metadata.declared_digest}\n".encode("ascii")
    if region.count(declaration) != 1:
        raise VerificationError("metadata: declared_digest must occur exactly once")
    return data[: metadata.metadata_start] + region.replace(
        declaration, b"declared_digest: SELF_REFERENCE_EXCLUDED\n", 1
    ) + data[metadata.metadata_end :]


def digest_adr(payload: bytes) -> str:
    stream = ADR_CANONICALIZATION.encode("ascii") + b"\0" + str(len(payload)).encode("ascii") + b"\0" + payload
    return "sha256:" + hashlib.sha256(stream).hexdigest()


def parse_delta_adrs(data: bytes) -> tuple[Adr, ...]:
    start_at, end_at = unique_region(data, ADR_DECLARATIONS_START, ADR_DECLARATIONS_END, "ADR declarations")
    lines = data[start_at:end_at].decode("utf-8").splitlines(keepends=True)
    if lines[:2] != ["| Decision Revision identity | Canonicalization | Declared Digest |\n", "|---|---|---|\n"]:
        raise VerificationError("ADR declarations: invalid header")
    declared: list[tuple[str, str]] = []
    for line in lines[2:]:
        match = ADR_ROW_RE.fullmatch(line)
        if not match:
            raise VerificationError("ADR declarations: invalid row")
        declared.append(match.groups())
    if len(declared) != 1 or declared[0][0] != "ADR-BP00-006-R2":
        raise VerificationError("ADR declarations: r4 must declare exactly ADR-BP00-006-R2")
    payloads: dict[str, bytes] = {}
    seen_starts: set[str] = set()
    open_identity: str | None = None
    begin = -1
    lines_bytes = data.splitlines(keepends=True)
    for index, raw_line in enumerate(lines_bytes):
        marker = ADR_MARKER_RE.fullmatch(raw_line.decode("utf-8"))
        if not marker:
            continue
        kind, identity = marker.groups()
        if identity != declared[0][0]:
            raise VerificationError("ADR markers: undeclared identity")
        if kind == "START":
            if open_identity is not None or identity in seen_starts:
                raise VerificationError("ADR markers: nested or duplicate start")
            open_identity, begin = identity, index
            seen_starts.add(identity)
        elif open_identity != identity:
            raise VerificationError("ADR markers: unmatched end")
        else:
            payload = b"".join(lines_bytes[begin + 1 : index])
            if not payload.endswith(b"\n") or payload.endswith(b"\n\n"):
                raise VerificationError("ADR payload: requires exactly one final LF")
            if payload.count(f"- Decision Revision identity: `{identity}`\n".encode("utf-8")) != 1:
                raise VerificationError("ADR payload: identity must occur exactly once")
            if re.search(br"(?m)^- Status: ", payload):
                raise VerificationError("ADR payload: lifecycle status is forbidden")
            require_lifecycle_neutral(payload, "ADR payload")
            payloads[identity] = payload
            open_identity = None
    if open_identity is not None or set(payloads) != {declared[0][0]}:
        raise VerificationError("ADR markers: missing payload")
    identity, declared_digest = declared[0]
    computed = digest_adr(payloads[identity])
    if computed != declared_digest:
        raise VerificationError(f"ADR {identity}: declared {declared_digest}, recomputed {computed}")
    return (Adr(identity, computed),)


def parse_base_metadata(data: bytes) -> BaseMetadata:
    start_at, end_at = unique_region(data, METADATA_START, METADATA_END, "base metadata")
    block = data[start_at:end_at]
    if not block.startswith(b"```yaml\n") or not block.endswith(b"```\n"):
        raise VerificationError("base metadata: expected exact YAML fence")
    lines = block[len(b"```yaml\n") : -len(b"```\n")].decode("utf-8").splitlines()
    expected_prefix = [
        "metadata_version: veronica-blueprint-metadata-v2",
        f"revision_id: {BASE_REVISION_ID}",
        f"canonicalization: {BASE_CANONICALIZATION}",
        "digest_algorithm: sha-256",
    ]
    if len(lines) < len(expected_prefix) + 3 or lines[: len(expected_prefix)] != expected_prefix:
        raise VerificationError("base metadata: invalid required fields")
    if not lines[len(expected_prefix)].startswith("declared_digest: "):
        raise VerificationError("base metadata: missing declared_digest")
    declared_digest = lines[len(expected_prefix)].split(": ", 1)[1]
    if not DIGEST_RE.fullmatch(declared_digest):
        raise VerificationError("base metadata: invalid declared_digest")
    if lines[len(expected_prefix) + 1] != "canonical_members:":
        raise VerificationError("base metadata: missing canonical_members")
    members = tuple(line[4:] for line in lines[len(expected_prefix) + 2 :] if line.startswith("  - "))
    if len(members) != len(lines) - len(expected_prefix) - 2:
        raise VerificationError("base metadata: invalid canonical member")
    expected_members = (
        "spec/blueprint/00_ARCHITECTURE_BASELINE.md",
        "spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
        "spec/blueprint/DECISIONS.md",
        "spec/blueprint/README.md",
    )
    if members != expected_members:
        raise VerificationError("base metadata: canonical members differ from accepted base")
    return BaseMetadata(BASE_REVISION_ID, declared_digest, members, start_at, end_at)


def canonical_base_readme(data: bytes, metadata: BaseMetadata) -> bytes:
    region = data[metadata.metadata_start : metadata.metadata_end]
    declaration = f"declared_digest: {metadata.declared_digest}\n".encode("ascii")
    if region.count(declaration) != 1:
        raise VerificationError("base metadata: declared_digest must occur exactly once")
    return data[: metadata.metadata_start] + region.replace(
        declaration, b"declared_digest: SELF_REFERENCE_EXCLUDED\n", 1
    ) + data[metadata.metadata_end :]


def parse_base_adrs(data: bytes) -> tuple[Adr, ...]:
    start_at, end_at = unique_region(data, ADR_DECLARATIONS_START, ADR_DECLARATIONS_END, "base ADR declarations")
    lines = data[start_at:end_at].decode("utf-8").splitlines(keepends=True)
    if lines[:2] != ["| Decision Revision identity | Canonicalization | Declared Digest |\n", "|---|---|---|\n"]:
        raise VerificationError("base ADR declarations: invalid header")
    declared: list[tuple[str, str]] = []
    for line in lines[2:]:
        match = ADR_ROW_RE.fullmatch(line)
        if not match:
            raise VerificationError("base ADR declarations: invalid row")
        declared.append(match.groups())
    expected_identities = tuple(f"ADR-BP00-00{index}-R2" for index in range(1, 6))
    if tuple(identity for identity, _ in declared) != expected_identities:
        raise VerificationError("base ADR declarations: unexpected identity or order")
    payloads: dict[str, bytes] = {}
    seen_starts: set[str] = set()
    open_identity: str | None = None
    begin = -1
    declared_set = {identity for identity, _ in declared}
    lines_bytes = data.splitlines(keepends=True)
    for index, raw_line in enumerate(lines_bytes):
        marker = ADR_MARKER_RE.fullmatch(raw_line.decode("utf-8"))
        if not marker:
            continue
        kind, identity = marker.groups()
        if identity not in declared_set:
            raise VerificationError("base ADR markers: undeclared identity")
        if kind == "START":
            if open_identity is not None or identity in seen_starts:
                raise VerificationError("base ADR markers: nested or duplicate start")
            open_identity, begin = identity, index
            seen_starts.add(identity)
        elif open_identity != identity:
            raise VerificationError("base ADR markers: unmatched end")
        else:
            payload = b"".join(lines_bytes[begin + 1 : index])
            if not payload.endswith(b"\n") or payload.endswith(b"\n\n"):
                raise VerificationError("base ADR payload: requires exactly one final LF")
            if payload.count(f"- Decision Revision identity: `{identity}`\n".encode("utf-8")) != 1:
                raise VerificationError("base ADR payload: identity must occur exactly once")
            if re.search(br"(?m)^- Status: ", payload):
                raise VerificationError("base ADR payload: lifecycle status is forbidden")
            payloads[identity] = payload
            open_identity = None
    if open_identity is not None or set(payloads) != declared_set:
        raise VerificationError("base ADR markers: missing payload")
    result: list[Adr] = []
    for identity, declared_digest in declared:
        computed = digest_adr(payloads[identity])
        if computed != declared_digest:
            raise VerificationError(f"base ADR {identity}: declared {declared_digest}, recomputed {computed}")
        result.append(Adr(identity, computed))
    return tuple(result)


def parse_base_acceptance(data: bytes, blueprint_digest: str, adrs: tuple[Adr, ...]) -> tuple[str, str, str]:
    lines = data[:-1].decode("utf-8").split("\n")
    if len(lines) != 12:
        raise VerificationError("base AcceptanceRecord: unexpected line count")
    expected_prefix = [
        "acceptance_record_version: veronica-blueprint-acceptance-v1",
        "acceptance_record_id: ",
        "decision: accepted",
        "authority_id: ",
        f"blueprint_revision_id: {BASE_REVISION_ID}",
        f"blueprint_digest: {blueprint_digest}",
    ]
    if lines[0] != expected_prefix[0] or lines[2] != expected_prefix[2] or lines[4] != expected_prefix[4] or lines[5] != expected_prefix[5]:
        raise VerificationError("base AcceptanceRecord: invalid fixed binding")
    record_id = lines[1].removeprefix(expected_prefix[1])
    authority_id = lines[3].removeprefix(expected_prefix[3])
    if not IDENTITY_RE.fullmatch(record_id) or not IDENTITY_RE.fullmatch(authority_id):
        raise VerificationError("base AcceptanceRecord: invalid identity")
    bindings: list[tuple[str, str]] = []
    for line in lines[6:11]:
        match = ACCEPTANCE_ADR_RE.fullmatch(line)
        if not match:
            raise VerificationError("base AcceptanceRecord: invalid ADR binding")
        bindings.append(match.groups())
    if bindings != [(adr.identity, adr.digest) for adr in adrs]:
        raise VerificationError("base AcceptanceRecord: ADR bindings are missing, duplicate, reordered, extra, or mismatched")
    prefix = "declared_record_digest: "
    if not lines[11].startswith(prefix):
        raise VerificationError("base AcceptanceRecord: missing declared record Digest")
    declared_digest = lines[11][len(prefix) :]
    if not DIGEST_RE.fullmatch(declared_digest):
        raise VerificationError("base AcceptanceRecord: invalid declared record Digest")
    declaration = f"declared_record_digest: {declared_digest}\n".encode("ascii")
    if data.count(declaration) != 1:
        raise VerificationError("base AcceptanceRecord: duplicate declared record Digest")
    canonical = data.replace(declaration, b"declared_record_digest: SELF_REFERENCE_EXCLUDED\n", 1)
    stream = BASE_ACCEPTANCE_CANONICALIZATION.encode("ascii") + b"\0" + str(len(canonical)).encode("ascii") + b"\0" + canonical
    computed = "sha256:" + hashlib.sha256(stream).hexdigest()
    if computed != declared_digest:
        raise VerificationError("base AcceptanceRecord: declared record Digest mismatch")
    return record_id, authority_id, computed


def parse_candidate_acceptance(
    data: bytes, blueprint_digest: str, adrs: tuple[Adr, ...]
) -> tuple[str, str, str]:
    lines = data[:-1].decode("utf-8").split("\n")
    if len(lines) != 7 + len(adrs):
        raise VerificationError("Candidate AcceptanceRecord: unexpected line count")
    if (
        lines[0] != "acceptance_record_version: veronica-blueprint-acceptance-v1"
        or lines[2] != "decision: accepted"
        or lines[4] != f"blueprint_revision_id: {REVISION_ID}"
        or lines[5] != f"blueprint_digest: {blueprint_digest}"
    ):
        raise VerificationError("Candidate AcceptanceRecord: invalid fixed binding")
    if not lines[1].startswith("acceptance_record_id: ") or not lines[3].startswith("authority_id: "):
        raise VerificationError("Candidate AcceptanceRecord: invalid identity field")
    record_id = lines[1][len("acceptance_record_id: ") :]
    authority_id = lines[3][len("authority_id: ") :]
    if not IDENTITY_RE.fullmatch(record_id) or not IDENTITY_RE.fullmatch(authority_id):
        raise VerificationError("Candidate AcceptanceRecord: invalid identity")
    bindings: list[tuple[str, str]] = []
    for line in lines[6:-1]:
        match = ACCEPTANCE_ADR_RE.fullmatch(line)
        if not match:
            raise VerificationError("Candidate AcceptanceRecord: invalid ADR binding")
        bindings.append(match.groups())
    if bindings != [(adr.identity, adr.digest) for adr in adrs]:
        raise VerificationError("Candidate AcceptanceRecord: ADR bindings are missing, duplicate, reordered, extra, or mismatched")
    prefix = "declared_record_digest: "
    if not lines[-1].startswith(prefix):
        raise VerificationError("Candidate AcceptanceRecord: missing declared record Digest")
    declared_digest = lines[-1][len(prefix) :]
    if not DIGEST_RE.fullmatch(declared_digest):
        raise VerificationError("Candidate AcceptanceRecord: invalid declared record Digest")
    declaration = f"declared_record_digest: {declared_digest}\n".encode("ascii")
    if data.count(declaration) != 1:
        raise VerificationError("Candidate AcceptanceRecord: duplicate declared record Digest")
    canonical = data.replace(declaration, b"declared_record_digest: SELF_REFERENCE_EXCLUDED\n", 1)
    stream = BASE_ACCEPTANCE_CANONICALIZATION.encode("ascii") + b"\0" + str(len(canonical)).encode("ascii") + b"\0" + canonical
    computed = "sha256:" + hashlib.sha256(stream).hexdigest()
    if computed != declared_digest:
        raise VerificationError("Candidate AcceptanceRecord: declared record Digest mismatch")
    return record_id, authority_id, computed


def verify_base(
    root: Path,
    base: Path,
    trusted_authority_id: str,
    trusted_record_id: str,
    trusted_record_digest: str,
):
    expected_base = root.joinpath(*PurePosixPath(BASE_RELATIVE_PATH).parts)
    if base != expected_base:
        raise VerificationError("base: must be the explicit spec/blueprint package")
    readme = checked_bytes(exact_child(root, BASE_README, "base README"), BASE_README)
    metadata = parse_base_metadata(readme)
    members = {member: checked_bytes(exact_child(root, member, "base member"), member) for member in metadata.members}
    adrs = parse_base_adrs(members[BASE_DECISIONS])
    stream = bytearray()
    for member in metadata.members:
        data = canonical_base_readme(members[member], metadata) if member == BASE_README else members[member]
        stream.extend(member.encode("utf-8"))
        stream.extend(b"\0")
        stream.extend(str(len(data)).encode("ascii"))
        stream.extend(b"\0")
        stream.extend(data)
    digest = "sha256:" + hashlib.sha256(stream).hexdigest()
    if digest != metadata.declared_digest or digest != BASE_BLUEPRINT_DIGEST:
        raise VerificationError("base: revision identity or Digest does not match r4 metadata")
    if not DIGEST_RE.fullmatch(trusted_record_digest):
        raise VerificationError("base: trusted AcceptanceRecord Digest is invalid")
    record_id, authority_id, record_digest = parse_base_acceptance(
        checked_bytes(exact_child(root, BASE_ACCEPTANCE_RECORD, "base AcceptanceRecord"), "AcceptanceRecord"),
        digest,
        adrs,
    )
    if authority_id != trusted_authority_id:
        raise VerificationError("base: AcceptanceRecord authority does not match trusted authority")
    if record_id != trusted_record_id:
        raise VerificationError("base: AcceptanceRecord identity does not match trusted identity")
    if record_digest != trusted_record_digest:
        raise VerificationError("base: AcceptanceRecord Digest does not match trusted expected Digest")
    return metadata, digest, adrs


def verify_candidate(
    root: Path,
    candidate: Path,
    base: Path,
    trusted_authority_id: str,
    trusted_record_id: str,
    trusted_record_digest: str,
    require_accepted: bool,
) -> tuple[Metadata, str, tuple[Adr, ...]]:
    expected_candidate = root.joinpath(*PurePosixPath(CANDIDATE_RELATIVE_PATH).parts)
    expected_base = root.joinpath(*PurePosixPath(BASE_RELATIVE_PATH).parts)
    if candidate != expected_candidate or base != expected_base:
        raise VerificationError("package selection must use the exact declared r4 and r2 base paths")
    if candidate.is_symlink() or base.is_symlink() or not candidate.is_dir() or not base.is_dir() or candidate == base:
        raise VerificationError("r4 and r2 base must be distinct non-symlink directories")
    expected_files = {
        "00_ARCHITECTURE_BASELINE.md",
        "01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
        "DECISIONS.md",
        "README.md",
        "verify_revision.py",
    }
    if require_accepted:
        expected_files.add(CANDIDATE_ACCEPTANCE_RECORD)
    entries = tuple(candidate.rglob("*"))
    for path in entries:
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            raise VerificationError("r4 contains a symlink, directory, or nonregular entry")
    actual_entries = {path.relative_to(candidate).as_posix() for path in entries}
    if actual_entries != expected_files:
        raise VerificationError("r4 contains a path outside the locked B1 file boundary")
    base_metadata, base_digest, base_adrs = verify_base(
        root, base, trusted_authority_id, trusted_record_id, trusted_record_digest
    )
    readme = checked_bytes(exact_child(candidate, "README.md", "r4 README"), "r4 README")
    require_lifecycle_neutral(readme, "r4 README")
    metadata = parse_metadata(readme)
    if metadata.base_revision_id != base_metadata.revision_id or metadata.base_digest != base_digest:
        raise VerificationError("metadata: declared base does not match verified base")
    effective: list[tuple[str, str, bytes]] = []
    for member in metadata.inherited_members:
        effective.append((member, "base", checked_bytes(exact_child(base.parent.parent, member, "inherited member"), member)))
    for member in metadata.delta_members:
        if member == f"{CANDIDATE_RELATIVE_PATH}/README.md":
            data = canonical_readme(readme, metadata)
        else:
            data = checked_bytes(exact_child(root, member, "delta member"), member)
            require_lifecycle_neutral(data, member)
        effective.append((member, "delta", data))
    if len({member for member, _, _ in effective}) != len(effective):
        raise VerificationError("effective members: duplicate path")
    delta_adrs = parse_delta_adrs(
        next(data for member, _, data in effective if member == f"{CANDIDATE_RELATIVE_PATH}/DECISIONS.md")
    )
    effective_adrs = base_adrs + delta_adrs
    identities = [adr.identity for adr in effective_adrs]
    if len(identities) != len(set(identities)):
        raise VerificationError("effective ADR set: duplicate identity")
    stream = bytearray(CANONICALIZATION.encode("ascii") + b"\0" + str(len(effective)).encode("ascii") + b"\0")
    for member, source, data in effective:
        stream.extend(member.encode("utf-8"))
        stream.extend(b"\0")
        stream.extend(source.encode("ascii"))
        stream.extend(b"\0")
        stream.extend(str(len(data)).encode("ascii"))
        stream.extend(b"\0")
        stream.extend(data)
    digest = "sha256:" + hashlib.sha256(stream).hexdigest()
    if digest != metadata.declared_digest:
        raise VerificationError(f"r4 {metadata.revision_id}: declared {metadata.declared_digest}, recomputed {digest}")
    return metadata, digest, effective_adrs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--base", required=True)
    parser.add_argument("--base-trusted-authority-id", required=True)
    parser.add_argument("--base-trusted-record-id", required=True)
    parser.add_argument("--base-trusted-record-digest", required=True)
    parser.add_argument("--require-accepted", action="store_true")
    parser.add_argument("--acceptance-record", action="append", default=[])
    parser.add_argument("--trusted-authority-id")
    parser.add_argument("--trusted-record-id")
    parser.add_argument("--trusted-record-digest")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    candidate = root.joinpath(*safe_relative_path(args.candidate, "candidate path").parts)
    base = root.joinpath(*safe_relative_path(args.base, "base path").parts)
    if not root.is_dir():
        raise VerificationError("root is not a directory")
    candidate_trust = (
        args.trusted_authority_id,
        args.trusted_record_id,
        args.trusted_record_digest,
    )
    if args.require_accepted:
        if len(args.acceptance_record) != 1 or args.acceptance_record[0] != f"{CANDIDATE_RELATIVE_PATH}/ACCEPTANCE_RECORD":
            raise VerificationError("accepted consumption requires the exact revision-scoped AcceptanceRecord path")
        if not all(candidate_trust) or not DIGEST_RE.fullmatch(args.trusted_record_digest):
            raise VerificationError("accepted consumption requires a valid complete package-external trusted tuple")
    elif args.acceptance_record or any(candidate_trust):
        raise VerificationError("Candidate verification does not accept AcceptanceRecord inputs")
    metadata, digest, adrs = verify_candidate(
        root,
        candidate,
        base,
        args.base_trusted_authority_id,
        args.base_trusted_record_id,
        args.base_trusted_record_digest,
        args.require_accepted,
    )
    print(f"BlueprintRevision {metadata.revision_id} {digest}")
    for adr in adrs:
        print(f"ADRDecisionRevision {adr.identity} {adr.digest}")
    if args.require_accepted:
        record_id, authority_id, record_digest = parse_candidate_acceptance(
            checked_bytes(exact_child(candidate, CANDIDATE_ACCEPTANCE_RECORD, "Candidate AcceptanceRecord"), "Candidate AcceptanceRecord"),
            digest,
            adrs,
        )
        if authority_id != args.trusted_authority_id:
            raise VerificationError("Candidate AcceptanceRecord authority does not match trusted authority")
        if record_id != args.trusted_record_id:
            raise VerificationError("Candidate AcceptanceRecord identity does not match trusted identity")
        if record_digest != args.trusted_record_digest:
            raise VerificationError("Candidate AcceptanceRecord Digest does not match trusted expected Digest")
        print(f"AcceptedConsumption {record_id} {record_digest}")
    else:
        print("CandidateIntegrity verified; no acceptance claimed")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except VerificationError as exc:
        print(f"verification failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
