"""OS-controller and fixed-discovery cases; not real Keycloak or auth tests."""
from pathlib import Path
import importlib.util
import hashlib
import json
import os
import socket
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch, Mock

SPEC = importlib.util.spec_from_file_location("provider_lifecycle", Path(__file__).with_name("provider_lifecycle.py"))
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)
CHECKS = p.ROOT / "plans/contract_foundation/.checks/ct189-20261029"

SERVER = r'''
import http.server, json, signal, sys
port=int(sys.argv[1]); mode=sys.argv[2]
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/realms/master/.well-known/openid-configuration': raise SystemExit(8)
        issuer='http://127.0.0.1:'+str(port)+'/realms/master'
        data=json.dumps(dict(issuer=issuer, token_endpoint=issuer+'/protocol/openid-connect/token')).encode()
        if mode=='wrong':data=json.dumps(dict(issuer='https://unrelated.invalid',token_endpoint='https://unrelated.invalid/token')).encode()
        if mode=='large':data=b'x'*65537
        if mode=='duplicate':data=('{"issuer":"wrong","issuer":"'+issuer+'","token_endpoint":"'+issuer+'/protocol/openid-connect/token"}').encode()
        if mode=='nonfinite':data=data[:-1]+b',"extension":NaN}'
        self.send_response(302 if mode=='redirect' else 200)
        if mode=='redirect':self.send_header('Location','http://127.0.0.1:1/must-not-follow')
        self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def log_message(self,*args): pass
if mode=='ignore':signal.signal(signal.SIGTERM,signal.SIG_IGN)
if mode=='bad-stop':signal.signal(signal.SIGTERM,lambda *args:sys.exit(7))
http.server.HTTPServer(('127.0.0.1',port),H).serve_forever()
'''


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="unit-", dir=CHECKS))
        self.env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C"}

    def tearDown(self):
        if not (self.root / "cleanup-unverified.json").exists():
            shutil.rmtree(self.root)

    def serve(self, mode="ok", **options):
        port = p.free_port()
        argv = [sys.executable, "-I", "-S", "-B", "-c", SERVER, str(port), mode]
        result = p.supervise(argv, self.env, self.root, port, startup_timeout=10, grace=.3, **options)
        self.assertTrue(result["group_empty"])
        self.assertTrue(result["port_released"])
        self.assertFalse(p.group_members(result["leader"]))
        return result

    def test_real_os_readiness_then_stop(self):
        result = self.serve()
        self.assertTrue(result["passed"])
        self.assertEqual(result["signals"], ["SIGTERM"])
        self.assertTrue(result["discovery"]["token_endpoint_verified"])

    def test_redirect_not_followed(self):
        result = self.serve("redirect")
        self.assertFalse(result["passed"])
        self.assertIn("status/body", result["error"])

    def test_wrong_issuer(self):
        result = self.serve("wrong")
        self.assertFalse(result["passed"])
        self.assertIn("preselected", result["error"])

    def test_oversized_discovery(self):
        result = self.serve("large")
        self.assertFalse(result["passed"])

    def test_ambiguous_duplicate_fields(self):
        result = self.serve("duplicate")
        self.assertFalse(result["passed"])
        self.assertIn("duplicate", result["error"])

    def test_nonfinite_json_is_failure(self):
        result = self.serve("nonfinite")
        self.assertFalse(result["passed"])
        self.assertIn("non-finite", result["error"])

    def test_bad_shutdown_status_is_failure(self):
        result = self.serve("bad-stop")
        self.assertTrue(result["ready"])
        self.assertFalse(result["passed"])
        self.assertEqual(result["exit"], 7)

    def test_ready_but_term_resistant_is_failure(self):
        result = self.serve("ignore")
        self.assertTrue(result["ready"])
        self.assertFalse(result["passed"])
        self.assertIn("SIGKILL", result["signals"])

    def test_parent_exit_child_live(self):
        port = p.free_port()
        result = p.supervise(["/bin/sh", "-c", 'sleep 60 & printf "%s\\n" "$!"; exit 0'],
                             self.env, self.root, port, startup_timeout=1, grace=.3)
        self.assertFalse(result["passed"])
        self.assertTrue(result["group_empty"])
        child = int((self.root / "server.log").read_text().strip())
        actual = subprocess.run(["/bin/ps", "-p", str(child), "-o", "pid="], capture_output=True, timeout=2)
        self.assertEqual(actual.returncode, 1)
        self.assertEqual(actual.stdout.strip(), b"")

    def test_startup_timeout(self):
        result = p.supervise(["/bin/sleep", "60"], self.env, self.root, p.free_port(),
                             startup_timeout=.3, grace=.3)
        self.assertFalse(result["passed"])
        self.assertIn("deadline", result["error"])
        self.assertTrue(result["group_empty"])

    def test_log_hard_bound(self):
        result = p.supervise(["/usr/bin/yes"], self.env, self.root, p.free_port(),
                             startup_timeout=2, grace=.3)
        self.assertFalse(result["passed"])
        self.assertLessEqual((self.root / "server.log").stat().st_size, 8 * 1024**2)
        self.assertTrue(result["group_empty"])

    def test_nonzero_start(self):
        result = p.supervise(["/bin/sh", "-c", "exit 7"], self.env, self.root, p.free_port(),
                             startup_timeout=1, grace=.3)
        self.assertFalse(result["passed"])
        self.assertEqual(result["exit"], 7)

    def test_occupied_port_never_launches_or_contacts(self):
        with socket.socket() as foreign:
            foreign.bind(("127.0.0.1", 0));foreign.listen()
            port = foreign.getsockname()[1]
            with patch.object(p.subprocess, "Popen") as launch, patch.object(p, "discovery") as get:
                with self.assertRaises(p.ProbeFailure):
                    p.supervise(["unused"], self.env, self.root, port)
                launch.assert_not_called();get.assert_not_called()
            foreign.settimeout(.1)
            with self.assertRaises(TimeoutError):foreign.accept()

    def test_extra_listener_stops_before_http(self):
        with patch.object(p, "listeners", return_value=["0.0.0.0:12345"]), patch.object(p, "discovery") as get:
            result = p.supervise(["/bin/sleep", "60"], self.env, self.root, p.free_port(), startup_timeout=1, grace=.3)
            self.assertFalse(result["passed"])
            get.assert_not_called()
            self.assertTrue(result["group_empty"])
            self.assertEqual(result["samples"][-1]["listeners"], ["0.0.0.0:12345"])

    def test_shared_port_owner_rejected(self):
        with patch.object(p, "port_owners", return_value=[(11,"127.0.0.1:12345"),(99,"127.0.0.1:12345")]):
            with self.assertRaises(p.ProbeFailure):p.verify_port_owner(12345,[11])

    def test_expired_observation_never_sends_get(self):
        port = p.free_port()
        def late(*args, **kwargs):
            time.sleep(.08)
            return [f"127.0.0.1:{port}"]
        with patch.object(p, "listeners", side_effect=late), patch.object(p, "verify_port_owner"), patch.object(p, "discovery") as get:
            result = p.supervise(["/bin/sleep", "60"], self.env, self.root, port,
                                 startup_timeout=.03, grace=.3)
            get.assert_not_called()
            self.assertFalse(result["passed"])
            self.assertTrue(result["group_empty"])

    def test_observer_timeout_uses_remaining_budget(self):
        response = subprocess.CompletedProcess([], 0, stdout="123 456\n", stderr="")
        with patch.object(p.time, "monotonic", return_value=100), patch.object(p.subprocess, "run", return_value=response) as run:
            self.assertEqual(p.group_members(456, deadline=100.25), [123])
            self.assertLessEqual(run.call_args.kwargs["timeout"], .25)
        with patch.object(p.time, "monotonic", return_value=101), patch.object(p.subprocess, "run") as run:
            with self.assertRaises(p.ProbeFailure):p.group_members(456, deadline=100)
            run.assert_not_called()

    def test_cli_rejects_other_slice_and_symlink_without_writes(self):
        previous = p.ROOT / "plans/contract_foundation/.checks/ct188-recovery-20261029"
        child = previous / "must-not-create-ct189-instance"
        with self.assertRaises(p.ProbeFailure):p.checked_work_root(child)
        self.assertFalse(child.exists())
        link = self.root / "escape"
        link.symlink_to(previous, target_is_directory=True)
        with self.assertRaises(p.ProbeFailure):p.checked_work_root(link / "must-not-create-ct189-instance")
        allowed = self.root / "new-instance"
        self.assertEqual(p.checked_work_root(allowed), allowed.resolve())
        self.assertFalse(allowed.exists())

    def test_self_exit_is_not_controlled_shutdown(self):
        port = p.free_port()
        process = Mock(pid=123, returncode=0)
        process.poll.return_value = None
        with patch.object(p.subprocess, "Popen", return_value=process), patch.object(p, "group_members", return_value=[123]), patch.object(p, "listeners", return_value=[f"127.0.0.1:{port}"]), patch.object(p, "verify_port_owner"), patch.object(p, "discovery", return_value={"issuer": "fixture"}), patch.object(p, "stop_group", return_value=[]):
            result = p.supervise(["fixture"], self.env, self.root, port)
        self.assertTrue(result["ready"])
        self.assertFalse(result["passed"])
        self.assertIn("TERM not issued", result["error"])

    def test_missing_group_does_not_record_delivered_term(self):
        process = Mock(pid=123, returncode=0)
        with patch.object(p, "group_members", side_effect=[[123], [], []]), patch.object(p.os, "killpg", side_effect=ProcessLookupError):
            self.assertEqual(p.stop_group(process), [])

    def test_unverified_cleanup_is_failure_and_preserves_instance(self):
        port = p.free_port()
        process = Mock(pid=123, returncode=None)
        process.poll.return_value = None
        with patch.object(p.subprocess, "Popen", return_value=process), patch.object(p, "group_members", return_value=[123]), patch.object(p, "listeners", return_value=["0.0.0.0:12345"]), patch.object(p, "stop_group", side_effect=PermissionError):
            result = p.supervise(["fixture"], self.env, self.root, port)
        self.assertFalse(result["passed"])
        self.assertIsNone(result["group_empty"])
        self.assertIsNone(result["port_released"])
        self.assertFalse(result["cleanup_verified"])
        self.assertGreaterEqual(result["elapsed"], 0)
        marker = self.root / "cleanup-unverified.json"
        self.assertTrue(json.loads(marker.read_text())["preserve_instance"])
        # This case did not create a process; only its simulated marker is removed.
        marker.unlink()

    def test_archive_traversal_and_cross_root(self):
        for name in ("../evil", "/absolute", "other/payload", "jdk-21.0.13+9/../../outside"):
            with self.assertRaises(p.ProbeFailure):p.checked_name(name,"jdk-21.0.13+9")

    def test_missing_exact_artifact_prevents_extraction(self):
        with self.assertRaises(p.ProbeFailure):p.prepare(self.root,self.root/"instance")
        self.assertFalse((self.root/"instance").exists())


