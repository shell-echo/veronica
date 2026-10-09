# CT17 finite Credential encoding

## Authority, identity and protected inputs

Closed JSON Schema 2020-12 and CT01 JSON/JCS bind exact kind/id/revision/Digest
references. Integrity is not issuer authentication. The complete accepted r27
package and catalog source projections are checked; actual CT16/CT15 code and
schemas are pinned and reused. Input and source cuts, persistent reference bindings,
semantic identity slots and observed revision high-water marks remain independent.

The outer database contains Credential rows/current refs and the exact CT16 database.
CT14 commercial provenance, CT15 authorization and CT16 approval inputs keep their
existing validations. Bootstrap accepts only the bounded CT14 source journal and
CT15 grant-issuance/revocation journal. Replay restores the combined state from
those exact sources and the ordered CT17 journal, without Git or caller-owned heads.

Protected synthetic input records are:

- `credential`: one governed identity and immutable revision, with complete rotation
  predecessor chain. Issuer, source identity, logical name and principal lineage
  are non-recycled. Integrity is an exact protected-metadata reference only. Purpose,
  resources, actions, capabilities, Provider bindings, protocols, directions and
  validity are explicit; equal external labels/handles do not merge identities.
- `credential-ref`: exact Credential revision, principal scope, governed resolver
  and protected handle. The handle's payload is neither present nor resolved.
- `credential-state`: BP03 active/revoked/unknown input for a logical Credential.
  Its exact reference is the revocation watermark and its selected revision must
  match. Full predecessor history and unique semantic slot reject favorable aliases.
- `credential-context`: BP02 projection for an exact operation, actor/lineage,
  Port/Profile/lifecycle, Provider definition/service/Binding, purpose/resource/
  action and protocol/direction. It is not an issued Provider lifecycle decision
  or replacement for full CT10 composition.
- `credential-intent`: exact operation/actor/lineage, context, Credential revision,
  protected ref, revocation watermark and resolution purpose. It grants no use.
- `credential-policy` and `credential-rule`: protected BP03 exact-request policies
  for grant decisions and revocation, respectively.
- `resolver-result`: governed resolver's exact attempt/reservation result, with
  released, failed-before-release or unknown outcome. It cannot mint a grant.
- `credential-reconciliation`: accepted protected BP04 input binding an exact
  attempt, unknown reservation and original observation. Outcomes are released,
  not-released or unknown; BP03 owns the resulting use successor.

The finite profile requires the same authenticated principal and exact scope as
the operation and Credential. Service delegation is not implicit. Current inputs
reject duplicate semantic identities, alternate favorable assertions, byte
rebinding, omitted observed higher revisions, missing predecessors and conflicting
current pointers. Real protected-source authentication and wholly omitted unseen
external successors remain external seams.
An explicit Provider definition/service/Binding tuple is required in this profile;
provider-free applicability needs a later independently governed profile.

## Operation authorization precedes CredentialGrant

CT15's optional exact `credential` intent participates in its semantic policy and
predicate Digest. Default hooks reject it in standalone CT15/CT16. CT17's fixed
internal composition checks its current dimensions and invokes the actual evaluator
with every commercial/grant/operation/policy/predicate check. Unknown requirements
fail closed, as does a supplied intent when no Credential is required. No serialized
callback, Boolean or caller-selected implementation can bypass those checks.

CT16 still commits Approval use atomically with an authorized decision when required.
That use cannot be refunded because Credential issuance or release later fails.
The resulting authorization is a grant prerequisite, not protected material access.

`decide` binds exact current authorization, intent, actor/scope, validity, use limit,
policy and expected-current decision. It reevaluates actual current authorization,
including its consumed Approval successor when applicable, without generating a
positive downstream consume result. Only granted creates a CredentialGrant;
denied/unresolved create none. The grant retains exact WorkOrder/run/operation,
Capability and Provider refs, Credential/ref/revocation, protocol/direction/purpose/
resource/action, authorization, approval, policy, validity/use limits and immutable
decision/event provenance. Time contracts the operation and every Credential input;
use count cannot exceed operation units. Absent dimensions are not wildcards.

At most one positive grant may be issued for an operation identity in this profile.
Later negative decisions invalidate it without erasing consumption or permitting
renewed capacity. New operations need fresh exact authorization and policy. Renewal
of an existing operation's grant is outside this profile. `revoke` requires current
grant, actor, exact protected rule and CAS; it creates a revoked successor. Expiry,
rotation, revocation or drift stops new reservation/release. No clock, observation
or reference restores a grant.

## Reservations and release boundaries

`reserve` validates the complete grant/upstream chain and claims the immutable use
watermark with CAS. A reservation binds grant/operation/actor/scope/resolution
purpose, idempotency, payload Digest and expected-current predecessor. All states
except released remain unavailable. Competing final-use requests cannot both win;
there is no authoritative mutable counter.

`begin-release` requires a reserved use and revalidates the full chain. The actual
CT16/CT15 consumption call additionally requires the owned current CredentialGrant
and reservation proof. Direct nested consumption without that proof fails closed.
An immutable attempt binds exact authorization/resolver and marks the use pending.

`resolve` accepts only an exact protected resolver result for the pending attempt
and reservation. Released is the synthetic governed material-release event: it
rechecks current grant and actual authorization consumption, then commits consumed
successor and publication together. No asynchronous external release occurs here;
a real system needs separately qualified enforcement, fencing and cleanup.

Failed-before-release creates a failed successor; only then may `release` create
one explicit released successor. Reserved, pending, unknown and consumed states
cannot release. Re-reservation still requires every current input. Successful
release consumes once regardless of later dispatch failure, cancellation, timeout,
unknown external operation effects or Audit claims.

Unknown cannot be retried or resolved by another resolver report. Only `reconcile`
consumes a current exact BP04 input and lets BP03 create consumed, failed or still
unknown. Not-released convergence still needs explicit release before availability
returns. Historical consumption may be recorded after revocation/expiry, without
calling the positive material gate, restoring authority or releasing again. The
original immutable observation remains unchanged.

Same-idempotency/same-payload replay returns a detached historical result with no
new attempt, consumption, release or publication; different payload conflicts.
Recovery replays the ordered journal without invoking a real resolver. All output
operational/maturity flags stay false even when a nested fixture consumer or
synthetic use outcome is positive.

## Atomicity, limits and remaining work

Each transition stages the entire Credential and CT16/CT15 state, knowledge,
idempotency, journals and publication before committing. A late failure leaves
both original models unchanged. Immutable schemas are shared as mechanics only.
This proves serial CAS/transaction semantics, not durable or distributed behavior.

Primitive values retain CT01's 65,536-unit/byte and depth-32 budget. CT17 accepts
64 own rows/current refs and a 1 MiB aggregate envelope; nested CT16 512 KiB and
CT15 256 KiB limits still apply. Sets have at most eight entries. Recovery allows
64 CT17 events and 16 MiB plus separately bounded bootstrap journals. There is no
remote schema retrieval, network, installation or secret-store access.

Unknown secret/material/diagnostic payload fields reject. A schema cannot recognize
arbitrary secret text disguised as an allowed semantic label; authentic redacted
protected inputs remain an admission requirement outside this synthetic oracle.
Real authentication, complete freshness, Provider lifecycle composition, renewal,
live secret custody, ephemeral delivery, cleanup, durable exactly-once effects and
full Contract/Application conformance remain later work.
