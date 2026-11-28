#!/usr/bin/env python3
"""CT424 reference-model tests. Run: python3 test_bp05_evidence.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp05_evidence import Evidence, Rejection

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
def evidence():
    p = Evidence()
    assert len(p.evidence("gate_evaluator", "subject", True, False)) == 64
    expect("self-evidence-not-authority", p.evidence, "subject", "subject", True, False)
    expect("aggregate-not-evidence", p.evidence, "gate_evaluator", "subject", True, True)


@case
def fixture():
    p = Evidence()
    assert len(p.fixture("F1", False, "pass")) == 64
    expect("fixture-not-executed", p.fixture, "F1", True, "pass")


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
