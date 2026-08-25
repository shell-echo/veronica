"""Verify F2B1 tracked assets and observation without network or build execution."""

from __future__ import annotations

import argparse
import json
import re
import stat
import subprocess
import sys
from pathlib import Path


FILES = (
    "EXECUTION_LOCK.md",
    "acquire_build.py",
    "BUILD_OBSERVATION.json",
    "verify_build_unit.py",
    "tests/test_acquire_build.py",
)
EXPECTED_URL = "https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz"
EXPECTED_SIZE = 29_598_283
EXPECTED_SHA256 = "983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f"
EXPECTED_FLAGS = ("--without-readline", "--without-icu", "--without-zlib")
EXPECTED_VERSIONS = {
    "postgres": "postgres (PostgreSQL) 18.6",
    "initdb": "initdb (PostgreSQL) 18.6",
    "psql": "psql (PostgreSQL) 18.6",
}
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


def fail(message: str) -> None:
    raise SystemExit(f"TF00 F2B1 verification failed: {message}")


def exact_directory(root: Path, parts: tuple[str, ...]) -> Path:
    path = root
    for part in (None, *parts):
        if part is not None:
            path /= part
        try:
            mode = path.lstat().st_mode
        except OSError as error:
            fail(f"cannot resolve package: {error}")
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            fail("root/package path component must be a regular directory")
    return path


def checked_relative_file(package: Path, relative: str) -> bytes:
    path = package
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        path = path / part
        try:
            mode = path.lstat().st_mode
        except OSError as error:
            fail(f"cannot resolve F2B1 file {relative}: {error}")
        if stat.S_ISLNK(mode):
            fail(f"symlink path component: {relative}")
        if index < len(parts) - 1 and not stat.S_ISDIR(mode):
            fail(f"non-directory component: {relative}")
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


def strict_json(data: bytes):
    def hook(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                fail(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    try:
        return json.loads(data, object_pairs_hook=hook)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        fail(f"invalid observation JSON: {error}")


def exact_keys(value, expected, label):
    if not isinstance(value, dict) or set(value) != set(expected):
        fail(f"{label}: exact keys required")


def verify_binary_versions(versions) -> None:
    if versions != EXPECTED_VERSIONS:
        fail("binary versions must match exact command-specific outputs")


def verify(root: Path, run_tests: bool = True) -> None:
    package = exact_directory(root, ("feasibility", "tf00", "f2"))
    contents = {name: checked_relative_file(package, name) for name in FILES}
    lock_text = contents["EXECUTION_LOCK.md"].decode("utf-8")
    script_text = contents["acquire_build.py"].decode("utf-8")
    for value in (EXPECTED_URL, str(EXPECTED_SIZE), EXPECTED_SHA256, "F2B2"):
        if value not in lock_text:
            fail(f"execution lock missing frozen value: {value}")
    for value in (EXPECTED_URL, "29_598_283", EXPECTED_SHA256, *EXPECTED_FLAGS):
        if script_text.count(value) != 1:
            fail(f"build script frozen value mismatch: {value}")
    for value in (
        "MAX_TOTAL_SECONDS = 5_400",
        "MAX_SCRATCH_BYTES = 30 * 1024 * 1024 * 1024",
        "checked_output_path",
        "script_path.parents[3]",
    ):
        if value not in script_text:
            fail(f"build script resource/output guard missing: {value}")
    if 'add_argument("--output"' in script_text:
        fail("build script permits arbitrary output argument")
    for forbidden in ("initdb --auth", "pg_ctl start", "CREATE DATABASE", "docker", "podman"):
        if forbidden in script_text:
            fail(f"build script contains forbidden execution text: {forbidden}")
    observation = strict_json(contents["BUILD_OBSERVATION.json"])
    exact_keys(observation, ("schema_version", "artifact", "build", "binary_versions", "safety", "cleanup"), "observation")
    if observation["schema_version"] != "tf00-f2b1-build-observation-v1":
        fail("unknown observation schema")
    artifact = observation["artifact"]
    exact_keys(artifact, ("url", "size_bytes", "sha256"), "artifact")
    if artifact != {"url": EXPECTED_URL, "size_bytes": EXPECTED_SIZE, "sha256": EXPECTED_SHA256}:
        fail("artifact observation mismatch")
    build = observation["build"]
    exact_keys(
        build,
        (
            "configure_flags",
            "make_jobs",
            "deadline_seconds",
            "scratch_limit_bytes",
            "scratch_peak_bytes",
            "elapsed_seconds_ceil",
            "temporary_prefix",
            "unprivileged",
        ),
        "build",
    )
    if build["configure_flags"] != list(EXPECTED_FLAGS):
        fail("configure flags drift")
    if build["make_jobs"] != 6 or build["temporary_prefix"] is not True or build["unprivileged"] is not True:
        fail("build resource/scope observation invalid")
    if build["deadline_seconds"] != 5400 or build["scratch_limit_bytes"] != 30 * 1024 * 1024 * 1024:
        fail("build hard resource limits invalid")
    peak = build["scratch_peak_bytes"]
    if not isinstance(peak, int) or isinstance(peak, bool) or not 1 <= peak <= build["scratch_limit_bytes"]:
        fail("scratch peak observation invalid")
    if not isinstance(build["elapsed_seconds_ceil"], int) or isinstance(build["elapsed_seconds_ceil"], bool) or not 1 <= build["elapsed_seconds_ceil"] <= 5400:
        fail("build elapsed observation invalid")
    versions = observation["binary_versions"]
    verify_binary_versions(versions)
    safety = observation["safety"]
    expected_safety = {
        "redirect_followed": False,
        "proxy_used": False,
        "credential_values_read": False,
        "cluster_initialized": False,
        "service_started": False,
        "listener_bound": False,
        "database_created": False,
        "disposition_emitted": False,
    }
    if safety != expected_safety:
        fail("unsafe observation flags")
    if observation["cleanup"] != {"temporary_directory_managed": True, "verified_after_context_exit": True}:
        fail("cleanup observation invalid")
    for forbidden in ("RunOutcome", "CandidateDisposition", "HypothesisDisposition"):
        if forbidden in contents["BUILD_OBSERVATION.json"].decode("utf-8"):
            fail("observation contains disposition type")
    if run_tests:
        completed = subprocess.run(
            [sys.executable, str(package / "tests" / "test_acquire_build.py")],
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=60,
            env={
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                "LANG": "C",
                "LC_ALL": "C",
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": str(package),
            },
        )
        if completed.returncode != 0:
            fail("F2B1 unit tests failed:\n" + completed.stdout)
    print("TF00 F2B1 build observation verified; no database or feasibility result")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args()
    verify(args.root.absolute(), run_tests=not args.skip_tests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
