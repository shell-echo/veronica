#!/usr/bin/env python3
"""CT412 bp04 event append/read/operability limited C3 reference model."""
import hashlib
import json


class Rejection(Exception):
    """A single exact condition failed; no positive result is inferred."""


def digest(parts):
    raw = json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class EventAppend:
    """Reference model only: no real source/current, storage, fencing or runtime."""

    def __init__(self):
        pass

    def append(self, source_fact, creates_source_state):
        if not source_fact or creates_source_state is None:
            raise Rejection("absent-dimension")
        if creates_source_state:
            raise Rejection("event-cannot-create-source-state")
        return digest(["append", source_fact])

    def envelope(self, sequence, cursor, gap):
        if sequence is None or cursor is None or gap is None:
            raise Rejection("absent-dimension")
        if sequence < 1 or cursor < 0:
            raise Rejection("invalid-sequence")
        return digest(["envelope", sequence, cursor, gap])

    def pre_read(self, declared_cut, current_cut, guessed):
        if declared_cut is None or current_cut is None or guessed is None:
            raise Rejection("absent-dimension")
        if guessed:
            raise Rejection("guessed-cut-not-authority")
        if declared_cut > current_cut:
            raise Rejection("declared-cut-beyond-head")
        return digest(["pre-read", declared_cut, current_cut])

    def post_read(self, returned_cursor, expected_cursor):
        if returned_cursor is None or expected_cursor is None:
            raise Rejection("absent-dimension")
        if returned_cursor < expected_cursor:
            raise Rejection("cursor-regression")
        return digest(["post-read", returned_cursor])

    def operability(self, authority_operable, claims_operable):
        if None in (authority_operable, claims_operable):
            raise Rejection("absent-dimension")
        if claims_operable and not authority_operable:
            raise Rejection("operability-not-authority")
        if not authority_operable:
            raise Rejection("authority-not-operable")
        return True
