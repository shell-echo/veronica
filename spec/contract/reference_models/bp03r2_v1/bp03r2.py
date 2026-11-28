#!/usr/bin/env python3
"""CT429 bp03r2 shape-only C3 reference model."""
import hashlib
import json

CLASSIFICATIONS = ("public", "internal", "confidential", "restricted")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Bp03R2:
    """Shape-only fixtures, not derived from Blueprint: entry-only, no parent binding."""

    def __init__(self):
        pass

    def classify(self, subject, classification, handling):
        if not subject or classification not in CLASSIFICATIONS or handling is None:
            raise Rejection("absent-dimension")
        if not handling:
            raise Rejection("handling-required")
        return digest(["classify", subject, classification])

    def lifecycle(self, purpose, retention, deletion):
        for value in (purpose, retention, deletion):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["lifecycle", purpose, retention, deletion])

    def export(self, export_scope, redaction, governed):
        if not export_scope or None in (redaction, governed):
            raise Rejection("absent-dimension")
        if not redaction or not governed:
            raise Rejection("export-needs-redaction-and-governance")
        return digest(["export", export_scope])
