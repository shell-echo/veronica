#!/usr/bin/env python3
"""CT401 bp01 work admission/context content/AgentRun.activate limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


AGENTRUN_PHASES = ("ready", "running", "waiting", "suspending", "suspended", "stopping", "closed")


class WorkActivation:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.history = {}

    def admit(self, key, admitted_current, grant_current, policy_current):
        if not key or None in (admitted_current, grant_current, policy_current):
            raise Rejection("absent-dimension")
        if key in self.history:
            return self.history[key]
        if not admitted_current or not grant_current or not policy_current:
            raise Rejection("not-current")
        result = digest(["admission", key])
        self.history[key] = result
        return result

    def activate(self, run, source_phase, target_phase, allowed):
        if not run or not source_phase or not target_phase or allowed is None:
            raise Rejection("absent-dimension")
        if source_phase not in AGENTRUN_PHASES or target_phase not in AGENTRUN_PHASES:
            raise Rejection("unknown-phase")
        if (source_phase, target_phase) not in allowed:
            raise Rejection("activation-not-allowed")
        return digest(["activate", run, source_phase, target_phase])

    def context_opaque(self, content_present, claims_final_control_authority):
        if None in (content_present, claims_final_control_authority):
            raise Rejection("absent-dimension")
        if content_present and claims_final_control_authority:
            raise Rejection("content-not-authority")
        return True
