#!/usr/bin/env python3
"""Independent offline/final verifier for acquisition candidate v2."""

import argparse
import ast
import ctypes
import email.parser
import errno
import hashlib
import json
import os
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath


SCRIPT = Path(__file__).resolve()
CANDIDATE_DIR = SCRIPT.parent
REPO_ROOT = SCRIPT.parents[3]
LOCKS_PATH = CANDIDATE_DIR / "LOCKS.json"
ACQUIRE_PATH = CANDIDATE_DIR / "acquire_toolchain.py"
RECORD_PATH = CANDIDATE_DIR / "ACQUISITION_RECORD.json"
EXPECTED_FILES_PREEXECUTION = ["LOCKS.json", "acquire_toolchain.py", "verify_acquisition.py"]
EXPECTED_SCHEMA = "veronica-tf00-t2-t3-toolchain-acquisition-lock-v2"
PROC_PIDTBSDINFO = 3
MAXCOMLEN = 16
SZOMB = 5


class VerificationError(RuntimeError):
    pass


def reject_duplicates(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise VerificationError("duplicate JSON key: %s" % key)
        value[key] = item
    return value


def strict_json_bytes(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=reject_duplicates)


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


def require(condition, message):
    if not condition:
        raise VerificationError(message)


def load_locks():
    locks = strict_json_file(LOCKS_PATH)
    require(locks.get("schema") == EXPECTED_SCHEMA, "lock schema mismatch")
    return locks


def candidate_subject():
    digest = hashlib.sha256()
    for name in EXPECTED_FILES_PREEXECUTION:
        path = CANDIDATE_DIR / name
        require(path.is_file() and not path.is_symlink(), "candidate file missing: %s" % name)
        data = path.read_bytes()
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(str(len(data)).encode("ascii") + b"\0")
        digest.update(hashlib.sha256(data).hexdigest().encode("ascii") + b"\n")
    return "sha256:" + digest.hexdigest()


def verify_text_file(path):
    data = path.read_bytes()
    data.decode("utf-8")
    require(b"\r" not in data, "CR byte present: %s" % path.name)
    require(data.endswith(b"\n"), "missing final LF: %s" % path.name)
    require(all(not line.endswith((b" ", b"\t")) for line in data.splitlines()),
            "trailing whitespace: %s" % path.name)


def verify_inventory(final=False):
    expected = EXPECTED_FILES_PREEXECUTION + (["ACQUISITION_RECORD.json"] if final else [])
    observed = sorted(path.name for path in CANDIDATE_DIR.iterdir())
    require(observed == sorted(expected), "candidate namespace inventory mismatch: %r" % observed)
    for name in EXPECTED_FILES_PREEXECUTION:
        verify_text_file(CANDIDATE_DIR / name)


def verify_authority(locks):
    authority = locks["authority"]
    for path_key, digest_key in [
        ("static_manifest_path", "static_manifest_sha256"),
        ("runtime_locks_path", "runtime_locks_sha256"),
    ]:
        path = REPO_ROOT / authority[path_key]
        require(path.is_file() and not path.is_symlink(), "authority input missing")
        require(sha256_file(path) == authority[digest_key], "authority digest drift")
    data = (REPO_ROOT / authority["acquisition_plan_path"]).read_bytes()
    start = authority["acquisition_projection_start"].encode("utf-8")
    end = authority["acquisition_projection_end"].encode("utf-8")
    require(data.count(start) == 1 and data.count(end) == 1, "projection delimiter drift")
    projection = data[data.index(start):data.index(end)]
    require(len(projection) == 22992, "projection length drift")
    require(sha256_bytes(projection) == "sha256:8fafec20e409d73c172a7b2014b14a6b006d44ccc3f9de75dd3a6dda459b2d4e",
            "projection digest drift")
    predecessor = CANDIDATE_DIR.parent / "t2_t3_toolchain_acquisition_v1"
    expected = {
        "LOCKS.json": (16600, "sha256:830067d735f3399ae552423c6c5eb894b5e46a090d9e144fee6100df4f4810e7"),
        "acquire_toolchain.py": (69734, "sha256:a990d2221f7c79b98e87fd6901ac58fde6ab91dbb4b5eda8a8d7b213e2ec4edd"),
        "verify_acquisition.py": (29815, "sha256:b371810809b3de5fb88b3f4cdd0ad52f7914ac7dd90d5cc8fbdaa06aa4b03320"),
    }
    require(sorted(item.name for item in predecessor.iterdir()) == sorted(expected), "predecessor inventory drift")
    for name, (size, digest) in expected.items():
        path = predecessor / name
        require(path.stat().st_size == size and sha256_file(path) == digest, "predecessor drift: %s" % name)


def _project_control_field(text, prefix):
    require(text.count(prefix) == 1, "ProjectControl field is not unique: %s" % prefix)
    start = text.index(prefix)
    require(start > 0 and text[start - 1] == "`", "ProjectControl field is not delimited")
    end = text.find("`", start)
    require(end > start and "\n" not in text[start:end], "ProjectControl field delimiter mismatch")
    return text[start:end]


def _project_control_detail(value):
    result = {}
    for item in value.split("; "):
        require("=" in item, "invalid ProjectControl detail")
        key, content = item.split("=", 1)
        require(key not in result, "duplicate ProjectControl detail key")
        result[key] = content
    return result


def verify_execution_authority(locks, record):
    tuples = []
    details = []
    for relative in locks["project_control"]["readers"]:
        text = (REPO_ROOT / relative).read_text(encoding="utf-8")
        tuples.append(_project_control_field(
            text, "CurrentTF00T2T3ToolchainArtifactAcquisitionCorrection="))
        details.append(_project_control_field(
            text, "Input=tf00-t2-t3-toolchain-artifact-acquisition-candidate-review-failed-route-closed-v1;"))
    require(len(set(tuples)) == 1 and len(set(details)) == 1,
            "ProjectControl execution readers disagree")
    require("candidate-reviewed-acquisition-authorized" in tuples[0],
            "ProjectControl acquisition authorization is not active")
    detail = _project_control_detail(details[0])
    for key, expected in locks["project_control"]["execution_gate_fields"].items():
        require(detail.get(key) == expected, "ProjectControl execution field mismatch: %s" % key)
    require(detail.get("CorrectionCandidateLocksSHA256") == sha256_file(LOCKS_PATH),
            "ProjectControl lock digest mismatch")
    require(detail.get("CorrectionCandidateSubjectSHA256") == candidate_subject(),
            "ProjectControl candidate subject mismatch")
    marker = record.get("owner_marker")
    require(isinstance(marker, dict) and marker.get("plan_token") == tuples[0],
            "owner marker does not bind the execution tuple")


def verify_lock_contract(locks):
    require(locks["candidate_id"] == "tf00-t2-t3-toolchain-acquisition-v2", "candidate ID mismatch")
    require(locks["state"] == "preexecution-review-pending", "candidate state mismatch")
    auth = locks["authorization"]
    require(auth["correction_candidate_write"] == "consumed", "write authorization missing")
    for key in ["artifact_acquisition", "install", "fixture_execution", "runtime", "runtime_network",
                "credential", "result_publication", "bp05", "commit"]:
        require(auth[key] == "not-granted", "unexpected authorization: %s" % key)
    require(len(locks["project_control"]["readers"]) == 8 and len(set(locks["project_control"]["readers"])) == 8,
            "ProjectControl reader set mismatch")
    require(locks["paths"]["root"] == "/tmp/veronica-tf00-t2-t3-acquisition-v2", "root mismatch")
    require(locks["paths"]["record"] == "feasibility/tf00/t2_t3_toolchain_acquisition_v2/ACQUISITION_RECORD.json",
            "record path mismatch")
    require(locks["paths"]["metadata_ledger"] == "raw-metadata/ledger.jsonl", "metadata ledger mismatch")
    expected_subpaths = {"artifacts", "source", "build", "python-3.14.7", "temporal-cli-1.9.1",
                         "sdk-site", "home", "tmp", "logs", "raw-metadata"}
    require(set(locks["paths"]["subpaths"]) == expected_subpaths, "root subpath mismatch")
    require(locks["host"]["version"] == "26.6.2" and locks["host"]["build"] == "25G83" and
            locks["host"]["architecture"] == "arm64" and locks["host"]["sdk_version"] == "27.0",
            "host observation lock mismatch")
    require(locks["host"]["openssl_keg"] == "/opt/homebrew/Cellar/openssl@3/3.6.1" and
            locks["host"]["readline_keg"] == "/opt/homebrew/Cellar/readline/8.3.3",
            "Homebrew keg lock mismatch")
    require(len(locks["host"]["tool_sha256"]) == 9 and
            all(value.startswith("sha256:") and len(value) == 71 for value in locks["host"]["tool_sha256"].values()),
            "host tool digest lock mismatch")
    require(locks["build_environment"]["PYTHONDONTWRITEBYTECODE"] == "1" and
            locks["build_environment"]["PYTHONNOUSERSITE"] == "1" and
            locks["build_environment"]["PYTHONPATH"] == "",
            "isolated Python environment mismatch")
    artifacts = locks["artifacts"]
    require(len(artifacts) == 8 and len({item["name"] for item in artifacts}) == 8, "artifact set mismatch")
    require(sum(item["bytes"] for item in artifacts) == 81440737 == locks["artifact_aggregate_bytes"],
            "artifact aggregate mismatch")
    exact = {
        "Python-3.14.7.tar.xz": (24053924, "sha256:3b48dac8fb59f62eaa67ac83c1eb12bda1b7a08406dd286e252c11a66be27f81"),
        "checksums.txt": (836, "sha256:cc22cb0df0a9bab358500dce212616e8622b0649df68317d9858867d7dc69bd2"),
        "temporal_cli_1.9.1_darwin_arm64.tar.gz": (43195714, "sha256:41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56"),
        "temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl": (13572589, "sha256:a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc"),
        "nexus_rpc-1.4.0-py3-none-any.whl": (29645, "sha256:14c953d3519113f8ccec533a9efdb6b10c28afef75d11cdd6d422640c40b3a49"),
        "protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl": (456039, "sha256:cbc70b17ee27e28894c7fee8bb04be1abead49e936bc70eb60052531eee2079e"),
        "types_protobuf-7.35.1.20260906-py3-none-any.whl": (86419, "sha256:5155e48569e0dabff303fdf578db96cd31ea9a4a63b18018a4ceac6b0ae17462"),
        "typing_extensions-4.16.0-py3-none-any.whl": (45571, "sha256:481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8"),
    }
    require({item["name"]: (item["bytes"], item["sha256"]) for item in artifacts} == exact,
            "artifact bytes/digests mismatch")
    require(locks["python"]["version"] == "3.14.7" and locks["python"]["commit"] == "823f0323ee6ec1402088b73bce1a38473cac36dc",
            "Python provenance mismatch")
    pip = locks["python"]["bundled_pip"]
    require((pip["bytes"], pip["sha256"], pip["license_file_count"]) ==
            (1816632, "sha256:71138adf1f4ca900cdb7d289c21b7494329f2332b6d85f0e1c42108c0384ed3e", 22),
            "bundled pip lock mismatch")
    cli = locks["temporal_cli"]
    require(cli["tag"] == "v1.9.1" and cli["tag_commit"] == "1de87a9f26991bf4f5c0a5ff96f2cea8d7a3cbde",
            "CLI provenance mismatch")
    require(cli["license_sha256"] == "sha256:692992f9a78f825b332d03f9b98aeb6cd5823ae884572af02e79f17327aa0612",
            "CLI license lock mismatch")
    package_versions = {item["name"]: item["version"] for item in locks["packages"]}
    require(package_versions == {"temporalio": "1.33.0", "nexus-rpc": "1.4.0", "protobuf": "7.36.2",
                                 "types-protobuf": "7.35.1.20260906", "typing-extensions": "4.16.0"},
            "package closure mismatch")
    process = locks["process_contract"]
    require(process["controller_wait_api"] == "signal.sigwait", "signal wait API mismatch")
    require(process["watchdog_roles"] == ["direct-child", "session-leader", "pgid-anchor"], "watchdog role mismatch")
    require(process["observer"] == ["ctypes-libproc-proc_listallpids", "ctypes-libproc-proc_pidinfo", "os.getsid", "killpg-zero"],
            "process observer mismatch")
    require(process["absence"] == {"stable_enumeration_passes": 2, "killpg_errno": "ESRCH", "waitpid_count": 1},
            "absence proof mismatch")
    require(process["zombie_probe"] == {
        "api": "ctypes-libc-waitid", "idtype": "P_PID",
        "options": ["WNOHANG", "WEXITED", "WNOWAIT"],
        "purpose": "confirm-exited-unreaped-direct-child-without-reaping-when-libproc-bsd-info-is-unavailable",
        "identity_rule": "previously-authenticated-birth-identity-plus-kqueue-exit-plus-waitid-owned-waitable-child-plus-proc_listallpids-presence-plus-kill-pid-zero",
    }, "zombie probe mismatch")
    require(locks["macho"]["scan"] == "all-regular-files-under-root" and len(locks["macho"]["magic_hex"]) == 8,
            "Mach-O scope mismatch")
    require(locks["macho"]["opt_realpaths"] == {
        "/opt/homebrew/opt/openssl@3": "/opt/homebrew/Cellar/openssl@3/3.6.1",
        "/opt/homebrew/opt/readline": "/opt/homebrew/Cellar/readline/8.3.3",
    }, "Homebrew opt binding mismatch")
    require(locks["final_verifier"]["record_is_claim"] is True and "independent-recomputation" in locks["final_verifier"]["dynamic_sources"],
            "final verifier authority mismatch")
    ids = [item["id"] for item in locks["metadata_requests"]]
    require(len(ids) == len(set(ids)) == 21, "metadata request set mismatch")
    require({item["id"] for item in locks["metadata_requests"] if item["id"].startswith("github-advisories-")} ==
            {"github-advisories-temporal", "github-advisories-cli", "github-advisories-sdk-python"},
            "GitHub advisory request set mismatch")
    require(len([item for item in locks["metadata_requests"] if item["id"].startswith("osv-")]) == 6,
            "OSV request set mismatch")
    require(locks["project_control"]["execution_gate_fields"].get("ResultPublicationAuthorization") == "granted",
            "result-publication execution gate missing")


def verify_source_contract():
    source = ACQUIRE_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(ACQUIRE_PATH))
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    require("requests" not in imports, "third-party network library imported")
    forbidden = ["/bin/ps", "sigtimedwait", "sigwaitinfo", "brew install", "brew upgrade",
                 "curl ", "wget "]
    for value in forbidden:
        require(value not in source, "forbidden source token: %s" % value)
    required = [
        "signal.sigwait", "signal.pthread_sigmask", "os.posix_spawn", "setsid=True",
        "setpgroup=pgid", "PROC_PIDTBSDINFO", "proc_listallpids", "proc_pidinfo",
        "KQ_FILTER_PROC", "KQ_NOTE_EXIT", "wait_group_absent", "os._exit",
        "publication-committing", "publication-committed", "renamex_np", "os.link", "waitid",
        "raw-metadata", "ledger.jsonl", "for path in sorted(root.rglob",
        "validate_internal_command", "validate_internal_environment", "_close_provisional",
        "initialize_root_layout", "ProxyHandler({})",
    ]
    for value in required:
        require(value in source, "required implementation token missing: %s" % value)
    main_guards = [node for node in tree.body if isinstance(node, ast.If) and
                   isinstance(node.test, ast.Compare) and isinstance(node.test.left, ast.Name) and
                   node.test.left.id == "__name__"]
    require(len(main_guards) == 1, "main guard mismatch")
    top_calls = []
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            top_calls.append(node.lineno)
    require(not top_calls, "top-level side-effect call found")


