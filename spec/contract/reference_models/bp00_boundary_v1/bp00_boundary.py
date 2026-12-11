#!/usr/bin/env python3
"""CT393 bp00 boundary-invariants/failure-convergence limited C3 reference model."""
import hashlib
import json

CONCEPTS = ("authority", "identity", "scope", "eligibility", "authorization", "applicability")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class BoundaryInvariant:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def single_writer(self, fact, writers):
        if not fact or writers is None:
            raise Rejection("absent-dimension")
        if not writers or len(set(writers)) != 1:
            raise Rejection("not-single-writer")
        return True

    def copy_is_not_writer(self, is_copy, writes):
        if None in (is_copy, writes):
            raise Rejection("absent-dimension")
        if is_copy and writes:
            raise Rejection("copy-not-writer")
        return True

    def layers_separate(self, state_writes_current, observation_layer, observation_writes_current):
        if None in (state_writes_current, observation_layer, observation_writes_current):
            raise Rejection("absent-dimension")
        if observation_layer and observation_writes_current:
            raise Rejection("observation-writes-current")
        return state_writes_current

    def concepts_present(self, mapped):
        if not isinstance(mapped, dict):
            raise Rejection("absent-dimension")
        for concept in CONCEPTS:
            if not mapped.get(concept):
                raise Rejection("concept-missing")
        return digest(["concepts", [mapped[c] for c in CONCEPTS]])

    def private_identity_not_control(self, private_only, decides_control):
        if None in (private_only, decides_control):
            raise Rejection("absent-dimension")
        if private_only and decides_control:
            raise Rejection("private-identity-control")
        return True

    def fail_closed_inputs(self, unknown, missing, conflicting, stale, cross_lineage, unresolvable):
        if None in (unknown, missing, conflicting, stale, cross_lineage, unresolvable):
            raise Rejection("absent-dimension")
        if unknown or missing or conflicting or stale or cross_lineage or unresolvable:
            raise Rejection("fail-closed")
        return True

    def no_technology_selection(self, selects_technology, creates_gate):
        if None in (selects_technology, creates_gate):
            raise Rejection("absent-dimension")
        if selects_technology or creates_gate:
            raise Rejection("bp00-not-decision")
        return True
