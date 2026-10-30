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
CHECKS = p.ROOT / "plans/contract_foundation/.checks/ct192-20261029"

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
        CHECKS.mkdir(parents=True, exist_ok=True)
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

    def test_ready_operation_checks_owner_and_returns_before_stop(self):
        def operation(checkpoint, deadline):
            self.assertGreater(deadline, time.monotonic())
            checkpoint()
            return {"synthetic_operation": True}
        result = self.serve(on_ready=operation)
        self.assertTrue(result["passed"])
        self.assertEqual(result["operation"], {"synthetic_operation": True})
        self.assertGreaterEqual(sum(x["phase"] == "operation" for x in result["samples"]), 3)

    def test_ready_operation_failure_still_stops_owned_group(self):
        def operation(checkpoint, deadline):
            checkpoint()
            raise p.ProbeFailure("synthetic operation failed")
        result = self.serve(on_ready=operation)
        self.assertFalse(result["passed"])
        self.assertIn("synthetic operation failed", result["error"])
        self.assertEqual(result["signals"], ["SIGTERM"])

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
        # Isolate the startup deadline from ps/lsof timing; cleanup still uses real ps.
        with self.controlled_startup_members(), \
             patch.object(p, "listeners", return_value=[]), patch.object(p, "port_owners", return_value=[]), \
             patch.object(p, "discovery") as discovery:
            result = p.supervise(["/bin/sleep", "60"], self.env, self.root, p.free_port(),
                                 startup_timeout=.3, grace=.3)
        discovery.assert_not_called()
        self.assertFalse(result["passed"])
        self.assertIn("deadline", result["error"])
        self.assertTrue(result["group_empty"])

    def controlled_startup_members(self):
        original_members = p.group_members
        def members(pgid, deadline=None):
            return [pgid] if deadline is not None else original_members(pgid)
        return patch.object(p, "group_members", side_effect=members)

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
        def public(ids, deadline=None):
            return [dict(pid=ids[0], pgid=ids[0], fd=4, address="0.0.0.0:12345")]
        with patch.object(p, "listeners", side_effect=public), patch.object(p, "discovery") as get:
            result = p.supervise(["/bin/sleep", "60"], self.env, self.root, p.free_port(), startup_timeout=1, grace=.3)
            self.assertFalse(result["passed"])
            get.assert_not_called()
            self.assertTrue(result["group_empty"])
            self.assertEqual(result["samples"][-1]["listeners"][0]["address"], "0.0.0.0:12345")
            self.assertEqual(result["samples"][-1]["port_owners"], [])
            self.assertIn("port_observed", result["samples"][-1])

    def test_shared_port_owner_rejected(self):
        rows = [dict(pid=pid, pgid=11, fd=4, address="127.0.0.1:12345") for pid in (11, 99)]
        with self.assertRaises(p.ProbeFailure):p.verify_port_owner(rows, 12345, [11], 11)

    def test_expired_observation_never_sends_get(self):
        port = p.free_port()
        def late(*args, **kwargs):
            time.sleep(.08)
            return [dict(pid=args[0][0], pgid=args[0][0], fd=4, address=f"127.0.0.1:{port}")]
        with self.controlled_startup_members(), patch.object(p, "listeners", side_effect=late), \
             patch.object(p, "verify_port_owner"), patch.object(p, "discovery") as get:
            result = p.supervise(["/bin/sleep", "60"], self.env, self.root, port,
                                 startup_timeout=.03, grace=.3)
            get.assert_not_called()
            self.assertFalse(result["passed"])
            self.assertIn("deadline", result["error"])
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
        self.assertEqual(p.OWNED_RUNS, p.ROOT / "plans/contract_foundation/.checks/ct192-20261029")
        for name in ("ct188-recovery-20261029", "ct189-20261029", "ct190-20261029", "ct191-20261029"):
            child = p.ROOT / "plans/contract_foundation/.checks" / name / "must-not-create-ct192-instance"
            with self.subTest(name=name), self.assertRaises(p.ProbeFailure):p.checked_work_root(child)
            self.assertFalse(child.exists())
        owned, foreign = self.root / "owned", self.root / "foreign"
        owned.mkdir();foreign.mkdir()
        with patch.object(p, "OWNED_RUNS", owned):
            link = owned / "escape"
            link.symlink_to(foreign, target_is_directory=True)
            with self.assertRaises(p.ProbeFailure):p.checked_work_root(link / "must-not-create-instance")
            allowed = owned / "new-instance"
            self.assertEqual(p.checked_work_root(allowed), allowed.resolve())
            self.assertFalse(allowed.exists())

    def test_self_exit_is_not_controlled_shutdown(self):
        port = p.free_port()
        process = Mock(pid=123, returncode=0)
        process.poll.return_value = None
        with patch.object(p.subprocess, "Popen", return_value=process), patch.object(p, "group_members", return_value=[123]), patch.object(p, "listeners", return_value=[dict(pid=123, pgid=123, fd=4, address=f"127.0.0.1:{port}")]), patch.object(p, "port_owners", return_value=[dict(pid=123, pgid=123, fd=4, address=f"127.0.0.1:{port}")]), patch.object(p, "discovery", return_value={"issuer": "fixture"}), patch.object(p, "stop_group", return_value=[]):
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
        with patch.object(p.subprocess, "Popen", return_value=process), patch.object(p, "group_members", return_value=[123]), patch.object(p, "listeners", return_value=[dict(pid=123, pgid=123, fd=4, address="0.0.0.0:12345")]), patch.object(p, "stop_group", side_effect=PermissionError):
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
        CHECKS.mkdir(parents=True, exist_ok=True)
        self.root = Path(tempfile.mkdtemp(prefix="unit-", dir=CHECKS))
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
        with patch.object(p.subprocess, "Popen", side_effect=launch), patch.object(p, "port_available", return_value=True), patch.object(p, "group_members", return_value=[123]), patch.object(p, "listeners", return_value=[dict(pid=123, pgid=123, fd=4, address="127.0.0.1:65432")]), patch.object(p, "port_owners", return_value=[]), patch.object(p, "stop_group", return_value=["SIGTERM"], side_effect=cleanup_error), patch.object(p, "discovery") as get:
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
        self.assertEqual(len(result["samples"]), 1)
        self.assertEqual(result["samples"][0]["members"], [123])
        self.assertEqual(result["samples"][0]["listeners"], [dict(pid=123, pgid=123, fd=4, address="127.0.0.1:65432")])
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


