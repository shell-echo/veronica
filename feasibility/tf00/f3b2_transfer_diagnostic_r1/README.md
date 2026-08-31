# F3B2 transfer diagnostic candidate r1

This is a non-authoritative TF00 technical candidate. It reuses the immutable F3B1 r4
acquisition helper's optional `PhaseTrace` to preserve a bounded local transfer prefix. It does
not modify or copy that helper, alter the locked transport boundary, or explain a remote/DNS/TLS
cause. It never starts a service, worker, workflow, T2, or T3.

The candidate's static review namespace is exactly the seven files in the dispatch plan. The
`TRANSFER_FAILURE_RECORD.json` path is intentionally absent during candidate review. A future
owner-authorized run may create that record only after a legal trace, complete cleanup, final
verification, and atomic publication checks succeed. The record is candidate-private and is not a
`DEV_SERVER_OBSERVATION.json` or a TF00 disposition.

All checks are fail closed. The runner loads the accepted helper in memory with bytecode disabled,
passes one trace to each locked artifact download, retains only finite phase and failure fields,
and removes its task-local lifecycle root before publishing anything. Successful acquisition has
no persistent output and does not proceed to a server smoke.
