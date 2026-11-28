#!/usr/bin/env python3
"""CT372 reference-model tests. Run: python3 test_provisioning_future.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provisioning_future import FutureAcceptance, Rejection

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
def cover_named_positive_and_negative():
    p = FutureAcceptance()
    assert p.cover("actor_identity", "alice", ["missing-actor"]) is True


@case
def cover_requires_positive():
    expect("absent-positive", FutureAcceptance().cover, "actor_identity", "", ["fault"])


@case
def cover_requires_single_fault():
    expect("missing-single-fault-negative", FutureAcceptance().cover, "actor_identity", "alice", [])


@case
def cover_unknown_kind():
    expect("unknown-kind", FutureAcceptance().cover, "other", "alice", ["fault"])


@case
def unresolved_not_na():
    p = FutureAcceptance()
    assert p.unresolved(False, False) == "unresolved"
    assert p.unresolved(True, False) == "resolved"
    expect("na-not-allowed", p.unresolved, False, True)


@case
def non_admission_rejected():
    p = FutureAcceptance()
    expect("kernel-admission", p.non_admission, "content_check_executes_provisioning")
    expect("kernel-admission", p.non_admission, "new_kernel_type")
    assert p.non_admission("ordinary") is True


@case
def profile_does_not_select_design():
    p = FutureAcceptance()
    expect("profile-does-not-select", p.choose, "signature_suite", "ed25519")
    expect("unknown-design", p.choose, "other", "x")


@case
def prepare_creates_no_authority():
    p = FutureAcceptance()
    assert p.prepare(False, False, False) is True
    expect("prepare-creates-authority", p.prepare, True, False, False)
    expect("prepare-creates-authority", p.prepare, False, True, False)
    expect("prepare-creates-authority", p.prepare, False, False, True)


@case
def audit_only_by_append_authority():
    p = FutureAcceptance()
    assert p.audit_append("Audit Append Authority", False, False) is True
    expect("not-audit-authority", p.audit_append, "self", False, False)


@case
def audit_rejects_reversal_without_expected_missing():
    expect("audit-reverses-domain-fact", FutureAcceptance().audit_append,
           "Audit Append Authority", False, True)


@case
def prepare_and_audit_reject_none():
    p = FutureAcceptance()
    expect("absent-dimension", p.prepare, None, None, None)
    expect("absent-dimension", p.audit_append, "Audit Append Authority", None, None)


@case
def all_non_admitted_kinds_rejected():
    p = FutureAcceptance()
    for what in ("content_check_executes_provisioning", "content_check_certifies_source",
                 "content_check_issues_gate_result", "framework_private_root", "provisioning_request",
                 "genesis_authority", "new_actor_type", "new_kernel_type"):
        expect("kernel-admission", p.non_admission, what)


@case
def all_design_dimensions_refused():
    p = FutureAcceptance()
    for design in ("proof_encoding", "signature_suite", "certificate_hierarchy",
                   "root_configuration_schema", "public_port", "deployment_topology"):
        expect("profile-does-not-select", p.choose, design, "x")


@case
def audit_does_not_reverse_domain_fact():
    p = FutureAcceptance()
    assert p.audit_append("Audit Append Authority", True, False) is True
    expect("audit-reverses-domain-fact", p.audit_append, "Audit Append Authority", True, True)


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
