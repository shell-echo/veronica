# Grant exact-reference and original-owner read interface (unissued)

This B03 candidate checks exact references, immutable content candidate bytes and
untrusted current-read observations. It neither issues nor authenticates a Grant and has no source service,
storage, network fetch or business consumer. The [plan](../../../../plans/CT177_PROJECTION_AUTHORIZATION_READ.md)
and [source obligations](../../../../plans/contract_foundation/SOURCE_INPUTS.md) keep
the remaining work separate. The public local functions are `encode`, `decode` and
`assess`, `content_ref`, `proposal_ref` and `authorization_content_ref` in grant_read.py. They consume bytes/dictionaries, never locator paths.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/source_inputs/capability_grant/run.py
```

The launcher explicitly selects the complete accepted r30 package and independently
pinned acceptance tuple in source_binding.json. It checks the admitted runtime/wheel
bytes and accepted input before/after related tests. Only generic bounded JSON,
RFC8785, SHA-256 and closed Schema tooling is reused from existing code. Earlier
Blueprint packages and Environment/r29 schemas are not inputs. A relocated no-Git
export uses `--tool-root` for the separately admitted original tools tree. No install,
source-service authentication, Grant transaction, physical test, Witness or Gate runs.

## Exact reference and request

`GrantRef` is a closed native reference carrier for WorkOrderCapabilityGrant or
AgentRunCapabilityGrant, fixed BP03 Authorization Authority, kind-matched version
identity and SHA-256 payload Digest. `namespace_owner` uses the BP03 logical-owner
label in this finite encoding; matching it is not registry or issuer authentication.
GrantContent candidate bytes are checked and hashed against the independent requested
Ref. This verifies candidate byte identity, not issuer authenticity, identity
non-recycling or actual issuance.

`GrantReadQuery` has one grant-domain WorkOrder key with the complete product
BusinessApplication/ClientApplication/Tenant/Principal identity lineage, one requested
target-slot/GrantRef binding, an explicit expected ancestor sequence, and independent
read context. The key domain is distinct from BP01 execution. WO reads have no
ancestors. Run reads list the same WO Grant first, then any declared Run ancestors
from root toward parent, then the requested Run. Target slots and logical Grant IDs
are unique. Before content binding this checks declared type/identity/order only.
Content binding below verifies the immutable candidate declarations; their actual
authenticity/completeness and BP01 sources remain required.

The finite profile supports a same-lineage tenant-principal reader only. Its complete
lineage, purpose, request ID, protected-source-read phase and independent consumer
request Digest are required; there is no default actor or inferred permission.
Other service/broader-scope reader profiles are unsupported here. Full canonical
query bytes determine the response request Digest. Changing any context, lineage,
key, requested Ref or known ancestor invalidates reuse of an old response.

A planned WO/Run target identity is a slot reference, not an existing execution
FactVersionRef. Reading an already issued planned-target Grant does not require
future BP01 current execution, committed creation binding or a second create OAD.
It still needs its own lawful protected read, handling and authentication. GrantContent
records immutable declaration fields, not an executable issuance/create/spawn/side-effect
command or a proof that the target exists.

## Immutable Grant content candidate

GrantContent is closed and canonical: encoding, original BP03 type/owner/version
identity, key, exact execution target, workorder/root_run/child_run relationship,
root/direct-parent and ordered ancestor bindings, same-lineage actor, purpose and
operation boundary, source roles/cuts, bounds, idempotency, derivation-request payload
Digest, first/predecessor comparison and creation-lineage declaration. It contains
no own Digest/current/authenticated/authorized/Gate fields. content_ref(raw) computes
the exact reference to these candidate bytes, never issuance or sealing. Its Digest
is separate from the externally bound derivation-request payload Digest.

The content schema requires separate commercial Grant snapshot, independent status,
BP01 proposal/source command, Port/Profile, actor, lineage, lifecycle, policy,
authorization and admission source slots. Unknown inputs use explicit gaps; empty
source sequences do not waive required knowledge. Known commercial/status/admission
roles retain their BP03 projection owner; a proposal is a BP01 request, not an
execution instance. Grant/OAD/execution facts cannot impersonate known policy,
Port/Profile, lifecycle or actor-source roles. Unselected original type/owner/read
interfaces remain candidates; a label is not their verification or reassignment.

Each capability/target/purpose/operation/source-cut/time/use bound is a source-linked
canonical JSON value candidate or explicit gap. Its own payload Digest is checked.
The source_encoding tag does not select a semantic verifier. No generic subset,
policy or contraction rule is invented from an opaque JSON value. Selected time/use
values can additionally be checked under the independent finite profile below. Opaque
value objects are not interpreted as platform identities merely for sharing field
names. Original authority, bound applicability, currentness and contraction remain unproved.

source_cuts is the canonical-ordered exact union of every directly declared source
reference, including ancestors, predecessor, creation reference and value sources.
Repeated exact refs across roles share one cut; conflicting versions/Digests, omitted,
extra, rebound or duplicate cuts reject. A null encoding/locator pair records missing
cut knowledge; nonnull labels still do not authenticate or verify an original cut.
This is declared direct closure only, not real required/transitive closure.

First issuance declares expected absence for its own logical identity/target slot
and no predecessor; it stays planned with no future creation reference. A successor
requires an exact different predecessor revision of the same logical Grant. It may
remain planned. An existing-target successor also records its same-logical creation
Grant reference or an explicit gap; neither proves the actual BP01 binding/history.
Root/child content has exact WO/root/direct-parent and ancestor relations. The source
and body formats require no future BP01 instance or self-derived OAD for first grants.
Every direct source-bearing position is checked: planned WO/root forbids its planned
WO and root execution identities, planned child forbids its own child execution identity.
Existing WO/ancestor inputs remain possible for a planned child. A first logical Grant
cannot use any revision of itself as a source. This finite profile accepts a successor's
same-logical history sources only when they equal its explicit predecessor/creation
exact Ref; arbitrary self-history requires broader evidence and is unsupported here.
This does not order opaque revision strings or impose a new global history rule.

## Independently expected time/use values

`TimeWindow` is a closed static candidate with not_before/not_after in fixed
YYYY-MM-DDTHH:MM:SSZ, valid Gregorian dates (years 0001–9999), whole UTC seconds
and strict start-before-end order. `UseLimit` contains exactly maximum_uses, an
integer from zero through 9007199254740991. Booleans and integral floats reject.
These finite representations do not select a source clock, actual endpoint
inclusion rule, use unit, consumption ledger or remaining count. Other original
representations require a separately selected profile; no fallback guesses them.

`GrantValueExpectation` is independent input: complete query Digest, exact GrantRef,
time/use dimension, original source Ref and source_encoding, explicit value_codec
and typed expected value. Supported codecs are veronica-time-window-jcs-v1 and
veronica-use-limit-jcs-v1, paired with their dimension and value shape. The caller
selects the codec from its independent expectation; the content's source_encoding
only binds the exact expected original label and never selects a verifier. No helper
derives these expectations from the content. A caller copying the content does not
supply independent evidence or authenticate it.

`assess(..., source_contents=..., value_expectations=[canonical_bytes, ...])`
checks these only after its existing read/current/gap guards and complete content
binding. At least one independently selected dimension is required to reach the
final all-matching candidate reason. No expectations yields missing-value-expectation;
an explicit gap at a selected dimension yields bound-value-gap. All supplied
expectations are checked even when another selected dimension is a gap. Wrong
query/ref/source/encoding/value, duplicate Grant/dimension or unsupported codec
rejects. Selected payloads decode as the caller's typed codec, then compare exactly
to the expected value. Unselected dimensions keep their original unproved semantics.

The set accepts at most 34 expectations (two dimensions across 17 Grant slots),
at most 256 KiB total; each message retains the shared 64 KiB parse budget. Order
is immaterial. Grant bodies reuse the already validated map, with no second parse.
Source Ref labels/digests and matching typed values remain unverified declarations.
This is selected static candidate equality, not full source-role verification,
ancestor/successor contraction, clock/expiry, quota use/admission or actual permission.
Even a zero-use/historical-time match remains unresolved with the same proof list.

## Initial WorkOrder/root proposal candidate

`ExecutionCreationProposal` is one unissued BP01 immutable request candidate with
workorder_root and spawn modes, not
an execution fact. Its logical BP01 namespace label and versioned request identity
are a finite Contract representation, not proof of registration or authentication.
The workorder_root mode carries complete lineage and tenant-principal actor,
exact planned WorkOrder and root identities, a source command and admission Ref
(or explicit gap), and the exact declared source-cut union. Each target separately
states purpose, operation_boundary, seven source-linked bounds and expected_absence.
The split target fields and exact-bound profile are this candidate's finite wire
choice, not a claim that r30 dictates this field layout or forbids narrower grants.

`proposal_ref(raw)` validates canonical request bytes and computes their exact
source reference. It does not allocate/claim identity, issue a Grant, authenticate
a request or commit creation. The proposal requires no future WorkOrder/root
execution revision, Grant reference or second create OAD. Direct sources reject
any Grant Ref, the proposal's own logical request identity at any revision, or
execution versions of its planned WorkOrder/root. This avoids known direct cycles;
it does not prove absence of unknown transitive dependencies or real source closure.
Bounds reuse the existing canonical payload/digest rules; cuts are sorted exact
references with explicit nullable encoding/locator pairs. Labels never authenticate
original sources or select source-cut verifiers. Source command remains its original
request Ref, not an execution instance or authorization result. Admission's known
kind/owner/version is checked, without interpreting its outcome/currentness.

After the existing read, full Grant content and independently selected value checks,
`assess(..., creation_proposal=canonical_bytes)` binds this content for first planned
WorkOrder/root Grants only. A WorkOrder query checks its sole WorkOrder Grant and
the two planned identities in its proposal; it cannot prove the root Grant. A root
query checks both supplied WorkOrder and root Grants against the same exact proposal
Ref, lineage/actor, planned identities, respective target purpose/operation/bounds
and source command/admission. It reuses the already bound content map. Missing bytes
yield missing-creation-proposal. Required gaps yield creation-proposal-required-input-gap;
known mismatches still reject even when another selected input is a gap. In root
reads the two Grants' known common proposal/command/admission references are
compared directly first; missing proposal bytes or a gap cannot hide their known
conflict.
A missing Grant source stays unknown and is never filled from another carrier.

Grant bounds must equal the proposed target's complete source-linked values in this
finite profile. A narrower/differently encoded value needs a separate comparison
profile and is unsupported here, not newly forbidden by r30. WO/root targets may
have different values/purposes/operation boundaries. BP03 derivation idempotency and
payload Digest remain distinct from BP01 source-command/proposal identity and Digest.
Nothing defaults or rewrites one to match another.

Planned successors and existing-target creation bindings yield explicit unresolved
reasons before parsing a proposal. Spawn is bound separately below. A matching request with a
reported current Grant never proves BP01's actual absence, identity claim, admitted
outcome/currentness, accounting, committed creation binding or actual effect ordering.
No BP01 create/spawn consumer or Application service is implemented or invoked.
Missing permissions and all original proof obligations remain open.

## Planned-child spawn proposal and independent basis

The same proposal codec uses veronica-bp01-creation-proposal-jcs-v1 for both modes;
the earlier initial-only tag is retired without an alias. Owned Draft 2020-12 schema
composition shares the header and closes each mode's properties. Spawn has exact
existing WorkOrder/root/direct-parent identities, the complete declared ancestor
Grant bindings, one planned child target with purpose/operation/seven bounds and
expected_absence, source command and expected_parent_current (exact BP01 AgentRun
version Ref or explicit gap). Its root/parent agree with the chain's first Run/last
Run; a child cannot reuse an ancestor target. Already declared ancestor GrantRefs
are allowed sources. Self versions, any nonancestor GrantRef and the planned child's
execution version are rejected. Existing WO/root/parent inputs are not generically
forbidden. This checks declarations, never actual topology, existence or currentness.

The spawn OAD reference stays outside immutable proposal bytes: an OAD may itself
need to bind the proposal, so putting it back into that proposal could create a
Digest cycle. This finite profile keeps OAD/Credential references out of the spawn
proposal's directly declared source positions. That is a profile boundary, not a
new global prohibition on other original-owner protocols. No future child Grant,
child instance or second child-scoped OAD is introduced.

`SpawnProposalBasis` is independently supplied canonical input with the complete
GrantReadQuery Digest, expected_parent_current and expected_spawn_authorization
(original BP03 OAD Ref), each known or explicit gap. It has no current/authorized
report. No helper derives it from the proposal or Grant. Parent type/owner/version
and exact target identity are checked; OAD type/owner/version are checked. These
metadata constraints do not authenticate either original source or its current head.

`assess(..., creation_proposal=..., spawn_basis=...)` processes first planned child
requests after the original read, content and independent value guards. Each supplied
carrier is validated against the Grant before missing-input results: missing basis
yields missing-spawn-basis only after the supplied proposal's known fields are checked.
An absent independent expectation is not source-read permission or a decoder selector. It binds the basis to the full query, and its known parent
and OAD refs must already be present in that child's declared lineage_inputs and
authorization_inputs. Known mismatches reject even without proposal bytes. Supplied canonical spawn
proposal bytes are independently checked, even without basis: exact proposal Ref, WO/root/parent/child,
lineage/actor, ancestor Ref sequence, source command and child's exact boundaries.
The proposal's expected parent must equal the independent expectation and be declared
in lineage_inputs. Slot-membership and exact-bounds rules are this finite profile,
not a proof of actual required closure, parent-current or upstream contraction.

A gap in any selected carrier stays unresolved; no carrier fills another. Checks of
other known fields continue after a gap. Ancestor Grants retain their own creation
proposals/commands; they are not required to share the child's proposal or command.
An initial query rejects an unused spawn basis. Unsupported successor/existing stages
remain unresolved without parsing these spawn inputs. At most 16 ancestors, 17 Grant
contents/1 MiB aggregate and the original per-message 64 KiB budgets remain in effect.
The already bound content map is reused; each proposal and basis decodes once.

Even an all-matching spawn candidate stays unverified/unresolved with the original
seven proof obligations. In particular the OAD Ref's actual parent scope, inputs,
current authorized outcome, lawful original reads, BP01 actual parent state/current,
complete real chain, child absence, committed spawn and effect-boundary ordering are
unproved. This code does not produce BP01 state or consume an OAD. Real source content/
read protocols and committed creation binding require later independent slices.

## BP01 parent current-read knowledge candidate

`ParentReadQuery` and `ParentReadCandidate` are BP01 original-owner read carriers.
Their separate execution.workorder key binds original BP01 authority, complete
product lineage and WorkOrder; the scope binds exact root/parent, requested AgentRun
version Ref, protected read context and Digests of the full GrantReadQuery, spawn
basis and proposal bytes. Each supplied carrier is checked against known inputs,
even if its partner or another spawn input is missing. Both read carriers must
agree on every scope field, and the response binds the canonical source-query Digest.
No query or missing expectation is synthesized from a response. This finite profile
reuses the outer protected-source-read context exactly; that is not read permission.

The BP01 execution-current cut has its own encoding, authority, exact key and opaque
token. BP03's Grant cut cannot replace it. The requested Ref is distinct from the
reported current head. reported_current requires the exact requested head;
reported_noncurrent names another revision of the same parent. Same-version/different
Digest forks reject. Unknown/unavailable/damaged/multiply-current carries no head
or reported phase, with no inferred winner. A readable own cut may coexist with
unknown head knowledge. Denied/unknown access carries no cut, head or phase.

reported_head_phase is one BP01 phase or null, attached only to a known reported
head, not a full immutable AgentRun payload. Known reports require a readable cut.
The source query, response and known spawn refs/lineage membership must agree before
any local negative is applied. With both source carriers, both spawn inputs and a
known independent parent selection, reported read denial/noncurrent/non-running can
block this unverified candidate; it never writes BP01 state or authoritative denial.
Unknown access/current/phase and explicit gaps remain unresolved. A negative cannot
be applied under an unrelated or incomplete spawn scope; known wrong bindings reject
rather than being hidden by missing inputs.

`assess(..., parent_read_query=canonical_bytes, parent_read=canonical_bytes)` actually
calls this check for first planned child requests. It reuses decoded proposal/basis
objects privately without caching authority or re-parsing them. Original Grant
read/content/value guards remain first. Nonapplicable stages reject extra parent
read inputs. Missing query/read remains missing, not an implicit successful reader.
All-matching parent reports without native bytes yield missing-parent-content, with the same unverified_source_candidate assurance and seven outstanding
proofs. A parent negative can block despite other unresolved source obligations when
its exact scope and selected version are known.

This read report stays distinct from the native immutable AgentRun candidate below. r30's full revision also binds owning WO, topology, lineage,
phase/outcome, predecessor/absence, causal decision, current input refs, state and
applicable ownership generations, active cuts and publication intent. This report
neither supplies nor hashes those bytes; no AgentRunRef-from-report helper exists.
Original reader/namespace authentication, current truth, lawful handling/read,
WO-open/all-ancestor eligibility, actual OAD parent scope/current authorization,
spawn CAS and cross-owner ordering remain unproved. A cut is not a Lease, admission,
physical fence, cross-owner transaction or creation receipt.

## BP01 parent native content candidate

`ParentRunContent` uses veronica-bp01-agent-run-content-jcs-v1, with original BP01
AgentRun type/authority/version identity, the complete execution key's lineage/WO,
root/direct-parent, ordered ancestors and declared existing children. Namespace
identity is retained independently; matching the BP01 authority label does not
verify a namespace registration. Children are canonical ordered and unique; self,
ancestor cycles and the proposed not-yet-created child reject. Phase/outcome uses
BP01's seven phases and a terminal outcome only for closed. `null` means a known
absence, never unknown. `unresolved` is not an execution phase.

The required comparison/predecessor, causal decision, current inputs, state and
ownership generation, source cuts, immutable completion criteria and publication
intent remain in the payload. This finite profile represents generations as nonnegative safe integers without
fixing an origin, offset or increment. A new Run is ready with no owner; successors
name an exact same-logical different predecessor revision. running/waiting
requires an assigned ownership generation; ready after resume may retain one.
Numbers are distinct dimensions, not inferred from opaque revision spelling,
transport or Lease sequence. A single candidate cannot prove increments, permitted
phase transitions or ownership history without actual predecessor inputs.

Criteria and publication intent retain source-linked canonical opaque JSON bytes
and their own payload Digest, or explicit required gaps. Their original contents
are not replaced by the child proposal. This slice does not interpret criteria,
prove creation-time immutability, required-result roles, phase-specific wait/drain/
checkpoint obligations, durable publication or routing semantics. Known causal
decisions are versioned BP01 request/decision candidates, not execution facts or
BP03 authorization substitutes. Generic input roles remain original-source candidates.

source_cuts independently declares active source cuts as a canonical ordered unique
sequence or an explicit gap. Historical predecessor, causal and criteria/publication
anchors need no active cut; a cut may itself introduce an original active source Ref
without repeating it elsewhere. All known refs, including cut-only sources, undergo
the same version/Digest conflict, kind/owner, self-history and future-source checks.
Existing execution sources need BP01/version identity. Only the explicit predecessor
may name this parent's own logical history. Half-known encoding/locator pairs reject;
null pairs and explicit gaps remain unknown. Empty or partial declarations do not
prove the actual required active-source coverage or transitive closure. That proof
remains outstanding even when all supplied native bytes and refs match.

`assess(..., parent_content=canonical_bytes)` checks and hashes these native bytes,
then compares that exact candidate Ref with every supplied independent parent
selection in the query, read, proposal, basis and child's known lineage slot.
The complete key, root, parent identity and ordered ancestor prefix must agree.
Each supplied content is checked before missing or negative parent-read results;
other missing carriers cannot hide a known contradiction. A reported head's phase
is compared only when it names these exact bytes, never when it names a different
current version. Unknown phase/current is not filled from the content. A pre-spawn
parent cannot depend on the proposed child, its first Grant, this proposal/command
or its declared spawn authorization. This finite profile refuses those downstream
sources rather than constructing a cyclic Digest fixture.

Missing bytes yield missing-parent-content; required content/source-cut gaps yield
parent-content-required-input-gap after existing read guards. Complete matching
parent content reaches its candidate frontier; assess then checks the OAD read
profile below. Missing OAD query/read remains explicit. The same unverified
assurance and seven outstanding proofs continue to apply to the parent as well. No public helper derives
an AgentRunRef from a report; no writer, identity claim, issuance, authentication or
current service is added. Parsing occurs once per native content and existing
carrier. Original Grant read/content/value guards still run first. This post-child-
Grant inspection profile never becomes BP03's pre-issuance requirement for a future
child Grant. Actual legal reads/currentness, full phase/criteria/source semantics,
WO-open/ancestor eligibility, parent-scoped OAD, child absence and spawn CAS remain open.

## Parent-scoped spawn OAD read applicability candidate

`SpawnAuthorizationReadQuery` and `SpawnAuthorizationReadCandidate` use separate
BP03 source-read encodings. They inspect one independently expected exact
OperationAuthorizationDecision Ref from the spawn basis. That Ref retains original
BP03 authority, kind-matched version identity and Digest; matching labels is not
namespace/issuer authentication. Neither carrier encodes an OAD outcome, native
payload or permission. The reported read may not produce an OAD Fact Ref.

The full scope binds operation=spawn, tenant-principal actor and complete lineage,
existing WO/root/parent, independently selected BP01 parent version, the exact
existing ancestor Grant chain, planned child identity, Digest of the complete
proposed child target (identity, purpose, operation boundary, seven source-linked
bounds and expected_absence), original proposal Ref, protected read context and
Digests of the full GrantReadQuery and independent spawn basis bytes. This finite
profile hashes the actual supplied proposal target bytes. Known dimensions and
bound gaps still follow the existing proposal comparison; a body or proposal gap
stays unresolved. With no proposal bytes, this target Digest cannot be inferred
from the Grant body; other known bindings and query/response equality still apply.
No unknown value is filled and no generic contraction rule is invented.
The reader lineage equals the operation actor lineage, without deriving permission.

Each supplied carrier is checked against all known Grant/proposal/basis fields and
source membership, even when the other carrier or another input is missing. Both
source carriers must agree on every scope field; the response additionally binds
the source query's canonical Digest. Already parsed parent selections flow only
into the existing BP01 read/native checks for equality with supplied original
parent versions. They do not fill a missing parent query, content or expectation.
This catches cross-carrier contradictions even when basis/proposal/lineage source
knowledge is missing, without decoding any carrier twice or caching authority.

The BP03 source cut has its own encoding, exact requested Ref, whole read-scope
Digest and opaque token. It has no OAD current slot, head, successor winner or
transaction key: r30 does not assign the Grant storage protocol to OADs. Grant or
BP01 cut tags cannot stand in for this profile. It reports the current applicability
of that exact immutable decision, not a new decision or an authorization result.
Known reported_current/reported_noncurrent needs an allowed read and nonnull cut.
Denied/unknown access has no cut. unknown/unavailable/damaged/conflicting carries
no invented winner, outcome or active Grant. A cut is neither a Lease, fence,
one-use admission, cross-owner transaction nor actual consumer ordering proof.

`assess(..., spawn_authorization_read_query=canonical_bytes,
spawn_authorization_read=canonical_bytes)` checks this scope before returning a
parent result, after the original Grant read/content/value guards. A known bad OAD
carrier cannot hide behind parent missing/unknown/negative knowledge. Original
parent negatives retain precedence. With both source carriers, both spawn inputs
and known independent OAD/parent choices, reported read denial or noncurrentness
can block only this unverified local candidate, including when other parent inputs
are missing. Missing independent context cannot produce a negative decision.

Earlier parent missing/unknown reasons remain explicit. At the complete parent
candidate frontier, missing source query/read yields missing-spawn-authorization-
read-query/current-read. Unknown access/currentness and source gaps stay unresolved.
All supplied reports matching reaches the read frontier. assess then checks the
native OAD profile below; missing native bytes remains explicit. The same unverified
assurance and outstanding proof obligations continue to apply. No authenticated/authorized/usable result is exposed.

These GrantQuery/basis Digests bind this post-child-Grant inspection only. They
never become the native OAD's original upstream or a BP03 issuance precondition.
The parent OAD still relies on existing parent Grants and proposed child bounds;
it needs no future child Grant, execution revision or SpawnDecision. The proposal
continues to exclude its derived OAD, avoiding a payload Digest cycle. The full
native OAD outcome/content, original actor/source/policy/Port/lifecycle/time/use/
predecessor bindings, actual required/transitive closure, lawful handling/read,
actual currentness and operation-boundary applicability remain unproved. Real
BP01 parent/WO/ancestor eligibility and spawn CAS are likewise not implemented.

## Native parent-scoped OAD content and independent expectation

`SpawnAuthorizationContent` is an unissued canonical OperationAuthorizationDecision
candidate: BP03 authority, original version identity, complete request, one of
`authorized`/`denied`/`unresolved`, reason and original source cuts. The own Fact
Digest hashes these entire native bytes; it is distinct from the original request
payload Digest, request fingerprint and read-report/cut hashes. The public
`authorization_content_ref(raw)` checks and fingerprints only native candidate
bytes. Matching that Ref is no issuance, identity claim, sealing or authentication.

`SpawnAuthorizationRequest` shares one closed schema between the content and a
standalone canonical request. It binds full lineage/actor, existing WO/root/parent,
exact parent target Ref or gap, current declared parent Grant chain, proposal Ref,
planned child target/bounds, operation=spawn, the OAD's separate purpose and operation
boundary, seven source-linked operation bounds, source command, idempotency, original
payload Digest and expected-current predecessor. OAD operation bounds are not the
child's future work bounds. Commercial/status, actor, Port/Profile, lineage,
lifecycle, policy and current authorization sources are separate required slots;
unknown required knowledge is an explicit gap, not omitted or an empty exemption.
Original opaque values retain canonical payload bytes/source/encoding/Digest;
tags do not select a verifier or establish contraction, clock validity or use.

The generic predecessor remains an exact original Ref or gap. This profile does
not invent an OAD current slot, head, transaction key, first expected-absence or
unselected inapplicability rule. Only an exact different-version explicit predecessor
can name this OAD's own logical history. Its actual role, lawful history and first
issuance semantics remain unproved. No generation is inferred from revision strings.

`SpawnAuthorizationExpectation` is independent caller input: full GrantReadQuery
Digest, selected exact OAD Ref, canonical original-request Digest and canonical
original-declared-source-set Digest. Either expected Digest can be a gap. Missing
expectation is never built from the submitted body. Fixture or callers select
these inputs before changing candidate contents; byte equality cannot self-prove
original authority. A gap in one expected dimension cannot hide a known conflict
in the other. These post-Grant query bindings are outside the native request/body.

The declared source inventory is the sorted unique union of all typed refs in the
request (including planned-child/value source refs and historical anchors) and
original cut-only sources. It is bound to the independently expected inventory
Digest. Source role/kind/known-owner checks, same-version forks, own-current or
unselected self-history, future child execution/Grant and known read/basis/codec
wrapper sources reject. Existing execution source refs retain BP01 owner/version;
Grant inputs are restricted to the existing parent chain. Source cuts independently
declare their own original encoding/locator or a gap, without requiring a current
cut for every historical Ref. Empty/partial declarations do not prove actual required
or transitive closure. A read cut cannot masquerade as an original source cut.

`assess(..., spawn_authorization_content=canonical_bytes,
spawn_authorization_expectation=canonical_bytes)` first checks caller expectation
metadata against every known independent selection. The original Grant guards and
CT169 read scope/access/currentness/gap guards stay before native parsing. With no
complete positive read candidate, even supplied malformed native bytes are not parsed;
missing/negative/unknown read reasons remain explicit. The expectation itself is
caller intent and cannot hide a known metadata conflict behind a read negative.

After that read frontier, each supplied native body is checked even if its expectation
is missing: exact native Ref against basis/read/expectation/child source membership,
full actor/lineage/topology, exact proposal and known child request dimensions.
Native child target/purpose/operation/bounds compare independently against the
Grant declaration and the original proposal, known dimension by known dimension.
A gap in one pair stays unresolved without hiding a conflict in another pair; no
carrier fills it. The Grant comparison view is never hashed as proposal bytes. Already decoded proposal,
basis and read scopes are reused, each carrier decodes once, and requests/current
knowledge/authority are not cached.

Missing content/expectation yields a named unresolved reason. Required source/value/
predecessor/cut/expected-Digest gaps or unversioned unselected source knowledge remain
unresolved. With full independent byte/scope/inventory binding and no declared gap,
a native denied outcome blocks only this unverified local candidate; native unresolved
stays unresolved. Matching authorized first requires the independent projection read profile below;
a missing first query yields missing-commercial-grant-projection-read-query. No
usable/authenticated/authorized flag exists.
Actual original-source authentication, complete source semantics/required closure,
current lawful reads/handling and effect-boundary authorization/ordering remain open.

The native body contains neither GrantQuery/basis/read Digests nor future child Grant
or execution refs. Its proposal continues to exclude the derived OAD. This preserves
the existing-parent/proposed-child acyclic order. Actual BP01 parent/WO/ancestor
eligibility, child absence, SpawnDecision and atomic spawn are not implemented;
original Environment/r29 and C2/U2/C3 overall maturity are unchanged.

## Original commercial Grant projection and declared cut candidate

`CommercialGrantContent` is a closed, unissued `ExecutionGrantSnapshot` candidate
owned by BP03 Authorization Authority in its admission role. It binds the projection
version identity, full product lineage, original BusinessApplication issuer and
exact immutable `ExecutionGrant` source identity/revision/payload Digest, observation
and verification reasons, and separate freshness/expiry/supersession/revocation
input Refs or gaps. This finite profile selects the source-payload-Digest branch;
protected integrity references and original commercial bound semantics need separate
profiles. Claimed observation/verification reasons perform no verification. The BA
remains the original fact and issuer-current owner; this projection never replaces it.

`CommercialGrantSourceCut` is an untrusted, finite encoding of an original declared
cut candidate: selected projection Ref, full lineage, original issuer-source binding
and an opaque position token. The original OAD cut entry for that exact projection
uses encoding `veronica-commercial-grant-source-cut-jcs-v1` and the canonical typed
cut candidate's SHA-256 as locator. The candidate's own position is not a Digest,
head, key, timestamp or current slot. This is a Contract representation choice,
not a BA/BP03 committed-read protocol or proof of the source's actual cut. No read cut,
Grant cut, historical reference list or transport report substitutes for this carrier.
The cut cannot provide missing original sources or establish required closure.

`CommercialGrantExpectation` is independently supplied caller intent: complete
GrantQuery Digest, selected OAD and projection Refs, full lineage, original
issuer/source/payload binding, four separate applicability expectations, and an
independent original cut candidate or gap. These post-Grant fields never become
original projection/OAD upstream. Expectations are not generated from submitted
body bytes. Independent fixtures fix them before body/cut mutations. Projection
Fact, original source payload and typed cut Digests remain separate.

`assess(..., commercial_grant_content=canonical_bytes,
commercial_grant_cut=canonical_bytes, commercial_grant_expectation=canonical_bytes)`
checks caller expectation metadata against the query and known OAD selections first.
After native OAD parsing its known original commercial selection and lineage are
also compared before reporting other native gaps. Original Grant/OAD read guards and
native scope/request/inventory expectations remain in force. Missing, negative,
unknown or gapped OAD inputs, or native denied/unresolved, do not parse new projection
or cut payloads. These supplied bytes are offline candidates: no lawful commercial
read or access grant is implied by passing the OAD read guards.

After the complete native authorized-candidate frontier and this role's independent
reported-allowed/current projection read guard below, every supplied projection/cut
checks its known bindings even if a partner is absent. Projection bytes bind the
exact original OAD source Ref/Digest; lineage, BA issuer, original source identity,
revision/payload Digest and four applicability Refs compare with the independent
expectation. Both actual and independently expected typed cuts bind the OAD original
cut entry, as well as content issuer/source/lineage when present. A missing original
entry stays a gap; a known wrong encoding/locator rejects. A gap in one pair does not
hide a known mismatch in another. No carrier fills another carrier's unknown field.

Applicability refs retain original known owners; same-version forks across projection,
expectation and OAD inventory reject. Own projection current/history dependencies,
Grant/OAD/Credential, execution and known transport wrappers are unsupported upstream
in this finite projection profile and reject. Unselected kinds remain declarations,
not authenticated authority. Unversioned applicability or any required gap remains
unresolved; the four fields do not establish actual applicability or typed policy,
clock, expiry, supersession or revocation semantics.

Missing content/cut/expectation has a named unresolved reason. All matching candidates
reach their commercial binding frontier, then require the issuer-status profile below;
without status bytes they return `missing-issuer-status-content`. They retain unchanged
`unverified_source_candidate` assurance and the original seven proof obligations.
Each supplied new carrier decodes once; no source/current/authority state is cached.
No producer, projection issuance, true BA source authentication/currentness, status,
original cut verification, lawful commercial read, required/transitive closure or
actual consumption is implemented. Parent/WO/ancestor eligibility and spawn remain
open; original Environment/r29 and C2/U2/C3/C4–C7/Application maturity are unchanged.

## Original issuer-status projection and joint commercial binding

`CommercialGrantStatusContent` is an independent, unissued BP03 admission-role
`ExecutionGrantStatusSnapshot` candidate. It retains its own projection identity and
revision, full lineage, observation/verification reasons and separate four applicable
freshness/expiry/supersession/revocation Ref-or-gap inputs. `issuer_source` binds the
same exact BA and original ExecutionGrant identity/revision/payload Digest as the
commercial projection. Separate `status_source` carries the original BA issuer,
original status identity/revision and status payload Digest, or a gap. The original
Grant payload, status payload, projection and typed cut Digests are distinct.

The original status identity retains its explicitly supplied space/namespace and
immutable revision. r30 defines no external status type, namespace encoding, state
enum, head/slot or current-read protocol here. This finite carrier registers none
and never uses the Grant kind/revision or admission/OAD outcome as a status value.
No original BA status payload is decoded or semantically evaluated by this profile.
An arbitrary original type label is not authenticated or validated as that source's
actual semantic type. Missing or unselected semantics remain required proof work.
Only the payload-Digest branch is selected, not protected-integrity alternatives.

`CommercialGrantStatusSourceCut` and `CommercialGrantStatusExpectation` preserve the
status projection's independent exact Ref, lineage, original Grant and status source
bindings. The cut has its own opaque position and fixed encoding
`veronica-commercial-grant-status-source-cut-jcs-v1`; the OAD `issuer_status` original
cut entry binds that encoding and this typed candidate's canonical Digest locator.
It is not the commercial cut or an OAD/Grant read cut. No source commit/current/read
protocol, ordering or permission follows from matching bytes. The expectation also
binds the complete outer GrantQuery Digest, selected OAD, four original applicability
expectations and independent original cut or gap. It is fixed before submitted
content changes; no body builds an expectation or selects a decoder.

`assess(..., issuer_status_content=canonical_bytes, issuer_status_cut=canonical_bytes,
issuer_status_expectation=canonical_bytes)` uses the same fixed commercial helper
for the two separate source profiles. It checks both supplied caller expectations'
query/OAD metadata, known mutual original-Grant/lineage relation and source-version
conflicts before original read guards. This compares caller intent without reading
protected candidate content. Once native OAD bytes are reachable, each expectation
also binds its own exact original source slot and lineage. Original Grant/read/native
scope/request/inventory negative, unknown and required-gap guards remain before
both projection/cut payload decoders. Supplied offline bytes do not establish lawful
commercial or status source access.

After the native OAD authorized-candidate frontier, every supplied source body/cut
with its own complete reported-allowed/current projection read guard below is checked
even when a commercial partner is missing. Caller expectations remain independently
checkable intent when protected body/cut parsing is stopped. Each source
profile independently binds exact Ref/Digest, lineage, original sources, four
applicability expectations and original cut declaration. Every known commercial/status
carrier pair also compares the shared issuer_source and lineage. Known original status
source fields compare pairwise; a gap in a different carrier cannot hide a conflict.
No carrier supplies another carrier's missing facts. Exact original BA source versions
cannot claim two payload Digests, and joint applicability Refs reject cross-profile
forks. Own projection/current/history, execution, derived Grant/OAD and known transport
upstreams remain unsupported; original known Ref owners cannot be relabelled.

Missing commercial input keeps its named reason after checking known status conflicts.
With complete commercial binding, missing status content/cut/expectation has its own
named unresolved reason. A required status source, applicability, cut or expected gap
stays unresolved. Complete dual matching returns
`issuer-status-source-authentication-currentness-unproven`, the unchanged unverified
assurance and seven proof obligations. All six source carriers decode once. No request,
source/current/authority knowledge is cached.

BA original issuer-current/status authenticity and actual status semantics, lawful
current reads, source cut/ordering services, required/transitive closure, other typed
sources, contraction/time/use and actual spawn remain unproved. Projection reasons
that claim recent or current observation cannot restore a revoked BA grant. Original
Environment/r29, parent eligibility, C2/U2/C3 overall and C4–C7/Application stay open.

## Independent protected projection-read candidates

`CommercialProjectionReadQuery` and `CommercialProjectionReadCandidate` are one
fixed two-role profile for `commercial_grant` and `issuer_status`. Each role has its
own independent request, report and opaque read-observation cut. A report is claimed
BP03 admission-role projection knowledge only. It neither reports BA issuer-current
nor implements the original source service, permission/handling verifier or a
projection head/key/slot protocol. Passing both roles is no atomic source snapshot.

The caller-supplied scope binds the complete outer GrantQuery Digest, selected OAD
Ref, the canonical CT169 OAD read-scope Digest, exact original context, independently
selected commercial/status projection Refs and original BA Grant issuer_source.
The OAD scope hash preserves its full actor/lineage, existing WO/root/parent/chain,
planned child/proposal/basis and consumer bindings by reusing the existing fixed
scope algorithm. It is not a new OAD upstream payload. `requested` equals the
selection for `role`; access additionally binds action=read, native JCS representation,
original destination and action environment. These enter the role scope, query Digest
and read cut, so a previous report cannot be reused with a changed access intent.
Context is exactly the original protected-source-read context,
and its BA lineage equals issuer_source. Known caller projection expectations bind
the same refs/lineage/original Grant. No body builds missing requests or observations.

Reports copy the exact scope, bind the full canonical role-query Digest, and state
read_access, reported projection current-applicability, explicit gaps and cut/null.
Known reported_current/noncurrent requires reported_allowed access and a cut. Denied
or unknown access has no cut. unknown/unavailable/damaged/conflicting currentness
never selects a head or a winner. Each cut binds its own role, exact requested Ref,
full projection-read-scope Digest and opaque token under encoding
`veronica-bp03-commercial-projection-read-cut-v1`. It is separate from CT171/172
original declared cut candidates, Grant current cuts and OAD read cuts. It grants
no read permission, current truth, cross-owner ordering, one-use admission or fence.

`assess(..., projection_read_queries=[canonical_bytes, ...],
projection_reads=[canonical_bytes, ...])` accepts at most two of each and 128 KiB per
collection, retaining the 64 KiB wire budget per carrier. Duplicate roles reject;
collection order cannot choose topology or current authority. Every supplied query
and report checks caller context, GrantQuery, known OAD scopes/basis and known source
expectations before returning a missing-partner reason. Same-role request/report
scope and request Digest match exactly. Cross-role source choices and original Grant
bindings also agree even when queries or payload expectations are missing. Metadata
is compared once decoded; there is no source/current/authority cache.

Original Grant and OAD read/native negative, unknown or required-gap guards remain.
Reachable native OAD contents additionally compare the two original source slots
with each supplied read scope; explicit gaps are never filled. At the complete native
authorized-candidate frontier each role separately requires its independent query and
report. Missing, unknown or gapped read knowledge stops that role's protected source
body/cut decoder. Reported denial or noncurrentness conservatively blocks only the
unverified local candidate after full independent scope binding. A report alone
cannot apply a negative without its role query.

Another role that reports allowed/current still checks its supplied source bytes
and original cuts. Its known error cannot hide behind a missing/unknown/denied role.
Caller expectations and their expected original cuts remain safe independent intent,
so the known cross-source comparisons persist even when payload parsing is stopped.
All known source carriers also match the independent read scope's original BA Grant
and lineage. Parent/OAD negatives retain precedence. Full source content binding with
both reported allowed/current observations still returns the unchanged unresolved
source-authentication/currentness frontier and original seven proof obligations.
Each of the four read carriers, two access bases and six original source carriers
decodes once. The independent access-basis preflight below is also required before
reported-allowed/current can proceed to offline source-byte consistency checks.

The new fixed reader schema is a separate owned local resource. A static offline
registry registers it and the byte-unchanged original protocol schema; primitive
Context/Ref definitions are referenced locally. No wire input selects a schema or
fetches a resource. Both schema files fit the original parser budget, so no wire
limit was enlarged to accommodate static schema growth. Generic JSON/RFC8785 and
existing scope/compare mechanisms are reused rather than copied.

Real protected reader authentication, lawful handling/read, both projection services,
BA issuer-current/status semantics, source authentication, required/transitive closure
and actual effect-boundary ordering remain unproved. A protected_source_read intent
cannot stand in for spawn consumption or restore revoked rights. New read requests
and reports are forbidden original upstream wrappers; their OAD/caller hashes never
enter original projection bodies or original cut candidates. Original Environment/r29,
parent eligibility, actual spawn and C2/U2/C3/C4–C7/Application remain open.

## Independent Handling/read-authorization access basis

`ProjectionReadAccessBasis` is independently supplied caller intent, not a Handling
or authorization decision, credential, authentication result or permission proof.
Each role has at most one basis binding its exact projection read-query Digest,
requested source Ref, reader actor/full lineage, protected_source_read phase,
action=read, purpose, full native-projection JCS representation, destination and
action environment. Destination and environment are distinct original Refs or gaps;
no generic DataScope substitutes for them and the environment is not silently an
Assessment Environment. This finite profile requests complete native candidate bytes;
metadata-only/redacted representations require their own explicit profile.

The basis separately selects a DataHandlingDecision Ref under Data Handling Authority
and a final read OperationAuthorizationDecision Ref under BP03, each exact and versioned
or an explicit gap. The read OAD must differ from the parent-spawn OAD used for inspection
context. A same-version different-Digest alias is a conflict. Different refs alone do
not prove read operation/target, Handling coverage, authenticity or currentness. The
profile imposes no unsupported uniqueness rule forbidding one exact decision from
being selected by two roles; actual coverage and use semantics remain unproved.

Four independent authentication-source roles are required: reader, handling_issuer,
authorization_issuer and source_issuer. They carry original Ref-or-gap declarations,
not authenticated booleans, login labels or a positive report substituted for proof.
Their original semantic types and actual trust validation remain unselected. Known
projection, Handling/OAD, derived Grant, future execution or transport wrappers cannot
be their own authentication upstream. Typed refs across the bases/read scopes/native
OAD inventory reject same-version forks; exact reuse of a source is not a new fact.

`assess(..., projection_read_access_bases=[canonical_bytes, ...])` shares the existing
bounded two-role parser: two carriers/128 KiB total with the unchanged 64 KiB wire
budget each, no duplicate role or winner. Already supplied bases check original caller
actor/phase/purpose and known source choices before missing read partners or original
native guards. Each role compares exact query bytes (or the report's independently
bound request Digest), source and every known access dimension; a gap in one field
cannot hide another field's known conflict. Native-reachable OAD declarations also
check the basis source even when read carriers or payload expectations are missing.

The query/report scope now includes access action/representation/destination/environment.
Basis fields compare independently; neither carrier fills the other's gap. A required
query access gap has no complete consumption scope and remains unresolved before using
a reported negative. With complete scope, reported denial/noncurrentness remains a
conservative local block. After reported allowed/current, missing basis or required
Handling/read-OAD/authentication/destination/environment knowledge stops that role's
protected source body/cut parser. Another complete role still checks its supplied bad
bytes. No actual source fetch or content release is implemented.

Complete matching bases only permit continuation of consistency checking on offline
candidate bytes already supplied by the caller. Final results retain unverified/
unresolved assurance and the original seven proof obligations. No Handling or final
read OAD content/current proof is supplied by a bare Ref, and no authentication-source
label verifies itself. This preflight must never be used to connect a real protected
source service or authorize a read. All twelve read/basis/source carriers decode once;
no basis, request, authority or current knowledge is cached.

The actual r30 chain still requires full current classification sequence/outputs and
applicable privacy/lifecycle/export/content-safety predicates, exact current allowed
DataHandlingDecision, a separate final current read OAD, and action-boundary revalidation.
Those original contents, applicability and authentication are later work. Conversation/
Memory-specific privacy or export decisions are not automatically required for every
projection read. The access basis/query hashes are post-Grant inspection scope and
never become the original Handling/OAD payload or a future child-grant authorization
upstream. Original Environment/r29, required closure, BA issuer-current, actual source
services and parent/spawn with C2/U2/C3/C4–C7/Application remain open.

## Native Handling declaration and independent expected request

`ProjectionHandlingContent` is a canonical unissued DataHandlingDecision candidate,
owned by Data Handling Authority. Its versioned identity and complete native bytes
form the exact external Ref/Digest selected in the access basis. The body does not
include that external Digest or a read-query/basis hash. It contains request, the
original allowed/denied/unresolved outcome and reason; it issues no fact.

The finite request binds original actor/full lineage, read/action/purpose, native
projection representation, destination/environment, policy, idempotency and exact
expected-current predecessor or Gap. No Handling first-issuance/absence protocol is
selected. One or two coverage entries select exact original commercial/status sources
and representation. Each carries a nonempty declared ordered classification sequence
or Gap, with exact Data Classification Authority decision Refs and bound nonempty
DataClassRef identity sequences or Gap. Duplicate sources/decisions/output identities reject.
The same exact classification decision Ref must declare the same known outputs across
coverage entries, roles, expectations and bodies; a first Gap cannot hide two other
known conflicting declarations. The original handling/classifier policies determine
order; no JSON sorting or class label infers it. DataClassRef is an identity tuple (space/namespace_owner/local_identity,
plus revision only when versioned), independent of SourceRefCandidate. It has no class
payload Digest or source authority, and does not imply an immutable class source fact.
The original space/namespace is preserved without being declared registered. Accepted
registry resolution and its evidence remain unselected/unproved; an unknown identity
cannot supply a real allowed classification or read.
Actual registry applicability, classification content and sequence completeness are
not established by this declaration.

Privacy, lifecycle, export and content_safety each carry a Gap or an explicit
applicability declaration with original rule Ref and predicate source sequence.
Required sources cannot be empty. An inapplicable declaration uses empty sources and
an explicit original rule; a missing rule remains unresolved. No caller declaration
proves its rule or exempts a real predicate. Conversation/Memory-specific facts are
not imposed on every read. Without original predicate content/currentness, this
candidate cannot prove its classification-dependent coverage matches the complete
current classification sequence. Downstream OADs, Grants and transport wrappers
cannot supply Handling policy or predicate authority.

`ProjectionHandlingExpectation` separately fixes role, exact read-query Digest,
Handling Ref and full expected request. Production never constructs it from the body.
Known actor/purpose/access/source/query/Handling bindings are compared before missing
read/native partners. Native-reachable parent OAD selections also bind each expected
role source when read/basis carriers are absent. Its known source inventory rejects
forks before an unrelated native Gap can return. Two expectations selecting the same
exact Handling Ref cannot declare conflicting known requests even without its body.
Recursive request comparison visits
every known field; one nested Gap cannot hide a different known conflict. It preserves
source, classification and output order as independently supplied, without pretending
to execute or authenticate the ordering policy.

`assess(..., projection_handling_contents={role: canonical_bytes, ...},
projection_handling_expectations=[canonical_bytes, ...])` accepts only the two known
role keys, at most 64 KiB per body and 128 KiB total. None/empty map means absent.
Expectation collections retain the existing two-role byte parser and budgets. The
original Grant/parent OAD/native/source-read/access-basis guards run before Handling
body decoding. Missing Handling content/expectation or any required request knowledge
stops that role's projection body/cut parser; another complete role still validates
supplied bad content. A declared denial conservatively blocks only the local candidate;
a declared unresolved outcome cannot proceed. Complete matching declared allowed
content only continues checking already supplied offline projection bytes.

One exact Handling can cover both roles when all access dimensions and both sources
match. It remains one fact, with one exact byte value; a per-call exact-bytes cache
decodes that shared content once. Separate decisions decode once each. No current
knowledge, request or authority cache survives a call. Across known bodies,
expectations, bases and parent native source inventory, same-version forks reject.

All results retain unverified/unresolved assurance and the original seven proof
obligations. Matching bodies do not prove lawful Handling access, authentic issuance,
current policy/classification/predicates, complete source closure, or actual allowed
Handling. The final read OAD declaration below additionally binds operation/target/Handling;
its independently lawful current read remains unproved. This offline preflight must not fetch or release
real protected content. Original schema/wire budget, Environment/r29 and the open
C2/U2/C3 and Application maturity boundaries remain unchanged.

## Single-target final read authorization declaration

`ProjectionReadAuthorizationContent` carries canonical unissued BP03
OperationAuthorizationDecision content with exact versioned identity, native request,
authorized/denied/unresolved and reason. Its external Ref/Digest hashes the complete
content bytes; there is no self Digest or inspection query/basis hash in the body.
`payload_digest` is the separately declared original operation-request payload Digest,
not the decision's content Digest and not a hash synthesized from the later inspector.
Its original bytes and provenance are not proved by this candidate.

The finite request selects read operation, one exact original projection target,
actor/full lineage, purpose, representation, destination/environment, exact Handling,
and operation boundary. This profile explicitly binds the existing WorkOrder/parent
Run and its parent Grant chain, never the future child Grant. Those identities and
refs are consistency inputs; their currentness, applicability and reduction semantics
remain unproved. An existing parent chain, creation proposal or parent-spawn OAD does
not supply protected-read permission. The final read OAD must be distinct from the
parent-spawn OAD; same-version forks also reject.

Actor source, capability Port/Profile, lifecycle/policy/authorization sources, original
source cut, time/use, idempotency and expected-current predecessor are mandatory known
declarations or explicit gaps. There is no OAD first-issuance/absence or key/head protocol.
Time and use reuse the fixed TimeWindow/UseLimit codecs and independent ValueCandidate
source declarations; a source_encoding tag cannot select a parser. Canonical payload
Digests, calendar ordering and integer limits are checked; clock/use counters and
contraction against actual current upstream bounds are not. Original source-cut codec
and locator bind the parent native declaration when known. Unknown/null cut knowledge
stays unknown; projection observation cuts cannot become original operation-source cuts.

`ProjectionReadAuthorizationExpectation` independently fixes role, exact projection
read-query Digest, final OAD Ref and complete expected native request. Known caller/
actor/lineage/parent/Grant/target/Handling/access bindings are checked even when read or
native partners are absent. Native-reachable selections/cuts and original source
inventory also check known conflicts before an unrelated native gap can return.
Request comparison visits every known dimension, and neither an expectation gap nor
an unselected cut field is filled by the body's knowledge. Two single-target
expectations selecting the same exact OAD Ref cannot make conflicting known requests.

`assess(..., projection_read_authorization_contents={role: canonical_bytes, ...},
projection_read_authorization_expectations=[canonical_bytes, ...])` accepts only the
two known role keys, 64 KiB per body and 128 KiB per collection. None/empty body map is
absence. The existing two-role expectation parser enforces bytes, limits and duplicate
role rejection. Original Grant/parent OAD/read/basis and Handling guards precede each
role's new native body parser. Missing content/expectation/required knowledge and
declared unresolved stop that role's projection body/cut; another complete role still
checks its bad bytes. Declared denial only conservatively blocks the local candidate.
Complete matching declared authorized content continues offline byte consistency only.

Sharing a read OAD Ref in bare caller bases is not globally illegal and remains
unresolved without supporting content. This profile does not invent a batch operation
or composite target: supplied single-target content that points at one projection
cannot cover the other projection. One Handling may still cover both targets with
two matching single-target decisions. Exact native bytes decode once per call, with
transient reuse only; no request, authority or current knowledge survives a call.

All complete matches retain unverified/unresolved assurance and the original seven
proof obligations. Projection reported current/read permission is not an observation
of the final OAD's own current source. OAD head/key/own cut/reader trust/source-service
protocol remains unselected; capability-Grant keys/ancestor heads cannot be borrowed.
Real Handling and OAD issuance/authentication/currentness, independent lawful source
reads and action-boundary ordering remain required. No fetch or content release is
implemented. Original Environment/r29 and the open C2/U2/C3 and Application boundaries
are unchanged.

## Own-cut and current knowledge candidate

`GrantReadCandidate` binds the independent query Digest, original BP03 issuer, exact
key and all declared observations in that query's order. It cannot silently remove,
add, duplicate or reorder requested/ancestor bindings. Each observation separates its
requested immutable Ref from its reported current head:

| Status | Carrier constraint |
|---|---|
| reported_current | head equals the complete requested Ref |
| reported_noncurrent | head is another revision of the same logical Grant; it cannot switch sibling/identity |
| unknown / unavailable / damaged / multiply_current | head is null; no implicit winner |

One immutable version cannot carry two Digests. A nonnull head requires a typed BP03
own committed-cut candidate under the exact same key and reported-allowed read access.
Read access denied/unknown carries no cut, head or known restriction. Unknown head
knowledge may also retain a known own cut. No encoding invents a missing current head.
The cut token is independent of an immutable content Digest; it is unverified own
knowledge, not a clock, cross-owner snapshot, one-use admission, Lease or physical fence.

Known restrictions reference only an exact requested/head Ref in this observation;
their detail remains original-owner report text. Extra unresolved gaps are explicit.
Restriction and gap sequences are canonical-byte sorted/unique by this encoding;
inputs are rejected rather than normalized, sorted or deduplicated. This does not
define a universal policy/bound comparison, reason set or Grant state machine.

Shapes are closed, bounded and NFC/canonical JSON only: 64 KiB shared per-message payload budget,
16 declared ancestors, 17 observations, 16 restrictions/gaps, bounded text and explicit
nulls. Content values are at most 4096 characters; a read accepts at most 17 content
byte inputs with a 1 MiB aggregate budget. Identities cannot use wildcard/latest/current aliases or edge whitespace.
Schema resolution is local and owned; wire data cannot select a verifier or fetch a
Schema. Cached validators contain owned schema definitions only; every read is
revalidated. There is no current-result, source or permission cache.

## Result boundary and remaining work

`assess(query_bytes, candidate_bytes)` first checks the complete request/key/observation
binding. An unrelated negative response cannot be applied to another query. A missing
response or unknown read permission/current knowledge remains unresolved. A reported denied
source read or noncurrent requested Grant blocks this local candidate match; this
is not an authoritative revocation or execution-state write. Restrictions/gaps remain
unresolved. Otherwise assess requires source_contents for every requested/ancestor
Grant: missing bytes remain missing-grant-content; duplicate/extra/unbound bytes reject.
Each exact content Ref/key/target is compared with the independent query; each child
content's ancestors must equal that query prefix, all bodies agree on the root. Body
transport order has no topology meaning. Joint omission of a parent from Query and
Read is detected when its pinned content declares that parent. Even complete matching
reported-allowed/current observations, content, selected value expectations and applicable
initial/spawn bindings remain unresolved. Initial matches use grant-source-authentication-
currentness-unproven; fully matched parent reports use parent-native-content-authentication-
currentness-unproven. Both retain fixed explicit
remaining proof obligations and `unverified_source_candidate` assurance. There is no
authorized/authenticated/usable/Gate flag or positive permission result.

The protocol binds only supplied candidate declarations. It cannot detect an actual
parent jointly omitted from unauthenticated/reinvented content and both metadata
carriers. Native field encoding and declared-prefix closure do not prove real contents,
creation-lineage history or contraction, actual ancestor/source closure, commercial
issuer-current/actor/lineage/BP01 creation/BP02 lifecycle/policy, protected reader
authentication, other semantic source/value codecs or current ordering. These remain open.
Real readers and physical effects belong to later Application work after their complete
Contract relationships exist. No owner may be inferred from a Digest or a matching label.

The original r29 Environment and its Grant/OAD/Handling models are unchanged. This
new standalone source interface is not wired into that old consumer and does not
upgrade its results. Later r30 semantic source/content and consumer integration requires a separate
scope/dependency audit. Approval-use/Credential/Memory/Provider, C2/U2/C3 overall and
C4–C7 remain open. The offline tests cover this finite codec/binding/unknown boundary;
they do not execute CT161's 320 Grant acceptance requirements or prove real issuance,
revocation/creation races, Conformance, platform integration or production maturity.

## Independent final read OAD source-read knowledge

`ProjectionReadAuthorizationReadQuery` independently selects the exact versioned BP03
read OAD Ref, projection role/source, the Handling bound by that operation, the
canonical original operation request Digest, original projection query Digest,
outer Grant query Digest, full protected reader context and declared existing
WorkOrder/parent Run/Grant chain. The operation request Digest is inspection
metadata; it does not populate the native request or replace its original payload
Digest. `assess` takes at most two canonical byte carriers each through
`projection_authorization_read_queries` and `projection_authorization_reads`.

`ProjectionReadAuthorizationReadCandidate` repeats that scope and binds exact query
bytes. Access and currentness are separate reported knowledge. Its opaque own cut
binds BP03/requested/role/scope Digest/token; it has no key/head, ancestor winners,
original projection source cut or native outcome. Known current/noncurrent needs
readable cut, access denied/unknown has no cut, gaps are bounded/unique/ordered.
Known references, context, parent chain, independent expectations and available
native selections are compared even when another carrier is absent. A partial
native expectation is compared by its known fields; its Gap-bearing serialization
is not a complete original request Digest. Supplied contradictions are rejected.

After the existing read/basis/Handling guards, missing query/report, negative or
unknown knowledge stops that role's OAD and projection payload parsers. Another
complete role's supplied bad content is still rejected. Complete reported positive
knowledge permits only further offline byte consistency; native request bytes must
match the independently selected request Digest. No query, expectation or Ref is
made from a report; current results are not cached. Same-ref declarations without
native content remain unresolved, while a supplied single-target body cannot cover
a different target. Shared scope fields do not imply batch read permission.

These are unissued candidate encodings, not an accepted protected OAD source
protocol. The bound Handling applies to the projection operation, not automatically
to reading the OAD itself. The legal read/bootstrap trust root, possible recursive
Handling/authorization, issuer/reader authentication, actual OAD/Handling current
service and action-boundary ordering remain undefined/unproven. Grant key/head and
first-issuance rules are not transplanted. Even full matches remain
`unverified_source_candidate` / `unresolved` with all seven original proof obligations;
there is no real read, content release, positive permission or maturity promotion.
