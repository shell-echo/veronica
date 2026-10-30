"""Bounded Narayana component fixture, never a Keycloak/provider launcher."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import resource
import subprocess
import time
from urllib.parse import unquote, urlsplit

SPEC = importlib.util.spec_from_file_location("provider_helpers", Path(__file__).with_name("provider_lifecycle.py"))
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)
ROOT = p.ROOT
RUNS = ROOT / "plans/contract_foundation/.checks/ct193-20261029"
LOCK = Path(__file__).with_name("narayana.lock.json")
FIXTURE = Path(__file__).with_name("ProcessIdFixture.java")
PREFIX = "com.arjuna.ats.internal.arjuna.utils."
PROPERTY = "CoreEnvironmentBean.processImplementationClassName"


def require(condition, message):
    if not condition:
        raise p.ProbeFailure(message)


def checked_root(path):
    require(path.parent.is_dir() and path.parent.resolve().is_relative_to(RUNS.resolve())
            and not path.exists() and not path.is_symlink(), "new CT193 private root required")
    return path.resolve()


def component_paths(kc):
    paths = []
    for item in json.loads(LOCK.read_text())["components"]:
        name = p.checked_name(item["member"], "keycloak-26.8.1")
        path = kc / PurePosixPath(name).relative_to("keycloak-26.8.1")
        require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(kc.resolve())
                and path.stat().st_size == item["size"] and p.digest(path) == item["sha256"],
                "exact component mismatch")
        paths.append(path)
    require(len(paths) == 2, "only the two reviewed components are admitted")
    return paths


def parse_ready(raw, mode, jar):
    require(mode in ("default", "uuid"), "unknown fixture mode")
    require(len(raw) <= 4096 and raw.endswith(b"\n") and raw.count(b"\n") == 1, "incomplete/ambiguous fixture output")
    parts = raw.decode("utf-8").rstrip("\n").split("\t")
    require(len(parts) == 7 and parts[0] == mode, "fixture output mode/shape mismatch")
    implementation = PREFIX + ("SocketProcessId" if mode == "default" else "UuidProcessId")
    require(parts[1] == implementation, "native property/provider selection mismatch")
    values = [int(v) for v in parts[2:6]]
    require(all(str(v) == text for v, text in zip(values, parts[2:6]))
            and -(2**31) <= values[0] < 2**31 and values[0] == values[1]
            and values[2:] == [0, 1], "fixture component values differ")
    uri = urlsplit(parts[6])
    require(uri.scheme == "file" and not uri.netloc and not uri.query and not uri.fragment
            and Path(unquote(uri.path)).resolve() == jar.resolve(), "implementation came from another code source")
    if mode == "default":
        require(1 <= values[0] <= 65535, "socket process id is not a port")
    return dict(mode=mode, implementation=implementation, component_id=values[0], origin=parts[6])


def validate_rows(mode, report, rows, members, leader):
    if mode == "uuid":
        require(rows == [], "UUID fixture unexpectedly listens on TCP")
    else:
        require(len(rows) == 1 and rows[0]["pid"] in members and rows[0]["pgid"] == leader
                and rows[0]["address"] == f"127.0.0.1:{report['component_id']}",
                "component id and unique owned listener differ")


def limits():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (8 * 1024**2, 8 * 1024**2))


def managed(argv, env, directory, budget, observe):
    result = dict(passed=False, error=None, samples=[],
                  argv_sha256=hashlib.sha256(json.dumps(argv, separators=(",", ":")).encode()).hexdigest())
    started = time.monotonic()
    result["started_monotonic"] = started
    with (directory / "process.log").open("xb") as log:
        process = subprocess.Popen(argv, cwd=directory, env=env, stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                                   preexec_fn=limits)
        result["leader"] = process.pid
        try:
            observe(process, result, started + budget)
        except Exception as error:
            result["error"] = type(error).__name__ + ": " + str(error)
        finally:
            try:
                result["signals"] = p.stop_group(process)
                result.update(cleanup_verified=True, group_empty=True, exit=process.returncode)
            except Exception as error:
                result.update(cleanup_verified=False, group_empty=None, exit=process.poll(),
                              error="cleanup unknown: " + type(error).__name__)
                (directory / "cleanup-unverified.json").write_text(json.dumps(result) + "\n")
    result["elapsed"] = round(time.monotonic() - started, 3)
    result["passed"] = result["error"] is None and result["cleanup_verified"]
    (directory / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def java_options(directory):
    for name in ("home", "tmp"):
        (directory / name).mkdir(mode=0o700)
    return ["-Xms32m", "-Xmx512m", "-XX:MaxMetaspaceSize=256m", "-XX:ActiveProcessorCount=2",
            "-XX:+DisableAttachMechanism", "-XX:-UsePerfData", "-Djava.net.preferIPv4Stack=true",
            "-XX:-CreateCoredumpOnCrash", "-XX:-HeapDumpOnOutOfMemoryError",
            "-Duser.home=" + str(directory / "home"), "-Djava.io.tmpdir=" + str(directory / "tmp"),
            "-XX:ErrorFile=" + str(directory / "hs_err_pid%p.log")]


def run_mode(mode, java, cp, directory, jar):
    require(mode in ("default", "uuid"), "unknown fixture mode")
    directory.mkdir(mode=0o700)
    flags = java_options(directory)
    if mode == "uuid":
        flags += ["-D" + PROPERTY + "=" + PREFIX + "UuidProcessId"]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "TMPDIR": str(directory / "tmp")}
    argv = [str(java / "bin/java"), *flags, "-cp", cp, "ProcessIdFixture", mode]

    def observe(process, result, deadline):
        ready = directory / "ready.txt"
        while True:
            require(process.poll() is None, "fixture exited before ready")
            if ready.exists() or ready.is_symlink():
                require(not ready.is_symlink() and ready.is_file() and ready.stat().st_size <= 4096, "unsafe fixture output")
                raw = ready.read_bytes()
                if raw.endswith(b"\n"):
                    break
            time.sleep(p.time_left(deadline, .05))
        p.time_left(deadline)
        result["component"] = parse_ready(raw, mode, jar)
        for _ in range(2):
            elapsed = lambda: round(time.monotonic() - result["started_monotonic"], 6)
            sample = dict(started=elapsed())
            result["samples"].append(sample)
            sample["members"] = p.group_members(process.pid, deadline)
            sample["members_observed"] = elapsed()
            require(process.poll() is None and process.pid in sample["members"], "fixture ownership/liveness lost")
            sample["listeners_started"] = elapsed()
            sample["rows"] = p.listeners(sample["members"], deadline)
            sample["listeners_observed"] = elapsed()
            if mode == "default":
                sample["port_started"] = elapsed()
                sample["port_owners"] = p.port_owners(result["component"]["component_id"], deadline)
                sample["port_observed"] = elapsed()
            validate_rows(mode, result["component"], sample["rows"], sample["members"], process.pid)
            if mode == "default":
                p.verify_port_owner(sample["port_owners"], result["component"]["component_id"], sample["members"], process.pid)
            require(process.poll() is None, "fixture exited during observation")
            p.time_left(deadline)
            time.sleep(p.time_left(deadline, .05))
    result = managed(argv, env, directory, 15, observe)
    if result["passed"]:
        result["passed"] = result["signals"] == ["SIGTERM"] and result["exit"] in (0, 143, -15)
        if mode == "default":
            port = result["component"]["component_id"]
            try:
                result["port_released"] = p.port_owners(port) == [] and p.port_available(port)
                result["passed"] = result["passed"] and result["port_released"]
            except Exception as error:
                result.update(passed=False, port_released=None, error="port cleanup unknown: " + type(error).__name__)
        (directory / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()
    root = checked_root(args.work_root)
    require(subprocess.check_output(["/usr/bin/uname", "-sm"], text=True).strip() == "Darwin arm64", "unadmitted platform")
    os.umask(0o077)
    root.mkdir(mode=0o700)
    kc, java = p.prepare(args.cache.resolve(), root)
    jars = component_paths(kc)
    before = p.tree_snapshot(java)
    classes = root / "classes"
    classes.mkdir(mode=0o700)
    compile_dir = root / "compile"
    compile_dir.mkdir(mode=0o700)
    flags = java_options(compile_dir)
    cp = os.pathsep.join(map(str, jars))
    argv = [str(java / "bin/javac"), *("-J" + f for f in flags), "--release", "21", "-proc:none", "-g:none",
            "-cp", cp, "-d", str(classes), str(FIXTURE)]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "TMPDIR": str(compile_dir / "tmp")}
    def compiled(process, result, deadline):
        require(process.wait(timeout=p.time_left(deadline, 30)) == 0, "fixture compile failed")
    summary = dict(compilation=managed(argv, env, compile_dir, 30, compiled), modes=[])
    if summary["compilation"]["passed"]:
        require({c.name for c in classes.iterdir()} == {"ProcessIdFixture.class"}, "unexpected compiler output")
        class_digest = p.digest(classes / "ProcessIdFixture.class")
        cp = os.pathsep.join(map(str, [classes, *jars]))
        for mode in ("default", "uuid"):
            component_paths(kc)
            require(p.digest(classes / "ProcessIdFixture.class") == class_digest, "compiled fixture drift")
            outcome = run_mode(mode, java, cp, root / mode, jars[0])
            summary["modes"].append(outcome)
            if not outcome["passed"]:
                break
    verified = summary["compilation"]["cleanup_verified"] and all(m["cleanup_verified"] for m in summary["modes"])
    summary["jdk_unchanged"] = p.tree_snapshot(java) == before if verified else None
    summary["passed"] = len(summary["modes"]) == 2 and all(m["passed"] for m in summary["modes"]) and summary["jdk_unchanged"]
    (root / "result.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"passed": summary["passed"], "modes": len(summary["modes"]), "jdk_unchanged": summary["jdk_unchanged"]}))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
