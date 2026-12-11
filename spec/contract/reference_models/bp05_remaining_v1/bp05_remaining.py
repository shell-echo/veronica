#!/usr/bin/env python3
"""CT426 bp05 remaining cleanup/freeze-input/workspace/compatibility/runtime limited C3 model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Bp05Remaining:
    """Shape-only fixtures, not derived from Blueprint: no real source/current, storage or runtime.

    The four predicates are convenience premises (terminal/current/compatible/observable), not
    authority semantics; the phases they touch are recorded as out with no parent binding.
    """

    def __init__(self):
        pass

    def cleanup(self, cleanup_scope, terminal, evidence):
        if not cleanup_scope or None in (terminal, evidence):
            raise Rejection("absent-dimension")
        if not terminal:
            raise Rejection("cleanup-not-terminal")
        if not evidence:
            raise Rejection("cleanup-needs-evidence")
        return digest(["cleanup", cleanup_scope])

    def freeze_input(self, predecessor_current, passed, evidence):
        if None in (predecessor_current, passed, evidence):
            raise Rejection("absent-dimension")
        if not predecessor_current or not passed or not evidence:
            raise Rejection("freeze-input-invalid")
        return digest(["freeze-input", predecessor_current])

    def workspace(self, workspace, branch, compatibility):
        if not workspace or not branch or compatibility is None:
            raise Rejection("absent-dimension")
        if not compatibility:
            raise Rejection("workspace-incompatible")
        return digest(["workspace", workspace, branch])

    def runtime(self, runtime_profile, current, observable):
        if not runtime_profile or None in (current, observable):
            raise Rejection("absent-dimension")
        if not current:
            raise Rejection("runtime-not-current")
        if not observable:
            raise Rejection("runtime-not-observable")
        return digest(["runtime", runtime_profile])
