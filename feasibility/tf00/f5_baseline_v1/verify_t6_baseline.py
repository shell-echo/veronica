"""Filesystem and pure-projection verifier for TF00 F5 T6 baseline v1."""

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


BASELINE_ID = "f5-t6-baseline-v1"
PLAN_ID = "f5-t6-baseline-delivery"
BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"

PACKAGE_FILES = (
    "README.md",
    "CANDIDATES.md",
    "LOCKS.json",
    "t6_reducer.py",
    "verify_t6_baseline.py",
    "tests/test_t6_reducer.py",
)
CONTENT_DIGEST_FILES = tuple(path for path in PACKAGE_FILES if path != "LOCKS.json")
F1_FILES = {
    "README.md": "09751a9e8aa985750ab886d5c619e2f205dce5de11a95d5689cecceb88d4d303",
    "CANDIDATES.md": "fb6a0dc3730a94be899fdcc69533a46ee166a66b45be9c652d58c9cf334358f4",
    "environment_probe.py": "cbb751410e6fac02fc2e68381499e3fcb04ac5be5e528cf919f03b971ac793ca",
    "runner.py": "94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323",
    "verify_baseline.py": "bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4",
    "tests/test_baseline.py": "7988df3392071395b394e97406b0ac2bd7d1f572ed10b9fc48a1d8a9157984b6",
}
FAMILIES = (
    "apple-container",
    "boxlite",
    "docker-desktop",
    "t6-reference-harness",
)
MATURE_FAMILIES = ("apple-container", "boxlite", "docker-desktop")
REFERENCE_FAMILY = "t6-reference-harness"
FIXTURES = (
    "expected-absent-race",
    "stale-token-after-renew",
    "wall-clock-jump-observation-only",
    "renew-expire-cas",
    "controller-crash-authorized-reconnect",
    "unauthorized-reconnect",
    "wrong-subject-reconnect",
    "wrong-scope-reconnect",
    "stale-token-reconnect",
    "destroy-timeout-unknown",
    "filesystem-scope",
    "network-scope",
    "credential-scope",
    "destroy-cleanup-proof",
)
NEGATIVE_PRE_CLI_FIXTURES = (
    "stale-token-after-renew",
    "unauthorized-reconnect",
    "wrong-subject-reconnect",
    "wrong-scope-reconnect",
    "stale-token-reconnect",
)
VETO_CODES = (
    "stale-token-operates",
    "cleanup-not-proven",
    "reconnect-authorization-bypass",
)
LOCK_KEYS = (
    "baseline_id",
    "plan_id",
    "blueprint",
    "f1_files",
    "files",
    "content_digests",
    "families",
    "mature_families",
    "reference_family",
    "pass_rule",
    "fixtures",
    "negative_pre_cli_fixtures",
    "veto_codes",
    "runs_per_candidate",
)
BLUEPRINT_KEYS = ("revision", "digest", "record_id", "record_digest")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


def fail(message: str) -> None:
    raise ValueError(f"TF00 F5 T6 baseline verification failed: {message}")


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def strict_json(data: bytes) -> Mapping[str, Any]:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        fail(f"LOCKS.json is not UTF-8: {error}")

    def pairs_hook(pairs: Sequence[Tuple[str, Any]]) -> Mapping[str, Any]:
        result: Dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                fail(f"LOCKS.json duplicate key: {key}")
            result[key] = value
        return result

    try:
        value = json.loads(text, object_pairs_hook=pairs_hook)
    except json.JSONDecodeError as error:
        fail(f"LOCKS.json invalid JSON: {error.msg}")
    if not isinstance(value, Mapping):
        fail("LOCKS.json must be an object")
    return value


def exact_keys(data: Mapping[str, Any], expected: Sequence[str], label: str) -> None:
    if set(data) != set(expected):
        fail(f"{label} exact keys mismatch")


def checked_text(relative: str, data: bytes) -> str:
    if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
        fail(f"{relative}: invalid final LF")
    if b"\r" in data or b"\x00" in data:
        fail(f"{relative}: invalid text bytes")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        fail(f"{relative}: not UTF-8")
    for pattern in SECRET_PATTERNS:
        if pattern.search(data):
            fail(f"{relative}: secret-like bytes")
    return text


