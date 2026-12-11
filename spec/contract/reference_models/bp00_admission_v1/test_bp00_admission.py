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
def four_classes_mutually_exclusive():
    p = AdmissionMatrix()
    for c in ("kernel_core", "platform_governance", "post_freeze", "adapter_private_or_removed"):
        assert len(p.classify("concept-" + c, c)) == 64
    expect("unknown-class", p.classify, "concept", "other")
    p.classify("same", "kernel_core")
    expect("class-mutually-exclusive", p.classify, "same", "adapter_private_or_removed")


@case
def move_requires_bp00_adr():
    p = AdmissionMatrix()
    assert p.move_requires_adr("kernel_core", "kernel_core", None, None) is True
    assert p.move_requires_adr("kernel_core", "post_freeze", "adr-1", "BP00") is True
    expect("cross-class-move-requires-bp00-adr", p.move_requires_adr, "kernel_core", "post_freeze", "adr-1", "BP01")
    expect("cross-class-move-requires-bp00-adr", p.move_requires_adr, "kernel_core", "post_freeze", "", "BP00")


@case
def consumers_none_allowed():
    p = AdmissionMatrix()
    assert len(p.consumers([])) == 64
    assert len(p.consumers(["a"])) == 64


@case
def writers_not_merged():
    p = AdmissionMatrix()
    assert p.writers_not_merged(["authority-a"], "authority-a") is True
    assert p.writers_not_merged(["authority-a", "authority-b"], "authority-a") is True
    expect("writers-merged", p.writers_not_merged, ["authority-a", "authority-b"], "merged")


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
