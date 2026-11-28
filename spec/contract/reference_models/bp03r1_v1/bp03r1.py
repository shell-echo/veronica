#!/usr/bin/env python3
"""CT428 bp03r1 shape-only C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Bp03R1:
    """Shape-only fixtures, not derived from Blueprint: entry-only, no parent binding."""

    def __init__(self):
        pass

    def scope(self, requirement, owner):
        if not requirement or not owner:
            raise Rejection("absent-dimension")
        return digest(["scope", requirement, owner])

    def ledger(self, decision, ledger_current, consumption):
        if decision not in ("allowed", "denied", "unresolved"):
            raise Rejection("absent-dimension")
        if None in (ledger_current, consumption):
            raise Rejection("absent-dimension")
        if not ledger_current:
            raise Rejection("ledger-not-current")
        if not consumption:
            raise Rejection("not-single-use")
        return digest(["ledger", decision, ledger_current])

    def technical_boundary(self, subject, claims_schema):
        if not subject or claims_schema is None:
            raise Rejection("absent-dimension")
        if claims_schema:
            raise Rejection("technical-not-schema-authority")
        return digest(["technical", subject])
