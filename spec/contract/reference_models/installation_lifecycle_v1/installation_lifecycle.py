#!/usr/bin/env python3
"""CT377 installation commissioning-lifecycle limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class CommissioningLifecycle:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.consumed = False
        self.resumed = 0

    def consume(self, business_effect):
        if business_effect is None:
            raise Rejection("absent-dimension")
        if business_effect:
            raise Rejection("mandate-does-not-authorize-business-effect")
        self.consumed = True
        return True

    def input_read(self, exact_inputs, internal_service_bypass):
        if exact_inputs is None or internal_service_bypass is None:
            raise Rejection("absent-dimension")
        if internal_service_bypass:
            raise Rejection("internal-identity-not-exempt")
        if not exact_inputs:
            raise Rejection("inputs-not-exact")
        return True

    def resume(self, same_claim, same_payload, selected_owner_results):
        if None in (same_claim, same_payload, selected_owner_results):
            raise Rejection("absent-dimension")
        if not (same_claim and same_payload and selected_owner_results):
            raise Rejection("resume-not-scoped")
        self.resumed += 1
        return True

    def recover(self, changed_partial_inputs, recovery_mandate_current):
        if changed_partial_inputs is None or recovery_mandate_current is None:
            raise Rejection("absent-dimension")
        if changed_partial_inputs and not recovery_mandate_current:
            raise Rejection("recovery-mandate-missing")
        return True

    def bp03_prepare(self, lawful_input_path, committed_lineage_result):
        if lawful_input_path is None or committed_lineage_result is None:
            raise Rejection("absent-dimension")
        if not lawful_input_path:
            raise Rejection("input-path-not-lawful")
        if not committed_lineage_result:
            raise Rejection("lineage-result-not-committed")
        return True

    def after_handoff(self, commissioning_credential_usable):
        if commissioning_credential_usable is None:
            raise Rejection("absent-dimension")
        if commissioning_credential_usable:
            raise Rejection("commissioning-credential-still-usable")
        return True

    def rotate(self, ordinary_governance_current):
        if ordinary_governance_current is None:
            raise Rejection("absent-dimension")
        if not ordinary_governance_current:
            raise Rejection("rotation-not-independent-current")
        return True

    def claim_terminal(self, custody_record, writes_owner_fact):
        if custody_record is None or writes_owner_fact is None:
            raise Rejection("absent-dimension")
        if not custody_record:
            raise Rejection("no-custody-record")
        if writes_owner_fact:
            raise Rejection("writes-owner-domain-fact")
        return True
