#!/usr/bin/env python3
"""CT410 bp01 remaining carriers limited C3 reference model."""
import hashlib
import json


PHASES = ("ready", "running", "waiting", "suspending", "suspended", "stopping", "closed",
          "open", "closing", "cancelled")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Carrier:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def identity(self, subject, revision, owner):
        for value in (subject, revision, owner):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["identity", subject, revision, owner])

    def fields(self, subject, fields):
        if not subject or not isinstance(fields, dict) or not fields:
            raise Rejection("absent-dimension")
        for value in fields.values():
            if value is None or value == "":
                raise Rejection("field-missing")
        return digest(["fields", subject, sorted(fields.items())])

    def transition(self, operation, source_phase, target_phase, allowed):
        if not operation or not source_phase or not target_phase or allowed is None:
            raise Rejection("absent-dimension")
        if source_phase not in PHASES or target_phase not in PHASES:
            raise Rejection("unknown-phase")
        if source_phase == "closed":
            raise Rejection("closed-absorbing")
        if (source_phase, target_phase) not in allowed:
            raise Rejection("transition-not-allowed")
        return digest(["transition", operation, source_phase, target_phase])

    def no_implicit_inheritance(self, explicit_grant, reused_permissions):
        if None in (explicit_grant, reused_permissions):
            raise Rejection("absent-dimension")
        if reused_permissions and not explicit_grant:
            raise Rejection("implicit-inheritance")
        return True
