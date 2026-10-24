# CT138 finite Dispatch / Resource reconciliation basis

## Status and ownership

`in_progress / cleanup-reconciliation-basis`. Main alone owns audit, design,
implementation, integration and acceptance. Two uninvolved read-only reviewers
review exact source/final candidates; no subdelegation or shared writer. Local
commit/current-branch push are authorized. Execution baseline is locked in task
context. Preserve every older untracked check and unrelated change.

## Inputs, gap and reachable boundary

Root AGENTS, STATUS, plan index, [CT137](CT137_CLEANUP_DISPATCH_KNOWLEDGE.md),
[current gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) and complete accepted
[r29](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0029/README.md)
apply: veronica-blueprint-kernel-v1-revision-0029, Blueprint Digest
sha256:be66414d114b4d2f315009792727877b365959b224cb530e081a96171eec6386,
authority veronica-repository-owner, record0fad3ceb-68af-46a7-8036-dcf39638f714,
record Digest sha256:66328ca1d2eb560ecc7c87c428104902b338b4d7d3b93495fe82445b9609aca4.
Members04/08/11 keep current lawful collection/read/handling, Dispatch knowledge,
endpoint acceptance and Resource reconciliation distinct. Frozen r28/r27, actual
Resource completion source and all80 upstream pins remain unchanged.

CT137 exposes protected current Dispatch knowledge, while the actual Resource
owner separately exposes admission and cleanup-dispatch basis under distinct read
purposes. No joint causal/current view consumes all of them. Native Resource
observe_cleanup requires a protected-runtime observation; a Dispatch result cannot
be relabeled as that physical source or automatically close its obligation.
Modifying that frozen owner while its Dispatch consumer pins it would also require
a separate dependency migration. This slice closes the reachable read-only joint
basis, not Resource consumption or lifecycle issuance.

## Scope and invariants

Extend the existing cleanup_dispatch_v1 owner with one protected
reconciliation_basis read and its expected read-payload helper. Reuse actual _joint
checks and native Resource.cleanup_execution_admission / cleanup_dispatch_basis;
retain each API's independent exact read authorization. The own read binds both
complete supplied Resource read proofs and own current claim/observation/resolution
cut. Wrong-purpose, denied, stale, mismatched or unresolvable proofs reject.

Require a real committed Dispatch claim, the actual sealed same-source Resource
model, full original prefix, exact issued immutable admission, original cleanup
attempt/complete command and current cleanup basis. Preserve original
admission/Binding/proposal/actor/endpoint/scope/route/fence alongside current
Resource lifecycle/negative Lease/holder/use obligation/cleanup-observation cut.
Expose effective Dispatch pair/cut independently from Resource outcome/cut, even
when they disagree or a late observation invalidates a historical resolution.
Original owner_cut_matches is informative only; false does not erase lawful
historical observations or authorize another operation.

Return a detached, native-bounded projection with exact record refs and the full
original owned basis once, without duplicating whole foreign payloads. The view
is preparation only: no joint issuer/record, journal/cache/claim/publication write,
normalization, observation conversion or Resource mutation. All permission/physical/
retry/reuse grants remain false and globally_atomic is false. Three lawful local
reads in a protected serial fixture do not authenticate global heads or give a
cross-owner atomic snapshot. Original attempt/facts/obligations remain unchanged.

Share the unchanged current-knowledge projection with current_knowledge so no
second normalization implementation is added. Preserve original14 test AST and
write/replay/state/budget algorithms. No upstream/tool/Blueprint/pin changes, extra
history slots, new owner, registry, dependency or legacy compatibility branch.

Existing independent getters/client-side joins do not enforce the actual same-
source prefix/issued admission/original-command relationship or bind all read
purposes. The existing owner and canonical guards suffice for this finite query;
SQLite/queues/workflow frameworks cannot supply missing authority and are outside
scope. No new external package/service or custom generic mechanism is introduced.

## Non-goals

No Resource observation/reconciliation write, physical cleanup outcome conversion,
orphan closure/reuse, real producer/endpoint authentication, fencing/effect proof,
durable registry, current global head, dispatch/retry, Outbox send/cross-owner
atomicity, full pause, issued Contract/Application or higher maturity/performance.

## Whitelist and verification

Only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT138_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md and existing six component files
in spec/contract/candidates/cleanup_dispatch_v1/ (pins.py unchanged). Owned scratch
plans/contract_foundation/.checks/ct138-20261024/ only; preserve older checks.

Add4 focused tests for actual joint facts/read-only snapshots, three independent
read permissions and stale/purpose denial, independent results/current-vs-original
fence/cuts and late observations, real source/unclaimed rejection and detachment.
Run those4 plus affected original current-view methods08/09 on current and scoped
no-Git roots through the checked launcher/admitted runtime. Default all18 remain
available; selected test names must be unique, known and count-checked. Record
actual child/launcher/coordinator and independent postrun source/r29/r28/r27/tools
results. Audit original14 test AST and the exact shared projection against its
previous body, unchanged write/replay/state/budget functions, six frozen component
files, all80 pins against baseline and complete scoped export. Check actual paths,
links/syntax, whitelist and git diff/show whitespace. Source metadata changes do
not constitute fresh evidence for untouched paths: prior14/upstream54/native
results keep their former scopes, with no new whole18 or upstream rerun claim.
Full provenance reconstruction is expensive; this is no latency/throughput benchmark.

Main inspects combined changes/key calls/assertions/raw evidence. Close required
exact independent double review; five-report closure must preserve tested source.
Commit/push nonforce then verify HEAD/tracking/FETCH_HEAD/actual remote equality.

## Stops, rollback and remaining risks

Stop affected work on input/tool/HEAD drift, unclear owner/source/read purpose,
permission minting, technical-to-physical result relabeling, foreign mutation,
lost facts/obligations, budget bypass, scope expansion, invalid evidence or required
findings. Update this indexed plan before dependent writes if input/scope/testing
changes. Preserve reviewable state; rollback uses a new explicit commit/indexed
slice, never shared-history rewrite. No deviation yet; verification/review pending.
Actual Resource consumption/reconciliation, producers/authentication/currentness,
physical endpoint/fence/effect coverage, durable uniqueness, orphan closure/reuse,
publication/recovery and performance remain independent successors.
