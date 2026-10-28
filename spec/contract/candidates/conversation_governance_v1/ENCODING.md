# Finite CT59 adapter encoding

## Authority and ownership

The selected architecture is accepted r27. The pinned CT08, CT23, CT24 and
transitive owners retain their own schema, immutable records, current heads,
policy and outcome rules. This adapter introduces no new domain permission.
Existing JSON Schema / canonical JSON / SHA-256 and unittest suffice; a generic
policy engine cannot supply owner facts or immutable source provenance.

The API is an in-process fixture model. Objects must be exact bounded JSON types;
no callbacks, external resolution or live source authentication are performed.
Trusted seed BP01 state and exact CT14/15 histories initialize the model. Scope
and actor are resolved through actual CT02 lineage and must be the same Principal.
Application identities visible in existing owned seed records cannot be reused as
new work. A state-only CT08 seed does not contain all previous read identities;
those require protected prior history or a fresh identity namespace. Full CT59
recovery uses the original seed plus its complete journal, including prior reads.
The event journal has at most 64 entries and 16 MiB. Each event is at most 512 KiB;
owner schemas retain their narrower per-field and database bounds.

## Closed event forms

`owner` contains `kind` and a CT24 `envelope`. It permits actual owner issuance
and CT22 classification via CT23, but excludes raw downstream consumption and
the deletion-only execution adapter. Scope/actor are fixed. The reserved
`ct59:consumer:` idempotency prefix cannot be issued by this entry point.

`observe` contains `kind` and a schema-valid CT24 `consume-lifecycle`-shaped
`envelope`. It **does not consume that decision**. It validates bytes, closed
references, input-cut/base, lineage, immutable identity and monotonic knowledge
through the pinned pure owner preparation path, then persists the database as
the current observation. Its receipt projects the request, its validated input-cut
and payload Digests, and journal position. The cut binds all owner database content
using the existing order-normalized encoding. Repeated observations are separate
ordered observations. The model base composes separately validated seed/history
Digests, respecting the upstream per-value canonicalization limit.
Eligibility, complete copy inventory and current classification are checked by
the subsequent actual owner calls; an adverse or incomplete observation does not
become a positive lifecycle fact. The protected source must supply a complete,
authentic cut. An unobserved external change cannot be discovered by this model.

`consume` has exactly `kind`, `envelope` (native CT08), `observation`, `privacy`,
`retention`, `hold`, `lifecycle_cut`, and `sources`. The latter is a canonically
ordered list of `{native, subject}` exact refs. Only the model's stored current
observation is read. Passing a replacement governance database is not supported.
Observation and consumption are separate transactions: a rejected consumer
cannot undo an earlier successful observation of withdrawn consent, higher
revision, conflicting source claim or retired classification.

## Exact projections and source coverage

`project_ref(kind, value)` hashes the complete canonical value into a local typed
reference. Native CT08 lineage strings are hashes of the four CT02 identities;
actor and scope refs hash the full resolved actor/scope. Representation refs hash
the exact CT23 representation string. These are adapter encodings, not newly
issued Blueprint source facts or a claim that unrelated representations match.

The technical requested-operation target hashes the complete native CT08 request,
and its payload Digest is that request's canonical Digest. Source-cut projection
includes the complete request and sorted unique native source refs, preserving
the distinction between different source identities with identical bytes.
Each CT22 subject binds the full canonical native source payload Digest, exact
provenance, representation, source cut, owner and lineage. Source membership is
derived from actual history/messages or Memory cut, not from the caller's map.
Share/revoke also require the model's complete current branch inventory.

Privacy context must match the exact native asset, action, actor, purpose, source
cut and destination. Memory store/merge use the actual speculatively computed
CT08 successor ref. The source-cuts proof precedes the managed governance proofs,
so this target is stable across their ref binding. This is discarded unless all
checks succeed. Memory owner/scope and destination session are separately bound.
For store/merge that session is `data.origin_session`, for other Memory actions it
is the top-level `session`, and share/revoke use `subject`. Conversation read,
append and branch have no independent native destination field: their destination
is a local projection of the complete request, not an arbitrary route or external
session. Every action checks this exact destination against its owner context.
The finite share/revoke recipient is the same resolved Principal; arbitrary
same-Tenant or cross-Principal recipients require later explicit admission.

## Current checks and application

Native CT08 validates all its required proof payloads, upstream order and immutable
references, performs internal-head CAS, and computes a speculative result.
Managed classification/privacy/lifecycle proof identities bind actual exact
owner refs and the request. `bind_proofs` changes only this encoding and upstream
refs; it does not manufacture a positive protected predicate. The other CT08
proofs, including handling and final authorization, remain mandatory premises.

The adapter resolves the actual CT23 access decision and matching CT24 retention /
hold context, classification sequence, inventory and shared owner current cut.
It actually calls CT24→CT23 `consume-privacy` and two CT24 `consume-lifecycle`
operations, which re-evaluate current owner inputs, decisions, policies and time.
Known required/not-required retention and held/released hold outcomes are all
possible; none grants access, creates a copy obligation or implies deletion.

If a delete head exists, the pinned owner's read-only `_decision` re-evaluates it.
Known authorized and denied deletion intents do not themselves block or grant
access. This narrow state inspection is not a public CT24 `deletion-denied`
consumption receipt. Any completion head blocks this full-payload profile,
including incomplete/unknown copy coverage. This does not declare incomplete
deletion completed: a per-copy eligibility adapter would need a separate plan.

All owner receipt creation and BP01 application commit only on the same staged
model after every check. Semantic failure records an unresolved outcome with no
source/records; malformed structure rejects without changing the model. Current
observation knowledge is preserved. Publication intents remain fixture records,
not CT30 durable publication or physical side effects.

Exact historical replay cannot change state or consume journal capacity. It
returns no source/records and sets both fresh fixture flags false. Changed native
payload under an old identity rejects. `check_read` rechecks current governance
and CT08 even after historical success/failure; it never commits new receipts.
Recovery replays the full ordered event journal from the exact fixed seed and
owner histories; it is deterministic fixture reconstruction, not runtime storage.

All real permission flags stay false, including operation authorization, privacy,
data access, export, physical deletion, restore visibility and platform Gate.
Only a freshly checked fixture read sets `fixture_source_consumable`; an actual
finite BP01 mutation sets `fixture_bp01_applied`.
