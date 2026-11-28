#!/usr/bin/env python3
"""CT380 reference-model tests. Run: python3 test_grant_consume.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grant_consume import GrantConsume, Rejection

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
    return {n: n + "-v1" for n in ("authority", "keys", "identities", "revisions", "digests",
                                   "reader_cut", "ancestors", "restrictions", "gaps")}


@case
def normal_source_read():
    assert len(GrantConsume().source_read(False, False, bindings(), False)) == 64


@case
def damaged_or_multiply_current_unresolved():
    expect("unresolved", GrantConsume().source_read, True, False, bindings(), False)
    expect("unresolved", GrantConsume().source_read, False, True, bindings(), False)


@case
def implicit_winner_rejected():
    expect("implicit-winner", GrantConsume().source_read, False, False, bindings(), True)


@case
def cut_binding_missing():
    for name in ("authority", "keys", "identities", "revisions", "digests", "reader_cut",
                 "ancestors", "restrictions", "gaps"):
        b = bindings(); del b[name]
        expect("cut-binding-missing", GrantConsume().source_read, False, False, b, False)
    empty_ok = bindings(); empty_ok["restrictions"] = []; empty_ok["gaps"] = []
    assert len(GrantConsume().source_read(False, False, empty_ok, False)) == 64
    for name in ("authority", "keys", "identities", "revisions", "digests", "reader_cut"):
        eb = bindings(); eb[name] = ""
        expect("cut-binding-missing", GrantConsume().source_read, False, False, eb, False)


@case
def consume_exact_oad():
    p = GrantConsume()
    assert p.consume(True, "authorized", True, True, True) is True
    expect("oad-not-current", p.consume, False, "authorized", True, True, True)
    expect("oad-not-authorized", p.consume, True, "denied", True, True, True)
    expect("consumer-mismatch", p.consume, True, "authorized", False, True, True)
    expect("credential-exceeds-oad", p.consume, True, "authorized", True, True, False)


@case
def planned_grant_has_no_effect():
    p = GrantConsume()
    assert p.planned_grant_has_no_effect(False, False, False, False, False, False) is True
    for i in range(6):
        flags = [False] * 6; flags[i] = True
        expect("planned-grant-has-effect", p.planned_grant_has_no_effect, *flags)


@case
def cut_is_not_fence_or_transaction():
    p = GrantConsume()
    assert p.cut_is_not(False, False, False, False, False) is True
    for i in range(5):
        flags = [False] * 5; flags[i] = True
        expect("cut-is-not-fence-or-transaction", p.cut_is_not, *flags)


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
