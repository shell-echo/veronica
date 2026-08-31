# Transfer failure phase contract v3

This local contract is a candidate-private diagnostic boundary, not a platform contract.

## Phase graph

The runner begins with `run/preflight`. This candidate accepts only a legal prefix of the immutable
artifact graph for increasing `item_ordinal` values; archive, runtime, dependency, and cleanup
scopes are deliberately rejected even though they exist in the shared helper enum:

`connect -> request -> response-headers -> response-body -> artifact-validation`

For the two locked GitHub artifacts, one validated redirect may insert
`redirect-validation -> connect -> request -> response-headers` at `hop_ordinal=1` before the
body and validation phases. A failure may end any transfer prefix. The helper's remaining accepted
scopes (`archive-inspection`, `archive-extraction`, `runtime-probe`, `dependency-probe`, and
`cleanup`) remain immutable shared enum values but are not emitted or accepted by this candidate.

Events contain exactly `scope`, `item_ordinal`, `hop_ordinal`, and `phase`. Scope and phase values,
ordinals, redirect count, and strict ordering are validated by the immutable helper's
`PhaseTrace`. No URL, header, body, exception, process, socket, path, or credential is an event
field.

## Failure codes

The only codes are `deadline`, `io-error`, `protocol-error`, `validation-error`, `resource-limit`,
`cleanup-error`, and `unknown-phase`. They are normalized by the immutable helper; raw exception
text is never stored.

## Publication rule

The record may identify only the locked artifact ID, initial host, legal event prefix, finite
failure phase/code, cleanup boolean, fixed provenance bindings, and `observation_status=absent`.
It is created only after all owned children are reaped, the lifecycle root is removed, listener and
global-state checks are unchanged, the candidate verifier passes, and the canonical record digest
is valid. Any uncertain cleanup or verification failure leaves the record absent. The caller scratch
parent is never evidence and is never removed.

Publication uses an exclusive per-invocation temporary hard link and device/inode ownership token.
If a post-link deadline check fails, the runner makes only a single best-effort unlink after
rechecking that token; a replacement inode is never removed and the operation fails closed.
