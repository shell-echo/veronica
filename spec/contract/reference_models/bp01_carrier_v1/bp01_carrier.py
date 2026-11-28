#!/usr/bin/env python3
"""CT402 bp01 context/derived/immutable revision/transition decision limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ContextCarrier:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def content_not_authority(self, source_kind, claims_final_control, claims_operation_authorization):
        if not source_kind or claims_final_control is None or claims_operation_authorization is None:
            raise Rejection("absent-dimension")
        if claims_final_control or claims_operation_authorization:
            raise Rejection("content-not-authority")
        return digest(["content", source_kind])

    def derived(self, lineage, omissions, uncertainty, transform_reason, depth, covers_sources):
        for value in (lineage, omissions, uncertainty, transform_reason, depth):
            if not value:
                raise Rejection("absent-dimension")
        if not isinstance(covers_sources, bool):
            raise Rejection("absent-dimension")
        if covers_sources:
            raise Rejection("derived-must-not-cover-sources")
        return digest(["derived", lineage, omissions, uncertainty, transform_reason, depth])

    def execution_revision(self, work_order, topology, lineage, phase):
        for value in (work_order, topology, lineage, phase):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["revision", work_order, topology, lineage, phase])

    def transition_decision(self, operation, actor, work_order_target, run_target):
        for value in (operation, actor, work_order_target, run_target):
            if not value:
                raise Rejection("absent-dimension")
        return digest(["decision", operation, actor, work_order_target, run_target])
