#!/usr/bin/env python3
"""CT394 bp00 admission-matrix limited C3 reference model."""
import hashlib
import json

CLASSES = ("kernel_core", "platform_governance", "post_freeze", "adapter_private_or_removed")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class AdmissionMatrix:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        self.classes = {}

    def classify(self, concept, admission_class):
        if not concept or admission_class is None:
            raise Rejection("absent-dimension")
        if admission_class not in CLASSES:
            raise Rejection("unknown-class")
        if concept in self.classes and self.classes[concept] != admission_class:
            raise Rejection("class-mutually-exclusive")
        self.classes[concept] = admission_class
        return digest(["admission", concept, admission_class])

    def move_requires_adr(self, old_class, new_class, adr_ref, adr_owner):
        if old_class not in CLASSES or new_class not in CLASSES:
            raise Rejection("absent-dimension")
        if old_class != new_class:
            if not adr_ref or adr_owner != "BP00":
                raise Rejection("cross-class-move-requires-bp00-adr")
        return True

    def consumers(self, consumers):
        if consumers is None:
            raise Rejection("absent-dimension")
        return digest(["consumers", sorted(consumers)])

    def writers_not_merged(self, authorities, writer):
        if not authorities or not writer:
            raise Rejection("absent-dimension")
        if len(set(authorities)) > 1 and writer in ("platform", "merged"):
            raise Rejection("writers-merged")
        return True

    def evidence_only(self, schemas_frozen):
        if schemas_frozen is None:
            raise Rejection("absent-dimension")
        if schemas_frozen:
            raise Rejection("schemas-not-frozen-here")
        return True
