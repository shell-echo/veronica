#!/usr/bin/env python3
"""CT381 reference-model tests. Run: python3 test_grant_create.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grant_create import GrantCreate, Rejection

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


def issue(p, **over):
    args = dict(issuer="BP03 Authorization Authority", grant_type="WorkOrderCapabilityGrant",
                identity="g1", slot="wo1", payload_digest="d1", commercial_snapshot="cs1",
                actor="alice", target="wo1", source_cuts="cut1", purpose="p", boundary="b")
    args.update(over)
    return p.issue(**args)


@case
def normal_issue_and_replay():
    p = GrantCreate()
    assert len(issue(p)) == 64
    assert issue(p) == issue(p)


@case
def only_bp03_issues():
    expect("only-bp03-issues", issue, GrantCreate(), issuer="bp01")


@case
def unknown_grant_type():
    expect("unknown-grant-type", issue, GrantCreate(), grant_type="other")


@case
def absent_binding():
    expect("absent-dimension", issue, GrantCreate(), actor="")


@case
def slot_occupied_and_second_head():
    p = GrantCreate()
    issue(p)
    expect("slot-occupied", issue, p, identity="g2")
    expect("second-current-head", issue, p, payload_digest="d2")
    expect("second-current-head", issue, p, identity="g1", slot="wo2")


@case
def no_other_mint():
    p = GrantCreate()
    assert p.no_other_mint(False, False, False, False, False, False) is True
    for i in range(6):
        flags = [False] * 6; flags[i] = True
        expect("non-bp03-mint", p.no_other_mint, *flags)


@case
def alias_not_ref():
    expect("alias-not-ref", GrantCreate().alias_is_not_ref, True)


@case
def distinct_domains():
    p = GrantCreate()
    assert p.distinct_authority_domains("bp03:wo1", "bp01:wo1") is True
    expect("domains-not-distinct", p.distinct_authority_domains, "k", "k")


@case
def projection_no_expand():
    p = GrantCreate()
    assert p.projection_does_not_expand(False, False, False, False) is True
    for i in range(4):
        flags = [False] * 4; flags[i] = True
        expect("projection-expands-rights", p.projection_does_not_expand, *flags)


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
