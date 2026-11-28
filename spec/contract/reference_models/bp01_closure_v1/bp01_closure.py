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

    def closure(self, current_phase, descendants_closed, pending_effects, cleanup_done):
        if not current_phase or None in (descendants_closed, pending_effects, cleanup_done):
            raise Rejection("absent-dimension")
        if current_phase != "stopping":
            raise Rejection("not-stopping")
        if not descendants_closed:
            raise Rejection("descendants-not-closed")
        if pending_effects:
            raise Rejection("pending-effects")
        if not cleanup_done:
            raise Rejection("cleanup-not-done")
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

    def unique_root(self, admission, root_identity, replay):
        if not admission or not root_identity or replay is None:
            raise Rejection("absent-dimension")
        prior = self.roots.get(root_identity)
        if prior is not None:
            if replay and prior[0] == admission:
                return prior[1]
            raise Rejection("second-admission")
        result = digest(["root", admission, root_identity])
        self.roots[root_identity] = (admission, result)
        return result

    def resume(self, run, source_phase, work_order_open, reduction_ancestor_started,
               wait_obligation_open):
        if not run or source_phase not in RUN_PHASES:
            raise Rejection("absent-dimension")
        if work_order_open is None or reduction_ancestor_started is None:
            raise Rejection("absent-dimension")
        if not work_order_open:
            raise Rejection("work-order-not-open")
        if reduction_ancestor_started:
            raise Rejection("reduction-ancestor-started")
        if source_phase != "suspended":
            raise Rejection("resume-edge-not-allowed")
        if wait_obligation_open is None:
            raise Rejection("absent-dimension")
        return "waiting" if wait_obligation_open else "ready"

    def retired_allocation(self, mutable_write_attempt):
        if mutable_write_attempt is None:
            raise Rejection("absent-dimension")
        if mutable_write_attempt:
            raise Rejection("retired-not-authorization")
        return True
