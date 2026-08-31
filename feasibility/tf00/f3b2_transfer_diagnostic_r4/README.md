# F3B2 transfer diagnostic candidate r4

This is a non-authoritative TF00 technical correction successor candidate. It reuses the immutable F3B1 r4
acquisition helper's optional `PhaseTrace` and `download_artifact` in memory to preserve a bounded
local transfer prefix. It does not modify or copy that helper, alter the locked transport boundary,
or explain a remote/DNS/TLS cause. It never starts a service, worker, workflow, T2, or T3.

The candidate's static review namespace is exactly the seven files in the r4 correction plan. The
`TRANSFER_FAILURE_RECORD.json` path is intentionally absent during candidate review. A future
owner-authorized run may create that record only after a legal trace, complete cleanup, final
verification, and atomic publication checks succeed. The record is candidate-private and is not a
`DEV_SERVER_OBSERVATION.json` or a TF00 disposition.

All checks are fail closed. The runner establishes one monotonic deadline before any validation or
module loading, installs bounded signal handling before creating lifecycle state, loads the accepted
helper in memory with bytecode disabled, passes one trace to each locked artifact download, removes
its exclusive lifecycle child, then proves listener/global stability with a second pipe-only
snapshot. Successful acquisition has no persistent output and does not proceed to a server smoke.
Failure publication is possible only after cleanup, post-cleanup proof, authoritative r24
`verify_candidate` plus `parse_record`, and a final candidate verifier pass.
