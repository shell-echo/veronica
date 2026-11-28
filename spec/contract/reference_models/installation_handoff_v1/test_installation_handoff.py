#!/usr/bin/env python3
"""CT375 reference-model tests. Run: python3 test_installation_handoff.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installation_handoff import Handoff, Rejection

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


def consume(p, **over):
    args = dict(consumer="c1", expected_consumer="c1", lineage_current=True, bp03_current=True,
                lineage_closure=True, bp03_closure=True, claim=True, publication=True,
                audits=[True, True])
    args.update(over)
    return p.consume(**args)


@case
def normal_consume():
    assert len(consume(Handoff())) == 64


@case
def wrong_consumer_rejected():
    expect("wrong-consumer", consume, Handoff(), consumer="c2")


@case
def each_single_fault_rejected():
    for over in ({"lineage_current": False}, {"bp03_current": False},
                 {"lineage_closure": False}, {"bp03_closure": False},
                 {"claim": False}, {"publication": False}, {"audits": [True, False]}):
        expect("handoff-not-converged", consume, Handoff(), **over)


@case
def unknown_handoff_rejected():
    expect("unknown-handoff", consume, Handoff(), publication=None)
    expect("unknown-handoff", consume, Handoff(), audits=[])


@case
def revalidate_boundaries():
    p = Handoff()
    a = p.revalidate("Lineage Authority", "handoff_read", True, True, True, True, True)
    assert a == p.revalidate("Lineage Authority", "handoff_read", True, True, True, True, True)
    b = p.revalidate("Lineage Authority", "handoff_read", "a", "b", "c", "d", "e")
    assert a != b
    c = p.revalidate("Lineage Authority", "handoff", True, True, True, True, True)
    assert a != c
    expect("unknown-boundary", p.revalidate, "Lineage Authority", "other", True, True, True, True, True)


@case
def revalidate_stale_rejected():
    expect("stale-current", Handoff().revalidate, "Lineage Authority", "handoff", False, True, True, True, True)
    expect("absent-dimension", Handoff().revalidate, "Lineage Authority", "handoff", None, True, True, True, True)


@case
def final_read_exact_recipient_and_representation():
    p = Handoff()
    assert p.final_read("r1", "r1", ["repr-1"], ["repr-1"], "read") is True
    expect("wrong-recipient", p.final_read, "r2", "r1", ["repr-1"], ["repr-1"], "read")
    expect("representation-mismatch", p.final_read, "r1", "r1", ["repr-2"], ["repr-1"], "read")
    expect("representation-mismatch", p.final_read, "r1", "r1", [], [], "read")


@case
def final_read_only_read_privilege():
    p = Handoff()
    for privilege in (None, "write", "general-read", "admin"):
        expect("final-read-not-privileged", p.final_read, "r1", "r1", ["repr-1"], ["repr-1"], privilege)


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
