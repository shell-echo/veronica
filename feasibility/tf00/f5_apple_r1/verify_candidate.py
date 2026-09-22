"""Filesystem-only verifier for the seven-file U3 candidate."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import Any


STATIC_FILES = (
    "README.md",
    "LOCKS.json",
    "reference_harness.py",
    "apple_adapter.py",
    "run_t6_apple.py",
    "verify_candidate.py",
    "tests/test_candidate.py",
)
RUNTIME_OUTPUTS = ("F5_APPLE_OBSERVATION.json", "F5_APPLE_RESULT.json")
FORBIDDEN_SOURCE_MARKERS = ("os.system(", "shell=True", "launchctl", "container registry login", "container registry logout")


class VerificationError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _no_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise VerificationError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicate_pairs)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise VerificationError(f"invalid JSON: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise VerificationError(f"JSON root must be an object: {path}")
    return value


def verify(root: Path, expected_locks_digest: str | None = None) -> dict[str, Any]:
    root = Path(root).resolve()
    package = root / "feasibility" / "tf00" / "f5_apple_r1"
    if not package.is_dir() or package.is_symlink():
        raise VerificationError("candidate directory is missing or symlinked")
    for relative in STATIC_FILES:
        path = package / relative
        if path.is_symlink() or not path.is_file():
            raise VerificationError(f"missing or non-regular static file: {relative}")
        path.read_text(encoding="utf-8")
    actual_files = {str(path.relative_to(package)) for path in package.rglob("*") if path.is_file() and not path.is_symlink()}
    if actual_files != set(STATIC_FILES):
        raise VerificationError(f"static file inventory mismatch: {sorted(actual_files)}")
    for output in RUNTIME_OUTPUTS:
        if (package / output).exists() or (root / output).exists() or (root / "feasibility" / "tf00" / output).exists():
            raise VerificationError(f"runtime output must be absent: {output}")
    locks = load_json(package / "LOCKS.json")
    if locks.get("schema") != "veronica.tf00.t6.apple-static-locks.v1":
        raise VerificationError("unexpected lock schema")
    if locks.get("external_manifest_binds_lock_file") is not True:
        raise VerificationError("external lock binding is missing")
    if locks.get("runtime_outputs") != list(RUNTIME_OUTPUTS):
        raise VerificationError("runtime output list is not exact")
    if locks.get("no_retry") is not True:
        raise VerificationError("no-retry invariant is missing")
    content_digests = locks.get("content_digests")
    if not isinstance(content_digests, dict) or set(content_digests) != set(STATIC_FILES) - {"LOCKS.json"}:
        raise VerificationError("LOCKS.json must bind exactly the other six static files")
    for relative, expected in content_digests.items():
        actual = sha256_file(package / relative)
        if expected != actual:
            raise VerificationError(f"content digest mismatch: {relative}")
    if expected_locks_digest and expected_locks_digest != sha256_file(package / "LOCKS.json"):
        raise VerificationError("LOCKS.json trust anchor mismatch")
    for relative in STATIC_FILES:
        if relative.endswith(".py") and relative != "verify_candidate.py":
            source = (package / relative).read_text(encoding="utf-8")
            ast.parse(source, filename=relative)
            if any(marker in source for marker in FORBIDDEN_SOURCE_MARKERS):
                raise VerificationError(f"forbidden source marker in {relative}")
    if locks.get("baseline", {}).get("fixtures", []) != list(__import__("reference_harness").FIXTURES):
        raise VerificationError("fixture list drift")
    if locks.get("baseline", {}).get("runs_per_candidate") != 3:
        raise VerificationError("run count drift")
    return {"static_files": len(STATIC_FILES), "runtime_outputs": "absent", "candidate_id": locks.get("candidate_id"), "locks_sha256": sha256_file(package / "LOCKS.json")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--expected-locks-digest")
    args = parser.parse_args(argv)
    result = verify(args.root, args.expected_locks_digest)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