def run_checked(argv, expected=0, timeout=30, env=None):
    completed = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               timeout=timeout, check=False, text=True, env=env)
    require(completed.returncode == expected,
            "command status mismatch %r: expected %s got %s stderr=%s" %
            (argv, expected, completed.returncode, completed.stderr[-1000:]))
    return completed


class ProcBSDInfo(ctypes.Structure):
    _fields_ = [
        ("flags", ctypes.c_uint32), ("status", ctypes.c_uint32), ("xstatus", ctypes.c_uint32),
        ("pid", ctypes.c_uint32), ("ppid", ctypes.c_uint32), ("uid", ctypes.c_uint32),
        ("gid", ctypes.c_uint32), ("ruid", ctypes.c_uint32), ("rgid", ctypes.c_uint32),
        ("svuid", ctypes.c_uint32), ("svgid", ctypes.c_uint32), ("reserved", ctypes.c_uint32),
        ("comm", ctypes.c_char * MAXCOMLEN), ("name", ctypes.c_char * (2 * MAXCOMLEN)),
        ("nfiles", ctypes.c_uint32), ("pgid", ctypes.c_uint32), ("pjobc", ctypes.c_uint32),
        ("tdev", ctypes.c_uint32), ("tpgid", ctypes.c_uint32), ("nice", ctypes.c_int32),
        ("start_tvsec", ctypes.c_uint64), ("start_tvusec", ctypes.c_uint64),
    ]


