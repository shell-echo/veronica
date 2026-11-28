#!/usr/bin/env python3
"""CT407 bp01 closure/cancel/resume limited C3 reference model."""
import hashlib
import json

RUN_PHASES = ("ready", "running", "waiting", "suspending", "suspended", "stopping", "closed")
WO_PHASES = ("open", "closing", "closed")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ExecutionClosure:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.roots = {}

    def closure(self, descendants_quiescent, pending_effects, closed):
        if None in (descendants_quiescent, pending_effects, closed):
            raise Rejection("absent-dimension")
        if not closed:
            raise Rejection("not-closing")
        if not descendants_quiescent:
            raise Rejection("descendants-not-quiescent")
        if pending_effects:
            raise Rejection("pending-effects")
        return True

    def local_transaction(self, work_order, run, commit):
        for value in (work_order, run):
            if not value:
                raise Rejection("absent-dimension")
        if commit is None:
            raise Rejection("absent-dimension")
        if not commit:
            raise Rejection("transaction-not-committed")
        return digest(["txn", work_order, run])

    def request_cancel(self, source_phase, target_phase):
        if source_phase not in WO_PHASES or target_phase not in WO_PHASES:
            raise Rejection("absent-dimension")
        if source_phase == "closed":
            raise Rejection("closed-absorbing")
        if target_phase != "closing":
            raise Rejection("cancel-edge-not-allowed")
        return digest(["cancel", source_phase, target_phase])

    def unique_root(self, root_identity):
        if not root_identity:
            raise Rejection("absent-dimension")
        if root_identity in self.roots:
            raise Rejection("root-already-exists")
        self.roots[root_identity] = True
        return digest(["root", root_identity])

    def resume(self, run, source_phase, ancestor_closed):
        if not run or source_phase not in RUN_PHASES or ancestor_closed is None:
            raise Rejection("absent-dimension")
        if ancestor_closed:
            raise Rejection("ancestor-closed")
        if source_phase != "suspended":
            raise Rejection("resume-edge-not-allowed")
        return digest(["resume", run, source_phase])

    def cleanup_boundary(self, cleanup_done, mutable_writes):
        if None in (cleanup_done, mutable_writes):
            raise Rejection("absent-dimension")
        if not cleanup_done and mutable_writes:
            raise Rejection("cleanup-not-done")
        return True
