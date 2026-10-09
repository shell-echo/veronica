# CT20 finite encoding

## Authority and executable inputs

Architecture is only the accepted r27 package pinned by `run.py`. `catalog.json`
contains exact sections/bytes of member00 identity, member01 ownership, member05
Budget/Settlement/application obligations, ADR-BP03R1-002-R1 and member08
immutable/current/accounting application. `check_source()` compares them and the
pinned upstream catalogs. Prior Blueprint packages are not content dependencies.

CT18 machinery supplies bounded JSON, closed Schema, exact references, current
views, all-or-none staging and actual CT15/CT14/CT02 replay. CT20 has no upstream
Usage history and emits no Usage facts. The immutable source base binds the exact
commercial and operation-authorization histories. No caller-supplied head replaces
the owned journal. Schema validation is offline Draft 2020-12 with local references
only; all manual Python invocations use `-I -S -B`.

## Requests and owners

| Request | Sole owner and finite result |
|---|---|
| `authorize` | BP03R1 Budget: `authorized`, `denied`, `unresolved`; binds account/policy, actor/lineage, operation/WorkOrder/AgentRun, current BP03 authorization, dimension/unit, maximum, deadline, source cut and expected head/watermark. |
| `transition` | BP03R1 Budget: `reserve`, `consume`, `release`; `allowed`, `denied`, `unresolved`; exact authorization or reservation plus governed proof. |
| `adjust` | BP03R1 Budget: `correction` or `reversal`, exact original transition target/current account head and governed proof; same outcome vocabulary as transition. |
| `begin-application` | BP04: immutable attempt and pending application of one allowed decision. |
| `report-application` | BP04 protected observation: applied, not-applied or unknown. |
| `reconcile-application` | BP04 protected reconciliation bound to the exact unknown application, attempt and original observation. |

Each decision stores its complete request, prior decision, exact event/Digest,
idempotency, source base and normalized effects. Negative decisions also advance
the unique decision head and require expected-current successors. The account
decision chain can alternate transition/adjustment kinds without recycling a
kind's identity/revision. Budget authorizations have a distinct account/operation
slot; after reservation application that slot cannot mint a second reservation.
Before use, a successor may refresh an authorization after head drift, always
requiring its exact previous decision. Authorization itself does not lock funds.

All public result grant flags are false; `fixture_conformant` means only finite
oracle acceptance. `authorized` is a Budget decision, never operation/dispatch
permission. Protected `budget-rule` binds the exact semantic request and may allow,
deny or remain unknown. Missing/stale/conflicting authority, current authorization,
proof, deadline, quantity boundary or Settlement applicability yields unresolved;
malformed input, CAS conflict, identity rebinding and idempotency conflict reject
atomically. Neither path issues a positive decision or changes the ledger.

## Account identity, arithmetic and causal chains

Account identity permanently binds principal lineage/actor and exact dimension/unit.
Policy identity binds the same account identity; revisions bind their immediate
predecessor. Revocation observed at any supplied version cannot be erased by
omission or a later active payload. Currentness validates unique heads, highest
supplied revision, persistent observed high water and semantic-slot identity.
One policy slot exists per account, and one authority slot per scope. Changing
dimension/unit or restoring a revoked identity is outside this finite profile.

Coefficients are decimal strings with at most 12 digits, scale 0–9. No float,
exponent, implicit conversion or negative zero is admitted. Transitions and
authorization require positive magnitudes. A correction is signed nonzero;
a reversal is a positive magnitude subtracted from its target's effective amount.
All resulting totals must remain within the same bounded nonnegative domain.

For each reservation, held = reserved − consumed − released. Account used is
the sum of reserved − released across its reservations, and cannot exceed the
current policy limit. Reserved cannot exceed the original authorization maximum.
Reserve adds held; consume moves held to consumed; release moves held to available.
An adjustment targets one original reserve/consume/release Entry and modifies its
effective quantity without editing any record. Effective quantity cannot become
negative. Decreasing consume returns held, not availability; decreasing reserve
can only remove still-held quantity and also requires non-consumption proof.
Increasing release requires exact governed
non-consumption proof, increasing consume requires governed consumption proof;
other adjustment directions require explicit governed-adjustment evidence.

Account-wide Entry/head and watermark CAS serializes every mutation. A current
allowed decision is a hold even before BP04 begins. Competing mutations cannot
replace it when pending, unknown, or proven not-applied. A not-applied result
permits only the same accepted decision's next attempt. This restrictive finite
profile has no cancellation/abandonment escape; unresolved holds remain visible.
Each new attempt, including a proven-not-applied retry, must begin before its
original decision deadline and revalidate all referenced current inputs, proof,
operation authorization and exact unchanged effects. A failed check returns
`application_outcome=unresolved` for the consumer request, commits its event,
journal and observed knowledge, and retains the hold and prior application. It
creates no attempt, Entry or replacement Budget decision. This is a failed
consumption check, not an application observation or a new ledger outcome.
Omitting a newly observed revoked/high version cannot restore the old input.
Same-idempotency retry returns that historical unresolved result. A new request
still requires all current inputs. Already pending/unknown report/reconciliation
converges the same started attempt's exact accepted effect without issuing a
fresh authority grant. It never widens quantity or changes predecessor.

## Settlement and BP04 consumption

Open status is sufficient only if no closed status for the account/operation has
ever been observed. Otherwise exact closed status plus a current `opened` reopen
is required. Reopen binds account/operation/lineage, scope revision, source cut,
current head and watermark. CT20 consumes this protected assertion; it cannot
issue closure, reopen, zero usage, finalization or commercial settlement.

Application payloads contain no caller-selected quantity or Entry. Only the exact
allowed decision supplies effects. Applied commits immutable Entry, application
claim, incremented account watermark, application result and publication intent
together. Any late failure rolls back facts, heads, high water, bindings, journal
and replay result together. Unknown creates no Entry/claim/watermark and retains
the hold. Reconciliation cannot replace the unknown's original observation.

Same owner/idempotency and exact request Digest returns a deep copy of its historic
result before newer-knowledge checks. Self-contained schema, source base, database
Digest/reference/lineage and input cut are still checked. New requests must preserve
all previously observed lineage and currentness. Repeated applied decisions return
their own old Entry/claim/watermark rather than the account's newest watermark.
Recovery replays the same fixed upstream and bounded CT20 journal, including
negative decisions, observed closure/revocation and uncertain applications.

## Limits and deferred proof

At most 64 protected rows, 64 CT20 events, 512 KiB per envelope and 8 MiB per CT20
journal; nested CT15 is separately bounded. Primitive records retain CT01's 64 KiB
JSON limit. At capacity the oracle rejects, never truncates or selects inputs away.
Protected rows are synthetic authenticated-owner assertions for tests. They do not
prove real authentication, complete external evidence, distributed serializability,
storage durability, Settlement ownership implementation or financial correctness.
Full Contract/Application integration remains separately planned.