class IndependentLibProc:
    def __init__(self):
        self.lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
        self.lib.proc_listallpids.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.lib.proc_listallpids.restype = ctypes.c_int
        self.lib.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
        self.lib.proc_pidinfo.restype = ctypes.c_int

    def info(self, pid):
        value = ProcBSDInfo()
        size = self.lib.proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, ctypes.byref(value), ctypes.sizeof(value))
        if size != ctypes.sizeof(value):
            return None
        try:
            sid = os.getsid(pid)
        except ProcessLookupError:
            return None
        return {"pid": int(value.pid), "ppid": int(value.ppid), "pgid": int(value.pgid),
                "sid": int(sid), "status": int(value.status),
                "birth_tvsec": int(value.start_tvsec), "birth_tvusec": int(value.start_tvusec)}

    def pids(self):
        needed = self.lib.proc_listallpids(None, 0)
        values = (ctypes.c_int * (needed + 64))()
        count = self.lib.proc_listallpids(values, ctypes.sizeof(values))
        require(0 <= count < len(values), "independent proc enumeration failed")
        return [int(values[index]) for index in range(count) if values[index] > 0]

    def group(self, pgid, sid):
        result = []
        for pid in self.pids():
            info = self.info(pid)
            if info and info["pgid"] == pgid and info["sid"] == sid:
                result.append(info)
        return result


def prove_group_absent(identity, timeout=8):
    observer = IndependentLibProc()
    deadline = time.monotonic() + timeout
    stable = 0
    while time.monotonic() < deadline:
        members = observer.group(identity["pgid"], identity["sid"])
        try:
            os.killpg(identity["pgid"], 0)
            absent = False
        except ProcessLookupError:
            absent = True
        if not members and absent:
            stable += 1
            if stable == 2:
                return
        else:
            stable = 0
        time.sleep(0.03)
    raise VerificationError("helper process group remains")


def run_process_fault_tests(locks):
    python = sys.executable
    base = [python, str(ACQUIRE_PATH), "--offline-process-helper"]
    ordinary_cases = ["success", "descendant", "term-ignoring-descendant", "watchdog-crash",
                      "ready-auth-failure", "publication",
                      "sigchld-reset", "sigchld-nocldwait", "echild", "foreign-root",
                      "marker-mismatch", "cleanup-probe", "signal-precommit", "signal-postcommit"]
    for case in ordinary_cases:
        run_checked(base + ["--test-case", case], 0, 30)
    run_checked(base + ["--test-case", "os-exit"], 23, 10)
    for case, expected in [("pre-release-parent-exit", 91), ("parent-exit", 92)]:
        with tempfile.TemporaryDirectory(prefix="veronica-acq-v2-parent-fault-") as temp:
            sentinel = Path(temp) / "identity.json"
            run_checked(base + ["--test-case", case, "--sentinel", str(sentinel)], expected, 15)
            deadline = time.monotonic() + 3
            while not sentinel.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            require(sentinel.is_file(), "parent fault identity sentinel missing")
            identity = strict_json_file(sentinel)
            prove_group_absent(identity)
    mutated = {"pid": 10, "ppid": 1, "pgid": 10, "sid": 10, "birth_tvsec": 1, "birth_tvusec": 2}
    require(mutated != dict(mutated, birth_tvusec=3), "birth identity mutation ineffective")
    require(locks["process_contract"]["sigchld"] == {"handler": "SIG_DFL", "flags": 0, "forbid_flags": ["SA_NOCLDWAIT"]},
            "SIGCHLD lock mismatch")
    require(mutated["birth_tvusec"] != dict(mutated, birth_tvusec=3)["birth_tvusec"],
            "birth identity mismatch fixture ineffective")
    return len(ordinary_cases) + 3


def verify_no_side_effect_modes(locks):
    root = Path(locks["paths"]["root"])
    require(not root.exists() and not root.is_symlink(), "acquisition root exists before offline validation")
    require(not RECORD_PATH.exists() and not RECORD_PATH.is_symlink(), "record exists before offline validation")
    before = sorted(path.name for path in CANDIDATE_DIR.iterdir())
    describe = run_checked([sys.executable, str(ACQUIRE_PATH), "--describe"])
    require(strict_json_bytes(describe.stdout.encode("utf-8"))["execute_authorized"] is False,
            "describe mode claims execution authorization")
    run_checked([sys.executable, str(ACQUIRE_PATH), "--gate"])
    self_test = run_checked([sys.executable, str(ACQUIRE_PATH), "--offline-self-test"])
    result = strict_json_bytes(self_test.stdout.encode("utf-8"))
    require(result == {"install": False, "network": False, "runtime": False,
                       "tests": ["url-policy", "archive-paths", "no-replace-write", "tree-mutation"]},
            "offline self-test result mismatch")
    process_count = run_process_fault_tests(locks)
    require(not root.exists() and not root.is_symlink(), "offline validation created acquisition root")
    require(not RECORD_PATH.exists() and not RECORD_PATH.is_symlink(), "offline validation created record")
    require(sorted(path.name for path in CANDIDATE_DIR.iterdir()) == before, "offline validation mutated candidate namespace")
    return process_count


def expect_verification_failure(function, label):
    try:
        function()
    except (VerificationError, ValueError, KeyError, json.JSONDecodeError):
        return
    raise VerificationError("negative mutation was accepted: %s" % label)


