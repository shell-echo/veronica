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
            smoke.exclusive_atomic_json(path, document)
            self.assertEqual(json.loads(path.read_text()), document)
            with self.assertRaises(smoke.SmokeError):
                smoke.exclusive_atomic_json(path, document)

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
                if state.temporary_path is not None and path == state.temporary_path:
                    raise OSError("synthetic hidden unlink failure")
                return original_unlink(path, *arguments, **keywords)

            with mock.patch.object(Path, "unlink", new=fail_hidden):
                with self.assertRaises(smoke.SmokeError):
                    smoke.exclusive_atomic_json(observation, document, state)
            self.assertFalse(observation.exists())
            self.assertIsNotNone(state.temporary_path)
            self.assertTrue(state.temporary_path.exists())
            smoke.rollback_owned_publication(state)
            self.assertIsNone(state.temporary_path)

    def test_destination_unlink_failure_remains_owned_for_emergency_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            observation = Path(temporary) / "observation.json"
            observation.write_bytes(b"owned")
            state = smoke.PublicationState(observation)
            state.observation_identity = smoke.regular_file_identity(observation)
            original_unlink = Path.unlink

            def fail_destination(path, *arguments, **keywords):
                if path == observation:
                    raise OSError("synthetic destination unlink failure")
                return original_unlink(path, *arguments, **keywords)

            with mock.patch.object(Path, "unlink", new=fail_destination):
                with self.assertRaises(smoke.SmokeError):
                    smoke.rollback_owned_publication(state)
            self.assertTrue(observation.exists())
            self.assertIsNotNone(state.observation_identity)
            smoke.rollback_owned_publication(state)
            self.assertFalse(observation.exists())
            self.assertIsNone(state.observation_identity)

    def test_directory_fsync_failures_roll_back_destination_without_residue(self):
        document = smoke.make_observation(
            "127.0.0.1", 7233, dict(smoke.EXPECTED_VERSIONS), "before\n", "before\n", True, True
        )
        for failure_call, expected_calls in ((1, 3), (2, 3)):
            with self.subTest(failure_call=failure_call), tempfile.TemporaryDirectory() as temporary:
                observation = Path(temporary) / "observation.json"
                state = smoke.PublicationState(observation)
                call_count = 0

                def fail_selected_sync(_parent):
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

                def acquire(_root, lifecycle_root, _helper, _deadline):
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

            def acquire(_root, lifecycle_root, _helper, _deadline):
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

            def acquire(_root, lifecycle_root, _helper, _deadline):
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

    def test_pending_signal_at_success_commit_rolls_back_owned_observation(self):
        root = Path(__file__).resolve().parents[4]
        observation = root / "feasibility/tf00/f3" / smoke.OBSERVATION_FILENAME
        acquisition = self.FakeAcquisition()
        verifier_module = mock.Mock()
        with tempfile.TemporaryDirectory() as temporary:
            scratch_parent = Path(temporary)

            def acquire(_root, lifecycle_root, _helper, _deadline):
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
                smoke.signal, "sigpending", return_value={signal.SIGTERM}
            ):
                with self.assertRaises(smoke.SmokeError):
                    smoke.run_acquired_smoke(root, scratch_parent, **self.valid_gates())
            self.assertFalse(observation.exists())
            self.assertEqual(list(scratch_parent.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
