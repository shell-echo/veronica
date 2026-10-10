# CT33 finite resource lifecycle encoding

## Authority and protected inputs

`Model(config, history=())` owns one immutable resource/subject/scope slot. CT02
checks its exact Tenant-or-Principal scope and authenticated tenant Principal.
Resource kinds are worker, runtime, sandbox, provider-session and external-resource.
One to three canonically ordered Worker references are allowed holders. These
references identify holders; they are not credentials. Source authentication and
complete current authorization cuts are external protected-input premises.

The fixed config binds resource, subject operation, actor/scope, Capability port
and profile, Provider Binding/configuration, purpose, operation payload Digest and
resource policy. This is the exact bounded use of a positive Lease, not arbitrary
resource use or an arbitrary time-based leasing policy. It supplies no operation
authorization, Capability eligibility, Credential, capacity, Budget, BP01 recovery
or semantic completion grant. Every returned grant flag is false.

Each lifecycle command consumes a protected BP03 authorization record bound to
the complete config and exact command Digest, with a current revision that cannot
regress or be rebound. Negative authorization blocks lifecycle decisions; protected
observations may still be retained. The BP03 record is a projection, not actual
composition of all BP03 owner histories. Issuer labels alone are not authentication.

## Identity, commands and persistence profile

CT07 references bind kind/id/revision/Digest using the admitted canonical JSON
encoder. Identities are NFC, case-sensitive, non-recycled and never inferred from
aliases. All cross-boundary reference versions retain immutable Digest bindings.
The config and each envelope retain the primitive 64 KiB bound. The journal admits
32 unique committed commands, 16 observations, 256 records and one cleanup OR
destruction effect attempt. A second physical-effect cycle needs a later profile;
no automatic retry of an uncertain cleanup is modeled.

An envelope contains request, authorization and their config-bound Digest. The
request names operation, issuer, idempotency identity, exact expected head,
presented generation/token, holder, fixed policy, complete current observation
cut, optional evidence/outcome, and reason. Initial plan binds expected absence
and null generation/token. Other lifecycle actions present the current generation
and token. The authorization command Digest excludes the authorization record to
avoid a cycle. A different payload under the same request identity fails closed.

Each accepted lifecycle command stages its decision/current head, optional Lease,
effect attempt, immutable publication intent, command and idempotency result in
one in-memory owner transaction. There is no actual durable store or publication.
Pre-commit failure changes nothing; post-commit response loss preserves the
committed result. Exact live retries return historical references without grants.
Restoration requires one distinct journal event per committed command, never
silently compressing duplicate persisted events. All public reads/actions verify
typed reconstruction of the entire bounded owner state, including caches/indexes.
Corrupted state fails; it is not repaired. A coherently replaced protected journal
is outside the source-integrity premise.

## Conservative lifecycle matrix

| Action | Required current state | Result |
|---|---|---|
| plan | expected absent | planned |
| activate | planned | active |
| renew | active / renewed / recovery | renewed |
| drain | active / renewed / recovery | draining |
| revoke | planned / positive / draining | revoked |
| release | planned / positive / draining / revoked | released |
| cleanup | draining / revoked / released; no prior effect attempt | cleanup, unknown |
| destroy | draining / revoked / released; no prior effect attempt | destroyed, unknown |
| recover | positive, or successfully reconciled cleanup | recovery |
| reconcile | an unresolved or newly observed effect cut exists | cleanup or destroyed, with explicit result |

Every lifecycle successor advances generation and derives a new deterministic
opaque fencing token from the fixed owner config, generation and holder. The token
is a comparison value, not a secret or an authorization credential. Only active,
renewed and recovery decisions yield a current Lease record. Drain/revoke/release
are negative for new use. Renew may move to another declared holder with fresh
exact-command authorization, as required by the ADR's old-worker-after-renewal
fixture; the old token then fails. Generation is independent of wall time.

The single logical identity never becomes expected-absent again. A destroyed
identity cannot be activated, recovered or planned again. A successful cleanup
can support governed recovery of the existing logical resource under a new
generation, without erasing the earlier effect. This profile does not allocate a
new identity or govern a global cross-slot namespace. `reuse(proof)` reports only
the exact current cleanup/destruction success predicate, never physical absence
or an allocation permission; it rejects unresolved or newly changed effect cuts.

