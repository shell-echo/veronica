# Data, Conversation, Memory, and Deletion Governance

This member defines the BP03R2 semantic boundary for data classification,
purpose-specific handling, consent and privacy access, retention and deletion,
redaction, and export. It governs decisions about information; it does not
define execution state, storage topology, a Contract schema, or physical
reliability.

## Authority allocation

The following logical authorities are distinct even when one implementation
component hosts them. Each has its own immutable identity, idempotency
namespace, current-policy watermark, reason, successor chain, and transaction
boundary:

- The Data Classification Authority issues `DataClassificationDecision`.
- The Data Handling Authority issues `DataHandlingDecision`.
- The BusinessApplication writes original `ConsentSourceRevision` facts.
- The Consent Projection Authority issues verified `ConsentStatusSnapshot`.
- The Privacy Access Authority issues `PrivacyPolicyRevision`,
  `PrivacyBasisDecision`, `ConversationPrivacyAccessDecision`, and
  `MemoryPrivacyUseDecision`.
- The Data Lifecycle Authority issues `DataRetentionDecision`,
  `DataHoldDecision`, `SemanticDeletionDecision`, and
  `DeletionCompletionDecision`.
- The Export Governance Authority issues redaction/projection plans and
  `ExportEligibilityDecision`.

BP01 remains the authority for Conversation and Memory execution state, source
cuts, and state transitions. BP02 remains the authority for Artifact and
content transformation facts. BP03 remains the authority for final
`OperationAuthorizationDecision`, Credential, and accounting decisions. BP04
may execute and reconcile accepted decisions but cannot change their meaning or
become a semantic writer.

## Classification and handling

`DataClassRef` is a governed-open identity resolved by an accepted class
registry. It is not an output disposition such as full, redacted, metadata-only,
or forbidden. An unknown class, unmapped combination, classifier drift, or
missing registry entry is `unresolved` and is never treated as an allowed
extension.

The Data Classification Authority issues an immutable
`DataClassificationDecision` bound to the exact logical data/content identity
or immutable source cut, product and Tenant lineage, owner, provenance,
representation, current classifier policy/revision, and class-registry
revision. It also binds the complete canonical evidence sequence. Each evidence
item identifies its issuer and authority, identity, revision, Digest, subject,
source, and representation. The decision declares coverage dimensions, the
canonical `DataClassRef` output sequence, reason, idempotency identity, payload
Digest, and expected-current predecessor; first issuance binds expected absence.
Its outcome is exactly `classified` or `unresolved`.

The bound classifier policy fixes a deterministic total order for evidence and
outputs. Evidence is unique by exact authority and identity; outputs are unique
by exact `DataClassRef`. Duplicate authority/identity, duplicate tuple or ref,
noncanonical reorder, or any issuer, subject, source, representation, identity,
revision, or Digest mismatch fails closed both when issuing and when consuming
the decision. A `classified` output is nonempty and every ref is known and
applicable in the bound registry. An `unresolved` output is empty. Missing,
stale, partial, conflicting, unknown, or non-current input supplies no allowed
classification.

Equal bytes, Digests, storage keys, Provider labels, and physical locations do
not merge scope, visibility, retention, lineage, or classification. A cached,
self-reported, or inferred label is not a classification decision.

The Data Handling Authority separately issues `DataHandlingDecision`. It binds
the exact actor, action, purpose, source, destination and environment; the
requested representation; policy and idempotency; expected-current predecessor;
current privacy, lifecycle, export, and applicable accepted content-safety
predicates; and, for every covered source and representation, the complete
canonical sequence of exact current `DataClassificationDecision` identities,
revisions, and bound outputs. Its outcome is exactly `allowed`, `denied`, or
`unresolved`; only an exact allowed representation may be consumed.

The bound handling policy supplies a deterministic total order for those
references. Duplicate, reordered, missing, stale, non-current, or mismatched
decision/output coverage, a purpose or lineage drift, or any bare/cached/
self-reported/inferred class label fails closed at issuance and consumption.
Every classification-dependent privacy, lifecycle, or export predicate binds
the same complete exact current classification sequence and outputs for every
source and representation. A predicate with a different revision, order,
output, or incomplete coverage is `unresolved`/denied and cannot produce an
allowed handling decision.

