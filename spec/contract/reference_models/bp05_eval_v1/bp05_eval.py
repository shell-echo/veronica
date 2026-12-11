#!/usr/bin/env python3
"""CT422 bp05 subject-branches/evaluation limited C3 reference model."""
import hashlib
import json

EVAL_RESULTS = ("satisfied", "not-satisfied", "unresolved")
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


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Evaluation:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def evaluate(self, evaluation_id, branch, result, evidence):
        if not evaluation_id or branch not in BRANCHES:
            raise Rejection("unknown-branch")
        if result not in EVAL_RESULTS or evidence not in ("valid", "missing", "invalid"):
            raise Rejection("absent-dimension")
        if result == "satisfied" and evidence != "valid":
            raise Rejection("satisfied-needs-evidence")
        if result == "unresolved" and evidence == "valid":
            raise Rejection("unresolved-with-valid-evidence")
        return digest(["evaluate", evaluation_id, branch, result])

    def branch_subject(self, branch, subject):
        if subject is None:
            raise Rejection("absent-dimension")
        if branch not in BRANCHES:
            raise Rejection("unknown-branch")
        if not subject:
            raise Rejection("branch-subject-missing")
        return digest(["branch", branch, subject])

    def coverage_sanity(self, covered, total):
        if covered is None or total is None:
            raise Rejection("absent-dimension")
        if covered > total:
            raise Rejection("covered-exceeds-total")
        return digest(["coverage", covered, total])
