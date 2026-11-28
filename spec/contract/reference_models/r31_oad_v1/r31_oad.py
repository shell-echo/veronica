#!/usr/bin/env python3
"""CT431 r31 OAD shape-only C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class R31:
    """Shape-only fixtures, not derived from Blueprint: entry-only, no parent binding."""

    def __init__(self):
        pass

    def ownership(self, subject, fact_owner, original_source_owner):
        for value in (subject, fact_owner, original_source_owner):
            if not value:
                raise Rejection("absent-dimension")
        if fact_owner != original_source_owner:
            raise Rejection("fact-owner-drift")
        return digest(["ownership", subject, fact_owner])

    def enforce(self, obligation, enforcer, writes_own):
        if not obligation or not enforcer or writes_own is None:
            raise Rejection("absent-dimension")
        if writes_own:
            raise Rejection("enforcer-not-writer")
        return digest(["enforce", obligation, enforcer])

    def binding(self, binding_role, subject, source_ids):
        if not binding_role or not subject or not source_ids:
            raise Rejection("absent-dimension")
        return digest(["binding", binding_role, subject])
