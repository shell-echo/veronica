#!/usr/bin/env python3
"""CT416 bp04 publication/dispatch attempts limited C3 reference model."""
import hashlib
import json

DISPOSITIONS = ("not_dispatched", "possibly_dispatched", "dispatched")
OUTCOMES = ("succeeded", "failed", "cancelled", "unknown")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Publication:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.attempts = {}
        self.last_outcome = {}

    def bind(self, source_identity, revision, source_digest, transaction_identity):
        for value in (source_identity, revision, source_digest, transaction_identity):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["bind", source_identity, revision, source_digest, transaction_identity])

    def attempt(self, dispatch, attempt_id, proof_of_no_prior_dispatch, disposition):
        if not dispatch or not attempt_id or None in (proof_of_no_prior_dispatch, disposition):
            raise Rejection("absent-dimension")
        if disposition not in DISPOSITIONS:
            raise Rejection("unknown-disposition")
        if dispatch in self.attempts:
            return self.attempts[dispatch]
        if not proof_of_no_prior_dispatch:
            raise Rejection("no-prior-dispatch-proof-missing")
        result = digest(["attempt", dispatch, attempt_id, disposition])
        self.attempts[dispatch] = result
        return result

    def outcome(self, dispatch, outcome):
        if not dispatch or outcome is None:
            raise Rejection("absent-dimension")
        if dispatch not in self.attempts:
            raise Rejection("no-attempt")
        if outcome not in OUTCOMES:
            raise Rejection("unknown-outcome")
        self.last_outcome[dispatch] = outcome
        return digest(["outcome", dispatch, outcome])

    def owner_only(self, owner, writes_dispatch_knowledge):
        if not owner or writes_dispatch_knowledge is None:
            raise Rejection("absent-dimension")
        if owner != "dispatch_reliability" and writes_dispatch_knowledge:
            raise Rejection("only-dispatch-reliability-writes")
        return True

    def reconciliation(self, observation, observation_current, explicit):
        if not observation or None in (observation_current, explicit):
            raise Rejection("absent-dimension")
        if not observation_current:
            raise Rejection("observation-not-current")
        if not explicit:
            raise Rejection("reconciliation-required")
        return digest(["reconcile", observation, explicit])
