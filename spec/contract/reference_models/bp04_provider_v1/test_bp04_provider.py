#!/usr/bin/env python3
"""CT411 reference-model tests. Run: python3 test_bp04_provider.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp04_provider import ProviderObservation, Rejection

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
def convergence_only():
    p = ProviderObservation()
    assert len(p.convergence_only("provider_convergence", True, True)) == 64
    expect("only-convergence-writes", p.convergence_only, "raw_producer", True, True)
    p2 = ProviderObservation()
    expect("raw-producer-not-authenticated", p2.convergence_only, "raw_producer", False, False)


@case
def binding():
    p = ProviderObservation()
    assert len(p.binding("op", "attempt", "rev")) == 64
    expect("absent-dimension", p.binding, "op", "", "rev")


@case
def delivery():
    p = ProviderObservation()
    assert len(p.delivery("obs", "delivered", False)) == 64
    expect("observation-not-dispatch-authority", p.delivery, "obs", "delivered", True)


@case
def migration():
    p = ProviderObservation()
    assert len(p.migration("succeeded", False)) == 64
    expect("unknown-fields-fail-closed", p.migration, "succeeded", True)


@case
def recovery():
    p = ProviderObservation()
    assert p.recovery("succeeded", True) is True
    expect("migration-not-succeeded", p.recovery, "failed", True)
    expect("recovery-not-current", p.recovery, "succeeded", False)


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
