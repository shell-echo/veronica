#!/usr/bin/env python3
"""CT402 reference-model tests. Run: python3 test_bp01_carrier.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_carrier import ContextCarrier, Rejection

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
def content_not_authority():
    p = ContextCarrier()
    assert len(p.content_not_authority("prompt", False, False)) == 64
    expect("content-not-authority", p.content_not_authority, "prompt", True, False)


@case
def derived_fields():
    p = ContextCarrier()
    assert len(p.derived("lineage", "none", "low", "reason", 2, False)) == 64
    expect("derived-must-not-cover-sources", p.derived, "lineage", "none", "low", "reason", 2, True)
    expect("absent-dimension", p.derived, "lineage", None, "low", "reason", 2, False)
    expect("absent-dimension", p.derived, "lineage", "none", "low", "reason", 2, None)


@case
def execution_revision():
    p = ContextCarrier()
    assert len(p.execution_revision("wo", "topology", "lineage", "running")) == 64
    expect("absent-dimension", p.execution_revision, "wo", None, "lineage", "running")


@case
def transition_decision():
    p = ContextCarrier()
    assert len(p.transition_decision("create", "actor", "wo", "run")) == 64
    expect("absent-dimension", p.transition_decision, "create", "actor", None, "run")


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
