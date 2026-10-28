# F3B2 no-record terminal-reason candidate r1

This is a non-authoritative, candidate-private diagnostic candidate. It addresses only a future
local `exit code 2 + no record` invocation by retaining one finite terminal region and sanitized
code in memory, then optionally publishing `NO_RECORD_TERMINAL_REASON.json` after cleanup and proof.
It cannot recover or classify the consumed r4 invocation, and it never becomes an observation,
phase attribution, disposition, report, Gate/Evidence result, or F3B2/F3B3 input.

The candidate has exactly seven static review files. The generated envelope is deliberately absent
during review and is excluded from its own candidate file Digest map. The candidate never reads,
writes, or arbitrates the legacy `TRANSFER_FAILURE_RECORD.json` filename.

All validation tests are offline and synthetic. A future run requires exact `0/0/0` review gates,
`--owner-authorized`, the immutable r24 verifier, all locked source Digests, and the exact r4
`1560`-second outer deadline before loading the immutable F3B1 helper or touching the network.
Cleanup, signal restoration, listener/global proof, publication, and rollback share that deadline;
uncertainty remains `unobservable_fail_closed`.
