#!/usr/bin/env python3
"""CT387 bp02 artifact/transformation/skill-content limited C3 reference model."""
import hashlib
import json

BINDINGS = ("artifact_identity", "content_digest", "content_length", "declared_representation",
            "observed_representation", "source_lineage", "producer_operation", "creation_decision")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ArtifactBinding:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.revisions = {}

    def identity(self, artifact_identity, recycled):
        if not artifact_identity or recycled is None:
            raise Rejection("absent-dimension")
        if recycled:
            raise Rejection("identity-recycled")
        return digest(["artifact", artifact_identity])

    def revision(self, artifact_identity, revision, content_digest):
        if not artifact_identity or not revision or not content_digest:
            raise Rejection("absent-dimension")
        key = (artifact_identity, revision)
        if key in self.revisions and self.revisions[key] != content_digest:
            raise Rejection("revision-not-immutable")
        self.revisions[key] = content_digest
        return digest(["revision", artifact_identity, revision, content_digest])

    def bind(self, bindings):
        if not isinstance(bindings, dict):
            raise Rejection("absent-dimension")
        for name in BINDINGS:
            if not bindings.get(name):
                raise Rejection("binding-missing")
        return digest(["artifact-binding", [bindings[n] for n in BINDINGS]])

    def fail_closed(self, object_path, storage_key):
        if None in (object_path, storage_key):
            raise Rejection("absent-dimension")
        if object_path or storage_key:
            raise Rejection("path-key-not-artifact-identity")
        return True
