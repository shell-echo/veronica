from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

PACKAGE = Path(__file__).absolute().parents[1]
ROOT = PACKAGE.parents[2]
sys.path.insert(0, str(PACKAGE))
sys.path.insert(0, str(PACKAGE.parent))

from reference_experiment import (
    CANDIDATE, FAMILY, T1_FAILURE, T4_FAILURE, generate_observation, run_one,
)
from reference_model import ModelError
from reduce_results import (
    MATRIX,
    ReductionError,
    build_result_from_values,
    bytes_digest,
    candidate_from_items,
)
from runner import CandidateDisposition
from verify_reduction import require_exact


def load(name: str):
    data = (PACKAGE / name).read_bytes()
    return json.loads(data), data


class ReferenceExecutionTests(unittest.TestCase):
    def test_reference_execution_is_deterministic_and_schedule_driven(self):
        first = generate_observation()
        second = generate_observation()
        self.assertEqual(first, second)
        for item in first["runs"]:
            self.assertEqual(item["record"]["fault_schedule"], item["fixtures"]["execution_order"])

    def test_reference_limitations_exclude_t1_and_t4(self):
        observation = generate_observation()
        t1 = candidate_from_items("T1", FAMILY, CANDIDATE, observation["runs"])
        t4 = candidate_from_items("T4", FAMILY, CANDIDATE, observation["runs"])
        self.assertIs(t1.disposition(), CandidateDisposition.EXCLUDED)
        self.assertEqual(t1.excluded_failure_code(), T1_FAILURE)
        self.assertIs(t4.disposition(), CandidateDisposition.EXCLUDED)
        self.assertEqual(t4.excluded_failure_code(), T4_FAILURE)

    def test_partial_reference_matrix_is_rejected(self):
        observation = generate_observation()
        partial = [item for item in observation["runs"] if not (
            item["record"]["hypothesis_id"] == "T1" and item["record"]["run_index"] == 2
        )]
        with self.assertRaises(Exception):
            candidate_from_items("T1", FAMILY, CANDIDATE, partial)

    def test_fixture_digest_tamper_is_rejected(self):
        observation = generate_observation()
        observation["runs"][0]["fixtures"]["source_outbox_atomic"] = False
        with self.assertRaises(ReductionError):
            candidate_from_items("T1", FAMILY, CANDIDATE, observation["runs"])

    def test_reference_failure_code_mismatch_becomes_unknown(self):
        observation = generate_observation()
        observation["runs"][0]["record"]["failure_code"] = "different-reference-failure"
        candidate = candidate_from_items("T1", FAMILY, CANDIDATE, observation["runs"])
        self.assertIs(candidate.disposition(), CandidateDisposition.UNKNOWN)

    def test_reference_unknown_run_remains_unknown(self):
        observation = generate_observation()
        observation["runs"][0]["record"]["outcome"] = "unknown"
        observation["runs"][0]["record"]["failure_code"] = "reference-fixture-incomplete"
        candidate = candidate_from_items("T1", FAMILY, CANDIDATE, observation["runs"])
        self.assertIs(candidate.disposition(), CandidateDisposition.UNKNOWN)

    def test_reference_model_error_closes_as_unknown(self):
        with mock.patch("reference_experiment.run_t1", side_effect=ModelError("unexpected")):
            item = run_one("T1", 0)
        self.assertEqual(item["record"]["outcome"], "unknown")
        self.assertEqual(item["record"]["failure_code"], "reference-execution-incomplete")
        self.assertEqual(item["fixtures"], {
            "completed": False, "failure_category": "reference-execution-incomplete"
        })


class ReductionTests(unittest.TestCase):
    def setUp(self):
        self.postgres, self.postgres_bytes = load("POSTGRES_OBSERVATION.json")
        self.reference, self.reference_bytes = load("REFERENCE_OBSERVATION.json")

    def result(self):
        return build_result_from_values(
            self.postgres,
            self.reference,
            bytes_digest(self.postgres_bytes),
            bytes_digest(self.reference_bytes),
        )

    def test_exact_frozen_matrix_and_eligible_mature_pass(self):
        result = self.result()
        self.assertEqual(result["matrix"], MATRIX)
        self.assertEqual(result["hypotheses"]["T1"]["disposition"], "pass")
        self.assertEqual(result["hypotheses"]["T4"]["disposition"], "pass")
        visible = {
            (item["hypothesis_id"], item["family_id"]): item["disposition"]
            for item in result["candidates"]
        }
        self.assertEqual(visible[("T1", "postgresql")], "pass")
        self.assertEqual(visible[("T1", FAMILY)], "excluded")
        self.assertEqual(visible[("T4", "postgresql")], "pass")
        self.assertEqual(visible[("T4", FAMILY)], "excluded")

    def test_tampered_reference_cannot_be_reduced(self):
        altered = copy.deepcopy(self.reference)
        altered["runs"][0]["record"]["outcome"] = "pass"
        with self.assertRaises(ReductionError):
            build_result_from_values(
                self.postgres,
                altered,
                bytes_digest(self.postgres_bytes),
                bytes_digest(self.reference_bytes),
            )

    def test_unauthorized_or_extra_result_is_not_exact(self):
        result = self.result()
        altered = copy.deepcopy(result)
        altered["GateResult"] = "pass"
        with self.assertRaises(SystemExit):
            require_exact(altered, result, "result")

    def test_family_substitution_is_rejected(self):
        altered = copy.deepcopy(self.postgres)
        altered["runs"][0]["record"]["family_id"] = "replacement-family"
        with self.assertRaises(Exception):
            build_result_from_values(
                altered,
                self.reference,
                bytes_digest(self.postgres_bytes),
                bytes_digest(self.reference_bytes),
            )


if __name__ == "__main__":
    unittest.main()
