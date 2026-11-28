#!/usr/bin/env python3
"""CT375 installation handoff/handoff-read limited C3 reference model."""
import hashlib
import json

OWNERS = ("Lineage Authority", "BP03 Authorization Authority")
NO_WRITE_CHECKS = ("write", "general-read")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Handoff:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.reads = []

    def consume(self, consumer, expected_consumer, lineage_current, bp03_current, closure, claim, publication, audits):
        if not consumer or not expected_consumer:
            raise Rejection("absent-dimension")
        if consumer != expected_consumer:
            raise Rejection("wrong-consumer")
        for value in (lineage_current, bp03_current, closure, claim, publication, audits):
            if value is None:
                raise Rejection("unknown-handoff")
            if not value:
                raise Rejection("handoff-not-converged")
        return digest(["consume", consumer, lineage_current, bp03_current, closure, claim, publication, audits])

    def revalidate(self, owner, delegation_current, material_current, claim_continuity, lineage_current, bp03_current):
        if owner not in OWNERS:
            raise Rejection("unknown-owner")
        for value in (delegation_current, material_current, claim_continuity, lineage_current, bp03_current):
            if value is None:
                raise Rejection("absent-dimension")
            if not value:
                raise Rejection("stale-current")
        return True

    def final_read(self, recipient, expected_recipient, representations, expected_representations, write_or_general):
        if not recipient or not expected_recipient:
            raise Rejection("absent-dimension")
        if recipient != expected_recipient:
            raise Rejection("wrong-recipient")
        if list(representations) != list(expected_representations):
            raise Rejection("representation-mismatch")
        if write_or_general in NO_WRITE_CHECKS:
            raise Rejection("final-read-not-privileged")
        return True