class ExpectationTests(unittest.TestCase):
    """Prelaunch evidence only: Popen and OS observers are mocked throughout."""
    def setUp(self):
        checks = p.ROOT / "plans/contract_foundation/.checks/ct190-20261029"
        self.root = Path(tempfile.mkdtemp(prefix="unit-", dir=checks))
        self.port = 32123
        self.argv = ["fixture-command", "private-argument"]
        self.env = {"TEST_SECRET": "must-not-be-recorded"}

    def tearDown(self):
        shutil.rmtree(self.root)

    def expected(self):
        return json.loads((self.root / "expected.json").read_text())

    def rejected(self, *, launch_hook=None, cleanup_error=None):
        process = Mock(pid=123, returncode=143)
        process.poll.return_value = None
        def launch(argv, **kwargs):
            if launch_hook:
                launch_hook(argv, kwargs)
            return process
        with patch.object(p.subprocess, "Popen", side_effect=launch), patch.object(p, "port_available", return_value=True), patch.object(p, "group_members", return_value=[123]), patch.object(p, "listeners", return_value=["127.0.0.1:65432"]), patch.object(p, "stop_group", return_value=["SIGTERM"], side_effect=cleanup_error), patch.object(p, "discovery") as get:
            result = p.supervise(self.argv, self.env, self.root, self.port)
            get.assert_not_called()
        self.assertFalse(result["passed"])
        return result

    def test_prelaunch_record_readable_at_popen_and_rejection(self):
        wanted = {
            "phase": "prelaunch", "bind_host": "127.0.0.1", "http_port": 32123,
            "origin": "http://127.0.0.1:32123",
            "discovery_url": "http://127.0.0.1:32123/realms/master/.well-known/openid-configuration",
            "issuer": "http://127.0.0.1:32123/realms/master",
            "token_endpoint": "http://127.0.0.1:32123/realms/master/protocol/openid-connect/token",
            "allowed_listeners": ["127.0.0.1:32123"],
            "argv_sha256": hashlib.sha256(b'["fixture-command","private-argument"]').hexdigest(),
        }
        def at_launch(argv, kwargs):
            self.assertEqual(self.expected(), wanted)
            self.assertEqual(argv, ("fixture-command", "private-argument"))
            self.assertEqual(kwargs["env"], self.env)
            self.assertEqual((self.root / "expected.json").stat().st_mode & 0o777, 0o600)
        result = self.rejected(launch_hook=at_launch)
        self.assertEqual(result["expected"], wanted)
        self.assertEqual(result["samples"], [{"members": [123], "listeners": ["127.0.0.1:65432"]}])
        text = (self.root / "expected.json").read_text()
        for secret in (*self.argv, *self.env, *self.env.values()):
            self.assertNotIn(secret, text)

    def test_unknown_cleanup_retains_same_expected(self):
        result = self.rejected(cleanup_error=PermissionError)
        self.assertFalse(result["cleanup_verified"])
        self.assertIsNone(result["group_empty"])
        self.assertIsNone(result["port_released"])
        self.assertEqual(result["expected"], self.expected())
        marker = json.loads((self.root / "cleanup-unverified.json").read_text())
        self.assertEqual(marker["expected"], self.expected())
        self.assertTrue(marker["preserve_instance"])

    def test_invalid_port_has_no_file_or_launch(self):
        with patch.object(p.subprocess, "Popen") as launch, patch.object(p.os, "open") as create, patch.object(p, "port_available") as available:
            for port in (True, False, 0, -1, 65536, 1.5, "32123", None):
                with self.subTest(port=port), self.assertRaises(p.ProbeFailure):
                    p.supervise(self.argv, self.env, self.root, port)
            launch.assert_not_called();create.assert_not_called();available.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_occupied_port_records_intention_without_launch(self):
        with patch.object(p.subprocess, "Popen") as launch, patch.object(p, "port_available", return_value=False), patch.object(p, "discovery") as get:
            with self.assertRaises(p.ProbeFailure):
                p.supervise(self.argv, self.env, self.root, self.port)
            launch.assert_not_called();get.assert_not_called()
        self.assertEqual(self.expected()["http_port"], 32123)
        self.assertEqual(self.expected()["phase"], "prelaunch")
        self.assertFalse((self.root / "server.log").exists())

    def test_existing_file_and_symlink_are_not_overwritten(self):
        target = self.root / "target"
        target.write_text("keep original")
        record = self.root / "expected.json"
        with patch.object(p.subprocess, "Popen") as launch, patch.object(p, "port_available") as available:
            for kind in ("file", "symlink", "dangling"):
                with self.subTest(kind=kind):
                    if kind == "file":record.write_text("keep record")
                    else:record.symlink_to(target if kind == "symlink" else self.root / "missing")
                    with self.assertRaises(FileExistsError):
                        p.supervise(self.argv, self.env, self.root, self.port)
                    self.assertEqual(target.read_text(), "keep original")
                    if kind == "file":self.assertEqual(record.read_text(), "keep record")
                    else:self.assertTrue(record.is_symlink())
                    record.unlink()
            launch.assert_not_called();available.assert_not_called()

    def test_create_failure_never_launches(self):
        with patch.object(p.os, "open", side_effect=PermissionError), patch.object(p.subprocess, "Popen") as launch:
            with self.assertRaises(PermissionError):
                p.supervise(self.argv, self.env, self.root, self.port)
            launch.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_write_or_sync_failure_never_launches(self):
        for operation in ("write", "sync"):
            with self.subTest(operation=operation):
                obj, name = (p.json, "dump") if operation == "write" else (p.os, "fsync")
                with patch.object(obj, name, side_effect=OSError), patch.object(p.subprocess, "Popen") as launch, patch.object(p, "port_available") as available:
                    with self.assertRaises(OSError):
                        p.supervise(self.argv, self.env, self.root, self.port)
                    launch.assert_not_called();available.assert_not_called()
                record = self.root / "expected.json"
                self.assertTrue(record.exists())
                if operation == "sync":self.assertEqual(self.expected()["phase"], "prelaunch")
                record.unlink()

    def test_launch_failure_keeps_prelaunch_record(self):
        with patch.object(p, "port_available", return_value=True), patch.object(p.subprocess, "Popen", side_effect=OSError):
            with self.assertRaises(OSError):
                p.supervise(self.argv, self.env, self.root, self.port)
        self.assertEqual(self.expected()["phase"], "prelaunch")
        self.assertFalse((self.root / "cleanup-unverified.json").exists())


if __name__ == "__main__":
    unittest.main(failfast=True)
