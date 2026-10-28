# CT112 Protective rejection at the selected Workspace merge entry

## Status, phases and ownership

`accepted / protective-workspace-merge-denial-closed`. Finite phases: audit and plan;
implementation/affected verification; independent dual review and authorized
commits/nonforce push/remote equality. Principal owns authority/scope decisions,
critical runtime, integration, launcher/pins, reports and final acceptance. One
test writer exclusively owns tests/test_suspension.py after explicit handoff.
Two uninvolved reviewers inspect the same exact source candidate read-only; no
child creates children. Execution baseline is locked in visible task context.
The undeployed project needs no historical private-format compatibility wrapper.

## Applicable authority and actual reachable boundary

Sole architecture authority is accepted veronica-blueprint-kernel-v1-revision-0027,
Digest sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd,
authority veronica-repository-owner, AcceptanceRecord
aa65ed48-1462-4711-990a-7f85ee1ee00a, record Digest
sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895.
Its full member/ADR package applies, especially member01 ownership/transactions,
member02 Workspace and protective request-suspend, member08 bounded resource
use, ADR-BP04-003/004-R1 and ADR-BP01-007-R1. Root AGENTS, STATUS, plan index,
CT56 gap register and CT111 bound repository work. Actual inputs are the existing
CT98/106-111 owner, CT97/96/92 protected construction, native CT07 Workspace,
CT33 Resource and exact unchanged upstream locks. protective_intent_v1 is the
sole direct source-lock consumer.

Audit changes the proposed broad BP04 write-fencing direction before any Contract
write: CT97's actual Resource intent covers only run.activate/run.continue-wait.
The Workspace fork has matching protected construction lineage/actor/purpose,
but it is not a canonical physical-writer assignment or a Workspace write Lease.
CT98 has no committed joint continuation that could supply that missing mapping.
A bare native CT07 merge can still accept a matching-head, independently permitted
candidate after this construction's parent has become suspending and its Resource
has been revoked: native CT07 owns CAS/merge policy, not this parent lifecycle.
A failed bounded check_use alone cannot be relabeled Workspace fencing evidence.

The reachable safe finite addition is an explicit protected, denial-only merge
entry on the existing CT98 owner. member02 immediately disallows new subtree work
on request-suspend. Derive the genuine current suspending parent and require the
same exact logical ownership claim plus the selected native Workspace construction
and produced target. Then native-validate the proposed merge on a disposable copy
and reject the actual write at this adapter. This supplies a specific enforced
protective refusal, not a new Resource permission or whole-owner fencing proof.
No raw CT07 or other entry is automatically upgraded.

## Scope, invariants and API

Add only Model.fenced_workspace_merge(identity, ownership, consumer, envelope).
It is denial-only for a committed CT98 A and the exact Workspace state produced
by that source's single fork. It reuses fencing_provenance for genuine current
parent/activation/revocation and its exact {parent, ownership, fencing} claim.
Require actual pinned native WorkspaceModel, bound its full owned state before
copying, and compare every state field to the validated construction owner using
the existing typed comparator. CT07 snapshot alone omits identities/bindings/
replays and is insufficient. No caller state/report/cached head is accepted as
proof of this source.

Reuse the existing CT92/96 _workspace_request for merge shape, same full Principal
lineage, actor/purpose, fresh identity, source closure and current source; require
target_id to be the actual produced fork target. Native WorkspaceModel.apply on
a disposable complete copy must validate all original identity_cut, reference,
predicate order/currentness, source/contribution/result coverage, merge policy,
CAS and idempotency rules. Only a genuine merged successor on that copy qualifies
a scoped refusal. Native conflict, independent rejection, malformed/corrupt or
unrelated inputs cannot produce a receipt. A copy is not the live/source owner;
no actual consumer apply, record, head, binding, observed ID or replay change is
permitted. Never roll back another owner's native transaction. Propagate a failed
native trial without issuing a successful refusal observation.

The detached bounded receipt binds current parent/ownership/activation, original
Resource provenance/intent, exact produced Workspace head and source/cut/policy/
lineage/actor/purpose, full original seed/fork basis, command/envelope digests and
the native trial result digest. Mark the trial explicitly counterfactual and the
actual Workspace unapplied. Status is protective denial, reason parent-suspending.
All grants remain false, old_owner_fenced_proof stays null, and all prior unresolved
dimensions plus the absent Workspace-write-Lease binding remain explicit. Matching
construction state is not physical assignment; the Resource intent is never
expanded to cover merge. No receipt is persisted and no actual merged successor
is published or presented as authoritative/current.

All preexisting runtime functions, fields, transitions, resolver outputs and
failure/idempotency/knowledge semantics remain unchanged. No new Model, candidate,
Schema, owner, journal, cache, durable decision, dependency or generic write API.
Retain78 CT98 segments/32MiB,19 downstream segments/16MiB and every native limit.
Launcher inventory19 becomes21; smoke remains the same3. Only exact three changed
CT98 source hashes change in downstream pins; its runtime/launcher/tests remain.

## Alternatives and validation

