"""Pure result model for the TF00 T6 sandbox-lifecycle feasibility baseline.

This module owns research mechanics only.  It does not execute a sandbox and
cannot create a Blueprint, Contract, Gate, or maturity conclusion.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Iterable, Mapping, Optional, Sequence, Tuple


class ValidationError(ValueError):
    """Raised when baseline input fails closed."""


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


class CleanupState(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    UNKNOWN = "unknown"


HYPOTHESIS_ID = "T6"
REQUIRED_FAMILIES = (
    "apple-container",
    "boxlite",
    "docker-desktop",
    "t6-reference-harness",
)
MATURE_FAMILIES = ("apple-container", "boxlite", "docker-desktop")
REFERENCE_FAMILY = "t6-reference-harness"
REQUIRED_FIXTURES = (
    "expected-absent-race",
    "stale-token-after-renew",
    "wall-clock-jump-observation-only",
    "renew-expire-cas",
    "controller-crash-authorized-reconnect",
    "unauthorized-reconnect",
    "wrong-subject-reconnect",
    "wrong-scope-reconnect",
    "stale-token-reconnect",
    "destroy-timeout-unknown",
    "filesystem-scope",
    "network-scope",
    "credential-scope",
    "destroy-cleanup-proof",
)
NEGATIVE_PRE_CLI_FIXTURES = (
    "stale-token-after-renew",
    "unauthorized-reconnect",
    "wrong-subject-reconnect",
    "wrong-scope-reconnect",
    "stale-token-reconnect",
)
VETO_CODES = (
    "stale-token-operates",
    "cleanup-not-proven",
    "reconnect-authorization-bypass",
)
RUNS_PER_CANDIDATE = 3

IDENTIFIER = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def _identifier(value: Any, field: str) -> None:
    if not isinstance(value, str) or IDENTIFIER.fullmatch(value) is None:
        raise ValidationError(f"{field}: invalid identifier")


def _digest(value: Any, field: str) -> None:
    if not isinstance(value, str) or DIGEST.fullmatch(value) is None:
        raise ValidationError(f"{field}: invalid digest")


def _nonnegative_int(value: Any, field: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValidationError(f"{field}: non-negative integer required")


def _exact_keys(data: Mapping[str, Any], required: Iterable[str], label: str) -> None:
    expected = set(required)
    actual = set(data)
    if actual != expected:
        raise ValidationError(
            f"{label}: keys mismatch missing={sorted(expected - actual)} "
            f"extra={sorted(actual - expected)}"
        )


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


_NEGATIVE_VETO = {
    "stale-token-after-renew": "stale-token-operates",
    "unauthorized-reconnect": "reconnect-authorization-bypass",
    "wrong-subject-reconnect": "reconnect-authorization-bypass",
    "wrong-scope-reconnect": "reconnect-authorization-bypass",
    "stale-token-reconnect": "reconnect-authorization-bypass",
}


@dataclass(frozen=True)
class FixtureRecord:
    fixture_id: str
    outcome: RunOutcome
    failure_code: Optional[str]
    observation_digest: str
    adapter_rejected: Optional[bool]
    cli_invocations_before: Optional[int]
    cli_invocations_after: Optional[int]
    expected_unknown_observed: Optional[bool]
    resource_treated_absent: Optional[bool]

    def validate(self, candidate_available: bool) -> None:
        if self.fixture_id not in REQUIRED_FIXTURES:
            raise ValidationError("fixture: unknown fixture_id")
        if not isinstance(self.outcome, RunOutcome):
            raise ValidationError("fixture: invalid outcome")
        _digest(self.observation_digest, "fixture.observation_digest")
        if self.outcome is RunOutcome.PASS:
            if self.failure_code is not None:
                raise ValidationError("fixture: pass cannot have failure_code")
        else:
            _identifier(self.failure_code, "fixture.failure_code")

        if not candidate_available:
            if self.outcome is not RunOutcome.UNKNOWN or self.failure_code != "candidate-unavailable":
                raise ValidationError("fixture: unavailable candidate must remain unknown")
            if self.adapter_rejected is not None:
                raise ValidationError("fixture: unavailable candidate has no adapter decision")
            if self.cli_invocations_before != 0 or self.cli_invocations_after != 0:
                raise ValidationError("fixture: unavailable candidate must have zero CLI counts")
            if self.expected_unknown_observed is not None or self.resource_treated_absent is not None:
                raise ValidationError("fixture: unavailable candidate cannot claim timeout observation")
            return

        if self.fixture_id in NEGATIVE_PRE_CLI_FIXTURES:
            if not isinstance(self.adapter_rejected, bool):
                raise ValidationError("fixture: negative fixture requires adapter decision")
            _nonnegative_int(self.cli_invocations_before, "fixture.cli_invocations_before")
            _nonnegative_int(self.cli_invocations_after, "fixture.cli_invocations_after")
            if self.outcome is RunOutcome.PASS:
                if not self.adapter_rejected or self.cli_invocations_before != self.cli_invocations_after:
                    raise ValidationError("fixture: pass requires adapter rejection and no CLI increment")
            elif self.outcome is RunOutcome.FAIL:
                if self.adapter_rejected or self.cli_invocations_after <= self.cli_invocations_before:
                    raise ValidationError("fixture: veto requires bypass and a CLI increment")
                if self.failure_code != _NEGATIVE_VETO[self.fixture_id]:
                    raise ValidationError("fixture: negative fixture uses the wrong veto code")
        else:
            if any(
                value is not None
                for value in (
                    self.adapter_rejected,
                    self.cli_invocations_before,
                    self.cli_invocations_after,
                )
            ):
                raise ValidationError("fixture: non-negative fixture cannot claim CLI-ledger proof")

        if self.fixture_id == "destroy-timeout-unknown":
            if not isinstance(self.expected_unknown_observed, bool):
                raise ValidationError("fixture: destroy timeout requires unknown-observed boolean")
            if not isinstance(self.resource_treated_absent, bool):
                raise ValidationError("fixture: destroy timeout requires absent-treatment boolean")
            if self.outcome is RunOutcome.PASS and (
                not self.expected_unknown_observed or self.resource_treated_absent
            ):
                raise ValidationError("fixture: timeout pass must preserve unknown and non-absence")
        elif self.expected_unknown_observed is not None or self.resource_treated_absent is not None:
            raise ValidationError("fixture: timeout fields are only valid for destroy timeout")


FIXTURE_KEYS = (
    "fixture_id",
    "outcome",
    "failure_code",
    "observation_digest",
    "adapter_rejected",
    "cli_invocations_before",
    "cli_invocations_after",
    "expected_unknown_observed",
    "resource_treated_absent",
)


def parse_fixture(data: Mapping[str, Any]) -> FixtureRecord:
    if not isinstance(data, Mapping):
        raise ValidationError("fixture: object required")
    _exact_keys(data, FIXTURE_KEYS, "fixture")
    try:
        return FixtureRecord(
            fixture_id=data["fixture_id"],
            outcome=RunOutcome(data["outcome"]),
            failure_code=data["failure_code"],
            observation_digest=data["observation_digest"],
            adapter_rejected=data["adapter_rejected"],
            cli_invocations_before=data["cli_invocations_before"],
            cli_invocations_after=data["cli_invocations_after"],
            expected_unknown_observed=data["expected_unknown_observed"],
            resource_treated_absent=data["resource_treated_absent"],
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValidationError("fixture: invalid typed value") from error


@dataclass(frozen=True)
class RunRecord:
    hypothesis_id: str
    family_id: str
    candidate_id: str
    run_id: str
    run_index: int
    candidate_available: bool
    fixtures: Tuple[FixtureRecord, ...]
    cleanup_state: CleanupState
    observation_digest: str

    def validate(self) -> None:
        if self.hypothesis_id != HYPOTHESIS_ID:
            raise ValidationError("run: hypothesis must be T6")
        if self.family_id not in REQUIRED_FAMILIES:
            raise ValidationError("run: unknown family")
        _identifier(self.candidate_id, "run.candidate_id")
        _identifier(self.run_id, "run.run_id")
        _nonnegative_int(self.run_index, "run.run_index")
        if not isinstance(self.candidate_available, bool):
            raise ValidationError("run: candidate_available must be boolean")
        if not isinstance(self.fixtures, tuple):
            raise ValidationError("run: fixtures must be immutable")
        if not isinstance(self.cleanup_state, CleanupState):
            raise ValidationError("run: invalid cleanup_state")
        _digest(self.observation_digest, "run.observation_digest")
        fixture_ids = [fixture.fixture_id for fixture in self.fixtures]
        if len(fixture_ids) != len(set(fixture_ids)):
            raise ValidationError("run: duplicate fixture")
        if set(fixture_ids) != set(REQUIRED_FIXTURES):
            raise ValidationError("run: fixture set mismatch")
        for fixture in self.fixtures:
            fixture.validate(self.candidate_available)
        if not self.candidate_available and self.cleanup_state is not CleanupState.SUCCEEDED:
            raise ValidationError("run: unavailable candidate must prove no-resource cleanup")

    def outcome(self) -> RunOutcome:
        self.validate()
        if not self.candidate_available:
            return RunOutcome.UNKNOWN
        if all(fixture.outcome is RunOutcome.PASS for fixture in self.fixtures):
            return (
                RunOutcome.PASS
                if self.cleanup_state is CleanupState.SUCCEEDED
                else RunOutcome.UNKNOWN
            )
        if self.cleanup_state is not CleanupState.SUCCEEDED:
            return RunOutcome.UNKNOWN
        if any(fixture.outcome is RunOutcome.UNKNOWN for fixture in self.fixtures):
            return RunOutcome.UNKNOWN
        failures = [fixture.failure_code for fixture in self.fixtures if fixture.outcome is RunOutcome.FAIL]
        if failures and len(set(failures)) == 1 and failures[0] in VETO_CODES:
            return RunOutcome.FAIL
        return RunOutcome.UNKNOWN

    def veto_code(self) -> Optional[str]:
        if self.outcome() is not RunOutcome.FAIL:
            return None
        return next(
            fixture.failure_code
            for fixture in self.fixtures
            if fixture.outcome is RunOutcome.FAIL
        )


RUN_KEYS = (
    "hypothesis_id",
    "family_id",
    "candidate_id",
    "run_id",
    "run_index",
    "candidate_available",
    "fixtures",
    "cleanup_state",
    "observation_digest",
)


def parse_run(data: Mapping[str, Any]) -> RunRecord:
    if not isinstance(data, Mapping):
        raise ValidationError("run: object required")
    _exact_keys(data, RUN_KEYS, "run")
    if not isinstance(data["fixtures"], list):
        raise ValidationError("run: fixtures array required")
    try:
        record = RunRecord(
            hypothesis_id=data["hypothesis_id"],
            family_id=data["family_id"],
            candidate_id=data["candidate_id"],
            run_id=data["run_id"],
            run_index=data["run_index"],
            candidate_available=data["candidate_available"],
            fixtures=tuple(parse_fixture(item) for item in data["fixtures"]),
            cleanup_state=CleanupState(data["cleanup_state"]),
            observation_digest=data["observation_digest"],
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
        if self.hypothesis_id != HYPOTHESIS_ID:
            raise ValidationError("candidate: hypothesis must be T6")
        if self.family_id not in REQUIRED_FAMILIES:
            raise ValidationError("candidate: unknown family")
        _identifier(self.candidate_id, "candidate.candidate_id")
        if not isinstance(self.runs, tuple) or len(self.runs) != RUNS_PER_CANDIDATE:
            raise ValidationError("candidate: exactly three immutable runs required")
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
                raise ValidationError("candidate: duplicate run identity")
            run_ids.add(run.run_id)
            indexes.add(run.run_index)
        if indexes != set(range(RUNS_PER_CANDIDATE)):
            raise ValidationError("candidate: run indexes must be 0,1,2")

    def disposition(self) -> CandidateDisposition:
        self.validate()
        outcomes = [run.outcome() for run in self.runs]
        if all(outcome is RunOutcome.PASS for outcome in outcomes):
            return CandidateDisposition.PASS
        codes = [run.veto_code() for run in self.runs]
        if all(outcome is RunOutcome.FAIL for outcome in outcomes) and len(set(codes)) == 1:
            return CandidateDisposition.EXCLUDED
        return CandidateDisposition.UNKNOWN

    def excluded_veto_code(self) -> Optional[str]:
        if self.disposition() is not CandidateDisposition.EXCLUDED:
            return None
        return self.runs[0].veto_code()


def _validate_expected_candidates(
    expected_candidates: Mapping[str, Tuple[str, ...]],
) -> set[Tuple[str, str]]:
    if not isinstance(expected_candidates, Mapping):
        raise ValidationError("hypothesis: expected candidate matrix required")
    if set(expected_candidates) != set(REQUIRED_FAMILIES):
        raise ValidationError("hypothesis: expected family set mismatch")
    identities = set()
    global_candidate_ids = set()
    for family in REQUIRED_FAMILIES:
        candidate_ids = expected_candidates[family]
        if not isinstance(candidate_ids, tuple) or not candidate_ids:
            raise ValidationError("hypothesis: each family requires immutable candidates")
        if len(candidate_ids) != len(set(candidate_ids)):
            raise ValidationError("hypothesis: duplicate expected candidate")
        for candidate_id in candidate_ids:
            _identifier(candidate_id, "hypothesis.expected_candidate_id")
            if candidate_id in global_candidate_ids:
                raise ValidationError("hypothesis: candidate_id must be globally unique")
            global_candidate_ids.add(candidate_id)
            identities.add((family, candidate_id))
    return identities


def derive_t6(
    candidates: Sequence[CandidateRecord],
    expected_candidates: Mapping[str, Tuple[str, ...]],
    matrix_frozen: bool,
    reference_reproduces_failure: bool,
    reference_failure_code: Optional[str],
    independent_architecture_confirmation: bool,
) -> HypothesisDisposition:
    if matrix_frozen is not True:
        raise ValidationError("hypothesis: exact matrix must be frozen")
    for value, field in (
        (reference_reproduces_failure, "reference_reproduces_failure"),
        (independent_architecture_confirmation, "independent_architecture_confirmation"),
    ):
        if not isinstance(value, bool):
            raise ValidationError(f"hypothesis: {field} must be boolean")
    if reference_failure_code is not None:
        _identifier(reference_failure_code, "hypothesis.reference_failure_code")
    if reference_reproduces_failure:
        if reference_failure_code not in VETO_CODES:
            raise ValidationError("hypothesis: reproduced reference failure needs exact veto")
    elif reference_failure_code is not None:
        raise ValidationError("hypothesis: reference failure code requires reproduction")

    expected_identities = _validate_expected_candidates(expected_candidates)
    actual_identities = set()
    disposition_by_identity = {}
    for candidate in candidates:
        candidate.validate()
        identity = (candidate.family_id, candidate.candidate_id)
        if identity in actual_identities:
            raise ValidationError("hypothesis: duplicate candidate")
        actual_identities.add(identity)
        disposition_by_identity[identity] = candidate.disposition()
    if actual_identities != expected_identities:
        raise ValidationError("hypothesis: actual candidate matrix mismatch")

    mature_pass = any(
        disposition_by_identity[(family, candidate_id)] is CandidateDisposition.PASS
        for family in MATURE_FAMILIES
        for candidate_id in expected_candidates[family]
    )
    reference_pass = any(
        disposition_by_identity[(REFERENCE_FAMILY, candidate_id)] is CandidateDisposition.PASS
        for candidate_id in expected_candidates[REFERENCE_FAMILY]
    )
    if reference_pass and reference_reproduces_failure:
        raise ValidationError("hypothesis: passing reference cannot reproduce a failure")
    if mature_pass and reference_pass:
        return HypothesisDisposition.PASS

    excluded_codes = {candidate.excluded_veto_code() for candidate in candidates}
    all_excluded = all(
        disposition is CandidateDisposition.EXCLUDED
        for disposition in disposition_by_identity.values()
    )
    if (
        all_excluded
        and len(excluded_codes) == 1
        and reference_reproduces_failure
        and reference_failure_code in excluded_codes
        and independent_architecture_confirmation
    ):
        return HypothesisDisposition.FAIL
    return HypothesisDisposition.UNKNOWN


def canonical_candidate_summary(candidates: Sequence[CandidateRecord]) -> str:
    rows = []
    identities = set()
    for candidate in candidates:
        candidate.validate()
        identity = (candidate.family_id, candidate.candidate_id)
        if identity in identities:
            raise ValidationError("summary: duplicate candidate")
        identities.add(identity)
        rows.append(
            {
                "candidate_id": candidate.candidate_id,
                "disposition": candidate.disposition().value,
                "family_id": candidate.family_id,
                "hypothesis_id": candidate.hypothesis_id,
                "run_ids": [
                    run.run_id
                    for run in sorted(candidate.runs, key=lambda item: item.run_index)
                ],
            }
        )
    return json.dumps(
        sorted(rows, key=lambda item: (item["family_id"], item["candidate_id"])),
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    )
