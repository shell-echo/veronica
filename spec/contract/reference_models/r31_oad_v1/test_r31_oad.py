#!/usr/bin/env python3
"""CT431 reference-model tests. Run: python3 test_r31_oad.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r31_oad import R31, Rejection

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
def ownership():
    p = R31()
    assert len(p.ownership("subject", "owner", "owner", True)) == 64
    assert len(p.ownership("subject", "bp03", "other-authority", True)) == 64
    expect("issuer-not-own-writer", p.ownership, "subject", "owner", "other", False)


@case
def enforce():
    p = R31()
    assert len(p.enforce("obligation", "enforcer", False)) == 64
    expect("enforcer-not-writer", p.enforce, "obligation", "enforcer", True)


@case
def binding():
    p = R31()
    assert len(p.binding("role", "subject", ("src",))) == 64
    expect("absent-dimension", p.binding, "role", "subject", ())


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
