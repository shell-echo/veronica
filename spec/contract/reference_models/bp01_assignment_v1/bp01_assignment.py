#!/usr/bin/env python3
"""CT398 bp01 WorkspaceWriterAssignment limited C3 reference model."""
import hashlib
import json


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

    def claim(self, key, expected_absence, current_generation):
        if not key or expected_absence is None or current_generation is None:
            raise Rejection("absent-dimension")
        if key in self.current:
            raise Rejection("already-assigned")
        if not expected_absence:
            raise Rejection("expected-absence-required")
        self.current[key] = current_generation
        self.history.setdefault(key, []).append((current_generation, "assigned"))
        return digest(["assignment", key, current_generation])

    def advance(self, key, observed_generation, expected_generation):
        if not key or observed_generation is None or expected_generation is None:
            raise Rejection("absent-dimension")
        if key not in self.current:
            raise Rejection("no-current-assignment")
        if observed_generation != expected_generation or self.current[key] != expected_generation:
            raise Rejection("stale-generation")
        self.current[key] = expected_generation + 1
        self.history[key].append((expected_generation + 1, "advanced"))
        return digest(["generation", key, expected_generation + 1])

    def history_immutable(self, key):
        if not key or key not in self.history:
            raise Rejection("absent-dimension")
        return tuple(self.history[key])

    def fields(self, work_order, agent_run, generation, execution_revision, actor):
        for value in (work_order, agent_run, generation, execution_revision, actor):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["fields", work_order, agent_run, generation, execution_revision, actor])
