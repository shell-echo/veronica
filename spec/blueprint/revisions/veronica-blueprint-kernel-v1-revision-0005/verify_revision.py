#!/usr/bin/env python3
"""Verify an explicitly selected r5 package without repository discovery.

This helper is noncanonical and non-authoritative. It resolves only the
selected package, dependency tuples, and historical-authority tuples supplied
on its command line. It does not select revisions, issue trust, or determine a
lifecycle result.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


R2 = "veronica-blueprint-kernel-v1-revision-0002"
R2_DIGEST = "sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06"
R2_PREFIX = "spec/blueprint"
R4 = "veronica-blueprint-kernel-v1-revision-0004"
R4_DIGEST = "sha256:bbba8e5c53218dec92c6cab1f6cc8e118eb1f34e286ee7fb402ea44901fa082b"
R4_PREFIX = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004"
R4_RECORD = f"{R4_PREFIX}/ACCEPTANCE_RECORD"
R5 = "veronica-blueprint-kernel-v1-revision-0005"
R5_PREFIX = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005"
R5_EXPECTED_DIGEST = "sha256:7ecbf7dd67ca46455f52e701322c51b133aa7a3435b9a382db1bd5b6e2731b59"
R3_ADR = "ADR-BP00-006-R3"
R3_ADR_DIGEST = "sha256:99cc1bcf9e2cc01b7a06ef4d6ad686f87936d71eaf568032298c7855375a4d9f"
R2_006 = "ADR-BP00-006-R2"
R2_006_DIGEST = "sha256:9c96ca86d0b0e14295b891f53f1d293c31e0da44b067002fb297680ae5d3aeae"
METADATA_START = b"<!-- BLUEPRINT-METADATA-START -->\n"
METADATA_END = b"<!-- BLUEPRINT-METADATA-END -->\n"
ADR_START = b"<!-- ADR-DECLARATIONS-START -->\n"
ADR_END = b"<!-- ADR-DECLARATIONS-END -->\n"
R2_MEMBERS = (
    "spec/blueprint/00_ARCHITECTURE_BASELINE.md",
    "spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
    "spec/blueprint/DECISIONS.md",
    "spec/blueprint/README.md",
)
R5_DELTAS = (
    f"{R5_PREFIX}/00_ARCHITECTURE_BASELINE.md",
    f"{R5_PREFIX}/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
    f"{R5_PREFIX}/DECISIONS.md",
    f"{R5_PREFIX}/README.md",
)
R5_FILES = {
    "00_ARCHITECTURE_BASELINE.md",
    "01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
    "DECISIONS.md",
    "README.md",
    "verify_revision.py",
}
IDENTITY_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,199}\Z")
DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}\Z")
PATH_COMPONENT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
ADR_ROW_RE = re.compile(
    r"\| `([A-Za-z0-9][A-Za-z0-9._:-]{0,199})` \| `veronica-adr-c14n-v2` \| `(sha256:[0-9a-f]{64})` \|\n\Z"
)
ADR_MARKER_RE = re.compile(
    r"<!-- ADR-CANONICAL-(START|END):([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) -->\n\Z"
)
RECORD_ADR_RE = re.compile(
    r"adr_decision_revision: ([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) (sha256:[0-9a-f]{64})\Z"
)
LIFECYCLE_RE = re.compile(br"(?i)(?:(?<!-)\bcandidate\b|\baccepted\b)")


class VerificationError(Exception):
    pass


@dataclass(frozen=True)
class Binding:
    identity: str
    digest: str


@dataclass(frozen=True)
class Member:
    path: str
    origin: str


@dataclass(frozen=True)
class R5Metadata:
    declared_digest: str
    metadata_start: int
    metadata_end: int
    dependencies: tuple[Binding, ...]
    historical: tuple[tuple[str, str, str, str], ...]
    inherited: tuple[Member, ...]
    delta: tuple[Member, ...]
    delta_adrs: tuple[Binding, ...]


@dataclass(frozen=True)
class R2Metadata:
    declared_digest: str
    metadata_start: int
    metadata_end: int


@dataclass(frozen=True)
class DependencyTuple:
    revision_id: str
    blueprint_digest: str
    package_root: Path
    record_path: str
    authority_id: str
    record_id: str
    record_digest: str


@dataclass(frozen=True)
class HistoricalTuple:
    revision_id: str
    blueprint_digest: str
    export_root: Path
    record_path: str
    authority_id: str
    record_id: str
    record_digest: str


R2_ADRS = (
    Binding("ADR-BP00-001-R2", "sha256:90659a04bd4c088ad4ff0e3149f4c833d6aa63ddc3c271f09c10476aa17b9566"),
    Binding("ADR-BP00-002-R2", "sha256:71176035d883da0e4e6f6dd80b4a8d39579bdf35ecf0123cd71c769fc90625d5"),
    Binding("ADR-BP00-003-R2", "sha256:adc3174c9dd1afbf6e2bf1e7895e2ef7dd03a76d9dccacad26d872024a0f89d7"),
    Binding("ADR-BP00-004-R2", "sha256:da36388b155cecc3101e64b9786860861614edd8e049dbe9bdf721baee5dfc8f"),
    Binding("ADR-BP00-005-R2", "sha256:c90a32916e9c7c9f53c4518f27287efa6efb69099449ce55b9ac1860c3152b75"),
)


def fail(message: str) -> None:
    raise VerificationError(message)


def checked_bytes(path: Path, label: str) -> bytes:
    try:
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            fail(f"{label}: expected a non-symlink regular file")
        data = path.read_bytes()
    except OSError as exc:
        raise VerificationError(f"{label}: cannot read: {exc}") from exc
    if not data or data.startswith(b"\xef\xbb\xbf") or b"\r" in data:
        fail(f"{label}: empty input, BOM, and CR are forbidden")
    try:
        data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise VerificationError(f"{label}: invalid UTF-8: {exc}") from exc
    if not data.endswith(b"\n") or data.endswith(b"\n\n"):
        fail(f"{label}: requires exactly one final LF")
    return data


def lexical_absolute_directory(value: str, label: str) -> Path:
    path = Path(value)
    if not path.is_absolute() or "//" in value or value.endswith("/"):
        fail(f"{label}: must be an absolute lexical-normal-form path")
    if any(part in ("", ".", "..") for part in path.parts[1:]):
        fail(f"{label}: path normalization is forbidden")
    try:
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode) or path.resolve(strict=True) != path:
            fail(f"{label}: must name a non-symlink directory without symlink components")
    except OSError as exc:
        raise VerificationError(f"{label}: cannot inspect directory: {exc}") from exc
    return path


def safe_relative(value: str, label: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if (
        not value
        or path.is_absolute()
        or str(path) != value
        or "\\" in value
        or any(part in ("", ".", "..") for part in path.parts)
    ):
        fail(f"{label}: invalid relative path")
    return path


def canonical_path(value: str, label: str) -> str:
    path = safe_relative(value, label)
    if any(not PATH_COMPONENT_RE.fullmatch(part) for part in path.parts):
        fail(f"{label}: invalid canonical-path component")
    return value


def mapped_file(root: Path, prefix: str, canonical: str, label: str) -> Path:
    canonical_path(canonical, label)
    required_prefix = prefix + "/"
    if not canonical.startswith(required_prefix):
        fail(f"{label}: canonical path is outside the verified package prefix")
    local = canonical[len(required_prefix) :]
    relative = safe_relative(local, label)
    path = root.joinpath(*relative.parts)
    try:
        path.relative_to(root)
        for ancestor in (root, *path.parents):
            if ancestor == root.parent:
                break
            if ancestor.lstat().st_mode and ancestor.is_symlink():
                fail(f"{label}: symlink component is forbidden")
    except OSError as exc:
        raise VerificationError(f"{label}: cannot inspect mapped path: {exc}") from exc
    return path


def unique_region(data: bytes, start: bytes, end: bytes, label: str) -> tuple[int, int]:
    if data.count(start) != 1 or data.count(end) != 1:
        fail(f"{label}: markers must each occur exactly once")
    begin = data.index(start) + len(start)
    finish = data.index(end)
    if begin >= finish:
        fail(f"{label}: empty or reversed marker region")
    return begin, finish


def digest_prefixed(protocol: str, payload: bytes) -> str:
    stream = protocol.encode("ascii") + b"\0" + str(len(payload)).encode("ascii") + b"\0" + payload
    return "sha256:" + hashlib.sha256(stream).hexdigest()


def require_lifecycle_neutral(data: bytes, label: str) -> None:
    match = LIFECYCLE_RE.search(data)
    if match:
        fail(f"{label}: lifecycle term {match.group().decode('ascii')} is forbidden")


def scalar(line: str, key: str, label: str) -> str:
    prefix = key + ": "
    if not line.startswith(prefix) or line != line.strip() or "\t" in line:
        fail(f"{label}: expected exact {key} scalar")
    value = line[len(prefix) :]
    if not value or not value.isascii() or value.strip() != value:
        fail(f"{label}: invalid {key} scalar")
    return value


def require_identity(value: str, label: str) -> str:
    if not IDENTITY_RE.fullmatch(value):
        fail(f"{label}: invalid identity")
    return value


def require_digest(value: str, label: str) -> str:
    if not DIGEST_RE.fullmatch(value):
        fail(f"{label}: invalid Digest")
    return value


def metadata_lines(data: bytes, label: str) -> tuple[list[str], int, int]:
    begin, finish = unique_region(data, METADATA_START, METADATA_END, label)
    block = data[begin:finish]
    if not block.startswith(b"```yaml\n") or not block.endswith(b"```\n"):
        fail(f"{label}: requires one exact yaml fence")
    body = block[len(b"```yaml\n") : -len(b"```\n")]
    try:
        text = body.decode("ascii", errors="strict")
    except UnicodeDecodeError as exc:
        raise VerificationError(f"{label}: metadata must be ASCII: {exc}") from exc
    if not text.endswith("\n") or "\r" in text or "\t" in text:
        fail(f"{label}: invalid metadata line ending or tab")
    lines = text[:-1].split("\n")
    if any(not line or line.rstrip(" ") != line for line in lines):
        fail(f"{label}: empty or whitespace-variant metadata line")
    return lines, begin, finish


def parse_r5_metadata(data: bytes) -> R5Metadata:
    lines, begin, finish = metadata_lines(data, "r5 metadata")
    cursor = 0
    fixed = (
        ("metadata_version", "veronica-blueprint-revision-metadata-v2"),
        ("revision_id", R5),
        ("canonical_package_prefix", R5_PREFIX),
        ("canonicalization", "veronica-blueprint-revision-c14n-v2"),
        ("physical_representation", "base_plus_delta"),
        ("direct_base_revision_id", R2),
        ("direct_base_blueprint_digest", R2_DIGEST),
        ("digest_algorithm", "sha-256"),
    )
    for key, expected in fixed:
        if cursor >= len(lines) or scalar(lines[cursor], key, "r5 metadata") != expected:
            fail(f"r5 metadata: expected {key}: {expected}")
        cursor += 1
    declared = require_digest(scalar(lines[cursor], "declared_digest", "r5 metadata"), "r5 metadata declared_digest")
    cursor += 1

    def header(name: str) -> None:
        nonlocal cursor
        if cursor >= len(lines) or lines[cursor] != name + ":":
            fail(f"r5 metadata: expected collection {name}")
        cursor += 1

    def one_item(fields: tuple[str, ...]) -> tuple[str, ...]:
        nonlocal cursor
        values: list[str] = []
        for index, key in enumerate(fields):
            indent = "  - " if index == 0 else "    "
            if cursor >= len(lines) or not lines[cursor].startswith(indent + key + ": "):
                fail(f"r5 metadata: invalid {key} item position")
            value = lines[cursor][len(indent + key + ": ") :]
            if not value or value.strip() != value or not value.isascii():
                fail(f"r5 metadata: invalid {key} item scalar")
            values.append(value)
            cursor += 1
        return tuple(values)

    header("dependency_closure")
    dep_id, dep_digest = one_item(("revision_id", "blueprint_digest"))
    dependencies = (Binding(require_identity(dep_id, "dependency revision"), require_digest(dep_digest, "dependency Digest")),)
    header("historical_authority_closure")
    historical = one_item(("revision_id", "blueprint_digest", "adr_id", "adr_digest"))
    historical = (
        require_identity(historical[0], "historical revision"),
        require_digest(historical[1], "historical Blueprint Digest"),
        require_identity(historical[2], "historical ADR"),
        require_digest(historical[3], "historical ADR Digest"),
    )
    header("inherited_members")
    inherited: list[Member] = []
    for _ in R2_MEMBERS:
        path, origin = one_item(("canonical_path", "source_revision_id"))
        inherited.append(Member(canonical_path(path, "inherited member"), require_identity(origin, "inherited origin")))
    header("delta_members")
    delta: list[Member] = []
    for _ in R5_DELTAS:
        path, origin = one_item(("canonical_path", "source_revision_id"))
        delta.append(Member(canonical_path(path, "delta member"), require_identity(origin, "delta origin")))
    if cursor >= len(lines) or lines[cursor] != "member_replacements: []":
        fail("r5 metadata: member_replacements must be exactly []")
    cursor += 1
    header("delta_adr_bindings")
    adr_id, adr_digest = one_item(("adr_id", "adr_digest"))
    delta_adrs = (Binding(require_identity(adr_id, "delta ADR"), require_digest(adr_digest, "delta ADR Digest")),)
    header("adr_replacements")
    replacement = one_item(
        ("replacement_adr_id", "target_kind", "historical_revision_id", "target_adr_id", "target_adr_digest")
    )
    if cursor != len(lines):
        fail("r5 metadata: trailing or unknown metadata is forbidden")
    if dependencies != (Binding(R2, R2_DIGEST),) or historical != (R4, R4_DIGEST, R2_006, R2_006_DIGEST):
        fail("r5 metadata: closure values differ from the locked r5 shape")
    if tuple(inherited) != tuple(Member(path, R2) for path in R2_MEMBERS):
        fail("r5 metadata: inherited member paths or origins differ from r2")
    if tuple(delta) != tuple(Member(path, R5) for path in R5_DELTAS):
        fail("r5 metadata: delta member paths or origins differ from r5")
    if delta_adrs != (Binding(R3_ADR, R3_ADR_DIGEST),):
        fail("r5 metadata: delta ADR differs from R3")
    if replacement != (R3_ADR, "historical_authority", R4, R2_006, R2_006_DIGEST):
        fail("r5 metadata: historical ADR replacement differs from the locked r5 shape")
    return R5Metadata(declared, begin, finish, dependencies, (historical,), tuple(inherited), tuple(delta), delta_adrs)


def parse_r2_metadata(data: bytes) -> R2Metadata:
    lines, begin, finish = metadata_lines(data, "r2 metadata")
    expected = [
        "metadata_version: veronica-blueprint-metadata-v2",
        f"revision_id: {R2}",
        "canonicalization: veronica-blueprint-c14n-v2",
        "digest_algorithm: sha-256",
    ]
    if lines[:4] != expected or len(lines) != 10:
        fail("r2 metadata: invalid fixed metadata shape")
    declared = require_digest(scalar(lines[4], "declared_digest", "r2 metadata"), "r2 metadata declared_digest")
    if lines[5] != "canonical_members:" or tuple(lines[6:]) != tuple("  - " + path for path in R2_MEMBERS):
        fail("r2 metadata: canonical member order differs from r2")
    return R2Metadata(declared, begin, finish)


def canonical_readme(data: bytes, begin: int, finish: int, declared: str, label: str) -> bytes:
    region = data[begin:finish]
    exact = ("declared_digest: " + declared + "\n").encode("ascii")
    if region.count(exact) != 1:
        fail(f"{label}: declared Digest must occur once inside metadata")
    return data[:begin] + region.replace(exact, b"declared_digest: SELF_REFERENCE_EXCLUDED\n", 1) + data[finish:]


def parse_adrs(data: bytes, expected: tuple[Binding, ...], label: str) -> tuple[Binding, ...]:
    begin, finish = unique_region(data, ADR_START, ADR_END, label + " declarations")
    try:
        lines = data[begin:finish].decode("utf-8").splitlines(keepends=True)
    except UnicodeDecodeError as exc:
        raise VerificationError(f"{label}: invalid declaration UTF-8: {exc}") from exc
    if lines[:2] != [
        "| Decision Revision identity | Canonicalization | Declared Digest |\n",
        "|---|---|---|\n",
    ]:
        fail(f"{label}: declaration table header differs")
    rows: list[Binding] = []
    for line in lines[2:]:
        match = ADR_ROW_RE.fullmatch(line)
        if not match:
            fail(f"{label}: invalid declaration row")
        rows.append(Binding(match.group(1), match.group(2)))
    if tuple(rows) != expected:
        fail(f"{label}: declaration identities or Digests differ from expected order")
    payloads: dict[str, bytes] = {}
    opened: str | None = None
    start_index = -1
    seen: set[str] = set()
    raw_lines = data.splitlines(keepends=True)
    expected_ids = {item.identity for item in expected}
    for index, raw in enumerate(raw_lines):
        line = raw.decode("utf-8")
        marker = ADR_MARKER_RE.fullmatch(line)
        if not marker:
            continue
        kind, identity = marker.groups()
        if identity not in expected_ids:
            fail(f"{label}: marker declares an unknown ADR")
        if kind == "START":
            if opened is not None or identity in seen:
                fail(f"{label}: nested or duplicate ADR marker")
            opened, start_index = identity, index
            seen.add(identity)
            continue
        if opened != identity:
            fail(f"{label}: unmatched ADR end marker")
        payload = b"".join(raw_lines[start_index + 1 : index])
        if not payload.endswith(b"\n") or payload.endswith(b"\n\n"):
            fail(f"{label}: ADR payload requires exactly one final LF")
        identity_line = f"- Decision Revision identity: `{identity}`\n".encode("utf-8")
        if payload.count(identity_line) != 1 or re.search(br"(?m)^- Status: ", payload):
            fail(f"{label}: invalid ADR payload identity or lifecycle field")
        payloads[identity] = payload
        opened = None
    if opened is not None or set(payloads) != expected_ids:
        fail(f"{label}: missing ADR payload")
    computed = tuple(Binding(item.identity, digest_prefixed("veronica-adr-c14n-v2", payloads[item.identity])) for item in expected)
    if computed != expected:
        fail(f"{label}: declared ADR Digest mismatch")
    return computed


def parse_acceptance(data: bytes, revision: str, blueprint_digest: str, adrs: tuple[Binding, ...], label: str) -> tuple[str, str, str]:
    lines = data[:-1].decode("utf-8").split("\n")
    if len(lines) != 7 + len(adrs):
        fail(f"{label}: unexpected record field count")
    fixed = (
        (0, "acceptance_record_version", "veronica-blueprint-acceptance-v1"),
        (2, "decision", "accepted"),
        (4, "blueprint_revision_id", revision),
        (5, "blueprint_digest", blueprint_digest),
    )
    for index, key, expected in fixed:
        if scalar(lines[index], key, label) != expected:
            fail(f"{label}: invalid {key}")
    record_id = require_identity(scalar(lines[1], "acceptance_record_id", label), label + " record identity")
    authority = require_identity(scalar(lines[3], "authority_id", label), label + " authority identity")
    bindings: list[Binding] = []
    for line in lines[6:-1]:
        match = RECORD_ADR_RE.fullmatch(line)
        if not match:
            fail(f"{label}: invalid ADR record binding")
        bindings.append(Binding(match.group(1), match.group(2)))
    if tuple(bindings) != adrs:
        fail(f"{label}: ADR bindings are missing, extra, reordered, or superseded")
    declared = require_digest(scalar(lines[-1], "declared_record_digest", label), label + " declared record Digest")
    exact = ("declared_record_digest: " + declared + "\n").encode("ascii")
    if data.count(exact) != 1:
        fail(f"{label}: declared record Digest is not unique")
    computed = digest_prefixed(
        "veronica-blueprint-acceptance-c14n-v1",
        data.replace(exact, b"declared_record_digest: SELF_REFERENCE_EXCLUDED\n", 1),
    )
    if computed != declared:
        fail(f"{label}: declared record Digest mismatch")
    return record_id, authority, computed


def verify_r2_dependency(item: DependencyTuple) -> tuple[tuple[bytes, ...], tuple[Binding, ...]]:
    if item.revision_id != R2 or item.blueprint_digest != R2_DIGEST or item.record_path != "ACCEPTANCE_RECORD":
        fail("dependency tuple: does not name the exact r2 dependency")
    files = [mapped_file(item.package_root, R2_PREFIX, path, "r2 member") for path in R2_MEMBERS]
    members = tuple(checked_bytes(path, "r2 member") for path in files)
    metadata = parse_r2_metadata(members[3])
    adrs = parse_adrs(
        members[2],
        R2_ADRS,
        "r2 ADRs",
    )
    stream = bytearray()
    for path, data in zip(R2_MEMBERS, members):
        representation = canonical_readme(data, metadata.metadata_start, metadata.metadata_end, metadata.declared_digest, "r2 README") if path.endswith("README.md") else data
        stream.extend(path.encode("ascii"))
        stream.extend(b"\0")
        stream.extend(str(len(representation)).encode("ascii"))
        stream.extend(b"\0")
        stream.extend(representation)
    digest = "sha256:" + hashlib.sha256(stream).hexdigest()
    if digest != R2_DIGEST or metadata.declared_digest != digest:
        fail("dependency tuple: r2 Blueprint Digest mismatch")
    record = checked_bytes(item.package_root / item.record_path, "r2 AcceptanceRecord")
    record_id, authority, record_digest = parse_acceptance(record, R2, digest, adrs, "r2 AcceptanceRecord")
    if (authority, record_id, record_digest) != (item.authority_id, item.record_id, item.record_digest):
        fail("dependency tuple: r2 record does not match its package-external trusted tuple")
    return members, adrs


def build_tuples(args: argparse.Namespace) -> tuple[DependencyTuple, HistoricalTuple]:
    dependency_fields = (
        args.dependency_revision_id,
        args.dependency_blueprint_digest,
        args.dependency_package_root,
        args.dependency_acceptance_record_path,
        args.dependency_trusted_authority_id,
        args.dependency_trusted_record_id,
        args.dependency_trusted_record_digest,
    )
    historical_fields = (
        args.historical_revision_id,
        args.historical_blueprint_digest,
        args.historical_export_root,
        args.historical_acceptance_record_path,
        args.historical_trusted_authority_id,
        args.historical_trusted_record_id,
        args.historical_trusted_record_digest,
    )
    if any(len(field) != 1 for field in dependency_fields) or any(len(field) != 1 for field in historical_fields):
        fail("r5 requires exactly one ordered r2 dependency tuple and one ordered r4 historical tuple")
    dependency = DependencyTuple(
        dependency_fields[0][0], dependency_fields[1][0], lexical_absolute_directory(dependency_fields[2][0], "dependency root"),
        dependency_fields[3][0], dependency_fields[4][0], dependency_fields[5][0], dependency_fields[6][0],
    )
    historical = HistoricalTuple(
        historical_fields[0][0], historical_fields[1][0], lexical_absolute_directory(historical_fields[2][0], "historical export root"),
        historical_fields[3][0], historical_fields[4][0], historical_fields[5][0], historical_fields[6][0],
    )
    for label, values in (("dependency", dependency), ("historical", historical)):
        require_identity(values.revision_id, label + " revision")
        require_digest(values.blueprint_digest, label + " Blueprint Digest")
        safe_relative(values.record_path, label + " record path")
        require_identity(values.authority_id, label + " authority")
        require_identity(values.record_id, label + " record id")
        require_digest(values.record_digest, label + " record Digest")
    return dependency, historical


def verify_historical(item: HistoricalTuple, dependency: DependencyTuple) -> None:
    if (item.revision_id, item.blueprint_digest, item.record_path) != (R4, R4_DIGEST, R4_RECORD):
        fail("historical tuple: does not name the exact r4 historical authority")
    record = checked_bytes(item.export_root.joinpath(*PurePosixPath(item.record_path).parts), "r4 AcceptanceRecord")
    r4_verifier = item.export_root.joinpath(*PurePosixPath(R4_PREFIX).parts, "verify_revision.py")
    checked_bytes(r4_verifier, "r4 verifier")
    command = [
        sys.executable, str(r4_verifier), "--root", str(item.export_root), "--candidate", R4_PREFIX, "--base", R2_PREFIX,
        "--base-trusted-authority-id", dependency.authority_id,
        "--base-trusted-record-id", dependency.record_id,
        "--base-trusted-record-digest", dependency.record_digest,
        "--require-accepted", "--acceptance-record", item.record_path,
        "--trusted-authority-id", item.authority_id,
        "--trusted-record-id", item.record_id,
        "--trusted-record-digest", item.record_digest,
    ]
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if result.returncode != 0:
        fail("historical tuple: r4 strict accepted-consumption verification failed: " + result.stderr.strip())
    required = (
        f"BlueprintRevision {R4} {R4_DIGEST}",
        f"ADRDecisionRevision {R2_006} {R2_006_DIGEST}",
        f"AcceptedConsumption {item.record_id} {item.record_digest}",
    )
    if any(line not in result.stdout for line in required):
        fail("historical tuple: r4 verifier output did not prove the exact historical binding")
    record_id, authority, record_digest = parse_acceptance(
        record,
        R4,
        R4_DIGEST,
        R2_ADRS + (Binding(R2_006, R2_006_DIGEST),),
        "r4 AcceptanceRecord",
    )
    if (authority, record_id, record_digest) != (item.authority_id, item.record_id, item.record_digest):
        fail("historical tuple: r4 record does not match its package-external trusted tuple")


def verify_r5(selected_root: Path, expected_digest: str, dependency: DependencyTuple, historical: HistoricalTuple, require_accepted: bool, selected_record: str | None, selected_trust: tuple[str | None, str | None, str | None]) -> tuple[str, tuple[Binding, ...]]:
    if expected_digest != R5_EXPECTED_DIGEST:
        fail("selected tuple: expected r5 Blueprint Digest differs from this revision's declared binding")
    expected_files = set(R5_FILES)
    if require_accepted:
        expected_files.add("ACCEPTANCE_RECORD")
    actual: set[str] = set()
    try:
        for entry in selected_root.iterdir():
            mode = entry.lstat().st_mode
            if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
                fail("selected package: symlink, directory, or nonregular entry is forbidden")
            actual.add(entry.name)
    except OSError as exc:
        raise VerificationError(f"selected package: cannot enumerate exact boundary: {exc}") from exc
    if actual != expected_files:
        fail("selected package: file set differs from the locked r5 boundary")
    delta = {path: checked_bytes(mapped_file(selected_root, R5_PREFIX, path, "r5 delta member"), "r5 delta member") for path in R5_DELTAS}
    for path, data in delta.items():
        require_lifecycle_neutral(data, path)
    metadata = parse_r5_metadata(delta[f"{R5_PREFIX}/README.md"])
    if metadata.declared_digest != expected_digest:
        fail("selected tuple: expected Digest does not match r5 metadata")
    _, r2_adrs = verify_r2_dependency(dependency)
    verify_historical(historical, dependency)
    if metadata.dependencies != (Binding(dependency.revision_id, dependency.blueprint_digest),):
        fail("dependency tuple: order or identity differs from r5 metadata")
    if metadata.historical != ((historical.revision_id, historical.blueprint_digest, R2_006, R2_006_DIGEST),):
        fail("historical tuple: order or target differs from r5 metadata")
    inherited = tuple(
        checked_bytes(mapped_file(dependency.package_root, R2_PREFIX, member.path, "inherited member"), "inherited member")
        for member in metadata.inherited
    )
    if tuple(member.path for member in metadata.inherited) != R2_MEMBERS or tuple(member.origin for member in metadata.inherited) != (R2,) * 4:
        fail("r5 effective members: inherited set differs from the verified r2 sequence")
    if tuple(member.path for member in metadata.delta) != R5_DELTAS or tuple(member.origin for member in metadata.delta) != (R5,) * 4:
        fail("r5 effective members: delta set differs from the locked r5 sequence")
    r3_adrs = parse_adrs(delta[f"{R5_PREFIX}/DECISIONS.md"], metadata.delta_adrs, "r5 ADRs")
    final_adrs = r2_adrs + r3_adrs
    if final_adrs != R2_ADRS + (Binding(R3_ADR, R3_ADR_DIGEST),):
        fail("r5 effective ADR set is missing, reordered, obsolete, or substituted")
    if len(metadata.inherited) != len(inherited):
        fail("r5 effective members: inherited member count differs")
    effective = tuple(zip(metadata.inherited, inherited)) + tuple((member, delta[member.path]) for member in metadata.delta)
    stream = bytearray(b"veronica-blueprint-revision-c14n-v2\0")
    stream.extend(str(len(metadata.dependencies)).encode("ascii") + b"\0")
    for item in metadata.dependencies:
        stream.extend(item.identity.encode("ascii") + b"\0" + item.digest.encode("ascii") + b"\0")
    stream.extend(str(len(metadata.historical)).encode("ascii") + b"\0")
    for revision_id, digest, adr_id, adr_digest in metadata.historical:
        for value in (revision_id, digest, adr_id, adr_digest):
            stream.extend(value.encode("ascii") + b"\0")
    stream.extend(str(len(effective)).encode("ascii") + b"\0")
    for member, data in effective:
        representation = canonical_readme(data, metadata.metadata_start, metadata.metadata_end, metadata.declared_digest, "r5 README") if member.path.endswith("/README.md") and member.origin == R5 else data
        stream.extend(member.path.encode("ascii") + b"\0")
        stream.extend(member.origin.encode("ascii") + b"\0")
        stream.extend(str(len(representation)).encode("ascii") + b"\0")
        stream.extend(representation)
    stream.extend(str(len(final_adrs)).encode("ascii") + b"\0")
    for adr in final_adrs:
        stream.extend(adr.identity.encode("ascii") + b"\0" + adr.digest.encode("ascii") + b"\0")
    computed = "sha256:" + hashlib.sha256(stream).hexdigest()
    if computed != metadata.declared_digest or computed != expected_digest:
        fail(f"r5 {R5}: declared {metadata.declared_digest}, recomputed {computed}")
    if require_accepted:
        if selected_record != "ACCEPTANCE_RECORD" or not all(selected_trust):
            fail("selected acceptance: exact record path and complete trusted tuple are required")
        authority, record_id, record_digest = selected_trust
        assert authority is not None and record_id is not None and record_digest is not None
        record = checked_bytes(selected_root / selected_record, "selected AcceptanceRecord")
        actual_id, actual_authority, actual_digest = parse_acceptance(record, R5, computed, final_adrs, "selected AcceptanceRecord")
        if (actual_authority, actual_id, actual_digest) != (authority, record_id, record_digest):
            fail("selected acceptance: record does not match the package-external trusted tuple")
        print(f"AcceptedConsumption {actual_id} {actual_digest}")
    return computed, final_adrs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selected-revision-id", required=True)
    parser.add_argument("--selected-blueprint-digest", required=True)
    parser.add_argument("--selected-package-root", required=True)
    for name in (
        "revision-id", "blueprint-digest", "package-root", "acceptance-record-path",
        "trusted-authority-id", "trusted-record-id", "trusted-record-digest",
    ):
        parser.add_argument("--dependency-" + name, action="append", default=[])
    for name in (
        "revision-id", "blueprint-digest", "export-root", "acceptance-record-path",
        "trusted-authority-id", "trusted-record-id", "trusted-record-digest",
    ):
        parser.add_argument("--historical-" + name, action="append", default=[])
    parser.add_argument("--require-accepted", action="store_true")
    parser.add_argument("--selected-acceptance-record")
    parser.add_argument("--selected-trusted-authority-id")
    parser.add_argument("--selected-trusted-record-id")
    parser.add_argument("--selected-trusted-record-digest")
    args = parser.parse_args()
    if args.selected_revision_id != R5:
        fail("selected tuple: revision identity must be exact r5")
    require_digest(args.selected_blueprint_digest, "selected Blueprint Digest")
    selected_root = lexical_absolute_directory(args.selected_package_root, "selected package root")
    selected_trust = (
        args.selected_trusted_authority_id,
        args.selected_trusted_record_id,
        args.selected_trusted_record_digest,
    )
    if args.require_accepted:
        if not all(selected_trust):
            fail("selected acceptance: complete package-external trusted tuple is required")
        require_identity(args.selected_trusted_authority_id, "selected authority")
        require_identity(args.selected_trusted_record_id, "selected record id")
        require_digest(args.selected_trusted_record_digest, "selected record Digest")
    elif args.selected_acceptance_record or any(selected_trust):
        fail("CandidateIntegrity mode does not accept selected record or trust input")
    dependency, historical = build_tuples(args)
    digest, adrs = verify_r5(
        selected_root,
        args.selected_blueprint_digest,
        dependency,
        historical,
        args.require_accepted,
        args.selected_acceptance_record,
        selected_trust,
    )
    print(f"BlueprintRevision {R5} {digest}")
    for adr in adrs:
        print(f"ADRDecisionRevision {adr.identity} {adr.digest}")
    if not args.require_accepted:
        print("CandidateIntegrity verified; no acceptance claimed")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except VerificationError as exc:
        print(f"verification failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