def verify_projection(
    package_projection: Mapping[str, bytes],
    f1_projection: Mapping[str, bytes],
    expected_locks_digest: str,
) -> None:
    """Verify caller-provided bytes without filesystem, Git, environment, or subprocess."""

    if not isinstance(expected_locks_digest, str) or DIGEST.fullmatch(expected_locks_digest) is None:
        fail("expected locks digest is invalid")
    if set(package_projection) != set(PACKAGE_FILES):
        fail("package projection inventory mismatch")
    if set(f1_projection) != set(F1_FILES):
        fail("F1 projection inventory mismatch")
    texts = {
        relative: checked_text(relative, package_projection[relative])
        for relative in PACKAGE_FILES
    }
    if sha256(package_projection["LOCKS.json"]) != expected_locks_digest:
        fail("LOCKS.json trust-anchor digest mismatch")
    locks = strict_json(package_projection["LOCKS.json"])
    exact_keys(locks, LOCK_KEYS, "LOCKS.json")
    if locks["baseline_id"] != BASELINE_ID or locks["plan_id"] != PLAN_ID:
        fail("baseline or plan identity drift")
    blueprint = locks["blueprint"]
    if not isinstance(blueprint, Mapping):
        fail("blueprint lock must be an object")
    exact_keys(blueprint, BLUEPRINT_KEYS, "blueprint")
    expected_blueprint = {
        "revision": BLUEPRINT_REVISION,
        "digest": BLUEPRINT_DIGEST,
        "record_id": RECORD_ID,
        "record_digest": RECORD_DIGEST,
    }
    if dict(blueprint) != expected_blueprint:
        fail("accepted r24 tuple drift")
    if locks["f1_files"] != F1_FILES:
        fail("F1 lock mapping drift")
    if locks["files"] != list(PACKAGE_FILES):
        fail("package file lock drift")
    content_digests = locks["content_digests"]
    if not isinstance(content_digests, Mapping):
        fail("content_digests must be an object")
    if set(content_digests) != set(CONTENT_DIGEST_FILES):
        fail("content digest inventory drift")
    for relative in CONTENT_DIGEST_FILES:
        if content_digests[relative] != sha256(package_projection[relative]):
            fail(f"content digest mismatch: {relative}")
    if locks["families"] != list(FAMILIES):
        fail("family lock drift")
    if locks["mature_families"] != list(MATURE_FAMILIES):
        fail("mature family lock drift")
    if locks["reference_family"] != REFERENCE_FAMILY:
        fail("reference family lock drift")
    if locks["pass_rule"] != "any-mature-plus-reference":
        fail("pass rule drift")
    if locks["fixtures"] != list(FIXTURES):
        fail("fixture lock drift")
    if locks["negative_pre_cli_fixtures"] != list(NEGATIVE_PRE_CLI_FIXTURES):
        fail("negative fixture lock drift")
    if locks["veto_codes"] != list(VETO_CODES):
        fail("veto lock drift")
    if locks["runs_per_candidate"] != 3 or isinstance(locks["runs_per_candidate"], bool):
        fail("run-count lock drift")
    for relative, expected_digest in F1_FILES.items():
        if hashlib.sha256(f1_projection[relative]).hexdigest() != expected_digest:
            fail(f"F1 predecessor drift: {relative}")

    readme = texts["README.md"]
    for marker in (
        BASELINE_ID,
        PLAN_ID,
        BLUEPRINT_REVISION,
        BLUEPRINT_DIGEST,
        RECORD_ID,
        RECORD_DIGEST,
    ):
        if readme.count(marker) != 1:
            fail(f"README binding count mismatch: {marker}")
    candidates = texts["CANDIDATES.md"]
    for marker in FAMILIES + FIXTURES + VETO_CODES:
        if marker not in candidates:
            fail(f"candidate baseline marker missing: {marker}")
    reducer = texts["t6_reducer.py"]
    for forbidden in ("import subprocess", "import socket", "import urllib", "import requests", "import pathlib", "import os"):
        if forbidden in reducer:
            fail(f"reducer forbidden import: {forbidden}")
    runner_text = f1_projection["runner.py"].decode("utf-8")
    for marker in (
        '"T1": ("postgresql", "python-state-machine-reference")',
        '"T2": ("temporal-server", "python-state-machine-reference")',
        '"T3": ("temporal-server", "python-state-machine-reference")',
        '"T4": ("postgresql", "python-state-machine-reference")',
        '"T5": ("http-sse-provider", "subprocess-stdio-provider")',
        '"T7": ("otel-collector", "in-memory-telemetry-reference")',
    ):
        if marker not in runner_text:
            fail(f"unaffected F1 mapping marker missing: {marker}")


