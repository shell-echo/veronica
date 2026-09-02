# F3B2 no-record terminal-reason candidate r8

This is a non-authoritative, candidate-private diagnostic candidate. It addresses only a future
local `exit code 2 + no record` invocation by retaining one finite terminal region and sanitized
code in memory, then optionally publishing `NO_RECORD_TERMINAL_REASON.json` after cleanup and proof.
It cannot recover or classify the consumed r4 invocation, and it never becomes an observation,
phase attribution, disposition, report, Gate/Evidence result, or F3B2/F3B3 input.

The candidate has exactly seven static review files. The generated envelope is deliberately absent
during review and is excluded from its own candidate file Digest map. The candidate never reads,
writes, or arbitrates the legacy `TRANSFER_FAILURE_RECORD.json` filename.

r8 preserves r6 runner behavior and matrix corrections, but replaces current-tree Digest
recalculation with an independent pre-load bootstrap and
`f3b2_transfer_diagnostic_norecord_r8.manifest.json`, both outside the candidate namespace. A
caller-owned launcher must supply separately reviewed bootstrap and manifest Digests. It pins the
repository root, authenticates the exact bootstrap bytes before compiling them, and retains root
descriptor ownership through final cleanup. The authenticated bootstrap reads the manifest once,
parses those same bytes, inventories the exact candidate namespace, authenticates each candidate
file once, and compiles only the pinned verifier and runner bytes. Both modules receive one immutable
authority context and a bounded descriptor-relative protected reader; they cannot reopen the
manifest, verifier, runner, repository root, or immutable upstream inputs by pathname. Neither
external Digest is embedded in the bootstrap, manifest, or candidate files, so the authority chain
is non-circular.

Direct bootstrap, verifier, and runner CLIs are not acceptance entrypoints and fail closed without
the externally bound authority context. Supplying a same-tree recomputed Digest as candidate input
cannot replace either launcher-selected review value.

All validation tests are offline. Their explicitly injected single-threaded model adapter exercises
only runner protocol order and fail-closed outcome routing; its host filesystem calls are not
primitive conformance evidence, Darwin support, or an identity/atomicity proof. A future run
requires exact `0/0/0` review gates, a caller-owned launcher with both reviewed Digests,
`--owner-authorized`, the immutable r24 verifier, all locked source Digests, and the exact r4
`1560`-second outer deadline before loading the immutable F3B1 helper or touching the network.
The complete filesystem-safety capability is checked before scratch access or any candidate-owned
filesystem creation. It must atomically create-and-pin an opaque owned workspace beneath the pinned
caller parent and retain one namespace guarantee across the identity-stable helper path, child use,
descriptor close, identity-bound removal and final release. The runner never creates a lifecycle
root or descendant with raw pathname creation APIs. Darwin has no accepted implementation of this
lifecycle/removal/publication interface, so the default entrypoint fails closed without lifecycle
root, temporary or marker. A real adapter requires a separate reviewed dependency/implementation
slice.

After cleanup the candidate blocks control signals, rereads the candidate latch/pending set,
restores caller handlers under the block, and restores the caller mask as the ownership handoff.
Final proof then constructs canonical bytes. The same complete verifier checks the in-memory bytes
and the exact pinned-descriptor reread bytes. The capability must finish staging and every fallible
check before returning a `PreparedPublication`; its `commit()` may expose the final name only
through one atomic no-replace move that preserves the verified source identity/bytes and deadline.
That move is the last candidate operation. The runner does not inspect a commit return value, and
there is no postcommit verifier, rollback, signal restoration, cleanup or deadline check.
