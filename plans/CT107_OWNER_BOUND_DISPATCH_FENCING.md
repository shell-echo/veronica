# CT107 Ownership-bound native dispatch fencing evidence

## Status, phases and ownership

`accepted / owner-bound-dispatch-fencing-closed`. The repository owner authorizes
audit, this independently bounded implementation, verification, independent dual
review, commits, push and final local/remote equality on the current branch.
Execution baseline is locked in visible task context. Phases: audit/plan;
implementation/verification; independent review/delivery. Principal owns design,
runtime, launcher, pins, reports and final acceptance. The test writer owns only
parent_revocation_suspension_v1/tests/test_suspension.py. Two uninvolved reviewers
inspect the same exact committed source candidate read-only. No historical
private-format compatibility is required for this undeployed project.

## Authority and reachable gap

Sole architecture authority is accepted veronica-blueprint-kernel-v1-revision-0027,
Digest sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord
aa65ed48-1462-4711-990a-7f85ee1ee00a, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
The full accepted member/ADR package applies: member01 writer exclusion and
single-owner transactions, member02 ownership versus Lease generation and
confirm-suspend, member08 bounded Lease/operation fencing, ADR-BP04-004-R1 and
ADR-BP01-007-R1. Root AGENTS, STATUS, plan index, CT56 gap register and CT106
provide repository scope. Actual inputs are CT98/106, CT97, native CT33 Resource
and CT32 dispatch, original CT58/06 and exact transitive locks. The unchanged
protective_intent_v1 is the sole direct downstream source-lock consumer.

CT106 resolves a genuine current suspending parent, its logical ownership and
activation/Resource anchor, current revoke and two native check_use denials.
It has no actual specific write-consumer observation. Native CT33 already binds
its subject and payload Digest plus scope/actor/Capability/profile/Provider/
configuration/purpose to CT32 and supplies an exact current generation/token
Lease guard. CT32 applies all five guards, CAS, time, retry and attempt checks.
The missing finite edge is joining this real consumer denial to the exact BP01
ownership and bounded technical intent rather than treating check_use alone as
write-boundary evidence.

CT63 Resource handoff/migration only proves single-slot source retirement and
target fencing; it contains no BP01 ownership or complete write-boundary set.
No current producer proves physical Run executor identity, full write coverage,
complete Lease collection or exact checkpoint source cut. This slice cannot
invent that producer, accept a caller's complete/fenced flag or issue a satisfied
old_owner_fenced predicate. Physical fencing and suspended remain unavailable.

## Scope and invariants

Add fenced_dispatch(identity, ownership, consumer, envelope) to the existing
CT98 Model. It derives the already validated CT106 provenance and requires an
exact ownership claim {parent, ownership, fencing} matching its current parent
ref, logical generation and original activation anchor. No ownership generation
is inferred from Resource generation, Worker holder, attempt or process identity.

Require the actual pinned native CT32 Model, a fresh begin request for the exact
platform technical operation and payload governed by the Resource intent, and
the four other independent guards allowed. Native CT33 dispatch must validate
the exact supplied current revoked Resource guard and all original native
subject/payload/scope bindings, then call the real CT32 apply. Only its semantic
predicate-denied rejection is eligible for a bounded scoped denial receipt;
other errors or unexpected success cannot produce one. Compare the complete
consumer snapshot before/after rejection: no native attempt, record, fence cache,
guard cache, receipt or journal change is permitted. Prior possibly dispatched
knowledge, when present, is preserved, not erased or declared absent.

The detached receipt commits the exact ownership, protection identity, activation,
Resource provenance, full native write binding, complete consumer config/history
source basis, command/envelope digests, exact negative Lease guard and observed
native rejection. Its status is scope-denied, it grants nothing, contains no
old_owner_fenced proof, and retains all CT106 unresolved dimensions. It is an
on-demand protected construction observation, not a committed BP04 decision,
physical write-barrier acknowledgement, client projection or proof of whole-owner
cessation. Successful isolated native pre-revoke control is only Lease/dispatch
oracle conformance; it grants no BP01 execution or real external effect.

No new Model, wrapper candidate, journal, stored receipt, index, cache, dependency
or source shortcut. Existing transitions, CT106 resolver, owned fields and bounds
remain unchanged. Reuse native schemas, validators and transactional staging;
the new request arguments and detached receipt use existing primitive limits.
Retain78 complete CT98 segments/32MiB and19 downstream segments/16MiB. Update only
the downstream's exact CT98 source pins; old private bootstraps intentionally
invalidate rather than receiving a compatibility path.

## Alternatives and verification

Reuse admitted native CT33-to-CT32 dispatch plus unittest/JCS/Schema tooling.
A new fencing service/Schema/state machine duplicates the current guarded
consumer without supplying physical observations. Custom checking of a token
cannot replace native CAS, time, payload and independent guards. A generic
protected success flag would manufacture the missing physical producer. The
finite adapter adds only the explicit logical-ownership attribution and scoped
observation of a real native denial; no new framework/package is needed.

Keep all10 existing CT98 methods and add exactly two meaningful methods. Verify
an actual positive native pre-revoke Resource/dispatch control with protected
independent guards, then actual current revoked native gate denial, exact receipt
binding, both native calls, no consumer/source changes, preserved prior attempt
knowledge, detached output and deterministic repeated read/denial. Test missing/B
identity, wrong parent/generation/anchor, foreign operation/payload/scope/actor/
Provider/configuration/purpose, stale positive Lease guard, malformed/stale CAS or
expired/denied independent guard, duplicate command identity, corrupted ownership
or consumer state, unexpected native acceptance/rejection/exception; no receipt
may follow an unrelated failure. Sentinels are negative-only; no fabricated source
positive is acceptable. Restore the real complete CT98 raw journal and repeat the
same native denial/receipt, not a caller-supplied report or cache.

