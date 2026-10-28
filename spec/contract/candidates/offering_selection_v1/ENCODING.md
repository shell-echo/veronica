# CT42 finite Offering/Selection encoding

## Authority, inputs and owners

The accepted r27 tuple and byte-checked normative excerpts bind this finite candidate.
Immutable config binds authenticated CT02 Principal scope/actor, actual CT09 capability
identity database, clock/epoch, environment/purpose, control policy, test fixture/limits/
cleanup owners, and exact local launcher/oracle/schema/catalog bytes. Offering and
Selection use separate `domain` configurations and authority issuers. No owner writes
Provider activation, BP01 Context, BP03 permissions or BP04 effects. Only scope-exact
Principal fixtures are supported; inherited namespace scope must permit that Principal.

`offering-selection-input` records are protected synthetic bridge inputs, not a public
JSON authentication protocol. Roles have fixed issuers. Each source binds its complete
command subject, proof cut, purpose and test boundary, and the request binds the sorted
exact role/source set. The authorization source additionally binds the command Digest.
Per-role current heads, monotone source revision watermarks, immutable source subject/
outcome, validity interval and full reference Digests prevent replaying old authority.
Missing/expired/unknown sources produce unresolved; malformed, conflicting, re-bound or
cross-scope facts reject atomically. A rejection cannot persist newly supplied knowledge;
a real bridge must always reacquire complete current owner facts rather than recycle a
failed request's earlier positive view. No such live acquisition or enforcement is built.

## Offering revisions

An `offer` request binds expected prior definition, one immutable `capability-offering`
or `model-offering`, its exact CT10 binding and CT40 configuration, one CT09 compound
Port/Profile, scope, supported input/output representation sets and completion semantics.
The actual CT40 history is replayed, its latest receipt and current configuration are
checked, and that configuration's binding/profile set must contain the exact offering.
An active configuration suffices to describe an offering; it is not Provider activation.
A fresh complete lifecycle input is still required. An omitted Provider proof is unresolved.

Model fields add exact model-role compatibility, capacity unit/maximum, usage dimension
set and a protected model-revision observation. These are provider-neutral references,
not a model name, endpoint or universal modality enumeration. The observation cannot be
rebound to changed model/configuration content. Tool fields separately bind exact operation
semantics, possible-effect classification and reconciliation capability. Generic capability
records carry neither model nor tool fields. Revision issuance never creates authorization.

Definition revisions are immutable, including an unsuccessful proposal. Their revision
predecessor advances separately from successful current offering heads. Only registered
revisions become candidates; rejected proposals cannot impersonate a positive transition.
`revoke` requires the exact successful head and independent authorization; it disables
new eligibility without erasing old decisions. A new explicit offering revision requires
new current inputs and cannot restore upstream revoked authority by copying bytes.

## Policy and candidate closure

Selection owns immutable `selection-policy` definitions, likewise separating the last
recorded definition from its last successfully recorded policy. Every policy explicitly
includes profile, scope, role, representation, semantics, capacity and constraint filters.
The order is a nonempty sequence of distinct cost/latency/preference fields with explicit
ascending/descending direction. The final tie-break is canonical offering-ref ascending.
Cost and latency are bounded integer observations with explicit exact units and policy
ceilings, not floating estimates or performance guarantees. Preference is an explicit
per-candidate integer input authenticated by the current constraints bridge.

The Offering owner proof contains its full bounded config/history. Selection replays that
owner once into an unexposed read-only model. Config identity and known history prefix
cannot be replaced, shortened or rewritten. The submitted candidate universe must exactly
match the canonical ordered set of that owner's current successful offering references,
including disabled ones so revocation is explicit. The inventory bridge attests that this
is the complete current universe for the selection key; it cannot be inferred from absence
of a proof. An intentionally empty complete owner catalog can therefore yield no-match.

Each candidate carries a current cost/latency observation; its complete immutable body is
bound to its observation ref and exact offering. Missing values or expired observations
are unresolved, not zero, infinity or a reason to silently drop a candidate. Required
units must match policy. Revoked offerings or conclusively ineligible lifecycle inputs are
excluded; incomplete active-candidate lifecycle proof leaves the whole selection unresolved.
No undeclared extra Provider proof or candidate becomes a hidden fallback target.

## Actual Provider current consumption

