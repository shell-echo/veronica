#!/usr/bin/env python3
"""CT430 reference-model tests. Run: python3 test_bp03r3.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp03r3 import Bp03R3, Rejection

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
def semantics():
    p = Bp03R3()
    assert len(p.semantics("integrity", "subject", False)) == 64
    expect("semantics-not-certification", p.semantics, "integrity", "subject", True)


@case
def classification():
    p = Bp03R3()
    assert len(p.classification("subject", "restricted", "encrypt")) == 64
    expect("absent-dimension", p.classification, "subject", "", "encrypt")


@case
def boundary():
    p = Bp03R3()
    assert len(p.boundary("subject", False)) == 64
    expect("not-contract-schema", p.boundary, "subject", True)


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
