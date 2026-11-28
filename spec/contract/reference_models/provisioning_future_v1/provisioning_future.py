#!/usr/bin/env python3
"""CT372 r33 future-acceptance/design-boundary/prepare/audit limited C3 reference model."""
import hashlib
import json

KINDS = ("actor_identity", "producer_authority", "operation_eligibility", "exact_applicability",
         "current_input_ordering", "single_writer_commit", "kernel_non_admission", "maturity_separation")
DESIGN = ("proof_encoding", "signature_suite", "certificate_hierarchy", "root_configuration_schema",
          "public_port", "deployment_topology")
AUDIT = "Audit Append Authority"
NON_ADMITTED = ("content_check_executes_provisioning", "content_check_certifies_source",
                "content_check_issues_gate_result", "framework_private_root", "provisioning_request",
                "genesis_authority", "new_actor_type", "new_kernel_type")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class FutureAcceptance:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.coverage = {}
        self.audits = []

    def cover(self, kind, positive, negative_faults):
        if kind not in KINDS:
            raise Rejection("unknown-kind")
        if not positive:
            raise Rejection("absent-positive")
        if not negative_faults:
            raise Rejection("missing-single-fault-negative")
        self.coverage[kind] = (positive, tuple(negative_faults))
        return True

    def unresolved(self, prior_root_present, na_claimed):
        if not prior_root_present and na_claimed:
            raise Rejection("na-not-allowed")
        return "resolved" if prior_root_present else "unresolved"

    def non_admission(self, what):
        if what in NON_ADMITTED:
            raise Rejection("kernel-admission")
        return True

    def choose(self, design, value):
        if design not in DESIGN:
            raise Rejection("unknown-design")
        raise Rejection("profile-does-not-select")

    def prepare(self, creates_trust, creates_identity, creates_read):
        if creates_trust is None or creates_identity is None or creates_read is None:
            raise Rejection("absent-dimension")
        if creates_trust or creates_identity or creates_read:
            raise Rejection("prepare-creates-authority")
        return True

    def audit_append(self, authority, expected_missing, reverses_domain_fact):
        if expected_missing is None or reverses_domain_fact is None:
            raise Rejection("absent-dimension")
        if authority != AUDIT:
            raise Rejection("not-audit-authority")
        if reverses_domain_fact:
            raise Rejection("audit-reverses-domain-fact")
        self.audits.append((authority, expected_missing))
        return True
