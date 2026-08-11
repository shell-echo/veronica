#!/usr/bin/env python3
"""Verify the self-contained BP00 Blueprint revision without Git."""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


README_PATH = "spec/blueprint/README.md"
DECISIONS_PATH = "spec/blueprint/DECISIONS.md"
ACCEPTANCE_PATH = "spec/blueprint/ACCEPTANCE_RECORD"
BLUEPRINT_METADATA_START = "<!-- BLUEPRINT-METADATA-START -->\n"
BLUEPRINT_METADATA_END = "<!-- BLUEPRINT-METADATA-END -->\n"
ADR_DECLARATIONS_START = "<!-- ADR-DECLARATIONS-START -->\n"
ADR_DECLARATIONS_END = "<!-- ADR-DECLARATIONS-END -->\n"
BLUEPRINT_CANONICALIZATION = "veronica-blueprint-c14n-v2"
ADR_CANONICALIZATION = "veronica-adr-c14n-v2"
ACCEPTANCE_CANONICALIZATION = "veronica-blueprint-acceptance-c14n-v1"
DIGEST_RE = re.compile(r"sha256:[0-9a-f]{64}\Z")
IDENTITY_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,199}\Z")
ADR_ROW_RE = re.compile(
    r"\| `([^`]+)` \| `veronica-adr-c14n-v2` \| `(sha256:[0-9a-f]{64})` \|\n\Z"
)
ADR_MARKER_RE = re.compile(
    r"<!-- ADR-CANONICAL-(START|END):([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) -->\n\Z"
)
ADR_RECORD_RE = re.compile(
    r"adr_decision_revision: ([A-Za-z0-9][A-Za-z0-9._:-]{0,199}) "
    r"(sha256:[0-9a-f]{64})\Z"
)


class VerificationError(Exception):
    pass


@dataclass(frozen=True)
class BlueprintMetadata:
    revision_id: str
    declared_digest: str
    members: tuple[str, ...]
    metadata_start: int
    metadata_end: int


@dataclass(frozen=True)
class AdrRevision:
    identity: str
    declared_digest: str
    computed_digest: str


@dataclass(frozen=True)
class AcceptanceRecord:
    record_id: str
    authority_id: str
    declared_digest: str
    computed_digest: str


def checked_bytes(path: Path, label: str) -> bytes:
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise VerificationError(f"{label}: cannot read {path}: {exc}") from exc
    if not data:
        raise VerificationError(f"{label}: empty input")
    if data.startswith(b"\xef\xbb\xbf"):
        raise VerificationError(f"{label}: UTF-8 BOM is forbidden")
    if b"\r" in data:
        raise VerificationError(f"{label}: CR bytes are forbidden")
    try:
        data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise VerificationError(f"{label}: invalid UTF-8: {exc}") from exc
    if not data.endswith(b"\n"):
        raise VerificationError(f"{label}: missing final LF")
    if data.endswith(b"\n\n"):
        raise VerificationError(f"{label}: more than one trailing LF")
    return data


def unique_region(data: bytes, start_text: str, end_text: str, label: str) -> tuple[int, int]:
    start = start_text.encode("ascii")
    end = end_text.encode("ascii")
    if data.count(start) != 1 or data.count(end) != 1:
        raise VerificationError(f"{label}: start and end markers must each occur exactly once")
    start_at = data.index(start) + len(start)
    end_at = data.index(end)
    if start_at >= end_at:
        raise VerificationError(f"{label}: markers are empty or out of order")
    return start_at, end_at


def field_value(line: str, key: str, label: str) -> str:
    prefix = f"{key}: "
    if not line.startswith(prefix):
        raise VerificationError(f"{label}: expected {key!r}, got {line!r}")
    value = line[len(prefix) :]
    if not value:
        raise VerificationError(f"{label}: {key} is empty")
    return value


