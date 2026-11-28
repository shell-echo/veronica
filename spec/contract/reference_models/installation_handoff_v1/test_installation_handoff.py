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
                closure=True, claim=True, publication=True, audits=True)
    args.update(over)
    return p.consume(**args)


@case
def normal_consume():
    assert len(consume(Handoff())) == 64


@case
def wrong_consumer_rejected():
    expect("wrong-consumer", consume, Handoff(), consumer="c2")


@case
def stale_handoff_rejected():
    expect("handoff-not-converged", consume, Handoff(), closure=False)


@case
def unknown_handoff_rejected():
    expect("unknown-handoff", consume, Handoff(), publication=None)


@case
def revalidate_all_current():
    p = Handoff()
    assert p.revalidate("Lineage Authority", True, True, True, True, True) is True
    assert p.revalidate("BP03 Authorization Authority", True, True, True, True, True) is True


@case
def revalidate_stale_rejected():
    expect("stale-current", Handoff().revalidate, "Lineage Authority", False, True, True, True, True)
    expect("absent-dimension", Handoff().revalidate, "Lineage Authority", None, True, True, True, True)


@case
def final_read_exact_recipient_and_representation():
    p = Handoff()
    assert p.final_read("r1", "r1", ["repr-1"], ["repr-1"], "read") is True
    expect("wrong-recipient", p.final_read, "r2", "r1", ["repr-1"], ["repr-1"], "read")
    expect("representation-mismatch", p.final_read, "r1", "r1", ["repr-2"], ["repr-1"], "read")


@case
def final_read_no_write_or_general():
    p = Handoff()
    expect("final-read-not-privileged", p.final_read, "r1", "r1", ["repr-1"], ["repr-1"], "write")
    expect("final-read-not-privileged", p.final_read, "r1", "r1", ["repr-1"], ["repr-1"], "general-read")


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
