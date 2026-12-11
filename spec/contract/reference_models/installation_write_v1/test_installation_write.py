#!/usr/bin/env python3
"""CT373 reference-model tests. Run: python3 test_installation_write.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installation_write import InitialWrite, Rejection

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


def new():
    p = InitialWrite()
    p.mandate("inst1", "external-commissioning", ("manage-policy", "s1"))
    return p


@case
def normal_identity_and_policy():
    p = new()
    assert len(p.initial_identity("inst1", "Lineage Authority", "alice", "c1")) == 64
    assert len(p.initial_policy("inst1", "BP03 Authorization Authority", ["manage-policy"], ["s1"])) == 64


@case
def identity_only_lineage():
    expect("identity-not-lineage", new().initial_identity, "inst1", "provider", "alice", "c1")


@case
def policy_only_bp03():
    expect("policy-not-bp03", new().initial_policy, "inst1", "provider", ["manage-policy"], ["s1"])


@case
def policy_cannot_widen_mandate():
    expect("policy-widening", new().initial_policy, "inst1", "BP03 Authorization Authority", ["extra"], ["s1"])


@case
def unknown_mandate_rejected():
    p = InitialWrite()
    expect("unknown-mandate", p.initial_identity, "inst1", "Lineage Authority", "alice", "c1")


@case
def absent_dimensions_rejected():
    p = new()
    expect("absent-dimension", p.mandate, None, None, None)
    expect("absent-dimension", p.initial_identity, "inst1", "Lineage Authority", None, "c1")
    expect("absent-dimension", p.initial_policy, "inst1", "BP03 Authorization Authority", ["manage-policy"], [])


@case
def mandate_conflict_rejected():
    p = new()
    expect("mandate-conflict", p.mandate, "inst1", "other", ("x",))


@case
def cross_owner_commit_rejected():
    p = new()
    assert p.local_commit("Lineage Authority", "inst1", "lineage", {"a": 1}) is True
    expect("cross-owner", p.local_commit, "Lineage Authority", "inst1", "bp03", {"a": 1})
    expect("bp03-marks-other-owner-done", p.local_commit, "BP03 Authorization Authority", "inst1", "lineage", {"a": 1})


@case
def bp03_cannot_mark_other_owner_done():
    expect("bp03-marks-other-owner-done", new().local_commit, "BP03 Authorization Authority", "inst1", "lineage", {})


@case
def lineage_cannot_write_audit_kind():
    expect("unknown-kind", new().local_commit, "Lineage Authority", "inst1", "audit", {})


@case
def bp03_cannot_write_audit_kind():
    expect("unknown-kind", new().local_commit, "BP03 Authorization Authority", "inst1", "audit", {})


@case
def unknown_kind_rejected():
    expect("unknown-kind", new().local_commit, "Lineage Authority", "inst1", "foo", {})


@case
def commit_requires_mandate():
    expect("unknown-mandate", InitialWrite().local_commit, "Lineage Authority", "nosuch", "lineage", {})


@case
def policy_scopes_cannot_exceed_mandate():
    expect("policy-widening", new().initial_policy, "inst1", "BP03 Authorization Authority",
           ["manage-policy"], ["outside-scope"])


@case
def commit_conflict_rejected():
    p = new()
    p.local_commit("Lineage Authority", "inst1", "lineage", {"a": 1})
    expect("commit-conflict", p.local_commit, "Lineage Authority", "inst1", "lineage", {"a": 2})


@case
def staged_not_ordinary():
    expect("staged-not-ordinary", new().ordinary_use, "inst1", True)
    assert new().ordinary_use("inst1", False) is True


@case
def revalidate_current_dimensions():
    p = new()
    assert p.revalidate("Lineage Authority", True, True, True) is True
    expect("stale-delegation", p.revalidate, "Lineage Authority", False, True, True)
    expect("stale-material", p.revalidate, "Lineage Authority", True, False, True)
    expect("claim-discontinuity", p.revalidate, "Lineage Authority", True, True, False)
    expect("absent-dimension", p.revalidate, "Lineage Authority", None, True, True)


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