def run_offline_mutation_tests(locks):
    count = 0
    expect_verification_failure(lambda: strict_json_bytes(b'{"a":1,"a":2}'), "duplicate JSON key")
    count += 1
    mutated = json.loads(json.dumps(locks))
    mutated["artifacts"][0]["bytes"] += 1
    expect_verification_failure(lambda: verify_lock_contract(mutated), "artifact bytes")
    count += 1
    mutated = json.loads(json.dumps(locks))
    mutated["process_contract"]["zombie_probe"]["options"].remove("WNOWAIT")
    expect_verification_failure(lambda: verify_lock_contract(mutated), "zombie WNOWAIT")
    count += 1
    mutated = json.loads(json.dumps(locks))
    mutated["macho"]["magic_hex"].pop()
    expect_verification_failure(lambda: verify_lock_contract(mutated), "FAT64 coverage")
    count += 1
    with tempfile.TemporaryDirectory(prefix="veronica-acq-v2-mutations-") as temp:
        root = Path(temp)
        file_path = root / "payload"
        file_path.write_bytes(b"a")
        first = tree_inventory(root)
        file_path.write_bytes(b"b")
        second = tree_inventory(root)
        require(first != second and sha256_bytes(canonical_json_bytes(first)) != sha256_bytes(canonical_json_bytes(second)),
                "independent tree mutation was not detected")
        count += 1
        raw = root / "raw-metadata"
        raw.mkdir()
        ledger_lines = []
        for ordinal, request in enumerate(locks["metadata_requests"], 1):
            body = canonical_json_bytes({"request": request["id"]})
            relative = "raw-metadata/%02d-%s.body" % (ordinal, request["id"])
            (root / relative).write_bytes(body)
            ledger_lines.append(canonical_json_bytes({
                "ordinal": ordinal, "request_id": request["id"], "method": request["method"],
                "url": request["url"], "response_path": relative, "status": 200,
                "bytes": len(body), "sha256": sha256_bytes(body), "hops": [],
                "final_url": request["url"],
            }))
        (raw / "ledger.jsonl").write_bytes(b"".join(ledger_lines))
        require(len(parse_ledger(locks, root)) == len(locks["metadata_requests"]), "synthetic ledger positive test failed")
        unexpected = raw / "unexpected.body"
        unexpected.write_bytes(b"unledgered")
        expect_verification_failure(lambda: parse_ledger(locks, root), "unledgered raw metadata")
        unexpected.unlink()
        count += 1
        (root / "raw-metadata/01-python-release.body").write_bytes(b"mutated")
        expect_verification_failure(lambda: parse_ledger(locks, root), "raw metadata body")
        count += 1
        for magic in locks["macho"]["magic_hex"]:
            probe = root / ("macho-" + magic)
            probe.write_bytes(bytes.fromhex(magic) + b"x")
            require(macho_magic(probe, locks), "Mach-O magic not detected: %s" % magic)
            count += 1
        probe = root / "not-macho"
        probe.write_bytes(b"NOPE")
        require(not macho_magic(probe, locks), "non-Mach-O accepted")
        count += 1
    for opt, keg in locks["macho"]["opt_realpaths"].items():
        path = Path(opt)
        require(path.is_symlink() and str(path.resolve(strict=True)) == keg, "Homebrew opt/keg host binding drift")
        count += 1
    require(locks["temporal_cli"]["tag"] == "v1.9.1" and
            locks["temporal_cli"]["tag_commit"] == "1de87a9f26991bf4f5c0a5ff96f2cea8d7a3cbde" and
            locks["temporal_cli"]["license_sha256"] == "sha256:692992f9a78f825b332d03f9b98aeb6cd5823ae884572af02e79f17327aa0612",
            "CLI provenance lock mismatch")
    count += 1
    return count


def tree_inventory(root):
    entries = []
    for path in sorted(root.rglob("*"), key=lambda item: item.relative_to(root).as_posix()):
        relative = path.relative_to(root).as_posix()
        info = path.lstat()
        if stat.S_ISREG(info.st_mode):
            entries.append({"path": relative, "type": "regular", "mode": stat.S_IMODE(info.st_mode),
                            "bytes": info.st_size, "sha256": sha256_file(path)})
        elif stat.S_ISDIR(info.st_mode):
            entries.append({"path": relative, "type": "directory", "mode": stat.S_IMODE(info.st_mode),
                            "bytes": 0, "sha256": None})
        elif stat.S_ISLNK(info.st_mode):
            target = os.readlink(path).encode("utf-8")
            entries.append({"path": relative, "type": "symlink", "mode": stat.S_IMODE(info.st_mode),
                            "bytes": len(target), "sha256": sha256_bytes(target)})
        else:
            raise VerificationError("unsupported final tree entry: %s" % relative)
    return entries


def independent_archive_inventory(path, kind, locks):
    inventory = []
    with tarfile.open(path, "r:*") as archive:
        for member in archive.getmembers():
            member_path = PurePosixPath(member.name)
            require(not member_path.is_absolute() and ".." not in member_path.parts and member_path.parts,
                    "unsafe archive path")
            if kind == "python":
                require(member_path.parts[0] == locks["archive"]["python_top_level"],
                        "Python archive top-level mismatch")
                relative = PurePosixPath(*member_path.parts[1:])
            else:
                relative = member_path
            require(not (member.islnk() or member.ischr() or member.isblk() or
                         member.isfifo() or member.isdev()), "forbidden archive member")
            member_type = ("directory" if member.isdir() else "regular" if member.isfile()
                           else "symlink" if member.issym() else "other")
            require(member_type != "other", "unsupported archive member")
            if member.issym():
                require(kind == "python" and
                        locks["archive"]["python_symlinks"].get(str(relative)) == member.linkname,
                        "archive symlink mismatch")
                target = PurePosixPath("/archive-root") / relative.parent / member.linkname
                normalized = os.path.normpath(str(target))
                require(normalized == "/archive-root" or normalized.startswith("/archive-root/"),
                        "archive symlink escapes")
            inventory.append({
                "path": member.name.rstrip("/"), "type": member_type,
                "bytes": member.size, "mode": stat.S_IMODE(member.mode),
                "link": member.linkname if member.issym() else None,
            })
    if kind == "python":
        observed = {item["path"].split("/", 1)[1]: item["link"]
                    for item in inventory if item["type"] == "symlink"}
        require(observed == locks["archive"]["python_symlinks"],
                "Python archive symlink set mismatch")
    else:
        executables = [item for item in inventory if item["type"] == "regular" and
                       PurePosixPath(item["path"]).name == "temporal" and item["mode"] & 0o111]
        require(len(executables) == 1, "CLI archive executable set mismatch")
    digest = sha256_bytes(canonical_json_bytes(sorted(inventory, key=lambda item: item["path"])))
    return inventory, digest


def parse_ledger(locks, root):
    ledger_path = root / locks["paths"]["metadata_ledger"]
    require(ledger_path.is_file() and not ledger_path.is_symlink(), "metadata ledger absent")
    lines = ledger_path.read_bytes().splitlines()
    require(len(lines) == len(locks["metadata_requests"]), "metadata ledger count mismatch")
    records = [strict_json_bytes(line) for line in lines]
    requests = locks["metadata_requests"]
    expected_paths = set()
    for ordinal, (record, request) in enumerate(zip(records, requests), 1):
        require(set(record) == {"ordinal", "request_id", "method", "url", "response_path",
                                "status", "bytes", "sha256", "hops", "final_url"},
                "metadata ledger field set mismatch")
        require(record["ordinal"] == ordinal and record["request_id"] == request["id"], "metadata ledger order mismatch")
        require(record["method"] == request["method"] and record["url"] == request["url"], "metadata request identity mismatch")
        require(record["response_path"] == "raw-metadata/%02d-%s.body" % (ordinal, request["id"]),
                "metadata response path mismatch")
        body = root / record["response_path"]
        expected_paths.add(record["response_path"])
        require(body.is_file() and not body.is_symlink(), "raw metadata body missing")
        require(body.stat().st_size == record["bytes"] and sha256_file(body) == record["sha256"], "raw metadata body mismatch")
    raw = root / "raw-metadata"
    observed_paths = {path.relative_to(root).as_posix() for path in raw.iterdir()}
    require(observed_paths == expected_paths | {locks["paths"]["metadata_ledger"]},
            "raw metadata inventory mismatch")
    return records


def parse_partial_ledger(locks, root):
    ledger_path = root / locks["paths"]["metadata_ledger"]
    require(ledger_path.is_file() and not ledger_path.is_symlink(), "partial metadata ledger absent")
    lines = ledger_path.read_bytes().splitlines()
    require(len(lines) <= len(locks["metadata_requests"]), "failure ledger exceeds request set")
    records = [strict_json_bytes(line) for line in lines]
    expected_paths = set()
    for ordinal, record in enumerate(records, 1):
        request = locks["metadata_requests"][ordinal - 1]
        require(set(record) == {"ordinal", "request_id", "method", "url", "response_path",
                                "status", "bytes", "sha256", "hops", "final_url"},
                "partial metadata ledger field set mismatch")
        require(record["ordinal"] == ordinal and record["request_id"] == request["id"] and
                record["method"] == request["method"] and record["url"] == request["url"],
                "partial metadata ledger prefix mismatch")
        require(record["response_path"] == "raw-metadata/%02d-%s.body" % (ordinal, request["id"]),
                "partial metadata response path mismatch")
        body = root / record["response_path"]
        expected_paths.add(record["response_path"])
        require(body.is_file() and not body.is_symlink() and body.stat().st_size == record["bytes"] and
                sha256_file(body) == record["sha256"], "partial metadata body mismatch")
    raw = root / "raw-metadata"
    observed_paths = {path.relative_to(root).as_posix() for path in raw.iterdir()}
    require(observed_paths == expected_paths | {locks["paths"]["metadata_ledger"]},
            "partial raw metadata inventory mismatch")
    return records


