"""Offline native-configuration checks; no JVM, HTTP or process execution."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SPEC = importlib.util.spec_from_file_location("native_uuid_probe", Path(__file__).with_name("native_uuid_probe.py"))
u = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(u)
SUPPORT = importlib.util.spec_from_file_location("offline_support", Path(__file__).with_name("offline_test_support.py"))
support = importlib.util.module_from_spec(SUPPORT)
SUPPORT.loader.exec_module(support)


class NativeConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="native-config-", dir=support.private_parent(u.ROOT)))
        run = patch.object(u, "RUNS", self.root)
        run.start()
        self.addCleanup(run.stop)

    def tearDown(self):
        if not list(self.root.rglob("cleanup-unverified.json")):
            shutil.rmtree(self.root)

    def stock(self, diagnostic=False):
        jar = io.BytesIO()
        with zipfile.ZipFile(jar, "w") as archive:
            archive.writestr("org/veronica/diagnostics/FirstUseProcess.class" if diagnostic else "vendor/Native.class", b"synthetic class")
        source = self.root / "keycloak-26.8.1.zip"
        with zipfile.ZipFile(source, "x") as archive:
            archive.writestr("keycloak-26.8.1/bin/kc.sh", b"synthetic launcher")
            archive.writestr("keycloak-26.8.1/providers/README.md", b"original providers instructions")
            archive.writestr("keycloak-26.8.1/lib/native.jar", jar.getvalue())
        with zipfile.ZipFile(source) as archive:
            archive.extractall(self.root)
        return self.root / "keycloak-26.8.1", source

    def test_stock_contents_and_members_match_without_extra_jar(self):
        kc, source = self.stock()
        result = u.verify_stock(kc, source)
        self.assertEqual(result["original_files"], 3)
        self.assertEqual(result["original_directories"], 3)
        self.assertEqual(set(result["providers"]), {"README.md"})
        self.assertTrue(result["diagnostic_classes_absent"])
        (kc / "providers/extra.jar").write_bytes(b"extra")
        with self.assertRaises(u.p.ProbeFailure):
            u.verify_stock(kc, source)

    def test_changed_content_missing_file_and_extra_directory_rejected(self):
        kc, source = self.stock()
        script = kc / "bin/kc.sh"
        original = script.read_bytes()
        script.write_bytes(b"other launcher")
        with self.assertRaises(u.p.ProbeFailure):
            u.verify_stock(kc, source)
        script.unlink()
        with self.assertRaises(u.p.ProbeFailure):
            u.verify_stock(kc, source)
        script.write_bytes(original)
        (kc / "unexpected").mkdir()
        with self.assertRaises(u.p.ProbeFailure):
            u.verify_stock(kc, source)

    def test_diagnostic_class_rejected_even_in_matching_distribution(self):
        kc, source = self.stock(diagnostic=True)
        with self.assertRaises(u.p.ProbeFailure):
            u.verify_stock(kc, source)

    def test_root_and_providers_symlink_rejected_before_snapshot(self):
        kc, source = self.stock()
        alias = self.root / "alias"
        alias.symlink_to(kc, target_is_directory=True)
        with patch.object(u.p, "tree_snapshot", side_effect=AssertionError("unsafe read")), self.assertRaises(u.p.ProbeFailure):
            u.verify_stock(alias, source)
        shutil.rmtree(kc / "providers")
        (kc / "providers").symlink_to(kc / "lib", target_is_directory=True)
        with patch.object(u.p, "tree_snapshot", side_effect=AssertionError("unsafe read")), self.assertRaises(u.p.ProbeFailure):
            u.providers_snapshot(kc)

    def test_root_must_be_new_direct_owned_child(self):
        self.assertEqual(u.checked_root(self.root / "native"), self.root / "native")
        for root in [self.root, u.ROOT / "plans/contract_foundation/.checks/ct196-20261030/next"]:
            with self.assertRaises(u.p.ProbeFailure):
                u.checked_root(root)
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(u.p.ProbeFailure):
            u.checked_root(alias / "native")

    def test_shared_launch_keeps_both_existing_environment_shapes(self):
        args, env = u.p.native_launch(self.root / "kc", self.root / "jdk", self.root / "work", 54321, ["-Xmx512m"])
        self.assertEqual(args, ["/bin/sh", str(self.root / "kc/bin/kc.sh"), "start-dev", "--http-host=127.0.0.1",
                               "--http-port=54321", "--hostname=http://127.0.0.1:54321", "--hostname-strict=true",
                               "--cache=local", "--db=dev-mem", "--health-enabled=false", "--metrics-enabled=false",
                               "--http-management-host=127.0.0.1"])
        self.assertEqual(list(env), ["PATH", "LC_ALL", "LANG", "JAVA", "JAVA_HOME", "JAVA_OPTS", "TMPDIR"])
        self.assertEqual(env["JAVA"], str(self.root / "jdk/bin/java"))
        _, default = u.p.native_launch(self.root, self.root, self.root, 54321, ["-Xms64m"], explicit_java=False)
        self.assertNotIn("JAVA", default)
        self.assertEqual(list(default), ["PATH", "LC_ALL", "LANG", "JAVA_HOME", "JAVA_OPTS", "TMPDIR"])
        self.assertFalse((self.root / "work").exists())

    def test_launch_rejects_shell_interpolation_and_invalid_port_without_writes(self):
        for port, flags in [(True, []), (0, []), (65536, []), (54321, ["-Dpath=has space"]), (54321, ["-Dpath=has'quote"])]:
            with self.assertRaises(u.p.ProbeFailure):
                u.p.native_launch(self.root, self.root, self.root / "new", port, flags)
        self.assertFalse((self.root / "new").exists())

    def invoke(self, name, *, passed=True, cleaned=True, changed=False):
        work = self.root / name
        expected = {"README.md": [0o600, "original"]}
        application = dict(passed=passed, cleanup_verified=cleaned)
        with patch.object(sys, "argv", ["probe", "--cache", str(self.root), "--work-root", str(work)]), \
             patch.object(u.subprocess, "check_output", return_value="Darwin arm64"), \
             patch.object(u.p, "prepare", return_value=(self.root, self.root)), \
             patch.object(u, "verify_stock", return_value=dict(providers=expected)), \
             patch.object(u, "check_original_script"), patch.object(u.r, "components", return_value=[]), \
             patch.object(u.p, "tree_snapshot", return_value={}) as snapshot, \
             patch.object(u, "providers_snapshot", return_value={} if changed else expected) as providers, \
             patch.object(u, "no_diagnostic_classes") as absence, \
             patch.object(u.p, "free_port", return_value=54321), \
             patch.object(u.p, "supervise", return_value=application) as supervise:
            code = u.main()
        return code, json.loads((work / "result.json").read_text()), supervise, snapshot, providers, absence

    def test_native_options_only_builtin_uuid_and_single_original_launch(self):
        code, result, supervise, _, _, _ = self.invoke("normal")
        self.assertEqual(code, 0)
        self.assertTrue(result["passed"])
        self.assertEqual(supervise.call_count, 1)
        args, env, _, _ = supervise.call_args.args
        options = env["JAVA_OPTS"].split()
        self.assertEqual([x for x in options if x.startswith("-DCoreEnvironmentBean.")], ["-D" + u.n.PROPERTY + "=" + u.r.UUID])
        self.assertFalse(any("diagnostic" in x or "agentlib" in x or "javaagent" in x or x == "-cp" for x in options))
        self.assertEqual(set(env), {"PATH", "LC_ALL", "LANG", "JAVA", "JAVA_HOME", "JAVA_OPTS", "TMPDIR"})
        self.assertIn("start-dev", args)
        self.assertEqual(supervise.call_args.kwargs, dict(startup_timeout=120, grace=5))

    def test_unknown_cleanup_skips_post_reads_and_cannot_pass(self):
        code, result, supervise, snapshot, providers, absence = self.invoke("unknown", passed=False, cleaned=False)
        self.assertEqual(code, 1)
        self.assertIsNone(result["boundary_unchanged"])
        self.assertIsNone(result["jdk_unchanged"])
        self.assertEqual(snapshot.call_count, 1)
        providers.assert_not_called()
        absence.assert_not_called()
        self.assertEqual(supervise.call_count, 1)

    def test_failed_launch_or_changed_boundary_never_retries(self):
        for name, passed, changed in [("failed", False, False), ("changed", True, True)]:
            code, result, supervise, _, _, _ = self.invoke(name, passed=passed, changed=changed)
            self.assertEqual(code, 1)
            self.assertFalse(result["passed"])
            self.assertEqual(supervise.call_count, 1)
            if changed:
                self.assertIn("providers changed", result["error"])

    def test_stock_failure_prevents_native_launch(self):
        kc, _ = self.stock()
        (kc / "foreign.class").write_bytes(b"foreign")
        work = self.root / "bad-stock"
        with patch.object(sys, "argv", ["probe", "--cache", str(self.root), "--work-root", str(work)]), \
             patch.object(u.subprocess, "check_output", return_value="Darwin arm64"), \
             patch.object(u.p, "prepare", return_value=(kc, self.root)), patch.object(u.p, "supervise") as supervise:
            with self.assertRaises(u.p.ProbeFailure):
                u.main()
            supervise.assert_not_called()

    def test_original_script_lock_detects_drift(self):
        kc, _ = self.stock()
        data = (kc / "bin/kc.sh").read_bytes()
        lock = self.root / "startup.lock"
        lock.write_text(json.dumps(dict(member="keycloak-26.8.1/bin/kc.sh", size=len(data), sha256=hashlib.sha256(data).hexdigest())))
        with patch.object(u, "STARTUP_LOCK", lock):
            u.check_original_script(kc)
            (kc / "bin/kc.sh").write_bytes(b"other")
            with self.assertRaises(u.p.ProbeFailure):
                u.check_original_script(kc)


if __name__ == "__main__":
    unittest.main()
