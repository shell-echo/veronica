#!/usr/bin/env python3
"""Offline verifier for the preexecution T2/T3 correction candidate."""

import argparse
import ast
import hashlib
import json
import re
import stat
from pathlib import Path


PACKAGE_FILES = (
    "LOCKS.json",
    "fixture_t2.json",
    "fixture_t3.json",
    "run_t2_t3.py",
    "verify_runtime_candidate.py",
    "tests/test_runtime_candidate.py",
)
HASHED_FILES = tuple(name for name in PACKAGE_FILES if name != "LOCKS.json")
STATIC_MANIFEST = "feasibility/tf00/t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json"
STATIC_MANIFEST_SHA256 = "sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586"
REFERENCE_BOUNDARY = "feasibility/tf00/t2_t3_durable_runtime_v1/reference_boundary.py"
REFERENCE_BOUNDARY_SHA256 = "sha256:b347917748a09c73f3befb8d6b8621b2f242a902896e0e80cd170f3fc01c1ac6"
SOURCE_PLAN_ID = "tf00-t2-t3-combined-durable-runtime-route"
SUCCESSOR_PLAN_ID = "tf00-t2-t3-toolchain-artifact-fixture-bounded-runtime-successor"
SHA256 = re.compile(r"^sha256:[0-9a-f]{64}$")
FORBIDDEN_IMPORTS = {
    "socket",
    "sqlite3",
    "subprocess",
    "temporalio",
    "urllib",
    "requests",
}
FORBIDDEN_CALLS = {
    "Popen",
    "check_call",
    "check_output",
    "run",
    "system",
    "create_subprocess_exec",
    "create_subprocess_shell",
}
FORBIDDEN_FIXTURE_KEYS = {"fixture_set_id", "failure_injection", "authority_boundary"}


class VerificationError(ValueError):
    pass


def fail(message):
    raise VerificationError("T2/T3 runtime correction verification failed: " + message)


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def strict_json(data):
    def pairs_hook(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                fail("duplicate JSON key: %s" % key)
            value[key] = item
        return value

    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=pairs_hook)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        fail("invalid JSON: %s" % error)
    if not isinstance(value, dict):
        fail("JSON root must be an object")
    return value


def checked_file(path):
    info = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(info.st_mode):
        fail("non-regular file: %s" % path)
    data = path.read_bytes()
    if not data.endswith(b"\n") or b"\r" in data or b"\x00" in data:
        fail("invalid text bytes: %s" % path)
    data.decode("utf-8")
    return data


def assert_static_inputs(root):
    manifest_data = checked_file(root / STATIC_MANIFEST)
    if digest(manifest_data) != STATIC_MANIFEST_SHA256:
        fail("static candidate manifest digest drift")
    reference_data = checked_file(root / REFERENCE_BOUNDARY)
    if digest(reference_data) != REFERENCE_BOUNDARY_SHA256:
        fail("reference boundary digest drift")
    manifest = strict_json(manifest_data)
    if manifest.get("state") != "preexecution-blocked":
        fail("static candidate state drift")
    return manifest, reference_data


def reference_observation_fields(data):
    try:
        tree = ast.parse(data.decode("utf-8"))
    except SyntaxError as error:
        fail("reference boundary syntax error: %s" % error)
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            continue
        if node.targets[0].id == "OBSERVATION_ONLY_FIELDS":
            try:
                value = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError) as error:
                fail("reference observation projection is not literal: %s" % error)
            if not isinstance(value, tuple) or not all(isinstance(item, str) for item in value):
                fail("reference observation projection shape drift")
            return list(value)
    fail("reference observation projection missing")


def assert_source_is_non_runnable(data):
    try:
        tree = ast.parse(data.decode("utf-8"))
    except SyntaxError as error:
        fail("Python syntax error: %s" % error)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = {alias.name.split(".")[0] for alias in node.names}
            if names & FORBIDDEN_IMPORTS:
                fail("forbidden import: %s" % sorted(names & FORBIDDEN_IMPORTS))
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] in FORBIDDEN_IMPORTS:
                fail("forbidden import: %s" % node.module)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in FORBIDDEN_CALLS:
                fail("forbidden call: %s" % node.func.attr)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FORBIDDEN_CALLS:
                fail("forbidden call: %s" % node.func.id)


def assert_exact_keys(value, expected, label):
    if set(value) != set(expected):
        fail("%s key set drift" % label)


def expected_cli(manifest):
    cli = manifest["mature_candidate"]["cli"]
    return {
        "version": cli["version"],
        "artifact_name": cli["artifact"]["name"],
        "artifact_sha256": cli["artifact"]["sha256"],
        "artifact_url": cli["artifact"]["url"],
        "embedded_server_version": cli["embedded_server_version"],
        "license": cli["license"],
        "acquisition_state": "not-granted",
    }