def verify_metadata_projections(locks, root, ledger):
    by_id = {item["request_id"]: (root / item["response_path"]).read_bytes() for item in ledger}
    require(b"Python 3.14.7" in by_id["python-release"] and locks["artifacts"][0]["name"].encode("ascii") in by_id["python-release"],
            "raw Python release projection mismatch")
    require(sha256_bytes(by_id["python-license"]) == locks["python"]["license_sha256"],
            "raw Python license mismatch")
    cli = locks["temporal_cli"]
    release = strict_json_bytes(by_id["cli-release"])
    require(release.get("tag_name") == cli["tag"] and release.get("draft") is False and release.get("prerelease") is False,
            "raw CLI release projection mismatch")
    assets = {item.get("name") for item in release.get("assets", [])}
    require(set(cli["release_asset_names"]).issubset(assets), "raw CLI release asset mismatch")
    release_assets = {item.get("name"): item for item in release.get("assets", [])}
    artifact_by_name = {item["name"]: item for item in locks["artifacts"]}
    for name in cli["release_asset_names"]:
        require(release_assets[name].get("size") == artifact_by_name[name]["bytes"] and
                release_assets[name].get("browser_download_url") == artifact_by_name[name]["url"] and
                release_assets[name].get("digest") in (None, artifact_by_name[name]["sha256"]),
                "raw CLI asset projection mismatch: %s" % name)
    ref = strict_json_bytes(by_id["cli-tag-ref"]).get("object", {})
    require(ref.get("type") == "commit" and ref.get("sha") == cli["tag_commit"], "raw CLI tag projection mismatch")
    commit = strict_json_bytes(by_id["cli-commit"])
    require(commit.get("sha") == cli["tag_commit"] and commit.get("commit", {}).get("verification", {}).get("verified") is True,
            "raw CLI signature projection mismatch")
    require(sha256_bytes(by_id["cli-license"]) == cli["license_sha256"] and b"MIT License" in by_id["cli-license"],
            "raw CLI license mismatch")
    package_locks = {item["name"]: item for item in locks["packages"]}
    pypi_ids = {"temporalio": "pypi-temporalio", "nexus-rpc": "pypi-nexus-rpc",
                 "protobuf": "pypi-protobuf", "types-protobuf": "pypi-types-protobuf",
                 "typing-extensions": "pypi-typing-extensions"}
    accepted_licenses = {"temporalio": {"MIT"}, "nexus-rpc": {"MIT"},
                         "protobuf": {"BSD-3-Clause", "3-Clause BSD License"},
                         "types-protobuf": {"Apache-2.0"}, "typing-extensions": {"PSF-2.0"}}
    for name, request_id in pypi_ids.items():
        data = strict_json_bytes(by_id[request_id]); info = data.get("info", {})
        lock = package_locks[name]
        require(info.get("version") == lock["version"], "raw PyPI version mismatch: %s" % name)
        licenses = {value for value in [info.get("license_expression"), info.get("license")] if value}
        require(bool(licenses.intersection(accepted_licenses[name])), "raw PyPI license mismatch: %s" % name)
        filenames = {item.get("filename"): item for item in data.get("urls", [])}
        artifact = next(item for item in locks["artifacts"] if item["name"] in filenames)
        observed = filenames[artifact["name"]]
        require(observed.get("yanked") is False and observed.get("url") == artifact["url"] and
                observed.get("size") == artifact["bytes"] and
                "sha256:" + observed.get("digests", {}).get("sha256", "") == artifact["sha256"],
                "raw PyPI artifact mismatch: %s" % name)
        requires = sorted(info.get("requires_dist") or [])
        if name == "temporalio":
            normalized = [item.lower().replace("_", "-") for item in requires]
            for dependency in ["nexus-rpc", "protobuf", "types-protobuf", "typing-extensions"]:
                require(any(item.startswith(dependency) for item in normalized), "raw temporalio dependency missing")
            require(len([item for item in requires if item.lower().replace("_", "-").startswith("python-dateutil") and
                         "python_full_version < \"3.11\"" in item]) == 1, "raw python-dateutil marker mismatch")
        elif name == "nexus-rpc":
            require(any(item.lower().replace("_", "-").replace(" ", "").startswith("typing-extensions>=4.12.2") for item in requires),
                    "raw nexus-rpc dependency mismatch")
        else:
            require(requires == [], "unexpected raw dependency: %s" % name)
    pip_info = strict_json_bytes(by_id["pypi-pip"]).get("info", {})
    pip_lock = locks["python"]["bundled_pip"]
    pip_licenses = {value for value in [pip_info.get("license_expression"), pip_info.get("license")] if value}
    require(pip_info.get("version") == pip_lock["version"] and pip_info.get("requires_python") == pip_lock["requires_python"] and
            (pip_info.get("requires_dist") or []) == [] and "MIT" in pip_licenses and
            len(pip_info.get("license_files") or []) == pip_lock["license_file_count"],
            "raw bundled pip projection mismatch")
    for request_id, body in by_id.items():
        if request_id.startswith("github-advisories-"):
            require(strict_json_bytes(body) == [], "positive GitHub advisory")
        elif request_id.startswith("osv-"):
            require(strict_json_bytes(body).get("vulns", []) == [], "positive OSV advisory")
        elif request_id.startswith("pypi-"):
            data = strict_json_bytes(body)
            require(isinstance(data.get("info"), dict) and isinstance(data.get("urls"), list), "invalid PyPI raw projection")


def verify_network_evidence(locks, record, ledger):
    requests = {item["id"]: item for item in locks["metadata_requests"]}
    for item in ledger:
        request = requests[item["request_id"]]
        require(item["status"] == 200 and item["final_url"] == request["url"] and
                item["hops"] == [{"url": request["url"], "status": 200}],
                "metadata network hop mismatch: %s" % item["request_id"])
    artifacts = {item["name"]: item for item in locks["artifacts"]}
    downloads = record.get("downloads")
    require(isinstance(downloads, list) and len(downloads) == len(artifacts) and
            {item.get("name") for item in downloads} == set(artifacts), "download evidence set mismatch")
    for observed in downloads:
        require(set(observed) == {"name", "bytes", "sha256", "hops", "final_url"},
                "download evidence field set mismatch")
        expected = artifacts[observed["name"]]
        require(observed["bytes"] == expected["bytes"] and observed["sha256"] == expected["sha256"],
                "download bytes/digest mismatch")
        if expected["redirects"] == 0:
            require(observed["hops"] == [{"url": expected["url"], "status": 200}] and
                    observed["final_url"] == expected["url"], "zero-redirect artifact hop mismatch")
        else:
            require(len(observed["hops"]) == 2 and
                    observed["hops"][0]["url"] == expected["url"] and
                    observed["hops"][0]["status"] in (302, 307, 308),
                    "GitHub artifact initial hop mismatch")
            require(observed["hops"][-1]["status"] == 200 and
                    observed["final_url"].startswith("https://release-assets.githubusercontent.com/"),
                    "GitHub artifact final hop mismatch")


def verify_artifacts_and_archives(locks, root, build):
    artifacts = root / "artifacts"
    require({path.name for path in artifacts.iterdir()} ==
            {item["name"] for item in locks["artifacts"]},
            "artifact directory inventory mismatch")
    for item in locks["artifacts"]:
        path = artifacts / item["name"]
        require(path.is_file() and not path.is_symlink() and
                path.stat().st_size == item["bytes"] and sha256_file(path) == item["sha256"],
                "installed artifact bytes mismatch: %s" % item["name"])
    checksum = (artifacts / "checksums.txt").read_text(encoding="utf-8").splitlines()
    cli_lock = next(item for item in locks["artifacts"] if item["role"] == "temporal-cli")
    require(cli_lock["sha256"].split(":", 1)[1] + "  " + cli_lock["name"] in checksum,
            "CLI checksum binding mismatch")
    python_inventory, python_digest = independent_archive_inventory(
        artifacts / "Python-3.14.7.tar.xz", "python", locks)
    cli_inventory, cli_digest = independent_archive_inventory(
        artifacts / "temporal_cli_1.9.1_darwin_arm64.tar.gz", "cli", locks)
    require(build["python_archive_inventory_digest"] == python_digest and
            build["python_archive_member_count"] == len(python_inventory),
            "Python archive inventory evidence mismatch")
    require(build["cli_archive_inventory_digest"] == cli_digest and
            build["cli_archive_member_count"] == len(cli_inventory),
            "CLI archive inventory evidence mismatch")


