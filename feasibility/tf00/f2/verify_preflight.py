"""Filesystem-only verifier for TF00 F2A; emits no feasibility result."""

from __future__ import annotations

import argparse
import re
import stat
import subprocess
import sys
from pathlib import Path


FILES = (
    "README.md",
    "LOCKS.md",
    "reference_model.py",
    "verify_preflight.py",
    "tests/test_reference_model.py",
)
BOUND_VALUES = (
    "veronica-blueprint-kernel-v1-revision-0024",
    "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
    "acc91327-c65a-45dd-a99b-c8e9f7ce74d0",
    "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332",
)
ARTIFACT = "postgresql-18.6.tar.gz"
ARTIFACT_SHA256 = "983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f"
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


def fail(message: str) -> None:
    raise SystemExit(f"TF00 F2A verification failed: {message}")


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
            fail(f"cannot resolve F2A file {relative}: {error}")
        if stat.S_ISLNK(mode):
            fail(f"symlink path component: {relative}")
        if index < len(parts) - 1 and not stat.S_ISDIR(mode):
            fail(f"non-directory path component: {relative}")
        if index == len(parts) - 1 and not stat.S_ISREG(mode):
            fail(f"non-regular F2A file: {relative}")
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
    package = exact_directory(root, ("feasibility", "tf00", "f2"))
    contents = {relative: checked_relative_file(package, relative) for relative in FILES}
    readme = contents["README.md"].decode("utf-8")
    for value in BOUND_VALUES:
        if readme.count(value) != 1:
            fail(f"README input binding mismatch: {value}")
    locks = contents["LOCKS.md"].decode("utf-8")
    for value in (ARTIFACT, ARTIFACT_SHA256, "not admitted", "F2B unauthorized"):
        if value not in locks:
            fail(f"artifact lock missing: {value}")
    forbidden = ("RunOutcome", "CandidateDisposition", "HypothesisDisposition")
    model = contents["reference_model.py"].decode("utf-8")
    if any(value in model for value in forbidden):
        fail("reference model must not emit TF00 disposition types")

    if run_tests:
        completed = subprocess.run(
            [
                sys.executable,
                str(package / "tests" / "test_reference_model.py"),
            ],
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
            fail("unit tests failed:\n" + completed.stdout)
    print("TF00 F2A preflight verified; no download, execution, or feasibility result")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args()
    verify(args.root.absolute(), run_tests=not args.skip_tests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
