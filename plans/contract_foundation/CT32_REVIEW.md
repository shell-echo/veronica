# CT32 review and verification

Status: `accepted / dispatch-knowledge-slice-closed`. Zero slice items remain.
This is Repository verification and review, not a platform Gate or maturity grant.

## Delivered boundary

Accepted r27 member08 and ADR-BP04-003-R1 are locked in the
[plan](../CT32_DISPATCH_KNOWLEDGE_AND_RECONCILIATION.md). BP04 owns immutable
attempts, disposition, normalized outcomes and dispatch reconciliation. Protected
Provider observations cannot write those outcomes or BP02 semantic completion.
The real CT12 directed adapter verifies the entire current transport projection
and its actual BP04 source before calling unchanged BP02 decide/consume APIs.

The finite scope is exact Tenant-or-Principal with one authenticated contracting
tenant Principal. This includes CT12's existing tenant scope without relabeling
its operation; the plan was updated before that implementation. No accepted
Blueprint, upstream candidate, dependency lock or admitted environment changed.

## Final verification

- Current checkout: 40 tests and 40 scenarios passed.
- No-Git snapshot: 40 tests and 40 scenarios passed using the separately admitted
  original tool root; no environment was copied.
- Unchanged CT12 regression: 42 tests passed.
- All 333 tracked runtime inputs matched source/export bytes before and after
  final execution. JSON/AST, exact path/whitelist, local links and diff checks passed.
- All test and reviewer commands ended; owned temporary exports were removed.

Tests cover unknown response loss, independent attempts, safe retry and contract
validity including the first attempt, full conflict retention and reconciliation,
cancel/control/delivery distinctions, late evidence with negative guards, Lease
fencing, source identity reuse, stale/current bindings, atomic failure, restart,
typed cache/index corruption, and real CT12 positive/negative consumption.

## Independent review closure

An independent semantic review found one Major: restoring `[event, event]`
silently compressed the duplicate through the live idempotency path. The
concentrated correction requires each persisted event to append exactly one
journal event. Its regression separately proves duplicate-journal rejection,
unchanged input, live retry idempotency and valid restart. The finding is closed.

Final independent security/reliability and semantic reviews on the same corrected
committed implementation each report **0 blocker / 0 major / 0 minor**. Reviewers
did not implement the slice, write files or repeat the complete test suites.
Their verdicts are independent checks, not proofs of production behavior.

## Remaining limits and continuation

Protected input authenticity/completeness/currentness is an explicit trust
premise. The oracle does not send requests, authenticate raw callbacks, persist
real transactions, prove concurrency, recognize usage or complete arbitrary BP02
operations. See [encoding](../../spec/contract/candidates/dispatch_v1/ENCODING.md).

F07.4 resource lifecycle, Lease, fencing and time is the next independently
planned slice under member08 and ADR-BP04-004-R1. Full Contract composition and
Application remain separate unfinished work. Changes are committed locally;
no push or external publication was performed or authorized by this record.
