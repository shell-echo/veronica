#!/usr/bin/env python3
"""CT387 bp02 artifact/transformation/skill-content limited C3 reference model."""
import hashlib
import json

REQUIRED = ("artifact_identity", "content_digest", "content_length", "source_lineage",
            "creation_decision")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class ArtifactBinding:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.revisions = {}

    def identity(self, artifact_identity, recycled, object_path=None, storage_key=None):
        if not artifact_identity or recycled is None:
            raise Rejection("absent-dimension")
        if object_path or storage_key:
            raise Rejection("path-key-not-artifact-identity")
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
        for name in REQUIRED:
            if bindings.get(name) is None or bindings.get(name) == "":
                raise Rejection("binding-missing")
        length = bindings.get("content_length")
        if not isinstance(length, int) or isinstance(length, bool) or length < 0:
            raise Rejection("invalid-content-length")
        if not (bindings.get("producer_operation") or bindings.get("source_reference")):
            raise Rejection("producer-or-source-required")
        return digest(["artifact-binding", [bindings[n] for n in sorted(bindings)]])

    def fail_closed(self, object_path, storage_key):
        if None in (object_path, storage_key):
            raise Rejection("absent-dimension")
        if object_path or storage_key:
            raise Rejection("path-key-not-artifact-identity")
        return True
