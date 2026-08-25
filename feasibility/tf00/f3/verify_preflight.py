"""Filesystem-only verifier for TF00 F3A; emits no feasibility result."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import subprocess
import sys
from pathlib import Path


FILES = (
    "README.md",
    "LOCKS.md",
    "artifacts.lock.json",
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
EXPECTED_IDS = (
    "temporal-cli-1.8.2-darwin-arm64",
    "cpython-3.14.7-20260814-darwin-arm64",
    "temporalio-1.31.0-cp310-abi3-darwin-arm64",
    "nexus-rpc-1.4.0-py3-none-any",
    "protobuf-7.36.0-py3-none-any",
    "types-protobuf-7.35.1.20260825-py3-none-any",
    "typing-extensions-4.16.0-py3-none-any",
)
LOCK_SHA256 = "8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SECRET_PATTERNS = (
    re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(rb"sk-[A-Za-z0-9]{20,}"),
)


def fail(message: str) -> None:
    raise SystemExit(f"TF00 F3A verification failed: {message}")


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


def exact_directory(root: Path) -> Path:
    path = root
    for part in ("feasibility", "tf00", "f3"):
        if path.is_symlink() or not path.is_dir():
            fail(f"directory path component is not regular: {path}")
        path = path / part
    if path.is_symlink() or not path.is_dir():
        fail("F3A package directory is not regular")
    return path


def checked_relative_file(package: Path, relative: str) -> bytes:
    path = package
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        path = path / part
        try:
            mode = path.lstat().st_mode
        except OSError as error:
            fail(f"cannot resolve F3A file {relative}: {error}")
        if stat.S_ISLNK(mode):
            fail(f"symlink path component: {relative}")
        if index < len(parts) - 1 and not stat.S_ISDIR(mode):
            fail(f"non-directory path component: {relative}")
        if index == len(parts) - 1 and not stat.S_ISREG(mode):
            fail(f"non-regular F3A file: {relative}")
    return checked_file(path)


def verify_lock(data: bytes) -> None:
    if hashlib.sha256(data).hexdigest() != LOCK_SHA256:
        fail("artifact lock byte Digest mismatch")
    try:
        document = json.loads(data)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"artifact lock is not canonical JSON: {error}")
    canonical = (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if data != canonical:
        fail("artifact lock is not canonical sorted JSON")
    if set(document) != {"artifacts", "checked_at", "embedded_server", "schema_version", "target"}:
        fail("artifact lock root fields mismatch")
    if document["schema_version"] != 1 or document["checked_at"] != "2026-08-25":
        fail("artifact lock schema/date mismatch")
    if document["target"] != {"architecture": "arm64", "os": "macos", "python": "3.14.7"}:
        fail("artifact target mismatch")
    if document["embedded_server"] != {
        "cli_source": "https://raw.githubusercontent.com/temporalio/cli/v1.8.2/go.mod",
        "module": "go.temporal.io/server",
        "version": "1.31.2",
    }:
        fail("embedded server binding mismatch")
    artifacts = document["artifacts"]
    if not isinstance(artifacts, list) or tuple(item.get("id") for item in artifacts) != EXPECTED_IDS:
        fail("artifact identities are missing, extra, duplicate or reordered")
    required = {"family", "filename", "id", "license", "role", "sha256", "size", "source", "url", "version"}
    urls = set()
    filenames = set()
    for item in artifacts:
        if not isinstance(item, dict) or set(item) != required:
            fail("artifact fields mismatch")
        if not isinstance(item["size"], int) or isinstance(item["size"], bool) or item["size"] < 1:
            fail("artifact size must be a positive integer")
        if not isinstance(item["sha256"], str) or not SHA256.fullmatch(item["sha256"]):
            fail("artifact SHA-256 malformed")
        if not isinstance(item["url"], str) or not item["url"].startswith("https://"):
            fail("artifact URL must use HTTPS")
        if item["url"] in urls or item["filename"] in filenames:
            fail("artifact URL or filename duplicated")
        if not all(isinstance(item[key], str) and item[key] for key in required - {"size"}):
            fail("artifact string field empty")
        urls.add(item["url"])
        filenames.add(item["filename"])


def verify(root: Path, run_tests: bool = True) -> None:
    package = exact_directory(root)
    actual_files = set()
    actual_directories = set()
    for path in package.rglob("*"):
        if path.is_file() or path.is_symlink():
            actual_files.add(path.relative_to(package).as_posix())
        elif path.is_dir():
            actual_directories.add(path.relative_to(package).as_posix())
    if actual_files != set(FILES):
        fail("F3A files are missing, extra or replaced")
    if actual_directories != {"tests"}:
        fail("F3A directories are missing, extra or replaced")
    contents = {relative: checked_relative_file(package, relative) for relative in FILES}
    readme = contents["README.md"].decode("utf-8")
    for value in BOUND_VALUES:
        if readme.count(value) != 1:
            fail(f"README input binding mismatch: {value}")
    for value in (
        "`temporal-server`",
        "`python-state-machine-reference`",
        "only `temporal-server`",
        "F3B1 remains unauthorized",
    ):
        if value not in readme:
            fail(f"README boundary missing: {value}")
    verify_lock(contents["artifacts.lock.json"])
    model = contents["reference_model.py"].decode("utf-8")
    for forbidden in ("RunOutcome", "CandidateDisposition", "HypothesisDisposition"):
        if forbidden in model:
            fail("reference model must not emit TF00 disposition types")
    if run_tests:
        completed = subprocess.run(
            [sys.executable, str(package / "tests" / "test_reference_model.py")],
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
    print("TF00 F3A preflight verified; no download, execution, or feasibility result")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args()
    verify(args.root.absolute(), run_tests=not args.skip_tests)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
