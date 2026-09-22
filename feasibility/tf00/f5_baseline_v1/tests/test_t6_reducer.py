from __future__ import annotations

import dataclasses
import json
import sys
import unittest
from pathlib import Path
from typing import Optional


PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))

import t6_reducer as model  # noqa: E402
import verify_t6_baseline as verifier  # noqa: E402


DIGEST = "sha256:" + "1" * 64


def fixture(
    fixture_id: str,
    outcome: model.RunOutcome = model.RunOutcome.PASS,
    failure_code: Optional[str] = None,
    available: bool = True,
) -> model.FixtureRecord:
    negative = fixture_id in model.NEGATIVE_PRE_CLI_FIXTURES
    timeout = fixture_id == "destroy-timeout-unknown"
    adapter_rejected = None
    before = None
    after = None
    expected_unknown_observed = None
    resource_treated_absent = None
    if not available:
        outcome = model.RunOutcome.UNKNOWN
        failure_code = "candidate-unavailable"
        before = 0
        after = 0
    elif negative:
        adapter_rejected = outcome is not model.RunOutcome.FAIL
        before = 0
        after = 1 if outcome is model.RunOutcome.FAIL else 0
    elif timeout:
        expected_unknown_observed = True
        resource_treated_absent = False
    return model.FixtureRecord(
        fixture_id=fixture_id,
        outcome=outcome,
        failure_code=failure_code,
        observation_digest=DIGEST,
        adapter_rejected=adapter_rejected,
        cli_invocations_before=before,
        cli_invocations_after=after,
        expected_unknown_observed=expected_unknown_observed,
        resource_treated_absent=resource_treated_absent,
    )


def fixtures(
    available: bool = True,
    failed_fixture: Optional[str] = None,
    veto_code: Optional[str] = None,
) -> tuple[model.FixtureRecord, ...]:
    rows = []
    for fixture_id in model.REQUIRED_FIXTURES:
        if fixture_id == failed_fixture:
            rows.append(fixture(fixture_id, model.RunOutcome.FAIL, veto_code, available))
        else:
            rows.append(fixture(fixture_id, available=available))
    return tuple(rows)


def run(
    family: str,
    candidate_id: str,
    index: int,
    *,
    available: bool = True,
    failed_fixture: Optional[str] = None,
    veto_code: Optional[str] = None,
    cleanup: model.CleanupState = model.CleanupState.SUCCEEDED,
) -> model.RunRecord:
    return model.RunRecord(
        hypothesis_id="T6",
        family_id=family,
        candidate_id=candidate_id,
        run_id=f"run-{candidate_id}-{index}",
        run_index=index,
        candidate_available=available,
        fixtures=fixtures(available, failed_fixture, veto_code),
        cleanup_state=cleanup,
        observation_digest=DIGEST,
    )


def candidate(
    family: str,
    candidate_id: str,
    *,
    available: bool = True,
    failed_fixture: Optional[str] = None,
    veto_code: Optional[str] = None,
    cleanup: model.CleanupState = model.CleanupState.SUCCEEDED,
) -> model.CandidateRecord:
    return model.CandidateRecord(
        hypothesis_id="T6",
        family_id=family,
        candidate_id=candidate_id,
        runs=tuple(
            run(
                family,
                candidate_id,
                index,
                available=available,
                failed_fixture=failed_fixture,
                veto_code=veto_code,
                cleanup=cleanup,
            )
            for index in range(3)
        ),
    )


EXPECTED = {
    "apple-container": ("apple-current",),
    "boxlite": ("boxlite-current",),
    "docker-desktop": ("docker-current",),
    "t6-reference-harness": ("reference-v1",),
}


def passing_matrix() -> list[model.CandidateRecord]:
    return [
        candidate("apple-container", "apple-current", available=False),
        candidate("boxlite", "boxlite-current", available=False),
        candidate("docker-desktop", "docker-current"),
        candidate("t6-reference-harness", "reference-v1"),
    ]


