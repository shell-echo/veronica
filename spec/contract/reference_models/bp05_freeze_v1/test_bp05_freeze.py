#!/usr/bin/env python3
"""CT423 reference-model tests. Run: python3 test_bp05_freeze.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp05_freeze import FreezeActivation, Rejection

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
def freeze():
    p = FreezeActivation()
    assert len(p.freeze(True, True, True)) == 64
    expect("evidence-incomplete", p.freeze, True, False, True)


@case
def activation():
    p = FreezeActivation()
    assert len(p.activation(True, True)) == 64
    expect("freeze-not-current", p.activation, False, True)


@case
def assessment_env():
    p = FreezeActivation()
    assert p.assessment_env(True, True, False) is True
    expect("env-mutates-subject", p.assessment_env, True, True, True)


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
