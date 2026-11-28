#!/usr/bin/env python3
"""CT390 bp00 information-layers/eligibility limited C3 reference model."""
import hashlib
import json

LAYERS = ("logical", "audit", "replay", "observability")
CHECKPOINTS = ("discover", "resolve", "dispatch")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class LayerCheckpoint:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def layer(self, layer, sole_authority, rebuildable):
        if layer not in LAYERS or sole_authority is None or rebuildable is None:
            raise Rejection("absent-dimension")
        if not sole_authority:
            raise Rejection("layer-not-authority")
        if rebuildable:
            raise Rejection("layer-not-rebuildable")
        return digest(["layer", layer])

    def checkpoint(self, checkpoint, inputs_current):
        if checkpoint not in CHECKPOINTS or inputs_current is None:
            raise Rejection("absent-dimension")
        if not inputs_current:
            raise Rejection("inputs-not-current")
        return digest(["checkpoint", checkpoint])

    def no_grant(self, grants_downstream):
        if grants_downstream is None:
            raise Rejection("absent-dimension")
        if grants_downstream:
            raise Rejection("checkpoint-cannot-grant")
        return True

    def fail_closed(self, unknown_mapping, metadata_mismatch, rule_conflict):
        if None in (unknown_mapping, metadata_mismatch, rule_conflict):
            raise Rejection("absent-dimension")
        if unknown_mapping or metadata_mismatch or rule_conflict:
            raise Rejection("fail-closed")
        return True
