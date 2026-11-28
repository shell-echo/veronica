#!/usr/bin/env python3
"""CT405 bp01 suspend/close/completion/CAS limited C3 reference model."""
import hashlib
import json

PHASES = ("ready", "running", "waiting", "suspending", "suspended", "stopping", "closed")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class SuspendClose:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.consumed = {}

    def confirm_suspend(self, evidence_current, expected_phase):
        if evidence_current is None or not expected_phase:
            raise Rejection("absent-dimension")
        if not evidence_current:
            raise Rejection("not-current")
        if expected_phase not in PHASES:
            raise Rejection("unknown-phase")
        return digest(["confirm-suspend", expected_phase])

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
        if (satisfied or failed) and not conclusive:
            raise Rejection("inconclusive-completion")
        return digest(["completion", satisfied, failed])

    def cas_consume(self, key, expected_current, observed_current):
        if not key or expected_current is None or observed_current is None:
            raise Rejection("absent-dimension")
        if key in self.consumed:
            raise Rejection("already-consumed")
        if expected_current != observed_current:
            raise Rejection("cas-mismatch")
        self.consumed[key] = True
        return digest(["cas", key, expected_current])

    def outcome_precedence(self, succeeded, failed, cancelled):
        if None in (succeeded, failed, cancelled):
            raise Rejection("absent-dimension")
        if sum(1 for v in (succeeded, failed, cancelled) if v) > 1:
            raise Rejection("ambiguous-outcome")
        return True
