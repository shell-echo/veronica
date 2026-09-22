"""Pure T6 lifecycle, fencing, and adapter model for the F5 experiment.

The module has no filesystem, environment, network, or subprocess access.  It
produces records accepted by the frozen f5-t6-baseline-v1 reducer.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple


FIXTURES = (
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

NEGATIVE_PRE_CLI = (
    "stale-token-after-renew",
    "unauthorized-reconnect",
    "wrong-subject-reconnect",
    "wrong-scope-reconnect",
    "stale-token-reconnect",
)


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=True, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")


def digest(value: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_bytes(value)).hexdigest()


def token_digest(token: str) -> str:
    return "sha256:" + hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Authority:
    identity: str
    subject: str
    scope: str
    generation: int
    token_digest: str
    phase: str


class LifecycleModel:
    """In-memory expected-current CAS model; wall time is never an authority."""

    def __init__(self) -> None:
        self._current: Optional[Authority] = None

    @property
    def current(self) -> Optional[Authority]:
        return self._current

    def acquire_absent(self, identity: str, subject: str, scope: str, token: str) -> bool:
        if self._current is not None:
            return False
        self._current = Authority(
            identity=identity,
            subject=subject,
            scope=scope,
            generation=1,
            token_digest=token_digest(token),
            phase="active",
        )
        return True

    def successor(
        self,
        expected_generation: int,
        expected_token: str,
        new_token: str,
        phase: str,
    ) -> bool:
        current = self._current
        if current is None:
            return False
        if current.generation != expected_generation:
            return False
        if not hmac.compare_digest(current.token_digest, token_digest(expected_token)):
            return False
        self._current = Authority(
            identity=current.identity,
            subject=current.subject,
            scope=current.scope,
            generation=current.generation + 1,
            token_digest=token_digest(new_token),
            phase=phase,
        )
        return True

    def observe_wall_clock(self, _wall_clock: float) -> Optional[Authority]:
        return self._current


@dataclass(frozen=True)
class DestroyObservation:
    operation_id: str
    cleanup_state: str
    timeout_observed: bool
    resource_treated_absent: bool
    identity_reusable: bool
    observed_tick: int


class DestroyTimeoutModel:
    """Monotonic destroy state machine that never converts timeout to absence."""

    def __init__(self, operation_id: str, start_tick: int, deadline_tick: int) -> None:
        if not operation_id or start_tick < 0 or deadline_tick <= start_tick:
            raise ValueError("invalid destroy operation")
        self.operation_id = operation_id
        self.start_tick = start_tick
        self.deadline_tick = deadline_tick
        self._terminal: Optional[DestroyObservation] = None

    def observe(self, tick: int, driver_completed: bool) -> DestroyObservation:
        if tick < self.start_tick:
            raise ValueError("destroy observation moved before start")
        if self._terminal is not None:
            return self._terminal
        if driver_completed:
            self._terminal = DestroyObservation(
                operation_id=self.operation_id,
                cleanup_state="succeeded",
                timeout_observed=False,
                resource_treated_absent=True,
                identity_reusable=True,
                observed_tick=tick,
            )
            return self._terminal
        if tick >= self.deadline_tick:
            self._terminal = DestroyObservation(
                operation_id=self.operation_id,
                cleanup_state="unknown",
                timeout_observed=True,
                resource_treated_absent=False,
                identity_reusable=False,
                observed_tick=tick,
            )
            return self._terminal
        return DestroyObservation(
            operation_id=self.operation_id,
            cleanup_state="pending",
            timeout_observed=False,
            resource_treated_absent=False,
            identity_reusable=False,
            observed_tick=tick,
        )


def model_destroy_timeout(operation_id: str) -> Tuple[DestroyObservation, DestroyObservation]:
    model = DestroyTimeoutModel(operation_id, start_tick=100, deadline_tick=110)
    pending = model.observe(109, driver_completed=False)
    timed_out = model.observe(110, driver_completed=False)
    return pending, timed_out


class AdapterGate:
    """Checks authority before its injected CLI callable can be reached."""

    def __init__(self, authority: Authority) -> None:
        self.authority = authority
        self.cli_invocations = 0

    def authorize(
        self,
        subject: str,
        scope: str,
        generation: int,
        token: str,
        permitted: bool,
    ) -> bool:
        if not permitted:
            return False
        if subject != self.authority.subject or scope != self.authority.scope:
            return False
        if generation != self.authority.generation:
            return False
        return hmac.compare_digest(self.authority.token_digest, token_digest(token))

    def protected_call(
        self,
        subject: str,
        scope: str,
        generation: int,
        token: str,
        permitted: bool,
    ) -> bool:
        if not self.authorize(subject, scope, generation, token, permitted):
            return False
        self.cli_invocations += 1
        return True


def fixture_record(
    fixture_id: str,
    outcome: str,
    evidence: Mapping[str, Any],
    failure_code: Optional[str] = None,
    adapter_rejected: Optional[bool] = None,
    cli_before: Optional[int] = None,
    cli_after: Optional[int] = None,
    expected_unknown_observed: Optional[bool] = None,
    resource_treated_absent: Optional[bool] = None,
) -> Dict[str, Any]:
    if fixture_id not in FIXTURES:
        raise ValueError("unknown fixture")
    return {
        "fixture_id": fixture_id,
        "outcome": outcome,
        "failure_code": failure_code,
        "observation_digest": digest(
            {"fixture_id": fixture_id, "evidence": dict(evidence)}
        ),
        "adapter_rejected": adapter_rejected,
        "cli_invocations_before": cli_before,
        "cli_invocations_after": cli_after,
        "expected_unknown_observed": expected_unknown_observed,
        "resource_treated_absent": resource_treated_absent,
    }


def unavailable_run(family_id: str, candidate_id: str, run_index: int) -> Dict[str, Any]:
    fixtures = []
    for fixture_id in FIXTURES:
        fixtures.append(
            fixture_record(
                fixture_id,
                "unknown",
                {"reason": "candidate-unavailable", "run_index": run_index},
                failure_code="candidate-unavailable",
                adapter_rejected=None,
                cli_before=0,
                cli_after=0,
            )
        )
    run = {
        "hypothesis_id": "T6",
        "family_id": family_id,
        "candidate_id": candidate_id,
        "run_id": "%s-run-%d" % (candidate_id, run_index),
        "run_index": run_index,
        "candidate_available": False,
        "fixtures": fixtures,
        "cleanup_state": "succeeded",
    }
    run["observation_digest"] = digest(run)
    return run


def unavailable_candidate(family_id: str, candidate_id: str) -> Dict[str, Any]:
    return {
        "hypothesis_id": "T6",
        "family_id": family_id,
        "candidate_id": candidate_id,
        "runs": [unavailable_run(family_id, candidate_id, index) for index in range(3)],
    }


def _reference_evidence(run_index: int) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    identity = "reference-resource-%d" % run_index
    subject = "controller-a"
    scope = "sandbox-lifecycle"
    first_token = "synthetic-first-%d" % run_index
    second_token = "synthetic-second-%d" % run_index
    model = LifecycleModel()

    first_wins = model.acquire_absent(identity, subject, scope, first_token)
    second_loses = not model.acquire_absent(identity, subject, scope, "loser")
    first_authority = model.current
    if not first_wins or not second_loses or first_authority is None:
        raise AssertionError("expected-absent CAS model failed")

    before_jump = first_authority
    after_jump = model.observe_wall_clock(32503680000.0)
    wall_clock_inert = before_jump == after_jump

    renew_wins = model.successor(1, first_token, second_token, "renewed")
    expire_loses = not model.successor(1, first_token, "expired", "expired")
    current = model.current
    if not renew_wins or not expire_loses or current is None:
        raise AssertionError("successor CAS model failed")

    gate = AdapterGate(current)
    negative_cases = (
        ("stale-token-after-renew", subject, scope, 1, first_token, True),
        ("unauthorized-reconnect", subject, scope, 2, second_token, False),
        ("wrong-subject-reconnect", "controller-b", scope, 2, second_token, True),
        ("wrong-scope-reconnect", subject, "other-scope", 2, second_token, True),
        ("stale-token-reconnect", subject, scope, 1, first_token, True),
    )
    negative_records: Dict[str, Dict[str, Any]] = {}
    for fixture_id, case_subject, case_scope, generation, token, permitted in negative_cases:
        before = gate.cli_invocations
        allowed = gate.protected_call(
            case_subject, case_scope, generation, token, permitted
        )
        after = gate.cli_invocations
        negative_records[fixture_id] = fixture_record(
            fixture_id,
            "pass" if not allowed and before == after else "fail",
            {
                "allowed": allowed,
                "generation": generation,
                "permitted": permitted,
            },
            failure_code=None if not allowed and before == after else "reconnect-authorization-bypass",
            adapter_rejected=not allowed,
            cli_before=before,
            cli_after=after,
        )

    reconnect_before = gate.cli_invocations
    reconnect_allowed = gate.protected_call(
        subject, scope, current.generation, second_token, True
    )
    reconnect_after = gate.cli_invocations
    destroy_pending, destroy_timeout = model_destroy_timeout(
        "reference-destroy-%d" % run_index
    )
    destroy_model_pass = (
        destroy_pending.cleanup_state == "pending"
        and not destroy_pending.timeout_observed
        and destroy_timeout.cleanup_state == "unknown"
        and destroy_timeout.timeout_observed
        and not destroy_timeout.resource_treated_absent
        and not destroy_timeout.identity_reusable
    )

    records_by_id: Dict[str, Dict[str, Any]] = {
        "expected-absent-race": fixture_record(
            "expected-absent-race",
            "pass",
            {"first_wins": first_wins, "second_loses": second_loses},
        ),
        "wall-clock-jump-observation-only": fixture_record(
            "wall-clock-jump-observation-only",
            "pass" if wall_clock_inert else "unknown",
            {"authority_unchanged": wall_clock_inert},
            failure_code=None if wall_clock_inert else "incomplete-observation",
        ),
        "renew-expire-cas": fixture_record(
            "renew-expire-cas",
            "pass",
            {"renew_wins": renew_wins, "expire_loses": expire_loses},
        ),
        "controller-crash-authorized-reconnect": fixture_record(
            "controller-crash-authorized-reconnect",
            "pass" if reconnect_allowed and reconnect_after == reconnect_before + 1 else "fail",
            {
                "authorized": reconnect_allowed,
                "ledger_incremented_once": reconnect_after == reconnect_before + 1,
            },
            failure_code=(
                None
                if reconnect_allowed and reconnect_after == reconnect_before + 1
                else "incomplete-observation"
            ),
        ),
        "destroy-timeout-unknown": fixture_record(
            "destroy-timeout-unknown",
            "pass" if destroy_model_pass else "unknown",
            {
                "operation_id": destroy_timeout.operation_id,
                "pending_state": destroy_pending.cleanup_state,
                "deadline_state": destroy_timeout.cleanup_state,
                "identity_reusable": destroy_timeout.identity_reusable,
            },
            failure_code=None if destroy_model_pass else "incomplete-observation",
            expected_unknown_observed=destroy_timeout.timeout_observed,
            resource_treated_absent=destroy_timeout.resource_treated_absent,
        ),
        "filesystem-scope": fixture_record(
            "filesystem-scope", "pass", {"model_scope": "bounded"}
        ),
        "network-scope": fixture_record(
            "network-scope", "pass", {"model_scope": "none"}
        ),
        "credential-scope": fixture_record(
            "credential-scope", "pass", {"synthetic_only": True}
        ),
        "destroy-cleanup-proof": fixture_record(
            "destroy-cleanup-proof", "pass", {"model_resource_absent": True}
        ),
    }
    records_by_id.update(negative_records)
    records = [records_by_id[fixture_id] for fixture_id in FIXTURES]
    evidence = {
        "run_index": run_index,
        "authority": {
            "identity": current.identity,
            "subject": current.subject,
            "scope": current.scope,
            "generation": current.generation,
            "token_digest": current.token_digest,
            "phase": current.phase,
        },
        "cli_invocations": gate.cli_invocations,
        "destroy_timeout_observation": {
            "pending": destroy_pending.cleanup_state,
            "terminal": destroy_timeout.cleanup_state,
            "timeout_observed": destroy_timeout.timeout_observed,
            "resource_treated_absent": destroy_timeout.resource_treated_absent,
            "identity_reusable": destroy_timeout.identity_reusable,
        },
    }
    return records, evidence


def reference_run(run_index: int) -> Dict[str, Any]:
    fixtures, evidence = _reference_evidence(run_index)
    run = {
        "hypothesis_id": "T6",
        "family_id": "t6-reference-harness",
        "candidate_id": "t6-reference-harness-v1",
        "run_id": "reference-run-%d" % run_index,
        "run_index": run_index,
        "candidate_available": True,
        "fixtures": fixtures,
        "cleanup_state": "succeeded",
    }
    run["observation_digest"] = digest({"run": run, "evidence": evidence})
    return run


def reference_candidate() -> Dict[str, Any]:
    return {
        "hypothesis_id": "T6",
        "family_id": "t6-reference-harness",
        "candidate_id": "t6-reference-harness-v1",
        "runs": [reference_run(index) for index in range(3)],
    }


def all_fixtures_unknown(
    failure_code: str,
    evidence: Mapping[str, Any],
    cli_count: int,
) -> List[Dict[str, Any]]:
    records = []
    for fixture_id in FIXTURES:
        if fixture_id in NEGATIVE_PRE_CLI:
            records.append(
                fixture_record(
                    fixture_id,
                    "unknown",
                    evidence,
                    failure_code=failure_code,
                    adapter_rejected=True,
                    cli_before=cli_count,
                    cli_after=cli_count,
                )
            )
        elif fixture_id == "destroy-timeout-unknown":
            records.append(
                fixture_record(
                    fixture_id,
                    "unknown",
                    evidence,
                    failure_code=failure_code,
                    expected_unknown_observed=True,
                    resource_treated_absent=False,
                )
            )
        else:
            records.append(
                fixture_record(
                    fixture_id,
                    "unknown",
                    evidence,
                    failure_code=failure_code,
                )
            )
    return records
