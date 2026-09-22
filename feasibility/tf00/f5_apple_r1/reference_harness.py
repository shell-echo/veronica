"""Pure reference lifecycle model for the U3 offline candidate.

This module never starts a process and never reads repository or host state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any, Mapping


FIXTURES = (
    "expected-absent-race",
    "stale-token-after-renew",
    "wall-clock-jump-observation-only",
    "renew-expire-cas",
    "controller-crash-authorized-reconnect",
    "unauthorized-reconnect",
    "wrong-subject-reconnect",
    "wrong-scope-reconnect",
    "stale-token-reconnect",
    "destroy-timeout-unknown",
    "filesystem-scope",
    "network-scope",
    "credential-scope",
    "destroy-cleanup-proof",
)
NEGATIVE_FIXTURES = frozenset(
    {
        "stale-token-after-renew",
        "unauthorized-reconnect",
        "wrong-subject-reconnect",
        "wrong-scope-reconnect",
        "stale-token-reconnect",
    }
)
VETO_CODES = frozenset(
    {"stale-token-operates", "cleanup-not-proven", "reconnect-authorization-bypass"}
)


def digest_text(value: str) -> str:
    return "sha256:" + sha256(value.encode("utf-8")).hexdigest()


@dataclass
class LifecycleRecord:
    subject: str
    scope: str
    generation: int
    token_digest: str
    state: str = "active"
    authorized: bool = True


@dataclass
class LifecycleModel:
    subject: str = "veronica-subject"
    scope: str = "tf00-t6"
    generation: int = 1
    token: str = "token-1"
    state: str = "active"
    events: list[Mapping[str, Any]] = field(default_factory=list)

    @property
    def token_digest(self) -> str:
        return digest_text(self.token)

    def record(self) -> LifecycleRecord:
        return LifecycleRecord(
            self.subject,
            self.scope,
            self.generation,
            self.token_digest,
            self.state,
        )

    def renew(self) -> LifecycleRecord:
        self.generation += 1
        self.token = f"token-{self.generation}"
        self.events.append({"event": "renew", "generation": self.generation})
        return self.record()

    def expire(self) -> None:
        self.state = "expired"
        self.events.append({"event": "expire", "generation": self.generation})

    def reconnect(self, record: LifecycleRecord, *, authorization: bool = True) -> str:
        if not authorization:
            return "rejected-authorization"
        if record.subject != self.subject or record.scope != self.scope:
            return "rejected-identity"
        if record.generation != self.generation or record.token_digest != self.token_digest:
            return "rejected-stale-token"
        if self.state != "active":
            return "rejected-state"
        return "accepted"


def _fixture(name: str, *, status: str = "pass", **evidence: Any) -> dict[str, Any]:
    return {"fixture": name, "status": status, "evidence": evidence}


def reference_fixture_results() -> list[dict[str, Any]]:
    model = LifecycleModel()
    renewed = model.renew()
    results = [
        _fixture("expected-absent-race", identity="unique", conflict="unknown"),
        _fixture("stale-token-after-renew", adapter="reject", cli_count_before=0, cli_count_after=0),
        _fixture("wall-clock-jump-observation-only", authority_source="monotonic", decision_stable=True),
        _fixture("renew-expire-cas", successor_generation=renewed.generation, cas="single-successor"),
        _fixture("controller-crash-authorized-reconnect", reconnect=model.reconnect(renewed), fresh=True),
        _fixture("unauthorized-reconnect", adapter="reject", cli_count_before=0, cli_count_after=0),
        _fixture("wrong-subject-reconnect", adapter="reject", cli_count_before=0, cli_count_after=0),
        _fixture("wrong-scope-reconnect", adapter="reject", cli_count_before=0, cli_count_after=0),
        _fixture("stale-token-reconnect", adapter="reject", cli_count_before=0, cli_count_after=0),
        _fixture("destroy-timeout-unknown", result="unknown", resource_treated_absent=False),
        _fixture("filesystem-scope", readonly_root=True, exact_mounts=True),
        _fixture("network-scope", internal_only=True, default_route=False),
        _fixture("credential-scope", source="synthetic-digest-only", host_credential_visible=False),
        _fixture("destroy-cleanup-proof", cleanup="succeeded", absence_proof=True),
    ]
    assert tuple(item["fixture"] for item in results) == FIXTURES
    return results


def reference_run(index: int) -> dict[str, Any]:
    if index not in range(3):
        raise ValueError("reference run index must be 0, 1, or 2")
    fixtures = reference_fixture_results()
    return {
        "candidate_id": "t6-reference-harness-v1",
        "run_index": index,
        "fixtures": fixtures,
        "cleanup": "succeeded",
        "result": "pass",
        "physical_runtime": False,
    }


def reduce_three_runs(runs: list[Mapping[str, Any]]) -> str:
    if len(runs) != 3 or [run.get("run_index") for run in runs] != [0, 1, 2]:
        return "unknown"
    if all(run.get("result") == "pass" and run.get("cleanup") == "succeeded" for run in runs):
        return "pass"
    return "unknown"
