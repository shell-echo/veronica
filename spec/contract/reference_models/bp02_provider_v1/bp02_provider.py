#!/usr/bin/env python3
"""CT386 bp02 module/provider/skill-lifecycle limited C3 reference model."""
import hashlib
import json

PRIVATE_IDS = ("process", "instance", "sdk", "session", "endpoint", "credential",
               "deployment", "availability")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ProviderBindingLifecycle:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def binding(self, identity, private_ids):
        if not identity or not isinstance(private_ids, dict):
            raise Rejection("absent-dimension")
        for name in PRIVATE_IDS:
            if name in private_ids:
                raise Rejection("private-id-not-binding")
        return digest(["binding", identity])

    def lifecycle(self, explicit_decision, current_inputs, process_exists=False,
                  config_present=False, reachable=False):
        if explicit_decision is None or current_inputs is None:
            raise Rejection("absent-dimension")
        if process_exists or config_present or reachable:
            raise Rejection("existence-is-not-success")
        if not explicit_decision:
            raise Rejection("no-explicit-lifecycle-decision")
        if not current_inputs:
            raise Rejection("inputs-not-current")
        if explicit_decision not in ("current", "revoked"):
            raise Rejection("unknown-lifecycle-state")
        return explicit_decision

    def fail_closed(self, process_exists, config_present, reachable):
        if None in (process_exists, config_present, reachable):
            raise Rejection("absent-dimension")
        if process_exists or config_present or reachable:
            raise Rejection("existence-is-not-success")
        return True
