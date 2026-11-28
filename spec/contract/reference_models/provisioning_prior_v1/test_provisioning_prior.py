#!/usr/bin/env python3
"""CT369 reference-model tests. Run: python3 test_provisioning_prior.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provisioning_prior import PriorInputs, Rejection

CASES = []


def case(fn):
    CASES.append(fn)
    return fn


def new():
    p = PriorInputs()
    p.provide("actor", "alice", "c1", "Lineage")
    p.provide("namespace", "ns1", "c1", "Lineage")
    p.provide("parent", "p1", "c1", "Lineage")
    return p


def evaluate(p, **kw):
    args = dict(actor="alice", producer="bob", namespace="ns1", parent="p1",
                producer_authorized=True, current="c1", roots_present=True)
    args.update(kw)
    return p.evaluate(**args)


def expect(code, fn, *a, **k):
    try:
        fn(*a, **k)
    except Rejection as e:
        assert str(e) == code, (str(e), code)
        return
    raise AssertionError("accepted: " + code)


@case
def normal_evaluate():
    p = new()
    assert len(evaluate(p)) == 64 and len(p.evaluations) == 1


@case
def missing_roots_unknown():
    expect("unknown-roots", evaluate, new(), roots_present=False)


@case
def unknown_prior_unknown():
    expect("unknown-roots", evaluate, new(), actor="carol")


@case
def stale_prior_rejected():
    expect("stale-prior", evaluate, new(), current="c2")


@case
def producer_unauthorized():
    expect("producer-unauthorized", evaluate, new(), producer_authorized=False)


@case
def self_supply_rejected():
    expect("self-supply", evaluate, new(), producer="alice")


@case
def namespace_mismatch_rejected():
    expect("unknown-roots", evaluate, new(), namespace="ns2")


@case
def parent_mismatch_rejected():
    expect("unknown-roots", evaluate, new(), parent="p2")


@case
def non_lineage_source_rejected():
    p = PriorInputs()
    expect("not-lineage-source", p.provide, "actor", "x", "c1", "self")


@case
def duplicate_prior_idempotent_and_conflict():
    p = new()
    p.provide("actor", "alice", "c1", "Lineage")
    expect("prior-conflict", p.provide, "actor", "alice", "c2", "Lineage")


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
