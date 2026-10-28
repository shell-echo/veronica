# CT64 BP01 continuation claim and current recovery consumption

## Status and phases

`accepted / bp01-continuation-recovery-consumption-closed`. Indexed before Contract writes. Main
owns requirements, architecture, core implementation, integration and acceptance.
Implementation, validation, necessary independent reviews and local commits are
authorized; push requires fresh owner authorization.

1. Verify actual CT06/CT58 checkpoint/resume and CT63/CT62/CT07 recovery interfaces;
   lock the exact finite source mapping and authority before dependent writes (complete).
2. Implement actual current recovery consumption and the unique BP01 continuation
   claim in the original execution owner transaction; verify failure invariants (complete).
3. Validate the final current/no-Git combination, applicable native regressions,
   independent exact candidate reviews and local closeout (complete).

All three phases complete; this slice has **0 remaining items**. Current/no-Git
each pass **26 tests and 12 overlapping core fixture methods**; all four isolated
entry commands exit successfully. Unchanged CT06/CT58/CT62/CT63 regressions pass
**41/30/31/29** tests. Initial independent security review's one P1 cross-entry
idempotency defect was reproduced and fixed; the associated audit namespace risk
was also corrected with cross-entry regressions;
final security/reliability and semantic reviews each report **0/0/0**. Main checked
the critical call chain and assertions, protected bytes, paths, syntax, links,
allowlist and whitespace. The 1,546 original protected tracked files are unchanged;
9 runtime files and 1,560 no-Git export files remain unchanged across execution.
See [review](contract_foundation/CT64_REVIEW.md). Locally committed; not pushed.

Next independently plan CT42 selection consumption at the BP01 Context re-selection
and CT32 dispatch boundaries. Other recovery profiles, complete Contract and
Application remain open; this slice does not close those obligations.

## Scope

One explicitly selected finite migration-recovery profile: actual CT63 resource
Lease/fencing/handoff and CT34 current migration feed CT62/CT07 recovery checking,
then actual CT58 current authorization and CT06 resume. Bind the exact WorkOrder,
AgentRun, preceding suspending revision, suspended revision and native checkpoint,
lineage/actor/purpose, source cuts, plan/step/effect knowledge and old/new ownership
and resource fences. Use the actual CT06 checkpoint-use claim, fresh execution
ownership generation, successor/current slot and publication in one BP01 A path.
No caller current head or synthetic permit substitutes for any selected owner.

Current Context/History/Workspace and required CT07 predicates remain checked;
Resource/Provider changes must invalidate unconsumed recovery qualifications.
Unknown/failed migration, missing/corrupt sources, stale execution or authorization,
changed cuts and unresolved prior commit knowledge cannot allocate a continuation.
Pending effects remain explicitly pending and are never resent or inferred resolved.
An unconsumed wait is retained and resumes to waiting; otherwise resume to ready.
Exact historical replay returns only the already recorded disposition/successor,
including after later adverse inputs; it grants no new continuation. A checkpoint
cannot be consumed twice under a new identity. Separate upstream owner facts and
committed Approval uses survive a failed BP01 application. Audit does not turn B
into A. Read/application windows must recheck applicable upstream current cuts.

The locked mapping uses a closed, domain-separated native cut record committing
only independently existing CT07 source records/current slots and selected Context,
History/Workspace/effects/plan/step/provider-checkpoint fields, plus the exact CT63
source use/fence. Native confirm-suspend stores this cut reference, not its content.
Exclude derived execution/checkpoint/migration and future CT34 source_cut/recovery_
input from the cut to avoid cycles. Retained authentic sources and the complete
BP04 effects watermark remain premises; the native side-effect sentinel cannot
prove an empty effects set. Require a non-null Context and owned native old fencing.

From the actual CT58-owned CT06 journal derive the preceding suspending Run and
current suspended Run, their native checkpoint and the WorkOrder revision compared
by confirm-suspend. CT07 execution projections share one stable slot and use the
native revisions. Their identity commits the complete native association, with a
separate checkpoint projection. Recompute this association and full source closure
at each fresh use. Then compute CT62 source_cut/recovery_input before configuring
the CT63 migration. No predicted or independently labelled execution fact is used.
Confirm-suspend's old_owner_fenced remains a separately protected BP04 prerequisite;
it is not falsely derived from the later CT63 migration.

