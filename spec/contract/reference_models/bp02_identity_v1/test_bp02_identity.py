#!/usr/bin/env python3
"""CT388 reference-model tests. Run: python3 test_bp02_identity.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp02_identity import IdentityScope, Rejection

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


@case
def port_revision_profile():
    p = IdentityScope()
    assert len(p.port("port-1", "bp02")) == 64
    assert len(p.revision("port-1", "r1", None)) == 64
    expect("revision-embeds-profile", p.revision, "port-1", "r1", "profile-1")
    assert len(p.profile("profile-1", "r1")) == 64


@case
def profile_set_explicit():
    p = IdentityScope()
    assert p.profile_set(["p1", "p2"], True) == ["p1", "p2"]
    expect("profile-set-not-explicit", p.profile_set, ["p1"], False)
    expect("profile-set-duplicate", p.profile_set, ["p1", "p1"], True)


@case
def checkpoint_current():
    p = IdentityScope()
    assert p.checkpoint(True) is True
    expect("checkpoint-not-current", p.checkpoint, False)


@case
def absent_dimensions():
    p = IdentityScope()
    expect("absent-dimension", p.port, None, "bp02")
    expect("absent-dimension", p.revision, "p", None, None)
    expect("absent-dimension", p.profile, "p", None)
    expect("absent-dimension", p.checkpoint, None)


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