Reuse native CT07, CT92/96 request binding and CT106 provenance. A new Workspace
service/Lease Schema would duplicate native ownership and invent an unprovided
producer. Treating CT97's technical intent as merge permission expands bounded
use. Calling live apply and undoing it would cross the existing single-writer
transaction boundary. A hand-coded merge validator would diverge from native CAS,
closure and predicates. A complete disposable native trial preserves those
checks without a live effect. No package/service/SDK or compatibility layer is
introduced; all tooling is already admitted.

Keep all19 original CT98 test methods and helpers unchanged. Add two methods and
one shared test builder at most. First prove a matching actual native merge on a
disposable Workspace succeeds while the same genuine parent is suspending and its
Resource is revoked; this is native admissibility, not BP01 permission. The native
source is unchanged from the baseline. Then use a real native call spy to prove
only the disposable owner is applied, actual source/consumer/full raw inputs and
envelope remain unchanged, receipt is exact/detached/deterministic/no-grants,
original bounded Resource operations remain, and full raw source rebuild repeats
the denial. No fake positive, weakening or omitted complete-state assertion.

The second method covers missing/B-only identity, wrong parent/ownership/anchor,
wrong native type, foreign/corrupt complete Workspace state including hidden caches,
foreign target/lineage/actor/purpose/source, read/fork, reused identity, malformed
request, stale CAS/native conflict, denied or stale independent predicates, invalid
coverage, unexpected native success/misreport and native exceptions/clone-commit
then lost response. No unrelated failure becomes a receipt or a live write.
Negative sentinels are negative-only; actual positive/native trial paths run real
pinned code. Fault hooks are simulated native cases, not process/power-loss proof.

Fresh current/no-Git CT98 selected3 each: both new methods and the existing complete
raw rebuild/resolve/corrupt-journal method. Original19 methods/helpers and all old
runtime functions are checked unchanged by AST; other18 keep prior-scope evidence,
including CT111 live-knowledge/resolver tests. No fresh full21 run is claimed.
Fresh downstream genuine lifecycle selected1 each tree validates updated locks;
its20 methods remain unchanged, not a new full20 run. Broaden only for actual
changes/failures or unresolved concerns. Native controls are part of the new
selected methods; no unrelated full native suite rerun is required.

Use admitted isolated offline Python3.13.16 Darwin arm64, actual tool/source and
whole accepted Blueprint checks. Verify paths/links/AST, exact three pins, bounded
shape, whitelist and git diff --check. Freeze nonreport bytes before actual tests
and exact-candidate dual review; only five closing reports may change afterward.
Principal personally checks all changes/call chains/assertions/real logs/exits and
closes reviewer conditions. Record native child/parent/tool exits, tested bytes
and environment in owned scratch; elapsed/partial output is not a pass. Commit
closing reports, nonforce push/fetch, verify HEAD/origin/FETCH_HEAD equality,
ahead/behind0/0, tracked/index clean and all owned commands/writers ended.

## Whitelist, stops, rollback and risks

Write only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/{CT112_REVIEW.md,CT56_COMPOSITION_GAPS.md},
spec/contract/candidates/parent_revocation_suspension_v1/{validate_suspension.py,
run.py,tests/test_suspension.py,README.md,ENCODING.md},
spec/contract/candidates/protective_intent_v1/pins.py and owned
plans/contract_foundation/.checks/ct112-20261022*/. Five closing reports are STATUS,
plan index, this plan, CT112_REVIEW and CT56 gap register. Preserve all prior
scratch, user work, upstream/Blueprint/fixtures/AGENTS/tools/config/credentials.

Stop affected work on input/authority drift, a live Workspace apply/mutation,
negative permission relabeled positive, unrelated native failure receiving a
receipt, lost native CAS/guard/state checks, new stored state/budget, scope/owner
confusion, invalid evidence or unclosed required finding. Material scope/input/
validation changes require updating this plan before further implementation.
Preserve reviewable diff; rollback uses an explicit new commit/indexed slice,
never shared-history rewriting or unrelated user cleanup.

No physical owner/Workspace writer assignment, actual Workspace write Lease,
producer authentication, generic fork/merge enforcement, all-write coverage,
complete Lease/effects, checkpoint/confirm-suspend/resume, durable refusal,
transport/persistence/concurrency, full Run/global latestness or higher Contract/
Application/Gate/production maturity. The rejected proposal is native-admissible
under protected fixture inputs only. This finite gate does not make bare CT07 a
protected endpoint or close the original BP04 whole-owner fencing gap.

## Verified current result, deviations and remaining risks

All three finite phases are complete; no item remains inside this slice.
Fresh current/no-Git CT98 selected3/3 each (4338.281s/4323.986s) and genuine downstream
selected1/1 each (2193.719s/2223.365s) passed with actual native/parent/tool exits0.
Both uninvolved exact-source reviews reported P1/P2/P3=0/0/0; principal checked
all conditions and five closing reports. Original19 methods/helpers/all old
runtime functions, bounds and no-grants remain; no fresh full21/20 run is claimed.
The audit narrowing to BP01 denial-only is the only scope adjustment, made before
Contract writes; no unrecorded deviation or required finding remains.

Detailed current verification and review conclusions are in the
[CT112 review](contract_foundation/CT112_REVIEW.md). The authority/physical writer
and Workspace-write-Lease mapping, other entry enforcement, complete coverage,
checkpoint/suspension and all other non-goals above remain unresolved.
