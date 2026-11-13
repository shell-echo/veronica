# Authorization Control and Credential Boundary

## Scope and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0036`. It defines only the first BP03
security-governance slice: verified commercial projections, WorkOrder admission,
operation authorization contraction, finite-use approval and reduction-only
control, and Credential identity/reference/grant separation.

BP03 is the sole semantic authority for the decisions introduced here. A
BusinessApplication remains the authority for its original commercial facts.
BP01 remains the authority for WorkOrder and AgentRun execution transitions,
Context and Conversation execution semantics, and control-command application.
BP02 remains the authority for capability, Provider binding, Artifact,
transformation, and Skill content lifecycles. BP04 owns dispatch, capacity,
cross-context application reliability, fencing, retry, and reconciliation. This
document supplies directed authorization inputs to those owners and acquires none
of their facts.

Technical usage and settlement, data/Conversation/Memory/deletion governance,
and untrusted-content/Skill/Artifact security predicates are deferred to the
separately indexed BP03R1, BP03R2, and BP03R3 slices. No term in this document is
a Contract schema, implementation role, Gate result, security certification, or
maturity claim.

## Commercial source facts and verified projections

`ExecutionIntent` and `ExecutionGrant` are immutable source facts issued by
exactly one BusinessApplication. Their issuer-current status, including
revocation or supersession, remains a BusinessApplication fact. Veronica never
extends, restores, widens, or substitutes for that authority.

An `ExecutionIntentSnapshot`, `ExecutionGrantSnapshot`, or
`ExecutionGrantStatusSnapshot` is a Veronica-owned immutable verified projection
of one exact issuer fact or status revision. A projection binds:

- the exact BusinessApplication and ClientApplication projection;
- the exact source identity and immutable source revision;
- the verified product-scoped ClientApplication, Tenant, and Principal lineage
  that applies;
- the source payload Digest or protected integrity reference;
- the observation and verification reason;
- freshness, expiry, supersession, and revocation inputs when applicable; and
- the projection decision identity and immutable revision.

A projection does not become the commercial source fact. Equal external labels,
accounts, organizations, users, products, or payloads do not merge Veronica
lineage. A ClientApplication service principal cannot invent a Tenant or
Principal field. Missing, unknown, stale, revoked, conflicting, cross-issuer,
cross-ClientApplication, cross-Tenant, cross-Principal, malformed, or
unresolvable source input fails closed.

Observation recency alone does not prove issuer-current validity. Cache age,
transport success, a login session, an AuditRecord, a RuntimeRecording, a
Provider response, telemetry, or historical admission cannot restore or widen a
source grant. Consumers bind an exact current projection decision or reject the
operation.

## WorkOrder admission

A `WorkOrderAdmissionRequest` is an immutable request to create one planned
WorkOrder identity under an expected-absence comparison. It binds the exact
intent and grant snapshots, current grant-status snapshot, ClientApplication,
Tenant and Principal lineage, authenticated actor, requested execution purpose,
requested capability boundary, applicable policy inputs, idempotency identity,
and payload Digest.

Only the BP03 Authorization Authority issues a
`WorkOrderAdmissionDecision`. Its exact outcomes are:

- `admitted`: the exact request satisfies every current input and may be
  consumed once by BP01 to create the planned WorkOrder;
- `rejected`: a complete authoritative evaluation denies creation; and
- `unresolved`: a required source, status, policy, authority, or consistency
  input cannot be established.

The decision binds the request, exact upstream revisions, outcome, reason,
decision actor/authority, idempotency identity, payload Digest, and
expected-absence boundary. `rejected` and `unresolved` create no WorkOrder,
execution grant, capacity reservation, capability eligibility, CredentialGrant,
or successful transition. A BP04 capacity admission or reservation cannot create
or replace WorkOrder admission.

Same-idempotency same-payload replay resolves to the same request and decision.
Same-idempotency different-payload, a competing planned identity, issuer or
lineage substitution, stale status, policy drift, or conflicting current input
is rejected. Only BP01 may atomically consume one current `admitted` decision to
create the WorkOrder under its accepted transition semantics; BP03 does not
write execution state.

## Authorization lineage and contraction

The minimum authorization chain is:

```text
ExecutionGrantSnapshot
  -> WorkOrderCapabilityGrant
     -> AgentRunCapabilityGrant
        -> OperationAuthorizationDecision
           -> CredentialGrant when required
```

Every arrow is reduction-only. Each immutable grant or decision binds the exact
upstream identity and revision, BusinessApplication/ClientApplication/Tenant/
Principal lineage, WorkOrder and AgentRun where applicable, authenticated
`OperationActorRef`, capability Port/Profile and current lifecycle references,
operation and target, purpose, source cut, applicable current authorization and
policy inputs, time and use boundary, idempotency identity,
payload Digest, and expected-current predecessor.

A child AgentRun grant cannot exceed its parent grant. An operation decision
cannot exceed the current AgentRun or WorkOrder grant. A CredentialGrant cannot
exceed the operation decision. An absent dimension is not a wildcard; it is
either explicitly inapplicable under an accepted rule or the input is invalid.
Scope alternatives remain mutually exclusive and may narrow only within the
same product lineage.

Only the BP03 Authorization Authority issues an immutable
`OperationAuthorizationDecision`. Its exact outcomes are:

- `authorized`: one exact operation may cross the stated side-effect boundary
  while all bound inputs remain current;
- `denied`: complete authoritative evaluation denies that operation; and
- `unresolved`: current authority or a required input cannot be established.

The decision does not dispatch, complete, cancel, reconcile, deliver, or account
for the operation. Every side-effecting dispatch consumes the exact current
`authorized` decision and revalidates all applicable current revisions at that
boundary. A previous authorization, model-generated intent, Prompt, Context,
Conversation, History, Memory, retrieval result, Tool/Provider output, Skill,
Artifact, callback, receipt, AuditRecord, RuntimeRecording, telemetry signal, or
historical success cannot authorize the current side effect.

Missing, stale, revoked, expired, superseded, conflicting, cross-lineage,
cross-WorkOrder, cross-AgentRun, cross-operation, cross-target, widened, or
unresolvable input yields `denied` or `unresolved` according to the accepted
reason; it never defaults to `authorized`. Revocation blocks new consumption and
governed continuation without rewriting historical decisions or successful
effects.

## Independent OAD source trust and lawful reads

This finite governance profile concerns reading one exact
OperationAuthorizationDecision (OAD), not authorizing the operation described by
it. BP03 Authorization Authority governs versioned source-trust bindings and
source-read policy within its existing policy responsibility. Each original
source owner authenticates its own facts/proofs and enforces its own disclosure
constraints; BP03 cannot write Lineage, classification, Handling or other source
facts. These are governance details, not new Kernel types, actor branches,
public Ports, wire protocols or a universal service privilege.

### Independent trust and reader admission

