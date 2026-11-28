#!/usr/bin/env python3
"""CT419 reference-model tests. Run: python3 test_bp04_tf00.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_tf00 import Tf00, Rejection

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
def hypothesis():
    p = Tf00()
    assert len(p.hypothesis("h1", False, False, False)) == 64
    expect("hypothesis-not-authority", p.hypothesis, "h1", True, False, False)
    expect("hypothesis-not-authority", p.hypothesis, "h1", False, True, False)
    expect("hypothesis-not-authority", p.hypothesis, "h1", False, False, True)


@case
def report():
    p = Tf00()
    assert len(p.report("r1", "decl", True)) == 64
    expect("absent-dimension", p.report, "", "decl", True)


@case
def fixture_not_executed():
    p = Tf00()
    assert len(p.fixture_not_executed(False)) == 64
    expect("fixture-not-executed", p.fixture_not_executed, True)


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
