# CT80 fixed root/direct-child current observation

## Status and phases

`accepted / fixed-tree-observation-closed`. The principal is the sole writer. This independent
plan is indexed before Contract writes. Native reachability passed: actual CT79/
CT61 source and final receipts make one WorkOrder, root and direct child observable;
a later WorkOrder-only successor leaves both Run reads valid in their narrower
scope but invalidates a joint-current inference. There is no existing tree entry.

1. Verify gaps, actual reachability, accepted authority and finite mapping (complete).
2. Implement and exercise the explicitly selected fixed-tree read profile (complete).
3. Verify current/no-Git identical execution bytes, relevant original regression,
   two uninvolved exact-candidate reviews and finite local acceptance/commits (complete).

All three phases are complete; this finite slice has zero remaining actions.
Both uninvolved read-only reviews of the same exact candidate returned P1/P2/P3
0/0/0 and agreed to finite local acceptance. No finding remains open, all review
commands ended, and the implementation and acceptance record are locally committed.

Implementation, validation, independent dual review and local commits are owner
authorized; no push. These phases are not a whole-project remaining-step count.

## Scope and applicable authority

Sole architecture is accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, record `aa65ed48-1462-4711-990a-7f85ee1ee00a`, record
Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
The launcher checks the complete standalone package and existing admitted tools.

Read member02 separate WorkOrder/Run state and topology, one tree authority key,
current comparisons and client snapshot/event semantics; member01 sole writers,
rebuildable read models and owner transaction boundaries; member08 scoped ordering,
publication/incoming final receipts and cursor/gap rules; member00 actor/lineage,
member04 authorization, member06 handling, member11 conformance/maturity bounds;
effective ADR-BP01-008-R1/009-R1 and ADR-BP04-001-R1. Existing CT06/07/08/30/58/61/79
are exact implementation inputs, not architecture authority; all remain unchanged.

Select one same-Principal admitted WorkOrder with exactly one root and one direct
child already present in the protected baseline. Both required and optional result
roles still belong to the tree; neither may be omitted from observation. No new
slot, grandchild, reparenting or cross-Principal tree. Native state transitions,
source commits, final receipts and individual Run/WorkOrder reads remain owned by
the original models. This slice adds only a separately selected joint read.

`tree_view()` supplies construction inputs, never a permitted read: one WorkOrder
view, both ordered Run views and a complete expected current cut. The new
`reconnect_tree(envelope)` checks exact coverage/topology, native current source
versions/full-row Digest/length, and the separate current route/event/receipt cuts.
The whole association additionally needs its own complete independent predicate
set, bound to the exact actor, fixed-tree read purpose and complete current cut.
Reuse CT07's original predicate database schema and ordered proof verifier for a
private CT80 request commitment; this is protected normalized owner input, not new
permission issuance or a real authorization-producer join. Individual permits
cannot authorize the extra tree relationship by union. The adapter then calls
original WorkOrder and both Run reconnect validators with their complete
independent current predicates. Every group/node must qualify before a current tree is
returned. Any delivery gap yields unresolved and no partial sources/facts, after
all supplied node permissions and other predicates have been checked. A denied or
unknown predicate on a later node cannot hide behind an earlier delivery gap.

Current WorkOrder and a Run projection's causal WorkOrder reference need not be
the same revision: a legal WorkOrder-only successor does not rewrite a Run.
Preserve original causal receipt checks and independently require current WorkOrder
delivery. Never substitute one node's receipt/watermark or declare a global sequence.

## Mapping, ownership, alternatives and limits

Create `tree_observation_v1.Model` as a narrow explicit CT79 extension, with exact
CT80 inputs included in bootstrap, verified typed state and full journal recovery.
Retain the single Execution and publication owners; no new mutation event, result,
authorization, snapshot issuer or second state writer is introduced. Joint output
is a fixture observation, not a new domain fact. Return the same WorkOrder source
row and Run projection rows already covered by original node reads, plus the
explicitly group-authorized association/current-cut commitment. Complete native
Run rows are used internally for exact current binding and are not exported as
newly visible grant/accounting/criteria/result data.

The tree cut binds exact actor/scope, CT80 inputs, root/child topology, the three
native current source rows and their complete canonical Digests/lengths, plus all
three original observation cuts. Compare it on entry and after all node reads;
interleaved authoritative change cannot produce a favorable mixed cut. This finite
read assumes the existing protected serial owner. It is not distributed snapshot
isolation, real cross-owner currentness or production concurrency proof.

