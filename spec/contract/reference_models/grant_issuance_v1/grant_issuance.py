#!/usr/bin/env python3
"""CT378 r30 Grant authorization/boundary/reconcile/admission limited C3 reference model."""
import hashlib
import json

BP03 = "BP03 Authorization Authority"


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class GrantIssuance:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.decisions = {}
        self.grants = {}

    def authorize(self, issuer, operation, inputs_current, decision):
        if issuer != BP03:
            raise Rejection("only-bp03-issues-oad")
        if decision not in ("authorized", "denied", "unresolved"):
            raise Rejection("invalid-decision")
        if decision == "authorized" and not inputs_current:
            raise Rejection("inputs-not-current")
        if decision == "unresolved":
            raise Rejection("unresolved-not-permit")
        outcome = "authorized" if decision == "authorized" else "denied"
        return {"decision": outcome, "token": digest(["oad", issuer, operation, decision])}

    def oad_is_not_effect(self, claims_dispatch_or_complete):
        if claims_dispatch_or_complete:
            raise Rejection("oad-is-not-target-fact")
        return True

    def boundary(self, grant_key_allocates_approval_or_use):
        if grant_key_allocates_approval_or_use:
            raise Rejection("grant-key-does-not-allocate-use")
        return True

    def credential_independent(self, upstream_ref_means_material):
        if upstream_ref_means_material:
            raise Rejection("upstream-ref-not-material")
        return True

    def reconcile(self, idempotency, payload):
        if not idempotency or not payload:
            raise Rejection("absent-dimension")
        key = idempotency
        if key in self.grants:
            old_payload, old_ref = self.grants[key]
            if old_payload != payload:
                raise Rejection("idempotency-payload-conflict")
            return old_ref
        ref = digest(["grant", idempotency, payload])
        self.grants[key] = (payload, ref)
        return ref

    def admission(self, projection_exact, substitutes_original_fact):
        if projection_exact is None or substitutes_original_fact is None:
            raise Rejection("absent-dimension")
        if not projection_exact:
            raise Rejection("projection-not-exact")
        if substitutes_original_fact:
            raise Rejection("projection-substitutes-original")
        return True
