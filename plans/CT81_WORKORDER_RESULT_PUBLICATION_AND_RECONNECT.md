# CT81 actual root-result close, publication and WorkOrder reconnect

## Status and phases

`accepted / result-close-observation-closed`. Principal owns all writes. This plan is
indexed before Contract changes. The native probe replayed actual CT78 required
nonempty result production/root close/fresh consume, applied its native WorkOrder
close, committed the exact CT79 projection through CT30 and obtained a final
consumer receipt/watermark. The missing edge is the atomic close/outbox and guarded
reconnect composition; no existing entry supplies it.

1. Inspect current gaps, accepted authority and actual reachability (complete).
2. Implement the finite source/consumer/read composition (complete).
3. Verify identical current/no-Git bytes and original regressions; obtain two
   uninvolved exact-candidate read-only reviews, then finite local acceptance and
   local commits (complete). No push. These are slice phases, not whole-project steps.

All three phases are complete; this finite slice has zero remaining actions.
Both uninvolved reviews of the same exact candidate returned P1/P2/P3 0/0/0 and
agreed to finite local acceptance. No finding remains open. All validation and
review commands ended; implementation and acceptance are locally committed.

## Scope and authority inputs

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
The existing launcher verifies the complete standalone package and admitted tools.
Read member02 immutable criteria, separate states, terminal propagation, exact
source/tree comparison and reauthorized client snapshot/events; member01 sole
writers and local transaction/read-model rules; member08 source/outbox and final
consumer receipt/watermark, scoped ordering and replay. Member00 lineage/reference,
member04 independent authorization, member06 purpose-specific handling and
member11 maturity boundaries also apply. Effective ADR-BP01-008-R1/009-R1 and
ADR-BP04-001-R1 supply the corresponding decisions.

Exact unchanged implementation inputs are CT78/77/43/06 actual result propagation,
CT79 projection/schema/reconnect verifier, CT61 compact publication commitments and
CT30 transactions. They are implementation inputs, never architecture authority.
Select one same-Principal existing WorkOrder/root, no child, with closed root and
one required nonempty final result. Bootstrap replays complete native CT78 history
and requires its current workorder witness: closing WorkOrder, closed root, actual
post-root fresh consume and immutable criteria. No caller snapshot/seal is imported.
Earlier source facts are the explicit protected baseline, not retroactively
published. This new profile publishes only the subsequent WorkOrder close.

One outer finite model owns the composition journal. The actual CT78 model remains
the only execution/result writer; CT30 keeps its distinct source/publication/inbox/
consumer roles. Preview constructs proposed material on a detached model, grants
nothing and commits nothing. A successful original `apply_workorder` and exactly
one matching CT30 source commit are staged together; a native B disposition needs
no publication. Source fact/transaction, route/actor/scope, whole projection,
compact canonical Digest/length, expected source head and idempotency all bind.
Invalid/missing publication leaves both uncommitted. Closed root is never rewritten.

Later CT43 source observations use the original CT78 producer and retain negative
knowledge. A pre-close conflict blocks closure; a late post-close conflict cannot
rewrite the terminal outcome or grant future result use. Reading the terminal
WorkOrder is observation of that committed fact, not current Artifact/content
eligibility, disputed-result consumption or a statement that every source remains
positive. Reconnect uses current protected CT07/79 predicates and a cut binding the
current native WorkOrder, CT81 inputs, source journal and delivery receipt/events.

Reuse original CT79 WorkOrder progress records, schema, predicate ordering/conflict
checks and reconnect/reconcile validator. Only CT30 final consumer commit appends
the event and receipt/watermark. Publish/ack/attempt alone leaves a delivery gap;
even gap replies require every original current read predicate. Recheck integrity
and the cut after reading. Return only the original authorized WorkOrder/progress
surface; result witness, Artifact bytes and native Run fields are not added.

## Alternatives, ownership and bounds

Reuse CT78/79/30 and admitted JSON/JCS/unittest. Separate successful calls cannot
prove atomic source/outbox; bootstrapping an unrelated closed CT61 model would lose
the actual result writer/transaction. A workflow/broker/database supplies no missing
domain association and is unnecessary in this finite in-memory fixture. No new
package/service/SDK, environment, dependency or protocol selection is introduced.

All original component limits and proofs/history remain. The outer journal is
explicitly limited to 64 events and 16 MiB, each event bounded by the original CT77
2-MiB structural/JSON primitive plus each native CT30 envelope bound. Retained
typed state is also checked with the original bounded traversal, not a flattened
native 64-KiB document. The compact publication content stays at the original
4096-byte bound. No limit increase or capacity guarantee is authorized.

