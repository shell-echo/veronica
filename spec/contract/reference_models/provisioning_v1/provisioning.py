#!/usr/bin/env python3
"""CT368 r33 provisioning limited C3 reference model (four phases, predicate-level)."""
import hashlib
import json

BP03_WRITER = "BP03 Authorization Authority"
AUTHORIZED_RECOVERY = "independent-governance"


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(owner, key, payload):
    raw = json.dumps([owner, key, payload], sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ProvisioningLedger:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.grants = {}
        self.committed = {}
        self.revoked = set()
        self.effects = 0
        self.deliveries = []

    def grant(self, key, owner, current):
        if not key or not owner or not current:
            raise Rejection("incomplete-grant")
        if owner != BP03_WRITER:
            raise Rejection("not-bp03-writer")
        if key in self.grants:
            if self.grants[key] != (owner, current):
                raise Rejection("grant-conflict")
            return
        self.grants[key] = (owner, current)

    def local_commit(self, owner, key, payload, current, revalidated):
        if key not in self.grants:
            raise Rejection("unknown-grant")
        grant_owner, grant_current = self.grants[key]
        if owner != grant_owner:
            raise Rejection("cross-owner")
        if key in self.revoked:
            raise Rejection("revoked")
        if not revalidated:
            raise Rejection("not-revalidated")
        if current is None:
            raise Rejection("unknown-current")
        if current != grant_current:
            raise Rejection("stale-current")
        d = digest(owner, key, payload)
        if key in self.committed:
            cowner, cdigest = self.committed[key]
            if cowner == owner and cdigest == d:
                return d  # replay: same result, no second effect
            raise Rejection("conflicting-commit")
        self.committed[key] = (owner, d)
        self.effects += 1
        return d

    def retry(self, owner, key):
        if key in self.committed and self.committed[key][0] == owner:
            return self.committed[key][1]
        return "unknown"

    def deliver(self, consumer, expected_consumer, selected_inputs, claims_domain_authority, required_keys=()):
        if consumer != expected_consumer:
            raise Rejection("wrong-consumer")
        if claims_domain_authority:
            raise Rejection("delivery-confers-domain-authority")
        for key in required_keys:
            if key in self.revoked:
                raise Rejection("revoked-input")
        self.deliveries.append((consumer, tuple(selected_inputs)))
        return True

    def revoke(self, key):
        self.revoked.add(key)

    def recover(self, authorized_by):
        if authorized_by != AUTHORIZED_RECOVERY:
            raise Rejection("recovery-unauthorized")
        return {k: v[1] for k, v in self.committed.items()}
