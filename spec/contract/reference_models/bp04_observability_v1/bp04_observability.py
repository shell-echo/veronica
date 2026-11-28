#!/usr/bin/env python3
"""CT417 bp04 observability/reservation limited C3 reference model."""
import hashlib
import json

ADMISSIONS = ("allowed", "denied", "unresolved")
RESERVATION_STATES = ("attach", "renew", "release", "expire", "revoke")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ObservabilityReservation:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.reservations = {}

    def stream_policy(self, own_stream, export_decision_current, redaction_current, retention_current):
        for value in (own_stream, export_decision_current, redaction_current, retention_current):
            if value is None:
                raise Rejection("absent-dimension")
        if not own_stream:
            raise Rejection("not-own-stream")
        if not export_decision_current:
            raise Rejection("export-decision-not-current")
        if not redaction_current or not retention_current:
            raise Rejection("redaction-retention-not-current")
        return digest(["policy", own_stream, export_decision_current, redaction_current,
                       retention_current])

    def reservation(self, request_params, admission, state):
        if not request_params or admission not in ADMISSIONS or state not in RESERVATION_STATES:
            raise Rejection("absent-dimension")
        if admission != "allowed":
            raise Rejection("admission-not-allowed")
        key = request_params
        if state == "release":
            if key not in self.reservations:
                raise Rejection("no-reservation")
            self.reservations.pop(key)
            return digest(["release", key])
        self.reservations[key] = state
        return digest(["reserve", key, state])

    def protected_release(self, current, admission, erases_measured_use):
        if None in (current, admission, erases_measured_use):
            raise Rejection("absent-dimension")
        if not current:
            raise Rejection("not-current")
        if admission not in ADMISSIONS:
            raise Rejection("absent-dimension")
        if erases_measured_use:
            raise Rejection("release-cannot-erase-use")
        return True
