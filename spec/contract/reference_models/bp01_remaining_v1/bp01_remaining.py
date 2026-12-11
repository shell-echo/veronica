#!/usr/bin/env python3
"""CT432 bp01 remaining shape-only C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Bp01Remaining:
    """Shape-only fixtures, not derived from Blueprint: entry-only, no parent binding."""

    def __init__(self):
        pass

    def authority(self, subject, authority_owner, source_selection):
        for value in (subject, authority_owner, source_selection):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["authority", subject, authority_owner])

    def admission(self, admitted, current, consumed):
        if None in (admitted, current, consumed):
            raise Rejection("absent-dimension")
        if not admitted or not current:
            raise Rejection("admission-not-current")
        if consumed:
            raise Rejection("already-consumed")
        return digest(["admission", admitted])

    def effect(self, effect, authority_writes_own):
        if not effect or authority_writes_own is None:
            raise Rejection("absent-dimension")
        if not authority_writes_own:
            raise Rejection("not-own-authority")
        return digest(["effect", effect])
