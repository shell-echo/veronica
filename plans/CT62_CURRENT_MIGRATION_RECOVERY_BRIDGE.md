# CT62 Current Provider migration to BP01 recovery bridge

## Status and phases

`accepted / current-migration-recovery-bridge-closed`. Independently indexed before Contract writes. Owner
has authorized implementation, validation, necessary independent review and local
commits; push requires fresh authorization. Main owns core design and integration.

1. Lock actual interfaces, accepted authority and finite mappings (complete).
2. Implement explicit CT34 to CT07 current recovery bridge and adverse fixtures (complete).
3. Verify current/no-Git bytes, unchanged upstream regressions, independent exact
   candidate reviews, then close locally (complete).

## Scope and non-goals

Add `recovery_bridge_v1`, an unissued read-only finite composition for one protected
CT07 suspended execution/checkpoint and one actual CT34 source-to-target migration.
Use the actual CT34 Model, its complete reconstruction, latest recovery_input and
current route guards, then actual CT07 validate/recovery. Require current positive
native guards, latest complete observation cut and exact reconciled success.

Keep native Provider/configuration, Resource Lease/generation/token references
intact. Derive domain-separated CT07 binding/lease/fencing references committing
complete native inputs; never relabel a reference or manufacture an owner decision.
A derived CT07 migration row commits its full native decision, current guards,
head and observation cut in its identity and retains a separately inspectable
binding. Recompute it at each read. An exact expected cut is a stale-read check,
not an authority or durable currentness proof.

This profile fixes one same-Principal actor/purpose and unchanged checkpoint
Context/History/Workspace references. Map the native CT02 identity tuples to exact
CT07 lineage/actor commitments. Bind native operation/resource/Artifact and scope
into the checkpoint association. Native source-cut commits the full Context
closure; recovery-input commits the full checkpoint/suspended closure, including
plan/step/effect knowledge. Current BP01 database/proof projections are protected
premises; check all native CT07 predicates without generating permit decisions.
Pending effects remain pending. Every real grant/state-change flag stays false.

No CT06 continuation claim, execution transition, provider-less/non-migration
recovery, changed checkpoint cuts, CT33 migration/handoff producer integration,
real authentication, persistence, concurrency, migration, transport, service call,
new dependency/tool/Blueprint, feasibility rerun, full Contract, Gate or Application.
The existing CT07/CT34/CT56 entry points are not automatically upgraded. CT33 owns
handoff and Lease/fencing; CT34 still consumes its explicitly protected premise.

## Applicable authority and implementation inputs

Sole architecture is accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, record `aa65ed48-1462-4711-990a-7f85ee1ee00a`, record
Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member02 recovery/checkpoint and closed resume semantics, ADR-BP01-007-R1 and
009-R1; member08 Provider convergence/migration, ADR-BP04-005-R1 and resource
lifecycle owner boundaries; member00 lineage, member01 authority/currentness/writer
exclusions, member04 authorization, member06 handling and member11 permission for
Contract encoding. Complete accepted-package verification binds all members/ADRs.
Root AGENTS, STATUS/index, CT07/34/61 plans and CT56 gaps locate current work.
Exact CT07/34 implementation/schema/launchers and their original transitive runtime
inputs are pinned reuse sources, never architecture authority.

## Reuse, ownership and write allowlist

Reuse admitted JSON Schema/JCS/strict JSON, unittest, actual CT34 and CT07 models.
Database/workflow/transport frameworks cannot supply these missing domain bindings;
this finite pure adapter needs no new package or infrastructure. Only the mapping
and current-cut comparison are custom. Protected input authenticity/completeness
and serial source ownership remain explicit. Two independent nonwriter reviewers
inspect exact committed candidates; no recursive delegation.

Main is sole writer for `spec/contract/candidates/recovery_bridge_v1/`,
`plans/CT62_CURRENT_MIGRATION_RECOVERY_BRIDGE.md`,
`plans/contract_foundation/CT62_REVIEW.md`, `plans/README.md`, `STATUS.md`, and
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`. Exclusively owned scratch:
`plans/contract_foundation/.checks/ct62-*`. Preserve every other tracked byte.

## Verification

Prove complete native begin/observe/reconcile to actual CT07 recovery. Cover
unknown/failed/late/conflicting migrations, source/target dual-fence refusal,
stale decision/expected head/guard/cut, negative guards/backpressure, wrong scope/
actor/purpose, operation/resource/Artifact/checkpoint associations, forged alias,
wrong generation/token/Lease, incomplete closure, corrupted native state, replay,
detached results, source-change windows and unchanged source state. Exercise every CT07 required predicate,
current suspended/source references, pending effects and plan/step preservation.
Reject conflicting or multiply-current assertions for each exact CT07 issuer/role/request;
the older primitive proof checker alone does not discharge this current-cut boundary.
Run same tests/core fixtures current and no-Git with the separately admitted original
tool root; no environment copy. Run unchanged CT34 and CT07 regressions. Check r27,
admitted tools, runtime pins, before/after input hashes, path/symlink safety, syntax,
local links and git diff --check. Manual Python starts use -I -S -B.

## Stops, rollback, deviations and remaining risks

Stop affected work for authority/mapping gaps, scope/input/tool drift, invalid
admission, unexplained workspace changes, unclosed review or unapproved effects.
Update plan before material input/scope changes. Keep reviewable diff; corrections
and rollback use new explicit commits, never reset/history rewrite. Remove only
owned scratch after commands/reviewers end. No initial deviation.

This bridge proves serial fixture consumption only. BP01 continuation/unique claim,
CT33 migration handoff, live BP03 producers/current revocation, complete native
source authenticity, physical durability/global fencing, broader owner composition,
full Contract and Application remain open; no fixed project step count is asserted.


## Independent review correction

Initial security/reliability review was 0/0/0; semantic review found one P2:
Context/History/Workspace used the original CT07 same-Tenant check without the
same-Principal restriction declared by this profile. Three actual native migration
and fresh proof repros confirmed it. Require complete mapped lineage equality for
each non-null selected current container, preserving original source provenance
and protected read predicates. No upstream input or scope is changed. Dedicated
regressions, corrected current/no-Git validation and exact correction reviews have
closed the finding.


## Final verification and successor

All three phases are complete; this slice has **0 remaining items**. Current and
no-Git isolated copies each passed **31 tests and 18 core fixture methods**
(overlapping assertions, not additive). All four commands exited successfully.
Unchanged CT34/CT07 regressions passed **38/78 tests**. The 1,524 original protected
tracked files remain unchanged; nine new runtime files and all 1,538 no-Git export
files matched before/after execution. Accepted r27, separately admitted tools,
510 reuse pins, symlink-free paths, six Python files' syntax, local links and Git
whitespace checks passed. Final closeout changes only five ProjectControl documents,
without changing reviewed executable or authority inputs.

Initial semantic P2 is reproduced and closed in one concentrated correction.
Final exact-candidate security/reliability and semantic nonwriter reviews each
returned **P1/P2/P3 = 0/0/0**. The semantic reviewer additionally passed the focused
cross-Principal test (one method, three subscenarios); neither reviewer claimed to
run the whole suite. See [review](contract_foundation/CT62_REVIEW.md). All commands
and reviewers ended; owned scratch is removed at closeout. Local commits, no push.

Next independently plan the actual CT33→CT34 migration handoff/Lease/fencing
producer seam before claiming physical owner composition or BP01 continuation.
CT06 continuation/unique claim, changed-cut and other recovery profiles, remaining
owner composition, complete Contract and Application remain independent work.
