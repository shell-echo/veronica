#!/usr/bin/env python3
"""CT389 bp02 provider reference/binding limited C3 reference model."""
import hashlib
import json

NON_EXACT = ("latest", "current", "*")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ProviderRef:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def definition(self, definition_id):
        if not isinstance(definition_id, str) or not definition_id or definition_id in NON_EXACT:
            raise Rejection("absent-dimension")
        return digest(["provider-definition", definition_id])

    def service(self, service_id):
        if not isinstance(service_id, str) or not service_id or service_id in NON_EXACT:
            raise Rejection("absent-dimension")
        return digest(["external-service", service_id])

    def binding(self, definition_ref, service_ref, profiles, scope, configuration):
        if not definition_ref or not service_ref:
            raise Rejection("absent-dimension")
        if None in (profiles, scope, configuration):
            raise Rejection("absent-dimension")
        if isinstance(definition_ref, (list, tuple)) or isinstance(service_ref, (list, tuple)):
            raise Rejection("exactly-one-required")
        if isinstance(scope, (list, tuple)):
            raise Rejection("exactly-one-required")
        if not profiles or not scope or not configuration:
            raise Rejection("binding-incomplete")
        if len(set(profiles)) != len(profiles):
            raise Rejection("duplicate-profile")
        return digest(["provider-binding", definition_ref, service_ref, sorted(profiles), scope,
                       configuration])

    def binding_revision(self, binding_ref, revision):
        if not binding_ref or not revision:
            raise Rejection("absent-dimension")
        return digest(["binding-revision", binding_ref, revision])

    def no_mint(self, claims_power):
        if claims_power is None:
            raise Rejection("absent-dimension")
        if claims_power:
            raise Rejection("consumer-cannot-mint")
        return True
