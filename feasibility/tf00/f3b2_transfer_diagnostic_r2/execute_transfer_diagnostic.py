#!/usr/bin/env python3
"""Run one bounded, acquisition-only transfer diagnostic."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import ssl
import stat
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

sys.dont_write_bytecode = True

CANDIDATE_NAMESPACE = "feasibility/tf00/f3b2_transfer_diagnostic_r2"
HELPER_NAMESPACE = "feasibility/tf00/f3b1_successor_r4"
F3A_ARTIFACT_LOCK_SHA256 = "8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c"
F3B1_HELPER_SHA256 = "727be4b1cfe0617aae3827d673bfb3776540da30591f530d4d726956d81cfeaf"
F3B1_CONTRACT_SHA256 = "5e1b1f87e6e077226348ddc8548f0f2f0744fd0d470b3bf0a66e47d202663e88"
F3B1_RUNTIME_LOCK_SHA256 = "3a62cca7ea5a765096fc82036c315008b54a02b1235a921779e735fa6451d3db"
F3B1_VERIFIER_SHA256 = "cb6ee80db107732c9659680f316b1a29d993f34400fbf32295b6a4fb908bb760"
F3B1_TEST_ACQUIRE_SHA256 = "e7db20e5522336ae6cc292a4a91bb6444acb08be695a0246b840f8623d3df8a7"
F3B1_TEST_VERIFY_SHA256 = "ee9ad6e1e6a0ef92ce1cc2cc107b5bd627b14aace6a9cee49c66b86192312233"
BLUEPRINT_REVISION = "veronica-blueprint-kernel-v1-revision-0024"
BLUEPRINT_DIGEST = "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607"
ACCEPTANCE_AUTHORITY = "veronica-repository-owner"
ACCEPTANCE_RECORD_ID = "acc91327-c65a-45dd-a99b-c8e9f7ce74d0"
ACCEPTANCE_RECORD_DIGEST = "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332"
CONTRACT_ID = "tf00-f3b2-transfer-diagnostic-v2"
RECORD_KIND = "tf00-f3b2-transfer-failure-v2"
RECORD_FILENAME = "TRANSFER_FAILURE_RECORD.json"
OUTER_DEADLINE_SECONDS = 1560
EMERGENCY_CLEANUP_SECONDS = 10
STATIC_FILES = (
    "README.md",
    "FAILURE_PHASE_CONTRACT.md",
    "TRANSFER_DIAGNOSTIC_LOCK.md",
    "execute_transfer_diagnostic.py",
    "verify_transfer_diagnostic_unit.py",
    "tests/test_execute_transfer_diagnostic.py",
    "tests/test_verify_transfer_diagnostic_unit.py",
)


class DiagnosticError(RuntimeError):
    """A sanitized failure that is never persisted verbatim."""


def fail(message: str) -> None:
    raise DiagnosticError(message)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json_bytes(document: Mapping[str, Any], *, omit_record_digest: bool = False) -> bytes:
    value = dict(document)
    if omit_record_digest:
        value.pop("record_sha256", None)
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def checked_bytes(path: Path) -> bytes:
    try:
        details = path.lstat()
        data = path.read_bytes()
        data.decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise DiagnosticError("candidate input is unavailable or invalid") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISREG(details.st_mode) or details.st_nlink != 1:
        fail("candidate input is not a regular single-link file")
    if not data.endswith(b"\n") or data.endswith(b"\n\n") or b"\r" in data or b"\x00" in data:
        fail("candidate input encoding boundary mismatch")
    return data


def load_module(path: Path, name: str, expected_sha256: str | None = None) -> types.ModuleType:
    data = checked_bytes(path)
    if expected_sha256 is not None and sha256_bytes(data) != expected_sha256:
        fail("immutable source Digest mismatch")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        exec(compile(data, str(path), "exec", dont_inherit=True), module.__dict__)
    except Exception as error:
        sys.modules.pop(name, None)
        raise DiagnosticError("source module could not be loaded") from error
    sys.modules.pop(name, None)
    return module


def validate_root(root: Path) -> Path:
    absolute = Path(os.path.abspath(os.fspath(root)))
    try:
        details = absolute.lstat()
    except OSError as error:
        raise DiagnosticError("repository root is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("repository root is not a regular directory")
    return absolute.resolve(strict=True)


def safe_path(root: Path, relative: str, *, directory: bool) -> Path:
    base = validate_root(root)
    parts = PurePosixPath(relative).parts
    if not parts or PurePosixPath(relative).is_absolute() or ".." in parts:
        fail("protected path is not repository-relative")
    current = base
    for index, part in enumerate(parts):
        current = current / part
        try:
            details = current.lstat()
        except OSError as error:
            raise DiagnosticError("protected path is missing") from error
        if stat.S_ISLNK(details.st_mode):
            fail("protected path contains a symlink")
        if index < len(parts) - 1 and not stat.S_ISDIR(details.st_mode):
            fail("protected path component is not a directory")
    details = current.lstat()
    if directory and not stat.S_ISDIR(details.st_mode):
        fail("protected path is not a directory")
    if not directory and (not stat.S_ISREG(details.st_mode) or details.st_nlink != 1):
        fail("protected path is not a regular file")
    return current


def _has_symlink_ancestor(path: Path, stop: Path) -> bool:
    current = path
    while True:
        try:
            if stat.S_ISLNK(current.lstat().st_mode):
                return True
        except OSError:
            return True
        if current == stop:
            return False
        if current.parent == current:
            return True
        current = current.parent


def validate_scratch_parent(parent: Path) -> Path:
    if not parent.is_absolute():
        fail("scratch parent must be absolute")
    absolute = Path(os.path.abspath(os.fspath(parent)))
    try:
        details = absolute.lstat()
        temporary = Path(tempfile.gettempdir())
    except OSError as error:
        raise DiagnosticError("scratch parent is unavailable") from error
    if stat.S_ISLNK(details.st_mode) or not stat.S_ISDIR(details.st_mode):
        fail("scratch parent is not a regular single-owner directory")
    if details.st_mode & 0o777 != 0o700 or details.st_uid != getattr(os, "geteuid", lambda: details.st_uid)():
        fail("scratch parent must be caller-owned mode 0700")
    if not absolute.name.startswith("veronica-tf00-caller-"):
        fail("scratch parent name is not task-local")
    try:
        absolute.relative_to(temporary)
    except ValueError as error:
        raise DiagnosticError("scratch parent escapes platform temporary directory") from error
    if absolute == temporary or _has_symlink_ancestor(absolute, temporary):
        fail("scratch parent has an invalid ancestry")
    return absolute.resolve(strict=True)


def validate_gates(gates: Mapping[str, str]) -> None:
    expected = {"project_control", "previous_candidate", "dispatch", "technical_candidate"}
    if set(gates) != expected or any(value != "0/0/0" for value in gates.values()):
        fail("review gates must all be exact 0/0/0")


def guard(deadline: float, message: str = "outer lifecycle deadline expired") -> None:
    if time.monotonic() >= deadline:
        raise DiagnosticError(message)


def install_signal_handlers(state: dict[str, bool]) -> dict[int, Any]:
    previous: dict[int, Any] = {}

    def interrupt(_signum: int, _frame: Any) -> None:
        state["interrupted"] = True
        raise DiagnosticError("diagnostic interrupted")

    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.getsignal(signum)
            signal.signal(signum, interrupt)
    except ValueError as error:
        for signum, handler in previous.items():
            try:
                signal.signal(signum, handler)
            except (ValueError, OSError):
                pass
        raise DiagnosticError("diagnostic must run on the main thread") from error
    return previous


def restore_signal_handlers(previous: Mapping[int, Any], deadline: float) -> None:
    # Restoration itself is constant-time and never opens a new timer/window.
    if time.monotonic() < deadline:
        try:
            guard(deadline, "signal restoration deadline expired")
        except DiagnosticError:
            pass
    for signum, handler in previous.items():
        try:
            signal.signal(signum, handler)
        except (ValueError, OSError):
            pass


def listener_snapshot_pipe_only(deadline: float) -> str:
    """Capture lsof through pipes only; this helper never receives a scratch path."""
    guard(deadline, "listener snapshot deadline expired")
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise DiagnosticError("listener snapshot deadline expired")
    try:
        completed = subprocess.run(
            ["/usr/sbin/lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-Fpn"],
            cwd="/",
            env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C", "LC_ALL": "C"},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            timeout=remaining,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise DiagnosticError("listener snapshot failed") from error
    guard(deadline, "listener snapshot deadline expired")
    if completed.returncode != 0 or completed.stderr:
        fail("listener snapshot returned an invalid result")
    return "\n".join(sorted(line for line in completed.stdout.splitlines() if line)) + "\n"


def remove_tree_bounded(path: Path, deadline: float) -> None:
    """Remove only the owned tree, checking the parent deadline before each syscall."""
    guard(deadline, "cleanup deadline expired")
    try:
        details = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(details.st_mode):
        fail("owned lifecycle path became a symlink")
    if stat.S_ISDIR(details.st_mode):
        try:
            entries = sorted(os.scandir(path), key=lambda entry: entry.name)
        except OSError as error:
            raise DiagnosticError("owned lifecycle tree cannot be enumerated") from error
        for entry in entries:
            remove_tree_bounded(Path(entry.path), deadline)
        guard(deadline, "cleanup deadline expired")
        try:
            path.rmdir()
        except OSError as error:
            raise DiagnosticError("owned lifecycle directory removal failed") from error
    elif details.st_nlink == 1:
        guard(deadline, "cleanup deadline expired")
        try:
            path.unlink()
        except OSError as error:
            raise DiagnosticError("owned lifecycle file removal failed") from error


def emergency_cleanup(lifecycle_root: Path | None, children: list[subprocess.Popen[Any]], deadline: float) -> bool:
    """Bounded emergency path: only terminate/reap owned children and delete owned root."""
    window_end = min(deadline, time.monotonic() + EMERGENCY_CLEANUP_SECONDS)
    for child in children:
        try:
            if child.poll() is None:
                child.terminate()
        except OSError:
            pass
    for child in children:
        while child.poll() is None and time.monotonic() < window_end:
            try:
                child.wait(timeout=min(0.05, max(0.01, window_end - time.monotonic())))
            except subprocess.TimeoutExpired:
                continue
            except OSError:
                break
    for child in children:
        if child.poll() is None and time.monotonic() < window_end:
            try:
                child.kill()
                child.wait(timeout=max(0.01, window_end - time.monotonic()))
            except (OSError, subprocess.TimeoutExpired):
                pass
    if any(child.poll() is None for child in children):
        return False
    if lifecycle_root is not None:
        try:
            if not lifecycle_root.name.startswith("veronica-f3b2-transfer-") or not lifecycle_root.parent.name.startswith("veronica-tf00-caller-"):
                return False
            if lifecycle_root.is_symlink():
                return False
            remove_tree_bounded(lifecycle_root, window_end)
            return not lifecycle_root.exists() and not lifecycle_root.is_symlink()
        except (OSError, DiagnosticError):
            return False
    return True


def cleanup_lifecycle(lifecycle_root: Path, scratch_parent: Path, deadline: float) -> None:
    guard(deadline, "cleanup deadline expired")
    if lifecycle_root.parent != scratch_parent or lifecycle_root.is_symlink():
        fail("lifecycle root ownership boundary mismatch")
    remove_tree_bounded(lifecycle_root, deadline)
    guard(deadline, "cleanup deadline expired")
    if lifecycle_root.exists() or lifecycle_root.is_symlink():
        fail("lifecycle root cleanup failed")


def build_failure_record(root: Path, helper: types.ModuleType, verifier: types.ModuleType, trace_payload: Mapping[str, Any], failure_payload: Mapping[str, Any]) -> dict[str, Any]:
    lock = helper.load_artifact_lock(root)
    events = verifier.validate_phase_events(helper, trace_payload.get("events"), lock)
    if set(failure_payload) != {"artifact_id", "initial_host", "phase", "code", "cleanup_complete"}:
        fail("failure payload schema mismatch")
    if failure_payload["cleanup_complete"] is not False:
        fail("failure payload must be pre-cleanup")
    final = events[-1]
    ordinal = final["item_ordinal"]
    if ordinal >= len(lock["artifacts"]):
        fail("failure artifact ordinal is not locked")
    item = lock["artifacts"][ordinal]
    if failure_payload["artifact_id"] != item["id"]:
        fail("failure artifact does not match trace ordinal")
    host = helper.validate_initial_url(item).hostname
    if failure_payload["initial_host"] != host or failure_payload["phase"] != final["phase"]:
        fail("failure payload does not match locked final event")
    if failure_payload["code"] not in verifier.FAILURE_CODES:
        fail("failure code is outside the finite contract")
    digests = verifier.candidate_digests(root)
    document: dict[str, Any] = {
        "record_kind": verifier.RECORD_KIND,
        "schema_version": 2,
        "record_digest_basis": "canonical-json-with-record_sha256-omitted",
        "bindings": {
            "r24": {
                "revision": verifier.BLUEPRINT_REVISION,
                "blueprint_digest": verifier.BLUEPRINT_DIGEST,
                "acceptance_authority": verifier.ACCEPTANCE_AUTHORITY,
                "acceptance_record_id": verifier.ACCEPTANCE_RECORD_ID,
                "acceptance_record_digest": verifier.ACCEPTANCE_RECORD_DIGEST,
            },
            "f3a_artifact_lock_sha256": "sha256:" + verifier.F3A_ARTIFACT_LOCK_SHA256,
            "f3b1": {
                "namespace": verifier.HELPER_NAMESPACE,
                "helper_sha256": "sha256:" + verifier.F3B1_HELPER_SHA256,
                "contract_sha256": "sha256:" + verifier.F3B1_CONTRACT_SHA256,
                "runtime_lock_sha256": "sha256:" + verifier.F3B1_RUNTIME_LOCK_SHA256,
                "verifier_sha256": "sha256:" + verifier.F3B1_VERIFIER_SHA256,
                "test_acquire_sha256": "sha256:" + verifier.F3B1_TEST_ACQUIRE_SHA256,
                "test_verify_sha256": "sha256:" + verifier.F3B1_TEST_VERIFY_SHA256,
            },
            "candidate": {
                "namespace": verifier.CANDIDATE_NAMESPACE,
                "contract_id": verifier.CONTRACT_ID,
                "file_sha256": {key: "sha256:" + value for key, value in sorted(digests.items())},
            },
        },
        "artifact": {"id": item["id"], "initial_host": host},
        "events": events,
        "failure": {"phase": final["phase"], "code": failure_payload["code"]},
        "cleanup_complete": True,
        "observation_status": "absent",
        "record_sha256": "",
    }
    document["record_sha256"] = sha256_bytes(canonical_json_bytes(document, omit_record_digest=True))
    return document


def exclusive_atomic_json(path: Path, document: Mapping[str, Any], deadline: float) -> None:
    guard(deadline, "publication deadline expired")
    if path.exists() or path.is_symlink():
        fail("failure record already exists")
    temporary = path.with_name("." + path.name + ".tmp")
    descriptor: int | None = None
    linked = False
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as output:
            descriptor = None
            output.write(canonical_json_bytes(document))
            output.flush()
            os.fsync(output.fileno())
        guard(deadline, "publication deadline expired")
        os.link(temporary, path, follow_symlinks=False)
        linked = True
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        guard(deadline, "publication deadline expired")
    except (OSError, DiagnosticError) as error:
        if linked:
            try:
                details = path.lstat()
                if stat.S_ISREG(details.st_mode) and details.st_nlink == 1:
                    path.unlink()
                    directory = os.open(path.parent, os.O_RDONLY)
                    try:
                        os.fsync(directory)
                    finally:
                        os.close(directory)
            except OSError:
                pass
        if isinstance(error, DiagnosticError):
            raise
        raise DiagnosticError("failure record publication failed") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        if not linked and path.is_symlink():
            raise DiagnosticError("failure record publication left a symlink")


def run(root: Path, scratch_parent: Path, gates: Mapping[str, str], *, deadline_seconds: int = OUTER_DEADLINE_SECONDS, owner_authorized: bool = False) -> str:
    # This is intentionally the first executable line: every later operation is deadline-bounded.
    deadline = time.monotonic() + deadline_seconds
    signal_state = {"interrupted": False}
    previous_handlers = install_signal_handlers(signal_state)
    lifecycle_root: Path | None = None
    children: list[subprocess.Popen[Any]] = []
    trace: Any = None
    failure: Mapping[str, Any] | None = None
    fatal: BaseException | None = None
    cleanup_ok = False
    proof_ok = False
    try:
        root = validate_root(root)
        scratch_parent = validate_scratch_parent(scratch_parent)
        guard(deadline)
        validate_gates(gates)
        if not owner_authorized:
            fail("owner authorization is required for acquisition")
        verifier = load_module(safe_path(root, CANDIDATE_NAMESPACE + "/verify_transfer_diagnostic_unit.py", directory=False), "_tf00_r2_verifier")
        verifier.verify(root, expect_record=False)
        guard(deadline)
        helper = load_module(safe_path(root, HELPER_NAMESPACE + "/acquire_runtime.py", directory=False), "_tf00_f3b1_r4_helper", F3B1_HELPER_SHA256)
        guard(deadline)
        helper.check_environment(os.environ)
        lock = helper.load_artifact_lock(root)
        guard(deadline)
        before_global = helper.global_state_signature(root)
        before_listener = listener_snapshot_pipe_only(deadline)
        guard(deadline)
        lifecycle_root = Path(tempfile.mkdtemp(prefix="veronica-f3b2-transfer-", dir=scratch_parent))
        lifecycle_root.chmod(0o700)
        trace = helper.PhaseTrace()
        trace.emit("run", 0, 0, "preflight")
        guard(deadline)
        environment = helper.minimal_child_environment(lifecycle_root)
        guard(deadline)
        context = ssl.create_default_context()
        helper.reject_tls_key_logging(context)
        downloads = lifecycle_root / "downloads"
        downloads.mkdir(mode=0o700)
        guard(deadline)
        for ordinal, item in enumerate(lock["artifacts"]):
            guard(deadline)
            try:
                helper.download_artifact(
                    item,
                    downloads / item["filename"],
                    context,
                    deadline,
                    helper.scratch_bytes(lifecycle_root),
                    trace=trace,
                    item_ordinal=ordinal,
                )
            except BaseException as error:
                if trace.failures:
                    failure = dict(trace.failures[-1])
                else:
                    fatal = error
                break
    except BaseException as error:
        fatal = error
        if trace is not None and not getattr(trace, "failures", None) and getattr(trace, "events", None):
            current = trace.events[-1]
            if current.get("scope") == "artifact" and signal_state["interrupted"]:
                trace.fail("deadline")
                failure = dict(trace.failures[-1])
    finally:
        interrupted_or_expired = signal_state["interrupted"] or time.monotonic() >= deadline
        if lifecycle_root is not None:
            if interrupted_or_expired:
                cleanup_ok = emergency_cleanup(lifecycle_root, children, deadline)
            else:
                try:
                    cleanup_lifecycle(lifecycle_root, scratch_parent, deadline)
                    cleanup_ok = True
                except BaseException as error:
                    cleanup_ok = False
                    if fatal is None:
                        fatal = error
        restore_signal_handlers(previous_handlers, deadline)

    if cleanup_ok and "before_global" in locals() and "before_listener" in locals() and not interrupted_or_expired:
        try:
            guard(deadline)
            after_listener = listener_snapshot_pipe_only(deadline)
            guard(deadline)
            after_global = helper.global_state_signature(root)
            proof_ok = after_listener == before_listener and after_global == before_global
            if not proof_ok:
                fatal = DiagnosticError("listener or global state changed after cleanup")
        except BaseException as error:
            fatal = error

    if fatal is not None or not cleanup_ok or not proof_ok or failure is None:
        if failure is None and fatal is None:
            return "no-transfer-failure"
        raise DiagnosticError("transfer diagnostic stopped without a publishable failure") from fatal
    try:
        guard(deadline)
        verifier.verify(root, expect_record=False)
        document = build_failure_record(root, helper, verifier, trace.payload(), failure)
        exclusive_atomic_json(safe_path(root, CANDIDATE_NAMESPACE, directory=True) / RECORD_FILENAME, document, deadline)
    except BaseException as error:
        raise DiagnosticError("failure record was not published") from error
    return "failure-record-published"


def candidate_dir(root: Path) -> Path:
    return safe_path(root, CANDIDATE_NAMESPACE, directory=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--scratch-parent", type=Path, required=True)
    parser.add_argument("--project-control-review", required=True)
    parser.add_argument("--previous-candidate-review", required=True)
    parser.add_argument("--dispatch-review", required=True)
    parser.add_argument("--technical-candidate-review", required=True)
    parser.add_argument("--owner-authorized", action="store_true")
    args = parser.parse_args(argv)
    gates = {
        "project_control": args.project_control_review,
        "previous_candidate": args.previous_candidate_review,
        "dispatch": args.dispatch_review,
        "technical_candidate": args.technical_candidate_review,
    }
    try:
        result = run(args.root, args.scratch_parent, gates, owner_authorized=args.owner_authorized)
    except (DiagnosticError, OSError, ssl.SSLError):
        return 2
    return 0 if result in {"no-transfer-failure", "failure-record-published"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
