#!/usr/bin/env python3
"""CT369 r33 prior-inputs/provision-evaluate limited C3 reference model."""
import hashlib
import json

LINEAGE = "Lineage"
KINDS = ("actor", "namespace", "parent")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class PriorInputs:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.priors = {}
        self.evaluations = []

    def provide(self, kind, name, lineage_current, source):
        if lineage_current is None:
            raise Rejection("unknown-current")
        if source != LINEAGE:
            raise Rejection("not-lineage-source")
        if kind not in KINDS:
            raise Rejection("unknown-kind")
        key = (kind, name)
        if key in self.priors:
            if self.priors[key] != lineage_current:
                raise Rejection("prior-conflict")
            return
        self.priors[key] = lineage_current

    def evaluate(self, actor, producer, namespace, parent, producer_authorized, currents, roots_present):
        if not roots_present:
            raise Rejection("unknown-roots")
        for kind, name in (("actor", actor), ("namespace", namespace), ("parent", parent)):
            if (kind, name) not in self.priors:
                raise Rejection("unknown-roots")
            if currents.get(kind) is None:
                raise Rejection("unknown-current")
            if self.priors[(kind, name)] != currents.get(kind):
                raise Rejection("stale-prior")
        if not producer_authorized:
            raise Rejection("producer-unauthorized")
        if producer == actor:
            raise Rejection("self-supply")
        d = digest(["evaluation", actor, producer, namespace, parent,
                    [currents.get(k) for k in KINDS]])
        self.evaluations.append(d)
        return d
