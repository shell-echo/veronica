# CT78 BP01 WorkOrder current root-result propagation

## Status and phases

`accepted / workorder-result-propagation-closed`. The principal is the sole writer.
Read-only native reachability passed: an actual CT77 root close, a later native
CT43 conformant consume and original CT06 WorkOrder close are reachable. That
last native results predicate was still protected fixture input, not a newly
implemented current-result consumer. CT77 explicitly refuses WorkOrder close.
This independent indexed plan precedes all new Contract writes.

1. Lock finite native reachability, current-source association and API.
2. Implement the separately selected actual root-result-to-WorkOrder consumer.
3. Verify current/no-Git identical execution bytes, applicable original regressions,
   two uninvolved exact-candidate reviews and finite local acceptance.
These are slice phases, not a whole-project task count. The owner authorizes
implementation, validation, necessary independent reviews and local commits;
no push. All three phases are complete, with zero remaining slice items. Final
current/no-Git each 34/34 and relevant CT77/CT06 regressions passed; both independent
final reviews are P1/P2/P3 0/0/0. The slice is locally committed and finitely accepted.

## Scope and applicable authority

Only accepted `veronica-blueprint-kernel-v1-revision-0027` defines meaning:
Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, record
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Verify the complete standalone package and admitted tools with the native launcher.

Applicable authority: member02 WorkOrder matrix, A/B/C, immutable criteria, pure
convergence, exact root/tree terminal propagation and late conflicting evidence;
member00 identity/scope/actor, member01 sole writers/local transaction ownership,
member03 exact Artifact/content identity, member04 handling/authorization boundaries,
member08 immutable/current/replay discipline, member09 independent Capability
completion, member11 conformance/maturity limits and effective
ADR-BP01-002-R1/009-R1. Existing CT06/11/12/43 and CT77 are pinned encoding/consumer
inputs, not architecture authority. All remain unchanged.

Select the same one authenticated Principal, one native admitted WorkOrder/root,
zero descendants/child-result roles, immutable criteria requiring a result, one
initial generic operation and one required final positive-length Artifact output
as CT77. Reuse actual native source revision/decision/consume and original CT77
root-close witness/result; do not create a second root/Capability/Artifact writer.

The missing finite edge is original CT06 `wo.close` consuming the exact committed
closed-root revision/result plus a new current CT43 consume after root close.
The native WorkOrder reducer propagates the committed root outcome without
recomputing it and publishes one WorkOrder successor. Criteria/failure, current
handling, effects/cleanup and source-cut inputs remain independent native proofs.
A completed operation, a root close or a matching Digest alone is insufficient.

## Locked mapping and API

A new private `workorder_result_consumption_v1.Model` explicitly extends the pinned
CT77 model with a separately named `apply_workorder(envelope, witness)` entry.
It retains the original protected config/admission/source config and adds exact
versioned CT78 `inputs`; ordinary CT77 entry points remain unchanged and do not
accept WorkOrder operations. There is one native execution machine, source owner,
complete event journal and application-identity map; no imported caller state,
global monkeypatch or shadow second execution writer is selected.

The new model uses the original CT77 source/root reducers unchanged. A new event
branch calls original CT06 `Machine.apply` only for `wo.close`. All events share
idempotency identities across source, root, admission and WorkOrder entries;
changed payload or entry conflicts. The new inputs and complete histories/receipts
are covered by the same detached exact-state seal and full replay on recovery.

`workorder_witness()` requires current WorkOrder closing, the exact sole root
closed and its unchanged criteria/result. It locates the actually applied original
CT77 run.close event by the native closed-root record's application and decision,
retains its complete original result-source witness and checks its result reference
against the committed root fact. It binds the current WorkOrder/root refs, explicit
one-root tree cut, exact outcome/criteria, original result and root-close application/
request/decision, immutable actor/scope/invocation association and CT78 inputs.

The latest native source command must be a conformant consume recorded after that
root close in the shared journal. A replay of the earlier positive cannot satisfy
this condition. Its operation/completion, ordered source refs/cut and output must
match the original root result. Replayed current CT11 proofs must retain the same
ArtifactRevision, exact content Digest/length/lineage and original source payload.
The new witness retains the current native command/receipt and full source-journal
commitment. A newer equally positive completion is not an alias for the bound
original completion; reassociation/dispute resolution is outside this selection.

`workorder_results_proof(request, witness)` exposes only the native BP01 results
predicate. Its private domain-separated identity commits the whole witness and
exact request; its normal CT06 body Digest is unchanged. The caller independently
issues the complete decision. At apply the adapter recomputes the witness and
compares the whole results proof; it does not reseal the decision, relabel a source
into a result or supply other predicate statuses. Native expected-current comparison
covers the actual WorkOrder/root slots and only native close writes terminal state.

Semantic negative/unknown observations commit through the source entry before a
later closure attempt. Source refusal cannot be hidden by replaying an old positive;
accepted adverse history survives closure refusal and reconstruction. Late evidence
after WorkOrder closure is retained, cannot rewrite the historical outcome and
cannot authorize a new selected use. Exact historical replay returns the recorded
receipt with its historical flag and no new successor or fresh consume.

