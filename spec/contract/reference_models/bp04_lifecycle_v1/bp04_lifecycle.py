#!/usr/bin/env python3
"""CT415 bp04 planning/lifecycle limited C3 reference model."""
import hashlib
import json

LIFECYCLE_KINDS = ("worker", "runtime", "sandbox", "provider_session", "external_resource")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Lifecycle:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def issue(self, kind, version, source_proof, caller_selected_config):
        if kind not in LIFECYCLE_KINDS or not version or source_proof is None or caller_selected_config is None:
            raise Rejection("absent-dimension")
        if caller_selected_config:
            raise Rejection("caller-config-not-authority")
        if not source_proof:
            raise Rejection("source-proof-missing")
        return digest(["issue", kind, version])

    def phase(self, source_phase, target_phase, allowed):
        if not source_phase or not target_phase or allowed is None:
            raise Rejection("absent-dimension")
        if (source_phase, target_phase) not in allowed:
            raise Rejection("phase-not-allowed")
        return digest(["phase", source_phase, target_phase])

    def bounded_use(self, budget, consumed):
        if budget is None or consumed is None:
            raise Rejection("absent-dimension")
        if budget < 0 or consumed < 0:
            raise Rejection("negative-budget")
        if consumed > budget:
            raise Rejection("budget-exceeded")
        return digest(["use", consumed])

    def protected_effect(self, fence_current, effect_authorized):
        if None in (fence_current, effect_authorized):
            raise Rejection("absent-dimension")
        if not fence_current:
            raise Rejection("fence-not-current")
        if not effect_authorized:
            raise Rejection("effect-not-authorized")
        return True
