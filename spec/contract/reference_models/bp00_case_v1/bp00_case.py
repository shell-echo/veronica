#!/usr/bin/env python3
"""CT392 bp00 case-requirements/admission-execution limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class CaseCounterexample:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def tenant_isolation(self, tenant, principal_tenant, client_app, client_app_tenant):
        if not tenant or not principal_tenant or not client_app or not client_app_tenant:
            raise Rejection("absent-dimension")
        if tenant != principal_tenant or client_app != client_app_tenant:
            raise Rejection("cross-tenant-identity")
        return digest(["tenant", tenant, client_app])

    def visible_not_resolvable(self, visible, resolvable, dispatchable):
        if None in (visible, resolvable, dispatchable):
            raise Rejection("absent-dimension")
        if resolvable and not visible:
            raise Rejection("resolution-without-visibility")
        if dispatchable and not resolvable:
            raise Rejection("dispatch-without-resolution")
        return True

    def stale_or_expired(self, authorization_current, lease_current):
        if None in (authorization_current, lease_current):
            raise Rejection("absent-dimension")
        if not authorization_current or not lease_current:
            raise Rejection("stale-or-expired")
        return True

    def provider_not_applicable_ignored(self, provider_claims_not_applicable, accepted_mapping_applies):
        if None in (provider_claims_not_applicable, accepted_mapping_applies):
            raise Rejection("absent-dimension")
        if provider_claims_not_applicable and accepted_mapping_applies:
            raise Rejection("provider-claim-not-authority")
        return True

    def observation_not_authority(self, runtime_says_succeeded, authoritative_succeeded,
                                  telemetry_zero_usage, dispatch_possible):
        if None in (runtime_says_succeeded, authoritative_succeeded, telemetry_zero_usage,
                    dispatch_possible):
            raise Rejection("absent-dimension")
        if runtime_says_succeeded and not authoritative_succeeded:
            raise Rejection("runtime-not-authority")
        if telemetry_zero_usage and dispatch_possible:
            raise Rejection("telemetry-not-authority")
        return True

    def framework_id_not_identity(self, framework_id_used):
        if framework_id_used is None:
            raise Rejection("absent-dimension")
        if framework_id_used:
            raise Rejection("framework-id-not-identity")
        return True
