"""Offline protocol/ownership cases. No Java, compiler or socket is started."""
from pathlib import Path
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location("narayana_probe", Path(__file__).with_name("narayana_probe.py"))
n = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(n)
SUPPORT = importlib.util.spec_from_file_location("offline_test_support", Path(__file__).with_name("offline_test_support.py"))
support = importlib.util.module_from_spec(SUPPORT)
SUPPORT.loader.exec_module(support)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        parent = support.private_parent(n.ROOT)
        self.root = Path(tempfile.mkdtemp(prefix="narayana-", dir=parent))
        runs = patch.object(n, "RUNS", self.root)
        runs.start()
        self.addCleanup(runs.stop)
        self.jar = self.root / "component.jar"
        self.jar.write_bytes(b"fixture")

    def tearDown(self):
        if not list(self.root.rglob("cleanup-unverified.json")):
            shutil.rmtree(self.root)

    def line(self, mode="default", value="32123", implementation=None, origin=None):
        implementation = implementation or n.PREFIX + ("SocketProcessId" if mode == "default" else "UuidProcessId")
        return "\t".join([mode, implementation, value, value, "0", "1", origin or self.jar.as_uri()]).encode() + b"\n"

    def test_native_values_and_signed_uuid_are_preserved(self):
        self.assertEqual(n.parse_ready(self.line(), "default", self.jar)["component_id"], 32123)
        self.assertEqual(n.parse_ready(self.line("uuid", "-1"), "uuid", self.jar)["component_id"], -1)

    def test_ambiguous_wrong_provider_or_origin_fails(self):
        for raw in (self.line() * 2, self.line()[:-1], self.line(value="+32123"), self.line(value="0"),
                    self.line(implementation=n.PREFIX + "UuidProcessId"), self.line(origin=(self.root / "foreign.jar").as_uri()),
                    self.line().replace(b"32123\t32123", b"32123\t32124"), b"x" * 4097):
            with self.subTest(raw=raw[:80]), self.assertRaises((n.p.ProbeFailure, ValueError)):
                n.parse_ready(raw, "default", self.jar)

    def test_owned_socket_must_equal_the_component_id(self):
        report = {"component_id": 32123}
        row = dict(pid=42, pgid=42, fd=9, address="127.0.0.1:32123")
        n.validate_rows("default", report, [row], [42], 42)
        n.validate_rows("uuid", {"component_id": -1}, [], [42], 42)
        bad = [[row, row], [dict(row, pid=99)], [dict(row, pgid=99)],
               [dict(row, address="127.0.0.1:32124")], []]
        for rows in bad:
            with self.subTest(rows=rows), self.assertRaises(n.p.ProbeFailure):
                n.validate_rows("default", report, rows, [42], 42)
        with self.assertRaises(n.p.ProbeFailure):n.validate_rows("uuid", report, [row], [42], 42)

    def test_exact_component_hash_and_path(self):
        kc = self.root / "keycloak-26.8.1"
        kc.mkdir()
        for name in ("one.jar", "two.jar"):(kc / name).write_bytes(b"ok")
        lock = self.root / "lock.json"
        items = [dict(member="keycloak-26.8.1/" + name, size=2, sha256=hashlib.sha256(b"ok").hexdigest())
                 for name in ("one.jar", "two.jar")]
        lock.write_text(json.dumps(dict(components=items)))
        with patch.object(n, "LOCK", lock):
            self.assertEqual(len(n.component_paths(kc)), 2)
            (kc / "two.jar").write_bytes(b"no")
            with self.assertRaises(n.p.ProbeFailure):n.component_paths(kc)
            items[0]["member"] = "keycloak-26.8.1/../../outside.jar"
            lock.write_text(json.dumps(dict(components=items)))
            with self.assertRaises(n.p.ProbeFailure):n.component_paths(kc)

    def test_old_root_symlink_and_existing_root_rejected(self):
        for root in (n.ROOT / "plans/contract_foundation/.checks/ct192-20261029/new-fixture", self.root):
            with self.assertRaises(n.p.ProbeFailure):n.checked_root(root)
        other = self.root / "outside"
        other.symlink_to(n.ROOT / "tools", target_is_directory=True)
        with self.assertRaises(n.p.ProbeFailure):n.checked_root(other / "new-fixture")
        target = self.root / "new-fixture"
        self.assertEqual(n.checked_root(target), target.resolve())
        self.assertFalse(target.exists())

    def test_invalid_mode_does_not_write_or_launch(self):
        target = self.root / "invalid"
        with patch.object(n.subprocess, "Popen") as launch:
            with self.assertRaises(n.p.ProbeFailure):n.run_mode("other", self.root, "unused", target, self.jar)
            launch.assert_not_called()
        self.assertFalse(target.exists())

    def test_timeout_stops_only_the_owned_process(self):
        process = Mock(pid=42, returncode=-15)
        def expired(*args):raise TimeoutError("fixture timeout")
        with patch.object(n.subprocess, "Popen", return_value=process), patch.object(n.p, "stop_group", return_value=["SIGTERM"]) as stop:
            result = n.managed(["fixture"], {}, self.root, 15, expired)
            stop.assert_called_once_with(process)
        self.assertFalse(result["passed"])
        self.assertTrue(result["cleanup_verified"])
        self.assertIn("TimeoutError", result["error"])

    def test_cleanup_unknown_preserves_marker_and_failure(self):
        process = Mock(pid=42)
        process.poll.return_value = None
        with patch.object(n.subprocess, "Popen", return_value=process), patch.object(n.p, "stop_group", side_effect=PermissionError):
            result = n.managed(["fixture"], {}, self.root, 15, lambda *args: None)
        self.assertFalse(result["passed"])
        self.assertFalse(result["cleanup_verified"])
        self.assertIsNone(result["group_empty"])
        self.assertTrue((self.root / "cleanup-unverified.json").exists())
        # The process was mocked; removing this synthetic marker cannot orphan a producer.
        (self.root / "cleanup-unverified.json").unlink()

    def test_failed_default_never_starts_uuid(self):
        work = self.root / "work"
        def compile_ok(*args):
            (work / "classes/ProcessIdFixture.class").write_bytes(b"synthetic class")
            return dict(passed=True, cleanup_verified=True)
        with patch.object(sys, "argv", ["probe", "--cache", str(self.root), "--work-root", str(work)]), \
             patch.object(n.subprocess, "check_output", return_value="Darwin arm64"), \
             patch.object(n.p, "prepare", return_value=(self.root, self.root)), \
             patch.object(n.p, "tree_snapshot", return_value={}), \
             patch.object(n, "component_paths", return_value=[self.jar, self.jar]), \
             patch.object(n, "managed", side_effect=compile_ok), \
             patch.object(n, "run_mode", return_value=dict(passed=False, cleanup_verified=True)) as mode:
            self.assertEqual(n.main(), 1)
            self.assertEqual(mode.call_count, 1)
            self.assertEqual(mode.call_args.args[0], "default")

    def test_post_stop_port_observation_failure_cannot_leave_passed_result(self):
        outcome = dict(passed=True, cleanup_verified=True, signals=["SIGTERM"], exit=143,
                       component={"component_id": 32123})
        with patch.object(n, "managed", return_value=outcome), patch.object(n.p, "port_owners", side_effect=OSError):
            result = n.run_mode("default", self.root, "unused", self.root / "port-failure", self.jar)
        self.assertFalse(result["passed"])
        self.assertIsNone(result["port_released"])
        self.assertIn("port cleanup unknown", result["error"])
        self.assertFalse(json.loads((self.root / "port-failure/result.json").read_text())["passed"])

    def test_ready_symlink_is_rejected_before_read(self):
        def invoke_observer(argv, env, directory, budget, observe):
            (directory / "ready.txt").symlink_to(self.jar)
            process = Mock(pid=42)
            process.poll.return_value = None
            with self.assertRaises(n.p.ProbeFailure):
                observe(process, dict(started_monotonic=0, samples=[]), n.time.monotonic() + 15)
            return dict(passed=False)
        with patch.object(n, "managed", side_effect=invoke_observer), patch.object(Path, "read_bytes") as read:
            self.assertFalse(n.run_mode("default", self.root, "unused", self.root / "link", self.jar)["passed"])
            read.assert_not_called()


if __name__ == "__main__":
    unittest.main(failfast=True)
