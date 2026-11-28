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

    def admit_actor(self, actor, canonical, source):
        if not actor or not canonical:
            raise Rejection("absent-dimension")
        if source != LINEAGE:
            raise Rejection("not-lineage")
        if actor != canonical:
            raise Rejection("actor-substitution")
        self.actors[actor] = canonical

    def grant_write(self, actor, operation, permit_current, source):
        if not actor or not operation or not permit_current:
            raise Rejection("absent-dimension")
        if source != BP03:
            raise Rejection("not-bp03-permit")
        if actor not in self.actors:
            raise Rejection("unknown-actor")
        key = (actor, operation)
        if key in self.permits and self.permits[key] != permit_current:
            raise Rejection("permit-conflict")
        self.permits[key] = permit_current

    def check_write(self, actor, operation, permit_current, authentication_only, target_binding_first):
        if not actor or not operation or not permit_current:
            raise Rejection("absent-dimension")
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

    def first_trust(self, actor, authorization_present, authorization_source, target_binding_first):
        if not actor:
            raise Rejection("absent-dimension")
        if actor not in self.actors:
            raise Rejection("unknown-actor")
        if authorization_source != BP03:
            raise Rejection("not-bp03-authorization")
        if not authorization_present:
            raise Rejection("unknown-authorization")
        if target_binding_first:
            raise Rejection("target-binding-before-roots")
        self.trusts.append(actor)
        return True

    def allocate_producer(self, new_installation_identity):
        if new_installation_identity:
            raise Rejection("producer-new-identity")
        return True

    def provenance(self, chain, target_oad_used, target_binding_used):
        if not chain:
            raise Rejection("unresolved-root")
        if target_oad_used or target_binding_used:
            raise Rejection("target-recursion")
        return True
