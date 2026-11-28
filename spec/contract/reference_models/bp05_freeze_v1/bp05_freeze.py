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

    def freeze_eligibility(self, gates_current_passed, evidence_complete, baseline_subject_present):
        for value in (gates_current_passed, evidence_complete, baseline_subject_present):
            if value is None:
                raise Rejection("absent-dimension")
        if not gates_current_passed:
            raise Rejection("gates-not-current-passed")
        if not evidence_complete:
            raise Rejection("evidence-incomplete")
        if not baseline_subject_present:
            raise Rejection("baseline-subject-missing")
        return digest(["freeze-eligibility", gates_current_passed, evidence_complete])

    def activation(self, frozen_decision_current, target_set, publication_ready):
        for value in (frozen_decision_current, target_set, publication_ready):
            if value is None:
                raise Rejection("absent-dimension")
        if not isinstance(target_set, (tuple, list)):
            raise Rejection("absent-dimension")
        if not frozen_decision_current:
            raise Rejection("frozen-decision-not-current")
        if not publication_ready:
            raise Rejection("publication-not-ready")
        if len(target_set) == 0:
            return {"bindings": (), "zero_targets": True}
        return {"bindings": tuple("binding:" + t for t in target_set), "zero_targets": False}

    def assessment_env(self, environment_revision, current, mutates_subject):
        if not environment_revision or current is None or mutates_subject is None:
            raise Rejection("absent-dimension")
        if not current:
            raise Rejection("environment-not-current")
        if mutates_subject:
            raise Rejection("env-mutates-subject")
        return digest(["assessment-env", environment_revision])
