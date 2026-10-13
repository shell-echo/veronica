# CT55 finite encoding and trust boundary

JCS/Draft202012 and exact accepted r27 inputs are reused through byte-pinned
CT48 and CT53 dependencies. This is an unissued Contract candidate. Encodings
and hashes never establish source authenticity or platform maturity.

An approval stream is owned by BP05 Production Approval Authority for one exact
principal scope and assessment purpose. The scope contains BusinessApplication,
ClientApplication and Tenant ancestry. The protected policy assessment binds
that scope, deployment, purpose, accountable rollback/incident owners, explicit
traffic and complete resource limits. Each limit has an exact target, unit and
positive integral maximum; arbitrary wildcard or missing targets fail closed.
A proposal may narrow a cap, never widen it or change its unit. Original commercial
permission and per-operation checks remain BP03 responsibilities; a policy
condition is not a new BusinessApplication authorization.

All selected source references enter an exact protected current cut, with issuer,
observed tick, validity, serial high water and non-rebinding identity. Original
source authenticators and a single authoritative model instance are premises.
Future services must not let callers assert those cuts or clone an old owner as
current. Restore requires the complete latest protected history; archived histories
and detached records do not authorize consumption.

`issue / replace / revoke` require a command-bound current BP03 authorization.
`inspect` consumes current proofs and cuts. `invalidate` is a monotone safety
observation without a grant; it cannot resume or execute physical effects. Initial
issue requires absence, successors require exact current head, and canonical
idempotency replay returns history only. A source failure during `consume` appends
an invalidation; restoring bytes cannot resurrect that decision. Later ticks need
new inspections; presenting a current receipt at a later tick stops that decision.
A live-proof failure during a proposed command rejects the command; callers should
use the current consumption boundary before any use. Explicit authorized successor
approval may resume conditional eligibility. The bounded history reserves one
entry and a full 1 MiB input allowance for consumption failure invalidation.
Ordinary history is limited to 3 MiB; total history including the final stop is
limited to 4 MiB. File I/O failures also latch a stop. The returned receipt
replaces the consumed receipt; old receipts cannot be reused. Atomic before/after-commit fault hooks
model semantic transaction windows, not physical database durability.

Every new consumption requires a fresh protected `cut` argument, commits a new
inspection receipt and source high water, and rechecks the actual CT52 readiness adapter and evidence
closure, current CT53 owner plus its nine-Gate chain, and CT48 latest same-tick
consume command. CT48 ownerless references retain their exact kind/id/revision/
Digest and gain only the fixed BP05 Evaluation Authority projection owner. Typed
subject bindings use explicitly mapped CT48 kinds while preserving id/revision/
Digest. This adapter does not alter or reissue upstream facts.

The complete immutable decision binds current readiness/evidence refs, freeze,
Evaluation, formal declaration, limits, original policy, reason, actor, scope,
purpose, validity, previous decision and expected head. Missing, stale, incomplete
or unknown inputs dominate negative results. Conclusive policy/limit/Gate/Evaluation
failure yields denied. Only fully current conditional inputs yield approved.

Invalidation produces an untransported stop-new-use/reconciliation requirement.
Publication intents are not BP04 Outbox receipts, physical drain, cleanup, recovered
capacity or a proof that existing traffic ended. No actual authorization service,
Module activation, deployment controller, production readiness/approval or complete
Contract/Application maturity is claimed.
