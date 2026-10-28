from __future__ import annotations

import json
import contextlib
import io
import os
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
    def setUp(self):
        self._removal_patch = mock.patch.object(
            runner, "_identity_preserving_remove", side_effect=self._synthetic_remove,
        )
        self._removal_patch.start()

    def tearDown(self):
        self._removal_patch.stop()

    @staticmethod
    def _synthetic_remove(directory_fd, name, expected, *, directory):
        current = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
        expected_identity = (expected.st_dev, expected.st_ino, expected.st_mode)
        current_identity = (current.st_dev, current.st_ino, current.st_mode)
        if current_identity != expected_identity or (
            not directory and current.st_nlink != expected.st_nlink
        ):
            raise runner.DiagnosticError("synthetic identity replacement")
        if directory:
            os.rmdir(name, dir_fd=directory_fd)
        else:
            os.unlink(name, dir_fd=directory_fd)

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
            self.assertIsNotNone(state.parent_fd)
            (state.root / "owned").write_text("x\n", encoding="utf-8")
            self.assertIsNone(runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5))
            self.assertTrue(parent.exists())
            self.assertEqual(list(parent.iterdir()), [])
            self.assertIsNone(state.parent_fd)

    def test_unavailable_identity_removal_preserves_entry_and_fails_closed(self):
        self._removal_patch.stop()
        try:
            with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
                parent = Path(name)
                parent.chmod(0o700)
                state = runner.create_lifecycle_state(parent)
                (state.root / "owned").write_text("x\n", encoding="utf-8")
                with self.assertRaises(runner.DiagnosticError):
                    runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5)
                self.assertTrue((state.root / "owned").exists())
                runner._close_all_owned_descriptors(state)
                shutil.rmtree(state.root)
        finally:
            self._removal_patch.start()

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

    def test_publication_rolls_back_marker_and_temp_after_post_link_deadline(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / runner.RECORD_FILENAME
            document = {"record_sha256": "", "value": "ok"}
            guards = iter((None, None, runner.DiagnosticError("synthetic deadline after link")))

            def fail_guard(*_args, **_kwargs):
                outcome = next(guards)
                if isinstance(outcome, BaseException):
                    raise outcome

            with mock.patch.object(runner, "guard", side_effect=fail_guard):
                with self.assertRaises(runner.DiagnosticError):
                    runner.exclusive_atomic_json(path, document, __import__("time").monotonic() + 5)
            self.assertEqual(list(directory.iterdir()), [])

    def test_unsupported_publication_removal_does_not_unlink_foreign_path(self):
        self._removal_patch.stop()
        try:
            with tempfile.TemporaryDirectory() as name:
                path = Path(name) / runner.RECORD_FILENAME
                path.write_text("owned\n", encoding="utf-8")
                identity = runner._identity(path)
                with mock.patch.object(runner.os, "unlink") as unlink:
                    self.assertFalse(runner._unlink_owned(path, identity))
                unlink.assert_not_called()
                self.assertTrue(path.exists())
        finally:
            self._removal_patch.start()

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

    def test_candidate_static_manifest_failure_stops_before_verifier_load(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "verify_candidate_static_files", side_effect=runner.DiagnosticError("drift")), mock.patch.object(
                runner, "load_module"
            ) as loader:
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
            self.assertEqual(result, "unobservable_fail_closed")
            loader.assert_not_called()

    def test_descriptor_close_error_is_fail_closed_and_retains_descriptor(self):
        state = runner.LifecycleState(Path("/tmp/owned"), Path("/tmp"), (1, 2), (1, 3), descriptors=[99])
        with mock.patch.object(runner.os, "close", side_effect=OSError("close")):
            with self.assertRaises(runner.DiagnosticError):
                runner._close_descriptors(state)
        self.assertEqual(state.descriptors, [99])

    def test_cleanup_handoff_retries_tree_after_descriptor_close_recovers(self):
        state = runner.LifecycleState(Path("/tmp/owned"), Path("/tmp"), (1, 2), (1, 3), descriptors=[99])
        with mock.patch.object(
            runner, "cleanup_lifecycle", side_effect=(runner.DiagnosticError("first close"), None),
        ) as cleanup, mock.patch.object(
            runner, "_close_all_owned_descriptors", side_effect=lambda value: value.descriptors.clear(),
        ):
            ok, error = runner.cleanup_with_handoff(state, __import__("time").monotonic() + 5)
        self.assertTrue(ok)
        self.assertIsNone(error)
        self.assertEqual(cleanup.call_count, 2)

    def test_cleanup_handoff_preserves_residue_when_descriptor_close_stays_uncertain(self):
        state = runner.LifecycleState(Path("/tmp/owned"), Path("/tmp"), (1, 2), (1, 3), descriptors=[99])
        with mock.patch.object(
            runner, "cleanup_lifecycle", side_effect=runner.DiagnosticError("tree blocked"),
        ), mock.patch.object(
            runner, "_close_all_owned_descriptors", side_effect=runner.DiagnosticError("close blocked"),
        ):
            ok, error = runner.cleanup_with_handoff(state, __import__("time").monotonic() + 5)
        self.assertFalse(ok)
        self.assertIsNotNone(error)

    def test_main_maps_keyboard_interrupt_to_exit_two(self):
        with mock.patch.object(runner, "run", side_effect=KeyboardInterrupt):
            self.assertEqual(runner.main([
                "--root", str(ROOT), "--scratch-parent", "/tmp/veronica-tf00-caller-test",
                "--project-control-review", "0/0/0", "--previous-candidate-review", "0/0/0",
                "--dispatch-review", "0/0/0", "--technical-candidate-review", "0/0/0",
            ]), 2)

    def test_signal_mask_handoff_precedes_restore_and_unmask_follows_proof(self):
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
        events = []
        listener = lambda _deadline: events.append("proof") or "stable"
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "install_signal_handlers", return_value={signal.SIGINT: "old", signal.SIGTERM: "old"}), mock.patch.object(
                runner, "verify_candidate_static_files"
            ), mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", side_effect=listener
            ), mock.patch.object(runner, "global_state_signature", return_value="stable"), mock.patch.object(
                runner, "block_control_signals", side_effect=lambda: events.append("block") or set()
            ), mock.patch.object(runner, "restore_signal_handlers", side_effect=lambda *_args: events.append("restore")), mock.patch.object(
                runner, "pending_control_signals", side_effect=lambda: events.append("pending") or set()
            ), mock.patch.object(runner, "restore_signal_mask", side_effect=lambda *_args: events.append("unmask")):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
        self.assertEqual(result, "successful-acquisition-no-output")
        self.assertLess(events.index("block"), events.index("restore"))
        self.assertLess(events.index("restore"), max(index for index, event in enumerate(events) if event == "proof"))
        self.assertGreater(events.index("unmask"), max(index for index, event in enumerate(events) if event == "proof"))

    def test_pending_control_signal_blocks_publication(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            pending = iter((set(), {signal.SIGINT}))
            with mock.patch.object(runner, "install_signal_handlers", return_value={signal.SIGINT: "old", signal.SIGTERM: "old"}), mock.patch.object(
                runner, "verify_candidate_static_files"
            ), mock.patch.object(runner, "pending_control_signals", side_effect=lambda: next(pending)), mock.patch.object(
                runner, "load_module"
            ) as loader:
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
            self.assertEqual(result, "unobservable_fail_closed")
            self.assertTrue(loader.called)

    def test_nested_entry_replacement_is_rejected_without_touching_foreign_tree(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            owned = state.root / "nested"
            owned.mkdir(mode=0o700)
            (owned / "owned").write_text("owned\n", encoding="utf-8")
            moved = state.root / "nested-moved"
            foreign = state.root / "nested"
            real_stat = runner.os.stat
            calls = {"nested": 0}

            def race_stat(path, *args, **kwargs):
                result = real_stat(path, *args, **kwargs)
                if kwargs.get("dir_fd") is not None and path == "nested":
                    calls["nested"] += 1
                    if calls["nested"] == 1:
                        owned.rename(moved)
                        foreign.mkdir(mode=0o700)
                        (foreign / "foreign").write_text("foreign\n", encoding="utf-8")
                return result

            with mock.patch.object(runner.os, "stat", side_effect=race_stat):
                with self.assertRaises(runner.DiagnosticError):
                    runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5)
            self.assertTrue((foreign / "foreign").exists())
            if state.parent_fd is not None:
                runner._close_parent_descriptor(state)
            shutil.rmtree(state.root)

    def test_regular_entry_replacement_at_removal_is_preserved(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            owned = state.root / "owned"
            owned.write_text("owned\n", encoding="utf-8")
            moved = state.root / "owned-moved"

            def race_remove(directory_fd, entry, _expected, *, directory):
                self.assertFalse(directory)
                os.rename(entry, moved.name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
                fd = os.open(entry, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory_fd)
                os.close(fd)
                raise runner.DiagnosticError("replacement before remove")

            with mock.patch.object(runner, "_identity_preserving_remove", side_effect=race_remove):
                with self.assertRaises(runner.DiagnosticError):
                    runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5)
            self.assertTrue(moved.exists())
            self.assertTrue(owned.exists())
            if state.parent_fd is not None:
                runner._close_parent_descriptor(state)
            shutil.rmtree(state.root)

    def test_directory_replacement_at_removal_is_preserved(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            owned = state.root / "nested"
            owned.mkdir(mode=0o700)
            moved = state.root / "nested-moved"

            def race_remove(directory_fd, entry, _expected, *, directory):
                self.assertTrue(directory)
                os.rename(entry, moved.name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
                os.mkdir(entry, mode=0o700, dir_fd=directory_fd)
                (state.root / entry / "foreign").write_text("foreign\n", encoding="utf-8")
                raise runner.DiagnosticError("replacement before rmdir")

            with mock.patch.object(runner, "_identity_preserving_remove", side_effect=race_remove):
                with self.assertRaises(runner.DiagnosticError):
                    runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5)
            self.assertTrue((state.root / "nested" / "foreign").exists())
            self.assertTrue(moved.exists())
            if state.parent_fd is not None:
                runner._close_parent_descriptor(state)
            shutil.rmtree(state.root)

    def test_partial_lifecycle_root_is_removed_when_root_open_fails(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            real_open = runner.os.open
            calls = {"root": 0}

            def fail_first_root(path, flags, *args, **kwargs):
                if kwargs.get("dir_fd") is not None:
                    calls["root"] += 1
                    if calls["root"] == 1:
                        raise OSError("synthetic root open failure")
                return real_open(path, flags, *args, **kwargs)

            with mock.patch.object(runner.os, "open", side_effect=fail_first_root):
                with self.assertRaises(runner.DiagnosticError):
                    runner.create_lifecycle_state(parent)
            self.assertEqual(list(parent.iterdir()), [])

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

    def test_unmask_failure_rolls_back_published_marker(self):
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
        fake_verifier = SimpleNamespace(verify=lambda *_args, **_kwargs: None, candidate_digests=verifier.candidate_digests)
        marker = PACKAGE / runner.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "verify_candidate_static_files"), mock.patch.object(
                runner, "install_signal_handlers", return_value={signal.SIGINT: "old", signal.SIGTERM: "old"}
            ), mock.patch.object(runner, "pending_control_signals", return_value=set()), mock.patch.object(
                runner, "load_module", side_effect=(fake_verifier, fake_helper)
            ), mock.patch.object(runner, "listener_snapshot_pipe_only", return_value="stable"), mock.patch.object(
                runner, "global_state_signature", return_value="stable"
            ), mock.patch.object(runner, "restore_signal_handlers"), mock.patch.object(
                runner, "restore_signal_mask", side_effect=OSError("synthetic unmask failure")
            ):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
        self.assertEqual(result, "unobservable_fail_closed")
        self.assertFalse(marker.exists())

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

    def test_signal_install_success_captures_both_previous_handlers(self):
        state = {"interrupted": False}
        with mock.patch.object(runner.signal, "getsignal", side_effect=("old-int", "old-term")), mock.patch.object(
            runner.signal, "signal", return_value=None
        ):
            previous = runner.install_signal_handlers(state)
        self.assertEqual(previous, {signal.SIGINT: "old-int", signal.SIGTERM: "old-term"})

    def test_pending_signal_api_failure_is_fail_closed(self):
        with mock.patch.object(runner.signal, "sigpending", side_effect=OSError("pending")):
            with self.assertRaises(runner.DiagnosticError):
                runner.pending_control_signals()

    def test_preflight_signal_boundary_never_loads_helper_after_interrupt(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)

            def install(state):
                state["interrupted"] = True
                return {signal.SIGINT: "old", signal.SIGTERM: "old"}

            with mock.patch.object(runner, "install_signal_handlers", side_effect=install), mock.patch.object(
                runner, "load_module"
            ) as loader:
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
        self.assertEqual(result, "unobservable_fail_closed")
        self.assertTrue(all("f3b1_successor_r4" not in str(call.args[0]) for call in loader.call_args_list))

    def test_terminal_region_code_matrix_is_closed(self):
        self.assertEqual(set(runner.TERMINAL_REGIONS), set(runner.PAIR_BY_REGION))
        for region in runner.TERMINAL_REGIONS:
            terminal = runner._terminal_for_stage(region)
            self.assertEqual(terminal["code"], runner.PAIR_BY_REGION[region])
        self.assertEqual(runner._terminal_for_stage("not-a-region")["code"], "unknown")

    def test_helper_without_phase_trace_fails_closed(self):
        fake_helper = SimpleNamespace(
            check_environment=lambda _env: None,
            load_artifact_lock=lambda _root: {"artifacts": []},
        )
        fake_verifier = SimpleNamespace(verify=lambda *_args, **_kwargs: None)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", return_value="stable"
            ), mock.patch.object(runner, "global_state_signature", return_value="stable"):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
        self.assertEqual(result, "unobservable_fail_closed")

    def test_global_state_drift_blocks_publication(self):
        artifacts = [
            {"id": item, "filename": f"{item}.bin", "size": size}
            for item, size in zip(runner.ARTIFACT_IDS, [1, 1, 1, 1, 1, 1, runner.TOTAL_ARTIFACT_BYTES - 6])
        ]
        fake_helper = SimpleNamespace(
            check_environment=lambda _env: None,
            load_artifact_lock=lambda _root: {"artifacts": artifacts},
            PhaseTrace=lambda: SimpleNamespace(emit=lambda *_args: None),
            reject_tls_key_logging=lambda _context: None,
            scratch_bytes=lambda _root: 0,
            download_artifact=mock.Mock(side_effect=OSError("synthetic acquisition failure")),
        )
        fake_verifier = SimpleNamespace(verify=lambda *_args, **_kwargs: None)
        snapshots = iter(("before", "after"))
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", return_value="stable"
            ), mock.patch.object(runner, "global_state_signature", side_effect=lambda _root: next(snapshots)):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True)
        self.assertEqual(result, "unobservable_fail_closed")

    def test_artifact_order_and_size_mismatch_fails_closed(self):
        bad = {"artifacts": [{"id": runner.ARTIFACT_IDS[0], "size": 1}]}
        with self.assertRaises(runner.DiagnosticError):
            runner._validate_artifact_lock(bad)

    def test_parent_identity_change_blocks_cleanup(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent)
            moved = parent.with_name(parent.name + "-moved")
            parent.rename(moved)
            replacement = moved.with_name(parent.name)
            replacement.mkdir(mode=0o700)
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5)
            if state.parent_fd is not None:
                runner._close_parent_descriptor(state)
            shutil.rmtree(state.root, ignore_errors=True)
            shutil.rmtree(replacement, ignore_errors=True)
            shutil.rmtree(moved, ignore_errors=True)

    def test_unreaped_child_blocks_cleanup(self):
        class Child:
            def poll(self):
                return None
            def terminate(self):
                return None
            def wait(self, timeout=None):
                return None

        state = runner.LifecycleState(Path("/tmp/owned"), Path("/tmp"), (1, 2), (1, 3), children=[Child()])
        with self.assertRaises(runner.DiagnosticError):
            runner._reap_children(state, __import__("time").monotonic() + 0.01)


if __name__ == "__main__":
    unittest.main()
