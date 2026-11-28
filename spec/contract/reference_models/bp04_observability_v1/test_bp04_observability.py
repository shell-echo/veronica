#!/usr/bin/env python3
"""CT417 reference-model tests. Run: python3 test_bp04_observability.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_observability import ObservabilityReservation, Rejection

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
def stream_policy():
    p = ObservabilityReservation()
    assert len(p.stream_policy(True, True, False)) == 64
    expect("cross-tenant-needs-governed-export", p.stream_policy, True, False, True)


@case
def reservation_lifecycle():
    p = ObservabilityReservation()
    assert len(p.reservation("r1", True, "requested")) == 64
    assert len(p.reservation("r1", True, "released")) == 64
    expect("no-reservation", p.reservation, "r2", True, "released")


@case
def reservation_requires_admission():
    p = ObservabilityReservation()
    expect("admission-missing", p.reservation, "r1", False, "requested")


@case
def protected_release():
    p = ObservabilityReservation()
    assert p.protected_release(True, True, False) is True
    expect("already-consumed", p.protected_release, True, True, True)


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
    if sys.flags.optimize:
        print("FAIL: run without -O")
        raise SystemExit(2)
    raise SystemExit(main())