Run the two new methods and the existing complete-rebuild/resolve/corrupt-journal
method fresh on current and no-Git trees (three each). Pre-existing CT98 methods'
AST/unchanged source semantics are checked; CT106's other9 methods retain their
original scope, not a fresh full12 claim. This read-only API does not change
state transitions or existing restore paths; current tests cover new locks,
genuine source, native gate and restoration. Run the downstream genuine lifecycle
method fresh on each tree (one each) because its source pins changed; do not claim
a new full20 run or repeat unrelated CT30/07/native suites. No broader tests unless
new changes/failures or unresolved concerns justify them.

Check git diff --check, paths, links, Python AST, exact pins and frozen source.
Use the admitted isolated Python3.13.16 Darwin arm64, offline accepted Blueprint
and tool checks. Record commands/results/tested state/environment in owned scratch.
Actual native child/parent/coordinator exits must all be known; elapsed time or
partial output is not a pass. Two independent reviewers assess the exact source
candidate. Principal verifies source/assertions/logs and all review conditions.
Only the five closing reports may change after source freeze. Commit closing
reports, nonforce push/fetch, verify HEAD/origin/FETCH_HEAD equality, ahead/behind
0/0, tracked/index clean and all owned commands/writers ended.

## Whitelist, stops, rollback and risks

Writes only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/{CT107_REVIEW.md,CT56_COMPOSITION_GAPS.md},
spec/contract/candidates/parent_revocation_suspension_v1/{validate_suspension.py,
run.py,tests/test_suspension.py,README.md,ENCODING.md},
spec/contract/candidates/protective_intent_v1/pins.py and owned
plans/contract_foundation/.checks/ct107-20261021*/. Principal and test writer have
exclusive files; reviewers only read and no subagents create further subagents.
Preserve prior scratch, all upstream code/fixtures, Blueprint, AGENTS, tools,
configuration and credentials. No external action beyond authorized Git delivery.

Stop affected work on authority/input drift, unknown consumer, changed original
behavior/bounds, bypassed native validation, any mutated consumer despite denial,
invalid genuine evidence, physical/whole-owner overclaim or unclosed required
finding. Material scope/input/verification changes require plan amendment first.
Preserve reviewable diffs; rollback uses an explicit new commit/indexed slice,
never shared-history rewriting or user cleanup.

No confirm-suspend/checkpoint/resume, physical producer, generic write fencing,
Workspace or other write gate, full Lease/source set, durable denial receipt,
authentication, transport, persistence/concurrency, full Run/global latestness,
Application/issued Contract/Gate or production qualification. This evidence covers
only the exact native technical dispatch consumer in a protected serial prefix.

## Verified current result and deviations

All three phases are complete; no item remains within this finite scope.
The same existing CT98 owner now joins its exact CT106 parent ref/ownership/
activation fencing anchor to the actual native CT33-to-CT32 gate. Both native
methods are called; the current revoked Resource supplies the exact negative
Lease guard and the other four independent guards must allow. Only the actual
semantic predicate-denied result plus complete unchanged native consumer state
can produce a detached bounded scope-denied observation. Complete native consumer
config/history, write binding, Resource/ownership provenance, request/envelope,
guard and rejection are committed by its evidence digest. No receipt is stored.

Fresh current/no-Git selected CT98 each passed3/3 in 1470.108s/1467.939s: actual
pre-revoke native positive control; current native denial with exact ownership/
write scope; preserved prior possibly dispatched attempt, guard/fence caches,
records and journal; deterministic detached output; full raw source/consumer
reconstruction; wrong identity/owner/binding/guards/CAS/clock/replay; corrupt and
fault-mutated state; unexpected native success/error; original complete raw
rebuild/resolve and corrupt journal paths. All original10 test methods/helpers
and all pre-existing runtime functions retain their original AST/bytes.
This is not a fresh full12 run. CT106's other9 methods retain prior-scope evidence.

Fresh downstream genuine lifecycle each passed1/1 current/no-Git in 548.272s/
548.104s. Actual source reconstruction once, native commit/publish/ack/receive/
consume and reauthorized read passed under updated exact source pins. Its
runtime, launcher and all20 tests are unchanged; no new downstream full20 run is
claimed. Actual native children, launcher parents and coordinators all exited0.

Two uninvolved independent exact-source reviews each reported P1/P2/P3=0/0/0,
with no required finding or post-review source repair. Principal checked all
assertions/native calls, actual logs/exits, unchanged functions, source/pins,
frozen nonreport bytes and the five closing reports. Paths/links/Python AST and
git diff --check passed. Original78 complete CT98 segments/32MiB and19 downstream
segments/16MiB remain unchanged, with no added owned fields or stored receipt.

No architecture, authority or scope expansion occurred. All guards outside this
explicit native current-source gate retain their previous protected-premise scope.
The isolated positive control grants no BP01 permission or real external effect.
The receipt authenticates nothing, is no persisted BP04 fact/decision or physical
barrier proof, and cannot restore state or become old_owner_fenced. Physical
executor mapping, all-write-boundary coverage, complete Lease collection,
checkpoint source cut, suspended/resume and full Run/global latestness remain
unresolved. Any next evidence consumer must retain these distinctions and obtain
its independently governed source/verification boundary before declaring complete
owner fencing or pause completion.
