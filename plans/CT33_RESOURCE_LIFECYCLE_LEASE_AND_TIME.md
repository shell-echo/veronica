# CT33 Resource lifecycle, Lease, fencing and time

## Status and phases

`accepted / resource-lifecycle-slice-closed`. F07.4 has zero remaining slice
items. Authority/reuse investigation, implementation, current/no-Git verification,
independent reviews and local closeout are complete. The execution baseline was
held only in task context. Changes are committed locally; no push was performed.

## Authority and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member08 resource lifecycle/Lease/fencing/time and failure obligations,
ADR-BP04-004-R1, member00 canonical rules, member01 fact/transaction ownership
and member04 authorization contraction. Launch verifies the complete accepted
package. Pinned CT02/CT07 primitives and CT32 dispatch implementation are reuse
inputs, not architecture sources.

Resource Lifecycle Authority alone writes lifecycle decisions and bounded Lease
facts. BP03 alone authorizes operations. Timers, Heartbeat, Provider/workflow
observations and local sessions have no lifecycle or eligibility authority.
Lease does not substitute for Capability eligibility, Credential, capacity,
Budget, dispatch outcome, BP02 completion or BP01 recovery state.

## Scope, design and reuse comparison

One governed resource/subject/scope slot, an exact Tenant-or-Principal scope and
one authenticated contracting tenant Principal; three declared Worker holders
support A/B/C contention. Fixed Capability/Profile/Provider/configuration,
purpose and operation payload Digest bound the use. Resource kinds are Worker,
Runtime, Sandbox, Provider session and governed external resource.

The finite owner models expected-absence planning, activation, renewal, drain,
revocation, release, cleanup, destruction and recovery with exact-current CAS.
Every lifecycle successor advances generation and fencing token. Only exact
current active/renewed/recovery decisions provide positive Lease predicates.
Cleanup/destruction start unknown; protected observations never change the
decision. An explicit governed reconciliation successor binds the complete
effect observation cut. Failed/unknown cleanup blocks affected reuse; successful
cleanup permits governed recovery. Destruction never erases history or recreates
the original logical identity. Reuse checks are scoped predicates, not allocation.
The bounded profile admits one physical-effect attempt (cleanup or destruction)
per slot journal. Late effect evidence invalidates the old resolution cut for
positive use/reuse until an explicit reconciliation successor; it never silently
rewrites lifecycle state. Time-only observations do not invalidate that cut.

Time facts retain wall-clock jumps, uncertainty, suspension and late Heartbeat.
Elapsed time is comparable only within one process epoch. Observations do not
advance the lifecycle head or renew/revoke a Lease. An explicit lifecycle decision
may cite those facts; competing renew/revoke decisions still use CAS.

Reuse admitted JSON Schema/JCS and CT02/CT07 records/lineage, and the actual CT32
dispatch consumer. CT32/CT30 only have protected Lease projections, not a resource
owner. CT33 adds that missing finite owner and a checked CT32 adapter; it does not
copy dispatch semantics. PostgreSQL transaction/CAS and durable workflow timers
are existing Blueprint-listed infrastructure candidates, while cache TTL is an
observation mechanism; none supplies Veronica's lifecycle authority or makes this
finite Contract oracle unnecessary. No infrastructure selection, new dependency
or duplicate general transaction/timer framework is made here.

CT32's command-scoped guard interval is a transport/input validity interval,
not the Lease's expiry rule. The adapter reconstructs the exact Lease guard from
the current source decision and presented holder/generation/token, verifies it,
then calls unchanged CT32 apply. Late observations can use a negative current
Lease guard; new attempts cannot. The source guarantee applies at that directed
entry point; CT32 history alone cannot prove CT33 source provenance.

## Non-goals and limits

No physical allocation/cleanup/destruction, real clock/process scheduling,
distributed store or concurrency/durability proof, live source authentication,
cross-slot global resource registry, complete BP03/Capability owner composition,
CT30 adapter, capacity/Budget decisions, BP01 recovery, actual dispatch, Blueprint
or tool/dependency edits, feasibility rerun, full Contract or Application.
Protected authorization/source completeness and currentness are explicit premises.
Fixed operation bounds do not implement arbitrary time-based leasing policies.

## Paths and writers

Main owns core/schema/launcher/catalog/docs and integration. A scoped delegate
may own only tests/fixtures after API handoff. Independent reviewers are read-only
on exact commits; no subagent creates children. Whitelist:

- STATUS.md
- plans/README.md
- plans/CT33_RESOURCE_LIFECYCLE_LEASE_AND_TIME.md
- plans/contract_foundation/CT33_REVIEW.md
- spec/contract/candidates/resource_lifecycle_v1/README.md
- spec/contract/candidates/resource_lifecycle_v1/ENCODING.md
- spec/contract/candidates/resource_lifecycle_v1/catalog.json
- spec/contract/candidates/resource_lifecycle_v1/run.py
- spec/contract/candidates/resource_lifecycle_v1/validate_resource_lifecycle.py
- spec/contract/candidates/resource_lifecycle_v1/schemas/resource_lifecycle.schema.json
- spec/contract/candidates/resource_lifecycle_v1/tests/test_resource_lifecycle_contract.py
- spec/contract/candidates/resource_lifecycle_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct33-*` only.

## Verification and acceptance

Path/whitelist/JSON/AST and git diff --check. Test A/B/C contention, exact CAS,
stale generation/token, current authorization, renew/expiry races, epoch mismatch,
wall jumps, paused process/late Heartbeat, failed/unknown cleanup, one reconciliation
successor, identity non-recreation, restart/corruption, atomic fault windows and
actual CT32 positive/negative/late evidence consumption. Do not equate synthetic
serial contention with real distributed concurrency.
Current and no-Git execution each passed **33 tests and 33 scenarios** on
identical final runtime bytes using the separately admitted original tool root.
No environment was copied. Unchanged CT32 regression passed **40 tests**.
All **341** tracked runtime inputs matched source/export bytes before and after
execution. JSON/AST, local links, exact paths/whitelist and diff checks passed.
Final independent security/reliability and semantic reviews each reported
**0 blocker / 0 major / 0 minor**, with no open finding. All commands ended and
owned temporary exports were removed. See [review](contract_foundation/CT33_REVIEW.md).
Manual Python used -I -S -B. These results are not platform Gates.

## Stop, rollback, deviations and remaining risks

Stop affected writes on authority/input/scope drift, failed tool admission,
unexplained state changes, invalid evidence or unclosed required findings.
Preserve the diff; update this plan before a substantive scope change. Rollback
uses explicit new commits, never history rewrite. No material deviation. The finite
input trust, one-slot ownership and absence of physical/durable effects remain
limitations after acceptance.

Next independently plan F07.5 Provider observations, physical delivery and migration
under member08 and ADR-BP04-005-R1. Later work, full Contract and Application are
separate and have not been decomposed into a fixed number of steps.
