"""Filesystem-only verifier for the TF00 F1 baseline."""

from __future__ import annotations

import argparse
import re
import stat
import subprocess
import sys
from pathlib import Path


FILES = (
    "README.md",
    "CANDIDATES.md",
    "environment_probe.py",
    "runner.py",
    "verify_baseline.py",
    "tests/test_baseline.py",
)
BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"
FROZEN_REQUIRED_FAMILIES = {
    "T1": ("postgresql", "python-state-machine-reference"),
    "T2": ("temporal-server", "python-state-machine-reference"),
    "T3": ("temporal-server", "python-state-machine-reference"),
    "T4": ("postgresql", "python-state-machine-reference"),
    "T5": ("http-sse-provider", "subprocess-stdio-provider"),
    "T6": ("apple-container", "boxlite"),
    "T7": ("otel-collector", "in-memory-telemetry-reference"),
}
FROZEN_PASS_RULES = {
    "T1": ("any", ("postgresql",)),
    "T2": ("any", ("temporal-server",)),
    "T3": ("any", ("temporal-server",)),
    "T4": ("any", ("postgresql",)),
    "T5": ("all", ("http-sse-provider", "subprocess-stdio-provider")),
    "T6": ("any", ("apple-container", "boxlite")),
    "T7": ("any", ("otel-collector",)),
}
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


def fail(message: str) -> None:
    raise SystemExit(f"TF00 F1 verification failed: {message}")


def checked_file(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        fail(f"non-regular file: {path}")
    data = path.read_bytes()
    if not data or not data.endswith(b"\n") or data.endswith(b"\n\n"):
        fail(f"invalid final LF: {path}")
    if b"\r" in data or b"\x00" in data:
        fail(f"invalid text encoding: {path}")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        fail(f"not UTF-8: {path}")
    for pattern in SECRET_PATTERNS:
        if pattern.search(data):
            fail(f"secret-like bytes: {path}")
    return data


def checked_relative_file(package: Path, relative: str) -> bytes:
    path = package
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        path = path / part
        try:
            mode = path.lstat().st_mode
        except OSError as error:
            fail(f"cannot resolve F1 file {relative}: {error}")
        if stat.S_ISLNK(mode):
            fail(f"symlink path component: {relative}")
        if index < len(parts) - 1 and not stat.S_ISDIR(mode):
            fail(f"non-directory path component: {relative}")
        if index == len(parts) - 1 and not stat.S_ISREG(mode):
            fail(f"non-regular F1 file: {relative}")
    return checked_file(path)


def exact_directory(root: Path, parts: tuple[str, ...]) -> Path:
    path = root
    try:
        root_mode = path.lstat().st_mode
    except OSError as error:
        fail(f"cannot inspect export root: {error}")
    if stat.S_ISLNK(root_mode) or not stat.S_ISDIR(root_mode):
        fail("export root must be a regular directory, not a symlink")
    for part in parts:
        path = path / part
        try:
            mode = path.lstat().st_mode
        except OSError as error:
            fail(f"cannot resolve package directory: {error}")
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            fail(f"package path component must be a regular directory: {part}")
    return path


def verify(root: Path, run_tests: bool = True) -> None:
    package = exact_directory(root, ("feasibility", "tf00"))
    # F1 owns and verifies exactly these six relative files. Independently indexed successor units
    # own their own subdirectories and verifiers; their bytes are neither enumerated nor consumed.
    contents = {relative: checked_relative_file(package, relative) for relative in FILES}
    readme = contents["README.md"].decode("utf-8")
    for expected in (BLUEPRINT_REVISION, BLUEPRINT_DIGEST, RECORD_ID, RECORD_DIGEST):
        if readme.count(expected) != 1:
            fail(f"README must bind exact input once: {expected}")
    candidates = contents["CANDIDATES.md"].decode("utf-8")
    required_candidate_facts = (
        "PostgreSQL",
        "18.6",
        "Temporal Server",
        "v1.31.2",
        "Apple container",
        "1.2.2",
        "1.1.0",
        "BoxLite",
        "0.9.0",
        "OpenTelemetry Collector",
        "v0.159.0",
        "not admitted",
    )
    for expected in required_candidate_facts:
        if expected not in candidates:
            fail(f"candidate research missing: {expected}")
    for hypothesis_id, families in FROZEN_REQUIRED_FAMILIES.items():
        matrix_row = f"| {hypothesis_id} | " + ", ".join(f"`{family}`" for family in families) + " |"
        if candidates.count(matrix_row) != 1:
            fail(f"candidate family matrix mismatch: {hypothesis_id}")

    sys.path.insert(0, str(package))
    try:
        import environment_probe  # type: ignore
        import runner  # type: ignore
    finally:
        sys.path.pop(0)
    observation = environment_probe.collect_environment(root)
    for flag in ("credential_values_read", "network_accessed", "service_started", "listener_bound"):
        if observation.get(flag) is not False:
            fail(f"environment probe unsafe flag: {flag}")
    resources = runner.default_f1_resources()
    resources.validate()
    if runner.FROZEN_REQUIRED_FAMILIES != FROZEN_REQUIRED_FAMILIES:
        fail("runner candidate family matrix drift")
    if runner.FROZEN_PASS_RULES != FROZEN_PASS_RULES:
        fail("runner pass eligibility rules drift")
    if runner.make_fault_schedule(7, 0) == runner.make_fault_schedule(7, 1):
        fail("deterministic schedules must distinguish run index")
    try:
        runner.load_json_strict('{"a":1,"a":2}')
    except runner.ValidationError:
        pass
    else:
        fail("duplicate JSON key did not fail closed")

    if run_tests:
        completed = subprocess.run(
            [
                sys.executable,
                str(package / "tests" / "test_baseline.py"),
            ],
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=60,
            env={
                "PATH": "/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                "LANG": "C",
                "LC_ALL": "C",
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": str(package),
            },
        )
        if completed.returncode != 0:
            fail("unit tests failed:\n" + completed.stdout)
    print("TF00 F1 reproducibility baseline verified; no feasibility conclusion emitted")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args()
    verify(args.root.absolute(), run_tests=not args.skip_tests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
