from __future__ import annotations

import contextlib
import json
import os
import signal
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import execute_dev_server as smoke
import verify_dev_server_unit as verifier


class ContractTests(unittest.TestCase):
    class FakeAcquisition:
        def check_environment(self, _environment):
            return None

        def global_state_signature(self, _root):
            return "stable"

        @contextlib.contextmanager
        def absolute_deadline(self, _deadline, _message):
            yield

    @staticmethod
    def evidence():
        return {
            "host": "127.0.0.1",
            "port": 7233,
            "versions": dict(smoke.EXPECTED_VERSIONS),
            "before_listeners": "stable\n",
            "after_listeners": "stable\n",
        }

    @staticmethod
    def valid_gates():
        return {
            "project_control_review": "0/0/0",
            "previous_technical_candidate_review": "0/0/0",
            "runtime_handoff_correction_review": "0/0/0",
            "technical_correction_candidate_review": "0/0/0",
        }

    @staticmethod
    def copy_accepted_upstream(destination: Path) -> Path:
        source = Path(__file__).resolve().parents[4]
        shutil.copytree(
            source / "feasibility/tf00/f3",
            destination / "feasibility/tf00/f3",
        )
        shutil.copytree(
            source / verifier.R24_PACKAGE,
            destination / verifier.R24_PACKAGE,
        )
        return destination

    @staticmethod
    def successor_binding():
        root = Path(__file__).resolve().parents[4]
        return verifier.load_r4_binding(root)

    def test_r4_binding_is_complete_and_digest_bound(self):
        binding = self.successor_binding()
        self.assertEqual(binding["namespace"], verifier.F3B1_SUCCESSOR_NAMESPACE)
        self.assertEqual(binding["observation_sha256"], verifier.F3B1_SUCCESSOR_OBSERVATION_SHA256)
        self.assertEqual(
            set(binding["static_sha256"]), set(verifier.F3B1_SUCCESSOR_STATIC_FILES)
        )
        self.assertEqual(binding["provenance"]["namespace"], binding["namespace"])
        self.assertEqual(binding["bindings"]["artifact_lock_digest"], smoke.F3A_ARTIFACT_LOCK_DIGEST)

    def test_r4_exact_tree_rejects_missing_or_extra_paths(self):
        source = Path(__file__).resolve().parents[4] / verifier.F3B1_SUCCESSOR_NAMESPACE
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / verifier.F3B1_SUCCESSOR_NAMESPACE
            shutil.copytree(source, target)
            (target / verifier.F3B1_SUCCESSOR_OBSERVATION).unlink()
            with self.assertRaises(verifier.VerificationError):
                verifier._r4_exact_tree(root)
            shutil.copytree(source, target, dirs_exist_ok=True)
            (target / "unexpected.txt").write_text("unexpected\n")
            with self.assertRaises(verifier.VerificationError):
                verifier._r4_exact_tree(root)

    def test_r4_observation_digest_and_namespace_tamper_fail_closed(self):
        root = Path(__file__).resolve().parents[4]
        contents = verifier._r4_exact_tree(root)
        tampered = dict(contents)
        document = json.loads(tampered[verifier.F3B1_SUCCESSOR_OBSERVATION])
        document["provenance"]["namespace"] = "feasibility/tf00/f3"
        tampered[verifier.F3B1_SUCCESSOR_OBSERVATION] = (
            json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        ).encode("utf-8")
        with self.assertRaises(verifier.VerificationError):
            verifier._r4_document(tampered, root)

    def test_candidate_observation_requires_exact_successor_binding(self):
        document = smoke.make_observation(
            "127.0.0.1", 7233, dict(smoke.EXPECTED_VERSIONS), "before\n", "before\n", True, True,
            self.successor_binding(),
        )
        payload = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_observation(payload)
        document["bindings"]["f3b1_successor"]["namespace"] = "feasibility/tf00/f3"
        payload = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_observation(payload, self.successor_binding())

    def test_review_gates_require_exact_zero_tuple(self):
        valid = ["0/0/0"] * 4
        smoke.require_pre_smoke_gates(*valid)
        for position in range(4):
            for invalid in ("0/1/0", "1/0/0", "", "pass"):
                gates = list(valid)
                gates[position] = invalid
                with self.subTest(position=position, invalid=invalid):
                    with self.assertRaises(smoke.SmokeError):
                        smoke.require_pre_smoke_gates(*gates)

    def test_accepted_r24_authoritative_verifier_accepts_current_tuple(self):
        verifier.verify_accepted_upstream(Path(__file__).resolve().parents[4])

    def test_accepted_r24_decision_tamper_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.copy_accepted_upstream(Path(temporary))
            record = root / verifier.R24_PACKAGE / "ACCEPTANCE_RECORD"
            record.write_bytes(record.read_bytes().replace(b"decision: accepted\n", b"decision: rejected\n", 1))
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_accepted_upstream(root)

    def test_accepted_r24_adr_binding_tamper_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.copy_accepted_upstream(Path(temporary))
            record = root / verifier.R24_PACKAGE / "ACCEPTANCE_RECORD"
            data = record.read_bytes()
            marker = b"adr_decision_revision: ADR-BP00-001-R2 sha256:"
            start = data.index(marker) + len(marker)
            data = data[:start] + b"0" * 64 + data[start + 64 :]
            record.write_bytes(data)
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_accepted_upstream(root)

    def test_accepted_r24_record_digest_tamper_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.copy_accepted_upstream(Path(temporary))
            record = root / verifier.R24_PACKAGE / "ACCEPTANCE_RECORD"
            data = record.read_bytes()
            marker = b"declared_record_digest: sha256:"
            start = data.index(marker) + len(marker)
            data = data[:start] + b"0" * 64 + data[start + 64 :]
            record.write_bytes(data)
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_accepted_upstream(root)

    def test_accepted_r24_missing_or_extra_fields_fail_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.copy_accepted_upstream(Path(temporary))
            record = root / verifier.R24_PACKAGE / "ACCEPTANCE_RECORD"
            data = record.read_bytes()
            record.write_bytes(data.replace(b"authority_id: veronica-repository-owner\n", b"", 1))
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_accepted_upstream(root)

        with tempfile.TemporaryDirectory() as temporary:
            root = self.copy_accepted_upstream(Path(temporary))
            record = root / verifier.R24_PACKAGE / "ACCEPTANCE_RECORD"
            data = record.read_bytes()
            record.write_bytes(data.replace(b"declared_record_digest:", b"unexpected: value\ndeclared_record_digest:", 1))
            with self.assertRaises(verifier.VerificationError):
                verifier.verify_accepted_upstream(root)

    def test_r1_namespace_isolation_rejects_r1_only_projection(self):
        source = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copytree(source / "feasibility/tf00/f3b2_successor_r1", root / "feasibility/tf00/f3b2_successor_r1")
            with self.assertRaises(verifier.VerificationError):
                verifier.exact_tree(root, expect_observation=False)

    def test_r2_namespace_isolation_rejects_r2_only_projection(self):
        source = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copytree(source / "feasibility/tf00/f3b2_successor_r2", root / "feasibility/tf00/f3b2_successor_r2")
            with self.assertRaises(verifier.VerificationError):
                verifier.exact_tree(root, expect_observation=False)

    def test_r3_namespace_isolation_rejects_r3_only_projection(self):
        source = Path(__file__).resolve().parents[4]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copytree(source / "feasibility/tf00/f3b2_successor_r3", root / "feasibility/tf00/f3b2_successor_r3")
            with self.assertRaises(verifier.VerificationError):
                verifier.exact_tree(root, expect_observation=False)

    def test_child_limits_unblock_interrupt_signals_before_exec(self):
        with mock.patch.object(
            smoke.signal, "pthread_sigmask"
        ) as pthread_sigmask, mock.patch.object(
            smoke.resource, "getrlimit", return_value=(1024, 1024)
        ), mock.patch.object(smoke.resource, "setrlimit"):
            smoke.apply_child_limits()
        pthread_sigmask.assert_called_once_with(
            signal.SIG_UNBLOCK, smoke.INTERRUPT_SIGNALS
        )

    def test_service_readiness_observes_early_exit_without_reaping(self):
        process = mock.Mock()
        process.pid = 101
        with mock.patch.object(
            smoke, "child_exited_without_reap", return_value=True
        ) as exited:
            with self.assertRaisesRegex(smoke.SmokeError, "server exited"):
                smoke.wait_ready(
                    process,
                    "127.0.0.1",
                    7233,
                    smoke.Deadline(5),
                )
        exited.assert_called_once_with(101)
        process.poll.assert_not_called()

    def test_locked_artifact_download_failure_preserves_safe_attribution(self):
        timeout = OSError(60, "Operation timed out")
        acquisition = mock.Mock()
        acquisition.validate_initial_url.return_value = mock.Mock(
            hostname="files.pythonhosted.org"
        )
        acquisition.download_artifact.side_effect = timeout
        item = {
            "id": "temporalio-1.31.0-py3-none-any.whl",
            "url": "https://files.pythonhosted.org/packages/private-path?ignored=true",
        }
        with self.assertRaisesRegex(
            smoke.SmokeError,
            "artifact_id=temporalio-1.31.0-py3-none-any.whl "
            "initial_host=files.pythonhosted.org phase=download-transfer",
        ) as raised:
            smoke.download_locked_artifact(
                acquisition,
                item,
                Path("/synthetic-destination"),
                mock.Mock(),
                100.0,
                0,
            )
        self.assertIs(raised.exception.__cause__, timeout)
        self.assertNotIn("private-path", str(raised.exception))
        self.assertNotIn("Operation timed out", str(raised.exception))

    def test_loopback_and_port_boundaries_fail_closed(self):
        for host in ("0.0.0.0", "::", "localhost", "192.0.2.1"):
            with self.subTest(host=host):
                with self.assertRaises(smoke.SmokeError):
                    smoke.validate_loopback_host(host)
        for port in (0, 65536, True, "7233"):
            with self.subTest(port=port):
                with self.assertRaises(smoke.SmokeError):
                    smoke.validate_port(port)

    def test_sqlite_path_must_be_absolute_and_below_scratch(self):
        with tempfile.TemporaryDirectory() as temporary:
            scratch = Path(temporary)
            valid = smoke.validate_database_path(scratch / "state" / "db.sqlite", scratch)
            self.assertTrue(valid.is_absolute())
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_database_path(Path("relative.sqlite"), scratch)
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_database_path(scratch.parent / "outside.sqlite", scratch)
            link = scratch / "link.sqlite"
            target = scratch / "target.sqlite"
            target.write_bytes(b"fixture")
            link.symlink_to(target)
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_database_path(link, scratch)
            dangling = scratch / "dangling.sqlite"
            dangling.symlink_to(scratch / "missing.sqlite")
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_database_path(dangling, scratch)

    def test_command_contains_explicit_loopback_sqlite_and_disabled_surfaces(self):
        command = smoke.build_server_command(
            Path("/task/runtime/temporal"),
            "127.0.0.1",
            7233,
            Path("/task/scratch/temporal.sqlite"),
        )
        self.assertEqual(command[:3], ["/task/runtime/temporal", "server", "start-dev"])
        self.assertEqual(command[-5:], ["--headless", "--ui-port", "0", "--metrics-port", "0"])
        self.assertIn("--db-filename", command)
        with self.assertRaises(smoke.SmokeError):
            smoke.build_server_command(Path("/task/runtime/temporal"), "0.0.0.0", 7233, Path("/task/db"))

    def test_listener_delta_rejects_extra_or_public_endpoints(self):
        before = "p1\nn127.0.0.1:5000\n"
        smoke.verify_running_listener_delta(
            before,
            before + "p2\nn127.0.0.1:7233\n",
            "127.0.0.1",
            7233,
        )
        with self.assertRaises(smoke.SmokeError):
            smoke.verify_running_listener_delta(
                before,
                before + "p2\nn127.0.0.1:7233\nn127.0.0.1:8233\n",
                "127.0.0.1",
                7233,
            )
        with self.assertRaises(smoke.SmokeError):
            smoke.verify_running_listener_delta(
                before,
                before + "p2\n0.0.0.0:7233\n",
                "127.0.0.1",
                7233,
            )

    def test_observation_is_normalized_and_atomic(self):
        versions = dict(smoke.EXPECTED_VERSIONS)
        document = smoke.make_observation(
            "127.0.0.1", 7233, versions, "before\n", "before\n", True, True,
            self.successor_binding(),
        )
        self.assertEqual(document["controls"]["ui"], False)
        self.assertNotIn("RunOutcome", json.dumps(document, sort_keys=True))
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "observation.json"
            state = smoke.PublicationState(path)
            smoke.exclusive_atomic_json(path, document, state)
            self.assertEqual(json.loads(path.read_text()), document)
            smoke.release_publication_lock(state)
            with self.assertRaises(smoke.SmokeError):
                smoke.exclusive_atomic_json(path, document, smoke.PublicationState(path))
            smoke.rollback_owned_publication(state)

    def test_owned_publication_rollback_uses_object_reference_and_fsync(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            state = smoke.PublicationState(observation)
            document = smoke.make_observation(
                "127.0.0.1",
                7233,
                dict(smoke.EXPECTED_VERSIONS),
                "before\n",
                "before\n",
                True,
                True,
                self.successor_binding(),
            )
            smoke.exclusive_atomic_json(observation, document, state)
            with mock.patch.object(smoke, "fsync_directory") as directory_sync:
                smoke.rollback_owned_publication(state)
            self.assertFalse(observation.exists())
            directory_sync.assert_called_once()
            self.assertIsNone(state.observation_reference)

    def test_publication_directory_lock_rejects_concurrent_runner(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            first = smoke.PublicationState(observation)
            second = smoke.PublicationState(observation)
            smoke.acquire_publication_lock(first)
            try:
                with self.assertRaises(smoke.SmokeError):
                    smoke.acquire_publication_lock(second)
            finally:
                smoke.release_publication_lock(first)
            self.assertEqual(first.lock_descriptor, -1)
            self.assertEqual(second.lock_descriptor, -1)

    def test_publication_lock_close_failure_retains_retryable_ownership(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            state = smoke.PublicationState(observation)
            smoke.acquire_publication_lock(state)
            descriptor = state.lock_descriptor
            close = os.close
            calls = 0

            def fail_once(candidate):
                nonlocal calls
                calls += 1
                if calls == 1:
                    raise OSError("synthetic close failure")
                close(candidate)

            with mock.patch.object(smoke.os, "close", side_effect=fail_once):
                with self.assertRaises(smoke.SmokeError):
                    smoke.release_publication_lock(state)
                self.assertEqual(state.lock_descriptor, descriptor)
                smoke.release_publication_lock(state)
            self.assertEqual(state.lock_descriptor, -1)

    def test_publication_lock_close_error_detects_already_closed_descriptor(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            state = smoke.PublicationState(observation)
            smoke.acquire_publication_lock(state)
            close = os.close

            def close_then_fail(descriptor):
                close(descriptor)
                raise OSError(smoke.errno.EINTR, "synthetic interrupted close")

            with mock.patch.object(smoke.os, "close", side_effect=close_then_fail):
                with self.assertRaises(smoke.SmokeError):
                    smoke.release_publication_lock(state)
            self.assertEqual(state.lock_descriptor, -1)

    def test_publication_lock_is_registered_before_deferred_signal_delivery(self):
        previous = smoke.install_signal_handlers()
        try:
            with tempfile.TemporaryDirectory() as temporary:
                observation = Path(temporary) / "observation.json"
                state = smoke.PublicationState(observation)
                flock = smoke.fcntl.flock

                def interrupting_flock(descriptor, operation):
                    result = flock(descriptor, operation)
                    os.kill(os.getpid(), signal.SIGTERM)
                    return result

                with mock.patch.object(
                    smoke.fcntl, "flock", side_effect=interrupting_flock
                ):
                    with self.assertRaises(smoke.SmokeError):
                        smoke.acquire_publication_lock(state)
                self.assertNotEqual(state.lock_descriptor, -1)
                smoke.release_publication_lock(state)
        finally:
            smoke.restore_signal_handlers(previous)

    def test_publication_lock_is_cleared_before_deferred_signal_delivery(self):
        previous = smoke.install_signal_handlers()
        try:
            with tempfile.TemporaryDirectory() as temporary:
                observation = Path(temporary) / "observation.json"
                state = smoke.PublicationState(observation)
                smoke.acquire_publication_lock(state)
                close = os.close

                def interrupting_close(descriptor):
                    close(descriptor)
                    os.kill(os.getpid(), signal.SIGTERM)

                with mock.patch.object(
                    smoke.os, "close", side_effect=interrupting_close
                ):
                    with self.assertRaises(smoke.SmokeError):
                        smoke.release_publication_lock(state)
                self.assertEqual(state.lock_descriptor, -1)
        finally:
            smoke.restore_signal_handlers(previous)

    def publication_document(self):
        return smoke.make_observation(
            "127.0.0.1",
            7233,
            dict(smoke.EXPECTED_VERSIONS),
            "before\n",
            "before\n",
            True,
            True,
            self.successor_binding(),
        )

    def test_object_reference_api_unavailable_fails_closed(self):
        with mock.patch.object(
            smoke.ctypes, "CDLL", side_effect=OSError("synthetic framework failure")
        ):
            with self.assertRaises(smoke.SmokeError):
                smoke.darwin_file_manager()

    def test_carbon_file_manager_bindings_use_lp64_count_types(self):
        library = smoke.darwin_file_manager()
        self.assertEqual(smoke.ctypes.sizeof(smoke.ctypes.c_ulong), 8)
        self.assertIs(library.FSCreateFileUnicode.argtypes[1], smoke.ctypes.c_ulong)
        self.assertIs(library.FSOpenFork.argtypes[1], smoke.ctypes.c_ulong)
        self.assertIs(library.FSWriteFork.argtypes[3], smoke.ctypes.c_ulong)
        self.assertIs(
            library.FSWriteFork.argtypes[5]._type_, smoke.ctypes.c_ulong
        )
        self.assertIs(library.FSRenameUnicode.argtypes[1], smoke.ctypes.c_ulong)

    def test_object_referenced_publication_is_exclusive(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            observation.write_bytes(b"external")
            state = smoke.PublicationState(observation)
            with self.assertRaises(smoke.SmokeError):
                smoke.exclusive_atomic_json(observation, self.publication_document(), state)
            self.assertEqual(observation.read_bytes(), b"external")
            self.assertIsNone(state.observation_reference)

    def test_object_referenced_rename_ignores_replaced_temporary_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            parent = smoke.darwin_path_reference(root, directory=True)
            owned = smoke.create_darwin_file_reference(parent, ".owned")
            smoke.write_darwin_file_reference(owned, b"owned")
            (root / ".owned").rename(root / ".moved")
            (root / ".owned").write_bytes(b"external")
            renamed = smoke.rename_darwin_file_reference(owned, "observation.json")
            self.assertEqual((root / ".owned").read_bytes(), b"external")
            self.assertFalse((root / ".moved").exists())
            self.assertEqual((root / "observation.json").read_bytes(), b"owned")
            self.assertTrue(smoke.delete_darwin_file_reference(renamed))

    def test_distinct_object_reference_is_reported_as_mismatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            first = root / "first"
            second = root / "second"
            first.write_bytes(b"first")
            second.write_bytes(b"second")
            reference = smoke.darwin_path_reference(first)
            self.assertFalse(smoke.darwin_reference_matches_path(reference, second))

    def test_replacement_after_identity_success_is_not_deleted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            observation = root / "observation.json"
            state = smoke.PublicationState(observation)
            smoke.exclusive_atomic_json(observation, self.publication_document(), state)
            self.assertTrue(
                smoke.darwin_reference_matches_path(state.observation_reference, observation)
            )
            external = root / "external"
            external.write_bytes(b"external")
            delete = smoke.delete_darwin_file_reference
            replaced = False

            def replace_then_delete(reference):
                nonlocal replaced
                replaced = True
                os.replace(external, observation)
                return delete(reference)

            with mock.patch.object(
                smoke, "delete_darwin_file_reference", side_effect=replace_then_delete
            ):
                smoke.rollback_owned_publication(state)
            self.assertTrue(replaced)
            self.assertEqual(observation.read_bytes(), b"external")
            self.assertIsNone(state.observation_reference)

    def test_replaced_temporary_path_is_not_deleted(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            observation = root / "observation.json"
            state = smoke.PublicationState(observation)
            smoke.acquire_publication_lock(state)
            state.parent_reference = smoke.darwin_path_reference(root, directory=True)
            state.temporary_path = root / ".owned"
            state.temporary_reference = smoke.create_darwin_file_reference(
                state.parent_reference, state.temporary_path.name
            )
            external = root / "external"
            external.write_bytes(b"external")
            os.replace(external, state.temporary_path)
            smoke.rollback_owned_publication(state)
            self.assertEqual((root / ".owned").read_bytes(), b"external")
            self.assertIsNone(state.temporary_reference)

    def test_object_delete_failure_retains_reference_for_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            state = smoke.PublicationState(observation)
            smoke.exclusive_atomic_json(observation, self.publication_document(), state)
            delete = smoke.delete_darwin_file_reference
            with mock.patch.object(
                smoke,
                "delete_darwin_file_reference",
                side_effect=smoke.SmokeError("synthetic object delete failure"),
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.rollback_owned_publication(state)
            self.assertTrue(observation.exists())
            self.assertIsNotNone(state.observation_reference)
            with mock.patch.object(smoke, "delete_darwin_file_reference", side_effect=delete):
                smoke.rollback_owned_publication(state)
            self.assertFalse(observation.exists())

    def test_directory_fsync_failure_rolls_back_object_without_residue(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            state = smoke.PublicationState(observation)
            sync = mock.Mock(side_effect=[smoke.SmokeError("synthetic fsync failure"), None])
            with mock.patch.object(smoke, "fsync_directory", sync):
                with self.assertRaises(smoke.SmokeError):
                    smoke.exclusive_atomic_json(
                        observation, self.publication_document(), state
                    )
            self.assertEqual(sync.call_count, 2)
            self.assertFalse(observation.exists())
            self.assertIsNone(state.observation_reference)

    def test_object_delete_fsync_failure_retries_only_durability(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            state = smoke.PublicationState(observation)
            smoke.exclusive_atomic_json(observation, self.publication_document(), state)
            sync = mock.Mock(side_effect=[smoke.SmokeError("synthetic fsync failure"), None])
            with mock.patch.object(smoke, "fsync_directory", sync):
                with self.assertRaises(smoke.SmokeError):
                    smoke.rollback_owned_publication(state)
                self.assertFalse(observation.exists())
                self.assertTrue(state.observation_fsync_pending)
                self.assertIsNotNone(state.observation_reference)
                smoke.rollback_owned_publication(state)
            self.assertEqual(sync.call_count, 2)
            self.assertFalse(state.observation_fsync_pending)
            self.assertIsNone(state.observation_reference)
            self.assertEqual(state.lock_descriptor, -1)

    def test_process_group_cleanup_escalates_when_leader_exits_first(self):
        class FakeProcess:
            pid = 99

            def __init__(self):
                self.returncode = 0
                self.reaped = False

            def poll(self):
                raise AssertionError("termination reaped leader through poll")

            def wait(self, timeout=None):
                self.reaped = True
                return self.returncode

            def communicate(self, timeout=None):
                return b"", b""

        process = FakeProcess()
        states = iter((False, True, True))

        def group_state(_process, _pgid):
            if process.reaped:
                raise AssertionError("released PGID was queried after reap")
            return next(states), {99}, 0

        with mock.patch.object(
            smoke, "inspect_owned_process_group", side_effect=group_state
        ), mock.patch.object(smoke.os, "killpg") as killpg:
            smoke.terminate_process_group(process, 99, smoke.Deadline(5))
        self.assertEqual(
            [call.args[1] for call in killpg.call_args_list],
            [smoke.signal.SIGTERM],
        )
        self.assertTrue(process.reaped)

    def test_process_group_cleanup_reaps_settled_zombie_without_signal(self):
        class FakeProcess:
            pid = 99

            def __init__(self):
                self.returncode = None
                self.reaped = False

            def poll(self):
                raise AssertionError("termination reaped leader through poll")

            def wait(self, timeout=None):
                self.reaped = True
                self.returncode = 0
                return self.returncode

            def communicate(self, timeout=None):
                return b"", b""

        process = FakeProcess()

        def group_state(_process, _pgid):
            if process.reaped:
                raise AssertionError("released PGID was queried after reap")
            return True, {99}, 0

        with mock.patch.object(
            smoke, "inspect_owned_process_group", side_effect=group_state
        ), mock.patch.object(smoke.os, "killpg") as killpg:
            smoke.terminate_process_group(process, 99, smoke.Deadline(5))
        killpg.assert_not_called()
        self.assertTrue(process.reaped)
        self.assertEqual(process.returncode, 0)

    def test_signal_handler_interrupts_and_restores(self):
        previous = {signum: signal.getsignal(signum) for signum in (signal.SIGTERM, signal.SIGINT)}
        installed = smoke.install_signal_handlers()
        try:
            with self.assertRaises(smoke.SmokeError):
                os.kill(os.getpid(), signal.SIGTERM)
        finally:
            smoke.restore_signal_handlers(installed)
        self.assertEqual(
            {signum: signal.getsignal(signum) for signum in previous},
            previous,
        )

    def test_lifecycle_root_is_registered_before_deferred_signal_delivery(self):
        root = Path(__file__).resolve().parents[4]
        acquisition = self.FakeAcquisition()
        verifier_module = mock.Mock()
        real_mkdtemp = tempfile.mkdtemp
        with tempfile.TemporaryDirectory() as temporary:
            scratch_parent = Path(temporary)

            def interrupting_mkdtemp(*arguments, **keywords):
                created = real_mkdtemp(*arguments, **keywords)
                os.kill(os.getpid(), signal.SIGTERM)
                return created

            with mock.patch.object(
                smoke, "load_local_module", side_effect=[acquisition, verifier_module]
            ), mock.patch.object(smoke, "verify_helper_constants"), mock.patch.object(
                smoke, "normalized_listener_snapshot", return_value="stable\n"
            ), mock.patch.object(
                smoke.tempfile, "mkdtemp", side_effect=interrupting_mkdtemp
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.run_acquired_smoke(root, scratch_parent, **self.valid_gates())
            self.assertEqual(list(scratch_parent.iterdir()), [])

    def test_immutable_acquisition_child_call_stops_on_signal(self):
        interruption = {"interrupted": False}
        previous = smoke.install_signal_handlers(interruption)
        returned = []
        lifecycle_state = {"acquisition_children": None}
        try:
            def interrupting_child_call():
                os.kill(os.getpid(), signal.SIGTERM)
                returned.append(True)
                return "completed"

            with self.assertRaises(smoke.SmokeError):
                smoke.call_immutable_acquisition_child(
                    interrupting_child_call, lifecycle_state
                )
            self.assertEqual(returned, [])
            self.assertTrue(interruption["interrupted"])
            self.assertIsNone(lifecycle_state["acquisition_children"])
        finally:
            smoke.restore_signal_handlers(previous)

    def test_immutable_acquisition_child_inherits_no_blocked_interrupts(self):
        script = (
            "import json,signal;"
            "mask=signal.pthread_sigmask(signal.SIG_BLOCK,[]);"
            "print(json.dumps(sorted(int(value) for value in mask)))"
        )

        def run_child():
            return smoke.subprocess.run(
                [sys.executable, "-c", script],
                check=True,
                stdout=smoke.subprocess.PIPE,
                text=True,
            )

        completed = smoke.call_immutable_acquisition_child(
            run_child, {"acquisition_children": None}
        )
        inherited = json.loads(completed.stdout)
        self.assertNotIn(int(signal.SIGINT), inherited)
        self.assertNotIn(int(signal.SIGTERM), inherited)

    def test_immutable_acquisition_popen_gap_child_is_terminated_and_reaped(self):
        previous = smoke.install_signal_handlers()
        processes = []
        lifecycle_state = {"acquisition_children": None}
        try:
            def interrupt_after_popen():
                process = smoke.subprocess.Popen(
                    [sys.executable, "-c", "import time; time.sleep(30)"],
                    stdin=smoke.subprocess.DEVNULL,
                    stdout=smoke.subprocess.DEVNULL,
                    stderr=smoke.subprocess.DEVNULL,
                    start_new_session=True,
                )
                processes.append(process)
                os.kill(os.getpid(), signal.SIGTERM)

            with self.assertRaises(smoke.SmokeError):
                smoke.call_immutable_acquisition_child(
                    interrupt_after_popen, lifecycle_state
                )
            self.assertEqual(smoke.direct_child_pids(), set())
            self.assertIsNotNone(processes[0].poll())
            self.assertIsNone(lifecycle_state["acquisition_children"])
        finally:
            smoke.restore_signal_handlers(previous)

    def test_immutable_acquisition_cleanup_failure_is_retained_for_emergency_retry(self):
        lifecycle_state = {
            "acquisition_children": None,
            "database": None,
            "lifecycle_root": None,
            "pgid": None,
            "process": None,
            "scratch": None,
        }

        def fail_action():
            raise smoke.SmokeError("synthetic helper failure")

        empty = smoke.AcquisitionChildOwnership(frozenset(), frozenset(), frozenset())
        ownership = smoke.AcquisitionChildOwnership(
            frozenset({4321}), frozenset({4321}), frozenset()
        )
        with mock.patch.object(
            smoke, "capture_acquisition_child_ownership", side_effect=[empty, ownership]
        ), mock.patch.object(
            smoke,
            "terminate_unregistered_acquisition_children",
            side_effect=smoke.SmokeError("synthetic first cleanup failure"),
        ):
            with self.assertRaises(smoke.SmokeError):
                smoke.call_immutable_acquisition_child(
                    fail_action, lifecycle_state
                )
        self.assertIs(lifecycle_state["acquisition_children"], ownership)

        with tempfile.TemporaryDirectory() as temporary:
            publication = smoke.PublicationState(
                Path(temporary) / "observation.json"
            )
            with mock.patch.object(
                smoke, "terminate_unregistered_acquisition_children"
            ) as terminate:
                smoke.emergency_lifecycle_cleanup(
                    publication,
                    lifecycle_state,
                    self.FakeAcquisition(),
                )
            terminate.assert_called_once_with(ownership)
        self.assertIsNone(lifecycle_state["acquisition_children"])

    def test_initial_child_enumeration_failure_stays_unknown_for_emergency_retry(self):
        lifecycle_state = {
            "acquisition_children": None,
            "database": None,
            "lifecycle_root": None,
            "pgid": None,
            "process": None,
            "scratch": None,
        }
        with mock.patch.object(
            smoke,
            "capture_acquisition_child_ownership",
            side_effect=smoke.SmokeError("synthetic enumeration failure"),
        ):
            with self.assertRaises(smoke.SmokeError):
                smoke.call_immutable_acquisition_child(lambda: None, lifecycle_state)
        self.assertEqual(
            lifecycle_state["acquisition_children"],
            smoke.ACQUISITION_CHILDREN_UNKNOWN,
        )

    def test_post_action_child_enumeration_failure_stays_unknown(self):
        lifecycle_state = {
            "acquisition_children": None,
            "database": None,
            "lifecycle_root": None,
            "pgid": None,
            "process": None,
            "scratch": None,
        }
        empty = smoke.AcquisitionChildOwnership(frozenset(), frozenset(), frozenset())
        action = mock.Mock(return_value="completed")
        with mock.patch.object(
            smoke,
            "capture_acquisition_child_ownership",
            side_effect=[empty, smoke.SmokeError("synthetic post-action enumeration failure")],
        ):
            with self.assertRaises(smoke.SmokeError):
                smoke.call_immutable_acquisition_child(action, lifecycle_state)
        action.assert_called_once_with()
        self.assertEqual(
            lifecycle_state["acquisition_children"],
            smoke.ACQUISITION_CHILDREN_UNKNOWN,
        )

        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            lifecycle_root = temporary_root / "lifecycle"
            lifecycle_root.mkdir()
            scratch = lifecycle_root / "scratch"
            scratch.mkdir()
            database = scratch / "state.sqlite"
            database.write_bytes(b"state")
            lifecycle_state.update(
                lifecycle_root=lifecycle_root,
                scratch=scratch,
                database=database,
            )
            publication = smoke.PublicationState(temporary_root / "observation.json")
            with mock.patch.object(
                smoke,
                "capture_acquisition_child_ownership",
                side_effect=smoke.SmokeError("synthetic emergency enumeration failure"),
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.emergency_lifecycle_cleanup(
                        publication, lifecycle_state, self.FakeAcquisition()
                    )
            self.assertEqual(
                lifecycle_state["acquisition_children"],
                smoke.ACQUISITION_CHILDREN_UNKNOWN,
            )
            self.assertEqual(lifecycle_state["lifecycle_root"], lifecycle_root)
            self.assertEqual(lifecycle_state["scratch"], scratch)
            self.assertEqual(lifecycle_state["database"], database)
            self.assertTrue(lifecycle_root.exists())

    def test_emergency_reenumerates_unknown_children_before_cleanup(self):
        lifecycle_state = {
            "acquisition_children": smoke.ACQUISITION_CHILDREN_UNKNOWN,
            "database": None,
            "lifecycle_root": None,
            "pgid": None,
            "process": None,
            "scratch": None,
        }
        ownership = smoke.AcquisitionChildOwnership(
            frozenset({4321}), frozenset({4321}), frozenset()
        )
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            lifecycle_root = temporary_root / "lifecycle"
            lifecycle_root.mkdir()
            lifecycle_state["lifecycle_root"] = lifecycle_root
            publication = smoke.PublicationState(temporary_root / "observation.json")
            with mock.patch.object(
                smoke, "capture_acquisition_child_ownership", return_value=ownership
            ) as capture, mock.patch.object(
                smoke, "terminate_unregistered_acquisition_children"
            ) as terminate:
                smoke.emergency_lifecycle_cleanup(
                    publication, lifecycle_state, self.FakeAcquisition()
                )
        capture.assert_called_once_with()
        terminate.assert_called_once_with(ownership)
        self.assertIsNone(lifecycle_state["acquisition_children"])
        self.assertIsNone(lifecycle_state["lifecycle_root"])
        self.assertFalse(lifecycle_root.exists())

    def test_emergency_retains_process_and_root_when_service_cleanup_fails(self):
        class FakeProcess:
            pid = 4321

        process = FakeProcess()
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            lifecycle_root = temporary_root / "lifecycle"
            lifecycle_root.mkdir()
            lifecycle_state = {
                "acquisition_children": None,
                "database": lifecycle_root / "state.sqlite",
                "lifecycle_root": lifecycle_root,
                "pgid": 4321,
                "process": process,
                "scratch": lifecycle_root,
            }
            publication = smoke.PublicationState(temporary_root / "observation.json")
            with mock.patch.object(
                smoke,
                "terminate_process_group",
                side_effect=smoke.SmokeError("synthetic process cleanup failure"),
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.emergency_lifecycle_cleanup(
                        publication, lifecycle_state, self.FakeAcquisition()
                    )
            self.assertIs(lifecycle_state["process"], process)
            self.assertEqual(lifecycle_state["pgid"], 4321)
            self.assertEqual(lifecycle_state["lifecycle_root"], lifecycle_root)
            self.assertTrue(lifecycle_root.exists())

    def test_emergency_retains_root_state_when_root_deletion_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            temporary_root = Path(temporary)
            lifecycle_root = temporary_root / "lifecycle"
            lifecycle_root.mkdir()
            database = lifecycle_root / "state.sqlite"
            database.write_bytes(b"state")
            lifecycle_state = {
                "acquisition_children": None,
                "database": database,
                "lifecycle_root": lifecycle_root,
                "pgid": None,
                "process": None,
                "scratch": lifecycle_root,
            }
            publication = smoke.PublicationState(temporary_root / "observation.json")
            with mock.patch.object(
                smoke,
                "remove_lifecycle_root",
                side_effect=smoke.SmokeError("synthetic root cleanup failure"),
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.emergency_lifecycle_cleanup(
                        publication, lifecycle_state, self.FakeAcquisition()
                    )
            self.assertEqual(lifecycle_state["lifecycle_root"], lifecycle_root)
            self.assertEqual(lifecycle_state["scratch"], lifecycle_root)
            self.assertEqual(lifecycle_state["database"], database)
            self.assertTrue(lifecycle_root.exists())

    def test_acquisition_escalation_never_rediscovers_reaped_pid_group(self):
        ownership = smoke.AcquisitionChildOwnership(
            frozenset({200}), frozenset({200}), frozenset()
        )
        settled = [False, False, True, True]

        def child_exited(_pid):
            return settled.pop(0) if settled else True

        with mock.patch.object(
            smoke, "child_exited_without_reap", side_effect=child_exited
        ), mock.patch.object(
            smoke, "process_group_pids", return_value={200}
        ), mock.patch.object(
            smoke.os, "killpg"
        ) as killpg, mock.patch.object(
            smoke.os, "waitpid", return_value=(200, 0)
        ), mock.patch.object(
            smoke, "direct_child_pids", return_value=set()
        ), mock.patch.object(
            smoke.os, "getpgid", return_value=999
        ) as getpgid, mock.patch.object(
            smoke, "STOP_GRACE_SECONDS", 0
        ), mock.patch.object(
            smoke, "KILL_GRACE_SECONDS", 0
        ):
            with self.assertRaises(smoke.SmokeError):
                smoke.terminate_unregistered_acquisition_children(ownership)
        getpgid.assert_not_called()
        self.assertEqual(
            [(call.args[0], call.args[1]) for call in killpg.call_args_list],
            [(200, signal.SIGTERM), (200, signal.SIGKILL)],
        )

    def test_exited_acquisition_session_leader_retains_frozen_group(self):
        with mock.patch.object(
            smoke.os, "getpgid", side_effect=ProcessLookupError
        ), mock.patch.object(
            smoke, "child_exited_without_reap", return_value=True
        ):
            ownership = smoke.freeze_acquisition_child_ownership({200})
        self.assertEqual(ownership.pids, frozenset({200}))
        self.assertEqual(ownership.groups, frozenset({200}))
        self.assertEqual(ownership.individuals, frozenset())

    def test_acquisition_leader_is_not_reaped_before_kill_decision(self):
        ownership = smoke.AcquisitionChildOwnership(
            frozenset({200}), frozenset({200}), frozenset()
        )
        events = []

        def killpg(_pgid, signum):
            events.append(("signal", signum))

        def waitpid(_pid, _options):
            events.append(("reap", None))
            return 200, 0

        with mock.patch.object(
            smoke, "child_exited_without_reap", side_effect=[False, False, True, True]
        ), mock.patch.object(
            smoke, "process_group_pids", side_effect=[{200}, {200}, set()]
        ), mock.patch.object(
            smoke.os, "killpg", side_effect=killpg
        ), mock.patch.object(
            smoke.os, "waitpid", side_effect=waitpid
        ), mock.patch.object(
            smoke, "direct_child_pids", return_value=set()
        ), mock.patch.object(
            smoke, "STOP_GRACE_SECONDS", 0
        ), mock.patch.object(
            smoke, "KILL_GRACE_SECONDS", 0
        ):
            smoke.terminate_unregistered_acquisition_children(ownership)
        self.assertEqual(events[:2], [("signal", signal.SIGTERM), ("signal", signal.SIGKILL)])
        self.assertEqual(events[2], ("reap", None))

    def test_service_process_is_registered_before_deferred_signal_delivery(self):
        root = Path(__file__).resolve().parents[4]
        package = root / "feasibility/tf00/f3"

        class FakeProcess:
            pid = 808

        process = FakeProcess()
        previous = smoke.install_signal_handlers()
        try:
            with tempfile.TemporaryDirectory() as temporary:
                lifecycle_root = Path(temporary) / "lifecycle"
                runtime_root = lifecycle_root / "runtime"
                sdk_root = runtime_root / "site-packages"
                sdk_root.mkdir(parents=True)
                (sdk_root / "module.py").write_bytes(b"value = 1\n")
                cli = runtime_root / "temporal"
                python = runtime_root / "python3"
                for executable in (cli, python):
                    executable.write_bytes(b"runtime")
                    executable.chmod(0o700)
                state = {
                    "database": None,
                    "lifecycle_root": lifecycle_root,
                    "pgid": None,
                    "process": None,
                    "scratch": None,
                }

                def interrupting_popen(*_arguments, **_keywords):
                    os.kill(os.getpid(), signal.SIGTERM)
                    return process

                with mock.patch.object(
                    smoke, "probe_version", return_value={"cli": "1.8.2", "embedded_server": "1.31.2"}
                ), mock.patch.object(
                    smoke,
                    "probe_python_runtime",
                    return_value={"python": "3.14.7", "temporal_sdk": "1.31.0"},
                ), mock.patch.object(smoke, "verify_start_dev_capabilities"), mock.patch.object(
                    smoke, "allocate_loopback_port", return_value=7233
                ), mock.patch.object(
                    smoke, "normalized_listener_snapshot", return_value="stable\n"
                ), mock.patch.object(
                    smoke, "aggregate_regular_bytes", return_value=0
                ), mock.patch.object(
                    smoke.subprocess, "Popen", side_effect=interrupting_popen
                ):
                    with self.assertRaises(smoke.SmokeError):
                        smoke._run_smoke(
                            cli,
                            python,
                            sdk_root,
                            runtime_root,
                            lifecycle_root,
                            package,
                            smoke.Deadline(5),
                            lifecycle_root,
                            state,
                            **self.valid_gates(),
                        )
                self.assertIs(state["process"], process)
                self.assertEqual(state["pgid"], 808)
                self.assertIsNotNone(state["scratch"])
        finally:
            smoke.restore_signal_handlers(previous)

    def test_bounded_child_process_is_cleanup_owned_before_signal_delivery(self):
        class FakeProcess:
            pid = 909

        process = FakeProcess()
        previous = smoke.install_signal_handlers()
        try:
            def interrupting_popen(*_arguments, **_keywords):
                os.kill(os.getpid(), signal.SIGTERM)
                return process

            with mock.patch.object(
                smoke.subprocess, "Popen", side_effect=interrupting_popen
            ), mock.patch.object(
                smoke, "terminate_process_group", return_value=(b"", b"")
            ) as terminate:
                with self.assertRaises(smoke.SmokeError):
                    smoke.run_bounded_child(
                        ["synthetic-child"],
                        cwd=Path("/tmp"),
                        environment={"PATH": "/usr/bin"},
                        deadline=smoke.Deadline(5),
                        timeout_seconds=1,
                    )
            terminate.assert_called_once()
            self.assertIs(terminate.call_args.args[0], process)
            self.assertEqual(terminate.call_args.args[1], 909)
        finally:
            smoke.restore_signal_handlers(previous)

    def test_bounded_child_reaps_settled_leader_after_deferred_signal(self):
        class FakeStream:
            def fileno(self):
                return 1

        class FakeProcess:
            pid = 910
            stdout = FakeStream()
            stderr = FakeStream()
            returncode = 0
            wait_calls = 0

            def wait(self, **_kwargs):
                self.wait_calls += 1
                return self.returncode

        class FakeSelector:
            def register(self, *_args):
                pass

            def get_map(self):
                return {1: object()}

            def close(self):
                pass

        process = FakeProcess()
        previous = smoke.install_signal_handlers()
        try:
            def settle_then_interrupt(_process, _pgid):
                os.kill(os.getpid(), signal.SIGTERM)
                return True

            with mock.patch.object(
                smoke.subprocess, "Popen", return_value=process
            ), mock.patch.object(
                smoke.selectors, "DefaultSelector", return_value=FakeSelector()
            ), mock.patch.object(
                smoke,
                "assert_bounded_child_group_limits",
                side_effect=settle_then_interrupt,
            ), mock.patch.object(
                smoke, "terminate_process_group", return_value=(b"", b"")
            ) as terminate:
                with self.assertRaisesRegex(smoke.SmokeError, "smoke interrupted"):
                    smoke.run_bounded_child(
                        ["synthetic-child"],
                        cwd=Path("/tmp"),
                        environment={"PATH": "/usr/bin"},
                        deadline=smoke.Deadline(5),
                        timeout_seconds=1,
                    )
            self.assertEqual(process.wait_calls, 1)
            terminate.assert_not_called()
        finally:
            smoke.restore_signal_handlers(previous)

    def test_bounded_child_timeout_uses_group_termination(self):
        class FakeStream:
            def fileno(self):
                return 1

        class FakeProcess:
            pid = 101
            stdout = FakeStream()
            stderr = FakeStream()
            returncode = None

            def poll(self):
                return self.returncode

        class FakeSelector:
            def register(self, *_args):
                pass

            def get_map(self):
                return {1: object()}

            def select(self, **_kwargs):
                return []

            def close(self):
                pass

        process = FakeProcess()
        with mock.patch.object(smoke.subprocess, "Popen", return_value=process), mock.patch.object(
            smoke.os, "getpgid", return_value=101
        ), mock.patch.object(smoke.selectors, "DefaultSelector", return_value=FakeSelector()), mock.patch.object(
            smoke, "terminate_process_group", return_value=(b"", b"")
        ) as terminate:
            with self.assertRaises(smoke.SmokeError):
                smoke.run_bounded_child(
                    ["synthetic-child"],
                    cwd=Path("/tmp"),
                    environment={"PATH": "/usr/bin"},
                    deadline=smoke.Deadline(5),
                    timeout_seconds=0,
                )
        terminate.assert_called_once()

    def test_bounded_child_accepts_empty_group_after_leader_exit(self):
        class FakeStream:
            def fileno(self):
                return 1

        class FakeProcess:
            pid = 101
            stdout = FakeStream()
            stderr = FakeStream()
            returncode = 0
            wait_calls = 0

            def poll(self):
                raise AssertionError("bounded child leader was reaped before group settlement")

            def wait(self, **_kwargs):
                self.wait_calls += 1
                return self.returncode

        class FakeKey:
            def __init__(self, fileobj):
                self.fileobj = fileobj

        class FakeSelector:
            def __init__(self):
                self.streams = []

            def register(self, stream, *_args):
                self.streams.append(stream)

            def unregister(self, stream):
                self.streams.remove(stream)

            def get_map(self):
                return {id(stream): stream for stream in self.streams}

            def select(self, **_kwargs):
                return [(FakeKey(stream), None) for stream in tuple(self.streams)]

            def close(self):
                pass

        process = FakeProcess()
        with mock.patch.object(
            smoke.subprocess, "Popen", return_value=process
        ), mock.patch.object(
            smoke.selectors, "DefaultSelector", return_value=FakeSelector()
        ), mock.patch.object(
            smoke, "child_exited_without_reap", return_value=True
        ), mock.patch.object(
            smoke, "process_group_snapshot", return_value=(set(), 0)
        ), mock.patch.object(
            smoke, "process_group_empty", return_value=False
        ) as empty, mock.patch.object(
            smoke, "terminate_process_group", return_value=(b"", b"")
        ) as terminate, mock.patch.object(smoke.os, "read", return_value=b""):
            completed = smoke.run_bounded_child(
                ["synthetic-child"],
                cwd=Path("/tmp"),
                environment={"PATH": "/usr/bin"},
                deadline=smoke.Deadline(5),
                timeout_seconds=1,
            )

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(process.wait_calls, 1)
        empty.assert_not_called()
        terminate.assert_not_called()

    def test_bounded_child_rejects_empty_group_while_leader_runs(self):
        process = mock.Mock()
        process.pid = 101
        with mock.patch.object(
            smoke, "child_exited_without_reap", return_value=False
        ), mock.patch.object(
            smoke, "process_group_snapshot", return_value=(set(), 0)
        ):
            with self.assertRaises(smoke.SmokeError):
                smoke.assert_bounded_child_group_limits(process, 101)
        process.poll.assert_not_called()

    def test_bounded_child_waits_for_post_exit_group_quiescence(self):
        process = mock.Mock()
        process.pid = 101
        events = []

        with mock.patch.object(
            smoke, "child_exited_without_reap", return_value=True
        ), mock.patch.object(
            smoke,
            "process_group_snapshot",
            side_effect=[({101, 202}, 0), ({101}, 0)],
        ):
            self.assertFalse(smoke.assert_bounded_child_group_limits(process, 101))
            self.assertTrue(smoke.assert_bounded_child_group_limits(process, 101))

        process.poll.assert_not_called()

    def test_bounded_child_checks_wnowait_before_native_group_snapshot(self):
        process = mock.Mock()
        process.pid = 101
        events = []

        def child_exited(_pid):
            events.append("wnowait")
            return True

        def group_snapshot(_pgid):
            events.append("snapshot")
            return {101}, 0

        with mock.patch.object(
            smoke, "child_exited_without_reap", side_effect=child_exited
        ), mock.patch.object(
            smoke, "process_group_snapshot", side_effect=group_snapshot
        ):
            self.assertTrue(smoke.assert_bounded_child_group_limits(process, 101))

        self.assertEqual(events, ["wnowait", "snapshot"])
        process.poll.assert_not_called()

    def test_bounded_child_terminal_group_is_not_signaled_after_later_failure(self):
        class FakeStream:
            def fileno(self):
                return 1

        class FakeProcess:
            pid = 101
            stdout = FakeStream()
            stderr = FakeStream()
            returncode = 0
            wait_calls = 0

            def poll(self):
                return self.returncode

            def wait(self, **_kwargs):
                self.wait_calls += 1
                return self.returncode

        class FakeSelector:
            def register(self, *_args):
                pass

            def get_map(self):
                return {1: object()}

            def close(self):
                pass

        process = FakeProcess()
        counter = mock.Mock(side_effect=smoke.SmokeError("synthetic scratch failure"))
        with mock.patch.object(
            smoke.subprocess, "Popen", return_value=process
        ), mock.patch.object(
            smoke.selectors, "DefaultSelector", return_value=FakeSelector()
        ), mock.patch.object(
            smoke, "child_exited_without_reap", return_value=True
        ), mock.patch.object(
            smoke, "process_group_snapshot", return_value=(set(), 0)
        ), mock.patch.object(
            smoke, "process_group_empty", return_value=False
        ) as empty, mock.patch.object(
            smoke, "terminate_process_group", return_value=(b"", b"")
        ) as terminate:
            with self.assertRaisesRegex(smoke.SmokeError, "synthetic scratch failure"):
                smoke.run_bounded_child(
                    ["synthetic-child"],
                    cwd=Path("/tmp"),
                    environment={"PATH": "/usr/bin"},
                    deadline=smoke.Deadline(5),
                    timeout_seconds=1,
                    scratch_root=Path("/synthetic-lifecycle"),
                    scratch_counter=counter,
                )

        empty.assert_not_called()
        terminate.assert_not_called()
        self.assertEqual(process.wait_calls, 1)

    def test_scratch_socket_residue_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            scratch = Path(temporary)
            socket_path = scratch / "leftover.sock"
            socket_path.write_bytes(b"")
            with mock.patch.object(Path, "is_socket", return_value=True):
                with self.assertRaises(smoke.SmokeError):
                    smoke.validate_scratch_residue(scratch)

    def test_observation_verifier_rejects_tamper_and_shape_changes(self):
        document = smoke.make_observation(
            "127.0.0.1",
            7233,
            dict(smoke.EXPECTED_VERSIONS),
            "before\n",
            "before\n",
            True,
            True,
            self.successor_binding(),
        )

        def verify(candidate):
            payload = (json.dumps(candidate, indent=2, sort_keys=True) + "\n").encode("utf-8")
            verifier.verify_observation(payload, self.successor_binding())

        verify(document)
        for mutation in (
            lambda value: value["schema_version"] == 1,
            lambda value: value["controls"].update(headless=1),
            lambda value: value["deadline"].update(emergency_cleanup_seconds=True),
            lambda value: value["cleanup"].update(extra=True),
            lambda value: value.pop("process_group"),
            lambda value: value["bindings"].update(
                note=(
                    "RunOutcome CandidateDisposition HypothesisDisposition selection report "
                    "maturity workflow history"
                )
            ),
        ):
            candidate = json.loads(json.dumps(document))
            if mutation(candidate) is True:
                candidate["schema_version"] = True
            with self.assertRaises(verifier.VerificationError):
                verify(candidate)

    def test_final_verifier_mode_creates_no_projection_or_temporary_root(self):
        root = Path(__file__).resolve().parents[4]
        with mock.patch.object(verifier.tempfile, "TemporaryDirectory") as temporary:
            verifier.verify(
                root,
                run_tests=False,
                expect_observation=False,
                verify_projection=False,
            )
        temporary.assert_not_called()

    def test_upstream_projection_rejects_runtime_observation_drift(self):
        root = Path(__file__).resolve().parents[4]
        contents = {}
        for relative in verifier.F3A_FILES:
            contents[relative] = (root / "feasibility/tf00/f3" / relative).read_bytes()
        for relative in verifier.F3B1_SUCCESSOR_STATIC_FILES + (verifier.F3B1_SUCCESSOR_OBSERVATION,):
            contents[f"{verifier.F3B1_SUCCESSOR_NAMESPACE}/{relative}"] = (
                root / verifier.F3B1_SUCCESSOR_NAMESPACE / relative
            ).read_bytes()
        observation_key = f"{verifier.F3B1_SUCCESSOR_NAMESPACE}/{verifier.F3B1_SUCCESSOR_OBSERVATION}"
        contents[observation_key] = contents[observation_key].replace(
            b'"schema_version": 1', b'"schema_version": 2', 1
        )
        with self.assertRaises(verifier.VerificationError):
            verifier.verify_upstream_projection(root, contents)

    def test_gate_failure_precedes_helper_load_network_and_scratch(self):
        for gate_name in self.valid_gates():
            gates = self.valid_gates()
            gates[gate_name] = "0/1/0"
            with self.subTest(gate_name=gate_name), mock.patch.object(
                smoke, "load_local_module"
            ) as load, mock.patch.object(
                smoke.tempfile, "mkdtemp"
            ) as make_scratch, mock.patch.object(
                smoke.ssl, "create_default_context"
            ) as tls:
                with self.assertRaises(smoke.SmokeError):
                    smoke.run_acquired_smoke(
                        Path.cwd(), Path(tempfile.gettempdir()) / "unused", **gates
                    )
            load.assert_not_called()
            make_scratch.assert_not_called()
            tls.assert_not_called()

    def test_local_helper_digest_is_checked_before_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            helper = Path(temporary) / "helper.py"
            helper.write_text("raise AssertionError('must not execute')\n", encoding="utf-8")
            with self.assertRaisesRegex(smoke.SmokeError, "Digest mismatch"):
                smoke.load_local_module(
                    helper,
                    "_synthetic_untrusted_helper",
                    expected_sha256="0" * 64,
                )

    def test_candidate_package_rejects_symlinked_path_components(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "root"
            external = Path(temporary) / "external"
            (root / "feasibility").mkdir(parents=True)
            external.mkdir()
            (root / "feasibility" / "tf00").symlink_to(external)
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_package_root(root)

    def test_technical_candidate_signature_detects_byte_drift(self):
        with tempfile.TemporaryDirectory() as temporary:
            package = Path(temporary)
            for relative in smoke.TECHNICAL_CANDIDATE_FILES:
                path = package / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f"{relative}\n", encoding="utf-8")
            before = smoke.technical_candidate_signature(package)
            (package / smoke.TECHNICAL_CANDIDATE_FILES[-1]).write_text(
                "changed\n", encoding="utf-8"
            )
            self.assertNotEqual(smoke.technical_candidate_signature(package), before)

    def test_sdk_and_resolved_python_paths_fail_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            runtime = Path(temporary) / "runtime"
            runtime.mkdir()
            sdk = runtime / "site-packages"
            sdk.mkdir()
            (sdk / "module.py").write_text("value = 1\n", encoding="utf-8")
            self.assertEqual(smoke.validate_sdk_root(sdk, runtime.resolve()), sdk.resolve())
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_sdk_root(Path(temporary), runtime.resolve())
            link = sdk / "linked.py"
            link.symlink_to(sdk / "module.py")
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_sdk_root(sdk, runtime.resolve())
            link.unlink()

            python = runtime / "python3"
            python.write_bytes(b"runtime")
            python.chmod(0o700)
            self.assertEqual(smoke.validate_task_path(python, runtime, executable=True), python.resolve())
            python_link = runtime / "python-link"
            python_link.symlink_to(python)
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_task_path(python_link, runtime, executable=True)
            hardlink = runtime / "python-hardlink"
            os.link(python, hardlink)
            with self.assertRaises(smoke.SmokeError):
                smoke.validate_task_path(python, runtime, executable=True)

    def test_aggregate_regular_bytes_is_one_cap_and_skips_symlinks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            retained = root / "retained.bin"
            retained.write_bytes(b"1234")
            (root / "link.bin").symlink_to(retained)
            self.assertEqual(smoke.aggregate_regular_bytes(root), 4)
            with mock.patch.object(smoke, "MAX_SCRATCH_BYTES", 3):
                with self.assertRaises(smoke.SmokeError):
                    smoke.aggregate_regular_bytes(root)

    def test_service_resource_monitor_uses_aggregate_counter(self):
        class FakeStream:
            def fileno(self):
                return 1

        class FakeProcess:
            pid = 101
            stdout = FakeStream()
            stderr = FakeStream()
            returncode = None

            def poll(self):
                return self.returncode

        class FakeSelector:
            def register(self, *_args):
                pass

            def get_map(self):
                return {1: object()}

            def select(self, **_kwargs):
                return []

            def close(self):
                pass

        counter = mock.Mock(return_value=0)
        with mock.patch.object(smoke.subprocess, "Popen", return_value=FakeProcess()), mock.patch.object(
            smoke.os, "getpgid", return_value=101
        ), mock.patch.object(smoke.selectors, "DefaultSelector", return_value=FakeSelector()), mock.patch.object(
            smoke, "assert_bounded_child_group_limits"
        ), mock.patch.object(smoke, "terminate_process_group", return_value=(b"", b"")):
            with self.assertRaises(smoke.SmokeError):
                smoke.run_bounded_child(
                    ["synthetic-child"],
                    cwd=Path("/tmp"),
                    environment={"PATH": "/usr/bin"},
                    deadline=smoke.Deadline(5),
                    timeout_seconds=0.01,
                    scratch_root=Path("/synthetic-lifecycle"),
                    scratch_counter=counter,
                )
        counter.assert_called_with(Path("/synthetic-lifecycle"))

    def test_acquisition_and_service_failures_remove_lifecycle_and_observation(self):
        root = Path(__file__).resolve().parents[4]
        observation = root / "feasibility/tf00/f3b2_successor_r4" / smoke.OBSERVATION_FILENAME
        acquisition = self.FakeAcquisition()
        verifier_module = mock.Mock()

        for failure_phase in ("acquisition", "service"):
            with self.subTest(failure_phase=failure_phase), tempfile.TemporaryDirectory() as temporary:
                scratch_parent = Path(temporary)

                def acquire(_root, lifecycle_root, _state, _helper, _deadline):
                    (lifecycle_root / "partial.bin").write_bytes(b"partial")
                    if failure_phase == "acquisition":
                        raise smoke.SmokeError("synthetic acquisition failure")
                    return {
                        "cli": lifecycle_root / "cli",
                        "python": lifecycle_root / "python",
                        "sdk_root": lifecycle_root / "sdk",
                        "runtime_root": lifecycle_root,
                    }

                class FakeProcess:
                    pid = 808

                def fail_service(*arguments, **_keywords):
                    lifecycle_root = arguments[7]
                    lifecycle_state = arguments[8]
                    smoke_scratch = lifecycle_root / "synthetic-smoke"
                    smoke_scratch.mkdir()
                    lifecycle_state["scratch"] = smoke_scratch
                    lifecycle_state["process"] = FakeProcess()
                    lifecycle_state["pgid"] = 808
                    raise smoke.SmokeError("synthetic service failure")

                with mock.patch.object(
                    smoke, "load_local_module", side_effect=[acquisition, verifier_module]
                ), mock.patch.object(smoke, "verify_helper_constants"), mock.patch.object(
                    smoke, "normalized_listener_snapshot", return_value="stable\n"
                ), mock.patch.object(
                    smoke, "acquire_runtime_bundle", side_effect=acquire
                ), mock.patch.object(
                    smoke, "_run_smoke", side_effect=fail_service
                ), mock.patch.object(
                    smoke, "terminate_process_group", return_value=(b"", b"")
                ) as terminate:
                    with self.assertRaises(smoke.SmokeError):
                        smoke.run_acquired_smoke(
                            root,
                            scratch_parent,
                            **self.valid_gates(),
                        )
                if failure_phase == "service":
                    terminate.assert_called_once()
                else:
                    terminate.assert_not_called()
                self.assertEqual(list(scratch_parent.iterdir()), [])
                self.assertFalse(observation.exists())

    def test_cleanup_failure_prevents_publication(self):
        root = Path(__file__).resolve().parents[4]
        observation = root / "feasibility/tf00/f3b2_successor_r4" / smoke.OBSERVATION_FILENAME
        acquisition = self.FakeAcquisition()
        verifier_module = mock.Mock()
        with tempfile.TemporaryDirectory() as temporary:
            scratch_parent = Path(temporary)

            def acquire(_root, lifecycle_root, _state, _helper, _deadline):
                return {
                    "cli": lifecycle_root / "cli",
                    "python": lifecycle_root / "python",
                    "sdk_root": lifecycle_root / "sdk",
                    "runtime_root": lifecycle_root,
                }

            with mock.patch.object(
                smoke, "load_local_module", side_effect=[acquisition, verifier_module]
            ), mock.patch.object(smoke, "verify_helper_constants"), mock.patch.object(
                smoke, "normalized_listener_snapshot", return_value="stable\n"
            ), mock.patch.object(smoke, "acquire_runtime_bundle", side_effect=acquire), mock.patch.object(
                smoke, "_run_smoke", return_value=self.evidence()
            ), mock.patch.object(
                smoke, "remove_lifecycle_root", side_effect=smoke.SmokeError("synthetic cleanup failure")
            ), mock.patch.object(smoke, "exclusive_atomic_json") as publish:
                with self.assertRaises(smoke.SmokeError):
                    smoke.run_acquired_smoke(
                        root,
                        scratch_parent,
                        **self.valid_gates(),
                    )
            publish.assert_not_called()
            self.assertFalse(observation.exists())

    def test_signal_during_final_verifier_rolls_back_observation_and_restores_handlers(self):
        root = Path(__file__).resolve().parents[4]
        observation = root / "feasibility/tf00/f3b2_successor_r4" / smoke.OBSERVATION_FILENAME
        acquisition = self.FakeAcquisition()
        verifier_module = mock.Mock()

        def verify(_root, *, run_tests, expect_observation, **_options):
            self.assertFalse(run_tests)
            if expect_observation:
                self.assertIs(_options.get("verify_projection"), False)
                self.assertNotIn("projection_parent", _options)
                os.kill(os.getpid(), signal.SIGTERM)
            else:
                self.assertIs(_options.get("verify_projection"), True)
                self.assertTrue(Path(_options["projection_parent"]).is_dir())

        verifier_module.verify.side_effect = verify
        previous = {signum: signal.getsignal(signum) for signum in (signal.SIGTERM, signal.SIGINT)}
        with tempfile.TemporaryDirectory() as temporary:
            scratch_parent = Path(temporary)

            def acquire(_root, lifecycle_root, _state, _helper, _deadline):
                return {
                    "cli": lifecycle_root / "cli",
                    "python": lifecycle_root / "python",
                    "sdk_root": lifecycle_root / "sdk",
                    "runtime_root": lifecycle_root,
                }

            with mock.patch.object(
                smoke, "load_local_module", side_effect=[acquisition, verifier_module]
            ), mock.patch.object(smoke, "verify_helper_constants"), mock.patch.object(
                smoke, "normalized_listener_snapshot", return_value="stable\n"
            ), mock.patch.object(smoke, "acquire_runtime_bundle", side_effect=acquire), mock.patch.object(
                smoke, "_run_smoke", return_value=self.evidence()
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.run_acquired_smoke(
                        root,
                        scratch_parent,
                        **self.valid_gates(),
                    )
            self.assertFalse(observation.exists())
            self.assertEqual(list(scratch_parent.iterdir()), [])
            self.assertEqual(
                {signum: signal.getsignal(signum) for signum in previous},
                previous,
            )

    def test_signal_before_success_commit_boundary_rolls_back_owned_observation(self):
        root = Path(__file__).resolve().parents[4]
        observation = root / "feasibility/tf00/f3b2_successor_r4" / smoke.OBSERVATION_FILENAME
        acquisition = self.FakeAcquisition()
        verifier_module = mock.Mock()
        with tempfile.TemporaryDirectory() as temporary:
            scratch_parent = Path(temporary)

            def acquire(_root, lifecycle_root, _state, _helper, _deadline):
                return {
                    "cli": lifecycle_root / "cli",
                    "python": lifecycle_root / "python",
                    "sdk_root": lifecycle_root / "sdk",
                    "runtime_root": lifecycle_root,
                }

            verify_owned = smoke.verify_owned_observation

            def interrupting_verify(state):
                os.kill(os.getpid(), signal.SIGTERM)
                verify_owned(state)

            with mock.patch.object(
                smoke, "load_local_module", side_effect=[acquisition, verifier_module]
            ), mock.patch.object(smoke, "verify_helper_constants"), mock.patch.object(
                smoke, "normalized_listener_snapshot", return_value="stable\n"
            ), mock.patch.object(smoke, "acquire_runtime_bundle", side_effect=acquire), mock.patch.object(
                smoke, "_run_smoke", return_value=self.evidence()
            ), mock.patch.object(
                smoke, "verify_owned_observation", side_effect=interrupting_verify
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.run_acquired_smoke(root, scratch_parent, **self.valid_gates())
            self.assertFalse(observation.exists())
            self.assertEqual(list(scratch_parent.iterdir()), [])

    def test_signal_after_commit_mask_transition_uses_caller_handler(self):
        observed = []

        def caller_handler(signum, _frame):
            observed.append(signum)

        previous_caller = {signum: signal.getsignal(signum) for signum in smoke.INTERRUPT_SIGNALS}
        for signum in smoke.INTERRUPT_SIGNALS:
            signal.signal(signum, caller_handler)
        installed = smoke.install_signal_handlers()
        try:
            with tempfile.TemporaryDirectory() as temporary:
                observation = Path(temporary) / "observation.json"
                document = smoke.make_observation(
                    "127.0.0.1",
                    7233,
                    dict(smoke.EXPECTED_VERSIONS),
                    "before\n",
                    "before\n",
                    True,
                    True,
                    self.successor_binding(),
                )
                state = smoke.PublicationState(observation)
                smoke.exclusive_atomic_json(observation, document, state)
                completion = {"handlers_restored": False, "succeeded": False}
                release = smoke.release_publication_lock

                def interrupting_release(publication):
                    os.kill(os.getpid(), signal.SIGTERM)
                    release(publication)

                with mock.patch.object(
                    smoke, "release_publication_lock", side_effect=interrupting_release
                ):
                    smoke.commit_owned_publication(state, installed, completion)
                self.assertEqual(observed, [signal.SIGTERM])
                self.assertTrue(completion["handlers_restored"])
                self.assertTrue(completion["succeeded"])
                self.assertTrue(observation.exists())
        finally:
            for signum, handler in previous_caller.items():
                signal.signal(signum, handler)

    def test_publication_commit_expiry_fails_before_success_boundary(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            state = smoke.PublicationState(observation)
            smoke.exclusive_atomic_json(observation, self.publication_document(), state)
            completion = {"handlers_restored": False, "succeeded": False}
            expired = mock.Mock()
            expired.remaining.side_effect = [None, None, smoke.SmokeError("synthetic deadline expiry")]
            with self.assertRaises(smoke.SmokeError):
                smoke.commit_owned_publication(
                    state,
                    {},
                    completion,
                    expired,
                )
            self.assertFalse(completion["succeeded"])
            self.assertFalse(state.committed)
            smoke.rollback_owned_publication(state)

    def test_normal_failure_restores_handlers_before_outer_deadline_exit(self):
        events = []

        class TrackingAcquisition(self.FakeAcquisition):
            @contextlib.contextmanager
            def absolute_deadline(self, _deadline, _message):
                events.append("outer-enter")
                try:
                    yield
                finally:
                    events.append("outer-exit")

        root = Path(__file__).resolve().parents[4]
        verifier_module = mock.Mock()
        acquisition = TrackingAcquisition()
        with tempfile.TemporaryDirectory() as temporary:
            with mock.patch.object(
                smoke, "load_local_module", side_effect=[acquisition, verifier_module]
            ), mock.patch.object(smoke, "verify_helper_constants"), mock.patch.object(
                smoke, "install_signal_handlers", return_value={}
            ), mock.patch.object(
                smoke,
                "normalized_listener_snapshot",
                side_effect=smoke.SmokeError("synthetic outer expiry"),
            ), mock.patch.object(
                smoke, "emergency_lifecycle_cleanup"
            ), mock.patch.object(
                smoke,
                "restore_signal_handlers",
                side_effect=lambda _previous: events.append("restore"),
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.run_acquired_smoke(root, Path(temporary), **self.valid_gates())
        self.assertLess(events.index("outer-enter"), events.index("restore"))
        self.assertLess(events.index("restore"), events.index("outer-exit"))

    def test_emergency_restores_handlers_before_deadline_expiry(self):
        events = []

        class ExpiringAcquisition(self.FakeAcquisition):
            @contextlib.contextmanager
            def absolute_deadline(self, _deadline, _message):
                events.append("emergency-enter")
                yield
                events.append("emergency-expire")
                raise smoke.SmokeError("synthetic emergency expiry")

        with tempfile.TemporaryDirectory() as temporary:
            publication = smoke.PublicationState(Path(temporary) / "observation.json")
            lifecycle_state = {
                "acquisition_children": None,
                "database": None,
                "lifecycle_root": None,
                "pgid": None,
                "process": None,
                "scratch": None,
            }
            with mock.patch.object(smoke, "rollback_owned_publication"), mock.patch.object(
                smoke,
                "restore_signal_handlers",
                side_effect=lambda _previous: events.append("restore"),
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.emergency_lifecycle_cleanup(
                        publication,
                        lifecycle_state,
                        ExpiringAcquisition(),
                    )
        self.assertLess(events.index("emergency-enter"), events.index("restore"))
        self.assertLess(events.index("restore"), events.index("emergency-expire"))

    def test_expired_parent_with_zero_timer_does_not_restart_emergency_deadline(self):
        acquisition = mock.Mock()
        lifecycle_state = {
            "acquisition_children": smoke.ACQUISITION_CHILDREN_UNKNOWN,
            "database": Path("/synthetic/database"),
            "lifecycle_root": Path("/synthetic/lifecycle"),
            "pgid": 4321,
            "process": object(),
            "scratch": Path("/synthetic/scratch"),
        }
        original = dict(lifecycle_state)
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(
            smoke.time, "monotonic", return_value=100.0
        ), mock.patch.object(
            smoke.signal, "getitimer", return_value=(0.0, 0.0)
        ):
            publication = smoke.PublicationState(Path(temporary) / "observation.json")
            with self.assertRaisesRegex(smoke.SmokeError, "parent lifecycle deadline exhausted"):
                smoke.emergency_lifecycle_cleanup(
                    publication,
                    lifecycle_state,
                    acquisition,
                    parent_deadline=100.0,
                )
        acquisition.absolute_deadline.assert_not_called()
        self.assertEqual(lifecycle_state, original)

    def test_emergency_deadline_is_clamped_to_parent_remaining_time(self):
        deadlines = []

        class TrackingAcquisition(self.FakeAcquisition):
            @contextlib.contextmanager
            def absolute_deadline(self, deadline, _message):
                deadlines.append(deadline)
                yield

        lifecycle_state = {
            "acquisition_children": None,
            "database": None,
            "lifecycle_root": None,
            "pgid": None,
            "process": None,
            "scratch": None,
        }
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(
            smoke.time, "monotonic", return_value=100.0
        ), mock.patch.object(smoke, "rollback_owned_publication"):
            smoke.emergency_lifecycle_cleanup(
                smoke.PublicationState(Path(temporary) / "observation.json"),
                lifecycle_state,
                TrackingAcquisition(),
                parent_deadline=105.0,
            )
        self.assertEqual(deadlines, [105.0])


if __name__ == "__main__":
    unittest.main()
