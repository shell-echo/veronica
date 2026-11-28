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
    p.admit_actor("alice", "alice", "Lineage")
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
def absent_dimensions_rejected():
    p = BeforePrepare()
    expect("absent-dimension", p.admit_actor, None, None, "Lineage")
    expect("absent-dimension", new().grant_write, None, None, None, "BP03 Authorization Authority")
    expect("absent-dimension", new().check_write, None, None, None, False, False)
    expect("absent-dimension", new().first_trust, None, True, "BP03 Authorization Authority", False)


@case
def admitted_actor_cannot_use_other_actor_permit():
    p = new()
    p.admit_actor("bob", "bob", "Lineage")
    expect("unknown-operation", p.check_write, "bob", "provision", "p1", False, False)


@case
def single_dimension_absent_rejected():
    p = new()
    assert p.check_write("alice", "provision", "p1", False, False)
    expect("absent-dimension", p.admit_actor, "alice", None, "Lineage")
    expect("absent-dimension", p.grant_write, "alice", None, "p1", "BP03 Authorization Authority")
    expect("absent-dimension", p.grant_write, "alice", "provision", None, "BP03 Authorization Authority")


@case
def unknown_actor_rejected():
    expect("unknown-actor", new().check_write, "bob", "provision", "p1", False, False)


@case
def unknown_operation_rejected():
    expect("unknown-operation", new().check_write, "alice", "other-operation", "p1", False, False)


@case
def stale_permit_rejected():
    expect("stale-permit", new().check_write, "alice", "provision", "p2", False, False)


@case
def target_binding_before_roots_rejected():
    expect("target-binding-before-roots", new().check_write, "alice", "provision", "p1", False, True)


@case
def provider_subject_substitution_rejected():
    p = BeforePrepare()
    expect("actor-substitution", p.admit_actor, "provider-subject", "alice", "Lineage")


@case
def certificate_name_substitution_rejected():
    p = BeforePrepare()
    expect("actor-substitution", p.admit_actor, "CN=alice", "alice", "Lineage")


@case
def process_identity_substitution_rejected():
    p = BeforePrepare()
    expect("actor-substitution", p.admit_actor, "uid=1000", "alice", "Lineage")


@case
def service_label_substitution_rejected():
    p = BeforePrepare()
    expect("actor-substitution", p.admit_actor, "svc:alice", "alice", "Lineage")


@case
def non_lineage_actor_rejected():
    p = BeforePrepare()
    expect("not-lineage", p.admit_actor, "alice", "alice", "self")


@case
def non_bp03_permit_rejected():
    p = BeforePrepare()
    p.admit_actor("alice", "alice", "Lineage")
    expect("not-bp03-permit", p.grant_write, "alice", "provision", "p1", "self")


@case
def permit_conflict_rejected():
    p = new()
    expect("permit-conflict", p.grant_write, "alice", "provision", "p2", "BP03 Authorization Authority")


@case
def first_trust_requires_actor_and_bp03():
    p = new()
    assert p.first_trust("alice", True, "BP03 Authorization Authority", False) is True
    expect("unknown-actor", p.first_trust, "bob", True, "BP03 Authorization Authority", False)
    expect("not-bp03-authorization", p.first_trust, "alice", True, "self", False)
    expect("unknown-authorization", p.first_trust, "alice", False, "BP03 Authorization Authority", False)
    expect("target-binding-before-roots", p.first_trust, "alice", True, "BP03 Authorization Authority", True)


@case
def producer_cannot_create_new_identity():
    p = new()
    assert p.allocate_producer(False) is True
    expect("producer-new-identity", p.allocate_producer, True)


@case
def provenance_requires_independent_root():
    p = new()
    assert p.provenance(["root"], False, False) is True
    expect("unresolved-root", p.provenance, [], False, False)
    expect("target-recursion", p.provenance, ["root"], True, False)
    expect("target-recursion", p.provenance, ["root"], False, True)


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
