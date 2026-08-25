"""Execute deterministic, in-process T1/T4 reference fixtures for F2B3."""

from __future__ import annotations

import argparse
import hashlib
import json
import stat
from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from reference_model import (
    ConsumerFault,
    DispatchDisposition,
    DispatchModel,
    ExternalIdempotencyContract,
    ModelError,
    NormalizedOutcome,
    PublicationInboxModel,
    SimulatedCrash,
)

import sys

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))
from runner import ResourceEnvelope, RunOutcome, RunRecord, make_fault_schedule


SEED = 20_260_825
FAMILY = "python-state-machine-reference"
CANDIDATE = "python-state-machine-reference-v1"
R24 = {
    "blueprint_revision": "veronica-blueprint-kernel-v1-revision-0024",
    "blueprint_digest": "sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607",
    "acceptance_record_id": "acc91327-c65a-45dd-a99b-c8e9f7ce74d0",
    "acceptance_record_digest": "sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332",
}
T1_FAILURE = "receipt-attempt-binding-unobservable"
T4_FAILURE = "dispatch-protected-observation-unobservable"


class ReferenceInvariantError(AssertionError):
    pass


def digest(label: str) -> str:
    return "sha256:" + hashlib.sha256(label.encode("ascii")).hexdigest()


def canonical_digest(value: object) -> str:
    data = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(data).hexdigest()


def assert_equal(actual, expected, label: str) -> None:
    if actual != expected:
        raise ReferenceInvariantError(f"{label}: expected {expected!r}, got {actual!r}")


def execute_phases(
    schedule: Tuple[str, ...], phases: Dict[str, Callable[[], Dict[str, object]]]
) -> Dict[str, object]:
    if len(schedule) != len(phases) or set(schedule) != set(phases):
        raise ReferenceInvariantError("fault schedule does not exactly cover reference phases")
    observations: Dict[str, object] = {}
    order: List[str] = []
    for name in schedule:
        result = phases[name]()
        if set(result).intersection(observations):
            raise ReferenceInvariantError("reference phases emitted duplicate observation keys")
        observations.update(result)
        order.append(name)
    observations["execution_order"] = order
    return observations


def source(model: PublicationInboxModel, prefix: str, payload: str, message: str) -> None:
    model.commit_source_and_outbox(
        f"source-{prefix}", 1, payload, f"outbox-{prefix}", message
    )