def parse_blueprint_metadata(data: bytes) -> BlueprintMetadata:
    start_at, end_at = unique_region(
        data, BLUEPRINT_METADATA_START, BLUEPRINT_METADATA_END, "Blueprint metadata"
    )
    block = data[start_at:end_at]
    if not block.startswith(b"```yaml\n") or not block.endswith(b"```\n"):
        raise VerificationError("Blueprint metadata: expected one exact yaml fence")
    body = block[len(b"```yaml\n") : -len(b"```\n")].decode("utf-8")
    lines = body.splitlines()
    if len(lines) < 7:
        raise VerificationError("Blueprint metadata: missing required fields or members")
    expected_keys = (
        "metadata_version",
        "revision_id",
        "canonicalization",
        "digest_algorithm",
        "declared_digest",
    )
    keys = [line.split(":", 1)[0] for line in lines if ":" in line]
    if len(keys) != len(set(keys)):
        raise VerificationError("Blueprint metadata: duplicate metadata key")
    values = {
        key: field_value(lines[index], key, "Blueprint metadata")
        for index, key in enumerate(expected_keys)
    }
    if lines[5] != "canonical_members:":
        raise VerificationError("Blueprint metadata: expected canonical_members after declared_digest")
    members: list[str] = []
    for line in lines[6:]:
        if not line.startswith("  - ") or not line[4:]:
            raise VerificationError(f"Blueprint metadata: invalid member entry {line!r}")
        member = line[4:]
        posix = PurePosixPath(member)
        if posix.is_absolute() or str(posix) != member or any(part in ("", ".", "..") for part in posix.parts):
            raise VerificationError(f"Blueprint metadata: invalid member path {member!r}")
        members.append(member)
    if values["metadata_version"] != "veronica-blueprint-metadata-v2":
        raise VerificationError("Blueprint metadata: unknown metadata_version")
    if not IDENTITY_RE.fullmatch(values["revision_id"]):
        raise VerificationError("Blueprint metadata: invalid revision_id")
    if values["canonicalization"] != BLUEPRINT_CANONICALIZATION:
        raise VerificationError("Blueprint metadata: unknown canonicalization")
    if values["digest_algorithm"] != "sha-256":
        raise VerificationError("Blueprint metadata: unknown digest_algorithm")
    if not DIGEST_RE.fullmatch(values["declared_digest"]):
        raise VerificationError("Blueprint metadata: invalid declared_digest")
    if len(members) != len(set(members)):
        raise VerificationError("Blueprint metadata: duplicate canonical member")
    if members != sorted(members, key=lambda value: value.encode("utf-8")):
        raise VerificationError("Blueprint metadata: members are not in ascending UTF-8 byte order")
    if README_PATH not in members or DECISIONS_PATH not in members:
        raise VerificationError("Blueprint metadata: README and DECISIONS must be canonical members")
    return BlueprintMetadata(
        revision_id=values["revision_id"],
        declared_digest=values["declared_digest"],
        members=tuple(members),
        metadata_start=start_at,
        metadata_end=end_at,
    )


def canonical_readme(data: bytes, metadata: BlueprintMetadata) -> bytes:
    region = data[metadata.metadata_start : metadata.metadata_end]
    declaration = f"declared_digest: {metadata.declared_digest}\n".encode("ascii")
    if region.count(declaration) != 1:
        raise VerificationError("Blueprint metadata: declared_digest line must occur exactly once")
    replaced = region.replace(
        declaration, b"declared_digest: SELF_REFERENCE_EXCLUDED\n", 1
    )
    return data[: metadata.metadata_start] + replaced + data[metadata.metadata_end :]


def package_member_path(root: Path, member: str) -> Path:
    path = root.joinpath(*PurePosixPath(member).parts)
    try:
        resolved = path.resolve(strict=True)
        common = os.path.commonpath((str(root), str(resolved)))
    except (OSError, ValueError) as exc:
        raise VerificationError(f"canonical member cannot be resolved: {member}: {exc}") from exc
    if common != str(root) or not resolved.is_file():
        raise VerificationError(f"canonical member escapes the export root or is not a file: {member}")
    return resolved


