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
    def _synthetic_prepare_publication(path, data, deadline, verify_bytes):
        runner.guard(deadline, "synthetic publication deadline expired")
        if path.exists() or path.is_symlink():
            raise runner.DiagnosticError("synthetic final name is not absent")
        temporary = path.with_name("." + path.name + ".synthetic.tmp")
        descriptor = os.open(temporary, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
        owned = None
        prepared = False
        try:
            owned = os.fstat(descriptor)
            written = os.write(descriptor, data)
            if written != len(data):
                raise runner.DiagnosticError("synthetic publication short write")
            os.fsync(descriptor)
            expected = os.fstat(descriptor)
            os.lseek(descriptor, 0, os.SEEK_SET)
            reread = os.read(descriptor, len(data) + 1)
            if reread != data:
                raise runner.DiagnosticError("synthetic staged bytes changed")
            verify_bytes(reread)
            parent_fd = os.open(path.parent, runner._directory_open_flags())
            try:
                current = os.stat(temporary.name, dir_fd=parent_fd, follow_symlinks=False)
            finally:
                os.close(parent_fd)
            if (current.st_dev, current.st_ino, current.st_mode) != (
                expected.st_dev, expected.st_ino, expected.st_mode,
            ):
                raise runner.DiagnosticError("synthetic source identity changed")
            runner.guard(deadline, "synthetic publication deadline expired")
            prepared = True
        finally:
            os.close(descriptor)
            if not prepared and (temporary.exists() or temporary.is_symlink()):
                parent_fd = os.open(path.parent, runner._directory_open_flags())
                try:
                    expected = owned or os.stat(
                        temporary.name, dir_fd=parent_fd, follow_symlinks=False,
                    )
                    ExecuteNoRecordTests._synthetic_remove(
                        parent_fd, temporary.name, expected, directory=False,
                    )
                finally:
                    os.close(parent_fd)

        assert owned is not None

        def commit():
            parent_fd = os.open(path.parent, runner._directory_open_flags())
            try:
                current = os.stat(temporary.name, dir_fd=parent_fd, follow_symlinks=False)
                if (current.st_dev, current.st_ino, current.st_mode) != (
                    owned.st_dev, owned.st_ino, owned.st_mode,
                ):
                    raise runner.DiagnosticError("synthetic source identity changed")
                try:
                    os.stat(path.name, dir_fd=parent_fd, follow_symlinks=False)
                except FileNotFoundError:
                    pass
                else:
                    raise runner.DiagnosticError("synthetic final name is not absent")
                runner.guard(deadline, "synthetic publication deadline expired")
            finally:
                os.close(parent_fd)
            os.rename(temporary, path)

        return runner.PreparedPublication(commit)

    def capability(self):
        return runner.FilesystemSafetyCapability(
            remove_entry=self._synthetic_remove,
            prepare_publication=self._synthetic_prepare_publication,
        )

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
            state = runner.create_lifecycle_state(parent, capability=self.capability())
            self.assertIsNotNone(state.parent_fd)
            (state.root / "owned").write_text("x\n", encoding="utf-8")
            self.assertIsNone(runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5, self.capability()))
            self.assertTrue(parent.exists())
            self.assertEqual(list(parent.iterdir()), [])
            self.assertIsNone(state.parent_fd)

    def test_unavailable_identity_removal_preserves_entry_and_fails_closed(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent, capability=self.capability())
            (state.root / "owned").write_text("x\n", encoding="utf-8")
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(
                    state, __import__("time").monotonic() + 5,
                    runner.DEFAULT_FILESYSTEM_CAPABILITY,
                )
            self.assertTrue((state.root / "owned").exists())
            runner._close_all_owned_descriptors(state)
            shutil.rmtree(state.root)

    def test_false_or_exception_removal_preserves_persistent_residue(self):
        for outcome in (False, runner.DiagnosticError("remove")):
            with self.subTest(outcome=type(outcome).__name__), tempfile.TemporaryDirectory(
                prefix="veronica-tf00-caller-",
            ) as name:
                parent = Path(name)
                parent.chmod(0o700)
                state = runner.create_lifecycle_state(parent, capability=self.capability())
                residue = state.root / "owned"
                residue.write_text("x\n", encoding="utf-8")

                def remove(*_args, **_kwargs):
                    if isinstance(outcome, BaseException):
                        raise outcome
                    return outcome

                capability = runner.FilesystemSafetyCapability(
                    remove_entry=remove,
                    prepare_publication=self._synthetic_prepare_publication,
                )
                with self.assertRaises(runner.DiagnosticError):
                    runner.cleanup_lifecycle(
                        state, __import__("time").monotonic() + 5, capability,
                    )
                self.assertEqual(residue.read_text(encoding="utf-8"), "x\n")
                runner._close_all_owned_descriptors(state)
                shutil.rmtree(state.root)

    def test_cleanup_rejects_replaced_root_and_preserves_foreign_directory(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent, capability=self.capability())
            original = state.root
            moved = parent / (original.name + "-moved")
            replacement = parent / original.name
            original.rename(moved)
            replacement.mkdir(mode=0o700)
            (replacement / "foreign").write_text("foreign\n", encoding="utf-8")
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5, self.capability())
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

    def test_atomic_publication_is_exclusive_last_commit_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / runner.RECORD_FILENAME
            document = {"record_sha256": "", "value": "ok"}
            calls = []
            verify_bytes = lambda data: calls.append(data)
            prepared = runner.prepare_verified_json(
                path, document, __import__("time").monotonic() + 5,
                self.capability(), verify_bytes,
            )
            prepared.commit()
            self.assertTrue(path.is_file())
            self.assertEqual([item.name for item in directory.iterdir()], [runner.RECORD_FILENAME])
            self.assertEqual(calls, [path.read_bytes(), path.read_bytes()])
            with self.assertRaises(runner.DiagnosticError):
                runner.prepare_verified_json(
                    path, document, __import__("time").monotonic() + 5,
                    self.capability(), verify_bytes,
                )

    def test_precommit_verifier_failure_creates_no_marker_or_temp(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / runner.RECORD_FILENAME
            document = {"record_sha256": "", "value": "ok"}
            with self.assertRaises(runner.DiagnosticError):
                runner.prepare_verified_json(
                    path, document, __import__("time").monotonic() + 5,
                    self.capability(), mock.Mock(side_effect=verifier.VerificationError("invalid")),
                )
            self.assertEqual(list(directory.iterdir()), [])

    def test_default_capability_fails_before_filesystem_creation(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with self.assertRaises(runner.DiagnosticError):
                runner.create_lifecycle_state(parent)
            self.assertEqual(list(parent.iterdir()), [])

    def test_unsupported_publication_capability_never_creates_final_name(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / runner.RECORD_FILENAME
            document = {"record_sha256": "", "value": "ok"}
            with self.assertRaises(runner.DiagnosticError):
                runner.prepare_verified_json(
                    path, document, __import__("time").monotonic() + 5,
                    runner.DEFAULT_FILESYSTEM_CAPABILITY, lambda _data: None,
                )
            self.assertFalse(path.exists())

    def test_publication_capability_false_and_exception_leave_final_absent(self):
        document = {"record_sha256": "", "value": "ok"}
        for outcome in (False, runner.DiagnosticError("synthetic staging failure")):
            with self.subTest(outcome=type(outcome).__name__), tempfile.TemporaryDirectory() as name:
                path = Path(name) / runner.RECORD_FILENAME

                def prepare(*_args):
                    if isinstance(outcome, BaseException):
                        raise outcome
                    return outcome

                capability = runner.FilesystemSafetyCapability(
                    remove_entry=self._synthetic_remove, prepare_publication=prepare,
                )
                with self.assertRaises(runner.DiagnosticError):
                    runner.prepare_verified_json(
                        path, document, __import__("time").monotonic() + 5,
                        capability, lambda _data: None,
                    )
                self.assertFalse(path.exists())

    def test_false_raw_byte_verifier_stops_before_staging(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / runner.RECORD_FILENAME
            prepare = mock.Mock()
            capability = runner.FilesystemSafetyCapability(
                remove_entry=self._synthetic_remove, prepare_publication=prepare,
            )
            with self.assertRaises(runner.DiagnosticError):
                runner.prepare_verified_json(
                    path, {"record_sha256": "", "value": "ok"},
                    __import__("time").monotonic() + 5, capability, lambda _data: False,
                )
            prepare.assert_not_called()
            self.assertEqual(list(path.parent.iterdir()), [])

    def test_same_inode_staged_byte_drift_is_rejected_before_commit(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / runner.RECORD_FILENAME
            document = {"record_sha256": "", "value": "ok"}
            verified = []

            def verify_bytes(data):
                if verified and data != verified[0]:
                    raise verifier.VerificationError("staged bytes drifted")
                verified.append(data)

            def drift(path, data, _deadline, verify):
                temporary = path.with_name(".drift.tmp")
                descriptor = os.open(temporary, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
                try:
                    os.write(descriptor, data)
                    inode = os.fstat(descriptor).st_ino
                    os.lseek(descriptor, 0, os.SEEK_SET)
                    os.write(descriptor, b"X")
                    self.assertEqual(os.fstat(descriptor).st_ino, inode)
                    os.lseek(descriptor, 0, os.SEEK_SET)
                    verify(os.read(descriptor, len(data)))
                finally:
                    os.close(descriptor)
                    parent_fd = os.open(path.parent, runner._directory_open_flags())
                    try:
                        self._synthetic_remove(
                            parent_fd, temporary.name,
                            os.stat(temporary.name, dir_fd=parent_fd, follow_symlinks=False),
                            directory=False,
                        )
                    finally:
                        os.close(parent_fd)

            capability = runner.FilesystemSafetyCapability(
                remove_entry=self._synthetic_remove, prepare_publication=drift,
            )
            with self.assertRaises(verifier.VerificationError):
                runner.prepare_verified_json(
                    path, document, __import__("time").monotonic() + 5,
                    capability, verify_bytes,
                )
            self.assertFalse(path.exists())
            self.assertEqual(len(verified), 1)

    def test_staged_write_flush_pin_and_reread_failures_leave_final_absent(self):
        failures = {
            "short-write": mock.patch.object(os, "write", return_value=0),
            "write-error": mock.patch.object(os, "write", side_effect=OSError("write")),
            "flush-error": mock.patch.object(os, "fsync", side_effect=OSError("flush")),
            "pin-error": mock.patch.object(os, "fstat", side_effect=OSError("pin")),
            "seek-error": mock.patch.object(os, "lseek", side_effect=OSError("seek")),
            "reread-error": mock.patch.object(os, "read", side_effect=OSError("reread")),
            "reread-mismatch": mock.patch.object(os, "read", return_value=b"different"),
        }
        document = {"record_sha256": "", "value": "ok"}
        for label, operation in failures.items():
            with self.subTest(failure=label), tempfile.TemporaryDirectory() as name:
                path = Path(name) / runner.RECORD_FILENAME
                with operation, self.assertRaises((runner.DiagnosticError, OSError)):
                    runner.prepare_verified_json(
                        path, document, __import__("time").monotonic() + 5,
                        self.capability(), lambda _data: None,
                    )
                self.assertFalse(path.exists())

    def test_source_replacement_after_prepare_is_rejected_before_commit(self):
        with tempfile.TemporaryDirectory() as name:
            directory = Path(name)
            path = directory / runner.RECORD_FILENAME
            prepared = runner.prepare_verified_json(
                path, {"record_sha256": "", "value": "ok"},
                __import__("time").monotonic() + 5, self.capability(), lambda _data: None,
            )
            temporary = directory / ("." + runner.RECORD_FILENAME + ".synthetic.tmp")
            moved = directory / ".owned-moved.tmp"
            temporary.rename(moved)
            temporary.write_text("foreign\n", encoding="utf-8")
            with self.assertRaises(runner.DiagnosticError):
                prepared.commit()
            self.assertFalse(path.exists())

    def test_publication_parent_drift_after_prepare_is_rejected(self):
        with tempfile.TemporaryDirectory() as base:
            parent = Path(base) / "publication"
            parent.mkdir()
            path = parent / runner.RECORD_FILENAME
            prepared = runner.prepare_verified_json(
                path, {"record_sha256": "", "value": "ok"},
                __import__("time").monotonic() + 5, self.capability(), lambda _data: None,
            )
            moved = parent.with_name("publication-owned")
            parent.rename(moved)
            parent.mkdir()
            with self.assertRaises((runner.DiagnosticError, OSError)):
                prepared.commit()
            self.assertFalse(path.exists())
            self.assertTrue((moved / ("." + runner.RECORD_FILENAME + ".synthetic.tmp")).exists())

    def test_candidate_source_contains_no_hard_link_publication(self):
        source = Path(runner.__file__).read_text(encoding="utf-8")
        self.assertNotIn("os.link(", source)

    def test_deadline_crossing_during_prepare_or_commit_never_publishes(self):
        document = {"record_sha256": "", "value": "ok"}
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / runner.RECORD_FILENAME
            guards = [None, None, None, runner.DiagnosticError("deadline")]
            with mock.patch.object(runner, "guard", side_effect=guards):
                with self.assertRaises(runner.DiagnosticError):
                    runner.prepare_verified_json(
                        path, document, __import__("time").monotonic() + 5,
                        self.capability(), lambda _data: None,
                    )
            self.assertFalse(path.exists())

        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / runner.RECORD_FILENAME
            prepared = runner.prepare_verified_json(
                path, document, __import__("time").monotonic() + 5,
                self.capability(), lambda _data: None,
            )
            with mock.patch.object(
                runner, "guard", side_effect=runner.DiagnosticError("deadline"),
            ), self.assertRaises(runner.DiagnosticError):
                prepared.commit()
            self.assertFalse(path.exists())

    def test_final_name_replacement_prevents_synthetic_commit(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / runner.RECORD_FILENAME
            document = {"record_sha256": "", "value": "ok"}

            def replaced(path, _data, _deadline, _verify):
                def commit():
                    path.write_text("foreign\n", encoding="utf-8")
                    raise runner.DiagnosticError("synthetic final replacement")

                return runner.PreparedPublication(commit)

            capability = runner.FilesystemSafetyCapability(
                remove_entry=self._synthetic_remove, prepare_publication=replaced,
            )
            prepared = runner.prepare_verified_json(
                path, document, __import__("time").monotonic() + 5,
                capability, lambda _data: None,
            )
            with self.assertRaises(runner.DiagnosticError):
                prepared.commit()
            self.assertEqual(path.read_text(encoding="utf-8"), "foreign\n")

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
            state = runner.create_lifecycle_state(parent, capability=self.capability())
            state.children.append(Child())
            self.assertTrue(runner.emergency_cleanup(state, __import__("time").monotonic() + 5, self.capability()))
            self.assertTrue(parent.exists())

    def test_build_envelope_is_canonical_and_redacted(self):
        terminal = runner._terminal_for_stage("acquisition-before-record")
        document = runner._build_envelope(ROOT, terminal, verifier)
        encoded = runner.canonical_json_bytes(document)
        self.assertEqual(document["record_sha256"], runner.digest(runner.canonical_json_bytes(document, omit_record_digest=True)))
        self.assertEqual(json.loads(encoded.decode("utf-8")), document)
        for forbidden in (
            "raw_exception", "https://", "?query=", "headers", "response_data", "credential",
            "absolute_path", "/users/", "pid", "socket", "timestamp", "workflow_id",
            "history_id", "disposition", "report", "selection", "maturity",
            "transfer_failure_record",
        ):
            self.assertNotIn(forbidden, encoded.decode("utf-8").lower())

    def test_owner_gate_stops_before_helper_loader(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module") as loader:
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=False, filesystem_capability=self.capability())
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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
            self.assertEqual(result, "unobservable_fail_closed")
            self.assertTrue(all("f3b1_successor_r4" not in str(call.args[0]) for call in loader.call_args_list))

    def test_candidate_static_manifest_failure_stops_before_verifier_load(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "verify_candidate_static_files", side_effect=runner.DiagnosticError("drift")), mock.patch.object(
                runner, "load_module"
            ) as loader:
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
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
            ok, error = runner.cleanup_with_handoff(state, __import__("time").monotonic() + 5, self.capability())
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
            ok, error = runner.cleanup_with_handoff(state, __import__("time").monotonic() + 5, self.capability())
        self.assertFalse(ok)
        self.assertIsNotNone(error)

    def test_main_maps_keyboard_interrupt_to_exit_two(self):
        with mock.patch.object(runner, "run", side_effect=KeyboardInterrupt):
            self.assertEqual(runner.main([
                "--root", str(ROOT), "--scratch-parent", "/tmp/veronica-tf00-caller-test",
                "--project-control-review", "0/0/0", "--previous-candidate-review", "0/0/0",
                "--dispatch-review", "0/0/0", "--technical-candidate-review", "0/0/0",
            ]), 2)

    def test_signal_mask_handoff_completes_before_final_proof(self):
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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
        self.assertEqual(result, "successful-acquisition-no-output")
        self.assertLess(events.index("block"), events.index("restore"))
        self.assertLess(events.index("restore"), events.index("unmask"))
        self.assertLess(events.index("unmask"), max(index for index, event in enumerate(events) if event == "proof"))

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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
            self.assertEqual(result, "unobservable_fail_closed")
            self.assertTrue(loader.called)

    def test_nested_entry_replacement_is_rejected_without_touching_foreign_tree(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent, capability=self.capability())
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
                    runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5, self.capability())
            self.assertTrue((foreign / "foreign").exists())
            if state.parent_fd is not None:
                runner._close_parent_descriptor(state)
            shutil.rmtree(state.root)

    def test_regular_entry_replacement_at_removal_is_preserved(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent, capability=self.capability())
            owned = state.root / "owned"
            owned.write_text("owned\n", encoding="utf-8")
            moved = state.root / "owned-moved"

            def race_remove(directory_fd, entry, _expected, *, directory):
                self.assertFalse(directory)
                os.rename(entry, moved.name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
                fd = os.open(entry, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory_fd)
                os.close(fd)
                raise runner.DiagnosticError("replacement before remove")

            capability = runner.FilesystemSafetyCapability(
                remove_entry=race_remove, prepare_publication=self._synthetic_prepare_publication,
            )
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5, capability)
            self.assertTrue(moved.exists())
            self.assertTrue(owned.exists())
            if state.parent_fd is not None:
                runner._close_parent_descriptor(state)
            shutil.rmtree(state.root)

    def test_directory_replacement_at_removal_is_preserved(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent, capability=self.capability())
            owned = state.root / "nested"
            owned.mkdir(mode=0o700)
            moved = state.root / "nested-moved"

            def race_remove(directory_fd, entry, _expected, *, directory):
                self.assertTrue(directory)
                os.rename(entry, moved.name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
                os.mkdir(entry, mode=0o700, dir_fd=directory_fd)
                (state.root / entry / "foreign").write_text("foreign\n", encoding="utf-8")
                raise runner.DiagnosticError("replacement before rmdir")

            capability = runner.FilesystemSafetyCapability(
                remove_entry=race_remove, prepare_publication=self._synthetic_prepare_publication,
            )
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5, capability)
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
                    runner.create_lifecycle_state(parent, capability=self.capability())
            self.assertEqual(list(parent.iterdir()), [])

    def test_setup_rollback_preserves_replacement_foreign_directory(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            real_open = runner.os.open
            calls = {"root": 0}
            moved_name = "owned-moved"

            def fail_first_root(path, flags, *args, **kwargs):
                if kwargs.get("dir_fd") is not None:
                    calls["root"] += 1
                    if calls["root"] == 1:
                        raise OSError("synthetic root open failure")
                return real_open(path, flags, *args, **kwargs)

            def replace_before_remove(directory_fd, entry, _expected, *, directory):
                self.assertTrue(directory)
                os.rename(entry, moved_name, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
                os.mkdir(entry, mode=0o700, dir_fd=directory_fd)
                raise runner.DiagnosticError("synthetic setup replacement")

            capability = runner.FilesystemSafetyCapability(
                remove_entry=replace_before_remove, prepare_publication=self._synthetic_prepare_publication,
            )
            with mock.patch.object(runner.os, "open", side_effect=fail_first_root):
                with self.assertRaises(runner.DiagnosticError):
                    runner.create_lifecycle_state(parent, capability=capability)
            entries = list(parent.iterdir())
            self.assertEqual(len(entries), 2)
            self.assertTrue((parent / moved_name).is_dir())
            foreign = next(item for item in entries if item.name != moved_name)
            self.assertTrue(foreign.is_dir())
            shutil.rmtree(parent / moved_name)
            shutil.rmtree(foreign)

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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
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
        fake_verifier = SimpleNamespace(
            verify=lambda *_args, **_kwargs: None,
            verify_envelope_bytes=lambda *_args, **_kwargs: None,
            candidate_digests=verifier.candidate_digests,
        )
        marker = PACKAGE / runner.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", return_value="stable"
            ), mock.patch.object(runner, "global_state_signature", return_value="stable"):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
            self.assertEqual(result, "terminal-envelope-published")
            record = json.loads(marker.read_text(encoding="utf-8"))
            self.assertEqual(record["terminal"], {"region": "acquisition-before-record", "code": "acquisition-unrecordable", "visibility": "candidate-private"})
            self.assertEqual(record["cleanup_complete"], True)
            marker.unlink()

    def test_unmask_failure_occurs_before_any_marker(self):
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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
        self.assertEqual(result, "unobservable_fail_closed")
        self.assertFalse(marker.exists())

    def test_raw_byte_verifier_failure_prevents_marker(self):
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

        fake_verifier = SimpleNamespace(
            verify=lambda *_args, **_kwargs: None,
            verify_envelope_bytes=mock.Mock(
                side_effect=verifier.VerificationError("synthetic raw-byte verifier failure"),
            ),
            candidate_digests=verifier.candidate_digests,
        )
        marker = PACKAGE / runner.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "load_module", side_effect=(fake_verifier, fake_helper)), mock.patch.object(
                runner, "listener_snapshot_pipe_only", return_value="stable"
            ), mock.patch.object(runner, "global_state_signature", return_value="stable"):
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
        self.assertEqual(result, "unobservable_fail_closed")
        self.assertFalse(marker.exists())

    def test_false_candidate_verifier_result_fails_before_helper_load(self):
        fake_verifier = SimpleNamespace(verify=lambda *_args, **_kwargs: False)
        marker = PACKAGE / runner.RECORD_FILENAME
        marker.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            with mock.patch.object(runner, "verify_candidate_static_files"), mock.patch.object(
                runner, "load_module", return_value=fake_verifier,
            ) as loader:
                result = runner.run(
                    ROOT, parent, self.gates(), owner_authorized=True,
                    filesystem_capability=self.capability(),
                )
        self.assertEqual(result, "unobservable_fail_closed")
        self.assertEqual(loader.call_count, 1)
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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
        self.assertEqual(result, "unobservable_fail_closed")
        self.assertFalse(marker.exists())

    def test_signal_install_success_captures_both_previous_handlers(self):
        state = {"interrupted": False}
        with mock.patch.object(runner.signal, "getsignal", side_effect=("old-int", "old-term")), mock.patch.object(
            runner.signal, "signal", return_value=None
        ):
            previous = runner.install_signal_handlers(state)
        self.assertEqual(previous, {signal.SIGINT: "old-int", signal.SIGTERM: "old-term"})

    def test_signal_delivered_during_mask_establishment_is_latched(self):
        state = {"interrupted": False}

        def block():
            state["interrupted"] = True
            return set()

        with mock.patch.object(runner, "block_control_signals", side_effect=block), mock.patch.object(
            runner, "pending_control_signals", return_value=set()
        ), mock.patch.object(runner, "restore_signal_handlers") as restore, mock.patch.object(
            runner, "restore_signal_mask"
        ) as unmask:
            with self.assertRaises(runner.DiagnosticError):
                runner.restore_signal_ownership(
                    {signal.SIGINT: "old", signal.SIGTERM: "old"}, state,
                    __import__("time").monotonic() + 5,
                )
        restore.assert_called_once()
        unmask.assert_called_once()

    def test_signal_pending_after_handler_restore_fails_before_handoff(self):
        pending = iter((set(), {signal.SIGTERM}))
        with mock.patch.object(runner, "block_control_signals", return_value=set()), mock.patch.object(
            runner, "pending_control_signals", side_effect=lambda: next(pending)
        ), mock.patch.object(runner, "restore_signal_handlers") as restore, mock.patch.object(
            runner, "restore_signal_mask"
        ) as unmask:
            with self.assertRaises(runner.DiagnosticError):
                runner.restore_signal_ownership(
                    {signal.SIGINT: "old", signal.SIGTERM: "old"}, {"interrupted": False},
                    __import__("time").monotonic() + 5,
                )
        restore.assert_called_once()
        unmask.assert_called_once()

    def test_handler_restoration_false_or_exception_still_hands_off_and_fails(self):
        for outcome in (False, OSError("restore")):
            with self.subTest(outcome=type(outcome).__name__), mock.patch.object(
                runner, "block_control_signals", return_value=set(),
            ), mock.patch.object(
                runner, "pending_control_signals", return_value=set(),
            ), mock.patch.object(
                runner, "restore_signal_handlers",
                side_effect=outcome if isinstance(outcome, BaseException) else None,
                return_value=outcome if not isinstance(outcome, BaseException) else None,
            ), mock.patch.object(runner, "restore_signal_mask") as unmask:
                with self.assertRaises(runner.DiagnosticError):
                    runner.restore_signal_ownership(
                        {signal.SIGINT: "old", signal.SIGTERM: "old"},
                        {"interrupted": False}, __import__("time").monotonic() + 5,
                    )
            unmask.assert_called_once()

    def test_mask_handoff_raise_fails_but_return_ends_candidate_latch_checks(self):
        with mock.patch.object(
            runner, "block_control_signals", return_value=set(),
        ), mock.patch.object(
            runner, "pending_control_signals", return_value=set(),
        ), mock.patch.object(
            runner, "restore_signal_handlers", return_value=None,
        ), mock.patch.object(
            runner, "restore_signal_mask", side_effect=OSError("caller handler raised"),
        ):
            with self.assertRaises(runner.DiagnosticError):
                runner.restore_signal_ownership(
                    {signal.SIGINT: "old", signal.SIGTERM: "old"},
                    {"interrupted": False}, __import__("time").monotonic() + 5,
                )

        state = {"interrupted": False}

        def returning_handoff(_previous):
            state["interrupted"] = True

        with mock.patch.object(
            runner, "block_control_signals", return_value=set(),
        ), mock.patch.object(
            runner, "pending_control_signals", return_value=set(),
        ) as pending, mock.patch.object(
            runner, "restore_signal_handlers", return_value=None,
        ), mock.patch.object(
            runner, "restore_signal_mask", side_effect=returning_handoff,
        ):
            runner.restore_signal_ownership(
                {signal.SIGINT: "old", signal.SIGTERM: "old"}, state,
                __import__("time").monotonic() + 5,
            )
        self.assertTrue(state["interrupted"])
        self.assertEqual(pending.call_count, 2)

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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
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
                result = runner.run(ROOT, parent, self.gates(), owner_authorized=True, filesystem_capability=self.capability())
        self.assertEqual(result, "unobservable_fail_closed")

    def test_artifact_order_and_size_mismatch_fails_closed(self):
        bad = {"artifacts": [{"id": runner.ARTIFACT_IDS[0], "size": 1}]}
        with self.assertRaises(runner.DiagnosticError):
            runner._validate_artifact_lock(bad)

    def test_parent_identity_change_blocks_cleanup(self):
        with tempfile.TemporaryDirectory(prefix="veronica-tf00-caller-") as name:
            parent = Path(name)
            parent.chmod(0o700)
            state = runner.create_lifecycle_state(parent, capability=self.capability())
            moved = parent.with_name(parent.name + "-moved")
            parent.rename(moved)
            replacement = moved.with_name(parent.name)
            replacement.mkdir(mode=0o700)
            with self.assertRaises(runner.DiagnosticError):
                runner.cleanup_lifecycle(state, __import__("time").monotonic() + 5, self.capability())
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