For selection, each supplied CT40 proof must finish with actual `consume` for the exact
semantic operation/payload and current time. The last receipt/current head is reconstructed
rather than trusted. CT40 checks current configuration/activation, Dispatchability,
independent final authorization, admission and capacity/Lease/fencing, including its own
actual CT39 consumption for package deployments. The configuration must match the offered
binding/profile. Known Provider config identity and history prefixes cannot roll back.
The external lifecycle bridge remains required: an old valid transcript cannot prove
present-day status. A finite eligible receipt executes no Provider and issues no grant.

Proof Digests compose bounded config/event/receipt Digests; inherited per-value JCS limits
remain unchanged. Module proof events are handled as their separately bounded containers.
This is a read-only adapter over exact pinned internals, not a public compatibility API.

## Deterministic decisions and reselection

Requirements bind one exact semantic operation and payload, Profile/scope, role, selected
representations, immutable source cut, completion and role-specific constraints. Model
capacity is compared in its exact unit; supported usage dimensions must cover the requested
set. Tool operation/effect/reconciliation semantics must match exactly. Selection does not
truncate content, infer a compatible Profile or reinterpret an incompatible representation.

The owner computes and records the ordered eligible sequence and per-candidate current
lifecycle revisions. The first sorted eligible candidate wins only when every required
input is current and allowed. Complete input with an empty eligible sequence is `no-match`;
missing/stale/unknown/conflicting governance is `unresolved`. A conclusive current global
refusal excludes all candidates for this action and yields `no-match` with an explicit
current-input-refusal reason. This never asserts that the declared candidate universe
itself was empty. Candidate-local filters and overall governance are recorded separately.

Every later selection compares the last selected decision, including after intervening
no-match/unresolved decisions. Those observations do not erase a possibly executed effect.
The semantic operation identity/payload remains fixed for the selection stream; changed
representation, capacity, source cut or target is a new decision with fresh authorization
and BP01 Context input. A protected BP04 observation binds the prior selection, exact
operation/payload and current validity. `possibly-dispatched` remains unresolved. Only
known-not-dispatched or an explicit reconciled-no-effect/reconciled-safe-repeat condition
listed by the current policy can proceed; the reconciliation issuer asserts the full safe
next-action obligation, not a callback or timeout. Unknown effects block even when another
candidate looks cheaper. The compact states encode proof of an owner-issued safe action,
not new BP04 dispatch disposition enums or a real reconciliation implementation.

Each prior selected decision has a current BP04 observation head. A new observation binds
that exact `previous` head; replay of the latest immutable observation is allowed, while
an older observation cannot replace it. Once possible dispatch has been observed, pending
effect knowledge survives all negative selection decisions and later known-not-dispatched
claims. Clearing it requires a current explicit reconciled observation, a separately bound
`dispatch-reconciliation-record`, and a fresh positive reconciliation-owner input. Missing,
expired or refused BP04 authority cannot clear pending knowledge. Reusing a reconciliation
reference for another operation, selection, state or previous observation is rejected.

There is no API to turn an old selection receipt into execution. Every new selection
requires a new complete cut. All returned reference/state views are historical snapshots;
NO_GRANTS remains false for work, Context construction/truncation, usage and credentials.

## Atomicity, bounds and maturity

A staged local transaction commits immutable decision, local successor, idempotency claim
and untransported publication intent together. Expected-current comparison serializes one
command head. Same exact envelope replay returns the same result; changed idempotent
payload is rejected. Fault hooks cover pre-commit failure and lost response after commit.
Each public operation reconstructs owned state from full history and uses typed comparison;
returned values are detached copies. This is an in-memory serial oracle, not durable CAS.

Closed JSON Schema rejects unknown fields. References use exact lexical ends; floats are
forbidden, booleans cannot satisfy integer fields, and canonical JSON remains bounded.
At most 8 offerings/Provider proofs, 32 commands per owner/proof, 1024 owned records,
8 MiB per Provider proof, 16 MiB per envelope and 32 MiB charged history are allowed.
Nested Offering proofs are forbidden. Oversize or malformed input fails closed.

Formal positive eligibility stays unresolved until the required upstream formal Gate and
admission semantics are available. Full BP01/BP03/BP04 integration, source authentication,
physical execution, persistent publication, cross-instance uniqueness, qualification,
complete Contract and Application remain outside this finite candidate.