First trust, source mappings, read policy and every rotation/revocation require
independently trusted governance provisioning authorized by an existing,
independently authenticated OperationActorRef at the original authority boundary.
The provisioning binds that authority, exact scope/lineage, verification material,
policy revision/epoch and current disposition. It is a prerequisite to these
reads, not an output of them. The Lineage Authority authenticates the reader
before either profile below; identity never supplies read permission.

The requested OAD, its response, a caller claim, service name, Digest, Blueprint
AcceptanceRecord/trusted tuple, or policy obtained by the same unadmitted request
cannot establish this trust or the request's initial admission. Previously
provisioned material may authenticate historical bytes but cannot prove its own
current nonrevocation. Independent current governance evidence is required for
trust and policy; a new root cannot self-authorize its rotation. A successful
read cannot authorize provisioning, policy change or recovery. Unknown, expired,
revoked, conflicting or unavailable governance inputs remain unresolved; cache
age, a clock claim or re-signing cannot restore them.

Both the independent current BP03 read policy and the original owner's current
source mapping/disclosure constraints must permit the exact authenticated reader,
product lineage, one target Ref, action, purpose, representation, destination,
environment and request. No absent dimension is a wildcard. Unauthorized replies
must not disclose existence, classifications, subjects, purposes or policy facts.

### Bounded first installation of identity and governance inputs

This separate profile establishes only the initial Lineage and BP03 inputs of
one explicitly selected fresh installation. It starts without prior Veronica
actor/governance facts, but never without an independently established external
commissioning authority. It grants no universal genesis, first-user privilege,
installer role, default administrator, public discovery/read or emergency bypass.
The bounded original-provisioning route below still requires its prior roots.

#### Independent commissioning input and exact scope

The deployment organization independently designates its commissioning authority,
its lawful delegation and verification/currentness path before accepting an
initialization request. This designation is protected outside the new Lineage,
BP03 target policies and requested response. Repository ownership, installation
access, an environment variable, a filesystem path, possession of a signing key,
provider administrator status or a self-signed request does not supply delegation.
Cryptographic verification under independently selected material proves only
what that external authority actually and currently delegates.

The external mandate binds one installation and authority-state allocation,
environment, exact initial Lineage and BP03 owner boundaries, admitted Blueprint
meaning, commissioning identity/verifier, intended initial governed Veronica
service actor, original source/material ownership and scope, exact initial
policies/actions, allowed bootstrap recipients/representations, validity and
revocation inputs, and one-use claim/idempotency/payload bindings. Installation
and state-allocation bindings are private control inputs, not new Kernel IDs.
Their origin and continuity must be verifiable independently of the local store
being initialized. Missing dimensions are not wildcards. Both writers verify
the same exact mandate and independently selected original materials.

The only initial actor selected by this profile is one explicitly governed
Veronica service actor in the existing OperationActorRef branch, with only the
exact management actions and scopes named by the initial BP03 policy. It is not
a Tenant/Principal or ClientApplication service principal. It cannot fabricate a
BusinessApplication projection, product, ClientApplication, namespace allocation
owned elsewhere, commercial grant or identity mapping for another subject. Such
facts still require their original lawful producers before later registration.

Initial data access is limited to the exact commissioning inputs and owner-local
results required for these steps, for the explicit recipients/representations in
the mandate. The original owner must lawfully authorize each disclosure under
its actual applicable privacy, lifecycle and handling restrictions. This is not
the OAD A/B directory, ordinary read API or an exemption for internal services.
Applicable Handling, approval or other source restrictions are not waived.
Commissioning itself creates no WorkOrder, AgentRun, business operation, OAD or
CredentialGrant: their execution-grant chain is explicitly inapplicable to this
separate original-establishment action only, never merely assumed inapplicable
because required inputs are unknown. A mandate authorizes no business effect.

#### One claim, separate commits and handoff

1. Before any seed write, independently verify the commissioning delegation,
   material/currentness, exact installation/state allocation and lawful input
   reads. Obtain an exclusive durable one-use claim for that mandate from its
   independently trusted commissioning custody. Both owner states must be
   demonstrably uninitialized for this claim, not merely absent in a new local
   database. Unknown, restored, restricted or already initialized state cannot
   take the fresh-installation route. The claim binds the exact seed payloads;
   conflicting first claims cannot both proceed.
   Each owner consumes only its named substep under that one claim; the first
   owner does not exhaust or reissue the other owner's prescribed substep.
2. Lineage alone commits the exact initial service identity, original identity/
   authentication-source binding, its immutable result/current slot, claim
   consumption and durable publication/expected-audit obligations locally. Its
   original namespace authority and verification-material provenance are supplied
   by the commissioning delegation, not inferred from the generated identity.
   These staged facts are not yet eligible for ordinary operations. BP03 may
   verify only the committed exact result through the mandate's lawful, narrowly
   scoped commissioning input path, independently of a future target trust/OAD.
3. BP03 independently verifies that exact current Lineage result, its original
   source/material/actor inputs and the current commissioning authorization.
   BP03 alone commits the initial limited governance/trust/read policy, exact
   claim/payload/current comparison and durable publication/expected-audit
   obligations locally. It grants only the explicit initial management actions;
   no wildcard administrator, commercial authority, implicit read or bypass of
   future operation predicates is created. It cannot mark Lineage or Audit done.
4. Each owner revalidates the mandate and all applicable current original inputs
   at its own write and handoff boundaries. Each durably closes its initialization
   write path for this installation/state allocation after its exact result is
   committed. Closure is irreversible through this profile and survives process
   restart, database reopen, restore and local deletion. Initialization-write credentials
   and admission paths are removed or made unusable; a temporary product account
   must not silently survive as ordinary platform authority. The external custody
   records the claim's terminal disposition without writing either owner's fact.
5. A consumer may use the initialized roots only after independently verifying
   both owners' exact current committed results, both durable local closures and
   the matching terminal commissioning claim. Missing publication, closure,
   required original input or unresolved expected-audit obligation keeps handoff
   incomplete. This is an eligibility check, not a global commit or new fact owner.
   Final verification uses only the mandate's exact read-only handoff recipient
   and representations, with independently current mandate admission at each
   original owner; it confers no write or general read. Closing initialization
   writes must not prevent this final currentness verification. On completed
   handoff, commissioning-only read admission/credentials also become unusable;
   later reads use the initial actor and exact established ordinary policies.
   Authentication during staging proves identity only, never general eligibility.
   Subsequent actor authentication and operation authorization use the established
   Lineage/BP03 roots and all ordinary current predicates. Original-provisioning
   and OAD A/B source-read rules receive no commissioning exemption.

Audit Append Authority independently authenticates the mandate-authorized audit
producer and accepts only the precise protected initialization audit metadata
under its original lawful append/disclosure rules. This narrow commissioning
input path is part of the external delegation; it does not require a future
ordinary OAD to exist, create an Audit root or grant that producer business rights.
If the legitimate Audit input/append path is unavailable, handoff remains
incomplete. Expected-audit obligations are not considered settled by publication
or a transport receipt. Audit never changes seed facts or closes another owner.

