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

    def test_atomic_publication_expiry_rolls_back_owned_record_and_temp(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / "record.json"
            # Expire immediately after the post-link guard; cleanup may only use the
            # invocation's device/inode token and must not retain either hard link.
            ticks = {"count": 0}

            def expire_after_directory_sync():
                ticks["count"] += 1
                return 10.0 if ticks["count"] <= 9 else 200.0

            with mock.patch.object(runner.time, "monotonic", side_effect=expire_after_directory_sync):
                with self.assertRaises(runner.DiagnosticError):
                    runner.exclusive_atomic_json(path, {"value": "expired"}, 100.0)
            self.assertFalse(path.exists())
            self.assertEqual(list(directory.iterdir()), [])

    def test_atomic_publication_expiry_during_temp_cleanup_rolls_back_record(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / "record.json"
            ticks = {"count": 0}

            def expire_after_final_guard():
                ticks["count"] += 1
                return 10.0 if ticks["count"] <= 13 else 200.0

            with mock.patch.object(runner.time, "monotonic", side_effect=expire_after_final_guard):
                with self.assertRaises(runner.DiagnosticError):
                    runner.exclusive_atomic_json(path, {"value": "late"}, 100.0)
            self.assertFalse(path.exists())
            self.assertEqual(list(directory.iterdir()), [])

    def test_atomic_publication_replacement_fails_closed_without_deleting_foreign_temp(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / "record.json"
            real_unlink_owned = runner._unlink_owned
            calls = {"count": 0}

            def replace_temp_then_recheck(candidate, identity):
                calls["count"] += 1
                if calls["count"] == 1:
                    candidate.unlink()
                    candidate.write_text("foreign\n", encoding="utf-8")
                    return False
                return real_unlink_owned(candidate, identity)

            with mock.patch.object(runner, "_unlink_owned", side_effect=replace_temp_then_recheck):
                with self.assertRaises(runner.DiagnosticError):
                    runner.exclusive_atomic_json(path, {"value": "replaced"}, __import__("time").monotonic() + 5)
            self.assertFalse(path.exists())
            foreign = [item for item in directory.iterdir() if item.name.startswith(".record.json.")]
            self.assertEqual(len(foreign), 1)
            self.assertEqual(foreign[0].read_text(encoding="utf-8"), "foreign\n")

    def test_emergency_cleanup_does_not_probe_or_delete_caller_parent(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            ok = runner.emergency_cleanup(state, time.monotonic() + 5)
            self.assertTrue(ok)
            self.assertTrue(parent.exists())

    def test_emergency_cleanup_pins_original_root_when_path_is_replaced(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            original = state.root
            (original / "owned").write_text("owned\n", encoding="utf-8")
            replacement = parent / original.name
            moved = parent / (original.name + "-moved")

            class ReplacingChild:
                def __init__(self):
                    self.replaced = False

                def poll(self):
                    if not self.replaced:
                        original.rename(moved)
                        replacement.mkdir(mode=0o700)
                        (replacement / "foreign").write_text("foreign\n", encoding="utf-8")
                        self.replaced = True
                    return 0

                def terminate(self):
                    return None

            state.children.append(ReplacingChild())
            self.assertFalse(runner.emergency_cleanup(state, time.monotonic() + 5))
            self.assertTrue(replacement.exists())
            self.assertEqual((replacement / "foreign").read_text(encoding="utf-8"), "foreign\n")
            self.assertTrue((moved / "owned").exists())
            runner._close_lifecycle_fds(state)
            shutil.rmtree(moved)
            shutil.rmtree(replacement)

    def test_runner_never_reuses_r1_namespace(self):
        self.assertEqual(runner.CANDIDATE_NAMESPACE, "feasibility/tf00/f3b2_transfer_diagnostic_r4")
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

    def test_signal_installation_rolls_back_partial_set_and_surfaces_rollback_failure(self):
        with mock.patch.object(runner.signal, "getsignal", side_effect=("old-int", "old-term")):
            with mock.patch.object(runner.signal, "signal", side_effect=(None, OSError("install"), OSError("restore"))):
                with self.assertRaises(runner.DiagnosticError) as raised:
                    runner.install_signal_handlers({"interrupted": False})
        self.assertIn("rollback", str(raised.exception))

    def test_cleanup_deadline_uncertainty_leaves_owned_root(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            lifecycle = state.root
            (lifecycle / "partial").write_text("x", encoding="utf-8")
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(state, time.monotonic() - 1)
            self.assertTrue(lifecycle.exists())
            child = mock.Mock()
            child.poll.return_value = None
            state.children.append(child)
            self.assertFalse(runner.emergency_cleanup(state, time.monotonic() - 1))
            child.poll.assert_not_called()
            child.terminate.assert_not_called()
            shutil.rmtree(lifecycle)

    def test_owner_authorization_stops_before_helper_or_network(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module") as load_module:
                with self.assertRaises(runner.DiagnosticError):
                    runner.run(Path(__file__).resolve().parents[4], parent, self.valid_gates(), deadline_seconds=5)
                load_module.assert_not_called()

    def test_run_restores_signal_handlers_when_cleanup_raises(self):
        root = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            lifecycle = parent / "veronica-f3b2-transfer-test"
            lifecycle.mkdir(mode=0o700)

            class FakeTrace:
                def __init__(self):
                    self.events = []
                    self.failures = []

                def emit(self, scope, item_ordinal, hop_ordinal, phase):
                    self.events.append({"scope": scope, "item_ordinal": item_ordinal, "hop_ordinal": hop_ordinal, "phase": phase})

                def payload(self):
                    return {"events": list(self.events), "failures": list(self.failures)}

            fake_verifier = SimpleNamespace(verify=lambda _root, expect_record=False: None)
            fake_helper = SimpleNamespace(
                check_environment=lambda _environ: None,
                load_artifact_lock=lambda _root: {"artifacts": []},
                global_state_signature=lambda _root: "stable",
                PhaseTrace=FakeTrace,
                minimal_child_environment=lambda _scratch: {},
                reject_tls_key_logging=lambda _context: None,
            )
            fake_state = SimpleNamespace(root=lifecycle, children=[])
            with mock.patch.object(runner, "install_signal_handlers", return_value={1: "old"}), mock.patch.object(
                runner, "restore_signal_handlers"
            ) as restore, mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "create_lifecycle_state", return_value=fake_state
            ), mock.patch.object(runner, "cleanup_lifecycle", side_effect=runner.DiagnosticError("cleanup")):
                with self.assertRaises(runner.DiagnosticError):
                    runner.run(root, parent, self.valid_gates(), deadline_seconds=5, owner_authorized=True)
            restore.assert_called_once()
            shutil.rmtree(lifecycle)

    def test_cleanup_signal_during_normal_cleanup_handoffs_to_emergency(self):
        root = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            signal_state = {}
            state_ref = {}
            real_create_state = runner.create_lifecycle_state
            real_install_signal_handlers = runner.install_signal_handlers

            class FakeTrace:
                def __init__(self):
                    self.events = []
                    self.failures = []

                def emit(self, scope, item_ordinal, hop_ordinal, phase):
                    self.events.append({"scope": scope, "item_ordinal": item_ordinal, "hop_ordinal": hop_ordinal, "phase": phase})

            fake_verifier = SimpleNamespace(verify=lambda _root, expect_record=False: None)
            fake_helper = SimpleNamespace(
                check_environment=lambda _environ: None,
                load_artifact_lock=lambda _root: {"artifacts": []},
                global_state_signature=lambda _root: "stable",
                PhaseTrace=FakeTrace,
                minimal_child_environment=lambda _scratch: {},
                reject_tls_key_logging=lambda _context: None,
            )

            def install(state_value):
                signal_state["ref"] = state_value
                return real_install_signal_handlers(state_value)

            def normal_cleanup(_state, _deadline, *, close_fds=True):
                self.assertFalse(close_fds)
                handler = runner.signal.getsignal(runner.signal.SIGINT)
                handler(runner.signal.SIGINT, None)
                raise AssertionError("SIGINT handler did not interrupt cleanup")

            def create_state(parent_path):
                state = real_create_state(parent_path)
                state_ref["state"] = state
                return state

            with mock.patch.object(runner, "install_signal_handlers", side_effect=install), mock.patch.object(
                runner, "load_module", side_effect=(fake_verifier, fake_helper)
            ), mock.patch.object(
                runner, "create_lifecycle_state", side_effect=create_state
            ), mock.patch.object(runner, "listener_snapshot_pipe_only", return_value="stable") as listener, mock.patch.object(
                runner, "cleanup_lifecycle", side_effect=normal_cleanup
            ), mock.patch.object(runner, "emergency_cleanup", wraps=runner.emergency_cleanup) as emergency:
                with self.assertRaises(runner.DiagnosticError):
                    runner.run(root, parent, self.valid_gates(), deadline_seconds=5, owner_authorized=True)
            state = state_ref["state"]
            emergency.assert_called_once_with(state, mock.ANY)
            listener.assert_called_once_with(mock.ANY)
            self.assertFalse(state.root.exists())
            self.assertIsNone(state.root_fd)
            self.assertIsNone(state.parent_fd)
            self.assertFalse((root / runner.CANDIDATE_NAMESPACE / runner.RECORD_FILENAME).exists())

    def test_cleanup_signal_handoff_leaves_foreign_replacement_untouched(self):
        root = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            signal_state = {}
            state_ref = {}
            moved_ref = {}
            replacement_ref = {}
            real_create_state = runner.create_lifecycle_state
            real_install_signal_handlers = runner.install_signal_handlers

            class FakeTrace:
                def __init__(self):
                    self.events = []
                    self.failures = []

                def emit(self, scope, item_ordinal, hop_ordinal, phase):
                    self.events.append({"scope": scope, "item_ordinal": item_ordinal, "hop_ordinal": hop_ordinal, "phase": phase})

            fake_verifier = SimpleNamespace(verify=lambda _root, expect_record=False: None)
            fake_helper = SimpleNamespace(
                check_environment=lambda _environ: None,
                load_artifact_lock=lambda _root: {"artifacts": []},
                global_state_signature=lambda _root: "stable",
                PhaseTrace=FakeTrace,
                minimal_child_environment=lambda _scratch: {},
                reject_tls_key_logging=lambda _context: None,
            )

            def install(state_value):
                signal_state["ref"] = state_value
                return real_install_signal_handlers(state_value)

            def create_state(parent_path):
                state = real_create_state(parent_path)
                state_ref["state"] = state
                return state

            def normal_cleanup(state, _deadline, *, close_fds=True):
                self.assertFalse(close_fds)
                original = state.root
                (original / "owned").write_text("owned\n", encoding="utf-8")
                moved = parent / (original.name + "-moved")
                replacement = parent / original.name
                original.rename(moved)
                replacement.mkdir(mode=0o700)
                (replacement / "foreign").write_text("foreign\n", encoding="utf-8")
                moved_ref["path"] = moved
                replacement_ref["path"] = replacement
                handler = runner.signal.getsignal(runner.signal.SIGTERM)
                handler(runner.signal.SIGTERM, None)
                raise AssertionError("SIGTERM handler did not interrupt cleanup")

            with mock.patch.object(runner, "install_signal_handlers", side_effect=install), mock.patch.object(
                runner, "load_module", side_effect=(fake_verifier, fake_helper)
            ), mock.patch.object(
                runner, "create_lifecycle_state", side_effect=create_state
            ), mock.patch.object(runner, "listener_snapshot_pipe_only", return_value="stable"), mock.patch.object(
                runner, "cleanup_lifecycle", side_effect=normal_cleanup
            ), mock.patch.object(runner, "emergency_cleanup", wraps=runner.emergency_cleanup) as emergency:
                with self.assertRaises(runner.DiagnosticError):
                    runner.run(root, parent, self.valid_gates(), deadline_seconds=5, owner_authorized=True)
            state = state_ref["state"]
            emergency.assert_called_once_with(state, mock.ANY)
            self.assertEqual((replacement_ref["path"] / "foreign").read_text(encoding="utf-8"), "foreign\n")
            self.assertTrue((moved_ref["path"] / "owned").exists())
            self.assertIsNone(state.root_fd)
            self.assertIsNone(state.parent_fd)
            self.assertFalse((root / runner.CANDIDATE_NAMESPACE / runner.RECORD_FILENAME).exists())
            runner._OWNED_LIFECYCLES.pop(state.root_identity, None)
            shutil.rmtree(moved_ref["path"])
            shutil.rmtree(replacement_ref["path"])

    def test_cleanup_deadline_crossing_does_not_open_emergency_window(self):
        root = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state_ref = {}
            clock = {"phase": "normal", "calls": 0}
            real_create_state = runner.create_lifecycle_state

            def monotonic():
                clock["calls"] += 1
                if clock["calls"] == 1:
                    return 0.0
                return 101.0 if clock["phase"] == "expired" else 1.0

            class FakeTrace:
                def __init__(self):
                    self.events = []
                    self.failures = []

                def emit(self, scope, item_ordinal, hop_ordinal, phase):
                    self.events.append({"scope": scope, "item_ordinal": item_ordinal, "hop_ordinal": hop_ordinal, "phase": phase})

            fake_verifier = SimpleNamespace(verify=lambda _root, expect_record=False: None)
            fake_helper = SimpleNamespace(
                check_environment=lambda _environ: None,
                load_artifact_lock=lambda _root: {"artifacts": []},
                global_state_signature=lambda _root: "stable",
                PhaseTrace=FakeTrace,
                minimal_child_environment=lambda _scratch: {},
                reject_tls_key_logging=lambda _context: None,
            )

            def create_state(parent_path):
                state = real_create_state(parent_path)
                state_ref["state"] = state
                return state

            def normal_cleanup(_state, _deadline, *, close_fds=True):
                self.assertFalse(close_fds)
                clock["phase"] = "expired"
                raise runner.DiagnosticError("cleanup crossed deadline")

            with mock.patch.object(runner.time, "monotonic", side_effect=monotonic), mock.patch.object(
                runner, "install_signal_handlers", return_value={1: "old"}
            ), mock.patch.object(runner, "restore_signal_handlers"), mock.patch.object(
                runner, "load_module", side_effect=(fake_verifier, fake_helper)
            ), mock.patch.object(runner, "create_lifecycle_state", side_effect=create_state), mock.patch.object(
                runner, "listener_snapshot_pipe_only", return_value="stable"
            ), mock.patch.object(runner, "cleanup_lifecycle", side_effect=normal_cleanup), mock.patch.object(
                runner, "emergency_cleanup", return_value=True
            ) as emergency:
                with self.assertRaises(runner.DiagnosticError) as raised:
                    runner.run(root, parent, self.valid_gates(), deadline_seconds=100, owner_authorized=True)
            emergency.assert_not_called()
            self.assertIn("cleanup crossed deadline", str(raised.exception.__cause__))
            state = state_ref["state"]
            self.assertIsNone(state.root_fd)
            self.assertIsNone(state.parent_fd)
            self.assertFalse((root / runner.CANDIDATE_NAMESPACE / runner.RECORD_FILENAME).exists())
            runner._OWNED_LIFECYCLES.pop(state.root_identity, None)
            shutil.rmtree(state.root)

    def test_failed_emergency_handoff_preserves_cleanup_error_and_no_record(self):
        root = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            signal_state = {}
            state_ref = {}
            real_create_state = runner.create_lifecycle_state

            class FakeTrace:
                def __init__(self):
                    self.events = []
                    self.failures = []

                def emit(self, scope, item_ordinal, hop_ordinal, phase):
                    self.events.append({"scope": scope, "item_ordinal": item_ordinal, "hop_ordinal": hop_ordinal, "phase": phase})

            fake_verifier = SimpleNamespace(verify=lambda _root, expect_record=False: None)
            fake_helper = SimpleNamespace(
                check_environment=lambda _environ: None,
                load_artifact_lock=lambda _root: {"artifacts": []},
                global_state_signature=lambda _root: "stable",
                PhaseTrace=FakeTrace,
                minimal_child_environment=lambda _scratch: {},
                reject_tls_key_logging=lambda _context: None,
            )

            def install(state_value):
                signal_state["ref"] = state_value
                return {1: "old"}

            def normal_cleanup(_state, _deadline, *, close_fds=True):
                self.assertFalse(close_fds)
                signal_state["ref"]["interrupted"] = True
                raise runner.DiagnosticError("original cleanup error")

            def create_state(parent_path):
                state = real_create_state(parent_path)
                state_ref["state"] = state
                return state

            with mock.patch.object(runner, "install_signal_handlers", side_effect=install), mock.patch.object(
                runner, "restore_signal_handlers"
            ), mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "create_lifecycle_state", side_effect=create_state
            ), mock.patch.object(runner, "listener_snapshot_pipe_only", return_value="stable"), mock.patch.object(
                runner, "cleanup_lifecycle", side_effect=normal_cleanup
            ), mock.patch.object(runner, "emergency_cleanup", side_effect=runner.DiagnosticError("emergency failed")) as emergency:
                with self.assertRaises(runner.DiagnosticError) as raised:
                    runner.run(root, parent, self.valid_gates(), deadline_seconds=5, owner_authorized=True)
            state = state_ref["state"]
            emergency.assert_called_once_with(state, mock.ANY)
            self.assertIn("original cleanup error", str(raised.exception.__cause__))
            self.assertIsNone(state.root_fd)
            self.assertIsNone(state.parent_fd)
            self.assertFalse((root / runner.CANDIDATE_NAMESPACE / runner.RECORD_FILENAME).exists())
            runner._OWNED_LIFECYCLES.pop(state.root_identity, None)
            shutil.rmtree(state.root)


if __name__ == "__main__":
    unittest.main()
