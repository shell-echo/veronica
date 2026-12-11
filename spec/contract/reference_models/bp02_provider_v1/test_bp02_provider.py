#!/usr/bin/env python3
"""CT386 reference-model tests. Run: python3 test_bp02_provider.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp02_provider import ProviderBindingLifecycle, Rejection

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
def binding_exact():
    p = ProviderBindingLifecycle()
    assert len(p.binding("pb-1", {})) == 64
    expect("private-id-not-binding", p.binding, "pb-1", {"process": "pid-1"})


@case
def all_private_ids_rejected():
    p = ProviderBindingLifecycle()
    for name in ("process", "instance", "sdk", "session", "endpoint", "credential",
                 "deployment", "availability"):
        expect("private-id-not-binding", p.binding, "pb-1", {name: "x"})


@case
def lifecycle_requires_explicit_decision():
    p = ProviderBindingLifecycle()
    assert p.lifecycle("current", True) == "current"
    expect("no-explicit-lifecycle-decision", p.lifecycle, False, True)


@case
def lifecycle_rejects_existence():
    p = ProviderBindingLifecycle()
    expect("existence-is-not-success", p.lifecycle, "current", True, True, False, False)
    expect("existence-is-not-success", p.lifecycle, "current", True, False, True, False)
    expect("existence-is-not-success", p.lifecycle, "current", True, False, False, True)


@case
def lifecycle_requires_current_inputs():
    expect("inputs-not-current", ProviderBindingLifecycle().lifecycle, "current", False)


@case
def unknown_lifecycle_state():
    expect("unknown-lifecycle-state", ProviderBindingLifecycle().lifecycle, "active", True)


@case
def existence_is_not_success():
    p = ProviderBindingLifecycle()
    assert p.fail_closed(False, False, False) is True
    for i in range(3):
        flags = [False] * 3; flags[i] = True
        expect("existence-is-not-success", p.fail_closed, *flags)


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
