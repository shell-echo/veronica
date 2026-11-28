#!/usr/bin/env python3
"""CT409 bp01 output source/workspace/convergence limited C3 reference model."""
import hashlib
import json

SOURCES = ("invocation", "callback", "artifact_revision")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class OutputSource:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.roots = {}

    def output(self, source, observed, authorizes):
        if source not in SOURCES or observed is None or authorizes is None:
            raise Rejection("absent-dimension")
        if authorizes:
            raise Rejection("observation-not-authority")
        return digest(["output", source])

    def writer_assignment(self, work_order, agent_run, generation, actor):
        for value in (work_order, agent_run, generation, actor):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["assignment", work_order, agent_run, generation, actor])

    def restriction(self, restriction_kind, new_admission):
        if restriction_kind not in ("context_revoke", "bp04_lease", "execution_no_new_work"):
            raise Rejection("absent-dimension")
        if new_admission is None:
            raise Rejection("absent-dimension")
        if new_admission:
            raise Rejection("restriction-blocks-new-admission")
        return True

    def live_write(self, producer_verified, protected):
        if None in (producer_verified, protected):
            raise Rejection("absent-dimension")
        if protected and not producer_verified:
            raise Rejection("producer-not-verified")
        return digest(["live", producer_verified])

    def create_root(self, admission, root):
        if not admission or not root:
            raise Rejection("absent-dimension")
        if admission in self.roots:
            raise Rejection("root-already-exists")
        self.roots[admission] = root
        return digest(["root", admission, root])

    def convergence(self, pure, pending_effects):
        if None in (pure, pending_effects):
            raise Rejection("absent-dimension")
        if not pure:
            raise Rejection("not-pure")
        if pending_effects:
            raise Rejection("pending-effects")
        return True

    def source_cut(self, cut, current):
        if not cut or current is None:
            raise Rejection("absent-dimension")
        if not current:
            raise Rejection("cut-not-current")
        return digest(["cut", cut])
