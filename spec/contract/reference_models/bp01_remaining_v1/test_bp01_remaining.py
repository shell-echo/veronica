#!/usr/bin/env python3
"""CT432 reference-model tests. Run: python3 test_bp01_remaining.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_remaining import Bp01Remaining, Rejection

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
def authority():
    p = Bp01Remaining()
    assert len(p.authority("subject", "owner", "source")) == 64
    expect("absent-dimension", p.authority, "subject", "", "source")


@case
def admission():
    p = Bp01Remaining()
    assert len(p.admission("admitted", True, False)) == 64
    expect("already-consumed", p.admission, "admitted", True, True)


@case
def effect():
    p = Bp01Remaining()
    assert len(p.effect("effect", True)) == 64
    expect("not-own-authority", p.effect, "effect", False)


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
