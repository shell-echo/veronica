# CT79 WorkOrder publication and governed client reconnect

## Status and phases

`accepted / workorder-observation-closed`. The principal is the only writer. This independent
plan is indexed before new Contract writes. Native reachability has passed: actual
CT58/CT06 WorkOrder termination/close, native CT30 Outbox/incoming final receipt are
reachable, while CT61 emits no WorkOrder client event and refuses WorkOrder views.

1. Check remaining gaps, native reachability, authority and finite mapping (complete).
2. Implement and exercise the separately selected WorkOrder observation profile (complete).
3. Verify identical current/no-Git execution bytes, relevant regressions and two
   uninvolved exact-candidate reviews, then locally commit finite acceptance (complete).

The owner authorizes implementation, validation, independent dual review and local
commits; no push. These phases are not a whole-project remaining-task count.

## Scope and authority

Only accepted `veronica-blueprint-kernel-v1-revision-0027` defines architecture:
Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, record
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
The admitted launcher verifies the complete standalone package and existing tools.

Applicable authority is member02 client-visible state/snapshot/event semantics,
WorkOrder phases and sole transition matrix; member08 publication/incoming atomic
members, scoped ordering and platform event/cursor rules; member01 sole writers,
rebuildable read models and separate owner transactions; member00 lineage/scope,
member04 authorization, member06 handling and member11 conformance/maturity bounds;
effective ADR-BP01-008-R1/009-R1 and ADR-BP04-001-R1. CT06/07/08/30/58/61 are exact
implementation inputs, not architecture authority. They remain unchanged.

Select one existing same-Principal WorkOrder within CT61's fixed existing slots.
Keep its actual CT58 authorization/control and CT06 reducers, complete baseline and
journal, native CT30 source/attempt/final receipt and independent per-slot routes.
Add a distinct WorkOrder progress projection, governed snapshot/event chain and
read-only `workorder_view()` / `reconnect_workorder(envelope)` API. Preserve exact
native WorkOrder identity/revision/Digest, open/closing/closed and committed outcome,
root identity and full native-payload Digest/length/transaction binding. Retain and
recompute the complete native source rows. Never encode WorkOrder as AgentRun.

Only an actual new WorkOrder successor creates its source publication. Only the
actual incoming final receipt atomically advances the WorkOrder event/watermark.
Run-only changes create no WorkOrder event. A WorkOrder read describes that source
fact alone; it does not assert current root/descendant progress or consume results.
The protected baseline anchors prior progress; it is not retroactively published.

## Locked mapping, ownership and alternatives

Create `workorder_observation_v1.Model` as an explicitly selected narrow extension
of pinned CT61, retaining one execution owner and one publication owner. Add versioned
CT79 inputs to the bootstrap, verified state and replay. Reuse original source
commit/identity/transaction checks. Add exact WorkOrder projection commitments to
the existing materialization path; source messages retain CT30's 4096-byte limit
and carry commitments, not full domain rows. Original Run APIs keep their scope.

A private WorkOrder reconnect schema reuses pinned CT07 identity/lineage/predicate/
cursor primitives and its ordered proof verifier, but has a distinct schema identity
and `workorder-progress` records. Its entry accepts only reconnect, not recovery or
state transitions. Every consumed projection/source, complete event sequence and
unique current predicate must match the reconstructed owners. All native predicates
including authorization/handling are checked before any unresolved gap response.
Cursor mismatch converges only from the complete governed chain; omitted, altered,
cross-route or reordered events cannot silently appear current. Historical replay
does not create a new event or issue a new observation/permission.

Preserve full-state detached verification, complete bootstrap/journal recovery and
logical before/after-commit failure windows. Do not import a caller model/state,
repair corruption or use a second execution writer. Source and consumer remain
separate transactions; no distributed atomicity is claimed.

Reuse existing JSON Schema/JCS, unittest and original owner mechanics. Native CT61
alone has no WorkOrder event/view; native CT07 execution schema is AgentRun-shaped.
Relabelling phases would merge distinct state machines. A workflow engine, broker
or database cannot supply the missing domain mapping and is unnecessary for this
finite adapter. No package, service, environment or dependency selection is added.

