"""Bounded original Recorder component observation; never starts Keycloak."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import time
from urllib.parse import unquote, urlsplit

SPEC = importlib.util.spec_from_file_location("narayana_helpers", Path(__file__).with_name("narayana_probe.py"))
n = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(n)
p = n.p
ROOT = p.ROOT
RUNS = ROOT / "plans/contract_foundation/.checks/ct195-20261030"
LOCK = Path(__file__).with_name("runtime_properties.lock.json")
FIXTURE = Path(__file__).with_name("RuntimePropertiesFixture.java")
FACTORY = "io.quarkus.narayana.jta.runtime.QuarkusPropertiesFactory"
UUID = n.PREFIX + "UuidProcessId"
SOCKET = n.PREFIX + "SocketProcessId"


def checked_root(path):
    n.require(path.parent.is_dir() and path.parent.resolve() == RUNS.resolve()
              and not path.exists() and not path.is_symlink()
              and not any(v.is_symlink() for v in (path.parent, *path.parent.parents)),
              "new direct CT195 private root required")
    return path.resolve()


def components(kc):
    paths = []
    for item in json.loads(LOCK.read_text())["components"]:
        name = p.checked_name(item["member"], "keycloak-26.8.1")
        path = kc / PurePosixPath(name).relative_to("keycloak-26.8.1")
        n.require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(kc.resolve())
                  and path.stat().st_size == item["size"] and p.digest(path) == item["sha256"],
                  "exact Recorder component mismatch")
        paths.append(path)
    n.require(len(paths) == 5 and len(set(paths)) == 5, "only five distinct reviewed components are admitted")
    return paths


def parse_ready(raw, mode, quarkus, narayana):
    n.require(mode in ("cold", "late"), "unknown property observation mode")
    n.require(len(raw) <= 8192 and raw.endswith(b"\n") and raw.count(b"\n") == 1, "incomplete/ambiguous observation")
    values = raw.decode("utf-8").rstrip("\n").split("\t")
    n.require(len(values) == 18 and values[0] == mode and values[1] == FACTORY, "wrong mode/factory/shape")
    for position, source in [(2, quarkus), (3, quarkus), (4, narayana)]:
        uri = urlsplit(values[position])
        n.require(uri.scheme == "file" and not uri.netloc and not uri.query and not uri.fragment
                  and Path(unquote(uri.path)).resolve() == source.resolve(), "original class source differs")
    expected = UUID if mode == "cold" else SOCKET
    opposed = SOCKET if mode == "cold" else UUID
    n.require(values[5:9] == [expected, expected, UUID, UUID] and values[17] == opposed,
              "effective/system/bean/process property mismatch")
    ids = [int(text) for text in values[9:11]]
    n.require(ids[0] == ids[1] and -(2**31) <= ids[0] < 2**31
              and all(str(value) == text for value, text in zip(ids, values[9:11])), "native component values differ")
    warm = "true" if mode == "late" else "false"
    n.require(values[11:17] == [warm, warm, warm, warm, "true", "true"], "installation/cache witness differs")
    return dict(mode=mode, factory=FACTORY, factory_origin=values[2], recorder_origin=values[3],
                narayana_origin=values[4], effective=values[5], system=values[6], bean=values[7],
                implementation=values[8], component_id=ids[0], pre_cached=mode == "late",
                bean_reused=mode == "late", handle_reused=mode == "late",
                utility_same_as_bean=True, delegate_changed=True, input=opposed)


def run_mode(mode, java, cp, directory, jars):
    n.require(mode in ("cold", "late"), "unknown property observation mode")
    directory.mkdir(mode=0o700)
    flags = [*n.java_options(directory), "-D" + n.PROPERTY + "=" + UUID, "-Dorg.jboss.logging.provider=jdk"]
    argv = [str(java / "bin/java"), *flags, "-cp", cp, "RuntimePropertiesFixture", mode]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "TMPDIR": str(directory / "tmp")}

    def observe(process, result, deadline):
        ready = directory / "ready.txt"
        while True:
            n.require(process.poll() is None, "property fixture exited before ready")
            if ready.exists() or ready.is_symlink():
                n.require(not ready.is_symlink() and ready.is_file() and ready.stat().st_size <= 8192,
                          "unsafe property observation")
                raw = ready.read_bytes()
                if raw.endswith(b"\n"):
                    break
            time.sleep(p.time_left(deadline, .05))
        p.time_left(deadline)
        result["component"] = parse_ready(raw, mode, jars[0], jars[2])
        elapsed = lambda: round(time.monotonic() - result["started_monotonic"], 6)
        for _ in range(2):
            sample = dict(started=elapsed())
            result["samples"].append(sample)
            sample["members"] = p.group_members(process.pid, deadline)
            sample["members_observed"] = elapsed()
            n.require(process.poll() is None and process.pid in sample["members"], "observation ownership/liveness lost")
            sample["listeners_started"] = elapsed()
            sample["rows"] = p.listeners(sample["members"], deadline)
            sample["listeners_observed"] = elapsed()
            n.require(sample["rows"] == [], "property fixture unexpectedly listens on TCP")
            n.require(process.poll() is None, "property fixture exited during observation")
            p.time_left(deadline)
            time.sleep(p.time_left(deadline, .05))

    result = n.managed(argv, env, directory, 15, observe)
    if result["passed"]:
        result["passed"] = result["signals"] == ["SIGTERM"] and result["exit"] in (0, 143, -15)
        (directory / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()
    root = checked_root(args.work_root)
    n.require(subprocess.check_output(["/usr/bin/uname", "-sm"], text=True).strip() == "Darwin arm64", "unadmitted platform")
    os.umask(0o077)
    root.mkdir(mode=0o700)
    kc, java = p.prepare(args.cache.resolve(), root)
    jars = components(kc)
    before = p.tree_snapshot(java)
    classes = root / "classes"
    classes.mkdir(mode=0o700)
    compiler = root / "compile"
    compiler.mkdir(mode=0o700)
    argv = [str(java / "bin/javac"), *("-J" + flag for flag in n.java_options(compiler)),
            "--release", "21", "-proc:none", "-g:none", "-cp", os.pathsep.join(map(str, jars)),
            "-d", str(classes), str(FIXTURE)]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "TMPDIR": str(compiler / "tmp")}

    def compiled(process, result, deadline):
        n.require(process.wait(timeout=p.time_left(deadline, 30)) == 0, "property fixture compile failed")

    summary = dict(compilation=n.managed(argv, env, compiler, 30, compiled), modes=[])
    if summary["compilation"]["passed"]:
        n.require({path.name for path in classes.iterdir()} == {"RuntimePropertiesFixture.class"}, "unexpected compiler output")
        class_digest = p.digest(classes / "RuntimePropertiesFixture.class")
        cp = os.pathsep.join(map(str, [classes, *jars]))
        for mode in ("cold", "late"):
            components(kc)
            n.require(p.digest(classes / "RuntimePropertiesFixture.class") == class_digest, "compiled property fixture drift")
            result = run_mode(mode, java, cp, root / mode, jars)
            summary["modes"].append(result)
            if not result["passed"]:
                break
    cleaned = summary["compilation"]["cleanup_verified"] and all(m["cleanup_verified"] for m in summary["modes"])
    summary["jdk_unchanged"] = p.tree_snapshot(java) == before if cleaned else None
    summary["passed"] = len(summary["modes"]) == 2 and all(m["passed"] for m in summary["modes"]) and summary["jdk_unchanged"]
    (root / "result.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({key: summary[key] for key in ("passed", "jdk_unchanged")}))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
