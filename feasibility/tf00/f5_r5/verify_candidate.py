"""Pure-projection and filesystem verifier for the F5 technical candidate."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import stat
import sys
from pathlib import Path
from typing import Any, Dict, Mapping, Sequence, Tuple


TECHNICAL_ID = "f5-sandbox-technical-candidate-r5"
PLAN_ID = "f5-sandbox-technical-correction-r5"
BASELINE_ID = "f5-t6-baseline-v1"
BASELINE_LOCKS_DIGEST = "sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe"
PREDECESSOR_ID = "f5-sandbox-technical-candidate-r4"
PREDECESSOR_LOCKS_DIGEST = "sha256:e8b6a14340964152f8d38cedf83499fe3e977382d734b1e473c8a27e8e147146"
BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"

PACKAGE_FILES = (
    "README.md",
    "LOCKS.json",
    "reference_harness.py",
    "run_f5.py",
    "verify_candidate.py",
    "tests/test_f5.py",
)
PREDECESSOR_FILES = PACKAGE_FILES
PREDECESSOR_FILE_DIGESTS = {
    "README.md": "sha256:4cfc75ec4f4c8a730e2d4bade376ac4e1f380cac6a305aedc3bcaf9f754033e7",
    "LOCKS.json": PREDECESSOR_LOCKS_DIGEST,
    "reference_harness.py": "sha256:e3e4fa637cb5586c965ac7d935953001d7d4cd00cc698ec2ded5a585ff24affb",
    "run_f5.py": "sha256:e2b7f4294737d67f966faeb72b041c4e7e2f4349c22f73d8ec62fa27ba3fbb15",
    "verify_candidate.py": "sha256:f6518c5c091aec45daa87c751b64a0be8f8b4c077f9abd621ea73917ade9f133",
    "tests/test_f5.py": "sha256:1f8465b6acf94719d68b4d06acd48467233cc80aa392adff0623ed808470225e",
}
CONTENT_FILES = tuple(item for item in PACKAGE_FILES if item != "LOCKS.json")
RUNTIME_OUTPUTS = ("F5_OBSERVATION.json", "F5_RESULT.json")
BASELINE_FILES = (
    "README.md",
    "CANDIDATES.md",
    "LOCKS.json",
    "t6_reducer.py",
    "verify_t6_baseline.py",
    "tests/test_t6_reducer.py",
)
CANDIDATES = {
    "apple-container": "apple-container-present-unqualified-local-v1",
    "boxlite": "boxlite-unavailable-local-v1",
    "docker-desktop": "docker-desktop-4.87.0-local-v1",
    "t6-reference-harness": "t6-reference-harness-v1",
}
DEPENDENCIES = {
    "apple_container": {
        "state": "present-unqualified",
        "path": "/usr/local/bin/container",
        "size": 68274624,
        "sha256": "50edb17e6f1016c135cb9eed6f60cf9302d0091b39d67e155e952201848ac9c4",
        "identifier": "com.apple.container.cli",
        "team_identifier": "UPBK2H6LZM",
        "cdhash": "2c30ab4ed984bbc40a9595ba4d52fc1bc8464c13",
        "runtime_version": "26.5.0",
        "qualification_state": "not-invoked-not-qualified",
        "other_probed_paths": [
            "/opt/homebrew/bin/container",
            "/Applications/container.app"
        ],
        "install_policy": "forbidden",
    },
    "boxlite": {
        "state": "unavailable",
        "probed_paths": [
            "/usr/local/bin/boxlite",
            "/opt/homebrew/bin/boxlite",
            "/Applications/BoxLite.app"
        ],
        "install_policy": "forbidden",
    },
    "docker_desktop": {
        "version": "4.87.0",
        "build": "236836",
        "git_commit": "31556ab3af49f71a5dfef5c0fad4573c4759bebf",
        "app_info_path": "/Applications/Docker.app/Contents/Info.plist",
        "app_info_size": 2708,
        "app_info_sha256": "c248440cddb2e814946cb89254d1c01c58d9bee26d26123df9c57c211af7be24",
        "team_identifier": "9BNSXJN65R",
        "cdhash": "d4a753ddc1a9cd1b8d78c0192c33a05d4cde822fcda7a054321ede8f01ea6a40",
        "cli_path": "/Applications/Docker.app/Contents/Resources/bin/docker",
        "cli_size": 41522608,
        "cli_sha256": "a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c",
        "client_version": "29.7.2",
        "server_version": "29.7.2",
    },
    "python": {
        "version": "3.9.6",
        "path": "/Applications/Xcode.app/Contents/Developer/Library/Frameworks/Python3.framework/Versions/3.9/bin/python3.9",
        "size": 102352,
        "sha256": "dff595035109e19c43c4b3e73ee08b5f4651e719f25f8b4713f819d28964dc19",
        "team_identifier": "59GAB85EFG",
        "identifier": "com.apple.python3",
        "cdhash": "01f9566bbbf6c1e4210ad0b6802acfcb7dd76165def0df689a6317d21716b286",
        "support_state": "end-of-life-research-only",
    },
    "image": {
        "reference": "docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40",
        "digest": "sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40",
        "platform": "linux/arm64/v8",
        "source": "docker-official-image",
        "network_use": "none",
        "pull_policy": "never",
    },
}
LIMITS = {
    "runs_per_candidate": 3,
    "command_timeout_seconds": 15,
    "workload_timeout_seconds": 60,
    "create_child_timeout_seconds": 45,
    "recovery_child_timeout_seconds": 90,
    "experiment_budget_seconds": 240,
    "cleanup_reserve_seconds": 120,
    "stream_limit_bytes": 65536,
    "process_termination_reserve_seconds": 2,
    "process_exception_term_grace_milliseconds": 100,
    "synthetic_destroy_timeout_milliseconds": 200,
    "scratch_cleanup_timeout_seconds": 30,
    "worker_unreaped_recorded_exit": 76,
    "worker_unreaped_unrecorded_exit": 77,
    "cpus": "0.5",
    "memory": "128m",
    "pids": 32,
    "tmpfs": "16m",
}
SAFETY_FLAGS = [
    "--pull=never",
    "--network=none",
    "--read-only",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
    "--cpus=0.5",
    "--memory=128m",
    "--pids-limit=32",
]
SOURCE_URLS = [
    "https://docs.docker.com/desktop/release-notes/",
    "https://docs.docker.com/security/security-announcements/",
    "https://docs.docker.com/subscription-billing/desktop-license/",
    "https://docs.docker.com/engine/security/",
    "https://hub.docker.com/_/alpine",
    "https://www.alpinelinux.org/releases/",
    "https://www.python.org/downloads/release/python-396/",
    "https://devguide.python.org/versions/",
]

LOCK_KEYS = (
    "technical_id",
    "plan_id",
    "baseline",
    "predecessor",
    "blueprint",
    "files",
    "runtime_outputs",
    "content_digests",
    "candidates",
    "dependencies",
    "limits",
    "safety_flags",
    "source_urls",
)
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


def fail(message: str) -> None:
    raise ValueError("TF00 F5 technical verification failed: " + message)


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=True, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")


def strict_json(data: bytes, label: str) -> Mapping[str, Any]:
    def pairs_hook(pairs: Sequence[Tuple[str, Any]]) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                fail("%s duplicate key: %s" % (label, key))
            result[key] = value
        return result

    try:
        value = json.loads(data.decode("utf-8", "strict"), object_pairs_hook=pairs_hook)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        fail("%s invalid JSON: %s" % (label, error))
    if not isinstance(value, Mapping):
        fail("%s must be an object" % label)
    return value


def checked_text(relative: str, data: bytes) -> str:
    if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
        fail("%s invalid final LF" % relative)
    if b"\r" in data or b"\x00" in data:
        fail("%s invalid text bytes" % relative)
    try:
        text = data.decode("utf-8", "strict")
    except UnicodeDecodeError:
        fail("%s is not UTF-8" % relative)
    for pattern in SECRET_PATTERNS:
        if pattern.search(data):
            fail("%s contains secret-like bytes" % relative)
    return text


def exact_keys(value: Mapping[str, Any], keys: Sequence[str], label: str) -> None:
    if set(value) != set(keys):
        fail("%s exact keys mismatch" % label)


def _candidate_object(reducer: Any, data: Mapping[str, Any]) -> Any:
    exact_keys(data, ("hypothesis_id", "family_id", "candidate_id", "runs"), "runtime candidate")
    if not isinstance(data["runs"], list):
        fail("runtime candidate runs must be an array")
    candidate = reducer.CandidateRecord(
        hypothesis_id=data["hypothesis_id"],
        family_id=data["family_id"],
        candidate_id=data["candidate_id"],
        runs=tuple(reducer.parse_run(item) for item in data["runs"]),
    )
    candidate.validate()
    return candidate


def verify_runtime_projection(
    observation_data: bytes,
    result_data: bytes,
    reducer: Any,
    expected_locks_digest: str,
) -> None:
    observation_text = checked_text("F5_OBSERVATION.json", observation_data)
    result_text = checked_text("F5_RESULT.json", result_data)
    if "veronica-synthetic-" in observation_text or "veronica-synthetic-" in result_text:
        fail("runtime output contains synthetic credential plaintext")
    observation = strict_json(observation_data, "F5_OBSERVATION.json")
    result = strict_json(result_data, "F5_RESULT.json")
    if observation_data != canonical_bytes(observation) + b"\n":
        fail("F5_OBSERVATION.json is not canonical JSON")
    if result_data != canonical_bytes(result) + b"\n":
        fail("F5_RESULT.json is not canonical JSON")
    exact_keys(
        observation,
        (
            "schema", "technical_id", "technical_locks_digest",
            "baseline_locks_digest", "run_id", "candidates", "worker",
            "supervisor_cleanup",
        ),
        "F5_OBSERVATION.json",
    )
    exact_keys(
        result,
        (
            "schema", "technical_id", "technical_locks_digest",
            "baseline_locks_digest", "observation_digest", "reduction",
            "publication_state",
        ),
        "F5_RESULT.json",
    )
    if observation["schema"] != "veronica.tf00.f5.observation.v1":
        fail("runtime observation schema drift")
    if result["schema"] != "veronica.tf00.f5.result.v1":
        fail("runtime result schema drift")
    for value in (observation, result):
        if value["technical_id"] != TECHNICAL_ID:
            fail("runtime technical identity drift")
        if value["technical_locks_digest"] != expected_locks_digest:
            fail("runtime technical lock drift")
        if value["baseline_locks_digest"] != BASELINE_LOCKS_DIGEST:
            fail("runtime baseline lock drift")
    if result["publication_state"] != "candidate-awaiting-independent-result-review":
        fail("runtime publication state drift")
    if result["observation_digest"] != sha256(canonical_bytes(observation)):
        fail("runtime observation digest mismatch")
    run_id = observation["run_id"]
    if not isinstance(run_id, str) or not (
        re.fullmatch(r"[0-9a-f]{32}", run_id)
        or run_id == "not-run-license-unconfirmed"
    ):
        fail("runtime invocation identity drift")
    if not isinstance(observation["worker"], Mapping):
        fail("runtime worker evidence must be an object")
    cleanup = observation["supervisor_cleanup"]
    if not isinstance(cleanup, Mapping):
        fail("runtime supervisor cleanup must be an object")
    exact_keys(cleanup, ("state", "evidence"), "runtime supervisor cleanup")
    if cleanup["state"] not in ("succeeded", "unknown") or not isinstance(cleanup["evidence"], list):
        fail("runtime supervisor cleanup state drift")
    candidates = observation["candidates"]
    if not isinstance(candidates, list) or len(candidates) != 4:
        fail("runtime candidate matrix shape drift")
    objects = [_candidate_object(reducer, item) for item in candidates]
    identities = [(item.family_id, item.candidate_id) for item in objects]
    expected_identities = [
        ("apple-container", CANDIDATES["apple-container"]),
        ("boxlite", CANDIDATES["boxlite"]),
        ("docker-desktop", CANDIDATES["docker-desktop"]),
        ("t6-reference-harness", CANDIDATES["t6-reference-harness"]),
    ]
    if identities != expected_identities:
        fail("runtime candidate matrix identity or order drift")
    expected_matrix = {family: (candidate_id,) for family, candidate_id in expected_identities}
    disposition = reducer.derive_t6(
        objects,
        expected_matrix,
        matrix_frozen=True,
        reference_reproduces_failure=False,
        reference_failure_code=None,
        independent_architecture_confirmation=False,
    )
    expected_reduction = {
        "hypothesis_id": "T6",
        "disposition": disposition.value,
        "candidate_summary": json.loads(reducer.canonical_candidate_summary(objects)),
        "matrix_frozen": True,
        "reference_reproduces_failure": False,
        "reference_failure_code": None,
        "independent_architecture_confirmation": False,
    }
    if result["reduction"] != expected_reduction:
        fail("runtime reduction does not reproduce from raw candidates")


def verify_projection(
    package_projection: Mapping[str, bytes],
    baseline_projection: Mapping[str, bytes],
    predecessor_projection: Mapping[str, bytes],
    expected_locks_digest: str,
) -> None:
    if not isinstance(expected_locks_digest, str) or DIGEST.fullmatch(expected_locks_digest) is None:
        fail("external locks digest is invalid")
    if set(package_projection) != set(PACKAGE_FILES):
        fail("package inventory mismatch")
    if set(baseline_projection) != set(BASELINE_FILES):
        fail("baseline inventory mismatch")
    if set(predecessor_projection) != set(PREDECESSOR_FILES):
        fail("predecessor inventory mismatch")
    texts = {
        relative: checked_text(relative, package_projection[relative])
        for relative in PACKAGE_FILES
    }
    if sha256(package_projection["LOCKS.json"]) != expected_locks_digest:
        fail("LOCKS.json external trust anchor mismatch")
    if sha256(baseline_projection["LOCKS.json"]) != BASELINE_LOCKS_DIGEST:
        fail("accepted baseline trust anchor drift")
    for relative in PREDECESSOR_FILES:
        if sha256(predecessor_projection[relative]) != PREDECESSOR_FILE_DIGESTS[relative]:
            fail("rejected predecessor drift: %s" % relative)
    baseline_locks = strict_json(baseline_projection["LOCKS.json"], "baseline LOCKS.json")
    if baseline_locks.get("baseline_id") != BASELINE_ID:
        fail("accepted baseline identity drift")
    if baseline_locks.get("files") != list(BASELINE_FILES):
        fail("accepted baseline file inventory drift")
    baseline_content = baseline_locks.get("content_digests")
    expected_baseline_content = set(BASELINE_FILES) - {"LOCKS.json"}
    if not isinstance(baseline_content, Mapping) or set(baseline_content) != expected_baseline_content:
        fail("accepted baseline content inventory drift")
    for relative in expected_baseline_content:
        if baseline_content[relative] != sha256(baseline_projection[relative]):
            fail("accepted baseline content drift: %s" % relative)
    locks = strict_json(package_projection["LOCKS.json"], "LOCKS.json")
    exact_keys(locks, LOCK_KEYS, "LOCKS.json")
    if locks["technical_id"] != TECHNICAL_ID or locks["plan_id"] != PLAN_ID:
        fail("technical or plan identity drift")
    if locks["baseline"] != {
        "baseline_id": BASELINE_ID,
        "locks_digest": BASELINE_LOCKS_DIGEST,
        "files": list(BASELINE_FILES),
    }:
        fail("baseline lock drift")
    if locks["predecessor"] != {
        "technical_id": PREDECESSOR_ID,
        "locks_digest": PREDECESSOR_LOCKS_DIGEST,
        "files": list(PREDECESSOR_FILES),
        "file_digests": PREDECESSOR_FILE_DIGESTS,
    }:
        fail("predecessor lock drift")
    if locks["blueprint"] != {
        "revision": BLUEPRINT_REVISION,
        "digest": BLUEPRINT_DIGEST,
        "record_id": RECORD_ID,
        "record_digest": RECORD_DIGEST,
    }:
        fail("accepted Blueprint tuple drift")
    if locks["files"] != list(PACKAGE_FILES):
        fail("static file lock drift")
    if locks["runtime_outputs"] != list(RUNTIME_OUTPUTS):
        fail("runtime output lock drift")
    if locks["candidates"] != CANDIDATES:
        fail("candidate matrix drift")
    if locks["dependencies"] != DEPENDENCIES:
        fail("dependency lock drift")
    if locks["limits"] != LIMITS:
        fail("limit lock drift")
    if locks["safety_flags"] != SAFETY_FLAGS:
        fail("safety flags drift")
    if locks["source_urls"] != SOURCE_URLS:
        fail("dependency source URL drift")
    content = locks["content_digests"]
    if not isinstance(content, Mapping) or set(content) != set(CONTENT_FILES):
        fail("content digest inventory mismatch")
    for relative in CONTENT_FILES:
        if content[relative] != sha256(package_projection[relative]):
            fail("content digest mismatch: %s" % relative)

    run_text = texts["run_f5.py"]
    for marker in (
        "EXPERIMENT_BUDGET = 240.0",
        "CLEANUP_RESERVE = 120.0",
        "--confirm-docker-desktop-license-entitlement",
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "start_new_session=self.start_new_session",
        "ProcessRunner(start_new_session=False)",
        "os._exit(exit_code)",
        "os.killpg",
        "PROCESS_EXCEPTION_TERM_GRACE = 0.1",
        "_terminate_and_reap",
        "_wait_identity_absent",
        "class UnreapedProcessError",
        "class ProcessOutcomeUnknown",
        "def emergency_reap",
        "def emergency_reap_or_raise",
        "def run_with_reap_gate",
        'WORKER_UNREAPED_RECORD = "worker-unreaped.json"',
        "def worker_entry",
        "def read_worker_unreaped_record",
        "worker unreaped identity was not safely consumed",
        "worker lost unreaped identity",
        "scratch cleanup and publication suppressed",
        "scratch cleanup process outcome unknown; publication suppressed",
        "runner = ProcessRunner(start_new_session=True)",
        "safe_cleanup_one",
        "selectors.DefaultSelector",
        "output_exceeded",
        "observe_destroy_timeout",
        "DestroyTimeoutModel",
        "--cleanup-scratch",
        "bounded_scratch_cleanup",
        "candidate-awaiting-independent-result-review",
    ):
        if marker not in run_text:
            fail("runner safety marker missing: %s" % marker)
    for forbidden in (
        "shell=True",
        "docker pull",
        "docker cp",
        "--privileged",
        "--network=host",
        "/var/run/docker.sock",
        ".communicate(",
    ):
        if forbidden in run_text:
            fail("runner forbidden marker: %s" % forbidden)
    harness = texts["reference_harness.py"]
    for forbidden_import in (
        "import os",
        "import pathlib",
        "import socket",
        "import subprocess",
        "import tempfile",
        "import urllib",
    ):
        if forbidden_import in harness:
            fail("reference harness forbidden import: %s" % forbidden_import)
    for marker in (
        "stale-token-after-renew",
        "unauthorized-reconnect",
        "wrong-subject-reconnect",
        "wrong-scope-reconnect",
        "stale-token-reconnect",
        "hmac.compare_digest",
        "class DestroyTimeoutModel",
        'cleanup_state="unknown"',
    ):
        if marker not in harness:
            fail("reference harness marker missing: %s" % marker)
    tests = texts["tests/test_f5.py"]
    for marker in (
        "TEST_SUITE_RUN_ID = secrets.token_hex(16)",
        "def tearDownModule()",
        "test_register_exception_terminates_and_reaps_spawned_process",
        "test_select_exception_reaps_parent_and_descendant_process_group",
        "test_read_exception_terminates_and_reaps_spawned_process",
        "test_poll_exception_terminates_and_reaps_spawned_process",
        "test_pipe_close_exception_never_leaves_spawned_process",
        "test_post_popen_stream_setup_fault_is_inside_ownership_boundary",
        "test_cleanup_signal_failure_is_typed_with_exact_identity",
        "test_supervisor_unreaped_worker_requires_emergency_reap_before_cleanup",
        "test_supervisor_unproven_emergency_reap_suppresses_all_side_effects",
        "test_docker_cli_preserves_typed_identity_when_emergency_reap_fails",
        "test_docker_run_typed_body_failure_skips_resource_cleanup",
        "test_docker_run_typed_cleanup_failure_is_not_genericized",
        "test_worker_entry_publishes_exact_unreaped_record_and_exit",
        "test_worker_entry_record_failure_uses_distinct_fail_closed_exit",
        "test_supervisor_consumes_worker_nested_identity_before_cleanup",
        "test_supervisor_missing_worker_identity_suppresses_all_side_effects",
        "test_supervisor_invalid_worker_identity_suppresses_all_side_effects",
        "test_supervisor_unrecorded_worker_identity_suppresses_all_side_effects",
        "test_supervisor_cleanup_rethrows_typed_failure",
        "test_supervisor_cleanup_rethrows_absence_proven_unknown",
        "test_supervisor_container_typed_failure_suppresses_scratch_and_publication",
        "test_supervisor_container_absence_proven_unknown_suppresses_scratch_and_publication",
        "test_supervisor_scratch_typed_failure_suppresses_publication",
        "test_supervisor_scratch_absence_proven_unknown_suppresses_publication",
    ):
        if marker not in tests:
            fail("r5 ownership/reconciliation test marker missing: %s" % marker)

    for relative in ("reference_harness.py", "run_f5.py", "verify_candidate.py", "tests/test_f5.py"):
        try:
            compile(texts[relative], relative, "exec")
        except SyntaxError as error:
            fail("%s does not compile: %s" % (relative, error))


def _regular_bytes(path: Path, label: str) -> bytes:
    try:
        metadata = path.lstat()
    except OSError as error:
        fail("cannot inspect %s: %s" % (label, error))
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        fail("%s is not a regular file" % label)
    return path.read_bytes()


def _verify_dependency(path: Path, size: int, digest: str, label: str) -> None:
    data = _regular_bytes(path, label)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        fail("%s static identity drift" % label)


def verify_current(
    repository: Path,
    expected_locks_digest: str,
    require_runtime_absent: bool = True,
) -> None:
    package_root = repository / "feasibility/tf00/f5_r5"
    baseline_root = repository / "feasibility/tf00/f5_baseline_v1"
    predecessor_root = repository / "feasibility/tf00/f5_r4"
    package = {
        relative: _regular_bytes(package_root / relative, relative)
        for relative in PACKAGE_FILES
    }
    baseline = {
        relative: _regular_bytes(baseline_root / relative, "baseline/" + relative)
        for relative in BASELINE_FILES
    }
    predecessor = {
        relative: _regular_bytes(predecessor_root / relative, "predecessor/" + relative)
        for relative in PREDECESSOR_FILES
    }
    allowed_files = set(PACKAGE_FILES)
    if not require_runtime_absent:
        allowed_files.update(RUNTIME_OUTPUTS)
    actual_files = set()
    for path in package_root.rglob("*"):
        relative = path.relative_to(package_root).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            if relative != "tests":
                fail("unexpected directory: %s" % relative)
            continue
        if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
            fail("unexpected non-regular path: %s" % relative)
        actual_files.add(relative)
    if actual_files != allowed_files:
        fail("current package tree mismatch missing=%s extra=%s" % (
            sorted(allowed_files - actual_files), sorted(actual_files - allowed_files)
        ))
    if require_runtime_absent:
        for relative in RUNTIME_OUTPUTS:
            if (package_root / relative).exists():
                fail("pre-execution runtime output exists: %s" % relative)
    verify_projection(package, baseline, predecessor, expected_locks_digest)
    docker = DEPENDENCIES["docker_desktop"]
    python = DEPENDENCIES["python"]
    apple = DEPENDENCIES["apple_container"]
    _verify_dependency(
        Path(apple["path"]), apple["size"], apple["sha256"], "Apple Container CLI"
    )
    for unavailable_path in apple["other_probed_paths"]:
        try:
            Path(unavailable_path).lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            fail("cannot prove alternate Apple Container path absent: %s: %s" % (unavailable_path, error))
        fail("frozen alternate Apple Container path is now present: %s" % unavailable_path)
    for dependency_name in ("boxlite",):
        for unavailable_path in DEPENDENCIES[dependency_name]["probed_paths"]:
            try:
                Path(unavailable_path).lstat()
            except FileNotFoundError:
                continue
            except OSError as error:
                fail("cannot prove unavailable path absent: %s: %s" % (unavailable_path, error))
            fail("frozen unavailable candidate path is now present: %s" % unavailable_path)
    _verify_dependency(
        Path(docker["app_info_path"]), docker["app_info_size"], docker["app_info_sha256"], "Docker Info.plist"
    )
    _verify_dependency(
        Path(docker["cli_path"]), docker["cli_size"], docker["cli_sha256"], "Docker CLI"
    )
    _verify_dependency(
        Path(python["path"]), python["size"], python["sha256"], "Xcode Python"
    )
    if not require_runtime_absent:
        reducer_path = baseline_root / "t6_reducer.py"
        spec = importlib.util.spec_from_file_location("f5_result_review_reducer", str(reducer_path))
        if spec is None or spec.loader is None:
            fail("cannot load accepted reducer for runtime verification")
        reducer = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = reducer
        try:
            spec.loader.exec_module(reducer)
            verify_runtime_projection(
                _regular_bytes(package_root / RUNTIME_OUTPUTS[0], RUNTIME_OUTPUTS[0]),
                _regular_bytes(package_root / RUNTIME_OUTPUTS[1], RUNTIME_OUTPUTS[1]),
                reducer,
                expected_locks_digest,
            )
        finally:
            sys.modules.pop(spec.name, None)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--expected-locks-digest", required=True)
    parser.add_argument("--allow-runtime-outputs", action="store_true")
    return parser.parse_args()


def main() -> int:
    arguments = parse_args()
    verify_current(
        arguments.repository.resolve(),
        arguments.expected_locks_digest,
        require_runtime_absent=not arguments.allow_runtime_outputs,
    )
    print("TF00 F5 technical correction r5 verification passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
