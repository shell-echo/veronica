#!/usr/bin/env python3
"""CT391 reference-model tests. Run: python3 test_bp00_canonical.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp00_canonical import CanonicalTuple, Rejection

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
def tuple_encoded():
    p = CanonicalTuple()
    base = p.encode("space", "owner", "id", "r1")
    assert len(base) == 64
    assert base != p.encode("space", "owner", "id", "r2")


@case
def duplicate_rejected():
    p = CanonicalTuple()
    p.encode("space", "owner", "id")
    expect("duplicate-tuple", p.encode, "space", "owner", "id")


@case
def whitespace_and_unicode_rejected():
    p = CanonicalTuple()
    expect("whitespace-not-canonical", p.encode, " space", "owner", "id")
    expect("non-canonical-unicode", p.encode, "e\u0301", "owner", "id")


@case
def alias_not_identity():
    p = CanonicalTuple()
    assert p.alias_is_not_identity(False) is True
    expect("alias-not-identity", p.alias_is_not_identity, True)


@case
def writers():
    p = CanonicalTuple()
    assert p.single_writer("key", ["bp00"]) is True
    expect("multiple-writers", p.single_writer, "key", ["bp00", "bp01"])
    expect("multiple-writers", p.single_writer, "key", [])
    assert p.forbidden_writer("bp00") is True
    assert p.forbidden_writer("bp01") is True
    expect("forbidden-writer", p.forbidden_writer, "provider")


@case
def fail_closed_conditions():
    p = CanonicalTuple()
    assert p.fail_closed(False, False) is True
    expect("fail-closed", p.fail_closed, True, False)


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
