#!/usr/bin/env python3
"""CT401 reference-model tests. Run: python3 test_bp01_work.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_work import WorkActivation, Rejection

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
def admission_current_one_shot():
    p = WorkActivation()
    assert len(p.admit("k", True, True, True, True)) == 64
    expect("already-consumed", p.admit, "k", True, True, True, True)
    expect("not-current", p.admit, "k2", False, True, True, True)


@case
def activation_matrix():
    p = WorkActivation()
    assert len(p.activate("run", "pending", "active", {("pending", "active")})) == 64
    expect("activation-not-allowed", p.activate, "run", "pending", "pending",
           {("pending", "active")})


@case
def content_not_authority():
    p = WorkActivation()
    assert p.context_opaque(True, False) is True
    expect("content-not-authority", p.context_opaque, True, True)


@case
def derived_context():
    p = WorkActivation()
    assert len(p.derived_context("cut", True)) == 64
    expect("derived-context-not-current", p.derived_context, "cut", False)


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
