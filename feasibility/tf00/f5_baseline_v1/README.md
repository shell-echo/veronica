# TF00 F5 T6 baseline v1

This package is a repository research baseline for the T6 sandbox-lifecycle
hypothesis. It contains no sandbox adapter, invokes no candidate, and emits no
T6 result. Acceptance proves only that a later F5 dispatch can produce strict,
reproducible run records and reduce them without hiding unavailable or failing
candidates.

## Authority boundary

- BlueprintRevision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint Digest:
  `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- AcceptanceRecord: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- AcceptanceRecord Digest:
  `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- Baseline identity: `f5-t6-baseline-v1`
- Delivery plan: `f5-t6-baseline-delivery`

The accepted Blueprint remains authoritative. This package is non-authoritative
feasibility machinery. It cannot change lifecycle semantics, admit a sandbox,
select an Application dependency, create a Gate/Evidence result, or claim
security, compatibility, maturity, or production readiness.

## Supersession scope

The original F1 six-file baseline remains immutable. This package supersedes
only the T6 candidate-family and pass-rule inputs for future F5 runs. T1-T5 and
T7 mappings, prior F2/F3 results, and all historical observations are unchanged.
Future T6 consumers must bind both the immutable F1 hashes in `LOCKS.json` and
this package's exact locks Digest.

## Files

- `CANDIDATES.md` freezes family roles, fixtures, and reduction rules.
- `LOCKS.json` binds r24, F1 predecessor hashes, constants, and the five other
  package files.
- `t6_reducer.py` is a pure standard-library result model.
- `verify_t6_baseline.py` validates current files and a pure in-memory no-Git
  projection without executing the F1 verifier or a sandbox candidate.
- `tests/test_t6_reducer.py` exercises positive and adversarial reductions.

Run only the baseline checks authorized by the delivery plan:

```text
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/f5_baseline_v1/tests/test_t6_reducer.py
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/f5_baseline_v1/verify_t6_baseline.py \
  --root . --expected-locks-digest <digest recorded by current ProjectControl>
```

These commands do not invoke Docker, Apple container, BoxLite, a daemon, a VM,
or a network client.