Principal whitelist: this plan, `plans/README.md`, `STATUS.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`plans/contract_foundation/CT81_REVIEW.md`,
`spec/contract/candidates/result_observation_v1/`, exclusively owned scratch
`plans/contract_foundation/.checks/ct81-*`. Principal is sole writer; both uninvolved
reviewers are read-only and receive the same exact committed candidate, with no
recursive delegation. No changes to older candidates, Blueprint, AGENTS, config,
credentials, tools, dependency/lock or environment.

## Validation and non-goals

Manual Python uses `-I -S -B`; reuse/verify existing admitted Darwin arm64 tools,
no setup/install/copy. Prove the full actual source/root/fresh-consume/WorkOrder
close -> atomic outbox -> final receipt/event -> original guarded reconnect chain.
Cover success/failed/cancelled outcome preservation, independent close predicates,
pre/post-close source conflict, binding/lineage/actor/result/projection substitutions,
missing publication, native source/inbox guards, publication-only gaps, stale read
proofs, denied/unknown predicates even in gaps, event/cursor completeness, duplicate
and conflicting retries, before/after source and consumer commit failures, full
recovery/corrupt history and detached output/read nonmutation. Check exact pins,
budgets, original methods/counts, path/syntax/local links/allowlist, `git diff --check`.
The finite suite is locked at 32 unique methods (three overlapping smoke methods);
retain full logs/parent exits and
run the same final execution bytes current/no-Git without copying the tool env.
Run unchanged CT78/CT79/CT30 regressions (34/30/54 methods). These separate component
counts are not new CT81 combination methods. Current/no-Git may run as two separate
read-only processes against the same verified tools: neither writes shared assets.

No CT80 tree join, new slot, child/deeper/dynamic/multi-Principal tree, arbitrary
CT78 operations, result content access/use/eligibility, real authentication/source
latestness, transport or durability, physical cleanup, persistent dispute blocking,
full Contract/Application/Gate or production maturity. Original entries and CT56
assembly do not upgrade. No consumed Kernel/feasibility chain rerun, external effect,
network/service call, push or publication.

## Stops, rollback, deviations and remaining risks

Stop affected work on authority/input/tool drift, unavailable positive path, failed
capacity, invalid evidence, owner/meaning conflict, unclosed required review finding,
external side effect or unexpected expensive reconstruction. Update this plan before
dependent writes if scope/inputs/verification change. Preserve reviewable diff and
all diagnostic logs. Rollback uses an explicit new commit/plan, never history reset
or unrelated cleanup. Core smoke passed 3/3 in 59.671 seconds. Initial full development
stopped at method 9: the conflicting-predicate fixture was appended after the native
ordered proof block and was correctly refused at cut-proof validation before the
intended conflict check. Its insertion now follows the original CT79 fixture order;
the conflict assertion is retained. Two other tests were tightened during development
to exercise actual interleaved source change and exact original duplicate delivery
plans. The earlier run used already loaded test bytes and is diagnostic, not final
pass evidence. No implementation predicate, assertion or native limit was weakened.
The four corrected/strengthened targeted methods passed in 63.185 seconds. Principal
review also changed the stale-source-head test to a genuinely foreign reference
instead of the already-null initial head. Final 32-method current/no-Git validation
uses these frozen bytes, followed by the three fresh original regressions.
Protected original input authenticity and
normalized independent predicates remain assumptions; model atomicity/recovery is
not real storage/concurrency evidence. Broader gaps above remain after finite
acceptance. Implementation and final verification are complete: current/no-Git
32/32 each (598.655/598.489 test seconds), fresh original CT78/79/30 34/30/54,
all five parent exits 0 and zero swap. All 1768 files matched current/export before
and after execution; exact method identities, paths, pins, syntax, local links and
Git checks passed. Later changes are restricted to five reporting documents, with
the other 1763 tested files unchanged. The scratch orchestrator's initial preflight
caught a stale copied plan-path name before any export/job; that diagnostic log is
preserved and the corrected complete run is separate. No earlier component evidence
is reused as fresh execution. Exact-candidate dual review and local finite
acceptance/commits are complete, both reviews 0/0/0 with no open finding. Only the
five reporting documents change after review; all 1763 non-report files retain
tested bytes. Broader gaps remain open. See [verification/review](contract_foundation/CT81_REVIEW.md).
