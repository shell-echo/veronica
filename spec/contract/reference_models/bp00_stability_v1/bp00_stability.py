#!/usr/bin/env python3
"""CT397 bp00 identity-lineage/contract-stability/tf-hypothesis limited C3 reference model."""
import hashlib
import json

TIERS = ("kernel_core", "multiagent", "runtime", "provider", "module", "adapter_private")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class StabilityLineage:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def tier(self, concept, tier, admission_class):
        if not concept or tier is None or admission_class is None:
            raise Rejection("absent-dimension")
        if tier not in TIERS:
            raise Rejection("unknown-tier")
        return digest(["tier", concept, tier, admission_class])

    def admission_orthogonal_tier(self, admission_class, tier):
        if admission_class is None or tier is None:
            raise Rejection("absent-dimension")
        return digest(["orthogonal", admission_class, tier])

    def lineage(self, subject, revision, source_cut):
        if not subject or not revision or not source_cut:
            raise Rejection("absent-dimension")
        return digest(["lineage", subject, revision, source_cut])

    def identity_stable(self, identity, revision, changed_identity):
        if not identity or not revision or changed_identity is None:
            raise Rejection("absent-dimension")
        if changed_identity:
            raise Rejection("identity-must-stay-stable")
        return True

    def hypothesis_report(self, current, report_owned_by_subject, claims_not_applicable):
        if None in (current, report_owned_by_subject, claims_not_applicable):
            raise Rejection("absent-dimension")
        if not current or not report_owned_by_subject:
            raise Rejection("report-not-current")
        if claims_not_applicable:
            raise Rejection("self-claim-not-authority")
        return True
