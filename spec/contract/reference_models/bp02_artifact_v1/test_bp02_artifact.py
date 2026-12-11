#!/usr/bin/env python3
"""CT387 reference-model tests. Run: python3 test_bp02_artifact.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp02_artifact import ArtifactBinding, Rejection

CASES = []


def case(fn):
    CASES.append(fn)
    return fn


def expect(code, fn, *a, **k):
    try:
        fn(*a, **k)
    except Rejection as e:
        assert str(e) == code, (str(e), code)
        return
    raise AssertionError("accepted: " + code)


def bindings():
    return {"artifact_identity": "a1", "content_digest": "d1", "content_length": 10,
            "source_lineage": "l1", "creation_decision": "c1", "producer_operation": "op1"}


@case
def identity_rejects_path_key():
    p = ArtifactBinding()
    assert len(p.identity("artifact-1", False)) == 64
    expect("path-key-not-artifact-identity", p.identity, "artifact-1", False, "s3://b/k", None)
    expect("identity-recycled", p.identity, "artifact-1", True)


@case
def revision_immutable():
    p = ArtifactBinding()
    assert len(p.revision("artifact-1", "r1", "d1")) == 64
    expect("revision-not-immutable", p.revision, "artifact-1", "r1", "d2")


@case
def bind_when_known_and_or():
    p = ArtifactBinding()
    assert len(p.bind(bindings())) == 64
    with_source = dict(bindings()); del with_source["producer_operation"]; with_source["source_reference"] = "s1"
    assert len(p.bind(with_source)) == 64
    expect("producer-or-source-required", p.bind, {k: v for k, v in bindings().items()
                                                    if k != "producer_operation"})
    b = bindings(); del b["content_digest"]
    expect("binding-missing", p.bind, b)
    zero = bindings(); zero["content_length"] = 0
    assert len(p.bind(zero)) == 64
    negative = bindings(); negative["content_length"] = -1
    expect("invalid-content-length", p.bind, negative)
    expect("path-key-not-artifact-identity", p.fail_closed, False, True)
    expect("absent-dimension", p.fail_closed, None, False)


@case
def path_key_not_identity():
    p = ArtifactBinding()
    assert p.fail_closed(False, False) is True
    expect("path-key-not-artifact-identity", p.fail_closed, True, False)


@case
def absent_dimensions():
    p = ArtifactBinding()
    expect("absent-dimension", p.identity, None, False)
    expect("absent-dimension", p.revision, "a", None, "d")
    expect("absent-dimension", p.bind, None)


def main():
    failed = 0
    for fn in CASES:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print("FAIL", fn.__name__, type(e).__name__, e)
        else:
            print("PASS", fn.__name__)
    print("TOTAL", len(CASES), "FAILED", failed)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
