#!/usr/bin/env python3
"""CT368 reference-model tests: normal/negative/unknown/replay. Run: python3 test_provisioning.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provisioning import ProvisioningLedger, Rejection

CASES = []


def case(fn):
    CASES.append(fn)
    return fn


def new():
    ledger = ProvisioningLedger()
    ledger.grant("kit", "installer", "cur-1")
    return ledger


@case
def normal_commit():
    ledger = new()
    d = ledger.local_commit("installer", "kit", {"a": 1}, "cur-1", True)
    assert len(d) == 64 and ledger.effects == 1


@case
def cross_owner_rejected():
    ledger = new()
    try:
        ledger.local_commit("other", "kit", {"a": 1}, "cur-1", True)
    except Rejection as e:
        assert str(e) == "cross-owner"
    else:
        raise AssertionError("cross-owner accepted")
    assert ledger.effects == 0


@case
def stale_current_rejected():
    ledger = new()
    try:
        ledger.local_commit("installer", "kit", {"a": 1}, "cur-0", True)
    except Rejection as e:
        assert str(e) == "stale-current"
    else:
        raise AssertionError("stale accepted")


@case
def not_revalidated_rejected():
    ledger = new()
    try:
        ledger.local_commit("installer", "kit", {"a": 1}, "cur-1", False)
    except Rejection as e:
        assert str(e) == "not-revalidated"
    else:
        raise AssertionError("unrevalidated accepted")


@case
def unknown_grant_rejected():
    ledger = new()
    try:
        ledger.local_commit("installer", "missing", {"a": 1}, "cur-1", True)
    except Rejection as e:
        assert str(e) == "unknown-grant"
    else:
        raise AssertionError("unknown grant accepted")


@case
def replay_same_result_no_second_effect():
    ledger = new()
    d1 = ledger.local_commit("installer", "kit", {"a": 1}, "cur-1", True)
    d2 = ledger.local_commit("installer", "kit", {"a": 1}, "cur-1", True)
    assert d1 == d2 and ledger.effects == 1


@case
def conflicting_commit_rejected():
    ledger = new()
    ledger.local_commit("installer", "kit", {"a": 1}, "cur-1", True)
    try:
        ledger.local_commit("installer", "kit", {"a": 2}, "cur-1", True)
    except Rejection as e:
        assert str(e) == "conflicting-commit"
    else:
        raise AssertionError("conflicting commit accepted")
    assert ledger.effects == 1


@case
def retry_unknown_then_committed():
    ledger = new()
    assert ledger.retry("installer", "kit") == "unknown"
    d = ledger.local_commit("installer", "kit", {"a": 1}, "cur-1", True)
    assert ledger.retry("installer", "kit") == d


@case
def delivery_selected_inputs_only():
    ledger = new()
    assert ledger.deliver("consumer", ["S088"], False) is True
    assert ledger.deliveries == [("consumer", ("S088",))]


@case
def delivery_domain_authority_rejected():
    ledger = new()
    try:
        ledger.deliver("consumer", ["S088"], True)
    except Rejection as e:
        assert str(e) == "delivery-confers-domain-authority"
    else:
        raise AssertionError("domain authority granted")
    assert ledger.deliveries == []


@case
def recovery_preserves_committed_not_revoked_grant():
    ledger = new()
    d = ledger.local_commit("installer", "kit", {"a": 1}, "cur-1", True)
    ledger.revoke("kit")
    assert ledger.recover() == {"kit": d}
    try:
        ledger.local_commit("installer", "kit", {"a": 1}, "cur-1", True)
    except Rejection as e:
        assert str(e) == "revoked"
    else:
        raise AssertionError("revoked grant reused")


def main():
    failed = 0
    for fn in CASES:
        try:
            fn()
        except Exception as e:  # noqa: BLE001 - report exact failing case
            failed += 1
            print("FAIL", fn.__name__, type(e).__name__, e)
        else:
            print("PASS", fn.__name__)
    print("TOTAL", len(CASES), "FAILED", failed)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