def digest_prefixed(canonicalization: str, payload: bytes) -> str:
    stream = canonicalization.encode("ascii") + b"\0" + str(len(payload)).encode("ascii") + b"\0" + payload
    return "sha256:" + hashlib.sha256(stream).hexdigest()


def parse_adr_revisions(data: bytes, compare: bool) -> tuple[AdrRevision, ...]:
    declarations_start, declarations_end = unique_region(
        data, ADR_DECLARATIONS_START, ADR_DECLARATIONS_END, "ADR declarations"
    )
    declaration_lines = data[declarations_start:declarations_end].decode("utf-8").splitlines(keepends=True)
    expected_header = [
        "| Decision Revision identity | Canonicalization | Declared Digest |\n",
        "|---|---|---|\n",
    ]
    if declaration_lines[:2] != expected_header or len(declaration_lines) < 3:
        raise VerificationError("ADR declarations: invalid or empty table")
    declarations: list[tuple[str, str]] = []
    for line in declaration_lines[2:]:
        match = ADR_ROW_RE.fullmatch(line)
        if not match:
            raise VerificationError(f"ADR declarations: invalid row {line.rstrip()!r}")
        declarations.append((match.group(1), match.group(2)))
    identities = [identity for identity, _ in declarations]
    if len(identities) != len(set(identities)):
        raise VerificationError("ADR declarations: duplicate Decision Revision identity")

    lines = data.splitlines(keepends=True)
    open_identity: str | None = None
    open_index = -1
    payloads: dict[str, bytes] = {}
    seen_starts: set[str] = set()
    declared_set = set(identities)
    for index, raw_line in enumerate(lines):
        line = raw_line.decode("utf-8")
        marker = ADR_MARKER_RE.fullmatch(line)
        if not marker:
            continue
        kind, identity = marker.groups()
        if identity not in declared_set:
            raise VerificationError(f"ADR markers: undeclared identity {identity}")
        if kind == "START":
            if open_identity is not None or identity in seen_starts:
                raise VerificationError(f"ADR markers: duplicate or nested start for {identity}")
            open_identity = identity
            open_index = index
            seen_starts.add(identity)
            continue
        if open_identity is None or open_identity != identity:
            raise VerificationError(f"ADR markers: unmatched end for {identity}")
        payload = b"".join(lines[open_index + 1 : index])
        if not payload.endswith(b"\n") or payload.endswith(b"\n\n"):
            raise VerificationError(f"ADR {identity}: payload must end with exactly one LF")
        identity_line = f"- Decision Revision identity: `{identity}`\n".encode("utf-8")
        if payload.count(identity_line) != 1:
            raise VerificationError(f"ADR {identity}: identity line must occur exactly once")
        if re.search(br"(?m)^- Status: ", payload):
            raise VerificationError(f"ADR {identity}: lifecycle Status is forbidden in canonical payload")
        payloads[identity] = payload
        open_identity = None
        open_index = -1
    if open_identity is not None:
        raise VerificationError(f"ADR markers: missing end for {open_identity}")
    if set(payloads) != declared_set:
        missing = sorted(declared_set - set(payloads))
        raise VerificationError(f"ADR markers: missing canonical payloads {missing}")

    revisions: list[AdrRevision] = []
    for identity, declared_digest in declarations:
        computed = digest_prefixed(ADR_CANONICALIZATION, payloads[identity])
        if compare and computed != declared_digest:
            raise VerificationError(
                f"ADR {identity}: declared {declared_digest}, recomputed {computed}"
            )
        revisions.append(AdrRevision(identity, declared_digest, computed))
    return tuple(revisions)


