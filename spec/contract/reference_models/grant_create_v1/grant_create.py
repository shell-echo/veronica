#!/usr/bin/env python3
"""CT381 r30 Grant create-spawn limited C3 reference model."""
import hashlib
import json

BP03 = "BP03 Authorization Authority"
GRANT_TYPES = ("WorkOrderCapabilityGrant", "AgentRunCapabilityGrant")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class GrantCreate:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.slots = {}
        self.heads = {}

    def issue(self, issuer, grant_type, identity, slot, payload_digest, commercial_snapshot,
              actor, target, source_cuts, purpose, boundary):
        if issuer != BP03:
            raise Rejection("only-bp03-issues")
        if grant_type not in GRANT_TYPES:
            raise Rejection("unknown-grant-type")
        for value in (identity, slot, payload_digest, commercial_snapshot, actor, target,
                      source_cuts, purpose, boundary):
            if not value:
                raise Rejection("absent-dimension")
        if slot in self.slots and self.slots[slot] != identity:
            raise Rejection("slot-occupied")
        ref = digest(["grant", grant_type, identity, slot, payload_digest, commercial_snapshot,
                      actor, target, source_cuts, purpose, boundary])
        if identity in self.heads and self.heads[identity] != ref:
            raise Rejection("second-current-head")
        self.slots[slot] = identity
        self.heads[identity] = ref
        return ref

    def no_other_mint(self, bp01, codec, read_model, provider, service, caller):
        if None in (bp01, codec, read_model, provider, service, caller):
            raise Rejection("absent-dimension")
        if bp01 or codec or read_model or provider or service or caller:
            raise Rejection("non-bp03-mint")
        return True

    def alias_is_not_ref(self, alias_used):
        if alias_used is None:
            raise Rejection("absent-dimension")
        if alias_used:
            raise Rejection("alias-not-ref")
        return True

    def distinct_authority_domains(self, grant_key, execution_key):
        if not grant_key or not execution_key:
            raise Rejection("absent-dimension")
        if grant_key == execution_key:
            raise Rejection("domains-not-distinct")
        return True

    def projection_does_not_expand(self, expands, restores, merges, substitutes):
        if None in (expands, restores, merges, substitutes):
            raise Rejection("absent-dimension")
        if expands or restores or merges or substitutes:
            raise Rejection("projection-expands-rights")
        return True
