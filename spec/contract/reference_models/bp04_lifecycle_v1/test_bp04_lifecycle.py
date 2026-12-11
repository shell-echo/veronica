#!/usr/bin/env python3
"""CT415 reference-model tests. Run: python3 test_bp04_lifecycle.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_lifecycle import Lifecycle, Rejection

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
    p = Lifecycle()
    a = p.issue("runtime", "v1", "proof-a", False)
    assert len(a) == 64
    assert a != p.issue("runtime", "v1", "proof-b", False)
    expect("caller-config-not-authority", p.issue, "runtime", "v1", True, True)


@case
def phase():
    p = Lifecycle()
    assert len(p.phase("planned", "active", {("planned", "active")})) == 64
    expect("terminal-absorbing", p.phase, "destroyed", "planned", {("destroyed", "planned")})
    expect("phase-not-allowed", p.phase, "planned", "destroyed", {("planned", "active")})


@case
def bounded_use():
    p = Lifecycle()
    assert len(p.bounded_use(10, 3)) == 64
    assert len(p.bounded_use(10, 10)) == 64
    assert p.bounded_use(10, 3) != p.bounded_use(10, 4)
    expect("budget-exceeded", p.bounded_use, 10, 11)
    expect("nonpositive-budget", p.bounded_use, 0, 0)
    expect("nonpositive-budget", p.bounded_use, -1, 0)


@case
def protected_effect():
    p = Lifecycle()
    assert p.protected_effect(True, True) is True
    expect("fence-not-current", p.protected_effect, False, True)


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
