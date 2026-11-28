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
    for t in ("application_facing_stable", "public_extension_stable", "internal_governed",
              "persistent_internal", "experimental", "adapter_private"):
        assert len(p.tier("c-" + t, t, "kernel_core")) == 64
    expect("unknown-tier-or-class", p.tier, "c", "kernel_core", "kernel_core")


@case
def concept_multiple_tiers():
    p = StabilityLineage()
    p.tier("c", "internal_governed", "kernel_core")
    expect("concept-multiple-tiers-or-classes", p.tier, "c", "experimental", "kernel_core")
    expect("concept-multiple-tiers-or-classes", p.tier, "c", "internal_governed", "post_freeze")


@case
def admission_orthogonal():
    p = StabilityLineage()
    same_tier = p.admission_orthogonal_tier("kernel_core", "internal_governed")
    other_class = p.admission_orthogonal_tier("post_freeze", "internal_governed")
    assert same_tier != other_class


@case
def lineage():
    p = StabilityLineage()
    assert len(p.lineage("space", "owner", "id", "r1")) == 64
    assert len(p.lineage("space", "owner", "id")) == 64
    expect("absent-dimension", p.lineage, "space", "owner", None)


@case
def identity_stable():
    p = StabilityLineage()
    assert p.identity_stable("id", "r1", "r1", "id") is True
    assert p.identity_stable("id", "r1", "r2", "id-new") is True
    expect("new-revision-requires-new-identity", p.identity_stable, "id", "r1", "r2", "id")


@case
def hypothesis_report():
    p = StabilityLineage()
    assert len(p.hypothesis_report(True, False, "h1", "adr-r1", "basis", "env", "obs",
                                   "inconclusive")) == 64
    expect("report-not-current", p.hypothesis_report, False, False, "h1", "adr-r1", "basis",
           "env", "obs", "inconclusive")
    expect("self-claim-not-authority", p.hypothesis_report, True, True, "h1", "adr-r1", "basis",
           "env", "obs", "inconclusive")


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
