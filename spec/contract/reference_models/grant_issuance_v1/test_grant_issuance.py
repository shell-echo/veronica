#!/usr/bin/env python3
"""CT378 reference-model tests. Run: python3 test_grant_issuance.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grant_issuance import GrantIssuance, Rejection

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
def only_bp03_issues_oad():
    p = GrantIssuance()
    out = p.authorize("BP03 Authorization Authority", "op", True, "authorized")
    assert out["decision"] == "authorized" and len(out["token"]) == 64
    expect("only-bp03-issues-oad", p.authorize, "grant-issuer", "op", True, "authorized")


@case
def denied_is_distinct_and_not_permit():
    denied = GrantIssuance().authorize("BP03 Authorization Authority", "op", True, "denied")
    allowed = GrantIssuance().authorize("BP03 Authorization Authority", "op", True, "authorized")
    assert denied["decision"] == "denied"
    assert denied["token"] != allowed["token"]


@case
def unresolved_not_permit():
    expect("unresolved-not-permit", GrantIssuance().authorize, "BP03 Authorization Authority", "op", True, "unresolved")


@case
def authorized_requires_current_inputs():
    expect("inputs-not-current", GrantIssuance().authorize, "BP03 Authorization Authority", "op", False, "authorized")


@case
def oad_is_not_effect():
    expect("oad-is-not-target-fact", GrantIssuance().oad_is_not_effect, True)


@case
def grant_key_does_not_allocate_use():
    expect("grant-key-does-not-allocate-use", GrantIssuance().boundary, True)


@case
def upstream_ref_not_material():
    expect("upstream-ref-not-material", GrantIssuance().credential_independent, True)


@case
def reconcile_idempotent_and_conflict():
    p = GrantIssuance()
    r1 = p.reconcile("idem-1", {"a": 1})
    assert p.reconcile("idem-1", {"a": 1}) == r1
    expect("idempotency-payload-conflict", p.reconcile, "idem-1", {"a": 2})


@case
def admission_projection_exact_not_substitute():
    p = GrantIssuance()
    assert p.admission(True, False) is True
    expect("projection-not-exact", p.admission, False, False)
    expect("projection-substitutes-original", p.admission, True, True)
    expect("absent-dimension", p.admission, None, False)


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