For ordinary data/projection reads and business operations, the authorization
direction is:

```text
classification/privacy/lifecycle/export/content-safety predicates
  -> DataHandlingDecision
  -> BP03 OperationAuthorizationDecision
  -> BP01/BP02/BP04 executor
```

Handling does not issue or replace final authorization. BP03 final authorization
may only consume and further restrict the exact current handling decision. A
privacy, lifecycle, or export predicate does not consume final authorization.
At the action boundary the executor revalidates both decisions and fails closed
on any drift. Passing classification, consent, visibility, authorization,
retention, content safety, or export eligibility never implies another predicate.

## Bounded OAD source-read Handling boundary

Member04 defines the independent governance root and two finite source-read
rules. They do not make control facts public or let Handling issue ordinary
operation authorization. A verifies only the closed BP03/Lineage/DHA/DCA control
objects for one exact OAD read, under independently current read policy and each
original owner's lawful disclosure constraints. A explicitly does not require
another Handling decision or OAD for that verification. Required control bindings
remain complete and verifiable; forbidden disclosure or missing lawful proof is
unresolved, not redaction of a required failure.

B requires the OAD's own exact current allowed Handling plus independent current
trust/read policy, authenticated reader and original disclosure admission, full
classification/original-predicate closure and BP03's own exact OAD consumability
proof at its cut. B explicitly requires no other OAD. The native OAD source is
not the projection it authorizes reading; one Handling cannot be substituted for
the other. These are the explicit narrow governance rules, not a general internal
read exemption or an alternative business authorization chain.

The complete current canonical classification identity/revision sequence, bound
outputs and evidence/coverage, applicable registry/classifier policy and original
privacy/lifecycle/export/content-safety proofs must remain matched. Every
classification-dependent predicate binds the same full sequence and outputs.
DHA currentness cannot stand in for DCA currentness or any other owner's current
input; no bare class label, opaque summary or incomplete predicate closure may
produce allowed Handling. Other source proofs need independent lawful paths;
A does not silently include their owners. Direct/indirect cycles or unavailable
independent proofs leave B unresolved.

For ordinary data/projection reads and business operations the direction above
remains mandatory. A/B do not mint grants or change an OAD outcome, and ordinary
read/effect eligibility cannot be smuggled through control verification. Each
ordinary operation consumer still revalidates its own Handling, final OAD and
applicable original inputs at the accepted boundary. A/B also revalidate their
respective independent current read predicates at actual disclosure; A acquires
no new Handling/OAD prerequisite and B acquires no second OAD. Drift between
control verification and payload release stops that release. Read-cut knowledge
is no transaction, one-use admission or fence. No extra OAD is added to initial WorkOrder/root
creation. Candidate integrity and this architecture text prove no real source,
read service, classification/currentness or formal acceptance.

## Consent, privacy, Conversation, and Memory

The BusinessApplication is the sole writer of original `ConsentSourceRevision`
facts and their status successors. A source binds the exact issuer, subject,
ClientApplication/Tenant/Principal lineage, purpose and action, data scope,
status, validity, supersession or withdrawal predecessor, idempotency identity,
and payload Digest. A user label, UI action, clock, Audit entry, or telemetry
observation cannot create a consent source fact.

The Consent Projection Authority only verifies and projects a source into an
immutable `ConsentStatusSnapshot`. The snapshot binds the exact source
identity, revision, and Digest; verified issuer; subject, purpose, and scope;
status; freshness; supersession/withdrawal watermark; verification result; and
expected-current predecessor. Missing, stale, conflicting, cross-lineage, or
unverifiable sources, two current successors, and last-write-wins recovery all
produce an unresolved projection. Veronica does not rewrite the original
source.

