#!/usr/bin/env python3
"""CT379 r30 Grant derive limited C3 reference model."""
import hashlib
import json

KINDS = ("grant",)


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class GrantDerive:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.heads = {}
        self.slots = {}
        self.identities = {}

    def derive(self, parent_current, self_current, kind, namespace, identity, revision, payload_digest,
               source_verified):
        if None in (parent_current, self_current, kind, namespace, identity, revision, payload_digest,
                    source_verified):
            raise Rejection("absent-dimension")
        if kind not in KINDS:
            raise Rejection("unknown-kind")
        if not parent_current or not source_verified:
            raise Rejection("parent-or-source-not-current")
        if not self_current:
            raise Rejection("self-not-current")
        if not identity or not revision or not namespace or not payload_digest:
            raise Rejection("self-ref-incomplete")
        ref = digest(["grant", kind, namespace, identity, revision, payload_digest])
        if identity in self.heads and self.heads[identity] != ref:
            raise Rejection("second-current-head")
        self.heads[identity] = ref
        return ref

    def claim(self, identity, slot, expected_absence):
        if not identity or not slot or expected_absence is None:
            raise Rejection("absent-dimension")
        if not expected_absence:
            raise Rejection("slot-not-absent")
        if slot in self.slots and self.slots[slot] != identity:
            raise Rejection("slot-occupied")
        if identity in self.identities and self.identities[identity] != slot:
            raise Rejection("identity-already-claimed")
        self.slots[slot] = identity
        self.identities[identity] = slot
        return True

    def successor(self, predecessor_identity, predecessor_revision, predecessor_digest,
                  expected_identity, expected_revision, expected_digest):
        if None in (predecessor_identity, predecessor_revision, predecessor_digest):
            raise Rejection("absent-dimension")
        if (predecessor_identity != expected_identity
                or predecessor_revision != expected_revision
                or predecessor_digest != expected_digest):
            raise Rejection("predecessor-mismatch")
        return True

    def no_second_head(self, competing, stale, fork):
        if None in (competing, stale, fork):
            raise Rejection("absent-dimension")
        if competing or stale or fork:
            raise Rejection("second-current-head")
        return True

    def bounds(self, new_bounds, prior_bounds, upstream_bounds):
        if None in (new_bounds, prior_bounds, upstream_bounds):
            raise Rejection("absent-dimension")
        if set(new_bounds) - set(prior_bounds) or set(new_bounds) - set(upstream_bounds):
            raise Rejection("bounds-widened")
        return True

    def no_side_effects(self, approval_use, credential_grant, resources, execution_state, accounting):
        if None in (approval_use, credential_grant, resources, execution_state, accounting):
            raise Rejection("absent-dimension")
        if approval_use or credential_grant or resources or execution_state or accounting:
            raise Rejection("derivation-has-side-effect")
        return True
