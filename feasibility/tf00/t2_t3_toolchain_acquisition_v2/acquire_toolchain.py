#!/usr/bin/env python3
"""Fail-closed T2/T3 task-local toolchain acquisition candidate v2.

Only --describe, --gate and --offline-self-test are valid before the exact
ProjectControl execution gate is published.  Importing this module performs no
I/O.  --execute is process-terminal and exits with os._exit while acquisition
signals remain blocked.
"""

import argparse
import ctypes
import errno
import email.parser
import hashlib
import ipaddress
import json
import os
import platform
import plistlib
import resource
import select
import shutil
import signal
import socket
import stat
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath


SCRIPT = Path(__file__).resolve()
CANDIDATE_DIR = SCRIPT.parent
REPO_ROOT = SCRIPT.parents[3]
LOCKS_PATH = CANDIDATE_DIR / "LOCKS.json"
RECORD_PATH = CANDIDATE_DIR / "ACQUISITION_RECORD.json"
SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)
SA_NOCLDWAIT = 0x0020
PROC_PIDTBSDINFO = 3
PROC_PIDTASKINFO = 4
SZOMB = 5
RENAME_EXCL = 0x00000004
MAXCOMLEN = 16


class AcquisitionError(RuntimeError):
    pass


class DuplicateKeyError(ValueError):
    pass


def _object_pairs_no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError("duplicate JSON key: %s" % key)
        result[key] = value
    return result


def strict_json_bytes(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=_object_pairs_no_duplicates)


def strict_json_file(path):
    return strict_json_bytes(Path(path).read_bytes())


