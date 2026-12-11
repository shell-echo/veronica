#!/usr/bin/env python3
"""CT385 reference-model tests. Run: python3 test_bp02_architecture.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp02_architecture import ArchitectureCase, Rejection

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
def classify_explicit():
    p = ArchitectureCase()
    for classification in ("internal", "experimental", "remove", "defer", "target_public_candidate"):
        assert len(p.classify("port-1", classification, True)) == 64
    expect("classification-not-explicit", p.classify, "port-1", "experimental", False)
    expect("unknown-classification", p.classify, "port-1", "public", True)


@case
def absent_dimensions_rejected():
    p = ArchitectureCase()
    expect("absent-dimension", p.classify, None, "experimental", True)
    expect("absent-dimension", p.pair, None, "p1", True, True)
    expect("absent-dimension", p.discoverability, None, "resolved")
    expect("absent-dimension", p.dispatchability, None)
    expect("absent-dimension", p.bp03_guard, None)


@case
def unknown_classification():
    expect("unknown-classification", ArchitectureCase().classify, "port-1", "mature", True)


@case
def pair_requires_canonical():
    p = ArchitectureCase()
    assert len(p.pair("r1", "p1", True, True)) == 64
    expect("noncanonical-pair", p.pair, "r1", "p1", False, True)


@case
def resolvability_not_inferred():
    p = ArchitectureCase()
    assert p.discoverability(True, "resolved") == "resolved"
    expect("resolvability-inferred", p.discoverability, True, None)


@case
def dispatchability_not_inferred():
    p = ArchitectureCase()
    assert p.dispatchability(False) is True
    expect("dispatchability-not-inferred", p.dispatchability, True)


@case
def bp03_fail_closed():
    p = ArchitectureCase()
    assert p.bp03_guard(True) is True
    expect("fail-closed", p.bp03_guard, False)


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