The Privacy Access Authority is the sole writer for `PrivacyPolicyRevision`,
`PrivacyBasisDecision`, `ConversationPrivacyAccessDecision`, and
`MemoryPrivacyUseDecision`. These are different facts with separate
identities, successor chains, and transactions.
A policy revision binds the exact Veronica issuer, accepted governing profile
identity and Digest, ClientApplication/Tenant scope, applicable subjects and
data classes, purpose/action, basis mapping, validity, supersession
predecessor, payload Digest, idempotency, and expected-current predecessor.
Missing, stale, conflicting, unknown, or multiply-current policy input fails
closed.

A basis decision binds exact basis identity and kind, subject, purpose/action,
scope, current policy revision, applicable source projection, validity, reason,
idempotency, and expected-current predecessor. Its outcome is exactly
`applicable`, `denied`, or `unresolved`. A consent basis consumes only the
current exact consent snapshot. A non-consent basis must name an accepted
profile source authority and projection; unknown issuer, kind, or mapping fails
closed. Consent is a possible policy input, not universal authorization and not
an automatic operation grant.

The Privacy Access Authority issues `ConversationPrivacyAccessDecision` for
Conversation read, append, branch, share, and revoke. Each immutable decision
has its own identity and payload Digest and binds the exact actor,
owner/subject, ClientApplication/Tenant/Principal lineage, scope, purpose,
source cut, current policy and basis decisions, applicable consent projection,
idempotency, and expected-current predecessor, or expected absence for initial
issuance. Its outcome is exactly `allowed`, `denied`, or `unresolved`; only the
unique current `allowed` successor is a positive privacy predicate. `denied`
and `unresolved` grant nothing. When classification applies, the decision binds
the same complete exact current classification sequence and outputs for every
source and representation. Same-Tenant membership, a participant label,
historical Context copies, or storage visibility do not grant access.
Cross-ClientApplication and cross-Tenant sharing fails closed; same-Tenant
cross-Principal access still needs an explicit current decision.

The Privacy Access Authority separately issues `MemoryPrivacyUseDecision` for
Memory store, retrieve, merge, cross-session reuse, and export. It has the same
closed `allowed`, `denied`, or `unresolved` outcome set, immutable identity and
payload Digest, exact actor, owner, lineage, scope, purpose, source-cut, policy,
basis, consent-when-applicable, classification-sequence, idempotency, and
expected-current-or-absence bindings. Only its unique current `allowed`
successor is positive; `denied`, `unresolved`, stale, conflicting, or
multiply-current decisions grant nothing. BP01 owns the Memory fact and
source-cut semantics; this member supplies privacy and handling predicates
only. Cross-scope retrieval and reuse fail closed unless an explicit current
decision binds both scopes and the exact destination. A withdrawal or
revocation narrows future consumption and triggers lifecycle evaluation; it
does not silently rewrite historical source cuts, Audit facts, or another
explicit lawful basis.

Share/revoke, retrieval/withdrawal, and source-cut creation races use
expected-current to permit one successor. A stale consumer, derived copy,
cache, index, or Context material cannot restore revoked visibility.

## Retention, hold, and deletion

`RetentionPolicyRevision`, `DataRetentionDecision`, `DataHoldDecision`,
deletion request, `SemanticDeletionDecision`, BP04 physical execution
observation, and `DeletionCompletionDecision` are distinct immutable facts. A
request, policy expiry, tombstone, object invisibility, one-store deletion, or
key-destroy observation alone never proves completion.

Each lifecycle decision has a distinct identity and payload Digest and binds
exact subject and data lineage, current policy and hold inputs, scope and source
cut, copy/projection coverage, reason, authority, idempotency, expected-current
predecessor or expected absence for initial issuance, and the same complete
exact current classification sequence and outputs for every covered source and
representation. The unique successor rule rejects stale, conflicting, or
multiply-current decisions. `DataRetentionDecision` has exactly
`retention-required`, `retention-not-required`, or `unresolved`;
`DataHoldDecision` has exactly `held`, `released`, or `unresolved`;
`SemanticDeletionDecision` has exactly `deletion-authorized`,
`deletion-denied`, or `unresolved`; and `DeletionCompletionDecision` has
exactly `completed`, `incomplete`, or `unresolved`. Only the exact current
outcome named for the corresponding consumption is positive.
`retention-not-required` and `released` never by themselves authorize
deletion. Unknown or partial input never becomes `released`,
`deletion-authorized`, or `completed`. Each decision names the minimum causal
fields that the exact policy permits to remain. Authoritative payload, Audit,
RuntimeRecording, Artifact bytes, cache/index/queue, backup, and derived
projections are evaluated as separate copies; deleting one layer never
represents deleting all layers.

