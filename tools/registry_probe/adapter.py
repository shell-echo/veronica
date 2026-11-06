"""Fixed historical registry records, not a current authorization decision.

Only stdlib is imported during preparation. There is no real-input command line.
The private profile argument is for independently constructed fixture tests;
the public entry always loads the single repository input lock.
"""
from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

MAX_RECORD = 16384
MAX_DEPTH = 8
MAX_NODES = 512
MAX_STRING = 8192


class InputRejected(ValueError):
    pass


class ExecutionBlocked(RuntimeError):
    pass


def require_execution_admission():
    """This slice has no SDK execution admission or command/env unlock.

    Changing this stop requires a new reviewed plan and proven OS prerequisites.
    It is a workflow stop in trusted repository code, not a Python security boundary.
    """
    raise ExecutionBlocked("SDK/registry execution remains closed: OS admission incomplete")


def require(condition, message):
    if not condition:
        raise InputRejected(message)


@dataclass(frozen=True)
class _Profile:
    mode: str
    name: str
    version: str
    integrity: str
    tarball: str
    keyid: str
    key_sha256: str
    reference_utc: str
    metadata_size: int
    metadata_sha256: str
    keys_size: int
    keys_sha256: str
    signature_count: int


@dataclass(frozen=True)
class Prepared:
    message: bytes
    key_der: bytes
    keyid: str
    signatures: tuple[bytes, ...]
    reference_utc: str


def _utc(value):
    require(type(value) is str and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z", value),
        "explicit UTC timestamp required")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise InputRejected("invalid UTC timestamp") from exc


def _strict_json(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_RECORD, "record byte limit")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise InputRejected("invalid UTF8") from exc
    # Depth/transport guard only: all JSON syntax is still parsed by json.
    depth = 0
    quoted = False
    escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            require(depth <= MAX_DEPTH, "JSON depth limit")
        elif char in "]}":
            depth -= 1
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def integer(value):
        require(len(value.lstrip("-")) <= 20, "integer length limit")
        return int(value)
    def invalid_constant(value):
        raise InputRejected("nonfinite JSON number")
    try:
        obj = json.loads(text, object_pairs_hook=pairs, parse_int=integer,
                         parse_constant=invalid_constant)
    except (ValueError, RecursionError) as exc:
        raise InputRejected("invalid strict JSON: " + str(exc)) from exc
    pending = [obj]
    count = 0
    while pending:
        value = pending.pop()
        count += 1
        require(count <= MAX_NODES, "JSON node limit")
        if type(value) is dict:
            pending.extend(value.keys())
            pending.extend(value.values())
        elif type(value) is list:
            pending.extend(value)
        elif type(value) is str:
            try:
                require(len(value.encode("utf-8")) <= MAX_STRING, "JSON string limit")
            except UnicodeError as exc:
                raise InputRejected("unpaired Unicode surrogate") from exc
        elif type(value) is float:
            require(math.isfinite(value), "nonfinite JSON number")
    return obj


def _record(raw, size, digest):
    require(type(size) is int and 0 < size <= MAX_RECORD, "trusted record size")
    require(type(digest) is str and re.fullmatch(r"[0-9a-f]{64}", digest),
            "trusted record digest")
    require(type(raw) is bytes and len(raw) == size, "fixed record length mismatch")
    require(hashlib.sha256(raw).hexdigest() == digest, "fixed record digest mismatch")
    return _strict_json(raw)


def _shape(value, required, optional=()):
    require(type(value) is dict, "JSON object required")
    require(set(required) <= set(value) <= set(required) | set(optional),
            "missing or unexpected object field")


def _b64(value, low, high):
    require(type(value) is str and 0 < len(value) <= 512, "base64 transport limit")
    try:
        encoded = value.encode("ascii", errors="strict")
        decoded = base64.b64decode(encoded, validate=True)
    except (UnicodeError, binascii.Error, ValueError) as exc:
        raise InputRejected("invalid canonical base64") from exc
    require(base64.b64encode(decoded) == encoded, "noncanonical base64")
    require(low <= len(decoded) <= high, "decoded byte limit")
    return decoded


