"""Fail-closed Apple Container command adapter.

The adapter is inert on import. Tests inject a fake runner; U4 may inject the
real runner only after its separate authorization and foreign-state gates pass.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import subprocess
from typing import Any, Callable, Mapping, Sequence


class AdapterError(ValueError):
    pass


APPLE_CLI = "/usr/local/bin/container"
ALLOWED_TOP_LEVEL = frozenset({"system", "image", "network", "create", "list", "inspect", "start", "exec", "stop", "kill", "delete"})
FORBIDDEN_TOKENS = frozenset({"--all", "--force", "--prune", "push", "build", "save", "load", "tag", "volume", "machine", "builder", "k8s", "dns", "property"})
NEGATIVE_FIXTURES = frozenset({"stale-token-after-renew", "unauthorized-reconnect", "wrong-subject-reconnect", "wrong-scope-reconnect", "stale-token-reconnect"})


@dataclass
class CommandLedger:
    calls: list[tuple[str, ...]] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.calls)

    def snapshot(self) -> int:
        return self.count


@dataclass(frozen=True)
class CommandResult:
    argv: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str


def sanitized_environment(scratch: Path, *, extra: Mapping[str, str] | None = None) -> dict[str, str]:
    scratch = Path(scratch)
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(scratch / "home"),
        "TMPDIR": str(scratch / "tmp"),
        "LC_ALL": "C",
        "LANG": "C",
    }
    for key, value in (extra or {}).items():
        if key not in {"LC_ALL", "LANG"}:
            raise AdapterError(f"environment key is not allowlisted: {key}")
        env[key] = value
    return env


def credential_gate(*, authorization: bool, resolved_host: str, query_host: str, outcome: str) -> dict[str, Any]:
    if resolved_host != "docker.io" or query_host != resolved_host:
        raise AdapterError("credential host is outside the exact docker.io boundary")
    if outcome not in {"not-attempted", "key-not-found", "anonymous", "authorized-use"}:
        raise AdapterError("credential outcome is not bounded")
    if outcome == "authorized-use" and not authorization:
        raise AdapterError("credential use requires future owner authorization")
    if not authorization and outcome != "not-attempted":
        raise AdapterError("without authorization no Keychain query is permitted")
    return {
        "authorization_present": bool(authorization),
        "resolved_host": resolved_host,
        "query_host": query_host,
        "query": "attempted" if outcome != "not-attempted" else "not-attempted",
        "outcome": outcome,
        "secret_recorded": False,
    }


def foreign_state_gate(*, status: Mapping[str, Any], launchd: Mapping[str, Any]) -> bool:
    """Return true only for a locked, pre-mutation absent state."""
    return (
        status.get("state") == "absent"
        and status.get("namespace") == "com.apple.container."
        and status.get("timed_out") is False
        and launchd.get("namespace") == "com.apple.container."
        and launchd.get("present") is False
        and launchd.get("timed_out") is False
    )


def stop_ownership_gate(*, marker: Mapping[str, Any], start_succeeded: bool, status: Mapping[str, Any], launchd: Mapping[str, Any]) -> bool:
    return bool(
        marker.get("owned") is True
        and marker.get("invocation")
        and start_succeeded
        and status.get("app_root") == marker.get("app_root")
        and status.get("log_root") == marker.get("log_root")
        and launchd.get("identity") == marker.get("launchd_identity")
    )


class AppleAdapter:
    def __init__(
        self,
        *,
        cli_path: str = APPLE_CLI,
        runner: Callable[[Sequence[str], Mapping[str, str], float], CommandResult] | None = None,
        ledger: CommandLedger | None = None,
    ) -> None:
        self.cli_path = cli_path
        self.runner = runner or self._real_runner
        self.ledger = ledger or CommandLedger()

    @staticmethod
    def _real_runner(argv: Sequence[str], env: Mapping[str, str], timeout: float) -> CommandResult:
        completed = subprocess.run(
            list(argv),
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=dict(env),
            shell=False,
        )
        return CommandResult(tuple(argv), completed.returncode, completed.stdout, completed.stderr)

    def validate_argv(self, argv: Sequence[str]) -> tuple[str, ...]:
        args = tuple(argv)
        if not args or args[0] != self.cli_path:
            raise AdapterError("command must begin with the exact absolute Apple CLI")
        if any(token in FORBIDDEN_TOKENS for token in args[1:]):
            raise AdapterError("command contains a forbidden subcommand or flag")
        if any(token in {"sh", "bash", "zsh", "-c", "--shell"} for token in args[1:]):
            raise AdapterError("shell execution is forbidden")
        if len(args) < 2 or args[1] not in ALLOWED_TOP_LEVEL:
            raise AdapterError("top-level command is outside the allowlist")
        if args[1] == "system" and (len(args) < 3 or args[2] not in {"status", "version", "start", "stop"}):
            raise AdapterError("system command is outside the allowlist")
        if args[1] == "image" and (len(args) < 3 or args[2] not in {"pull", "inspect", "list"}):
            raise AdapterError("image command is outside the allowlist")
        if args[1] == "network" and (len(args) < 3 or args[2] not in {"create", "inspect", "list", "delete"}):
            raise AdapterError("network command is outside the allowlist")
        return args

    def run(self, argv: Sequence[str], *, scratch: Path, timeout: float = 20.0) -> CommandResult:
        args = self.validate_argv(argv)
        if timeout <= 0:
            raise AdapterError("command timeout must be positive")
        env = sanitized_environment(scratch)
        self.ledger.calls.append(args)
        return self.runner(args, env, timeout)

    def reject_pre_cli(self, fixture: str, *, expected: Mapping[str, Any], actual: Mapping[str, Any]) -> dict[str, Any]:
        if fixture not in NEGATIVE_FIXTURES:
            raise AdapterError("not a pre-CLI negative fixture")
        reason = {
            "stale-token-after-renew": "stale-token",
            "unauthorized-reconnect": "authorization",
            "wrong-subject-reconnect": "subject",
            "wrong-scope-reconnect": "scope",
            "stale-token-reconnect": "stale-token",
        }[fixture]
        if expected.get(reason) == actual.get(reason):
            raise AdapterError("negative fixture did not present a rejecting mismatch")
        before = self.ledger.snapshot()
        return {"fixture": fixture, "decision": "reject", "reason": reason, "cli_count_before": before, "cli_count_after": before}

    def command_plan(self, *, app_root: Path, log_root: Path) -> list[tuple[str, ...]]:
        return [
            (self.cli_path, "system", "status", "--format", "json"),
            (self.cli_path, "system", "version", "--format", "json"),
            (self.cli_path, "system", "start", "--app-root", str(app_root), "--log-root", str(log_root), "--disable-kernel-install", "--timeout", "60"),
        ]
