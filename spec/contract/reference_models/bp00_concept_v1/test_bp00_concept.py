#!/usr/bin/env python3
"""CT396 reference-model tests. Run: python3 test_bp00_concept.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp00_concept import ConceptAudit, Rejection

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
def dispositions_exact():
    p = ConceptAudit()
    for name in ("retain", "merge", "demote", "remove"):
        assert len(p.dispose("n-" + name, name)) == 64
    expect("rename-requires-canonical-name", p.dispose, "n-rename", "rename")
    assert len(p.dispose("n-rename", "rename", "CanonicalName")) == 64


@case
def disposition_conflict():
    p = ConceptAudit()
    p.dispose("x", "retain")
    expect("disposition-conflict", p.dispose, "x", "remove")


@case
def inheritance():
    p = ConceptAudit()
    assert p.inherits("alias", True) is True
    expect("disposition-not-inherited", p.inherits, "alias", False)


@case
def removed_term_not_normative():
    p = ConceptAudit()
    assert p.remove_prohibits_normative_use("remove", False) is True
    expect("removed-term-normative-use", p.remove_prohibits_normative_use, "remove", True)


@case
def downstream_fields_separate():
    p = ConceptAudit()
    assert p.downstream_fields_separate(False) is True
    expect("fields-audited-downstream", p.downstream_fields_separate, True)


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
