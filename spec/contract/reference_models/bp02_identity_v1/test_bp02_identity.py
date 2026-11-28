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
    port_a = p.port("port-1", "ns-a")
    port_b = p.port("port-1", "ns-b")
    assert port_a != port_b and len(port_a) == 64
    assert p.revision(port_a, "r1") != p.revision(port_b, "r1")
    expect("revision-embeds-profile", p.revision, port_a, "r1", "profile-1")
    assert len(p.profile("profile-1", p.revision(port_a, "r1"))) == 64


@case
def profile_set_explicit():
    p = IdentityScope()
    assert p.profile_set(["p1", "p2"], True) == ["p1", "p2"]
    expect("profile-set-not-explicit", p.profile_set, ["p1"], False)
    expect("profile-set-duplicate", p.profile_set, ["p1", "p1"], True)
    expect("profile-set-not-exact", p.profile_set, ["latest"], True)


@case
def checkpoint_current():
    p = IdentityScope()
    assert p.checkpoint(True) is True
    expect("checkpoint-not-current", p.checkpoint, False)
    expect("absent-dimension", p.checkpoint, "yes")


@case
def absent_dimensions():
    p = IdentityScope()
    expect("absent-dimension", p.port, None, "ns")
    expect("absent-dimension", p.revision, None, "r1")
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
