from __future__ import annotations

import json
import contextlib
import io
import shutil
import signal
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE.parents[2]
import sys

sys.path.insert(0, str(PACKAGE))
import execute_no_record_diagnostic as runner  # noqa: E402
import verify_no_record_diagnostic_unit as verifier  # noqa: E402


class ExecuteNoRecordTests(unittest.TestCase):
    @staticmethod
    def gates() -> dict[str, str]:
        return {key: "0/0/0" for key in runner.REVIEW_GATE_KEYS}

    def test_gate_order_and_values_are_exact(self):
        runner.validate_gates(self.gates())
        with self.assertRaises(runner.DiagnosticError):
            runner.validate_gates({"previous_candidate": "0/0/0", "project_control": "0/0/0", "dispatch": "0/0/0", "technical_candidate": "0/0/0"})
        bad = self.gates()
        bad["dispatch"] = "0/1/0"
        with self.assertRaises(runner.DiagnosticError):
            runner.validate_gates(bad)

    def test_region_code_pairs_and_partition_are_closed(self):
        self.assertEqual(set(runner.PAIR_BY_REGION), set(runner.TERMINAL_REGIONS))
        self.assertNotIn("cli-argument", runner.RECORDABLE_REGIONS)
        self.assertIn("acquisition-before-record", runner.RECORDABLE_REGIONS)
        for region, code in runner.PAIR_BY_REGION.items():
            self.assertEqual(runner._terminal_for_stage(region)["code"], code)

    def test_signal_partial_install_rolls_back(self):
        state = {"interrupted": False}
        with mock.patch.object(runner.signal, "getsignal", side_effect=("old-int", "old-term")), mock.patch.object(
            runner.signal, "signal", side_effect=(None, OSError("install"), OSError("rollback"))
        ):
            with self.assertRaises(runner.DiagnosticError) as raised:
                runner.install_signal_handlers(state)
        self.assertIn("rollback", str(raised.exception))

    def test_argument_parser_failure_is_exit_two_and_creates_no_output(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(runner.main(["--root", str(ROOT)]), 2)
        self.assertFalse((PACKAGE / runner.RECORD_FILENAME).exists())

    def test_deadline_guard_is_fail_closed(self):
        with self.assertRaises(runner.DiagnosticError):
            runner.guard(__import__("time").monotonic() - 1)

    def test_cleanup_never_removes_caller_parent(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            (state.root / "owned").write_text("x\n", encoding="utf-8")
            self.assertIsNone(runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5))
            self.assertTrue(parent.exists())
            self.assertEqual(list(parent.iterdir()), [])

    def test_cleanup_rejects_replaced_root_and_preserves_foreign_directory(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            original = state.root
            moved = parent / (original.name + "-moved")
            replacement = parent / original.name
            original.rename(moved)
            replacement.mkdir(mode=0o700)
            (replacement / "foreign").write_text("foreign\n", encoding="utf-8")
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5)
            self.assertTrue(replacement.exists())
            self.assertEqual((replacement / "foreign").read_text(encoding="utf-8"), "foreign\n")
            self.assertTrue((moved).exists())
            shutil.rmtree(moved)
            shutil.rmtree(replacement)

    def test_scratch_parent_must_be_direct_private_temp_child(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            nested = parent / "nested"
            nested.mkdir(mode=0o700)
            with self.assertRaises(runner.DiagnosticError):
                runner.validate_scratch_parent(nested)

    def test_atomic_publication_is_exclusive_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / runner.RECORD_FILENAME
            document = {"record_sha256": "", "value": "ok"}
            runner.exclusive_atomic_json(path, document, __import__("time").monotonic() + 5)
            self.assertTrue(path.is_file())
            self.assertEqual([item.name for item in directory.iterdir()], [runner.RECORD_FILENAME])
            with self.assertRaises(runner.DiagnosticError):
                runner.exclusive_atomic_json(path, document, __import__("time").monotonic() + 5)

    def test_owned_publication_rollback_requires_identity(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / runner.RECORD_FILENAME
            document = {"record_sha256": "", "value": "ok"}
            identity = runner.exclusive_atomic_json(path, document, __import__("time").monotonic() + 5)
            self.assertFalse(runner._unlink_owned(path, (identity[0], identity[1] + 1)))
            self.assertTrue(path.exists())
            self.assertTrue(runner._unlink_owned(path, identity))
            self.assertFalse(path.exists())

    def test_emergency_cleanup_reaps_owned_child_and_preserves_parent(self):
        class Child:
            def __init__(self):
                self.done = False
            def poll(self):
                return 0 if self.done else None
            def terminate(self):
                self.done = True
            def wait(self, timeout=None):
                self.done = True

        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            state.children.append(Child())
            self.assertTrue(runner.emergency_cleanup(state, __import__("time").monotonic() + 5))
            self.assertTrue(parent.exists())

    def test_build_envelope_is_canonical_and_redacted(self):
        terminal = runner._terminal_for_stage("acquisition-before-record")
        document = runner._build_envelope(ROOT, terminal, verifier)
        encoded = runner.canonical_json_bytes(document)
        self.assertEqual(document["record_sha256"], runner.digest(runner.canonical_json_bytes(document, omit_record_digest=True)))
        self.assertEqual(json.loads(encoded.decode("utf-8")), document)
        for forbidden in ("raw_exception", "headers", "credential", "absolute_path", "pid", "socket", "TRANSFER_FAILURE_RECORD"):
            self.assertNotIn(forbidden, encoded.decode("utf-8"))

    def test_owner_gate_stops_before_helper_loader(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module") as loader:
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=False)
            self.assertEqual(result, "unobservable_fail_closed")
            loader.assert_not_called()

    def test_signal_arrival_after_install_stops_before_helper_load(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            def interrupted(state):
                state["interrupted"] = True
                return {}

            with mock.patch.object(runner, "install_signal_handlers", side_effect=interrupted), mock.patch.object(
                runner, "load_module"
            ) as loader:
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
            self.assertEqual(result, "unobservable_fail_closed")
            self.assertTrue(all("f3b1_successor_r4" not in str(call.args[0]) for call in loader.call_args_list))

    def test_synthetic_success_has_no_output(self):
        class FakeTrace:
            def emit(self, *_args):
                return None

        fake_helper = SimpleNamespace(
            check_environment=lambda _env: None,
            load_artifact_lock=lambda _root: {"artifacts": [
                {"id": item, "filename": f"{item}.bin", "size": size}
                for item, size in zip(runner.ARTIFACT_IDS, [1, 1, 1, 1, 1, 1, runner.TOTAL_ARTIFACT_BYTES - 6])
            ]},
            PhaseTrace=FakeTrace,
            reject_tls_key_logging=lambda _context: None,
            scratch_bytes=lambda _root: 0,
            download_artifact=lambda *_args, **_kwargs: None,
        )
        fake_verifier = SimpleNamespace(verify=lambda *_args, **_kwargs: None)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", return_value="stable"
            ), mock.patch.object(runner, "global_state_signature", return_value="stable"):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
            self.assertEqual(result, "successful-acquisition-no-output")
            self.assertFalse((PACKAGE / runner.RECORD_FILENAME).exists())

    def test_synthetic_acquisition_failure_publishes_only_finite_envelope(self):
        class FakeTrace:
            def emit(self, *_args):
                return None

        fake_helper = SimpleNamespace(
            check_environment=lambda _env: None,
            load_artifact_lock=lambda _root: {"artifacts": [
                {"id": item, "filename": f"{item}.bin", "size": size}
                for item, size in zip(runner.ARTIFACT_IDS, [1, 1, 1, 1, 1, 1, runner.TOTAL_ARTIFACT_BYTES - 6])
            ]},
            PhaseTrace=FakeTrace,
            reject_tls_key_logging=lambda _context: None,
            scratch_bytes=lambda _root: 0,
            download_artifact=mock.Mock(side_effect=OSError("secret URL and errno must not persist")),
        )
        fake_verifier = SimpleNamespace(verify=lambda *_args, **_kwargs: None, candidate_digests=verifier.candidate_digests)
        marker = PACKAGE / runner.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", return_value="stable"
            ), mock.patch.object(runner, "global_state_signature", return_value="stable"):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
            self.assertEqual(result, "terminal-envelope-published")
            record = json.loads(marker.read_text(encoding="utf-8"))
            self.assertEqual(record["terminal"], {"region": "acquisition-before-record", "code": "acquisition-unrecordable", "visibility": "candidate-private"})
            self.assertEqual(record["cleanup_complete"], True)
            marker.unlink()

    def test_final_verifier_failure_rolls_back_marker(self):
        class FakeTrace:
            def emit(self, *_args):
                return None

        fake_helper = SimpleNamespace(
            check_environment=lambda _env: None,
            load_artifact_lock=lambda _root: {"artifacts": [
                {"id": item, "filename": f"{item}.bin", "size": size}
                for item, size in zip(runner.ARTIFACT_IDS, [1, 1, 1, 1, 1, 1, runner.TOTAL_ARTIFACT_BYTES - 6])
            ]},
            PhaseTrace=FakeTrace,
            reject_tls_key_logging=lambda _context: None,
            scratch_bytes=lambda _root: 0,
            download_artifact=mock.Mock(side_effect=OSError("synthetic acquisition failure")),
        )

        def verify(*_args, **kwargs):
            if kwargs.get("expect_envelope"):
                raise verifier.VerificationError("synthetic final verifier failure")

        fake_verifier = SimpleNamespace(verify=verify, candidate_digests=verifier.candidate_digests)
        marker = PACKAGE / runner.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", return_value="stable"
            ), mock.patch.object(runner, "global_state_signature", return_value="stable"):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
        self.assertEqual(result, "unobservable_fail_closed")
        self.assertFalse(marker.exists())

    def test_listener_drift_blocks_publication(self):
        class FakeTrace:
            def emit(self, *_args):
                return None

        fake_helper = SimpleNamespace(
            check_environment=lambda _env: None,
            load_artifact_lock=lambda _root: {"artifacts": [
                {"id": item, "filename": f"{item}.bin", "size": size}
                for item, size in zip(runner.ARTIFACT_IDS, [1, 1, 1, 1, 1, 1, runner.TOTAL_ARTIFACT_BYTES - 6])
            ]},
            PhaseTrace=FakeTrace,
            reject_tls_key_logging=lambda _context: None,
            scratch_bytes=lambda _root: 0,
            download_artifact=mock.Mock(side_effect=OSError("unrecordable")),
        )
        fake_verifier = SimpleNamespace(verify=lambda *_args, **_kwargs: None, candidate_digests=verifier.candidate_digests)
        snapshots = iter(("before", "after"))
        marker = PACKAGE / runner.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", side_effect=lambda _d: next(snapshots)
            ), mock.patch.object(runner, "global_state_signature", return_value="stable"):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
        self.assertEqual(result, "unobservable_fail_closed")
        self.assertFalse(marker.exists())


if __name__ == "__main__":
    unittest.main()
