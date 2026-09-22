"""U4 invocation planner and fail-closed entry point.

The planner is pure. The execution entry point is deliberately explicit and
requires all future owner authorizations before any Apple command is called.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any, Mapping

from apple_adapter import AppleAdapter, AdapterError, credential_gate, foreign_state_gate, stop_ownership_gate
from reference_harness import FIXTURES, reference_run, reduce_three_runs


INVOCATION_RE = re.compile(r"^[0-9a-f]{32}$")
TOTAL_DEADLINE_SECONDS = 1200
PHASE_BUDGETS = {"preflight_start_image": 180, "apple_runs": 450, "reference": 30, "worker_reserve": 120, "cleanup": 300, "publication": 120}
REQUIRED_AUTHORIZATIONS = frozenset({"daemon", "public_registry", "container_vm", "invocation", "credential_read"})


class AuthorizationError(RuntimeError):
    pass


def validate_authorizations(authorizations: Mapping[str, bool]) -> None:
    missing = sorted(name for name in REQUIRED_AUTHORIZATIONS if not authorizations.get(name, False))
    if missing:
        raise AuthorizationError("missing owner authorization: " + ",".join(missing))


def validate_invocation_identity(invocation: str) -> str:
    if not INVOCATION_RE.fullmatch(invocation):
        raise ValueError("invocation must be exactly 128-bit lowercase hexadecimal")
    return invocation


def validate_deadlines() -> dict[str, int]:
    if sum(PHASE_BUDGETS.values()) != TOTAL_DEADLINE_SECONDS:
        raise AssertionError("phase budgets must consume exactly the hard deadline")
    return dict(PHASE_BUDGETS)


def build_invocation_plan(invocation: str, scratch: Path, *, credential_authorized: bool = False) -> dict[str, Any]:
    validate_invocation_identity(invocation)
    validate_deadlines()
    scratch = Path(scratch)
    app_root = scratch / f"app-{invocation}"
    log_root = scratch / f"log-{invocation}"
    network = f"veronica-tf00-t6-apple-{invocation}-net"
    names = [f"veronica-tf00-t6-apple-{invocation}-{index}" for index in range(3)]
    credential = credential_gate(
        authorization=credential_authorized,
        resolved_host="docker.io",
        query_host="docker.io",
        outcome="not-attempted" if not credential_authorized else "authorized-use",
    )
    return {
        "technical_id": "tf00-t6-apple-container-technical-successor-r1",
        "invocation": invocation,
        "scratch": str(scratch),
        "app_root": str(app_root),
        "log_root": str(log_root),
        "network": network,
        "container_names": names,
        "fixtures": list(FIXTURES),
        "credential": credential,
        "deadlines": validate_deadlines(),
        "runtime_outputs": ["F5_APPLE_OBSERVATION.json", "F5_APPLE_RESULT.json"],
        "no_retry": True,
    }


def execute_once(
    plan: Mapping[str, Any],
    *,
    authorizations: Mapping[str, bool],
    adapter: AppleAdapter,
    status: Mapping[str, Any],
    launchd: Mapping[str, Any],
) -> dict[str, Any]:
    """Enter U4 only after caller supplies all gates; no retry is possible."""
    validate_authorizations(authorizations)
    if not foreign_state_gate(status=status, launchd=launchd):
        return {"result": "unknown", "phase": "preflight", "mutation_count": 0, "reason": "foreign-or-ambiguous-service"}
    if not plan["credential"]["authorization_present"]:
        return {"result": "unknown", "phase": "preflight", "mutation_count": 0, "reason": "credential-read-authorization-missing"}
    marker = {
        "owned": True,
        "invocation": plan["invocation"],
        "app_root": plan["app_root"],
        "log_root": plan["log_root"],
        "launchd_identity": "com.apple.container.apiserver",
    }
    results = []
    try:
        # U4 owns all calls through this adapter; this function is never used by U3 tests.
        for argv in adapter.command_plan(app_root=Path(plan["app_root"]), log_root=Path(plan["log_root"])):
            results.append(adapter.run(argv, scratch=Path(plan["scratch"]), timeout=20.0))
    except (AdapterError, OSError, TimeoutError) as exc:
        return {"result": "unknown", "phase": "start", "mutation_count": adapter.ledger.count, "reason": type(exc).__name__}
    if not stop_ownership_gate(marker=marker, start_succeeded=True, status=status, launchd=launchd):
        return {"result": "unknown", "phase": "cleanup", "mutation_count": adapter.ledger.count, "reason": "service-ownership-not-proven"}
    return {"result": "unknown", "phase": "not-published", "mutation_count": adapter.ledger.count, "reason": "U4-runtime-publication-requires-reviewed-worker"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--invocation", default="00000000000000000000000000000001")
    parser.add_argument("--scratch", default="/tmp/veronica-tf00-u4")
    args = parser.parse_args(argv)
    try:
        plan = build_invocation_plan(args.invocation, Path(args.scratch), credential_authorized=False)
    except (ValueError, AdapterError) as exc:
        parser.error(str(exc))
    if not args.plan:
        parser.error("U4 execution requires a separately authorized worker; U3 exposes --plan only")
    print(json.dumps(plan, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
