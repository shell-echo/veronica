# CT21 Settlement closure, reopen and attestation

## Status and phases

`accepted / settlement-closure-reopen-attestation-slice-closed`. All three phases
are complete and this slice has zero remaining items. Independent security/reliability
and semantic reviews each concluded 0 blocker / 0 major / 0 minor.
Owner authorized implementation, verification,
independent reviews and local commits; push remains deferred. The clean execution
baseline is retained only in task context.

1. Lock authority and index the finite profile.
2. Implement and validate current/no-Git Settlement semantics and BP04 application.
3. Review the exact committed candidate independently, repair and close this slice.

## Authority and scope

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member05 accounting identities, Settlement and BP04 failure obligations;
ADR-BP03R1-003-R1; member00 identity/lineage, member01 ownership, member08 immutable
current decisions, action-boundary consumption and atomic accounting application.
Pinned CT18/CT19/CT20 supply executable history validation, not architecture.

BP03R1 Settlement owns scope revision, closure request/decision, reopen,
finalization and no-usage semantics. BP04 owns exact application attempts,
observations, reconciliation and atomic successor/claim/watermark publication.
Usage, Budget, operation authorization and commercial settlement remain independent.

## Design and alternatives

Reuse admitted JSON Schema/JCS and existing owner replay. Generic event stores and
transaction libraries can order/persist facts but do not define closure authority,
source completeness or accounting absence. A bounded domain oracle fills only
those gaps; no new dependency or storage implementation is selected.

One principal, one exact operation/WorkOrder/AgentRun, one scope identity with
explicit immutable revisions. Scope includes exact Usage dimension/unit and Budget
account/dimension/unit sets, required source classes, waiting and late policies.
Protected policy/scope/cut inputs have currentness, identity and time checks.
Actual CT19 (including inherited CT18) and CT20 histories determine pending
accepted decisions, application state, Entry chains, watermarks and reservations.
A protected joint reconciliation cut binds both exact history digests; two replayed
histories alone do not assert a real atomic snapshot. Required operation/dispatch
and source closure, observation coverage, waiting evaluation and absence proof
remain explicitly protected synthetic owner inputs.

Successor imports must preserve all CT18/CT19/CT20 journal prefixes. CT18 may
advance only before a CT19 adjustment journal exists; a nonempty CT19 journal locks
its CT18 base. This permits original application reconciliation without rebasing
already-consumed causal history. Before any closure, imports support convergence. After closure,
only an applied opened reopen permits an import; the old closure remains immutable.
Import gating consumes Settlement authority but does not manufacture the upstream
protected reopen adapters or authorize their requests. Complete bidirectional owner
composition remains deferred. A reopened scope cannot reclose before consuming a
strict successor accounting cut. Late evidence with no original Entry remains
eligible only for the upstream late-original path, never a fabricated correction.

A positive Settlement decision holds the shared scope head until BP04 applies the
exact successor, claim, watermark and publication atomically. Negative decisions
advance their own decision head only. Reopen/finalization compete on the same
expected current closure and hold. No-usage requires governed absence under current
policy, closed cuts and no Entry; telemetry/zero/timeout/empty query do not suffice.
New BP04 attempts (including not-applied retries) revalidate exact current inputs;
already pending/unknown attempts reconcile unchanged. Histories and knowledge are
bounded and survive detached replay. Fixture atomicity is not durable storage.

## Non-goals

No Blueprint/upstream/tool changes, billing, commercial balances, source collection,
real authentication, dispatch, production ledger, distributed transactions, complete
owner composition, Application, Gate or production readiness. No install/network,
feasibility rerun or environment replacement.

## Ownership and allowed paths

Main owns core/schema/docs/integration. Test implementation agent owns only tests
and fixture index after explicit handoff; independent reviewers remain read-only.
No recursive agents. Every manual Python launch uses `-I -S -B`.

- STATUS.md
- plans/README.md
- plans/CT21_SETTLEMENT_CLOSURE_REOPEN_AND_ATTESTATION.md
- plans/contract_foundation/CT21_REVIEW.md
- spec/contract/candidates/settlement_v1/README.md
- spec/contract/candidates/settlement_v1/ENCODING.md
- spec/contract/candidates/settlement_v1/catalog.json
- spec/contract/candidates/settlement_v1/schemas/settlement.schema.json
- spec/contract/candidates/settlement_v1/fixtures/cases.json
- spec/contract/candidates/settlement_v1/run.py
- spec/contract/candidates/settlement_v1/validate_settlement.py
- spec/contract/candidates/settlement_v1/tests/test_settlement_contract.py

Owned temporary exports: `plans/contract_foundation/.checks/ct21-*`; remove at
closeout. All other tracked bytes stay unchanged.

## Verification, stops and rollback

Test exact lineage/scope/policy/currentness, all closure blockers, missing source
past waiting expiry, no-usage false positives, applied and unapplied accounting,
Budget open reservations, late evidence/reopen, strict successor import, subsequent
closure, reopen/finalization races, negative decisions, idempotency, unknown/retry,
input expiry/revocation, atomic failure, replay and detached recovery. Run current
and no-Git tests/fixtures and relevant CT19/CT20 regressions, path/link/source checks
and git diff --check. Independent security/reliability and semantic reviewers inspect
the exact committed candidate after writers stop. Stop affected work for authority
gaps, drift, invalid evidence, open findings or unsafe effects; update the plan
before material scope changes. Preserve reviewable diffs; committed repairs use new
commits, never rewrite shared history.

## Deviations and remaining risks

Input refinement: successor import includes CT18 before CT19 consumes its base;
this corrects the initial fixed-CT18 profile limitation. Implementation and
current/no-Git verification are complete: each passed 35 tests
and 17 scenarios. CT19 31 tests and CT20 36 tests also passed unchanged. All 245
source/export files stayed byte-identical; owned export scratch is removed.
Independent security/reliability and semantic reviews each concluded 0/0/0, with
no open findings. Security independently ran 17 scenarios and finalization/reopen
policy/hold probes; semantic independently ran 35 tests, 17 scenarios, both CAS
race directions and all after-finalization policy outcomes. All processes exited.
The reviewed implementation is locally committed; final closeout changes only
ProjectControl documentation. Protected cut completeness/absence is a fixture
trust assumption, not live collection or authentication. Complete upstream/downstream
owner composition and remaining separately planned Contract/Application work remain
outside this slice.

Next: independently plan F05.1 classification/handling against accepted r27
member06 and ADR-BP03R2-001-R1. Complete Contract and Application remain outstanding.
