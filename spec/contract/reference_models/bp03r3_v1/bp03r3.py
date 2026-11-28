#!/usr/bin/env python3
"""CT430 bp03r3 shape-only C3 reference model."""
import hashlib
import json

SECURITY_SEMANTICS = ("confidentiality", "integrity", "availability", "accountability")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Bp03R3:
    """Shape-only fixtures, not derived from Blueprint: entry-only, no parent binding."""

    def __init__(self):
        pass

    def semantics(self, semantic, subject, claimed_certification):
        if semantic not in SECURITY_SEMANTICS or not subject or claimed_certification is None:
            raise Rejection("absent-dimension")
        if claimed_certification:
            raise Rejection("semantics-not-certification")
        return digest(["semantics", semantic, subject])

    def classification(self, subject, classification, handling):
        if not subject or not classification or not handling:
            raise Rejection("absent-dimension")
        return digest(["classification", subject, classification, handling])

    def boundary(self, subject, contract_schema_claimed):
        if not subject or contract_schema_claimed is None:
            raise Rejection("absent-dimension")
        if contract_schema_claimed:
            raise Rejection("not-contract-schema")
        return digest(["boundary", subject])
