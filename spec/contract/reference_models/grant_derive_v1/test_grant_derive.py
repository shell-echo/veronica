#!/usr/bin/env python3
"""CT379 reference-model tests. Run: python3 test_grant_derive.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grant_derive import GrantDerive, Rejection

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


def derive(p, **over):
    args = dict(parent_current=True, self_current=True, kind="grant", namespace="bp03",
                identity="g1", revision="r1", payload_digest="d1", source_verified=True)
    args.update(over)
    return p.derive(**args)


@case
def normal_derive():
    p = GrantDerive()
    assert len(derive(p)) == 64
    assert derive(p) == derive(p)


@case
def absent_or_unknown_kind():
    expect("absent-dimension", derive, GrantDerive(), kind=None)
    expect("unknown-kind", derive, GrantDerive(), kind="other")


@case
def parent_or_source_or_self_stale():
    expect("parent-or-source-not-current", derive, GrantDerive(), parent_current=False)
    expect("parent-or-source-not-current", derive, GrantDerive(), source_verified=False)
    expect("self-not-current", derive, GrantDerive(), self_current=False)


@case
def self_ref_incomplete():
    expect("self-ref-incomplete", derive, GrantDerive(), identity="")
    expect("self-ref-incomplete", derive, GrantDerive(), revision="")


@case
def second_current_head_rejected():
    p = GrantDerive()
    derive(p)
    expect("second-current-head", derive, p, payload_digest="d2")


@case
def claim_expected_absence_and_slot_occupancy():
    p = GrantDerive()
    assert p.claim("g1", "s1", True) is True
    assert p.claim("g1", "s1", True) is True
    expect("slot-occupied", p.claim, "g2", "s1", True)
    expect("identity-already-claimed", p.claim, "g1", "s2", True)
    expect("slot-not-absent", p.claim, "g1", "s1", False)


@case
def successor_predecessor_match():
    p = GrantDerive()
    assert p.successor("g1", "r1", "d1", "g1", "r1", "d1") is True
    expect("predecessor-mismatch", p.successor, "g1", "r1", "d1", "g1", "r2", "d1")


@case
def no_second_head_and_bounds():
    p = GrantDerive()
    assert p.no_second_head(False, False, False) is True
    expect("second-current-head", p.no_second_head, True, False, False)
    expect("second-current-head", p.no_second_head, False, True, False)
    expect("second-current-head", p.no_second_head, False, False, True)
    assert p.bounds({"wo"}, {"wo", "run"}, {"wo"}) is True
    expect("bounds-widened", p.bounds, {"run"}, {"wo"}, {"wo", "run"})


@case
def derivation_has_no_side_effect():
    p = GrantDerive()
    assert p.no_side_effects(False, False, False, False, False) is True
    expect("derivation-has-side-effect", p.no_side_effects, True, False, False, False, False)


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
