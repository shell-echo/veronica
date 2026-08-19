#!/usr/bin/env python3
"""Verify one explicitly selected standalone Blueprint snapshot package."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


METADATA_VERSION = "veronica-blueprint-snapshot-metadata-v1"
CANONICALIZATION = "veronica-blueprint-snapshot-c14n-v1"
ADR_CANONICALIZATION = "veronica-adr-c14n-v2"
ACCEPTANCE_CANONICALIZATION = "veronica-blueprint-acceptance-c14n-v1"
REVISION_ID = "veronica-blueprint-kernel-v1-revision-0007"
CANONICAL_PACKAGE_PATH = f"spec/blueprint/revisions/{REVISION_ID}"
METADATA_START = "<!-- BLUEPRINT-METADATA-START -->\n"
METADATA_END = "<!-- BLUEPRINT-METADATA-END -->\n"
ADR_DECLARATIONS_START = "<!-- ADR-DECLARATIONS-START -->\n"
ADR_DECLARATIONS_END = "<!-- ADR-DECLARATIONS-END -->\n"
MEMBER_FILENAMES = (
    "00_ARCHITECTURE_BASELINE.md",
    "01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md",
    "DECISIONS.md",
    "README.md",
)
ADR_IDENTITIES = (
    "ADR-BP00-001-R2",
    "ADR-BP00-002-R2",
    "ADR-BP00-003-R2",
    "ADR-BP00-004-R2",
    "ADR-BP00-005-R2",
    "ADR-BP00-006-R2",
    "ADR-BP00-007-R2",
)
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
ADR_MARKER_RE = re.compile(
    r"<!-- ADR-CANONICAL-(START|END):([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) -->\n\Z"
)
ACCEPTANCE_ADR_RE = re.compile(
    r"adr_decision_revision: ([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) "
    r"(sha256:[0-9a-f]{64})\Z"
)
LIFECYCLE_FIELD_RE = re.compile(br"(?im)^(?:status|lifecycle_status|decision_status):")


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


def parse_adrs(decisions: bytes) -> tuple[Adr, ...]:
    start_at, end_at = unique_region(
        decisions, ADR_DECLARATIONS_START, ADR_DECLARATIONS_END, "ADR declarations"
    )
    lines = decisions[start_at:end_at].decode().splitlines(keepends=True)
    if lines[:2] != [
        "| Decision Revision identity | Canonicalization | Declared Digest |\n",
        "|---|---|---|\n",
    ]:
        fail("ADR declarations: invalid table header")
    declarations: list[tuple[str, str]] = []
    for line in lines[2:]:
        match = ADR_ROW_RE.fullmatch(line)
        if not match:
            fail("ADR declarations: invalid row")
        declarations.append(match.groups())
    if tuple(identity for identity, _ in declarations) != ADR_IDENTITIES:
        fail("ADR declarations: identities are missing, extra, duplicate, or reordered")

    payloads: dict[str, bytes] = {}
    seen_starts: set[str] = set()
    open_identity: str | None = None
    begin = -1
    lines_bytes = decisions.splitlines(keepends=True)
    for index, raw_line in enumerate(lines_bytes):
        decoded = raw_line.decode()
        if not decoded.startswith("<!-- ADR-CANONICAL-"):
            continue
        marker = ADR_MARKER_RE.fullmatch(decoded)
        if not marker:
            fail("ADR markers: malformed marker")
        kind, identity = marker.groups()
        if identity not in ADR_IDENTITIES:
            fail("ADR markers: undeclared identity")
        if kind == "START":
            if open_identity is not None or identity in seen_starts:
                fail("ADR markers: nested or duplicate start")
            open_identity, begin = identity, index
            seen_starts.add(identity)
            continue
        if open_identity != identity:
            fail("ADR markers: unmatched end")
        payload = b"".join(lines_bytes[begin + 1 : index])
        if not payload.endswith(b"\n") or payload.endswith(b"\n\n"):
            fail("ADR payload: requires exactly one final LF")
        identity_line = f"- Decision Revision identity: {TICK}{identity}{TICK}\n".encode()
        if payload.count(identity_line) != 1:
            fail("ADR payload: identity must occur exactly once")
        if LIFECYCLE_FIELD_RE.search(payload):
            fail("ADR payload: lifecycle status fields are forbidden")
        payloads[identity] = payload
        open_identity = None
    if open_identity is not None or set(payloads) != set(ADR_IDENTITIES):
        fail("ADR markers: missing payload")

    result: list[Adr] = []
    for identity, declared_digest in declarations:
        computed = digest_adr(payloads[identity])
        if computed != declared_digest:
            fail(f"ADR {identity}: declared Digest does not match canonical payload")
        result.append(Adr(identity, computed))
    return tuple(result)


def digest_blueprint(members: tuple[tuple[str, bytes], ...]) -> str:
    stream = (
        CANONICALIZATION.encode("ascii")
        + b"\0"
        + str(len(members)).encode("ascii")
        + b"\0"
    )
    for relative, data in members:
        stream += (
            relative.encode()
            + b"\0"
            + str(len(data)).encode("ascii")
            + b"\0"
            + data
        )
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
    exact_path(root, CANONICAL_PACKAGE_PATH, "canonical package", True)
    readme_relative = f"{CANONICAL_PACKAGE_PATH}/README.md"
    readme = checked_bytes(exact_path(root, readme_relative, "README", False), "README")
    if LIFECYCLE_FIELD_RE.search(readme):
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
        if LIFECYCLE_FIELD_RE.search(data):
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


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify one explicit standalone Blueprint snapshot without Git or discovery."
    )
    parser.add_argument("--root", required=True)
    parser.add_argument("--expected-revision-id", required=True)
    parser.add_argument("--expected-blueprint-digest", required=True)
    parser.add_argument("--require-accepted", action="store_true")
    parser.add_argument("--trusted-authority-id")
    parser.add_argument("--trusted-record-id")
    parser.add_argument("--trusted-record-digest")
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
