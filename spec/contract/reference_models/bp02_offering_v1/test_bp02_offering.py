#!/usr/bin/env python3
"""CT383 reference-model tests. Run: python3 test_bp02_offering.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp02_offering import OfferingSelection, Rejection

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


def bindings():
    return {n: n + "-v1" for n in ("binding", "cppr", "configuration", "scope", "input_repr",
                                   "output_repr", "model_role", "capacity", "completion", "usage",
                                   "model_revision", "operation", "side_effects", "reconciliation")}


@case
def normal_bind():
    assert len(OfferingSelection().bind(bindings())) == 64


@case
def replaced_binding_rejected():
    expected = bindings()
    changed = bindings(); changed["binding"] = "other"
    expect("binding-mismatch", OfferingSelection().bind, changed, expected)
    assert len(OfferingSelection().bind(bindings(), expected)) == 64


@case
def missing_binding():
    b = bindings(); del b["scope"]
    expect("binding-missing", OfferingSelection().bind, b)


@case
def select_returns_exact_outcomes():
    p = OfferingSelection()
    assert p.select(["a", "b"], {"a", "b"}, {"a": 2, "b": 1}, True) == "selected"
    assert p.select([], set(), {}, True) == "no-match"
    assert p.select(["a", "b"], {"a", "b"}, {"a": 1, "b": 1}, False) == "unresolved"
    assert p.select(["a", "b"], {"a", "b"}, {"a": 1}, True) == "unresolved"


@case
def unknown_outcome_rejected():
    expect("unknown-outcome", OfferingSelection().outcome_is_exact, "granted")


@case
def offering_not_authorization():
    p = OfferingSelection()
    assert p.not_authorization(False, False) is True
    expect("offering-not-authorization", p.not_authorization, True, False)
    expect("offering-not-authorization", p.not_authorization, False, True)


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
