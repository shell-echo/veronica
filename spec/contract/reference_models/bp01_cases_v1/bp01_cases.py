#!/usr/bin/env python3
"""CT404 bp01 required execution-state cases limited C3 reference model."""
import hashlib
import json

OUTCOMES = ("pass", "reject", "unresolved")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class CaseRequirement:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.results = {}

    def case(self, case_id, outcome, observed):
        if not case_id or not case_id.strip() or outcome not in OUTCOMES or observed is None:
            raise Rejection("absent-dimension")
        if case_id in self.results:
            raise Rejection("duplicate-case-id")
        if outcome != observed:
            raise Rejection("case-outcome-mismatch")
        self.results[case_id] = outcome
        return digest(["case", case_id, outcome])

    def no_authority(self, claims_authority, claims_maturity):
        if None in (claims_authority, claims_maturity):
            raise Rejection("absent-dimension")
        if claims_authority or claims_maturity:
            raise Rejection("case-not-authority")
        return True

    def unresolved_not_pass(self, unresolved, treated_as_pass):
        if None in (unresolved, treated_as_pass):
            raise Rejection("absent-dimension")
        if unresolved and treated_as_pass:
            raise Rejection("unresolved-not-pass")
        return True