Reuse CT79 WorkOrder and CT61/CT07 Run read validators, original JSON/JCS primitives,
native delivery/current predicates, unittest and full-state integrity/reconstruction.
Independent per-node reads alone cannot express this joint coverage/currentness.
Mapping WorkOrder phases to Run phases would merge state machines. A workflow,
broker or database does not define the missing domain read and is unnecessary for
this finite adapter; no dependency, service or environment is added.

Preserve every original state/journal/source budget (eight existing slots, 64 outer
events/16 MiB, native CT30 payloads and native CT07 document/row/event limits).
The new read envelope is explicitly segmented: one closed control document, one
whole-tree predicate envelope and three complete native node envelopes, each using
the unchanged 64-KiB primitive bound. Charge all five canonical documents and exact
wrapper punctuation/keys, capped at 327808 bytes. Never flatten the outer envelope through a native single-document
check, omit proofs/history, or raise a native limit. The control cut has its own
unchanged native structural/JSON bound; inherited bounds are not capacity promises.

Principal whitelist: this plan, `plans/README.md`, `STATUS.md`,
`plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`plans/contract_foundation/CT80_REVIEW.md`,
`spec/contract/candidates/tree_observation_v1/` and exclusively owned scratch
`plans/contract_foundation/.checks/ct80-*`. Independent reviewers are uninvolved,
read-only, receive the same exact candidate and do not delegate. No edits to old
candidates, Blueprint, AGENTS, config, credentials, tools, dependency/lock or environment.

## Verification and non-goals

Every manual Python start uses `-I -S -B`; reuse admitted Darwin arm64 tools without
install/setup/copy. First prove actual two-run native source -> separate final
receipts -> all three native validators -> joint-current output; then adversarial
cases. Lock 30 unique methods with failfast including subTests, preserve complete
logs and parent exits, and run them on identical current/no-Git bytes. Run original
CT79's 30-method regression. Original CT61/07/30 evidence (26/78/54) may be reused
only after exact component-byte and raw-log/exit checks, as earlier unchanged-
component evidence, never new CT80 execution/combination totals. Check exact pins,
source paths/syntax/local links/allowlist and `git diff --check`.

Negatives cover missing/duplicate/foreign/reordered nodes, scope/actor/topology/source
substitution, stale overall or per-node cut, optional child omission, WorkOrder-only
and Run-only successors, one independent route pending, incomplete/altered event
chains, current denied/unknown/conflicting group/node predicates (including later nodes behind
gaps), historical retry/changed payload, source/consumer fault windows, complete
recovery and corrupt members, input drift, exact aggregate charging/bounds and
detached results. Demonstrate an actual intervening WorkOrder-only transition is
retained yet prevents a mixed-current read; reads create no native fact/receipt.

No arbitrary/deeper/new-slot tree, CT78 result-source join, result use/eligibility,
physical cleanup, real authentication/external latestness/transport/persistence,
general persistent dispute blocker, full F01/Contract/Application, platform Gate or
production maturity. Individual APIs and CT56 assembly do not upgrade. No consumed
feasibility/Kernel-chain reruns, external effects, network/service calls or push.

## Stops, rollback, deviations and remaining work

Stop affected work on source/authority/tool drift, unavailable positive, invalid
evidence, owner/meaning disagreement, unresolved required review finding, external
effect or unexpected expensive reconstruction. Material scope/input/verification
changes update this plan before continuing dependent writes. Preserve reviewable
diff; rollback is an explicit new commit/plan, never reset/shared history rewrite
or cleaning unrelated work. Before final validation, principal review tightened
the mapping: whole-tree associations require independent complete predicates and
returned Run data stays within original projections. The plan was updated before
dependent writes. The first smoke stopped during setup because original children
are role->run bindings; the reader now uses that actual encoding. No original
input/limit is changed and the failed setup is not pass evidence. Corrected smoke
passed three overlapping methods; complete development 30/30 passed in 147.059
seconds. Implementation and final verification are complete. Current/no-Git each
passed 30/30 (145.706/147.108 test seconds), original CT79 regression 30/30, all
three parent exits 0 and zero swap. All 1760 execution/export files matched before
and after runs. Later report-only changes preserve the other 1755 tested files;
earlier CT61/07/30 component evidence is reused only after byte/raw-log/exit checks,
not relabelled as new CT80 execution. Exact-candidate independent dual review and
local finite acceptance are complete, with both reviews 0/0/0 and no open finding.
Only the five reporting documents change after the reviewed implementation; the
1755 non-report files retain tested bytes. No validation or review process remains.
This finite edge is closed; broader gaps stay open. See
[verification/review](contract_foundation/CT80_REVIEW.md).
