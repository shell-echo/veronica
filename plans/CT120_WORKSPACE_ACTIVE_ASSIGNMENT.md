# CT120 Workspace active assignment consumption

## Status and ownership

`accepted / workspace-active-assignment-closed`. Main owns requirements, architecture, runtime,
Schema, launcher, integration and reports. The delegated writer completed only
the new tests and stopped; main inspected all changes. Two uninvolved reviewers
independently reviewed the same exact committed source candidate; no child
delegation. Committed source acceptance/validation/review are separate from
authorized push and actual ref
equality. Execution baseline is temporarily locked in visible task context.

## Authority and audited reach

Root AGENTS, STATUS, plan index, CT119 plan/component, CT118 pending owner and
CT56 gap register apply. Exact accepted authority is
veronica-blueprint-kernel-v1-revision-0028, Digest
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba;
authority veronica-repository-owner; record247ced43-ce08-470b-953f-957b022ede7d;
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1 govern the acyclic
pending -> allocation -> active graph and per-owner currentness. Original
CT117/118/119 and CT06/07 explicit r27 locks remain implementation inputs;
none replaces accepted r28 or automatically upgrades a prior entry point.

CT119 produces a real scoped allocation/Lease/holder Binding, but no BP01 active
successor. CT118 replays exactly create/activate and requires initial Run
revision2/ownership1; it cannot supply a later current eligibility cut by adding
events to that fixed prefix. CT06 can actually produce a running progress revision
with the same ownership, waiting/restricted states and a resumed new ownership.
CT07 can actually replay a changed head and validate a fresh complete read.
An old pending source, positive Lease or matching Worker label alone cannot
replace these independent checks. No actual protected merge endpoint is present.

## Scope and invariants

Add private unissued workspace_active_v1, inheriting the existing CT118 pending
Model. One instance owns its same assignment/current, claims, full Context
journal and publication. Preserve all original producers byte-for-byte; do not
copy their state machines, add a second assignment writer, introduce a live BP04
registry or form a source-hash cycle. This explicit new profile is not an old
private-input compatibility wrapper.

Inputs contain original seven primitive pending sources, full Context journal
of pending plus at most one active event, exact full BP04 claim/plan/allocate
journal and a separate complete bounded current context. The current context is
exactly execution tail0..4, same-target Workspace merge tail0..1, and one complete
fresh native read. Prefixes must canonically match the original sources. Every
new event must actually apply through its original owner; duplicates, denied or
unresolved events, fabricated current/record/receipts or another scope reject.
The tails are complete only relative to these protected serial fixture inputs;
omitted history is not a global currentness or authentication proof.

At activate, reconstruct the real CT119 BP04 owner using this exact pending
event and full three-event source. Resolve its owned current, Lease and holder
Binding. Require the selected key, planned predecessor, pending ref, immutable
bounds/full merge, Resource/holder/policy, Binding, Lease generation/token and
positive state all agree. Only the owning source selects these references; an
independent config journal or supplied positive output cannot choose them.

Reconstruct original CT07 Workspace owner, apply at most one actual same-target
merge successor, and independently validate the complete fresh read. Its entire
Workspace records/current view must match the actual owner, with exact scope,
actor, lineage and purpose. The actual target head must still equal pending's
expected head. A genuinely changed head with a valid fresh read rejects active;
read validation never writes the source Workspace or executes the assigned merge.

Reconstruct CT06 from original create/activate plus0..4 actual root-only events.
Require exact actor/ordered full lineage in every tail request. Invoke its actual
can-work predicate, then require an open WorkOrder, one root/no descendants,
running/no-wait/null-outcome Run, same ownership and purpose/initial fork cut.
Current refs must come from that actual final snapshot. Allow same-ownership
running progress revision3 while retaining the assignment's immutable originating
revision2. Reject waiting/suspending/suspended/ready/stopping/closed, restricted
WorkOrder, actual resumed ownership2, wrong sources or changed cut. This is a
finite root profile, not general tree eligibility or physical executor identity.

Require a distinct independently protected current BP03 active authorization
bound to the complete active command/key and all original/allocation/current
source commitments. Pending/allocation/holder/native authorization cannot replace
it. It authorizes this Context transition, not the later operation/work/use.
Unknown/denied/foreign/rehashed mismatches reject before a transaction.

Under exact current pending CAS, commit one generation-two active assignment
with the same record identity and revision2, previous pending, identical bounds/
merge/source cuts, exact allocation/Lease/Binding refs, actual current execution
refs/read provenance, input/source locks, idempotency and unsent publication in
one Context step. No BP04 or Execution source state is changed. Technical
lease_allocated/holder_bound and prospective writer_assigned/active_assignment
are true; operation authorization, work/use admission, Workspace write/actual
merge, physical writer/fence, global currentness and maturity grants remain false.
BP04's recorded orphan obligation is preserved until separate convergence; failed
activation cannot undo its allocation, and successful local active does not
silently reconcile the other owner.

Exact retry validates all current protected inputs, then returns detached
historical knowledge without a new revision/intent or fresh use grant. Changed
payload, cross-operation idempotency or a second activation contend at the same
key/current. Pending replay remains historical after active. Full two-event
Context restoration actually replays the producers; reject partial, duplicate,
reordered or output-seeded journals. Before/after-commit simulated faults retain
pending/committed active and the source BP04 obligation. All public views are
detached; typed byte seals include all inherited/new state and bounded segments.

## Alternatives, limits and validation

