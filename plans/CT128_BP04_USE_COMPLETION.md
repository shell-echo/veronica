# CT128 BP04 use completion settlement

## Status and ownership

`accepted / bp04-use-completion-closed`. Main owns audit, architecture, implementation,
integration and acceptance. Two uninvolved read-only implementation_agent reviewers
review exact committed candidates independently for authority/security/reliability
and semantics/architecture. No child delegation. Actual authorized Git delivery is
verified separately from source acceptance.

## Authority and inputs

Root AGENTS, STATUS, plan index, [CT127](CT127_EXECUTION_COMPLETION_SETTLEMENT.md),
[CT122](CT122_BP04_LEASE_USE_ADMISSION.md) and the
[current gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) apply. Architecture is
accepted veronica-blueprint-kernel-v1-revision-0028, Blueprint Digest
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba,
authority veronica-repository-owner, record247ced43-ce08-470b-953f-957b022ede7d,
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Members01/02/08/11 and ADR-BP01-010-R1, ADR-BP04-001-R1 / BP04-010-R1 govern
real owner convergence, final receipt/successor/watermark atomicity, revoked
in-flight knowledge and separate orphan/fencing obligations. Original r27
primitive qualification is distinct. All upstream sources and Blueprint stay
read-only; inputs are locked by bytes, never Git identities.

## Audit, scope and invariants

CT127 settles only Execution work. CT122's actual BP04 owner has a retained
one-use admission and outstanding use obligation. Its allocation lifecycle has
orphan_obligation=True; neither a merged Context completion, a final Execution
receipt nor logical Lease revocation proves physical cleanup or absence. Select
only BP04 use completion. Orphan cleanup/reconciliation remains explicit and
cannot be discharged by this slice.

Add resource_completion_v1 inheriting the actual CT122 owner, existing stable key,
claims, lifecycle, Lease, holder Binding, use and obligation. Reuse CT127's raw
source preflight and authorization-record checking, CT126 complete protected
Context/publication/Inbox reconstruction and native CT30 guard checks. Do not copy
generic consume or invent another Resource owner. Complete raw history, including
any protected Context-observed BP04 revoke tail, reconstructs the same owner.
An optional later original BP04 revoke stays ordered with the new settlement.

One fresh settlement checks the exact Resource-route Inbox attempt, message
bytes/Digest/sequence, completion/consumed/active/work/use, full merge command,
original obligation, allocation, scope, holder Binding and original ownership.
Its expected current lifecycle/Lease/Binding/generation/token match the actual
owner. Positive or revoked current is allowed for convergence, with explicit
relation to the original admitted allocation/Lease. It grants no new use and
cannot require renewed positive eligibility after revoke. Independent BP03
settlement and current read decisions bind complete payloads/source/inputs and
current Resource state; all public helpers return detached values. References
cannot rebind the same kind/id/revision to another Digest.

Atomically replace the existing use-obligation current with completed revision2,
and commit one owner final Inbox receipt, scoped source watermark, idempotency
knowledge and unsent local publication intent. Preserve original admission and
obligation1, allocation/orphan flag, Lease/lifecycle/Binding, namespace key,
Execution facts and Context facts. A settlement itself never revokes, releases,
cleans up, destroys, reopens a slot or repeats a merge. Generic grants stay false.
The current use status is separate from outstanding(), which becomes None only
after that transaction. Original use/revoke commands remain original reducers.

Exact retries and same-effect duplicate attempts return the original final receipt
under fresh read authority, without a second successor/watermark. Same committed
identity with changed full envelope rejects. Revocation after settlement preserves
the completed use; old historical results do not renew eligibility. Recovery uses
raw source plus at most one original revoke and one fresh settlement, with typed
event/result order. Duplicate, reordered or altered recovery outcomes reject.
Both before-commit and after-commit response-loss windows are tested.

## Alternatives and non-goals

