#!/usr/bin/env python3
"""CT388 bp02 identity/scope/classification/checkpoint limited C3 reference model."""
import hashlib
import json

NON_EXACT = ("latest", "current", "*")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class IdentityScope:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def port(self, port_id, namespace):
        if not isinstance(port_id, str) or not isinstance(namespace, str) or not port_id or not namespace:
            raise Rejection("absent-dimension")
        return digest(["port", port_id, namespace])

    def revision(self, port_ref, revision, profile=None):
        if not port_ref or not isinstance(revision, str) or not revision:
            raise Rejection("absent-dimension")
        if profile:
            raise Rejection("revision-embeds-profile")
        return digest(["revision", port_ref, revision])

    def profile(self, profile_id, revision_ref):
        if not isinstance(profile_id, str) or not profile_id or not revision_ref:
            raise Rejection("absent-dimension")
        return digest(["profile", profile_id, revision_ref])

    def profile_set(self, profiles, explicit):
        if profiles is None or explicit is None:
            raise Rejection("absent-dimension")
        if not explicit:
            raise Rejection("profile-set-not-explicit")
        if len(set(profiles)) != len(profiles):
            raise Rejection("profile-set-duplicate")
        for name in profiles:
            if not isinstance(name, str) or name in NON_EXACT:
                raise Rejection("profile-set-not-exact")
        return sorted(profiles)

    def checkpoint(self, current):
        if not isinstance(current, bool):
            raise Rejection("absent-dimension")
        if not current:
            raise Rejection("checkpoint-not-current")
        return True