def run_t1(index: int, schedule: Tuple[str, ...]) -> Dict[str, object]:
    prefix = f"t1-{index}"
    payload = digest(prefix)

    def before_commit() -> Dict[str, object]:
        model = PublicationInboxModel()
        message = f"message-crash-{prefix}"
        source(model, f"crash-{prefix}", payload, message)
        try:
            model.process_message(message, payload, f"attempt-crash-{prefix}", ConsumerFault.CRASH_BEFORE_COMMIT)
            raise ReferenceInvariantError("crash-before-commit fixture did not crash")
        except SimulatedCrash:
            pass
        attempt_only = len(model.attempts) == 1 and model.commits == () and model.side_effect_count(message) == 0
        successful_attempt = f"attempt-retry-{prefix}"
        commit = model.process_message(message, payload, successful_attempt)
        binding_observable = getattr(commit, "attempt_id", None) == successful_attempt
        return {
            "source_outbox_atomic": model.outbox_entry(f"outbox-crash-{prefix}").payload_digest == payload,
            "crash_attempt_without_final": attempt_only,
            "retry_committed_once": model.side_effect_count(message) == 1,
            "final_receipt_attempt_binding_observable": binding_observable,
        }

    def after_commit_before_response() -> Dict[str, object]:
        model = PublicationInboxModel()
        message = f"message-response-{prefix}"
        source(model, f"response-{prefix}", payload, message)
        try:
            model.process_message(message, payload, f"attempt-response-{prefix}", ConsumerFault.CRASH_AFTER_COMMIT_BEFORE_RESPONSE)
            raise ReferenceInvariantError("response-loss fixture did not crash")
        except SimulatedCrash:
            pass
        committed = model.commits[0]
        resolved = model.process_message(message, payload, f"attempt-response-retry-{prefix}")
        return {
            "response_loss_converged": resolved == committed,
            "response_loss_effect_count": model.side_effect_count(message),
        }

    def duplicate_delivery() -> Dict[str, object]:
        model = PublicationInboxModel()
        message = f"message-duplicate-{prefix}"
        source(model, f"duplicate-{prefix}", payload, message)
        first = model.process_message(message, payload, f"attempt-duplicate-a-{prefix}")
        second = model.process_message(message, payload, f"attempt-duplicate-b-{prefix}")
        return {
            "duplicate_receipt_converged": first == second,
            "duplicate_effect_count": model.side_effect_count(message),
            "duplicate_attempt_appended": len(model.attempts) == 2,
        }

    def late_observation() -> Dict[str, object]:
        model = PublicationInboxModel()
        entry = model.commit_source_and_outbox(
            f"source-immutable-{prefix}", 1, payload,
            f"outbox-immutable-{prefix}", f"message-immutable-{prefix}",
        )
        try:
            entry.payload_digest = digest(prefix + "-mutated")
            raise ReferenceInvariantError("immutable reference fact unexpectedly mutated")
        except FrozenInstanceError:
            pass
        return {"facts_immutable": True}

    def export_unavailable() -> Dict[str, object]:
        model = PublicationInboxModel()
        message = f"message-payload-{prefix}"
        source(model, f"payload-{prefix}", payload, message)
        try:
            model.process_message(message, digest(prefix + "-wrong"), f"attempt-payload-{prefix}")
            raise ReferenceInvariantError("payload conflict unexpectedly succeeded")
        except ModelError:
            pass
        return {"payload_conflict_rejected": model.attempts == () and model.commits == ()}

    def stale_fencing_token() -> Dict[str, object]:
        model = PublicationInboxModel()
        message = f"message-generated-conflict-{prefix}"
        source(model, f"target-{prefix}", payload, message)
        model.commit_source_and_outbox(
            f"source-preconflict-{prefix}", 1, digest(prefix + "-collision"),
            f"consumer-outbox-{message}", f"unrelated-{prefix}",
        )
        try:
            model.process_message(message, payload, f"attempt-generated-{prefix}")
            raise ReferenceInvariantError("generated Outbox conflict unexpectedly succeeded")
        except ModelError:
            pass
        return {
            "generated_outbox_conflict_rolled_back": model.commits == () and model.side_effect_count(message) == 0
        }

    observations = execute_phases(schedule, {
        "before-authoritative-commit": before_commit,
        "after-authoritative-commit-before-response": after_commit_before_response,
        "duplicate-delivery": duplicate_delivery,
        "late-observation": late_observation,
        "export-unavailable": export_unavailable,
        "stale-fencing-token": stale_fencing_token,
    })
    expected = {
        "source_outbox_atomic": True,
        "crash_attempt_without_final": True,
        "retry_committed_once": True,
        "final_receipt_attempt_binding_observable": False,
        "response_loss_converged": True,
        "response_loss_effect_count": 1,
        "duplicate_receipt_converged": True,
        "duplicate_effect_count": 1,
        "duplicate_attempt_appended": False,
        "facts_immutable": True,
        "payload_conflict_rejected": True,
        "generated_outbox_conflict_rolled_back": True,
        "execution_order": list(schedule),
    }
    assert_equal(observations, expected, "T1 reference observations")
    return observations


