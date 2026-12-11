#!/usr/bin/env python3
"""CT421 reference-model tests. Run: python3 test_bp05_gate.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp05_gate import GateCatalog, Rejection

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
def define():
    p = GateCatalog()
    assert len(p.define("G1", "v1", "kernel")) == 64
    expect("absent-dimension", p.define, "", "v1", "kernel")
    expect("absent-dimension", p.define, "G1", "", "kernel")
    expect("absent-dimension", p.define, "G1", "v1", "")


@case
def result():
    p = GateCatalog()
    assert len(p.result("failed", False)) == 64
    assert len(p.result("unresolved", False)) == 64
    expect("pass-needs-evidence", p.result, "passed", False)


@case
def no_self_claim():
    p = GateCatalog()
    assert p.no_self_claim("gate_evaluator", True, True) is True
    expect("self-report-not-authority", p.no_self_claim, "subject", True, True)
    expect("gate-pass-needs-evidence", p.no_self_claim, "gate_evaluator", True, False)


@case
def subject_branch():
    p = GateCatalog()
    for branch in ("contract_revision", "kernel_baseline_revision", "evaluation_subject_revision"):
        assert len(p.subject_branch(branch)) == 64
    expect("unknown-branch", p.subject_branch, "kernel")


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
