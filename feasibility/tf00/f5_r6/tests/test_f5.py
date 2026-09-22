from __future__ import annotations

import importlib.util
import json
import os
import secrets
import selectors
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any, List, Sequence
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = ROOT.parents[2]
sys.path.insert(0, str(ROOT))

import reference_harness as harness
import run_f5
import verify_candidate


TEST_SUITE_RUN_ID = secrets.token_hex(16)
TEST_SUITE_PREFIX = "veronica-tf00-f5-%s-" % TEST_SUITE_RUN_ID
REAL_POPEN = run_f5.subprocess.Popen
REAL_SELECTOR_FACTORY = selectors.DefaultSelector


def suite_residue() -> List[Path]:
    return sorted(
        path
        for path in Path(tempfile.gettempdir()).iterdir()
        if path.name.startswith(TEST_SUITE_PREFIX)
    )


def force_remove_test_path(path: Path) -> None:
    try:
        if path.is_symlink():
            path.unlink()
        elif path.exists():
            shutil.rmtree(str(path), ignore_errors=False)
    except FileNotFoundError:
        pass


def new_test_scratch(label: str = "") -> Path:
    return Path(tempfile.mkdtemp(prefix=TEST_SUITE_PREFIX + label))


def setUpModule() -> None:
    residue = suite_residue()
    if residue:
        raise AssertionError("r6 test prefix was not empty before suite: %r" % residue)


def tearDownModule() -> None:
    residue = suite_residue()
    for path in residue:
        force_remove_test_path(path)
    if residue:
        raise AssertionError("r6 tests left scratch residue: %r" % residue)


def load_reducer() -> Any:
    path = REPOSITORY / "feasibility/tf00/f5_baseline_v1/t6_reducer.py"
    spec = importlib.util.spec_from_file_location("test_f5_reducer", str(path))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


REDUCER = load_reducer()


def projection(root: Path, files: Sequence[str]) -> Any:
    return {relative: (root / relative).read_bytes() for relative in files}


class HarnessTests(unittest.TestCase):
    def test_canonical_digest_is_stable(self) -> None:
        self.assertEqual(harness.canonical_bytes({"b": 2, "a": 1}), b'{"a":1,"b":2}')
        self.assertRegex(harness.digest({"a": 1}), r"^sha256:[0-9a-f]{64}$")

    def test_expected_absent_race_has_one_winner(self) -> None:
        model = harness.LifecycleModel()
        self.assertTrue(model.acquire_absent("id", "subject", "scope", "token"))
        self.assertFalse(model.acquire_absent("id", "subject", "scope", "other"))
        self.assertEqual(model.current.generation, 1)

    def test_successor_is_exact_expected_current_cas(self) -> None:
        model = harness.LifecycleModel()
        model.acquire_absent("id", "subject", "scope", "first")
        self.assertFalse(model.successor(2, "first", "second", "renewed"))
        self.assertFalse(model.successor(1, "wrong", "second", "renewed"))
        self.assertTrue(model.successor(1, "first", "second", "renewed"))
        self.assertEqual(model.current.generation, 2)

    def test_wall_clock_is_observation_only(self) -> None:
        model = harness.LifecycleModel()
        model.acquire_absent("id", "subject", "scope", "first")
        before = model.current
        self.assertEqual(model.observe_wall_clock(32503680000.0), before)
        self.assertEqual(model.current, before)

    def test_gate_only_increments_on_authorized_call(self) -> None:
        authority = harness.Authority("id", "subject", "scope", 2, harness.token_digest("token"), "active")
        gate = harness.AdapterGate(authority)
        self.assertFalse(gate.protected_call("wrong", "scope", 2, "token", True))
        self.assertEqual(gate.cli_invocations, 0)
        self.assertTrue(gate.protected_call("subject", "scope", 2, "token", True))
        self.assertEqual(gate.cli_invocations, 1)

    def test_destroy_timeout_model_blocks_absence_and_identity_reuse(self) -> None:
        pending, terminal = harness.model_destroy_timeout("destroy-operation")
        self.assertEqual(pending.cleanup_state, "pending")
        self.assertFalse(pending.timeout_observed)
        self.assertEqual(terminal.cleanup_state, "unknown")
        self.assertTrue(terminal.timeout_observed)
        self.assertFalse(terminal.resource_treated_absent)
        self.assertFalse(terminal.identity_reusable)

    def test_reference_candidate_has_exact_three_valid_runs(self) -> None:
        candidate = harness.reference_candidate()
        parsed = REDUCER.CandidateRecord(
            hypothesis_id=candidate["hypothesis_id"],
            family_id=candidate["family_id"],
            candidate_id=candidate["candidate_id"],
            runs=tuple(REDUCER.parse_run(run) for run in candidate["runs"]),
        )
        parsed.validate()
        self.assertEqual(parsed.disposition().value, "pass")
        for run in candidate["runs"]:
            self.assertEqual({item["fixture_id"] for item in run["fixtures"]}, set(harness.FIXTURES))

    def test_reference_five_negative_fixtures_are_pre_cli(self) -> None:
        run = harness.reference_candidate()["runs"][0]
        negative = {item["fixture_id"]: item for item in run["fixtures"] if item["fixture_id"] in harness.NEGATIVE_PRE_CLI}
        self.assertEqual(set(negative), set(harness.NEGATIVE_PRE_CLI))
        for item in negative.values():
            self.assertEqual(item["outcome"], "pass")
            self.assertTrue(item["adapter_rejected"])
            self.assertEqual(item["cli_invocations_before"], item["cli_invocations_after"])

    def test_unavailable_candidate_matches_baseline_schema(self) -> None:
        candidate = harness.unavailable_candidate("apple-container", run_f5.APPLE_CANDIDATE)
        parsed = REDUCER.CandidateRecord(
            "T6", "apple-container", run_f5.APPLE_CANDIDATE,
            tuple(REDUCER.parse_run(run) for run in candidate["runs"]),
        )
        parsed.validate()
        self.assertEqual(parsed.disposition().value, "unknown")

    def test_unknown_fixture_records_keep_negative_ledger_equal(self) -> None:
        fixtures = harness.all_fixtures_unknown("incomplete-observation", {"reason": "test"}, 7)
        negative = [item for item in fixtures if item["fixture_id"] in harness.NEGATIVE_PRE_CLI]
        self.assertEqual(len(negative), 5)
        self.assertTrue(all(item["cli_invocations_before"] == 7 for item in negative))
        self.assertTrue(all(item["cli_invocations_after"] == 7 for item in negative))


