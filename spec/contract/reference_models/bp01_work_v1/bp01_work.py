#!/usr/bin/env python3
"""CT401 bp01 work admission/context content/AgentRun.activate limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class WorkActivation:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.consumed = set()

    def admit(self, key, admitted_current, grant_current, policy_current, one_shot):
        if not key or None in (admitted_current, grant_current, policy_current, one_shot):
            raise Rejection("absent-dimension")
        if not admitted_current or not grant_current or not policy_current:
            raise Rejection("not-current")
        if key in self.consumed:
            raise Rejection("already-consumed")
        if one_shot:
            self.consumed.add(key)
        return digest(["admission", key, one_shot])

    def activate(self, run, source_phase, target_phase, allowed):
        if not run or not source_phase or not target_phase or allowed is None:
            raise Rejection("absent-dimension")
        if (source_phase, target_phase) not in allowed:
            raise Rejection("activation-not-allowed")
        return digest(["activate", run, source_phase, target_phase])

    def context_opaque(self, content_present, claims_authority):
        if None in (content_present, claims_authority):
            raise Rejection("absent-dimension")
        if content_present and claims_authority:
            raise Rejection("content-not-authority")
        return True

    def derived_context(self, exact_source_cut, current):
        if not exact_source_cut or current is None:
            raise Rejection("absent-dimension")
        if not current:
            raise Rejection("derived-context-not-current")
        return digest(["derived", exact_source_cut])
