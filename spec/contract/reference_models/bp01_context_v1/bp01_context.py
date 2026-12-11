#!/usr/bin/env python3
"""CT400 bp01 context content/WorkOrder.create limited C3 reference model."""
import hashlib
import json

PERMISSIONS = ("parse", "render", "execute", "model_consume", "control")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ContextWorkOrder:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def content_not_authority(self, permission_claimed_from, content_exists):
        if permission_claimed_from not in PERMISSIONS or content_exists is None:
            raise Rejection("absent-dimension")
        if content_exists:
            raise Rejection("content-existence-not-authority")
        return True

    def transition(self, source_phase, target_phase, allowed_from, allowed_to):
        if not source_phase or not target_phase or allowed_from is None or allowed_to is None:
            raise Rejection("absent-dimension")
        if source_phase == "closed":
            raise Rejection("closed-absorbing")
        if source_phase not in allowed_from or target_phase not in allowed_to:
            raise Rejection("transition-not-allowed")
        return digest(["transition", source_phase, target_phase])

    def admitted_decision(self, admitted_current, consumed):
        if None in (admitted_current, consumed):
            raise Rejection("absent-dimension")
        if not admitted_current:
            raise Rejection("admission-not-current")
        if consumed:
            raise Rejection("admission-already-consumed")
        return True

    def planned_identity(self, planned_identity, current_inputs_present):
        if not planned_identity or current_inputs_present is None:
            raise Rejection("absent-dimension")
        if not current_inputs_present:
            raise Rejection("planned-identity-not-current")
        return digest(["planned", planned_identity])
