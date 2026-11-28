#!/usr/bin/env python3
"""CT406 reference-model tests. Run: python3 test_bp01_runtime.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_runtime import RuntimeState, Rejection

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
def request_edges():
    p = RuntimeState()
    assert len(p.request("request-stop", "ready", "stopping")) == 64
    assert len(p.request("request-suspend", "running", "suspending")) == 64
    expect("request-edge-not-allowed", p.request, "request-suspend", "running", "stopping")
    expect("request-edge-not-allowed", p.request, "request-stop", "stopping", "stopping")
    expect("request-edge-not-allowed", p.request, "request-suspend", "suspended", "suspending")
    expect("closed-absorbing", p.request, "request-stop", "closed", "stopping")


@case
def terminal_outcome():
    p = RuntimeState()
    assert p.terminal(True, "failed") is True
    expect("closed-requires-outcome", p.terminal, True, None)
    expect("non-closed-has-no-outcome", p.terminal, False, "failed")


@case
def crash_recovery():
    p = RuntimeState()
    assert len(p.crash_recovery("checkpoint", True)) == 64
    expect("recovery-not-current", p.crash_recovery, "checkpoint", False)


@case
def execution_context():
    p = RuntimeState()
    assert len(p.execution_context("run", "wo", "rev", "running")) == 64
    expect("absent-dimension", p.execution_context, "run", None, "rev", "running")


@case
def serialization():
    p = RuntimeState()
    assert len(p.serialized("workorder", "r1", "digest")) == 64
    expect("absent-dimension", p.serialized, "workorder", "r1", None)


@case
def immutable_criteria():
    p = RuntimeState()
    assert len(p.immutable_criteria("criteria", False)) == 64
    expect("criteria-immutable", p.immutable_criteria, "criteria", True)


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
