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
    first = p.attempt("d1", "a1", True, "possibly_dispatched")
    assert p.attempt("d1", "a2", True, "dispatched") == first
    expect("no-prior-dispatch-proof-missing", p.attempt, "d2", "a2", False, "dispatched")
    expect("unknown-disposition", p.attempt, "d3", "a3", True, "maybe")


@case
def outcome():
    p = Publication()
    p.attempt("d1", "a1", True, "dispatched")
    assert len(p.outcome("d1", "unknown")) == 64
    expect("unknown-outcome", p.outcome, "d1", "maybe")
    expect("no-attempt", p.outcome, "d9", "succeeded")


@case
def owner_only():
    p = Publication()
    assert p.owner_only("dispatch_reliability", True) is True
    expect("only-dispatch-reliability-writes", p.owner_only, "other", True)


@case
def reconciliation():
    p = Publication()
    assert len(p.reconciliation("obs-1", True, "explicit")) == 64
    assert p.reconciliation("obs-1", True, "explicit") != p.reconciliation("obs-2", True, "explicit")
    expect("observation-not-current", p.reconciliation, "obs-1", False, "explicit")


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
