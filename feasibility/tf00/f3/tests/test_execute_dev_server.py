from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import execute_dev_server as smoke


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


if __name__ == "__main__":
    unittest.main()
