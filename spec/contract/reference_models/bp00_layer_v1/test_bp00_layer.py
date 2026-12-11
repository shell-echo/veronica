#!/usr/bin/env python3
"""CT390 reference-model tests. Run: python3 test_bp00_layer.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp00_layer import LayerCheckpoint, Rejection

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
def layer_authority():
    p = LayerCheckpoint()
    assert len(p.layer("authoritative_state", True, False)) == 64
    assert len(p.layer("audit", True, True)) == 64
    assert len(p.layer("telemetry", False, True)) == 64
    expect("telemetry-not-authoritative", p.layer, "telemetry", True, False)
    expect("layer-not-authority", p.layer, "authoritative_state", False, False)
    expect("authoritative-not-rebuildable", p.layer, "authoritative_state", True, True)


@case
def checkpoints_independent():
    p = LayerCheckpoint()
    for cp in ("discover", "resolve", "dispatch"):
        assert len(p.checkpoint(cp, True)) == 64
    expect("inputs-not-current", p.checkpoint, "discover", False)
    expect("absent-dimension", p.checkpoint, "grant", True)


@case
def checkpoint_cannot_grant():
    p = LayerCheckpoint()
    assert p.no_grant("discover", False) is True
    expect("checkpoint-cannot-grant", p.no_grant, "dispatch", True)


@case
def fail_closed_conditions():
    p = LayerCheckpoint()
    assert p.fail_closed(False, False, False, False, False) is True
    for i in range(5):
        flags = [False] * 5; flags[i] = True
        expect("fail-closed", p.fail_closed, *flags)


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