def verify_blueprint(root: Path, compare: bool) -> tuple[BlueprintMetadata, str, tuple[AdrRevision, ...]]:
    readme = checked_bytes(root / README_PATH, README_PATH)
    metadata = parse_blueprint_metadata(readme)
    member_bytes: dict[str, bytes] = {}
    for member in metadata.members:
        member_bytes[member] = checked_bytes(package_member_path(root, member), member)
    adrs = parse_adr_revisions(member_bytes[DECISIONS_PATH], compare)
    stream = bytearray()
    for member in metadata.members:
        representation = member_bytes[member]
        if member == README_PATH:
            representation = canonical_readme(representation, metadata)
        encoded_path = member.encode("utf-8")
        stream.extend(encoded_path)
        stream.extend(b"\0")
        stream.extend(str(len(representation)).encode("ascii"))
        stream.extend(b"\0")
        stream.extend(representation)
    computed = "sha256:" + hashlib.sha256(stream).hexdigest()
    if compare and computed != metadata.declared_digest:
        raise VerificationError(
            f"Blueprint {metadata.revision_id}: declared {metadata.declared_digest}, recomputed {computed}"
        )
    return metadata, computed, adrs


def parse_acceptance_record(
    path: Path,
    metadata: BlueprintMetadata,
    blueprint_digest: str,
    adrs: tuple[AdrRevision, ...],
    compare: bool,
) -> AcceptanceRecord:
    data = checked_bytes(path, "AcceptanceRecord")
    lines = data[:-1].decode("utf-8").split("\n")
    if len(lines) < 8:
        raise VerificationError("AcceptanceRecord: missing required fields or ADR bindings")
    keys = [line.split(":", 1)[0] for line in lines if ":" in line and not line.startswith("adr_decision_revision:")]
    if len(keys) != len(set(keys)):
        raise VerificationError("AcceptanceRecord: duplicate field")
    version = field_value(lines[0], "acceptance_record_version", "AcceptanceRecord")
    record_id = field_value(lines[1], "acceptance_record_id", "AcceptanceRecord")
    decision = field_value(lines[2], "decision", "AcceptanceRecord")
    authority_id = field_value(lines[3], "authority_id", "AcceptanceRecord")
    revision_id = field_value(lines[4], "blueprint_revision_id", "AcceptanceRecord")
    bound_digest = field_value(lines[5], "blueprint_digest", "AcceptanceRecord")
    declared_digest = field_value(lines[-1], "declared_record_digest", "AcceptanceRecord")
    if version != "veronica-blueprint-acceptance-v1":
        raise VerificationError("AcceptanceRecord: unknown version")
    if decision != "accepted":
        raise VerificationError("AcceptanceRecord: decision must be exactly 'accepted'")
    if not IDENTITY_RE.fullmatch(record_id) or not IDENTITY_RE.fullmatch(authority_id):
        raise VerificationError("AcceptanceRecord: invalid record_id or authority_id")
    if revision_id != metadata.revision_id or bound_digest != blueprint_digest:
        raise VerificationError("AcceptanceRecord: Blueprint identity or Digest mismatch")
    if not DIGEST_RE.fullmatch(declared_digest):
        raise VerificationError("AcceptanceRecord: invalid declared_record_digest")
    bindings: list[tuple[str, str]] = []
    for line in lines[6:-1]:
        match = ADR_RECORD_RE.fullmatch(line)
        if not match:
            raise VerificationError(f"AcceptanceRecord: invalid ADR binding {line!r}")
        bindings.append((match.group(1), match.group(2)))
    expected_bindings = [(adr.identity, adr.computed_digest) for adr in adrs]
    if bindings != expected_bindings:
        raise VerificationError("AcceptanceRecord: ADR bindings are missing, duplicate, reordered, extra, or mismatched")
    declaration = f"declared_record_digest: {declared_digest}\n".encode("ascii")
    if data.count(declaration) != 1:
        raise VerificationError("AcceptanceRecord: declared_record_digest must occur exactly once")
    canonical = data.replace(
        declaration, b"declared_record_digest: SELF_REFERENCE_EXCLUDED\n", 1
    )
    computed = digest_prefixed(ACCEPTANCE_CANONICALIZATION, canonical)
    if compare and declared_digest != computed:
        raise VerificationError(
            f"AcceptanceRecord {record_id}: declared {declared_digest}, recomputed {computed}"
        )
    return AcceptanceRecord(record_id, authority_id, declared_digest, computed)


