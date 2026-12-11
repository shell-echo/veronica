#!/usr/bin/env python3
"""CT408 bp01 state/transition records limited C3 reference model."""
import hashlib
import json

RUN_PHASES = ("ready", "running", "waiting", "suspending", "suspended", "stopping", "closed")
WO_PHASES = ("open", "closing", "closed")
OUTCOMES = ("succeeded", "failed", "cancelled")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class StateRecord:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def record(self, operation, source_phase, target_phase, allowed):
        if not operation or allowed is None:
            raise Rejection("absent-dimension")
        if source_phase not in RUN_PHASES + WO_PHASES or target_phase not in RUN_PHASES + WO_PHASES:
            raise Rejection("absent-dimension")
        if source_phase == "closed":
            raise Rejection("closed-absorbing")
        if (source_phase, target_phase) not in allowed:
            raise Rejection("record-edge-not-allowed")
        return digest(["record", operation, source_phase, target_phase])

    def final_outcome(self, closed, outcome):
        if closed is None:
            raise Rejection("absent-dimension")
        if not closed and outcome is not None:
            raise Rejection("non-closed-has-no-outcome")
        if closed and outcome not in OUTCOMES:
            raise Rejection("closed-requires-outcome")
        return True

    def generations(self, previous, current):
        if previous is None or current is None:
            raise Rejection("absent-dimension")
        if current != previous + 1:
            raise Rejection("generation-mismatch")
        return digest(["generation", current])

    def assembly(self, sources, representation):
        if not sources or not representation:
            raise Rejection("absent-dimension")
        return digest(["assembly", sources, representation])

    def activation(self, pending, allocation, lease):
        for value in (pending, allocation, lease):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["activation", pending, allocation, lease])

    def restriction_race(self, winner, new_admission, in_flight):
        if winner not in ("restriction", "admission"):
            raise Rejection("absent-dimension")
        if new_admission is None or in_flight is None:
            raise Rejection("absent-dimension")
        if winner == "restriction" and new_admission:
            raise Rejection("restriction-wins-no-new-admission")
        if winner == "admission" and not in_flight:
            raise Rejection("admission-wins-in-flight")
        return True
