"""Offline boundary tests; no package acquisition or decoder import."""

import base64
import hashlib
import importlib.util
import io
import json
import os
import stat
import subprocess
import tarfile
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock


SOURCE = Path(__file__).resolve().parents[1] / "inspect_supplement.py"
SPEC = importlib.util.spec_from_file_location("prebuilt_v2", SOURCE)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)
LOCK = module.load_locks()
CAPS = LOCK["caps"]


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
    def test_lock_and_inputs_are_exact(self):
        module.check_inputs(LOCK)
        self.assertEqual(module.digest_file(module.LOCKS), module.LOCKS_SHA256)

    def test_stage_gate_precedes_network(self):
        with mock.patch.object(module, "verify_publisher", side_effect=AssertionError("network reached")):
            with self.assertRaisesRegex(module.Halt, "technical-review-required"):
                module.decoder_evidence(LOCK)
        self.assertFalse(module.DECODER_RESULT.exists())

    def test_https_and_redirect_boundaries(self):
        for url in ("http://pypi.org/a", "https://user:pass@pypi.org/a", "https://pypi.org:8443/a", "https://pypi.org/a#fragment"):
            with self.assertRaises(module.Halt):
                module.safe_https(url)
        policy = module.RedirectPolicy("github.com", 3, False)
        with self.assertRaisesRegex(module.Halt, "redirect-host"):
            policy.redirect_request(None, None, 302, "", {}, "https://evil.example/a")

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
        self.assertIn("dyld-support.sb", profile)
        for forbidden in ("bsd.sb", "system.sb", "mach-lookup", "system-socket", "network-outbound", "(subpath \"/private/etc\")"):
            self.assertNotIn(forbidden, profile)

    def test_real_offline_canaries_and_rss_reap(self):
        result = module.preflight(LOCK)
        self.assertEqual(result["securityd"], "lookup-denied")
        self.assertEqual(result["fd"], "closed")
        self.assertFalse(list(module.SCRATCH_ROOT.glob(".t2t3-prebuilt-v2-scratch-*")))

    def test_limit_failure_propagates(self):
        with mock.patch.object(module.resource, "setrlimit", side_effect=OSError("denied")):
            with self.assertRaises(OSError):
                module.worker_limits(CAPS)

    def test_metadata_drift_blocks_artifact_get(self):
        bad = {"urls": [{"filename": LOCK["artifacts"][0]["name"], "size": 1,
                         "digests": {"sha256": LOCK["artifacts"][0]["sha256"]},
                         "url": LOCK["artifacts"][0]["url"], "yanked": False}]}
        with mock.patch.object(module, "metadata", return_value=bad), mock.patch.object(module, "fetch_once", side_effect=AssertionError("GET reached")):
            with self.assertRaisesRegex(module.Halt, "publisher-drift"):
                module.verify_publisher(LOCK, "decoder", module.budget_new())

    def test_transfer_size_and_digest_fail_closed(self):
        item = dict(LOCK["artifacts"][0])
        item["bytes"] = 3
        item["sha256"] = hashlib.sha256(b"abc").hexdigest()

        class Response:
            status = 200

            def __init__(self, raw):
                self.stream = io.BytesIO(raw)

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self, amount):
                return self.stream.read(amount)

        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            for raw, should_pass in ((b"abc", True), (b"ab", False), (b"abcd", False), (b"abd", False)):
                dest = Path(root) / "asset"
                with mock.patch.object(module, "open_public") as opener:
                    opener.return_value.open.return_value = Response(raw)
                    if should_pass:
                        self.assertEqual(module.fetch_once(item, dest, LOCK, module.budget_new(), time.monotonic() + 10)["bytes"], 3)
                        dest.unlink()
                    else:
                        with self.assertRaises(module.Halt):
                            module.fetch_once(item, dest, LOCK, module.budget_new(), time.monotonic() + 10)
                        self.assertFalse(dest.exists())

    def test_monitor_identity_failure_and_group_reap(self):
        fake = mock.Mock(returncode=0, stdout=b"999 1 999 100\n")
        with mock.patch.object(module.subprocess, "run", return_value=fake):
            with self.assertRaisesRegex(module.Halt, "rss-identity"):
                module.sample_worker(123)
        with tempfile.TemporaryDirectory(prefix=".t2t3-prebuilt-v2-scratch-", dir=module.SCRATCH_ROOT) as root:
            scratch = Path(root)
            local_lock = scratch / "LOCKS.json"
            local_lock.write_bytes(module.LOCKS.read_bytes())
            spawned = []
            original = subprocess.Popen

            def launch(*args, **kwargs):
                process = original(*args, **kwargs)
                spawned.append(process)
                return process

            with mock.patch.object(module, "sample_worker", side_effect=module.Halt("monitor-failed")), \
                    mock.patch.object(module.subprocess, "Popen", side_effect=launch):
                with self.assertRaisesRegex(module.Halt, "monitor-failed"):
                    module.supervised_worker(scratch, LOCK, ["rss-burn", str(scratch), str(local_lock)])
            self.assertEqual(len(spawned), 1)
            self.assertIsNotNone(spawned[0].poll())

    def test_direct_worker_decode_never_reaches_import(self):
        with mock.patch.object(module, "run_worker", side_effect=AssertionError("worker reached")):
            with self.assertRaisesRegex(module.Halt, "worker-sandbox-required"):
                module.main(["--worker", "decode", "scratch", "lock", "wheel", "archive"])
        with tempfile.TemporaryDirectory() as root:
            scratch = Path(root)
            bad_lock = scratch / "LOCKS.json"
            bad_lock.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(module.Halt, "worker-lock-drift"):
                module.run_worker(["decode", str(scratch), str(bad_lock), "wheel", "archive", "100"])

    def test_assets_requires_separate_decoder_receipt(self):
        with tempfile.TemporaryDirectory() as root:
            plan = Path(root) / "plans/TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_SUCCESSOR.md"
            plan.parent.mkdir()
            plan.write_text("TechnicalCandidateReview=passed; TechnicalCandidateSHA256=" + module.digest_file(SOURCE) +
                            "; TechnicalLocksSHA256=" + module.digest_file(module.LOCKS) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(module.Halt, "decoder-review-required"):
                module.reviewed_gate("assets", root=Path(root), source_path=SOURCE, locks_path=module.LOCKS)

    def test_decoder_review_receipt_binds_exact_result_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            base = Path(root)
            plan = base / "plans/TF00_T2_T3_PREBUILT_RESOURCE_BOUNDARY_SUCCESSOR.md"
            result = base / "feasibility/tf00/t2_t3_prebuilt_supplement_v2/DECODER_RESULT.md"
            plan.parent.mkdir(parents=True)
            result.parent.mkdir(parents=True)
            result.write_text("reviewed bytes\n", encoding="utf-8")
            plan.write_text("TechnicalCandidateReview=passed; TechnicalCandidateSHA256=" + module.digest_file(SOURCE) +
                            "; TechnicalLocksSHA256=" + module.digest_file(module.LOCKS) + "\n" +
                            "DecoderEvidenceReview=passed; DecoderEvidenceResultSHA256=" + module.digest_file(result) + "\n",
                            encoding="utf-8")
            module.reviewed_gate("assets", root=base, source_path=SOURCE, locks_path=module.LOCKS)
            result.write_text("drifted bytes\n", encoding="utf-8")
            with self.assertRaisesRegex(module.Halt, "decoder-review-required"):
                module.reviewed_gate("assets", root=base, source_path=SOURCE, locks_path=module.LOCKS)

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

    def test_slow_sampler_kills_worker_group(self):
        with tempfile.TemporaryDirectory(prefix=".t2t3-prebuilt-v2-scratch-", dir=module.SCRATCH_ROOT) as root:
            scratch = Path(root)
            local_lock = scratch / "LOCKS.json"
            local_lock.write_bytes(module.LOCKS.read_bytes())
            spawned = []
            original = subprocess.Popen

            def launch(*args, **kwargs):
                process = original(*args, **kwargs)
                spawned.append(process)
                return process

            def slow_sample(_):
                time.sleep(0.06)
                return 0

            with mock.patch.object(module, "sample_worker", side_effect=slow_sample), \
                    mock.patch.object(module.subprocess, "Popen", side_effect=launch):
                with self.assertRaisesRegex(module.Halt, "rss-monitor-gap"):
                    module.supervised_worker(scratch, LOCK, ["rss-burn", str(scratch), str(local_lock)])
            self.assertIsNotNone(spawned[0].poll())

    def test_quarantine_cleanup_must_prove_absence(self):
        with tempfile.TemporaryDirectory(dir=module.SCRATCH_ROOT) as root:
            directory = Path(root) / ".t2t3-prebuilt-v2-quarantine-test"
            directory.mkdir(mode=0o700)
            with self.assertRaisesRegex(module.Halt, "cleanup-quarantine-scope"):
                module.cleanup_quarantine(directory)
        directory = Path(tempfile.mkdtemp(prefix=".t2t3-prebuilt-v2-quarantine-", dir=module.SCRATCH_ROOT))
        os.chmod(directory, 0o700)
        try:
            with mock.patch.object(module.shutil, "rmtree", side_effect=OSError("denied")):
                with self.assertRaises(OSError):
                    module.cleanup_quarantine(directory)
            self.assertTrue(directory.exists())
            module.cleanup_quarantine(directory)
            self.assertFalse(directory.exists())
        finally:
            if directory.exists():
                import shutil
                shutil.rmtree(directory)

    def test_all_go_modules_count_against_advisory_cap(self):
        info = "mod github.com/temporalio/cli v1.9.1\n" + "".join(
            "dep example.org/dependency" + str(i) + " v1.0.0\n" for i in range(16))
        budget = module.budget_new()
        budget["advisory_requests"] = 1
        with mock.patch.object(module, "advisory_query", side_effect=AssertionError("partial query")):
            result = module.go_advisory_inventory(info, LOCK, budget)
        self.assertEqual(result["reason"], "request-cap")
        self.assertEqual(len(result["modules"]), 17)

    def test_python_components_cannot_be_silently_closed(self):
        result = module.python_component_inventory({"python_version": "3.12.14", "build_info": {"core": {}, "extensions": {}}},
                                                   [{"name": "pip", "version": "26.2.1", "license_expression": "MIT"}])
        self.assertEqual(result["state"], "not-closed")
        self.assertIn("extensions", result["build_info_keys"])

    def test_advisory_request_cap_precedes_network(self):
        budget = module.budget_new()
        budget["advisory_requests"] = CAPS["advisory_requests"]
        with mock.patch.object(module, "open_public", side_effect=AssertionError("network reached")):
            with self.assertRaisesRegex(module.Halt, "advisory-request-cap"):
                module.advisory_query("PyPI", "protobuf", "7.36.2", LOCK, budget)

    def test_metadata_byte_cap_precedes_json_parse(self):
        class Response:
            status = 200

            def __init__(self, url):
                self.url = url
                self.data = io.BytesIO(b"x" * 12)

            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def geturl(self):
                return self.url

            def read(self, size):
                return self.data.read(size)

        url = LOCK["artifacts"][0]["api"]
        with mock.patch.object(module, "open_public") as opener:
            opener.return_value.open.return_value = Response(url)
            limited = {**LOCK, "caps": {**CAPS, "metadata_each": 10}}
            with self.assertRaisesRegex(module.Halt, "response-size"):
                module.metadata(url, limited, module.budget_new())

    def test_asset_cleanup_failure_is_terminal(self):
        with tempfile.TemporaryDirectory() as root:
            final = Path(root) / "RESULT.md"
            decoder = Path(root) / "DECODER_RESULT.md"
            decoder.write_text("reviewed", encoding="utf-8")
            prior = {"state": "evidence-review-pending", "artifact_gets": 2, "transfers": [{"bytes": 1}, {"bytes": 1}],
                     "budgets": module.budget_new()}
            with mock.patch.object(module, "FINAL_RESULT", final), mock.patch.object(module, "DECODER_RESULT", decoder), \
                    mock.patch.object(module, "reviewed_gate"), mock.patch.object(module, "read_result", return_value=prior), \
                    mock.patch.object(module, "validated_quarantine", return_value=Path(root) / "held" / "wheel"), \
                    mock.patch.object(module, "preflight", return_value={"ok": True}), \
                    mock.patch.object(module, "verify_publisher", side_effect=module.Halt("source-drift")), \
                    mock.patch.object(module, "cleanup_quarantine", side_effect=OSError("denied")):
                with self.assertRaisesRegex(module.Halt, "assets-cleanup-failed"):
                    module.asset_evidence(LOCK)
            self.assertEqual(module.read_result(final, CAPS["final_result"])["state"], "terminal-cleanup-failed")

    def test_archive_phase_deadline(self):
        with self.assertRaisesRegex(module.Halt, "archive-time"):
            module.scan_tar(io.BytesIO(tar_bytes([("x", b"x", "file", "")])), CAPS, deadline=time.monotonic() - 1)

    def test_static_tool_output_and_timeout_caps(self):
        binary = LOCK["static_tools"]["lipo"]["path"]
        with self.assertRaises(module.Halt):
            module.tool_command([binary, "-archs", "/bin/ls"], {**CAPS, "tool_output_each": 1}, module.budget_new())
        with self.assertRaises(module.Halt):
            module.tool_command([binary, "-archs", "/bin/ls"], {**CAPS, "tool_seconds": 0}, module.budget_new())

    def test_record_exclusive_first_write(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "RESULT.md"
            module.write_result(path, {"state": "started"}, 4096, first=True)
            with self.assertRaises(FileExistsError):
                module.write_result(path, {"state": "started"}, 4096, first=True)


if __name__ == "__main__":
    unittest.main()
