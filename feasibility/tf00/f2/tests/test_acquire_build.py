from __future__ import annotations

import io
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from acquire_build import (
    BuildUnitError,
    NoRedirectHandler,
    download_exact,
    extract_safe,
    normalized_member_name,
    run_command,
    safe_environment,
    version_command,
    write_observation,
)


def write_archive(path: Path, members):
    with tarfile.open(path, "w:gz") as archive:
        for name, kind, data in members:
            info = tarfile.TarInfo(name)
            if kind == "file":
                payload = data.encode("utf-8")
                info.size = len(payload)
                info.mode = 0o755 if name.endswith("configure") else 0o644
                archive.addfile(info, io.BytesIO(payload))
            elif kind == "dir":
                info.type = tarfile.DIRTYPE
                archive.addfile(info)
            elif kind == "symlink":
                info.type = tarfile.SYMTYPE
                info.linkname = data
                archive.addfile(info)
            elif kind == "fifo":
                info.type = tarfile.FIFOTYPE
                archive.addfile(info)
            else:
                raise AssertionError(kind)


class ArchiveSafetyTests(unittest.TestCase):
    def test_valid_archive_extracts_regular_tree(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "source.tar.gz"
            write_archive(
                archive,
                (
                    ("postgresql-18.6", "dir", ""),
                    ("postgresql-18.6/configure", "file", "#!/bin/sh\n"),
                    ("postgresql-18.6/src/file.c", "file", "int main(void) { return 0; }\n"),
                ),
            )
            source = extract_safe(archive, root / "output")
            self.assertTrue((source / "configure").is_file())
            self.assertFalse((source / "configure").is_symlink())

    def test_path_traversal_and_wrong_root_fail(self):
        for name in ("../escape", "/absolute", "other-root/file", "postgresql-18.6/../escape"):
            with self.assertRaises(BuildUnitError, msg=name):
                normalized_member_name(name)

    def test_symlink_member_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "source.tar.gz"
            write_archive(
                archive,
                (
                    ("postgresql-18.6", "dir", ""),
                    ("postgresql-18.6/link", "symlink", "/tmp/escape"),
                ),
            )
            with self.assertRaises(BuildUnitError):
                extract_safe(archive, root / "output")

    def test_special_member_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "source.tar.gz"
            write_archive(
                archive,
                (
                    ("postgresql-18.6", "dir", ""),
                    ("postgresql-18.6/pipe", "fifo", ""),
                ),
            )
            with self.assertRaises(BuildUnitError):
                extract_safe(archive, root / "output")

    def test_duplicate_normalized_path_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / "source.tar.gz"
            write_archive(
                archive,
                (
                    ("postgresql-18.6", "dir", ""),
                    ("postgresql-18.6/file", "file", "one"),
                    ("postgresql-18.6/file", "file", "two"),
                ),
            )
            with self.assertRaises(BuildUnitError):
                extract_safe(archive, root / "output")


class ExecutionBoundaryTests(unittest.TestCase):
    def test_redirect_handler_never_creates_redirect_request(self):
        handler = NoRedirectHandler()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://example.test"))

    def test_only_three_version_commands_are_constructed(self):
        for name in ("postgres", "initdb", "psql"):
            command = version_command(Path("/task/install/bin") / name)
            self.assertEqual(command[1:], ("--version",))
        with self.assertRaises(BuildUnitError):
            version_command(Path("/task/install/bin/pg_ctl"))

    def test_minimal_environment_contains_no_home_or_credentials(self):
        with tempfile.TemporaryDirectory() as temporary:
            env = safe_environment(Path(temporary))
        self.assertEqual(set(env), {"PATH", "LANG", "LC_ALL", "TMPDIR"})
        self.assertNotIn("HOME", env)

    def test_download_rejects_wrong_content_length_without_network(self):
        class Response:
            status = 200
            headers = {"Content-Length": "1"}

            def geturl(self):
                return "https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz"

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self, _size):
                return b"x"

        opener = mock.Mock()
        opener.open.return_value = Response()
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "artifact"
            with mock.patch("acquire_build.make_opener", return_value=opener):
                with self.assertRaises(BuildUnitError):
                    download_exact(destination)

    def test_timeout_terminates_process_group_and_leaves_log(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            log = root / "timeout.log"
            with self.assertRaises(BuildUnitError):
                run_command(
                    ("/bin/sh", "-c", "sleep 30 & wait"),
                    root,
                    safe_environment(root),
                    timeout=0.05,
                    log_path=log,
                )
            self.assertTrue(log.is_file())

    def test_observation_write_is_lf_terminated_and_exclusive(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "observation.json"
            write_observation(output, {"schema_version": "test"})
            self.assertEqual(output.read_bytes(), b'{\n  "schema_version": "test"\n}\n')
            with self.assertRaises(BuildUnitError):
                write_observation(output, {"schema_version": "replacement"})


if __name__ == "__main__":
    unittest.main()
