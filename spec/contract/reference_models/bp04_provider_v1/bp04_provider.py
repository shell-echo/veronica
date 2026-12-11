#!/usr/bin/env python3
"""CT411 bp04 provider observation/delivery limited C3 reference model."""
import hashlib
import json

MIGRATION_RESULTS = ("succeeded", "failed", "unknown")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ProviderObservation:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def convergence_only(self, producer_role, writes_observation, raw_producer_authenticated):
        if producer_role not in ("provider_convergence", "raw_producer") or None in (
                writes_observation, raw_producer_authenticated):
            raise Rejection("absent-dimension")
        if writes_observation and producer_role != "provider_convergence":
            raise Rejection("only-convergence-writes")
        if producer_role == "raw_producer" and not raw_producer_authenticated:
            raise Rejection("raw-producer-not-authenticated")
        return digest(["convergence", producer_role, raw_producer_authenticated])

    def binding(self, operation, attempt, binding_revision):
        for value in (operation, attempt, binding_revision):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["binding", operation, attempt, binding_revision])

    def delivery(self, observed, physical_delivery, authorizes_dispatch):
        if None in (observed, physical_delivery, authorizes_dispatch):
            raise Rejection("absent-dimension")
        if authorizes_dispatch:
            raise Rejection("observation-not-dispatch-authority")
        return digest(["delivery", observed, physical_delivery])

    def migration(self, result, unknown_fields):
        if result not in MIGRATION_RESULTS or unknown_fields is None:
            raise Rejection("absent-dimension")
        if unknown_fields:
            raise Rejection("unknown-fields-fail-closed")
        return digest(["migration", result])

    def recovery(self, migration_result, current):
        if migration_result not in MIGRATION_RESULTS or current is None:
            raise Rejection("absent-dimension")
        if migration_result != "succeeded":
            raise Rejection("migration-not-succeeded")
        if not current:
            raise Rejection("recovery-not-current")
        return True
