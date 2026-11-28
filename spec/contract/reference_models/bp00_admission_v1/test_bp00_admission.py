#!/usr/bin/env python3
"""CT394 reference-model tests. Run: python3 test_bp00_admission.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp00_admission import AdmissionMatrix, Rejection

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
def classify_four_classes():
    p = AdmissionMatrix()
    for c in ("kernel_core", "platform_governance", "post_freeze", "adapter_private"):
        assert len(p.classify("concept", c)) == 64
    expect("unknown-class", p.classify, "concept", "other")


@case
def move_requires_adr():
    p = AdmissionMatrix()
    assert p.move_requires_adr("kernel_core", "post_freeze", True) is True
    expect("cross-class-move-requires-adr", p.move_requires_adr, "kernel_core", "post_freeze", False)


@case
def consumers_and_writers():
    p = AdmissionMatrix()
    assert len(p.consumers(["a", "b"])) == 64
    expect("consumers-required", p.consumers, [])
    assert p.writers_not_merged(["w1", "w2"]) is True
    expect("writers-merged", p.writers_not_merged, ["w1", "w1"])


@case
def schemas_not_frozen():
    p = AdmissionMatrix()
    assert p.evidence_only(False) is True
    expect("schemas-not-frozen-here", p.evidence_only, True)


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
