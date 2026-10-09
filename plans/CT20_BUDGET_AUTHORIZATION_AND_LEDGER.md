# CT20 Budget authorization and ledger

## Status and phases

`accepted / budget-authorization-ledger-slice-closed`. All three phases are
complete; this slice has zero remaining items. The new-attempt consumption Major
is repaired, revalidated and closed by both independent re-reviews (each 0/0/0).
The owner authorized repository
implementation, validation, independent review and local commits. Push is deferred.
The clean execution baseline is held only in the active task context.

1. Lock accepted inputs and index the bounded profile.
2. Implement Budget decisions and exact BP04 application; validate current/no-Git.
3. Independently review the exact candidate, repair findings and record acceptance.

## Authority and scope

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member05 accounting identity, Budget authorization/ledger separation,
Settlement reopen consumption, BP04 application and failure obligations;
ADR-BP03R1-002-R1; member00 identity/lineage, member01 fact/transaction ownership,
member08 immutable/current/publication/accounting application. Pinned CT15 and
CT18 supply executable authorization and bounded replay machinery, not architecture.

BP03R1 Budget owns authorization, reserve/consume/release and adjustment meaning.
BP04 applies the exact Entry, claim and watermark atomically and owns application
observations/reconciliation. BP03 operation authorization, commercial facts, BP04
capacity and Settlement remain separate. Settlement inputs are protected fixture
inputs consumed here; their issuance belongs to F04.4.

## Design and alternatives

Reuse admitted JSON Schema/JCS and actual CT15 authorization replay via pinned CT18
mechanics. Generic transaction stores and journals provide persistence/ordering,
and numerical libraries provide arithmetic; none defines Budget authority or
causal limits. A finite domain oracle supplies those missing checks without
selecting a database, accounting product, new framework or dependency.

Principal-only profile: one exact dimension/unit per non-recycled account,
nonnegative fixed-scale quantities, 12 coefficient digits, no conversion. Account
and policy revisions are protected, time-bounded inputs; the oracle owns applied
Budget heads. Authorization checks the actual current CT15 decision and its full
input chain. CT15's protected Budget predicate remains an independent applicability
input; it is neither this authorization nor a reservation, and CT20 outputs are
never fed back into it. Full bidirectional owner composition is deferred.

One reservation per used authorization slot (account/operation). Exact account
head/watermark CAS and an allowed-decision hold serialize all account mutations.
Pending, unknown and proven-not-applied hold that decision until exact application;
no replacement decision, timeout or retry frees funds. Reserve increases held
amount; consume transfers held to consumed; release transfers held to available
only with governed proof consumption cannot occur. Dispatch alone proves neither.

Append-only corrections/reversals target an applied original transition Entry in
the same reservation and adjust that transition's effective quantity. No target
may go negative; held, consumed, released, account limit and authorization maximum
are checked together. Increasing consumption/release requires exact governed proof;
decreasing a reservation also requires non-consumption proof because it restores
availability, regardless of whether encoded as correction or reversal.
decreasing consumption returns quantity to held, not available. Reversal magnitude
is positive; correction delta is signed and nonzero. Account/policy identity,
observed high water and closure knowledge survive replay and omission attempts.
Closed Settlement scope requires an exact opened reopen input; open status cannot
erase previously observed closure. Application outcomes stage Entry/claim/watermark,
publication and knowledge together; serial fixture atomicity is not a storage claim.

Every newly created BP04 attempt, including a proven-not-applied retry, must
consume the original decision's current referenced inputs and deadline. A failed
check records an unresolved consumer request and its observed knowledge, retaining
the hold and prior application without a new attempt/Entry or Budget decision.
Pending/unknown report/reconciliation continues the same existing attempt and its
exact accepted effect. Tests must cover revocation/expiry/proof drift before first
begin and retry, omission after unresolved, historical replay/recovery and exact
already-started convergence. This implements member08's existing action boundary;
it adds no new authority input or write path.

## Non-goals

No Blueprint/upstream/tool changes, commercial balance/billing, capacity allocation,
dispatch/execution authority, Usage issuance, Settlement issuance/no-usage/closure,
conversion, shared/multi-principal accounts, distributed persistence, complete owner
composition, Application, platform Gate or production/financial correctness.
No network, install, environment replacement or feasibility rerun.

## Ownership and allowed paths

Main owns core/schema/docs/integration. A test-only implementation agent may own
tests/fixture index after handoff. Independent reviewers are read-only and receive
the exact committed candidate. No recursive delegation. Manual Python: `-I -S -B`.

- STATUS.md
- plans/README.md
- plans/CT20_BUDGET_AUTHORIZATION_AND_LEDGER.md
- plans/contract_foundation/CT20_REVIEW.md
- spec/contract/candidates/budget_v1/README.md
- spec/contract/candidates/budget_v1/ENCODING.md
- spec/contract/candidates/budget_v1/catalog.json
- spec/contract/candidates/budget_v1/schemas/budget.schema.json
- spec/contract/candidates/budget_v1/fixtures/cases.json
- spec/contract/candidates/budget_v1/run.py
- spec/contract/candidates/budget_v1/validate_budget.py
- spec/contract/candidates/budget_v1/tests/test_budget_contract.py

Owned temporary exports are under `plans/contract_foundation/.checks/ct20-*` and
removed at closeout. Prior candidates, Blueprint and tool bytes stay unchanged.

## Validation and stops

Cover independent authorization predicates, account/policy/lineage/dimension/unit
binding, final-amount and consume/release races, maximum/limit arithmetic, release
proof, adjustments and over-release/reversal, negative/current successors, expiry,
revocation, closure/reopen, idempotency, unknown/reconciliation, atomic late failure,
source/currentness conflicts, historical replay and detached recovery.
Run current/no-Git fixtures/tests, CT15 regression, actual path and source/tool byte
checks, links and `git diff --check`. Independent security/reliability and semantic
reviews inspect the exact candidate after writers stop. Stop affected work for
authority gaps, input drift, invalid evidence, unclosed findings or unsafe effects;
update this plan before material scope/input changes.

## Rollback, deviations and remaining risks

Preserve reviewable diffs. Committed repairs use new explicit commits. No deviations. Initial current/no-Git each passed 32 tests and 28 scenarios; CT15 regression passed
61 tests and 14 scenarios. All 233 exported spec files and four tracked tool inputs
were byte-identical before/after validation, and owned export scratch is removed.
Main self-check repaired the reservation-decrease release-proof gap; regression
tests cover both negative correction and positive reversal, inappropriate proof,
exact application, replay and recovery. The new-attempt consumption Major is also
repaired: every new attempt checks current inputs and the original deadline; failed
consumption persists unresolved knowledge without a new attempt; already-started
pending/unknown converges unchanged. Corrected current/no-Git each passed 36 tests
and 32 scenarios; all 237 source/export files stayed byte-identical, and scratch
was removed. Independent security/reliability and semantic re-reviews each
concluded 0 blocker / 0 major / 0 minor and closed the initial finding. Security
independently ran 32 fixtures; semantic independently ran 32 fixtures and 36 tests.
All reviewer processes exited. No open findings remain. This slice is closed.
Protected synthetic inputs do
not establish authentication or complete external knowledge. Serial replay does
not prove distributed transaction safety. After this slice, F04.4 Settlement and
the remaining separately planned Contract/Application work are still outstanding.
