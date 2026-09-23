"""Offline negative tests for bounded acquisition and archive parsing."""

import hashlib
import io
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import inspect_artifacts as target


class Response:
    def __init__(self, body, url="https://files.pythonhosted.org/pkg.whl", status=200):
        self.body = io.BytesIO(body)
        self.url = url
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.body.close()

    def geturl(self):
        return self.url

    def read(self, amount):
        return self.body.read(amount)


def artifact(body):
    return {
        "name": "pkg.whl", "size": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "url": "https://files.pythonhosted.org/pkg.whl", "source": "nexus",
    }


def make_tar(path, entries):
    with tarfile.open(path, "w:gz") as archive:
        for name, kind, body in entries:
            info = tarfile.TarInfo(name)
            if kind == "file":
                info.size = len(body)
                archive.addfile(info, io.BytesIO(body))
            elif kind == "link":
                info.type = tarfile.SYMTYPE
                info.linkname = body
                archive.addfile(info)
            elif kind == "device":
                info.type = tarfile.CHRTYPE
                archive.addfile(info)


class InspectionTests(unittest.TestCase):
    def test_locked_inputs_are_still_exact(self):
        root = Path(__file__).resolve().parents[4]
        target.verify_local_inputs(root)

    def test_https_and_redirect_boundary(self):
        for url in ("http://files.pythonhosted.org/pkg.whl", "https://user:pass@files.pythonhosted.org/pkg.whl", "https://files.pythonhosted.org:444/pkg.whl"):
            with self.assertRaises(target.InspectionError):
                target._parts(url)
        redirect = target.RestrictedRedirect({"release-assets.githubusercontent.com"})
        with self.assertRaisesRegex(target.InspectionError, "redirect-boundary"):
            redirect.redirect_request(target._request("https://github.com/a"), None, 302, "Found", {}, "https://evil.invalid/x")
        self.assertFalse(target.same_public_url("https://a.invalid/one", "https://b.invalid/one"))

    def test_metadata_cap_and_wrong_response(self):
        with self.assertRaisesRegex(target.InspectionError, "metadata-url"):
            target.fetch_metadata("https://evil.invalid/data")
        valid = target.METADATA_URLS["nexus"]
        def too_large(_request, timeout):
            return Response(b"x" * (target.MAX_METADATA + 1), valid)
        with self.assertRaisesRegex(target.InspectionError, "response-cap"):
            target.fetch_metadata(valid, too_large)
        def redirect(_request, timeout):
            return Response(b"{}", "https://evil.invalid/data")
        with self.assertRaisesRegex(target.InspectionError, "metadata-response"):
            target.fetch_metadata(valid, redirect)

    def test_transfer_truncated_extra_and_digest(self):
        expected = artifact(b"abc")
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for body, code in ((b"ab", "artifact-size-mismatch"), (b"abcd", "transfer-size-cap"), (b"abd", "artifact-digest-mismatch")):
                with self.subTest(code=code):
                    with self.assertRaisesRegex(target.InspectionError, code):
                        target.download_one(expected, root, target.TransferBudget(), lambda _request, timeout: Response(body))
                    self.assertFalse((root / "pkg.whl").exists())

    def test_transfer_timeout_retries_once_and_cleans_partial(self):
        expected = artifact(b"abc")
        calls = []
        def open_fn(_request, timeout):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.URLError(socket.timeout("timed out"))
            return Response(b"abc")
        with tempfile.TemporaryDirectory() as name:
            result = target.download_one(expected, Path(name), target.TransferBudget(), open_fn)
            self.assertEqual(result["attempt"], 2)
            self.assertEqual((Path(name) / "pkg.whl").read_bytes(), b"abc")

    def test_http_4xx_does_not_retry(self):
        calls = []
        def open_fn(request, timeout):
            calls.append(1)
            raise urllib.error.HTTPError(request.full_url, 404, "not found", {}, io.BytesIO(b""))
        with tempfile.TemporaryDirectory() as name:
            with self.assertRaisesRegex(target.InspectionError, "http-404"):
                target.download_one(artifact(b"abc"), Path(name), target.TransferBudget(), open_fn)
            self.assertEqual(len(calls), 1)

    def test_http_5xx_retries_once(self):
        calls = []
        def open_fn(request, timeout):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.HTTPError(request.full_url, 503, "unavailable", {}, io.BytesIO(b""))
            return Response(b"abc")
        with tempfile.TemporaryDirectory() as name:
            result = target.download_one(artifact(b"abc"), Path(name), target.TransferBudget(), open_fn)
            self.assertEqual(result["attempt"], 2)

    def test_transfer_total_cap(self):
        with tempfile.TemporaryDirectory() as name:
            budget = target.TransferBudget(transferred=target.MAX_TRANSFER)
            with self.assertRaisesRegex(target.InspectionError, "transfer-size-cap"):
                target.download_one(artifact(b"x"), Path(name), budget, lambda _request, timeout: Response(b"x"))
            self.assertFalse((Path(name) / "pkg.whl").exists())

    def test_path_link_and_duplicate(self):
        for name in ("/abs", "a/../b", "a\\b", ""):
            with self.assertRaisesRegex(target.InspectionError, "archive-path"):
                target.safe_member_name(name, set())
        seen = set()
        target.safe_member_name("a/./b", seen)
        with self.assertRaisesRegex(target.InspectionError, "archive-duplicate"):
            target.safe_member_name("a/b", seen)
        with self.assertRaisesRegex(target.InspectionError, "archive-link"):
            target.safe_link("top/entry", "../../outside")
        target.safe_link("top/entry", "../safe")

    def test_tar_device_and_unsafe_link(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for kind, body, code in (("device", "", "archive-type"), ("link", "../../outside", "archive-link")):
                path = root / "bad.tar.gz"
                make_tar(path, [("top/bad", kind, body)])
                with self.subTest(kind=kind), self.assertRaisesRegex(target.InspectionError, code):
                    target.scan_archive(path, target.ScanBudget(started=target.time.monotonic()), root)

    def test_zip_path_link_bomb_and_member_count(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            path = root / "bad.whl"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("../escape", b"x")
            with self.assertRaisesRegex(target.InspectionError, "archive-path"):
                target.scan_archive(path, target.ScanBudget(started=target.time.monotonic()), root)
            with zipfile.ZipFile(path, "w") as archive:
                entry = zipfile.ZipInfo("link")
                entry.create_system = 3
                entry.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(entry, b"target")
            with self.assertRaisesRegex(target.InspectionError, "archive-type"):
                target.scan_archive(path, target.ScanBudget(started=target.time.monotonic()), root)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("large", b"123456")
            old = target.MAX_MEMBER
            target.MAX_MEMBER = 5
            try:
                with self.assertRaisesRegex(target.InspectionError, "member-size-cap"):
                    target.scan_archive(path, target.ScanBudget(started=target.time.monotonic()), root)
            finally:
                target.MAX_MEMBER = old
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("one", b"1")
                archive.writestr("two", b"2")
            old = target.MAX_ARCHIVE_MEMBERS
            target.MAX_ARCHIVE_MEMBERS = 1
            try:
                with self.assertRaisesRegex(target.InspectionError, "member-count-cap"):
                    target.scan_archive(path, target.ScanBudget(started=target.time.monotonic()), root)
            finally:
                target.MAX_ARCHIVE_MEMBERS = old

    def test_raw_tar_cap_and_unique_macho_paths(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            tar = root / "small.tar.gz"
            make_tar(tar, [("LICENSE", "file", b"MIT")])
            old = target.MAX_ARCHIVE_EXPANDED
            target.MAX_ARCHIVE_EXPANDED = 100
            try:
                with self.assertRaisesRegex(target.InspectionError, "archive-raw-cap"):
                    target.scan_archive(tar, target.ScanBudget(started=target.time.monotonic()), root)
            finally:
                target.MAX_ARCHIVE_EXPANDED = old
            magic = b"\xcf\xfa\xed\xfe" + b"x" * 8
            budget = target.ScanBudget(started=target.time.monotonic())
            paths = []
            for filename in ("first.whl", "second.whl"):
                wheel = root / filename
                with zipfile.ZipFile(wheel, "w") as archive:
                    archive.writestr("native.so", magic)
                result = target.scan_archive(wheel, budget, root)
                paths.append(result["macho"][0]["scratch"])
            self.assertNotEqual(*paths)
            self.assertTrue(all(Path(path).read_bytes() == magic for path in paths))

    def test_static_tool_timeout(self):
        def timeout(*_args, **_kwargs):
            raise subprocess.TimeoutExpired(["lipo"], 10)
        with self.assertRaisesRegex(target.InspectionError, "static-tool-timeout"):
            target.run_static_tool(["lipo", "-archs", "fake"], timeout)

    def test_scratch_cleanup_after_failure(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            def fail(scratch):
                (scratch / "partial").write_bytes(b"partial")
                raise target.InspectionError("deliberate-failure")
            with self.assertRaisesRegex(target.InspectionError, "deliberate-failure"):
                target.run_in_scratch(root, fail)
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
