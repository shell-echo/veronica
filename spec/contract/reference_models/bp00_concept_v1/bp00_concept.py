#!/usr/bin/env python3
"""CT396 bp00 concept-audit limited C3 reference model."""
import hashlib
import json

DISPOSITIONS = ("retain", "merge", "demote", "rename", "remove")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ConceptAudit:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.dispositions = {}

    def dispose(self, name, disposition, canonical_name=None):
        if not name or disposition not in DISPOSITIONS:
            raise Rejection("absent-or-unknown-disposition")
        if disposition == "rename" and not canonical_name:
            raise Rejection("rename-requires-canonical-name")
        if name in self.dispositions and self.dispositions[name] != disposition:
            raise Rejection("disposition-conflict")
        self.dispositions[name] = disposition
        return digest(["audit", name, disposition])

    def inherits(self, name, inherited):
        if not name or inherited is None:
            raise Rejection("absent-dimension")
        if not inherited:
            raise Rejection("disposition-not-inherited")
        return True

    def remove_prohibits_normative_use(self, disposition, used_normatively):
        if disposition is None or used_normatively is None:
            raise Rejection("absent-dimension")
        if disposition == "remove" and used_normatively:
            raise Rejection("removed-term-normative-use")
        return True

    def downstream_fields_separate(self, audited_here):
        if audited_here is None:
            raise Rejection("absent-dimension")
        if audited_here:
            raise Rejection("fields-audited-downstream")
        return True
