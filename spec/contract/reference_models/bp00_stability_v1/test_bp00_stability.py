#!/usr/bin/env python3
"""CT397 reference-model tests. Run: python3 test_bp00_stability.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp00_stability import StabilityLineage, Rejection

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
def tiers():
    p = StabilityLineage()
    assert len(p.tier("concept", "kernel_core", "kernel_core")) == 64
    expect("unknown-tier", p.tier, "concept", "unknown", "kernel_core")


@case
def admission_orthogonal():
    p = StabilityLineage()
    assert p.admission_orthogonal_tier("kernel_core", "adapter_private") != p.admission_orthogonal_tier(
        "adapter_private", "kernel_core")


@case
def lineage():
    p = StabilityLineage()
    assert len(p.lineage("subject", "r1", "cut1")) == 64
    expect("absent-dimension", p.lineage, "subject", None, "cut1")


@case
def identity_stable():
    p = StabilityLineage()
    assert p.identity_stable("id", "r1", False) is True
    expect("identity-must-stay-stable", p.identity_stable, "id", "r1", True)


@case
def hypothesis_report():
    p = StabilityLineage()
    assert p.hypothesis_report(True, True, False) is True
    expect("report-not-current", p.hypothesis_report, False, True, False)
    expect("self-claim-not-authority", p.hypothesis_report, True, True, True)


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
