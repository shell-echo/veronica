# CT34 review and verification

Status: `accepted / provider-convergence-slice-closed`. Zero slice items remain.
Repository checks and review are not platform Gates or maturity grants.

## Delivered boundary

The [plan](../CT34_PROVIDER_OBSERVATIONS_DELIVERY_AND_MIGRATION.md) locks accepted
r27 member08 and ADR-BP04-005-R1. Provider Convergence owns protected callback/poll
observations, governed physical delivery facts and migration decisions/results.
Dispatch outcomes, Artifact identity/eligibility, BP03 handling/authorization and
BP01 recovery remain separate owner facts. Actual unchanged CT32 registration and
observation consumption and CT11 delivery prerequisites are exercised. No accepted
Blueprint, upstream candidate, dependency or environment was changed.

## Final verification

- Current checkout: **38 tests and 38 scenarios** passed.
- No-Git snapshot: **38 tests and 38 scenarios** passed using the separately
  admitted original tool root; no environment was copied.
- Unchanged CT32 regression: **40 tests** passed; unchanged CT11: **37 tests**.
- All **349** committed runtime files matched source/export bytes before and after
  execution. JSON/AST, local links, physical paths/whitelist and diff checks passed.
- Test and reviewer commands ended; owned temporary exports were removed.

Coverage includes pending registration, duplicate/conflicting/reordered Provider
evidence, real CT32 consumption, current CT11 prerequisites, content Digest/length,
range/receipt/cursor closure, disconnect and EOF resume, capacity/backpressure,
cancel/revoke and late bytes, cleanup failure, migration unknown/failed/succeeded,
exact handoff and fencing, old/new token exclusion, current recovery-input predicates,
CAS/rebinding/idempotency, typed reconstruction and both atomic failure windows.
CT32 response loss preserves its committed result without mutating the CT34 owner.
Every fixture grant flag remains false. These are finite serial tests, not real
transport, migration, distributed execution or durability.

## Independent review closure

Initial security/reliability review found 0 Blocker / 3 Major / 1 Minor; semantic
review found 0 Blocker / 1 Major / 0 Minor, sharing the route-predicate issue.
One concentrated correction closed all four unique findings:

- Complete source-key payload variants, including time/authentication changes and
  cross-attempt reuse, now block the narrow CT32 projection for every affected attempt.
- Control evidence binds the exact current predecessor. Replaying old cleanup
  success in a new command or wrapper cannot clear a later failure; the exact original
  command returns a historical response without changing current state.
- Both source/target routes and recovery-input consumption require all five current
  positive predicates and absence of backpressure.
- An early final range is retained as conflicting evidence, cannot advance the
  receipt chain and cannot later be hidden by an otherwise complete chain.

Five new regression methods cover these corrections. Independent final
security/reliability and semantic reviews of the same committed implementation each
reported **0 blocker / 0 major / 0 minor**. Neither reviewer implemented the slice
or wrote files. The security reviewer independently ran the five added tests via
the admitted isolated launcher boundary; the semantic reviewer inspected the
implementation, assertions and authority alignment. Neither repeated the full suites.
No finding remains open. Causal control input was added after the plan was updated;
the reference id limit also preserves real CT11 canonical identities. No ownership
or authority expansion was introduced.

## Remaining limits and continuation

Protected input authenticity, completeness and currentness remain explicit premises.
The profile has one fixed operation/Artifact/recipient/destination, one delivery
attempt, one migration, bounded bytes/ranges and in-memory transactions. A conflicting
CT34 cut blocks the narrow CT32 adapter because CT32 cannot encode every richer
payload conflict; an earlier forwarded result remains historical. No false failed
signal is invented to force downstream convergence.

The older CT07 `binding`/`lease`/`fencing` reference mapping and full BP01 recovery
composition remain deferred. The Resource Lifecycle handoff is protected input,
not actual CT33 migration composition. Complete BP03 composition, global fencing,
physical transport, real Provider migration and durable concurrency are unproven.
See [encoding](../../spec/contract/candidates/provider_convergence_v1/ENCODING.md).

F07.6 capacity reservation and bounded fairness is next, requiring its own indexed
plan under member08 and ADR-BP04-006-R1. Complete Contract composition and Application
remain unfinished. Changes are committed locally; no push or external publication
was performed or authorized by this record.
