"""Bounded local Keycloak lifecycle probe; no authentication or platform facts."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import resource
import signal
import socket
import stat
import subprocess
import tarfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "tools/auth_probe/artifacts.lock.json"
OWNED_RUNS = ROOT / "plans/contract_foundation/.checks/ct192-20261029"


class ProbeFailure(RuntimeError):
    pass


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def time_left(deadline, maximum=5):
    if deadline is None:
        return maximum
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ProbeFailure("startup deadline")
    return min(maximum, remaining)


def group_members(pgid, deadline=None):
    result = subprocess.run(["/bin/ps", "-axo", "pid=,pgid="], capture_output=True,
                            text=True, check=True, timeout=time_left(deadline))
    return [int(fields[0]) for line in result.stdout.splitlines()
            if len(fields := line.split()) == 2 and fields[1] == str(pgid)]


def parse_listener_rows(output):
    """Parse lsof process/file sets; a missing association is not an empty set."""
    rows = []
    pid = pgid = fd = None
    named = False
    identities = set()
    processes = set()
    for line in output.splitlines():
        field, value = line[:1], line[1:]
        if field in ("p", "g", "f"):
            if not value.isascii() or not value.isdecimal():
                raise ProbeFailure("invalid numeric listener field")
            number = int(value)
            if field == "p":
                if number <= 0 or number in processes or (pid is not None and not named):
                    raise ProbeFailure("incomplete listener process set")
                processes.add(number)
                pid, pgid, fd, named = number, None, None, False
            elif field == "g":
                if pid is None or pgid is not None or fd is not None or number <= 0:
                    raise ProbeFailure("ambiguous listener process group")
                pgid = number
            else:
                if pgid is None or (fd is not None and not named):
                    raise ProbeFailure("incomplete listener file set")
                fd, named = number, False
        elif field == "n":
            if fd is None or named or not value or (pid, fd) in identities:
                raise ProbeFailure("ambiguous listener address association")
            identities.add((pid, fd))
            rows.append({"pid": pid, "pgid": pgid, "fd": fd, "address": value})
            named = True
        else:
            raise ProbeFailure("unexpected listener field")
    if output and not named:
        raise ProbeFailure("incomplete listener output")
    return rows


def tcp_listeners(selection, deadline=None):
    result = subprocess.run(["/usr/sbin/lsof", "-nP", "-a", *selection,
                             "-sTCP:LISTEN", "-Fpgfn"],
                            capture_output=True, text=True, timeout=time_left(deadline))
    if result.stderr or not ((result.returncode == 0 and result.stdout) or
                             (result.returncode == 1 and not result.stdout)):
        raise ProbeFailure("listener observation unavailable")
    return parse_listener_rows(result.stdout)


def listeners(pids, deadline=None):
    return tcp_listeners(["-p", ",".join(map(str, pids)), "-iTCP"], deadline) if pids else []


def stop_group(process, grace=3):
    signals = []
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if not group_members(process.pid):
            break
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            continue
        signals.append(sig.name)
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline:
            if process.returncode is None:
                try:
                    process.wait(timeout=.03)
                except subprocess.TimeoutExpired:
                    pass
            if not group_members(process.pid):
                break
            time.sleep(.03)
    if process.returncode is None:
        process.wait(timeout=grace)
    if group_members(process.pid):
        raise ProbeFailure("owned process group remains; preserve instance")
    return signals


def port_available(port):
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def port_owners(port, deadline=None):
    return tcp_listeners([f"-iTCP:{port}"], deadline)


def verify_port_owner(rows, port, ids, pgid):
    if len(rows) != 1 or rows[0]["pid"] not in ids or rows[0]["pgid"] != pgid or rows[0]["address"] != f"127.0.0.1:{port}":
        raise ProbeFailure("selected port is not exclusively owned in visible listener evidence")


def unique_json(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ProbeFailure("ambiguous duplicate JSON key")
        result[key] = value
    return result


def reject_constant(value):
    raise ProbeFailure("non-finite JSON constant")


def discovery(port, timeout=1):
    """Use the existing OS curl for a total HTTP deadline and streamed size cap."""
    result = subprocess.run(["/usr/bin/curl", "-q", "--silent", "--noproxy", "*",
                             "--proto", "=http", "--max-time", str(timeout),
                             "--connect-timeout", str(timeout), "--max-filesize", "65536",
                             "--write-out", "\n%{http_code}",
                             f"http://127.0.0.1:{port}/realms/master/.well-known/openid-configuration"],
                            stdin=subprocess.DEVNULL, capture_output=True,
                            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C"},
                            timeout=timeout)
    if result.returncode or result.stderr:
        raise ProbeFailure("bounded discovery transport failed")
    raw, sep, status_code = result.stdout.rpartition(b"\n")
    if not sep or status_code != b"200" or len(raw) > 65536:
        raise ProbeFailure("discovery status/body bound")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_json, parse_constant=reject_constant)
    expected = f"http://127.0.0.1:{port}/realms/master"
    if not isinstance(data, dict) or data.get("issuer") != expected or data.get("token_endpoint") != expected + "/protocol/openid-connect/token":
        raise ProbeFailure("discovery differs from preselected issuer/endpoints")
    return {"issuer": expected, "token_endpoint_verified": True}


def record_expectation(argv, directory, port):
    """Write a new prelaunch intention; this is neither a launch nor authentication."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ProbeFailure("invalid preselected TCP port")
    origin = f"http://127.0.0.1:{port}"
    issuer = origin + "/realms/master"
    expected = {
        "phase": "prelaunch", "bind_host": "127.0.0.1", "http_port": port,
        "origin": origin, "discovery_url": issuer + "/.well-known/openid-configuration",
        "issuer": issuer, "token_endpoint": issuer + "/protocol/openid-connect/token",
        "allowed_listeners": [f"127.0.0.1:{port}"],
        "argv_sha256": hashlib.sha256(json.dumps(argv, ensure_ascii=True,
                                                separators=(",", ":")).encode("utf-8")).hexdigest(),
    }
    fd = os.open(directory / "expected.json", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(expected, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    return expected


def supervise(argv, env, directory, port, *, startup_timeout=120, grace=3, on_ready=None):
    """Stop and verify the owned group on every post-launch return path."""
    argv = tuple(argv)
    expected = record_expectation(argv, directory, port)
    if not port_available(port):
        raise ProbeFailure("port already occupied; nothing launched")
    result = {"expected": expected, "ready": False, "samples": [], "error": None, "signals": []}
    started = time.monotonic()
    deadline = started + startup_timeout

    def limits():
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_FSIZE, (8 * 1024**2, 8 * 1024**2))

    with (directory / "server.log").open("xb") as log:
        process = subprocess.Popen(argv, cwd=directory, env=env, stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=subprocess.STDOUT,
                                   start_new_session=True, preexec_fn=limits)
        result["leader"] = process.pid

        def elapsed():
            return round(time.monotonic() - started, 6)

        def sample(phase):
            entry = {"phase": phase, "started": elapsed()}
            result["samples"].append(entry)
            entry["members"] = group_members(process.pid, deadline)
            entry["members_observed"] = elapsed()
            if entry["members"]:
                entry["listeners_started"] = elapsed()
                entry["listeners"] = listeners(entry["members"], deadline)
                entry["listeners_observed"] = elapsed()
            else:
                entry["listeners_skipped"] = "empty-members"
                entry["listeners"] = []
            capture_port(entry, refresh_members=(phase == "readiness"))
            rows = entry["listeners"]
            if rows and (len(rows) != 1 or rows[0]["address"] != f"127.0.0.1:{port}" or
                         rows[0]["pid"] not in entry["members"] or rows[0]["pgid"] != process.pid):
                raise ProbeFailure("unexpected owned listener")
            return entry

        def capture_port(entry, refresh_members=False):
            if refresh_members:
                entry["port_members_started"] = elapsed()
                entry["port_members"] = group_members(process.pid, deadline)
                entry["port_members_observed"] = elapsed()
            else:
                entry["port_members"] = entry["members"]
            entry["port_started"] = elapsed()
            entry["port_owners"] = port_owners(port, deadline)
            entry["port_observed"] = elapsed()

        try:
            while time.monotonic() < deadline:
                current = sample("startup")
                if process.poll() is not None:
                    raise ProbeFailure("server exited before readiness")
                if current["listeners"]:
                    verify_port_owner(current["port_owners"], port, current["port_members"], process.pid)
                    # Observation proves ownership only at that sample, not OS isolation.
                    result["discovery"] = discovery(port, time_left(deadline, 1))
                    current = sample("readiness")
                    if not current["listeners"] or process.poll() is not None:
                        raise ProbeFailure("listener ownership lost at readiness")
                    verify_port_owner(current["port_owners"], port, current["port_members"], process.pid)
                    time_left(deadline)
                    result["ready"] = True
                    break
                time.sleep(time_left(deadline, .5))
            if not result["ready"]:
                raise ProbeFailure("startup deadline")
            if on_ready is not None:
                # A trusted, bounded operation; existing lifecycle-only calls are unchanged.
                deadline = time.monotonic() + 30

                def checkpoint():
                    entry = sample("operation")
                    if not entry["listeners"] or process.poll() is not None:
                        raise ProbeFailure("listener ownership lost during operation")
                    verify_port_owner(entry["port_owners"], port, entry["port_members"], process.pid)
                    time_left(deadline)

                checkpoint()
                result["operation"] = on_ready(checkpoint, deadline)
                checkpoint()
        except Exception as error:
            result["error"] = type(error).__name__ + ": " + str(error)
        finally:
            try:
                result["signals"] = stop_group(process, grace)
            except Exception as cleanup_error:
                result.update(cleanup_verified=False, group_empty=None, port_released=None,
                              exit=process.poll(), passed=False,
                              error="cleanup unverified: " + type(cleanup_error).__name__)
                (directory / "cleanup-unverified.json").write_text(json.dumps({
                    "leader": process.pid, "expected": expected,
                    "error_type": type(cleanup_error).__name__, "preserve_instance": True}) + "\n")
                result["elapsed"] = round(time.monotonic() - started, 3)
                return result
            result["cleanup_verified"] = True
            result["exit"] = process.returncode
            result["group_empty"] = True
            result["port_released"] = port_available(port)
        if result["ready"] and "SIGTERM" not in result["signals"]:
            result["error"] = "controlled TERM not issued"
        if "SIGKILL" in result["signals"] and result["ready"]:
            result["error"] = "graceful shutdown required forced kill"
        if result["ready"] and result["exit"] not in (0, 143, -signal.SIGTERM):
            result["error"] = "unexpected shutdown exit status"
        if not result["port_released"]:
            result["error"] = "port not released; do not terminate any competitor"
    result["elapsed"] = round(time.monotonic() - started, 3)
    result["passed"] = bool(result["ready"] and not result["error"] and result["port_released"])
    return result


def checked_name(name, prefix):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or ".." in path.parts or path.parts[0] != prefix or "\\" in name or any(ord(c) < 32 for c in name):
        raise ProbeFailure("unsafe archive path")
    return str(path)


def prepare(cache, directory):
    artifacts = json.loads(CATALOG.read_text())["artifacts"]
    for artifact in artifacts:
        path = cache / artifact["filename"]
        if path.is_symlink() or not path.is_file() or path.stat().st_size != artifact["size"] or digest(path) != artifact["sha256"]:
            raise ProbeFailure("exact artifact mismatch")
    total = 0
    with zipfile.ZipFile(cache / artifacts[0]["filename"]) as archive:
        members = archive.infolist()
        names = [checked_name(m.filename, "keycloak-26.8.1") for m in members]
        if len(names) > 50000 or len(set(n.casefold() for n in names)) != len(names):
            raise ProbeFailure("duplicate/oversized archive")
        for member in members:
            mode = member.external_attr >> 16
            if stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR) or mode & 0o6000 or member.file_size > 256 * 1024**2:
                raise ProbeFailure("unsafe ZIP member")
            total += member.file_size
        if total > 2 * 1024**3:
            raise ProbeFailure("expanded size limit")
        archive.extractall(directory / "keycloak")
    with tarfile.open(cache / artifacts[1]["filename"], "r:gz") as archive:
        members = archive.getmembers()
        names = [checked_name(m.name, "jdk-21.0.13+9") for m in members]
        if len(names) > 50000 or len(set(n.casefold() for n in names)) != len(names):
            raise ProbeFailure("duplicate/oversized archive")
        for member in members:
            if not (member.isfile() or member.isdir()) or member.size > 256 * 1024**2 or (member.isfile() and member.mode & 0o6000):
                raise ProbeFailure("unsafe TAR member")
            total += member.size
        if total > 2 * 1024**3:
            raise ProbeFailure("expanded size limit")
        archive.extractall(directory / "jdk", filter="data")
    for path in directory.rglob("*"):
        if path.is_symlink() or stat.S_IMODE(path.stat().st_mode) & 0o6022:
            raise ProbeFailure("unsafe extracted mode/type")
    return directory / "keycloak/keycloak-26.8.1", directory / "jdk/jdk-21.0.13+9/Contents/Home"