def canonical_json_bytes(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def sha256_bytes(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return "sha256:" + digest.hexdigest()


def fsync_dir(path):
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def load_locks():
    locks = strict_json_file(LOCKS_PATH)
    if locks.get("schema") != "veronica-tf00-t2-t3-toolchain-acquisition-lock-v2":
        raise AcquisitionError("unexpected lock schema")
    return locks


def _repo_path(relative):
    candidate = (REPO_ROOT / relative).resolve()
    if REPO_ROOT != candidate and REPO_ROOT not in candidate.parents:
        raise AcquisitionError("repository path escape: %s" % relative)
    return candidate


def _exact_digest(relative, expected):
    path = _repo_path(relative)
    if not path.is_file() or path.is_symlink():
        raise AcquisitionError("authority input is not a regular file: %s" % relative)
    actual = sha256_file(path)
    if actual != expected:
        raise AcquisitionError("authority digest drift: %s: %s" % (relative, actual))


def _projection_digest(locks):
    authority = locks["authority"]
    data = _repo_path(authority["acquisition_plan_path"]).read_bytes()
    start_token = authority["acquisition_projection_start"].encode("utf-8")
    end_token = authority["acquisition_projection_end"].encode("utf-8")
    if data.count(start_token) != 1 or data.count(end_token) != 1:
        raise AcquisitionError("acquisition projection delimiter drift")
    start = data.index(start_token)
    end = data.index(end_token)
    if end <= start:
        raise AcquisitionError("invalid acquisition projection range")
    projection = data[start:end]
    if len(projection) != authority["acquisition_projection_bytes"]:
        raise AcquisitionError("acquisition projection length drift")
    digest = sha256_bytes(projection)
    if digest != authority["acquisition_projection_sha256"]:
        raise AcquisitionError("acquisition projection digest drift")
    return digest


def validate_authority_inputs(locks):
    authority = locks["authority"]
    _exact_digest(authority["static_manifest_path"], authority["static_manifest_sha256"])
    _exact_digest(authority["runtime_locks_path"], authority["runtime_locks_sha256"])
    _projection_digest(locks)
    predecessor = CANDIDATE_DIR.parent / "t2_t3_toolchain_acquisition_v1"
    expected = {
        "LOCKS.json": (16600, "sha256:830067d735f3399ae552423c6c5eb894b5e46a090d9e144fee6100df4f4810e7"),
        "acquire_toolchain.py": (69734, "sha256:a990d2221f7c79b98e87fd6901ac58fde6ab91dbb4b5eda8a8d7b213e2ec4edd"),
        "verify_acquisition.py": (29815, "sha256:b371810809b3de5fb88b3f4cdd0ad52f7914ac7dd90d5cc8fbdaa06aa4b03320"),
    }
    if sorted(item.name for item in predecessor.iterdir()) != sorted(expected):
        raise AcquisitionError("rejected predecessor inventory drift")
    for name, (size, digest) in expected.items():
        path = predecessor / name
        if path.stat().st_size != size or sha256_file(path) != digest:
            raise AcquisitionError("rejected predecessor byte drift: %s" % name)


def _extract_backtick_line(text, prefix):
    if text.count(prefix) != 1:
        raise AcquisitionError("ProjectControl field is not unique: %s" % prefix)
    start = text.index(prefix)
    if start == 0 or text[start - 1] != "`":
        raise AcquisitionError("ProjectControl field is not backtick-delimited: %s" % prefix)
    end = text.find("`", start)
    if end < 0 or "\n" in text[start:end]:
        raise AcquisitionError("ProjectControl field delimiter is invalid: %s" % prefix)
    return text[start:end]


def read_project_control(locks):
    tuples = []
    details = []
    for relative in locks["project_control"]["readers"]:
        text = _repo_path(relative).read_text(encoding="utf-8")
        tuples.append(_extract_backtick_line(text, "CurrentTF00T2T3ToolchainArtifactAcquisitionCorrection="))
        details.append(_extract_backtick_line(text, "Input=tf00-t2-t3-toolchain-artifact-acquisition-candidate-review-failed-route-closed-v1;"))
    if len(set(tuples)) != 1 or len(set(details)) != 1:
        raise AcquisitionError("ProjectControl readers disagree")
    return tuples[0], details[0]


def parse_detail(detail):
    result = {}
    for item in detail.split("; "):
        if "=" not in item:
            raise AcquisitionError("invalid ProjectControl detail")
        key, value = item.split("=", 1)
        if key in result:
            raise AcquisitionError("duplicate ProjectControl detail key: %s" % key)
        result[key] = value
    return result


def validate_candidate_write_gate(locks):
    tuple_value, detail_value = read_project_control(locks)
    if ("candidate-review-pending" not in tuple_value or
            locks["project_control"]["candidate_review_pending_token"] not in tuple_value):
        raise AcquisitionError("candidate review-pending tuple is not active")
    detail = parse_detail(detail_value)
    expected = {
        "CorrectionCandidateWriteAuthorization": "consumed",
        "CorrectionCandidateState": "written-review-pending",
        "ArtifactAcquisitionAuthorization": "not-granted-by-correction-plan",
        "InstallAuthorization": "not-granted-by-correction-plan",
        "AcquisitionExecutionState": "not-started",
    }
    for key, value in expected.items():
        if detail.get(key) != value:
            raise AcquisitionError("candidate ProjectControl gate mismatch: %s" % key)
    return {"tuple": tuple_value, "detail": detail_value}


def validate_execution_gate(locks):
    tuple_value, detail_value = read_project_control(locks)
    detail = parse_detail(detail_value)
    if "candidate-reviewed-acquisition-authorized" not in tuple_value:
        raise AcquisitionError("acquisition execution tuple is not active")
    for key, value in locks["project_control"]["execution_gate_fields"].items():
        if detail.get(key) != value:
            raise AcquisitionError("execution gate mismatch: %s" % key)
    expected_locks = detail.get("CorrectionCandidateLocksSHA256")
    expected_subject = detail.get("CorrectionCandidateSubjectSHA256")
    if expected_locks != sha256_file(LOCKS_PATH):
        raise AcquisitionError("execution gate locks digest mismatch")
    subject = candidate_subject_digest()
    if expected_subject != subject:
        raise AcquisitionError("execution gate candidate subject mismatch")
    if RECORD_PATH.exists() or RECORD_PATH.is_symlink():
        raise AcquisitionError("acquisition record already exists")
    return {"tuple": tuple_value, "detail": detail_value, "subject": subject}


def candidate_subject_digest():
    names = ["LOCKS.json", "acquire_toolchain.py", "verify_acquisition.py"]
    digest = hashlib.sha256()
    for name in names:
        path = CANDIDATE_DIR / name
        if not path.is_file() or path.is_symlink():
            raise AcquisitionError("candidate file missing: %s" % name)
        data = path.read_bytes()
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(str(len(data)).encode("ascii") + b"\0")
        digest.update(hashlib.sha256(data).hexdigest().encode("ascii") + b"\n")
    return "sha256:" + digest.hexdigest()


def validate_host(locks):
    host = locks["host"]
    system_path = Path(host["system_version_plist"])
    sdk_settings_path = Path(host["sdk_settings_json"])
    if sha256_file(system_path) != host["system_version_plist_sha256"] or sha256_file(sdk_settings_path) != host["sdk_settings_sha256"]:
        raise AcquisitionError("host plist/SDK settings digest drift")
    with open(system_path, "rb") as stream:
        system = plistlib.load(stream)
    sdk_settings = strict_json_file(sdk_settings_path)
    if (system.get("ProductName"), system.get("ProductVersion"), system.get("ProductBuildVersion"), platform.machine()) != (host["product"], host["version"], host["build"], host["architecture"]):
        raise AcquisitionError("host OS observation drift")
    if platform.python_version() != host["host_python"]:
        raise AcquisitionError("host Python observation drift")
    if sdk_settings.get("Version") != host["sdk_version"] and sdk_settings.get("DisplayName") != "macOS " + host["sdk_version"]:
        raise AcquisitionError("SDK version drift")
    for path, expected in host["tool_sha256"].items():
        tool = Path(path)
        if not tool.is_file() or sha256_file(tool.resolve()) != expected:
            raise AcquisitionError("host tool digest drift: %s" % path)
    for opt, keg in locks["macho"]["opt_realpaths"].items():
        opt_path = Path(opt)
        if not opt_path.is_symlink() or str(opt_path.resolve(strict=True)) != keg:
            raise AcquisitionError("Homebrew opt/keg binding drift: %s" % opt)
        keg_path = Path(keg)
        if not keg_path.is_dir() or keg_path.is_symlink():
            raise AcquisitionError("Homebrew keg drift: %s" % keg)


class SigAction(ctypes.Structure):
    _fields_ = [("handler", ctypes.c_void_p), ("mask", ctypes.c_uint32), ("flags", ctypes.c_int)]


class SigVal(ctypes.Union):
    _fields_ = [("integer", ctypes.c_int), ("pointer", ctypes.c_void_p)]


class SigInfo(ctypes.Structure):
    _fields_ = [
        ("signo", ctypes.c_int), ("error", ctypes.c_int), ("code", ctypes.c_int),
        ("pid", ctypes.c_int), ("uid", ctypes.c_uint32), ("status", ctypes.c_int),
        ("address", ctypes.c_void_p), ("value", SigVal), ("band", ctypes.c_long),
        ("reserved", ctypes.c_ulong * 7),
    ]


def set_and_verify_sigchld_default():
    if sys.platform != "darwin":
        raise AcquisitionError("SIGCHLD contract requires Darwin")
    libc = ctypes.CDLL(None, use_errno=True)
    libc.sigaction.argtypes = [ctypes.c_int, ctypes.POINTER(SigAction), ctypes.POINTER(SigAction)]
    libc.sigaction.restype = ctypes.c_int
    action = SigAction(ctypes.c_void_p(0), ctypes.c_uint32(0), ctypes.c_int(0))
    if libc.sigaction(signal.SIGCHLD, ctypes.byref(action), None) != 0:
        raise OSError(ctypes.get_errno(), "sigaction set failed")
    observed = SigAction()
    if libc.sigaction(signal.SIGCHLD, None, ctypes.byref(observed)) != 0:
        raise OSError(ctypes.get_errno(), "sigaction readback failed")
    if observed.handler not in (None, 0) or observed.flags != 0 or observed.flags & SA_NOCLDWAIT:
        raise AcquisitionError("SIGCHLD disposition is not SIG_DFL/flags=0")


def peek_waitable_child(pid):
    """Prove pid is this process's exited, unreaped direct child without reaping."""
    if sys.platform != "darwin":
        raise AcquisitionError("waitid zombie probe requires Darwin")
    libc = ctypes.CDLL(None, use_errno=True)
    libc.waitid.argtypes = [ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(SigInfo), ctypes.c_int]
    libc.waitid.restype = ctypes.c_int
    info = SigInfo()
    # Darwin P_PID=1, WNOHANG=1, WEXITED=4, WNOWAIT=0x20.
    if libc.waitid(1, pid, ctypes.byref(info), 0x01 | 0x04 | 0x20) != 0:
        error = ctypes.get_errno()
        if error == errno.ECHILD:
            return False
        raise OSError(error, "waitid WNOWAIT failed")
    return info.signo == signal.SIGCHLD and info.pid == pid and info.code in (1, 2, 3)


class ProcBSDInfo(ctypes.Structure):
    _fields_ = [
        ("flags", ctypes.c_uint32), ("status", ctypes.c_uint32),
        ("xstatus", ctypes.c_uint32), ("pid", ctypes.c_uint32),
        ("ppid", ctypes.c_uint32), ("uid", ctypes.c_uint32),
        ("gid", ctypes.c_uint32), ("ruid", ctypes.c_uint32),
        ("rgid", ctypes.c_uint32), ("svuid", ctypes.c_uint32),
        ("svgid", ctypes.c_uint32), ("reserved", ctypes.c_uint32),
        ("comm", ctypes.c_char * MAXCOMLEN), ("name", ctypes.c_char * (2 * MAXCOMLEN)),
        ("nfiles", ctypes.c_uint32), ("pgid", ctypes.c_uint32),
        ("pjobc", ctypes.c_uint32), ("tdev", ctypes.c_uint32),
        ("tpgid", ctypes.c_uint32), ("nice", ctypes.c_int32),
        ("start_tvsec", ctypes.c_uint64), ("start_tvusec", ctypes.c_uint64),
    ]


class ProcTaskInfo(ctypes.Structure):
    _fields_ = [
        ("virtual_size", ctypes.c_uint64), ("resident_size", ctypes.c_uint64),
        ("total_user", ctypes.c_uint64), ("total_system", ctypes.c_uint64),
        ("threads_user", ctypes.c_uint64), ("threads_system", ctypes.c_uint64),
        ("policy", ctypes.c_int32), ("faults", ctypes.c_int32),
        ("pageins", ctypes.c_int32), ("cow_faults", ctypes.c_int32),
        ("messages_sent", ctypes.c_int32), ("messages_received", ctypes.c_int32),
        ("syscalls_mach", ctypes.c_int32), ("syscalls_unix", ctypes.c_int32),
        ("csw", ctypes.c_int32), ("threadnum", ctypes.c_int32),
        ("numrunning", ctypes.c_int32), ("priority", ctypes.c_int32),
    ]


class LibProc:
    def __init__(self):
        if sys.platform != "darwin":
            raise AcquisitionError("libproc observer requires Darwin")
        self.lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
        self.lib.proc_listallpids.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.lib.proc_listallpids.restype = ctypes.c_int
        self.lib.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
        self.lib.proc_pidinfo.restype = ctypes.c_int

    def bsd(self, pid):
        info = ProcBSDInfo()
        size = self.lib.proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, ctypes.byref(info), ctypes.sizeof(info))
        if size != ctypes.sizeof(info):
            return None
        try:
            sid = os.getsid(pid)
        except ProcessLookupError:
            return None
        return {
            "pid": int(info.pid), "ppid": int(info.ppid), "pgid": int(info.pgid),
            "sid": int(sid), "status": int(info.status),
            "birth_tvsec": int(info.start_tvsec), "birth_tvusec": int(info.start_tvusec),
        }

    def rss(self, pid):
        info = ProcTaskInfo()
        size = self.lib.proc_pidinfo(pid, PROC_PIDTASKINFO, 0, ctypes.byref(info), ctypes.sizeof(info))
        return int(info.resident_size) if size == ctypes.sizeof(info) else 0

    def all_pids(self):
        needed = self.lib.proc_listallpids(None, 0)
        if needed <= 0:
            raise AcquisitionError("proc_listallpids sizing failed")
        capacity = max(needed + 64, 256)
        values = (ctypes.c_int * capacity)()
        count = self.lib.proc_listallpids(values, ctypes.sizeof(values))
        if count < 0 or count >= capacity:
            raise AcquisitionError("proc_listallpids unstable capacity")
        return [int(values[i]) for i in range(count) if values[i] > 0]

    def group(self, pgid, sid):
        members = []
        for pid in self.all_pids():
            info = self.bsd(pid)
            if info and info["pgid"] == pgid and info["sid"] == sid:
                members.append(info)
        return sorted(members, key=lambda item: item["pid"])


def identity_matches(actual, expected):
    return all(actual.get(key) == expected.get(key) for key in
               ["pid", "ppid", "pgid", "sid", "birth_tvsec", "birth_tvusec"])


def wait_group_absent(observer, pgid, sid, stable_passes=2, deadline=None):
    stable = 0
    while True:
        members = observer.group(pgid, sid)
        try:
            os.killpg(pgid, 0)
            group_absent = False
        except ProcessLookupError:
            group_absent = True
        except PermissionError:
            raise AcquisitionError("cannot prove process-group ownership")
        if not members and group_absent:
            stable += 1
            if stable >= stable_passes:
                return
        else:
            stable = 0
        if deadline is not None and time.monotonic() >= deadline:
            raise AcquisitionError("process group absence proof timed out")
        time.sleep(0.02)


def _under(path, root):
    resolved = Path(path).resolve()
    base = Path(root).resolve()
    return resolved == base or base in resolved.parents


def python_verify_code(root):
    return (
        "import json,platform,site,ssl,sys;"
        "sys.path.insert(0,%r);"
        "import temporalio,nexusrpc,google.protobuf,typing_extensions;"
        "import _ssl,_hashlib,readline,_sqlite3,zlib;"
        "print(json.dumps({'version':list(sys.version_info[:3]),'machine':platform.machine(),"
        "'openssl':ssl.OPENSSL_VERSION,'user_site':site.ENABLE_USER_SITE,'paths':sys.path}))"
    ) % str(Path(root) / "sdk-site")


def python_tags_code():
    return "import json;from pip._vendor.packaging.tags import sys_tags;print(json.dumps([str(x) for x in sys_tags()]))"


def expected_pip_install(locks, root):
    python = Path(root) / "python-3.14.7/bin/python3.14"
    artifacts = Path(root) / "artifacts"
    wheels = [item["name"] for item in locks["artifacts"] if item["role"] in ("temporal-sdk", "sdk-dependency")]
    return [str(python), "-m", "pip", "--isolated", "install", "--no-index", "--no-deps",
            "--no-compile", "--disable-pip-version-check", "--target", str(Path(root) / "sdk-site")] + [str(artifacts / name) for name in wheels]


def validate_internal_environment(locks, command, env, mode):
    if mode == "offline-test":
        if env != {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"}:
            raise AcquisitionError("offline internal environment mismatch")
        return
    root = Path(locks["paths"]["root"])
    expected = clean_environment(locks, root)
    python = str(root / "python-3.14.7/bin/python3.14")
    if command == [python, "-m", "pip", "check"]:
        expected = dict(expected)
        expected["PYTHONPATH"] = str(root / "sdk-site")
    if env != expected:
        raise AcquisitionError("execution command environment mismatch")


def validate_internal_command(locks, command, cwd, mode):
    if not isinstance(command, list) or not command or not all(isinstance(item, str) for item in command):
        raise AcquisitionError("invalid internal command vector")
    root = Path(locks["paths"]["root"])
    if mode == "offline-test":
        allowed = command == ["/usr/bin/true"] or (
            len(command) == 5 and command[0] == sys.executable and command[1] == str(SCRIPT)
            and command[2] == "--test-target" and command[3] == "--test-case"
            and command[4] in ("descendant", "term-ignoring-descendant", "long")
        )
        if not allowed or not _under(cwd, tempfile.gettempdir()):
            raise AcquisitionError("offline internal command outside test allowlist")
        return
    if mode != "execution" or not _under(cwd, root):
        raise AcquisitionError("invalid internal command mode or cwd")
    python = root / "python-3.14.7/bin/python3.14"
    cli_root = root / "temporal-cli-1.9.1"
    allowed = False
    if command[0] == "./configure":
        allowed = command == [item.replace("$ROOT", str(root)) for item in locks["python"]["configure_argv"]] and Path(cwd).resolve() == (root / "source").resolve()
    elif command in (locks["python"]["make_argv"], locks["python"]["install_argv"]):
        allowed = Path(cwd).resolve() == (root / "source").resolve()
    elif command[0] == str(python):
        allowed = command in (
            expected_pip_install(locks, root),
            [str(python), "-m", "pip", "check"],
            [str(python), "-B", "-I", "-S", "-c", python_verify_code(root)],
            [str(python), "-B", "-I", "-c", python_tags_code()],
        )
    elif command[0] == locks["host"]["otool"]:
        allowed = len(command) == 3 and command[1] in ("-L", "-D", "-l") and _under(command[2], root)
    elif command[0] in (locks["host"]["cc"], locks["host"]["make"], locks["host"]["tar"]):
        allowed = command[1:] == ["--version"]
    elif _under(command[0], cli_root):
        allowed = Path(command[0]).name == "temporal" and command[1:] == ["--version"]
    if not allowed:
        raise AcquisitionError("execution command outside exact allowlist: %r" % command)


def _write_all(fd, data):
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        view = view[written:]


def _read_line(fd, deadline, cap=65536):
    data = bytearray()
    while b"\n" not in data:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AcquisitionError("pipe read timeout")
        readable, _, _ = select.select([fd], [], [], min(remaining, 0.2))
        if not readable:
            continue
        block = os.read(fd, 4096)
        if not block:
            raise AcquisitionError("unexpected pipe EOF")
        data.extend(block)
        if len(data) > cap:
            raise AcquisitionError("pipe message exceeds cap")
    line, remainder = bytes(data).split(b"\n", 1)
    if remainder:
        raise AcquisitionError("unexpected pipelined control data")
    return strict_json_bytes(line)


def _kqueue_exit(pid):
    queue = select.kqueue()
    event = select.kevent(pid, filter=select.KQ_FILTER_PROC,
                          flags=select.KQ_EV_ADD | select.KQ_EV_ENABLE,
                          fflags=select.KQ_NOTE_EXIT)
    queue.control([event], 0, 0)
    return queue


def _watchdog_cleanup(observer, pgid, sid, target_pid, grace):
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline:
        members = [item for item in observer.group(pgid, sid) if item["pid"] != os.getpid()]
        if not members:
            break
        time.sleep(0.02)
    members = [item for item in observer.group(pgid, sid) if item["pid"] != os.getpid()]
    if members:
        os.killpg(pgid, signal.SIGKILL)
        os._exit(128 + signal.SIGKILL)
    try:
        os.waitpid(target_pid, 0)
    except ChildProcessError:
        pass


def watchdog_main(args):
    locks = load_locks()
    if args.internal_mode == "execution":
        validate_execution_gate(locks)
    elif args.internal_mode == "offline-test":
        validate_candidate_write_gate(locks)
    else:
        raise AcquisitionError("watchdog internal mode missing")
    set_and_verify_sigchld_default()
    pid = os.getpid()
    pgid = os.getpgrp()
    sid = os.getsid(0)
    if pid != pgid or pid != sid:
        raise AcquisitionError("watchdog is not PID=PGID=SID")
    cleanup_latched = [False]

    def on_term(_signum, _frame):
        cleanup_latched[0] = True

    signal.signal(signal.SIGTERM, on_term)
    observer = LibProc()
    identity = observer.bsd(pid)
    if not identity:
        raise AcquisitionError("watchdog identity unavailable")
    ready = dict(identity)
    ready["nonce"] = args.nonce
    _write_all(args.ready_fd, canonical_json_bytes(ready))
    os.close(args.ready_fd)
    readable, _, _ = select.select([args.start_fd, args.control_fd], [], [], args.start_timeout)
    if args.control_fd in readable:
        if not os.read(args.control_fd, 1):
            os._exit(74)
    if args.start_fd not in readable or os.read(args.start_fd, 1) != b"S":
        os._exit(75)
    os.close(args.start_fd)
    command = strict_json_bytes(bytes.fromhex(args.argv_hex))
    env = strict_json_bytes(bytes.fromhex(args.env_hex))
    cwd = args.cwd
    validate_internal_command(locks, command, cwd, args.internal_mode)
    validate_internal_environment(locks, command, env, args.internal_mode)
    wrapper_argv = [
        sys.executable, str(SCRIPT), "--exec-wrapper",
        "--expected-pgid", str(pgid), "--expected-sid", str(sid),
        "--cwd", cwd, "--argv-hex", canonical_json_bytes(command).hex(),
        "--env-hex", canonical_json_bytes(env).hex(),
        "--cpu-seconds", str(args.cpu_seconds), "--file-bytes", str(args.file_bytes),
        "--internal-mode", args.internal_mode,
    ]
    target_pid = os.posix_spawn(
        sys.executable, wrapper_argv, os.environ.copy(),
        file_actions=[(os.POSIX_SPAWN_CLOSE, args.control_fd),
                      (os.POSIX_SPAWN_CLOSE, args.result_fd)],
        setpgroup=pgid, setsigdef=(signal.SIGCHLD,), setsigmask=())
    target_identity = None
    deadline = time.monotonic() + 3.0
    while time.monotonic() < deadline:
        target_identity = observer.bsd(target_pid)
        if target_identity:
            break
        time.sleep(0.005)
    if not target_identity:
        _watchdog_cleanup(observer, pgid, sid, target_pid, args.term_grace)
        os._exit(76)
    target_queue = _kqueue_exit(target_pid)
    status = None
    try:
        while status is None:
            if cleanup_latched[0]:
                _watchdog_cleanup(observer, pgid, sid, target_pid, args.term_grace)
                os._exit(128 + signal.SIGTERM)
            readable, _, _ = select.select([args.control_fd], [], [], 0.05)
            if args.control_fd in readable:
                control = os.read(args.control_fd, 4096)
                if not control:
                    _watchdog_cleanup(observer, pgid, sid, target_pid, args.term_grace)
                    os._exit(77)
                raise AcquisitionError("close received before target completion")
            events = target_queue.control(None, 1, 0)
            if events:
                waited, raw_status = os.waitpid(target_pid, 0)
                if waited != target_pid:
                    raise AcquisitionError("target waitpid mismatch")
                status = os.waitstatus_to_exitcode(raw_status)
        result = {
            "nonce": args.nonce,
            "watchdog": identity,
            "target": target_identity,
            "status": status,
        }
        _write_all(args.result_fd, canonical_json_bytes(result))
        os.close(args.result_fd)
        close = _read_line(args.control_fd, time.monotonic() + args.close_timeout)
        if close != {"close": args.nonce}:
            raise AcquisitionError("watchdog close authentication failed")
        os.close(args.control_fd)
        os._exit(0)
    finally:
        target_queue.close()


def exec_wrapper_main(args):
    set_and_verify_sigchld_default()
    if os.getpgrp() != args.expected_pgid or os.getsid(0) != args.expected_sid:
        raise AcquisitionError("exec wrapper group/session mismatch")
    current_mask = signal.pthread_sigmask(signal.SIG_BLOCK, set())
    if any(sig in current_mask for sig in SIGNALS):
        raise AcquisitionError("exec wrapper inherited blocked acquisition signal")
    command = strict_json_bytes(bytes.fromhex(args.argv_hex))
    env = strict_json_bytes(bytes.fromhex(args.env_hex))
    if not isinstance(command, list) or not command or not all(isinstance(x, str) for x in command):
        raise AcquisitionError("invalid command vector")
    if not isinstance(env, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items()):
        raise AcquisitionError("invalid command environment")
    locks = load_locks()
    if args.internal_mode == "execution":
        validate_execution_gate(locks)
    elif args.internal_mode == "offline-test":
        validate_candidate_write_gate(locks)
    else:
        raise AcquisitionError("exec-wrapper internal mode missing")
    validate_internal_command(locks, command, args.cwd, args.internal_mode)
    validate_internal_environment(locks, command, env, args.internal_mode)
    os.chdir(args.cwd)
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CPU, (args.cpu_seconds, args.cpu_seconds))
    resource.setrlimit(resource.RLIMIT_FSIZE, (args.file_bytes, args.file_bytes))
    os.execve(command[0], command, env)


class SignalController:
    def __init__(self):
        self.mutex = threading.Lock()
        self.abort_latch = False
        self.state = "precommit"
        self.post_completion_signals = []
        self.old_mask = None
        self.old_handlers = None
        self.wake_read = None
        self.wake_write = None
        self.thread = None

    def start(self):
        self.old_handlers = {sig: signal.getsignal(sig) for sig in SIGNALS}
        self.old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, set(SIGNALS))
        self.wake_read, self.wake_write = os.pipe()
        os.set_blocking(self.wake_read, False)
        os.set_blocking(self.wake_write, False)

        def controller():
            while True:
                signum = signal.sigwait(set(SIGNALS))
                with self.mutex:
                    if self.state == "precommit":
                        self.abort_latch = True
                    else:
                        self.post_completion_signals.append(signum)
                try:
                    os.write(self.wake_write, b"!")
                except (BlockingIOError, OSError):
                    pass

        self.thread = threading.Thread(target=controller, name="acquisition-signal-controller", daemon=True)
        self.thread.start()

    def check_abort(self):
        if self.abort_latch:
            raise AcquisitionError("acquisition interrupted before publication")