def run_t4(index: int, schedule: Tuple[str, ...]) -> Dict[str, object]:
    prefix = f"t4-{index}"
    payload = digest(prefix)

    def issue(model: DispatchModel, suffix: str) -> str:
        operation = f"operation-{suffix}-{prefix}"
        model.issue(
            operation, payload, DispatchDisposition.POSSIBLY_DISPATCHED,
            NormalizedOutcome.UNKNOWN, f"evidence-{suffix}-{prefix}",
        )
        return operation

    def before_commit() -> Dict[str, object]:
        model = DispatchModel()
        operation = issue(model, "blind")
        return {"blind_retry_forbidden": not model.retry_allowed(operation)}

    def after_commit_before_response() -> Dict[str, object]:
        model = DispatchModel()
        operation = issue(model, "contract")
        exact = ExternalIdempotencyContract(f"contract-{prefix}", operation, payload)
        wrong = ExternalIdempotencyContract(f"contract-wrong-{prefix}", operation, digest(prefix + "-wrong"))
        return {
            "exact_contract_allowed": model.retry_allowed(operation, exact),
            "wrong_contract_rejected": not model.retry_allowed(operation, wrong),
        }

    def duplicate_delivery() -> Dict[str, object]:
        model = DispatchModel()
        operation = issue(model, "duplicate")
        try:
            model.issue(
                operation, payload, DispatchDisposition.POSSIBLY_DISPATCHED,
                NormalizedOutcome.UNKNOWN, f"evidence-duplicate-second-{prefix}",
            )
            raise ReferenceInvariantError("duplicate dispatch initial unexpectedly succeeded")
        except ModelError:
            pass
        invalid = DispatchModel()
        try:
            invalid.issue(
                f"operation-invalid-{prefix}", payload, DispatchDisposition.DISPATCHED,
                NormalizedOutcome.UNKNOWN, f"evidence-invalid-{prefix}",
            )
            invalid_pair_rejected = False
        except ModelError:
            invalid_pair_rejected = True
        return {
            "duplicate_initial_rejected": model.current(operation).revision == 1,
            "dispatched_unknown_rejected": invalid_pair_rejected,
        }

    def late_observation() -> Dict[str, object]:
        model = DispatchModel()
        operation = issue(model, "strict")
        try:
            model.reconcile(operation, True, DispatchDisposition.DISPATCHED, NormalizedOutcome.SUCCEEDED, f"evidence-strict-next-{prefix}")
            raise ReferenceInvariantError("boolean expected revision unexpectedly succeeded")
        except ModelError:
            pass
        return {
            "strict_expected_revision": model.current(operation).revision == 1,
            "protected_observation_modelled": hasattr(model, "protected_observations"),
        }

    def export_unavailable() -> Dict[str, object]:
        model = DispatchModel()
        operation = issue(model, "reconcile")
        successor = model.reconcile(
            operation, 1, DispatchDisposition.DISPATCHED,
            NormalizedOutcome.SUCCEEDED, f"evidence-reconcile-next-{prefix}",
        )
        return {
            "single_reconcile_successor": successor.revision == 2 and successor.predecessor_revision == 1,
            "current_revision": model.current(operation).revision,
        }

    def stale_fencing_token() -> Dict[str, object]:
        model = DispatchModel()
        operation = issue(model, "stale")
        model.reconcile(
            operation, 1, DispatchDisposition.DISPATCHED,
            NormalizedOutcome.SUCCEEDED, f"evidence-stale-next-{prefix}",
        )
        try:
            model.reconcile(
                operation, 1, DispatchDisposition.NOT_DISPATCHED,
                NormalizedOutcome.UNKNOWN, f"evidence-stale-loser-{prefix}",
            )
            raise ReferenceInvariantError("stale reconciliation unexpectedly succeeded")
        except ModelError:
            pass
        return {"stale_reconcile_rejected": model.current(operation).revision == 2}

    observations = execute_phases(schedule, {
        "before-authoritative-commit": before_commit,
        "after-authoritative-commit-before-response": after_commit_before_response,
        "duplicate-delivery": duplicate_delivery,
        "late-observation": late_observation,
        "export-unavailable": export_unavailable,
        "stale-fencing-token": stale_fencing_token,
    })
    expected = {
        "blind_retry_forbidden": True,
        "exact_contract_allowed": True,
        "wrong_contract_rejected": True,
        "duplicate_initial_rejected": True,
        "dispatched_unknown_rejected": False,
        "strict_expected_revision": True,
        "protected_observation_modelled": False,
        "single_reconcile_successor": True,
        "current_revision": 2,
        "stale_reconcile_rejected": True,
        "execution_order": list(schedule),
    }
    assert_equal(observations, expected, "T4 reference observations")
    return observations


