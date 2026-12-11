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
def applies_three_classes():
    p = Applicability()
    assert len(p.applies("R1", "s", "required", False, "reason", False)) == 64
    assert len(p.applies("R1", "s", "not_applicable", True, "reason", False)) == 64
    assert p.applies("R1", "s", "unresolved", False, "reason", False)[0] == "unresolved"
    expect("self-report-not-authority", p.applies, "R1", "s", "required", False, "r", True)


@case
def not_applicable_needs_rule():
    p = Applicability()
    expect("not-applicable-needs-accepted-rule", p.applies, "R1", "s", "not_applicable",
           False, "reason", False)
    expect("not-applicable-needs-reason", p.applies, "R1", "s", "not_applicable", True, "", False)


@case
def no_broadening():
    p = Applicability()
    assert p.no_broadening("required", "required", False) is True
    assert p.no_broadening("required", "not_applicable", True) is True
    expect("cannot-broaden-without-rule", p.no_broadening, "required", "not_applicable", False)
    expect("unresolved-parent", p.no_broadening, "required", "unresolved", False)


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
