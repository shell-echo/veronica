# TF00 F3B2 successor loopback smoke candidate

This directory is an isolated, non-authoritative F3B2 successor technical candidate. It is not a
Blueprint, Contract, Application dependency lock, Gate/Evidence bundle, technology selection,
compatibility promise, feasibility disposition, or maturity claim. The legacy
`feasibility/tf00/f3/` tree remains immutable and is never patched by this candidate.

The candidate consumes the accepted F3B1 r4 runtime observation from
`feasibility/tf00/f3b1_successor_r4/` only through the verifier's digest-bound input check. The
r4 helper, failure-phase contract, runtime lock, verifier, tests, artifact lock and observation
must all match their locked SHA-256 values and the observation's own canonical digest. Phase labels
remain local downloader control-flow facts; they do not identify a network, DNS, TLS, remote,
Temporal or architecture cause.

`DEV_SERVER_OBSERVATION.json` is intentionally absent during technical-candidate review. It may
be created only by the reviewed runner after one separately authorized, complete loopback smoke,
teardown, cleanup and final verification. The runner publishes it before the independent post-run
closeout reviewer examines it. A failed, interrupted, partial or cleanup-incomplete run must not
produce a consumable observation, and legacy F3B2 must never consume this directory.

The candidate inherits the locked CLI `1.8.2`, embedded Server `1.31.2`, task-local Python
`3.14.7`, Temporal SDK `1.31.0`, loopback-only/headless server controls, absolute task-local
SQLite path, bounded process-group lifecycle, single monotonic deadlines, and cleanup/resource
limits. Its verifier authenticates the accepted r24 package by loading the selected
`verify_revision.py` in memory and running the authoritative accepted-consumption and
`parse_record()` checks, including the decision, ordered ADR bindings, field count and record
self-reference Digest. Emergency cleanup inherits the same parent outer deadline and cannot restart
a 30-second timer after that parent expires. It does not start a worker/workflow or run T2/T3.

## Verification

Run from the repository root without network or service side effects:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 feasibility/tf00/f3b2_successor_r4/verify_dev_server_unit.py --root . --pre-smoke
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s feasibility/tf00/f3b2_successor_r4/tests -p 'test_*.py'
```

Passing means only that this technical candidate and its synthetic contract checks are internally
consistent. It does not authorize acquisition, smoke, F3B3, T2/T3, a feasibility result, or any
production conclusion.
