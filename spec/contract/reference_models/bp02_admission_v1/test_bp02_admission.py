#!/usr/bin/env python3
"""CT384 reference-model tests. Run: python3 test_bp02_admission.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp02_admission import QualificationAdmission, Rejection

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
    return {n: n + "-v1" for n in ("package", "configuration", "binding", "cppr", "subject_source",
                                   "subject_digest", "license", "supply_chain", "security",
                                   "isolation", "credential", "data", "network", "file", "process",
                                   "resource", "purpose", "fixture")}


@case
def normal_bind():
    assert len(QualificationAdmission().bind(bindings())) == 64


@case
def replaced_binding_rejected():
    expected = bindings()
    changed = bindings(); changed["security"] = "other"
    expect("binding-mismatch", QualificationAdmission().bind, changed, expected)


@case
def missing_binding():
    b = bindings(); del b["license"]
    expect("binding-missing", QualificationAdmission().bind, b)


@case
def admit_outcomes():
    p = QualificationAdmission()
    assert p.admit("admitted", True, True) == "admitted"
    assert p.admit("denied", True, True) == "denied"
    assert p.admit("admitted", False, True) == "unresolved"
    assert p.admit("admitted", True, False) == "unresolved"


@case
def unknown_outcome():
    expect("unknown-outcome", QualificationAdmission().admit, "granted", True, True)


@case
def unresolved_not_permit():
    p = QualificationAdmission()
    assert p.unresolved_not_permit(True, False) is True
    expect("unresolved-not-permit", p.unresolved_not_permit, True, True)


@case
def synthetic_scope_excludes_production():
    p = QualificationAdmission()
    assert p.synthetic_scope(False, True) is True
    expect("synthetic-cannot-authorize-production", p.synthetic_scope, True, True)
    expect("synthetic-cannot-authorize-production", p.synthetic_scope, True, False)
    expect("synthetic-purpose-required", p.synthetic_scope, False, False)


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
