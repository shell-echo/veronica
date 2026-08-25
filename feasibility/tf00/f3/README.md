# TF00 F3A T2/T3 preflight

This directory is a non-authoritative, no-side-effect preflight for TF00 T2 and T3. It contains no
Temporal binary, Python runtime, installed package, service state, workflow history, experiment
observation, feasibility disposition, technology selection, Application dependency lock, Contract,
Gate/Evidence, or maturity claim.

## Bound inputs

- Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint Digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- Acceptance authority: `veronica-repository-owner`
- AcceptanceRecord identity: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- AcceptanceRecord Digest: `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- F1 family rule: T2 and T3 each require exactly `temporal-server` and
  `python-state-machine-reference`; only `temporal-server` may supply the mature-candidate pass
  condition.

The accepted semantics remain in r24. The standard-library model only makes experiment boundaries
testable. T2 covers durable wait/timer/resume/cancel/crash/re-crash/migration, logical time,
generation/fencing and expiry/renew races. T3 covers disconnect/stop/cancel, partial/final delivery,
late usage ownership, backpressure, exact resume cursor and duplicate-effect rejection. Framework
history, identifiers, retry policy and SDK objects remain candidate-private implementation details.

## F3A boundary

`artifacts.lock.json` is the machine-readable artifact allowlist for a possible later acquisition
unit. `LOCKS.md` records provenance, license, security, upgrade and exit constraints.
`reference_model.py` is an in-process deterministic comparison surface. F3A does not access the
network, download, extract, install or execute an artifact; start a child, service or worker; create
SQLite state, a socket or listener; read credentials; or emit `RunOutcome`, `CandidateDisposition`
or `HypothesisDisposition` data.

F3B1 remains unauthorized. A later three-path ProjectControl candidate must freeze safe acquisition,
extraction, task-local runtime and offline installation, exact version inspection, loopback-only
dev-server configuration, process-group ownership, deadlines and cleanup before any artifact is
fetched or executed. F3B2 and result reduction require further independently reviewed units.

## Verification

Run from a self-contained repository export with no `.git` dependency:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/f3/verify_preflight.py --root .
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s feasibility/tf00/f3/tests -p 'test_*.py'
```

Passing means only that this preflight is internally reproducible. It does not admit Temporal or
Python artifacts, prove T2/T3, or authorize F3B1.
