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
def freeze_eligibility():
    p = FreezeActivation()
    assert len(p.freeze_eligibility(True, True, True)) == 64
    expect("gates-not-current-passed", p.freeze_eligibility, False, True, True)
    expect("baseline-subject-missing", p.freeze_eligibility, True, True, False)


@case
def activation_zero_targets():
    p = FreezeActivation()
    zero = p.activation(True, (), True)
    assert zero["zero_targets"] is True and zero["bindings"] == ()
    one = p.activation(True, ("port-a",), True)
    assert one["bindings"] == ("binding:port-a",)
    expect("frozen-decision-not-current", p.activation, False, ("port-a",), True)
    expect("publication-not-ready", p.activation, True, ("port-a",), False)


@case
def assessment_env():
    p = FreezeActivation()
    assert len(p.assessment_env("env-1", True, False)) == 64
    expect("env-mutates-subject", p.assessment_env, "env-1", True, True)
    expect("environment-not-current", p.assessment_env, "env-1", False, False)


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
