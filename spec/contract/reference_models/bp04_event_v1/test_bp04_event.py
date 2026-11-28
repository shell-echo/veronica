#!/usr/bin/env python3
"""CT412 reference-model tests. Run: python3 test_bp04_event.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_event import EventAppend, Rejection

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
def append():
    p = EventAppend()
    assert len(p.append("fact", False)) == 64
    expect("event-cannot-create-source-state", p.append, "fact", True)


@case
def envelope():
    p = EventAppend()
    assert len(p.envelope(1, 0, False)) == 64
    expect("invalid-sequence", p.envelope, 0, 0, False)


@case
def pre_read():
    p = EventAppend()
    assert len(p.pre_read(5, 5, False)) == 64
    assert len(p.pre_read(2, 10, False)) == 64
    expect("declared-cut-beyond-head", p.pre_read, 11, 10, False)
    expect("guessed-cut-not-authority", p.pre_read, 2, 10, True)


@case
def post_read():
    p = EventAppend()
    assert len(p.post_read(5, 5)) == 64
    expect("cursor-regression", p.post_read, 4, 5)


@case
def operability():
    p = EventAppend()
    assert p.operability(True, True) is True
    expect("authority-not-operable", p.operability, False, False)
    expect("operability-not-authority", p.operability, False, True)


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
