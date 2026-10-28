# Authorization Control and Credential Boundary

## Scope and authority

This document is a normative member of
`veronica-blueprint-kernel-v1-revision-0029`. It defines only the first BP03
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
