# TF00 F2A T1/T4 preflight

This directory is a non-authoritative, no-side-effect preflight for TF00 T1 and T4. It does not
contain an experiment result, PostgreSQL binaries or source, a technology selection, an Application
dependency lock, a Contract, Gate/Evidence, or a maturity claim.

## Bound inputs

- Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint Digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- Acceptance authority: `veronica-repository-owner`
- AcceptanceRecord identity: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- AcceptanceRecord Digest: `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- F1 family rules: T1/T4 require exactly `postgresql` and
  `python-state-machine-reference`; only `postgresql` is eligible to supply the mature-candidate
  pass condition.

The accepted semantics remain in r24. This model only makes their experiment boundaries testable:

- T1 keeps source+Outbox atomic, Outbox and Inbox facts immutable, attempts distinct from final
  receipts, and commit-before-crash distinct from crash-before-consumer-commit;
- T4 keeps `possibly_dispatched` plus `unknown` visible, forbids blind retry, and allows convergence
  only through one exact compare-and-set reconciliation successor.

## F2A boundary

`reference_model.py` is a standard-library state model and deterministic fixture surface. Its tests
exercise crash windows and invalid transitions without a database, process, socket, clock, or
network. `LOCKS.md` records the only artifact eligible for a later F2B download decision. F2A does
not download, unpack, build, install, initialize, or start PostgreSQL; bind a port; create a database;
or emit `RunOutcome`, `CandidateDisposition`, or `HypothesisDisposition` data.

F2B remains unauthorized. A later ProjectControl candidate must freeze its exact paths, download
mechanism, verified artifact bytes, build flags, resource envelope, loopback port, process lifecycle,
result files, and cleanup checks before any artifact is fetched or executed.

## Verification

Run from a self-contained repository export with no `.git` dependency:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/f2/verify_preflight.py --root .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s feasibility/tf00/f2/tests -p 'test_*.py'
```

Passing this verifier means only that the F2A preflight is internally reproducible. It does not
admit PostgreSQL, prove T1/T4, or authorize F2B.
