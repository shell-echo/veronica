# CT35 finite atomic capacity encoding

## Authority and profile

Capacity Authority writes immutable request/admission facts, reservation lifecycle
successors and bucket watermarks. It never issues BP03 authorization, Capability
eligibility, Lease/FencingToken, Budget availability, Provider success, usage or
completion. Every public result retains all grant flags false.

`Model(config,history=())` fixes 1–8 dedicated Tenant buckets and 1–8 exact
request profiles. Each profile includes the actual CT32 dispatch config (whose
constructor validates existing lineage/actor/operation semantics), one execution/
resource identity, resource class, region/failure domain, priority/fairness class,
all bucket/policy/positive quantities, duration, a Budget non-substitution reference
and an optional exact CT34 config Digest. No field is a wildcard. A Budget reference
is a bound independent input, not proof of funds. The request fact also records
its idempotency and current predicate references.

A bucket's exact Tenant must match the request's product/Tenant lineage. Its
resource class, region/failure domain and policy must match. Every configured
bucket is referenced and validated; bucket references and request quantities have
canonical order and unique identities. Cross-Tenant execution identity reuse is
invalid. The same logical bucket or execution cannot appear under competing
revisions within this fixed profile. Same physical labels outside this profile
cannot merge owner identities.
All quantities in this profile are concurrent byte-buffer units; they are not
technical usage, transferred-byte fuel or financial amounts. Duration is a positive
policy-bounded declared duration; no real clock or automatic expiry is implemented.

The immutable `capacity-policy` payload binds one priority class and fairness
class, `fifo-per-tenant`, byte units, per-Tenant queue bound and maximum duration. It is a fixed
finite policy witness, not a production scheduler or hot-policy-upgrade contract.
Input authenticity, complete current journals, authoritative policy conditions,
BP03 decisions and Resource Lifecycle clearance remain protected premises.

## Guards and transaction

Every new command includes exact config/slot/command-bound authorization and policy
guards, each with a stable role identity and monotone immutable revision. The BP03
guard outcome is authorized/denied/unresolved; the Capacity policy input is clear/
backpressure/shed/unresolved. Revision rollback, same-reference rebinding and omitted
or misbound guards reject atomically. An accepted negative observation may update
current predicates without erasing prior facts. In particular, exact replay of a
historical successful command does not reinstall its old guards.
Reads assume the accepted guard/observation journal is complete and current.
A rejected transaction does not persist newly supplied negative inputs; an external
source must not subsequently present an older cut as current. This profile does
not prove durable currentness across rejected upstream attempts or compose all
upstream policy/authorization owners.

Requests bind action, slot, exact command head, idempotency and action data. Lifecycle
actions also bind the exact current reservation. Each command stages owner facts,
all selected bucket changes, current indexes, cached result and publication intent
as one local transaction. Before-commit failure changes nothing; response loss after
commit preserves the committed result. Same-idempotency/same-envelope retries return
historical references; changed bytes conflict. Restoration rejects duplicate journal
commands and reconstructs every typed cache/index. A coherent replacement of the
entire supposedly protected journal is outside this finite integrity premise.

Bounds are 64 commands, 16 use observations per request, 512 records and the reused
64 KiB primitive value limit. A rejected command leaves no partial guard update,
queue removal, watermark, reservation or publication. No durable backend or real
Outbox transport is used; the immutable publication record is local intent only.

## Queue and atomic admission

`submit` creates one immutable request and queue ticket per configured slot. There
is one admission per submitted request; a denied/unresolved request needs another
declared request identity in the same pool rather than rewriting its decision.
Constructing a new empty fixture model is not a production reset or migration API.

Within the fixed priority/fairness class, requests are FIFO per exact Tenant.
A later pending request cannot reserve before an earlier pending request of that
Tenant; it receives an explicit fairness denial. Other Tenants can proceed using
their own buckets. Failed admission removes only that request's ticket. No priority
or starvation override silently borrows another Tenant's units. The finite queue
bounds the number of preceding admission decisions; it does not promise service
within wall-clock time or admit work without resource availability.

