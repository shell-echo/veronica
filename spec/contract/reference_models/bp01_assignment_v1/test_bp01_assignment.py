#!/usr/bin/env python3
"""CT398 reference-model tests. Run: python3 test_bp01_assignment.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_assignment import Assignment, Rejection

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


def fields():
    return {"work_order": "wo", "agent_run": "run", "ownership_generation": 1,
            "execution_revision": "rev", "actor": "actor"}


@case
def first_claim_absence():
    p = Assignment()
    assert len(p.claim("k", True, 1, fields())) == 64
    expect("already-assigned", p.claim, "k", True, 1, fields())
    expect("expected-absence-required", p.claim, "k2", False, 1, fields())


@case
def fields_bound_to_identity():
    p = Assignment()
    a = p.claim("k1", True, 1, fields())
    changed = fields(); changed["actor"] = "other"
    b = p.claim("k2", True, 1, changed)
    assert a != b
    bad = fields(); del bad["work_order"]
    expect("field-missing", p.claim, "k3", True, 1, bad)


@case
def advance_generation():
    p = Assignment()
    p.claim("k", True, 1, fields())
    assert len(p.advance("k", 1, 1)) == 64
    expect("stale-generation", p.advance, "k", 1, 1)


@case
def history_immutable():
    p = Assignment()
    p.claim("k", True, 1, fields())
    p.advance("k", 1, 1)
    history = p.history_immutable("k")
    assert len(history) == 2 and history[0][1] == "assigned" and history[1][1] == "advanced"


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
