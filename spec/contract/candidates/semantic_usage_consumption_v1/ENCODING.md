# CT66 finite semantic-to-usage correspondence

## Bootstrap and causal ordering

`Model(semantic, accounting, history=())` receives an empty actual CT43 journal
and a native CT18 bootstrap with source_history, authorization_history and exactly
one actual project event. Full CT15/CT14 history is replayed unchanged. The
project must have one actual technical-operation and no source/recognition/Entry.
Projection therefore precedes semantic operation creation: its accounting
reference never depends on a future completion or its own source registration.

One authenticated Principal/scope, requested operation, semantic revision,
dimension/unit and original occurrence are selected. CT43 config actor/scope/
purpose equal the projection. The actual Port/Profile refs must be identical;
CT43 additionally retains its full PortRevision/surface. The pre-operation
source-cut encoding commits surface, requested semantics and full immutable source
vector. CT15 and CT18 use that exact cut. No implicit label equivalence, unit
conversion or source transformation is performed.

`identity(projection_row, source_base)` constructs three distinct typed encodings:
accounting-operation commits the full actual technical-operation row and native
bootstrap; operation-authorization commits its exact historical CT15 decision and
actor/scope; capability-invocation commits its protected BP01 operation/WorkOrder/
Run, actor/scope/purpose, Provider/attempt and source cut. Original refs remain in
the encoded association. These encodings issue neither new execution identity
nor authorization. Invocation/attempt authenticity and the native invocation
guard remain protected external premises. CT18's separate Capability lifecycle
input does not become a new CT09 lifecycle writer.

For Transformation mode actual CT43 reconstructs CT12 and references its unique
current completion. It calls completed-only CT12 consume only for completed
results. No generic observation can create a competing Transformation completion.
The CT12 intent's ProviderBinding equals the technical projection's Binding;
other Provider context fields remain protected rather than a full Provider adapter.

## Current semantic provenance without accounting permission

All CT43 revise/decide/consume commands enter the composite's actual native owner.
Before register/recognize its latest command must be a current consume of the
fixed operation/completion with native sources, predicates and effects checked.
Both conformant and unresolved consumption are admissible provenance: neither
can authorize accounting. A later semantic revision blocks new source/recognition
in this fixed profile, but leaves all historical decisions and application valid.
An updated completion on the same revision requires another current consumption.

`association()` returns a domain-separated semantic-usage-association record. It
retains native config/journal cut, exact operation/completion/consumption and
outcome, any CT12 completion, and full CT18 projection/typed identity. CT18 only
admits protected-provenance references; `provenance(association)` explicitly
commits this whole record under that kind. It does not relabel the semantic ref.
A newly registered source must contain the exact current alias. Unknown reserved
CT66 provenance references anywhere in supplied accounting input reject before
native use, so an unrelated row cannot occupy a future managed identity.
Registered sources preserve their original immutable provenance, even if semantic
results later change. Exact historical replay creates no new source or permission.

Quantity, dimension/unit, raw Digest, source identity/revision, duplicate/conflict
keys and observation/received cuts remain independently supplied protected source
facts. The adapter does not derive them from semantics or output bytes. Actual
CT18 registers/deduplicates sources, checks the whole occurrence set and applies
independent policy, commitment and Settlement state at recognition. Completed
semantics can accompany denied/unresolved accounting; failed/unresolved semantics
can accompany independently allowed nonzero usage. Missing sources cannot prove
zero; an explicitly recognized zero still grants no no-usage attestation.

## Fixed native handoff and unique application

Before handoff only native CT18 register/recognize can change accounting facts;
project is bootstrap only. Late sources may register but cannot replace an
already allowed original. `handoff` consumes the exact current `usage_cut()` and
requires a recognition decision. It builds native CT31 configuration from the
owned preapplication history and checks exact restored owner equivalence. It
then relinquishes the old CT18 owner. No private CT31 owner mutation or caller
provided applied bootstrap is accepted.

After handoff new register/recognize commands stop. Application commands go only
through native CT31 and its exact immutable CT18 decision; no quantity/unit/Entry
field is recomputed. Denied/unresolved decisions have no A-path. CT31 atomically
couples the native Entry/claim/watermark/application with its common accounting
entry/outbox/publication claim. Pending/unknown prevents another attempt or a
replacement decision. Exact authoritative reconciliation can apply the same
decision; no callback or bare success can create an Entry.

Lost application responses preserve the actual CT31 lost-response journal. A
recovery command reads that owner's authoritative successor, not a caller Entry.
Historical command replay does not reapply or republish. Post-handoff new source
ingress, later original/adjustment and Settlement reopen need independent plans.

## Journal, faults and limits

Closed events have kind/idempotency plus envelope for semantic/usage/application,
expected for handoff, or command for recovery. One composite idempotency namespace
binds complete event bytes; changed content conflicts across event kinds.
`history()` returns event/response pairs; response is received or lost. Full replay
reconstructs exact typed owners and all composite state. It cannot prove external
freshness of a separately supplied self-consistent old snapshot: complete fresh
authenticated serial-owner inputs remain premises.

Each public apply stages a detached full model and compares the live state across
application. Before-commit failure changes nothing; after-commit loss commits the
whole stage and replays historically. Recovery grants no new operation, amount or
application. Metadata fixture flags describe new local facts only; operational
and maturity flags remain false. Snapshots/results/inputs are detached.

Original primitive/schema/segment limits remain intact. Composite adds at most
24 events / 32 MiB and at most 8 MiB per semantic envelope. No real transport,
metering, storage transaction, authentication service or global fencing runs here.
