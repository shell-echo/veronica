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

    def ownership(self, subject, fact_owner, original_source_owner, issuer_writes_own_facts):
        for value in (subject, fact_owner, original_source_owner):
            if not value:
                raise Rejection("absent-dimension")
        if not isinstance(issuer_writes_own_facts, bool):
            raise Rejection("absent-dimension")
        # fact_owner may legitimately differ from original_source_owner (62/379 rows in the
        # disposition); the premise only requires the issuer to write its own facts.
        if not issuer_writes_own_facts:
            raise Rejection("issuer-not-own-writer")
        return digest(["ownership", subject, fact_owner, original_source_owner])

    def enforce(self, obligation, enforcer, writes_own):
        if not obligation or not enforcer or not isinstance(writes_own, bool):
            raise Rejection("absent-dimension")
        if writes_own:
            raise Rejection("enforcer-not-writer")
        return digest(["enforce", obligation, enforcer])

    def binding(self, binding_role, subject, source_ids):
        if not binding_role or not subject or not source_ids:
            raise Rejection("absent-dimension")
        return digest(["binding", binding_role, subject])