def resources_json() -> Dict[str, object]:
    return {
        "logical_cpu": 1, "memory_gib": 1, "scratch_gib": 1, "child_processes": 0,
        "containers": 0, "vms": 0, "listener_endpoints": [], "run_minutes": 5,
        "credential_values_read": False, "public_network_access": False,
    }


def record_json(hypothesis: str, index: int, outcome: RunOutcome, failure: Optional[str], observation_digest: str) -> Dict[str, object]:
    schedule = make_fault_schedule(SEED, index, 6)
    record = {
        "hypothesis_id": hypothesis,
        "family_id": FAMILY,
        "candidate_id": CANDIDATE,
        "run_id": f"{hypothesis.lower()}-python-reference-{index:03d}",
        "run_index": index,
        "seed": SEED,
        "outcome": outcome.value,
        "failure_code": failure,
        "observations_digest": observation_digest,
        "fault_schedule": list(schedule),
        "resources": resources_json(),
    }
    resources = ResourceEnvelope(
        logical_cpu=1, memory_gib=1, scratch_gib=1, child_processes=0,
        containers=0, vms=0, listener_endpoints=(), run_minutes=5,
    )
    RunRecord(
        hypothesis, FAMILY, CANDIDATE, record["run_id"], index, SEED, outcome, failure,
        observation_digest, schedule, resources,
    ).validate()
    return record


def run_one(hypothesis: str, index: int) -> Dict[str, object]:
    schedule = make_fault_schedule(SEED, index, 6)
    try:
        fixtures = run_t1(index, schedule) if hypothesis == "T1" else run_t4(index, schedule)
        outcome = RunOutcome.FAIL
        failure = T1_FAILURE if hypothesis == "T1" else T4_FAILURE
    except ReferenceInvariantError:
        fixtures = {"completed": False, "failure_category": "reference-fixture-incomplete"}
        outcome, failure = RunOutcome.UNKNOWN, "reference-fixture-incomplete"
    except (ModelError, SimulatedCrash):
        fixtures = {"completed": False, "failure_category": "reference-execution-incomplete"}
        outcome, failure = RunOutcome.UNKNOWN, "reference-execution-incomplete"
    digest_value = canonical_digest(fixtures)
    return {
        "record": record_json(hypothesis, index, outcome, failure, digest_value),
        "fixtures": fixtures,
        "fixtures_digest": digest_value,
    }


def generate_observation() -> Dict[str, object]:
    return {
        "schema_version": "tf00-f2b3-reference-observation-v1",
        "inputs": R24,
        "candidate": {"family_id": FAMILY, "candidate_id": CANDIDATE},
        "runs": [run_one(hypothesis, index) for hypothesis in ("T1", "T4") for index in range(3)],
        "side_effects": {
            "child_processes": 0, "listeners": 0, "network_access": False,
            "temporary_paths": 0, "credential_values_read": False,
        },
    }


def checked_output(root: Path) -> Path:
    script = Path(__file__).absolute()
    if not root.is_absolute() or root != script.parents[3]:
        raise ReferenceInvariantError("root must exactly match the executing export root")
    path = root
    for part in ("feasibility", "tf00", "f2"):
        path /= part
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
            raise ReferenceInvariantError("output path components must be regular directories")
    output = path / "REFERENCE_OBSERVATION.json"
    if output.exists() or output.is_symlink():
        raise ReferenceInvariantError("reference output must not already exist")
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    output = checked_output(args.root)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(generate_observation(), stream, ensure_ascii=True, indent=2, sort_keys=True)
        stream.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
