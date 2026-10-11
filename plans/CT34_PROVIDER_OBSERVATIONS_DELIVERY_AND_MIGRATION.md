# CT34 Provider observations, delivery and migration

## Status and phases

`accepted / provider-convergence-slice-closed`. F07.5 was indexed before Contract
writes. Authority/reuse investigation, implementation, verification and independent
review are complete; zero slice items remain. The finite candidate is committed
locally. Execution baselines remain task context only; no push was performed.

## Authority and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member08 Provider convergence/delivery/migration and failure obligations,
ADR-BP04-005-R1, member00 canonical/lineage rules, member01 fact/transaction
ownership, member03 Artifact identity/eligibility, member04 authorization
contraction and member06 classification/handling direction. Launch verifies the
complete accepted package. Pinned CT32/CT11 and their existing primitives are
reuse inputs, never architecture sources.

Provider Convergence Authority owns protected callback/poll observations,
physical delivery facts and migration decisions/results. Dispatch Reliability
alone derives dispatch outcomes. Artifact Authority alone owns content identity
and eligibility. BP03 handling precedes final authorization. Resource Lifecycle
alone issues Lease/fencing; BP01 alone owns recovery/continuation.

## Scope and design

A finite fixed operation/scope/Provider profile, one immutable Artifact content
revision/recipient/destination, one resumable delivery attempt and one migration
from a fixed source Binding to a fixed target Binding. Records bind exact versioned
references and the complete config. Protected current predicate projections bind
each command; revision rollback/rebinding and stale fencing reject atomically.

Callback/poll observations include operation/attempt, Provider/configuration,
endpoint or cursor, authentication, protected source identity, sequence, payload
Digest and observed time. Pre-registration observations remain pending. Duplicate
payloads are idempotent; conflicting payloads remain distinct and marked. Actual
CT32 registration/observation adapters verify exact sources and call unchanged
CT32 APIs; CT34 never writes its outcomes. Late evidence survives negative guards.
A complete conflicting Provider cut is marked for Dispatch convergence and blocks
the narrow CT32 adapter: CT32 cannot encode every same-signal payload conflict,
and no false signal is invented to force its reducer.

Delivery checks exact Artifact bytes/Digest/length and an immutable canonical
range partition. Start/resume consumes current eligibility, handling, authorization,
capacity/backpressure and Lease projections; a directed start also calls actual
CT11 delivery.check. Receipts distinguish progress/partial/final; contiguous ordered
closure and full content validation are necessary. Resume binds prior chain and
expected next range. Disconnect, exhaustion, cancel, conflicting receipts and
cleanup failure remain explicit. Late bytes remain observations after cancellation
without reviving authorization or eligibility; cleanup never deletes delivery facts.
Control observations bind the exact preceding accepted control reference (null
only for the first); stale success cannot clear a newer cleanup failure. This
protected causal cut is an input premise, not receipt-time ordering. An early
final observation before the last range is retained as conflicting evidence.

Migration starts unknown. Source cut, recovery input, operation/resource/Artifact,
source/target Bindings and exact source generation/token are immutable. Explicit
reconciliation consumes a complete protected result cut plus a protected Resource
Lifecycle handoff proving source retirement and the exact greater target fence.
Unknown/failed migration enables neither side. A successful current decision
selects only the target route; old and new tokens cannot both pass the finite route
predicate. Only exact current reconciled success yields a BP01 recovery-input
candidate, never a BP01 state change. Duplicate/response-loss replay creates no
second migration or restored authority.

## Reuse comparison and limits

Reuse admitted JSON Schema/JCS, CT07 immutable records/CT02 lineage, actual CT32
observation consumption and CT11 delivery prerequisites. Existing object storage
multipart/range transfer and durable workflow engines are Blueprint infrastructure
candidates; their upload receipts, cursors and timers cannot supply Veronica owner
facts or independent BP03 decisions. The missing owner oracle is finite and does
not duplicate a general transport/storage/workflow framework. No dependency or
infrastructure selection is made.

