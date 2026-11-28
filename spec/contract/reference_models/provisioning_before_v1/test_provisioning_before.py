#!/usr/bin/env python3
"""CT371 reference-model tests. Run: python3 test_provisioning_before.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provisioning_before import BeforePrepare, Rejection

CASES = []


def case(fn):
    CASES.append(fn)
    return fn


def new():
    p = BeforePrepare()
    p.admit_actor("alice", "alice", "c1", "Lineage")
    p.grant_write("alice", "provision", "p1", "BP03 Authorization Authority")
    return p


def expect(code, fn, *a, **k):
    try:
        fn(*a, **k)
    except Rejection as e:
        assert str(e) == code, (str(e), code)
        return
    raise AssertionError("accepted: " + code)


@case
def normal_write():
    p = new()
    assert len(p.check_write("alice", "provision", "p1", False, False)) == 64


@case
def authentication_does_not_grant_write():
    expect("auth-does-not-grant-write", new().check_write, "alice", "provision", "p1", True, False)


@case
def unknown_actor_rejected():
    expect("unknown-actor", new().check_write, "bob", "provision", "p1", False, False)


@case
def stale_permit_rejected():
    expect("stale-permit", new().check_write, "alice", "provision", "p2", False, False)


@case
def target_binding_before_roots_rejected():
    expect("target-binding-before-roots", new().check_write, "alice", "provision", "p1", False, True)


@case
def actor_substitution_rejected():
    p = BeforePrepare()
    expect("actor-substitution", p.admit_actor, "provider-subject", "alice", "c1", "Lineage")


@case
def non_lineage_actor_rejected():
    p = BeforePrepare()
    expect("not-lineage", p.admit_actor, "alice", "alice", "c1", "self")


@case
def non_bp03_permit_rejected():
    p = BeforePrepare()
    expect("not-bp03-permit", p.grant_write, "alice", "provision", "p1", "self")


@case
def first_trust_requires_authorization():
    expect("unknown-authorization", new().first_trust, False, False)
    assert new().first_trust(True, False) is True


@case
def producer_cannot_create_new_identity():
    p = new()
    assert p.allocate_producer(False) is True
    expect("producer-new-identity", p.allocate_producer, True)


@case
def provenance_requires_independent_root():
    expect("unresolved-root", new().provenance, [], False)
    expect("target-recursion", new().provenance, ["root"], True)
    assert new().provenance(["root"], False) is True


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
