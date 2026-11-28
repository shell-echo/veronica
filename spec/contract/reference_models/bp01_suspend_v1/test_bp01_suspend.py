#!/usr/bin/env python3
"""CT405 reference-model tests. Run: python3 test_bp01_suspend.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_suspend import SuspendClose, Rejection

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
def confirm_suspend():
    p = SuspendClose()
    assert len(p.confirm_suspend(True, "suspending")) == 64
    expect("not-current", p.confirm_suspend, False, "suspending")


@case
def transition():
    p = SuspendClose()
    assert len(p.transition("suspending", "suspended", {("suspending", "suspended")})) == 64
    expect("closed-absorbing", p.transition, "closed", "running", {("closed", "running")})


@case
def completion():
    p = SuspendClose()
    assert len(p.completion(True, False, True)) == 64
    expect("conflicting-completion", p.completion, True, True, True)
    expect("inconclusive-completion", p.completion, True, False, False)


@case
def cas_consume():
    p = SuspendClose()
    assert len(p.cas_consume("k", 1, 1)) == 64
    expect("already-consumed", p.cas_consume, "k", 1, 1)
    expect("cas-mismatch", p.cas_consume, "k2", 1, 2)


@case
def outcome_precedence():
    p = SuspendClose()
    assert p.outcome_precedence(True, False, False) is True
    expect("ambiguous-outcome", p.outcome_precedence, True, True, False)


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
