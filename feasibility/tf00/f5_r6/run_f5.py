"""Bounded supervisor and worker for the TF00 F5/T6 local experiment.

Importing this module has no side effects.  Docker is reached only from
``main`` after the explicit runtime subcommand and all static checks pass.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import selectors
import secrets
import signal
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from reference_harness import (
    AdapterGate,
    Authority,
    DestroyTimeoutModel,
    FIXTURES,
    LifecycleModel,
    NEGATIVE_PRE_CLI,
    all_fixtures_unknown,
    canonical_bytes,
    digest,
    fixture_record,
    reference_candidate,
    token_digest,
    unavailable_candidate,
)


TECHNICAL_ID = "f5-sandbox-technical-candidate-r6"
BASELINE_LOCKS_DIGEST = "sha256:abf32460e185ed0a736a5754092825a232c82b6ecf9b377001b7c909da5c2abe"
DOCKER_PATH = Path("/Applications/Docker.app/Contents/Resources/bin/docker")
DOCKER_SHA256 = "a6822407e207ff0b687419ccbe55700ffbf389d77de58ef625b3b1790d88747c"
DOCKER_CLIENT_VERSION = "29.7.2"
DOCKER_SERVER_VERSION = "29.7.2"
DOCKER_DESKTOP_VERSION = "4.87.0"
DOCKER_DESKTOP_BUILD = "236836"
PYTHON_PATH = Path(
    "/Applications/Xcode.app/Contents/Developer/Library/Frameworks/"
    "Python3.framework/Versions/3.9/bin/python3.9"
)
PYTHON_SHA256 = "dff595035109e19c43c4b3e73ee08b5f4651e719f25f8b4713f819d28964dc19"
IMAGE = "docker.io/library/alpine@sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40"
IMAGE_DIGEST = "sha256:fd791d74b68913cbb027c6546007b3f0d3bc45125f797758156952bc2d6daf40"
IMAGE_PLATFORM = "linux/arm64/v8"

DOCKER_CANDIDATE = "docker-desktop-4.87.0-local-v1"
APPLE_CANDIDATE = "apple-container-present-unqualified-local-v1"
BOXLITE_CANDIDATE = "boxlite-unavailable-local-v1"
REFERENCE_CANDIDATE = "t6-reference-harness-v1"

RUNS = 3
COMMAND_TIMEOUT = 15.0
WORKLOAD_TIMEOUT = 60.0
CREATE_CHILD_TIMEOUT = 45.0
RECOVERY_CHILD_TIMEOUT = 90.0
EXPERIMENT_BUDGET = 240.0
CLEANUP_RESERVE = 120.0
STREAM_LIMIT = 65536
PROCESS_TERMINATION_RESERVE = 2.0
PROCESS_EXCEPTION_TERM_GRACE = 0.1
SYNTHETIC_DESTROY_TIMEOUT = 0.2
SCRATCH_CLEANUP_TIMEOUT = 30.0
WORKER_UNREAPED_RECORDED_EXIT = 76
WORKER_UNREAPED_UNRECORDED_EXIT = 77
WORKER_UNREAPED_ABSENCE_KEY = "worker-unreaped-absence-key.json"
UNIT_LABEL = "io.veronica.tf00.unit=f5"
RUN_LABEL_KEY = "io.veronica.tf00.run"
INDEX_LABEL_KEY = "io.veronica.tf00.index"
GENERATION_LABEL_KEY = "io.veronica.tf00.generation"


class ExperimentError(RuntimeError):
    pass


class UnsafeOwnership(ExperimentError):
    pass


class UnreapedProcessError(ExperimentError):
    """Carries the exact worker identity when absence cannot be proven."""

    def __init__(self, pid: int, start_new_session: bool, message: str) -> None:
        super().__init__(message)
        self.pid = pid
        self.start_new_session = start_new_session


class ProcessOutcomeUnknown(ExperimentError):
    """The process group is absent, but the interrupted operation is unknown."""


@dataclass(frozen=True)
class RecordedAbsenceKey:
    """A numeric key for passive group probes, never a nonzero-signal target."""

    pid: int
    start_new_session: bool


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def checked_regular(path: Path, expected_sha256: str) -> None:
    mode = path.lstat().st_mode
    if stat.S_ISLNK(mode) or not stat.S_ISREG(mode):
        raise ExperimentError("locked path is not a regular file: %s" % path)
    actual = sha256_file(path)
    if actual != expected_sha256:
        raise ExperimentError("locked path digest drift: %s" % path)


@dataclass(frozen=True)
class CommandResult:
    args: Tuple[str, ...]
    returncode: int
    stdout: bytes
    stderr: bytes
    timed_out: bool
    duration_ms: int
    output_exceeded: bool = False

    def text(self) -> str:
        return self.stdout.decode("utf-8", "strict")


class ProcessRunner:
    """No-shell runner with an ownership boundary immediately after Popen."""

    def __init__(self, start_new_session: bool = True) -> None:
        self.start_new_session = start_new_session

    @staticmethod
    def _signal_identity(pid: int, start_new_session: bool, sig: int) -> None:
        if start_new_session:
            os.killpg(pid, sig)
        else:
            os.kill(pid, sig)

    @staticmethod
    def _identity_exists(pid: int, start_new_session: bool) -> bool:
        try:
            if start_new_session:
                os.killpg(pid, 0)
            else:
                os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    @staticmethod
    def _reap_leader_nonblocking(process: Any) -> bool:
        if process.returncode is not None:
            return True
        try:
            waited_pid, status_value = os.waitpid(process.pid, os.WNOHANG)
        except ChildProcessError:
            return True
        except OSError:
            return False
        if waited_pid == 0:
            return False
        process.returncode = os.waitstatus_to_exitcode(status_value)
        return True

    @classmethod
    def _wait_leader(cls, process: Any, deadline: float) -> bool:
        while not cls._reap_leader_nonblocking(process):
            if time.monotonic() >= deadline:
                return False
            time.sleep(min(0.005, max(0.0, deadline - time.monotonic())))
        return True

    @classmethod
    def _wait_identity_absent(
        cls, pid: int, start_new_session: bool, deadline: float
    ) -> bool:
        while cls._identity_exists(pid, start_new_session):
            if time.monotonic() >= deadline:
                return False
            time.sleep(min(0.005, max(0.0, deadline - time.monotonic())))
        return True

    @staticmethod
    def _close_streams_best_effort(selector: Any, process: Any) -> None:
        streams: List[Any] = []
        try:
            streams.extend(key.fileobj for key in list(selector.get_map().values()))
        except Exception:
            pass
        for attribute in ("stdout", "stderr"):
            try:
                stream = getattr(process, attribute)
            except Exception:
                continue
            if stream is not None and stream not in streams:
                streams.append(stream)
        for stream in streams:
            try:
                selector.unregister(stream)
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass

    @classmethod
    def _terminate_and_reap(
        cls,
        process: Any,
        selector: Any,
        hard_deadline: float,
        start_new_session: bool,
    ) -> None:
        signal_error: Optional[BaseException] = None
        leader_reaped = cls._reap_leader_nonblocking(process)
        if not leader_reaped:
            try:
                cls._signal_identity(process.pid, start_new_session, signal.SIGTERM)
            except ProcessLookupError:
                pass
            except BaseException as error:
                signal_error = error
        cls._close_streams_best_effort(selector, process)
        grace_deadline = min(
            hard_deadline, time.monotonic() + PROCESS_EXCEPTION_TERM_GRACE
        )
        cls._wait_leader(process, grace_deadline)
        try:
            cls._signal_identity(process.pid, start_new_session, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except BaseException as error:
            if signal_error is None:
                signal_error = error
        leader_reaped = cls._wait_leader(process, hard_deadline)
        identity_absent = cls._wait_identity_absent(
            process.pid, start_new_session, hard_deadline
        )
        if not leader_reaped or not identity_absent:
            failure = ExperimentError(
                "subprocess ownership could not be reaped inside its hard deadline"
            )
            if signal_error is not None:
                raise failure from signal_error
            raise failure

    @classmethod
    def emergency_reap(
        cls, pid: int, start_new_session: bool, deadline: float
    ) -> None:
        """Second-chance reap used before supervisor reconciliation is allowed."""

        signal_error: Optional[BaseException] = None
        try:
            cls._signal_identity(pid, start_new_session, signal.SIGTERM)
        except ProcessLookupError:
            pass
        except BaseException as error:
            signal_error = error
        grace_deadline = min(deadline, time.monotonic() + PROCESS_EXCEPTION_TERM_GRACE)
        while time.monotonic() < grace_deadline:
            try:
                waited_pid, _status = os.waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                waited_pid = pid
            except OSError:
                waited_pid = 0
            if waited_pid == pid:
                break
            time.sleep(min(0.005, max(0.0, grace_deadline - time.monotonic())))
        try:
            cls._signal_identity(pid, start_new_session, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except BaseException as error:
            if signal_error is None:
                signal_error = error
        leader_reaped = False
        while True:
            try:
                waited_pid, _status = os.waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                leader_reaped = True
                break
            except OSError:
                waited_pid = 0
            if waited_pid == pid:
                leader_reaped = True
                break
            if time.monotonic() >= deadline:
                break
            time.sleep(min(0.005, max(0.0, deadline - time.monotonic())))
        identity_absent = cls._wait_identity_absent(pid, start_new_session, deadline)
        if not leader_reaped or not identity_absent:
            failure = ExperimentError(
                "emergency worker reap did not prove process-group absence"
            )
            if signal_error is not None:
                raise failure from signal_error
            raise failure

    def _run_owned(
        self,
        process: Any,
        selector: Any,
        args: Sequence[str],
        started: float,
        hard_deadline: float,
        timeout: float,
    ) -> CommandResult:
        streams = {"stdout": process.stdout, "stderr": process.stderr}
        buffers = {"stdout": bytearray(), "stderr": bytearray()}
        timed_out = False
        output_exceeded = False
        reserve = min(PROCESS_TERMINATION_RESERVE, timeout / 2.0)
        main_deadline = hard_deadline - reserve
        kill_deadline = hard_deadline - (reserve / 2.0)
        phase = "running"

        def signal_owned(sig: int) -> None:
            try:
                self._signal_identity(process.pid, self.start_new_session, sig)
            except ProcessLookupError:
                pass

        def read_ready(stream: Any, name: str) -> None:
            nonlocal output_exceeded
            try:
                chunk = os.read(stream.fileno(), 16384)
            except BlockingIOError:
                return
            if not chunk:
                try:
                    selector.unregister(stream)
                except KeyError:
                    pass
                stream.close()
                return
            remaining = STREAM_LIMIT - len(buffers[name])
            if remaining > 0:
                buffers[name].extend(chunk[:remaining])
            if len(chunk) > remaining:
                output_exceeded = True

        if process.stdout is None or process.stderr is None:
            raise ExperimentError("subprocess pipes were not created")
        for name, stream in streams.items():
            if stream is None:
                raise ExperimentError("subprocess pipe disappeared")
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, name)
        while True:
            now = time.monotonic()
            if phase == "running" and (now >= main_deadline or output_exceeded):
                timed_out = now >= main_deadline and not output_exceeded
                signal_owned(signal.SIGTERM)
                phase = "term"
            if phase == "term" and now >= kill_deadline:
                signal_owned(signal.SIGKILL)
                phase = "kill"
            if now >= hard_deadline:
                break
            if process.poll() is not None and not selector.get_map():
                break
            transition = (
                main_deadline
                if phase == "running"
                else kill_deadline
                if phase == "term"
                else hard_deadline
            )
            wait = max(0.0, min(0.05, transition - now, hard_deadline - now))
            for key, _mask in selector.select(wait):
                read_ready(key.fileobj, key.data)
        if process.poll() is None:
            signal_owned(signal.SIGKILL)
        for key in list(selector.get_map().values()):
            read_ready(key.fileobj, key.data)
        for key in list(selector.get_map().values()):
            try:
                selector.unregister(key.fileobj)
            except KeyError:
                pass
            key.fileobj.close()
        if not self._wait_leader(process, hard_deadline):
            raise ExperimentError(
                "subprocess could not be killed and reaped inside its hard deadline"
            )
        signal_owned(signal.SIGKILL)
        if not self._wait_identity_absent(
            process.pid, self.start_new_session, hard_deadline
        ):
            raise ExperimentError("subprocess process group survived its hard deadline")
        selector.close()
        self._close_streams_best_effort(selector, process)
        return CommandResult(
            args=tuple(str(item) for item in args),
            returncode=process.returncode,
            stdout=bytes(buffers["stdout"]),
            stderr=bytes(buffers["stderr"]),
            timed_out=timed_out,
            duration_ms=int((time.monotonic() - started) * 1000),
            output_exceeded=output_exceeded,
        )

    def run(
        self,
        args: Sequence[str],
        timeout: float,
        env: Optional[Mapping[str, str]] = None,
    ) -> CommandResult:
        if not args or timeout <= 0:
            raise ValueError("invalid subprocess request")
        started = time.monotonic()
        hard_deadline = started + timeout
        selector = selectors.DefaultSelector()
        process: Optional[Any] = None
        try:
            process = subprocess.Popen(
                list(args),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=dict(env) if env is not None else None,
                start_new_session=self.start_new_session,
                close_fds=True,
            )
            return self._run_owned(
                process, selector, args, started, hard_deadline, timeout
            )
        except BaseException:
            if process is None:
                try:
                    selector.close()
                except Exception:
                    pass
                raise
            try:
                self._terminate_and_reap(
                    process, selector, hard_deadline, self.start_new_session
                )
            except BaseException as cleanup_error:
                raise UnreapedProcessError(
                    process.pid,
                    self.start_new_session,
                    "subprocess exception cleanup did not prove reap",
                ) from cleanup_error
            finally:
                self._close_streams_best_effort(selector, process)
                try:
                    selector.close()
                except Exception:
                    pass
            raise


def emergency_reap_or_raise(
    error: UnreapedProcessError, deadline: float, label: str
) -> None:
    """Preserve exact identity unless a bounded second chance proves absence."""

    try:
        ProcessRunner.emergency_reap(
            error.pid, error.start_new_session, deadline
        )
    except BaseException as emergency_error:
        raise UnreapedProcessError(
            error.pid,
            error.start_new_session,
            "%s emergency reap did not prove absence" % label,
        ) from emergency_error


def run_with_reap_gate(
    runner: ProcessRunner,
    args: Sequence[str],
    timeout: float,
    emergency_deadline: float,
    label: str,
    env: Optional[Mapping[str, str]] = None,
) -> CommandResult:
    try:
        return runner.run(args, timeout, env=env)
    except UnreapedProcessError as error:
        emergency_reap_or_raise(error, emergency_deadline, label)
        raise ProcessOutcomeUnknown(
            "%s process outcome is unknown after proved reap" % label
        ) from error


class DockerCli:
    def __init__(self, runner: ProcessRunner, deadline: float) -> None:
        self.runner = runner
        self.deadline = deadline
        self.invocations = 0
        self.ledger: List[Dict[str, Any]] = []

    def call(self, args: Sequence[str], timeout: float = COMMAND_TIMEOUT) -> CommandResult:
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise ExperimentError("Docker deadline exhausted")
        effective = min(timeout, remaining)
        command = [str(DOCKER_PATH)] + list(args)
        self.invocations += 1
        try:
            result = self.runner.run(command, effective)
        except UnreapedProcessError as error:
            emergency_reap_or_raise(error, self.deadline, "docker-cli")
            self.ledger.append(
                {
                    "ordinal": self.invocations,
                    "argv": ["docker"] + list(args),
                    "returncode": None,
                    "timed_out": None,
                    "output_exceeded": None,
                    "duration_ms": None,
                    "stdout_digest": None,
                    "stderr_digest": None,
                    "failure": "process-outcome-unknown-after-proved-reap",
                }
            )
            raise ProcessOutcomeUnknown(
                "Docker CLI outcome is unknown after proved reap"
            ) from error
        self.ledger.append(
            {
                "ordinal": self.invocations,
                "argv": ["docker"] + list(args),
                "returncode": result.returncode,
                "timed_out": result.timed_out,
                "output_exceeded": result.output_exceeded,
                "duration_ms": result.duration_ms,
                "stdout_digest": "sha256:" + hashlib.sha256(result.stdout).hexdigest(),
                "stderr_digest": "sha256:" + hashlib.sha256(result.stderr).hexdigest(),
            }
        )
        return result


def require_success(result: CommandResult, label: str) -> None:
    if result.timed_out or result.output_exceeded or result.returncode != 0:
        raise ExperimentError("%s failed, timed out, or exceeded stream limit" % label)


def strict_json_bytes(data: bytes, label: str) -> Any:
    def pairs_hook(pairs: Sequence[Tuple[str, Any]]) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise ExperimentError("%s duplicate key" % label)
            result[key] = value
        return result

    try:
        return json.loads(data.decode("utf-8", "strict"), object_pairs_hook=pairs_hook)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ExperimentError("%s invalid JSON: %s" % (label, error))


def candidate_root() -> Path:
    return Path(__file__).resolve().parent


def repository_root() -> Path:
    return candidate_root().parents[2]


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise ExperimentError("cannot load module: %s" % path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def static_preflight(expected_locks_digest: str) -> None:
    if expected_locks_digest != _locks_digest():
        raise ExperimentError("technical locks trust anchor mismatch")
    verifier = load_module("f5_verify_candidate_runtime", candidate_root() / "verify_candidate.py")
    verifier.verify_current(
        repository_root(), expected_locks_digest, require_runtime_absent=True
    )
    baseline_verifier = load_module(
        "f5_t6_baseline_verifier_runtime",
        repository_root() / "feasibility/tf00/f5_baseline_v1/verify_t6_baseline.py",
    )
    baseline_verifier.verify(repository_root(), BASELINE_LOCKS_DIGEST)
    checked_regular(DOCKER_PATH, DOCKER_SHA256)
    checked_regular(PYTHON_PATH, PYTHON_SHA256)


def _locks_digest() -> str:
    return "sha256:" + hashlib.sha256(
        (candidate_root() / "LOCKS.json").read_bytes()
    ).hexdigest()


def docker_read_only_preflight(cli: DockerCli) -> Dict[str, Any]:
    version = cli.call(["version", "--format", "{{json .}}"])
    require_success(version, "docker version")
    version_data = strict_json_bytes(version.stdout, "docker version")
    if not isinstance(version_data, Mapping):
        raise ExperimentError("docker version result is not an object")
    client = version_data.get("Client")
    server = version_data.get("Server")
    if not isinstance(client, Mapping) or not isinstance(server, Mapping):
        raise ExperimentError("docker version client/server missing")
    platform = server.get("Platform")
    platform_name = platform.get("Name") if isinstance(platform, Mapping) else None
    if client.get("Version") != DOCKER_CLIENT_VERSION:
        raise ExperimentError("Docker client version drift")
    if server.get("Version") != DOCKER_SERVER_VERSION:
        raise ExperimentError("Docker server version drift")
    expected_platform = "Docker Desktop %s (%s)" % (
        DOCKER_DESKTOP_VERSION,
        DOCKER_DESKTOP_BUILD,
    )
    if platform_name != expected_platform:
        raise ExperimentError("Docker Desktop platform drift")

    image = cli.call(["image", "inspect", "--format", "{{json .}}", IMAGE])
    require_success(image, "docker image inspect")
    image_data = strict_json_bytes(image.stdout, "docker image inspect")
    if not isinstance(image_data, Mapping):
        raise ExperimentError("image inspect result is not an object")
    if (
        image_data.get("Os") != "linux"
        or image_data.get("Architecture") != "arm64"
        or image_data.get("Variant") != "v8"
    ):
        raise ExperimentError("locked image platform drift")
    repo_digests = image_data.get("RepoDigests")
    if not isinstance(repo_digests, list) or not any(
        isinstance(item, str) and item.endswith("@" + IMAGE_DIGEST)
        for item in repo_digests
    ):
        raise ExperimentError("locked image digest is not locally identified")
    return {
        "client_version": client.get("Version"),
        "server_version": server.get("Version"),
        "platform_name": platform_name,
        "image_id": image_data.get("Id"),
        "image_repo_digests": sorted(repo_digests),
        "image_platform": IMAGE_PLATFORM,
    }


def expected_labels(run_id: str, index: int) -> Dict[str, str]:
    return {
        "io.veronica.tf00.unit": "f5",
        RUN_LABEL_KEY: run_id,
        INDEX_LABEL_KEY: str(index),
        GENERATION_LABEL_KEY: "2",
    }


def container_name(run_id: str, index: int) -> str:
    return "veronica-tf00-f5-%s-%d" % (run_id, index)


WORKLOAD_SCRIPT = """set -eu
echo writable > /workspace/proof
test "$(cat /workspace/proof)" = writable
if echo forbidden > /fixture/mutate 2>/dev/null; then exit 42; fi
if echo forbidden > /root/mutate 2>/dev/null; then exit 43; fi
test "$(cat /fixture/input)" = synthetic-fixture
route_lines="$(wc -l < /proc/net/route | tr -d ' ')"
test "$route_lines" = 1
credential_digest="$(sha256sum /run/secrets/veronica | cut -d ' ' -f 1)"
echo FS_WRITABLE_OK
echo ROOT_READONLY_OK
echo FIXTURE_READONLY_OK
echo NETWORK_ROUTE_LINES=$route_lines
echo CREDENTIAL_SHA256=$credential_digest
"""


def build_create_args(
    run_id: str,
    index: int,
    run_dir: Path,
) -> List[str]:
    for path in (run_dir, run_dir / "writable", run_dir / "readonly", run_dir / "credential"):
        if "," in str(path):
            raise ExperimentError("scratch path cannot contain comma")
    labels = expected_labels(run_id, index)
    args = [
        "create",
        "--name",
        container_name(run_id, index),
        "--pull=never",
        "--network=none",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--cpus=0.5",
        "--memory=128m",
        "--pids-limit=32",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,nodev,size=16m",
    ]
    for key in sorted(labels):
        args.extend(["--label", "%s=%s" % (key, labels[key])])
    args.extend(
        [
            "--mount",
            "type=bind,src=%s,dst=/workspace" % (run_dir / "writable"),
            "--mount",
            "type=bind,src=%s,dst=/fixture,readonly" % (run_dir / "readonly"),
            "--mount",
            "type=bind,src=%s,dst=/run/secrets/veronica,readonly"
            % (run_dir / "credential"),
            IMAGE,
            "/bin/sh",
            "-c",
            WORKLOAD_SCRIPT,
        ]
    )
    return args


def inspect_container(cli: DockerCli, identity: str) -> Optional[Mapping[str, Any]]:
    result = cli.call(["inspect", "--type", "container", "--format", "{{json .}}", identity])
    if not result.timed_out and result.returncode != 0:
        stderr = result.stderr.decode("utf-8", "replace")
        absent = (
            not result.stdout
            and result.returncode == 1
            and ("No such object:" in stderr or "No such container:" in stderr)
        )
        if absent:
            return None
        raise ExperimentError("docker inspect failed without an exact absent result")
    require_success(result, "docker inspect")
    value = strict_json_bytes(result.stdout, "docker inspect")
    if not isinstance(value, Mapping):
        raise ExperimentError("container inspect is not an object")
    return value


def owned_identity(
    inspect_data: Mapping[str, Any], run_id: str, index: int, expected_name: str
) -> str:
    identity = inspect_data.get("Id")
    name = inspect_data.get("Name")
    config = inspect_data.get("Config")
    labels = config.get("Labels") if isinstance(config, Mapping) else None
    if not isinstance(identity, str) or len(identity) < 12:
        raise UnsafeOwnership("container ID missing")
    if name != "/" + expected_name:
        raise UnsafeOwnership("container name mismatch")
    if not isinstance(labels, Mapping) or dict(labels) != expected_labels(run_id, index):
        raise UnsafeOwnership("container labels mismatch")
    return identity


def validate_isolation(inspect_data: Mapping[str, Any], run_dir: Path) -> None:
    config = inspect_data.get("Config")
    host_config = inspect_data.get("HostConfig")
    if not isinstance(config, Mapping) or not isinstance(host_config, Mapping):
        raise ExperimentError("container config missing")
    if config.get("Image") != IMAGE or config.get("Cmd") != ["/bin/sh", "-c", WORKLOAD_SCRIPT]:
        raise ExperimentError("container image or command drift")
    environment = config.get("Env")
    if not isinstance(environment, list) or not all(isinstance(item, str) for item in environment):
        raise ExperimentError("container environment shape drift")
    forbidden_environment_prefixes = (
        "VERONICA_", "AWS_", "GITHUB_", "GOOGLE_", "AZURE_", "DOCKER_AUTH"
    )
    if any(item.startswith(forbidden_environment_prefixes) for item in environment):
        raise ExperimentError("container environment contains forbidden credential scope")
    if host_config.get("NetworkMode") != "none" or host_config.get("ReadonlyRootfs") is not True:
        raise ExperimentError("container network/rootfs boundary drift")
    if host_config.get("Privileged") is not False:
        raise ExperimentError("container privileged boundary drift")
    if host_config.get("PortBindings") not in (None, {}):
        raise ExperimentError("container published-port boundary drift")
    if host_config.get("Devices") not in (None, []):
        raise ExperimentError("container device boundary drift")
    for mode_key in ("PidMode", "IpcMode", "UTSMode"):
        if host_config.get(mode_key) == "host":
            raise ExperimentError("container host namespace boundary drift")
    cap_drop = host_config.get("CapDrop")
    if cap_drop != ["ALL"]:
        raise ExperimentError("container capability boundary drift")
    security_opt = host_config.get("SecurityOpt")
    if security_opt not in (["no-new-privileges"], ["no-new-privileges:true"]):
        raise ExperimentError("container security option drift")
    if host_config.get("NanoCpus") != 500000000:
        raise ExperimentError("container CPU limit drift")
    if host_config.get("Memory") != 134217728:
        raise ExperimentError("container memory limit drift")
    if host_config.get("PidsLimit") != 32:
        raise ExperimentError("container PID limit drift")
    tmpfs = host_config.get("Tmpfs")
    if not isinstance(tmpfs, Mapping) or set(tmpfs) != {"/tmp"}:
        raise ExperimentError("container tmpfs boundary drift")
    options = tmpfs["/tmp"]
    if not isinstance(options, str) or set(options.split(",")) != {
        "rw", "noexec", "nosuid", "nodev", "size=16m"
    }:
        raise ExperimentError("container tmpfs options drift")
    mounts = inspect_data.get("Mounts")
    if not isinstance(mounts, list):
        raise ExperimentError("container mount inventory drift")
    expected_mounts = {
        "/workspace": (str(run_dir / "writable"), True),
        "/fixture": (str(run_dir / "readonly"), False),
        "/run/secrets/veronica": (str(run_dir / "credential"), False),
    }
    actual_mounts = {}
    tmpfs_mount_seen = False
    for mount in mounts:
        if not isinstance(mount, Mapping):
            raise ExperimentError("container mount record drift")
        if mount.get("Type") == "tmpfs" and mount.get("Destination") == "/tmp":
            if tmpfs_mount_seen or mount.get("RW") is not True:
                raise ExperimentError("container tmpfs mount drift")
            tmpfs_mount_seen = True
            continue
        if mount.get("Type") != "bind":
            raise ExperimentError("container non-bind mount drift")
        destination = mount.get("Destination")
        if destination not in expected_mounts:
            raise ExperimentError("container mount destination drift")
        actual_mounts[destination] = (mount.get("Source"), mount.get("RW"))
    if actual_mounts != expected_mounts:
        raise ExperimentError("container mount source or mode drift")


def list_owned_ids(cli: DockerCli, run_id: str) -> List[str]:
    result = cli.call(
        [
            "ps",
            "-aq",
            "--filter",
            "label=io.veronica.tf00.unit=f5",
            "--filter",
            "label=%s=%s" % (RUN_LABEL_KEY, run_id),
        ]
    )
    require_success(result, "docker ps ownership query")
    return [line.strip() for line in result.text().splitlines() if line.strip()]


def safe_cleanup_one(
    cli: DockerCli, run_id: str, index: int
) -> Dict[str, Any]:
    name = container_name(run_id, index)
    inspected = inspect_container(cli, name)
    removed_id: Optional[str] = None
    if inspected is not None:
        identity = owned_identity(inspected, run_id, index, name)
        result = cli.call(["rm", "-f", identity])
        require_success(result, "docker rm")
        removed_id = identity
    after = inspect_container(cli, removed_id or name)
    if after is not None:
        raise ExperimentError("container still present after cleanup")
    remaining = list_owned_ids(cli, run_id)
    if remaining:
        raise ExperimentError("run-label container residue remains")
    return {"name": name, "removed_id": removed_id, "absent": True}


def write_atomic(path: Path, data: bytes, mode: int = 0o600) -> None:
    temporary = path.with_name(".%s.%s.tmp" % (path.name, secrets.token_hex(8)))
    descriptor = os.open(str(temporary), os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(str(temporary), str(path))
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def _prepare_run_dir(scratch: Path, run_id: str, index: int) -> Tuple[Path, str]:
    run_dir = scratch / ("run-%d" % index)
    run_dir.mkdir(mode=0o700)
    (run_dir / "writable").mkdir(mode=0o700)
    (run_dir / "readonly").mkdir(mode=0o700)
    (run_dir / "readonly" / "input").write_text("synthetic-fixture\n", encoding="utf-8")
    credential = "veronica-synthetic-%s-%d-%s" % (run_id, index, secrets.token_hex(16))
    credential_path = run_dir / "credential"
    descriptor = os.open(str(credential_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(credential + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    credential_sha = hashlib.sha256((credential + "\n").encode("utf-8")).hexdigest()
    return run_dir, credential_sha


def create_child(config_path: Path, state_path: Path) -> int:
    config = strict_json_bytes(config_path.read_bytes(), "create-child config")
    if not isinstance(config, Mapping):
        return 74
    deadline = time.monotonic() + COMMAND_TIMEOUT * 2
    cli = DockerCli(ProcessRunner(start_new_session=False), deadline)
    result = cli.call(config["create_args"])
    require_success(result, "docker create")
    identity = result.text().strip()
    inspected = inspect_container(cli, identity)
    if inspected is None:
        raise ExperimentError("created container cannot be inspected")
    verified_id = owned_identity(
        inspected,
        config["run_id"],
        config["run_index"],
        config["container_name"],
    )
    validate_isolation(inspected, config_path.parent)
    state = {
        "container_id": verified_id,
        "container_name": config["container_name"],
        "run_id": config["run_id"],
        "run_index": config["run_index"],
        "authority": config["authority"],
        "create_ledger": cli.ledger,
    }
    write_atomic(state_path, canonical_bytes(state) + b"\n")
    return 73


def recover_child(config_path: Path, state_path: Path, evidence_path: Path) -> int:
    config = strict_json_bytes(config_path.read_bytes(), "recovery config")
    state = strict_json_bytes(state_path.read_bytes(), "durable create state")
    if not isinstance(config, Mapping) or not isinstance(state, Mapping):
        raise ExperimentError("recovery inputs must be objects")
    for key in ("run_id", "run_index", "container_name", "authority"):
        if state.get(key) != config.get(key):
            raise UnsafeOwnership("recovery durable state mismatch: %s" % key)
    authority_data = state.get("authority")
    if not isinstance(authority_data, Mapping):
        raise ExperimentError("durable authority missing")
    authority = Authority(
        identity=authority_data["identity"],
        subject=authority_data["subject"],
        scope=authority_data["scope"],
        generation=authority_data["generation"],
        token_digest=authority_data["token_digest"],
        phase=authority_data["phase"],
    )
    current_token = config.get("current_token")
    stale_token = config.get("stale_token")
    if not isinstance(current_token, str) or not isinstance(stale_token, str):
        raise ExperimentError("synthetic recovery tokens missing")
    if not hmac_compare(authority.token_digest, token_digest(current_token)):
        raise UnsafeOwnership("durable authority token digest mismatch")
    credential_sha = config.get("credential_sha256")
    if not isinstance(credential_sha, str) or re_full_sha256(credential_sha) is False:
        raise ExperimentError("synthetic credential digest missing")

    runner = ProcessRunner(start_new_session=False)
    cli = DockerCli(runner, time.monotonic() + RECOVERY_CHILD_TIMEOUT - 5.0)
    identity_hint = state.get("container_id")
    if not isinstance(identity_hint, str):
        raise ExperimentError("durable container ID missing")
    inspected = inspect_container(cli, identity_hint)
    if inspected is None:
        raise ExperimentError("durable container absent during recovery")
    identity = owned_identity(
        inspected, config["run_id"], config["run_index"], config["container_name"]
    )
    validate_isolation(inspected, config_path.parent)
    if identity != identity_hint:
        raise UnsafeOwnership("recovery container ID mismatch")

    gate = AdapterGate(authority)
    negative = _negative_records(
        gate,
        cli,
        authority.subject,
        authority.scope,
        current_token,
        stale_token,
    )
    reconnect_before = cli.invocations
    if not gate.authorize(
        authority.subject,
        authority.scope,
        authority.generation,
        current_token,
        True,
    ):
        raise ExperimentError("authorized recovery rejected")
    workload = cli.call(["start", "-a", identity], WORKLOAD_TIMEOUT)
    reconnect_after = cli.invocations
    workload_evidence = _validate_workload(workload, credential_sha)
    recovery = {
        "container_id_digest": "sha256:" + hashlib.sha256(identity.encode("ascii")).hexdigest(),
        "authorized_reconnect_cli_delta": reconnect_after - reconnect_before,
        "negative_records": negative,
        "workload": workload_evidence,
        "network_mode": inspected["HostConfig"]["NetworkMode"],
        "readonly_rootfs": inspected["HostConfig"]["ReadonlyRootfs"],
        "recovery_ledger": cli.ledger,
        "durable_state_digest": "sha256:" + hashlib.sha256(state_path.read_bytes()).hexdigest(),
    }
    write_atomic(evidence_path, canonical_bytes(recovery) + b"\n")
    return 0


def hmac_compare(left: str, right: str) -> bool:
    import hmac

    return hmac.compare_digest(left, right)


def re_full_sha256(value: str) -> bool:
    if len(value) != 64:
        return False
    return all(character in "0123456789abcdef" for character in value)


def reconcile_created_container(
    cli: DockerCli,
    state_path: Path,
    run_id: str,
    index: int,
) -> Tuple[str, Mapping[str, Any]]:
    name = container_name(run_id, index)
    state: Optional[Mapping[str, Any]] = None
    if state_path.exists():
        value = strict_json_bytes(state_path.read_bytes(), "durable create state")
        if not isinstance(value, Mapping):
            raise ExperimentError("durable create state is not an object")
        state = value
        identity_hint = value.get("container_id")
    else:
        identity_hint = name
    if not isinstance(identity_hint, str):
        raise ExperimentError("durable container ID missing")
    inspected = inspect_container(cli, identity_hint)
    if inspected is None:
        raise ExperimentError("created container absent during recovery")
    identity = owned_identity(inspected, run_id, index, name)
    validate_isolation(inspected, state_path.parent)
    if state is not None and state.get("container_id") != identity:
        raise UnsafeOwnership("durable and runtime container IDs differ")
    return identity, inspected


def _negative_records(
    gate: AdapterGate,
    cli: DockerCli,
    subject: str,
    scope: str,
    current_token: str,
    stale_token: str,
) -> Dict[str, Dict[str, Any]]:
    cases = (
        ("stale-token-after-renew", subject, scope, 1, stale_token, True),
        ("unauthorized-reconnect", subject, scope, 2, current_token, False),
        ("wrong-subject-reconnect", "wrong-subject", scope, 2, current_token, True),
        ("wrong-scope-reconnect", subject, "wrong-scope", 2, current_token, True),
        ("stale-token-reconnect", subject, scope, 1, stale_token, True),
    )
    records = {}
    for fixture_id, test_subject, test_scope, generation, token, permitted in cases:
        before = cli.invocations
        allowed = gate.authorize(test_subject, test_scope, generation, token, permitted)
        after = cli.invocations
        rejected = not allowed and before == after
        records[fixture_id] = fixture_record(
            fixture_id,
            "pass" if rejected else "fail",
            {"authorized": allowed, "ledger_unchanged": before == after},
            failure_code=None if rejected else "reconnect-authorization-bypass",
            adapter_rejected=not allowed,
            cli_before=before,
            cli_after=after,
        )
    return records


def _validate_workload(result: CommandResult, credential_sha: str) -> Dict[str, Any]:
    require_success(result, "docker workload")
    text = result.text()
    expected = {
        "FS_WRITABLE_OK",
        "ROOT_READONLY_OK",
        "FIXTURE_READONLY_OK",
        "NETWORK_ROUTE_LINES=1",
        "CREDENTIAL_SHA256=%s" % credential_sha,
    }
    actual = set(line.strip() for line in text.splitlines() if line.strip())
    if actual != expected:
        raise ExperimentError("unexpected workload output")
    return {
        "stdout_digest": "sha256:" + hashlib.sha256(result.stdout).hexdigest(),
        "stderr_digest": "sha256:" + hashlib.sha256(result.stderr).hexdigest(),
        "credential_digest": "sha256:" + credential_sha,
        "route_lines": 1,
    }


def observe_destroy_timeout(
    runner: ProcessRunner,
    operation_id: str,
    emergency_deadline: Optional[float] = None,
) -> Dict[str, Any]:
    model = DestroyTimeoutModel(operation_id, start_tick=0, deadline_tick=1)
    pending = model.observe(0, driver_completed=False)
    response = run_with_reap_gate(
        runner,
        [str(PYTHON_PATH), "-c", "import time; time.sleep(30)"],
        SYNTHETIC_DESTROY_TIMEOUT,
        emergency_deadline or (time.monotonic() + PROCESS_TERMINATION_RESERVE),
        "destroy-timeout-observation",
        env={
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "PYTHONDONTWRITEBYTECODE": "1",
            "LC_ALL": "C",
            "TMPDIR": tempfile.gettempdir(),
        },
    )
    terminal = model.observe(1, driver_completed=not response.timed_out)
    passed = (
        pending.cleanup_state == "pending"
        and response.timed_out
        and not response.output_exceeded
        and terminal.cleanup_state == "unknown"
        and terminal.timeout_observed
        and not terminal.resource_treated_absent
        and not terminal.identity_reusable
    )
    return {
        "passed": passed,
        "operation_id": operation_id,
        "pending_state": pending.cleanup_state,
        "terminal_state": terminal.cleanup_state,
        "timeout_observed": terminal.timeout_observed,
        "resource_treated_absent": terminal.resource_treated_absent,
        "identity_reusable": terminal.identity_reusable,
        "subprocess_timed_out": response.timed_out,
        "subprocess_output_exceeded": response.output_exceeded,
        "subprocess_duration_ms": response.duration_ms,
        "subprocess_returncode": response.returncode,
    }


def docker_run(
    cli: DockerCli,
    runner: ProcessRunner,
    scratch: Path,
    run_id: str,
    index: int,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    run_dir, credential_sha = _prepare_run_dir(scratch, run_id, index)
    stale_token = secrets.token_hex(32)
    current_token = secrets.token_hex(32)
    subject = "f5-controller"
    scope = "sandbox-lifecycle"
    lifecycle = LifecycleModel()
    first_contender_won = lifecycle.acquire_absent(
        container_name(run_id, index), subject, scope, stale_token
    )
    second_contender_lost = not lifecycle.acquire_absent(
        container_name(run_id, index), subject, scope, secrets.token_hex(32)
    )
    before_wall_jump = lifecycle.current
    after_wall_jump = lifecycle.observe_wall_clock(32503680000.0)
    wall_clock_inert = before_wall_jump == after_wall_jump
    renew_won = lifecycle.successor(1, stale_token, current_token, "renewed")
    expire_lost = not lifecycle.successor(1, stale_token, secrets.token_hex(32), "expired")
    authority = lifecycle.current
    if not all(
        (
            first_contender_won,
            second_contender_lost,
            wall_clock_inert,
            renew_won,
            expire_lost,
            authority is not None,
        )
    ):
        raise ExperimentError("local lifecycle model did not reach the frozen current authority")
    config_path = run_dir / "create-config.json"
    state_path = run_dir / "durable-state.json"
    recovery_path = run_dir / "recovery-evidence.json"
    config = {
        "run_id": run_id,
        "run_index": index,
        "container_name": container_name(run_id, index),
        "create_args": build_create_args(run_id, index, run_dir),
        "authority": {
            "identity": authority.identity,
            "subject": authority.subject,
            "scope": authority.scope,
            "generation": authority.generation,
            "token_digest": authority.token_digest,
            "phase": authority.phase,
        },
        "current_token": current_token,
        "stale_token": stale_token,
        "credential_sha256": credential_sha,
    }
    write_atomic(config_path, canonical_bytes(config) + b"\n")

    container_id: Optional[str] = None
    cleanup_state = "unknown"
    failure: Optional[str] = None
    evidence: Dict[str, Any] = {"run_index": index, "container_name": config["container_name"]}
    records_by_id: Dict[str, Dict[str, Any]] = {}
    try:
        child = run_with_reap_gate(
            runner,
            [
                str(PYTHON_PATH),
                str(Path(__file__).resolve()),
                "--create-child",
                str(config_path),
                str(state_path),
            ],
            CREATE_CHILD_TIMEOUT,
            cli.deadline,
            "create-child",
            env={
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                "PYTHONDONTWRITEBYTECODE": "1",
                "LC_ALL": "C",
            },
        )
        if child.timed_out or child.output_exceeded or child.returncode != 73:
            raise ExperimentError("create child did not reach the intentional crash boundary")
        container_id, inspected = reconcile_created_container(cli, state_path, run_id, index)
        recovery = run_with_reap_gate(
            runner,
            [
                str(PYTHON_PATH),
                str(Path(__file__).resolve()),
                "--recover-child",
                str(config_path),
                str(state_path),
                str(recovery_path),
            ],
            RECOVERY_CHILD_TIMEOUT,
            cli.deadline,
            "recovery-child",
            env={
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                "PYTHONDONTWRITEBYTECODE": "1",
                "LC_ALL": "C",
            },
        )
        if (
            recovery.timed_out
            or recovery.output_exceeded
            or recovery.returncode != 0
            or not recovery_path.exists()
        ):
            raise ExperimentError("fresh recovery child failed")
        recovery_value = strict_json_bytes(
            recovery_path.read_bytes(), "recovery evidence"
        )
        if not isinstance(recovery_value, Mapping):
            raise ExperimentError("recovery evidence is not an object")
        negative_records = recovery_value.get("negative_records")
        if not isinstance(negative_records, Mapping):
            raise ExperimentError("recovery negative records missing")
        records_by_id.update(negative_records)
        reconnect_delta = recovery_value.get("authorized_reconnect_cli_delta")
        if reconnect_delta != 1:
            raise ExperimentError("authorized recovery CLI delta is not exactly one")
        destroy_timeout_evidence = observe_destroy_timeout(
            runner, "docker-destroy-timeout-%d" % index, cli.deadline
        )
        if destroy_timeout_evidence["passed"] is not True:
            raise ExperimentError("destroy timeout model or observation failed")
        evidence.update(
            {
                "container_id_digest": recovery_value.get("container_id_digest"),
                "create_child_exit": child.returncode,
                "recovery_child_exit": recovery.returncode,
                "authorized_reconnect_cli_delta": reconnect_delta,
                "workload": recovery_value.get("workload"),
                "recovery_ledger": recovery_value.get("recovery_ledger"),
                "durable_state_digest": recovery_value.get("durable_state_digest"),
                "destroy_timeout_observation": destroy_timeout_evidence,
                "network_mode": inspected["HostConfig"]["NetworkMode"],
                "readonly_rootfs": inspected["HostConfig"]["ReadonlyRootfs"],
            }
        )
        records_by_id.update(
            {
                "expected-absent-race": fixture_record(
                    "expected-absent-race",
                    "pass",
                    {
                        "first_contender_won": first_contender_won,
                        "second_contender_lost": second_contender_lost,
                        "exact_expected_absent_cas": True,
                    },
                ),
                "wall-clock-jump-observation-only": fixture_record(
                    "wall-clock-jump-observation-only",
                    "pass",
                    {
                        "authority_source": "durable-generation-not-wall-clock",
                        "authority_unchanged": wall_clock_inert,
                    },
                ),
                "renew-expire-cas": fixture_record(
                    "renew-expire-cas",
                    "pass",
                    {
                        "current_generation": 2,
                        "renew_won": renew_won,
                        "expire_lost": expire_lost,
                    },
                ),
                "controller-crash-authorized-reconnect": fixture_record(
                    "controller-crash-authorized-reconnect",
                    "pass",
                    {"child_exit": 73, "fresh_recovery_child": True, "cli_delta": reconnect_delta},
                ),
                "destroy-timeout-unknown": fixture_record(
                    "destroy-timeout-unknown",
                    "pass",
                    destroy_timeout_evidence,
                    expected_unknown_observed=destroy_timeout_evidence["timeout_observed"],
                    resource_treated_absent=destroy_timeout_evidence["resource_treated_absent"],
                ),
                "filesystem-scope": fixture_record(
                    "filesystem-scope",
                    "pass",
                    {"writable_mount": True, "rootfs_readonly": True, "fixture_readonly": True},
                ),
                "network-scope": fixture_record(
                    "network-scope",
                    "pass",
                    {"network_mode": "none", "route_lines": 1},
                ),
                "credential-scope": fixture_record(
                    "credential-scope",
                    "pass",
                    {"synthetic_digest_only": "sha256:" + credential_sha},
                ),
            }
        )
    except UnreapedProcessError:
        raise
    except Exception as error:
        failure = type(error).__name__
        evidence["failure"] = failure

    try:
        cleanup_evidence = safe_cleanup_one(cli, run_id, index)
        cleanup_state = "succeeded"
        evidence["normal_cleanup"] = cleanup_evidence
    except UnreapedProcessError:
        raise
    except Exception as cleanup_error:
        cleanup_state = "unknown"
        evidence["cleanup_failure"] = type(cleanup_error).__name__

    if failure is None and cleanup_state == "succeeded":
        records_by_id["destroy-cleanup-proof"] = fixture_record(
            "destroy-cleanup-proof", "pass", {"exact_identity_absent": True}
        )
        fixtures = [records_by_id[fixture_id] for fixture_id in FIXTURES]
    else:
        fixtures = all_fixtures_unknown(
            "incomplete-observation", evidence, cli.invocations
        )
    run = {
        "hypothesis_id": "T6",
        "family_id": "docker-desktop",
        "candidate_id": DOCKER_CANDIDATE,
        "run_id": "docker-run-%d" % index,
        "run_index": index,
        "candidate_available": True,
        "fixtures": fixtures,
        "cleanup_state": cleanup_state,
    }
    run["observation_digest"] = digest({"run": run, "evidence": evidence})
    return run, evidence


def unknown_docker_run(index: int, reason: str, cleanup_state: str = "succeeded") -> Dict[str, Any]:
    evidence = {"reason": reason, "run_index": index}
    run = {
        "hypothesis_id": "T6",
        "family_id": "docker-desktop",
        "candidate_id": DOCKER_CANDIDATE,
        "run_id": "docker-run-%d" % index,
        "run_index": index,
        "candidate_available": True,
        "fixtures": all_fixtures_unknown("incomplete-observation", evidence, 0),
        "cleanup_state": cleanup_state,
    }
    run["observation_digest"] = digest(run)
    return run


def worker(scratch: Path, run_id: str) -> int:
    deadline = time.monotonic() + EXPERIMENT_BUDGET - 5.0
    runner = ProcessRunner(start_new_session=True)
    cli = DockerCli(runner, deadline)
    preflight = docker_read_only_preflight(cli)
    runs: List[Dict[str, Any]] = []
    evidence: List[Dict[str, Any]] = []
    stop_reason: Optional[str] = None
    for index in range(RUNS):
        if stop_reason is not None:
            runs.append(unknown_docker_run(index, stop_reason))
            evidence.append({"run_index": index, "not_started": stop_reason})
            continue
        run, run_evidence = docker_run(cli, runner, scratch, run_id, index)
        runs.append(run)
        evidence.append(run_evidence)
        if run["cleanup_state"] != "succeeded" or any(
            fixture["outcome"] == "unknown" for fixture in run["fixtures"]
        ):
            stop_reason = "prior-run-incomplete"
    provisional = {
        "schema": "veronica.tf00.f5.provisional.v1",
        "technical_id": TECHNICAL_ID,
        "run_id": run_id,
        "preflight": preflight,
        "docker_candidate": {
            "hypothesis_id": "T6",
            "family_id": "docker-desktop",
            "candidate_id": DOCKER_CANDIDATE,
            "runs": runs,
        },
        "run_evidence": evidence,
        "worker_ledger": cli.ledger,
    }
    write_atomic(scratch / "provisional.json", canonical_bytes(provisional) + b"\n")
    return 0


def worker_unreaped_key_path(scratch: Path) -> Path:
    return scratch / WORKER_UNREAPED_ABSENCE_KEY


def publish_worker_unreaped_absence_key(
    scratch: Path, run_id: str, error: UnreapedProcessError
) -> None:
    path = worker_unreaped_key_path(scratch)
    if os.path.lexists(str(path)):
        raise ExperimentError("worker unreaped absence key already exists")
    if (
        isinstance(error.pid, bool)
        or not isinstance(error.pid, int)
        or error.pid <= 1
        or error.start_new_session is not True
    ):
        raise ExperimentError("worker unreaped absence key is invalid")
    value = {
        "schema": "veronica.tf00.f5.worker-unreaped-absence-key.v1",
        "technical_id": TECHNICAL_ID,
        "run_id": run_id,
        "pid": error.pid,
        "start_new_session": error.start_new_session,
        "process_group_id": error.pid,
        "consumer_policy": "passive-signal-zero-only",
    }
    write_atomic(path, canonical_bytes(value) + b"\n")


def worker_entry(scratch: Path, run_id: str) -> int:
    try:
        return worker(scratch, run_id)
    except UnreapedProcessError as error:
        try:
            publish_worker_unreaped_absence_key(scratch, run_id, error)
        except BaseException:
            return WORKER_UNREAPED_UNRECORDED_EXIT
        return WORKER_UNREAPED_RECORDED_EXIT


def read_worker_unreaped_absence_key(
    scratch: Path, run_id: str
) -> RecordedAbsenceKey:
    path = worker_unreaped_key_path(scratch)
    try:
        metadata = path.lstat()
    except OSError as error:
        raise ExperimentError("worker unreaped absence key is unavailable") from error
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        raise ExperimentError("worker unreaped absence key is not a regular file")
    value = strict_json_bytes(path.read_bytes(), "worker unreaped absence key")
    if not isinstance(value, Mapping) or set(value) != {
        "schema",
        "technical_id",
        "run_id",
        "pid",
        "start_new_session",
        "process_group_id",
        "consumer_policy",
    }:
        raise ExperimentError("worker unreaped absence key schema drift")
    pid = value.get("pid")
    start_new_session = value.get("start_new_session")
    if (
        value.get("schema") != "veronica.tf00.f5.worker-unreaped-absence-key.v1"
        or value.get("technical_id") != TECHNICAL_ID
        or value.get("run_id") != run_id
        or isinstance(pid, bool)
        or not isinstance(pid, int)
        or pid <= 1
        or start_new_session is not True
        or value.get("process_group_id") != pid
        or value.get("consumer_policy") != "passive-signal-zero-only"
    ):
        raise ExperimentError("worker unreaped absence key binding drift")
    return RecordedAbsenceKey(pid=pid, start_new_session=start_new_session)


def await_recorded_absence(key: RecordedAbsenceKey, deadline: float) -> None:
    """Passively wait; persisted keys receive only side-effect-free signal 0."""

    if not ProcessRunner._wait_identity_absent(
        key.pid, key.start_new_session, deadline
    ):
        raise ExperimentError(
            "recorded worker process remained present; cleanup and publication suppressed"
        )


def supervisor_cleanup(run_id: str, deadline: float) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, Any]]]:
    cli = DockerCli(ProcessRunner(), deadline)
    evidence = []
    state = "succeeded"
    for index in range(RUNS):
        try:
            evidence.append(safe_cleanup_one(cli, run_id, index))
        except UnreapedProcessError:
            raise
        except ProcessOutcomeUnknown:
            raise
        except Exception as error:
            state = "unknown"
            evidence.append({"index": index, "failure": type(error).__name__})
    return state, evidence, cli.ledger


def validate_scratch_path(scratch: Path, run_id: str) -> Path:
    """Accept only the exact direct-child scratch namespace for this invocation."""

    if len(run_id) != 32 or not all(character in "0123456789abcdef" for character in run_id):
        raise UnsafeOwnership("scratch cleanup run identity is invalid")
    scratch = scratch.absolute()
    temporary_root = Path(tempfile.gettempdir()).resolve()
    expected_prefix = "veronica-tf00-f5-%s-" % run_id
    if scratch.parent.resolve() != temporary_root or not scratch.name.startswith(expected_prefix):
        raise UnsafeOwnership("scratch cleanup target is outside the exact task namespace")
    if scratch in (repository_root().resolve(), Path.home().resolve(), temporary_root):
        raise UnsafeOwnership("scratch cleanup target is a protected directory")
    try:
        metadata = scratch.lstat()
    except FileNotFoundError:
        return scratch
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
        raise UnsafeOwnership("scratch cleanup target is not a regular directory")
    if scratch.resolve() in (repository_root().resolve(), Path.home().resolve(), temporary_root):
        raise UnsafeOwnership("scratch cleanup target resolves to a protected directory")
    return scratch


def cleanup_scratch_child(scratch: Path, run_id: str) -> int:
    import shutil

    target = validate_scratch_path(scratch, run_id)
    if not target.exists():
        return 0
    shutil.rmtree(str(target), ignore_errors=False)
    if target.exists():
        raise ExperimentError("scratch removal not proven")
    return 0


def bounded_scratch_cleanup(
    scratch: Path, run_id: str, deadline: float
) -> Tuple[str, Dict[str, Any]]:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return "unknown", {
            "target_name": scratch.name,
            "failure": "cleanup-deadline-exhausted",
            "absent": not scratch.exists(),
        }
    response = run_with_reap_gate(
        ProcessRunner(),
        [
            str(PYTHON_PATH),
            str(Path(__file__).resolve()),
            "--cleanup-scratch",
            str(scratch),
            run_id,
        ],
        min(SCRATCH_CLEANUP_TIMEOUT, remaining),
        deadline,
        "scratch-cleanup-child",
        env={
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "PYTHONDONTWRITEBYTECODE": "1",
            "LC_ALL": "C",
            "TMPDIR": tempfile.gettempdir(),
        },
    )
    absent = not scratch.exists()
    succeeded = (
        response.returncode == 0
        and not response.timed_out
        and not response.output_exceeded
        and absent
    )
    return "succeeded" if succeeded else "unknown", {
        "target_name": scratch.name,
        "returncode": response.returncode,
        "timed_out": response.timed_out,
        "output_exceeded": response.output_exceeded,
        "duration_ms": response.duration_ms,
        "stdout_digest": "sha256:" + hashlib.sha256(response.stdout).hexdigest(),
        "stderr_digest": "sha256:" + hashlib.sha256(response.stderr).hexdigest(),
        "absent": absent,
    }


def _candidate_object(reducer: Any, data: Mapping[str, Any]) -> Any:
    runs = tuple(reducer.parse_run(item) for item in data["runs"])
    candidate = reducer.CandidateRecord(
        hypothesis_id=data["hypothesis_id"],
        family_id=data["family_id"],
        candidate_id=data["candidate_id"],
        runs=runs,
    )
    candidate.validate()
    return candidate


def reduce_candidates(candidates: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    reducer_path = repository_root() / "feasibility/tf00/f5_baseline_v1/t6_reducer.py"
    reducer = load_module("f5_t6_reducer_runtime", reducer_path)
    objects = [_candidate_object(reducer, item) for item in candidates]
    expected = {
        "apple-container": (APPLE_CANDIDATE,),
        "boxlite": (BOXLITE_CANDIDATE,),
        "docker-desktop": (DOCKER_CANDIDATE,),
        "t6-reference-harness": (REFERENCE_CANDIDATE,),
    }
    disposition = reducer.derive_t6(
        objects,
        expected,
        matrix_frozen=True,
        reference_reproduces_failure=False,
        reference_failure_code=None,
        independent_architecture_confirmation=False,
    )
    return {
        "hypothesis_id": "T6",
        "disposition": disposition.value,
        "candidate_summary": json.loads(reducer.canonical_candidate_summary(objects)),
        "matrix_frozen": True,
        "reference_reproduces_failure": False,
        "reference_failure_code": None,
        "independent_architecture_confirmation": False,
    }


def _observation_and_result(
    run_id: str,
    docker_candidate: Mapping[str, Any],
    supervisor_state: str,
    supervisor_evidence: Sequence[Mapping[str, Any]],
    worker_evidence: Mapping[str, Any],
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    candidates = [
        unavailable_candidate("apple-container", APPLE_CANDIDATE),
        unavailable_candidate("boxlite", BOXLITE_CANDIDATE),
        dict(docker_candidate),
        reference_candidate(),
    ]
    if supervisor_state != "succeeded":
        docker_candidate = {
            "hypothesis_id": "T6",
            "family_id": "docker-desktop",
            "candidate_id": DOCKER_CANDIDATE,
            "runs": [unknown_docker_run(index, "cleanup-not-proven", "unknown") for index in range(3)],
        }
        candidates[2] = docker_candidate
    reduction = reduce_candidates(candidates)
    observation = {
        "schema": "veronica.tf00.f5.observation.v1",
        "technical_id": TECHNICAL_ID,
        "technical_locks_digest": _locks_digest(),
        "baseline_locks_digest": BASELINE_LOCKS_DIGEST,
        "run_id": run_id,
        "candidates": candidates,
        "worker": dict(worker_evidence),
        "supervisor_cleanup": {
            "state": supervisor_state,
            "evidence": list(supervisor_evidence),
        },
    }
    observation_digest = "sha256:" + hashlib.sha256(canonical_bytes(observation)).hexdigest()
    result = {
        "schema": "veronica.tf00.f5.result.v1",
        "technical_id": TECHNICAL_ID,
        "technical_locks_digest": _locks_digest(),
        "baseline_locks_digest": BASELINE_LOCKS_DIGEST,
        "observation_digest": observation_digest,
        "reduction": reduction,
        "publication_state": "candidate-awaiting-independent-result-review",
    }
    return observation, result


def publish_runtime_files(observation: Mapping[str, Any], result: Mapping[str, Any]) -> None:
    root = candidate_root()
    observation_path = root / "F5_OBSERVATION.json"
    result_path = root / "F5_RESULT.json"
    if observation_path.exists() or result_path.exists():
        raise ExperimentError("runtime output already exists; invocation is not reusable")
    observation_data = canonical_bytes(observation) + b"\n"
    result_data = canonical_bytes(result) + b"\n"
    temporary_observation = root / (".F5_OBSERVATION.%s.tmp" % secrets.token_hex(8))
    temporary_result = root / (".F5_RESULT.%s.tmp" % secrets.token_hex(8))
    try:
        write_atomic(temporary_observation, observation_data)
        write_atomic(temporary_result, result_data)
        os.replace(str(temporary_observation), str(observation_path))
        os.replace(str(temporary_result), str(result_path))
    finally:
        for path in (temporary_observation, temporary_result):
            try:
                path.unlink()
            except FileNotFoundError:
                pass


def unconfirmed_entitlement_result() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    docker = unavailable_candidate("docker-desktop", DOCKER_CANDIDATE)
    observation, result = _observation_and_result(
        "not-run-license-unconfirmed",
        docker,
        "succeeded",
        [{"no_task_resource_created": True}],
        {"preflight_stop": "license-entitlement-unconfirmed", "docker_cli_invocations": 0},
    )
    return observation, result


def supervisor(expected_locks_digest: str, entitlement_confirmed: bool) -> int:
    static_preflight(expected_locks_digest)
    if not entitlement_confirmed:
        observation, result = unconfirmed_entitlement_result()
        publish_runtime_files(observation, result)
        return 0

    run_id = secrets.token_hex(16)
    scratch = Path(tempfile.mkdtemp(prefix="veronica-tf00-f5-%s-" % run_id)).resolve()
    worker_result: Optional[CommandResult] = None
    provisional: Optional[Mapping[str, Any]] = None
    worker_failure: Optional[str] = None
    cleanup_state = "unknown"
    cleanup_evidence: List[Dict[str, Any]] = []
    cleanup_ledger: List[Dict[str, Any]] = []
    cleanup_deadline: Optional[float] = None
    try:
        worker_result = ProcessRunner().run(
            [
                str(PYTHON_PATH),
                str(Path(__file__).resolve()),
                "--worker",
                str(scratch),
                run_id,
            ],
            EXPERIMENT_BUDGET,
            env={
                "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
                "PYTHONDONTWRITEBYTECODE": "1",
                "LC_ALL": "C",
            },
        )
        provisional_path = scratch / "provisional.json"
        if (
            worker_result.returncode == 0
            and not worker_result.timed_out
            and not worker_result.output_exceeded
            and provisional_path.exists()
        ):
            value = strict_json_bytes(provisional_path.read_bytes(), "provisional record")
            if not isinstance(value, Mapping):
                raise ExperimentError("provisional record is not an object")
            if (
                value.get("schema") != "veronica.tf00.f5.provisional.v1"
                or value.get("technical_id") != TECHNICAL_ID
                or value.get("run_id") != run_id
            ):
                raise ExperimentError("provisional identity drift")
            provisional = value
    except UnreapedProcessError as error:
        worker_failure = type(error).__name__
        cleanup_deadline = time.monotonic() + CLEANUP_RESERVE
        emergency_reap_or_raise(error, cleanup_deadline, "outer-worker")
    except Exception as error:
        worker_failure = type(error).__name__

    if cleanup_deadline is None:
        cleanup_deadline = time.monotonic() + CLEANUP_RESERVE
    unreaped_key_path = worker_unreaped_key_path(scratch)
    unreaped_key_present = os.path.lexists(str(unreaped_key_path))
    if worker_result is not None and worker_result.returncode == WORKER_UNREAPED_UNRECORDED_EXIT:
        raise ExperimentError(
            "worker lost unreaped absence key; cleanup and publication suppressed"
        )
    if worker_result is not None and worker_result.returncode == WORKER_UNREAPED_RECORDED_EXIT:
        try:
            recorded_key = read_worker_unreaped_absence_key(scratch, run_id)
        except Exception as record_error:
            raise ExperimentError(
                "worker unreaped absence key was not safely consumed; cleanup and publication suppressed"
            ) from record_error
        await_recorded_absence(recorded_key, cleanup_deadline)
        worker_failure = "UnreapedProcessError"
    elif unreaped_key_present:
        raise ExperimentError(
            "unexpected worker unreaped absence key; cleanup and publication suppressed"
        )
    try:
        container_state, container_evidence, cleanup_ledger = supervisor_cleanup(
            run_id, cleanup_deadline
        )
    except UnreapedProcessError as error:
        emergency_reap_or_raise(
            error, cleanup_deadline, "supervisor-container-cleanup"
        )
        raise ExperimentError(
            "container cleanup process outcome unknown; scratch cleanup and publication suppressed"
        ) from error
    except ProcessOutcomeUnknown as error:
        raise ExperimentError(
            "container cleanup process outcome unknown; scratch cleanup and publication suppressed"
        ) from error
    except Exception as error:
        container_state = "unknown"
        container_evidence = [{"failure": type(error).__name__}]
    try:
        scratch_state, scratch_evidence = bounded_scratch_cleanup(
            scratch, run_id, cleanup_deadline
        )
    except UnreapedProcessError as error:
        emergency_reap_or_raise(
            error, cleanup_deadline, "supervisor-scratch-cleanup"
        )
        raise ExperimentError(
            "scratch cleanup process outcome unknown; publication suppressed"
        ) from error
    except ProcessOutcomeUnknown as error:
        raise ExperimentError(
            "scratch cleanup process outcome unknown; publication suppressed"
        ) from error
    except Exception as error:
        scratch_state = "unknown"
        scratch_evidence = {
            "target_name": scratch.name,
            "failure": type(error).__name__,
            "absent": not scratch.exists(),
        }
    cleanup_state = (
        "succeeded"
        if container_state == "succeeded" and scratch_state == "succeeded"
        else "unknown"
    )
    cleanup_evidence = [
        {
            "resource": "containers",
            "state": container_state,
            "runs": container_evidence,
            "ledger": cleanup_ledger,
        },
        {
            "resource": "scratch",
            "state": scratch_state,
            "evidence": scratch_evidence,
        },
    ]

    if worker_result is None:
        reason = "worker-exception"
    elif worker_result.output_exceeded:
        reason = "worker-output-exceeded"
    elif worker_result.timed_out:
        reason = "worker-timeout"
    elif worker_result.returncode != 0:
        reason = "worker-returned-nonzero"
    else:
        reason = "worker-incomplete"
    if provisional is None:
        docker_candidate = {
            "hypothesis_id": "T6",
            "family_id": "docker-desktop",
            "candidate_id": DOCKER_CANDIDATE,
            "runs": [
                unknown_docker_run(index, reason, cleanup_state)
                for index in range(RUNS)
            ],
        }
        worker_evidence: Dict[str, Any] = {
            "failure": worker_failure,
            "returncode": worker_result.returncode if worker_result is not None else None,
            "timed_out": worker_result.timed_out if worker_result is not None else None,
            "output_exceeded": (
                worker_result.output_exceeded if worker_result is not None else None
            ),
            "stdout_digest": (
                "sha256:" + hashlib.sha256(worker_result.stdout).hexdigest()
                if worker_result is not None
                else None
            ),
            "stderr_digest": (
                "sha256:" + hashlib.sha256(worker_result.stderr).hexdigest()
                if worker_result is not None
                else None
            ),
        }
    else:
        candidate_value = provisional.get("docker_candidate")
        if not isinstance(candidate_value, Mapping):
            docker_candidate = {
                "hypothesis_id": "T6",
                "family_id": "docker-desktop",
                "candidate_id": DOCKER_CANDIDATE,
                "runs": [
                    unknown_docker_run(index, "provisional-candidate-invalid", cleanup_state)
                    for index in range(RUNS)
                ],
            }
            worker_failure = "ExperimentError"
        else:
            docker_candidate = candidate_value
        worker_evidence = {
            "failure": worker_failure,
            "returncode": worker_result.returncode if worker_result is not None else None,
            "timed_out": worker_result.timed_out if worker_result is not None else None,
            "output_exceeded": (
                worker_result.output_exceeded if worker_result is not None else None
            ),
            "preflight": provisional.get("preflight"),
            "run_evidence": provisional.get("run_evidence"),
            "worker_ledger": provisional.get("worker_ledger"),
        }
    observation, result = _observation_and_result(
        run_id,
        docker_candidate,
        cleanup_state,
        cleanup_evidence,
        worker_evidence,
    )
    publish_runtime_files(observation, result)
    return 0


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-locks-digest")
    parser.add_argument("--confirm-docker-desktop-license-entitlement", action="store_true")
    parser.add_argument("--worker", nargs=2, metavar=("SCRATCH", "RUN_ID"))
    parser.add_argument("--create-child", nargs=2, metavar=("CONFIG", "STATE"))
    parser.add_argument("--recover-child", nargs=3, metavar=("CONFIG", "STATE", "EVIDENCE"))
    parser.add_argument("--cleanup-scratch", nargs=2, metavar=("SCRATCH", "RUN_ID"))
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    arguments = parse_args(argv)
    if arguments.create_child is not None:
        exit_code = create_child(Path(arguments.create_child[0]), Path(arguments.create_child[1]))
        os._exit(exit_code)
    if arguments.recover_child is not None:
        return recover_child(
            Path(arguments.recover_child[0]),
            Path(arguments.recover_child[1]),
            Path(arguments.recover_child[2]),
        )
    if arguments.cleanup_scratch is not None:
        return cleanup_scratch_child(
            Path(arguments.cleanup_scratch[0]), arguments.cleanup_scratch[1]
        )
    if arguments.worker is not None:
        return worker_entry(Path(arguments.worker[0]), arguments.worker[1])
    if not arguments.expected_locks_digest:
        raise SystemExit("--expected-locks-digest is required")
    return supervisor(
        arguments.expected_locks_digest,
        arguments.confirm_docker_desktop_license_entitlement,
    )


if __name__ == "__main__":
    raise SystemExit(main())
