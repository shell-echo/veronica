from __future__ import annotations

import io
import os
import sys
import tarfile
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from acquire_build import (
    BuildUnitError,
    ScratchMonitor,
    NoRedirectHandler,
    build_observation,
    checked_output_path,
    download_exact,
    extract_safe,
    normalized_member_name,
    remaining_seconds,
    run_command,
    safe_environment,
    version_command,
    write_observation,
)
from verify_build_unit import verify_binary_versions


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

    def test_nonzero_exit_cleans_background_descendant(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            child_pid = root / "child.pid"
            command = ("/bin/sh", "-c", f"sleep 30 & echo $! > {child_pid}; exit 7")
            with self.assertRaises(BuildUnitError):
                run_command(command, root, safe_environment(root), 5, root / "failure.log")
            pid = int(child_pid.read_text(encoding="utf-8"))
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)

    def test_timeout_kills_term_resistant_descendant(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            child_pid = root / "child.pid"
            script = f"trap '' TERM; echo $$ > {child_pid}; while :; do sleep 1; done"
            command = ("/bin/sh", "-c", f"/bin/sh -c \"{script}\" & wait")
            with self.assertRaises(BuildUnitError):
                run_command(command, root, safe_environment(root), 0.05, root / "timeout.log")
            pid = int(child_pid.read_text(encoding="utf-8"))
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)

    def test_root_is_rejected_before_download_side_effect(self):
        with mock.patch("acquire_build.os.geteuid", return_value=0):
            with mock.patch("acquire_build.download_exact") as download:
                with self.assertRaises(BuildUnitError):
                    build_observation()
                download.assert_not_called()

    def test_scratch_monitor_enforces_aggregate_cap(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "data").write_bytes(b"12345")
            with self.assertRaises(BuildUnitError):
                ScratchMonitor(root, limit=4).check()

    def test_scratch_monitor_throttles_scan_but_force_refreshes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            monitor = ScratchMonitor(root, limit=10)
            self.assertEqual(monitor.check(), 0)
            (root / "data").write_bytes(b"12345")
            self.assertEqual(monitor.check(), 0)
            self.assertGreaterEqual(monitor.check(force=True), 5)

    def test_global_deadline_fails_before_command_side_effect(self):
        with self.assertRaises(BuildUnitError):
            remaining_seconds(time.monotonic() - 1)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            marker = root / "ran"
            with self.assertRaises(BuildUnitError):
                run_command(
                    ("/bin/sh", "-c", f"touch {marker}"),
                    root,
                    safe_environment(root),
                    30,
                    root / "deadline.log",
                    deadline=time.monotonic() - 1,
                )
            self.assertFalse(marker.exists())

    def test_monitor_exception_cleans_running_process_group(self):
        class InterruptingMonitor:
            def check(self):
                time.sleep(0.05)
                raise RuntimeError("synthetic monitor interruption")

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            process_pid = root / "process.pid"
            command = ("/bin/sh", "-c", f"echo $$ > {process_pid}; sleep 30")
            with self.assertRaisesRegex(RuntimeError, "monitor interruption"):
                run_command(
                    command,
                    root,
                    safe_environment(root),
                    30,
                    root / "interrupted.log",
                    scratch=InterruptingMonitor(),
                )
            pid = int(process_pid.read_text(encoding="utf-8"))
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)

    def test_output_is_fixed_under_regular_absolute_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            package = root / "feasibility" / "tf00" / "f2"
            package.mkdir(parents=True)
            script = package / "acquire_build.py"
            self.assertEqual(checked_output_path(root, script), package / "BUILD_OBSERVATION.json")
            with self.assertRaises(BuildUnitError):
                checked_output_path(Path("relative"), script)
            with self.assertRaises(BuildUnitError):
                checked_output_path(root.parent, script)

    def test_symlink_output_parent_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            target = root / "target"
            target.mkdir()
            (root / "feasibility").symlink_to(target, target_is_directory=True)
            script = root / "feasibility" / "tf00" / "f2" / "acquire_build.py"
            with self.assertRaises(BuildUnitError):
                checked_output_path(root, script)

    def test_observation_write_is_lf_terminated_and_exclusive(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "observation.json"
            write_observation(output, {"schema_version": "test"})
            self.assertEqual(output.read_bytes(), b'{\n  "schema_version": "test"\n}\n')
            with self.assertRaises(BuildUnitError):
                write_observation(output, {"schema_version": "replacement"})

    def test_binary_versions_are_command_specific_and_exact(self):
        exact = {
            "postgres": "postgres (PostgreSQL) 18.6",
            "initdb": "initdb (PostgreSQL) 18.6",
            "psql": "psql (PostgreSQL) 18.6",
        }
        verify_binary_versions(exact)
        mutations = (
            {**exact, "postgres": "forged-binary-output 18.6"},
            {**exact, "postgres": exact["psql"], "psql": exact["postgres"]},
            {**exact, "initdb": "prefix " + exact["initdb"]},
            {**exact, "psql": exact["psql"] + " suffix"},
        )
        for mutation in mutations:
            with self.assertRaises(SystemExit):
                verify_binary_versions(mutation)


if __name__ == "__main__":
    unittest.main()
