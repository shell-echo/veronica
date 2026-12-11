#!/usr/bin/env python3
"""CT404 reference-model tests. Run: python3 test_bp01_cases.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_cases import CaseRequirement, Rejection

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
def case_outcome():
    p = CaseRequirement()
    assert len(p.case("c1", "reject", "reject")) == 64
    expect("case-outcome-mismatch", p.case, "c2", "pass", "reject")
    expect("duplicate-case-id", p.case, "c1", "reject", "reject")
    expect("absent-dimension", p.case, "  ", "pass", "pass")


@case
def case_not_authority():
    p = CaseRequirement()
    assert p.no_authority(False, False) is True
    expect("case-not-authority", p.no_authority, True, False)


@case
def unresolved_not_pass():
    p = CaseRequirement()
    assert p.unresolved_not_pass(True, False) is True
    expect("unresolved-not-pass", p.unresolved_not_pass, True, True)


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
