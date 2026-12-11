#!/usr/bin/env python3
"""CT426 reference-model tests. Run: python3 test_bp05_remaining.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp05_remaining import Bp05Remaining, Rejection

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
def cleanup():
    p = Bp05Remaining()
    assert len(p.cleanup("scope", True, True)) == 64
    expect("cleanup-not-terminal", p.cleanup, "scope", False, True)
    expect("cleanup-needs-evidence", p.cleanup, "scope", True, False)
    expect("absent-dimension", p.cleanup, "", True, True)


@case
def freeze_input():
    p = Bp05Remaining()
    assert len(p.freeze_input(True, True, True)) == 64
    expect("freeze-input-invalid", p.freeze_input, True, False, True)


@case
def workspace():
    p = Bp05Remaining()
    assert len(p.workspace("ws", "branch", True)) == 64
    expect("workspace-incompatible", p.workspace, "ws", "branch", False)


@case
def runtime():
    p = Bp05Remaining()
    assert len(p.runtime("profile", True, True)) == 64
    expect("runtime-not-current", p.runtime, "profile", False, True)
    expect("runtime-not-observable", p.runtime, "profile", True, False)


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