def expected_sdk(manifest):
    sdk = manifest["mature_candidate"]["python_sdk"]
    return {
        "package": sdk["package"],
        "version": sdk["version"],
        "requires_python": sdk["requires_python"],
        "artifact_name": sdk["artifact"]["name"],
        "artifact_sha256": sdk["artifact"]["sha256"],
        "artifact_url": sdk["artifact"]["url"],
        "license": sdk["license"],
        "acquisition_state": "not-granted",
    }


def expected_topology(manifest):
    topology = manifest["mature_candidate"]["topology"]
    persistence = topology["persistence"]
    return {
        "platform": topology["platform"],
        "namespace": topology["namespace"],
        "task_queues": topology["task_queues"],
        "listeners": topology["listeners"],
        "database_path": persistence["database_path"],
        "database_mode": persistence["mode"],
        "schema_upgrade": persistence["schema_upgrade"],
    }


def verify(root, package_override=None):
    package_root = root / "feasibility/tf00/t2_t3_runtime_v2"
    if package_override is None:
        if not package_root.is_dir() or package_root.is_symlink():
            fail("candidate namespace absent or unsafe")
        actual = {
            str(path.relative_to(package_root))
            for path in package_root.rglob("*")
            if path.is_file() or path.is_symlink()
        }
        if actual != set(PACKAGE_FILES):
            fail("candidate namespace inventory drift")
        package = {name: checked_file(package_root / name) for name in PACKAGE_FILES}
    else:
        if set(package_override) != set(PACKAGE_FILES):
            fail("candidate projection inventory drift")
        package = dict(package_override)
        for name, data in package.items():
            if not isinstance(data, bytes):
                fail("candidate projection must contain bytes: %s" % name)

    locks = strict_json(package["LOCKS.json"])
    t2 = strict_json(package["fixture_t2.json"])
    t3 = strict_json(package["fixture_t3.json"])
    manifest, reference_data = assert_static_inputs(root)
    reference_fields = reference_observation_fields(reference_data)

    if locks.get("schema") != "veronica-tf00-t2-t3-runtime-candidate-lock-v2":
        fail("lock schema drift")
    if locks.get("candidate_id") != "tf00-t2-t3-runtime-candidate-v2":
        fail("candidate identity drift")
    if locks.get("state") != "preexecution-blocked":
        fail("candidate state drift")
    if locks.get("static_manifest_sha256") != STATIC_MANIFEST_SHA256:
        fail("static manifest binding drift")
    if locks.get("reference_boundary_sha256") != REFERENCE_BOUNDARY_SHA256:
        fail("reference boundary binding drift")

    authority = locks.get("authority", {})
    expected_authority = manifest["authority"]
    assert_exact_keys(
        authority,
        set(expected_authority) | {"source_plan_id", "successor_plan_id"},
        "authority",
    )
    for key, value in expected_authority.items():
        if authority.get(key) != value:
            fail("authority drift: %s" % key)
    if authority.get("source_plan_id") != SOURCE_PLAN_ID:
        fail("source plan provenance drift")
    if authority.get("successor_plan_id") != SUCCESSOR_PLAN_ID:
        fail("successor plan provenance drift")

    authorization = locks.get("authorization", {})
    expected_authorization = {
        "artifact_acquisition": "not-granted",
        "bp05": "not-granted",
        "commit": "not-granted",
        "credential": "not-granted",
        "fixture_execution": "not-granted",
        "install": "not-granted",
        "official_source_research": "not-consumed",
        "result_publication": "not-granted",
        "runtime": "not-granted",
        "runtime_network": "not-granted",
        "technical_candidate_write": "consumed",
    }
    if authorization != expected_authorization:
        fail("authorization phase or side-effect lock drift")

    toolchain = locks.get("toolchain", {})
    assert_exact_keys(
        toolchain,
        {"host_python_observed", "required_task_local_python", "task_local_python_state", "temporal_cli", "temporal_python_sdk"},
        "toolchain",
    )
    if toolchain["host_python_observed"] != manifest["host_observation"]["active_python"]:
        fail("host Python observation drift")
    if toolchain["required_task_local_python"] != manifest["mature_candidate"]["python_sdk"]["requires_python"]:
        fail("Python requirement drift")
    if toolchain["task_local_python_state"] != "not-locked":
        fail("task-local Python lock drift")
    if toolchain["temporal_cli"] != expected_cli(manifest):
        fail("Temporal CLI lock drift")
    if toolchain["temporal_python_sdk"] != expected_sdk(manifest):
        fail("Temporal Python SDK lock drift")

    if locks.get("candidate_families") != manifest["candidate_families"]:
        fail("candidate family projection drift")
    if locks.get("comparison") != manifest["comparison"]:
        fail("comparison projection drift")

    topology = locks.get("topology", {})
    if topology != expected_topology(manifest):
        fail("topology projection drift")
    if locks.get("resource_envelope") != manifest["mature_candidate"]["topology"]["resource_envelope"]:
        fail("resource envelope drift")

    evidence = locks.get("evidence", {})
    assert_exact_keys(evidence, {"runs_per_candidate_per_hypothesis", "candidate_families", "runtime_observation_only", "T2", "T3"}, "evidence")
    if evidence["runs_per_candidate_per_hypothesis"] != manifest["comparison"]["runs_per_candidate_per_hypothesis"]:
        fail("run count projection drift")
    if evidence["candidate_families"] != manifest["candidate_families"]:
        fail("evidence family projection drift")
    if evidence["runtime_observation_only"] != reference_fields:
        fail("observation-only projection drift")

    all_ids = []
    for hypothesis, fixture in (("T2", t2), ("T3", t3)):
        expected = manifest["hypotheses"][hypothesis]
        entry = evidence[hypothesis]
        assert_exact_keys(entry, {"fixtures", "authority_fields", "veto_codes", "observation_schema", "reducer_record", "run_ids"}, "evidence.%s" % hypothesis)
        for key in ("fixtures", "authority_fields", "veto_codes", "observation_schema", "reducer_record"):
            if entry[key] != expected[key]:
                fail("evidence %s projection drift: %s" % (hypothesis, key))
        if entry["run_ids"] != expected["candidate_run_ids"]:
            fail("evidence %s run-ID projection drift" % hypothesis)
        assert_exact_keys(fixture, {"schema", "hypothesis", "observation_schema", "reducer_record", "authority_fields", "veto_codes", "fixtures", "run_ids", "execution_state"}, "fixture.%s" % hypothesis)
        if fixture["hypothesis"] != hypothesis:
            fail("fixture hypothesis drift: %s" % hypothesis)
        if fixture["schema"] != "veronica-tf00-%s-fixture-contract-v2" % hypothesis.lower():
            fail("fixture schema drift: %s" % hypothesis)
        if fixture["execution_state"] != "future-runtime-implementation-not-authored":
            fail("fixture execution state drift: %s" % hypothesis)
        for key in ("fixtures", "authority_fields", "veto_codes", "observation_schema", "reducer_record"):
            if fixture[key] != expected[key]:
                fail("fixture %s projection drift: %s" % (hypothesis, key))
        if fixture["run_ids"] != expected["candidate_run_ids"]:
            fail("fixture run-ID projection drift: %s" % hypothesis)
        if set(fixture) & FORBIDDEN_FIXTURE_KEYS:
            fail("unbound fixture key present: %s" % sorted(set(fixture) & FORBIDDEN_FIXTURE_KEYS))
        for family in manifest["candidate_families"]:
            ids = fixture["run_ids"][family]
            if len(ids) != 3 or len(set(ids)) != 3:
                fail("run count or uniqueness drift: %s/%s" % (hypothesis, family))
            all_ids.extend(ids)

    if len(all_ids) != len(set(all_ids)):
        fail("run identity overlaps across hypotheses or families")
    if locks.get("runtime_outputs") != []:
        fail("runtime output present")
    content_digests = locks.get("content_digests", {})
    if set(content_digests) != set(HASHED_FILES):
        fail("technical candidate digest inventory drift")
    for name in HASHED_FILES:
        recorded = content_digests[name]
        if not SHA256.fullmatch(recorded):
            fail("invalid content digest: %s" % name)
        if recorded != digest(package[name]):
            fail("technical candidate content digest drift: %s" % name)

    for name in ("run_t2_t3.py", "verify_runtime_candidate.py", "tests/test_runtime_candidate.py"):
        assert_source_is_non_runnable(package[name])
    if b"network_performed" not in package["run_t2_t3.py"] or b"runtime-authorization-not-granted" not in package["run_t2_t3.py"]:
        fail("fail-closed runner boundary absent")

    return {
        "candidate_id": locks["candidate_id"],
        "state": "passed",
        "candidate_state": locks["state"],
        "network_performed": False,
        "runtime_outputs": 0,
        "technical_candidate_write": "consumed",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    args = parser.parse_args()
    print(json.dumps(verify(Path(args.root).resolve()), ensure_ascii=True, sort_keys=True))
