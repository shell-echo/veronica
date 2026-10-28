# F3B2 transfer diagnostic execution lock r4

This is a non-authoritative, candidate-private lock. It does not change any accepted input.

## Immutable bindings

- Candidate namespace: `feasibility/tf00/f3b2_transfer_diagnostic_r4`
- F3A artifact lock Digest: `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`
- F3B1 r4 helper namespace: `feasibility/tf00/f3b1_successor_r4`
- F3B1 r4 contract: `tf00-f3b1-successor-failure-phase-v4`
- Locked artifacts: exactly seven artifacts and the accepted total of `80194803` bytes
- Locked runtime facts: CLI `1.8.2`, embedded Server `1.31.2`, Python `3.14.7`, Temporal SDK `1.31.0`

The runner and verifier must recompute the exact F3B1 helper, contract, runtime-lock, verifier and
test Digests, the F3A lock Digest, and the accepted r24 tuple before any acquisition. The exact
accepted r24 `verify_revision.py` must be loaded without bytecode and called first through
`verify_candidate`, then through `parse_record`; candidate constants are assertions only. URLs, TLS policy,
redirect allowlist, retry policy, environment, resource caps and scratch ownership are inherited
byte-for-byte from the accepted r4 lock. Proxies, credentials, extra endpoints, package managers,
global caches, and new dependencies are forbidden.

## Lifecycle

One monotonic outer lifecycle deadline starts at entry and covers validation, preflight, the single
locked artifact acquisition, cleanup, post-cleanup listener/global proof, final verification, record
publication and rollback. A bounded emergency window may only terminate/reap owned children and
delete the owned lifecycle root; it cannot probe, publish, retry, or extend the deadline. The caller
scratch parent must be an absolute, private `0700` `veronica-tf00-caller-*` directory under the
platform temporary directory; it is never deleted or used as evidence.

The lifecycle root and caller parent are opened and identity-pinned at creation. Cleanup traverses the
pinned root with descriptor-relative `O_NOFOLLOW` operations and removes the root name only when its
device/inode still matches; a replacement path is left untouched and causes fail-closed cleanup.

The candidate is acquisition-only. It never starts Temporal Server, a worker, a workflow, a
socket/listener, T2, or T3. A successful acquisition produces no record. A transfer failure may
produce only the redacted `TRANSFER_FAILURE_RECORD.json` after complete cleanup and verification;
otherwise no record is allowed. The runner requires an explicit `--owner-authorized` flag in
addition to the four exact review gates; absent that flag it fails before loading the helper or
touching the network.
