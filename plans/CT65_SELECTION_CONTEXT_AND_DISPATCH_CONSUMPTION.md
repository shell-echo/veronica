# CT65 selection consumption by Context and dispatch

## Status and phases

`in_progress / final-combination-validation`. Indexed before Contract writes.
Main owns requirements, architecture, core implementation, integration and acceptance.
Implementation, verification, necessary independent reviews and local commits are
authorized; push requires fresh authorization.

1. Lock actual CT42 selection/Offering/Provider, CT07 Context and CT32 dispatch
   interfaces, source correspondence and causal ordering before dependent writes (complete).
2. Implement and verify the finite owner-to-consumer profile (implementation complete;
   final verification pending), especially current
   qualification, independent permissions and preserved prior effect knowledge.
3. Validate the final current/no-Git combination, applicable native regressions,
   independent exact candidate reviews and local closeout.

## Scope

Explicit finite composition of actual CT42 selection and current Offering/CT40
Provider inputs with BP01 target-specific Context evaluation/consumption and
actual CT32 dispatch-attempt metadata. Select a single authenticated Principal,
one complete Context source cut and semantic operation/payload, and a bounded
declared model-offering universe with two distinct target bindings. Lock the
exact Port/Profile, configuration, representation, role, capacity/unit and
source relationships. No implicit target, source truncation, synthetic selection
permit or historical successful receipt substitutes for current qualification.

BP02 alone selects/reselects; BP01 independently checks and commits its Context
application; BP04 alone writes dispatch attempts/dispositions/reconciliation.
Selection commits survive later Context/dispatch refusal. Context must be
re-evaluated for the current selected target rather than inherited from another
target/window. Pre-selection Context feasibility and post-selection Context
consumption are distinct; their correspondence must avoid a selection/Context
hash or temporal cycle. New side-effect attempts require independent current
BP03 authorization/safety/handling and BP04 Lease/fencing, not a selection grant.
Protected inputs remain explicit where this slice does not join their producers.

Derive the reselection effect boundary from actual complete CT32 journals, not
caller state labels. Preserve every prior attempt and late observation across
target changes and negative/no-match selections. Known-not-dispatched is not
permission. External idempotency or safe retry on one target is not automatically
proof of no effects for switching targets. Possible, conflicting or unknown
effects block unsafe fallback until an owner-issued, exactly scoped successor
supports it. Historical receipts grant no new Context/attempt; same identity with
changed payload conflicts across the applicable shared owner namespace.

The versioned profile is `ct65.model-context-dispatch-v1`. Original CT07 source,
cut, precedence and full-retention entry allocations are independent protected
inputs; their complete Principal lineage and current closure must match the actual
CT42 scope. The CT42 context-source-cut projection commits this pre-selection
material plus the semantic operation/payload association, never a future selection
or target Context. Capacity measurement/quality remain independent BP01 inputs;
the finite encoding maps the exact capacity-unit ref to a domain-separated unit
string and checks the supplied measured/allocated bounds without inferring tokens.

After a real selected decision, explicitly project model-offering/provider-binding
to CT07 offering/binding refs and provider-operation/provider-configuration to CT32
invocation/configuration refs. Every projection commits its full original association,
including output representation, model role, usage dimensions, exact surface and
configuration; none relabels an original ref. The physical serialization adapter is
outside this profile: CT32 uses the same canonical semantic payload and its exact
Digest for both registered targets; Context/attempt references retain the causal
association. Context target limit is the selected model maximum, representation
is the exact selected required input, and capacity_required equals allocation sum.
No omissions or automatic source transformation are permitted.

The native CT42 and CT40 `input-authority` role aliases use different candidate
Digests at the same kind/id/revision. They are local protected-owner encodings,
not a shared cross-candidate authority registry. Retain both unchanged; their own
native guard validators check exact authority bytes in their respective domains.
The composite reference-rebinding ledger excludes only that local alias kind;
all actual source, target, predicate and newly projected references remain bound.
This explicit namespace correspondence does not grant authority by label or
normalize the two local authority references into one platform fact.

