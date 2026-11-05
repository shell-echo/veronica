"""Bounded fixture runner. SDK fixtures require a fresh successful OS probe.

No real metadata paths, current mode, installation or fallback are supported.
The caller must complete independent execution review before the SDK phase.
"""
import argparse
import json
import os
from pathlib import Path
import resource
import selectors
import signal
import socket
import subprocess
import sys
import time

SOURCE = Path(__file__).resolve().parent
REPO = SOURCE.parents[1]
CHECKS = REPO / "plans/contract_foundation/.checks/ct259-20261105"
PYTHON = REPO / "tools/tuf_probe/.venv/bin/python"
sys.path.insert(0, str(SOURCE.parent))
from registry_probe.adapter import ExecutionBlocked, require_execution_admission

OS_CHECKS = {"allowed_read", "denied_read", "denied_write", "denied_network",
             "denied_fork", "denied_exec"}


class OSPreflightBlocked(RuntimeError):
    pass


def os_preflight_passed(result):
    if result.get("returncode") != 0 or result.get("termination_reason"):
        return False
    try:
        checks = json.loads(result["stdout"])
    except (KeyError, TypeError, ValueError):
        return False
    return (type(checks) is dict and set(checks) == OS_CHECKS
            and all(type(value) is bool and value for value in checks.values()))


def after_os_probe(result, action):
    if not os_preflight_passed(result):
        raise OSPreflightBlocked("OS isolation/startup not established; SDK not started")
    return action()


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
    resource.setrlimit(resource.RLIMIT_FSIZE, (65536, 65536))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def _group_alive(pgid):
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    return True


def stop_owned_group(proc):
    """Clean our new session even if its leader has already exited."""
    for signum, grace in ((signal.SIGTERM, 3), (signal.SIGKILL, 2)):
        proc.poll()  # Reap the leader before checking whether its group remains.
        if not _group_alive(proc.pid):
            break
        try:
            os.killpg(proc.pid, signum)
        except ProcessLookupError:
            break
        deadline = time.monotonic() + grace
        while True:
            proc.poll()
            if not _group_alive(proc.pid) or time.monotonic() >= deadline:
                break
            time.sleep(0.01)
    return proc.poll() is not None and not _group_alive(proc.pid)


def bounded(command, env):
    start = time.monotonic()
    proc = subprocess.Popen(command, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True, preexec_fn=_limits)
    streams = {"stdout": bytearray(), "stderr": bytearray()}
    selector = selectors.DefaultSelector()
    for label, stream in (("stdout", proc.stdout), ("stderr", proc.stderr)):
        os.set_blocking(stream.fileno(), False)
        selector.register(stream, selectors.EVENT_READ, label)
    reason = None
    peak = None
    next_rss = start
    try:
        while selector.get_map() or proc.poll() is None:
            now = time.monotonic()
            if now - start > 45:
                reason = "wall deadline"
                break
            if proc.poll() is None and now >= next_rss:
                remaining = max(0.001, 45 - (now - start))
                sample = subprocess.run(["/bin/ps", "-o", "rss=", "-p", str(proc.pid)],
                                        env=env, capture_output=True,
                                        timeout=min(0.25, remaining))
                if sample.returncode == 0 and sample.stdout.strip():
                    rss = int(sample.stdout.strip())
                    peak = max(peak or 0, rss)
                    if rss > 512 * 1024:
                        reason = "sampled RSS limit"
                        break
                next_rss = now + 0.2
            for key, _ in selector.select(0.05):
                chunk = os.read(key.fileobj.fileno(), 8192)
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                target = streams[key.data]
                available = 65536 - len(target)
                target.extend(chunk[:available])
                if len(chunk) > available:
                    reason = "output limit"
                    break
            if reason:
                break
    except BaseException:
        reason = "parent interrupted or monitor failure"
        raise
    finally:
        selector.close()
        group_ended = stop_owned_group(proc)
        proc.stdout.close()
        proc.stderr.close()
    if not group_ended:
        reason = reason or "owned process group not confirmed stopped"
    return {"command": command, "returncode": proc.returncode,
            "stdout": streams["stdout"].decode("utf-8", errors="replace"),
            "stderr": streams["stderr"].decode("utf-8", errors="replace"),
            "termination_reason": reason, "elapsed_seconds": time.monotonic() - start,
            "sampled_peak_RSS_KiB": peak, "memory_limit_kind": "parent sampling, not kernel hard limit",
            "leader_ended": proc.poll() is not None,
            "ended": group_ended}


def sandbox_prefix(work):
    params = {"PYTHON_VENV": str(PYTHON), "PYTHON_REAL": str(PYTHON.resolve()),
              "RUNTIME": str(PYTHON.resolve().parents[1]),
              "VENV": str(PYTHON.parent.parent.resolve()), "SOURCE": str(SOURCE),
              "ALLOWED": str(work / "allowed"),
              "LOCK": str(REPO / "tools/tuf_probe/requirements.lock")}
    command = ["/usr/bin/sandbox-exec", "-f", str(SOURCE / "sandbox.sb")]
    for key, value in params.items():
        command.extend(["-D", key + "=" + value])
    return command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True, choices=("policy", "sdk"))
    args = parser.parse_args()
    if args.phase == "sdk":
        try:
            require_execution_admission()
        except ExecutionBlocked as exc:
            parser.exit(78, str(exc) + "\n")
    if (not CHECKS.is_dir() or CHECKS.resolve() != CHECKS
            or CHECKS.stat().st_uid != os.getuid() or CHECKS.stat().st_mode & 0o077):
        raise RuntimeError("use the existing private owned checks directory; no symlink")
    work = CHECKS / (args.phase + "-" + str(time.time_ns()))
    work.mkdir(mode=0o700)
    for name in ("tmp", "pycache", "allowed", "denied"):
        (work / name).mkdir(mode=0o700)
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C", "TMPDIR": str(work / "tmp")}
    flags = ["-I", "-B", "-X", "pycache_prefix=" + str(work / "pycache")]
    test = str(SOURCE / "tests/test_adapter.py")
    if args.phase == "policy":
        result = bounded([str(PYTHON), "-S", *flags, test], env)
        report = {"phase": "policy-stdlib-only", "OS_confinement_claim": False,
                  "SDK_started": False, "result": result}
        code = 0 if result["returncode"] == 0 and not result["termination_reason"] else 1
    else:
        (work / "allowed/input.txt").write_bytes(b"allowed-fixture")
        (work / "denied/input.txt").write_bytes(b"denied-fixture")
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            port = listener.getsockname()[1]
            probe = sandbox_prefix(work) + [str(PYTHON), "-S", *flags,
                str(SOURCE / "tests/os_probe.py"), str(work / "allowed/input.txt"),
                str(work / "denied/input.txt"), str(work / "denied/output.txt"), str(port)]
            os_result = bounded(probe, env)
        report = {"phase": "synthetic-sdk-only", "OS_probe": os_result, "SDK_started": False}
        try:
            result = after_os_probe(os_result, lambda: bounded(
                sandbox_prefix(work) + [str(PYTHON), *flags, test, "--crypto"], env))
            report.update({"SDK_started": True, "result": result})
            code = 0 if result["returncode"] == 0 and not result["termination_reason"] else 1
        except OSPreflightBlocked as exc:
            report["blocked_reason"] = str(exc)
            code = 78
    report["real_registry_execution"] = False
    (work / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"evidence": str(work / "result.json"), "phase": report["phase"],
                      "SDK_started": report["SDK_started"], "exit_code": code}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