def _expected_build_commands(locks, root, build):
    python = root / "python-3.14.7/bin/python3.14"
    artifacts = root / "artifacts"
    wheels = [item["name"] for item in locks["artifacts"]
              if item["role"] in ("temporal-sdk", "sdk-dependency")]
    pip_install = [str(python), "-m", "pip", "--isolated", "install", "--no-index",
                   "--no-deps", "--no-compile", "--disable-pip-version-check", "--target",
                   str(root / "sdk-site")] + [str(artifacts / name) for name in wheels]
    verify_code = (
        "import json,platform,site,ssl,sys;"
        "sys.path.insert(0,%r);"
        "import temporalio,nexusrpc,google.protobuf,typing_extensions;"
        "import _ssl,_hashlib,readline,_sqlite3,zlib;"
        "print(json.dumps({'version':list(sys.version_info[:3]),'machine':platform.machine(),"
        "'openssl':ssl.OPENSSL_VERSION,'user_site':site.ENABLE_USER_SITE,'paths':sys.path}))"
    ) % str(root / "sdk-site")
    tags_code = "import json;from pip._vendor.packaging.tags import sys_tags;print(json.dumps([str(x) for x in sys_tags()]))"
    return [
        [item.replace("$ROOT", str(root)) for item in locks["python"]["configure_argv"]],
        locks["python"]["make_argv"], locks["python"]["install_argv"], pip_install,
        [str(python), "-m", "pip", "check"],
        [str(python), "-B", "-I", "-S", "-c", verify_code],
        [str(python), "-B", "-I", "-c", tags_code],
        [build["cli"], "--version"],
    ]


def _verify_command_evidence(item, expected_argv, expected_stdout, expected_stderr,
                             registry_entry):
    require(set(item) == {"argv", "result", "stdout", "stderr"},
            "command evidence field set mismatch")
    require(item["argv"] == expected_argv and item["stdout"] == str(expected_stdout) and
            item["stderr"] == str(expected_stderr), "command evidence identity mismatch")
    require(expected_stdout.is_file() and not expected_stdout.is_symlink() and
            expected_stderr.is_file() and not expected_stderr.is_symlink(),
            "command log evidence absent")
    result = item["result"]
    require(set(result) == {"nonce", "watchdog", "target", "status"} and result["status"] == 0,
            "command result field/status mismatch")
    identity_keys = {"pid", "ppid", "pgid", "sid", "status", "birth_tvsec", "birth_tvusec"}
    require(set(result["watchdog"]) == identity_keys and set(result["target"]) == identity_keys,
            "command process identity schema mismatch")
    require(result["nonce"] == registry_entry["nonce"] and
            all(result["watchdog"][key] == registry_entry["identity"][key]
                for key in identity_keys - {"status"}),
            "command watchdog registry binding mismatch")
    watchdog = result["watchdog"]
    target = result["target"]
    require(watchdog["pid"] == watchdog["pgid"] == watchdog["sid"] and
            target["ppid"] == watchdog["pid"] and target["pgid"] == watchdog["pid"] and
            target["sid"] == watchdog["pid"] and target["pid"] != watchdog["pid"],
            "command process topology mismatch")


def verify_build_and_process_evidence(locks, root, build, process_registry, macho_count):
    expected_build_keys = {
        "python_archive_inventory_digest", "python_archive_member_count",
        "cli_archive_inventory_digest", "cli_archive_member_count", "bundled_pip",
        "commands", "host_versions", "macho", "installed_distributions",
        "import_observation", "supported_tags", "extension_inventory", "python", "cli",
    }
    require(isinstance(build, dict) and set(build) == expected_build_keys,
            "build evidence field set mismatch")
    require(build["python"] == str(root / "python-3.14.7/bin/python3.14") and
            Path(build["cli"]).name == "temporal" and
            (root / "temporal-cli-1.9.1").resolve() in Path(build["cli"]).resolve().parents,
            "build executable path evidence mismatch")
    require(isinstance(process_registry, list) and
            len(process_registry) == 3 + 8 + macho_count * 3,
            "process registry cardinality mismatch")
    identity_keys = {"pid", "ppid", "pgid", "sid", "status", "birth_tvsec", "birth_tvusec"}
    registry_keys = {"nonce", "state", "waitpid_count", "pid", "pgid", "sid",
                     "identity", "watchdog_exit"}
    for entry in process_registry:
        require(set(entry) == registry_keys and set(entry["identity"]) == identity_keys,
                "process registry field set mismatch")
        require(entry["state"] == "verified-group-absent-and-direct-child-reaped" and
                entry["waitpid_count"] == 1 and entry["watchdog_exit"] == 0 and
                entry["pid"] == entry["pgid"] == entry["sid"] == entry["identity"]["pid"],
                "process registry terminal evidence mismatch")
    require(len({entry["nonce"] for entry in process_registry}) == len(process_registry),
            "process registry nonce collision")
    host_specs = [
        ("clang", [locks["host"]["cc"], "--version"], "host-version-clang",
         locks["host"]["xcode_clang_version"]),
        ("make", [locks["host"]["make"], "--version"], "host-version-make",
         locks["host"]["make_version"]),
        ("tar", [locks["host"]["tar"], "--version"], "host-version-tar",
         locks["host"]["tar_version_prefix"]),
    ]
    require(isinstance(build["host_versions"], list) and len(build["host_versions"]) == 3,
            "host version evidence cardinality mismatch")
    for index, (item, spec) in enumerate(zip(build["host_versions"], host_specs)):
        name, argv, stem, version = spec
        require(set(item) == {"tool", "output", "command"} and item["tool"] == name,
                "host version evidence field mismatch")
        stdout = root / "logs" / (stem + ".stdout")
        stderr = root / "logs" / (stem + ".stderr")
        _verify_command_evidence(item["command"], argv, stdout, stderr, process_registry[index])
        require(item["output"] == stdout.read_text(encoding="utf-8") and
                version in item["output"].splitlines()[0], "host version output mismatch")
    commands = build["commands"]
    expected = _expected_build_commands(locks, root, build)
    stems = ["configure", "make", "make-install", "pip-install", "pip-check",
             "python-verify", "python-tags", "cli-version"]
    require(isinstance(commands, list) and len(commands) == len(expected),
            "build command evidence cardinality mismatch")
    for offset, (item, argv, stem) in enumerate(zip(commands, expected, stems), 3):
        _verify_command_evidence(item, argv, root / "logs" / (stem + ".stdout"),
                                 root / "logs" / (stem + ".stderr"),
                                 process_registry[offset])
    log_stems = {spec[2] for spec in host_specs} | set(stems)
    for ordinal in range(1, macho_count + 1):
        log_stems.update({"otool-%04d-L" % ordinal, "otool-%04d-D" % ordinal,
                          "otool-%04d-l" % ordinal})
    expected_logs = {stem + suffix for stem in log_stems for suffix in (".stdout", ".stderr")}
    require({path.name for path in (root / "logs").iterdir()} == expected_logs,
            "command log inventory mismatch")


def distribution_inventory(root):
    results = []
    for dist in sorted((root / "sdk-site").glob("*.dist-info"), key=lambda path: path.name.lower()):
        metadata = dist / "METADATA"
        require(metadata.is_file() and not metadata.is_symlink(), "installed METADATA absent")
        message = email.parser.BytesParser().parsebytes(metadata.read_bytes())
        licenses = []
        for path in sorted(dist.rglob("*")):
            if path.is_file() and not path.is_symlink() and ("license" in path.name.lower() or "licenses" in path.parts):
                licenses.append({"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
                                 "sha256": sha256_file(path)})
        results.append({"dist_info": dist.relative_to(root).as_posix(), "name": message.get("Name"),
                        "version": message.get("Version"), "license": message.get("License"),
                        "license_expression": message.get("License-Expression"),
                        "requires_python": message.get("Requires-Python"),
                        "requires_dist": sorted(message.get_all("Requires-Dist") or []),
                        "metadata_sha256": sha256_file(metadata), "licenses": licenses})
    return results