The BP01 wrapper owns a Context application/current-head/publication journal and
commits only after actual CT07 validation with unique current predicate closure.
Its immutable proposal version advances after exact source/target correspondence
and independent predicate-chain verification, including valid negative/conflicting
decisions; only successful application changes the applied head/publication.
Rejected unqualified claims remain in the command journal but do not become
authoritative reference bindings. On dispatch refusal, only fully verified guard
references may advance the observed proof ledger; arbitrary request/cut/evidence
claims cannot prevent later valid observation of an existing attempt.
Context reference binding, on both A and qualified B, includes only the exact
canonical source/target/request and verified proof references. Unreferenced
predicate rows are not issuer facts merely because the surrounding proposal was
qualified; unrelated current or historical rows cannot reserve a future fact slot.
Only its target-selection predicate is bound to actual CT42; other native BP01 and
BP03 predicates remain protected, fresh inputs. Current CT32 final authorization
guards retain all applicable grant/policy/credential/accounting obligations as
protected BP03 projections; this slice does not fabricate or waive those facts.

A single serial composite journal retains actual Offering, Selection, each CT40
Provider and both fixed CT32 target owners. New events change one semantic owner:
offering/selection/provider native commands, protected source snapshot observation,
BP01 Context application, or CT32 command. Initial selection history may contain
policy only; selection use must pass the guarded entry. Native begin also has only
one guarded entry and a shared operation-scoped idempotency ledger across targets.
Observe/reconcile retain independently committed late facts even when new use is
blocked. Complete current provider/offering/policy and all dispatch journal cuts
must match a selection qualification; any changed native source needs a fresh
explicit selection and Context, not a receipt or cached status.

The effect projection covers the full retained target registry. No attempts, or
all current outcomes not_dispatched/failed, can support known-not-dispatched; if
the latter includes an exact current governed reconciliation, it can support the
strict reconciled-no-effect projection. Dispatched/possibly-dispatched, unknown,
same-target retry guarantees and expired current proof cannot support cross-target
fallback. A late observation recomputes native outcome and invalidates the old cut.
For valid observed Context denial/conflict, the current selection's Context remains
disqualified; a fresh separately issued selection/request needs its independent
current predicates. Native dispatch denial is retained for that exact target in
this finite profile. Source snapshots preserve all observed records; source/current
change irreversibly disqualifies the fixed source profile. Wider requalification
requires an independently selected profile. Original segment bounds remain intact;
at most two fixed target owners and 24 new composite events/4 MiB are admitted.

## Non-goals

No Blueprint, original candidate, tools/dependency/environment, AGENTS or agent
configuration changes; no feasibility rerun, new SDK/framework selection,
Credential release, real Provider send/model execution, physical reconciliation,
distributed durability/global fencing, formal positive admission or public
compatibility. No general routing/Context pruning engine, unrelated recovery
profiles, complete Contract, Gate or Application. Existing entry points are not
automatically upgraded. Actual transport/source authenticity and complete external
owner knowledge remain premises, never inferred from transcript replay.

## Applicable authority and implementation inputs

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, record `aa65ed48-1462-4711-990a-7f85ee1ee00a`, record
Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member09 governed decisions/Offerings/deterministic selection and effective
ADR-BP02R3-002-R1; member02 Context Engineering/target changes and execution
non-grants; member03 exact Port/Profile/Provider/configuration identities;
member08 dispatch knowledge, effects, immutable current discipline and effective
ADR-BP04-003-R1; member00 lineage/canonical rules, member01 sole fact writers,
member04 current authorization/handling and member11 encoding. Verify the whole
accepted package. Root AGENTS, STATUS/index and CT56 gaps govern repository scope.
Actual pinned CT42/CT40/CT07/CT32 implementations, schemas, tests and launchers are
reuse inputs, not additional architecture authority; CT64 is a completed adjacent
profile, not a required recovery prerequisite.

## Alternatives, ownership and allowlist

Reuse the admitted JSON Schema/JCS/strict JSON/unittest and original domain
reducers. Generic routers/workflow/storage can supply eventual infrastructure but
cannot determine Veronica target compatibility, Context authority, current
operation permissions or cross-target effect safety. No new dependency is needed;
custom code is limited to the explicitly mapped finite consumer seams and owner
bookkeeping, with original guards and bounds retained.
Main owns core code, launcher, pins, candidate docs and ProjectControl. A scoped
implementation_agent may own only the new candidate tests/fixtures after the API
is fixed; main will not write those files concurrently. Interface assessment is read-only;
two independent nonwriter reviewers inspect exact candidate commits. No child
delegation or concurrent writers on shared assets.

