#!/usr/bin/env python3
"""CT392 reference-model tests. Run: python3 test_bp00_case.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp00_case import CaseCounterexample, Rejection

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
def tenant_isolation():
    p = CaseCounterexample()
    assert len(p.tenant_isolation("t1", "t1", "app1", "t1")) == 64
    expect("cross-tenant-identity", p.tenant_isolation, "t1", "t2", "app1", "t1")
    expect("cross-tenant-identity", p.tenant_isolation, "t1", "t1", "app1", "t2")


@case
def visible_not_resolvable():
    p = CaseCounterexample()
    assert p.visible_not_resolvable(True, True, True) is True
    expect("resolution-without-visibility", p.visible_not_resolvable, False, True, False)
    expect("dispatch-without-resolution", p.visible_not_resolvable, True, False, True)


@case
def stale_or_expired():
    p = CaseCounterexample()
    assert p.stale_or_expired(True, True) is True
    expect("stale-or-expired", p.stale_or_expired, False, True)


@case
def provider_not_authority():
    p = CaseCounterexample()
    assert p.provider_not_applicable_ignored(True, False) is True
    expect("provider-claim-not-authority", p.provider_not_applicable_ignored, True, True)


@case
def observation_not_authority():
    p = CaseCounterexample()
    assert p.observation_not_authority(True, True, False, False) is True
    expect("runtime-not-authority", p.observation_not_authority, True, False, False, False)
    expect("telemetry-not-authority", p.observation_not_authority, True, True, True, True)


@case
def framework_id_not_identity():
    p = CaseCounterexample()
    assert p.framework_id_not_identity(False) is True
    expect("framework-id-not-identity", p.framework_id_not_identity, True)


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
