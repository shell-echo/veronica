#!/usr/bin/env python3
"""CT398 bp01 WorkspaceWriterAssignment limited C3 reference model."""
import hashlib
import json

FIELD_NAMES = ("work_order", "agent_run", "ownership_generation", "execution_revision", "actor")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Assignment:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.current = {}
        self.history = {}

    def claim(self, key, expected_absence, assignment_generation, fields):
        if not key or expected_absence is None or assignment_generation is None:
            raise Rejection("absent-dimension")
        if not isinstance(fields, dict):
            raise Rejection("absent-dimension")
        for name in FIELD_NAMES:
            if not fields.get(name):
                raise Rejection("field-missing")
        if key in self.current:
            raise Rejection("already-assigned")
        if not expected_absence:
            raise Rejection("expected-absence-required")
        identity = digest(["assignment", key, fields])
        self.current[key] = (assignment_generation, identity, dict(fields))
        self.history.setdefault(key, []).append((assignment_generation, "assigned", identity))
        return identity

    def advance(self, key, observed_generation, expected_generation):
        if not key or observed_generation is None or expected_generation is None:
            raise Rejection("absent-dimension")
        entry = self.current.get(key)
        if entry is None:
            raise Rejection("no-current-assignment")
        generation, identity, fields = entry
        if observed_generation != expected_generation or generation != expected_generation:
            raise Rejection("stale-generation")
        new_generation = expected_generation + 1
        self.current[key] = (new_generation, identity, fields)
        self.history[key].append((new_generation, "advanced", identity))
        return digest(["generation", key, new_generation, identity])

    def history_immutable(self, key):
        entry = self.history.get(key)
        if not key or entry is None:
            raise Rejection("absent-dimension")
        return tuple(entry)
