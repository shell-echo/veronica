# CT36 review and verification

Status: `accepted / event-operability-slice-closed`. Zero slice items remain.
Repository verification and review are not platform Gates or maturity grants.

## Delivered boundary

The [plan](../CT36_PLATFORM_EVENTS_AND_OPERABILITY.md) locks accepted r27 member08,
ADR-BP04-007-R1 and the declared canonical, ownership and authorization inputs.
Platform Event and Operability Authority owns immutable event envelopes, local
sequences, explicit consumer gaps/replay/loss and operational procedure decisions.
Actual CT35 facts are read through its integrity/current-cut boundary without source
mutation. Actual CT33 current Lease/fencing proof is consumed at operational entry
and at the finite reuse predicate. Source owners retain payload/state authority;
separate BP03 operation authorization and each affected authority's own result are
required. Tool exit, health and restored bytes remain observations.
No accepted Blueprint, upstream candidate, dependency or environment changed.

## Final verification

- Current checkout: **33 tests and 33 scenarios** passed.
- No-Git export: **33 tests and 33 scenarios** passed using the separately admitted
  original tool root; no environment was copied.
- Unchanged CT35 regression: **38 tests**; unchanged CT33: **33 tests** passed.
- All **365** committed runtime files matched source/export bytes before and after
  execution. JSON/AST, local links, physical paths/whitelist and diff checks passed.
- All test/reviewer commands ended. Owned temporary exports were removed.

Coverage includes real source membership/currentness and source non-mutation,
stream-local sequence independence across Tenants, a skipped retained event and
ordered recovery, duplicates and replay policy denial, compaction/retention loss
including previously consumed entries, exact cursor/policy/event bindings,
preconditions, positive tool exit without authority convergence, partial restore
with succeeded/unknown affected boundaries, failed migration, all ten declared
procedure kinds, late evidence, complete affected-result closure and fresh-envelope
rejection of stale result cuts or wrong issuers. Current CT33 renewal/revocation
reject old proof; even a new current proof cannot reuse old CT36 convergence until
explicit reconciliation. Nonempty checkpoints are enforced at the public Schema
boundary. CAS/idempotency, pre/post-commit response loss, reconstruction, duplicate
history, typed cursor corruption, Digest/rebinding and malformed inputs are checked.
Every fixture grant flag remains false. These are bounded serial model checks,
not physical infrastructure operation, distributed concurrency or durability tests.

## Independent review closure

Independent security/reliability and semantic reviewers examined the same exact
committed implementation and each reported **0 Blocker / 0 Major / 0 Minor**.
Neither implemented CT36 or wrote files. Both inspected authority alignment,
implementation, test assertions and actual directed call chains; neither repeated
the full suites or claimed independent execution of the reported test evidence.
No finding remains open. No material scope or authority deviation occurred.

## Remaining limits and continuation

Protected source authenticity, complete current journals and affected-authority
results remain explicit premises. Rejected transactions do not persist newly
supplied negative upstream inputs; sources must not present an older cut as current.
Raw fixture apply is not a mandatory production gateway. Logical retention keeps
archive bytes for history verification and does not claim physical deletion or
BP03 data-retention authority. Stream cursors never represent domain current state.

The profile fixes at most four streams, 32 events per stream, one procedure and
four affected boundaries. Checkpoint artifact refs and owner result projections
are protected inputs; actual backup/restore/upgrade/migration/secret rotation,
physical placement/failure recovery, complete BP03/affected-owner composition and
persistent global fencing remain unproven. A successful operational predicate
never grants reuse, promotion or production approval by itself. See the
[encoding](../../spec/contract/candidates/operability_v1/ENCODING.md).

F07.8 vendor-neutral observability is next, requiring an independent indexed plan
under member08 and ADR-BP04-008-R1. Complete Contract composition and Application
remain unfinished. Changes are committed locally; no push or publication occurred.
