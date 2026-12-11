#!/usr/bin/env python3
"""CT419 bp04 TF00/fixtures limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Tf00:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def hypothesis(self, hypothesis_id, claims_formal_support, claims_gate, claims_maturity):
        for value in (claims_formal_support, claims_gate, claims_maturity):
            if value is None:
                raise Rejection("absent-dimension")
        if not hypothesis_id:
            raise Rejection("absent-dimension")
        if claims_formal_support or claims_gate or claims_maturity:
            raise Rejection("hypothesis-not-authority")
        return digest(["hypothesis", hypothesis_id])

    def report(self, report, pre_execution_declaration, bounded_execution):
        for value in (report, pre_execution_declaration, bounded_execution):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["report", report, pre_execution_declaration, bounded_execution])

    def fixture_not_executed(self, executed):
        if executed is None:
            raise Rejection("absent-dimension")
        if executed:
            raise Rejection("fixture-not-executed")
        return digest(["fixture", False])
