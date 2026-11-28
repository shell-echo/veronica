#!/usr/bin/env python3
"""CT376 installation closure/audit/review limited C3 reference model."""
import hashlib
import json

OWNERS = ("Lineage Authority", "BP03 Authorization Authority")
AUDIT = "Audit Append Authority"


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ClosureAudit:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.closed = set()
        self.audits = []

    def close(self, owner, delegation_current, material_current, claim_continuity, lineage_current,
              bp03_current, result_committed, durable, reversible):
        if owner not in OWNERS:
            raise Rejection("unknown-owner")
        for value in (delegation_current, material_current, claim_continuity, lineage_current, bp03_current):
            if value is None:
                raise Rejection("absent-dimension")
            if not value:
                raise Rejection("stale-current")
        if result_committed is None or durable is None or reversible is None:
            raise Rejection("absent-dimension")
        if not result_committed:
            raise Rejection("result-not-committed")
        if not durable:
            raise Rejection("not-durable")
        if reversible:
            raise Rejection("closure-reversible")
        self.closed.add(owner)
        return digest(["closure", owner, delegation_current, material_current, claim_continuity,
                       lineage_current, bp03_current])

    def audit_append(self, auditor, authenticated, exact_metadata, lawful, future_oad_required,
                     creates_root, input_available, transport_receipt_only, changes_seed):
        if auditor != AUDIT:
            raise Rejection("not-audit-authority")
        if None in (authenticated, exact_metadata, lawful, future_oad_required, creates_root,
                    input_available, transport_receipt_only, changes_seed):
            raise Rejection("absent-dimension")
        if not authenticated or not exact_metadata or not lawful:
            raise Rejection("audit-rejected")
        if future_oad_required:
            raise Rejection("future-oad-required")
        if creates_root:
            raise Rejection("audit-creates-root")
        if not input_available:
            raise Rejection("handoff-incomplete")
        if transport_receipt_only:
            raise Rejection("receipt-not-audit")
        if changes_seed:
            raise Rejection("audit-changes-seed")
        self.audits.append(auditor)
        return True

    def review(self, binding_private, new_kernel_id, design_selected, adds_kernel_type):
        if None in (binding_private, new_kernel_id, design_selected, adds_kernel_type):
            raise Rejection("absent-dimension")
        if new_kernel_id:
            raise Rejection("new-kernel-id")
        if design_selected:
            raise Rejection("design-selected")
        if adds_kernel_type:
            raise Rejection("new-kernel-type")
        if not binding_private:
            raise Rejection("binding-not-private")
        return True
