"""Verify F2B3 reference execution and T1/T4 reduction without Git or side effects."""

from __future__ import annotations

import argparse
import re
import stat
import subprocess
import sys
from pathlib import Path

from reference_experiment import generate_observation
from reduce_results import build_result_from_values, bytes_digest, strict_json
from verify_database_unit import verify as verify_database
from verify_preflight import verify as verify_preflight

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))
from verify_baseline import verify as verify_baseline


FILES = (
    "REDUCTION_LOCK.md",
    "reference_experiment.py",
    "REFERENCE_OBSERVATION.json",
    "reduce_results.py",
    "F2_RESULT.json",
    "verify_reduction.py",
    "tests/test_reduction.py",
)
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


def fail(message: str) -> None:
    raise SystemExit(f"TF00 F2B3 verification failed: {message}")


def require_exact(actual, expected, label: str) -> None:
    if actual != expected:
        fail(f"{label} is not exact")


def checked_file(package: Path, relative: str) -> bytes:
    path = package
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        path /= part
        try:
            mode = path.lstat().st_mode
        except OSError as error:
            fail(f"cannot resolve {relative}: {error}")
        if stat.S_ISLNK(mode):
            fail(f"symlink path component: {relative}")
        if index < len(parts) - 1 and not stat.S_ISDIR(mode):
            fail(f"non-directory path component: {relative}")
        if index == len(parts) - 1 and not stat.S_ISREG(mode):
            fail(f"non-regular file: {relative}")
    data = path.read_bytes()
    if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
        fail(f"invalid final LF: {relative}")
    if b"\r" in data or b"\x00" in data:
        fail(f"invalid text bytes: {relative}")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        fail(f"not UTF-8: {relative}")
    for pattern in SECRET_PATTERNS:
        if pattern.search(data):
            fail(f"secret-like bytes: {relative}")
    return data


def verify(root: Path, run_tests: bool = True) -> None:
    package = root
    try:
        root_mode = package.lstat().st_mode
    except OSError as error:
        fail(f"cannot inspect root: {error}")
    if stat.S_ISLNK(root_mode) or not stat.S_ISDIR(root_mode):
        fail("root must be a regular directory")
    for part in ("feasibility", "tf00", "f2"):
        package /= part
        mode = package.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            fail("package path components must be regular directories")
    contents = {relative: checked_file(package, relative) for relative in FILES}
    lock = contents["REDUCTION_LOCK.md"].decode("utf-8")
    for value in (
        "python-state-machine-reference-v1",
        "receipt-attempt-binding-unobservable",
        "dispatch-protected-observation-unobservable",
        "CandidateRecord.disposition()",
        "derive_hypothesis()",
        "does not select PostgreSQL",
    ):
        if value not in lock:
            fail(f"reduction lock missing boundary: {value}")

    verify_baseline(root, run_tests=False)
    verify_preflight(root, run_tests=False)
    verify_database(root, run_tests=False)
    postgres_bytes = (package / "POSTGRES_OBSERVATION.json").read_bytes()
    reference_bytes = contents["REFERENCE_OBSERVATION.json"]
    result_bytes = contents["F2_RESULT.json"]
    postgres = strict_json(postgres_bytes, "PostgreSQL observation")
    reference = strict_json(reference_bytes, "reference observation")
    result = strict_json(result_bytes, "F2 result")
    expected_reference = generate_observation()
    require_exact(reference, expected_reference, "reference observation")
    require_exact(generate_observation(), expected_reference, "repeated reference observation")
    expected_result = build_result_from_values(
        postgres,
        reference,
        bytes_digest(postgres_bytes),
        bytes_digest(reference_bytes),
    )
    require_exact(result, expected_result, "F2 F1-derived reduction")
    raw = result_bytes.decode("utf-8")
    reference_raw = reference_bytes.decode("utf-8")
    for forbidden in (
        "PublicationInboxModel", "DispatchModel", "ConsumerCommit", "DispatchRevision",
        "GateResult", "EvidenceBundle", "technology_selection", "BP05Authorization",
    ):
        if forbidden in raw or forbidden in reference_raw:
            fail(f"private or unauthorized result content: {forbidden}")

    if run_tests:
        completed = subprocess.run(
            [sys.executable, str(package / "tests" / "test_reduction.py")],
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=90,
            env={
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                "LANG": "C", "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": str(package),
            },
        )
        if completed.returncode != 0:
            fail("F2B3 unit tests failed:\n" + completed.stdout)
    print("TF00 F2B3 T1/T4 reduction verified; no technology selection or Gate result")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args()
    verify(args.root.absolute(), run_tests=not args.skip_tests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
