#!/usr/bin/env python3
"""CT418 bp04 reliability profile/authorization limited C3 reference model."""
import hashlib
import json

EVALUATIONS = ("satisfied", "not_satisfied", "unknown")
ADMISSIONS = ("allowed", "denied", "unresolved")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ReliabilityProfile:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def issue(self, profile, planning, profile_authority):
        if not profile or planning is None or profile_authority is None:
            raise Rejection("absent-dimension")
        if planning:
            raise Rejection("planning-not-authority")
        if not profile_authority:
            raise Rejection("not-profile-authority")
        return digest(["issue", profile, planning, profile_authority])

    def evaluate(self, evaluation, profile_current):
        if evaluation not in EVALUATIONS or profile_current is None:
            raise Rejection("absent-dimension")
        if not profile_current:
            raise Rejection("profile-not-current")
        if evaluation != "satisfied":
            raise Rejection("evaluation-not-satisfied")
        return digest(["evaluate", evaluation])

    def authorize(self, decision_current, decision_is_bp03r1, admission):
        if None in (decision_current, decision_is_bp03r1, admission):
            raise Rejection("absent-dimension")
        if admission not in ADMISSIONS:
            raise Rejection("absent-dimension")
        if not decision_current:
            raise Rejection("decision-not-current")
        if not decision_is_bp03r1:
            raise Rejection("not-bp03r1-decision")
        if admission != "allowed":
            raise Rejection("admission-not-allowed")
        return digest(["authorize", decision_current, admission])