Before-commit failure changes no owned state/receipt/publication. After-commit
response loss resolves through the same shared claim. Native denied dispositions
are retained and cannot turn into applied ones under the same identity. A caller
must use a new decision/application after an actual denial. This is finite local
serialization, not distributed or production durability.

## Alternatives, limits and ownership

Reuse original CT06 and CT77 rather than a workflow engine, generic graph or a new
state machine. Native CT06 alone accepts an opaque protected results proof; CT77
alone deliberately refuses WorkOrder close. A wrapper that independently copies
execution state would introduce a second journal/writer or incomplete recovery.
A narrowly versioned derived event branch preserves one owner and the unchanged
reducers without changing global native operation sets. No dependency is added.

Keep every CT77/native limit unchanged: 64 composite events, 2 MiB per seed/event,
16 MiB complete encoded seed/journal, depth 48, 100000 expanded nodes per value,
262144 characters per string, 8 MiB per retained owner view and seal. Charge the
additional CT78 inputs within the same aggregate budget and include them in the
complete seal. Count all original/new proofs and repeated occurrences; never
truncate or drop history. The earlier smaller native limits still apply and none
is a guaranteed capacity. First prove one true complete positive and cheap negatives
before broadening validation. Fixture construction may be reused; fresh native
consume and recovery validation are never replaced with cached receipts.

Development confirmed that the redundant six-source-command completion-drift
setup reaches the inherited 100000-expanded-state-node guard and atomically
refuses before commit. The semantic completion-drift case therefore uses the
minimal original-root-close -> new decide -> new consume sequence (five source
commands); the six-command refusal remains a separate no-partial-commit test.
All original proofs/history and limits remain, rather than raising the limit or
counting resource refusal as proof of the intended semantic rejection.

Principal whitelist: this plan, `plans/README.md`, `STATUS.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`plans/contract_foundation/CT78_REVIEW.md`,
`spec/contract/candidates/workorder_result_consumption_v1/` and exclusively owned
`plans/contract_foundation/.checks/ct78-*`. Independent reviewers are read-only,
do not create subagents, and receive the same exact candidate. No old candidate,
Blueprint, tool/dependency/lock/environment/config or AGENTS file may be modified.

## Verification and non-goals

Use the existing admitted native Darwin arm64 tool root without copying/setup.
Every manual Python start uses `-I -S -B`. Preserve complete logs/parent exits,
source/export bytes, exact unique method counts and failfast including subTests.
Run actual current/no-Git positive root->fresh consume->guarded WorkOrder close,
relevant native regressions and source/path/AST/local-link/whitelist/diff checks.
Lock 34 unique new methods and run them in both contexts. Relevant new regressions
are the unchanged original CT77 42-method suite and CT06 41-method suite. Existing
CT11/12/43 component evidence may be reused only after exact component-byte checks;
it is reported as earlier unchanged-component evidence, never new CT78 execution.

Negatives cover root not closed; missing/old/negative/unknown/conflicting current
consume; wrong WorkOrder/root/tree/result/criteria/outcome/actor/scope/invocation;
wrong original operation/completion/source/output/content Digest/length/lineage;
new positive completion alias; malformed/unsealed decisions or results proofs;
independent failure/criteria/handling/effects/cleanup; stale expected slots;
historical replay/payload/cross-entry conflict; denied retry; source prefix rollback;
before/after-commit failure, full-history recovery, state/history tampering and
unchanged bounded capacity. Refusals assert no unauthorized successor/publication,
unchanged root/WorkOrder state and preservation of accepted adverse source knowledge.

No children, generic result service, revision replacement, WorkOrder convergence/
cancellation API, new Artifact eligibility, accounting finalization or authority.
The invocation stays a private protected BP01 association in CT43, never issuance
of a formal BP04 CapabilityInvocation fact. Actual source authentication/external
latestness/completeness, physical BP04 cleanup/release, persistent cross-system
late-dispute blocking and real cross-owner currentness/durability remain protected
premises or independent gaps. Complete terminal/F01/Contract, Application and
platform/production maturity are not established. No old entry upgrades, consumed
feasibility calls, CT72/73/74 Kernel-chain reruns, service/network effects or push.

## Stops, rollback and remaining work

Stop affected writing on source/authority/tool drift, unavailable positive or
unsupported result meaning, native disagreement, invalid evidence, unresolved
required review finding, external effect or unexpected expensive reconstruction.
If scope/input/verification materially changes, update this plan before continuing.
Preserve reviewable work; rollback uses an explicit new commit/plan, never reset,
shared history rewrite or cleaning unrelated files.

All three phases are complete. Verification passed: current/no-Git each
34/34, parent exits 0/0, new original CT77/CT06 regressions 42/42 and 41/41.
All 1744 execution/export files matched. Reporting-only updates preserve 1739
non-report files; the exact evidence/export boundary and prior identical-component
reuse are in [the review record](contract_foundation/CT78_REVIEW.md).
Two uninvolved read-only reviews of the same exact candidate independently checked
security/reliability and semantics/authority, each P1/P2/P3 0/0/0, with no open finding.
Both reviewers and all validation commands ended. Local finite acceptance and
commits are complete; no push. This slice has zero remaining items. The broader
Contract/Application and the explicit protected-premise gaps remain open.