Reuse admitted native reducers/JCS/Schema/loading tools and existing shared source
checks. Generic queue/workflow libraries cannot issue BP04 domain facts; relabeling
CT30 synthetic owner-state would duplicate authority. A small owner-specific
transaction is needed for BP04's existing state shape. No dependency/service,
upstream lock/schema edit, public issuance or historical private-format adapter.

No orphan cleanup/reconciliation, identity/scope reuse, ownership transfer,
nonmerged/unknown completion, new use/Lease renewal, complete pause/closure,
Execution settlement rewrite, physical authentication/fence acknowledgement,
concurrent durable storage or higher maturity. New settlement-to-Outbox atomic
publication/dispatch/recovery and original Context-to-Outbox atomicity/scanner
remain open. An unsent intent is not a TransactionalOutboxEntry.

## Validation

First prove actual complete pending/allocation/active/work/use/Context merge ->
protected Resource Inbox -> inherited BP04 settlement, without positive mocks.
Validate atomic status/receipt/watermark/intent and retained orphan/foreign facts
before expanding. Freeze all six new files for full current and scoped no-Git
component runs. If only one test method's incorrect fixture is corrected, compare
all product bytes, fixture helpers and every test method AST. Already passed
unchanged methods retain their narrow evidence; rerun the corrected method and
all unrun methods plus the actual first chain on both roots. Record the original
failed whole runs, actual supplemental exits and exact overlap explicitly; never
call this a successful fresh whole20 run. Include real CT127 Execution settlement as an independent foreign
owner check, both revoke/settle orders, exact current/holder/fence bindings,
every independent BP03 predicate, native guards/writer/technical fencing,
authorization identity/rebinding, exact/duplicate/conflicting retries, fault
windows, raw recovery/order/tamper/budgets, typed integrity and detached outputs.

Retain original raw source26/64KiB, CT126 history18, native512KiB/48record/8MiB
bounds. Retain original BP04 history5; successor tail has at most2 events (one
revoke and one settlement), each independently canonical-bounded. Check the
maximal order and reject overflow atomically. No aggregate primitive budget is
raised. Reuse earlier results only for unchanged upstream scope, with actual
commands/exits and tested-state differences recorded in task context. Run original
CT122 revoke/use targeted tests and CT30 destination guard/Inbox targeted tests.

At launch, after child exit and independently postrun check accepted r28, original
r27, exact source/pins and admitted tools. Check whitelist, local links, syntax,
git diff --check and exact candidate git show --check. Both independent reviews
must close required findings on the exact committed candidate before authorized
nonforce push and HEAD/tracking/FETCH_HEAD/actual remote equality verification.

## Whitelist, stops and rollback

Only this plan, STATUS.md, plans/README.md,
plans/contract_foundation/CT128_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md;
spec/contract/candidates/resource_completion_v1/{run.py,pins.py,validate_completion.py,
README.md,ENCODING.md,tests/test_completion.py}; and owned untracked
plans/contract_foundation/.checks/ct128-20261023/.
Main is sole writer. Preserve user work, earlier scratch, all upstream candidates,
Blueprint, tools, AGENTS/configuration/credentials.

Stop affected work on input/tool drift, owner/current ambiguity, synthetic owner
substitution, lost/foreign obligation, orphan cleanup inferred from completion,
native guard bypass, invalid evidence, uncontrolled side effects or unclosed
required findings. Update this plan before a material input/scope/verification
change. Preserve reviewable diff and resume conditions. Rollback uses a new
explicit commit/indexed slice; never rewrite shared history.

## Deviations and remaining risks

The first two whole runs failed at a negative technical-fencing fixture after12
actual passes. A new technical Lease generation with a new token is valid; only
same-known-generation token rebinding or a generation below an observed high
water is refused. Correct that one method, retain a positive new-generation case,
and reuse the unchanged12 only after byte/AST/call-chain comparison. Supplemental
coverage is9 methods (corrected12 through19 plus repeated actual00), overlap1,
for all20 unique methods per root. Product and shared fixture helpers are unchanged;
failed whole runs are preserved, never counted as passing. Native targeted6 is
reused only for unchanged upstream/tool scope. Protected complete cuts, independent BP03
assertions and delivery evidence are serial fixture premises. Source implementation,
validation and independent exact-source reviews are closed. Final report-candidate
review verifies unchanged tested source/evidence; authorized actual Git delivery
and ref equality are separate operations.