Write only this plan, `plans/README.md`, `STATUS.md`,
`plans/contract_foundation/CT65_REVIEW.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`, and
`spec/contract/candidates/selection_consumption_v1/`. Task-owned scratch is
`plans/contract_foundation/.checks/ct65-*`. Preserve all other tracked bytes.

## Verification

Prove a complete actual selection -> target-specific Context -> CT32 attempt
chain, and a safe explicit reselection with fresh Context/permissions. Exercise
no-match/unresolved/current negative inputs, revoked offerings/providers/policy,
wrong binding/configuration/Port/Profile/actor/scope/operation/payload/cut,
representation/unit/capacity mismatches and no silent omission. Verify that
heterogeneous target capacity/output requirements are carried into a fresh Context
and exact dispatch association. The positive fixture retains the one actual native
Port/Profile surface; changing a dispatch Port/Profile is separately rejected, not
presented as positive qualification of a new public surface. An incompatible new
input representation must not silently transform the fixed original source.
Verify that current
negative and late effect knowledge cannot be erased by old positive input, a new
target, an intermediate negative selection, owned journal/state truncation or
receipt replay. Constructors reject injected initial selections/attempt histories
and duplicate persisted commands. A separately supplied self-consistent old full
snapshot is not authenticated currentness: complete fresh serial-owner journals
remain a protected source premise, not an anti-rollback service. Cover
possibly-dispatched/response loss/conflicting outcomes,
safe-action scope versus no-effect scope, fresh permissions, CAS/atomic failure,
application-window races, changed idempotency payload and detached state/results.
Also verify negative Context -> same-selection refusal -> fresh independent
selection/Context application with a new immutable version, and malformed or
substituted refused input followed by a legitimate Context/late observation.
Exercise unrelated current/historical predicate rows on A and qualified B: they
must not bind unused identities or prevent the next independent valid Context.
Run final identical tests/core fixtures current and no-Git with the separately
admitted original tool root, no environment copy; run applicable unchanged CT42,
CT07 and CT32 regressions plus selected CT40 checks as justified by the mapping.
Check full r27, pins/tools, protected bytes, actual nonsymlink paths, syntax, local
links, allowlist and git diff --check. Manual Python uses -I -S -B. Necessary
independent security/reliability and semantic findings must close before acceptance.
Component evidence is not complete Contract conformance or physical execution.

## Stops, rollback, deviations and remaining risks

Stop affected writes on an authority/correspondence or causal-order gap, scope/
input/lock drift, invalid admission, unverifiable currentness, unclosed findings,
unexpected workspace changes or unapproved effects. Update this plan before a
material scope/input/validation change. Preserve a reviewable diff. Corrections
use new explicit local commits or an indexed successor, never reset/history
rewrite. Clean only owned scratch after all relevant commands/reviewers end.
Read-only assessment identified the type and causal correspondences above; main
locked them before Contract writes. No Blueprint meaning changed. Verification
is pending. Initial independent review identified a P2 composition-coverage gap
(heterogeneous target representation/capacity and exact association substitution)
and a P3 missing managed-selection-guard rejection gap. Acceptance is held while
these are corrected and the final identical combination is rerun/reviewed.
The corrections now have final independent security/reliability and semantic
reviews of 0/0/0 each; the complete current/no-Git validation is still running.
The complete run then exposed managed eligibility revision reuse after a valid
dispatch B: BP04 had not advanced its native guard head, but the composite already
retained the immutable proof. The projection must retain its own validated issued
head even on B, and independent test oracle revisions must advance separately.
Acceptance remains held for that correction, affected full validation and new
exact candidate reviews; refusals must not be weakened to make tests pass.
The focused dispatch-denial and governed-reconciliation tests now pass. Further
actual-flow diagnosis exposed Context version reuse after a valid negative B:
the immutable proposal was retained while the counter advanced only on A. Exact
qualified proposals must reserve versions independently of application success.
The same correction must keep rejected unqualified references out of the fact
binding ledger, while retaining valid negative facts and late effect knowledge.
Acceptance remains held for these reliability corrections and final verification.
Physical authentication,
source/effect completeness, durability/concurrency, other routing/Context/dispatch
profiles, complete Contract and Application remain open, without a fixed overall
step count.
