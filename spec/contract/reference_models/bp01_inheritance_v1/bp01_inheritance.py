#!/usr/bin/env python3
"""CT399 bp01 protected merge/active assignment inheritance limited C3 reference model."""
import hashlib
import json

INHERITED = ("work_order", "agent_run", "ownership_generation", "execution_revision", "actor")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class AssignmentInheritance:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def inherit(self, pending, active):
        if not isinstance(pending, dict) or not isinstance(active, dict):
            raise Rejection("absent-dimension")
        for name in INHERITED:
            if pending.get(name) is None or active.get(name) is None:
                raise Rejection("field-missing")
            if pending[name] != active[name]:
                raise Rejection("inheritance-mismatch")
        return digest(["inherit", [active[n] for n in INHERITED]])

    def consume_current(self, grant_current, policy_current, approval_current, credential_current,
                        purpose_current, sharing_current):
        values = (grant_current, policy_current, approval_current, credential_current,
                  purpose_current, sharing_current)
        if None in values:
            raise Rejection("absent-dimension")
        if not all(values):
            raise Rejection("not-current")
        return True