## Results and remaining scope

Current and scoped no-Git each validly cover20 unique methods: prior12 actual
passes plus9 supplemental passes, overlapping the actual first chain once. Both
supplemental child/launcher/coordinator exits are0. Earlier whole runs ended
Ran13 FAILED; no successful fresh whole20 run is claimed. Only method12 changed:
product5 bytes, shared helper/setUp AST and all other19 method ASTs are identical,
so main and both reviewers verified that prior12 are unaffected. The corrected
method requires rejection of known-generation token rebinding and stale
generation, while allowing a new technical generation/token. This is a fixture correction,
not a product rule change. Original CT122 revoke successor, retained
obligations and revoke fault/seal cases plus original CT30 Inbox crash,
destination guard/current binding and protected delivery cases passed6/6. They
passed before the test-fixture correction and are reused only for their
unchanged upstream/tool scope; no old full-suite rerun or successful earlier
component combination is claimed. Both-root independent
postrun source/accepted-r28/original-r27/admitted-tool checks passed. Six source
files remain frozen,73 upstream pins unchanged and117 scoped export files match.
No-Git execution had no Git metadata.

Actual positive chain rebuilds the protected pending/allocation/active/work/use,
committed Context merge, immutable publication and Resource Inbox attempt. The
existing use current advances to completed revision2 with original revision1
retained; final receipt/watermark/identity/unsent intent share its staged commit.
Original namespace/lifecycle/Lease/Binding, admission/claims, Execution and Context
facts stay unchanged by settlement. Separate actual CT127 work settlement cannot
settle BP04 use or discharge orphan; both owners converge independently and still
retain the allocation cleanup/reconciliation obligation. No global joint current
or complete pause follows from their separate completions.

Both revoke/settle orders pass full raw recovery and reject reordered/tampered
outcomes. Protected Context-observed BP04 revoke tails reconstruct the actual
negative owner prefix, never an older positive cut. Stale current/ref/holder/
generation/token and wrong completion/use/work/command/obligation/ownership reject
without writes. Exact retries/duplicate attempts produce one final receipt;
changed full events and native identity collisions reject. Independent BP03
settlement/read predicates and native destination guards remain required.
Historical reads after current advancement require new read authority and never
renew eligibility. Fault windows show all transaction members absent or present.
Original use history stays within5; local tail at most one revoke plus one
settlement, with raw/canonical limits unchanged. Native historical admission
cannot reopen the slot or overwrite completed status. Detached outputs and typed
hidden-state mutations are tested.

Main inspected the complete implementation, critical call chain, test assertions,
actual exits and final combination. Independent exact-source authority/security/
reliability and semantics/architecture reviews each closed P1/P2/P3=0/0/0, with
zero writes and ended commands. Scope/path/link/syntax/whitespace and Git checks
passed. Only five reports close after source freeze; final report review verifies
unchanged tested source and actual evidence. Actual Git delivery remains separate.

Orphan cleanup/reconciliation and identity/scope reuse are not implemented; logical
revoke or known merged completion never fabricates absence or physical quiescence.
This transaction creates unsent intent, not TransactionalOutboxEntry. Resource
and Execution settlement-to-Outbox atomic publication/dispatch/recovery, original
Context-to-Outbox atomicity/scanner, ownership transfer, other/unknown outcomes,
physical authentication/fence acknowledgements, durable concurrency, global
joint observation, complete pause/closure and higher maturity remain open.
A successor must select one actual owner/publication gap under an independent
indexed plan and establish its protected sources before implementation.
