#!/usr/bin/env python3
"""CT427 bp03 core shape-only C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Bp03Core:
    """Shape-only fixtures, not derived from Blueprint: entry-only, no parent binding."""

    def __init__(self):
        pass

    def scope(self, requirement, subject, owner):
        for value in (requirement, subject, owner):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["scope", requirement, subject, owner])

    def decision(self, decision_state, issuer_current, reduction_only):
        if decision_state not in ("allowed", "denied", "unresolved"):
            raise Rejection("absent-dimension")
        if None in (issuer_current, reduction_only):
            raise Rejection("absent-dimension")
        if not issuer_current:
            raise Rejection("issuer-not-current")
        if not reduction_only:
            raise Rejection("not-reduction-only")
        return digest(["decision", decision_state])

    def retained_owner(self, owner, writes):
        if not owner or writes is None:
            raise Rejection("absent-dimension")
        if writes:
            raise Rejection("retained-owner-writes")
        return digest(["retained", owner])
