#!/usr/bin/env python3
"""CT416 bp04 publication/dispatch attempts limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Publication:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.attempts = {}

    def bind(self, source_identity, revision, source_digest, transaction_identity):
        for value in (source_identity, revision, source_digest, transaction_identity):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["bind", source_identity, revision, source_digest, transaction_identity])

    def attempt(self, dispatch, attempt_id, claim_committed_before_call):
        if not dispatch or not attempt_id or None in (claim_committed_before_call,):
            raise Rejection("absent-dimension")
        if not claim_committed_before_call:
            raise Rejection("claim-not-committed")
        if dispatch in self.attempts:
            return self.attempts[dispatch]
        result = digest(["attempt", dispatch, attempt_id])
        self.attempts[dispatch] = result
        return result

    def owner_only(self, owner, writes_dispatch_knowledge):
        if owner != "dispatch_reliability" or writes_dispatch_knowledge is None:
            raise Rejection("absent-dimension")
        if writes_dispatch_knowledge:
            return True
        return False

    def reconciliation(self, observation_current, explicit):
        if None in (observation_current, explicit):
            raise Rejection("absent-dimension")
        if not observation_current:
            raise Rejection("observation-not-current")
        if not explicit:
            raise Rejection("reconciliation-required")
        return digest(["reconcile", explicit])
