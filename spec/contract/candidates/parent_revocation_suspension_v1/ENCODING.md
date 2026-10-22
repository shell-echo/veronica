# Internal finite encoding

The [README](README.md) and [plan](../../../../plans/CT98_RESOURCE_REVOCATION_PROTECTIVE_SUSPENSION.md)
state the complete scope and limits. This is a synthetic private candidate format.

The `ct98.parent-revocation-suspension.v1` proof identity uses admitted JCS over
the complete bounded witness and BP01 predicate body. The witness commits the
whole native request digest, versioned input lock, eleven fixed primitive source
components, original activated fencing/ownership/current parent, and actual native
revoked Resource decision and current negative proof. Those components are the
seven original CT96 bootstrap components, Workspace seed, complete Resource
bootstrap, CT97 input lock and complete ordered outer history. They reconstruct
all producers and caches; no original owned non-JSON tuple-key cache is projected
as primitive Contract data. Native shape/ref/digest checks and full owned-state
seals are separate and remain mandatory.

Protection is a new BP01 predicate projection of governed revocation. It is not
BP03 business authorization, a Lease ref, an old_owner_fenced proof, a result cut,
a source bundle or a physical execution-owner claim. Its protected source prefix
is immutable after handoff; only the detached original native CT58 current owner
accepts the closed protection transitions. The historical prefix is not a second
current writer. Original handling/source_cuts predicates remain protected inputs.

Native A alone records successor/proof/decision/witness provenance. Native B keeps
its full disposition in the original owner and ordered wrapper history, with no
mapping. Duplicate raw events reject reconstruction; exact live retry is historical
and produces no fresh current grant. Missing history reconstructs only that shorter
prefix and cannot resolve a missing successor. Resume, physical fencing and full
observation require independently governed successor work.

The CT106 read-only fencing provenance report is derived on demand from this
same current owner and its fully validated source. It binds the committed A
identity/predecessor/current parent to the existing activation, logical ownership
and Resource anchor; Resource binding and source-basis digests cover the actual
native configuration and complete journal. Exact native check_use rejection codes
are observations of this bounded oracle, not physical write-barrier receipts.
All descendants come from the original native ancestry traversal, sorted by id.
No report is accepted as restore input or persisted in an extra seal segment.
Original78-segment/32MiB and primitive bounds remain; the detached report itself
must fit the original per-document bound. Unknown physical fencing/write coverage,
complete Lease collection and checkpoint source cuts remain unresolved. No
old_owner_fenced predicate or confirm-suspend transition is produced.

The CT107 scoped dispatch-denial receipt is derived by the same owner on demand.
Its exact ownership claim names the current parent ref, BP01 ownership generation
and original fencing anchor. These remain distinct from the Resource holder and
Lease generation/token. The native CT33 guard and CT32 consumer bind the Resource
subject and exact payload plus scope/actor/Capability/profile/Provider/configuration/
purpose, the fresh command, all independent guards and complete consumer journal.
Only a native semantic predicate-denied outcome with unchanged complete consumer
state is reportable. A stale/malformed input or unrelated guard failure is not
converted into a successful denial receipt. No source or native staging is skipped.

The receipt's evidence_digest uses the existing bounded JCS journal digest over
the complete receipt body excluding that digest field. It is an integrity binding
of a private protected construction observation, not an authentication signature,
BP04 fact/decision, physical barrier proof or restore input. No receipt is stored;
repeat reads/denials recompute against the same actual sources. Original owned
segments, histories, budgets and transitions remain unchanged. Other write gates,
whole-owner cessation, physical assignment, full Lease sets and checkpoint source
cuts remain unresolved; no old_owner_fenced predicate is issued.

The CT108 knowledge observation uses the same ownership/native-consumer boundary
for `observe` and `reconcile`. Unlike fresh begin denial, an accepted knowledge
command changes the supplied native CT32 journal, not the BP01 source. Its version
is ct108.owner-bound-dispatch-knowledge.v1; status is knowledge-recorded or
knowledge-replayed. native_result is the exact committed command result, knowledge
is the actual current native knowledge, replayed distinguishes historical retry,
and consumer_successor binds the resulting config/complete-history basis.
consumer_basis continues to bind the state before the call. No native_rejection
field is present for this successful native knowledge consumption. All common
ownership/source/scope/command/guard/unknown/grant fields and the complete-body
evidence digest remain mandatory. The native configuration and attempts do not
change; history adds one event or none on exact replay. Native errors propagate,
and errors after native commit never roll that separate owner's transaction back.
No receipt is durable, authoritative restore input or evidence of revoked
eligibility returning. All physical and whole-owner unknowns remain.

CT109 extends the existing resolver only when `dispatch={config, history}` is
provided. Original native per-config/per-command validation and journal/fact/
attempt/observation bounds apply; no new aggregate raw limit or cached head is used.
The last committed knowledge command must carry exactly the current Resource's
derived Lease guard. Its historical request time is part of that source-cut check,
not a new permission or action. Neither native dispatch nor apply is called.

The original resolver report gains dispatch_knowledge with version
ct109.revoked-dispatch-knowledge-cut.v1, status knowledge-observed,
no_dispatch_command=true, consumer_basis, write_scope, current knowledge,
the last committed lease_guard and last_command operation/identity/command_digest/
envelope_digest. It has no native_result. One outer evidence_digest commits the
complete joined body excluding itself; output is detached and primitively bounded.
The report is not restore input or a full Run bundle/projection. A valid earlier
native prefix is a separately named cut, not proof of absent later events or
global currentness. All original unknowns, unresolved dimensions and grants remain;
no state, semantic owner, journal, cache or completion/fencing predicate is added.

