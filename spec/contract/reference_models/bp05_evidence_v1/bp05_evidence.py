#!/usr/bin/env python3
"""CT424 bp05 evidence/fixtures limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Evidence:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def evidence(self, issuer, subject, current, is_aggregate):
        for value in (issuer, subject, current, is_aggregate):
            if value is None:
                raise Rejection("absent-dimension")
        if not issuer or not subject:
            raise Rejection("absent-dimension")
        if issuer == "subject":
            raise Rejection("self-evidence-not-authority")
        if not current:
            raise Rejection("evidence-not-current")
        if is_aggregate:
            raise Rejection("aggregate-not-evidence")
        return digest(["evidence", issuer, subject])

    def fixture(self, fixture_id, executed, expected_outcome):
        if not fixture_id or executed is None or not expected_outcome:
            raise Rejection("absent-dimension")
        if executed:
            raise Rejection("fixture-not-executed")
        return digest(["fixture", fixture_id, expected_outcome])
