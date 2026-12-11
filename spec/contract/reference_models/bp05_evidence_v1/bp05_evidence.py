#!/usr/bin/env python3
"""CT424 bp05 evidence/fixtures limited C3 reference model."""
import hashlib
import json

FIXTURE_KINDS = ("normal", "negative", "unknown")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Evidence:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def evidence(self, issuer, subject, current, aggregate_overrides_required):
        for value in (current, aggregate_overrides_required):
            if not isinstance(value, bool):
                raise Rejection("absent-dimension")
        if not issuer or not subject:
            return ("unresolved", digest(["evidence", "missing-issuer-or-subject"]))
        if issuer == subject:
            raise Rejection("self-evidence-not-authority")
        if not current:
            raise Rejection("evidence-not-current")
        if aggregate_overrides_required:
            raise Rejection("aggregate-override-not-evidence")
        return digest(["evidence", issuer, subject])

    def fixture(self, fixture_id, is_execution_result, kind):
        if not fixture_id or kind not in FIXTURE_KINDS or not isinstance(is_execution_result, bool):
            raise Rejection("absent-dimension")
        if is_execution_result:
            raise Rejection("fixture-is-not-execution")
        return digest(["fixture", fixture_id, kind])
