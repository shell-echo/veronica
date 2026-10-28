#!/usr/bin/env python3
"""Verify the isolated F3B1 successor candidate without acquiring artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path


SUCCESSOR_NAMESPACE = "feasibility/tf00/f3b1_successor_r2"
STATIC_FILES = (
    "README.md",
    "FAILURE_PHASE_CONTRACT.md",
    "RUNTIME_LOCK.md",
    "acquire_runtime.py",
    "verify_runtime_unit.py",
    "tests/test_acquire_runtime.py",
    "tests/test_verify_runtime_unit.py",
)
OBSERVATION = "RUNTIME_OBSERVATION.json"
OBSERVATION_DIGEST_BASIS = "canonical-json-with-observation_sha256-omitted"
PHASES = (
    "preflight",
    "connect",
    "request",
    "response-headers",
    "redirect-validation",
    "response-body",
    "artifact-validation",
    "archive-inspection",
    "archive-extraction",
    "runtime-probe",
    "dependency-probe",
    "cleanup",
)
SCOPE_RANKS = {"run": 0, "artifact": 1, "archive": 2, "runtime": 3, "dependency": 4, "cleanup": 5}
PHASE_RANKS = {
    "preflight": 0,
    "connect": 10,
    "request": 20,
    "response-headers": 30,
    "redirect-validation": 40,
    "response-body": 50,
    "artifact-validation": 60,
    "archive-inspection": 10,
    "archive-extraction": 20,
    "runtime-probe": 10,
    "dependency-probe": 20,
    "cleanup": 10,
}
BOUND_VALUES = (
    "veronica-blueprint-kernel-v1-revision-0024",
    "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
    "veronica-repository-owner",
    "acc91327-c65a-45dd-a99b-c8e9f7ce74d0",
    "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332",
)
ARTIFACT_LOCK_SHA256 = "8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
EXPECTED_ARTIFACT_IDS = (
    "temporal-cli-1.8.2-darwin-arm64",
    "cpython-3.14.7-20260814-darwin-arm64",
    "temporalio-1.31.0-cp310-abi3-darwin-arm64",
    "nexus-rpc-1.4.0-py3-none-any",
    "protobuf-7.36.0-py3-none-any",
    "types-protobuf-7.35.1.20260825-py3-none-any",
    "typing-extensions-4.16.0-py3-none-any",
)
EXPECTED_COMMANDS = (
    "listener-snapshot-before",
    "temporal-cli-version",
    "python-version",
    "offline-hash-install",
    "distribution-import-version",
    "offline-pip-check",
    "listener-snapshot-after",
)
EXPECTED_DISTRIBUTIONS = {
    "nexus-rpc": "1.4.0",
    "protobuf": "7.36.0",
    "temporalio": "1.31.0",
    "types-protobuf": "7.35.1.20260825",
    "typing-extensions": "4.16.0",
}
EXPECTED_VERSIONS = {
    "cli": "1.8.2",
    "embedded_server": "1.31.2",
    "python": "3.14.7",
    "temporalio": "1.31.0",
    "distributions": EXPECTED_DISTRIBUTIONS,
}
EXPECTED_ARTIFACTS = {
    "temporal-cli-1.8.2-darwin-arm64": (39311507, "dacdc3587682c04cf27e67c8878ca2d755230b6ad63c0c6ebddd7348ae90ed94", "github.com", 1),
    "cpython-3.14.7-20260814-darwin-arm64": (26507457, "423717c485b9ee7822590b9d973c1b5fb2cda0fe43448ab82a3d44f823bd329c", "github.com", 1),
    "temporalio-1.31.0-cp310-abi3-darwin-arm64": (14037187, "abbfb486ba00053ccfa57c9c38b38f80f5dbfd08c67beb7a621515a57a9b9e9b", "files.pythonhosted.org", 0),
    "nexus-rpc-1.4.0-py3-none-any": (29645, "14c953d3519113f8ccec533a9efdb6b10c28afef75d11cdd6d422640c40b3a49", "files.pythonhosted.org", 0),
    "protobuf-7.36.0-py3-none-any": (177024, "53374d53fc29a67f7dbbf0ade47d7526a0f0137bf0f9c90e48d8a60790ef748c", "files.pythonhosted.org", 0),
    "types-protobuf-7.35.1.20260825-py3-none-any": (86412, "5be41ee0ffcd2bf36e8b66cb90e58631f7bcf7cd31083b75de780f1218c96173", "files.pythonhosted.org", 0),
    "typing-extensions-4.16.0-py3-none-any": (45571, "481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8", "files.pythonhosted.org", 0),
}
EXPECTED_FINAL_PATHS = {
    "temporal-cli-1.8.2-darwin-arm64": "/github-production-release-asset/559700601/6e8fa200-6b71-4e27-a1f3-970099d0bebb",
    "cpython-3.14.7-20260814-darwin-arm64": "/github-production-release-asset/162334160/c2675dbc-3ec0-418f-83f2-cb32f38f5a2a",
    "temporalio-1.31.0-cp310-abi3-darwin-arm64": "/packages/d6/d9/4655fc5d7ea662aac2af972e114ffeae45800bcded5ca3d31b2bcd99179d/temporalio-1.31.0-cp310-abi3-macosx_11_0_arm64.whl",
    "nexus-rpc-1.4.0-py3-none-any": "/packages/11/52/6327a5f4fda01207205038a106a99848a41c83e933cd23ea2cab3d2ebc6c/nexus_rpc-1.4.0-py3-none-any.whl",
    "protobuf-7.36.0-py3-none-any": "/packages/01/c3/629999e78d46c1115c11886d51c6bd68c17ce4a944f1ea3e153a91316a33/protobuf-7.36.0-py3-none-any.whl",
    "types-protobuf-7.35.1.20260825-py3-none-any": "/packages/8f/2d/029d9846615bfeb872c3bd2ddaa030caf1e26ddc2aaeb24ca01cc1821761/types_protobuf-7.35.1.20260825-py3-none-any.whl",
    "typing-extensions-4.16.0-py3-none-any": "/packages/49/d3/b8441a820a491ddfc024b0b0cf0393375b75ea13866d9c66727e54c2fc80/typing_extensions-4.16.0-py3-none-any.whl",
}


class VerificationError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise VerificationError(message)


def checked_root(root: Path) -> Path:
    absolute = Path(os.path.abspath(os.fspath(root)))
    details = absolute.lstat()
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("root is not a regular directory")
    return absolute


def checked_bytes(path: Path, text: bool = True) -> bytes:
    details = path.lstat()
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        fail(f"invalid file: {path}")
    data = path.read_bytes()
    if text:
        if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
            fail(f"invalid UTF-8/LF: {path}")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as error:
            raise VerificationError(f"not UTF-8: {path}") from error
    return data


def canonical_json_bytes(document: dict, omit_observation_digest: bool = False) -> bytes:
    value = dict(document)
    if omit_observation_digest:
        value.pop("observation_sha256", None)
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def observation_digest(document: dict) -> str:
    return "sha256:" + hashlib.sha256(canonical_json_bytes(document, True)).hexdigest()


def _phase_key(event: dict) -> tuple[int, int, int, int]:
    try:
        return (
            SCOPE_RANKS[event["scope"]],
            int(event["item_ordinal"]),
            int(event["hop_ordinal"]),
            PHASE_RANKS[event["phase"]],
        )
    except (KeyError, TypeError, ValueError) as error:
        raise VerificationError("unknown or malformed phase") from error


def validate_phase_events(events: list[dict]) -> None:
    """Validate the complete published run-level graph, fail-closed."""
    if not isinstance(events, list) or not events:
        fail("phase events missing")
    previous_key: tuple[int, int, int, int] | None = None
    previous: dict | None = None
    artifact_items: dict[int, list[dict]] = {}
    archive_items: dict[int, list[dict]] = {}
    for event in events:
        if not isinstance(event, dict) or set(event) != {"scope", "item_ordinal", "hop_ordinal", "phase"}:
            fail("phase event fields mismatch")
        if event["phase"] not in PHASES or event["scope"] not in SCOPE_RANKS:
            fail("unknown phase")
        if not isinstance(event["item_ordinal"], int) or isinstance(event["item_ordinal"], bool) or event["item_ordinal"] < 0:
            fail("invalid item ordinal")
        if not isinstance(event["hop_ordinal"], int) or isinstance(event["hop_ordinal"], bool) or event["hop_ordinal"] not in (0, 1):
            fail("invalid hop ordinal")
        key = _phase_key(event)
        if previous_key is not None and key <= previous_key:
            fail("phase order is not strictly increasing")
        if previous is not None and event["scope"] != previous["scope"]:
            allowed_next = {
                "run": "artifact",
                "artifact": "archive",
                "archive": "runtime",
                "runtime": "dependency",
                "dependency": "cleanup",
            }
            if allowed_next.get(previous["scope"]) != event["scope"]:
                fail("phase scope transition skipped or moved backwards")
        scope = event["scope"]
        if scope == "run":
            if event != {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}:
                fail("run phase graph mismatch")
        elif scope == "artifact":
            artifact_items.setdefault(event["item_ordinal"], []).append(event)
        elif scope == "archive":
            archive_items.setdefault(event["item_ordinal"], []).append(event)
        elif event != {"scope": scope, "item_ordinal": 0, "hop_ordinal": 0, "phase": f"{scope}-probe" if scope in ("runtime", "dependency") else "cleanup"}:
            fail("single phase scope graph mismatch")
        previous_key = key
        previous = event
    if events[0] != {"scope": "run", "item_ordinal": 0, "hop_ordinal": 0, "phase": "preflight"}:
        fail("preflight must be first")
    if sum(event["scope"] == "run" for event in events) != 1:
        fail("run phase repeated")
    if sorted(artifact_items) != list(range(7)):
        fail("artifact ordinals must be exactly 0..6")
    for item_events in artifact_items.values():
        phases = [(item["hop_ordinal"], item["phase"]) for item in item_events]
        if phases not in (
            [(0, "connect"), (0, "request"), (0, "response-headers"), (0, "response-body"), (0, "artifact-validation")],
            [(0, "connect"), (0, "request"), (0, "response-headers"), (0, "redirect-validation"),
             (1, "connect"), (1, "request"), (1, "response-headers"), (1, "response-body"), (1, "artifact-validation")],
        ):
            fail("artifact phase transition mismatch")
    if sorted(archive_items) != [0, 1]:
        fail("archive ordinals must be exactly 0..1")
    for item_events in archive_items.values():
        if [(item["hop_ordinal"], item["phase"]) for item in item_events] != [
            (0, "archive-inspection"), (0, "archive-extraction")
        ]:
            fail("archive phase transition mismatch")
    if [event["scope"] for event in events][-3:] != ["runtime", "dependency", "cleanup"]:
        fail("terminal phase sequence mismatch")


def exact_tree(root: Path, expect_observation: bool) -> dict[str, bytes]:
    package = root / SUCCESSOR_NAMESPACE
    if package.is_symlink() or not package.is_dir():
        fail("successor package directory missing")
    expected = set(STATIC_FILES)
    if expect_observation:
        expected.add(OBSERVATION)
    actual: set[str] = set()
    directories: set[str] = set()
    for item in package.rglob("*"):
        relative = item.relative_to(package).as_posix()
        if item.is_file() or item.is_symlink():
            actual.add(relative)
        elif item.is_dir():
            directories.add(relative)
    if actual != expected or directories != {"tests"}:
        fail("successor exact tree mismatch")
    return {relative: checked_bytes(package / relative, text=relative != OBSERVATION) for relative in expected}


def verify_static_contract(contents: dict[str, bytes]) -> None:
    contract = contents["FAILURE_PHASE_CONTRACT.md"].decode("utf-8")
    for value in (
        "tf00-f3b1-successor-failure-phase-v2",
        "artifact-loop` and `archive-loop",
        "canonical-json-with-observation_sha256-omitted",
        "at most one 302 redirect",
        "unknown phase, skipped edge",
    ):
        if value not in contract:
            fail(f"contract text missing: {value}")
    lock = contents["RUNTIME_LOCK.md"].decode("utf-8")
    for value in BOUND_VALUES + ("80194803", "Whole F3B1 wall deadline: 1200 seconds", "2 GiB aggregate task-local scratch"):
        if value not in lock:
            fail(f"runtime lock boundary missing: {value}")


def verify_helper_constants(contents: dict[str, bytes], package: Path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("successor_acquire_verify", package / "acquire_runtime.py")
    if spec is None or spec.loader is None:
        fail("cannot load successor helper")
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    if (
        tuple(module.PHASES) != PHASES
        or module.OBSERVATION_DIGEST_BASIS != OBSERVATION_DIGEST_BASIS
        or module.SCOPE_RANKS != SCOPE_RANKS
        or module.PHASE_RANKS != PHASE_RANKS
    ):
        fail("phase or digest constants drift")
    if tuple(module.FAILURE_CODES) != (
        "deadline", "io-error", "protocol-error", "validation-error", "resource-limit", "cleanup-error", "unknown-phase"
    ):
        fail("failure code constants drift")
    if module.SUCCESSOR_NAMESPACE != SUCCESSOR_NAMESPACE or module.CONTRACT_ID != "tf00-f3b1-successor-failure-phase-v2":
        fail("successor identity drift")
    if module.ARTIFACT_LOCK_SHA256 != ARTIFACT_LOCK_SHA256 or module.TOTAL_DOWNLOAD_BYTES != 80_194_803:
        fail("artifact lock boundary drift")
    return module


def _expected_provenance(contents: dict[str, bytes] | None) -> dict:
    if contents is None:
        return {
            "namespace": SUCCESSOR_NAMESPACE,
            "contract_id": "tf00-f3b1-successor-failure-phase-v2",
            "helper_sha256": None,
            "contract_sha256": None,
            "runtime_lock_sha256": None,
            "verifier_sha256": None,
            "tests_sha256": None,
            "artifact_lock_sha256": ARTIFACT_LOCK_SHA256,
        }
    return {
        "namespace": SUCCESSOR_NAMESPACE,
        "contract_id": "tf00-f3b1-successor-failure-phase-v2",
        "helper_sha256": hashlib.sha256(contents["acquire_runtime.py"]).hexdigest(),
        "contract_sha256": hashlib.sha256(contents["FAILURE_PHASE_CONTRACT.md"]).hexdigest(),
        "runtime_lock_sha256": hashlib.sha256(contents["RUNTIME_LOCK.md"]).hexdigest(),
        "verifier_sha256": hashlib.sha256(contents["verify_runtime_unit.py"]).hexdigest(),
        "tests_sha256": {
            relative: hashlib.sha256(contents[relative]).hexdigest()
            for relative in ("tests/test_acquire_runtime.py", "tests/test_verify_runtime_unit.py")
        },
        "artifact_lock_sha256": ARTIFACT_LOCK_SHA256,
    }


def _verify_artifact_lock(root: Path | None) -> dict[str, tuple[int, str, str, int]]:
    if root is None:
        return EXPECTED_ARTIFACTS
    lock_path = root / "feasibility/tf00/f3/artifacts.lock.json"
    lock_bytes = checked_bytes(lock_path)
    if hashlib.sha256(lock_bytes).hexdigest() != ARTIFACT_LOCK_SHA256:
        fail("artifact lock Digest mismatch")
    try:
        lock = json.loads(lock_bytes)
    except json.JSONDecodeError as error:
        raise VerificationError("artifact lock JSON malformed") from error
    artifacts = lock.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) != 7 or tuple(item.get("id") for item in artifacts) != EXPECTED_ARTIFACT_IDS:
        fail("artifact lock identity mismatch")
    if sum(item.get("size", 0) for item in artifacts) != 80_194_803 or lock.get("embedded_server", {}).get("version") != "1.31.2":
        fail("artifact lock boundary mismatch")
    observed = {}
    for item in artifacts:
        observed[item["id"]] = (
            item["size"],
            item["sha256"],
            "github.com" if item["id"] in EXPECTED_ARTIFACT_IDS[:2] else "files.pythonhosted.org",
            1 if item["id"] in EXPECTED_ARTIFACT_IDS[:2] else 0,
        )
    if observed != EXPECTED_ARTIFACTS:
        fail("artifact lock content mismatch")
    return observed


def _verify_observation(data: bytes, contents: dict[str, bytes] | None = None, root: Path | None = None) -> None:
    try:
        document = json.loads(data)
    except json.JSONDecodeError as error:
        raise VerificationError("observation JSON malformed") from error
    if not isinstance(document, dict):
        fail("observation root is not an object")
    if data != canonical_json_bytes(document):
        fail("observation is not canonical sorted JSON")
    expected_root = {
        "artifacts", "bindings", "cleanup", "commands", "deviations", "environment", "extraction",
        "observation_digest_basis", "observation_kind", "observation_sha256", "phases", "provenance",
        "schema_version", "versions",
    }
    if set(document) != expected_root:
        fail("observation root fields mismatch")
    if type(document["schema_version"]) is not int or document["schema_version"] != 1 or document["observation_kind"] != "tf00-f3b1-runtime-version-inspection-v1":
        fail("observation identity mismatch")
    if document["observation_digest_basis"] != OBSERVATION_DIGEST_BASIS or document["observation_sha256"] != observation_digest(document):
        fail("observation digest mismatch")
    if document["deviations"] != []:
        fail("observation contains deviation")
    if document["bindings"] != {
        "acceptance_authority": BOUND_VALUES[2],
        "acceptance_record_digest": BOUND_VALUES[4],
        "acceptance_record_identity": BOUND_VALUES[3],
        "artifact_lock_digest": "sha256:" + ARTIFACT_LOCK_SHA256,
        "blueprint_digest": BOUND_VALUES[1],
        "blueprint_revision": BOUND_VALUES[0],
        "f1_families": {"T2": ["temporal-server", "python-state-machine-reference"], "T3": ["temporal-server", "python-state-machine-reference"]},
    }:
        fail("observation bindings mismatch")
    locked = _verify_artifact_lock(root)
    artifacts = document["artifacts"]
    if not isinstance(artifacts, list) or not all(isinstance(item, dict) for item in artifacts) or tuple(item.get("artifact_id") for item in artifacts) != EXPECTED_ARTIFACT_IDS:
        fail("observation artifact order mismatch")
    for item in artifacts:
        if set(item) != {"artifact_id", "final_host", "final_path", "initial_host", "redirect_count", "sha256", "size"}:
            fail("observation artifact fields mismatch")
        expected_size, expected_sha, initial_host, redirect_count = locked[item["artifact_id"]]
        expected_final_host = "release-assets.githubusercontent.com" if redirect_count else initial_host
        if type(item["size"]) is not int or type(item["redirect_count"]) is not int or item["size"] != expected_size or item["sha256"] != expected_sha or item["initial_host"] != initial_host or item["redirect_count"] != redirect_count or item["final_host"] != expected_final_host:
            fail("observation artifact binding mismatch")
        if item["final_path"] != EXPECTED_FINAL_PATHS[item["artifact_id"]]:
            fail("observation artifact final path mismatch")
    commands = document["commands"]
    if not isinstance(commands, list) or not all(isinstance(item, dict) for item in commands) or tuple(item.get("id") for item in commands) != EXPECTED_COMMANDS:
        fail("observation command order mismatch")
    for command in commands:
        if set(command) != {"exit_code", "id", "output_digest"} or type(command["exit_code"]) is not int or command["exit_code"] != 0 or not isinstance(command["output_digest"], str) or not DIGEST_RE.fullmatch(command["output_digest"]):
            fail("observation command fields mismatch")
    environment = document["environment"]
    if not isinstance(environment, dict) or set(environment) != {"architecture", "effective_user", "host_os", "host_os_release"} or environment["architecture"] != "arm64" or environment["host_os"] != "Darwin" or environment["effective_user"] != "non-root" or not isinstance(environment["host_os_release"], str) or not environment["host_os_release"]:
        fail("observation environment mismatch")
    extraction = document["extraction"]
    if not isinstance(extraction, list) or not all(isinstance(item, dict) for item in extraction) or tuple(item.get("artifact_id") for item in extraction) != EXPECTED_ARTIFACT_IDS[:2]:
        fail("observation extraction order mismatch")
    for item in extraction:
        if set(item) != {"artifact_id", "expanded_bytes", "member_count"} or not isinstance(item["member_count"], int) or isinstance(item["member_count"], bool) or not 0 < item["member_count"] <= 20_000 or not isinstance(item["expanded_bytes"], int) or isinstance(item["expanded_bytes"], bool) or not 0 < item["expanded_bytes"] <= 768 * 1024**2:
            fail("observation extraction fields mismatch")
    if sum(item["expanded_bytes"] for item in extraction) > 1024**3 or document["versions"] != EXPECTED_VERSIONS:
        fail("observation versions or extraction cap mismatch")
    cleanup = document["cleanup"]
    expected_cleanup = {
        "artifact_process_groups_empty": True,
        "child_invocations": 7,
        "global_state_unchanged": True,
        "listener_snapshot_unchanged": True,
        "scratch_removed": True,
        "service_command_executed": False,
    }
    if not isinstance(cleanup, dict) or set(cleanup) != set(expected_cleanup) or type(cleanup.get("child_invocations")) is not int:
        fail("observation cleanup proof mismatch")
    for key, expected in expected_cleanup.items():
        if key == "child_invocations":
            if cleanup[key] != expected:
                fail("observation child invocation count mismatch")
        elif type(cleanup[key]) is not bool or cleanup[key] is not expected:
            fail("observation cleanup boolean type/value mismatch")
    phases = document["phases"]
    if not isinstance(phases, dict) or set(phases) != {"events", "failures"} or phases["failures"] != []:
        fail("phase observation mismatch")
    validate_phase_events(phases["events"])
    provenance = document["provenance"]
    expected_provenance = _expected_provenance(contents)
    if not isinstance(provenance, dict) or set(provenance) != set(expected_provenance) or provenance["namespace"] != SUCCESSOR_NAMESPACE or provenance["contract_id"] != expected_provenance["contract_id"]:
        fail("provenance fields mismatch")
    for key in ("helper_sha256", "contract_sha256", "runtime_lock_sha256", "verifier_sha256", "artifact_lock_sha256"):
        if not isinstance(provenance[key], str) or not re.fullmatch(r"[0-9a-f]{64}", provenance[key]) or (expected_provenance[key] is not None and provenance[key] != expected_provenance[key]):
            fail("provenance digest mismatch")
    tests_digest = provenance["tests_sha256"]
    if not isinstance(tests_digest, dict) or set(tests_digest) != {"tests/test_acquire_runtime.py", "tests/test_verify_runtime_unit.py"}:
        fail("test provenance fields mismatch")
    for key, value in tests_digest.items():
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value) or (expected_provenance["tests_sha256"] is not None and value != expected_provenance["tests_sha256"][key]):
            fail("test provenance digest mismatch")
    serialized = json.dumps(document, sort_keys=True)
    if any(forbidden in serialized for forbidden in ("RunOutcome", "CandidateDisposition", "HypothesisDisposition", "/private/tmp/", "/var/folders/", "https://", "Location", "Authorization")):
        fail("observation contains forbidden output or temporary path")


def verify_observation(data: bytes, contents: dict[str, bytes] | None = None, root: Path | None = None) -> None:
    try:
        if contents is None:
            fail("provenance source contents required")
        _verify_observation(data, contents, root)
    except VerificationError:
        raise
    except (AttributeError, KeyError, IndexError, TypeError, ValueError) as error:
        raise VerificationError("observation malformed shape") from error


def run_unit_tests(root: Path, package: Path) -> None:
    environment = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C", "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(package)}
    for test in (package / "tests/test_acquire_runtime.py", package / "tests/test_verify_runtime_unit.py"):
        completed = subprocess.run([sys.executable, str(test)], cwd=root, env=environment, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False, timeout=120)
        if completed.returncode != 0:
            fail(f"successor unit test failed: {test.name}\n{completed.stdout}")


def verify(root: Path, run_tests: bool = True, expect_observation: bool | None = None) -> None:
    root = checked_root(root)
    package = root / SUCCESSOR_NAMESPACE
    if expect_observation is None:
        expect_observation = (package / OBSERVATION).exists()
    contents = exact_tree(root, expect_observation)
    verify_static_contract(contents)
    helper = verify_helper_constants(contents, package)
    try:
        helper.load_artifact_lock(root)
    except Exception as error:
        raise VerificationError(f"helper artifact lock validation failed: {type(error).__name__}") from error
    _verify_artifact_lock(root)
    if expect_observation:
        verify_observation(contents[OBSERVATION], contents, root)
    if run_tests:
        run_unit_tests(root, package)
    print("TF00 F3B1 successor technical candidate verified; no acquisition or service execution")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--pre-acquisition", action="store_true")
    args = parser.parse_args()
    try:
        verify(args.root, run_tests=not args.skip_tests, expect_observation=False if args.pre_acquisition else None)
    except (VerificationError, OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SystemExit(f"TF00 F3B1 successor verification failed: {error}") from error
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
