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
    p.provide("actor", "alice", "ca", "Lineage")
    p.provide("namespace", "ns1", "cn", "Lineage")
    p.provide("parent", "p1", "cp", "Lineage")
    return p


def currents(actor="ca", namespace="cn", parent="cp"):
    return {"actor": actor, "namespace": namespace, "parent": parent}


def evaluate(p, **kw):
    args = dict(actor="alice", producer="bob", namespace="ns1", parent="p1",
                producer_authorized=True, currents=currents(), roots_present=True)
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
def per_root_independent_currents():
    p = PriorInputs()
    p.provide("actor", "alice", "ca", "Lineage")
    p.provide("namespace", "ns1", "cn2", "Lineage")
    p.provide("parent", "p1", "cp3", "Lineage")
    d = evaluate(p, currents=currents(actor="ca", namespace="cn2", parent="cp3"))
    assert len(d) == 64


@case
def missing_roots_unknown():
    expect("unknown-roots", evaluate, PriorInputs(), roots_present=True)


@case
def unknown_prior_unknown():
    expect("unknown-roots", evaluate, new(), actor="carol")


@case
def stale_actor_prior_rejected():
    expect("stale-prior", evaluate, new(), currents=currents(actor="ca2"))


@case
def stale_namespace_prior_rejected():
    expect("stale-prior", evaluate, new(), currents=currents(namespace="cn2"))


@case
def stale_parent_prior_rejected():
    expect("stale-prior", evaluate, new(), currents=currents(parent="cp2"))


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
def unknown_kind_rejected():
    p = PriorInputs()
    expect("unknown-kind", p.provide, "product", "x", "c1", "Lineage")


@case
def duplicate_prior_idempotent_and_conflict():
    p = new()
    p.provide("actor", "alice", "ca", "Lineage")
    expect("prior-conflict", p.provide, "actor", "alice", "ca2", "Lineage")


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