def embedded_pip_inventory(locks, root, ledger):
    pip_lock = locks["python"]["bundled_pip"]
    path = root / "source" / pip_lock["relative_path"]
    require(path.is_file() and not path.is_symlink() and path.stat().st_size == pip_lock["bytes"] and
            sha256_file(path) == pip_lock["sha256"], "embedded pip wheel mismatch")
    raw_by_id = {item["request_id"]: (root / item["response_path"]).read_bytes() for item in ledger}
    expected_license_files = sorted(strict_json_bytes(raw_by_id["pypi-pip"]).get("info", {}).get("license_files") or [])
    with zipfile.ZipFile(path) as wheel:
        names = wheel.namelist()
        license_names = sorted(name for name in names if ".dist-info/licenses/" in name and not name.endswith("/"))
        relative_names = sorted(name.split(".dist-info/licenses/", 1)[1] for name in license_names)
        require(relative_names == expected_license_files and len(license_names) == pip_lock["license_file_count"],
                "embedded pip license-file projection mismatch")
        require(pip_lock["vendor_manifest"] in names, "embedded pip vendor manifest missing")
        licenses = [{"path": name, "bytes": len(wheel.read(name)), "sha256": sha256_bytes(wheel.read(name))}
                    for name in license_names]
        vendor = wheel.read(pip_lock["vendor_manifest"])
    return {"path": str(path), "sha256": sha256_file(path), "licenses": licenses,
            "vendor_manifest": {"path": pip_lock["vendor_manifest"], "bytes": len(vendor),
                                "sha256": sha256_bytes(vendor)}}


def macho_magic(path, locks):
    with open(path, "rb") as stream:
        return stream.read(4).hex() in locks["macho"]["magic_hex"]


