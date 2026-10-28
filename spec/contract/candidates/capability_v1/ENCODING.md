# CT09 identity and checkpoint fixture encoding

## Authority and immutable inputs

The sole architecture is accepted r27 with the external acceptance tuple recorded
in the plan and verified in full at startup. The catalog contains exact selected
member00/member03/member09 excerpts. ADR-BP02-001/002/003-R1 and BP03/BP04 ownership
remain unchanged. The explicit initial public-target set remains empty; every
capability below is a synthetic example, not a new registration or public promise.

Strict JSON, JCS, offline closed JSON Schema and record primitives reuse pinned
CT01/CT02/CT07 code. CT02's four scope alternatives and its actual lineage Snapshot
checker are used without modification. The whole lineage snapshot is Digest-bound
by each scope and request; a new snapshot needs explicit revalidation. CT02's older
source catalog supplies no architecture here; only its matching encoding/checker
mechanics are reused against r27's unchanged scope rules.

All native records hash kind/id/revision/payload. References resolve exact typed
bytes, including nested references. Duplicate identity/revision, conflicting Digest,
missing native source or reference cycles fail. Counters are canonical bounded
decimal strings. Labels preserve NFC, case and whitespace without trimming; ordinary
text is not normalized. The admitted 64 KiB primitive budget remains per record,
request, current cut, proof-reference list and lineage snapshot. A domain envelope
contains at most 128 records and a 512 KiB sum of canonical segment bytes; it is
validated in bounded segments so a real multi-stage proof history fits without
weakening individual parser limits. JSON arrays retain order. Native record and request shapes
are closed and stage-specific; no format resolver or network fetch is permitted.

## Namespace, Port/Profile and sets

Namespace records are finite BP02 allocation assertions, not registry storage or an
issuance API. Their owner, allocation scope, reserved prefixes and allocated local
names/PortIds are explicit. Active namespace names and allocations cannot collide.
A PortId is the JCS string of `[ct09.port, namespace-record-id, local-name]`; its
reference revision is fixed to 1. The governed namespace reference maps that owner
key to the exact allocator. An immutable PortRevision has the JCS identity
`[ct09.port-revision, PortId, semantic-revision]`, a fixed record revision of 1,
and an exact semantic source reference. Supported semantic revisions may coexist
in the current cut; removing one invalidates its use independently. A Profile
identity is the JCS string of `[ct09.profile, PortRevisionId, local-name]` and
binds exactly one exact PortRevision. Its record revision is also fixed to 1;
changed Profile semantics require a distinct local identity (or PortRevision),
with a separately declared compatibility relation where applicable.
These synthetic spaces are not platform registrations. Canonical structure, exact
allocation and BP02 identity predicates are all required; arbitrary names/bytes,
Provider labels, modalities, aliases, wildcard/latest/current selectors grant nothing.

Historical namespace allocation is preserved on Port creation. Every allocation
in both the exact creation namespace and current namespace is checked for canonical
identity, uniqueness and reserved prefixes; each scope must validate. Current use
also checks the unchanged owner/name and retained allocation. A later namespace
cannot repair a Port that was invalid at creation. Port identity is not rewritten on registry changes.
Current Port/Profile references are required for use; an explicit compatibility
predecessor may be historical, without renewing its unrelated eligibility. Actual
resolution still needs both supported exact surfaces current; creating a new
semantic revision does not automatically revoke another.

A compound surface is exactly PortId + PortRevision + Profile references, checked
for their exact binding. ProfileSet stores explicit compounds sorted by JCS bytes;
duplicate members or other order reject. It has no implicit membership or discovery
meaning. Compatibility consumes one current BP02 record with exact directional
predecessor/successor compounds, same PortId, explicit architecture Decision Revision,
policy and conditions. Similar names, higher revision, changed Provider, equal bytes,
reverse direction or a transitive path cannot synthesize this relation. Multiple
current records for the same exact predecessor/successor/Decision/policy/conditions
key reject; separately scoped policy relations may coexist. Different
capability semantics need their own PortId and owning architecture decision.

Classification binds one exact surface and records the five accepted classes,
reason, consumers, risk and review trigger. Exactly one current classification must
match the selected surface; selecting one of several conflicting records rejects.
It grants nothing. The checker does not
invent a policy table mapping classes to eligibility; independent current checkpoint
inputs are still mandatory. Scope bindings retain exact surface and exact native
scope references. Namespace scope may constrain a binding, and a checkpoint consumer
must lie within its bound lineage. Such contraction supplies no child-scope binding,
sharing permission, visibility or operation grant. Visibility/activation target and
scope ownership remain separate references.

## Owner predicates and current cuts

