#!/usr/bin/env python3
"""CT380 r30 Grant source-read/postcreate limited C3 reference model."""
import hashlib
import json

CUT_BINDINGS = ("authority", "keys", "identities", "revisions", "digests", "reader_cut",
                "ancestors", "restrictions", "gaps")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class GrantConsume:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def source_read(self, damaged, multiply_current, bindings, winner_selected):
        if damaged is None or multiply_current is None or winner_selected is None:
            raise Rejection("absent-dimension")
        if damaged or multiply_current:
            raise Rejection("unresolved")
        if winner_selected:
            raise Rejection("implicit-winner")
        if not isinstance(bindings, dict):
            raise Rejection("absent-dimension")
        required = ("authority", "keys", "identities", "revisions", "digests", "reader_cut")
        for name in CUT_BINDINGS:
            if name not in bindings or bindings[name] is None:
                raise Rejection("cut-binding-missing")
            if name in required and not bindings[name]:
                raise Rejection("cut-binding-missing")
        return digest(["cut", [bindings[n] for n in CUT_BINDINGS]])

    def consume(self, oad_current, outcome, operation_match, target_match, credential_within):
        if None in (oad_current, outcome, operation_match, target_match, credential_within):
            raise Rejection("absent-dimension")
        if not oad_current:
            raise Rejection("oad-not-current")
        if outcome != "authorized":
            raise Rejection("oad-not-authorized")
        if not operation_match or not target_match:
            raise Rejection("consumer-mismatch")
        if not credential_within:
            raise Rejection("credential-exceeds-oad")
        return True

    def planned_grant_has_no_effect(self, activation, dispatch, handoff, ownership, capacity, business_effect):
        if None in (activation, dispatch, handoff, ownership, capacity, business_effect):
            raise Rejection("absent-dimension")
        if activation or dispatch or handoff or ownership or capacity or business_effect:
            raise Rejection("planned-grant-has-effect")
        return True

    def cut_is_not(self, lease, one_use, physical_fence, cross_owner, bp01_proof):
        if None in (lease, one_use, physical_fence, cross_owner, bp01_proof):
            raise Rejection("absent-dimension")
        if lease or one_use or physical_fence or cross_owner or bp01_proof:
            raise Rejection("cut-is-not-fence-or-transaction")
        return True
