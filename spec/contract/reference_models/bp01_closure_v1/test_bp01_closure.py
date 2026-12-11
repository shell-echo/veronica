#!/usr/bin/env python3
"""CT407 reference-model tests. Run: python3 test_bp01_closure.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_closure import ExecutionClosure, Rejection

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
def closure():
    p = ExecutionClosure()
    assert p.closure("stopping", True, False, True) is True
    expect("descendants-not-closed", p.closure, "stopping", False, False, True)
    expect("not-stopping", p.closure, "running", True, False, True)


@case
def local_transaction():
    p = ExecutionClosure()
    assert len(p.local_transaction("wo", "run", True)) == 64
    expect("transaction-not-committed", p.local_transaction, "wo", "run", False)


@case
def request_cancel():
    p = ExecutionClosure()
    assert len(p.request_cancel("open", "closing")) == 64
    expect("cancel-edge-not-allowed", p.request_cancel, "open", "closed")
    expect("closed-absorbing", p.request_cancel, "closed", "closing")


@case
def unique_root():
    p = ExecutionClosure()
    first = p.unique_root("adm", "root", False)
    assert p.unique_root("adm", "root", True) == first
    p2 = ExecutionClosure()
    p2.unique_root("adm1", "root", False)
    expect("second-admission", p2.unique_root, "adm2", "root", False)


@case
def resume():
    p = ExecutionClosure()
    assert p.resume("run", "suspended", True, False, False) == "ready"
    assert p.resume("run", "suspended", True, False, True) == "waiting"
    expect("work-order-not-open", p.resume, "run", "suspended", False, False, False)
    expect("reduction-ancestor-started", p.resume, "run", "suspended", True, True, False)
    expect("resume-edge-not-allowed", p.resume, "run", "closed", True, False, False)


@case
def retired_allocation():
    p = ExecutionClosure()
    assert p.retired_allocation(False) is True
    expect("retired-not-authorization", p.retired_allocation, True)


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
