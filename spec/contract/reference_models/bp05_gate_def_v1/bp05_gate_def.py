#!/usr/bin/env python3
"""CT425 bp05 gate-definitions/execution/independence limited C3 reference model."""
import hashlib
import json

GATES = (
    "kernel_baseline", "extension_qualification", "application_dependency_lock",
    "application_baseline", "platform_integration", "deployment", "evaluation",
)


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class GateDefinition:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def definition(self, gate, dependencies):
        if gate not in GATES or dependencies is None:
            raise Rejection("absent-dimension")
        if gate in dependencies:
            raise Rejection("self-dependency")
        unknown = set(dependencies) - set(GATES)
        if unknown:
            raise Rejection("unknown-dependency")
        return digest(["definition", gate, sorted(dependencies)])

    def execution(self, gate, verdicts, aggregate_used):
        if gate not in GATES or verdicts is None or aggregate_used is None:
            raise Rejection("absent-dimension")
        if not verdicts:
            raise Rejection("no-verdicts")
        if aggregate_used:
            raise Rejection("aggregate-not-execution")
        return digest(["execution", gate, sorted(verdicts)])

    def independence(self, branches):
        if not branches:
            raise Rejection("absent-dimension")
        if len(set(branches)) != len(branches):
            raise Rejection("branches-not-independent")
        return digest(["independence", sorted(branches)])
