#!/usr/bin/env python3
"""CT391 bp00 kernel-boundaries/canonical-rules limited C3 reference model."""
import hashlib
import json
import unicodedata

FORBIDDEN_WRITERS = ("provider", "read_model", "gateway", "reconciler", "framework")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class CanonicalTuple:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.seen = set()

    def encode(self, space, namespace_owner, local_identity, revision=None):
        for value in (space, namespace_owner, local_identity):
            if not isinstance(value, str) or not value:
                raise Rejection("absent-dimension")
        if revision is not None and (not isinstance(revision, str) or not revision):
            raise Rejection("absent-dimension")
        values = [space, namespace_owner, local_identity] + ([revision] if revision else [])
        for value in values:
            if value != value.strip():
                raise Rejection("whitespace-not-canonical")
            if value != unicodedata.normalize("NFC", value):
                raise Rejection("non-canonical-unicode")
        key = tuple(values)
        if key in self.seen:
            raise Rejection("duplicate-tuple")
        self.seen.add(key)
        return digest(["tuple", list(key)])

    def alias_is_not_identity(self, alias_used):
        if alias_used is None:
            raise Rejection("absent-dimension")
        if alias_used:
            raise Rejection("alias-not-identity")
        return True

    def single_writer(self, authority_key, writers):
        if not authority_key or writers is None:
            raise Rejection("absent-dimension")
        if not writers or len(set(writers)) != 1 or len(writers) != 1:
            raise Rejection("multiple-writers")
        return True

    def forbidden_writer(self, writer):
        if not writer:
            raise Rejection("absent-dimension")
        if writer in FORBIDDEN_WRITERS:
            raise Rejection("forbidden-writer")
        return True

    def fail_closed(self, unknown_space, unknown_namespace):
        if None in (unknown_space, unknown_namespace):
            raise Rejection("absent-dimension")
        if unknown_space or unknown_namespace:
            raise Rejection("fail-closed")
        return True
