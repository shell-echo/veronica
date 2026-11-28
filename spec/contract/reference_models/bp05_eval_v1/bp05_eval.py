#!/usr/bin/env python3
"""CT422 bp05 subject-branches/evaluation limited C3 reference model."""
import hashlib
import json

EVAL_RESULTS = ("satisfied", "not_satisfied", "unresolved")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Evaluation:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def evaluate(self, gate_id, branch, result, evidence):
        for value in (gate_id, branch):
            if not value:
                raise Rejection("absent-dimension")
        if result not in EVAL_RESULTS or evidence is None:
            raise Rejection("absent-dimension")
        if result == "satisfied" and not evidence:
            raise Rejection("satisfied-needs-evidence")
        return digest(["evaluate", gate_id, branch, result])

    def branch_subject(self, branch, subject):
        if not branch or subject is None:
            raise Rejection("absent-dimension")
        if not subject:
            raise Rejection("branch-subject-missing")
        return digest(["branch", branch, subject])

    def no_aggregate(self, covered, total):
        if covered is None or total is None:
            raise Rejection("absent-dimension")
        if covered > total:
            raise Rejection("covered-exceeds-total")
        return digest(["aggregate", covered, total])
