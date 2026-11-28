#!/usr/bin/env python3
"""CT403 reference-model tests. Run: python3 test_bp01_lease.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_lease import LeaseMergeTransition, Rejection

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


def workspace():
    return {"client_app": "app", "tenant": "t", "id": "ws", "different": False}


@case
def lease_one_shot():
    p = LeaseMergeTransition()
    assert len(p.lease_use("adm", "asg", "cmd", "rk", "ld")) == 64
    expect("already-consumed", p.lease_use, "adm", "asg", "cmd", "rk", "ld")


@case
def merge_authorization():
    p = LeaseMergeTransition()
    assert len(p.merge(True, "app", "t", workspace(), True, True, False)) == 64
    expect("merge-not-authorized", p.merge, False, "app", "t", workspace(), True, True, False)
    expect("file-order-not-authority", p.merge, True, "app", "t", workspace(), True, True, True)


@case
def merge_cross_tenant():
    p = LeaseMergeTransition()
    expect("cross-tenant-or-app-merge", p.merge, True, "app", "other", workspace(), True, True, False)


@case
def transition():
    p = LeaseMergeTransition()
    assert len(p.transition("open", "closing", {"open"}, {"closing"})) == 64
    expect("transition-not-allowed", p.transition, "open", "closed", {"open"}, {"closing"})


@case
def await_dependency():
    p = LeaseMergeTransition()
    assert p.await_dependency(True) is True
    expect("dependency-not-current", p.await_dependency, False)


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