Independent currentness here includes the external delegation/material, exact
installation claim/state continuity, Lineage identity/source/material and BP03
policy/authorization at their applicable boundaries. A signed historic receipt,
token-active response, local PID, directory, matching bytes or cached claim is
insufficient. Verification of staged results must terminate in the independent
commissioning inputs; verification after handoff must prove continuity to those
inputs and current owner dispositions, not recurse into an unadmitted target.

#### Retry, failure, revocation and recovery

Same-payload retry is confined to the same claim and exact already selected
owner results; it never reissues identities or resets an initialized owner.
Changed payload conflicts. Partial completion remains explicitly incomplete and
cannot publish an eligible actor or restore a closed commissioning privilege.
While the mandate remains independently current, resume may complete only its
not-yet-committed prescribed steps; local closed steps may only return history.
An expired/revoked mandate stops new commissioning use and leaves explicit owner
obligations. Denial of use does not erase already committed history.

Rotation after handoff uses the ordinary independently current governance path
and exact predecessor comparisons. The new material cannot authorize itself.
If partial work requires different inputs, recovery requires a separately
authorized current recovery mandate binding the original claim, both actual owner
states, precise successor actions and restrictions; it does not claim absence or
reopen initial issuance. This profile does not create an unrestricted recovery
API or authorize lost-all-roots recovery without an independently lawful path.

Commissioning custody must preserve one-use claims and state-allocation continuity
outside rollback of either local owner store. A cloned store, older snapshot or
empty replacement cannot become a new installation under the old mandate. If that
continuity/currentness cannot be proved, stop use and recovery; never choose an
uninitialized label from the requested store. Availability of the independent
currentness service is a real dependency; no offline positive fallback is implied.

These rules allocate architecture obligations only. They do not select a wire
protocol, signature suite, KMS, database, service topology, new Kernel type or
public Port. Implementation and actual commissioning require separately admitted
dependencies, legitimate external materials and boundary tests. A proposal,
candidate issuance, package acceptance or Repository review performs none of them.

### Original provisioning producers and bounded first-trust ordering

The first trust of one OAD source is a governed provisioning operation in BP03's
existing authorization context. It has prerequisites that precede the target
source-trust/read-policy bindings. The following producer boundary does not
establish the first identity or first governance authority of a new installation.

| Producer | Own original inputs | Authority limit |
|---|---|---|
| Lineage Authority | Already issued canonical actor identity, namespace/parent/product lineage, applicable identity mappings, and their current validity | It does not issue BP03 trust/read policy or grant provisioning permission merely by authenticating an actor. |
| The original owner of each source | Its source identity and exact fact/representation scope, ownership of its verification material, current source/material disposition, and original disclosure/lifecycle restrictions | Its statement does not authorize BP03 policy changes or another owner's facts; possession of a key alone is insufficient. |
| BP03 Authorization Authority | Existing current authorization/policy for the provisioning operation, and its own committed source-trust/read-policy revisions and current dispositions | It consumes independently authenticated original inputs; it does not create Lineage identity, source ownership or another owner's currentness. |
| Application transport/deployment roles | Delivery and protected storage of selected original inputs, private endpoint/connection configuration and process lifecycle | Transport, local storage, installation access or an operator label confers no domain authority. |

Before preparing a first target binding, the provisioning consumer must possess
all of the following independently established inputs:

1. An existing OperationActorRef in one of the already admitted alternatives,
   authenticated by Lineage under identity/authentication inputs whose validity
   does not depend on the target binding being created. Its exact canonical
   identity and product lineage are explicit; a provider subject, certificate
   name, process identity or service label is not a substitute.
2. Current authorization for that actor and that exact provisioning operation at
   the original BP03 governance boundary. The authority and applicable policy
   authorizing this write are already established independently of the new
   source-trust/read policy. Authentication alone does not grant the write.
3. Independently authenticated original-owner inputs binding the intended source
   authority, exact applicable lineage/object scope and verification material,
   together with independently current validity, revocation and disclosure inputs.
   Required input reads remain subject to their original owners' lawful admission.
4. An exact proposal, idempotency binding and expected absence for first issuance
   or expected current predecessor for a successor. A missing dimension is not a
   wildcard; the proposal cannot choose its own authority or currentness.

The original issuance/admission of these prior identity/authentication and
governance roots is outside this bounded profile and remains with their original
authorities. Their provenance must terminate in independently established inputs,
not recurse into the target OAD, the target binding or a policy fetched by the
same unadmitted read. When any prior root is missing, this route is unresolved.
There is no first-user, installer, repository-owner or service-account exception,
and no implicit permission to initialize a root from an empty authority set.

The provisioning order is explicit:

1. Preparing a target proposal creates no trusted source, identity or read right.
2. Authenticate the actor and original producers under the prior roots, establish
   exact scope/applicability and lawful original disclosure, and evaluate the
   provisioning operation using the existing original governance path. If an OAD
   is required by that path, BP03 validates its own original committed decision
   and current disposition locally under the prior inputs; it does not first
   fetch that decision through the target A/B source binding being created.
   This allocates no automatic OAD and waives no applicable grant, approval,
   Handling, disclosure or other operation prerequisite. An unavailable lawful
   path is unresolved, not an internal-service exemption. An inapplicable
   predecessor requires an existing explicit applicability rule; an unknown input
   is never an exclusion.
3. Immediately before committing, revalidate actor eligibility, original source
   and material validity, authorization/policy revisions and all current-input
   comparisons. A proposal-time observation or signature alone is insufficient.
4. Only BP03 commits its own immutable source-trust/read-policy revision, exact
   idempotency and absence/current comparison, current disposition and durable
   publication/audit obligations in its local authority transaction. This does
   not join a Lineage/source-owner transaction or create their missing facts.
   Cross-owner partial work keeps explicit unresolved obligations with its
   owners; it cannot advertise a completed trusted binding by copying bytes.
5. Ordinary A/B reads may consume only the committed binding while every
   independently current trust/read policy, authenticated-reader, original-owner
   disclosure, Handling and content/current-cut condition for that read holds.
   Publication, an Inbox receipt or a historical provisioning success does not
   itself establish current trust or permission at disclosure.

Same-payload idempotent retry returns only the original provisioning result;
changed payload conflicts. Competing first claims cannot create two current
bindings. Rotation/recovery is authorized by an independently current original
governance path, never by the replacement root's own assertion. Revocation or
policy drift blocks new consumption without rewriting history, and historical
replay cannot restore a restricted or revoked binding.

These are producer/consumer obligations, not a proof encoding, signature suite,
certificate hierarchy, root-configuration schema, public Port or deployment
topology. A framework-private root or provisioning request gains no Kernel
admission. Original identities, actual trust material, service/read admission,
formal Blueprint acceptance and later Contract/Application qualification remain
separate required inputs and stages.

### A: bounded control-source verification

For that one OAD read, this profile has a closed owner/object boundary:

- BP03: the exact OAD's commitment binding/local restriction disposition, and
  current bindings of source-trust/read policy already independently trusted.