Keep all inherited limits, including eight existing slots, 64 outer events/16 MiB,
4 MiB segmented events, eight source commands, CT30 native budgets and CT07 128-row/
event and 64-KiB canonical-document bounds. Extra deterministic projection/inputs
are retained in verified owned state; no truncation, compression, dropped proofs
or raised limits. Prove a real positive before extending adversarial validation.

Whitelist: this plan, `plans/README.md`, `STATUS.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`plans/contract_foundation/CT79_REVIEW.md`,
`spec/contract/candidates/workorder_observation_v1/` and exclusively owned scratch
`plans/contract_foundation/.checks/ct79-*`. Reviewers are uninvolved, read-only,
receive one exact candidate and do not delegate. No other source, Blueprint,
AGENTS, config, credentials, tool/dependency/lock or environment change.

## Verification and non-goals

Use existing admitted Darwin arm64 tools without install/setup/copy. Every manual
Python start uses `-I -S -B`. Preserve complete logs, parent exits and unique method
identities; fail fast, including subTests. Verify actual open baseline -> WorkOrder
closing source/final receipt/event -> closed root -> WorkOrder closed source/final
receipt/event -> current governed reconnect, exact full native source correspondence
and outcome. The root's independent results/cleanup proofs remain protected inputs;
this does not consume the CT77/78 result-source profile.

Negatives: no/partial/unknown delivery, per-route gaps and WorkOrder-only later
successors, stale view/current proof, denied/unknown authorization even during gaps,
conflicting predicates, source/ref/phase/outcome/lineage/payload/transaction/length
substitution, omitted/reordered/foreign events, wrong cursor, historical retry and
changed payload, native denied transitions, source/consumer before/after-commit loss,
complete reconstruction, corruption/loss of members, detached outputs and limits.
Lock 30 unique new methods and run them in current/no-Git identical-source suites;
run original CT61/CT07/CT30 regressions (26/78/54 methods) with failfast. Reuse unchanged
CT06 component evidence only after exact-byte and raw-log/parent-exit checks,
explicitly as earlier component evidence rather than new CT79 combination execution.
CT08/58 inputs remain pinned and are exercised through CT61; no new standalone
CT08/58 pass count is claimed. The extra native CT07/30 regressions verify the
reused proof/schema and incoming-application boundaries; scope/limits stay unchanged.
Check source pins, actual paths, syntax/local links/allowlist and `git diff --check`.

No new tree slots, cross-Principal view, entire-tree observation, CT78 producer join,
result consumption/eligibility, real authentication/external latestness, physical
transport/cleanup, production persistence, general late-dispute blocker, full F01/
Contract, Application or platform Gate/production conclusion. Existing entry points
and CT56 packaging are not upgraded. No consumed feasibility/Kernel-chain reruns,
network/service side effects, push or external publication.

## Stops, rollback, deviations and remaining work

Stop affected writing for authority/mapping/tool/source drift, unreachable positive,
invalid evidence, unresolved required review, external effect or unexpectedly costly
reconstruction. Material input/scope/non-goal/verification changes update this plan
before dependent writes. Preserve reviewable diff; rollback is an explicit new
commit/plan, never reset/shared history rewrite or cleaning unrelated work.

Implementation and final verification are complete. Current/no-Git each passed
30/30; original CT61/CT07/CT30 regressions passed 26/78/54, all five parent exits 0,
zero swap. All 1752 current/export files matched before/after execution. Later
reporting-only changes affect five documents; the other 1747 files retain tested
bytes, including every runtime/test/pin/encoding/README and original input.

The three-method smoke passed. Initial development stopped on a negative fixture's
predicate placement: it correctly hit cut binding before the intended conflicting
predicate check. The fixture now preserves the expected envelope order and reaches
the dedicated conflict assertion. Self-consistent source-rewrite negatives were
also strengthened; a complete 30-method development run passed before final runs.
No runtime limit or assertion was weakened. Earlier failed logs remain outside
final pass totals. Extra CT07/30 regressions were explicitly added before execution;
there is no implementation/scope deviation. Both uninvolved read-only reviews of
the same exact committed candidate returned P1/P2/P3 0/0/0 and agreed to finite
local acceptance; no open finding remains. Reviewers and all validation commands
ended. All three phases are complete with zero remaining slice items, locally
committed and accepted; no push. Other gap-register boundaries remain open. See
[verification/review](contract_foundation/CT79_REVIEW.md).
