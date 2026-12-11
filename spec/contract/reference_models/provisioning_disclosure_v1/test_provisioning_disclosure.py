#!/usr/bin/env python3
"""CT370 reference-model tests. Run: python3 test_provisioning_disclosure.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provisioning_disclosure import DIMS, DisclosureGate, Rejection

CASES = []


def case(fn):
    CASES.append(fn)
    return fn


def req(**over):
    out = {d: d + "-v1" for d in DIMS}
    out.update(over)
    return out


def new():
    g = DisclosureGate()
    for d in DIMS:
        g.permit_policy(d, d + "-v1")
        g.permit_source(d, d + "-v1")
    return g


def expect(code, fn, *a, **k):
    try:
        fn(*a, **k)
    except Rejection as e:
        assert str(e) == code, (str(e), code)
        return
    raise AssertionError("accepted: " + code)


@case
def normal_9_dimensions():
    g = new()
    assert len(g.check(req())) == 64


@case
def incomplete_dimensions():
    r = req(); del r["purpose"]
    expect("incomplete-dimensions", new().check, r)


@case
def unknown_dimension_permit():
    expect("unknown-dimension", DisclosureGate().permit_policy, "unknown", "v")


@case
def missing_policy_dimension_unknown():
    g = new(); del g.policy["purpose"]
    expect("unknown-dimension", g.check, req())


@case
def source_mismatch_rejected():
    r = req(purpose="other")
    expect("disclosure-mismatch", new().check, r)


@case
def wildcard_not_accepted():
    g = new(); g.policy["reader"] = "*"
    expect("disclosure-mismatch", g.check, req())


@case
def a_needs_no_new_handling():
    g = new()
    assert g.a_read(True, False) is True
    expect("a-new-handling", g.a_read, True, True)


@case
def a_requires_oad():
    expect("unknown-oad", new().a_read, False, False)


@case
def b_requires_handling_and_own_cut():
    g = new()
    assert g.b_read(True, True) is True
    expect("b-missing-control", g.b_read, True, False)
    expect("b-missing-control", g.b_read, False, True)


@case
def drift_stops_payload():
    expect("current-drift", new().drift, "c1", "c2")
    assert new().drift("c1", "c1") is True


@case
def policy_only_mismatch_rejected():
    g = new(); g.policy["purpose"] = "other"
    expect("disclosure-mismatch", g.check, req())


@case
def source_only_mismatch_rejected():
    g = new(); g.source["purpose"] = "other"
    expect("disclosure-mismatch", g.check, req())


@case
def missing_source_dimension_unknown():
    g = new(); del g.source["purpose"]
    expect("unknown-dimension", g.check, req())


@case
def extra_dimension_rejected():
    r = req(); r["extra"] = "v"
    expect("incomplete-dimensions", new().check, r)


@case
def policy_conflict_rejected():
    g = new()
    expect("policy-conflict", g.permit_policy, "purpose", "other")


@case
def source_conflict_rejected():
    g = new()
    expect("source-conflict", g.permit_source, "purpose", "other")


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