- Lineage Authority: only the already independently authenticated reader's exact
  identity, lineage and current identity validity; no identity discovery/directory.
- Data Handling Authority: the exact OAD source/representation's Handling binding
  and its own current disposition.
- Data Classification Authority: only that Handling's exact referenced decisions,
  complete canonical evidence/coverage and output sequences and own currentness;
  no unrelated source or class queries.

A explicitly requires neither another DataHandlingDecision nor another OAD for
its own bounded control verification. Its authority comes from the independent
current read policy and each original owner's current disclosure/privacy,
lifecycle, export and other applicable restrictions. This is an explicit finite
governance rule, not an inference from being read-only. Control facts/proofs may
be sensitive: they are not automatically public, unclassified or decryptable.
Only the minimum necessary verifiable representation may be disclosed. If full
required bindings cannot lawfully be disclosed, the read stays unresolved; no
field deletion, opaque aggregate or self-reported current flag fills the gap.

A does not release native OAD payloads, business/commercial/grant/WorkOrder/Run
content, secrets, arbitrary policy/Handling/identity directories, enumeration or
wildcard targets. It cannot mint a grant, perform a business effect, change a fact
or authorize arbitrary Tool/file/network/process calls. Applicable BP02/BP04
capability/endpoint routing predicates still govern any such actual transport.

Privacy Access, Data Lifecycle, Export Governance, content-safety, registry and
other original-source proofs remain separately and lawfully obtained under their
own authority. A does not add those owners to its closed read set. A current DHA
or DCA proof cannot vouch for another owner's predicate, current registry or
classifier policy. Any missing lawful path or direct/indirect dependency on the
not-yet-admitted read leaves the affected read unresolved.

### B: controlled native OAD representation

Disclosure of native OAD bytes requires all of: independent current trust/read
policy; the already authenticated reader and original owner disclosure admission;
exact current allowed Handling for this OAD source, action, purpose, representation,
destination and environment, with its complete classification/original-predicate
closure; and BP03's own current consumability-disposition proof for the exact OAD
at its source cut. A projection's Handling is not this OAD's Handling. A positive
DHD flag does not replace its complete canonical classification sequence/outputs,
registry/classifier-policy bindings, privacy/lifecycle/export or applicable
accepted content-safety predicates and their original owners' current proofs.
Missing, reordered, partial, conflicting, restricted or unknown required inputs
permit no disclosure; two internally consistent inputs cannot substitute for all
the others. The read owner revalidates these predicates at actual disclosure;
trust/policy, reader, Handling or local-disposition drift between A and B stops
payload release. This check is no cross-owner transaction or guarantee for a
later business effect.

B explicitly requires no other OAD for this bounded source read. A and B are the
only read rules introduced by this profile. Ordinary data/projection reads and
business/capability operations retain the predicates -> Handling -> final OAD ->
executor direction in member06. Native operation outcome and local source
restriction/currentness knowledge are separate checks; neither widens the other.
Lawful disclosure/authentication does not convert a native denied or unresolved
OAD into authorized; the operation consumer still
checks the exact native outcome and every applicable current input. Neither the
requested OAD, B's output, a future child grant nor an unadmitted response can
supply the governance root, A's admission or B's missing Handling/proof closure.

### Authenticated cuts and actual consumption

The source response binds the original authority, exact Ref/immutable revision/
Digest, query and consumer request/context, representation, current trust/policy
epochs, its own committed source cut, restrictions and explicit gaps. Its origin,
integrity and current trust must be independently verifiable. Replayed historical
bytes cannot borrow a new request/epoch. A URL, signature alone, successful
transport, publication, Inbox receipt, Audit or recording is not this proof.

BP03 alone owns the OAD's committed identity and local consumability disposition.
Within its authorization context it preserves ordered immutable restriction/
successor knowledge, local predecessor comparisons, idempotency and durable
publication/audit obligations; competing or damaged local histories stay
unresolved. Its proof must cover all committed local restriction/successor
knowledge through the stated cut and establish that no later restriction within
that cut was omitted. Signing old authorized bytes is insufficient. This does
not select a Grant key/per-Run head, change the approval-use writer/key or close
the separate unresolved atomic OAD-use boundary; lossless encoding belongs to
Contract, not a helper or caller.

A source cut says nothing about restrictions committed after it. Local OAD
consumability is not currentness of BusinessApplication issuer facts, grant
ancestors, BP01 execution, BP02 lifecycle, Handling or original policy/time/use
sources. Each original authority keeps its own proof/currentness responsibility.
The actual consumer revalidates the OAD disposition and every applicable original
input at its accepted action boundary. Revocation, drift or unprovable ordering
stops new consumption; no cross-owner transaction, lease, one-use admission or
physical fence is inferred. Initial WorkOrder/root creation still requires no
second OAD or future execution/grant instance for its own admission.

## WorkOrder and AgentRun grant authority and source boundary

Only the existing BP03 Authorization Authority issues immutable
`WorkOrderCapabilityGrant` and `AgentRunCapabilityGrant` revisions and owns their
current dispositions. BP01 consumes references and owns execution; it never
issues or seals these grants. A Contract codec, read model, Provider, service
host or caller cannot supply the missing authority. The allocation here is an
explicit architecture rule, not an inference from an authorization-chain name
or the issuer of a different decision.

### Identity, scope and local serialization

Both grant kinds are versioned authority-owned identities under BP00's closed
internal identity rules. Each exact reference binds kind, BP03 namespace owner,
non-recycled logical grant identity, immutable revision and canonical payload
Digest. A display name, storage key or `latest` alias is not that reference.
Contract selects the lossless representation, not a different producer.

The BP03 grant-authority key comprises its grant domain, the full product lineage
applicable to the WorkOrder, and that exact WorkOrder identity. It is distinct
from BP01's execution key. Within this finite profile there is one logical
WorkOrder-grant slot for that WorkOrder and one logical Run-grant slot for each
exact AgentRun. BP03 atomically claims each logical grant identity and its slot;
no second identity may bypass an occupied slot. Siblings have independent slots.
All ancestors in this grant tree serialize under that same BP03 key, without
moving the execution tree or external sources into its transaction.

First issuance compares expected absence of the exact grant identity and slot.
A successor compares its exact current predecessor identity/revision/Digest and
every required parent grant head under that BP03 key. One local transaction
commits the comparison, immutable grant revision, that grant's current slot,
request idempotency/disposition and durable publication intent. Same-idempotency
same-payload replay returns the same historical disposition and references,
without a new grant or permission; a different payload, competing initial claim,
stale predecessor, fork or competing successor creates no second current head.
Damaged or multiply-current state remains unresolved, never last-write-wins.

The immutable grant binds the exact commercial grant snapshot and independent
issuer-status projection, full lineage and authenticated OperationActorRef,
WorkOrder/Run and direct-parent or root relation, target/proposal and source cuts,
capability Port/Profile and applicable lifecycle inputs, purpose and operation
boundary, current governing policy, time/use limits, idempotency, payload Digest,
and expected absence or predecessor. A Run grant also binds its WorkOrder grant
and, for a child, its direct parent's Run grant and the complete ancestor chain.
Every bound dimension contracts all applicable upstream bounds. Missing required
knowledge is unresolved, not an empty limit or an invented exemption.

