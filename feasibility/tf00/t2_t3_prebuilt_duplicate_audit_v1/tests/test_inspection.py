"""Run directly: python3 -B tests/test_inspection.py.

The parent copies this candidate into a disposable root. Unit tests run
under a deny-default OS sandbox with no network or live repository access.
Three dedicated supervisor tests launch directly sandboxed workers because
macOS rejects nested sandbox application. Every case uses synthetic inputs;
no acquired package or live result is consumed.
"""
import base64
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
import plistlib
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
PYTHON = Path("/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3")


def bootstrap():
    root = BASE.parents[2]
    with tempfile.TemporaryDirectory(prefix=".t2t3-duplicate-audit-v1-test-", dir=BASE.parent) as name:
        isolated = Path(name).resolve()
        target = isolated / "feasibility/tf00/t2_t3_prebuilt_duplicate_audit_v1"
        (target / "tests").mkdir(parents=True)
        for relative in ("LOCKS.json", "inspect_supplement.py", "tests/test_inspection.py"):
            shutil.copyfile(BASE / relative, target / relative)
        # Do not grant reads of the real repository. Even valid receipts in
        # a test cannot obtain or delete a held wheel outside this root.
        paths = [isolated, PYTHON.parent.parent.parent]
        if any('"' in str(x) or "\n" in str(x) for x in paths):
            raise RuntimeError("unsafe sandbox path")
        profile = '\n'.join([
            '(version 1)', '(deny default)',
            '(import "/System/Library/Sandbox/Profiles/dyld-support.sb")',
            '(allow syscall*)', '(allow sysctl-read)',
            '(allow file-read* (subpath "/System/Library") (subpath "/usr/lib") (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random"))',
            '(allow file-read* (subpath "' + str(PYTHON.parent.parent.parent) + '") (subpath "' + str(isolated) + '"))',
            '(allow file-read-metadata (subpath "/Applications") (subpath "/System") (subpath "/usr") (subpath "/dev"))',
            '(allow file-test-existence (subpath "/Applications") (subpath "/System") (subpath "/usr"))',
            '(allow process-exec (literal "' + str(PYTHON.resolve()) + '"))',
            '(allow process-exec (literal "/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/Resources/Python.app/Contents/MacOS/Python"))',
            '(allow file-write* (subpath "' + str(isolated) + '"))',
        ])
        result = subprocess.run(["/usr/bin/sandbox-exec", "-p", profile, str(PYTHON), "-I", "-B",
                                 str(target / "tests/test_inspection.py"), "--isolated", str(root)],
                                cwd=isolated, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(isolated),
                                                   "HOME": "/var/empty", "PYTHONDONTWRITEBYTECODE": "1"},
                                close_fds=True, timeout=60)
        if result.returncode:
            return result.returncode
        # macOS disallows applying a second seatbelt profile from inside
        # an existing one. Run only these trusted supervisor tests here;
        # each worker/sampler still receives the exact production sandbox.
        boundary = subprocess.run([str(PYTHON), "-I", "-B",
                                   str(target / "tests/test_inspection.py"), "--boundary-isolated", str(root)],
                                  cwd=isolated, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(isolated),
                                                     "HOME": "/var/empty", "PYTHONDONTWRITEBYTECODE": "1"},
                                  close_fds=True, timeout=60)
        return boundary.returncode


if __name__ != "__main__":
    raise RuntimeError("Run this file directly; discovery on the real repository is disabled")
if len(sys.argv) != 3 or sys.argv[1] not in ("--isolated", "--boundary-isolated"):
    sys.exit(bootstrap())

BOUNDARY_ONLY = sys.argv[1] == "--boundary-isolated"
LIVE_ROOT = Path(sys.argv[2])
TEST_ROOT = BASE.parents[2]
assert TEST_ROOT != LIVE_ROOT and TEST_ROOT.name.startswith(".t2t3-duplicate-audit-v1-test-")
tempfile.tempdir = str(TEST_ROOT)
CODE_TEMPLATE = (BASE / "inspect_supplement.py").read_text()
LOCK_TEMPLATE = json.loads((BASE / "LOCKS.json").read_text())
TEST_TEMPLATE = Path(__file__).read_bytes()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Response:
    status = 200
    def __init__(self, url, raw=b"{}", fail_after=False):
        self.url, self.stream, self.fail_after = url, io.BytesIO(raw), fail_after
    def __enter__(self):
        return self
    def __exit__(self, *_):
        return False
    def geturl(self):
        return self.url
    def read(self, size):
        block = self.stream.read(size)
        if not block and self.fail_after:
            raise OSError("synthetic connection lost")
        return block

def tar_bytes(members):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for name, data, kind, target in members:
            entry = tarfile.TarInfo(name)
            if kind == "file":
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
            elif kind == "link":
                entry.type = tarfile.SYMTYPE
                entry.linkname = target
                archive.addfile(entry)
            else:
                entry.type = tarfile.DIRTYPE
                archive.addfile(entry)
    return stream.getvalue()


