#!/usr/bin/env python3
"""CT428 reference-model tests. Run: python3 test_bp03r1.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp03r1 import Bp03R1, Rejection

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
def scope():
    p = Bp03R1()
    assert len(p.scope("req", "owner")) == 64
    expect("absent-dimension", p.scope, "", "owner")


@case
def ledger():
    p = Bp03R1()
    assert len(p.ledger("allowed", True, True)) == 64
    expect("ledger-not-current", p.ledger, "allowed", False, True)


@case
def technical_boundary():
    p = Bp03R1()
    assert len(p.technical_boundary("subject", False)) == 64
    expect("technical-not-schema-authority", p.technical_boundary, "subject", True)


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