No identity, Decision, Revision, or Digest is presumed permanently retained.
Retention is limited to the minimum causal history needed to preserve remaining
authoritative facts, prevent resurrection, or prove disposition, and only when
the exact policy permits it. Metadata, Digests, key material, and payloads can
all be sensitive and require their own classification and retention decision.

The Data Lifecycle Authority may issue the unique current `completed`
`DeletionCompletionDecision` only after BP04 proves exact copy and projection
coverage and the current `SemanticDeletionDecision` is
`deletion-authorized`. Partial or unknown coverage, an unreachable store,
ambiguous key scope, shared-key cryptographic erasure, recoverable backup, or
an unconverged restore watermark requires `incomplete` or `unresolved` and
never proves completion. A future
restore must replay the current tombstone/deletion disposition before data is
visible or consumable. Deletion preserves the referential and causal integrity
of facts that remain. A permitted tombstone, erased-field marker, or protected
proof reference cannot restore payload, widen visibility, or become a new
business or security authority.

## Redaction and export

Projection/redaction plan, BP02 transformation completion, export eligibility
decision, BP04 delivery attempt/receipt, and external consumption are separate
facts. BP02 remains the semantic transformation authority; BP03R2 never becomes
a second transformation writer.

The Export Governance Authority issues an immutable
`ExportEligibilityDecision` with its own identity and payload Digest, bound to
exact source cut, destination/recipient, purpose, fields and representation,
current privacy, retention, and content predicates, validated transformed
output when applicable, policy revision, expiry, idempotency, and
expected-current predecessor or expected absence for initial issuance. Its
outcome is exactly `eligible`, `denied`, or `unresolved`; only the unique
current `eligible` successor is a positive export predicate. `denied`,
`unresolved`, stale, conflicting, or multiply-current decisions authorize
nothing. For every source and representation it binds the same complete
canonical exact current classification sequence and outputs used by the
downstream handling decision. The handling and eligibility sequences and
outputs must match exactly.

An exporter, telemetry backend, Gateway, Adapter, or Provider only executes an
exact current `eligible` decision after Data Handling and BP03 final
authorization further restrict it. Export eligibility does not issue or
replace final authorization. Explicit current no-export or denial takes
precedence. Missing, stale, unknown,
partial, or conflicting mapping; incomplete redaction; secret or sensitive
field leakage; destination drift; backend schema expansion; payload-changing
retry; and policy revocation fail closed. Sampling, aggregation, hashing,
encryption, pseudonymization, and metadata-only output do not by themselves
prove anonymity, redaction, or exportability.

## Boundary and fixtures

These decisions are semantic inputs, not Contract conformance, privacy
compliance, security maturity, physical deletion proof, or production
readiness. Database, object-store, cache, search, queue, backup, KMS, DLP,
telemetry, policy-engine, IAM, and deployment choices remain open for later
accepted design. Unknown policy mappings and unavailable evidence are always
unresolved rather than permissive defaults.

The minimum conformance fixtures for a later Contract include duplicate or
reordered evidence, issuer/subject/source/representation/Digest mismatch,
classification output cardinality, stale current decisions, bare labels,
purpose or lineage drift, consent withdrawal, cross-lineage sharing, same-
Tenant implicit access, share/revoke race, source-cut drift, hold/deletion race,
partial deletion, shared-key erasure, backup restore, projection resurrection,
secret or metadata leakage, no-export bypass, destination drift, and unknown
profile or class mappings. Every negative fixture must fail closed at issuance,
consumption, and action execution boundaries.
