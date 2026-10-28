# CT88 finite tree-result publication encoding

## Ownership and bootstrap

Model(source, config, inputs, history=()) requires exact CT87 constructor fields
including complete original source, authority_source, continuation_history,
source_config, inputs and history. Original CT87 validates its own bounded inputs
and replays that complete history before the new owner copies any caller source.
The current WorkOrder witness must exist: root/child closed, required child succeeded,
root own result succeeded/failed and new conformant post-root-close CT43 consume.
Caller snapshots/seals or already closed WorkOrders cannot bootstrap this entry.

The native owner retains complete original bootstrap/proofs/history. Outer bootstrap
metadata holds only fixed profile/config/input commitments and its starting journal
commitment, original native base and invocation; it does not duplicate/import a source snapshot or replace any proof.
Earlier source facts are a protected baseline; only the new WorkOrder close is
published. CT87/CT58 remains the only live execution writer. CT30 source, publication,
Inbox and final consumer writers remain distinct original roles.

## Events, commits and replay

Close: {kind: close, transition, witness, publications}. The transition and witness
are exact original CT87 inputs. The original CT58/CT06 close compares all three
current facts and preserves Runs/wait/criteria while propagating exact root outcome.
Preview applies it only to a detached owner and emits no grant or commit. Native A
requires exactly one matching original CT30 source commit: actual WorkOrder native
row and CT79 projection, transaction/idempotency, expected source head, route, actor/
scope and exact compact canonical Digest/length all bind. Missing, extra, stale or
forged publication leaves both owners unchanged. Native B has no publication.

Source: {kind: source, envelope} enters the same original parent CT43 owner.
Authority: {kind: authority, envelope} accepts only original authorization revocation,
never new grants/approvals or arbitrary execution transitions. Publication:
{kind: publication, envelope} accepts only original publish/ack/receive/consume for
an exact outbox produced by this entry. Original guards/Lease/fencing/handling remain
required protected inputs. New-event shape and complete bytes are bounded first.

Outer idempotency binds event kind and exact request identity to the complete event
Digest. Native CT87 retains its shared source/authority/execution namespace. Exact
replay is historical, creates no new grant/application/event and returns deep detached
nested results. Changed payload conflicts. Before-commit failure leaves the previous
composition; after-commit response loss recovers from complete original inputs and
outer journal, then resolves to the original receipt/result. All staging checks and
bounds finish before the one outer commit. This is simulated local atomicity, not
physical durability/concurrency evidence.

Original CT79's consumer plan binds exact source/projection/event. Only the original
CT30 final consumer commit appends that event and receipt/watermark once; a duplicate
native delivery resolves through its original final plan. Transport publication,
acknowledgement or Inbox attempt alone does not supply a final observation.

## Reconnect and late knowledge

The original CT79 WorkOrder schema/projections/snapshot/event reconciliation and
predicate checks are reused. Current cut binds CT88 inputs, all three native current
facts, original bootstrap base/invocation commitment, complete ordered native journal
commitments, publication config/route, current
WorkOrder/projection and sequence/receipt/watermark/events. Per-event commitments
use the original bounded complete JCS event and an ordered domain-separated list;
complete events stay retained and fully charged. No digest substitutes for a proof.
Every original predicate is validated before even a publication-gap reply. The cut
and owner integrity are checked again after read; intervening source or delivery
changes invalidate the result. Gap replies have no partial facts/grants.

Returned data stays the original CT79 WorkOrder/progress surface. No root/child
native row, result witness or Artifact bytes are added. Reading a committed terminal
fact is not current result eligibility. A pre-close adverse source blocks closure;
a post-close conflict stays retained without recomputing outcome or reopening the
identity. Fresh read predicates remain independent normalized protected inputs.

## Complete bounds and isolation

All native budgets remain unchanged, including CT87's four fixed complete segments,
shared8MiB state/seal budgets,64 shared events/16MiB journal and CT43's16-event cap.
The outer journal allows64 events/16MiB, including its initial minimal bootstrap
metadata; every new event uses original2MiB/100000-occurrence/depth48/string262144
traversal plus the original CT30 schema/envelope bounds. Compact content remains4096
bytes. Bounds run before dependent copying/whole-value encoding.

The new outer logical state explicitly has five fixed complete segments: native
CT87 source provenance, execution/authority, parent CT43, native wrapper/bootstrap/
history/claims/inputs, and outer publication/projections/receipts/bootstrap/input/
history/claims. Each has100000 expanded occurrences/depth48/string262144; fixed
structural ceiling500000. All five share8MiB encoded state, with another8MiB for a
complete seal. Every repeated occurrence is charged. Original native segments are
not flattened into CT81's inapplicable single segment and no old budget changes.
No dynamic segmentation, proof omission, truncation, deduplication discount or
capacity guarantee. Snapshots, witnesses, fresh/historical replies and read outputs
are detached; typed owner and outer state tampering fails integrity checks.
