"""Offline first-use checks: all JVM, process and HTTP activity is mocked."""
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
import zipfile

SPEC = importlib.util.spec_from_file_location("first_use_probe", Path(__file__).with_name("first_use_probe.py"))
u = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(u)
SPEC2 = importlib.util.spec_from_file_location("offline_support", Path(__file__).with_name("offline_test_support.py"))
support = importlib.util.module_from_spec(SPEC2)
SPEC2.loader.exec_module(support)


class FirstUseTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="first-use-", dir=support.private_parent(u.ROOT)))
        runs = patch.object(u, "RUNS", self.root)
        runs.start()
        self.addCleanup(runs.stop)
        self.observer = self.root / "observer.jar"
        self.narayana = self.root / "narayana.jar"
        self.observer.write_bytes(b"observer")
        self.narayana.write_bytes(b"original")

    def tearDown(self):
        if not list(self.root.rglob("cleanup-unverified.json")):
            shutil.rmtree(self.root)

    def record(self, pid=42, value=-123, observer=None):
        # Original Java URL.toExternalForm uses file:/, while Path.as_uri uses file:///.
        uri = lambda p: p.as_uri().replace("file:///", "file:/")
        return ("\t".join(["CT196", str(pid), str(value), "1", "-23", "false", uri(observer or self.observer), uri(self.narayana)])
                + "\nF\tcom.arjuna.ats.arjuna.utils.Utility\tgetpid\t" + uri(self.narayana) + "\n").encode()

    def test_native_record_uri_signed_value_and_caller(self):
        result = u.parse_record(self.record(), 42, self.observer, self.narayana)
        self.assertEqual(result["component_id"], -123)
        self.assertEqual(result["nano_time"], -23)
        self.assertEqual(result["frames"][0]["method"], "getpid")
        self.assertFalse(result["truncated"])

    def test_protocol_rejects_owner_source_and_ambiguous_bounds(self):
        raw = self.record()
        wrong = [raw.replace(b"CT196\t42", b"CT196\t43"), raw.replace(b"\t-123\t", b"\t+123\t"),
                 raw.replace(b"\tfalse\t", b"\ttrue\t"), raw.replace(b"observer.jar", b"foreign.jar"),
                 raw.replace(b"com.arjuna.", b"custom.pkg."), raw.replace(b"getpid\t", b"get\tpid\t"),
                 raw[:-1], raw + raw, b"x" * 16385, raw.replace(b"\n", b"\r\n")]
        for data in wrong:
            with self.subTest(data=data[:60]), self.assertRaises((u.p.ProbeFailure, ValueError)):
                u.parse_record(data, 42, self.observer, self.narayana)
        header, frame, _ = raw.split(b"\n")
        bounded = header.replace(b"\tfalse\t", b"\ttrue\t") + b"\n" + (frame + b"\n") * 32
        self.assertTrue(u.parse_record(bounded, 42, self.observer, self.narayana)["truncated"])
        with self.assertRaises(u.p.ProbeFailure):
            u.parse_record(bounded + frame + b"\n", 42, self.observer, self.narayana)

    def test_unique_record_missing_duplicate_and_symlink(self):
        directory = self.root / "records"
        directory.mkdir()
        with self.assertRaises(u.p.ProbeFailure):
            u.read_record(directory, 42, self.observer, self.narayana)
        target = directory / "first-use.42.tsv"
        target.write_bytes(self.record())
        self.assertEqual(u.read_record(directory, 42, self.observer, self.narayana)["pid"], 42)
        extra = directory / "first-use.43.tsv"
        extra.write_bytes(self.record(pid=43))
        with self.assertRaises(u.p.ProbeFailure):
            u.read_record(directory, 42, self.observer, self.narayana)
        extra.unlink()
        target.unlink()
        target.symlink_to(self.narayana)
        with patch.object(Path, "read_bytes", side_effect=AssertionError("unsafe read")), self.assertRaises(u.p.ProbeFailure):
            u.read_record(directory, 42, self.observer, self.narayana)

    def test_new_root_rejects_old_existing_and_symlink_ancestors(self):
        self.assertEqual(u.checked_root(self.root / "new"), self.root / "new")
        for path in (self.root, u.ROOT / "plans/contract_foundation/.checks/ct195-20261030/next"):
            with self.assertRaises(u.p.ProbeFailure):
                u.checked_root(path)
        link = self.root / "alias"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(u.p.ProbeFailure):
            u.checked_root(link / "new")

    def test_component_accepts_native_file_uri_and_retains_bad_tcp(self):
        captured = {}
        classes = self.root / "classes"
        classes.mkdir()
        jars = [self.observer, self.observer, self.narayana]
        row = dict(pid=42, pgid=42, fd=7, address="127.0.0.1:54321")
        def invoke(argv, env, directory, budget, observe):
            (directory / "ready.txt").write_bytes(b"CT196_READY\t42\t-123\n")
            (directory / "first-use/first-use.42.tsv").write_bytes(self.record(observer=classes))
            process = Mock(pid=42)
            process.poll.return_value = None
            captured.update(samples=[], started_monotonic=time.monotonic())
            with patch.object(u.p, "group_members", return_value=[42]), patch.object(u.p, "listeners", return_value=[row]):
                with self.assertRaises(u.p.ProbeFailure):
                    observe(process, captured, time.monotonic() + 15)
            return dict(passed=False, cleanup_verified=True)
        with patch.object(u.n, "managed", side_effect=invoke):
            self.assertFalse(u.component(self.root, classes, jars, self.root / "component")["passed"])
        self.assertEqual(captured["first_use"]["component_id"], -123)
        self.assertEqual(captured["samples"][0]["rows"], [row])

    def test_component_kill_cannot_pass(self):
        with patch.object(u.n, "managed", return_value=dict(passed=True, signals=["SIGTERM", "SIGKILL"], exit=-9)):
            self.assertFalse(u.component(self.root, self.root, [], self.root / "killed")["passed"])

    def test_component_ready_symlink_and_incomplete_deadline(self):
        for symlink in (True, False):
            def invoke(argv, env, directory, budget, observe):
                if symlink:
                    (directory / "ready.txt").symlink_to(self.observer)
                else:
                    (directory / "ready.txt").write_bytes(b"CT196_READY\t")
                process = Mock(pid=42)
                process.poll.return_value = None
                with patch.object(u.p, "time_left", side_effect=TimeoutError("component budget")):
                    with self.assertRaises(u.p.ProbeFailure if symlink else TimeoutError):
                        observe(process, dict(samples=[]), time.monotonic() + 15)
                return dict(passed=False, cleanup_verified=True)
            with patch.object(u.n, "managed", side_effect=invoke):
                self.assertFalse(u.component(self.root, self.root, [], self.root / ("ready-" + str(symlink)))["passed"])

    def test_original_application_flags_and_unknown_no_read(self):
        with patch.object(u.p, "free_port", return_value=54321), \
             patch.object(u.p, "supervise", return_value=dict(passed=False, cleanup_verified=False)) as supervise, \
             patch.object(u, "read_record", side_effect=AssertionError("unknown cleanup must not read")):
            result = u.application(self.root / "kc", self.root / "jdk", self.root / "server", self.observer, self.narayana)
        self.assertFalse(result["passed"])
        argv, env, directory, port = supervise.call_args.args
        self.assertEqual(port, 54321)
        self.assertIn("--http-host=127.0.0.1", argv)
        self.assertIn("--hostname=http://127.0.0.1:54321", argv)
        self.assertIn("--db=dev-mem", argv)
        self.assertNotIn("--http-management-enabled=true", argv)
        self.assertEqual(env["JAVA"], str(self.root / "jdk/bin/java"))
        self.assertIn("-DCoreEnvironmentBean.processImplementationClassName=" + u.OBSERVER, env["JAVA_OPTS"])
        self.assertNotIn("KC_BOOTSTRAP_ADMIN_PASSWORD", env)
        self.assertEqual(supervise.call_args.kwargs, dict(startup_timeout=120, grace=5))

    def test_application_witness_bound_to_readiness_listener_pid(self):
        def run(argv, env, directory, port, **kwargs):
            (directory / "first-use/first-use.42.tsv").write_bytes(self.record())
            return dict(passed=True, cleanup_verified=True, samples=[dict(phase="readiness", listeners=[dict(pid=42)])])
        with patch.object(u.p, "free_port", return_value=54321), patch.object(u.p, "supervise", side_effect=run):
            result = u.application(self.root, self.root, self.root / "app", self.observer, self.narayana)
        self.assertTrue(result["passed"])
        self.assertEqual(result["first_use"]["pid"], 42)
        def wrong(argv, env, directory, port, **kwargs):
            (directory / "first-use/first-use.43.tsv").write_bytes(self.record(pid=43))
            return dict(passed=True, cleanup_verified=True, samples=[dict(phase="readiness", listeners=[dict(pid=42)])])
        with patch.object(u.p, "free_port", return_value=54321), patch.object(u.p, "supervise", side_effect=wrong):
            result = u.application(self.root, self.root, self.root / "wrong", self.observer, self.narayana)
        self.assertFalse(result["passed"])
        self.assertIn("observation_error", result)

    def fake_package(self):
        kc, classes = self.root / "kc", self.root / "classes"
        (kc / "bin").mkdir(parents=True)
        (kc / "providers").mkdir()
        classes.mkdir()
        (classes / u.MEMBER).parent.mkdir(parents=True)
        (classes / u.MEMBER).write_bytes(b"synthetic class")
        data = b"synthetic launcher"
        (kc / "bin/kc.sh").write_bytes(data)
        lock = self.root / "startup.lock"
        lock.write_text(json.dumps(dict(member="keycloak-26.8.1/bin/kc.sh", size=len(data), sha256=hashlib.sha256(data).hexdigest())))
        return kc, classes, lock

    def test_diagnostic_jar_contains_only_observer(self):
        kc, classes, lock = self.fake_package()
        with patch.object(u, "STARTUP_LOCK", lock):
            jar = u.package_observer(kc, classes)
        with zipfile.ZipFile(jar) as archive:
            self.assertEqual(archive.namelist(), [u.MEMBER])
            self.assertEqual(archive.read(u.MEMBER), b"synthetic class")
        with patch.object(u, "STARTUP_LOCK", lock), self.assertRaises(u.p.ProbeFailure):
            u.package_observer(kc, classes)

    def test_launcher_drift_stops_packaging(self):
        kc, classes, lock = self.fake_package()
        (kc / "bin/kc.sh").write_bytes(b"different launcher")
        with patch.object(u, "STARTUP_LOCK", lock), self.assertRaises(u.p.ProbeFailure):
            u.package_observer(kc, classes)
        self.assertFalse((kc / "providers/ct196-first-use.jar").exists())

    def test_failed_component_or_unknown_cleanup_cannot_launch(self):
        for cleaned in (True, False):
            work = self.root / ("work-" + str(cleaned))
            def compiled(*args):
                for name in [u.MEMBER, "FirstUseFixture.class"]:
                    target = work / "classes" / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(b"synthetic class")
                return dict(passed=True, cleanup_verified=True)
            with patch.object(sys, "argv", ["probe", "--cache", str(self.root), "--work-root", str(work)]), \
                 patch.object(u.subprocess, "check_output", return_value="Darwin arm64"), \
                 patch.object(u.p, "prepare", return_value=(self.root, self.root)), \
                 patch.object(u.p, "tree_snapshot", return_value={}) as snapshot, \
                 patch.object(u.r, "components", return_value=[]), \
                 patch.object(u.n, "managed", side_effect=compiled), \
                 patch.object(u, "component", return_value=dict(passed=False, cleanup_verified=cleaned)), \
                 patch.object(u, "package_observer") as package, patch.object(u, "application") as application:
                self.assertEqual(u.main(), 1)
                package.assert_not_called()
                application.assert_not_called()
                self.assertEqual(snapshot.call_count, 2 if cleaned else 1)
                self.assertEqual(json.loads((work / "result.json").read_text())["jdk_unchanged"], True if cleaned else None)

    def test_compile_failure_cannot_enter_component(self):
        work = self.root / "compile-failed"
        with patch.object(sys, "argv", ["probe", "--cache", str(self.root), "--work-root", str(work)]), \
             patch.object(u.subprocess, "check_output", return_value="Darwin arm64"), \
             patch.object(u.p, "prepare", return_value=(self.root, self.root)), \
             patch.object(u.p, "tree_snapshot", return_value={}), patch.object(u.r, "components", return_value=[]), \
             patch.object(u.n, "managed", return_value=dict(passed=False, cleanup_verified=True)), \
             patch.object(u, "component") as component, patch.object(u, "application") as application:
            self.assertEqual(u.main(), 1)
            component.assert_not_called()
            application.assert_not_called()


if __name__ == "__main__":
    unittest.main()
