# F2B2 PostgreSQL database-run lock

F2B2 is a non-authoritative TF00 experiment. It creates one temporary PostgreSQL 18.6 cluster and
six immutable harness runs; it does not select or admit PostgreSQL, define a Veronica Contract,
produce a candidate/hypothesis disposition, or establish any Gate, evidence, or maturity result.

## Setup boundary

- Source URL: `https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz`.
- Size: `29598283` bytes.
- SHA-256: `983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f`.
- Setup reuses the reviewed F2B1 downloader, safe extractor, process-group cleanup, global deadline,
  and aggregate scratch monitor without modifying them.
- The one official public HTTPS read belongs only to unit setup. Its response is closed and the
  artifact is verified before cluster setup or any run. Runs perform no public or TCP/UDP access.
- The whole unit is unprivileged and bounded by six build jobs, 12 GiB configured memory envelope,
  30 GiB aggregate scratch, 24 child processes, and one 5400-second deadline.

`initdb` is limited to the task-local data directory, synthetic owner `tf00_owner`, UTF-8,
`--no-locale`, `--auth-local=trust`, and `--auth-host=reject`. The directly owned `postgres` process
uses only the task-local data directory and Unix socket directory, namespace port `65432`,
`listen_addresses=''`, `max_connections=8`, `shared_buffers=64MB`, and `work_mem=4MB`. No TCP
listener, host socket, credential, persistent data, extension, replication, registry, container,
package manager, or global configuration is allowed. Success, failure, timeout, and interruption
all terminate the server process group and remove the complete temporary root.

## Run boundary

T1 and T4 each run at indexes `0`, `1`, and `2` with seed `20260825`, all six frozen F1 faults, family
`postgresql`, and candidate `postgresql-18.6-source`. Every run executes all mandatory fixtures;
the schedule directly drives fixture execution, and the retained execution order must exactly match
the immutable RunRecord schedule. Each F1-compatible resource envelope is
exactly six logical CPUs, 12 GiB memory, 30 GiB scratch, 24 child processes, zero containers/VMs,
zero IP listener endpoints, 90 minutes, no credential read, and no public network access.

The Python standard-library wire client connects only to the task-local Unix socket. A disconnect
before COMMIT must roll back; a COMMIT sent before response loss must converge from the retained
receipt without duplicate receipt, state, watermark, effect, source successor, or generated outbox
facts. Concurrent duplicate delivery is resolved by one database-atomic operation, source/outbox
identity includes the payload Digest, and every expected rejection is accepted only with its frozen
SQLSTATE; every final receipt binds one exact immutable processing attempt, while a pre-commit crash
may retain an attempt without a final receipt. Timeout, reset, broken-pipe, malformed framing, and
other protocol uncertainty close as UNKNOWN rather than escaping the RunRecord. Other database
errors also remain UNKNOWN. T4 must retain possibly-dispatched/unknown, forbid
blind retry, accept only an exact external-idempotency tuple, and permit exactly one current CAS
successor while rejecting stale/conflicting reconciliation.

`POSTGRES_OBSERVATION.json` separately records setup network/build/cluster facts, task-local socket
facts, per-run `RunRecord` plus fixture Digest, and final cleanup. It may contain RunOutcome only.
CandidateDisposition and HypothesisDisposition remain unauthorized until F2B3.
