#!/usr/bin/env python3
"""Independent offline/final verifier and sole execution entrypoint for v3."""

import argparse
import ast
import ctypes
import email.parser
import errno
import hashlib
import importlib.util
import json
import os
import re
import socket
import stat
import struct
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
CLOSEOUT_PATH = CANDIDATE_DIR / "ACQUISITION_CLOSEOUT.json"
RECEIPT_PATH = CANDIDATE_DIR / "ACQUISITION_RECEIPT.json"
EXPECTED_FILES_PREEXECUTION = ["LOCKS.json", "acquire_toolchain.py", "verify_acquisition.py"]
EXPECTED_SCHEMA = "veronica-tf00-t2-t3-toolchain-acquisition-lock-v3"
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


def verify_inventory(final=False, completed=False):
    expected = EXPECTED_FILES_PREEXECUTION + (["ACQUISITION_RECORD.json"] if final else [])
    if completed:
        expected += ["ACQUISITION_CLOSEOUT.json", "ACQUISITION_RECEIPT.json"]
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
    correction = (REPO_ROOT / authority["correction_plan_path"]).read_bytes()
    correction_start = correction.index(b"## Scope\n")
    correction_end = correction.index(b"## Ownership", correction_start)
    correction_projection = correction[correction_start:correction_end]
    require(len(correction_projection) == 20756 and
            sha256_bytes(correction_projection) ==
            "sha256:f21d8cf76619853c4b6e8e455fcde4a0ef0eb03e7cc76a591646ba87d3d25410",
            "first-correction frozen projection drift")
    require(authority["r2_review_subject_sha256"] ==
            "sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69" and
            authority["authority_correction_review_subject_sha256"] ==
            "sha256:6b72da02cef2ff4d1329adb8942c7764aa5d4f3d4ced7b24f203274d9382475e" and
            authority["authority_correction_closeout_subject_sha256"] ==
            "sha256:cbdcddfcd71a9ba87d12a2cae32fac85a829600cad975a640b6c244f74d708e6" and
            authority["authority_correction_acceptance_subject_sha256"] ==
            "sha256:ea16e981a614250444429e9cdfb33f596908d1461e69042fce25941215576aa9" and
            authority["authority_correction_state"] == "accepted",
            "R2/authority-correction review binding mismatch")
    predecessor = CANDIDATE_DIR.parent / "t2_t3_toolchain_acquisition_v2"
    expected = {
        "LOCKS.json": (23270, "sha256:c6b553b629c94616bb88d90c3cf547af1ca0a5079c53d03b073748d0f5d8ba51"),
        "acquire_toolchain.py": (100660, "sha256:19b4655869678c2fd1005917f98b283ffa36e005947c4d1882066bf107cdcd11"),
        "verify_acquisition.py": (70005, "sha256:fee7279ed377b9b2dea973fc1d804b564a742e96a7a7d735b3b33c65e101b879"),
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
            text, "CurrentTF00T2T3ProcessBudgetBuildTopologyAuthorityCorrection="))
        details.append(_project_control_field(
            text, "Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1;"))
    require(len(set(tuples)) == 1 and len(set(details)) == 1,
            "ProjectControl execution readers disagree")
    require("v3-candidate-reviewed-acquisition-authorized" in tuples[0],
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
    require(locks["candidate_id"] == "tf00-t2-t3-toolchain-acquisition-v3", "candidate ID mismatch")
    require(locks["state"] == "preexecution-review-pending", "candidate state mismatch")
    auth = locks["authorization"]
    require(auth["correction_candidate_write"] == "consumed", "write authorization missing")
    for key in ["artifact_acquisition", "install", "fixture_execution", "runtime", "runtime_network",
                "credential", "result_publication", "bp05", "commit"]:
        require(auth[key] == "not-granted", "unexpected authorization: %s" % key)
    require(len(locks["project_control"]["readers"]) == 10 and len(set(locks["project_control"]["readers"])) == 10,
            "ProjectControl reader set mismatch")
    require(locks["paths"]["root"] == "/tmp/veronica-tf00-t2-t3-acquisition-v3", "root mismatch")
    require(locks["paths"]["record"] == "feasibility/tf00/t2_t3_toolchain_acquisition_v3/ACQUISITION_RECORD.json",
            "record path mismatch")
    require(locks["paths"]["closeout"] == "feasibility/tf00/t2_t3_toolchain_acquisition_v3/ACQUISITION_CLOSEOUT.json" and
            locks["paths"]["receipt"] == "feasibility/tf00/t2_t3_toolchain_acquisition_v3/ACQUISITION_RECEIPT.json",
            "closeout/receipt path mismatch")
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
    require(process["public_execution_entrypoint"] == "verify_acquisition.py --execute-once" and
            process["acquire_public_modes"] == ["--describe", "--gate", "--offline-self-test"] and
            process["private_role_dispatch"] == "in-memory-fork-return-only",
            "private execution-entrypoint contract mismatch")
    require(process["observer"] == ["ctypes-libproc-proc_listallpids", "ctypes-libproc-proc_pidinfo", "os.getsid", "killpg-zero"],
            "process observer mismatch")
    require(process["absence"] == {"stable_enumeration_passes": 2, "killpg_errno": "ESRCH", "waitpid_count": 1},
            "absence proof mismatch")
    budget = locks["process_budget"]
    require(budget == {
        "model": "structural-envelope-v1", "transitive_descendant_hard_cap": None,
        "transitive_descendant_hard_cap_reason": "not-enforceable-per-action-on-locked-macos-host",
        "build_jobs": 2, "registered_external_groups_max": 2,
        "released_external_groups_max": 1, "root_controller_identities": 1,
        "registered_control_role_kinds": ["terminal-receipt-supervisor", "inner-launcher",
            "acquisition-worker", "worker-supervisor", "dual-resource-monitor", "verification-monitor"],
        "registered_control_concurrent_max": 5, "unregistered_owned_group_allowed": False,
        "rlimit_nproc_used": False,
    }, "structural process-budget mismatch")
    memory = locks["memory_budget"]
    require(memory == {
        "rlimit_as_semantics": "advisory-rss-alias-not-hard-cap",
        "rlimit_as_used_for_acceptance": False,
        "aggregate_rss_observation_threshold_bytes": 4294967296,
        "aggregate_rss_is_hard_cap": False, "sample_period_milliseconds": 250,
        "missing_sample_action": "abort",
        "receipt_postpublication_tail": "operational-observation-not-acceptance-evidence",
    }, "observational memory-budget mismatch")
    require(locks["resource_limits"] == {"rlimit_core_hard": 0, "rlimit_nofile_hard": 256},
            "hard resource-limit mismatch")
    require("owned_descendants" not in locks["resources"] and
            "aggregate_rss_bytes" not in locks["resources"],
            "legacy hard aggregate resource claim remains")
    require(locks["resources"]["work_cutoff_seconds"] == 3900 and
            locks["resources"]["verification_cutoff_seconds"] == 4200 and
            locks["resources"]["launcher_cutoff_seconds"] == 4440 and
            locks["resources"]["total_deadline_seconds"] == 4500,
            "absolute deadline partition mismatch")
    require({key: locks["resources"][key] for key in [
        "terminal_stop_new_work_seconds", "terminal_kill_active_seconds",
        "terminal_noncontroller_absence_seconds", "terminal_controller_term_seconds",
        "terminal_controller_kill_seconds", "terminal_controller_absence_seconds",
        "terminal_supervisor_exit_seconds"]} == {
            "terminal_stop_new_work_seconds": 4480,
            "terminal_kill_active_seconds": 4485,
            "terminal_noncontroller_absence_seconds": 4490,
            "terminal_controller_term_seconds": 4492,
            "terminal_controller_kill_seconds": 4494,
            "terminal_controller_absence_seconds": 4498,
            "terminal_supervisor_exit_seconds": 4500,
        }, "terminal cleanup cutoff partition mismatch")
    require(locks["phase_roles"] == {
        "authorization-bootstrap": {"controls": ["terminal-receipt-supervisor"],
                                    "registered_external_groups": [0, 0],
                                    "released_external_groups": [0, 0]},
        "acquisition-through-producer-claim": {
            "controls": ["terminal-receipt-supervisor", "inner-launcher",
                         "acquisition-worker", "worker-supervisor", "dual-resource-monitor"],
            "registered_external_groups": [1, 1], "released_external_groups": [1, 1]},
        "launcher-verification": {
            "controls": ["terminal-receipt-supervisor", "inner-launcher",
                         "verification-monitor"],
            "registered_external_groups": [1, 1], "released_external_groups": [1, 1]},
        "closeout-publication-readback": {
            "controls": ["terminal-receipt-supervisor", "inner-launcher",
                         "verification-monitor"],
            "registered_external_groups": [1, 1], "released_external_groups": [1, 1]},
        "receipt-preparation": {"controls": ["terminal-receipt-supervisor"],
                                "registered_external_groups": [2, 2],
                                "released_external_groups": [0, 1]},
        "terminal-cleanup": {"controls": ["terminal-receipt-supervisor"],
                             "registered_external_groups": [0, 2],
                             "released_external_groups": [0, 1]},
    }, "phase role/group matrix mismatch")
    require(locks["resources"]["raw_resource_prefix_bytes"] == 8 * 1024 * 1024 and
            locks["resources"]["closeout_structure_bytes"] == 24 * 1024 * 1024 and
            locks["resources"]["closeout_bytes"] == 32 * 1024 * 1024 and
            locks["resources"]["launcher_terminal_frame_bytes"] == 4 * 1024 * 1024 and
            locks["resources"]["receipt_structure_bytes"] == 4 * 1024 * 1024 and
            locks["resources"]["receipt_bytes"] == 8 * 1024 * 1024,
            "publication cap mismatch")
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
                 "curl ", "wget ", "--execute", "--watchdog", "--exec-wrapper",
                 "--launcher", "os.posix_spawn", "RLIMIT_AS", "RLIMIT_RSS"]
    for value in forbidden:
        require(value not in source, "forbidden source token: %s" % value)
    required = [
        "signal.signal", "signal.pthread_sigmask", "os.fork", "os.setsid",
        "SCM_RIGHTS", "FD_CLOEXEC", "PROC_PIDTBSDINFO", "proc_listallpids", "proc_pidinfo",
        "wait_group_absent", "os._exit", "StructuralEnvelope",
        "StructuralTopology", "_resource_monitor_main", "dual-resource-monitor",
        "verification-monitor", "open-registration-window",
        "observed-threshold-conformant", "RLIMIT_CORE", "RLIMIT_NOFILE",
        "publication-committing", "publication-committed", "renamex_np", "os.link", "waitid",
        "raw-metadata", "ledger.jsonl", "for path in sorted(root.rglob",
        "validate_internal_command", "validate_internal_environment", "parse_macho_slices",
        "validate_wheel_metadata_closure", "metadata_projection",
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
    verifier_source = SCRIPT.read_text(encoding="utf-8")
    for value in ["--execute-once", "outer_controller_execute", "importlib.util",
                  "verify_closeout_and_receipt", "execution_phase=True"]:
        require(value in verifier_source,
                "required verifier execution/result token missing: %s" % value)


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


def verify_no_side_effect_modes(locks):
    root = Path(locks["paths"]["root"])
    for path in [root, RECORD_PATH, CLOSEOUT_PATH, RECEIPT_PATH]:
        require(not path.exists() and not path.is_symlink(),
                "execution path exists before offline validation: %s" % path)
    before = sorted(path.name for path in CANDIDATE_DIR.iterdir())
    describe = run_checked([sys.executable, str(ACQUIRE_PATH), "--describe"])
    description = strict_json_bytes(describe.stdout.encode("utf-8"))
    require(description["execute_authorized"] is False and
            description["modes"] == ["describe", "gate", "offline-self-test"],
            "describe mode exposes an execution role")
    run_checked([sys.executable, str(ACQUIRE_PATH), "--gate"])
    self_test = run_checked([sys.executable, str(ACQUIRE_PATH), "--offline-self-test"], timeout=60)
    result = strict_json_bytes(self_test.stdout.encode("utf-8"))
    require(result == {"install": False, "network": False, "runtime": False,
                       "tests": ["url-policy", "archive-paths", "no-replace-write",
                                 "tree-mutation", "private-fork-supervisor",
                                 "structural-envelope", "observational-memory",
                                 "hard-core-and-descriptor-limits",
                                 "six-role-five-concurrent-matrix",
                                 "two-registered-one-released-receipt-state",
                                 "missed-sample-abort", "unknown-identity-abort",
                                 "missing-rss-abort", "observed-threshold-abort",
                                 "network-environment-escape"]},
            "offline self-test result mismatch")
    forbidden = [
        ["--execute"], ["--execute-once"], ["--watchdog"], ["--exec-wrapper"],
        ["--launcher"], ["--worker"], ["--offline-process-helper"],
        ["--test-target"], ["--nonce", "00" * 32],
        ["--describe", "--ready-fd", "3"], [],
    ]
    for suffix in forbidden:
        run_checked([sys.executable, str(ACQUIRE_PATH)] + suffix, expected=2, timeout=10)
    execute_attempt = run_checked([sys.executable, str(SCRIPT), "--execute-once"],
                                  expected=1, timeout=30)
    require("acquisition execution tuple is not active" in execute_attempt.stderr,
            "verifier execution gate did not fail closed before authorization")
    for path in [root, RECORD_PATH, CLOSEOUT_PATH, RECEIPT_PATH]:
        require(not path.exists() and not path.is_symlink(),
                "offline validation created execution path: %s" % path)
    require(sorted(path.name for path in CANDIDATE_DIR.iterdir()) == before,
            "offline validation mutated candidate namespace")
    return len(forbidden) + 1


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
    mutated["process_budget"]["transitive_descendant_hard_cap"] = 8
    expect_verification_failure(lambda: verify_lock_contract(mutated), "legacy descendant hard cap")
    count += 1
    mutated = json.loads(json.dumps(locks))
    mutated["macho"]["magic_hex"].pop()
    expect_verification_failure(lambda: verify_lock_contract(mutated), "FAT64 coverage")
    count += 1
    with tempfile.TemporaryDirectory(prefix="veronica-acq-v3-mutations-") as temp:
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


def normalize_distribution_name(value):
    require(isinstance(value, str) and bool(value.strip()), "invalid distribution name")
    return re.sub(r"[-_.]+", "-", value.strip()).lower()


def canonical_requirement(value):
    require(isinstance(value, str) and "\x00" not in value and "\n" not in value and
            "\r" not in value, "invalid Requires-Dist value")
    unfolded = " ".join(value.strip().split())
    requirement, separator, marker = unfolded.partition(";")
    match = re.fullmatch(r"([A-Za-z0-9][A-Za-z0-9._-]*)(\[[A-Za-z0-9._,-]+\])?\s*(.*)", requirement)
    require(match is not None, "unparseable Requires-Dist value")
    name = normalize_distribution_name(match.group(1))
    extras = ""
    if match.group(2):
        values = [normalize_distribution_name(item) for item in match.group(2)[1:-1].split(",")]
        require(len(values) == len(set(values)), "duplicate requirement extra")
        extras = "[" + ",".join(sorted(values)) + "]"
    specifier = match.group(3).strip()
    require("@" not in specifier, "direct-reference requirement forbidden")
    if specifier.startswith("(") and specifier.endswith(")"):
        specifier = specifier[1:-1].strip()
    specifier = re.sub(r"\s+", "", specifier)
    require(not specifier or re.fullmatch(
        r"(?:===|==|!=|~=|<=|>=|<|>)[^,;]+(?:,(?:===|==|!=|~=|<=|>=|<|>)[^,;]+)*", specifier),
        "unsupported requirement specifier")
    canonical_marker = " ".join(marker.strip().split()) if separator else ""
    require(not separator or bool(canonical_marker), "empty requirement marker")
    return name + extras + specifier + (("; " + canonical_marker) if canonical_marker else "")


def metadata_projection(metadata_bytes):
    require(isinstance(metadata_bytes, bytes) and len(metadata_bytes) <= 1024 * 1024,
            "METADATA byte cap exceeded")
    message = email.parser.BytesParser().parsebytes(metadata_bytes)
    names = message.get_all("Name") or []
    versions = message.get_all("Version") or []
    requires_python = message.get_all("Requires-Python") or []
    require(len(names) == 1 and len(versions) == 1 and len(requires_python) <= 1,
            "METADATA singleton field mismatch")
    return {"name": normalize_distribution_name(names[0]), "version": versions[0].strip(),
            "requires_python": requires_python[0].strip() if requires_python else None,
            "requires_dist": sorted(canonical_requirement(item) for item in
                                    (message.get_all("Requires-Dist") or [])),
            "metadata_bytes": len(metadata_bytes), "metadata_sha256": sha256_bytes(metadata_bytes)}


def wheel_metadata_projection(path):
    with zipfile.ZipFile(path) as wheel:
        candidates = []
        for info in wheel.infolist():
            member = PurePosixPath(info.filename)
            require(not member.is_absolute() and ".." not in member.parts,
                    "unsafe wheel member path")
            require(not info.flag_bits & 0x1, "encrypted wheel member forbidden")
            if info.filename.endswith(".dist-info/METADATA"):
                mode = (info.external_attr >> 16) & 0o170000
                require(not info.is_dir() and mode in (0, stat.S_IFREG),
                        "wheel METADATA is not regular")
                require(info.file_size <= 1024 * 1024 and info.compress_size <= 1024 * 1024 and
                        info.file_size <= max(4096, info.compress_size * 100),
                        "wheel METADATA size/ratio cap exceeded")
                candidates.append(info)
        require(len(candidates) == 1, "wheel METADATA cardinality mismatch")
        data = wheel.read(candidates[0])
        require(len(data) == candidates[0].file_size, "wheel METADATA length mismatch")
    projection = metadata_projection(data)
    projection.update({"member": candidates[0].filename, "wheel": Path(path).name})
    return projection, data


def independent_wheel_metadata_closure(locks, root, ledger):
    raw = {item["request_id"]: (root / item["response_path"]).read_bytes() for item in ledger}
    request_ids = {"temporalio": "pypi-temporalio", "nexus-rpc": "pypi-nexus-rpc",
                   "protobuf": "pypi-protobuf", "types-protobuf": "pypi-types-protobuf",
                   "typing-extensions": "pypi-typing-extensions"}
    artifacts = {}
    for item in locks["artifacts"]:
        if item["role"] in ("temporal-sdk", "sdk-dependency"):
            artifacts[normalize_distribution_name(item["name"].split("-", 1)[0])] = item
    projections = []
    for name, request_id in request_ids.items():
        normalized = normalize_distribution_name(name)
        projection, _bytes = wheel_metadata_projection(root / "artifacts" / artifacts[normalized]["name"])
        info = strict_json_bytes(raw[request_id]).get("info", {})
        raw_projection = {"name": normalize_distribution_name(info.get("name", "")),
                          "version": str(info.get("version", "")).strip(),
                          "requires_python": (str(info["requires_python"]).strip()
                                              if info.get("requires_python") is not None else None),
                          "requires_dist": sorted(canonical_requirement(item) for item in
                                                  (info.get("requires_dist") or []))}
        require(raw_projection == {key: projection[key] for key in
                                   ["name", "version", "requires_python", "requires_dist"]},
                "raw PyPI/wheel metadata mismatch")
        projections.append(projection)
    return {"projections": projections,
            "aggregate_sha256": sha256_bytes(canonical_json_bytes(projections))}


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
    paths = [str(root / "sdk-site"), str(root / "python-3.14.7/lib/python3.14"),
             str(root / "python-3.14.7/lib/python3.14/lib-dynload")]
    verify_code = (
        "import json,os,platform,site,ssl,sys;paths=%r;"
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
    require(set(item) == {"argv", "result", "stdout", "stderr", "resource_claim"} and
            item["resource_claim"] == "observed-threshold-conformant",
            "command evidence field set mismatch")
    require(item["argv"] == expected_argv and item["stdout"] == str(expected_stdout) and
            item["stderr"] == str(expected_stderr), "command evidence identity mismatch")
    require(expected_stdout.is_file() and not expected_stdout.is_symlink() and
            expected_stderr.is_file() and not expected_stderr.is_symlink(),
            "command log evidence absent")
    result = item["result"]
    require(set(result) == {"nonce", "supervisor", "target", "status", "raw_status"} and
            result["status"] == 0 and result["raw_status"] == 0,
            "command result field/status mismatch")
    identity_keys = {"pid", "ppid", "pgid", "sid", "status", "birth_tvsec", "birth_tvusec"}
    require(set(result["supervisor"]) == identity_keys and set(result["target"]) == identity_keys,
            "command process identity schema mismatch")
    require(result["nonce"] == registry_entry["nonce"] and
            all(result["target"][key] == registry_entry["identity"][key]
                for key in identity_keys),
            "command target registry binding mismatch")
    supervisor = result["supervisor"]
    target = result["target"]
    require(supervisor["pid"] == supervisor["pgid"] == supervisor["sid"] and
            target["ppid"] == supervisor["pid"] and target["pid"] == target["pgid"] == target["sid"] and
            target["pid"] != supervisor["pid"],
            "private supervisor/target process topology mismatch")


def verify_build_and_process_evidence(locks, root, build, process_registry, macho_count):
    expected_build_keys = {
        "python_archive_inventory_digest", "python_archive_member_count",
        "cli_archive_inventory_digest", "cli_archive_member_count", "bundled_pip",
        "wheel_metadata", "commands", "host_versions", "macho", "installed_distributions",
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
    registry_keys = {"ordinal", "nonce", "state", "identity", "pgid", "sid", "wait_owner",
                     "waitpid_count", "raw_status", "exit_code", "samples"}
    for entry in process_registry:
        require(set(entry) == registry_keys and set(entry["identity"]) == identity_keys,
                "process registry field set mismatch")
        require(entry["state"] == "verified-group-absent-and-supervisor-reaped" and
                entry["wait_owner"] == "worker-supervisor" and entry["waitpid_count"] == 1 and
                entry["raw_status"] == 0 and entry["exit_code"] == 0 and
                entry["pgid"] == entry["sid"] == entry["identity"]["pid"],
                "process registry terminal evidence mismatch")
        require(entry["samples"] and all(frame.get("decision") == "observed-threshold-conformant"
                                          for frame in entry["samples"]),
                "observational resource evidence mismatch")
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
    for ordinal, macho_item in enumerate(build["macho"], 1):
        for slice_item in macho_item["slices"]:
            architecture = slice_item["architecture"]
            log_stems.update({"otool-%04d-%s-L" % (ordinal, architecture),
                              "otool-%04d-%s-D" % (ordinal, architecture),
                              "otool-%04d-%s-l" % (ordinal, architecture)})
    expected_logs = {stem + suffix for stem in log_stems for suffix in (".stdout", ".stderr")}
    require({path.name for path in (root / "logs").iterdir()} == expected_logs,
            "command log inventory mismatch")


def distribution_inventory(root):
    results = []
    for dist in sorted((root / "sdk-site").glob("*.dist-info"), key=lambda path: path.name.lower()):
        metadata = dist / "METADATA"
        require(metadata.is_file() and not metadata.is_symlink(), "installed METADATA absent")
        metadata_bytes = metadata.read_bytes()
        message = email.parser.BytesParser().parsebytes(metadata_bytes)
        projection = metadata_projection(metadata_bytes)
        licenses = []
        for path in sorted(dist.rglob("*")):
            if path.is_file() and not path.is_symlink() and ("license" in path.name.lower() or "licenses" in path.parts):
                licenses.append({"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
                                 "sha256": sha256_file(path)})
        results.append({"dist_info": dist.relative_to(root).as_posix(), "name": projection["name"],
                        "version": projection["version"], "license": message.get("License"),
                        "license_expression": message.get("License-Expression"),
                        "requires_python": projection["requires_python"],
                        "requires_dist": projection["requires_dist"],
                        "metadata_bytes": projection["metadata_bytes"],
                        "metadata_sha256": projection["metadata_sha256"], "licenses": licenses})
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
        metadata_names = [name for name in names if name.endswith(".dist-info/METADATA")]
        require(len(metadata_names) == 1, "bundled pip METADATA cardinality mismatch")
        projection = metadata_projection(wheel.read(metadata_names[0]))
        info = strict_json_bytes(raw_by_id["pypi-pip"]).get("info", {})
        raw_projection = {"name": normalize_distribution_name(info.get("name", "")),
                          "version": str(info.get("version", "")).strip(),
                          "requires_python": (str(info["requires_python"]).strip()
                                              if info.get("requires_python") is not None else None),
                          "requires_dist": sorted(canonical_requirement(item) for item in
                                                  (info.get("requires_dist") or []))}
        require(raw_projection == {key: projection[key] for key in
                                   ["name", "version", "requires_python", "requires_dist"]},
                "bundled pip raw/wheel metadata mismatch")
        licenses = [{"path": name, "bytes": len(wheel.read(name)), "sha256": sha256_bytes(wheel.read(name))}
                    for name in license_names]
        vendor = wheel.read(pip_lock["vendor_manifest"])
    return {"path": str(path), "sha256": sha256_file(path), "metadata": projection,
            "licenses": licenses,
            "vendor_manifest": {"path": pip_lock["vendor_manifest"], "bytes": len(vendor),
                                "sha256": sha256_bytes(vendor)}}


def macho_magic(path, locks):
    with open(path, "rb") as stream:
        return stream.read(4).hex() in locks["macho"]["magic_hex"]


def parse_macho_slices(path):
    data = Path(path).read_bytes()
    require(len(data) >= 12, "truncated Mach-O header")
    magic = data[:4]
    thin = {
        b"\xfe\xed\xfa\xce": (">", 32), b"\xce\xfa\xed\xfe": ("<", 32),
        b"\xfe\xed\xfa\xcf": (">", 64), b"\xcf\xfa\xed\xfe": ("<", 64),
    }
    fat = {
        b"\xca\xfe\xba\xbe": (">", 32), b"\xbe\xba\xfe\xca": ("<", 32),
        b"\xca\xfe\xba\xbf": (">", 64), b"\xbf\xba\xfe\xca": ("<", 64),
    }
    allowed = {0x0100000C: ("arm64", 0), 0x01000007: ("x86_64", 3)}

    def identity(cputype, cpusubtype):
        require(cputype in allowed, "Mach-O CPU type outside allowlist")
        architecture, expected = allowed[cputype]
        subtype = cpusubtype & 0x00FFFFFF
        require(subtype == expected, "Mach-O CPU subtype outside allowlist")
        return architecture, subtype, cpusubtype & 0xFF000000

    if magic in thin:
        endian, width = thin[magic]
        cputype, cpusubtype = struct.unpack_from(endian + "II", data, 4)
        architecture, subtype, capabilities = identity(cputype, cpusubtype)
        return [{"architecture": architecture, "cpu_type": cputype, "cpu_subtype": subtype,
                 "capabilities": capabilities, "offset": 0, "size": len(data),
                 "alignment": 0, "header_bits": width}]
    require(magic in fat, "unknown Mach-O magic")
    endian, width = fat[magic]
    nfat = struct.unpack_from(endian + "I", data, 4)[0]
    require(0 < nfat <= 64, "invalid universal Mach-O slice count")
    entry_width = 20 if width == 32 else 32
    table_end = 8 + nfat * entry_width
    require(table_end <= len(data), "truncated universal Mach-O table")
    slices, spans = [], []
    for index in range(nfat):
        offset = 8 + index * entry_width
        if width == 32:
            cputype, cpusubtype, slice_offset, size, alignment = struct.unpack_from(
                endian + "IIIII", data, offset)
        else:
            cputype, cpusubtype, slice_offset, size, alignment, reserved = struct.unpack_from(
                endian + "IIQQII", data, offset)
            require(reserved == 0, "nonzero FAT64 reserved field")
        architecture, subtype, capabilities = identity(cputype, cpusubtype)
        require(size > 0 and slice_offset >= table_end and slice_offset <= len(data) and
                size <= len(data) - slice_offset, "universal Mach-O slice outside file")
        require(alignment <= 63 and slice_offset % (1 << alignment) == 0,
                "universal Mach-O slice alignment mismatch")
        spans.append((slice_offset, slice_offset + size))
        embedded = data[slice_offset:slice_offset + 12]
        require(embedded[:4] in thin, "universal Mach-O slice lacks thin header")
        embedded_endian, embedded_width = thin[embedded[:4]]
        embedded_cpu, embedded_subtype = struct.unpack_from(embedded_endian + "II", embedded, 4)
        embedded_arch, embedded_base, embedded_caps = identity(embedded_cpu, embedded_subtype)
        require((embedded_arch, embedded_base, embedded_caps) ==
                (architecture, subtype, capabilities),
                "universal/thin Mach-O identity mismatch")
        slices.append({"architecture": architecture, "cpu_type": cputype,
                       "cpu_subtype": subtype, "capabilities": capabilities,
                       "offset": slice_offset, "size": size, "alignment": alignment,
                       "header_bits": embedded_width})
    ordered = sorted(spans)
    require(all(left[1] <= right[0] for left, right in zip(ordered, ordered[1:])),
            "overlapping universal Mach-O slices")
    require(len({item["architecture"] for item in slices}) == len(slices),
            "duplicate universal Mach-O architecture")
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
        require(any(str(resolved).startswith(prefix) for prefix in locks["macho"]["allowed_prefixes"]),
                "Mach-O rpath outside allowlist: %s" % rpath)
    for loader in loaders:
        if loader.startswith("@rpath/"):
            suffix = loader[len("@rpath/"):]
            candidates = [Path(value.replace("@loader_path", str(path.parent)).replace(
                "@executable_path", str(root))) / suffix for value in rpaths]
        elif loader.startswith("@loader_path/"):
            candidates = [path.parent / loader[len("@loader_path/"):]]
        elif loader.startswith("@executable_path/"):
            suffix = loader[len("@executable_path/"):]
            candidates = [root / "python-3.14.7/bin" / suffix,
                          root / "temporal-cli-1.9.1" / suffix]
        else:
            candidates = [Path(loader)]
        resolved = [candidate.resolve() for candidate in candidates if candidate.exists()]
        require(resolved and any(any(str(candidate).startswith(prefix)
                                     for prefix in locks["macho"]["allowed_prefixes"])
                                 for candidate in resolved),
                "Mach-O loader cannot be resolved: %s" % loader)


def independent_macho_inventory(locks, root):
    inventory = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or not macho_magic(path, locks):
            continue
        item = {"path": path.relative_to(root).as_posix(), "sha256": sha256_file(path),
                "slices": []}
        for slice_info in parse_macho_slices(path):
            architecture = slice_info["architecture"]
            outputs = {}
            for mode in ["-L", "-D", "-l"]:
                completed = run_checked([locks["host"]["otool"], "-arch", architecture,
                                         mode, str(path)], timeout=30)
                outputs[mode] = completed.stdout
            loaders, rpaths = _macho_loaders_and_rpaths(outputs["-L"], outputs["-l"])
            _verify_macho_paths(locks, root, path, loaders, rpaths)
            item["slices"].append(dict(slice_info, outputs=outputs,
                                       loaders=loaders, rpaths=rpaths))
        inventory.append(item)
    return inventory


def verify_process_absence(record):
    observer = IndependentLibProc()
    for entry in record["process_registry"]:
        require(entry.get("state") == "verified-group-absent-and-supervisor-reaped" and
                entry.get("wait_owner") == "worker-supervisor" and entry.get("waitpid_count") == 1,
                "recorded process terminal state mismatch")
        require(not observer.group(entry["pgid"], entry["sid"]),
                "registered external process group still has members")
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
    return {"state": "independent-verifier-failure-record-verified-unreviewed",
            "accepted": False, "disposition": disposition,
            "subject": candidate_subject()}


def _verify_resource_frames(locks, frames, label):
    require(isinstance(frames, list) and frames, "%s resource frames missing" % label)
    previous = None
    high_water = 0
    for ordinal, frame in enumerate(frames, 1):
        require(frame.get("ordinal") == ordinal or isinstance(frame.get("ordinal"), int),
                "%s resource ordinal mismatch" % label)
        monotonic_ns = frame.get("monotonic_ns")
        require(isinstance(monotonic_ns, int) and monotonic_ns > 0,
                "%s resource timestamp mismatch" % label)
        require(previous is None or monotonic_ns >= previous,
                "%s resource ordering mismatch" % label)
        previous = monotonic_ns
        per_process = frame.get("per_process")
        require(isinstance(per_process, list) and
                frame.get("observed_process_count") == len(per_process),
                "%s observed process count mismatch" % label)
        pids = [item.get("pid") for item in per_process]
        require(len(pids) == len(set(pids)) and all(isinstance(pid, int) and pid > 0 for pid in pids),
                "%s per-process identity mismatch" % label)
        aggregate = sum(item.get("rss", -1) for item in per_process)
        require(aggregate == frame.get("aggregate_rss_bytes") and aggregate >= 0,
                "%s aggregate RSS mismatch" % label)
        require(frame.get("threshold_bytes") ==
                locks["memory_budget"]["aggregate_rss_observation_threshold_bytes"] and
                aggregate <= frame["threshold_bytes"] and
                frame.get("decision") == "observed-threshold-conformant",
                "%s observational threshold claim mismatch" % label)
        high_water = max(high_water, len(per_process))
        if "observed_high_water_count" in frame:
            require(frame["observed_high_water_count"] >= len(per_process),
                    "%s observed high-water mismatch" % label)
    return high_water


def verify_closeout_and_receipt(locks, record, final_result):
    closeout = strict_json_file(CLOSEOUT_PATH)
    receipt = strict_json_file(RECEIPT_PATH)
    require(closeout.get("schema") ==
            "veronica-tf00-t2-t3-toolchain-acquisition-closeout-v3" and
            closeout.get("accepted") is False,
            "closeout schema/acceptance mismatch")
    require(receipt.get("schema") ==
            "veronica-tf00-t2-t3-toolchain-acquisition-receipt-v3" and
            receipt.get("receipt_state") == "controller-observed-unreviewed" and
            receipt.get("accepted") is False,
            "receipt schema/acceptance mismatch")
    require(closeout.get("record_sha256") == sha256_file(RECORD_PATH) and
            receipt.get("record_sha256") == sha256_file(RECORD_PATH) and
            receipt.get("closeout_sha256") == sha256_file(CLOSEOUT_PATH),
            "record/closeout digest chain mismatch")
    require(receipt.get("candidate_subject") == candidate_subject() and
            closeout.get("launcher_identity") == receipt.get("launcher_identity"),
            "result identity/subject binding mismatch")
    require(closeout.get("resource_claim") == "observed-threshold-conformant" and
            closeout.get("hard_process_cap_proved") is False and
            closeout.get("hard_aggregate_rss_cap_proved") is False,
            "closeout resource wording mismatch")
    closeout_frames = closeout.get("resource_frames")
    _verify_resource_frames(locks, closeout_frames, "closeout")
    require(sha256_bytes(canonical_json_bytes(closeout_frames)) ==
            closeout.get("resource_prefix_sha256"),
            "closeout resource prefix digest mismatch")
    require(len(canonical_json_bytes(closeout_frames)) <=
            locks["resources"]["raw_resource_prefix_bytes"],
            "closeout resource prefix cap exceeded")
    require(receipt.get("acceptance_tail_claim") == "observed-threshold-conformant" and
            receipt.get("hard_process_cap_proved") is False and
            receipt.get("hard_aggregate_rss_cap_proved") is False and
            receipt.get("receipt_postpublication_tail") ==
            "operational-observation-not-acceptance-evidence",
            "receipt observational wording mismatch")
    _verify_resource_frames(locks, receipt.get("acceptance_tail_frames"), "receipt")
    targets = receipt.get("receipt_targets")
    require(isinstance(targets, dict) and set(targets) == {"writer", "readback"},
            "receipt target set mismatch")
    for identity in targets.values():
        prove_group_absent(identity)
    launcher_terminal = receipt.get("launcher_terminal")
    require(isinstance(launcher_terminal, dict) and
            launcher_terminal.get("closeout_sha256") == sha256_file(CLOSEOUT_PATH) and
            launcher_terminal.get("resource_claim") == "observed-threshold-conformant" and
            launcher_terminal.get("accepted") is False,
            "launcher terminal binding mismatch")
    require(receipt.get("cutoffs") == closeout.get("cutoffs") and
            receipt["cutoffs"]["work"] < receipt["cutoffs"]["verification"] <
            receipt["cutoffs"]["launcher"] < receipt["cutoffs"]["total"],
            "result cutoff ordering mismatch")
    require((record["state"] == "failed") or
            (closeout.get("closeout_state") == "launcher-observed-unreviewed" and
             closeout.get("verifier_result") == final_result),
            "closeout verifier result mismatch")
    for key in ["launcher_identity", "terminal_supervisor_identity"]:
        prove_group_absent(receipt[key])


def verify_final(emit=True, execution_phase=False):
    locks = load_locks()
    verify_inventory(final=True, completed=not execution_phase)
    verify_authority(locks)
    verify_lock_contract(locks)
    record = strict_json_file(RECORD_PATH)
    require(record.get("schema") == "veronica-tf00-t2-t3-toolchain-acquisition-record-v3" and
            record.get("state") in ("executed-unverified", "failed"),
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
        result = verify_failure_record(locks, root, record)
        if not execution_phase:
            verify_closeout_and_receipt(locks, record, result)
        if emit:
            print(json.dumps(result, sort_keys=True))
        return result
    require(set(record) == {"schema", "acquisition_id", "candidate_subject", "state", "claim_state",
                            "independent_verifier_state", "terminal_cleanup_state", "accepted",
                            "metadata_complete", "root_preserved_for_inspection", "cleanup_complete",
                            "owned_processes_absent", "root", "owner_marker", "downloads",
                            "metadata_ledger_sha256", "build", "tree_entries", "tree_digest",
                            "process_registry"} and record["claim_state"] == "producer-unverified" and
            record["independent_verifier_state"] == "pending" and
            record["terminal_cleanup_state"] == "pending" and record["accepted"] is False,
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
    wheel_metadata = independent_wheel_metadata_closure(locks, root, ledger)
    require(wheel_metadata == {key: build["wheel_metadata"][key]
                               for key in ["projections", "aggregate_sha256"]},
            "wheel metadata closure mismatch")
    distributions = distribution_inventory(root)
    require(distributions == build["installed_distributions"], "installed distribution evidence mismatch")
    expected_packages = {normalize_distribution_name(item["name"]): item["version"] for item in locks["packages"]}
    observed_packages = {normalize_distribution_name(item["name"]): item["version"] for item in distributions}
    require(observed_packages == expected_packages, "installed package set mismatch")
    package_locks = {normalize_distribution_name(item["name"]): item for item in locks["packages"]}
    for distribution in distributions:
        normalized = normalize_distribution_name(distribution["name"])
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
    verify_paths = [str(root / "sdk-site"), str(root / "python-3.14.7/lib/python3.14"),
                    str(root / "python-3.14.7/lib/python3.14/lib-dynload")]
    verify_code = ("import json,os,platform,site,ssl,sys;paths=%r;"
                   "assert all(os.path.isabs(x) and os.path.realpath(x)==x and not os.path.islink(x) for x in paths);"
                   "sys.path[:]=paths;site.ENABLE_USER_SITE=site.check_enableusersite();"
                   "import temporalio,nexusrpc,google.protobuf,typing_extensions;"
                   "import _ssl,_hashlib,readline,_sqlite3,zlib;"
                   "mods=[temporalio,nexusrpc,google.protobuf,typing_extensions,_ssl,_hashlib,readline,_sqlite3,zlib];"
                   "files={m.__name__:os.path.realpath(m.__file__) for m in mods};"
                   "assert all(any(v==p or v.startswith(p+os.sep) for p in paths) for v in files.values());"
                   "print(json.dumps({'version':list(sys.version_info[:3]),'machine':platform.machine(),"
                   "'openssl':ssl.OPENSSL_VERSION,'user_site':site.ENABLE_USER_SITE,'paths':sys.path,'files':files},sort_keys=True))") % verify_paths
    observation = strict_json_bytes(run_checked([str(python), "-B", "-I", "-S", "-c", verify_code], timeout=120, env=clean_env).stdout.encode("utf-8"))
    require(observation == build["import_observation"], "import observation mismatch")
    require(observation["version"] == [3, 14, 7] and observation["machine"] == "arm64" and
            observation["openssl"] == locks["python"]["openssl_version"] and
            observation["user_site"] is False and observation["paths"] == verify_paths and
            all(any(value == path or value.startswith(path + os.sep) for path in verify_paths)
                for value in observation["files"].values()),
            "interpreter version/path/import-root mismatch")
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
    verify_build_and_process_evidence(locks, root, build, record["process_registry"], sum(len(item["slices"]) for item in macho))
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
    result = {"state": "independent-verifier-passed-unreviewed",
              "accepted": False, "subject": candidate_subject(),
              "tree_digest": record["tree_digest"]}
    if not execution_phase:
        verify_closeout_and_receipt(locks, record, result)
    if emit:
        print(json.dumps(result, sort_keys=True))
    return result


def execute_once():
    """Validate the closed candidate, then enter the sole gated controller path."""
    verify_inventory(final=False)
    locks = load_locks()
    verify_authority(locks)
    verify_lock_contract(locks)
    verify_source_contract()
    spec = importlib.util.spec_from_file_location("veronica_t2_t3_acquisition_v3", ACQUIRE_PATH)
    require(spec is not None and spec.loader is not None, "acquisition module loader unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.outer_controller_execute(
        lambda: verify_final(emit=False, execution_phase=True))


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
    group.add_argument("--execute-once", action="store_true")
    args = parser.parse_args(argv)
    if args.candidate:
        verify_candidate()
    elif args.final:
        verify_final()
    else:
        return execute_once()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (VerificationError, RuntimeError, OSError, ValueError, KeyError,
            json.JSONDecodeError) as error:
        print("verify-acquisition-v3: %s" % error, file=sys.stderr)
        sys.exit(1)
