#!/usr/bin/env python3
"""CT368 reference-model tests. Run: python3 test_provisioning.py (not -O)."""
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
    ledger.grant("kit", "BP03 Authorization Authority", "cur-1")
    return ledger


def expect(rejection, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except Rejection as e:
        assert str(e) == rejection, (str(e), rejection)
        return
    raise AssertionError("accepted: " + rejection)


@case
def normal_commit():
    ledger = new()
    d = ledger.local_commit("BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", True)
    assert len(d) == 64 and ledger.effects == 1


@case
def cross_owner_rejected():
    expect("cross-owner", new().local_commit, "other", "kit", {"a": 1}, "cur-1", True)


@case
def stale_current_rejected():
    expect("stale-current", new().local_commit, "BP03 Authorization Authority", "kit", {"a": 1}, "cur-0", True)


@case
def unknown_current_rejected():
    expect("unknown-current", new().local_commit, "BP03 Authorization Authority", "kit", {"a": 1}, None, True)


@case
def not_revalidated_rejected():
    expect("not-revalidated", new().local_commit, "BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", False)


@case
def unknown_grant_rejected():
    expect("unknown-grant", new().local_commit, "BP03 Authorization Authority", "missing", {"a": 1}, "cur-1", True)


@case
def duplicate_grant_same_is_idempotent():
    ledger = new()
    ledger.grant("kit", "BP03 Authorization Authority", "cur-1")
    assert ledger.grants["kit"] == ("BP03 Authorization Authority", "cur-1")


@case
def non_bp03_grant_rejected():
    expect("not-bp03-writer", new().grant, "kit", "other", "cur-9")


@case
def grant_conflict_rejected():
    ledger = new()
    expect("grant-conflict", ledger.grant, "kit", "BP03 Authorization Authority", "cur-9")


@case
def replay_same_result_no_second_effect():
    ledger = new()
    d1 = ledger.local_commit("BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", True)
    d2 = ledger.local_commit("BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", True)
    assert d1 == d2 and ledger.effects == 1


@case
def conflicting_commit_rejected():
    ledger = new()
    ledger.local_commit("BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", True)
    expect("conflicting-commit", ledger.local_commit, "BP03 Authorization Authority", "kit", {"a": 2}, "cur-1", True)


@case
def retry_unknown_then_committed():
    ledger = new()
    assert ledger.retry("BP03 Authorization Authority", "kit") == "unknown"
    d = ledger.local_commit("BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", True)
    assert ledger.retry("BP03 Authorization Authority", "kit") == d


@case
def delivery_exact_consumer():
    ledger = new()
    assert ledger.deliver("consumer", "consumer", ["S088"], False) is True
    expect("wrong-consumer", ledger.deliver, "other", "consumer", ["S088"], False)


@case
def delivery_domain_authority_rejected():
    expect("delivery-confers-domain-authority", new().deliver, "consumer", "consumer", ["S088"], True)


@case
def delivery_revoked_input_rejected():
    ledger = new()
    ledger.revoke("kit")
    expect("revoked-input", ledger.deliver, "consumer", "consumer", ["S088"], False, ("kit",))


@case
def recovery_requires_authorization():
    ledger = new()
    d = ledger.local_commit("BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", True)
    expect("recovery-unauthorized", ledger.recover, "self")
    assert ledger.recover("independent-governance") == {"kit": d}


@case
def recovery_does_not_reuse_revoked_grant():
    ledger = new()
    ledger.local_commit("BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", True)
    ledger.revoke("kit")
    expect("revoked", ledger.local_commit, "BP03 Authorization Authority", "kit", {"a": 1}, "cur-1", True)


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
