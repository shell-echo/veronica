#!/usr/bin/env python3
"""CT414 bp04 common protocol/pending Context limited C3 reference model."""
import hashlib
import json

OWNER_FACTS = ("source_successor", "publication_attempt", "receipt")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Protocol:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def scope(self, claims_infra_choice, claims_gate, claims_slo, claims_maturity):
        for value in (claims_infra_choice, claims_gate, claims_slo, claims_maturity):
            if value is None:
                raise Rejection("absent-dimension")
        if claims_infra_choice or claims_gate or claims_slo or claims_maturity:
            raise Rejection("protocol-scope-exceeded")
        return True

    def owner_writer(self, owner, fact, writes):
        if owner not in ("original_owner", "consumer") or fact not in OWNER_FACTS or writes is None:
            raise Rejection("absent-dimension")
        if writes and owner != "original_owner":
            raise Rejection("only-original-owner-writes")
        return digest(["writer", owner, fact])

    def context_assignment(self, resource_key, context_mapping, workspace_mapping, boundary_fence):
        for value in (resource_key, context_mapping, workspace_mapping, boundary_fence):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["assignment", resource_key, context_mapping, workspace_mapping, boundary_fence])

    def pending_no_reuse(self, pending_current, reused):
        if None in (pending_current, reused):
            raise Rejection("absent-dimension")
        if reused:
            raise Rejection("pending-not-reusable")
        return True
