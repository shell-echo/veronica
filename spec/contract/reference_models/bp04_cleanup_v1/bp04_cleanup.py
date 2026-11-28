#!/usr/bin/env python3
"""CT413 bp04 cleanup proposal/binding/endpoint limited C3 reference model."""
import hashlib
import json

FORBIDDEN_ACTIONS = ("content_merge", "content_reset", "content_delete", "head_mutation",
                     "writer_reassignment")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Cleanup:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.attempts = {}

    def proposal(self, allocation, scope, action):
        if not allocation or not scope or not action:
            raise Rejection("absent-dimension")
        if action in FORBIDDEN_ACTIONS:
            raise Rejection("retirement-not-authorization")
        if action != "retire":
            raise Rejection("unknown-cleanup-action")
        return digest(["proposal", allocation, scope, action])

    def binding(self, binding_current, one_attempt, allocation, binding_id):
        if None in (binding_current, one_attempt) or not allocation or not binding_id:
            raise Rejection("absent-dimension")
        if not binding_current:
            raise Rejection("binding-not-current")
        if not one_attempt:
            raise Rejection("one-attempt-required")
        prior = self.attempts.get(allocation)
        if prior is not None:
            if prior == binding_id:
                raise Rejection("already-attempted")
            raise Rejection("new-identity-bypass")
        self.attempts[allocation] = binding_id
        return digest(["binding", allocation, binding_id])

    def endpoint(self, final_effect_authorized, endpoint_declared):
        if None in (final_effect_authorized, endpoint_declared):
            raise Rejection("absent-dimension")
        if not endpoint_declared:
            raise Rejection("endpoint-not-declared")
        if not final_effect_authorized:
            raise Rejection("final-effect-not-authorized")
        return digest(["endpoint", endpoint_declared])
