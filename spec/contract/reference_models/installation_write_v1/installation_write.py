#!/usr/bin/env python3
"""CT373 installation initial-write limited C3 reference model."""
import hashlib
import json

LINEAGE = "Lineage Authority"
BP03 = "BP03 Authorization Authority"
OWNERS = (LINEAGE, BP03)
KINDS = ("lineage", "bp03")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class InitialWrite:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.mandates = {}
        self.facts = {}
        self.results = {}

    def mandate(self, installation, authority, scopes):
        if not installation or not authority or not scopes:
            raise Rejection("absent-dimension")
        if installation in self.mandates:
            raise Rejection("mandate-conflict")
        self.mandates[installation] = (authority, tuple(scopes))

    def initial_identity(self, installation, issuer, canonical_actor, current):
        if issuer != LINEAGE:
            raise Rejection("identity-not-lineage")
        if installation not in self.mandates:
            raise Rejection("unknown-mandate")
        if not canonical_actor or not current:
            raise Rejection("absent-dimension")
        return digest(["identity", installation, canonical_actor, current])

    def initial_policy(self, installation, issuer, actions, scopes):
        if issuer != BP03:
            raise Rejection("policy-not-bp03")
        if installation not in self.mandates:
            raise Rejection("unknown-mandate")
        allowed = set(self.mandates[installation][1])
        if not set(actions).issubset(allowed) or not set(scopes).issubset(allowed):
            raise Rejection("policy-widening")
        if not scopes:
            raise Rejection("absent-dimension")
        return digest(["policy", installation, sorted(actions), sorted(scopes)])

    def local_commit(self, owner, installation, kind, payload):
        if owner not in OWNERS:
            raise Rejection("unknown-owner")
        if installation not in self.mandates:
            raise Rejection("unknown-mandate")
        if kind not in KINDS:
            raise Rejection("unknown-kind")
        if owner == BP03 and kind != "bp03":
            raise Rejection("bp03-marks-other-owner-done")
        if kind == "lineage" and owner != LINEAGE:
            raise Rejection("cross-owner")
        if kind == "bp03" and owner != BP03:
            raise Rejection("cross-owner")
        key = (owner, installation, kind)
        if key in self.facts and self.facts[key] != payload:
            raise Rejection("commit-conflict")
        self.facts[key] = payload
        return True

    def ordinary_use(self, installation, staged_only):
        if staged_only:
            raise Rejection("staged-not-ordinary")
        return True

    def revalidate(self, owner, delegation_current, material_current, claim_continuous):
        if None in (delegation_current, material_current, claim_continuous):
            raise Rejection("absent-dimension")
        if not delegation_current:
            raise Rejection("stale-delegation")
        if not material_current:
            raise Rejection("stale-material")
        if not claim_continuous:
            raise Rejection("claim-discontinuity")
        return True