CT07 recovery uses older binding/lease/fencing reference vocabularies, distinct
from current provider-binding/resource-lease/token encodings. No accepted mapping
is invented and neither CT07 nor CT06 is changed. Full BP01 recovery composition,
CT33 migration handoff composition, complete BP03 owner composition, global resource
fencing, source authentication and complete/current upstream journals remain
separate work or protected-input premises. CT32/CT11 directed seams do not make
standalone downstream history proof of the richer CT34 source.

## Non-goals

No live callback authentication, byte transport, object storage, real Provider
migration, distributed concurrency/durability, clock scheduling, global token
revocation, new Artifact identity/eligibility, BP02 completion, BP01 recovery,
capacity policy, Blueprint/dependency/tool changes, feasibility rerun, full Contract
or Application. Fixed finite raw bytes/ranges are tests, not a large-file service.

## Paths and writers

Main owns core/schema/launcher/catalog/docs and integration. A scoped delegate may
own only tests/fixtures after handoff; reviewers are read-only, no children.
Whitelist:

- STATUS.md
- plans/README.md
- plans/CT34_PROVIDER_OBSERVATIONS_DELIVERY_AND_MIGRATION.md
- plans/contract_foundation/CT34_REVIEW.md
- spec/contract/candidates/provider_convergence_v1/README.md
- spec/contract/candidates/provider_convergence_v1/ENCODING.md
- spec/contract/candidates/provider_convergence_v1/catalog.json
- spec/contract/candidates/provider_convergence_v1/run.py
- spec/contract/candidates/provider_convergence_v1/validate_provider_convergence.py
- spec/contract/candidates/provider_convergence_v1/schemas/provider_convergence.schema.json
- spec/contract/candidates/provider_convergence_v1/tests/test_provider_convergence_contract.py
- spec/contract/candidates/provider_convergence_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct34-*` only.

## Validation and acceptance

Validate JSON/AST, paths/whitelist, links and git diff --check. Test pending
registration, duplicate/conflicting/reordered/lost observations, actual CT32
consumption, current CT11 prerequisite refusal, exact content/range/cursor closure,
disconnect/resume, capacity exhaustion, cancel then final bytes, cleanup failure,
stale/mismatched migration fences, unknown/failed/success, dual-token refusal,
CAS/idempotency/restart/corruption and before/after-commit failures.
Review regressions cover complete source-key payload conflicts including cross-
attempt reuse, current negative/backpressure predicates on both routes and recovery,
stale cleanup-success replay with either wrapper, and early-final closure refusal.
Current/no-Git tests/fixtures must use identical final runtime bytes and the
separately admitted tool root; no environment copy. Run relevant unchanged CT32
and CT11 regression. Manual Python uses -I -S -B. Independent security/reliability
and semantic reviews must close findings on exact candidate commits.

Final current checkout and no-Git snapshot each passed **38 tests / 38 scenarios**.
Unchanged CT32 **40 tests** and CT11 **37 tests** passed. All **349** committed
runtime files matched before/after execution; paths, JSON/AST, local links and diff
checks passed. Owned exports were removed and test/reviewer commands ended.
Independent security/reliability and semantic final reviews each returned **0/0/0**.
See [review](contract_foundation/CT34_REVIEW.md).

## Stop, rollback, deviations and remaining risks

Stop affected writes on authority/scope/input drift, invalid tools/evidence,
unexplained worktree changes or unclosed required findings. Update this plan
before substantive scope/input changes. Preserve reviewable diff; rollback uses
new explicit commits, never shared-history rewrite. Independent review identified
three Major and one Minor findings: source-key conflict completeness, stale cleanup
success, current route predicates and early final evidence. All are closed after
one concentrated correction, final verification and exact-candidate re-review.
The control input gained causal predecessor binding through a prior plan update;
the final reference id bound also accommodates actual CT11 canonical identities.
No authority or ownership scope was expanded.
Finite source trust, normalized seams and missing durable/global owner composition
remain limits even after slice acceptance. Repository checks are not platform Gates.

Next independently plan F07.6 capacity reservation and bounded fairness under
member08 and ADR-BP04-006-R1. Later work, full Contract and Application are not
represented as a fixed number of remaining implementation steps.
