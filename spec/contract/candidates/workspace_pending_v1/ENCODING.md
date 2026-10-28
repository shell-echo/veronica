# Pending encoding and source limits

The private version is `ct118.workspace-pending.v1`. Existing CT07/CT02/CT01
JCS, strict primitives and reference framing are reused. The
[closed Schema](schemas/pending.schema.json) registers the exact pinned CT117
key/ref/lineage types and CT07 full merge-request type. No new generic validator
or Provider-private identity enters the platform facts.

Sources are exactly `{workspace:{producer:{seed,fork},history:[claim,plan]},
execution:[create,activate],merge}`. Container shape and fixed counts are checked,
then each of the seven raw segments is independently preflighted under native
64KiB/depth/node/string limits before copying or native reconstruction. The
combined source may exceed one segment's size; it is always exactly seven bounded
segments, never an unbounded journal or expanded native budget. Each pending
event and other owned-state field is separately bounded by native primitives.

Source roles are explicit: native BP04 replays namespace claim and planned
lifecycle; native CT06 replays create and activate to current refs; native CT07
replays the fork and validates the whole unexecuted merge. Full Workspace rows/
current refs in the merge database must equal the actual fork owner. Native
predicate/record errors, nonmerged/conflict, unavailable source or a wrong
Run/context relationship reject before a pending transaction. Workspace and
Execution source reconstruction objects are disposable, never additional writers.

The pending request contains operation/idempotency/null initial predecessor;
BP04 scope/planned refs; actual WorkOrder/Run/ownership/originating execution;
Workspace head; actor/full lineage/purpose; Resource/holder/holder-policy and full
merge-envelope Digest. Native initial Run revision2 is distinct from ownership1.
The actor relation is create.actor = activate.actor = native Digest(Workspace
actor ref); ordered lineage is exactly business/client/tenant/principal. Both
native criteria purposes match, and Run/WorkOrder cuts are exactly the fork cut.
This bounded source relation is not authentication or a holder Binding.

Pending authorization is a distinct `workspace-pending-authorization` record,
with a stable per-key identity, positive revision and exact record bytes. Its
payload is issuer BP03-Authorization, owned key, complete command Digest and
seven-entry source basis, current and allowed. Each raw source Digest uses the
native canonical bytes. Marker/Digest integrity does not authenticate the source;
independent protected current authorization is an explicit fixture premise.

The immutable `workspace-writer-assignment` payload includes private input locks,
issuer BP01-Context, owned key, pending/generation1/null previous, full request
bounds and full merge request; original fork source, actual Workspace cut and
Digests of native activation and counterfactual merge results; source basis,
command, authorization and publication identity. Its ID depends only on the owned
scoped key. The native counterfactual result is bound as validation provenance;
it does not mean a committed source merge. The public pending result and grants
explicitly retain workspace_applied=False and all-false rights.

Pending/current, idempotency and `not-sent` publication commit in one staged
Context step. The input owners' refs remain cross-authority references. Before-
commit failure preserves absence; after-commit response loss preserves pending
and permits exact historical retry. Retry validates source/authorization then
returns detached original knowledge; it cannot append or start work. Changed
payload or any second proposal conflicts under the same slot. Restoration takes
the full one-event primitive assignment journal and full sources, not output
records/current pointers. All public views are detached. Typed JCS-byte sealing
detects raw source, owned current/cache and boolean/numeric alias corruption.

No allocation/Lease, holder Binding, active assignment, work/use admission,
Workspace mutation, physical ownership/fence, global authentication/currentness,
completed suspension or maturity is issued. Later BP04 allocation consumes this
exact owner-produced pending and independently checks its own planned predecessor;
it cannot treat a cached pending response as current permission.
