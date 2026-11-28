#!/usr/bin/env python3
"""CT400 reference-model tests. Run: python3 test_bp01_context.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_context import ContextWorkOrder, Rejection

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
def content_not_authority():
    p = ContextWorkOrder()
    assert p.content_not_authority("parse", False) is True
    expect("content-existence-not-authority", p.content_not_authority, "parse", True)
    expect("absent-dimension", p.content_not_authority, "representation_similarity", False)


@case
def transition_matrix():
    p = ContextWorkOrder()
    assert len(p.transition("open", "closing", {"open"}, {"closing"})) == 64
    expect("transition-not-allowed", p.transition, "open", "closed", {"open"}, {"closing"})
    expect("closed-absorbing", p.transition, "closed", "open", {"closed"}, {"open"})


@case
def admitted_decision():
    p = ContextWorkOrder()
    assert p.admitted_decision(True, False) is True
    expect("admission-not-current", p.admitted_decision, False, False)
    expect("admission-already-consumed", p.admitted_decision, True, True)


@case
def planned_identity():
    p = ContextWorkOrder()
    assert len(p.planned_identity("root", True)) == 64
    expect("planned-identity-not-current", p.planned_identity, "root", False)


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