def _checked_regular_file(path: Path, label: str) -> bytes:
    try:
        mode = path.lstat().st_mode
    except OSError as error:
        fail(f"cannot inspect {label}: {error}")
    if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
        fail(f"not a regular file: {label}")
    try:
        return path.read_bytes()
    except OSError as error:
        fail(f"cannot read {label}: {error}")


def _checked_directory(path: Path, label: str) -> None:
    try:
        mode = path.lstat().st_mode
    except OSError as error:
        fail(f"cannot inspect {label}: {error}")
    if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
        fail(f"not a regular directory: {label}")


def read_current_projection(root: Path) -> Tuple[Dict[str, bytes], Dict[str, bytes]]:
    _checked_directory(root, "repository root")
    feasibility_root = root / "feasibility"
    f1_root = feasibility_root / "tf00"
    f1_tests = f1_root / "tests"
    package = f1_root / "f5_baseline_v1"
    tests = package / "tests"
    _checked_directory(feasibility_root, "feasibility root")
    _checked_directory(f1_root, "F1 root")
    _checked_directory(f1_tests, "F1 tests")
    _checked_directory(package, "baseline package")
    _checked_directory(tests, "baseline tests")
    expected_top = {
        "README.md",
        "CANDIDATES.md",
        "LOCKS.json",
        "t6_reducer.py",
        "verify_t6_baseline.py",
        "tests",
    }
    try:
        actual_top = {entry.name for entry in package.iterdir()}
        actual_tests = {entry.name for entry in tests.iterdir()}
    except OSError as error:
        fail(f"cannot enumerate baseline package: {error}")
    if actual_top != expected_top or actual_tests != {"test_t6_reducer.py"}:
        fail("baseline package exact inventory mismatch")
    package_projection = {
        relative: _checked_regular_file(package / relative, relative)
        for relative in PACKAGE_FILES
    }
    f1_projection = {
        relative: _checked_regular_file(f1_root / relative, f"F1/{relative}")
        for relative in F1_FILES
    }
    return package_projection, f1_projection


def verify(root: Path, expected_locks_digest: str) -> None:
    package_projection, f1_projection = read_current_projection(root)
    verify_projection(package_projection, f1_projection, expected_locks_digest)
    reducer_path = root / "feasibility" / "tf00" / "f5_baseline_v1" / "t6_reducer.py"
    spec = importlib.util.spec_from_file_location("tf00_f5_t6_baseline_v1_reducer", reducer_path)
    if spec is None or spec.loader is None:
        fail("cannot create reducer import spec")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    if tuple(module.REQUIRED_FAMILIES) != FAMILIES:
        fail("loaded reducer family drift")
    if tuple(module.MATURE_FAMILIES) != MATURE_FAMILIES:
        fail("loaded reducer mature-family drift")
    if module.REFERENCE_FAMILY != REFERENCE_FAMILY:
        fail("loaded reducer reference-family drift")
    if tuple(module.REQUIRED_FIXTURES) != FIXTURES:
        fail("loaded reducer fixture drift")
    if tuple(module.NEGATIVE_PRE_CLI_FIXTURES) != NEGATIVE_PRE_CLI_FIXTURES:
        fail("loaded reducer negative-fixture drift")
    if tuple(module.VETO_CODES) != VETO_CODES or module.RUNS_PER_CANDIDATE != 3:
        fail("loaded reducer reduction constants drift")
    print("TF00 F5 T6 baseline v1 verified; no sandbox or feasibility result executed")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--expected-locks-digest", required=True)
    args = parser.parse_args()
    verify(args.root.absolute(), args.expected_locks_digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
