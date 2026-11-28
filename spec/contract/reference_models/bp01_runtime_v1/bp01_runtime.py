#!/usr/bin/env python3
"""CT406 bp01 execution/termination/serialization limited C3 reference model."""
import hashlib
import json

AGENTRUN_PHASES = ("ready", "running", "waiting", "suspending", "suspended", "stopping", "closed")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class RuntimeState:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def request(self, operation, source_phase, target_phase):
        if operation not in ("request-stop", "request-suspend"):
            raise Rejection("absent-dimension")
        if source_phase not in AGENTRUN_PHASES or target_phase not in AGENTRUN_PHASES:
            raise Rejection("absent-dimension")
        if source_phase == "closed":
            raise Rejection("closed-absorbing")
        if operation == "request-stop":
            if source_phase not in ("ready", "running", "waiting", "suspending", "suspended"):
                raise Rejection("request-edge-not-allowed")
            if target_phase != "stopping":
                raise Rejection("request-edge-not-allowed")
        if operation == "request-suspend":
            if source_phase not in ("ready", "running", "waiting"):
                raise Rejection("request-edge-not-allowed")
            if target_phase != "suspending":
                raise Rejection("request-edge-not-allowed")
        return digest(["request", operation, source_phase, target_phase])

    def terminal(self, closed, outcome):
        if closed is None:
            raise Rejection("absent-dimension")
        if not closed and outcome is not None:
            raise Rejection("non-closed-has-no-outcome")
        if closed and outcome not in ("succeeded", "failed", "cancelled"):
            raise Rejection("closed-requires-outcome")
        return True

    def crash_recovery(self, recovered_state, current):
        if not recovered_state or current is None:
            raise Rejection("absent-dimension")
        if not current:
            raise Rejection("recovery-not-current")
        return digest(["recovery", recovered_state])

    def execution_context(self, run, work_order, revision, phase):
        for value in (run, work_order, revision, phase):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["context", run, work_order, revision, phase])

    def serialized(self, subject, revision, digest_value):
        for value in (subject, revision, digest_value):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["serialized", subject, revision, digest_value])

    def immutable_criteria(self, criteria, changed):
        if not criteria or changed is None:
            raise Rejection("absent-dimension")
        if changed:
            raise Rejection("criteria-immutable")
        return digest(["criteria", criteria])
