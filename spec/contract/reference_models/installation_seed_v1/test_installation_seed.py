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
    return p


@case
def normal_designate_and_check():
    p = new()
    assert p.one_installation(1) is True
    assert len(p.check("Lineage Authority", dims())) == 64
    assert len(p.check("BP03 Authorization Authority", dims())) == 64


@case
def no_delegation_from_repo_or_key():
    p = InstallationMandate()
    for source in ("repo-ownership", "key-possession", "provider-admin", "self-signed"):
        expect("delegation-not-provided", p.designate, "a", source, True)


@case
def designation_must_be_independent():
    expect("designation-not-independent", InstallationMandate().designate, "a", "external-delegation", False)


@case
def missing_dimension_not_wildcard():
    d = dims(); del d["validity"]
    expect("missing-dimension", new().check, "Lineage Authority", d)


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
def seed_requires_claim_and_uninitialized():
    p = new()
    p.claim("Lineage Authority", "c1", {"seed": 1})
    assert p.seed("Lineage Authority", "c1", {"seed": 1}, True) is True
    expect("unknown-claim", p.seed, "Lineage Authority", "c2", {"seed": 1}, True)
    expect("claim-payload-mismatch", p.seed, "Lineage Authority", "c1", {"seed": 2}, True)
    expect("not-truly-uninitialized", p.seed, "Lineage Authority", "c1", {"seed": 1}, False)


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
