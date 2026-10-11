# CT36 finite platform events and operational convergence

## Authority and fixed profile

Platform Event and Operability Authority owns envelopes, stream-local append,
consumer cursors, explicit loss and operational procedure facts. It never writes
source domain state, grants operation authorization/Lease/fencing, rotates real
credentials, performs physical recovery, or promotes a deployment. Every result
retains all grant flags false; predicate conformance is only a finite check.

`Model(config,history=())` fixes one actual CT35 configuration, one actual CT33
resource configuration, 1–4 streams and one immutable operational descriptor.
Each stream has its own exact identity, CT35 request slot/scope, identity projection
revision, immutable retention policy and consumer identity. Two different streams
may independently start at sequence 1; there is no global sequence/clock order.
Same logical stream identities under competing revisions are invalid. Source slots
carry exact Tenant/product/actor/Capability/Profile/Binding through the CT35 config.

The procedure is one of backup, restore, upgrade, configuration rotation, secret
rotation, schema migration, data migration, drain, rollback or single-region
failure-domain recovery. Its identity is `platform-technical-operation`; exact
source/target revisions, region/failure domain, purpose, precondition refs and 1–4
affected authority/subject/source/target tuples are bound. Duplicate authority and
subject tuples reject. CT33's subject, payload Digest and purpose must bind this
whole descriptor; its lineage, scope, actor, Capability/Profile/Binding and
configuration match the first CT35 request. Other stream Tenants do not expand the
procedure's scope. Secret rotation contains references, never secret materials.

## Protected boundaries and atomic history

`apply` consumes protected input fixtures; it does not authenticate arbitrary
callers or prove source completeness. BP03 authorization is a separate exact
command/config/domain-bound record with authorized/denied/unresolved outcomes.
Event and operation authorization slots are separate. Operation commands also
carry an exact command-bound Resource Lifecycle projection, resource config Digest,
Lease proof and allowed predicate. Role IDs are fixed, revisions are monotone and
same-reference rebinding fails. A fencing generation cannot be rebound to another
holder/token or decrease after it has been observed. These checks do not manufacture
real BP03 authority or a global fencing service.

Commands bind action data, expected global command head and idempotency. New facts,
indexes, cursors, current heads, replay response and publication intent commit in
one staged local transaction. Before-commit failure leaves no state; after-commit
response loss retains the whole result. An exact original envelope replay returns
historical refs without reinstalling its old guards. A changed payload conflicts.
Restart reconstructs typed state from the complete bounded journal; duplicate
journal commands and cache mutations reject. Replacing the whole supposedly
protected journal coherently is outside this integrity premise.

Rejected commands do not persist newly supplied negative upstream inputs. Source
owners must not subsequently supply an old cut as current; this finite model does
not prove durable currentness after rejected external attempts. Public results are
copies. Limits are 32 events per stream, 16 operational observations, 16 checkpoints,
64 commands, 512 records and reused 64 KiB primitive inputs. Bounds reject atomically.

## Event append and directed source consumption

`append` projects only a capacity-request, capacity-admission or capacity-reservation
fact. Its canonical record, owning issuer, exact source config/slot, source cut,
full payload and payload Digest remain bound. Identity projection preserves all
source payload fields; it cannot interpret them as a new domain decision. Append
assigns the next unique stream-local sequence and embeds stream/sequence cursor,
projection, retention policy and first append command/idempotency binding. The same fact on the same source cut resolves to
one event; changed bytes or a different cut conflict rather than rewrite it.

`append_capacity(actual_ct35_owner,envelope)` validates the actual owner's entire
current history/cache, exact fixed config and current source command cut, then
resolves the exact owned source fact and compares payload bytes before applying
CT36. It never mutates CT35. A fact may be historical within that current source
cut; its event remains historical when the owner advances. Adapter calls always
revalidate the current source, including retries; raw historical replay does not
prove fresh source currentness. Raw `apply` assumes the equivalent protected input
premises and is not claimed as a mandatory production gateway.

## Consumer cursor, loss and replay

`read` and `replay` bind stream, exact sequence/event/source cut, consumer, projection,
policy, current retention decision and expected consumer cursor. A retained next
event advances one position. An already consumed retained event resolves explicitly
as duplicate. Replay is separately policy-controlled and has an explicit outcome.
Wrong stream/cursor/Digest/source/policy/current-retention inputs reject.

