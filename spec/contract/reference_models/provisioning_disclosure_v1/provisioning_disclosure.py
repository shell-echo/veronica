#!/usr/bin/env python3
"""CT370 r33 disclosure limited C3 reference model (9 exact dimensions, A/B)."""
import hashlib
import json

DIMS = ("reader", "product_lineage", "target_ref", "action", "purpose",
        "representation", "destination", "environment", "request")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class DisclosureGate:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.policy = {}
        self.source = {}
        self.reads = []

    def _dim(self, dim):
        if dim not in DIMS:
            raise Rejection("unknown-dimension")

    def permit_policy(self, dim, value):
        self._dim(dim)
        if dim in self.policy and self.policy[dim] != value:
            raise Rejection("policy-conflict")
        self.policy[dim] = value

    def permit_source(self, dim, value):
        self._dim(dim)
        if dim in self.source and self.source[dim] != value:
            raise Rejection("source-conflict")
        self.source[dim] = value

    def check(self, request):
        if set(request) != set(DIMS):
            raise Rejection("incomplete-dimensions")
        for dim in DIMS:
            if dim not in self.policy or dim not in self.source:
                raise Rejection("unknown-dimension")
            if self.policy[dim] != request[dim] or self.source[dim] != request[dim]:
                raise Rejection("disclosure-mismatch")
        return digest([request[d] for d in DIMS])

    def a_read(self, oad_present, needs_new_handling):
        if needs_new_handling:
            raise Rejection("a-new-handling")
        if not oad_present:
            raise Rejection("unknown-oad")
        self.reads.append("A")
        return True

    def b_read(self, handling_present, own_cut):
        if not handling_present or not own_cut:
            raise Rejection("b-missing-control")
        self.reads.append("B")
        return True

    def drift(self, before, after):
        if before != after:
            raise Rejection("current-drift")
        return True
