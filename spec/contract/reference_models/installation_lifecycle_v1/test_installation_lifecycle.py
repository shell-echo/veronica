#!/usr/bin/env python3
"""CT377 reference-model tests. Run: python3 test_installation_lifecycle.py (not -O)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installation_lifecycle import CommissioningLifecycle, Rejection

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
def normal_paths():
    p = CommissioningLifecycle()
    assert p.consume(False) is True
    assert p.input_read(True, False) is True
    assert p.resume(True, True, True) is True
    assert p.recover(False, False) is True
    assert p.bp03_prepare(True, True) is True
    assert p.after_handoff(False) is True
    assert p.rotate(True) is True
    assert p.claim_terminal(True, False) is True


@case
def mandate_no_business_effect():
    expect("mandate-does-not-authorize-business-effect", CommissioningLifecycle().consume, True)


@case
def internal_identity_not_exempt():
    expect("internal-identity-not-exempt", CommissioningLifecycle().input_read, True, True)


@case
def inputs_must_be_exact():
    expect("inputs-not-exact", CommissioningLifecycle().input_read, False, False)


@case
def resume_scoped():
    expect("resume-not-scoped", CommissioningLifecycle().resume, True, False, True)


@case
def recovery_needs_mandate():
    expect("recovery-mandate-missing", CommissioningLifecycle().recover, True, False)


@case
def bp03_prepare_requires_lawful_committed():
    expect("input-path-not-lawful", CommissioningLifecycle().bp03_prepare, False, True)
    expect("lineage-result-not-committed", CommissioningLifecycle().bp03_prepare, True, False)


@case
def after_handoff_credential_unusable():
    expect("commissioning-credential-still-usable", CommissioningLifecycle().after_handoff, True)


@case
def rotation_requires_current_governance():
    expect("rotation-not-independent-current", CommissioningLifecycle().rotate, False)


@case
def claim_terminal_no_owner_fact():
    expect("writes-owner-domain-fact", CommissioningLifecycle().claim_terminal, True, True)
    expect("no-custody-record", CommissioningLifecycle().claim_terminal, False, False)


@case
def recover_with_mandate_and_resume_all_scopes():
    p = CommissioningLifecycle()
    assert p.recover(True, True) is True
    assert p.resume(True, True, True) is True
    expect("resume-not-scoped", p.resume, False, True, True)
    expect("resume-not-scoped", p.resume, True, True, False)


@case
def absent_dimensions_all_methods():
    p = CommissioningLifecycle()
    expect("absent-dimension", p.consume, None)
    expect("absent-dimension", p.input_read, None, False)
    expect("absent-dimension", p.resume, None, True, True)
    expect("absent-dimension", p.recover, None, True)
    expect("absent-dimension", p.bp03_prepare, None, True)
    expect("absent-dimension", p.after_handoff, None)
    expect("absent-dimension", p.rotate, None)
    expect("absent-dimension", p.claim_terminal, None, False)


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
