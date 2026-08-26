from __future__ import annotations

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
    def test_review_gates_require_exact_zero_tuple(self):
        smoke.require_pre_smoke_gates("0/0/0", "0/0/0")
        for project, technical in (("0/1/0", "0/0/0"), ("0/0/0", "1/0/0"), ("pass", "0/0/0")):
            with self.subTest(project=project, technical=technical):
                with self.assertRaises(smoke.SmokeError):
                    smoke.require_pre_smoke_gates(project, technical)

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
            "127.0.0.1", 7233, versions, "before\n", "before\n", True
        )
        self.assertEqual(document["controls"]["ui"], False)
        self.assertNotIn("RunOutcome", json.dumps(document, sort_keys=True))
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "observation.json"
            smoke.exclusive_atomic_json(path, document)
            self.assertEqual(json.loads(path.read_text()), document)
            with self.assertRaises(smoke.SmokeError):
                smoke.exclusive_atomic_json(path, document)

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
            "127.0.0.1", 7233, dict(smoke.EXPECTED_VERSIONS), "before\n", "before\n", True
        )

        def verify(candidate):
            payload = (json.dumps(candidate, indent=2, sort_keys=True) + "\n").encode("utf-8")
            verifier.verify_observation(payload)

        verify(document)
        for mutation in (
            lambda value: value["schema_version"] == 1,
            lambda value: value["controls"].update(headless=1),
            lambda value: value["deadline"].update(seconds=True),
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


if __name__ == "__main__":
    unittest.main()
