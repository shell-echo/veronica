#!/usr/bin/env python3
"""CT399 reference-model tests. Run: python3 test_bp01_inheritance.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_inheritance import AssignmentInheritance, Rejection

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
def inheritance_matches():
    p = AssignmentInheritance()
    assert len(p.inherit(fields(), fields())) == 64
    changed = fields(); changed["actor"] = "other"
    expect("inheritance-mismatch", p.inherit, fields(), changed)


@case
def inheritance_missing():
    p = AssignmentInheritance()
    bad = fields(); del bad["work_order"]
    expect("field-missing", p.inherit, fields(), bad)


@case
def consume_requires_current():
    p = AssignmentInheritance()
    assert p.consume_current(True, True, True, True, True, True) is True
    expect("not-current", p.consume_current, False, True, True, True, True, True)
    expect("absent-dimension", p.consume_current, None, True, True, True, True, True)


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
