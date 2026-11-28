#!/usr/bin/env python3
"""CT397 bp00 identity-lineage/contract-stability/tf-hypothesis limited C3 reference model."""
import hashlib
import json

TIERS = ("application_facing_stable", "public_extension_stable", "internal_governed",
         "persistent_internal", "experimental", "adapter_private")
ADMISSION_CLASSES = ("kernel_core", "platform_governance", "post_freeze", "adapter_private_or_removed")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class StabilityLineage:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.tier_by_concept = {}

    def tier(self, concept, tier, admission_class):
        if not concept or tier is None or admission_class is None:
            raise Rejection("absent-dimension")
        if tier not in TIERS or admission_class not in ADMISSION_CLASSES:
            raise Rejection("unknown-tier-or-class")
        prior = self.tier_by_concept.get(concept)
        if prior is not None and prior != (tier, admission_class):
            raise Rejection("concept-multiple-tiers-or-classes")
        self.tier_by_concept[concept] = (tier, admission_class)
        return digest(["tier", concept, tier, admission_class])

    def admission_orthogonal_tier(self, admission_class, tier):
        if admission_class not in ADMISSION_CLASSES or tier not in TIERS:
            raise Rejection("unknown-tier-or-class")
        return digest(["orthogonal", admission_class, tier])

    def lineage(self, space, namespace_owner, local_identity, revision=None):
        for value in (space, namespace_owner, local_identity):
            if not value:
                raise Rejection("absent-dimension")
        if revision is not None and not revision:
            raise Rejection("absent-dimension")
        return digest(["lineage", space, namespace_owner, local_identity, revision])

    def identity_stable(self, identity, old_revision, new_revision, new_identity):
        for value in (identity, old_revision, new_revision, new_identity):
            if not value:
                raise Rejection("absent-dimension")
        if old_revision != new_revision and new_identity == identity:
            raise Rejection("new-revision-requires-new-identity")
        return True

    def hypothesis_report(self, current, subject_claims_not_applicable, hypothesis_id, adr_revision,
                          comparison_basis, environment, observations, outcome):
        for value in (hypothesis_id, adr_revision, comparison_basis, environment, observations, outcome):
            if not value:
                raise Rejection("absent-dimension")
        if not current:
            raise Rejection("report-not-current")
        if subject_claims_not_applicable:
            raise Rejection("self-claim-not-authority")
        return digest(["hypothesis", hypothesis_id, adr_revision, comparison_basis, environment,
                       observations, outcome])
