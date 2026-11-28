#!/usr/bin/env python3
"""CT429 reference-model tests. Run: python3 test_bp03r2.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp03r2 import Bp03R2, Rejection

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
def classify():
    p = Bp03R2()
    assert len(p.classify("subject", "restricted", "encrypt")) == 64
    expect("handling-required", p.classify, "subject", "restricted", "")


@case
def lifecycle():
    p = Bp03R2()
    assert len(p.lifecycle("purpose", "retention", "deletion")) == 64
    expect("absent-dimension", p.lifecycle, "purpose", "", "deletion")


@case
def export():
    p = Bp03R2()
    assert len(p.export("scope", True, True)) == 64
    expect("export-needs-redaction-and-governance", p.export, "scope", False, True)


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
