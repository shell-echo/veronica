#!/usr/bin/env python3
"""CT414 reference-model tests. Run: python3 test_bp04_protocol.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_protocol import Protocol, Rejection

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
def scope():
    p = Protocol()
    assert p.scope(False, False, False, False, False, False) is True
    expect("protocol-scope-exceeded", p.scope, True, False, False, False, False, False)


@case
def owner_writer():
    p = Protocol()
    assert len(p.owner_writer("publication", "publication_attempt", True)) == 64
    assert len(p.owner_writer("consumer", "final_receipt", True)) == 64
    expect("only-fact-owner-writes", p.owner_writer, "source_owner", "publication_attempt", True)


@case
def context_assignment():
    p = Protocol()
    assert len(p.context_assignment("rk", "cm", "wm", "bm")) == 64
    expect("absent-dimension", p.context_assignment, "rk", "", "wm", "bm")


@case
def pending_no_reuse():
    p = Protocol()
    assert p.pending_no_reuse(True, False, False) is True
    assert p.pending_no_reuse(True, True, True) is True
    expect("pending-not-reusable", p.pending_no_reuse, True, True, False)
    expect("pending-not-current", p.pending_no_reuse, False, False, False)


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
