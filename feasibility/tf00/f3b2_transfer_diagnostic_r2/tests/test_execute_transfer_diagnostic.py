from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import sys

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
import execute_transfer_diagnostic as runner  # noqa: E402
import verify_transfer_diagnostic_unit as verifier  # noqa: E402


class ExecuteTransferDiagnosticTests(unittest.TestCase):
    @staticmethod
    def valid_gates() -> dict[str, str]:
        return {name: "0/0/0" for name in ("project_control", "previous_candidate", "dispatch", "technical_candidate")}

    def test_gate_set_is_exact_and_fail_closed(self):
        runner.validate_gates(self.valid_gates())
        for key in self.valid_gates():
            broken = self.valid_gates()
            broken[key] = "0/1/0"
            with self.assertRaises(runner.DiagnosticError):
                runner.validate_gates(broken)
        with self.assertRaises(runner.DiagnosticError):
            runner.validate_gates({**self.valid_gates(), "extra": "0/0/0"})

    def test_scratch_parent_requires_private_task_local_temp_directory(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            self.assertEqual(runner.validate_scratch_parent(parent), parent.resolve())
            parent.chmod(0o755)
            with self.assertRaises(runner.DiagnosticError):
                runner.validate_scratch_parent(parent)

    def test_scratch_parent_rejects_repository_and_arbitrary_temp_name(self):
        with self.assertRaises(runner.DiagnosticError):
            runner.validate_scratch_parent(Path.cwd())
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            path.chmod(0o700)
            with self.assertRaises(runner.DiagnosticError):
                runner.validate_scratch_parent(path)

    def test_transfer_prefix_and_redirect_order_are_closed(self):
        root = Path(__file__).resolve().parents[4]
        helper = verifier.load_module(root / verifier.HELPER_NAMESPACE / "acquire_runtime.py", "_test_helper", verifier.F3B1_HELPER_SHA256)
        lock = helper.load_artifact_lock(root)
        prefix = [{"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}]
        prefix += [
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "connect"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "request"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "response-headers"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "redirect-validation"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 1, "phase": "connect"},
        ]
        self.assertEqual(verifier.validate_phase_events(helper, prefix, lock), prefix)
        bad = list(prefix)
        bad[-1] = {**bad[-1], "hop_ordinal": 0}
        with self.assertRaises(verifier.VerificationError):
            verifier.validate_phase_events(helper, bad, lock)

    def test_failure_record_is_redacted_and_self_digest_bound(self):
        root = Path(__file__).resolve().parents[4]
        helper = verifier.load_module(root / verifier.HELPER_NAMESPACE / "acquire_runtime.py", "_record_helper", verifier.F3B1_HELPER_SHA256)
        trace = {
            "events": [
                {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"},
                {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "connect"},
            ]
        }
        failure = {
            "artifact_id": "temporal-cli-1.8.2-darwin-arm64",
            "initial_host": "github.com",
            "phase": "connect",
            "code": "io-error",
            "cleanup_complete": False,
        }
        record = runner.build_failure_record(root, helper, verifier, trace, failure)
        self.assertEqual(record["observation_status"], "absent")
        self.assertEqual(record["record_sha256"], runner.sha256_bytes(runner.canonical_json_bytes(record, omit_record_digest=True)))
        encoded = json.dumps(record, sort_keys=True)
        for forbidden in ("raw_exception", "headers", "credential", "absolute_path", "pid", "socket"):
            self.assertNotIn(forbidden, encoded)

    def test_atomic_publication_is_exclusive_and_bounded(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "record.json"
            deadline = __import__("time").monotonic() + 5
            runner.exclusive_atomic_json(path, {"record_sha256": "", "value": "ok"}, deadline)
            self.assertTrue(path.is_file())
            with self.assertRaises(runner.DiagnosticError):
                runner.exclusive_atomic_json(path, {"value": "overwrite"}, deadline)

    def test_emergency_cleanup_does_not_probe_or_delete_caller_parent(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            child = Path(tempfile.mkdtemp(prefix="veronica-f3b2-transfer-", dir=parent))
            ok = runner.emergency_cleanup(child, [], __import__("time").monotonic() + 5)
            self.assertTrue(ok)
            self.assertTrue(parent.exists())

    def test_runner_never_reuses_r1_namespace(self):
        self.assertEqual(runner.CANDIDATE_NAMESPACE, "feasibility/tf00/f3b2_transfer_diagnostic_r2")
        self.assertNotIn("f3b2_transfer_diagnostic_r1", runner.CANDIDATE_NAMESPACE)

    def test_all_finite_failure_codes_and_pre_cleanup_only(self):
        root = Path(__file__).resolve().parents[4]
        helper = verifier.load_module(root / verifier.HELPER_NAMESPACE / "acquire_runtime.py", "_codes_helper", verifier.F3B1_HELPER_SHA256)
        trace = {"events": [
            {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"},
            {"scope": "artifact", "item_ordinal": 0, "hop_ordinal": 0, "phase": "connect"},
        ]}
        for code in verifier.FAILURE_CODES:
            failure = {"artifact_id": "temporal-cli-1.8.2-darwin-arm64", "initial_host": "github.com", "phase": "connect", "code": code, "cleanup_complete": False}
            self.assertEqual(runner.build_failure_record(root, helper, verifier, trace, failure)["failure"]["code"], code)
        failure["cleanup_complete"] = True
        with self.assertRaises(runner.DiagnosticError):
            runner.build_failure_record(root, helper, verifier, trace, failure)

    def test_deadline_interrupt_and_listener_expiry_fail_closed(self):
        with self.assertRaises(runner.DiagnosticError):
            runner.guard(time.monotonic() - 1)
        state = {"interrupted": False}
        previous = runner.install_signal_handlers(state)
        try:
            handler = __import__("signal").getsignal(__import__("signal").SIGINT)
            with self.assertRaises(runner.DiagnosticError):
                handler(__import__("signal").SIGINT, None)
            self.assertTrue(state["interrupted"])
        finally:
            runner.restore_signal_handlers(previous, time.monotonic() + 1)
        with self.assertRaises(runner.DiagnosticError):
            runner.listener_snapshot_pipe_only(time.monotonic() - 1)

    def test_cleanup_deadline_uncertainty_leaves_owned_root(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            lifecycle = Path(tempfile.mkdtemp(prefix="veronica-f3b2-transfer-", dir=parent))
            (lifecycle / "partial").write_text("x", encoding="utf-8")
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(lifecycle, parent, time.monotonic() - 1)
            self.assertTrue(lifecycle.exists())
            self.assertFalse(runner.emergency_cleanup(lifecycle, [], time.monotonic() - 1))
            shutil.rmtree(lifecycle)

    def test_owner_authorization_stops_before_helper_or_network(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module") as load_module:
                with self.assertRaises(runner.DiagnosticError):
                    runner.run(Path(__file__).resolve().parents[4], parent, self.valid_gates(), deadline_seconds=5)
                load_module.assert_not_called()


if __name__ == "__main__":
    unittest.main()
