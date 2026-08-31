# F3B2 transfer diagnostic execution lock

This is a non-authoritative, candidate-private lock. It does not change any accepted input.

## Immutable bindings

- Candidate namespace: `feasibility/tf00/f3b2_transfer_diagnostic_r1`
- F3A artifact lock Digest: `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`
- F3B1 r4 helper namespace: `feasibility/tf00/f3b1_successor_r4`
- F3B1 r4 contract: `tf00-f3b1-successor-failure-phase-v4`
- Locked artifacts: exactly seven artifacts and the accepted total of `80194803` bytes
- Locked runtime facts: CLI `1.8.2`, embedded Server `1.31.2`, Python `3.14.7`, Temporal SDK `1.31.0`

The runner must recompute the exact F3B1 helper, contract, runtime-lock, verifier and test
Digests, the F3A lock Digest, and the accepted r24 tuple before any acquisition. URLs, TLS policy,
redirect allowlist, retry policy, environment, resource caps and scratch ownership are inherited
byte-for-byte from the accepted r4 lock. Proxies, credentials, extra endpoints, package managers,
global caches, and new dependencies are forbidden.

## Lifecycle

One monotonic outer lifecycle deadline covers preflight, the single locked artifact acquisition,
cleanup, final verification, record publication and rollback. A bounded emergency window may only
terminate/reap owned children and delete the owned lifecycle root; it cannot probe, publish, retry,
or extend the deadline. The caller's scratch parent is never deleted.

The candidate is acquisition-only. It never starts Temporal Server, a worker, a workflow, a
socket/listener, T2, or T3. A successful acquisition produces no record. A transfer failure may
produce only the redacted `TRANSFER_FAILURE_RECORD.json` after complete cleanup and verification;
otherwise no record is allowed.
