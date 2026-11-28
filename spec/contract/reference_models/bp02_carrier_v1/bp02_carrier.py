#!/usr/bin/env python3
"""CT382 bp02 decision-carrier/target/boundary limited C3 reference model."""
import hashlib
import json

BINDINGS = ("identity", "digest", "actor", "subject", "scope", "purpose", "operation",
            "payload_digest", "idempotency", "policy_revision", "input_revisions")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class DecisionCarrier:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.heads = {}

    def bind(self, bindings, expected_absence, expected=None):
        if not isinstance(bindings, dict):
            raise Rejection("absent-dimension")
        for name in BINDINGS:
            if not bindings.get(name):
                raise Rejection("binding-missing")
        if expected_absence is None:
            raise Rejection("absent-dimension")
        if expected is not None and not isinstance(expected, dict):
            raise Rejection("absent-dimension")
        if expected is not None:
            for name in BINDINGS:
                if expected.get(name) != bindings.get(name):
                    raise Rejection("binding-mismatch")
        return digest(["decision", [bindings[n] for n in BINDINGS], expected_absence])

    def co_commit(self, decision, local_successor, claim, intent):
        if None in (decision, local_successor, claim, intent):
            raise Rejection("absent-dimension")
        if not (decision and local_successor and claim and intent):
            raise Rejection("co-commit-incomplete")
        return True

    def replay(self, key, payload_digest, outcome):
        if not key or not payload_digest or outcome not in ("positive", "denied", "unresolved"):
            raise Rejection("absent-dimension")
        prior = self.heads.get(key)
        if prior is not None and prior != (payload_digest, outcome):
            raise Rejection("replay-conflict")
        self.heads[key] = (payload_digest, outcome)
        return outcome

    def negative_is_not_transition(self, denied_unresolved, claims_positive_head):
        if None in (denied_unresolved, claims_positive_head):
            raise Rejection("absent-dimension")
        if denied_unresolved and claims_positive_head:
            raise Rejection("negative-as-positive")
        return True

    def zero_target(self, selected_members, grants_port_or_promise):
        if selected_members is None or grants_port_or_promise is None:
            raise Rejection("absent-dimension")
        if selected_members != 0:
            raise Rejection("target-not-zero")
        if grants_port_or_promise:
            raise Rejection("zero-target-grants")
        return True

    def boundary(self, writes_other_owner, copies_package_grants_scope):
        if None in (writes_other_owner, copies_package_grants_scope):
            raise Rejection("absent-dimension")
        if writes_other_owner or copies_package_grants_scope:
            raise Rejection("cross-owner-write")
        return True
