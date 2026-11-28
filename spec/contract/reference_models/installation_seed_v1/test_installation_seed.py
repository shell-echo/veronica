#!/usr/bin/env python3
"""CT374 reference-model tests. Run: python3 test_installation_seed.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installation_seed import DIMS, InstallationMandate, Rejection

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


def dims():
    return {d: d + "-v1" for d in DIMS}


def new():
    p = InstallationMandate()
    p.designate("external-commissioning", "external-delegation", True)
    p.bind(dims())
    return p


@case
def normal_designate_bind_check():
    p = new()
    assert p.one_installation(1) is True
    d1 = p.check("Lineage Authority", dims())
    d2 = p.check("BP03 Authorization Authority", dims())
    assert len(d1) == 64 and len(d2) == 64 and d1 != d2


@case
def no_delegation_from_repo_or_key():
    p = InstallationMandate()
    for source in ("repo-ownership", "installation-access", "env", "path", "key-possession",
                   "provider-admin", "self-signed"):
        expect("delegation-not-provided", p.designate, "a", source, True)


@case
def designation_must_be_independent():
    expect("designation-not-independent", InstallationMandate().designate, "a", "external-delegation", False)


@case
def missing_dimension_not_wildcard():
    p = InstallationMandate()
    p.designate("a", "external-delegation", True)
    d = dims(); d["validity"] = "*"
    expect("missing-dimension", p.bind, d)
    e = dims(); del e["validity"]
    expect("missing-dimension", p.bind, e)


@case
def mismatch_rejected():
    p = new()
    d = dims(); d["environment"] = "other"
    expect("dimension-mismatch", p.check, "Lineage Authority", d)
    expect("dimension-mismatch", p.check, "BP03 Authorization Authority", d)


@case
def check_requires_authority_and_mandate():
    expect("no-authority", InstallationMandate().check, "Lineage Authority", dims())
    p = InstallationMandate()
    p.designate("a", "external-delegation", True)
    expect("no-mandate", p.check, "Lineage Authority", dims())


@case
def unknown_owner_rejected():
    expect("unknown-owner", new().check, "other", dims())


@case
def one_installation_only():
    p = new()
    expect("not-one-installation", p.one_installation, 2)
    expect("not-one-installation", p.one_installation, 0)


@case
def claim_one_use_and_conflict():
    p = new()
    assert p.claim("Lineage Authority", "c1", {"seed": 1}) is True
    assert p.claim("Lineage Authority", "c1", {"seed": 1}) is True
    expect("claim-conflict", p.claim, "Lineage Authority", "c1", {"seed": 2})


@case
def seed_requires_claim_authority_and_uninitialized():
    p = new()
    p.claim("Lineage Authority", "c1", {"seed": 1})
    assert p.seed("Lineage Authority", "c1", {"seed": 1}, True) is True
    expect("claim-consumed", p.seed, "Lineage Authority", "c1", {"seed": 1}, True)
    expect("unknown-claim", p.seed, "Lineage Authority", "c2", {"seed": 1}, True)
    expect("claim-payload-mismatch", p.seed, "Lineage Authority", "c1", {"seed": 2}, True)
    p.claim("BP03 Authorization Authority", "c3", {"seed": 3})
    expect("not-truly-uninitialized", p.seed, "BP03 Authorization Authority", "c3", {"seed": 3}, False)


@case
def seed_requires_designated_authority():
    p = InstallationMandate()
    p.claim("Lineage Authority", "c1", {"seed": 1})
    expect("no-authority", p.seed, "Lineage Authority", "c1", {"seed": 1}, True)
    q = InstallationMandate()
    q.designate("a", "external-delegation", True)
    q.claim("Lineage Authority", "c1", {"seed": 1})
    expect("no-mandate", q.seed, "Lineage Authority", "c1", {"seed": 1}, True)


@case
def rebind_different_mandate_rejected():
    p = new()
    d = dims(); d["environment"] = "other"
    expect("mandate-conflict", p.bind, d)
    assert p.bind(dims()) is True


@case
def authority_conflict_rejected():
    p = new()
    expect("authority-conflict", p.designate, "other", "external-delegation", True)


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