One composite serial journal retains actual CT58 and CT63 owners. Each event updates
only one semantic owner or observes a protected source snapshot. New source snapshots
must preserve already observed record bytes; any changed cut/current assertion
irreversibly disqualifies this fixed-checkpoint profile rather than resurrecting the
old cut. Non-resume transitions continue through CT58; resume only through the new
guarded seam. Denied/unresolved resume dispositions and their audits remain BP01
bookkeeping under the same WorkOrder key, never a second claim writer. Historical
disposition lookup precedes current qualification checks and cannot change state.
The ordinary CT58 and guarded resume entries must share one WorkOrder-scoped
idempotency/payload check and audit identity check, including early recovery B
that never entered CT58. Distinct decision/proof refs cannot evade that check.
Valid observed negative/conflicting current CT07 predicates also disqualify this
fixed profile; omission or an old positive cannot erase that knowledge. Requalification
under changed protected inputs requires a separately selected current profile.
Limits: original owner bounds, at most 24 new composite events/4 MiB, one selected native
checkpoint; larger recovery cycles require a distinct checkpoint/profile and plan.

## Non-goals

No changed Blueprint, original candidate mutation, BP03 issuance replacement,
BP02 Binding creation, arbitrary recovery profiles/changed checkpoint cuts,
physical dispatch/cleanup/migration, timeout-driven resume, real authentication,
distributed transaction/durability/global fencing, new dependency/tool/environment,
feasibility rerun, remote write, full Contract, Gate or Application. This is a
Contract candidate; execution metadata application is not a real worker dispatch.
Independent handling/safety/accounting/Capability and protected provenance inputs
remain premises unless this plan explicitly joins their actual producers.

## Applicable authority and implementation inputs

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, record `aa65ed48-1462-4711-990a-7f85ee1ee00a`, record
Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member02 recovery and complete resume/serialization/A-B-C/wait/ancestor rules,
effective ADR-BP01-007-R1/009-R1; member00 identity/lineage, member01 immutable/current
facts and writer/transaction ownership, member04 current authorization/control,
member08 Resource Lifecycle/Lease/fencing/Provider migration (ADR-BP04-004/005-R1),
member06 lawful handling and member11 encoding. Verify the full accepted package.
Root AGENTS, STATUS/index, CT58/62/63 plans and CT56 gaps locate this slice.
Exact actual CT06/CT58/CT07/CT63/CT62 implementations, schemas, launchers and their
transitive pins are reuse inputs, not architecture authority.

## Alternatives, ownership and allowlist

Reuse the admitted JSON Schema/JCS/strict JSON/unittest and actual owner reducers.
A workflow engine/database cannot define the missing exact domain correspondence
or turn a current read into a BP01 claim; adding one is unnecessary for this finite
oracle. Custom code must be limited to the versioned source mapping and guarded
consumer seam. No new dependency or environment is selected.
Main is sole writer. A scoped implementation_agent may assess interfaces read-only;
two independent nonwriter reviewers inspect exact candidate commits. No recursive
delegation or multiple writers for a shared file.

Write only this plan, `plans/README.md`, `STATUS.md`,
`plans/contract_foundation/CT64_REVIEW.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`, and
`spec/contract/candidates/execution_recovery_v1/`. Task-owned scratch is
`plans/contract_foundation/.checks/ct64-*`. Preserve all other tracked bytes.

## Verification

First prove the complete actual owner chain and before/after-claim failures.
Cover ready/waiting restore, pending effects, no duplicate claim/successor/generation,
historical A/B/C replay and changed identity/payload; wrong source/ref/Digest/lineage/
actor/target/purpose/cuts/checkpoint/old-new fence; current negative authorization,
Approval/control drift, ancestor/WorkOrder reductions, resource/Provider cut changes,
corruption/incomplete journals, unknown effects/migration and read/application races.
Verify upstream commits and Approval use survive BP01 B, while checkpoint-use and
publication stay absent until A. Test subsequent recovery needs a distinct checkpoint.
Run same final tests/core fixtures current and no-Git using the separately admitted
original tool root, no environment copy; unchanged CT06/CT58/CT63/CT62 applicable
regressions. Verify pins/r27/tools, protected bytes, actual paths/symlinks, Python
syntax, local links, allowlist and git diff --check. Manual Python uses -I -S -B.
Necessary independent security/reliability and semantic findings must close before
acceptance; component counts cannot be added into full Contract conformance.

## Stops, rollback, deviations and remaining risks

Stop affected writes for authority/mapping gaps, unverifiable currentness, scope/
input/tool drift, invalid admission, unexplained workspace change, unclosed review
or unapproved effects. Update this plan before material changes. Preserve reviewable
diff; correction/rollback uses explicit new local commits, never reset/history
rewrite. Clean only owned scratch after commands and reviewers end.
Interface assessment required the explicit non-circular source mapping above;
it is locked before Contract writes. No Blueprint meaning changed. Live source authenticity,
durability/concurrency/global fencing, other recovery/selection/dispatch profiles,
complete Contract and Application remain open; no fixed overall step count.
