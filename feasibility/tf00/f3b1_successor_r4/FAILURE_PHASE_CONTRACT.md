# F3B1 successor failure-phase contract

## Identity

- Contract identity: `tf00-f3b1-successor-failure-phase-v4`
- Namespace: `feasibility/tf00/f3b1_successor_r4`
- Phase labels are local control-flow facts only and are not root-cause claims.

## Published phases

The verifier publishes only these phases:

`preflight`, `connect`, `request`, `response-headers`, `redirect-validation`, `response-body`,
`artifact-validation`, `archive-inspection`, `archive-extraction`, `runtime-probe`,
`dependency-probe`, `cleanup`.

Run-level transitions are:

`preflight -> artifact-loop -> archive-loop -> runtime-probe -> dependency-probe -> cleanup`

`artifact-loop` and `archive-loop` are verifier-only conceptual nodes and are never published in an
observation. Each artifact uses:

`connect -> request -> response-headers -> response-body -> artifact-validation`

An allowed GitHub response adds exactly:

`response-headers -> redirect-validation -> connect -> request -> response-headers`

before `response-body`. The locked artifact set permits at most one 302 redirect. Each archive uses:

`archive-inspection -> archive-extraction`

The verifier compares `(scope-rank, item-ordinal, hop-ordinal, phase-rank)` in strict lexicographic
order. Redirects increment `hop-ordinal` from 0 to 1 before re-entering `connect`; a new artifact or
archive increments `item-ordinal` and resets its hop ordinal. Any unknown phase, skipped edge,
illegal back-edge, repeated ordinal, second redirect, or ambiguous transition fails closed.

## Sanitized failure codes

Only `deadline`, `io-error`, `protocol-error`, `validation-error`, `resource-limit`,
`cleanup-error`, and `unknown-phase` may be persisted. Raw exception text, URL/query, headers,
response body, credentials, temporary absolute paths, and DNS/TLS/remote conclusions are never
persisted.

Each failure record has exactly `artifact_id`, `initial_host`, `phase`, `code`, and
`cleanup_complete`. `artifact_id` and `initial_host` are the locked stable identity for the
current artifact or archive, and are `null` for run-level, runtime, dependency, or cleanup
failures. No scope, ordinal, URL, exception, path, header, body, or provider-specific field is
published.

## Observation digest

The observation is canonical sorted UTF-8 JSON with one final LF. `observation_sha256` is the
`sha256:` digest of those canonical bytes after removing the `observation_sha256` field. The fixed
`observation_digest_basis` value is
`canonical-json-with-observation_sha256-omitted`. Consumers must recompute this digest.
