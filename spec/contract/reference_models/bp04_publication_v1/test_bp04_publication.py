#!/usr/bin/env python3
"""CT416 reference-model tests. Run: python3 test_bp04_publication.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_publication import Publication, Rejection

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
def bind():
    p = Publication()
    assert len(p.bind("src", "r1", "digest", "txn")) == 64
    expect("absent-dimension", p.bind, "src", "", "digest", "txn")


@case
def attempt():
    p = Publication()
    first = p.attempt("d1", "a1", True)
    assert p.attempt("d1", "a2", True) == first
    expect("claim-not-committed", p.attempt, "d2", "a2", False)


@case
def owner_only():
    p = Publication()
    assert p.owner_only("dispatch_reliability", True) is True
    expect("absent-dimension", p.owner_only, "other", True)


@case
def reconciliation():
    p = Publication()
    assert len(p.reconciliation(True, "explicit")) == 64
    expect("observation-not-current", p.reconciliation, False, "explicit")
    expect("reconciliation-required", p.reconciliation, True, "")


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
