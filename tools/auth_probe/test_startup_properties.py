"""CT194 original shell observations with a fixed first-party fake Java, no JVM."""
from pathlib import Path
import hashlib
import importlib.util
import json
import os
import stat
import tempfile
import unittest
import zipfile
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("narayana_helpers", Path(__file__).with_name("narayana_probe.py"))
n = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(n)
SUPPORT = importlib.util.spec_from_file_location("offline_test_support", Path(__file__).with_name("offline_test_support.py"))
support = importlib.util.module_from_spec(SUPPORT)
SUPPORT.loader.exec_module(support)
ROOT = n.ROOT
RUNS = ROOT / "plans/contract_foundation/.checks/ct194-20261030"
WORK = RUNS / "wrapper-observations"
CACHE = ROOT / "plans/contract_foundation/.checks/ct188-recovery-20261029/acquisition"
LOCK = Path(__file__).with_name("startup.lock.json")
STUB = Path(__file__).with_name("argv_java.sh")
KEY = "CoreEnvironmentBean.processImplementationClassName"
PREFIX = "com.arjuna.ats.internal.arjuna.utils."
ENTRY = "io.quarkus.bootstrap.runner.QuarkusEntryPoint"


def checked_script(data, lock):
    n.require(len(data) == lock["size"] and hashlib.sha256(data).hexdigest() == lock["sha256"],
              "original startup script drift")
    return data


def original_script():
    artifact = json.loads(n.p.CATALOG.read_text())["artifacts"][0]
    archive = CACHE / artifact["filename"]
    n.require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size == artifact["size"]
              and n.p.digest(archive) == artifact["sha256"], "original ZIP mismatch")
    lock = json.loads(LOCK.read_text())
    n.require(lock["member"] == "keycloak-26.8.1/bin/kc.sh", "unreviewed script member")
    with zipfile.ZipFile(archive) as source:
        return checked_script(source.read(lock["member"]), lock)


def new_work_root(path):
    n.require(path.parent.resolve() == RUNS.resolve() and not path.exists() and not path.is_symlink(),
              "new CT194 direct child root required")
    return path


class StartupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stub = STUB.read_bytes()

    def run_wrapper(self, name, options, append="", cli=(), relaunch=False):
        self.assertTrue(WORK.is_dir() and not WORK.is_symlink())
        self.assertEqual(stat.S_IMODE(WORK.stat().st_mode), 0o700)
        directory = WORK / name
        directory.mkdir(mode=0o700)
        script = directory / "keycloak/bin/kc.sh"
        script.parent.mkdir(parents=True, mode=0o700)
        script.write_bytes(original_script())
        fake = directory / "fake-java"
        fake.write_bytes(self.stub)
        fake.chmod(0o700)
        self.assertEqual(n.p.digest(fake), hashlib.sha256(self.stub).hexdigest())
        capture = directory / "capture"
        capture.mkdir(mode=0o700)
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "JAVA": str(fake),
               "JAVA_OPTS": options, "JAVA_OPTS_APPEND": append,
               "CT194_CAPTURE": str(capture), "CT194_MODE": "relaunch" if relaunch else "once"}
        argv = ["/bin/sh", str(script), "start-dev", *cli]

        def observe(process, result, deadline):
            n.require(process.wait(timeout=n.p.time_left(deadline, 5)) == 0, "original shell failed")

        result = n.managed(argv, env, directory, 5, observe)
        self.assertTrue(result["cleanup_verified"], result)
        self.assertTrue(result["passed"], result)
        self.assertEqual(result["exit"], 0)
        self.assertEqual(result["signals"], [])
        self.assertEqual(n.p.group_members(result["leader"]), [])
        files = sorted(capture.iterdir())
        self.assertEqual([p.name for p in files], ["first.argv", "second.argv"] if relaunch else ["first.argv"])
        self.assertLessEqual(sum(p.stat().st_size for p in files), 65536)
        rows = []
        for file in files:
            self.assertTrue(file.is_file() and not file.is_symlink())
            raw = file.read_bytes()
            self.assertTrue(raw.endswith(b"\0"))
            args = [part.decode("utf-8") for part in raw[:-1].split(b"\0")]
            self.assertEqual(args.count(ENTRY), 1)
            at = args.index(ENTRY)
            self.assertEqual(args[at - 2:at], ["-cp", str(script.parent / "../lib/quarkus-run.jar")])
            self.assertEqual(args[at + 1:], ["start-dev", *(x for x in cli if not x.startswith("-D"))])
            rows.append(args)
        (directory / "observed.json").write_text(json.dumps(rows, indent=2) + "\n")
        return rows

    def test_01_script_drift_is_rejected(self):
        data = b"first-party offline guard fixture\n"
        lock = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        self.assertEqual(checked_script(data, lock), data)
        for changed in (data + b"\n", data[:-1] + b"X"):
            with self.assertRaises(n.p.ProbeFailure):
                checked_script(changed, lock)

    def test_02_old_existing_and_symlink_roots_are_rejected(self):
        parent = support.private_parent(ROOT)
        with tempfile.TemporaryDirectory(prefix="startup-", dir=parent) as temporary:
            runs = Path(temporary)
            with patch.dict(globals(), RUNS=runs):
                for root in (ROOT / "plans/contract_foundation/.checks/ct193-20261029/next", runs):
                    with self.assertRaises(n.p.ProbeFailure):
                        new_work_root(root)
                future = runs / "not-created-guard-root"
                self.assertEqual(new_work_root(future), future)
                link = runs / "outside"
                link.symlink_to(ROOT / "tools", target_is_directory=True)
                with self.assertRaises(n.p.ProbeFailure):
                    new_work_root(link)

    def test_03_offline_parent_and_ancestor_symlinks_are_rejected(self):
        parent = support.private_parent(ROOT)
        with tempfile.TemporaryDirectory(prefix="symlinks-", dir=parent) as temporary:
            fixture = Path(temporary)
            outside = fixture / "outside"
            outside.mkdir()
            for index, relative in enumerate(("plans", "plans/contract_foundation/.checks/pr11-offline-tests")):
                root = fixture / ("repository-" + str(index))
                root.mkdir()
                link = root / relative
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(outside, target_is_directory=True)
                with self.assertRaises(ValueError):
                    support.private_parent(root)
                self.assertEqual(list(outside.iterdir()), [])

    @unittest.skipUnless(os.environ.get("VERONICA_CT194_WRAPPER_RUN") == "1", "requires reviewed CT194 wrapper invocation")
    def test_10_environment_property_reaches_vm_argv(self):
        option = "-D" + KEY + "=" + PREFIX + "UuidProcessId"
        row = self.run_wrapper("environment", "-Xmx512m " + option)[0]
        self.assertEqual(row.count(option), 1)
        self.assertLess(row.index(option), row.index("-cp"))
        self.assertIn("-Xmx512m", row)

    @unittest.skipUnless(os.environ.get("VERONICA_CT194_WRAPPER_RUN") == "1", "requires reviewed CT194 wrapper invocation")
    def test_20_override_order_and_argument_quoting(self):
        first = "-D" + KEY + "=" + PREFIX + "SocketProcessId"
        second = "-D" + KEY + "=" + PREFIX + "UuidProcessId"
        third = "-D" + KEY + "=ct194.cli-marker"
        row = self.run_wrapper("order", first, second, [third, "--fixture=two words'quote"])[0]
        selected = [arg for arg in row if arg.startswith("-D" + KEY + "=")]
        self.assertEqual(selected, [first, second, third])
        self.assertLess(row.index(third), row.index("-cp"))

    @unittest.skipUnless(os.environ.get("VERONICA_CT194_WRAPPER_RUN") == "1", "requires reviewed CT194 wrapper invocation")
    def test_30_status10_relaunch_preserves_options(self):
        option = "-D" + KEY + "=" + PREFIX + "UuidProcessId"
        first, second = self.run_wrapper("relaunch", option, relaunch=True)
        self.assertIn(option, first)
        self.assertEqual(second, ["-Dkc.config.built=true", *first])


if __name__ == "__main__":
    os.umask(0o077)
    unittest.main(failfast=True)