### Planned targets and BP01 creation ordering

BP01 may prepare an authenticated immutable creation/spawn proposal binding the
exact planned WorkOrder/root or child identities, existing parent where needed,
lineage, actor, purpose, bounds, source command and expected-absence/current
comparisons. This is a request, not a new execution fact or permission. BP01
retains identity allocation/claim authority. A caller-selected name, Provider
callback or already issued grant cannot authenticate that proposal or prove a
target exists. Grant derivation is BP03 governance under its verified commercial
authority and current derivation policy; it does not depend on an operation
authorization derived from the very grant being produced. No proposal or
governance role supplies missing authority for protected source reads. Only the
explicit bounded OAD source-read rules above have independent current policy/
original-owner admission; this grant-derivation role is not that read permission.

For initial WorkOrder creation the acyclic order is:

1. BP03's current admitted decision binds the planned WorkOrder. BP01 prepares
   the exact WorkOrder/root creation proposal without creating either instance.
2. BP03 verifies those planned identities and the current commercial/admission
   inputs, then issues the WorkOrder grant. It issues the root Run grant from
   that exact current WorkOrder grant for the same planned WorkOrder/root.
   Neither issuance requires a not-yet-existing BP01 current execution revision.
3. BP01 revalidates its expected absence, admission, both exact current grants,
   accounting and all other create predicates. Its original create transaction
   atomically claims WorkOrder/root, binds those grant references and the exact
   proposal/criteria/source cuts, consumes admission and commits publication.
   It neither creates a grant nor requires a second OAD for WorkOrder creation.

For spawn the existing parent Run grant and WorkOrder grant support the exact
current parent-scoped spawn authorization and BP01's proposed child identities.
BP03 derives the child's grant from those current ancestor grants and the exact
proposal before BP01 creates the child. The spawn authorization uses the parent
chain; it never requires the future child's grant or a future child execution
revision as its own upstream. BP01 then applies its original spawn comparison
and atomically creates the child and parent binding with the exact child-grant
reference. Handoff consumes the already created direct-child relationship and
its current grant; responsibility transfer does not mint or widen a grant.

A current planned-target grant is eligible only as an input to its exact creation
protocol. It cannot activate a nonexistent Run, dispatch, handoff, establish
ownership, reserve capacity or authorize any business effect. Subsequent use
must resolve BP01's exact committed creation binding and verify the same target,
lineage/root/parent relation and current applicable execution predicates. A
successor for an existing target retains its immutable execution identity and
creation lineage and proves its chain from the creation-bound grant reference.
A changed proposal cannot borrow an old grant: it needs a new exact BP03
comparison and contraction proof for the same lawful target, or a separately
admitted new target when those bounds cannot be preserved. No old identity or
successful creation is rewritten to make the proposal fit.

Failed or competing BP01 creation leaves BP03's committed grant intact as
unfulfilled/orphan applicability knowledge, not proof of a new WorkOrder or
child. Unknown creation cannot be inferred successful or absent. BP03 owns any
later restrictive grant successor; BP01 owns creation/reconciliation evidence.
Only an exact idempotent creation retry with all current inputs may complete the
original proposal. A failed spawn's child grant cannot be used for activation,
handoff or dispatch, retargeted to another child or treated as an auto-rollback.

### Current source, restriction and consumption

The authoritative source is BP03's committed immutable grant history and each
grant's own current slot under the grant key. A current-read observation binds
the original authority, exact requested grant keys/identities/revisions/Digests,
its own committed cut, the complete ancestor heads and any known restrictions
or explicit gaps. It cannot select an implicit winner or replace a source with
a cached child label. Contract defines a protected, authenticated read and
typed cut/current-proof encoding before an actual consumer can rely on it.

BP03 can report its own grant facts and consistent ancestor cut, not redefine a
BusinessApplication's issuer-current status, BP01 topology/ownership, BP02
lifecycle or another original owner's policy. Their exact independently lawful
current sources remain required. Commercial projection freshness is not the
commercial issuer's current validity; neither a grant's bytes nor its local head
can restore a revoked, expired, superseded or unavailable commercial source.

Parent contraction/revocation and child derivation compare under the same BP03
grant key. If restriction wins, derivation from the old parent fails; if the
child commits first, its history remains but later positive consumption still
requires the current ancestor chain. No bulk rewrite of child history is needed
to block its use. A different parent revision, known ancestor restriction,
source or scope drift, expiry/exhaustion, missing proof or unknown required
currentness supplies no new usable grant, even if the child's own head and an
old OAD remain byte-identical. A new successor cannot exceed either its prior
bounds or current upstream bounds; same-key replay, renewal or a new idempotency
name cannot restore revoked or exhausted rights.

Issuance and use are separate checks. BP01 and every actual operation consumer
revalidate the exact target and current grant/ancestor/source applicability at
their own accepted boundary, in addition to final current operation authorization
and all other domain predicates. A grant-source read cut is not a cross-owner
transaction, lease, one-use admission, physical fence or proof that BP01 committed
while every external source was simultaneously current. Revocation ordered
before the relevant authoritative validation denies it; a prior read alone
does not settle a race at a later creation/effect boundary. If the accepted
source/consumption protocol cannot prove that ordering and applicability, the
affected new application/use remains unresolved. No cache age, publication
receipt or hidden distributed transaction repairs the missing proof.

Grant derivation does not consume ApprovalUseReservation, issue CredentialGrant,
allocate resources or move execution state. The separate approval-use logical
writer/key and atomic authorized-OAD consumption requirement remain unchanged;
sharing the BP03 name or hosting services together cannot select that key.
CredentialRevision sources and Credential grant/use remain their original
independent boundaries. This finite grant profile adds no Kernel admission,
public extension, supported implementation or maturity result.

## Scoped resource cleanup actor and authorization

Resource cleanup has an authenticated executing actor of its own. The actor may
be a governed Veronica service actor or another already permitted OperationActorRef
branch; neither a service name nor the former allocation holder establishes its
identity or authority. BP03 verifies that identity and its exact product lineage,
resource/target scope, purpose, applicable CredentialGrant and handling/safety
policies. A service actor cannot invent a Tenant or Principal, borrow the old
Run's grant, or broaden the allocation's bounds.

Only BP03 Authorization Authority issues the current OperationAuthorizationDecision
for the exact cleanup action. It binds the stable resource-use key, immutable
cleanup attempt and complete command, current lifecycle/Lease generation/token,
cleanup executor identity and technical Binding, protected endpoint identity and
scope, applicable current source/authority/policy revisions, and use boundary.
The authorization chain and contraction rules above continue to apply. This
profile creates no administrative grant, new service-authority root or exception
to BusinessApplication revocation. If lawful current authority cannot authorize
this actor/action, cleanup is denied or unresolved even if resource reclamation
is desirable. A revoked work grant, reduction decision, cleanup intent or
read-only dispatch basis cannot repair that absence.

