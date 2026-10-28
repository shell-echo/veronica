#!/usr/bin/env python3
"""Fail-closed T2/T3 task-local toolchain acquisition candidate v3.

Only --describe, --gate and --offline-self-test are public. Importing this
module performs no I/O. The independently gated outer verifier calls the
in-memory controller entrypoint; no argv, environment value or descriptor can
select a private supervisor, launcher, worker or target role.
"""

import argparse
import array
import ctypes
import errno
import fcntl
import email.parser
import hashlib
import ipaddress
import json
import os
import platform
import plistlib
import re
import struct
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
CLOSEOUT_PATH = CANDIDATE_DIR / "ACQUISITION_CLOSEOUT.json"
RECEIPT_PATH = CANDIDATE_DIR / "ACQUISITION_RECEIPT.json"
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
    if locks.get("schema") != "veronica-tf00-t2-t3-toolchain-acquisition-lock-v3":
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
    correction = _repo_path(authority["correction_plan_path"]).read_bytes()
    correction_start = correction.index(b"## Scope\n")
    correction_end = correction.index(b"## Ownership", correction_start)
    correction_projection = correction[correction_start:correction_end]
    if (len(correction_projection) != 20756 or
            sha256_bytes(correction_projection) !=
            "sha256:f21d8cf76619853c4b6e8e455fcde4a0ef0eb03e7cc76a591646ba87d3d25410"):
        raise AcquisitionError("first-correction frozen projection drift")
    exact_authority = {
        "r2_review_subject_sha256": "sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69",
        "authority_correction_review_subject_sha256": "sha256:6b72da02cef2ff4d1329adb8942c7764aa5d4f3d4ced7b24f203274d9382475e",
        "authority_correction_closeout_subject_sha256": "sha256:cbdcddfcd71a9ba87d12a2cae32fac85a829600cad975a640b6c244f74d708e6",
        "authority_correction_acceptance_subject_sha256": "sha256:ea16e981a614250444429e9cdfb33f596908d1461e69042fce25941215576aa9",
        "authority_correction_state": "accepted",
        "accepted_authority": "structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory",
    }
    for key, expected_value in exact_authority.items():
        if authority.get(key) != expected_value:
            raise AcquisitionError("authority-correction binding mismatch: %s" % key)
    predecessor = CANDIDATE_DIR.parent / "t2_t3_toolchain_acquisition_v2"
    expected = {
        "LOCKS.json": (23270, "sha256:c6b553b629c94616bb88d90c3cf547af1ca0a5079c53d03b073748d0f5d8ba51"),
        "acquire_toolchain.py": (100660, "sha256:19b4655869678c2fd1005917f98b283ffa36e005947c4d1882066bf107cdcd11"),
        "verify_acquisition.py": (70005, "sha256:fee7279ed377b9b2dea973fc1d804b564a742e96a7a7d735b3b33c65e101b879"),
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
        tuples.append(_extract_backtick_line(
            text, "CurrentTF00T2T3ProcessBudgetBuildTopologyAuthorityCorrection="))
        details.append(_extract_backtick_line(
            text, "Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1;"))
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
    if locks["project_control"]["candidate_review_pending_token"] not in tuple_value:
        raise AcquisitionError("v3 candidate review-pending tuple is not active")
    detail = parse_detail(detail_value)
    expected = {
        "AuthorityDecisionState": "accepted",
        "CorrectionCandidateWriteAuthorization": "consumed",
        "CorrectionCandidateState": "written-review-pending",
        "CandidateReviewState": "not-started",
        "ArtifactAcquisitionAuthorization": "not-granted",
        "InstallAuthorization": "not-granted",
        "AcquisitionExecutionState": "not-started",
    }
    for key, value in expected.items():
        if detail.get(key) != value:
            raise AcquisitionError("candidate ProjectControl gate mismatch: %s" % key)
    if detail.get("CandidateValidationState") not in ("not-started", "passed"):
        raise AcquisitionError("candidate ProjectControl validation state mismatch")
    return {"tuple": tuple_value, "detail": detail_value}


def validate_execution_gate(locks):
    tuple_value, detail_value = read_project_control(locks)
    detail = parse_detail(detail_value)
    if "v3-candidate-reviewed-acquisition-authorized" not in tuple_value:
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
        for _attempt in range(5):
            info = ProcTaskInfo()
            size = self.lib.proc_pidinfo(pid, PROC_PIDTASKINFO, 0, ctypes.byref(info), ctypes.sizeof(info))
            if size == ctypes.sizeof(info):
                return int(info.resident_size)
            time.sleep(0.005)
        raise AcquisitionError("mandatory RSS observation unavailable: %s" % pid)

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
    root = Path(root)
    paths = [str(root / "sdk-site"), str(root / "python-3.14.7/lib/python3.14"),
             str(root / "python-3.14.7/lib/python3.14/lib-dynload")]
    return (
        "import json,os,platform,site,ssl,sys;"
        "paths=%r;"
        "assert all(os.path.isabs(x) and os.path.realpath(x)==x and not os.path.islink(x) for x in paths);"
        "sys.path[:]=paths;site.ENABLE_USER_SITE=site.check_enableusersite();"
        "import temporalio,nexusrpc,google.protobuf,typing_extensions;"
        "import _ssl,_hashlib,readline,_sqlite3,zlib;"
        "mods=[temporalio,nexusrpc,google.protobuf,typing_extensions,_ssl,_hashlib,readline,_sqlite3,zlib];"
        "files={m.__name__:os.path.realpath(m.__file__) for m in mods};"
        "assert all(any(v==p or v.startswith(p+os.sep) for p in paths) for v in files.values());"
        "print(json.dumps({'version':list(sys.version_info[:3]),'machine':platform.machine(),"
        "'openssl':ssl.OPENSSL_VERSION,'user_site':site.ENABLE_USER_SITE,'paths':sys.path,'files':files},sort_keys=True))"
    ) % paths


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
        allowed = command == ["/usr/bin/true"]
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
        allowed = (len(command) == 5 and command[1] == "-arch" and command[2] in ("arm64", "x86_64") and command[3] in ("-L", "-D", "-l") and _under(command[4], root))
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


def apply_and_verify_hard_limits(locks):
    """Apply the only universal hard rlimits authorized for v3."""
    core = locks["resource_limits"]["rlimit_core_hard"]
    nofile = locks["resource_limits"]["rlimit_nofile_hard"]
    resource.setrlimit(resource.RLIMIT_CORE, (core, core))
    resource.setrlimit(resource.RLIMIT_NOFILE, (nofile, nofile))
    if resource.getrlimit(resource.RLIMIT_CORE) != (core, core):
        raise AcquisitionError("RLIMIT_CORE readback mismatch")
    if resource.getrlimit(resource.RLIMIT_NOFILE) != (nofile, nofile):
        raise AcquisitionError("RLIMIT_NOFILE readback mismatch")
    return {"rlimit_core": core, "rlimit_nofile": nofile}


def _set_cloexec(fd):
    flags = fcntl.fcntl(fd, fcntl.F_GETFD)
    fcntl.fcntl(fd, fcntl.F_SETFD, flags | fcntl.FD_CLOEXEC)
    if not fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC:
        raise AcquisitionError("received descriptor is not close-on-exec")


def _send_socket_frame(sock, value, fds=()):
    payload = canonical_json_bytes(value)
    if len(payload) > 40 * 1024 * 1024:
        raise AcquisitionError("control frame exceeds cap")
    frame = struct.pack("!Q", len(payload)) + payload
    ancillary = []
    if fds:
        ancillary = [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", fds))]
    sent = sock.sendmsg([frame], ancillary)
    if sent != len(frame):
        raise AcquisitionError("short authenticated control-frame send")


def _recv_socket_frame(sock, deadline, expected_fds=0):
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AcquisitionError("authenticated control-frame timeout")
        readable, _, _ = select.select([sock], [], [], min(remaining, 0.25))
        if readable:
            break
    data, ancillary, flags, _address = sock.recvmsg(
        40 * 1024 * 1024 + 8,
        socket.CMSG_SPACE(max(1, expected_fds) * array.array("i").itemsize))
    if not data:
        raise AcquisitionError("authenticated control channel EOF")
    if flags & (getattr(socket, "MSG_TRUNC", 0) | getattr(socket, "MSG_CTRUNC", 0)):
        raise AcquisitionError("truncated authenticated control frame")
    fds = []
    for level, kind, content in ancillary:
        if level == socket.SOL_SOCKET and kind == socket.SCM_RIGHTS:
            values = array.array("i")
            usable = len(content) - (len(content) % values.itemsize)
            values.frombytes(content[:usable])
            fds.extend(values.tolist())
    while len(data) < 8:
        block = sock.recv(8 - len(data))
        if not block:
            raise AcquisitionError("truncated control-frame header")
        data += block
    length = struct.unpack("!Q", data[:8])[0]
    if length > 40 * 1024 * 1024:
        raise AcquisitionError("control-frame payload exceeds cap")
    body = bytearray(data[8:])
    while len(body) < length:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AcquisitionError("truncated authenticated control frame")
        readable, _, _ = select.select([sock], [], [], min(remaining, 0.25))
        if not readable:
            continue
        block = sock.recv(length - len(body))
        if not block:
            raise AcquisitionError("truncated authenticated control frame")
        body.extend(block)
    if len(body) != length or len(fds) != expected_fds:
        for fd in fds:
            os.close(fd)
        raise AcquisitionError("authenticated control-frame shape mismatch")
    for fd in fds:
        _set_cloexec(fd)
    return strict_json_bytes(bytes(body)), fds


def _close_all_except(keep):
    keep = set(keep)
    hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]
    maximum = 4096 if hard == resource.RLIM_INFINITY else min(int(hard), 4096)
    for fd in range(3, maximum):
        if fd not in keep:
            try:
                os.close(fd)
            except OSError:
                pass


def _private_target(locks, request, fds):
    identity_fd, gate_fd, stdout_fd, stderr_fd, null_fd = fds
    try:
        os.setsid()
        for sig in SIGNALS + (signal.SIGCHLD,):
            signal.signal(sig, signal.SIG_DFL)
        signal.pthread_sigmask(signal.SIG_SETMASK, set())
        if signal.pthread_sigmask(signal.SIG_BLOCK, set()):
            raise AcquisitionError("target signal mask is not empty")
        os.dup2(null_fd, 0)
        os.dup2(stdout_fd, 1)
        os.dup2(stderr_fd, 2)
        _close_all_except({identity_fd, gate_fd})
        limits = apply_and_verify_hard_limits(locks)
        resource.setrlimit(resource.RLIMIT_CPU,
                           (request["cpu_seconds"], request["cpu_seconds"]))
        resource.setrlimit(resource.RLIMIT_FSIZE,
                           (request["file_bytes"], request["file_bytes"]))
        os.chdir(request["cwd"])
        os.umask(0o077)
        identity = LibProc().bsd(os.getpid())
        if not identity or identity["pid"] != identity["pgid"] or identity["pid"] != identity["sid"]:
            raise AcquisitionError("private target identity/topology unavailable")
        identity.update({"nonce": request["target_nonce"], "ordinal": request["ordinal"],
                         "limits": limits})
        _write_all(identity_fd, canonical_json_bytes(identity))
        start = os.read(gate_fd, 1)
        os.close(identity_fd)
        os.close(gate_fd)
        if start != b"S":
            os._exit(75)
        command = request["argv"]
        environment = request["env"]
        validate_internal_command(locks, command, request["cwd"], request["mode"])
        validate_internal_environment(locks, command, environment, request["mode"])
        os.execve(command[0], command, environment)
    except BaseException as error:
        try:
            os.write(2, ("private-target-error: %s\n" % error).encode("utf-8", "replace")[:4096])
        except BaseException:
            pass
        os._exit(76)


def _terminate_external_group(observer, identity, grace):
    pgid, sid = identity["pgid"], identity["sid"]
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        return
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline:
        if not observer.group(pgid, sid):
            return
        time.sleep(0.02)
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _private_supervisor_main(locks, control_fd, parent_identity, session_nonce):
    control = socket.socket(fileno=control_fd)
    observer = LibProc()
    active = None
    try:
        os.setsid()
        for sig in SIGNALS + (signal.SIGCHLD,):
            signal.signal(sig, signal.SIG_DFL)
        signal.pthread_sigmask(signal.SIG_SETMASK, set())
        limits = apply_and_verify_hard_limits(locks)
        identity = observer.bsd(os.getpid())
        if not identity or identity["pid"] != identity["pgid"] or identity["pid"] != identity["sid"]:
            raise AcquisitionError("private supervisor topology mismatch")
        observed_parent = observer.bsd(parent_identity["pid"])
        if not observed_parent or not identity_matches(observed_parent, parent_identity):
            raise AcquisitionError("private supervisor parent identity mismatch")
        _send_socket_frame(control, {"kind": "supervisor-ready", "nonce": session_nonce,
                                     "identity": identity, "limits": limits,
                                     "parent": parent_identity})
        while True:
            request, received = _recv_socket_frame(control, time.monotonic() + 3600, expected_fds=5)
            if request.get("nonce") != session_nonce:
                raise AcquisitionError("private supervisor nonce mismatch")
            if request.get("op") == "stop":
                for fd in received:
                    os.close(fd)
                if active is not None:
                    raise AcquisitionError("stop received with active target")
                _send_socket_frame(control, {"kind": "supervisor-stopped", "nonce": session_nonce})
                return 0
            if request.get("op") != "run" or active is not None:
                raise AcquisitionError("invalid private supervisor request")
            pid = os.fork()
            if pid == 0:
                control.close()
                _private_target(locks, request, received)
                os._exit(76)
            for fd in received:
                os.close(fd)
            deadline = time.monotonic() + 3
            target_identity = None
            while time.monotonic() < deadline:
                target_identity = observer.bsd(pid)
                if target_identity and target_identity["pid"] == target_identity["pgid"] == target_identity["sid"]:
                    break
                time.sleep(0.005)
            if not target_identity:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                os.waitpid(pid, 0)
                raise AcquisitionError("private target identity unavailable")
            active = target_identity
            _send_socket_frame(control, {"kind": "target-forked", "nonce": session_nonce,
                                         "ordinal": request["ordinal"], "identity": target_identity})
            raw_status = None
            while raw_status is None:
                waited, status = os.waitpid(pid, os.WNOHANG)
                if waited == pid:
                    raw_status = status
                    break
                readable, _, _ = select.select([control], [], [], 0.05)
                if readable:
                    try:
                        command, extra = _recv_socket_frame(control, time.monotonic() + 1, expected_fds=0)
                    except AcquisitionError:
                        _terminate_external_group(observer, target_identity,
                                                  locks["resources"]["term_grace_seconds"])
                        os.waitpid(pid, 0)
                        return 77
                    if extra or command.get("nonce") != session_nonce or command.get("op") != "abort" or command.get("ordinal") != request["ordinal"]:
                        raise AcquisitionError("invalid target-abort request")
                    _terminate_external_group(observer, target_identity,
                                              locks["resources"]["term_grace_seconds"])
            wait_group_absent(observer, target_identity["pgid"], target_identity["sid"], 2,
                              time.monotonic() + locks["resources"]["term_grace_seconds"])
            _send_socket_frame(control, {"kind": "target-terminal", "nonce": session_nonce,
                                         "ordinal": request["ordinal"], "identity": target_identity,
                                         "raw_status": raw_status,
                                         "exit_code": os.waitstatus_to_exitcode(raw_status)})
            active = None
    except BaseException:
        if active is not None:
            try:
                _terminate_external_group(observer, active, locks["resources"]["term_grace_seconds"])
            except BaseException:
                pass
        return 78
    finally:
        control.close()


class SignalController:
    """Single-threaded latch; handlers only set state and wake the event loop."""
    def __init__(self):
        self.mutex = threading.Lock()
        self.abort_latch = False
        self.state = "precommit"
        self.post_completion_signals = []
        self.old_handlers = None
        self.wake_read = None
        self.wake_write = None

    def start(self):
        if self.wake_read is not None:
            raise AcquisitionError("signal controller already started")
        self.old_handlers = {sig: signal.getsignal(sig) for sig in SIGNALS}
        self.wake_read, self.wake_write = os.pipe()
        os.set_blocking(self.wake_read, False)
        os.set_blocking(self.wake_write, False)

        def latch(signum, _frame):
            if self.state == "precommit":
                self.abort_latch = True
            else:
                self.post_completion_signals.append(signum)
            try:
                os.write(self.wake_write, b"!")
            except (BlockingIOError, OSError):
                pass

        for sig in SIGNALS:
            signal.signal(sig, latch)

    def check_abort(self):
        if self.abort_latch:
            raise AcquisitionError("acquisition interrupted before publication")


class StructuralEnvelope:
    """Enforce registered-group transitions and retain observational samples."""
    def __init__(self, locks, observer, controls):
        self.locks = locks
        self.observer = observer
        self.controls = dict(controls)
        self.groups = {}
        self.samples = []
        self.last_sample = None

    def register(self, ordinal, identity):
        if ordinal in self.groups:
            raise AcquisitionError("duplicate external-group ordinal")
        if len(self.groups) >= self.locks["process_budget"]["registered_external_groups_max"]:
            raise AcquisitionError("registered external-group structural cap exceeded")
        self.groups[ordinal] = {"identity": dict(identity), "state": "unreleased"}
        return self.sample("register-before")

    def release(self, ordinal):
        entry = self.groups.get(ordinal)
        if not entry or entry["state"] != "unreleased":
            raise AcquisitionError("external-group release state mismatch")
        if sum(value["state"] == "released" for value in self.groups.values()) >= self.locks["process_budget"]["released_external_groups_max"]:
            raise AcquisitionError("released external-group structural cap exceeded")
        self.sample("release-before")
        entry["state"] = "released"
        self.sample("release-after")

    def terminal(self, ordinal):
        if ordinal not in self.groups:
            raise AcquisitionError("unknown terminal external group")
        self.sample("terminal-before", allow_absent=True)
        self.groups.pop(ordinal)
        return self.sample("terminal-after", allow_absent=True)

    def sample(self, reason, allow_absent=False):
        now = time.monotonic()
        if self.last_sample is not None:
            maximum = self.locks["memory_budget"]["sample_period_milliseconds"] / 1000.0
            if now - self.last_sample > maximum + 0.05:
                raise AcquisitionError("mandatory process/RSS sample gap")
        identities = []
        seen = set()
        for name, expected in sorted(self.controls.items()):
            actual = self.observer.bsd(expected["pid"])
            if not actual or not identity_matches(actual, expected):
                if allow_absent:
                    continue
                raise AcquisitionError("control identity unavailable: %s" % name)
            identities.append(dict(actual, role=name))
            seen.add(actual["pid"])
        for ordinal, entry in sorted(self.groups.items()):
            expected = entry["identity"]
            members = self.observer.group(expected["pgid"], expected["sid"])
            if not members and not allow_absent:
                raise AcquisitionError("registered external group disappeared before terminal")
            for item in members:
                if item["pid"] not in seen:
                    identities.append(dict(item, role="external-group-%s" % ordinal))
                    seen.add(item["pid"])
        total = 0
        per_process = []
        for item in identities:
            try:
                rss = self.observer.rss(item["pid"])
            except AcquisitionError as error:
                current = self.observer.bsd(item["pid"])
                raise AcquisitionError("mandatory RSS observation unavailable for %s status=%r: %s" %
                                       (item["role"], current, error))
            if rss < 0 or total > (1 << 63) - 1 - rss:
                raise AcquisitionError("RSS observation arithmetic failure")
            total += rss
            per_process.append({"pid": item["pid"], "rss": rss, "role": item["role"]})
        threshold = self.locks["memory_budget"]["aggregate_rss_observation_threshold_bytes"]
        decision = "observed-threshold-conformant" if total <= threshold else "observed-threshold-breach"
        frame = {"ordinal": len(self.samples) + 1, "monotonic_ns": time.monotonic_ns(),
                 "reason": reason, "observed_process_count": len(identities),
                 "aggregate_rss_bytes": total, "threshold_bytes": threshold,
                 "decision": decision, "per_process": per_process}
        self.samples.append(frame)
        self.last_sample = now
        if decision != "observed-threshold-conformant":
            raise AcquisitionError("observed aggregate RSS threshold exceeded")
        return frame


class StructuralTopology:
    """Pure structural state machine shared by controllers and offline tests."""
    def __init__(self, locks):
        self.locks = locks
        self.controls = {}
        self.external = {}

    def register_control(self, ordinal, role, identity):
        permitted = set(self.locks["process_budget"]["registered_control_role_kinds"])
        if role not in permitted or ordinal in self.controls or ordinal in self.external:
            raise AcquisitionError("control registration is outside the structural envelope")
        if len(self.controls) >= self.locks["process_budget"]["registered_control_concurrent_max"]:
            raise AcquisitionError("registered control concurrency exceeded")
        self.controls[ordinal] = {"role": role, "identity": dict(identity)}

    def register_external(self, ordinal, role, identity):
        if ordinal in self.controls or ordinal in self.external:
            raise AcquisitionError("external-group registration ordinal mismatch")
        if len(self.external) >= self.locks["process_budget"]["registered_external_groups_max"]:
            raise AcquisitionError("registered external-group concurrency exceeded")
        self.external[ordinal] = {"role": role, "identity": dict(identity),
                                  "state": "unreleased"}

    def release_external(self, ordinal):
        entry = self.external.get(ordinal)
        if not entry or entry["state"] != "unreleased":
            raise AcquisitionError("external-group release transition mismatch")
        released = sum(item["state"] == "released" for item in self.external.values())
        if released >= self.locks["process_budget"]["released_external_groups_max"]:
            raise AcquisitionError("released external-group concurrency exceeded")
        entry["state"] = "released"

    def terminal(self, ordinal):
        if ordinal in self.controls:
            return self.controls.pop(ordinal)
        if ordinal in self.external:
            return self.external.pop(ordinal)
        raise AcquisitionError("terminal topology ordinal is unknown")

    def snapshot(self):
        return {
            "controls": {str(key): value for key, value in sorted(self.controls.items())},
            "external": {str(key): value for key, value in sorted(self.external.items())},
            "registered_control_count": len(self.controls),
            "registered_external_group_count": len(self.external),
            "released_external_group_count": sum(
                item["state"] == "released" for item in self.external.values()),
        }


def _topology_request(channel, op, **values):
    request = dict(values, kind="topology", op=op, nonce=channel["nonce"])
    _send_socket_frame(channel["socket"], request)
    reply, extra = _recv_socket_frame(channel["socket"], time.monotonic() + 5, 0)
    if (extra or reply != {"kind": "topology-ack", "op": op,
                            "nonce": channel["nonce"],
                            "ordinal": values.get("ordinal")}):
        raise AcquisitionError("launcher topology acknowledgement mismatch: %s" % op)


class CommandRegistry:
    """Private in-memory fork supervisor; no argv/env can select an internal role."""
    def __init__(self, locks, signal_controller, mode="execution", topology=None,
                 resource_monitor=None):
        self.locks = locks
        self.signal_controller = signal_controller
        self.mode = mode
        self.observer = LibProc()
        self.entries = []
        self.active_entry = None
        self.ordinal = 0
        self.session_nonce = os.urandom(32).hex()
        self.topology = topology
        self.resource_monitor = resource_monitor
        parent, child = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        parent.set_inheritable(False)
        child.set_inheritable(False)
        parent_identity = self.observer.bsd(os.getpid())
        if not parent_identity:
            raise AcquisitionError("command parent identity unavailable")
        pid = os.fork()
        if pid == 0:
            parent.close()
            status = _private_supervisor_main(locks, child.detach(), parent_identity, self.session_nonce)
            os._exit(status)
        child.close()
        self.control = parent
        ready, extra = _recv_socket_frame(parent, time.monotonic() + 5, expected_fds=0)
        if extra or ready.get("kind") != "supervisor-ready" or ready.get("nonce") != self.session_nonce:
            raise AcquisitionError("private supervisor authentication failed")
        actual = self.observer.bsd(pid)
        if not actual or not identity_matches(actual, ready.get("identity", {})):
            raise AcquisitionError("private supervisor birth identity mismatch")
        self.supervisor = actual
        controls = {"acquisition-worker": parent_identity, "worker-supervisor": actual}
        self.envelope = StructuralEnvelope(locks, self.observer, controls)
        if self.resource_monitor is not None:
            _resource_monitor_request(self.resource_monitor, "add-control",
                                      role="worker-supervisor", identity=actual)
            _resource_monitor_request(self.resource_monitor, "start")
        if self.topology is not None:
            _topology_request(self.topology, "register-control", ordinal=4,
                              role="worker-supervisor", identity=actual)
        self.closed = False

    def _abort(self, ordinal):
        try:
            _send_socket_frame(self.control, {"op": "abort", "nonce": self.session_nonce,
                                              "ordinal": ordinal})
        except (AcquisitionError, OSError):
            pass

    def run(self, argv, cwd, env, log_stem, deadline_seconds, fault=None, sentinel=None):
        if fault is not None or sentinel is not None:
            raise AcquisitionError("fault injection is unavailable in execution registry")
        self.signal_controller.check_abort()
        if self.closed or self.active_entry is not None:
            raise AcquisitionError("registry permits one terminalized external group at a time")
        validate_internal_command(self.locks, argv, str(cwd), self.mode)
        validate_internal_environment(self.locks, argv, env, self.mode)
        self.ordinal += 1
        ordinal = self.ordinal
        nonce = os.urandom(32).hex()
        identity_r, identity_w = os.pipe()
        gate_r, gate_w = os.pipe()
        for fd in (identity_r, identity_w, gate_r, gate_w):
            os.set_inheritable(fd, False)
        logs = Path(self.locks["paths"]["root"]) / "logs"
        stdout_path = logs / (log_stem + ".stdout")
        stderr_path = logs / (log_stem + ".stderr")
        out_fd = os.open(str(stdout_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        err_fd = os.open(str(stderr_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        null_fd = os.open("/dev/null", os.O_RDONLY)
        for fd in (out_fd, err_fd, null_fd):
            os.set_inheritable(fd, False)
        request = {"op": "run", "nonce": self.session_nonce, "ordinal": ordinal,
                   "target_nonce": nonce, "argv": argv, "cwd": str(cwd), "env": env,
                   "mode": self.mode, "cpu_seconds": max(1, int(deadline_seconds)),
                   "file_bytes": self.locks["resources"]["stream_log_bytes"]}
        if self.resource_monitor is not None:
            _resource_monitor_request(self.resource_monitor, "open-registration-window",
                                      ordinal=1000 + ordinal,
                                      parent=self.supervisor)
        _send_socket_frame(self.control, request, [identity_w, gate_r, out_fd, err_fd, null_fd])
        for fd in (identity_w, gate_r, out_fd, err_fd, null_fd):
            os.close(fd)
        deadline = time.monotonic() + deadline_seconds
        direct = _read_line(identity_r, min(deadline, time.monotonic() + 5))
        os.close(identity_r)
        ack, extra = _recv_socket_frame(self.control, min(deadline, time.monotonic() + 5), 0)
        expected = ack.get("identity", {})
        if (extra or ack.get("kind") != "target-forked" or ack.get("ordinal") != ordinal or
                direct.get("nonce") != nonce or direct.get("ordinal") != ordinal or
                direct.get("limits") != {"rlimit_core": 0, "rlimit_nofile": 256} or
                not identity_matches(direct, expected)):
            os.close(gate_w)
            self._abort(ordinal)
            if self.resource_monitor is not None:
                try:
                    _resource_monitor_request(self.resource_monitor,
                                              "cancel-registration-window",
                                              ordinal=1000 + ordinal)
                except BaseException:
                    pass
            raise AcquisitionError("private target registration mismatch")
        entry = {"ordinal": ordinal, "nonce": nonce, "state": "registered-unreleased",
                 "identity": expected, "pgid": expected["pgid"], "sid": expected["sid"],
                 "wait_owner": "worker-supervisor", "waitpid_count": 0}
        self.active_entry = entry
        sample_start = len(self.envelope.samples)
        if self.resource_monitor is None:
            self.envelope.register(ordinal, expected)
        else:
            _resource_monitor_request(self.resource_monitor, "register-group",
                                      ordinal=1000 + ordinal, identity=expected)
        if self.topology is not None:
            _topology_request(self.topology, "register-external", ordinal=1000 + ordinal,
                              role="acquisition-target", identity=expected)
        entry["state"] = "released"
        if self.resource_monitor is None:
            self.envelope.release(ordinal)
        else:
            _resource_monitor_request(self.resource_monitor, "release-group",
                                      ordinal=1000 + ordinal)
        if self.topology is not None:
            _topology_request(self.topology, "release-external", ordinal=1000 + ordinal)
        os.write(gate_w, b"S")
        os.close(gate_w)
        next_sample = time.monotonic()
        terminal = None
        try:
            while terminal is None:
                self.signal_controller.check_abort()
                now = time.monotonic()
                if now >= deadline:
                    raise AcquisitionError("command deadline exceeded")
                if self.resource_monitor is None and now >= next_sample:
                    self.envelope.sample("active")
                    next_sample = now + self.locks["memory_budget"]["sample_period_milliseconds"] / 1000.0
                if _tree_size(Path(self.locks["paths"]["root"])) > self.locks["resources"]["root_bytes"]:
                    raise AcquisitionError("owned root byte cap exceeded")
                if sum(path.stat().st_size for path in logs.iterdir() if path.is_file()) > self.locks["resources"]["aggregate_log_bytes"]:
                    raise AcquisitionError("aggregate command log cap exceeded")
                readable, _, _ = select.select([self.control, self.signal_controller.wake_read], [], [], 0.05)
                if self.signal_controller.wake_read in readable:
                    try:
                        os.read(self.signal_controller.wake_read, 4096)
                    except BlockingIOError:
                        pass
                if self.control in readable:
                    terminal, extra = _recv_socket_frame(self.control, min(deadline, time.monotonic() + 1), 0)
                    if extra:
                        raise AcquisitionError("terminal frame carried descriptors")
        except Exception:
            self._abort(ordinal)
            try:
                terminal, _ = _recv_socket_frame(self.control, time.monotonic() + self.locks["resources"]["term_grace_seconds"] + 2, 0)
            except Exception:
                _terminate_external_group(self.observer, expected,
                                          self.locks["resources"]["term_grace_seconds"])
            raise
        finally:
            wait_group_absent(self.observer, expected["pgid"], expected["sid"], 2,
                              time.monotonic() + self.locks["resources"]["term_grace_seconds"] + 2)
            if self.resource_monitor is None:
                self.envelope.terminal(ordinal)
                monitor_samples = self.envelope.samples[sample_start:]
            else:
                monitor_reply = _resource_monitor_request(
                    self.resource_monitor, "terminal-group", ordinal=1000 + ordinal)
                monitor_samples = monitor_reply["group_samples"]
            if self.topology is not None:
                _topology_request(self.topology, "terminal", ordinal=1000 + ordinal)
            self.active_entry = None
        if terminal.get("kind") != "target-terminal" or terminal.get("ordinal") != ordinal or not identity_matches(terminal.get("identity", {}), expected):
            raise AcquisitionError("private target terminal frame mismatch")
        entry["state"] = "verified-group-absent-and-supervisor-reaped"
        entry["raw_status"] = terminal["raw_status"]
        entry["exit_code"] = terminal["exit_code"]
        entry["waitpid_count"] = 1
        entry["samples"] = monitor_samples
        self.entries.append(entry)
        if terminal["exit_code"] != 0:
            raise AcquisitionError("command failed: %r status=%s" % (argv, terminal["exit_code"]))
        if stdout_path.stat().st_size > self.locks["resources"]["stream_log_bytes"] or stderr_path.stat().st_size > self.locks["resources"]["stream_log_bytes"]:
            raise AcquisitionError("command log cap exceeded")
        return {"argv": argv, "result": {"nonce": nonce, "supervisor": self.supervisor,
                                           "target": expected, "status": terminal["exit_code"],
                                           "raw_status": terminal["raw_status"]},
                "stdout": str(stdout_path), "stderr": str(stderr_path),
                "resource_claim": "observed-threshold-conformant"}

    def close(self):
        if self.closed:
            return
        if self.active_entry is not None:
            raise AcquisitionError("cannot close supervisor with active group")
        placeholders = [os.open("/dev/null", os.O_RDONLY) for _ in range(5)]
        try:
            _send_socket_frame(self.control, {"op": "stop", "nonce": self.session_nonce},
                               placeholders)
        finally:
            for fd in placeholders:
                os.close(fd)
        reply, extra = _recv_socket_frame(self.control, time.monotonic() + 5, 0)
        if extra or reply != {"kind": "supervisor-stopped", "nonce": self.session_nonce}:
            raise AcquisitionError("private supervisor terminal acknowledgement mismatch")
        self.control.close()
        waited, raw_status = os.waitpid(self.supervisor["pid"], 0)
        if waited != self.supervisor["pid"] or os.waitstatus_to_exitcode(raw_status) != 0:
            raise AcquisitionError("private supervisor exit mismatch")
        wait_group_absent(self.observer, self.supervisor["pgid"], self.supervisor["sid"], 2,
                          time.monotonic() + self.locks["resources"]["term_grace_seconds"] + 2)
        if self.resource_monitor is not None:
            _resource_monitor_request(self.resource_monitor, "remove-control",
                                      role="worker-supervisor", identity=self.supervisor,
                                      allow_absent=True)
        if self.topology is not None:
            _topology_request(self.topology, "terminal", ordinal=4)
        self.closed = True

    def terminal(self):
        return self.closed and self.active_entry is None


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
        headers = {"Accept": "application/json", "User-Agent": "veronica-tf00-acquisition-v3"}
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
            before_read = time.monotonic()
            if before_read >= deadline:
                response.close()
                raise AcquisitionError("HTTP deadline exceeded")
            if before_read - last_progress >= 30:
                response.close()
                raise AcquisitionError("HTTP no-progress timeout")
            block = response.read(min(1024 * 1024, byte_cap + 1 - len(result)))
            after_read = time.monotonic()
            if after_read >= deadline:
                response.close()
                raise AcquisitionError("HTTP deadline exceeded")
            if after_read - last_progress >= 30:
                response.close()
                raise AcquisitionError("HTTP no-progress timeout")
            if not block:
                break
            result.extend(block)
            last_progress = after_read
            if len(result) > byte_cap:
                response.close()
                raise AcquisitionError("HTTP body cap exceeded")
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


def normalize_distribution_name(value):
    if not isinstance(value, str) or not value.strip():
        raise AcquisitionError("invalid distribution name")
    return re.sub(r"[-_.]+", "-", value.strip()).lower()


def canonical_requirement(value):
    """Closed PEP 508 canonicalizer that preserves extras, marker and URL data."""
    if not isinstance(value, str) or "\x00" in value or "\n" in value or "\r" in value:
        raise AcquisitionError("invalid Requires-Dist value")
    unfolded = " ".join(value.strip().split())
    requirement, separator, marker = unfolded.partition(";")
    match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)(\[[A-Za-z0-9._,-]+\])?\s*(.*)", requirement)
    if not match:
        raise AcquisitionError("unparseable Requires-Dist value: %s" % value)
    name = normalize_distribution_name(match.group(1))
    extras = ""
    if match.group(2):
        values = [normalize_distribution_name(item) for item in match.group(2)[1:-1].split(",")]
        if len(values) != len(set(values)):
            raise AcquisitionError("duplicate requirement extra")
        extras = "[" + ",".join(sorted(values)) + "]"
    specifier = match.group(3).strip()
    if "@" in specifier:
        raise AcquisitionError("direct-reference requirement forbidden")
    if specifier.startswith("(") and specifier.endswith(")"):
        specifier = specifier[1:-1].strip()
    specifier = re.sub(r"\s+", "", specifier)
    if specifier and not re.fullmatch(r"(?:===|==|!=|~=|<=|>=|<|>)[^,;]+(?:,(?:===|==|!=|~=|<=|>=|<|>)[^,;]+)*", specifier):
        raise AcquisitionError("unsupported requirement specifier: %s" % value)
    canonical_marker = ""
    if separator:
        canonical_marker = " ".join(marker.strip().split())
        if not canonical_marker:
            raise AcquisitionError("empty requirement marker")
    return name + extras + specifier + (("; " + canonical_marker) if canonical_marker else "")


def metadata_projection(metadata_bytes):
    if not isinstance(metadata_bytes, bytes) or len(metadata_bytes) > 1024 * 1024:
        raise AcquisitionError("METADATA byte cap exceeded")
    message = email.parser.BytesParser().parsebytes(metadata_bytes)
    names = message.get_all("Name") or []
    versions = message.get_all("Version") or []
    requires_python = message.get_all("Requires-Python") or []
    if len(names) != 1 or len(versions) != 1 or len(requires_python) > 1:
        raise AcquisitionError("METADATA singleton field mismatch")
    requirements = [canonical_requirement(item) for item in (message.get_all("Requires-Dist") or [])]
    return {
        "name": normalize_distribution_name(names[0]),
        "version": versions[0].strip(),
        "requires_python": requires_python[0].strip() if requires_python else None,
        "requires_dist": sorted(requirements),
        "metadata_bytes": len(metadata_bytes),
        "metadata_sha256": sha256_bytes(metadata_bytes),
    }


def wheel_metadata_projection(path):
    with zipfile.ZipFile(path) as wheel:
        candidates = []
        for info in wheel.infolist():
            safe_member_path(info.filename)
            if info.flag_bits & 0x1:
                raise AcquisitionError("encrypted wheel member forbidden")
            if info.filename.endswith(".dist-info/METADATA"):
                mode = (info.external_attr >> 16) & 0o170000
                if info.is_dir() or mode not in (0, stat.S_IFREG):
                    raise AcquisitionError("wheel METADATA is not regular")
                if info.file_size > 1024 * 1024 or info.compress_size > 1024 * 1024:
                    raise AcquisitionError("wheel METADATA compressed or logical cap exceeded")
                if info.file_size > max(4096, info.compress_size * 100):
                    raise AcquisitionError("wheel METADATA compression ratio exceeded")
                candidates.append(info)
        if len(candidates) != 1:
            raise AcquisitionError("wheel must contain one exact METADATA member")
        data = wheel.read(candidates[0])
        if len(data) != candidates[0].file_size:
            raise AcquisitionError("wheel METADATA length mismatch")
    result = metadata_projection(data)
    result.update({"member": candidates[0].filename, "wheel": Path(path).name})
    return result, data


def raw_pypi_projection(info):
    name = normalize_distribution_name(info.get("name", ""))
    version = str(info.get("version", "")).strip()
    requires_python = info.get("requires_python")
    if requires_python is not None:
        requires_python = str(requires_python).strip()
    requirements = [canonical_requirement(item) for item in (info.get("requires_dist") or [])]
    return {"name": name, "version": version, "requires_python": requires_python,
            "requires_dist": sorted(requirements)}


def _version_tuple(value):
    match = re.fullmatch(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?", value)
    if not match:
        raise AcquisitionError("unsupported locked version: %s" % value)
    return tuple(int(item or 0) for item in match.groups())


def _specifier_accepts(specifier, version):
    current = _version_tuple(version)
    for clause in filter(None, specifier.split(",")):
        match = re.fullmatch(r"(===|==|!=|~=|<=|>=|<|>)([0-9]+(?:\.[0-9]+){0,3})", clause)
        if not match:
            raise AcquisitionError("unsupported active version clause: %s" % clause)
        op, target_text = match.groups()
        target = _version_tuple(target_text)
        ok = {"==": current == target, "===": current == target, "!=": current != target,
              "<=": current <= target, ">=": current >= target, "<": current < target,
              ">": current > target}.get(op)
        if op == "~=":
            parts = target_text.split(".")
            upper = (target[0] + 1, 0, 0, 0) if len(parts) == 1 else (target[0], target[1] + 1, 0, 0)
            ok = current >= target and current < upper
        if not ok:
            return False
    return True


def _active_no_extra(requirement):
    base, marker_sep, marker = requirement.partition("; ")
    if "[" in base:
        return False
    if not marker_sep:
        return True
    compact = marker.replace(" ", "").replace("'", '"')
    if compact == 'python_full_version<"3.11"':
        return False
    if "extra" in compact:
        return False
    raise AcquisitionError("unsupported requirement marker: %s" % marker)


def validate_wheel_metadata_closure(locks, root, responses):
    artifacts = root / "artifacts"
    pypi_ids = {"temporalio": "pypi-temporalio", "nexus-rpc": "pypi-nexus-rpc",
                 "protobuf": "pypi-protobuf", "types-protobuf": "pypi-types-protobuf",
                 "typing-extensions": "pypi-typing-extensions"}
    artifact_by_distribution = {}
    for item in locks["artifacts"]:
        if item["role"] in ("temporal-sdk", "sdk-dependency"):
            prefix = item["name"].split("-", 1)[0]
            artifact_by_distribution[normalize_distribution_name(prefix)] = item
    locked_versions = {normalize_distribution_name(item["name"]): item["version"]
                       for item in locks["packages"]}
    projections = []
    metadata_bytes = {}
    for name, request_id in pypi_ids.items():
        normalized = normalize_distribution_name(name)
        artifact = artifact_by_distribution[normalized]
        projection, raw_bytes = wheel_metadata_projection(artifacts / artifact["name"])
        if projection["name"] != normalized or projection["version"] != locked_versions[normalized]:
            raise AcquisitionError("wheel identity mismatch: %s" % normalized)
        raw = strict_json_bytes(responses[request_id]["body"]).get("info", {})
        if raw_pypi_projection(raw) != {key: projection[key] for key in
                                       ["name", "version", "requires_python", "requires_dist"]}:
            raise AcquisitionError("raw PyPI/wheel metadata mismatch: %s" % normalized)
        projections.append(projection)
        metadata_bytes[normalized] = raw_bytes
    active = []
    for projection in projections:
        for requirement in projection["requires_dist"]:
            if not _active_no_extra(requirement):
                continue
            base = requirement.split("; ", 1)[0]
            dep_name = base.split("[", 1)[0]
            match = re.match(r"[a-z0-9-]+", dep_name)
            dep_name = match.group(0)
            specifier = base[len(dep_name):]
            if dep_name not in locked_versions or not _specifier_accepts(specifier, locked_versions[dep_name]):
                raise AcquisitionError("active dependency does not resolve to one locked wheel: %s" % requirement)
            active.append({"source": projection["name"], "requirement": requirement,
                           "resolved_name": dep_name, "resolved_version": locked_versions[dep_name]})
    expected = sorted([
        ("nexus-rpc", "typing-extensions"),
        ("temporalio", "nexus-rpc"), ("temporalio", "protobuf"),
        ("temporalio", "types-protobuf"), ("temporalio", "typing-extensions")])
    if sorted((item["source"], item["resolved_name"]) for item in active) != expected:
        raise AcquisitionError("active dependency graph mismatch")
    aggregate = sha256_bytes(canonical_json_bytes(projections))
    return {"projections": projections, "aggregate_sha256": aggregate,
            "active_resolution": active}, metadata_bytes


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
        metadata_names = [name for name in names if name.endswith(".dist-info/METADATA")]
        if len(metadata_names) != 1:
            raise AcquisitionError("bundled pip METADATA cardinality mismatch")
        metadata_bytes = wheel.read(metadata_names[0])
        projection = metadata_projection(metadata_bytes)
        if (projection["name"] != "pip" or projection["version"] != pip_lock["version"] or
                projection["requires_python"] != pip_lock["requires_python"] or
                projection["requires_dist"] != []):
            raise AcquisitionError("bundled pip metadata mismatch")
        raw_projection = raw_pypi_projection(strict_json_bytes(pypi_body).get("info", {}))
        if raw_projection != {key: projection[key] for key in
                              ["name", "version", "requires_python", "requires_dist"]}:
            raise AcquisitionError("bundled pip raw/wheel metadata mismatch")
        license_inventory = [{"path": name, "bytes": len(wheel.read(name)),
                              "sha256": sha256_bytes(wheel.read(name))} for name in sorted(license_names)]
        vendor_bytes = wheel.read(pip_lock["vendor_manifest"])
    return {"path": str(path), "sha256": sha256_file(path), "metadata": projection,
            "licenses": license_inventory,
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


def parse_macho_slices(path):
    data = Path(path).read_bytes()
    if len(data) < 12:
        raise AcquisitionError("truncated Mach-O header")
    magic = data[:4]
    thin = {
        b"\xfe\xed\xfa\xce": (">", 32), b"\xce\xfa\xed\xfe": ("<", 32),
        b"\xfe\xed\xfa\xcf": (">", 64), b"\xcf\xfa\xed\fe": ("<", 64),
    }
    fat = {
        b"\xca\xfe\xba\xbe": (">", 32), b"\xbe\xba\xfe\xca": ("<", 32),
        b"\xca\xfe\xba\xbf": (">", 64), b"\xbf\xba\xfe\xca": ("<", 64),
    }
    allowed = {0x0100000C: ("arm64", 0), 0x01000007: ("x86_64", 3)}

    def identity(cputype, cpusubtype):
        if cputype not in allowed:
            raise AcquisitionError("Mach-O CPU type outside allowlist")
        architecture, expected_subtype = allowed[cputype]
        subtype = cpusubtype & 0x00FFFFFF
        if subtype != expected_subtype:
            raise AcquisitionError("Mach-O CPU subtype outside allowlist")
        return architecture, subtype, cpusubtype & 0xFF000000

    if magic in thin:
        endian, width = thin[magic]
        cputype, cpusubtype = struct.unpack_from(endian + "II", data, 4)
        architecture, subtype, capabilities = identity(cputype, cpusubtype)
        return [{"architecture": architecture, "cpu_type": cputype, "cpu_subtype": subtype,
                 "capabilities": capabilities, "offset": 0, "size": len(data),
                 "alignment": 0, "header_bits": width}]
    if magic not in fat:
        raise AcquisitionError("unknown Mach-O magic")
    endian, width = fat[magic]
    nfat = struct.unpack_from(endian + "I", data, 4)[0]
    if nfat == 0 or nfat > 64:
        raise AcquisitionError("invalid universal Mach-O slice count")
    entry_width = 20 if width == 32 else 32
    table_end = 8 + nfat * entry_width
    if table_end > len(data):
        raise AcquisitionError("truncated universal Mach-O table")
    slices = []
    spans = []
    for index in range(nfat):
        offset = 8 + index * entry_width
        if width == 32:
            cputype, cpusubtype, slice_offset, size, alignment = struct.unpack_from(
                endian + "IIIII", data, offset)
        else:
            cputype, cpusubtype, slice_offset, size, alignment, reserved = struct.unpack_from(
                endian + "IIQQII", data, offset)
            if reserved != 0:
                raise AcquisitionError("nonzero FAT64 reserved field")
        architecture, subtype, capabilities = identity(cputype, cpusubtype)
        if size == 0 or slice_offset < table_end or slice_offset > len(data) or size > len(data) - slice_offset:
            raise AcquisitionError("universal Mach-O slice outside file")
        if alignment > 63 or slice_offset % (1 << alignment):
            raise AcquisitionError("universal Mach-O slice alignment mismatch")
        spans.append((slice_offset, slice_offset + size))
        embedded = data[slice_offset:slice_offset + 12]
        if embedded[:4] not in thin:
            raise AcquisitionError("universal Mach-O slice lacks thin header")
        embedded_endian, embedded_width = thin[embedded[:4]]
        embedded_cpu, embedded_subtype = struct.unpack_from(embedded_endian + "II", embedded, 4)
        embedded_arch, embedded_base, embedded_caps = identity(embedded_cpu, embedded_subtype)
        if (embedded_arch, embedded_base, embedded_caps) != (architecture, subtype, capabilities):
            raise AcquisitionError("universal/thin Mach-O identity mismatch")
        slices.append({"architecture": architecture, "cpu_type": cputype,
                       "cpu_subtype": subtype, "capabilities": capabilities,
                       "offset": slice_offset, "size": size, "alignment": alignment,
                       "header_bits": embedded_width})
    for left, right in zip(sorted(spans), sorted(spans)[1:]):
        if left[1] > right[0]:
            raise AcquisitionError("overlapping universal Mach-O slices")
    if len({item["architecture"] for item in slices}) != len(slices):
        raise AcquisitionError("duplicate universal Mach-O architecture")
    return sorted(slices, key=lambda item: item["architecture"])


def _macho_loaders_and_rpaths(output_l, output_commands):
    loaders = [line.strip().split(" (", 1)[0]
               for line in output_l.splitlines()[1:] if line.strip()]
    rpaths = []
    lines = output_commands.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == "cmd LC_RPATH":
            for later in lines[index + 1:index + 5]:
                stripped = later.strip()
                if stripped.startswith("path "):
                    rpaths.append(stripped[5:].split(" (offset ", 1)[0])
                    break
    return loaders, sorted(rpaths)


def _verify_macho_paths(locks, root, path, loaders, rpaths):
    for rpath in rpaths:
        if rpath.startswith("@loader_path/"):
            resolved = (path.parent / rpath[len("@loader_path/"):]).resolve()
        elif rpath.startswith("@executable_path/"):
            resolved = (root / rpath[len("@executable_path/"):]).resolve()
        else:
            resolved = Path(rpath).resolve()
        if not any(str(resolved).startswith(prefix) for prefix in locks["macho"]["allowed_prefixes"]):
            raise AcquisitionError("Mach-O rpath outside allowlist: %s" % rpath)
    for loader in loaders:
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
            candidates.extend([root / "python-3.14.7/bin" / suffix,
                               root / "temporal-cli-1.9.1" / suffix])
        else:
            candidates.append(Path(loader))
        resolved = [candidate.resolve() for candidate in candidates if candidate.exists()]
        if not resolved or not any(any(str(candidate).startswith(prefix)
                                      for prefix in locks["macho"]["allowed_prefixes"])
                                  for candidate in resolved):
            raise AcquisitionError("Mach-O loader cannot be resolved inside allowlist: %s" % loader)


def scan_macho(locks, root, registry, env, stage_deadline):
    results = []
    ordinal = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or not macho_magic(path, locks):
            continue
        ordinal += 1
        parsed = parse_macho_slices(path)
        item = {"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path),
                "slices": []}
        for slice_info in parsed:
            architecture = slice_info["architecture"]
            outputs = {}
            for mode in ["-L", "-D", "-l"]:
                result = registry.run([locks["host"]["otool"], "-arch", architecture, mode, str(path)],
                                      root, env, "otool-%04d-%s-%s" %
                                      (ordinal, architecture, mode[1:]),
                                      min(60, max(1, stage_deadline - time.monotonic())))
                outputs[mode] = Path(result["stdout"]).read_text(encoding="utf-8")
            loaders, rpaths = _macho_loaders_and_rpaths(outputs["-L"], outputs["-l"])
            _verify_macho_paths(locks, root, path, loaders, rpaths)
            item["slices"].append(dict(slice_info, outputs=outputs,
                                       loaders=loaders, rpaths=rpaths))
        results.append(item)
    return results


def installed_distribution_inventory(root):
    sdk_site = root / "sdk-site"
    results = []
    for dist_info in sorted(sdk_site.glob("*.dist-info"), key=lambda path: path.name.lower()):
        metadata_path = dist_info / "METADATA"
        if not metadata_path.is_file() or metadata_path.is_symlink():
            raise AcquisitionError("installed distribution metadata missing")
        metadata_bytes = metadata_path.read_bytes()
        message = email.parser.BytesParser().parsebytes(metadata_bytes)
        projection = metadata_projection(metadata_bytes)
        licenses = []
        for path in sorted(dist_info.rglob("*")):
            if path.is_file() and not path.is_symlink() and ("license" in path.name.lower() or "licenses" in path.parts):
                licenses.append({"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
                                 "sha256": sha256_file(path)})
        results.append({
            "dist_info": dist_info.relative_to(root).as_posix(),
            "name": projection["name"], "version": projection["version"],
            "license": message.get("License"), "license_expression": message.get("License-Expression"),
            "requires_python": projection["requires_python"],
            "requires_dist": projection["requires_dist"],
            "metadata_bytes": projection["metadata_bytes"],
            "metadata_sha256": projection["metadata_sha256"], "licenses": licenses,
        })
    return results


def build_and_install(locks, root, registry, metadata, wheel_metadata, work_cutoff):
    artifacts = root / "artifacts"
    source = root / "source"
    cli_dir = root / "temporal-cli-1.9.1"
    python_inventory, python_inventory_digest = inspect_tar(artifacts / "Python-3.14.7.tar.xz", "python", locks)
    cli_inventory, cli_inventory_digest = inspect_tar(artifacts / "temporal_cli_1.9.1_darwin_arm64.tar.gz", "cli", locks)
    extract_tar(artifacts / "Python-3.14.7.tar.xz", source, "python", locks)
    extract_tar(artifacts / "temporal_cli_1.9.1_darwin_arm64.tar.gz", cli_dir, "cli", locks)
    pip_info = validate_embedded_pip(locks, source, metadata["pypi-pip"]["body"])
    env = clean_environment(locks, root)
    stage_deadline = min(time.monotonic() + locks["resources"]["build_install_seconds"],
                         work_cutoff)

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
    observed_packages = {normalize_distribution_name(item["name"]): item["version"] for item in distributions}
    expected_packages = {normalize_distribution_name(item["name"]): item["version"] for item in locks["packages"]}
    if observed_packages != expected_packages:
        raise AcquisitionError("installed distribution set mismatch")
    package_locks = {normalize_distribution_name(item["name"]): item for item in locks["packages"]}
    wheel_by_name = {item["name"]: item for item in wheel_metadata["projections"]}
    for distribution in distributions:
        normalized = normalize_distribution_name(distribution["name"])
        expected = package_locks[normalized]
        licenses = {value for value in [distribution["license_expression"], distribution["license"]] if value}
        allowed_licenses = {expected["license"]}
        if normalized == "protobuf":
            allowed_licenses.add(expected["accepted_metadata_license"])
        if not licenses.intersection(allowed_licenses) or not distribution["licenses"]:
            raise AcquisitionError("installed license evidence mismatch: %s" % normalized)
        wheel_projection = wheel_by_name.get(normalized)
        if not wheel_projection or any(distribution[key] != wheel_projection[key] for key in
                                       ["name", "version", "requires_python", "requires_dist",
                                        "metadata_bytes", "metadata_sha256"]):
            raise AcquisitionError("installed/wheel METADATA byte projection mismatch: %s" % normalized)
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
        "wheel_metadata": wheel_metadata,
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
        if record.get("claim_state") == "producer-unverified" and not registry.terminal():
            raise AcquisitionError("producer claim requires terminal process registry")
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


_EXECUTION_CAPABILITY = object()


def execute_acquisition(capability, action_start, cutoffs, topology=None,
                        resource_monitor=None):
    if capability is not _EXECUTION_CAPABILITY:
        raise AcquisitionError("worker entry requires inherited in-memory capability")
    locks = load_locks()
    validate_authority_inputs(locks)
    gate = validate_execution_gate(locks)
    root = Path(locks["paths"]["root"])
    controller = SignalController()
    acquisition_id = hashlib.sha256(os.urandom(32)).hexdigest()
    claimed_root = None
    marker = None
    registry = None
    started = action_start
    if cutoffs != {"work": action_start + locks["resources"]["work_cutoff_seconds"],
                   "verification": action_start + locks["resources"]["verification_cutoff_seconds"],
                   "launcher": action_start + locks["resources"]["launcher_cutoff_seconds"],
                   "total": action_start + locks["resources"]["total_deadline_seconds"]}:
        raise AcquisitionError("immutable action cutoff mismatch")
    stage = "local-preflight"
    try:
        set_and_verify_sigchld_default()
        apply_and_verify_hard_limits(locks)
        registry = CommandRegistry(locks, controller, topology=topology,
                                   resource_monitor=resource_monitor)
        controller.start()
        validate_host(locks)
        if root.exists() or root.is_symlink() or RECORD_PATH.exists() or RECORD_PATH.is_symlink():
            raise AcquisitionError("root or record is not absent")
        controller.check_abort()
        claimed_root, marker = claim_root(locks, acquisition_id, gate["tuple"])
        initialize_root_layout(locks, claimed_root)
        stage = "metadata"
        metadata = capture_metadata(locks, claimed_root, controller,
                                    min(cutoffs["work"], time.monotonic() +
                                        locks["resources"]["preflight_metadata_seconds"]))
        validate_metadata(locks, metadata)
        stage = "transfer"
        downloads = download_artifacts(locks, claimed_root, controller,
                                       min(cutoffs["work"], time.monotonic() +
                                           locks["resources"]["transfer_seconds"]))
        wheel_metadata, _wheel_metadata_bytes = validate_wheel_metadata_closure(
            locks, claimed_root, metadata)
        stage = "build-install"
        build = build_and_install(locks, claimed_root, registry, metadata, wheel_metadata,
                                  cutoffs["work"])
        if time.monotonic() >= cutoffs["work"]:
            raise AcquisitionError("worker work cutoff exceeded")
        controller.check_abort()
        registry.close()
        if not registry.terminal():
            raise AcquisitionError("process registry is not terminal")
        verify_runtime_absence(claimed_root)
        entries = tree_inventory(claimed_root)
        if any(item["path"].endswith(".partial") for item in entries):
            raise AcquisitionError("partial artifact remains")
        record = {
            "schema": "veronica-tf00-t2-t3-toolchain-acquisition-record-v3",
            "acquisition_id": acquisition_id,
            "candidate_subject": gate["subject"],
            "state": "executed-unverified",
            "claim_state": "producer-unverified",
            "independent_verifier_state": "pending",
            "terminal_cleanup_state": "pending",
            "accepted": False,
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
                "schema": "veronica-tf00-t2-t3-toolchain-acquisition-record-v3",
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
                if not registry.closed:
                    registry.close()
                remove_owned_root(locks, claimed_root, marker, registry)
            except Exception as cleanup_exception:
                cleanup_error = str(cleanup_exception)
            failure = {
                "schema": "veronica-tf00-t2-t3-toolchain-acquisition-record-v3",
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


def _publish_exact_payload(path, payload, cap):
    if len(payload) > cap:
        raise AcquisitionError("publication payload cap exceeded: %s" % path.name)
    temp = path.with_name(".%s.tmp.%s" % (path.name, os.getpid()))
    fd = os.open(str(temp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        _write_all(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)
    try:
        os.link(temp, path)
        temp.unlink()
        fsync_dir(path.parent)
    except BaseException:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass
        raise


def _identity_after_setsid(locks, role, nonce, identity_fd, gate_fd):
    os.setsid()
    for sig in SIGNALS + (signal.SIGCHLD,):
        signal.signal(sig, signal.SIG_DFL)
    signal.pthread_sigmask(signal.SIG_SETMASK, set())
    limits = apply_and_verify_hard_limits(locks)
    identity = LibProc().bsd(os.getpid())
    if not identity or identity["pid"] != identity["pgid"] or identity["pid"] != identity["sid"]:
        raise AcquisitionError("%s topology mismatch" % role)
    frame = dict(identity, role=role, nonce=nonce, limits=limits)
    _write_all(identity_fd, canonical_json_bytes(frame))
    os.close(identity_fd)
    if os.read(gate_fd, 1) != b"S":
        os._exit(75)
    os.close(gate_fd)
    return identity


def _fork_registered_role(locks, role, nonce):
    identity_r, identity_w = os.pipe()
    gate_r, gate_w = os.pipe()
    for fd in (identity_r, identity_w, gate_r, gate_w):
        os.set_inheritable(fd, False)
    pid = os.fork()
    if pid == 0:
        os.close(identity_r)
        os.close(gate_w)
        try:
            identity = _identity_after_setsid(locks, role, nonce, identity_w, gate_r)
            return {"child": True, "identity": identity}
        except BaseException:
            os._exit(76)
    os.close(identity_w)
    os.close(gate_r)
    direct = _read_line(identity_r, time.monotonic() + 5)
    os.close(identity_r)
    observed = LibProc().bsd(pid)
    if (not observed or direct.get("role") != role or direct.get("nonce") != nonce or
            direct.get("limits") != {"rlimit_core": 0, "rlimit_nofile": 256} or
            not identity_matches(direct, observed)):
        os.close(gate_w)
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)
        raise AcquisitionError("%s registration mismatch" % role)
    return {"child": False, "pid": pid, "identity": observed, "gate": gate_w}


def _release_registered_role(entry):
    if entry.get("child") or entry.get("released"):
        raise AcquisitionError("registered role release mismatch")
    os.write(entry["gate"], b"S")
    os.close(entry["gate"])
    entry["gate"] = None
    entry["released"] = True


def _kill_registered_role(entry, grace):
    if entry.get("child"):
        return
    if entry.get("gate") is not None:
        os.close(entry["gate"])
        entry["gate"] = None
    identity = entry["identity"]
    _terminate_external_group(LibProc(), identity, grace)


def _wait_registered_role(entry, deadline):
    while time.monotonic() < deadline:
        waited, raw_status = os.waitpid(entry["pid"], os.WNOHANG)
        if waited == entry["pid"]:
            wait_group_absent(LibProc(), entry["identity"]["pgid"], entry["identity"]["sid"], 2,
                              min(deadline, time.monotonic() + 2))
            return raw_status
        time.sleep(0.02)
    _kill_registered_role(entry, 1)
    waited, raw_status = os.waitpid(entry["pid"], 0)
    if waited != entry["pid"]:
        raise AcquisitionError("registered role waitpid mismatch")
    raise AcquisitionError("registered role deadline exceeded: %s" % entry["identity"]["pid"])


def _resource_observation(observer, locks, controls, groups, pending, reason, root_scan):
    identities = []
    seen = set()
    for role, expected in sorted(controls.items()):
        actual = observer.bsd(expected["pid"])
        if not actual or not identity_matches(actual, expected):
            raise AcquisitionError("resource monitor lost control identity: %s" % role)
        identities.append(dict(actual, role=role))
        seen.add(actual["pid"])
    for ordinal, entry in sorted(groups.items()):
        expected = entry["identity"]
        members = observer.group(expected["pgid"], expected["sid"])
        if not members and not entry.get("allow_absent"):
            raise AcquisitionError("resource monitor lost external group: %s" % ordinal)
        for actual in members:
            if actual["pid"] not in seen:
                identities.append(dict(actual, role="external-group-%s" % ordinal))
                seen.add(actual["pid"])
    # An observed descendant of the controller must belong to a registered control
    # identity or a registered external group. Polling is observational and never
    # converted into a negative proof about processes between samples.
    root_pid = controls["root-controller"]["pid"]
    all_infos = []
    for pid in observer.all_pids():
        info = observer.bsd(pid)
        if info:
            all_infos.append(info)
    descendants = {root_pid}
    changed = True
    while changed:
        changed = False
        for info in all_infos:
            if info["ppid"] in descendants and info["pid"] not in descendants:
                descendants.add(info["pid"])
                changed = True
    unknown = sorted(descendants.difference(seen).difference({root_pid}))
    by_pid = {item["pid"]: item for item in all_infos}
    accepted_pending = []
    for pid in list(unknown):
        info = by_pid[pid]
        matches = [ordinal for ordinal, item in pending.items()
                   if info["ppid"] == item["parent"]["pid"] and
                   info["pid"] == info["pgid"] == info["sid"] and
                   time.monotonic() <= item["deadline"]]
        if len(matches) == 1:
            accepted_pending.append((matches[0], info))
            unknown.remove(pid)
    if unknown:
        raise AcquisitionError("observed unregistered owned identity: %r" % unknown)
    for ordinal, info in accepted_pending:
        identities.append(dict(info, role="provisional-gated-external-%s" % ordinal))
        seen.add(info["pid"])
    total = 0
    per_process = []
    for item in identities:
        rss = observer.rss(item["pid"])
        if rss < 0 or total > (1 << 63) - 1 - rss:
            raise AcquisitionError("resource monitor RSS arithmetic failure")
        total += rss
        per_process.append({"pid": item["pid"], "rss": rss, "role": item["role"],
                            "pgid": item["pgid"], "sid": item["sid"]})
    threshold = locks["memory_budget"]["aggregate_rss_observation_threshold_bytes"]
    decision = ("observed-threshold-conformant" if total <= threshold
                else "observed-threshold-breach")
    frame = {"monotonic_ns": time.monotonic_ns(), "reason": reason,
             "observed_process_count": len(identities),
             "observed_high_water_count": len(identities),
             "aggregate_rss_bytes": total, "threshold_bytes": threshold,
             "decision": decision, "per_process": per_process,
             "root_bytes": (_tree_size(Path(locks["paths"]["root"]))
                            if root_scan and Path(locks["paths"]["root"]).is_dir() else None)}
    if frame["root_bytes"] is not None and frame["root_bytes"] > locks["resources"]["root_bytes"]:
        raise AcquisitionError("owned root byte cap exceeded")
    if decision != "observed-threshold-conformant":
        raise AcquisitionError("observed aggregate RSS threshold exceeded")
    return frame


def _resource_monitor_main(locks, control_fd, parent_identity, initial_controls, nonce, role):
    control = socket.socket(fileno=control_fd)
    observer = LibProc()
    groups = {}
    pending = {}
    frames = []
    last_sample = None
    next_periodic = time.monotonic()
    next_root_scan = next_periodic
    started = False
    try:
        os.setsid()
        for sig in SIGNALS + (signal.SIGCHLD,):
            signal.signal(sig, signal.SIG_DFL)
        signal.pthread_sigmask(signal.SIG_SETMASK, set())
        limits = apply_and_verify_hard_limits(locks)
        identity = observer.bsd(os.getpid())
        parent = observer.bsd(parent_identity["pid"])
        if (not identity or identity["pid"] != identity["pgid"] or
                identity["pid"] != identity["sid"] or not parent or
                not identity_matches(parent, parent_identity)):
            raise AcquisitionError("resource monitor bootstrap identity mismatch")
        controls = dict(initial_controls)
        controls[role] = identity
        _send_socket_frame(control, {"kind": "resource-monitor-ready", "nonce": nonce,
                                     "identity": identity, "limits": limits, "role": role})
        while True:
            now = time.monotonic()
            if started and now >= next_periodic:
                maximum_gap = locks["memory_budget"]["sample_period_milliseconds"] / 1000.0 + 0.05
                if last_sample is not None and now - last_sample > maximum_gap:
                    raise AcquisitionError("mandatory process/RSS sample gap")
                if any(now > item["deadline"] for item in pending.values()):
                    raise AcquisitionError("external-group registration window expired")
                frame = _resource_observation(observer, locks, controls, groups, pending,
                                              "periodic", now >= next_root_scan)
                frame["ordinal"] = len(frames) + 1
                frames.append(frame)
                last_sample = now
                next_periodic = now + locks["memory_budget"]["sample_period_milliseconds"] / 1000.0
                if now >= next_root_scan:
                    next_root_scan = now + locks["resources"]["root_sample_period_milliseconds"] / 1000.0
                if len(canonical_json_bytes(frames)) > locks["resources"]["raw_resource_prefix_bytes"]:
                    raise AcquisitionError("resource observation prefix cap exceeded")
            timeout = (min(0.05, max(0, next_periodic - time.monotonic()))
                       if started else 0.05)
            readable, _, _ = select.select([control], [], [], timeout)
            if not readable:
                continue
            request, extra = _recv_socket_frame(control, time.monotonic() + 2, 0)
            if extra or request.get("nonce") != nonce:
                raise AcquisitionError("resource monitor request authentication failed")
            op = request.get("op")
            if op == "add-control":
                role_name = request["role"]
                expected = request["identity"]
                actual = observer.bsd(expected["pid"])
                if role_name in controls or not actual or not identity_matches(actual, expected):
                    raise AcquisitionError("resource monitor control registration mismatch")
                controls[role_name] = actual
            elif op == "start":
                if started:
                    raise AcquisitionError("duplicate resource monitor start")
                started = True
                next_periodic = time.monotonic()
                next_root_scan = next_periodic
            elif op == "remove-control":
                role_name = request["role"]
                expected = controls.pop(role_name, None)
                if expected is None:
                    raise AcquisitionError("resource monitor control removal mismatch")
                if not request.get("allow_absent"):
                    actual = observer.bsd(expected["pid"])
                    if not actual or not identity_matches(actual, expected):
                        raise AcquisitionError("resource monitor premature control absence")
            elif op == "register-group":
                if not started:
                    raise AcquisitionError("resource monitor group before start")
                ordinal = request["ordinal"]
                expected = request["identity"]
                actual = observer.bsd(expected["pid"])
                window = pending.pop(ordinal, None)
                if (window is None or ordinal in groups or not actual or
                        actual["ppid"] != window["parent"]["pid"] or
                        not identity_matches(actual, expected)):
                    raise AcquisitionError("resource monitor external registration mismatch")
                if len(groups) >= locks["process_budget"]["registered_external_groups_max"]:
                    raise AcquisitionError("resource monitor registered-group cap exceeded")
                groups[ordinal] = {"identity": actual, "state": "unreleased",
                                   "sample_start": len(frames)}
            elif op == "open-registration-window":
                ordinal = request["ordinal"]
                parent = request["parent"]
                actual = observer.bsd(parent["pid"])
                if (ordinal in pending or ordinal in groups or not actual or
                        not identity_matches(actual, parent)):
                    raise AcquisitionError("resource monitor registration window mismatch")
                pending[ordinal] = {"parent": actual, "deadline": time.monotonic() + 5}
            elif op == "cancel-registration-window":
                if pending.pop(request["ordinal"], None) is None:
                    raise AcquisitionError("resource monitor registration window cancel mismatch")
            elif op == "release-group":
                ordinal = request["ordinal"]
                entry = groups.get(ordinal)
                if not entry or entry["state"] != "unreleased" or sum(
                        item["state"] == "released" for item in groups.values()) >= 1:
                    raise AcquisitionError("resource monitor release transition mismatch")
                entry["state"] = "released"
            elif op == "terminal-group":
                ordinal = request["ordinal"]
                entry = groups.get(ordinal)
                if not entry:
                    raise AcquisitionError("resource monitor terminal group mismatch")
                entry["allow_absent"] = True
            elif op == "sample":
                if not started:
                    raise AcquisitionError("resource monitor forced sample before start")
            elif op == "stop":
                if groups or pending:
                    raise AcquisitionError("resource monitor stopped with registered or pending groups")
            else:
                raise AcquisitionError("unknown resource monitor operation")
            frame = None
            if started:
                frame = _resource_observation(observer, locks, controls, groups, pending,
                                              "forced-%s" % op, True)
                frame["ordinal"] = len(frames) + 1
                frames.append(frame)
                last_sample = time.monotonic()
            if op == "terminal-group":
                entry = groups.pop(request["ordinal"])
                reply = {"kind": "resource-monitor-ack", "nonce": nonce, "op": op,
                         "ordinal": request["ordinal"],
                         "group_samples": frames[entry["sample_start"]:]}
            elif op == "stop":
                reply = {"kind": "resource-monitor-stopped", "nonce": nonce,
                         "frames": frames, "last_sample_monotonic": last_sample,
                         "claim": "observed-threshold-conformant"}
                _send_socket_frame(control, reply)
                return 0
            else:
                reply = {"kind": "resource-monitor-ack", "nonce": nonce,
                         "op": op, "ordinal": request.get("ordinal"), "frame": frame}
            _send_socket_frame(control, reply)
    except BaseException as error:
        try:
            _send_socket_frame(control, {"kind": "resource-monitor-error", "nonce": nonce,
                                         "error": str(error)})
            os.kill(parent_identity["pid"], signal.SIGTERM)
        except BaseException:
            pass
        return 78
    finally:
        control.close()


def _fork_resource_monitor(locks, parent_identity, controls, role):
    parent, child = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    parent.set_inheritable(False)
    child.set_inheritable(False)
    nonce = os.urandom(32).hex()
    pid = os.fork()
    if pid == 0:
        parent.close()
        os._exit(_resource_monitor_main(locks, child.detach(), parent_identity,
                                        controls, nonce, role))
    child.close()
    ready, extra = _recv_socket_frame(parent, time.monotonic() + 5, 0)
    actual = LibProc().bsd(pid)
    if (extra or ready.get("kind") != "resource-monitor-ready" or
            ready.get("nonce") != nonce or ready.get("role") != role or
            ready.get("limits") != {"rlimit_core": 0, "rlimit_nofile": 256} or
            not actual or not identity_matches(actual, ready.get("identity", {}))):
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(pid, 0)
        raise AcquisitionError("resource monitor registration mismatch")
    return {"pid": pid, "identity": actual, "control": parent, "nonce": nonce,
            "role": role, "released": True}


def _resource_monitor_request(entry, op, deadline=None, **values):
    request = dict(values, op=op, nonce=entry["nonce"])
    _send_socket_frame(entry["control"], request)
    reply, extra = _recv_socket_frame(entry["control"], deadline or time.monotonic() + 5, 0)
    if extra or reply.get("nonce") != entry["nonce"] or reply.get("kind") == "resource-monitor-error":
        raise AcquisitionError("resource monitor failed: %s" % reply.get("error", "invalid reply"))
    expected_kind = "resource-monitor-stopped" if op == "stop" else "resource-monitor-ack"
    if reply.get("kind") != expected_kind or (op != "stop" and reply.get("op") != op):
        raise AcquisitionError("resource monitor acknowledgement mismatch")
    return reply


def _stop_resource_monitor(entry, deadline):
    reply = _resource_monitor_request(entry, "stop", deadline=deadline)
    entry["control"].close()
    waited, raw_status = os.waitpid(entry["pid"], 0)
    if waited != entry["pid"] or os.waitstatus_to_exitcode(raw_status) != 0:
        raise AcquisitionError("resource monitor terminal status mismatch")
    wait_group_absent(LibProc(), entry["identity"]["pgid"], entry["identity"]["sid"], 2,
                      min(deadline, time.monotonic() + 2))
    reply["raw_status"] = raw_status
    return reply


def _read_payload_fd(fd, cap):
    body = bytearray()
    while True:
        block = os.read(fd, min(65536, cap + 1 - len(body)))
        if not block:
            break
        body.extend(block)
        if len(body) > cap:
            raise AcquisitionError("receipt target payload cap exceeded")
    os.close(fd)
    return bytes(body)


def _fork_receipt_target(locks, role, mode):
    payload_r, payload_w = os.pipe()
    os.set_inheritable(payload_r, False)
    os.set_inheritable(payload_w, False)
    entry = _fork_registered_role(locks, role, os.urandom(32).hex())
    if entry.get("child"):
        os.close(payload_w)
        payload = _read_payload_fd(payload_r, locks["resources"]["receipt_bytes"])
        if mode == "writer":
            _publish_exact_payload(RECEIPT_PATH, payload,
                                   locks["resources"]["receipt_bytes"])
            if RECEIPT_PATH.read_bytes() != payload:
                os._exit(77)
        elif mode == "readback":
            if RECEIPT_PATH.read_bytes() != payload:
                os._exit(77)
        else:
            os._exit(78)
        os._exit(0)
    os.close(payload_r)
    entry["payload_fd"] = payload_w
    return entry


def _release_receipt_target(entry, payload):
    _release_registered_role(entry)
    try:
        _write_all(entry["payload_fd"], payload)
    finally:
        os.close(entry["payload_fd"])
        entry["payload_fd"] = None


def _cleanup_receipt_target(entry, deadline):
    if entry is None:
        return
    if entry.get("payload_fd") is not None:
        os.close(entry["payload_fd"])
        entry["payload_fd"] = None
    if entry.get("gate") is not None:
        os.close(entry["gate"])
        entry["gate"] = None
    else:
        _terminate_external_group(LibProc(), entry["identity"], 0.5)
    try:
        waited, _status = os.waitpid(entry["pid"], 0)
        if waited != entry["pid"]:
            raise AcquisitionError("receipt cleanup waitpid mismatch")
    except ChildProcessError:
        pass
    wait_group_absent(LibProc(), entry["identity"]["pgid"], entry["identity"]["sid"], 2,
                      min(deadline, time.monotonic() + 2))


def _terminal_supervisor_main(locks, control_fd, controller_identity, nonce):
    control = socket.socket(fileno=control_fd)
    observer = LibProc()
    mirrored = {}
    topology = StructuralTopology(locks)
    start = None
    cutoffs = None
    tail_frames = []
    tail_sampling = False
    last_tail_sample = None
    next_tail_root_scan = None
    stop_new_work = False
    noncontroller_cleaned = False
    controller_term_sent = False
    controller_kill_sent = False
    try:
        os.setsid()
        apply_and_verify_hard_limits(locks)
        identity = observer.bsd(os.getpid())
        parent = observer.bsd(controller_identity["pid"])
        if (not identity or identity["pid"] != identity["pgid"] or identity["pid"] != identity["sid"] or
                not parent or not identity_matches(parent, controller_identity)):
            raise AcquisitionError("terminal supervisor bootstrap identity mismatch")
        topology.register_control(0, "terminal-receipt-supervisor", identity)

        def terminal_sample(reason):
            nonlocal last_tail_sample, next_tail_root_scan
            now_sample = time.monotonic()
            maximum_gap = locks["memory_budget"]["sample_period_milliseconds"] / 1000.0 + 0.05
            if last_tail_sample is not None and now_sample - last_tail_sample > maximum_gap:
                raise AcquisitionError("terminal receipt-tail sample gap")
            controls = {"root-controller": controller_identity,
                        "terminal-receipt-supervisor": identity}
            groups = {}
            for ordinal, entry in mirrored.items():
                if entry["category"] == "control":
                    controls[topology.controls[ordinal]["role"]] = entry["identity"]
                else:
                    external = topology.external[ordinal]
                    groups[ordinal] = {"identity": entry["identity"],
                                       "state": external["state"]}
            root_scan = (next_tail_root_scan is None or now_sample >= next_tail_root_scan)
            frame = _resource_observation(observer, locks, controls, groups, {},
                                          reason, root_scan)
            frame["ordinal"] = len(tail_frames) + 1
            tail_frames.append(frame)
            last_tail_sample = now_sample
            if root_scan:
                next_tail_root_scan = now_sample + locks["resources"]["root_sample_period_milliseconds"] / 1000.0
            if len(canonical_json_bytes(tail_frames)) > locks["resources"]["receipt_structure_bytes"]:
                raise AcquisitionError("receipt-tail observation cap exceeded")
            return frame

        _send_socket_frame(control, {"kind": "terminal-ready", "nonce": nonce,
                                     "identity": identity, "controller": controller_identity})
        while True:
            now = time.monotonic()
            deadline = (start + locks["resources"]["terminal_supervisor_exit_seconds"]
                        if start is not None else now + 5)
            if start is not None:
                elapsed = now - start
                if elapsed >= locks["resources"]["terminal_stop_new_work_seconds"]:
                    stop_new_work = True
                if (elapsed >= locks["resources"]["terminal_kill_active_seconds"] and
                        not noncontroller_cleaned):
                    order = sorted(
                        mirrored,
                        key=lambda ordinal: (
                            0 if (ordinal in topology.external and
                                  topology.external[ordinal]["state"] == "unreleased") else
                            1 if ordinal in topology.external else 2,
                            -ordinal))
                    for ordinal in order:
                        entry = mirrored.pop(ordinal)
                        _terminate_external_group(observer, entry["identity"], 0.5)
                        wait_group_absent(observer, entry["identity"]["pgid"],
                                          entry["identity"]["sid"], 2,
                                          start + locks["resources"]["terminal_noncontroller_absence_seconds"])
                        topology.terminal(ordinal)
                    noncontroller_cleaned = True
                if (elapsed >= locks["resources"]["terminal_controller_term_seconds"] and
                        not controller_term_sent):
                    try:
                        os.kill(controller_identity["pid"], signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                    controller_term_sent = True
                if (elapsed >= locks["resources"]["terminal_controller_kill_seconds"] and
                        not controller_kill_sent):
                    try:
                        os.kill(controller_identity["pid"], signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    controller_kill_sent = True
                if elapsed >= locks["resources"]["terminal_controller_absence_seconds"]:
                    parent_now = observer.bsd(controller_identity["pid"])
                    if parent_now and identity_matches(parent_now, controller_identity):
                        raise AcquisitionError("terminal controller absence cutoff missed")
            if now >= deadline:
                for item in list(mirrored.values()):
                    _terminate_external_group(observer, item["identity"], 0.5)
                return 78
            try:
                frame, extra = _recv_socket_frame(control, min(deadline, now + 0.25), 0)
            except AcquisitionError as error:
                if "timeout" in str(error):
                    if tail_sampling:
                        terminal_sample("receipt-tail-periodic")
                    if start is not None and now >= cutoffs["launcher"]:
                        for item in list(mirrored.values()):
                            _terminate_external_group(observer, item["identity"], 0.5)
                    continue
                for item in list(mirrored.values()):
                    _terminate_external_group(observer, item["identity"], 0.5)
                return 77
            if extra or frame.get("nonce") != nonce:
                raise AcquisitionError("terminal supervisor frame authentication failed")
            kind = frame.get("kind")
            if stop_new_work and kind in ("mirror", "transition", "handoff", "receipt"):
                raise AcquisitionError("terminal supervisor stop-new-work cutoff reached")
            if kind == "start":
                if start is not None:
                    raise AcquisitionError("duplicate terminal start")
                start, cutoffs = frame["start"], frame["cutoffs"]
                _send_socket_frame(control, {"kind": "start-ack", "nonce": nonce,
                                             "start": start, "cutoffs": cutoffs})
            elif kind == "mirror":
                identity_frame = frame["identity"]
                ordinal = frame["ordinal"]
                actual = observer.bsd(identity_frame["pid"])
                if not actual or not identity_matches(actual, identity_frame) or ordinal in mirrored:
                    raise AcquisitionError("terminal mirror registration mismatch")
                category = frame.get("category")
                if category == "control":
                    topology.register_control(ordinal, frame["role"], actual)
                elif category == "external":
                    topology.register_external(ordinal, frame["role"], actual)
                else:
                    raise AcquisitionError("terminal mirror category mismatch")
                mirrored[ordinal] = {"identity": actual, "category": category}
                _send_socket_frame(control, {"kind": "mirror-ack", "nonce": nonce,
                                             "ordinal": ordinal})
            elif kind == "transition":
                ordinal = frame["ordinal"]
                if frame.get("state") != "released" or ordinal not in mirrored:
                    raise AcquisitionError("terminal mirror transition mismatch")
                topology.release_external(ordinal)
                _send_socket_frame(control, {"kind": "transition-ack", "nonce": nonce,
                                             "ordinal": ordinal, "state": "released"})
            elif kind == "absent":
                ordinal = frame["ordinal"]
                mirrored_entry = mirrored.pop(ordinal, None)
                if mirrored_entry is None:
                    raise AcquisitionError("unknown terminal mirror absence")
                identity_frame = mirrored_entry["identity"]
                wait_group_absent(observer, identity_frame["pgid"], identity_frame["sid"], 2,
                                  min(deadline, time.monotonic() + 2))
                topology.terminal(ordinal)
                _send_socket_frame(control, {"kind": "absent-ack", "nonce": nonce,
                                             "ordinal": ordinal})
            elif kind == "handoff":
                monitor_frame = frame["monitor_frame"]
                terminal_frame = terminal_sample("verification-to-terminal-handoff")
                monitor_pids = {item["pid"] for item in monitor_frame.get("per_process", [])}
                terminal_pids = {item["pid"] for item in terminal_frame["per_process"]}
                if monitor_pids != terminal_pids:
                    raise AcquisitionError("handoff sample identity set mismatch")
                tail_sampling = True
                _send_socket_frame(control, {"kind": "handoff-ack", "nonce": nonce,
                                             "terminal_frame": terminal_frame})
            elif kind == "receipt":
                if mirrored or topology.snapshot()["registered_control_count"] != 1:
                    raise AcquisitionError("receipt requested with live mirrored group")
                base = frame.get("base")
                if not isinstance(base, dict):
                    raise AcquisitionError("receipt base frame mismatch")
                writer = None
                readback = None
                try:
                    terminal_sample("receipt-target-registration-before")
                    writer = _fork_receipt_target(locks, "receipt-writer", "writer")
                    topology.register_external(3001, "receipt-writer", writer["identity"])
                    mirrored[3001] = {"identity": writer["identity"], "category": "external"}
                    terminal_sample("receipt-writer-registered-unreleased")
                    readback = _fork_receipt_target(locks, "receipt-readback", "readback")
                    topology.register_external(3002, "receipt-readback", readback["identity"])
                    mirrored[3002] = {"identity": readback["identity"], "category": "external"}
                    terminal_sample("receipt-readback-registered-unreleased")
                    receipt = dict(base)
                    receipt.update({
                        "receipt_targets": {"writer": writer["identity"],
                                            "readback": readback["identity"]},
                        "acceptance_tail_frames": list(tail_frames),
                        "acceptance_tail_claim": "observed-threshold-conformant",
                        "hard_process_cap_proved": False,
                        "hard_aggregate_rss_cap_proved": False,
                        "receipt_postpublication_tail":
                            "operational-observation-not-acceptance-evidence",
                    })
                    payload = canonical_json_bytes(receipt)
                    if len(payload) > locks["resources"]["receipt_bytes"]:
                        raise AcquisitionError("receipt payload cap exceeded")
                    _send_socket_frame(control, {"kind": "receipt-targets", "nonce": nonce,
                                                 "writer": writer["identity"],
                                                 "readback": readback["identity"],
                                                 "payload_sha256": sha256_bytes(payload),
                                                 "payload_bytes": len(payload)})
                    ack, ack_fds = _recv_socket_frame(
                        control, min(deadline, time.monotonic() + 5), 0)
                    if ack_fds or ack != {"kind": "receipt-targets-ack", "nonce": nonce}:
                        raise AcquisitionError("receipt target acknowledgement mismatch")
                    topology.release_external(3001)
                    terminal_sample("receipt-writer-release-before")
                    _release_receipt_target(writer, payload)
                    writer_status = _wait_registered_role(
                        writer, min(deadline, time.monotonic() + 10))
                    wait_group_absent(observer, writer["identity"]["pgid"],
                                      writer["identity"]["sid"], 2,
                                      min(deadline, time.monotonic() + 2))
                    mirrored.pop(3001)
                    topology.terminal(3001)
                    terminal_sample("receipt-writer-absent")
                    if os.waitstatus_to_exitcode(writer_status) != 0:
                        raise AcquisitionError("receipt writer failed")
                    topology.release_external(3002)
                    terminal_sample("receipt-readback-release-before")
                    _release_receipt_target(readback, payload)
                    readback_status = _wait_registered_role(
                        readback, min(deadline, time.monotonic() + 10))
                    wait_group_absent(observer, readback["identity"]["pgid"],
                                      readback["identity"]["sid"], 2,
                                      min(deadline, time.monotonic() + 2))
                    mirrored.pop(3002)
                    topology.terminal(3002)
                    terminal_sample("receipt-readback-absent")
                    if os.waitstatus_to_exitcode(readback_status) != 0:
                        raise AcquisitionError("receipt readback failed")
                    _send_socket_frame(control, {"kind": "receipt-complete", "nonce": nonce,
                                                 "receipt_sha256": sha256_bytes(payload),
                                                 "receipt_payload_hex": payload.hex(),
                                                 "writer_raw_status": writer_status,
                                                 "readback_raw_status": readback_status,
                                                 "writer_absent": True,
                                                 "readback_absent": True,
                                                 "postpublication_tail_frames":
                                                     tail_frames[len(receipt["acceptance_tail_frames"]):],
                                                 "postpublication_status_is_acceptance_input": False})
                    writer = None
                    readback = None
                except BaseException:
                    # Close/kill the unreleased readback before the released writer.
                    for ordinal, entry in ((3002, readback), (3001, writer)):
                        if entry is not None:
                            try:
                                _cleanup_receipt_target(entry, deadline)
                            except BaseException:
                                pass
                            mirrored.pop(ordinal, None)
                            if ordinal in topology.external:
                                topology.terminal(ordinal)
                    raise
            elif kind == "stop":
                if mirrored or topology.snapshot()["registered_control_count"] != 1:
                    raise AcquisitionError("terminal stop with live mirrored identities")
                if tail_sampling:
                    terminal_sample("terminal-stop")
                _send_socket_frame(control, {"kind": "terminal-stopped", "nonce": nonce})
                return 0
            else:
                raise AcquisitionError("unknown terminal supervisor frame")
    except BaseException:
        for item in list(mirrored.values()):
            try:
                _terminate_external_group(observer, item["identity"], 0.5)
            except BaseException:
                pass
        return 79
    finally:
        control.close()


def _controller_mirror(control, terminal, nonce, terminal_nonce, ordinal, role,
                       category, identity, state):
    _send_socket_frame(terminal, {"kind": "mirror", "nonce": terminal_nonce,
                                  "ordinal": ordinal, "role": role, "category": category,
                                  "identity": identity, "state": state})
    ack, extra = _recv_socket_frame(terminal, time.monotonic() + 5, 0)
    if extra or ack != {"kind": "mirror-ack", "nonce": terminal_nonce, "ordinal": ordinal}:
        raise AcquisitionError("terminal mirror acknowledgement mismatch")
    _send_socket_frame(control, {"kind": "register-ack", "nonce": nonce,
                                 "ordinal": ordinal})


def _launcher_register(control, nonce, ordinal, role, identity, category="control",
                       state="unreleased"):
    _send_socket_frame(control, {"kind": "register", "nonce": nonce, "ordinal": ordinal,
                                 "role": role, "category": category,
                                 "identity": identity, "state": state})
    ack, extra = _recv_socket_frame(control, time.monotonic() + 5, 0)
    if extra or ack != {"kind": "register-ack", "nonce": nonce, "ordinal": ordinal}:
        raise AcquisitionError("outer controller registration acknowledgement mismatch")


def _launcher_transition(control, nonce, ordinal, state):
    _send_socket_frame(control, {"kind": "transition", "nonce": nonce,
                                 "ordinal": ordinal, "state": state})
    ack, extra = _recv_socket_frame(control, time.monotonic() + 5, 0)
    if extra or ack != {"kind": "transition-ack", "nonce": nonce,
                        "ordinal": ordinal, "state": state}:
        raise AcquisitionError("outer controller transition acknowledgement mismatch")


def _launcher_absent(control, nonce, ordinal):
    _send_socket_frame(control, {"kind": "absent", "nonce": nonce, "ordinal": ordinal})
    ack, extra = _recv_socket_frame(control, time.monotonic() + 5, 0)
    if extra or ack != {"kind": "absent-ack", "nonce": nonce, "ordinal": ordinal}:
        raise AcquisitionError("outer controller absence acknowledgement mismatch")


def _relay_worker_topology(frame, sock, channel_nonce, control, launcher_nonce):
    if frame.get("kind") != "topology" or frame.get("nonce") != channel_nonce:
        raise AcquisitionError("worker topology frame authentication failed")
    op = frame.get("op")
    ordinal = frame.get("ordinal")
    if op in ("register-control", "register-external"):
        actual = LibProc().bsd(frame["identity"]["pid"])
        if not actual or not identity_matches(actual, frame["identity"]):
            raise AcquisitionError("worker topology identity mismatch")
        category = "control" if op == "register-control" else "external"
        _launcher_register(control, launcher_nonce, ordinal, frame["role"], actual,
                           category=category)
    elif op == "release-external":
        _launcher_transition(control, launcher_nonce, ordinal, "released")
    elif op == "terminal":
        _launcher_absent(control, launcher_nonce, ordinal)
    else:
        raise AcquisitionError("unknown worker topology operation")
    _send_socket_frame(sock, {"kind": "topology-ack", "op": op,
                              "nonce": channel_nonce, "ordinal": ordinal})


def _wait_worker_with_topology(worker, topology_socket, topology_nonce, control,
                               launcher_nonce, deadline):
    raw_status = None
    channel_eof = False
    while raw_status is None:
        if time.monotonic() >= deadline:
            _kill_registered_role(worker, 1)
            waited, _status = os.waitpid(worker["pid"], 0)
            if waited != worker["pid"]:
                raise AcquisitionError("worker deadline waitpid mismatch")
            raise AcquisitionError("worker work cutoff exceeded")
        waited, status = os.waitpid(worker["pid"], os.WNOHANG)
        if waited == worker["pid"]:
            raw_status = status
            break
        readable, _, _ = select.select([topology_socket], [], [], 0.05)
        if readable:
            try:
                frame, extra = _recv_socket_frame(topology_socket, time.monotonic() + 2, 0)
            except AcquisitionError as error:
                if "EOF" in str(error):
                    channel_eof = True
                    continue
                raise
            if extra:
                raise AcquisitionError("worker topology frame carried descriptors")
            _relay_worker_topology(frame, topology_socket, topology_nonce,
                                   control, launcher_nonce)
    topology_socket.close()
    wait_group_absent(LibProc(), worker["identity"]["pgid"], worker["identity"]["sid"], 2,
                      min(deadline, time.monotonic() + 2))
    return raw_status


def _launcher_main(locks, control_fd, nonce, start, cutoffs, final_callback,
                   controller_identity, terminal_identity):
    control = socket.socket(fileno=control_fd)
    observer = LibProc()
    launcher = observer.bsd(os.getpid())
    acquisition_monitor = None
    verification_monitor = None
    worker = None
    verifier = None
    writer = None
    try:
        apply_and_verify_hard_limits(locks)
        if not launcher or launcher["pid"] != launcher["pgid"] or launcher["pid"] != launcher["sid"]:
            raise AcquisitionError("inner launcher topology mismatch")
        _send_socket_frame(control, {"kind": "launcher-ready", "nonce": nonce,
                                     "identity": launcher, "start": start, "cutoffs": cutoffs})
        ack, extra = _recv_socket_frame(control, time.monotonic() + 5, 0)
        if extra or ack != {"kind": "launcher-start", "nonce": nonce}:
            raise AcquisitionError("launcher start acknowledgement mismatch")

        base_controls = {"root-controller": controller_identity,
                         "terminal-receipt-supervisor": terminal_identity,
                         "inner-launcher": launcher}
        acquisition_monitor = _fork_resource_monitor(
            locks, launcher, base_controls, "dual-resource-monitor")
        _launcher_register(control, nonce, 2, "dual-resource-monitor",
                           acquisition_monitor["identity"], category="control")
        topology_parent, topology_child = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        topology_parent.set_inheritable(False)
        topology_child.set_inheritable(False)
        topology_nonce = os.urandom(32).hex()
        worker = _fork_registered_role(locks, "acquisition-worker", os.urandom(32).hex())
        if worker.get("child"):
            topology_parent.close()
            execute_acquisition(
                _EXECUTION_CAPABILITY, start, cutoffs,
                topology={"socket": topology_child, "nonce": topology_nonce},
                resource_monitor=acquisition_monitor)
            os._exit(1)
        topology_child.close()
        _resource_monitor_request(acquisition_monitor, "add-control",
                                  role="acquisition-worker", identity=worker["identity"])
        _launcher_register(control, nonce, 3, "acquisition-worker", worker["identity"],
                           category="control")
        _release_registered_role(worker)
        worker_status = _wait_worker_with_topology(
            worker, topology_parent, topology_nonce, control, nonce, cutoffs["work"])
        _resource_monitor_request(acquisition_monitor, "remove-control",
                                  role="acquisition-worker", identity=worker["identity"],
                                  allow_absent=True)
        _launcher_absent(control, nonce, 3)
        worker = None
        acquisition_monitor_result = _stop_resource_monitor(
            acquisition_monitor, cutoffs["verification"])
        _launcher_absent(control, nonce, 2)
        acquisition_monitor = None

        verification_monitor = _fork_resource_monitor(
            locks, launcher, base_controls, "verification-monitor")
        _launcher_register(control, nonce, 5, "verification-monitor",
                           verification_monitor["identity"], category="control")
        _resource_monitor_request(verification_monitor, "start")
        verifier_result = None
        verifier_status = None
        if os.waitstatus_to_exitcode(worker_status) == 0 and RECORD_PATH.is_file():
            result_r, result_w = os.pipe()
            _resource_monitor_request(verification_monitor, "open-registration-window",
                                      ordinal=2001, parent=launcher)
            verifier = _fork_registered_role(locks, "independent-verifier",
                                               os.urandom(32).hex())
            if verifier.get("child"):
                os.close(result_r)
                try:
                    result = final_callback()
                    _write_all(result_w, canonical_json_bytes(result))
                    os.close(result_w)
                    os._exit(0)
                except BaseException:
                    os._exit(77)
            os.close(result_w)
            _resource_monitor_request(verification_monitor, "register-group",
                                      ordinal=2001, identity=verifier["identity"])
            _launcher_register(control, nonce, 2001, "independent-verifier",
                               verifier["identity"], category="external")
            _resource_monitor_request(verification_monitor, "release-group", ordinal=2001)
            _launcher_transition(control, nonce, 2001, "released")
            _release_registered_role(verifier)
            verifier_result = _read_line(result_r, cutoffs["verification"],
                                         locks["resources"]["receipt_structure_bytes"])
            os.close(result_r)
            verifier_status = _wait_registered_role(verifier, cutoffs["verification"])
            verifier_samples = _resource_monitor_request(
                verification_monitor, "terminal-group", ordinal=2001)["group_samples"]
            _launcher_absent(control, nonce, 2001)
            verifier = None
        else:
            verifier_samples = []

        record_state = "present" if RECORD_PATH.is_file() else "absent"
        record_sha = None
        tree_digest = None
        if record_state == "present":
            record = strict_json_file(RECORD_PATH)
            record_sha = sha256_file(RECORD_PATH)
            tree_digest = record.get("tree_digest")
        resource_frames = acquisition_monitor_result["frames"] + verifier_samples
        prefix_bytes = canonical_json_bytes(resource_frames)
        if len(prefix_bytes) > locks["resources"]["raw_resource_prefix_bytes"]:
            raise AcquisitionError("raw resource prefix cap exceeded")
        closeout = {
            "schema": "veronica-tf00-t2-t3-toolchain-acquisition-closeout-v3",
            "closeout_state": ("launcher-observed-unreviewed" if verifier_result and
                               verifier_status is not None and
                               os.waitstatus_to_exitcode(verifier_status) == 0
                               else "failed-unreviewed"),
            "accepted": False, "record_state": record_state,
            "record_sha256": record_sha, "tree_digest": tree_digest,
            "worker_raw_status": worker_status, "verifier_raw_status": verifier_status,
            "verifier_result": verifier_result, "resource_frames": resource_frames,
            "resource_prefix_sha256": sha256_bytes(prefix_bytes),
            "resource_claim": "observed-threshold-conformant",
            "hard_process_cap_proved": False,
            "hard_aggregate_rss_cap_proved": False,
            "launcher_identity": launcher, "cutoffs": cutoffs,
        }
        closeout_payload = canonical_json_bytes(closeout)
        if len(closeout_payload) > locks["resources"]["closeout_bytes"]:
            raise AcquisitionError("closeout cap exceeded")
        _resource_monitor_request(verification_monitor, "open-registration-window",
                                  ordinal=2002, parent=launcher)
        writer = _fork_registered_role(locks, "closeout-writer", os.urandom(32).hex())
        if writer.get("child"):
            _publish_exact_payload(CLOSEOUT_PATH, closeout_payload,
                                   locks["resources"]["closeout_bytes"])
            if CLOSEOUT_PATH.read_bytes() != closeout_payload:
                os._exit(77)
            os._exit(0)
        _resource_monitor_request(verification_monitor, "register-group",
                                  ordinal=2002, identity=writer["identity"])
        _launcher_register(control, nonce, 2002, "closeout-writer", writer["identity"],
                           category="external")
        _resource_monitor_request(verification_monitor, "release-group", ordinal=2002)
        _launcher_transition(control, nonce, 2002, "released")
        _release_registered_role(writer)
        writer_status = _wait_registered_role(writer, cutoffs["launcher"])
        writer_samples = _resource_monitor_request(
            verification_monitor, "terminal-group", ordinal=2002)["group_samples"]
        _launcher_absent(control, nonce, 2002)
        writer = None
        if os.waitstatus_to_exitcode(writer_status) != 0 or CLOSEOUT_PATH.read_bytes() != closeout_payload:
            raise AcquisitionError("closeout writer/readback mismatch")
        handoff = _resource_monitor_request(verification_monitor, "sample",
                                            reason="verification-to-terminal-handoff")
        _send_socket_frame(control, {"kind": "handoff", "nonce": nonce,
                                     "monitor_frame": handoff["frame"]})
        handoff_ack, extra = _recv_socket_frame(control, time.monotonic() + 5, 0)
        if (extra or handoff_ack.get("kind") != "handoff-ack" or
                handoff_ack.get("nonce") != nonce):
            raise AcquisitionError("terminal sampling handoff acknowledgement mismatch")
        verification_monitor_result = _stop_resource_monitor(
            verification_monitor, cutoffs["launcher"])
        _launcher_absent(control, nonce, 5)
        verification_monitor = None
        terminal = {"kind": "launcher-terminal", "nonce": nonce,
                    "launcher": launcher, "worker_raw_status": worker_status,
                    "verifier_raw_status": verifier_status,
                    "closeout_writer_raw_status": writer_status,
                    "record_sha256": record_sha,
                    "closeout_sha256": sha256_bytes(closeout_payload),
                    "resource_claim": "observed-threshold-conformant",
                    "verification_monitor_frames": verification_monitor_result["frames"],
                    "closeout_writer_samples": writer_samples,
                    "handoff_frame": handoff["frame"],
                    "terminal_handoff_frame": handoff_ack["terminal_frame"],
                    "accepted": False,
                    "intended_exit_code": 0 if closeout["closeout_state"] ==
                    "launcher-observed-unreviewed" else 1}
        terminal_bytes = canonical_json_bytes(terminal)
        if len(terminal_bytes) > locks["resources"]["launcher_terminal_frame_bytes"]:
            raise AcquisitionError("launcher terminal frame cap exceeded")
        _send_socket_frame(control, terminal)
        control.close()
        return terminal["intended_exit_code"]
    except BaseException as error:
        for entry in (writer, verifier, worker):
            if entry is not None and not entry.get("child"):
                try:
                    _kill_registered_role(entry, 0.5)
                    os.waitpid(entry["pid"], 0)
                except BaseException:
                    pass
        for monitor in (verification_monitor, acquisition_monitor):
            if monitor is not None:
                try:
                    _terminate_external_group(observer, monitor["identity"], 0.5)
                    os.waitpid(monitor["pid"], 0)
                except BaseException:
                    pass
        try:
            _send_socket_frame(control, {"kind": "launcher-terminal", "nonce": nonce,
                                         "launcher": launcher, "accepted": False,
                                         "intended_exit_code": 1, "error": str(error)})
        except BaseException:
            pass
        control.close()
        return 1


def outer_controller_execute(final_callback):
    """Sole in-memory execution path, called only by verify_acquisition.py."""
    locks = load_locks()
    validate_authority_inputs(locks)
    gate = validate_execution_gate(locks)
    if not callable(final_callback):
        raise AcquisitionError("independent final callback missing")
    if any(path.exists() or path.is_symlink() for path in
           [Path(locks["paths"]["root"]), RECORD_PATH, CLOSEOUT_PATH, RECEIPT_PATH]):
        raise AcquisitionError("v3 execution namespace is not absent")
    apply_and_verify_hard_limits(locks)
    observer = LibProc()
    controller_identity = observer.bsd(os.getpid())
    terminal_parent, terminal_child = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    terminal_nonce = os.urandom(32).hex()
    terminal_pid = os.fork()
    if terminal_pid == 0:
        terminal_parent.close()
        os._exit(_terminal_supervisor_main(locks, terminal_child.detach(), controller_identity,
                                           terminal_nonce))
    terminal_child.close()
    ready, extra = _recv_socket_frame(terminal_parent, time.monotonic() + 5, 0)
    terminal_identity = ready.get("identity", {})
    actual_terminal = observer.bsd(terminal_pid)
    if (extra or ready.get("kind") != "terminal-ready" or ready.get("nonce") != terminal_nonce or
            not actual_terminal or not identity_matches(actual_terminal, terminal_identity)):
        try:
            os.kill(terminal_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(terminal_pid, 0)
        except ChildProcessError:
            pass
        terminal_parent.close()
        raise AcquisitionError("terminal supervisor ready authentication failed")
    topology = StructuralTopology(locks)
    topology.register_control(0, "terminal-receipt-supervisor", terminal_identity)
    start = time.monotonic()
    cutoffs = {"work": start + locks["resources"]["work_cutoff_seconds"],
               "verification": start + locks["resources"]["verification_cutoff_seconds"],
               "launcher": start + locks["resources"]["launcher_cutoff_seconds"],
               "total": start + locks["resources"]["total_deadline_seconds"]}
    _send_socket_frame(terminal_parent, {"kind": "start", "nonce": terminal_nonce,
                                         "start": start, "cutoffs": cutoffs})
    start_ack, extra = _recv_socket_frame(terminal_parent, time.monotonic() + 5, 0)
    if extra or start_ack != {"kind": "start-ack", "nonce": terminal_nonce,
                              "start": start, "cutoffs": cutoffs}:
        try:
            os.kill(terminal_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(terminal_pid, 0)
        except ChildProcessError:
            pass
        terminal_parent.close()
        raise AcquisitionError("terminal supervisor start readback mismatch")
    launcher_parent, launcher_child = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    launcher_nonce = os.urandom(32).hex()
    launcher_pid = os.fork()
    if launcher_pid == 0:
        launcher_parent.close()
        os.setsid()
        os._exit(_launcher_main(locks, launcher_child.detach(), launcher_nonce,
                                start, cutoffs, final_callback, controller_identity,
                                terminal_identity))
    launcher_child.close()
    terminal_frame = None
    launcher_identity = None
    mirrored = {}
    try:
        while terminal_frame is None:
            if time.monotonic() >= cutoffs["launcher"]:
                if launcher_identity:
                    _terminate_external_group(observer, launcher_identity, 1)
                raise AcquisitionError("launcher cutoff exceeded")
            frame, fds = _recv_socket_frame(launcher_parent,
                                             min(cutoffs["launcher"], time.monotonic() + 1), 0)
            if fds or frame.get("nonce") != launcher_nonce:
                raise AcquisitionError("launcher/controller frame authentication failed")
            kind = frame.get("kind")
            if kind == "launcher-ready":
                if launcher_identity is not None:
                    raise AcquisitionError("duplicate launcher ready")
                actual = observer.bsd(launcher_pid)
                if not actual or not identity_matches(actual, frame.get("identity", {})):
                    raise AcquisitionError("launcher identity mismatch")
                launcher_identity = actual
                topology.register_control(1, "inner-launcher", actual)
                _send_socket_frame(terminal_parent, {"kind": "mirror", "nonce": terminal_nonce,
                                                     "ordinal": 1, "role": "inner-launcher",
                                                     "category": "control", "identity": actual,
                                                     "state": "registered"})
                term_ack, _ = _recv_socket_frame(terminal_parent, time.monotonic() + 5, 0)
                if term_ack != {"kind": "mirror-ack", "nonce": terminal_nonce, "ordinal": 1}:
                    raise AcquisitionError("launcher terminal mirror mismatch")
                mirrored[1] = {"identity": actual, "category": "control"}
                _send_socket_frame(launcher_parent, {"kind": "launcher-start",
                                                     "nonce": launcher_nonce})
            elif kind == "register":
                ordinal = frame["ordinal"]
                if ordinal in mirrored:
                    raise AcquisitionError("duplicate controller registry ordinal")
                actual = observer.bsd(frame["identity"]["pid"])
                if not actual or not identity_matches(actual, frame["identity"]):
                    raise AcquisitionError("controller registry identity mismatch")
                category = frame.get("category")
                if category == "control":
                    topology.register_control(ordinal, frame["role"], actual)
                elif category == "external":
                    topology.register_external(ordinal, frame["role"], actual)
                else:
                    raise AcquisitionError("controller registry category mismatch")
                _controller_mirror(launcher_parent, terminal_parent, launcher_nonce,
                                   terminal_nonce, ordinal, frame["role"], category,
                                   actual, frame["state"])
                mirrored[ordinal] = {"identity": actual, "category": category}
            elif kind == "transition":
                ordinal = frame["ordinal"]
                if frame.get("state") != "released" or ordinal not in mirrored:
                    raise AcquisitionError("controller registry transition mismatch")
                topology.release_external(ordinal)
                _send_socket_frame(terminal_parent, {"kind": "transition",
                                                     "nonce": terminal_nonce,
                                                     "ordinal": ordinal,
                                                     "state": "released"})
                term_ack, extra = _recv_socket_frame(
                    terminal_parent, time.monotonic() + 5, 0)
                if extra or term_ack != {"kind": "transition-ack",
                                         "nonce": terminal_nonce,
                                         "ordinal": ordinal, "state": "released"}:
                    raise AcquisitionError("terminal transition acknowledgement mismatch")
                _send_socket_frame(launcher_parent, {"kind": "transition-ack",
                                                     "nonce": launcher_nonce,
                                                     "ordinal": ordinal,
                                                     "state": "released"})
            elif kind == "absent":
                ordinal = frame["ordinal"]
                mirrored_entry = mirrored.pop(ordinal, None)
                if mirrored_entry is None:
                    raise AcquisitionError("controller absence ordinal mismatch")
                identity = mirrored_entry["identity"]
                wait_group_absent(observer, identity["pgid"], identity["sid"], 2,
                                  time.monotonic() + 2)
                topology.terminal(ordinal)
                _send_socket_frame(terminal_parent, {"kind": "absent", "nonce": terminal_nonce,
                                                     "ordinal": ordinal})
                term_ack, _ = _recv_socket_frame(terminal_parent, time.monotonic() + 5, 0)
                if term_ack != {"kind": "absent-ack", "nonce": terminal_nonce,
                                "ordinal": ordinal}:
                    raise AcquisitionError("terminal absence acknowledgement mismatch")
                _send_socket_frame(launcher_parent, {"kind": "absent-ack",
                                                     "nonce": launcher_nonce, "ordinal": ordinal})
            elif kind == "handoff":
                _send_socket_frame(terminal_parent, {"kind": "handoff",
                                                     "nonce": terminal_nonce,
                                                     "monitor_frame": frame["monitor_frame"]})
                terminal_ack, extra = _recv_socket_frame(
                    terminal_parent, time.monotonic() + 5, 0)
                if (extra or terminal_ack.get("kind") != "handoff-ack" or
                        terminal_ack.get("nonce") != terminal_nonce):
                    raise AcquisitionError("terminal handoff frame mismatch")
                _send_socket_frame(launcher_parent, {"kind": "handoff-ack",
                                                     "nonce": launcher_nonce,
                                                     "terminal_frame": terminal_ack["terminal_frame"]})
            elif kind == "launcher-terminal":
                terminal_frame = frame
            else:
                raise AcquisitionError("unknown launcher/controller frame")
        launcher_parent.close()
        waited, launcher_status = os.waitpid(launcher_pid, 0)
        if waited != launcher_pid:
            raise AcquisitionError("launcher waitpid mismatch")
        wait_group_absent(observer, launcher_identity["pgid"], launcher_identity["sid"], 2,
                          time.monotonic() + 2)
        _send_socket_frame(terminal_parent, {"kind": "absent", "nonce": terminal_nonce,
                                             "ordinal": 1})
        absent_ack, _ = _recv_socket_frame(terminal_parent, time.monotonic() + 5, 0)
        if absent_ack != {"kind": "absent-ack", "nonce": terminal_nonce, "ordinal": 1}:
            raise AcquisitionError("launcher terminal absence mismatch")
        mirrored.pop(1, None)
        topology.terminal(1)
        if topology.snapshot()["registered_control_count"] != 1 or topology.external:
            raise AcquisitionError("controller topology did not converge before receipt")
        receipt_base = {
            "schema": "veronica-tf00-t2-t3-toolchain-acquisition-receipt-v3",
            "receipt_state": "controller-observed-unreviewed", "accepted": False,
            "candidate_subject": gate["subject"], "controller_identity": controller_identity,
            "terminal_supervisor_identity": terminal_identity,
            "launcher_identity": launcher_identity, "launcher_raw_status": launcher_status,
            "launcher_terminal": terminal_frame,
            "record_sha256": sha256_file(RECORD_PATH) if RECORD_PATH.is_file() else None,
            "closeout_sha256": sha256_file(CLOSEOUT_PATH) if CLOSEOUT_PATH.is_file() else None,
            "cutoffs": cutoffs,
        }
        _send_socket_frame(terminal_parent, {"kind": "receipt", "nonce": terminal_nonce,
                                             "base": receipt_base})
        targets, extra = _recv_socket_frame(terminal_parent, cutoffs["total"], 0)
        if extra or targets.get("kind") != "receipt-targets" or targets.get("nonce") != terminal_nonce:
            raise AcquisitionError("receipt target registration mismatch")
        writer_identity = targets.get("writer", {})
        readback_identity = targets.get("readback", {})
        actual_writer = observer.bsd(writer_identity.get("pid", -1))
        actual_readback = observer.bsd(readback_identity.get("pid", -1))
        if (not actual_writer or not identity_matches(actual_writer, writer_identity) or
                not actual_readback or not identity_matches(actual_readback, readback_identity)):
            raise AcquisitionError("receipt target identity mismatch")
        topology.register_external(3001, "receipt-writer", actual_writer)
        topology.register_external(3002, "receipt-readback", actual_readback)
        _send_socket_frame(terminal_parent, {"kind": "receipt-targets-ack",
                                             "nonce": terminal_nonce})
        receipt_result, extra = _recv_socket_frame(terminal_parent, cutoffs["total"], 0)
        receipt_payload = bytes.fromhex(receipt_result.get("receipt_payload_hex", ""))
        if (extra or receipt_result.get("kind") != "receipt-complete" or
                receipt_result.get("receipt_sha256") != sha256_bytes(receipt_payload) or
                receipt_result.get("receipt_sha256") != targets.get("payload_sha256") or
                len(receipt_payload) != targets.get("payload_bytes") or
                len(receipt_payload) > locks["resources"]["receipt_bytes"]):
            raise AcquisitionError("receipt publication/readback mismatch")
        receipt = strict_json_bytes(receipt_payload)
        if any(receipt.get(key) != value for key, value in receipt_base.items()):
            raise AcquisitionError("receipt base readback mismatch")
        if (receipt.get("receipt_targets") != {"writer": writer_identity,
                                                "readback": readback_identity} or
                receipt.get("acceptance_tail_claim") != "observed-threshold-conformant" or
                receipt.get("hard_process_cap_proved") is not False or
                receipt.get("hard_aggregate_rss_cap_proved") is not False):
            raise AcquisitionError("receipt structural claim mismatch")
        for ordinal, identity in ((3001, actual_writer), (3002, actual_readback)):
            topology.release_external(ordinal)
            wait_group_absent(observer, identity["pgid"], identity["sid"], 2,
                              min(cutoffs["total"], time.monotonic() + 2))
            topology.terminal(ordinal)
        if RECEIPT_PATH.read_bytes() != receipt_payload:
            raise AcquisitionError("receipt final readback mismatch")
        _send_socket_frame(terminal_parent, {"kind": "stop", "nonce": terminal_nonce})
        stopped, extra = _recv_socket_frame(terminal_parent, cutoffs["total"], 0)
        if extra or stopped != {"kind": "terminal-stopped", "nonce": terminal_nonce}:
            raise AcquisitionError("terminal supervisor stop mismatch")
        terminal_parent.close()
        waited, terminal_status = os.waitpid(terminal_pid, 0)
        if waited != terminal_pid or os.waitstatus_to_exitcode(terminal_status) != 0:
            raise AcquisitionError("terminal supervisor exit mismatch")
        wait_group_absent(observer, terminal_identity["pgid"], terminal_identity["sid"], 2,
                          min(cutoffs["total"], time.monotonic() + 2))
        return 0 if (RECEIPT_PATH.is_file() and RECEIPT_PATH.read_bytes() == receipt_payload) else 1
    except BaseException:
        for ordinal, entry in sorted(mirrored.items(), reverse=True):
            try:
                _terminate_external_group(observer, entry["identity"], 0.5)
            except BaseException:
                pass
        try:
            os.kill(launcher_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(launcher_pid, 0)
        except ChildProcessError:
            pass
        try:
            os.kill(terminal_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(terminal_pid, 0)
        except ChildProcessError:
            pass
        try:
            launcher_parent.close()
        except BaseException:
            pass
        try:
            terminal_parent.close()
        except BaseException:
            pass
        raise


def _synthetic_tests(locks):
    assert secure_url("https://pypi.org/pypi/pip/26.2.1/json", set(locks["network"]["metadata_hosts"]))
    for bad in ["http://pypi.org/x", "https://user@pypi.org/x", "https://127.0.0.1/x", "https://pypi.org:444/x"]:
        try:
            secure_url(bad, set(locks["network"]["metadata_hosts"]))
        except AcquisitionError:
            pass
        else:
            raise AssertionError("unsafe URL accepted: %s" % bad)
    with tempfile.TemporaryDirectory(prefix="veronica-acq-v3-offline-") as temp:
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
        first = [{"path": "a", "type": "regular", "mode": 384, "bytes": 1,
                  "sha256": sha256_bytes(b"x")}]
        second = json.loads(json.dumps(first))
        assert sha256_bytes(canonical_json_bytes(first)) == sha256_bytes(canonical_json_bytes(second))
        second[0]["bytes"] = 2
        assert sha256_bytes(canonical_json_bytes(first)) != sha256_bytes(canonical_json_bytes(second))
        test_locks = json.loads(json.dumps(locks))
        test_locks["paths"]["root"] = str(base)
        (base / "logs").mkdir()
        signal_controller = _OfflineSignal()
        registry = CommandRegistry(test_locks, signal_controller, mode="offline-test")
        result = registry.run(["/usr/bin/true"], base,
                              {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
                              "private-supervisor-success", 10)
        registry.close()
        assert result["resource_claim"] == "observed-threshold-conformant"
        assert registry.terminal() and len(registry.entries) == 1
        assert registry.entries[0]["state"] == "verified-group-absent-and-supervisor-reaped"
        assert locks["process_budget"]["transitive_descendant_hard_cap"] is None
        assert locks["memory_budget"]["aggregate_rss_is_hard_cap"] is False
        assert locks["memory_budget"]["rlimit_as_used_for_acceptance"] is False
        identity = {"pid": 1, "ppid": 0, "pgid": 1, "sid": 1,
                    "status": 0, "birth_tvsec": 1, "birth_tvusec": 1}
        topology = StructuralTopology(test_locks)
        roles = ["terminal-receipt-supervisor", "inner-launcher", "acquisition-worker",
                 "worker-supervisor", "dual-resource-monitor"]
        for ordinal, role in enumerate(roles, 1):
            topology.register_control(ordinal, role, identity)
        try:
            topology.register_control(99, "verification-monitor", identity)
        except AcquisitionError:
            pass
        else:
            raise AssertionError("sixth concurrent control role accepted")
        topology.terminal(5)
        topology.register_external(100, "receipt-writer", identity)
        topology.register_external(101, "receipt-readback", identity)
        topology.release_external(100)
        try:
            topology.release_external(101)
        except AcquisitionError:
            pass
        else:
            raise AssertionError("two released external groups accepted")
        topology.terminal(101)
        topology.terminal(100)
        gap = StructuralEnvelope(test_locks, None, {})
        gap.last_sample = time.monotonic() - 1
        try:
            gap.sample("synthetic-missed-sample")
        except AcquisitionError:
            pass
        else:
            raise AssertionError("missed observational sample accepted")
        root_identity = {"pid": 10, "ppid": 1, "pgid": 10, "sid": 10,
                         "status": 0, "birth_tvsec": 1, "birth_tvusec": 10}
        terminal_identity = {"pid": 11, "ppid": 10, "pgid": 11, "sid": 11,
                             "status": 0, "birth_tvsec": 1, "birth_tvusec": 11}
        rogue_identity = {"pid": 12, "ppid": 10, "pgid": 12, "sid": 12,
                          "status": 0, "birth_tvsec": 1, "birth_tvusec": 12}

        class FakeObserver:
            def __init__(self, infos, rss):
                self.infos = {item["pid"]: item for item in infos}
                self.rss_values = rss

            def bsd(self, pid):
                return self.infos.get(pid)

            def all_pids(self):
                return sorted(self.infos)

            def group(self, pgid, sid):
                return [item for item in self.infos.values()
                        if item["pgid"] == pgid and item["sid"] == sid]

            def rss(self, pid):
                value = self.rss_values.get(pid)
                if value is None:
                    raise AcquisitionError("synthetic missing RSS")
                return value

        controls = {"root-controller": root_identity,
                    "terminal-receipt-supervisor": terminal_identity}
        try:
            _resource_observation(FakeObserver(
                [root_identity, terminal_identity, rogue_identity], {10: 1, 11: 1, 12: 1}),
                test_locks, controls, {}, {}, "synthetic-unknown", False)
        except AcquisitionError:
            pass
        else:
            raise AssertionError("observed unregistered identity accepted")
        try:
            _resource_observation(FakeObserver(
                [root_identity, terminal_identity], {10: 1}),
                test_locks, controls, {}, {}, "synthetic-missing-rss", False)
        except AcquisitionError:
            pass
        else:
            raise AssertionError("missing RSS sample accepted")
        try:
            _resource_observation(FakeObserver(
                [root_identity, terminal_identity],
                {10: test_locks["memory_budget"]["aggregate_rss_observation_threshold_bytes"],
                 11: 1}), test_locks, controls, {}, {}, "synthetic-rss-breach", False)
        except AcquisitionError:
            pass
        else:
            raise AssertionError("observed RSS threshold breach accepted")
        escaped_env = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                       "HTTP_PROXY": "http://127.0.0.1:1"}
        try:
            validate_internal_environment(test_locks, ["/usr/bin/true"], escaped_env,
                                          "offline-test")
        except AcquisitionError:
            pass
        else:
            raise AssertionError("network environment escape accepted")
    return {
        "tests": ["url-policy", "archive-paths", "no-replace-write", "tree-mutation",
                  "private-fork-supervisor", "structural-envelope", "observational-memory",
                  "hard-core-and-descriptor-limits", "six-role-five-concurrent-matrix",
                  "two-registered-one-released-receipt-state", "missed-sample-abort",
                  "unknown-identity-abort", "missing-rss-abort",
                  "observed-threshold-abort", "network-environment-escape"],
        "network": False, "install": False, "runtime": False,
    }


class _OfflineSignal:
    def __init__(self):
        self.abort_latch = False
        self.wake_read, self.wake_write = os.pipe()
        os.set_blocking(self.wake_read, False)
        os.set_blocking(self.wake_write, False)

    def check_abort(self):
        if self.abort_latch:
            raise AcquisitionError("offline abort")


def describe():
    locks = load_locks()
    return {
        "candidate_id": locks["candidate_id"],
        "state": locks["state"],
        "files": ["LOCKS.json", "acquire_toolchain.py", "verify_acquisition.py"],
        "modes": ["describe", "gate", "offline-self-test"],
        "execute_authorized": False,
    }


def parse_args(argv):
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--describe", action="store_true")
    modes.add_argument("--gate", action="store_true")
    modes.add_argument("--offline-self-test", action="store_true")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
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
        print("acquisition-candidate-v3: %s" % error, file=sys.stderr)
        sys.exit(1)
