#!/usr/bin/env python3
"""CT395 reference-model tests. Run: python3 test_bp00_fact.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp00_fact import FactAuthority, Rejection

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
def original_writer_owns():
    p = FactAuthority()
    assert len(p.owns("business-app", "intent", ["consumer"])) == 64
    expect("consumer-claims-ownership", p.owns, "business-app", "intent", ["business-app"])


@case
def copy_not_decision():
    p = FactAuthority()
    assert p.copy_not_decision(True, False, False) is True
    assert p.copy_not_decision(False, True, False) is True
    expect("copy-not-decision", p.copy_not_decision, True, False, True)
    expect("copy-not-decision", p.copy_not_decision, False, True, True)


@case
def transaction_boundary():
    p = FactAuthority()
    assert p.transaction_boundary(False) is True
    expect("cross-owner-transaction", p.transaction_boundary, True)


@case
def convergence():
    p = FactAuthority()
    assert p.convergence(True, True, True) is True
    expect("source-unavailable-fail-closed", p.convergence, True, True, False)
    expect("not-signed-or-verified", p.convergence, False, True, True)


@case
def local_commit():
    p = FactAuthority()
    assert p.local_commit(True, True) is True
    assert p.local_commit(False, False) is True
    expect("partial-commit", p.local_commit, True, False)
    expect("partial-commit", p.local_commit, False, True)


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
