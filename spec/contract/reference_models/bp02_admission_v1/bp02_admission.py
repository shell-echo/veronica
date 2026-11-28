#!/usr/bin/env python3
"""CT384 bp02 test/qualification/admission limited C3 reference model."""
import hashlib
import json

BINDINGS = ("package", "configuration", "binding", "cppr", "subject_source", "subject_digest",
            "license", "supply_chain", "security", "isolation", "credential", "data", "network",
            "file", "process", "resource", "purpose", "fixture")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class QualificationAdmission:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def bind(self, bindings, expected=None):
        if not isinstance(bindings, dict) or expected is not None and not isinstance(expected, dict):
            raise Rejection("absent-dimension")
        for name in BINDINGS:
            if not bindings.get(name):
                raise Rejection("binding-missing")
        if expected is not None:
            for name in BINDINGS:
                if expected.get(name) != bindings.get(name):
                    raise Rejection("binding-mismatch")
        return digest(["qualification", [bindings[n] for n in BINDINGS]])

    def admit(self, outcome, evidence_complete, evidence_current):
        if None in (outcome, evidence_complete, evidence_current):
            raise Rejection("absent-dimension")
        if outcome not in ("admitted", "denied", "unresolved"):
            raise Rejection("unknown-outcome")
        if not evidence_complete or not evidence_current:
            return "unresolved"
        if outcome == "admitted" and not (evidence_complete and evidence_current):
            return "unresolved"
        return outcome

    def unresolved_not_permit(self, unresolved, claims_admitted):
        if None in (unresolved, claims_admitted):
            raise Rejection("absent-dimension")
        if unresolved and claims_admitted:
            raise Rejection("unresolved-not-permit")
        return True

    def synthetic_scope(self, production_use, purpose_is_synthetic):
        if None in (production_use, purpose_is_synthetic):
            raise Rejection("absent-dimension")
        if production_use:
            raise Rejection("synthetic-cannot-authorize-production")
        if not purpose_is_synthetic:
            raise Rejection("synthetic-purpose-required")
        return True
