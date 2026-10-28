#!/usr/bin/env python3
"""Run one bounded, candidate-private no-record terminal diagnostic."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import signal
import ssl
import stat
import subprocess
import sys
import tempfile
import time
import types
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

sys.dont_write_bytecode = True

CANDIDATE_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_norecord_r3"
HELPER_NAMESPACE = "feasibility/tf00/f3b1_successor_r4"
R4_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_r4"
R24_NAMESPACE = "spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024"
R24_VERIFIER_SHA256 = "04873bd06ad680f146b2cae6d678a7fc51f6f281487960926f272954bbfcc64d"
F3A_ARTIFACT_LOCK_SHA256 = "8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
F3B1_HELPER_SHA256 = "727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf"
F3B1_CONTRACT_SHA256 = "5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88"
F3B1_RUNTIME_LOCK_SHA256 = "3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db"
F3B1_VERIFIER_SHA256 = "cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760"
F3B1_TEST_EXECUTE_SHA256 = "e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7"
F3B1_TEST_VERIFY_SHA256 = "ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233"
R4_RUNNER_SHA256 = "df5a7ea671e14de692ea16483b5db29d27bd9d9d9970a36f273c6e4d84eba7fa"
R4_LOCK_SHA256 = "597f267b143479309b43d2c6d5a1cd454e4912cef8d84613998015e26f4fc7a5"
BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
ACCEPTANCE_AUTHORITY = "veronica-repository-owner"
ACCEPTANCE_RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
ACCEPTANCE_RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"
RECORD_KIND = "tf00-f3b2-transfer-no-record-terminal-reason-v1"
RECORD_DIGEST_BASIS = "canonical-json-with-record_sha256-omitted"
RECORD_FILENAME = "NO_RECORD_TERMINAL_REASON.json"
LEGACY_RECORD_FILENAME = "TRANSFER_FAILURE_RECORD.json"
OUTER_DEADLINE_SECONDS = 1560
TOTAL_ARTIFACT_BYTES = 80_194_803
REVIEW_GATE_KEYS = ("project_control", "previous_candidate", "dispatch", "technical_candidate")
STATIC_FILES = (
    "README.md",
    "TERMINAL_REASON_CONTRACT.md",
    "NO_RECORD_DIAGNOSTIC_LOCK.md",
    "execute_no_record_diagnostic.py",
    "verify_no_record_diagnostic_unit.py",
    "tests/test_execute_no_record_diagnostic.py",
    "tests/test_verify_no_record_diagnostic_unit.py",
)
# Filled from the frozen plan manifest after the r3 files are finalized. The entrypoint is
# validated by the static review gate; these values protect every other static file before helper
# load.
CANDIDATE_VERIFIER_SHA256 = "afc64b7526082c04d980a2f616a3f30498db598bd4ef5dd31c67221591375385"
EXPECTED_CANDIDATE_STATIC_SHA256 = {
    "README.md": "423ab57ffbc3605f83f4e56a371b38a6e9f95f55ed1028bf6d1ee1489e776f73",
    "TERMINAL_REASON_CONTRACT.md": "21abc76a5a658845cb6ae414b727d2727b8d7b6c2cdd023addbb3239055080cf",
    "NO_RECORD_DIAGNOSTIC_LOCK.md": "3886d94a239d765d91f711b8ea6b70ee914f24fe91a2720915e44bfea59935ff",
    "tests/test_execute_no_record_diagnostic.py": "295245c254e9fde5bfe720d70baca28032c6022a1e51ae052fb3e6b1e09531b5",
    "tests/test_verify_no_record_diagnostic_unit.py": "da209646dd40798b6754298a2cca1caaa415a4e64a0c0b7bf4a6fd8cfd800eab",
}
ARTIFACT_IDS = (
    "temporal-cli-1.8.2-darwin-arm64",
    "cpython-3.14.7-20260814-darwin-arm64",
    "temporalio-1.31.0-cp310-abi3-darwin-arm64",
    "nexus-rpc-1.4.0-py3-none-any",
    "protobuf-7.36.0-py3-none-any",
    "types-protobuf-7.35.1.20260825-py3-none-any",
    "typing-extensions-4.16.0-py3-none-any",
)
TERMINAL_REGIONS = (
    "cli-argument", "signal-setup", "preflight", "acquisition-before-record",
    "cleanup-or-signal-restoration", "post-cleanup-proof",
    "record-construction-publication-rollback", "unexpected-main-result", "unknown",
)
TERMINAL_CODES = (
    "argument-error", "signal-setup-error", "preflight-error", "acquisition-unrecordable",
    "cleanup-error", "proof-error", "publication-or-rollback-error", "unexpected-result", "unknown",
)
PAIR_BY_REGION = {
    "cli-argument": "argument-error",
    "signal-setup": "signal-setup-error",
    "preflight": "preflight-error",
    "acquisition-before-record": "acquisition-unrecordable",
    "cleanup-or-signal-restoration": "cleanup-error",
    "post-cleanup-proof": "proof-error",
    "record-construction-publication-rollback": "publication-or-rollback-error",
    "unexpected-main-result": "unexpected-result",
    "unknown": "unknown",
}
RECORDABLE_REGIONS = {"signal-setup", "preflight", "acquisition-before-record"}
SHA256_RE = re.compile(r"\Asha256:[0-9a-f]{64}\Z")


class DiagnosticError(RuntimeError):
    """A local failure whose text is never persisted."""


@dataclass
class LifecycleState:
    root: Path
    parent: Path
    root_identity: tuple[int, int]
    parent_identity: tuple[int, int]
    children: list[Any] = field(default_factory=list)
    descriptors: list[int] = field(default_factory=list)
    parent_fd: int | None = None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(data: bytes) -> str:
    return "sha256:" + sha256_bytes(data)


def canonical_json_bytes(document: Mapping[str, Any], *, omit_record_digest: bool = False) -> bytes:
    value = dict(document)
    if omit_record_digest:
        value.pop("record_sha256", None)
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def checked_bytes(path: Path) -> bytes:
    try:
        details = path.lstat()
        data = path.read_bytes()
    except OSError as error:
        raise DiagnosticError("required path is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        raise DiagnosticError("required path is not a regular file")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise DiagnosticError("required path is not UTF-8") from error
    if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
        raise DiagnosticError("required path has invalid line endings")
    return data


def checked_root(root: Path) -> Path:
    absolute = Path(os.path.abspath(os.fspath(root)))
    try:
        details = absolute.lstat()
    except OSError as error:
        raise DiagnosticError("repository root is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        raise DiagnosticError("repository root is not a directory")
    return absolute.resolve(strict=True)


def safe_path(root: Path, relative: str, *, directory: bool = False) -> Path:
    base = checked_root(root)
    parts = PurePosixPath(relative).parts
    if not parts or PurePosixPath(relative).is_absolute() or ".." in parts:
        raise DiagnosticError("path is outside the repository")
    current = base
    for index, part in enumerate(parts):
        current = current / part
        try:
            details = current.lstat()
        except OSError as error:
            raise DiagnosticError("protected path is missing") from error
        if stat.S_ISLNK(details.st_mode):
            raise DiagnosticError("protected path contains a symlink")
        if index < len(parts) - 1 and not stat.S_ISDIR(details.st_mode):
            raise DiagnosticError("protected path component is not a directory")
    details = current.lstat()
    if directory and not stat.S_ISDIR(details.st_mode):
        raise DiagnosticError("protected path is not a directory")
    if not directory and (not stat.S_ISREG(details.st_mode) or details.st_nlink != 1):
        raise DiagnosticError("protected path is not a regular file")
    return current


def verify_candidate_static_files(root: Path) -> None:
    for relative, expected in EXPECTED_CANDIDATE_STATIC_SHA256.items():
        path = safe_path(root, f"{CANDIDATE_NAMESPACE}/{relative}")
        if sha256_bytes(checked_bytes(path)) != expected:
            raise DiagnosticError("candidate static Digest mismatch")


def load_module(path: Path, name: str, expected_sha256: str | None = None) -> types.ModuleType:
    data = checked_bytes(path)
    if expected_sha256 is not None and sha256_bytes(data) != expected_sha256:
        raise DiagnosticError("immutable source Digest mismatch")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(data, str(path), "exec", dont_inherit=True)
        exec(code, module.__dict__)
    except Exception as error:
        sys.modules.pop(name, None)
        raise DiagnosticError("source module could not be loaded") from error
    sys.modules.pop(name, None)
    return module


def validate_scratch_parent(parent: Path) -> Path:
    absolute = Path(os.path.abspath(os.fspath(parent)))
    try:
        details = absolute.lstat()
    except OSError as error:
        raise DiagnosticError("scratch parent is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        raise DiagnosticError("scratch parent is not a directory")
    if details.st_mode & 0o777 != 0o700 or not absolute.name.startswith("veronica-tf00-caller-"):
        raise DiagnosticError("scratch parent is not private task-local storage")
    temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
    resolved = absolute.resolve(strict=True)
    try:
        relative = resolved.relative_to(temp_root)
    except ValueError as error:
        raise DiagnosticError("scratch parent is outside platform temporary storage") from error
    if resolved.parent != temp_root or not relative.parts:
        raise DiagnosticError("scratch parent must be a direct task-local temporary child")
    current = temp_root
    for part in relative.parts:
        current = current / part
        if stat.S_ISLNK(current.lstat().st_mode):
            raise DiagnosticError("scratch parent contains a symlink ancestor")
    if resolved == Path.cwd().resolve() or resolved == checked_root(Path.cwd()):
        raise DiagnosticError("scratch parent overlaps repository")
    return resolved


def validate_gates(gates: Mapping[str, str]) -> None:
    if tuple(gates.keys()) != REVIEW_GATE_KEYS or any(gates[key] != "0/0/0" for key in REVIEW_GATE_KEYS):
        raise DiagnosticError("review gates are not exact")


def guard(deadline: float, message: str = "outer lifecycle deadline expired") -> None:
    if time.monotonic() >= deadline:
        raise DiagnosticError(message)


def _signal_handler(state: dict[str, bool], _signum: int, _frame: Any) -> None:
    state["interrupted"] = True


def install_signal_handlers(state: dict[str, bool]) -> dict[int, Any]:
    previous: dict[int, Any] = {}
    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.getsignal(signum)
            signal.signal(signum, lambda s, f, state=state: _signal_handler(state, s, f))
    except BaseException as error:
        rollback_error: BaseException | None = None
        for signum, handler in reversed(tuple(previous.items())):
            try:
                signal.signal(signum, handler)
            except BaseException as rollback:
                rollback_error = rollback
        if rollback_error is not None:
            raise DiagnosticError("signal setup rollback failed") from rollback_error
        raise DiagnosticError("signal setup failed") from error
    return previous


def restore_signal_handlers(previous: Mapping[int, Any], deadline: float) -> None:
    guard(deadline, "signal restoration deadline expired")
    failure: BaseException | None = None
    for signum in (signal.SIGTERM, signal.SIGINT):
        if signum not in previous:
            continue
        guard(deadline, "signal restoration deadline expired")
        try:
            signal.signal(signum, previous[signum])
        except BaseException as error:
            failure = error
    if failure is not None:
        raise DiagnosticError("signal restoration failed") from failure


def block_control_signals() -> set[int]:
    if not hasattr(signal, "pthread_sigmask"):
        raise DiagnosticError("controlled signal masking is unavailable")
    return set(signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM}))


def pending_control_signals() -> set[int]:
    if not hasattr(signal, "sigpending"):
        raise DiagnosticError("pending signal inspection is unavailable")
    try:
        pending = set(signal.sigpending())
    except BaseException as error:
        raise DiagnosticError("pending signal inspection failed") from error
    return pending & {signal.SIGINT, signal.SIGTERM}


def restore_signal_mask(previous: set[int]) -> None:
    if not hasattr(signal, "pthread_sigmask"):
        raise DiagnosticError("controlled signal masking is unavailable")
    signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def _identity(path: Path) -> tuple[int, int]:
    details = path.lstat()
    return details.st_dev, details.st_ino


def create_lifecycle_state(parent: Path, deadline: float | None = None) -> LifecycleState:
    if deadline is None:
        deadline = time.monotonic() + 5
    parent_fd: int | None = None
    root_fd: int | None = None
    root_name: str | None = None
    root_identity: tuple[int, int] | None = None
    parent_identity: tuple[int, int] | None = None
    retain_parent_fd = False
    try:
        guard(deadline, "lifecycle setup deadline expired")
        parent_fd = os.open(parent, _directory_open_flags())
        parent_stat = os.fstat(parent_fd)
        if not stat.S_ISDIR(parent_stat.st_mode) or parent_stat.st_mode & 0o777 != 0o700:
            raise DiagnosticError("caller scratch parent is not private")
        parent_identity = (parent_stat.st_dev, parent_stat.st_ino)
        for _ in range(64):
            guard(deadline, "lifecycle setup deadline expired")
            candidate = "veronica-no-record-" + secrets.token_hex(12)
            try:
                os.mkdir(candidate, mode=0o700, dir_fd=parent_fd)
            except FileExistsError:
                continue
            root_name = candidate
            break
        if root_name is None:
            raise DiagnosticError("lifecycle root name allocation failed")
        try:
            root_fd = os.open(root_name, _directory_open_flags(), dir_fd=parent_fd)
            root_stat = os.fstat(root_fd)
        except BaseException:
            try:
                root_stat = os.stat(root_name, dir_fd=parent_fd, follow_symlinks=False)
                if stat.S_ISDIR(root_stat.st_mode):
                    root_identity = (root_stat.st_dev, root_stat.st_ino)
            except OSError:
                pass
            raise
        root_identity = (root_stat.st_dev, root_stat.st_ino)
        if not stat.S_ISDIR(root_stat.st_mode) or root_stat.st_mode & 0o777 != 0o700:
            raise DiagnosticError("lifecycle root is not private")
        state = LifecycleState(
            root=parent / root_name, parent=parent, root_identity=root_identity,
            parent_identity=parent_identity, parent_fd=parent_fd,
        )
        retain_parent_fd = True
        return state
    except BaseException as error:
        if root_name is not None and parent_fd is not None and root_identity is not None:
            try:
                if root_fd is None:
                    root_fd = os.open(root_name, _directory_open_flags(), dir_fd=parent_fd)
                current = os.fstat(root_fd)
                if (current.st_dev, current.st_ino) != root_identity:
                    raise DiagnosticError("lifecycle root identity changed during setup rollback")
                _remove_tree_fd(root_fd, deadline)
                os.rmdir(root_name, dir_fd=parent_fd)
            except BaseException:
                pass
        raise DiagnosticError("lifecycle setup failed") from error
    finally:
        if root_fd is not None:
            try:
                os.close(root_fd)
            except OSError:
                pass
        if parent_fd is not None and not retain_parent_fd:
            try:
                os.close(parent_fd)
            except OSError:
                pass


def _directory_open_flags() -> int:
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return flags


def _identity_preserving_remove(
    directory_fd: int, name: str, expected: os.stat_result, *, directory: bool,
) -> None:
    """Remove an entry only through a platform primitive that binds its identity."""
    # Darwin/POSIX exposes no compare-and-delete-by-inode operation. A pathname unlink/rmdir
    # after fstat would leave a replacement race, so the default is deliberately fail closed.
    raise DiagnosticError("identity-preserving removal is unavailable")


def _remove_tree_fd(directory_fd: int, deadline: float) -> None:
    """Remove a pinned tree without following replaceable path components."""
    guard(deadline, "cleanup deadline expired")
    try:
        entries = sorted(os.scandir(directory_fd), key=lambda entry: entry.name)
    except OSError as error:
        raise DiagnosticError("owned lifecycle tree cannot be enumerated") from error
    snapshots: list[tuple[str, os.stat_result]] = []
    try:
        for entry in entries:
            guard(deadline, "cleanup deadline expired")
            details = os.stat(entry.name, dir_fd=directory_fd, follow_symlinks=False)
            if stat.S_ISLNK(details.st_mode) or not (stat.S_ISDIR(details.st_mode) or stat.S_ISREG(details.st_mode)):
                raise DiagnosticError("owned lifecycle entry is not a regular file or directory")
            if stat.S_ISREG(details.st_mode) and details.st_nlink != 1:
                raise DiagnosticError("owned lifecycle file has unexpected link count")
            snapshots.append((entry.name, details))
    except (OSError, DiagnosticError) as error:
        raise DiagnosticError("owned lifecycle entry snapshot failed") from error
    for name, expected in snapshots:
        guard(deadline, "cleanup deadline expired")
        try:
            current = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
        except OSError as error:
            raise DiagnosticError("owned lifecycle entry disappeared") from error
        if (
            current.st_dev, current.st_ino, current.st_mode, current.st_nlink
        ) != (expected.st_dev, expected.st_ino, expected.st_mode, expected.st_nlink):
            raise DiagnosticError("owned lifecycle entry identity changed")
        if stat.S_ISREG(expected.st_mode):
            file_fd: int | None = None
            try:
                flags = os.O_RDONLY
                if hasattr(os, "O_NOFOLLOW"):
                    flags |= os.O_NOFOLLOW
                file_fd = os.open(name, flags, dir_fd=directory_fd)
                file_details = os.fstat(file_fd)
                if (
                    file_details.st_dev, file_details.st_ino, file_details.st_mode,
                    file_details.st_nlink,
                ) != (expected.st_dev, expected.st_ino, expected.st_mode, expected.st_nlink):
                    raise DiagnosticError("owned lifecycle file identity changed")
            except (OSError, DiagnosticError) as error:
                raise DiagnosticError("owned lifecycle file could not be identity-pinned") from error
            finally:
                if file_fd is not None:
                    try:
                        os.close(file_fd)
                    except OSError as error:
                        raise DiagnosticError("owned lifecycle file descriptor close failed") from error
            _identity_preserving_remove(directory_fd, name, expected, directory=False)
            continue

        child_fd: int | None = None
        try:
            child_fd = os.open(name, _directory_open_flags(), dir_fd=directory_fd)
        except OSError as error:
            raise DiagnosticError("owned lifecycle directory could not be identity-pinned") from error
        try:
            child_details = os.fstat(child_fd)
            if (
                child_details.st_dev, child_details.st_ino, child_details.st_mode
            ) != (expected.st_dev, expected.st_ino, expected.st_mode):
                raise DiagnosticError("owned lifecycle directory identity changed")
            if not stat.S_ISDIR(child_details.st_mode):
                raise DiagnosticError("owned lifecycle entry type changed")
            _remove_tree_fd(child_fd, deadline)
            current = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
            if (current.st_dev, current.st_ino, current.st_mode) != (
                child_details.st_dev, child_details.st_ino, child_details.st_mode
            ):
                raise DiagnosticError("owned lifecycle directory identity changed")
            _identity_preserving_remove(directory_fd, name, child_details, directory=True)
        except (OSError, DiagnosticError) as error:
            raise DiagnosticError("owned lifecycle directory removal failed") from error
        finally:
            try:
                os.close(child_fd)
            except OSError as error:
                raise DiagnosticError("owned lifecycle directory descriptor close failed") from error


def _remove_tree_pinned(
    path: Path, root_identity: tuple[int, int], parent_identity: tuple[int, int], deadline: float,
    pinned_parent_fd: int | None = None,
) -> None:
    guard(deadline, "cleanup deadline expired")
    parent_fd = pinned_parent_fd
    root_fd: int | None = None
    close_parent = pinned_parent_fd is None
    try:
        if parent_fd is None:
            parent_fd = os.open(path.parent, _directory_open_flags())
        if _identity(path.parent) != parent_identity:
            raise DiagnosticError("caller scratch parent identity changed")
        parent_stat = os.fstat(parent_fd)
        if (parent_stat.st_dev, parent_stat.st_ino) != parent_identity:
            raise DiagnosticError("caller scratch parent identity changed")
        root_path_stat = os.stat(path.name, dir_fd=parent_fd, follow_symlinks=False)
        if (
            (root_path_stat.st_dev, root_path_stat.st_ino) != root_identity
            or not stat.S_ISDIR(root_path_stat.st_mode)
            or root_path_stat.st_mode & 0o777 != 0o700
        ):
            raise DiagnosticError("owned lifecycle root identity changed")
        root_fd = os.open(path.name, _directory_open_flags(), dir_fd=parent_fd)
        root_stat = os.fstat(root_fd)
        if (root_stat.st_dev, root_stat.st_ino) != root_identity:
            raise DiagnosticError("owned lifecycle root identity changed")
        _remove_tree_fd(root_fd, deadline)
        guard(deadline, "cleanup deadline expired")
        current = os.stat(path.name, dir_fd=parent_fd, follow_symlinks=False)
        if (current.st_dev, current.st_ino) != root_identity:
            raise DiagnosticError("owned lifecycle root identity changed")
        _identity_preserving_remove(parent_fd, path.name, root_path_stat, directory=True)
    except (OSError, DiagnosticError) as error:
        raise DiagnosticError("owned lifecycle tree removal failed") from error
    finally:
        if root_fd is not None:
            try:
                os.close(root_fd)
            except OSError as error:
                raise DiagnosticError("owned lifecycle root descriptor close failed") from error
        if close_parent and parent_fd is not None:
            try:
                os.close(parent_fd)
            except OSError as error:
                raise DiagnosticError("caller scratch parent descriptor close failed") from error


def _reap_children(state: LifecycleState, deadline: float) -> None:
    for child in state.children:
        guard(deadline, "child cleanup deadline expired")
        poll = getattr(child, "poll", lambda: 0)()
        if poll is None:
            terminate = getattr(child, "terminate", None)
            if terminate is not None:
                terminate()
            wait = getattr(child, "wait", None)
            if wait is not None:
                wait(timeout=max(0.0, deadline - time.monotonic()))
        if getattr(child, "poll", lambda: 0)() is None:
            raise DiagnosticError("owned child was not reaped")


def _close_descriptors(state: LifecycleState) -> None:
    failures: list[BaseException] = []
    remaining: list[int] = []
    for descriptor in state.descriptors:
        try:
            os.close(descriptor)
        except OSError as error:
            failures.append(error)
            remaining.append(descriptor)
    state.descriptors = remaining
    if failures:
        raise DiagnosticError("owned descriptor close failed") from failures[0]


def _close_parent_descriptor(state: LifecycleState) -> None:
    if state.parent_fd is None:
        return
    try:
        os.close(state.parent_fd)
    except OSError as error:
        raise DiagnosticError("caller scratch parent descriptor close failed") from error
    state.parent_fd = None


def _close_all_owned_descriptors(state: LifecycleState) -> None:
    failure: BaseException | None = None
    try:
        _close_descriptors(state)
    except BaseException as error:
        failure = error
    try:
        _close_parent_descriptor(state)
    except BaseException as error:
        if failure is None:
            failure = error
    if failure is not None:
        raise DiagnosticError("owned descriptor handoff failed") from failure


def cleanup_lifecycle(state: LifecycleState, deadline: float) -> None:
    guard(deadline, "cleanup deadline expired")
    if _identity(state.parent) != state.parent_identity:
        raise DiagnosticError("caller scratch parent identity changed")
    _reap_children(state, deadline)
    _close_descriptors(state)
    if _identity(state.root) != state.root_identity:
        raise DiagnosticError("lifecycle root identity changed")
    _remove_tree_pinned(
        state.root, state.root_identity, state.parent_identity, deadline, state.parent_fd,
    )
    if state.root.exists() or state.root.is_symlink():
        raise DiagnosticError("lifecycle root remains")
    if _identity(state.parent) != state.parent_identity:
        raise DiagnosticError("caller scratch parent identity changed")
    _close_parent_descriptor(state)


def emergency_cleanup(state: LifecycleState | None, deadline: float) -> bool:
    if state is None:
        return True
    try:
        if not state.root.exists() and not state.root.is_symlink():
            return _identity(state.parent) == state.parent_identity
        cleanup_lifecycle(state, deadline)
        return True
    except BaseException:
        return False


def cleanup_with_handoff(
    state: LifecycleState, deadline: float, *, interrupted: bool = False,
) -> tuple[bool, BaseException | None]:
    """Retry tree cleanup after a recoverable descriptor-close failure."""
    cleanup_error: BaseException | None = None
    cleanup_ok = False
    try:
        cleanup_lifecycle(state, deadline)
        cleanup_ok = True
    except BaseException as error:
        cleanup_error = error
        if interrupted and time.monotonic() < deadline:
            emergency_cleanup(state, deadline)
    if interrupted:
        cleanup_ok = False

    handoff_error: BaseException | None = None
    try:
        _close_all_owned_descriptors(state)
    except BaseException as error:
        handoff_error = error
    if cleanup_error is not None and handoff_error is None and not state.descriptors:
        try:
            guard(deadline, "cleanup handoff deadline expired")
            cleanup_lifecycle(state, deadline)
            cleanup_ok = not interrupted
        except BaseException as error:
            handoff_error = error
    return cleanup_ok, handoff_error


def listener_snapshot_pipe_only(deadline: float) -> str:
    guard(deadline, "listener snapshot deadline expired")
    command = ["/usr/sbin/lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpn"]
    try:
        completed = subprocess.run(
            command, capture_output=True, text=True, check=False,
            timeout=max(0.01, min(5.0, deadline - time.monotonic())),
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise DiagnosticError("listener snapshot failed") from error
    if completed.returncode != 0 or completed.stderr:
        raise DiagnosticError("listener snapshot returned an invalid result")
    guard(deadline, "listener snapshot deadline expired")
    normalized = "\n".join(sorted(line for line in completed.stdout.splitlines() if line)) + "\n"
    return digest(normalized.encode("utf-8"))


def global_state_signature(_root: Path) -> str:
    candidates = (
        Path.home() / "Library/Caches/pip", Path.home() / ".cache/pip", Path.home() / ".local/lib",
    )
    rows: list[str] = []
    for candidate in candidates:
        try:
            details = candidate.lstat()
        except FileNotFoundError:
            rows.append(f"{candidate}:absent")
            continue
        if stat.S_ISLNK(details.st_mode):
            rows.append(f"{candidate}:symlink")
            continue
        rows.append(f"{candidate}:{details.st_dev}:{details.st_ino}:{details.st_size}:{details.st_mtime_ns}")
    return digest("\n".join(rows).encode("utf-8"))


def _validate_artifact_lock(lock: Mapping[str, Any]) -> None:
    artifacts = lock.get("artifacts")
    if not isinstance(artifacts, list) or len(artifacts) != len(ARTIFACT_IDS):
        raise DiagnosticError("locked artifact count mismatch")
    if tuple(item.get("id") for item in artifacts if isinstance(item, dict)) != ARTIFACT_IDS:
        raise DiagnosticError("locked artifact order mismatch")
    if sum(item.get("size", 0) for item in artifacts if isinstance(item, dict)) != TOTAL_ARTIFACT_BYTES:
        raise DiagnosticError("locked artifact total size mismatch")


def _build_envelope(root: Path, terminal: Mapping[str, str], verifier: types.ModuleType) -> dict[str, Any]:
    if set(terminal) != {"region", "code", "visibility"}:
        raise DiagnosticError("terminal fields mismatch")
    if terminal["region"] not in TERMINAL_REGIONS or terminal["code"] != PAIR_BY_REGION[terminal["region"]]:
        raise DiagnosticError("terminal region/code mismatch")
    if terminal["visibility"] != "candidate-private":
        raise DiagnosticError("terminal visibility mismatch")
    bindings = {
        "r24": {
            "revision": BLUEPRINT_REVISION, "blueprint_digest": BLUEPRINT_DIGEST,
            "authority": ACCEPTANCE_AUTHORITY, "record_id": ACCEPTANCE_RECORD_ID,
            "record_digest": ACCEPTANCE_RECORD_DIGEST,
            "verifier_path": f"{R24_NAMESPACE}/verify_revision.py",
            "verifier_sha256": "sha256:" + R24_VERIFIER_SHA256,
        },
        "f3a": {
            "artifact_lock_path": "feasibility/tf00/f3/artifacts.lock.json",
            "artifact_lock_sha256": "sha256:" + F3A_ARTIFACT_LOCK_SHA256,
        },
        "f3b1": {
            "namespace": HELPER_NAMESPACE, "contract_id": "tf00-f3b1-successor-failure-phase-v4",
            "helper_sha256": "sha256:" + F3B1_HELPER_SHA256,
            "contract_sha256": "sha256:" + F3B1_CONTRACT_SHA256,
            "runtime_lock_sha256": "sha256:" + F3B1_RUNTIME_LOCK_SHA256,
            "verifier_sha256": "sha256:" + F3B1_VERIFIER_SHA256,
            "test_execute_sha256": "sha256:" + F3B1_TEST_EXECUTE_SHA256,
            "test_verify_sha256": "sha256:" + F3B1_TEST_VERIFY_SHA256,
        },
        "r4": {
            "runner_path": f"{R4_NAMESPACE}/execute_transfer_diagnostic.py",
            "runner_sha256": "sha256:" + R4_RUNNER_SHA256,
            "lock_path": f"{R4_NAMESPACE}/TRANSFER_DIAGNOSTIC_LOCK.md",
            "lock_sha256": "sha256:" + R4_LOCK_SHA256,
            "outer_deadline_seconds": OUTER_DEADLINE_SECONDS,
        },
        "candidate": {"file_sha256": verifier.candidate_digests(root)},
    }
    document: dict[str, Any] = {
        "record_kind": RECORD_KIND,
        "schema_version": 1,
        "record_digest_basis": RECORD_DIGEST_BASIS,
        "bindings": bindings,
        "terminal": dict(terminal),
        "cleanup_complete": True,
        "observation_status": "absent",
        "record_sha256": "",
    }
    document["record_sha256"] = digest(canonical_json_bytes(document, omit_record_digest=True))
    return document


def _unlink_owned(path: Path, identity: tuple[int, int], deadline: float | None = None) -> bool:
    if deadline is not None and time.monotonic() >= deadline:
        return False
    try:
        details = path.lstat()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    if stat.S_ISLNK(details.st_mode) or (details.st_dev, details.st_ino) != identity:
        return False
    try:
        parent_fd = os.open(path.parent, _directory_open_flags())
        try:
            current = os.stat(path.name, dir_fd=parent_fd, follow_symlinks=False)
            if (current.st_dev, current.st_ino) != identity or stat.S_ISLNK(current.st_mode):
                return False
            _identity_preserving_remove(parent_fd, path.name, current, directory=False)
        finally:
            os.close(parent_fd)
    except (OSError, DiagnosticError):
        return False
    return not path.exists() and not path.is_symlink()


def exclusive_atomic_json(path: Path, document: Mapping[str, Any], deadline: float) -> tuple[int, int]:
    guard(deadline, "publication deadline expired")
    if path.exists() or path.is_symlink() or path.name == LEGACY_RECORD_FILENAME:
        raise DiagnosticError("publication destination is not owned")
    data = canonical_json_bytes(document)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.{time.monotonic_ns()}.tmp")
    descriptor = -1
    linked = False
    publication_identity: tuple[int, int] | None = None
    operation_error: BaseException | None = None
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as output:
            descriptor = -1
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        publication_identity = _identity(temporary)
        guard(deadline, "publication deadline expired")
        os.link(temporary, path, follow_symlinks=False)
        linked = True
        guard(deadline, "publication deadline expired")
        # The destination is a hard link to the owned temporary inode until the
        # post-commit temporary cleanup; checked_bytes rejects that two-link state.
        if path.is_symlink() or path.read_bytes() != data:
            raise DiagnosticError("publication bytes changed")
    except BaseException as error:
        operation_error = error
    finally:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError as close_error:
                operation_error = DiagnosticError("publication descriptor close failed")
                operation_error.__cause__ = close_error
            descriptor = -1
    if operation_error is not None:
        if publication_identity is None:
            try:
                publication_identity = _identity(temporary)
            except OSError:
                publication_identity = None
        rollback_ok = True
        if publication_identity is not None:
            if linked and not _unlink_owned(path, publication_identity, None):
                rollback_ok = False
            if not _unlink_owned(temporary, publication_identity, None):
                rollback_ok = False
        if not rollback_ok:
            raise DiagnosticError("publication rollback ownership is uncertain") from operation_error
        raise operation_error
    if publication_identity is None:
        raise DiagnosticError("publication identity is unavailable")
    if not _unlink_owned(temporary, publication_identity, None):
        marker_removed = _unlink_owned(path, publication_identity, None)
        if not marker_removed:
            raise DiagnosticError("publication temporary cleanup and rollback are uncertain")
        raise DiagnosticError("publication temporary cleanup is uncertain")
    return publication_identity


def _terminal_for_stage(stage: str) -> dict[str, str]:
    region = stage if stage in TERMINAL_REGIONS else "unknown"
    return {"region": region, "code": PAIR_BY_REGION[region], "visibility": "candidate-private"}


def run(
    root: Path,
    scratch_parent: Path,
    gates: Mapping[str, str],
    *,
    owner_authorized: bool = False,
) -> str:
    # This is the first executable operation at the run() entry.
    deadline = time.monotonic() + OUTER_DEADLINE_SECONDS
    signal_state = {"interrupted": False}
    previous_handlers: dict[int, Any] = {}
    lifecycle: LifecycleState | None = None
    terminal: dict[str, str] | None = None
    stage = "preflight"
    cleanup_ok = False
    proof_ok = False
    verifier: types.ModuleType | None = None
    helper: types.ModuleType | None = None
    before_listener: str | None = None
    before_global: str | None = None
    control_signal_mask: set[int] | None = None
    published_marker: Path | None = None
    published_identity: tuple[int, int] | None = None
    try:
        root = checked_root(root)
        scratch_parent = validate_scratch_parent(scratch_parent)
        validate_gates(gates)
        if not owner_authorized:
            raise DiagnosticError("owner authorization is required")
        try:
            previous_handlers = install_signal_handlers(signal_state)
        except BaseException:
            terminal = _terminal_for_stage("signal-setup")
            raise
        verify_candidate_static_files(root)
        verifier_path = safe_path(root, f"{CANDIDATE_NAMESPACE}/verify_no_record_diagnostic_unit.py")
        verifier = load_module(verifier_path, "_tf00_norecord_verifier", CANDIDATE_VERIFIER_SHA256)
        verifier.verify(root, expect_envelope=False)
        guard(deadline)
        if signal_state["interrupted"]:
            raise DiagnosticError("signal arrived before helper use")
        helper_path = safe_path(root, f"{HELPER_NAMESPACE}/acquire_runtime.py")
        helper_data = checked_bytes(helper_path)
        if sha256_bytes(helper_data) != F3B1_HELPER_SHA256:
            raise DiagnosticError("immutable helper Digest mismatch")
        if signal_state["interrupted"]:
            raise DiagnosticError("signal arrived before helper use")
        helper = load_module(helper_path, "_tf00_f3b1_r4_helper", F3B1_HELPER_SHA256)
        stage = "preflight"
        if signal_state["interrupted"]:
            raise DiagnosticError("signal arrived before helper use")
        helper.check_environment(os.environ)
        lock = helper.load_artifact_lock(root)
        _validate_artifact_lock(lock)
        before_listener = listener_snapshot_pipe_only(deadline)
        guard(deadline)
        before_global = global_state_signature(root)
        guard(deadline)
        lifecycle = create_lifecycle_state(scratch_parent, deadline)
        trace = helper.PhaseTrace()
        trace.emit("run", 0, 0, "preflight")
        context = ssl.create_default_context()
        helper.reject_tls_key_logging(context)
        downloads = lifecycle.root / "downloads"
        downloads.mkdir(mode=0o700)
        stage = "acquisition-before-record"
        for ordinal, item in enumerate(lock["artifacts"]):
            guard(deadline)
            if signal_state["interrupted"]:
                raise DiagnosticError("signal arrived before acquisition")
            helper.download_artifact(
                item, downloads / item["filename"], context, deadline,
                helper.scratch_bytes(lifecycle.root), trace=trace, item_ordinal=ordinal,
            )
    except BaseException as error:
        if terminal is None:
            terminal = _terminal_for_stage(stage)
        if stage == "preflight" and isinstance(error, KeyboardInterrupt):
            terminal = _terminal_for_stage("unknown")
    finally:
        handoff_error: BaseException | None = None
        try:
            if lifecycle is not None:
                cleanup_ok, handoff_error = cleanup_with_handoff(
                    lifecycle, deadline, interrupted=signal_state["interrupted"],
                )
                if signal_state["interrupted"]:
                    cleanup_ok = False
                    terminal = _terminal_for_stage("cleanup-or-signal-restoration")
            else:
                cleanup_ok = terminal is not None and terminal["region"] == "signal-setup"
        except BaseException:
            cleanup_ok = False
            terminal = _terminal_for_stage("cleanup-or-signal-restoration")
            if lifecycle is not None and signal_state["interrupted"] and time.monotonic() < deadline:
                cleanup_ok = emergency_cleanup(lifecycle, deadline)
        if previous_handlers:
            try:
                control_signal_mask = block_control_signals()
                if pending_control_signals():
                    raise DiagnosticError("control signal pending before handler restoration")
                restore_signal_handlers(previous_handlers, deadline)
                if pending_control_signals():
                    raise DiagnosticError("control signal pending after handler restoration")
            except BaseException as error:
                if handoff_error is None:
                    handoff_error = error
        if handoff_error is not None:
            cleanup_ok = False
            terminal = _terminal_for_stage("cleanup-or-signal-restoration")

    result = "unobservable_fail_closed"
    try:
        if cleanup_ok and before_listener is not None and before_global is not None and helper is not None:
            try:
                guard(deadline)
                proof_ok = listener_snapshot_pipe_only(deadline) == before_listener
                guard(deadline)
                proof_ok = proof_ok and global_state_signature(root) == before_global
                guard(deadline)
            except BaseException:
                proof_ok = False
                terminal = _terminal_for_stage("post-cleanup-proof")
        if terminal is None:
            result = "successful-acquisition-no-output"
        elif terminal["region"] not in RECORDABLE_REGIONS or not cleanup_ok or not proof_ok or verifier is None:
            result = "unobservable_fail_closed"
        else:
            try:
                guard(deadline)
                verifier.verify(root, expect_envelope=False)
                guard(deadline)
                document = _build_envelope(root, terminal, verifier)
                guard(deadline)
                published_marker = safe_path(root, CANDIDATE_NAMESPACE, directory=True) / RECORD_FILENAME
                published_identity = exclusive_atomic_json(published_marker, document, deadline)
                guard(deadline)
                try:
                    verifier.verify(root, expect_envelope=True)
                    guard(deadline)
                except BaseException:
                    if published_identity is None or not _unlink_owned(published_marker, published_identity, None):
                        result = "unobservable_fail_closed"
                    else:
                        published_identity = None
                        result = "unobservable_fail_closed"
                else:
                    result = "terminal-envelope-published"
            except BaseException:
                result = "unobservable_fail_closed"
    finally:
        if control_signal_mask is not None:
            try:
                if pending_control_signals():
                    if published_marker is not None and published_identity is not None:
                        _unlink_owned(published_marker, published_identity, None)
                        published_identity = None
                    result = "unobservable_fail_closed"
                restore_signal_mask(control_signal_mask)
            except BaseException:
                if published_marker is not None and published_identity is not None:
                    _unlink_owned(published_marker, published_identity, None)
                    published_identity = None
                result = "unobservable_fail_closed"
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--scratch-parent", type=Path, required=True)
    parser.add_argument("--project-control-review", required=True)
    parser.add_argument("--previous-candidate-review", required=True)
    parser.add_argument("--dispatch-review", required=True)
    parser.add_argument("--technical-candidate-review", required=True)
    parser.add_argument("--owner-authorized", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return int(error.code)
    gates = {
        "project_control": args.project_control_review,
        "previous_candidate": args.previous_candidate_review,
        "dispatch": args.dispatch_review,
        "technical_candidate": args.technical_candidate_review,
    }
    try:
        result = run(args.root, args.scratch_parent, gates, owner_authorized=args.owner_authorized)
    except (DiagnosticError, OSError, ssl.SSLError, KeyboardInterrupt):
        return 2
    return 0 if result in {"successful-acquisition-no-output", "terminal-envelope-published"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