CT110 strengthens that same dispatch-present resolver without changing its report
shape/version or adding a per-command index. Reconstruct one disposable actual
CT33 anchored owner from the validated CT98 Resource prefix. In journal order,
validate each complete Lease guard exactly once using actual dispatch_guard and
its real request/revision/config/proof: earlier generations select anchored or
revoked cut, while the last knowledge command must select current revoked cut.
Other generations or any full guard mismatch fail closed. Native CT32 still
checks causal history, generation monotonicity and same-generation token; old
positive observe/reconcile prefixes are preserved. Complete history digest and
the two exact Resource proofs already bind all these comparisons. This is only
source-cut compatibility, not authentication of the producer, actual dispatch,
physical execution/permission or cross-owner time order relative to revocation.
No complete effects set, old_owner_fenced or suspension completion follows.

CT111 extracts the same complete-history comparison into a single private Model
helper. resolve enables its last-current requirement. Live observe/reconcile call
it after ownership/provenance validation and before current Resource.dispatch,
allowing a legitimate old-positive prefix tail. The new envelope still receives
unchanged native current-proof/CAS/evidence/idempotency checks. Historical replay
cannot bypass an incompatible prefix. Rejection emits no command/event/attempt
and mutates no input/source/native state; a separate native commit preceding an
error is preserved and compatible exact retry remains idempotent. No new report
field/version/index, owner/cache/journal/state field or limit is introduced.

begin remains only the existing scoped current-Lease rejection. Its history basis
is an integrity digest, not certification that the old journal matches Resource
sources. CT111's full-prefix admission claim covers knowledge operations only.
Source compatibility authenticates neither producer nor physical/temporal behavior;
all unresolved fencing/whole-write/Lease/effects/checkpoint/completion limits stay.

CT112 adds one denial-only `fenced_workspace_merge` method, without changing any
existing construction, journal, transition, resolver or dispatch receipt. Its
actual native Workspace type and complete owned state must match this source;
the existing CT92/96 merge-request binding and the produced fork target define
the selected profile. All original CT07 predicates, coverage, idempotency and CAS
are evaluated by actual native apply on a disposable complete source-owner copy.
The actual consumer is never applied. A conflict or unrelated failure emits no
protective-denial receipt, and a claimed merged result without a native successor
and replay also fails. Schema objects are not consumer state or grant authority;
the trial uses the validated source's original native schema.

The detached `ct112.owner-bound-workspace-denial.v1` receipt commits exact logical
owner/activation/Resource provenance, produced Workspace head, request source/
contribution/result cut/policy/lineage/actor/purpose, complete seed/fork basis,
command/envelope digests and a counterfactual native-result digest. It records
`write-denied`, `parent-suspending`, `workspace_applied=False`, all original
no-grants/null old_owner_fenced proof and unresolved Workspace-write-Lease binding.
No ephemeral trial successor is published as a current Workspace fact. The body
digest uses the unchanged admitted encoding and bounds; no extra owner, state,
journal, cache, version compatibility wrapper, dependency or limit is introduced.
The Resource intent is not widened to merge, construction lineage is not physical
assignment, and this receipt does not certify BP04 complete fencing or suspension.

CT113 optionally admits exactly `{config, history, proof}` as `workspace_lease`.
One private helper derives `ct113.workspace-merge-use.v1`: `operation=workspace.merge`,
the verified owner claim and activation, produced head with complete seed/fork
digests, and complete command/envelope digests. The expected CT33 config copies
every original protected Resource field except subject/payload_digest. Subject
is the native reference for that intent under the exact identity
`ct113:workspace-merge:` plus its journal Digest; payload_digest is the intent's
native Digest. This is a new bounded config slot, never expansion of CT97 intent.

Input is bounded before native reconstruction under the explicit32MiB whole-input
limit with native tuple counting; list/tuple histories are equivalent, while
native config/proof/event JSON schemas and primitive limits remain unchanged.
The complete journal has its
native plan/activate prefix, at most32 commands and all unchanged native limits.
The actual CT33 owner checks its current proof and bounded positive-use predicate;
only semantic `lease-not-positive` qualifies a negative observation. Stale/changed
proofs, positive-use effect uncertainty, unrelated native failures or unexpected
results cannot produce a receipt. The native current proof's holder must equal
the original activation's declared holder; this does not assign a physical writer.

The resulting `ct113.workspace-lease-cut-denial.v1` body adds `workspace_lease`
with version `ct113.supplied-workspace-lease-cut.v1`, `status=scope-compatible`,
derived intent, native binding/proof/config-history source_basis and
`native_check={accepted, reason, result}`. Positive result is the actual native
check_use response; current negative has reason `lease-not-positive` and null
result. `currentness=supplied-journal-only`, authoritative Workspace assignment
false and physical assignment null are explicit. All previous unresolved items,
including workspace_write_lease_binding, remain. The complete receipt digest
covers this addition; all original no-grants, protective refusal and unapplied
actual Workspace fields remain. No new persisted state, owner, journal or cache.
The no-keyword branch retains the original CT112 receipt exactly.
