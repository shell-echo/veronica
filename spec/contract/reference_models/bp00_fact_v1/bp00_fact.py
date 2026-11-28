#!/usr/bin/env python3
"""CT395 bp00 fact-authority-matrix limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class FactAuthority:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def owns(self, writer, fact, consumers):
        if not writer or not fact or consumers is None:
            raise Rejection("absent-dimension")
        if writer in consumers:
            raise Rejection("consumer-claims-ownership")
        return digest(["fact", fact, writer])

    def copy_not_decision(self, is_copy, is_consumer, decides):
        if None in (is_copy, is_consumer, decides):
            raise Rejection("absent-dimension")
        if (is_copy or is_consumer) and decides:
            raise Rejection("copy-not-decision")
        return True

    def transaction_boundary(self, joins_business_transaction):
        if joins_business_transaction is None:
            raise Rejection("absent-dimension")
        if joins_business_transaction:
            raise Rejection("cross-owner-transaction")
        return True

    def convergence(self, signed_versioned_source, verified_projection, available):
        if None in (signed_versioned_source, verified_projection, available):
            raise Rejection("absent-dimension")
        if not available:
            raise Rejection("source-unavailable-fail-closed")
        if not signed_versioned_source or not verified_projection:
            raise Rejection("not-signed-or-verified")
        return True

    def local_commit(self, same_branch, same_transaction):
        if None in (same_branch, same_transaction):
            raise Rejection("absent-dimension")
        if same_branch and not same_transaction:
            raise Rejection("partial-commit")
        return True
