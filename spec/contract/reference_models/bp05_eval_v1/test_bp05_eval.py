#!/usr/bin/env python3
"""CT422 reference-model tests. Run: python3 test_bp05_eval.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp05_eval import Evaluation, Rejection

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
def evaluate():
    p = Evaluation()
    assert len(p.evaluate("G1", "kernel_baseline_revision", "satisfied", True)) == 64
    expect("satisfied-needs-evidence", p.evaluate, "G1", "b", "satisfied", False)


@case
def branch_subject():
    p = Evaluation()
    assert len(p.branch_subject("b", "subject")) == 64
    expect("branch-subject-missing", p.branch_subject, "b", "")


@case
def aggregate():
    p = Evaluation()
    assert len(p.no_aggregate(3, 5)) == 64
    expect("covered-exceeds-total", p.no_aggregate, 6, 5)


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
