#!/usr/bin/env python3
"""CT394 bp00 admission-matrix limited C3 reference model."""
import hashlib
import json

CLASSES = ("kernel_core", "platform_governance", "post_freeze", "adapter_private")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class AdmissionMatrix:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def classify(self, concept, admission_class):
        if not concept or admission_class is None:
            raise Rejection("absent-dimension")
        if admission_class not in CLASSES:
            raise Rejection("unknown-class")
        return digest(["admission", concept, admission_class])

    def move_requires_adr(self, old_class, new_class, has_adr):
        if old_class not in CLASSES or new_class not in CLASSES or has_adr is None:
            raise Rejection("absent-dimension")
        if old_class != new_class and not has_adr:
            raise Rejection("cross-class-move-requires-adr")
        return True

    def consumers(self, consumers):
        if consumers is None:
            raise Rejection("absent-dimension")
        if not consumers:
            raise Rejection("consumers-required")
        return digest(["consumers", sorted(consumers)])

    def writers_not_merged(self, writers):
        if writers is None:
            raise Rejection("absent-dimension")
        if not writers or len(set(writers)) != len(writers):
            raise Rejection("writers-merged")
        return True

    def evidence_only(self, schemas_frozen):
        if schemas_frozen is None:
            raise Rejection("absent-dimension")
        if schemas_frozen:
            raise Rejection("schemas-not-frozen-here")
        return True
