#!/usr/bin/env python3
"""CT420 reference-model tests. Run: python3 test_bp05_applicability.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp05_applicability import Applicability, Rejection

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
def applies():
    p = Applicability()
    assert len(p.applies("R1", "subject", "required", "n/a")) == 64
    assert len(p.applies("R1", "subject", "not_applicable", "no scope")) == 64


@case
def not_applicable_needs_justification():
    p = Applicability()
    expect("not-applicable-needs-justification", p.applies, "R1", "s", "not_applicable", "")


@case
def unknown_rejected():
    p = Applicability()
    expect("unknown-not-applicable", p.applies, "R1", "s", "unknown", "?")


@case
def inheritance():
    p = Applicability()
    assert p.no_inheritance("required", "required") is True
    expect("cannot-narrow-inherit", p.no_inheritance, "required", "not_applicable")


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
