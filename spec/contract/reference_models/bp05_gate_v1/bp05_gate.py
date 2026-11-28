#!/usr/bin/env python3
"""CT421 bp05 gate-catalog limited C3 reference model."""
import hashlib
import json

BRANCHES = (
    "contract_revision",
    "application_dependency_lock_revision",
    "application_baseline_revision",
    "platform_integration_revision",
    "extension_qualification_subject_revision",
    "kernel_baseline_revision",
    "module_package_revision",
    "deployment_revision",
    "evaluation_subject_revision",
)

RESULTS = ("passed", "failed", "unresolved")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class GateCatalog:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def define(self, gate_id, version, scope):
        for value in (gate_id, version, scope):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["define", gate_id, version, scope])

    def result(self, outcome, verdict_evidence):
        if outcome not in RESULTS or None in (verdict_evidence,):
            raise Rejection("absent-dimension")
        if outcome == "passed" and not verdict_evidence:
            raise Rejection("pass-needs-evidence")
        return digest(["result", outcome])

    def no_self_claim(self, issuer, claimed_pass, evidence_present):
        if not issuer or None in (claimed_pass, evidence_present):
            raise Rejection("absent-dimension")
        if issuer == "subject":
            raise Rejection("self-report-not-authority")
        if claimed_pass and not evidence_present:
            raise Rejection("gate-pass-needs-evidence")
        return True

    def subject_branch(self, branch):
        if branch not in BRANCHES:
            raise Rejection("unknown-branch")
        return digest(["branch", branch])
