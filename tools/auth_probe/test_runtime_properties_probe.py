"""Offline CT195 checks. All compiler/JVM/process observations are mocked."""
from pathlib import Path
import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location("runtime_properties_probe", Path(__file__).with_name("runtime_properties_probe.py"))
r = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(r)
SUPPORT = importlib.util.spec_from_file_location("offline_support", Path(__file__).with_name("offline_test_support.py"))
support = importlib.util.module_from_spec(SUPPORT)
SUPPORT.loader.exec_module(support)


class PropertiesTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="properties-", dir=support.private_parent(r.ROOT)))
        runs = patch.object(r, "RUNS", self.root)
        runs.start()
        self.addCleanup(runs.stop)
        self.q = self.root / "quarkus.jar"
        self.n = self.root / "narayana.jar"
        self.q.write_bytes(b"q")
        self.n.write_bytes(b"n")
        self.jars = [self.q, self.q, self.n, self.q, self.q, self.q]

    def tearDown(self):
        if not list(self.root.rglob("cleanup-unverified.json")):
            shutil.rmtree(self.root)

    def line(self, mode="cold", value="-1"):
        warm = "true" if mode == "late" else "false"
        expected = r.SOCKET if mode == "late" else r.UUID
        opposed = r.UUID if mode == "late" else r.SOCKET
        return "\t".join([mode, r.FACTORY, self.q.as_uri(), self.q.as_uri(), self.n.as_uri(),
                          expected, expected, r.UUID, r.UUID, value, value,
                          warm, warm, warm, warm, "true", "true", opposed]).encode() + b"\n"

    def test_cold_and_late_native_witnesses(self):
        for mode in ("cold", "late"):
            report = r.parse_ready(self.line(mode), mode, self.q, self.n)
            self.assertEqual(report["component_id"], -1)
            self.assertEqual(report["pre_cached"], mode == "late")
            self.assertTrue(report["delegate_changed"])
            self.assertEqual(report["effective"], r.UUID if mode == "cold" else r.SOCKET)

    def test_bad_protocol_property_cache_and_source_fail(self):
        cold = self.line().decode().rstrip("\n").split("\t")
        changed = []
        for index, value in [(1, "custom.Factory"), (2, self.n.as_uri()), (3, self.q.as_uri() + "?query"),
                             (4, self.q.as_uri()), (5, r.SOCKET), (7, r.SOCKET), (8, r.SOCKET),
                             (9, "+1"), (10, "0"), (11, "true"), (13, "true"), (15, "false"), (16, "false")]:
            parts = list(cold)
            parts[index] = value
            changed.append("\t".join(parts).encode() + b"\n")
        changed += [self.line() * 2, self.line()[:-1], b"x" * 8193]
        for raw in changed:
            with self.subTest(raw=raw[:80]), self.assertRaises((r.p.ProbeFailure, ValueError)):
                r.parse_ready(raw, "cold", self.q, self.n)
        with self.assertRaises(r.p.ProbeFailure):
            r.parse_ready(self.line("late").replace(b"\ttrue\ttrue", b"\tfalse\ttrue", 1), "late", self.q, self.n)

    def test_component_hash_count_and_escape_fail(self):
        kc = self.root / "keycloak"
        kc.mkdir()
        items = []
        for index in range(6):
            name = str(index) + ".jar"
            (kc / name).write_bytes(b"ok")
            items.append(dict(member="keycloak-26.8.1/" + name, size=2, sha256=hashlib.sha256(b"ok").hexdigest()))
        lock = self.root / "lock.json"
        lock.write_text(json.dumps(dict(components=items)))
        with patch.object(r, "LOCK", lock):
            self.assertEqual(len(r.components(kc)), 6)
            (kc / "0.jar").write_bytes(b"no")
            with self.assertRaises(r.p.ProbeFailure):
                r.components(kc)
            (kc / "0.jar").write_bytes(b"ok")
            lock.write_text(json.dumps(dict(components=items[:5])))
            with self.assertRaises(r.p.ProbeFailure):
                r.components(kc)
            items[0]["member"] = "keycloak-26.8.1/../../foreign.jar"
            lock.write_text(json.dumps(dict(components=items)))
            with self.assertRaises(r.p.ProbeFailure):
                r.components(kc)

    def test_old_existing_and_symlink_roots_fail(self):
        for root in (self.root, r.ROOT / "plans/contract_foundation/.checks/ct193-20261029/next"):
            with self.assertRaises(r.p.ProbeFailure):
                r.checked_root(root)
        link = self.root / "outside"
        link.symlink_to(r.ROOT / "tools", target_is_directory=True)
        with self.assertRaises(r.p.ProbeFailure):
            r.checked_root(link / "new")
        self.assertEqual(r.checked_root(self.root / "new"), self.root / "new")

    def test_invalid_mode_cannot_launch(self):
        target = self.root / "invalid"
        with patch.object(r.n, "managed") as managed:
            with self.assertRaises(r.p.ProbeFailure):
                r.run_mode("invalid", self.root, "unused", target, self.jars)
            managed.assert_not_called()
        self.assertFalse(target.exists())

    def test_unexpected_tcp_is_retained_before_rejection(self):
        row = dict(pid=42, pgid=42, fd=7, address="127.0.0.1:12345")
        captured = {}

        def invoke(argv, env, directory, budget, observe):
            (directory / "ready.txt").write_bytes(self.line())
            process = Mock(pid=42)
            process.poll.return_value = None
            captured.update(samples=[], started_monotonic=time.monotonic())
            with patch.object(r.p, "group_members", return_value=[42]), patch.object(r.p, "listeners", return_value=[row]):
                with self.assertRaises(r.p.ProbeFailure):
                    observe(process, captured, time.monotonic() + 15)
            return dict(passed=False, cleanup_verified=True)

        with patch.object(r.n, "managed", side_effect=invoke):
            self.assertFalse(r.run_mode("cold", self.root, "unused", self.root / "tcp", self.jars)["passed"])
        self.assertEqual(captured["samples"][0]["rows"], [row])

    def test_ready_symlink_rejected_before_read(self):
        def invoke(argv, env, directory, budget, observe):
            (directory / "ready.txt").symlink_to(self.q)
            process = Mock(pid=42)
            process.poll.return_value = None
            with patch.object(Path, "read_bytes", side_effect=AssertionError("must not read symlink")):
                with self.assertRaises(r.p.ProbeFailure):
                    observe(process, dict(samples=[]), time.monotonic() + 15)
            return dict(passed=False, cleanup_verified=True)
        with patch.object(r.n, "managed", side_effect=invoke):
            self.assertFalse(r.run_mode("cold", self.root, "unused", self.root / "link", self.jars)["passed"])

    def test_forced_kill_cannot_pass(self):
        with patch.object(r.n, "managed", return_value=dict(passed=True, signals=["SIGTERM", "SIGKILL"], exit=-9)):
            result = r.run_mode("cold", self.root, "unused", self.root / "killed", self.jars)
        self.assertFalse(result["passed"])

    def test_incomplete_ready_obeys_remaining_budget(self):
        def invoke(argv, env, directory, budget, observe):
            (directory / "ready.txt").write_bytes(b"cold\t")
            process = Mock(pid=42)
            process.poll.return_value = None
            with patch.object(r.p, "time_left", side_effect=TimeoutError("observation budget")):
                with self.assertRaises(TimeoutError):
                    observe(process, dict(samples=[]), time.monotonic() + 15)
            return dict(passed=False, cleanup_verified=True)
        with patch.object(r.n, "managed", side_effect=invoke):
            self.assertFalse(r.run_mode("cold", self.root, "unused", self.root / "timeout", self.jars)["passed"])

    def test_cold_failure_and_unknown_cleanup_stop_late(self):
        for cleaned in (True, False):
            work = self.root / ("work-" + str(cleaned))
            def compiled(*args):
                (work / "classes/RuntimePropertiesFixture.class").write_bytes(b"synthetic class")
                return dict(passed=True, cleanup_verified=True)
            with patch.object(sys, "argv", ["probe", "--cache", str(self.root), "--work-root", str(work)]), \
                 patch.object(r.subprocess, "check_output", return_value="Darwin arm64"), \
                 patch.object(r.p, "prepare", return_value=(self.root, self.root)), \
                 patch.object(r.p, "tree_snapshot", return_value={}), \
                 patch.object(r, "components", return_value=self.jars), \
                 patch.object(r.n, "managed", side_effect=compiled), \
                 patch.object(r, "run_mode", return_value=dict(passed=False, cleanup_verified=cleaned)) as mode:
                self.assertEqual(r.main(), 1)
                self.assertEqual(mode.call_count, 1)
                self.assertEqual(mode.call_args.args[0], "cold")
                result = json.loads((work / "result.json").read_text())
                self.assertEqual(result["jdk_unchanged"], True if cleaned else None)


if __name__ == "__main__":
    unittest.main()
