#!/usr/bin/env python3
"""CT414 bp04 common protocol/pending Context limited C3 reference model."""
import hashlib
import json

OWNER_FACTS = ("source_successor", "publication_attempt", "inbox_attempt", "final_receipt")

FACT_OWNER = {
    "source_successor": "source_owner",
    "publication_attempt": "publication",
    "inbox_attempt": "inbox",
    "final_receipt": "consumer",
}


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Protocol:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def scope(self, claims_infra_choice, claims_contract_encoding, claims_gate, claims_slo,
              claims_maturity, claims_feasibility_test):
        values = (claims_infra_choice, claims_contract_encoding, claims_gate, claims_slo,
                  claims_maturity, claims_feasibility_test)
        if any(v is None for v in values):
            raise Rejection("absent-dimension")
        if any(values):
            raise Rejection("protocol-scope-exceeded")
        return True

    def owner_writer(self, owner, fact, writes):
        if owner not in FACT_OWNER.values() or fact not in OWNER_FACTS or writes is None:
            raise Rejection("absent-dimension")
        if writes and FACT_OWNER[fact] != owner:
            raise Rejection("only-fact-owner-writes")
        return digest(["writer", owner, fact])

    def context_assignment(self, resource_key, context_mapping, workspace_mapping, boundary_mapping):
        for value in (resource_key, context_mapping, workspace_mapping, boundary_mapping):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["assignment", resource_key, context_mapping, workspace_mapping, boundary_mapping])

    def pending_no_reuse(self, pending_current, reused, successor_authorized):
        if None in (pending_current, reused, successor_authorized):
            raise Rejection("absent-dimension")
        if not pending_current:
            raise Rejection("pending-not-current")
        if reused and not successor_authorized:
            raise Rejection("pending-not-reusable")
        return True