`admit` derives one immutable allowed/denied/unresolved result. Unknown authorization,
policy input or unresolved post-release use is unresolved. Denied authorization,
backpressure/shedding, FIFO violation or insufficient units produces a reasoned
denial. An allowed decision increments every selected bucket atomically and creates
one reservation; negative decisions leave all bucket amounts/revisions unchanged.
The decision retains both before and after exact watermarks and the evaluated queue.
Global expected-current CAS serializes finite competing requests, so at most one
competitor can reserve the last units. No distributed concurrency is claimed.

## Reservation lifecycle and evidence

An allowed admission starts `reserved`. `attach` binds the configured exact resource
once; an already renewed but not yet attached reservation can still attach. Only one
unreleased attachment may occupy that identity. `renew` updates the bounded duration
and creates a new immutable successor without incrementing the allocation again.
Both actions require current positive authorization/policy and unblocked buckets.
`consume` requires the exact current attached/renewed reservation and live owner index;
old predecessors and historical idempotent responses are never consumption grants.

`expire` and `revoke` are explicit authorized successors. They immediately remove
consumption eligibility while retaining allocation until `release`; a clock tick or
raw use observation cannot mutate lifecycle. Cleanup and contraction actions require
current authorization for that action; backpressure cannot prevent safe release.

An unattached reservation may release without physical clearance. Once attached,
release requires a protected Resource Lifecycle clearance bound to the current
reservation, exact execution and complete current use-observation cut, with a
quiescent observation supporting the explicit owner conclusion. It does not infer
quiescence by wall time or choose the last observation automatically. Conflicting
observations require that explicit clearance over the whole cut. The clearance is
an upstream premise, not a claimed CT33 composition or physical absence proof.

`observe` retains immutable protected use evidence on an owned historical attached
reservation. Exact complete payload duplicates are one observation, even under a
new wrapper. Distinct payloads remain available, including same-source/sequence
conflicts. These are operational resource observations, never BP03R1 TechnicalUsage
recognition or accounting Entries. Release never deletes or rewrites them.

A release removes the allocation once and preserves all facts. New evidence arriving
after release invalidates that release's clear cut and blocks admission/attach/renew/
consumption on overlapping buckets. The owner must issue a new release successor
with complete current clearance; that successor does not subtract units twice or
remove a newer attachment. Such later evidence cannot retrospectively prove the
premised original cut was complete; this is a finite fail-closed consumer boundary.

`reconcile` records the exact reservation, observation cut, reason and watermarks.
It cannot edit buckets, reservation heads or attachment indexes. A mismatch report
is evidence for a later authorized owner successor, never an alternate capacity API.

## Directed CT34 and CT11 consumption

`delivery_guard(consumer,envelope,slot,reservation,revision)` checks the actual CT34
owner, exact dispatch config, resource identity and full CT34 config Digest. That
Digest also binds Artifact, recipient/destination, content and the rest of the
consumer's profile. Only the exact current attached reservation passes `consume`.
The minimum of all concurrently reserved byte-buffer quantities projects into
CT34's `available`; it is reusable buffer capacity, not a transfer-usage counter.
The adapter constructs a complete command-bound CT34 capacity guard. Caller-owned
authorization, handling, Artifact eligibility and Lease guards remain independent.

`deliver` compares the supplied capacity row byte-for-byte with the current expected
projection. For start, it invokes actual CT34 `start_delivery`, which calls actual
CT11 current delivery prerequisites; for resume, it invokes actual CT34 `apply`.
Expired/revoked/released/stale/negative/unresolved capacity cannot cross this adapter.
Consumer failure never rolls back already committed owner facts; consumer post-commit
response loss retains that commit. No hidden distributed transaction is introduced.

The narrow CT34 guard cannot encode every CT35 source reference. The directed adapter
returns the consumed reservation; standalone CT34 history is not proof of complete
CT35 provenance, and direct CT34 fixture apply does not claim CT35 composition.
Full mandatory gateway/owner composition remains independent work.

## Continuation

No physical allocation, shared cross-Tenant pool, production scheduling bound,
complete BP03/Resource Lifecycle/accounting composition or persistent concurrency
is proven. Next is F07.7 platform events and operability under member08 and
ADR-BP04-007-R1, requiring its own indexed plan. Full Contract and Application remain open.