Reuse CT118 assignment owner and transaction pattern, CT119 scoped allocation,
CT06 reducer/can-work and CT07 full read/native primitives, original Schema/JCS/
ref tooling and independently admitted offline runtime. Directly editing the
preceding locked producer to import its consumer creates a hash cycle; CT33's
config journal lacks this authority; new generic storage/workflow/identity
frameworks cannot supply it. No package/service/dependency or generic validator
is introduced, and no old state machine is copied.

Preflight exact shape/count then each raw segment under unchanged native64KiB/
depth/node/string limits before copies or reconstruction: seven original sources,
one pending, one allocation, one read, at most four Execution and one Workspace
tail, maximum15 segments. Prefix/journal events and other fields retain separate
native bounds; no aggregate-source budget expansion. Define invariants and run
an actual positive chain with running progress/current revision3 and a failed/
fault scenario before broader validation.

Run full new-profile tests current and in a scoped no-Git source/Blueprint export
with the original admitted tools. Cover exact actual allocation/Lease/Binding
consumption, same-key/CAS, fresh head/read proof/database failures, real changed
head, actual current Run progress versus stale phase/new ownership/restricted WO,
full bounds and independent authorization, missing/unknown inputs, historical
replay, two-event restoration, both faults/orphan retention, constructor/output
detachment, raw15-segment limits and typed state/cache drift. No positive native
mocks. Reuse old CT11922/22, CT11822/22 and CT11735/35 current/no-Git evidence
only after exact unchanged source/tool comparison; run targeted native regressions
where needed without claiming fresh old full suites.

Check scope/paths/syntax/links/pins, accepted r28/native r27/tool guards,
git diff --check and exact-candidate git show --check. Freeze seven component
files before final tests and dual review; only five reports close afterward.
Main checks original goals, all changes/assertions, actual child/launcher/
coordinator exits and both reviews. Evidence follows tested bytes; rerun affected
checks only for a concrete change/risk, not metadata/context changes alone.

## Whitelist, stops and rollback

Write only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT120_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md;
spec/contract/candidates/workspace_active_v1/{run.py,pins.py,validate_active.py,
README.md,ENCODING.md,schemas/active.schema.json,tests/test_active.py}; and owned
untracked plans/contract_foundation/.checks/ct120-20261022*/. Main owns all except
tests explicitly handed to the delegated writer. Preserve all prior scratch,
other Contract/Blueprint/locks, tools/dependencies, AGENTS/config/credentials.

Stop affected work for authority/input drift, second writer, source-hash cycle,
missing actual native positive chain, parallel assignment/lifecycle key, cached
running or synthetic source accepted as current, omitted history treated as
global proof, rights/physical/maturity promotion, invalid evidence or open required
finding. Update plan before material input/scope/verification changes. Preserve
reviewable diff; rollback by new explicit commit/indexed slice, never history
rewrite, unrelated cleanup or user-work reversal.

## Non-goals, deviations, risks and successor

No descendants/general current tree, assignment revoke/reuse/consume, BP04
renew/drain/revoke/reconciliation, new BP03 producer, work/use admission, actual
merge/endpoint authentication/fence, physical Run attribution, global source
authentication/latestness, cross-owner atomicity, durable concurrency/transport,
complete Lease/effects/checkpoint/pause or higher Contract/Application/Gate/
production maturity. Complete protected raw histories and independent current
decisions remain explicit serial fixture premises. No scope deviation.
Next Execution Authority must issue fresh one-use work admission against the
exact active assignment/command and current WorkOrder/Run restrictions; BP04
use admission and protected effect-boundary enforcement remain separate steps.

## Results

The committed seven-file source is accepted within the stated finite profile.
Main inspected all runtime/Schema/launcher/test changes and the final combined
state. Full new-profile current and no-Git runs passed22/22 each, including
actual child/launcher/coordinator exit0. The original admitted tool closure and
accepted r28/native r27 guards passed before/after. Seven source files remained
frozen;35 upstream pins and80 exported files matched. Paths, syntax, links,
unique22 methods, git diff --check and exact-candidate git show --check passed.

The early actual chain proved same assignment active revision2, origin Run2/
current progress3/ownership1, real waiting and changed-head/native-valid-read
rejection, precommit atomicity, historical retries, restoration and unchanged BP04 obligation.
The full suite additionally proved actual restricted/closed states, resumed
ownership2, fresh proof/view/bounds/authorization failures, same-key CAS,
detachment, complete journals and bounded15-segment/typed integrity behavior.
The first semantic review found one P2: native historical A/applied did not imply
a new tail event. Actual duplicate progress reproduced it before correction.
Each source application now must advance its same native owner current; three
real repeated tail/prefix cases reject while the running progress case succeeds.
The required finding is closed on the corrected exact source.
Fresh original CT06 targeted regressions passed3/3; their runtime and upstream
inputs remain unchanged. Original CT11735/35, CT11822/22 and CT11922/22
current/no-Git evidence is reused only for exactly unchanged seven-file source
and original tool scopes; no fresh old full suites are claimed.

Independent authority/security/reliability and semantic/architecture reviews of
the exact committed source each closed with P1/P2/P3=0/0/0 and zero writes.
Implementation/source-review remaining0, no scope deviation. Only these five
reports close afterward; source/evidence reuse is subject to exact final report
review. Source acceptance and actual authorized push/ref equality remain separate
task evidence; this does not issue a Contract or imply higher maturity.
