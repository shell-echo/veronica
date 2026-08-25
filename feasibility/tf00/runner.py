"""Harness-local immutable result model for TF00.

This module encodes repository research mechanics only. It does not encode Veronica
Blueprint or Contract facts and cannot produce a Gate or maturity conclusion.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Iterable, Mapping, Optional, Sequence, Tuple


HYPOTHESES = tuple(f"T{index}" for index in range(1, 8))
IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


class ValidationError(ValueError):
    """Raised when harness-local input fails closed."""


class RunOutcome(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


class CandidateDisposition(str, Enum):
    PASS = "pass"
    EXCLUDED = "excluded"
    UNKNOWN = "unknown"


class HypothesisDisposition(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


MAX_CPU = 6
MAX_MEMORY_GIB = 12
MAX_SCRATCH_GIB = 30
MAX_CHILD_PROCESSES = 24
MAX_CONTAINERS = 8
MAX_VMS = 2
MAX_PORTS = 12
MAX_RUN_MINUTES = 90


def _identifier(value: str, field: str) -> None:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValidationError(f"{field}: invalid identifier")


def _exact_keys(data: Mapping[str, Any], required: Iterable[str], label: str) -> None:
    expected = set(required)
    actual = set(data)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValidationError(f"{label}: keys mismatch missing={missing} extra={extra}")


def load_json_strict(text: str) -> Any:
    """Decode JSON while rejecting duplicate object keys."""

    def pairs_hook(pairs: Sequence[Tuple[str, Any]]) -> Mapping[str, Any]:
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValidationError(f"json: duplicate key {key}")
            result[key] = value
        return result

    try:
        return json.loads(text, object_pairs_hook=pairs_hook)
    except json.JSONDecodeError as error:
        raise ValidationError(f"json: invalid: {error.msg}") from error


@dataclass(frozen=True)
class ResourceEnvelope:
    logical_cpu: int
    memory_gib: int
    scratch_gib: int
    child_processes: int
    containers: int
    vms: int
    listener_hosts: Tuple[str, ...]
    run_minutes: int
    credential_values_read: bool = False
    public_network_access: bool = False

    def validate(self) -> None:
        numeric = (
            ("logical_cpu", self.logical_cpu, MAX_CPU),
            ("memory_gib", self.memory_gib, MAX_MEMORY_GIB),
            ("scratch_gib", self.scratch_gib, MAX_SCRATCH_GIB),
            ("child_processes", self.child_processes, MAX_CHILD_PROCESSES),
            ("containers", self.containers, MAX_CONTAINERS),
            ("vms", self.vms, MAX_VMS),
            ("listener_hosts", len(self.listener_hosts), MAX_PORTS),
            ("run_minutes", self.run_minutes, MAX_RUN_MINUTES),
        )
        for name, value, maximum in numeric:
            if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > maximum:
                raise ValidationError(f"resource: {name} exceeds frozen envelope")
        if self.logical_cpu == 0 or self.memory_gib == 0 or self.run_minutes == 0:
            raise ValidationError("resource: cpu, memory and time must be positive")
        if self.credential_values_read:
            raise ValidationError("resource: credential values must never be read")
        if self.public_network_access:
            raise ValidationError("resource: public network access is forbidden")
        for host in self.listener_hosts:
            try:
                address = ipaddress.ip_address(host)
            except ValueError as error:
                raise ValidationError("resource: listener must be an IP literal") from error
            if not address.is_loopback:
                raise ValidationError("resource: listener must be loopback")


def default_f1_resources() -> ResourceEnvelope:
    return ResourceEnvelope(
        logical_cpu=1,
        memory_gib=1,
        scratch_gib=1,
        child_processes=4,
        containers=0,
        vms=0,
        listener_hosts=(),
        run_minutes=5,
    )


FAULTS = (
    "before-authoritative-commit",
    "after-authoritative-commit-before-response",
    "duplicate-delivery",
    "late-observation",
    "export-unavailable",
    "stale-fencing-token",
)


def make_fault_schedule(seed: int, run_index: int, width: int = 3) -> Tuple[str, ...]:
    if not isinstance(seed, int) or isinstance(seed, bool) or seed < 0:
        raise ValidationError("schedule: seed must be a non-negative integer")
    if not isinstance(run_index, int) or isinstance(run_index, bool) or run_index < 0:
        raise ValidationError("schedule: run_index must be a non-negative integer")
    if not isinstance(width, int) or isinstance(width, bool) or width < 1 or width > len(FAULTS):
        raise ValidationError("schedule: invalid width")
    ranked = []
    for fault in FAULTS:
        material = f"tf00-f1\0{seed}\0{run_index}\0{fault}".encode("ascii")
        ranked.append((hashlib.sha256(material).digest(), fault))
    return tuple(fault for _, fault in sorted(ranked)[:width])


@dataclass(frozen=True)
class RunRecord:
    hypothesis_id: str
    family_id: str
    candidate_id: str
    run_id: str
    run_index: int
    seed: int
    outcome: RunOutcome
    failure_code: Optional[str]
    observations_digest: str
    fault_schedule: Tuple[str, ...]
    resources: ResourceEnvelope

    def validate(self) -> None:
        if self.hypothesis_id not in HYPOTHESES:
            raise ValidationError("run: hypothesis must be T1 through T7")
        _identifier(self.family_id, "run.family_id")
        _identifier(self.candidate_id, "run.candidate_id")
        _identifier(self.run_id, "run.run_id")
        if not isinstance(self.run_index, int) or isinstance(self.run_index, bool) or self.run_index < 0:
            raise ValidationError("run: invalid run_index")
        if not isinstance(self.seed, int) or isinstance(self.seed, bool) or self.seed < 0:
            raise ValidationError("run: invalid seed")
        if not isinstance(self.outcome, RunOutcome):
            raise ValidationError("run: invalid outcome")
        if self.outcome is RunOutcome.PASS and self.failure_code is not None:
            raise ValidationError("run: pass cannot have failure_code")
        if self.outcome is not RunOutcome.PASS:
            if not isinstance(self.failure_code, str) or not IDENTIFIER.fullmatch(self.failure_code):
                raise ValidationError("run: fail/unknown requires failure_code")
        if not isinstance(self.observations_digest, str) or not DIGEST.fullmatch(self.observations_digest):
            raise ValidationError("run: invalid observations Digest")
        expected = make_fault_schedule(self.seed, self.run_index, len(self.fault_schedule))
        if self.fault_schedule != expected:
            raise ValidationError("run: fault schedule does not match seed/index")
        self.resources.validate()


RUN_KEYS = (
    "hypothesis_id",
    "family_id",
    "candidate_id",
    "run_id",
    "run_index",
    "seed",
    "outcome",
    "failure_code",
    "observations_digest",
    "fault_schedule",
    "resources",
)
RESOURCE_KEYS = (
    "logical_cpu",
    "memory_gib",
    "scratch_gib",
    "child_processes",
    "containers",
    "vms",
    "listener_hosts",
    "run_minutes",
    "credential_values_read",
    "public_network_access",
)


def parse_run(data: Mapping[str, Any]) -> RunRecord:
    if not isinstance(data, Mapping):
        raise ValidationError("run: object required")
    _exact_keys(data, RUN_KEYS, "run")
    resources_data = data["resources"]
    if not isinstance(resources_data, Mapping):
        raise ValidationError("resource: object required")
    _exact_keys(resources_data, RESOURCE_KEYS, "resource")
    try:
        resources = ResourceEnvelope(
            logical_cpu=resources_data["logical_cpu"],
            memory_gib=resources_data["memory_gib"],
            scratch_gib=resources_data["scratch_gib"],
            child_processes=resources_data["child_processes"],
            containers=resources_data["containers"],
            vms=resources_data["vms"],
            listener_hosts=tuple(resources_data["listener_hosts"]),
            run_minutes=resources_data["run_minutes"],
            credential_values_read=resources_data["credential_values_read"],
            public_network_access=resources_data["public_network_access"],
        )
        record = RunRecord(
            hypothesis_id=data["hypothesis_id"],
            family_id=data["family_id"],
            candidate_id=data["candidate_id"],
            run_id=data["run_id"],
            run_index=data["run_index"],
            seed=data["seed"],
            outcome=RunOutcome(data["outcome"]),
            failure_code=data["failure_code"],
            observations_digest=data["observations_digest"],
            fault_schedule=tuple(data["fault_schedule"]),
            resources=resources,
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValidationError("run: invalid typed value") from error
    record.validate()
    return record


@dataclass(frozen=True)
class CandidateRecord:
    hypothesis_id: str
    family_id: str
    candidate_id: str
    runs: Tuple[RunRecord, ...]

    def validate(self) -> None:
        if len(self.runs) < 3:
            raise ValidationError("candidate: at least three runs are required")
        run_ids = set()
        indexes = set()
        for run in self.runs:
            run.validate()
            if (run.hypothesis_id, run.family_id, run.candidate_id) != (
                self.hypothesis_id,
                self.family_id,
                self.candidate_id,
            ):
                raise ValidationError("candidate: run identity mismatch")
            if run.run_id in run_ids or run.run_index in indexes:
                raise ValidationError("candidate: duplicate run identity or index")
            run_ids.add(run.run_id)
            indexes.add(run.run_index)
        if indexes != set(range(len(self.runs))):
            raise ValidationError("candidate: run indexes must be contiguous from zero")

    def disposition(self) -> CandidateDisposition:
        self.validate()
        outcomes = {run.outcome for run in self.runs}
        if outcomes == {RunOutcome.PASS}:
            return CandidateDisposition.PASS
        failure_codes = {run.failure_code for run in self.runs}
        if outcomes == {RunOutcome.FAIL} and len(failure_codes) == 1:
            return CandidateDisposition.EXCLUDED
        return CandidateDisposition.UNKNOWN


def derive_hypothesis(
    hypothesis_id: str,
    candidates: Sequence[CandidateRecord],
    required_families: Sequence[str],
    matrix_frozen: bool,
    reference_boundary_ok: Optional[bool],
    reference_reproduces_failure: bool,
    independent_architecture_confirmation: bool,
) -> HypothesisDisposition:
    if hypothesis_id not in HYPOTHESES:
        raise ValidationError("hypothesis: must be T1 through T7")
    if not candidates:
        return HypothesisDisposition.UNKNOWN
    if len(set(required_families)) != len(required_families) or len(required_families) < 2:
        raise ValidationError("hypothesis: at least two unique frozen families are required")
    for family in required_families:
        _identifier(family, "hypothesis.required_family")
    identities = set()
    observed_families = set()
    dispositions = []
    for candidate in candidates:
        candidate.validate()
        if candidate.hypothesis_id != hypothesis_id:
            raise ValidationError("hypothesis: candidate identity mismatch")
        identity = (candidate.family_id, candidate.candidate_id)
        if identity in identities:
            raise ValidationError("hypothesis: duplicate candidate")
        identities.add(identity)
        observed_families.add(candidate.family_id)
        dispositions.append(candidate.disposition())
    if observed_families != set(required_families):
        return HypothesisDisposition.UNKNOWN
    if CandidateDisposition.PASS in dispositions and reference_boundary_ok is True:
        return HypothesisDisposition.PASS
    if (
        matrix_frozen
        and all(disposition is CandidateDisposition.EXCLUDED for disposition in dispositions)
        and reference_boundary_ok is False
        and reference_reproduces_failure
        and independent_architecture_confirmation
    ):
        return HypothesisDisposition.FAIL
    return HypothesisDisposition.UNKNOWN


def canonical_candidate_summary(candidates: Sequence[CandidateRecord]) -> str:
    """Keep every candidate visible in a deterministic, non-authoritative summary."""

    rows = []
    for candidate in sorted(candidates, key=lambda item: (item.family_id, item.candidate_id)):
        candidate.validate()
        rows.append(
            {
                "candidate_id": candidate.candidate_id,
                "disposition": candidate.disposition().value,
                "family_id": candidate.family_id,
                "hypothesis_id": candidate.hypothesis_id,
                "run_ids": [run.run_id for run in sorted(candidate.runs, key=lambda item: item.run_index)],
            }
        )
    return json.dumps(rows, ensure_ascii=True, separators=(",", ":"), sort_keys=True)