class ReducerTests(unittest.TestCase):
    def test_valid_pass_and_nonnegative_no_cli_counts(self) -> None:
        record = run("docker-desktop", "docker-current", 0)
        self.assertEqual(record.outcome(), model.RunOutcome.PASS)
        stale = next(item for item in record.fixtures if item.fixture_id == "stale-token-after-renew")
        self.assertEqual(stale.cli_invocations_before, 0)
        self.assertEqual(stale.cli_invocations_after, 0)

    def test_negative_cli_count_is_rejected(self) -> None:
        record = run("docker-desktop", "docker-current", 0)
        rows = list(record.fixtures)
        index = next(i for i, item in enumerate(rows) if item.fixture_id == "stale-token-after-renew")
        rows[index] = dataclasses.replace(rows[index], cli_invocations_before=-1, cli_invocations_after=-1)
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=tuple(rows)).validate()

    def test_boolean_cli_count_is_rejected(self) -> None:
        record = run("docker-desktop", "docker-current", 0)
        rows = list(record.fixtures)
        index = next(i for i, item in enumerate(rows) if item.fixture_id == "unauthorized-reconnect")
        rows[index] = dataclasses.replace(rows[index], cli_invocations_before=False)
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=tuple(rows)).validate()

    def test_pass_requires_adapter_rejection_and_unchanged_ledger(self) -> None:
        record = run("docker-desktop", "docker-current", 0)
        rows = list(record.fixtures)
        index = next(i for i, item in enumerate(rows) if item.fixture_id == "wrong-scope-reconnect")
        rows[index] = dataclasses.replace(rows[index], adapter_rejected=False)
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=tuple(rows)).validate()
        rows[index] = dataclasses.replace(rows[index], adapter_rejected=True, cli_invocations_after=1)
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=tuple(rows)).validate()

    def test_veto_requires_adapter_bypass_increment_and_exact_code(self) -> None:
        record = run(
            "docker-desktop",
            "docker-current",
            0,
            failed_fixture="stale-token-after-renew",
            veto_code="stale-token-operates",
        )
        self.assertEqual(record.outcome(), model.RunOutcome.FAIL)
        rows = list(record.fixtures)
        index = next(i for i, item in enumerate(rows) if item.fixture_id == "stale-token-after-renew")
        rows[index] = dataclasses.replace(rows[index], failure_code="cleanup-not-proven")
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=tuple(rows)).validate()

    def test_unavailable_candidate_is_visible_unknown_with_zero_cli(self) -> None:
        record = run("apple-container", "apple-current", 0, available=False)
        self.assertEqual(record.outcome(), model.RunOutcome.UNKNOWN)
        for item in record.fixtures:
            self.assertEqual(item.failure_code, "candidate-unavailable")
            self.assertEqual(item.cli_invocations_before, 0)
            self.assertEqual(item.cli_invocations_after, 0)

    def test_destroy_timeout_pass_requires_unknown_and_non_absence(self) -> None:
        record = run("docker-desktop", "docker-current", 0)
        rows = list(record.fixtures)
        index = next(i for i, item in enumerate(rows) if item.fixture_id == "destroy-timeout-unknown")
        rows[index] = dataclasses.replace(rows[index], resource_treated_absent=True)
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=tuple(rows)).validate()

    def test_non_negative_fixture_cannot_claim_cli_proof(self) -> None:
        record = run("docker-desktop", "docker-current", 0)
        rows = list(record.fixtures)
        index = next(i for i, item in enumerate(rows) if item.fixture_id == "filesystem-scope")
        rows[index] = dataclasses.replace(rows[index], adapter_rejected=True)
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=tuple(rows)).validate()

    def test_missing_duplicate_and_extra_fixture_are_rejected(self) -> None:
        record = run("docker-desktop", "docker-current", 0)
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=record.fixtures[:-1]).validate()
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=record.fixtures + (record.fixtures[0],)).validate()
        extra = dataclasses.replace(record.fixtures[0], fixture_id="extra-fixture")
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(record, fixtures=record.fixtures[:-1] + (extra,)).validate()

    def test_cleanup_unknown_prevents_run_pass(self) -> None:
        record = run(
            "docker-desktop",
            "docker-current",
            0,
            cleanup=model.CleanupState.UNKNOWN,
        )
        self.assertEqual(record.outcome(), model.RunOutcome.UNKNOWN)

    def test_candidate_requires_exactly_three_unique_contiguous_runs(self) -> None:
        item = candidate("docker-desktop", "docker-current")
        self.assertEqual(item.disposition(), model.CandidateDisposition.PASS)
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(item, runs=item.runs[:2]).validate()
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(item, runs=(item.runs[0], item.runs[0], item.runs[2])).validate()
        with self.assertRaises(model.ValidationError):
            dataclasses.replace(
                item,
                runs=(item.runs[0], item.runs[1], dataclasses.replace(item.runs[2], run_index=3)),
            ).validate()

    def test_candidate_excluded_only_by_three_same_veto_runs(self) -> None:
        item = candidate(
            "docker-desktop",
            "docker-current",
            failed_fixture="stale-token-after-renew",
            veto_code="stale-token-operates",
        )
        self.assertEqual(item.disposition(), model.CandidateDisposition.EXCLUDED)
        mixed = dataclasses.replace(
            item,
            runs=(item.runs[0], item.runs[1], run("docker-desktop", "docker-current", 2)),
        )
        self.assertEqual(mixed.disposition(), model.CandidateDisposition.UNKNOWN)

    def test_mature_plus_reference_passes_with_other_mature_unknown(self) -> None:
        disposition = model.derive_t6(
            passing_matrix(), EXPECTED, True, False, None, False
        )
        self.assertEqual(disposition, model.HypothesisDisposition.PASS)
        with self.assertRaises(model.ValidationError):
            model.derive_t6(
                passing_matrix(),
                EXPECTED,
                True,
                True,
                "stale-token-operates",
                True,
            )

    def test_reference_only_pass_is_unknown(self) -> None:
        rows = [
            candidate("apple-container", "apple-current", available=False),
            candidate("boxlite", "boxlite-current", available=False),
            candidate("docker-desktop", "docker-current", available=False),
            candidate("t6-reference-harness", "reference-v1"),
        ]
        self.assertEqual(
            model.derive_t6(rows, EXPECTED, True, False, None, False),
            model.HypothesisDisposition.UNKNOWN,
        )

    def test_all_candidates_same_veto_need_confirmation_to_fail(self) -> None:
        rows = [
            candidate(
                family,
                candidate_ids[0],
                failed_fixture="stale-token-after-renew",
                veto_code="stale-token-operates",
            )
            for family, candidate_ids in EXPECTED.items()
        ]
        self.assertEqual(
            model.derive_t6(rows, EXPECTED, True, True, "stale-token-operates", True),
            model.HypothesisDisposition.FAIL,
        )
        self.assertEqual(
            model.derive_t6(rows, EXPECTED, True, True, "stale-token-operates", False),
            model.HypothesisDisposition.UNKNOWN,
        )

    def test_single_exclusion_and_mixed_veto_are_unknown(self) -> None:
        rows = passing_matrix()
        rows[2] = candidate(
            "docker-desktop",
            "docker-current",
            failed_fixture="stale-token-after-renew",
            veto_code="stale-token-operates",
        )
        self.assertEqual(
            model.derive_t6(rows, EXPECTED, True, False, None, False),
            model.HypothesisDisposition.UNKNOWN,
        )
        all_excluded = [
            candidate(
                family,
                ids[0],
                failed_fixture=("destroy-cleanup-proof" if family == "boxlite" else "stale-token-after-renew"),
                veto_code=("cleanup-not-proven" if family == "boxlite" else "stale-token-operates"),
            )
            for family, ids in EXPECTED.items()
        ]
        self.assertEqual(
            model.derive_t6(all_excluded, EXPECTED, True, True, "stale-token-operates", True),
            model.HypothesisDisposition.UNKNOWN,
        )

    def test_matrix_must_be_frozen_exact_and_globally_unique(self) -> None:
        with self.assertRaises(model.ValidationError):
            model.derive_t6(passing_matrix(), EXPECTED, False, False, None, False)
        missing = dict(EXPECTED)
        missing.pop("boxlite")
        with self.assertRaises(model.ValidationError):
            model.derive_t6(passing_matrix(), missing, True, False, None, False)
        duplicate = dict(EXPECTED)
        duplicate["boxlite"] = ("apple-current",)
        with self.assertRaises(model.ValidationError):
            model.derive_t6(passing_matrix(), duplicate, True, False, None, False)
        with self.assertRaises(model.ValidationError):
            model.derive_t6(passing_matrix()[:-1], EXPECTED, True, False, None, False)

    def test_strict_parsers_reject_wrong_keys_types_and_duplicate_json(self) -> None:
        record = run("docker-desktop", "docker-current", 0)
        payload = {
            "hypothesis_id": record.hypothesis_id,
            "family_id": record.family_id,
            "candidate_id": record.candidate_id,
            "run_id": record.run_id,
            "run_index": record.run_index,
            "candidate_available": record.candidate_available,
            "fixtures": [
                {
                    field.name: (
                        value.value if isinstance(value, model.RunOutcome) else value
                    )
                    for field in dataclasses.fields(item)
                    for value in (getattr(item, field.name),)
                }
                for item in record.fixtures
            ],
            "cleanup_state": record.cleanup_state.value,
            "observation_digest": record.observation_digest,
        }
        self.assertEqual(model.parse_run(payload).outcome(), model.RunOutcome.PASS)
        payload["extra"] = True
        with self.assertRaises(model.ValidationError):
            model.parse_run(payload)
        with self.assertRaises(model.ValidationError):
            model.load_json_strict('{"a":1,"a":2}')

    def test_canonical_summary_is_ordered_and_complete(self) -> None:
        rows = list(reversed(passing_matrix()))
        summary = json.loads(model.canonical_candidate_summary(rows))
        self.assertEqual(
            [(item["family_id"], item["candidate_id"]) for item in summary],
            sorted((item["family_id"], item["candidate_id"]) for item in summary),
        )
        self.assertTrue(all(len(item["run_ids"]) == 3 for item in summary))


class ProjectionVerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.root = PACKAGE.parents[2]
        cls.package_projection, cls.f1_projection = verifier.read_current_projection(cls.root)
        cls.locks_digest = verifier.sha256(cls.package_projection["LOCKS.json"])

    def test_positive_projection_has_no_git_or_filesystem_dependency(self) -> None:
        verifier.verify_projection(
            dict(self.package_projection),
            dict(self.f1_projection),
            self.locks_digest,
        )

    def test_projection_rejects_missing_extra_and_tampered_package_bytes(self) -> None:
        missing = dict(self.package_projection)
        missing.pop("README.md")
        with self.assertRaises(ValueError):
            verifier.verify_projection(missing, self.f1_projection, self.locks_digest)
        extra = dict(self.package_projection)
        extra["extra.txt"] = b"extra\n"
        with self.assertRaises(ValueError):
            verifier.verify_projection(extra, self.f1_projection, self.locks_digest)
        tampered = dict(self.package_projection)
        tampered["README.md"] = tampered["README.md"].replace(
            b"non-authoritative", b"authoritative", 1
        )
        with self.assertRaises(ValueError):
            verifier.verify_projection(tampered, self.f1_projection, self.locks_digest)

    def test_projection_rejects_f1_drift_and_wrong_locks_anchor(self) -> None:
        f1_drift = dict(self.f1_projection)
        f1_drift["runner.py"] += b"\n"
        with self.assertRaises(ValueError):
            verifier.verify_projection(
                self.package_projection,
                f1_drift,
                self.locks_digest,
            )
        with self.assertRaises(ValueError):
            verifier.verify_projection(
                self.package_projection,
                self.f1_projection,
                "sha256:" + "0" * 64,
            )


if __name__ == "__main__":
    unittest.main()
