#!/usr/bin/env python3
"""CT417 bp04 observability/reservation limited C3 reference model."""
import hashlib
import json

RESERVATION_STATES = ("requested", "admitted", "reserved", "released")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ObservabilityReservation:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.reservations = {}

    def stream_policy(self, own_stream, governed_export, cross_tenant_export):
        if None in (own_stream, governed_export, cross_tenant_export):
            raise Rejection("absent-dimension")
        if not own_stream:
            raise Rejection("not-own-stream")
        if cross_tenant_export and not governed_export:
            raise Rejection("cross-tenant-needs-governed-export")
        return digest(["policy", governed_export])

    def reservation(self, request_params, admission, state):
        if not request_params or admission is None or state not in RESERVATION_STATES:
            raise Rejection("absent-dimension")
        if not admission:
            raise Rejection("admission-missing")
        key = request_params
        if state == "released":
            if key not in self.reservations:
                raise Rejection("no-reservation")
            self.reservations.pop(key)
            return digest(["release", key])
        self.reservations[key] = state
        return digest(["reserve", key, state])

    def protected_release(self, current, admission, consumed):
        if None in (current, admission, consumed):
            raise Rejection("absent-dimension")
        if not current:
            raise Rejection("not-current")
        if consumed:
            raise Rejection("already-consumed")
        return True