This finite cleanup route requires the exact governed CapabilityPortProfileRef,
current applicability/eligibility and Provider Binding/configuration from the
respective BP02 owners. They bind proposal, technical Binding, final authorization,
admission and dispatch knowledge. A matching endpoint label does not establish
those references. Missing, stale, mismatched or purportedly inapplicable required
route inputs block this profile; private direct endpoint cleanup is outside it.

Binding creation is independently authorized against the proposed actor, endpoint,
attempt, command and current resource bounds. BP04 then issues the technical
Binding; the final operation authorization references that exact issued Binding.
The proposal or earlier binding-creation decision cannot stand in for the final
effect authorization. This ordering requires no mutually self-issued facts.

BP03 identity/source authentication and authorization remain separate inputs to
BP04 and the protected endpoint. A current positive decision authorizes only the
bound cleanup action; it does not submit, admit or execute it, restore an old Lease,
restart a Run, alter Workspace content or establish physical fence coverage.
Observing a late result separately requires lawful current collection/read and
handling authority; expired effect permission neither erases actual history nor
permits unrestricted evidence access. A Digest or matching issuer label does not
prove an authenticated producer or the currentness of any supplied decision.

## Approval and control boundary

An `ApprovalRequest`, `ApprovalDecision`, `ApprovalGrant`,
`ApprovalUseReservation`, approval-use successor, WorkOrder control command, and
`SystemSafetyInterventionDecision` are distinct facts. Eligibility to request,
the request itself, human or service observation, an approved decision, a
finite-use grant, reservation, consumption, release, expiry, and revocation do
not imply one another.

Only the BP03 Approval/Control Authority issues an immutable
`ApprovalDecision`. Its outcomes are `granted`, `denied`, or `unresolved`. A
`granted` decision may create one immutable `ApprovalGrant` with exact subject,
lineage, approver authority, requested action, purpose, scope, validity, maximum
use count, current authorization inputs, reason, and expected-current or
expected-absence boundary. `denied` and `unresolved` create no grant.

Finite-use approval is governed by immutable reservations and successors rather
than a mutable `used_count`. One `ApprovalUseReservation` binds one exact grant
revision, operation, actor, idempotency identity, payload Digest, current
remaining-use watermark, and expected-current boundary. Same-idempotency
same-payload replay resolves to the same reservation. Different payload,
competing last-use reservation, stale/revoked/expired grant, or cross-operation
reuse fails closed.

When finite approval is required, the BP03 transaction that successfully issues
the exact `authorized` OperationAuthorizationDecision is the semantic use
producer. It atomically consumes exactly one current ApprovalUseReservation and
creates its immutable consumed successor under expected-current. Authorization
is the governed use of approval; later dispatch or external side-effect success
is not the use producer.

A reservation may receive one explicit released successor only when no
authorized OperationAuthorizationDecision was committed against it. A denied or
unresolved authorization does not consume it. Once authorization committed,
later dispatch failure, timeout, cancellation, unknown/possibly-dispatched state,
or reconciliation cannot restore the use. BP04 owns reliable propagation and
reconciliation of the already decided facts, not consume/release semantics.
Audit, retry, or manual counter edits cannot repair the chain.

A WorkOrder control command remains a BP01 execution input and binds its current
ControlAuthority, final operation authorization, sequence, target execution
revision, and idempotency identity. BP03 does not apply the execution transition.

Only the BP03 Approval/Control Authority issues a
`SystemSafetyInterventionDecision`. It may reduce, pause, isolate, quarantine, or
revoke a current boundary when an accepted rule authorizes that action. It cannot
create an ApprovalGrant, expand a grant, scope, capability, Credential, data
visibility, execution responsibility, or business authority; replace ordinary
authorization; or rewrite historical success. A service actor receives no
Tenant authority merely by performing a reduction-only action.

### Approval-use writer and operation-authorization key

The existing BP03 Authorization Authority, in its Operation Authorization
logical context, is the sole writer of ApprovalUseReservation, every reserved,
released or consumed successor, the immutable grant-use state/watermarks and
their current slots. Approval/Control Authority remains the sole issuer of
ApprovalDecision, ApprovalGrant and SystemSafetyInterventionDecision. Its grant
and current disposition are independent authenticated inputs; the use writer
does not change a grant, its maximum use count or another authority's facts.

The governing operation-authorization allocation for an exact lineage/operation
boundary is fixed by independently provisioned current BP03 governance, before
evaluating this request. Neither a request, Lineage authentication alone nor an
empty local store selects that allocation. Missing, overlapping, conflicting or
unknown assignment blocks positive issuance. Each ApprovalGrant immutably binds
the one exact Operation Authorization authority identity/allocation permitted to
own its use chain. Approval/Control Authority consumes that independently fixed
assignment when issuing the grant; it cannot create or widen the assignment.
A reservation and OAD must match it. The same grant cannot first initialize use
under two allocations even if both local stores report absence. An older grant
without this exact binding is not silently treated as a fresh usable grant.

All OAD issuance, own OAD restriction/currentness changes and approval-use changes
for one exact non-recycled BP03 operation-authorization authority-state
allocation serialize under one common authority key: that exact authority
identity and allocation identity in the Operation Authorization key domain.
The same allocation key covers all its grants and operations, including OADs
without finite approval. Separate current slots remain for each exact grant-use
chain, reservation and OAD; the common key is not one global head that supersedes
unrelated facts. It is distinct from every WorkOrder/AgentRun capability-grant
key, BP01 execution key and Approval/Control Authority key, even on one host.

A live grant/use chain, request or OAD cannot be rerouted to a fresh allocation
or another per-grant/operation key to bypass recorded consumption or idempotency.
Restore retains committed use and request history. Missing history, unproved
authoritative absence or unknown allocation continuity blocks new positive use;
it does not initialize an empty chain. Migration/repartitioning requires a new
accepted allocation and continuity decision, not an Application optimization.

The immutable use-state chain is derived from one exact authenticated grant
revision and its maximum use bound. A successful reservation compares its
current use-state/watermark and capacity, commits one exact reservation, the
new immutable use-state/current slots, request disposition and durable
publication intent together. Committed consumed uses plus outstanding current
reservations cannot exceed that grant bound. The first use-state creation needs
proved authoritative absence under the same key and current lawful grant input;
neither a caller's zero counter nor unavailable storage proves absence.

Idempotency claims use the exact authority allocation, governed request kind,
declared lineage namespace and complete declared request identity. Grant,
reservation, actor, operation, target and all other bound input selections are
payload, not a way to route the same identity to another serialization key.
Same identity/payload returns the recorded reservation or OAD disposition;
changing the payload, including selecting another grant/reservation or operation,
conflicts. Reservation, OAD and release request kinds have distinct claim spaces
with exact causal references. A new request identity cannot bypass exhausted
capacity, consume one reservation twice or recreate an already committed use.