Requesting a later event produces a gap record enumerating retained, missing,
compacted or retention-lost predecessors; it never silently advances the cursor.
A missing next event remains missing. A compacted or retention-lost requested event
is explicitly unavailable, even if it was historically consumed. A replay-disabled
policy returns replay_denied. Every consumer fact includes the input binding,
payload Digest where available, command/idempotency binding and before/after cursor. No consumer outcome writes
source current state or grants eligibility to that source.

`retire` appends an expected-current decision extending a stream prefix, marking
newly affected entries compacted or retention_lost under the exact versioned policy.
It does not erase or mutate events, restore previously lost data, advance a consumer,
or claim BP03 data retention/deletion authority. Archived fixture bytes remain for
history verification; this is logical availability, not physical erasure. There is
no implicit gap repair, snapshot replacement, cursor reset or global ordering.

## Operational lifecycle and convergence

`begin` requires current positive operation authorization/fencing plus a protected
precondition record bound to config, expected command head and the exact declared
preconditions. It creates one immutable operation and a begun decision. Unknown or
failed preconditions cannot start it. There is no re-begin/reset under the same
operation identity. A subsequent rollback or retry requiring a new procedure needs
its own declared identity; reconstruction is not a production reset API.

`observe_operation` retains tool-exit, health and restored-bytes observations, bound
to the exact operation, source/sequence, raw Digest and observation outcome. They
may arrive with negative guards, so failure knowledge can contract eligibility.
Full identical payloads deduplicate even under a new wrapper; distinct/conflicting
payloads remain. Exit code zero, healthy infrastructure or restored bytes alone
never emits a successful operational decision.

`checkpoint` binds current operation decision and previous checkpoint, a protected
checkpoint-artifact ref, the complete observation cut and current authorization/
fencing. The checkpoint bytes and physical checkpoint action are not implemented.
A new checkpoint invalidates the prior convergence cut until explicit reconciliation.

`reconcile_operation` requires the exact operation predecessor, complete observations
and nonempty current checkpoint chain. It consumes one protected result per declared
affected boundary, in declaration order. Every result binds its correct issuer and
boundary, config, operation, predecessor, full observation/checkpoint cuts and exact
current CT33 proof. Missing, extra, duplicated or misbound results reject. Any failed
boundary yields failed; otherwise any unknown yields unknown; all must succeed for
a succeeded decision. All individual dispositions remain in immutable results.
Protected owner results explicitly evaluate the full cut, including conflicts;
the oracle does not select the latest observation or infer owner success from tools.

New evidence invalidates a previous successful cut without erasing it. An explicit
new reconciliation can close a new full cut; rewrapping old results cannot. A failed
or unknown operation blocks the entire declared procedure, conservatively including
any successful sub-boundaries. `operation_status` reports the last decision and
whether its cut and known predicates remain clear; it is not a live Lease check.

## Actual CT33 directed checks

`fence_guard(owner,request,revision,proof)` checks the actual CT33 owner/config and
calls its current `check_use(proof)`. `apply_operational` compares the full supplied
projection with this current check before the local CT36 transaction. CT33's own
authorization binds CT33 commands; it cannot replace CT36's separate BP03 decision.
No source owner is mutated and no distributed atomicity is claimed.

`consume_operation(owner,proof)` requires a succeeded current complete cut, known
positive authorization/fencing and an actual current CT33 proof identical to the
one used by that convergence. Revocation, renewal/holder/token changes, unresolved
resource effects and stale proof block it. A new current proof requires new explicit
operational reconciliation; a health observation cannot bridge old and new sessions.
The returned operability predicate grants neither actual reuse nor promotion.

## Limits and continuation

Affected-owner results, source/authorization authenticity and complete current cuts
remain protected premises. No actual backup, restore, upgrade, migration, secret
rotation, physical retention, global fencing or persistent/distributed concurrency
is proven. Full BP03 and affected-owner composition remains independent work.
Next is F07.8 vendor-neutral observability under member08 and ADR-BP04-008-R1,
requiring its own indexed plan. Full Contract and Application remain unfinished.
