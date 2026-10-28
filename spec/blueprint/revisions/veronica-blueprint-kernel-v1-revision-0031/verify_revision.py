#!/usr/bin/env python3
"""Verify the explicitly selected r31 standalone successor snapshot without Git."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import stat
import sys
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


METADATA_VERSION = "veronica-blueprint-standalone-successor-metadata-v1"
CANONICALIZATION = "veronica-blueprint-standalone-successor-c14n-v2"
ADR_CANONICALIZATION = "veronica-adr-c14n-v2"
ACCEPTANCE_CANONICALIZATION = "veronica-blueprint-acceptance-c14n-v1"
REVISION_ID = "veronica-blueprint-kernel-v1-revision-0031"
CANONICAL_PACKAGE_PATH = f"spec/blueprint/revisions/{REVISION_ID}"
METADATA_START = "<!-- BLUEPRINT-METADATA-START -->\n"
METADATA_END = "<!-- BLUEPRINT-METADATA-END -->\n"
ADR_INHERITED_START = "<!-- ADR-INHERITED-EFFECTIVE-START -->\n"
ADR_INHERITED_END = "<!-- ADR-INHERITED-EFFECTIVE-END -->\n"
ADR_EFFECTIVE_START = "<!-- ADR-EFFECTIVE-START -->\n"
ADR_EFFECTIVE_END = "<!-- ADR-EFFECTIVE-END -->\n"
ADR_REPLACEMENTS_START = "<!-- ADR-REPLACEMENTS-START -->\n"
ADR_REPLACEMENTS_END = "<!-- ADR-REPLACEMENTS-END -->\n"
MEMBER_FILENAMES = (
    '00_ARCHITECTURE_BASELINE.md',
    '01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md',
    '02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md',
    '03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md',
    '04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md',
    '05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md',
    '06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md',
    '07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md',
    '08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md',
    '09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md',
    '10_KERNEL_WITNESS_AND_EVALUATION.md',
    '11_ARCHITECTURE_ACCEPTANCE.md',
    '12_EXTENSION_AND_KERNEL_FREEZE.md',
    'DECISIONS.md',
    'README.md',
)
INHERITED_IDENTITIES = (
    'ADR-BP00-001-R2',
    'ADR-BP00-002-R2',
    'ADR-BP00-003-R2',
    'ADR-BP00-004-R2',
    'ADR-BP00-005-R2',
    'ADR-BP00-006-R2',
    'ADR-BP00-007-R2',
    'ADR-BP00-008-R4',
    'ADR-BP01-001-R1',
    'ADR-BP01-002-R1',
    'ADR-BP01-003-R1',
    'ADR-BP01-004-R1',
    'ADR-BP01-005-R1',
    'ADR-BP01-006-R1',
    'ADR-BP01-007-R1',
    'ADR-BP01-008-R1',
    'ADR-BP02-001-R1',
    'ADR-BP02-002-R1',
    'ADR-BP02-003-R1',
    'ADR-BP02-004-R1',
    'ADR-BP02-005-R1',
    'ADR-BP02-006-R1',
    'ADR-BP02-007-R1',
    'ADR-BP03-001-R2',
    'ADR-BP03-002-R1',
    'ADR-BP03-003-R1',
    'ADR-BP03R1-001-R1',
    'ADR-BP03R1-002-R1',
    'ADR-BP03R1-003-R1',
    'ADR-BP03R2-001-R1',
    'ADR-BP03R2-002-R2',
    'ADR-BP03R2-003-R2',
    'ADR-BP03R2-004-R2',
    'ADR-BP03R3-001-R1',
    'ADR-BP03R3-002-R1',
    'ADR-BP03R3-003-R1',
    'ADR-BP03R3-004-R1',
    'ADR-BP04-001-R1',
    'ADR-BP04-002-R1',
    'ADR-BP04-003-R1',
    'ADR-BP04-004-R1',
    'ADR-BP04-005-R1',
    'ADR-BP04-006-R1',
    'ADR-BP04-007-R1',
    'ADR-BP04-008-R1',
    'ADR-BP04-009-R1',
    'ADR-BP02R3-001-R1',
    'ADR-BP02R3-002-R1',
    'ADR-BP02R3-003-R1',
    'ADR-BP02R3-004-R1',
    'ADR-BP05-001-R1', 'ADR-BP05-002-R1', 'ADR-BP05-003-R1', 'ADR-BP05-004-R1',
    'ADR-BP00-009-R1', 'ADR-BP01-009-R1',
    'ADR-BP01-010-R1', 'ADR-BP04-010-R1',
    'ADR-BP03-004-R1', 'ADR-BP04-011-R1',
)
REPLACEMENTS = (
    ('ADR-BP03-001-R2', 'ADR-BP03-001-R3'),
    ('ADR-BP03R2-001-R1', 'ADR-BP03R2-001-R2'),
)
REPLACEMENT_BY_TARGET = dict(REPLACEMENTS)
ADR_IDENTITIES = tuple(REPLACEMENT_BY_TARGET.get(identity, identity) for identity in INHERITED_IDENTITIES)
TICK = chr(96)
DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}\Z")
IDENTITY_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,199}\Z")
ADR_ROW_RE = re.compile(
    r"\| "
    + re.escape(TICK)
    + r"([^"
    + re.escape(TICK)
    + r"]+)"
    + re.escape(TICK)
    + r" \| "
    + re.escape(TICK)
    + r"veronica-adr-c14n-v2"
    + re.escape(TICK)
    + r" \| "
    + re.escape(TICK)
    + r"(sha256:[0-9a-f]{64})"
    + re.escape(TICK)
    + r" \|\n\Z"
)
REPLACEMENT_ROW_RE = re.compile(
    r"\| "
    + re.escape(TICK)
    + r"([^"
    + re.escape(TICK)
    + r"]+)"
    + re.escape(TICK)
    + r" \| "
    + re.escape(TICK)
    + r"(sha256:[0-9a-f]{64})"
    + re.escape(TICK)
    + r" \| "
    + re.escape(TICK)
    + r"([^"
    + re.escape(TICK)
    + r"]+)"
    + re.escape(TICK)
    + r" \| "
    + re.escape(TICK)
    + r"(sha256:[0-9a-f]{64})"
    + re.escape(TICK)
    + r" \|\n\Z"
)
ADR_MARKER_RE = re.compile(
    r"<!-- ADR-CANONICAL-(START|END):([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) -->\n\Z"
)
ACCEPTANCE_ADR_RE = re.compile(
    r"adr_decision_revision: ([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) "
    r"(sha256:[0-9a-f]{64})\Z"
)
LIFECYCLE_FIELD_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9_])(?:status|lifecycle_status|decision_status)"
    r"[^A-Za-z0-9_\r\n]{0,16}:"
)
ADR_IDENTITY_FIELD_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9_])Decision[^A-Za-z0-9_\r\n]{1,16}Revision"
    r"[^A-Za-z0-9_\r\n]{1,16}identity[^A-Za-z0-9_\r\n]{0,16}:"
    r"[^A-Za-z0-9_\r\n]{0,16}`([^`\n]+)`"
)


def governance_shadow(text: str) -> str:
    """Remove inline control/format insertions only for governance-field detection."""
    return "\n".join(
        "".join(
            character
            for character in line
            if unicodedata.category(character) not in {"Cc", "Cf"}
        )
        for line in text.split("\n")
    )


class VerificationError(Exception):
    pass


@dataclass(frozen=True)
class Metadata:
    revision_id: str
    declared_digest: str
    members: tuple[str, ...]
    metadata_start: int
    metadata_end: int


@dataclass(frozen=True)
class Adr:
    identity: str
    digest: str


def fail(message: str) -> None:
    raise VerificationError(message)


def checked_bytes(path: Path, label: str) -> bytes:
    try:
        data = path.read_bytes()
    except OSError as exc:
        fail(f"{label}: cannot read {path}: {exc}")
    if not data:
        fail(f"{label}: empty input")
    if data.startswith(b"\xef\xbb\xbf") or b"\r" in data:
        fail(f"{label}: UTF-8 BOM and CR bytes are forbidden")
    try:
        data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        fail(f"{label}: invalid UTF-8: {exc}")
    if not data.endswith(b"\n") or data.endswith(b"\n\n"):
        fail(f"{label}: requires exactly one final LF")
    return data


def safe_relative_path(value: str, label: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if (
        not value
        or "\\" in value
        or "\x00" in value
        or "//" in value
        or path.is_absolute()
        or str(path) != value
        or any(part in ("", ".", "..") for part in path.parts)
    ):
        fail(f"{label}: invalid repository-relative path {value!r}")
    return path


def exact_path(root: Path, relative: str, label: str, final_is_dir: bool) -> Path:
    parts = safe_relative_path(relative, label).parts
    path = root
    for index, part in enumerate(parts):
        path = path / part
        try:
            mode = path.lstat().st_mode
        except OSError as exc:
            fail(f"{label}: cannot resolve {relative}: {exc}")
        if stat.S_ISLNK(mode):
            fail(f"{label}: symlink path component is forbidden")
        if index == len(parts) - 1:
            valid = stat.S_ISDIR(mode) if final_is_dir else stat.S_ISREG(mode)
            if not valid:
                fail(f"{label}: unexpected final file type")
        elif not stat.S_ISDIR(mode):
            fail(f"{label}: non-directory path component")
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        fail(f"{label}: cannot resolve {relative}: {exc}")
    if os.path.commonpath((str(root), str(resolved))) != str(root):
        fail(f"{label}: path escapes selected root")
    return resolved


def unique_region(data: bytes, start_text: str, end_text: str, label: str) -> tuple[int, int]:
    start = start_text.encode("ascii")
    end = end_text.encode("ascii")
    if data.count(start) != 1 or data.count(end) != 1:
        fail(f"{label}: markers must each occur exactly once")
    start_at = data.index(start) + len(start)
    end_at = data.index(end)
    if start_at >= end_at:
        fail(f"{label}: invalid marker order")
    return start_at, end_at


def parse_metadata(readme: bytes) -> Metadata:
    start_at, end_at = unique_region(readme, METADATA_START, METADATA_END, "metadata")
    block = readme[start_at:end_at]
    if not block.startswith(b"\x60\x60\x60yaml\n") or not block.endswith(b"\x60\x60\x60\n"):
        fail("metadata: expected exact YAML fence")
    lines = block[len(b"\x60\x60\x60yaml\n") : -len(b"\x60\x60\x60\n")].decode().splitlines()
    fixed = (
        ("metadata_version", METADATA_VERSION),
        ("revision_id", REVISION_ID),
        ("canonicalization", CANONICALIZATION),
        ("physical_representation", "standalone_snapshot"),
        ("digest_algorithm", "sha-256"),
        ("canonical_package_path", CANONICAL_PACKAGE_PATH),
    )
    if len(lines) != len(fixed) + 2 + len(MEMBER_FILENAMES):
        fail("metadata: unexpected field count")
    values: dict[str, str] = {}
    for index, (key, expected) in enumerate(fixed):
        prefix = f"{key}: "
        if not lines[index].startswith(prefix):
            fail(f"metadata: expected {key}")
        value = lines[index][len(prefix) :]
        if expected is not None and value != expected:
            fail(f"metadata: expected {key}: {expected}")
        values[key] = value
    revision_id = values["revision_id"]
    if not IDENTITY_RE.fullmatch(revision_id):
        fail("metadata: invalid revision_id")
    digest_line = lines[len(fixed)]
    if not digest_line.startswith("declared_digest: "):
        fail("metadata: expected declared_digest")
    declared_digest = digest_line.removeprefix("declared_digest: ")
    if not DIGEST_RE.fullmatch(declared_digest):
        fail("metadata: invalid declared_digest")
    member_header = len(fixed) + 1
    if lines[member_header] != "canonical_members:":
        fail("metadata: expected canonical_members")
    declared_members = tuple(line.removeprefix("  - ") for line in lines[member_header + 1 :])
    if any(not line.startswith("  - ") for line in lines[member_header + 1 :]):
        fail("metadata: invalid canonical member declaration")
    expected_members = tuple(f"{CANONICAL_PACKAGE_PATH}/{name}" for name in MEMBER_FILENAMES)
    if declared_members != expected_members:
        fail("metadata: canonical members differ from selected package boundary")
    if len(set(declared_members)) != len(declared_members):
        fail("metadata: duplicate canonical member")
    for member in declared_members:
        safe_relative_path(member, "metadata")
    return Metadata(revision_id, declared_digest, declared_members, start_at, end_at)


def canonical_readme(readme: bytes, metadata: Metadata) -> bytes:
    region = readme[metadata.metadata_start : metadata.metadata_end]
    declaration = f"declared_digest: {metadata.declared_digest}\n".encode("ascii")
    if region.count(declaration) != 1:
        fail("metadata: declared_digest must occur exactly once")
    return readme[: metadata.metadata_start] + region.replace(
        declaration, b"declared_digest: SELF_REFERENCE_EXCLUDED\n", 1
    ) + readme[metadata.metadata_end :]


def digest_adr(payload: bytes) -> str:
    stream = (
        ADR_CANONICALIZATION.encode("ascii")
        + b"\0"
        + str(len(payload)).encode("ascii")
        + b"\0"
        + payload
    )
    return "sha256:" + hashlib.sha256(stream).hexdigest()


def parse_declaration_block(
    lines: list[bytes],
    index: int,
    start: str,
    end: str,
    header: bytes,
    separator: bytes,
    row_re: re.Pattern[str],
    label: str,
) -> tuple[list[tuple[str, ...]], int]:
    if index >= len(lines) or lines[index] != start.encode("ascii"):
        fail(f"{label}: missing or misplaced start marker")
    index += 1
    if index + 1 >= len(lines) or lines[index] != header or lines[index + 1] != separator:
        fail(f"{label}: invalid fixed table header")
    index += 2
    rows: list[tuple[str, ...]] = []
    while index < len(lines) and lines[index] != end.encode("ascii"):
        try:
            decoded = lines[index].decode("ascii")
        except UnicodeDecodeError:
            fail(f"{label}: declaration row is not ASCII")
        match = row_re.fullmatch(decoded)
        if not match:
            fail(f"{label}: invalid declaration row")
        rows.append(match.groups())
        index += 1
    if index >= len(lines):
        fail(f"{label}: missing end marker")
    return rows, index + 1


def parse_adrs(decisions: bytes) -> tuple[Adr, ...]:
    lines = decisions.splitlines(keepends=True)
    inherited, index = parse_declaration_block(
        lines,
        0,
        ADR_INHERITED_START,
        ADR_INHERITED_END,
        b"| Decision Revision identity | Canonicalization | Declared Digest |\n",
        b"|---|---|---|\n",
        ADR_ROW_RE,
        "inherited ADR declarations",
    )
    effective, index = parse_declaration_block(
        lines,
        index,
        ADR_EFFECTIVE_START,
        ADR_EFFECTIVE_END,
        b"| Decision Revision identity | Canonicalization | Declared Digest |\n",
        b"|---|---|---|\n",
        ADR_ROW_RE,
        "effective ADR declarations",
    )
    replacements, index = parse_declaration_block(
        lines,
        index,
        ADR_REPLACEMENTS_START,
        ADR_REPLACEMENTS_END,
        b"| Replacement identity | Replacement Digest | Target identity | Target Digest |\n",
        b"|---|---|---|---|\n",
        REPLACEMENT_ROW_RE,
        "ADR replacements",
    )
    if tuple(row[0] for row in inherited) != INHERITED_IDENTITIES:
        fail("inherited ADR declarations: identities are missing, extra, duplicate, or reordered")
    if tuple(row[0] for row in effective) != ADR_IDENTITIES:
        fail("effective ADR declarations: identities are missing, extra, duplicate, or reordered")
    inherited_digests = dict(inherited)
    effective_digests = dict(effective)
    expected_replacements = tuple(
        (replacement, effective_digests[replacement], target, inherited_digests[target])
        for target, replacement in REPLACEMENTS
    )
    if tuple(replacements) != expected_replacements:
        fail("ADR replacements: exact two explicit r31 in-place replacements and both Digests required")
    expected_effective = tuple(
        (REPLACEMENT_BY_TARGET[identity], effective_digests[REPLACEMENT_BY_TARGET[identity]])
        if identity in REPLACEMENT_BY_TARGET else (identity, digest)
        for identity, digest in inherited
    )
    if tuple(effective) != expected_effective:
        fail("ADR declarations: unchanged inherited entries or replacement position differ")

    payloads: dict[str, bytes] = {}
    for identity in ADR_IDENTITIES:
        start = f"<!-- ADR-CANONICAL-START:{identity} -->\n".encode("ascii")
        end = f"<!-- ADR-CANONICAL-END:{identity} -->\n".encode("ascii")
        if index >= len(lines) or lines[index] != start:
            fail("ADR payloads: missing, duplicate, reordered, or malformed start marker")
        index += 1
        begin = index
        while index < len(lines) and lines[index] != end:
            if lines[index].startswith(b"<!-- ADR-CANONICAL-"):
                fail("ADR payloads: nested or malformed marker")
            index += 1
        if index >= len(lines):
            fail("ADR payloads: unmatched end marker")
        payload = b"".join(lines[begin:index])
        heading, separator, _ = payload.partition(b"\n")
        if (
            separator != b"\n"
            or not heading.startswith(b"## ")
            or not heading[3:]
            or not payload.endswith(b"\n")
            or payload.endswith(b"\n\n")
        ):
            fail("ADR payload: requires a nonempty descriptive heading and exactly one final LF")
        decoded_payload = payload.decode("utf-8")
        governance_payload = governance_shadow(decoded_payload)
        identity_fields = ADR_IDENTITY_FIELD_RE.findall(governance_payload)
        if len(identity_fields) != 1 or identity_fields[0] != identity:
            fail("ADR payload: identity must occur exactly once")
        if LIFECYCLE_FIELD_RE.search(governance_payload):
            fail("ADR payload: lifecycle status fields are forbidden")
        payloads[identity] = payload
        index += 1
    if index != len(lines):
        fail("ADR payloads: bytes occur after the final payload pair")

    declared = {identity: digest for identity, digest in effective}
    for identity, digest in inherited:
        if identity not in REPLACEMENT_BY_TARGET and declared[identity] != digest:
            fail("ADR declarations: inherited Digest differs from effective Digest")
    result: list[Adr] = []
    for identity in ADR_IDENTITIES:
        computed = digest_adr(payloads[identity])
        if computed != declared[identity]:
            fail(f"ADR {identity}: declared Digest does not match canonical payload")
        result.append(Adr(identity, computed))
    return tuple(result)


def digest_blueprint(members: tuple[tuple[str, bytes], ...]) -> str:
    stream = bytearray(CANONICALIZATION.encode("ascii") + b"\0")
    for value in (METADATA_VERSION, CANONICALIZATION, REVISION_ID):
        encoded = value.encode("ascii")
        stream.extend(str(len(encoded)).encode("ascii") + b"\0" + encoded + b"\0")
    stream.extend(str(len(members)).encode("ascii") + b"\0")
    for relative, data in members:
        key = relative.encode("utf-8")
        stream.extend(str(len(key)).encode("ascii") + b"\0" + key + b"\0")
        stream.extend(str(len(data)).encode("ascii") + b"\0" + data + b"\0")
    return "sha256:" + hashlib.sha256(stream).hexdigest()


def parse_record(record: bytes, revision_id: str, digest: str, adrs: tuple[Adr, ...]) -> tuple[str, str, str]:
    lines = record[:-1].decode().split("\n")
    if len(lines) != 7 + len(adrs):
        fail("AcceptanceRecord: unexpected field count")
    if (
        lines[0] != "acceptance_record_version: veronica-blueprint-acceptance-v1"
        or lines[2] != "decision: accepted"
        or lines[4] != f"blueprint_revision_id: {revision_id}"
        or lines[5] != f"blueprint_digest: {digest}"
    ):
        fail("AcceptanceRecord: fixed fields do not bind selected snapshot")
    if not lines[1].startswith("acceptance_record_id: ") or not lines[3].startswith("authority_id: "):
        fail("AcceptanceRecord: malformed identity fields")
    record_id = lines[1].removeprefix("acceptance_record_id: ")
    authority_id = lines[3].removeprefix("authority_id: ")
    if not IDENTITY_RE.fullmatch(record_id) or not IDENTITY_RE.fullmatch(authority_id):
        fail("AcceptanceRecord: invalid identity")
    bindings: list[tuple[str, str]] = []
    for line in lines[6 : 6 + len(adrs)]:
        match = ACCEPTANCE_ADR_RE.fullmatch(line)
        if not match:
            fail("AcceptanceRecord: invalid ADR binding")
        bindings.append(match.groups())
    expected = [(adr.identity, adr.digest) for adr in adrs]
    if bindings != expected:
        fail("AcceptanceRecord: ADR bindings are missing, extra, duplicate, reordered, or mismatched")
    declared_line = lines[6 + len(adrs)]
    if not declared_line.startswith("declared_record_digest: "):
        fail("AcceptanceRecord: missing declared record Digest")
    declared_digest = declared_line.removeprefix("declared_record_digest: ")
    if not DIGEST_RE.fullmatch(declared_digest):
        fail("AcceptanceRecord: invalid declared record Digest")
    declaration = f"declared_record_digest: {declared_digest}\n".encode("ascii")
    if record.count(declaration) != 1:
        fail("AcceptanceRecord: declared record Digest must occur exactly once")
    canonical = record.replace(declaration, b"declared_record_digest: SELF_REFERENCE_EXCLUDED\n", 1)
    stream = (
        ACCEPTANCE_CANONICALIZATION.encode("ascii")
        + b"\0"
        + str(len(canonical)).encode("ascii")
        + b"\0"
        + canonical
    )
    computed = "sha256:" + hashlib.sha256(stream).hexdigest()
    if computed != declared_digest:
        fail("AcceptanceRecord: declared record Digest does not match canonical bytes")
    return authority_id, record_id, computed


def verify_candidate(args: argparse.Namespace) -> tuple[Metadata, tuple[Adr, ...], str]:
    root = Path(args.root).resolve(strict=True)
    if not root.is_dir():
        fail("root: expected directory")
    package = exact_path(root, CANONICAL_PACKAGE_PATH, "canonical package", True)
    acceptance_path = package / "ACCEPTANCE_RECORD"
    if not args.require_accepted and (acceptance_path.exists() or acceptance_path.is_symlink()):
        fail("candidate: AcceptanceRecord is outside the B1 writer set")
    readme_relative = f"{CANONICAL_PACKAGE_PATH}/README.md"
    readme = checked_bytes(exact_path(root, readme_relative, "README", False), "README")
    if LIFECYCLE_FIELD_RE.search(governance_shadow(readme.decode("utf-8"))):
        fail("README: lifecycle status fields are forbidden")
    metadata = parse_metadata(readme)
    if args.expected_revision_id != metadata.revision_id:
        fail("selected tuple: expected revision identity does not match metadata")
    if args.expected_blueprint_digest != metadata.declared_digest:
        fail("selected tuple: expected Blueprint Digest does not match metadata")

    members: list[tuple[str, bytes]] = []
    decisions: bytes | None = None
    for member in metadata.members:
        data = checked_bytes(exact_path(root, member, member, False), member)
        if LIFECYCLE_FIELD_RE.search(governance_shadow(data.decode("utf-8"))):
            fail(f"{member}: lifecycle status fields are forbidden")
        if member == readme_relative:
            data = canonical_readme(data, metadata)
        if member.endswith("/DECISIONS.md"):
            decisions = checked_bytes(exact_path(root, member, "DECISIONS", False), "DECISIONS")
        members.append((member, data))
    if decisions is None:
        fail("metadata: missing DECISIONS.md")
    adrs = parse_adrs(decisions)
    computed = digest_blueprint(tuple(members))
    if computed != metadata.declared_digest:
        fail("Blueprint: declared Digest does not match canonical members")
    return metadata, adrs, computed


def candidate_args(root: Path, digest: str) -> argparse.Namespace:
    return argparse.Namespace(
        root=str(root),
        expected_revision_id=REVISION_ID,
        expected_blueprint_digest=digest,
        require_accepted=False,
        trusted_authority_id=None,
        trusted_record_id=None,
        trusted_record_digest=None,
        self_test=False,
    )


def expect_failure(action: object, label: str) -> None:
    try:
        action()
    except VerificationError:
        return
    fail(f"self-test: {label} unexpectedly verified")


def copy_export(source_root: Path, destination_root: Path) -> Path:
    source = exact_path(source_root, CANONICAL_PACKAGE_PATH, "self-test source", True)
    destination = destination_root.joinpath(*safe_relative_path(CANONICAL_PACKAGE_PATH, "self-test destination").parts)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, symlinks=True)
    if destination_root.joinpath(".git").exists():
        fail("self-test: no-Git export unexpectedly contains Git data")
    return destination


def refresh_declared_blueprint_digest(root: Path) -> str:
    root = root.resolve(strict=True)
    readme_relative = f"{CANONICAL_PACKAGE_PATH}/README.md"
    readme_path = exact_path(root, readme_relative, "fixture README", False)
    readme = checked_bytes(readme_path, "fixture README")
    metadata = parse_metadata(readme)
    members: list[tuple[str, bytes]] = []
    for member in metadata.members:
        data = checked_bytes(exact_path(root, member, "fixture member", False), "fixture member")
        if member == readme_relative:
            data = canonical_readme(data, metadata)
        members.append((member, data))
    replacement = digest_blueprint(tuple(members))
    readme_path.write_bytes(
        readme.replace(
            f"declared_digest: {metadata.declared_digest}\n".encode("ascii"),
            f"declared_digest: {replacement}\n".encode("ascii"),
            1,
        )
    )
    return replacement


def refresh_declared_adr_digest(decisions_path: Path, identity: str) -> str:
    data = decisions_path.read_bytes()
    start = f"<!-- ADR-CANONICAL-START:{identity} -->\n".encode("ascii")
    end = f"<!-- ADR-CANONICAL-END:{identity} -->\n".encode("ascii")
    if data.count(start) != 1 or data.count(end) != 1:
        fail("self-test ADR refresh: marker mismatch")
    begin = data.index(start) + len(start)
    finish = data.index(end, begin)
    digest = digest_adr(data[begin:finish])
    pattern = re.compile(
        rb"(\| `"
        + re.escape(identity.encode("ascii"))
        + rb"` \| `veronica-adr-c14n-v2` \| `)sha256:[0-9a-f]{64}(` \|\n)"
    )
    updated, count = pattern.subn(rb"\g<1>" + digest.encode("ascii") + rb"\g<2>", data)
    expected = 2 if identity in INHERITED_IDENTITIES else 1
    if count != expected:
        fail("self-test ADR refresh: declaration mismatch")
    for target, replacement in REPLACEMENTS:
        if identity != replacement:
            continue
        replacement_pattern = re.compile(
            rb"(\| `" + re.escape(replacement.encode("ascii"))
            + rb"` \| `)sha256:[0-9a-f]{64}(` \| `"
            + re.escape(target.encode("ascii")) + rb"` \| `sha256:[0-9a-f]{64}` \|\n)"
        )
        updated, count = replacement_pattern.subn(rb"\g<1>" + digest.encode("ascii") + rb"\g<2>", updated)
        if count != 1:
            fail("self-test ADR refresh: replacement binding mismatch")
    decisions_path.write_bytes(updated)
    return digest


def run_self_test(args: argparse.Namespace) -> None:
    source_root = Path(args.root).resolve(strict=True)
    metadata, adrs, digest = verify_candidate(args)
    if digest != metadata.declared_digest:
        fail("self-test: selected package Digest drifted")
    with tempfile.TemporaryDirectory(prefix="veronica-r31-") as temporary:
        temporary_root = Path(temporary)

        good_root = temporary_root / "good-export"
        copy_export(source_root, good_root)
        verify_candidate(candidate_args(good_root, digest))

        expect_failure(
            lambda: verify_candidate(
                argparse.Namespace(
                    **{
                        **vars(candidate_args(good_root, digest)),
                        "expected_blueprint_digest": "sha256:" + "0" * 64,
                    }
                )
            ),
            "wrong selected Digest",
        )
        expect_failure(
            lambda: verify_candidate(
                argparse.Namespace(
                    **{
                        **vars(candidate_args(good_root, digest)),
                        "expected_revision_id": "veronica-blueprint-kernel-v1-revision-0008",
                    }
                )
            ),
            "wrong selected identity",
        )

        malformed_root = temporary_root / "malformed-metadata"
        malformed_package = copy_export(source_root, malformed_root)
        malformed_readme = malformed_package / "README.md"
        malformed_readme.write_bytes(
            malformed_readme.read_bytes().replace(
                METADATA_VERSION.encode("ascii"), b"unknown-metadata-v1", 1
            )
        )
        expect_failure(lambda: verify_candidate(candidate_args(malformed_root, digest)), "unknown metadata protocol")

        grammar_root = temporary_root / "grammar"
        grammar_package = copy_export(source_root, grammar_root)
        decisions = grammar_package / "DECISIONS.md"
        decisions.write_bytes(
            decisions.read_bytes().replace(
                ADR_INHERITED_START.encode("ascii"), ADR_INHERITED_START.encode("ascii") + b"\n", 1
            )
        )
        expect_failure(lambda: verify_candidate(candidate_args(grammar_root, digest)), "intervening ADR grammar byte")

        empty_heading_root = temporary_root / "empty-heading"
        empty_heading_package = copy_export(source_root, empty_heading_root)
        decisions = empty_heading_package / "DECISIONS.md"
        decisions.write_bytes(
            decisions.read_bytes().replace(
                b"## ADR-BP00-001: Product-scoped Tenant lineage\n", b"## \n", 1
            )
        )
        expect_failure(lambda: verify_candidate(candidate_args(empty_heading_root, digest)), "empty descriptive heading")

        lifecycle_variants = (
            b"- Status: accepted\n",
            b"  Status: accepted\n",
            b"* Status: accepted\n",
            b"> Status: accepted\n",
            b"1. Status: accepted\n",
            b"- Status : accepted\n",
            b"-  Status: accepted\n",
            b"\tStatus: accepted\n",
            b"# Status: accepted\n",
            b"## Status: accepted\n",
            b"-Status: accepted\n",
            b"*Status: accepted\n",
            b"+Status: accepted\n",
            b"\xc2\xa0Status: accepted\n",
            "\u2003Status: accepted\n".encode("utf-8"),
            "Status\u200b: accepted\n".encode("utf-8"),
            "Status\ufeff: accepted\n".encode("utf-8"),
            "Status\u200c: accepted\n".encode("utf-8"),
            "Status\u200d: accepted\n".encode("utf-8"),
            "Status\u2060: accepted\n".encode("utf-8"),
            "Sta\u200btus: accepted\n".encode("utf-8"),
            "Sta\ufefftus: accepted\n".encode("utf-8"),
            "Sta\u200ctus: accepted\n".encode("utf-8"),
            "Sta\u200dtus: accepted\n".encode("utf-8"),
            "Sta\u2060tus: accepted\n".encode("utf-8"),
            b"[x] Status: accepted\n",
            b"`Status:` accepted\n",
        )
        for variant_index, variant in enumerate(lifecycle_variants):
            lifecycle_root = temporary_root / f"lifecycle-field-{variant_index}"
            lifecycle_package = copy_export(source_root, lifecycle_root)
            decisions = lifecycle_package / "DECISIONS.md"
            decisions.write_bytes(
                decisions.read_bytes().replace(
                    b"<!-- ADR-CANONICAL-END:ADR-BP00-001-R2 -->\n",
                    variant + b"<!-- ADR-CANONICAL-END:ADR-BP00-001-R2 -->\n",
                    1,
                )
            )
            refresh_declared_adr_digest(decisions, "ADR-BP00-001-R2")
            fixture_digest = refresh_declared_blueprint_digest(lifecycle_root)
            expect_failure(
                lambda root=lifecycle_root, selected=fixture_digest: verify_candidate(
                    candidate_args(root, selected)
                ),
                "ADR lifecycle Status field variant",
            )

        hidden_format_characters = ("\u200b", "\ufeff", "\u200c", "\u200d", "\u2060")
        for member_name in ("README.md", "06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md"):
            for variant_index, character in enumerate(hidden_format_characters):
                member_root = temporary_root / f"member-lifecycle-{member_name[:2]}-{variant_index}"
                member_package = copy_export(source_root, member_root)
                member = member_package / member_name
                attack = f"Sta{character}tus: accepted\n".encode("utf-8")
                member.write_bytes(member.read_bytes().replace(b"\n", b"\n" + attack, 1))
                fixture_digest = refresh_declared_blueprint_digest(member_root)
                expect_failure(
                    lambda root=member_root, selected=fixture_digest: verify_candidate(
                        candidate_args(root, selected)
                    ),
                    "canonical member hidden lifecycle field",
                )

        identity_field_root = temporary_root / "identity-field"
        identity_field_package = copy_export(source_root, identity_field_root)
        decisions = identity_field_package / "DECISIONS.md"
        original = decisions.read_bytes()
        start = b"<!-- ADR-CANONICAL-START:ADR-BP00-001-R2 -->\n"
        end = b"<!-- ADR-CANONICAL-END:ADR-BP00-001-R2 -->\n"
        old_payload = original[original.index(start) + len(start) : original.index(end)]
        changed = original.replace(
            b"- Decision Revision identity: `ADR-BP00-001-R2`\n",
            b"- Decision Revision identity: `ADR-BP00-002-R2`\n",
            1,
        )
        new_payload = changed[changed.index(start) + len(start) : changed.index(end)]
        changed = changed.replace(
            digest_adr(old_payload).encode("ascii"), digest_adr(new_payload).encode("ascii")
        )
        decisions.write_bytes(changed)
        fixture_digest = refresh_declared_blueprint_digest(identity_field_root)
        expect_failure(
            lambda: verify_candidate(candidate_args(identity_field_root, fixture_digest)),
            "marker and identity-field mismatch",
        )

        identity_variants = (
            b"  - Decision Revision identity: `ADR-BP00-002-R2`\n",
            b"* Decision Revision identity: `ADR-BP00-002-R2`\n",
            b"> Decision Revision identity: `ADR-BP00-002-R2`\n",
            b"1. Decision Revision identity: `ADR-BP00-002-R2`\n",
            b"-Decision Revision identity: `ADR-BP00-002-R2`\n",
            b"Decision Revision identity: `ADR-BP00-002-R2`\n",
            b"- Decision Revision identity : `ADR-BP00-002-R2`\n",
            b"\t- Decision Revision identity: `ADR-BP00-002-R2`\n",
            "Decision\u2003Revision\u2003identity\u2003: `ADR-BP00-002-R2`\n".encode(
                "utf-8"
            ),
            "Deci\u200bsion Revision identity: `ADR-BP00-002-R2`\n".encode("utf-8"),
            "Deci\ufeffsion Revision identity: `ADR-BP00-002-R2`\n".encode("utf-8"),
            "Deci\u200csion Revision identity: `ADR-BP00-002-R2`\n".encode("utf-8"),
            "Deci\u200dsion Revision identity: `ADR-BP00-002-R2`\n".encode("utf-8"),
            "Deci\u2060sion Revision identity: `ADR-BP00-002-R2`\n".encode("utf-8"),
        )
        for variant_index, variant in enumerate(identity_variants):
            foreign_identity_root = temporary_root / f"foreign-identity-field-{variant_index}"
            foreign_identity_package = copy_export(source_root, foreign_identity_root)
            decisions = foreign_identity_package / "DECISIONS.md"
            decisions.write_bytes(
                decisions.read_bytes().replace(
                    b"- Decision Revision identity: `ADR-BP00-001-R2`\n",
                    b"- Decision Revision identity: `ADR-BP00-001-R2`\n" + variant,
                    1,
                )
            )
            refresh_declared_adr_digest(decisions, "ADR-BP00-001-R2")
            fixture_digest = refresh_declared_blueprint_digest(foreign_identity_root)
            expect_failure(
                lambda root=foreign_identity_root, selected=fixture_digest: verify_candidate(
                    candidate_args(root, selected)
                ),
                "foreign ADR identity field variant",
            )

        unicode_control_root = temporary_root / "non-governance-unicode-tab"
        unicode_control_package = copy_export(source_root, unicode_control_root)
        decisions = unicode_control_package / "DECISIONS.md"
        data = decisions.read_bytes()
        start = b"<!-- ADR-CANONICAL-START:ADR-BP00-001-R2 -->\n"
        end = b"<!-- ADR-CANONICAL-END:ADR-BP00-001-R2 -->\n"
        old_payload = data[data.index(start) + len(start) : data.index(end)]
        data = data.replace(end, "Context note: caf\u00e9\tvalue\n".encode("utf-8") + end, 1)
        new_payload = data[data.index(start) + len(start) : data.index(end)]
        data = data.replace(
            digest_adr(old_payload).encode("ascii"), digest_adr(new_payload).encode("ascii"), 2
        )
        decisions.write_bytes(data)
        fixture_digest = refresh_declared_blueprint_digest(unicode_control_root)
        verify_candidate(candidate_args(unicode_control_root, fixture_digest))

        marker_root = temporary_root / "start-marker"
        marker_package = copy_export(source_root, marker_root)
        decisions = marker_package / "DECISIONS.md"
        decisions.write_bytes(
            decisions.read_bytes().replace(
                b"<!-- ADR-CANONICAL-START:ADR-BP00-001-R2 -->\n",
                b"<!-- ADR-CANONICAL-START:ADR-BP00-001-R3 -->\n",
                1,
            )
        )
        fixture_digest = refresh_declared_blueprint_digest(marker_root)
        expect_failure(
            lambda: verify_candidate(candidate_args(marker_root, fixture_digest)),
            "start marker identity mismatch",
        )

        end_marker_root = temporary_root / "end-marker"
        end_marker_package = copy_export(source_root, end_marker_root)
        decisions = end_marker_package / "DECISIONS.md"
        decisions.write_bytes(
            decisions.read_bytes().replace(
                b"<!-- ADR-CANONICAL-END:ADR-BP00-001-R2 -->\n",
                b"<!-- ADR-CANONICAL-END:ADR-BP00-001-R3 -->\n",
                1,
            )
        )
        fixture_digest = refresh_declared_blueprint_digest(end_marker_root)
        expect_failure(
            lambda: verify_candidate(candidate_args(end_marker_root, fixture_digest)),
            "end marker identity mismatch",
        )

        declaration_root = temporary_root / "effective-declaration"
        declaration_package = copy_export(source_root, declaration_root)
        decisions = declaration_package / "DECISIONS.md"
        data = decisions.read_bytes()
        before, marker, effective = data.partition(ADR_EFFECTIVE_START.encode("ascii"))
        if not marker:
            fail("self-test: missing effective ADR declaration block")
        decisions.write_bytes(
            before
            + marker
            + effective.replace(
                b"| `ADR-BP00-001-R2` | `veronica-adr-c14n-v2` |",
                b"| `ADR-BP00-001-R3` | `veronica-adr-c14n-v2` |",
                1,
            )
        )
        fixture_digest = refresh_declared_blueprint_digest(declaration_root)
        expect_failure(
            lambda: verify_candidate(candidate_args(declaration_root, fixture_digest)),
            "effective declaration identity mismatch",
        )

        missing_member_root = temporary_root / "missing-member"
        missing_member_package = copy_export(source_root, missing_member_root)
        (missing_member_package / "00_ARCHITECTURE_BASELINE.md").unlink()
        expect_failure(lambda: verify_candidate(candidate_args(missing_member_root, digest)), "missing canonical member")

        reordered_root = temporary_root / "reordered-members"
        reordered_package = copy_export(source_root, reordered_root)
        readme = reordered_package / "README.md"
        data = readme.read_bytes()
        first = f"  - {CANONICAL_PACKAGE_PATH}/00_ARCHITECTURE_BASELINE.md\n".encode("ascii")
        second = f"  - {CANONICAL_PACKAGE_PATH}/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md\n".encode("ascii")
        readme.write_bytes(data.replace(first + second, second + first, 1))
        expect_failure(lambda: verify_candidate(candidate_args(reordered_root, digest)), "reordered canonical members")

        changed_adr_root = temporary_root / "changed-adr"
        changed_adr_package = copy_export(source_root, changed_adr_root)
        decisions = changed_adr_package / "DECISIONS.md"
        decisions.write_bytes(
            decisions.read_bytes().replace(
                b"Generic standalone successor snapshot protocol",
                b"Generic standalone successor snapshot boundary",
                1,
            )
        )
        expect_failure(lambda: verify_candidate(candidate_args(changed_adr_root, digest)), "changed ADR payload")

        symlink_root = temporary_root / "symlink-member"
        symlink_package = copy_export(source_root, symlink_root)
        baseline = symlink_package / "00_ARCHITECTURE_BASELINE.md"
        baseline.unlink()
        baseline.symlink_to("README.md")
        expect_failure(lambda: verify_candidate(candidate_args(symlink_root, digest)), "symlinked canonical member")

        replacement_root = temporary_root / "replacement"
        replacement_package = copy_export(source_root, replacement_root)
        decisions = replacement_package / "DECISIONS.md"
        replacement = (
            b"| `ADR-BP00-008-R3` | `sha256:6bcf04547365b54c0def81cb03c2d3060cd133a4079a9589fa834f643d5d1428` | "
            b"`ADR-BP00-007-R2` | `sha256:d57ba0e2047a7e52c42563971815a69ed44410efb24cccb39b5f3083cd61e3df` |\n"
        )
        decisions.write_bytes(
            decisions.read_bytes().replace(
                ADR_REPLACEMENTS_END.encode("ascii"), replacement + ADR_REPLACEMENTS_END.encode("ascii"), 1
            )
        )
        selected = refresh_declared_blueprint_digest(replacement_root)
        expect_failure(lambda: verify_candidate(candidate_args(replacement_root, selected)), "extra unrelated r31 replacement")

        # Recompute each outer Digest so these attacks reach the ADR declaration
        # grammar and bindings instead of failing only the package checksum.
        source_decisions = checked_bytes(good_root / CANONICAL_PACKAGE_PATH / "DECISIONS.md", "fixture decisions")
        rows = tuple(
            line for line in source_decisions.splitlines(keepends=True)
            if REPLACEMENT_ROW_RE.fullmatch(line.decode("utf-8"))
        )
        if len(rows) != len(REPLACEMENTS):
            fail("self-test: exact replacement rows missing")
        for index, ((target, replacement), row) in enumerate(zip(REPLACEMENTS, rows)):
            match = REPLACEMENT_ROW_RE.fullmatch(row.decode("utf-8"))
            if match is None or match.group(1) != replacement or match.group(3) != target:
                fail("self-test: replacement row order or identity mismatch")
            replacement_digest, target_digest = match.group(2), match.group(4)
            attacks = (
                ("missing", b""),
                ("duplicate", row + row),
                ("wrong-target", row.replace(target.encode(), b"ADR-BP03-002-R1")),
                ("wrong-target-digest", row.replace(target_digest.encode(), b"sha256:" + b"0" * 64)),
                ("wrong-replacement-digest", row.replace(replacement_digest.encode(), b"sha256:" + b"0" * 64)),
                ("self-cycle", row.replace(target.encode(), replacement.encode())),
                ("obsolete-replacement", row.replace(replacement.encode(), target.encode())),
            )
            for label, changed_row in attacks:
                attack_root = temporary_root / f"r31-replacement-{index}-{label}"
                package = copy_export(source_root, attack_root)
                path = package / "DECISIONS.md"
                path.write_bytes(path.read_bytes().replace(row, changed_row, 1))
                selected = refresh_declared_blueprint_digest(attack_root)
                expect_failure(
                    lambda root=attack_root, digest=selected: verify_candidate(candidate_args(root, digest)),
                    f"r31 replacement {index} {label}",
                )

            for declaration_start, label, original, changed in (
                (ADR_INHERITED_START, "new inherited", target, replacement),
                (ADR_EFFECTIVE_START, "obsolete effective", replacement, target),
            ):
                mixed_root = temporary_root / f"r31-mixed-{index}-{label.replace(' ', '-')}"
                package = copy_export(source_root, mixed_root)
                path = package / "DECISIONS.md"
                before, marker, rest = path.read_bytes().partition(declaration_start.encode("ascii"))
                pattern = f"| `{original}` | `{ADR_CANONICALIZATION}`".encode("ascii")
                replacement_pattern = f"| `{changed}` | `{ADR_CANONICALIZATION}`".encode("ascii")
                if not marker or pattern not in rest:
                    fail("self-test: ADR declaration row missing")
                path.write_bytes(before + marker + rest.replace(pattern, replacement_pattern, 1))
                selected = refresh_declared_blueprint_digest(mixed_root)
                expect_failure(
                    lambda root=mixed_root, digest=selected: verify_candidate(candidate_args(root, digest)),
                    f"r31 replacement {index} {label}",
                )

            changed_root = temporary_root / f"r31-replacement-content-{index}"
            package = copy_export(source_root, changed_root)
            path = package / "DECISIONS.md"
            end = f"<!-- ADR-CANONICAL-END:{replacement} -->\n".encode("ascii")
            if path.read_bytes().count(end) != 1:
                fail("self-test: replacement payload end marker missing")
            path.write_bytes(path.read_bytes().replace(end, b"Transient fixture sentence.\n" + end, 1))
            refreshed = refresh_declared_adr_digest(path, replacement)
            selected = refresh_declared_blueprint_digest(changed_root)
            if refreshed == replacement_digest or selected == digest:
                fail("self-test: changed replacement content did not change both bindings")
            verify_candidate(candidate_args(changed_root, selected))

        paired_attacks = (
            ("order", rows[0] + rows[1], rows[1] + rows[0]),
            ("duplicate-target", rows[1], rows[1].replace(REPLACEMENTS[1][0].encode(), REPLACEMENTS[0][0].encode())),
            ("duplicate-replacement", rows[1], rows[1].replace(REPLACEMENTS[1][1].encode(), REPLACEMENTS[0][1].encode())),
            (
                "cross-cycle",
                rows[0] + rows[1],
                rows[0].replace(REPLACEMENTS[0][0].encode(), REPLACEMENTS[1][1].encode())
                + rows[1].replace(REPLACEMENTS[1][0].encode(), REPLACEMENTS[0][1].encode()),
            ),
        )
        for label, original, changed in paired_attacks:
            attack_root = temporary_root / ("r31-paired-replacement-" + label)
            package = copy_export(source_root, attack_root)
            path = package / "DECISIONS.md"
            if original not in path.read_bytes():
                fail("self-test: paired replacement rows not adjacent or missing")
            path.write_bytes(path.read_bytes().replace(original, changed, 1))
            selected = refresh_declared_blueprint_digest(attack_root)
            expect_failure(
                lambda root=attack_root, digest=selected: verify_candidate(candidate_args(root, digest)),
                "r31 paired replacement " + label,
            )

        acceptance_root = temporary_root / "acceptance-record"
        acceptance_package = copy_export(source_root, acceptance_root)
        (acceptance_package / "ACCEPTANCE_RECORD").write_bytes(b"candidate-only\n")
        expect_failure(
            lambda: verify_candidate(candidate_args(acceptance_root, digest)),
            "tracked AcceptanceRecord in B1 candidate",
        )

        accepted_root = temporary_root / "accepted-consumption"
        accepted_package = copy_export(source_root, accepted_root)
        record_lines = [
            "acceptance_record_version: veronica-blueprint-acceptance-v1\n",
            "acceptance_record_id: transient-r31-record\n",
            "decision: accepted\n",
            "authority_id: transient-r31-authority\n",
            f"blueprint_revision_id: {REVISION_ID}\n",
            f"blueprint_digest: {digest}\n",
        ]
        record_lines.extend(
            f"adr_decision_revision: {adr.identity} {adr.digest}\n" for adr in adrs
        )
        record_lines.append("declared_record_digest: sha256:" + "0" * 64 + "\n")
        record = "".join(record_lines).encode("ascii")
        declaration = b"declared_record_digest: sha256:" + b"0" * 64 + b"\n"
        canonical = record.replace(
            declaration, b"declared_record_digest: SELF_REFERENCE_EXCLUDED\n", 1
        )
        stream = (
            ACCEPTANCE_CANONICALIZATION.encode("ascii")
            + b"\0"
            + str(len(canonical)).encode("ascii")
            + b"\0"
            + canonical
        )
        record_digest = "sha256:" + hashlib.sha256(stream).hexdigest()
        record = record.replace(
            declaration,
            f"declared_record_digest: {record_digest}\n".encode("ascii"),
            1,
        )
        (accepted_package / "ACCEPTANCE_RECORD").write_bytes(record)
        accepted_args = argparse.Namespace(
            **{
                **vars(candidate_args(accepted_root, digest)),
                "require_accepted": True,
                "trusted_authority_id": "transient-r31-authority",
                "trusted_record_id": "transient-r31-record",
                "trusted_record_digest": record_digest,
            }
        )
        verify_candidate(accepted_args)
        authority, record_id, verified_record_digest = parse_record(
            record, REVISION_ID, digest, adrs
        )
        if (authority, record_id, verified_record_digest) != (
            "transient-r31-authority",
            "transient-r31-record",
            record_digest,
        ):
            fail("self-test: accepted-consumption binding did not round-trip")

        relocated_root = temporary_root / "relocated"
        relocated_package = copy_export(source_root, relocated_root)
        moved = relocated_root / "moved-package"
        shutil.move(str(relocated_package), moved)
        expect_failure(lambda: verify_candidate(candidate_args(relocated_root, digest)), "relocated canonical package")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify the explicit r31 standalone successor snapshot without Git or discovery."
    )
    parser.add_argument("--root", required=True)
    parser.add_argument("--expected-revision-id", required=True)
    parser.add_argument("--expected-blueprint-digest", required=True)
    parser.add_argument("--require-accepted", action="store_true")
    parser.add_argument("--trusted-authority-id")
    parser.add_argument("--trusted-record-id")
    parser.add_argument("--trusted-record-digest")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    try:
        if not IDENTITY_RE.fullmatch(args.expected_revision_id):
            fail("selected tuple: invalid expected revision identity")
        if args.expected_revision_id != REVISION_ID:
            fail("selected tuple: this verifier only resolves its exact revision identity")
        if not DIGEST_RE.fullmatch(args.expected_blueprint_digest):
            fail("selected tuple: invalid expected Blueprint Digest")
        trusted = (args.trusted_authority_id, args.trusted_record_id, args.trusted_record_digest)
        if args.require_accepted:
            if any(value is None for value in trusted):
                fail("accepted-consumption: complete external trusted tuple is required")
            if (
                not IDENTITY_RE.fullmatch(args.trusted_authority_id)
                or not IDENTITY_RE.fullmatch(args.trusted_record_id)
                or not DIGEST_RE.fullmatch(args.trusted_record_digest)
            ):
                fail("accepted-consumption: malformed external trusted tuple")
        elif any(value is not None for value in trusted):
            fail("trusted tuple arguments require --require-accepted")

        if args.self_test:
            if args.require_accepted:
                fail("self-test verifies candidate integrity only")
            run_self_test(args)
            print("SelfTest verified; transient no-Git fixtures only")
            return 0

        metadata, adrs, digest = verify_candidate(args)
        if not args.require_accepted:
            print("CandidateIntegrity verified; no acceptance claimed")
            print(f"BlueprintRevision: {metadata.revision_id}")
            print(f"BlueprintDigest: {digest}")
            print("ADR bindings:")
            for adr in adrs:
                print(f"  {adr.identity} {adr.digest}")
            return 0

        root = Path(args.root).resolve(strict=True)
        record = checked_bytes(
            exact_path(root, f"{CANONICAL_PACKAGE_PATH}/ACCEPTANCE_RECORD", "AcceptanceRecord", False),
            "AcceptanceRecord",
        )
        authority_id, record_id, record_digest = parse_record(
            record, metadata.revision_id, digest, adrs
        )
        if (
            authority_id != args.trusted_authority_id
            or record_id != args.trusted_record_id
            or record_digest != args.trusted_record_digest
        ):
            fail("accepted-consumption: record does not match external trusted tuple")
        print("AcceptedConsumption verified")
        print(f"BlueprintRevision: {metadata.revision_id}")
        print(f"BlueprintDigest: {digest}")
        print(f"AcceptanceRecord: {record_id} {record_digest}")
        return 0
    except (VerificationError, OSError) as exc:
        print(f"verification failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
