#!/usr/bin/env python3
"""CT409 reference-model tests. Run: python3 test_bp01_output.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp01_output import OutputSource, Rejection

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
def output_source():
    p = OutputSource()
    assert len(p.output("callback", "obs1", False)) == 64
    assert p.output("callback", "obs1", False) != p.output("callback", "obs2", False)
    expect("observation-not-authority", p.output, "callback", "obs", True)


@case
def writer_assignment():
    p = OutputSource()
    assert len(p.writer_assignment("wo", "run", 0, "actor")) == 64
    expect("absent-dimension", p.writer_assignment, "wo", None, 1, "actor")


@case
def restriction():
    p = OutputSource()
    assert p.restriction("context_revoke", "restriction", False, False, False) is True
    assert p.restriction("bp04_lease", "admission", False, True, False) is True
    assert p.restriction("execution_no_new_work", "unknown", False, False, True) is True
    expect("restriction-blocks-new-admission", p.restriction, "context_revoke", "restriction",
           True, False, False)
    expect("unknown-not-reconciled", p.restriction, "bp04_lease", "unknown", False, False, False)


@case
def live_write():
    p = OutputSource()
    assert len(p.live_write(True, True)) == 64
    expect("producer-not-verified", p.live_write, False, True)


@case
def create_root():
    p = OutputSource()
    first = p.create_root("adm", "root", False)
    assert p.create_root("adm", "root", True) == first
    expect("second-root", p.create_root, "adm", "other", False)


@case
def convergence():
    p = OutputSource()
    assert p.convergence(True, False) is True
    expect("pending-effects", p.convergence, True, True)
    expect("not-pure", p.convergence, False, False)


@case
def source_cut():
    p = OutputSource()
    assert len(p.source_cut("cut", True)) == 64
    expect("cut-not-current", p.source_cut, "cut", False)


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
