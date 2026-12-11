#!/usr/bin/env python3
"""CT390 bp00 information-layers/eligibility limited C3 reference model."""
import hashlib
import json

LAYERS = ("authoritative_state", "audit", "recording", "telemetry")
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
        if layer == "telemetry" and sole_authority:
            raise Rejection("telemetry-not-authoritative")
        if not sole_authority and layer == "authoritative_state":
            raise Rejection("layer-not-authority")
        if rebuildable and layer == "authoritative_state":
            raise Rejection("authoritative-not-rebuildable")
        return digest(["layer", layer])

    def checkpoint(self, checkpoint, inputs_current):
        if checkpoint not in CHECKPOINTS or inputs_current is None:
            raise Rejection("absent-dimension")
        if not inputs_current:
            raise Rejection("inputs-not-current")
        return digest(["checkpoint", checkpoint])

    def no_grant(self, checkpoint, grants_downstream):
        if checkpoint not in CHECKPOINTS or grants_downstream is None:
            raise Rejection("absent-dimension")
        if grants_downstream:
            raise Rejection("checkpoint-cannot-grant")
        return True

    def fail_closed(self, unknown_mapping, metadata_mismatch, rule_conflict, unknown_profile,
                    provider_not_applicable):
        if None in (unknown_mapping, metadata_mismatch, rule_conflict, unknown_profile,
                    provider_not_applicable):
            raise Rejection("absent-dimension")
        if unknown_mapping or metadata_mismatch or rule_conflict or unknown_profile or provider_not_applicable:
            raise Rejection("fail-closed")
        return True