def tree_snapshot(root):
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ProbeFailure("unexpected source type")
        result[str(path.relative_to(root))] = [stat.S_IMODE(path.stat().st_mode), digest(path) if path.is_file() else None]
    return result


def checked_work_root(path):
    if not path.parent.is_dir() or not path.parent.resolve().is_relative_to(OWNED_RUNS.resolve()) or path.exists() or path.is_symlink():
        raise ProbeFailure("work-root must be new inside the CT192 owned scratch")
    return path.resolve()


def native_launch(kc, java, directory, port, flags, *, explicit_java=True):
    """Build the common private start-dev invocation; does not launch or write."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ProbeFailure("invalid preselected TCP port")
    if any(any(c.isspace() for c in flag) or "'" in flag for flag in flags):
        raise ProbeFailure("wrapper JAVA_OPTS paths must not require shell interpolation")
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C"}
    if explicit_java:
        env["JAVA"] = str(java / "bin/java")
    env.update(JAVA_HOME=str(java), JAVA_OPTS=" ".join(flags), TMPDIR=str(directory / "tmp"))
    argv = ["/bin/sh", str(kc / "bin/kc.sh"), "start-dev", "--http-host=127.0.0.1",
            f"--http-port={port}", f"--hostname=http://127.0.0.1:{port}", "--hostname-strict=true",
            "--cache=local", "--db=dev-mem", "--health-enabled=false", "--metrics-enabled=false",
            "--http-management-host=127.0.0.1"]
    return argv, env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()
    args.work_root = checked_work_root(args.work_root)
    if subprocess.check_output(["/usr/bin/uname", "-sm"], text=True).strip() != "Darwin arm64":
        parser.error("only the selected Darwin arm64 toolchain is admitted")
    args.work_root = args.work_root.resolve()
    args.cache = args.cache.resolve()
    os.umask(0o077)
    args.work_root.mkdir(mode=0o700)
    kc, java = prepare(args.cache, args.work_root)
    before = tree_snapshot(java)
    for name in ("home", "tmp"):
        (args.work_root / name).mkdir(mode=0o700)
    port = free_port()
    flags = ["-Xms64m", "-Xmx512m", "-XX:MaxMetaspaceSize=256m", "-XX:ActiveProcessorCount=2",
             "-XX:+DisableAttachMechanism", "-XX:-UsePerfData", "-Djava.net.preferIPv4Stack=true", "-XX:-CreateCoredumpOnCrash",
             "-XX:-HeapDumpOnOutOfMemoryError", "-Duser.home=" + str(args.work_root / "home"),
             "-Djava.io.tmpdir=" + str(args.work_root / "tmp"),
             "-XX:ErrorFile=" + str(args.work_root / "hs_err_pid%p.log")]
    argv, env = native_launch(kc, java, args.work_root, port, flags, explicit_java=False)
    print("Starting one bounded loopback fixture; no operator credentials", flush=True)
    report = supervise(argv, env, args.work_root, port)
    report["jdk_unchanged"] = tree_snapshot(java) == before if report.get("cleanup_verified") else None
    report["passed"] = report["passed"] and report["jdk_unchanged"]
    (args.work_root / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("passed", "ready", "error", "signals", "exit", "group_empty", "port_released", "jdk_unchanged", "elapsed")}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