def exact_record_path(root: Path, value: str) -> Path:
    if value != ACCEPTANCE_PATH:
        raise VerificationError(f"AcceptanceRecord: expected exact package path {ACCEPTANCE_PATH}")
    path = (root / value).resolve()
    try:
        common = os.path.commonpath((str(root), str(path)))
    except ValueError as exc:
        raise VerificationError("AcceptanceRecord: invalid path") from exc
    if common != str(root):
        raise VerificationError("AcceptanceRecord: path escapes export root")
    return path


def print_content(metadata: BlueprintMetadata, digest: str, adrs: tuple[AdrRevision, ...]) -> None:
    print(f"BlueprintRevision {metadata.revision_id} {digest}")
    for adr in adrs:
        print(f"ADRDecisionRevision {adr.identity} {adr.computed_digest}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="self-contained export root")
    parser.add_argument("--report-computed", action="store_true", help="print computed Digests without comparing declarations")
    parser.add_argument("--recompute-acceptance-digest", metavar="PATH", help="print one structurally valid AcceptanceRecord Digest")
    parser.add_argument("--require-accepted", action="store_true", help="require trusted accepted consumption")
    parser.add_argument("--acceptance-record", action="append", default=[], metavar="PATH")
    parser.add_argument("--trusted-authority-id")
    parser.add_argument("--trusted-record-id")
    parser.add_argument("--trusted-record-digest")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        raise VerificationError(f"export root is not a directory: {root}")
    trust_values = (args.trusted_authority_id, args.trusted_record_id, args.trusted_record_digest)
    if args.report_computed:
        if args.recompute_acceptance_digest or args.require_accepted or args.acceptance_record or any(trust_values):
            raise VerificationError("--report-computed cannot be combined with acceptance options")
        metadata, digest, adrs = verify_blueprint(root, compare=False)
        print_content(metadata, digest, adrs)
        return 0

    metadata, digest, adrs = verify_blueprint(root, compare=True)
    if args.recompute_acceptance_digest:
        if args.require_accepted or args.acceptance_record or any(trust_values):
            raise VerificationError("--recompute-acceptance-digest cannot be combined with consumption options")
        record_path = exact_record_path(root, args.recompute_acceptance_digest)
        record = parse_acceptance_record(record_path, metadata, digest, adrs, compare=False)
        print(record.computed_digest)
        return 0

    if args.require_accepted:
        if len(args.acceptance_record) != 1:
            raise VerificationError("accepted consumption requires exactly one AcceptanceRecord")
        if not all(trust_values):
            raise VerificationError("accepted consumption requires all package-external trusted inputs")
        if not DIGEST_RE.fullmatch(args.trusted_record_digest):
            raise VerificationError("trusted AcceptanceRecord Digest is invalid")
        record_path = exact_record_path(root, args.acceptance_record[0])
        record = parse_acceptance_record(record_path, metadata, digest, adrs, compare=True)
        if record.authority_id != args.trusted_authority_id:
            raise VerificationError("AcceptanceRecord authority does not match trusted authority")
        if record.record_id != args.trusted_record_id:
            raise VerificationError("AcceptanceRecord identity does not match trusted identity")
        if record.computed_digest != args.trusted_record_digest:
            raise VerificationError("AcceptanceRecord Digest does not match trusted expected Digest")
        print_content(metadata, digest, adrs)
        print(f"AcceptedConsumption {record.record_id} {record.computed_digest}")
        return 0

    if args.acceptance_record or any(trust_values):
        raise VerificationError("acceptance inputs require --require-accepted")
    print_content(metadata, digest, adrs)
    print("ContentIntegrity verified; no acceptance claimed")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except VerificationError as exc:
        print(f"verification failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
