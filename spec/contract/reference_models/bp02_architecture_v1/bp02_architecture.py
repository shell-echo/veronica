#!/usr/bin/env python3
"""CT385 bp02 architecture-cases limited C3 reference model."""
import hashlib
import json

CLASSES = ("internal", "experimental", "remove", "defer", "target_public_candidate")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ArchitectureCase:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def classify(self, port_id, classification, explicit):
        if not port_id or classification is None or explicit is None:
            raise Rejection("absent-dimension")
        if not explicit:
            raise Rejection("classification-not-explicit")
        if classification not in CLASSES:
            raise Rejection("unknown-classification")
        return digest(["case", port_id, classification])

    def pair(self, port_revision, profile, namespace_valid, one_exact):
        if None in (port_revision, profile, namespace_valid, one_exact):
            raise Rejection("absent-dimension")
        if not namespace_valid or not one_exact:
            raise Rejection("noncanonical-pair")
        return digest(["pair", port_revision, profile])

    def discoverability(self, succeeded, resolvability_result):
        if succeeded is None:
            raise Rejection("absent-dimension")
        if succeeded and resolvability_result is None:
            raise Rejection("resolvability-inferred")
        return resolvability_result

    def dispatchability(self, inferred):
        if inferred is None:
            raise Rejection("absent-dimension")
        if inferred:
            raise Rejection("dispatchability-not-inferred")
        return True

    def bp03_guard(self, predicate_current):
        if predicate_current is None:
            raise Rejection("absent-dimension")
        if not predicate_current:
            raise Rejection("fail-closed")
        return True
