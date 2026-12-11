#!/usr/bin/env python3
"""CT405 bp01 suspend/close/completion/CAS limited C3 reference model."""
import hashlib
import json

AGENTRUN_PHASES = ("ready", "running", "waiting", "suspending", "suspended", "stopping", "closed")
WORKORDER_PHASES = ("open", "closing", "closed")
PHASES = AGENTRUN_PHASES + WORKORDER_PHASES


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class SuspendClose:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.consumed = {}
        self.dispositions = {}

    def confirm_suspend(self, evidence_current, source_phase, target_phase):
        if evidence_current is None or not source_phase or not target_phase:
            raise Rejection("absent-dimension")
        if not evidence_current:
            raise Rejection("not-current")
        if (source_phase, target_phase) != ("suspending", "suspended"):
            raise Rejection("confirm-suspend-edge-not-allowed")
        return digest(["confirm-suspend", source_phase, target_phase])

    def transition(self, source_phase, target_phase, allowed):
        if source_phase not in PHASES or target_phase not in PHASES or allowed is None:
            raise Rejection("absent-dimension")
        if source_phase == "closed":
            raise Rejection("closed-absorbing")
        if (source_phase, target_phase) not in allowed:
            raise Rejection("transition-not-allowed")
        return digest(["transition", source_phase, target_phase])

    def completion(self, satisfied, failed, conclusive):
        if None in (satisfied, failed, conclusive):
            raise Rejection("absent-dimension")
        if satisfied and failed:
            raise Rejection("conflicting-completion")
        if not conclusive:
            raise Rejection("inconclusive-completion")
        return digest(["completion", satisfied, failed])

    def cas_consume(self, assignment, expected_current, observed_current):
        if not assignment or expected_current is None or observed_current is None:
            raise Rejection("absent-dimension")
        if assignment in self.consumed:
            return self.dispositions[assignment]
        if expected_current != observed_current:
            raise Rejection("cas-mismatch")
        result = digest(["cas", assignment, expected_current])
        self.consumed[assignment] = True
        self.dispositions[assignment] = result
        return result

    def outcome_precedence(self, succeeded, failed, cancelled):
        if None in (succeeded, failed, cancelled):
            raise Rejection("absent-dimension")
        if not (succeeded or failed or cancelled):
            raise Rejection("no-terminal-outcome")
        if failed:
            return "failed"
        if cancelled:
            return "cancelled"
        return "succeeded"
