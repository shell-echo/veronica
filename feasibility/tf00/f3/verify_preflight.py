"""Filesystem-only verifier for TF00 F3A; emits no feasibility result."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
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
F1_FILES = (
    "README.md",
    "CANDIDATES.md",
    "environment_probe.py",
    "runner.py",
    "verify_baseline.py",
    "tests/test_baseline.py",
)
R24_PACKAGE = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024"
BOUND_VALUES = (
    "veronica-blueprint-kernel-v1-revision-0024",
    "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
    "veronica-repository-owner",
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
EXECUTABLE_INPUT_SHA256 = {
    "feasibility/tf00/runner.py": (
        "94835c5ddc79220cf2b0075ae285224297e84e812ce5022efcf4519df25f9323"
    ),
    "feasibility/tf00/verify_baseline.py": (
        "bf2dfb56dca8d342d32b3ab6071e27c7966183760a409989f6800faf81d8bab4"
    ),
    f"{R24_PACKAGE}/verify_revision.py": (
        "04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d"
    ),
}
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


def load_module(path: Path, name: str, expected_sha256: str):
    data = checked_file(path)
    if hashlib.sha256(data).hexdigest() != expected_sha256:
        fail(f"executable verifier input byte Digest mismatch: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        fail(f"cannot load required verifier input: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    except (OSError, ImportError, SyntaxError) as error:
        fail(f"cannot execute required verifier input {path}: {error}")
    finally:
        sys.modules.pop(name, None)
    return module


def verify_f1_inputs(root: Path) -> None:
    package = exact_directory_at(root, ("feasibility", "tf00"), "F1 package")
    contents = {relative: checked_relative_file(package, relative) for relative in F1_FILES}
    expected_families = (
        "temporal-server",
        "python-state-machine-reference",
    )
    expected_pass_rule = ("any", ("temporal-server",))
    candidates = contents["CANDIDATES.md"].decode("utf-8")
    for hypothesis in ("T2", "T3"):
        row = f"| {hypothesis} | `temporal-server`, `python-state-machine-reference` |"
        if candidates.count(row) != 1:
            fail(f"F1 candidate family row drift: {hypothesis}")
    runner = load_module(
        package / "runner.py",
        "_tf00_f3_runner_input",
        EXECUTABLE_INPUT_SHA256["feasibility/tf00/runner.py"],
    )
    baseline = load_module(
        package / "verify_baseline.py",
        "_tf00_f3_baseline_input",
        EXECUTABLE_INPUT_SHA256["feasibility/tf00/verify_baseline.py"],
    )
    for source, label in ((runner, "runner"), (baseline, "baseline verifier")):
        for hypothesis in ("T2", "T3"):
            if source.FROZEN_REQUIRED_FAMILIES.get(hypothesis) != expected_families:
                fail(f"F1 {label} family mapping drift: {hypothesis}")
            if source.FROZEN_PASS_RULES.get(hypothesis) != expected_pass_rule:
                fail(f"F1 {label} pass rule drift: {hypothesis}")
    if (
        baseline.BLUEPRINT_REVISION,
        baseline.BLUEPRINT_DIGEST,
        baseline.RECORD_ID,
        baseline.RECORD_DIGEST,
    ) != (BOUND_VALUES[0], BOUND_VALUES[1], BOUND_VALUES[3], BOUND_VALUES[4]):
        fail("F1 accepted input tuple drift")


def exact_directory_at(root: Path, parts: tuple[str, ...], label: str) -> Path:
    path = root
    try:
        mode = path.lstat().st_mode
    except OSError as error:
        fail(f"cannot inspect {label} root: {error}")
    if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
        fail(f"{label} root is not a regular directory")
    for part in parts:
        path = path / part
        try:
            mode = path.lstat().st_mode
        except OSError as error:
            fail(f"cannot resolve {label}: {error}")
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            fail(f"{label} path component is not a regular directory")
    return path


def verify_r24_input(root: Path) -> None:
    package = exact_directory_at(root, tuple(Path(R24_PACKAGE).parts), "r24 package")
    verifier = load_module(
        package / "verify_revision.py",
        "_tf00_f3_r24_input",
        EXECUTABLE_INPUT_SHA256[f"{R24_PACKAGE}/verify_revision.py"],
    )
    arguments = argparse.Namespace(
        root=str(root),
        expected_revision_id=BOUND_VALUES[0],
        expected_blueprint_digest=BOUND_VALUES[1],
        require_accepted=True,
        trusted_authority_id=BOUND_VALUES[2],
        trusted_record_id=BOUND_VALUES[3],
        trusted_record_digest=BOUND_VALUES[4],
        self_test=False,
    )
    try:
        metadata, adrs, digest = verifier.verify_candidate(arguments)
        record = verifier.checked_bytes(
            verifier.exact_path(
                root.resolve(strict=True),
                f"{verifier.CANONICAL_PACKAGE_PATH}/ACCEPTANCE_RECORD",
                "AcceptanceRecord",
                False,
            ),
            "AcceptanceRecord",
        )
        authority, record_id, record_digest = verifier.parse_record(
            record, metadata.revision_id, digest, adrs
        )
    except (verifier.VerificationError, OSError) as error:
        fail(f"r24 strict accepted-consumption failed: {error}")
    if (authority, record_id, record_digest) != (
        BOUND_VALUES[2],
        BOUND_VALUES[3],
        BOUND_VALUES[4],
    ):
        fail("r24 trusted tuple mismatch")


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
    if not isinstance(artifacts, list) or tuple(
        item.get("id") for item in artifacts
    ) != EXPECTED_IDS:
        fail("artifact identities are missing, extra, duplicate or reordered")
    required = {
        "family",
        "filename",
        "id",
        "license",
        "role",
        "sha256",
        "size",
        "source",
        "url",
        "version",
    }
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
    verify_f1_inputs(root)
    verify_r24_input(root)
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
