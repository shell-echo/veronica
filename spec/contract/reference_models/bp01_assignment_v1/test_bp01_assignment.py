#!/usr/bin/env python3
"""CT398 reference-model tests. Run: python3 test_bp01_assignment.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_assignment import Assignment, Rejection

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
def first_claim_absence():
    p = Assignment()
    assert len(p.claim("k", True, 1)) == 64
    expect("already-assigned", p.claim, "k", True, 1)


@case
def advance_generation():
    p = Assignment()
    p.claim("k", True, 1)
    assert len(p.advance("k", 1, 1)) == 64
    expect("stale-generation", p.advance, "k", 1, 1)


@case
def history_immutable():
    p = Assignment()
    p.claim("k", True, 1)
    p.advance("k", 1, 1)
    assert p.history_immutable("k") == ((1, "assigned"), (2, "advanced"))


@case
def fields_exact():
    p = Assignment()
    assert len(p.fields("wo", "run", 1, "rev", "actor")) == 64
    expect("absent-dimension", p.fields, "wo", None, 1, "rev", "actor")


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
