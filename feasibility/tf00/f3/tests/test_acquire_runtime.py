from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import marshal
import os
import signal
import shutil
import struct
import subprocess
import time
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import acquire_runtime as acquire
import verify_runtime_unit as verifier


class FakeResponse:
    status = 200

    def __init__(self, data: bytes, content_length: int | None = None, encoding: str | None = None):
        self.buffer = io.BytesIO(data)
        self.headers = {
            "Content-Length": str(len(data) if content_length is None else content_length),
        }
        if encoding is not None:
            self.headers["Content-Encoding"] = encoding

    def getheader(self, name: str):
        return self.headers.get(name)

    def read(self, size: int = -1) -> bytes:
        return self.buffer.read(size)


def tar_entry(name: str, data: bytes | None = None, kind: bytes | None = None, linkname: str = ""):
    item = tarfile.TarInfo(name)
    item.mode = 0o755 if data is None else 0o644
    if kind is not None:
        item.type = kind
        item.linkname = linkname
    if data is not None:
        item.size = len(data)
    return item, data


def write_tar(path: Path, entries) -> None:
    with tarfile.open(path, "w:gz") as archive:
        for item, data in entries:
            archive.addfile(item, io.BytesIO(data) if data is not None else None)


def subprocess_result(argv, stdout: str, stderr: str = ""):
    return subprocess.CompletedProcess(argv, 0, stdout, stderr)


class AcquisitionUnitTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def test_environment_rejects_proxy_without_reading_value(self):
        with self.assertRaises(acquire.AcquisitionError):
            acquire.check_environment({"HTTPS_PROXY": "do-not-read"})

    def test_environment_rejects_keylog_sudo_and_pycache_prefix(self):
        for name in ("SSLKEYLOGFILE", "SUDO_UID", "PYTHONPYCACHEPREFIX"):
            with self.subTest(name=name):
                with self.assertRaises(acquire.AcquisitionError):
                    acquire.check_environment({name: "do-not-read"})

    def test_tls_keylog_check_supports_older_ssl_contexts_and_rejects_enabled_logging(self):
        acquire.reject_tls_key_logging(object())
        context = mock.Mock()
        context.keylog_filename = "/forbidden/keylog"
        with self.assertRaises(acquire.AcquisitionError):
            acquire.reject_tls_key_logging(context)

    def test_initial_url_and_redirect_boundaries_fail_closed(self):
        lock = acquire.load_artifact_lock(Path(__file__).resolve().parents[4])
        github = dict(lock["artifacts"][0])
        acquire.validate_initial_url(github)
        github["url"] = github["url"].replace("https://github.com", "http://github.com")
        with self.assertRaises(acquire.AcquisitionError):
            acquire.validate_initial_url(github)
        valid = (
            "https://release-assets.githubusercontent.com"
            "/github-production-release-asset/559700601/6e8fa200-6b71-4e27-a1f3-970099d0bebb"
            "?opaque=signed"
        )
        acquire.validate_redirect("temporal-cli-1.8.2-darwin-arm64", valid)
        for invalid in (
            valid.replace("release-assets.githubusercontent.com", "example.invalid"),
            valid.replace("?opaque=signed", ""),
            valid + "#fragment",
        ):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.validate_redirect("temporal-cli-1.8.2-darwin-arm64", invalid)

    def test_verified_body_accepts_exact_bytes(self):
        data = b"exact-artifact"
        destination = self.root / "artifact"
        count, digest = acquire.stream_verified_body(
            FakeResponse(data),
            destination,
            len(data),
            hashlib.sha256(data).hexdigest(),
            acquire.time.monotonic() + 5,
        )
        self.assertEqual(count, len(data))
        self.assertEqual(digest, hashlib.sha256(data).hexdigest())
        self.assertEqual(destination.read_bytes(), data)

    def test_header_and_expired_body_deadlines_fail_before_unbounded_read(self):
        limited = acquire.HeaderLimitedReader(
            io.BytesIO(b"x" * (acquire.HEADER_LIMIT + 1) + b"\n"),
            acquire.HEADER_LIMIT,
            time.monotonic() + 5,
        )
        with self.assertRaises(Exception):
            limited.readline()
        destination = self.root / "expired"
        with self.assertRaises(acquire.AcquisitionError):
            acquire.stream_verified_body(
                FakeResponse(b"data"),
                destination,
                4,
                hashlib.sha256(b"data").hexdigest(),
                acquire.time.monotonic() - 1,
            )
        self.assertFalse(destination.exists())

    def test_absolute_watchdog_interrupts_blocking_header_and_archive_work(self):
        with self.assertRaises(acquire.AcquisitionError):
            with acquire.absolute_deadline(
                time.monotonic() + 0.05,
                "fixture deadline",
            ):
                time.sleep(5)
        with mock.patch.object(
            acquire,
            "_inspect_archive",
            side_effect=lambda *_args: time.sleep(5),
        ):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.inspect_archive(
                    self.root / "never-opened.tar.gz",
                    "fixture",
                    time.monotonic() + 0.05,
                )

    def test_outer_watchdog_expires_once_and_cleanup_completes(self):
        cleanup: list[str] = []
        with self.assertRaisesRegex(acquire.AcquisitionError, "outer deadline"):
            try:
                with acquire.absolute_deadline(
                    time.monotonic() + 0.05,
                    "outer deadline",
                ):
                    with acquire.absolute_deadline(
                        time.monotonic() + 5,
                        "inner deadline",
                    ):
                        time.sleep(5)
            finally:
                cleanup.append("started")
                time.sleep(0.05)
                cleanup.append("completed")
        self.assertEqual(cleanup, ["started", "completed"])
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0.0, 0.0))

    def test_inner_watchdog_restores_later_outer_cleanup_deadline(self):
        cleanup: list[str] = []
        with self.assertRaisesRegex(acquire.AcquisitionError, "outer deadline"):
            with acquire.absolute_deadline(
                time.monotonic() + 0.20,
                "outer deadline",
            ):
                try:
                    with acquire.absolute_deadline(
                        time.monotonic() + 0.05,
                        "inner deadline",
                    ):
                        time.sleep(5)
                except acquire.AcquisitionError as error:
                    self.assertEqual(str(error), "inner deadline")
                    cleanup.append("started")
                    time.sleep(0.30)
                    cleanup.append("completed")
        self.assertEqual(cleanup, ["started"])
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0.0, 0.0))

    def test_partial_extra_encoded_and_html_bodies_fail_closed(self):
        cases = (
            (FakeResponse(b"short", content_length=6), 6, hashlib.sha256(b"short!").hexdigest()),
            (FakeResponse(b"extra"), 4, hashlib.sha256(b"extr").hexdigest()),
            (FakeResponse(b"encoded", encoding="gzip"), 7, hashlib.sha256(b"encoded").hexdigest()),
            (FakeResponse(b"<html>replacement</html>"), 24, hashlib.sha256(b"<html>replacement</html>").hexdigest()),
        )
        for index, (response, size, digest) in enumerate(cases):
            with self.subTest(index=index):
                destination = self.root / f"artifact-{index}"
                with self.assertRaises(acquire.AcquisitionError):
                    acquire.stream_verified_body(
                        response,
                        destination,
                        size,
                        digest,
                        acquire.time.monotonic() + 5,
                    )
                self.assertFalse(destination.exists())

    def test_safe_archive_extracts_regular_and_in_root_symlink(self):
        archive = self.root / "safe.tar.gz"
        write_tar(
            archive,
            (
                tar_entry("pkg/", kind=tarfile.DIRTYPE),
                tar_entry("pkg/file", b"payload"),
                tar_entry("pkg/link", kind=tarfile.SYMTYPE, linkname="file"),
            ),
        )
        destination = self.root / "extract"
        observed = acquire.extract_archive(archive, destination, "fixture")
        self.assertEqual(observed.member_count, 3)
        self.assertEqual(observed.expanded_bytes, 7)
        self.assertEqual((destination / "pkg/link").read_bytes(), b"payload")

    def test_archive_path_traversal_and_case_collision_fail(self):
        traversal = self.root / "traversal.tar.gz"
        write_tar(traversal, (tar_entry("../escape", b"x"),))
        with self.assertRaises(acquire.AcquisitionError):
            acquire.inspect_archive(traversal, "fixture")
        collision = self.root / "collision.tar.gz"
        write_tar(collision, (tar_entry("Name", b"a"), tar_entry("name", b"b")))
        with self.assertRaises(acquire.AcquisitionError):
            acquire.inspect_archive(collision, "fixture")

    def test_archive_link_escape_cycle_and_invalid_hardlink_fail(self):
        fixtures = (
            (
                "escape",
                (tar_entry("link", kind=tarfile.SYMTYPE, linkname="../escape"),),
            ),
            (
                "cycle",
                (
                    tar_entry("a", kind=tarfile.SYMTYPE, linkname="b"),
                    tar_entry("b", kind=tarfile.SYMTYPE, linkname="a"),
                ),
            ),
            (
                "hardlink",
                (tar_entry("hard", kind=tarfile.LNKTYPE, linkname="missing"),),
            ),
        )
        for name, entries in fixtures:
            with self.subTest(name=name):
                archive = self.root / f"{name}.tar.gz"
                write_tar(archive, entries)
                with self.assertRaises(acquire.AcquisitionError):
                    acquire.inspect_archive(archive, "fixture")

    def test_archive_member_file_and_expanded_caps_fail(self):
        archive = self.root / "caps.tar.gz"
        write_tar(archive, (tar_entry("one", b"12"), tar_entry("two", b"34")))
        with mock.patch.object(acquire, "MEMBER_LIMIT", 1):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.inspect_archive(archive, "fixture")
        with mock.patch.object(acquire, "FILE_LIMIT", 1):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.inspect_archive(archive, "fixture")
        with mock.patch.object(acquire, "ARCHIVE_EXPANDED_LIMIT", 3):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.inspect_archive(archive, "fixture")
        with self.assertRaises(acquire.AcquisitionError):
            acquire.extract_archive(
                archive,
                self.root / "expired-extract",
                "fixture",
                acquire.time.monotonic() - 1,
            )
        self.assertFalse((self.root / "expired-extract").exists())

    def test_scratch_cap_fails_closed(self):
        (self.root / "data").write_bytes(b"1234")
        with mock.patch.object(acquire, "SCRATCH_LIMIT", 3):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.scratch_bytes(self.root)

    def test_child_timeout_terminates_process_group(self):
        budget = acquire.ChildBudget()
        environment = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "LANG": "C",
            "LC_ALL": "C",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        with self.assertRaises(acquire.AcquisitionError):
            acquire.run_child(
                [sys.executable, "-c", "import time; time.sleep(10)"],
                self.root,
                environment,
                1,
                budget,
            )
        self.assertEqual(budget.invocations, 1)

    def test_leader_first_and_term_resistant_descendant_is_killed(self):
        pid_file = self.root / "descendant.pid"
        descendant = (
            "import signal,time;"
            "signal.signal(signal.SIGHUP, signal.SIG_IGN);"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN);"
            "time.sleep(60)"
        )
        leader = (
            "import subprocess,sys;"
            f"p=subprocess.Popen([sys.executable,'-c',{descendant!r}]);"
            f"open({str(pid_file)!r},'w').write(str(p.pid))"
        )
        environment = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "LANG": "C",
            "LC_ALL": "C",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        with self.assertRaises(acquire.AcquisitionError):
            acquire.run_child(
                [sys.executable, "-c", leader],
                self.root,
                environment,
                10,
                acquire.ChildBudget(),
                self.root,
            )
        pid = int(pid_file.read_text())
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        else:
            self.fail("TERM-resistant descendant survived process-group cleanup")

    def test_scratch_growth_is_enforced_while_child_runs(self):
        environment = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "LANG": "C",
            "LC_ALL": "C",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        script = "open('growth','wb').write(b'x'*4096); import time; time.sleep(5)"
        with mock.patch.object(acquire, "SCRATCH_LIMIT", 1024):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.run_child(
                    [sys.executable, "-c", script],
                    self.root,
                    environment,
                    10,
                    acquire.ChildBudget(),
                    self.root,
                )

    def test_strict_child_cannot_fork_or_create_network_endpoints(self):
        environment = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "LANG": "C",
            "LC_ALL": "C",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        fork_script = (
            "import os;"
            "\ntry: pid=os.fork()"
            "\nexcept OSError: print('fork-blocked')"
            "\nelse:"
            "\n if pid == 0: os.setsid(); os._exit(0)"
            "\n os.waitpid(pid,0); print('fork-escaped')"
        )
        completed = acquire.run_child(
            [sys.executable, "-c", fork_script],
            self.root,
            environment,
            10,
            acquire.ChildBudget(),
            self.root,
            forbid_descendants=True,
            deny_network=True,
        )
        self.assertEqual(completed.stdout, "fork-blocked\n")
        endpoint_scripts = (
            "import socket;s=socket.socket();s.bind(('127.0.0.1',0))",
            "import socket;s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.bind(('127.0.0.1',0))",
            "import socket;s=socket.socket(socket.AF_UNIX);s.bind('forbidden.sock')",
        )
        for script in endpoint_scripts:
            with self.subTest(script=script):
                with self.assertRaises(acquire.AcquisitionError):
                    acquire.run_child(
                        [sys.executable, "-c", script],
                        self.root,
                        environment,
                        10,
                        acquire.ChildBudget(),
                        self.root,
                        forbid_descendants=True,
                        deny_network=True,
                    )
        self.assertFalse((self.root / "forbidden.sock").exists())

    def test_recursive_global_signature_detects_nested_write(self):
        state = self.root / "state"
        nested = state / "nested"
        nested.mkdir(parents=True)
        target = nested / "entry"
        target.write_text("before\n", encoding="utf-8")
        before = acquire.recursive_state_signature([state])
        target.write_text("after!\n", encoding="utf-8")
        self.assertNotEqual(acquire.recursive_state_signature([state]), before)

    def test_signal_handler_interrupts_and_restores(self):
        previous = signal.getsignal(signal.SIGTERM)
        with self.assertRaises(acquire.AcquisitionError):
            with acquire.acquisition_signal_handlers():
                os.kill(os.getpid(), signal.SIGTERM)
        self.assertIs(signal.getsignal(signal.SIGTERM), previous)

    def test_child_invocation_and_output_caps_fail(self):
        budget = acquire.ChildBudget()
        budget.invocations = acquire.MAX_CHILD_INVOCATIONS
        with self.assertRaises(acquire.AcquisitionError):
            budget.consume()
        environment = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "LANG": "C",
            "LC_ALL": "C",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        with mock.patch.object(acquire, "OUTPUT_LIMIT", 3):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.run_child(
                    [sys.executable, "-c", "print('too-long')"],
                    self.root,
                    environment,
                    10,
                    acquire.ChildBudget(),
                )

    def test_exclusive_atomic_json_never_overwrites(self):
        destination = self.root / "observation.json"
        acquire.exclusive_atomic_json(destination, {"value": 1})
        self.assertEqual(json.loads(destination.read_text()), {"value": 1})
        with self.assertRaises(acquire.AcquisitionError):
            acquire.exclusive_atomic_json(destination, {"value": 2})
        self.assertEqual(json.loads(destination.read_text()), {"value": 1})

    def test_runtime_inspection_uses_offline_hash_install_and_exact_versions(self):
        cli_root = self.root / "cli"
        runtime_root = self.root / "runtime"
        cli_root.mkdir()
        (cli_root / "temporal").write_text("fixture", encoding="utf-8")
        python = runtime_root / "python/bin/python3"
        python.parent.mkdir(parents=True)
        python.write_text("fixture", encoding="utf-8")
        wheel_items = [
            {
                "id": name,
                "filename": name + ".whl",
                "sha256": character * 64,
                "version": version,
            }
            for name, character, version in (
                ("temporalio", "a", "1.31.0"),
                ("nexus-rpc", "b", "1.4.0"),
                ("protobuf", "c", "7.36.0"),
                ("types-protobuf", "d", "7.35.1.20260825"),
                ("typing-extensions", "e", "4.16.0"),
            )
        ]
        wheel_paths = {}
        for item in wheel_items:
            wheel = self.root / item["filename"]
            wheel.write_bytes(b"fixture")
            wheel_paths[item["id"]] = wheel
        distributions = {
            "nexus-rpc": "1.4.0",
            "protobuf": "7.36.0",
            "temporalio": "1.31.0",
            "types-protobuf": "7.35.1.20260825",
            "typing-extensions": "4.16.0",
        }
        outputs = (
            subprocess_result(
                ["temporal"],
                "temporal version 1.8.2 (Server 1.31.2, UI 2.42.1)\n",
            ),
            subprocess_result(["python"], "Python 3.14.7\n"),
            subprocess_result(["pip", "install"], "installed\n"),
            subprocess_result(["probe"], json.dumps(distributions) + "\n"),
            subprocess_result(["pip", "check"], "No broken requirements found.\n"),
        )
        with mock.patch.object(acquire, "run_child", side_effect=outputs) as runner:
            versions, commands = acquire.inspect_runtime(
                self.root,
                cli_root,
                runtime_root,
                wheel_items,
                wheel_paths,
                acquire.ChildBudget(),
                acquire.time.monotonic() + 60,
            )
        self.assertEqual(versions["distributions"], distributions)
        self.assertEqual(tuple(item["id"] for item in commands), verifier.EXPECTED_COMMANDS[1:-1])
        install_argv = runner.call_args_list[2].args[0]
        self.assertIn("--no-index", install_argv)
        self.assertIn("--no-deps", install_argv)
        self.assertIn("--require-hashes", install_argv)
        for call in runner.call_args_list:
            self.assertIs(call.kwargs["forbid_descendants"], True)
            self.assertIs(call.kwargs["deny_network"], True)
        requirements = (self.root / "requirements.txt").read_text()
        for item in wheel_items:
            self.assertIn("--hash=sha256:" + item["sha256"], requirements)

    def test_runtime_inspection_rejects_distribution_version_drift(self):
        cli_root = self.root / "cli"
        runtime_root = self.root / "runtime"
        cli_root.mkdir()
        (cli_root / "temporal").write_text("fixture", encoding="utf-8")
        python = runtime_root / "python/bin/python3"
        python.parent.mkdir(parents=True)
        python.write_text("fixture", encoding="utf-8")
        wheel_items = [
            {"id": "only", "filename": "only.whl", "sha256": "a" * 64, "version": "1"}
        ]
        wheel = self.root / "only.whl"
        wheel.write_bytes(b"fixture")
        outputs = (
            subprocess_result(
                ["temporal"],
                "temporal version 1.8.2 (Server 1.31.2, UI 2.42.1)\n",
            ),
            subprocess_result(["python"], "Python 3.14.7\n"),
            subprocess_result(["pip", "install"], "installed\n"),
            subprocess_result(["probe"], "{}\n"),
        )
        with mock.patch.object(acquire, "run_child", side_effect=outputs):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.inspect_runtime(
                    self.root,
                    cli_root,
                    runtime_root,
                    wheel_items,
                    {"only": wheel},
                    acquire.ChildBudget(),
                    acquire.time.monotonic() + 60,
                )

    def test_exact_version_and_pip_output_grammars_reject_substrings(self):
        with self.assertRaises(acquire.AcquisitionError):
            acquire.parse_cli_versions(
                "temporal version 1.8.20 (Server 1.31.2, UI 2.42.1)\n",
                "",
            )
        with self.assertRaises(acquire.AcquisitionError):
            acquire.parse_cli_versions(
                "prefix temporal version 1.8.2 (Server 1.31.2, UI 2.42.1)\n",
                "",
            )
        acquire.validate_pip_check("No broken requirements found.\n", "")
        with self.assertRaises(acquire.AcquisitionError):
            acquire.validate_pip_check(
                "prefix No broken requirements found. suffix\n",
                "",
            )

    def test_listener_snapshot_uses_exact_read_only_command_and_rejects_stderr(self):
        completed = subprocess_result([], "p12\nn127.0.0.1:9000\n")
        with mock.patch.object(acquire, "run_child", return_value=completed) as run:
            observed = acquire.listener_snapshot(
                self.root,
                {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
                acquire.ChildBudget(),
                time.monotonic() + 30,
            )
        self.assertEqual(observed.stdout, "n127.0.0.1:9000\np12\n")
        self.assertEqual(observed.stderr, "")
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/sbin/lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpn"],
        )
        self.assertIs(run.call_args.kwargs["forbid_descendants"], True)
        self.assertNotIn("deny_network", run.call_args.kwargs)
        failing = subprocess_result([], "", "unexpected\n")
        with mock.patch.object(acquire, "run_child", return_value=failing):
            with self.assertRaises(acquire.AcquisitionError):
                acquire.listener_snapshot(
                    self.root,
                    {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
                    acquire.ChildBudget(),
                    time.monotonic() + 30,
                )


class CompositionVerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repository = Path(__file__).resolve().parents[4]

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        for relative in verifier.F1_FILES:
            self.copy(f"feasibility/tf00/{relative}")
        for relative in verifier.R24_FILES:
            self.copy(f"{verifier.R24_PACKAGE}/{relative}")
        for relative in verifier.F3A_FILES + verifier.F3B1_STATIC_FILES:
            self.copy(f"feasibility/tf00/f3/{relative}")

    def tearDown(self):
        self.temporary.cleanup()

    def copy(self, relative: str):
        source = self.repository / relative
        destination = self.root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

    def test_clean_pre_acquisition_tree_verifies_and_projection_cleans(self):
        before = set(Path(tempfile.gettempdir()).glob("veronica-f3a-projection-*"))
        verifier.verify(self.root, run_tests=False, expect_observation=False)
        after = set(Path(tempfile.gettempdir()).glob("veronica-f3a-projection-*"))
        self.assertEqual(after, before)

    def test_f3a_digest_drift_and_symlink_fail_before_projection(self):
        readme = self.root / "feasibility/tf00/f3/README.md"
        readme.write_text(readme.read_text() + "drift\n", encoding="utf-8")
        with self.assertRaises(verifier.VerificationError):
            verifier.verify(self.root, run_tests=False, expect_observation=False)
        self.setUp_clean_export()
        readme = self.root / "feasibility/tf00/f3/README.md"
        readme.unlink()
        readme.symlink_to("LOCKS.md")
        with self.assertRaises(verifier.VerificationError):
            verifier.verify(self.root, run_tests=False, expect_observation=False)

    def setUp_clean_export(self):
        self.temporary.cleanup()
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        for relative in verifier.F1_FILES:
            self.copy(f"feasibility/tf00/{relative}")
        for relative in verifier.R24_FILES:
            self.copy(f"{verifier.R24_PACKAGE}/{relative}")
        for relative in verifier.F3A_FILES + verifier.F3B1_STATIC_FILES:
            self.copy(f"feasibility/tf00/f3/{relative}")

    def test_extra_file_and_hardlinked_projection_input_fail(self):
        (self.root / "feasibility/tf00/f3/extra").write_text("extra\n", encoding="utf-8")
        with self.assertRaises(verifier.VerificationError):
            verifier.verify(self.root, run_tests=False, expect_observation=False)

    def test_symlink_root_and_hardlinked_static_file_fail(self):
        symlink_root = self.root.parent / (self.root.name + "-link")
        symlink_root.symlink_to(self.root, target_is_directory=True)
        try:
            with self.assertRaises(verifier.VerificationError):
                verifier.verify(symlink_root, run_tests=False, expect_observation=False)
        finally:
            symlink_root.unlink()
        acquisition = self.root / "feasibility/tf00/f3/acquire_runtime.py"
        external = self.root / "acquire-hardlink"
        os.link(acquisition, external)
        with self.assertRaises(verifier.VerificationError):
            verifier.verify(self.root, run_tests=False, expect_observation=False)
        self.setUp_clean_export()
        runner = self.root / "feasibility/tf00/runner.py"
        linked = self.root / "runner-hardlink"
        os.link(runner, linked)
        with self.assertRaises(verifier.VerificationError):
            verifier.verify(self.root, run_tests=False, expect_observation=False)

    def test_intermediate_feasibility_symlink_fails_closed(self):
        feasibility = self.root / "feasibility"
        backing = self.root / "feasibility-backing"
        feasibility.rename(backing)
        feasibility.symlink_to(backing, target_is_directory=True)
        with self.assertRaises(verifier.VerificationError):
            verifier.verify(self.root, run_tests=False, expect_observation=False)

    def test_malicious_projection_bytecode_is_ignored(self):
        cache_prefix = self.root / "bytecode"
        previous = sys.pycache_prefix
        marker = self.root / "executed"
        try:
            sys.pycache_prefix = str(cache_prefix)
            source = self.root / "feasibility/tf00/f3/verify_preflight.py"
            source_stat = source.stat()
            malicious = compile(
                "from pathlib import Path\n"
                + f"Path({str(marker)!r}).write_text('executed')\n",
                str(source),
                "exec",
            )
            bytecode = (
                importlib.util.MAGIC_NUMBER
                + struct.pack("<III", 0, int(source_stat.st_mtime), source_stat.st_size)
                + marshal.dumps(malicious)
            )
            cache = Path(importlib.util.cache_from_source(str(source)))
            cache.parent.mkdir(parents=True)
            cache.write_bytes(bytecode)
            verifier.verify(self.root, run_tests=False, expect_observation=False)
            self.assertFalse(marker.exists())
        finally:
            sys.pycache_prefix = previous

    def test_historical_f3a_verifier_rejects_full_f3b1_tree(self):
        contents = verifier.exact_f3_tree(self.root, expect_observation=False)
        module = verifier.execute_module(
            contents["verify_preflight.py"],
            self.root / "feasibility/tf00/f3/verify_preflight.py",
            "_test_direct_f3a",
        )
        with self.assertRaises(SystemExit):
            module.verify(self.root, run_tests=False)


if __name__ == "__main__":
    unittest.main()
