#!/usr/bin/env python3
"""CT383 bp02 offering/selection/completion limited C3 reference model."""
import hashlib
import json

BINDINGS = ("binding", "cppr", "configuration", "scope", "input_repr", "output_repr",
            "model_role", "capacity", "completion", "usage", "model_revision", "operation",
            "side_effects", "reconciliation")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class OfferingSelection:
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
        return digest(["offering", [bindings[n] for n in BINDINGS]])

    def select(self, candidates, eligibility, preferences, tie_break):
        if None in (candidates, eligibility, preferences, tie_break):
            raise Rejection("absent-dimension")
        if not candidates:
            return "no-match"
        eligible = [c for c in candidates if c in eligibility]
        if not eligible:
            return "no-match"
        for candidate in eligible:
            if candidate not in preferences:
                return "unresolved"
        ranked = sorted(eligible, key=lambda c: preferences[c], reverse=True)
        if len(ranked) > 1 and preferences.get(ranked[0]) == preferences.get(ranked[1]) and not tie_break:
            return "unresolved"
        return "selected"

    def not_authorization(self, claims_execution_authorization, claims_fixed_modality):
        if None in (claims_execution_authorization, claims_fixed_modality):
            raise Rejection("absent-dimension")
        if claims_execution_authorization or claims_fixed_modality:
            raise Rejection("offering-not-authorization")
        return True

    def outcome_is_exact(self, outcome):
        if outcome not in ("selected", "no-match", "unresolved"):
            raise Rejection("unknown-outcome")
        return outcome
