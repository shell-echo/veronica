from __future__ import annotations

import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from runner import (
    CandidateDisposition,
    CandidateRecord,
    HypothesisDisposition,
    ResourceEnvelope,
    RunOutcome,
    RunRecord,
    ValidationError,
    canonical_candidate_summary,
    default_f1_resources,
    derive_hypothesis,
    load_json_strict,
    make_fault_schedule,
    parse_run,
)


def digest(label: str) -> str:
    return "sha256:" + hashlib.sha256(label.encode("ascii")).hexdigest()


def run(
    candidate: str,
    family: str,
    index: int,
    outcome: RunOutcome = RunOutcome.PASS,
    failure_code: str = "fixture-failure",
    resources: ResourceEnvelope = None,
) -> RunRecord:
    seed = 100 + index
    return RunRecord(
        hypothesis_id="T1",
        family_id=family,
        candidate_id=candidate,
        run_id=f"{candidate}-run-{index}",
        run_index=index,
        seed=seed,
        outcome=outcome,
        failure_code=None if outcome is RunOutcome.PASS else failure_code,
        observations_digest=digest(f"{candidate}-{index}-{outcome.value}"),
        fault_schedule=make_fault_schedule(seed, index),
        resources=resources or default_f1_resources(),
    )


def candidate(
    candidate_id: str,
    family: str,
    outcomes=(RunOutcome.PASS, RunOutcome.PASS, RunOutcome.PASS),
    failure_codes=None,
) -> CandidateRecord:
    failure_codes = failure_codes or ("fixture-failure",) * len(outcomes)
    return CandidateRecord(
        hypothesis_id="T1",
        family_id=family,
        candidate_id=candidate_id,
        runs=tuple(
            run(candidate_id, family, index, outcome, failure_codes[index])
            for index, outcome in enumerate(outcomes)
        ),
    )


def run_mapping() -> dict:
    record = run("candidate-a", "family-a", 0)
    return {
        "hypothesis_id": record.hypothesis_id,
        "family_id": record.family_id,
        "candidate_id": record.candidate_id,
        "run_id": record.run_id,
        "run_index": record.run_index,
        "seed": record.seed,
        "outcome": record.outcome.value,
        "failure_code": record.failure_code,
        "observations_digest": record.observations_digest,
        "fault_schedule": list(record.fault_schedule),
        "resources": {
            "logical_cpu": 1,
            "memory_gib": 1,
            "scratch_gib": 1,
            "child_processes": 4,
            "containers": 0,
            "vms": 0,
            "listener_hosts": [],
            "run_minutes": 5,
            "credential_values_read": False,
            "public_network_access": False,
        },
    }


class JsonAndRunValidationTests(unittest.TestCase):
    def test_duplicate_json_key_fails(self):
        with self.assertRaises(ValidationError):
            load_json_strict('{"outcome":"pass","outcome":"fail"}')

    def test_missing_and_extra_fields_fail(self):
        missing = run_mapping()
        del missing["run_id"]
        with self.assertRaises(ValidationError):
            parse_run(missing)
        extra = run_mapping()
        extra["not_authorized"] = True
        with self.assertRaises(ValidationError):
            parse_run(extra)

    def test_not_applicable_and_invalid_outcome_fail(self):
        for invalid in ("not_applicable", "excluded", "PASS", ""):
            mapping = run_mapping()
            mapping["outcome"] = invalid
            with self.assertRaises(ValidationError):
                parse_run(mapping)

    def test_fault_schedule_must_match_seed_and_index(self):
        record = run_mapping()
        record["fault_schedule"] = list(reversed(record["fault_schedule"]))
        with self.assertRaises(ValidationError):
            parse_run(record)

    def test_credential_value_and_public_network_fail(self):
        for field in ("credential_values_read", "public_network_access"):
            mapping = run_mapping()
            mapping["resources"][field] = True
            with self.assertRaises(ValidationError):
                parse_run(mapping)

    def test_non_loopback_and_resource_overage_fail(self):
        mapping = run_mapping()
        mapping["resources"]["listener_hosts"] = ["0.0.0.0"]
        with self.assertRaises(ValidationError):
            parse_run(mapping)
        for field, value in (
            ("logical_cpu", 7),
            ("memory_gib", 13),
            ("scratch_gib", 31),
            ("child_processes", 25),
            ("containers", 9),
            ("vms", 3),
            ("run_minutes", 91),
        ):
            over = run_mapping()
            over["resources"][field] = value
            with self.assertRaises(ValidationError, msg=field):
                parse_run(over)

    def test_loopback_ipv4_and_ipv6_are_allowed(self):
        mapping = run_mapping()
        mapping["resources"]["listener_hosts"] = ["127.0.0.1", "::1"]
        parse_run(mapping)