def load_fixed_profile():
    obj = _strict_json(Path(__file__).with_name("inputs.lock").read_bytes())
    require(type(obj) is dict and set(obj) == {"profile", "provenance"}, "input lock shape")
    require(type(obj["profile"]) is dict
            and set(obj["profile"]) == set(_Profile.__dataclass_fields__),
            "fixed profile shape")
    return _Profile(**obj["profile"])


def _prepare(metadata_raw, keys_raw, profile):
    require(type(profile) is _Profile and profile.mode == "historical-record",
            "only pinned historical mode is supported")
    reference = _utc(profile.reference_utc)
    require(profile.signature_count == 2, "fixed complete signature count required")
    metadata = _record(metadata_raw, profile.metadata_size, profile.metadata_sha256)
    keys = _record(keys_raw, profile.keys_size, profile.keys_sha256)
    require(type(metadata) is dict, "metadata object required")
    require(metadata.get("name") == profile.name
            and metadata.get("version") == profile.version
            and metadata.get("_id") == profile.name + "@" + profile.version,
            "fixed package identity mismatch")
    dist = metadata.get("dist")
    require(type(dist) is dict and dist.get("integrity") == profile.integrity
            and dist.get("tarball") == profile.tarball, "fixed distribution mismatch")
    _shape(keys, {"keys"})
    require(type(keys["keys"]) is list and 0 < len(keys["keys"]) <= 8, "key list limit")
    selected = []
    for key in keys["keys"]:
        _shape(key, {"keyId", "keyUsage", "publicKey"})
        require(type(key["keyId"]) is str and len(key["keyId"]) <= 128,
                "keyid transport")
        require(key["keyUsage"] in ("npm:signatures", "npm:attestations"), "unknown key usage")
        if key["keyId"] == profile.keyid and key["keyUsage"] == "npm:signatures":
            selected.append(key)
    require(len(selected) == 1, "unique selected signature key required")
    public = selected[0]["publicKey"]
    _shape(public, {"rawBytes", "keyDetails", "validFor"})
    require(public["keyDetails"] == "PKIX_ECDSA_P256_SHA_256", "P256 scheme required")
    interval = public["validFor"]
    _shape(interval, {"start"}, {"end"})
    require(_utc(interval["start"]) <= reference, "key not yet valid at reference")
    if "end" in interval:
        require(reference < _utc(interval["end"]), "key expired at reference")
    der = _b64(public["rawBytes"], 91, 91)
    require(hashlib.sha256(der).hexdigest() == profile.key_sha256,
            "independent public key bytes mismatch")
    signatures = dist.get("signatures")
    require(type(signatures) is list and len(signatures) == profile.signature_count,
            "complete nonempty signature collection required")
    decoded = []
    for signature in signatures:
        _shape(signature, {"keyid", "sig"})
        require(signature["keyid"] == profile.keyid, "unknown signature keyid")
        decoded.append(_b64(signature["sig"], 8, 80))
    message = (profile.name + "@" + profile.version + ":" + profile.integrity).encode("utf-8")
    return Prepared(message, der, profile.keyid, tuple(decoded), profile.reference_utc)


def prepare_fixed(metadata_raw, keys_raw):
    """Prepare only the byte-pinned historical records, with no SDK import."""
    return _prepare(metadata_raw, keys_raw, load_fixed_profile())


def _verify(prepared, verify_one):
    require(type(prepared) is Prepared and len(prepared.signatures) == 2,
            "complete prepared collection required")
    for signature in prepared.signatures:
        require(verify_one(prepared.key_der, signature, prepared.message, prepared.keyid) is None,
                "unexpected backend return value")
    return {
        "state": "registry-signatures-valid-under-pinned-key-snapshot",
        "reference_utc": prepared.reference_utc,
        "verified_signature_count": len(prepared.signatures),
        "distinct_key_count": 1,
        "current_authorization": False,
        "signature_time_authenticated": False,
        "archive_reread": False,
        "publisher_or_build_authenticated": False,
    }


def verify_fixed(metadata_raw, keys_raw):
    """Library binding only. Real-record execution remains unadmitted.

    No CLI or current-mode switch is provided. The repository runner only admits
    synthetic fixtures after its OS checks and an independent execution review.
    """
    prepared = prepare_fixed(metadata_raw, keys_raw)
    require_execution_admission()
    from .backend import verify_one
    return _verify(prepared, verify_one)