class RunnerStructureTests(unittest.TestCase):
    def test_create_args_lock_isolation_and_resource_limits(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            run_dir = Path(directory)
            args = run_f5.build_create_args("a" * 32, 0, run_dir)
        joined = " ".join(args)
        for marker in (
            "--pull=never", "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--cpus=0.5", "--memory=128m",
            "--pids-limit=32", "docker.io/library/alpine@sha256:",
        ):
            self.assertIn(marker, joined)
        for forbidden in ("--privileged", "--network=host", "/var/run/docker.sock"):
            self.assertNotIn(forbidden, joined)

    def test_create_args_have_exact_labels(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            args = run_f5.build_create_args("b" * 32, 2, Path(directory))
        labels = [args[index + 1] for index, value in enumerate(args) if value == "--label"]
        self.assertEqual(set(labels), {"io.veronica.tf00.unit=f5", "io.veronica.tf00.run=" + "b" * 32, "io.veronica.tf00.index=2", "io.veronica.tf00.generation=2"})

    def test_container_names_are_bounded_and_unique(self) -> None:
        run_id = "c" * 32
        names = {run_f5.container_name(run_id, index) for index in range(3)}
        self.assertEqual(len(names), 3)
        self.assertTrue(all(name.startswith("veronica-tf00-f5-") for name in names))

    def _inspect(self, run_id: str, index: int, run_dir: Path = Path("/tmp/f5-test")) -> Any:
        return {
            "Id": "a" * 64,
            "Name": "/" + run_f5.container_name(run_id, index),
            "Config": {
                "Labels": run_f5.expected_labels(run_id, index),
                "Image": run_f5.IMAGE,
                "Cmd": ["/bin/sh", "-c", run_f5.WORKLOAD_SCRIPT],
                "Env": ["PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"],
            },
            "HostConfig": {
                "NetworkMode": "none",
                "ReadonlyRootfs": True,
                "Privileged": False,
                "PortBindings": {},
                "Devices": [],
                "PidMode": "",
                "IpcMode": "private",
                "UTSMode": "",
                "CapDrop": ["ALL"],
                "SecurityOpt": ["no-new-privileges"],
                "NanoCpus": 500000000,
                "Memory": 134217728,
                "PidsLimit": 32,
                "Tmpfs": {"/tmp": "rw,noexec,nosuid,nodev,size=16m"},
            },
            "Mounts": [
                {"Type": "bind", "Source": str(run_dir / "writable"), "Destination": "/workspace", "RW": True},
                {"Type": "bind", "Source": str(run_dir / "readonly"), "Destination": "/fixture", "RW": False},
                {"Type": "bind", "Source": str(run_dir / "credential"), "Destination": "/run/secrets/veronica", "RW": False},
            ],
        }

    def test_owned_identity_accepts_exact_cross_match(self) -> None:
        run_id = "d" * 32
        value = run_f5.owned_identity(self._inspect(run_id, 0), run_id, 0, run_f5.container_name(run_id, 0))
        self.assertEqual(value, "a" * 64)

    def test_owned_identity_rejects_foreign_label(self) -> None:
        run_id = "e" * 32
        data = self._inspect(run_id, 0)
        data["Config"]["Labels"][run_f5.RUN_LABEL_KEY] = "foreign"
        with self.assertRaises(run_f5.UnsafeOwnership):
            run_f5.owned_identity(data, run_id, 0, run_f5.container_name(run_id, 0))

    def test_owned_identity_rejects_network_drift(self) -> None:
        run_id = "f" * 32
        data = self._inspect(run_id, 0)
        data["HostConfig"]["NetworkMode"] = "bridge"
        with self.assertRaises(run_f5.ExperimentError):
            run_f5.validate_isolation(data, Path("/tmp/f5-test"))

    def test_isolation_accepts_exact_resources_and_mounts(self) -> None:
        run_id = "0" * 32
        run_f5.validate_isolation(self._inspect(run_id, 0), Path("/tmp/f5-test"))

    def test_isolation_rejects_extra_mount(self) -> None:
        run_id = "1" * 32
        data = self._inspect(run_id, 0)
        data["Mounts"].append({"Type": "bind", "Source": "/tmp/foreign", "Destination": "/foreign", "RW": True})
        with self.assertRaises(run_f5.ExperimentError):
            run_f5.validate_isolation(data, Path("/tmp/f5-test"))

    def test_strict_json_rejects_duplicate_key(self) -> None:
        with self.assertRaises(run_f5.ExperimentError):
            run_f5.strict_json_bytes(b'{"a":1,"a":2}', "test")

    def test_workload_parser_accepts_only_exact_digest_output(self) -> None:
        credential = "1" * 64
        stdout = ("FS_WRITABLE_OK\nROOT_READONLY_OK\nFIXTURE_READONLY_OK\nNETWORK_ROUTE_LINES=1\nCREDENTIAL_SHA256=%s\n" % credential).encode()
        result = run_f5.CommandResult(("docker",), 0, stdout, b"", False, 1)
        evidence = run_f5._validate_workload(result, credential)
        self.assertEqual(evidence["credential_digest"], "sha256:" + credential)

    def test_workload_parser_rejects_extra_output(self) -> None:
        credential = "2" * 64
        stdout = ("FS_WRITABLE_OK\nROOT_READONLY_OK\nFIXTURE_READONLY_OK\nNETWORK_ROUTE_LINES=1\nCREDENTIAL_SHA256=%s\nSECRET=bad\n" % credential).encode()
        result = run_f5.CommandResult(("docker",), 0, stdout, b"", False, 1)
        with self.assertRaises(run_f5.ExperimentError):
            run_f5._validate_workload(result, credential)


class FakeCli:
    def __init__(self, results: Sequence[run_f5.CommandResult]) -> None:
        self.results = list(results)
        self.calls: List[List[str]] = []

    def call(self, args: Sequence[str], timeout: float = run_f5.COMMAND_TIMEOUT) -> run_f5.CommandResult:
        self.calls.append(list(args))
        if not self.results:
            raise AssertionError("unexpected CLI call")
        return self.results.pop(0)


def result(returncode: int, stdout: bytes = b"", stderr: bytes = b"") -> run_f5.CommandResult:
    return run_f5.CommandResult(("docker",), returncode, stdout, stderr, False, 1)


class CleanupTests(unittest.TestCase):
    def test_absent_cleanup_proves_name_and_label_set_empty(self) -> None:
        missing = result(1, stderr=b"Error: No such object: expected\n")
        cli = FakeCli([missing, missing, result(0)])
        evidence = run_f5.safe_cleanup_one(cli, "a" * 32, 0)
        self.assertTrue(evidence["absent"])
        self.assertFalse(any(call[0] == "rm" for call in cli.calls))

    def test_foreign_identity_is_never_removed(self) -> None:
        run_id = "b" * 32
        inspect = {
            "Id": "a" * 64,
            "Name": "/" + run_f5.container_name(run_id, 0),
            "Config": {"Labels": {"io.veronica.tf00.unit": "foreign"}},
            "HostConfig": {"NetworkMode": "none", "ReadonlyRootfs": True, "CapDrop": ["ALL"], "SecurityOpt": ["no-new-privileges"]},
        }
        cli = FakeCli([result(0, json.dumps(inspect).encode())])
        with self.assertRaises(run_f5.UnsafeOwnership):
            run_f5.safe_cleanup_one(cli, run_id, 0)
        self.assertFalse(any(call[0] == "rm" for call in cli.calls))

    def test_owned_cleanup_removes_exact_id_then_proves_absent(self) -> None:
        run_id = "c" * 32
        inspect = {
            "Id": "a" * 64,
            "Name": "/" + run_f5.container_name(run_id, 0),
            "Config": {"Labels": run_f5.expected_labels(run_id, 0)},
            "HostConfig": {"NetworkMode": "none", "ReadonlyRootfs": True, "CapDrop": ["ALL"], "SecurityOpt": ["no-new-privileges"]},
        }
        missing = result(1, stderr=b"Error: No such object: expected\n")
        cli = FakeCli([result(0, json.dumps(inspect).encode()), result(0), missing, result(0)])
        evidence = run_f5.safe_cleanup_one(cli, run_id, 0)
        self.assertEqual(evidence["removed_id"], "a" * 64)
        remove_calls = [call for call in cli.calls if call[0] == "rm"]
        self.assertEqual(remove_calls, [["rm", "-f", "a" * 64]])

    def test_generic_inspect_error_is_unknown_not_absent(self) -> None:
        cli = FakeCli([result(1, stderr=b"daemon unavailable\n")])
        with self.assertRaises(run_f5.ExperimentError):
            run_f5.safe_cleanup_one(cli, "d" * 32, 0)
        self.assertFalse(any(call[0] == "rm" for call in cli.calls))

    def test_scratch_child_removes_only_exact_task_namespace(self) -> None:
        run_id = TEST_SUITE_RUN_ID
        scratch = new_test_scratch("exact-")
        self.addCleanup(force_remove_test_path, scratch)
        (scratch / "credential").write_text("synthetic", encoding="utf-8")
        self.assertEqual(run_f5.cleanup_scratch_child(scratch, run_id), 0)
        self.assertFalse(scratch.exists())

    def test_scratch_child_rejects_wrong_namespace_and_symlink(self) -> None:
        run_id = TEST_SUITE_RUN_ID
        with tempfile.TemporaryDirectory() as directory:
            wrong = Path(directory)
            with self.assertRaises(run_f5.UnsafeOwnership):
                run_f5.cleanup_scratch_child(wrong, run_id)
        target = new_test_scratch("target-")
        link = Path(tempfile.gettempdir()) / (TEST_SUITE_PREFIX + "link")
        self.addCleanup(force_remove_test_path, target)
        self.addCleanup(force_remove_test_path, link)
        link.symlink_to(target, target_is_directory=True)
        with self.assertRaises(run_f5.UnsafeOwnership):
            run_f5.cleanup_scratch_child(link, run_id)

    def test_bounded_scratch_cleanup_runs_in_child_and_proves_absence(self) -> None:
        run_id = TEST_SUITE_RUN_ID
        scratch = new_test_scratch("bounded-")
        self.addCleanup(force_remove_test_path, scratch)
        (scratch / "nested").mkdir()
        (scratch / "nested" / "value").write_text("synthetic", encoding="utf-8")
        state, evidence = run_f5.bounded_scratch_cleanup(
            scratch, run_id, time.monotonic() + 5.0
        )
        self.assertEqual(state, "succeeded")
        self.assertTrue(evidence["absent"])
        self.assertFalse(scratch.exists())


class ReducerIntegrationTests(unittest.TestCase):
    def test_reference_only_cannot_pass_t6(self) -> None:
        candidates = [
            harness.unavailable_candidate("apple-container", run_f5.APPLE_CANDIDATE),
            harness.unavailable_candidate("boxlite", run_f5.BOXLITE_CANDIDATE),
            harness.unavailable_candidate("docker-desktop", run_f5.DOCKER_CANDIDATE),
            harness.reference_candidate(),
        ]
        self.assertEqual(run_f5.reduce_candidates(candidates)["disposition"], "unknown")

    def test_mature_pass_plus_reference_passes_t6(self) -> None:
        docker = harness.reference_candidate()
        docker["family_id"] = "docker-desktop"
        docker["candidate_id"] = run_f5.DOCKER_CANDIDATE
        for run in docker["runs"]:
            run["family_id"] = "docker-desktop"
            run["candidate_id"] = run_f5.DOCKER_CANDIDATE
            run["run_id"] = "docker-run-%d" % run["run_index"]
        candidates = [
            harness.unavailable_candidate("apple-container", run_f5.APPLE_CANDIDATE),
            harness.unavailable_candidate("boxlite", run_f5.BOXLITE_CANDIDATE),
            docker,
            harness.reference_candidate(),
        ]
        self.assertEqual(run_f5.reduce_candidates(candidates)["disposition"], "pass")

    def test_unconfirmed_license_is_zero_cli_unknown(self) -> None:
        observation, result_value = run_f5.unconfirmed_entitlement_result()
        self.assertEqual(result_value["reduction"]["disposition"], "unknown")
        self.assertEqual(observation["worker"]["docker_cli_invocations"], 0)

    def test_unknown_docker_run_is_baseline_valid(self) -> None:
        run = run_f5.unknown_docker_run(0, "test")
        parsed = REDUCER.parse_run(run)
        self.assertEqual(parsed.outcome().value, "unknown")

    def test_runtime_projection_reproduces_unrun_unknown(self) -> None:
        observation, result_value = run_f5.unconfirmed_entitlement_result()
        verify_candidate.verify_runtime_projection(
            harness.canonical_bytes(observation) + b"\n",
            harness.canonical_bytes(result_value) + b"\n",
            REDUCER,
            result_value["technical_locks_digest"],
        )

    def test_runtime_projection_rejects_tampered_reduction(self) -> None:
        observation, result_value = run_f5.unconfirmed_entitlement_result()
        result_value["reduction"]["disposition"] = "pass"
        with self.assertRaises(ValueError):
            verify_candidate.verify_runtime_projection(
                harness.canonical_bytes(observation) + b"\n",
                harness.canonical_bytes(result_value) + b"\n",
                REDUCER,
                result_value["technical_locks_digest"],
            )


class VerifierProjectionTests(unittest.TestCase):
    def _inputs(self) -> Any:
        return (
            projection(ROOT, verify_candidate.PACKAGE_FILES),
            projection(
                REPOSITORY / "feasibility/tf00/f5_baseline_v1",
                verify_candidate.BASELINE_FILES,
            ),
            projection(
                REPOSITORY / "feasibility/tf00/f5_r5",
                verify_candidate.PREDECESSOR_FILES,
            ),
        )

    def test_pure_projection_accepts_exact_caller_bytes(self) -> None:
        package, baseline, predecessor = self._inputs()
        locks_digest = verify_candidate.sha256(package["LOCKS.json"])
        verify_candidate.verify_projection(
            package, baseline, predecessor, locks_digest
        )

    def test_pure_projection_rejects_predecessor_drift(self) -> None:
        package, baseline, predecessor = self._inputs()
        locks_digest = verify_candidate.sha256(package["LOCKS.json"])
        predecessor["README.md"] += b"drift"
        with self.assertRaises(ValueError):
            verify_candidate.verify_projection(
                package, baseline, predecessor, locks_digest
            )


class DeadlineTests(unittest.TestCase):
    def assert_process_absent(self, pid: int) -> None:
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)

    def test_register_exception_terminates_and_reaps_spawned_process(self) -> None:
        owned_pids: List[int] = []

        def capture_popen(*args: Any, **kwargs: Any) -> Any:
            process = REAL_POPEN(*args, **kwargs)
            owned_pids.append(process.pid)
            return process

        selector = REAL_SELECTOR_FACTORY()
        with mock.patch.object(
            run_f5.selectors, "DefaultSelector", return_value=selector
        ), mock.patch.object(
            selector, "register", side_effect=OSError("register-injected")
        ), mock.patch.object(
            run_f5.subprocess, "Popen", side_effect=capture_popen
        ):
            with self.assertRaises(OSError):
                run_f5.ProcessRunner().run(
                    [str(run_f5.PYTHON_PATH), "-c", "import time; time.sleep(30)"],
                    1.0,
                )
        self.assertEqual(len(owned_pids), 1)
        self.assert_process_absent(owned_pids[0])

    def test_post_popen_stream_setup_fault_is_inside_ownership_boundary(self) -> None:
        owned_pids: List[int] = []
        underlying_stdout: List[Any] = []

        class SetupFaultProcess:
            def __init__(self, process: Any) -> None:
                self.process = process

            @property
            def pid(self) -> int:
                return self.process.pid

            @property
            def returncode(self) -> Any:
                return self.process.returncode

            @returncode.setter
            def returncode(self, value: Any) -> None:
                self.process.returncode = value

            @property
            def stdout(self) -> Any:
                raise OSError("post-popen-stream-setup-injected")

            @property
            def stderr(self) -> Any:
                return self.process.stderr

        def capture_popen(*args: Any, **kwargs: Any) -> Any:
            process = REAL_POPEN(*args, **kwargs)
            owned_pids.append(process.pid)
            underlying_stdout.append(process.stdout)
            return SetupFaultProcess(process)

        try:
            with mock.patch.object(
                run_f5.subprocess, "Popen", side_effect=capture_popen
            ):
                with self.assertRaisesRegex(
                    OSError, "post-popen-stream-setup-injected"
                ):
                    run_f5.ProcessRunner().run(
                        [str(run_f5.PYTHON_PATH), "-c", "import time; time.sleep(30)"],
                        1.0,
                    )
        finally:
            for stream in underlying_stdout:
                if stream is not None:
                    stream.close()
        self.assertEqual(len(owned_pids), 1)
        self.assert_process_absent(owned_pids[0])

    def test_cleanup_signal_failure_is_typed_with_exact_identity(self) -> None:
        owned_pids: List[int] = []
        owned_processes: List[Any] = []
        selector = REAL_SELECTOR_FACTORY()

        def capture_popen(*args: Any, **kwargs: Any) -> Any:
            process = REAL_POPEN(*args, **kwargs)
            owned_pids.append(process.pid)
            owned_processes.append(process)
            return process

        try:
            with mock.patch.object(
                run_f5.selectors, "DefaultSelector", return_value=selector
            ), mock.patch.object(
                selector, "register", side_effect=OSError("register-injected")
            ), mock.patch.object(
                run_f5.subprocess, "Popen", side_effect=capture_popen
            ), mock.patch.object(
                run_f5.ProcessRunner,
                "_signal_identity",
                side_effect=PermissionError("signal-injected"),
            ):
                with self.assertRaises(run_f5.UnreapedProcessError) as captured:
                    run_f5.ProcessRunner().run(
                        [str(run_f5.PYTHON_PATH), "-c", "import time; time.sleep(30)"],
                        0.15,
                    )
            self.assertEqual(captured.exception.pid, owned_pids[0])
            self.assertTrue(captured.exception.start_new_session)
            os.kill(owned_pids[0], 0)
        finally:
            for process in owned_processes:
                try:
                    os.killpg(process.pid, 9)
                except ProcessLookupError:
                    pass
                try:
                    _waited_pid, status_value = os.waitpid(process.pid, 0)
                    process.returncode = os.waitstatus_to_exitcode(status_value)
                except ChildProcessError:
                    if process.returncode is None:
                        process.returncode = -9
        self.assert_process_absent(owned_pids[0])

    def test_emergency_reap_proves_parent_and_descendant_group_absent(self) -> None:
        marker_root = new_test_scratch("emergency-reap-marker-")
        self.addCleanup(force_remove_test_path, marker_root)
        marker = marker_root / "pids"
        child_script = (
            "import os,subprocess,time; "
            "child=subprocess.Popen([%r,'-c','import time; time.sleep(30)']); "
            "open(%r,'w').write(str(os.getpid())+' '+str(child.pid)); "
            "time.sleep(30)" % (str(run_f5.PYTHON_PATH), str(marker))
        )
        process = REAL_POPEN(
            [str(run_f5.PYTHON_PATH), "-c", child_script],
            stdin=run_f5.subprocess.DEVNULL,
            stdout=run_f5.subprocess.DEVNULL,
            stderr=run_f5.subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
        try:
            deadline = time.monotonic() + 1.0
            while not marker.exists() and time.monotonic() < deadline:
                time.sleep(0.005)
            self.assertTrue(marker.exists())
            parent_pid, child_pid = [int(value) for value in marker.read_text().split()]
            run_f5.ProcessRunner.emergency_reap(
                process.pid, True, time.monotonic() + 1.0
            )
            if process.returncode is None:
                process.returncode = -9
            self.assert_process_absent(parent_pid)
            self.assert_process_absent(child_pid)
        finally:
            try:
                os.killpg(process.pid, 9)
            except ProcessLookupError:
                pass
            try:
                _waited_pid, status_value = os.waitpid(process.pid, os.WNOHANG)
                if _waited_pid == process.pid:
                    process.returncode = os.waitstatus_to_exitcode(status_value)
            except ChildProcessError:
                if process.returncode is None:
                    process.returncode = -9

    def test_select_exception_reaps_parent_and_descendant_process_group(self) -> None:
        marker_root = new_test_scratch("pid-marker-")
        self.addCleanup(force_remove_test_path, marker_root)
        marker = marker_root / "pids"

        class RaisingSelector:
            def __init__(self) -> None:
                self.base = REAL_SELECTOR_FACTORY()

            def register(self, *args: Any, **kwargs: Any) -> Any:
                return self.base.register(*args, **kwargs)

            def unregister(self, *args: Any, **kwargs: Any) -> Any:
                return self.base.unregister(*args, **kwargs)

            def get_map(self) -> Any:
                return self.base.get_map()

            def select(self, timeout: float) -> Any:
                events = self.base.select(min(timeout, 0.01))
                if marker.exists():
                    raise OSError("select-injected")
                return events

            def close(self) -> None:
                self.base.close()

        child_script = (
            "import os,subprocess,time; "
            "child=subprocess.Popen([%r,'-c','import time; time.sleep(30)']); "
            "open(%r,'w').write(str(os.getpid())+' '+str(child.pid)); "
            "time.sleep(30)" % (str(run_f5.PYTHON_PATH), str(marker))
        )
        with mock.patch.object(
            run_f5.selectors, "DefaultSelector", side_effect=RaisingSelector
        ):
            with self.assertRaises(OSError):
                run_f5.ProcessRunner().run(
                    [str(run_f5.PYTHON_PATH), "-c", child_script], 2.0
                )
        parent_pid, child_pid = [int(value) for value in marker.read_text().split()]
        self.assert_process_absent(parent_pid)
        self.assert_process_absent(child_pid)

    def test_read_exception_terminates_and_reaps_spawned_process(self) -> None:
        owned_pids: List[int] = []
        read_patch = mock.patch.object(
            run_f5.os, "read", side_effect=OSError("read-injected")
        )

        def capture_popen(*args: Any, **kwargs: Any) -> Any:
            process = REAL_POPEN(*args, **kwargs)
            owned_pids.append(process.pid)
            read_patch.start()
            return process

        try:
            with mock.patch.object(
                run_f5.subprocess, "Popen", side_effect=capture_popen
            ):
                with self.assertRaises(OSError):
                    run_f5.ProcessRunner().run(
                        [
                            str(run_f5.PYTHON_PATH),
                            "-c",
                            "import os,time; os.write(1,b'x'); time.sleep(30)",
                        ],
                        1.0,
                    )
        finally:
            read_patch.stop()
        self.assertEqual(len(owned_pids), 1)
        self.assert_process_absent(owned_pids[0])

    def test_poll_exception_terminates_and_reaps_spawned_process(self) -> None:
        owned_pids: List[int] = []
        poll_patches: List[Any] = []

        def capture_popen(*args: Any, **kwargs: Any) -> Any:
            process = REAL_POPEN(*args, **kwargs)
            owned_pids.append(process.pid)
            patcher = mock.patch.object(
                process, "poll", side_effect=OSError("poll-injected")
            )
            patcher.start()
            poll_patches.append(patcher)
            return process

        try:
            with mock.patch.object(
                run_f5.subprocess, "Popen", side_effect=capture_popen
            ):
                with self.assertRaises(OSError):
                    run_f5.ProcessRunner().run(
                        [str(run_f5.PYTHON_PATH), "-c", "import time; time.sleep(30)"],
                        1.0,
                    )
        finally:
            for patcher in poll_patches:
                patcher.stop()
        self.assertEqual(len(owned_pids), 1)
        self.assert_process_absent(owned_pids[0])

    def test_pipe_close_exception_never_leaves_spawned_process(self) -> None:
        owned_pids: List[int] = []
        underlying_streams: List[Any] = []

        class RaisingCloseStream:
            def __init__(self, stream: Any) -> None:
                self.stream = stream

            def fileno(self) -> int:
                return self.stream.fileno()

            def close(self) -> None:
                raise OSError("close-injected")

        def capture_popen(*args: Any, **kwargs: Any) -> Any:
            process = REAL_POPEN(*args, **kwargs)
            owned_pids.append(process.pid)
            assert process.stdout is not None
            underlying_streams.append(process.stdout)
            process.stdout = RaisingCloseStream(process.stdout)
            return process

        try:
            with mock.patch.object(
                run_f5.subprocess, "Popen", side_effect=capture_popen
            ):
                with self.assertRaises(OSError):
                    run_f5.ProcessRunner().run(
                        [str(run_f5.PYTHON_PATH), "-c", "pass"], 1.0
                    )
        finally:
            for stream in underlying_streams:
                stream.close()
        self.assertEqual(len(owned_pids), 1)
        self.assert_process_absent(owned_pids[0])

    def test_docker_cli_refuses_expired_deadline_without_spawning(self) -> None:
        runner = mock.Mock()
        cli = run_f5.DockerCli(runner, time.monotonic() - 1)
        with self.assertRaises(run_f5.ExperimentError):
            cli.call(["version"])
        runner.run.assert_not_called()

    def test_docker_cli_converts_typed_failure_only_after_emergency_reap(self) -> None:
        runner = mock.Mock()
        runner.run.side_effect = run_f5.UnreapedProcessError(424242, True, "injected")
        cli = run_f5.DockerCli(runner, time.monotonic() + 1.0)
        with mock.patch.object(run_f5.ProcessRunner, "emergency_reap") as emergency:
            with self.assertRaises(run_f5.ProcessOutcomeUnknown):
                cli.call(["version"])
        emergency.assert_called_once()
        self.assertEqual(
            cli.ledger[0]["failure"],
            "process-outcome-unknown-after-proved-reap",
        )

    def test_docker_cli_preserves_typed_identity_when_emergency_reap_fails(self) -> None:
        runner = mock.Mock()
        runner.run.side_effect = run_f5.UnreapedProcessError(424242, True, "injected")
        cli = run_f5.DockerCli(runner, time.monotonic() + 1.0)
        with mock.patch.object(
            run_f5.ProcessRunner,
            "emergency_reap",
            side_effect=run_f5.ExperimentError("emergency-injected"),
        ):
            with self.assertRaises(run_f5.UnreapedProcessError) as captured:
                cli.call(["version"])
        self.assertEqual(captured.exception.pid, 424242)
        self.assertTrue(captured.exception.start_new_session)
        self.assertEqual(cli.ledger, [])

    def test_docker_run_typed_body_failure_skips_resource_cleanup(self) -> None:
        scratch = new_test_scratch("docker-run-body-typed-")
        self.addCleanup(force_remove_test_path, scratch)
        runner = mock.Mock()
        runner.run.side_effect = run_f5.UnreapedProcessError(424242, True, "injected")
        cli = mock.Mock(deadline=time.monotonic() + 1.0, invocations=0)
        with mock.patch.object(
            run_f5.ProcessRunner,
            "emergency_reap",
            side_effect=run_f5.ExperimentError("emergency-injected"),
        ), mock.patch.object(run_f5, "safe_cleanup_one") as cleanup:
            with self.assertRaises(run_f5.UnreapedProcessError):
                run_f5.docker_run(cli, runner, scratch, TEST_SUITE_RUN_ID, 0)
        cleanup.assert_not_called()

    def test_docker_run_typed_cleanup_failure_is_not_genericized(self) -> None:
        scratch = new_test_scratch("docker-run-cleanup-typed-")
        self.addCleanup(force_remove_test_path, scratch)
        runner = mock.Mock()
        runner.run.side_effect = run_f5.ExperimentError("body-injected")
        cli = mock.Mock(deadline=time.monotonic() + 1.0, invocations=0)
        typed = run_f5.UnreapedProcessError(424242, True, "cleanup-injected")
        with mock.patch.object(run_f5, "safe_cleanup_one", side_effect=typed):
            with self.assertRaises(run_f5.UnreapedProcessError) as captured:
                run_f5.docker_run(cli, runner, scratch, TEST_SUITE_RUN_ID, 0)
        self.assertEqual(captured.exception.pid, 424242)

    def test_process_runner_times_out_and_reaps(self) -> None:
        runner = run_f5.ProcessRunner()
        response = runner.run([str(run_f5.PYTHON_PATH), "-c", "import time; time.sleep(2)"], 0.05)
        self.assertTrue(response.timed_out)
        self.assertNotEqual(response.returncode, 0)

    def test_process_group_timeout_kills_pipe_holding_descendant_inside_deadline(self) -> None:
        runner = run_f5.ProcessRunner()
        script = (
            "import subprocess,time; "
            "subprocess.Popen([%r,'-c','import time; time.sleep(5)']); "
            "time.sleep(5)" % str(run_f5.PYTHON_PATH)
        )
        started = time.monotonic()
        response = runner.run([str(run_f5.PYTHON_PATH), "-c", script], 0.15)
        elapsed = time.monotonic() - started
        self.assertTrue(response.timed_out)
        self.assertLess(elapsed, 0.5)

    def test_process_runner_enforces_stream_cap_while_child_is_running(self) -> None:
        runner = run_f5.ProcessRunner()
        script = "import os; chunk=b'x'*16384\nwhile True: os.write(1,chunk)"
        started = time.monotonic()
        response = runner.run([str(run_f5.PYTHON_PATH), "-c", script], 0.5)
        elapsed = time.monotonic() - started
        self.assertTrue(response.output_exceeded)
        self.assertFalse(response.timed_out)
        self.assertEqual(len(response.stdout), run_f5.STREAM_LIMIT)
        self.assertLess(elapsed, 0.7)

    def test_process_runner_accepts_exact_stream_limit(self) -> None:
        runner = run_f5.ProcessRunner()
        script = "import os; os.write(1,b'x'*65536)"
        response = runner.run([str(run_f5.PYTHON_PATH), "-c", script], 1.0)
        self.assertFalse(response.output_exceeded)
        self.assertFalse(response.timed_out)
        self.assertEqual(response.returncode, 0)
        self.assertEqual(len(response.stdout), run_f5.STREAM_LIMIT)

    def test_destroy_timeout_observation_uses_timed_out_process_result(self) -> None:
        fake = mock.Mock()
        fake.run.return_value = run_f5.CommandResult(
            ("python",), -15, b"", b"", True, 200, False
        )
        evidence = run_f5.observe_destroy_timeout(fake, "operation")
        self.assertTrue(evidence["passed"])
        self.assertEqual(evidence["terminal_state"], "unknown")
        self.assertFalse(evidence["resource_treated_absent"])

    def test_supervisor_worker_exception_still_runs_both_cleanup_paths(self) -> None:
        scratch = new_test_scratch("supervisor-")
        self.addCleanup(force_remove_test_path, scratch)
        published: List[Any] = []
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", side_effect=OSError("injected")
        ), mock.patch.object(
            run_f5,
            "supervisor_cleanup",
            return_value=("succeeded", [{"absent": True}], []),
        ) as container_cleanup, mock.patch.object(
            run_f5,
            "bounded_scratch_cleanup",
            return_value=("succeeded", {"absent": True}),
        ) as scratch_cleanup, mock.patch.object(
            run_f5,
            "publish_runtime_files",
            side_effect=lambda observation, result: published.append((observation, result)),
        ):
            self.assertEqual(run_f5.supervisor("sha256:" + "0" * 64, True), 0)
        container_cleanup.assert_called_once()
        scratch_cleanup.assert_called_once()
        self.assertEqual(published[0][0]["worker"]["failure"], "OSError")
        self.assertEqual(published[0][1]["reduction"]["disposition"], "unknown")

    def test_supervisor_unreaped_worker_requires_emergency_reap_before_cleanup(self) -> None:
        scratch = new_test_scratch("supervisor-emergency-success-")
        self.addCleanup(force_remove_test_path, scratch)
        published: List[Any] = []
        events: List[str] = []
        failure = run_f5.UnreapedProcessError(424242, True, "injected")
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", side_effect=failure
        ), mock.patch.object(
            run_f5.ProcessRunner,
            "emergency_reap",
            side_effect=lambda *_args: events.append("emergency-reap"),
        ) as emergency_reap, mock.patch.object(
            run_f5,
            "supervisor_cleanup",
            side_effect=lambda *_args: (
                events.append("container-cleanup")
                or ("succeeded", [{"absent": True}], [])
            ),
        ) as container_cleanup, mock.patch.object(
            run_f5,
            "bounded_scratch_cleanup",
            side_effect=lambda *_args: (
                events.append("scratch-cleanup")
                or ("succeeded", {"absent": True})
            ),
        ) as scratch_cleanup, mock.patch.object(
            run_f5,
            "publish_runtime_files",
            side_effect=lambda observation, result: (
                events.append("publication"), published.append((observation, result))
            ),
        ):
            self.assertEqual(run_f5.supervisor("sha256:" + "0" * 64, True), 0)
        emergency_reap.assert_called_once()
        container_cleanup.assert_called_once()
        scratch_cleanup.assert_called_once()
        self.assertEqual(
            events,
            ["emergency-reap", "container-cleanup", "scratch-cleanup", "publication"],
        )
        self.assertEqual(
            published[0][0]["worker"]["failure"], "UnreapedProcessError"
        )

    def test_supervisor_unproven_emergency_reap_suppresses_all_side_effects(self) -> None:
        scratch = new_test_scratch("supervisor-emergency-failure-")
        self.addCleanup(force_remove_test_path, scratch)
        failure = run_f5.UnreapedProcessError(424242, True, "injected")
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", side_effect=failure
        ), mock.patch.object(
            run_f5.ProcessRunner,
            "emergency_reap",
            side_effect=run_f5.ExperimentError("emergency-reap-injected"),
        ) as emergency_reap, mock.patch.object(
            run_f5, "supervisor_cleanup"
        ) as container_cleanup, mock.patch.object(
            run_f5, "bounded_scratch_cleanup"
        ) as scratch_cleanup, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaises(run_f5.UnreapedProcessError) as captured:
                run_f5.supervisor("sha256:" + "0" * 64, True)
        self.assertEqual(captured.exception.pid, 424242)
        emergency_reap.assert_called_once()
        container_cleanup.assert_not_called()
        scratch_cleanup.assert_not_called()
        publish.assert_not_called()

    def test_worker_entry_publishes_bound_unreaped_absence_key_and_exit(self) -> None:
        scratch = new_test_scratch("worker-recorded-")
        self.addCleanup(force_remove_test_path, scratch)
        typed = run_f5.UnreapedProcessError(424242, True, "injected")
        with mock.patch.object(run_f5, "worker", side_effect=typed):
            self.assertEqual(
                run_f5.worker_entry(scratch, TEST_SUITE_RUN_ID),
                run_f5.WORKER_UNREAPED_RECORDED_EXIT,
            )
        restored = run_f5.read_worker_unreaped_absence_key(
            scratch, TEST_SUITE_RUN_ID
        )
        self.assertEqual(restored.pid, 424242)
        self.assertTrue(restored.start_new_session)

    def test_worker_entry_absence_key_failure_uses_distinct_fail_closed_exit(self) -> None:
        scratch = new_test_scratch("worker-unrecorded-")
        self.addCleanup(force_remove_test_path, scratch)
        typed = run_f5.UnreapedProcessError(424242, True, "injected")
        with mock.patch.object(run_f5, "worker", side_effect=typed), mock.patch.object(
            run_f5,
            "publish_worker_unreaped_absence_key",
            side_effect=OSError("record-injected"),
        ):
            self.assertEqual(
                run_f5.worker_entry(scratch, TEST_SUITE_RUN_ID),
                run_f5.WORKER_UNREAPED_UNRECORDED_EXIT,
            )
        self.assertFalse(run_f5.worker_unreaped_key_path(scratch).exists())

    def test_worker_absence_key_rejects_non_group_identity(self) -> None:
        scratch = new_test_scratch("worker-nongroup-key-")
        self.addCleanup(force_remove_test_path, scratch)
        with self.assertRaisesRegex(run_f5.ExperimentError, "absence key is invalid"):
            run_f5.publish_worker_unreaped_absence_key(
                scratch,
                TEST_SUITE_RUN_ID,
                run_f5.UnreapedProcessError(424242, False, "injected"),
            )
        self.assertFalse(run_f5.worker_unreaped_key_path(scratch).exists())

    def test_worker_absence_key_rejects_non_passive_policy(self) -> None:
        scratch = new_test_scratch("worker-policy-key-")
        self.addCleanup(force_remove_test_path, scratch)
        run_f5.publish_worker_unreaped_absence_key(
            scratch,
            TEST_SUITE_RUN_ID,
            run_f5.UnreapedProcessError(424242, True, "injected"),
        )
        path = run_f5.worker_unreaped_key_path(scratch)
        value = json.loads(path.read_text(encoding="utf-8"))
        value["consumer_policy"] = "destructive-reap"
        path.write_bytes(run_f5.canonical_bytes(value) + b"\n")
        with self.assertRaisesRegex(run_f5.ExperimentError, "binding drift"):
            run_f5.read_worker_unreaped_absence_key(scratch, TEST_SUITE_RUN_ID)

    def test_supervisor_passively_observes_worker_absence_before_cleanup(self) -> None:
        scratch = new_test_scratch("supervisor-worker-record-")
        self.addCleanup(force_remove_test_path, scratch)
        run_f5.publish_worker_unreaped_absence_key(
            scratch,
            TEST_SUITE_RUN_ID,
            run_f5.UnreapedProcessError(424242, True, "injected"),
        )
        worker_result = run_f5.CommandResult(
            ("worker",), run_f5.WORKER_UNREAPED_RECORDED_EXIT, b"", b"", False, 1
        )
        events: List[str] = []
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(
            run_f5.ProcessRunner,
            "_wait_identity_absent",
            side_effect=lambda *_args: events.append("passive-absence") or True,
        ) as passive_wait, mock.patch.object(
            run_f5.ProcessRunner, "_signal_identity"
        ) as signal_identity, mock.patch.object(
            run_f5.ProcessRunner, "emergency_reap"
        ) as emergency_reap, mock.patch.object(
            run_f5,
            "supervisor_cleanup",
            side_effect=lambda *_args: (
                events.append("container-cleanup")
                or ("succeeded", [{"absent": True}], [])
            ),
        ), mock.patch.object(
            run_f5,
            "bounded_scratch_cleanup",
            side_effect=lambda *_args: (
                events.append("scratch-cleanup")
                or ("succeeded", {"absent": True})
            ),
        ), mock.patch.object(
            run_f5,
            "publish_runtime_files",
            side_effect=lambda *_args: events.append("publication"),
        ):
            self.assertEqual(run_f5.supervisor("sha256:" + "0" * 64, True), 0)
        passive_wait.assert_called_once_with(424242, True, mock.ANY)
        signal_identity.assert_not_called()
        emergency_reap.assert_not_called()
        self.assertEqual(
            events,
            ["passive-absence", "container-cleanup", "scratch-cleanup", "publication"],
        )

    def test_supervisor_missing_worker_absence_key_suppresses_all_side_effects(self) -> None:
        scratch = new_test_scratch("supervisor-missing-record-")
        self.addCleanup(force_remove_test_path, scratch)
        worker_result = run_f5.CommandResult(
            ("worker",), run_f5.WORKER_UNREAPED_RECORDED_EXIT, b"", b"", False, 1
        )
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(run_f5, "supervisor_cleanup") as container_cleanup, mock.patch.object(
            run_f5, "bounded_scratch_cleanup"
        ) as scratch_cleanup, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaisesRegex(
                run_f5.ExperimentError, "absence key was not safely consumed"
            ):
                run_f5.supervisor("sha256:" + "0" * 64, True)
        container_cleanup.assert_not_called()
        scratch_cleanup.assert_not_called()
        publish.assert_not_called()

    def test_supervisor_invalid_worker_absence_key_suppresses_all_side_effects(self) -> None:
        scratch = new_test_scratch("supervisor-invalid-record-")
        self.addCleanup(force_remove_test_path, scratch)
        run_f5.worker_unreaped_key_path(scratch).write_bytes(b'{"schema":"wrong"}\n')
        worker_result = run_f5.CommandResult(
            ("worker",), run_f5.WORKER_UNREAPED_RECORDED_EXIT, b"", b"", False, 1
        )
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(run_f5, "supervisor_cleanup") as container_cleanup, mock.patch.object(
            run_f5, "bounded_scratch_cleanup"
        ) as scratch_cleanup, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaisesRegex(
                run_f5.ExperimentError, "absence key was not safely consumed"
            ):
                run_f5.supervisor("sha256:" + "0" * 64, True)
        container_cleanup.assert_not_called()
        scratch_cleanup.assert_not_called()
        publish.assert_not_called()

    def test_supervisor_unrecorded_worker_absence_key_suppresses_all_side_effects(self) -> None:
        scratch = new_test_scratch("supervisor-unrecorded-exit-")
        self.addCleanup(force_remove_test_path, scratch)
        worker_result = run_f5.CommandResult(
            ("worker",), run_f5.WORKER_UNREAPED_UNRECORDED_EXIT, b"", b"", False, 1
        )
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(run_f5, "supervisor_cleanup") as container_cleanup, mock.patch.object(
            run_f5, "bounded_scratch_cleanup"
        ) as scratch_cleanup, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaisesRegex(
                run_f5.ExperimentError, "lost unreaped absence key"
            ):
                run_f5.supervisor("sha256:" + "0" * 64, True)
        container_cleanup.assert_not_called()
        scratch_cleanup.assert_not_called()
        publish.assert_not_called()

    def test_reused_recorded_numeric_key_fails_closed_without_signal(self) -> None:
        key = run_f5.RecordedAbsenceKey(pid=424242, start_new_session=True)
        with mock.patch.object(
            run_f5.ProcessRunner, "_wait_identity_absent", return_value=False
        ) as passive_wait, mock.patch.object(
            run_f5.ProcessRunner, "_signal_identity"
        ) as signal_identity, mock.patch.object(
            run_f5.ProcessRunner, "emergency_reap"
        ) as emergency_reap:
            with self.assertRaisesRegex(
                run_f5.ExperimentError,
                "remained present; cleanup and publication suppressed",
            ):
                run_f5.await_recorded_absence(key, time.monotonic())
        passive_wait.assert_called_once_with(424242, True, mock.ANY)
        signal_identity.assert_not_called()
        emergency_reap.assert_not_called()

    def test_passive_group_probe_uses_only_signal_zero(self) -> None:
        with mock.patch.object(
            run_f5.os, "killpg", side_effect=ProcessLookupError
        ) as probe:
            self.assertFalse(run_f5.ProcessRunner._identity_exists(424242, True))
        probe.assert_called_once_with(424242, 0)

    def test_present_recorded_key_suppresses_all_supervisor_side_effects(self) -> None:
        scratch = new_test_scratch("supervisor-present-key-")
        self.addCleanup(force_remove_test_path, scratch)
        run_f5.publish_worker_unreaped_absence_key(
            scratch,
            TEST_SUITE_RUN_ID,
            run_f5.UnreapedProcessError(424242, True, "injected"),
        )
        worker_result = run_f5.CommandResult(
            ("worker",), run_f5.WORKER_UNREAPED_RECORDED_EXIT, b"", b"", False, 1
        )
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(
            run_f5.ProcessRunner, "_wait_identity_absent", return_value=False
        ), mock.patch.object(
            run_f5.ProcessRunner, "_signal_identity"
        ) as signal_identity, mock.patch.object(
            run_f5, "supervisor_cleanup"
        ) as container_cleanup, mock.patch.object(
            run_f5, "bounded_scratch_cleanup"
        ) as scratch_cleanup, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaisesRegex(
                run_f5.ExperimentError, "remained present"
            ):
                run_f5.supervisor("sha256:" + "0" * 64, True)
        signal_identity.assert_not_called()
        container_cleanup.assert_not_called()
        scratch_cleanup.assert_not_called()
        publish.assert_not_called()

    def test_supervisor_cleanup_rethrows_typed_failure(self) -> None:
        typed = run_f5.UnreapedProcessError(424242, True, "injected")
        with mock.patch.object(run_f5, "safe_cleanup_one", side_effect=typed):
            with self.assertRaises(run_f5.UnreapedProcessError):
                run_f5.supervisor_cleanup(TEST_SUITE_RUN_ID, time.monotonic() + 1.0)

    def test_supervisor_cleanup_rethrows_absence_proven_unknown(self) -> None:
        unknown = run_f5.ProcessOutcomeUnknown("injected")
        with mock.patch.object(run_f5, "safe_cleanup_one", side_effect=unknown):
            with self.assertRaises(run_f5.ProcessOutcomeUnknown):
                run_f5.supervisor_cleanup(TEST_SUITE_RUN_ID, time.monotonic() + 1.0)

    def test_supervisor_container_typed_failure_suppresses_scratch_and_publication(self) -> None:
        scratch = new_test_scratch("supervisor-container-typed-")
        self.addCleanup(force_remove_test_path, scratch)
        worker_result = run_f5.CommandResult(("worker",), 1, b"", b"", False, 1)
        typed = run_f5.UnreapedProcessError(424242, True, "injected")
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(
            run_f5, "supervisor_cleanup", side_effect=typed
        ), mock.patch.object(
            run_f5.ProcessRunner, "emergency_reap"
        ) as emergency, mock.patch.object(
            run_f5, "bounded_scratch_cleanup"
        ) as scratch_cleanup, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaisesRegex(
                run_f5.ExperimentError, "scratch cleanup and publication suppressed"
            ):
                run_f5.supervisor("sha256:" + "0" * 64, True)
        emergency.assert_called_once()
        scratch_cleanup.assert_not_called()
        publish.assert_not_called()

    def test_supervisor_container_absence_proven_unknown_suppresses_scratch_and_publication(self) -> None:
        scratch = new_test_scratch("supervisor-container-outcome-unknown-")
        self.addCleanup(force_remove_test_path, scratch)
        worker_result = run_f5.CommandResult(("worker",), 1, b"", b"", False, 1)
        unknown = run_f5.ProcessOutcomeUnknown("injected")
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(
            run_f5, "supervisor_cleanup", side_effect=unknown
        ), mock.patch.object(
            run_f5.ProcessRunner, "emergency_reap"
        ) as emergency, mock.patch.object(
            run_f5, "bounded_scratch_cleanup"
        ) as scratch_cleanup, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaisesRegex(
                run_f5.ExperimentError, "scratch cleanup and publication suppressed"
            ):
                run_f5.supervisor("sha256:" + "0" * 64, True)
        emergency.assert_not_called()
        scratch_cleanup.assert_not_called()
        publish.assert_not_called()

    def test_supervisor_scratch_typed_failure_suppresses_publication(self) -> None:
        scratch = new_test_scratch("supervisor-scratch-typed-")
        self.addCleanup(force_remove_test_path, scratch)
        worker_result = run_f5.CommandResult(("worker",), 1, b"", b"", False, 1)
        typed = run_f5.UnreapedProcessError(424242, True, "injected")
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(
            run_f5,
            "supervisor_cleanup",
            return_value=("succeeded", [{"absent": True}], []),
        ) as container_cleanup, mock.patch.object(
            run_f5, "bounded_scratch_cleanup", side_effect=typed
        ), mock.patch.object(
            run_f5.ProcessRunner, "emergency_reap"
        ) as emergency, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaisesRegex(
                run_f5.ExperimentError, "publication suppressed"
            ):
                run_f5.supervisor("sha256:" + "0" * 64, True)
        container_cleanup.assert_called_once()
        emergency.assert_called_once()
        publish.assert_not_called()

    def test_supervisor_scratch_absence_proven_unknown_suppresses_publication(self) -> None:
        scratch = new_test_scratch("supervisor-scratch-outcome-unknown-")
        self.addCleanup(force_remove_test_path, scratch)
        worker_result = run_f5.CommandResult(("worker",), 1, b"", b"", False, 1)
        unknown = run_f5.ProcessOutcomeUnknown("injected")
        with mock.patch.object(run_f5, "static_preflight"), mock.patch.object(
            run_f5.secrets, "token_hex", return_value=TEST_SUITE_RUN_ID
        ), mock.patch.object(
            run_f5.tempfile, "mkdtemp", return_value=str(scratch)
        ), mock.patch.object(
            run_f5.ProcessRunner, "run", return_value=worker_result
        ), mock.patch.object(
            run_f5,
            "supervisor_cleanup",
            return_value=("succeeded", [{"absent": True}], []),
        ) as container_cleanup, mock.patch.object(
            run_f5, "bounded_scratch_cleanup", side_effect=unknown
        ), mock.patch.object(
            run_f5.ProcessRunner, "emergency_reap"
        ) as emergency, mock.patch.object(
            run_f5, "publish_runtime_files"
        ) as publish:
            with self.assertRaisesRegex(
                run_f5.ExperimentError, "publication suppressed"
            ):
                run_f5.supervisor("sha256:" + "0" * 64, True)
        container_cleanup.assert_called_once()
        emergency.assert_not_called()
        publish.assert_not_called()

    def test_recovery_rejects_durable_authority_mismatch_before_cli(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            authority = {
                "identity": "resource",
                "subject": "subject",
                "scope": "scope",
                "generation": 2,
                "token_digest": harness.token_digest("current"),
                "phase": "renewed",
            }
            config = {
                "run_id": "a" * 32,
                "run_index": 0,
                "container_name": run_f5.container_name("a" * 32, 0),
                "authority": authority,
                "current_token": "current",
                "stale_token": "stale",
                "credential_sha256": "0" * 64,
            }
            state = dict(config)
            state["authority"] = dict(authority, subject="wrong")
            state["container_id"] = "b" * 64
            config_path = root / "config.json"
            state_path = root / "state.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            state_path.write_text(json.dumps(state), encoding="utf-8")
            with mock.patch.object(run_f5, "DockerCli") as docker_cli:
                with self.assertRaises(run_f5.UnsafeOwnership):
                    run_f5.recover_child(config_path, state_path, root / "evidence.json")
                docker_cli.assert_not_called()


if __name__ == "__main__":
    unittest.main()