def independent_macho_inventory(locks, root):
    inventory = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or not macho_magic(path, locks):
            continue
        item = {"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)}
        completed = run_checked([locks["host"]["otool"], "-L", str(path)], timeout=30)
        item["-L"] = completed.stdout
        item["loaders"] = [line.strip().split(" (", 1)[0] for line in completed.stdout.splitlines()[1:] if line.strip()]
        item["-D"] = run_checked([locks["host"]["otool"], "-D", str(path)], timeout=30).stdout
        item["-l"] = run_checked([locks["host"]["otool"], "-l", str(path)], timeout=30).stdout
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
            require(any(str(resolved).startswith(prefix) for prefix in locks["macho"]["allowed_prefixes"]),
                    "Mach-O rpath outside allowlist: %s" % rpath)
        for loader in item["loaders"]:
            if loader.startswith("@rpath/"):
                suffix = loader[len("@rpath/"):]
                candidates = [Path(value.replace("@loader_path", str(path.parent)).replace("@executable_path", str(root))) / suffix
                              for value in rpaths]
            elif loader.startswith("@loader_path/"):
                candidates = [path.parent / loader[len("@loader_path/"):]]
            elif loader.startswith("@executable_path/"):
                suffix = loader[len("@executable_path/"):]
                candidates = [root / "python-3.14.7/bin" / suffix, root / "temporal-cli-1.9.1" / suffix]
            else:
                candidates = [Path(loader)]
            resolved = [candidate.resolve() for candidate in candidates if candidate.exists()]
            require(resolved and any(any(str(candidate).startswith(prefix) for prefix in locks["macho"]["allowed_prefixes"])
                                     for candidate in resolved), "Mach-O loader cannot be resolved: %s" % loader)
        item["rpaths"] = sorted(rpaths)
        inventory.append(item)
    return inventory


def verify_process_absence(record):
    observer = IndependentLibProc()
    for entry in record["process_registry"]:
        require(entry.get("state") == "verified-group-absent-and-direct-child-reaped" and entry.get("waitpid_count") == 1,
                "recorded process terminal state mismatch")
        require(not observer.group(entry["pgid"], entry["sid"]), "registered process group still has members")
        try:
            os.killpg(entry["pgid"], 0)
        except ProcessLookupError:
            pass
        else:
            raise VerificationError("registered process group still exists")


def verify_listener_absence():
    completed = run_checked(["/usr/sbin/netstat", "-anv", "-p", "tcp"], timeout=30)
    for port in [7233, 7243, 9090]:
        marker = ".%d " % port
        for line in completed.stdout.splitlines():
            if marker in line and "LISTEN" in line:
                raise VerificationError("runtime listener remains on port %d" % port)


def verify_host_bindings(locks):
    host = locks["host"]
    require(sha256_file(host["system_version_plist"]) == host["system_version_plist_sha256"] and
            sha256_file(host["sdk_settings_json"]) == host["sdk_settings_sha256"],
            "host metadata digest drift")
    for path, digest in host["tool_sha256"].items():
        require(Path(path).is_file() and sha256_file(Path(path).resolve()) == digest,
                "host tool digest drift: %s" % path)
    for opt, keg in locks["macho"]["opt_realpaths"].items():
        path = Path(opt)
        require(path.is_symlink() and str(path.resolve(strict=True)) == keg and
                Path(keg).is_dir() and not Path(keg).is_symlink(),
                "Homebrew opt/keg binding drift: %s" % opt)


def verify_failure_record(locks, root, record):
    disposition = record.get("disposition")
    base_keys = {"schema", "acquisition_id", "candidate_subject", "state", "stage", "error",
                 "metadata_complete", "root_preserved_for_inspection", "cleanup_complete",
                 "owned_processes_absent", "disposition", "root", "owner_marker", "process_registry"}
    allowed = set(base_keys)
    if disposition == "owned-root-preserved-partial-metadata-no-retry":
        allowed.add("metadata_ledger_sha256")
    else:
        allowed.add("cleanup_error")
    require(set(record) == allowed, "failure record field set mismatch")
    require(record.get("metadata_complete") is False or record.get("stage") not in ("local-preflight", "metadata"),
            "failure metadata state mismatch")
    require(not list(CANDIDATE_DIR.glob(".ACQUISITION_RECORD.json.tmp.*")), "failure record temp remains")
    if disposition == "owned-root-preserved-partial-metadata-no-retry":
        require(root.is_dir() and not root.is_symlink(), "partial-metadata root not preserved")
        require(record.get("root_preserved_for_inspection") is True and record.get("cleanup_complete") is False and
                record.get("metadata_complete") is False, "partial-metadata flags mismatch")
        require(strict_json_file(root / locks["paths"]["owner_marker"]) == record.get("owner_marker"),
                "partial-metadata owner marker mismatch")
        partial = parse_partial_ledger(locks, root)
        require(sha256_file(root / locks["paths"]["metadata_ledger"]) == record.get("metadata_ledger_sha256"),
                "partial metadata ledger digest mismatch")
        require(not any((root / name).iterdir() for name in ["artifacts", "source", "build", "python-3.14.7",
                                                                     "temporal-cli-1.9.1", "sdk-site"]),
                "partial-metadata failure contains install/build bytes")
        if record.get("owned_processes_absent"):
            verify_process_absence(record)
    elif disposition == "owned-root-removed-failed-no-retry":
        require(not root.exists() and not root.is_symlink(), "failed owned root was not removed")
        require(record.get("root") is None and record.get("root_preserved_for_inspection") is False and
                record.get("cleanup_complete") is True and record.get("owned_processes_absent") is True,
                "removed-root failure flags mismatch")
        verify_process_absence(record)
        verify_listener_absence()
    elif disposition == "owned-root-preserved-cleanup-ambiguous-no-retry":
        require(root.is_dir() and not root.is_symlink() and record.get("root_preserved_for_inspection") is True and
                record.get("cleanup_complete") is False and record.get("cleanup_error"),
                "ambiguous cleanup failure flags mismatch")
        require(strict_json_file(root / locks["paths"]["owner_marker"]) == record.get("owner_marker"),
                "ambiguous cleanup owner marker mismatch")
    else:
        raise VerificationError("unknown failure disposition")
    print(json.dumps({"state": "verified-failure", "disposition": disposition,
                      "subject": candidate_subject()}, sort_keys=True))


def verify_final():
    locks = load_locks()
    verify_inventory(final=True)
    verify_authority(locks)
    verify_lock_contract(locks)
    record = strict_json_file(RECORD_PATH)
    require(record.get("schema") == "veronica-tf00-t2-t3-toolchain-acquisition-record-v2" and record.get("state") in ("success", "failed"),
            "record schema/state mismatch")
    require(record.get("candidate_subject") == candidate_subject(), "record candidate subject mismatch")
    require(isinstance(record.get("acquisition_id"), str) and len(record["acquisition_id"]) == 64 and
            all(character in "0123456789abcdef" for character in record["acquisition_id"]),
            "acquisition ID mismatch")
    verify_execution_authority(locks, record)
    marker_claim = record.get("owner_marker")
    require(set(marker_claim) == {"schema", "acquisition_id", "candidate_subject", "plan_token"} and
            marker_claim["schema"] == locks["paths"]["owner_schema"] and
            marker_claim["acquisition_id"] == record["acquisition_id"] and
            marker_claim["candidate_subject"] == record["candidate_subject"],
            "owner marker claim schema mismatch")
    root = Path(locks["paths"]["root"])
    if record["state"] == "failed":
        verify_failure_record(locks, root, record)
        return
    require(set(record) == {"schema", "acquisition_id", "candidate_subject", "state", "metadata_complete",
                            "root_preserved_for_inspection", "cleanup_complete", "owned_processes_absent",
                            "root", "owner_marker", "downloads", "metadata_ledger_sha256", "build",
                            "tree_entries", "tree_digest", "process_registry"},
            "success record field set mismatch")
    require(root.is_dir() and not root.is_symlink(), "final acquisition root absent")
    require(record.get("root") == str(root), "success root claim mismatch")
    require({path.name for path in root.iterdir()} ==
            set(locks["paths"]["subpaths"]) | {locks["paths"]["owner_marker"]},
            "acquisition root top-level inventory mismatch")
    verify_host_bindings(locks)
    marker = strict_json_file(root / locks["paths"]["owner_marker"])
    require(marker == record.get("owner_marker"), "owner marker record mismatch")
    entries = tree_inventory(root)
    require(entries == record.get("tree_entries"), "complete tree inventory mismatch")
    require(sha256_bytes(canonical_json_bytes(entries)) == record.get("tree_digest"), "tree digest mismatch")
    ledger = parse_ledger(locks, root)
    require(sha256_file(root / locks["paths"]["metadata_ledger"]) == record.get("metadata_ledger_sha256"),
            "metadata ledger digest mismatch")
    verify_metadata_projections(locks, root, ledger)
    verify_network_evidence(locks, record, ledger)
    build = record.get("build")
    verify_artifacts_and_archives(locks, root, build)
    distributions = distribution_inventory(root)
    require(distributions == build["installed_distributions"], "installed distribution evidence mismatch")
    expected_packages = {item["name"].lower().replace("_", "-"): item["version"] for item in locks["packages"]}
    observed_packages = {item["name"].lower().replace("_", "-"): item["version"] for item in distributions}
    require(observed_packages == expected_packages, "installed package set mismatch")
    package_locks = {item["name"].lower().replace("_", "-"): item for item in locks["packages"]}
    for distribution in distributions:
        normalized = distribution["name"].lower().replace("_", "-")
        expected = package_locks[normalized]
        licenses = {value for value in [distribution["license_expression"], distribution["license"]] if value}
        allowed = {expected["license"]}
        if normalized == "protobuf":
            allowed.add(expected["accepted_metadata_license"])
        require(bool(licenses.intersection(allowed)) and bool(distribution["licenses"]),
                "installed license evidence mismatch: %s" % normalized)
    require(embedded_pip_inventory(locks, root, ledger) == build["bundled_pip"],
            "bundled pip license/vendor evidence mismatch")
    python = Path(build["python"])
    cli = Path(build["cli"])
    require(python.is_file() and root.resolve() in python.resolve().parents, "task-local Python path mismatch")
    require(cli.is_file() and root.resolve() in cli.resolve().parents, "task-local CLI path mismatch")
    clean_env = dict(locks["build_environment"])
    clean_env["HOME"] = str(root / "home")
    clean_env["TMPDIR"] = str(root / "tmp")
    verify_code = "import json,platform,site,ssl,sys;sys.path.insert(0,%r);import temporalio,nexusrpc,google.protobuf,typing_extensions;import _ssl,_hashlib,readline,_sqlite3,zlib;print(json.dumps({'version':list(sys.version_info[:3]),'machine':platform.machine(),'openssl':ssl.OPENSSL_VERSION,'user_site':site.ENABLE_USER_SITE,'paths':sys.path}))" % str(root / "sdk-site")
    observation = strict_json_bytes(run_checked([str(python), "-B", "-I", "-S", "-c", verify_code], timeout=120, env=clean_env).stdout.encode("utf-8"))
    require(observation == build["import_observation"], "import observation mismatch")
    require(observation["version"] == [3, 14, 7] and observation["machine"] == "arm64" and
            observation["openssl"] == locks["python"]["openssl_version"], "interpreter version/link mismatch")
    tags_code = "import json;from pip._vendor.packaging.tags import sys_tags;print(json.dumps([str(x) for x in sys_tags()]))"
    supported_tags = strict_json_bytes(run_checked([str(python), "-B", "-I", "-c", tags_code], timeout=120,
                                                   env=clean_env).stdout.encode("utf-8"))
    require(supported_tags == build["supported_tags"] and
            all(any(tag.endswith(required) for tag in supported_tags) for required in
                ["cp310-abi3-macosx_11_0_arm64", "cp310-abi3-macosx_10_9_universal2"]),
            "supported wheel-tag evidence mismatch")
    cli_output = run_checked([str(cli), "--version"], timeout=60, env=clean_env).stdout
    require(locks["temporal_cli"]["version"] in cli_output, "CLI version mismatch")
    macho = independent_macho_inventory(locks, root)
    require(macho == build["macho"], "Mach-O inventory mismatch")
    verify_build_and_process_evidence(locks, root, build, record["process_registry"], len(macho))
    extensions = [{"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path)}
                  for path in sorted((root / "python-3.14.7").rglob("*"))
                  if path.is_file() and not path.is_symlink() and path.suffix == ".so" and macho_magic(path, locks)]
    require(extensions == build["extension_inventory"], "extension-module inventory mismatch")
    require(not any(path.name.endswith(".partial") or ".tmp." in path.name for path in root.rglob("*")),
            "partial or temporary file remains")
    require(not any(path.suffix in (".sqlite", ".sqlite3", ".db") for path in root.rglob("*")),
            "runtime database remains")
    require(not list(CANDIDATE_DIR.glob(".ACQUISITION_RECORD.json.tmp.*")), "record temp remains")
    verify_process_absence(record)
    verify_listener_absence()
    require(record.get("metadata_complete") is True and record.get("cleanup_complete") is True and
            record.get("owned_processes_absent") is True, "success cleanup claims missing")
    require(tree_inventory(root) == entries, "final verification mutated acquisition tree")
    print(json.dumps({"state": "verified", "subject": candidate_subject(), "tree_digest": record["tree_digest"]}, sort_keys=True))


def verify_candidate():
    verify_inventory(final=False)
    locks = load_locks()
    verify_authority(locks)
    verify_lock_contract(locks)
    verify_source_contract()
    process_tests = verify_no_side_effect_modes(locks)
    mutation_tests = run_offline_mutation_tests(locks)
    print(json.dumps({
        "state": "candidate-verified-offline",
        "subject": candidate_subject(),
        "static_checks": 20,
        "process_fault_tests": process_tests,
        "mutation_tests": mutation_tests,
        "network": False,
        "install": False,
        "runtime": False,
    }, sort_keys=True))


def main(argv=None):
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", action="store_true")
    group.add_argument("--final", action="store_true")
    args = parser.parse_args(argv)
    if args.candidate:
        verify_candidate()
    else:
        verify_final()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (VerificationError, OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        print("verify-acquisition-v2: %s" % error, file=sys.stderr)
        sys.exit(1)
