"""One bounded Process-SPI observation; no authentication or governance claims."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import unquote, urlsplit
import zipfile

SPEC = importlib.util.spec_from_file_location("runtime_properties_helpers", Path(__file__).with_name("runtime_properties_probe.py"))
r = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(r)
n, p = r.n, r.p
ROOT = p.ROOT
RUNS = ROOT / "plans/contract_foundation/.checks/ct196-20261030"
OBSERVER = "org.veronica.diagnostics.FirstUseProcess"
MEMBER = OBSERVER.replace(".", "/") + ".class"
SOURCES = [Path(__file__).with_name(name) for name in ("FirstUseProcess.java", "FirstUseFixture.java")]
STARTUP_LOCK = Path(__file__).with_name("startup.lock.json")


def checked_root(path):
    n.require(path.parent.is_dir() and path.parent.resolve() == RUNS.resolve()
              and not path.exists() and not path.is_symlink()
              and not any(q.is_symlink() for q in (path.parent, *path.parent.parents)), "new direct private CT196 root required")
    return path.resolve()


def same_source(uri, expected):
    value = urlsplit(uri)
    return (value.scheme == "file" and not value.netloc and not value.query and not value.fragment
            and Path(unquote(value.path)).resolve() == expected.resolve())


def integer(text, low, high):
    value = int(text)
    n.require(str(value) == text and low <= value <= high, "noncanonical observation integer")
    return value


def parse_record(raw, pid, observer, narayana):
    n.require(len(raw) <= 16384 and raw.endswith(b"\n") and b"\r" not in raw, "record bound/framing")
    lines = raw.decode("utf8").splitlines()
    header = lines[0].split("\t")
    n.require(len(header) == 8 and header[0] == "CT196", "record header")
    n.require(integer(header[1], 1, 2**63 - 1) == pid, "record owner differs")
    value = integer(header[2], -(2**31), 2**31 - 1)
    thread = integer(header[3], 1, 2**63 - 1)
    nanos = integer(header[4], -(2**63), 2**63 - 1)
    n.require(header[5] in ("true", "false") and same_source(header[6], observer)
              and same_source(header[7], narayana), "record truncation/origin differs")
    n.require(1 <= len(lines) - 1 <= 32 and (header[5] == "false" or len(lines) == 33), "record frame count")
    frames = []
    for line in lines[1:]:
        fields = line.split("\t")
        n.require(len(fields) == 4 and fields[0] == "F"
                  and re.fullmatch(r"[A-Za-z0-9_.$/]+", fields[1])
                  and re.fullmatch(r"[A-Za-z0-9_$<>]+", fields[2]) and fields[3], "invalid stack frame")
        frames.append(dict(type=fields[1], method=fields[2], origin=fields[3]))
    n.require(any(f["type"].startswith("com.arjuna.") and same_source(f["origin"], narayana) for f in frames),
              "original Narayana caller not witnessed")
    return dict(pid=pid, component_id=value, thread_id=thread, nano_time=nanos,
                truncated=header[5] == "true", observer_origin=header[6], uuid_origin=header[7], frames=frames)


def read_record(directory, pid, observer, narayana):
    n.require(directory.is_dir() and not any(q.is_symlink() for q in (directory, *directory.parents)), "unsafe record directory")
    files = list(directory.iterdir())
    n.require(len(files) == 1 and files[0].name == f"first-use.{pid}.tsv" and files[0].is_file()
              and not files[0].is_symlink() and files[0].stat().st_size <= 16384, "missing/ambiguous/unsafe first-use record")
    return parse_record(files[0].read_bytes(), pid, observer, narayana)


def component(java, classes, jars, directory):
    directory.mkdir(mode=0o700)
    records = directory / "first-use"
    records.mkdir(mode=0o700)
    flags = [*n.java_options(directory), "-D" + n.PROPERTY + "=" + OBSERVER,
             "-Dveronica.diagnostic.dir=" + str(records), "-Dorg.jboss.logging.provider=jdk"]
    argv = [str(java / "bin/java"), *flags, "-cp", os.pathsep.join(map(str, [classes, *jars])), "FirstUseFixture"]

    def observe(process, result, deadline):
        ready = directory / "ready.txt"
        while True:
            n.require(process.poll() is None, "component exited before ready")
            if ready.exists() or ready.is_symlink():
                n.require(ready.is_file() and not ready.is_symlink() and ready.stat().st_size <= 128, "unsafe ready")
                raw = ready.read_bytes()
                if raw.endswith(b"\n"):
                    break
            time.sleep(p.time_left(deadline, .05))
        witness = read_record(records, process.pid, classes, jars[2])
        n.require(raw == f"CT196_READY\t{process.pid}\t{witness['component_id']}\n".encode(), "component value/owner differs")
        first = witness["frames"][0]
        n.require(first["type"] == "com.arjuna.ats.arjuna.utils.Utility" and first["method"] == "getpid"
                  and same_source(first["origin"], jars[2]),
                  "component original first caller differs")
        result["first_use"] = witness
        for _ in range(2):
            elapsed = lambda: round(time.monotonic() - result["started_monotonic"], 6)
            sample = dict(started=elapsed())
            result["samples"].append(sample)
            sample["members"] = p.group_members(process.pid, deadline)
            sample["members_observed"] = elapsed()
            n.require(process.poll() is None and process.pid in sample["members"], "component ownership/liveness lost")
            sample["listeners_started"] = elapsed()
            sample["rows"] = p.listeners(sample["members"], deadline)
            sample["listeners_observed"] = elapsed()
            n.require(sample["rows"] == [] and process.poll() is None, "component unexpectedly listens/exited")
            time.sleep(p.time_left(deadline, .05))

    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "TMPDIR": str(directory / "tmp")}
    result = n.managed(argv, env, directory, 15, observe)
    if result["passed"] and not (result["signals"] == ["SIGTERM"] and result["exit"] in (0, 143, -15)):
        result.update(passed=False, error="normal component stop required")
        (directory / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def package_observer(kc, classes):
    script = json.loads(STARTUP_LOCK.read_text())
    target = kc / "bin/kc.sh"
    n.require(script["member"] == "keycloak-26.8.1/bin/kc.sh" and target.stat().st_size == script["size"]
              and p.digest(target) == script["sha256"], "original launcher drift")
    for jar in kc.rglob("*.jar"):
        with zipfile.ZipFile(jar) as archive:
            n.require(not any(name.startswith("org/veronica/diagnostics/") for name in archive.namelist()), "original namespace collision")
    output = kc / "providers/ct196-first-use.jar"
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr(MEMBER, (classes / MEMBER).read_bytes())
    with zipfile.ZipFile(output) as archive:
        n.require(archive.namelist() == [MEMBER] and archive.read(MEMBER) == (classes / MEMBER).read_bytes(), "diagnostic JAR differs")
    return output


def application(kc, java, directory, observer, narayana):
    directory.mkdir(mode=0o700)
    records = directory / "first-use"
    records.mkdir(mode=0o700)
    flags = [*n.java_options(directory), "-D" + n.PROPERTY + "=" + OBSERVER,
             "-Dveronica.diagnostic.dir=" + str(records)]
    n.require(not any(any(c.isspace() for c in flag) or "'" in flag for flag in flags), "unsafe original shell option")
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "JAVA": str(java / "bin/java"),
           "JAVA_HOME": str(java), "JAVA_OPTS": " ".join(flags), "TMPDIR": str(directory / "tmp")}
    port = p.free_port()
    argv = ["/bin/sh", str(kc / "bin/kc.sh"), "start-dev", "--http-host=127.0.0.1",
            f"--http-port={port}", f"--hostname=http://127.0.0.1:{port}", "--hostname-strict=true",
            "--cache=local", "--db=dev-mem", "--health-enabled=false", "--metrics-enabled=false",
            "--http-management-host=127.0.0.1"]
    launch = {name: hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()
              for name, value in [("argv_sha256", argv), ("env_sha256", env)]}
    with (directory / "launch.json").open("x") as stream:
        json.dump(launch, stream)
        stream.write("\n")
    result = p.supervise(argv, env, directory, port, startup_timeout=120, grace=5)
    result["launch"] = launch
    if result["cleanup_verified"]:
        try:
            readiness = [s for s in result["samples"] if s["phase"] == "readiness"]
            n.require(result["passed"] and len(readiness) == 1 and len(readiness[0]["listeners"]) == 1,
                      "application did not reach strict readiness")
            pid = readiness[0]["listeners"][0]["pid"]
            result["first_use"] = read_record(records, pid, observer, narayana)
        except Exception as error:
            result.update(passed=False, observation_error=type(error).__name__ + ": " + str(error))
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
    jars = r.components(kc)
    before = p.tree_snapshot(java)
    classes, compile_root = root / "classes", root / "compile"
    classes.mkdir(mode=0o700)
    compile_root.mkdir(mode=0o700)
    argv = [str(java / "bin/javac"), *("-J" + f for f in n.java_options(compile_root)),
            "--release", "21", "-proc:none", "-g:none", "-cp", os.pathsep.join(map(str, jars)),
            "-d", str(classes), *map(str, SOURCES)]
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "TMPDIR": str(compile_root / "tmp")}

    def compiled(process, result, deadline):
        n.require(process.wait(timeout=p.time_left(deadline, 30)) == 0, "diagnostic compile failed")

    summary = dict(compilation=n.managed(argv, env, compile_root, 30, compiled), component=None, application=None, error=None)
    try:
        if summary["compilation"]["passed"]:
            expected = {MEMBER, "FirstUseFixture.class"}
            n.require(not any(q.is_symlink() for q in classes.rglob("*"))
                      and {str(q.relative_to(classes)) for q in classes.rglob("*") if q.is_file()} == expected,
                      "unexpected compiled classes/resources")
            class_hashes = {name: p.digest(classes / name) for name in expected}
            summary["compiled_classes"] = class_hashes
            summary["component"] = component(java, classes, jars, root / "component")
            if summary["component"]["passed"]:
                n.require(class_hashes == {name: p.digest(classes / name) for name in expected}, "compiled class drift")
                observer = package_observer(kc, classes)
                observer_hash = p.digest(observer)
                r.components(kc)
                summary["application"] = application(kc, java, root / "application", observer, jars[2])
                if summary["application"]["cleanup_verified"]:
                    n.require(p.digest(observer) == observer_hash, "diagnostic JAR drift")
                    summary["observer_jar_sha256"] = observer_hash
                    r.components(kc)
    except Exception as error:
        summary["error"] = type(error).__name__ + ": " + str(error)
    outcomes = [summary[k] for k in ("compilation", "component", "application") if summary[k] is not None]
    cleaned = all(outcome["cleanup_verified"] for outcome in outcomes)
    summary["jdk_unchanged"] = p.tree_snapshot(java) == before if cleaned else None
    summary["passed"] = (len(outcomes) == 3 and all(outcome["passed"] for outcome in outcomes)
                         and summary["jdk_unchanged"] and summary["error"] is None)
    (root / "result.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({key: summary[key] for key in ("passed", "error", "jdk_unchanged")}))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
