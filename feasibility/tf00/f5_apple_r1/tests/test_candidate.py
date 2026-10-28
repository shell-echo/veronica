from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest


PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parents[2]
sys.path.insert(0, str(PACKAGE))

from apple_adapter import (  # noqa: E402
    AdapterError,
    AppleAdapter,
    CommandResult,
    credential_gate,
    foreign_state_gate,
    sanitized_environment,
)
from reference_harness import FIXTURES, NEGATIVE_FIXTURES, reference_run, reduce_three_runs  # noqa: E402
from run_t6_apple import build_invocation_plan, validate_deadlines, validate_invocation_identity  # noqa: E402
from verify_candidate import verify  # noqa: E402


class CandidateTests(unittest.TestCase):
    def test_exact_fixture_set_and_three_reference_runs(self) -> None:
        self.assertEqual(len(FIXTURES), 14)
        runs = [reference_run(index) for index in range(3)]
        self.assertEqual(reduce_three_runs(runs), "pass")
        self.assertEqual(tuple(item["fixture"] for item in runs[0]["fixtures"]), FIXTURES)

    def test_destroy_timeout_is_unknown_and_not_absent(self) -> None:
        fixture = reference_run(0)["fixtures"][9]
        self.assertEqual(fixture["status"], "pass")
        self.assertEqual(fixture["evidence"]["result"], "unknown")
        self.assertFalse(fixture["evidence"]["resource_treated_absent"])

    def test_negative_fixtures_are_pre_cli(self) -> None:
        self.assertEqual(len(NEGATIVE_FIXTURES), 5)
        adapter = AppleAdapter(runner=lambda *_: self.fail("fake runner must not be called"))
        for fixture in NEGATIVE_FIXTURES:
            reason = {
                "stale-token-after-renew": "stale-token",
                "unauthorized-reconnect": "authorization",
                "wrong-subject-reconnect": "subject",
                "wrong-scope-reconnect": "scope",
                "stale-token-reconnect": "stale-token",
            }[fixture]
            record = adapter.reject_pre_cli(fixture, expected={reason: "expected"}, actual={reason: "actual"})
            self.assertEqual(record["cli_count_before"], record["cli_count_after"])
        self.assertEqual(adapter.ledger.count, 0)

    def test_command_allowlist_and_fake_runner(self) -> None:
        calls: list[tuple[str, ...]] = []

        def fake(argv, env, timeout):
            calls.append(tuple(argv))
            self.assertFalse("CONTAINER_REGISTRY_TOKEN" in env)
            self.assertLessEqual(timeout, 20)
            return CommandResult(tuple(argv), 0, "{}", "")

        adapter = AppleAdapter(runner=fake)
        with tempfile.TemporaryDirectory() as directory:
            result = adapter.run(("/usr/local/bin/container", "system", "status", "--format", "json"), scratch=Path(directory))
            self.assertEqual(result.returncode, 0)
            with self.assertRaises(AdapterError):
                adapter.run(("/usr/local/bin/container", "system", "status", "--all"), scratch=Path(directory))
            with self.assertRaises(AdapterError):
                adapter.run(("/usr/local/bin/container", "system", "status", "--shell", "sh"), scratch=Path(directory))
        self.assertEqual(len(calls), 1)

    def test_environment_is_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            env = sanitized_environment(Path(directory))
        self.assertEqual(set(env), {"PATH", "HOME", "TMPDIR", "LC_ALL", "LANG"})

    def test_credential_gate_is_exact_and_fail_closed(self) -> None:
        self.assertEqual(credential_gate(authorization=False, resolved_host="docker.io", query_host="docker.io", outcome="not-attempted")["query"], "not-attempted")
        with self.assertRaises(AdapterError):
            credential_gate(authorization=False, resolved_host="docker.io", query_host="docker.io", outcome="authorized-use")
        with self.assertRaises(AdapterError):
            credential_gate(authorization=True, resolved_host="ghcr.io", query_host="ghcr.io", outcome="authorized-use")

    def test_foreign_state_gate_requires_absence(self) -> None:
        absent = {"state": "absent", "namespace": "com.apple.container.", "timed_out": False}
        launchd = {"namespace": "com.apple.container.", "present": False, "timed_out": False}
        self.assertTrue(foreign_state_gate(status=absent, launchd=launchd))
        self.assertFalse(foreign_state_gate(status={**absent, "state": "healthy"}, launchd=launchd))

    def test_deadline_math_and_invocation_identity(self) -> None:
        self.assertEqual(sum(validate_deadlines().values()), 1200)
        self.assertEqual(validate_invocation_identity("0" * 32), "0" * 32)
        with self.assertRaises(ValueError):
            validate_invocation_identity("not-an-invocation")

    def test_plan_without_credential_authorization_is_zero_pull(self) -> None:
        plan = build_invocation_plan("1" * 32, Path("/tmp/task"), credential_authorized=False)
        self.assertEqual(plan["credential"]["query"], "not-attempted")
        self.assertTrue(plan["no_retry"])
        self.assertEqual(len(plan["container_names"]), 3)

    def test_candidate_verifier_and_runtime_outputs_absent(self) -> None:
        result = verify(ROOT)
        self.assertEqual(result["static_files"], 7)
        self.assertEqual(result["runtime_outputs"], "absent")
        for output in ("F5_APPLE_OBSERVATION.json", "F5_APPLE_RESULT.json"):
            self.assertFalse((PACKAGE / output).exists())


if __name__ == "__main__":
    unittest.main()
