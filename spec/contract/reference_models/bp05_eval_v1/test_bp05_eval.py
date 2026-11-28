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
    assert len(p.evaluate("E1", "kernel_baseline_revision", "satisfied", "valid")) == 64
    assert len(p.evaluate("E1", "kernel_baseline_revision", "not-satisfied", "invalid")) == 64
    assert len(p.evaluate("E1", "kernel_baseline_revision", "unresolved", "missing")) == 64
    expect("satisfied-needs-evidence", p.evaluate, "E1", "kernel_baseline_revision", "satisfied", "missing")
    expect("unresolved-with-valid-evidence", p.evaluate, "E1", "kernel_baseline_revision", "unresolved", "valid")
    expect("unknown-branch", p.evaluate, "E1", "kernel", "satisfied", "valid")


@case
def branch_subject():
    p = Evaluation()
    assert len(p.branch_subject("contract_revision", "subject")) == 64
    expect("unknown-branch", p.branch_subject, "kernel", "subject")
    expect("branch-subject-missing", p.branch_subject, "contract_revision", "")


@case
def coverage():
    p = Evaluation()
    assert len(p.coverage_sanity(3, 5)) == 64
    expect("covered-exceeds-total", p.coverage_sanity, 6, 5)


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
