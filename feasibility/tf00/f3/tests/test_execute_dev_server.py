from __future__ import annotations

import contextlib
import json
import os
import signal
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
            "127.0.0.1", 7233, versions, "before\n", "before\n", True, True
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

    def test_owned_publication_rollback_fsyncs_each_unlink(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            observation = root / "observation.json"
            hidden = root / ".observation.json.owned"
            hidden.write_bytes(b"owned")
            os.link(hidden, observation)
            identity = smoke.regular_file_identity(hidden)
            state = smoke.PublicationState(observation)
            state.temporary_path = hidden
            state.temporary_identity = identity
            state.observation_identity = identity
            with mock.patch.object(smoke, "fsync_directory") as directory_sync:
                smoke.rollback_owned_publication(state)
            self.assertFalse(hidden.exists())
            self.assertFalse(observation.exists())
            self.assertEqual(directory_sync.call_count, 2)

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

    def test_publication_rename_unavailable_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            source = Path(temporary) / "source"
            target = Path(temporary) / "target"
            source.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            smoke.acquire_publication_lock(state)
            try:
                with mock.patch.object(
                    smoke.ctypes, "CDLL", side_effect=OSError("synthetic symbol failure")
                ):
                    with self.assertRaises(smoke.SmokeError):
                        smoke.rename_publication_exclusive(state, source, target)
                self.assertTrue(source.exists())
                self.assertFalse(target.exists())
            finally:
                smoke.release_publication_lock(state)

    def test_publication_cleanup_preserves_replaced_or_concurrent_observation(self):
        document = smoke.make_observation(
            "127.0.0.1", 7233, dict(smoke.EXPECTED_VERSIONS), "before\n", "before\n", True, True
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            observation = root / "observation.json"
            prior = root / "prior.json"
            prior.write_bytes(b"prior")
            state = smoke.PublicationState(observation)
            state.observation_identity = smoke.regular_file_identity(prior)
            observation.write_bytes(b"external")
            smoke.rollback_owned_publication(state)
            self.assertEqual(observation.read_bytes(), b"external")

            observation.unlink()

            def concurrent_create(_source, destination, **_options):
                Path(destination).write_bytes(b"concurrent")
                raise FileExistsError("synthetic publication collision")

            collision_state = smoke.PublicationState(observation)
            with mock.patch.object(smoke.os, "link", side_effect=concurrent_create):
                with self.assertRaises(smoke.SmokeError):
                    smoke.exclusive_atomic_json(observation, document, collision_state)
            self.assertEqual(observation.read_bytes(), b"concurrent")
            self.assertIsNone(collision_state.observation_identity)
            self.assertIsNone(collision_state.temporary_path)

    def test_temporary_unlink_failure_remains_owned_for_emergency_retry(self):
        document = smoke.make_observation(
            "127.0.0.1", 7233, dict(smoke.EXPECTED_VERSIONS), "before\n", "before\n", True, True
        )
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            state = smoke.PublicationState(observation)
            original_unlink = Path.unlink

            def fail_hidden(path, *arguments, **keywords):
                if (
                    state.temporary_quarantine_path is not None
                    and path == state.temporary_quarantine_path
                ):
                    raise OSError("synthetic hidden unlink failure")
                return original_unlink(path, *arguments, **keywords)

            with mock.patch.object(Path, "unlink", new=fail_hidden):
                with self.assertRaises(smoke.SmokeError):
                    smoke.exclusive_atomic_json(observation, document, state)
            self.assertFalse(observation.exists())
            self.assertIsNotNone(state.temporary_path)
            self.assertFalse(state.temporary_path.exists())
            self.assertTrue(state.temporary_quarantine_path.exists())
            smoke.rollback_owned_publication(state)
            self.assertIsNone(state.temporary_path)
            self.assertIsNone(state.temporary_quarantine_path)

    def test_quarantined_unlink_failure_remains_owned_for_emergency_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            observation.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            state.observation_identity = smoke.regular_file_identity(observation)
            original_unlink = Path.unlink

            def fail_quarantine(path, *arguments, **keywords):
                if ".rollback." in path.name:
                    raise OSError("synthetic quarantine unlink failure")
                return original_unlink(path, *arguments, **keywords)

            with mock.patch.object(Path, "unlink", new=fail_quarantine):
                with self.assertRaises(smoke.SmokeError):
                    smoke.rollback_owned_publication(state)
            self.assertFalse(observation.exists())
            self.assertIsNotNone(state.observation_identity)
            self.assertIsNotNone(state.observation_quarantine_path)
            self.assertTrue(state.observation_quarantine_path.exists())
            smoke.rollback_owned_publication(state)
            self.assertFalse(observation.exists())
            self.assertIsNone(state.observation_identity)

    def test_exclusive_rename_failure_preserves_owned_destination_for_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            observation.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            state.observation_identity = smoke.regular_file_identity(observation)
            with mock.patch.object(
                smoke,
                "rename_publication_exclusive",
                side_effect=smoke.SmokeError("synthetic exclusive rename failure"),
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.rollback_owned_publication(state)
            self.assertEqual(observation.read_bytes(), b"owned")
            self.assertIsNotNone(state.observation_identity)
            smoke.rollback_owned_publication(state)
            self.assertFalse(observation.exists())

    def test_replacement_in_check_to_rename_window_is_restored_not_unlinked(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            observation.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            state.observation_identity = smoke.regular_file_identity(observation)
            rename = smoke.rename_publication_exclusive
            replaced = False

            def replace_then_rename(publication, source, target):
                nonlocal replaced
                if source == observation and not replaced:
                    replaced = True
                    observation.unlink()
                    observation.write_bytes(b"external")
                return rename(publication, source, target)

            with mock.patch.object(
                smoke, "rename_publication_exclusive", side_effect=replace_then_rename
            ):
                smoke.rollback_owned_publication(state)
            self.assertTrue(replaced)
            self.assertEqual(observation.read_bytes(), b"external")
            self.assertIsNone(state.observation_identity)
            self.assertIsNone(state.observation_quarantine_path)

    def test_temporary_replacement_in_check_to_rename_window_is_preserved(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            hidden = Path(temporary) / ".observation.json.owned"
            hidden.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            state.temporary_path = hidden
            state.temporary_identity = smoke.regular_file_identity(hidden)
            rename = smoke.rename_publication_exclusive
            replaced = False

            def replace_then_rename(publication, source, target):
                nonlocal replaced
                if source == hidden and not replaced:
                    replaced = True
                    hidden.unlink()
                    hidden.write_bytes(b"external")
                return rename(publication, source, target)

            with mock.patch.object(
                smoke, "rename_publication_exclusive", side_effect=replace_then_rename
            ):
                smoke.rollback_owned_publication(state)
            self.assertTrue(replaced)
            self.assertEqual(hidden.read_bytes(), b"external")
            self.assertIsNone(state.temporary_identity)
            self.assertIsNone(state.temporary_quarantine_path)

    def test_transient_quarantine_inspection_error_retries_owned_cleanup(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            observation.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            state.observation_identity = smoke.regular_file_identity(observation)
            original_lstat = Path.lstat
            failed = False

            def fail_once(path):
                nonlocal failed
                if path == state.observation_quarantine_path and not failed:
                    failed = True
                    raise OSError("synthetic transient quarantine inspection failure")
                return original_lstat(path)

            with mock.patch.object(Path, "lstat", new=fail_once):
                with self.assertRaises(smoke.SmokeError):
                    smoke.rollback_owned_publication(state)
            self.assertFalse(observation.exists())
            self.assertFalse(state.observation_quarantine_external)
            self.assertTrue(state.observation_quarantine_path.exists())
            smoke.rollback_owned_publication(state)
            self.assertFalse(observation.exists())
            self.assertIsNone(state.observation_identity)

    def test_replaced_quarantine_is_restored_instead_of_unlinked(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            observation.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            state.observation_identity = smoke.regular_file_identity(observation)
            original_unlink = Path.unlink

            def fail_owned_quarantine(path, *arguments, **keywords):
                if ".rollback." in path.name:
                    raise OSError("synthetic quarantine unlink failure")
                return original_unlink(path, *arguments, **keywords)

            with mock.patch.object(Path, "unlink", new=fail_owned_quarantine):
                with self.assertRaises(smoke.SmokeError):
                    smoke.rollback_owned_publication(state)
            quarantine = state.observation_quarantine_path
            quarantine.unlink()
            quarantine.write_bytes(b"external")
            smoke.rollback_owned_publication(state)
            self.assertEqual(observation.read_bytes(), b"external")
            self.assertIsNone(state.observation_identity)
            self.assertIsNone(state.observation_quarantine_path)

    def test_directory_fsync_failures_roll_back_destination_without_residue(self):
        document = smoke.make_observation(
            "127.0.0.1", 7233, dict(smoke.EXPECTED_VERSIONS), "before\n", "before\n", True, True
        )
        for failure_call, expected_calls in ((1, 3), (2, 4)):
            with self.subTest(failure_call=failure_call), tempfile.TemporaryDirectory() as temporary:
                observation = Path(temporary) / "observation.json"
                state = smoke.PublicationState(observation)
                call_count = 0

                def fail_selected_sync(_parent, *_arguments):
                    nonlocal call_count
                    call_count += 1
                    if call_count == failure_call:
                        raise smoke.SmokeError("synthetic directory fsync failure")

                with mock.patch.object(smoke, "fsync_directory", side_effect=fail_selected_sync):
                    with self.assertRaises(smoke.SmokeError):
                        smoke.exclusive_atomic_json(observation, document, state)
                self.assertEqual(call_count, expected_calls)
                self.assertFalse(observation.exists())
                self.assertIsNone(state.temporary_path)
                self.assertIsNone(state.observation_identity)

    def test_isolated_unlink_fsync_failure_retries_directory_durability(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            observation.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            state.observation_identity = smoke.regular_file_identity(observation)
            sync = mock.Mock(side_effect=[smoke.SmokeError("synthetic fsync failure"), None])
            with mock.patch.object(smoke, "fsync_directory", sync):
                with self.assertRaises(smoke.SmokeError):
                    smoke.rollback_owned_publication(state)
                self.assertFalse(observation.exists())
                self.assertTrue(state.observation_fsync_pending)
                self.assertIsNotNone(state.observation_identity)
                smoke.rollback_owned_publication(state)
            self.assertEqual(sync.call_count, 2)
            self.assertFalse(state.observation_fsync_pending)
            self.assertIsNone(state.observation_identity)
            self.assertEqual(state.lock_descriptor, -1)

    def test_process_group_cleanup_escalates_when_leader_exits_first(self):
        class FakeProcess:
            def __init__(self):
                self.returncode = 0

            def poll(self):
                return self.returncode

            def wait(self, timeout=None):
                return self.returncode

            def communicate(self, timeout=None):
                return b"", b""

        calls = [0]
        def group_empty(_pgid):
            calls[0] += 1
            return calls[0] > 1

        with mock.patch.object(smoke, "process_group_empty", side_effect=group_empty), mock.patch.object(
            smoke.os, "killpg"
        ) as killpg:
            process = FakeProcess()
            smoke.terminate_process_group(process, 99, smoke.Deadline(5))
        self.assertTrue(any(call.args[1] == smoke.signal.SIGTERM for call in killpg.call_args_list))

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

        with mock.patch.object(
            smoke, "direct_child_pids", side_effect=[set(), {4321}]
        ), mock.patch.object(
            smoke,
            "terminate_unregistered_acquisition_children",
            side_effect=smoke.SmokeError("synthetic first cleanup failure"),
        ):
            with self.assertRaises(smoke.SmokeError):
                smoke.call_immutable_acquisition_child(
                    fail_action, lifecycle_state
                )
        self.assertEqual(lifecycle_state["acquisition_children"], {4321})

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
            terminate.assert_called_once_with({4321})
        self.assertIsNone(lifecycle_state["acquisition_children"])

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
        )

        def verify(candidate):
            payload = (json.dumps(candidate, indent=2, sort_keys=True) + "\n").encode("utf-8")
            verifier.verify_observation(payload)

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
        for relative in verifier.F3A_FILES + verifier.F3B1_STATIC_FILES + (verifier.RUNTIME_OBSERVATION,):
            contents[relative] = (root / "feasibility/tf00/f3" / relative).read_bytes()
        contents[verifier.RUNTIME_OBSERVATION] = contents[verifier.RUNTIME_OBSERVATION].replace(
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
            smoke, "assert_group_limits"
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
        observation = root / "feasibility/tf00/f3" / smoke.OBSERVATION_FILENAME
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
        observation = root / "feasibility/tf00/f3" / smoke.OBSERVATION_FILENAME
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
        observation = root / "feasibility/tf00/f3" / smoke.OBSERVATION_FILENAME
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
        observation = root / "feasibility/tf00/f3" / smoke.OBSERVATION_FILENAME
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


if __name__ == "__main__":
    unittest.main()
