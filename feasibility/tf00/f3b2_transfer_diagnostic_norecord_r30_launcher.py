#!/usr/bin/env python3
"""Pure protocol surface for the r30 capability-unavailable candidate.

This module intentionally contains no filesystem, process, signal, clock, network,
publication, or output operation.  The separately frozen external supervisor owns
all authority.  Under the currently accepted inputs that supervisor must stop
before opening or compiling this file because CPython audit coverage cannot close
descriptor, signal, and wait capabilities.

The definitions below exist so a later, separately authorized static matrix can
review closed schemas and monotonic state transitions.  They are not runtime
evidence and they do not provide a success path.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping


PROTOCOL_ID = "tf00-f3b2-norecord-r30-untrusted-executor-v1"
SCHEMA_VERSION = 1
MAX_SEQUENCE = 64
MAX_CLEANUP_GATES = 16
MAX_DESCRIPTOR_RECORDS = 32
MAX_ROLE_CHARS = 96
MAX_PATH_CHARS = 240
DIGEST_PREFIX = "sha256:"

SOURCE_PATH = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r30_launcher.py"


class CandidateProtocolError(Exception):
    """Closed error whose payload is always an internal constant."""


class TerminalRegion(str, Enum):
    CLI_ARGUMENT = "cli-argument"
    SIGNAL_SETUP = "signal-setup"
    PREFLIGHT = "preflight"
    ACQUISITION_BEFORE_RECORD = "acquisition-before-record"
    CLEANUP_OR_SIGNAL_RESTORATION = "cleanup-or-signal-restoration"
    POST_CLEANUP_PROOF = "post-cleanup-proof"
    RECORD_CONSTRUCTION_PUBLICATION_ROLLBACK = (
        "record-construction-publication-rollback"
    )
    UNEXPECTED_MAIN_RESULT = "unexpected-main-result"
    UNKNOWN = "unknown"


class TerminalCode(str, Enum):
    ARGUMENT_ERROR = "argument-error"
    SIGNAL_SETUP_ERROR = "signal-setup-error"
    PREFLIGHT_ERROR = "preflight-error"
    ACQUISITION_UNRECORDABLE = "acquisition-unrecordable"
    CLEANUP_ERROR = "cleanup-error"
    PROOF_ERROR = "proof-error"
    PUBLICATION_OR_ROLLBACK_ERROR = "publication-or-rollback-error"
    UNEXPECTED_RESULT = "unexpected-result"
    UNKNOWN = "unknown"


class ResultKind(str, Enum):
    FAILURE_CLAIM = "failure-claim"


class ReaperState(str, Enum):
    ABSENT = "absent"
    EXACT_PID_OWNED_UNREAPED = "exact-pid-owned-unreaped"
    OWNERSHIP_UNKNOWN = "ownership-unknown"
    REAPED = "reaped"


class AnchorState(str, Enum):
    UNANCHORED = "unanchored"
    GROUP_ANCHORED = "group-anchored"
    GROUP_IDENTITY_UNCERTAIN = "group-identity-uncertain"
    POST_REAP_ABSENT = "post-reap-absent"
    POST_REAP_ABSENT_WITH_SIGNAL_CONTRADICTION = (
        "post-reap-absent-with-signal-contradiction"
    )
    POST_REAP_RESIDUE = "post-reap-residue"


class LatchState(str, Enum):
    UNAVAILABLE = "unavailable"
    OPEN = "open"
    CLOSED = "closed"


class SignalReceiptState(str, Enum):
    NOT_STARTED = "not-started"
    CUTOFF_BEFORE_CALL = "cutoff-before-call"
    RETURNED_SUCCESS = "returned-success"
    RAISED_ESRCH = "raised-esrch"
    RAISED_EPERM = "raised-eperm"
    RAISED_OTHER_OSERROR = "raised-other-oserror"
    COMPLETION_UNKNOWN = "completion-unknown"


class SignalCleanupState(str, Enum):
    UNATTEMPTED = "unattempted"
    TERM_SUCCEEDED_KILL_REQUIRED = "term-succeeded-kill-required"
    CLEAN = "clean"
    TERM_ANCHOR_CONTRADICTION = "term-anchor-contradiction"
    KILL_ANCHOR_CONTRADICTION = "kill-anchor-contradiction"


class ReleaseState(str, Enum):
    WITHHELD = "withheld"
    DELIVERED = "delivered"
    CONSUMED = "consumed"
    CLOSED = "closed"


class DescriptorState(str, Enum):
    OPEN = "open"
    TRANSFERRED = "transferred"
    CLOSED = "closed"
    CLOSE_UNKNOWN = "close-unknown"


REGION_CODE_PAIRS = (
    (TerminalRegion.CLI_ARGUMENT, TerminalCode.ARGUMENT_ERROR),
    (TerminalRegion.SIGNAL_SETUP, TerminalCode.SIGNAL_SETUP_ERROR),
    (TerminalRegion.PREFLIGHT, TerminalCode.PREFLIGHT_ERROR),
    (
        TerminalRegion.ACQUISITION_BEFORE_RECORD,
        TerminalCode.ACQUISITION_UNRECORDABLE,
    ),
    (
        TerminalRegion.CLEANUP_OR_SIGNAL_RESTORATION,
        TerminalCode.CLEANUP_ERROR,
    ),
    (TerminalRegion.POST_CLEANUP_PROOF, TerminalCode.PROOF_ERROR),
    (
        TerminalRegion.RECORD_CONSTRUCTION_PUBLICATION_ROLLBACK,
        TerminalCode.PUBLICATION_OR_ROLLBACK_ERROR,
    ),
    (TerminalRegion.UNEXPECTED_MAIN_RESULT, TerminalCode.UNEXPECTED_RESULT),
    (TerminalRegion.UNKNOWN, TerminalCode.UNKNOWN),
)

EXIT_ZERO_PRIMARY_GATE_ALLOWLIST: tuple[str, ...] = ()


@dataclass(frozen=True)
class MaterialBinding:
    role: str
    path: str
    media: str
    digest: str


@dataclass(frozen=True)
class SignalReceipt:
    state: SignalReceiptState
    calls: int | None


@dataclass(frozen=True)
class DescriptorRecord:
    generation: int
    role: str
    state: DescriptorState


@dataclass(frozen=True)
class LifecycleState:
    reaper: ReaperState
    anchor: AnchorState
    pid_signal_latch: LatchState
    group_term_latch: LatchState
    group_kill_latch: LatchState
    signal_cleanup: SignalCleanupState
    release: ReleaseState


BASE_MATERIAL_BINDINGS = (
    MaterialBinding(
        "r24-verifier",
        "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/verify_revision.py",
        "python-source",
        "sha256:04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d",
    ),
    MaterialBinding(
        "r24-acceptance-record",
        "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/ACCEPTANCE_RECORD",
        "data",
        "sha256:ab132fb5b578214885ebcfa7f58caa8e2730bdaa47620f9bfeb4bb88d92276fd",
    ),
    MaterialBinding(
        "f3a-artifact-lock",
        "feasibility/tf00/f3/artifacts.lock.json",
        "data",
        "sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c",
    ),
    MaterialBinding(
        "f3b1-helper",
        "feasibility/tf00/f3b1_successor_r4/acquire_runtime.py",
        "python-source",
        "sha256:727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf",
    ),
    MaterialBinding(
        "f3b1-contract",
        "feasibility/tf00/f3b1_successor_r4/FAILURE_PHASE_CONTRACT.md",
        "data",
        "sha256:5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88",
    ),
    MaterialBinding(
        "f3b1-runtime-lock",
        "feasibility/tf00/f3b1_successor_r4/RUNTIME_LOCK.md",
        "data",
        "sha256:3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db",
    ),
    MaterialBinding(
        "f3b1-verifier",
        "feasibility/tf00/f3b1_successor_r4/verify_runtime_unit.py",
        "python-source",
        "sha256:cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760",
    ),
    MaterialBinding(
        "f3b1-test-acquire",
        "feasibility/tf00/f3b1_successor_r4/tests/test_acquire_runtime.py",
        "python-source",
        "sha256:e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7",
    ),
    MaterialBinding(
        "f3b1-test-verify",
        "feasibility/tf00/f3b1_successor_r4/tests/test_verify_runtime_unit.py",
        "python-source",
        "sha256:ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233",
    ),
    MaterialBinding(
        "transfer-r4-runner",
        "feasibility/tf00/f3b2_transfer_diagnostic_r4/execute_transfer_diagnostic.py",
        "python-source",
        "sha256:df5a7ea671e14de692ea16483b5db29d27bd9d9d9970a36f273c6e4d84eba7fa",
    ),
    MaterialBinding(
        "transfer-r4-lock",
        "feasibility/tf00/f3b2_transfer_diagnostic_r4/TRANSFER_DIAGNOSTIC_LOCK.md",
        "data",
        "sha256:597f267b143479309b43d2c6d5a1cd454e4912cef8d84613998015e26f4fc7a5",
    ),
)


EXECUTOR_FRAME_KEYS = (
    "protocol",
    "schema_version",
    "sequence",
    "claim_kind",
    "primary_gate",
    "region",
    "code",
    "cleanup_gates",
    "facts",
)
EXECUTOR_FACT_KEYS = (
    "helper_trace_present",
    "acquisition_attempted",
    "cleanup_claimed",
    "publication_claimed",
)
FORBIDDEN_EXECUTOR_KEYS = frozenset(
    ("success", "accepted", "decision", "exit", "exit_code", "trusted")
)


def _fail(code: str) -> None:
    raise CandidateProtocolError(code) from None


def _is_lower_hex(value: str) -> bool:
    return len(value) == 64 and all(character in "0123456789abcdef" for character in value)


def validate_digest(value: object) -> str:
    if type(value) is not str or len(value) != 71 or not value.startswith(DIGEST_PREFIX):
        _fail("digest-shape")
    suffix = value[len(DIGEST_PREFIX) :]
    if not _is_lower_hex(suffix):
        _fail("digest-shape")
    return value


def validate_role(value: object) -> str:
    if type(value) is not str or not 1 <= len(value) <= MAX_ROLE_CHARS:
        _fail("role-shape")
    if value[0] == "-" or value[-1] == "-":
        _fail("role-shape")
    if any(character not in "abcdefghijklmnopqrstuvwxyz0123456789-" for character in value):
        _fail("role-shape")
    return value


def validate_relative_path(value: object) -> str:
    if type(value) is not str or not 1 <= len(value) <= MAX_PATH_CHARS:
        _fail("path-shape")
    if value.startswith("/") or "\\" in value or "\x00" in value or "//" in value:
        _fail("path-shape")
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts):
        _fail("path-shape")
    return value


def material_schedule(source_digest: object) -> tuple[MaterialBinding, ...]:
    digest = validate_digest(source_digest)
    return (
        MaterialBinding("r30-source", SOURCE_PATH, "python-source", digest),
    ) + BASE_MATERIAL_BINDINGS


def _binding_from_mapping(value: object) -> MaterialBinding:
    if type(value) is not dict or tuple(value.keys()) != ("role", "path", "media", "digest"):
        _fail("material-schema")
    role = validate_role(value["role"])
    path = validate_relative_path(value["path"])
    media = value["media"]
    if type(media) is not str or media not in ("python-source", "data"):
        _fail("material-media")
    digest = validate_digest(value["digest"])
    return MaterialBinding(role, path, media, digest)


def validate_material_set(
    schedule: object, source_digest: object
) -> tuple[MaterialBinding, ...]:
    if type(schedule) is not tuple:
        _fail("material-container")
    expected = material_schedule(source_digest)
    if len(schedule) != len(expected):
        _fail("material-cardinality")
    parsed = tuple(_binding_from_mapping(item) for item in schedule)
    if len({item.role for item in parsed}) != len(parsed):
        _fail("material-duplicate-role")
    if len({item.path for item in parsed}) != len(parsed):
        _fail("material-duplicate-path")
    if parsed != expected:
        _fail("material-order-or-binding")
    return parsed


def validate_region_code_pair(region: object, code: object) -> tuple[TerminalRegion, TerminalCode]:
    if type(region) is not str or type(code) is not str:
        _fail("terminal-type")
    try:
        pair = (TerminalRegion(region), TerminalCode(code))
    except ValueError:
        _fail("terminal-value")
    if pair not in REGION_CODE_PAIRS:
        _fail("terminal-cross-pair")
    return pair


def validate_signal_receipt(value: object) -> SignalReceipt:
    if type(value) is not dict or tuple(value.keys()) != ("state", "calls"):
        _fail("signal-receipt-schema")
    if type(value["state"]) is not str:
        _fail("signal-receipt-state")
    try:
        state = SignalReceiptState(value["state"])
    except ValueError:
        _fail("signal-receipt-state")
    calls = value["calls"]
    expected = {
        SignalReceiptState.NOT_STARTED: 0,
        SignalReceiptState.CUTOFF_BEFORE_CALL: 0,
        SignalReceiptState.RETURNED_SUCCESS: 1,
        SignalReceiptState.RAISED_ESRCH: 1,
        SignalReceiptState.RAISED_EPERM: 1,
        SignalReceiptState.RAISED_OTHER_OSERROR: 1,
        SignalReceiptState.COMPLETION_UNKNOWN: None,
    }[state]
    if calls is not expected and calls != expected:
        _fail("signal-receipt-count")
    if calls is not None and type(calls) is not int:
        _fail("signal-receipt-count")
    return SignalReceipt(state, calls)


def validate_descriptor_ledger(value: object) -> tuple[DescriptorRecord, ...]:
    if type(value) is not tuple or len(value) > MAX_DESCRIPTOR_RECORDS:
        _fail("descriptor-ledger-container")
    records: list[DescriptorRecord] = []
    generations: set[int] = set()
    for item in value:
        if type(item) is not dict or tuple(item.keys()) != ("generation", "role", "state"):
            _fail("descriptor-record-schema")
        generation = item["generation"]
        if type(generation) is not int or not 0 <= generation <= MAX_DESCRIPTOR_RECORDS:
            _fail("descriptor-generation")
        if generation in generations:
            _fail("descriptor-generation-duplicate")
        generations.add(generation)
        role = validate_role(item["role"])
        if type(item["state"]) is not str:
            _fail("descriptor-state")
        try:
            state = DescriptorState(item["state"])
        except ValueError:
            _fail("descriptor-state")
        records.append(DescriptorRecord(generation, role, state))
    return tuple(records)


def ownership_unknown(previous: LifecycleState) -> LifecycleState:
    if previous.reaper is not ReaperState.EXACT_PID_OWNED_UNREAPED:
        _fail("ownership-transition")
    return LifecycleState(
        reaper=ReaperState.OWNERSHIP_UNKNOWN,
        anchor=AnchorState.GROUP_IDENTITY_UNCERTAIN,
        pid_signal_latch=LatchState.CLOSED,
        group_term_latch=LatchState.CLOSED,
        group_kill_latch=LatchState.CLOSED,
        signal_cleanup=previous.signal_cleanup,
        release=ReleaseState.CLOSED,
    )


def validate_executor_frame(value: object) -> Mapping[str, object]:
    if type(value) is not dict or tuple(value.keys()) != EXECUTOR_FRAME_KEYS:
        _fail("executor-frame-schema")
    if FORBIDDEN_EXECUTOR_KEYS.intersection(value):
        _fail("executor-success-authority")
    if value["protocol"] != PROTOCOL_ID or value["schema_version"] != SCHEMA_VERSION:
        _fail("executor-frame-protocol")
    sequence = value["sequence"]
    if type(sequence) is not int or not 0 <= sequence <= MAX_SEQUENCE:
        _fail("executor-frame-sequence")
    if value["claim_kind"] != ResultKind.FAILURE_CLAIM.value:
        _fail("executor-success-authority")
    primary = value["primary_gate"]
    if type(primary) is not str or primary not in tuple(code.value for code in TerminalCode):
        _fail("executor-primary-gate")
    validate_region_code_pair(value["region"], value["code"])
    cleanup = value["cleanup_gates"]
    if type(cleanup) is not tuple or len(cleanup) > MAX_CLEANUP_GATES:
        _fail("executor-cleanup-gates")
    if any(type(item) is not str or item not in tuple(code.value for code in TerminalCode) for item in cleanup):
        _fail("executor-cleanup-gates")
    facts = value["facts"]
    if type(facts) is not dict or tuple(facts.keys()) != EXECUTOR_FACT_KEYS:
        _fail("executor-facts-schema")
    if any(type(item) is not bool for item in facts.values()):
        _fail("executor-facts-type")
    return value


def validate_failure_terminal(value: object) -> Mapping[str, object]:
    keys = (
        "kind",
        "primary_gate",
        "region",
        "code",
        "cleanup_gates",
        "exit_code",
    )
    if type(value) is not dict or tuple(value.keys()) != keys:
        _fail("terminal-schema")
    if value["kind"] != "failure" or value["exit_code"] != 2:
        _fail("terminal-exit")
    primary = value["primary_gate"]
    pair = validate_region_code_pair(value["region"], value["code"])
    if primary is None:
        if pair != (
            TerminalRegion.CLEANUP_OR_SIGNAL_RESTORATION,
            TerminalCode.CLEANUP_ERROR,
        ):
            _fail("terminal-null-primary")
    elif type(primary) is not str or primary not in tuple(code.value for code in TerminalCode):
        _fail("terminal-primary")
    cleanup = value["cleanup_gates"]
    if type(cleanup) is not tuple or len(cleanup) > MAX_CLEANUP_GATES:
        _fail("terminal-cleanup")
    return value


def executor_entry(context: object) -> Mapping[str, object]:
    """Return only an untrusted failure claim if this file is ever mis-released.

    The accepted harness must never read or compile this module.  This fixed result
    is defense in depth, not a public result and not evidence that a preflight ran.
    """

    del context
    return {
        "protocol": PROTOCOL_ID,
        "schema_version": SCHEMA_VERSION,
        "sequence": 0,
        "claim_kind": ResultKind.FAILURE_CLAIM.value,
        "primary_gate": TerminalCode.PREFLIGHT_ERROR.value,
        "region": TerminalRegion.PREFLIGHT.value,
        "code": TerminalCode.PREFLIGHT_ERROR.value,
        "cleanup_gates": (),
        "facts": {
            "helper_trace_present": False,
            "acquisition_attempted": False,
            "cleanup_claimed": False,
            "publication_claimed": False,
        },
    }


DECLARATIVE_MATRIX_REQUIREMENTS = (
    "object-graph-recovery-and-audit-gap-remains-preflight-only",
    "trusted-result-eight-way-conjunction-has-no-executor-authority",
    "material-extra-missing-duplicate-reordered-cross-binding",
    "ownership-loss-closes-every-signal-and-wait-latch",
    "post-source-exception-paths-require-sanitized-finalizer",
    "term-kill-receipts-use-only-zero-one-or-null",
    "terminal-inventory-is-fresh-and-publication-is-last",
    "nine-region-code-pairs-and-exit-two-failure-mapping",
    "four-reader-projectcontrol-phase-equality",
)


__all__ = (
    "AnchorState",
    "BASE_MATERIAL_BINDINGS",
    "CandidateProtocolError",
    "DECLARATIVE_MATRIX_REQUIREMENTS",
    "DescriptorRecord",
    "DescriptorState",
    "EXIT_ZERO_PRIMARY_GATE_ALLOWLIST",
    "LifecycleState",
    "LatchState",
    "MaterialBinding",
    "PROTOCOL_ID",
    "REGION_CODE_PAIRS",
    "ReaperState",
    "ReleaseState",
    "ResultKind",
    "SCHEMA_VERSION",
    "SOURCE_PATH",
    "SignalCleanupState",
    "SignalReceipt",
    "SignalReceiptState",
    "TerminalCode",
    "TerminalRegion",
    "executor_entry",
    "material_schedule",
    "ownership_unknown",
    "validate_descriptor_ledger",
    "validate_digest",
    "validate_executor_frame",
    "validate_failure_terminal",
    "validate_material_set",
    "validate_region_code_pair",
    "validate_signal_receipt",
)
