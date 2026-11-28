#!/usr/bin/env python3
"""CT418 reference-model tests. Run: python3 test_bp04_reliability.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_reliability import ReliabilityProfile, Rejection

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
def issue():
    p = ReliabilityProfile()
    assert len(p.issue("profile", False, True)) == 64
    expect("planning-not-authority", p.issue, "profile", True, True)
    expect("not-profile-authority", p.issue, "profile", False, False)


@case
def evaluate():
    p = ReliabilityProfile()
    assert len(p.evaluate("satisfied", True)) == 64
    expect("evaluation-not-satisfied", p.evaluate, "unknown", True)
    expect("profile-not-current", p.evaluate, "satisfied", False)


@case
def authorize():
    p = ReliabilityProfile()
    assert len(p.authorize(True, True, "allowed")) == 64
    expect("admission-not-allowed", p.authorize, True, True, "denied")
    expect("admission-not-allowed", p.authorize, True, True, "unresolved")
    expect("not-bp03r1-decision", p.authorize, True, False, "allowed")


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
    if sys.flags.optimize:
        print("FAIL: run without -O")
        raise SystemExit(2)
    raise SystemExit(main())
