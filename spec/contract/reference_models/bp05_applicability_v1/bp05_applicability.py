#!/usr/bin/env python3
"""CT420 bp05 applicability limited C3 reference model."""
import hashlib
import json

CLASSES = ("required", "not_applicable", "unknown")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Applicability:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def applies(self, requirement, subject, klass, justification):
        if not requirement or not subject or klass not in CLASSES or justification is None:
            raise Rejection("absent-dimension")
        if klass == "not_applicable" and not justification:
            raise Rejection("not-applicable-needs-justification")
        if klass == "unknown":
            raise Rejection("unknown-not-applicable")
        return digest(["applies", requirement, subject, klass, justification])

    def no_inheritance(self, child_class, parent_class):
        if child_class not in CLASSES or parent_class not in CLASSES:
            raise Rejection("absent-dimension")
        if child_class == "required" and parent_class == "not_applicable":
            raise Rejection("cannot-narrow-inherit")
        return True
