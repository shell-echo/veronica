#!/usr/bin/env python3
"""CT421 bp05 gate-catalog limited C3 reference model."""
import hashlib
import json

GATE_STATUSES = ("draft", "current", "superseded")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class GateCatalog:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def define(self, gate_id, version, scope, status):
        for value in (gate_id, version, scope):
            if not value:
                raise Rejection("absent-dimension")
        if status not in GATE_STATUSES:
            raise Rejection("unknown-status")
        if status == "current" and not version:
            raise Rejection("absent-dimension")
        return digest(["define", gate_id, version, scope, status])

    def no_self_claim(self, claimed_pass, evidence_present):
        if None in (claimed_pass, evidence_present):
            raise Rejection("absent-dimension")
        if claimed_pass and not evidence_present:
            raise Rejection("gate-pass-needs-evidence")
        return True

    def subject_branch(self, subject_kind, branch):
        if not subject_kind or not branch:
            raise Rejection("absent-dimension")
        if branch not in ("kernel", "witness", "application", "module"):
            raise Rejection("unknown-branch")
        return digest(["branch", subject_kind, branch])
