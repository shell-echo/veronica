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
                            "Load command 1\n cmd LC_LOAD_DYLIB\n name /usr/lib/libSystem.B.dylib (offset 24)\n"))
            with mock.patch.object(module, "tool_command", side_effect=lambda *_: next(outputs)):
                result = module.inspect_native([{"file": str(path), "path": "native", "sha256": "a"}], CAPS, module.budget_new())
            self.assertEqual(result[0]["id_paths"], ["@rpath/self.dylib"])
            self.assertEqual(result[0]["load_paths"], ["/usr/lib/libSystem.B.dylib"])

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


if __name__ == "__main__":
    unittest.main()
