#!/usr/bin/env python3
"""CT420 bp05 applicability limited C3 reference model."""
import hashlib
import json

CLASSES = ("required", "not_applicable", "unresolved")


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class Applicability:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def applies(self, requirement, subject, klass, accepted_rule, reason, self_report):
        if not requirement or not subject or klass not in CLASSES:
            raise Rejection("absent-dimension")
        if accepted_rule is None or reason is None or self_report is None:
            raise Rejection("absent-dimension")
        if self_report:
            raise Rejection("self-report-not-authority")
        if klass == "required":
            return digest(["applies", requirement, subject, klass, reason])
        if klass == "not_applicable":
            if not accepted_rule:
                raise Rejection("not-applicable-needs-accepted-rule")
            if not reason:
                raise Rejection("not-applicable-needs-reason")
            return digest(["applies", requirement, subject, klass, accepted_rule, reason])
        return ("unresolved", digest(["applies", requirement, subject, klass, reason]))

    def no_broadening(self, child_class, parent_class, accepted_rule):
        if child_class not in CLASSES or parent_class not in CLASSES or accepted_rule is None:
            raise Rejection("absent-dimension")
        if parent_class == "unresolved":
            raise Rejection("unresolved-parent")
        if child_class == "required" and parent_class == "not_applicable":
            if not accepted_rule:
                raise Rejection("cannot-broaden-without-rule")
        return True