class CommandRegistry:
    def __init__(self, locks, signal_controller, mode="execution"):
        self.locks = locks
        self.signal_controller = signal_controller
        self.observer = LibProc()
        self.entries = []
        self.mode = mode

    def _validate_pin(self, entry):
        actual = self.observer.bsd(entry["pid"])
        if actual is None:
            if entry["pid"] not in self.observer.all_pids() or not peek_waitable_child(entry["pid"]):
                raise AcquisitionError("watchdog is neither matching live identity nor owned waitable zombie")
            try:
                os.kill(entry["pid"], 0)
            except ProcessLookupError:
                raise AcquisitionError("waitable watchdog zombie PID is not kernel-pinned")
            actual = dict(entry["identity"])
            actual["status"] = SZOMB
            actual["waitid_wnowait"] = True
        elif not identity_matches(actual, entry["identity"]):
            raise AcquisitionError("watchdog birth identity mismatch")
        if actual["status"] == SZOMB and actual["ppid"] != os.getpid():
            raise AcquisitionError("watchdog zombie is not owned by acquisition parent")
        return actual

    def _close_entry(self, entry, normal=False):
        if entry.get("state") != "active" or entry.get("waitpid_count") != 0:
            raise AcquisitionError("watchdog registry entry is not active and unreaped")
        actual = self._validate_pin(entry)
        if normal:
            _write_all(entry["control_fd"], canonical_json_bytes({"close": entry["nonce"]}))
            os.close(entry["control_fd"])
            entry["control_fd"] = None
            deadline = time.monotonic() + self.locks["resources"]["term_grace_seconds"]
            while time.monotonic() < deadline:
                actual = self.observer.bsd(entry["pid"])
                if actual and actual["status"] == SZOMB:
                    break
                time.sleep(0.01)
        else:
            if entry.get("control_fd") is not None:
                os.close(entry["control_fd"])
                entry["control_fd"] = None
            members = self.observer.group(entry["pgid"], entry["sid"])
            if any(item["pid"] != entry["pid"] for item in members):
                os.killpg(entry["pgid"], signal.SIGTERM)
                deadline = time.monotonic() + self.locks["resources"]["term_grace_seconds"]
                while time.monotonic() < deadline:
                    members = self.observer.group(entry["pgid"], entry["sid"])
                    if all(item["pid"] == entry["pid"] for item in members):
                        break
                    time.sleep(0.02)
                actual = self._validate_pin(entry)
                members = self.observer.group(entry["pgid"], entry["sid"])
                if any(item["pid"] != entry["pid"] for item in members):
                    os.killpg(entry["pgid"], signal.SIGKILL)
            deadline = time.monotonic() + self.locks["resources"]["term_grace_seconds"]
            while time.monotonic() < deadline:
                actual = self.observer.bsd(entry["pid"])
                if actual and actual["status"] == SZOMB:
                    break
                time.sleep(0.01)
        actual = self._validate_pin(entry)
        if actual["status"] != SZOMB:
            raise AcquisitionError("watchdog did not reach owned zombie pin")
        members = self.observer.group(entry["pgid"], entry["sid"])
        if any(item["pid"] != entry["pid"] for item in members):
            raise AcquisitionError("foreign or live target remains before watchdog reap")
        waited, raw_status = os.waitpid(entry["pid"], 0)
        if waited != entry["pid"]:
            raise AcquisitionError("watchdog waitpid mismatch")
        entry["watchdog_exit"] = os.waitstatus_to_exitcode(raw_status)
        entry["waitpid_count"] = 1
        wait_group_absent(self.observer, entry["pgid"], entry["sid"], 2,
                          time.monotonic() + self.locks["resources"]["term_grace_seconds"])
        entry["state"] = "verified-group-absent-and-direct-child-reaped"

    def _close_provisional(self, entry):
        """Close a spawned watchdog whose ready identity was not authenticated."""
        pid = entry.get("pid")
        if not pid:
            return
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            waited, raw_status = os.waitpid(pid, 0)
        except ChildProcessError as error:
            raise AcquisitionError("provisional watchdog was not waitable") from error
        if waited != pid:
            raise AcquisitionError("provisional watchdog waitpid mismatch")
        entry["watchdog_exit"] = os.waitstatus_to_exitcode(raw_status)
        entry["waitpid_count"] = 1
        wait_group_absent(self.observer, pid, pid, 2,
                          time.monotonic() + self.locks["resources"]["term_grace_seconds"])
        entry["state"] = "verified-group-absent-and-direct-child-reaped"

    def run(self, argv, cwd, env, log_stem, deadline_seconds, fault=None, sentinel=None):
        self.signal_controller.check_abort()
        if sum(item.get("state") != "verified-group-absent-and-direct-child-reaped" for item in self.entries) >= self.locks["resources"]["owned_descendants"]:
            raise AcquisitionError("owned process registry cap exceeded")
        nonce = os.urandom(32).hex()
        ready_r, ready_w = os.pipe()
        control_r, control_w = os.pipe()
        start_r, start_w = os.pipe()
        result_r, result_w = os.pipe()
        owned_fds = {ready_r, ready_w, control_r, control_w, start_r, start_w, result_r, result_w}

        def close_owned(fd):
            if fd in owned_fds:
                os.close(fd)
                owned_fds.remove(fd)
        for fd in [ready_w, control_r, start_r, result_w]:
            os.set_inheritable(fd, True)
        logs = Path(self.locks["paths"]["root"]) / "logs"
        stdout_path = logs / (log_stem + ".stdout")
        stderr_path = logs / (log_stem + ".stderr")
        out_fd = os.open(str(stdout_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        err_fd = os.open(str(stderr_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        owned_fds.update([out_fd, err_fd])
        file_actions = [
            (os.POSIX_SPAWN_DUP2, out_fd, 1), (os.POSIX_SPAWN_DUP2, err_fd, 2),
            (os.POSIX_SPAWN_CLOSE, ready_r), (os.POSIX_SPAWN_CLOSE, control_w),
            (os.POSIX_SPAWN_CLOSE, start_w), (os.POSIX_SPAWN_CLOSE, result_r),
        ]
        watchdog_argv = [
            sys.executable, str(SCRIPT), "--watchdog", "--nonce", nonce,
            "--ready-fd", str(ready_w), "--control-fd", str(control_r),
            "--start-fd", str(start_r), "--result-fd", str(result_w),
            "--cwd", str(cwd), "--argv-hex", canonical_json_bytes(argv).hex(),
            "--env-hex", canonical_json_bytes(env).hex(),
            "--term-grace", str(self.locks["resources"]["term_grace_seconds"]),
            "--start-timeout", "15", "--close-timeout", "15",
            "--cpu-seconds", str(max(1, int(deadline_seconds))),
            "--file-bytes", str(self.locks["resources"]["stream_log_bytes"]),
            "--internal-mode", self.mode,
        ]
        set_and_verify_sigchld_default()
        entry = {"nonce": nonce, "state": "provisional", "waitpid_count": 0}
        self.entries.append(entry)
        try:
            pid = os.posix_spawn(sys.executable, watchdog_argv, os.environ.copy(),
                                 file_actions=file_actions, setsid=True,
                                 setsigdef=(signal.SIGCHLD,), setsigmask=())
            entry["pid"] = pid
            entry["pgid"] = pid
            entry["sid"] = pid
            for fd in [ready_w, control_r, start_r, result_w, out_fd, err_fd]:
                close_owned(fd)
            ready = _read_line(ready_r, time.monotonic() + 15)
            close_owned(ready_r)
            if fault == "ready-auth-failure":
                ready["nonce"] = "invalid-test-nonce"
            expected = self.observer.bsd(pid)
            if not expected or ready.get("nonce") != nonce or not identity_matches(ready, expected):
                raise AcquisitionError("watchdog ready identity authentication failed")
            if expected["pid"] != expected["pgid"] or expected["pid"] != expected["sid"] or expected["ppid"] != os.getpid():
                raise AcquisitionError("watchdog kernel topology mismatch")
            queue = _kqueue_exit(pid)
            entry.update({"identity": expected, "state": "active", "control_fd": control_w,
                          "result_fd": result_r, "kqueue": queue})
            if fault == "pre-release-parent-exit":
                if sentinel:
                    Path(sentinel).write_bytes(canonical_json_bytes(expected))
                os._exit(91)
            _write_all(start_w, b"S")
            close_owned(start_w)
            deadline = time.monotonic() + deadline_seconds
            result = None
            while result is None:
                self.signal_controller.check_abort()
                if time.monotonic() >= deadline:
                    raise AcquisitionError("command deadline exceeded")
                members = self.observer.group(pid, pid)
                if len(members) >= 2 and fault == "watchdog-crash":
                    os.kill(pid, signal.SIGKILL)
                    fault = None
                elif len(members) >= 2 and fault == "parent-exit":
                    if sentinel:
                        Path(sentinel).write_bytes(canonical_json_bytes(expected))
                    os._exit(92)
                if len(members) > self.locks["resources"]["owned_descendants"]:
                    raise AcquisitionError("owned descendant cap exceeded")
                if sum(self.observer.rss(item["pid"]) for item in members) > self.locks["resources"]["aggregate_rss_bytes"]:
                    raise AcquisitionError("owned RSS cap exceeded")
                if _tree_size(Path(self.locks["paths"]["root"])) > self.locks["resources"]["root_bytes"]:
                    raise AcquisitionError("owned root byte cap exceeded")
                if sum(path.stat().st_size for path in logs.iterdir() if path.is_file()) > self.locks["resources"]["aggregate_log_bytes"]:
                    raise AcquisitionError("aggregate command log cap exceeded")
                if queue.control(None, 1, 0):
                    raise AcquisitionError("watchdog exited before authenticated result")
                readable, _, _ = select.select([result_r, self.signal_controller.wake_read], [], [], 0.1)
                if self.signal_controller.wake_read in readable:
                    try:
                        os.read(self.signal_controller.wake_read, 4096)
                    except BlockingIOError:
                        pass
                if result_r in readable:
                    result = _read_line(result_r, min(deadline, time.monotonic() + 2))
            close_owned(result_r)
            entry["result_fd"] = None
            if result.get("nonce") != nonce or not identity_matches(result.get("watchdog", {}), expected):
                raise AcquisitionError("watchdog result authentication failed")
            current_members = self.observer.group(pid, pid)
            if len(current_members) != 1 or not identity_matches(current_members[0], expected):
                raise AcquisitionError("normal close group is not watchdog-only")
            self._close_entry(entry, normal=True)
            owned_fds.discard(control_w)
            queue.close()
            if result["status"] != 0:
                raise AcquisitionError("command failed: %r status=%s" % (argv, result["status"]))
            if stdout_path.stat().st_size > self.locks["resources"]["stream_log_bytes"] or stderr_path.stat().st_size > self.locks["resources"]["stream_log_bytes"]:
                raise AcquisitionError("command log cap exceeded")
            return {"argv": argv, "result": result, "stdout": str(stdout_path), "stderr": str(stderr_path)}
        except Exception:
            for fd_name in ["control_fd", "result_fd"]:
                fd = entry.get(fd_name)
                if fd is not None:
                    try:
                        close_owned(fd)
                    except OSError:
                        pass
                    entry[fd_name] = None
            for fd in list(owned_fds):
                try:
                    close_owned(fd)
                except OSError:
                    pass
            if entry.get("pid") and entry.get("state") != "verified-group-absent-and-direct-child-reaped":
                if entry.get("identity"):
                    self._close_entry(entry, normal=False)
                else:
                    self._close_provisional(entry)
            queue = entry.get("kqueue")
            if queue is not None:
                try:
                    queue.close()
                except OSError:
                    pass
            raise

    def terminal(self):
        return all(item.get("state") == "verified-group-absent-and-direct-child-reaped" and item.get("waitpid_count") == 1 for item in self.entries)


def secure_url(url, allowed_hosts):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.fragment:
        raise AcquisitionError("unsafe URL: %s" % url)
    if parsed.port not in (None, 443) or parsed.hostname not in allowed_hosts:
        raise AcquisitionError("URL host/port outside allowlist: %s" % url)
    try:
        ipaddress.ip_address(parsed.hostname)
        raise AcquisitionError("IP-literal URL forbidden")
    except ValueError:
        pass
    return parsed


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _open_no_redirect(request, timeout):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    try:
        return opener.open(request, timeout=timeout)
    except urllib.error.HTTPError as error:
        if error.code in (302, 307, 308):
            return error
        raise


def http_body(url, method, body, allowed_hosts, redirects, byte_cap, expected_size, deadline,
              redirect_host=None):
    hops = []
    current = url
    original_scheme = "https"
    initial_host = urllib.parse.urlsplit(url).hostname
    for index in range(redirects + 1):
        parsed_current = secure_url(current, allowed_hosts)
        if index == 0 and parsed_current.hostname != initial_host:
            raise AcquisitionError("initial host changed")
        if index > 0 and parsed_current.hostname != redirect_host:
            raise AcquisitionError("redirect host outside exact policy")
        data = canonical_json_bytes(body) if body is not None else None
        headers = {"Accept": "application/json", "User-Agent": "veronica-tf00-acquisition-v2"}
        request = urllib.request.Request(current, data=data, method=method, headers=headers)
        response = _open_no_redirect(request, min(15, max(1, deadline - time.monotonic())))
        status = response.getcode()
        hops.append({"url": current, "status": status})
        if status in (302, 307, 308):
            if index >= redirects:
                response.close()
                raise AcquisitionError("redirect cap exceeded")
            location = response.headers.get("Location")
            response.close()
            current = urllib.parse.urljoin(current, location)
            parsed = urllib.parse.urlsplit(current)
            if parsed.scheme != original_scheme:
                raise AcquisitionError("scheme downgrade")
            continue
        if status != 200:
            response.close()
            raise AcquisitionError("unexpected HTTP status: %s" % status)
        length_header = response.headers.get("Content-Length")
        if expected_size is not None and length_header is not None and int(length_header) != expected_size:
            response.close()
            raise AcquisitionError("Content-Length mismatch")
        result = bytearray()
        last_progress = time.monotonic()
        while True:
            if time.monotonic() >= deadline:
                response.close()
                raise AcquisitionError("HTTP deadline exceeded")
            block = response.read(min(1024 * 1024, byte_cap + 1 - len(result)))
            if not block:
                break
            result.extend(block)
            last_progress = time.monotonic()
            if len(result) > byte_cap:
                response.close()
                raise AcquisitionError("HTTP body cap exceeded")
            if time.monotonic() - last_progress > 30:
                response.close()
                raise AcquisitionError("HTTP no-progress timeout")
        response.close()
        if expected_size is not None and len(result) != expected_size:
            raise AcquisitionError("HTTP body length mismatch")
        return bytes(result), hops, current, status
    raise AcquisitionError("redirect loop")


def no_replace_rename(source, destination):
    if sys.platform != "darwin":
        raise AcquisitionError("renamex_np contract requires Darwin")
    libc = ctypes.CDLL(None, use_errno=True)
    libc.renamex_np.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint]
    libc.renamex_np.restype = ctypes.c_int
    if libc.renamex_np(os.fsencode(source), os.fsencode(destination), RENAME_EXCL) != 0:
        raise OSError(ctypes.get_errno(), "renamex_np failed")


def exclusive_durable_file(path, data):
    path = Path(path)
    temp = path.with_name(".%s.tmp.%s" % (path.name, os.getpid()))
    fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        _write_all(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    try:
        no_replace_rename(temp, path)
        fsync_dir(path.parent)
    except Exception:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass
        raise


def claim_root(locks, acquisition_id, plan_token):
    root = Path(locks["paths"]["root"])
    try:
        root.mkdir(mode=0o700)
    except FileExistsError:
        raise AcquisitionError("foreign or previous acquisition root exists")
    marker = root / locks["paths"]["owner_marker"]
    payload = {
        "schema": locks["paths"]["owner_schema"],
        "acquisition_id": acquisition_id,
        "candidate_subject": candidate_subject_digest(),
        "plan_token": plan_token,
    }
    try:
        fd = os.open(str(marker), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            _write_all(fd, canonical_json_bytes(payload))
            os.fsync(fd)
        finally:
            os.close(fd)
        fsync_dir(root)
    except Exception:
        if marker.exists() and marker.is_file() and len(list(root.iterdir())) == 1:
            marker.unlink()
        if not any(root.iterdir()):
            root.rmdir()
        raise
    return root, payload


def initialize_root_layout(locks, root):
    for name in locks["paths"]["subpaths"]:
        (root / name).mkdir(mode=0o700)
        fsync_dir(root)
    ledger = root / locks["paths"]["metadata_ledger"]
    fd = os.open(str(ledger), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    fsync_dir(ledger.parent)


def append_ledger(path, record):
    fd = os.open(str(path), os.O_WRONLY | os.O_APPEND)
    try:
        _write_all(fd, canonical_json_bytes(record))
        os.fsync(fd)
    finally:
        os.close(fd)


def capture_metadata(locks, root, signal_controller, total_deadline):
    raw = root / "raw-metadata"
    ledger = raw / "ledger.jsonl"
    results = {}
    aggregate = 0
    allowed = set(locks["network"]["metadata_hosts"])
    for ordinal, request_lock in enumerate(locks["metadata_requests"], 1):
        signal_controller.check_abort()
        body, hops, final_url, status = http_body(
            request_lock["url"], request_lock["method"], request_lock.get("json"),
            allowed, 0, locks["network"]["metadata_per_response_bytes"], None,
            total_deadline,
            None,
        )
        aggregate += len(body)
        if aggregate > locks["network"]["metadata_total_bytes"]:
            raise AcquisitionError("metadata aggregate cap exceeded")
        filename = "%02d-%s.body" % (ordinal, request_lock["id"])
        destination = raw / filename
        exclusive_durable_file(destination, body)
        item = {
            "ordinal": ordinal, "request_id": request_lock["id"],
            "method": request_lock["method"], "url": request_lock["url"],
            "response_path": "raw-metadata/" + filename, "status": status,
            "bytes": len(body), "sha256": sha256_bytes(body),
            "hops": hops, "final_url": final_url,
        }
        append_ledger(ledger, item)
        results[request_lock["id"]] = {"lock": request_lock, "body": body, "ledger": item}
    return results


def _normalize_requires(value):
    return sorted(value or [])


def validate_metadata(locks, responses):
    python_release = responses["python-release"]["body"]
    if b"Python 3.14.7" not in python_release or locks["artifacts"][0]["name"].encode("ascii") not in python_release:
        raise AcquisitionError("Python release-page projection mismatch")
    if sha256_bytes(responses["python-license"]["body"]) != locks["python"]["license_sha256"]:
        raise AcquisitionError("Python license digest mismatch")
    cli = locks["temporal_cli"]
    release = strict_json_bytes(responses["cli-release"]["body"])
    if release.get("tag_name") != cli["tag"] or release.get("draft") is not False or release.get("prerelease") is not False:
        raise AcquisitionError("CLI release projection mismatch")
    release_assets = {asset.get("name"): asset for asset in release.get("assets", [])}
    if not all(name in release_assets for name in cli["release_asset_names"]):
        raise AcquisitionError("CLI release asset projection mismatch")
    artifact_by_name = {item["name"]: item for item in locks["artifacts"]}
    for name in cli["release_asset_names"]:
        observed = release_assets[name]
        expected = artifact_by_name[name]
        if observed.get("size") != expected["bytes"] or observed.get("browser_download_url") != expected["url"]:
            raise AcquisitionError("CLI release asset size/URL mismatch: %s" % name)
        if observed.get("digest") not in (None, expected["sha256"]):
            raise AcquisitionError("CLI release asset digest mismatch: %s" % name)
    ref = strict_json_bytes(responses["cli-tag-ref"]["body"])
    ref_object = ref.get("object", {})
    if ref_object.get("type") != "commit" or ref_object.get("sha") != cli["tag_commit"]:
        raise AcquisitionError("CLI tag does not resolve directly to locked commit")
    commit = strict_json_bytes(responses["cli-commit"]["body"])
    if commit.get("sha") != cli["tag_commit"] or commit.get("commit", {}).get("verification", {}).get("verified") is not True:
        raise AcquisitionError("CLI commit signature verification failed")
    if sha256_bytes(responses["cli-license"]["body"]) != cli["license_sha256"]:
        raise AcquisitionError("CLI license digest mismatch")
    if b"MIT License" not in responses["cli-license"]["body"]:
        raise AcquisitionError("CLI MIT license identity missing")
    package_locks = {item["name"]: item for item in locks["packages"]}
    pypi_ids = {
        "temporalio": "pypi-temporalio", "nexus-rpc": "pypi-nexus-rpc",
        "protobuf": "pypi-protobuf", "types-protobuf": "pypi-types-protobuf",
        "typing-extensions": "pypi-typing-extensions",
    }
    accepted_licenses = {
        "temporalio": {"MIT"}, "nexus-rpc": {"MIT"},
        "protobuf": {"BSD-3-Clause", "3-Clause BSD License"},
        "types-protobuf": {"Apache-2.0"}, "typing-extensions": {"PSF-2.0"},
    }
    for name, request_id in pypi_ids.items():
        data = strict_json_bytes(responses[request_id]["body"])
        info = data.get("info", {})
        lock = package_locks[name]
        if info.get("version") != lock["version"]:
            raise AcquisitionError("PyPI version mismatch: %s" % name)
        license_values = {value for value in [info.get("license_expression"), info.get("license")] if value}
        if not license_values.intersection(accepted_licenses[name]):
            raise AcquisitionError("PyPI license mismatch: %s" % name)
        releases = data.get("urls", [])
        artifact = next((item for item in locks["artifacts"] if item["name"] in [entry.get("filename") for entry in releases]), None)
        if artifact is None:
            raise AcquisitionError("locked PyPI artifact absent: %s" % name)
        entry = next(entry for entry in releases if entry.get("filename") == artifact["name"])
        if entry.get("yanked") is not False or entry.get("url") != artifact["url"] or "sha256:" + entry.get("digests", {}).get("sha256", "") != artifact["sha256"] or entry.get("size") != artifact["bytes"]:
            raise AcquisitionError("PyPI artifact projection mismatch: %s" % name)
        requires = _normalize_requires(info.get("requires_dist"))
        if name == "temporalio":
            required_names = [item.split("=", 1)[0].split("<", 1)[0].split(">", 1)[0].lower().replace("_", "-") for item in requires]
            for required in ["nexus-rpc", "protobuf", "types-protobuf", "typing-extensions"]:
                if required not in required_names:
                    raise AcquisitionError("PyPI dependency missing: %s" % required)
            dateutil = [item for item in requires if item.lower().replace("_", "-").startswith("python-dateutil")]
            if len(dateutil) != 1 or "python_full_version < \"3.11\"" not in dateutil[0]:
                raise AcquisitionError("python-dateutil exclusion marker mismatch")
        elif name == "nexus-rpc":
            normalized = [item.lower().replace("_", "-").replace(" ", "") for item in requires]
            if not any(item.startswith("typing-extensions>=4.12.2") for item in normalized):
                raise AcquisitionError("nexus-rpc dependency mismatch")
        elif requires:
            raise AcquisitionError("unexpected dependency metadata: %s" % name)
    pip_data = strict_json_bytes(responses["pypi-pip"]["body"])
    pip_info = pip_data.get("info", {})
    pip_lock = locks["python"]["bundled_pip"]
    pip_license_values = {value for value in [pip_info.get("license_expression"), pip_info.get("license")] if value}
    if (pip_info.get("version") != pip_lock["version"] or pip_info.get("requires_python") != pip_lock["requires_python"]
            or (pip_info.get("requires_dist") or []) != [] or "MIT" not in pip_license_values
            or len(pip_info.get("license_files") or []) != pip_lock["license_file_count"]):
        raise AcquisitionError("bundled pip PyPI projection mismatch")
    for request_id, value in responses.items():
        if request_id.startswith("github-advisories-"):
            if strict_json_bytes(value["body"]) != []:
                raise AcquisitionError("positive GitHub advisory observation")
        if request_id.startswith("osv-"):
            data = strict_json_bytes(value["body"])
            if data.get("vulns", []) != []:
                raise AcquisitionError("positive OSV advisory observation")


def download_artifacts(locks, root, signal_controller, deadline):
    artifacts_dir = root / "artifacts"
    results = []
    allowed = set(locks["network"]["artifact_initial_hosts"] + [locks["network"]["github_redirect_host"]])
    for artifact in locks["artifacts"]:
        signal_controller.check_abort()
        body, hops, final_url, _status = http_body(
            artifact["url"], "GET", None, allowed, artifact["redirects"],
            artifact["bytes"], artifact["bytes"], deadline,
            locks["network"]["github_redirect_host"] if artifact["redirects"] else None,
        )
        if sha256_bytes(body) != artifact["sha256"]:
            raise AcquisitionError("artifact digest mismatch: %s" % artifact["name"])
        partial = artifacts_dir / (artifact["name"] + ".partial")
        final = artifacts_dir / artifact["name"]
        fd = os.open(str(partial), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            _write_all(fd, body)
            os.fsync(fd)
        finally:
            os.close(fd)
        no_replace_rename(partial, final)
        fsync_dir(artifacts_dir)
        results.append({"name": artifact["name"], "bytes": len(body), "sha256": sha256_bytes(body), "hops": hops, "final_url": final_url})
    checksum_path = artifacts_dir / "checksums.txt"
    expected_line = locks["artifacts"][2]["sha256"].split(":", 1)[1] + "  " + locks["artifacts"][2]["name"]
    if expected_line not in checksum_path.read_text(encoding="utf-8").splitlines():
        raise AcquisitionError("CLI checksum file does not bind exact archive")
    return results


def safe_member_path(name, top_level=None):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise AcquisitionError("unsafe archive path: %s" % name)
    if top_level and path.parts[0] != top_level:
        raise AcquisitionError("unexpected archive top level: %s" % name)
    return path


def inspect_tar(path, kind, locks):
    inventory = []
    with tarfile.open(path, "r:*") as archive:
        for member in archive.getmembers():
            top = locks["archive"]["python_top_level"] if kind == "python" else None
            posix = safe_member_path(member.name, top)
            relative = PurePosixPath(*posix.parts[1:]) if kind == "python" else posix
            if member.islnk() or member.ischr() or member.isblk() or member.isfifo() or member.isdev():
                raise AcquisitionError("forbidden archive member type: %s" % member.name)
            member_type = "directory" if member.isdir() else "regular" if member.isfile() else "symlink" if member.issym() else "other"
            if member_type == "other":
                raise AcquisitionError("unsupported archive member type: %s" % member.name)
            if member.issym():
                if kind != "python":
                    raise AcquisitionError("CLI symlink forbidden")
                expected = locks["archive"]["python_symlinks"].get(str(relative))
                if expected != member.linkname:
                    raise AcquisitionError("unexpected CPython symlink")
                target = PurePosixPath("/archive-root") / relative.parent / member.linkname
                normalized = os.path.normpath(str(target))
                if normalized != "/archive-root" and not normalized.startswith("/archive-root/"):
                    raise AcquisitionError("symlink normalization failure")
            inventory.append({"path": member.name.rstrip("/"), "type": member_type, "bytes": member.size,
                              "mode": stat.S_IMODE(member.mode), "link": member.linkname if member.issym() else None})
    if kind == "python":
        observed = {item["path"].split("/", 1)[1]: item["link"] for item in inventory if item["type"] == "symlink"}
        if observed != locks["archive"]["python_symlinks"]:
            raise AcquisitionError("CPython symlink set mismatch")
    else:
        executables = [item for item in inventory if item["type"] == "regular" and PurePosixPath(item["path"]).name == "temporal" and item["mode"] & 0o111]
        if len(executables) != 1:
            raise AcquisitionError("CLI archive must contain exactly one executable temporal")
    digest = sha256_bytes(canonical_json_bytes(sorted(inventory, key=lambda item: item["path"])))
    return inventory, digest


def extract_tar(path, destination, kind, locks):
    destination.mkdir(mode=0o700)
    with tarfile.open(path, "r:*") as archive:
        members = archive.getmembers()
        for member in members:
            posix = safe_member_path(member.name, locks["archive"]["python_top_level"] if kind == "python" else None)
            relative_parts = posix.parts[1:] if kind == "python" else posix.parts
            target = destination.joinpath(*relative_parts)
            resolved_parent = target.parent.resolve()
            if destination.resolve() != resolved_parent and destination.resolve() not in resolved_parent.parents:
                raise AcquisitionError("archive extraction path escape")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True, mode=0o700)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                source = archive.extractfile(member)
                if source is None:
                    raise AcquisitionError("archive regular member unavailable")
                fd = os.open(str(target), os.O_WRONLY | os.O_CREAT | os.O_EXCL, stat.S_IMODE(member.mode) & 0o777)
                with source, os.fdopen(fd, "wb") as output:
                    shutil.copyfileobj(source, output, 1024 * 1024)
                    output.flush()
                    os.fsync(output.fileno())
            elif member.issym():
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                os.symlink(member.linkname, target)
            else:
                raise AcquisitionError("unsupported extraction member")


def clean_environment(locks, root):
    env = dict(locks["build_environment"])
    env["HOME"] = str(root / "home")
    env["TMPDIR"] = str(root / "tmp")
    return env


def validate_embedded_pip(locks, source, pypi_body):
    pip_lock = locks["python"]["bundled_pip"]
    path = source / pip_lock["relative_path"]
    if path.stat().st_size != pip_lock["bytes"] or sha256_file(path) != pip_lock["sha256"]:
        raise AcquisitionError("bundled pip wheel drift")
    with zipfile.ZipFile(path) as wheel:
        names = wheel.namelist()
        license_names = [name for name in names if ".dist-info/licenses/" in name and not name.endswith("/")]
        if len(license_names) != pip_lock["license_file_count"] or pip_lock["vendor_manifest"] not in names:
            raise AcquisitionError("bundled pip license/vendor inventory mismatch")
        pypi_license_files = strict_json_bytes(pypi_body).get("info", {}).get("license_files") or []
        wheel_license_files = sorted(name.split(".dist-info/licenses/", 1)[1] for name in license_names)
        if sorted(pypi_license_files) != wheel_license_files:
            raise AcquisitionError("bundled pip PyPI/wheel license-file mismatch")
        metadata_name = next((name for name in names if name.endswith(".dist-info/METADATA")), None)
        metadata = wheel.read(metadata_name).decode("utf-8") if metadata_name else ""
        if "Version: 26.2.1\n" not in metadata or "Requires-Python: >=3.10\n" not in metadata or "Requires-Dist:" in metadata:
            raise AcquisitionError("bundled pip metadata mismatch")
        license_inventory = [{"path": name, "bytes": len(wheel.read(name)),
                              "sha256": sha256_bytes(wheel.read(name))} for name in sorted(license_names)]
        vendor_bytes = wheel.read(pip_lock["vendor_manifest"])
    return {"path": str(path), "sha256": sha256_file(path), "licenses": license_inventory,
            "vendor_manifest": {"path": pip_lock["vendor_manifest"], "bytes": len(vendor_bytes),
                                "sha256": sha256_bytes(vendor_bytes)}}


def _tree_size(root):
    total = 0
    for path in root.rglob("*"):
        if path.is_file() and not path.is_symlink():
            total += path.stat().st_size
    return total


def tree_inventory(root):
    entries = []
    for path in sorted(root.rglob("*"), key=lambda value: value.relative_to(root).as_posix()):
        relative = path.relative_to(root).as_posix()
        info = path.lstat()
        if stat.S_ISREG(info.st_mode):
            entries.append({"path": relative, "type": "regular", "mode": stat.S_IMODE(info.st_mode),
                            "bytes": info.st_size, "sha256": sha256_file(path)})
        elif stat.S_ISDIR(info.st_mode):
            entries.append({"path": relative, "type": "directory", "mode": stat.S_IMODE(info.st_mode), "bytes": 0, "sha256": None})
        elif stat.S_ISLNK(info.st_mode):
            entries.append({"path": relative, "type": "symlink", "mode": stat.S_IMODE(info.st_mode),
                            "bytes": len(os.readlink(path).encode("utf-8")), "sha256": sha256_bytes(os.readlink(path).encode("utf-8"))})
        else:
            raise AcquisitionError("unsupported tree entry: %s" % relative)
    return entries


def macho_magic(path, locks):
    with open(path, "rb") as stream:
        magic = stream.read(4).hex()
    return magic in locks["macho"]["magic_hex"]


def scan_macho(locks, root, registry, env, stage_deadline):
    results = []
    ordinal = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or not macho_magic(path, locks):
            continue
        ordinal += 1
        item = {"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)}
        for mode in ["-L", "-D", "-l"]:
            result = registry.run([locks["host"]["otool"], mode, str(path)], root, env,
                                  "otool-%04d-%s" % (ordinal, mode[1:]),
                                  min(60, max(1, stage_deadline - time.monotonic())))
            output = Path(result["stdout"]).read_text(encoding="utf-8")
            item[mode] = output
            if mode == "-L":
                item["loaders"] = [line.strip().split(" (", 1)[0] for line in output.splitlines()[1:] if line.strip()]
        rpaths = []
        lines = item["-l"].splitlines()
        for index, line in enumerate(lines):
            if line.strip() == "cmd LC_RPATH":
                for later in lines[index + 1:index + 5]:
                    stripped = later.strip()
                    if stripped.startswith("path "):
                        rpaths.append(stripped[5:].split(" (offset ", 1)[0])
                        break
        for rpath in rpaths:
            if rpath.startswith("@loader_path/"):
                resolved = (path.parent / rpath[len("@loader_path/"):]).resolve()
            elif rpath.startswith("@executable_path/"):
                resolved = (root / rpath[len("@executable_path/"):]).resolve()
            else:
                resolved = Path(rpath).resolve()
            if not any(str(resolved).startswith(prefix) for prefix in locks["macho"]["allowed_prefixes"]):
                raise AcquisitionError("Mach-O rpath outside allowlist: %s" % rpath)
        for loader in item.get("loaders", []):
            candidates = []
            if loader.startswith("@rpath/"):
                suffix = loader[len("@rpath/"):]
                for rpath in rpaths:
                    base = rpath.replace("@loader_path", str(path.parent)).replace("@executable_path", str(root))
                    candidates.append(Path(base) / suffix)
            elif loader.startswith("@loader_path/"):
                candidates.append(path.parent / loader[len("@loader_path/"):])
            elif loader.startswith("@executable_path/"):
                suffix = loader[len("@executable_path/"):]
                candidates.extend([root / "python-3.14.7/bin" / suffix, root / "temporal-cli-1.9.1" / suffix])
            else:
                candidates.append(Path(loader))
            resolved_candidates = [candidate.resolve() for candidate in candidates if candidate.exists()]
            if not resolved_candidates or not any(any(str(candidate).startswith(prefix) for prefix in locks["macho"]["allowed_prefixes"])
                                                  for candidate in resolved_candidates):
                raise AcquisitionError("Mach-O loader cannot be resolved inside allowlist: %s" % loader)
        item["rpaths"] = sorted(rpaths)
        results.append(item)
    return results


def installed_distribution_inventory(root):
    sdk_site = root / "sdk-site"
    results = []
    for dist_info in sorted(sdk_site.glob("*.dist-info"), key=lambda path: path.name.lower()):
        metadata_path = dist_info / "METADATA"
        if not metadata_path.is_file() or metadata_path.is_symlink():
            raise AcquisitionError("installed distribution metadata missing")
        message = email.parser.BytesParser().parsebytes(metadata_path.read_bytes())
        licenses = []
        for path in sorted(dist_info.rglob("*")):
            if path.is_file() and not path.is_symlink() and ("license" in path.name.lower() or "licenses" in path.parts):
                licenses.append({"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
                                 "sha256": sha256_file(path)})
        results.append({
            "dist_info": dist_info.relative_to(root).as_posix(),
            "name": message.get("Name"), "version": message.get("Version"),
            "license": message.get("License"), "license_expression": message.get("License-Expression"),
            "requires_python": message.get("Requires-Python"),
            "requires_dist": sorted(message.get_all("Requires-Dist") or []),
            "metadata_sha256": sha256_file(metadata_path), "licenses": licenses,
        })
    return results


def build_and_install(locks, root, registry, metadata):
    artifacts = root / "artifacts"
    source = root / "source"
    cli_dir = root / "temporal-cli-1.9.1"
    python_inventory, python_inventory_digest = inspect_tar(artifacts / "Python-3.14.7.tar.xz", "python", locks)
    cli_inventory, cli_inventory_digest = inspect_tar(artifacts / "temporal_cli_1.9.1_darwin_arm64.tar.gz", "cli", locks)
    extract_tar(artifacts / "Python-3.14.7.tar.xz", source, "python", locks)
    extract_tar(artifacts / "temporal_cli_1.9.1_darwin_arm64.tar.gz", cli_dir, "cli", locks)
    pip_info = validate_embedded_pip(locks, source, metadata["pypi-pip"]["body"])
    env = clean_environment(locks, root)
    stage_deadline = time.monotonic() + locks["resources"]["build_install_seconds"]

    def remaining(cap):
        value = stage_deadline - time.monotonic()
        if value <= 0:
            raise AcquisitionError("build/install aggregate deadline exceeded")
        return min(cap, value)

    prefix = root / locks["python"]["prefix"]
    configure = [item.replace("$ROOT", str(root)) for item in locks["python"]["configure_argv"]]
    commands = []
    host_versions = []
    for name, argv, expected in [
        ("clang", [locks["host"]["cc"], "--version"], locks["host"]["xcode_clang_version"]),
        ("make", [locks["host"]["make"], "--version"], locks["host"]["make_version"]),
        ("tar", [locks["host"]["tar"], "--version"], locks["host"]["tar_version_prefix"]),
    ]:
        result = registry.run(argv, root, env, "host-version-" + name, remaining(60))
        output = Path(result["stdout"]).read_text(encoding="utf-8")
        if expected not in output.splitlines()[0]:
            raise AcquisitionError("host tool version output drift: %s" % name)
        host_versions.append({"tool": name, "output": output, "command": result})
    commands.append(registry.run(configure, source, env, "configure", remaining(600)))
    commands.append(registry.run(locks["python"]["make_argv"], source, env, "make", remaining(1800)))
    commands.append(registry.run(locks["python"]["install_argv"], source, env, "make-install", remaining(300)))
    python = prefix / "bin" / "python3.14"
    if not python.is_file() or not prefix.resolve().is_relative_to(root.resolve()):
        raise AcquisitionError("task-local Python prefix invalid")
    wheel_names = [item["name"] for item in locks["artifacts"] if item["role"] in ("temporal-sdk", "sdk-dependency")]
    pip_argv = [str(python), "-m", "pip", "--isolated", "install", "--no-index", "--no-deps",
                "--no-compile", "--disable-pip-version-check", "--target", str(root / "sdk-site")]
    pip_argv.extend(str(artifacts / name) for name in wheel_names)
    commands.append(registry.run(pip_argv, root, env, "pip-install", remaining(300)))
    pip_check_env = dict(env)
    pip_check_env["PYTHONPATH"] = str(root / "sdk-site")
    commands.append(registry.run([str(python), "-m", "pip", "check"], root,
                                 pip_check_env, "pip-check", remaining(120)))
    verify_code = (
        "import json,platform,site,ssl,sys;"
        "sys.path.insert(0,%r);"
        "import temporalio,nexusrpc,google.protobuf,typing_extensions;"
        "import _ssl,_hashlib,readline,_sqlite3,zlib;"
        "print(json.dumps({'version':list(sys.version_info[:3]),'machine':platform.machine(),"
        "'openssl':ssl.OPENSSL_VERSION,'user_site':site.ENABLE_USER_SITE,'paths':sys.path}))"
    ) % str(root / "sdk-site")
    commands.append(registry.run([str(python), "-B", "-I", "-S", "-c", verify_code], root, env, "python-verify", remaining(120)))
    import_observation = strict_json_file(commands[-1]["stdout"])
    if import_observation.get("version") != [3, 14, 7] or import_observation.get("machine") != "arm64" or import_observation.get("openssl") != locks["python"]["openssl_version"] or import_observation.get("user_site") not in (False, None):
        raise AcquisitionError("task-local interpreter observation mismatch")
    tags_code = "import json;from pip._vendor.packaging.tags import sys_tags;print(json.dumps([str(x) for x in sys_tags()]))"
    commands.append(registry.run([str(python), "-B", "-I", "-c", tags_code], root, env, "python-tags", remaining(120)))
    supported_tags = strict_json_file(commands[-1]["stdout"])
    required_tags = ["cp310-abi3-macosx_11_0_arm64", "cp310-abi3-macosx_10_9_universal2"]
    if not all(any(tag.endswith(required) for tag in supported_tags) for required in required_tags):
        raise AcquisitionError("native wheel tag is not supported")
    cli_candidates = [path for path in cli_dir.rglob("temporal") if path.is_file() and not path.is_symlink()]
    if len(cli_candidates) != 1:
        raise AcquisitionError("installed CLI executable count mismatch")
    cli = cli_candidates[0]
    commands.append(registry.run([str(cli), "--version"], root, env, "cli-version", remaining(60)))
    cli_output = Path(commands[-1]["stdout"]).read_text(encoding="utf-8")
    if locks["temporal_cli"]["version"] not in cli_output:
        raise AcquisitionError("CLI version mismatch")
    macho = scan_macho(locks, root, registry, env, stage_deadline)
    distributions = installed_distribution_inventory(root)
    observed_packages = {item["name"].lower().replace("_", "-"): item["version"] for item in distributions}
    expected_packages = {item["name"].lower().replace("_", "-"): item["version"] for item in locks["packages"]}
    if observed_packages != expected_packages:
        raise AcquisitionError("installed distribution set mismatch")
    package_locks = {item["name"].lower().replace("_", "-"): item for item in locks["packages"]}
    for distribution in distributions:
        normalized = distribution["name"].lower().replace("_", "-")
        expected = package_locks[normalized]
        licenses = {value for value in [distribution["license_expression"], distribution["license"]] if value}
        allowed_licenses = {expected["license"]}
        if normalized == "protobuf":
            allowed_licenses.add(expected["accepted_metadata_license"])
        if not licenses.intersection(allowed_licenses) or not distribution["licenses"]:
            raise AcquisitionError("installed license evidence mismatch: %s" % normalized)
    extensions = []
    for path in sorted(prefix.rglob("*")):
        if path.is_file() and not path.is_symlink() and path.suffix == ".so" and macho_magic(path, locks):
            extensions.append({"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)})
    if _tree_size(root) > locks["resources"]["root_bytes"]:
        raise AcquisitionError("owned root byte cap exceeded")
    return {
        "python_archive_inventory_digest": python_inventory_digest,
        "python_archive_member_count": len(python_inventory),
        "cli_archive_inventory_digest": cli_inventory_digest,
        "cli_archive_member_count": len(cli_inventory),
        "bundled_pip": pip_info,
        "commands": commands,
        "host_versions": host_versions,
        "macho": macho,
        "installed_distributions": distributions,
        "import_observation": import_observation,
        "supported_tags": supported_tags,
        "extension_inventory": extensions,
        "python": str(python),
        "cli": str(cli),
    }


def remove_owned_root(locks, root, marker_payload, registry):
    if not registry.terminal():
        raise AcquisitionError("cannot remove root before process registry terminal")
    marker = root / locks["paths"]["owner_marker"]
    if strict_json_file(marker) != marker_payload:
        raise AcquisitionError("owner marker mismatch; root preserved")
    verify_runtime_absence(root)
    shutil.rmtree(root)
    if root.exists() or root.is_symlink():
        raise AcquisitionError("owned root cleanup failed")


def publish_record(signal_controller, record, registry):
    payload = canonical_json_bytes(record)
    temp = RECORD_PATH.with_name(".%s.tmp.%s" % (RECORD_PATH.name, os.getpid()))
    with signal_controller.mutex:
        signal_controller.check_abort()
        if record.get("state") == "success" and not registry.terminal():
            raise AcquisitionError("success publication requires terminal process registry")
        signal_controller.state = "publication-committing"
        fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            _write_all(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
        try:
            os.link(temp, RECORD_PATH)
            temp.unlink()
            fsync_dir(RECORD_PATH.parent)
            signal_controller.state = "publication-committed"
        except Exception:
            try:
                temp.unlink()
            except FileNotFoundError:
                pass
            raise


def verify_runtime_absence(root):
    if any(path.suffix.lower() in (".sqlite", ".sqlite3", ".db") for path in root.rglob("*")):
        raise AcquisitionError("runtime database path exists")
    if any(path.name.endswith(".partial") or ".tmp." in path.name for path in root.rglob("*")):
        raise AcquisitionError("partial or temporary path exists")
    for port in (7233, 7243, 9090):
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.settimeout(0.2)
        try:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise AcquisitionError("runtime listener present on port %d" % port)
        finally:
            probe.close()


def recordable_process_registry(registry):
    result = []
    for entry in registry.entries:
        result.append({key: value for key, value in entry.items()
                       if key not in ("kqueue", "control_fd", "result_fd")})
    return result


def execute_acquisition():
    locks = load_locks()
    validate_authority_inputs(locks)
    gate = validate_execution_gate(locks)
    root = Path(locks["paths"]["root"])
    controller = SignalController()
    controller.start()
    acquisition_id = hashlib.sha256(os.urandom(32)).hexdigest()
    claimed_root = None
    marker = None
    registry = None
    started = time.monotonic()
    stage = "local-preflight"
    try:
        set_and_verify_sigchld_default()
        registry = CommandRegistry(locks, controller)
        validate_host(locks)
        if root.exists() or root.is_symlink() or RECORD_PATH.exists() or RECORD_PATH.is_symlink():
            raise AcquisitionError("root or record is not absent")
        controller.check_abort()
        claimed_root, marker = claim_root(locks, acquisition_id, gate["tuple"])
        initialize_root_layout(locks, claimed_root)
        stage = "metadata"
        metadata = capture_metadata(locks, claimed_root, controller,
                                    started + locks["resources"]["preflight_metadata_seconds"])
        validate_metadata(locks, metadata)
        stage = "transfer"
        downloads = download_artifacts(locks, claimed_root, controller,
                                       time.monotonic() + locks["resources"]["transfer_seconds"])
        stage = "build-install"
        build = build_and_install(locks, claimed_root, registry, metadata)
        controller.check_abort()
        if not registry.terminal():
            raise AcquisitionError("process registry is not terminal")
        verify_runtime_absence(claimed_root)
        entries = tree_inventory(claimed_root)
        if any(item["path"].endswith(".partial") for item in entries):
            raise AcquisitionError("partial artifact remains")
        record = {
            "schema": "veronica-tf00-t2-t3-toolchain-acquisition-record-v2",
            "acquisition_id": acquisition_id,
            "candidate_subject": gate["subject"],
            "state": "success",
            "metadata_complete": True,
            "root_preserved_for_inspection": False,
            "cleanup_complete": True,
            "owned_processes_absent": True,
            "root": str(claimed_root),
            "owner_marker": marker,
            "downloads": downloads,
            "metadata_ledger_sha256": sha256_file(claimed_root / locks["paths"]["metadata_ledger"]),
            "build": build,
            "tree_entries": entries,
            "tree_digest": sha256_bytes(canonical_json_bytes(entries)),
            "process_registry": recordable_process_registry(registry),
        }
        stage = "publication"
        publish_record(controller, record, registry)
        os._exit(0)
    except Exception as error:
        if claimed_root is not None and stage == "metadata":
            failure = {
                "schema": "veronica-tf00-t2-t3-toolchain-acquisition-record-v2",
                "acquisition_id": acquisition_id,
                "candidate_subject": gate["subject"],
                "state": "failed",
                "stage": stage,
                "error": str(error),
                "metadata_complete": False,
                "root_preserved_for_inspection": True,
                "cleanup_complete": False,
                "owned_processes_absent": registry.terminal(),
                "disposition": "owned-root-preserved-partial-metadata-no-retry",
                "root": str(claimed_root), "owner_marker": marker,
                "metadata_ledger_sha256": sha256_file(claimed_root / locks["paths"]["metadata_ledger"]),
                "process_registry": recordable_process_registry(registry),
            }
            if not RECORD_PATH.exists() and not controller.abort_latch:
                publish_record(controller, failure, registry)
        elif claimed_root is not None and registry is not None and not RECORD_PATH.exists():
            cleanup_error = None
            try:
                for entry in registry.entries:
                    if entry.get("state") != "verified-group-absent-and-direct-child-reaped" and entry.get("identity"):
                        registry._close_entry(entry, normal=False)
                remove_owned_root(locks, claimed_root, marker, registry)
            except Exception as cleanup_exception:
                cleanup_error = str(cleanup_exception)
            failure = {
                "schema": "veronica-tf00-t2-t3-toolchain-acquisition-record-v2",
                "acquisition_id": acquisition_id,
                "candidate_subject": gate["subject"],
                "state": "failed", "stage": stage, "error": str(error),
                "metadata_complete": stage not in ("local-preflight", "metadata"),
                "root_preserved_for_inspection": cleanup_error is not None,
                "cleanup_complete": cleanup_error is None,
                "owned_processes_absent": registry.terminal(),
                "disposition": ("owned-root-preserved-cleanup-ambiguous-no-retry" if cleanup_error
                                else "owned-root-removed-failed-no-retry"),
                "cleanup_error": cleanup_error,
                "root": str(claimed_root) if cleanup_error else None,
                "owner_marker": marker,
                "process_registry": recordable_process_registry(registry),
            }
            if not controller.abort_latch:
                publish_record(controller, failure, registry)
        os._exit(1)


def _synthetic_tests(locks):
    assert secure_url("https://pypi.org/pypi/pip/26.2.1/json", set(locks["network"]["metadata_hosts"]))
    for bad in ["http://pypi.org/x", "https://user@pypi.org/x", "https://127.0.0.1/x", "https://pypi.org:444/x"]:
        try:
            secure_url(bad, set(locks["network"]["metadata_hosts"]))
        except AcquisitionError:
            pass
        else:
            raise AssertionError("unsafe URL accepted: %s" % bad)
    with tempfile.TemporaryDirectory(prefix="veronica-acq-v2-offline-") as temp:
        base = Path(temp)
        safe_member_path("Python-3.14.7/Lib/x.py", "Python-3.14.7")
        for bad in ["/absolute", "../escape", "Python-3.14.7/../../escape"]:
            try:
                safe_member_path(bad, "Python-3.14.7" if bad.startswith("Python") else None)
            except AcquisitionError:
                pass
            else:
                raise AssertionError("unsafe archive path accepted")
        raw = base / "raw"
        raw.mkdir()
        destination = raw / "one"
        exclusive_durable_file(destination, b"one")
        try:
            exclusive_durable_file(destination, b"two")
        except OSError:
            pass
        else:
            raise AssertionError("no-replace metadata write replaced a file")
        first = [{"path": "a", "type": "regular", "mode": 384, "bytes": 1, "sha256": sha256_bytes(b"x")}]
        second = json.loads(json.dumps(first))
        assert sha256_bytes(canonical_json_bytes(first)) == sha256_bytes(canonical_json_bytes(second))
        second[0]["bytes"] = 2
        assert sha256_bytes(canonical_json_bytes(first)) != sha256_bytes(canonical_json_bytes(second))
    return {
        "tests": ["url-policy", "archive-paths", "no-replace-write", "tree-mutation"],
        "network": False, "install": False, "runtime": False,
    }


class _OfflineSignal:
    def __init__(self):
        self.abort_latch = False
        self.wake_read, self.wake_write = os.pipe()

    def check_abort(self):
        if self.abort_latch:
            raise AcquisitionError("offline abort")


def _offline_process_helper(case, sentinel=None):
    locks = load_locks()
    validate_authority_inputs(locks)
    validate_candidate_write_gate(locks)
    with tempfile.TemporaryDirectory(prefix="veronica-acq-v2-process-") as temp:
        test_root = Path(temp)
        (test_root / "logs").mkdir()
        locks["paths"]["root"] = str(test_root)
        locks["resources"]["term_grace_seconds"] = 1
        set_and_verify_sigchld_default()
        if case == "sigchld-reset":
            signal.signal(signal.SIGCHLD, signal.SIG_IGN)
            set_and_verify_sigchld_default()
            return 0
        if case == "sigchld-nocldwait":
            libc = ctypes.CDLL(None, use_errno=True)
            libc.sigaction.argtypes = [ctypes.c_int, ctypes.POINTER(SigAction), ctypes.POINTER(SigAction)]
            action = SigAction(ctypes.c_void_p(0), ctypes.c_uint32(0), ctypes.c_int(SA_NOCLDWAIT))
            if libc.sigaction(signal.SIGCHLD, ctypes.byref(action), None) != 0:
                return 1
            set_and_verify_sigchld_default()
            return 0
        if case == "echild":
            pid = os.posix_spawn("/usr/bin/true", ["/usr/bin/true"], os.environ.copy(),
                                 setsid=True, setsigdef=(signal.SIGCHLD,), setsigmask=())
            os.waitpid(pid, 0)
            return 0 if not peek_waitable_child(pid) else 1
        if case in ("foreign-root", "marker-mismatch", "cleanup-probe"):
            class EmptyRegistry:
                entries = []
                @staticmethod
                def terminal():
                    return True
            test_locks = json.loads(json.dumps(locks))
            owned = test_root / "owned"
            test_locks["paths"]["root"] = str(owned)
            if case == "foreign-root":
                owned.mkdir()
                try:
                    claim_root(test_locks, "test", "test-token")
                except AcquisitionError:
                    return 0 if owned.is_dir() else 1
                return 1
            owned.mkdir()
            marker = {"schema": test_locks["paths"]["owner_schema"], "acquisition_id": "test",
                      "candidate_subject": candidate_subject_digest(), "plan_token": "test-token"}
            (owned / test_locks["paths"]["owner_marker"]).write_bytes(canonical_json_bytes(marker))
            if case == "marker-mismatch":
                try:
                    remove_owned_root(test_locks, owned, dict(marker, acquisition_id="wrong"), EmptyRegistry())
                except AcquisitionError:
                    return 0 if owned.is_dir() else 1
                return 1
            (owned / "unexpected.sqlite").write_bytes(b"x")
            try:
                remove_owned_root(test_locks, owned, marker, EmptyRegistry())
            except AcquisitionError:
                return 0 if owned.is_dir() else 1
            return 1
        if case == "publication":
            class PublicationController:
                def __init__(self):
                    self.mutex = threading.Lock()
                    self.state = "precommit"

                @staticmethod
                def check_abort():
                    return None

            class TerminalRegistry:
                @staticmethod
                def terminal():
                    return True

            globals()["RECORD_PATH"] = test_root / "record.json"
            controller = PublicationController()
            record = {"state": "success", "test": "offline-publication"}
            publish_record(controller, record, TerminalRegistry())
            return 0 if (controller.state == "publication-committed" and
                         strict_json_file(RECORD_PATH) == record and
                         not list(test_root.glob(".record.json.tmp.*"))) else 1
        if case == "signal-precommit":
            controller = SignalController()
            controller.start()
            os.kill(os.getpid(), signal.SIGTERM)
            deadline = time.monotonic() + 2
            while not controller.abort_latch and time.monotonic() < deadline:
                time.sleep(0.01)
            return 0 if controller.abort_latch and controller.state == "precommit" else 1
        if case == "signal-postcommit":
            controller = SignalController()
            controller.start()
            with controller.mutex:
                controller.state = "publication-committed"
            os.kill(os.getpid(), signal.SIGTERM)
            deadline = time.monotonic() + 2
            while not controller.post_completion_signals and time.monotonic() < deadline:
                time.sleep(0.01)
            return 0 if not controller.abort_latch and controller.post_completion_signals else 1
        if case == "os-exit":
            os._exit(23)
        offline_signal = _OfflineSignal()
        registry = CommandRegistry(locks, offline_signal, mode="offline-test")
        env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"}
        if case == "success":
            registry.run(["/usr/bin/true"], test_root, env, "success", 10)
            return 0 if registry.terminal() else 1
        if case in ("descendant", "term-ignoring-descendant"):
            argv = [sys.executable, str(SCRIPT), "--test-target", "--test-case", case]
            try:
                registry.run(argv, test_root, env, case, 10)
            except AcquisitionError:
                return 0 if registry.terminal() else 1
            return 1
        if case == "watchdog-crash":
            argv = [sys.executable, str(SCRIPT), "--test-target", "--test-case", "long"]
            try:
                registry.run(argv, test_root, env, case, 10, fault="watchdog-crash")
            except AcquisitionError:
                return 0 if registry.terminal() else 1
            return 1
        if case == "ready-auth-failure":
            try:
                registry.run(["/usr/bin/true"], test_root, env, case, 10,
                             fault="ready-auth-failure")
            except AcquisitionError:
                return 0 if registry.terminal() else 1
            return 1
        if case in ("parent-exit", "pre-release-parent-exit"):
            argv = [sys.executable, str(SCRIPT), "--test-target", "--test-case", "long"]
            registry.run(argv, test_root, env, case, 10, fault=case, sentinel=sentinel)
            return 1
        raise AcquisitionError("unknown offline process case")


def _test_target(case):
    locks = load_locks()
    validate_authority_inputs(locks)
    validate_candidate_write_gate(locks)
    pid, pgid, sid = os.getpid(), os.getpgrp(), os.getsid(0)
    if pid == pgid or pgid != sid or os.getppid() != pgid:
        raise AcquisitionError("offline test target topology mismatch")
    if case in ("descendant", "term-ignoring-descendant"):
        leaf_argv = [sys.executable, str(SCRIPT), "--test-leaf", "--test-case", case]
        os.posix_spawn(sys.executable, leaf_argv, os.environ.copy(), setpgroup=os.getpgrp(),
                       setsigdef=(signal.SIGCHLD,), setsigmask=())
        os._exit(0)
    if case == "long":
        time.sleep(30)
        return 0
    raise AcquisitionError("unknown test target")


def _test_leaf(case):
    locks = load_locks()
    validate_authority_inputs(locks)
    validate_candidate_write_gate(locks)
    if os.getpid() == os.getpgrp() or os.getpgrp() != os.getsid(0):
        raise AcquisitionError("offline test leaf topology mismatch")
    if case == "term-ignoring-descendant":
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    time.sleep(30)
    return 0


def describe():
    locks = load_locks()
    return {
        "candidate_id": locks["candidate_id"],
        "state": locks["state"],
        "files": ["LOCKS.json", "acquire_toolchain.py", "verify_acquisition.py"],
        "modes": ["describe", "gate", "offline-self-test", "execute"],
        "execute_authorized": False,
    }


def parse_args(argv):
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--describe", action="store_true")
    modes.add_argument("--gate", action="store_true")
    modes.add_argument("--offline-self-test", action="store_true")
    modes.add_argument("--execute", action="store_true")
    modes.add_argument("--watchdog", action="store_true")
    modes.add_argument("--exec-wrapper", action="store_true")
    modes.add_argument("--offline-process-helper", action="store_true")
    modes.add_argument("--test-target", action="store_true")
    modes.add_argument("--test-leaf", action="store_true")
    parser.add_argument("--nonce")
    parser.add_argument("--ready-fd", type=int)
    parser.add_argument("--control-fd", type=int)
    parser.add_argument("--start-fd", type=int)
    parser.add_argument("--result-fd", type=int)
    parser.add_argument("--cwd")
    parser.add_argument("--argv-hex")
    parser.add_argument("--env-hex")
    parser.add_argument("--expected-pgid", type=int)
    parser.add_argument("--expected-sid", type=int)
    parser.add_argument("--term-grace", type=float, default=5.0)
    parser.add_argument("--start-timeout", type=float, default=15.0)
    parser.add_argument("--close-timeout", type=float, default=15.0)
    parser.add_argument("--cpu-seconds", type=int, default=60)
    parser.add_argument("--file-bytes", type=int, default=16777216)
    parser.add_argument("--test-case")
    parser.add_argument("--sentinel")
    parser.add_argument("--internal-mode")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.watchdog:
        watchdog_main(args)
        return 0
    if args.exec_wrapper:
        exec_wrapper_main(args)
        return 0
    if args.offline_process_helper:
        return _offline_process_helper(args.test_case, args.sentinel)
    if args.test_target:
        return _test_target(args.test_case)
    if args.test_leaf:
        return _test_leaf(args.test_case)
    if args.execute:
        execute_acquisition()
        return 1
    if args.describe:
        print(json.dumps(describe(), sort_keys=True))
        return 0
    locks = load_locks()
    validate_authority_inputs(locks)
    if args.gate:
        project = validate_candidate_write_gate(locks)
        print(json.dumps({"state": "candidate-review-pending", "project_control": project["tuple"]}, sort_keys=True))
        return 0
    if args.offline_self_test:
        print(json.dumps(_synthetic_tests(locks), sort_keys=True))
        return 0
    raise AcquisitionError("unreachable mode")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AcquisitionError, DuplicateKeyError, AssertionError, OSError, ValueError) as error:
        print("acquisition-candidate-v2: %s" % error, file=sys.stderr)
        sys.exit(1)
