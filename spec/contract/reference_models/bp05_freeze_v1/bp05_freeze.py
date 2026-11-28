#!/usr/bin/env python3
"""CT423 bp05 freeze-activation/assessment-env limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class FreezeActivation:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def freeze(self, gates_current, evidence_complete, freeze_candidate):
        for value in (gates_current, evidence_complete, freeze_candidate):
            if value is None:
                raise Rejection("absent-dimension")
        if not gates_current:
            raise Rejection("gates-not-current")
        if not evidence_complete:
            raise Rejection("evidence-incomplete")
        if not freeze_candidate:
            raise Rejection("freeze-not-candidate")
        return digest(["freeze", gates_current, evidence_complete])

    def activation(self, freeze_current, activation_authorized):
        if None in (freeze_current, activation_authorized):
            raise Rejection("absent-dimension")
        if not freeze_current:
            raise Rejection("freeze-not-current")
        if not activation_authorized:
            raise Rejection("activation-not-authorized")
        return digest(["activate", freeze_current])

    def assessment_env(self, isolated, evidence_collected, mutates_subject):
        if None in (isolated, evidence_collected, mutates_subject):
            raise Rejection("absent-dimension")
        if not isolated:
            raise Rejection("env-not-isolated")
        if not evidence_collected:
            raise Rejection("evidence-not-collected")
        if mutates_subject:
            raise Rejection("env-mutates-subject")
        return True
