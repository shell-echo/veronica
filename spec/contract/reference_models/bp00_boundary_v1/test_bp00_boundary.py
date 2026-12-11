#!/usr/bin/env python3
"""CT393 reference-model tests. Run: python3 test_bp00_boundary.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp00_boundary import BoundaryInvariant, Rejection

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


def concepts():
    return {c: c + "-v1" for c in ("authority", "identity", "scope", "eligibility",
                                   "authorization", "applicability")}


@case
def single_writer():
    p = BoundaryInvariant()
    assert p.single_writer("fact", ["bp01"]) is True
    expect("not-single-writer", p.single_writer, "fact", ["bp01", "bp02"])
    expect("not-single-writer", p.single_writer, "fact", [])


@case
def copy_not_writer():
    p = BoundaryInvariant()
    assert p.copy_is_not_writer(True, False) is True
    assert p.copy_is_not_writer(False, True) is True
    expect("copy-not-writer", p.copy_is_not_writer, True, True)


@case
def layers_separate():
    p = BoundaryInvariant()
    assert p.layers_separate(True, True, False) is True
    expect("observation-writes-current", p.layers_separate, False, True, True)


@case
def concepts_present():
    p = BoundaryInvariant()
    assert len(p.concepts_present(concepts())) == 64
    b = concepts(); del b["scope"]
    expect("concept-missing", p.concepts_present, b)


@case
def private_identity():
    p = BoundaryInvariant()
    assert p.private_identity_not_control(True, False) is True
    expect("private-identity-control", p.private_identity_not_control, True, True)


@case
def fail_closed_inputs():
    p = BoundaryInvariant()
    assert p.fail_closed_inputs(False, False, False, False, False, False) is True
    for i in range(6):
        flags = [False] * 6; flags[i] = True
        expect("fail-closed", p.fail_closed_inputs, *flags)


@case
def no_technology_selection():
    p = BoundaryInvariant()
    assert p.no_technology_selection(False, False) is True
    expect("bp00-not-decision", p.no_technology_selection, True, False)
    expect("bp00-not-decision", p.no_technology_selection, False, True)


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
