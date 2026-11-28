#!/usr/bin/env python3
"""CT374 installation before-seed limited C3 reference model."""
import hashlib
import json

DIMS = ("installation", "authority_state_allocation", "environment", "lineage_owner_boundary",
        "bp03_owner_boundary", "blueprint_meaning", "commissioning_identity", "verifier",
        "service_actor", "source_ownership", "material_ownership", "initial_policy", "actions",
        "bootstrap_recipient", "representation", "validity", "revocation_inputs", "one_use_claim",
        "idempotency_binding", "seed_payload_binding")
OWNERS = ("Lineage Authority", "BP03 Authorization Authority")
NO_DELEGATION = ("repo-ownership", "installation-access", "env", "path", "key-possession",
                 "provider-admin", "self-signed")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class InstallationMandate:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.authority = None
        self.claims = {}
        self.conflicts = 0

    def designate(self, authority, source, independent_of_target):
        if not authority:
            raise Rejection("absent-dimension")
        if source in NO_DELEGATION:
            raise Rejection("delegation-not-provided")
        if not independent_of_target:
            raise Rejection("designation-not-independent")
        self.authority = authority
        return True

    def one_installation(self, count):
        if count != 1:
            raise Rejection("not-one-installation")
        return True

    def check(self, owner, dimensions):
        if owner not in OWNERS:
            raise Rejection("unknown-owner")
        for dim in DIMS:
            if not dimensions.get(dim):
                raise Rejection("missing-dimension")
        return digest(["mandate", owner, [dimensions[d] for d in DIMS]])

    def claim(self, owner, claim_id, payload):
        if owner not in OWNERS:
            raise Rejection("unknown-owner")
        if not claim_id or not payload:
            raise Rejection("absent-dimension")
        key = (owner, claim_id)
        if key in self.claims:
            if self.claims[key] != payload:
                self.conflicts += 1
                raise Rejection("claim-conflict")
            return True
        self.claims[key] = payload
        return True

    def seed(self, owner, claim_id, payload, truly_uninitialized):
        if owner not in OWNERS:
            raise Rejection("unknown-owner")
        if (owner, claim_id) not in self.claims:
            raise Rejection("unknown-claim")
        if self.claims[(owner, claim_id)] != payload:
            raise Rejection("claim-payload-mismatch")
        if not truly_uninitialized:
            raise Rejection("not-truly-uninitialized")
        return True
