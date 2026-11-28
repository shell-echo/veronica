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
    return {n: n + "-v1" for n in ("artifact_identity", "content_digest", "content_length",
                                   "declared_representation", "observed_representation",
                                   "source_lineage", "producer_operation", "creation_decision")}


@case
def identity_non_recycled():
    p = ArtifactBinding()
    assert len(p.identity("artifact-1", False)) == 64
    expect("identity-recycled", p.identity, "artifact-1", True)


@case
def revision_immutable():
    p = ArtifactBinding()
    assert len(p.revision("artifact-1", "r1", "d1")) == 64
    assert len(p.revision("artifact-1", "r1", "d1")) == 64
    expect("revision-not-immutable", p.revision, "artifact-1", "r1", "d2")


@case
def bind_all_fields():
    p = ArtifactBinding()
    assert len(p.bind(bindings())) == 64
    b = bindings(); del b["source_lineage"]
    expect("binding-missing", p.bind, b)


@case
def path_key_not_identity():
    p = ArtifactBinding()
    assert p.fail_closed(False, False) is True
    expect("path-key-not-artifact-identity", p.fail_closed, True, False)
    expect("path-key-not-artifact-identity", p.fail_closed, False, True)


@case
def absent_dimensions():
    p = ArtifactBinding()
    expect("absent-dimension", p.identity, None, False)
    expect("absent-dimension", p.revision, "a", None, "d")
    expect("absent-dimension", p.fail_closed, None, False)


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
