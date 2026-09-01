# Terminal reason contract v1

This file defines a candidate-private diagnostic envelope. It is not a platform contract.

## Closed terminal regions and codes

The only region/code pairs are:

| Region | Code | Default outcome |
|---|---|---|
| `cli-argument` | `argument-error` | `unobservable_fail_closed` |
| `signal-setup` | `signal-setup-error` | `recordable_after_cleanup` |
| `preflight` | `preflight-error` | `recordable_after_cleanup` |
| `acquisition-before-record` | `acquisition-unrecordable` | `recordable_after_cleanup` |
| `cleanup-or-signal-restoration` | `cleanup-error` | `unobservable_fail_closed` |
| `post-cleanup-proof` | `proof-error` | `unobservable_fail_closed` |
| `record-construction-publication-rollback` | `publication-or-rollback-error` | `unobservable_fail_closed` |
| `unexpected-main-result` | `unexpected-result` | `unobservable_fail_closed` |
| `unknown` | `unknown` | `unobservable_fail_closed` |

The default is overridden by any uncertain cleanup, signal restoration, proof, ownership, deadline,
or publication fact. A region names only a local control-flow boundary; it never names a DNS, TLS,
remote, network, artifact, operating-system, or architecture cause.

## Envelope

`NO_RECORD_TERMINAL_REASON.json` is sorted UTF-8 JSON with one final LF. Its exact top-level keys
are `record_kind`, `schema_version`, `record_digest_basis`, `bindings`, `terminal`,
`cleanup_complete`, `observation_status`, and `record_sha256`. Values are fixed by the dispatch:

- `record_kind`: `tf00-f3b2-transfer-no-record-terminal-reason-v1`
- `schema_version`: integer `1`
- `record_digest_basis`: `canonical-json-with-record_sha256-omitted`
- `cleanup_complete`: boolean `true`
- `observation_status`: `absent`
- `record_sha256`: `sha256:` plus 64 lowercase hexadecimal characters

`terminal` has exactly `region`, `code`, and `visibility`; visibility is `candidate-private`.
`bindings` has exactly `r24`, `f3a`, `f3b1`, `r4`, and `candidate`. The candidate binding contains
exactly seven static file Digests and excludes this generated envelope to avoid recursive identity.
No raw exception, URL/query, response data, path, PID, socket, credential, output, timestamp,
workflow/history ID, observation field, disposition, report, selection, or maturity field is legal.

## Publication

The in-memory marker is retained until owned children are reaped, lifecycle scratch is removed,
descriptors are closed, signals are restored, listener/global proof succeeds, the candidate
verifier passes, and the envelope is atomically committed and self-digest verified. Any uncertain
obligation leaves no envelope. A successful acquisition publishes no envelope and starts no
service, worker, workflow, T2, or T3.
