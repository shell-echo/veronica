#!/usr/bin/env python3
"""CT408 reference-model tests. Run: python3 test_bp01_state.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_state import StateRecord, Rejection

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
def record_edges():
    p = StateRecord()
    assert len(p.record("record-progress", "running", "running", {("running", "running")})) == 64
    expect("record-edge-not-allowed", p.record, "record-drain", "running", "waiting",
           {("running", "running")})
    expect("closed-absorbing", p.record, "resume", "closed", "ready", {("closed", "ready")})


@case
def final_outcome():
    p = StateRecord()
    assert p.final_outcome(True, "failed") is True
    expect("closed-requires-outcome", p.final_outcome, True, "unresolved")
    expect("non-closed-has-no-outcome", p.final_outcome, False, "failed")


@case
def generations():
    p = StateRecord()
    assert len(p.generations(1, 2)) == 64
    expect("generation-mismatch", p.generations, 1, 3)


@case
def assembly():
    p = StateRecord()
    assert len(p.assembly("sources", "representation")) == 64
    expect("absent-dimension", p.assembly, "", "representation")


@case
def activation():
    p = StateRecord()
    assert len(p.activation("pending", "allocation", "lease")) == 64
    expect("absent-dimension", p.activation, "pending", None, "lease")


@case
def restriction_race():
    p = StateRecord()
    assert p.restriction_race("restriction", False, False) is True
    assert p.restriction_race("admission", False, True) is True
    expect("restriction-wins-no-new-admission", p.restriction_race, "restriction", True, False)
    expect("admission-wins-in-flight", p.restriction_race, "admission", False, False)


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
