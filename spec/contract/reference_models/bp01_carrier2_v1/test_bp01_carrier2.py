#!/usr/bin/env python3
"""CT410 reference-model tests. Run: python3 test_bp01_carrier2.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_carrier2 import Carrier, Rejection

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
def identity():
    p = Carrier()
    assert len(p.identity("subject", "r1", "owner")) == 64
    expect("absent-dimension", p.identity, "subject", "", "owner")


@case
def fields():
    p = Carrier()
    assert len(p.fields("subject", {"a": 1})) == 64
    expect("field-missing", p.fields, "subject", {"a": ""})


@case
def transition():
    p = Carrier()
    assert len(p.transition("activate", "ready", "running", {("ready", "running")})) == 64
    expect("transition-not-allowed", p.transition, "activate", "ready", "closed",
           {("ready", "running")})
    expect("closed-absorbing", p.transition, "resume", "closed", "running", {("closed", "running")})


@case
def no_implicit_inheritance():
    p = Carrier()
    assert p.no_implicit_inheritance(True, False) is True
    expect("implicit-inheritance", p.no_implicit_inheritance, False, True)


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