class CandidateReductionTests(unittest.TestCase):
    def test_all_pass_is_pass(self):
        self.assertEqual(candidate("a-pass", "family-a").disposition(), CandidateDisposition.PASS)

    def test_consistent_fail_is_excluded_not_hypothesis_fail(self):
        excluded = candidate("a-fail", "family-a", (RunOutcome.FAIL,) * 3)
        self.assertEqual(excluded.disposition(), CandidateDisposition.EXCLUDED)

    def test_mixed_or_inconsistent_fail_is_unknown_not_vote(self):
        mixed = candidate(
            "a-mixed",
            "family-a",
            (RunOutcome.PASS, RunOutcome.FAIL, RunOutcome.PASS),
        )
        self.assertEqual(mixed.disposition(), CandidateDisposition.UNKNOWN)
        inconsistent = candidate(
            "a-inconsistent",
            "family-a",
            (RunOutcome.FAIL,) * 3,
            ("failure-a", "failure-b", "failure-a"),
        )
        self.assertEqual(inconsistent.disposition(), CandidateDisposition.UNKNOWN)

    def test_missing_and_duplicate_runs_fail(self):
        too_short = CandidateRecord(
            hypothesis_id="T1",
            family_id="family-a",
            candidate_id="short",
            runs=(run("short", "family-a", 0), run("short", "family-a", 1)),
        )
        with self.assertRaises(ValidationError):
            too_short.disposition()
        duplicate = candidate("duplicate", "family-a")
        duplicate = CandidateRecord(
            hypothesis_id=duplicate.hypothesis_id,
            family_id=duplicate.family_id,
            candidate_id=duplicate.candidate_id,
            runs=(duplicate.runs[0], duplicate.runs[0], duplicate.runs[2]),
        )
        with self.assertRaises(ValidationError):
            duplicate.disposition()


class HypothesisReductionTests(unittest.TestCase):
    def test_pass_keeps_excluded_and_unknown_visible(self):
        passing = candidate("candidate-pass", "family-a")
        excluded = candidate("candidate-excluded", "family-b", (RunOutcome.FAIL,) * 3)
        unknown = candidate(
            "candidate-unknown",
            "family-c",
            (RunOutcome.PASS, RunOutcome.UNKNOWN, RunOutcome.PASS),
        )
        candidates = (passing, excluded, unknown)
        disposition = derive_hypothesis(
            "T1",
            candidates,
            ("family-a", "family-b", "family-c"),
            matrix_frozen=True,
            reference_boundary_ok=True,
            reference_reproduces_failure=False,
            independent_architecture_confirmation=False,
        )
        self.assertEqual(disposition, HypothesisDisposition.PASS)
        summary = json.loads(canonical_candidate_summary(candidates))
        self.assertEqual(
            {row["disposition"] for row in summary},
            {"pass", "excluded", "unknown"},
        )

    def test_single_candidate_fail_cannot_trigger_hypothesis_fail(self):
        excluded = candidate("candidate-excluded", "family-a", (RunOutcome.FAIL,) * 3)
        disposition = derive_hypothesis(
            "T1",
            (excluded,),
            ("family-a", "family-b"),
            matrix_frozen=True,
            reference_boundary_ok=False,
            reference_reproduces_failure=True,
            independent_architecture_confirmation=True,
        )
        self.assertEqual(disposition, HypothesisDisposition.UNKNOWN)

    def test_fail_requires_all_families_reference_and_confirmation(self):
        candidates = (
            candidate("candidate-a", "family-a", (RunOutcome.FAIL,) * 3),
            candidate("candidate-b", "family-b", (RunOutcome.FAIL,) * 3),
        )
        common = dict(
            hypothesis_id="T1",
            candidates=candidates,
            required_families=("family-a", "family-b"),
            matrix_frozen=True,
            reference_boundary_ok=False,
            reference_reproduces_failure=True,
            independent_architecture_confirmation=True,
        )
        self.assertEqual(derive_hypothesis(**common), HypothesisDisposition.FAIL)
        for field in (
            "matrix_frozen",
            "reference_reproduces_failure",
            "independent_architecture_confirmation",
        ):
            changed = copy.copy(common)
            changed[field] = False
            self.assertEqual(derive_hypothesis(**changed), HypothesisDisposition.UNKNOWN)
        changed = copy.copy(common)
        changed["reference_boundary_ok"] = None
        self.assertEqual(derive_hypothesis(**changed), HypothesisDisposition.UNKNOWN)

    def test_missing_family_and_pass_without_reference_are_unknown(self):
        passing = candidate("candidate-pass", "family-a")
        missing = derive_hypothesis(
            "T1",
            (passing,),
            ("family-a", "family-b"),
            matrix_frozen=True,
            reference_boundary_ok=True,
            reference_reproduces_failure=False,
            independent_architecture_confirmation=False,
        )
        self.assertEqual(missing, HypothesisDisposition.UNKNOWN)
        no_reference = derive_hypothesis(
            "T1",
            (
                passing,
                candidate("candidate-b", "family-b", (RunOutcome.FAIL,) * 3),
            ),
            ("family-a", "family-b"),
            matrix_frozen=True,
            reference_boundary_ok=None,
            reference_reproduces_failure=False,
            independent_architecture_confirmation=False,
        )
        self.assertEqual(no_reference, HypothesisDisposition.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
