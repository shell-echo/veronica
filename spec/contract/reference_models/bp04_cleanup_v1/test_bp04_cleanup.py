#!/usr/bin/env python3
"""CT413 reference-model tests. Run: python3 test_bp04_cleanup.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_cleanup import Cleanup, Rejection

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
def proposal():
    p = Cleanup()
    assert len(p.proposal("alloc", "scope", "retire")) == 64
    expect("retirement-not-authorization", p.proposal, "alloc", "scope", "content_merge")
    expect("retirement-not-authorization", p.proposal, "alloc", "scope", "resource_key_remap")


@case
def binding():
    p = Cleanup()
    assert len(p.binding(True, True, "alloc1", "b1")) == 64
    expect("already-attempted", p.binding, True, True, "alloc1", "b1")
    expect("new-identity-bypass", p.binding, True, True, "alloc1", "b2")


@case
def binding_not_current():
    p = Cleanup()
    expect("binding-not-current", p.binding, False, True, "alloc2", "b2")


@case
def admission():
    p = Cleanup()
    p.binding(True, True, "alloc3", "b3")
    assert len(p.admission("b3", True)) == 64
    expect("binding-not-issued", p.admission, "unknown", True)


@case
def endpoint():
    p = Cleanup()
    p.binding(True, True, "alloc4", "b4")
    token = p.admission("b4", True)
    assert len(p.endpoint(True, "endpoint", token)) == 64
    expect("admission-not-issued", p.endpoint, True, "endpoint", "bad")
    expect("final-effect-not-authorized", p.endpoint, False, "endpoint", token)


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