## Physical result and reconciliation

Cleanup/destruction records one immutable effect attempt and an unknown lifecycle
result before any possible external call. No call occurs here. A protected runtime
observation must bind that exact attempt, resource, holder, generation/token,
source identity/sequence, raw Digest and succeeded/failed/unknown result.
Observations append; they never directly mutate the lifecycle head or prove absence.
Distinct source identities remain distinct, and one source identity/sequence
cannot be rebound to changed bytes.

An explicit Resource Lifecycle reconciliation consumes a protected governance
basis from the same Resource Lifecycle Authority, current head, effect attempt,
complete ordered effect observation cut and result. A succeeded/failed result
must be present in protected effect evidence; unknown cannot be promoted by timeout
or missing evidence. Conflicting observations require this explicit owner decision,
not a last-write-wins reducer. The successor records authorization, policy, causal
cut and predecessor, and CAS excludes a competing successor. Failed and unknown
results keep reuse blocked.

Additional physical evidence after resolution makes that old resolution cut
insufficient for positive use/reuse. It does not rewrite the historical lifecycle
head. The source owner must explicitly reconcile the new cut; this can return a
recovered resource to cleanup knowledge under a new fenced successor. Time-only
observations do not dirty the physical effect cut. All evidence and earlier
results remain available, including a late conflict after successful cleanup.

## Time and process epochs

Protected time observations bind the resource config, process reference, epoch,
source sequence, wall timestamp, monotonic reading, uncertainty and event type
(tick, Heartbeat, timeout, expiry, skew, jump or suspension). Wall time may move
forward or backward. Late Heartbeat and out-of-order readings remain evidence.
Observations have no current eligibility pointer and do not advance generation.

`elapsed(start,end)` requires identical process and epoch and non-decreasing
monotonic readings. It returns an observation only. Cross-epoch/process subtraction
and negative elapsed comparisons fail. Neither elapsed values nor wall comparisons
renew, expire, revoke, release or destroy a resource. A policy-authorized lifecycle
command can cite the complete observation cut and a reason such as expiry;
renew/revoke races then compete against the same expected current head.

## Actual CT32 directed consumption

`proof()` returns the exact decision/Lease, holder, generation and token. A cached
proof does not grant use. `check_use(proof)` revalidates the entire owner state,
exact current positive decision and resolved effect cut; it does not authorize
another operation. `dispatch_guard(consumer, request, revision, proof)` additionally
checks a real pinned CT32 Model and exact operation payload/subject, scope, actor,
Capability/Profile, Provider/configuration and purpose.

The generated CT32 guard uses CT32's required identity and command Digest. The
caller supplies the projection revision, while CT32 enforces its immutability and
monotonic current revision. The guard's `[now, now+1)` interval is a command-cut
validity encoding, not a Lease lifetime or an interpretation of resource wall time.
CT32 logical request time must be below 1,000,000 to avoid overflow. Its existing
logical request order is not promoted to a global physical clock.

`dispatch(consumer,envelope,proof)` reconstructs and compares the exact Lease
guard immediately before calling the unchanged CT32 apply API. A same-number
forged token, old holder, stale source head or changed target cannot be adopted.
CT32 independently checks its other current predicates and safe retry rules. A
negative current resource guard permits CT32 late evidence/reconciliation but
blocks a new dispatch attempt. The input proof must still refer to the current
negative resource decision; it does not present an old positive Lease as current.

The resource and dispatch owners remain distinct transactions. CT33 never writes
or rolls back CT32 facts, and its failure hook does not hide a committed CT32
result. Exact command replay is historical and supplies no fresh grants; after a
resource successor an old source proof is rejected even for a cached request.
Read-only historical inspection remains available through the owning model.
CT32's journal alone does not prove the CT33 source. The source guarantee applies
to this directed adapter plus the Resource Lifecycle journal; no CT30 adapter or
general protected-write gateway is claimed.

## Remaining limits

The oracle does not allocate/clean/destroy resources, execute workflow timers,
authenticate processes, select infrastructure, prove distributed contention or
persist transactions. It does not scan other slots for reuse conflicts, implement
full recovery or issue platform maturity. F07.5 Provider observations, physical
delivery and migration, complete Contract composition and Application remain
separately planned work.
