#!/usr/bin/env python3
"""CT382 reference-model tests. Run: python3 test_bp02_carrier.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp02_carrier import DecisionCarrier, Rejection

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


def bindings():
    return {n: n + "-v1" for n in ("identity", "digest", "actor", "subject", "scope", "purpose",
                                   "operation", "payload_digest", "idempotency", "policy_revision",
                                   "input_revisions")}


@case
def normal_bind_and_replay():
    p = DecisionCarrier()
    assert len(p.bind("idempotency-v1", bindings(), True)) == 64
    assert p.replay("idempotency-v1", "payload_digest-v1", "positive") == "positive"
    assert p.replay("idempotency-v1", "payload_digest-v1", "positive") == "positive"


@case
def missing_binding():
    b = bindings(); del b["scope"]
    expect("binding-missing", DecisionCarrier().bind, "idempotency-v1", b, True)


@case
def replaced_binding_rejected():
    expected = bindings()
    changed = bindings(); changed["actor"] = "mallory"
    expect("binding-mismatch", DecisionCarrier().bind, "idempotency-v1", changed, True, expected)
    assert len(DecisionCarrier().bind("idempotency-v1", bindings(), True, expected)) == 64


@case
def absent_expected_absence():
    expect("absent-dimension", DecisionCarrier().bind, "idempotency-v1", bindings(), None)


@case
def key_must_be_idempotency():
    expect("key-idempotency-mismatch", DecisionCarrier().bind, "k", bindings(), True)


@case
def rebind_conflict():
    p = DecisionCarrier()
    p.bind("idempotency-v1", bindings(), True)
    changed = bindings(); changed["actor"] = "other"
    expect("bind-conflict", p.bind, "idempotency-v1", changed, True)


@case
def co_commit_all_or_none():
    p = DecisionCarrier()
    assert p.co_commit(True, True, True, True) is True
    expect("co-commit-incomplete", p.co_commit, True, False, True, True)


@case
def unbound_replay_rejected():
    expect("not-bound", DecisionCarrier().replay, "k", "d1", "positive")


@case
def bind_replay_association():
    p = DecisionCarrier()
    p.bind("idempotency-v1", bindings(), True)
    expect("bind-mismatch", p.replay, "idempotency-v1", "other-payload", "positive")


@case
def replay_conflict_positive():
    p = DecisionCarrier()
    p.bind("idempotency-v1", bindings(), True)
    p.replay("idempotency-v1", "payload_digest-v1", "positive")
    expect("replay-conflict", p.replay, "idempotency-v1", "payload_digest-v1", "denied")


@case
def denied_stays_negative_not_head():
    p = DecisionCarrier()
    p.bind("idempotency-v1", bindings(), True)
    assert p.replay("idempotency-v1", "payload_digest-v1", "denied") == "denied"
    assert "idempotency-v1" not in p.heads
    assert p.negatives["idempotency-v1"] == ("payload_digest-v1", "denied")
    assert p.negative_is_not_transition(True, False) is True
    expect("negative-as-positive", p.negative_is_not_transition, True, True)


@case
def zero_target_explicit():
    p = DecisionCarrier()
    assert p.zero_target(0, False, True) is True
    expect("target-not-explicit", p.zero_target, 0, False, False)
    expect("target-not-zero", p.zero_target, 1, False, True)
    expect("zero-target-grants", p.zero_target, 0, True, True)


@case
def boundary_no_cross_owner():
    p = DecisionCarrier()
    assert p.boundary(False, False) is True
    expect("cross-owner-write", p.boundary, True, False)
    expect("cross-owner-write", p.boundary, False, True)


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
