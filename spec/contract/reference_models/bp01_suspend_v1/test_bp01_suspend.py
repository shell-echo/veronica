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
    assert len(p.confirm_suspend(True, "suspending", "suspended")) == 64
    expect("confirm-suspend-edge-not-allowed", p.confirm_suspend, True, "closed", "suspended")
    expect("not-current", p.confirm_suspend, False, "suspending", "suspended")


@case
def transition():
    p = SuspendClose()
    assert len(p.transition("suspending", "suspended", {("suspending", "suspended")})) == 64
    assert len(p.transition("closing", "closed", {("closing", "closed")})) == 64
    expect("closed-absorbing", p.transition, "closed", "running", {("closed", "running")})


@case
def completion():
    p = SuspendClose()
    assert len(p.completion(True, False, True)) == 64
    expect("conflicting-completion", p.completion, True, True, True)
    expect("inconclusive-completion", p.completion, False, False, False)


@case
def cas_consume():
    p = SuspendClose()
    first = p.cas_consume("asg", 1, 1)
    assert len(first) == 64
    assert p.cas_consume("asg", 1, 1) == first
    expect("cas-mismatch", p.cas_consume, "asg2", 1, 2)


@case
def outcome_precedence():
    p = SuspendClose()
    assert p.outcome_precedence(False, True, True) == "failed"
    assert p.outcome_precedence(False, False, True) == "cancelled"
    assert p.outcome_precedence(True, False, False) == "succeeded"
    expect("no-terminal-outcome", p.outcome_precedence, False, False, False)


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
