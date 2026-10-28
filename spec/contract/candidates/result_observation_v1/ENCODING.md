# CT81 private result-close publication mapping

Accepted authority is r27 and the exact trusted tuple in the indexed plan. Existing
CT78/79 are pinned in full, including fixtures; CT30 fixture is additionally pinned.
Their transitive launchers verify unchanged native inputs, accepted package and
tools. `contract_inputs()` binds this launcher/pins/runtime and both parent input
identities. No reference or schema here issues a formal Contract or new Kernel type.

`Model(source, config, inputs, history=())` accepts the exact CT78 constructor
arguments (`config`, `admission`, `source_config`, `inputs`, complete `history`).
It reconstructs the actual native model and requires its current WorkOrder witness.
This selects one closing WorkOrder with one closed root, immutable required result
criteria and actual post-root fresh consume. The same actor/scope is enforced on
CT30 configuration, with one exact WorkOrder route and the two original execution/
projection stream owners. No child/new slot or alternate source state is imported.

Outer journal entries are closed shapes:

| Kind | Fields besides `kind` | Meaning |
|---|---|---|
| `source` | `envelope` | Original CT78 source observation, preserving conflicts |
| `close` | `envelope`, `witness`, `publications` | Original CT78 native close and zero/one exact CT30 commit |
| `publication` | `envelope` | Original CT30 publish/ack/receive/consume only |

The outer source key is `(kind, native idempotency)`, with complete tagged payload
commitment. Same payload returns a historical non-grant and does not append again;
different payload rejects. All original inner idempotency/expected-current rules
also apply. Complete history is the only restoration input; repeated or altered
recovery events reject. Typed state includes the source, publication facts/indexes,
projections/events/receipts, input binding, claims and accounting. A detached exact
cache can reuse already verified unchanged state; any divergence reconstructs the
complete baseline and journal. No caller seal/cache is accepted.

`preview_close(envelope, witness)` calls the original close on a disposable source,
returning proposed material only. The live close uses the same original entry. An A
disposition must yield exactly one WorkOrder successor and one publication; a B
disposition yields neither. Material reuses CT61 `content(native, projection)` and
compact `publication_content`: full original WorkOrder payload and CT79 progress
projection are committed by canonical Digest/length, with original source transaction.
Source request issuer/stream/route, expected head, whole material Digest and compact
bytes must match; idempotency is `ct81.source:` plus the commitment of the actual
close idempotency and native successor. CT30 checks its own actor/scope/current
guards and transaction facts. Model staging commits source and outbox together or
neither. This represents a local owning-model transaction, not a distributed or
physical storage guarantee. Publication's guarded time remains its own observation.

Native CT30 attempts/publication receipts remain separate from final consumer
application. The CT79 WorkOrder consumer path supplies the event, final receipt and
watermark atomically; the CT61 consumer-value commitment binds exact outbox, native
source, projection and next event. Forwarding/new source entries are not admitted.
Duplicate delivery resolves through the original receipt without a second event.

CT79's unchanged progress schema, exact ordered predicates/current conflict rules,
complete event chain, cursor-gap detection and reconnect verifier are reused. The
new stream/snapshot identities use a private `ct81:` namespace. The read cut binds
CT81 inputs, current native WorkOrder/projection, complete native source-journal
Digest and current route/receipt/watermark/events. Read integrity and cut are
rechecked after validation. A delivery gap returns original unresolved/no-sources
only after all native predicates qualify. The read adds no event, receipt or state.

The returned surface is precisely the authorized original WorkOrder/progress read,
with its fixture observation flag. It does not export the CT78 witness, Artifact
bytes or new native Run fields. All publication/domain/operation/contract grants
remain false. A later source conflict changes the read proof cut and remains in
history; the historical closed outcome stays closed. A fresh permitted read may
observe that committed terminal fact without asserting current result eligibility.
Persistent dispute blocking and future result consumption remain separate gaps.

All native limits remain. Each outer event uses CT77's unchanged preallocation
structural/JSON traversal (2 MiB, 100000 occurrences, depth48, string262144), and
each native envelope additionally receives its own original schema/budget checks.
Journal limit is 64 events/16 MiB; the retained typed state also undergoes the
original bounded traversal with a 16-MiB cap. Compact source content stays <=4096
bytes. Full proofs/history are retained; expanded occurrences are charged, with no
native 64-KiB flattening, limit increase, truncation or capacity promise.