class InspectionTests(unittest.TestCase):
    def setUp(self):
        global module, SOURCE, LOCK, CAPS
        self.temp = tempfile.TemporaryDirectory(dir=TEST_ROOT)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.here = self.root / "feasibility/tf00/t2_t3_prebuilt_duplicate_audit_v1"
        self.here.mkdir(parents=True)
        (self.here / "tests").mkdir()
        (self.here / "tests/test_inspection.py").write_bytes(TEST_TEMPLATE)
        lock = copy.deepcopy(LOCK_TEMPLATE)
        lock["inputs"]["repository_root"] = str(self.root)
        (self.root / "plans").mkdir()
        (self.root / lock["inputs"]["plan"]).write_text("Synthetic plan only\n")
        def put(relative, raw):
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            return path
        self.wheel_bytes = b"synthetic".ljust(lock["artifacts"][0]["bytes"], b"x")
        lock["artifacts"][0]["sha256"] = sha(self.wheel_bytes)
        budget = {"metadata": 251319, "transfer": 1352073, "advisory_requests": 1, "advisory_bytes": 2, "tool_output": 0}
        decoder = {"state": "evidence-review-pending", "artifact_gets": 2, "budgets": budget,
                   "transfers": [{k: x[k] for k in ("name", "bytes", "url", "sha256")} for x in lock["artifacts"][:2]]}
        raw = ("# T2/T3 prebuilt supplement decoder\n\n```json\n" + json.dumps(decoder) + "\n```\n").encode()
        put(lock["inputs"]["decoder_result"], raw)
        lock["inputs"]["decoder_result_sha256"] = sha(raw)
        for path_key, hash_key in (("incident_result", "incident_result_sha256"), ("recovery_result", "recovery_sha256"), ("runtime_lock", "runtime_sha256")):
            raw = ("SYNTHETIC " + path_key).encode()
            put(lock["inputs"][path_key], raw)
            lock["inputs"][hash_key] = sha(raw)
        for key in lock["reference_files"]:
            put(key, b"synthetic reference")
            lock["reference_files"][key] = sha(b"synthetic reference")
        for name in ("resource_header", "libproc_header"):
            path = put("host/" + name, b"synthetic header")
            lock["host_abi"][name] = str(path)
            lock["host_abi"][name + "_sha256"] = sha(b"synthetic header")
        host = lock["host_abi"]
        host["system_version_plist"] = str(put("host/SystemVersion.plist", plistlib.dumps({"ProductVersion": host["macos_version"], "ProductBuildVersion": host["os_build"]})))
        host["sdk_settings_json"] = str(put("host/SDKSettings.json", json.dumps({"Version": host["sdk_version"]}).encode()))
        lock["inputs"]["dyld_profile"] = str(put("host/dyld-support.sb", b"synthetic profile"))
        lock["inputs"]["dyld_profile_sha256"] = sha(b"synthetic profile")
        for key, entry in lock["static_tools"].items():
            entry["path"] = str(put("host/" + key, b"synthetic tool"))
            entry["sha256"] = sha(b"synthetic tool")
        raw = (json.dumps(lock, indent=2) + "\n").encode()
        (self.here / "LOCKS.json").write_bytes(raw)
        SOURCE = self.here / "inspect_supplement.py"
        SOURCE.write_text(CODE_TEMPLATE.replace(sha((BASE / "LOCKS.json").read_bytes()), sha(raw)))
        spec = importlib.util.spec_from_file_location("audit_synthetic", SOURCE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        LOCK, CAPS = module.load_locks(), lock["caps"]
        self.plan = self.root / lock["inputs"]["plan"]
        self.bindings = module.input_bindings(self.root, SOURCE, module.LOCKS)
        # Native process creation/imports are outside unit test scope. OS
        # sandbox independently denies network and real repository access.
        self.real_supervisor = module.supervised_worker
        self.synthetic_decode = module.worker_decode
        for name in ("supervised_worker", "worker_decode"):
            patcher = mock.patch.object(module, name, side_effect=AssertionError("live worker forbidden"))
            patcher.start()
            self.addCleanup(patcher.stop)
        for name, result in (("preflight", {'synthetic': True}),
                             ("probe_decoder", {'state': 'passed', 'synthetic': True})):
            patcher = mock.patch.object(module, name, return_value=result)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(module, "open_public", side_effect=AssertionError("unmocked network forbidden"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def receipts(self, assets=False):
        lines = [module.receipt_line("AuditTechnicalReview", self.bindings), module.receipt_line("AuditWheelExecutionReview", self.bindings)]
        if assets:
            wheel = {"WheelSHA256": module.digest_file(module.WHEEL_RESULT)}
            lines += [module.receipt_line("AuditWheelEvidenceReview", wheel), module.receipt_line("AuditAssetsExecutionReview", {**self.bindings, **wheel})]
        self.plan.write_text("\n".join(lines) + "\n")

    def transport(self, request, timeout):
        url = request.full_url
        self.assertNotIn("Authorization", request.headers)
        self.assertNotIn("Cookie", request.headers)
        observed = module.read_result(self.active_result, CAPS["final_result"])
        self.assertEqual(observed["network"]["requests"][-1]["state"], "attempted")
        self.assertEqual(observed["network"]["requests"][-1]["url"], url)
        item = LOCK["artifacts"][0]
        if url == item["url"]:
            return Response(url, self.wheel_bytes)
        if url == item["api"]:
            data = {"urls": [{"filename": item["name"], "size": item["bytes"], "digests": {"sha256": item["sha256"]}, "url": item["url"], "yanked": False}]}
        elif url == LOCK["decoder_release_api"]:
            data = {"assets": [{"name": item["name"], "size": item["bytes"], "digest": "sha256:" + item["sha256"]}]}
        elif url == LOCK["decoder_tag_api"]:
            data = {"object": {"type": "commit", "sha": LOCK["decoder_tag_commit"]}}
        else:
            self.fail("unexpected synthetic URL: " + url)
        return Response(url, json.dumps(data).encode())

    def recover(self):
        self.receipts()
        self.active_result = module.WHEEL_RESULT
        with mock.patch.object(module, "open_public") as opener:
            opener.return_value.open.side_effect = self.transport
            result = module.wheel_recovery(LOCK)
        self.receipts(assets=True)
        return result

    def ledger(self, phase="wheel-recovery", lock=None):
        lock = lock or LOCK
        path = self.here / "ledger.md"
        record = {"state": "started-one-shot"}
        budget = module.inherited_budget(lock)
        ledger = module.RequestLedger(lock, phase, path, record, budget)
        module.write_result(path, record, CAPS["final_result"], first=True, claim=ledger.claim)
        return ledger

    def test_lock_and_inputs_are_exact(self):
        module.check_inputs(LOCK)
        self.assertEqual(module.digest_file(module.LOCKS), module.LOCKS_SHA256)

    def test_sampler_response_identity_and_frame_rejection(self):
        request_read, request_write = os.pipe()
        response_read, response_write = os.pipe()
        try:
            proc = mock.Mock(pid=123)
            proc.poll.return_value = None
            sampler = mock.Mock()
            sampler.poll.return_value = None
            sampler.stdin.fileno.return_value = request_write
            sampler.stdout.fileno.return_value = response_read
            with mock.patch.object(module.os, "getpgid", return_value=123):
                os.write(response_write, b'{"seq":1,"pid":124,"pgid":124,"start":1,"rss":1}\n')
                with self.assertRaisesRegex(module.Halt, "rss-identity"):
                    module.sample_worker(proc, sampler, 1, None, LOCK, time.monotonic() + 1)
                os.read(request_read, 128)
                os.write(response_write, b'{"seq":2,"pid":123,"pgid":123,"start":5,"rss":1}\n')
                with self.assertRaisesRegex(module.Halt, "rss-identity"):
                    module.sample_worker(proc, sampler, 2, 4, LOCK, time.monotonic() + 1)
                os.read(request_read, 128)
                os.write(response_write, b'bad\n')
                with self.assertRaisesRegex(module.Halt, "sampler-response-json"):
                    module.sample_worker(proc, sampler, 3, 4, LOCK, time.monotonic() + 1)
        finally:
            for fd in (request_read, request_write, response_read, response_write):
                os.close(fd)

    def test_tar_projection_and_complete_match(self):
        raw = tar_bytes([("python/install/bin/python", b"x", "file", ""),
                         ("python/install/bin/alias", b"", "link", "python")])
        scan = module.scan_tar(io.BytesIO(raw), CAPS, full=True, prefix="python/install/")
        self.assertEqual(scan["manifest"], [
            {"path": "python/bin/python", "kind": "regular", "bytes": 1, "sha256": hashlib.sha256(b"x").hexdigest()},
            {"path": "python/bin/alias", "kind": "symlink", "target": "python"}])
        self.assertEqual(module.compare_projection(scan["manifest"], list(scan["manifest"]), CAPS)["members"], 2)
        with self.assertRaisesRegex(module.Halt, "projection-mismatch"):
            module.compare_projection(scan["manifest"], scan["manifest"][:1], CAPS)

    def test_tar_path_and_link_escapes(self):
        for name, kind, target in (("../escape", "file", ""), ("a/../../escape", "file", ""), ("a/link", "link", "../../secret")):
            with self.assertRaises(module.Halt):
                module.scan_tar(io.BytesIO(tar_bytes([(name, b"x", kind, target)])), CAPS)

    def test_tar_duplicate_and_unsupported_type(self):
        with self.assertRaisesRegex(module.Halt, "tar-duplicate"):
            module.scan_tar(io.BytesIO(tar_bytes([("x", b"a", "file", ""), ("x", b"b", "file", "")])), CAPS)
        bad = bytearray(tar_bytes([("x", b"a", "file", "")]))
        bad[156] = ord("3")
        bad[148:156] = b"        "
        bad[148:156] = ("%06o\0 " % sum(bad[:512])).encode()
        with self.assertRaisesRegex(module.Halt, "tar-unsafe-type"):
            module.scan_tar(io.BytesIO(bad), CAPS)

    def test_tar_pax_cap_and_truncation(self):
        raw = tar_bytes([("x", b"ok", "file", "")])
        with self.assertRaisesRegex(module.Halt, "archive-expanded"):
            module.scan_tar(io.BytesIO(raw), {**CAPS, "decoder_expanded": 512})
        with self.assertRaises(module.Halt):
            module.scan_tar(io.BytesIO(raw[:700]), CAPS)
        pax = tar_bytes([("a" * 110, b"x", "file", "")])
        with self.assertRaisesRegex(module.Halt, "pax-each"):
            module.scan_tar(io.BytesIO(pax), {**CAPS, "pax_each": 1})

    def test_zip_traversal_and_symlink(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "bad.whl"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("../x", "x")
            with self.assertRaises(module.Halt):
                module.scan_zip(path, CAPS, decoder=True)
            with zipfile.ZipFile(path, "w") as archive:
                info = zipfile.ZipInfo("link")
                info.create_system = 3
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(info, "target")
            with self.assertRaisesRegex(module.Halt, "zip-type"):
                module.scan_zip(path, CAPS, decoder=True)

    def test_wheel_record_detects_mismatch(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "good.whl"
            payload = b"module"
            name = "zstandard-0.25.0.dist-info/RECORD"
            hash_value = base64.urlsafe_b64encode(hashlib.sha256(payload).digest()).decode().rstrip("=")
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("zstandard.py", payload)
                archive.writestr(name, "zstandard.py,sha256=" + hash_value + ",6\n" + name + ",,\n")
            scan = module.scan_zip(path, CAPS, decoder=True, capture={name: 524288})
            self.assertEqual(module.wheel_record(scan)["entries"], 2)
            scan["manifest"][0]["sha256"] = "0" * 64
            with self.assertRaisesRegex(module.Halt, "wheel-record-drift"):
                module.wheel_record(scan)

    def test_native_id_is_not_a_load_dependency(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "native"
            path.write_bytes(b"\xcf\xfa\xed\xfe")
            outputs = iter(("arm64\n", "native:\n\t/usr/lib/libSystem.B.dylib\n",
                            "Load command 0\n cmd LC_ID_DYLIB\n name @rpath/self.dylib (offset 24)\n"
                            "Load command 1\n cmd LC_LOAD_DYLIB\n name /usr/lib/libSystem.B.dylib (offset 24)\n"
                            "Load command 2\n cmd LC_RPATH\n path @loader_path/lib (offset 12)\n"))
            with mock.patch.object(module, "tool_command", side_effect=lambda *_: next(outputs)):
                result = module.inspect_native([{"file": str(path), "path": "native", "sha256": "a"}], CAPS, module.budget_new())
            self.assertEqual(result[0]["id_paths"], ["@rpath/self.dylib"])
            self.assertEqual(result[0]["load_paths"], ["/usr/lib/libSystem.B.dylib"])
            self.assertEqual(result[0]["rpaths"], ["@loader_path/lib"])

    def test_sandbox_profile_excludes_broad_services(self):
        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            profile = module.sandbox_profile(Path(root), LOCK)
            sampler = module.sandbox_profile(Path(root), LOCK, sampler=True)
        self.assertIn("dyld-support.sb", profile)
        for forbidden in ("bsd.sb", "system.sb", "mach-lookup", "system-socket", "network-outbound", "(subpath \"/private/etc\")"):
            self.assertNotIn(forbidden, profile)
            self.assertNotIn(forbidden, sampler)
        self.assertNotIn("file-write-data", sampler)

    def test_limit_failure_propagates(self):
        with mock.patch.object(module.resource, "setrlimit", side_effect=OSError("denied")):
            with self.assertRaises(OSError):
                module.worker_limits(CAPS)

    def test_magic_discovers_extensionless_native(self):
        raw = tar_bytes([("python/install/bin/tclsh8.6", b"\xcf\xfa\xed\xfe" + b"x" * 20, "file", "")])
        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            scan = module.scan_tar(io.BytesIO(raw), CAPS, full=True, prefix="python/install/",
                                   extract_root=Path(root), detect_native=True)
            self.assertEqual([x["path"] for x in scan["extracted"]], ["python/bin/tclsh8.6"])

    def test_worker_slot_projection_and_tamper(self):
        payload = b"\xcf\xfa\xed\xfe" + b"x" * 20
        raw = tar_bytes([("python/install/bin/unnamed", payload, "file", "")])
        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            scratch = Path(root)
            for number in range(module.SLOT_COUNT):
                (scratch / ("native-slot-" + str(number).zfill(2))).touch(mode=0o600)
            scan = module.scan_tar(io.BytesIO(raw), CAPS, full=True, prefix="python/install/",
                                   extract_root=scratch, detect_native=True, slot_mode=True)
            module.validate_worker_files(scan, scratch)
            file, temporary = module.materialize_native(scan["extracted"][0], scratch, CAPS)
            self.assertTrue(temporary)
            self.assertEqual(file.read_bytes(), payload)
            file.unlink()
            Path(scan["extracted"][0]["parts"][0]["file"]).write_bytes(b"tampered")
            with self.assertRaisesRegex(module.Halt, "worker-output-drift"):
                module.validate_worker_files(scan, scratch)

    def test_wheel_preparation_is_static_and_bounded(self):
        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            scratch = Path(root)
            wheel = scratch / "synthetic.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr("zstandard/__init__.py", "VALUE = 1\n")
            package = module.prepare_worker_wheel(wheel, scratch, LOCK)
            self.assertEqual((package / "zstandard/__init__.py").read_text(), "VALUE = 1\n")
            self.assertNotIn("zstandard", __import__("sys").modules)

    def test_fixed_slot_budget_rejects_another_file(self):
        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            for number in range(2):
                (Path(root) / ("native-slot-" + str(number).zfill(2))).touch(mode=0o600)
            with mock.patch.object(module, "SLOT_BYTES", 4), mock.patch.object(module, "SLOT_COUNT", 2):
                writer = module.SlotWriter(Path(root), 0)
                with self.assertRaisesRegex(module.Halt, "native-slot-count"):
                    writer.write(b"123456789")
            self.assertEqual((Path(root) / "native-slot-00").stat().st_size, 4)
            self.assertEqual((Path(root) / "native-slot-01").stat().st_size, 4)

    def test_profile_has_only_fixed_writable_files(self):
        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            profile = module.sandbox_profile(Path(root), LOCK)
            self.assertIn("(allow file-write-data", profile)
            self.assertNotIn("(allow file-write*", profile)
            self.assertNotIn('(allow file-write-data (subpath', profile)
            self.assertEqual(profile.count("native-slot-"), module.SLOT_COUNT)
            self.assertLess(module.SLOT_COUNT * module.SLOT_BYTES + CAPS["worker_file_output"] +
                            CAPS["decoder_expanded"] + LOCK["artifacts"][0]["bytes"] +
                            sum(x["bytes"] for x in LOCK["artifacts"][2:]) + (2 << 20), CAPS["scratch"])

    def test_python_components_cannot_be_silently_closed(self):
        result = module.python_component_inventory({"python_version": "3.12.14", "build_info": {"core": {}, "extensions": {}}},
                                                   [{"name": "pip", "version": "26.2.1", "license_expression": "MIT"}])
        self.assertEqual(result["state"], "not-closed")
        self.assertIn("extensions", result["build_info_keys"])

    def test_cli_then_protobuf_native_extraction_in_one_scratch(self):
        cli_binary = b"\xcf\xfa\xed\xfe" + b"c" * 20
        proto_binary = b"\xca\xfe\xba\xbe" + b"p" * 20
        native_name = "google/_upb/_message.abi3.so"
        metadata_name = "protobuf-7.36.2.dist-info/METADATA"
        record_name = "protobuf-7.36.2.dist-info/RECORD"
        metadata = b"Name: protobuf\nVersion: 7.36.2\n"
        def row(name, payload):
            encoded = base64.urlsafe_b64encode(hashlib.sha256(payload).digest()).decode().rstrip("=")
            return name + ",sha256=" + encoded + "," + str(len(payload)) + "\n"
        record = (row(native_name, proto_binary) + row(metadata_name, metadata) + record_name + ",,\n").encode()
        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            scratch = Path(root)
            wheel = scratch / "protobuf.whl"
            with zipfile.ZipFile(wheel, "w") as archive:
                archive.writestr(native_name, proto_binary)
                archive.writestr(metadata_name, metadata)
                archive.writestr(record_name, record)
            def static_tool(args, *_):
                if args[1] == "-archs":
                    return "arm64\n" if "native-cli-" in args[-1] else "arm64 x86_64\n"
                if args[1] == "-L":
                    return "native:\n\t/usr/lib/libSystem.B.dylib\n"
                if args[1] == "-l":
                    return "Load command 0\n cmd LC_LOAD_DYLIB\n name /usr/lib/libSystem.B.dylib (offset 24)\n"
                return "mod github.com/temporalio/cli v1.9.1\n"
            cli = module.scan_tar(io.BytesIO(tar_bytes([("temporal", cli_binary, "file", "")])), CAPS,
                                  full=True, extract_root=scratch, detect_native=True, native_label="cli")
            with mock.patch.object(module, "tool_command", side_effect=static_tool):
                cli_native = module.inspect_native(cli["extracted"], CAPS, module.budget_new(), cli=True,
                                                   expected_archs=("arm64",))
                protobuf = module.capture_wheel(wheel, CAPS, decoder=False, scratch=scratch)
                proto_native = module.inspect_native(protobuf["extracted"], CAPS, module.budget_new(),
                                                     expected_archs=("arm64", "x86_64"))
            self.assertEqual(module.wheel_record(protobuf)["entries"], 3)
            cli_file = Path(cli["extracted"][0]["file"])
            proto_file = Path(protobuf["extracted"][0]["file"])
            self.assertIn("github.com/temporalio/cli", cli_native[0]["go_build_info"])
            self.assertEqual(proto_native[0]["archs"], ["arm64", "x86_64"])
            self.assertEqual((cli_file.name, proto_file.name), ("native-cli-00000", "native-protobuf-00000"))
            self.assertEqual(cli_file.read_bytes(), cli_binary)
            self.assertEqual(proto_file.read_bytes(), proto_binary)
            self.assertLessEqual(module.scratch_usage(scratch), CAPS["scratch"])
            with self.assertRaises(FileExistsError):
                module.capture_wheel(wheel, CAPS, decoder=False, scratch=scratch)
            self.assertEqual(cli_file.read_bytes(), cli_binary)
            self.assertEqual(proto_file.read_bytes(), proto_binary)
            proto_file.unlink()
            limited = {**CAPS, "scratch": module.scratch_usage(scratch) + len(proto_binary) - 1}
            with self.assertRaisesRegex(module.Halt, "scratch-cap"):
                module.capture_wheel(wheel, limited, decoder=False, scratch=scratch)
            self.assertEqual(cli_file.read_bytes(), cli_binary)

    def test_archive_phase_deadline(self):
        with self.assertRaisesRegex(module.Halt, "archive-time"):
            module.scan_tar(io.BytesIO(tar_bytes([("x", b"x", "file", "")])), CAPS, deadline=time.monotonic() - 1)

    def test_record_exclusive_first_write(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "RESULT.md"
            module.write_result(path, {"state": "started"}, 4096, first=True)
            with self.assertRaises(FileExistsError):
                module.write_result(path, {"state": "started"}, 4096, first=True)

    def test_os_sandbox_denies_live_repository_and_network(self):
        # Read denial proves the live checkout is not test input. A harmless
        # new-name write probe must also fail before creating any file.
        with self.assertRaises(PermissionError):
            (LIVE_ROOT / 'AGENTS.md').read_bytes()
        with self.assertRaises(PermissionError):
            os.open(str(LIVE_ROOT / '.v6-test-must-never-exist'), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with socket.socket() as sock:
            with self.assertRaises(PermissionError):
                sock.connect(('127.0.0.1', 9))

    def test_default_cli_is_read_only_and_never_runs_canary(self):
        before = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(module.main([]), 0)
        after = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        module.preflight.assert_not_called()
        module.open_public.assert_not_called()

    def test_gates_missing_duplicate_or_drifted_receipts_never_claim(self):
        for stage in ('wheel-recovery', 'assets'):
            with self.assertRaisesRegex(module.Halt, 'technical-review-required'):
                module.execute_stage(LOCK, stage)
        self.receipts()
        self.plan.write_text(self.plan.read_text() + module.receipt_line('AuditTechnicalReview', self.bindings) + '\n')
        with self.assertRaisesRegex(module.Halt, 'technical-review-required'):
            module.wheel_recovery(LOCK)
        self.receipts()
        module.INCIDENT_RESULT.write_text('drift')
        with self.assertRaisesRegex(module.Halt, 'incident-drift'):
            module.wheel_recovery(LOCK)
        self.assertFalse(module.WHEEL_RESULT.exists())
        self.assertFalse(module.FINAL_RESULT.exists())
        module.open_public.assert_not_called()

    def test_valid_receipt_wheel_cli_is_isolated_one_shot(self):
        self.receipts()
        self.active_result = module.WHEEL_RESULT
        incident = module.INCIDENT_RESULT.read_bytes()
        decoder = module.DECODER_RESULT.read_bytes()
        with mock.patch.object(module, 'open_public') as opener, contextlib.redirect_stdout(io.StringIO()):
            opener.return_value.open.side_effect = self.transport
            self.assertEqual(module.main(['--stage', 'wheel-recovery']), 0)
            self.assertEqual(opener.return_value.open.call_count, 4)
        result = module.read_result(module.WHEEL_RESULT, CAPS['final_result'])
        self.assertEqual(result['network']['counts']['metadata']['attempts'], 3)
        self.assertEqual(result['network']['counts']['artifact'], {'attempts': 1, 'successes': 1, 'bytes': len(self.wheel_bytes)})
        self.assertEqual(result['historical']['artifact_gets'], 2)
        self.assertEqual(result['budgets']['transfer'], 309948527 + len(self.wheel_bytes))
        held = module.validated_quarantine(LOCK, result)
        self.assertEqual(held.read_bytes(), self.wheel_bytes)
        self.assertEqual(module.INCIDENT_RESULT.read_bytes(), incident)
        self.assertEqual(module.DECODER_RESULT.read_bytes(), decoder)
        with self.assertRaisesRegex(module.Halt, 'stage-one-shot'):
            module.wheel_recovery(LOCK)
        self.assertNotIn('zstandard', sys.modules)

    def test_valid_assets_receipts_entrypoint_failure_cleans_only_new_quarantine(self):
        wheel = self.recover()
        held = Path(wheel['quarantine'])
        incident, decoder = module.INCIDENT_RESULT.read_bytes(), module.DECODER_RESULT.read_bytes()
        self.active_result = module.FINAL_RESULT
        with mock.patch.object(module, 'preflight', return_value={'synthetic': True}), \
                mock.patch.object(module, 'verify_publisher', side_effect=module.Halt('synthetic-source-failure')):
            with self.assertRaisesRegex(module.Halt, 'synthetic-source-failure'):
                module.main(['--stage', 'assets'])
        result = module.read_result(module.FINAL_RESULT, CAPS['final_result'])
        self.assertEqual(result['state'], 'terminal-failed')
        self.assertEqual(result['network']['counts']['artifact']['attempts'], 0)
        self.assertEqual(result['wheel_recovery_network']['counts']['artifact']['attempts'], 1)
        self.assertFalse(held.parent.exists())
        self.assertEqual(module.INCIDENT_RESULT.read_bytes(), incident)
        self.assertEqual(module.DECODER_RESULT.read_bytes(), decoder)
        self.assertEqual(module.read_result(module.WHEEL_RESULT, CAPS['final_result']), wheel)
        module.open_public.assert_not_called()
        module.worker_decode.assert_not_called()

    def test_assets_accepts_reviewed_wheel_but_rejects_identity_replacement(self):
        wheel = self.recover()
        held = Path(wheel['quarantine'])
        held.chmod(0o644)
        with self.assertRaisesRegex(module.Halt, 'quarantine-identity'):
            module.asset_evidence(LOCK)
        self.assertTrue(held.exists())
        self.assertFalse(module.FINAL_RESULT.exists())

    def test_new_wheel_result_cannot_claim_old_v3_quarantine(self):
        wheel = self.recover()
        wheel['quarantine'] = wheel['quarantine'].replace('duplicate-audit-v1-quarantine', 'prebuilt-v3-quarantine')
        with self.assertRaisesRegex(module.Halt, 'quarantine-location'):
            module.validated_quarantine(LOCK, wheel)

    def test_metadata_drift_prevents_wheel_request(self):
        self.receipts()
        with mock.patch.object(module, 'open_public') as opener:
            opener.return_value.open.return_value = Response(LOCK['artifacts'][0]['api'], b'{"urls": []}')
            with self.assertRaisesRegex(module.Halt, 'publisher-asset-count'):
                module.wheel_recovery(LOCK)
            self.assertEqual(opener.return_value.open.call_count, 1)
        result = module.read_result(module.WHEEL_RESULT, CAPS['final_result'])
        self.assertEqual(result['network']['counts']['metadata']['attempts'], 1)
        self.assertEqual(result['network']['counts']['artifact']['attempts'], 0)
        self.assertEqual(result['state'], 'terminal-failed')

    def test_wheel_truncated_transfer_is_counted_and_removed(self):
        self.receipts()
        self.active_result = module.WHEEL_RESULT
        original = self.transport
        def transport(request, timeout):
            if request.full_url == LOCK['artifacts'][0]['url']:
                return Response(request.full_url, b'partial', fail_after=True)
            return original(request, timeout)
        with mock.patch.object(module, 'open_public') as opener:
            opener.return_value.open.side_effect = transport
            with self.assertRaises(OSError):
                module.wheel_recovery(LOCK)
        result = module.read_result(module.WHEEL_RESULT, CAPS['final_result'])
        self.assertEqual(result['network']['counts']['artifact'], {'attempts': 1, 'successes': 0, 'bytes': 7})
        self.assertEqual(result['budgets']['transfer'], 309948527 + 7)
        self.assertEqual(result['partial_cleanup'], 'verified-absent')
        self.assertFalse(list(module.SCRATCH_ROOT.glob('.t2t3-duplicate-audit-v1-quarantine-*')))

    def test_attempt_persist_failure_prevents_request(self):
        ledger = self.ledger()
        with mock.patch.object(module, 'write_result', side_effect=OSError('disk failed')):
            with self.assertRaises(OSError):
                module.metadata(LOCK['artifacts'][0]['api'], LOCK, ledger.budget, ledger=ledger)
        module.open_public.assert_not_called()

    def test_metadata_partial_json_and_size_failures_preserve_actual_bytes(self):
        for payload, fail_after, cap, error in ((b'partial', True, 20, OSError), (b'invalid', False, 20, ValueError), (b'over-limit', False, 2, module.Halt)):
            with self.subTest(payload=payload):
                limited = {**LOCK, 'caps': {**CAPS, 'metadata_each': cap}}
                path = self.here / 'ledger.md'
                path.unlink(missing_ok=True)
                ledger = self.ledger(lock=limited)
                url = LOCK['artifacts'][0]['api']
                with mock.patch.object(module, 'open_public') as opener:
                    opener.return_value.open.return_value = Response(url, payload, fail_after=fail_after)
                    with self.assertRaises(error):
                        module.metadata(url, limited, ledger.budget, ledger=ledger)
                count = min(len(payload), cap + 1)
                self.assertEqual(ledger.record['network']['counts']['metadata'], {'attempts': 1, 'successes': 0, 'bytes': count})
                self.assertEqual(ledger.budget['metadata'], 7666339 + count)

    def test_route_and_request_count_block_before_socket(self):
        ledger = self.ledger()
        with self.assertRaisesRegex(module.Halt, 'network-route'):
            module.metadata('https://evil.example/', LOCK, ledger.budget, ledger=ledger)
        url = LOCK['artifacts'][0]['api']
        ledger.begin('metadata', url)
        with self.assertRaisesRegex(module.Halt, 'network-request-cap'):
            module.metadata(url, LOCK, ledger.budget, ledger=ledger)
        with self.assertRaisesRegex(module.Halt, 'network-route'):
            module.advisory_query('PyPI', 'protobuf', '7.36.2', LOCK, ledger.budget, ledger=ledger)
        module.open_public.assert_not_called()

    def test_audit_excludes_cli_protobuf_and_advisory_before_socket(self):
        ledger = self.ledger('assets')
        for item in LOCK['artifacts'][3:]:
            for kind, url in [('metadata', item['api']), ('artifact', item['url'])]:
                with self.assertRaisesRegex(module.Halt, 'network-route'):
                    ledger.begin(kind, url)
        with self.assertRaisesRegex(module.Halt, 'network-route'):
            module.advisory_query('PyPI', 'protobuf', '7.36.2', LOCK, ledger.budget, ledger=ledger)
        self.assertEqual(ledger.budget['advisory_requests'], 1)
        self.assertEqual(ledger.budget['advisory_bytes'], 2)
        module.open_public.assert_not_called()

    def test_network_redirects_remain_per_artifact_and_proxy_disabled(self):
        for rule in LOCK['network']:
            policy = module.RedirectPolicy(rule)
            error = 'redirect-count' if rule['redirect_hops'] == 0 else 'redirect-host'
            with self.assertRaisesRegex(module.Halt, error):
                policy.redirect_request(None, None, 302, '', {}, 'https://evil.example/a')
        for url in ('http://pypi.org/a', 'https://a:b@pypi.org/a', 'https://pypi.org:8443/a', 'https://pypi.org/a#x'):
            with self.assertRaises(module.Halt):
                module.safe_https(url)
        rule = next(r for r in LOCK['network'] if r['kind'] == 'artifact')
        with mock.patch.object(module.urllib.request, 'ProxyHandler') as proxy, mock.patch.object(module.urllib.request, 'build_opener'):
            # Access original function from its code, not patched open_public.
            original = next(n for n in __import__('ast').parse(SOURCE.read_text()).body if isinstance(n, __import__('ast').FunctionDef) and n.name == 'open_public')
            namespace = dict(module.__dict__)
            exec(compile(__import__('ast').Module(body=[original], type_ignores=[]), str(SOURCE), 'exec'), namespace)
            namespace['open_public'](rule)
            proxy.assert_called_once_with({})

    def test_cleanup_failure_is_terminal_and_preserves_wheel(self):
        wheel = self.recover()
        with mock.patch.object(module, 'preflight', side_effect=module.Halt('synthetic-preflight')), \
                mock.patch.object(module, 'cleanup_quarantine', side_effect=OSError('synthetic-cleanup')):
            with self.assertRaisesRegex(module.Halt, 'quarantine-cleanup-failed'):
                module.asset_evidence(LOCK)
        result = module.read_result(module.FINAL_RESULT, CAPS['final_result'])
        self.assertEqual(result['state'], 'terminal-cleanup-failed')
        self.assertTrue(Path(wheel['quarantine']).exists())

    def test_first_result_write_failure_still_cleans_claimed_wheel(self):
        wheel = self.recover()
        real_write = module.write_result
        calls = []
        def write_then_fail(*args, **kwargs):
            real_write(*args, **kwargs)
            calls.append(1)
            if len(calls) == 1:
                raise OSError('completion unknown')
        with mock.patch.object(module, 'write_result', side_effect=write_then_fail):
            with self.assertRaises(OSError):
                module.asset_evidence(LOCK)
        self.assertFalse(Path(wheel['quarantine']).parent.exists())
        self.assertEqual(module.read_result(module.FINAL_RESULT, CAPS['final_result'])['state'], 'terminal-failed')
        module.open_public.assert_not_called()

    def test_assets_stage_keeps_network_counts_separate(self):
        wheel = self.recover()
        def synthetic_inspection(lock, quarantine, ledger, deadline):
            for item in lock['artifacts'][2:3]:
                _, entry = ledger.begin('artifact', item['url'])
                ledger.consume(entry, b'x')
                ledger.finish(entry)
            return {'synthetic': True, 'transfers': []}
        with mock.patch.object(module, 'preflight', return_value={'synthetic': True}), \
                mock.patch.object(module, 'verify_publisher'), \
                mock.patch.object(module, 'inspect_assets', side_effect=synthetic_inspection):
            result = module.asset_evidence(LOCK)
        self.assertEqual(result['historical']['artifact_gets'], 2)
        self.assertEqual(result['wheel_recovery_network']['counts']['artifact']['successes'], 1)
        self.assertEqual(result['network']['counts']['artifact']['successes'], 1)
        self.assertFalse(Path(wheel['quarantine']).parent.exists())

    def test_native_abi_check_is_read_only_and_rejects_drift(self):
        for key, value, error in (('flavor', 1, 'sampler-abi-drift'), ('resource_header_sha256', '0' * 64, 'sampler-header-drift')):
            with self.assertRaisesRegex(module.Halt, error):
                module.check_host({**LOCK, 'host_abi': {**LOCK['host_abi'], key: value}})

    def test_mutated_in_memory_lock_cannot_bypass_reviewed_bytes(self):
        changed = copy.deepcopy(LOCK)
        changed['network'][0]['url'] = 'https://evil.example/'
        self.receipts()
        with self.assertRaisesRegex(module.Halt, 'stage-lock-drift'):
            module.wheel_recovery(changed)
        module.open_public.assert_not_called()

    def test_test_file_drift_invalidates_technical_and_execution_receipts(self):
        self.recover()
        module.reviewed_gate('assets')
        module.reviewed_gate('wheel-recovery')
        tests = self.here / 'tests/test_inspection.py'
        tests.write_bytes(tests.read_bytes() + b'\n# synthetic drift\n')
        for stage in ('wheel-recovery', 'assets'):
            with self.assertRaisesRegex(module.Halt, 'technical-review-required'):
                module.reviewed_gate(stage)
        self.assertFalse(module.FINAL_RESULT.exists())
        module.open_public.assert_not_called()

    def test_exclusive_result_collision_never_overwrites_foreign_file(self):
        self.receipts()
        real_scope = module.stage_scope
        def collide(lock, path):
            real_scope(lock, path)
            path.write_text('foreign result')
        with mock.patch.object(module, 'stage_scope', side_effect=collide):
            with self.assertRaisesRegex(module.Halt, 'result-publication-failed'):
                module.wheel_recovery(LOCK)
        self.assertEqual(module.WHEEL_RESULT.read_text(), 'foreign result')
        module.open_public.assert_not_called()

    def test_result_replacement_blocks_request_persistence(self):
        ledger = self.ledger()
        replacement = self.here / 'other'
        replacement.write_text('foreign result')
        os.replace(replacement, ledger.path)
        with self.assertRaisesRegex(module.Halt, 'result-claim-drift'):
            module.metadata(LOCK['artifacts'][0]['api'], LOCK, ledger.budget, ledger=ledger)
        self.assertEqual(ledger.path.read_text(), 'foreign result')
        module.open_public.assert_not_called()

    def test_wheel_final_publication_failure_removes_retained_wheel(self):
        self.receipts()
        self.active_result = module.WHEEL_RESULT
        real_write = module.write_result
        def fail_final(path, record, *args, **kwargs):
            if record['state'] == 'wheel-recovery-review-pending':
                raise OSError('final write failed')
            return real_write(path, record, *args, **kwargs)
        with mock.patch.object(module, 'write_result', side_effect=fail_final), mock.patch.object(module, 'open_public') as opener:
            opener.return_value.open.side_effect = self.transport
            with self.assertRaisesRegex(module.Halt, 'result-publication-failed'):
                module.wheel_recovery(LOCK)
        self.assertFalse(list(module.SCRATCH_ROOT.glob('.t2t3-duplicate-audit-v1-quarantine-*')))
        self.assertEqual(module.read_result(module.WHEEL_RESULT, CAPS['final_result'])['state'], 'started-one-shot')


    def test_worker_traceback_tail_and_phase_survive_terminal_record(self):
        wheel = self.recover()
        stderr = b"prefix" * 6000 + b"\nWORKER_PHASE:decoder-import-started\nImportError: synthetic native import failure\n"
        detail = module.worker_diagnostic(3, b"", stderr, LOCK)
        self.assertIn("ImportError: synthetic native import failure", detail['stderr_tail'])
        self.assertEqual(detail['phase'], 'decoder-import-started')
        self.assertLessEqual(len(detail['stderr_tail'].encode()), 16384)
        self.assertEqual(detail['stderr_bytes'], len(stderr))
        with mock.patch.object(module, 'preflight', return_value={'synthetic': True}), mock.patch.object(module, 'verify_publisher'), \
                mock.patch.object(module, 'inspect_assets', side_effect=module.WorkerFailure(detail)):
            with self.assertRaises(module.WorkerFailure):
                module.asset_evidence(LOCK)
        record = module.read_result(module.FINAL_RESULT, CAPS['final_result'])
        self.assertEqual(record['worker_diagnostic'], detail)
        self.assertFalse(Path(wheel['quarantine']).parent.exists())

    @unittest.skipUnless(BOUNDARY_ONLY, "dedicated production sandbox supervisor")
    def test_real_sandbox_receipt_gate_and_failure_tail(self):
        self.recover()
        real_popen = subprocess.Popen
        sampler_errors = tempfile.TemporaryFile(dir=TEST_ROOT)
        self.addCleanup(sampler_errors.close)
        def with_sampler_errors(command, **kwargs):
            if '--sampler' in command:
                kwargs['stderr'] = sampler_errors
            return real_popen(command, **kwargs)
        patcher = mock.patch.object(module.subprocess, 'Popen', side_effect=with_sampler_errors)
        patcher.start()
        self.addCleanup(patcher.stop)
        # Synthetic host paths are harmless for static checks, but the
        # production profile imports the host's exact dyld bootstrap rules.
        host_profile = Path('/System/Library/Sandbox/Profiles/dyld-support.sb')
        LOCK['inputs']['dyld_profile'] = str(host_profile)
        LOCK['inputs']['dyld_profile_sha256'] = sha(host_profile.read_bytes())
        raw = (json.dumps(LOCK, indent=2) + '\n').encode()
        old_hash = module.LOCKS_SHA256
        module.LOCKS.write_bytes(raw)
        SOURCE.write_text(SOURCE.read_text().replace(old_hash, sha(raw)))
        module.LOCKS_SHA256 = sha(raw)
        self.bindings = module.input_bindings(self.root, SOURCE, module.LOCKS)
        self.receipts(assets=True)
        for valid in (True, False):
            if not valid:
                self.plan.write_text('synthetic receipt revoked\n')
            with tempfile.TemporaryDirectory(prefix='.t2t3-duplicate-audit-v1-scratch-', dir=module.SCRATCH_ROOT) as name:
                scratch = Path(name)
                (scratch / 'LOCKS.json').write_bytes(module.LOCKS.read_bytes())
                if valid:
                    try:
                        result = self.real_supervisor(scratch, LOCK, ['gate-probe', str(scratch), str(scratch / 'LOCKS.json')])
                    except Exception:
                        sampler_errors.seek(0)
                        print('SAMPLER DIAGNOSTIC:', sampler_errors.read(16384), file=sys.stderr)
                        raise
                    self.assertEqual(json.loads(result)['gate'], 'passed')
                else:
                    with self.assertRaises(module.WorkerFailure) as caught:
                        self.real_supervisor(scratch, LOCK, ['gate-probe', str(scratch), str(scratch / 'LOCKS.json')])
                    self.assertEqual(caught.exception.diagnostic['phase'], 'receipt-gate')
                    self.assertIn('technical-review-required', caught.exception.diagnostic['stderr_tail'])


    def test_missing_probe_blocks_assets_before_claim(self):
        wheel = self.recover()
        del wheel['decoder_probe']
        with self.assertRaisesRegex(module.Halt, 'wheel-probe-required'):
            module.inherited_budget(LOCK, wheel)
        self.assertFalse(module.FINAL_RESULT.exists())

    def test_wheel_probe_failure_preserves_diagnostic_and_cleans(self):
        self.receipts()
        self.active_result = module.WHEEL_RESULT
        detail = module.worker_diagnostic(3, b'', b'WORKER_PHASE:stream-window-probe-started\nValueError: invalid frame\n', LOCK)
        with mock.patch.object(module, 'open_public') as opener, \
                mock.patch.object(module, 'probe_decoder', side_effect=module.WorkerFailure(detail)):
            opener.return_value.open.side_effect = self.transport
            with self.assertRaises(module.WorkerFailure):
                module.wheel_recovery(LOCK)
        record = module.read_result(module.WHEEL_RESULT, CAPS['final_result'])
        self.assertEqual(record['worker_diagnostic'], detail)
        self.assertEqual(record['network']['counts']['artifact']['attempts'], 1)
        self.assertFalse(list(module.SCRATCH_ROOT.glob('.t2t3-duplicate-audit-v1-quarantine-*')))

    @unittest.skipUnless(BOUNDARY_ONLY, "dedicated production sandbox supervisor")
    def test_real_sandbox_probe_success_import_and_decode_failures(self):
        # Synthetic Python-only stand-in: proves the worker boundary and
        # exception path, not actual native Zstandard compatibility.
        for outcome in ('passed', 'import-failed', 'decode-failed'):
            init = "raise ImportError('synthetic native import failure')\n" if outcome == 'import-failed' else """import sys, types, io
from pathlib import Path
__version__ = '0.25.0'
backend = 'cext'
sys.modules['zstandard.backend_c'] = types.SimpleNamespace(__file__=str(Path(__file__).parent / 'backend_c.cpython-39-darwin.so'))
class ZstdError(Exception): pass
def get_frame_parameters(data): return types.SimpleNamespace(window_size=262144)
class ZstdCompressor:
    def compress(self, plain): return plain
class ZstdDecompressor:
    def __init__(self, **kw): self.limit = kw['max_window_size']
    def stream_reader(self, source):
        DECODE_BODY
        if self.limit == 65536: raise ZstdError('Frame requires too much memory for decoding')
        return source
""".replace('DECODE_BODY', "raise ValueError('synthetic bounded decode failure')" if outcome == 'decode-failed' else 'pass')
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, 'w') as archive:
                archive.writestr('zstandard/__init__.py', init)
                for path in LOCK['decoder_native']:
                    archive.writestr(path, b'synthetic-native-placeholder')
            # ZIP's end directory must remain discoverable at the end.
            padding = LOCK['artifacts'][0]['bytes'] - len(stream.getvalue())
            wheel_bytes = b' ' * padding + stream.getvalue()
            LOCK['artifacts'][0]['sha256'] = sha(wheel_bytes)
            LOCK['decoder_native'] = {path: sha(b'synthetic-native-placeholder') for path in LOCK['decoder_native']}
            host_profile = Path('/System/Library/Sandbox/Profiles/dyld-support.sb')
            LOCK['inputs']['dyld_profile'] = str(host_profile)
            LOCK['inputs']['dyld_profile_sha256'] = sha(host_profile.read_bytes())
            raw = (json.dumps(LOCK, indent=2) + '\n').encode()
            SOURCE.write_text(SOURCE.read_text().replace(module.LOCKS_SHA256, sha(raw)))
            module.LOCKS.write_bytes(raw)
            module.LOCKS_SHA256 = sha(raw)
            self.bindings = module.input_bindings(self.root, SOURCE, module.LOCKS)
            self.receipts()
            processes = []
            real_popen = subprocess.Popen
            def track(command, **kwargs):
                proc = real_popen(command, **kwargs)
                processes.append(proc)
                return proc
            with tempfile.TemporaryDirectory(prefix='.t2t3-duplicate-audit-v1-scratch-', dir=module.SCRATCH_ROOT) as name:
                scratch = Path(name)
                wheel = scratch / LOCK['artifacts'][0]['name']
                wheel.write_bytes(wheel_bytes)
                module.prepare_worker_wheel(wheel, scratch, LOCK)
                local_lock = scratch / 'LOCKS.json'
                local_lock.write_bytes(raw)
                with mock.patch.object(module.subprocess, 'Popen', side_effect=track):
                    args = ['decoder-probe', str(scratch), str(local_lock), str(wheel)]
                    if outcome == 'passed':
                        self.assertEqual(json.loads(self.real_supervisor(scratch, LOCK, args))['state'], 'passed')
                    else:
                        with self.assertRaises(module.WorkerFailure) as caught:
                            self.real_supervisor(scratch, LOCK, args)
                        diagnostic = caught.exception.diagnostic
                        self.assertEqual(diagnostic['phase'], 'decoder-import-started' if outcome == 'import-failed' else 'stream-window-probe-started')
                        self.assertIn('ImportError:' if outcome == 'import-failed' else 'ValueError:', diagnostic['stderr_tail'])
                self.assertEqual(len(processes), 2)
                for proc in processes:
                    self.assertIsNotNone(proc.returncode)
                    with self.assertRaises(ProcessLookupError):
                        os.killpg(proc.pid, 0)
            self.assertFalse(scratch.exists())



    def test_pre_request_exit_has_dedicated_error_without_sending(self):
        proc = mock.Mock(pid=123)
        proc.poll.return_value = None
        proc.wait.return_value = 0
        sampler = mock.Mock()
        sampler.poll.return_value = None
        with mock.patch.object(module.os, 'getpgid', side_effect=ProcessLookupError), \
                mock.patch.object(module, 'write_frame') as write:
            with self.assertRaisesRegex(module.Halt, '^rss-worker-exited-before-request$'):
                module.sample_worker(proc, sampler, 1, None, LOCK, time.monotonic()+1)
            write.assert_not_called()
            proc.wait.side_effect = subprocess.TimeoutExpired('synthetic', .005)
            with self.assertRaisesRegex(module.Halt, '^rss-identity$'):
                module.sample_worker(proc, sampler, 1, None, LOCK, time.monotonic()+1)
            write.assert_not_called()

    @unittest.skipUnless(BOUNDARY_ONLY, "dedicated production sandbox supervisor")
    def test_sampler_errors_fail_closed_when_worker_simultaneously_exits(self):
        self.recover()
        host_profile = Path('/System/Library/Sandbox/Profiles/dyld-support.sb')
        LOCK['inputs']['dyld_profile'] = str(host_profile)
        LOCK['inputs']['dyld_profile_sha256'] = sha(host_profile.read_bytes())
        raw = (json.dumps(LOCK, indent=2)+'\n').encode()
        SOURCE.write_text(SOURCE.read_text().replace(module.LOCKS_SHA256, sha(raw)))
        module.LOCKS.write_bytes(raw)
        module.LOCKS_SHA256 = sha(raw)
        self.bindings = module.input_bindings(self.root, SOURCE, module.LOCKS)
        self.receipts(assets=True)
        real_sample = module.sample_worker
        real_popen = subprocess.Popen
        for error in ('rss-identity', 'sampler-response-eof', 'sampler-exited'):
            processes, sequences = [], []
            def track(command, **kwargs):
                proc = real_popen(command, **kwargs)
                processes.append(proc)
                return proc
            def sample(proc, sampler, sequence, bound_start, lock, deadline):
                sequences.append(sequence)
                if sequence == 1:
                    return real_sample(proc, sampler, sequence, bound_start, lock, deadline)
                # Complete a real sample request, then feed a wrong sequence
                # through the actual response validator as the worker exits.
                actual = real_sample(proc, sampler, sequence, bound_start, lock, deadline)
                proc.kill()
                proc.wait(timeout=1)
                response = json.dumps({'seq':sequence+1,'pid':proc.pid,'pgid':proc.pid,'start':bound_start,'rss':actual[0]}).encode()
                with mock.patch.object(proc, 'poll', return_value=None), \
                        mock.patch.object(module.os, 'getpgid', return_value=proc.pid), \
                        mock.patch.object(module, 'write_frame'), \
                        mock.patch.object(module, 'read_frame', return_value=response,
                                          side_effect=module.Halt('sampler-response-eof') if error == 'sampler-response-eof' else None), \
                        mock.patch.object(sampler, 'poll', side_effect=[None, 1] if error == 'sampler-exited' else [None, None]):
                    return real_sample(proc, sampler, sequence, bound_start, lock, deadline)
            with tempfile.TemporaryDirectory(prefix='.t2t3-duplicate-audit-v1-scratch-', dir=module.SCRATCH_ROOT) as name:
                scratch = Path(name)
                (scratch/'LOCKS.json').write_bytes(raw)
                with mock.patch.object(module.subprocess, 'Popen', side_effect=track), \
                        mock.patch.object(module, 'sample_worker', side_effect=sample):
                    with self.assertRaisesRegex(module.Halt, '^'+error+'$'):
                        self.real_supervisor(scratch, LOCK, ['gate-probe', str(scratch), str(scratch/'LOCKS.json')])
                self.assertEqual(sequences, [1, 2])
                self.assertEqual(len(processes), 2)
                for proc in processes:
                    self.assertIsNotNone(proc.returncode)
                    with self.assertRaises(ProcessLookupError):
                        os.killpg(proc.pid, 0)
            self.assertFalse(scratch.exists())



    def test_128mib_window_is_bytes_and_stream_reader_is_bounded(self):
        api = mock.Mock()
        api.ZstdDecompressor.return_value.stream_reader.return_value = contextlib.nullcontext(io.BytesIO(b'test'))
        size, digest = module.stream_probe(api, b'frame', LOCK['caps']['zstd_window_bytes'], 4)
        api.ZstdDecompressor.assert_called_once_with(max_window_size=134217728)
        self.assertEqual((size, digest), (4, sha(b'test')))
        api.ZstdDecompressor.return_value.stream_reader.return_value = contextlib.nullcontext(io.BytesIO(b'too-long'))
        with self.assertRaisesRegex(module.Halt, 'probe-plain-cap'):
            module.stream_probe(api, b'frame', 134217728, 4)

    def test_duplicate_audit_identity_matrix_and_ordinary_rejection(self):
        cases = [
            ([('x', b'a', 'file', ''), ('x', b'a', 'file', '')], True),
            ([('x', b'a', 'file', ''), ('x', b'b', 'file', '')], False),
            ([('x', b'', 'dir', ''), ('x', b'', 'dir', '')], True),
            ([('x', b'', 'link', 'a'), ('x', b'', 'link', 'a')], True),
            ([('x', b'', 'link', 'a'), ('x', b'', 'link', 'b')], False),
            ([('x', b'', 'dir', ''), ('x', b'a', 'file', '')], False),
            ([('x/', b'', 'file', ''), ('x', b'', 'file', '')], True),
        ]
        for members, same in cases:
            with self.subTest(members=members):
                raw = tar_bytes(members)
                with self.assertRaisesRegex(module.Halt, 'tar-duplicate'):
                    module.scan_tar(io.BytesIO(raw), CAPS)
                audit = module.scan_tar(io.BytesIO(raw), CAPS, duplicate_audit=True)
                self.assertEqual(audit['qualification'], 'not-qualified')
                self.assertEqual((audit['members'], audit['unique_paths'], audit['duplicate_count']), (2, 1, 1))
                duplicate = audit['duplicates'][0]
                self.assertEqual(duplicate['canonical_path'], 'x')
                self.assertEqual(duplicate['same_manifest_identity'], same)
                self.assertEqual((duplicate['first']['member_index'], duplicate['current']['member_index']), (1, 2))
                if members[0][0] == 'x/':
                    self.assertEqual(duplicate['first']['raw_path'], 'x/')
                    self.assertEqual(duplicate['current']['raw_path'], 'x')
                self.assertNotIn('manifest', audit)
                self.assertNotIn('extracted', audit)

    def test_audit_keeps_first_identity_and_scans_all_occurrences(self):
        raw = tar_bytes([('x', value, 'file', '') for value in (b'a', b'b', b'a')])
        audit = module.scan_tar(io.BytesIO(raw), CAPS, duplicate_audit=True)
        self.assertEqual([x['same_manifest_identity'] for x in audit['duplicates']], [False, True])
        self.assertEqual([x['first']['member_index'] for x in audit['duplicates']], [1, 1])
        self.assertEqual([x['current']['member_index'] for x in audit['duplicates']], [2, 3])
        self.assertEqual(audit['expanded'], len(raw))

    def test_audit_no_capture_projection_or_native_extraction(self):
        raw = tar_bytes([('python/PYTHON.json', b'invalid json', 'file', ''),
                         ('LICENSE', b'license', 'file', ''),
                         ('python/install/bin/python', next(iter(module.MACHO)) + b'x', 'file', '')])
        before = sorted(self.root.rglob('*'))
        audit = module.scan_tar(io.BytesIO(raw), CAPS, full=True, duplicate_audit=True)
        self.assertEqual(audit['members'], 3)
        self.assertEqual(sorted(self.root.rglob('*')), before)
        for kwargs in ({'prefix':'python/'}, {'capture':{'LICENSE':1}}, {'extract_root':self.root},
                       {'detect_native':True}, {'slot_mode':True}):
            with self.assertRaisesRegex(module.Halt, 'audit-read-only'):
                module.scan_tar(io.BytesIO(raw), CAPS, duplicate_audit=True, **kwargs)

    def test_audit_retains_path_type_truncation_and_budget_rejection(self):
        raw = tar_bytes([('x', b'a', 'file', ''), ('x', b'a', 'file', '')])
        for caps, error in (({**CAPS, 'final_result':1}, 'audit-output-cap'),
                            ({**CAPS, 'decoder_members':1}, 'tar-member-count'),
                            ({**CAPS, 'decoder_expanded':512}, 'expanded-cap')):
            with self.assertRaises(module.Halt):
                module.scan_tar(io.BytesIO(raw), caps, duplicate_audit=True)
        for name, target in (('../x', ''), ('/x', ''), ('x', '../escape')):
            with self.assertRaises(module.Halt):
                module.scan_tar(io.BytesIO(tar_bytes([(name, b'', 'link', target)])), CAPS, duplicate_audit=True)
        with self.assertRaises(module.Halt):
            module.scan_tar(io.BytesIO(raw[:700]), CAPS, duplicate_audit=True)
        unsafe = bytearray(raw)
        unsafe[156] = ord('6')
        unsafe[148:156] = b'        '
        unsafe[148:156] = ('%06o\0 ' % sum(unsafe[:512])).encode()
        with self.assertRaisesRegex(module.Halt, 'tar-unsafe-type'):
            module.scan_tar(io.BytesIO(unsafe), CAPS, duplicate_audit=True)

    def test_audit_worker_and_assets_success_stay_read_only_not_qualified(self):
        wheel = self.recover()
        raw = tar_bytes([('python/install/bin/python', b'a', 'file', ''),
                         ('python/install/bin/python', b'b', 'file', '')])
        lock = copy.deepcopy(LOCK)
        lock['artifacts'][2].update(bytes=len(raw), sha256=sha(raw))
        api = mock.Mock()
        api.get_frame_parameters.return_value.window_size = 128 << 20
        api.ZstdDecompressor.return_value.stream_reader.return_value = contextlib.nullcontext(io.BytesIO(raw))
        requested = []
        def fetch(item, path, *args, **kwargs):
            requested.append(item['id'])
            path.write_bytes(raw)
            return {k:item[k] for k in ('name','bytes','sha256','url')}
        def worker(scratch, lock, args, **kwargs):
            (scratch/'worker-result.json').touch()
            with mock.patch.object(module, 'import_decoder', return_value=api), contextlib.redirect_stderr(io.StringIO()):
                return json.dumps(self.synthetic_decode(scratch, lock, Path(args[3]), Path(args[4])))
        with mock.patch.object(module, 'fetch_once', side_effect=fetch), \
                mock.patch.object(module, 'prepare_worker_wheel'), \
                mock.patch.object(module, 'supervised_worker', side_effect=worker), \
                mock.patch.object(module, 'inspect_native', side_effect=AssertionError('audit native inspection forbidden')), \
                mock.patch.object(module, 'compare_projection', side_effect=AssertionError('audit projection forbidden')):
            result = module.inspect_assets(lock, Path(wheel['quarantine']), self.ledger('assets'), time.monotonic()+10)
        audit = result['python_duplicate_audit']
        self.assertEqual(audit['qualification'], 'not-qualified')
        self.assertEqual(audit['duplicate_count'], 1)
        self.assertFalse(audit['duplicates'][0]['same_manifest_identity'])
        self.assertEqual(requested, ['python_full'])
        self.assertFalse(list(module.SCRATCH_ROOT.glob('.t2t3-duplicate-audit-v1-scratch-*')))
        module.open_public.assert_not_called()

    def test_archive_frame_window_is_rejected_before_stream_decode(self):
        path = self.root/'synthetic.zst'
        path.write_bytes(b'x'*18)
        api = mock.Mock()
        for window, accepted in ((0, False), (64<<20, False), (128<<20, True), ((128<<20)+1, False)):
            api.get_frame_parameters.return_value.window_size = window
            with contextlib.redirect_stderr(io.StringIO()):
                if accepted:
                    self.assertEqual(module.archive_window(api, path, LOCK), window)
                else:
                    with self.assertRaisesRegex(module.Halt, 'archive-window-drift-or-over-limit'):
                        module.archive_window(api, path, LOCK)
            api.ZstdDecompressor.assert_not_called()

    def test_python_decode_failure_prevents_cli_and_protobuf_get(self):
        wheel_record = self.recover()
        requested = []
        def fetch(item, path, lock, budget, deadline, **kwargs):
            requested.append(item['id'])
            path.write_bytes(b'synthetic-archive')
            return {'synthetic':True}
        ledger = self.ledger(phase='assets')
        with mock.patch.object(module, 'fetch_once', side_effect=fetch), \
                mock.patch.object(module, 'prepare_worker_wheel'), \
                mock.patch.object(module, 'supervised_worker', side_effect=module.Halt('synthetic-python-decode-failure')):
            with self.assertRaisesRegex(module.Halt, 'synthetic-python-decode-failure'):
                module.inspect_assets(LOCK, Path(wheel_record['quarantine']), ledger, time.monotonic()+10)
        self.assertEqual(requested, ['python_full'])
        self.assertFalse(list(module.SCRATCH_ROOT.glob('.t2t3-duplicate-audit-v1-scratch-*')))


if __name__ == '__main__':
    if BOUNDARY_ONLY:
        with mock.patch('socket.create_connection', side_effect=AssertionError('boundary parent network forbidden')), \
                mock.patch('urllib.request.urlopen', side_effect=AssertionError('boundary parent network forbidden')):
            unittest.main(argv=[sys.argv[0], 'InspectionTests.test_real_sandbox_receipt_gate_and_failure_tail', 'InspectionTests.test_real_sandbox_probe_success_import_and_decode_failures', 'InspectionTests.test_sampler_errors_fail_closed_when_worker_simultaneously_exits'], verbosity=2)
    else:
        unittest.main(argv=[sys.argv[0]], verbosity=2)
