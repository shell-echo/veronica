#!/usr/bin/env python3
"""CT418 bp04 reliability profile/authorization limited C3 reference model."""
import hashlib
import json

PROFILE_STATES = ("issued", "evaluated", "superseded")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ReliabilityProfile:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def issue(self, profile, tf00_or_app_planning, authoritative):
        if not profile or tf00_or_app_planning is None or authoritative is None:
            raise Rejection("absent-dimension")
        if authoritative:
            raise Rejection("planning-not-authority")
        return digest(["issue", profile])

    def evaluate(self, profile_state, profile_current):
        if profile_state not in PROFILE_STATES or profile_current is None:
            raise Rejection("absent-dimension")
        if not profile_current:
            raise Rejection("profile-not-current")
        return digest(["evaluate", profile_state])

    def authorize(self, decision_current, decision_is_bp03r1):
        if decision_current is None or decision_is_bp03r1 is None:
            raise Rejection("absent-dimension")
        if not decision_current:
            raise Rejection("decision-not-current")
        if not decision_is_bp03r1:
            raise Rejection("not-bp03r1-decision")
        return digest(["authorize", decision_current])