class ListenerObservationTests(unittest.TestCase):
    """lsof field examples and current-ownership cases; no target process is started."""
    def setUp(self):
        CHECKS.mkdir(parents=True, exist_ok=True)
        self.root = Path(tempfile.mkdtemp(prefix="rows-", dir=CHECKS))
        self.good = [dict(pid=123, pgid=123, fd=4, address="127.0.0.1:32123")]

    def tearDown(self):
        shutil.rmtree(self.root)

    def supervised(self, owned, owners=None, members=None):
        directory = self.root / str(len(list(self.root.iterdir())))
        directory.mkdir()
        process = Mock(pid=123, returncode=143)
        process.poll.return_value = None
        with patch.object(p.subprocess, "Popen", return_value=process), patch.object(p, "port_available", return_value=True), patch.object(p, "group_members", return_value=[123], side_effect=members), patch.object(p, "listeners", side_effect=owned) as observe, patch.object(p, "port_owners", side_effect=owners if owners is not None else [self.good, self.good]), patch.object(p, "discovery", return_value={"issuer": "fixture"}) as get, patch.object(p, "stop_group", return_value=["SIGTERM"]) as stop:
            result = p.supervise(["fixture"], {}, directory, 32123)
            stop.assert_called_once_with(process, 3)
            self.last_observer_calls = observe.call_count
        self.assertEqual(result["expected"], json.loads((directory / "expected.json").read_text()))
        return result, get.call_count

    def test_process_and_file_sets_preserve_multiple_relations(self):
        raw = "p123\ng123\nf4\nn127.0.0.1:32123\nf5\nn[::1]:32124\np124\ng123\nf0\nn*:32125\n"
        self.assertEqual(p.parse_listener_rows(raw), [
            dict(pid=123, pgid=123, fd=4, address="127.0.0.1:32123"),
            dict(pid=123, pgid=123, fd=5, address="[::1]:32124"),
            dict(pid=124, pgid=123, fd=0, address="*:32125")])
        self.assertEqual(p.parse_listener_rows(""), [])

    def test_missing_conflicting_and_ambiguous_fields_fail(self):
        complete = "p123\ng123\nf4\nn127.0.0.1:32123\n"
        for raw in ("p123\n", "p123\ng123\n", "p123\ng123\nf4\n", "n127.0.0.1:1\n",
                    "g123\nf4\nn127.0.0.1:1\n", "p123\nf4\nn127.0.0.1:1\n",
                    "p0\ng123\nf4\nnx\n", "p123\ng0\nf4\nnx\n", "pabc\n", "p１２３\n",
                    "p123\ng123\nf-1\nnx\n", "p123\ng123\nf4\nf5\nnx\n",
                    "p123\ng123\ng124\nf4\nnx\n", complete + "n127.0.0.1:2\n",
                    complete + "p123\n", complete + complete,
                    complete + "p123\ng999\nf5\nn127.0.0.1:32123\n",
                    complete + "p123\ng123\nf5\nn127.0.0.1:32123\n",
                    complete + "ccommand\n", "\n"):
            with self.subTest(raw=raw), self.assertRaises(p.ProbeFailure):
                p.parse_listener_rows(raw)

    def test_exit_output_conflict_or_warning_is_not_empty_observation(self):
        raw = "p123\ng123\nf4\nn127.0.0.1:32123\n"
        for code, out, err in ((0, "", ""), (1, raw, ""), (2, "", ""), (0, raw, "warning")):
            response = subprocess.CompletedProcess([], code, stdout=out, stderr=err)
            with self.subTest(code=code, out=out, err=err), patch.object(p.subprocess, "run", return_value=response), self.assertRaises(p.ProbeFailure):
                p.listeners([123])
        response = subprocess.CompletedProcess([], 1, stdout="", stderr="")
        with patch.object(p.subprocess, "run", return_value=response):
            self.assertEqual(p.listeners([123]), [])

    def test_fields_filters_and_remaining_deadline(self):
        response = subprocess.CompletedProcess([], 0, stdout="p123\ng123\nf4\nn127.0.0.1:32123\n", stderr="")
        with patch.object(p.time, "monotonic", return_value=100), patch.object(p.subprocess, "run", return_value=response) as run:
            self.assertEqual(p.listeners([123], 100.25), self.good)
            self.assertEqual(run.call_args.args[0], ["/usr/sbin/lsof", "-nP", "-a", "-p", "123", "-iTCP", "-sTCP:LISTEN", "-Fpgfn"])
            self.assertLessEqual(run.call_args.kwargs["timeout"], .25)
            p.port_owners(32123, 100.25)
            self.assertIn("-iTCP:32123", run.call_args.args[0])
        with patch.object(p.time, "monotonic", return_value=101), patch.object(p.subprocess, "run") as run:
            with self.assertRaises(p.ProbeFailure):p.listeners([123], 100)
            self.assertEqual(p.listeners([], 100), [])
            run.assert_not_called()

    def test_normal_records_startup_and_readiness_with_time_windows(self):
        result, gets = self.supervised([self.good, self.good])
        self.assertTrue(result["passed"])
        self.assertEqual(gets, 1)
        self.assertEqual([s["phase"] for s in result["samples"]], ["startup", "readiness"])
        previous = 0
        for sample in result["samples"]:
            self.assertEqual(sample["listeners"], self.good)
            self.assertEqual(sample["port_owners"], self.good)
            self.assertEqual(sample["members"], [123])
            self.assertEqual(sample["port_members"], [123])
            clocks = [previous, sample["started"], sample["members_observed"], sample["listeners_started"], sample["listeners_observed"]]
            if "port_members_started" in sample:
                clocks += [sample["port_members_started"], sample["port_members_observed"]]
            clocks += [sample["port_started"], sample["port_observed"]]
            self.assertEqual(clocks, sorted(clocks))
            previous = sample["port_observed"]

    def test_wrong_process_or_group_rejected_with_row_preserved(self):
        for pid, pgid in ((999, 123), (123, 999)):
            rows = [dict(pid=pid, pgid=pgid, fd=4, address="127.0.0.1:32123")]
            result, gets = self.supervised([rows])
            self.assertFalse(result["passed"])
            self.assertEqual(gets, 0)
            self.assertEqual(result["samples"][0]["listeners"], rows)
            self.assertEqual(result["samples"][0]["port_owners"], self.good)
            self.assertEqual(result["samples"][0]["port_members"], [123])
            self.assertIn("port_observed", result["samples"][0])

    def test_same_address_multiple_fds_not_deduplicated(self):
        rows = self.good + [dict(pid=123, pgid=123, fd=5, address="127.0.0.1:32123")]
        result, gets = self.supervised([rows])
        self.assertFalse(result["passed"])
        self.assertEqual(gets, 0)
        self.assertEqual(result["samples"][0]["listeners"], rows)

    def test_global_competitor_saved_before_refusal(self):
        competitor = self.good + [dict(pid=999, pgid=999, fd=8, address="127.0.0.1:32123")]
        result, gets = self.supervised([self.good], owners=[competitor])
        self.assertFalse(result["passed"])
        self.assertEqual(gets, 0)
        self.assertEqual(result["samples"][0]["port_owners"], competitor)
        self.assertEqual(result["samples"][0]["port_members"], [123])

    def test_after_get_disappearance_address_or_group_change_is_retained(self):
        for rows in ([], [dict(pid=123, pgid=123, fd=4, address="127.0.0.1:32124")],
                     [dict(pid=123, pgid=999, fd=4, address="127.0.0.1:32123")]):
            result, gets = self.supervised([self.good, rows])
            self.assertFalse(result["ready"])
            self.assertFalse(result["passed"])
            self.assertEqual(gets, 1)
            self.assertEqual(result["samples"][-1]["phase"], "readiness")
            self.assertEqual(result["samples"][-1]["listeners"], rows)
            self.assertEqual(result["samples"][-1]["port_owners"], self.good)

    def test_after_get_global_conflict_is_retained(self):
        conflict = self.good + [dict(pid=999, pgid=999, fd=9, address="127.0.0.1:32123")]
        result, gets = self.supervised([self.good, self.good], owners=[self.good, conflict])
        self.assertFalse(result["passed"])
        self.assertFalse(result["ready"])
        self.assertEqual(gets, 1)
        self.assertEqual(result["samples"][-1]["port_owners"], conflict)

    def test_current_owned_pid_and_fd_can_change_without_continuity_claim(self):
        successor = [dict(pid=124, pgid=123, fd=9, address="127.0.0.1:32123")]
        result, gets = self.supervised([self.good, successor], owners=[self.good, successor],
                                       members=[[123], [123, 124], [123, 124]])
        self.assertTrue(result["passed"])
        self.assertEqual(gets, 1)
        self.assertEqual(result["samples"][-1]["listeners"], successor)
        self.assertEqual(result["samples"][-1]["port_members"], [123, 124])

    def test_observation_failure_preserves_partial_sample(self):
        result, gets = self.supervised([OSError("fixture observation error")])
        self.assertFalse(result["passed"])
        self.assertEqual(gets, 0)
        sample = result["samples"][0]
        self.assertEqual(sample["members"], [123])
        self.assertIn("listeners_started", sample)
        self.assertNotIn("listeners", sample)
        self.assertTrue(result["cleanup_verified"])

    def test_empty_members_mark_skipped_owned_query_with_no_fake_window(self):
        result, gets = self.supervised([self.good, self.good], owners=[[], self.good, self.good],
                                       members=[[], [123], [123], [123]])
        self.assertTrue(result["passed"])
        self.assertEqual(gets, 1)
        self.assertEqual(self.last_observer_calls, 2)
        first = result["samples"][0]
        self.assertEqual(first["members"], [])
        self.assertEqual(first["listeners_skipped"], "empty-members")
        self.assertEqual(first["listeners"], [])
        self.assertNotIn("listeners_started", first)
        self.assertNotIn("listeners_observed", first)
        self.assertEqual(first["port_owners"], [])
        self.assertIn("port_observed", first)

    def test_global_failure_after_bad_owned_row_preserves_partial_evidence(self):
        rows = [dict(pid=123, pgid=123, fd=4, address="127.0.0.1:64331")]
        result, gets = self.supervised([rows], owners=[OSError("fixture global observation error")])
        self.assertFalse(result["passed"])
        self.assertEqual(gets, 0)
        sample = result["samples"][0]
        self.assertEqual(sample["listeners"], rows)
        self.assertEqual(sample["port_members"], [123])
        self.assertIn("port_started", sample)
        self.assertNotIn("port_owners", sample)
        self.assertNotIn("port_observed", sample)


if __name__ == "__main__":
    unittest.main(failfast=True)
