#!/usr/bin/env python3
"""CT389 reference-model tests. Run: python3 test_bp02_provider_ref.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp02_provider_ref import ProviderRef, Rejection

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
def definition_service_binding():
    p = ProviderRef()
    d = p.definition("def-1")
    s = p.service("svc-1")
    base = p.binding(d, s, ["profile-1"], "scope-1", "config-1")
    assert len(base) == 64
    assert base != p.binding(d, s, ["profile-1"], "scope-1", "config-2")
    assert base != p.binding(d, s, ["profile-2"], "scope-1", "config-1")
    expect("binding-incomplete", p.binding, d, s, [], "scope-1", "config-1")
    expect("duplicate-profile", p.binding, d, s, ["p1", "p1"], "scope-1", "config-1")
    expect("exactly-one-required", p.binding, [d, d], s, ["p"], "sc", "c")
    expect("exactly-one-required", p.binding, d, [s, s], ["p"], "sc", "c")
    expect("exactly-one-required", p.binding, d, s, ["p"], ["sc", "sc"], "c")


@case
def non_exact_labels():
    p = ProviderRef()
    expect("absent-dimension", p.definition, "latest")
    expect("absent-dimension", p.service, "current")


@case
def binding_revision():
    p = ProviderRef()
    d = p.definition("def-1"); s = p.service("svc-1")
    b = p.binding(d, s, ["profile-1"], "scope-1", "config-1")
    assert len(p.binding_revision(b, "r1")) == 64
    expect("absent-dimension", p.binding_revision, None, "r1")


@case
def consumer_cannot_mint():
    p = ProviderRef()
    assert p.no_mint(False) is True
    expect("consumer-cannot-mint", p.no_mint, True)


@case
def absent_dimensions():
    p = ProviderRef()
    expect("absent-dimension", p.definition, None)
    expect("absent-dimension", p.service, "")
    expect("absent-dimension", p.binding, None, "s", ["p"], "sc", "c")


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
