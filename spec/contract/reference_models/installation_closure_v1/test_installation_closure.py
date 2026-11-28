#!/usr/bin/env python3
"""CT376 reference-model tests. Run: python3 test_installation_closure.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installation_closure import ClosureAudit, Rejection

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


def close(p, **over):
    args = dict(owner="Lineage Authority", delegation_current=True, material_current=True,
                claim_continuity=True, lineage_current=True, bp03_current=True,
                result_committed=True, durable=True, reversible=False)
    args.update(over)
    return p.close(**args)


def audit(p, **over):
    args = dict(auditor="Audit Append Authority", authenticated=True, exact_metadata=True,
                lawful=True, future_oad_required=False, creates_root=False, input_available=True,
                transport_receipt_only=False, changes_seed=False)
    args.update(over)
    return p.audit_append(**args)


@case
def normal_close_and_audit():
    p = ClosureAudit()
    assert len(close(p)) == 64
    assert audit(p) is True


@case
def close_stale_or_absent():
    expect("stale-current", close, ClosureAudit(), delegation_current=False)
    expect("absent-dimension", close, ClosureAudit(), bp03_current=None)


@case
def close_requires_committed_durable_irreversible():
    expect("result-not-committed", close, ClosureAudit(), result_committed=False)
    expect("not-durable", close, ClosureAudit(), durable=False)
    expect("closure-reversible", close, ClosureAudit(), reversible=True)


@case
def none_flags_rejected():
    expect("absent-dimension", close, ClosureAudit(), reversible=None)
    expect("absent-dimension", close, ClosureAudit(), result_committed=None)
    expect("absent-dimension", close, ClosureAudit(), durable=None)
    for key in ("future_oad_required", "creates_root", "transport_receipt_only", "changes_seed"):
        expect("absent-dimension", audit, ClosureAudit(), **{key: None})
    expect("absent-dimension", ClosureAudit().review, True, None, None, None)


@case
def audit_lawful_and_metadata_required():
    expect("audit-rejected", audit, ClosureAudit(), lawful=False)
    expect("audit-rejected", audit, ClosureAudit(), exact_metadata=False)


@case
def bp03_owner_close():
    p = ClosureAudit()
    assert len(close(p, owner="BP03 Authorization Authority")) == 64


@case
def close_unknown_owner():
    expect("unknown-owner", close, ClosureAudit(), owner="other")


@case
def audit_only_audit_authority():
    expect("not-audit-authority", audit, ClosureAudit(), auditor="self")


@case
def audit_rejects_receipt_future_oad_root_seed():
    expect("receipt-not-audit", audit, ClosureAudit(), transport_receipt_only=True)
    expect("future-oad-required", audit, ClosureAudit(), future_oad_required=True)
    expect("audit-creates-root", audit, ClosureAudit(), creates_root=True)
    expect("audit-changes-seed", audit, ClosureAudit(), changes_seed=True)
    expect("handoff-incomplete", audit, ClosureAudit(), input_available=False)


@case
def audit_absent_or_unauthenticated():
    expect("absent-dimension", audit, ClosureAudit(), authenticated=None)
    expect("audit-rejected", audit, ClosureAudit(), authenticated=False)


@case
def review_binding_private_not_kernel():
    p = ClosureAudit()
    assert p.review(True, False, False, False) is True
    expect("new-kernel-id", p.review, True, True, False, False)
    expect("design-selected", p.review, True, False, True, False)
    expect("new-kernel-type", p.review, True, False, False, True)
    expect("binding-not-private", p.review, False, False, False, False)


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
