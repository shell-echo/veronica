#!/usr/bin/env python3
"""CT425 reference-model tests. Run: python3 test_bp05_gate_def.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bp05_gate_def import GateDefinition, Rejection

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
    return {"source": "a", "build": "b", "state_model": "c", "transport": "d",
            "adapter_mapping": "e", "failure": "f"}


@case
def definition():
    p = GateDefinition()
    assert len(p.definition("KernelFreezeGate", "kernel_baseline_revision", ("EvaluationGate",))) == 64
    expect("self-dependency", p.definition, "KernelFreezeGate", "kernel_baseline_revision",
           ("KernelFreezeGate",))
    expect("absent-dimension", p.definition, "KernelFreezeGate", "short", ("EvaluationGate",))


@case
def execution():
    p = GateDefinition()
    assert len(p.execution("KernelFreezeGate", {"kernel_baseline_revision": "passed"}, False)) == 64
    expect("aggregate-cannot-override", p.execution, "KernelFreezeGate",
           {"kernel_baseline_revision": "passed"}, True)
    expect("bad-verdict", p.execution, "KernelFreezeGate", {"kernel_baseline_revision": "success"}, False)


@case
def independence():
    p = GateDefinition()
    assert len(p.independence("contract_revision", "kernel_baseline_revision", bindings())) == 64
    expect("independence-binding-missing", p.independence, "contract_revision",
           "kernel_baseline_revision", {"source": "a"})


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
