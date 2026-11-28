#!/usr/bin/env python3
"""CT371 r33 before-prepare limited C3 reference model."""
import hashlib
import json

LINEAGE = "Lineage"
BP03 = "BP03 Authorization Authority"


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class BeforePrepare:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.actors = {}
        self.permits = {}
        self.trusts = []

    def admit_actor(self, actor, canonical, lineage_current, source):
        if source != LINEAGE:
            raise Rejection("not-lineage")
        if actor != canonical:
            raise Rejection("actor-substitution")
        self.actors[actor] = lineage_current

    def grant_write(self, actor, operation, permit_current, source):
        if source != BP03:
            raise Rejection("not-bp03-permit")
        if actor not in self.actors:
            raise Rejection("unknown-actor")
        self.permits[(actor, operation)] = permit_current

    def check_write(self, actor, operation, permit_current, authentication_only, target_binding_first):
        if authentication_only:
            raise Rejection("auth-does-not-grant-write")
        if actor not in self.actors:
            raise Rejection("unknown-actor")
        if (actor, operation) not in self.permits:
            raise Rejection("unknown-operation")
        if permit_current != self.permits[(actor, operation)]:
            raise Rejection("stale-permit")
        if target_binding_first:
            raise Rejection("target-binding-before-roots")
        return digest(["write", actor, operation, permit_current])

    def first_trust(self, authorization_present, target_binding_first):
        if not authorization_present:
            raise Rejection("unknown-authorization")
        if target_binding_first:
            raise Rejection("target-binding-before-roots")
        self.trusts.append("trust")
        return True

    def allocate_producer(self, new_installation_identity):
        if new_installation_identity:
            raise Rejection("producer-new-identity")
        return True

    def provenance(self, chain, target_used):
        if not chain:
            raise Rejection("unresolved-root")
        if target_used:
            raise Rejection("target-recursion")
        return True