A supplied database is a finite fixture assertion, not an authenticated issuer.
Opaque semantic, policy, actor, Provider, authorization, budget, resource and other
owner references require authentic payload/currentness validation in later owner
slices. Here fixed owner predicates bind the complete request Digest, deterministic
transitive reference closure and exact preceding predicate sequence. Both issuer and
current predicate reference must match. A wrong owner, missing/duplicate predicate,
stale reference, modified request/closure or unresolved native reference rejects.

Each request binds `current_cut`, the complete supplied current native reference
sequence, sorted by JCS kind/id/revision tuple bytes, excluding predicate records.
Thus even the current namespace selected indirectly is part of the owner assertion.
Changing any current row requires a new request/proof. Issuance also binds the exact
inventory of supplied checkpoint history references, including noncurrent records.
A row appended after proof issuance cannot create a persistent identity veto.
This finite oracle attests completeness; enumeration cannot prove real-world absence.

The stage checks conservatively require BP03 security/data/isolation/Credential and
authorization fixture predicates. Their meanings apply to the exact requested check;
they are not newly issued domain decisions. Additional stage-specific roles preserve
member00's minimum inputs. Applicability is an explicit BP02 assertion over the exact
request, never an implementation or Provider opt-out. All current permits evaluate
locally to allowed; any unknown gives unresolved; otherwise any refusal gives denied.
These are a conservative test-profile reducer and local encoding, not a new universal
policy graph or replacement for owning-domain closed outcome vocabularies. Missing
or malformed proof is rejected rather than defaulted to one of these outcomes.

## Independent checkpoint contexts

Discoverability binds one exact consumer and the scope's visibility policy. It has
no Provider or operation fields. Resolution binds a separately governed Provider,
lifecycle input, selected target Profile and explicit compatibility if the target
changes. Resolution and dispatch both bind the target's own exact current
classification and explicit target-to-scope binding; compatibility cannot supply
these facts. For an unchanged target these references equal the source references;
otherwise they are independently validated. Dispatch inherits the same exact target
facts selected by resolution. UI resolution consumes a distinct current positive discovery result;
direct/headless/cached/internal resolution has no UI prerequisite but undergoes the
same complete namespace/lifecycle/compatibility/security checks. There is no implicit
linear status ladder and no channel-based waiver.

Dispatchability consumes a distinct current allowed resolution with the same
surface, scope, consumer, Provider and target. It also binds an exact operation,
separate BP03 authorization reference, budget/capacity, lease/fencing and side-effect
policy. The corresponding BP02/BP03/BP04 predicates are separately required. A
positive resolution alone creates no dispatch checkpoint or attempt; a positive
dispatch checkpoint creates no operation grant, Credential, attempt, retry safety,
completion or maturity. Any new consumer, source, policy or mode needs new decisions.

Each checkpoint retains its complete original issuance request and proof closure,
reason, expected predecessor and reduced outcome. Imported records reconstruct the
original owner-bound current cut and validate its namespace, lineage, history,
expected boundary, proofs and full context. Historical validation never substitutes
today's current heads for the original cut. Each supplied checkpoint history is a
complete linear chain from revision 1, and any current pointer must select its tip;
missing predecessors, forks and pointer rollback reject. Its logical authority key is
stage + logical Port/Profile + scope + consumer/consumer-scope + operation identity
for dispatch. Policy, revision, outcome and request identity are excluded from the
key, so a changed policy cannot bypass one-head comparison. The checkpoint id is a
Digest encoding of that key; this is a finite Contract representation, not a new
platform namespace protocol. Different operations remain distinct dispatch subjects.

A detached model owns current checkpoint heads and immutable claims. Issuance uses
expected-current/absence, generates one incremented successor only after all checks,
and retains owner-bound observations. Competing or reused absence returns conflict
without a successor. Old requests replay the old result; changed payload under an
idempotency identity rejects. This is in-memory atomic construction, not durable CAS.
Only seed checkpoint closure, verified request/proof closure and generated records
enter persistent bindings; unsigned unused rows cannot poison future references.

Consumption always rechecks fresh predicates/current native inputs and the model's
current head; it does not use issuance replay as permission. It verifies the exact
context and historical issuance proof/outcome as well. Denied/unresolved or superseded
results cannot be consumed. Discovery/resolution predecessors remain explicit,
independently checked sources. All returned data is detached and all outputs retain
`operation_authorized=false`, `dispatch_created=false`, `platform_gate=false`.

## Remaining scope

No real namespace issuance, Provider payload/lifecycle, policy service, physical
dispatch, persistence, authentic currentness, complete owner composition or Contract
acceptance is supplied. F02.3-F02.6 and the other owner domains remain future slices;
they must replace opaque fixture assertions with their exact validated facts.