When finite approval is required, one transaction under this common key commits
the exact authorized OAD, consumes exactly one current reservation, creates its
immutable consumed successor, advances the corresponding immutable use-state
and current slots, commits the OAD/request idempotency disposition, and records
durable publication plus any required expected-audit obligation. Every member
commits or none does. No Approval/Control, Lineage, BP01, BP04, Audit record or
external source fact is written by this transaction. All original grant,
authorization, policy and currentness conditions remain required; the source
protocol must establish their applicability at this boundary. Unknown source or
revocation ordering produces no authorized OAD/use commit.

Denied or unresolved OAD issuance does not consume the reservation. A release
compares the exact current reservation and proves under the same serialized
history that no authorized OAD committed against it, then atomically writes its
one immutable released successor, use-state/current slots, request disposition
and publication intent. A consumed reservation cannot be released. Grant expiry,
revocation or a release does not issue a new grant or restore its authority;
every later reservation still needs current independent inputs. Timeout, crash,
dispatch failure, cancellation, possibly-dispatched state, Audit or manual edits
cannot create a release or restore consumed capacity.

A crash before the transaction commits leaves no partial authorized OAD/use
result. A crash after commit but before reply/publication replays that committed
result and publication obligation, without consuming again. Replay returns
historical facts, not fresh permission; every dispatch still proves all current
inputs at its actual boundary. BP04 propagates/reconciles decided facts and
effects but never chooses consume/release. This allocation supplies no real
source authentication, physical transaction implementation or execution result.

### Required approval-use allocation cases

| Case | Input / event | Required result |
|---|---|---|
| A1 | Two operations reserve the final use under one allocation | At most one successful reservation/current use-state transition |
| A2 | Same reservation/OAD identity and payload retried before or after commit reply loss | Return same disposition; no double reservation or consumption |
| A3 | Same OAD identity changes grant/reservation/actor/operation payload | Conflict under the common key, not a second per-grant route |
| A4 | Authorized finite-use OAD transaction commits | Exact OAD, one consume, consumed successor, use-state/current slots, idempotency and durable obligations all commit |
| A5 | Crash before commit, including after any uncommitted member was prepared | No partial authorized OAD/use result; retry can commit at most one complete result |
| A6 | Crash after commit before publication/reply | Replay exact result/publication obligations; use remains consumed |
| A7 | Denied/unresolved OAD followed by lawful release, no authorized OAD ever committed | Explicit current released successor may restore capacity only; no grant or effect authority |
| A8 | Release races authorized OAD consumption | One serialized result wins; a consumed reservation never releases |
| A9 | Dispatch fails/timeouts/cancels/remains unknown after authorization | Keep consumed; BP04 cannot undo the use |
| A10 | Grant/source revocation race has no proved ordering at use boundary | No authorized OAD/use commit; retain denied/unresolved knowledge |
| A11 | Old grant restored into empty storage or redirected to fresh allocation | Block until authoritative history/continuity is proved; no reset or double use |
| A12 | Another grant or new request name is selected after capacity exhaustion | No bypass of that grant's bound or prior reservation consumption |
| A13 | An OAD without finite approval | Same OAD key/idempotency/current-input rules, no reservation invented |
| A14 | WorkOrder Grant key, Approval/Control writer, shared host or Audit offered as use authority | Reject; they do not own this chain or co-commit |
| A15 | Same grant is first presented to two existing authority allocations, each with no local use history | Only its immutable independently governed allocation binding is eligible; other/overlapping/unknown assignments cannot initialize capacity |

## Credential identity reference and grant

Secret material, Credential identity, immutable `CredentialRevision`, protected
`CredentialRef` or `SecretRef`, and short-lived `CredentialGrant` are separate.
Identity grants only identity. A protected reference grants only reference. The
existence of secret material, a Provider binding, a configured environment, a
successful historical call, or the ability to resolve a reference grants no
current use.

A `CredentialRevision` binds one non-recycled Credential identity, version,
governing issuer or source, supported purpose and resource/action boundary,
lineage applicability, rotation/supersession relationship, and protected
integrity metadata without embedding long-lived plaintext secret material.
Equivalent external account labels or secret bytes do not merge Credential
identity, lineage, purpose, revocation, retention, or audit responsibility.

Only the BP03 Credential Authority issues an immutable
`CredentialGrantDecision`. Its exact outcomes are `granted`, `denied`, or
`unresolved`; only `granted` creates one usable `CredentialGrant`. The decision
binds current inputs, reason, idempotency, payload Digest, and expected-current;
the resulting grant binds:

- exact actor, ClientApplication/Tenant/Principal lineage, WorkOrder, AgentRun,
  and operation;
- exact Capability Port/Profile, Provider definition, external-service and
  Binding references where applicable;
- exact CredentialRevision and protected Credential/Secret reference;
- purpose, resource, action, protocol/operation class, and permitted direction;
- validity interval or governed deadline input and finite-use limit;
- current operation authorization, approval when required, and revocation
  watermark; and
- idempotency identity, payload Digest, reason, and expected-current boundary.

Every dimension contracts the upstream authorization. Missing, unknown, stale,
revoked, rotated, superseded, expired, exhausted, conflicting, cross-lineage,
cross-operation, cross-Binding, widened, or unresolvable input fails closed. A
different purpose, resource, action, Provider binding, or operation requires a
new decision; it cannot reuse a broadly described reference.

Finite Credential use follows an immutable reservation/successor chain rather
than a mutable counter. A `CredentialUseReservation` binds the exact grant,
operation, protected resolution purpose, idempotency identity, payload Digest,
remaining-use watermark, and expected-current predecessor. The successful
authorized release of secret material from the protected resolver is the
semantic use producer and consumes one reservation. Same-idempotency
same-payload replay resolves to the same use outcome without releasing material
again; different payload or competing last-use reservation fails closed.
Failure proven before material release may receive one explicit release
successor. Unknown material-release state remains unavailable until BP04-owned
reconciliation; it never triggers permissive re-resolution. Wall-clock, timeout,
cache, or resolver observations cannot themselves renew, revoke, or restore a
grant.

Long-lived plaintext secret material never enters a model, Module, Skill,
Sandbox persistent state, Context, log, telemetry, Audit payload, public
Application surface, or Blueprint/Contract fact. A future Adapter or Gateway may
resolve a protected reference only inside the minimum already authorized
execution boundary, keep material ephemeral, prevent diagnostic export, and
honor revocation and cleanup. Resolution is an enforcement action, not authority,
and the resolver cannot mint, widen, renew, or restore a CredentialGrant.

## Ownership and deferred surface

BP03 owns the admission, authorization, approval/control, and Credential
semantics in this document. BusinessApplication owns original commercial facts.
BP01 owns execution and Context application. BP02 owns capability, Provider,
Artifact, transformation, and Skill content lifecycles. BP04 owns capacity,
dispatch, reliable cross-context application, retry, fencing, and reconciliation.

The following remain deliberately undecided here:

- TechnicalUsageEntry, BudgetLedgerEntry, adjustment, settlement, closure,
  reopen, finalization, and no-usage semantics, owned by BP03R1;
- data classification, Conversation/Memory sharing, consent, retention,
  deletion, audit access, redaction, and no-export semantics, owned by BP03R2;
- indirect prompt injection, multimedia/active-content handling, opaque
  pass-through, executable-bearing Skill predicates, transformation safety, and
  ArtifactScanDecision, owned by BP03R3; and
- persistence transaction topology, leases, capacity, dispatch uncertainty,
  reconciliation, secret-store/KMS mechanics, and operational cleanup, owned by
  BP04 or later Contract/Application work as applicable.

No IAM system, policy engine, KMS, secret store, database, workflow engine,
Gateway product, Provider SDK, wire representation, or deployment topology is
selected.

## Required fixtures

### F1: issuer projection and admission

| Case | Required result |
|---|---|
| Intent and Grant from the same exact issuer, product lineage, and current status | May produce one evaluated admission decision; no WorkOrder exists before `admitted` is consumed by BP01. |
| Intent from BusinessApplication A and Grant from B | Reject as cross-issuer. |
| Tenant or Principal belongs to another ClientApplication | Reject as cross-lineage. |
| Service principal supplies an invented Tenant | Reject; service identity does not confer Tenant authority. |
| Status is missing, stale, revoked, superseded, or conflicting | Reject or remain unresolved; never admit. |
| Same idempotency and same payload | Resolve to the same request/decision. |
| Same idempotency and different payload | Reject as conflict. |
| BP04 capacity reservation exists without WorkOrder admission | It cannot create a WorkOrder. |

### F2: authorization contraction

| Case | Required result |
|---|---|
| Child grant is a strict same-lineage subset of parent grant | It may be evaluated under current inputs. |
| Child or operation widens scope, capability, target, purpose, source cut, time, or use count | Reject. |
| Historical authorization exists but the current grant is revoked | New dispatch is denied or unresolved. |
| Model, Prompt, Context, Tool/Provider output, callback, Audit, or telemetry requests a privileged action | Content or observation supplies no authorization. |
| Exact authorized decision and every bound revision remain current at dispatch | The owning dispatch boundary may consume it; no success is inferred. |

### F3: finite-use approval and control

| Case | Required result |
|---|---|
| Two different operations race for the final grant use | At most one reservation succeeds under expected-current. |
| Same reservation payload is retried | Resolve idempotently; do not consume twice. |
| Authorization decision is denied or unresolved and no authorized decision committed | One explicit release successor may restore semantic availability. |
| Authorization committed but dispatch later fails, times out, or remains unknown | Keep the use consumed; execution observations cannot restore approval. |
| Audit claims the use was restored | Audit does not change the grant/use chain. |
| Safety intervention narrows or pauses an authorized boundary | It may be evaluated only under an accepted reduction rule. |
| Safety intervention adds capability, Credential, Tenant scope, or execution control | Reject. |

### F4: Credential separation

| Case | Required result |
|---|---|
| Exact operation needs one exact CredentialRevision for one resource/action | A current contracted CredentialGrant may be issued. |
| CredentialRef exists but no grant exists | Reject use. |
| Grant purpose, operation, Binding, resource, action, lineage, version, or revocation watermark drifts | Reject and require a new decision. |
| Provider reports that a secret worked previously | Treat as observation only; it grants no current use. |
| Two resolutions race for the final permitted use | At most one reservation and material release succeeds. |
| Material-release state is unknown | Keep the reservation unavailable; do not re-resolve by inference. |
| Long-lived plaintext appears in model Context, log, telemetry, Audit payload, or persistent Sandbox state | Reject the design and treat the exposure as a security failure. |
| Adapter resolves a protected Ref within an exact current grant | It may enforce that one operation but gains no grant-minting authority. |

### F5: cross-slice non-authority

| Case | Required result |
|---|---|
| Admission is `admitted` | It does not imply capacity, dispatch, execution success, usage, data access, or maturity. |
| Approval is `granted` | It does not imply operation authorization, Credential use, or execution transition. |
| CredentialGrant is current | It does not imply capability eligibility, operation success, or safe content. |
| BP04 reconciles a reservation or Credential delivery observation | It supplies an accepted reliability input only; it cannot rewrite BP03 decisions. |
| A later BP03R1-R3 predicate is absent or unknown | Its dependent operation fails closed; this document does not fabricate it. |

### F6: original provisioning and first target trust

| Original provisioning scenario | Required boundary result |
|---|---|
| Existing canonical service-principal actor and independent current identity/governance roots; exact authorized first proposal and lawful source inputs; absence comparison succeeds | BP03 may commit only its own target trust/read policy and obligations; later A/B reads still meet all original predicates. |
| Exact successor proposal authorized through independently current prior governance, with matching predecessor | One successor may commit; the replacement root does not authorize its own rotation. |
| Only a provider credential, certificate subject or service label supplies the actor | No canonical actor or provisioning right follows; missing authentication remains unresolved. |
| Same external selector but another ClientApplication, parent or source-owner scope | Reject cross-lineage/source substitution; equal labels or Digests do not merge authority. |
| Actor authenticates but lacks current provisioning permission | Deny under complete policy or remain unresolved if policy is unavailable; never create trust from identity alone. |
| Provisioning must first read its OAD through the target binding it is creating | Reject the circular route; a lawful prior original governance path is required. |
| No independently established prior Lineage/authentication or governance root exists | Unresolved; no first-user, installer or empty-root exception is implied. |
| Repository ownership, a self-signed root, PID, local path or Blueprint acceptance is offered as provisioning authorization | Reject the authority substitution. |
| Governance inputs are valid but original source/material currentness is missing or self-reported | No positive provisioning or current read; the source owner retains that proof. |
| BP03 changes a Lineage mapping or another owner's fact while installing trust | Reject the wrong writer/hidden cross-owner transaction. |
| Purpose, representation, destination, environment, request or original disclosure is missing/widened | No wildcard or implicit applicability; no positive provisioning/disclosure. |
| Same idempotency identity carries a different provisioning payload | Conflict; no second result or current binding. |
| Two first proposals compete for the same authority key under expected absence | At most one current claim; the losing proposal cannot retarget or self-authorize. |
| Actor, source, material or policy is revoked/changed after preparation and before commit | Commit-time revalidation stops positive application; historical preparation remains only history. |
| An exact old provisioning retry follows a later restriction or revocation | Historical result only; no restoration of current trust/read permission. |
| Provisioning committed earlier but an A/B disclosure prerequisite is now invalid | No new disclosure; a receipt or historical binding cannot replace current predicates. |
| A certificate, storage root or provisioning request claims a new Kernel type/actor branch | No admission; the existing actor alternatives and admission categories remain unchanged. |
| Candidate Digest validation or Repository/PR review is offered as acceptance, real source authentication or C3 completion | Reject the maturity substitution; missing original inputs remain missing. |
